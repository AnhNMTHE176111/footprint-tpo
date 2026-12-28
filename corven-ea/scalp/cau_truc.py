# -*- coding: utf-8 -*-
"""Cấu trúc thị trường trên nến M1: đỉnh / đáy (HH, HL, LH, LL) và phá cấu trúc (BOS, CHoCH) — mục 1 của SPEC-BAN6.md.

ĐỈNH / ĐÁY: giá đảo chiều ≥ K × mbr thì đỉnh (đáy) đang giữ được xác nhận; "biết" tại nến xác nhận i_conf, không phải tại nến đỉnh.
PHÁ CẤU TRÚC: chỉ tính bằng giá ĐÓNG CỬA. Phá thuận xu hướng = BOS, phá ngược = CHoCH. Hai chế độ:
  'P' (mốc được bảo vệ): CHoCH chỉ khi mất đáy (đỉnh) đã sinh ra cú phá gần nhất; BOS khi vượt đỉnh xác nhận cao nhất kể từ lần phá đó.
  'N' (mốc gần nhất): so với đỉnh / đáy xác nhận gần nhất, mỗi mốc bị phá tối đa một lần.
Mọi mảng tại j chỉ dùng nến ≤ j; mỗi đoạn dữ liệu (seg) chạy lại từ đầu.

CHỖ SPEC CHƯA RÕ, ĐÃ QUYẾT:
  1. Hoà ở đầu đoạn (mode = 0, hai bên cùng đạt, khoảng cách bằng nhau) cần màu nến, mà chữ ký swings(h, l, mbr, seg, K) không có o, c
     → thêm tham số tuỳ chọn o, c; không truyền thì coi như doji (lấy đáy). structure / build luôn truyền.
  2. Cũng ca hoà đó với nến DOJI: SPEC bảo lấy đáy, nên lật gương vẫn lấy đáy — luật này tự nó không đối xứng gương. Giữ đúng lời SPEC;
     đây là ca duy nhất không đối xứng (chỉ có thể xảy ra ở lần xác nhận đầu tiên của một đoạn).
  3. mode = 0: hi0 / lo0 được cập nhật bằng nến j trước rồi mới xét, nên nến vừa lập hi0 không thể xác nhận chính nó.
  4. mode = 0 chưa có ứng viên duy nhất: cand = NaN, cand_bar = −1, cand_kind = 0.
  5. trend = 0: strong, weak, leg_ext = NaN (nến = −1) ở cả hai chế độ. Mọi "không có" của giá là NaN, của nến là −1.
  6. Chế độ P: đỉnh "xác nhận kể từ lần phá gần nhất" tính theo nến XÁC NHẬN (đúng bước 1 của SPEC). Bản thân nến đỉnh có thể nằm trước
     nến phá (râu cao hơn rồi mới đóng cửa vượt), khi đó weak cao hơn leg_ext.
  7. brk_* giữ giá trị của lần phá gần nhất cho tới lần phá sau (không chỉ tại nến phá); nến phá là nến có brk_j == j.
"""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

_E = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine')
if _E not in sys.path:
    sys.path.insert(0, _E)
import data   # noqa: E402

MBR_LEN, MBR_MIN, MBR_FLOOR = 100, 20, 1.0
BOS, CHOCH = 1, 2
F_COLS = ('brk_level', 'strong', 'weak', 'leg_ext', 'sw_hi', 'sw_lo')
I_COLS = ('trend', 'n_brk', 'brk_j', 'brk_kind', 'brk_dir', 'strong_bar', 'weak_bar', 'leg_ext_bar', 'sw_hi_bar', 'sw_lo_bar')


def mbr_of(h, l, seg):
    """Trung vị (high − low) của 100 nến M1 gần nhất tính cả nến j, riêng từng đoạn; < 20 nến thì NaN; sàn 1,0 điểm."""
    r = pd.Series(np.asarray(h, float) - np.asarray(l, float))
    x = r.groupby(np.asarray(seg)).rolling(MBR_LEN, min_periods=MBR_MIN).median()
    x = x.droplevel(0).sort_index().to_numpy(copy=True)
    x[x < MBR_FLOOR] = MBR_FLOOR
    return x


@njit(cache=True)
def _ext(x, a, b, sd):
    """Nến có sd·x lớn nhất trong [a, b], bằng nhau lấy nến muộn nhất."""
    e = a
    for i in range(a + 1, b + 1):
        if sd * x[i] >= sd * x[e]:
            e = i
    return e


@njit(cache=True)
def _swings(o, h, l, c, mbr, seg, K):
    """-> (kind, bar) của đỉnh / đáy được xác nhận TẠI nến j (0, −1 nếu không) và (cand_kind, cand_bar) sau khi xử lý nến j."""
    n = len(h)
    kind, bar = np.zeros(n, np.int64), np.full(n, -1, np.int64)
    ck, cb = np.zeros(n, np.int64), np.full(n, -1, np.int64)
    mode, e, ih, il = 0, -1, 0, 0
    for j in range(n):
        if j == 0 or seg[j] != seg[j - 1]:
            mode, e, ih, il = 0, -1, j, j
        need = K * mbr[j]                       # NaN: mọi phép so sánh dưới đây đều sai
        if mode == 0:
            if h[j] >= h[ih]:
                ih = j
            if l[j] <= l[il]:
                il = j
            dn, up = h[ih] - l[j], h[j] - l[il]
            top, bot = ih < j and dn >= need, il < j and up >= need
            if top and bot:
                top = dn > up or (dn == up and c[j] < o[j])
                bot = not top
            if top:
                kind[j], bar[j] = 1, ih
            elif bot:
                kind[j], bar[j] = -1, il
        elif mode > 0:
            if h[j] >= h[e]:
                e = j
            elif h[e] - l[j] >= need:
                kind[j], bar[j] = 1, e
        else:
            if l[j] <= l[e]:
                e = j
            elif h[j] - l[e] >= need:
                kind[j], bar[j] = -1, e
        if kind[j] != 0:
            mode = -kind[j]
            e = _ext(h, bar[j] + 1, j, 1) if mode > 0 else _ext(l, bar[j] + 1, j, -1)
        ck[j], cb[j] = mode, e
    return kind, bar, ck, cb


@njit(cache=True)
def _struct(h, l, c, seg, kind, bar, prot):
    """Lõi BOS / CHoCH. prot = True: chế độ P, False: chế độ N. -> F (n × F_COLS), I (n × I_COLS), bảng lần phá (số thực).
    Mốc được giữ bằng CHỈ SỐ NẾN (−1 nếu không có); giá của mốc phía trên / dưới luôn là h / l tại nến đó."""
    n = len(h)
    F, I = np.full((n, 6), np.nan), np.full((n, 10), -1, np.int64)
    B = []
    trend = nb = bk = bd = 0
    bj = hi = lo = sh = sl = ext = -1
    lv = np.nan
    for j in range(n):
        if j == 0 or seg[j] != seg[j - 1]:
            trend = nb = bk = bd = 0
            bj = hi = lo = sh = sl = ext = -1
            lv = np.nan
        # hi / lo: mốc trên / dưới còn hiệu lực. P uptrend: hi = weak, lo = strong; P downtrend: ngược lại; N và trend = 0: ref_hi / ref_lo.
        if kind[j] > 0:
            sh = bar[j]
            if not prot or trend == 0 or (trend > 0 and (hi < 0 or h[sh] > h[hi])):
                hi = sh
        elif kind[j] < 0:
            sl = bar[j]
            if not prot or trend == 0 or (trend < 0 and (lo < 0 or l[sl] < l[lo])):
                lo = sl
        d = 0
        if hi >= 0 and c[j] > h[hi]:
            d = 1
        elif lo >= 0 and c[j] < l[lo]:
            d = -1
        if trend != 0 and d == 0:
            if (trend > 0 and h[j] >= h[ext]) or (trend < 0 and l[j] <= l[ext]):
                ext = j
        if d != 0:
            choch = trend == -d
            w = hi if d > 0 else lo
            lv = h[w] if d > 0 else l[w]
            if prot:
                if choch:                       # mốc mới sinh ra cú đảo chiều: từ nến của mốc bảo vệ cũ
                    a = w
                else:
                    a = w + 1
                if d > 0:
                    hi, lo = -1, _ext(l, a, j, -1)
                else:
                    hi, lo = _ext(h, a, j, 1), -1
            elif d > 0:
                hi = -1
            else:
                lo = -1
            nb = 1 if choch else nb + 1
            bk = 2 if choch else 1
            trend, bd, bj, ext = d, d, j, j
            st = lo if d > 0 else hi
            sp = np.nan if st < 0 else (l[st] if d > 0 else h[st])
            B.append((float(j), float(d), float(bk), lv, float(w), sp, float(st)))
        F[j, 0] = lv
        I[j, 0], I[j, 1], I[j, 2], I[j, 3], I[j, 4] = trend, nb, bj, bk, bd
        if trend != 0:
            s, w = (lo, hi) if trend > 0 else (hi, lo)
            x, y = (l, h) if trend > 0 else (h, l)
            I[j, 5], I[j, 6], I[j, 7] = s, w, ext
            if s >= 0:
                F[j, 1] = x[s]
            if w >= 0:
                F[j, 2] = y[w]
            F[j, 3] = y[ext]
        I[j, 8], I[j, 9] = sh, sl
        if sh >= 0:
            F[j, 4] = h[sh]
        if sl >= 0:
            F[j, 5] = l[sl]
    return F, I, B


def _table(h, l, seg, kind, bar):
    """Bảng swings kèm nhãn, từ kết quả của _swings."""
    j = np.flatnonzero(kind)
    k, b = kind[j], bar[j]
    p = np.where(k > 0, h[b], l[b])
    lab, last = [], {}
    for x, kk, sg in zip(p, k, seg[j]):
        q = last.get((sg, kk))
        if q is None:
            lab.append('')
        elif kk > 0:
            lab.append('HH' if x > q else 'LH' if x < q else 'EQH')
        else:
            lab.append('HL' if x > q else 'LL' if x < q else 'EQL')
        last[(sg, kk)] = x
    return pd.DataFrame(dict(bar=b, price=p.astype(float), kind=k, i_conf=j.astype(np.int64), label=np.array(lab, object)))


def _f(*xs):
    return tuple(np.ascontiguousarray(x, dtype=np.float64) for x in xs)


def swings(h, l, mbr, seg, K, o=None, c=None):
    """Bảng đỉnh / đáy: bar, price, kind (+1 đỉnh, −1 đáy), i_conf (nến biết), label. o, c chỉ dùng phá hoà ở đầu đoạn (xem đầu file)."""
    h, l, mbr = _f(h, l, mbr)
    o, c = (h, h) if o is None or c is None else _f(o, c)
    seg = np.asarray(seg, np.int64)
    kind, bar, _, _ = _swings(o, h, l, c, mbr, seg, float(K))
    return _table(h, l, seg, kind, bar)


def structure(o, h, l, c, mbr, seg, K=3.0, mode='P'):
    """-> dict: mảng theo nến (mục 1.2 của SPEC) + 'swings', 'breaks' (DataFrame)."""
    if mode not in ('P', 'N'):
        raise ValueError("mode phải là 'P' hoặc 'N'")
    o, h, l, c, mbr = _f(o, h, l, c, mbr)
    seg = np.asarray(seg, np.int64)
    kind, bar, ck, cb = _swings(o, h, l, c, mbr, seg, float(K))
    F, I, B = _struct(h, l, c, seg, kind, bar, mode == 'P')
    R = {k: F[:, i].copy() for i, k in enumerate(F_COLS)}
    R.update({k: I[:, i].copy() for i, k in enumerate(I_COLS)})
    R['cand'] = np.where(ck > 0, h[cb], np.where(ck < 0, l[cb], np.nan))
    R['cand_bar'], R['cand_kind'], R['mbr'] = cb, ck, mbr
    R['swings'] = _table(h, l, seg, kind, bar)
    b = pd.DataFrame(np.array(B, float).reshape(-1, 7), columns=['j', 'dir', 'kind', 'level', 'sw_bar', 'strong', 'strong_bar'])
    R['breaks'] = b.astype({k: np.int64 for k in ('j', 'dir', 'kind', 'sw_bar', 'strong_bar')})
    return R


def build(D, K=3.0, mode='P'):
    """Cấu trúc trên toàn bộ nến M1 của D (< 1 giây, không cần bộ đệm)."""
    return structure(D.o, D.h, D.l, D.c, mbr_of(D.h, D.l, D.seg), D.seg, K, mode)
