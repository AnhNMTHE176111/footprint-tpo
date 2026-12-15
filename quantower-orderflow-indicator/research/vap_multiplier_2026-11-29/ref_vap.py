"""BẢN THAM CHIẾU (chỉ thư viện chuẩn, tính tuần tự từng nến) cho SPEC.md — để đối chiếu C# = Python.

Phần 1  m tự động: mô phỏng tool "VAP Multiplier Recommendation" của CORVEN (lookback 50, min 40, đếm hàng kiểu Round Up của file .cpp),
        cộng "chỉnh rồi check lại" (lặp đề xuất tới khi Keep), giữ m khi đề xuất lặp vòng, đặt lại ở mốc neo (khoảng trống >= 30 phút).
Phần 2  Hàng giá: hàng = bội số GẦN NHẤT của m (nửa thì lên): row(tick) = floor((tick + m div 2) / m).
Phần 3  Dấu theo hàng: chấm (k 1,8 x trung vị mỗi hàng, lớn hơn hẳn hàng kề, sàn 9), stacked imbalance (250%, 3 hàng, sàn 3), kiệt sức (3 hàng <= 0,35 x nền,
        volume nến >= 0,8 x nền, râu >= 2 hàng). Nền của nến i luôn TÍNH LẠI theo m của nến i trên các nến đã đóng trước.

Chạy:  python ref_vap.py --levels <fp_*.csv> --tick 0.25 --symbol NQZ26 --minutes 1 [--from "2026-11-04 00:00" --to "2026-11-06 23:59"]
                         [--target-min 8 --target-max 16] [--fixed-m 0] --out-m m.csv --out-marks marks.csv
Giờ trong file = UTC. --minutes là số phút một nến CỦA FILE (file không được gộp lại ở đây).
"""
import math

# ---------------- hằng số ----------------
LOOKBACK, MIN_VALID, WARM_MIN = 50, 40, 5
MAX_ITER, M_CAP = 16, 1000000
ANCHOR_GAP_MIN = 30.0                      # mốc neo: nến mở sau nến trước >= (phút một nến + 30) phút
BAND_SMALL_TF, BAND_BIG_TF, BIG_TF_MINUTES = (8.0, 16.0), (20.0, 35.0), 5.0
DOT_K, DOT_FLOOR, DOT_BASE_BARS = 1.8, 9.0, 20
SI_RATIO_PCT, SI_RUN, SI_MIN_VOL = 250.0, 3, 3.0
EXH_ROWS, EXH_SMALL, EXH_MIN_BAR_VOL, EXH_WICK_ROWS = 3, 0.35, 0.80, 2
BASE_MIN_BARS = 5

def round_half_up(x): return int(math.floor(x + 0.5))
def floor_div(a, b): return a // b                     # Python: làm tròn XUỐNG, đúng với số âm (C#: CellBigLogic.FloorDiv)
def ceil_div(a, b): return -((-a) // b)

def seed_m(symbol):
    s = (symbol or '').upper().lstrip('/')
    if s.startswith('MNQ') or s.startswith('NQ'): return 8
    if s.startswith('MGC') or s.startswith('GC'): return 2
    return 1

def default_band(minutes):
    return BAND_BIG_TF if (minutes and minutes >= BIG_TF_MINUTES) else BAND_SMALL_TF

def exh_base_bars(minutes): return 20 if not minutes or minutes <= 0 else int(min(20, max(5, math.floor(120 / minutes + 0.5))))

# ---------------- Phần 1: m tự động ----------------
class VapMultiplier:
    """Gọi next_m(t_phut) KHI MỞ nến mới (trả m dùng cho nến đó), rồi close_bar(high, low) khi nến đó đóng."""
    def __init__(self, tmin, tmax, seed, bar_minutes):
        self.tmin, self.tmax, self.mid = float(tmin), float(tmax), (float(tmin) + float(tmax)) * 0.5
        self.seed = max(1, int(seed)); self.m = self.seed
        self.gap = (bar_minutes if bar_minutes and bar_minutes > 0 else 0.0) + ANCHOR_GAP_MIN
        self.hl = []           # (high, low) theo tick của tối đa LOOKBACK nến đã đóng gần nhất (mới nhất ở cuối)
        self.closed = 0        # tổng số nến đã đóng
        self.prev_t = None
        self.last_avg = None; self.last_status = 'insufficient'

    def close_bar(self, high, low):
        self.hl.append((high, low)); self.closed += 1
        if len(self.hl) > LOOKBACK: del self.hl[0]

    def _avg(self, m):
        """(số hàng TB, số nến hợp lệ) trên cửa sổ; đếm như file .cpp, chế độ Round Up."""
        s = 0; n = 0
        for h, l in self.hl:
            if h < l or (h == 0 and l == 0): continue
            lv = ceil_div(h, m) - ceil_div(l, m) + 1
            if lv < 1: continue
            s += lv; n += 1
        return (s / n if n else 0.0), n

    def _suggest(self, m, avg):
        """Một lần đọc bảng của tool: trả m đề xuất (== m nghĩa là Keep)."""
        if self.tmin <= avg <= self.tmax: return m
        est = int(math.floor(m * (avg / self.mid) + 0.5))
        if est < 1: est = 1
        if avg > self.tmax:
            if est <= m: est = m + 1
            if est > M_CAP: est = M_CAP
        else:
            if est >= m: est = max(1, m - 1)
        return est

    def next_m(self, t_min):
        anchor = self.prev_t is not None and (t_min - self.prev_t) >= self.gap
        self.prev_t = t_min
        need = MIN_VALID if self.closed >= MIN_VALID else WARM_MIN
        if self.closed < WARM_MIN:
            self.m = self.seed; self.last_status = 'insufficient'; self.last_avg = None; return self.m
        _, n = self._avg(1)
        if n < min(need, LOOKBACK):
            self.last_status = 'insufficient'; self.last_avg = None; return self.m
        m0 = 1 if anchor else self.m
        self.m = self._settle(m0)
        self.last_avg, _ = self._avg(self.m); self.last_status = 'keep'
        return self.m

    def _settle(self, m0):
        m = m0; seen = {}
        for _ in range(MAX_ITER):
            avg, _n = self._avg(m)
            est = self._suggest(m, avg)
            if est == m: return m
            seen[m] = avg
            if est in seen:
                if m0 == m or m0 == est: return m0
                da, db = abs(seen[m] - self.mid), abs(seen[est] - self.mid)
                if da < db: return m
                if db < da: return est
                return max(m, est)
            m = est
        return m

# ---------------- Phần 2: hàng giá ----------------
def row_of(tick, m): return floor_div(tick + m // 2, m)
def row_low_tick(row, m): return row * m - m // 2
def row_center_tick(row, m): return row_low_tick(row, m) + (m - 1) / 2.0

def group_rows(cells, m):
    """cells: list (tick, bid, ask, vol). Trả dict hàng -> [ask, bid, vol] chỉ từ ô vol > 0."""
    d = {}
    for tk, b, a, v in cells:
        if v <= 0: continue
        r = row_of(tk, m); x = d.get(r)
        if x is None: d[r] = [a, b, v]
        else: x[0] += a; x[1] += b; x[2] += v
    return d

def bar_stats(cells, m):
    """(trung vị volume mỗi hàng, volume TB mỗi hàng, tổng volume) của nến theo m; None nếu nến không có giao dịch."""
    g = group_rows(cells, m)
    if not g: return None
    vs = sorted(x[2] for x in g.values()); n = len(vs)
    tot = 0.0
    for r in sorted(g): tot += g[r][2]                       # cộng theo hàng tăng dần (C#: SortedDictionary)
    med = vs[n // 2] if n % 2 == 1 else (vs[n // 2 - 1] + vs[n // 2]) / 2.0
    return med, tot / n, tot

# ---------------- Phần 3: dấu theo hàng ----------------
def is_bitcoin(symbol):
    """MBT / BTC (Bitcoin futures CME), như SymbolPreset.IsBitcoin."""
    s = (symbol or '').strip().lstrip('/').upper().split(':')[0]
    for p in ('MBT', 'BTC'):
        if s.startswith(p):
            r = s[3:]
            return r == '' or (r[0] in 'FGHJKMNQUVXZ' and 1 <= len(r) - 1 <= 2 and r[1:].isdigit())
    return False

def dot_params(symbol, minutes=0, avg_range_rows=0.0):
    """(k, cửa sổ ±w hàng, che, tối đa mỗi phía). Mã khác 1,8 / 1 / không che / không giới hạn.
    MBT/BTC (2026-12-15, research/mbt_dots_2026-12-15/tf_scale2.py): k 3,0 (dưới 5 phút) / 5,0 (từ 5 phút),
    w = max(2, làm tròn(biên độ TB 20 nến trước theo hàng / 4)), che = w, tối đa 1 chấm mỗi phía."""
    if not is_bitcoin(symbol): return (DOT_K, 1, -1, 0)
    w = max(2, round_half_up(avg_range_rows / 4.0)) if avg_range_rows > 0 else 2
    return (5.0 if (minutes and minutes >= BIG_TF_MINUTES) else 3.0, w, w, 1)

def dots(g, base_median, k=DOT_K, floor=DOT_FLOOR, w=1, hide=-1, cap=0):
    """Trả list (side, row, giá trị bên xét, ask, bid): xanh (side +1, hàng tăng dần) rồi đỏ (side -1, hàng tăng dần).
    Bên xét phải lớn hơn hẳn cùng bên của mọi hàng trong ±w; hide >= 0: bỏ chấm xanh cách chấm đỏ <= hide hàng;
    cap > 0: mỗi phía giữ cap chấm lớn nhất (bằng nhau: hàng thấp), áp sau luật che."""
    if base_median is None or not base_median > 0: return []
    thr = max(k * base_median, floor); blues = []; reds = []
    def lmax(r, v, j):
        for o in range(1, w + 1):
            for q in (r - o, r + o):
                x = g.get(q)
                if x is not None and x[j] >= v: return False
        return True
    for r in sorted(g):
        a, b, v = g[r]
        if b > 0 and b >= thr and lmax(r, b, 1): reds.append((-1, r, b, a, b))
        if a > 0 and a >= thr and lmax(r, a, 0): blues.append((1, r, a, a, b))
    if hide >= 0: blues = [x for x in blues if not any(abs(x[1] - y[1]) <= hide for y in reds)]
    if cap > 0:
        top = lambda xs: sorted(sorted(xs, key=lambda x: (-x[2], x[1]))[:cap], key=lambda x: x[1])
        blues, reds = top(blues), top(reds)
    return blues + reds

def stacked_imbalance(g, ratio_pct=SI_RATIO_PCT, run=SI_RUN, min_vol=SI_MIN_VOL):
    """Trả list (side, hàng thấp nhất, hàng cao nhất): buy trước, sell sau; mỗi phía từ thấp lên cao. Giống StackedImbalanceCalc.Detect trên mảng hàng."""
    if not g: return []
    lo, hi = min(g), max(g); n = hi - lo + 1
    if n < 2: return []
    ask = [g[r][0] if r in g else 0.0 for r in range(lo, hi + 1)]; bid = [g[r][1] if r in g else 0.0 for r in range(lo, hi + 1)]
    ratio = ratio_pct / 100.0; out = []
    for side in (1, -1):
        f = [False] * n
        for i in range(n):
            if side > 0 and i > 0: dom, opp = ask[i], bid[i - 1]
            elif side < 0 and i < n - 1: dom, opp = bid[i], ask[i + 1]
            else: continue
            f[i] = dom > 0 and dom >= min_vol and dom >= ratio * opp - 1e-9
        s = -1
        for i in range(n + 1):
            on = i < n and f[i]
            if on and s < 0: s = i
            if not on and s >= 0:
                if i - s >= max(1, run): out.append((side, lo + s, lo + i - 1))
                s = -1
    return out

def exhaustion(o, h, l, c, g, m, row_base, vol_base):
    """Trả (đỉnh, đáy). row_base / vol_base None = chưa đủ nền."""
    if not g or h <= l or row_base is None or vol_base is None or not row_base > 0: return False, False
    rH, rL = row_of(h, m), row_of(l, m)
    tot = 0.0
    for r in sorted(g): tot += g[r][2]
    maxT = 0.0; maxB = 0.0
    for j in range(EXH_ROWS):
        if rH - j >= rL and (rH - j) in g: maxT = max(maxT, g[rH - j][0])
        if rL + j <= rH and (rL + j) in g: maxB = max(maxB, g[rL + j][1])
    wT = rH - row_of(max(o, c), m); wB = row_of(min(o, c), m) - rL
    ok = tot >= EXH_MIN_BAR_VOL * vol_base; lim = EXH_SMALL * row_base
    return (ok and wT >= EXH_WICK_ROWS and maxT <= lim), (ok and wB >= EXH_WICK_ROWS and maxB <= lim)

class RowBaseline:
    """Giữ Ô GỐC (theo tick) của keep nến đóng gần nhất có giao dịch; thống kê theo m được tính (và nhớ) khi hỏi, nên đổi m là nền tự tính lại."""
    def __init__(self, keep): self.keep = keep; self.q = []          # mỗi phần tử: [cells, {m: stats}]
    def add(self, cells):
        if not any(v > 0 for _, _, _, v in cells): return
        self.q.append([cells, {}])
        if len(self.q) > self.keep: del self.q[0]
    def mean(self, m, n, idx):
        """TB của thống kê idx (0 trung vị hàng, 1 TB hàng, 2 tổng) trên n nến gần nhất, cộng từ cũ tới mới; None nếu chưa đủ BASE_MIN_BARS."""
        js = self.q[-n:]
        if len(js) < BASE_MIN_BARS: return None
        s = 0.0
        for cells, cache in js:
            st = cache.get(m)
            if st is None: st = bar_stats(cells, m); cache.clear(); cache[m] = st      # chỉ nhớ một m (m hiện tại)
            s += st[idx]
        return s / len(js)

def run(bars, symbol, minutes, tmin=None, tmax=None, fixed_m=0, dot_floor=DOT_FLOOR):
    """bars: list (t_phut, o, h, l, c, cells) theo thời gian; cells = list (tick, bid, ask, vol).
    Trả list dict(m, avg, dots, si, exh) cho từng nến. tmin/tmax None = band mặc định theo khung."""
    band = (tmin, tmax) if tmin and tmax else default_band(minutes)
    vap = VapMultiplier(band[0], band[1], seed_m(symbol), minutes)
    n_exh = exh_base_bars(minutes); base = RowBaseline(max(DOT_BASE_BARS, n_exh)); out = []; rng = []
    for t, o, h, l, c, cells in bars:
        m = vap.next_m(t)
        if fixed_m and fixed_m > 0: m = int(fixed_m)
        g = group_rows(cells, m)
        rr = [x / m for x in rng[-DOT_BASE_BARS:]]
        dk, dw, dh, dc = dot_params(symbol, minutes, sum(rr) / len(rr) if len(rr) >= BASE_MIN_BARS else 0.0)
        d = dots(g, base.mean(m, DOT_BASE_BARS, 0), k=dk, floor=dot_floor, w=dw, hide=dh, cap=dc) if g else []
        z = stacked_imbalance(g)
        e = exhaustion(o, h, l, c, g, m, base.mean(m, n_exh, 1), base.mean(m, n_exh, 2))
        out.append(dict(m=m, avg=vap.last_avg, dots=d, si=z, exh=e))
        vap.close_bar(h, l); base.add(cells); rng.append(h - l)
    return out

# ---------------- đọc file + ghi kết quả ----------------
def load_csv(levels_csv, tick, t_from=None, t_to=None):
    """Đọc fp_*.csv + _bars.csv. MỌI nến của file bars đều được trả (nến không có footprint: cells rỗng) vì m chỉ cần High/Low."""
    import csv, datetime
    cells = {}
    with open(levels_csv, newline='') as f:
        for r in csv.DictReader(f):
            t = r['datetime']
            if (t_from and t < t_from) or (t_to and t > t_to): continue
            v = float(r['volume'])
            if v > 0: cells.setdefault(t, []).append((int(round(float(r['price']) / tick)), float(r['bid_vol']), float(r['ask_vol']), v))
    out = []; ep = datetime.datetime(1970, 1, 1)
    with open(levels_csv.replace('.csv', '_bars.csv'), newline='') as f:
        for r in csv.DictReader(f):
            t = r['datetime']
            if (t_from and t < t_from) or (t_to and t > t_to): continue
            tm = (datetime.datetime.strptime(t[:19], '%Y-%m-%d %H:%M:%S') - ep).total_seconds() / 60.0
            out.append((t, tm, *(int(round(float(r[k]) / tick)) for k in ('open', 'high', 'low', 'close')), sorted(cells.get(t, []))))
    out.sort(key=lambda x: x[1]); return out

def fmt(x): return repr(round(x, 10))

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--levels', required=True); ap.add_argument('--tick', type=float, required=True); ap.add_argument('--symbol', default='')
    ap.add_argument('--minutes', type=float, default=1); ap.add_argument('--from', dest='t_from'); ap.add_argument('--to', dest='t_to')
    ap.add_argument('--target-min', type=float, default=0); ap.add_argument('--target-max', type=float, default=0); ap.add_argument('--fixed-m', type=int, default=0)
    ap.add_argument('--out-m'); ap.add_argument('--out-marks'); a = ap.parse_args()
    B = load_csv(a.levels, a.tick, a.t_from, a.t_to)
    res = run([b[1:] for b in B], a.symbol, a.minutes, a.target_min or None, a.target_max or None, a.fixed_m)
    nl = chr(10); cnt = dict(dotB=0, dotS=0, siB=0, siS=0, exhT=0, exhB=0)
    if a.out_m:
        with open(a.out_m, 'w') as f:
            f.write('t,m,avg_levels' + nl)
            for b, r in zip(B, res): f.write('%s,%d,%s' % (b[0][:16], r['m'], '' if r['avg'] is None else fmt(r['avg'])) + nl)
    lines = []
    for b, r in zip(B, res):
        t = b[0][:16]; m = r['m']; hi, lo = b[3], b[4]
        for side, row, v, ak, bd in r['dots']:
            p = min(hi, max(lo, row_center_tick(row, m))) * a.tick; k = 'dotB' if side > 0 else 'dotS'; cnt[k] += 1
            lines.append('%s,%s,%s,,%s' % (t, k, fmt(p), fmt(v)))
        for side, r0, r1 in r['si']:
            k = 'siB' if side > 0 else 'siS'; cnt[k] += 1
            lines.append('%s,%s,%s,%s,%d' % (t, k, fmt(row_low_tick(r0, m) * a.tick), fmt(row_low_tick(r1, m) * a.tick), r1 - r0 + 1))
        if r['exh'][0]: cnt['exhT'] += 1; lines.append('%s,exhT,%s,,' % (t, fmt(hi * a.tick)))
        if r['exh'][1]: cnt['exhB'] += 1; lines.append('%s,exhB,%s,,' % (t, fmt(lo * a.tick)))
    if a.out_marks:
        with open(a.out_marks, 'w') as f: f.write('t,kind,price,price_hi,value' + nl + nl.join(lines) + nl)
    ms = [r['m'] for r in res]
    print('%d nen | m min %d max %d, doi %d lan | %s' % (len(B), min(ms), max(ms), sum(1 for x, y in zip(ms, ms[1:]) if x != y), cnt))
