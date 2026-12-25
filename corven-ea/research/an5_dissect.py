# -*- coding: utf-8 -*-
"""Vòng 3 — mổ lệnh thua (DEV): đường cong tỉ lệ thắng theo R:R, lệnh thua chết nhanh hay chậm,
và "bị quét stop rồi giá mới đi đúng hướng" có nhiều hơn ngẫu nhiên không."""
import sys
from an_lib import *
from numba import njit
sym = sys.argv[1] if len(sys.argv) > 1 else 'GC'
D = data.load(sym)
E = build_ev.load(sym, 'DEV'); E = E[E.R2.notna() & E.U.notna()].reset_index(drop=True)


@njit(cache=True)
def after_stop(h, l, sess, i_exit, side, tp):
    """Sau khi chạm stop ở nến i_exit: trước khi hết phiên giá có tới đích cũ không?"""
    out = np.zeros(len(i_exit), np.bool_)
    n = len(h)
    for q in range(len(i_exit)):
        j = i_exit[q]
        while j < n and sess[j] == sess[i_exit[q]]:
            if (side[q] > 0 and h[j] >= tp[q]) or (side[q] < 0 and l[j] <= tp[q]):
                out[q] = True; break
            j += 1
    return out


sets = {'mọi tín hiệu': np.ones(len(E), bool),
        'DIV7 M1': (E.kind == 'DIV7') & (E.tf == 1), 'DIV7 M5': (E.kind == 'DIV7') & (E.tf == 5),
        'DIV7 M5/M15 trong OB H1 + xu hướng H1 thuận (Setup 7)': (E.kind == 'DIV7') & E.tf.isin([5, 15]) & (E.ob_60_5 == 1) & (E.tr_60_5 == 1),
        'TRAP M5': (E.kind == 'TRAP') & (E.tf == 5), 'ABS M1': (E.kind == 'ABS') & (E.tf == 1),
        'POCL M1': (E.kind == 'POCL') & (E.tf == 1), 'STKR M1': (E.kind == 'STKR') & (E.tf == 1)}
rows = []
for nm, m in sets.items():
    g = E[np.asarray(m)]
    d = dict(tập=nm, n=len(g))
    for rr, col in ((1.0, 'x1'), (1.5, 'x15'), (2.0, 'x2'), (3.0, 'x3')):
        d[f'1:{rr:g}'] = (g[col] == 1).mean()
    for rr, col in ((1.0, 'R1'), (1.5, 'R15'), (2.0, 'R2'), (3.0, 'R3')):
        d[f'R@1:{rr:g}'] = g[col].mean()
    rows.append(d)
rows.append({'tập': 'KHÔNG lợi thế, không phí: 1/(1+RR)', 'n': 0, '1:1': 0.5, '1:1.5': 0.4, '1:2': 0.333, '1:3': 0.25})
show(pd.DataFrame(rows), f'{sym} DEV — tỉ lệ chạm đích theo R:R (stop giữ nguyên, chỉ đổi đích)')

rows = []
for nm, m in sets.items():
    g = E[np.asarray(m)]
    L = g[g.x2 == 2]                                   # lệnh chạm stop
    tp = (L.entry + L.side * 2 * L.sl_dist).values
    again = after_stop(D.h, D.l, D.sess, L.i_exit.values.astype(np.int64), L.side.values.astype(np.int64), tp)
    W = g[g.x2 == 1]
    rows.append({'tập': nm, 'n thua': len(L), 'thua trong ≤5 nến M1': (L.held <= 5).mean(), 'nến giữ (trung vị) lệnh thua': L.held.median(),
                 'nến giữ (trung vị) lệnh thắng': W.held.median(), 'thua nhưng từng lãi ≥ 1R': (L.mfe >= 1).mean(),
                 'thua nhưng từng lãi ≥ 1,5R': (L.mfe >= 1.5).mean(), 'bị quét rồi giá tới đích cũ trong phiên': again.mean()})
show(pd.DataFrame(rows), f'{sym} DEV — mổ lệnh chạm stop (R:R 1:2)')
# so sánh: lệnh ngẫu nhiên cùng khoảng stop — sau khi chạm stop, giá có tới đích cũ không?
rng = np.random.default_rng(3)
ii = rng.choice(np.flatnonzero(data.split_mask(D, 'DEV')), 60000, replace=False)
U = data.U_of(D)[ii]; ok = np.isfinite(U); ii = ii[ok]; U = U[ok]
sd = rng.choice([-1, 1], len(ii)); dist = 0.36 * U
r = bt.run(D, ii, sd, D.c[ii] - sd * dist, rr=2.0)
Lm = r['exit'] == 2
tp = r['entry'][Lm] + sd[Lm] * 2 * r['sl_dist'][Lm]
again = after_stop(D.h, D.l, D.sess, r['i_exit'][Lm], sd[Lm].astype(np.int64), tp)
print(f'\nLệnh NGẪU NHIÊN (stop ≈ 0,36U): chạm đích {np.mean(r["exit"][~np.isnan(r["R"])] == 1):.3f}; '
      f'trong số lệnh chạm stop, giá tới đích cũ trước hết phiên: {again.mean():.3f}; thua trong ≤5 nến: {(r["held"][Lm] <= 5).mean():.3f}; '
      f'thua nhưng từng lãi ≥1R: {(r["mfe"][Lm] >= 1).mean():.3f}')
