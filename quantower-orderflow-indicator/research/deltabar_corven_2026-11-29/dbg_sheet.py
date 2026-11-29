"""Ảnh soát: phóng to khung CORVEN, vạch ĐỎ bên trái trục nến = giá mở (dữ liệu của mình), vạch XANH DƯƠNG bên phải = giá đóng nến trước,
vạch xanh lá = giá đóng. Dùng: python dbg_sheet.py <frame> [x0 x1]"""
import sys, numpy as np, pandas as pd
from PIL import Image, ImageDraw
from green_scan import bars, CAL, FR, SC
def sheet(fr, x0=50, x1=1140, z=4, out=None):
    sym, c = CAL[fr]; B = bars(sym); B['pc'] = B.close.shift(1); t0 = B.index[0]
    ybot = int(c['y1'] / SC) + (0 if sym == 'GC' else 20)
    im = Image.open(FR + fr + '.jpg').convert('RGB').crop((x0, 226, x1, ybot)); im = im.resize((im.size[0] * z, im.size[1] * z), Image.LANCZOS); d = ImageDraw.Draw(im)
    X = lambda t: (c['x0'] + c['s'] * (int((t - t0).total_seconds() // 60) - c['n0'] + c['kmin'])) / SC
    Y = lambda p: (c['a'] + c['bb'] * p) / SC
    T = lambda x: t0 + pd.Timedelta(minutes=int(round((x * SC - c['x0']) / c['s'])) - c['kmin'] + c['n0'])
    for t in pd.date_range(T(x0 + 4), T(x1 - 4), freq='1min'):
        if t not in B.index: continue
        r = B.loc[t]; x = (X(t) - x0) * z
        for p, col, a_, b_ in ((r.open, (255, 0, 0), -22, -10), (r.pc, (0, 0, 255), 10, 22), (r.close, (0, 170, 0), -22, -14)):
            if np.isnan(p): continue
            y = (Y(p) - 226) * z; d.line((x + a_, y, x + b_, y), fill=col, width=2)
        d.text((x - 12, (Y(r.low) - 226) * z + 30), t.strftime('%H:%M') + '\n%+d/%d' % (r.delta, r.volume), fill=(120, 0, 120))
    im.save(out or 'dbg/sheet_%s_%d.png' % (fr, x0)); return im
if __name__ == '__main__':
    a = sys.argv; sheet(a[1], *(int(v) for v in a[2:4]))
