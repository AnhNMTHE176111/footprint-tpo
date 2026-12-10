# -*- coding: utf-8 -*-
"""Ghép file footprint NQZ26 A (293d, phần < 2026-11-04) + B (30d, phần ≥ 2026-11-04) thành MỘT cặp CSV
(đánh lại bar_idx liên tục) để chạy lõi OrderFlowBubbles C# thật (perf/Golden stophunt --marks).
Chạy: python merge_ab.py <thư mục ra>   → <ra>/fp_NQZ26_merged.csv + _bars.csv"""
import os, sys, csv
HERE = os.path.dirname(os.path.abspath(__file__))
DD = os.path.abspath(os.path.join(HERE, '..', '..', 'data-export', 'data-footprint'))
A = os.path.join(DD, 'fp_NQZ26_XCME_Time_20260204-20261125_293d16h')
B = os.path.join(DD, 'fp_NQZ26_XCME_Time_20261103-20261203_30d')
LO, SPLIT = '2026-09-08 00:00:00', '2026-11-04 00:00:00'
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
fo = os.path.join(out, 'fp_NQZ26_merged')
remap = {}
with open(fo + '_bars.csv', 'w', newline='', encoding='utf-8') as fw:
    w = csv.writer(fw); n = 0
    for src, lo, hi in ((A, LO, SPLIT), (B, SPLIT, '2099')):
        with open(src + '_bars.csv', encoding='utf-8-sig') as f:
            r = csv.reader(f); h = next(r)
            if n == 0: w.writerow(h)
            for p in r:
                if lo <= p[1] < hi:
                    remap[(src, p[0])] = str(n); p[0] = str(n); w.writerow(p); n += 1
with open(fo + '.csv', 'w', newline='', encoding='utf-8') as fw:
    w = csv.writer(fw); first = True
    for src in (A, B):
        with open(src + '.csv', encoding='utf-8-sig') as f:
            r = csv.reader(f); h = next(r)
            if first: w.writerow(h); first = False
            for p in r:
                k = remap.get((src, p[0]))
                if k is not None:
                    p[0] = k; w.writerow(p)
print('nến', n, '->', fo)
