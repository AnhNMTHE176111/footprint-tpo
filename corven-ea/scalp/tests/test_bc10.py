# -*- coding: utf-8 -*-
"""Test bc10.py (bối cảnh bản 10): đếm nến giá ở zone, đo momentum đi tới zone (ca dựng tay, lật gương, đối chiếu bản Python thuần viết theo lời đặc
tả), thứ tự các nhóm, tắt hai cửa thì ra đúng bc9, và các lệnh người học đã chấm trên trang bản 9. Dữ liệu thật chỉ xét giai đoạn học."""
import os
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc9
import bc10
import r27_ban7 as r27
import v10
import vung
from trap import data
from test_trap import need_cache as _nc, SEEDS
from test_v5 import rnd, I, F

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace


# ================================================================ số nến giá đã ở zone
def test_o_lau():
    """Zone 100 – 110. Chạm = high ≥ 100 và low ≤ 110, tính cả dấu bằng; cộng dồn qua mọi lần ghé; nến VƯỢT mốc mới là nến hết hiệu lực."""
    hl = [(99.75, 95), (100, 95), (120, 90), (115, 110), (115, 110.25), (105, 104), (99, 98), (111, 109)]      # chạm: 1, 2, 3, 5, 7
    h, l = F(hl).T
    f = lambda a, b, n: tuple(int(x) for x in bc10._o_lau(h, l, a, b, 100.0, 110.0, n))
    assert f(0, 7, 99) == (5, -1) and f(0, 7, 5) == (5, -1) and f(0, 7, 4) == (5, 7) and f(0, 7, 3) == (5, 5) and f(0, 7, 1) == (5, 2)
    assert f(2, 7, 99) == (4, -1) and f(2, 7, 3) == (4, 7) and f(0, 4, 2) == (3, 3) and f(4, 4, 0) == (0, -1) and f(3, 2, 0) == (0, -1)


# ================================================================ momentum đi tới zone
def mo(rows, side=-1, k0=None, sig=None, ar=2.0, w=3, leg=3.0, lb=100, seg=None):
    """rows = [(high, low, close)], viết cho lệnh sell; side = +1 thì lật gương. -> (nến cực trị, số nến đi tới, số nến đi ngược trước đó, đi ròng)"""
    h, l, c = F(rows).T
    if side > 0:
        h, l, c = -l, -h, -c
    n = len(c); sig = n - 1 if sig is None else sig
    R = bc10._mo(h, l, c, np.full(n, float(ar)), np.zeros(n, np.int64) if seg is None else I(seg), I([side]), I([sig if k0 is None else k0]), I([sig]), w, float(leg), lb)
    return tuple(int(x[0]) for x in R[:3]) + (float(R[3][0]),)


#         đỉnh cũ 120 ở nến 1 → đáy 100 ở nến 5 (4 nến) → đỉnh 120 ở nến 8 (3 nến)
NHIP = [(110, 108, 109), (120, 112, 113), (114, 110, 111), (112, 106, 107), (108, 103, 104), (105, 100, 101), (108, 101, 107), (115, 106, 114), (120, 113, 118)]


@pytest.mark.parametrize('side', [-1, 1])
def test_mo_nhip_di_toi_va_nhip_nguoc(side):
    assert mo(NHIP, side) == (8, 3, 4, (118 - 101) / 2)                       # 3 nến trước cực trị = nến 5, đóng 101
    assert mo(NHIP, side, w=2) == (8, 3, 4, (118 - 107) / 2)
    assert mo(NHIP[:8] + [(120.25, 113, 118)], side)[:3] == (8, 3, -1)        # không còn đỉnh cũ cùng mức
    assert mo(NHIP, side, leg=10)[:3] == (8, 3, 4) and mo(NHIP, side, leg=10.5)[:3] == (8, 3, -1)      # nhịp ngược dài đúng 20 điểm = 10 lần biên độ 2
    assert mo(NHIP, side, lb=7)[:3] == (8, 3, 4) and mo(NHIP, side, lb=6)[2] == -1      # cửa sổ tìm đỉnh cũ
    x = NHIP + [(119, 110, 111)]                                             # nến xác nhận đứng sau đỉnh: cực trị lấy trong cụm k0 .. nến xác nhận
    assert mo(x, side, k0=7) == (8, 3, 4, (118 - 101) / 2) and mo(x, side, k0=9)[0] == 9
    assert mo(NHIP, side, seg=[0] * 3 + [1] * 6)[:3] == (8, 3, -1)            # không nhìn qua chỗ đứt dữ liệu
    assert mo(NHIP, side, w=8, seg=[0] * 3 + [1] * 6)[3] == (118 - 107) / 2   # khoảng đo đi ròng dừng ở nến đầu đoạn


def ref_mo(h, l, c, ar, side, k0, j, w, leg, lb):
    s = -side
    H, L, C = (h, l, c) if s > 0 else (-l, -h, -c)
    e = k0 + int(np.argmax(H[k0:j + 1]))
    for i in range(e - 1, max(j - lb, 0) - 1, -1):
        giua = L[i:e + 1]
        if H[i] >= H[e] and H[e] - giua.min() >= leg * ar[j]:
            d = i + len(giua) - 1 - int(np.argmin(giua[::-1]))
            return e, e - d, d - i, (C[e] - C[max(e - w, 0)]) / ar[j]
    a = L[max(j - lb, 0):e + 1]
    return e, int(np.argmin(a[::-1])), -1, (C[e] - C[max(e - w, 0)]) / ar[j]


@pytest.mark.parametrize('seed', SEEDS)
def test_mo_doi_chieu(seed):
    """Viết lại theo lời đặc tả trên nến ngẫu nhiên, hai phía. Đáy bằng nhau: lấy đáy gần cực trị nhất."""
    b, _, _, r = rnd(seed)
    n = b.n; ar = r.integers(4, 30, n) / 4
    j = np.sort(r.integers(5, n, 60)); k0 = np.maximum(j - r.integers(0, 6, 60), 0); sd = r.choice([-1, 1], 60)
    R = bc10._mo(b.h, b.l, b.c, ar, np.zeros(n, np.int64), sd.astype(np.int64), k0.astype(np.int64), j.astype(np.int64), 10, 3.0, 120)
    co = 0
    for x in range(60):
        want = ref_mo(b.h, b.l, b.c, ar, sd[x], k0[x], j[x], 10, 3.0, 120)
        assert tuple(float(a[x]) for a in R) == pytest.approx(tuple(map(float, want)))
        co += want[2] > 0
    assert co > 5


# ================================================================ nhóm
def test_mac_dinh():
    assert (bc10.N_O, bc10.N10, bc10.W_MO, bc10.L_MO, bc10.LB_MO) == (120, 5.0, 10, 3.0, 1440)
    assert bc10.VAO10 == ('zone',) and set(bc10.TEN10) == set(bc10.NHOM10) and set(bc9.TEN9) < set(bc10.TEN10)


@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v10.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S = v10.signals10(D, P, m, Z=N.Z)
    return NS(D=D, P=P, N=N, S=S, V=bc10.nhom10(D, P, S, N), V9=bc9.nhom9(D, P, S, N))


@need_cache
def test_that_tat_hai_cua_ra_dung_ban_9(real):
    """n_o = 0, n10 = 0 → nhóm đúng bc9; bật lên chỉ rút bớt từ nhóm được vào, không đụng các nhóm khác."""
    R = real
    X = bc10.nhom10(R.D, R.P, R.S, R.N, 0, 0)
    pd.testing.assert_frame_equal(X[R.V9.columns], R.V9)
    assert (X.zv_o_tu == -1).all() and not X.mo.any()
    a, b = R.V9.nhom.values, R.V.nhom.values
    assert (b[a != 'zone'] == a[a != 'zone']).all() and set(b[a == 'zone']) == {'zone', 'zone_cu', 'momen'}
    lau, mo_ = R.V.zv_o_tu.values >= 0, R.V.mo.values
    z = a == 'zone'
    assert (b[z & lau] == 'zone_cu').all() and (b[z & ~lau & mo_] == 'momen').all() and (b[z & ~lau & ~mo_] == 'zone').all() and (z & lau & mo_).sum() >= 0
    assert R.V.nhom_ten.tolist() == [bc10.TEN10[k] for k in b] and R.V.index.equals(R.S.index)


@need_cache
def test_that_dem_lai_bang_python(real):
    """Số nến đã chạm zone và mốc hết hiệu lực tính lại từ bảng zone; momentum khớp hai điều kiện ghi ở đặc tả."""
    R = real; V = R.V; h, l = R.P['h'], R.P['l']
    co = np.flatnonzero(V.zv_id.values >= 0)
    assert len(co) > 800 and (V.zv_o.values[V.zv_id.values < 0] == 0).all()
    for x in np.r_[np.random.default_rng(10).choice(co, 200, replace=False), np.flatnonzero(V.nhom.values == 'zone_cu')[:40]]:
        z = R.N.Z.loc[V.zv_id.values[x]]; j = R.S.i_sig.values[x]; k = np.arange(z.i_known, j + 1)
        cham = k[(h[k] >= z.lo) & (l[k] <= z.hi)]
        assert V.zv_o.values[x] == len(cham) and V.zv_o_tu.values[x] == (cham[120] if len(cham) > 120 else -1)
    assert (V.mo.values == ((V.mo_xuong.values > V.mo_len.values) & (V.mo_10.values >= 5.0))).all()
    assert (V.mo_e.values <= R.S.i_sig.values).all() and (V.mo_len.values >= 0).all() and V.mo.sum() > 5


@need_cache
def test_that_cac_lenh_nguoi_hoc_da_cham(real):
    """Lệnh 46 – 52 trang bản 9: zone giá đã ở quá lâu; 28, 29, 45 (chấm đúng hoặc không chê) còn hiệu lực, sát mốc nhất. Lệnh 12: momentum mạnh."""
    R = real
    k = {(a, b): x for x, (a, b) in enumerate(zip(R.S.i_sig.values.tolist(), R.S.side.values.tolist()))}
    w = lambda s, sd: R.V.iloc[k[(r27.nen(R.D, '2026-' + s), sd)]]
    for s in ('08-17 09:19', '08-17 09:53', '08-17 10:11', '08-17 10:44', '08-17 11:01', '08-17 11:06'):
        assert w(s, -1).nhom == 'zone_cu' and w(s, -1).zv_o >= 134
    assert w('08-17 09:19', -1).zv_o == 134
    assert [(w(s, sd).nhom, int(w(s, sd).zv_o)) for s, sd in (('07-02 19:02', 1), ('07-02 18:34', -1), ('08-17 08:24', -1))] == [('zone', 120), ('zone', 111), ('zone', 108)]
    a = w('07-02 07:58', -1)
    assert a.nhom == 'momen' and (a.mo_xuong, a.mo_len) == (66, 53) and 5.5 < a.mo_10 < 5.6
    assert w('08-17 05:55', -1).nhom == 'zone' and 4.4 < w('08-17 05:55', -1).mo_10 < 4.5 and 4.2 < w('07-02 18:03', -1).mo_10 < 4.25      # mạnh nhất trong các lệnh chấm đúng


@need_cache
def test_that_khong_nhin_tuong_lai(real):
    """Làm hỏng mọi nến SAU nến xác nhận của một tín hiệu: các cột mới của tín hiệu đó không đổi."""
    R = real; V = R.V
    r = np.random.default_rng(3)
    for g in ('zone_cu', 'momen', 'zone', 'zone'):
        x = int(r.choice(np.flatnonzero(V.nhom.values == g))); j = int(R.S.i_sig.values[x])
        P = {k: (v.copy() if k in ('h', 'l', 'c', 'ar20') else v) for k, v in R.P.items()}
        P['h'][j + 1:], P['l'][j + 1:], P['c'][j + 1:], P['ar20'][j + 1:] = 1e6, 1.0, 5.0, 77.0
        W = bc10.nhom10(R.D, P, R.S.iloc[[x]], R.N)
        pd.testing.assert_frame_equal(W[[k for k in V.columns if k not in ('zv_gt_tu',)]], V.iloc[[x]][[k for k in V.columns if k not in ('zv_gt_tu',)]])


def test_context10_ghep_cot(monkeypatch):
    """context10 = cột của bc.context (nhom → nhom6) + đúng các cột của nhom10 (nhận n_o, n10, kw9), giữ index."""
    S = pd.DataFrame(dict(side=[1, -1]), index=[4, 7])
    goi = []
    monkeypatch.setattr(bc10.bc, 'context', lambda D, P, S, N=None, **kw: (goi.append(kw), pd.DataFrame(dict(nhom='cu', nhom_ten='Cũ', big=1), index=S.index))[1])
    monkeypatch.setattr(bc10, 'nhom10', lambda D, P, S, N, n_o, n10, **kw: (goi.append((n_o, n10, kw)), pd.DataFrame(dict(nhom=['zone', 'momen'], zv_o=[3, 4]), index=S.index))[1])
    X = bc10.context10('D', 'P', S, 'N', n_o=7, n10=2.5, kw9=dict(nlt=5), mot=1)
    assert goi == [dict(mot=1), (7, 2.5, dict(nlt=5))] and X.columns.tolist() == ['nhom6', 'nhom6_ten', 'big', 'nhom', 'zv_o'] and X.index.tolist() == [4, 7]
    assert X.nhom.tolist() == ['zone', 'momen'] and X.nhom6.tolist() == ['cu', 'cu']
