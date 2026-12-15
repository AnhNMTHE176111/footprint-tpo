"""Bộ máy chấm phản ứng giá tại mốc (KE-HOACH-DO.md §4) — dùng chung cho mọi họ mốc S / V / R / C.

    python engine.py run [--fam S,V,R,C] [--modes s15,s25,s50,nat] [--near-tol 0.5]
                                           # nạp levels_*.pkl trong CACHE -> events.pkl, near.pkl, levels_all.pkl

API (dùng trong test / tab):
    A = prepare(D)                         # mảng phẳng cho lõi numba (D = lib.load() hoặc dữ liệu dựng tay)
    lv = assign_lid(levels_df)             # gộp + lid
    runs = build_runs(A, lv)               # mốc thật + K_CTL bản dời × các mode
    ev = score(A, runs)                    # bảng sự kiện
    nr = near_table(ev, lv)                # bảng lân cận
Mọi giá đều là giá đã bù chỗ nối; U của nến i = s_U[sess[i]].
"""
import os, sys, time, argparse
import numpy as np
import pandas as pd
import numba as nb

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ARM = 1.0
B = 0.10
HZ = 720
TG = (0.5, 1.0, 1.5, 2.0, 3.0)
K_CTL = 6
MODES = ('s15', 's25', 's50', 'nat')
HW = (0.15, 0.25, 0.50)
NAT_MIN, NAT_MAX, NAT_ELIG = 0.20, 0.80, 0.10
CTL_LO, CTL_HI = 0.75, 4.0
CONF_N = 12            # J0 … J0 + 12
CONF_PAD = 0.05
TICK = 0.25            # bước giá; run_cli đặt lại theo meta.json (configure)
TPP = 4                # 1 / TICK (số nguyên): mọi làm tròn giá đi qua số tick nguyên
NEAR_TOL = 0.5         # bán kính bảng lân cận (× U)
FAMS = ('S', 'V', 'R', 'C')

# cột số của lõi (thứ tự cố định)
COLS = ['run', 'i0', 'side', 'u', 'E', 'F', 'W_u', 'gapthru', 'gapin', 'touch_no', 'prev_brk', 'age_bars', 'rth0', 'hour_ny',
        'appr30_u', 'appr120_u', 'away_u', 'trend1d_u', 'trend5d_u', 'sesspos',
        'bnc_05', 'bnc_10', 'bnc_15', 'bnc_20', 'bnc_30', 'r1', 'r2', 'r3', 'mfe_u', 'depth_u', 'brk', 't_res', 'turn_ref_u',
        'cf', 'c_wait', 'c_risk_u', 'c_ext_u', 'c_r1', 'c_r2', 'c_r3', 't_brk',
        # Fail Break (KE-HOACH-FAILBREAK.md §3) — nối cuối, không dịch cột cũ
        'fb', 'fb_wait', 'fb_acc', 'fb_ext_u', 'fb_ent_u', 'fb_risk_u', 'fb_10', 'fb_20', 'fb_r1', 'fb_r2', 'fb_r3',
        'home_10', 'fbE', 'fbE_10', 'fbE_r2', 'fbE_risk_u']
FB0 = 41               # chỉ số cột 'fb'
N_RC = 12              # số nến M5 chờ nến quay lại (Jb … Jb + 12)
FB_PAD = 0.05
BK = 1.0
HZ_HOME = 1440
CI = {k: j for j, k in enumerate(COLS)}
NC = len(COLS)
_TG = np.array(TG)


def configure(tick):
    global TICK, TPP
    import lib
    TICK = float(tick); TPP = lib.tpp_of(TICK)


def cache_dir():
    import lib
    return lib.CACHE


# ============================================================================ dữ liệu phẳng
def prepare(D):
    """D có: t, o, h, l, c, seg, sess, rth, s_U, s_a, s_b, s_date, m5_o, m5_c, m5_a, m5_b. Trả dict mảng."""
    n = len(D.t)
    sess = np.asarray(D.sess, np.int64)
    seg = np.asarray(D.seg, np.int64)
    st = np.flatnonzero(np.r_[True, np.diff(seg) != 0]); en = np.r_[st[1:] - 1, n - 1]
    seg_lo = np.repeat(st, en - st + 1).astype(np.int64)
    seg_hi = np.repeat(en, en - st + 1).astype(np.int64)
    ny = pd.DatetimeIndex(pd.to_datetime(np.asarray(D.t, np.int64), unit='s', utc=True)).tz_convert('America/New_York')
    hour = (ny.hour.values + ny.minute.values / 60.0).astype(np.float64)
    m5_a = np.asarray(D.m5_a, np.int64); m5_b = np.asarray(D.m5_b, np.int64)
    m5_of = (np.searchsorted(m5_a, np.arange(n), side='right') - 1).astype(np.int64)
    A = dict(n=n, t=np.asarray(D.t, np.int64),
             o=np.asarray(D.o, np.float64), h=np.asarray(D.h, np.float64), l=np.asarray(D.l, np.float64), c=np.asarray(D.c, np.float64),
             Ub=np.asarray(D.s_U, np.float64)[sess], seg=seg, seg_lo=seg_lo, seg_hi=seg_hi, sess=sess,
             s_a=np.asarray(D.s_a, np.int64), s_date=np.asarray(D.s_date), rth=np.asarray(D.rth).astype(np.int8), hour=hour,
             m5_of=m5_of, m5_o=np.asarray(D.m5_o, np.float64), m5_c=np.asarray(D.m5_c, np.float64), m5_a=m5_a, m5_b=m5_b,
             m5_seg=seg[m5_a])
    return A


# ============================================================================ lõi numba
@nb.njit(cache=True)
def _zone(mode, ref, lo, hi, u):
    if mode == 0:
        hw = 0.15 * u
        return ref - hw, ref + hw
    if mode == 1:
        hw = 0.25 * u
        return ref - hw, ref + hw
    if mode == 2:
        hw = 0.50 * u
        return ref - hw, ref + hw
    w = hi - lo
    cc = (lo + hi) / 2.0
    if w < NAT_MIN * u:
        return cc - 0.5 * NAT_MIN * u, cc + 0.5 * NAT_MIN * u
    if w > NAT_MAX * u:
        return cc - 0.5 * NAT_MAX * u, cc + 0.5 * NAT_MAX * u
    return lo, hi


@nb.njit(cache=True)
def _fb_one(useE, Ep, Fp, s, i0, kb, u, l, h, seg, seg_hi, m5_of, m5_c, m5_a, m5_b, m5_seg):
    """Fail Break của một sự kiện đã PHÁ (giá lật theo phía: phá = đi xuống dưới Fp).
    useE: nến quay lại phải đóng > Ep (biến thể mép gần), ngược lại > Fp (bộ chính).
    Trả (fb, wait, acc, ext_u, ent_u, risk_u, f10, f20, r1, r2, r3)."""
    nan = np.nan
    thrC = Ep if useE else Fp
    X = np.inf
    for k in range(i0, kb):
        lk = l[k] if s == 1 else -h[k]
        if lk < X: X = lk
    Jb = m5_of[kb]; sg = seg[i0]; nm5 = m5_a.shape[0]
    fin1 = False; fin2 = False
    Jr = -1
    for J in range(Jb, Jb + N_RC + 1):
        if J >= nm5 or m5_seg[J] != sg:
            return (nan, nan, nan, nan, nan, nan, nan, nan, nan, nan, nan)
        a = kb if J == Jb else m5_a[J]
        b = m5_b[J]
        for k in range(a, b + 1):
            lk = l[k] if s == 1 else -h[k]
            if lk <= Fp - BK * u:
                return (0.0, nan, nan, nan, nan, nan, 0.0, 0.0, nan, nan, nan)
            if lk < X: X = lk
            if k > kb:
                hk = h[k] if s == 1 else -l[k]
                if hk >= Ep + 1.0 * u: fin1 = True
                if hk >= Ep + 2.0 * u: fin2 = True
        if s * m5_c[J] > thrC:
            Jr = J
            break
    if Jr < 0:
        return (0.0, nan, nan, nan, nan, nan, 0.0, 0.0, nan, nan, nan)
    P = s * m5_c[Jr]
    S = X - FB_PAD * u
    R = P - S
    acc = 0.0
    for J in range(m5_of[i0], Jr):
        if s * m5_c[J] < Fp: acc += 1.0
    f10 = 1.0 if fin1 else nan
    f20 = 1.0 if fin2 else nan
    r1 = nan; r2 = nan; r3 = nan
    en2 = min(m5_b[Jr] + HZ, seg_hi[i0])
    for k in range(m5_b[Jr] + 1, en2 + 1):
        lk = l[k] if s == 1 else -h[k]
        if lk <= S:
            if r1 != r1: r1 = -1.0
            if r2 != r2: r2 = -1.0
            if r3 != r3: r3 = -1.0
            if f10 != f10: f10 = 0.0
            if f20 != f20: f20 = 0.0
            break
        hk = h[k] if s == 1 else -l[k]
        if r1 != r1 and hk >= P + 1.0 * R: r1 = 1.0
        if r2 != r2 and hk >= P + 2.0 * R: r2 = 2.0
        if r3 != r3 and hk >= P + 3.0 * R: r3 = 3.0
        if f10 != f10 and hk >= Ep + 1.0 * u: f10 = 1.0
        if f20 != f20 and hk >= Ep + 2.0 * u: f20 = 1.0
        if r3 == r3 and f20 == f20:
            break
    return (1.0, float(Jr - Jb), acc, (Fp - X) / u, (P - Fp) / u, R / u, f10, f20, r1, r2, r3)


@nb.njit(cache=True)
def _failbreak(out, row, i0, s, Ep, Fp, u, l, h, seg, seg_hi, m5_of, m5_c, m5_a, m5_b, m5_seg):
    """Ghi các cột Fail Break (FB0 …) cho sự kiện out[row] (đã có bnc_10, t_brk)."""
    nan = np.nan
    # home_10: cuộc đua E' + 1 U trước F' − 1 U, hạn HZ_HOME
    end = min(i0 + HZ_HOME, seg_hi[i0])
    home = nan
    for k in range(i0, end + 1):
        lk = l[k] if s == 1 else -h[k]
        if lk <= Fp - BK * u:
            home = 0.0
            break
        if k > i0:
            hk = h[k] if s == 1 else -l[k]
            if hk >= Ep + 1.0 * u:
                home = 1.0
                break
    out[row, FB0 + 11] = home
    b10 = out[row, 21]
    if b10 != b10:
        return
    if b10 == 1.0:
        out[row, FB0 + 0] = 0.0; out[row, FB0 + 6] = 0.0; out[row, FB0 + 7] = 0.0
        out[row, FB0 + 12] = 0.0; out[row, FB0 + 13] = 0.0
        return
    kb = i0 + int(out[row, 40])
    r = _fb_one(False, Ep, Fp, s, i0, kb, u, l, h, seg, seg_hi, m5_of, m5_c, m5_a, m5_b, m5_seg)
    for j in range(11):
        out[row, FB0 + j] = r[j]
    q = _fb_one(True, Ep, Fp, s, i0, kb, u, l, h, seg, seg_hi, m5_of, m5_c, m5_a, m5_b, m5_seg)
    out[row, FB0 + 12] = q[0]; out[row, FB0 + 13] = q[6]; out[row, FB0 + 14] = q[9]; out[row, FB0 + 15] = q[5]


@nb.njit(cache=True)
def _event(out, row, run, i0, s, zlo, zhi, u, ref, ik, arm_i, ext, touch_no, prev_brk,
           o, h, l, c, seg, seg_lo, seg_hi, sess, s_a, rth, hour, m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa):
    """Ghi một sự kiện vào out[row]. Giá được 'lật' theo phía: side +1 dùng (l, h), side −1 dùng (−h, −l) ⇒ một công thức.
    Trả 1 nếu thủng / nhảy qua vùng (để đếm prev_brk)."""
    nan = np.nan
    for j in range(out.shape[1]):
        out[row, j] = nan
    E = zhi if s == 1 else zlo
    F = zlo if s == 1 else zhi
    W = zhi - zlo
    Ep = s * E
    Fp = s * F
    refp = s * ref
    end = min(i0 + HZ, seg_hi[i0])
    slo = seg_lo[i0]
    out[row, 0] = run; out[row, 1] = i0; out[row, 2] = s; out[row, 3] = u
    out[row, 4] = E; out[row, 5] = F; out[row, 6] = W / u
    gap = (s == 1 and h[i0] < zlo) or (s == -1 and l[i0] > zhi)
    out[row, 7] = 1.0 if gap else 0.0
    out[row, 8] = 1.0 if s * o[i0] < Ep else 0.0
    out[row, 9] = touch_no; out[row, 10] = prev_brk; out[row, 11] = i0 - ik
    out[row, 12] = rth[i0]; out[row, 13] = hour[i0]
    if i0 - 31 >= slo:
        out[row, 14] = s * (c[i0 - 31] - c[i0 - 1]) / u
    if i0 - 121 >= slo:
        out[row, 15] = s * (c[i0 - 121] - c[i0 - 1]) / u
    out[row, 16] = (ext - Ep) / u
    if i0 - 1 - 1380 >= slo:
        out[row, 17] = s * (c[i0 - 1] - c[i0 - 1 - 1380]) / u
    if i0 - 1 - 6900 >= slo:
        out[row, 18] = s * (c[i0 - 1] - c[i0 - 1 - 6900]) / u
    sa = s_a[sess[i0]]
    if i0 - sa >= 5:
        sl = l[sa]; sh = h[sa]
        for k in range(sa + 1, i0):
            if l[k] < sl: sl = l[k]
            if h[k] > sh: sh = h[k]
        if sh > sl:
            out[row, 19] = (ref - sl) / (sh - sl)
    # ---- quay đầu so với ref (không phụ thuộc thủng)
    m = -h[i0] if s == -1 else l[i0]
    im = i0
    for k in range(i0, end + 1):
        lk = l[k] if s == 1 else -h[k]
        hk = h[k] if s == 1 else -l[k]
        if lk < m:
            m = lk; im = k
        elif k > im and hk - m >= 1.0 * u:
            out[row, 32] = (m - refp) / u
            break
    if gap:
        for j in range(20, 28):
            out[row, j] = 0.0 if j < 25 else -1.0
        out[row, 28] = 0.0
        out[row, 29] = (Ep - (l[i0] if s == 1 else -h[i0])) / u
        out[row, 30] = 1.0; out[row, 31] = 0.0; out[row, 33] = 0.0; out[row, 40] = 0.0
        _failbreak(out, row, i0, s, Ep, Fp, u, l, h, seg, seg_hi, m5_of, m5_c, m5_a, m5_b, m5_seg)
        return 1
    # ---- kết quả đánh ngược tại E
    thr = W + B * u
    bnc = np.full(5, nan)
    rr = np.full(3, nan)
    mfe = 0.0; depth = 0.0; depth_done = False
    brk = 0; tres = nan
    for k in range(i0, end + 1):
        lk = l[k] if s == 1 else -h[k]
        adv = Ep - lk
        if adv >= thr:
            if not depth_done and adv > depth: depth = adv
            brk = 1
            out[row, 40] = k - i0
            if tres != tres: tres = k - i0
            for q in range(5):
                if bnc[q] != bnc[q]: bnc[q] = 0.0
            for q in range(3):
                if rr[q] != rr[q]: rr[q] = -1.0
            break
        if k > i0:
            hk = h[k] if s == 1 else -l[k]
            fav = hk - Ep
            if fav > mfe: mfe = fav
            for q in range(5):
                if bnc[q] != bnc[q] and fav >= TGa[q] * u: bnc[q] = 1.0
            for q in range(3):
                if rr[q] != rr[q] and fav >= (q + 1) * thr: rr[q] = q + 1.0
            if not depth_done and fav >= 1.0 * u:
                depth_done = True
                if tres != tres: tres = k - i0
        if not depth_done and adv > depth: depth = adv
    for q in range(5): out[row, 20 + q] = bnc[q]
    for q in range(3): out[row, 25 + q] = rr[q]
    out[row, 28] = mfe / u; out[row, 29] = depth / u; out[row, 30] = brk; out[row, 31] = tres
    # ---- xác nhận nến M5
    J0 = m5_of[i0]; sg = seg[i0]; nm5 = m5_a.shape[0]
    low_since = np.inf
    cf = 0.0
    for J in range(J0, J0 + CONF_N + 1):
        if J >= nm5 or m5_seg[J] != sg:
            break
        a = max(i0, m5_a[J]); b = m5_b[J]
        mJ = np.inf
        for k in range(a, b + 1):
            lk = l[k] if s == 1 else -h[k]
            if lk < mJ: mJ = lk
        if mJ < low_since: low_since = mJ
        cc = s * m5_c[J]; oo = s * m5_o[J]
        if cc < Fp - B * u:
            break
        if mJ <= Ep and cc > Ep and cc > oo:
            cf = 1.0
            ce = cc; cs = low_since - CONF_PAD * u; risk = ce - cs
            out[row, 34] = J - J0; out[row, 35] = risk / u; out[row, 36] = (ce - Ep) / u
            cr = np.full(3, nan)
            en2 = min(b + HZ, seg_hi[i0])
            for k in range(b + 1, en2 + 1):
                lk = l[k] if s == 1 else -h[k]
                if lk <= cs:
                    for q in range(3):
                        if cr[q] != cr[q]: cr[q] = -1.0
                    break
                hk = h[k] if s == 1 else -l[k]
                for q in range(3):
                    if cr[q] != cr[q] and hk >= ce + (q + 1) * risk: cr[q] = q + 1.0
                if cr[2] == cr[2]:
                    break
            for q in range(3): out[row, 37 + q] = cr[q]
            break
    out[row, 33] = cf
    _failbreak(out, row, i0, s, Ep, Fp, u, l, h, seg, seg_hi, m5_of, m5_c, m5_a, m5_b, m5_seg)
    return brk


@nb.njit(cache=True)
def _scan(out, pos, fill, run, ref, lo, hi, ik, ie, mode,
          o, h, l, c, Ub, seg, seg_lo, seg_hi, sess, s_a, rth, hour, m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa):
    """Máy trạng thái chạm của một (mốc, mode). Trả số sự kiện; fill ⇒ ghi vào out từ dòng pos."""
    n = 0
    armed = False; s = 0; arm_i = -1; ext = 0.0; prev_brk = 0
    for i in range(ik, ie + 1):
        u = Ub[i]
        if u != u:
            armed = False
            continue
        zlo, zhi = _zone(mode, ref, lo, hi, u)
        if not armed:
            if l[i] - zhi >= ARM * u:
                armed = True; s = 1; arm_i = i; ext = h[i]
            elif zlo - h[i] >= ARM * u:
                armed = True; s = -1; arm_i = i; ext = -l[i]
            continue
        if (s == 1 and l[i] <= zhi) or (s == -1 and h[i] >= zlo):
            if fill:
                prev_brk = 0                      # chỉ đếm lần thủng đã xảy ra trước nến i (không nhìn trước)
                for p in range(pos, pos + n):
                    tb = out[p, 40]
                    if tb == tb and out[p, 1] + tb <= i - 1:
                        prev_brk += 1
                _event(out, pos + n, run, i, s, zlo, zhi, u, ref, ik, arm_i, ext, n + 1, prev_brk,
                                   o, h, l, c, seg, seg_lo, seg_hi, sess, s_a, rth, hour, m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa)
            n += 1
            armed = False
            continue
        x = h[i] if s == 1 else -l[i]
        if x > ext: ext = x
    return n


@nb.njit(cache=True, parallel=True)
def _count_all(ref, lo, hi, ik, ie, mode, o, h, l, c, Ub, seg, seg_lo, seg_hi, sess, s_a, rth, hour,
               m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa):
    R = ref.shape[0]
    cnt = np.zeros(R, np.int64)
    dummy = np.zeros((1, NC), np.float64)
    for r in nb.prange(R):
        cnt[r] = _scan(dummy, 0, False, r, ref[r], lo[r], hi[r], ik[r], ie[r], mode[r],
                       o, h, l, c, Ub, seg, seg_lo, seg_hi, sess, s_a, rth, hour, m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa)
    return cnt


@nb.njit(cache=True, parallel=True)
def _fill_all(out, off, ref, lo, hi, ik, ie, mode, o, h, l, c, Ub, seg, seg_lo, seg_hi, sess, s_a, rth, hour,
              m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa):
    R = ref.shape[0]
    for r in nb.prange(R):
        if off[r + 1] > off[r]:
            _scan(out, off[r], True, r, ref[r], lo[r], hi[r], ik[r], ie[r], mode[r],
                  o, h, l, c, Ub, seg, seg_lo, seg_hi, sess, s_a, rth, hour, m5_of, m5_o, m5_c, m5_a, m5_b, m5_seg, TGa)


def _data_args(A):
    return (A['o'], A['h'], A['l'], A['c'], A['Ub'], A['seg'], A['seg_lo'], A['seg_hi'], A['sess'], A['s_a'], A['rth'], A['hour'],
            A['m5_of'], A['m5_o'], A['m5_c'], A['m5_a'], A['m5_b'], A['m5_seg'], _TG)


# ============================================================================ mốc, đối chứng, chạy
def assign_lid(levels):
    """Gộp bảng mốc (đã nối) và gán lid = số thứ tự toàn cục (theo thứ tự dòng)."""
    lv = levels.reset_index(drop=True).copy()
    lv['lid'] = np.arange(len(lv), dtype=np.int64)
    if 'per' not in lv: lv['per'] = ''
    lv['per'] = lv['per'].fillna('').astype(str)
    for k in ('i_known', 'i_exp', 'src_a', 'src_b', 'seg'):
        if k in lv: lv[k] = lv[k].astype(np.int64)
    return lv


def controls(lid, ref, lo, hi, U_known):
    """K_CTL bản dời của một mốc: trả list (cid, shift_u, ref', lo', hi')."""
    rng = np.random.default_rng(1_000_003 * (int(lid) + 1))
    x = rng.uniform(CTL_LO, CTL_HI, K_CTL)
    sg = np.where(rng.random(K_CTL) < 0.5, -1.0, 1.0)
    out = []
    rt = round(ref * TPP)
    for q in range(K_CTL):
        dt = round(sg[q] * x[q] * U_known * TPP)          # lượng dời, số tick nguyên
        d = dt / TPP
        out.append((q + 1, float(sg[q] * x[q]), (rt + dt) / TPP, lo + d, hi + d))
    return out


def build_runs(A, lv, modes=MODES, ctl=True):
    """Mỗi mốc thật (U tại i_known hữu hạn) + K_CTL bản dời, × mode. Trả DataFrame runs."""
    Ub = A['Ub']
    rows = []
    mcode = {m: j for j, m in enumerate(MODES)}
    for r in lv.itertuples(index=False):
        Uk = Ub[r.i_known]
        if not np.isfinite(Uk):
            continue
        vers = [(0, 0.0, float(r.ref), float(r.lo), float(r.hi))]
        if ctl:
            vers += controls(r.lid, float(r.ref), float(r.lo), float(r.hi), Uk)
        nat_ok = (r.hi - r.lo) >= NAT_ELIG * Uk
        for m in modes:
            if m == 'nat' and not nat_ok:
                continue
            for cid, sh, rf, lo, hi in vers:
                rows.append((r.lid, cid, sh, mcode[m], rf, lo, hi, r.i_known, r.i_exp))
    runs = pd.DataFrame(rows, columns=['lid', 'cid', 'shift_u', 'mcode', 'ref', 'lo', 'hi', 'i_known', 'i_exp'])
    runs['ctl'] = (runs.cid > 0).astype(np.int8)
    return runs


def score(A, runs, lv=None):
    """Chấm mọi run -> bảng sự kiện (cột COLS + định danh). lv (nếu có) để gắn fam / kind / per."""
    ref = runs.ref.values.astype(np.float64); lo = runs.lo.values.astype(np.float64); hi = runs.hi.values.astype(np.float64)
    ik = runs.i_known.values.astype(np.int64); ie = np.minimum(runs.i_exp.values.astype(np.int64), A['n'] - 1)
    mode = runs.mcode.values.astype(np.int64)
    da = _data_args(A)
    cnt = _count_all(ref, lo, hi, ik, ie, mode, *da)
    off = np.r_[0, np.cumsum(cnt)].astype(np.int64)
    out = np.empty((int(off[-1]), NC), np.float64)
    _fill_all(out, off, ref, lo, hi, ik, ie, mode, *da)
    ev = pd.DataFrame(out, columns=COLS)
    run = ev.run.values.astype(np.int64)
    ev['eid'] = np.arange(len(ev), dtype=np.int64)
    ev['lid'] = runs.lid.values[run].astype(np.int64)
    ev['parent'] = ev['lid']
    ev['ctl'] = runs.ctl.values[run]
    ev['cid'] = runs.cid.values[run].astype(np.int8)
    ev['shift_u'] = runs.shift_u.values[run]
    ev['mode'] = pd.Categorical(np.array(MODES)[runs.mcode.values[run]], categories=list(MODES))
    ev['ref'] = ref[run]
    for k in ('i0', 'side', 'gapthru', 'gapin', 'touch_no', 'prev_brk', 'age_bars', 'rth0', 'brk', 'cf'):
        ev[k] = ev[k].astype(np.int64 if k in ('i0', 'age_bars') else np.int32)
    i0 = ev.i0.values
    ev['t0'] = A['t'][i0]
    ev['sess0'] = A['sess'][i0]
    ev['date'] = A['s_date'][ev.sess0.values]
    ev['seg'] = A['seg'][i0]
    if lv is not None:
        m = lv.set_index('lid')
        for k in ('fam', 'kind', 'per'):
            ev[k] = m[k].reindex(ev.lid.values).values
    first = ['eid', 'lid', 'parent', 'ctl', 'cid', 'shift_u', 'mode', 'fam', 'kind', 'per', 'ref', 'i0', 't0', 'date', 'sess0', 'seg']
    first = [k for k in first if k in ev]
    rest = [k for k in COLS if k not in ('run', 'i0')]
    return ev[first + rest + ['run']].reset_index(drop=True)


# ============================================================================ bảng lân cận
@nb.njit(cache=True)
def _near_count(eref, eu, ei0, epar, lref, lik, lie, llid, fill, o_eid, o_lid, o_d, eids, tol):
    n = 0
    L = lref.shape[0]
    for e in range(eref.shape[0]):
        r = eref[e]; w = tol * eu[e]
        a = np.searchsorted(lref, r - w - 1.0)
        for j in range(a, L):
            d = lref[j] - r
            if d > w: break
            if d < -w: continue
            if llid[j] == epar[e]: continue
            if lik[j] < ei0[e] and ei0[e] <= lie[j]:
                if fill:
                    o_eid[n] = eids[e]; o_lid[n] = llid[j]; o_d[n] = d / eu[e]
                n += 1
    return n


def near_table(ev, lv, A=None, tol=None):
    """Sự kiện mode s25 / nat × mốc thật khác (khác parent) còn hạn tại i0 (i_known < i0 ≤ i_exp), |Δref| ≤ tol·u (mặc định 0,5)."""
    tol = NEAR_TOL if tol is None else float(tol)
    e = ev[ev['mode'].isin(['s25', 'nat'])]
    lvs = lv.sort_values('ref', kind='stable')
    args = (e.ref.values.astype(np.float64), e.u.values.astype(np.float64), e.i0.values.astype(np.int64), e.parent.values.astype(np.int64),
            lvs.ref.values.astype(np.float64), lvs.i_known.values.astype(np.int64), lvs.i_exp.values.astype(np.int64), lvs.lid.values.astype(np.int64))
    z = np.zeros(1, np.int64); zf = np.zeros(1)
    n = _near_count(*args, False, z, z, zf, e.eid.values.astype(np.int64), tol)
    oe = np.empty(n, np.int64); ol = np.empty(n, np.int64); od = np.empty(n)
    _near_count(*args, True, oe, ol, od, e.eid.values.astype(np.int64), tol)
    return pd.DataFrame(dict(eid=oe.astype(np.int32), lid_other=ol.astype(np.int32), d_u=od.astype(np.float32)))


# ============================================================================ CLI
def load_levels(fams, cache):
    parts = []
    for f in fams:
        p = os.path.join(cache, 'levels_%s.pkl' % f)
        if os.path.exists(p):
            x = pd.read_pickle(p)
            x['fam'] = f if 'fam' not in x else x['fam']
            parts.append(x)
            print('  nạp %s: %d mốc' % (os.path.basename(p), len(x)))
        else:
            print('  THIẾU %s — bỏ qua' % os.path.basename(p))
    return assign_lid(pd.concat(parts, ignore_index=True, sort=False))


def run_cli(fams, modes=MODES, near_tol=None):
    import lib
    cache = lib.CACHE
    t0 = time.time()
    D = lib.load(); A = prepare(D)
    configure(D.tick)
    print('  tick %s (TPP %d) · mode %s · bán kính lân cận %s U' % (TICK, TPP, ','.join(modes), NEAR_TOL if near_tol is None else near_tol))
    lv = load_levels(fams, cache)
    Uk = A['Ub'][lv.i_known.values]
    keep = np.isfinite(Uk)
    print('  bỏ %d mốc có U NaN tại i_known' % int((~keep).sum()))
    lv = lv[keep].reset_index(drop=True)
    t1 = time.time()
    runs = build_runs(A, lv, modes)
    t2 = time.time()
    ev = score(A, runs, lv)
    t3 = time.time()
    nr = near_table(ev, lv, tol=near_tol)
    t4 = time.time()
    ev.drop(columns=['run']).to_pickle(os.path.join(cache, 'events.pkl'))
    nr.to_pickle(os.path.join(cache, 'near.pkl'))
    lv.to_pickle(os.path.join(cache, 'levels_all.pkl'))
    t5 = time.time()
    print('mốc thật %d · run %d · sự kiện %d · lân cận %d' % (len(lv), len(runs), len(ev), len(nr)))
    print('thời gian: nạp %.1fs · dựng run %.1fs · chấm %.1fs · lân cận %.1fs · ghi %.1fs · tổng %.1fs'
          % (t1 - t0, t2 - t1, t3 - t2, t4 - t3, t5 - t4, t5 - t0))
    tb = ev.groupby(['fam', 'mode', 'ctl'], observed=True).size().unstack('ctl').fillna(0).astype(int)
    print(tb.to_string())
    return ev, nr, lv


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--fam', default='S,V,R,C')
    ap.add_argument('--modes', default=','.join(MODES))
    ap.add_argument('--near-tol', type=float, default=NEAR_TOL)
    a = ap.parse_args()
    modes = tuple(m.strip() for m in a.modes.split(',') if m.strip())
    assert all(m in MODES for m in modes), 'mode phải thuộc %s' % (MODES,)
    run_cli([f.strip() for f in a.fam.split(',') if f.strip()], modes, a.near_tol)
