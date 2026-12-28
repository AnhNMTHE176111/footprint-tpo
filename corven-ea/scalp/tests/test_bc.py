# -*- coding: utf-8 -*-
"""Test bc.py (SPEC-BAN6 mục 4). Ca dựng tay viết cho BUY rồi lật gương sang sell; bản đối chiếu viết lại từng dòng bằng Python thuần theo
lời SPEC. Dữ liệu thật chỉ xét giai đoạn học; không chấm lệnh nào."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import cau_truc
import v5
import vung
from vung import data
from test_trap import need_cache, side, _dev_end, _cut

NAN = np.nan
N_BAR, J = 12, 10                                    # số nến của ca dựng tay, nến xác nhận mặc định
GIA = ['strong', 'weak', 'leg_ext', 'z_lo', 'z_hi', 'rg_top', 'rg_bot', 'lb_edge']      # cột giá thô: lật gương thì đổi dấu
DAU = ['tr', 'lb_side']                              # cột mang dấu gốc


# ================================================================ công cụ
def arr(v, dt=float):
    return np.full(N_BAR, v, dt)


def T_(trend=0, n_brk=0, kind=0, strong=NAN, weak=NAN, wb=-1):
    return dict(trend=arr(trend, np.int64), n_brk=arr(n_brk, np.int64), brk_kind=arr(kind, np.int64), strong=arr(strong), weak=arr(weak),
                weak_bar=arr(wb, np.int64), strong_bar=arr(0, np.int64), leg_ext=arr(weak))


def R_(busy=False, state=-1, top=NAN, bot=NAN, pos=NAN, lb=None):
    """lb = dict(side, edge, other, j, conf, back, tol): lần phá gần nhất."""
    b = dict(side=0, edge=NAN, other=NAN, j=-1, conf=-1, back=False, tol=NAN, id=-1)
    b.update(dict(lb, id=lb.get('id', 7)) if lb else {})
    I = np.int64
    return dict(rg_busy=arr(busy, bool), rg_state=arr(state, I), rg_top=arr(top), rg_bot=arr(bot), rg_pos=arr(pos), lb_id=arr(b['id'], I),
                lb_side=arr(b['side'], I), lb_edge=arr(b['edge']), lb_other=arr(b['other']), lb_j=arr(b['j'], I), lb_conf=arr(b['conf'], I),
                lb_back=arr(b['back'], bool), lb_tol=arr(b['tol']))


def Z_(n=1, tai=False):
    return pd.DataFrame(dict(z_id=[3 if tai else -1] * n, z_lo=90.0 if tai else NAN, z_hi=95.0 if tai else NAN, z_label='x' if tai else '',
                             z_kind='hl' if tai else '', z_pierce=False, z_in=False, z_dist=1.0 if tai else NAN))


def lat(T, G, R, R5, Z):
    """Ảnh gương của mọi mảng."""
    def r(R):
        return dict(R, rg_top=-R['rg_bot'], rg_bot=-R['rg_top'], rg_pos=1 - R['rg_pos'], lb_side=-R['lb_side'], lb_edge=-R['lb_edge'],
                    lb_other=-R['lb_other'])
    return (dict(T, trend=-T['trend'], strong=-T['strong'], weak=-T['weak'], leg_ext=-T['leg_ext']), -np.asarray(G), r(R), r(R5),
            Z.assign(z_lo=-Z.z_hi, z_hi=-Z.z_lo))


def buy(sd, lows=None, highs=None, close=105.0, k0=J, T=None, G=0, R=None, R5=None, tai=False, **kw):
    """Một lệnh BUY tại nến J: nến nền 101–109, đóng 105; lows / highs = {nến: giá}. sd = −1 → chạy trên ảnh gương với lệnh sell."""
    l, h, c = arr(101.0), arr(109.0), arr(close)
    for k, v in (lows or {}).items():
        l[k] = v
    for k, v in (highs or {}).items():
        h[k] = v
    M = (T or T_(), arr(G, np.int64), R or R_(), R5 or R_(), Z_(tai=tai))
    if sd < 0:
        h, l, c, M = -l, -h, -c, lat(*M)
    X = bc.loi(h, l, c, [sd], [k0], [J], *M, **kw)
    return types.SimpleNamespace(**{k: v[0] for k, v in X.items()})


UP = dict(trend=1, strong=95.0, weak=110.0, wb=5)     # uptrend đang có nhịp hồi


# ================================================================ cấu trúc
@side
@pytest.mark.parametrize('nb, kind, tt, rev, ctx', [(1, 2, False, True, 'dao_chieu'), (2, 1, True, False, 'xu_huong'), (5, 1, True, False, 'xu_huong'),
                                                    (1, 1, False, False, 'khac')], ids=['CHoCH', 'BOS 2', 'BOS 5', 'BOS đầu đoạn'])
def test_nhip_hoi(sd, nb, kind, tt, rev, ctx):
    x = buy(sd, T=T_(n_brk=nb, kind=kind, **UP), lows={J: 98.0})
    assert (x.pb, x.ctx_trend, x.ctx_rev, x.ctx, x.n_brk, x.brk_kind) == (True, tt, rev, ctx, nb, kind)
    assert x.pb_depth == pytest.approx((110 - 98) / 15) and x.tr == sd and not (x.no_pb or x.counter or x.pb_thung)
    assert x.hop_luu == int(tt or rev)
    assert (x.nhom, x.nhom_ten, x.ct_hoi, x.ct_pha, x.hop3) == ('thuan_ct', 'Thuận cấu trúc', 'sâu', 'CHoCH' if kind == 2 else 'BOS', 1)


@side
def test_chua_co_nhip_hoi(sd):
    x = buy(sd, T=T_(trend=1, n_brk=3, kind=1, strong=95.0))
    assert x.no_pb and not (x.pb or x.ctx_trend or x.counter) and np.isnan(x.pb_depth) and (x.ctx, x.hop_luu) == ('pha_ct', 0) and x.ctx_ten == 'Vừa phá cấu trúc — chưa hồi'


@side
def test_pha_ct_thu_tu(sd):
    """Sau range và phá range rồi retest, trước zone; hop_luu không đếm; tắt pha_ct thì như trước vòng 2; ngược cấu trúc thì không phải."""
    T = T_(trend=1, n_brk=1, kind=2, strong=95.0)
    for kw, ctx, cu, hl in ((dict(tai=True), 'pha_ct', 'zone', 1), ({}, 'pha_ct', 'khac', 0), (dict(R=R_(lb=LB), tai=True), 'pha_range', 'pha_range', 2),
                            (dict(R=R_(busy=True, state=0, pos=.5), tai=True), 'range', 'range', 1)):
        x, y = buy(sd, T=T, **kw), buy(sd, T=T, pha_ct=False, **kw)
        assert (x.nhom, x.ct_hoi, x.ct_pha, x.hop3) == ('thuan_ct' if ctx == 'pha_ct' else ctx, 'nông', 'CHoCH', 1 + len(kw) - ('R' in kw and ctx == 'range'))
        assert (x.ctx, x.hop_luu, x.no_pb) == (ctx, hl, True) and (y.ctx, y.hop_luu) == (cu, hl)
    assert buy(sd, T=T_(trend=-1, n_brk=1, kind=2, strong=120.0), tai=True).ctx == 'zone'
    z = buy(sd, T=T_(trend=-1, n_brk=1, kind=2, strong=120.0), tai=True)
    assert (z.nhom, z.ct_hoi, z.ct_pha) == ('zone', '', '')                # ngược cấu trúc: không gắn nhãn


@side
@pytest.mark.parametrize('lo, thung', [(95.0, True), (94.0, True), (95.25, False)])
def test_cum_thung_moc_bao_ve(sd, lo, thung):
    """Cụm chạm đúng strong đã là thủng (SPEC: lo_c > strong). Nến thò râu nằm TRONG cụm mới tính."""
    x = buy(sd, T=T_(n_brk=2, kind=1, **UP), lows={8: lo}, k0=8)
    assert (x.pb, x.pb_thung, x.no_pb) == (not thung, thung, False)
    assert buy(sd, T=T_(n_brk=2, kind=1, **UP), lows={8: lo}, k0=9).pb


@side
def test_nguoc_cau_truc(sd):
    x = buy(sd, T=T_(trend=-1, n_brk=2, kind=1, strong=120.0, weak=90.0, wb=5))
    assert x.counter and x.tr == -sd and not (x.pb or x.no_pb or x.pb_thung) and x.ctx == 'khac'


@side
def test_chua_ro_xu_huong(sd):
    x = buy(sd)
    assert x.tr == 0 and not (x.pb or x.no_pb or x.counter or x.pb_thung)


@side
def test_khong_co_strong(sd):
    x = buy(sd, T=T_(trend=1, n_brk=2, kind=1, weak=110.0, wb=5))        # chế độ N: mốc dưới đã bị phá
    assert not (x.pb or x.no_pb or x.pb_thung)


@side
@pytest.mark.parametrize('lows, k0, kq', [({9: 98}, 9, True), ({7: 97, 9: 98}, 9, False), ({7: 98, 9: 98}, 9, True), ({5: 96, 9: 98}, 9, True),
                                          ({6: 97, 9: 98}, 9, False), ({3: 96, 9: 98}, 2, True)],
                         ids=['trong cụm', 'trước cụm thấp hơn', 'bằng nhau', 'đáy của chính nến đỉnh', 'nến ngay sau đỉnh', 'cụm bắt đầu trước đỉnh'])
def test_pb_low(sd, lows, k0, kq):
    assert buy(sd, T=T_(n_brk=2, kind=1, **UP), lows=lows, k0=k0).pb_low == kq


@side
def test_pb_low_chi_khi_pb(sd):
    assert not buy(sd, T=T_(trend=-1, strong=120.0, weak=90.0, wb=5)).pb_low


@side
@pytest.mark.parametrize('G', [1, -1, 0])
def test_cau_truc_lon(sd, G):
    x = buy(sd, G=G)
    assert x.big == G and x.ctx == 'khac'


# ================================================================ range
@side
def test_trong_range(sd):
    x = buy(sd, R=R_(busy=True, state=0, top=110.0, bot=100.0, pos=0.2))
    assert x.in_rg and x.rg_pos == pytest.approx(0.2) and x.ctx == 'range' and not x.in_rg5
    x = buy(sd, R5=R_(busy=True, state=0, pos=0.2))
    assert x.in_rg5 and not x.in_rg and x.ctx == 'khac'


@side
@pytest.mark.parametrize('state, co', [(0, True), (1, True), (2, False)])
def test_rg_pos_chi_khi_range_moi_nhat_con_song(sd, state, co):
    x = buy(sd, R=R_(busy=True, state=state, pos=0.3))
    assert x.in_rg and np.isfinite(x.rg_pos) == co


LB = dict(side=1, edge=100.0, other=90.0, j=5, conf=6, tol=2.0)


@side
@pytest.mark.parametrize('lo, close, kw, kq', [
    (102.0, 105, {}, True), (102.25, 105, {}, False), (99.0, 100.25, {}, True), (99.0, 100, {}, False), (99.0, 105, dict(back=True), False),
    (99.0, 105, dict(side=-1), False), (99.0, 105, dict(id=-1), False), (99.0, 105, dict(conf=J), True), (99.0, 105, dict(conf=J + 1), False)],
    ids=['chạm đúng dung sai', 'chưa tới', 'đóng trên cạnh', 'đóng đúng cạnh', 'đã đóng vào trong', 'phá ngược phía', 'không có lần phá',
         'j = conf', 'chưa xác nhận'])
def test_retest(sd, lo, close, kw, kq):
    lb = dict(LB, **kw)
    x = buy(sd, R=R_(lb=lb), lows={J: lo}, close=close)
    chat = kq and lb['conf'] < J                      # bản chặt: chạm lại phải sau nến xác nhận phá
    assert (x.brk_rt, x.brk_rt_sau, x.ctx) == (kq, chat, 'pha_range' if chat else 'khac')
    y = buy(sd, R5=R_(lb=lb), lows={J: lo}, close=close)
    assert y.brk_rt5 == kq and not y.brk_rt and y.ctx == 'khac'


@side
def test_retest_dung_dung_sai_cua_range_bi_pha(sd):
    R = R_(lb=LB)
    R['rg_tol'] = arr(NAN)                            # range bị phá đã Dead
    assert buy(sd, R=R, lows={J: 101.0}).brk_rt


@side
@pytest.mark.parametrize('nen, rt, sau', [(5, True, False), (6, True, False), (7, True, True), (3, False, False)])
def test_retest_truoc_hay_sau_nen_xac_nhan_pha(sd, nen, rt, sau):
    """Nền 103 (không chạm). Chạm ở nến ≤ conf = 6 vẫn là brk_rt theo chữ của SPEC, nhưng không phải brk_rt_sau; nến 3 nằm ngoài cụm."""
    lows = {i: 103.0 for i in range(N_BAR)}
    x = buy(sd, R=R_(lb=LB), lows={**lows, nen: 100.0}, k0=4)
    assert (x.brk_rt, x.brk_rt_sau) == (rt, sau)
    assert (x.ctx, x.hop_luu) == (('pha_range', 1) if sau else ('khac', 0))
    y = buy(sd, R=R_(lb=LB), lows={**lows, nen: 100.0}, k0=4, rt_chat=False)          # bản lỏng: ctx theo brk_rt
    assert (y.ctx, y.hop_luu) == (('pha_range', 1) if rt else ('khac', 0))


@side
def test_pha_that_bai_hai_phia(sd):
    x = buy(sd, R=R_(lb=dict(LB, back=True)), R5=R_(lb=dict(LB, back=True)))
    assert x.brk_fail and x.brk_fail5 and not (x.brk_fail_ng or x.brk_rt)
    y = buy(sd, R=R_(lb=dict(side=-1, edge=100.0, other=110.0, j=5, conf=6, back=True, tol=2.0)))
    assert y.brk_fail_ng and not (y.brk_fail or y.brk_rt)
    assert not buy(sd, R=R_(lb=LB)).brk_fail


@side
def test_tuoi_va_do_xa_cua_lan_pha(sd):
    hi = {4: 200.0, 5: 112.0, 8: 115.0, J + 1: 300.0}             # nến trước lb_j và sau j không tính
    x = buy(sd, R=R_(lb=LB), highs=hi)
    assert x.brk_age == 4 and x.brk_ext == pytest.approx(1.5)
    y = buy(sd, R=R_(lb=dict(side=-1, edge=100.0, other=110.0, j=5, conf=6, tol=2.0)), lows={4: 10.0, 7: 95.0})    # phá ngược phía lệnh
    assert y.brk_age == 4 and y.brk_ext == pytest.approx(0.5)
    z = buy(sd)
    assert z.brk_age == -1 and np.isnan(z.brk_ext)


# ================================================================ thứ tự ưu tiên, hợp lưu
@side
@pytest.mark.parametrize('rg, rt, tr, tai, ctx, hl', [
    (1, 1, 'xu', 1, 'range', 3), (0, 1, 'xu', 1, 'pha_range', 3), (0, 1, 'dao', 0, 'pha_range', 2), (0, 0, 'xu', 1, 'xu_huong', 2),
    (0, 0, 'dao', 1, 'dao_chieu', 2), (0, 0, '', 1, 'zone', 1), (0, 0, '', 0, 'khac', 0), (1, 0, '', 1, 'range', 1), (1, 0, '', 0, 'range', 0)])
def test_uu_tien(sd, rg, rt, tr, tai, ctx, hl):
    T = {'xu': T_(n_brk=2, kind=1, **UP), 'dao': T_(n_brk=1, kind=2, **UP), '': T_()}[tr]
    x = buy(sd, T=T, R=R_(busy=bool(rg), state=0, pos=0.5, lb=LB if rt else None), tai=bool(tai))
    assert (x.ctx, x.hop_luu, x.at_zone) == (ctx, hl, bool(tai)) and x.ctx_ten == bc.TEN[ctx]


@side
@pytest.mark.parametrize('close, ok', [(92.5, True), (92.25, False), (91.0, False), (96.0, True)], ids=['đúng giữa zone', 'dưới giữa', 'gần mép dưới', 'trên zone'])
def test_zone_phai_nam_sau_lung(sd, close, ok):
    """Mặc định chỉ cần tại zone. zone_mid = True (vòng 1 – 3): zone 90 – 95, buy cần đóng cửa từ 92,5 trở lên."""
    x = buy(sd, tai=True, close=close, zone_mid=True)
    assert (x.at_zone, x.z_mid_ok, x.ctx, x.hop_luu) == (True, ok, 'zone' if ok else 'khac', int(ok))
    y = buy(sd, tai=True, close=close)
    assert (y.z_mid_ok, y.ctx, y.hop_luu) == (ok, 'zone', 1)
    assert not buy(sd, close=close).z_mid_ok and buy(sd, close=close).z_den == ''


@side
@pytest.mark.parametrize('dist, s0, gan', [(4.0, 4.0, True), (4.25, 4.0, False), (70.25, 52.75, False), (0.0, 0.25, True), (1.0, None, True)],
                         ids=['đúng bằng stop-loss', 'xa hơn một tick', 'lệnh 2259', 'đóng cửa trong zone', 'không cho s0'])
def test_zone_phai_gan_hon_stop(sd, dist, s0, gan, monkeypatch):
    """Zone xa hơn stop-loss không phải bối cảnh zone và không vào hợp lưu; zone_gan = False thì như trước vòng 3."""
    Z0 = Z_
    monkeypatch.setitem(globals(), 'Z_', lambda n=1, tai=False: Z0(n, tai).assign(z_dist=dist if tai else NAN))
    kw = dict(tai=True, s0=None if s0 is None else [s0])
    x, y = buy(sd, **kw), buy(sd, zone_gan=False, **kw)
    assert (x.at_zone, x.z_mid_ok, x.z_gan, x.ctx, x.hop_luu) == (True, True, gan, 'zone' if gan else 'khac', int(gan))
    assert (y.z_gan, y.ctx, y.hop_luu) == (gan, 'zone', 1)
    x = buy(sd, T=T_(n_brk=2, kind=1, **UP), **kw)                       # bối cảnh khác không bị ảnh hưởng, chỉ hợp lưu đổi
    assert (x.ctx, x.hop_luu) == ('xu_huong', 1 + gan)
    assert not buy(sd, s0=[99.0]).z_gan                                  # không tại zone nào


def test_z_den():
    """Zone 90 – 95, cụm bắt đầu ở nến 30: nến gần cụm nhất đóng ngoài zone quyết định; chỉ xét 20 nến trước cụm, cùng phiên."""
    def den(gia, sess=None, lat=False):
        n = 40
        c = np.full(n, 92.0)
        for k, v in gia.items():
            c[k] = v
        e = lambda d: {k: np.full(n, v[0]) for k, v in d.items()}
        T, R, Z = e(T_()), e(R_()), Z_(tai=True)
        sd = 1
        if lat:
            c, sd, Z = -c, -1, Z.assign(z_lo=-95.0, z_hi=-90.0)
        return bc.loi(c + 1, c - 1, c, [sd], [30], [33], T, np.zeros(n, int), R, R, Z, sess=sess)['z_den'][0]
    s = np.repeat([0, 1], [25, 15])
    for g, sess, k in (({}, None, 'trong'), ({20: 96}, None, 'tren'), ({20: 89}, None, 'duoi'), ({20: 96, 25: 89}, None, 'duoi'), ({25: 96, 20: 89}, None, 'tren'), ({20: 95}, None, 'trong'),
                       ({10: 96}, None, 'tren'), ({9: 96}, None, 'trong'), ({30: 96}, None, 'trong'), ({24: 96}, s, 'trong'), ({25: 96}, s, 'tren')):
        assert den(g, sess) == k, (g, k)
        assert den(g, sess, lat=True) == dict(tren='duoi', duoi='tren', trong='trong')[k]


def test_ten_day_du():
    assert set(bc.TEN3) == set(bc.NHOM) and set(bc.VAO3) == set(bc.NHOM) - {'range', 'khac'}
    assert set(bc.TEN) == set(bc.UU_TIEN) and set(bc.VAO) == set(bc.UU_TIEN) - {'range', 'khac', 'pha_ct'}
    assert bc.VAO5 == bc.VAO + ('pha_ct',) and bc.UU_TIEN.index('dao_chieu') < bc.UU_TIEN.index('pha_ct') < bc.UU_TIEN.index('zone')


def test_cot_tho():
    x = buy(1, T=T_(n_brk=2, kind=1, **UP), R=R_(busy=True, state=1, top=110.0, bot=100.0, pos=0.5, lb=LB))
    assert (x.strong, x.weak, x.weak_bar, x.leg_ext, x.rg_top, x.rg_bot, x.rg_state, x.lb_edge, x.lb_side, x.lb_conf) == (
        95, 110, 5, 110, 110, 100, 1, 100, 1, 6)


def test_dau_vao():
    M = (T_(), arr(0, np.int64), R_(), R_())
    z = arr(100.0)
    for s, a, j in (([0], [1], [2]), ([1], [-1], [2]), ([1], [1], [N_BAR])):
        with pytest.raises(ValueError):
            bc.loi(z, z, z, s, a, j, *M, Z_())
    assert all(len(v) == 0 for v in bc.loi(z, z, z, [], [], [], *M, Z_(0)).values())
    a, b = (bc.loi(z, z - 1, z, [1], [k], [5], *M, Z_()) for k in (5, 9))       # i_k0 > i_sig coi như bằng i_sig
    assert all(np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind == 'f') for k in a)


def test_them_tol():
    R = vung_R = dict(ranges=pd.DataFrame(dict(rid=[0, 1, 2], tol=[1.0, 2.0, 3.0])), lb_id=np.array([-1, 2, 0]))
    np.testing.assert_array_equal(bc.them_tol(R)['lb_tol'], [NAN, 3, 1])
    assert 'lb_tol' not in vung_R


# ================================================================ dữ liệu thật, giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v5.prep(D); m = data.split_mask(D, 'DEV')
    S = v5.signals(D, P, m)
    N = bc.Nguon(D)
    return types.SimpleNamespace(D=D, P=P, N=_dev_end(D), S=S, G=N, X=bc.context(D, P, S, N=N))


@need_cache
def test_that_bat_bien(real):
    X, S = real.X, real.S
    s = S.side
    assert len(X) == len(S) > 5000 and X.index.equals(S.index)
    assert (X.tr[X.ctx_trend | X.ctx_rev | X.pb | X.no_pb] == s[X.ctx_trend | X.ctx_rev | X.pb | X.no_pb]).all() and (X.n_brk[X.ctx_trend] >= 2).all()
    assert (X.n_brk[X.ctx_rev] == 1).all() and (X.brk_kind[X.ctx_rev] == cau_truc.CHOCH).all()
    assert ((X.ctx == 'range') == X.in_rg).all()
    # tr thuận lệnh chia đúng thành ba phần; ba phần đó cùng counter phủ hết các nến đã có xu hướng
    assert (X.pb.astype(int) + X.no_pb + X.pb_thung + X.counter == (X.tr != 0)).all()
    assert X.pb_depth[X.pb].between(0, 1, inclusive='neither').all() and X.pb_depth[~X.pb].isna().all()
    assert not (X.pb_low & ~X.pb).any() and not (X.brk_rt_sau & ~X.brk_rt).any()
    assert not (X.brk_rt & (X.brk_fail | X.brk_fail_ng)).any()
    assert X.brk_age[X.brk_rt].between(0, vung.W_BRK).all() and (X.brk_ext[X.brk_rt] > 0).all()
    assert (X.at_zone == (X.z_id >= 0)).all()
    assert (X.hop_luu == X.brk_rt_sau.astype(int) + X.ctx_trend + X.ctx_rev + X.z_gan).all()
    assert not (X.z_mid_ok & ~X.at_zone).any() and (X.at_zone & ~X.z_mid_ok).any() and not X.z_mid_ok[X.ctx == 'zone'].all()
    s0 = s * (real.P['c'][S.i_sig.values] - S.sl)
    assert (X.z_gan == (X.at_zone & (X.z_dist <= s0))).all() and X.z_gan[X.ctx == 'zone'].all() and X.z_gan[X.at_zone & X.z_in].all()
    assert (X.z_dist[X.z_in] == 0).all() and (X.z_mid_ok & ~X.z_gan).any()
    assert ((X.z_den != '') == X.at_zone).all() and set(X.z_den) == {'', 'tren', 'duoi', 'trong'}
    assert (X.hop_luu[X.ctx.isin(bc.VAO)] >= 1).all() and (X.hop_luu[X.ctx == 'khac'] == 0).all()
    assert set(X.ctx) == set(bc.UU_TIEN) and X.no_pb[X.ctx == 'pha_ct'].all() and not X.no_pb[X.ctx.isin(['xu_huong', 'dao_chieu', 'zone', 'khac'])].any()
    assert not set(X.columns) & set(S.columns)
    k = X.ctx.isin(['xu_huong', 'dao_chieu', 'pha_ct'])                   # gộp đúng ba loại cũ; phần thêm chỉ là BOS đầu đoạn dữ liệu
    assert (X.nhom[k] == 'thuan_ct').all() and (X.pb & (X.n_brk == 1))[(X.nhom == 'thuan_ct') & ~k].all()
    assert (X.nhom[~k & (X.nhom != 'thuan_ct')] == X.ctx[~k & (X.nhom != 'thuan_ct')]).all() and (X.hop3[X.nhom.isin(bc.VAO3)] >= 1).all()


def cham(real, r, x, K=3.0, mode='P'):
    """Viết lại thẳng theo lời SPEC cho MỘT lệnh, trên giá gốc (hai nhánh buy / sell viết riêng)."""
    P, T, R, j, a = real.P, real.G.st(K, mode), real.G.rg(1), r.i_sig, min(r.i_k0, r.i_sig)
    lo, hi, c = min(P['l'][a:j + 1]), max(P['h'][a:j + 1]), P['c'][j]
    tr, wk, st, wb = T['trend'][j], T['weak'][j], T['strong'][j], T['weak_bar'][j]
    if r.side > 0:
        pb = tr == 1 and wb >= 0 and lo > st
        dep = (wk - lo) / (wk - st) if pb else None
        low = pb and min(P['l'][max(a, wb + 1):j + 1]) == min(P['l'][wb + 1:j + 1])
    else:
        pb = tr == -1 and wb >= 0 and hi < st
        dep = (hi - wk) / (st - wk) if pb else None
        low = pb and max(P['h'][max(a, wb + 1):j + 1]) == max(P['h'][wb + 1:j + 1])
    rt = sau = False
    if R['lb_id'][j] >= 0 and R['lb_side'][j] == r.side and not R['lb_back'][j]:
        tol, e = R['ranges'].tol[R['ranges'].rid == R['lb_id'][j]].iloc[0], R['lb_edge'][j]
        rt = lo <= e + tol and c > e if r.side > 0 else hi >= e - tol and c < e
        b = max(a, R['lb_conf'][j] + 1)
        sau = rt and b <= j and (min(P['l'][b:j + 1]) <= e + tol if r.side > 0 else max(P['h'][b:j + 1]) >= e - tol)
    ct = tr == r.side and wb < 0
    trend, rev = pb and T['n_brk'][j] >= 2, pb and T['n_brk'][j] == 1 and T['brk_kind'][j] == 2
    z = bool(((real.G.Z.i_known <= j) & (j <= real.G.Z.i_exp) & ((lo <= real.G.Z.hi) & (c >= real.G.Z.lo) if r.side > 0 else
                                                                (hi >= real.G.Z.lo) & (c <= real.G.Z.hi))).any())
    giua = z and max(c - x.z_hi if r.side > 0 else x.z_lo - c, 0) <= abs(c - r.sl)                # mục 8.1: không xa hơn stop-loss
    ctx = ('range' if R['rg_busy'][j] else 'pha_range' if sau else 'xu_huong' if trend else 'dao_chieu' if rev else 'pha_ct' if ct else 'zone' if giua else 'khac')
    return pb, dep, low, rt, sau, trend, rev, z, ctx


@need_cache
@pytest.mark.parametrize('K, mode', [(3.0, 'P'), (2.0, 'N')])
def test_that_doi_chieu(real, K, mode):
    X = real.X if (K, mode) == (3.0, 'P') else bc.context(real.D, real.P, real.S, K_T=K, MODE_T=mode, N=real.G)
    ix = np.random.default_rng(3).choice(len(real.S), 1500, replace=False)
    for q in ix:
        pb, dep, low, rt, sau, trend, rev, z, ctx = cham(real, real.S.iloc[q], X.iloc[q], K, mode)
        x = X.iloc[q]
        assert (x.pb, x.pb_low, x.brk_rt, x.brk_rt_sau, x.ctx_trend, x.ctx_rev, x.at_zone, x.ctx) == (pb, low, rt, sau, trend, rev, z, ctx)
        assert not pb or x.pb_depth == pytest.approx(dep)


@need_cache
def test_that_cat_cut(real):
    """Dựng lại cấu trúc + range từ dữ liệu cắt còn k nến, bỏ các zone chưa biết và xoá hạn zone còn trong tương lai: mọi tín hiệu trước k
    cho y hệt mọi cột. Hai điểm cắt nằm ngay sau một nến xác nhận."""
    S, D = real.S, real.D
    r = np.random.default_rng(5)
    late = S.i_sig.values[S.i_sig.values > 45000]
    for k in (15523, *(int(x) + 1 for x in r.choice(late, 2, replace=False)), real.N):
        d = _cut(D, k)
        P = {q: real.P[q][:k] for q in ('h', 'l', 'c')}
        Z = real.G.Z[real.G.Z.i_known < k]
        Z = Z.assign(i_exp=Z.i_exp.clip(upper=k - 1))
        s = S[S.i_sig < k]
        X = bc.context(d, P, s, N=bc.Nguon(d, Z=Z, cache=False))
        assert len(s) > 300
        pd.testing.assert_frame_equal(X, real.X[S.i_sig < k])


@need_cache
def test_that_lat_guong(real):
    """Đổi dấu giá của mọi mảng + đổi phía lệnh ⇒ cùng bối cảnh; cột giá thô đổi dấu."""
    S, P, G = real.S, real.P, real.G
    M = (G.st(3), G.st(6)['trend'], G.rg(1), G.rg(5))
    Z = G.Z
    Zg = Z.assign(lo=-Z.hi, hi=-Z.lo)
    Q = dict(h=-P['l'], l=-P['h'], c=-P['c'])
    Sg = S.assign(side=-S.side)
    mg = lat(*M, Z_())[:4]
    X = pd.DataFrame(bc.loi(Q['h'], Q['l'], Q['c'], Sg.side, Sg.i_k0, Sg.i_sig, *mg, vung.zone_at(Zg, Q, Sg), sess=real.D.sess, s0=S.s0))
    for k in GIA + DAU:
        X[k] = -X[k]
    X[['rg_top', 'rg_bot']] = X[['rg_bot', 'rg_top']].values
    X[['z_lo', 'z_hi']] = X[['z_hi', 'z_lo']].values
    X['z_den'] = X.z_den.map(dict(tren='duoi', duoi='tren', trong='trong')).fillna('')
    pd.testing.assert_frame_equal(X, real.X, check_dtype=False)


@need_cache
def test_that_api(real):
    D, P, S = real.D, real.P, real.S
    r = np.random.default_rng(1).permutation(len(S))
    A = bc.context(D, P, S.iloc[r], N=real.G)                     # xáo thứ tự: kết quả theo đúng thứ tự và index của bảng vào
    pd.testing.assert_frame_equal(A, real.X.iloc[r])
    B = bc.context(D, P, S, rg_tf=5, N=real.G)
    assert (B.in_rg == real.X.in_rg5).all() and (B.brk_rt == real.X.brk_rt5).all() and (B.brk_rt5 == real.X.brk_rt5).all()
    assert (B.ctx_trend == real.X.ctx_trend).all() and (B.in_rg != real.X.in_rg).any()
    C = bc.context(D, P, S, K_T=4, MODE_T='N', N=real.G)
    assert (C.in_rg == real.X.in_rg).all() and (C.tr != real.X.tr).any()
    L = bc.context(D, P, S, N=real.G, rt_chat=False)              # chỉ ctx / tên / hợp lưu đổi, và chỉ ở lệnh có cú chạm trước nến xác nhận phá
    q = ['ctx', 'ctx_ten', 'hop_luu', 'nhom', 'nhom_ten', 'hop3']
    pd.testing.assert_frame_equal(L.drop(columns=q), real.X.drop(columns=q))
    d = L.hop_luu != real.X.hop_luu
    assert d.any() and (d == (real.X.brk_rt & ~real.X.brk_rt_sau)).all() and (L.ctx == real.X.ctx)[~d].all()
    V = bc.context(D, P, S, N=real.G, zone_gan=False)             # chỉ đổi ở lệnh có zone sau lưng nhưng xa hơn stop-loss
    pd.testing.assert_frame_equal(V.drop(columns=q), real.X.drop(columns=q))
    d = V.hop_luu != real.X.hop_luu
    assert d.any() and (d == (real.X.at_zone & ~real.X.z_gan)).all() and (V.ctx == real.X.ctx)[~d].all()
    assert set(zip(V.ctx[V.ctx != real.X.ctx], real.X.ctx[V.ctx != real.X.ctx])) == {('zone', 'khac')}
    pd.testing.assert_frame_equal(bc.context(D, P, S.drop(columns='s0'), N=real.G), real.X)       # không có s0 thì tính từ sl
    K = S[['side', 'i_k0', 'i_sig']]
    pd.testing.assert_frame_equal(bc.context(D, P, K, N=real.G, zone_gan=False)[q], V[q])
    with pytest.raises(ValueError):
        bc.context(D, P, K, N=real.G)
    with pytest.raises(ValueError):
        bc.context(_cut(D, 20000), P, S, N=real.G)
