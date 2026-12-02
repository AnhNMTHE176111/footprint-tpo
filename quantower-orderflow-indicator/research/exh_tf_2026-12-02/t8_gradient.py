"""Ở khung lớn (nến nhiều hàng) soi SÂU hơn / khắt khe hơn có tốt hơn không? Các biến thể đều giữ volume nến >= 0,80 nền và râu >= 2 hàng.
Nền: phía nến không thuộc biến thể, râu >= 1 tick, volume nến >= 0,80 nền, cân bối cảnh x dstop 8 ngăn x râu 4 ngăn. KTC 95% bootstrap theo ngày."""
import numpy as np, pandas as pd, tf_lib as L
V = [('chuan: 3 hang <= 0,35', lambda d: d.thin >= 3), ('6 hang <= 0,35', lambda d: d.thin >= 6), ('9 hang <= 0,35', lambda d: d.thin >= 9), ('12 hang <= 0,35', lambda d: d.thin >= 12),
     ('3 hang <= 0,10', lambda d: d.max3 <= 0.10), ('hang cuc tri = 0', lambda d: (d.zero >= 1) & (d.thin >= 3)), ('chuan + rau >= 1/3 nen', lambda d: (d.thin >= 3) & (d.wrows * 3 >= d.nrows)),
     ('chuan + delta rau nguoc phe', lambda d: (d.thin >= 3) & (d.dw < 0)), ('chuan + la dinh 20 nen', lambda d: (d.thin >= 3) & d.isHi20)]
rows = []
for mins in L.TFS:
    d = L.get(mins); day = d.day.values; el = (d.has & (d.vrel >= 0.8) & (d.wrows >= 2)).values; vol = (d.vrel >= 0.8).values; wt = d.wtick.values >= 1; n = len(d) // 2
    Y = [('R', L.R_bars(d), L.V_bars(d)), ('giu20', L.H_bars(d), L.V_bars(d)), ('RR2', L.RR(d, 2, 600), L.V_time(d, 600))]
    for vn_, fn in V:
        mk = el & np.asarray(fn(d)); key = L.keys(d, mk, False)
        for nm, y, v in Y:
            for part, pm in (('train', ~d.hold.values), ('holdout', d.hold.values)):
                m = mk & v & pm
                if m.sum() < 30: continue
                c = L.compare(y.astype(float)[:, None], m, ~mk & v & pm & wt & vol, key, day, B=1000)
                rows.append(dict(phut=mins, bien_the=vn_, nhan=nm, phan=part, n=int(m.sum()), mat_do=round(mk[pm].sum() / (pm.sum() / 2), 3), dau=round(y[m].mean() * 100, 1), nen=round(c['nen'][0] * 100, 1),
                                 lech=round(c['diff'][0] * 100, 1), lo=round(c['lo'][0] * 100, 1), hi=round(c['hi'][0] * 100, 1), co_nen=round(float(c['cover']), 3)))
R = pd.DataFrame(rows); R.to_csv('out_t8_gradient.csv', index=False)
R['s'] = R.apply(lambda r: f"{r.lech:+.1f}{'*' if r.lo > 0 or r.hi < 0 else ''} n{r.n}", axis=1)
pd.set_option('display.width', 320); pd.set_option('display.max_rows', 500)
print(R.pivot_table(index=['nhan', 'bien_the', 'phan'], columns='phut', values='s', aggfunc='first').to_string()); print('so phep so sanh:', len(R))
