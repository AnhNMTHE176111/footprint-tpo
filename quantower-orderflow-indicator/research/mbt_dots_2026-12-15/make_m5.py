"""Gộp file MBT M1 thành M5 (cùng định dạng export) cho parity C# = Python trên đúng khung M5. Ghi vào thư mục tạm (không commit dữ liệu)."""
import sys, os, pandas as pd, numpy as np
src, dst, t_from = sys.argv[1], sys.argv[2], sys.argv[3]
L = pd.read_csv(src); B = pd.read_csv(src.replace('.csv', '_bars.csv'))
L = L[L.datetime >= t_from]; B = B[B.datetime >= t_from]
key = lambda s: pd.to_datetime(s).dt.floor('5min').dt.strftime('%Y-%m-%d %H:%M:%S')
B['k'] = key(B.datetime); L['k'] = key(L.datetime)
g = B.groupby('k', sort=True)
nb = pd.DataFrame({'datetime': g.datetime.first(), 'open': g.open.first(), 'high': g.high.max(), 'low': g.low.min(), 'close': g.close.last()})
for c in B.columns:
    if c in ('bar_idx', 'datetime', 'k', 'open', 'high', 'low', 'close'): continue
    nb[c] = g[c].last() if c in ('cum_delta', 'open_interest', 'delta_finish') else (g[c].max() if c in ('max_delta', 'max_one_trade', 'poc_price', 'poc_volume') else (g[c].min() if c == 'min_delta' else g[c].sum()))
nb = nb.reset_index(drop=True); nb.insert(0, 'bar_idx', range(len(nb)))
idx = dict(zip(nb.datetime, nb.bar_idx))
gl = L.groupby(['k', 'price'], sort=True)
nl = gl[['bid_vol', 'ask_vol', 'volume', 'delta', 'trades', 'buy_trades', 'sell_trades']].sum()
nl['max_one_trade'] = gl.max_one_trade.max(); nl = nl.reset_index()
first = g.datetime.first().to_dict()
nl['datetime'] = nl.k.map(first); nl['bar_idx'] = nl.datetime.map(idx)
cols = ['bar_idx', 'datetime', 'price', 'bid_vol', 'ask_vol', 'volume', 'delta', 'trades', 'buy_trades', 'sell_trades', 'max_one_trade']
nl[cols].to_csv(dst, index=False); nb[[c for c in B.columns if c != 'k']].to_csv(dst.replace('.csv', '_bars.csv'), index=False)
print(len(nb), 'nen M5')
