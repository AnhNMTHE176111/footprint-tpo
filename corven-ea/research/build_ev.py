# -*- coding: utf-8 -*-
"""Bảng lệnh tổng: mỗi tín hiệu kích hoạt (engine/trig.py) × bối cảnh (engine/ctx.py) × kết quả chấm (engine/bt.py).

    python build_ev.py GC NQ     -> %TEMP%/corven_ea/<SYM>/ev.pkl

Mọi cột bối cảnh đều "nhìn theo hướng lệnh": dấu + = thuận hướng lệnh, dấu − = ngược hướng lệnh,
nên buy và sell gộp chung một bảng được.
Bảng chứa mọi giai đoạn; cột `split` (DEV / VALID / LOCK) để lọc — phân tích chỉ được đọc DEV cho tới bước cuối.
"""
import os, sys, time, warnings
import numpy as np
import pandas as pd

warnings.simplefilter('ignore', pd.errors.PerformanceWarning)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, trig, bt, ctx   # noqa: E402

PAIRS = ctx.PAIRS
LEVELS = ('pv_val', 'pv_poc', 'pv_vah', 'pv2_val', 'pv2_poc', 'pv2_vah', 'wk_val', 'wk_poc', 'wk_vah',
          'p_lo', 'p_hi', 'p_c', 'on_lo', 'on_hi', 'ib_lo', 'ib_hi', 'rth_o', 'sess_o',
          'vwap', 'vw_m1', 'vw_p1', 'vw_m2', 'vw_p2', 'wvwap', 'd_val', 'd_poc', 'd_vah')


def build(sym, k_ctrl=20):
    D = data.load(sym)
    T = trig.load(sym)
    T = T[T.i_sig >= 0].reset_index(drop=True)
    C = ctx.load(sym)
    i = T.i_sig.values.astype(np.int64)
    sd = T.side.values.astype(np.int64)
    ext = T.ext.values.astype(float)
    U = C['U'][i]
    c = D.c[i]
    E = pd.DataFrame(dict(kind=T.kind.values, tf=T.tf.values, side=sd, i_sig=i, ext=ext, sess=D.sess[i],
                          date=D.s_date[D.sess[i]], t=D.t[i], c=c, U=U))
    sp = np.full(len(T), '', object)
    for name in data.SPLITS[sym]:
        sp[data.split_mask(D, name)[i]] = name
    E['split'] = sp
    # cột riêng của từng loại tín hiệu
    for col in T.columns:
        if col not in E:
            E['x_' + col] = T[col].values

    # ---- chấm lệnh: stop = ext − side × SL_BUF
    sl = ext - sd * data.SL_BUF[sym]
    for rr, nm in ((2.0, 'R2'), (1.5, 'R15'), (1.0, 'R1'), (3.0, 'R3')):
        r = bt.run(D, i, sd, sl, rr=rr)
        E[nm] = r['R']; E['x' + nm[1:]] = r['exit']
        if rr == 2.0:
            E['held'] = r['held']; E['entry'] = r['entry']; E['i_exit'] = r['i_exit']; E['sl_dist'] = r['sl_dist']
    r = bt.run(D, i, sd, sl, rr=20.0)                 # đích rất xa: mfe = quãng chạy thuận lớn nhất trước khi chạm stop
    E['mfe'] = r['mfe']; E['mae'] = r['mae']
    # Đối chứng: cùng phiên, cùng phía, cùng khoảng stop, vào ngẫu nhiên trong 60 phút SAU tín hiệu.
    # (Đối chứng TRƯỚC tín hiệu bị lệch: nó "biết" giá sắp đi tới chỗ sinh tín hiệu — agent B đo: TRAP M5 đối chứng
    #  trước −0,65R, sau −0,08R. Nên chỉ dùng phía sau.)
    ct = bt.controls(D, pd.DataFrame(dict(i_sig=i, side=sd, sl=sl)), k=2 * k_ctrl, seed=1, full=True)
    cR = ct['R'].copy(); cR[ct['i_sig'] <= i[:, None]] = np.nan
    nok = (~np.isnan(cR)).sum(1)
    with np.errstate(invalid='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        E['cR2'] = np.nanmean(cR, axis=1)
    E['cHit'] = np.where(nok > 0, ((ct['exit'] == 1) & ~np.isnan(cR)).sum(1) / np.maximum(nok, 1), np.nan)
    E['cN'] = nok
    # bản không giới hạn phiên (giữ lệnh qua phiên, tối đa 5 ngày) — cho tín hiệu khung lớn như Setup 7 trên M15
    r = bt.run(D, i, sd, sl, rr=2.0, max_bars=7000, flat_eos=False)
    E['R2L'] = r['R']; E['x2L'] = r['exit']
    r = bt.run(D, i, sd, sl, rr=1.5, max_bars=7000, flat_eos=False)
    E['R15L'] = r['R']; E['x15L'] = r['exit']
    E['slU'] = E['sl_dist'] / U
    E['atrU'] = C['atr60'][i] / U

    # ---- thiên hướng (bias) theo cấu trúc, và vùng Order Block phía sau lệnh
    for m, sz in PAIRS:
        p = f's{m}_{sz}_'
        E[f'tr_{m}_{sz}'] = sd * C[p + 'trend'][i]
        E[f'brk_{m}_{sz}'] = sd * C[p + 'brk_kind'][i]
        E[f'brkage_{m}_{sz}'] = C[p + 'brk_age'][i]
        E[f'swpos_{m}_{sz}'] = np.where(sd > 0, C[p + 'sw_pos'][i], 1 - C[p + 'sw_pos'][i])   # 0 = sát đáy cấu trúc (buy)
        lo = np.where(sd > 0, C[p + 'obD_lo'][i], C[p + 'obS_lo'][i])
        hi = np.where(sd > 0, C[p + 'obD_hi'][i], C[p + 'obS_hi'][i])
        near = np.where(sd > 0, hi, lo)        # mép gần của vùng
        far = np.where(sd > 0, lo, hi)
        w = np.abs(near - far) + D.tick
        depth = sd * (near - ext) / w          # ≥ 0: cực trị đã chạm vào vùng; > 1: râu xuyên qua vùng
        E[f'ob_{m}_{sz}'] = (depth >= 0).astype(np.int8)          # NaN (không có vùng) -> 0
        E[f'obdepth_{m}_{sz}'] = depth
        E[f'obtouch_{m}_{sz}'] = np.where(sd > 0, C[p + 'obD_touch'][i], C[p + 'obS_touch'][i])
        E[f'obage_{m}_{sz}'] = np.where(sd > 0, C[p + 'obD_age'][i], C[p + 'obS_age'][i])
        E[f'obkind_{m}_{sz}'] = np.where(sd > 0, C[p + 'obD_kind'][i], C[p + 'obS_kind'][i])
        E[f'obwU_{m}_{sz}'] = w / U
        # vùng ngược hướng ở phía trước (cản đường tới đích): khoảng cách theo số lần khoảng stop
        olo = np.where(sd > 0, C[p + 'obS_lo'][i], C[p + 'obD_hi'][i])
        E[f'oppR_{m}_{sz}'] = sd * (olo - c) / E['sl_dist'].values

    # ---- mức giá: quét qua rồi lấy lại (sw_), nằm sát (nr_), khoảng cách từ giá vào theo hướng lệnh (d_)
    lv = {k: C[k][i] for k in LEVELS if k in C}
    sig = C['vw_sig'][i]
    lv['vw_m1'] = C['vwap'][i] - sig; lv['vw_p1'] = C['vwap'][i] + sig
    lv['vw_m2'] = C['vwap'][i] - 2 * sig; lv['vw_p2'] = C['vwap'][i] + 2 * sig
    for k, L in lv.items():
        E['sw_' + k] = ((sd * (L - ext) > 0) & (sd * (c - L) >= 0)).astype(np.int8)    # buy: ext < L ≤ c
        E['nr_' + k] = (np.abs(ext - L) <= 0.1 * U).astype(np.int8)
        E['d_' + k] = sd * (L - c) / U                                                    # > 0: mức nằm phía trước lệnh
    E['vwz'] = sd * C['vw_z'][i]              # < 0: buy dưới VWAP / sell trên VWAP (ngược về trung bình)
    E['wvwz'] = sd * C['wvw_z'][i]
    E['vwslope'] = sd * C['vw_slope30'][i]
    E['vashift'] = sd * C['va_shift'][i]
    E['vaovl'] = C['va_ovl'][i]
    mid = (C['pv_vah'][i] + C['pv_val'][i]) / 2; half = (C['pv_vah'][i] - C['pv_val'][i]) / 2 + D.tick
    E['pva_pos'] = sd * (c - mid) / half       # > 1: giá đã ra ngoài VA phiên trước về phía thuận hướng lệnh; < −1: ngoài VA phía ngược
    E['open_pva'] = sd * (C['sess_o'][i] - mid) / half
    E['sesspos'] = np.where(sd > 0, (c - C['sess_lo'][i]), (C['sess_hi'][i] - c)) / np.maximum(C['sess_hi'][i] - C['sess_lo'][i], D.tick)
    E['mod_ny'] = C['mod_ny'][i]; E['dow'] = C['dow'][i]; E['rth_min'] = C['rth_min'][i]; E['since_open'] = C['since_open'][i]
    # lợi suất gần đây theo hướng lệnh (đơn vị U)
    for k in (15, 60, 240):
        j = np.maximum(i - k, 0)
        E[f'ret{k}'] = np.where(D.sess[j] == D.sess[i], sd * (c - D.c[j]) / U, np.nan)
    return D, E.copy()


def path(sym):
    return os.path.join(data.out_dir(sym), 'ev.pkl')


def load(sym, split='DEV'):
    E = pd.read_pickle(path(sym))
    return E if split is None else E[E.split == split].reset_index(drop=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for sym in sys.argv[1:] or ['GC', 'NQ']:
        t0 = time.time()
        D, E = build(sym)
        E.to_pickle(path(sym))
        print(f'{sym}: {len(E)} dòng × {E.shape[1]} cột, {time.time() - t0:.0f}s -> {path(sym)}')
        print(E.split.value_counts().to_string())
