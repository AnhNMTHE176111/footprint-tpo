# -*- coding: utf-8 -*-
"""Dựng trang xem TOÀN BỘ lệnh thua của bản gốc (stop-loss 3 điểm) để người học tự review: out/xem_lenh_thua.html

    python ../../quantower-tpo-suite/research/vung_manh_m5_2026-12-15/gen_rc.py C     # một lần: zone hợp lưu từng nến M30
    python ve_sl.py

Trên hình: nến M1, bóng, zone, CVD, VWAP / VA phiên trước, dấu tín hiệu, entry, SL, TP. Số thứ tự lệnh = số dòng trong out/so_sl_v0_s3.csv.
- Bóng làm theo OrderFlowBubbles.cs chế độ "Theo CORVEN" cho NQ:
    chấm đặc: hàng 8 tick (mốc lẻ), Bid hoặc Ask ≥ max(1,8 × trung vị khối lượng mỗi hàng, TB 20 nến trước; 9) và lớn hơn hẳn hai hàng kề;
    vòng to (Big Trade): cỡ lệnh chắc chắn = làm tròn lên(khối lượng / số lệnh) của mức giá, lớn hơn hẳn nhóm 8 lệnh lớn nhất mỗi ngày (5 ngày trước).
- Zone = vùng hợp lưu của SessionZones (hl_ref.py), chụp lại ở đầu mỗi nến M30 chỉ bằng dữ liệu trước đó.
- Giá trong trang đã bù chỗ nối hợp đồng; khi vẽ trừ lại để khớp giá trên chart /NQ.
"""
import json, os, sys
import numpy as np, pandas as pd
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, ctx, trig, sim, feat   # noqa: E402
from r1_mo_sl import dedup, post_mortem   # noqa: E402

S, COST, CAP = 3.0, 0.5, 4095
RAW = os.path.join(data.ROOT, 'data-export', 'data-footprint', 'fp_NQ_XCME_Time_20260618-20261215_180d.csv')


@njit(cache=True)
def dots(ptr, tick, bid, ask):
    """Chấm đặc -> (i, hàng, phía, giá trị bên nổ)."""
    n = len(ptr) - 1
    out = []
    med = np.full(20, np.nan); cnt = 0
    for i in range(n):
        a, b = ptr[i], ptr[i + 1]
        if b <= a:
            continue
        r0 = (tick[a] - 4) // 8; m = (tick[b - 1] - 4) // 8 - r0 + 1
        B = np.zeros(m + 2); A = np.zeros(m + 2)
        for x in range(a, b):
            r = (tick[x] - 4) // 8 - r0 + 1
            B[r] += bid[x]; A[r] += ask[x]
        V = B + A
        if cnt >= 5:
            thr = max(1.8 * np.mean(med[:min(cnt, 20)]), 9.0)
            for sd, X in ((1, A), (-1, B)):
                for r in range(1, m + 1):
                    if X[r] >= thr and X[r] > X[r - 1] and X[r] > X[r + 1]:
                        out.append((i, r0 + r - 1, sd, X[r]))
        med[cnt % 20] = np.median(V[V > 0]); cnt += 1
    return out


@njit(cache=True)
def big_trades(ptr, tick, bid, ask, sure):
    """Vòng to -> (i, tick, phía, cỡ, ngưỡng)."""
    n = len(ptr) - 1; win = 5 * 1380
    hist = np.zeros(CAP + 1, np.int64); total = 0
    rg = np.zeros(20); cnt = 0
    out = []
    for i in range(n):
        a, b = ptr[i], ptr[i + 1]
        if cnt >= 1380:
            k = max(1, int(np.floor(8 * min(cnt, win) / 1380 + 0.5)))
            c = 0; thr = 0
            for v in range(CAP, 0, -1):
                c += hist[v]
                if c >= k:
                    thr = v; break
            g = max(2, int(np.floor(np.mean(rg) / 8 + 0.5)))
            kept = [np.int64(0) for _ in range(0)]
            for x in a + np.argsort(-sure[a:b], kind='mergesort'):
                if sure[x] <= thr:
                    break
                far = True
                for y in kept:
                    if abs(tick[x] - tick[y]) <= g:
                        far = False
                        break
                if far:
                    kept.append(x); out.append((i, tick[x], 1 if ask[x] > bid[x] else -1, sure[x], thr))
        for x in range(a, b):
            hist[min(sure[x], CAP)] += 1
        rg[cnt % 20] = tick[b - 1] - tick[a]
        cnt += 1
        if cnt > win:
            for x in range(ptr[i - win], ptr[i - win + 1]):
                hist[min(sure[x], CAP)] -= 1
    return out


def level_trades(D, off, roll_t):
    """Cỡ lệnh chắc chắn của từng mức giá (thứ tự như D.lv_*), đọc cột trades của file xuất."""
    L = pd.read_csv(RAW, usecols=['datetime', 'price', 'volume', 'trades'])
    u, inv = np.unique(L.datetime.values, return_inverse=True)
    t = (pd.to_datetime(pd.Series(u)).values.astype('datetime64[s]').astype(np.int64))[inv]
    tk = np.rint((L.price.values + np.where(t < roll_t, off, 0.0)) * 4).astype(np.int64)
    key = t * 1000000 + tk
    o = np.argsort(key, kind='stable'); key = key[o]
    want = np.repeat(D.t, np.diff(D.lv_ptr)) * 1000000 + D.lv_tick
    j = np.searchsorted(key, want)
    assert (key[np.minimum(j, len(key) - 1)] == want).all(), 'mức giá không khớp file xuất'
    v, k = L.volume.values[o][j], L.trades.values[o][j]
    return np.where(k > 0, np.ceil(v / np.maximum(k, 1) - 1e-9), 0).astype(np.int64)


def base(D, C, N, dd, bt, A=0, Z=None):
    """Phần dữ liệu chung của trang xem lệnh: nến, delta, VWAP, mức phiên trước, bóng, zone, Order Block (chưa có lệnh).
    Trang chứa các nến A .. N − 1; mọi chỉ số nến trong trang (kể cả trong dd, bt do nơi gọi đưa vào) tính từ nến A."""
    off = float(D.meta['ROLL_OFFSET']); roll_t = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    q = lambda x: np.rint(np.asarray(x, float) * 4)
    o, h, l, c = (q(x[A:N]).astype(int) for x in (D.o, D.h, D.l, D.c))
    pc = np.r_[0, c[:-1]]
    nul = lambda a: [None if not np.isfinite(v) else int(v) for v in a]
    ses = D.sess[A:N]; s0 = np.flatnonzero(np.r_[True, np.diff(ses) != 0])
    last = np.r_[s0[1:], N - A] - 1
    Z = pd.read_pickle(os.path.join(data.CACHE_IN['NQ'], 'levels_C.pkl')) if Z is None else Z      # Z: bảng zone khác (bản 6 vòng 5)
    Z = Z[(Z.i_known < N) & (Z.i_exp > A)]
    ob = []
    import structure
    for mins in (15, 60):
        Q = structure.build(D, mins, 5)['obs']; Q = Q[(Q.i_avail < N) & (Q.i_dead > A)]
        ob += [[mins, int(max(a - A, 0)), int(min(b, N) - A), int(q(x)), int(q(y)), int(sd)] for a, b, x, y, sd in zip(Q.i_avail, Q.i_dead, Q.lo, Q.hi, Q.side)]
    gap = np.diff(D.t[A:N]) // 60; gi = np.flatnonzero(gap != 1)
    out = dict(t0=int(D.t[A]), gap=[[int(a) + 1, int(gap[a])] for a in gi], n=N - A, roll=int(np.searchsorted(D.t, roll_t)) - A, off=int(off * 4),
               c=(c - pc).tolist(), o=(o - pc).tolist(), h=(h - np.maximum(o, c)).tolist(), l=(np.minimum(o, c) - l).tolist(),
               d=D.delta[A:N].astype(int).tolist(), v=D.v[A:N].astype(int).tolist(), vw=[None if not np.isfinite(a) else int(a) for a in q(C['vwap'][A:N]) - c],
               ses=[[int(a)] + nul(q([C[k][b + A] for k in ('pv_vah', 'pv_poc', 'pv_val', 'p_hi', 'p_lo')])) for a, b in zip(s0, last)],
               dots=[[int(v) for v in z] for z in dd], big=[[int(v) for v in z] for z in bt],
               z=[[int(max(a - A, 0)), int(b - A), int(q(x)), int(q(y)), lb if kd != 'hl' else lb.split(' · ', 1)[1]] for a, b, x, y, lb, kd in zip(Z.i_known, Z.i_exp, Z.lo, Z.hi, Z.label, Z.kind)],
               ob=ob)
    return out


def main():
    D = data.load('NQ'); C = ctx.load('NQ'); B = feat.load(D)
    off = float(D.meta['ROLL_OFFSET']); roll_t = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    dev = data.split_mask(D, 'DEV'); N = int(np.flatnonzero(dev)[-1]) + 1
    # ---- lệnh: đúng bản gốc của r1_mo_sl.py
    G = trig.load('NQ'); G = G[G.i_sig >= 0]
    G = G[dev[G.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    T = sim.run2(D, G.i_sig.values.astype(np.int64), G.side.values.astype(np.int64), S, cost=COST)
    k = dedup(T); G, T = G[k].reset_index(drop=True), T[k].reset_index(drop=True)
    P = post_mortem(D, T)
    m = T.sure.values & (T.res_p.values == 2)
    G, T, P = (x[m].reset_index(drop=True) for x in (G, T, P))
    old = pd.read_csv(os.path.join(HERE, 'out', 'so_sl_v0_s3.csv'))
    assert len(old) == len(T) and np.allclose(old.gia_vao, T.fill) and (old.tin_hieu.values == G.kind.values).all(), 'lệch với sổ lệnh thua'
    X = feat.signed(B, G.i_sig.values, G.side.values)

    # ---- bóng
    ptr = D.lv_ptr[:N + 1].astype(np.int64); tick = D.lv_tick.astype(np.int64)
    bid, ask = D.lv_bid.astype(float), D.lv_ask.astype(float)
    sure = level_trades(D, off, roll_t)
    dd = dots(ptr, tick, bid, ask); bt = big_trades(ptr, tick, bid, ask, sure)
    print(f'chấm {len(dd)} ({len(dd) / N:.2f}/nến) · vòng to {len(bt)} ({len(bt) / N * 1380:.1f}/ngày)')

    q = lambda x: np.rint(np.asarray(x, float) * 4)
    kinds = ['DIV7', 'ABS', 'EXH', 'TRAP', 'POCL', 'STKR']
    tr = []
    n0 = lambda v: None if pd.isna(v) else int(v)
    for g, w, p, x in zip(G.itertuples(), T.itertuples(), P.itertuples(), X.itertuples()):
        e = dict(ABS=lambda: [n0(g.A_i), n0(g.B_i)], DIV7=lambda: [n0(g.p1_i), n0(g.p2_i)], EXH=lambda: [n0(g.E_i)],
                 TRAP=lambda: [n0(g.X_i), int(q(g.R))], POCL=lambda: [int(q(g.bar_hi)), int(q(g.bar_lo)), int(g.dom), int(g.oth)],
                 STKR=lambda: [int(q(g.zone_lo)), int(q(g.zone_hi)), n0(g.i_zone)])[g.kind]()
        tr.append([int(g.i_sig), int(w.i_fill), int(w.i_exit_p), int(g.side), int(q(w.fill)), kinds.index(g.kind), int(g.tf),
                   n0(x.tr_15) or 0, n0(x.tr_60) or 0, n0(x.tr_240) or 0, int(p.t_tp) if p.tp_after else 0, round(float(w.mfe), 2), p.nhan, e])
    out = base(D, C, N, dd, bt); out['tr'] = tr
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    p = os.path.join(HERE, 'out', 'xem_lenh_thua.html')
    open(p, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))
    print(f'{len(tr)} lệnh thua, {len(out["z"])} zone, {N} nến -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
