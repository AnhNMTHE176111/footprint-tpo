"""Ca người dùng thắc mắc: nến delta 89 được tô, nến delta 160 không tô (NQ M1, luật hiện tại).
Tìm trong dữ liệu NQZ26 tháng 11 các cặp như vậy nằm gần nhau, in từng điều kiện của luật hiện tại và tỉ số của luật đề xuất.
Ghi out_case_89_160.csv."""
import sys, os, numpy as np, pandas as pd
from rules import cur_rule, ref_rule
sys.stdout.reconfigure(encoding='utf-8')
DF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../data-export/data-footprint/')
b = pd.read_csv(DF + 'fp_NQZ26_XCME_Time_20260204-20261125_293d16h_bars.csv', parse_dates=['datetime'], usecols=['datetime', 'open', 'high', 'low', 'close', 'volume', 'delta'])
b = b[(b.datetime >= '2026-11-01') & (b.volume > 0)].rename(columns={'datetime': 't'}).reset_index(drop=True)
cur, Z, MV = cur_rule(b, detail=True); ref, ratio = ref_rule(b, detail=True)
b['dp'] = b.delta / b.volume; b['modz'] = Z.round(2); b['med_vol100'] = MV; b['cur'] = cur; b['ratio15'] = ratio.round(2); b['ref'] = ref
b['c_vol'] = b.volume >= 0.8 * b.med_vol100; b['c_dp'] = b.dp.abs() >= 0.30; b['dp'] = b.dp.round(4); b['c_z'] = b.modz >= 3.0
b['vn'] = (b.t + pd.Timedelta(hours=7)).dt.strftime('%m-%d %H:%M')
cols = ['vn', 'open', 'close', 'volume', 'delta', 'dp', 'modz', 'c_vol', 'c_dp', 'c_z', 'cur', 'ratio15', 'ref']
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
print('NQ M1 từ 01/11:', len(b), 'nến. Luật hiện tại tô', int((cur != 0).sum()), '| đề xuất tô', int((ref != 0).sum()))
# (1) đúng cặp số 89 / 160
A = b[(b.delta == 89) & (b.cur != 0)]; Bn = b[(b.delta == 160) & (b.cur == 0)]
print('\nNến delta = +89 được luật hiện tại tô:', len(A), '| nến delta = +160 KHÔNG được tô:', len(Bn))
pairs = []
for i in A.index:
    for j in Bn.index:
        if abs(i - j) <= 30: pairs.append((i, j))
print('Cặp cách nhau <= 30 nến:', len(pairs))
for i, j in pairs: print(b.loc[[i, j], cols].to_string(index=False))
print('\nMọi nến delta = +160 không được tô:'); print(Bn[cols].to_string(index=False))
print('\nMọi nến delta = +89 được tô:'); print(A[cols].to_string(index=False))
# (2) tổng quát: nến |delta| >= 150 KHÔNG tô — trượt ở điều kiện nào
big = b[(b.delta.abs() >= 150) & b.modz.notna()]
miss = big[big.cur == 0]
print('\nNến |delta| >= 150:', len(big), '| luật hiện tại KHÔNG tô:', len(miss))
print('  trượt delta%% >= 30%%: %d | trượt ModZ >= 3: %d | trượt cổng volume: %d' % (int((~miss.c_dp).sum()), int((~miss.c_z).sum()), int((~miss.c_vol).sum())))
print('  trong đó luật đề xuất tô: %d' % int((miss.ref != 0).sum()))
small = b[(b.cur != 0) & (b.delta.abs() <= 90)]
print('Nến |delta| <= 90 mà luật hiện tại VẪN tô:', len(small), '| trung vị volume %.0f, trung vị delta%% %.0f%%' % (small.volume.median(), 100 * small.dp.abs().median()), '| luật đề xuất cũng tô: %d' % int((small.ref != 0).sum()))
pd.concat([A, Bn]).sort_values('t')[['t'] + cols].to_csv('out_case_89_160.csv', index=False)
