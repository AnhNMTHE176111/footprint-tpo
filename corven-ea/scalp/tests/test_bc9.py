# -*- coding: utf-8 -*-
"""Test bc9.py (bối cảnh bản 9, SPEC-BAN9.md mục 1 – 2): nến ra xa phải đủ N_XA nến liên tiếp (dựng tay từng nhánh, đối chiếu bản Python thuần viết
theo lời, lật gương, cắt cụt, nlt = 1 trùng bc7.ghe), chọn zone, thứ tự của cột nhom (tại zone chỉ lệnh đảo chiều được vào), không nhìn tương lai, và
trên dữ liệu thật: zone của lệnh 743 / 744 và lệnh 699 của trang bản 8. Dữ liệu thật chỉ xét giai đoạn học; không test nào chấm lệnh."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc7
import bc8
import bc9
import r27_ban7 as r27
import r28_ban8 as r28
import v8
from trap import data
from test_trap import need_cache, side, _cut
from test_bc7 import zone_tab, rnd, TU_TREN
from test_bc8 import RGT, C12, ref_qua

LO, HI, X = 100.0, 110.0, 10.0                       # zone cao 10 điểm; đóng lệch xa = đóng trên 120 hoặc dưới 90
F = lambda x: np.array(x, float)
I = lambda x: np.array(x, np.int64)
NS = types.SimpleNamespace
TREN3 = [(126, 121, 125)] * 3                        # ba nến liên tiếp đóng trên 120: giá đã ra xa phía trên
DUOI3 = [(89, 80, 85)] * 3


# ================================================================ công cụ
def chay(sd, bars, nlt=3, seg=None, lo=LO, hi=HI, x=X, a=0):
    """bars = [(high, low, close)] viết cho giá tới từ TRÊN; sd = −1 lật gương rồi đổi dấu den trở lại. -> den, act, rt."""
    h, l, c = F(bars).T
    seg = np.zeros(len(c), np.int64) if seg is None else I(seg)
    if sd > 0:
        d, ac, r = bc9.ghe9(h, l, c, seg, a, len(c) - 1, lo, hi, x, nlt)
    else:
        d, ac, r = bc9.ghe9(-l, -h, -c, seg, a, len(c) - 1, -hi, -lo, x, nlt)
        d = -d
    return d.tolist(), ac.tolist(), r.tolist()


def ref_ghe9(h, l, c, seg, lo, hi, x, nlt):
    """Viết lại theo lời ở đầu bc9.py, không nhìn cách làm của bản numba. Nến ra xa = nến mà nó và nlt − 1 nến liền trước (cùng đoạn dữ liệu) đều
    đóng cửa lệch xa về cùng một phía; phần còn lại y như luật ghé zone của bản 7: với mỗi nến j dò ngược tìm nến ra xa gần nhất."""
    n = len(c)
    lech = lambda i: 1 if c[i] > hi + x else -1 if c[i] < lo - x else 0
    cham = lambda i: h[i] >= lo and l[i] <= hi
    den, act, rt = [], [], []
    for j in range(n):
        a = j
        while a > 0 and seg[a - 1] == seg[j]:
            a -= 1                                    # đầu đoạn dữ liệu

        def ra(i):
            s = lech(i)
            return s if s and i - nlt + 1 >= a and all(lech(k) == s for k in range(i - nlt + 1, i)) else 0
        far = [i for i in range(a, j + 1) if ra(i)]
        if not far:
            den.append(0); act.append(False); rt.append(False)
            continue
        e = far[-1]; d = ra(e)
        touch = [i for i in range(e + 1, j + 1) if cham(i)]
        den.append(d); act.append(bool(touch))
        if not touch:
            rt.append(False)
            continue
        truoc = 0
        for q in range(len(far) - 1, 0, -1):          # lần ghé liền trước: gặp một lần ghé giữa hai nến ra xa, hoặc gặp phía khác
            p, e2 = far[q - 1], far[q]
            if ra(p) != ra(e2) or any(cham(i) for i in range(p + 1, e2)):
                truoc = ra(p)
                break
        rt.append(truoc == -d)
    return den, act, rt


# ================================================================ ghe9: từng nhánh
@side
def test_mot_hai_nen_dong_lech_xa_chua_la_ra_xa(sd):
    """Phải đủ 3 nến LIÊN TIẾP cùng đóng lệch xa về một phía; nến thứ ba trở đi là nến ra xa."""
    assert chay(sd, [(126, 121, 125)])[0] == [0] and chay(sd, [(126, 121, 125)] * 2)[0] == [0, 0]
    assert chay(sd, TREN3)[0] == [0, 0, 1] and chay(sd, TREN3 + [(130, 124, 128)])[0] == [0, 0, 1, 1]
    assert chay(sd, DUOI3)[0] == [0, 0, -1]
    ngat = [(126, 121, 125), (127, 122, 126), (121, 116, 119), (128, 123, 127), (128, 123, 127)]      # nến giữa đóng 119: dãy đứt, đếm lại từ đầu
    assert chay(sd, ngat)[0] == [0] * 5 and chay(sd, ngat + [(128, 123, 127)])[0] == [0] * 5 + [1]
    doi = [(126, 121, 125), (127, 122, 126), (89, 80, 85), (89, 80, 85), (126, 121, 125)]            # đổi phía giữa chừng: đếm lại từ 1
    assert chay(sd, doi)[0] == [0] * 5
    assert chay(sd, TREN3, nlt=2)[0] == [0, 1, 1] and chay(sd, TREN3, nlt=1)[0] == [1, 1, 1] and chay(sd, TREN3, nlt=4)[0] == [0, 0, 0]


@side
def test_dung_bang_bien_thi_chua_lech_xa(sd):
    assert chay(sd, [(121, 119, 120)] * 3)[0] == [0, 0, 0] and chay(sd, [(121, 119, 120.25)] * 3)[0] == [0, 0, 1]
    assert chay(sd, [(91, 89, 90)] * 3)[0] == [0, 0, 0] and chay(sd, [(91, 89, 89.75)] * 3)[0] == [0, 0, -1]
    assert chay(sd, [(121, 119, 120.25), (121, 119, 120), (121, 119, 120.25), (121, 119, 120.25)])[0] == [0, 0, 0, 0]


@side
def test_lenh_743_mot_nen_dong_sau_duoi_zone_roi_bat_len(sd):
    """Giá tới từ trên, ghé zone, MỘT nến (rồi HAI nến) đóng dưới zone hơn một lần chiều cao, rồi bật lên lại: bản 9 coi giá vẫn đang quanh zone và
    vẫn tới từ trên (lệnh đảo chiều là buy); bản 7, 8 (nlt = 1) coi là giá đã xuống hẳn dưới zone."""
    bars = TREN3 + [(112, 104, 106), (107, 84, 85), (104, 86, 103), (99, 82, 84), (95, 80, 83), (108, 84, 107)]
    d, a, r = chay(sd, bars)
    assert d == [0, 0] + [1] * 7 and a == [False] * 3 + [True] * 6 and r == [False] * 9
    d1, a1, r1 = chay(sd, bars, nlt=1)
    assert d1 == [1, 1, 1, 1, -1, -1, -1, -1, -1] and a1 == [False, False, False, True, False, True, False, False, True]
    assert r1 == [False] * 5 + [True, False, False, False]                                  # bản 7: nến 5 còn được coi là "retest zone đã phá"
    d3, a3, r3 = chay(sd, bars[:7] + [(95, 80, 83), (94, 80, 82), (101, 84, 99)])            # ba nến liền đóng dưới 90: lúc này mới là phá zone
    assert d3 == [0, 0, 1, 1, 1, 1, 1, 1, -1, -1] and a3 == [False] * 3 + [True] * 5 + [False, True] and r3 == [False] * 9 + [True]


@side
def test_nen_dong_lech_xa_chua_du_day_van_la_nen_cham(sd):
    """Nến đóng lệch xa nhưng chưa đủ dãy được coi như nến thường: râu còn chạm zone thì mở lần ghé."""
    d, a, r = chay(sd, TREN3 + [(112, 84, 85), (95, 80, 84)])
    assert d == [0, 0, 1, 1, 1] and a == [False, False, False, True, True]
    d, a, r = chay(sd, TREN3 + [(99, 84, 85), (98, 80, 84), (97, 82, 83), (101, 90, 99)])    # không nến nào chạm; đủ ba nến dưới: nhảy qua zone → quay lại là retest
    assert d == [0, 0, 1, 1, 1, -1, -1] and a == [False] * 6 + [True] and r == [False] * 6 + [True]


@side
def test_nen_ra_xa_khong_tinh_la_cham(sd):
    """Nến ra xa (nến thứ ba trở đi của dãy) có râu chạm zone: không mở lần ghé mới; hai nến đầu của một dãy mới thì còn là nến thường nên có."""
    d, a, r = chay(sd, TREN3 + [(123, 109, 122)])                                            # nối tiếp dãy cũ: vẫn là nến ra xa
    assert d == [0, 0, 1, 1] and a == [False] * 4
    d, a, r = chay(sd, TREN3 + [(119, 111, 118), (123, 109, 122), (124, 121, 123), (125, 109, 124), (119, 110, 118)])
    assert d == [0, 0, 1, 1, 1, 1, 1, 1] and a == [False, False, False, False, True, True, False, True] and r == [False] * 8


@side
def test_pha_roi_retest(sd):
    """Tới từ trên, ghé, ba nến đóng sâu dưới zone (zone bị phá), quay lên chạm lại: retest. Ra xa xuống lại rồi quay lên lần nữa: hết là retest."""
    bars = TREN3 + [(112, 104, 106)] + DUOI3 + [(101, 91, 100)] + DUOI3 + [(102, 91, 99)]
    d, a, r = chay(sd, bars)
    assert d == [0, 0, 1, 1, 1, 1, -1, -1, -1, -1, -1, -1]
    assert a == [False, False, False, True, True, True, False, True, True, True, False, True]
    assert r == [False] * 7 + [True, True, True, False, False]


@side
def test_doi_doan_du_lieu_va_chay_tu_giua_mang(sd):
    assert chay(sd, TREN3, seg=[0, 0, 1])[0] == [0, 0, 0] and chay(sd, TREN3 + TREN3[:2], seg=[0, 0, 1, 1, 1])[0] == [0, 0, 0, 0, 1]
    d, a, r = chay(sd, TREN3 + [(112, 104, 106), (111, 103, 105)], seg=[0, 0, 0, 0, 1])
    assert d == [0, 0, 1, 1, 0] and a == [False, False, False, True, False]                 # đổi đoạn: trạng thái về 0
    assert chay(sd, TREN3 + [(112, 104, 106)], a=1)[0] == [0, 0, 0] and chay(sd, [(126, 121, 125)] + TREN3, a=1)[0] == [0, 0, 1]      # không nhìn nến trước a


# ================================================================ ghe9: đối chiếu, lật gương, cắt cụt
ZONES = [(100, 110, 10), (104, 106, 2), (95, 112, 8.5), (90, 130, 0)]


@pytest.mark.parametrize('nlt', [1, 2, 3, 5])
@pytest.mark.parametrize('zone', ZONES, ids=str)
@pytest.mark.parametrize('seed', range(6))
def test_ghe9_doi_chieu(seed, zone, nlt):
    h, l, c, seg, _ = rnd(seed)
    lo, hi, x = zone
    d, a, r = bc9.ghe9(h, l, c, seg, 0, len(c) - 1, lo, hi, x, nlt)
    assert (d.tolist(), a.tolist(), r.tolist()) == ref_ghe9(h, l, c, seg, lo, hi, x, nlt)
    d2, a2, r2 = bc9.ghe9(-l, -h, -c, seg, 0, len(c) - 1, -float(hi), -float(lo), x, nlt)   # lật gương
    assert (d == -d2).all() and (a == a2).all() and (r == r2).all()


@pytest.mark.parametrize('zone', ZONES, ids=str)
def test_ghe9_du_nhanh_va_khac_ban_7(zone):
    """Bộ số ngẫu nhiên đi qua đủ nhánh với nlt = 3, và nlt = 3 thật sự cho kết quả khác nlt = 1 (nếu không, test đối chiếu không nói lên điều gì)."""
    lo, hi, x = zone
    tong, khac = np.zeros(5, np.int64), 0
    for seed in range(6):
        h, l, c, seg, _ = rnd(seed)
        d, a, r = bc9.ghe9(h, l, c, seg, 0, len(c) - 1, lo, hi, x, 3)
        tong += [(d > 0).sum(), (d < 0).sum(), a.sum(), r.sum(), seg[-1]]
        khac += (d != bc7.ghe(h, l, c, seg, 0, len(c) - 1, lo, hi, x)[0]).sum()
    assert (tong[:3] > 300).all() and tong[3] > 30 and tong[4] > 8 and khac > 100


@pytest.mark.parametrize('zone', ZONES, ids=str)
@pytest.mark.parametrize('seed', range(6))
def test_nlt_1_la_ghe_cua_ban_7(seed, zone):
    h, l, c, seg, r = rnd(seed)
    lo, hi, x = zone
    for a, b in [(0, len(c) - 1)] + [tuple(sorted(r.integers(0, len(c), 2).tolist())) for _ in range(4)]:
        assert all((u == v).all() for u, v in zip(bc9.ghe9(h, l, c, seg, a, b, lo, hi, x, 1), bc7.ghe(h, l, c, seg, a, b, lo, hi, x)))


@pytest.mark.parametrize('nlt', [2, 3, 5])
@pytest.mark.parametrize('seed', range(4))
def test_ghe9_cat_cut(seed, nlt):
    """Trạng thái tại nến j chỉ dùng nến ≤ j."""
    h, l, c, seg, r = rnd(seed)
    full = bc9.ghe9(h, l, c, seg, 0, len(c) - 1, 100., 110., 10., nlt)
    for k in r.integers(5, len(c), 6):
        cut = bc9.ghe9(h[:k], l[:k], c[:k], seg[:k], 0, k - 1, 100., 110., 10., nlt)
        assert all((u[:k] == v).all() for u, v in zip(full, cut))


# ================================================================ zone9
def z9(sd, bars, sig, zones=((LO, HI, 0, 99),), nlt=3):
    """bars viết cho giá tới từ TRÊN (lệnh đảo chiều là buy); sig = [(phía viết theo buy, i_k0, i_sig)]. sd = −1 lật gương."""
    h, l, c = F(bars).T
    Z = zone_tab(zones)
    if sd < 0:
        h, l, c = -l, -h, -c
        Z['lo'], Z['hi'] = -Z.hi.values, -Z.lo.values
    S = pd.DataFrame([(sd * s, a, b) for s, a, b in sig], columns=['side', 'i_k0', 'i_sig'])
    V = bc9.zone9(Z, dict(h=h, l=l, c=c), S, np.zeros(len(c), np.int64), lb=50, nlt=nlt)
    V['zv_den'] *= sd
    return V


@side
def test_zone9_huong_sau_mot_nen_dong_sau(sd):
    """Sau một nến đóng sâu dưới zone rồi bật lên: bản 9 vẫn coi giá tới từ trên → buy là đảo chiều, sell là cùng hướng. Bản 7 (nlt = 1) ngược lại."""
    bars = TREN3 + [(112, 104, 106), (107, 84, 85), (104, 86, 103)]
    sig = [(1, 5, 5), (-1, 5, 5), (1, 4, 4), (-1, 4, 4)]
    V = z9(sd, bars, sig)
    assert V.zv_id.tolist() == [0] * 4 and V.zv_den.tolist() == [1] * 4 and V.zv_dc.tolist() == [True, False, True, False]
    assert V.zv_vt.tolist() == ['trong', 'trong', 'qua', 'qua'] and V.zv_dist.tolist() == [0, 0, 15, 15] and not V.zv_rt.any()
    V1 = z9(sd, bars, sig, nlt=1)
    assert V1.zv_id.tolist() == [0, 0, -1, -1] and V1.zv_den.tolist()[:2] == [-1, -1] and V1.zv_dc.tolist() == [False, True, False, False] and V1.zv_rt.tolist()[:2] == [True, True]


def test_zone9_nlt_1_la_zone7_va_tin_hieu_hong():
    r = np.random.default_rng(11)
    h, l, c, seg, _ = rnd(3)
    Z = zone_tab([(100, 110, 60, 500), (104, 106, 0, 799), (118, 124, 200, 700), (80, 92, 300, 799), (101, 103, 400, 399)])
    j = np.sort(r.integers(60, len(c), 300))
    S = pd.DataFrame(dict(side=r.choice([1, -1], 300), i_k0=j - r.integers(0, 6, 300), i_sig=j), index=r.permutation(300))
    P = dict(h=h, l=l, c=c)
    a, b = bc9.zone9(Z, P, S, seg, lb=40, nlt=1), bc7.zone7(Z, P, S, seg, lb=40)
    pd.testing.assert_frame_equal(a, b)
    assert (a.zv_id >= 0).sum() > 100 and a.zv_dc.sum() > 30
    c3 = bc9.zone9(Z, P, S, seg, lb=40)
    assert bc9.zone9.__defaults__ == (1.0, 2880, 3) and ((c3.zv_den != a.zv_den) & (c3.zv_id >= 0)).sum() > 10 and c3.index.equals(S.index)
    for bad in (dict(side=[0], i_k0=[0], i_sig=[1]), dict(side=[1], i_k0=[1], i_sig=[0]), dict(side=[1], i_k0=[0], i_sig=[len(c)]), dict(side=[1], i_k0=[-1], i_sig=[1])):
        with pytest.raises(ValueError):
            bc9.zone9(Z, P, pd.DataFrame(bad), seg)
    with pytest.raises(ValueError):
        bc9.trang_thai9(Z, P, seg, nlt=0)
    V = bc9.zone9(Z, P, pd.DataFrame(dict(side=I([]), i_k0=I([]), i_sig=I([]))), seg)
    assert len(V) == 0 and 'zv_dc' in V


# ================================================================ nhom9 / context9: thứ tự của cột nhom
BARS12 = [(c + 4, c - 4, c) for c in C12]            # C12: giá đóng 115, 95, 115, 95, 115 rồi đứng ở 105; zone 100 – 110 bị xuyên lần 1 – 4 ở nến 1 – 4


def n9(S=None, **kw):
    """Zone nhãn 5 (100 – 110: bị xuyên 4 lần ở nến 4, range đè lên được xác nhận ở nến 6) và zone nhãn 8 (200 – 210). X = 2 điểm (kx = 0,2) với
    một nến là đủ ra xa, nên nến 0 (đóng 115) cho phía giá tới = trên, mỗi nến đóng 95 / 115 sau đó đổi phía."""
    h, l, c = F(BARS12).T
    S = pd.DataFrame(dict(side=[1, -1, 1, -1, 1, -1, 1], i_k0=[5, 5, 6, 7, 2, 3, 9], i_sig=[5, 5, 6, 7, 2, 3, 9])) if S is None else S
    Z = zone_tab([(LO, HI, 0, 11), (200, 210, 0, 11)]); Z.index = [5, 8]
    N = NS(Z=Z, rg=lambda tf: dict(ranges=RGT((3, 6, 120, 108))) if tf == 1 else 1 / 0)
    return bc9.nhom9(NS(seg=np.zeros(12, np.int64)), dict(h=h, l=l, c=c), S, N, **dict(dict(kx=0.2, lb=50, nlt=1), **kw)), S


def test_thu_tu_nhom():
    """ngoai → zone_gt → zone (đảo chiều) / zone_sai (cùng hướng giá đã đi tới). Chỉ 'zone' được vào."""
    V, S = n9()
    assert tuple(V.columns) == bc9.COT_ZONE and V.index.equals(S.index)
    # nến 4 đóng 115 (ra xa phía trên), nến 5 đóng 105 chạm zone: giá tới từ trên → buy đảo chiều, sell cùng hướng; nến 6, 7: range đã được xác nhận → zone hết hiệu lực
    assert V.nhom.tolist() == ['zone', 'zone_sai', 'zone_gt', 'zone_gt', 'ngoai', 'ngoai', 'zone_gt']
    assert V.zv_id.tolist() == [5, 5, 5, 5, -1, -1, 5] and V.zv_den.tolist()[:4] == [1, 1, 1, 1] and V.zv_dc.tolist() == [True, False, True, False, False, False, True]
    assert V.zv_qua.tolist() == [4, 4, 4, 4, 0, 0, 4] and V.zv_gt.tolist() == [False, False, True, True, False, False, True]
    assert V.zv_gt_tu.tolist() == [-1, -1, 6, 6, -1, -1, 6] and V.zv_gt_rid.tolist() == [-1, -1, 3, 3, -1, -1, 3]
    assert V.nhom_ten.tolist() == [bc9.TEN9[k] for k in V.nhom] and V.zv_label.tolist()[:2] == ['zone 0', 'zone 0']
    assert bc9.VAO9 == ('zone',) and set(bc9.NHOM9) == set(bc9.TEN9) == {'zone', 'zone_sai', 'zone_gt', 'ngoai'} and bc9.N_XA == 3
    assert bc9.nhom9.__defaults__ == (None, 1.0, 2880, 3, 4, True) and bc9.context9.__defaults__ == (None, 1.0, 2880, 3, 4, True)


def test_moc_tuong_lai_khong_duoc_lo_ra():
    """Tín hiệu ở nến 5: zone đã bị xuyên đủ 4 lần nhưng range chỉ được xác nhận ở nến 6 → còn hiệu lực, không cột nào ghi mốc nến 6."""
    V, _ = n9()
    assert (V.nhom[0], V.zv_gt[0], V.zv_gt_tu[0], V.zv_gt_rid[0]) == ('zone', False, -1, -1)
    Y, _ = n9(can_rg=False)                                                                  # công tắc đo: không cần range → hết hiệu lực từ nến 4
    assert Y.nhom.tolist() == ['zone_gt', 'zone_gt', 'zone_gt', 'zone_gt', 'ngoai', 'ngoai', 'zone_gt'] and Y.zv_gt_tu.tolist()[:2] == [4, 4] and Y.zv_gt_rid.tolist()[:3] == [-1, -1, 3]
    W, _ = n9(n_qua=5)
    assert W.nhom.tolist() == ['zone', 'zone_sai', 'zone', 'zone_sai', 'ngoai', 'ngoai', 'zone'] and not W.zv_gt.any()


def test_nhom9_so_nen_lien_tiep_doi_huong():
    """Cùng bộ nến, nlt = 3: không dãy nào đủ ba nến đóng lệch xa liên tiếp → chưa biết phía giá tới → không tín hiệu nào tại zone."""
    V, _ = n9(nlt=3)
    assert (V.nhom == 'ngoai').all() and (V.zv_id == -1).all() and (V.zv_qua == 0).all() and not V.zv_gt.any()
    S = pd.DataFrame(dict(side=[1, -1], i_k0=[5, 5], i_sig=[5, 5]))
    h, l, c = F([(119, 111, 115)] * 3 + [(99, 91, 95), (119, 111, 115), (109, 101, 105)]).T      # ba nến trên zone → một nến đóng dưới → một nến trên → về zone
    Z = zone_tab([(LO, HI, 0, 11)])
    N = NS(Z=Z, rg=lambda tf: dict(ranges=RGT()))
    f = lambda nlt: bc9.nhom9(NS(seg=np.zeros(6, np.int64)), dict(h=h, l=l, c=c), S, N, kx=0.2, lb=50, nlt=nlt)
    assert f(3).nhom.tolist() == ['zone', 'zone_sai'] and f(3).zv_den.tolist() == [1, 1] and f(3).zv_qua.tolist() == [2, 2] and not f(3).zv_rt.any()
    assert f(1).nhom.tolist() == ['zone', 'zone_sai'] and f(1).zv_rt.all()                    # bản 7: cũng từ trên, nhưng coi là "retest zone đã phá"
    assert f(2).zv_den.tolist() == [1, 1] and f(4).nhom.tolist() == ['ngoai', 'ngoai']


def test_context9_ghep_cot(monkeypatch):
    """context9 = cột của bc.context (nhom → nhom6) + đúng các cột của nhom9, giữ index."""
    V, S = n9()
    B = pd.DataFrame(dict(in_rg=[True] * len(S), nhom='cu', nhom_ten='Cũ', big=1), index=S.index)
    goi = []
    monkeypatch.setattr(bc9.bc, 'context', lambda D, P, S, N=None, **kw: (goi.append(kw), B.copy())[1])
    h, l, c = F(BARS12).T
    Z = zone_tab([(LO, HI, 0, 11), (200, 210, 0, 11)]); Z.index = [5, 8]
    N = NS(Z=Z, rg=lambda tf: dict(ranges=RGT((3, 6, 120, 108))))
    X = bc9.context9(NS(seg=np.zeros(12, np.int64)), dict(h=h, l=l, c=c), S, N=N, kx=0.2, lb=50, nlt=1, K_T=2.0)
    assert goi == [dict(K_T=2.0)] and list(X.columns) == ['in_rg', 'nhom6', 'nhom6_ten', 'big'] + list(bc9.COT_ZONE) and X.index.equals(S.index)
    pd.testing.assert_frame_equal(X[list(bc9.COT_ZONE)], V)
    assert (X.nhom6 == 'cu').all() and X.nhom.tolist()[:2] == ['zone', 'zone_sai']           # bối cảnh bản 6 (đang trong range) không còn quyết định gì
    for kw in (dict(can_rg=False), dict(n_qua=5), dict(nlt=3)):                              # mọi công tắc của nhom9 đi qua context9 nguyên vẹn
        Y = bc9.context9(NS(seg=np.zeros(12, np.int64)), dict(h=h, l=l, c=c), S, N=N, **dict(dict(kx=0.2, lb=50, nlt=1), **kw))
        pd.testing.assert_frame_equal(Y[list(bc9.COT_ZONE)], n9(**kw)[0])
        assert Y.nhom.tolist() != X.nhom.tolist()


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v8.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S = v8.signals8(D, P, m, Z=N.Z)
    s = S[['side', 'i_k0', 'i_sig', 's0']]
    return NS(D=D, P=P, m=m, N=N, S=S, s=s, X=bc9.context9(D, P, s, N=N))


@need_cache
def test_that_bat_bien(real):
    S, X, P, Z = real.S, real.X, real.P, real.N.Z
    j, c, seg = S.i_sig.values, P['c'], np.asarray(real.D.seg)
    assert X.index.equals(S.index) and set(X.nhom) == set(bc9.NHOM9) and (X.nhom_ten == X.nhom.map(bc9.TEN9)).all()
    tai, dc, gt = X.zv_id.values >= 0, X.zv_dc.values, X.zv_gt.values
    assert ((X.nhom.values == 'ngoai') == ~tai).all() and ((X.nhom.values == 'zone_gt') == gt).all() and not (gt & ~tai).any() and not (dc & ~tai).any()
    assert ((X.nhom.values == 'zone') == (tai & ~gt & dc)).all() and ((X.nhom.values == 'zone_sai') == (tai & ~gt & ~dc)).all()
    assert (X.zv_den.values[tai] != 0).all() and (dc[tai] == (X.zv_den.values[tai] == S.side.values[tai])).all()      # đảo chiều = giá tới từ trên thì buy, từ dưới thì sell
    assert ((X.zv_gt_tu.values >= 0) == gt).all() and ((X.zv_gt_rid.values >= 0) == gt).all() and (X.zv_gt_tu.values <= j).all()
    assert (X.zv_qua.values[~tai] == 0).all() and (X.zv_qua.values[gt] >= bc8.N_QUA).all()
    z = Z.loc[X.zv_id.values[tai]]
    assert (z.i_known.values <= j[tai]).all() and (z.i_exp.values >= j[tai]).all() and (z.lo.values == X.zv_lo.values[tai]).all() and (z.label.values == X.zv_label.values[tai]).all()
    r = np.random.default_rng(4)
    for q in r.choice(np.flatnonzero(tai), 150, replace=False):                               # đếm lại số lần xuyên bằng bản viết theo lời
        zz = Z.loc[X.zv_id.values[q]]
        assert len(ref_qua(c, seg, int(zz.i_known), int(j[q]), zz.lo, zz.hi)) == X.zv_qua.values[q]
    B = bc.context(real.D, P, real.s, N=real.N)                                               # cột của bản 6 giữ nguyên
    pd.testing.assert_frame_equal(X[B.columns.drop(['nhom', 'nhom_ten'])], B.drop(columns=['nhom', 'nhom_ten']))
    assert (X.nhom6.values == B.nhom.values).all()
    n = X.nhom.value_counts()
    assert 400 < n['zone'] < 600 and 250 < n['zone_sai'] < 450 and 250 < n['zone_gt'] < 400 and n['ngoai'] > 3000


@need_cache
def test_that_nlt_1_la_boi_canh_ban_8(real):
    """nlt = 1 cho lại đúng mọi cột zone của bc8.context8; 'zone' + 'zone_sai' của bản 9 khi đó = mục Tại zone của bản 8."""
    X8 = bc8.context8(real.D, real.P, real.s, N=real.N)
    V = bc9.nhom9(real.D, real.P, real.s, real.N, nlt=1)
    cot = [k for k in bc9.COT_ZONE if k not in ('nhom', 'nhom_ten')]
    pd.testing.assert_frame_equal(V[cot], X8[cot])
    assert (np.isin(V.nhom.values, ('zone', 'zone_sai')) == (X8.nhom.values == 'zone')).all() and ((V.nhom.values == 'zone_gt') == (X8.nhom.values == 'zone_gt')).all()
    assert (V.nhom.values != real.X.nhom.values).sum() > 100                                  # và luật 3 nến thật sự đổi kết quả


@need_cache
def test_that_zone_cua_lenh_743_744_va_699(real):
    """Zone "VAL hôm qua" 30.197 – 30.239 ngày 01/07. Nến 21:45 và 21:58 mỗi nến đóng dưới 30.155 (xa hơn một lần chiều cao zone) rồi giá bật lên:
    bản 7, 8 đổi phía giá tới thành "từ dưới"; bản 9 giữ "từ trên" suốt 21:40 – 23:12 → buy là đảo chiều (lệnh 744, 746, 748), sell là cùng hướng (743).
    Lệnh 699 của trang bản 8 (sell 20:26 ngày 30/06 tại zone hỗ trợ) là lệnh cùng hướng giá đã đi tới → 'zone_sai'."""
    D, S, X, P, Z = real.D, real.S, real.X, real.P, real.N.Z
    n = lambda s: r27.nen(D, '2026-' + s)
    q = np.flatnonzero((S.i_sig.values == n('07-01 23:12')) & (S.side.values == 1))
    zid = int(X.zv_id.values[q[0]]); z = Z.loc[zid]
    off = r28.lech(D, n('07-01 23:12'))
    assert (z.lo - off, z.hi - off) == (30197.0, 30239.0) and X.nhom.values[q[0]] == 'zone' and X.zv_den.values[q[0]] == 1
    a0, b0 = max(int(z.i_known) - bc7.LB, 0), min(int(z.i_exp), D.n - 1)
    h, l, c, seg = P['h'], P['l'], P['c'], np.asarray(D.seg, np.int64)
    d9 = bc9.ghe9(h, l, c, seg, a0, b0, z.lo, z.hi, z.hi - z.lo, 3)[0]
    d7 = bc7.ghe(h, l, c, seg, a0, b0, z.lo, z.hi, z.hi - z.lo)[0]
    den = lambda d, s: int(d[n(s) - a0])
    assert [c[n(s)] - off for s in ('07-01 21:45', '07-01 21:58')] == [30154.0, 30147.25] and z.lo - (z.hi - z.lo) - off == 30155.0
    assert [den(d7, s) for s in ('07-01 21:44', '07-01 21:45', '07-01 21:58', '07-01 22:06', '07-01 22:10')] == [1, -1, -1, -1, -1]
    assert (d9[n('07-01 21:40') - a0:n('07-01 23:12') - a0 + 1] == 1).all()
    w = pd.DataFrame(dict(side=[-1, 1], i_k0=[n('07-01 22:04'), n('07-01 22:09')], i_sig=[n('07-01 22:06'), n('07-01 22:10')]))
    V = bc9.zone9(Z, P, w, D.seg)
    assert V.zv_dc.tolist() == [False, True] and V.zv_id.tolist()[1] == zid                   # sell 22:06 không còn là lệnh đảo chiều; buy sau nến trap 22:09 là đảo chiều
    V1 = bc9.zone9(Z, P, w, D.seg, nlt=1)
    assert V1.zv_dc.tolist() == [True, False] and V1.zv_id.tolist() == [zid, zid]             # bản 7, 8: ngược lại
    q = np.flatnonzero((S.i_sig.values == n('06-30 20:26')) & (S.side.values == -1))
    assert len(q) == 1 and X.nhom.values[q[0]] == 'zone_sai' and X.zv_den.values[q[0]] == 1 and 'Hỗ trợ' in X.zv_label.values[q[0]]
    q = np.flatnonzero((S.i_sig.values == n('06-30 20:25')) & (S.side.values == 1))           # lệnh buy liền trước (đã chấm "Vào đúng") vẫn được vào
    assert len(q) == 1 and X.nhom.values[q[0]] == 'zone' and X.zv_id.values[q[0]] == X.zv_id.values[np.flatnonzero((S.i_sig.values == n('06-30 20:26')) & (S.side.values == -1))[0]]


@need_cache
def test_that_cat_cut(real):
    """Cắt dữ liệu ngay sau một nến xác nhận: bối cảnh bản 9 của mọi tín hiệu trước đó y hệt (không nhìn tương lai)."""
    S, X = real.S, real.X
    r = np.random.default_rng(3)
    j = S.i_sig.values
    gt = np.flatnonzero(X.zv_gt.values & (j > 30000))
    dao = np.flatnonzero((X.nhom.values == 'zone') & (j > 30000))
    for k in (int(j[r.choice(gt)]) + 1, int(j[r.choice(dao)]) + 1, int(r.choice(j[j > 30000])) + 1):
        d = _cut(real.D, k); d.tpp = real.D.tpp
        P = {q: (v[:k] if isinstance(v, np.ndarray) and len(v) == real.D.n else v) for q, v in real.P.items()}
        Z = real.N.Z[real.N.Z.i_known < k]
        M = bc.Nguon(d, Z=Z.assign(i_exp=Z.i_exp.clip(upper=k - 1)), cache=False)
        s = real.s[j < k]
        cut = bc9.context9(d, P, s, N=M)
        assert len(s) > 300
        pd.testing.assert_frame_equal(cut, X.loc[s.index], check_dtype=False)
