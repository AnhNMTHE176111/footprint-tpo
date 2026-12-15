"""Mật độ chấm hiện tại (Theo CORVEN, sàn 9) trên MBT so với NQ (hàng 8 tick) và GC (hàng tự động)."""
import sys, collections
from common import *
for sym in ('MBT', 'NQ', 'GC'):
    B0 = load(sym); name = FILES[sym][2]
    for mins in (1, 5, 15):
        B = resample(B0, mins)
        fx = 8 if sym == 'NQ' else (1 if sym == 'MBT' else 0)
        res = R.run([b[1:] for b in B], name, mins, fixed_m=fx)
        nd = sum(len(r['dots']) for r in res); n = len(res)
        line = f'{sym} M{mins} fixed{fx}: {n} nen, cham/nen {nd/n:.2f}'
        if sym == 'MBT':
            ra = R.run([b[1:] for b in B], name, mins, fixed_m=0)
            ms = collections.Counter(r['m'] for r in ra)
            line += f' | tu dong: cham/nen {sum(len(r["dots"]) for r in ra)/n:.2f}, m {dict(sorted(ms.items()))}'
        print(line, flush=True)
