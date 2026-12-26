# -*- coding: utf-8 -*-
"""Họ luật "phá cực trị lớn lúc thị trường yên" — lệnh stop vào theo hướng phá vỡ, stop-loss dưới 4 điểm, R:R 1:2.

Luật (mọi thứ biết lúc ĐÓNG nến M1 i):
  - mức = đỉnh cao nhất / đáy thấp nhất của K nến M1 gần nhất (tính cả nến i);
  - thị trường yên: biên độ trung bình 20 nến M1 gần nhất (ar20) ≤ AR_MAX điểm;
  - giá đóng nến i còn cách mức không quá NEAR điểm (chưa phá);
  ⇒ đặt buy stop ở đỉnh + 1 tick (sell stop ở đáy − 1 tick), chỉ sống trong nến kế tiếp; không khớp thì huỷ, xét lại ở nến sau.
  Stop-loss S điểm, đích 2S điểm tính từ giá đặt. Một vị thế một lúc.

    T = pha.trades(D, B, k=480, near=2, ar_max=6, s=3.75)     # bảng lệnh hai kịch bản (sim.run2) + cột bối cảnh
    pha.line(T, days)                                         # một dòng thống kê
"""
import os, sys
import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, sim   # noqa: E402

TICK = 0.25


@njit(cache=True)
def _roll_ext(h, l, k):
    """Đỉnh / đáy của k nến gần nhất (tính cả nến i) và tuổi của chúng (số nến từ lúc lập, 0 = chính nến i).
    Đủ k nến mới có giá trị (trước đó NaN / −1). Bằng nhau thì lấy nến mới nhất."""
    n = len(h)
    hi = np.full(n, np.nan); lo = np.full(n, np.nan)
    ah = np.full(n, -1, np.int64); al = np.full(n, -1, np.int64)
    jh, jl = -1, -1
    for i in range(k - 1, n):
        a = i - k + 1
        if jh < a:
            jh = a
            for j in range(a, i + 1):
                if h[j] >= h[jh]:
                    jh = j
        elif h[i] >= h[jh]:
            jh = i
        if jl < a:
            jl = a
            for j in range(a, i + 1):
                if l[j] <= l[jl]:
                    jl = j
        elif l[i] <= l[jl]:
            jl = i
        hi[i], lo[i], ah[i], al[i] = h[jh], l[jl], i - jh, i - jl
    return hi, lo, ah, al


_EXT = {}


def roll_ext(D, k):
    key = (id(D), int(k))
    if key not in _EXT:
        _EXT[key] = _roll_ext(D.h, D.l, int(k))
    return _EXT[key]


def orders(D, B, k, near, ar_max, mask=None):
    """Các lệnh stop chờ. -> DataFrame: i_sig, side, E (giá đặt), level, age (tuổi cực trị, số nến), dist (điểm tới giá đặt)."""
    hi, lo, ah, al = roll_ext(D, k)
    c = D.c
    quiet = B['ar20'] <= ar_max
    if mask is not None:
        quiet = quiet & mask
    out = []
    for sd, lv, age in ((1, hi, ah), (-1, lo, al)):
        E = lv + sd * TICK
        d = sd * (E - c)
        m = quiet & ~np.isnan(lv) & (d > 0) & (d <= near)
        i = np.flatnonzero(m)
        out.append(pd.DataFrame(dict(i_sig=i, side=sd, E=E[i], level=lv[i], age=age[i], dist=d[i])))
    return pd.concat(out, ignore_index=True).sort_values(['i_sig', 'side'], kind='stable', ignore_index=True)


def one_at_a_time(T):
    """Giữ lệnh đã khớp; bỏ lệnh khớp khi lệnh trước (kịch bản xấu) chưa đóng. -> mặt nạ."""
    keep = np.zeros(len(T), bool)
    last = -1
    fill, ex, res = T.i_fill.values, T.i_exit_p.values, T.res_p.values
    for q in np.argsort(fill, kind='stable'):
        if res[q] == 0:
            continue
        if fill[q] > last:
            keep[q] = True
            last = ex[q]
    return keep


def trades(D, B, k=480, near=2.0, ar_max=6.0, s=3.75, rr=2.0, cost=0.5, mask=None, max_bars=120):
    """Bảng lệnh đã khớp, một vị thế một lúc (sim.run2 + cột level, age, dist, sess)."""
    O = orders(D, B, k, near, ar_max, mask)
    T = sim.run2(D, O.i_sig.values, O.side.values, s, rr=rr, entry_px=O.E.values, wait=1, max_bars=max_bars, cost=cost,
                 order='stop')
    T['E'] = O.E.values; T['level'] = O.level.values; T['age'] = O.age.values; T['dist'] = O.dist.values
    T = T[one_at_a_time(T)].reset_index(drop=True)
    T['sess'] = D.sess[T.i_sig.values]
    return T


def boot(T, col, f=np.mean, n_boot=2000, seed=11):
    """Khoảng 5–95 % của f(col) khi lấy mẫu lại theo PHIÊN."""
    if len(T) == 0:
        return np.nan, np.nan
    g = [x[col].values for _, x in T.groupby('sess')]
    rng = np.random.default_rng(seed)
    v = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(g), len(g))
        v[b] = f(np.concatenate([g[q] for q in pick]))
    return tuple(np.percentile(v, [5, 95]))


def line(T, days, label=None, mid=None, ci=False):
    """Một dòng: số lệnh, lệnh/ngày, tỉ lệ thắng kịch bản xấu .. tốt, R trung bình hai kịch bản, tách hai nửa thời gian."""
    d = dict(label=label, n=len(T))
    if len(T) == 0:
        return d
    wp = (T.res_p.values == 1); wo = (T.res_o.values == 1)
    d.update(per_day=len(T) / days, amb=1 - T.sure.mean(), wr_lo=wp.mean(), wr_hi=wo.mean(), R_lo=T.R_p.mean(), R_hi=T.R_o.mean())
    if mid is not None:
        a = T.sess.values <= mid
        d.update(n1=a.sum(), lo1=wp[a].mean() if a.any() else np.nan, hi1=wo[a].mean() if a.any() else np.nan,
                 n2=(~a).sum(), lo2=wp[~a].mean() if (~a).any() else np.nan, hi2=wo[~a].mean() if (~a).any() else np.nan)
    if ci:
        T = T.assign(_w=wp.astype(float))
        d['lo_5'], d['lo_95'] = boot(T, '_w')
        d['Rlo_5'], d['Rlo_95'] = boot(T, 'R_p')
    return d
