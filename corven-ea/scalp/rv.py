# -*- coding: utf-8 -*-
"""Khung đo dùng chung cho 10 vòng review (r18_review.py). CHỈ giai đoạn học (tới 16/10/2026) — không đụng giai đoạn 2.
Mặc định đo trên BẢN 2 (mọi setup, chưa áp luật "rõ ràng") vì đó là bản được đem ra review; ban=3 để đo bản 3.

    B = rv.base()                      # dữ liệu + mảng dùng chung
    E = rv.cands(B)                    # mọi ứng viên theo từng nến setup (chưa gộp); tham số = các cửa chặn của v2
    S = rv.sig(B, E)                   # gộp theo nến xác nhận + bối cảnh (rv.ctx) + hai phép lọc chung
    T = rv.score(B, S, one=True)       # chấm; one=False = chấm độc lập từng tín hiệu (để mổ xẻ, nhiều mẫu hơn)
    rv.line(B, T, 'tên')               # một dòng: lệnh/ngày, thắng, hoà vốn, R, hai nửa, khoảng tin cậy 90 %
    rv.cut(B, T, 'biến', bins)         # tỉ lệ thắng theo từng khoảng của một biến, kèm hai nửa giai đoạn học
"""
import types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore', pd.errors.PerformanceWarning)
import trap, v2, feat
from trap import data, BUF
from r12_bien_the import boot

RISK, START, DAYS_MONTH = 25.0, 10000.0, 21


def base():
    D = data.load('NQ'); P = trap.prep(D)
    m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    madl = pd.Series(np.abs(P['dl'])).rolling(20, min_periods=20).mean().shift(1).values
    return types.SimpleNamespace(D=D, P=P, F=feat.load(D), m=m, days=len(ses), mid=np.median(ses), frames={}, madl=madl)


def cands(B, clv=v2.CLV, gmul=1, Gb=2, jb=1, K=None, drop=(), **kw):
    """Ứng viên theo từng nến setup: i_sig, sl + thông tin nến setup. kw: kill, need_delta, need_edge, j0 (xem v2._xn)."""
    K = v2.keys(B.D, B.P, B.frames, drop) if K is None else K
    return pd.concat([v2.confirm(B.P, K, clv=clv, gmul=gmul, **kw), v2.stkr(B.D, B.P, B.frames, clv=clv, Gb=Gb, j0=jb)], ignore_index=True)


def sig(B, E, s_max=v2.S_MAX, open_skip=v2.OPEN_SKIP, feats=True, ban=2):
    """Gộp ứng viên theo (nến xác nhận, phía), giữ nến setup của từng loại (cột k_<loại>, −1 nếu không có), thêm bối cảnh."""
    S = v2.merge(E)
    for q, kd in enumerate(v2.KINDS):
        g = E[E.kind == q].groupby(['i_sig', 'side']).i_key.max().rename('k_' + kd).reset_index()
        S = S.merge(g, on=['i_sig', 'side'], how='left')
        S['k_' + kd] = S['k_' + kd].fillna(-1).astype(np.int64)
    S = v2.signals(B.D, B.P, B.m, S, s_max=s_max, open_skip=open_skip, ban=ban)
    if feats:
        X = ctx(B, S)
        S = pd.concat([S, X[[c for c in X.columns if c not in S.columns]]], axis=1)
    S['nk'] = np.array([bin(int(k)).count('1') for k in S.kinds.values])
    S['old'] = S.kinds.values & ~1 != 0
    for q, kd in enumerate(v2.KINDS):
        S['is_' + kd] = (S.kinds.values >> q) & 1 == 1
    return S


def ctx(B, S):
    """Bối cảnh tại nến xác nhận (chỉ dùng nến ≤ nến xác nhận). Dấu + luôn là thuận lệnh."""
    D, P, F = B.D, B.P, B.F
    j, sd, a = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64), S.i_k0.values.astype(np.int64)
    buy = sd > 0
    o, h, l, c, dl, v, ar = P['o'], P['h'], P['l'], P['c'], P['dl'], P['v'], P['ar20']
    X = feat.signed(F, j, sd)
    Y = trap.features(D, P, S.assign(i_trap=a))[['since', 'pos30', 'opp_trap', 'n_same']]
    for k in Y.columns:
        X[k] = Y[k].values
    s0 = sd * (c[j] - S.sl.values)
    X['s0'] = s0; X['s0_rel'] = s0 / ar[j]; X['cl_n'] = j - a
    X['cf_body'] = np.abs(c[j] - o[j]) / ar[j]; X['cf_rng'] = P['rng'][j] / ar[j]
    X['cf_clv'] = np.where(buy, c[j] - l[j], h[j] - c[j]) / np.maximum(P['rng'][j], 0.25)
    X['cf_d'] = sd * dl[j] / np.maximum(v[j], 1)
    X['cf_dabs'] = np.abs(dl[j]) / np.maximum(B.madl[j], 1)
    X['cf_dot'] = np.where(buy, P['bb'][j], P['bs'][j]) > 0                 # bóng phe thắng nổ trong thân nến xác nhận
    X['cf_ctrap'] = np.where(buy, (P['tb'][j] > 0) | (P['gb'][j] > 0), (P['ts'][j] > 0) | (P['gs'][j] > 0))   # phe mình kẹt bóng ở râu nến xác nhận
    n = len(j)
    eng = np.zeros(n, bool); wk = np.zeros(n); pre = np.zeros(n)
    for q in range(n):
        x, y, g = a[q], j[q], sd[q]
        if y > x:
            eng[q] = (c[y] > h[x:y].max()) if g > 0 else (c[y] < l[x:y].min())      # nến xác nhận đóng vượt hết các nến của cụm
        top = np.maximum(o[x:y + 1], c[x:y + 1]); bot = np.minimum(o[x:y + 1], c[x:y + 1])
        wk[q] = (bot.min() - l[x:y + 1].min()) if g > 0 else (h[x:y + 1].max() - top.max())   # râu chung của cả cụm phía bị từ chối
        z = max(x - 10, 0)
        if x > z:                                                             # giá đi vào cụm thế nào: 10 nến trước cụm chạy ngược lệnh bao nhiêu
            pre[q] = -g * (c[x - 1] - o[z])
    X['cf_eng'] = eng; X['wk_rel'] = wk / ar[j]; X['pre10'] = pre / ar[j]
    X['swgap15'] = (X['behind15'].values + BUF - s0) / ar[j]                  # ≤ 0: stop-loss đã nằm sau cực trị 15 nến
    X['swgap60'] = (X['behind60'].values + BUF - s0) / ar[j]
    X['ret15_rel'] = X['ret15'].values / ar[j]; X['ret60_rel'] = X['ret60'].values / ar[j]
    # bóng trap: râu và cỡ bóng của nến trap (nếu lệnh có bóng trap)
    if 'k_TRAPB' in S:
        k = S.k_TRAPB.values; ok = k >= 0; kk = np.where(ok, k, 0)
        X['tr_wick'] = np.where(ok, np.where(buy, P['lw'][kk], P['uw'][kk]) / ar[j], np.nan)
        dot = np.where(buy, np.maximum(P['ts'][kk], P['gs'][kk]), np.maximum(P['tb'][kk], P['gb'][kk]))
        X['tr_dot'] = np.where(ok, dot, np.nan)
        X['tr_dotv'] = np.where(ok, dot / np.maximum(v[kk], 1), np.nan)
        X['tr_win'] = np.where(ok, np.where(buy, P['bb'][kk], P['bs'][kk]) > 0, False)   # bóng phe thắng nổ ngay trong thân nến trap
        X['tr_gap'] = np.where(ok, j - kk, -1)
    return X


def score(B, S, one=True, rr=v2.RR, **kw):
    return trap.score(B.D, S, rr=rr, max_bars=v2.MAX_BARS, one=one, **kw)


def months(B, T):
    mo = pd.to_datetime(B.D.t[T.i_sig.values], unit='s').strftime('%m')
    return ' '.join(f'{k}:{(x.res_p.values == 1).mean():.2f}' for k, x in T.groupby(mo))


def line(B, T, label, rr=v2.RR, mo=False):
    r = trap.line(T, B.days, label, rr)
    if len(T) and mo:
        r['theo_thang'] = months(B, T)
    if len(T):
        h = B.D.sess[T.i_sig.values] <= B.mid
        for k, t in (('nua_dau', T[h]), ('nua_sau', T[~h])):
            r[k] = f'{len(t)}: {(t.res_p.values == 1).mean():.3f} R{t.R_p.mean():+.2f}' if len(t) else ''
        r['R_90'] = '%+.2f..%+.2f' % boot(B.D, T)
        r['thang_10000'] = round(START + DAYS_MONTH * r['per_day'] * r['R_lo'] * RISK)
    return r


def table(rows):
    return pd.DataFrame(rows).round(3).to_string(index=False)


def cut(B, T, col, bins=None, q=4, min_n=40):
    """Tỉ lệ thắng (kịch bản xấu) theo khoảng của một biến. -> list dòng."""
    x = T[col].values.astype(float)
    win = T.res_p.values == 1; R = T.R_p.values
    h1 = B.D.sess[T.i_sig.values] <= B.mid
    ok = np.isfinite(x)
    u = np.unique(x[ok])
    if len(u) <= 6:
        grp = [(f'{col} = {val:g}', x == val) for val in u]
    else:
        if bins is None:
            bins = np.unique(np.quantile(x[ok], np.linspace(0, 1, q + 1)))
            bins[0], bins[-1] = -np.inf, np.inf
        grp = [(f'{col} {lo:.2f}..{hi:.2f}', ok & (x > lo) & (x <= hi)) for lo, hi in zip(bins[:-1], bins[1:])]
    rows = []
    for nm, m in grp:
        if m.sum() < min_n:
            continue
        rows.append(dict(nhom=nm, n=int(m.sum()), thang=win[m].mean(), R=R[m].mean(),
                         nua_dau=f'{int((m & h1).sum())}: {win[m & h1].mean():.3f}' if (m & h1).any() else '',
                         nua_sau=f'{int((m & ~h1).sum())}: {win[m & ~h1].mean():.3f}' if (m & ~h1).any() else ''))
    return rows


def spread(B, T, cols, q=4):
    """Quét nhanh: mỗi biến chia q khoảng bằng nhau, chênh lệch thắng giữa khoảng cao nhất và thấp nhất ở từng nửa. -> DataFrame."""
    win = (T.res_p.values == 1).astype(float); h1 = B.D.sess[T.i_sig.values] <= B.mid
    rows = []
    for col in cols:
        x = T[col].values.astype(float); ok = np.isfinite(x)
        u = np.unique(x[ok])
        if len(u) < 2:
            continue
        if len(u) <= 4:
            lo_m, hi_m = ok & (x == u[0]), ok & (x == u[-1]); cuts = f'{u[0]:g} | {u[-1]:g}'
        else:
            a, b = np.quantile(x[ok], [1 / q, 1 - 1 / q]); lo_m, hi_m = ok & (x <= a), ok & (x >= b); cuts = f'≤{a:.2f} | ≥{b:.2f}'
        f = lambda m: win[m].mean() if m.sum() else np.nan
        d1, d2 = f(hi_m & h1) - f(lo_m & h1), f(hi_m & ~h1) - f(lo_m & ~h1)
        rows.append(dict(bien=col, moc=cuts, n_thap=int(lo_m.sum()), thap=f(lo_m), n_cao=int(hi_m.sum()), cao=f(hi_m), chenh_nua_dau=d1, chenh_nua_sau=d2,
                         cung_dau=np.sign(d1) == np.sign(d2), nho_nhat=np.sign(d1) * min(abs(d1), abs(d2)) if np.sign(d1) == np.sign(d2) else 0.0))
    return pd.DataFrame(rows).sort_values('nho_nhat', key=np.abs, ascending=False)


def diff(S, S0):
    """Các tín hiệu có trong S mà không có trong S0 (so theo nến xác nhận + phía)."""
    k0 = set(zip(S0.i_sig.values.tolist(), S0.side.values.tolist()))
    return S[[(i, s) not in k0 for i, s in zip(S.i_sig.values.tolist(), S.side.values.tolist())]].reset_index(drop=True)
