# -*- coding: utf-8 -*-
"""Chấm lệnh (SPEC B4): run, run_py (bản thuần để đối chiếu), controls, stats, dedup.

Mã thoát: 1 chốt đích · 2 chạm stop · 3 hết giờ (max_bars) · 4 hết phiên · 5 mở cửa vượt stop. 0 = không vào được lệnh.
R đã trừ chi phí; mfe / mae là số dương theo đơn vị R, chưa trừ chi phí. Nến chạm stop không cộng phần chạy thuận
của chính nến đó vào mfe (không biết cái nào trước ⇒ chọn phía thận trọng); nến chốt đích vẫn tính phần chạy ngược vào mae.
"""
import numpy as np
import pandas as pd
from numba import njit
import data

EPS = 1e-9
KEYS = ('R', 'exit', 'held', 'mfe', 'mae', 'entry', 'i_exit', 'sl_dist')


def _one(t, o, h, l, c, sess, i, sd, sl, rr, max_bars, cost, eos):
    """Chấm một lệnh -> (R, exit, held, mfe, mae, entry, i_exit, sl_dist)."""
    n, e = len(o), i + 1
    nan = np.nan
    if i < 0 or e >= n or sess[e] != sess[i] or t[e] - t[i] > 300:
        return nan, 0, 0, nan, nan, nan, -1, nan
    ent = o[e]
    dist = sd * (ent - sl)
    if not dist > EPS:
        return nan, 0, 0, nan, nan, ent, -1, dist
    tp = ent + sd * rr * dist
    mfe = mae = 0.0
    j, code, px = e, 0, ent
    while True:
        if j > e:
            g = sd * (o[j] - ent) / dist
            if sd * (o[j] - sl) < -EPS:
                code, px, mae = 5, o[j], max(mae, -g)
                break
            if sd * (o[j] - tp) >= -EPS:
                code, px, mfe = 1, o[j], max(mfe, g)
                break
        fav, adv = (h[j], l[j]) if sd > 0 else (l[j], h[j])
        if sd * (adv - sl) <= EPS:
            code, px, mae = 2, sl, max(mae, 1.0)
            break
        mae = max(mae, -sd * (adv - ent) / dist)
        if sd * (fav - tp) >= -EPS:
            code, px, mfe = 1, tp, max(mfe, rr)
            break
        mfe = max(mfe, sd * (fav - ent) / dist)
        if j == n - 1 or (eos and sess[j + 1] != sess[j]):
            code, px = 4, c[j]
            break
        if j - e + 1 >= max_bars:
            code, px = 3, c[j]
            break
        j += 1
    return sd * (px - ent) / dist - cost / dist, code, j - e + 1, mfe, mae, ent, j, dist


_one_nb = njit(cache=True)(_one)


@njit(cache=True)
def _run(t, o, h, l, c, sess, i_sig, side, sl, rr, max_bars, cost, eos):
    m = len(i_sig)
    F, I = np.empty((5, m)), np.empty((3, m), np.int64)
    for q in range(m):
        r = _one_nb(t, o, h, l, c, sess, i_sig[q], side[q], sl[q], rr, max_bars, cost, eos)
        F[0, q], F[1, q], F[2, q], F[3, q], F[4, q] = r[0], r[3], r[4], r[5], r[7]
        I[0, q], I[1, q], I[2, q] = r[1], r[2], r[6]
    return F, I


def _prep(D, i_sig, side, sl_price, cost):
    i_sig = np.asarray(i_sig, np.int64)
    m = len(i_sig)
    side = np.broadcast_to(np.asarray(side, np.int64), m).astype(np.int64)
    sl = np.broadcast_to(np.asarray(sl_price, float), m).astype(float)
    return i_sig, side, sl, float(data.COST[D.sym] if cost is None else cost)


def run(D, i_sig, side, sl_price, rr=2.0, max_bars=600, cost=None, flat_eos=True):
    """-> dict mảng theo lệnh: R, exit, held, mfe, mae, entry, i_exit, sl_dist."""
    i_sig, side, sl, cost = _prep(D, i_sig, side, sl_price, cost)
    F, I = _run(D.t, D.o, D.h, D.l, D.c, D.sess, i_sig, side, sl, float(rr), int(max_bars), cost, bool(flat_eos))
    return dict(R=F[0], exit=I[0], held=I[1], mfe=F[1], mae=F[2], entry=F[3], i_exit=I[2], sl_dist=F[4])


def run_py(D, i_sig, side, sl_price, rr=2.0, max_bars=600, cost=None, flat_eos=True):
    """Như run() nhưng Python thuần (chậm, để test)."""
    i_sig, side, sl, cost = _prep(D, i_sig, side, sl_price, cost)
    rows = [_one(D.t, D.o, D.h, D.l, D.c, D.sess, int(i), int(s), float(p), float(rr), max_bars, cost, flat_eos)
            for i, s, p in zip(i_sig, side, sl)]
    return {k: np.array([r[j] for r in rows]) for j, k in enumerate(KEYS)}


def sl_of(D, ev):
    """Giá stop của bảng tín hiệu: cột `sl` nếu có, không thì ext − side × SL_BUF."""
    if 'sl' in ev:
        return np.asarray(ev['sl'], float)
    return np.asarray(ev['ext'], float) - np.asarray(ev['side']) * data.SL_BUF[D.sym]


@njit(cache=True)
def _controls(t, o, h, l, c, sess, i_sig, side, sl, k, win, seed, rr, max_bars, cost, eos):
    np.random.seed(seed)
    m, n = len(i_sig), len(o)
    R, X, J = np.full((m, k), np.nan), np.zeros((m, k), np.int64), np.full((m, k), -1, np.int64)
    for q in range(m):
        i = i_sig[q]
        if i < 0 or i + 1 >= n or sess[i + 1] != sess[i] or t[i + 1] - t[i] > 300:
            continue
        dist = side[q] * (o[i + 1] - sl[q])
        if not dist > EPS:
            continue
        a = b = i
        while a > 0 and sess[a - 1] == sess[i] and t[i] - t[a - 1] <= win:
            a -= 1
        while b < n - 1 and sess[b + 1] == sess[i] and t[b + 1] - t[i] <= win:
            b += 1
        if b == a:
            continue
        for r in range(k):
            for _ in range(100):                           # rút lại nếu nến kế không vào được lệnh
                j = a + np.random.randint(0, b - a)        # rút đều trong [a, b] trừ chính i
                if j >= i:
                    j += 1
                if j + 1 < n and sess[j + 1] == sess[j] and t[j + 1] - t[j] <= 300:
                    z = _one_nb(t, o, h, l, c, sess, j, side[q], o[j + 1] - side[q] * dist, rr, max_bars, cost, eos)
                    R[q, r], X[q, r], J[q, r] = z[0], z[1], j
                    break
    return R, X, J


def controls(D, ev, k=20, seed=0, rr=2.0, max_bars=600, cost=None, flat_eos=True, win_min=60, full=False):
    """Lệnh đối chứng: cùng phiên, cùng phía, i_sig lệch ngẫu nhiên trong ±win_min phút (khác chính nó, rút có lặp),
    cùng khoảng stop. ev cần cột i_sig, side và (sl hoặc ext). -> R (n × k); full=True -> dict R, exit, i_sig."""
    i_sig, side, sl, cost = _prep(D, ev['i_sig'], ev['side'], sl_of(D, ev), cost)
    R, X, J = _controls(D.t, D.o, D.h, D.l, D.c, D.sess, i_sig, side, sl, int(k), int(win_min) * 60, int(seed),
                        float(rr), int(max_bars), cost, bool(flat_eos))
    return dict(R=R, exit=X, i_sig=J) if full else R


def stats(R, sess, exit=None, D=None, n_boot=2000, seed=7):
    """R một chiều (n) hoặc đối chứng (n × k); sess = số hiệu phiên của từng lệnh (D.sess[i_sig]). Bỏ các R NaN.
    -> dict: n, hit (tỉ lệ exit == 1, NaN nếu không đưa exit), win (R > 0), mean, total, lo5, hi95
    (lấy mẫu lại theo phiên), half (bảng theo nửa năm của s_date, None nếu không đưa D)."""
    R, sess = np.asarray(R, float), np.asarray(sess)
    if R.ndim == 2:
        sess = np.repeat(sess, R.shape[1])
        R = R.ravel()
    x = np.full(len(R), np.nan) if exit is None else (np.asarray(exit).ravel() == 1).astype(float)
    ok = ~np.isnan(R)
    R, sess, x = R[ok], sess[ok], x[ok]
    n = len(R)
    out = dict(n=n, hit=np.nan, win=np.nan, mean=np.nan, total=0.0, lo5=np.nan, hi95=np.nan, half=None)
    if n == 0:
        return out
    u, g = np.unique(sess, return_inverse=True)
    s, m = np.bincount(g, weights=R), np.bincount(g)
    pick = np.random.default_rng(seed).integers(0, len(u), (n_boot, len(u)))
    lo, hi = np.percentile(s[pick].sum(1) / m[pick].sum(1), [5, 95])
    out.update(hit=x.mean(), win=(R > 0).mean(), mean=R.mean(), total=R.sum(), lo5=lo, hi95=hi)
    if D is not None:
        d = D.s_date[sess]
        lab = np.array([a[:4] + ('H1' if a[5:7] <= '06' else 'H2') for a in d])
        out['half'] = (pd.DataFrame(dict(half=lab, R=R, hit=x, win=R > 0)).groupby('half')
                       .agg(n=('R', 'size'), hit=('hit', 'mean'), win=('win', 'mean'), mean=('R', 'mean'), total=('R', 'sum')))
    return out


@njit(cache=True)
def _dedup(i_sig, i_exit, order):
    keep = np.zeros(len(i_sig), np.bool_)
    last = -1
    for q in order:
        if i_exit[q] >= 0 and i_sig[q] >= last:
            keep[q] = True
            last = i_exit[q]
    return keep


def dedup(i_sig, i_exit):
    """Mặt nạ giữ lại: bỏ tín hiệu ra trước khi lệnh đang giữ đóng (i_sig < i_exit của lệnh trước), bỏ luôn lệnh
    không vào được (i_exit = −1). Tín hiệu ra đúng nến lệnh trước thoát thì giữ, vì nó vào ở nến sau."""
    i_sig, i_exit = np.asarray(i_sig, np.int64), np.asarray(i_exit, np.int64)
    return _dedup(i_sig, i_exit, np.argsort(i_sig, kind='stable'))
