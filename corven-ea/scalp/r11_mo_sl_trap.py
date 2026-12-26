# -*- coding: utf-8 -*-
"""Vòng 11 — mổ từng lệnh thua của setup A / B (stop-loss qua râu, R:R 1:2, giai đoạn học).      python r11_mo_sl_trap.py [A|B]

In: đường cong R (có thông tin hướng ở tầm nào không), giải phẫu lệnh thua, bảng bài học theo từng nửa giai đoạn học, và ghi sổ
từng lệnh ra out/so_trap_<A|B>.csv."""
import os, sys
import numpy as np, pandas as pd
import trap
from trap import data, sim
from r1_mo_sl import post_mortem
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 80)
HERE = os.path.dirname(os.path.abspath(__file__))

LESSONS = (
    ('trap đúng đỉnh / đáy ≥ 10 nến', lambda X: X.since >= 10), ('trap đúng đỉnh / đáy ≥ 30 nến', lambda X: X.since >= 30),
    ('trap đúng đỉnh / đáy ≥ 60 nến', lambda X: X.since >= 60), ('trap KHÔNG ở cực trị (< 5 nến)', lambda X: X.since < 5),
    ('râu trap ≥ 0,5 nến trung bình', lambda X: X.wick_rel >= 0.5), ('râu trap ≥ 1 nến trung bình', lambda X: X.wick_rel >= 1.0),
    ('râu trap ≥ nửa biên độ nến trap', lambda X: X.wick_frac >= 0.5), ('râu trap < 0,3 nến trung bình', lambda X: X.wick_rel < 0.3),
    ('bóng trap ≥ 20 % khối lượng nến', lambda X: X.dot_vol >= 0.2), ('có cả vòng lệnh lớn trong râu', lambda X: X.big),
    ('nến trap khối lượng ≥ 2 lần', lambda X: X.trap_vrel >= 2), ('nến trap delta đã thuận lệnh', lambda X: X.trap_d > 0),
    ('xác nhận: thân ≥ 0,7 nến trung bình', lambda X: X.cf_body >= 0.7), ('xác nhận: thân ≥ 1,2 nến trung bình', lambda X: X.cf_body >= 1.2),
    ('xác nhận: thân < 0,4 nến trung bình', lambda X: X.cf_body < 0.4), ('xác nhận: đóng sát cực trị (≥ 90 %)', lambda X: X.cf_clv >= 0.9),
    ('xác nhận: delta ≥ 20 % khối lượng', lambda X: X.cf_d >= 0.2), ('xác nhận: delta < 5 % khối lượng', lambda X: X.cf_d < 0.05),
    ('xác nhận: có bóng phe thắng trong thân', lambda X: X.cf_dot), ('xác nhận: phe thắng lại kẹt bóng ở râu', lambda X: X.cf_ctrap),
    ('xác nhận cách trap 0 nến', lambda X: X.gap == 0), ('xác nhận cách trap 1 nến', lambda X: X.gap == 1),
    ('xác nhận cách trap 2 nến', lambda X: X.gap == 2), ('xác nhận cách trap 3 nến', lambda X: X.gap == 3),
    ('phân kỳ CVD kiểu 1 (giá vượt, CVD không vượt)', lambda X: X.div1), ('phân kỳ CVD kiểu 2 (CVD vượt, giá không vượt)', lambda X: X.div2),
    ('có một trong hai phân kỳ', lambda X: X.div1 | X.div2),
    ('thuận M15', lambda X: X.tr_15 > 0), ('ngược M15', lambda X: X.tr_15 < 0), ('thuận H1', lambda X: X.tr_60 > 0), ('ngược H1', lambda X: X.tr_60 < 0),
    ('thuận M15 + H1', lambda X: (X.tr_15 > 0) & (X.tr_60 > 0)), ('ngược M15 + H1', lambda X: (X.tr_15 < 0) & (X.tr_60 < 0)),
    ('thuận H4', lambda X: X.tr_240 > 0),
    ('30 phút vừa chạy NGƯỢC lệnh ≥ 2 nến TB (bắt đỉnh / đáy sóng)', lambda X: X.ret30 <= -2 * X.ar20),
    ('30 phút vừa chạy THUẬN lệnh ≥ 2 nến TB', lambda X: X.ret30 >= 2 * X.ar20),
    ('60 phút vừa chạy ngược lệnh ≥ 3 nến TB', lambda X: X.ret60 <= -3 * X.ar20), ('60 phút vừa chạy thuận lệnh ≥ 3 nến TB', lambda X: X.ret60 >= 3 * X.ar20),
    ('vào ở 1/3 xa của biên 30 nến (đã chạy xa khỏi trap)', lambda X: X.pos30 >= 0.67), ('vào ở 1/3 gần trap của biên 30 nến', lambda X: X.pos30 <= 0.33),
    ('stop-loss ≤ 1 nến trung bình', lambda X: X.s_rel <= 1.0), ('stop-loss ≥ 2 nến trung bình', lambda X: X.s_rel >= 2.0),
    ('stop-loss ≥ 3 nến trung bình', lambda X: X.s_rel >= 3.0),
    ('có trap phe mình trong 6 nến gần nhất', lambda X: X.opp_trap > 0), ('≥ 2 nến trap cùng phía trong 6 nến', lambda X: X.n_same >= 2),
    ('có cản trong 1R phía trước', lambda X: X.lvl_ahead <= X.s), ('ngược về VWAP ≥ 1,5σ', lambda X: X.vwz <= -1.5), ('đuổi xa VWAP ≥ 1,5σ', lambda X: X.vwz >= 1.5),
    ('sát cực trị phiên phía trước', lambda X: X.sesspos >= 0.9), ('sát cực trị phiên phía sau (trap ở đỉnh / đáy phiên)', lambda X: X.sesspos <= 0.1),
    ('thị trường yên (nến TB ≤ 8 điểm)', lambda X: X.ar20 <= 8), ('thị trường mạnh (nến TB ≥ 15 điểm)', lambda X: X.ar20 >= 15),
    ('giờ Á', lambda X: (X.mod_ny >= 1080) | (X.mod_ny < 180)), ('giờ Âu', lambda X: (X.mod_ny >= 180) & (X.mod_ny < 570)),
    ('Mỹ 09:30–11:30', lambda X: (X.mod_ny >= 570) & (X.mod_ny < 690)), ('Mỹ 11:30–16:00', lambda X: (X.mod_ny >= 690) & (X.mod_ny < 960)),
)


def wr(T):
    return ((T.res_p.values == 1).mean(), (T.res_o.values == 1).mean(), T.R_p.mean(), len(T)) if len(T) else (np.nan, np.nan, np.nan, 0)


def lessons(T, X, h1):
    rows = []
    base = wr(T)[0]
    for nm, f in LESSONS:
        m = f(X).fillna(False).values.astype(bool)
        a = wr(T[m]); b = wr(T[~m]); a1 = wr(T[m & h1]); a2 = wr(T[m & ~h1]); b1 = wr(T[~m & h1]); b2 = wr(T[~m & ~h1])
        rows.append(dict(bai_hoc=nm, n=a[3], wr=a[0], wr_kia=b[0], lech=a[0] - b[0], R=a[2], nua_dau=a1[0], nua_sau=a2[0],
                         lech_dau=a1[0] - b1[0], lech_sau=a2[0] - b2[0]))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    kind = sys.argv[1] if len(sys.argv) > 1 else 'A'
    D = data.load('NQ'); P = trap.prep(D)
    dev = data.split_mask(D, 'DEV'); ses_dev = np.unique(D.sess[dev]); days = len(ses_dev); mid = np.median(ses_dev)
    S = trap.setup_a(P) if kind == 'A' else trap.setup_b(P)
    S = S[dev[S.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    S = pd.concat([S, trap.features(D, P, S)[[c for c in trap.features(D, P, S.head(2)).columns if c not in S.columns]]], axis=1)
    T = trap.score(D, S, one=False)
    h1 = D.sess[T.i_sig.values] <= mid
    print(f'===== Setup {kind}: {len(T)} tín hiệu đã chấm (chưa gộp một vị thế một lúc), stop-loss trung vị {T.s.median():.1f} điểm')
    # ---- 1) đường cong R
    rng = np.random.default_rng(11)
    ri = np.sort(rng.choice(np.flatnonzero(dev)[:-2], 20000, replace=False)); rs = rng.choice(np.array([-1, 1]), len(ri))
    C3 = pd.DataFrame(dict(i_sig=ri, side=rs, sl=D.o[ri + 1] - rs * rng.choice(T.s.values, len(ri))))
    rows = []
    for rr in (0.5, 1.0, 1.5, 2.0, 3.0):
        a = trap.score(D, S, rr=rr, one=False); b = trap.score(D, C3, rr=rr, one=False)
        rows.append(dict(RR=f'1:{rr:g}', setup_lo=(a.res_p.values == 1).mean(), setup_hi=(a.res_o.values == 1).mean(), R_setup=a.R_p.mean(),
                         ngau_nhien_lo=(b.res_p.values == 1).mean(), ngau_nhien_hi=(b.res_o.values == 1).mean(), R_ngau_nhien=b.R_p.mean(),
                         khong_loi_the=1 / (1 + rr)))
    print('\n### Tỉ lệ thắng theo từng mức R:R (kịch bản xấu .. tốt) so với vào ngẫu nhiên cùng khoảng stop-loss')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    # ---- 2) giải phẫu lệnh thua
    loss = T.sure.values & (T.res_p.values == 2); win = T.sure.values & (T.res_p.values == 1)
    Pm = post_mortem(D, T)
    print(f'\n### {loss.sum()} lệnh thua chắc chắn, {win.sum()} lệnh thắng chắc chắn')
    held = Pm.held.values
    print('Số nến giữ tới khi chạm stop-loss (0 = ngay nến vào):', pd.Series(np.minimum(held[loss], 10)).value_counts(normalize=True).sort_index().round(3).to_dict())
    mfeR = (T.mfe / T.s).values
    print(f'Lệnh thua từng lời ≥ 0,5R: {(mfeR[loss] >= .5).mean():.1%} · ≥ 1R: {(mfeR[loss] >= 1).mean():.1%} · ≥ 1,5R: {(mfeR[loss] >= 1.5).mean():.1%}')
    print('Sau khi chạm stop-loss, trong 15 phút:', Pm.nhan[loss].value_counts(normalize=True).round(3).to_dict())
    over = Pm.adv_after.values[loss]
    print(f'Giá đi quá stop-loss thêm (điểm; trung vị / 25 % / 75 %): {np.percentile(over, [50, 25, 75]).round(1)}; quá chưa tới 3 điểm rồi thôi: {(over < 3).mean():.1%}')
    # ---- 3) bài học
    L = lessons(T, T, h1)
    print(f'\n### Bài học (tỉ lệ thắng kịch bản xấu; nền {wr(T)[0]:.1%}, nửa đầu {wr(T[h1])[0]:.1%}, nửa sau {wr(T[~h1])[0]:.1%}; hoà vốn ~{((1 + .5 / T.s) / 3).mean():.1%})')
    print(L.round(3).to_string(index=False))
    # ---- 4) sổ lệnh
    t = pd.to_datetime(D.t[T.i_fill.values] + 25200, unit='s')
    off = np.where(D.t[T.i_fill.values] < pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp(), float(D.meta['ROLL_OFFSET']), 0.0)
    O = pd.DataFrame(dict(gio_vao_vn=t.strftime('%Y-%m-%d %H:%M'), phia=np.where(T.side.values > 0, 'buy', 'sell'), gia_vao=T.fill.values - off,
                          stop_loss=T.fill.values - T.side.values * T.s.values - off, dich=T.fill.values + 2 * T.side.values * T.s.values - off,
                          khoang_sl=T.s.round(2).values,
                          ket_qua=np.where(~T.sure.values, 'M1 không phân xử được', np.where(T.res_p.values == 1, 'thắng', np.where(T.res_p.values == 2, 'thua', 'hết giờ'))),
                          so_nen_giu=held, tung_loi_R=mfeR.round(2), sau_stop=np.where(loss, Pm.nhan.values, '')))
    for c in ('gap', 'since', 'wick', 'wick_rel', 'dot', 'cf_body', 'cf_clv', 'cf_d', 'cf_dot', 'div1', 'div2', 'tr_15', 'tr_60', 'ret30', 'pos30', 's_rel', 'ar20'):
        O[c] = np.round(T[c].values.astype(float), 2)
    p = os.path.join(HERE, 'out', f'so_trap_{kind}.csv'); O.to_csv(p, index=False, encoding='utf-8-sig')
    T.to_pickle(os.path.join(data.out_dir('NQ'), f'scalp_T{kind}_all.pkl'))
    print(f'\nsổ {len(O)} lệnh -> {p}')
