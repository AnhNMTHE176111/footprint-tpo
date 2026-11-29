"""Dựng đáp án NẾN DELTA của CORVEN từ khe "giá mở ↔ giá đóng nến trước".

Chart Sierra của CORVEN vẽ thân nến từ GIÁ ĐÓNG NẾN TRƯỚC tới giá đóng (trắng/đen). Nến delta được tô xanh lá/đỏ
từ GIÁ MỞ THẬT tới giá đóng, nằm DƯỚI lớp thân trắng/đen, nên chỉ lộ ra ở đoạn [giá mở, giá đóng nến trước]
khi giá mở nằm ngoài thân trắng/đen:
  - nến tăng (close > open) mở DƯỚI giá đóng trước  -> lộ đoạn xanh lá nếu là nến delta dương
  - nến giảm (close < open) mở TRÊN giá đóng trước -> lộ đoạn đỏ nếu là nến delta âm
Không tô thì đoạn đó chỉ là râu (1 cột tối, hai bên là nền).
Mỗi hàng điểm ảnh trong khe được phân loại: G (xanh lá) / R (đỏ) / W (râu) / O (khác: bóng, vùng, nét vẽ che).
Ghi gap_samples.csv (mỗi dòng = 1 nến trong 1 khung hình)."""
import numpy as np, pandas as pd
from PIL import Image
from green_scan import bars, CAL, SKIP, FR, SC
TICK = {'GC': 0.1, 'NQ': 0.25}
def row_class(a, y, x):
    p = a[y, x - 4:x + 5]; r, g, b = p[:, 0], p[:, 1], p[:, 2]
    green = (g > 60) & (g - np.maximum(r, b) > 40)
    red = (r > 55) & (r - np.maximum(g, b) > 50)
    bg = (p.min(1) > 195) & (p.max(1) - p.min(1) < 22)
    dark = p.max(1) < 150
    if green[2:7].sum() >= 3: return 'G'
    if red[2:7].sum() >= 3: return 'R' if red.sum() <= 6 and (p[red].max(1) < 200).mean() >= 0.5 else 'r'   # R = hẹp như thân nến, đỏ sẫm; r = rộng/đỏ tươi (bóng sell)
    if bg[[0, 1, 7, 8]].sum() >= 3 and bg.sum() >= 5 and 1 <= dark.sum() <= 3 and not (red.any() or green.any()): return 'W'
    return 'O'
def run():
    BB = {s: bars(s) for s in ('GC', 'NQ')}; rows = []
    for s in BB: BB[s]['pc'] = BB[s].close.shift(1)
    for fr, (sym, c) in sorted(CAL.items()):
        if fr in SKIP: continue
        B = BB[sym]; t0 = B.index[0]
        a = np.asarray(Image.open(FR + fr + '.jpg').convert('RGB')).astype(int)
        ybot = int(c['y1'] / SC) + (0 if sym == 'GC' else 20)
        X = lambda t: (c['x0'] + c['s'] * (int((t - t0).total_seconds() // 60) - c['n0'] + c['kmin'])) / SC
        Y = lambda p: (c['a'] + c['bb'] * p) / SC
        T = lambda x: t0 + pd.Timedelta(minutes=int(round((x * SC - c['x0']) / c['s'])) - c['kmin'] + c['n0'])
        for t in pd.date_range(T(58), T(1132), freq='1min'):
            if t not in B.index: continue
            r = B.loc[t]
            if np.isnan(r.pc): continue
            up = r.close > r.open; dn = r.close < r.open
            if up and r.open < r.pc: lo, hi = r.open, min(r.pc, r.close)
            elif dn and r.open > r.pc: lo, hi = max(r.pc, r.close), r.open
            else: continue
            y0, y1 = Y(hi), Y(lo)
            if y1 - y0 < 3.0 or y0 < 230 or y1 > ybot - 3: continue
            x0 = int(round(X(t))); best = None
            for x in (x0 - 1, x0, x0 + 1):          # trục nến lệch tối đa 1 px
                ya, yb = int(np.ceil(y0 + 1)), int(np.floor(y1 - 1))
                if yb < ya: ya = yb = int(round((y0 + y1) / 2))
                s = ''.join(row_class(a, y, x) for y in range(ya, yb + 1))
                sc = max(s.count('G'), s.count('R') + s.count('r'), s.count('W'))
                if best is None or sc > best[0]: best = (sc, s, x)
            s = best[1]; n = len(s); fg, frd, fw = s.count('G') / n, s.count('R') / n, s.count('W') / n
            nW, nG, nR, nr = s.count('W'), s.count('G'), s.count('R'), s.count('r'); need = 1 if n <= 3 else 2
            # thân tô màu phủ kín cả khe -> chỉ cần vài hàng lộ râu là chắc chắn KHÔNG tô
            lab = 'green' if nG >= need and nW == 0 else 'wick' if nW >= need and nG == 0 else 'red' if nR >= need and nW == 0 and nr <= nR / 2 else 'red?' if nR + nr >= need and nW == 0 else 'unknown'
            rows.append(dict(frame=fr, sym=sym, t_utc=t, dir='up' if up else 'dn', gap_px=round(y1 - y0, 1), gap_ticks=int(round(abs(hi - lo) / TICK[sym])),
                             rows=s, label=lab, x=best[2], y0=round(y0, 1), y1=round(y1, 1),
                             open=r.open, high=r.high, low=r.low, close=r.close, pc=r.pc, vol=r.volume, delta=r.delta))
    R = pd.DataFrame(rows); R.to_csv('gap_samples.csv', index=False); return R
if __name__ == '__main__':
    R = run(); pd.set_option('display.width', 280); pd.set_option('display.max_rows', 600)
    print(pd.crosstab([R.sym, R.dir], R.label))
    print(R[R.label.isin(['green', 'red', 'unknown'])].drop(columns=['x', 'y0', 'y1', 'high', 'low']).to_string())
