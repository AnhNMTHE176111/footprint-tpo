# -*- coding: utf-8 -*-
"""Vòng 8 — lệnh có đủ điều kiện "một bên thua, một bên thắng" và thuận bias / xu hướng không, và nếu chỉ lấy lệnh đủ điều kiện
thì tỉ lệ thắng ra sao (giai đoạn học, R:R 1:2).      python r8_dieu_kien.py

"Một bên thua, một bên thắng" (đo được bằng footprint M1 / M5):
  ABS  hấp thụ rồi test lại — bên đánh chủ động vào cực trị bị hấp thụ, giá quay ngược;
  TRAP phá vỡ thất bại — bên vào theo cú phá bị kẹt;
  EXH  kiệt sức — bên đang đẩy hết lực ở cực trị.
Ba loại còn lại (phân kỳ CVD, ô POC lệch một bên, test lại chuỗi mất cân bằng) chỉ cho thấy một bên MẠNH, không cho thấy bên kia thua.
Bias = xu hướng cấu trúc H1 và H4; xu hướng = cấu trúc M15 (engine/structure.py), nhìn theo hướng lệnh."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, ctx, trig, feat, sim
from r1_mo_sl import dedup
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500)
COST = 0.5
LOSER = ('ABS', 'TRAP', 'EXH')


def run(D, G, X, m, stop):
    """stop = số điểm cố định, hoặc 'ext' = sau cực trị của tín hiệu 1 điểm."""
    g = G[m]; i, sd = g.i_sig.values.astype(np.int64), g.side.values.astype(np.int64)
    if stop == 'ext':
        s = sd * (D.c[i] - (g.ext.values - sd * 1.0)); ok = s >= 1.0
        T = sim.run2(D, i[ok], sd[ok], s[ok], cost=COST, max_bars=600)
    else:
        T = sim.run2(D, i, sd, float(stop), cost=COST)
    T = T[T.res_p > 0].reset_index(drop=True)
    return T[dedup(T)].reset_index(drop=True)


def line(T, days, label):
    if len(T) == 0:
        return dict(nhom=label, n=0)
    sure = T.sure.values; w = sure & (T.res_p.values == 1); ls = sure & (T.res_p.values == 2)
    return dict(nhom=label, n=len(T), per_day=len(T) / days, wr_lo=(T.res_p.values == 1).mean(), wr_sure=w.sum() / max(w.sum() + ls.sum(), 1),
                wr_hi=(T.res_o.values == 1).mean(), R_lo=T.R_p.mean(), R_hi=T.R_o.mean())


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); B = feat.load(D)
    dev = data.split_mask(D, 'DEV'); days = len(np.unique(D.sess[dev]))
    G = trig.load('NQ'); G = G[G.i_sig >= 0]; G = G[dev[G.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    X = feat.signed(B, G.i_sig.values, G.side.values)
    los = G.kind.isin(LOSER).values
    t15, t60, t240 = (X.tr_15 > 0).values, (X.tr_60 > 0).values, (X.tr_240 > 0).values
    n15, n60, n240 = (X.tr_15 < 0).values, (X.tr_60 < 0).values, (X.tr_240 < 0).values
    allm = np.ones(len(G), bool)
    # ---- 1) trong bản gốc (stop-loss 3 điểm) bao nhiêu lệnh / lệnh thua đủ điều kiện
    T0 = run(D, G, X, allm, 3.0)
    idx = pd.Series(np.arange(len(G)), index=G.i_sig.values * 4 + (G.side.values > 0) * 2 + 0).groupby(level=0).first()
    key = T0.i_sig.values * 4 + (T0.side.values > 0) * 2
    q = idx.reindex(key).values.astype(int)
    lossm = T0.sure.values & (T0.res_p.values == 2)
    print(f'### Bản gốc stop-loss 3 điểm: {len(T0)} lệnh, {lossm.sum()} lệnh thua chắc chắn. Trong số lệnh thua:')
    for nm, m in (('có "một bên thua" (ABS / TRAP / EXH)', los), ('thuận xu hướng M15', t15), ('ngược xu hướng M15', n15), ('thuận bias H1', t60), ('ngược bias H1', n60),
                  ('thuận bias H4', t240), ('ngược bias H4', n240), ('thuận cả M15 + H1 + H4', t15 & t60 & t240),
                  ('đủ cả hai: một bên thua + thuận M15 + H1', los & t15 & t60), ('đủ cả ba: một bên thua + thuận M15 + H1 + H4', los & t15 & t60 & t240)):
        print(f'  {nm:55s} {m[q][lossm].mean():6.1%} lệnh thua   ({m[q].mean():6.1%} mọi lệnh)')
    # ---- 2) chỉ lấy lệnh đủ điều kiện
    groups = (('mọi tín hiệu', allm), ('một bên thua (ABS / TRAP / EXH)', los), ('  + thuận xu hướng M15', los & t15), ('  + thuận bias H1', los & t60),
              ('  + thuận M15 + H1', los & t15 & t60), ('  + thuận M15 + H1 + H4', los & t15 & t60 & t240),
              ('  ngược M15 + H1 (để so)', los & n15 & n60),
              ('riêng ABS hấp thụ', (G.kind == 'ABS').values), ('  ABS + thuận M15 + H1', (G.kind == 'ABS').values & t15 & t60),
              ('riêng TRAP phá vỡ thất bại', (G.kind == 'TRAP').values), ('  TRAP + thuận M15 + H1', (G.kind == 'TRAP').values & t15 & t60),
              ('mọi tín hiệu + thuận M15 + H1 + H4', t15 & t60 & t240))
    for stop, title, be in ((3.0, 'stop-loss 3 điểm, đích 6 điểm (hoà vốn 38,9 %)', None), ('ext', 'stop-loss sau cực trị của tín hiệu (trung vị ~15 điểm), đích gấp đôi (hoà vốn ~34,5 %)', None)):
        rows = [line(run(D, G, X, m, stop), days, nm) for nm, m in groups]
        print(f'\n### {title}'); print(pd.DataFrame(rows).round(3).to_string(index=False))
