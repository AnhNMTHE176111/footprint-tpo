# -*- coding: utf-8 -*-
"""Cắt một lát nến M1 [a, b) của Data thành đối tượng con độc lập (cho test không nhìn trước)."""
import numpy as np

import data  # noqa: F401  (đặt sẵn sys.path cho lib của vm5)

_BAR = ('t', 'o', 'h', 'l', 'c', 'v', 'bid', 'ask', 'delta', 'seg', 'rth')


class Slice:
    """Có cùng thuộc tính như Data của vm5 lib (trừ các mảng nêu ở slice_data)."""

    def __getitem__(self, k):
        return getattr(self, k)


def slice_data(D, a, b):
    """Đánh số lại sess / week từ 0, cắt lại lv_* và s_*. s_U, s_date, s_seg giữ nguyên giá trị của phiên gốc
    (s_U chỉ dựa trên các phiên trước). KHÔNG mang theo m5_*, m30_*, s_thin (s_thin dùng trung vị cả segment = nhìn trước)."""
    X = Slice()
    X.sym, X.tick, X.tpp, X.row_ticks, X.meta, X.n = D.sym, D.tick, D.tpp, D.row_ticks, D.meta, b - a
    for k in _BAR:
        setattr(X, k, D[k][a:b].copy())
    s0, s1 = int(D.sess[a]), int(D.sess[b - 1])
    X.sess = D.sess[a:b] - D.sess[a]
    X.week = D.week[a:b] - D.week[a]
    p0, p1 = D.lv_ptr[a], D.lv_ptr[b]
    X.lv_ptr = D.lv_ptr[a:b + 1] - p0
    for k in ('lv_tick', 'lv_bid', 'lv_ask'):
        setattr(X, k, D[k][p0:p1].copy())
    X.S = s1 - s0 + 1
    X.s_a = np.maximum(D.s_a[s0:s1 + 1], a) - a
    X.s_b = np.minimum(D.s_b[s0:s1 + 1], b - 1) - a
    X.s_nbar = X.s_b - X.s_a + 1
    X.s_vol = np.add.reduceat(X.v, X.s_a)
    for k in ('s_date', 's_U', 's_seg'):
        setattr(X, k, D[k][s0:s1 + 1].copy())
    X.s_week = X.week[X.s_a]
    return X
