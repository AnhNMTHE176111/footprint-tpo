#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""splice_fixture.py — fixture cho bộ chặn chỗ nối (splice_ref.py): nến M30 của mã liên tục /NQ:XCME 18/06 → 24/12/2026 (giá THÔ, có 2 chỗ nối thật).
  fixture/splice_nq_m30.csv     i,datetime(UTC),open,close
  fixture/splice_expected.json  root, tick, jump (ngưỡng cũ = 20 × 10 × tick), params, splices (luật mới), splices_old (luật cũ, để so),
                                rolls_true (2 chỗ nối thật, đo bằng cách so với NQZ26 / NQH27), cases dựng tay cho root_of / third_friday / in_roll_window
Nguồn: data-export/data-footprint/fp_NQ_XCME_Time_20260618-20261215_180d_bars.csv (M1) + fp_NQ_XCME_Time_20260925-20261224_89d23h_bars.csv (M5, phần sau 15/12)."""
import os, sys, json, datetime as dt
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import splice_ref as R

HERE = os.path.dirname(os.path.abspath(__file__))
FP = os.path.join(os.path.abspath(os.path.join(HERE, '..', '..', '..')), 'data-export', 'data-footprint')
TICK = 0.25


def main():
    a = pd.read_csv(os.path.join(FP, 'fp_NQ_XCME_Time_20260618-20261215_180d_bars.csv'), usecols=['datetime', 'open', 'close'], parse_dates=['datetime'])
    b = pd.read_csv(os.path.join(FP, 'fp_NQ_XCME_Time_20260925-20261224_89d23h_bars.csv'), usecols=['datetime', 'open', 'close'], parse_dates=['datetime'])
    cut = a['datetime'].max().floor('30min')                       # nến M30 cuối của file M1 có thể thiếu ⇒ lấy từ file M5
    x = pd.concat([a[a['datetime'] < cut], b[b['datetime'] >= cut]]).sort_values('datetime')
    x['t30'] = x['datetime'].dt.floor('30min')
    g = x.groupby('t30', sort=True)
    m = pd.DataFrame({'o': g['open'].first(), 'c': g['close'].last()}).reset_index()
    t = m['t30'].values.astype('datetime64[s]').astype(np.int64)
    jump = 20.0 * 10.0 * TICK
    new = R.splices(t, m['o'].values, m['c'].values, 'NQ', jump)
    old = R.splices(t, m['o'].values, m['c'].values, '', jump)
    s = lambda i: str(m['t30'].iloc[i])
    with open(os.path.join(HERE, 'fixture', 'splice_nq_m30.csv'), 'w', newline='\n') as f:
        f.write('i,datetime,open,close\n')
        for i in range(len(m)): f.write('%d,%s,%.2f,%.2f\n' % (i, m['t30'].iloc[i].strftime('%Y-%m-%d %H:%M:%S'), m['o'].iloc[i], m['c'].iloc[i]))
    ts = lambda q: int(dt.datetime.strptime(q, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp())
    out = dict(sym='/NQ:XCME', root='NQ', tick=TICK, jump=jump, params=R.P, quarterly=list(R.QUARTERLY),
               splices=[dict(i=int(i), when_utc=s(i), jump=float(m['o'].iloc[i] - m['c'].iloc[i - 1])) for i in new],
               splices_old=[dict(i=int(i), when_utc=s(i), jump=float(m['o'].iloc[i] - m['c'].iloc[i - 1])) for i in old],
               rolls_true=['2026-09-14 22:00:00', '2026-12-13 23:00:00'],
               root_of=[[q, R.root_of(q)] for q in ['/NQ:XCME', '/MNQ:XCME', '/ES:XCME', 'NQ', '/GC:XCEC', 'NQH27', 'MNQZ26', 'ESH7', '/MES', ' /nq:xcme ', '', 'MGC', '/MBT:XCME']],
               third_friday=[[y, mth, str(R.third_friday(y, mth))] for y in (2026, 2027, 2028) for mth in R.QUARTER_MONTHS],
               in_roll_window=[[q, R.in_roll_window(ts(q), R.P['SpliceRollDays'])] for q in
                               ['2026-09-08 23:59', '2026-09-09 00:00', '2026-09-14 22:00', '2026-09-18 23:30', '2026-09-19 00:00', '2026-12-08 23:00', '2026-12-09 23:00',
                                '2026-12-13 23:00', '2026-12-18 21:00', '2026-12-20 23:00', '2026-11-17 23:00', '2027-03-10 00:00', '2027-03-19 12:00', '2027-03-20 00:00', '2026-12-31 23:30', '2027-01-01 00:00']])
    with open(os.path.join(HERE, 'fixture', 'splice_expected.json'), 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1)
    print('nến M30', len(m), m['t30'].iloc[0], '→', m['t30'].iloc[-1])
    print('luật MỚI:', [(x['when_utc'], x['jump']) for x in out['splices']])
    print('luật CŨ :', len(old), 'lần:', [(x['when_utc'][5:16], x['jump']) for x in out['splices_old']])
    print('root_of:', out['root_of'])
    print('third_friday:', out['third_friday'])
    print('in_roll_window:', out['in_roll_window'])
    assert set(out['rolls_true']) <= {x['when_utc'] for x in out['splices']}, 'luật mới phải bắt đủ 2 chỗ nối thật'


if __name__ == '__main__':
    main()
