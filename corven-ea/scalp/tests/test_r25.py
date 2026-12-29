# -*- coding: utf-8 -*-
"""Test r25_zone_dao_chieu.py: nhãn đảo chiều tại zone và cách chấm. Dữ liệu thật chỉ xét giai đoạn học."""
import numpy as np
import pandas as pd
import pytest

import bc
import r25_zone_dao_chieu as r25
import v6
from test_trap import need_cache


def P_(l, h=None, sess=None):
    l = np.asarray(l, float)
    return dict(l=l, h=l + 5 if h is None else np.asarray(h, float), sess=np.zeros(len(l), np.int64) if sess is None else np.asarray(sess))


def S_(side, k0, sig, den='tren', tai=True, gan=True):
    return pd.DataFrame(dict(side=[side], i_k0=[k0], i_sig=[sig], at_zone=[tai], z_gan=[gan], z_den=[den]))


def test_cuc_tri_moi():
    l = np.r_[np.full(25, 100.0), 99, 101]
    assert r25.cuc_tri_moi(P_(l), S_(1, 25, 26)).tolist() == [True]                     # cụm 25 .. 26 có đáy 99 < 100
    assert r25.cuc_tri_moi(P_(l), S_(1, 26, 26)).tolist() == [False]                    # cụm chỉ gồm nến 26: đáy 101, nến 25 thấp hơn
    assert r25.cuc_tri_moi(P_(np.r_[98.0, np.full(24, 100.0), 99, 101]), S_(1, 25, 26)).tolist() == [True]       # đáy 98 ở nến 0 nằm ngoài 20 nến trước cụm (cửa sổ 5 .. 24)
    l2 = np.r_[np.full(4, 100.0), 98, np.full(20, 100.0), 99, 101]
    assert r25.cuc_tri_moi(P_(l2), S_(1, 25, 26)).tolist() == [True]                    # nến 4 (đáy 98) cách cụm 21 nến: ngoài cửa sổ 5 .. 24
    assert r25.cuc_tri_moi(P_(l2), S_(1, 24, 26)).tolist() == [False]                   # cửa sổ 4 .. 23 có đáy 98
    assert r25.cuc_tri_moi(P_(l, sess=np.r_[np.zeros(25), 1, 1]), S_(1, 25, 26)).tolist() == [False]              # không có nến nào trước cụm trong cùng phiên
    h = np.r_[np.full(25, 100.0), 101, 99]
    assert r25.cuc_tri_moi(P_(h - 5, h), S_(-1, 25, 26)).tolist() == [True]
    assert r25.cuc_tri_moi(P_(l), S_(1, 27, 26)).tolist() == [False]                    # i_k0 > i_sig: coi như cụm một nến


@pytest.mark.parametrize('side, den, moi, tai, gan, kq', [(1, 'tren', True, True, True, 'chuẩn'), (1, 'tren', False, True, True, 'rộng'), (1, 'duoi', True, True, True, 'đi tiếp'),
                                                          (-1, 'duoi', True, True, True, 'chuẩn'), (-1, 'tren', True, True, True, 'đi tiếp'), (1, 'trong', True, True, True, 'trong zone'),
                                                          (1, 'tren', True, False, True, ''), (1, 'tren', True, True, False, '')])
def test_nhan(side, den, moi, tai, gan, kq):
    x = np.r_[np.full(25, 100.0), 99 if moi else 100.5, 101]
    P = P_(x) if side > 0 else P_(195 - x, 200 - x)
    assert r25.nhan(P, S_(side, 25, 26, den, tai, gan)).dc.tolist() == [kq]


@need_cache
def test_that(real=None):
    B = r25.rt.base()
    S, T = v6.bang_review(B.D, B.P, B.m, bc.Nguon(B.D))
    X = r25.nhan(B.P, S)
    assert ((X.dc != '') == (S.at_zone & S.z_gan)).all() and set(X.dc) == {'', 'chuẩn', 'rộng', 'đi tiếp', 'trong zone'}
    T2 = r25.cham(B.D, X, 2.0)                                                        # cùng cách chấm với trang review
    pd.testing.assert_frame_equal(T2[T.columns], T)
    T3 = r25.cham(B.D, X, 3.0)
    assert list(zip(T3.i_sig, T3.side)) == list(zip(T.i_sig, T.side)) and (T3.res_p == 1).sum() < (T.res_p == 1).sum()
    w = T3[T3.res_p == 1]
    assert (w.pnl_p >= 3 * w.s - 1e-9).all() and np.isclose(w.pnl_p, 3 * w.s).mean() > .99 and (T3.res_p[(T.res_p == 2).values] == 2).all()      # thắng = chạm đích 3 lần stop-loss (nhảy giá qua đích thì khớp tốt hơn); thua ở 1:2 thì cũng thua ở 1:3
