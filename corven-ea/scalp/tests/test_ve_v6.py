# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 6 (ve_v6.py): dữ liệu trang khớp bc.context, cau_truc, vung; mọi chỉ số nến nằm trong trang."""
import os

import numpy as np
import pandas as pd
import pytest

import bc
import cau_truc
import gio
import v6
import ve_v6
import vung
from trap import data
from test_trap import need_cache as _nc

# trang lấy zone từ vung.ZONE (dung_zone.py), không còn đọc levels_C.pkl
need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')


def test_doan():
    y = [np.nan, 1, 1, 2, np.nan, np.nan, 2, 2]
    assert ve_v6.doan(y, 0) == [[1, 2, 1], [3, 3, 2], [6, 7, 2]]
    assert ve_v6.doan([5], 0) == [[0, 0, 5]] and ve_v6.doan([np.nan] * 3, 0) == []


def test_bos_thu():
    B = pd.DataFrame(dict(j=[2, 4, 5, 8], kind=[1, 1, 2, 1]))
    assert ve_v6.bos_thu(B, 10).tolist() == [-1, -1, 1, 1, 2, 0, 0, 0, 1, 1]


def test_ten_moc():
    f = ve_v6.ten_moc
    assert [f(t) for _, t in gio.BA_MOC + gio.TIN_CU] == ['Mở cửa phiên Á', 'Mở cửa phiên Âu', 'Mở cửa phiên Mỹ', 'Giờ tin 08:30 New York', 'Giờ tin 10:00 New York']
    assert f('tin: Nonfarm + mở cửa phiên Mỹ 09:30') == 'Tin: Nonfarm + Mở cửa phiên Mỹ'


@pytest.fixture(scope='module')
def tr():
    D = data.load('NQ')
    out, T = ve_v6.build(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m)
    return dict(D=D, R=out, T=T, X=v6.bang_review(D, v6.prep(D), m)[1].reset_index(drop=True), A=int(im[0]), N=int(im[-1]) + 1)


@need_cache
def test_boi_canh_khop(tr):
    """Mục, dòng chữ và cờ của từng lệnh khớp với đúng bảng của v6.bang_review."""
    R, T, X = tr['R'], tr['T'], tr['X']
    assert (X.i_sig.values == T.i_sig.values).all() and (X.side.values == T.side.values).all()
    assert len(R['tr']) == len(X) and [t['t'] for t in R['tabs']][:3] == [bc.TEN3[k] for k in bc.VAO3]
    assert set(ve_v6.CTX) == set(bc.TEN3) and all(t['t'].startswith('Không vào') for t in R['tabs'][3:])
    for r, w in zip(R['tr'], X.itertuples()):
        assert ve_v6.CTX[r[20]] == w.nhom
        s = [R['w'][k] for k in r[21]]
        assert s[0].startswith(bc.TEN3[w.nhom]) and ('không vào' in s[0]) == (w.nhom in ('range', 'khac')) and (f'(hồi {w.ct_hoi}, sau {w.ct_pha})' in s[0]) == (w.nhom == 'thuan_ct')
        assert s[1].startswith({1: 'uptrend', -1: 'downtrend', 0: 'chưa rõ'}[w.tr]) and ('đã hồi' in s[1]) == w.pb
        assert not w.no_pb or 'hồi nông' in s[1]
        assert ('đang trong range' in s[2]) == w.in_rg and ('quay lại trong range' in s[2]) == (w.brk_fail or w.brk_fail_ng)
        assert (r[22] >= 0) == w.at_zone and (s[3] == 'không ở zone nào') == (not w.at_zone)
        assert ('không tính là bối cảnh zone' in s[3]) == ('zone xa hơn stop-loss' in s[3]) == (w.at_zone and not w.z_gan)
        assert w.nhom != 'zone' or 'không tính là bối cảnh zone' not in s[3]
        assert not w.at_zone or ve_v6.DEN[w.z_den] in s[3]
        assert s[4] == {1: 'thuận', -1: 'ngược', 0: 'chưa rõ'}[w.big]
        assert [bool(r[17] >> b & 1) for b in (5, 6, 7, 8, 9)] == [w.big > 0, w.big < 0, w.at_zone, w.brk_fail, w.hop3 >= 2]
        assert [bool(r[17] >> b & 1) for b in (10, 11, 12, 13)] == [w.nhom == 'thuan_ct' and x for x in (w.ct_hoi == 'nông', w.ct_hoi == 'sâu', w.ct_pha == 'CHoCH', w.ct_pha == 'BOS')]
        if w.at_zone:
            z = R['z'][r[22]]
            assert z[2:4] == [round(w.z_lo * 4), round(w.z_hi * 4)] and z[0] <= r[0] <= z[1]
    n = np.bincount([r[20] for r in R['tr']], minlength=5)
    assert n.tolist() == [(X.nhom == k).sum() for k in ve_v6.CTX]


@need_cache
def test_chi_so_nen(tr):
    R, n, A, D = tr['R'], tr['R']['n'], tr['A'], tr['D']
    assert n == tr['N'] - A and data.split_mask(D, 'DEV')[A + n - 1] and not data.split_mask(D, 'LOCK')[A:A + n].any()
    trong = lambda *x: all(0 <= i < n for i in x)
    for k, r in enumerate(R['tr']):
        assert r[0] < r[1] <= r[2] and trong(*r[:3]) and r[0] == tr['T'].i_sig.iloc[k] - A
        e = r[13]
        assert trong(e[1], e[2]) and (e[0] is None or trong(e[0]) and e[0] <= e[1]) and all(trong(i) for i, _ in e[7]) and -1 <= r[22] < len(R['z'])
    S = R['st']
    assert all(trong(a, b) and a < b and k in (1, -1) and 0 <= q < len(S['lb']) for a, b, k, q in S['sw'])
    assert all(trong(j, w) and w < j for j, _, _, w in S['br'])
    for k in ('tr', 'so', 'wk'):
        assert all(trong(a, b) and a <= b for a, b, _ in S[k]) and all(x[1] < y[0] for x, y in zip(S[k], S[k][1:]))
    for s, bi, end, d, giu, sg in R['rg']:
        assert trong(s, bi, end, giu) and s <= bi <= end and d in (0, 1, -1) and sg[0][0] == s
        assert all(x[0] < y[0] <= end for x, y in zip(sg, sg[1:])) and all(t > b for _, t, b in sg)
    assert all(trong(j) and k in (0, 1, 2) for j, k, _, _ in R['re'])


@need_cache
def test_lop_ve_khop_mang(tr):
    """Trải các đoạn / hộp trong trang ra lại từng nến thì đúng bằng mảng của cau_truc và vung."""
    D, R, A, N = tr['D'], tr['R'], tr['A'], tr['N']
    G, V = cau_truc.build(D, 3.0, 'P'), vung.range_m1(D)
    for k, a, f in (('tr', 'trend', 1), ('so', 'strong', 4), ('wk', 'weak', 4)):
        y = np.full(N - A, np.nan)
        for i, j, v in R['st'][k]:
            y[i:j + 1] = v
        np.testing.assert_array_equal(y, G[a][A:N] * f)
    B = G['breaks']; B = B[(B.j < N) & (B.sw_bar >= A)]
    assert [x[0] + A for x in R['st']['br']] == B.j.tolist()
    muc = np.where(B.dir > 0, D.h[B.sw_bar], D.l[B.sw_bar])                    # trang lấy mức bị phá từ râu nến của mốc
    np.testing.assert_array_equal(muc, B.level)
    r = V['ranges']; r = r[r.birth < N]
    assert len(r) == len(R['rg'])
    for x, w in zip(R['rg'], r.itertuples()):
        sg = np.array(x[5])
        for j in range(w.birth, min(int(w.last), N - 1) + 1, 7):
            if V['rg_id'][j] == w.rid:
                q = sg[np.searchsorted(sg[:, 0], j - A, side='right') - 1]
                assert abs(q[1] - 4 * V['rg_top'][j]) < .06 and abs(q[2] - 4 * V['rg_bot'][j]) < .06


@need_cache
def test_dong_som(tr):
    """Lệnh bị đóng trước mốc: chữ kết quả đúng tên mốc và đúng R; chỉ những lệnh đó có nhóm lọc riêng; không lệnh nào còn ghi nhầm Hết giờ."""
    X = tr['X']
    assert X.dong_som.any()
    for r, w in zip(tr['R']['tr'], X.itertuples()):
        assert (len(r) == 24) == bool(w.dong_som) == r[12].startswith('Đóng trước')
        if w.dong_som:
            assert r[23] == ve_v6.DONG_SOM and r[16] == 4 and r[12].startswith(f'Đóng trước {w.moc_ten}: ') and r[12].endswith('R')
            so = r[12].rsplit(': ', 1)[1][:-1]
            assert so[0] in '+−' and float(so.replace('−', '-').replace(',', '.')) == pytest.approx(w.R_p, abs=.0051)


@need_cache
def test_lop_gio(tr):
    """Dải cấm trên trang = đúng các nến mà gio.cam cấm vào lệnh; vạch nằm ở nến của mốc; không lệnh nào vào trong dải."""
    D, R, A, N = tr['D'], tr['R'], tr['A'], tr['N']
    y = np.zeros(N - A, bool)
    for i, e, k in R['moc']:
        assert 0 <= i < N - A and i - 1 <= e < N - A and 0 <= k < len(R['mn'])
        y[i:e + 1] = True
    np.testing.assert_array_equal(y, gio.cam(D, np.arange(A, N)) != '')
    M = gio.moc_nen(D)
    assert [x[0] + A for x in R['moc']] == M.bar[(M.bar >= A) & (M.bar < N)].tolist()
    assert not y[[r[1] for r in R['tr']]].any()
    assert R['key'] == 'nq-v6-vong4-review' and R['exp'] == 'nhan-xet-lenh-v6-vong4.csv'
    assert R['mn'] and not any('phiên Á' in x or 'phiên Âu' in x for x in R['mn']) and all('phiên Mỹ (09:30 New York) và tin đỏ USD' in t['a'][2][1] for t in R['tabs'])
