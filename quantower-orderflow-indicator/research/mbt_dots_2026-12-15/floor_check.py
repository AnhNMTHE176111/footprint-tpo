"""Bộ MBT mới: chấm/nến M5 theo sàn tối thiểu, cả tháng và riêng 15/12 (khung trên ảnh, giờ VN 05:00–18:50)."""
from common import *
from grid import dots_w
import statistics
B = resample(load('MBT'), 5)
vap_band = R.default_band(5)
for floor in (0, 1, 3, 5, 9, 15, 20, 30):
    vap = R.VapMultiplier(*vap_band, 1, 5); base = R.RowBaseline(20); cnt = []; day = []
    for t, tm, o, h, l, c, cells in B:
        m = vap.next_m(tm); g = R.group_rows(cells, m); bm = base.mean(m, 20, 0)
        n = len(dots_w(g, bm, 3.0, 2, 2, floor)) if g else 0
        cnt.append(n)
        if '2026-12-14 22:00' <= t <= '2026-12-15 11:50': day.append((n, m, bm))
        vap.close_bar(h, l); base.add(cells)
    print(f'san {floor:>2}: thang {sum(cnt)/len(cnt):.2f}/nen | 15/12 {sum(x[0] for x in day)/len(day):.2f}/nen, nen >=3 cham {sum(x[0]>=3 for x in day)/len(day):.0%}', flush=True)
print('15/12: m', statistics.median(x[1] for x in day), 'nen trung vi hang', round(statistics.median(x[2] for x in day if x[2]), 1))
