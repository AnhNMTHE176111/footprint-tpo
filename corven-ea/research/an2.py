# -*- coding: utf-8 -*-
"""Vòng 1b — DEV: tín hiệu trần với đối chứng SAU tín hiệu; Setup 7 không giới hạn phiên; thoát theo loại."""
import sys
from an_lib import *
sym = sys.argv[1] if len(sys.argv) > 1 else 'GC'
E = build_ev.load(sym, 'DEV')
E = E[E.R2.notna() & E.U.notna()].reset_index(drop=True)
print(f'===== {sym} DEV: {len(E)} lệnh, {E.sess.nunique()} phiên')
show(table(E, ['kind', 'tf']), '1. Tín hiệu trần 1:2 (đối chứng = vào cùng phía trong 60 phút SAU tín hiệu)')
x = E.groupby(['kind', 'tf']).x2.value_counts(normalize=True).unstack().fillna(0).round(3)
x.columns = [{1: 'đích', 2: 'stop', 3: 'hết giờ', 4: 'hết phiên', 5: 'mở vượt stop'}.get(c, c) for c in x.columns]
print('\nCách thoát:'); print(x.to_string())
rows = []
for tf in (15, 5):
    g = E[(E.kind == 'DIV7') & (E.tf == tf)]
    for lab, z in ((f'DIV7 M{tf} mọi chỗ', g),
                   ('  trong OB M60/5', g[g.ob_60_5 == 1]),
                   ('  trong OB M60/5 + xu hướng H1 thuận', g[(g.ob_60_5 == 1) & (g.tr_60_5 == 1)]),
                   ('  trong OB M60/20', g[g.ob_60_20 == 1]),
                   ('  trong OB M60/20 + xu hướng H1(20) thuận', g[(g.ob_60_20 == 1) & (g.tr_60_20 == 1)]),
                   ('  trong OB M240/5 + xu hướng H1 thuận', g[(g.ob_240_5 == 1) & (g.tr_60_5 == 1)]),
                   ('  chỉ xu hướng H1 thuận', g[g.tr_60_5 == 1])):
        a = row(z, lab, 'R2L', 'x2L'); b = row(z, lab, 'R15L', 'x15L')
        rows.append(dict(label=lab, n=a.get('n', 0), hit_1_2=a.get('hit'), R_1_2=a.get('R'), lo5=a.get('lo5'), hi95=a.get('hi95'),
                         hit_1_15=b.get('hit'), R_1_15=b.get('R')))
show(pd.DataFrame(rows), '2. Setup 7 — giữ lệnh tới khi chạm đích hoặc stop (không đóng cuối phiên)')
