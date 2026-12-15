"""MBT: co dãn chấm theo khung. Cửa sổ ±w hàng = max(2, làm tròn(biên độ TB 20 nến trước tính theo HÀNG / R)), che = w; tuỳ chọn tối đa 1 chấm mỗi phía mỗi nến."""
import math
from common import *
from grid import dots_w

def run(B, mins, k, R, cap, floor=9.0):
    vap = R_.VapMultiplier(*R_.default_band(mins), 1, mins); base = R_.RowBaseline(20); rng = []
    cnt = []; day = []
    for t, tm, o, h, l, c, cells in B:
        m = vap.next_m(tm); g = R_.group_rows(cells, m); bm = base.mean(m, 20, 0)
        rr = [x / m for x in rng[-20:]]
        w = 2 if (R is None or len(rr) < 5) else max(2, int(math.floor(sum(rr) / len(rr) / R + 0.5)))
        d = []
        if g and bm:
            thr = max(k * bm, floor)
            d = dots_w(g, bm, k, w, w if R else 2, floor)
            if cap:
                bl = [r for r in d if g[r][0] >= thr and r in d[:0] or False]
                # tách lại xanh/đỏ: dots_w trả xanh trước đỏ sau; tính lại bằng side
                reds = [r for r in dots_w(g, bm, k, w, -1, floor) if g[r][1] >= thr and _isred(g, r, bm, k, w, floor)]
                d2 = set(d)
                red = [r for r in d if r in reds]; blue = [r for r in d if r not in reds or d.count(r) > 1]
                pick = []
                if red: pick.append(max(red, key=lambda r: g[r][1]))
                if blue: pick.append(max(blue, key=lambda r: g[r][0]))
                d = pick
        cnt.append(len(d))
        if '2026-12-14 22:00' <= t <= '2026-12-15 11:50': day.append(len(d))
        vap.close_bar(h, l); base.add(cells); rng.append(h - l)
    return sum(cnt) / len(cnt), sum(day) / max(1, len(day)), sum(x >= 3 for x in day) / max(1, len(day))

def _isred(g, r, bm, k, w, floor):
    thr = max(k * bm, floor); b = g[r][1]
    return b >= thr and all(not (r + o in g and g[r + o][1] >= b) and not (r - o in g and g[r - o][1] >= b) for o in range(1, w + 1))

R_ = R
B1 = load('MBT')
for mins in (1, 5, 15):
    B = resample(B1, mins)
    for k, Rr, cap in ((3.0, None, 0), (3.0, 6, 0), (3.0, 4, 0), (3.0, None, 1), (3.0, 6, 1), (3.0, 4, 1)):
        a, b, c3 = run(B, mins, k, Rr, cap)
        print(f'M{mins} k{k} R{Rr} cap{cap}: thang {a:.2f}/nen | 15/12 {b:.2f}/nen, >=3 cham {c3:.0%}', flush=True)
