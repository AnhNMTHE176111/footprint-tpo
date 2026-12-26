# -*- coding: utf-8 -*-
"""Vòng 6 — mổ từng lệnh thua của luật B (nến đóng vượt cực trị 8 giờ lúc yên → market) trên giai đoạn học.
Luật B gần như không có lệnh mơ hồ (96 % chắc chắn) nên lệnh thua nào cũng mổ được.   python r6_mo_sl_b.py"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, ctx, feat, pha, sim, luat
from r3_mo_sl_pha import _back, _touches
from r1_mo_sl import post_mortem
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 80)
S = luat.S


def context(D, B, C, T, k=luat.K):
    i, sd = T.i_sig.values, T.side.values
    hi, lo, _, _ = pha.roll_ext(D, k)
    ph, pl = np.r_[np.nan, hi[:-1]], np.r_[np.nan, lo[:-1]]
    level = np.where(sd > 0, ph[i], pl[i])
    X = feat.signed(B, i, sd)
    X['level'] = level
    X['pen'] = sd * (D.c[i] - level)                     # nến tín hiệu đóng vượt mức bao nhiêu điểm
    X['pen_ext'] = np.where(sd > 0, D.h[i] - level, level - D.l[i])   # râu vượt mức xa nhất
    X['back'] = _back(D.h, D.l, np.maximum(i - 1, 0), sd, level, 3000)
    X['touch'] = _touches(D.h, D.l, i, sd, level, 240, 2.0)
    X['range_U'] = (hi - lo)[i] / C['U'][i]
    X['since_open'] = C['since_open'][i].astype(float)
    X['buy'] = (sd > 0).astype(float)
    # nến đầu tiên vượt mức trong 30 nến gần đây hay đã vượt nhiều lần
    brk = np.where(sd > 0, D.c > ph, D.c < pl) if False else None
    up = (D.c > ph).astype(float); dn = (D.c < pl).astype(float)
    cu = pd.Series(up).rolling(30, min_periods=1).sum().values; cd = pd.Series(dn).rolling(30, min_periods=1).sum().values
    X['n_brk30'] = np.where(sd > 0, cu[i], cd[i])        # số nến đã đóng vượt cực trị trong 30 nến (tính cả nến này)
    ref = np.vstack([C[n].astype(float)[i] for n in ('p_hi', 'p_lo', 'on_hi', 'on_lo', 'pv_vah', 'pv_val', 'pv_poc', 'wk_vah', 'wk_val', 'wk_poc')])
    d = sd[None, :] * (ref - D.c[i][None, :]); d[~(d > 0)] = np.inf
    X['ref_ahead'] = d.min(0)
    return X


LESSONS = (
    ('đóng vượt mức ≤ 1 điểm (vừa nhú)', lambda X: X.pen <= 1.0),
    ('đóng vượt mức ≤ 3 điểm (stop-loss còn nằm sau mức)', lambda X: X.pen <= 3.0),
    ('đóng vượt mức > 5 điểm (đã chạy xa, stop-loss nằm trước mức)', lambda X: X.pen > 5.0),
    ('nến phá có râu rút lại ≥ 2 điểm', lambda X: X.wick_ag >= 2.0),
    ('nến phá đóng sát cực trị (clv ≥ 0,85)', lambda X: X.clv >= 0.85),
    ('nến phá to (≥ 1,5 lần biên độ gần đây)', lambda X: X.rng >= 1.5 * X.ar20),
    ('nến phá nhỏ (≤ biên độ gần đây)', lambda X: X.rng <= X.ar20),
    ('cực trị ≥ 15 giờ (back ≥ 900)', lambda X: X.back >= 900),
    ('lần phá đầu tiên trong 30 phút', lambda X: X.n_brk30 <= 1),
    ('đã phá ≥ 4 lần trong 30 phút (đang chạy rồi)', lambda X: X.n_brk30 >= 4),
    ('mức đã bị test ≥ 2 lần trong 4 giờ', lambda X: X.touch >= 2),
    ('thuận xu hướng M15', lambda X: X.tr_15 > 0),
    ('ngược xu hướng M15', lambda X: X.tr_15 < 0),
    ('thuận xu hướng H1', lambda X: X.tr_60 > 0),
    ('ngược xu hướng H1', lambda X: X.tr_60 < 0),
    ('delta nến phá thuận lệnh (≥ 0,15)', lambda X: X.d1 >= 0.15),
    ('delta nến phá ngược lệnh (≤ 0)', lambda X: X.d1 <= 0),
    ('volume nến phá cao (≥ 2 lần)', lambda X: X.v_rel >= 2),
    ('volume nến phá thấp (≤ 1 lần)', lambda X: X.v_rel <= 1),
    ('15 phút trước đã chạy thuận ≥ 15 điểm', lambda X: X.ret15 >= 15),
    ('15 phút trước chạy thuận < 8 điểm', lambda X: X.ret15 < 8),
    ('rất yên (ar20 ≤ 6)', lambda X: X.ar20 <= 6),
    ('biên độ đang nở (ar5 > 1,2 × ar20)', lambda X: X.ar5 > 1.2 * X.ar20),
    ('vùng giá 8 giờ hẹp (≤ 1,5 U)', lambda X: X.range_U <= 1.5),
    ('có mức tham chiếu lớn chắn trong tầm đích', lambda X: X.ref_ahead <= 7.5),
    ('giá đã xa VWAP ≥ 2σ', lambda X: X.vwz >= 2),
    ('buy', lambda X: X.buy > 0),
    ('sell', lambda X: X.buy == 0),
    ('giờ Á 18:00–03:00 New York', lambda X: (X.mod_ny >= 1080) | (X.mod_ny < 180)),
    ('giờ Âu 03:00–09:30 New York', lambda X: (X.mod_ny >= 180) & (X.mod_ny < 570)),
    ('giờ Mỹ 09:30–17:00 New York', lambda X: (X.mod_ny >= 570) & (X.mod_ny < 1020)),
)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); B = feat.load(D); C = ctx.load('NQ')
    dev = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[dev]); days = len(ses); mid = np.median(ses)
    T = luat.rule_b(D, B, dev); X = context(D, B, C, T)
    sure = T.sure.values; loss = sure & (T.res_p.values == 2); win = sure & (T.res_p.values == 1)
    print(f'===== Luật B trên giai đoạn học: {len(T)} lệnh ({len(T) / days:.1f}/ngày), thắng chắc {win.sum()}, thua chắc {loss.sum()}, không phân xử được {(~sure).sum()}')
    P = post_mortem(D, T); held = P.held.values
    print('Lệnh thua chạm stop-loss sau mấy nến (0 = ngay phút vào lệnh):', pd.Series(np.minimum(held[loss], 5)).value_counts(normalize=True).sort_index().round(2).to_dict())
    print(f'Lệnh thua từng lời ≥ 1R: {(T.mfe[loss] >= S).mean():.1%}; từng lời ≥ 5 điểm: {(T.mfe[loss] >= 5).mean():.1%}; trung vị từng lời {np.median(T.mfe[loss]):.2f} điểm')
    print('Sau khi chạm stop-loss, trong 15 phút:', P.nhan[loss].value_counts(normalize=True).round(3).to_dict())
    cols = ['pen', 'pen_ext', 'wick_ag', 'clv', 'rng', 'back', 'n_brk30', 'touch', 'tr_15', 'tr_60', 'd1', 'd5', 'v_rel', 'ret3', 'ret15', 'ret60',
            'ar5', 'ar20', 'range_U', 'ref_ahead', 'vwz', 'buy', 'since_open']
    Z = X[cols].replace(np.inf, np.nan)
    print('\n### Bối cảnh: lệnh thua chắc so với lệnh thắng chắc')
    print(pd.DataFrame({'thua trung vị': Z[loss].median(), 'thắng trung vị': Z[win].median(), 'thua TB': Z[loss].mean(), 'thắng TB': Z[win].mean()}).round(2).to_string())
    a = T.sess.values <= mid; wp, wo = T.res_p.values == 1, T.res_o.values == 1
    rows = []
    for name, f in LESSONS:
        m = f(X).fillna(False).values
        if m.sum() < 20:
            continue
        rows.append(dict(bai_hoc=name, n=m.sum(), wr_lo=wp[m].mean(), wr_hi=wo[m].mean(), R_lo=T.R_p[m].mean(), con_lai_lo=wp[~m].mean(), con_lai_hi=wo[~m].mean(),
                         n1=(m & a).sum(), lo1=wp[m & a].mean() if (m & a).any() else np.nan, n2=(m & ~a).sum(), lo2=wp[m & ~a].mean() if (m & ~a).any() else np.nan))
    print(f'\n### Từng bài học (nền: xấu {wp.mean():.1%} .. tốt {wo.mean():.1%}; hoà vốn 37,8 %)'); print(pd.DataFrame(rows).round(3).to_string(index=False))
    t = pd.to_datetime(D.t[T.i_fill.values], unit='s')
    O = pd.DataFrame(dict(ngay_phien=D.s_date[T.sess.values], gio_vao_utc=t.strftime('%Y-%m-%d %H:%M'), gio_vao_vn=(t + pd.Timedelta(hours=7)).strftime('%m-%d %H:%M'),
                          phia=np.where(T.side.values > 0, 'buy', 'sell'), muc_bi_pha=X.level.values, gia_vao=T.fill.values,
                          stop_loss=T.fill.values - T.side.values * S, dich=T.fill.values + T.side.values * 2 * S,
                          ket_qua=np.where(~sure, 'M1 không phân xử được', np.where(T.res_p.values == 1, 'thắng', np.where(T.res_p.values == 2, 'thua', 'hết giờ'))),
                          so_nen_giu=held, tung_loi_diem=T.mfe.round(2).values, sau_stop=np.where(loss, P.nhan.values, '')))
    for c in cols:
        O[c] = Z[c].round(2).values
    p = os.path.join(HERE, 'out', 'so_luat_B.csv'); O.to_csv(p, index=False, encoding='utf-8-sig'); print(f'\nsổ lệnh -> {p}')
