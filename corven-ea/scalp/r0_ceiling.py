# -*- coding: utf-8 -*-
"""Vòng 0 — trần: nếu vào market ở MỌI nến M1 (cả buy lẫn sell), stop hẹp, R:R 1:2 thì mô hình cây dùng toàn bộ
bối cảnh chọn được nhóm lệnh thắng bao nhiêu phần trăm NGOÀI MẪU? (chỉ giai đoạn học; kiểm tiến dần theo phiên)"""
import sys, time
import numpy as np, pandas as pd
sys.path.insert(0, '../engine')
import data, sim, feat
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

pd.set_option('display.width', 250)


def walk(sess, X, y, use, n_folds=4, first=0.4):
    ses = np.unique(sess)
    cuts = np.linspace(int(len(ses) * first), len(ses), n_folds + 1).astype(int)
    p = np.full(len(y), np.nan)
    for a, b in zip(cuts[:-1], cuts[1:]):
        tr = (sess < ses[a]) & use
        te = (sess >= ses[a]) & (sess <= ses[b - 1])
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.04, max_leaf_nodes=31, min_samples_leaf=300,
                                           l2_regularization=2.0, random_state=0)
        m.fit(X[tr], y[tr])
        p[te] = m.predict_proba(X[te])[:, 1]
    return p


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    s = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    D = data.load('NQ'); B = feat.load(D)
    dev = np.flatnonzero(data.split_mask(D, 'DEV'))
    i = np.r_[dev, dev]; sd = np.r_[np.ones(len(dev), np.int64), -np.ones(len(dev), np.int64)]
    T = sim.run2(D, i, sd, s)
    X = feat.signed(B, i, sd)
    ok = (T.res_p > 0).values & X.ar60.notna().values
    T, X = T[ok].reset_index(drop=True), X[ok].reset_index(drop=True)
    sess = D.sess[T.i_sig.values]
    sure = T.sure.values & np.isin(T.res_p.values, (1, 2))
    y = (T.res_p.values == 1).astype(int)
    print(f'SL {s} điểm, đích {2 * s}: {len(T)} lệnh, chắc chắn {sure.mean():.1%}, thắng trong phần chắc chắn {y[sure].mean():.1%}, '
          f'hoà vốn cần {(1 + 0.5 / s) / 3:.1%}')
    t0 = time.time()
    p = walk(sess, X.values, y, sure)
    o = ~np.isnan(p)
    print(f'ngoài mẫu {o.sum()} lệnh, AUC trên phần chắc chắn = {roc_auc_score(y[o & sure], p[o & sure]):.3f}, {time.time() - t0:.0f}s')
    O = T[o].copy(); O['p'] = p[o]; O['sess'] = sess[o]
    rows = []
    for q in (1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005):
        g = O[O.p >= O.p.quantile(1 - q)]
        r = sim.summary(g, f'top {q:.1%}', days=O.sess.nunique()); rows.append(r)
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    g = O[O.p >= O.p.quantile(0.98)].copy(); g['khoi'] = pd.qcut(g.sess, 4, labels=False, duplicates='drop')
    print('top 2 % theo quãng thời gian:')
    print(pd.DataFrame([sim.summary(x, k) for k, x in g.groupby('khoi')]).round(3).to_string(index=False))
    # biến nào tách thắng / thua (phần chắc chắn, toàn DEV): AUC một biến
    au = []
    for col in X.columns:
        z = X[col].values; m = sure & ~np.isnan(z)
        au.append((col, roc_auc_score(y[m], z[m])))
    au = pd.DataFrame(au, columns=['bien', 'auc']); au['lech'] = (au.auc - 0.5).abs()
    print(au.sort_values('lech', ascending=False).head(25).round(4).to_string(index=False))
