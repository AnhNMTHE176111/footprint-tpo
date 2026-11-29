"""Nạp nến M1 (file 90 ngày) + đặc trưng nền trượt (chỉ dùng các nến TRƯỚC nến đang xét)."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); DF = os.path.join(HERE, '../../../data-export/data-footprint/')
FILES = {'GC': 'fp_GCZ26_XCEC_Time_20260811-20261109_90d_bars.csv', 'NQ': 'fp_NQZ26_XCME_Time_20260826-20261124_90d_bars.csv'}
SINCE = {'GC': '2026-08-11', 'NQ': '2026-09-14'}      # NQZ26 trước 14/09 chưa là hợp đồng chính (mỏng)
NS = (5, 10, 15, 20, 30, 50, 100)
def load(sym, mins=1):
    b = pd.read_csv(DF + FILES[sym], parse_dates=['datetime'], usecols=['datetime', 'open', 'high', 'low', 'close', 'bid_vol', 'ask_vol', 'volume', 'delta'])
    b = b[(b.datetime >= SINCE[sym]) & (b.volume > 0)].rename(columns={'datetime': 't'}).sort_values('t')
    if mins != 1:
        g = b.groupby(b.t.dt.floor(f'{mins}min'))
        b = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), bid_vol=g.bid_vol.sum(), ask_vol=g.ask_vol.sum(), volume=g.volume.sum(), delta=g.delta.sum())).reset_index()
    b = b.reset_index(drop=True)
    b['ad'] = b.delta.abs(); b['dp'] = b.delta / b.volume; b['pc'] = b.close.shift(1)
    for n in NS:
        r = b.ad.shift(1).rolling(n, min_periods=min(n, 5))
        b[f'mad{n}'] = r.mean(); b[f'med{n}'] = r.median(); b[f'max{n}'] = r.max(); b[f'sd{n}'] = b.delta.shift(1).rolling(n, min_periods=min(n, 5)).std()
        rv = b.volume.shift(1).rolling(n, min_periods=min(n, 5)); b[f'mv{n}'] = rv.mean(); b[f'medv{n}'] = rv.median()
        b[f'p80_{n}'] = r.quantile(0.8); b[f'p90_{n}'] = r.quantile(0.9)
    return b
