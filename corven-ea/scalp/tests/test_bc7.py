# -*- coding: utf-8 -*-
"""Test bc7.py (bối cảnh bản 7, SPEC-BAN7.md mục 2): luật ghé zone dựng tay từng nhánh, đối chiếu bản Python thuần viết theo lời đặc tả, lật
gương, cắt cụt, chọn zone cho tín hiệu, thứ tự của cột nhom, và 22 lệnh bản 6 người học đã chấm hướng. Dữ liệu thật chỉ xét giai đoạn học;
không test nào chấm lệnh."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc7
import r27_ban7 as r27
import v6
from trap import data
from test_trap import need_cache, side, _cut, _dev_end

LO, HI, X = 100.0, 110.0, 10.0                       # zone cao 10 điểm; ra xa = đóng trên 120 hoặc dưới 90
F = lambda x: np.array(x, float)
I = lambda x: np.array(x, np.int64)


# ================================================================ công cụ
def chay(sd, bars, seg=None, lo=LO, hi=HI, x=X):
    """bars = [(high, low, close)] viết cho giá tới từ TRÊN; sd = −1 lật gương (zone và nến đổi dấu) rồi đổi dấu den trở lại, nên kết quả mong đợi
    không phụ thuộc sd. -> den, act, rt."""
    h, l, c = F(bars).T
    seg = np.zeros(len(c), np.int64) if seg is None else I(seg)
    if sd > 0:
        d, a, r = bc7.ghe(h, l, c, seg, 0, len(c) - 1, lo, hi, x)
    else:
        d, a, r = bc7.ghe(-l, -h, -c, seg, 0, len(c) - 1, -hi, -lo, x)
        d = -d
    return d.tolist(), a.tolist(), r.tolist()


def ref_ghe(h, l, c, seg, lo, hi, x):
    """Viết lại theo lời ở đầu bc7.py, không nhìn cách làm của bản numba: với mỗi nến j dò ngược tìm nến ra xa gần nhất."""
    n = len(c)
    ra = lambda i: 1 if c[i] > hi + x else -1 if c[i] < lo - x else 0
    cham = lambda i: h[i] >= lo and l[i] <= hi
    den, act, rt = [], [], []
    for j in range(n):
        a = j
        while a > 0 and seg[a - 1] == seg[j]:
            a -= 1                                    # đầu đoạn dữ liệu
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
        # lần ghé liền trước: đi ngược các nến ra xa cho tới khi gặp một lần ghé (có nến chạm giữa hai nến ra xa) hoặc gặp phía khác
        truoc = 0
        for q in range(len(far) - 1, 0, -1):
            p, e2 = far[q - 1], far[q]
            if ra(p) != ra(e2) or any(cham(i) for i in range(p + 1, e2)):
                truoc = ra(p)
                break
        rt.append(truoc == -d)
    return den, act, rt


def rnd(seed, n=800):
    """Giá dao động quanh 105 (tự kéo về), đủ rộng để ra xa hai phía của zone 100 – 110 nhiều lần; đoạn dữ liệu đổi vài lần."""
    r = np.random.default_rng(seed)
    x, c = 0.0, np.empty(n)
    for i, e in enumerate(r.integers(-28, 29, n) / 4):
        x = 0.97 * x + e
        c[i] = 105 + np.round(x * 4) / 4
    h, l = c + r.integers(0, 12, n) / 4, c - r.integers(0, 12, n) / 4
    return h, l, c, np.cumsum(r.random(n) < 0.004), r


# ================================================================ ghe: từng nhánh
@side
def test_chua_biet_phia_gia_toi(sd):
    """Chưa có nến ra xa: dù chạm zone vẫn chưa ghé (den = 0)."""
    d, a, r = chay(sd, [(112, 104, 108), (118, 106, 115), (109, 101, 103)])
    assert d == [0, 0, 0] and a == [False] * 3 and r == [False] * 3


@side
def test_ghe_tu_tren_roi_ra_xa(sd):
    """Ra xa phía trên → chưa chạm → chạm (bắt đầu ghé, không phải retest vì chưa có lần ghé trước) → đóng lệch dưới zone 5 điểm vẫn đang ghé
    → đóng dưới zone hơn một lần chiều cao = ra xa phía dưới, hết ghé."""
    d, a, r = chay(sd, [(126, 121, 125), (124, 112, 113), (114, 108, 109), (108, 94, 95), (96, 88, 89.75), (93, 88, 92)])
    assert d == [1, 1, 1, 1, -1, -1]
    assert a == [False, False, True, True, False, False] and r == [False] * 6


@side
def test_ra_xa_dung_bang_bien_thi_chua(sd):
    """Đóng ĐÚNG hi + X chưa là ra xa; hơn một tick mới là."""
    assert chay(sd, [(121, 119, 120)])[0] == [0] and chay(sd, [(121, 119, 120.25)])[0] == [1]
    assert chay(sd, [(91, 89, 90)])[0] == [0] and chay(sd, [(91, 89, 89.75)])[0] == [-1]


@side
def test_pha_roi_retest(sd):
    """Tới từ trên, ghé, xuyên xuống ra xa (zone bị phá), quay lên chạm lại: lần ghé này là retest. Ra xa xuống lại rồi quay lên lần nữa: hết là
    retest (lần ghé liền trước cũng từ dưới)."""
    bars = [(126, 121, 125), (112, 104, 106), (92, 84, 85),          # từ trên · ghé · ra xa phía dưới
            (99, 90, 97), (101, 96, 100),                           # chưa chạm · chạm (high = mép dưới) → retest
            (96, 83, 84), (102, 95, 99),                            # ra xa xuống lại · chạm: cùng phía như lần trước → không phải retest
            (130, 120, 126), (111, 105, 107)]                       # vọt lên ra xa phía trên (qua cả zone) · quay xuống chạm → retest
    d, a, r = chay(sd, bars)
    assert d == [1, 1, -1, -1, -1, -1, -1, 1, 1]
    assert a == [False, True, False, False, True, False, True, False, True]
    assert r == [False, False, False, False, True, False, False, False, True]


@side
def test_nhay_qua_zone_khong_cham(sd):
    """Giá ở trên, nhảy thẳng xuống dưới zone không nến nào chạm, rồi quay lên chạm: vẫn là quay lại sau khi zone bị phá."""
    d, a, r = chay(sd, [(126, 121, 125), (88, 80, 85), (100, 92, 98)])
    assert (d, a, r) == ([1, -1, -1], [False, False, True], [False, False, True])


@side
def test_nen_ra_xa_khong_tinh_la_cham(sd):
    """Nến đóng ra xa mà râu còn chạm zone: nến đó KHÔNG mở lần ghé mới; nến sau chạm mới mở."""
    d, a, r = chay(sd, [(126, 121, 125), (112, 104, 106), (125, 109, 124), (119, 110, 118)])
    assert d == [1] * 4 and a == [False, True, False, True] and r == [False] * 4


@side
def test_ra_xa_cung_phia_khong_co_lan_ghe_giua(sd):
    """Hai nến ra xa cùng phía liền nhau, giữa chúng không ghé: lần ghé liền trước vẫn là lần từ phía bên kia → vẫn là retest."""
    d, a, r = chay(sd, [(88, 80, 85), (104, 96, 99), (130, 121, 126), (135, 124, 130), (112, 108, 109)])
    assert d == [-1, -1, 1, 1, 1] and a == [False, True, False, False, True] and r == [False, False, False, False, True]


@side
def test_doi_doan_du_lieu_thi_ve_khong(sd):
    d, a, r = chay(sd, [(126, 121, 125), (112, 104, 106), (111, 103, 105), (126, 121, 125)], seg=[0, 0, 1, 1])
    assert d == [1, 1, 0, 1] and a == [False, True, False, False]


def test_chay_tu_giua_mang():
    """a > 0: trạng thái bắt đầu từ 0 tại nến a, không nhìn nến trước a."""
    h, l, c = F([(126, 121, 125), (112, 104, 106), (111, 103, 105)]).T
    d, a, r = bc7.ghe(h, l, c, np.zeros(3, np.int64), 1, 2, LO, HI, X)
    assert d.tolist() == [0, 0] and not a.any() and len(r) == 2


# ================================================================ ghe: đối chiếu, lật gương, cắt cụt
@pytest.mark.parametrize('seed', range(8))
@pytest.mark.parametrize('zone', [(100, 110, 10), (104, 106, 2), (95, 112, 8.5), (90, 130, 0)], ids=str)
def test_ghe_doi_chieu(seed, zone):
    h, l, c, seg, _ = rnd(seed)
    lo, hi, x = zone
    d, a, r = bc7.ghe(h, l, c, seg, 0, len(c) - 1, lo, hi, x)
    assert (d.tolist(), a.tolist(), r.tolist()) == ref_ghe(h, l, c, seg, lo, hi, x)


@pytest.mark.parametrize('zone', [(100, 110, 10), (104, 106, 2), (95, 112, 8.5), (90, 130, 0)], ids=str)
def test_ghe_doi_chieu_co_du_nhanh(zone):
    """Bộ số ngẫu nhiên ở trên đi qua đủ mọi nhánh của luật: tới từ hai phía, đang ghé, phá rồi retest, và đổi đoạn dữ liệu."""
    lo, hi, x = zone
    tong = np.zeros(5, np.int64)
    for seed in range(8):
        h, l, c, seg, _ = rnd(seed)
        d, a, r = bc7.ghe(h, l, c, seg, 0, len(c) - 1, lo, hi, x)
        tong += [(d > 0).sum(), (d < 0).sum(), a.sum(), r.sum(), seg[-1]]
    assert (tong[:3] > 300).all() and tong[3] > 30 and tong[4] > 8


@pytest.mark.parametrize('seed', range(4))
def test_ghe_lat_guong(seed):
    h, l, c, seg, _ = rnd(seed)
    d, a, r = bc7.ghe(h, l, c, seg, 0, len(c) - 1, 100., 110., 10.)
    d2, a2, r2 = bc7.ghe(-l, -h, -c, seg, 0, len(c) - 1, -110., -100., 10.)
    assert (d == -d2).all() and (a == a2).all() and (r == r2).all() and r.any()


@pytest.mark.parametrize('seed', range(4))
def test_ghe_cat_cut(seed):
    """Trạng thái tại nến j chỉ dùng nến ≤ j: chạy trên đoạn đầu ra đúng đoạn đầu của kết quả đầy đủ."""
    h, l, c, seg, r = rnd(seed)
    full = bc7.ghe(h, l, c, seg, 0, len(c) - 1, 100., 110., 10.)
    for k in r.integers(5, len(c), 6):
        cut = bc7.ghe(h[:k], l[:k], c[:k], seg[:k], 0, k - 1, 100., 110., 10.)
        assert all((x[:k] == y).all() for x, y in zip(full, cut))


# ================================================================ zone7: chọn zone và vị trí
def zone_tab(rows):
    """rows = [(lo, hi, i_known, i_exp)]."""
    Z = pd.DataFrame(rows, columns=['lo', 'hi', 'i_known', 'i_exp']).astype(dict(lo=float, hi=float, i_known=np.int64, i_exp=np.int64))
    Z['label'], Z['kind'] = [f'zone {i}' for i in range(len(Z))], 'hl'
    return Z


def z7(sd, bars, sig, zones=((LO, HI, 0, 99),), kx=1.0):
    """bars = [(high, low, close)] viết cho giá tới từ TRÊN (lệnh đảo chiều là buy); sig = [(phía viết theo buy, i_k0, i_sig)]. sd = −1 lật gương."""
    h, l, c = F(bars).T
    Z = zone_tab(zones)
    if sd < 0:
        h, l, c = -l, -h, -c
        Z['lo'], Z['hi'] = -Z.hi.values, -Z.lo.values
    S = pd.DataFrame([(sd * s, a, b) for s, a, b in sig], columns=['side', 'i_k0', 'i_sig'])
    V = bc7.zone7(Z, dict(h=h, l=l, c=c), S, np.zeros(len(c), np.int64), kx, lb=50)
    V['zv_den'] *= sd
    return V


TU_TREN = [(126, 121, 125), (124, 113, 114)]         # ra xa phía trên rồi đi xuống, chưa chạm zone


@side
def test_vi_tri_va_huong(sd):
    """Giá tới từ trên. Trong zone / đã xuyên qua zone / còn ở phía giá tới; buy = đảo chiều, sell = đi tiếp."""
    bars = TU_TREN + [(112, 104, 106), (107, 96, 97), (99, 94, 98), (113, 97, 112)]
    V = z7(sd, bars, [(1, 2, 2), (-1, 2, 2), (1, 3, 3), (-1, 3, 3), (1, 4, 4), (1, 5, 5), (-1, 5, 5)])
    assert V.zv_id.tolist() == [0] * 7 and V.zv_den.tolist() == [1] * 7
    assert V.zv_vt.tolist() == ['trong', 'trong', 'qua', 'qua', 'qua', 'truoc', 'truoc']
    assert V.zv_dc.tolist() == [True, False, True, False, True, True, False]
    assert V.zv_dist.tolist() == [0, 0, 3, 3, 2, 2, 2] and V.zv_cham.tolist() == [True, True, True, True, False, True, True]
    assert not V.zv_rt.any()


@side
def test_khong_tai_zone(sd):
    """Chưa chạm; cụm nến không chạm và còn ở phía giá tới; zone chưa được biết; zone hết hạn; giá đã ra xa."""
    bars = TU_TREN + [(112, 104, 106), (118, 111, 117), (107, 96, 97), (92, 84, 85), (95, 86, 94)]
    V = z7(sd, bars, [(1, 1, 1), (1, 3, 3), (1, 5, 5), (1, 6, 6)])
    assert V.zv_id.tolist() == [-1, -1, -1, -1] and not V.zv_dc.any() and V.zv_vt.tolist() == [''] * 4 and V.zv_label.tolist() == [''] * 4
    assert z7(sd, bars, [(1, 2, 2)], zones=((LO, HI, 3, 99),)).zv_id.tolist() == [-1]          # nến 2 trước lúc zone được biết
    assert z7(sd, bars, [(1, 2, 2)], zones=((LO, HI, 0, 1),)).zv_id.tolist() == [-1]           # zone đã hết hạn
    assert z7(sd, bars, [(1, 2, 2)], zones=((LO, HI, 2, 2),)).zv_id.tolist() == [0]            # biết từ trước lúc đó nhờ chạy lùi LB nến


@side
def test_cum_nen_keo_dai_toi_cho_cham(sd):
    """Nến xác nhận đã rời zone nhưng cụm i_k0 .. i_sig còn chạm zone → vẫn tại zone, vị trí 'truoc'."""
    bars = TU_TREN + [(112, 104, 106), (118, 111, 117)]
    assert z7(sd, bars, [(1, 2, 3)]).iloc[0][['zv_id', 'zv_vt', 'zv_dist', 'zv_cham']].tolist() == [0, 'truoc', 7.0, True]
    assert z7(sd, bars, [(1, 3, 3)]).zv_id.tolist() == [-1]


@side
def test_retest_la_dao_chieu_ve_phia_pha(sd):
    """Zone bị phá LÊN (tới từ dưới, ghé, ra xa phía trên) rồi giá quay xuống test: lệnh đảo chiều so với hướng giá tới = buy = thuận hướng phá."""
    bars = [(88, 80, 85), (104, 96, 103), (126, 104, 125), (124, 113, 114), (112, 108, 111)]
    V = z7(sd, bars, [(1, 4, 4), (-1, 4, 4), (-1, 1, 1)])
    assert V.zv_rt.tolist() == [True, True, False] and V.zv_dc.tolist() == [True, False, True] and V.zv_den.tolist() == [1, 1, -1]
    assert V.zv_vt.tolist() == ['truoc', 'truoc', 'trong']


@side
def test_nhieu_zone_chon_zone_gan_gia_dong(sd):
    """Nhiều zone cùng đạt: gần giá đóng nhất; hoà thì mép gần hơn; hoà nữa thì zone hẹp hơn; hoà hết thì zone đứng trước trong bảng."""
    bars = [(165, 155, 160), (124, 113, 114), (112, 104, 106)]                                  # ra xa phía trên của mọi zone dưới đây rồi đi xuống
    zs = ((100, 110, 0, 99), (60, 105, 0, 99), (104, 108, 0, 99))                               # giá đóng 106: trong zone 0 và zone 2; zone 1 cách 1 điểm
    V = z7(sd, bars, [(1, 2, 2)], zs)
    assert V.zv_id.tolist() == [2] and sorted(V[['zv_lo', 'zv_hi']].abs().values[0].tolist()) == [104, 108]      # cùng trong zone: mép gần hơn (2 so với 4)
    assert z7(sd, bars, [(1, 2, 2)], zs[:2]).zv_id.tolist() == [0]                              # trong zone thắng cách zone 1 điểm
    assert z7(sd, bars, [(1, 2, 2)], ((100, 110, 0, 99), (102, 112, 0, 99))).zv_id.tolist() == [0]      # mép gần nhất cùng cách 4 điểm, cùng cao → zone đứng trước
    assert z7(sd, bars, [(1, 2, 2)], ((100, 112, 0, 99), (102, 110, 0, 99))).zv_id.tolist() == [1]      # mép gần nhất cùng cách 4 điểm → zone hẹp hơn


def test_tin_hieu_hong():
    P = dict(h=F([1, 2]), l=F([0, 1]), c=F([.5, 1.5]))
    for S in (dict(side=[0], i_k0=[0], i_sig=[1]), dict(side=[1], i_k0=[1], i_sig=[0]), dict(side=[1], i_k0=[0], i_sig=[2]), dict(side=[1], i_k0=[-1], i_sig=[1])):
        with pytest.raises(ValueError):
            bc7.zone7(zone_tab([(0, 1, 0, 9)]), P, pd.DataFrame(S), np.zeros(2, np.int64))
    V = bc7.zone7(zone_tab([(0, 1, 0, 9)]), P, pd.DataFrame(dict(side=I([]), i_k0=I([]), i_sig=I([]))), np.zeros(2, np.int64))
    assert len(V) == 0 and 'zv_dc' in V


# ================================================================ context7: thứ tự của cột nhom
def test_thu_tu_nhom(monkeypatch):
    """zone → zone_tiep → range → pha_range → thuan_ct → khac; 'truoc' mà zone xa hơn stop-loss thì không tính zone (nhưng lệnh đi tiếp vẫn bị chặn)."""
    bars = TU_TREN + [(112, 104, 106), (118, 111, 117)]
    h, l, c = F(bars).T
    cot = ['in_rg', 'brk_rt_sau', 'pb', 'no_pb']
    S = pd.DataFrame(dict(side=[1, 1, 1, 1, -1, 1, 1, 1], i_k0=[2, 2, 2, 2, 2, 1, 1, 1], i_sig=[2, 2, 3, 3, 2, 1, 1, 1], s0=[5., 5., 7., 6.75, 5., 5., 5., 5.]))
    B = pd.DataFrame([[1, 1, 1, 0], [0, 0, 0, 0], [0, 0, 1, 0], [0, 0, 1, 0], [1, 1, 1, 1], [1, 1, 1, 0], [0, 1, 0, 1], [0, 0, 0, 0]], columns=cot).astype(bool)
    B['nhom'], B['nhom_ten'] = 'cu', 'Cũ'
    monkeypatch.setattr(bc7.bc, 'context', lambda D, P, S, N=None, **kw: B.copy())
    N = types.SimpleNamespace(Z=zone_tab([(LO, HI, 0, 99)]))
    X = bc7.context7(types.SimpleNamespace(seg=np.zeros(4, np.int64)), dict(h=h, l=l, c=c), S, N=N, lb=50)
    assert X.nhom.tolist() == ['zone', 'zone', 'zone', 'thuan_ct', 'zone_tiep', 'range', 'pha_range', 'khac']
    assert X.nhom_ten.tolist() == [bc7.TEN7[k] for k in X.nhom] and (X.nhom6 == 'cu').all() and (X.nhom6_ten == 'Cũ').all()
    assert X.tai_zone.tolist() == [True] * 5 + [False] * 3 and X.zv_ok.tolist() == [True, True, True, False, False, False, False, False]
    assert X.hop7.tolist() == [3, 1, 2, 1, 2, 2, 2, 0]
    assert set(bc7.VAO7) < set(bc7.NHOM7) == set(bc7.TEN7) and 'zone_tiep' not in bc7.VAO7 and X.index.equals(S.index)
    X2 = bc7.context7(types.SimpleNamespace(seg=np.zeros(4, np.int64)), dict(h=h, l=l, c=c), S.drop(columns='s0').assign(sl=c[S.i_sig.values] - S.side.values * S.s0.values), N=N, lb=50)
    assert X2.nhom.tolist() == X.nhom.tolist()                                                   # không có s0 thì tính từ sl
    with pytest.raises(ValueError):
        bc7.context7(types.SimpleNamespace(seg=np.zeros(4, np.int64)), dict(h=h, l=l, c=c), S.drop(columns='s0'), N=N)


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v6.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S, T = v6.bang_review(D, P, m, N)
    return types.SimpleNamespace(D=D, P=P, m=m, N=N, S=S, T=T.reset_index(drop=True))


@need_cache
def test_that_22_lenh_da_cham_huong(real):
    """Bối cảnh bản 7 của 21 lệnh bản 6 người học đã chấm hướng đúng như phán đoán; lệnh 561 là ngoại lệ đã ghi nhận."""
    q = [n - 1 for n, _ in r27.HUONG + r27.NGOAI_LE]
    X = bc7.context7(real.D, real.P, real.T.iloc[q][['side', 'i_k0', 'i_sig', 's0']].reset_index(drop=True), N=real.N)
    got = dict(zip([n for n, _ in r27.HUONG + r27.NGOAI_LE], X.nhom))
    assert got == dict(r27.HUONG) | {561: 'zone_tiep'} and len(r27.HUONG) == 21
    assert (X.nhom6.values == real.T.nhom.values[q]).all()                                     # cột bối cảnh bản 6 giữ nguyên
    # ba lệnh trước đây bị xếp vào mục khác (range, thuận cấu trúc) nay đứng ở zone, đúng nhận xét "lệnh này là của zone"
    assert [real.T.nhom[n - 1] for n in (497, 556, 557)] == ['range', 'thuan_ct', 'thuan_ct'] and [got[n] for n in (497, 556, 557)] == ['zone', 'zone', 'zone_tiep']


@need_cache
@pytest.mark.parametrize('kx, sai', [(0.5, {574, 576, 588}), (0.75, {574, 576}), (0.9, set()), (1.0, set()), (1.5, set()), (2.0, set())], ids=str)
def test_that_kx(real, kx, sai):
    """KX từ 0,9 trở lên tái hiện cả 21 phán đoán trên lệnh bản 6; 0,75 sai 2 (lệnh 574, 576: đợt giá xuống dưới zone 11:33 – 12:00 ngày 02/07 bị
    coi là đã rời zone), 0,5 sai thêm lệnh 588. Tính cả 7 lệnh bỏ lỡ tại zone thì 0,75 sai 4 và 2,0 sai 1 — r27_ban7.py mục 6a."""
    q = [n - 1 for n, _ in r27.HUONG]
    X = bc7.context7(real.D, real.P, real.T.iloc[q][['side', 'i_k0', 'i_sig', 's0']].reset_index(drop=True), N=real.N, kx=kx)
    assert {n for g, (n, w) in zip(X.nhom, r27.HUONG) if g != w} == sai


@need_cache
def test_that_bat_bien(real):
    T = real.T
    X = bc7.context7(real.D, real.P, T[['side', 'i_k0', 'i_sig', 's0']], N=real.N)
    assert X.index.equals(T.index) and set(X.nhom) == set(bc7.NHOM7)
    tai, dc = X.tai_zone.values, X.zv_dc.values
    assert (tai == (X.zv_id.values >= 0)).all() and not (dc & ~tai).any() and (X.zv_den.values[tai] != 0).all()
    assert ((X.nhom == 'zone').values == X.zv_ok.values).all() and (X.zv_ok.values <= (tai & dc)).all()
    assert ((X.nhom == 'zone_tiep').values == (tai & ~dc)).all()
    assert (X.zv_vt.values[tai] != '').all() and (X.zv_vt.values[~tai] == '').all()
    c, j = real.P['c'][T.i_sig.values], np.arange(len(T))
    with np.errstate(invalid='ignore'):
        tr, qua, tru = (X.zv_vt.values == k for k in ('trong', 'qua', 'truoc'))
        assert ((c >= X.zv_lo.values) & (c <= X.zv_hi.values))[tr].all() and (X.zv_dist.values[tr] == 0).all() and (X.zv_dist.values[qua | tru] > 0).all()
        assert np.where(X.zv_den.values > 0, c < X.zv_lo.values, c > X.zv_hi.values)[qua].all()
        assert np.where(X.zv_den.values > 0, c > X.zv_hi.values, c < X.zv_lo.values)[tru].all()
        ok = tai & dc & (~tru | (X.zv_dist.values <= T.s0.values))
    assert (ok == X.zv_ok.values).all() and (tai & dc & ~ok).any()
    assert X.zv_cham.values[tru].all() and not X.zv_cham.values[~tai].any()                     # còn ở phía giá tới thì cụm phải chạm zone
    Z = real.N.Z.loc[X.zv_id.values[tai]]
    assert (Z.i_known.values <= T.i_sig.values[tai]).all() and (Z.i_exp.values >= T.i_sig.values[tai]).all()
    assert (Z.lo.values == X.zv_lo.values[tai]).all() and (Z.label.values == X.zv_label.values[tai]).all()
    assert 200 < (X.nhom == 'zone').sum() < 600 and 150 < (X.nhom == 'zone_tiep').sum() < 500 and X.zv_rt.values[tai].mean() > .2


@need_cache
def test_that_cat_cut(real):
    """Cắt dữ liệu ngay sau một nến xác nhận: bối cảnh bản 7 của mọi lệnh trước đó y hệt (zone chỉ lấy zone đã biết, hạn cắt ở nến cuối)."""
    T = real.T
    full = bc7.context7(real.D, real.P, T[['side', 'i_k0', 'i_sig', 's0']], N=real.N)
    r = np.random.default_rng(3)
    for k in (int(r.choice(T.i_sig.values[T.i_sig.values > 30000])) + 1, int(T.i_sig.values[full.zv_rt.values & full.zv_ok.values][40]) + 1):
        d = _cut(real.D, k); d.tpp = real.D.tpp
        P = {q: (v[:k] if isinstance(v, np.ndarray) and len(v) == real.D.n else v) for q, v in real.P.items()}
        Z = real.N.Z[real.N.Z.i_known < k]
        M = bc.Nguon(d, Z=Z.assign(i_exp=Z.i_exp.clip(upper=k - 1)), cache=False)
        s = T[T.i_sig < k][['side', 'i_k0', 'i_sig', 's0']]
        cut = bc7.context7(d, P, s, N=M)
        assert len(s) > 300
        pd.testing.assert_frame_equal(cut, full.loc[s.index], check_dtype=False)
