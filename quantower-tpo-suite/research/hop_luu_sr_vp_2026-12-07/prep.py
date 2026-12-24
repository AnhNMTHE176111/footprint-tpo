#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prep.py — bộ đệm NQZ26 cho nghiên cứu hợp lưu S/R × VP (giá THẬT, tick 0,25).
Nguồn: file 293 ngày (từ 2026-09-13 21:30 UTC, lúc NQZ26 thành hợp đồng chính) tới trước nến đầu của file 30 ngày,
sau đó dùng file 30 ngày (03/11 → 03/12). Xuất pickle (ngoài repo, đặt HL_CACHE để đổi chỗ):
  m1: t[s], o, h, l, c ; m30: t[s], o, h, l, c, v ; lv: (i30, tick = round(giá/0,25), vol, delta) theo từng nến M30
  (delta = cột delta của file export = ask_vol − bid_vol; thêm 2026-12-24 cho delta level của lớp gần)."""
import os, pickle, sys, tempfile
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
FP = os.path.join(ROOT, 'data-export', 'data-footprint')
CACHE = os.environ.get('HL_CACHE', os.path.join(tempfile.gettempdir(), 'hl_nq_cache.pkl'))
TICK = 0.25
SRC = [('fp_NQZ26_XCME_Time_20260204-20261125_293d16h', '2026-09-13 21:30:00', '2026-11-03 10:17:00'),
       ('fp_NQZ26_XCME_Time_20261103-20261203_30d', '2026-11-03 10:17:00', None)]


def load_one(stem, t_from, t_to):
    bars = pd.read_csv(os.path.join(FP, stem + '_bars.csv'), usecols=['bar_idx', 'datetime', 'open', 'high', 'low', 'close', 'volume'], parse_dates=['datetime'])
    bars = bars.sort_values('datetime').drop_duplicates('datetime', keep='last')
    keep = np.ones(len(bars), bool)
    if t_from: keep &= (bars['datetime'] >= pd.Timestamp(t_from)).values
    if t_to: keep &= (bars['datetime'] < pd.Timestamp(t_to)).values
    bars = bars[keep].reset_index(drop=True)
    idx2t = pd.Series(bars['datetime'].values, index=bars['bar_idx'].values)
    parts = []
    for ch in pd.read_csv(os.path.join(FP, stem + '.csv'), usecols=['bar_idx', 'price', 'volume', 'delta'], chunksize=3_000_000):
        t = idx2t.reindex(ch['bar_idx'].values).values
        ok = ~pd.isna(t)
        if not ok.any(): continue
        g = pd.DataFrame({'t30': pd.DatetimeIndex(t[ok]).floor('30min'), 'tick': np.round(ch['price'].values[ok] / TICK).astype(np.int64),
                          'vol': ch['volume'].values[ok].astype(np.float64), 'dlt': ch['delta'].values[ok].astype(np.float64)})
        parts.append(g.groupby(['t30', 'tick'], sort=False)[['vol', 'dlt']].sum().reset_index())
        print('  ', stem[-20:], len(parts), flush=True)
    lv = pd.concat(parts).groupby(['t30', 'tick'], sort=True)[['vol', 'dlt']].sum().reset_index()
    return bars, lv


def main():
    bs, ls = [], []
    for stem, a, b in SRC:
        bb, ll = load_one(stem, a, b); bs.append(bb); ls.append(ll)
    bars = pd.concat(bs).sort_values('datetime').reset_index(drop=True)
    lv = pd.concat(ls).groupby(['t30', 'tick'], sort=True)[['vol', 'dlt']].sum().reset_index()
    bars['t30'] = bars['datetime'].dt.floor('30min')
    g = bars.groupby('t30', sort=True)
    m30 = pd.DataFrame({'o': g['open'].first(), 'h': g['high'].max(), 'l': g['low'].min(), 'c': g['close'].last(), 'v': g['volume'].sum()}).reset_index()
    t30 = m30['t30'].values
    i30 = np.searchsorted(t30, lv['t30'].values)
    sec = lambda x: x.astype('datetime64[s]').astype(np.int64)
    d = dict(m1={k: bars[c].values for k, c in (('o', 'open'), ('h', 'high'), ('l', 'low'), ('c', 'close'))},
             m30={k: m30[k].values.astype(float) for k in 'ohlcv'},
             lv=(i30.astype(np.int32), lv['tick'].values.astype(np.int64), lv['vol'].values.astype(np.float64), lv['dlt'].values.astype(np.float64)))
    d['m1']['t'] = sec(bars['datetime'].values); d['m30']['t'] = sec(t30)
    with open(CACHE, 'wb') as f: pickle.dump(d, f, protocol=4)
    print('M1', len(bars), 'M30', len(m30), 'lv', len(lv), bars['datetime'].min(), bars['datetime'].max(), '->', CACHE)


if __name__ == '__main__':
    main()
