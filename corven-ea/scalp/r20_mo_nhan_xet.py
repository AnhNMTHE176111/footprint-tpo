# -*- coding: utf-8 -*-
"""Mổ 10 nhận xét của người học trên trang bản 5 (nhan-xet-lenh-v5.csv): số thật từng nến + lần theo bản 5 + số đếm. Chỉ NQ, chỉ giai
đoạn học, chỉ đọc — không đổi luật nào.   python r20_mo_nhan_xet.py   → out/mo_nhan_xet_v5.txt"""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import trap, trig, v2, v5, rv, bong, ve_v5
import r19_ban5 as r19
from trap import HALF, BUF
HERE = os.path.dirname(os.path.abspath(__file__))
B = r19.base(); D, P, m = B.D, B.P, B.m
o, h, l, c, dl, cvd, sess, ar = P['o'], P['h'], P['l'], P['c'], P['dl'], P['cvd'], P['sess'], P['ar20']
Bg = bong.load(D)
OFF = float(D.meta['ROLL_OFFSET']); ROLL = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
rng = pd.Series(h - l)
MBR = rng.groupby(D.s_seg[D.sess]).transform(lambda x: x.rolling(100, min_periods=20).median()).clip(lower=1.0).values
OUT = []
say = lambda s='': OUT.append(s)
tm = lambda i, f='%H:%M': '-' if i is None or i < 0 else pd.Timestamp(D.t[i] + 7 * 3600, unit='s').strftime(f)
px = lambda x, i: x - (OFF if D.t[i] < ROLL else 0.0)
yn = lambda b: 'có' if b else 'không'
KN = lambda s: 'buy' if s > 0 else 'sell'


def at(s):
    """'06-18 21:49' giờ VN → chỉ số nến M1."""
    t = int(pd.Timestamp('2026-' + s).timestamp()) - 7 * 3600
    i = int(np.searchsorted(D.t, t)); assert D.t[i] == t, s
    return i


def dots(i):
    """[(phía, giá tâm hàng, giá trị, vị trí)]; vị trí: 'trên' = trọn trong râu trên, 'dưới' = trọn trong râu dưới, 'thân' = hàng chạm thân."""
    top, bot = max(o[i], c[i]), min(o[i], c[i]); r = []
    for q in range(Bg['dot_ptr'][i], Bg['dot_ptr'][i + 1]):
        p = Bg['dot_tick'][q] / 4
        r.append((int(Bg['dot_side'][q]), p, Bg['dot_val'][q], 'trên' if p - HALF >= top - 1e-9 else 'dưới' if p + HALF <= bot + 1e-9 else 'thân'))
    return r


def bigs(i):
    top, bot = max(o[i], c[i]), min(o[i], c[i]); r = []
    for q in range(Bg['big_ptr'][i], Bg['big_ptr'][i + 1]):
        p = Bg['big_tick'][q] / 4
        r.append((int(Bg['big_side'][q]), p, Bg['big_val'][q], 'trên' if p > top + 1e-9 else 'dưới' if p < bot - 1e-9 else 'thân'))
    return r


VT = {'trên': 'trọn trong râu trên', 'dưới': 'trọn trong râu dưới', 'thân': 'chạm thân'}
TOUCH = {s: np.zeros(D.n, bool) for s in (1, -1)}            # nến có bóng (chấm) phía s chạm thân
_i = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr'])); _p = Bg['dot_tick'] / 4
_in = ~((_p - HALF >= np.maximum(o, c)[_i] - 1e-9) | (_p + HALF <= np.minimum(o, c)[_i] + 1e-9))
for _s in (1, -1):
    TOUCH[_s][_i[_in & (Bg['dot_side'] == _s)]] = True
LOOSE = {1: P['bb'] > 0, -1: P['bs'] > 0}


def hang(p, i, nm):
    """Bóng (chấm): hàng 8 tick 'thấp–cao'; vòng lệnh lớn: đúng giá."""
    return f'hàng {px(p - HALF, i):.2f}–{px(p + HALF, i):.2f}' if nm == 'bóng' else f'{px(p, i):.2f}'


def clv(j, s):
    return (c[j] - l[j] if s > 0 else h[j] - c[j]) / max(h[j] - l[j], 1e-9)


def cgate(j, s):
    """Ba cửa thân / delta / vị trí đóng của nến xác nhận."""
    return s * (c[j] - o[j]) > 0, s * dl[j] > 0, h[j] > l[j] and clv(j, s) >= v2.CLV - 1e-9


# ------------------------------------------------------------ mọi nến setup + ứng viên của bản 5
X_ = lambda tf: B.frames.setdefault(tf, trig.Frame(D, tf))
KO = pd.concat([f(D, X_(tf)) for f, kd in ((v2.k_div, 'DIV'), (v2.k_exh, 'EXH'), (v2.k_fb, 'FB')) for tf in v2.TFS[kd]], ignore_index=True)
KT = v5.k_trap(P)
C5 = v5.cands(D, P, B.frames)
M5 = v5.merge(C5)
M5 = M5[m[M5.i_sig.values]].reset_index(drop=True)
S5 = v5.signals(D, P, m, v5.merge(C5))
T = v5.trades(D, S5)


def gates(M):
    """Từng cửa của v5.signals cho bảng đã gộp M."""
    W = v2.conds(P, M.assign(i_key=M.i_k1.values)); j, s = M.i_sig.values.astype(np.int64), M.side.values.astype(np.int64)
    d2, ref = v5._div2(h, l, cvd, sess, np.minimum(M.i_k0.values, j).astype(np.int64), j, s, v5.W_D2, v5.SKIP_D2)
    nf = sum(v5.has(M, k).astype(int) for k in ('TRAPB', 'ABS', 'EXH')) + (v5.has(M, 'DIV') | d2).astype(int)
    s0 = s * (c[j] - M.sl.values)
    G = pd.concat([M, W[list(v2.WIN_NAMES) + ['win']]], axis=1).assign(div2=d2, d2_ref=ref, nf=nf, s0=s0, a20=ar[j])
    G['g_win'], G['g_s0'], G['g_ar'] = W.win.values, s0 > 0, s0 <= v5.S_MAX * ar[j]
    G['g_40'] = (s0 <= v5.S_CAP) | (nf >= 2)
    G['g_alone'] = np.any([v5.has(M, k) for k in v5.TRIG], axis=0)
    G['ok'] = G[['g_win', 'g_s0', 'g_ar', 'g_40', 'g_alone']].all(axis=1)
    return G


G5 = gates(M5)
assert sorted(zip(G5.i_sig[G5.ok], G5.side[G5.ok])) == sorted(zip(S5.i_sig, S5.side))           # các cửa đọc lại khớp v5.signals


def trace(kind, tf, i, s, ext, edge, G):
    """Đi từng nến như v5._xn5 (bóng trap) / v2._xn (loại khác). -> (nến xác nhận hoặc −1, lời kể từng nến)."""
    e = -ext if s > 0 else ext; und, msg = 0, []
    for j in range(i + 1, min(i + G, D.n - 1) + 1):
        if sess[j] != sess[i]:
            msg.append(f'{tm(j)}: sang phiên khác'); break
        aj = -l[j] if s > 0 else h[j]
        g = cgate(j, s); bad = [n for n, x in zip(('thân ngược', 'delta ngược', 'đóng ngoài 40 %'), g) if not x]
        if not s * (c[j] - edge) > 0:
            bad.append('mức phá chưa bị đóng vượt lại' if kind == 'FB' else 'chưa đóng vượt thân nến setup')
        if not bad and kind == 'TRAPB' and und:
            q = [t for t in range(max(j - v5.N_RES, 0), j) if sess[t] == sess[j]]
            if any((h[t] >= c[j]) if s > 0 else (l[t] <= c[j]) for t in q):
                bad.append('nến trap đã bị thò râu qua mà chưa đóng vượt 10 nến trước')
        if not bad:
            msg.append(f'{tm(j)}: XÁC NHẬN'); return j, msg
        t = f'{tm(j)}: ' + ', '.join(bad)
        if aj > e:
            if kind == 'TRAPB':
                und = 1; t += '; thò râu qua râu nến trap'
                if (-c[j] if s > 0 else c[j]) > e:
                    msg.append(t + ' và ĐÓNG CỬA vượt → HUỶ'); return -1, msg
            elif kind == 'FB':
                e = aj
            else:
                msg.append(t + '; vượt râu nến setup → HUỶ'); return -1, msg
        msg.append(t)
    return -1, msg + ['hết số nến chờ']


def setups(a, b, s):
    """Mọi nến setup phía s được BIẾT trong các nến a .. b. -> [(kind, tf, i_key, i_k0, ext, edge, G, ref)]."""
    r = [('TRAPB', 1, int(w.i_key), int(w.i_key), w.ext, w.edge, v5.G_TRAP, -1) for w in KT[(KT.side == s) & KT.i_key.between(a, b)].itertuples()]
    q = KO[(KO.side == s) & KO.i_key.between(a, b)]
    return sorted(r + [(v2.KINDS[int(w.kind)], int(w.tf), int(w.i_key), int(w.i_k0), w.ext, w.edge, int(w.G), int(w.i_ref)) for w in q.itertuples()], key=lambda z: z[2])


# đối chiếu lời kể với bản 5 trên mọi nến setup của giai đoạn học
_have = {}                                                    # Fail Break có thể có hai dòng chung một nến (phá pivot và phá đỉnh phiên trước)
for k, tf, i, s, j in zip(C5.kind, C5.tf, C5.i_key, C5.side, C5.i_sig):
    _have.setdefault((v2.KINDS[int(k)], int(tf), int(i), int(s)), set()).add(int(j))
_im = np.flatnonzero(m); NCHK = 0
for _s in (1, -1):
    for z in setups(_im[0], _im[-1], _s):
        NCHK += 1
        _j, _w = trace(z[0], z[1], z[2], _s, *z[4:7])[0], _have.get((z[0], z[1], z[2], _s), set())
        assert _j in _w if _j >= 0 else (not _w or z[0] == 'FB'), z


def why_div(p, s):
    """Vì sao nến M1 p có / không là phân kỳ CVD kiểu một khung M1 phía s: so với pivot gần nhất đã thành hình."""
    X = X_(1); g = -s; H = g * (X.h if s < 0 else X.l)
    piv = trig._pivots(H, X.s0, X.s1, trig.PIV_L, trig.PIV_R)
    q = np.flatnonzero(piv[:p - trig.PIV_R]); q = q[q >= X.s0[p]]
    a0 = max(p - trig.PIV_L, 0); new = (H[a0:p] < H[p]).all()
    t = f'{tm(p)}: cực trị {px((h if s < 0 else l)[p], p):.2f}, CVD {cvd[p]:+.0f}; vượt hẳn {trig.PIV_L} nến trước: {yn(new)}'
    if len(q):
        a = int(q[-1]); far = p - a > 60
        t += (f'; pivot gần nhất đã thành hình {tm(a)} ({px((h if s < 0 else l)[a], a):.2f}, CVD {cvd[a]:+.0f}, cách {p - a} nến); giá vượt pivot: {yn(H[p] > H[a])}; CVD không vượt: {yn(g * cvd[p] < g * cvd[a])}'
              + f' → phân kỳ kiểu một M1: {yn(new and not far and H[p] > H[a] and g * cvd[p] < g * cvd[a])}')
    say('    ' + t)


def zones_near(a, b, s):
    q = C5[(C5.kind == v5.iK('STKR')) & (C5.side == s) & C5.i_sig.between(a, b)]
    return [f'test lại chuỗi M{int(w.tf)}: nến tạo chuỗi {tm(int(w.i_ref))}, vùng {px(w.zlo, int(w.i_sig)):.2f}–{px(w.zhi, int(w.i_sig)):.2f}, nến test {tm(int(w.i_key))}, xác nhận {tm(int(w.i_sig))}' for w in q.itertuples()]


def follow(a, b, x, s):
    """Lần theo: nến setup phía s biết từ a tới b; rồi mọi ứng viên có nến xác nhận trong a .. x qua merge và các cửa của signals."""
    say(f'  Lần theo phía {KN(s)}, nến setup biết trong {tm(a)}–{tm(b)}:')
    Z = setups(a, b, s)
    for z in Z:
        j, msg = trace(z[0], z[1], z[2], s, *z[4:7])
        say(f'    {v5.NAME[z[0]]} M{z[1]} biết lúc {tm(z[2])} đóng' + (f' (so với mốc {tm(z[7])})' if z[7] >= 0 else '') + f', thân phải vượt {px(z[5], z[2]):.2f}, râu {px(z[4], z[2]):.2f}, chờ {z[6]} nến → ' + ' | '.join(msg))
    if not Z:
        say('    (không có nến setup bóng trap / phân kỳ kiểu một / kiệt sức / Fail Break nào)')
    for t in zones_near(a, x, s):
        say('    ' + t)
    q = G5[(G5.side == s) & G5.i_sig.between(a, x)]
    for w in q.itertuples():
        j = int(w.i_sig)
        say(f'    Gộp: nến xác nhận {tm(j)} [{v5.tags(w.kt)}] SL {px(w.sl, j):.2f} ({w.sl_src}); bên thắng {yn(w.g_win)}; khoảng SL từ giá đóng {w.s0:g} (> 0: {yn(w.g_s0)}); ≤ 3 × ar20 = {3 * w.a20:.2f}: {yn(w.g_ar)}; '
            f'luật 40 điểm: {yn(w.g_40)} (bằng chứng thất bại {w.nf}); có setup tự ra lệnh: {yn(w.g_alone)}; phân kỳ kiểu hai: {yn(w.div2)}' + (f' (mốc {tm(int(w.d2_ref))})' if w.div2 else '') + f' → {"THÀNH LỆNH " + num(j, s) if w.ok else "BỊ LOẠI"}')
    if not len(q):
        say(f'    Không ứng viên nào có nến xác nhận trong {tm(a)}–{tm(x)}.')


def num(j, s):
    q = np.flatnonzero((T.i_sig.values == j) & (T.side.values == s))
    if not len(q):
        return '(không chấm được: khoảng SL < 2 điểm hoặc không khớp)'
    w = T.iloc[q[0]]; k = int(KB[q[0]])
    return (f'#{q[0] + 1} (mục {k + 1} "{ve_v5.MUC[k][0]}" trên trang): vào {tm(int(w.i_fill))} giá {px(w.fill, j):.2f}, khoảng SL {w.s:g} → {RN[int(w.res_p)]} lúc {tm(int(w.i_exit_p))}, {w.R_p:+.2f}R')


KB = ve_v5.kich_ban(T)
RN = {1: 'chạm TP', 2: 'chạm SL', 4: 'hết giờ'}


def play(j, s, sl, lab):
    """Vào ở giá mở nến j + 1, stop-loss tại sl, đích gấp đôi — chấm bằng trap.score."""
    R = trap.score(D, pd.DataFrame(dict(i_sig=[j], side=[s], sl=[float(sl)])), one=False, smin=0.01)
    if not len(R):
        t = f'{lab}: vào {tm(j + 1)} giá mở {px(o[j + 1], j + 1):.2f}, SL {px(sl, j):.2f} — không thành lệnh (SL nằm sai phía hoặc bằng giá vào)'
    else:
        w = R.iloc[0]; f, x = int(w.i_fill), int(w.i_exit_p)
        t = (f'{lab}: vào {tm(f)} giá {px(w.fill, f):.2f}, SL {px(sl, j):.2f}, khoảng SL {w.s:g} điểm ({w.s / ar[j]:.2f} × ar20), TP {px(w.fill + 2 * s * w.s, f):.2f} → {RN[int(w.res_p)]} lúc {tm(x)} '
             f'(nến thứ {x - f + 1} kể từ nến vào), {w.R_p:+.2f}R; đi thuận xa nhất trước nến thoát {w.mfe:g} điểm' + ('' if w.sure else f'; M1 không phân xử được, kịch bản tốt: {RN[int(w.res_o)]}'))
    say('    ' + t); return t


def wick_sl(a, b, s):
    return (l[a:b + 1].min() - BUF) if s > 0 else (h[a:b + 1].max() + BUF)


def table(a, b, s, k0, k1, edges, mark):
    """Bảng nến a .. b cho phía s. edges = [(nến setup, mức thân phải vượt)]; k0, k1 = cụm nến setup (để tính "đóng vượt cụm")."""
    F = '{:>5} {:>9} {:>9} {:>9} {:>9} {:<5} {:>6} {:>7} {:>6} {:>13} {:>13} {:>5} {:>5} | {:^5} {:^5} {:^5} {:^5} | {:^5} {:^5} {:^5} {:^5} {:^5} | {:^5} {:^5} | {:>5} {:>5}'
    say(F.format('giờ', 'mở', 'cao', 'thấp', 'đóng', 'màu', 'delta', 'CVD', 'bđộ', 'râu trên', 'râu dưới', 'thân%', 'vịtrí', 'thân', 'delta', '40%', 'vượt', 'dot', 'stk', 'wick', 'byond', 'body', 'chạm', 'lỏng', 'ar20', 'mbr'))
    ck = lambda x: '-' if x is None else 'đạt' if x else '·'
    for j in range(a, b + 1):
        r = max(h[j] - l[j], 1e-9); up, lo_ = h[j] - max(o[j], c[j]), min(o[j], c[j]) - l[j]
        E = [s * (c[j] - e) > 0 for k, e in edges if k < j]
        q1 = min(k1, j - 1); q0 = k0
        by = None if q0 > q1 else bool(c[j] > h[q0:q1 + 1].max() if s > 0 else c[j] < l[q0:q1 + 1].min())
        wk = (h[j] - c[j] if s > 0 else c[j] - l[j]) / r
        say(F.format(tm(j), *(f'{px(x, j):.2f}' for x in (o[j], h[j], l[j], c[j])), 'xanh' if c[j] > o[j] else 'đỏ' if c[j] < o[j] else 'doji', f'{dl[j]:+.0f}', f'{cvd[j]:+.0f}', f'{h[j] - l[j]:g}',
                     f'{up:g} ({100 * up / r:.0f}%)', f'{lo_:g} ({100 * lo_ / r:.0f}%)', f'{100 * abs(c[j] - o[j]) / r:.0f}', f'{(c[j] - l[j]) / r:.2f}', *(ck(x) for x in cgate(j, s)), ck(any(E) if E else None),
                     ck(LOOSE[s][j]), ck(bool(P['zB' if s > 0 else 'zS'][j])), ck(wk <= v2.WICK_MAX + 1e-9), ck(by), ck(abs(c[j] - o[j]) / r >= v2.BODY_MIN - 1e-9), ck(TOUCH[s][j]), ck(LOOSE[s][j]), f'{ar[j]:.2f}', f'{MBR[j]:.2f}')
            + (f'  ◄ {mark[j]}' if j in mark else ''))
        for nm, L in (('bóng', dots(j)), ('vòng lệnh lớn', bigs(j))):
            if L:
                say(f'        {nm}: ' + '; '.join(f'{KN(z[0])} {hang(z[1], j, nm)} = {z[2]:g} {VT[z[3]] if nm == "bóng" else "trong râu " + z[3] if z[3] != "thân" else "trong thân"}' for z in L))


def card(j, s):
    g = cgate(j, s); r = max(h[j] - l[j], 1e-9); w = h[j] - c[j] if s > 0 else c[j] - l[j]; b = abs(c[j] - o[j])
    say(f'    Nến {tm(j)} (phía {KN(s)}): {"xanh" if c[j] > o[j] else "đỏ" if c[j] < o[j] else "doji"}, delta {dl[j]:+.0f}, thân thuận {yn(g[0])}, delta thuận {yn(g[1])}, vị trí đóng về phía thuận lệnh {clv(j, s):.2f} (cần ≥ 0,60: {yn(g[2])}), '
        f'râu phía đóng cửa {w:g} điểm = {100 * w / r:.0f} % biên độ, râu / thân = {w / b if b else np.inf:.2f}; bóng phe thắng chạm thân: {yn(TOUCH[s][j])}, định nghĩa lỏng: {yn(LOOSE[s][j])}; chuỗi mất cân bằng thuận: {yn(P["zB" if s > 0 else "zS"][j])}')


def cvd_ext(p, s):
    """CVD cao nhất (đỉnh) / thấp nhất (đáy) quanh nến p. s = −1: đỉnh; +1: đáy."""
    pv = lambda i: cvd[i - 1] if i > 0 and sess[i - 1] == sess[i] else 0.0
    f = max if s < 0 else min
    return f(cvd[p], pv(p)), f(x for i in (p - 1, p, p + 1) for x in (cvd[i], pv(i)))


def peak(p, s, nm):
    a, b = cvd_ext(p, s); t = 'cao' if s < 0 else 'thấp'
    say(f'    {nm} {tm(p)}: {"đỉnh" if s < 0 else "đáy"} {px(h[p] if s < 0 else l[p], p):.2f}; CVD lúc đóng nến {cvd[p]:+.0f}; CVD {t} nhất của nến (mở / đóng) {a:+.0f}; CVD {t} nhất ba nến {tm(p - 1)}–{tm(p + 1)} {b:+.0f}')


# ============================================================ việc 1
def viec1():
    say('═' * 150); say('VIỆC 1 — BẢNG NẾN CỦA 10 LỆNH ĐÃ NHẬN XÉT'); say('═' * 150)
    R = pd.read_csv(os.path.join(HERE, '..', '..', 'nhan-xet-lenh-v5.csv'), encoding='utf-8-sig').fillna('')
    MK = {32: ['06-18 21:49'], 46: ['06-18 23:44'], 51: ['06-19 02:27'], 52: ['06-19 02:22', '06-19 02:26', '06-19 02:29'], 61: ['06-19 05:44'], 4: ['06-18 14:33']}
    for w0 in R.itertuples():
        w = T.iloc[w0.so_lenh - 1]; s, j = int(w.side), int(w.i_sig)
        assert tm(int(w.i_fill), '%Y-%m-%d %H:%M') == w0.gio_vn and KN(s) == w0.phia
        q = C5[(C5.i_sig == j) & (C5.side == s)]
        k0 = int(min(w.i_k0, j)); edges, ext0 = [], []
        for z in q.itertuples():
            nm = v2.KINDS[int(z.kind)]
            for y in setups(int(z.i_key), int(z.i_key), s):
                if (y[0], y[1]) == (nm, int(z.tf)):
                    edges.append((y[2], y[5]))
        say(); say('─' * 150)
        say(f'#{w0.so_lenh}  {KN(s)}  [{v5.tags(w.kt)}{" + phân kỳ CVD kiểu hai" if w.div2 else ""}]  nến setup {tm(k0)}–{tm(int(w.i_k1))}, nến xác nhận {tm(j)}, vào {tm(int(w.i_fill), "%d/%m %H:%M")}')
        say(f'   entry {px(w.fill, j):.2f}, SL {px(w.sl, j):.2f}, khoảng SL {w.s:g}, kết quả {RN[int(w.res_p)]} lúc {tm(int(w.i_exit_p))} ({w.R_p:+.2f}R), ar20 {ar[j]:.2f}, mbr {MBR[j]:.2f}'
            + (f'; phân kỳ: mốc {tm(int(w.div_ref))} → nến {tm(int(w.k_DIV))} (M{int(w.div_tf)})' if w.k_DIV >= 0 else '') + (f'; phân kỳ kiểu hai so với mốc {tm(int(w.d2_ref))}' if w.div2 else ''))
        say('   Mức thân phải đóng vượt: ' + (', '.join(f'{px(e, j):.2f} (nến setup biết lúc {tm(k)})' for k, e in edges) or 'không áp dụng (test lại chuỗi: chỉ cần không đóng xuyên mép xa ' + f'{px(w.zlo if s > 0 else w.zhi, j):.2f})'))
        say(f'   Người học: [{w0.danh_gia}] ' + w0.nhan_xet.replace('\n', ' / '))
        marks = {at(t): 'NGƯỜI HỌC CHỈ' for t in MK.get(w0.so_lenh, [])}
        for i, t in ((int(w.i_k1), 'nến setup'), (j, 'nến xác nhận bản 5'), (int(w.i_fill), 'nến vào bản 5')):
            marks[i] = (marks[i] + ' + ' if i in marks else '') + t
        a = min([k0] + list(marks)) - 8
        table(a, int(w.i_fill) + 3, s, k0, int(w.i_k1), edges, marks)
        card(j, s)
        if w0.so_lenh in (32, 46, 51, 61):
            x = at(MK[w0.so_lenh][0])
            say(f'  VÀO THEO Ý NGƯỜI HỌC — nến {tm(x)}:')
            if x != j:
                card(x, s)
            tf = int(w.div_tf); k = int(w.k_DIV)
            e = ve_ext(k0, x, s)
            say(f'    Cực trị của cụm {tm(k0)}..{tm(x)}: nến {tm(e)}, giá {px(h[e] if s < 0 else l[e], e):.2f}')
            play(x, s, wick_sl(e, x, s), f'Coi {tm(x)} là nến xác nhận')
            if e < x:
                play(x - 1, s, wick_sl(e, x - 1, s), f'Coi {tm(x)} là nến VÀO (SL qua râu {tm(e)}..{tm(x - 1)})')
            else:
                a2 = min(k0, x - 1)
                say(f'    (lúc mở nến {tm(x)} thì cực trị chưa có — chính nến {tm(x)} lập cực trị; SL dưới đây chỉ dùng được các nến {tm(a2)}..{tm(x - 1)})')
                play(x - 1, s, wick_sl(a2, x - 1, s), f'Coi {tm(x)} là nến VÀO')
            say(f'    Bản 5 gốc để so: vào {tm(int(w.i_fill))} giá {px(w.fill, j):.2f}, khoảng SL {w.s:g} → {RN[int(w.res_p)]}')
            follow(x - 15, x, x, s)
            say('  Vì sao có / không có phân kỳ kiểu một khung M1:')
            for i in sorted({e, x}):
                why_div(i, s)
            for y in T[(T.side == s) & T.i_sig.between(x - 2, x)].itertuples():
                say(f'  LỆNH BẢN 5 ĐÃ CÓ sát đó: #{y.Index + 1} [{v5.tags(y.kt)}] xác nhận {tm(int(y.i_sig))}, vào {tm(int(y.i_fill))} giá {px(y.fill, x):.2f}, SL {px(y.sl, x):.2f}, khoảng SL {y.s:g} → {RN[int(y.res_p)]} lúc {tm(int(y.i_exit_p))} ({y.R_p:+.2f}R)')
        if w0.so_lenh == 52:
            say('  GIÁ VÀ CVD TẠI CÁC ĐỈNH:')
            for t in MK[52]:
                peak(at(t), -1, 'Nến')
        if w.k_DIV >= 0 and w0.so_lenh != 52:
            say('  CVD TẠI HAI CỰC TRỊ CỦA PHÂN KỲ MÀ BẢN 5 DÙNG:')
            k, r_, tf = int(w.k_DIV), int(w.div_ref), int(w.div_tf)
            peak(tf_ext(r_, tf, s), s, 'Mốc cũ'); peak(tf_ext(k, tf, s), s, 'Mốc mới')


def ve_ext(a, b, s):
    return a + int(np.argmax(h[a:b + 1] if s < 0 else -l[a:b + 1]))


def tf_ext(k, tf, s):
    """Nến M1 có cực trị trong nến khung tf kết thúc / được biết ở nến k (cùng xô thời gian, cùng phiên)."""
    if D.t[k] // 60 % tf == 0 and tf > 1:                    # nến khung thiếu phút cuối: chỉ biết ở nến đầu của nến khung sau
        k -= 1
    a = k
    while a - 1 >= 0 and k - a + 1 < tf and sess[a - 1] == sess[k] and D.t[a - 1] // (60 * tf) == D.t[k] // (60 * tf):
        a -= 1
    return ve_ext(a, k, s)


# ============================================================ việc 2
def viec2():
    say(); say('═' * 150); say('VIỆC 2 — BA LỆNH BỎ LỠ NÊU Ở NHẬN XÉT LỆNH #32 (18/06, giờ VN)'); say('═' * 150)
    for nm, t0, t1 in (('(a) trap 21:24, xác nhận 21:26', '06-18 21:24', '06-18 21:26'), ('(b) trap 22:11, xác nhận 22:14', '06-18 22:11', '06-18 22:14')):
        a, x = at(t0), at(t1)
        say(); say('─' * 150); say(nm)
        say(f'  Bóng trap theo bản 5 tại {tm(a)}: mức bóng trap buy {px(P["tbx"][a], a):.2f}, mức bóng trap sell {px(P["tsx"][a], a):.2f} (nan = không có); râu trên {P["uw"][a]:g}, râu dưới {P["lw"][a]:g}; '
            f'có trong k_trap: ' + (', '.join(f'phía {KN(z)}' for z in KT[KT.i_key == a].side) or 'KHÔNG'))
        for s in (1, -1):
            say(f'  Bảng nến, các cột cửa tính cho phía {KN(s)}:')
            ed = [(a, max(o[a], c[a]) if s > 0 else min(o[a], c[a]))]
            table(a - 3, x + 8, s, a, a, ed, {a: 'người học: trap', x: 'người học: xác nhận'})
            card(x, s)
            follow(a - 3, x, x + 5, s)
            v = P['tsx'] if s > 0 else P['tbx']; vv = v[a:x + 1]; vv = vv[np.isfinite(vv)]
            say(f'  Nếu vào phía {KN(s)} theo ý người học (xác nhận {tm(x)}):')
            play(x, s, wick_sl(a, x, s), 'SL qua râu xa nhất cụm 1 điểm')
            if len(vv):
                play(x, s, (vv.min() if s > 0 else vv.max()) - s * BUF, 'SL ngay sau bóng trap xa nhất 1 điểm')
    say(); say('─' * 150); say('(c) phân kỳ CVD tại hai đáy 20:44 và 20:58 (phía buy)')
    p, e = at('06-18 20:44'), at('06-18 20:58'); b = at('06-18 21:06')
    ed = [(e, max(o[e], c[e]))]
    table(p - 3, b, 1, e, e, ed, {p: 'người học: đáy 1', e: 'người học: đáy 2'})
    peak(p, 1, 'Đáy 1'); peak(e, 1, 'Đáy 2')
    follow(at('06-18 20:50'), at('06-18 21:03'), b, 1)
    say('  Phân kỳ kiểu một khung M1 (giá phá đáy mà CVD không phá):')
    for i in range(e - 1, e + 4):
        why_div(i, 1)
    say('  Phân kỳ kiểu hai (hàm _div2 gọi thẳng cho phía buy, coi cụm = a .. b; bản 5 chỉ hỏi hàm này khi đã có một ứng viên):')
    for x in range(e, at('06-18 21:05')):
        r = []
        for a in range(max(e - 1, 0), x + 1):
            f, ref = v5._div2(h, l, cvd, sess, np.array([a]), np.array([x]), np.array([1]), v5.W_D2, v5.SKIP_D2)
            r.append(f'{tm(a)}: {"CÓ, mốc " + tm(int(ref[0])) if f[0] else "không"}')
        say(f'    b = {tm(x)}; a = ' + ' | '.join(r))
    q0 = max(e - 60, int(np.flatnonzero(sess == sess[e])[0])); k = ve_ext(q0, e - 3, 1)
    say(f'  Đáy thấp nhất 60 nến trước cụm (bỏ 2 nến sát cụm), cụm bắt đầu ở {tm(e)}: nến {tm(k)}, giá {px(l[k], k):.2f}')
    say('  Nến xác nhận phía buy sau đáy 2 (thân, delta, đóng trong 40 %), và vào theo từng nến:')
    n = 0
    for x in range(e, at('06-18 21:08')):
        g = cgate(x, 1)
        if all(g):
            n += 1
            card(x, 1); say(f'    đóng vượt thân nến {tm(e)}: {yn(x > e and c[x] > max(o[e], c[e]))}')
            play(x, 1, wick_sl(e, x, 1), f'Xác nhận {tm(x)}, SL qua râu {tm(e)}..{tm(x)}')
    if not n:
        say('    (không nến nào đạt cả ba)')
    play(e, 1, wick_sl(e, e, 1), f'Vào ngay sau nến đáy {tm(e)} đóng')


# ============================================================ việc 3
def tab(rows):
    return pd.DataFrame([r for r in rows]).round(3).to_string(index=False)


def viec3():
    say(); say('═' * 150); say(f'VIỆC 3 — SỐ ĐẾM TRÊN {len(T)} LỆNH BẢN 5, GIAI ĐOẠN HỌC ({B.days} phiên)'); say('═' * 150)
    say('n = số lệnh; per_day = lệnh / ngày; sl_tv = SL trung vị (điểm); wr_lo = thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; nua_dau / nua_sau = số lệnh: thắng, R; R_90 = khoảng 90 % của R mỗi lệnh.')
    def L(f, nm):
        x = T[f]
        if not len(x):
            return dict(nhom=nm, n=0)
        r = r19.L(B, x, nm); r.pop('thang_10000', None); return r
    j, s = T.i_sig.values.astype(np.int64), T.side.values.astype(np.int64); buy = s > 0
    wk = np.where(buy, h[j] - c[j], c[j] - l[j]); wf = wk / (h[j] - l[j]); wb = wk / np.abs(c[j] - o[j])
    tb = v5.has(T, 'TRAPB'); al = np.ones(len(T), bool)
    G = (('mọi lệnh', al), ('có bóng trap', tb), ('không bóng trap', ~tb))
    say(); say('3a. RÂU PHÍA ĐÓNG CỬA CỦA NẾN XÁC NHẬN')
    rows = []
    for nm, f in G:
        rows.append(L(f, nm + ' — tất cả'))
        for a, b in ((0, .1), (.1, .2), (.2, .3), (.3, .4)):
            rows.append(L(f & ((wf > a + 1e-9) | (a == 0)) & (wf <= b + 1e-9), f'{nm} — râu {100 * a:.0f}–{100 * b:.0f} % biên độ'))
    say(tab(rows)); rows = []
    for nm, f in G:
        for t, x in (('< 0,5', wb < .5), ('0,5–1', (wb >= .5) & (wb < 1)), ('1–2', (wb >= 1) & (wb <= 2)), ('> 2', wb > 2)):
            rows.append(L(f & x, f'{nm} — râu / thân {t}'))
    say(tab(rows))
    ct = np.where(buy, TOUCH[1][j], TOUCH[-1][j]); lg = np.where(buy, LOOSE[1][j], LOOSE[-1][j])
    assert (ct <= lg).all() and (s * dl[j] > 0).all()
    kb = ve_v5.kich_ban(T)
    N = ~tb
    say(); say('3b. LỆNH KHÔNG CÓ BÓNG TRAP — bóng phe thắng trên nến xác nhận (delta của nến xác nhận luôn thuận lệnh vì là cửa bắt buộc)')
    say('    chạm thân = hàng 8 tick của bóng giao thân; lỏng = bb/bs > 0. Tín hiệu chính theo mục trên trang (mỗi lệnh một mục): chuỗi > phân kỳ > kiệt sức.')
    rows = []
    for nm, f in (('không bóng trap', N), ('phân kỳ CVD', kb == 4), ('kiệt sức', kb == 5), ('test lại chuỗi', kb == 3), ('test lại chuỗi, có bên thất bại', (kb == 3) & (T.nf.values >= 1)),
                  ('test lại chuỗi, không bên thất bại', (kb == 3) & (T.nf.values == 0)), ('không bóng trap, có hấp thụ đi kèm', N & v5.has(T, 'ABS'))):
        for t, x in (('tất cả', al), ('chạm thân: có', ct), ('chạm thân: không', ~ct), ('lỏng: có', lg), ('lỏng: không', ~lg)):
            rows.append(L(f & x, f'{nm} — {t}'))
    say(tab(rows))
    say(); say('3c. LỆNH CÓ BÓNG TRAP — bóng phe thắng trên nến xác nhận')
    say(tab([L(tb & x, 'có bóng trap — ' + t) for t, x in (('tất cả', al), ('chạm thân: có', ct), ('chạm thân: không', ~ct), ('lỏng: có', lg), ('lỏng: không', ~lg))]))
    say(); say('3d. PHÂN KỲ CVD, KHÔNG BÓNG TRAP — xa điểm phân kỳ bao nhiêu')
    say('    nến cực trị = nến M1 lập đỉnh / đáy bên trong nến phân kỳ (nhiều khung thì lấy khung nhỏ nhất); số nến = nến xác nhận − nến cực trị; khoảng cách = |giá đóng nến xác nhận − cực trị| / ar20.')
    d = v5.has(T, 'DIV'); nb, ds = np.full(len(T), -1), np.full(len(T), np.nan)
    for q in np.flatnonzero(d):
        k = tf_ext(int(T.k_DIV.values[q]), int(T.div_tf.values[q]), s[q])
        nb[q] = j[q] - k; ds[q] = s[q] * (c[j[q]] - (l[k] if buy[q] else h[k])) / ar[j[q]]
    rows = []
    for nm, f in (('phân kỳ, không bóng trap', d & N), ('riêng mục Phân kỳ CVD (không cả chuỗi)', kb == 4)):
        rows.append(L(f, nm + ' — tất cả'))
        for t, x in (('0–1 nến', nb <= 1), ('2 nến', nb == 2), ('3 nến', nb == 3), ('4–5 nến', (nb >= 4) & (nb <= 5)), ('6–10 nến', (nb >= 6) & (nb <= 10)), ('> 10 nến', nb > 10)):
            rows.append(L(f & x, f'{nm} — {t}'))
        for t, x in (('< 1 × ar20', ds < 1), ('1–2 × ar20', (ds >= 1) & (ds < 2)), ('2–3 × ar20', (ds >= 2) & (ds <= 3)), ('> 3 × ar20', ds > 3)):
            rows.append(L(f & x, f'{nm} — {t}'))
    say(tab(rows))


def main():
    say('MỔ NHẬN XÉT BẢN 5 — NQ, nến M1, giai đoạn học. Giờ VN (UTC+7) là giờ MỞ nến. Giá = giá hiển thị trên trang (nến trước mốc nối hợp đồng đã trừ 294).')
    say(f'Đối chiếu: các cửa đọc lại khớp v5.signals ({len(S5)} tín hiệu, {len(T)} lệnh); lời kể từng nến setup khớp v5.trap_c / v2.confirm trên {NCHK} nến setup.')
    say('Cột: CVD = CVD phiên sau nến (chỉ biết ở lúc đóng nến, không có đỉnh trong nến); vịtrí = vị trí đóng (0 đáy, 1 đỉnh). Cửa nến xác nhận theo PHÍA của lệnh: thân / delta thuận, 40% = đóng trong 40 % biên độ phía thuận, vượt = đóng vượt thân nến setup')
    say('  (ít nhất một nến setup đã biết trước nến đó; - = chưa có nến setup / không áp dụng). Bên thắng: dot = w_dot, stk = w_stk, wick = w_wick, byond = w_beyond (so với cụm nến setup đã đóng), body = w_body.')
    say('  chạm = có bóng phe thắng mà hàng 8 tick giao thân; lỏng = bb/bs > 0. mbr = trung vị (cao − thấp) 100 nến. Chấm: vào giá mở, R:R 1:2, phí 0,5, kịch bản xấu.')
    viec1(); viec2(); viec3()
    return '\n'.join(OUT) + '\n'


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    txt = main()
    open(os.path.join(HERE, 'out', 'mo_nhan_xet_v5.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)
