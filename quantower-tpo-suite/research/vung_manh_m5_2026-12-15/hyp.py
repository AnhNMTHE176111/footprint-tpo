"""Bảng giả thuyết đã chốt trước (P1–P6 + nền) trên bảng trường mốc field2_{mode}.pkl (field.py).

    python hyp.py --half TRAIN                         # NQ (cache mặc định)
    python hyp.py --cache %TEMP%/vm5_gc --period 2025H1 --only P1,P2,P6 --label "GC 2025H1"
    python hyp.py --from 2024-08-01 --to 2025-12-31

Chỉ dùng sự kiện gapthru == 0 của mode (mặc định s25), cả thật lẫn đối chứng (mỗi sự kiện là một lần
"thăm dò" một vị trí giá; cột đếm mô tả trường mốc quanh vị trí đó).
Khoảng 5–95 % bằng lấy mẫu lại theo ngày (`date`) có hoàn lại, NBOOT = 300 vòng, seed 0
(np.random.default_rng(seed).integers(0, số ngày, (NBOOT, số ngày))).

P1  hồi quy tuyến tính, hiệu ứng cố định (date, rth0) (trừ trung bình trong nhóm), y = bnc_10 rồi r2,
    x = log1p[s_today_a, s_1_2_a, s_3_5_a, s_6p_a, o_today_a, o_1_5_a, o_6p_a]
P2  s_today_a == 0, theo old12 = s_1_2_a + s_3_5_a + s_6p_a ∈ [0,1) [1,2) [2,3) [3,5) [5,8) [8,∞)
P3  s_today_a == 0, theo s_3_5_a ∈ [0,1) [1,2) [2,3) [3,∞)
P4  mọi sự kiện, theo s_today_a ∈ [0,1) [1,2) [2,3) [3,∞)
P5  Sopp_a ≥ 7 và Ssame_a ≤ 1 so với toàn bộ
P6  như P1 với x = lnS, lnO, vp, hv, lv, R, smaj, omaj (+ chl nếu có cột Chl_a)
Nền mọi sự kiện, rth0 = 0, rth0 = 1.
"""
import os, sys, argparse
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

NBOOT = 300
SEED = 0
MEAN_M = ('bnc_10', 'bnc_20', 'r2', 'c_r2')
P1_X = ['s_today_a', 's_1_2_a', 's_3_5_a', 's_6p_a', 'o_today_a', 'o_1_5_a', 'o_6p_a']
P6_X = ['lnS', 'lnO', 'vp', 'hv', 'lv', 'R', 'smaj', 'omaj']
ALL = ('P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'BASE')


def period_range(p):
    """'2025H1' -> ('2025-01-01', '2025-06-30')."""
    y, h = p[:4], p[4:].upper()
    return (f'{y}-01-01', f'{y}-06-30') if h == 'H1' else (f'{y}-07-01', f'{y}-12-31')


def select(f, half=None, d_from=None, d_to=None, mode='s25'):
    m = (f['gapthru'] == 0).values
    if 'mode' in f:
        m &= (f['mode'].astype(str) == mode).values
    if half:
        if 'half' not in f:
            import tab
            f = f.assign(half=tab.half_of(f['date']))
        m &= (f['half'] == half).values
    d = f['date'].astype(str).values
    if d_from: m &= d >= d_from
    if d_to: m &= d <= d_to
    return f[m].copy()


def derive(d):
    for c in P1_X:
        d['l_' + c] = np.log1p(d[c].astype(np.float64))
    d['lnS'] = np.log1p(d.Ssame_a.astype(np.float64)); d['lnO'] = np.log1p(d.Sopp_a.astype(np.float64))
    g = lambda *cs: (sum(d[c].astype(np.int64) if c in d else 0 for c in cs) > 0).astype(np.float64)
    d['vp'] = g('VPd_a', 'VPw_a', 'VPc_a'); d['hv'] = g('HVNd_a', 'HVNw_a'); d['lv'] = g('LVNd_a', 'LVNw_a')
    d['R'] = g('Rd_a', 'Ron_a', 'Rw_a'); d['smaj'] = g('Ssamemaj_a'); d['omaj'] = g('Soppmaj_a')
    if 'Chl_a' in d:
        d['chl'] = g('Chl_a')
    d['old12'] = d.s_1_2_a.astype(np.int64) + d.s_3_5_a + d.s_6p_a
    return d


# ============================================================================ hồi quy hiệu ứng cố định
def fe_reg(d, y, X, nboot=NBOOT, seed=SEED):
    """OLS sau khi trừ trung bình trong nhóm (date, rth0). Khoảng: lấy mẫu lại các ngày (cả khối ngày nên trung bình
    nhóm không đổi ⇒ dùng trọng số = số lần ngày được bốc trên dữ liệu đã trừ trung bình)."""
    d = d[np.isfinite(d[y].values)]
    g = d.groupby(['date', 'rth0']).ngroup().values
    Z = np.column_stack([d[y].values.astype(np.float64)] + [d[c].values.astype(np.float64) for c in X])
    Z = Z - pd.DataFrame(Z).groupby(g).transform('mean').values
    Xm, ym = Z[:, 1:], Z[:, 0]
    b = np.linalg.lstsq(Xm, ym, rcond=None)[0]
    dates, inv = np.unique(d['date'].astype(str).values, return_inverse=True)
    nd = len(dates)
    rng = np.random.default_rng(seed)
    P = rng.integers(0, nd, size=(nboot, nd))
    # tích chéo theo ngày: bản lấy mẫu lại = tổng có trọng số (số lần ngày được bốc) của các tích chéo
    k = len(X)
    XtX = np.zeros((nd, k, k)); Xty = np.zeros((nd, k))
    order = np.argsort(inv, kind='stable'); st = np.r_[0, np.cumsum(np.bincount(inv, minlength=nd))]
    Xs, ys = Xm[order], ym[order]
    for q in range(nd):
        a, e = st[q], st[q + 1]
        XtX[q] = Xs[a:e].T @ Xs[a:e]; Xty[q] = Xs[a:e].T @ ys[a:e]
    B = np.full((nboot, k), np.nan)
    for r in range(nboot):
        w = np.bincount(P[r], minlength=nd).astype(np.float64)
        M = np.tensordot(w, XtX, 1); v = w @ Xty
        try:
            B[r] = np.linalg.solve(M, v)
        except np.linalg.LinAlgError:
            B[r] = np.linalg.lstsq(M, v, rcond=None)[0]
    lo, hi = np.nanpercentile(B, 5, axis=0), np.nanpercentile(B, 95, axis=0)
    return pd.DataFrame(dict(x=X, coef=b, lo=lo, hi=hi)), len(d), nd


def reg_table(d, X, names=None, ys=('bnc_10', 'r2')):
    rows = []; info = []
    for y in ys:
        t, n, nd = fe_reg(d, y, X)
        t.insert(0, 'y', y); rows.append(t); info.append(f'{y}: n = {n}, ngày = {nd}')
    t = pd.concat(rows, ignore_index=True)
    if names:
        t['x'] = t['x'].map(dict(zip(X, names)))
    t['sig'] = np.where((t.lo > 0) | (t.hi < 0), '*', '')
    return t, info


# ============================================================================ trung bình + khoảng theo khối ngày
def block_means(g, metrics=MEAN_M, nboot=NBOOT, seed=SEED):
    dates, inv = np.unique(g['date'].astype(str).values, return_inverse=True)
    nd = len(dates)
    X = g[list(metrics)].to_numpy(np.float64); ok = np.isfinite(X)
    S = np.zeros((nd, len(metrics))); N = np.zeros((nd, len(metrics)))
    np.add.at(S, inv, np.where(ok, X, 0.0)); np.add.at(N, inv, ok.astype(np.float64))
    row = dict(n=len(g), n_real=int((g.ctl == 0).sum()), days=nd)
    with np.errstate(invalid='ignore', divide='ignore'):
        mu = S.sum(0) / N.sum(0)
        rng = np.random.default_rng(seed)
        P = rng.integers(0, nd, size=(nboot, nd))
        W = np.zeros((nboot, nd))
        np.add.at(W, (np.repeat(np.arange(nboot), nd), P.ravel()), 1.0)
        mb = (W @ S) / (W @ N)
        lo = np.nanpercentile(mb, 5, axis=0); hi = np.nanpercentile(mb, 95, axis=0)
    for j, m in enumerate(metrics):
        row[m] = f'{mu[j]:.3f} [{lo[j]:.3f}, {hi[j]:.3f}]'
    return row


def bin_table(d, col, edges, name):
    lab = [f'[{a:g},{b:g})' if np.isfinite(b) else f'[{a:g},∞)' for a, b in zip(edges[:-1], edges[1:])]
    b = pd.cut(d[col], edges, labels=lab, right=False)
    rows = []
    for k in lab:
        g = d[b == k]
        if len(g) == 0:
            rows.append({name: k, 'n': 0}); continue
        r = {name: k}; r.update(block_means(g)); rows.append(r)
    return pd.DataFrame(rows)


def run(f, label='', only=ALL, out=print):
    d = derive(f)
    nd = d['date'].nunique()
    out(f'\n######## {label}: {len(d)} sự kiện gapthru = 0 (thật {int((d.ctl == 0).sum())}, đối chứng {int((d.ctl == 1).sum())}), '
        f'{nd} ngày, {d.date.min()} → {d.date.max()}')
    fmt = dict(float_format=lambda x: f'{x:+.4f}')
    if 'BASE' in only:
        rows = []
        for nm, g in (('mọi sự kiện', d), ('rth0 = 0', d[d.rth0 == 0]), ('rth0 = 1', d[d.rth0 == 1])):
            r = {'nhóm': nm}; r.update(block_means(g)); rows.append(r)
        out('\n## Nền\n' + pd.DataFrame(rows).to_string(index=False))
    if 'P1' in only:
        t, info = reg_table(d, ['l_' + c for c in P1_X], [c[:-2] for c in P1_X])
        out('\n## P1 — FE (date, rth0), x = log1p(đếm điểm quay đầu theo tuổi, ± 0,15 U)  [' + '; '.join(info) + ']\n'
            + t.to_string(index=False, **fmt))
    if 'P2' in only:
        g = d[d.s_today_a == 0]
        out(f'\n## P2 — s_today_a == 0 ({len(g)} sự kiện), theo old12 = s_1_2_a + s_3_5_a + s_6p_a\n'
            + bin_table(g, 'old12', [0, 1, 2, 3, 5, 8, np.inf], 'old12').to_string(index=False))
    if 'P3' in only:
        g = d[d.s_today_a == 0]
        out(f'\n## P3 — s_today_a == 0 ({len(g)} sự kiện), theo s_3_5_a\n'
            + bin_table(g, 's_3_5_a', [0, 1, 2, 3, np.inf], 's_3_5_a').to_string(index=False))
    if 'P4' in only:
        out('\n## P4 — mọi sự kiện, theo s_today_a\n'
            + bin_table(d, 's_today_a', [0, 1, 2, 3, np.inf], 's_today_a').to_string(index=False))
    if 'P5' in only:
        rows = []
        r = {'nhóm': 'Sopp_a ≥ 7 & Ssame_a ≤ 1'}; g = d[(d.Sopp_a >= 7) & (d.Ssame_a <= 1)]
        r.update(block_means(g) if len(g) else {'n': 0}); rows.append(r)
        r = {'nhóm': 'toàn bộ'}; r.update(block_means(d)); rows.append(r)
        out('\n## P5\n' + pd.DataFrame(rows).to_string(index=False))
    if 'P6' in only:
        X = P6_X + (['chl'] if 'chl' in d else [])
        t, info = reg_table(d, X)
        out('\n## P6 — FE (date, rth0), x = ' + ', '.join(X) + '  [' + '; '.join(info) + ']\n' + t.to_string(index=False, **fmt))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default=None)
    ap.add_argument('--mode', default='s25')
    ap.add_argument('--half', default=None, help='TRAIN / TEST (lịch của NQ, tab.half_of)')
    ap.add_argument('--from', dest='d_from', default=None)
    ap.add_argument('--to', dest='d_to', default=None)
    ap.add_argument('--period', default=None, help='vd 2025H1')
    ap.add_argument('--only', default=','.join(ALL))
    ap.add_argument('--label', default='')
    a = ap.parse_args()
    import field
    f = field.load(a.cache, a.mode)
    d_from, d_to = (period_range(a.period) if a.period else (a.d_from, a.d_to))
    f = select(f, a.half, d_from, d_to, a.mode)
    only = tuple(x.strip().upper() for x in a.only.split(','))
    run(f, a.label or a.period or a.half or 'toàn bộ', only)


if __name__ == '__main__':
    main()
