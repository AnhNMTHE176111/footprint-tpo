# -*- coding: utf-8 -*-
"""Test r24_phan_ky_rau.py: tìm đỉnh, phân kỳ, cách chấm, nến CVD. Dữ liệu thật chỉ xét giai đoạn học."""
import types

import numpy as np
import pytest

import r24_phan_ky_rau as r24
import v6
from test_trap import need_cache

Z = lambda n: np.zeros(n, np.int64)


def test_dinh():
    x = np.r_[np.arange(10.0), 20, 5, 5, np.arange(10.0), 20, 21, 5]
    assert r24.dinh(x, Z(len(x)), 10, 2).tolist() == [10]                  # đỉnh thứ hai bị nến bên phải vượt; nến 21 thiếu 2 nến bên phải
    s = Z(len(x)); s[12:] = 1
    assert r24.dinh(x, s, 10, 2).tolist() == []                            # 2 nến bên phải thuộc phiên khác
    assert r24.dinh(np.r_[np.arange(10.0), 9, 1, 1], Z(13), 10, 2).tolist() == []          # bằng nến bên trái: không "vượt hẳn"


@pytest.mark.parametrize('gap, x2, y2, kq', [(5, 11, 4, True), (5, 11, 5, False), (5, 10, 4, False), (2, 11, 4, False), (61, 11, 4, False), (60, 11, 4, True)])
def test_phan_ky(gap, x2, y2, kq):
    n = 80
    x, y = np.zeros(n), np.zeros(n)
    x[[10, 10 + gap]], y[[10, 10 + gap]] = (10, x2), (5, y2)
    assert (r24.phan_ky(x, y, Z(n), np.array([10, 10 + gap])).tolist() == [10 + gap]) == kq
    s = Z(n); s[10 + gap:] = 1
    assert r24.phan_ky(x, y, s, np.array([10, 10 + gap])).tolist() == []    # hai đỉnh khác phiên


@pytest.mark.parametrize('g', [1, -1])
def test_cham(g):
    """Vào 100, biên độ 2. Sell (g = +1): đúng khi xuống 98 (hoặc 96 với đích gấp đôi) trước khi lên 102."""
    f = lambda h, l, rr=1.0: int(r24.cham(*((np.array(h, float), np.array(l, float)) if g > 0 else (200 - np.array(l, float), 200 - np.array(h, float))),
                                          Z(len(h)), np.array([1]), np.array([100.0]), np.array([2.0]), g, rr)[0])
    assert f([100, 101, 101], [100, 99, 98]) == 1
    assert f([100, 101, 102], [100, 99, 99]) == 2
    assert f([100, 102, 101], [100, 98, 98]) == 2                          # một nến chạm cả hai mốc: tính là sai
    assert f([100, 101, 101], [100, 99, 99]) == 0                          # hết phiên chưa chạm
    assert f([100, 101, 101], [100, 98, 97], 2.0) == 0 and f([100, 101, 101], [100, 98, 96], 2.0) == 1
    assert f([100, 90, 90], [100, 80, 80]) == 1 and f([100, 100], [100, 100]) == 0


@pytest.fixture(scope='module')
def real():
    return r24.rt.base()


@need_cache
@pytest.mark.parametrize('tf', [1, 5, 15])
def test_that_nen_cvd(real, tf):
    D, P = real.D, real.P
    X = r24.nen(D, tf)
    np.testing.assert_allclose(X['vc'], P['cvd'][X['b']])
    assert (X['vl'] <= np.minimum(X['vo'], X['vc'])).all() and (X['vh'] >= np.maximum(X['vo'], X['vc'])).all()
    k = np.flatnonzero(X['sess'][1:] == X['sess'][:-1]) + 1
    np.testing.assert_allclose(X['vo'][k], X['vc'][k - 1])
    assert (X['vo'][np.r_[True, X['sess'][1:] != X['sess'][:-1]]] == 0).all()
    if tf > 1:
        q = np.random.default_rng(0).integers(0, len(X['a']), 200)
        for a, b, hi, lo, o in zip(X['a'][q], X['b'][q], X['vh'][q], X['vl'][q], X['vo'][q]):
            assert hi == max(o, P['cvd'][a:b + 1].max()) and lo == min(o, P['cvd'][a:b + 1].min())


@need_cache
def test_that_tin_hieu(real):
    """Tín hiệu chỉ thuộc giai đoạn học; phân kỳ là tập con của các đỉnh đáy; bản râu của mục B là đúng v6.div_c và _div_state được trả lại."""
    D, m = real.D, real.m
    X = r24.nen(D, 5)
    A, C = r24.tin_hieu(D, X, m, 'R', 'R'), r24.tin_hieu(D, X, m, 'R', 'R', True)
    assert len(A) > 100 and set(zip(A.piv, A.g)) <= set(zip(C.piv, C.g)) and m[X['a'][A.piv.values + r24.RIGHT]].all()
    for w in A.sample(40, random_state=1).itertuples():
        x, y = r24.chuoi(X, 'R', w.g), r24.chuoi_cvd(X, 'R', w.g)
        p = C[(C.g == w.g) & (C.piv < w.piv)].piv.max()
        assert x[w.piv] > x[p] and y[w.piv] < y[p] and 3 <= w.piv - p <= 60 and x[w.piv] > x[w.piv - 10:w.piv].max()
    goc = v6._div_state
    a, b = r24.div_v6(real, False), r24.div_v6(real, True)
    assert v6._div_state is goc and len(a) > 300 and len(b) > 300 and set(zip(a.i_sig, a.side)) != set(zip(b.i_sig, b.side))
    assert real.m[a.i_sig.values].all() and (a.s < v6.S_CAP).all()
