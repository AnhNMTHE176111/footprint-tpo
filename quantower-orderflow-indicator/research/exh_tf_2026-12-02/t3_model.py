"""Mô hình cây theo khung: nhóm đặc trưng nào dự báo được kết quả? (cùng cấu hình e2_model / r3_model; lá tối thiểu co theo cỡ mẫu ở khung lớn)
Tập: mọi phía nến hợp lệ có râu >= 1 hàng. Chiều chính: học 60% đầu, chấm 40% cuối. Chiều ngược (kiểm): học 40% cuối, chấm 60% đầu.
Mục tiêu: R2 = đi ngược 2 atr trước khi mức bị quét (20 nến);  DX2 = đi ngược 2 atr trước khi đi tiếp 2 atr (nền 50%);
          RR2 = đi ngược 2 lần khoảng dừng trước khi mức bị quét (600 phút, đường giá M1; ngẫu nhiên ~ 1/3 với mọi độ dài râu).
KTC 95%: bootstrap lấy lại NGÀY trên phần chấm (300 lần). Tầm quan trọng: xáo từng cột trên phần chấm."""
import numpy as np, pandas as pd, tf_lib as L
from sklearn.ensemble import HistGradientBoostingClassifier as G
from sklearn.metrics import roc_auc_score
LEAF = {1: 200, 5: 200, 15: 60, 30: 30}
SETS = [('chi hinh dang', L.GEO), ('hinh dang + boi canh', L.GEO + L.CTX), ('hinh dang + footprint', L.GEO + L.FP), ('tat ca', L.GEO + L.CTX + L.FP), ('chi footprint', L.FP),
        ('hinh dang + footprint giau', L.GEO + L.FPR), ('tat ca + footprint giau', L.GEO + L.CTX + L.FPR), ('chi footprint giau', L.FPR), ('chi footprint thuan', L.FPX)]
rows = []; imp = []
def auc(y, p): return roc_auc_score(y, p) if 0 < y.mean() < 1 else np.nan
for mins in L.TFS:
    d0 = L.get(mins); d = d0[L.V_bars(d0, 20) & (d0.wrows >= 1)].reset_index(drop=True)
    T = {'R2': (L.R_bars(d), np.ones(len(d), bool)), 'RR2': (L.RR(d, 2, 600), L.V_time(d, 600))}
    un = ((d.t_tg2 > 20) & (d.t_up2 > 20) | (d.t_tg2 == d.t_up2)).values; T['DX2'] = (((d.t_tg2 < d.t_up2) & (d.t_tg2 <= 20)).values, ~un)
    days = d.day.values
    for tgt, (y, use) in T.items():
        y = y.astype(int)
        for direction, tr, te in (('thuan', ~d.hold.values & use, d.hold.values & use), ('nguoc', d.hold.values & use, ~d.hold.values & use)):
            ud, di = np.unique(days[te], return_inverse=True); rng = np.random.default_rng(0)
            bs = [np.concatenate([np.flatnonzero(di == k) for k in rng.integers(0, len(ud), len(ud))]) for _ in range(300)]
            p0 = None
            for name, cols in SETS:
                if direction == 'nguoc' and name not in ('chi hinh dang', 'hinh dang + footprint giau', 'chi footprint thuan', 'tat ca + footprint giau'): continue
                X = d[cols].astype(float).values
                m = G(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=LEAF[mins], random_state=0).fit(X[tr], y[tr]); p = m.predict_proba(X[te])[:, 1]
                if p0 is None: p0 = p
                yt = y[te]; a = auc(yt, p); ab = np.array([auc(yt[b], p[b]) for b in bs]); db = np.array([auc(yt[b], p[b]) - auc(yt[b], p0[b]) for b in bs])
                rows.append(dict(phut=mins, muc_tieu=tgt, chieu=direction, nhom=name, so_cot=len(cols), n_hoc=int(tr.sum()), n_cham=int(te.sum()), so_ngay_cham=len(ud), ti_le=round(yt.mean(), 4), AUC=round(a, 4),
                                 AUC_lo=round(np.nanpercentile(ab, 2.5), 4), AUC_hi=round(np.nanpercentile(ab, 97.5), 4), chenh_so_hinh_dang=round(a - auc(yt, p0), 4), chenh_lo=round(np.nanpercentile(db, 2.5), 4), chenh_hi=round(np.nanpercentile(db, 97.5), 4)))
                print({k: rows[-1][k] for k in ('phut', 'muc_tieu', 'chieu', 'nhom', 'n_cham', 'AUC', 'AUC_lo', 'AUC_hi', 'chenh_so_hinh_dang', 'chenh_lo', 'chenh_hi')}, flush=True)
                if direction == 'thuan' and name in ('tat ca + footprint giau', 'chi footprint giau'):
                    r2 = np.random.default_rng(1); Xh = X[te]
                    for j, c in enumerate(cols):
                        dr = []
                        for _ in range(3):
                            Xp = Xh.copy(); Xp[:, j] = r2.permutation(Xp[:, j]); dr.append(a - auc(yt, m.predict_proba(Xp)[:, 1]))
                        imp.append(dict(phut=mins, muc_tieu=tgt, nhom=name, dac_trung=c, AUC_giam=round(float(np.mean(dr)), 4)))
pd.DataFrame(rows).to_csv('out_t3_model.csv', index=False); I = pd.DataFrame(imp); I.to_csv('out_t3_importance.csv', index=False)
for k, g in I.groupby(['phut', 'muc_tieu', 'nhom'], sort=False):
    print(k, ' | '.join(f'{a} {b:.4f}' for a, b in g.sort_values('AUC_giam', ascending=False).head(7)[['dac_trung', 'AUC_giam']].values))
print('so mo hinh:', len(rows))
