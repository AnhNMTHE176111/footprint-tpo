"""Soi kỹ họ thắng ở fit_panel.py: |delta| so với trung bình |delta| của N nến — nền gồm/không gồm nến đang xét, SMA/EMA/Wilder,
tách buy/sell, N từ 8 đến 25, k bước 0,05."""
import sys, numpy as np, pandas as pd
from feats import load
from fit_panel import G, score
sys.stdout.reconfigure(encoding='utf-8')
B = {s: load(s) for s in ('NQ', 'GC')}
def ev(name, f, ks=[x / 20 for x in range(14, 41)]):
    r = {}
    for s in B:
        b = B[s]; base = f(b); d = G[G.sym == s].merge(pd.DataFrame(dict(t=b.t, ad=b.ad, base=base, dl=b.delta)), left_on='t_utc', right_on='t')
        r[s] = [score((d.ad >= k * d.base).fillna(False).values, d.y.values) for k in ks]
    i = max(range(len(ks)), key=lambda i: r['NQ'][i][3] + r['GC'][i][3])
    print('%-46s k=%.2f | NQ F1 %.3f (%d/%d/%d) | GC F1 %.3f (%d/%d/%d) | TB %.3f' % (name, ks[i], r['NQ'][i][3], *r['NQ'][i][:3], r['GC'][i][3], *r['GC'][i][:3], (r['NQ'][i][3] + r['GC'][i][3]) / 2))
    return r
if __name__ == '__main__':
    for n in (8, 10, 12, 13, 14, 15, 16, 17, 18, 20, 25):
        ev(f'SMA|delta| {n} nến TRƯỚC', lambda b, n=n: b.ad.shift(1).rolling(n, min_periods=5).mean())
    for n in (10, 14, 15, 16, 20):
        ev(f'SMA|delta| {n} nến GỒM nến này', lambda b, n=n: b.ad.rolling(n, min_periods=5).mean())
    for n in (10, 15, 20, 30):
        ev(f'EMA|delta| {n} (trước)', lambda b, n=n: b.ad.shift(1).ewm(span=n, adjust=False).mean())
        ev(f'EMA|delta| {n} (gồm nến này)', lambda b, n=n: b.ad.ewm(span=n, adjust=False).mean())
        ev(f'Wilder|delta| {n} (trước)', lambda b, n=n: b.ad.shift(1).ewm(alpha=1 / n, adjust=False).mean())
    for n in (15, 20):
        ev(f'|SMA delta có dấu| {n}', lambda b, n=n: b.delta.shift(1).rolling(n, min_periods=5).mean().abs(), [x / 4 for x in range(2, 40)])
        ev(f'căn TB bình phương {n} (trước)', lambda b, n=n: np.sqrt((b.delta ** 2).shift(1).rolling(n, min_periods=5).mean()), [x / 20 for x in range(8, 41)])
        def sided(b, n=n):
            pos = b.delta.clip(lower=0).shift(1).rolling(n, min_periods=5).mean(); neg = (-b.delta).clip(lower=0).shift(1).rolling(n, min_periods=5).mean()
            return pd.Series(np.where(b.delta >= 0, pos, neg), index=b.index)
        ev(f'TB phần cùng dấu {n} (buy so buy, sell so sell)', sided, [x / 10 for x in range(10, 60)])
        ev(f'SMA volume {n} (trước)', lambda b, n=n: b.volume.shift(1).rolling(n, min_periods=5).mean(), [x / 100 for x in range(6, 40)])
