# -*- coding: utf-8 -*-
"""Chấm hai luật đóng băng trên một giai đoạn.   python r5_kiem.py DEV | LOCK
LOCK (từ 19/10/2026) chỉ chạy MỘT lần, sau khi luat.py đã commit."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, '../engine')
import data, feat, pha, sim, luat
pd.set_option('display.width', 260)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    split = sys.argv[1]
    D = data.load('NQ'); B = feat.load(D)
    m = data.split_mask(D, split)
    ses = np.unique(D.sess[m]); days = len(ses); mid = np.median(ses)
    print(f'===== {split}: {days} phiên, {D.s_date[ses[0]]} → {D.s_date[ses[-1]]}')
    rows = []
    for k in (60, 240, 480):
        for nm, f in (('A lệnh stop', luat.rule_a), ('B lệnh market', luat.rule_b), ('B2 = B + nến phá sạch', luat.rule_b2),
                      ('B3 = B2 + chưa nở', luat.rule_b3)):
            T = f(D, B, m, k=k)
            r = pha.line(T, days, f'{nm}, cực trị {k} nến', mid, ci=True)
            w = T.sure.values & (T.res_p.values == 1); ls = T.sure.values & (T.res_p.values == 2)
            r['wr_sure'] = w.sum() / max(w.sum() + ls.sum(), 1)
            r['R_thang'] = T.R_p[T.res_p == 1].mean(); r['R_thua'] = T.R_p[T.res_p == 2].mean()
            rows.append(r)
    R = pd.DataFrame(rows)
    print(R[['label', 'n', 'per_day', 'amb', 'wr_lo', 'wr_sure', 'wr_hi', 'R_lo', 'R_hi', 'lo_5', 'lo_95', 'n1', 'lo1', 'hi1', 'n2', 'lo2', 'hi2', 'R_thang', 'R_thua']].round(3).to_string(index=False))
