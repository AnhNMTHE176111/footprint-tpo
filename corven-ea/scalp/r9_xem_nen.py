# -*- coding: utf-8 -*-
"""In từng nến M1 (giá, râu, delta, CVD, bóng) của một khoảng giờ VN — để đối chiếu với nhận xét của người học.

    python r9_xem_nen.py "2026-06-18 13:58" "2026-06-18 14:12" [...thêm cặp giờ]
"""
import sys
import numpy as np, pandas as pd
import bong
from bong import data


def show(D, Bg, cvd, a, b):
    off = float(D.meta['ROLL_OFFSET']); roll_t = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    for i in range(a, b + 1):
        o, h, l, c = (x[i] - (off if D.t[i] < roll_t else 0) for x in (D.o, D.h, D.l, D.c))
        rng = max(h - l, 0.25)
        s = []
        for j in range(Bg['dot_ptr'][i], Bg['dot_ptr'][i + 1]):
            p = min(max(Bg['dot_tick'][j] / 4, D.l[i]), D.h[i])
            s.append(f"{'B' if Bg['dot_side'][j] > 0 else 'S'}{Bg['dot_val'][j]:.0f}@{(p - D.l[i]) / rng:.2f}")
        for j in range(Bg['big_ptr'][i], Bg['big_ptr'][i + 1]):
            p = Bg['big_tick'][j] / 4
            s.append(f"{'BIGB' if Bg['big_side'][j] > 0 else 'BIGS'}{Bg['big_val'][j]:.0f}@{(p - D.l[i]) / rng:.2f}")
        t = pd.Timestamp(D.t[i] + 25200, unit='s').strftime('%m-%d %H:%M')
        print(f"{i:6d} {t}  O{o:9.2f} H{h:9.2f} L{l:9.2f} C{c:9.2f}  biên{h - l:6.2f} râu↑{h - max(o, c):5.2f} râu↓{min(o, c) - l:5.2f} "
              f"thân{c - o:+6.2f}  Δ{int(D.delta[i]):+5d} V{int(D.v[i]):5d} CVD{int(cvd[i]):+6d}  {' '.join(s)}")


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); Bg = bong.load(D); cvd = data.session_cvd(D.delta.astype(float), D.sess)
    ar = sys.argv[1:]
    for x, y in zip(ar[::2], ar[1::2]):
        a, b = (int(np.searchsorted(D.t, pd.Timestamp(v).timestamp() - 25200)) for v in (x, y))
        print(f'--- {x} → {y}'); show(D, Bg, cvd, a, b)
