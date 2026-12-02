"""In các bảng Markdown cho SPEC.md từ out_*.csv (để số trong SPEC không phải chép tay)."""
import glob, sys, numpy as np, pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
def v(x, nd=1): return ('%.*f' % (nd, x)).replace('.', ',')
def sg(x, nd=1): return ('+' if x > 0 else '') + v(x, nd)
def star(x): return '*' if (x.R_lo.iloc[0] > 0 or x.R_hi.iloc[0] < 0) else ''
ORD = ['M8a', 'M6a', 'M4a', 'M3a', 'M2a', 'M1a', 'M6b', 'M4b', 'M3b', 'M2b', 'M1b', 'M8neo']
NAME = {'M8a': '8 tick · 3 hàng · râu 2 (hiện tại)', 'M8neo': '8 tick neo cực trị · 3 dải · râu 2'}
CELLS = [(1, 'train'), (1, 'holdout'), (5, 'train'), (5, 'holdout')]
r = pd.read_csv('out_r1_grid.csv')
def nm(b, g): return NAME.get(b, f"{g.M.iloc[0]} tick · {g.hang_soi.iloc[0]} hàng · râu {g.rau_min.iloc[0]} ({g.quy_doi.iloc[0]})")

for lv, title in (('N8', 'CÙNG SỐ DẤU với luật hiện tại'), ('goc 0.35', 'ngưỡng gốc 0,35')):
    for mins in (1, 5):
        print(f'\n**NQ M{mins}, {title}**\n')
        print('| Lưới · luật | Ngưỡng | Train: dấu/nến | R dấu | R nền | Lệch (KTC 95%) | D | Holdout: dấu/nến | R dấu | R nền | Lệch (KTC 95%) | D |'); print('|---|---|---|---|---|---|---|---|---|---|---|---|')
        for b in ORD:
            g = r[(r.phut == mins) & (r.bien_the == b) & (r.muc == lv)]
            if not len(g): continue
            s = f'| {nm(b, g)} | {v(g.nguong.iloc[0], 2)} |'
            for ph in ('train', 'holdout'):
                x = g[g.phan == ph]
                if not len(x): s += ' dưới 30 dấu | – | – | – | – |'; continue
                x = x.iloc[0]; s += f' {v(x.mat_do, 3)} | {v(x.R)} | {v(x.R_nen)} | {sg(x.R_lech)} ({sg(x.R_lo)}; {sg(x.R_hi)}) | {v(x.D)} |'
            print(s)

print('\n**Chỉ lấy phần "sạch" nhất** (lệch R dấu − nền, điểm %; * = KTC 95% không chứa 0)\n')
print('| Lưới · luật | Mức | M1 train | M1 holdout | M5 train | M5 holdout |'); print('|---|---|---|---|---|---|')
for b in ORD:
    for lv, t in (('N8/2', '1/2 số dấu'), ('N8/4', '1/4'), ('N8/10', '1/10')):
        s = f'| {b} | {t} |'
        for mins, ph in CELLS:
            x = r[(r.phut == mins) & (r.bien_the == b) & (r.muc == lv) & (r.phan == ph)]
            s += ' – |' if not len(x) else f" {sg(x.R_lech.iloc[0])}{star(x)} (n {x.n.iloc[0]}) |"
        print(s)

print('\n**Giữ mức và nhãn A/B/C/D, holdout, cùng số dấu** (dấu / nền)\n')
print('| Lưới · luật | M1: giữ 5 nến | giữ 20 nến | A | B | C | D | M5: giữ 5 nến | giữ 20 nến | A | B | C | D |'); print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for b in ORD:
    s = f'| {b} |'
    for mins in (1, 5):
        x = r[(r.phut == mins) & (r.bien_the == b) & (r.muc == 'N8') & (r.phan == 'holdout')].iloc[0]
        s += f' {v(x.giu5)} / {v(x.giu5_nen)} | {v(x.giu20)} / {v(x.giu20_nen)} | {v(x.A)} | {v(x.B)} | {v(x.C)} | {v(x.D)} / {v(100 - x.ABC_nen)} |'
    print(s)

q = pd.read_csv('out_r7_vs8.csv')
for lv, t in (('N8', 'cùng số dấu'), ('goc 0.35', 'ngưỡng gốc 0,35')):
    print(f'\n**So thẳng với luật hiện tại, {t}** (R của dấu lưới M − R của dấu hiện tại, điểm %, KTC 95%)\n')
    print('| Lưới · luật | M1 train | M1 holdout | M5 train | M5 holdout |'); print('|---|---|---|---|---|')
    for b in ORD[1:]:
        s = f'| {b} |'
        for mins, ph in CELLS:
            x = q[(q.muc == lv) & (q.phut == mins) & (q.bien_the == b) & (q.phan == ph)]
            s += ' – |' if not len(x) else f' {sg(x.R_chenh.iloc[0])} ({sg(x.R_lo.iloc[0])}; {sg(x.R_hi.iloc[0])}) |'
        print(s)

m = pd.read_csv('out_r3_model.csv')
print('\n**Mô hình cây, AUC holdout** (trong ngoặc: KTC 95% của chênh lệch so với "chỉ hình dạng")\n')
print('| Đặc trưng | Lưới | M1: R | M1: đối xứng | M5: R | M5: đối xứng |'); print('|---|---|---|---|---|---|')
for (nh, M), g in m.groupby(['nhom', 'luoi_M'], sort=False):
    s = f"| {nh} | {'–' if str(M) == '0' else M} |"
    for mins in (1, 5):
        for t in ('R2', 'SYM2'):
            x = g[(g.phut == mins) & (g.muc_tieu == t)].iloc[0]; s += f' {v(x.AUC, 3)}' + ('' if str(M) == '0' else f' ({sg(x.lo, 3)}; {sg(x.hi, 3)})') + ' |'
    print(s)

I = pd.read_csv('out_r3_importance.csv'); I = I[I.muc_tieu == 'R2']
print('\n**Đặc trưng quan trọng nhất (AUC giảm khi xáo cột, holdout, mục tiêu R)**\n'); print('| Khung | Lưới | Mô hình tất cả | Mô hình chỉ footprint |'); print('|---|---|---|---|')
for mins in (1, 5):
    for M in (8, 4, 2, 1):
        f = lambda nh, k: ', '.join(f'{a} {v(b, 3)}' for a, b in I[(I.phut == mins) & (I.luoi_M == M) & I.nhom.str.startswith(nh)].sort_values('AUC_giam', ascending=False).head(k)[['dac_trung', 'AUC_giam']].values)
        print(f"| M{mins} | {M} | {f('tat ca', 4)} | {f('chi footprint', 5)} |")

u = pd.read_csv('out_r2_feats.csv')
print('\n**Trong các dấu: AUC một biến, nhóm có giá trị (A/B/C) so với D** (train / holdout)\n')
feats = ['dstop', 'body', 'rng', 'wick', 'vrel', 'dlt', 'tr5', 's0', 'max3', 'sum24t', 'thin', 'zero']
print('| Khung · luật | ' + ' | '.join(feats) + ' |'); print('|---|' + '---|' * len(feats))
for (p, b), g in u.groupby(['phut', 'bien_the'], sort=False):
    g = g.set_index('dac_trung'); print(f'| M{p} {b} | ' + ' | '.join(f'{v(g.auc_train[f], 2)} / {v(g.auc_holdout[f], 2)}' if f in g.index else '–' for f in feats) + ' |')

S = pd.concat([pd.read_csv(f).assign(nhan=f[12:-4]) for f in sorted(glob.glob('out_r4_sens_*.csv'))]); S1 = S[S.muc == 'N8']
print('\n**Độ nhạy nhãn, cùng số dấu: lệch R dấu − nền** (M1 train / M1 holdout / M5 train / M5 holdout; * = KTC 95% không chứa 0)\n')
labs = ['X1_K20', 'X3_K20', 'X2_K10', 'X2_K60']; print('| Lưới · luật | ' + ' | '.join(l.replace('_', ' ') for l in labs) + ' |'); print('|---|' + '---|' * len(labs))
for b in ORD:
    s = f'| {b} |'
    for l in labs:
        g = S1[(S1.bien_the == b) & (S1.nhan == l)]; cells = []
        for mi, ph in CELLS:
            x = g[(g.phut == mi) & (g.phan == ph)]; cells.append('–' if not len(x) else sg(x.R_lech.iloc[0]) + star(x))
        s += ' ' + ' / '.join(cells) + ' |'
    print(s)

n = pd.read_csv('out_r5_noise.csv')
print('\n**Độ bền của dấu khi mỗi ô lệch vài hợp đồng** (% dấu gốc còn lại / % dấu sau nhiễu là dấu mới)\n')
print('| Khung · luật | Mức | Ngưỡng tính ra hợp đồng (trung vị) | ±1 hợp đồng/ô | ±2 hợp đồng/ô | rơi 5% hợp đồng |'); print('|---|---|---|---|---|---|')
for (p, b, lv), g in n.groupby(['phut', 'bien_the', 'muc'], sort=False):
    if b == 'M8a' and lv == 'N8': continue
    print(f"| M{p} {b} | {'cùng số dấu' if lv == 'N8' else 'gốc 0,35'} | {v(g.nguong_hop_dong_tv.iloc[0])} | " + ' | '.join(f'{v(x.giu_lai)} / {v(x.moi)}' for x in g.itertuples()) + ' |')

c = pd.read_csv('out_r1_context.csv')
print('\n**Theo bối cảnh, cùng số dấu: lệch R dấu − nền** (M1 train / M1 holdout / M5 train / M5 holdout; – = dưới 30 dấu)\n'); print('| Lưới · luật | không bối cảnh | cuối đà | ủng hộ đà |'); print('|---|---|---|---|')
for b in ORD:
    s = f'| {b} |'
    for bc in ('khong boi canh', 'cuoi da', 'ung ho da'):
        cells = []
        for mi, ph in CELLS:
            x = c[(c.bien_the == b) & (c.boi_canh == bc) & (c.phut == mi) & (c.phan == ph)]; cells.append('–' if not len(x) else sg(x.R_lech.iloc[0]) + star(x))
        s += ' ' + ' / '.join(cells) + ' |'
    print(s)

rr = r[~((r.bien_the == 'M8a') & (r.muc == 'N8'))]; S2 = S[~((S.bien_the == 'M8a') & (S.muc == 'N8'))]; c2 = c[c.bien_the != 'M8a_dup']
def cnt(d): return f"{len(d)} phép, KTC không chứa 0: {int(((d.R_lo > 0) | (d.R_hi < 0)).sum())} (dương {int((d.R_lo > 0).sum())}, âm {int((d.R_hi < 0).sum())})"
print('\nSO PHEP THU: bang chinh', cnt(rr), '| boi canh', cnt(c2), '| do nhay', cnt(S2), '| vs M8a', cnt(q), '| mo hinh', len(m), '| AUC mot bien', len(u) * 2)
for (mi, ph), g in rr.groupby(['phut', 'phan']): print(mi, ph, 'lech R TB', round(g.R_lech.mean(), 2), 'min', g.R_lech.min(), 'max', g.R_lech.max(), 'so o duong', (g.R_lech > 0).sum(), '/', len(g))
