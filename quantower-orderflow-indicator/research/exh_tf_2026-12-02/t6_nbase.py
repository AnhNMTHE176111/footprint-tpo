"""Độ nhạy theo số nến nền N (M15: 5 / 8* / 20; M30: 5* / 10 / 20; * = indicator đang dùng): mật độ dấu và độ trùng dấu giữa các N."""
import numpy as np, pandas as pd, tf_lib as L
rows = []
for mins, Ns in ((15, (5, 8, 20)), (30, (5, 10, 20))):
    ref = L.get(mins); n = len(ref) // 2
    for N in Ns:
        d = L.get(mins, N); st = d.strict.values; sh = d.shown.values; rs = ref.strict.values
        for ses, sm in (('ca ngay', np.ones(len(d), bool)), ('gio My', d.us.values), ('ngoai gio My', ~d.us.values)):
            nb = sm[:n].sum()
            rows.append(dict(phut=mins, N_nen=N, dang_dung=N == L.nbase(mins), phien=ses, chuan_dau_moi_nen=round(st[sm].sum() / nb, 3), v2_dau_moi_nen=round(sh[sm].sum() / nb, 3),
                             trung_voi_N_dang_dung=round((st & rs & sm).sum() / max(1, (rs & sm).sum()), 3), dau_them=int((st & ~rs & sm).sum()), dau_mat=int((~st & rs & sm).sum()),
                             nen_hang_tv=round(float(np.nanmedian(d.s0.values[sm & d.has.values] * 0 + (d.own3.values[sm & d.has.values] * 0 + 1))), 1)))
R = pd.DataFrame(rows).drop(columns='nen_hang_tv'); R.to_csv('out_t6_nbase.csv', index=False); print(R.to_string(index=False))
