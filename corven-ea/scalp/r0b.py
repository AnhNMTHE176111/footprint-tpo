# -*- coding: utf-8 -*-
import sys, time
import numpy as np, pandas as pd
sys.path.insert(0, '../engine')
import data, sim, feat
from r0_ceiling import walk
from sklearn.metrics import roc_auc_score
pd.set_option('display.width', 250)
sys.stdout.reconfigure(encoding='utf-8')
D = data.load('NQ'); B = feat.load(D)
dev = np.flatnonzero(data.split_mask(D, 'DEV'))
i = np.r_[dev, dev]; sd = np.r_[np.ones(len(dev), np.int64), -np.ones(len(dev), np.int64)]
X0 = feat.signed(B, i, sd)
for s, nm, cond in ((3.75, 'yên: ar20 ≤ 6', X0.ar20 <= 6), (3.0, 'yên: ar20 ≤ 6', X0.ar20 <= 6), (3.75, 'vừa: 6 < ar20 ≤ 12', (X0.ar20 > 6) & (X0.ar20 <= 12)),
                    (3.75, 'tất cả', X0.ar20 > 0), (2.0, 'yên: ar20 ≤ 5', X0.ar20 <= 5)):
    T = sim.run2(D, i, sd, s)
    ok = (T.res_p > 0).values & X0.ar60.notna().values & cond.values
    Tk, X = T[ok].reset_index(drop=True), X0[ok].reset_index(drop=True)
    sess = D.sess[Tk.i_sig.values]
    sure = Tk.sure.values & np.isin(Tk.res_p.values, (1, 2)); y = (Tk.res_p.values == 1).astype(int)
    p = walk(sess, X.values, y, sure); o = ~np.isnan(p)
    print(f'\n== SL {s}, {nm}: {len(Tk)} lệnh, chắc chắn {sure.mean():.1%}, thắng (chắc chắn) {y[sure].mean():.1%}, hoà vốn {(1 + 0.5 / s) / 3:.1%}, '
          f'AUC ngoài mẫu {roc_auc_score(y[o & sure], p[o & sure]):.3f}')
    O = Tk[o].copy(); O['p'] = p[o]; O['sess'] = sess[o]
    print(pd.DataFrame([sim.summary(O[O.p >= O.p.quantile(1 - q)], f'top {q:.1%}', days=O.sess.nunique()) for q in (1.0, 0.2, 0.05, 0.02, 0.01)]).round(3).to_string(index=False))
