#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fixture.py — xuất fixture cho test C# = Python của lớp "Vùng hợp lưu" (NQZ26, giá thật, tick 0,25).
  fixture/hl_m30_bars.csv        i,datetime(UTC),open,high,low,close,volume   (cùng định dạng fixture vùng mạnh)
  fixture/hl_m30_levels.csv.gz   i,price,volume,delta                         (khối lượng + delta theo giá của từng nến M30; delta thêm 2026-12-24)
  fixture/hl_expected.json       tham số + từng ca: last (nến ĐANG CHẠY), start (CanonicalStart 30 ngày), now, kết quả
                                 (levels = bước 1 — thành phần chỉ dành cho lớp gần có near = true, delta level có thêm x;
                                  clusters = cụm 30 ngày có VP, near = cụm LỚP GẦN đủ điều kiện, fresh = hộp HVN chờ trước khi lọc chồng,
                                  zones = thứ được vẽ, mỗi vùng có near = true / false;
                                  zones_no_near = thứ được vẽ khi TẮT lớp gần (HlNearMin = 0) = đúng bản 15/12 — để test hồi quy)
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
    ('2026-11-24 06:30', None, 'thứ Ba; cửa sổ bắt đầu đúng đầu tuần 26/10 (tuần 0 TRỌN 230 nến) vẫn KHÔNG dựng profile tuần ⇒ chỉ tuần trước, 09/11, 02/11; 1 hỗ trợ + 5 kháng cự, vẽ hết'),
    ('2026-11-24 06:30', 26800.0, 'now dưới cụm thấp nhất ⇒ cả 6 vùng là kháng cự; vùng HVN/POC hôm qua đổi biên theo phía'),
    ('2026-11-24 06:30', 27400.0, 'now trên hai cụm thấp ⇒ hai hỗ trợ; vùng HVN/POC tuần trước nới mép trên rồi kẹp bề rộng tối đa'),
    ('2026-11-24 09:30', None, '7 kháng cự, không hỗ trợ; có VAH hôm qua (VP dạng đường)'),
    ('2026-11-25 00:00', None, 'thứ Tư: có HVN tuần này (tới hết hôm qua); hỗ trợ VAL hôm qua; tuần 0 bị cắt còn 226 nến'),
    ('2026-11-25 01:30', None, 'cụm VAL hôm qua đổi vai thành kháng cự (mép gần nới tới đường VAL)'),
    ('2026-11-25 03:00', None, 'hộp HVN tuần này vừa đủ điều kiện chờ (giá rời xuống ≥ 2 U, chưa quay lại) ⇒ vẽ nguyên hộp, phía kháng cự; hộp HVN hôm qua nằm trùng chỗ bị bỏ (hộp tuần xếp trước)'),
    ('2026-11-25 23:30', None, 'hộp chờ HVN hôm qua (hỗ trợ, xa dưới giá); có vùng đúng bề rộng tối thiểu và vùng bị kẹp bề rộng tối đa; 2 cụm bị bỏ vì sát vùng mạnh hơn'),
    ('2026-11-27 06:00', None, 'hộp chờ HVN tuần này phía dưới (hộp HVN hôm qua trùng chỗ bị bỏ); giá trong vùng hỗ trợ HVN tuần này (inside); tuần 0 bị cắt còn 122 nến (≥ MinWeekBars) vẫn bỏ'),
    ('2026-11-27 10:30', None, 'hai kỳ trong một vùng: HVN tuần này + VWAP tuần trước'),
    ('2026-11-27 14:30', None, 'nến ĐANG CHẠY chạm hộp chờ (now trong hộp) ⇒ nhãn "quay lại lần đầu", phía theo hướng đã rời đi (hỗ trợ); trạng thái cấu trúc vẫn là moi'),
    ('2026-11-27 15:00', None, 'nến chạm đã đóng, cùng phiên ⇒ trạng thái lan1, hộp vẫn vẽ tới hết phiên'),
    ('2026-11-29 23:00', None, 'THỨ HAI, nến đầu tuần: hộp chờ tuần trước đã hết (đã quay lại từ phiên trước); hộp HVN của profile tuần vừa đóng chưa có nến rời đi ⇒ chưa vẽ'),
    ('2026-11-30 00:30', None, 'THỨ HAI: tuần trước (23/11) + tuần 16/11 + tuần 09/11; nhãn đủ 3 cụm từ; hôm qua = phiên thứ Sáu; 3 cụm bị bỏ vì sát vùng mạnh hơn'),
    ('2026-11-30 06:30', None, 'THỨ HAI: 3 vùng đều từ profile tuần (tuần trước, 16/11, 09/11)'),
    ('2026-11-30 06:30', 28200.0, 'THỨ HAI, now trên mọi cụm ⇒ cả ba là hỗ trợ, cả ba bị kẹp bề rộng tối đa'),
    ('2026-11-30 13:30', None, 'THỨ HAI: 1 hỗ trợ + 2 kháng cự + hộp chờ HVN tuần trước'),
    ('2026-11-30 13:30', 26300.0, 'now trong hộp chờ ⇒ "quay lại lần đầu", phía = hướng rời đi (+1); mọi vùng hợp lưu thành kháng cự'),
    ('2026-11-30 13:30', 26200.0, 'now dưới hộp chờ ⇒ hộp thành kháng cự, nhãn vẫn "chưa quay lại"'),
    ('2026-11-30 23:30', None, 'ba loại cùng kỳ gộp một cụm từ (HVN/POC/VWAP hôm qua); hai vùng HVN tuần 16/11 nằm kề nhau (khe ≥ 0,30 U)'),
    ('2026-12-01 13:30', None, 'now nằm trong lõi cụm ⇒ phía theo nến đóng ngoài cụm gần nhất (SideOf); giá trong vùng'),
    ('2026-12-01 19:00', None, '5 hỗ trợ + 1 kháng cự xa (không còn lọc bán kính 4 U)'),
    ('2026-12-02 06:30', None, 'thứ Tư: HVN tuần này; 2 cụm bị bỏ vì sát vùng mạnh hơn'),
    ('2026-12-02 08:30', None, 'now trong lõi cụm HVN tuần 16/11, giá trong vùng'),
    ('2026-12-03 00:00', None, '7 vùng, không cụm nào bị bỏ; 4 vùng bị kẹp bề rộng tối đa'),
    ('2026-12-03 04:30', None, '6 hỗ trợ + 1 kháng cự'),
    ('2026-12-03 04:30', 27545.0, 'now nằm trong lõi cụm VAH hôm qua ⇒ SideOf; giá trong vùng'),
    ('2026-12-03 09:00', None, 'nến gần cuối dữ liệu: 5 hỗ trợ + 2 kháng cự'),
]


def main():
    d = pickle.load(open(CACHE, 'rb'))
    m30 = d['m30']; lv_i, lv_tick, lv_vol, lv_dlt = d['lv']
    t = m30['t']
    ts = lambda s: int(dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp())
    lasts = [int(np.searchsorted(t, ts(c[0]))) for c in CASES]
    for c, i in zip(CASES, lasts): assert t[i] == ts(c[0]), c
    i0 = min(H.canonical_start(t[:i + 1]) for i in lasts); i1 = max(lasts)
    sl = slice(i0, i1 + 1)
    T, O, Hh, L, C, V = (m30[k][sl] for k in 'tohlcv')
    m = (lv_i >= i0) & (lv_i <= i1)
    li, lt, lw, ld = lv_i[m] - i0, lv_tick[m], lv_vol[m], lv_dlt[m]
    os.makedirs(os.path.join(HERE, 'fixture'), exist_ok=True)
    with open(os.path.join(HERE, 'fixture', 'hl_m30_bars.csv'), 'w', newline='\n') as f:
        f.write('i,datetime,open,high,low,close,volume\n')
        for i in range(len(T)):
            f.write('%d,%s,%.2f,%.2f,%.2f,%.2f,%d\n' % (i, dt.datetime.utcfromtimestamp(int(T[i])).strftime('%Y-%m-%d %H:%M:%S'), O[i], Hh[i], L[i], C[i], V[i]))
    with gzip.open(os.path.join(HERE, 'fixture', 'hl_m30_levels.csv.gz'), 'wt', newline='\n', compresslevel=9) as f:
        f.write('i,price,volume,delta\n')
        for q in range(len(li)): f.write('%d,%.2f,%d,%d\n' % (li[q], lt[q] * TICK, lw[q], ld[q]))
    ptr = np.searchsorted(li, np.arange(len(T) + 1))
    out = dict(sym='NQZ26', tick=TICK, row_ticks=2, history_days=H.P['HistoryDays'], params=H.P, loai=H.LOAI, chu=H.CHU, cases=[])
    for (when, now, note), la in zip(CASES, lasts):
        last = la - i0
        st = H.canonical_start(T[:last + 1])
        a, b = ptr[st], ptr[last + 1]
        r = H.compute(T[st:last + 1], O[st:last + 1], Hh[st:last + 1], L[st:last + 1], C[st:last + 1], li[a:b] - st, lt[a:b], lw[a:b], TICK, 2, now, lv_dlt=ld[a:b])
        r0 = H.compute(T[st:last + 1], O[st:last + 1], Hh[st:last + 1], L[st:last + 1], C[st:last + 1], li[a:b] - st, lt[a:b], lw[a:b], TICK, 2, now, p=dict(H.P, HlNearMin=0), lv_dlt=ld[a:b])
        fx = lambda i: int(i + st)
        out['cases'].append(dict(
            when_utc=when, note=note, last=int(last), start=int(st), j=fx(r['j']), now=r['now'], u=r['u'], ky_ten=r['ky_ten'],
            levels=[dict(name=x['name'], lo=x['lo'], hi=x['hi'], band=x['band'], near=bool(x.get('near', False)), fresh_only=bool(x.get('fresh_only', False)), **(dict(x=x['x']) if 'x' in x else {}),
                         **(dict(end=fx(x['end']), mass=x['mass'], lon=x['lon'], noi=x['noi']) if x['band'] else {})) for x in r['levels']],
            fresh=[dict(name=x['name'], lo=x['lo'], hi=x['hi'], end=fx(x['end']), state=x['state'], dir=x['dir'], away=fx(x['away']), touch=fx(x['touch']) if x['touch'] >= 0 else -1) for x in r['fresh']],
            clusters=[dict(pmin=x['pmin'], pmax=x['pmax'], n=x['n'], nhigh=x['nhigh'], newest=fx(x['newest']), oldest=fx(x['oldest']),
                           names=x['names'], band=x['band'], vp_lo=x['vp_lo'], vp_hi=x['vp_hi']) for x in r['clusters']],
            near=[dict(pmin=x['pmin'], pmax=x['pmax'], n=x['n'], nhigh=x['nhigh'], newest=fx(x['newest']), oldest=fx(x['oldest']),
                       names=x['names'], band=x['band'], vp_lo=x['vp_lo'], vp_hi=x['vp_hi']) for x in r['near']],
            zones=[dict(kind=z['kind'], near=z['near'], state=z['state'], lo=z['lo'], hi=z['hi'], side=z['side'], inside=z['inside'], dist=z['dist'], n=z['n'], nhigh=z['nhigh'], names=z['names'],
                        label=z['label'], pmin=z['pmin'], pmax=z['pmax'], oldest=fx(z['oldest']), newest=fx(z['newest']), pts=[[fx(q[0]), q[1], q[2]] for q in z['pts']]) for z in r['zones']],
            zones_no_near=[dict(kind=z['kind'], state=z['state'], lo=z['lo'], hi=z['hi'], side=z['side'], label=z['label']) for z in r0['zones']]))
        print(when, 'now %.2f' % r['now'], 'U %.2f' % r['u'], 'mức %d cụm %d cụm gần %d hộp chờ %d' % (len(r['levels']), len(r['clusters']), len(r['near']), len(r['fresh'])), '|', note)
        for z in r['zones']: print('      %.2f–%.2f %s%s%s  [%s]' % (z['lo'], z['hi'], '(gần) ' if z['near'] else '', z['label'], ' (GIÁ TRONG VÙNG)' if z['inside'] else '', ' '.join(z['names']) + (' | hộp chờ, phía %+d' % z['side'] if z['kind'] == 'hvn' else '')))
        if not r['zones']: print('      (không có vùng)')
    with open(os.path.join(HERE, 'fixture', 'hl_expected.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('nến', len(T), 'mức', len(li), 'ca', len(out['cases']))


if __name__ == '__main__':
    main()
