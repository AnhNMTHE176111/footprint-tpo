"""Đo các họ luật trên đáp án BẢNG DƯỚI (cột delta tô màu hay xám) — gt_panel.csv."""
import sys, numpy as np, pandas as pd
from feats import load, NS
sys.stdout.reconfigure(encoding='utf-8')
G = pd.read_csv('gt_panel.csv', parse_dates=['t_utc'])
D = {}
for s in ('NQ', 'GC'):
    b = load(s); D[s] = G[G.sym == s].merge(b, left_on='t_utc', right_on='t', suffixes=('_gt', ''))
def score(pred, y):
    tp = int((pred & (y == 1)).sum()); fp = int((pred & (y == 0)).sum()); fn = int((~pred & (y == 1)).sum())
    return tp, fp, fn, (2 * tp / (2 * tp + fp + fn) if tp else 0.0)
def best(name, fn, grid):
    """quét ngưỡng: tốt nhất riêng từng mã + ngưỡng chung tốt nhất (F1 trung bình 2 mã)"""
    res = {}
    for s in D: res[s] = [(score(fn(D[s], k).fillna(False).values, D[s].y.values), k) for k in grid]
    out = []
    for s in D:
        (sc, k) = max(res[s], key=lambda z: z[0][3]); out.append('%s: k=%-5g F1 %.2f (%d/%d/%d)' % (s, k, sc[3], sc[0], sc[1], sc[2]))
    i = max(range(len(grid)), key=lambda i: res['NQ'][i][0][3] + res['GC'][i][0][3])
    out.append('chung k=%-5g NQ %.2f GC %.2f' % (grid[i], res['NQ'][i][0][3], res['GC'][i][0][3]))
    print('%-34s | ' % name + ' | '.join(out)); return grid[i], res['NQ'][i][0][3], res['GC'][i][0][3]
if __name__ == '__main__':
    print('số nến đáp án:', {s: (len(D[s]), int(D[s].y.sum())) for s in D}, '(tổng, tô màu)   — số trong ngoặc: trùng/thừa/sót')
    best('|delta| >= k (cố định)', lambda d, k: d.ad >= k, list(range(5, 80)))
    best('|delta|/vol >= k', lambda d, k: d.dp.abs() >= k, [x / 100 for x in range(2, 60, 2)])
    best('|delta| >= k * vol nến', lambda d, k: d.ad >= k * d.volume, [x / 100 for x in range(2, 60, 2)])
    ks = [x / 10 for x in range(5, 41)]
    for n in NS: best(f'|delta| >= k*TB|delta| {n} nến', lambda d, k, n=n: d.ad >= k * d[f'mad{n}'], ks)
    for n in NS: best(f'|delta| >= k*trung vị|delta| {n}', lambda d, k, n=n: d.ad >= k * d[f'med{n}'], ks)
    for n in NS: best(f'|delta| >= k*độ lệch chuẩn {n}', lambda d, k, n=n: d.ad >= k * d[f'sd{n}'], ks)
    for n in NS: best(f'|delta| >= k*max|delta| {n}', lambda d, k, n=n: d.ad >= k * d[f'max{n}'], [x / 20 for x in range(4, 30)])
    for n in NS: best(f'|delta| >= k*TB volume {n}', lambda d, k, n=n: d.ad >= k * d[f'mv{n}'], [x / 100 for x in range(4, 60, 2)])
    for n in NS: best(f'|delta| >= phân vị 80 của {n}*k', lambda d, k, n=n: d.ad >= k * d[f'p80_{n}'], [x / 10 for x in range(5, 21)])
