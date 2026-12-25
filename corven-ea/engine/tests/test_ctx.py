# -*- coding: utf-8 -*-
"""Test bối cảnh (SPEC A3.1 và A3.3). Test trên dữ liệu thật cần bộ đệm %TEMP%/vm5_gc, vm5_nq."""
import os, sys, datetime as dt
import numpy as np
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import data, ctx, structure   # noqa: E402
from slicing import slice_data   # noqa: E402

LEN = 60_000
SEED = 20261225


def _slice(sym, day, length):
    D = data.load(sym)
    a = int(D.s_a[np.flatnonzero(D.s_date >= day)[0]]) + 137       # bắt đầu lệch giữa phiên
    return slice_data(D, a, a + length)


@pytest.fixture(scope='module')
def gc():
    """60.000 nến M1 GC từ 2025-02-10, vắt qua ngày đổi giờ mùa hè 2025-03-09 (nằm trong DEV)."""
    X = _slice('GC', '2025-02-10', LEN)
    return X, ctx.build(X, True)


def _cuts(n):
    return sorted(int(x) for x in np.random.default_rng(SEED).integers(n // 5, n, 3))


def _diff(full, X, m):
    part = ctx.build(slice_data(X, 0, m))
    assert part.keys() == full.keys()
    return [k for k in full if not np.array_equal(full[k][:m], part[k], equal_nan=full[k].dtype.kind == 'f')]


def test_no_lookahead_gc(gc):
    X, (C, _) = gc
    for m in _cuts(X.n):
        assert _diff(C, X, m) == [], f'cắt tại {m}'


def test_no_lookahead_nq():
    """NQ qua chỗ lỗ dữ liệu 03/07 → 05/08 (đổi segment)."""
    D = data.load('NQ')
    X = slice_data(D, 0, 40_000)
    assert X.seg[0] != X.seg[-1]
    C = ctx.build(X)
    for m in _cuts(X.n):
        assert _diff(C, X, m) == [], f'cắt tại {m}'


def test_lookahead_test_has_teeth(gc, monkeypatch):
    """Cố ý rò rỉ (biết nến khung lớn ngay từ nến M1 đầu của nó) thì phép so phải báo khác."""
    X, _ = gc
    real = data.tfbars

    def leak(D, minutes):
        B = real(D, minutes); B['avail'] = B['a'].copy(); return B
    monkeypatch.setattr(data, 'tfbars', leak)
    C = ctx.build(X)
    bad = set()
    for m in _cuts(X.n):
        bad |= set(_diff(C, X, m))
    assert bad


def test_struct_tables_prefix(gc):
    X, (_, S) = gc
    for m in _cuts(X.n):
        Y = slice_data(X, 0, m)
        for (tf, sz), full in S.items():
            p = structure.build(Y, tf, sz)
            b = full['breaks']; b = b[b['i_avail'] < m]
            assert b.equals(p['breaks'])
            z = full['obs']; z = z[z['i_avail'] < m].copy()
            z['i_dead'] = np.minimum(z['i_dead'], m)
            assert z.equals(p['obs'])


def test_zone_track_hand():
    #            0    1    2    3    4    5    6    7    8
    c = np.array([20., 20, 12, 11, 14, 11, 20, 9, 20])
    l = np.array([5., 18, 10, 9, 13, 10, 18, 8, 18])
    h = c + 1
    one = lambda *x: [np.array([v]) for v in x]
    # vùng [8, 10] biết từ nến 1, chết ở nến 8
    z, k = ctx.zone_track(h, l, c, *one(8.0, 10.0, 1, 8), 5)
    assert list(z) == [-1, 0, 0, 0, 0, 0, 0, 0, -1]
    # nến 0 chạm nhưng trước i_avail nên không tính; 2-3 một lần chạm, 5 lần hai, 7 lần ba
    assert list(k) == [0, 0, 1, 1, 1, 2, 2, 3, 0]


def test_zone_track_nearest_and_keep():
    n = 10
    c = np.full(n, 100.); l = c - 1; h = c + 1
    lo = np.array([90., 80, 95, 101, 70]); hi = lo + 2
    av = np.arange(5); dead = np.array([99, 99, 6, 99, 99])
    z, _ = ctx.zone_track(h, l, c, lo, hi, av, dead, 5)
    assert list(z) == [0, 0, 2, 2, 2, 2, 0, 0, 0, 0]       # vùng 3 có lo > c nên không được chọn
    z, _ = ctx.zone_track(h, l, c, lo, hi, av, dead, 2)
    assert list(z) == [0, 0, 2, 2, -1, -1, -1, -1, -1, -1][:4] + [4] * 6   # bị đẩy ra thì không quay lại


def _naive_zone(X, obs, side, i, keep):
    """Dựng lại từ đầu tại nến i theo câu chữ SPEC (Python thuần)."""
    al = []
    for z in obs[obs['side'] == side].itertuples():
        if z.i_avail > i:
            break
        al = [y for y in al if y.i_dead > z.i_avail]
        if z.i_dead > z.i_avail:
            al = (al + [z])[-keep:]
    al = [y for y in al if y.i_dead > i]
    c = X.c[i]
    ok = [y for y in al if (y.lo < c if side == 1 else y.hi > c)]
    if not ok:
        return None, 0
    b = max(ok, key=lambda y: (y.hi if side == 1 else -y.lo, y.id))
    s = slice(b.i_avail, i + 1)
    hit = X.l[s] <= b.hi if side == 1 else X.h[s] >= b.lo
    return b, int(hit[0]) + int(np.sum(hit[1:] & ~hit[:-1]))


@pytest.mark.parametrize('pair', ctx.PAIRS)
def test_zones_vs_naive(gc, pair):
    X, (C, S) = gc
    p = f's{pair[0]}_{pair[1]}_'
    U = data.U_of(X)
    for i in np.random.default_rng(1).integers(0, X.n, 150):
        for name, side in (('obD', 1), ('obS', -1)):
            z, k = _naive_zone(X, S[pair]['obs'], side, i, ctx.KEEP)
            g = lambda a: C[f'{p}{name}_{a}'][i]
            if z is None:
                assert np.isnan(g('lo')) and g('touch') == 0 and g('in') == 0 and g('kind') == 0
                continue
            assert (g('lo'), g('hi'), g('kind'), g('touch')) == (z.lo, z.hi, z.kind, k)
            assert g('in') == int(X.l[i] <= z.hi and X.h[i] >= z.lo)
            assert g('age') == (X.t[i] - X.t[z.i_avail]) / 60
            d = (X.c[i] - z.hi if side == 1 else z.lo - X.c[i]) / U[i]
            np.testing.assert_allclose(g('dist'), d, rtol=1e-5, atol=1e-6)


@pytest.mark.parametrize('pair', ctx.PAIRS)
def test_struct_arrays_vs_naive(gc, pair):
    X, (C, S) = gc
    p = f's{pair[0]}_{pair[1]}_'; s = S[pair]; av = s['bars']['avail']; b = s['breaks']
    for i in np.random.default_rng(2).integers(0, X.n, 200):
        k = [q for q in range(len(av)) if av[q] <= i]
        past = b[b['i_avail'] <= i]
        assert C[p + 'trend'][i] == (past['dir'].iloc[-1] if len(past) else 0)
        assert C[p + 'brk_kind'][i] == (past['dir'].iloc[-1] * past['kind'].iloc[-1] if len(past) else 0)
        if len(past):
            assert C[p + 'brk_age'][i] == (X.t[i] - X.t[past['i_avail'].iloc[-1]]) / 60
        if k:
            np.testing.assert_array_equal([C[p + 'sw_hi'][i], C[p + 'sw_lo'][i]], [s['sw_hi'][k[-1]], s['sw_lo'][k[-1]]])


def test_session_arrays_vs_naive(gc):
    """Tính lại từ đầu bằng zoneinfo (độc lập với pandas) tại 400 nến ngẫu nhiên."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo('America/New_York')
    X, (C, _) = gc
    tp = (X.h + X.l + X.c) / 3
    op = data.RTH_OPEN_NY['GC']
    seen = 0
    for i in np.random.default_rng(3).integers(0, X.n, 400):
        a = int(np.flatnonzero(X.sess == X.sess[i])[0]); s = slice(a, i + 1)
        g = lambda k: C[k][i]
        d = dt.datetime.fromtimestamp(int(X.t[i]), tz)
        assert (g('mod_ny'), g('dow'), g('since_open')) == (d.hour * 60 + d.minute, d.weekday(), i - a)
        w = X.v[s] / X.v[s].sum(); m = (w * tp[s]).sum(); sg = np.sqrt((w * (tp[s] - m) ** 2).sum())
        np.testing.assert_allclose([g('vwap'), g('vw_sig')], [m, sg], rtol=1e-9, atol=1e-6)
        wk = np.flatnonzero(X.week[:i + 1] == X.week[i])
        np.testing.assert_allclose(g('wvwap'), np.average(tp[wk], weights=X.v[wk]), rtol=1e-10)
        assert (g('sess_o'), g('sess_hi'), g('sess_lo')) == (X.o[a], X.h[s].max(), X.l[s].min())
        if X.sess[i] > 0:
            q = np.flatnonzero(X.sess == X.sess[i] - 1)
            assert (g('p_hi'), g('p_lo'), g('p_c')) == (X.h[q].max(), X.l[q].min(), X.c[q[-1]])
        if i - a >= 30:
            np.testing.assert_allclose(g('vw_slope30'), (C['vwap'][i] - C['vwap'][i - 30]) / C['atr60'][i], rtol=1e-4, atol=1e-6)
        else:
            assert np.isnan(g('vw_slope30'))
        mod = np.array([(lambda e: e.hour * 60 + e.minute)(dt.datetime.fromtimestamp(int(x), tz)) for x in X.t[s]])
        r = (mod >= op) & (mod < 1080)
        if not r[-1]:
            assert all(np.isnan(g(k)) for k in ('rth_min', 'rth_o', 'on_hi', 'on_lo', 'ib_hi', 'ib_lo'))
            continue
        assert g('rth_min') == mod[-1] - op
        if r.all() or mod[r][0] - op > 5:
            continue
        seen += 1
        H, L, O = X.h[s], X.l[s], X.o[s]
        assert (g('on_hi'), g('on_lo'), g('rth_o')) == (H[~r].max(), L[~r].min(), O[r][0])
        if mod[-1] - op >= 59:
            ib = r & (mod < op + 60)
            assert (g('ib_hi'), g('ib_lo')) == (H[ib].max(), L[ib].min())
        else:
            assert np.isnan(g('ib_hi')) and np.isnan(g('ib_lo'))
    assert seen > 50


def test_prior_profiles(gc):
    """pv_* là phiên trước, pv2_* phiên trước nữa, wk_* tuần trước; đối chiếu profile dựng bằng np.unique."""
    X, (C, _) = gc
    import vprofile as vp
    rt = X.row_ticks

    def va(mask):
        s, e = X.lv_ptr[mask[0]], X.lv_ptr[mask[-1] + 1]
        r = X.lv_tick[s:e] // rt
        vol = np.bincount(r - r.min(), weights=(X.lv_bid + X.lv_ask)[s:e].astype(float))
        p, lo, hi = (int(x) + int(r.min()) for x in vp.value_area(vol))
        return [(p * rt + (rt - 1) / 2) / X.tpp, (hi * rt + rt - 1) / X.tpp, lo * rt / X.tpp]
    for i in np.random.default_rng(4).integers(X.n // 3, X.n, 12):
        g = lambda q: [C[f'{q}_{k}'][i] for k in ('poc', 'vah', 'val')]
        s1, s2, w = (np.flatnonzero(x) for x in (X.sess == X.sess[i] - 1, X.sess == X.sess[i] - 2, X.week == X.week[i] - 1))
        assert g('pv') == va(s1) and g('pv2') == va(s2) and g('wk') == va(w)


@pytest.mark.parametrize('sym', ['GC', 'NQ'])
def test_prices_on_tick(sym):
    """Giá nến trùng khít tick / tpp, nên so sánh bằng với giá từ profile là an toàn."""
    D = data.load(sym)
    for k in 'ohlc':
        assert np.array_equal(D[k], np.round(D[k] * D.tpp) / D.tpp), k
