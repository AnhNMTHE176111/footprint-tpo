# -*- coding: utf-8 -*-
"""Vòng 7 — đặt stop-loss SAU một "khu vực an toàn" thay vì cách giá vào một số điểm cố định (giai đoạn học, R:R 1:2).

Mỗi kiểu khu vực: stop-loss = mép xa của khu vực + đệm 1 điểm; đích = 2 lần khoảng stop-loss; vào market ở giá mở nến kế.
Đo trên (a) 6 loại tín hiệu của engine/trig.py, một vị thế một lúc và (b) vào ngẫu nhiên — để biết khu vực có thật sự "an toàn"
(giá chạm stop-loss ít hơn 2 trên 3 lần) hay không.      python r7_sl_vung.py"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, ctx, trig, feat, pha, sim
from r1_mo_sl import dedup
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500)
BUF, COST = 1.0, 0.5


def zones(D, C, i, sd, ext=None):
    """Giá stop-loss theo từng kiểu khu vực (NaN nếu không có). -> dict tên -> mảng giá."""
    buy = sd > 0
    c = D.c[i]
    Z = {}
    if ext is not None:
        Z['sau cực trị của tín hiệu'] = ext - sd * BUF
    for m, nm in ((5, 'M5'), (15, 'M15'), (60, 'H1')):
        lv = np.where(buy, C[f's{m}_5_sw_lo'][i], C[f's{m}_5_sw_hi'][i])
        Z[f'sau đáy / đỉnh cấu trúc {nm}'] = lv - sd * BUF
    for m, nm in ((5, 'M5'), (15, 'M15'), (60, 'H1')):
        lv = np.where(buy, C[f's{m}_5_obD_lo'][i], C[f's{m}_5_obS_hi'][i])
        Z[f'sau Order Block {nm}'] = lv - sd * BUF
    for k in (15, 60, 240):
        hi, lo, _, _ = pha.roll_ext(D, k)
        Z[f'sau đáy / đỉnh {k} nến'] = np.where(buy, lo[i], hi[i]) - sd * BUF
    # mức tham chiếu gần nhất phía sau lệnh, cách giá ít nhất 3 điểm
    L = np.vstack([C[n].astype(float)[i] for n in feat.LEVELS])
    d = sd[None, :] * (c[None, :] - L)                    # > 0: mức nằm phía sau lệnh
    d[~(d >= 3.0)] = np.inf
    j = d.argmin(0); dmin = d.min(0)
    lv = np.where(np.isfinite(dmin), L[j, np.arange(len(i))], np.nan)
    Z['sau mức VA / POC / VWAP / đỉnh đáy phiên gần nhất'] = lv - sd * BUF
    return Z


def score(D, i, sd, sl, one=True):
    dist = sd * (D.c[i] - sl)
    ok = np.isfinite(dist) & (dist >= 1.0)
    T = sim.run2(D, i[ok], sd[ok], dist[ok], cost=COST, max_bars=600)
    T = T[T.res_p > 0].reset_index(drop=True)
    if one:
        T = T[dedup(T)].reset_index(drop=True)
    return T


def line(T, days, label):
    if len(T) == 0:
        return dict(kieu=label, n=0)
    sure = T.sure.values; w = sure & (T.res_p.values == 1); ls = sure & (T.res_p.values == 2)
    return dict(kieu=label, n=len(T), per_day=len(T) / days, sl_trung_vi=T.s.median(), amb=1 - sure.mean(),
                wr_lo=(T.res_p.values == 1).mean(), wr_sure=w.sum() / max(w.sum() + ls.sum(), 1), wr_hi=(T.res_o.values == 1).mean(),
                R_lo=T.R_p.mean(), R_hi=T.R_o.mean(), het_gio=(T.res_p.values == 4).mean())


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); C = ctx.load('NQ')
    dev = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[dev]); days = len(ses); mid = np.median(ses)
    G = trig.load('NQ'); G = G[G.i_sig >= 0]; G = G[dev[G.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    i, sd, ext = G.i_sig.values.astype(np.int64), G.side.values.astype(np.int64), G.ext.values.astype(float)
    rng = np.random.default_rng(5)
    ri = np.sort(rng.choice(np.flatnonzero(dev)[:-2], 30000, replace=False)); rs = rng.choice(np.array([-1, 1]), len(ri))
    Zs, Zr = zones(D, C, i, sd, ext), zones(D, C, ri, rs)
    rows, rows4, rowsr = [], [], []
    for nm, sl in Zs.items():
        T = score(D, i, sd, sl)
        r = line(T, days, nm); a = D.sess[T.i_sig.values] <= mid
        r['lo_nua_dau'] = (T.res_p.values[a] == 1).mean(); r['lo_nua_sau'] = (T.res_p.values[~a] == 1).mean()
        rows.append(r)
        d = sd * (D.c[i] - sl); k = np.isfinite(d) & (d >= 1.0) & (d < 4.0)
        rows4.append(line(score(D, i[k], sd[k], sl[k]), days, nm))
        if nm in Zr:
            rowsr.append(line(score(D, ri, rs, Zr[nm], one=False), days, nm))
    print('### 6 loại tín hiệu, stop-loss sau khu vực an toàn, R:R 1:2 (không có lợi thế = 33,3 %; có phí thì cần hơn thế)')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    print('\n### Như trên nhưng chỉ lấy lệnh mà stop-loss sau khu vực vẫn dưới 4 điểm')
    print(pd.DataFrame(rows4).round(3).to_string(index=False))
    print('\n### Vào ngẫu nhiên, cùng cách đặt stop-loss (khu vực có "an toàn" hơn mức 33,3 % không)')
    print(pd.DataFrame(rowsr).round(3).to_string(index=False))
