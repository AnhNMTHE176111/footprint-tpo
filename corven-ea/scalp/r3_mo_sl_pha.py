# -*- coding: utf-8 -*-
"""Vòng 3 — mổ từng lệnh thua của luật "phá cực trị lớn lúc thị trường yên" (giai đoạn học) rồi thử từng bài học.

    python r3_mo_sl_pha.py [K=240] [AR_MAX=8]
Sổ từng lệnh: out/so_pha_K{K}.csv (mọi lệnh, cột ket_qua: thắng / thua / M1 không phân xử được)."""
import os, sys
import numpy as np, pandas as pd
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, ctx, feat, pha, sim
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 80)
S, NEAR = 3.75, 2.0


@njit(cache=True)
def _back(h, l, i_sig, side, level, cap):
    """Mức này là cực trị của bao nhiêu nến gần nhất: số nến lùi lại tới khi gặp nến vượt mức (tối đa cap)."""
    out = np.empty(len(i_sig), np.int64)
    for q in range(len(i_sig)):
        i = i_sig[q]; b = 0
        while b < cap and i - b >= 0:
            if (side[q] > 0 and h[i - b] > level[q]) or (side[q] < 0 and l[i - b] < level[q]):
                break
            b += 1
        out[q] = b
    return out


@njit(cache=True)
def _touches(h, l, i_sig, side, level, win, tol):
    """Số lần giá đã tới sát mức (trong tol điểm) mà không vượt, trong `win` nến trước nến tín hiệu; mỗi lần = một cụm nến liền nhau."""
    out = np.zeros(len(i_sig), np.int64)
    for q in range(len(i_sig)):
        i = i_sig[q]; inside = False; cnt = 0
        for j in range(max(i - win, 0), i):
            near = (level[q] - h[j] <= tol) if side[q] > 0 else (l[j] - level[q] <= tol)
            if near and not inside:
                cnt += 1
            inside = near
        out[q] = cnt
    return out


def ledger(D, B, C, T, k):
    i, sd = T.i_sig.values, T.side.values
    X = feat.signed(B, i, sd)
    X['back'] = _back(D.h, D.l, i, sd, T.level.values, 3000)
    X['age'] = T.age.values
    X['touch'] = _touches(D.h, D.l, i, sd, T.level.values, 240, 2.0)
    hi, lo, _, _ = pha.roll_ext(D, k)
    X['range_k'] = (hi - lo)[i]
    X['range_k_U'] = X.range_k / C['U'][i]
    X['since_open'] = C['since_open'][i].astype(float)
    X['dist'] = T.dist.values
    X['buy'] = (sd > 0).astype(float)
    # mức tham chiếu lớn nằm ngay sau điểm phá (trong tầm đích) theo hướng lệnh
    E = T.E.values
    ref = np.vstack([C[n].astype(float)[i] for n in ('p_hi', 'p_lo', 'on_hi', 'on_lo', 'pv_vah', 'pv_val', 'pv_poc', 'wk_vah', 'wk_val', 'wk_poc')])
    d = sd * (ref - E)
    d[~(d > 0)] = np.inf
    X['ref_ahead'] = d.min(0)
    return X


LESSONS = (
    ('cực trị ≥ 8 giờ (back ≥ 480)', lambda X: X.back >= 480),
    ('cực trị ≥ 15 giờ (back ≥ 900)', lambda X: X.back >= 900),
    ('cực trị vừa lập ≤ 3 nến trước (đang bò lên từng nấc)', lambda X: X.age <= 3),
    ('cực trị đã đứng yên ≥ 30 nến', lambda X: X.age >= 30),
    ('mức đã bị test ≥ 2 lần trong 4 giờ', lambda X: X.touch >= 2),
    ('mức chưa bị test lần nào', lambda X: X.touch == 0),
    ('vùng giá K nến hẹp (≤ 0,6 U)', lambda X: X.range_k_U <= 0.6),
    ('vùng giá K nến rộng (≥ 1,2 U)', lambda X: X.range_k_U >= 1.2),
    ('lao nhanh vào mức: 3 phút chạy thuận ≥ 6 điểm', lambda X: X.ret3 >= 6),
    ('bò chậm vào mức: 5 phút chạy thuận ≤ 2 điểm', lambda X: X.ret5 <= 2),
    ('15 phút trước đã chạy thuận ≥ 12 điểm', lambda X: X.ret15 >= 12),
    ('thuận xu hướng M15', lambda X: X.tr_15 > 0),
    ('ngược xu hướng M15', lambda X: X.tr_15 < 0),
    ('thuận xu hướng H1', lambda X: X.tr_60 > 0),
    ('ngược xu hướng H1', lambda X: X.tr_60 < 0),
    ('delta 5 nến thuận lệnh (≥ 0,05)', lambda X: X.d5 >= 0.05),
    ('delta 5 nến ngược lệnh (≤ −0,05)', lambda X: X.d5 <= -0.05),
    ('nến tín hiệu đóng sát mức (clv ≥ 0,8)', lambda X: X.clv >= 0.8),
    ('volume nến tín hiệu cao (≥ 1,5 lần)', lambda X: X.v_rel >= 1.5),
    ('volume nến tín hiệu thấp (≤ 0,7 lần)', lambda X: X.v_rel <= 0.7),
    ('biên độ đang nở (ar5 > ar20)', lambda X: X.ar5 > X.ar20),
    ('rất yên (ar20 ≤ 6)', lambda X: X.ar20 <= 6),
    ('giá đã xa VWAP về phía lệnh (≥ 1,5σ)', lambda X: X.vwz >= 1.5),
    ('giá gần VWAP (|z| ≤ 0,5)', lambda X: X.vwz.abs() <= 0.5),
    ('có mức tham chiếu lớn chắn trong tầm đích', lambda X: X.ref_ahead <= 7.5),
    ('buy', lambda X: X.buy > 0),
    ('sell', lambda X: X.buy == 0),
    ('giờ Á 18:00–03:00 New York', lambda X: (X.mod_ny >= 1080) | (X.mod_ny < 180)),
    ('giờ Âu 03:00–09:30 New York', lambda X: (X.mod_ny >= 180) & (X.mod_ny < 570)),
    ('giờ Mỹ 09:30–17:00 New York', lambda X: (X.mod_ny >= 570) & (X.mod_ny < 1020)),
    ('3 giờ đầu phiên (18:00–21:00 New York)', lambda X: X.since_open < 180),
    ('đặt lệnh cách mức ≤ 1 điểm', lambda X: X.dist <= 1.0),
)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    K = int(sys.argv[1]) if len(sys.argv) > 1 else 240
    AR = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0
    D = data.load('NQ'); B = feat.load(D); C = ctx.load('NQ')
    dev = data.split_mask(D, 'DEV')
    ses = np.unique(D.sess[dev]); days = len(ses); mid = np.median(ses)
    T = pha.trades(D, B, k=K, near=NEAR, ar_max=AR, s=S, mask=dev)
    X = ledger(D, B, C, T, K)
    be = (1 + 0.5 / S) / 3
    print(f'===== Phá cực trị {K} nến lúc yên (ar20 ≤ {AR}), cách mức ≤ {NEAR} điểm, stop-loss {S}, đích {2 * S}; hoà vốn {be:.1%}')
    print(pd.DataFrame([pha.line(T, days, 'tất cả', mid, ci=True)]).round(3).to_string(index=False))
    sure = T.sure.values; loss = sure & (T.res_p.values == 2); win = sure & (T.res_p.values == 1)
    print(f'thắng chắc {win.sum()}, thua chắc {loss.sum()}, M1 không phân xử được {(~sure).sum()}, hết giờ {(sure & (T.res_p.values == 4)).sum()}')

    # ---- mổ lệnh thua: so bối cảnh lệnh thua chắc với lệnh thắng chắc
    cols = ['back', 'age', 'touch', 'range_k_U', 'ret3', 'ret5', 'ret15', 'ret60', 'tr_15', 'tr_60', 'd1', 'd5', 'clv', 'v_rel',
            'ar5', 'ar20', 'vol_exp', 'vwz', 'sesspos', 'ref_ahead', 'lvl_ahead', 'dist', 'buy', 'since_open', 'run', 'abs_ahead']
    cmp_ = pd.DataFrame({'thua (trung vị)': X[loss][cols].replace(np.inf, np.nan).median(), 'thắng (trung vị)': X[win][cols].replace(np.inf, np.nan).median(),
                         'thua (TB)': X[loss][cols].replace(np.inf, np.nan).mean(), 'thắng (TB)': X[win][cols].replace(np.inf, np.nan).mean()})
    print('\n### Bối cảnh lúc đặt lệnh: lệnh thua chắc so với lệnh thắng chắc'); print(cmp_.round(2).to_string())
    held = (T.i_exit_p - T.i_fill).values
    print('\nLệnh thua: chạm stop-loss sau mấy nến (0 = ngay nến khớp):', pd.Series(np.minimum(held[loss], 5)).value_counts(normalize=True).sort_index().round(2).to_dict())
    print(f'Lệnh thua từng lời ≥ 1R trước khi chạm stop-loss: {(T.mfe[loss] >= S).mean():.1%}; trung vị từng lời {np.median(T.mfe[loss]):.2f} điểm')

    # ---- từng bài học, hai kịch bản, hai nửa thời gian
    rows = []
    a = T.sess.values <= mid
    wp, wo = (T.res_p.values == 1), (T.res_o.values == 1)
    for name, f in LESSONS:
        m = f(X).fillna(False).values
        if m.sum() < 20:
            continue
        rows.append(dict(bai_hoc=name, n=m.sum(), wr_lo=wp[m].mean(), wr_hi=wo[m].mean(), R_lo=T.R_p[m].mean(), R_hi=T.R_o[m].mean(),
                         con_lai_lo=wp[~m].mean(), con_lai_hi=wo[~m].mean(),
                         n1=(m & a).sum(), lo1=wp[m & a].mean() if (m & a).any() else np.nan, n2=(m & ~a).sum(), lo2=wp[m & ~a].mean() if (m & ~a).any() else np.nan))
    L = pd.DataFrame(rows)
    print(f'\n### Từng bài học (nền: xấu {wp.mean():.1%} .. tốt {wo.mean():.1%})'); print(L.round(3).to_string(index=False))

    t = pd.to_datetime(D.t[T.i_fill.values], unit='s')
    O = pd.DataFrame(dict(ngay_phien=D.s_date[T.sess.values], gio_khop_utc=t.strftime('%Y-%m-%d %H:%M'), gio_khop_vn=(t + pd.Timedelta(hours=7)).strftime('%m-%d %H:%M'),
                          phia=np.where(T.side.values > 0, 'buy', 'sell'), muc_bi_pha=T.level.values, gia_dat=T.E.values, gia_khop=T.fill.values,
                          stop_loss=T.E.values - T.side.values * S, dich=T.E.values + T.side.values * 2 * S,
                          ket_qua=np.where(~sure, 'M1 không phân xử được', np.where(T.res_p.values == 1, 'thắng', np.where(T.res_p.values == 2, 'thua', 'hết giờ'))),
                          so_nen_giu=held, tung_loi_diem=T.mfe.round(2).values))
    for c in cols:
        O[c] = X[c].replace(np.inf, np.nan).round(2).values
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    p = os.path.join(HERE, 'out', f'so_pha_K{K}.csv'); O.to_csv(p, index=False, encoding='utf-8-sig'); print(f'\nsổ lệnh -> {p}')
