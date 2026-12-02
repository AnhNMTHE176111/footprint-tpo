"""Bước 1: đặc trưng theo HÀNG của mọi nến (đúng lưới hàng indicator đang dùng: NQ cố định 8 tick, GC tự động kiểu tool VAP).
Mỗi nến ghi: o,h,l,c (tick), m, tổng volume, delta, số hàng, nền (rowBase, volBase), Ask/Bid của 6 hàng sát đỉnh và sát đáy, râu theo hàng.
Cache: thư mục tạm (%TEMP%/exh_value_cache) — KHÔNG nằm trong repo, đừng commit."""
import os, sys, pickle, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../vap_multiplier_2026-11-29'))
import common, ref_vap as rv
CACHE = os.path.join(tempfile.gettempdir(), 'exh_value_cache'); os.makedirs(CACHE, exist_ok=True)
NJ = 6
FIXED = {'NQ': 8}                      # C#: VapRows.FixedFor — NQ/MNQ cố định 8 tick; mã khác tự động

def build(sym, mins):
    f = os.path.join(CACHE, f'feat_{sym}_M{mins}.pkl')
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    bars, tick = common.load(sym, mins=mins)
    band = rv.default_band(mins); vap = rv.VapMultiplier(band[0], band[1], rv.seed_m(sym), mins)
    n_exh = rv.exh_base_bars(mins); base = rv.RowBaseline(max(rv.DOT_BASE_BARS, n_exh))
    n = len(bars); ep = np.datetime64('1970-01-01T00:00:00')
    D = dict(t=np.array([b['t'].to_datetime64() for b in bars]))
    for k in 'o h l c m nrows wT wB'.split(): D[k] = np.zeros(n, np.int64)
    for k in 'tot delta rowBase volBase'.split(): D[k] = np.full(n, np.nan)
    for k in 'aT bT bB aB'.split(): D[k] = np.zeros((n, NJ))   # aT: Ask hàng rH-j; bT: Bid hàng rH-j; bB: Bid hàng rL+j; aB: Ask hàng rL+j
    D['has'] = np.zeros(n, bool)
    for i, b in enumerate(bars):
        tm = (b['t'].to_datetime64() - ep) / np.timedelta64(1, 'm')
        m = vap.next_m(float(tm))
        if sym in FIXED: m = FIXED[sym]
        cells = list(zip(b['tk'].tolist(), b['bid'].tolist(), b['ask'].tolist(), b['vol'].tolist()))
        g = rv.group_rows(cells, m)
        o, h, l, c = b['o'], b['h'], b['l'], b['c']
        D['o'][i], D['h'][i], D['l'][i], D['c'][i], D['m'][i] = o, h, l, c, m
        if g:
            rb = base.mean(m, n_exh, 1); vb = base.mean(m, n_exh, 2)
            rH, rL = rv.row_of(h, m), rv.row_of(l, m)
            tot = 0.0; dl = 0.0
            for r in sorted(g): tot += g[r][2]; dl += g[r][0] - g[r][1]
            D['has'][i] = True; D['tot'][i] = tot; D['delta'][i] = dl; D['nrows'][i] = len(g)
            if rb is not None: D['rowBase'][i] = rb; D['volBase'][i] = vb
            for j in range(NJ):
                if rH - j >= rL and (rH - j) in g: D['aT'][i, j] = g[rH - j][0]; D['bT'][i, j] = g[rH - j][1]
                if rL + j <= rH and (rL + j) in g: D['bB'][i, j] = g[rL + j][1]; D['aB'][i, j] = g[rL + j][0]
            D['wT'][i] = rH - rv.row_of(max(o, c), m); D['wB'][i] = rv.row_of(min(o, c), m) - rL
        vap.close_bar(h, l); base.add(cells)
    D['tick'] = tick; D['mins'] = mins; D['sym'] = sym
    pickle.dump(D, open(f, 'wb'), protocol=4); return D

if __name__ == '__main__':
    for sym in ('NQ',):   # 2026-12-02: bỏ GC, chỉ NQ
        for mins in (1, 5):
            D = build(sym, mins)
            T, B = cur = None, None
            ok = D['has'] & ~np.isnan(D['rowBase']) & (D['h'] > D['l'])
            vol_ok = D['tot'] >= 0.8 * D['volBase']; lim = 0.35 * D['rowBase']
            top = ok & vol_ok & (D['wT'] >= 2) & (D['aT'][:, :3].max(1) <= lim)
            bot = ok & vol_ok & (D['wB'] >= 2) & (D['bB'][:, :3].max(1) <= lim)
            print(sym, mins, 'nen', len(D['t']), 'co footprint', int(D['has'].sum()), 'dau hien tai', int(top.sum() + bot.sum()),
                  'mat do', round((top.sum() + bot.sum()) / D['has'].sum(), 4), 'm trung vi', int(np.median(D['m'])), flush=True)
