# -*- coding: utf-8 -*-
"""Test bộ chấm lệnh sim.py: ca dựng tay, đối chiếu numba / Python, tính chất trên dữ liệu ngẫu nhiên,
và đối chiếu với đường giá từng bước 0,25 điểm (biết chắc thứ tự stop / đích)."""
import numpy as np
import pytest

import sim
from sim import LOSS, NONE, TIME, WIN

NAN = np.nan
BASE = 100.0


class D:
    """Bộ nến giả: đúng các thuộc tính mà sim cần."""

    def __init__(self, bars, sess=None, t=None):
        a = np.array(bars, float).reshape(-1, 4)
        self.o, self.h, self.l, self.c = (a[:, k].copy() for k in range(4))
        n = len(a)
        self.t = np.arange(n, dtype=np.int64) * 60 if t is None else np.array(t, np.int64)
        self.sess = np.zeros(n, np.int64) if sess is None else np.array(sess, np.int64)
        assert (self.h >= np.maximum(self.o, self.c)).all() and (self.l <= np.minimum(self.o, self.c)).all()


def flip(p):
    return 2 * BASE - p


SIG = (100, 100.5, 99.5, 100)            # nến tín hiệu, luôn ở chỉ số 0
FLAT = (100, 101, 99, 100)               # nến không chạm S = 98 / T = 104


def play(sd, bars, limit=None, s=2.0, rr=2.0, sess=None, t=None, i=0, **kw):
    """Mọi ca viết theo phía BUY; sd = −1 thì lật gương giá quanh 100 để thành ca SELL.

    Trả về (xấu, tốt), mỗi cái là dict có fill đã lật lại về phía buy. Bản numba và Python phải trùng nhau."""
    bars = [SIG] + list(bars)
    if sd < 0:
        bars = [(flip(o), flip(l), flip(h), flip(c)) for o, h, l, c in bars]
    d = D(bars, sess, t)
    epx = None if limit is None else (limit if sd > 0 else flip(limit))
    out = []
    for opt in (False, True):
        a = sim.run(d, [i], sd, s, rr=rr, entry_px=epx, optimistic=opt, **kw)
        b = sim.run_py(d, [i], sd, s, rr=rr, entry_px=epx, optimistic=opt, **kw)
        for k in sim.KEYS:
            np.testing.assert_array_equal(a[k], b[k], err_msg=k)
        r = {k: a[k][0] for k in sim.KEYS}
        if sd < 0:
            r['fill'] = flip(r['fill'])
        out.append(r)
    return out


def check(r, res, pnl, i_fill, i_exit, fill, mfe=None, mae=None):
    assert (r['res'], r['i_fill'], r['i_exit']) == (res, i_fill, i_exit)
    assert r['pnl'] == pytest.approx(pnl)
    assert r['fill'] == pytest.approx(fill)
    if mfe is not None:
        assert r['mfe'] == pytest.approx(mfe)
    if mae is not None:
        assert r['mae'] == pytest.approx(mae)


def both(rs, *a, **k):
    for r in rs:
        check(r, *a, **k)


def none(rs):
    for r in rs:
        assert (r['res'], r['i_fill'], r['i_exit']) == (NONE, -1, -1)
        assert all(np.isnan(r[k]) for k in ('pnl', 'mfe', 'mae', 'fill'))


side = pytest.mark.parametrize('sd', [1, -1], ids=['buy', 'sell'])


# ---------------------------------------------------------------- lệnh market: S = 98, T = 104

@side
def test_market_thang_chac(sd):
    both(play(sd, [FLAT, (100, 104, 99.5, 103)]), WIN, 4, 1, 2, 100, 1, 1)


@side
def test_market_thang_ngay_nen_vao(sd):
    both(play(sd, [(100, 105, 99, 104)]), WIN, 4, 1, 1, 100, 0, 0)


@side
def test_market_thua_chac(sd):
    both(play(sd, [FLAT, (100, 103, 98, 99)]), LOSS, -2, 1, 2, 100, 1, 1)


@side
def test_market_thua_ngay_nen_vao(sd):
    both(play(sd, [(100, 103.75, 97, 99)]), LOSS, -2, 1, 1, 100, 0, 0)


@side
def test_market_thieu_mot_tick_thi_chua_cham(sd):
    both(play(sd, [(100, 103.75, 98.25, 100)]), TIME, 0, 1, 1, 100)


@side
@pytest.mark.parametrize('truoc', [0, 1])
def test_market_mot_nen_cham_ca_hai(sd, truoc):
    xau, tot = play(sd, [FLAT] * truoc + [(100, 105, 97, 100)])
    check(xau, LOSS, -2, 1, 1 + truoc, 100)
    check(tot, WIN, 4, 1, 1 + truoc, 100)


@side
def test_market_khe_ho_vuot_stop(sd):
    # nến sau hồi lên chạm cả đích cũng không cứu được: đã thoát ở giá mở
    both(play(sd, [FLAT, (96, 105, 95, 104)]), LOSS, -4, 1, 2, 100, 1, 1)


@side
def test_market_khe_ho_vuot_dich(sd):
    both(play(sd, [FLAT, (106, 107, 97, 98)]), WIN, 6, 1, 2, 100, 1, 1)


@side
def test_market_mo_cua_dung_muc(sd):
    both(play(sd, [FLAT, (98, 105, 97, 100)]), LOSS, -2, 1, 2, 100)
    both(play(sd, [FLAT, (104, 105, 97, 100)]), WIN, 4, 1, 2, 100)


@side
def test_market_het_max_bars(sd):
    bars = [FLAT, FLAT, (100, 102, 99, 101), (100, 110, 100, 110)]
    both(play(sd, bars, max_bars=3), TIME, 1, 1, 3, 100)       # đếm cả nến vào lệnh
    both(play(sd, bars, max_bars=4), WIN, 4, 1, 4, 100)
    both(play(sd, bars, max_bars=1), TIME, 0, 1, 1, 100)


@side
def test_market_het_phien_va_het_du_lieu(sd):
    bars = [FLAT, (100, 101, 99, 99.5), (100, 110, 100, 110)]
    both(play(sd, bars, sess=[0, 0, 0, 1]), TIME, -0.5, 1, 2, 100)
    both(play(sd, bars[:2]), TIME, -0.5, 1, 2, 100)


@side
def test_nen_ke_khong_hop_le(sd):
    win = [(100, 110, 100, 110)]
    for lim in (None, 100):
        none(play(sd, win, limit=lim, sess=[0, 1]))
        none(play(sd, win, limit=lim, t=[0, 301]))
        both(play(sd, win, limit=lim, t=[0, 300]), WIN, 4, 1, 1, 100)


@side
@pytest.mark.parametrize('s', [0, -1, NAN])
def test_stop_khong_duong(sd, s):
    none(play(sd, [FLAT], s=s))
    none(play(sd, [FLAT], s=s, limit=100))


@side
@pytest.mark.parametrize('i', [1, 2, -1])
def test_tin_hieu_o_cuoi_hoac_ngoai_mang(sd, i):
    none(play(sd, [FLAT], i=i))
    none(play(sd, [FLAT], i=i, limit=100))


# ---------------------------------------------------------------- lệnh limit: L = 99, S = 97, T = 103

L = 99.0
AWAY = (101, 102, 100, 101)              # chưa về tới limit


@side
def test_limit_wait_dem_dung(sd):
    bars = [AWAY, AWAY, (101, 101, 98.5, 100), (100, 103, 99, 103)]      # nến 3 mới xuyên limit
    none(play(sd, bars, limit=L, wait=2))
    both(play(sd, bars, limit=L, wait=3), WIN, 4, 3, 4, 99)
    none(play(sd, [AWAY] * 5, limit=L, wait=3))
    none(play(sd, bars, limit=L, wait=0))


@side
def test_limit_wait_dem_dung_khi_khop_gia_mo(sd):
    bars = [AWAY, (98.5, 103, 98, 102)]
    none(play(sd, bars, limit=L, wait=1))
    both(play(sd, bars, limit=L, wait=2), WIN, 4.5, 2, 2, 98.5)


@side
def test_limit_through(sd):
    def go(low, **kw):
        return play(sd, [(101, 101, low, 100)], limit=L, **kw)
    none(go(99.0))                                      # chạm đúng giá, không xuyên
    both(go(98.75), TIME, 1, 1, 1, 99)                  # xuyên đúng 1 tick
    none(go(98.75, through=0.5))
    both(go(98.5, through=0.5), TIME, 1, 1, 1, 99)
    both(go(99.0, through=0.0), TIME, 1, 1, 1, 99)


@side
def test_limit_mo_cua_tot_hon(sd):
    # khớp 98 nhưng stop vẫn 97, đích vẫn 103 (không phải 96 / 102)
    both(play(sd, [(98, 102.5, 97.25, 100), (100, 103, 100, 103)], limit=L), WIN, 5, 1, 2, 98, 4.5, 0.75)
    both(play(sd, [(98, 102.5, 97, 100)], limit=L), LOSS, -1, 1, 1, 98)
    # nến khớp ở giá mở, chạm cả hai: xấu thua, tốt thắng
    xau, tot = play(sd, [(98, 103, 97, 100)], limit=L)
    check(xau, LOSS, -1, 1, 1, 98)
    check(tot, WIN, 5, 1, 1, 98)


@side
def test_limit_mo_cua_dung_gia_limit(sd):
    # khớp ngay ở giá mở, không cần xuyên `through`, và cả nến tính là sau khi khớp
    both(play(sd, [(99, 103, 99, 101)], limit=L), WIN, 4, 1, 1, 99)


@side
@pytest.mark.parametrize('o', [97, 95])
def test_limit_mo_cua_sau_stop(sd, o):
    both(play(sd, [(o, 110, o, 110)], limit=L), LOSS, 0, 1, 1, o, 0, 0)


@side
def test_limit_giua_nen_cham_stop(sd):
    both(play(sd, [(101, 102.75, 97, 98)], limit=L), LOSS, -2, 1, 1, 99, 0, 0)


@side
@pytest.mark.parametrize('c', [98, 103.5])
def test_limit_giua_nen_cham_stop_va_dich(sd, c):
    xau, tot = play(sd, [(101, 104, 96, c)], limit=L)
    check(xau, LOSS, -2, 1, 1, 99)
    check(tot, WIN, 4, 1, 1, 99)


@side
@pytest.mark.parametrize('c', [103, 104])
def test_limit_giua_nen_dong_cua_qua_dich(sd, c):
    both(play(sd, [(101, 104, 98, c)], limit=L), WIN, 4, 1, 1, 99)


@side
def test_limit_giua_nen_chi_dinh_cham_dich(sd):
    k = (101, 104, 98, 100)
    xau, tot = play(sd, [k, (100, 103, 99.5, 102)], limit=L)              # nến sau thắng
    check(xau, WIN, 4, 1, 2, 99, 1, 1)
    check(tot, WIN, 4, 1, 1, 99, 0, 0)
    xau, tot = play(sd, [k, (100, 102, 97, 98)], limit=L)                 # nến sau thua
    check(xau, LOSS, -2, 1, 2, 99, 1, 1)
    check(tot, WIN, 4, 1, 1, 99)
    xau, tot = play(sd, [k], limit=L)                                     # hết dữ liệu
    check(xau, TIME, 1, 1, 1, 99)
    check(tot, WIN, 4, 1, 1, 99)


@side
def test_limit_giu_lenh_roi_khe_ho_qua_dich_xau_lai_hon_tot(sd):
    """Ngoại lệ duy nhất của 'tốt ≥ xấu': kịch bản xấu giữ lệnh rồi được khe hở qua đích."""
    xau, tot = play(sd, [(101, 104, 98, 100), (106, 107, 105, 106)], limit=L)
    check(xau, WIN, 7, 1, 2, 99)
    check(tot, WIN, 4, 1, 1, 99)


@side
def test_limit_khe_ho_o_nen_sau(sd):
    both(play(sd, [(101, 101, 98, 100), (95, 104, 94, 100)], limit=L), LOSS, -4, 1, 2, 99)


@side
def test_limit_khong_cho_vat_sang_phien_khac(sd):
    bars = [AWAY, (101, 101, 98, 100), (100, 103, 100, 103)]
    none(play(sd, bars, limit=L, sess=[0, 0, 1, 1]))
    both(play(sd, bars, limit=L), WIN, 4, 2, 3, 99)


@side
def test_limit_max_bars_dem_tu_nen_khop(sd):
    bars = [AWAY, AWAY, (101, 101, 98, 100), (100, 102, 99, 101), (101, 110, 101, 110)]
    both(play(sd, bars, limit=L, max_bars=2), TIME, 2, 3, 4, 99)


# ---------------------------------------------------------------- mfe / mae

@side
def test_mfe_mae_chi_cong_nen_truoc_nen_thoat(sd):
    bars = [(100, 101, 99.5, 100), (100, 103, 98.5, 101), (101, 102, 98.25, 99), (99, 103.5, 90, 91)]
    both(play(sd, bars), LOSS, -2, 1, 4, 100, 3, 1.75)


@side
def test_mfe_nen_khop_giua_chung_tinh_tu_gia_dong(sd):
    # đỉnh 102,5 có thể xảy ra trước lúc khớp ⇒ chỉ tính tới giá đóng 100; đáy chắc chắn sau lúc khớp
    both(play(sd, [(101, 102.5, 98, 100), (100, 100, 96, 96)], limit=L), LOSS, -2, 1, 2, 99, 1, 1)
    # đóng cửa dưới giá khớp ⇒ mfe = 0, không âm
    both(play(sd, [(101, 102.5, 98, 98.5), (98.5, 99, 96, 96)], limit=L), LOSS, -2, 1, 2, 99, 0, 1)


@side
def test_mfe_mae_khi_het_gio_dang_gom_ca_nen_thoat(sd):
    """Ghim hành vi HIỆN TẠI: mã 4 thoát ở giá đóng nên nến thoát vẫn được cộng, khác câu chữ docstring."""
    both(play(sd, [FLAT, (100, 103, 98.5, 101)]), TIME, 1, 1, 2, 100, 3, 1.5)


# ---------------------------------------------------------------- dữ liệu ngẫu nhiên

def quantize(x):
    return np.round(np.asarray(x) * 4) / 4


def random_data(seed, n=5000):
    """Nến M1 đi ngẫu nhiên: nhiều phiên, khe hở giá lẫn khe hở thời gian."""
    g = np.random.default_rng(seed)
    dt = np.where(g.random(n) < 0.02, g.choice([120, 300, 360, 1800], n), 60)
    sess = np.cumsum(g.random(n) < 0.005)
    gap = np.where(g.random(n) < 0.15, g.normal(0, 4, n), 0)
    body, up, dn = g.normal(0, 2, n), g.exponential(1.2, n), g.exponential(1.2, n)
    c = np.cumsum(gap + body) + 20000
    o = c - body
    o, c = quantize(o), quantize(c)
    h, l = quantize(np.maximum(o, c) + up), quantize(np.minimum(o, c) - dn)
    return D(np.c_[o, h, l, c], sess=sess, t=np.cumsum(dt))


def random_orders(d, seed, m=3000):
    g = np.random.default_rng(seed + 1000)
    i = g.integers(-1, len(d.o) + 1, m)
    sd = g.choice([-1, 1], m)
    s = g.choice([0.0, 0.5, 1, 1.75, 2, 3, 4], m, p=[.02, .14, .18, .16, .2, .15, .15])
    ref = d.c[np.clip(i, 0, len(d.o) - 1)]
    epx = np.where(g.random(m) < 0.35, NAN, ref - sd * quantize(g.uniform(-2, 5, m)))
    return i, sd, s, epx


CONFIGS = [dict(rr=2.0, wait=10, max_bars=120, through=0.25), dict(rr=1.0, wait=1, max_bars=5, through=0.0),
           dict(rr=3.5, wait=30, max_bars=1, through=0.5), dict(rr=0.5, wait=3, max_bars=20, through=0.25),
           dict(rr=4.0, wait=5, max_bars=1000, through=1.0)]


@pytest.fixture(scope='module', params=range(len(CONFIGS)))
def rnd(request):
    k = request.param
    d = random_data(k)
    i, sd, s, epx = random_orders(d, k)
    kw = dict(CONFIGS[k], entry_px=epx)
    return dict(d=d, i=i, sd=sd, s=s, epx=epx, kw=kw,
                xau=sim.run(d, i, sd, s, optimistic=False, **kw), tot=sim.run(d, i, sd, s, optimistic=True, **kw))


@pytest.mark.parametrize('ten, opt', [('xau', False), ('tot', True)])
def test_numba_trung_python(rnd, ten, opt):
    b = sim.run_py(rnd['d'], rnd['i'], rnd['sd'], rnd['s'], optimistic=opt, **rnd['kw'])
    assert (b['res'] > 0).sum() > 500 and len(np.unique(b['res'])) == 4      # dữ liệu có đủ mọi mã
    for k in sim.KEYS:
        np.testing.assert_array_equal(rnd[ten][k], b[k], err_msg=k)


def levels(R, r):
    """Stop, đích và cờ 'thoát ở giá mở do khe hở' tính độc lập với sim."""
    ref = np.where(np.isnan(R['epx']), r['fill'], R['epx'])
    S, T = ref - R['sd'] * R['s'], ref + R['sd'] * R['s'] * R['kw']['rr']
    o = R['d'].o[r['i_exit']]
    later = r['i_exit'] > r['i_fill']
    return S, T, later & (R['sd'] * (o - S) <= 1e-9), later & (R['sd'] * (o - T) >= -1e-9), o


def test_tot_khong_kem_xau(rnd):
    p, q = rnd['xau'], rnd['tot']
    f = p['res'] > 0
    _, _, _, gap_win, _ = levels(rnd, p)
    # ngoại lệ có tên: xấu giữ lệnh rồi thắng bằng khe hở qua đích, trong khi tốt đã chốt đúng đích
    ngoai_le = gap_win & (p['res'] == WIN) & (q['res'] == WIN) & (q['i_exit'] == q['i_fill']) & (p['i_exit'] > q['i_exit'])
    assert (q['pnl'][f & ~ngoai_le] >= p['pnl'][f & ~ngoai_le] - 1e-9).all()
    assert (q['i_exit'] <= p['i_exit']).all()
    assert (q['res'][p['res'] == WIN] == WIN).all()


def test_khop_khong_phu_thuoc_kich_ban(rnd):
    p, q = rnd['xau'], rnd['tot']
    np.testing.assert_array_equal(p['res'] > 0, q['res'] > 0)
    np.testing.assert_array_equal(p['i_fill'], q['i_fill'])
    np.testing.assert_array_equal(p['fill'], q['fill'])


@pytest.mark.parametrize('ten', ['xau', 'tot'])
def test_pnl_dung_muc(rnd, ten):
    r, sd = rnd[ten], rnd['sd']
    S, T, gap_s, gap_t, o = levels(rnd, r)
    w, x, h = r['res'] == WIN, r['res'] == LOSS, r['res'] == TIME
    sau_stop = x & (sd * (r['fill'] - S) <= 1e-9)
    assert (r['pnl'][sau_stop] == 0).all()
    for m, px in ((w & ~gap_t, T), (w & gap_t, o), (x & ~gap_s & ~sau_stop, S), (x & gap_s, o),
                  (h, rnd['d'].c[r['i_exit']])):
        np.testing.assert_allclose(r['pnl'][m], (sd * (px - r['fill']))[m], atol=1e-9)
    f = r['res'] > 0
    assert (r['mfe'][f] >= 0).all() and (r['mae'][f] >= 0).all()
    assert (rnd['d'].sess[r['i_exit'][f]] == rnd['d'].sess[rnd['i'][f]]).all()
    assert (r['i_exit'][f] - r['i_fill'][f] < rnd['kw']['max_bars']).all()


@pytest.mark.parametrize('ten, opt', [('xau', False), ('tot', True)])
def test_khong_nhin_truoc(rnd, ten, opt):
    d, r = rnd['d'], rnd[ten]
    for m in (2, 137, 1500, 2503, 4999):
        cut = D(np.c_[d.o, d.h, d.l, d.c][:m], d.sess[:m], d.t[:m])
        b = sim.run(cut, rnd['i'], rnd['sd'], rnd['s'], optimistic=opt, **rnd['kw'])
        k = r['i_exit'] < m - 1
        for key in sim.KEYS:
            np.testing.assert_array_equal(r[key][k], b[key][k], err_msg=f'{key} m={m}')


def test_run2_va_summary(rnd):
    kw = dict(rnd['kw'])
    T = sim.run2(rnd['d'], rnd['i'], rnd['sd'], rnd['s'], cost=0.5, **kw)
    p, q = rnd['xau'], rnd['tot']
    for col, v in dict(res_p=p['res'], pnl_p=p['pnl'], i_exit_p=p['i_exit'], res_o=q['res'], pnl_o=q['pnl'],
                       i_exit_o=q['i_exit'], i_fill=p['i_fill'], fill=p['fill'], mfe=p['mfe'], mae=p['mae']).items():
        np.testing.assert_array_equal(T[col].values, v, err_msg=col)
    np.testing.assert_array_equal(T.sure.values, (p['res'] == q['res']) & (p['i_exit'] == q['i_exit']))
    np.testing.assert_array_equal(T.pnl_p[T.sure].values, T.pnl_o[T.sure].values)
    f = T.res_p > 0
    np.testing.assert_allclose(T.R_p[f], (p['pnl'][f] - 0.5) / rnd['s'][f])
    np.testing.assert_allclose(T.R_o[f], (q['pnl'][f] - 0.5) / rnd['s'][f])
    assert T.R_p[~f].isna().all() and T.R_o[~f].isna().all()

    d = sim.summary(T, 'x', days=10)
    F = T[f]
    assert d['label'] == 'x' and d['n'] == len(F) and d['per_day'] == len(F) / 10
    het_gio = (F.sure & (F.res_p == TIME)).mean()
    assert d['win'] + d['loss'] + d['amb'] + het_gio == pytest.approx(1)
    assert d['win'] <= d['wr_lo'] <= d['wr_hi'] <= d['win'] + d['amb'] + 1e-12
    assert d['wr_sure'] == pytest.approx(d['win'] / (d['win'] + d['loss']))
    assert d['R_lo'] == pytest.approx(F.R_p.mean()) and d['R_hi'] == pytest.approx(F.R_o.mean())


def test_summary_khong_co_lenh_khop():
    T = sim.run2(D([SIG, FLAT]), [1], 1, 2.0)
    assert sim.summary(T, 'rong') == dict(label='rong', n=0)


# ---------------------------------------------------------------- đối chiếu với đường giá từng tick

def tick_data(seed, n, k, jump):
    """Đường giá bước 0,25 điểm, k bước mỗi nến; `jump` = có khe hở giữa hai nến hay không."""
    g = np.random.default_rng(seed)
    step = g.choice([-0.25, 0.25], (n, k))
    step[:, 0] = g.choice([-1.5, -0.25, 0, 0.25, 1.5], n) if jump else 0.0
    P = 20000 + np.cumsum(step.ravel()).reshape(n, k)
    return P, D(np.c_[P[:, 0], P.max(1), P.min(1), P[:, -1]], sess=np.arange(n) // 97)


def tick_truth(P, sess, i, sd, epx, s, rr, wait, max_bars, through):
    """Chấm lệnh trên từng tick theo đúng luật khớp của docstring -> (res, pnl, i_exit)."""
    n, k = P.shape
    if i + 1 >= n or sess[i + 1] != sess[i]:
        return NONE, NAN, -1
    fill, jf = None, -1
    for j in range(i + 1, n):
        if sess[j] != sess[i]:
            return NONE, NAN, -1                         # chưa khớp mà hết phiên
        if fill is None and j - i > wait and not np.isnan(epx):
            return NONE, NAN, -1
        for q in range(k):
            x = P[j, q]
            if fill is None:
                if np.isnan(epx):
                    fill, jf, ref = x, j, x
                elif q == 0 and sd * (x - epx) <= 0:
                    fill, jf, ref = x, j, epx
                elif sd * (x - epx) <= -through:
                    fill, jf, ref = epx, j, epx
                else:
                    continue
                S, T = ref - sd * s, ref + sd * rr * s
                if sd * (fill - S) <= 0:
                    return LOSS, 0.0, j
            if sd * (x - S) <= 0:
                return LOSS, sd * ((x if q == 0 else S) - fill), j
            if sd * (x - T) >= 0:
                return WIN, sd * ((x if q == 0 else T) - fill), j
        if fill is not None and (j == n - 1 or sess[j + 1] != sess[j] or j - jf + 1 >= max_bars):
            return TIME, sd * (P[j, -1] - fill), j
    return NONE, NAN, -1


@pytest.mark.parametrize('jump', [False, True])
def test_ket_qua_that_nam_giua_hai_kich_ban(jump):
    P, d = tick_data(7, 1500, 60, jump)
    g = np.random.default_rng(8)
    m = 1500
    i, sd, s = g.integers(0, 1500, m), g.choice([-1, 1], m), g.choice([0.75, 1, 1.5, 2, 3], m)
    epx = np.where(g.random(m) < 0.3, NAN, d.c[i] - sd * quantize(g.uniform(-0.5, 3, m)))
    kw = dict(rr=2.0, wait=6, max_bars=15, through=0.25)
    T = sim.run2(d, i, sd, s, entry_px=epx, **kw)
    th = [tick_truth(P, d.sess, *a, **kw) for a in zip(i, sd, epx, s)]
    res, pnl, ex = (np.array(v) for v in zip(*th))
    np.testing.assert_array_equal(res > 0, T.res_p > 0)
    f, sure = res > 0, T.sure.values
    assert f.sum() > 500 and (~sure).sum() > 30
    # lệnh "chắc chắn" phải trùng khít với kết quả thật
    np.testing.assert_array_equal(res[sure], T.res_p[sure])
    np.testing.assert_array_equal(ex[sure], T.i_exit_p[sure])
    np.testing.assert_allclose(pnl[sure], T.pnl_p[sure], atol=1e-9)
    # lệnh mơ hồ: thắng thật nằm giữa hai kịch bản
    assert (res[T.res_p == WIN] == WIN).all() and (T.res_o[res == WIN] == WIN).all()
    if not jump:
        assert (T.pnl_p[f] <= pnl[f] + 1e-9).all() and (pnl[f] <= T.pnl_o[f] + 1e-9).all()
