"""Kiệt sức NQ theo KHUNG (M1 mốc, M5, M15, M30), hàng cố định 8 tick. Dùng chung cho t1…t6.
- Gộp M1 -> khung lớn: mốc nến = làm tròn xuống theo giờ UTC (floor), nến thiếu phút ở nghỉ phiên vẫn giữ (như Quantower/Sierra).
- Nền theo khung như indicator: N = BaselineWindow.BarsFor = min(20, max(5, floor(120/phút + 0,5))) -> M1 20, M5 20, M15 8, M30 5.
- Dấu chuẩn / nới / bối cảnh: chạy thẳng ref_rule_v2.step (bản chuẩn đã khớp C#) với BASE_BARS = N.
- Nhãn (a) theo số nến của khung; nhãn (b) đo trên đường giá M1 theo số phút giao dịch; nhãn RR (đi ngược r lần khoảng dừng trước khi bị quét).
Cache: %TEMP%/exh_tf_cache (ngoài repo)."""
import os, sys, pickle, tempfile, math, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ('../exh_rowsize_2026-12-02', '../exh_value_2026-12-02', '../vap_multiplier_2026-11-29'): sys.path.insert(0, os.path.join(HERE, p))
import common, rs_feat, ref_rule_v2 as RV
from rs_lib import compare                               # so với nền + bootstrap theo ngày
CACHE = os.path.join(tempfile.gettempdir(), 'exh_tf_cache'); os.makedirs(CACHE, exist_ok=True)
TFS = (1, 5, 15, 30); M = 8; NJ = 12; KMAX = 60; TMAX = 1200
def nbase(mins): return int(min(20, max(5, math.floor(120 / mins + 0.5))))
def cached(tag, fn):
    f = os.path.join(CACHE, tag + '.pkl')
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    x = fn(); pickle.dump(x, open(f, 'wb'), protocol=4); return x

def build_fp(mins, N):
    """Đặc trưng theo hàng 8 tick của mọi nến khung `mins`, nền N nến."""
    bi, tk, bid, ask, vol, B = rs_feat.cells(mins); n = len(B)
    o, h, l, c = (B[x].values.astype(np.int64) for x in ('open', 'high', 'low', 'close'))
    off = M // 2; row = (tk + off) // M; rH = (h + off) // M; rL = (l + off) // M; nr = rH - rL + 1
    key = bi.astype(np.int64) * (1 << 32) + (row - row.min()); u, inv = np.unique(key, return_inverse=True); ub = (u >> 32).astype(np.int64)
    nrows = np.bincount(ub, minlength=n); tot = np.bincount(bi, vol, minlength=n); has = nrows > 0
    D = dict(t=B.t.values, o=o, h=h, l=l, c=c, nrows=nrows, tot=tot, has=has, delta=np.bincount(bi, ask - bid, minlength=n), nr=nr)
    idx = np.flatnonzero(has); per = pd.Series(tot[idx] / nrows[idx]); tv = pd.Series(tot[idx])
    rb = np.full(n, np.nan); vb = np.full(n, np.nan)
    rb[idx] = per.shift(1).rolling(N, min_periods=5).mean().values; vb[idx] = tv.shift(1).rolling(N, min_periods=5).mean().values
    D['rowBase'] = rb; D['volBase'] = vb
    jt = rH[bi] - row; jb = row - rL[bi]
    for k_ in 'aT bT bB aB'.split(): D[k_] = np.zeros((n, NJ))
    k = (jt >= 0) & (jt < NJ) & (jb >= 0); np.add.at(D['aT'], (bi[k], jt[k]), ask[k]); np.add.at(D['bT'], (bi[k], jt[k]), bid[k])
    k = (jb >= 0) & (jb < NJ) & (jt >= 0); np.add.at(D['bB'], (bi[k], jb[k]), bid[k]); np.add.at(D['aB'], (bi[k], jb[k]), ask[k])
    D['wT'] = rH - (np.maximum(o, c) + off) // M; D['wB'] = (np.minimum(o, c) + off) // M - rL
    # --- đặc trưng footprint "giàu" cho nến nhiều hàng ---
    q = np.ceil(nr / 4.0); dl = ask - bid; safe = lambda a, b: np.where(b > 0, a / np.where(b > 0, b, 1), 0.0)
    for nm, j, w in (('T', jt, D['wT']), ('B', jb, D['wB'])):
        mq = (j >= 0) & (j < q[bi]); mw = (j >= 0) & (j < w[bi])
        vq = np.bincount(bi, vol * mq, minlength=n); vw = np.bincount(bi, vol * mw, minlength=n)
        D['vq' + nm] = safe(vq, tot); D['dq' + nm] = safe(np.bincount(bi, dl * mq, minlength=n), vq)      # phần volume / delta ở 1/4 nến sát cực trị
        D['vw' + nm] = safe(vw, tot); D['dw' + nm] = safe(np.bincount(bi, dl * mw, minlength=n), vw)      # phần volume / delta trong râu
    rv_ = np.bincount(inv, vol); urow = (u & ((1 << 32) - 1)) + row.min()
    od = np.lexsort((rv_, ub)); last = np.r_[ub[od][1:] != ub[od][:-1], True]; poc = np.full(n, 0, np.int64); poc[ub[od][last]] = urow[od][last]
    D['pocT'] = np.where(has, (rH - poc) / np.maximum(1, nr - 1), np.nan); D['pocB'] = np.where(has, (poc - rL) / np.maximum(1, nr - 1), np.nan)   # 0 = POC nằm ngay cực trị
    return D

def roll_max_prev(x, n): return pd.Series(x).shift(1).rolling(n, min_periods=n).max().values
def roll_min_incl(x, n): return pd.Series(x).rolling(n + 1, min_periods=n + 1).min().values
def future(x, K):
    n = len(x); pad = np.r_[x.astype(float), np.full(K + 1, np.nan)]
    return pad[np.arange(n)[:, None] + 1 + np.arange(K)[None, :]]
def segs(t, gap_min):
    g = pd.Series(t).diff().dt.total_seconds().div(60).fillna(0).values; return np.cumsum(g >= gap_min)

def rule_flags(mins, N):
    """Chạy bản chuẩn ref_rule_v2 (BASE_BARS = N). Trả dict mảng [2n] (đỉnh rồi đáy): strict, loose, end, wave, shown."""
    def go():
        bars, _ = common.load('NQ', mins=mins); RV.BASE_BARS = N
        _, fl = RV.run([(b['o'], b['h'], b['l'], b['c'], list(zip(b['tk'].tolist(), b['bid'].tolist(), b['ask'].tolist(), b['vol'].tolist()))) for b in bars])
        RV.BASE_BARS = 20
        return {k: np.array([f[top][k] for top in (True, False) for f in fl], bool) for k in ('strict', 'loose', 'end', 'wave', 'shown')}
    return cached(f'flags_M{mins}_N{N}', go)

def build_sides(mins, N, seg='week'):
    """Bảng phía nến (đỉnh s=+1 rồi đáy s=-1, soi gương). seg='week': chỉ ngắt ở khoảng trống >= 3 giờ (cuối tuần/lễ); seg='old': ngắt cả nghỉ phiên hằng ngày (như nghiên cứu trước)."""
    D = build_fp(mins, N); n = len(D['t']); t = pd.Series(D['t'])
    sg = segs(D['t'], mins + 30 if seg == 'old' else 180)
    rng = (D['h'] - D['l']).astype(float); atr = pd.Series(rng).shift(1).rolling(20, min_periods=20).mean().values
    FL_ = rule_flags(mins, N); out = []
    for hf, s in enumerate((1, -1)):
        hi = (D['h'] if s > 0 else -D['l']).astype(float); lo = (D['l'] if s > 0 else -D['h']).astype(float)
        o = s * D['o'].astype(float); c = s * D['c'].astype(float); T = 'T' if s > 0 else 'B'
        S = D['aT'] if s > 0 else D['bB']; OP = D['bT'] if s > 0 else D['aB']; w = D['wT'] if s > 0 else D['wB']; rb = D['rowBase']; vb = D['volBase']
        d = pd.DataFrame(dict(i=np.arange(n), t=D['t'], s=s, seg=sg, atr=atr, L=hi, c=c, hour=t.dt.hour.values, has=D['has'] & (D['h'] > D['l']) & ~np.isnan(rb) & (atr > 0)))
        for j in range(NJ): d[f's{j}'] = S[:, j] / rb
        for k in (2, 3, 4): d[f'max{k}'] = S[:, :k].max(1) / rb
        d['sum3'] = S[:, :3].sum(1) / rb; d['op3'] = OP[:, :3].sum(1) / rb
        own = D['tot'] / np.maximum(1, D['nrows']); d['own3'] = S[:, :3].max(1) / own
        d['wrows'] = w; d['nrows'] = D['nrows']; d['vrel'] = D['tot'] / vb
        d['dstop'] = (hi - c) / atr; d['wick'] = (hi - np.maximum(o, c)) / atr; d['wtick'] = hi - np.maximum(o, c); d['rng'] = rng / atr; d['body'] = (c - o) / atr
        d['dlt'] = s * D['delta'] / D['tot']
        sd = pd.Series(s * np.nan_to_num(D['delta'])); sv = pd.Series(np.nan_to_num(D['tot'])); d['dlt3p'] = (sd.shift(1).rolling(3).sum() / sv.shift(1).rolling(3).sum()).values
        # giàu
        d['sum6_11'] = S[:, 6:].sum(1) / rb; d['op6_11'] = OP[:, 6:].sum(1) / rb; d['sum12'] = S.sum(1) / rb; d['op12'] = OP.sum(1) / rb
        thin = (S / rb[:, None] <= 0.35); d['thin'] = np.where(thin.all(1), NJ, (~thin).argmax(1)); z = S <= 0; d['zero'] = np.where(z.all(1), NJ, (~z).argmax(1))
        d['pocpos'] = D['poc' + T]; d['vq'] = D['vq' + T]; d['dq'] = s * D['dq' + T]; d['vw'] = D['vw' + T]; d['dw'] = s * D['dw' + T]
        for Nn in (5, 10, 20, 50):
            ph = roll_max_prev(hi, Nn); d[f'isHi{Nn}'] = hi >= ph; d[f'gap{Nn}'] = (ph - hi) / atr; d[f'run{Nn}'] = (hi - roll_min_incl(lo, Nn)) / atr
        for k in (5, 10, 20): d[f'tr{k}'] = (c - pd.Series(c).shift(k).values) / atr
        FH = future(hi, KMAX); FLo = future(lo, KMAX); FS = future(sg, KMAX); bad = ~(FS == sg[:, None])
        sw = (FH >= hi[:, None] + 1) & ~bad; ts = np.where(sw.any(1), sw.argmax(1) + 1, KMAX + 1); d['t_sweep'] = ts; d['n_ok'] = (~bad).sum(1)
        for X in (1, 2, 3, 4):
            hit = (FLo <= (c - X * atr)[:, None]) & ~bad; d[f't_tg{X}'] = np.where(hit.any(1), hit.argmax(1) + 1, KMAX + 1)
            up = (FH >= (c + X * atr)[:, None]) & ~bad; d[f't_up{X}'] = np.where(up.any(1), up.argmax(1) + 1, KMAX + 1)
        for k in FL_: d[k] = FL_[k][hf * n:(hf + 1) * n]
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    d['day'] = (d.t + pd.Timedelta(hours=2)).dt.floor('D'); d['us'] = (d.hour >= 13) & (d.hour < 21)
    ts_ = np.sort(d.t.unique()); d['hold'] = (d.t >= ts_[int(len(ts_) * 0.6)]).values
    d['ctx'] = np.where(d.wave, 2, np.where(d.end, 1, 0))                    # bối cảnh như indicator ghi: ủng hộ đà > cuối đà > không
    return d

def path_labels(d, mins):
    """Kết quả đo trên đường giá M1 sau khi nến dấu ĐÓNG (số nến M1 = số phút có giao dịch), tối đa TMAX nến M1, không vượt cuối tuần.
    ts1: nến M1 thứ mấy thì mức bị quét 1 tick; tg1_X / up1_X: đi ngược / đi tiếp X atr (atr của KHUNG) từ giá đóng; rr{r}: đi ngược r x (mức + 1 tick - giá đóng)."""
    _, _, _, _, _, B1 = rs_feat.cells(1); T1 = B1.t.values; H1 = B1.high.values.astype(float); L1 = B1.low.values.astype(float); sg1 = segs(T1, 180).astype(float)
    n2 = len(d); res = {k: np.zeros(n2, np.int32) for k in ['ts1', 'nok1'] + [f'{a}{X}' for a in ('tg1_', 'up1_') for X in (1, 2, 3)] + ['rr1', 'rr2', 'rr4']}
    j0 = np.searchsorted(T1, (d.t + pd.Timedelta(minutes=mins)).values); s = d.s.values; Lv = d.L.values; c = d.c.values; atr = d.atr.values
    pad = lambda x: np.r_[x, np.full(TMAX + 1, np.nan)]
    P = {1: (pad(H1), pad(L1)), -1: (pad(-L1), pad(-H1))}; SG = pad(sg1); ar = np.arange(TMAX)[None, :]
    first = lambda m: np.where(m.any(1), m.argmax(1) + 1, TMAX + 1)
    with np.errstate(invalid='ignore'):
        for a in range(0, n2, 3000):
            for sv in (1, -1):
                r = np.flatnonzero(s[a:a + 3000] == sv) + a
                if not len(r): continue
                idx = j0[r][:, None] + ar; FH = P[sv][0][idx]; FLo = P[sv][1][idx]
                s0 = sg1[np.maximum(0, j0[r] - 1)]; ok = SG[idx] == s0[:, None]
                res['nok1'][r] = ok.sum(1); res['ts1'][r] = first((FH >= Lv[r][:, None] + 1) & ok)
                for X in (1, 2, 3):
                    res[f'tg1_{X}'][r] = first((FLo <= (c[r] - X * atr[r])[:, None]) & ok); res[f'up1_{X}'][r] = first((FH >= (c[r] + X * atr[r])[:, None]) & ok)
                risk = Lv[r] + 1 - c[r]
                for rr in (1, 2, 4): res[f'rr{rr}'][r] = first((FLo <= (c[r] - rr * risk)[:, None]) & ok)
    return pd.DataFrame(res)

_mem = {}
def get(mins, N=None, seg='week'):
    N = N or nbase(mins); k = (mins, N, seg)
    if k in _mem: return _mem[k]
    def go():
        d = build_sides(mins, N, seg)
        if seg == 'week': d = pd.concat([d, path_labels(d, mins)], axis=1)
        return d
    _mem[k] = cached(f'sides_M{mins}_N{N}_{seg}', go); return _mem[k]

# ---------- nhãn ----------
def R_bars(d, X=2, K=20): return ((d[f't_tg{X}'] <= K) & (d[f't_tg{X}'] < d.t_sweep)).values
def H_bars(d, K=20): return (d.t_sweep > K).values
def V_bars(d, K=20): return (d.has & (d.n_ok >= K)).values
def R_time(d, X=2, T=100): return ((d[f'tg1_{X}'] <= T) & (d[f'tg1_{X}'] < d.ts1)).values
def H_time(d, T=100): return (d.ts1 > T).values
def V_time(d, T=100): return (d.has & (d.nok1 >= T)).values
def RR(d, r=2, T=TMAX): return ((d[f'rr{r}'] <= T) & (d[f'rr{r}'] < d.ts1)).values
def abcd(d, R, H):
    lab = np.full(len(d), 'D', dtype='<U1'); E = d.end.values; W = d.wave.values
    lab[R] = 'A'; lab[E & (R | H)] = 'C'; lab[W & R] = 'B'; return lab

# ---------- khoá cân nền ----------
DS_EDGES = np.r_[-1e-9, np.arange(0.1, 2.01, 0.1), 2.5, 3, 4, 99]
def qedges(x, nb): return np.unique(np.quantile(x, np.linspace(0, 1, nb + 1)[1:-1]))
def keys(d, ref, fine=True, ctx=None):
    """Khoá = bối cảnh x dstop x râu (atr). fine: dstop 25 ngăn cố định x râu 8 ngăn phân vị; thô: dstop 8 x râu 4 ngăn phân vị (phân vị lấy trên tập dấu `ref`)."""
    ctx = d.ctx.values if ctx is None else ctx; ds = d.dstop.values; wk = d.wick.values
    kd = np.digitize(ds, DS_EDGES) if fine else np.digitize(ds, qedges(ds[ref], 8))
    kw = np.digitize(wk, qedges(wk[ref], 8 if fine else 4))
    return (ctx * 100 + kd) * 10 + kw

GEO = ['dstop', 'wick', 'rng', 'body']
CTX = ['isHi5', 'isHi10', 'isHi20', 'isHi50', 'gap5', 'gap10', 'gap20', 'gap50', 'run5', 'run10', 'run20', 'run50', 'tr5', 'tr10', 'tr20', 'hour']
FP = ['s0', 's1', 's2', 's3', 's4', 's5', 'max2', 'max3', 'max4', 'sum3', 'op3', 'own3', 'wrows', 'nrows', 'vrel', 'dlt', 'dlt3p']
FPR = FP + ['s6', 's7', 's8', 's9', 's10', 's11', 'sum6_11', 'op6_11', 'sum12', 'op12', 'thin', 'zero', 'pocpos', 'vq', 'dq', 'vw', 'dw']
FPX = [c for c in FPR if c not in ('wrows', 'nrows', 'vrel', 'dlt')]     # footprint "thuần" (bỏ các cột thay thế hình dạng / volume / delta cả nến)

if __name__ == '__main__':
    import lib as old
    for mins in TFS:
        d = get(mins); v = V_bars(d)
        st = d.strict.values; mine = (d.has & (d.vrel >= 0.8) & (d.wrows >= 2) & (d.max3 <= 0.35)).values
        print('M', mins, 'N', nbase(mins), 'nen', len(d) // 2, 'chuan(ref)', st.sum(), 'chuan(vector)', mine.sum(), 'lech', (st != mine).sum(), 'v2', d.shown.sum(),
              '| hop le', v.sum() // 2, 'R2 chuan', R_bars(d)[st & v].mean().round(4), 'atr tv', np.nanmedian(d.atr), 'hang/nen', d.nrows[d.has].mean().round(1), flush=True)
    for mins in (1, 5):                     # đối chiếu nghiên cứu trước (đoạn ngắt kiểu cũ): M1 3.205 dấu R 26,8%; M5 2.185 dấu R 25,3%
        d = get(mins, seg='old'); v = V_bars(d); o = old.get('NQ', mins); m0 = old.cur_rule(o)
        print('doi chieu M', mins, 'dau', (d.strict.values & v).sum(), 'R2', R_bars(d)[d.strict.values & v].mean().round(4), '| cu:', (m0 & o.has.values & (o.n_ok.values >= 20)).sum(),
              'dstop lech', np.nanmax(np.abs(d.dstop.values - o.dstop.values)), 'max3 lech', np.nanmax(np.abs(d.max3.values[o.has.values] - o.max3.values[o.has.values])), 't_sweep lech', (d.t_sweep.values != o.t_sweep.values).sum())
