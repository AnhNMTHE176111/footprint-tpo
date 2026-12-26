# -*- coding: utf-8 -*-
"""Bóng (chấm đặc + vòng lệnh lớn) của MỌI nến M1, đúng như trang xem lệnh thua (ve_sl.py), có lưu đệm ngoài repo.

    Bg = bong.load(D)   # dict: dot_ptr, dot_tick, dot_side, dot_val   (chấm của nến i: dot_ptr[i] .. dot_ptr[i+1])
                        #       big_ptr, big_tick, big_side, big_val, big_thr

Cả hai loại chỉ dùng dữ liệu của nến i trở về trước (ngưỡng lấy từ các nến / các ngày trước đó).
`*_tick` là giá × 4 (số tick), chấm lấy tâm hàng 8 tick. Phía: +1 = buy chủ động (Ask), −1 = sell chủ động (Bid).
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data   # noqa: E402


def _pack(rows, n, cols):
    a = np.array(rows, float).reshape(-1, cols)
    i = a[:, 0].astype(np.int64)
    ptr = np.zeros(n + 1, np.int64)
    np.add.at(ptr, i + 1, 1)
    return np.cumsum(ptr), a


def build(D):
    import ve_sl
    off = float(D.meta['ROLL_OFFSET']); roll_t = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    ptr = D.lv_ptr.astype(np.int64); tick = D.lv_tick.astype(np.int64)
    bid, ask = D.lv_bid.astype(float), D.lv_ask.astype(float)
    sure = ve_sl.level_trades(D, off, roll_t)
    dp, d = _pack(ve_sl.dots(ptr, tick, bid, ask), D.n, 4)
    bp, b = _pack(ve_sl.big_trades(ptr, tick, bid, ask, sure), D.n, 5)
    return dict(dot_ptr=dp, dot_tick=d[:, 1] * 8 + 7.5, dot_side=d[:, 2].astype(np.int64), dot_val=d[:, 3],
                big_ptr=bp, big_tick=b[:, 1], big_side=b[:, 2].astype(np.int64), big_val=b[:, 3], big_thr=b[:, 4])


def load(D, rebuild=False):
    p = os.path.join(data.out_dir(D.sym), 'scalp_bong.npz')
    if os.path.exists(p) and not rebuild:
        z = np.load(p)
        return {k: z[k] for k in z.files}
    B = build(D)
    np.savez(p, **B)
    return B
