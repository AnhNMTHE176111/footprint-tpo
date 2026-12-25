# -*- coding: utf-8 -*-
"""Footprint theo nến khung lớn (SPEC B1–B2).

build()    : gộp mức giá M1 thành hàng `row = floor(tick / row_ticks)`, dạng CSR tăng dần theo giá.
features() : số đo mỗi nến, cộng mất cân bằng chéo buy/sell.
Hàng chỉ tồn tại khi có khối lượng (bid + ask > 0). Giá của hàng r: từ tick r·row_ticks tới (r+1)·row_ticks − 1.
"""
import numpy as np
from numba import njit
import data

ROW_TICKS = {'GC': {1: 2, 3: 5, 5: 5, 15: 10}, 'NQ': {1: 8, 3: 16, 5: 16, 15: 32}}
IMB_RATIO, IMB_MIN = 3.0, 5.0


def default_row_ticks(sym, minutes):
    """Số tick mỗi hàng. M1/M5/M15 theo SPEC; M3 dùng như M5 (không loại tín hiệu nào cần footprint M3)."""
    return ROW_TICKS[sym][int(minutes)]


@njit(cache=True)
def _build(a, b, lv_ptr, lv_tick, lv_bid, lv_ask, rt):
    m = len(a)
    r0 = np.empty(m, np.int64)
    tot, wmax = 0, 0
    for k in range(m):
        lo, hi = 1 << 60, -(1 << 60)
        for i in range(a[k], b[k] + 1):
            s, e = lv_ptr[i], lv_ptr[i + 1]
            if e > s:                                     # mức giá đã xếp tăng dần trong từng nến M1
                lo = min(lo, np.int64(lv_tick[s]) // rt)
                hi = max(hi, np.int64(lv_tick[e - 1]) // rt)
        r0[k] = lo
        w = hi - lo + 1 if hi >= lo else 0
        tot += w
        wmax = max(wmax, w)
    ptr = np.zeros(m + 1, np.int64)
    row = np.empty(tot, np.int64)
    bid, ask = np.empty(tot), np.empty(tot)
    bb, aa = np.zeros(wmax), np.zeros(wmax)
    p = 0
    for k in range(m):
        w = 0
        for x in range(lv_ptr[a[k]], lv_ptr[b[k] + 1]):
            r = np.int64(lv_tick[x]) // rt - r0[k]
            bb[r] += lv_bid[x]
            aa[r] += lv_ask[x]
            w = max(w, r + 1)
        for r in range(w):
            if bb[r] + aa[r] > 0:
                row[p], bid[p], ask[p] = r0[k] + r, bb[r], aa[r]
                p += 1
            bb[r] = 0.0
            aa[r] = 0.0
        ptr[k + 1] = p
    return ptr, row[:p].copy(), bid[:p].copy(), ask[:p].copy()


def build(D, minutes, row_ticks=None):
    """-> dict: ptr (m+1), row, bid, ask (CSR theo nến khung `minutes`), bars = tfbars, row_ticks, tpp, minutes."""
    rt = default_row_ticks(D.sym, minutes) if row_ticks is None else int(row_ticks)
    T = data.tfbars(D, minutes)
    ptr, row, bid, ask = _build(T['a'], T['b'], D.lv_ptr, D.lv_tick, D.lv_bid, D.lv_ask, rt)
    return dict(ptr=ptr, row=row, bid=bid, ask=ask, bars=T, row_ticks=rt, tpp=D.tpp, minutes=int(minutes))


FEATS = ('nrows', 'delta', 'poc_row', 'poc_pos', 'poc_bid', 'poc_ask', 'top_bid', 'top_ask', 'bot_bid', 'bot_ask',
         'nB', 'nS', 'stkB', 'stkS', 'rB0', 'rB1', 'rS0', 'rS1', 'bidBot2', 'askTop2', 'mean_bid_row', 'mean_ask_row',
         'askTop3mean', 'bidBot3mean', 'bot_row', 'top_row', 'vol_ba')
INT_FEATS = ('nrows', 'poc_row', 'nB', 'nS', 'stkB', 'stkS', 'rB0', 'rB1', 'rS0', 'rS1', 'bot_row', 'top_row')


@njit(cache=True)
def _features(ptr, row, bid, ask, ratio, vmin):
    m = len(ptr) - 1
    F = np.zeros((27, m))
    for k in range(m):
        s, e = ptr[k], ptr[k + 1]
        nr = e - s
        F[0, k] = nr
        if nr == 0:
            continue
        sb = sa = 0.0
        mid2 = row[s] + row[e - 1]                         # 2 × hàng giữa nến
        x0 = s
        for x in range(s, e):
            sb += bid[x]
            sa += ask[x]
            if x == s:
                continue
            # POC: khối lượng lớn nhất; hoà ⇒ hàng gần giữa nến hơn; vẫn hoà ⇒ hàng lệch bên hơn (đối xứng gương)
            v, v0 = bid[x] + ask[x], bid[x0] + ask[x0]
            if v > v0:
                x0 = x
            elif v == v0:
                d, d0 = abs(2 * row[x] - mid2), abs(2 * row[x0] - mid2)
                if d < d0 or (d == d0 and abs(ask[x] - bid[x]) > abs(ask[x0] - bid[x0])):
                    x0 = x
        F[1, k] = sa - sb
        F[2, k] = row[x0]
        F[3, k] = (row[x0] - row[s]) / (row[e - 1] - row[s]) if nr > 1 else 0.5
        F[4, k], F[5, k] = bid[x0], ask[x0]
        F[6, k], F[7, k] = bid[e - 1], ask[e - 1]
        F[8, k], F[9, k] = bid[s], ask[s]
        # mất cân bằng chéo + chuỗi dài nhất. Chuỗi bằng nhau: buy lấy chuỗi cao hơn, sell lấy chuỗi thấp hơn
        run = 0
        for x in range(s, e):
            below = bid[x - 1] if x > s and row[x - 1] == row[x] - 1 else 0.0
            if ask[x] >= vmin and ask[x] >= ratio * below:
                F[10, k] += 1
                run = run + 1 if run > 0 and row[x - 1] == row[x] - 1 else 1
                if run >= F[12, k]:
                    F[12, k], F[14, k], F[15, k] = run, row[x] - run + 1, row[x]
            else:
                run = 0
        run = 0
        for x in range(e - 1, s - 1, -1):
            above = ask[x + 1] if x < e - 1 and row[x + 1] == row[x] + 1 else 0.0
            if bid[x] >= vmin and bid[x] >= ratio * above:
                F[11, k] += 1
                run = run + 1 if run > 0 and row[x + 1] == row[x] + 1 else 1
                if run >= F[13, k]:
                    F[13, k], F[16, k], F[17, k] = run, row[x], row[x] + run - 1
            else:
                run = 0
        for x in range(s, min(e, s + 2)):
            F[18, k] += bid[x]
        for x in range(max(s, e - 2), e):
            F[19, k] += ask[x]
        F[20, k], F[21, k] = sb / nr, sa / nr
        q = min(3, nr)
        for x in range(q):
            F[22, k] += ask[e - 1 - x] / q
            F[23, k] += bid[s + x] / q
        F[24, k], F[25, k] = row[s], row[e - 1]
        F[26, k] = sa + sb
    return F


def features(B):
    """B = build(...). -> dict mảng theo nến khung (SPEC B2).
    `vol` = khối lượng nến (D.v, gồm cả phần không rõ bên của GC); `vol_ba` = tổng bid + ask trên footprint.
    `stkB_lo/hi`, `stkS_lo/hi` là giá tick thấp nhất / cao nhất của chuỗi (NaN nếu không có chuỗi);
    rB0..rB1, rS0..rS1 = chỉ số hàng của chuỗi (chỉ có nghĩa khi stk > 0)."""
    A = _features(B['ptr'], B['row'], B['bid'], B['ask'], IMB_RATIO, IMB_MIN)
    F = {k: (A[j].astype(np.int64) if k in INT_FEATS else A[j]) for j, k in enumerate(FEATS)}
    F['vol'] = B['bars']['v'].astype(float)
    rt, tpp = B['row_ticks'], B['tpp']
    for s in 'BS':
        no = F['stk' + s] == 0
        lo, hi = F['r%s0' % s] * rt / tpp, ((F['r%s1' % s] + 1) * rt - 1) / tpp
        lo[no], hi[no] = np.nan, np.nan
        F['stk%s_lo' % s], F['stk%s_hi' % s] = lo, hi
    return F
