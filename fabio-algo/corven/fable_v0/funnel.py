# -*- coding: utf-8 -*-
"""Phễu tần suất vòng 0 (chỉ đếm, TRAIN): ứng viên rơi ở cổng nào."""
import os, sys, pickle
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import v0
from v0 import *
days, g = pickle.load(open(os.path.join(CM.CACHE, 'v0_build2.pkl'), 'rb'))
cnt = defaultdict(int)
for day in days:
    if not (TRADE_FROM <= day.date <= TRADE_TO) or len(day.backs) < 2: continue
    for j in range(len(day.s_t) - 1):
        hm = int(day.s_hm[j])
        if not (HM_FROM <= hm <= HM_TO) or HM_SKIP[0] <= hm <= HM_SKIP[1]: continue
        i = int(day.s_i[j]); k5 = int(day.s_k5[j])
        for s in (1, -1):
            if not candle_ok(g, i, s): continue
            cnt['1 nến đẹp'] += 1
            v0.CAPK = 99; a = level_cands(day, g, i, s, k5, need_approach=False, rule_target=False)
            b = level_cands(day, g, i, s, k5, need_approach=True, rule_target=False)
            v0.CAPK = 1.0; c = level_cands(day, g, i, s, k5, need_approach=True, rule_target=False)
            d = level_cands(day, g, i, s, k5)
            if a: cnt['2 + ở vùng, đúng hướng'] += 1
            if b: cnt['3 + tới vùng đúng phía'] += 1
            if c: cnt['4 + trần stop'] += 1
            if not d: continue
            cnt['5 + đích ≥ 2R (hết phần zone)'] += 1
            if not delta_ok(g, i, s): continue
            cnt['6 + delta'] += 1
            if not dot_ok(g, i, s): continue
            cnt['7 + chấm cùng phe'] += 1
            if exh_block(g, i, s): continue
            cnt['8 + không bị kiệt sức chặn'] += 1
            gen = second_generic(g, i, s)
            if gen or any(absorb(g, i, s, x[1]['gia_moc'], day.Z) for x in d): cnt['9 + tín hiệu thứ hai'] += 1
for k in sorted(cnt): print('%-36s %6d  %.2f/ngày' % (k, cnt[k], cnt[k] / 38))
# mật độ tín hiệu trong RTH TRAIN
n = 0; nd = 0; ndot = 0
for day in days:
    if not (TRADE_FROM <= day.date <= TRADE_TO): continue
    for j in range(len(day.s_t)):
        if day.s_hm[j] < HM_FROM: continue
        i = int(day.s_i[j]); n += 1
        for s in (1, -1):
            if delta_ok(g, i, s): nd += 1
            if dot_ok(g, i, s): ndot += 1
print('nến 03:00–16:00', n, '| đạt delta %.0f%%' % (100 * nd / n), '| có chấm (tính 2 phe) %.2f/nến' % (ndot / n))
