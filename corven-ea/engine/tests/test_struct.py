# -*- coding: utf-8 -*-
"""Test cấu trúc giá (SPEC A3.2). Module tên structure.py (xem docstring của nó: struct.py che module chuẩn)."""
import os, sys, types
import numpy as np
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import structure as st   # noqa: E402


def bars(rows):
    return [np.array(x, float) for x in zip(*rows)]


# size = 2. (o, h, l, c)
HAND = [
    (10, 11, 9, 10.5),     # 0
    (10.5, 12, 10, 11.5),  # 1
    (11.5, 15, 11, 14),    # 2  đỉnh 15 (xác nhận ở nến 4)
    (14, 14.5, 12, 12.5),  # 3  nến giảm
    (12.5, 13, 10, 10.5),  # 4  nến giảm
    (10.5, 11, 8, 10.8),   # 5  đáy 8 (xác nhận ở nến 7), nến tăng, l nhỏ nhất
    (10.8, 13, 10.5, 12.8),  # 6
    (12.8, 14.8, 12.5, 14.5),  # 7
    (14.5, 16, 14, 15.5),  # 8  đóng cửa 15,5 > 15: BOS lên. m = 5, q = 4 -> vùng [8, 13]
    (15.5, 15.6, 12, 12.2),  # 9
    (12.2, 12.3, 7.5, 8.0),  # 10 đóng cửa đúng 8,0: chưa thủng đáy 8, vùng chưa chết; đỉnh 16 (nến 8) xác nhận
    (8.0, 8.5, 7, 7.5),    # 11 đóng cửa 7,5 < 8: CHoCH xuống + vùng cầu chết
]


def test_hand_built():
    r = st.structure(*bars(HAND), 2)
    assert np.isnan(r['sw_hi'][3]) and r['sw_hi'][4] == 15 and r['sw_hi_bar'][4] == 2
    # nến 0 có đáy 9 thấp hơn hai nến sau: là đáy đầu tiên, xác nhận ở nến 2
    assert np.isnan(r['sw_lo'][1]) and r['sw_lo'][2] == 9 and r['sw_lo'][6] == 9 and r['sw_lo'][7] == 8 and r['sw_lo_bar'][7] == 5
    assert r['sw_hi'][9] == 15 and r['sw_hi'][10] == 16 and r['sw_hi_bar'][10] == 8
    assert list(r['j']) == [8, 11]
    assert list(r['dir']) == [1, -1]
    assert list(r['kind']) == [st.BOS, st.CHOCH]
    assert list(r['level']) == [15, 8]
    assert list(r['trend']) == [0] * 8 + [1] * 3 + [-1]
    assert (r['ob_lo'][0], r['ob_hi'][0], r['origin'][0], r['j_dead'][0]) == (8, 13, 8, 11)
    # phá xuống: đáy ở nến 5, h lớn nhất trong [5, 11] là nến 8 (tăng) -> q = m = 8, vùng [14, 16]
    assert (r['ob_lo'][1], r['ob_hi'][1], r['origin'][1], r['j_dead'][1]) == (14, 16, 16, -1)


def test_mirror():
    """Lật giá: mọi thứ phải đối xứng."""
    o, h, l, c = bars(HAND)
    a, b = st.structure(o, h, l, c, 2), st.structure(-o, -l, -h, -c, 2)
    np.testing.assert_array_equal(a['trend'], -b['trend'])
    np.testing.assert_array_equal(a['j'], b['j']); np.testing.assert_array_equal(a['kind'], b['kind'])
    np.testing.assert_array_equal(a['ob_lo'], -b['ob_hi']); np.testing.assert_array_equal(a['ob_hi'], -b['ob_lo'])
    np.testing.assert_array_equal(a['j_dead'], b['j_dead'])


@pytest.mark.parametrize('size', [1, 2, 5, 20])
@pytest.mark.parametrize('seed', range(6))
def test_numba_equals_python(size, seed):
    """Bước giá thô (nhiều giá trùng) để thử cả các ca bằng nhau."""
    g = np.random.default_rng(seed)
    n = 1500
    c = 100 + np.cumsum(g.integers(-3, 4, n)).astype(float)
    o = np.r_[100, c[:-1]] + g.integers(-1, 2, n)
    h = np.maximum(o, c) + g.integers(0, 3, n); l = np.minimum(o, c) - g.integers(0, 3, n)
    a, b = st.structure(o, h, l, c, size), st.structure_py(o, h, l, c, size)
    assert len(a['j']) > 5
    for k in st.KEYS:
        np.testing.assert_array_equal(a[k], b[k], err_msg=k)


def test_short_input():
    for n in (1, 3):
        r = st.structure(*bars(HAND[:n]), 5)
        assert len(r['trend']) == n and len(r['j']) == 0


def fake(rows, seg=None, missing=()):
    """Data giả: mỗi hàng một nến M1, bỏ các phút trong `missing`."""
    keep = np.array([i for i in range(len(rows)) if i not in missing])
    o, h, l, c = (x[keep] for x in bars(rows))
    n = len(o); z = np.zeros(n, np.int32)
    s = z if seg is None else np.asarray(seg, np.int32)[keep]
    return types.SimpleNamespace(t=keep * 60 + 6000 + s * 86400 * 10, n=n, o=o, h=h, l=l, c=c, v=np.ones(n),
                                 delta=np.zeros(n), sess=s, seg=s)


def test_build_avail_and_dead():
    """Mỗi giá trị của HAND kéo dài 5 phút phẳng ở nến M1 cuối -> nến M5 giống HAND; i_avail = nến M1 thứ 5."""
    rows = []
    for (o, h, l, c) in HAND:
        rows += [(o, h, l, c)] + [(c, c, c, c)] * 4
    s = st.build(fake(rows), 5, 2)
    assert list(s['breaks']['i_avail']) == [8 * 5 + 4, 11 * 5 + 4]
    assert list(s['obs']['i_dead']) == [59, 60]
    assert list(s['breaks']['ob_id']) == list(s['obs']['id'])
    # thiếu phút cuối của nến phá cấu trúc: chỉ biết ở nến M1 kế tiếp (chỉ số sau khi bỏ một nến là 44)
    s = st.build(fake(rows, missing=(44,)), 5, 2)
    assert s['breaks']['i_avail'][0] == 44
    # thiếu phút cuối dữ liệu: lần phá cuối chưa bao giờ biết -> không có trong bảng, vùng chưa chết
    s = st.build(fake(rows, missing=(59,)), 5, 2)
    assert len(s['breaks']) == 1 and s['obs']['i_dead'][0] == 59


def test_segment_reset():
    rows = HAND[:9] + HAND
    s = st.build(fake(rows, seg=[0] * 9 + [1] * 12), 1, 2)
    assert list(s['breaks']['j']) == [8, 17, 20]
    assert list(s['obs']['i_dead']) == [9, 20, 21]      # vùng của segment 0 chết ở nến đầu segment 1
    assert s['trend'][8] == 1 and s['trend'][9] == 0 and np.isnan(s['sw_hi'][9])
