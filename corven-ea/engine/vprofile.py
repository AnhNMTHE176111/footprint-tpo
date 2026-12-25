# -*- coding: utf-8 -*-
"""Volume profile và vùng giá trị 70 % (SPEC A2), hàng = D.row_ticks tick, hàng r gồm các tick [r*rt, r*rt + rt − 1].

Quy ước giá: POC = giữa hàng POC; VAH = tick cao nhất của hàng trên cùng; VAL = tick thấp nhất của hàng dưới cùng.
Tên file là `vprofile.py` (SPEC ghi `profile.py`) để không che module chuẩn `profile` của Python.
"""
import numpy as np
from numba import njit

VA_PCT = 0.70
DEV_STEP = 5         # bản đang hình thành cập nhật mỗi 5 nến M1


@njit(cache=True)
def value_area(vol, pct=0.70):
    """Vùng giá trị của mảng khối lượng liên tục theo hàng -> (poc, thấp, cao) là chỉ số hàng; (−1, −1, −1) nếu rỗng.
    POC bằng nhau: lấy hàng gần giữa biên giá hơn, vẫn bằng thì hàng thấp hơn. Mở dần từ POC: thêm hàng kề
    lớn hơn, bằng nhau thêm cả hai, một phía hết hàng thì thêm phía kia; dừng khi đủ pct tổng."""
    a = 0; b = len(vol) - 1
    while a <= b and vol[a] <= 0: a += 1
    while b >= a and vol[b] <= 0: b -= 1
    if a > b:
        return -1, -1, -1
    tot = 0.0
    p = a
    for r in range(a, b + 1):
        tot += vol[r]
        if vol[r] > vol[p] or (vol[r] == vol[p] and abs(2 * r - a - b) < abs(2 * p - a - b)):
            p = r
    need = pct * tot * (1.0 - 1e-12)
    lo = p; hi = p; acc = vol[p]
    while acc < need and (lo > a or hi < b):
        up = vol[hi + 1] if hi < b else -1.0
        dn = vol[lo - 1] if lo > a else -1.0
        if up >= dn:
            hi += 1; acc += up
        if dn >= up:
            lo -= 1; acc += dn
    return p, lo, hi


@njit(cache=True)
def _periods(ptr, tick, vol, first, last, rt, pct):
    """Vùng giá trị cho từng khoảng nến M1 [first, last] (bao gồm) -> số hàng tuyệt đối poc, lo, hi và cờ có dữ liệu."""
    m = len(first)
    out = np.zeros((m, 3), np.int64); ok = np.zeros(m, np.bool_)
    for k in range(m):
        s = ptr[first[k]]; e = ptr[last[k] + 1]
        if e <= s:
            continue
        r0 = tick[s:e].min() // rt; r1 = tick[s:e].max() // rt
        acc = np.zeros(r1 - r0 + 1)
        for q in range(s, e):
            acc[tick[q] // rt - r0] += vol[q]
        p, lo, hi = value_area(acc, pct)
        if p >= 0:
            out[k, 0] = p + r0; out[k, 1] = lo + r0; out[k, 2] = hi + r0; ok[k] = True
    return out, ok


@njit(cache=True)
def _developing(ptr, tick, vol, s_a, s_b, n, rt, pct, step):
    """Vùng giá trị phiên đang hình thành: tính lại sau mỗi `step` nến (nến thứ step, 2*step... của phiên), giữ giữa hai lần."""
    out = np.zeros((n, 3), np.int64); ok = np.zeros(n, np.bool_)
    for k in range(len(s_a)):
        s = ptr[s_a[k]]; e = ptr[s_b[k] + 1]
        if e <= s:
            continue
        # biên cả phiên chỉ dùng để cấp phát mảng; value_area tự co về các hàng đã có khối lượng
        r0 = tick[s:e].min() // rt; r1 = tick[s:e].max() // rt
        acc = np.zeros(r1 - r0 + 1)
        cp = 0; cl = 0; ch = 0; have = False
        for i in range(s_a[k], s_b[k] + 1):
            for q in range(ptr[i], ptr[i + 1]):
                acc[tick[q] // rt - r0] += vol[q]
            if (i - s_a[k] + 1) % step == 0:
                p, lo, hi = value_area(acc, pct)
                if p >= 0:
                    cp = p + r0; cl = lo + r0; ch = hi + r0; have = True
            if have:
                out[i, 0] = cp; out[i, 1] = cl; out[i, 2] = ch; ok[i] = True
    return out, ok


def _vol(D):
    return D.lv_bid.astype(np.float64) + D.lv_ask.astype(np.float64)


def _prices(D, rows, ok):
    rt = D.row_ticks
    f = lambda x: np.where(ok, x / D.tpp, np.nan)
    return dict(poc=f(rows[:, 0] * rt + (rt - 1) / 2.0), vah=f(rows[:, 2] * rt + rt - 1), val=f(rows[:, 1] * rt))


def period_va(D, first, last, pct=VA_PCT):
    """poc / vah / val (giá) của từng khoảng nến M1 [first[k], last[k]] bao gồm hai đầu; NaN nếu rỗng."""
    rows, ok = _periods(D.lv_ptr, D.lv_tick.astype(np.int64), _vol(D), np.asarray(first, np.int64),
                        np.asarray(last, np.int64), D.row_ticks, pct)
    return _prices(D, rows, ok)


def session_va(D, pct=VA_PCT):
    """Vùng giá trị của từng phiên (chỉ số phiên). Chỉ biết sau khi phiên đóng."""
    return period_va(D, D.s_a, D.s_b, pct)


def week_bounds(D):
    """Nến M1 đầu / cuối của từng tuần trong D.week."""
    st = np.flatnonzero(np.r_[True, np.diff(D.week) != 0])
    return st, np.r_[st[1:] - 1, D.n - 1]


def week_va(D, pct=VA_PCT):
    """Vùng giá trị của từng tuần, theo thứ tự xuất hiện. Chỉ biết sau khi tuần đóng."""
    return period_va(D, *week_bounds(D), pct)


def developing_va(D, step=DEV_STEP, pct=VA_PCT):
    """poc / vah / val theo nến M1 của phiên đang chạy; NaN trước lần cập nhật đầu (nến thứ `step`)."""
    rows, ok = _developing(D.lv_ptr, D.lv_tick.astype(np.int64), _vol(D), D.s_a, D.s_b, D.n, D.row_ticks, pct, step)
    return _prices(D, rows, ok)
