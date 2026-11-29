"""Độ ổn định của m tự động trên 90 ngày: phân bố, số lần đổi mỗi ngày, nhấp nháy, phụ thuộc điểm bắt đầu."""
import sys, numpy as np, pandas as pd, vapsim
pd.set_option('display.width', 320)
BANDS = [(8, 16), (20, 35)]
rows = []
for sym in ('NQ', 'GC'):
    for mins in (1, 5, 15, 30, 60):
        B = vapsim.bars(sym, mins); S = vapsim.Sim(B.high.values, B.low.values); n = len(B)
        day = (B.t - pd.Timedelta(hours=22)).dt.floor('D').values; ndays = len(np.unique(day))
        for band in BANDS:
          for mode in ('giu', 'giu+neo', 'khong giu'):
            kw = dict(t=B.t.values, gap_min=mins + 30) if mode == 'giu+neo' else (dict(stateless=True) if mode == 'khong giu' else {})
            m = S.run(*band, m0=1, **kw); mm = m[60:]
            ch = np.flatnonzero(m[1:] != m[:-1]) + 1; ch = ch[ch >= 60]
            fl = sum(1 for a, b in zip(ch[:-1], ch[1:]) if b - a <= 10 and m[b] == m[a - 1])
            runs = np.diff(np.r_[ch, n]) if len(ch) else np.array([n])
            lv = np.array([vapsim.ceil_div(h, k) - vapsim.ceil_div(l, k) + 1 for h, l, k in zip(B.high.values[60:], B.low.values[60:], mm)])
            conv = []
            for s in np.linspace(1000 if n > 3000 else n // 4, n - (600 if n > 3000 else n // 4), 12).astype(int):
                m2 = S.run(*band, m0=1, start=s, **kw)
                d = np.flatnonzero(m2[s:] != m[s:])
                conv.append(int(d[-1]) + 1 if len(d) else 0)
            q = np.percentile(mm, [5, 25, 50, 75, 95]).astype(int)
            rows.append(dict(ma=sym, khung=mins, band='%d-%d' % band, che_do=mode, nen=n, m_p5_25_50_75_95='/'.join(map(str, q)), m_min=int(mm.min()), m_max=int(mm.max()),
                             doi_moi_ngay=round(len(ch) / ndays, 2), nen_giua_2_lan_doi_tv=int(np.median(runs)), nhap_nhay_pct=round(100 * fl / max(1, len(ch)), 1),
                             hang_moi_nen_tv=float(np.median(lv)), hang_p5=float(np.percentile(lv, 5)), hang_p95=float(np.percentile(lv, 95)),
                             hoi_tu_tv=int(np.median(conv)), hoi_tu_max=int(max(conv))))
df = pd.DataFrame(rows); print(df.to_string(index=False)); df.to_csv('out_stability.csv', index=False)
