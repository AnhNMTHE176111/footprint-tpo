# -*- coding: utf-8 -*-
"""Vòng 4 — áp từng bài học rút từ lệnh thua vào luật phá cực trị, đo lại sau mỗi lần (giai đoạn học, hai nửa thời gian).
    python r4_vong.py"""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, '../engine')
import data, ctx, feat, pha, sim
from r3_mo_sl_pha import ledger
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500)


def build(D, B, C, mask, k=480, ar_max=8.0, near=2.0, s=3.75, filt=None, cost=0.5, rr=2.0):
    """Lệnh chờ -> lọc theo bài học (trước khi áp luật một vị thế một lúc) -> chấm hai kịch bản."""
    O = pha.orders(D, B, k, near, ar_max, mask)
    O['i_fill'] = -1
    X = ledger(D, B, C, O.assign(level=O.level), k)
    if filt is not None:
        m = filt(X).fillna(False).values
        O, X = O[m].reset_index(drop=True), X[m].reset_index(drop=True)
    T = sim.run2(D, O.i_sig.values, O.side.values, s, rr=rr, entry_px=O.E.values, wait=1, cost=cost, order='stop')
    T['E'] = O.E.values; T['level'] = O.level.values
    keep = pha.one_at_a_time(T)
    T, X = T[keep].reset_index(drop=True), X[keep].reset_index(drop=True)
    T['sess'] = D.sess[T.i_sig.values]
    return T, X


V = {}
V['v0 phá cực trị 4 giờ lúc yên'] = dict(k=240, filt=None)
V['v1 + cực trị phải ≥ 8 giờ'] = dict(k=480, filt=None)
V['v2 + không ngược xu hướng M15'] = dict(k=480, filt=lambda X: X.tr_15 >= 0)
V['v3 + không ngược xu hướng H1'] = dict(k=480, filt=lambda X: (X.tr_15 >= 0) & (X.tr_60 >= 0))
V['v4 + bỏ nến tín hiệu volume thấp (< 0,7 lần)'] = dict(k=480, filt=lambda X: (X.tr_15 >= 0) & (X.tr_60 >= 0) & (X.v_rel >= 0.7))
V['v5 + không có mức lớn chắn trong tầm đích'] = dict(k=480, filt=lambda X: (X.tr_15 >= 0) & (X.tr_60 >= 0) & (X.v_rel >= 0.7) & ~(X.ref_ahead <= 7.5))
# các bản thay thế để xem từng bài học đứng riêng có giữ được không
ALT = {}
ALT['v1 + chỉ bỏ volume thấp'] = dict(k=480, filt=lambda X: X.v_rel >= 0.7)
ALT['v1 + chỉ bỏ mức lớn chắn'] = dict(k=480, filt=lambda X: ~(X.ref_ahead <= 7.5))
ALT['v1 + chỉ không ngược H1'] = dict(k=480, filt=lambda X: X.tr_60 >= 0)
ALT['v1 + thuận hẳn M15 và H1'] = dict(k=480, filt=lambda X: (X.tr_15 > 0) & (X.tr_60 > 0))
ALT['v2 + bỏ volume thấp + mức chắn (không lọc H1)'] = dict(k=480, filt=lambda X: (X.tr_15 >= 0) & (X.v_rel >= 0.7) & ~(X.ref_ahead <= 7.5))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); B = feat.load(D); C = ctx.load('NQ')
    dev = data.split_mask(D, 'DEV')
    ses = np.unique(D.sess[dev]); days = len(ses); mid = np.median(ses)
    for title, VV in (('Các vòng cải thiện (yên: ar20 ≤ 8, stop-loss 3,75, đích 7,5; hoà vốn 37,8 %)', V), ('Bản thay thế', ALT)):
        rows = []
        for name, kw in VV.items():
            T, X = build(D, B, C, dev, **kw)
            rows.append(pha.line(T, days, name, mid, ci=True))
        print('\n### ' + title)
        print(pd.DataFrame(rows).round(3).to_string(index=False))
    print('\n### v5 ở các độ yên và cỡ stop-loss khác (kiểm độ bền, không dùng để chọn)')
    rows = []
    f5 = V['v5 + không có mức lớn chắn trong tầm đích']['filt']
    for ar in (6, 7, 8, 9, 10, 12):
        for s in (3.0, 3.75):
            T, X = build(D, B, C, dev, k=480, ar_max=ar, s=s, filt=f5)
            rows.append(pha.line(T, days, f'v5 yên≤{ar} S={s}', mid))
    for k in (360, 720, 900):
        T, X = build(D, B, C, dev, k=k, filt=f5); rows.append(pha.line(T, days, f'v5 K={k}', mid))
    print(pd.DataFrame(rows).round(3).to_string(index=False))
