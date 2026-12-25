# -*- coding: utf-8 -*-
"""Sáu loại tín hiệu kích hoạt của SPEC B3: DIV7, ABS, EXH, TRAP, POCL, STKR.

Mỗi hàm trả DataFrame: kind, tf, side (+1 buy / −1 sell), i_sig, ext + cột riêng.
Cách bảo đảm đối xứng: mỗi loại chỉ có MỘT lõi numba; phía còn lại chạy đúng lõi đó trên ảnh gương (View, đổi dấu giá,
đổi chỗ bid/ask). So sánh giá bằng tick nguyên nên không có sai số dấu phẩy động.
Không nhìn trước: i_sig = avail[nến xác nhận]; nến xác nhận mà chỉ biết đã xong khi sang phiên khác
(hoặc hết dữ liệu) thì không thành tín hiệu.
Chạy: python trig.py GC | NQ
"""
import os
import sys
import time
import numpy as np
import pandas as pd
from numba import njit
import data
import fp

DIV_TFS, ABS_TFS, EXH_TFS, TRAP_TFS, POCL_TFS, STKR_TFS = (1, 3, 5, 15), (1, 5), (1, 5), (5, 15), (1, 5), (1, 5)
PIV_L, PIV_R = 10, 2


# ---------------------------------------------------------------- khung nhìn một phía
class Frame:
    """Nến khung `tf` theo tick nguyên + ranh giới phiên; footprint tính khi cần."""

    def __init__(self, D, tf):
        self.D, self.tf = D, int(tf)
        T = self.T = data.tfbars(D, tf)
        q = lambda x: np.rint(x * D.tpp).astype(np.int64)
        self.o, self.h, self.l, self.c = q(T['o']), q(T['h']), q(T['l']), q(T['c'])
        ss, m = T['sess'], len(T['sess'])
        st = np.flatnonzero(np.r_[True, ss[1:] != ss[:-1]])
        en = np.r_[st[1:] - 1, m - 1]
        g = np.cumsum(np.r_[True, ss[1:] != ss[:-1]]) - 1
        self.s0, self.s1 = st[g], en[g]                    # nến khung đầu / cuối của phiên chứa nến k
        self.cvd = data.session_cvd(D.delta, D.sess)[T['b']]
        # i_sig ứng với nến xác nhận k; −1 nếu biết quá muộn (phiên khác / hết dữ liệu)
        a = T['avail']
        ok = a < D.n
        ok[ok] = D.sess[a[ok]] == ss[ok]
        self.isig = np.where(ok, a, -1)
        # đỉnh / đáy phiên trước (cùng đoạn hợp đồng), theo nến khung
        hi, lo = np.maximum.reduceat(self.h, st), np.minimum.reduceat(self.l, st)
        sid = ss[st]
        has = np.r_[False, (sid[1:] == sid[:-1] + 1) & (D.s_seg[sid[1:]] == D.s_seg[sid[:-1]])]
        self.has_prev = has[g]
        self.p_hi, self.p_lo = np.r_[0, hi[:-1]][g], np.r_[0, lo[:-1]][g]
        self._B = self._F = None

    @property
    def B(self):
        if self._B is None:
            self._B = fp.build(self.D, self.tf)
        return self._B

    @property
    def F(self):
        if self._F is None:
            self._F = fp.features(self.B)
        return self._F


def _ohlc(X, up):
    """OHLC tick nhìn theo hướng `up` (True = nguyên bản, False = ảnh gương)."""
    return (X.o, X.h, X.l, X.c) if up else (-X.o, -X.l, -X.h, -X.c)


def _trail_med(x, w, s0, same_sess=True):
    """Trung vị của w nến NGAY TRƯỚC nến k (không gồm k); NaN nếu chưa đủ w nến (trong phiên khi same_sess)."""
    med = pd.Series(x).rolling(w).median().shift(1).to_numpy().copy()
    if same_sess:
        med[np.arange(len(x)) - w < s0] = np.nan
    return med


def _frame(D, tf, X):
    return Frame(D, tf) if X is None else X


def _df(kind, X, side, i_sig, ext_tick, **cols):
    n = len(i_sig)
    d = dict(kind=np.repeat(kind, n), tf=np.full(n, X.tf), side=np.broadcast_to(np.int64(side), n).copy(),
             i_sig=np.asarray(i_sig, np.int64), ext=np.asarray(ext_tick) / X.D.tpp)
    d.update(cols)
    return pd.DataFrame(d)


def _join(parts):
    d = pd.concat(parts, ignore_index=True)
    return d.sort_values(['i_sig', 'side'], kind='stable', ignore_index=True)


# ---------------------------------------------------------------- pivot + DIV7
@njit(cache=True)
def _pivots(h, s0, s1, L, R):
    """piv[p] = p là đỉnh: cao hơn hẳn L nến trước (cùng phiên, đủ L), R nến sau (cùng phiên) không vượt."""
    m = len(h)
    piv = np.zeros(m, np.bool_)
    for p in range(m):
        if p - L < s0[p] or p + R > s1[p]:
            continue
        ok = True
        for q in range(p - L, p):
            if h[q] >= h[p]:
                ok = False
                break
        if ok:
            for q in range(p + 1, p + R + 1):
                if h[q] > h[p]:
                    ok = False
                    break
        piv[p] = ok
    return piv


@njit(cache=True)
def _div7(o, h, c, cvd, s0, s1, piv):
    """Phân kỳ ở đỉnh. Cột ra: p1, p2, body, k (−1 nếu không có nến xác nhận)."""
    m = len(h)
    out = np.empty((int(piv.sum()), 4), np.int64)
    n, p1 = 0, -1
    for p in range(m):
        if not piv[p]:
            continue
        a, p1 = p1, p
        if a < s0[p] or not (3 <= p - a <= 60) or not (h[p] > h[a] and cvd[p] < cvd[a]):
            continue
        body = min(o[p], c[p])
        for q in range(p, max(s0[p], p - 3) - 1, -1):
            if c[q] > o[q]:
                body = o[q]
                break
        k = -1
        for q in range(p + 1, min(p + 6, s1[p]) + 1):
            if h[q] > h[p]:
                break
            if q >= p + 2 and c[q] < body:
                k = q
                break
        out[n, 0], out[n, 1], out[n, 2], out[n, 3] = a, p, body, k
        n += 1
    return out[:n].copy()


def div7(D, tf, X=None):
    """DIV7 — phân kỳ CVD + nến xác nhận. Dòng không có xác nhận vẫn ghi với i_sig = −1."""
    X = _frame(D, tf, X)
    T, parts = X.T, []
    for side in (-1, 1):
        up = side == -1
        o, h, l, c = _ohlc(X, up)
        sg = 1 if up else -1
        E = _div7(o, h, c, sg * X.cvd, X.s0, X.s1, _pivots(h, X.s0, X.s1, PIV_L, PIV_R))
        E = E[T['avail'][E[:, 1] + PIV_R] < D.n]           # chữ Div chưa hiện trong dữ liệu ⇒ chưa có dòng
        p1, p2, k = E[:, 0], E[:, 1], E[:, 3]
        parts.append(_df('DIV7', X, side, np.where(k >= 0, X.isig[k], -1), sg * h[p2],
                         p1_i=T['b'][p1], p2_i=T['b'][p2], i_div=T['avail'][p2 + PIV_R], h1=sg * h[p1] / D.tpp,
                         cvd1=X.cvd[p1], cvd2=X.cvd[p2], body=sg * E[:, 2] / D.tpp))
    return _join(parts)


# ---------------------------------------------------------------- ABS
@njit(cache=True)
def _abs(h, l, c, s1, isA, bot_row, bot2, ptr, row, bid, rt):
    """Hấp thụ ở đáy. Cột ra: A, B, k, ext; cột thực: tỉ lệ bid lúc test lại."""
    m = len(h)
    out, rr = np.empty((int(isA.sum()), 4), np.int64), np.empty(int(isA.sum()))
    n = 0
    for A in range(m):
        if not isA[A]:
            continue
        floor_, done = l[A] - rt, False
        for B in range(A + 1, min(A + 3, s1[A]) + 1):
            if l[B] < floor_:                              # thủng đáy ⇒ huỷ hẳn nến A
                break
            if l[B] > l[A] + 2 * rt:
                continue
            s = 0.0
            for x in range(ptr[B], ptr[B + 1]):
                if row[x] <= bot_row[A] + 2:
                    s += bid[x]
            if s > 0.35 * bot2[A]:
                continue
            for k in range(B, min(B + 3, s1[A]) + 1):
                if l[k] < floor_:
                    break
                if c[k] > h[A]:
                    e = l[A]
                    for q in range(A + 1, k + 1):
                        e = min(e, l[q])
                    out[n, 0], out[n, 1], out[n, 2], out[n, 3], rr[n] = A, B, k, e, s / bot2[A]
                    n += 1
                    done = True
                    break
            if done:
                break
    return out[:n].copy(), rr[:n].copy()


def abs_(D, tf, X=None):
    """ABS — hấp thụ rồi test lại. Mỗi nến A cho nhiều nhất một tín hiệu (nến B sớm nhất có xác nhận)."""
    X = _frame(D, tf, X)
    F, B, T, parts = X.F, X.B, X.T, []
    med = _trail_med(F['vol'], 20, X.s0)
    for side in (1, -1):
        up = side == 1
        o, h, l, c = _ohlc(X, up)
        two, mean = (F['bidBot2'], F['mean_bid_row']) if up else (F['askTop2'], F['mean_ask_row'])
        isA = (F['nrows'] >= 4) & (F['vol'] >= med) & (side * F['delta'] < 0) & (two / 2 >= 2 * mean)
        E, rr = _abs(h, l, c, X.s1, isA, F['bot_row'] if up else -F['top_row'], two, B['ptr'],
                     side * B['row'], B['bid'] if up else B['ask'], B['row_ticks'])
        A = E[:, 0]
        d = _df('ABS', X, side, X.isig[E[:, 2]], side * E[:, 3], A_i=T['b'][A], B_i=T['b'][E[:, 1]],
                abs_ratio=two[A] / (2 * mean[A]), retest_ratio=rr)
        parts.append(d[d.i_sig >= 0])
    return _join(parts)


# ---------------------------------------------------------------- EXH
@njit(cache=True)
def _exh(h, l, c, s0, s1, cand):
    """Kiệt sức ở đỉnh. Cột ra: E, k."""
    out = np.empty((int(cand.sum()), 2), np.int64)
    n = 0
    for E in range(len(h)):
        if not cand[E] or E - 19 < s0[E]:
            continue
        ok = True
        for q in range(E - 19, E):
            if h[q] >= h[E]:
                ok = False
                break
        if not ok:
            continue
        for k in range(E + 1, min(E + 4, s1[E]) + 1):
            if h[k] > h[E]:
                break
            if c[k] < l[E]:
                out[n, 0], out[n, 1] = E, k
                n += 1
                break
    return out[:n].copy()


def exh(D, tf, X=None):
    """EXH — kiệt sức. "Đỉnh cao nhất 20 nến" = cao hơn hẳn 19 nến trước cùng phiên."""
    X = _frame(D, tf, X)
    F, T, parts = X.F, X.T, []
    for side in (-1, 1):
        up = side == -1
        o, h, l, c = _ohlc(X, up)
        t3, mean, tip = ((F['askTop3mean'], F['mean_ask_row'], F['top_bid']) if up else
                         (F['bidBot3mean'], F['mean_bid_row'], F['bot_ask']))
        cand = (F['nrows'] >= 5) & (mean > 0) & (t3 <= 0.35 * mean) & (tip <= 1)
        E = _exh(h, l, c, X.s0, X.s1, cand)
        e = E[:, 0]
        d = _df('EXH', X, side, X.isig[E[:, 1]], (h if up else -h)[e], E_i=T['b'][e], thin=t3[e] / mean[e])
        parts.append(d[d.i_sig >= 0])
    return _join(parts)


# ---------------------------------------------------------------- TRAP
@njit(cache=True)
def _trap(h, c, s0, s1, piv, has_prev, p_hi):
    """Phá đỉnh thất bại. Cột ra: loại mốc (0 pivot, 1 phiên trước), X, k, R, ext.
    Pivot chưa bị vượt giữ trong ngăn xếp (mức giảm dần); mốc xét là pivot mới nhất còn nguyên."""
    m = len(h)
    out = np.empty((2 * m, 5), np.int64)
    stack = np.empty(m, np.int64)
    n = top = 0
    prev_open = False
    for x in range(m):
        if x == s0[x]:
            top = 0
            prev_open = has_prev[x]
        p = x - PIV_R - 1                                  # pivot p biết xong khi nến p+2 đóng ⇒ dùng từ nến p+3
        if p >= s0[x] and piv[p]:
            stack[top] = h[p]
            top += 1
        for kind in range(2):
            if kind == 0:
                if top == 0 or h[x] <= stack[top - 1]:
                    continue
                R = stack[top - 1]
                while top > 0 and stack[top - 1] < h[x]:
                    top -= 1
            else:
                if not prev_open or h[x] <= p_hi[x]:
                    continue
                R = p_hi[x]
                prev_open = False
            e = h[x]
            for k in range(x, min(x + 3, s1[x]) + 1):
                e = max(e, h[k])
                if c[k] < R:
                    out[n, 0], out[n, 1], out[n, 2], out[n, 3], out[n, 4] = kind, x, k, R, e
                    n += 1
                    break
    return out[:n].copy()


def trap(D, tf, X=None):
    """TRAP — phá vỡ thất bại. ref_kind: 'pivot' hoặc 'prev' (đỉnh/đáy phiên trước)."""
    X = _frame(D, tf, X)
    T, parts = X.T, []
    for side in (-1, 1):
        up = side == -1
        sg = 1 if up else -1
        o, h, l, c = _ohlc(X, up)
        E = _trap(h, c, X.s0, X.s1, _pivots(h, X.s0, X.s1, PIV_L, PIV_R), X.has_prev, X.p_hi if up else -X.p_lo)
        x = E[:, 1]
        d = _df('TRAP', X, side, X.isig[E[:, 2]], sg * E[:, 4], ref_kind=np.where(E[:, 0] == 0, 'pivot', 'prev'),
                X_i=T['b'][x], R=sg * E[:, 3] / D.tpp, x_delta_ratio=T['delta'][x] / T['v'][x],
                over=(E[:, 4] - E[:, 3]) / D.tpp)
        parts.append(d[d.i_sig >= 0])
    return _join(parts)


# ---------------------------------------------------------------- POCL
def pocl(D, tf, X=None, same_sess=True):
    """POCL — ô POC lệch hẳn một bên. same_sess=False: trung vị 100 nến được lấy vắt sang phiên trước."""
    X = _frame(D, tf, X)
    F, T = X.F, X.T
    dom, oth = np.maximum(F['poc_bid'], F['poc_ask']), np.minimum(F['poc_bid'], F['poc_ask'])
    med = _trail_med(dom, 100, X.s0, same_sess)
    m = len(dom)
    vprev = np.r_[np.nan, F['vol'][:-1]]
    vprev[np.arange(m) == X.s0] = np.nan
    k = np.flatnonzero((dom >= 6 * oth) & (F['vol'] >= 1.5 * vprev) & (dom >= 3 * med) & (X.isig >= 0))
    side = np.where(F['poc_ask'][k] > F['poc_bid'][k], 1, -1)
    return _join([_df('POCL', X, side, X.isig[k], np.where(side > 0, X.l[k], X.h[k]), bar_hi=T['h'][k],
                      bar_lo=T['l'][k], dom=dom[k], oth=oth[k], poc_pos=F['poc_pos'][k])])


# ---------------------------------------------------------------- STKR
@njit(cache=True)
def _stkr(z, lo, hi, l1, c, b, isig, avail, s1, rt):
    """Test lại chuỗi mất cân bằng buy. Cột ra: vị trí trong z, i (M1 chạm), số nến khung đã qua."""
    out = np.empty((len(z), 3), np.int64)
    n = 0
    for j in range(len(z)):
        k0 = z[j]
        if isig[k0] < 0:
            continue
        q, kk, left = k0, k0, False
        for i in range(isig[k0], b[min(k0 + 20, s1[k0])] + 1):
            dead = False
            while q <= s1[k0] and avail[q] < i:            # nến khung đã biết đóng xong TRƯỚC nến M1 i
                if c[q] < lo[j]:
                    dead = True
                    break
                q += 1
            if dead:
                break
            while b[kk] < i:
                kk += 1
            if left:
                if l1[i] <= hi[j]:
                    out[n, 0], out[n, 1], out[n, 2] = j, i, kk - k0
                    n += 1
                    break
            elif l1[i] > hi[j] + 2 * rt:
                left = True
    return out[:n].copy()


def stkr(D, tf, X=None):
    """STKR — lần test đầu của vùng ≥ 3 hàng mất cân bằng liên tiếp.
    Cột `beyond`: nến M1 chạm đã đóng cửa vượt qua mép xa của vùng (tín hiệu vẫn ghi, để người dùng tự lọc)."""
    X = _frame(D, tf, X)
    F, T, rt, parts = X.F, X.T, X.B['row_ticks'], []
    q = lambda x: np.rint(x * D.tpp).astype(np.int64)
    c1 = q(D.c)
    for side in (1, -1):
        up = side == 1
        S = 'B' if up else 'S'
        z = np.flatnonzero(F['stk' + S] >= 3)
        lo, hi = F['r%s0' % S][z] * rt, (F['r%s1' % S][z] + 1) * rt - 1
        zlo, zhi = lo / D.tpp, hi / D.tpp
        if not up:
            lo, hi = -hi, -lo
        E = _stkr(z, lo, hi, q(D.l) if up else -q(D.h), X.c if up else -X.c, T['b'], X.isig, T['avail'], X.s1, rt)
        j, i = E[:, 0], E[:, 1]
        parts.append(_df('STKR', X, side, i, side * lo[j], zone_lo=zlo[j], zone_hi=zhi[j],
                         n_rows=F['stk' + S][z[j]], age_bars=E[:, 2], i_zone=X.isig[z[j]],
                         beyond=side * c1[i] < lo[j]))
    return _join(parts)


# ---------------------------------------------------------------- gộp, lưu
SPECS = ((div7, DIV_TFS), (abs_, ABS_TFS), (exh, EXH_TFS), (trap, TRAP_TFS), (pocl, POCL_TFS), (stkr, STKR_TFS))


def all_triggers(D, verbose=False):
    """Mọi loại × mọi khung. Cột riêng của loại khác để NaN."""
    frames, parts = {}, []
    for f, tfs in SPECS:
        for tf in tfs:
            t0 = time.time()
            if tf not in frames:
                frames[tf] = Frame(D, tf)
            parts.append(f(D, tf, frames[tf]))
            if verbose:
                print('  %-5s M%-2d %7d dòng  %.1fs' % (f.__name__.strip('_').upper(), tf, len(parts[-1]), time.time() - t0))
    return pd.concat(parts, ignore_index=True)


def path(sym):
    return os.path.join(data.out_dir(sym), 'trig.pkl')


def save(df, sym):
    df.to_pickle(path(sym))
    return path(sym)


def load(sym):
    return pd.read_pickle(path(sym))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for sym in sys.argv[1:] or ['GC', 'NQ']:
        D = data.load(sym)
        t0 = time.time()
        df = all_triggers(D, verbose=True)
        print('%s: all_triggers %.1fs -> %s' % (sym, time.time() - t0, save(df, sym)))
