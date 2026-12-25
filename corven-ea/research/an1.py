# -*- coding: utf-8 -*-
"""Vòng 1 — đo trên DEV: (1) từng loại tín hiệu trần, (2) tác động chính của bias và zone, (3) Setup 7 đúng như PDF."""
import sys
from an_lib import *
sym = sys.argv[1] if len(sys.argv) > 1 else 'GC'
E = build_ev.load(sym, 'DEV')
E = E[E.R2.notna() & E.U.notna()].reset_index(drop=True)
print(f'===== {sym} DEV: {len(E)} lệnh, {E.sess.nunique()} phiên, {E.date.min()} → {E.date.max()}')
show(table(E, ['kind', 'tf']), '1. Tín hiệu trần (R:R 1:2). hit = tỉ lệ chạm đích; cHit / cR = đối chứng ngẫu nhiên cùng phiên, cùng khoảng stop')
show(table(E, ['kind', 'tf'], rcol='R15', xcol='x15'), '1b. Cùng tập, R:R 1:1,5')
print('\nkhoảng stop / U (trung vị) theo loại:'); print(E.groupby(['kind', 'tf']).slU.median().round(3).to_string())

# 2. tác động chính
PAIRS = [(5, 5), (15, 5), (15, 20), (60, 5), (60, 20), (240, 5)]
rows = []
for m, s in PAIRS:
    for v, nm in ((1, 'thuận'), (-1, 'ngược')):
        r = row(E[E[f'tr_{m}_{s}'] == v], f'xu hướng M{m}/{s} {nm}'); rows.append(r)
show(pd.DataFrame(rows), '2a. Bias theo cấu trúc (mọi tín hiệu gộp)')
rows = []
for m, s in PAIRS:
    for v in (1, 0):
        rows.append(row(E[E[f'ob_{m}_{s}'] == v], f'Order Block M{m}/{s} chạm={v}'))
    g = E[(E[f'ob_{m}_{s}'] == 1)]
    rows.append(row(g[g[f'obtouch_{m}_{s}'] <= 1], f'   └ lần chạm đầu'))
    rows.append(row(g[g[f'tr_{m}_{s}'] == 1], f'   └ + xu hướng cùng khung thuận'))
show(pd.DataFrame(rows), '2b. Zone Order Block phía sau lệnh')
rows = []
for k in build_ev.LEVELS:
    if 'sw_' + k in E:
        rows.append(row(E[E['sw_' + k] == 1], f'quét rồi lấy lại {k}'))
        rows.append(row(E[E['nr_' + k] == 1], f'cực trị sát {k} (≤0,1U)'))
show(pd.DataFrame(rows), '2c. Mức giá (VA, POC, VWAP, đỉnh đáy phiên…)')

# 3. Setup 7 của PDF: DIV7 + vùng Base H1 + xu hướng H1
rows = []
for tf in (15, 5, 3, 1):
    g = E[(E.kind == 'DIV7') & (E.tf == tf)]
    rows.append(row(g, f'DIV7 M{tf} mọi chỗ'))
    for m, s in ((60, 5), (60, 20), (240, 5), (15, 20)):
        z = g[g[f'ob_{m}_{s}'] == 1]
        rows.append(row(z, f'  trong OB M{m}/{s}'))
        rows.append(row(z[z[f'tr_{m}_{s}'] == 1], f'  trong OB M{m}/{s} + xu hướng M{m}/{s} thuận'))
        rows.append(row(z[z['tr_60_5'] == 1], f'  trong OB M{m}/{s} + xu hướng M60/5 thuận'))
    for m, s in ((60, 5), (60, 20)):
        rows.append(row(g[g[f'tr_{m}_{s}'] == 1], f'  chỉ xu hướng M{m}/{s} thuận'))
show(pd.DataFrame(rows), '3. Setup 7 (R:R 1:2)')
rows = []
for tf in (15, 5):
    g = E[(E.kind == 'DIV7') & (E.tf == tf)]
    for m, s in ((60, 5), (60, 20)):
        z = g[g[f'ob_{m}_{s}'] == 1]
        rows.append(row(z, f'DIV7 M{tf} trong OB M{m}/{s}', 'R15', 'x15'))
        rows.append(row(z[z[f'tr_{m}_{s}'] == 1], f'DIV7 M{tf} trong OB M{m}/{s} + xu hướng thuận', 'R15', 'x15'))
show(pd.DataFrame(rows), '3b. Setup 7 ở R:R 1:1,5 (để so với số 44 % / 55 % của PDF trên BTC)')
