"""Độ bền của dấu khi mỗi ô footprint lệch vài hợp đồng (export so với chart CORVEN/Sierra). Giữ nguyên luật và ngưỡng, chỉ làm nhiễu dữ liệu.
Ngưỡng: 'goc 0.35' và 'N8' (ngưỡng cho cùng số dấu với luật hiện tại, lấy trên dữ liệu sạch).
giu_lai = % dấu sạch vẫn còn sau nhiễu; moi = % dấu sau nhiễu không có trong bản sạch. TB 3 lần nhiễu."""
import numpy as np, pandas as pd, rs_lib as L, sides
rows = []
for mins in (1, 5):
    d = L.load(mins); v = sides.valid(d, 20)
    f8 = L.fp(d, mins, 8); N8 = int((L.eligible(d, f8, 2) & (L.score(f8, 3) <= 0.35) & v).sum())
    for var in L.VARIANTS:
        M, sch, Kr, W, anc = var
        if anc or M in (3, 6): continue
        f = L.fp(d, mins, M); el = L.eligible(d, f, W) & v; sc = L.score(f, Kr); _, th = L.topn(el, sc, f['S'][:, :Kr].sum(1), N8)
        for lv, t in (('goc 0.35', 0.35), ('N8', float(th))):
            clean = el & (sc <= t)
            for a in (1, 2, 0.05):
                keep = []; new = []; cnt = []
                for seed in (1, 2, 3):
                    g = L.fp(d, mins, M, noise=(seed, a)); nz = L.eligible(d, g, W) & v & (L.score(g, Kr) <= t)
                    keep.append((clean & nz).sum() / clean.sum()); new.append((nz & ~clean).sum() / max(1, nz.sum())); cnt.append(nz.sum())
                rows.append(dict(phut=mins, bien_the=L.vname(var), muc=lv, nguong=round(t, 4), nen_hang_tv=round(float(np.nanmedian(f['rb'])), 2), nguong_hop_dong_tv=round(float(t * np.nanmedian(f['rb'])), 2),
                                 nhieu=('+-%d hop dong/o' % a) if a >= 1 else 'roi 5% hop dong', n_sach=int(clean.sum()), n_nhieu=int(np.mean(cnt)), giu_lai=round(100 * np.mean(keep), 1), moi=round(100 * np.mean(new), 1)))
                print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv('out_r5_noise.csv', index=False)
