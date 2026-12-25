# -*- coding: utf-8 -*-
"""Trần của "tín hiệu × bối cảnh": mô hình cây học trên các lệnh DEV, kiểm tiến dần theo thời gian (chỉ DEV).
Câu hỏi: nếu được phép kết hợp tuỳ ý mọi biến bias / zone / mức giá / footprint, nhóm lệnh tốt nhất NGOÀI MẪU
chạm đích 1:2 được bao nhiêu phần trăm?"""
import sys, time
from an_lib import *
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

DROP = {'i_sig', 'sess', 'date', 't', 'c', 'ext', 'U', 'split', 'held', 'entry', 'i_exit', 'mfe', 'mae', 'cR2', 'cHit', 'cN',
        'sl_dist', 'x_p1_i', 'x_p2_i', 'x_i_div', 'x_A_i', 'x_B_i', 'x_E_i', 'x_X_i', 'x_i_zone', 'x_h1', 'x_body', 'x_R',
        'x_bar_hi', 'x_bar_lo', 'x_zone_lo', 'x_zone_hi', 'x_cvd1', 'x_cvd2', 'kind', 'x_ref_kind', 'x_over'}


def features(E):
    X = pd.DataFrame(index=E.index)
    X['kind'] = E.kind.astype('category').cat.codes
    X['ref_prev'] = (E['x_ref_kind'] == 'prev').astype(float)
    X['overU'] = E['x_over'] / E.U
    X['cvdgap'] = (E['x_cvd2'] - E['x_cvd1']) * E.side          # DIV7: độ lệch CVD theo hướng lệnh
    for c in E.columns:
        if c in DROP or c.startswith('R') or (c.startswith('x') and c[1:2].isdigit()):
            continue
        if E[c].dtype.kind in 'fiub':
            X[c] = E[c].astype(float)
    return X


def walk(E, X, y, n_folds=5, first=0.35):
    ses = np.sort(E.sess.unique())
    cuts = np.linspace(int(len(ses) * first), len(ses), n_folds + 1).astype(int)
    p = np.full(len(E), np.nan)
    for a, b in zip(cuts[:-1], cuts[1:]):
        tr = E.sess.values < ses[a] - 0          # mọi phiên trước khối kiểm
        te = (E.sess.values >= ses[a]) & (E.sess.values <= ses[b - 1])
        m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=150,
                                           l2_regularization=2.0, random_state=0)
        m.fit(X.values[tr], y[tr])
        p[te] = m.predict_proba(X.values[te])[:, 1]
    return p


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sym = sys.argv[1] if len(sys.argv) > 1 else 'GC'
    E = build_ev.load(sym, 'DEV'); E = E[E.R2.notna() & E.U.notna()].reset_index(drop=True)
    X = features(E); y = (E.x2 == 1).values.astype(int)
    print(f'===== {sym} DEV: {len(E)} lệnh, {X.shape[1]} biến')
    t0 = time.time(); p = walk(E, X, y, n_folds=5 if sym == 'GC' else 3)
    ok = ~np.isnan(p); print(f'ngoài mẫu: {ok.sum()} lệnh, AUC = {roc_auc_score(y[ok], p[ok]):.3f}, nền hit = {y[ok].mean():.3f}, {time.time() - t0:.0f}s')
    O = E[ok].copy(); O['p'] = p[ok]
    rows = []
    for q in (0.5, 0.2, 0.1, 0.05, 0.02, 0.01):
        thr = O.p.quantile(1 - q); g = O[O.p >= thr]
        r = row(g, f'top {q:.0%} theo xác suất mô hình'); r['p_tb'] = g.p.mean(); rows.append(r)
    show(pd.DataFrame(rows), 'Nhóm lệnh mô hình chấm cao nhất (ngoài mẫu, R:R 1:2)')
    rows = []
    for thr in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60):
        g = O[O.p >= thr]
        if len(g):
            rows.append(row(g, f'p ≥ {thr:.2f}'))
    show(pd.DataFrame(rows), 'Theo ngưỡng xác suất tuyệt đối')
    # ổn định theo khối thời gian của top 5 %
    thr = O.p.quantile(0.95); g = O[O.p >= thr].copy(); g['khối'] = pd.qcut(g.sess, 4, labels=False, duplicates='drop')
    show(table(g, 'khối', ci=False), 'Top 5 % theo từng quãng thời gian')
    O[['i_sig', 'p']].to_pickle(os.path.join(data.out_dir(sym), 'gbm_oos_dev.pkl'))
