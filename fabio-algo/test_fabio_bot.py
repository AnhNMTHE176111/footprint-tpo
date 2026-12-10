# -*- coding: utf-8 -*-
"""Unit test trên ca dựng tay (SPEC mục 12, ý 1–10). Không đọc file dữ liệu. Chạy: python -m pytest -q test_fabio_bot.py"""
import numpy as np
import pandas as pd
import pytest

import fabio_bot as fb
from fabio_bot import Bar5, Day, Profile


# ---------------------------------------------------------------- 1. value_area
def va_total(v, lo, hi):
    return float(np.sum(v[lo:hi + 1]))


def test_va_mot_dinh():
    v = np.array([1, 2, 5, 20, 6, 2, 1], float)
    p, lo, hi = fb.value_area(v)
    assert p == 3
    assert va_total(v, lo, hi) >= 0.7 * v.sum()


def test_va_hai_dinh_bang_nhau_poc_hang_thap():
    v = np.array([1, 10, 3, 10, 1], float)
    assert fb.value_area(v)[0] == 1


def test_va_hoa_hai_ben_lay_ben_tren():
    v = np.array([1, 3, 3, 10, 3, 3, 1], float)
    p, lo, hi = fb.value_area(v)
    # bước 1: trên 3+3 = dưới 3+3 → lấy trên → hi = 5; acc = 16/24 = 0,667 < 0,7; bước 2: trên 1 vs dưới 3+3 → dưới
    assert (p, hi) == (3, 5) and lo == 1


def test_va_cham_bien_mot_ben():
    v = np.array([10, 3, 3, 1, 1, 1], float)
    p, lo, hi = fb.value_area(v)
    assert p == 0 and lo == 0 and hi >= 2


def test_va_hang_trong_o_giua():
    v = np.array([5, 0, 0, 20, 0, 4, 4], float)
    p, lo, hi = fb.value_area(v)
    assert p == 3
    assert va_total(v, lo, hi) >= 0.7 * v.sum()


def test_va_dung_dung_luc():
    rng = np.random.default_rng(1)
    for _ in range(200):
        v = rng.integers(0, 50, rng.integers(3, 30)).astype(float)
        if v.sum() == 0:
            continue
        p, lo, hi = fb.value_area(v)
        assert va_total(v, lo, hi) >= 0.7 * v.sum() - 1e-9
        # bỏ bước cuối thì < 70%: thử thu hẹp 1 hoặc 2 hàng ở đúng phía bước cuối — ít nhất một cách thu hẹp phải < 70%
        if (lo, hi) != (p, p):
            cands = []
            for a, b in [(lo + 2, hi), (lo + 1, hi), (lo, hi - 2), (lo, hi - 1)]:
                if a <= p <= b:
                    cands.append(va_total(v, a, b))
            assert min(cands) < 0.7 * v.sum()


# ---------------------------------------------------------------- 2. giá mốc, tick
def test_gia_moc():
    assert fb.poc_price(5) == 27.5 and fb.val_price(5) == 25.0 and fb.vah_price(5) == 30.0


def test_tick_va_hang():
    assert fb.tk_of(25000.0) == 100000 and fb.row_of(fb.tk_of(25000.0)) == 5000
    assert fb.row_of(fb.tk_of(25004.75)) == 5000       # x,75 còn trong hàng
    assert fb.row_of(fb.tk_of(25005.0)) == 5001       # chia hết cho 5 → hàng mới
    assert fb.row_of(-1) == -1                         # tk âm vẫn floor
    assert fb.tk_of(np.array([0.125, 0.374]))[0] == 1  # nửa tick làm tròn lên
    assert fb.rhu(2.5) == 3 and fb.rhu(-2.5) == -2


def test_profile_cat_hang_rong_hai_dau():
    p = Profile.build(10, [0, 0, 5, 9, 5, 0])
    assert p.row_lo == 12 and len(p.vol) == 3 and p.poc == fb.poc_price(13)


# ---------------------------------------------------------------- 3. nhãn ngày
def prof_va(val, vah, poc=None):
    """Profile giả có VA = [val, vah] (bội số của 5)."""
    lo, hi = int(val // 5), int(vah // 5) - 1
    v = np.ones(hi - lo + 1)
    mid = (lo + hi) // 2 - lo if poc is None else int(poc // 5) - lo
    v[mid] = 1000
    p = Profile.build(lo, v)
    # một profile toàn 1 + đỉnh 1000 có VA rất hẹp; ép lại VA cho test nhãn
    p.val, p.vah = float(val), float(vah)
    return p


def test_nhan_chong_dung_05():
    a = prof_va(100, 200)
    b = prof_va(150, 250)                     # chồng 50 / 100 = 0,5
    assert fb.day_labels([a, b])[1] == 'Chong'


def test_nhan_049():
    a = prof_va(100, 200)
    b = prof_va(151, 251)                     # 49/100
    b2 = prof_va(49, 149)
    assert fb.va_overlap(151, 251, 100, 200) == pytest.approx(0.49)
    assert fb.day_labels([a, b])[1] == 'Tang'
    assert fb.day_labels([a, b2])[1] == 'Giam'


def test_khoi_chong_dung_va_gop_va_reset():
    # 3 ngày chồng → so với VA gộp; ngày Tăng reset khối
    profs = [Profile.build(20, [1, 2, 10, 2, 1]), Profile.build(20, [1, 2, 10, 2, 1]), Profile.build(20, [1, 2, 10, 2, 1]),
             Profile.build(60, [1, 2, 10, 2, 1]), Profile.build(60, [1, 2, 10, 2, 1])]
    lab = fb.day_labels(profs)
    assert lab == [None, 'Chong', 'Chong', 'Tang', 'Chong']
    m = fb.merge_profiles(profs[:3])
    assert (m.val, m.vah) == (profs[0].val, profs[0].vah)


# ---------------------------------------------------------------- 4. bias
def test_bias_dai_han():
    assert fb.long_bias(['Tang'] * 4) == 'TrungTinh'
    assert fb.long_bias(['Tang', 'Tang', 'Chong', 'Chong', 'Chong']) == 'Tang'
    assert fb.long_bias(['Giam', 'Giam', 'Tang', 'Giam', 'Chong']) == 'Giam'
    assert fb.long_bias(['Giam', 'Tang', 'Chong', 'Chong', 'Tang']) == 'TrungTinh'


def test_huong_va_nhom():
    assert fb.direction('Tang', 'Tang') == ('Tang', 'doi xung')
    assert fb.direction('Tang', 'Giam') == ('Tang', 'khong doi xung')
    assert fb.direction('Giam', 'Chong') == ('Giam', 'dai han + hom truoc chong')
    assert fb.direction('TrungTinh', 'Giam') == ('Giam', 'chi bias ngay')
    assert fb.direction('TrungTinh', 'Chong') == ('CanBang', 'can bang')


# ---------------------------------------------------------------- 5. bong bóng
def test_bong_bong_va_gan_nen_m5():
    m1 = pd.DataFrame(dict(datetime=['2026-10-01 14:00:00'] * 5 + ['2026-10-01 14:04:00', '2026-10-01 14:05:00'],
                           open=100.0, high=101.0, low=99.0, close=100.0, volume=10, delta=0))
    # bars chỉ có 3 phút; build_days cần phiên đầy đủ → test bubbles qua hàm nội bộ bằng cách dựng tay tương đương
    lv = pd.DataFrame(dict(datetime=['2026-10-01 14:04:00', '2026-10-01 14:05:00', '2026-10-01 14:05:00'],
                           price=[100.0, 100.25, 100.5], bid_vol=[60, 59, 70], ask_vol=[60, 10, 59], volume=[120, 69, 129]))
    lv = fb._ny(lv)
    assert list(lv.m5) == ['2026-10-01 14:00:00', '2026-10-01 14:05:00', '2026-10-01 14:05:00']
    b = [(p, 1) for p in lv[lv.ask_vol >= fb.T_BIG].price] + [(p, -1) for p in lv[lv.bid_vol >= fb.T_BIG].price]
    assert sorted(b) == [(100.0, -1), (100.0, 1), (100.5, -1)]   # ô 60/60 → 2 bóng; 59 không sinh


# ---------------------------------------------------------------- 6. điểm kích hoạt
def B(o, h, l, c, hm=600, vwap=float('nan')):
    return Bar5(o, h, l, c, hm, '', vwap)


def test_kich_hoat_cung_nen():
    m5 = [B(100, 101, 99, 100), B(110, 115, 100, 102)]
    bub = [[], [(105.0, -1), (113.0, 1)]]          # sell trong thân, buy trên giá đóng
    assert fb.trigger(m5, bub, 1, -1) == 1


def test_kich_hoat_hai_nen_uu_tien_k_tru_1():
    m5 = [B(100, 112, 99, 105), B(110, 115, 100, 102)]
    bub = [[(110.0, 1)], [(105.0, -1), (113.0, 1)]]  # cả k-1 và k đều có buy bị kẹt
    assert fb.trigger(m5, bub, 1, -1) == 0


def test_kich_hoat_mep_than_va_rau():
    m5 = [B(100, 101, 99, 100), B(110, 115, 100, 102)]
    assert fb.trigger(m5, [[], [(110.0, -1), (113.0, 1)]], 1, -1) == 1   # đúng mép trên thân
    assert fb.trigger(m5, [[], [(102.0, -1), (113.0, 1)]], 1, -1) == 1   # đúng mép dưới thân
    assert fb.trigger(m5, [[], [(101.0, -1), (113.0, 1)]], 1, -1) is None  # ở râu dưới
    assert fb.trigger(m5, [[], [(112.0, -1), (113.0, 1)]], 1, -1) is None  # ở râu trên


def test_kich_hoat_bong_thua_bang_gia_dong():
    m5 = [B(100, 101, 99, 100), B(110, 115, 100, 102)]
    assert fb.trigger(m5, [[], [(105.0, -1), (102.0, 1)]], 1, -1) is None


def test_kich_hoat_vế_thua_k_tru_1_phai_lo_ca_luc_k_dong():
    # buy ở nến k-1 có p > C_{k-1} nhưng p ≤ C_k → không tính
    m5 = [B(100, 104, 95, 96), B(110, 115, 100, 102)]
    assert fb.trigger(m5, [[(101.0, 1)], [(105.0, -1)]], 1, -1) is None
    assert fb.trigger(m5, [[(103.0, 1)], [(105.0, -1)]], 1, -1) == 0


def test_kich_hoat_doji():
    m5 = [B(100, 101, 99, 100), B(105, 115, 100, 105)]
    assert fb.trigger(m5, [[], [(105.0, -1), (113.0, 1)]], 1, -1) is None
    assert fb.trigger(m5, [[], [(105.0, 1), (101.0, -1)]], 1, 1) is None


def test_kich_hoat_doi_xung_lat_dau():
    rng = np.random.default_rng(3)
    for _ in range(300):
        bars, bub = [], []
        for _k in range(2):
            o, c = rng.integers(90, 110, 2).astype(float)
            h, l = max(o, c) + rng.integers(0, 5), min(o, c) - rng.integers(0, 5)
            bars.append(B(o, h, l, c))
            bub.append([(float(rng.integers(l, h + 1)), int(rng.choice([-1, 1]))) for _ in range(rng.integers(0, 4))])
        flip = [B(-b.o, -b.l, -b.h, -b.c) for b in bars]
        fbub = [[(-p, -s) for p, s in x] for x in bub]
        for side in (-1, 1):
            assert fb.trigger(bars, bub, 1, side) == fb.trigger(flip, fbub, 1, -side)


# ---------------------------------------------------------------- 7. sổ 1
def make_day(m5, bub, *, H='Tang', Z=5.0, medr=20.0, back_prof=None, m1=None):
    d = Day(date='2026-10-01', m5=m5, bub=bub)
    d.H, d.Z, d.medr_prev = H, Z, medr
    d.nhom_bias = 'x'
    if back_prof is not None:
        src = Day(date='2026-09-30', m5=[], bub=[])
        src.prof = back_prof
        d.backs = [('D1', src)]
    d.dev_cum = None
    if m1 is not None:
        o, h, l, hm, idx = m1
        d.m1_o, d.m1_h, d.m1_l, d.m1_hm = map(np.asarray, (o, h, l, hm))
        d.m1_t = np.array(['t%d' % i for i in range(len(o))])
        d.m5_of_m1 = np.asarray(idx)
    return d


def back(val, poc, vah):
    p = Profile.build(0, [1.0])
    p.val, p.poc, p.vah = val, poc, vah
    p.delta = np.array([0.0])
    return p


# sell ở VAH 200 (POC 150, đích xa) — mẫu chạm vùng từ dưới lên
SELL_M5 = [B(190, 196, 188, 195, hm=595), B(196, 203, 192, 193, hm=600)]
SELL_BUB = [[], [(195.0, -1), (201.0, 1)]]


def test_s1_sell_vah_qua():
    d = make_day(SELL_M5, SELL_BUB, H='Giam', back_prof=back(100, 150, 200))
    c = fb.locked_value_candidates(d, 1, -1, 1)
    assert c and c[0]['moc'] == 'VAH' and c[0]['sl'] == max(203, 205) + 2 and c[0]['danh_nguoc'] == 0


@pytest.mark.parametrize('bars, ly_do', [
    ([B(190, 196, 188, 195), B(196, 194.9, 192, 193)], 'không chạm vùng'),          # H_mẫu < L − Z
    ([B(190, 196, 188, 195), B(206, 207, 192, 193)], 'O_đầu > L + Z'),
    ([B(190, 196, 188, 195), B(210, 212, 205, 206)], 'C_k > L + Z'),
])
def test_s1_tung_dieu_kien_vi_tri(bars, ly_do):
    bars[1].hm = 600
    lo, hi = min(bars[1].o, bars[1].c), max(bars[1].o, bars[1].c)
    bub = [[], [((lo + hi) / 2, -1), (bars[1].h, 1)]]
    d = make_day(bars, bub, H='Giam', back_prof=back(100, 150, 200))
    j = fb.trigger(bars, bub, 1, -1)
    assert j is not None
    assert fb.locked_value_candidates(d, 1, -1, j) == [], ly_do


def test_s1_tran_stop():
    d = make_day(SELL_M5, SELL_BUB, H='Giam', back_prof=back(100, 150, 200), medr=5.0)   # 2,5×5 = 12,5 < R = 14
    assert fb.locked_value_candidates(d, 1, -1, 1) == []
    assert fb.locked_value_candidates(d, 1, -1, 1, cap=False)


def test_s1_luat_dich_bien_2R():
    # đánh ngược (H Tăng mà sell VAH): R = 207 − 193 = 14 → cần đích ≤ 193 − 28 = 165
    d = make_day(SELL_M5, SELL_BUB, H='Tang', back_prof=back(100, 165, 200))
    c = fb.locked_value_candidates(d, 1, -1, 1)
    assert c and c[0]['danh_nguoc'] == 1                     # đúng 2R → nhận
    d2 = make_day(SELL_M5, SELL_BUB, H='Tang', back_prof=back(100, 165.25, 200))
    assert fb.locked_value_candidates(d2, 1, -1, 1) == []
    assert fb.locked_value_candidates(d2, 1, -1, 1, rule_target=False)


def test_s1_poc_theo_huong():
    d = make_day(SELL_M5, SELL_BUB, H='CanBang', back_prof=back(50, 200, 300))
    assert fb.locked_value_candidates(d, 1, -1, 1) == []
    d = make_day(SELL_M5, SELL_BUB, H='Giam', back_prof=back(50, 200, 300))
    assert fb.locked_value_candidates(d, 1, -1, 1)[0]['moc'] == 'POC'


def test_s1_uu_tien_moc():
    d = make_day(SELL_M5, SELL_BUB, H='Giam', back_prof=back(100, 150, 200))
    src2 = Day(date='x', m5=[], bub=[]); src2.prof = back(100, 199, 201)       # D2: POC 199 + VAH 201
    d.backs.append(('D2', src2))
    c = fb.locked_value_candidates(d, 1, -1, 1)
    assert [x['nhom'] for x in c][0] == 'D1'                                      # D1 trước D2
    d.backs = [('D2', src2)]
    c = fb.locked_value_candidates(d, 1, -1, 1)
    assert c[0]['moc'] == 'VAH' and c[1]['moc'] == 'POC'                          # gần đầu mút: |203−201|=2 < |203−199|=4


def test_s1_uu_tien_vah_truoc_poc_khi_cung_khoang_cach():
    d = make_day(SELL_M5, SELL_BUB, H='Giam', back_prof=back(100, 203, 203))
    c = fb.locked_value_candidates(d, 1, -1, 1)
    assert c[0]['moc'] == 'VAH' and c[1]['moc'] == 'POC'


# ---------------------------------------------------------------- 8. sổ 2
def mom_bars(c_k=93.0, w=(95.0,), b=(101.0,), prev_low=94.0, vwap=100.0):
    m5 = [B(100, 101, prev_low, prev_low + 1) for _ in range(6)] + [B(100, 102, 92, c_k, vwap=vwap)]
    bub = [[] for _ in range(6)] + [[(p, -1) for p in w] + [(p, 1) for p in b]]
    return m5, bub


def test_s2_qua():
    m5, bub = mom_bars()
    d = make_day(m5, bub, medr=20)
    s = fb.momentum_signal(d, 6, -1)
    assert s and s['sl'] == 104.0


def test_s2_max_B_bang_max_W_loai():
    m5, bub = mom_bars(w=(95.0,), b=(95.0,))
    assert fb.momentum_signal(make_day(m5, bub), 6, -1) is None


def test_s2_dong_bang_min_W_loai():
    m5, bub = mom_bars(c_k=95.0, w=(95.0,))
    assert fb.momentum_signal(make_day(m5, bub), 6, -1) is None


def test_s2_dong_bang_day_6_nen_loai():
    m5, bub = mom_bars(c_k=93.0, prev_low=92.0)   # C của 6 nến trước = 93 → không < min
    assert fb.momentum_signal(make_day(m5, bub), 6, -1) is None


def test_s2_vwap():
    m5, bub = mom_bars(vwap=93.0)
    assert fb.momentum_signal(make_day(m5, bub), 6, -1) is None


# ---------------------------------------------------------------- 8–9. mô phỏng
def test_sim_cung_nen_sl_tp_tinh_sl():
    o = [100, 100]; h = [100, 121]; l = [100, 89]; hm = [600, 601]
    r = fb.simulate(np.array(o, float), np.array(h, float), np.array(l, float), np.array(hm), 1, 1, 90.0)
    assert r['outcome'] == 'SL' and r['r'] == pytest.approx((-10 - 1) / 10)


def test_sim_tp_va_chi_phi():
    o = np.array([100, 100, 105], float); h = np.array([100, 106, 121], float); l = np.array([100, 95, 104], float)
    r = fb.simulate(o, h, l, np.array([600, 601, 602]), 1, 1, 90.0)
    assert r['outcome'] == 'TP' and r['exit_px'] == 120 and r['r'] == pytest.approx((20 - 1) / 10)


def test_sim_dong_1555():
    o = np.array([100, 101, 103], float); h = o + 1; l = o - 1
    r = fb.simulate(o, h, l, np.array([953, 954, 955]), 0, 1, 90.0)
    assert r['outcome'] == 'TIME' and r['exit_px'] == 103 and r['exit_i'] == 2


def test_sim_R_khong_duong_bo():
    o = np.array([100.0]); assert fb.simulate(o, o, o, np.array([600]), 0, 1, 100.0) is None
    assert fb.simulate(o, o, o, np.array([600]), 0, 1, 101.0) is None   # stop sai phía


def test_sim_hoa_von_tu_nen_sau():
    # buy 100, SL 90, R 10. Nến 1 chạm 110 (1R) và cũng quay về 100 → chưa dời (dời từ nến SAU) → không thoát
    o = np.array([100, 100, 105, 104], float); h = np.array([100, 110, 106, 105], float); l = np.array([100, 99, 99.5, 103], float)
    hm = np.array([600, 601, 602, 955])
    r = fb.simulate(o, h, l, hm, 0, 1, 90.0, tp_mult=None, be_at=1.0)
    assert r['outcome'] == 'BE' and r['exit_i'] == 2 and r['r'] == pytest.approx(-1 / 10) and r['hit1R']


def test_sim_cham_ca_sl_va_1R_tinh_sl():
    o = np.array([100, 100], float); h = np.array([100, 110], float); l = np.array([100, 90], float)
    r = fb.simulate(o, h, l, np.array([600, 601]), 0, 1, 90.0, tp_mult=None, be_at=1.0)
    assert r['outcome'] == 'SL' and not r['hit1R']


def test_run_book_vao_o_m1_sau_nen_k_va_khoa_moc():
    # 2 nến M5 (mỗi nến 5 M1) + nến M1 sau; lệnh sell vào ở open M1 thứ 10 (ngay sau nến k=1)
    m5 = [B(190, 196, 188, 195, hm=595), B(196, 203, 192, 193, hm=600), B(193, 260, 190, 250, hm=605),
          B(196, 203, 192, 193, hm=610), B(193, 194, 192, 193, hm=615)]
    bub = [[], [(195.0, -1), (201.0, 1)], [], [(195.0, -1), (201.0, 1)], []]
    n = 25
    o = np.full(n, 193.0); h = np.full(n, 194.0); l = np.full(n, 192.0)
    h[11] = 260.0                         # nến M1 thứ 11 quét SL → thua
    hm = np.arange(595, 595 + n); idx = np.repeat(np.arange(5), 5)
    d = make_day(m5, bub, H='Giam', back_prof=back(100, 150, 200), m1=(o, h, l, hm, idx))
    tr = fb.run_book(d, 1)
    assert tr[0]['t_entry'] == 't10' and tr[0]['outcome'] == 'SL'
    assert len(tr) == 1                   # nến k=3 cùng mốc D1-VAH bị khoá sau SL


def test_run_book_khong_khoa_sau_tp():
    m5 = [B(190, 196, 188, 195, hm=595), B(196, 203, 192, 193, hm=600), B(193, 194, 150, 160, hm=605),
          B(196, 203, 192, 193, hm=610), B(193, 194, 192, 193, hm=615)]
    bub = [[], [(195.0, -1), (201.0, 1)], [], [(195.0, -1), (201.0, 1)], []]
    n = 25
    o = np.full(n, 193.0); h = np.full(n, 194.0); l = np.full(n, 192.0)
    l[11] = 150.0                         # chạm TP (193 − 28 = 165)
    hm = np.arange(595, 595 + n); idx = np.repeat(np.arange(5), 5)
    d = make_day(m5, bub, H='Giam', back_prof=back(100, 150, 200), m1=(o, h, l, hm, idx))
    tr = fb.run_book(d, 1)
    assert [t['outcome'] for t in tr][0] == 'TP' and len(tr) == 2


def test_run_book_dang_co_lenh_bo_tin_hieu():
    m5 = [B(190, 196, 188, 195, hm=595), B(196, 203, 192, 193, hm=600), B(193, 194, 192, 193, hm=605),
          B(196, 203, 192, 193, hm=610), B(193, 194, 192, 193, hm=615)]
    bub = [[], [(195.0, -1), (201.0, 1)], [], [(195.0, -1), (201.0, 1)], []]
    n = 25
    o = np.full(n, 193.0); h = np.full(n, 194.0); l = np.full(n, 192.0)
    l[21] = 150.0                         # lệnh đầu thoát ở M1 21 ≥ M1 vào (20) của tín hiệu k=3 → bỏ
    hm = np.arange(595, 595 + n); idx = np.repeat(np.arange(5), 5)
    d = make_day(m5, bub, H='Giam', back_prof=back(100, 150, 200), m1=(o, h, l, hm, idx))
    assert len(fb.run_book(d, 1)) == 1


# ---------------------------------------------------------------- 10. lịch
def test_doi_gio_2026_11_01():
    df = pd.DataFrame(dict(datetime=['2026-10-30 13:30:00', '2026-11-02 14:30:00', '2026-11-02 13:30:00']))
    df = fb._ny(df)
    assert list(df.hm) == [570, 570, 510]
    assert list(df.nyd) == ['2026-10-30', '2026-11-02', '2026-11-02']


def test_phien_thieu_bi_bo_va_khong_lam_hom_truoc():
    def mk(day_utc, n):
        t = pd.date_range(day_utc + ' 13:30', periods=n, freq='1min').strftime('%Y-%m-%d %H:%M:%S')
        bars = pd.DataFrame(dict(datetime=t, open=100.0, high=101.0, low=99.0, close=100.0, volume=10, delta=0))
        lv = pd.DataFrame(dict(datetime=t, price=100.0, bid_vol=5, ask_vol=5, volume=10))
        return bars, lv
    parts = [mk('2026-10-05', 390), mk('2026-10-06', 300), mk('2026-10-07', 390), mk('2026-10-08', 390)]
    bars = pd.concat([p[0] for p in parts]); lv = pd.concat([p[1] for p in parts])
    days = fb.build_days(bars, lv, extra_thresholds=())
    assert [d.date for d in days] == ['2026-10-05', '2026-10-07', '2026-10-08']
    assert days[1].prev.date == '2026-10-05'
    assert [d.date for d in fb.trading_days(days, ('2026-01-01', '2026-12-31'))] == ['2026-10-08']
