import sys, numpy as np, pandas as pd, vapsim
pd.set_option('display.width', 250)
BANDS = [(8, 16), (20, 35), (12, 24), (10, 20), (16, 30)]
PTS = [('NQ', 1, '2026-11-06 07:39'), ('NQ', 1, '2026-11-06 09:01'), ('NQ', 1, '2026-11-06 09:27'), ('NQ', 1, '2026-11-06 10:26'), ('NQ', 1, '2026-11-06 12:32'), ('NQ', 1, '2026-11-06 14:30'), ('NQ', 1, '2026-11-06 21:59'),
       ('GC', 1, '2026-11-05 08:37'), ('GC', 1, '2026-11-05 14:00'), ('GC', 1, '2026-11-05 21:59'), ('GC', 1, '2026-11-06 08:00'), ('GC', 1, '2026-11-06 14:00'), ('GC', 1, '2026-11-06 21:59'),
       ('GC18', 5, '2026-11-18 12:15'), ('GC18', 5, '2026-11-18 14:20'), ('GC18', 1, '2026-11-18 14:20')]
cache = {}
rows = []
for sym, mins, ts in PTS:
    if (sym, mins) not in cache:
        B = vapsim.bars(sym, mins); S = vapsim.Sim(B.high.values, B.low.values)
        cache[(sym, mins)] = (B, S, {b: S.run(*b) for b in BANDS})
    B, S, R = cache[(sym, mins)]
    i = int(np.searchsorted(B.t.values, np.datetime64(pd.Timestamp(ts)), side='right')) - 1   # nến cuối <= ts
    w = B.iloc[max(0, i - 50):i]   # 50 nến đóng trước nến i
    r = dict(ma=sym, khung=mins, utc=ts, bien_do_TB=round((w.high - w.low).mean(), 1))
    for m in (1, 2, 4, 8): r[f'hang@m{m}'] = round(S.avg(i - 1, m), 1)
    for b in BANDS:
        fresh = sorted({S.settle(i - 1, m0, *b) for m0 in (1, 2, 4, 8, 20, 50)})
        ok = [m for m in range(1, 120) if b[0] <= S.avg(i - 1, m) <= b[1]]
        r[f'{b[0]}-{b[1]}'] = f"{R[b][i]} | {fresh} | {ok[0]}..{ok[-1]}" if ok else f"{R[b][i]} | {fresh} | -"
    rows.append(r)
print('cot band: m theo chuoi nhan qua tu dau file | m neu bat dau tu m0 = 1,2,4,8,20,50 tai dung luc do | khoang m nam trong band')
print(pd.DataFrame(rows).to_string(index=False))
