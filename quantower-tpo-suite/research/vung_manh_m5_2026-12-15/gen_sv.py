#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_sv.py — sinh mốc họ S (điểm quay đầu zigzag M1, θ = 1,0 U) và họ V (volume profile kỳ đã đóng).
Hợp đồng: KE-HOACH-DO.md §2–§3. Đầu ra: levels_S.pkl, levels_V.pkl trong lib.CACHE (không ghi vào repo).

Mọi hàm tính chỉ đọc các mảng của đối tượng dữ liệu `d` (lib.Data hoặc bản cắt `truncate(d, n)`),
nên test không-nhìn-trước có thể chạy lại đúng các hàm này trên dữ liệu đã cắt.
"""
import os, sys, time, math, datetime as _dt
from types import SimpleNamespace
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
from numba import njit
from scipy.signal import find_peaks

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'hop_luu_sr_vp_2026-12-07'))
import lib                                   # noqa: E402
from hl_ref import value_area_idx            # noqa: E402  (luật 2 hàng, như StrongZones.ValueAreaIdx)

TICK = 0.25            # bước giá; configure(d) đặt lại theo meta.json của bộ đệm
TPP = 4                # số tick mỗi đơn vị giá (1 / TICK, số nguyên) — đổi tick -> giá luôn là tick / TPP
ROW_TICKS = 8          # số tick mỗi hàng profile POC / VAH / VAL (NQ 8, GC 2)
THETA = 1.0
S_LIFE = 20            # phiên
LEFT_CAP = 27600       # nến M1
NY = ZoneInfo('America/New_York')
EPS = 1e-9


# ============================================================ tiện ích chung
def configure(d):
    """Đặt TICK / TPP / ROW_TICKS theo dữ liệu d (lib.Data có tick, row_ticks; bản dựng tay không có thì giữ nguyên)."""
    global TICK, TPP, ROW_TICKS
    if getattr(d, 'tick', None):
        TICK = float(d.tick); TPP = lib.tpp_of(TICK)
    if getattr(d, 'row_ticks', None):
        ROW_TICKS = int(d.row_ticks)


def seg_start(d, i):
    """Nến đầu của seg chứa nến i (seg tăng dần theo chỉ số nến)."""
    return int(np.searchsorted(d.seg, d.seg[i], side='left'))


def seg_last_sess(d, k):
    """Phiên cuối cùng (trong bảng phiên của d) cùng seg với phiên k."""
    return int(np.searchsorted(d.s_seg, d.s_seg[k], side='right') - 1)


def exp_after(d, i_known, N):
    """'Hết hạn sau N phiên' theo hợp đồng: phiên chứa i_known là phiên thứ nhất nếu i_known là nến đầu phiên."""
    k = int(d.sess[i_known])
    kk = k + N - 1 if i_known == d.s_a[k] else k + N
    return int(d.s_b[min(kk, seg_last_sess(d, k))])


def ny_hour(tsec):
    x = _dt.datetime.fromtimestamp(int(tsec), _dt.timezone.utc).astimezone(NY)
    return x.hour + x.minute / 60.0


def prof_dense(d, a, b):
    """Khối lượng theo tick của nến a..b, mảng đặc: (tick0, bid, ask)."""
    s, e = int(d.lv_ptr[a]), int(d.lv_ptr[b + 1])
    if e <= s:
        return 0, np.zeros(0), np.zeros(0)
    tk = d.lv_tick[s:e].astype(np.int64)
    t0 = int(tk.min()); m = int(tk.max()) - t0 + 1
    bid = np.bincount(tk - t0, weights=d.lv_bid[s:e].astype(np.float64), minlength=m)
    ask = np.bincount(tk - t0, weights=d.lv_ask[s:e].astype(np.float64), minlength=m)
    return t0, bid, ask


def truncate(d, n):
    """Bản dữ liệu chỉ gồm nến 0..n-1 (dùng cho test không nhìn trước). Bảng phiên cắt theo; s_vol / s_nbar
    của phiên dở được tính lại từ phần còn lại; s_U, s_thin giữ nguyên (tính từ prep)."""
    x = SimpleNamespace()
    for k in ('tick', 'row_ticks', 'tpp'):
        if hasattr(d, k): setattr(x, k, getattr(d, k))
    for k in ('t', 'o', 'h', 'l', 'c', 'v', 'bid', 'ask', 'delta', 'seg', 'sess', 'week', 'rth'):
        setattr(x, k, getattr(d, k)[:n].copy())
    e = int(d.lv_ptr[n])
    x.lv_ptr = d.lv_ptr[:n + 1].copy()
    x.lv_tick = d.lv_tick[:e].copy(); x.lv_bid = d.lv_bid[:e].copy(); x.lv_ask = d.lv_ask[:e].copy()
    S = int(np.searchsorted(d.s_a, n, side='left'))      # phiên có nến đầu < n
    for k in ('s_a', 's_b', 's_seg', 's_week', 's_vol', 's_nbar', 's_date', 's_thin', 's_U'):
        setattr(x, k, getattr(d, k)[:S].copy())
    x.s_live = -1                                       # phiên đang dở (chưa đóng) ở mép cắt
    if S and x.s_b[-1] >= n - 1 and n < len(d.t) and d.sess[n] == S - 1:
        x.s_live = S - 1
    if S and x.s_b[-1] >= n:
        x.s_b[-1] = n - 1
        x.s_vol = x.s_vol.astype(np.float64); x.s_vol[-1] = float(x.v[x.s_a[-1]:n].sum())
        x.s_nbar[-1] = n - x.s_a[-1]
    x.n = n; x.S = S
    return x


# ============================================================ họ S: zigzag
@njit(cache=True)
def zz_core(h, l, u, i0, i1, theta):
    """Zigzag chuẩn trên High/Low, ngưỡng đảo theta·u[i]. Trả (ext, conf, typ) với typ +1 = đỉnh, −1 = đáy."""
    m = i1 - i0 + 1
    ext = np.empty(m, np.int64); conf = np.empty(m, np.int64); typ = np.empty(m, np.int8)
    k = 0
    dr = 0                                   # 0 khởi động, +1 đang theo dõi đỉnh, −1 đang theo dõi đáy
    hi_px = h[i0]; hi_i = i0; lo_px = l[i0]; lo_i = i0
    for i in range(i0 + 1, i1 + 1):
        th = theta * u[i]
        if dr >= 0 and h[i] > hi_px:
            hi_px = h[i]; hi_i = i
        if dr <= 0 and l[i] < lo_px:
            lo_px = l[i]; lo_i = i
        if not (th > 0):
            continue
        top = dr >= 0 and i > hi_i and hi_px - l[i] >= th
        bot = dr <= 0 and i > lo_i and h[i] - lo_px >= th
        if top and bot:                      # chỉ xảy ra lúc khởi động: xác nhận cực trị xảy ra trước
            if hi_i < lo_i:
                bot = False
            else:
                top = False
        if top:
            ext[k] = hi_i; conf[k] = i; typ[k] = 1; k += 1
            dr = -1; lo_px = l[i]; lo_i = i
        elif bot:
            ext[k] = lo_i; conf[k] = i; typ[k] = -1; k += 1
            dr = 1; hi_px = h[i]; hi_i = i
    return ext[:k], conf[:k], typ[:k]


def zigzag(d, theta=THETA):
    """Chạy zigzag từng seg, bắt đầu ở nến đầu của phiên đầu tiên có U hữu hạn. Trả dict mảng pivot."""
    u = d.s_U[d.sess].astype(np.float64)
    E, C, T = [], [], []
    for sg in np.unique(d.seg):
        ks = np.flatnonzero((d.s_seg == sg) & np.isfinite(d.s_U))
        if len(ks) == 0:
            continue
        i0 = int(d.s_a[ks[0]])
        i1 = int(np.searchsorted(d.seg, sg, side='right') - 1)
        if i1 <= i0:
            continue
        e, c, t = zz_core(d.h, d.l, u, i0, i1, float(theta))
        E.append(e); C.append(c); T.append(t)
    if not E:
        z = np.zeros(0, np.int64)
        return dict(ext=z, conf=z, typ=z.astype(np.int8), ref=np.zeros(0), u=np.zeros(0))
    ext = np.concatenate(E); conf = np.concatenate(C); typ = np.concatenate(T)
    ref = np.where(typ == 1, d.h[ext], d.l[ext])
    return dict(ext=ext, conf=conf, typ=typ, ref=ref, u=u[conf])


def s_features(d, P, j):
    """Đặc điểm của pivot j (chỉ đọc nến ≤ conf và pivot có conf < ext_j)."""
    ext = int(P['ext'][j]); conf = int(P['conf'][j]); typ = int(P['typ'][j])
    ref = float(P['ref'][j]); U = float(P['u'][j]); sg = d.seg[ext]
    s0 = seg_start(d, ext)
    f = {}
    # nhịp đi vào: pivot liền trước cùng seg (zigzag xen kẽ nên là loại ngược)
    f['f_leg_in_u'] = abs(ref - P['ref'][j - 1]) / U if j > 0 and d.seg[P['ext'][j - 1]] == sg else np.nan
    # số giờ phía trái không có giá vượt mốc
    j0 = max(s0, ext - LEFT_CAP)
    seg_hl = d.h[j0:ext] > ref if typ == 1 else d.l[j0:ext] < ref
    nz = np.flatnonzero(seg_hl)
    nb = ext - (j0 + int(nz[-1])) if len(nz) else ext - j0
    f['f_left_h'] = min(nb, LEFT_CAP) / 60.0
    f['f_spd_out_min'] = float(conf - ext)
    f['f_rth_form'] = float(bool(d.rth[ext]))
    f['f_hour_ny'] = ny_hour(d.t[ext])
    # footprint trong Wn
    wa = max(s0, ext - 60)
    t0, bid, ask = prof_dense(d, wa, conf)
    px = (t0 + np.arange(len(bid))) / TPP
    vol = bid + ask
    if typ == 1:
        dist = ref - px                       # khoảng cách vào phía trong (≥ 0)
        push = ask - bid                      # phe đẩy vào đỉnh = mua chủ động
    else:
        dist = px - ref
        push = bid - ask
    def band(x0, x1, incl_hi=True):
        m = (dist >= x0 * U - EPS) & ((dist <= x1 * U + EPS) if incl_hi else (dist < x1 * U - EPS))
        return m
    m_tip = band(0.0, 0.10)
    m_in = (dist > 0.10 * U + EPS) & (dist <= 0.40 * U + EPS)
    v_tip = vol[m_tip].sum() / 0.10; v_in = vol[m_in].sum() / 0.30
    f['f_tip_ratio'] = v_tip / v_in if v_in > 0 else np.nan
    zv = vol[band(0.0, 0.30)].sum()
    k_ext = int(d.sess[ext])
    prev = [k for k in range(k_ext - 1, -1, -1) if d.s_seg[k] == d.s_seg[k_ext] and not d.s_thin[k]][:5]
    f['f_zone_vol'] = zv / float(np.mean(d.s_vol[prev])) if prev else np.nan
    m15 = band(0.0, 0.15)
    den = vol[m15].sum()
    f['f_tip_absorb'] = push[m15].sum() / den if den > 0 else np.nan
    ta, tb = max(wa, ext - 5), min(ext + 5, conf)
    sv = d.v[ta:tb + 1].sum()
    f['f_turn_delta'] = (typ * d.delta[ta:tb + 1].sum() / sv) if sv > 0 else np.nan
    pa, pb = max(s0, ext - 3), min(ext + 3, conf)
    ba = max(s0, ext - 3 - 240)
    base = d.v[ba:ext - 3] if ext - 3 > ba else np.zeros(0)
    med = float(np.median(base)) if len(base) else np.nan
    f['f_vol_peak_z'] = d.v[pa:pb + 1].max() / med if med > 0 else np.nan
    # điểm cũ quanh mốc (conf' < ext, 20 phiên gần nhất, cùng seg)
    old = (P['conf'] < ext) & (d.seg[P['conf']] == sg) & (d.sess[P['conf']] >= k_ext - (S_LIFE - 1))
    near = old & (np.abs(P['ref'] - ref) <= 0.15 * U + EPS)
    f['f_n_same'] = float(np.sum(near & (P['typ'] == typ)))
    f['f_n_opp'] = float(np.sum(near & (P['typ'] != typ)))
    f['f_u'] = U
    return f


S_FEATS = ['f_leg_in_u', 'f_left_h', 'f_spd_out_min', 'f_rth_form', 'f_hour_ny', 'f_tip_ratio', 'f_zone_vol',
           'f_tip_absorb', 'f_turn_delta', 'f_vol_peak_z', 'f_n_same', 'f_n_opp', 'f_u']


def gen_S(d):
    configure(d)
    P = zigzag(d)
    rows = []
    for j in range(len(P['ext'])):
        ext, conf = int(P['ext'][j]), int(P['conf'][j])
        ik = conf + 1
        if ik >= d.n or d.seg[ik] != d.seg[conf]:
            continue                                  # xác nhận ở nến cuối seg: không còn chỗ dùng
        ref = float(P['ref'][j]); U = float(P['u'][j]); typ = int(P['typ'][j])
        lo, hi = (ref - 0.25 * U, ref) if typ == 1 else (ref, ref + 0.25 * U)
        r = dict(fam='S', kind='piv_hi' if typ == 1 else 'piv_lo', per='', ref=ref, lo=lo, hi=hi,
                 i_known=ik, i_exp=exp_after(d, ik, S_LIFE), src_a=ext, src_b=conf, seg=int(d.seg[ext]))
        r.update(s_features(d, P, j))
        rows.append(r)
    return pd.DataFrame(rows)


# ============================================================ họ V: profile một kỳ
def row_price(rid):
    """Giá giữa hàng rid, làm tròn lên về tick: NQ (8 tick) (id·8 + 3,5) -> id·8 + 4 tick; GC (2 tick) id·2 + 0,5 -> id·2 + 1 tick."""
    return math.floor((rid * ROW_TICKS + (ROW_TICKS - 1) / 2.0) + 0.5) / TPP


def va_rows(t0, w):
    """POC / VAH / VAL theo hàng ROW_TICKS tick + VWAP theo tick. w = khối lượng đặc theo tick bắt đầu ở tick t0."""
    tk = t0 + np.arange(len(w))
    rid = tk // ROW_TICKS; r0 = int(rid[0])
    rw = np.bincount(rid - r0, weights=w)
    poc, vh, vl = value_area_idx(rw, 0.70)
    tot = w.sum()
    vwap = round(float((tk / TPP * w).sum() / tot) * TPP) / TPP
    return row_price(r0 + poc), row_price(r0 + vh), row_price(r0 + vl), vwap


def box2(w, hs):
    """Lọc hộp nửa rộng hs (tổng, đệm 0 ngoài biên), áp hai lần."""
    S = w.astype(np.float64)
    n = len(S); ii = np.arange(n)
    for _ in range(2):
        cs = np.r_[0.0, np.cumsum(S)]
        S = cs[np.minimum(n, ii + hs + 1)] - cs[np.maximum(0, ii - hs)]
    return S


def _grow(S, c, cond, maxw):
    lo = c
    while lo - 1 >= 0 and c - (lo - 1) <= maxw and cond(S[lo - 1]):
        lo -= 1
    hi = c
    while hi + 1 < len(S) and (hi + 1) - c <= maxw and cond(S[hi + 1]):
        hi += 1
    return lo, hi


def hvn_lvn(t0, w, up):
    """HVN / LVN trên profile tick đã mượt. Trả list dict (kind, ref, lo, hi, f_*)."""
    out = []
    n = len(w)
    if n < 3 or not (up > 0):
        return out
    hs = max(1, int(round(0.04 * up * TPP)))
    S = box2(w, hs)
    Smax = S.max()
    if Smax <= 0:
        return out
    dist = max(1, int(round(0.25 * up * TPP)))
    maxw = int(math.floor(0.30 * up * TPP + EPS))
    pk, pr = find_peaks(S, prominence=0.15 * Smax, distance=dist)
    prom = pr['prominences']
    keep = []
    tot = w.sum()
    for p, pm in zip(pk, prom):
        h_rel = S[p] / Smax; prel = pm / S[p]
        if h_rel >= 0.35 and prel >= 0.25:
            keep.append(int(p))
            lo, hi = _grow(S, p, lambda s, th=0.80 * S[p]: s >= th, maxw)
            out.append(dict(kind='hvn', ref=(t0 + p) / TPP, lo=(t0 + lo) / TPP, hi=(t0 + hi) / TPP,
                            f_prom=prel, f_h_rel=h_rel, f_mass=w[lo:hi + 1].sum() / tot,
                            f_width_u=(hi - lo) / TPP / up, f_depth=np.nan, f_sep_u=np.nan))
    for pL, pR in zip(keep[:-1], keep[1:]):
        v = pL + int(np.argmin(S[pL:pR + 1]))
        mn = min(S[pL], S[pR])
        depth = 1.0 - S[v] / mn
        if depth >= 0.35:
            th = S[v] + 0.25 * (mn - S[v])
            lo, hi = _grow(S, v, lambda s, th=th: s <= th, maxw)
            out.append(dict(kind='lvn', ref=(t0 + v) / TPP, lo=(t0 + lo) / TPP, hi=(t0 + hi) / TPP,
                            f_prom=np.nan, f_h_rel=np.nan, f_mass=np.nan,
                            f_width_u=(hi - lo) / TPP / up, f_depth=depth, f_sep_u=(pR - pL) / TPP / up))
    return out


V_FEATS = ['f_prom', 'f_h_rel', 'f_mass', 'f_depth', 'f_sep_u', 'f_width_u', 'f_range_u', 'f_poc_pos',
           'f_va_frac', 'f_pvol', 'f_dist_close_u', 'f_u']


def period_levels(d, per, a, b, i_known, i_exp, up):
    """Mọi mốc V của kỳ [a, b]. Chỉ đọc nến a..b và bảng phiên đã đóng trước i_known."""
    t0, bid, ask = prof_dense(d, a, b)
    w = bid + ask
    if len(w) == 0 or w.sum() <= 0:
        return []
    poc, vah, val, vwap = va_rows(t0, w)
    H = float(d.h[a:b + 1].max()); L = float(d.l[a:b + 1].min()); rg = H - L
    sg = d.seg[a]
    ks = np.flatnonzero((d.s_seg == sg) & (~d.s_thin) & (d.s_b < i_known))   # phiên đã đóng, cùng seg
    ks = ks[ks != getattr(d, 's_live', -1)]                                    # (bản cắt: phiên dở chưa đóng)
    norm = float(d.s_vol[ks].mean()) if len(ks) else np.nan
    cl = float(d.c[b])
    common = dict(f_range_u=rg / up, f_poc_pos=(poc - L) / rg if rg > 0 else np.nan,
                  f_va_frac=(vah - val) / rg if rg > 0 else np.nan,
                  f_pvol=float(d.v[a:b + 1].sum()) / norm if norm > 0 else np.nan, f_u=up)
    lv = [dict(kind=k, ref=x, lo=x, hi=x, f_prom=np.nan, f_h_rel=np.nan, f_mass=np.nan, f_width_u=0.0,
               f_depth=np.nan, f_sep_u=np.nan) for k, x in (('poc', poc), ('vah', vah), ('val', val), ('vwap', vwap))]
    lv += hvn_lvn(t0, w, up)
    rows = []
    for x in lv:
        r = dict(fam='V', kind=x.pop('kind'), per=per, ref=float(x.pop('ref')), lo=float(x.pop('lo')),
                 hi=float(x.pop('hi')), i_known=int(i_known), i_exp=int(i_exp), src_a=int(a), src_b=int(b), seg=int(sg))
        r.update(x); r.update(common)
        r['f_dist_close_u'] = (r['ref'] - cl) / up
        rows.append(r)
    return rows


def v_periods(d):
    """Liệt kê các kỳ: (per, a, b, i_known, i_exp, up)."""
    out = []
    S = len(d.s_a)
    U = d.s_U
    for k in range(S):
        sg = d.s_seg[k]; last = seg_last_sess(d, k)
        a, b = int(d.s_a[k]), int(d.s_b[k])
        thin = bool(d.s_thin[k])
        # d — cả phiên k
        if not thin and d.s_nbar[k] >= 600 and k + 1 <= last and np.isfinite(U[k]) and np.isfinite(U[k + 1]):
            ik = int(d.s_a[k + 1])
            out.append(('d', a, b, ik, exp_after(d, ik, 5), float(U[k + 1])))
        # r / on — dựa trên khối rth của phiên k
        rm = np.flatnonzero(d.rth[a:b + 1])
        if not thin and np.isfinite(U[k]):
            if len(rm):
                ra, rb = a + int(rm[0]), a + int(rm[-1])
                assert rb - ra + 1 == len(rm), f'rth không liền khối ở phiên {k}'
                if len(rm) >= 300 and rb + 1 < len(d.t) and d.seg[rb + 1] == sg:
                    out.append(('r', ra, rb, rb + 1, int(d.s_b[min(k + 5, last)]), float(U[k])))
                if ra - a >= 300:
                    out.append(('on', a, ra - 1, ra, b, float(U[k])))
        # w0 / c5 / c10 — biết ở s_a[k]
        if np.isfinite(U[k]):
            fk = int(np.searchsorted(d.s_week, d.s_week[k], side='left'))   # phiên đầu tuần
            if fk < k:
                out.append(('w0', int(d.s_a[fk]), int(d.s_b[k - 1]), a, b, float(U[k])))
            for N, nm in ((5, 'c5'), (10, 'c10')):
                if k - N >= 0 and d.s_seg[k - N] == sg:
                    out.append((nm, int(d.s_a[k - N]), int(d.s_b[k - 1]), a, b, float(U[k])))
    # w — tuần đã đóng, biết ở nến đầu tuần sau (cùng seg)
    for wk in np.unique(d.s_week):
        ks = np.flatnonzero(d.s_week == wk)
        kn = ks[-1] + 1
        if len(ks) < 3 or kn >= S or d.s_seg[kn] != d.s_seg[ks[0]] or not np.isfinite(U[kn]):
            continue
        ik = int(d.s_a[kn])
        out.append(('w', int(d.s_a[ks[0]]), int(d.s_b[ks[-1]]), ik, exp_after(d, ik, 15), float(U[kn])))
    return out


def gen_V(d):
    configure(d)
    rows = []
    for per, a, b, ik, ie, up in v_periods(d):
        rows += period_levels(d, per, a, b, ik, ie, up)
    return pd.DataFrame(rows)


# ============================================================ main
def check_invariants(df, d):
    bad = []
    if not ((df.lo <= df.ref + EPS) & (df.ref <= df.hi + EPS)).all(): bad.append('lo<=ref<=hi')
    if not np.allclose(df.ref * TPP, np.round(df.ref * TPP)): bad.append('ref*TPP nguyên')
    if not (df.i_known <= df.i_exp).all(): bad.append('i_known<=i_exp')
    if not (d.seg[df.i_known.values] == d.seg[df.i_exp.values]).all(): bad.append('seg(i_known)==seg(i_exp)')
    if not (d.seg[df.i_known.values] == df.seg.values).all(): bad.append('seg cột')
    if not (df.src_b < df.i_known).all(): bad.append('src_b<i_known')
    seg_end = np.array([np.searchsorted(d.seg, s, side='right') - 1 for s in df.seg])
    if not (df.i_exp.values <= seg_end).all(): bad.append('i_exp<=cuối seg')
    return bad


def main():
    t0 = time.time()
    d = lib.load()
    configure(d)
    print(f'tick {TICK} (TPP {TPP}), hàng profile {ROW_TICKS} tick')
    S = gen_S(d); t1 = time.time()
    V = gen_V(d); t2 = time.time()
    for nm, df in (('S', S), ('V', V)):
        df['i_known'] = df.i_known.astype(np.int64); df['i_exp'] = df.i_exp.astype(np.int64)
        bad = check_invariants(df, d)
        print(f'{nm}: {len(df)} mốc, bất biến: {"OK" if not bad else "SAI " + str(bad)}')
        df.to_pickle(os.path.join(lib.CACHE, f'levels_{nm}.pkl'))
    print(f'thời gian: S {t1 - t0:.1f}s, V {t2 - t1:.1f}s')
    return S, V


if __name__ == '__main__':
    main()
