# -*- coding: utf-8 -*-
"""Test vung.py (SPEC-BAN6 mục 2): range trải ra nến M1 và zone gắn vào tín hiệu. Bản đối chiếu viết độc lập, chậm mà thẳng: chạy lại
RangeEngine từng nến, tại mỗi nến M1 tự dựng trạng thái từ định nghĩa. Dữ liệu thật chỉ xét giai đoạn học; không chấm lệnh nào."""
import inspect
import sys
import textwrap
import types

import numpy as np
import pandas as pd
import pytest

import vung
from vung import data, rp
from test_trap import need_cache, _dev_end, _cut

side = pytest.mark.parametrize('sd', [1, -1], ids=['buy', 'sell'])
ARR = ['rg_id', 'rg_state', 'rg_top', 'rg_bot', 'rg_tol', 'rg_start', 'rg_birth', 'rg_pos', 'rg_busy',
       'lb_id', 'lb_side', 'lb_edge', 'lb_other', 'lb_j', 'lb_conf', 'lb_back']


# ================================================================ công cụ
def fake(seed, n=1600, cuts=(700,), gaps=True):
    """Nến M1 giả hay đi ngang (kéo về một mức, thỉnh thoảng dời mức), có phút thiếu và nhiều đoạn."""
    r = np.random.default_rng(seed)
    lv, x, c = 0.0, 0.0, np.empty(n)
    for i in range(n):
        if r.random() < 0.02:
            lv += r.choice([-1, 1]) * r.integers(15, 60)
        x += 0.25 * (lv - x) + r.normal(0, 5)
        c[i] = np.rint(x * 4) / 4 + 20000
    o = np.r_[20000.0, c[:-1]]
    h = np.maximum(o, c) + r.integers(0, 12, n) / 4
    l = np.minimum(o, c) - r.integers(0, 12, n) / 4
    step = np.where(gaps & (r.random(n) < 0.05), r.integers(2, 9, n), 1)
    seg = np.searchsorted(np.array(cuts), np.arange(n), side='right').astype(np.int64)
    step[np.r_[False, np.diff(seg) != 0]] = 5000
    sess = seg * 10 + (np.arange(n) % 700 >= 400)
    z = np.zeros(n)
    return types.SimpleNamespace(sym='NQ', n=n, t=np.cumsum(step).astype(np.int64) * 60, o=o, h=h, l=l, c=c, v=z, delta=z, seg=seg,
                                 sess=np.cumsum(np.r_[0, np.diff(sess) != 0]).astype(np.int64))


def cut(D, k):
    d = types.SimpleNamespace(**D.__dict__)
    for q in ('t', 'o', 'h', 'l', 'c', 'v', 'delta', 'seg', 'sess'):
        setattr(d, q, getattr(D, q)[:k])
    d.n = k
    return d


def flip(D):
    d = types.SimpleNamespace(**D.__dict__)
    d.o, d.h, d.l, d.c = 40000 - D.o, 40000 - D.l, 40000 - D.h, 40000 - D.c
    return d


def groups(D, tf):
    """Các nến khung tf theo lời: cùng phiên, cùng xô phút; biết xong tại phút cuối của xô, thiếu phút đó thì tại nến M1 kế tiếp."""
    G = []
    for i in range(D.n):
        key = (int(D.sess[i]), int(D.t[i]) // (60 * tf))
        if G and G[-1][0] == key:
            G[-1][1].append(i)
        else:
            G.append((key, [i]))
    out = []
    for (_, bk), ix in G:
        e = ix[-1]
        av = e if D.t[e] == (bk + 1) * 60 * tf - 60 else e + 1
        out.append((ix[0], e, av if av < D.n and D.seg[av] == D.seg[e] else -1))      # −1: không bao giờ biết được trong đoạn
    return out


def reference(D, tf):
    """Đi từng nến M1: nạp vào engine các nến khung tf vừa biết xong, rồi đọc trạng thái. -> (mảng, danh sách sự kiện)"""
    G = groups(D, tf)
    A = {k: [] for k in ARR}
    evs, e, seg, base, bars, x, lb = [], None, None, 0, [], 0, None
    for j in range(D.n):
        if D.seg[j] != seg:
            base += len(e.ranges) if e else 0
            e, seg, bars, lb = rp.RangeEngine(rp.Params(), 0.25), D.seg[j], [], None
        while x < len(G) and G[x][2] in (-1, j):
            a, b, av = G[x]
            if av < 0:
                x += 1
                continue
            n0 = len(e.events)
            bars.append((a, b, j))
            e.feed(D.o[a], max(D.h[a:b + 1]), min(D.l[a:b + 1]), D.c[b])
            for v in e.events[n0:]:
                T, B = v.top / 4, v.bottom / 4
                evs.append((j, v.kind, v.side, T, B, bars[v.start][0], j if v.ref == v.bar else bars[v.ref][1], v.rid + base, int(seg), x))
                if v.kind == 'Birth':
                    lb = None
                if v.kind == 'BreakConfirmed':
                    lb = dict(id=v.rid + base, side=v.side, edge=T if v.side > 0 else B, other=B if v.side > 0 else T,
                              j=bars[v.ref][1], conf=j, back=False)
            x += 1
        alive = [r for r in e.ranges if r.state != rp.DEAD]
        if alive:
            r = alive[-1]
            T, B = r.top / 4, r.bottom / 4
            row = (r.id + base, r.state, T, B, r.tol / 4, bars[r.start][0], bars[r.birth][2], (D.c[j] - B) / (T - B),
                   any(z.state in (0, 1) for z in alive))
        else:
            row = (-1, -1, np.nan, np.nan, np.nan, -1, -1, np.nan, False)
        if lb and j > lb['conf'] and min(lb['edge'], lb['other']) <= D.c[j] <= max(lb['edge'], lb['other']):
            lb['back'] = True
        if lb and j <= lb['conf'] + 60:
            row += tuple(lb[k] for k in ('id', 'side', 'edge', 'other', 'j', 'conf', 'back'))
        else:
            row += (-1, 0, np.nan, np.nan, -1, -1, False)
        for k, v in zip(ARR, row):
            A[k].append(v)
    return {k: np.array(v) for k, v in A.items()}, evs


def same(A, B, k=None):
    for q in ARR:
        np.testing.assert_array_equal(A[q][:k], B[q][:k], err_msg=q)


def rows(ev):
    return list(ev.itertuples(index=False, name=None))


# ================================================================ range: đối chiếu, cắt cụt, lật gương
@pytest.mark.parametrize('tf', [1, 5])
@pytest.mark.parametrize('seed', range(8))
def test_doi_chieu_tung_nen(seed, tf):
    D = fake(seed, n=1600 if tf == 1 else 4000, cuts=(700,) if tf == 1 else (1702,))
    R = vung.range_ctx(D, tf, cache=False)
    A, ev = reference(D, tf)
    same(R, A)
    assert rows(R['events']) == ev
    assert len(R['ranges']) >= (10 if tf == 1 else 4) and (R['lb_id'] >= 0).any()      # ca giả có đủ thứ để so


@pytest.mark.parametrize('tf', [1, 5])
@pytest.mark.parametrize('seed', range(4))
def test_cat_cut(seed, tf):
    D = fake(seed, n=3000, cuts=(1303,))
    R = vung.range_ctx(D, tf, cache=False)
    r = np.random.default_rng(seed)
    for k in [1, 50, 1303, 1304, *r.integers(100, 3000, 12)]:
        Q = vung.range_ctx(cut(D, k), tf, cache=False)
        same(R, Q, k)
        assert rows(Q['events']) == rows(R['events'][R['events'].j < k])


@pytest.mark.parametrize('tf', [1, 5])
@pytest.mark.parametrize('seed', range(4))
def test_lat_guong(seed, tf, monkeypatch):
    """Engine gốc không đối xứng tuyệt đối: khi MỘT nến vừa là đỉnh vừa là đáy, _candidate luôn xếp đáy trước đỉnh lúc đếm số lần đan
    xen, nên bản lật gương có thể đếm khác đi 1. Ở đây vá riêng chỗ đó (chỉ trong test) để kiểm lớp trải ra nến M1; không vá thì
    43 / 60 bộ nến giả lệch, vá rồi thì 0 / 60 ⇒ đó là nguồn lệch duy nhất."""
    src = inspect.getsource(rp.RangeEngine._candidate)
    old = 'ch = sum(1 for a, b in zip(seq, seq[1:]) if a[1] != b[1])'
    assert src.count(old) == 1
    ns = dict(rp.__dict__)
    exec(textwrap.dedent(src).replace(old, 'ch = min(sum(1 for a, b in zip(q, q[1:]) if a[1] != b[1]) '
                                           'for q in (seq, sorted(seq, key=lambda z: (z[0], -z[1]))))'), ns)
    monkeypatch.setattr(rp.RangeEngine, '_candidate', ns['_candidate'])
    D = fake(seed, n=3000)
    A, B = vung.range_ctx(D, tf, cache=False), vung.range_ctx(flip(D), tf, cache=False)
    for q in ('rg_id', 'rg_state', 'rg_tol', 'rg_start', 'rg_birth', 'rg_busy', 'lb_id', 'lb_j', 'lb_conf', 'lb_back'):
        np.testing.assert_array_equal(A[q], B[q], err_msg=q)
    np.testing.assert_array_equal(A['lb_side'], -B['lb_side'])
    for x, y in (('rg_top', 'rg_bot'), ('rg_bot', 'rg_top'), ('lb_edge', 'lb_edge'), ('lb_other', 'lb_other')):
        np.testing.assert_array_equal(A[x], 40000 - B[y])


def consistent(R, D):
    ev, n = R['events'], D.n
    on = R['rg_id'] >= 0
    j = np.arange(n)
    assert (R['rg_birth'][on] <= j[on]).all() and (R['rg_start'][on] < R['rg_birth'][on]).all()
    birth = ev[ev.kind == 'Birth'].set_index('rid').j
    assert birth.index.is_unique
    np.testing.assert_array_equal(R['rg_birth'][on], birth.loc[R['rg_id'][on]])
    for b, i in zip(birth.to_numpy(), birth.index):
        assert not (R['rg_id'][:b] == i).any()                     # trước nến Birth không ai biết range này
        assert R['rg_id'][b] >= i
    assert (R['rg_top'][on] > R['rg_bot'][on]).all() and set(np.unique(R['rg_state'][on])) <= {0, 1, 2}
    for q in ('rg_top', 'rg_bot', 'rg_tol', 'rg_pos'):
        np.testing.assert_array_equal(np.isfinite(R[q]), on)
    assert (R['rg_state'][~on] == -1).all()
    assert R['rg_busy'][np.isin(R['rg_state'], (0, 1))].all()
    k = R['lb_id'] >= 0
    brk = ev[ev.kind == 'BreakConfirmed']
    assert set(zip(R['lb_id'][k], R['lb_conf'][k], R['lb_side'][k], R['lb_j'][k])) <= set(zip(brk.rid, brk.j, brk.side, brk.ref))
    age = j[k] - R['lb_conf'][k]
    assert age.min() == 0 and age.max() <= vung.W_BRK and (R['lb_j'][k] < R['lb_conf'][k]).all()
    assert not R['lb_back'][~k].any() and not R['lb_back'][R['lb_conf'] == j].any()
    assert (R['lb_side'][k] * (R['lb_edge'][k] - R['lb_other'][k]) > 0).all()
    assert (R['lb_side'][k] * (D.c[R['lb_j'][k]] - R['lb_edge'][k]) > 0).all()            # nến lb_j đóng ngoài cạnh bị phá
    s = np.flatnonzero(k[1:] & (R['lb_conf'][1:] == R['lb_conf'][:-1])) + 1
    assert (R['lb_back'][s] >= R['lb_back'][s - 1]).all()                                  # đã bật thì giữ
    t = s[R['lb_back'][s] & ~R['lb_back'][s - 1]]
    lo, hi = np.fmin(R['lb_edge'], R['lb_other']), np.fmax(R['lb_edge'], R['lb_other'])
    assert ((D.c[t] >= lo[t]) & (D.c[t] <= hi[t])).all()
    off = s[~R['lb_back'][s]]
    assert ((D.c[off] < lo[off]) | (D.c[off] > hi[off])).all()


@pytest.mark.parametrize('tf', [1, 5])
@pytest.mark.parametrize('seed', range(4))
def test_nhat_quan_voi_su_kien(seed, tf):
    D = fake(seed + 50, n=4000, cuts=(1500,))
    consistent(vung.range_ctx(D, tf, cache=False), D)


# ================================================================ lần phá gần nhất: ca dựng tay
def brk(j, sd=1, rid=0, ref=None, top=110.0, bot=100.0, kind='BreakConfirmed'):
    g = (top, bot) if sd > 0 else (-bot, -top)
    return (j, kind, sd if kind == 'BreakConfirmed' else 0, *g, 0, j - 3 if ref is None else ref, rid, 0, j)


def last_break(sd, c, evs, seg=None):
    c = sd * np.asarray(c, float)
    return vung._last_break(c, np.zeros(len(c), int) if seg is None else np.array(seg), pd.DataFrame(evs, columns=vung.EV_COLS))


@side
def test_lb_giu_60_nen_va_quay_lai(sd):
    c = np.full(100, 115.0); c[4] = 105; c[5] = 105; c[20] = 110; c[21:] = 115          # nến 5 xác nhận; 4, 5 không tính; 20 chạm đúng cạnh
    L = last_break(sd, c, [brk(5, sd)])
    np.testing.assert_array_equal(np.flatnonzero(L['lb_id'] == 0), np.arange(5, 66))
    np.testing.assert_array_equal(np.flatnonzero(L['lb_back']), np.arange(20, 66))
    assert (L['lb_edge'][10], L['lb_other'][10], L['lb_side'][10], L['lb_j'][10], L['lb_conf'][10]) == (sd * 110, sd * 100, sd, 2, 5)
    assert np.isnan(L['lb_edge'][66]) and L['lb_side'][66] == 0


@side
def test_lb_nhay_qua_canh_kia_khong_phai_quay_lai(sd):
    c = np.full(30, 115.0); c[10:] = 95
    assert not last_break(sd, c, [brk(5, sd)])['lb_back'].any()


@side
def test_lb_bi_thay(sd):
    c = np.full(60, 115.0); c[8] = 105
    L = last_break(sd, c, [brk(5, sd), brk(20, sd, 1, kind='Birth'), brk(40, -sd, 1), brk(45, sd, 1)])
    assert [(L['lb_id'] == i).nonzero()[0].tolist() for i in (0, 1)] == [list(range(5, 20)), list(range(40, 60))]
    assert L['lb_back'][19] and not L['lb_back'][40:].any()
    assert (L['lb_side'][40:45] == -sd).all() and (L['lb_side'][45:] == sd).all() and (L['lb_conf'][45:] == 45).all()


def test_lb_khong_vuot_doan():
    L = last_break(1, np.full(30, 115.0), [brk(5)], seg=[0] * 12 + [1] * 18)
    assert np.flatnonzero(L['lb_id'] >= 0).tolist() == list(range(5, 12))


# ================================================================ zone_at: ca dựng tay (viết theo phía BUY)
def zat(sd, bars, zs, k0=0, sig=None, **kw):
    """bars = [(h, l, c)], zs = [(lo, hi, i_known, i_exp)]."""
    h, l, c = np.array(bars, float).T
    P = dict(h=h, l=l, c=c) if sd > 0 else dict(h=-l, l=-h, c=-c)
    Z = pd.DataFrame([(a, b) if sd > 0 else (-b, -a) for a, b, *_ in zs], columns=['lo', 'hi'], dtype=float)
    Z['i_known'], Z['i_exp'] = [z[2] for z in zs], [z[3] for z in zs]
    Z['label'], Z['kind'] = ['zone %d' % i for i in range(len(zs))], 'hl'
    S = pd.DataFrame(dict(side=[sd], i_k0=[k0], i_sig=[len(bars) - 1 if sig is None else sig]), index=[7])
    r = vung.zone_at(Z, P, S, **kw)
    assert r.index.tolist() == [7]
    r = r.iloc[0]
    if r.z_id >= 0:
        assert (r.z_lo, r.z_hi, r.z_label, r.z_kind) == (Z.lo[r.z_id], Z.hi[r.z_id], 'zone %d' % r.z_id, 'hl')
    else:
        assert np.isnan(r.z_lo) and np.isnan(r.z_hi) and np.isnan(r.z_dist) and r.z_label == r.z_kind == ''
    return int(r.z_id), bool(r.z_pierce), bool(r.z_in), float(r.z_dist)


Z0 = [(100, 110, 0, 9)]
NO = (-1, False, False)


@side
@pytest.mark.parametrize('bars, kq', [
    ([(108, 103, 105)], (0, False, True, 0)),                       # nằm trong
    ([(120, 110, 118)], (0, False, False, 8)),                      # râu chạm đúng mép gần, đóng ngoài
    ([(120, 110.25, 118)], NO),                                     # hụt 1 tick
    ([(108, 100, 105)], (0, False, True, 0)),                       # chạm đúng mép xa: chưa xuyên
    ([(108, 99.75, 105)], (0, True, True, 0)),                      # xuyên rồi đóng lại trong zone
    ([(120, 95, 118)], (0, True, False, 8)),                        # xuyên rồi đóng hẳn phía bên kia
    ([(108, 95, 100)], (0, True, True, 0)),                         # đóng đúng mép xa: còn tính
    ([(108, 95, 99.75)], NO),                                       # đóng ngoài mép xa
    ([(112, 98, 99), (121, 108, 120)], (0, True, False, 10)),       # nến đầu cụm xuyên, nến sau đóng lại
], ids=['trong', 'chạm mép', 'hụt', 'chạm mép xa', 'xuyên-trong', 'xuyên-ngoài', 'đóng mép xa', 'đóng dưới', 'cụm hai nến'])
def test_zone_ca_don(sd, bars, kq):
    r = zat(sd, bars, Z0)
    assert r[:len(kq)] == kq


@side
def test_zone_chi_xet_cum(sd):
    b = [(112, 98, 111), (125, 115, 120), (130, 118, 125)]
    assert zat(sd, b, Z0, k0=1)[0] == -1 and zat(sd, b, Z0, k0=0)[0] == 0
    assert zat(sd, b[::-1], Z0, k0=0, sig=1)[0] == -1                # nến sau i_sig không được nhìn


@side
def test_zone_con_han(sd):
    b = [(108, 103, 105)] * 6
    f = lambda k, e, **kw: zat(sd, b, [(100, 110, k, e)], k0=5, **kw)[0]
    assert (f(5, 9), f(6, 9)) == (0, -1)                             # biết đúng nến tín hiệu / chưa biết
    assert (f(0, 5), f(0, 4)) == (0, -1)                             # i_exp bao gồm / đã hết hạn
    assert (f(0, 5, exp_incl=False), f(0, 6, exp_incl=False)) == (-1, 0)


@side
def test_zone_chon_mot(sd):
    b = [(125, 95, 112)]
    assert zat(sd, b, [(90, 100, 0, 9), (104, 108, 0, 9), (80, 96, 0, 9)])[0] == 1       # mép gần nhất
    assert zat(sd, b, [(109, 111.75, 0, 9), (100, 124, 0, 9)])[0] == 1                   # zone đang chứa giá thắng zone sát bên ngoài
    assert zat(sd, b, [(100, 124, 0, 9), (109, 113, 0, 9)])[0] == 1                      # cùng chứa giá: mép gần hơn
    assert zat(sd, b, [(100, 113, 0, 9), (109, 113, 0, 9), (109, 113, 0, 9)])[0] == 1    # hẹp hơn, rồi dòng đứng trước
    assert zat(sd, b, [(109, 111.75, 9, 9), (90, 100, 0, 9)])[0] == 1                    # zone gần hơn nhưng chưa biết


def test_zone_doi_chieu_ngau_nhien():
    r = np.random.default_rng(3)
    n = 500
    c = np.cumsum(r.integers(-8, 9, n)) / 4 + 100
    P = dict(h=c + r.integers(0, 9, n) / 4, l=c - r.integers(0, 9, n) / 4, c=c)
    lo = r.integers(int(c.min() * 4), int(c.max() * 4), 60) / 4
    k = r.integers(0, n - 10, 60)
    Z = pd.DataFrame(dict(lo=lo, hi=lo + r.integers(1, 20, 60) / 4, i_known=k, i_exp=np.minimum(k + r.integers(0, 200, 60), n - 1), label='x', kind='hl'),
                     index=np.arange(60) + 1000)
    sig = r.integers(5, n, 800)
    S = pd.DataFrame(dict(side=r.choice([1, -1], 800), i_k0=sig - r.integers(0, 6, 800), i_sig=sig))
    R = vung.zone_at(Z, P, S)
    for s, q in zip(S.itertuples(), R.itertuples()):
        x, best = slice(s.i_k0, s.i_sig + 1), None
        p = c[s.i_sig]
        for z in Z.itertuples():
            if s.i_sig not in range(z.i_known, z.i_exp + 1):
                continue
            if s.side > 0:
                ok, d, pc = min(P['l'][x]) <= z.hi and p >= z.lo, p - z.hi, min(P['l'][x]) < z.lo
            else:
                ok, d, pc = max(P['h'][x]) >= z.lo and p <= z.hi, z.lo - p, max(P['h'][x]) > z.hi
            if ok:
                key = (max(d, 0), min(abs(p - z.lo), abs(p - z.hi)), z.hi - z.lo, z.Index)
                if best is None or key < best[0]:
                    best = (key, pc)
        if best is None:
            assert q.z_id == -1 and not q.z_in and not q.z_pierce
        else:
            assert (q.z_id, q.z_dist, q.z_pierce, q.z_in) == (best[0][3], best[0][0], best[1], best[0][0] == 0)
    assert 100 < (R.z_id >= 0).sum() < 700


def test_zone_dau_vao_rong_va_hong():
    Z = pd.DataFrame(dict(lo=[1.0], hi=[2.0], i_known=[0], i_exp=[5], label=['x'], kind=['hl']))
    P = dict(h=np.ones(5), l=np.ones(5), c=np.ones(5))
    S = pd.DataFrame(dict(side=[1], i_k0=[0], i_sig=[1]))
    assert len(vung.zone_at(Z, P, S[:0])) == 0 and vung.zone_at(Z[:0], P, S).z_id.tolist() == [-1]
    for bad in (dict(side=0), dict(i_k0=2), dict(i_sig=5), dict(i_k0=-1)):
        with pytest.raises(ValueError):
            vung.zone_at(Z, P, S.assign(**bad))


# ================================================================ dữ liệu thật, giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ')
    return D, _dev_end(D)


@need_cache
@pytest.mark.parametrize('tf', [1, 5])
def test_that_su_kien_khop_engine(real, tf):
    """Mọi sự kiện, cả chỉ số nến, đúng bằng chạy thẳng rp.run trên từng đoạn (và bộ đệm không cũ)."""
    D, N = real
    R = vung.range_ctx(D, tf)
    ev, base = R['events'], 0
    for g in np.unique(D.seg[:N]):
        m = np.flatnonzero(D.seg == g)
        if tf == 1:
            a = b = av = m
            B = [('', *x) for x in zip(D.o[m], D.h[m], D.l[m], D.c[m])]
        else:
            M = data.tfbars(D, tf)
            q = np.flatnonzero(D.seg[M['a']] == g)
            q = q[(M['avail'][q] < D.n)]
            q = q[D.seg[M['avail'][q]] == g]
            a, b, av = M['a'][q], M['b'][q], M['avail'][q]
            B = [('', *x) for x in zip(M['o'][q], M['h'][q], M['l'][q], M['c'][q])]
        e = rp.run(B, rp.Params(), 0.25)
        x = [(av[v.bar], v.kind, v.side, v.top / 4, v.bottom / 4, a[v.start], av[v.bar] if v.ref == v.bar else b[v.ref], v.rid + base)
             for v in e.events if av[v.bar] < N]
        y = list(ev[(ev.seg == g) & (ev.j < N)][vung.EV_COLS[:8]].itertuples(index=False, name=None))
        assert len(x) > 100 and x == y
        base += len(e.ranges)


@need_cache
@pytest.mark.parametrize('tf', [1, 5])
def test_that_cat_cut_va_nhat_quan(real, tf):
    D, N = real
    R = vung.range_ctx(D, tf)
    for k in (15000, 15523, 15530, 40003, N):
        d = _cut(D, k)
        Q = vung.range_ctx(d, tf, cache=False)
        same(R, Q, k)
        assert rows(Q['events']) == rows(R['events'][R['events'].j < k])
    consistent(Q, d)


@need_cache
def test_that_zone_khong_nhin_tuong_lai(real):
    """Chụp lại ảnh zone ở 24 nến M30 của giai đoạn học sau khi phá nát mọi dữ liệu từ nến M30 đó trở đi (chỉ chừa giá mở): phải ra
    đúng các zone mà levels_C.pkl nói là còn hạn tại MỌI nến M1 của nến M30 ấy (i_known ≤ i ≤ i_exp)."""
    D, N = real
    keep = list(sys.path)
    try:
        import gen_rc
        L = gen_rc.m30_profile(D)
        Z = vung.zones()
        ks = [k for k, _ in gen_rc.snapshots_list(D) if D.m30_b[k] < N]
        g0 = dict(gen_rc.snapshots_list(D))
        r = np.random.default_rng(11)
        seen = 0
        for k in sorted(r.choice(ks, 24, replace=False)):
            d = types.SimpleNamespace(**D.__dict__)
            for q in ('m30_o', 'm30_h', 'm30_l', 'm30_c'):
                x = getattr(D, q).astype(float).copy()
                x[k + (q == 'm30_o'):] = r.uniform(1000, 90000, len(x) - k - (q == 'm30_o'))
                setattr(d, q, x)
            m = int(np.searchsorted(L[0], k))
            gen_rc.configure(d)
            gen_rc._G.update(D=d, L=(L[0][:m], L[1][:m], L[2][:m]), cache={},
                             ptr=np.searchsorted(L[0][:m], np.arange(len(D.m30_t) + 1)))
            got = sorted({(z['kind'], z['lo'], z['hi']) for z in gen_rc.snapshot(int(k), g0[k])[2]})
            for i in (D.m30_a[k], (D.m30_a[k] + D.m30_b[k]) // 2, D.m30_b[k]):
                A = Z[(Z.i_known <= i) & (i <= Z.i_exp)]
                assert sorted(zip(A.kind, A.lo, A.hi)) == got
            seen += len(got)
        assert seen > 50
    finally:
        sys.path[:] = keep
