# -*- coding: utf-8 -*-
"""Mảng bối cảnh theo nến M1 (SPEC A2). Giá trị tại i chỉ dùng nến M1 <= i (biết lúc nến i đóng).

    python ctx.py GC        # dựng, ghi data.out_dir('GC')/ctx.npz, in số mô tả trên DEV
    python ctx.py NQ

    C = ctx.load('GC')                          # mọi mảng
    C = ctx.load('GC', ['vwap', 's15_5_trend']) # chỉ vài mảng (nhanh, nhẹ)

Kiểu dữ liệu: mọi mảng GIÁ là float64 (float32 làm hỏng so sánh bằng như l <= hi), tỉ lệ / tuổi là float32,
trạng thái là số nguyên. Không có giá trị: NaN (số thực) hoặc 0 (trend, brk_kind, ob*_kind, ob*_in, ob*_touch).
"""
import os, sys, time
import numpy as np
import pandas as pd
from numba import njit

import data
import structure
import vprofile as vp

PAIRS = ((5, 5), (15, 5), (15, 20), (60, 5), (60, 20), (240, 5))
KEEP = 5                  # số vùng còn sống giữ lại mỗi phía
IB_MIN = 60
RTH_LATE = 5              # nến đầu phiên chính trễ quá 5 phút (thiếu dữ liệu) thì không có rth_o / ib
NY_EVENING = 18 * 60      # phiên CME mở 18:00 New York


# ---------- cấu trúc

@njit(cache=True)
def zone_track(h, l, c, lo, hi, i_avail, i_dead, keep):
    """Vùng CẦU gần nhất tại mỗi nến M1 (vùng cung: gọi với giá đổi dấu). lo/hi/i_avail/i_dead theo thứ tự tạo.
    Giữ `keep` vùng còn sống mới nhất; vùng bị đẩy ra thì bỏ hẳn. -> (chỉ số vùng hoặc −1, số thứ tự lần chạm)."""
    n = len(c); nz = len(lo)
    out = np.full(n, -1, np.int64); touch = np.zeros(n, np.int32)
    slot = np.empty(keep, np.int64); cnt = np.zeros(keep, np.int32); ins = np.zeros(keep, np.bool_)
    m = 0; p = 0
    for i in range(n):
        w = 0
        for q in range(m):
            if i_dead[slot[q]] > i:
                slot[w] = slot[q]; cnt[w] = cnt[q]; ins[w] = ins[q]; w += 1
        m = w
        while p < nz and i_avail[p] <= i:
            if i_dead[p] > i:
                if m == keep:
                    for q in range(1, m):
                        slot[q - 1] = slot[q]; cnt[q - 1] = cnt[q]; ins[q - 1] = ins[q]
                    m -= 1
                slot[m] = p; cnt[m] = 0; ins[m] = False; m += 1
            p += 1
        best = -1
        for q in range(m):
            z = slot[q]
            if l[i] <= hi[z]:
                if not ins[q]:
                    cnt[q] += 1
                ins[q] = True
            else:
                ins[q] = False
            if lo[z] < c[i] and (best < 0 or hi[z] >= hi[slot[best]]):
                best = q
        if best >= 0:
            out[i] = slot[best]; touch[i] = cnt[best]
    return out, touch


def _take(x, idx, fill=np.nan):
    """x[idx], chỗ idx < 0 thì điền `fill`."""
    x = np.asarray(x)
    if len(x) == 0:
        return np.full(len(idx), fill, np.result_type(x.dtype, type(fill)))
    return np.where(idx >= 0, x[np.maximum(idx, 0)], fill)


def _struct_ctx(D, minutes, size, U):
    S = structure.build(D, minutes, size)
    B, n, t = S['bars'], D.n, D.t
    k = data.last_closed(B['avail'], n)
    k = np.where((k >= 0) & (D.seg[B['a'][np.maximum(k, 0)]] == D.seg), k, -1)
    f = {}
    f['trend'] = _take(S['trend'], k, 0).astype(np.int8)
    br = S['breaks_all']
    b = _take(S['last_brk'], k, -1).astype(np.int64)
    f['brk_kind'] = _take((br['kind'] * br['dir']).values, b, 0).astype(np.int8)
    ta = t[np.minimum(br['i_avail'].values, n - 1)].astype(np.float64)
    f['brk_age'] = ((t - _take(ta, b)) / 60.0).astype(np.float32)
    hi = f['sw_hi'] = _take(S['sw_hi'], k); lo = f['sw_lo'] = _take(S['sw_lo'], k)
    rng = np.where(hi > lo, hi - lo, np.nan)
    f['sw_pos'] = ((D.c - lo) / rng).astype(np.float32)
    for name, side in (('obD', 1), ('obS', -1)):
        z = S['obs'][S['obs']['side'] == side]
        zl, zh = z['lo'].values, z['hi'].values
        ia, idd = z['i_avail'].values, z['i_dead'].values
        if side == 1:
            idx, touch = zone_track(D.h, D.l, D.c, zl, zh, ia, idd, KEEP)
        else:
            idx, touch = zone_track(-D.l, -D.h, -D.c, -zh, -zl, ia, idd, KEEP)
        L = f[f'{name}_lo'] = _take(zl, idx); H = f[f'{name}_hi'] = _take(zh, idx)
        f[f'{name}_age'] = ((t - _take(t[ia].astype(np.float64), idx)) / 60.0).astype(np.float32)
        f[f'{name}_kind'] = _take(z['kind'].values, idx, 0).astype(np.int8)
        f[f'{name}_in'] = ((D.l <= H) & (D.h >= L)).astype(np.int8)
        f[f'{name}_dist'] = (((D.c - H) if side == 1 else (L - D.c)) / U).astype(np.float32)
        f[f'{name}_touch'] = touch
    return {f's{minutes}_{size}_{a}': x for a, x in f.items()}, S


# ---------- phiên, VWAP

@njit(cache=True)
def anchored_vwap(h, l, c, v, key):
    """VWAP neo theo `key` (về 0 khi key đổi) và độ lệch chuẩn có trọng số khối lượng của giá điển hình (h+l+c)/3.
    Cộng dồn trên giá trừ gốc để không mất chính xác."""
    n = len(c)
    vw = np.full(n, np.nan); sig = np.full(n, np.nan)
    V = 0.0; A = 0.0; Q = 0.0; ref = 0.0
    for i in range(n):
        if i == 0 or key[i] != key[i - 1]:
            V = 0.0; A = 0.0; Q = 0.0; ref = c[i]
        x = (h[i] + l[i] + c[i]) / 3.0 - ref
        V += v[i]; A += v[i] * x; Q += v[i] * x * x
        if V > 0:
            m = A / V
            vw[i] = ref + m
            sig[i] = np.sqrt(max(Q / V - m * m, 0.0))
    return vw, sig


@njit(cache=True)
def _session(o, h, l, sess, rth_min, ib_min, late):
    """sess_o/hi/lo tính tới i; rth_o, on_hi/lo, ib_hi/lo (NaN khi chưa biết)."""
    n = len(o)
    r = np.full((8, n), np.nan)
    so = sh = sl = ro = oh = ol = ih = il = np.nan
    opened = False
    for i in range(n):
        if i == 0 or sess[i] != sess[i - 1]:
            so = o[i]; sh = h[i]; sl = l[i]
            ro = np.nan; oh = np.nan; ol = np.nan; ih = np.nan; il = np.nan
            opened = False
        m = rth_min[i]
        if m >= 0 and not opened:          # nến đầu của phiên chính: sh/sl lúc này mới gồm các nến trước nó
            opened = True
            if i > 0 and sess[i] == sess[i - 1]:
                oh = sh; ol = sl
            if m <= late:
                ro = o[i]; ih = h[i]; il = l[i]
        sh = max(sh, h[i]); sl = min(sl, l[i])
        if m >= 0 and m < ib_min and ro == ro:
            ih = max(ih, h[i]); il = min(il, l[i])
        r[0, i] = so; r[1, i] = sh; r[2, i] = sl
        r[3, i] = ro; r[4, i] = oh; r[5, i] = ol
        if m >= ib_min - 1:                # nến phút thứ 60 đóng là đủ 60 phút
            r[6, i] = ih; r[7, i] = il
    return r


def ny_clock(t):
    """Giờ New York (có giờ mùa hè) -> (phút trong ngày int16, thứ theo lịch New York int8: 0 = thứ Hai … 6 = Chủ nhật)."""
    ny = pd.DatetimeIndex(pd.to_datetime(t, unit='s', utc=True)).tz_convert('America/New_York')
    return (ny.hour.values * 60 + ny.minute.values).astype(np.int16), ny.dayofweek.values.astype(np.int8)


def _session_ctx(D, U):
    n, s = D.n, D.sess
    f = {}
    atr = f['atr60'] = data.atr_ema(D.h, D.l, D.c, 60)
    f['U'] = np.asarray(U, np.float64)
    mod, dow = ny_clock(D.t)
    f['mod_ny'] = mod; f['dow'] = dow
    f['since_open'] = (np.arange(n) - D.s_a[s]).astype(np.int32)
    vw, sig = anchored_vwap(D.h, D.l, D.c, D.v, s)
    z = lambda m, sg: ((D.c - m) / np.where(sg > 1e-6, sg, np.nan)).astype(np.float32)
    f['vwap'] = vw; f['vw_sig'] = sig; f['vw_z'] = z(vw, sig)
    sl = np.full(n, np.nan)
    same = s[30:] == s[:-30]
    with np.errstate(divide='ignore', invalid='ignore'):
        sl[30:] = np.where(same, (vw[30:] - vw[:-30]) / atr[30:], np.nan)
    f['vw_slope30'] = sl.astype(np.float32)
    wv, wsig = anchored_vwap(D.h, D.l, D.c, D.v, D.week)
    f['wvwap'] = wv; f['wvw_z'] = z(wv, wsig)
    op = data.RTH_OPEN_NY[D.sym]
    m = mod.astype(np.float64)
    rm = np.where((m >= op) & (m < NY_EVENING), m - op, np.nan)
    f['rth_min'] = rm.astype(np.float32)
    r = _session(D.o, D.h, D.l, s, rm, IB_MIN, RTH_LATE)
    for k, x in zip(('sess_o', 'sess_hi', 'sess_lo', 'rth_o', 'on_hi', 'on_lo', 'ib_hi', 'ib_lo'), r):
        f[k] = x.copy()
    p1 = _prev(D.s_seg, 1)[s]
    f['p_hi'] = _take(np.maximum.reduceat(D.h, D.s_a), p1)
    f['p_lo'] = _take(np.minimum.reduceat(D.l, D.s_a), p1)
    f['p_c'] = _take(D.c[D.s_b], p1)
    return f


def _prev(seg_of, lag):
    """Chỉ số kỳ (phiên/tuần) đứng trước `lag` bậc trong cùng segment, −1 nếu không có."""
    k = np.arange(len(seg_of)) - lag
    return np.where((k >= 0) & (np.asarray(seg_of)[np.maximum(k, 0)] == seg_of), k, -1)


# ---------- volume profile

def _profile_ctx(D, U):
    f = {}
    s = D.sess
    P = vp.session_va(D)
    for name, lag in (('pv', 1), ('pv2', 2)):
        k = _prev(D.s_seg, lag)[s]
        for a in ('poc', 'vah', 'val'):
            f[f'{name}_{a}'] = _take(P[a], k)
    h1, l1, h2, l2 = f['pv_vah'], f['pv_val'], f['pv2_vah'], f['pv2_val']
    f['va_shift'] = (((h1 + l1) - (h2 + l2)) / 2.0 / U).astype(np.float32)
    # bề rộng tính cả tick hai đầu nên luôn > 0
    ov = np.maximum(np.minimum(h1, h2) - np.maximum(l1, l2) + D.tick, 0.0)
    f['va_ovl'] = (ov / (np.minimum(h1 - l1, h2 - l2) + D.tick)).astype(np.float32)
    W = vp.week_va(D)
    st, _ = vp.week_bounds(D)
    wi = np.cumsum(np.r_[0, np.diff(D.week) != 0])
    k = _prev(D.seg[st], 1)[wi]
    for a in ('poc', 'vah', 'val'):
        f[f'wk_{a}'] = _take(W[a], k)
    for a, x in vp.developing_va(D).items():
        f[f'd_{a}'] = x
    return f


# ---------- API

def build(D, return_struct=False):
    """dict mọi mảng bối cảnh theo nến M1. return_struct=True: trả thêm {(khung, size): structure.build(...)}."""
    U = data.U_of(D)
    out, st = {}, {}
    for m, sz in PAIRS:
        f, st[(m, sz)] = _struct_ctx(D, m, sz, U)
        out.update(f)
    out.update(_session_ctx(D, U))
    out.update(_profile_ctx(D, U))
    assert all(len(x) == D.n for x in out.values())
    return (out, st) if return_struct else out


def path(sym):
    return os.path.join(data.out_dir(sym), 'ctx.npz')


def save(sym, C):
    """Ghi qua file tạm rồi đổi tên, để người đọc không bao giờ thấy file dở."""
    tmp = path(sym) + '.tmp.npz'
    np.savez(tmp, **C)
    os.replace(tmp, path(sym))
    return path(sym)


def load(sym, keys=None):
    """Nạp ctx.npz (đã dựng bằng `python ctx.py <mã>`); keys = danh sách mảng cần, None = tất cả."""
    with np.load(path(sym)) as z:
        return {k: z[k] for k in (keys or z.files)}


def describe(D, C, st):
    """Số mô tả CHỈ trên DEV (phiên thuộc data.SPLITS[sym]['DEV']); tuổi thọ vùng bị cắt ở cuối DEV."""
    dev = data.split_mask(D, 'DEV')
    end = int(np.flatnonzero(dev)[-1]) + 1
    rows = []
    for (m, sz), S in st.items():
        p = f's{m}_{sz}_'
        b = S['breaks']; b = b[dev[b['i_avail'].values]]
        z = S['obs']; z = z[dev[z['i_avail'].values]]
        life = np.minimum(z['i_dead'].values, end) - z['i_avail'].values
        tr = C[p + 'trend'][dev]
        rows.append(dict(cap=f'{m},{sz}', BOS=int((b.kind == 1).sum()), CHoCH=int((b.kind == 2).sum()),
                         OB_cau=int((z.side == 1).sum()), OB_cung=int((z.side == -1).sum()),
                         tho_tv_phut=float(np.median(life)), con_song=float(np.mean(z['i_dead'].values >= end)),
                         obD_in=C[p + 'obD_in'][dev].mean(), obS_in=C[p + 'obS_in'][dev].mean(),
                         co_obD=np.isfinite(C[p + 'obD_lo'][dev]).mean(), co_obS=np.isfinite(C[p + 'obS_lo'][dev]).mean(),
                         up=np.mean(tr == 1), down=np.mean(tr == -1), zero=np.mean(tr == 0),
                         sw_pos_nan=np.isnan(C[p + 'sw_pos'][dev]).mean()))
    T = pd.DataFrame(rows).round(4)
    nan = {k: round(float(np.isnan(x[dev]).mean()), 4) for k, x in C.items()
           if x.dtype.kind == 'f' and not k.startswith('s5_') and not k.startswith('s15_')
           and not k.startswith('s60_') and not k.startswith('s240_')}
    return T, nan


def main(sym):
    D = data.load(sym)
    t0 = time.perf_counter()
    C, st = build(D, True)
    t1 = time.perf_counter()
    p = save(sym, C)
    print(f'{sym}: build {t1 - t0:.1f}s, ghi {time.perf_counter() - t1:.1f}s -> {p} '
          f'({os.path.getsize(p) / 1e6:.0f} MB, {len(C)} mảng, n = {D.n})')
    T, nan = describe(D, C, st)
    print(T.to_string(index=False))
    print('tỉ lệ NaN trên DEV:', nan)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for s in sys.argv[1:] or ['GC', 'NQ']:
        main(s)
