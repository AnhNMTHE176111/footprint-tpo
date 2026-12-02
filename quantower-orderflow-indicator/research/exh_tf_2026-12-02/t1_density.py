"""Mật độ dấu theo khung: luật cũ (chuẩn) và v2 (chuẩn + nới theo bối cảnh), giờ Mỹ (13-21h UTC) / ngoài giờ, train (60% đầu) / holdout (40% cuối)."""
import numpy as np, pandas as pd, tf_lib as L
rows = []
for mins in L.TFS:
    d = L.get(mins); n = len(d) // 2; top = d.iloc[:n]
    for part, pm in (('tat ca', np.ones(len(d), bool)), ('train', ~d.hold.values), ('holdout', d.hold.values)):
        for ses, sm in (('ca ngay', np.ones(len(d), bool)), ('gio My', d.us.values), ('ngoai gio My', ~d.us.values)):
            k = pm & sm; nb = int(k[:n].sum()); nd = d.day[k].nunique()
            r = dict(phut=mins, N_nen=L.nbase(mins), phan=part, phien=ses, so_nen=nb, so_ngay=nd, hang_moi_nen=round(float(top.nrows[k[:n] & top.has.values].mean()), 1), atr_tick_tv=float(np.nanmedian(top.atr[k[:n]])))
            for nm, mk in (('chuan', d.strict.values), ('v2', d.shown.values)):
                m = mk & k; r[f'{nm}_dau'] = int(m.sum()); r[f'{nm}_dau_moi_nen'] = round(m.sum() / nb, 3); r[f'{nm}_dau_moi_ngay'] = round(m.sum() / nd, 1)
                r[f'{nm}_ti_le_nen_co_dau'] = round(float((m[:n] | m[n:]).sum() / nb), 3)
            sh = d.shown.values & k
            for cn, cv in (('ung_ho_da', 2), ('cuoi_da', 1), ('khong_boi_canh', 0)): r['v2_' + cn] = round((sh & (d.ctx.values == cv)).sum() / nb, 3)
            st = d.strict.values & k
            for cn, cv in (('ung_ho_da', 2), ('cuoi_da', 1), ('khong_boi_canh', 0)): r['chuan_' + cn] = round((st & (d.ctx.values == cv)).sum() / nb, 3)
            r['rau_du_2_hang'] = round(float((d.wrows.values[k & d.has.values] >= 2).mean()), 3)                # phía nến có râu >= 2 hàng
            r['3_hang_nho'] = round(float((d.max3.values[k & d.has.values] <= 0.35).mean()), 3)                  # phía nến có 3 hàng sát cực trị đều <= 0,35 nền
            rows.append(r)
R = pd.DataFrame(rows); R.to_csv('out_t1_density.csv', index=False)
pd.set_option('display.width', 300); pd.set_option('display.max_columns', 40)
print(R[R.phan == 'tat ca'].drop(columns=['phan']).to_string(index=False))
print(R[(R.phien != 'ca ngay') & (R.phan != 'tat ca')][['phut', 'phan', 'phien', 'so_nen', 'so_ngay', 'hang_moi_nen', 'chuan_dau_moi_nen', 'v2_dau_moi_nen', 'chuan_dau_moi_ngay', 'v2_dau_moi_ngay']].to_string(index=False))
