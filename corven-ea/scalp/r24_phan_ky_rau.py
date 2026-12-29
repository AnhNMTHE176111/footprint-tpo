# -*- coding: utf-8 -*-
"""Vòng 24 — phân kỳ CVD: so đỉnh / đáy bằng RÂU nến hay bằng THÂN nến (giá mở / đóng cửa)? CHỈ NQ, CHỈ giai đoạn học. Chỉ đo, không thành luật.
    python r24_phan_ky_rau.py         # ghi out/phan_ky_rau.txt

A. Phân kỳ theo cách tool của tài liệu Footprint by Crow chọn (mục 4.5), trên M1 / M5 / M15: đỉnh vượt hẳn 10 nến bên trái, chờ 2 nến đóng bên phải;
   so với đỉnh liền trước cách 3 – 60 nến, cùng phiên (CVD về 0 đầu phiên). Phân kỳ ở đỉnh: giá đỉnh sau cao hơn, CVD thấp hơn → sell; đáy đối xứng → buy.
   Giá đo bằng: râu (high / low) · thân (max / min của mở, đóng) · đóng (giá đóng cửa). Đỉnh / đáy được TÌM trên chính chuỗi đó.
   CVD tại nến đỉnh đo bằng: râu của nến CVD · thân · đóng. Nến CVD của M5 / M15 dựng từ CVD cuối từng nến M1 (râu thật có thể dài hơn);
   M1 không có râu CVD (dữ liệu không có thứ tự lệnh trong một phút).
   Chấm như tài liệu: vào ở giá đóng nến xác nhận (nến thứ 2 sau đỉnh), đúng = giá đi đúng hướng 1 lần biên độ nến trung bình (14 nến) trước khi đi sai
   1 lần; thêm cột đích 2 lần / sai 1 lần. Đường đi xét trên nến M1; một nến M1 chạm cả hai mốc tính là sai; hết phiên chưa chạm thì bỏ. Không tính phí.
B. Phân kỳ của bản 6 (v6.div_c, M1, đỉnh đáy nhỏ, hai kiểu): chỉ đổi phép so giá ở hai đỉnh từ râu sang thân; nến xác nhận, stop-loss qua râu, cách
   chấm 1:2 có phí giữ nguyên. Tín hiệu phân kỳ đứng riêng, chưa gộp bằng chứng khác, chưa lọc bối cảnh, không áp giờ cấm."""
import os, sys, warnings
import numpy as np, pandas as pd
from numba import njit
warnings.simplefilter('ignore')
import trap, v2, v6, rv
from trap import data
import r21_tin_hieu as rt
pd.set_option('display.width', 300); pd.set_option('display.max_rows', 300)
HERE = os.path.dirname(os.path.abspath(__file__))
LEFT, RIGHT, GAP_MIN, GAP_MAX, N_ATR, NBOOT = 10, 2, 3, 60, 14, 2000
TEN = dict(R='râu', T='thân', C='đóng')


# ---------------------------------------------------------------- nến khung tf + nến CVD
def nen(D, tf):
    """-> dict o, h, l, c, sess, b (nến M1 cuối), và nến CVD: vo, vh, vl, vc (về 0 đầu phiên)."""
    d = np.cumsum(D.delta.astype(float))
    st = np.flatnonzero(np.r_[True, np.diff(D.sess) != 0])
    base = np.r_[0.0, d][st]                                               # tổng delta trước nến đầu phiên
    cvd = d - base[np.searchsorted(st, np.arange(D.n), side='right') - 1]
    if tf == 1:
        a = b = np.arange(D.n, dtype=np.int64)
        X = dict(o=D.o, h=D.h, l=D.l, c=D.c, sess=D.sess.astype(np.int64))
        vh = vl = None
    else:
        M = data.tfbars(D, tf)
        a, b = M['a'], M['b']
        X = {k: M[k] for k in ('o', 'h', 'l', 'c', 'sess')}
        vh, vl = np.maximum.reduceat(cvd, a), np.minimum.reduceat(cvd, a)
    assert (D.seg[a] == D.seg[b]).all()
    vc = cvd[b]
    vo = np.where((a > 0) & (D.sess[np.maximum(a - 1, 0)] == D.sess[a]), cvd[np.maximum(a - 1, 0)], 0.0)
    X.update(a=a, b=b, vo=vo, vc=vc, vh=np.maximum(vo, vc) if vh is None else np.maximum(vh, vo), vl=np.minimum(vo, vc) if vl is None else np.minimum(vl, vo))
    X['atr'] = pd.Series(X['h'] - X['l']).rolling(N_ATR, min_periods=N_ATR).mean().to_numpy()
    return X


def chuoi(X, k, g):
    """Chuỗi giá (g = +1 nhìn đỉnh, −1 nhìn đáy) đã nhân g, theo cách đo k."""
    x = dict(R=X['h'] if g > 0 else X['l'], T=np.maximum(X['o'], X['c']) if g > 0 else np.minimum(X['o'], X['c']), C=X['c'])[k]
    return g * x


def chuoi_cvd(X, k, g):
    y = dict(R=X['vh'] if g > 0 else X['vl'], T=np.maximum(X['vo'], X['vc']) if g > 0 else np.minimum(X['vo'], X['vc']), C=X['vc'])[k]
    return g * y


@njit(cache=True)
def dinh(x, sess, left, right):
    """Các nến j mà x[j] vượt hẳn `left` nến bên trái và không bị `right` nến bên phải vượt, mọi nến cùng phiên."""
    out = []
    for j in range(left, len(x) - right):
        if sess[j - left] != sess[j] or sess[j + right] != sess[j]:
            continue
        ok = True
        for k in range(1, left + 1):
            if x[j - k] >= x[j]:
                ok = False
                break
        if ok:
            for k in range(1, right + 1):
                if x[j + k] > x[j]:
                    ok = False
                    break
        if ok:
            out.append(j)
    return np.array(out, np.int64)


def phan_ky(x, y, sess, pv):
    """Trong các đỉnh pv: đỉnh có giá cao hơn đỉnh liền trước (cách 3 – 60 nến, cùng phiên) mà CVD thấp hơn."""
    p, q = pv[1:], pv[:-1]
    ok = (sess[p] == sess[q]) & (p - q >= GAP_MIN) & (p - q <= GAP_MAX) & (x[p] > x[q]) & (y[p] < y[q])
    return p[ok]


@njit(cache=True)
def cham(h, l, sess, i0, entry, atr, g, rr):
    """g = +1: tín hiệu ở đỉnh → sell. -> 1 đúng, 2 sai, 0 hết phiên chưa chạm."""
    out = np.zeros(len(i0), np.int64)
    for q in range(len(i0)):
        i = i0[q]
        if i >= len(h) or not atr[q] > 0:
            continue
        s = sess[i - 1]
        while i < len(h) and sess[i] == s:
            if g > 0:
                bad, good = h[i] >= entry[q] + atr[q], l[i] <= entry[q] - rr * atr[q]
            else:
                bad, good = l[i] <= entry[q] - atr[q], h[i] >= entry[q] + rr * atr[q]
            if bad:
                out[q] = 2
                break
            if good:
                out[q] = 1
                break
            i += 1
    return out


def tin_hieu(D, X, m, pk, pc, chi_dinh=False):
    """Bảng tín hiệu của một cách đo (pk: giá, pc: CVD). chi_dinh: mọi đỉnh / đáy, không đòi phân kỳ (đối chứng)."""
    rows = []
    for g in (1, -1):
        x, y = chuoi(X, pk, g), chuoi_cvd(X, pc, g)
        pv = dinh(x, X['sess'], LEFT, RIGHT)
        p = pv if chi_dinh else phan_ky(x, y, X['sess'], pv)
        j = p + RIGHT                                                    # nến xác nhận
        p, j = p[m[X['a'][j]]], j[m[X['a'][j]]]
        i0, e, atr = X['b'][j] + 1, X['c'][j], X['atr'][j]
        r = dict(piv=p, g=g, sess=X['sess'][j])
        for rr in (1, 2):
            r[f'k{rr}'] = cham(D.h, D.l, D.sess.astype(np.int64), i0.astype(np.int64), e.astype(float), atr.astype(float), g, float(rr))
        rows.append(pd.DataFrame(r))
    return pd.concat(rows, ignore_index=True)


def boot(S, col, rng):
    """Khoảng 90 % của tỉ lệ đúng, lấy lại theo phiên."""
    S = S[S[col] > 0]
    if not len(S):
        return np.nan, np.nan
    G = S.groupby('sess')[col].agg(w=lambda v: (v == 1).sum(), n='size')
    k = rng.integers(0, len(G), (NBOOT, len(G)))
    return tuple(np.quantile(G.w.values[k].sum(1) / np.maximum(G.n.values[k].sum(1), 1), (.05, .95)))


def boot_hieu(A, Bb, col, rng):
    """Khoảng 90 % của (tỉ lệ đúng của A − của Bb), cùng một lần lấy lại phiên cho cả hai."""
    ses = np.union1d(A.sess.unique(), Bb.sess.unique())
    f = lambda S: (S[S[col] > 0].groupby('sess')[col].agg(w=lambda v: (v == 1).sum(), n='size').reindex(ses, fill_value=0))
    a, b = f(A), f(Bb)
    k = rng.integers(0, len(ses), (NBOOT, len(ses)))
    d = a.w.values[k].sum(1) / np.maximum(a.n.values[k].sum(1), 1) - b.w.values[k].sum(1) / np.maximum(b.n.values[k].sum(1), 1)
    return tuple(np.quantile(d, (.05, .95)))


def dong(S, ten, days, rng):
    r = dict(cach_do=ten, n=len(S), moi_ngay=round(len(S) / days, 1))
    for rr in (1, 2):
        c = f'k{rr}'; ok = S[c] > 0
        lo, hi = boot(S, c, rng)
        r[f'dung_1:{rr}'] = round(100 * (S[c][ok] == 1).mean(), 1) if ok.any() else np.nan
        r[f'kh90_1:{rr}'] = f'{100 * lo:.1f}..{100 * hi:.1f}'
    r['bo_het_phien'] = int((S.k1 == 0).sum())
    return r


def phan_A(B, out):
    D, m, rng = B.D, B.m, np.random.default_rng(24)
    out += ['A. PHÂN KỲ THEO CÁCH TOOL CỦA TÀI LIỆU CHỌN ĐỈNH ĐÁY. dung_1:1 = % tín hiệu đi đúng 1 lần biên độ nến trước khi đi sai 1 lần (ngẫu nhiên ≈ 50);',
            'dung_1:2 = đi đúng 2 lần trước khi sai 1 lần (hoà vốn 33,3). kh90 = khoảng 90 % lấy lại theo phiên. Chưa tính phí.']
    for tf in (1, 5, 15):
        X = nen(D, tf)
        cvds = ('T', 'C') if tf == 1 else ('R', 'T', 'C')
        S = {(pk, pc): tin_hieu(D, X, m, pk, pc) for pk in 'RTC' for pc in cvds}
        rows = [dong(S[k], f'giá {TEN[k[0]]}, CVD {TEN[k[1]]}', B.days, rng) for k in S]
        rows += [dong(tin_hieu(D, X, m, pk, 'C', True), f'[đối chứng] mọi đỉnh / đáy theo {TEN[pk]}, không cần phân kỳ', B.days, rng) for pk in 'RTC']
        out += [f'\nKhung M{tf}' + (' (không có râu CVD)' if tf == 1 else ''), pd.DataFrame(rows).to_string(index=False)]
        a, b = S[('R', cvds[0])], S[('T', 'T')]
        ka, kb = set(zip(a.piv, a.g)), set(zip(b.piv, b.g))
        ia, ib = np.array([k in kb for k in zip(a.piv, a.g)]), np.array([k in ka for k in zip(b.piv, b.g)])
        wr = lambda s, c: f'{100 * (s[c][s[c] > 0] == 1).mean():.1f}' if (s[c] > 0).any() else '—'
        out.append(f'  So cặp "giá râu, CVD {TEN[cvds[0]]}" với "giá thân, CVD thân": chung {ia.sum()} tín hiệu (đúng 1:1 {wr(a[ia], "k1")} %, theo cách vào của bản râu); '
                   f'chỉ bản râu có {(~ia).sum()} ({wr(a[~ia], "k1")} %); chỉ bản thân có {(~ib).sum()} ({wr(b[~ib], "k1")} %).')
        for rr in (1, 2):
            lo, hi = boot_hieu(b, a, f'k{rr}', rng)
            out.append(f'  Thân trừ râu, tỉ lệ đúng 1:{rr}: {100 * ((b[f"k{rr}"][b[f"k{rr}"] > 0] == 1).mean() - (a[f"k{rr}"][a[f"k{rr}"] > 0] == 1).mean()):+.1f} điểm phần trăm '
                       f'(khoảng 90 %: {100 * lo:+.1f}..{100 * hi:+.1f})')


# ---------------------------------------------------------------- B. phân kỳ của bản 6
def div_v6(B, than):
    """Tín hiệu phân kỳ của bản 6 đã chấm 1:2; than = True: so giá hai đỉnh bằng thân nến (đỉnh đáy, nến xác nhận, stop-loss không đổi)."""
    D, P, goc = B.D, B.P, v6._div_state
    if than:
        hi, lo = np.maximum(P['o'], P['c']), np.minimum(P['o'], P['c'])
        v6._div_state = lambda h, l, *a: goc(hi, lo, *a)
    try:
        C = v6.div_c(P)
    finally:
        v6._div_state = goc
    j = C.i_sig.values.astype(np.int64)
    S = C[B.m[j]].copy(); j = S.i_sig.values.astype(np.int64)
    S['s0'] = S.side.values * (P['c'][j] - S.sl.values); S['ar20'] = P['ar20'][j]
    S = S[(S.s0 > 0) & (S.s0 <= v6.S_MAX * S.ar20) & (S.s0 < v6.S_CAP)]
    return trap.score(D, S, rr=v2.RR, max_bars=v2.MAX_BARS, one=False, smax=v6.S_CAP - 1e-9)


def phan_B(B, out):
    T = {k: div_v6(B, k) for k in (False, True)}
    rows = []
    for k, nm in ((False, 'so giá bằng râu (bản 6 hiện hành)'), (True, 'so giá bằng thân')):
        t = T[k]
        rows.append(rv.line(B, t, nm))
        for d, tn in ((1, 'kiểu một: giá phá, CVD không phá'), (2, 'kiểu hai: CVD mạnh hơn, giá không qua')):
            rows.append(rv.line(B, t[t.d_type.values == d], '    ' + tn))
    a, b = T[False], T[True]
    ka, kb = set(zip(a.i_sig, a.side)), set(zip(b.i_sig, b.side))
    ia, ib = np.array([k in kb for k in zip(a.i_sig, a.side)]), np.array([k in ka for k in zip(b.i_sig, b.side)])
    rows += [rv.line(B, a[ia], 'cả hai cách đều ra tín hiệu'), rv.line(B, a[~ia], 'chỉ cách râu ra tín hiệu'), rv.line(B, b[~ib], 'chỉ cách thân ra tín hiệu')]
    X = pd.DataFrame(rows).drop(columns=['wr_sure', 'wr_hi', 'R_hi', 'het_gio'], errors='ignore')
    out += ['\n\nB. PHÂN KỲ CỦA BẢN 6 TRÊN M1 (đứng riêng, chưa lọc bối cảnh, không giờ cấm). R:R 1:2, phí 0,5 điểm, stop-loss qua râu. wr_lo = tỉ lệ thắng; hoa_von = mức cần để hoà vốn;',
            'R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 %; thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.', X.round(3).to_string(index=False)]


def main():
    B = rt.base()
    out = [f'PHÂN KỲ CVD: SO ĐỈNH ĐÁY BẰNG RÂU HAY BẰNG THÂN NẾN. NQ, giai đoạn học: {B.days} phiên. Chỉ đo.\n']
    phan_A(B, out); phan_B(B, out)
    s = '\n'.join(out)
    with open(os.path.join(HERE, 'out', 'phan_ky_rau.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
