"""MBT co dãn theo khung (bản sạch): ±w = max(2, làm tròn(biên độ TB 20 nến trước theo hàng / 4)), che = w,
tối đa 1 chấm mỗi phía mỗi nến (giữ chấm lớn nhất, bằng nhau lấy hàng thấp), k theo khung."""
import math
from common import *

def side_dots(g, thr, w, j):
    out = []
    for r in sorted(g):
        v = g[r][j]
        if v > 0 and v >= thr and all(not (r + o in g and g[r + o][j] >= v) and not (r - o in g and g[r - o][j] >= v) for o in range(1, w + 1)):
            out.append(r)
    return out

def bar_dots(g, bm, k, w, floor=9.0, cap=True):
    if not g or not bm: return [], []
    thr = max(k * bm, floor)
    red = side_dots(g, thr, w, 1); blue = side_dots(g, thr, w, 0)
    blue = [b for b in blue if not any(abs(b - r) <= w for r in red)]
    if cap:
        red = [max(red, key=lambda r: (g[r][1], -r))] if red else []
        blue = [max(blue, key=lambda r: (g[r][0], -r))] if blue else []
    return blue, red

def run(B, mins, k, floor=9.0):
    vap = R.VapMultiplier(*R.default_band(mins), 1, mins); base = R.RowBaseline(20); rng = []; cnt = []; day = []
    for t, tm, o, h, l, c, cells in B:
        m = vap.next_m(tm); g = R.group_rows(cells, m); bm = base.mean(m, 20, 0)
        rr = [x / m for x in rng[-20:]]
        w = 2 if len(rr) < 5 else max(2, int(math.floor(sum(rr) / len(rr) / 4 + 0.5)))
        b, r = bar_dots(g, bm, k, w, floor)
        n = len(b) + len(r); cnt.append(n)
        if '2026-12-14 22:00' <= t <= '2026-12-15 11:50': day.append(n)
        vap.close_bar(h, l); base.add(cells); rng.append(h - l)
    return sum(cnt) / len(cnt), sum(day) / max(1, len(day)), sum(x == 2 for x in day) / max(1, len(day))

if __name__ == '__main__':
    B1 = load('MBT')
    for mins, ks in ((1, (3.0,)), (5, (3.0, 4.0, 5.0, 6.0)), (15, (3.0, 4.0, 5.0, 6.0, 8.0))):
        B = resample(B1, mins)
        for k in ks:
            a, b, c2 = run(B, mins, k)
            print(f'M{mins} k{k}: thang {a:.2f}/nen | 15/12 {b:.2f}/nen, nen 2 cham {c2:.0%}', flush=True)
