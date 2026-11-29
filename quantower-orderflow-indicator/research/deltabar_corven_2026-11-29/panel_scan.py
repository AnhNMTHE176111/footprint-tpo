"""Trích màu cột của bảng dưới "CC Delta Bar (Buyer/Seller) v1 (15, No, #00C800, #1E1EE6, #787878)" trên chart CORVEN:
mỗi nến một cột delta, tô XANH LÁ / ĐỎ / XÁM. Ghi panel_bars.csv (frame, sym, t_utc, color G/R/X/?, số điểm ảnh từng màu)."""
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
from green_scan import bars, CAL, SKIP, FR, SC
IMG13 = r'C:/Users/anhla/AppData/Local/Temp/claude/39bcbe610c8d657f/ce3fca11-3030-4b09-9b13-33a6dd7ee683/images/13.png'
def masks(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    G = (g > 120) & (g - r > 60) & (g - b > 60)
    Rm = (r > 150) & (r - g > 80) & (r - b > 80)
    X = (abs(r - g) < 14) & (abs(g - b) < 14) & (r > 80) & (r < 170)
    return G, Rm, X
def scan(a, xs, ya, yb, hw):
    G, Rm, X = masks(a); out = []
    for x in xs:
        x0, x1 = int(round(x)) - hw, int(round(x)) + hw + 1
        if x0 < 0 or x1 > a.shape[1]: out.append((0, 0, 0)); continue
        out.append((int(G[ya:yb, x0:x1].sum()), int(Rm[ya:yb, x0:x1].sum()), int(X[ya:yb, x0:x1].sum())))
    return out
def color(g, r, x, mn):
    if g >= mn and g > 2 * r: return 'G'
    if r >= mn and r > 2 * g: return 'R'
    if x >= mn and g < mn and r < mn: return 'X'
    return '?'
def run(dbg=True):
    BB = {s: bars(s) for s in ('GC', 'NQ')}; rows = []
    for fr, (sym, c) in sorted(CAL.items()):
        if fr in SKIP: continue
        B = BB[sym]; t0 = B.index[0]
        im = Image.open(FR + fr + '.jpg').convert('RGB'); a = np.asarray(im).astype(int)
        X = lambda t: (c['x0'] + c['s'] * (int((t - t0).total_seconds() // 60) - c['n0'] + c['kmin'])) / SC
        T = lambda x: t0 + pd.Timedelta(minutes=int(round((x * SC - c['x0']) / c['s'])) - c['kmin'] + c['n0'])
        ts = [t for t in pd.date_range(T(56), T(1134), freq='1min') if t in B.index]
        ya, yb = 652, 719
        res = scan(a, [X(t) for t in ts], ya, yb, 2)
        if dbg: big = im.crop((45, 640, 1150, 725)).resize((1105 * 3, 85 * 3), Image.LANCZOS); d = ImageDraw.Draw(big)
        for t, (g, r, x) in zip(ts, res):
            col = color(g, r, x, 3)
            rows.append(dict(frame=fr, sym=sym, t_utc=t, color=col, nG=g, nR=r, nX=x, delta=B.delta[t], vol=B.volume[t]))
            if dbg: d.text(((X(t) - 45) * 3 - 8, 2 if (int(t.minute) % 2) else 14), '%s%+d' % (col, B.delta[t]), fill={'G': (0, 120, 0), 'R': (200, 0, 0), 'X': (90, 90, 90), '?': (200, 0, 200)}[col])
        if dbg: big.save('dbg/panel_%s.png' % fr)
    # ảnh NQ M1 06/11 14:39-16:01 giờ VN (ảnh chụp rõ nhất)
    im = Image.open(IMG13).convert('RGB'); a = np.asarray(im).astype(int); B = BB['NQ']; pitch = (1108 - 78) / 81.0; t00 = pd.Timestamp('2026-11-06 07:39')
    ts = [t00 + pd.Timedelta(minutes=m) for m in range(0, 83) if t00 + pd.Timedelta(minutes=m) in B.index]
    res = scan(a, [78 + (t - t00).total_seconds() / 60 * pitch for t in ts], 612, 692, 3)
    big = im.crop((0, 600, 1130, 700)).resize((1130 * 3, 300), Image.LANCZOS); d = ImageDraw.Draw(big)
    for t, (g, r, x) in zip(ts, res):
        col = color(g, r, x, 5); xx = 78 + (t - t00).total_seconds() / 60 * pitch
        rows.append(dict(frame='IMG13', sym='NQ', t_utc=t, color=col, nG=g, nR=r, nX=x, delta=B.delta[t], vol=B.volume[t]))
        d.text((xx * 3 - 8, 30 if (int(t.minute) % 2) else 45), '%s%+d' % (col, B.delta[t]), fill={'G': (0, 120, 0), 'R': (200, 0, 0), 'X': (90, 90, 90), '?': (200, 0, 200)}[col])
    big.save('dbg/panel_IMG13.png')
    R = pd.DataFrame(rows); R.to_csv('panel_bars.csv', index=False); return R
if __name__ == '__main__':
    R = run(); print(pd.crosstab(R.frame, R.color))
