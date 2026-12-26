# -*- coding: utf-8 -*-
"""Test lệnh stop vào theo hướng phá vỡ (order='stop'): ca dựng tay, đối chiếu numba / Python,
tính chất trên dữ liệu ngẫu nhiên, và đối chiếu với đường giá từng bước 0,25 điểm."""
import numpy as np
import pytest

import sim
from sim import LOSS, NONE, TIME, WIN
from test_sim import CONFIGS, D, FLAT, NAN, SIG, both, check, none, play, quantize, random_data, random_orders, side, tick_data

E = 101.0                                # giá đặt; s = 2, rr = 2 ⇒ stop-loss 99, đích 105
AWAY = (100, 100.75, 99.5, 100)          # chưa tới giá đặt


def go(sd, bars, px=E, **kw):
    """Viết theo phía buy stop; sd = −1 lật gương thành sell stop. play() đã kiểm luôn numba = Python."""
    return play(sd, bars, limit=px, order='stop', **kw)


# ---------------------------------------------------------------- khớp lệnh

@side
def test_khong_cham_gia_dat(sd):
    none(go(sd, [AWAY] * 6, wait=5))


@side
def test_cham_dung_gia_dat_la_khop(sd):
    both(go(sd, [(100, 101, 99.5, 100.5)]), TIME, -0.5, 1, 1, 101)
    both(go(sd, [(100, 101, 99.5, 100.5)], through=1.0), TIME, -0.5, 1, 1, 101)     # `through` không áp dụng


@side
def test_wait_dem_dung(sd):
    bars = [AWAY, AWAY, (100, 102, 99.5, 102), (102, 105, 101, 105)]
    none(go(sd, bars, wait=2))
    both(go(sd, bars, wait=3), WIN, 4, 3, 4, 101)
    none(go(sd, bars, wait=0))
    mo = [AWAY, (102, 105, 101, 105)]                    # khớp ở giá mở cũng phải trong `wait`
    none(go(sd, mo, wait=1))
    both(go(sd, mo, wait=2), WIN, 3, 2, 2, 102)


@side
def test_khong_vat_qua_phien(sd):
    bars = [AWAY, (100, 105, 100, 105)]
    none(go(sd, bars, sess=[0, 0, 1]))
    both(go(sd, bars), WIN, 4, 2, 2, 101)


@side
def test_dau_vao_khong_hop_le(sd):
    win = [(100, 105, 100, 105)]
    none(go(sd, win, px=NAN))
    none(go(sd, win, sess=[0, 1]))
    none(go(sd, win, t=[0, 301]))
    both(go(sd, win, t=[0, 300]), WIN, 4, 1, 1, 101)
    for s in (0, -1, NAN):
        none(go(sd, win, s=s))
    for i in (-1, 1, 2):
        none(go(sd, win, i=i))


@pytest.mark.parametrize('ham', [sim.run, sim.run_py, sim.run2])
def test_order_la(ham):
    with pytest.raises(ValueError):
        ham(D([SIG, FLAT]), [0], 1, 2.0, entry_px=E, order='market')


# ---------------------------------------------------------------- khớp ở giá mở

@side
def test_mo_cua_ngoai_gia_dat(sd):
    both(go(sd, [(102, 105, 99.25, 104)]), WIN, 3, 1, 1, 102, 0, 0)          # đích vẫn 105
    both(go(sd, [(102, 104.75, 99, 100)]), LOSS, -3, 1, 1, 102, 0, 0)        # stop-loss vẫn 99
    both(go(sd, [(101, 105, 99.25, 104)]), WIN, 4, 1, 1, 101)                # mở cửa đúng giá đặt


@side
def test_mo_cua_ngoai_gia_dat_cham_ca_hai(sd):
    xau, tot = go(sd, [(102, 105, 99, 104)])
    check(xau, LOSS, -3, 1, 1, 102)
    check(tot, WIN, 3, 1, 1, 102)


@side
def test_mo_cua_dung_gia_dat_rau_cham_stop_la_thua_chac(sd):
    # khớp ngay ở giá mở ⇒ râu chắc chắn xảy ra sau lúc khớp
    both(go(sd, [(101, 102, 99, 101)]), LOSS, -2, 1, 1, 101)


@side
@pytest.mark.parametrize('o', [105, 107])
def test_mo_cua_vuot_dich_thi_bo_lenh(sd, o):
    none(go(sd, [(o, 110, 98, 100), (100, 105, 100, 105)]))                  # không chờ khớp lại ở nến sau


@side
def test_mo_cua_sat_dich_van_vao(sd):
    both(go(sd, [(104.75, 105, 104, 105)]), WIN, 0.25, 1, 1, 104.75)


# ---------------------------------------------------------------- nến khớp giữa chừng, theo thứ tự (a)–(f)

@side
@pytest.mark.parametrize('c', [99.25, 105])
def test_a_khong_cham_stop_cham_dich(sd, c):
    both(go(sd, [(100, 105, 99.25, c)]), WIN, 4, 1, 1, 101, 0, 0)


@side
@pytest.mark.parametrize('c', [99, 97])
def test_b_dong_cua_sau_stop(sd, c):
    both(go(sd, [(100, 104.75, 96, c)]), LOSS, -2, 1, 1, 101, 0, 0)


@side
@pytest.mark.parametrize('c', [99, 97])
def test_c_dong_cua_sau_stop_va_cham_dich(sd, c):
    xau, tot = go(sd, [(100, 105, 96, c)])
    check(xau, LOSS, -2, 1, 1, 101)
    check(tot, WIN, 4, 1, 1, 101)


RAU = (100, 102, 99, 101.5)              # râu chạm đúng stop-loss, đóng cửa vẫn ở trên


@side
def test_d_chi_rau_cham_stop(sd):
    xau, tot = go(sd, [RAU, (101.5, 105, 101, 104)])                         # nến sau thắng
    check(xau, LOSS, -2, 1, 1, 101, 0, 0)
    check(tot, WIN, 4, 1, 2, 101, 1, 0)
    xau, tot = go(sd, [RAU, (101.5, 102, 98, 98)])                           # nến sau thua
    check(xau, LOSS, -2, 1, 1, 101)
    check(tot, LOSS, -2, 1, 2, 101, 1, 0)
    xau, tot = go(sd, [RAU])                                                 # hết dữ liệu
    check(xau, LOSS, -2, 1, 1, 101)
    check(tot, TIME, 0.5, 1, 1, 101)


@side
def test_d_tot_giu_lenh_roi_khe_ho_qua_stop_tot_lai_kem_xau(sd):
    """Ngoại lệ của 'tốt ≥ xấu': kịch bản tốt giữ lệnh rồi bị khe hở qua stop-loss."""
    xau, tot = go(sd, [RAU, (96, 97, 95, 96)])
    check(xau, LOSS, -2, 1, 1, 101)
    check(tot, LOSS, -5, 1, 2, 101)


@side
def test_d_mo_cua_da_sau_stop_thi_xau_luon_thua(sd):
    # giá mở 98 đã sau stop-loss 99, bắt buộc xảy ra TRƯỚC khi khớp, nhưng kịch bản xấu vẫn tính thua
    xau, tot = go(sd, [(98, 105, 98, 105)])
    check(xau, LOSS, -2, 1, 1, 101)
    check(tot, WIN, 4, 1, 1, 101)


@side
def test_e_rau_cham_stop_va_cham_dich(sd):
    xau, tot = go(sd, [(100, 105, 99, 103)])
    check(xau, LOSS, -2, 1, 1, 101)
    check(tot, WIN, 4, 1, 1, 101)


@side
def test_f_khong_cham_gi_nen_sau_quyet_dinh(sd):
    k = (100, 104.75, 99.25, 100)
    both(go(sd, [k, (100, 105, 99.25, 105)]), WIN, 4, 1, 2, 101, 3.75, 1)     # mae nến khớp chỉ tính tới giá đóng
    both(go(sd, [k, (100, 104, 99, 99)]), LOSS, -2, 1, 2, 101, 3.75, 1)


# ---------------------------------------------------------------- nến sau, hết giờ

@side
def test_nen_sau_cham_ca_hai(sd):
    xau, tot = go(sd, [(100, 102, 100, 101), (101, 105, 99, 101)])
    check(xau, LOSS, -2, 1, 2, 101)
    check(tot, WIN, 4, 1, 2, 101)


@side
def test_khe_ho_o_nen_sau(sd):
    k = (100, 102, 100, 101)
    both(go(sd, [k, (97, 106, 96, 105)]), LOSS, -4, 1, 2, 101, 1, 0)
    both(go(sd, [k, (107, 108, 98, 99)]), WIN, 6, 1, 2, 101, 1, 0)
    both(go(sd, [k, (99, 106, 99, 105)]), LOSS, -2, 1, 2, 101)
    both(go(sd, [k, (105, 106, 98, 99)]), WIN, 4, 1, 2, 101)


@side
def test_het_max_bars_va_het_phien(sd):
    bars = [AWAY, (100, 102, 100, 101), (101, 103, 100, 102), (102, 106, 102, 106)]
    both(go(sd, bars, max_bars=2), TIME, 1, 2, 3, 101, 2, 1)                  # đếm từ nến khớp
    both(go(sd, bars, max_bars=1), TIME, 0, 2, 2, 101)
    both(go(sd, bars, max_bars=3), WIN, 4, 2, 4, 101)
    both(go(sd, bars, sess=[0, 0, 0, 0, 1]), TIME, 1, 2, 3, 101)
    both(go(sd, bars[:3]), TIME, 1, 2, 3, 101)


# ---------------------------------------------------------------- dữ liệu ngẫu nhiên

@pytest.fixture(scope='module', params=range(len(CONFIGS)))
def rnd(request):
    k = request.param
    d = random_data(k)
    i, sd, s, _ = random_orders(d, k)
    g = np.random.default_rng(k + 2000)
    ref = d.c[np.clip(i, 0, len(d.o) - 1)]
    epx = np.where(g.random(len(i)) < 0.03, NAN, ref + sd * quantize(g.uniform(-2, 5, len(i))))
    kw = dict(CONFIGS[k], entry_px=epx, order='stop')
    return dict(d=d, i=i, sd=sd, s=s, epx=epx, kw=kw,
                xau=sim.run(d, i, sd, s, optimistic=False, **kw), tot=sim.run(d, i, sd, s, optimistic=True, **kw))


@pytest.mark.parametrize('ten, opt', [('xau', False), ('tot', True)])
def test_numba_trung_python(rnd, ten, opt):
    b = sim.run_py(rnd['d'], rnd['i'], rnd['sd'], rnd['s'], optimistic=opt, **rnd['kw'])
    assert (b['res'] > 0).sum() > 500 and len(np.unique(b['res'])) == 4
    for k in sim.KEYS:
        np.testing.assert_array_equal(rnd[ten][k], b[k], err_msg=k)


@pytest.mark.parametrize('ten', ['xau', 'tot'])
def test_pnl_va_gia_khop_dung_muc(rnd, ten):
    r, sd, d, f = rnd[ten], rnd['sd'], rnd['d'], rnd[ten]['res'] > 0
    S, T = rnd['epx'] - sd * rnd['s'], rnd['epx'] + sd * rnd['s'] * rnd['kw']['rr']
    o, of = d.o[r['i_exit']], d.o[r['i_fill']]
    np.testing.assert_array_equal(r['fill'][f], np.where(sd * (of - rnd['epx']) >= 0, of, rnd['epx'])[f])
    assert (sd * (T - r['fill']))[f].min() > 0
    later = r['i_exit'] > r['i_fill']
    gap_s, gap_t = later & (sd * (o - S) <= 1e-9), later & (sd * (o - T) >= -1e-9)
    w, x, h = (r['res'] == v for v in (WIN, LOSS, TIME))
    for m, px in ((w & ~gap_t, T), (w & gap_t, o), (x & ~gap_s, S), (x & gap_s, o), (h, d.c[r['i_exit']])):
        np.testing.assert_allclose(r['pnl'][m], (sd * (px - r['fill']))[m], atol=1e-9)
    assert (r['mfe'][f] >= 0).all() and (r['mae'][f] >= 0).all()
    assert (d.sess[r['i_exit'][f]] == d.sess[rnd['i'][f]]).all()
    assert (r['i_exit'][f] - r['i_fill'][f] < rnd['kw']['max_bars']).all()
    assert (r['i_fill'][f] - rnd['i'][f] <= rnd['kw']['wait']).all()


def test_quan_he_hai_kich_ban(rnd):
    p, q = rnd['xau'], rnd['tot']
    for k in ('i_fill', 'fill'):
        np.testing.assert_array_equal(p[k], q[k])
    f = p['res'] > 0
    np.testing.assert_array_equal(f, q['res'] > 0)
    assert (q['res'][p['res'] == WIN] == WIN).all() and (p['res'][q['res'] == LOSS] == LOSS).all()
    # ngoại lệ có tên: tốt giữ lệnh qua nến khớp rồi thua, chỉ có thể tệ hơn xấu do khe hở qua stop-loss
    S = rnd['epx'] - rnd['sd'] * rnd['s']
    ngoai_le = (q['res'] == LOSS) & (q['i_exit'] > p['i_exit']) & (rnd['sd'] * (rnd['d'].o[q['i_exit']] - S) < 0)
    m = f & ~ngoai_le
    assert (q['pnl'][m] >= p['pnl'][m] - 1e-9).all()


@pytest.mark.parametrize('ten, opt', [('xau', False), ('tot', True)])
def test_khong_nhin_truoc(rnd, ten, opt):
    d, r = rnd['d'], rnd[ten]
    for m in (2, 137, 1500, 2503, 4999):
        cut = D(np.c_[d.o, d.h, d.l, d.c][:m], d.sess[:m], d.t[:m])
        b = sim.run(cut, rnd['i'], rnd['sd'], rnd['s'], optimistic=opt, **rnd['kw'])
        k = r['i_exit'] < m - 1
        k &= (r['res'] > 0) | (rnd['i'] + rnd['kw']['wait'] < m)
        for key in sim.KEYS:
            np.testing.assert_array_equal(r[key][k], b[key][k], err_msg=f'{key} m={m}')


def test_run2_truyen_dung_order(rnd):
    T = sim.run2(rnd['d'], rnd['i'], rnd['sd'], rnd['s'], **rnd['kw'])
    for duoi, r in (('p', rnd['xau']), ('o', rnd['tot'])):
        for k in ('res', 'pnl', 'i_exit'):
            np.testing.assert_array_equal(T[f'{k}_{duoi}'].values, r[k])
    np.testing.assert_array_equal(T.fill.values, rnd['xau']['fill'])


# ---------------------------------------------------------------- đối chiếu với đường giá từng tick

def tick_truth_stop(P, sess, i, sd, px, s, rr, wait, max_bars):
    """Chấm thật theo tick -> (res, pnl, i_fill, i_exit, fill)."""
    n, k = P.shape
    khong = (NONE, NAN, -1, -1, NAN)
    S, T = px - sd * s, px + sd * rr * s
    if i + 1 >= n or sess[i + 1] != sess[i]:
        return khong
    fill, jf = None, -1
    for j in range(i + 1, n):
        if sess[j] != sess[i] or (fill is None and j - i > wait):
            return khong
        for q in range(k):
            x = P[j, q]
            if fill is None:
                if sd * (x - px) < 0:
                    continue
                fill, jf = (x if q == 0 else px), j
                if sd * (fill - T) >= 0:
                    return khong
            if sd * (x - S) <= 0:
                return LOSS, sd * ((x if q == 0 else S) - fill), jf, j, fill
            if sd * (x - T) >= 0:
                return WIN, sd * ((x if q == 0 else T) - fill), jf, j, fill
        if fill is not None and (j == n - 1 or sess[j + 1] != sess[j] or j - jf + 1 >= max_bars):
            return TIME, sd * (P[j, -1] - fill), jf, j, fill
    return khong


@pytest.mark.parametrize('seed', [11, 12, 13])
@pytest.mark.parametrize('rr', [1.0, 2.0, 3.0])
@pytest.mark.parametrize('jump', [False, True], ids=['lien_mach', 'co_khe_ho'])
def test_ket_qua_that_nam_giua_hai_kich_ban(jump, rr, seed):
    P, d = tick_data(seed, 1500, 60, jump)
    g = np.random.default_rng(seed + 50)
    m = 2000
    i, sd, s = g.integers(0, 1500, m), g.choice([-1, 1], m), g.choice([0.75, 1, 1.5, 2, 3], m)
    epx = d.c[i] + sd * quantize(g.uniform(-0.5, 3, m))
    kw = dict(rr=rr, wait=6, max_bars=15)
    T = sim.run2(d, i, sd, s, entry_px=epx, order='stop', **kw)
    res, pnl, jf, ex, fill = (np.array(v) for v in zip(*[tick_truth_stop(P, d.sess, *a, **kw)
                                                         for a in zip(i, sd, epx, s)]))
    np.testing.assert_array_equal(jf, T.i_fill)
    np.testing.assert_array_equal(fill, T.fill)
    np.testing.assert_array_equal(res > 0, T.res_p > 0)
    f, sure = res > 0, T.sure.values
    xau, tot = T.res_p.values, T.res_o.values
    assert f.sum() > 700 and (f & ~sure).sum() > 100
    np.testing.assert_array_equal(res[sure], xau[sure])
    np.testing.assert_array_equal(ex[sure], T.i_exit_p[sure])
    np.testing.assert_allclose(pnl[sure], T.pnl_p[sure], atol=1e-9)
    assert (tot[res == WIN] == WIN).all()                # thắng thật ⇒ kịch bản tốt thắng
    assert (xau[res == LOSS] == LOSS).all()              # thua thật ⇒ kịch bản xấu thua
    assert (res[xau == WIN] == WIN).all()                # xấu thắng ⇒ thắng thật
    assert (res[tot == LOSS] == LOSS).all()              # tốt thua ⇒ thua thật
    # hai phía của phần mơ hồ đều xảy ra thật, tức là luật không thận trọng / lạc quan thừa một cách hệ thống
    mo = f & ~sure
    assert (res[mo] == WIN).any() and (res[mo] == LOSS).any()
    if not jump:
        assert (T.pnl_p[f] <= pnl[f] + 1e-9).all() and (pnl[f] <= T.pnl_o[f] + 1e-9).all()
