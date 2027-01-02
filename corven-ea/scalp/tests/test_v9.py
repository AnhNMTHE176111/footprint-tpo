# -*- coding: utf-8 -*-
"""Test v9.py (bản 9): tín hiệu giữ nguyên của bản 8, bảng lệnh của trang chỉ còn lệnh tại zone còn hiệu lực + đảo chiều, số thứ tự đánh lại từ 1.
Dữ liệu thật chỉ xét giai đoạn học."""
import os
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc9
import r27_ban7 as r27
import v8
import v9
import vung
from trap import data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace


def test_loc9():
    A = pd.DataFrame(dict(nhom=['ngoai', 'zone', 'zone_sai', 'zone', 'zone_gt'], x=[1, 2, 3, 4, 5]), index=[9, 8, 7, 6, 5])
    T = v9.loc9(A)
    assert T.x.tolist() == [2, 4] and T.index.tolist() == [0, 1] and A.index.tolist() == [9, 8, 7, 6, 5]
    assert len(v9.loc9(A.iloc[[0, 2, 4]])) == 0 and bc9.VAO9 == ('zone',)
    assert v9.prep is v8.prep and v9.trades9 is v8.trades8                                   # tín hiệu và cách chấm của bản 8, không đổi


def test_bang_review_goi_dung(monkeypatch):
    """bang_tin_hieu: tín hiệu của v8.signals8 (nhận Z của nguồn và kw), bối cảnh của bc9.context9 (nhận ctx_kw), chấm bằng v8.trades8 với cùng gio."""
    goi = []
    S0 = pd.DataFrame(dict(side=[1, -1, 1], i_k0=[3, 5, 7], i_sig=[3, 5, 7], s0=[4., 5., 6.]))
    monkeypatch.setattr(v9.v8, 'signals8', lambda D, P, m, **kw: (goi.append(('sig', sorted(kw))), S0.copy())[1])
    monkeypatch.setattr(v9.bc9, 'context9', lambda D, P, S, N=None, **kw: (goi.append(('ctx', kw)), pd.DataFrame(dict(nhom=['zone', 'ngoai', 'zone_sai']), index=S.index))[1])
    monkeypatch.setattr(v9.v6, '_moc_cam', lambda D, S, gio: (goi.append(('moc', gio)), np.array(['', '', 'x'], object))[1])
    monkeypatch.setattr(v9, 'trades9', lambda D, S, gio=True: (goi.append(('cham', gio)), S[S.moc_cam == ''].iloc[::-1])[1])
    N = NS(Z='bảng zone')
    S, A = v9.bang_tin_hieu('D', 'P', 'm', N, gio=False, ctx_kw=dict(nlt=5), kdl=0.1)
    assert goi == [('sig', ['Z', 'kdl']), ('ctx', dict(nlt=5)), ('moc', False), ('cham', False)]
    assert list(S.columns) == ['side', 'i_k0', 'i_sig', 's0', 'nhom', 'moc_cam'] and len(S) == 3 and A.index.tolist() == [0, 1] and A.nhom.tolist() == ['ngoai', 'zone']
    S2, T = v9.bang_review('D', 'P', 'm', N)
    assert T.nhom.tolist() == ['zone'] and T.index.tolist() == [0] and T.i_sig.tolist() == [3] and goi[-3:] == [('ctx', {}), ('moc', True), ('cham', True)]
    with pytest.raises(AssertionError):                                                      # cột bối cảnh trùng tên cột tín hiệu là lỗi
        monkeypatch.setattr(v9.bc9, 'context9', lambda D, P, S, N=None, **kw: pd.DataFrame(dict(side=[1, 1, 1]), index=S.index))
        v9.boi_canh('D', 'P', S0, N)


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v8.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S, A = v9.bang_tin_hieu(D, P, m, N)
    S2, T = v9.bang_review(D, P, m, N)
    S8, T8 = v8.bang_review(D, P, m, N)
    return NS(D=D, P=P, m=m, N=N, S=S, A=A, T=T, S2=S2, T8=T8.reset_index(drop=True))


@need_cache
def test_that_tin_hieu_la_cua_ban_8(real):
    """Mọi tín hiệu, giá vào, stop-loss và kết quả y như bảng của bản 8; chỉ cột bối cảnh khác."""
    A, T8 = real.A, real.T8
    assert len(A) == len(T8) == 4882 and len(real.S) == 4994
    chung = [k for k in T8.columns if k in A.columns and not k.startswith('zv_') and k not in ('nhom', 'nhom_ten')]
    assert {'i_sig', 'side', 'fill', 'sl', 's', 'res_p', 'R_p', 'ten', 'is_trap', 'tu_xn', 'is_rtz', 'moc_cam', 'dong_som'} <= set(chung)
    pd.testing.assert_frame_equal(A[chung], T8[chung])
    assert set(A.nhom) == set(bc9.NHOM9) and (np.diff(A.i_sig.values) >= 0).all()


@need_cache
def test_that_trang_chi_con_lenh_tai_zone_dao_chieu(real):
    A, T = real.A, real.T
    pd.testing.assert_frame_equal(T, A[A.nhom == 'zone'].reset_index(drop=True))
    pd.testing.assert_frame_equal(real.S2, real.S)
    assert len(T) == 479 and T.index.tolist() == list(range(479)) and (np.diff(T.i_sig.values) >= 0).all()
    assert (T.zv_id.values >= 0).all() and T.zv_dc.values.all() and not T.zv_gt.values.any() and (T.zv_den.values == T.side.values).all()
    assert (T.moc_cam.values == '').all() and ((T.s.values >= 2) & (T.s.values < 30)).all()
    n = A.nhom.value_counts()
    assert (n['zone'], n['zone_sai'], n['zone_gt'], n['ngoai']) == (479, 348, 323, 3732)


@need_cache
def test_that_lenh_699_cua_trang_ban_8_da_mat(real):
    """Ảnh người học gửi: lệnh 699 của trang bản 8 (sell, nến xác nhận 20:26 ngày 30/06) đứng ngay sau lệnh buy 698 đã được chấm đúng. Bản 9: lệnh buy
    là lệnh số 1 của trang, lệnh sell không còn; cả lệnh sell 19:30 cùng zone (cùng hướng giá đã đi tới) cũng không còn."""
    D, A, T, T8 = real.D, real.A, real.T, real.T8
    n = lambda s: r27.nen(D, '2026-' + s)
    x = np.flatnonzero((T8.i_sig.values == n('06-30 20:26')) & (T8.side.values == -1))
    assert x.tolist() == [698] and T8.nhom.values[698] == 'zone' and T8.nhom.values[697] == 'zone' and T8.side.values[697] == 1      # trang bản 8: lệnh 698 buy, 699 sell
    co = lambda X, s, sd: int(((X.i_sig.values == n(s)) & (X.side.values == sd)).sum())
    assert co(T, '06-30 20:26', -1) == 0 and co(T, '06-30 19:30', -1) == 0 and co(T, '06-30 20:25', 1) == 1
    assert T.i_sig.values[0] == n('06-30 20:25') and T.side.values[0] == 1                   # lệnh số 1 của trang bản 9
    a = A[(A.i_sig == n('06-30 20:26')) & (A.side == -1)].iloc[0]
    assert a.nhom == 'zone_sai' and a.zv_den == 1 and not a.zv_dc
