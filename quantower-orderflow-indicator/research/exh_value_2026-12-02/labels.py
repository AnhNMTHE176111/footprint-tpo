"""Nhãn A/B/C/D (định nghĩa bằng số, xem SPEC.md mục 2). Bối cảnh (E, W) là NHÂN QUẢ; kết quả (R, giữ mức) dùng tương lai.
d = bảng phía nến của lib.get (đủ mọi nến, 2 nửa s=+1 / s=-1 cùng độ dài). mark = mảng bool cùng chiều d (tập dấu của luật đang xét)."""
import numpy as np, pandas as pd, sides
P = dict(X=2, K=20, Y=4.0, N=20, M=30)

def ctx_end(d, Y=None, N=None):
    """E — cuối move: mức của nến là cực trị N nến (>= đỉnh N nến trước) và từ đáy thấp nhất N nến tới mức này đã đi >= Y atr."""
    Y = P['Y'] if Y is None else Y; N = P['N'] if N is None else N
    return (d[f'isHi{N}'].values & (d[f'run{N}'].values >= Y))

def ctx_wave(d, mark, X=None, M=None):
    """W — trong sóng: trong M nến trước có dấu CÙNG PHÍA (j) mà tới nến i mức của j chưa bị quét VÀ giá đã đi ngược >= X atr_j từ giá đóng của j.
    (Mọi thứ đã xảy ra trước khi nến i đóng -> nhân quả.)"""
    X = P['X'] if X is None else X; M = P['M'] if M is None else M
    n = len(d) // 2; out = np.zeros(len(d), bool)
    ts = d.t_sweep.values; tg = d[f't_tg{X}'].values; seg = d.seg.values; mk = np.asarray(mark, bool)
    for h0 in (0, n):
        a = slice(h0, h0 + n); mk_, ts_, tg_, sg = mk[a], ts[a], tg[a], seg[a]; o = np.zeros(n, bool)
        for lag in range(1, M + 1):
            # j = i - lag ; điều kiện tại j: là dấu, t_sweep_j > lag (tới i chưa quét, gồm cả nến i), t_tg_j <= lag
            okj = mk_[:-lag] & (ts_[:-lag] > lag) & (tg_[:-lag] <= lag) & (sg[:-lag] == sg[lag:])
            o[lag:] |= okj
        out[a] = o
    return out

def label(d, mark, **kw):
    p = dict(P); p.update(kw)
    E = ctx_end(d, p['Y'], p['N']); W = ctx_wave(d, mark, p['X'], p['M'])
    R = sides.outcome(d, p['X'], p['K']); H = sides.hold(d, p['K'])
    lab = np.full(len(d), 'D', dtype='<U1')
    lab[R] = 'A'; lab[E & (R | H)] = 'C'; lab[W & R] = 'B'
    return pd.DataFrame(dict(E=E, W=W, R=R, H=H, lab=lab))
