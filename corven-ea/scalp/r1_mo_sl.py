# -*- coding: utf-8 -*-
"""Vòng 1 — mổ từng lệnh chạm stop của bản scalping stop hẹp (chỉ NQ, chỉ giai đoạn học).

Bản gốc: 6 loại tín hiệu của engine/trig.py, vào market ở giá mở nến kế, stop S điểm, đích 2S, một vị thế một lúc.
Mỗi lệnh thua được ghi một dòng vào out/so_sl_v0.csv: bối cảnh lúc vào + chuyện gì xảy ra sau khi chạm stop + nhãn nguyên nhân.

    python r1_mo_sl.py [S=3.0]
"""
import os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, trig, sim, feat   # noqa: E402

pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 60)
AFTER = 15            # số nến M1 sau khi chạm stop dùng để xem "sau đó giá đi đâu"
COST = 0.5

# Các "bài học" một trader sẽ rút ra khi xem lại lệnh thua: (tên, hàm lọc trên bảng bối cảnh) — True = lệnh dính lỗi đó.
LESSONS = (
    ('ngược xu hướng M15', lambda X: X.tr_15 < 0),
    ('thuận xu hướng M15', lambda X: X.tr_15 > 0),
    ('ngược xu hướng H1', lambda X: X.tr_60 < 0),
    ('thuận xu hướng H1', lambda X: X.tr_60 > 0),
    ('thuận cả M5 + M15 + H1', lambda X: (X.tr_5 > 0) & (X.tr_15 > 0) & (X.tr_60 > 0)),
    ('đuổi giá: 3 phút vừa chạy thuận ≥ 10 điểm', lambda X: X.ret3 >= 10),
    ('bắt dao rơi: 3 phút vừa chạy ngược ≥ 10 điểm', lambda X: X.ret3 <= -10),
    ('stop nhỏ hơn nhiễu: nến M1 gần đây ≥ 12 điểm', lambda X: X.ar5 >= 12),
    ('thị trường yên: nến M1 gần đây ≤ 5 điểm', lambda X: X.ar5 <= 5),
    ('có cản trong tầm đích (≤ 6 điểm phía trước)', lambda X: X.lvl_ahead <= 6),
    ('không có cản trong 15 điểm phía trước', lambda X: ~(X.lvl_ahead <= 15)),
    ('có mức đỡ sát lưng (≤ 3 điểm phía sau)', lambda X: X.lvl_behind <= 3),
    ('nến tín hiệu đóng yếu (1/3 phía ngược lệnh)', lambda X: X.clv <= 0.33),
    ('nến tín hiệu đóng mạnh (sát cực trị thuận lệnh)', lambda X: X.clv >= 0.8),
    ('delta nến tín hiệu ngược lệnh', lambda X: X.d1 <= -0.15),
    ('delta nến tín hiệu thuận lệnh', lambda X: X.d1 >= 0.15),
    ('delta 5 nến thuận lệnh', lambda X: X.d5 >= 0.08),
    ('có hấp thụ sau lưng (2 hàng cực trị dày ≥ 2 lần)', lambda X: X.abs_behind >= 2),
    ('volume nến tín hiệu thấp (≤ 0,6 lần)', lambda X: X.v_rel <= 0.6),
    ('volume nến tín hiệu cao (≥ 2 lần)', lambda X: X.v_rel >= 2),
    ('vào sát đỉnh / đáy phiên phía trước', lambda X: X.sesspos >= 0.95),
    ('ngược về VWAP (cách ≥ 1,5σ)', lambda X: X.vwz <= -1.5),
    ('đuổi xa VWAP (≥ 1,5σ)', lambda X: X.vwz >= 1.5),
    ('sau ≥ 4 nến liền cùng chiều lệnh', lambda X: X.run >= 4),
    ('sau ≥ 4 nến liền ngược chiều lệnh', lambda X: X.run <= -4),
    ('giờ Á 18:00–03:00 New York', lambda X: (X.mod_ny >= 1080) | (X.mod_ny < 180)),
    ('giờ Âu 03:00–09:30 New York', lambda X: (X.mod_ny >= 180) & (X.mod_ny < 570)),
    ('30 phút đầu phiên Mỹ', lambda X: (X.mod_ny >= 570) & (X.mod_ny < 600)),
    ('Mỹ 10:00–11:30', lambda X: (X.mod_ny >= 600) & (X.mod_ny < 690)),
    ('Mỹ 11:30–16:00', lambda X: (X.mod_ny >= 690) & (X.mod_ny < 960)),
)


def post_mortem(D, T):
    """Chuyện gì xảy ra trong AFTER nến sau nến thoát. -> DataFrame: held, tp_after, t_tp, adv_after (điểm), nhãn."""
    n = len(T)
    held = (T.i_exit_p - T.i_fill).values
    tp_after = np.zeros(n, bool); t_tp = np.full(n, -1); adv = np.zeros(n); adv_b4 = np.zeros(n)
    for q, (jx, sd, f, s) in enumerate(zip(T.i_exit_p.values, T.side.values, T.fill.values, T.s.values)):
        S, Tp = f - sd * s, f + sd * 2 * s
        a, b = jx + 1, min(jx + AFTER, D.n - 1)
        while b >= a and D.sess[b] != D.sess[jx]:
            b -= 1
        if b < a:
            continue
        fav = D.h[a:b + 1] if sd > 0 else D.l[a:b + 1]
        av = D.l[a:b + 1] if sd > 0 else D.h[a:b + 1]
        hit = np.flatnonzero(sd * (fav - Tp) >= 0)
        beyond = np.maximum.accumulate(sd * (S - av))            # giá đã đi quá stop bao nhiêu điểm
        adv[q] = max(beyond.max(), 0.0)
        if len(hit):
            tp_after[q] = True; t_tp[q] = hit[0] + 1
            adv_b4[q] = max(beyond[hit[0]], 0.0)
    lab = np.where(tp_after & (adv_b4 <= T.s.values), 'quét stop rồi đi tới đích cũ',
                   np.where(tp_after, 'đi ngược sâu rồi mới quay lại đích cũ',
                            np.where(adv >= 2 * T.s.values, 'sai hướng', 'đi ngang quanh stop')))
    return pd.DataFrame(dict(held=held, tp_after=tp_after, t_tp=t_tp, adv_after=adv, nhan=lab), index=T.index)


def dedup(T):
    """Một vị thế một lúc: bỏ tín hiệu ra khi lệnh trước (theo kịch bản xấu) chưa đóng. -> mặt nạ giữ."""
    keep = np.zeros(len(T), bool)
    last = -1
    for q in np.argsort(T.i_sig.values, kind='stable'):
        if T.res_p.values[q] == 0:
            continue
        if T.i_sig.values[q] >= last:
            keep[q] = True
            last = T.i_exit_p.values[q]
    return keep


def wr(T):
    r = sim.summary(T)
    return r.get('wr_sure', np.nan), r['n']


def lesson_table(T, X, half=None):
    rows = []
    for name, f in LESSONS:
        m = f(X).fillna(False).values
        if half is not None:
            m = m & half
        a, na = wr(T[m]); b, nb = wr(T[~m] if half is None else T[~m & half])
        rows.append(dict(bai_hoc=name, n_dinh=na, wr_dinh=a, n_khong=nb, wr_khong=b, lech=a - b))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    s = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    D = data.load('NQ'); B = feat.load(D)
    dev = data.split_mask(D, 'DEV')
    G = trig.load('NQ'); G = G[(G.i_sig >= 0)]
    G = G[dev[G.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    i, sd = G.i_sig.values.astype(np.int64), G.side.values.astype(np.int64)
    T = sim.run2(D, i, sd, s, cost=COST)
    X = feat.signed(B, i, sd)
    k = dedup(T)
    G, T, X = G[k].reset_index(drop=True), T[k].reset_index(drop=True), X[k].reset_index(drop=True)
    days = len(np.unique(D.sess[T.i_sig.values]))
    be = (1 + COST / s) / 3
    print(f'===== Bản gốc: 6 loại tín hiệu, market, stop {s} điểm, đích {2 * s} điểm, phí {COST} điểm; hoà vốn cần thắng {be:.1%}')
    print(f'giai đoạn học {D.s_date[D.sess[T.i_sig.values[0]]]} → {D.s_date[D.sess[T.i_sig.values[-1]]]}, {days} phiên')
    r = sim.summary(T, 'tất cả', days=days)
    print(pd.DataFrame([r] + [sim.summary(T[(G.kind == a).values & (G.tf == b).values], f'{a} M{b}') for (a, b), _ in G.groupby(['kind', 'tf'])]).round(3).to_string(index=False))

    # ---- sổ lệnh thua
    sure = T.sure.values
    loss = sure & (T.res_p.values == 2)
    win = sure & (T.res_p.values == 1)
    P = post_mortem(D, T)
    print(f'\n===== {loss.sum()} lệnh chạm stop chắc chắn ({win.sum()} lệnh thắng chắc chắn, {(~sure).sum()} lệnh M1 không phân xử được)')
    print('Bao lâu thì chạm stop (số nến M1 kể từ nến vào lệnh; 0 = ngay trong phút vào lệnh):')
    print(pd.Series(np.minimum(P.held[loss], 5)).value_counts(normalize=True).sort_index().round(3).to_string())
    print(f'Đã từng lời bao nhiêu trước khi chạm stop (trung vị / 75 % / 90 %): '
          f'{np.percentile(T.mfe[loss], [50, 75, 90]).round(2)} điểm; từng lời ≥ 1R: {(T.mfe[loss] >= s).mean():.1%}')
    print(f'\nSau khi chạm stop, trong {AFTER} phút:')
    print(P.nhan[loss].value_counts(normalize=True).round(3).to_string())

    # đối chứng: vào ngẫu nhiên cùng số lượng trong giai đoạn học
    rng = np.random.default_rng(3)
    ri = rng.choice(np.flatnonzero(dev)[:-2], 40000); rs = rng.choice(np.array([-1, 1]), len(ri))
    RT = sim.run2(D, ri, rs, s, cost=COST); RT = RT[RT.res_p > 0].reset_index(drop=True)
    RP = post_mortem(D, RT); rl = RT.sure.values & (RT.res_p.values == 2)
    print(f'\nĐối chứng — vào ngẫu nhiên ({len(RT)} lệnh): thắng (chắc chắn) {wr(RT)[0]:.1%}; lệnh thua:')
    print(f'  chạm stop ngay trong phút vào lệnh {(RP.held[rl] == 0).mean():.1%}; từng lời ≥ 1R {(RT.mfe[rl] >= s).mean():.1%}')
    print(RP.nhan[rl].value_counts(normalize=True).round(3).to_string())

    # ---- từng bài học: lệnh dính lỗi đó thắng bao nhiêu so với lệnh không dính
    ses = D.sess[T.i_sig.values]; mid = np.median(np.unique(ses))
    h1, h2 = ses <= mid, ses > mid
    L = lesson_table(T, X); L1 = lesson_table(T, X, h1); L2 = lesson_table(T, X, h2)
    L['wr_nua_dau'] = L1.wr_dinh; L['wr_nua_sau'] = L2.wr_dinh
    RX = feat.signed(B, RT.i_sig.values, RT.side.values)
    L['wr_ngau_nhien'] = lesson_table(RT, RX).wr_dinh
    print(f'\n===== Từng bài học (tỉ lệ thắng trong phần chắc chắn; nền {wr(T)[0]:.1%}; hoà vốn {be:.1%})')
    print(L.round(3).to_string(index=False))
    good = L[(L1.wr_dinh >= be) & (L1.n_dinh >= 100)]
    print(f'\nBài học đạt hoà vốn ở NỬA ĐẦU giai đoạn học (≥ 100 lệnh): {len(good)}')
    if len(good):
        print(good[['bai_hoc', 'n_dinh', 'wr_nua_dau', 'wr_nua_sau', 'wr_ngau_nhien']].round(3).to_string(index=False))

    # ---- ghi sổ
    t = pd.to_datetime(D.t[T.i_fill.values], unit='s')
    O = pd.DataFrame(dict(
        ngay_phien=D.s_date[D.sess[T.i_sig.values]], gio_vao_utc=t.strftime('%Y-%m-%d %H:%M'),
        gio_vao_vn=(t + pd.Timedelta(hours=7)).strftime('%m-%d %H:%M'),
        tin_hieu=G.kind.values, khung=G.tf.values, phia=np.where(T.side.values > 0, 'buy', 'sell'),
        gia_vao=T.fill.values, stop=T.fill.values - T.side.values * s, dich=T.fill.values + T.side.values * 2 * s,
        ket_qua=np.where(~sure, 'M1 không phân xử được', np.where(T.res_p.values == 1, 'thắng', np.where(T.res_p.values == 2, 'thua', 'hết giờ'))),
        so_nen_giu=P.held.values, tung_loi_diem=T.mfe.round(2).values, sau_stop=np.where(loss, P.nhan.values, ''),
        qua_stop_them_diem=np.where(loss, P.adv_after.round(2).values, np.nan),
        phut_toi_dich_cu=np.where(loss & P.tp_after.values, P.t_tp.values, np.nan)))
    for c in ('tr_5', 'tr_15', 'tr_60', 'ret3', 'ret15', 'ar5', 'clv', 'd1', 'd5', 'v_rel', 'abs_behind', 'lvl_ahead', 'lvl_behind',
              'vwz', 'sesspos', 'run'):
        O[c] = X[c].round(2).values
    for name, f in LESSONS[:25]:
        pass
    err = np.zeros(len(O), object)
    flags = [(nm, f(X).fillna(False).values) for nm, f in LESSONS if nm.split(':')[0] in (
        'ngược xu hướng M15', 'ngược xu hướng H1', 'đuổi giá', 'bắt dao rơi', 'stop nhỏ hơn nhiễu',
        'có cản trong tầm đích (≤ 6 điểm phía trước)', 'nến tín hiệu đóng yếu (1/3 phía ngược lệnh)', 'delta nến tín hiệu ngược lệnh',
        'volume nến tín hiệu thấp (≤ 0,6 lần)', '30 phút đầu phiên Mỹ')]
    O['loi_nghi_ngo'] = ['; '.join(nm.split(':')[0].split(' (')[0] for nm, m in flags if m[q]) for q in range(len(O))]
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    p = os.path.join(HERE, 'out', f'so_sl_v0_s{s:g}.csv')
    O[loss].to_csv(p, index=False, encoding='utf-8-sig')
    print(f'\nsổ {loss.sum()} lệnh thua -> {p}')
