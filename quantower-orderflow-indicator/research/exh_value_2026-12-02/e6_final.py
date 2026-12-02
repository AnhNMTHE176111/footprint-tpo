"""Bảng cuối cho luật v2 mặc định (NQ M1, M5): (1) nhãn theo bối cảnh, train/holdout, so nền; (2) độ nhạy khi đổi ngưỡng nhãn X, K;
(3) mật độ theo giai đoạn / giờ; (4) trùng dấu CORVEN (chỉ NQ: NQ_A + NQ_B, 32 dấu)."""
import sys, os, numpy as np, pandas as pd, lib, sides, e5_variants as e5, ref_rule_v2 as r2
HERE = os.path.dirname(os.path.abspath(__file__))
pd.set_option('display.width', 300); pd.set_option('display.max_rows', 500)

T1 = []; T2 = []; T3 = []
for mins in (1, 5):
    F = e5.run_flags(mins)
    T1.append(e5.evaluate(mins, F, tag='mac dinh'))
    for X, K in ((1, 20), (2, 10), (2, 20), (2, 60), (3, 20), (4, 60)):
        e = e5.evaluate(mins, F, X=X, K=K, tag=f'X{X}_K{K}'); T2.append(e[(e.boi_canh == 'tat ca')])
    d = lib.get('NQ', mins); cut = lib.split(d); te = (d.t >= cut).values; us = d.hour.between(13, 20).values; has = d.has.values
    ctx = np.where(F['wave'], 'wave', np.where(F['end'], 'end', 'plain'))
    for pname, pm in (('train, ngoai gio My', ~te & ~us), ('train, gio My 13-21h UTC', ~te & us), ('holdout, ngoai gio My', te & ~us), ('holdout, gio My 13-21h UTC', te & us), ('tat ca', np.ones(len(d), bool))):
        nb = (has & pm).sum() / 2
        T3.append([mins, pname, int(nb), round((F['strict'] & pm).sum() / nb, 4), round((F['shown'] & pm).sum() / nb, 4),
                   round((F['shown'] & pm & (ctx == 'wave')).sum() / nb, 4), round((F['shown'] & pm & (ctx == 'end')).sum() / nb, 4), round((F['shown'] & pm & (ctx == 'plain')).sum() / nb, 4),
                   round((F['shown'] & ~F['strict'] & pm).sum() / nb, 4)])
    if mins == 1:
        # ---- CORVEN (NQ M1) ----
        n = len(d) // 2; tt = pd.Series(d.t.values[:n])
        gs = pd.read_csv(os.path.join(HERE, '../exh_2026-11-26/gt_sides.csv')); gs = gs[gs['sample'].isin(['NQ_A', 'NQ_B'])].copy()
        idx = pd.Series(np.arange(n), index=tt); gs['i'] = idx.reindex(pd.to_datetime(gs.t_utc)).values
        gs = gs.dropna(subset=['i']); gs['j'] = gs.i.astype(int) + np.where(gs.side == 'T', 0, n)
        rows = []
        for sname in ('NQ_A', 'NQ_B'):
            g = gs[gs['sample'] == sname]; y = g.y.values > 0
            for rname, mk in (('hien tai', F['strict']), ('v2', F['shown'])):
                p = mk[g.j.values]
                rows.append([sname, rname, int(y.sum()), int(p.sum()), int((p & y).sum()), int((p & ~y).sum()), int((~p & y).sum())])
            p = F['shown'][g.j.values]; c = ctx[g.j.values]
            for cn in ('wave', 'end', 'plain'):
                rows.append([sname, 'v2 - ' + cn, int((y & (c == cn)).sum()), int((p & (c == cn)).sum()), int((p & y & (c == cn)).sum()), int((p & ~y & (c == cn)).sum()), int((~p & y & (c == cn)).sum())])
        C = pd.DataFrame(rows, columns=['mau', 'luat', 'CORVEN', 'minh', 'trung', 'thua', 'sot']); C.to_csv('out_e6_corven_nq.csv', index=False); print(C.to_string())
T1 = pd.concat(T1); T1.to_csv('out_e6_labels.csv', index=False); print(T1.to_string())
T2 = pd.concat(T2); T2.to_csv('out_e6_sensitivity.csv', index=False); print(T2[['bien_the', 'phut', 'phan', 'luat', 'n', 'A', 'B', 'C', 'D', 'ABC', 'ABC_nen', 'R', 'R_nen', 'giu', 'giu_nen']].to_string())
T3 = pd.DataFrame(T3, columns=['phut', 'giai_doan', 'so_nen', 'hien_tai', 'v2', 'v2_wave', 'v2_end', 'v2_plain', 'v2_dau_noi']); T3.to_csv('out_e6_density.csv', index=False); print(T3.to_string())
