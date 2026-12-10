# -*- coding: utf-8 -*-
"""Unit test ca dựng tay cho corven_bot (SPEC-V2 mục 10, ý 1–11). Không đọc file dữ liệu.
Chạy: python -m pytest -q test_corven_bot.py"""
from collections import defaultdict

import numpy as np
import pytest

import corven_bot as CB
from corven_bot import Cfg

FB = CB.FB
CFG = Cfg()


def ctx(o, h, l, c, d=None, hm=None):
    x = CB.Ctx()
    n = len(o)
    x.o, x.h, x.l, x.c = (np.asarray(v, float) for v in (o, h, l, c))
    x.d = np.asarray(d if d is not None else [0] * n, float)
    x.hm = np.asarray(hm if hm is not None else [600] * n, int)
    x.t = np.array(['t%03d' % k for k in range(n)])
    x.dotB = defaultdict(list); x.dotS = defaultdict(list)
    x.exhT = set(); x.exhB = set(); x.zones = defaultdict(list); x.sh = defaultdict(set)
    x.tb = CB.tb_delta(x.d, 20)
    return x


def flat(n, p=100.0):
    return ctx([p] * n, [p + 1] * n, [p - 1] * n, [p] * n)


# ---------------------------------------------------------------- 1. X1
def test_x1():
    x = ctx([100, 100, 100, 100], [110, 110, 100, 110], [90, 90, 100, 90], [100, 100, 100, 108])
    assert not CB.candle_ok(x, 0, 1)                 # Close = Open
    x2 = ctx([95], [110], [90], [100])               # (100−90)/20 = 0,5 → nhận
    assert CB.candle_ok(x2, 0, 1)
    assert not CB.candle_ok(x, 2, 1)                 # High = Low
    x3 = ctx([105], [110], [90], [100])              # sell: (110−100)/20 = 0,5 → nhận
    assert CB.candle_ok(x3, 0, -1) and not CB.candle_ok(x3, 0, 1)


# ---------------------------------------------------------------- 2. X2
def test_x2():
    d = [10.0] * 20 + [10.0, -10.0, 9.99]
    x = ctx([0] * 23, [1] * 23, [-1] * 23, [0] * 23, d=d)
    assert x.tb[20] == pytest.approx(10.0)
    assert CB.delta_ok(x, 20, 1, CFG)                # đúng bằng ngưỡng → nhận
    assert not CB.delta_ok(x, 21, 1, CFG)            # sai dấu
    assert CB.delta_ok(x, 21, -1, CFG)
    assert not CB.delta_ok(x, 22, 1, CFG)            # 9,99 < 10
    assert not CB.delta_ok(x, 19, 1, CFG)            # chưa đủ 20 nến trước
    d2 = [1.0] * 20 + [1000.0]
    x2 = ctx([0] * 21, [1] * 21, [-1] * 21, [0] * 21, d=d2)
    assert x2.tb[20] == pytest.approx(1.0)           # TB không gồm nến i


# ---------------------------------------------------------------- 3. X3
def test_x3():
    x = flat(5)
    x.dotB[3].append(100.0)
    assert not CB.dot_ok(x, 4, 1, CFG)               # chấm ở i−1 không tính
    x.dotS[4].append(100.0)
    assert not CB.dot_ok(x, 4, 1, CFG)               # dotS không tính cho buy
    x.dotB[4].append(100.0)
    assert CB.dot_ok(x, 4, 1, CFG)


# ---------------------------------------------------------------- 4. X4
def test_x4():
    x = flat(10)
    x.exhT.add(5)                                     # i = 9 → i−4 = 5
    assert CB.exh_block(x, 9, 1, CFG)
    x.exhT = {4}                                      # i−5 → không chặn
    assert not CB.exh_block(x, 9, 1, CFG)
    x.exhT = {5}; x.h[7] = 200.0                      # bị High cao hơn quét → hết hiệu lực
    assert not CB.exh_block(x, 9, 1, CFG)
    x2 = flat(10); x2.exhB.add(8)
    assert not CB.exh_block(x2, 9, 1, CFG)            # exhB không chặn buy
    assert CB.exh_block(x2, 9, -1, CFG)               # nhưng chặn sell


# ---------------------------------------------------------------- 5. X5
def test_x5a_hap_thu():
    x = flat(6); x.c[5] = 106.0
    L, Z = 100.0, 5.0
    x.dotS[5].append(105.0)                           # p = L + Z, Close 106 > p
    assert CB.absorb(x, 5, 1, L, Z, CFG)
    x.dotS = defaultdict(list); x.dotS[5].append(105.25)   # p > L + Z
    assert not CB.absorb(x, 5, 1, L, Z, CFG)
    x.dotS = defaultdict(list); x.dotS[5].append(106.0)    # Close = p
    assert not CB.absorb(x, 5, 1, L, Z, CFG)
    x.dotS = defaultdict(list); x.dotS[2].append(104.0)    # ở i−3
    assert not CB.absorb(x, 5, 1, L, Z, CFG)
    x.dotS = defaultdict(list); x.dotS[3].append(104.0)    # ở i−2
    assert CB.absorb(x, 5, 1, L, Z, CFG)


def test_x5b_kiet_suc():
    x = flat(6); x.exhB.add(4)
    assert 'kiet_suc' in CB.second_generic(x, 5, 1, CFG)
    x.l[5] = 98.0                                      # Low thấp hơn Low[4] = 99 → mất hiệu lực
    assert 'kiet_suc' not in CB.second_generic(x, 5, 1, CFG)


def test_x5c_stop_hunt():
    x = flat(6); x.c[5] = 101.0
    x.sh[4].add((1, 101.0))
    assert 'stop_hunt' not in CB.second_generic(x, 5, 1, CFG)   # Close = level
    x.sh[4] = {(1, 100.5)}
    assert 'stop_hunt' in CB.second_generic(x, 5, 1, CFG)
    x.sh = defaultdict(set); x.sh[2].add((1, 100.5))             # i−3
    assert 'stop_hunt' not in CB.second_generic(x, 5, 1, CFG)
    x.sh = defaultdict(set); x.sh[4].add((-1, 100.5))            # sai phía
    assert 'stop_hunt' not in CB.second_generic(x, 5, 1, CFG)


def test_x5d_stacked():
    x = ctx([100, 100, 100], [112, 112, 112], [98, 98, 98], [110, 104, 115])
    assert CB.zone_ready_at(x, 0, 1, 100.0, 104.0) == 0          # trong thân 100%
    assert CB.zone_ready_at(x, 0, 1, 105.0, 115.0) == 0          # đúng 50% (105–110 trên 10)
    assert CB.zone_ready_at(x, 0, 1, 106.0, 116.0) is None       # 40%, nến kế đóng 104 không vượt 116
    assert CB.zone_ready_at(x, 1, 1, 105.0, 108.0) == 2          # ở râu nến 1, nến 2 đóng 115 > 108
    assert CB.zone_ready_at(x, 0, 1, 103.0, 103.0) == 0          # vùng cao 0, lo trong thân
    x.zones[1].append((1, 105.0, 108.0))
    assert 'stacked_moi' not in CB.second_generic(x, 1, 1, CFG)  # đạt ở m+1 = 2 > i = 1
    assert 'stacked_moi' in CB.second_generic(x, 2, 1, CFG)


# ---------------------------------------------------------------- 6–8. zone, vị trí, stop, ưu tiên
def back(val, poc, vah):
    p = FB.Profile.build(0, [1.0])
    p.val, p.poc, p.vah = val, poc, vah
    p.delta = np.array([0.0])
    src = FB.Day(date='x', m5=[], bub=[])
    src.prof = p
    return src


def mkday(H='Tang', Z=5.0, medr=40.0, backs=()):
    d = FB.Day(date='2026-10-01', m5=[], bub=[])
    d.H, d.Z, d.medr_prev, d.nhom_bias = H, Z, medr, 'x'
    d.backs = list(backs)
    return d


def approach_ctx(n=40, pre=120.0, w_low=(104.0, 101.0, 103.0), close_i=106.0):
    """30 nến trước W đóng ở `pre`, W = 3 nến cuối có Low w_low, nến i đóng close_i."""
    o = [pre] * (n - 3) + [107.0, 104.0, 102.0]
    h = [pre + 1] * (n - 3) + [108.0, 106.0, 107.0]
    l = [pre - 1] * (n - 3) + list(w_low)
    c = [pre] * (n - 3) + [105.0, 103.0, close_i]
    return ctx(o, h, l, c)


def test_vi_tri_va_stop_buy_val():
    x = approach_ctx()
    d = mkday(H='Tang', backs=[('D1', back(100.0, 140.0, 160.0))])      # VAL 100 → buy, lệnh thuận
    z = CB.zone_cands(x, d, 39, 1, -1, CFG)
    assert len(z) == 1 and z[0]['moc'] == 'VAL' and z[0]['danh_nguoc'] == 0
    assert z[0]['sl'] == min(101.0, 95.0) - 2.0                          # wl trong vùng → lấy mép vùng
    x2 = approach_ctx(w_low=(104.0, 93.0, 103.0))
    assert CB.zone_cands(x2, d, 39, 1, -1, CFG)[0]['sl'] == 91.0           # thò qua vùng → lấy wl


def test_vi_tri_sai_tung_dieu_kien():
    d = mkday(H='Tang', backs=[('D1', back(100.0, 140.0, 160.0))])
    assert CB.zone_cands(approach_ctx(w_low=(106.0, 105.5, 106.0)), d, 39, 1, -1, CFG) == []  # a: không chạm vùng
    assert CB.zone_cands(approach_ctx(close_i=94.75), d, 39, 1, -1, CFG) == []                # b: đóng dưới vùng
    assert CB.zone_cands(approach_ctx(pre=105.0), d, 39, 1, -1, CFG) == []                    # c: đúng bằng L+Z → loại
    assert CB.zone_cands(approach_ctx(pre=105.25), d, 39, 1, -1, CFG) != []


def test_cua_so_30_nen():
    x = approach_ctx(pre=104.0)               # mọi nến trước W ≤ L+Z
    d = mkday(H='Tang', backs=[('D1', back(100.0, 140.0, 160.0))])
    x.c[39 - 32] = 106.0                      # i−32 nằm trong cửa sổ
    assert CB.zone_cands(x, d, 39, 1, -1, CFG) != []
    x.c[39 - 32] = 104.0; x.c[39 - 33] = 106.0  # i−33 ngoài cửa sổ
    assert CB.zone_cands(x, d, 39, 1, -1, CFG) == []


def test_tran_stop_va_dich_2R():
    x = approach_ctx()                         # R dự kiến = 106 − 93 = 13
    d = mkday(H='Tang', medr=13.0, backs=[('D1', back(100.0, 140.0, 160.0))])
    assert CB.zone_cands(x, d, 39, 1, -1, CFG) != []                 # đúng bằng medr → nhận
    d.medr_prev = 12.75
    assert CB.zone_cands(x, d, 39, 1, -1, CFG) == []
    # đánh ngược (H Giảm mà buy VAL): cần POC ≥ 106 + 26 = 132
    d = mkday(H='Giam', backs=[('D1', back(100.0, 132.0, 160.0))])
    z = CB.zone_cands(x, d, 39, 1, -1, CFG)
    assert z and z[0]['danh_nguoc'] == 1
    d = mkday(H='Giam', backs=[('D1', back(100.0, 131.75, 160.0))])
    assert CB.zone_cands(x, d, 39, 1, -1, CFG) == []
    d = mkday(H='Tang', backs=[('D1', back(100.0, 101.0, 160.0))])   # lệnh thuận: không xét đích (POC 101 rất gần)
    assert any(q['moc'] == 'VAL' for q in CB.zone_cands(x, d, 39, 1, -1, CFG))


def test_uu_tien_va_hap_thu_theo_moc():
    # D1 VAL 100 (vùng 95–105) và D2 VAL 90 (vùng 85–95): chấm sell ở 94 chỉ nằm "trong/quá vùng" của D2? Không:
    # buy cần p ≤ L + Z → D1: 94 ≤ 105 đúng; dựng ca D1 KHÔNG có hấp thụ: chấm ở 104 > D2 (95) nhưng ≤ D1 (105)
    x = approach_ctx(w_low=(104.0, 88.0, 103.0))
    d = mkday(H='Tang', medr=40.0, backs=[('D1', back(100.0, 140.0, 160.0)), ('D2', back(90.0, 140.0, 160.0))])
    zs = CB.zone_cands(x, d, 39, 1, -1, CFG)
    assert [z['nhom'] for z in zs] == ['D1', 'D2']
    x.dotS[38].append(94.0)                    # chấm ≤ 95 → hấp thụ cho cả D1 và D2
    assert CB.absorb(x, 39, 1, 100.0, 5.0, CFG) and CB.absorb(x, 39, 1, 90.0, 5.0, CFG)
    x.dotS = defaultdict(list); x.dotS[38].append(104.0)   # chỉ ≤ 105 → hấp thụ cho D1, không cho D2
    assert CB.absorb(x, 39, 1, 100.0, 5.0, CFG) and not CB.absorb(x, 39, 1, 90.0, 5.0, CFG)


# ---------------------------------------------------------------- 9–10. quản lý + mô phỏng
def session_day(o, h, l, hm):
    d = mkday()
    d.date = '2026-10-01'
    d.s_o, d.s_h, d.s_l = (np.asarray(v, float) for v in (o, h, l))
    d.s_hm = np.asarray(hm, int)
    d.s_t = np.array(['t%03d' % k for k in range(len(o))])
    return d


def cand(j, side, zones):
    return dict(date='2026-10-01', t='t%03d' % j, j=j, i=j, side=side, huong='Tang', nhom_bias='x', zones=zones, **zones[0])


def Zd(nhom='D1', moc='VAL', sl=90.0):
    return dict(nhom=nhom, moc=moc, gia_moc=100.0, tgt=None, sl=sl, R_plan=10.0, danh_nguoc=0, sec='hap_thu')


def test_quan_ly_ban_khoa_san():
    n = 20
    o = np.full(n, 100.0); h = np.full(n, 101.0); l = np.full(n, 99.0); hm = np.arange(600, 600 + n)
    l[3] = 85.0                                           # lệnh 1 (vào nến 2) chạm SL ở nến 3
    d = session_day(o, h, l, hm)
    cs = [cand(1, 1, [Zd()]), cand(2, 1, [Zd()]), cand(3, 1, [Zd(), Zd('D2')]), cand(5, 1, [Zd()])]
    tr = CB.run(None, [d], cs)
    # j=2: đang có lệnh (thoát ở nến 3) → bỏ; j=3: trùng nến thoát → nhận, D1-VAL bị khoá → lấy D2
    assert [t['j_sig'] for t in tr][:2] == [1, 3]
    assert tr[0]['outcome'] == 'SL' and tr[1]['nhom'] == 'D2'
    assert tr[0]['sl'] == 90.0 and tr[0]['R'] == 10.0


def test_san_5_diem_va_khong_khoa_sau_tp():
    n = 20
    o = np.full(n, 100.0); h = np.full(n, 101.0); l = np.full(n, 99.0); hm = np.arange(600, 600 + n)
    h[3] = 111.0                                          # TP: 100 + 2 × 5 = 110
    d = session_day(o, h, l, hm)
    tr = CB.run(None, [d], [cand(1, 1, [Zd(sl=97.0)]), cand(5, 1, [Zd(sl=97.0)])])
    assert tr[0]['sl'] == 95.0 and tr[0]['outcome'] == 'TP' and len(tr) == 2 and tr[1]['nhom'] == 'D1'


def test_mo_phong_cung_nen_va_1555_va_qua_0930():
    o = np.array([100.0, 100.0]); h = np.array([100.0, 130.0]); l = np.array([100.0, 80.0])
    r = FB.simulate(o, h, l, np.array([560, 561]), 0, 1, 90.0, tp_mult=2.0)
    assert r['outcome'] == 'SL'
    o = np.array([100.0, 101.0, 102.0, 103.0]); h = o + 1; l = o - 1
    r = FB.simulate(o, h, l, np.array([565, 575, 954, 955]), 0, 1, 90.0, tp_mult=2.0)
    assert r['outcome'] == 'TIME' and r['exit_px'] == 103.0 and r['r'] == pytest.approx((3 - 1) / 10)


# ---------------------------------------------------------------- 11. khung giờ
@pytest.mark.parametrize('hm, ok', [(179, False), (180, True), (569, True), (570, False), (589, False), (590, True),
                                    (929, True), (930, False)])
def test_khung_gio(hm, ok):
    assert CB.in_window(hm, CFG) == ok


# ---------------------------------------------------------------- giai đoạn 2 vòng 3: mốc đổi vai
def _mirror(x):
    return ctx(200 - x.o, 200 - x.l, 200 - x.h, 200 - x.c)


def test_doi_vai_vah_buy_ngay_tang():
    x = approach_ctx()                                               # giá từ trên (120) về mốc 100
    on = Cfg(doi_vai=True)
    d = mkday(H='Tang', backs=[('D1', back(60.0, 80.0, 100.0))])     # mốc 100 là VAH
    assert CB.zone_cands(x, d, 39, 1, -1, CFG) == []                 # tắt cờ: VAH không cho buy
    z = CB.zone_cands(x, d, 39, 1, -1, on)
    assert len(z) == 1 and z[0]['moc'] == 'VAH' and z[0]['danh_nguoc'] == 0
    assert z[0]['sl'] == min(101.0, 95.0) - 2.0
    assert CB.zone_cands(x, mkday(H='Giam', backs=[('D1', back(60.0, 80.0, 100.0))]), 39, 1, -1, on) == []
    assert CB.zone_cands(x, mkday(H='CanBang', backs=[('D1', back(60.0, 80.0, 100.0))]), 39, 1, -1, on) == []


def test_doi_vai_val_sell_ngay_giam():
    x = _mirror(approach_ctx())                                      # giá từ dưới (80) lên mốc 100
    on = Cfg(doi_vai=True)
    d = mkday(H='Giam', backs=[('D1', back(100.0, 120.0, 140.0))])   # mốc 100 là VAL
    assert CB.zone_cands(x, d, 39, -1, -1, CFG) == []
    z = CB.zone_cands(x, d, 39, -1, -1, on)
    assert len(z) == 1 and z[0]['moc'] == 'VAL' and z[0]['danh_nguoc'] == 0
    assert z[0]['sl'] == max(99.0, 105.0) + 2.0
    assert CB.zone_cands(_mirror(approach_ctx(pre=105.0)), d, 39, -1, -1, on) == []   # không có nến đóng dưới vùng
    assert CB.zone_cands(x, mkday(H='Tang', backs=[('D1', back(100.0, 120.0, 140.0))]), 39, -1, -1, on) == []


# ---------------------------------------------------------------- giai đoạn 3 vòng 5: stop theo giá đóng nến
def _sc(o, h, l, cl, side=1, sl=95.0, hm=None):
    hm = hm or [600] * len(o)
    return CB.simulate_close(np.array(o, float), np.array(h, float), np.array(l, float), np.array(cl, float),
                             np.array(hm), 0, side, sl, tp_mult=2.0, cost=1.0)


def test_sl_close_rau_khong_thoat():
    # buy vào 100, SL 95, TP 110. Nến 1 râu xuống 93 nhưng đóng 97 -> chưa thoát; nến 2 chạm 110 -> TP
    r = _sc([100, 98, 104], [101, 99, 111], [99, 93, 103], [100, 97, 108])
    assert r['outcome'] == 'TP' and r['exit_px'] == 110.0 and r['exit_i'] == 2


def test_sl_close_dong_qua_thoat_open_ke():
    r = _sc([100, 98, 92, 90], [101, 99, 93, 91], [99, 94, 90, 89], [100, 94.75, 91, 90])
    assert r['outcome'] == 'SL' and r['exit_i'] == 2 and r['exit_px'] == 92.0
    assert abs(r['r'] - (-8 - 1) / 5) < 1e-9                      # lỗ hơn 1R vì thoát ở open nến kế


def test_sl_close_bang_sl_chua_thoat_va_sell_va_1555():
    r = _sc([100, 98, 104], [101, 99, 111], [99, 94, 103], [100, 95, 108])
    assert r['outcome'] == 'TP'                                     # đóng đúng bằng SL: chưa thoát
    r = _sc([100, 102, 96], [101, 106, 97], [99, 101, 89], [100, 104, 90], side=-1, sl=105.0)
    assert r['outcome'] == 'TP' and r['exit_px'] == 90.0            # sell: râu 106 > SL, đóng 104 < SL
    r = _sc([100, 99, 98], [101, 100, 99], [99, 98, 97], [100, 99, 98], hm=[600, 954, 955])
    assert r['outcome'] == 'TIME' and r['exit_i'] == 2 and r['exit_px'] == 98.0


def test_sl_close_tat_co_giu_nguyen():
    assert Cfg().sl_close is False
