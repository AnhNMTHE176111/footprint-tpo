# -*- coding: utf-8 -*-
"""Bối cảnh của một lệnh scalping tại lúc ĐÓNG nến tín hiệu (chỉ dùng nến M1 ≤ i).

    B = feat.bars(D)                 # mảng thô theo nến M1 (không phụ thuộc phía lệnh), lưu đệm ngoài repo
    X = feat.signed(B, i_sig, side)  # DataFrame biến "nhìn theo hướng lệnh": dấu + = thuận lệnh, − = ngược lệnh

Mọi biến khoảng cách tính bằng ĐIỂM NQ trừ khi ghi khác. Buy và sell gộp chung được vì đã đổi dấu theo phía lệnh.
"""
import os, sys
import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, ctx, fp   # noqa: E402

RET_K = (1, 2, 3, 5, 10, 15, 30, 60)
EXT_K = (5, 15, 60)
LEVELS = ('pv_val', 'pv_poc', 'pv_vah', 'pv2_val', 'pv2_poc', 'pv2_vah', 'wk_val', 'wk_poc', 'wk_vah',
          'p_lo', 'p_hi', 'p_c', 'on_lo', 'on_hi', 'ib_lo', 'ib_hi', 'rth_o', 'sess_o', 'vwap', 'wvwap',
          'd_val', 'd_poc', 'd_vah', 'sess_hi', 'sess_lo')
TRENDS = ((5, 5), (15, 5), (60, 5), (240, 5))


@njit(cache=True)
def _runs(c, sess):
    """Số nến liên tiếp đóng cửa tăng (dương) / giảm (âm) tính tới nến i, trong cùng phiên."""
    n = len(c)
    out = np.zeros(n)
    for i in range(1, n):
        if sess[i] != sess[i - 1]:
            continue
        if c[i] > c[i - 1]:
            out[i] = out[i - 1] + 1 if out[i - 1] > 0 else 1
        elif c[i] < c[i - 1]:
            out[i] = out[i - 1] - 1 if out[i - 1] < 0 else -1
    return out


@njit(cache=True)
def _near_levels(c, L):
    """Khoảng cách (điểm, ≥ 0) từ giá đóng tới mức gần nhất phía TRÊN và phía DƯỚI; NaN nếu không có.
    L: ma trận (số mức × n), ô NaN bị bỏ qua. Mức trùng đúng giá đóng tính cho cả hai phía (0)."""
    k, n = L.shape
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    for i in range(n):
        for q in range(k):
            v = L[q, i]
            if np.isnan(v):
                continue
            d = v - c[i]
            if d >= 0 and not (up[i] <= d):
                up[i] = d
            if d <= 0 and not (dn[i] <= -d):
                dn[i] = -d
    return up, dn


def bars(D, C=None):
    """Mảng thô theo nến M1. -> dict."""
    if C is None:
        C = ctx.load(D.sym)
    o, h, l, c = D.o, D.h, D.l, D.c
    v, dl = D.v.astype(float), D.delta.astype(float)
    n = D.n
    S = pd.Series
    rng = h - l
    B = dict(rng=rng, body=c - o, uw=h - np.maximum(o, c), lw=np.minimum(o, c) - l,
             clv=np.where(rng > 0, (c - l) / np.where(rng > 0, rng, 1), 0.5))
    for k in (5, 20, 60):
        B[f'ar{k}'] = S(rng).rolling(k, min_periods=k).mean().values
    same = lambda k: np.r_[np.zeros(k, bool), D.sess[k:] == D.sess[:-k]]
    for k in RET_K:
        B[f'ret{k}'] = np.where(same(k), c - np.r_[np.full(k, np.nan), c[:-k]], np.nan)
    for k in EXT_K:
        B[f'hi{k}'] = S(h).rolling(k, min_periods=k).max().values - c          # ≥ 0: đỉnh k nến cách giá đóng bao xa
        B[f'lo{k}'] = c - S(l).rolling(k, min_periods=k).min().values          # ≥ 0
    vm = S(v).rolling(20, min_periods=20).mean().shift(1).values
    B['v_rel'] = v / np.where(vm > 0, vm, np.nan)
    for k in (1, 3, 5, 15):
        sv = S(v).rolling(k, min_periods=k).sum().values
        B[f'd{k}'] = S(dl).rolling(k, min_periods=k).sum().values / np.where(sv > 0, sv, np.nan)
    B['run'] = _runs(c, D.sess)
    # footprint M1 gộp hàng theo engine/fp (NQ: 8 tick = 2 điểm một hàng)
    F = fp.features(fp.build(D, 1))
    for k in ('nrows', 'poc_pos', 'nB', 'nS', 'stkB', 'stkS', 'top_bid', 'top_ask', 'bot_bid', 'bot_ask',
              'bidBot2', 'askTop2', 'mean_bid_row', 'mean_ask_row'):
        B['fp_' + k] = np.asarray(F[k], float)
    # mức giá thấp nhất / cao nhất của nến ở đúng từng tick
    p0, p1 = D.lv_ptr[:-1], D.lv_ptr[1:] - 1
    ok = p1 >= p0
    for nm, src in (('bid', D.lv_bid), ('ask', D.lv_ask)):
        B[f'lo_{nm}'] = np.where(ok, src[np.minimum(p0, len(src) - 1)], np.nan).astype(float)
        B[f'hi_{nm}'] = np.where(ok, src[np.maximum(p1, 0)], np.nan).astype(float)
    # bối cảnh
    B['mod_ny'] = C['mod_ny'].astype(float)
    B['vw_z'] = C['vw_z'].astype(float)
    B['vw_slope30'] = C['vw_slope30'].astype(float)
    B['atr60'] = C['atr60'].astype(float)
    for m, sz in TRENDS:
        B[f'tr_{m}'] = C[f's{m}_{sz}_trend'].astype(float)
        B[f'swpos_{m}'] = C[f's{m}_{sz}_sw_pos'].astype(float)
    w = np.maximum(C['sess_hi'] - C['sess_lo'], D.tick)
    B['sesspos'] = (c - C['sess_lo']) / w
    B['sess_w'] = w
    L = np.vstack([C[k].astype(float) for k in LEVELS])
    B['lvl_up'], B['lvl_dn'] = _near_levels(c, L)
    for step in (25.0, 100.0):
        B[f'rn{int(step)}_up'] = np.ceil(c / step) * step - c
        B[f'rn{int(step)}_dn'] = c - np.floor(c / step) * step
    B['c'] = c
    return B


def signed(B, i_sig, side):
    """Biến tại nến tín hiệu, đổi dấu theo phía lệnh. -> DataFrame (một dòng mỗi lệnh)."""
    i = np.asarray(i_sig, np.int64)
    sd = np.asarray(side, float)
    buy = sd > 0
    g = lambda k: B[k][i]
    X = pd.DataFrame(index=np.arange(len(i)))
    X['rng'] = g('rng'); X['ar5'] = g('ar5'); X['ar20'] = g('ar20'); X['ar60'] = g('ar60')
    X['vol_exp'] = g('ar5') / g('ar60')                       # > 1: biên độ đang nở ra
    X['body'] = sd * g('body')                                # > 0: nến tín hiệu đóng thuận lệnh
    X['clv'] = np.where(buy, g('clv'), 1 - g('clv'))          # 1: đóng sát cực trị thuận lệnh
    X['wick_for'] = np.where(buy, g('lw'), g('uw'))           # râu phía sau lệnh (giá bị từ chối, ủng hộ lệnh)
    X['wick_ag'] = np.where(buy, g('uw'), g('lw'))            # râu phía trước lệnh (cản lệnh)
    for k in RET_K:
        X[f'ret{k}'] = sd * g(f'ret{k}')                      # > 0: giá vừa chạy THUẬN lệnh k nến (đuổi theo giá)
    for k in EXT_K:
        X[f'ahead{k}'] = np.where(buy, g(f'hi{k}'), g(f'lo{k}'))   # tới cực trị k nến ở phía TRƯỚC lệnh
        X[f'behind{k}'] = np.where(buy, g(f'lo{k}'), g(f'hi{k}'))  # tới cực trị k nến ở phía SAU lệnh
    X['v_rel'] = g('v_rel')
    for k in (1, 3, 5, 15):
        X[f'd{k}'] = sd * g(f'd{k}')                          # delta / khối lượng, thuận lệnh là dương
    X['run'] = sd * g('run')
    X['fp_nrows'] = g('fp_nrows')
    X['fp_poc'] = np.where(buy, g('fp_poc_pos'), 1 - g('fp_poc_pos'))      # 1: POC nằm ở đầu thuận lệnh
    X['imb_for'] = np.where(buy, g('fp_nB'), g('fp_nS'))
    X['imb_ag'] = np.where(buy, g('fp_nS'), g('fp_nB'))
    X['stk_for'] = np.where(buy, g('fp_stkB'), g('fp_stkS'))
    X['stk_ag'] = np.where(buy, g('fp_stkS'), g('fp_stkB'))
    mb = np.maximum(g('fp_mean_bid_row'), 1e-9); ma = np.maximum(g('fp_mean_ask_row'), 1e-9)
    # buy: Bid dày ở 2 hàng đáy (sell chủ động dồn vào đáy mà giá không xuống thêm); sell: Ask dày ở 2 hàng đỉnh
    X['abs_behind'] = np.where(buy, g('fp_bidBot2') / (2 * mb), g('fp_askTop2') / (2 * ma))
    X['abs_ahead'] = np.where(buy, g('fp_askTop2') / (2 * ma), g('fp_bidBot2') / (2 * mb))
    X['ext_hit'] = np.where(buy, g('lo_bid'), g('hi_ask'))    # khối lượng chủ động đánh vào đúng tick cực trị phía sau
    X['ext_back'] = np.where(buy, g('lo_ask'), g('hi_bid'))   # khối lượng phía kia tại tick đó (0 = hết người đánh tiếp)
    X['mod_ny'] = g('mod_ny')
    X['vwz'] = sd * g('vw_z')                                 # < 0: buy dưới VWAP / sell trên VWAP
    X['vwslope'] = sd * g('vw_slope30')
    X['atr60'] = g('atr60')
    for m, _ in TRENDS:
        X[f'tr_{m}'] = sd * g(f'tr_{m}')                      # +1: thuận xu hướng cấu trúc khung m phút
        X[f'swpos_{m}'] = np.where(buy, g(f'swpos_{m}'), 1 - g(f'swpos_{m}'))
    X['sesspos'] = np.where(buy, g('sesspos'), 1 - g('sesspos'))           # 1: đang ở sát cực trị phiên phía trước lệnh
    X['sess_w'] = g('sess_w')
    X['lvl_ahead'] = np.where(buy, g('lvl_up'), g('lvl_dn'))  # mức giá gần nhất phía trước lệnh (cản đường tới đích)
    X['lvl_behind'] = np.where(buy, g('lvl_dn'), g('lvl_up'))
    for s in (25, 100):
        X[f'rn{s}_ahead'] = np.where(buy, g(f'rn{s}_up'), g(f'rn{s}_dn'))
        X[f'rn{s}_behind'] = np.where(buy, g(f'rn{s}_dn'), g(f'rn{s}_up'))
    return X


def cache_path(sym):
    return os.path.join(data.out_dir(sym), 'scalp_bars.npz')


def load(D, rebuild=False):
    """bars(D) có lưu đệm ngoài repo."""
    p = cache_path(D.sym)
    if os.path.exists(p) and not rebuild:
        z = np.load(p)
        return {k: z[k] for k in z.files}
    B = bars(D)
    np.savez(p, **B)
    return B
