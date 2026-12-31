# -*- coding: utf-8 -*-
"""Test bc8.py (bối cảnh bản 8, SPEC-BAN8.md mục 2): đếm số lần giá đóng cửa xuyên qua zone, mốc zone thành vùng giá trị, thứ tự của cột nhom (một
mục Tại zone, không tách hướng), không nhìn tương lai, và zone của lệnh 748 trên trang bản 7. Dữ liệu thật chỉ xét giai đoạn học; không test nào
chấm lệnh."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc7
import bc8
import r27_ban7 as r27
import r28_ban8 as r28
import v8
from trap import data
from test_trap import need_cache, side, _cut
from test_bc7 import zone_tab

F = lambda x: np.array(x, float)
I = lambda x: np.array(x, np.int64)
LO, HI = 100.0, 110.0
NS = types.SimpleNamespace


# ================================================================ _qua: số lần giá đóng cửa đổi bên qua zone
def qua(sd, c, k=4, a=0, b=None, seg=None, lo=LO, hi=HI):
    """c = giá đóng cửa từng nến; sd = −1 lật gương (zone và giá đổi dấu) — kết quả không phụ thuộc sd. -> (số lần, nến có lần thứ k)."""
    c = F(c); seg = np.zeros(len(c), np.int64) if seg is None else I(seg)
    b = len(c) - 1 if b is None else b
    n, at = bc8._qua(c, seg, a, b, lo, hi, k) if sd > 0 else bc8._qua(-c, seg, a, b, -hi, -lo, k)
    return int(n), int(at)


@side
def test_qua_dem_lan_doi_ben(sd):
    assert qua(sd, [115, 105, 95], k=1) == (1, 2)                                           # trên → trong → dưới: một lần xuyên, tính ở nến đóng sang bên kia
    assert qua(sd, [115, 95, 115, 95, 115]) == (4, 4) and qua(sd, [115, 95, 115, 95, 115], k=2) == (4, 2)
    assert qua(sd, [115, 95, 115, 95, 115], k=5) == (4, -1) and qua(sd, [115, 95, 115, 95, 115], k=0) == (4, -1)
    assert qua(sd, [115, 110, 100, 115]) == (0, -1)                                         # đóng đúng mép zone là đóng trong zone
    assert qua(sd, [115, 110.25, 99.75, 100], k=1) == (1, 2)
    assert qua(sd, [105, 105, 115, 95], k=1) == (1, 3) and qua(sd, [105, 104, 106]) == (0, -1)          # bắt đầu trong zone: chưa có bên nào
    assert qua(sd, [115, 116, 114, 95, 94, 96, 115], k=2) == (2, 6)                         # đứng mãi một bên không tính thêm
    assert qua(sd, []) == (0, -1)


@side
def test_qua_cua_so_va_doan_du_lieu(sd):
    c = [95, 115, 95, 115, 95]
    assert qua(sd, c, a=1, k=2) == (3, 3) and qua(sd, c, b=2, k=2) == (2, 2) and qua(sd, c, a=2, b=2) == (0, -1)
    assert qua(sd, c, seg=[0, 0, 1, 1, 1], k=2) == (3, 3)                                   # đổi đoạn dữ liệu: quên bên đang đứng, số đếm giữ nguyên
    assert qua(sd, c, seg=[0, 0, 1, 1, 2], k=2) == (2, 3) and qua(sd, c, seg=[0, 1, 2, 3, 4]) == (0, -1)
    assert qua(sd, c, a=1, seg=[0, 1, 1, 1, 1], k=3) == (3, 4)                              # đoạn đổi ngay trước nến đầu của cửa sổ thì không ảnh hưởng


def ref_qua(c, seg, a, b, lo, hi):
    """Viết theo lời: trong từng đoạn dữ liệu, lấy dãy bên của các nến đóng ngoài zone; mỗi lần hai nến liền nhau trong dãy khác bên là một lần xuyên.
    -> danh sách nến có lần xuyên."""
    out = []
    for g in sorted(set(seg[a:b + 1].tolist())):
        ben = [(i, c[i] > hi) for i in range(a, b + 1) if seg[i] == g and (c[i] > hi or c[i] < lo)]
        out += [i for (i, p), (_, q) in zip(ben[1:], ben[:-1]) if p != q]
    return sorted(out)


def rnd_c(seed, n=600):
    r = np.random.default_rng(seed)
    x, c = 0.0, np.empty(n)
    for i, e in enumerate(r.integers(-28, 29, n) / 4):
        x = 0.95 * x + e
        c[i] = 105 + np.round(x * 4) / 4
    return c, np.cumsum(r.random(n) < 0.01).astype(np.int64), r


@pytest.mark.parametrize('zone', [(100, 110), (104, 106), (95, 112), (105, 105)], ids=str)
@pytest.mark.parametrize('seed', range(6))
def test_qua_doi_chieu_guong_cat_cut(seed, zone):
    c, seg, r = rnd_c(seed)
    lo, hi = zone
    for a, b in [(0, len(c) - 1)] + [tuple(sorted(r.integers(0, len(c), 2).tolist())) for _ in range(8)]:
        ref = ref_qua(c, seg, a, b, lo, hi)
        for k in (0, 1, 2, 4, 7, len(ref), len(ref) + 1):
            want = (len(ref), ref[k - 1] if 1 <= k <= len(ref) else -1)
            assert tuple(bc8._qua(c, seg, a, b, float(lo), float(hi), k)) == want == tuple(bc8._qua(-c, seg, a, b, -float(hi), -float(lo), k))
        if len(ref) >= 4:                                                      # cắt cụt: nến có lần xuyên thứ tư không đổi khi thêm nến phía sau
            assert bc8._qua(c, seg, a, ref[3], float(lo), float(hi), 4) == (4, ref[3]) and bc8._qua(c, seg, a, ref[3] - 1, float(lo), float(hi), 4) == (3, -1)
    assert len(ref_qua(c, seg, 0, len(c) - 1, lo, hi)) > 8


# ================================================================ het_hieu_luc: mốc zone thành vùng giá trị
C12 = [115, 95, 115, 95, 115, 105, 105, 105, 105, 105, 105, 105]              # lần xuyên thứ 1 – 4 ở nến 1, 2, 3, 4
RGT = lambda *rows: pd.DataFrame(list(rows), columns=['rid', 'birth', 'top0', 'bot0']).astype(dict(rid=np.int64, birth=np.int64, top0=float, bot0=float))


def hhl(zones, rg, c=C12, seg=None, **kw):
    c = F(c)
    H = bc8.het_hieu_luc(zone_tab(zones), dict(c=c), np.zeros(len(c), np.int64) if seg is None else I(seg), RGT(*rg), **kw)
    assert list(H.columns) == ['gt_tu', 'gt_qua', 'gt_rg', 'gt_rid']
    return [tuple(int(v) if v < bc8.XA else None for v in r) for r in H.itertuples(index=False)]


def test_het_hieu_luc_can_ca_hai_dieu_kien():
    z = [(LO, HI, 0, 11)]
    assert hhl(z, []) == [(None, 4, -1, -1)]                                                # xuyên đủ 4 lần nhưng không có range: còn hiệu lực
    assert hhl(z, [(7, 2, 120, 108)]) == [(4, 4, 2, 7)]                                     # range có trước: hết hiệu lực từ lần xuyên thứ tư
    assert hhl(z, [(7, 6, 120, 108)]) == [(6, 4, 6, 7)]                                     # range có sau: hết hiệu lực từ lúc range được xác nhận
    assert hhl(z, [(7, 2, 120, 108)], c=C12[:4] + [105] * 8) == [(None, -1, 2, 7)]          # mới xuyên 3 lần: còn hiệu lực dù có range
    assert hhl(z, [(7, 2, 120, 110.25)]) == [(None, 4, -1, -1)] and hhl(z, [(7, 2, 120, 110)]) == [(4, 4, 2, 7)]       # hộp phải đè lên zone (chạm mép là đè)
    assert hhl(z, [(7, 2, 99.75, 90)]) == [(None, 4, -1, -1)] and hhl(z, [(7, 2, 100, 90)]) == [(4, 4, 2, 7)]
    assert hhl(z, [(7, 2, 300, 0)]) == [(4, 4, 2, 7)] and hhl(z, [(7, 2, 104, 103)]) == [(4, 4, 2, 7)]                 # hộp trùm zone / nằm trong zone
    assert hhl(z, [(4, 3, 120, 108), (9, 2, 120, 108), (5, 2, 120, 108)]) == [(4, 4, 2, 9)]  # nhiều range: range được xác nhận sớm nhất (hoà thì dòng trước)


def test_het_hieu_luc_chi_tinh_trong_doi_cua_zone():
    c = [115, 95, 115, 95, 115, 95, 115] + [105] * 5                                        # lần xuyên ở nến 1 .. 6
    assert hhl([(LO, HI, 1, 11)], [(7, 0, 120, 108)], c=c) == [(None, 5, -1, -1)]           # range có trước lúc zone được biết: không tính; đếm từ nến 1
    assert hhl([(LO, HI, 1, 11)], [(7, 1, 120, 108)], c=c) == [(5, 5, 1, 7)]
    assert hhl([(LO, HI, 0, 5)], [(7, 6, 120, 108)], c=c) == [(None, 4, -1, -1)]            # range có sau lúc zone hết hạn
    assert hhl([(LO, HI, 0, 5)], [(7, 5, 120, 108)], c=c) == [(5, 4, 5, 7)]
    assert hhl([(LO, HI, 0, 3)], [(7, 2, 120, 108)], c=c) == [(None, -1, 2, 7)]             # zone hết hạn trước lần xuyên thứ tư
    assert hhl([(LO, HI, 4, 3)], [(7, 2, 120, 108)], c=c) == [(None, -1, -1, -1)]           # zone không có đời
    assert hhl([(LO, HI, 0, 999)], [(7, 2, 120, 108)], c=c) == [(4, 4, 2, 7)]               # hạn vượt dữ liệu: cắt ở nến cuối
    assert hhl([(LO, HI, 0, 11), (200, 210, 0, 11), (94, 96, 0, 11)], [(7, 2, 120, 108), (8, 3, 97, 90)], c=c) == [(4, 4, 2, 7), (None, -1, -1, -1), (None, -1, 3, 8)]
    assert hhl([(LO, HI, 0, 11)], [(7, 2, 120, 108)], c=c, seg=[0, 0, 0, 1, 1, 1, 1] + [1] * 5) == [(5, 5, 2, 7)]     # đổi đoạn dữ liệu ở nến 3: mất một lần xuyên, lần thứ tư lùi sang nến 5


def test_het_hieu_luc_cong_tac_do():
    z, rg = [(LO, HI, 0, 11)], [(7, 6, 120, 108)]
    assert hhl(z, rg, n_qua=2) == [(6, 2, 6, 7)] and hhl(z, [(7, 1, 120, 108)], n_qua=2) == [(2, 2, 1, 7)] and hhl(z, rg, n_qua=5) == [(None, -1, 6, 7)]
    assert hhl(z, rg, n_qua=0) == [(6, 0, 6, 7)] and hhl(z, [], n_qua=0) == [(None, 0, -1, -1)]          # không cần xuyên: hết hiệu lực từ lúc có range
    assert hhl([(LO, HI, 3, 11)], rg, n_qua=0) == [(6, 3, 6, 7)]
    assert hhl(z, rg, can_rg=False) == [(4, 4, 6, 7)] and hhl(z, [], can_rg=False) == [(4, 4, -1, -1)]   # không cần range
    assert hhl(z, [], can_rg=False, n_qua=0) == [(0, 0, -1, -1)] and hhl(z, [], can_rg=False, n_qua=5) == [(None, -1, -1, -1)]
    Z = zone_tab(z * 2); Z.index = [17, 42]
    assert bc8.het_hieu_luc(Z, dict(c=F(C12)), np.zeros(12, np.int64), RGT(*rg)).index.tolist() == [17, 42]
    assert bc8.N_QUA == 4 and bc8.het_hieu_luc.__defaults__ == (4, True)


# ================================================================ context8: thứ tự của cột nhom
def ctx8(monkeypatch, **kw):
    """Chín tín hiệu trên dãy C12; zone nhãn 5 (100 – 110, bị xuyên 4 lần ở nến 4, range đè lên được xác nhận ở nến 6) và zone nhãn 8 (200 – 210)."""
    S = pd.DataFrame(dict(side=[1, -1, 1, -1, 1, 1, 1, 1, 1], i_k0=[2, 5, 6, 7, 7, 7, 7, 7, 3], i_sig=[2, 5, 6, 7, 7, 7, 7, 7, 3], s0=5.))
    X7 = pd.DataFrame(dict(zv_id=[5, 5, 5, 5, 8, -1, -1, -1, -1], in_rg=[0, 0, 0, 1, 1, 1, 0, 0, 0], brk_rt_sau=[1, 0, 0, 0, 0, 1, 1, 0, 0], pb=[1, 0, 0, 1, 0, 1, 0, 0, 0],
                           no_pb=[0, 0, 0, 0, 0, 0, 1, 1, 0])).astype(dict(in_rg=bool, brk_rt_sau=bool, pb=bool, no_pb=bool))
    X7['nhom'], X7['nhom_ten'], X7['zv_dc'] = 'cu', 'Cũ', [True, False, True, False, True, False, False, False, False]
    goi = []
    monkeypatch.setattr(bc8.bc7, 'context7', lambda D, P, S, N=None, **k: (goi.append(k), X7.copy())[1])
    Z = zone_tab([(LO, HI, 0, 11), (200, 210, 0, 11)]); Z.index = [5, 8]
    N = NS(Z=Z, rg=lambda tf: dict(ranges=RGT((3, 6, 120, 108))) if tf == 1 else 1 / 0)
    X = bc8.context8(NS(seg=np.zeros(12, np.int64)), dict(c=F(C12)), S, N=N, **kw)
    assert X.index.equals(S.index)
    return X, goi


def test_thu_tu_nhom(monkeypatch):
    """zone → zone_gt → range → pha_range → thuan_ct → khac. Tại zone thì lệnh ngược hay cùng hướng giá tới đều vào chung mục 'zone'."""
    X, goi = ctx8(monkeypatch, kx=2.0, lb=77)
    assert X.nhom.tolist() == ['zone', 'zone', 'zone_gt', 'zone_gt', 'zone', 'range', 'pha_range', 'thuan_ct', 'khac']
    assert X.nhom_ten.tolist() == [bc8.TEN8[k] for k in X.nhom] and (X.nhom7 == 'cu').all() and (X.nhom7_ten == 'Cũ').all() and goi == [dict(kx=2.0, lb=77)]
    assert X.zv_qua.tolist() == [2, 4, 4, 4, 0, 0, 0, 0, 0] and X.zv_gt.tolist() == [False, False, True, True] + [False] * 5
    assert X.zv_gt_tu.tolist() == [-1, -1, 6, 6, -1, -1, -1, -1, -1] and X.zv_gt_rid.tolist() == [-1, -1, 3, 3, -1, -1, -1, -1, -1]
    assert X.hop8.tolist() == [3, 1, 0, 1, 1, 2, 2, 1, 0]
    assert X.zv_dc.tolist()[:5] == [True, False, True, False, True]                         # hướng chỉ còn là cột để phân tích, không quyết định mục
    assert set(bc8.VAO8) < set(bc8.NHOM8) == set(bc8.TEN8) and 'zone_gt' not in bc8.VAO8 and bc8.NHOM8[0] == 'zone'
    assert not any('đảo chiều' in t or 'đi tiếp' in t for t in bc8.TEN8.values()) and 'zone_tiep' not in bc8.NHOM8


def test_moc_tuong_lai_khong_duoc_lo_ra(monkeypatch):
    """Tín hiệu ở nến 5: zone đã bị xuyên đủ 4 lần nhưng range chỉ được xác nhận ở nến 6 → còn hiệu lực, và không cột nào được ghi mốc nến 6."""
    X, _ = ctx8(monkeypatch)
    assert (X.nhom[1], X.zv_gt[1], X.zv_gt_tu[1], X.zv_gt_rid[1]) == ('zone', False, -1, -1)
    Y, _ = ctx8(monkeypatch, can_rg=False)                                                  # công tắc đo: không cần range → hết hiệu lực từ nến 4
    assert Y.nhom.tolist()[:5] == ['zone', 'zone_gt', 'zone_gt', 'zone_gt', 'zone'] and Y.zv_gt_tu.tolist()[:4] == [-1, 4, 4, 4]
    assert Y.zv_gt_rid.tolist()[:4] == [-1, -1, 3, 3]                                       # range được xác nhận ở nến 6 chưa có tại nến 5
    W, _ = ctx8(monkeypatch, n_qua=2)
    assert W.nhom.tolist()[:4] == ['zone', 'zone', 'zone_gt', 'zone_gt'] and W.zv_gt_tu.tolist()[:4] == [-1, -1, 6, 6]
    V, _ = ctx8(monkeypatch, n_qua=5)
    assert V.nhom.tolist()[:5] == ['zone'] * 5 and not V.zv_gt.any() and (V.zv_gt_tu == -1).all()


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v8.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S = v8.signals8(D, P, m, Z=N.Z)
    s = S[['side', 'i_k0', 'i_sig', 's0']]
    return NS(D=D, P=P, m=m, N=N, S=S, s=s, X=bc8.context8(D, P, s, N=N))


@need_cache
def test_that_bat_bien(real):
    S, X, P, Z = real.S, real.X, real.P, real.N.Z
    RG = real.N.rg(1)['ranges'].set_index('rid')
    j, c, seg = S.i_sig.values, P['c'], np.asarray(real.D.seg)
    assert X.index.equals(S.index) and set(X.nhom) == set(bc8.NHOM8) and (X.nhom_ten == X.nhom.map(bc8.TEN8)).all()
    tai, gt = X.zv_id.values >= 0, X.zv_gt.values
    assert (np.isin(X.nhom.values, ('zone', 'zone_gt')) == tai).all() and ((X.nhom.values == 'zone_gt') == gt).all() and not (gt & ~tai).any()
    assert ((X.zv_gt_tu.values >= 0) == gt).all() and ((X.zv_gt_rid.values >= 0) == gt).all() and (X.zv_gt_tu.values <= j).all()
    assert (X.nhom.values[~tai] == X.nhom7.values[~tai]).all() and (X.zv_qua.values[~tai] == 0).all() and (X.zv_qua.values[gt] >= bc8.N_QUA).all()
    X7 = bc7.context7(real.D, P, real.s, N=real.N)
    pd.testing.assert_frame_equal(X[X7.columns.drop(['nhom', 'nhom_ten'])], X7.drop(columns=['nhom', 'nhom_ten']))
    assert (X.nhom7.values == X7.nhom.values).all() and (X.nhom7_ten.values == X7.nhom_ten.values).all()
    ct = (X.pb | X.no_pb).values
    assert (X.hop8.values == (tai & ~gt).astype(int) + X.brk_rt_sau.values.astype(int) + ct.astype(int)).all()
    assert (X.nhom.values[~tai & X.in_rg.values] == 'range').all() and (X.nhom.values[~tai & ~X.in_rg.values & X.brk_rt_sau.values] == 'pha_range').all()
    r = np.random.default_rng(4)
    for q in np.r_[r.choice(np.flatnonzero(tai & ~gt), 150, replace=False), np.flatnonzero(gt)]:       # đếm lại bằng bản viết theo lời
        z = Z.loc[X.zv_id.values[q]]
        lan = ref_qua(c, seg, int(z.i_known), int(j[q]), z.lo, z.hi)
        assert len(lan) == X.zv_qua.values[q]
        if gt[q]:
            g = RG.loc[X.zv_gt_rid.values[q]]
            assert z.i_known <= g.birth <= j[q] and g.bot0 <= z.hi and g.top0 >= z.lo and X.zv_gt_tu.values[q] == max(lan[bc8.N_QUA - 1], g.birth)
            truoc = RG[(RG.birth >= z.i_known) & (RG.birth < g.birth) & (RG.bot0 <= z.hi) & (RG.top0 >= z.lo)]
            assert len(truoc) == 0                                              # đúng là range đè lên zone được xác nhận sớm nhất
        else:                                                                   # còn hiệu lực: chưa đủ 4 lần xuyên, hoặc chưa có range nào đè lên tính tới nến xác nhận
            co = ((RG.birth >= z.i_known) & (RG.birth <= j[q]) & (RG.bot0 <= z.hi) & (RG.top0 >= z.lo)).any()
            assert len(lan) < bc8.N_QUA or not co
    assert 600 < (X.nhom == 'zone').sum() < 900 and 200 < gt.sum() < 400 and (X.zv_qua.values[tai & ~gt] >= bc8.N_QUA).sum() > 100
    H = bc8.het_hieu_luc(Z, P, seg, real.N.rg(1)['ranges'])
    assert (len(Z), int((H.gt_qua >= 0).sum()), int((H.gt_rg >= 0).sum()), int((H.gt_tu < bc8.XA).sum())) == (627, 152, 119, 81)


@need_cache
def test_that_zone_cua_lenh_748(real):
    """Zone "VAL hôm qua" 30.197 – 30.239 ngày 01/07: xuyên lần thứ tư lúc 22:03, range đè lên được xác nhận lúc 23:17 → hết hiệu lực từ 23:17. Lệnh
    748 (nến xác nhận 23:12) đứng trước mốc đó nên còn ở mục Tại zone; mọi tín hiệu tại zone này từ 23:17 trở đi vào mục không vào."""
    D, S, X = real.D, real.S, real.X
    n = lambda s: r27.nen(D, '2026-' + s)
    q = np.flatnonzero((S.i_sig.values == n('07-01 23:12')) & (S.side.values == 1))
    assert len(q) == 1
    zid = X.zv_id.values[q[0]]
    z, h = real.N.Z.loc[zid], bc8.het_hieu_luc(real.N.Z, real.P, D.seg, real.N.rg(1)['ranges']).loc[zid]
    off = r28.lech(D, n('07-01 23:12'))
    assert (z.lo - off, z.hi - off) == (30197.0, 30239.0) and 'VAL hôm qua' in z.label
    assert (h.gt_qua, h.gt_rg, h.gt_tu) == (n('07-01 22:03'), n('07-01 23:17'), n('07-01 23:17'))
    o = X.zv_id.values == zid
    j = S.i_sig.values[o]
    assert (X.nhom.values[o] == np.where(j >= h.gt_tu, 'zone_gt', 'zone')).all() and (j >= h.gt_tu).sum() >= 5 and (j < h.gt_tu).sum() >= 5
    assert (X.zv_gt_tu.values[o] == np.where(j >= h.gt_tu, h.gt_tu, -1)).all()
    a = X.iloc[q[0]]
    assert a.nhom == 'zone' and a.zv_qua == 4 and not a.zv_gt
    q = np.flatnonzero((S.i_sig.values == n('07-02 03:37')) & (S.side.values == 1))        # lệnh 758: "sang zone mới chạm lại thì nó lại có hiệu lực ngay"
    assert X.nhom.values[q[0]] == 'zone' and X.zv_id.values[q[0]] != zid


@need_cache
def test_that_luat_tam_khong_dung_lenh_da_cham_dung(real):
    """25 lệnh tại zone người học đã chấm là vào đúng: luật hiện hành không đụng lệnh nào. Bỏ điều kiện range thì lệnh 748 bị loại nhưng 9 lệnh đã chấm
    đúng cũng bị loại theo; mọi biến thể còn giữ điều kiện range đều không loại được lệnh 748 (r28_ban8.py mục 7)."""
    D, S = real.D, real.S
    k = {x: i for i, x in enumerate(zip(S.i_sig.values.tolist(), S.side.values.tolist()))}
    dung = [k[(r28.nen(D, s), sd)] for s, sd in r28.DUNG]
    j748 = k[(r28.nen(D, '2026-07-01 23:12'), 1)]
    def dem(**kw):
        nh = bc8.context8(D, real.P, real.s, N=real.N, **kw).nhom.values
        return int((nh[dung] == 'zone_gt').sum()), nh[j748] == 'zone_gt'
    assert len(dung) == 25 and dem() == (0, False) and (real.X.nhom.values[dung] == 'zone').all()
    assert dem(can_rg=False) == (9, True)
    assert not any(dem(n_qua=q)[1] for q in (0, 2, 3, 5, 6))


@need_cache
def test_that_cat_cut(real):
    """Cắt dữ liệu ngay sau một nến xác nhận: bối cảnh bản 8 của mọi tín hiệu trước đó y hệt — kể cả zv_gt_tu / zv_gt_rid (mốc zone hết hiệu lực chỉ
    được ghi khi đã xảy ra)."""
    S, X = real.S, real.X
    r = np.random.default_rng(3)
    j = S.i_sig.values
    gt = np.flatnonzero(X.zv_gt.values & (j > 30000))
    sap = np.flatnonzero((X.zv_id.values >= 0) & ~X.zv_gt.values & (X.zv_qua.values >= bc8.N_QUA) & (j > 30000))      # zone đã bị xuyên đủ, chưa có range
    for k in (int(j[r.choice(gt)]) + 1, int(j[r.choice(sap)]) + 1, int(r.choice(j[j > 30000])) + 1):
        d = _cut(real.D, k); d.tpp = real.D.tpp
        P = {q: (v[:k] if isinstance(v, np.ndarray) and len(v) == real.D.n else v) for q, v in real.P.items()}
        Z = real.N.Z[real.N.Z.i_known < k]
        M = bc.Nguon(d, Z=Z.assign(i_exp=Z.i_exp.clip(upper=k - 1)), cache=False)
        s = real.s[j < k]
        cut = bc8.context8(d, P, s, N=M)
        assert len(s) > 300
        pd.testing.assert_frame_equal(cut, X.loc[s.index], check_dtype=False)
