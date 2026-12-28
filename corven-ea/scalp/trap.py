# -*- coding: utf-8 -*-
"""Hai setup rút từ nhận xét của người học về 11 lệnh thua đầu (nhan-xet-lenh-thua.csv, 2026-12-26). Chỉ NQ, nến M1.

SETUP A — trap + nến xác nhận
  Trap buy  = có bóng buy nằm TRỌN trong râu trên của nến (cả hàng 8 tick của bóng nằm trên thân nến): phe buy đánh chủ động
              ở đó và nến đóng cửa bên dưới họ. Trap sell = bóng sell nằm trọn trong râu dưới.
  Xác nhận  = trong G nến kế (hoặc chính nến trap), nến ĐẦU TIÊN (mỗi nến trap chỉ dùng một lần) đóng NGƯỢC phía bị trap: thân thuận lệnh, delta thuận lệnh,
              giá đóng nằm trong 40 % biên độ phía thuận lệnh, và đóng vượt qua thân nến trap. Các nến ở giữa không vượt râu trap.
  Vào lệnh  = market ở giá mở nến kế. Stop-loss = qua râu xa nhất của cụm (nến trap .. nến xác nhận) thêm BUF điểm.
SETUP B — test lại chuỗi mất cân bằng + nến xác nhận
  Vùng      = chuỗi ≥ 3 hàng mất cân bằng chéo liên tiếp trong một nến M1 (engine/fp.py).
  Test      = nến ĐẦU TIÊN sau nến tạo vùng mà giá quay về chạm vùng (kể cả nến ngay sau), trong `look` nến.
  Xác nhận  = từ nến test tới Gb nến sau, nến đầu tiên thuận phía vùng (cùng điều kiện như setup A); vùng chết nếu có nến
              đóng xuyên mép xa. Stop-loss = qua râu xa nhất từ nến test tới nến xác nhận thêm BUF điểm.

    P = trap.prep(D);  A = trap.setup_a(P);  B = trap.setup_b(P);  T = trap.score(D, A)
Mọi thứ tại nến j chỉ dùng nến ≤ j (bóng của nến i chỉ dùng ngưỡng từ các nến trước i).
"""
import os, sys
import numpy as np, pandas as pd
from numba import njit
import bong
from bong import data
import fp, sim   # noqa: E402  (engine đã nằm trong sys.path nhờ bong)
import feat

BUF, COST, HALF = 1.0, 0.5, 0.875        # đệm qua râu (điểm) · phí khứ hồi (điểm) · nửa chiều cao một hàng 8 tick (điểm)


@njit(cache=True)
def _bar_dots(o, c, dptr, dtick, dside, dval, bptr, btick, bside, bval):
    """Mỗi nến: bóng lớn nhất nằm trọn trong râu (trap) và bóng lớn nhất còn lại (trong thân), tách buy / sell; vòng lệnh lớn trong râu."""
    n = len(o)
    tb, ts, bb, bs, gb, gs = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for i in range(n):
        top, bot = max(o[i], c[i]), min(o[i], c[i])
        for j in range(dptr[i], dptr[i + 1]):
            p = dtick[j] / 4.0
            if dside[j] > 0:
                if p - HALF >= top - 1e-9:
                    tb[i] = max(tb[i], dval[j])
                else:
                    bb[i] = max(bb[i], dval[j])
            else:
                if p + HALF <= bot + 1e-9:
                    ts[i] = max(ts[i], dval[j])
                else:
                    bs[i] = max(bs[i], dval[j])
        for j in range(bptr[i], bptr[i + 1]):
            p = btick[j] / 4.0
            if bside[j] > 0 and p > top + 1e-9:
                gb[i] = max(gb[i], bval[j])
            if bside[j] < 0 and p < bot - 1e-9:
                gs[i] = max(gs[i], bval[j])
    return tb, ts, bb, bs, gb, gs


def prep(D):
    """Mảng theo nến M1 dùng chung cho hai setup."""
    Bg = bong.load(D); F = feat.load(D)
    o, h, l, c = D.o, D.h, D.l, D.c
    tb, ts, bb, bs, gb, gs = _bar_dots(o, c, Bg['dot_ptr'], Bg['dot_tick'], Bg['dot_side'], Bg['dot_val'],
                                       Bg['big_ptr'], Bg['big_tick'], Bg['big_side'], Bg['big_val'])
    Z = fp.features(fp.build(D, 1))
    return dict(n=D.n, t=D.t, o=o, h=h, l=l, c=c, dl=D.delta.astype(float), v=D.v.astype(float), sess=D.sess.astype(np.int64),
                uw=h - np.maximum(o, c), lw=np.minimum(o, c) - l, rng=h - l, ar20=F['ar20'],
                cvd=data.session_cvd(D.delta.astype(float), D.sess),
                tb=tb, ts=ts, bb=bb, bs=bs, gb=gb, gs=gs,
                zB=Z['stkB'] >= 3, zB_lo=Z['stkB_lo'], zB_hi=Z['stkB_hi'], zS=Z['stkS'] >= 3, zS_lo=Z['stkS_lo'], zS_hi=Z['stkS_hi'])


@njit(cache=True)
def _conf(o, h, l, c, dl, j, sd, clvmin):
    """Nến j có là nến xác nhận cho lệnh phía sd không."""
    rng = h[j] - l[j]
    if rng <= 0 or sd * (c[j] - o[j]) <= 0 or sd * dl[j] <= 0:
        return False
    cl = (c[j] - l[j]) / rng if sd > 0 else (h[j] - c[j]) / rng
    return cl >= clvmin - 1e-9


@njit(cache=True)
def _a(o, h, l, c, dl, sess, tb, ts, G, clvmin, need_body, g0, first):
    out = []
    n = len(o)
    used = np.zeros((2, n), np.bool_)                     # nến trap đã có nến xác nhận (0: trap sell → buy, 1: trap buy → sell)
    hit = np.empty(G + 1, np.int64)
    for j in range(n):
        for sd in (1, -1):
            if not _conf(o, h, l, c, dl, j, sd, clvmin):
                continue
            trap = ts if sd > 0 else tb                   # buy cần trap sell; sell cần trap buy
            u = 0 if sd > 0 else 1
            aj = -l[j] if sd > 0 else h[j]
            ext, bw, it, nt, bet = -1e18, -1e18, -1, 0, -1e18
            for i in range(j, max(j - G, 0) - 1, -1):
                if sess[i] != sess[j]:
                    break
                ai = -l[i] if sd > 0 else h[i]            # râu phía bị trap, dấu sao cho càng lớn càng xa
                if trap[i] and (i < j or g0) and not (first and used[u, i]):
                    far = max(o[i], c[i]) if sd > 0 else min(o[i], c[i])
                    if i == j or (bet <= ai + 1e-9 and (not need_body or sd * (c[j] - far) > 0)):
                        ext = max(ext, ai, aj)            # stop-loss: râu xa nhất của cả cụm
                        if ai > bw:                       # nến trap có râu xa nhất (bằng nhau thì lấy nến gần hơn)
                            bw, it = ai, i
                        hit[nt] = i
                        nt += 1
                if i < j:
                    bet = max(bet, ai)
            if nt > 0:
                for q in range(nt):
                    used[u, hit[q]] = True
                out.append((j, sd, -sd * ext - sd * BUF, it, nt))
    return out


def _wick_ok(P, wick, wick_rel):
    return ((P['uw'] >= wick) & (P['uw'] >= wick_rel * P['ar20'])), ((P['lw'] >= wick) & (P['lw'] >= wick_rel * P['ar20']))


def setup_a(P, G=3, clv=0.6, wick=0.0, wick_rel=0.0, need_body=True, gap0=True, src='dot', traps=None, first=True):
    """Tín hiệu setup A. src: 'dot' (bóng chấm), 'big' (vòng lệnh lớn), 'any'. `traps` = (mảng trap buy, mảng trap sell) để tự cấp (đối chứng).
    -> DataFrame: i_sig (nến xác nhận), side, sl (giá stop-loss), i_trap (nến trap có râu xa nhất — stop-loss nằm sau râu đó), gap, n_trap."""
    if traps is None:
        ub, ls = _wick_ok(P, wick, wick_rel)
        b = dict(dot=P['tb'] > 0, big=P['gb'] > 0, any=(P['tb'] > 0) | (P['gb'] > 0))[src] & ub
        s = dict(dot=P['ts'] > 0, big=P['gs'] > 0, any=(P['ts'] > 0) | (P['gs'] > 0))[src] & ls
    else:
        b, s = traps
    R = _a(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], b, s, int(G), float(clv), bool(need_body), bool(gap0), bool(first))
    A = np.array(R, float).reshape(-1, 5)
    S = pd.DataFrame(dict(i_sig=A[:, 0].astype(np.int64), side=A[:, 1].astype(np.int64), sl=A[:, 2], i_trap=A[:, 3].astype(np.int64), n_trap=A[:, 4].astype(np.int64)))
    S['gap'] = S.i_sig - S.i_trap
    S['kind'] = 'A'
    return S


@njit(cache=True)
def _b(o, h, l, c, dl, sess, zB, zBlo, zBhi, zS, zSlo, zShi, look, Gb, clvmin, j0):
    out = []
    n = len(o)
    for z in range(n):
        for sd in (1, -1):
            if sd > 0:
                if not zB[z]:
                    continue
                lo, hi = zBlo[z], zBhi[z]                 # mép gần = hi, mép xa = lo
            else:
                if not zS[z]:
                    continue
                lo, hi = -zShi[z], -zSlo[z]               # đổi dấu giá để dùng chung một nhánh
            if (c[z] if sd > 0 else -c[z]) < lo - 1e-9:      # nến tạo vùng đã đóng xuyên mép xa: không có vùng
                continue
            t = -1
            for i in range(z + 1, min(z + look, n - 1) + 1):
                if sess[i] != sess[z]:
                    break
                if (l[i] if sd > 0 else -h[i]) <= hi + 1e-9:
                    t = i
                    break
            if t < 0:
                continue
            ext = -1e18
            for j in range(t, min(t + Gb, n - 1) + 1):
                if sess[j] != sess[z]:
                    break
                ext = max(ext, -l[j] if sd > 0 else h[j])
                if (c[j] if sd > 0 else -c[j]) < lo - 1e-9:   # đóng xuyên mép xa: vùng chết
                    break
                if j >= t + j0 and _conf(o, h, l, c, dl, j, sd, clvmin):      # j0 = 1: nến test không được tự xác nhận
                    out.append((j, sd, -sd * ext - sd * BUF, (l[j] if sd > 0 else h[j]) - sd * BUF, z, t))
                    break
    return out


def setup_b(P, look=20, Gb=2, clv=0.6):
    """Tín hiệu setup B. -> DataFrame: i_sig, side, sl (qua râu xa nhất nến test .. xác nhận), sl_c (chỉ qua nến xác nhận), i_zone, i_test."""
    R = _b(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], P['zB'], P['zB_lo'], P['zB_hi'], P['zS'], P['zS_lo'], P['zS_hi'],
           int(look), int(Gb), float(clv), 0)
    A = np.array(R, float).reshape(-1, 6)
    S = pd.DataFrame(dict(i_sig=A[:, 0].astype(np.int64), side=A[:, 1].astype(np.int64), sl=A[:, 2], sl_c=A[:, 3],
                          i_zone=A[:, 4].astype(np.int64), i_test=A[:, 5].astype(np.int64)))
    # nhiều vùng cho cùng một nến xác nhận: giữ vùng mới nhất, stop-loss xa nhất
    S['k'] = S.sl * S.side                                # càng nhỏ càng xa giá vào
    S = S.sort_values(['i_sig', 'side', 'i_zone'])
    S['k'] = S.groupby(['i_sig', 'side']).k.transform('min')
    S = S.groupby(['i_sig', 'side'], as_index=False).last()   # giữ nguyên dòng của vùng mới nhất (i_zone và i_test đi cùng nhau)
    S['sl'] = S.k * S.side
    S = S.drop(columns='k')
    S['gap'] = S.i_sig - S.i_test
    S['kind'] = 'B'
    return S


def score(D, S, rr=2.0, max_bars=240, one=True, sl='sl', smin=2.0, smax=np.inf, cost=COST):
    """Chấm tín hiệu: market ở giá mở nến kế, stop-loss tại giá S[sl], đích = rr × khoảng stop-loss. -> bảng run2 + cột của S."""
    S = S.sort_values('i_sig', kind='stable').reset_index(drop=True)
    i, sd = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64)
    e = np.minimum(i + 1, D.n - 1)
    s = sd * (D.o[e] - S[sl].values)
    ok = (i + 1 < D.n) & np.isfinite(s) & (s >= smin) & (s <= smax)
    T = sim.run2(D, i[ok], sd[ok], s[ok], rr=rr, cost=cost, max_bars=max_bars)
    X = S[ok].reset_index(drop=True)
    for k in X.columns:
        if k not in T.columns:
            T[k] = X[k].values
    T = T[T.res_p > 0].reset_index(drop=True)
    if one:
        from r1_mo_sl import dedup
        T = T[dedup(T)].reset_index(drop=True)
    return T


def line(T, days, label, rr=2.0):
    """Một dòng báo cáo: số lệnh, lệnh/ngày, stop-loss trung vị, thắng (xấu .. chắc .. tốt), mức thắng cần để hoà vốn,
    R mỗi lệnh (đã trừ phí; hai kịch bản), tỉ lệ lệnh thoát vì hết giờ."""
    if len(T) == 0:
        return dict(nhom=label, n=0)
    sure = T.sure.values; w = sure & (T.res_p.values == 1); ls = sure & (T.res_p.values == 2)
    return dict(nhom=label, n=len(T), per_day=len(T) / days, sl_tv=T.s.median(), wr_lo=(T.res_p.values == 1).mean(),
                wr_sure=w.sum() / max(w.sum() + ls.sum(), 1), wr_hi=(T.res_o.values == 1).mean(),
                hoa_von=((1 + COST / T.s) / (1 + rr)).mean(), R_lo=T.R_p.mean(), R_hi=T.R_o.mean(), het_gio=(T.res_p.values == 4).mean())


# ---------------------------------------------------------------- bối cảnh của từng tín hiệu (để mổ lệnh thua)
def _prev_swing(P, k, sd, W, skip):
    """Đỉnh (sd < 0) / đáy (sd > 0) lớn nhất trong các nến k − W .. k − skip (tức bỏ skip − 1 nến sát nến k), cùng phiên.
    -> chỉ số nến hoặc −1."""
    a, b = max(k - W, 0), k - skip
    while a <= b and P['sess'][a] != P['sess'][k]:
        a += 1
    if b < a:
        return -1
    x = P['h'][a:b + 1] if sd < 0 else -P['l'][a:b + 1]
    return a + int(np.argmax(x))


def features(D, P, S, W=60, skip=3):
    """Bối cảnh tại nến tín hiệu, chỉ dùng nến ≤ i_sig. Dấu + luôn là thuận lệnh. -> DataFrame cùng thứ tự với S."""
    F = feat.load(D)
    j, sd = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64)
    i0 = (S.i_trap if 'i_trap' in S else S.i_test).values.astype(np.int64)
    buy = sd > 0
    o, h, l, c, dl, v, ar = P['o'], P['h'], P['l'], P['c'], P['dl'], P['v'], P['ar20']
    X = feat.signed(F, j, sd)[['tr_5', 'tr_15', 'tr_60', 'tr_240', 'ret3', 'ret5', 'ret15', 'ret30', 'ret60', 'vwz', 'sesspos', 'mod_ny',
                               'v_rel', 'lvl_ahead', 'lvl_behind', 'swpos_15', 'swpos_60', 'ahead60', 'behind60', 'ahead15']].copy()
    X['ar20'] = ar[j]
    X['gap'] = j - i0
    wick = np.where(buy, P['lw'][i0], P['uw'][i0])
    X['wick'] = wick; X['wick_rel'] = wick / ar[j]; X['wick_frac'] = wick / np.maximum(P['rng'][i0], 0.25)
    dot = np.where(buy, P['ts'][i0], P['tb'][i0])
    X['dot'] = dot; X['dot_vol'] = dot / np.maximum(v[i0], 1)
    X['big'] = np.where(buy, P['gs'][i0], P['gb'][i0]) > 0
    X['trap_d'] = sd * dl[i0] / np.maximum(v[i0], 1)                 # delta nến trap, + = đã thuận lệnh
    X['trap_vrel'] = F['v_rel'][i0]
    X['cf_body'] = np.abs(c[j] - o[j]) / ar[j]; X['cf_rng'] = P['rng'][j] / ar[j]
    X['cf_clv'] = np.where(buy, (c[j] - l[j]), (h[j] - c[j])) / np.maximum(P['rng'][j], 0.25)
    X['cf_d'] = sd * dl[j] / np.maximum(v[j], 1)
    X['cf_dot'] = np.where(buy, P['bb'][j], P['bs'][j]) > 0          # bóng phe thắng nổ trong thân nến xác nhận
    X['cf_ctrap'] = np.where(buy, P['tb'][j], P['ts'][j]) > 0        # nến xác nhận lại có bóng phe mình kẹt trong râu
    e = np.minimum(j + 1, D.n - 1)
    s = sd * (D.o[e] - S.sl.values)
    X['s'] = s; X['s_rel'] = s / ar[j]
    X['s0_rel'] = sd * (c[j] - S.sl.values) / ar[j]                  # khoảng stop-loss tính từ giá đóng nến tín hiệu (biết trước khi vào)
    n = len(j)
    since = np.zeros(n); d1 = np.zeros(n, bool); d2 = np.zeros(n, bool); opp = np.zeros(n); same = np.zeros(n); pull = np.full(n, np.nan)
    cvd = P['cvd']; pv = np.r_[0.0, cvd[:-1]]; pv[np.r_[True, np.diff(P['sess']) != 0]] = 0.0     # CVD lúc mở nến; đầu phiên = 0
    cH = np.maximum(cvd, pv); cL = np.minimum(cvd, pv)
    tr_opp = np.where(P['tb'] > 0, 1, 0); tr_s = np.where(P['ts'] > 0, 1, 0)
    for q in range(n):
        a, b, g = i0[q], j[q], sd[q]
        ext = (h[a:b + 1].max() if g < 0 else -l[a:b + 1].min())      # cực trị của cụm, dấu: càng lớn càng xa
        k = a - 1; cnt = 0
        while k >= 0 and P['sess'][k] == P['sess'][a] and cnt < 600 and (h[k] if g < 0 else -l[k]) < ext:
            k -= 1; cnt += 1
        since[q] = cnt                                                # số nến liền trước không vượt cực trị cụm
        p = _prev_swing(P, a, g, W, skip)
        if p >= 0:
            pe = h[p] if g < 0 else -l[p]
            near = (h[p + 1:a] if g < 0 else -l[p + 1:a])                # các nến giữa đỉnh / đáy cũ và nến trap
            fresh = len(near) == 0 or ext > near.max()                   # cụm trap vượt cả các nến đó
            p0 = p - 1 if p > 0 and P['sess'][p - 1] == P['sess'][p] else p     # không lấy CVD của phiên trước
            if g < 0:
                ce, cp = cH[a:b + 1].max(), cH[p0:p + 2].max()
                d1[q] = fresh and ext > pe and ce < cp                # đỉnh giá cao hơn, đỉnh CVD thấp hơn
                d2[q] = ext <= pe and ce > cp                         # đỉnh giá thấp hơn, đỉnh CVD cao hơn (đẩy mà không lên)
            else:
                ce, cp = cL[a:b + 1].min(), cL[p0:p + 2].min()
                d1[q] = fresh and ext > pe and ce > cp                # đáy giá thấp hơn, đáy CVD cao hơn
                d2[q] = ext <= pe and ce < cp                         # đáy giá cao hơn, đáy CVD thấp hơn (đạp mà không xuống)
        w0 = max(b - 5, 0)
        opp[q] = (tr_s if g < 0 else tr_opp)[w0:b + 1].sum()          # trap của phe mình trong 6 nến gần nhất (ngược tín hiệu)
        same[q] = (tr_opp if g < 0 else tr_s)[w0:b + 1].sum()
        # nhịp hồi: cụm trap nằm ở đâu trong biên 30 nến trước (0 = sát đáy, 1 = sát đỉnh), nhìn theo hướng lệnh
        a30 = max(a - 30, 0)
        hi30, lo30 = h[a30:b + 1].max(), l[a30:b + 1].min()
        if hi30 > lo30:
            pull[q] = (c[b] - lo30) / (hi30 - lo30) if g > 0 else (hi30 - c[b]) / (hi30 - lo30)
    X['since'] = since; X['div1'] = d1; X['div2'] = d2; X['opp_trap'] = opp; X['n_same'] = same; X['pos30'] = pull
    return X
