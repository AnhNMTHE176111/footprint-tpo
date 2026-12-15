"""Sinh họ mốc R (mốc giá tham chiếu) và C (vùng của thuật toán hiện tại, hl_ref.py) -> levels_R.pkl, levels_C.pkl trong CACHE.

    python gen_rc.py            # cả hai
    python gen_rc.py R | C      # một họ
    python gen_rc.py --no-c     # chỉ họ R
Bước giá đọc từ meta.json của bộ đệm (lib.Data.tick).
"""
import os, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
HL_DIR = os.path.abspath(os.path.join(HERE, '..', 'hop_luu_sr_vp_2026-12-07'))
for p in (HERE, HL_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import lib

TICK = 0.25            # đặt lại theo dữ liệu (configure)
TPP = 4
MIN_RTH = 300
MIN_ON = 300
IB_BARS = 60
C_MIN_SESS = 8
NPROC = 4


def configure(D):
    global TICK, TPP
    TICK = float(D.tick); TPP = lib.tpp_of(TICK)


# ============================================================================ họ R
def expiry(D, ik, N=None, end_of_sess=False, end_bar=None):
    """Nến cuối còn xét chạm. N phiên: i_known là nến đầu phiên q ⇒ hết phiên q + N − 1, nằm giữa phiên q ⇒ hết phiên q + N.
    Không vượt segment."""
    q = int(D.sess[ik])
    if end_bar is not None:
        last = int(end_bar)
    elif end_of_sess:
        last = int(D.s_b[q])
    else:
        k = q + N - 1 if ik == D.s_a[q] else q + N
        g = D.s_seg[q]
        k = min(k, D.S - 1)
        while D.s_seg[k] != g: k -= 1
        last = int(D.s_b[k])
    return last


def gen_R(D):
    n = D.n; Ub = D.s_U[D.sess]
    rows = []

    def add(kind, per, ref, ik, ie, a, b):
        if ik >= n or D.seg[ik] != D.seg[a] or ie < ik:
            return
        u = Ub[ik]
        rng = float(D.h[a:b + 1].max() - D.l[a:b + 1].min())
        rows.append(dict(fam='R', kind=kind, per=per, ref=float(ref), lo=float(ref), hi=float(ref), i_known=int(ik), i_exp=int(ie),
                         src_a=int(a), src_b=int(b), seg=int(D.seg[a]), f_u=float(u), f_rng_u=rng / u if np.isfinite(u) and u > 0 else np.nan))

    for k in range(D.S):
        if D.s_thin[k]:
            continue
        a, b = int(D.s_a[k]), int(D.s_b[k])
        # pdh / pdl
        ik = b + 1
        if ik < n and D.seg[ik] == D.seg[a]:
            ie = expiry(D, ik, 5)
            add('pdh', 'd', D.h[a:b + 1].max(), ik, ie, a, b)
            add('pdl', 'd', D.l[a:b + 1].min(), ik, ie, a, b)
        idx = np.flatnonzero(D.rth[a:b + 1]) + a
        if len(idx) == 0:
            continue
        r0, r1 = int(idx[0]), int(idx[-1])
        if len(idx) >= MIN_RTH:
            ik = r1 + 1
            if ik < n and D.seg[ik] == D.seg[a]:
                ie = expiry(D, ik, 5)
                add('rth_hi', 'r', D.h[idx].max(), ik, ie, r0, r1)
                add('rth_lo', 'r', D.l[idx].min(), ik, ie, r0, r1)
                add('settle', 'r', D.c[r1], ik, expiry(D, ik, 2), r1, r1)
        if r0 - a >= MIN_ON:
            add('onh', 'on', D.h[a:r0].max(), r0, b, a, r0 - 1)
            add('onl', 'on', D.l[a:r0].min(), r0, b, a, r0 - 1)
        if len(idx) >= 2:
            add('rth_open', 'r', D.o[r0], int(idx[1]), b, r0, r0)
        if len(idx) >= IB_BARS + 1:
            ib = idx[:IB_BARS]
            add('ib_hi', 'r', D.h[ib].max(), int(idx[IB_BARS]), b, int(ib[0]), int(ib[-1]))
            add('ib_lo', 'r', D.l[ib].min(), int(idx[IB_BARS]), b, int(ib[0]), int(ib[-1]))
    # tuần
    wk = D.week
    w_st = np.flatnonzero(np.r_[True, np.diff(wk) != 0]); w_en = np.r_[w_st[1:] - 1, n - 1]
    for q in range(len(w_st)):
        a, b = int(w_st[q]), int(w_en[q])
        nses = len(np.unique(D.sess[a:b + 1]))
        if nses >= 3 and q + 1 < len(w_st):
            ik = int(w_st[q + 1])
            if D.seg[ik] == D.seg[a]:
                ie = expiry(D, ik, 10)
                add('wkh', 'w', D.h[a:b + 1].max(), ik, ie, a, b)
                add('wkl', 'w', D.l[a:b + 1].min(), ik, ie, a, b)
        if not D.s_thin[D.sess[a]] and b > a:
            add('wk_open', 'w', D.o[a], a + 1, b, a, a)
    lv = pd.DataFrame(rows)
    return lv


# ============================================================================ họ C
def m30_profile(D):
    """Khối lượng theo giá của từng nến M30 (gộp bid + ask theo tick của các nến M1 con). Trả (i30, tick, vol) sắp theo (i30, tick)."""
    m30_of = np.searchsorted(D.m30_a, np.arange(D.n), side='right') - 1
    bar = np.repeat(np.arange(D.n), np.diff(D.lv_ptr))
    i30 = m30_of[bar].astype(np.int64)
    tk = D.lv_tick.astype(np.int64)
    vol = D.lv_bid.astype(np.float64) + D.lv_ask.astype(np.float64)
    t0 = tk.min(); span = int(tk.max() - t0 + 1)
    key = i30 * span + (tk - t0)
    order = np.argsort(key, kind='stable')
    key = key[order]; vol = vol[order]
    u, st = np.unique(key, return_index=True)
    v = np.add.reduceat(vol, st)
    return (u // span).astype(np.int64), (u % span + t0).astype(np.int64), v


_G = {}


def _init_worker():
    D = lib.load()
    configure(D)
    L = m30_profile(D)
    _G['D'] = D; _G['L'] = L
    _G['ptr'] = np.searchsorted(L[0], np.arange(len(D.m30_t) + 1))
    _G['cache'] = {}


def snapshot(k, g0):
    """Vùng hl_ref tại nến M30 k (đang chạy: o = h = l = c = Open, không có khối lượng theo giá của nến k). g0 = nến M30 đầu segment."""
    import hl_ref as H
    D = _G['D']; li, lt, lw = _G['L']; ptr = _G['ptr']
    T = D.m30_t
    st = g0 + H.canonical_start(T[g0:k + 1])
    o = D.m30_o[st:k + 1].astype(float).copy(); h = D.m30_h[st:k + 1].astype(float).copy()
    l = D.m30_l[st:k + 1].astype(float).copy(); c = D.m30_c[st:k + 1].astype(float).copy()
    op = float(D.m30_o[k])
    o[-1] = h[-1] = l[-1] = c[-1] = op
    a, b = ptr[st], ptr[k]
    r = H.compute(T[st:k + 1], o, h, l, c, li[a:b] - st, lt[a:b], lw[a:b], TICK, 2, now=op, cache=_G['cache'])
    z = [dict(kind='hl' if q['kind'] == 'hl' else 'hvnbox', lo=float(q['lo']), hi=float(q['hi']), side=int(q['side']), n=int(q['n']),
              ncomp=int(q['ncomp']), band=bool(q['band']), label=q['label']) for q in r['zones']]
    return k, float(r['u']), z


def _chunk(job):
    out = []
    for k, g0 in job:
        out.append(snapshot(k, g0))
    return out


def snapshots_list(D):
    js = []
    m30_seg = D.seg[D.m30_a]; m30_sess = D.sess[D.m30_a]
    for g in np.unique(m30_seg):
        ks = np.flatnonzero(m30_seg == g)
        g0 = int(ks[0])
        sf = int(D.sess[D.m30_a[g0]])
        for k in ks:
            if m30_sess[k] - sf >= C_MIN_SESS:
                js.append((int(k), g0))
    return js


def gen_C(D, nproc=NPROC, limit=None):
    js = snapshots_list(D)
    if limit: js = js[:limit]
    t0 = time.time()
    if nproc <= 1:
        _init_worker()
        res = _chunk(js)
    else:
        import multiprocessing as mp
        nch = nproc * 4
        size = (len(js) + nch - 1) // nch
        jobs = [js[i:i + size] for i in range(0, len(js), size)]
        with mp.Pool(nproc, initializer=_init_worker) as pool:
            parts = pool.map(_chunk, jobs, chunksize=1)
        res = [x for p in parts for x in p]
    print('  họ C: %d ảnh chụp M30 trong %.1fs' % (len(res), time.time() - t0))
    res.sort(key=lambda x: x[0])
    Ub = D.s_U[D.sess]
    active = {}          # khoá -> dict mốc đang mở
    done = []
    prev_k = None
    nz_hl, nz_all, wu_hl = [], [], []
    for k, u, zs in res:
        if prev_k is None or k != prev_k + 1 or D.seg[D.m30_a[k]] != D.seg[D.m30_a[prev_k]]:
            done.extend(active.values()); active = {}
        cur = {}
        for z in zs:
            key = (z['kind'], z['lo'], z['hi'])
            if key in cur:
                continue
            if key in active:
                m = active.pop(key); m['k_last'] = k; m['f_life_m30'] += 1
            else:
                m = dict(kind=z['kind'], lo=z['lo'], hi=z['hi'], k_first=k, k_last=k, f_life_m30=1, f_n=z['n'], f_ncomp=z['ncomp'],
                         f_band=int(z['band']), f_side0=z['side'], f_width_u=(z['hi'] - z['lo']) / u if u > 0 else np.nan,
                         f_u_hl=u, label=z['label'])
            cur[key] = m
        done.extend(active.values())
        active = cur
        prev_k = k
        if np.isfinite(u):
            hl = [z for z in zs if z['kind'] == 'hl']
            nz_hl.append(len(hl)); nz_all.append(len(zs)); wu_hl += [(z['hi'] - z['lo']) / u for z in hl]
    done.extend(active.values())
    rows = []
    for m in done:
        ik = int(D.m30_a[m['k_first']]); ie = int(D.m30_b[m['k_last']])
        ref = round((m['lo'] + m['hi']) / 2 * TPP) / TPP
        rows.append(dict(fam='C', kind=m['kind'], per='', ref=ref, lo=m['lo'], hi=m['hi'], i_known=ik, i_exp=ie,
                         src_a=ik, src_b=ie, seg=int(D.seg[ik]), f_n=m['f_n'], f_ncomp=m['f_ncomp'], f_band=m['f_band'],
                         f_side0=m['f_side0'], f_width_u=m['f_width_u'], f_life_m30=m['f_life_m30'], f_u=float(Ub[ik]),
                         f_u_hl=m['f_u_hl'], label=m['label']))
    lv = pd.DataFrame(rows).sort_values(['i_known', 'lo', 'kind'], kind='stable').reset_index(drop=True)
    stats = dict(n_snap=len(res), n_snap_u=len(nz_hl), hl_mean=float(np.mean(nz_hl)) if nz_hl else np.nan,
                 all_mean=float(np.mean(nz_all)) if nz_all else np.nan, w_med_u=float(np.median(wu_hl)) if wu_hl else np.nan)
    # đối chiếu SPEC §0.9: NQZ26 21/10 → 03/12
    t_a = int(pd.Timestamp('2026-10-21', tz='UTC').timestamp()); t_b = int(pd.Timestamp('2026-12-04', tz='UTC').timestamp())
    sel = [(u, zs) for k, u, zs in res if t_a <= D.m30_t[k] < t_b and np.isfinite(u)]
    if sel:
        stats['spec_n'] = len(sel)
        stats['spec_hl_mean'] = float(np.mean([sum(1 for z in zs if z['kind'] == 'hl') for u, zs in sel]))
        stats['spec_w_med_u'] = float(np.median([(z['hi'] - z['lo']) / u for u, zs in sel for z in zs if z['kind'] == 'hl']))
        stats['spec_box_mean'] = float(np.mean([sum(1 for z in zs if z['kind'] == 'hvnbox') for u, zs in sel]))
    return lv, stats


def main(which=('R', 'C')):
    D = lib.load()
    configure(D)
    print('tick %s (TPP %d) · họ %s' % (TICK, TPP, ','.join(which)))
    os.makedirs(lib.CACHE, exist_ok=True)
    if 'R' in which:
        t0 = time.time()
        R = gen_R(D)
        R.to_pickle(os.path.join(lib.CACHE, 'levels_R.pkl'))
        print('họ R: %d mốc (%.1fs)' % (len(R), time.time() - t0))
        print(R.groupby('kind').size().to_string())
    if 'C' in which:
        C, st = gen_C(D)
        C.to_pickle(os.path.join(lib.CACHE, 'levels_C.pkl'))
        print('họ C: %d mốc · %s' % (len(C), C.groupby('kind').size().to_dict()))
        print('  ảnh chụp %d (có U %d) · vùng hợp lưu TB %.2f / ảnh · tổng vùng (cả hộp HVN chờ) TB %.2f / ảnh · bề rộng hợp lưu trung vị %.3f U'
              % (st['n_snap'], st['n_snap_u'], st['hl_mean'], st['all_mean'], st['w_med_u']))
        if 'spec_n' in st:
            print('  cửa sổ SPEC §0.9 (21/10 → 03/12, %d ảnh): hợp lưu TB %.2f · bề rộng trung vị %.3f U · hộp HVN chờ TB %.2f'
                  % (st['spec_n'], st['spec_hl_mean'], st['spec_w_med_u'], st['spec_box_mean']))
        print('  bề rộng (× U tại i_known) mốc C: trung vị %.3f; tuổi thọ (ảnh M30) trung vị %d' % (C.f_width_u.median(), C.f_life_m30.median()))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    w = tuple(a.upper() for a in args) or ('R', 'C')
    if '--no-c' in sys.argv:
        w = tuple(x for x in w if x != 'C')
    main(w)
