"""Tỉ lệ nhãn A/B/C/D: luật hiện tại và vài tập ứng viên nới, so với nền (phía nến không có dấu, cân theo cùng dstop) — theo từng bối cảnh."""
import numpy as np, pandas as pd, lib, sides, labels
CANDS = {
 'hien tai (3 hang<=0.35, rau>=2, vol>=0.8)': lambda d: lib.cur_rule(d),
 'noi 1 (3 hang<=0.50, rau>=1, vol>=0.5)': lambda d: (d.has & (d.vrel >= 0.5) & (d.wrows >= 1) & (d.max3 <= 0.50)).values,
 'noi 2 (2 hang<=0.50, rau>=1, bo vol)': lambda d: (d.has & (d.wrows >= 1) & (d.max2 <= 0.50)).values,
 'noi 3 (3 hang<=0.5 x TB hang cua chinh nen, rau>=1)': lambda d: (d.has & (d.wrows >= 1) & (d.own3 <= 0.50)).values,
 'rong (2 hang<=0.80, rau>=1)': lambda d: (d.has & (d.wrows >= 1) & (d.max2 <= 0.80)).values,
}
rows = []
for sym in ('NQ',):   # 2026-12-02: bỏ GC, chỉ NQ
    for mins in (1, 5):
        d = lib.get(sym, mins); v = sides.valid(d, 20); nbar = d.has.sum() / 2
        for name, fn in CANDS.items():
            mk = fn(d); L = labels.label(d, mk); x = pd.concat([d[['dstop']], L], axis=1)
            for l in 'ABCD': x['is' + l] = (x.lab == l)
            x['other'] = ~(x.E | x.W)
            for cname, cm in (('moi boi canh', np.ones(len(d), bool)), ('E cuoi move', L.E.values & ~L.W.values), ('W trong song', L.W.values), ('con lai', ~(L.E | L.W).values)):
                m = mk & v & cm; b = ~mk & v & cm & (d.wrows.values >= 1)
                if m.sum() < 30: continue
                r = [sym, mins, name, cname, int(m.sum()), round(m.sum() / nbar, 4)]
                for col in ('isA', 'isB', 'isC', 'isD', 'R', 'H'):
                    r += [round(x[col][m].mean(), 3), round(lib.matched(x, m, b, col), 3)]
                rows.append(r)
cols = ['ma', 'phut', 'tap', 'boi_canh', 'n', 'dau_moi_nen']
for c in ('A', 'B', 'C', 'D', 'R', 'giu'): cols += [c, c + '_nen']
r = pd.DataFrame(rows, columns=cols); r.to_csv('out_e3_labels.csv', index=False)
pd.set_option('display.width', 300); pd.set_option('display.max_colwidth', 28); pd.set_option('display.max_rows', 500); print(r.to_string())
