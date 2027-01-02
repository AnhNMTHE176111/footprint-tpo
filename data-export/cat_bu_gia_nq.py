# -*- coding: utf-8 -*-
"""Cắt NQ M1 từ phiên 06/08 đến hết phiên 31/12/2026 và bù giá hai chỗ nối hợp đồng.

    python data-export/cat_bu_gia_nq.py

Giá được đưa về thang của hợp đồng mới nhất (NQH27): cộng vào mọi nến trước chỗ nối. File gốc giữ nguyên.
Hiệu giá đo bằng trung vị (giá đóng hợp đồng mới − giá đóng mã liên tục) trên phiên cuối trước chỗ nối.
"""
import gzip, os, shutil
import numpy as np
import pandas as pd

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data-footprint')
p = lambda f: os.path.join(R, f)
MOI = 'fp_NQ_XCME_Time_20260805-20261231_148d21h'
CU = 'fp_NQ_XCME_Time_20260618-20261215_180d'          # chỉ để lấp các phút file mới bị hụt
Z26 = 'fp_NQZ26_XCME_Time_20260826-20261124_90d'       # M1
H27 = 'fp_NQH27_XCME_Time_20261116-20261216_30d5h'     # M5
RA = 'fp_NQ_M1_bu_gia_20260806-20261231'
DAU = pd.Timestamp('2026-08-05 22:00')                 # UTC, mở phiên 06/08
NOI1 = pd.Timestamp('2026-09-14 22:00')                # nến đầu của Z26
NOI2 = pd.Timestamp('2026-12-13 23:00')                # nến đầu của H27
GIA = ['open', 'high', 'low', 'close', 'poc_price']


def gia_dong(f, phut):
    """Giá đóng theo GIỜ ĐÓNG nến, để so được khung khác nhau."""
    x = pd.read_csv(p(f + '_bars.csv'), usecols=['datetime', 'close'], parse_dates=['datetime'])
    return pd.Series(x.close.values, index=x.datetime + pd.Timedelta(minutes=phut))


def hieu(lt, hd, a, b):
    d = (hd - lt).dropna()
    d = d[(d.index > a) & (d.index <= b)]
    print(f'  {a} -> {b}: n={len(d)}, 25/50/75 % = {d.quantile([.25, .5, .75]).tolist()}')
    return float(np.round(d.median() * 4) / 4)


def main():
    lt = gia_dong(MOI, 1)
    print('Hiệu giá tại chỗ nối:')
    z, h = gia_dong(Z26, 1), gia_dong(H27, 5)
    k1 = hieu(lt, z, pd.Timestamp('2026-09-13 22:00'), pd.Timestamp('2026-09-14 21:00'))
    k2 = hieu(lt, h, pd.Timestamp('2026-12-10 23:00'), pd.Timestamp('2026-12-11 22:00'))
    print('Sau chỗ nối (phải bằng 0):', hieu(lt, z, NOI1, NOI1 + pd.Timedelta(days=1)),
          hieu(lt, h, NOI2, NOI2 + pd.Timedelta(days=1)))
    print(f'Bù: trước 15/09 {k1 + k2:+}, từ 15/09 đến trước 14/12 {k2:+}, sau đó 0')

    doc = lambda f: pd.read_csv(p(f), dtype=str)
    b, o = doc(MOI + '_bars.csv'), doc(CU + '_bars.csv')
    lap = o[~o.datetime.isin(b.datetime) & (o.datetime >= str(DAU))]
    print('Lấp từ file cũ:', len(lap), 'phút', lap.datetime.tolist())
    b['nguon'], lap = 0, lap.assign(nguon=1)
    b = pd.concat([b[b.datetime >= str(DAU)], lap]).sort_values('datetime', kind='stable').reset_index(drop=True)
    t = pd.to_datetime(b.datetime)
    bu = np.where(t < NOI1, k1 + k2, np.where(t < NOI2, k2, 0.0))
    for c in GIA:
        b[c] = [f'{x:.2f}' for x in b[c].astype(float) + bu]
    # 22/12: bar_volume bị ghi gấp đôi -> lấy theo footprint
    hai = (t >= '2026-12-22 15:00') & (t <= '2026-12-22 15:18')
    b.loc[hai, 'bar_volume'], b.loc[hai, 'bar_ticks'] = b.volume[hai], b.trades[hai]

    kieu = {'price': float, 'bar_idx': np.int64, 'datetime': 'category'}
    f = pd.read_csv(p(MOI + '.csv'), dtype=kieu)
    g = pd.concat([x[x.bar_idx.isin(set(lap.bar_idx.astype(int)))] for x in
                   pd.read_csv(p(CU + '.csv'), dtype=kieu, chunksize=2_000_000)])
    ra = []
    for s, x in ((0, f), (1, g)):
        m = b[b.nguon == s]
        vt = pd.Series(m.index, index=m.bar_idx.astype(np.int64))
        i = x.bar_idx.map(vt)
        x = x[i.notna()].copy()
        x['bar_idx'] = i.dropna().astype(np.int64)
        x['datetime'] = x.datetime.astype(str)
        ra.append(x)
    f = pd.concat(ra).sort_values(['bar_idx', 'price'], kind='stable')
    f['price'] = f.price.values + bu[f.bar_idx.values]
    b['bar_idx'] = b.index
    b.drop(columns='nguon').to_csv(p(RA + '_bars.csv'), index=False, lineterminator='\n')
    f.to_csv(p(RA + '.csv'), index=False, float_format='%.2f', lineterminator='\n')
    for d in ('.csv', '_bars.csv'):
        with open(p(RA + d), 'rb') as i, gzip.open(p(RA + d + '.gz'), 'wb', 6) as u:
            shutil.copyfileobj(i, u, 1 << 20)
    print('Xong:', len(b), 'nến,', len(f), 'dòng footprint')


if __name__ == '__main__':
    main()
