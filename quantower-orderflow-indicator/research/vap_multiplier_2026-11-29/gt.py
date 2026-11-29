"""Đáp án CORVEN (đọc lại từ các thư mục research cũ) + hàm chấm điểm."""
import os, json, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..')

def exh_gt():
    g = pd.read_csv(os.path.join(R, 'exh_2026-11-26/gt_sides.csv'), parse_dates=['t_utc'])
    TOP = {'12:35', '12:45', '12:50', '13:30', '13:45'}; BOT = {'12:15', '13:10', '13:20', '13:40', '13:45', '13:50'}
    r = []
    for t in pd.date_range('2026-11-18 12:15', '2026-11-18 14:20', freq='5min'):
        k = t.strftime('%H:%M'); r.append(('GC18', t, 'T', 1, int(k in TOP), int(k in TOP), 'GC_M5')); r.append(('GC18', t, 'B', 1, int(k in BOT), int(k in BOT), 'GC_M5'))
    return pd.concat([g, pd.DataFrame(r, columns=g.columns)])

def exh_score(G, sym, bars, res, i0):
    """res: list kết quả từ nến i0. Trả {mẫu: (CORVEN, mình, trùng, thừa, sót)}."""
    P = pd.DataFrame([(bars[i0 + k]['t'], s, int(v)) for k, r in enumerate(res) for s, v in (('T', r['exh'][0]), ('B', r['exh'][1]))], columns=['t', 'side', 'hit'])
    g = G[G.sym == sym].merge(P, left_on=['t_utc', 'side'], right_on=['t', 'side'], how='left'); g['hit'] = g.hit.fillna(0).astype(int)
    return {s: (int(x.y.sum()), int(x.hit.sum()), int((x.y & x.hit).sum()), int(((1 - x.y) & x.hit).sum()), int((x.y & (1 - x.hit)).sum())) for s, x in g.groupby('sample')}

# ---- chấm NQ ảnh 06/11 (95 chấm, 14:39–16:01 VN) ----
def nqA_gt():
    c = pd.read_csv(os.path.join(R, 'nq_rows_2026-11-26/corven_nq_dots.csv'))
    c = c[(c.vn >= '14:39') & (c.vn <= '16:01')].copy()
    c['t'] = pd.to_datetime('2026-11-06 ' + c.vn) - pd.Timedelta(hours=7)
    c['color'] = c.kind.map({'B': 'xanh', 'R': 'do', 'V': 'tim'}); c['tk'] = c.price / 0.25
    return c[['t', 'color', 'tk']], list(pd.date_range('2026-11-06 07:39', '2026-11-06 09:01', freq='1min'))

def nqB_gt():
    P = os.path.join(R, 'nq_calib_2026-11-24')
    cal = json.load(open(os.path.join(P, 'corven_nq_calib.json'))); raw = pd.read_csv(os.path.join(P, 'corven_nq_raw.csv'))
    bars = pd.read_csv(os.path.join(HERE, '../../../data-export/data-footprint/fp_NQZ26_XCME_Time_20260826-20261124_90d_bars.csv'), parse_dates=['datetime'])
    bars = bars[(bars.datetime >= '2026-11-03 22:00') & (bars.datetime < '2026-11-06 22:00')].reset_index(drop=True)
    t0 = bars.datetime.iloc[0]; good = [n for n, c in cal.items() if c['cost'] <= 2.5]; cover = set()
    bt = bars.set_index('datetime')
    for n in good:
        c = cal[n]
        for k in range(0, 80):
            x = c['x0'] + c['s'] * k
            if x < 62 or x > 1355: continue
            t = t0 + pd.Timedelta(minutes=c['n0'] + k - c['kmin'])
            if t not in bt.index: continue
            yh = c['a'] + c['bb'] * bt.high[t]; yl = c['a'] + c['bb'] * bt.low[t]
            if yh > 270 and yl < 750: cover.add(t)
    raw = raw[raw.frame.isin(good)].copy(); raw['t'] = pd.to_datetime(raw.utc); raw = raw[raw.t.isin(cover)]
    raw['tk'] = np.round(raw.price / 0.25).astype(int); out = []
    for (t, col), g in raw.groupby(['t', 'color']):
        for tk in sorted(g.tk):
            if out and out[-1][0] == t and out[-1][1] == col and tk - out[-1][2] <= 2: continue
            out.append((t, col, tk))
    return pd.DataFrame(out, columns=['t', 'color', 'tk']), sorted(cover)

def gc_gt():
    c = pd.read_csv(os.path.join(R, 'corven_bubbles.csv')); k = pd.read_csv(os.path.join(R, 'corven_bars_control.csv'))
    c['t'] = pd.to_datetime(c.time_utc); c['tk'] = np.round(c.price / 0.1).astype(int)
    cover = sorted(pd.to_datetime(k.time_utc).unique()); c = c[c.t.isin(cover)]
    return c[['t', 'color', 'tk']].drop_duplicates(), cover

def gcM5_gt():
    g = pd.read_csv(os.path.join(R, 'corven_m5_2026-11-18/gt_corven_m5.csv')); g = g[g.type == 'dot'].copy()
    g['t'] = pd.to_datetime(g.bar_time); g['color'] = g.colour.map({'blue': 'xanh', 'red': 'do'}).fillna('tim')
    g['tk'] = g.price_centre / 0.1; g['half'] = (g.blob_y1_px - g.blob_y0_px) / 2 / 1.38
    return g[['t', 'color', 'tk', 'half']], list(pd.date_range('2026-11-18 12:15', '2026-11-18 14:20', freq='5min'))

def dots_frame(bars, res, i0, cover):
    """Chấm của mình -> DataFrame(t, col 'B'/'S', tk = tâm hàng kẹp trong [low, high])."""
    cov = set(pd.Timestamp(x) for x in cover); rows = []
    for k, r in enumerate(res):
        b = bars[i0 + k]
        if b['t'] not in cov: continue
        m = r['m']
        for side, row, v in r['dots']:
            c = row * m - m // 2 + (m - 1) / 2.0
            rows.append((b['t'], 'B' if side > 0 else 'S', min(b['h'], max(b['l'], c))))
    return pd.DataFrame(rows, columns=['t', 'col', 'tk'])

def dot_match(C, Rr, tol):
    """Trả (số chấm CORVEN, số chấm mình, CORVEN có chấm mình khớp, chấm mình có CORVEN khớp)."""
    Rg = {t: g for t, g in Rr.groupby('t')}; Cg = {t: g for t, g in C.groupby('t')}
    half = 'half' in C.columns; hit = 0; hit2 = 0
    for r in C.itertuples():
        g = Rg.get(r.t)
        if g is None: continue
        ok = g if r.color == 'tim' else g[g.col == ('B' if r.color == 'xanh' else 'S')]
        if ((ok.tk - r.tk).abs() <= tol + (r.half if half else 0)).any(): hit += 1
    for r in Rr.itertuples():
        g = Cg.get(r.t)
        if g is None: continue
        ok = g[g.color.isin(['tim', 'xanh' if r.col == 'B' else 'do'])]
        if ((ok.tk - r.tk).abs() <= tol + (ok.half if half else 0)).any(): hit2 += 1
    return len(C), len(Rr), hit, hit2

SI_NQ = [('14:45', 1, 26966, 26970), ('14:49', 1, 27008, 27012), ('14:51', -1, 27000, 27004), ('14:53', 1, 26985, 26988), ('14:55', 1, 27000, 27004),
         ('15:07', -1, 26998, 27004), ('15:12', 1, 26965, 26968), ('15:11', 1, 26982, 26986), ('15:19', 1, 27016, 27022), ('15:30', 1, 26988, 26992)]
def si_score(bars, res, i0, tick=0.25):
    """Vùng của mình trong 14:39–16:01 VN 06/11 so 10 vùng CORVEN: (số vùng mình, số vùng CORVEN có vùng mình trùng)."""
    z = []
    for k, r in enumerate(res):
        t = bars[i0 + k]['t']
        if not (pd.Timestamp('2026-11-06 07:39') <= t <= pd.Timestamp('2026-11-06 09:01')): continue
        m = r['m']; vn = (t.hour + 7) * 60 + t.minute
        for side, lo, hi in r['si']: z.append((vn, side, (lo * m - m // 2) * tick, ((hi + 1) * m - m // 2) * tick))
    hit = 0
    for tt, s, lo, hi in SI_NQ:
        tm = int(tt[:2]) * 60 + int(tt[3:])
        if any(x[1] == s and abs(x[0] - tm) <= 1 and x[2] <= hi + 1 and x[3] >= lo - 1 for x in z): hit += 1
    return len(z), hit
