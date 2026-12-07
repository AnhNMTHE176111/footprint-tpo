#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fixture.py — xuất fixture cho test C# = Python của lớp "Vùng hợp lưu" (NQZ26, giá thật, tick 0,25).
  fixture/hl_m30_bars.csv        i,datetime(UTC),open,high,low,close,volume   (cùng định dạng fixture vùng mạnh)
  fixture/hl_m30_levels.csv.gz   i,price,volume                               (khối lượng theo giá của từng nến M30)
  fixture/hl_expected.json       tham số + từng ca: last (nến ĐANG CHẠY), start (CanonicalStart 35 ngày), now, kết quả
Mỗi ca chạy hl_ref.compute() trên đúng cửa sổ [start..last] bằng mảng thuần. Chỉ số nến trong JSON là chỉ số trong FILE."""
import os, sys, json, gzip, pickle, tempfile, datetime as dt
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import hl_ref as H

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('HL_CACHE', os.path.join(tempfile.gettempdir(), 'hl_nq_cache.pkl'))
TICK = 0.25
# (giờ UTC của nến đang chạy, now ghi đè | None = giá đóng nến đó, ghi chú)
CASES = [
    ('2026-11-24 06:30', None, 'giá trong vùng kháng cự + 2 kháng cự phía trên'),
    ('2026-11-24 06:30', 26800.0, 'now thấp hơn: 3 kháng cự trong bán kính ⇒ cắt còn 2 gần nhất'),
    ('2026-11-24 06:30', 27400.0, 'now phía trên cả 3 cụm ⇒ cả ba đổi vai thành hỗ trợ, biên đổi theo'),
    ('2026-11-24 09:30', None, 'một kháng cự HVN ngày + VAH hôm qua'),
    ('2026-11-24 15:30', None, 'không có vùng nào (giá rơi xa mọi cụm)'),
    ('2026-11-24 17:00', None, 'VP dạng đường (VAL hôm qua), vùng nới tới bề rộng tối thiểu'),
    ('2026-11-25 00:00', None, 'hỗ trợ · VP dạng đường'),
    ('2026-11-25 01:30', None, 'cùng cụm đó đổi vai thành kháng cự (mép gần nới tới đường VAL)'),
    ('2026-11-25 03:00', None, 'hai kháng cự; một vùng 2 thành phần HVN tuần + HVN ngày'),
    ('2026-11-25 23:30', None, 'một hỗ trợ + một kháng cự'),
    ('2026-11-26 01:00', None, 'hỗ trợ: mép trên nới theo hộp HVN rồi kẹp 0,45 U; giá ngay trên vùng'),
    ('2026-11-26 01:00', 26290.0, 'giá trong PHẦN NỚI của vùng hỗ trợ (ngoài lõi cụm): inside, phía vẫn là hỗ trợ'),
    ('2026-11-26 11:30', None, 'kháng cự bị kẹp bề rộng tối đa 0,45 U'),
    ('2026-11-27 00:00', None, '3 thành phần chồng: HVN tuần + HVN ngày + VAH hôm qua'),
    ('2026-11-27 10:30', None, 'hỗ trợ + kháng cự, có VWAP tuần trước'),
    ('2026-11-27 16:30', None, '3 vùng; một vùng 4 thành phần (HVN ngày + tuần gộp thành một cụm từ)'),
    ('2026-11-30 13:30', None, 'hai vùng sát nhau (< 0,30 U): chỉ giữ vùng mạnh hơn (bỏ kháng cự VAH tuần trước)'),
    ('2026-11-30 23:30', None, 'POC hôm qua + VWAP hôm qua + HVN ngày'),
    ('2026-12-01 19:00', None, 'không có vùng nào (ngoài bán kính 4 U)'),
    ('2026-12-02 06:30', None, 'hai hỗ trợ'),
    ('2026-12-03 00:00', None, 'hỗ trợ xa + kháng cự VAH hôm qua'),
    ('2026-12-03 04:30', None, 'cụm vừa bị vượt ⇒ hỗ trợ, bề rộng tối thiểu'),
    ('2026-12-03 04:30', 27545.0, 'now nằm trong cụm ⇒ phía theo nến đóng ngoài cụm gần nhất'),
    ('2026-12-03 09:00', None, 'nến gần cuối dữ liệu: hỗ trợ + kháng cự'),
]


def main():
    d = pickle.load(open(CACHE, 'rb'))
    m30 = d['m30']; lv_i, lv_tick, lv_vol = d['lv']
    t = m30['t']
    ts = lambda s: int(dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp())
    lasts = [int(np.searchsorted(t, ts(c[0]))) for c in CASES]
    for c, i in zip(CASES, lasts): assert t[i] == ts(c[0]), c
    i0 = min(H.canonical_start(t[:i + 1]) for i in lasts); i1 = max(lasts)
    sl = slice(i0, i1 + 1)
    T, O, Hh, L, C, V = (m30[k][sl] for k in 'tohlcv')
    m = (lv_i >= i0) & (lv_i <= i1)
    li, lt, lw = lv_i[m] - i0, lv_tick[m], lv_vol[m]
    os.makedirs(os.path.join(HERE, 'fixture'), exist_ok=True)
    with open(os.path.join(HERE, 'fixture', 'hl_m30_bars.csv'), 'w', newline='\n') as f:
        f.write('i,datetime,open,high,low,close,volume\n')
        for i in range(len(T)):
            f.write('%d,%s,%.2f,%.2f,%.2f,%.2f,%d\n' % (i, dt.datetime.utcfromtimestamp(int(T[i])).strftime('%Y-%m-%d %H:%M:%S'), O[i], Hh[i], L[i], C[i], V[i]))
    with gzip.open(os.path.join(HERE, 'fixture', 'hl_m30_levels.csv.gz'), 'wt', newline='\n', compresslevel=9) as f:
        f.write('i,price,volume\n')
        for q in range(len(li)): f.write('%d,%.2f,%d\n' % (li[q], lt[q] * TICK, lw[q]))
    ptr = np.searchsorted(li, np.arange(len(T) + 1))
    out = dict(sym='NQZ26', tick=TICK, row_ticks=2, history_days=35, params=H.P, thu_tu=H.THU_TU, ten=H.TEN, cases=[])
    for (when, now, note), la in zip(CASES, lasts):
        last = la - i0
        st = H.canonical_start(T[:last + 1])
        a, b = ptr[st], ptr[last + 1]
        r = H.compute(T[st:last + 1], O[st:last + 1], Hh[st:last + 1], L[st:last + 1], C[st:last + 1], li[a:b] - st, lt[a:b], lw[a:b], TICK, 2, now)
        fx = lambda i: int(i + st)
        out['cases'].append(dict(
            when_utc=when, note=note, last=int(last), start=int(st), j=fx(r['j']), now=r['now'], u=r['u'],
            levels=[dict(name=x['name'], lo=x['lo'], hi=x['hi'], band=x['band']) for x in r['levels']],
            clusters=[dict(pmin=x['pmin'], pmax=x['pmax'], n=x['n'], nhigh=x['nhigh'], newest=fx(x['newest']), oldest=fx(x['oldest']),
                           names=x['names'], vp_lo=x['vp_lo'], vp_hi=x['vp_hi']) for x in r['clusters']],
            zones=[dict(lo=z['lo'], hi=z['hi'], side=z['side'], inside=z['inside'], dist=z['dist'], n=z['n'], nhigh=z['nhigh'], names=z['names'],
                        label=z['label'], pmin=z['pmin'], pmax=z['pmax'], oldest=fx(z['oldest']), newest=fx(z['newest']), pts=[[fx(q[0]), q[1], q[2]] for q in z['pts']]) for z in r['zones']]))
        print(when, 'now %.2f' % r['now'], 'U %.2f' % r['u'], '|', ' | '.join('%s %.2f–%.2f' % (z['label'], z['lo'], z['hi']) for z in r['zones']) or '(không có vùng)')
    with open(os.path.join(HERE, 'fixture', 'hl_expected.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('nến', len(T), 'mức', len(li), 'ca', len(out['cases']))


if __name__ == '__main__':
    main()
