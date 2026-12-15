"""Dò bộ số chấm cho MBT (hàng VAP tự động) để mật độ khớp NQ cùng khung. In chấm/nến tổng và theo phiên (giờ VN)."""
import collections
from common import *

def dots_w(g, base, k, w, hide, floor=9.0):
    if base is None or not base > 0: return []
    thr = max(k * base, floor); blues = []; reds = []
    for r in sorted(g):
        a, b, v = g[r]
        okb = b > 0 and b >= thr and all(not (r + o in g and g[r + o][1] >= b) and not (r - o in g and g[r - o][1] >= b) for o in range(1, w + 1))
        oka = a > 0 and a >= thr and all(not (r + o in g and g[r + o][0] >= a) and not (r - o in g and g[r - o][0] >= a) for o in range(1, w + 1))
        if okb: reds.append(r)
        if oka: blues.append(r)
    if hide >= 0: blues = [x for x in blues if not any(abs(x - y) <= hide for y in reds)]
    return blues + reds

def sim(B, name, mins, fixed_m, band, params):
    """Trả dict params -> list số chấm mỗi nến (cùng m, cùng nền cho mọi params)."""
    vap = R.VapMultiplier(band[0], band[1], R.seed_m(name), mins)
    base = R.RowBaseline(20); out = {p: [] for p in params}; ms = []
    for t, o, h, l, c, cells in [b[1:] for b in B]:
        m = vap.next_m(t)
        if fixed_m: m = fixed_m
        ms.append(m)
        g = R.group_rows(cells, m); bm = base.mean(m, 20, 0)
        for p in params: out[p].append(len(dots_w(g, bm, *p)) if g else 0)
        vap.close_bar(h, l); base.add(cells)
    return out, ms

def sess(tm):
    h = vn_hour(tm)
    return 'A' if 5 <= h < 14 else ('E' if 14 <= h < 20 else 'M')   # Á 5-14h, Âu 14-20h, Mỹ 20-5h (giờ VN)

if __name__ == '__main__':
    params = [(1.8, 1, -1), (2.5, 1, -1), (3.0, 1, -1), (2.5, 2, -1), (3.0, 2, -1), (2.5, 2, 2), (3.0, 2, 2), (3.0, 3, 2), (3.5, 2, 2), (4.0, 2, 2)]
    for sym, mode in (('NQ', 'fixed8'), ('MBT', 'auto'), ('MBT', 'auto-nqband'), ('MBT', 'fixed2')):
        B0 = load(sym); name = FILES[sym][2]
        for mins in (1, 5, 15):
            B = resample(B0, mins)
            band = R.default_band(mins)
            if mode == 'auto-nqband': band = (4.0, 8.0) if mins < 5 else (10.0, 18.0)
            fx = 8 if mode == 'fixed8' else (2 if mode == 'fixed2' else 0)
            pp = params[:1] if sym == 'NQ' else params
            out, ms = sim(B, name, mins, fx, band, pp)
            ss = [sess(b[1]) for b in B]
            mc = collections.Counter(ms)
            print(f'{sym} {mode} M{mins} n={len(B)} m={dict(sorted(mc.most_common(4)))}', flush=True)
            for p in pp:
                v = out[p]; tot = sum(v) / len(v)
                by = {s: sum(x for x, y in zip(v, ss) if y == s) / max(1, ss.count(s)) for s in 'AEM'}
                print(f'   k{p[0]} w{p[1]} che{p[2]}: {tot:.2f}/nen  (A {by["A"]:.2f} E {by["E"]:.2f} M {by["M"]:.2f})', flush=True)
