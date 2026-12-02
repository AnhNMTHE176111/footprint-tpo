import os, pickle, tempfile, numpy as np, pandas as pd, sides, feat
def get(sym, mins):
    f = os.path.join(feat.CACHE, f'sides_{sym}_M{mins}.pkl')
    if os.path.exists(f): return pd.read_pickle(f)
    d = sides.build(sym, mins); d.to_pickle(f); return d
def cur_rule(d): return (d.has & (d.vrel >= 0.8) & (d.wrows >= 2) & (d.max3 <= 0.35)).values
EDGES = np.r_[-1e-9, np.arange(0.1, 2.01, 0.1), 2.5, 3, 4, 99]
def matched(d, mark, base, col, cols=('dstop',), edges=EDGES):
    """TB của col trên nền `base` sau khi cân lại cho cùng phân bố dstop (và các cột khác nếu có) như `mark`."""
    key = np.digitize(d.dstop.values, edges)
    for cname in cols[1:]: key = key * 100 + d[cname].values.astype(int)
    y = d[col].values.astype(float)
    km = pd.Series(key[mark]).value_counts(); tot = 0.0; w = 0.0
    bm = pd.DataFrame(dict(k=key[base], y=y[base])).groupby('k').y.mean()
    for k, cnt in km.items():
        if k in bm.index and not np.isnan(bm[k]): tot += cnt * bm[k]; w += cnt
    return tot / w if w else np.nan
def split(d, frac=0.6):
    """mốc thời gian chia train/holdout."""
    ts = np.sort(d.t.unique()); return ts[int(len(ts) * frac)]
