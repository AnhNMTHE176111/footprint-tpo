"""Trong chính các dấu: nhóm có giá trị khác nhóm còn lại ở đặc trưng nào? AUC một biến (0,5 = không phân biệt; > 0,5 = giá trị lớn đi với nhóm có giá trị).
Ba cách chia: A/B/C so với D;  R (đi ngược 2 atr trước khi bị quét, 20 nến);  RR2 (đi ngược 2 lần khoảng dừng trước khi bị quét — không phụ thuộc độ dài râu)."""
import numpy as np, pandas as pd, tf_lib as L
from sklearn.metrics import roc_auc_score
F = ['dstop', 'wick', 'rng', 'body', 'vrel', 'dlt', 'dlt3p', 'tr5', 'tr20', 'run20', 'gap20', 'nrows', 'wrows', 's0', 's1', 's2', 'max3', 'sum3', 'op3', 'own3', 'sum12', 'op12', 'thin', 'zero', 'pocpos', 'vq', 'dq', 'vw', 'dw']
rows = []
for mins in L.TFS:
    d = L.get(mins); R = L.R_bars(d); H = L.H_bars(d); lab = L.abcd(d, R, H); v = L.V_bars(d)
    for rule, mk in (('chuan', d.strict.values & d.has.values), ('v2', d.shown.values & d.has.values)):
        for tn, y, vv in (('ABC', lab != 'D', v), ('R', R, v), ('RR2', L.RR(d, 2, 600), L.V_time(d, 600))):
            for part, pm in (('train', ~d.hold.values), ('holdout', d.hold.values)):
                m = mk & vv & pm
                for f in F:
                    x = d[f].values[m].astype(float); ok = np.isfinite(x)
                    rows.append(dict(phut=mins, luat=rule, chia=tn, phan=part, dac_trung=f, n=int(m.sum()), ti_le=round(y[m].mean(), 3), AUC=round(roc_auc_score(y[m][ok], x[ok]), 3)))
R = pd.DataFrame(rows); R.to_csv('out_t4_feats.csv', index=False)
pd.set_option('display.width', 300)
for tn in ('ABC', 'RR2'):
    g = R[(R.luat == 'chuan') & (R.chia == tn)]; P = g.pivot_table(index='dac_trung', columns=['phut', 'phan'], values='AUC').reindex(F); print(tn); print(P.to_string())
print('so AUC mot bien:', len(R))
