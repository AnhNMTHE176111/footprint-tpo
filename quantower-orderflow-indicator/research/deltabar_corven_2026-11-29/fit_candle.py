"""Đo các họ luật trên đáp án NẾN DELTA (gt_candle.csv, GC M1). In: ngưỡng tách tốt nhất, trùng/thừa/sót, F1,
và khoảng hở giữa nến tô thấp nhất với nến không tô cao nhất (tách sạch nếu min tô > max không tô)."""
import sys, numpy as np, pandas as pd
from feats import load
sys.stdout.reconfigure(encoding='utf-8')
G = pd.read_csv('gt_candle.csv', parse_dates=['t_utc']); b = load('GC')
def feat_table():
    f = pd.DataFrame(dict(t=b.t, delta=b.delta, volume=b.volume, open=b.open, close=b.close))
    ad = b.ad
    f['|delta|'] = ad; f['|delta|/vol'] = ad / b.volume
    for n in (5, 10, 12, 14, 15, 16, 18, 20, 30, 50, 100):
        f[f'|delta| / TB|delta| {n} nến trước'] = ad / ad.shift(1).rolling(n, min_periods=5).mean()
    for n in (15, 20): f[f'|delta| / TB|delta| {n} nến gồm nến này'] = ad / ad.rolling(n, min_periods=5).mean()
    for n in (10, 15, 20, 50, 100):
        f[f'|delta| / trung vị|delta| {n}'] = ad / ad.shift(1).rolling(n, min_periods=5).median()
        f[f'|delta| / độ lệch chuẩn delta {n}'] = ad / b.delta.shift(1).rolling(n, min_periods=5).std()
        f[f'|delta| / max|delta| {n}'] = ad / ad.shift(1).rolling(n, min_periods=5).max()
        f[f'|delta| / TB volume {n}'] = ad / b.volume.shift(1).rolling(n, min_periods=5).mean()
    for n in (15, 20): f[f'|delta| / EMA|delta| {n}'] = ad / ad.shift(1).ewm(span=n, adjust=False).mean()
    med = ad.shift(1).rolling(100, min_periods=20).median(); mad = (ad.shift(1) - med).abs().rolling(100, min_periods=20).median()   # xấp xỉ ModZ của luật hiện tại
    f['ModZ(|delta|) nền 100 (luật hiện tại)'] = 0.6745 * (ad - med) / mad.replace(0, np.nan)
    return f
def evaluate(M, col):
    v = M[col].values; y = M.y.values; ok = ~np.isnan(v); v, y = v[ok], y[ok]
    best = None
    for th in np.unique(v):
        p = v >= th; tp = int((p & (y == 1)).sum()); fp = int((p & (y == 0)).sum()); fn = int((~p & (y == 1)).sum()); f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0
        if best is None or f1 > best[0]: best = (f1, th, tp, fp, fn)
    return best, v[y == 1].min(), v[y == 0].max()
if __name__ == '__main__':
    F = feat_table(); M = G.merge(F, left_on='t_utc', right_on='t', suffixes=('_gt', ''))
    M = M[np.where(M['dir'] == 'up', M.delta > 0, M.delta < 0)]     # chỉ xét nến delta cùng chiều nến (xem README: màu = dấu delta và cùng chiều nến)
    print('số nến:', len(M), '| tô:', int(M.y.sum()), '| không tô:', int((M.y == 0).sum()))
    res = []
    for c in F.columns[6:]:
        (f1, th, tp, fp, fn), mn, mx = evaluate(M, c); res.append((f1, c, th, tp, fp, fn, mn, mx))
    for f1, c, th, tp, fp, fn, mn, mx in sorted(res, reverse=True):
        print('%-44s F1 %.2f  ngưỡng >= %-7.3g trùng/thừa/sót %2d/%2d/%2d | tô thấp nhất %.2f, không tô cao nhất %.2f' % (c, f1, th, tp, fp, fn, mn, mx))
