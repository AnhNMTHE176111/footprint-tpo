# -*- coding: utf-8 -*-
"""Fable do tren TRAIN (2026-09-14 -> 2026-11-06). TUYET DOI khong doc dong nao co datetime >= TRAIN_END.
Cache de o thu muc tam (bien FABIO_CACHE), khong commit."""
import os, pickle
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
DD = os.path.join(REPO, 'data-export', 'data-footprint')
F_A = os.path.join(DD, 'fp_NQZ26_XCME_Time_20260204-20261125_293d16h.csv')
F_B = os.path.join(DD, 'fp_NQZ26_XCME_Time_20261103-20261203_30d.csv')
T0, TRAIN_END = '2026-09-13 22:00:00', '2026-11-07 00:00:00'   # lay tu toi CN 13/09 (phien dem cua 14/09)
CACHE = os.environ.get('FABIO_CACHE', os.path.join(os.environ.get('TEMP', '.'), 'fabio_cache'))
TICK = 0.25
NY = ZoneInfo('America/New_York')

def _read(path, lo=T0, hi=TRAIN_END):
    parts = []
    for ch in pd.read_csv(path, chunksize=2_000_000):
        ch = ch[(ch['datetime'] >= lo) & (ch['datetime'] < hi)]
        if len(ch): parts.append(ch)
    return pd.concat(parts, ignore_index=True)

def load(which='A', lo=T0, hi=TRAIN_END):
    assert hi <= TRAIN_END, 'cam nhin TEST'
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, 'train_%s_%s_%s.pkl' % (which, lo[:10], hi[:10]))
    if os.path.exists(fn): return pickle.load(open(fn, 'rb'))
    p = F_A if which == 'A' else F_B
    lv = _read(p, lo, hi); bars = _read(p.replace('.csv', '_bars.csv'), lo, hi)
    for d in (lv, bars):
        d['t'] = pd.to_datetime(d['datetime'])
    lv['tk'] = np.round(lv['price'] / TICK).astype(np.int64)
    pickle.dump((bars, lv), open(fn, 'wb'), protocol=4)
    return bars, lv

def add_session(d):
    """them cot: ny (gio NY), day (ngay giao dich = ngay NY cua phien, 18:00 NY tro di thuoc ngay hom sau), seg: 'RTH' 09:30-16:00, 'ON' 18:00->09:30, 'POST' 16:00-17:00"""
    ny = d['t'].dt.tz_localize('UTC').dt.tz_convert(NY)
    hm = ny.dt.hour * 60 + ny.dt.minute
    day = ny.dt.normalize().dt.tz_localize(None)
    day = day.where(hm < 18 * 60, day + pd.Timedelta(days=1))
    d['hm'] = hm.values; d['day'] = day.values
    d['seg'] = np.where((hm >= 570) & (hm < 960), 'RTH', np.where((hm >= 960) & (hm < 1080), 'POST', 'ON'))
    return d
