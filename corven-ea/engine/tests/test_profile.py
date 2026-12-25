# -*- coding: utf-8 -*-
"""Test volume profile, vùng giá trị 70 % (SPEC A3.3)."""
import os, sys, types
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import vprofile as vp   # noqa: E402

va = lambda *x: vp.value_area(np.array(x, float), 0.70)


def test_value_area_hand():
    # tổng 100, cần 70: POC 40 → trên 20 > dưới 15 (60) → dưới 15 > trên 10 (75)
    assert va(5, 15, 40, 20, 10, 10) == (2, 1, 3)
    # hai bên bằng nhau: thêm cả hai
    assert va(10, 20, 40, 20, 10) == (2, 1, 3)
    # POC ở mép: chỉ mở một phía
    assert va(50, 10, 10, 10, 10, 10) == (0, 0, 2)
    # đúng 70 % thì dừng
    assert va(10, 70, 20) == (1, 1, 1)
    assert va(0, 0, 0) == (-1, -1, -1)
    assert va(7) == (0, 0, 0)


def test_poc_tie():
    assert va(5, 9, 1, 9, 2, 2, 2)[0] == 3      # gần giữa hơn
    assert va(9, 1, 1, 9)[0] == 0               # cách đều: hàng thấp hơn


def test_empty_edges():
    assert va(0, 0, 40, 30, 30, 0, 0) == (2, 2, 3)


def fake():
    """Hai phiên, 7 + 6 nến; tick 0,1, hàng 2 tick."""
    lv = [[(100, 5)], [(101, 5), (102, 1)], [(104, 3)], [(103, 2)], [(103, 30)],
          [(110, 500)], [(110, 1)],
          [(200, 1)], [(201, 1)], [(202, 1)], [(203, 1)], [(204, 9)], [(90, 99)]]
    ptr = np.r_[0, np.cumsum([len(x) for x in lv])]
    tk = np.array([a for x in lv for a, _ in x], np.int32); v = np.array([b for x in lv for _, b in x], np.float32)
    return types.SimpleNamespace(n=13, tick=0.1, tpp=10, row_ticks=2, lv_ptr=ptr, lv_tick=tk, lv_bid=v * 0,
                                 lv_ask=v, s_a=np.array([0, 7]), s_b=np.array([6, 12]))


def test_developing_uses_only_past():
    d = vp.developing_va(fake())
    assert np.isnan(d['poc'][:4]).all() and np.isnan(d['poc'][7:11]).all()
    # sau 5 nến: hàng 50: 10, hàng 51: 33, hàng 52: 3 (tổng 46) -> POC hàng 51 = tick 102..103, đủ 70 %
    np.testing.assert_allclose([d['poc'][4], d['val'][4], d['vah'][4]], [10.25, 10.2, 10.3])
    # nến 5 có 500 hợp đồng ở tick 110 nhưng chưa tới lần cập nhật kế tiếp
    assert d['poc'][5] == d['poc'][4] and d['poc'][6] == d['poc'][4]
    np.testing.assert_allclose(d['poc'][11], 20.45)
    assert d['poc'][12] == d['poc'][11]


def test_session_va():
    s = vp.session_va(fake())
    np.testing.assert_allclose(s['poc'], [11.05, 9.05]); np.testing.assert_allclose(s['val'], [11.0, 9.0])
    np.testing.assert_allclose(s['vah'], [11.1, 9.1])
