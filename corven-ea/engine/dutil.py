# -*- coding: utf-8 -*-
"""Tiện ích dữ liệu của phần B: cắt lát, soi gương, dựng dữ liệu tay (phục vụ test và kiểm tra không nhìn trước)."""
import copy
from types import SimpleNamespace
import numpy as np

M1_KEYS = ('t', 'o', 'h', 'l', 'c', 'v', 'bid', 'ask', 'delta', 'seg', 'sess', 'week', 'rth')


def slice_data(D, a, b):
    """Lát nến M1 [a, b) của D, CSR mức giá cắt khớp. Chỉ số trong lát = chỉ số gốc − a.
    `sess` giữ nguyên số hiệu nên các mảng theo phiên s_date, s_U, s_seg vẫn tra được; `s_a`, `s_b` bị gỡ
    vì chỉ đúng với dữ liệu gốc; m5_* / m30_* cũng gỡ (chứa nến ngoài lát)."""
    E = copy.copy(D)
    for k in M1_KEYS:
        if hasattr(D, k):
            setattr(E, k, getattr(D, k)[a:b].copy())
    p0, p1 = D.lv_ptr[a], D.lv_ptr[b]
    E.lv_ptr = (D.lv_ptr[a:b + 1] - p0).copy()
    for k in ('lv_tick', 'lv_bid', 'lv_ask'):
        setattr(E, k, getattr(D, k)[p0:p1].copy())
    E.n = b - a
    for k in list(vars(E)):
        if k in ('s_a', 's_b') or k.startswith('m5_') or k.startswith('m30_'):
            delattr(E, k)
    return E


def mirror_data(D, C):
    """Ảnh gương giá: tick' = C − tick, bid <-> ask. C + 1 phải chia hết cho mọi row_ticks đang dùng
    để ranh giới hàng footprint cũng soi gương đúng."""
    E = copy.copy(D)
    f = lambda x: (C - np.rint(x * D.tpp)) / D.tpp
    E.o, E.c, E.h, E.l = f(D.o), f(D.c), f(D.l), f(D.h)
    E.bid, E.ask, E.delta = D.ask.copy(), D.bid.copy(), -D.delta
    row = np.repeat(np.arange(D.n), np.diff(D.lv_ptr))
    order = np.lexsort((-D.lv_tick.astype(np.int64), row))
    E.lv_tick = (C - D.lv_tick[order].astype(np.int64)).astype(D.lv_tick.dtype)
    E.lv_bid, E.lv_ask = D.lv_ask[order].copy(), D.lv_bid[order].copy()
    return E


def make_data(bars, tpp=1, sess=None, t=None, sym='GC'):
    """Dựng D tối thiểu từ danh sách nến M1 viết tay.
    bars: mỗi phần tử (o, h, l, c) hoặc (o, h, l, c, {tick: (bid, ask)}); không có mức giá ⇒ đặt (1, 1) tại c."""
    n = len(bars)
    P = np.array([b[:4] for b in bars], float)
    ptr, tk, bi, ak = [0], [], [], []
    for b in bars:
        lv = b[4] if len(b) > 4 else {int(round(b[3] * tpp)): (1, 1)}
        for x in sorted(lv):
            tk.append(x), bi.append(lv[x][0]), ak.append(lv[x][1])
        ptr.append(len(tk))
    D = SimpleNamespace(n=n, tpp=tpp, tick=1.0 / tpp, sym=sym, o=P[:, 0], h=P[:, 1], l=P[:, 2], c=P[:, 3])
    D.t = np.arange(n, dtype=np.int64) * 60 if t is None else np.asarray(t, np.int64)
    D.sess = np.zeros(n, np.int32) if sess is None else np.asarray(sess, np.int32)
    D.lv_ptr, D.lv_tick = np.array(ptr, np.int64), np.array(tk, np.int32)
    D.lv_bid, D.lv_ask = np.array(bi, np.float32), np.array(ak, np.float32)
    row = np.repeat(np.arange(n), np.diff(D.lv_ptr))
    D.bid = np.bincount(row, weights=D.lv_bid, minlength=n)
    D.ask = np.bincount(row, weights=D.lv_ask, minlength=n)
    D.v, D.delta = D.bid + D.ask, D.ask - D.bid
    S = int(D.sess.max()) + 1
    D.s_date = np.array(['2025-01-%02d' % (s + 1) for s in range(S)])
    D.s_seg, D.s_U = np.zeros(S, np.int16), np.ones(S)
    return D
