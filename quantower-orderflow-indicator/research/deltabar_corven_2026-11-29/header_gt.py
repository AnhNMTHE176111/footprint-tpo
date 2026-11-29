"""Đáp án từ DÒNG TIÊU ĐỀ chart CORVEN: Sierra in giá trị subgraph của nến cuối cùng
("Delta Candle: Delta+ & Up Bar (Green): 1.00" chữ xanh = nến đó là nến delta xanh; "Delta Candle: Delta- & Down Bar (Red)" chữ đỏ = nến delta đỏ).
Đọc bằng mắt trên dbg/header_*.png. Giờ trong tiêu đề là giờ VN (UTC+7). BV/AV = bid/ask volume của nến đó theo Sierra."""
import sys, pandas as pd, numpy as np
from feats import load
sys.stdout.reconfigure(encoding='utf-8')
# frame, sym, giờ UTC, V, BV, AV, O, C, green, red (None = bị cắt, không đọc được)
H = [('0-03-20', 'NQ', '2026-11-06 12:07', 156, 71, 85, 27187.00, 27200.00, 0, None),
     ('0-04-00', 'NQ', '2026-11-06 13:39', 685, 268, 417, 27081.50, 27100.00, 1, None),
     ('0-05-05', 'NQ', '2026-11-06 13:05', 301, 154, 147, 27082.50, 27099.00, 0, None),
     ('0-07-55', 'NQ', '2026-11-06 08:46', 172, 72, 100, 27057.25, 27070.50, 0, None),
     ('0-10-25', 'NQ', '2026-11-06 14:36', 4791, 2300, 2491, 27056.50, 27143.00, 1, None),
     ('0-19-30', 'GC', '2026-11-06 13:00', 355, 166, 189, 4071.1, 4075.3, 1, None),
     ('0-24-15', 'GC', '2026-11-06 09:51', 42, 24, 18, 4083.3, 4082.7, 0, None),
     ('0-28-00', 'GC', '2026-11-06 09:21', 210, 112, 98, 4089.8, 4089.4, 0, None),
     ('0-31-20', 'GC', '2026-11-06 04:56', 60, 22, 38, 4054.8, 4053.9, 0, None),
     ('0-33-55', 'GC', '2026-11-06 00:50', 51, 14, 37, 4102.1, 4104.0, 1, None),
     ('0-34-18', 'GC', '2026-11-06 00:15', 102, 47, 55, 4106.5, 4111.8, 0, None),
     ('0-35-50', 'GC', '2026-11-05 23:46', 66, 29, 37, 4103.8, 4103.0, 0, 0),
     ('0-40-40', 'GC', '2026-11-05 20:22', 51, 23, 28, 4116.8, 4116.2, 0, 0),
     ('0-41-55', 'GC', '2026-11-05 20:19', 28, 18, 10, 4116.8, 4116.9, 0, 0),
     ('0-46-05', 'GC', '2026-11-05 21:12', 35, 16, 19, 4096.5, 4097.8, 0, 0),
     ('0-50-25', 'GC', '2026-11-05 17:50', 213, 70, 143, 4115.9, 4115.5, 0, 0),
     ('0-53-30', 'GC', '2026-11-05 16:13', 173, 79, 94, 4104.0, 4106.1, 0, 0),
     ('0-54-45', 'GC', '2026-11-05 16:19', 255, 120, 135, 4110.3, 4113.8, 0, 0),
     ('0-58-35', 'GC', '2026-11-05 15:02', 343, 160, 183, 4118.8, 4123.5, 0, 0),
     ('0-59-50', 'GC', '2026-11-05 14:07', 132, 88, 44, 4135.0, 4134.7, 0, 1),
     ('1-02-20', 'GC', '2026-11-05 13:39', 97, 43, 54, 4127.2, 4129.4, 0, 0),
     ('1-04-00', 'GC', '2026-11-05 12:35', 88, 37, 51, 4130.7, 4129.8, 0, 0),
     ('1-05-45', 'GC', '2026-11-05 10:07', 124, 55, 69, 4132.8, 4133.6, 0, 0),
     ('1-07-55', 'GC', '2026-11-05 08:26', 64, 39, 25, 4134.0, 4133.4, 0, 0)]
def table():
    B = {s: load(s) for s in ('NQ', 'GC')}; rows = []
    for fr, sym, t, v, bv, av, o, c, g, r in H:
        b = B[sym]; i = b.index[b.t == pd.Timestamp(t)]
        d = dict(frame=fr, sym=sym, t_utc=pd.Timestamp(t), V_sierra=v, delta_sierra=av - bv, open=o, close=c, green=g, red=r, y=int(bool(g) or bool(r)))
        if len(i):
            x = b.loc[i[0]]; d.update(V_minh=x.volume, delta_minh=x.delta, mad15=round(x.mad15, 2), ratio_minh=round(x.ad / x.mad15, 2), ratio_sierra=round(abs(av - bv) / x.mad15, 2))
        rows.append(d)
    return pd.DataFrame(rows)
if __name__ == '__main__':
    T = table(); T.to_csv('gt_header.csv', index=False); pd.set_option('display.width', 250); print(T.to_string())
