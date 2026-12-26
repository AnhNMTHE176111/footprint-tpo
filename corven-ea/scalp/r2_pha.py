# -*- coding: utf-8 -*-
"""Vòng 2 — họ luật "phá cực trị lớn lúc thị trường yên" trên giai đoạn học: tỉ lệ thắng theo độ lớn của cực trị (K),
độ yên của thị trường (AR_MAX), khoảng cách tới mức (NEAR) và cỡ stop-loss (S).  python r2_pha.py"""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, '../engine')
import data, feat, pha
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); B = feat.load(D)
    dev = data.split_mask(D, 'DEV')
    ses = np.unique(D.sess[dev]); days = len(ses); mid = np.median(ses)
    print(f'giai đoạn học: {days} phiên, {D.s_date[ses[0]]} → {D.s_date[ses[-1]]}; hoà vốn: S 3,75 → 37,8 %, S 3,5 → 38,1 %, S 3 → 38,9 %')
    rows = []
    for k in (30, 60, 120, 240, 360, 480, 720, 900):
        for ar in (5, 6, 7, 8, 10, 99):
            T = pha.trades(D, B, k=k, near=2.0, ar_max=ar, s=3.75, mask=dev)
            rows.append(pha.line(T, days, f'K={k} yên≤{ar}', mid))
    print('\n### S = 3,75, NEAR = 2: theo K (số nến của cực trị) và độ yên')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    rows = []
    for s in (2.0, 3.0, 3.5, 3.75):
        for near in (1.0, 2.0, 3.0):
            for ar in (6, 8):
                T = pha.trades(D, B, k=480, near=near, ar_max=ar, s=s, mask=dev)
                rows.append(pha.line(T, days, f'K=480 S={s} near={near} yên≤{ar}', mid))
    print('\n### K = 480: theo S, NEAR, độ yên')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
