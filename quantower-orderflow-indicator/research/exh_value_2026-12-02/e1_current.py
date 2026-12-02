"""Luật hiện tại so với nền: R_X (đi ngược X atr trước khi bị quét, K nến), giữ mức K nến, lợi nhuận hướng K nến."""
import numpy as np, pandas as pd, lib, sides
rows = []
for sym in ('NQ',):   # 2026-12-02: bỏ GC, chỉ NQ
    for mins in (1, 5):
        d = lib.get(sym, mins); d = d[sides.valid(d, 20)].reset_index(drop=True)
        mk = lib.cur_rule(d); nb = ~mk
        swing = nb & d.isHi5.values                      # nền: đỉnh/đáy cục bộ 5 nến, không có dấu
        for X, K in ((1, 20), (2, 20), (3, 20), (4, 20), (2, 10), (2, 60 if False else 20)):
            d['R'] = sides.outcome(d, X, K)
            rows.append((sym, mins, f'R{X}_K{K}', mk.sum(), d.R[mk].mean(), d.R[nb].mean(), lib.matched(d, mk, nb, 'R'), lib.matched(d, mk, swing, 'R')))
        for K in (5, 20):
            d['H'] = sides.hold(d, K)
            rows.append((sym, mins, f'giu_muc_{K}', mk.sum(), d.H[mk].mean(), d.H[nb].mean(), lib.matched(d, mk, nb, 'H'), lib.matched(d, mk, swing, 'H')))
        for K in (5, 10, 20):
            rows.append((sym, mins, f'ret{K}', mk.sum(), d[f'ret{K}'][mk].mean(), d[f'ret{K}'][nb].mean(), lib.matched(d, mk, nb, f'ret{K}'), lib.matched(d, mk, swing, f'ret{K}')))
        rows.append((sym, mins, 'mfe20', mk.sum(), d.mfe20[mk].mean(), d.mfe20[nb].mean(), lib.matched(d, mk, nb, 'mfe20'), lib.matched(d, mk, swing, 'mfe20')))
r = pd.DataFrame(rows, columns=['ma', 'phut', 'do', 'n_dau', 'dau', 'moi_phia_nen', 'nen_cung_dstop', 'dinh_cuc_bo_cung_dstop']).drop_duplicates()
pd.set_option('display.width', 250); print(r.round(4).to_string()); r.round(4).to_csv('out_e1_current.csv', index=False)
