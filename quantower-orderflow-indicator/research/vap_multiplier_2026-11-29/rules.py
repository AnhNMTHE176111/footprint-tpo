"""Luật theo HÀNG giá với m (số tick mỗi hàng) đổi theo từng nến. Bản đo đạc (có cache để quét nhanh); ref_vap.py là bản chuẩn tuần tự."""
import numpy as np

def row_of(t, m): return (t + m // 2) // m            # bội số gần nhất của m (nửa thì làm tròn lên); // của Python làm tròn xuống
def row_low(r, m): return r * m - m // 2

def group(b, m, shift=None):
    """dict hàng -> [ask, bid, vol] (chỉ ô vol > 0). shift: số cộng trước khi chia (mặc định m // 2)."""
    d = {}; sh = m // 2 if shift is None else shift
    for t, bi, a, v in zip(b['tk'].tolist(), b['bid'].tolist(), b['ask'].tolist(), b['vol'].tolist()):
        if v <= 0: continue
        r = (t + sh) // m; x = d.get(r)
        if x is None: d[r] = [a, bi, v]
        else: x[0] += a; x[1] += bi; x[2] += v
    return d

class Stats:
    """Thống kê nền của nến j theo m (cache): (trung vị vol mỗi hàng, TB vol mỗi hàng, tổng vol) hoặc None nếu nến rỗng."""
    def __init__(self, bars): self.bars = bars; self.c = {}
    def get(self, j, m):
        k = (j, m); s = self.c.get(k, 0)
        if s == 0:
            g = group(self.bars[j], m)
            if not g: s = None
            else:
                vs = sorted(x[2] for x in g.values()); n = len(vs); tot = sum(vs)
                med = vs[n // 2] if n % 2 else (vs[n // 2 - 1] + vs[n // 2]) / 2.0
                s = (med, tot / n, tot)
            self.c[k] = s
        return s

Z = (0, 0, 0)
def dots_bar(g, B, k=1.8, floor=9, local=1, hide=-1):
    """Chấm theo hàng: trả list (side, row, value). side +1 = xanh (Ask), -1 = đỏ (Bid)."""
    thr = max(k * B, floor); reds = []; blues = []
    for r in sorted(g):
        a, bi, v = g[r]
        if bi > 0 and bi >= thr and all(g.get(r + o, Z)[1] < bi and g.get(r - o, Z)[1] < bi for o in range(1, local + 1)): reds.append((-1, r, bi))
        if a > 0 and a >= thr and all(g.get(r + o, Z)[0] < a and g.get(r - o, Z)[0] < a for o in range(1, local + 1)): blues.append((1, r, a))
    if hide >= 0: blues = [x for x in blues if not any(abs(x[1] - y[1]) <= hide for y in reds)]
    return blues + reds

def si_bar(g, ratio=2.5, run=3, minvol=1):
    """Stacked imbalance theo hàng: list (side, hàng thấp nhất, hàng cao nhất)."""
    if not g: return []
    lo, hi = min(g), max(g); n = hi - lo + 1
    if n < 2: return []
    ask = [g[r][0] if r in g else 0.0 for r in range(lo, hi + 1)]; bid = [g[r][1] if r in g else 0.0 for r in range(lo, hi + 1)]
    out = []
    for side in (1, -1):
        f = [False] * n
        for i in range(n):
            if side > 0 and i > 0: dom, opp = ask[i], bid[i - 1]
            elif side < 0 and i < n - 1: dom, opp = bid[i], ask[i + 1]
            else: continue
            f[i] = dom > 0 and dom >= minvol and dom >= ratio * opp - 1e-9
        s = None
        for i in range(n + 1):
            on = i < n and f[i]
            if on and s is None: s = i
            if not on and s is not None:
                if i - s >= run: out.append((side, lo + s, lo + i - 1))
                s = None
    return out

def exh_bar(b, g, m, row_base, vol_base, rows=3, a=0.35, cmin=0.80, wick_rows=2):
    if not g or b['h'] <= b['l'] or row_base is None or not row_base > 0: return False, False
    rH, rL = row_of(b['h'], m), row_of(b['l'], m); tot = sum(x[2] for x in g.values())
    sT = [g[rH - j][0] if (rH - j >= rL and rH - j in g) else 0.0 for j in range(rows)]
    sB = [g[rL + j][1] if (rL + j <= rH and rL + j in g) else 0.0 for j in range(rows)]
    wT = rH - row_of(max(b['o'], b['c']), m); wB = row_of(min(b['o'], b['c']), m) - rL
    ok = tot >= cmin * vol_base
    return ok and wT >= wick_rows and max(sT) <= a * row_base, ok and wB >= wick_rows and max(sB) <= a * row_base

def run(bars, mseq, base='recalc', n_dot=20, n_exh=20, i0=0, st=None, dot_kw=None, si_kw=None, exh_kw=None, want=('dots', 'si', 'exh')):
    """Chạy tuần tự. base='recalc': nền của nến i tính lại theo m của nến i trên các nến trước; 'mixed': mỗi nến nộp nền theo m lúc nó đóng.
    Trả list dict(m, dots, si, exh) từ nến i0 (các nến trước i0 chỉ để làm nền)."""
    st = st or Stats(bars); dot_kw = dot_kw or {}; si_kw = si_kw or {}; exh_kw = exh_kw or {}
    valid = []   # chỉ số các nến đã đóng có giao dịch (theo thứ tự)
    out = []
    lo = max(0, i0 - 3 * max(n_dot, n_exh) - 5)
    for i in range(lo, len(bars)):
        b = bars[i]; m = int(mseq[i])
        if i >= i0:
            g = group(b, m); r = dict(m=m, dots=[], si=[], exh=(False, False))
            def base_of(n, idx):
                js = valid[-n:]
                if len(js) < 5: return None
                vals = [st.get(j, m if base == 'recalc' else int(mseq[j]))[idx] for j in js]
                return sum(vals) / len(vals)
            if 'dots' in want:
                B = base_of(n_dot, 0)
                if B is not None and B > 0: r['dots'] = dots_bar(g, B, **dot_kw)
            if 'si' in want: r['si'] = si_bar(g, **si_kw)
            if 'exh' in want:
                rb = base_of(n_exh, 1); vb = base_of(n_exh, 2)
                r['exh'] = exh_bar(b, g, m, rb, vb, **exh_kw)
            out.append(r)
        if len(b['tk']) and b['vol'].sum() > 0: valid.append(i)
    return out
