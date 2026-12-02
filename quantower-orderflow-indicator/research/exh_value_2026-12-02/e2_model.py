"""Đặc trưng nào dự báo được kết quả? Mô hình cây (train 60% đầu, chấm 40% cuối), so AUC giữa các nhóm đặc trưng.
Mục tiêu: R2 (đi ngược 2 atr trước khi mức bị quét, 20 nến) và SYM2 (đi ngược 2 atr trước khi đi tiếp 2 atr — nền đúng 50%, không phụ thuộc râu)."""
import numpy as np, pandas as pd, lib, sides
from sklearn.ensemble import HistGradientBoostingClassifier as G
from sklearn.metrics import roc_auc_score
GEO = ['dstop', 'wick', 'rng', 'body']
CTX = ['isHi5', 'isHi10', 'isHi20', 'isHi50', 'gap5', 'gap10', 'gap20', 'gap50', 'run5', 'run10', 'run20', 'run50', 'tr5', 'tr10', 'tr20', 'hour']
FP = ['s0', 's1', 's2', 's3', 's4', 's5', 'max2', 'max3', 'max4', 'sum3', 'op3', 'own3', 'wrows', 'nrows', 'vrel', 'dlt', 'dlt3p']
rows = []
for sym in ('NQ',):   # 2026-12-02: bỏ GC, chỉ NQ
    for mins in (1, 5):
        d = lib.get(sym, mins); d = d[sides.valid(d, 20) & (d.wrows >= 1)].reset_index(drop=True)
        cut = lib.split(d); tr = (d.t < cut).values; te = ~tr
        d['R2'] = sides.outcome(d, 2, 20)
        sy = (d.t_tg2 < d.t_up2) & (d.t_tg2 <= 20); un = (d.t_tg2 > 20) & (d.t_up2 > 20) | (d.t_tg2 == d.t_up2)
        d['SYM2'] = sy
        for tgt in ('R2', 'SYM2'):
            use = np.ones(len(d), bool) if tgt == 'R2' else ~un.values
            for name, cols in (('hinh hoc', GEO), ('hinh hoc + boi canh', GEO + CTX), ('hinh hoc + footprint', GEO + FP), ('tat ca', GEO + CTX + FP), ('chi footprint', FP)):
                m = G(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200, random_state=0)
                X = d[cols].astype(float).values; y = d[tgt].values
                m.fit(X[tr & use], y[tr & use]); p = m.predict_proba(X[te & use])[:, 1]
                rows.append((sym, mins, tgt, name, int((te & use).sum()), round(y[te & use].mean(), 4), round(roc_auc_score(y[te & use], p), 4)))
                print(rows[-1], flush=True)
pd.DataFrame(rows, columns=['ma', 'phut', 'muc_tieu', 'nhom_dac_trung', 'n_holdout', 'ti_le_nen', 'AUC_holdout']).to_csv('out_e2_model.csv', index=False)
