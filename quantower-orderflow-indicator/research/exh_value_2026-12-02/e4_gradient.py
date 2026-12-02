"""Kiểm thêm: (1) kiệt sức càng 'sạch' thì kết quả có tốt dần không; (2) thêm 1 nến xác nhận; (3) đích xa / cửa sổ dài; (4) phép thử đối xứng.
Mỗi dòng: tập dấu so với nền CÙNG ĐIỀU KIỆN HÌNH HỌC (không có điều kiện footprint), cân theo dstop. Tách train (60% đầu) / holdout (40% cuối)."""
import numpy as np, pandas as pd, lib, sides
rows = []
for sym in ('NQ',):   # 2026-12-02: bỏ GC, chỉ NQ
    for mins in (1, 5):
        d = lib.get(sym, mins); n = len(d) // 2
        v60 = sides.valid(d, 60); cut = lib.split(d); te = (d.t >= cut).values
        d['R2'] = sides.outcome(d, 2, 20); d['R4_60'] = sides.outcome(d, 4, 60); d['H20'] = sides.hold(d, 20)
        dec = (d.t_tg2 <= 20) | (d.t_up2 <= 20); d['SYM2'] = np.where(dec & (d.t_tg2 != d.t_up2), (d.t_tg2 < d.t_up2).astype(float), np.nan)
        # nến xác nhận: nến ngay sau KHÔNG quét mức và đóng dưới giá đóng nến dấu (soi gương)
        c1 = np.r_[d.c.values[1:], np.nan]; c1[n - 1] = np.nan
        conf = (d.t_sweep.values > 1) & (c1 < d.c.values)
        geo = d.has.values & (d.wrows.values >= 1)
        sets = {
          'rau>=1: max3<=0.50': geo & (d.max3 <= 0.5).values,
          'rau>=1: max3<=0.35': geo & (d.max3 <= 0.35).values,
          'rau>=1: max3<=0.20': geo & (d.max3 <= 0.20).values,
          'rau>=1: max3<=0.10': geo & (d.max3 <= 0.10).values,
          'rau>=1: max4<=0.35 (4 hang)': geo & (d.max4 <= 0.35).values,
          'rau>=1: hang cuc tri = 0': geo & (d.s0 <= 0).values,
          'hien tai': lib.cur_rule(d),
          'hien tai + vol>=1.5': lib.cur_rule(d) & (d.vrel >= 1.5).values,
          'hien tai + la dinh 20 nen': lib.cur_rule(d) & d.isHi20.values,
          'hien tai + delta nen cung phe (dlt>0.1)': lib.cur_rule(d) & (d.dlt > 0.1).values,
          'hien tai + delta nen nguoc phe (dlt<-0.1)': lib.cur_rule(d) & (d.dlt < -0.1).values,
        }
        for name, mk in sets.items():
            for part, pm in (('train', ~te), ('holdout', te)):
                m = mk & v60 & pm; b = geo & ~mk & v60 & pm
                if 'la dinh 20' in name: b = b & d.isHi20.values
                if m.sum() < 50: continue
                r = [sym, mins, name, part, int(m.sum())]
                for col in ('R2', 'R4_60', 'H20', 'SYM2', 'ret10'):
                    r += [round(np.nanmean(d[col].values[m].astype(float)), 3), round(lib.matched(d[np.isfinite(d[col].astype(float))], m[np.isfinite(d[col].astype(float))], b[np.isfinite(d[col].astype(float))], col), 3)]
                # có nến xác nhận (trễ 1 nến): dấu được xác nhận so với nền cũng được xác nhận
                mc = m & conf; bc = b & conf
                r += [round(mc.sum() / max(1, m.sum()), 3), round(d.R2.values[mc].mean(), 3), round(lib.matched(d, mc, bc, 'R2'), 3)]
                rows.append(r)
cols = ['ma', 'phut', 'tap', 'phan', 'n']
for c in ('R2', 'R4_K60', 'giu20', 'doi_xung2', 'ret10'): cols += [c, c + '_nen']
cols += ['ti_le_duoc_xac_nhan', 'R2_co_xac_nhan', 'R2_co_xac_nhan_nen']
r = pd.DataFrame(rows, columns=cols); r.to_csv('out_e4_gradient.csv', index=False)
pd.set_option('display.width', 320); pd.set_option('display.max_colwidth', 42); pd.set_option('display.max_rows', 500); print(r.to_string())
