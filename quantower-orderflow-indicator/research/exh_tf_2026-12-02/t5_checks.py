"""Kiểm nền: hiệu ứng "mức giữ kém hơn / đi nhanh hơn" ở khung lớn có phải do nền chưa cân theo mức sôi động của nến không?
Biến thể nền (đều: phía nến không dấu, râu >= 1 tick, cùng phần, cân bối cảnh x dstop 8 ngăn x râu 4 ngăn):
  goc      : như t2 (khoá thô)
  +vol     : nền cũng phải có volume nến >= 0,80 x nền volume (đúng điều kiện volume của dấu)
  +vol+bd  : thêm cân theo biên độ nến / atr (3 ngăn phân vị)
  +vol+gio : thêm cân theo giờ Mỹ / ngoài giờ
Luật chuẩn, KTC 95% bootstrap theo ngày."""
import numpy as np, pandas as pd, tf_lib as L, t2_main_labels as TL
rows = []
for mins in L.TFS:
    d = L.get(mins); day = d.day.values; mk = d.strict.values & d.has.values; kc = L.keys(d, mk, False); wt = d.wtick.values >= 1
    vol = d.vrel.values >= 0.8; kr = np.digitize(d.rng.values, L.qedges(d.rng.values[mk], 3)); ku = d.us.values.astype(int)
    V = {'goc': (wt, kc), '+vol': (wt & vol, kc), '+vol+bd': (wt & vol, kc * 10 + kr), '+vol+gio': (wt & vol, kc * 10 + ku), '+vol+bd+gio': (wt & vol, (kc * 10 + kr) * 10 + ku)}
    for nm, y, v, grp in TL.labels(d, mins):
        if nm not in ('R_X2K20', 'giu5', 'giu20', 'Rt_X2T100', 'giu_T100', 'Rt_X2T600', 'RR2', 'RR4', 'DX2', 'ABC'): continue
        for part, pm in (('train', ~d.hold.values), ('holdout', d.hold.values)):
            m = mk & v & pm
            for vn, (bm, key) in V.items():
                c = L.compare(y.astype(float)[:, None], m, ~mk & v & pm & bm, key, day, B=1000)
                rows.append(dict(phut=mins, nhan=nm, phan=part, nen=vn, n=int(m.sum()), dau=round(y[m].mean() * 100, 1), nen_tb=round(c['nen'][0] * 100, 1), lech=round(c['diff'][0] * 100, 1), lo=round(c['lo'][0] * 100, 1), hi=round(c['hi'][0] * 100, 1), co_nen=round(float(c['cover']), 3)))
R = pd.DataFrame(rows); R.to_csv('out_t5_checks.csv', index=False)
R['s'] = R.apply(lambda r: f"{r.lech:+.1f} ({r.lo:+.1f};{r.hi:+.1f}) c{r.co_nen:.2f}", axis=1)
pd.set_option('display.width', 320); pd.set_option('display.max_rows', 500)
print(R.pivot_table(index=['nhan', 'nen', 'phan'], columns='phut', values='s', aggfunc='first').to_string()); print('so phep so sanh:', len(R))
