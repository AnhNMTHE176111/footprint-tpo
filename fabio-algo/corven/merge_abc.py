# -*- coding: utf-8 -*-
"""Kiểm tra mù (SPEC-V2 mục 14.6): ghép A (< 2026-11-04) + B (11-04 → 12-03) + C (file mới của người học, ≥ 2026-12-03)
thành MỘT cặp CSV M1 (bar_idx liên tục) để chạy lõi OrderFlowBubbles C# và để run_blind.py đọc.
B và C trùng khít trên đoạn chung (đã so: 0 nến lệch giá), nên chỗ nối không đổi dữ liệu học.
Chạy: python merge_abc.py <thư mục ra>  -> <ra>/fp_NQZ26_merged.csv + _bars.csv"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DD = os.path.abspath(os.path.join(HERE, '..', '..', 'data-export', 'data-footprint'))
A = os.path.join(DD, 'fp_NQZ26_XCME_Time_20260204-20261125_293d16h')
B = os.path.join(DD, 'fp_NQZ26_XCME_Time_20261103-20261203_30d')
C = os.path.join(DD, 'fp_NQZ26_XCME_Time_20261109-20261210_30d14h')
PARTS = ((A, '2026-09-08 00:00:00', '2026-11-04 00:00:00'), (B, '2026-11-04 00:00:00', '2026-12-03 00:00:00'),
         (C, '2026-12-03 00:00:00', '2099'))
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
fo = os.path.join(out, 'fp_NQZ26_merged')
remap = {}
with open(fo + '_bars.csv', 'w', newline='', encoding='utf-8') as fw:
    w = csv.writer(fw); n = 0
    for src, lo, hi in PARTS:
        with open(src + '_bars.csv', encoding='utf-8-sig') as f:
            r = csv.reader(f); h = next(r)
            if n == 0: w.writerow(h)
            for p in r:
                if lo <= p[1] < hi:
                    remap[(src, p[0])] = str(n); p[0] = str(n); w.writerow(p); n += 1
with open(fo + '.csv', 'w', newline='', encoding='utf-8') as fw:
    w = csv.writer(fw); first = True
    for src, _, _ in PARTS:
        with open(src + '.csv', encoding='utf-8-sig') as f:
            r = csv.reader(f); h = next(r)
            if first: w.writerow(h); first = False
            for p in r:
                k = remap.get((src, p[0]))
                if k is not None:
                    p[0] = k; w.writerow(p)
print('nến', n, '->', fo)
