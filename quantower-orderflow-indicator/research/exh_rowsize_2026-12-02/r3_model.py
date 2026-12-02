"""Mô hình cây (cùng cấu hình e2_model.py): footprint ở lưới M có thêm thông tin so với hình dạng nến không?
Tập: mọi phía nến hợp lệ có râu >= 1 hàng 8 tick (đúng tập của e2_model, để so thẳng với 0,676/0,677). Train 60% đầu, chấm 40% cuối.
Mục tiêu: R2 (đi ngược 2 atr trước khi mức bị quét, 20 nến) và SYM2 (đi ngược 2 atr trước khi đi tiếp 2 atr, nền 50%).
KTC 95% của chênh AUC so với 'chỉ hình dạng': bootstrap lấy lại NGÀY trên holdout. Tầm quan trọng: xáo từng cột trên holdout (mô hình 'tất cả'), đo AUC giảm."""
import numpy as np, pandas as pd, rs_lib as L, sides
from sklearn.ensemble import HistGradientBoostingClassifier as G
from sklearn.metrics import roc_auc_score
MS = (8, 4, 2, 1)
rows = []; imp = []
def fit(X, y, tr): 
    m = G(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200, random_state=0); m.fit(X[tr], y[tr]); return m
for mins in (1, 5):
    d0 = L.load(mins); keep = (sides.valid(d0, 20) & (d0.wrows >= 1)).values
    FP = {M: L.fpfeat(d0, L.fp(d0, mins, M))[keep].reset_index(drop=True) for M in MS}
    d = d0[keep].reset_index(drop=True); tr = ~d.hold.values; te = d.hold.values
    d['R2'] = sides.outcome(d, 2, 20)
    d['SYM2'] = (d.t_tg2 < d.t_up2) & (d.t_tg2 <= 20); un = ((d.t_tg2 > 20) & (d.t_up2 > 20) | (d.t_tg2 == d.t_up2)).values
    allfp = pd.concat([FP[M].drop(columns=['vrel', 'dlt', 'dlt3p']) for M in MS] + [FP[8][['vrel', 'dlt', 'dlt3p']]], axis=1)
    sets = [('chi hinh dang', 0, d[L.GEO])]
    for M in MS:
        sets += [(f'hinh dang + footprint', M, pd.concat([d[L.GEO], FP[M]], axis=1)), ('chi footprint', M, FP[M]), ('tat ca (hinh dang + boi canh + footprint)', M, pd.concat([d[L.GEO + L.CTX], FP[M]], axis=1))]
    sets += [('hinh dang + footprint', 'moi luoi', pd.concat([d[L.GEO], allfp], axis=1)), ('chi footprint', 'moi luoi', allfp)]
    days = d.day.values
    for tgt in ('R2', 'SYM2'):
        use = np.ones(len(d), bool) if tgt == 'R2' else ~un
        y = d[tgt].values.astype(int); h = te & use; ud, di = np.unique(days[h], return_inverse=True)
        rng = np.random.default_rng(0); bs = [np.concatenate([np.flatnonzero(di == k) for k in rng.integers(0, len(ud), len(ud))]) for _ in range(200)]
        P = {}
        for name, M, Xd in sets:
            X = Xd.astype(float).values; m = fit(X, y, tr & use); p = m.predict_proba(X[h])[:, 1]; P[(name, M)] = p
            a = roc_auc_score(y[h], p); p0 = P[('chi hinh dang', 0)]
            dl = np.array([roc_auc_score(y[h][b], p[b]) - roc_auc_score(y[h][b], p0[b]) for b in bs]) if M != 0 else np.zeros(1)
            rows.append(dict(phut=mins, muc_tieu=tgt, nhom=name, luoi_M=M, so_cot=X.shape[1], n_holdout=int(h.sum()), ti_le=round(y[h].mean(), 4), AUC=round(a, 4),
                             chenh_so_hinh_dang=round(a - roc_auc_score(y[h], p0), 4), lo=round(np.percentile(dl, 2.5), 4), hi=round(np.percentile(dl, 97.5), 4)))
            print(rows[-1], flush=True)
            if name.startswith('tat ca') or (name == 'chi footprint' and M != 'moi luoi'):
                r2 = np.random.default_rng(1); Xh = X[h]
                for j, c in enumerate(Xd.columns):
                    dr = []
                    for _ in range(2):
                        Xp = Xh.copy(); Xp[:, j] = r2.permutation(Xp[:, j]); dr.append(a - roc_auc_score(y[h], m.predict_proba(Xp)[:, 1]))
                    imp.append(dict(phut=mins, muc_tieu=tgt, nhom=name, luoi_M=M, dac_trung=c.replace(f'_{M}', ''), AUC_giam=round(float(np.mean(dr)), 4)))
pd.DataFrame(rows).to_csv('out_r3_model.csv', index=False); I = pd.DataFrame(imp); I.to_csv('out_r3_importance.csv', index=False)
pd.set_option('display.width', 250)
for k, g in I.groupby(['phut', 'muc_tieu', 'nhom', 'luoi_M'], sort=False):
    print(k, ' | '.join(f'{a} {b:.4f}' for a, b in g.sort_values('AUC_giam', ascending=False).head(7)[['dac_trung', 'AUC_giam']].values))
