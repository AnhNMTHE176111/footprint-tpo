"""Dò mọi mảng XANH LÁ trong vùng chart giá của các khung Meet CORVEN (GC M1 + NQ M1 05-06/11).
Mục đích: tìm nến có thân tô màu delta. Ghi green_segments.csv."""
import json, numpy as np, pandas as pd
from PIL import Image
from scipy import ndimage as nd
FR = '../../../corven-meet/2026-11-07/frames/'; DF = '../../../data-export/data-footprint/'; SC = 1.2
def bars(sym):
    f = 'fp_GCZ26_XCEC_Time_20260811-20261109_90d_bars.csv' if sym == 'GC' else 'fp_NQZ26_XCME_Time_20260826-20261124_90d_bars.csv'
    b = pd.read_csv(DF + f, parse_dates=['datetime'])
    lo, hi = ('2026-11-04', '2026-11-08') if sym == 'GC' else ('2026-11-05', '2026-11-07 12:00')
    return b[(b.datetime >= lo) & (b.datetime < hi)].reset_index(drop=True).set_index('datetime')
CAL = {}
for k, v in json.load(open('../calib.json')).items(): CAL[k] = ('GC', v)
for k, v in json.load(open('../exh_2026-11-26/nq_calib.json')).items(): CAL[k] = ('NQ', v)
SKIP = {'0-05-05', '1-07-55'}
def green_mask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g > 120) & (g - r > 50) & (g - b > 50)
if __name__ == '__main__':
    BB = {s: bars(s) for s in ('GC', 'NQ')}; rows = []
    for fr, (sym, c) in sorted(CAL.items()):
        if fr in SKIP: continue
        B = BB[sym]; t0 = B.index[0]
        a = np.asarray(Image.open(FR + fr + '.jpg').convert('RGB')).astype(int)
        ybot = int(c['y1'] / SC) + (0 if sym == 'GC' else 20)
        m = np.zeros(a.shape[:2], bool); m[226:ybot, 50:1140] = green_mask(a)[226:ybot, 50:1140]
        L, n = nd.label(m)
        for i, sl in enumerate(nd.find_objects(L)):
            ar = int((L[sl] == i + 1).sum()); h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
            if ar < 4 or h < 3: continue
            cx = (sl[1].start + sl[1].stop - 1) / 2
            t = t0 + pd.Timedelta(minutes=int(round((cx * SC - c['x0']) / c['s'])) - c['kmin'] + c['n0'])
            P = lambda y: (y * SC - c['a']) / c['bb']
            d = dict(frame=fr, sym=sym, t_utc=t, x=cx, y0=sl[0].start, y1=sl[0].stop, w=w, h=h, area=ar, p_top=round(P(sl[0].start), 2), p_bot=round(P(sl[0].stop), 2))
            if t in B.index:
                r = B.loc[t]; d.update(open=r.open, high=r.high, low=r.low, close=r.close, vol=r.volume, delta=r.delta)
            rows.append(d)
    R = pd.DataFrame(rows); R.to_csv('green_segments.csv', index=False)
    pd.set_option('display.width', 250); print(R.to_string())
