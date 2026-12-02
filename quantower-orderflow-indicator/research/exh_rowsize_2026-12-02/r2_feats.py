"""Đặc điểm chung: trong các DẤU (mức N8 = cùng số dấu với luật hiện tại), đặc trưng nào khác giữa nhóm có giá trị (A/B/C) và D?
Đo bằng AUC một biến (0,5 = không phân biệt; > 0,5: giá trị lớn đi với nhóm có giá trị), train và holdout riêng."""
import numpy as np, pandas as pd, rs_lib as L, sides, labels
from sklearn.metrics import roc_auc_score
rows = []
for mins in (1, 5):
    d = L.load(mins); v = sides.valid(d, 20)
    f8 = L.fp(d, mins, 8); N8 = int((L.eligible(d, f8, 2) & (L.score(f8, 3) <= 0.35) & v).sum())
    for var in L.VARIANTS:
        M, sch, Kr, W, anc = var
        if anc or M in (3, 6): continue
        f = L.fp(d, mins, M); el = L.eligible(d, f, W) & v; mk, th = L.topn(el, L.score(f, Kr), f['S'][:, :Kr].sum(1), N8)
        Lb = labels.label(d, mk); val = (Lb.lab.values != 'D')
        F = pd.concat([d[L.GEO + L.CTX].astype(float), L.fpfeat(d, f)], axis=1)
        F['boi_canh_cuoi_da'] = Lb.E.values.astype(float); F['boi_canh_ung_ho_da'] = Lb.W.values.astype(float)
        for c in F.columns:
            r = dict(phut=mins, bien_the=L.vname(var), dac_trung=c.replace(f'_{M}', ''), nhom='hinh dang' if c in L.GEO else 'boi canh' if (c in L.CTX or c.startswith('boi_canh')) else 'footprint')
            for part in (False, True):
                m = mk & (d.hold.values == part); x = F[c].values[m]; y = val[m]; k = np.isfinite(x)
                r['auc_' + ('holdout' if part else 'train')] = round(roc_auc_score(y[k], x[k]), 3) if 0 < y[k].sum() < k.sum() else np.nan
                r['n_' + ('holdout' if part else 'train')] = int(k.sum())
            m = mk; r['tv_co_gia_tri'] = round(float(np.nanmedian(F[c].values[m & val])), 3); r['tv_D'] = round(float(np.nanmedian(F[c].values[m & ~val])), 3)
            rows.append(r)
r = pd.DataFrame(rows); r.to_csv('out_r2_feats.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 2000)
r['k'] = (r.auc_train - .5).abs()
for (p, b), g in r.groupby(['phut', 'bien_the'], sort=False):
    print(p, b); print(g.sort_values('k', ascending=False).head(8).drop(columns=['phut', 'bien_the', 'k', 'n_train', 'n_holdout']).to_string(index=False))
    print('  footprint manh nhat:'); print(g[g.nhom == 'footprint'].sort_values('k', ascending=False).head(4).drop(columns=['phut', 'bien_the', 'k', 'n_train', 'n_holdout']).to_string(index=False))
