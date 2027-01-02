# -*- coding: utf-8 -*-
"""Test r30_m5.py: các hàm lẻ (mỗi lúc một lệnh, chia lát, trừ bảng, đối chiếu ca, râu nến trap, chặn giai đoạn 2) bằng ca tay; trên dữ liệu thật: tổng
các mục bằng số dòng của bảng, số nền và mốc M1 khớp, file out/m5_do.txt đúng là kết quả của mã hiện tại. Chỉ giai đoạn học."""
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import m5
import r27_ban7 as r27
import r30_m5 as r30
from test_m5 import need_cache

NS = types.SimpleNamespace
I = lambda x: np.array(x, np.int64)
F = lambda x: np.array(x, float)
T0 = int(pd.Timestamp('2026-06-18 07:00').timestamp())                         # 14:00 giờ VN


# ================================================================ hàm lẻ
def test_mot_lenh():
    """Lệnh vào ở đúng nến thoát của lệnh đang giữ cũng bị bỏ; lệnh bị bỏ không kéo dài thời gian giữ; thứ tự theo nến vào, không theo dòng."""
    T = pd.DataFrame(dict(i_fill=[10, 12, 20, 21, 30, 30], i_exit_p=[20, 99, 25, 22, 31, 40]))
    assert r30.mot_lenh(T).tolist() == [True, False, False, True, True, False]
    assert r30.mot_lenh(T.iloc[[3, 0, 1, 2, 4]]).tolist() == [True, True, False, False, True]
    assert r30.mot_lenh(T[:0]).tolist() == []


def test_chia():
    got = r30.chia([0, 9.75, 10, 20, 29.75, 30, np.nan, -1], (0, 10, 20, 30))
    assert [(a, b) for a, b, _ in got] == [(0, 10), (10, 20), (20, 30)]
    assert [np.flatnonzero(q).tolist() for *_, q in got] == [[0, 1], [2], [3, 4]]


def test_tru_va_khoa():
    A = pd.DataFrame(dict(i_sig=[1, 1, 2, 3], side=[1, -1, 1, 1])); B = pd.DataFrame(dict(i_sig=[1, 3], side=[-1, -1]))
    assert r30.tru(A, B).index.tolist() == [0, 2, 3] and len(r30.tru(A, A)) == 0 and r30.khoa(B) == [(1, -1), (3, -1)]


def test_doi_kt():
    cu = m5.K_T
    with r30.doi_kt(4):
        assert m5.K_T == 4.0
    with pytest.raises(ValueError):
        with r30.doi_kt(2):
            raise ValueError
    assert m5.K_T == cu == 3.0


def test_theo_thang():
    """Tháng tính theo giờ VN: 17:30 giờ UTC ngày 31/07 đã là tháng 8."""
    D = NS(t=I([pd.Timestamp(x).timestamp() for x in ('2026-07-31 16:30', '2026-07-31 17:30', '2026-08-10 01:00')]))
    X = r30.theo_thang(D, pd.DataFrame(dict(i_sig=[0, 1, 2], res_p=[1, 2, 1], R_p=[1.9, -1.1, 1.9])))
    assert X.thang.tolist() == ['07/2026', '08/2026'] and X.n.tolist() == [1, 2] and X.cham_tp.tolist() == [1, 1] and X.R_tong.round(6).tolist() == [1.9, .8]


def test_thang_phu():
    """Phiên tính vào tháng (giờ VN) của nến M1 đầu tiên của nó TRONG mặt nạ; nến, phiên và tháng ngoài mặt nạ không tính; tháng không có lệnh thì bo_tran = 0."""
    ts = lambda *x: I([pd.Timestamp(s).timestamp() for s in x])
    D = NS(t=ts('2026-07-31 16:00', '2026-07-31 16:30', '2026-07-31 17:30', '2026-08-10 01:00', '2026-08-10 01:01', '2026-09-01 01:00'), sess=I([0, 0, 0, 1, 1, 2]))
    m1 = np.array([0, 1, 1, 1, 1, 0], bool)                                       # 16:30 giờ UTC ngày 31/07 = 23:30 giờ VN: phiên 0 thuộc tháng 7
    D5 = NS(t=ts('2026-07-31 16:00', '2026-07-31 17:30', '2026-08-10 01:00', '2026-09-01 01:00'), h=F([104, 110, 106, 200]), l=F([100, 100, 100, 100]))
    m = np.array([1, 1, 1, 0], bool)
    X = r30.thang_phu(D, m1, D5, m, pd.DataFrame(dict(i_sig=[1, 2, 3])))
    assert X.columns.tolist() == ['thang', 'phien', 'nen_m5_tv', 'bo_tran']
    assert X.thang.tolist() == ['07/2026', '08/2026'] and X.phien.tolist() == [1, 1] and X.nen_m5_tv.tolist() == [4, 8] and X.bo_tran.tolist() == [1, 2]
    assert r30.thang_phu(D, m1, D5, m, pd.DataFrame(dict(i_sig=[2, 3]))).bo_tran.tolist() == [0, 2]
    m1[0] = True                                                                  # thêm nến 23:00 ngày 31/07 vào mặt nạ: phiên 0 vẫn là một phiên của tháng 7
    assert r30.thang_phu(D, m1, D5, m, pd.DataFrame(dict(i_sig=[1]))).phien.tolist() == [1, 1]
    assert r30.thang_vn(ts('2026-07-31 16:59:59', '2026-07-31 17:00')).tolist() == ['07/2026', '08/2026']


def test_doi_chieu_ca():
    """Nến M1 từng phút từ 14:00 giờ VN, nến M5 số k = 14:00 + 5k. Ca 14:06 nằm ở nến M5 số 1: nhận tín hiệu cùng phía ở nến 1 hoặc 2."""
    D = NS(t=T0 + 60 * np.arange(40)); D5 = NS(m1_of=np.arange(40) // 5)
    ca = (('2026-06-18 14:06', -1, ''),)
    f = lambda *ds: r30.doi_chieu_ca(D, D5, pd.DataFrame(ds, columns=['i_sig', 'side']), ca)
    assert f((0, -1), (1, -1)) == [1] and f((2, -1)) == [0] and f((1, 1), (3, -1), (0, -1)) == [-1] and f((1, 1), (2, -1), (2, -1)) == [1] and f() == [-1]
    assert r30.nen_m5(D, D5, '2026-06-18 14:10') == 2 and r30.nen_m5(D, D5, '2026-06-18 14:09') == 1


def test_bang_ca():
    k = [(s, sd) for s, sd, _ in r30.CA]
    assert len(k) == len(set(k)) == 23 and all(sd in (1, -1) for _, sd in k)
    assert all(pd.Timestamp('2026-06-18 13:30') < pd.Timestamp(s) < pd.Timestamp('2026-06-19 07:00') for s, _ in k)


def test_rau_trap():
    P = dict(o=F([100, 105]), h=F([112, 110]), l=F([96, 90]), c=F([104, 101]))
    r, b = r30.rau_trap(P, I([0, 1, 0, 1]), [-1, -1, 1, 1])
    assert r.tolist() == [8, 5, 4, 11] and b.tolist() == [16, 20, 16, 20]


def test_chan_giai_doan_2():
    """Tín hiệu ngoài mặt nạ học, hoặc lệnh thoát ở nến sau 16/10/2026, đều bị chặn."""
    t = I([pd.Timestamp(x).timestamp() for x in ('2026-10-16 15:00', '2026-10-16 20:00', '2026-10-19 15:00')])
    D = NS(sym='NQ', t=t, sess=I([0, 0, 1]), s_date=np.array(['2026-10-16', '2026-10-19']))
    f = lambda i, e: pd.DataFrame(dict(i_sig=[i], i_exit_p=[e], i_exit_o=[e]))
    assert len(r30.chi_giai_doan_hoc(D, f(0, 1))) == 1 and len(r30.chi_giai_doan_hoc(D, f(0, 1)[:0])) == 0
    for x in (f(2, 2), f(0, 2)):
        with pytest.raises(AssertionError):
            r30.chi_giai_doan_hoc(D, x)


def test_phien_phu_kin_ngay():
    assert [(a, b) for _, a, b in r30.PHIEN] == [(0, 540), (540, 930), (930, 1440)]
    t = I([pd.Timestamp(x).timestamp() for x in ('2026-07-01 22:00', '2026-07-02 07:00', '2026-07-02 13:30')])      # 18:00, 03:00, 09:30 giờ New York (mùa hè)
    assert r30.phut_phien(NS(t=t), [0, 1, 2]).tolist() == [0, 540, 930]


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def K():
    return r30.nguon()


@need_cache
def test_that_du_lieu_va_moc_m1(K):
    X = r30.muc_du_lieu(K)
    assert K.B.days == 65 and (X['M1']['rg'], X['M5']['rg']) == (396, 82) and (X['M1']['pha'], X['M5']['pha']) == (1205, 294)
    assert X['M1']['nen'] == K.m1.sum() and X['M5']['nen'] == K.m.sum()
    ds = r30.muc_moc_m1(K)
    assert [len(T) for _, T in ds] == [42 + 1578, 42, 1578, 283, 518, 1707]
    assert sum(len(T) for _, T in ds[1:]) + (K.T8.nhom == 'zone').sum() == len(K.T8)


@need_cache
def test_that_bang_chinh_va_hieu_ung(K):
    T = K.T
    assert (len(K.S), len(T)) == (579, 455) and sum((T.nhom5 == k).sum() for k in m5.MUC5) == len(T)
    bon = r30.muc_bang_chinh(K)
    a, b, c, d = (x for _, x in bon)
    assert (len(a), len(d)) == (181, 119) and r30.khoa(d) == r30.khoa(m5.ban_m5(T))
    assert not set(r30.khoa(c)) - set(r30.khoa(a)) and not set(r30.khoa(d)) - set(r30.khoa(b))
    assert not b.tu_xn.any() and c.pb[c.nhom5 == 'thuan_ct'].all() and a.no_pb[a.nhom5 == 'thuan_ct'].any()
    ue = dict(r30.muc_hieu_ung(K, bon))
    n = [len(x) for x in ue.values()]
    assert len(a) - n[0] + n[1] == len(b) and len(a) - n[2] == len(c) and n[4] == 130 and n[4] - n[5] + n[6] == 119
    giu = r30.mot_lenh(d); g = d[giu]
    assert (g.i_fill.values[1:] > g.i_exit_p.values[:-1]).all() and giu.sum() == 109
    for w in d[~giu].itertuples():                                             # lệnh bị bỏ nào cũng đang có một lệnh khác được giữ
        assert ((g.i_fill <= w.i_fill) & (g.i_exit_p >= w.i_fill)).any()
    X = r30.theo_thang(K.D, d)
    assert X.n.sum() == len(d) and X.cham_tp.sum() == (d.res_p == 1).sum() and X.R_tong.sum() == pytest.approx(d.R_p.sum())


@need_cache
def test_that_lat_cat_phu_kin(K):
    A = m5.ban_m5(K.T)
    for ten, kin, ds in r30.muc_lat_cat(K, A):
        tong = np.sum([np.asarray(q, int) for _, q in ds], axis=0)
        assert (tong == 1).all() if kin else (tong >= 1).all(), ten
    # cờ "đã bị chạm" kiểm lại bằng nến M1: từ nến M1 đầu tiên sau nến M5 có bóng trap tới nến M1 cuối của nến xác nhận
    cham = r30.sl_da_cham(K, A)
    for w, co in zip(A.itertuples(), cham):
        if w.is_trap and w.sl_src == 't':
            s = slice(int(K.D5.b[w.k0_TRAPB]) + 1, int(w.i_sig) + 1)
            assert co == ((K.D.l[s].min() <= w.sl) if w.side > 0 else (K.D.h[s].max() >= w.sl))
        else:
            assert not co
    assert 0 < cham.sum() < len(A)


@need_cache
def test_that_tran_sl_va_thang(K):
    """Nhóm mà trần stop-loss loại = lệnh chỉ có khi bỏ trần; bảng theo tháng cộng lại đủ số phiên và số lệnh; mốc biên độ của hai khung hiếm ngang nhau;
    lát cắt khoảng cách nến trap → nến xác nhận đúng số đã ghi trong SPEC-M5.md."""
    A = m5.ban_m5(K.T)
    T0, bo, q = r30.muc_tran_sl(K)
    assert (len(T0), len(bo), int(q.sum())) == (288, 169, 162) and len(T0) - len(bo) == len(A) == 119
    assert set(r30.khoa(A)) <= set(r30.khoa(T0)) and set(r30.khoa(T0[q])) <= set(r30.khoa(bo)) and not set(r30.khoa(bo)) & set(r30.khoa(A))
    assert A.s.max() < m5.S_CAP5 <= T0.s[q].min() and np.median(T0.s) == 32.5 and (bo.s0 >= m5.S_CAP5).sum() >= len(bo) - 1
    X = r30.bang_thang(K, A, T0)
    assert X.columns.tolist() == ['thang', 'phien', 'nen_m5_tv', 'bo_tran', 'n', 'cham_tp', 'wr_lo', 'R_lo', 'R_tong']
    assert X.phien.sum() == K.B.days and X.bo_tran.sum() == len(T0) and X.n.sum() == len(A) and (X.n <= X.bo_tran).all() and (X.nen_m5_tv > 0).all()
    assert X.thang.tolist() == ['06/2026', '07/2026', '08/2026', '09/2026', '10/2026'] and X.n.tolist() == [9, 7, 57, 26, 20]
    assert X.nen_m5_tv.idxmax() == 0 and X.bo_tran.tolist()[0] >= 4 * X.n.tolist()[0]          # tháng 6 nến rộng nhất, trần loại phần lớn setup của tháng
    Y = r30.muc_du_lieu(K)
    assert (Y['M1']['ar_moc'], Y['M5']['ar_moc']) == (30, 64) and abs(Y['M1']['ar_hiem'] - Y['M5']['ar_hiem']) < .5 and 2 < Y['M5']['ar_hiem'] < 4
    assert Y['M5']['ar_30'] > 5 * Y['M5']['ar_hiem'] and Y['M5']['rong_tv'] > Y['M1']['rong_tv'] > 0
    kc = next(ds for ten, _, ds in r30.muc_lat_cat(K, A) if 'bóng trap mấy nến' in ten)
    assert [int(x.sum()) for _, x in kc] == [58, 28, 17, 16]


@need_cache
def test_that_do_nhay(K):
    """Mọi dòng có ← (giá trị đang dùng) và dòng tu_dot trùng đúng sổ M5; đo xong m5.K_T trở lại như cũ."""
    X = r30.muc_do_nhay(K)
    so = r30.khoa(m5.ban_m5(K.T))
    dung = [T for ten, T in X if '←' in ten or 'tu_dot' in ten]
    assert len(dung) == 7 and all(r30.khoa(T) == so for T in dung) and len(X) == 26 and m5.K_T == 3.0
    n = {ten: len(T) for ten, T in X}
    assert n['stop-loss tối đa 20'] < n['stop-loss tối đa 25'] < 119 < n['stop-loss tối đa 40'] < n['stop-loss tối đa 50'] < n['stop-loss tối đa bỏ']
    assert len(so) == 119 and n['rời zone: 1 nến M1 đóng xa'] == 130


@need_cache
def test_that_doi_chieu_nhan_xet(K):
    ds = r30.muc_doi_chieu(K)
    assert [sum(x >= 0 for x in kq) for *_, kq in ds] == [6, 6, 0, 0]
    _, S, kq = ds[0]
    for (s, sd, _), x in zip(r30.CA, kq):
        if x >= 0:
            lech = K.D5.t[S.i_sig[x]] - (K.D.t[r27.nen(K.D, s)] // 300 * 300)
            assert S.side[x] == sd and lech in (0, 300) and S.s0[x] >= 30
    R, bo, ti_le = r30.muc_rau(K)
    assert len(R) == 20 and (R.rau_tren_bien_do < .25).sum() == 5 and len(bo) == 6 and 0 < ti_le < 30


@need_cache
def test_file_da_ghi_la_ket_qua_cua_ma_hien_tai(K):
    """out/m5_do.txt phải đúng từng chữ với r30.bao_cao()."""
    with open(r30.FILE, encoding='utf-8') as f:
        cu = f.read()
    moi = r30.bao_cao(K) + '\n'
    if moi != cu:
        a, b = cu.split('\n'), moi.split('\n')
        khac = [i for i, (x, y) in enumerate(zip(a, b)) if x != y][:3]
        pytest.fail(f'out/m5_do.txt đã cũ: {len(a)} dòng so với {len(b)} dòng; dòng lệch đầu tiên {khac}: ' + ' | '.join(f'{a[i]!r} → {b[i]!r}' for i in khac[:1]))
    so = lambda ten: re.search(re.escape(ten) + r'\s+(\d+)\s+[\d.]+\s+[\d.]+\s+([\d.]+)\s+[\d.]+\s+(-?[\d.]+)\s', cu).groups()      # n, tỉ lệ thắng, R mỗi lệnh
    assert so('(d) cả hai = SỔ M5') == ('119', '0.387', '0.165') and so('(a) bê nguyên bản 8 lên M5') == ('181', '0.315', '-0.063')
    assert so('Phá range rồi retest')[0] == '42' and 'nan' not in cu.lower()
    assert all(f'\n{k}. ' in cu for k in range(1, 9)) and 'còn chứa 0' in cu and 'KHÔNG PHẢI LUẬT' in cu and 'chưa có gì ở đây là kiểm định' in cu
    assert 'GC' not in cu and 'lợi thế' not in cu
    ngay = re.findall(r'\b(\d\d)/(\d\d)/2026', cu.split('\n8. GHI CHÚ')[0])
    assert max((m, d) for d, m in ngay) == ('10', '16') and '11/2026' not in cu.split('\n8. GHI CHÚ')[0]
