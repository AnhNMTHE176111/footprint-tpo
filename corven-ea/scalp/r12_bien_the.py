# -*- coding: utf-8 -*-
"""Vòng 12 — setup A cộng từng điều kiện người học nêu trong nhận xét (giai đoạn học, R:R 1:2, một vị thế một lúc).
    python r12_bien_the.py
Mỗi biến thể: lọc tín hiệu TRƯỚC rồi mới chấm; in cả hai nửa giai đoạn học và khoảng tin cậy 90 % của R (bốc lại theo phiên)."""
import sys
import numpy as np, pandas as pd
import trap
from trap import data
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500)


def boot(D, T, k=2000, seed=7):
    """Khoảng tin cậy 90 % của R trung bình (kịch bản xấu), bốc lại nguyên phiên."""
    if len(T) < 20:
        return (np.nan, np.nan)
    ses = D.sess[T.i_sig.values]; u = np.unique(ses)
    g = pd.DataFrame(dict(s=ses, r=T.R_p.values)).groupby('s').r.agg(['sum', 'count']).reindex(u).values
    rng = np.random.default_rng(seed); ix = rng.integers(0, len(u), (k, len(u)))
    m = g[ix, 0].sum(1) / np.maximum(g[ix, 1].sum(1), 1)
    return tuple(np.percentile(m, [5, 95]).round(3))


def row(D, S, days, mid, label, rr=2.0, **kw):
    T = trap.score(D, S, rr=rr, **kw)
    r = trap.line(T, days, label, rr)
    if len(T) == 0:
        return r
    ses = D.sess[T.i_sig.values]
    for nm, m in (('nua_dau', ses <= mid), ('nua_sau', ses > mid)):
        t = T[m]
        r[nm] = f"{len(t)}: {(t.res_p.values == 1).mean():.3f}..{(t.res_o.values == 1).mean():.3f} R{t.R_p.mean():+.2f}" if len(t) else ''
    r['R_90'] = '%+.2f..%+.2f' % boot(D, T)
    return r


def load(D, P, **kw):
    dev = data.split_mask(D, 'DEV')
    S = trap.setup_a(P, **kw); S = S[dev[S.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    X = trap.features(D, P, S)
    return pd.concat([S, X[[c for c in X.columns if c not in S.columns]]], axis=1)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); P = trap.prep(D)
    dev = data.split_mask(D, 'DEV'); su = np.unique(D.sess[dev]); days = len(su); mid = np.median(su)
    S = load(D, P)
    sw = S.since >= 20
    V = (('V0 trap + xác nhận (bản nền)', np.ones(len(S), bool)),
         ('V1 + trap ở đỉnh / đáy ≥ 20 nến', sw),
         ('V2 V1 + nến xác nhận không kẹt bóng phe mình', sw & ~S.cf_ctrap),
         ('V3 trap + phân kỳ CVD (giá vượt, CVD không vượt)', S.div1),
         ('V3b phân kỳ, chỉ nến xác nhận sau trap (bỏ vào ngay nến trap)', S.div1 & (S.gap > 0)),
         ('V3c phân kỳ, vào ngay nến trap', S.div1 & (S.gap == 0)),
         ('V4 trap ở nhịp hồi (≥ 20 nến) thuận H1', sw & (S.tr_60 > 0)),
         ('V4b nhịp hồi thuận M15 + H1', sw & (S.tr_60 > 0) & (S.tr_15 > 0)),
         ('V4c nhịp hồi thuận H1 + H4', sw & (S.tr_60 > 0) & (S.tr_240 > 0)),
         ('V5 V3 hoặc V4', S.div1 | (sw & (S.tr_60 > 0))),
         ('V6 V5 + nến xác nhận không kẹt bóng phe mình', (S.div1 | (sw & (S.tr_60 > 0))) & ~S.cf_ctrap),
         ('ngược lại của V5 (trap còn lại)', ~(S.div1 | (sw & (S.tr_60 > 0)))),
         ('trap ngược H1, không phân kỳ', (S.tr_60 < 0) & ~S.div1))
    print('### Setup A + điều kiện, R:R 1:2 (giai đoạn học). wr_lo .. wr_hi = kịch bản xấu .. tốt; R_90 = khoảng tin cậy 90 % của R (xấu)')
    print(pd.DataFrame([row(D, S[np.asarray(m, bool)], days, mid, nm) for nm, m in V]).round(3).to_string(index=False))
    for nm, m in (('V3', S.div1), ('V5', S.div1 | (sw & (S.tr_60 > 0)))):
        print(f'\n### {nm} theo từng mức R:R')
        print(pd.DataFrame([row(D, S[np.asarray(m, bool)], days, mid, f'1:{rr:g}', rr=rr) for rr in (1.0, 1.5, 2.0, 2.5, 3.0)]).round(3).to_string(index=False))
