"""Đặc trưng theo HÀNG cho lưới M tick bất kỳ (NQ), dựng bằng numpy (không lặp từng nến).
Lưới: row = floor((tick + M//2) / M) — đúng cách chia hàng của indicator (ExhRowGrid (M, M//2)); M=1: mỗi tick một hàng.
Nền: rowBase(M) = TB (volume nến / số hàng có volume theo lưới M) của tối đa 20 nến đóng trước CÓ giao dịch (cần >= 5); volBase = TB tổng volume.
Kiểm: M=8 phải trùng tuyệt đối cache feat_NQ_M*.pkl của nghiên cứu exh_value (python rs_feat.py).
Cache: %TEMP%/exh_rowsize_cache — ngoài repo."""
import os, sys, pickle, tempfile, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../vap_multiplier_2026-11-29')); sys.path.insert(0, os.path.join(HERE, '../exh_value_2026-12-02'))
import common
CACHE = os.path.join(tempfile.gettempdir(), 'exh_rowsize_cache'); os.makedirs(CACHE, exist_ok=True)
DEPTH = 32                                   # soi sâu tối đa 32 tick từ cực trị
def nj(M): return max(6, DEPTH // M)

_raw = {}
def cells(mins):
    """(bar index, tk, bid, ask, vol) từng ô + bảng nến B (o,h,l,c theo tick)."""
    if mins in _raw: return _raw[mins]
    F, B, tick = common.raw('NQ')
    if mins != 1:
        F = F.assign(t=F.t.dt.floor(f'{mins}min')).groupby(['t', 'tk'], as_index=False).sum()
        g = B.groupby(B.t.dt.floor(f'{mins}min')); B = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last())).reset_index()
    B = B.sort_values('t').reset_index(drop=True)
    bi = np.searchsorted(B.t.values, F.t.values); ok = (bi < len(B)); ok[ok] &= B.t.values[bi[ok]] == F.t.values[ok]
    F = F[ok]; bi = bi[ok]
    _raw[mins] = (bi, F.tk.values.astype(np.int64), F.bid.values.astype(float), F.ask.values.astype(float), F.vol.values.astype(float), B)
    return _raw[mins]

def build(mins, M, noise=None, anchor=False):
    """noise=(seed, a): a >= 1: cộng số nguyên đều trong [-a, a] vào bid và ask của mỗi ô có giao dịch (cắt >= 0); a < 1: mỗi hợp đồng rơi với xác suất a
    — mô phỏng lệch vài hợp đồng giữa export và chart. (Nền rowBase/volBase cũng tính lại trên dữ liệu đã nhiễu.)
    anchor=True: hàng M tick đếm TỪ CỰC TRỊ (đỉnh: tick h..h-M+1 là hàng 0; đáy: l..l+M-1) thay vì lưới tuyệt đối — chỉ cho aT/bB/wT/wB."""
    tag = f'fp_M{mins}_g{M}' + (f'_n{noise[0]}_{noise[1]}' if noise else '') + ('_anc' if anchor else '')
    f = os.path.join(CACHE, tag + '.pkl')
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    bi, tk, bid, ask, vol, B = cells(mins); n = len(B)
    if noise:
        r = np.random.default_rng(noise[0]); a = noise[1]
        if a >= 1: bid = np.maximum(0, bid + r.integers(-a, a + 1, len(bid))); ask = np.maximum(0, ask + r.integers(-a, a + 1, len(ask)))
        else: bid = r.binomial(bid.astype(np.int64), 1 - a).astype(float); ask = r.binomial(ask.astype(np.int64), 1 - a).astype(float)   # a < 1: mỗi hợp đồng bị rơi với xác suất a
        vol = bid + ask
        k = vol > 0; bi, tk, bid, ask, vol = bi[k], tk[k], bid[k], ask[k], vol[k]
    o, h, l, c = (B[x].values.astype(np.int64) for x in ('open', 'high', 'low', 'close'))
    off = M // 2; NJ = nj(M)
    row = (tk + off) // M                                    # numpy // làm tròn xuống, đúng với số âm
    rH = (h + off) // M; rL = (l + off) // M
    key = bi.astype(np.int64) * (1 << 32) + (row - row.min())
    u, inv = np.unique(key, return_inverse=True)
    ub = (u >> 32).astype(np.int64)
    nrows = np.bincount(ub, minlength=n); tot = np.bincount(bi, vol, minlength=n); has = nrows > 0
    D = dict(M=M, nrows=nrows, tot=tot, has=has, delta=np.bincount(bi, ask - bid, minlength=n))
    # nền: 20 nến có giao dịch trước đó
    idx = np.flatnonzero(has); per = pd.Series(tot[idx] / nrows[idx]); tv = pd.Series(tot[idx])
    rb = np.full(n, np.nan); vb = np.full(n, np.nan)
    rb[idx] = per.shift(1).rolling(20, min_periods=5).mean().values; vb[idx] = tv.shift(1).rolling(20, min_periods=5).mean().values
    D['rowBase'] = rb; D['volBase'] = vb
    for k_ in 'aT bT bB aB'.split(): D[k_] = np.zeros((n, NJ))
    if anchor:
        jt = (h[bi] - tk) // M; jb = (tk - l[bi]) // M
        D['wT'] = (h - np.maximum(o, c)) // M; D['wB'] = (np.minimum(o, c) - l) // M      # số hàng TRỌN nằm trên/dưới thân
    else:
        jt = rH[bi] - row; jb = row - rL[bi]
        D['wT'] = rH - (np.maximum(o, c) + off) // M; D['wB'] = (np.minimum(o, c) + off) // M - rL
    k = (jt >= 0) & (jt < NJ) & (jb >= 0)                    # ô ngoài [low, high] của file bars (nếu có) bị bỏ như bản gốc
    np.add.at(D['aT'], (bi[k], jt[k]), ask[k]); np.add.at(D['bT'], (bi[k], jt[k]), bid[k])
    k = (jb >= 0) & (jb < NJ) & (jt >= 0)
    np.add.at(D['bB'], (bi[k], jb[k]), bid[k]); np.add.at(D['aB'], (bi[k], jb[k]), ask[k])
    pickle.dump(D, open(f, 'wb'), protocol=4); return D

if __name__ == '__main__':
    old = os.path.join(tempfile.gettempdir(), 'exh_value_cache')
    for mins in (1, 5):
        O = pickle.load(open(os.path.join(old, f'feat_NQ_M{mins}.pkl'), 'rb')); D = build(mins, 8)
        bad = {}
        for k_ in ('nrows', 'wT', 'wB', 'tot', 'delta', 'has'):
            a, b = np.asarray(O[k_], float), np.asarray(D[k_], float); m = O['has'] if k_ != 'has' else np.ones(len(a), bool)
            bad[k_] = int((np.nan_to_num(a[m]) != np.nan_to_num(b[m])).sum())
        for k_ in ('rowBase', 'volBase'):
            a, b = O[k_], D[k_]; m = O['has']; bad[k_] = int((~(np.isclose(a[m], b[m], rtol=1e-12, equal_nan=True))).sum())
        for k_ in ('aT', 'bT', 'bB', 'aB'): bad[k_] = int((O[k_][O['has']] != D[k_][O['has']][:, :6]).sum())
        print('M', mins, 'so o lech so voi cache nghien cuu truoc (phai = 0):', bad, flush=True)
        for M in (1, 2, 3, 4, 6, 8):
            D = build(mins, M); print('  M', M, 'hang/nen TB', round(D['nrows'][D['has']].mean(), 2), 'rowBase trung vi', round(np.nanmedian(D['rowBase']), 2), flush=True)
