#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""do.py — đo lớp "Vùng hợp lưu" trên NQZ26 (chỉ đo phản ứng giá, không giả lập lệnh). Chạy: python do.py [so|pu|all]
  so : số vùng, bề rộng, tỉ lệ hẹp đi, % bị loại, độ ổn định
  pu : phản ứng giá tại vùng (đảo trong vùng / xuyên) so với cùng vùng dời ±1,5–4 U, cho từng phương án
Cần bộ đệm của prep.py (HL_CACHE)."""
import os, sys, pickle, tempfile, zlib
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import hl_ref as H

CACHE = os.environ.get('HL_CACHE', os.path.join(tempfile.gettempdir(), 'hl_nq_cache.pkl'))
TICK = 0.25


class Ctx:
    def __init__(self, p=H.P):
        d = pickle.load(open(CACHE, 'rb'))
        m30, self.m1 = d['m30'], d['m1']
        self.S = H.Series(m30['t'], m30['o'], m30['h'], m30['l'], m30['c'], *d['lv'], TICK, 2, p)
        self.piv = {}; self.lv = {}
        self.m1_ptr = np.searchsorted(self.m1['t'], self.S.t)

    def st(self, j, p, keep_all=False):
        S = self.S
        kp = (p['K'], p['M'], p['R'])
        if kp not in self.piv: self.piv[kp] = H.pivots(S, p)
        d = int(S.day_of[j + 1])
        if d not in self.lv: self.lv[d] = H.day_levels(S, d, p)
        return H.structure(S, p, j, self.piv[kp], self.lv[d], keep_all)

    def js(self, first_day=7):
        S = self.S
        return [j for j in range(S.days[first_day][0], S.n - 1) if S.day_of[j + 1] == S.day_of[j]]


def first_touch(C, j, lo, hi, side, u, B=1.0, TOL=0.10):
    """Lần đầu M1 chạm mép gần sau nến j, trong phiên hiện tại. Trả (cls, i_m1) | None. 'tai' = đảo trong vùng, 'pha' = xuyên."""
    S, m1 = C.S, C.m1
    Hh, L, Cc = m1['h'], m1['l'], m1['c']
    i0 = C.m1_ptr[j + 1]; b = S.days[int(S.day_of[j + 1])][1]
    i1 = C.m1_ptr[b + 1] if b + 1 < S.n else len(Hh)
    hit = np.nonzero((L[i0:i1] <= hi) if side > 0 else (Hh[i0:i1] >= lo))[0]
    if len(hit) == 0: return None
    i = i0 + int(hit[0])
    ext = L[i] if side > 0 else Hh[i]; iE = i; done = False
    for k in range(i, min(len(Hh), i + 1380)):
        if side > 0:
            if L[k] < ext: ext, iE = L[k], k
            if (Hh[k] - ext >= B * u and k > iE) or (k == iE and Cc[k] - ext >= B * u): done = True; break
        else:
            if Hh[k] > ext: ext, iE = Hh[k], k
            if (ext - L[k] >= B * u and k > iE) or (k == iE and ext - Cc[k] >= B * u): done = True; break
    depth = ((hi - ext) if side > 0 else (ext - lo)) / u
    return ('tai' if done and depth <= (hi - lo) / u + TOL else 'pha'), i


def react(C, p, keep_all=False, sel=None, mode='hl', nrep=3, min_dist=0.5, drawn=False):
    """Trả list (typ, cls, day). Mỗi (vùng, lần chạm) chỉ tính một lần. mode 'hl' = biên hợp lưu, 'sr' = chỉ dải cụm S/R (≥ WMin)."""
    S = C.S; rows = []; seen = set()
    pp = p if drawn else dict(p, HlMaxSide=99)
    for j in C.js():
        st = C.st(j, p, keep_all); u = st['u']
        if not np.isfinite(u): continue
        now = float(S.c[j])
        for z in H.display(S, st, now, pp):
            if sel is not None and not sel(z): continue
            lo, hi = z['lo'], z['hi']
            if mode == 'sr':
                w = max(z['pmax'] - z['pmin'], p['WMin'] * u)
                lo, hi = ((z['pmax'] - w, z['pmax']) if z['side'] < 0 else (z['pmin'], z['pmin'] + w))
            if lo <= now <= hi: continue
            if (now - hi if now > hi else lo - now) < min_dist * u: continue
            ft = first_touch(C, j, lo, hi, z['side'], u)
            if ft and ('t', lo, hi, z['side'], ft[1]) not in seen:
                seen.add(('t', lo, hi, z['side'], ft[1])); rows.append(('that', ft[0], int(S.day_of[j])))
            for rep in range(nrep):
                r = np.random.RandomState(zlib.crc32(repr((round(lo * 4), round(hi * 4), rep)).encode()) & 0x7fffffff)
                dl = round(float(r.choice([-1, 1]) * r.uniform(1.5, 4.0)) * u / TICK) * TICK
                lo2, hi2 = lo + dl, hi + dl
                if lo2 <= now <= hi2: continue
                sd = 1 if now > hi2 else -1
                if (now - hi2 if sd > 0 else lo2 - now) < min_dist * u: continue
                ft = first_touch(C, j, lo2, hi2, sd, u)
                if ft and ('d', lo2, hi2, sd, ft[1]) not in seen:
                    seen.add(('d', lo2, hi2, sd, ft[1])); rows.append(('doi', ft[0], int(S.day_of[j])))
    return rows


def stat(rows, nb=400, seed=3):
    a = np.array([(r[0] == 'that', r[1] == 'tai', r[2]) for r in rows], dtype=np.int64)
    if len(a) == 0: return 'n=0'

    def f(x):
        t = x[x[:, 0] == 1]; d = x[x[:, 0] == 0]
        return (t[:, 1].mean() * 100 if len(t) else np.nan, d[:, 1].mean() * 100 if len(d) else np.nan)
    pt, pd_ = f(a)
    days = np.unique(a[:, 2]); rs = np.random.RandomState(seed); ds = []
    by = {d: a[a[:, 2] == d] for d in days}
    for _ in range(nb):
        t, d = f(np.concatenate([by[d] for d in rs.choice(days, len(days))]))
        if np.isfinite(t) and np.isfinite(d): ds.append(t - d)
    lo, hi = np.percentile(ds, [5, 95]) if ds else (np.nan, np.nan)
    nt = int((a[:, 0] == 1).sum())
    return 'n=%4d  đảo trong vùng %5.1f %%  đối chứng %5.1f %% (n=%d)  Δ %+5.1f [%+.1f, %+.1f]' % (nt, pt, pd_, len(a) - nt, pt - pd_, lo, hi)


def so(C, p=H.P):
    S = C.S; js = C.js()
    nz, ns, nr, wt, wu, ratio_vp, ratio_un, us = [], [], [], [], [], [], [], []
    n_sr = n_sr_hit = 0; n_vp = n_vp_hit = 0; nb_vp = nb_hit = 0; same = tot = 0; prev = None; n_brk = n_all = 0
    ncomp = []; nlan = []; band = []
    for j in js:
        st_all = C.st(j, p, keep_all=True); u = st_all['u']
        if not np.isfinite(u): continue
        us.append(u); now = float(S.c[j])
        near = [cl for cl in st_all['clusters'] if min(abs(now - cl['pmin']), abs(now - cl['pmax'])) <= p['HlRadius'] * u or cl['pmin'] <= now <= cl['pmax']]
        n_sr += len(near); n_sr_hit += sum(1 for cl in near if cl['names'])
        for L in st_all['levels']:
            dist = 0 if L['lo'] <= now <= L['hi'] else min(abs(now - L['lo']), abs(now - L['hi']))
            if dist > p['HlRadius'] * u: continue
            hit = any(L['lo'] <= cl['pmax'] + p['Tol'] * u and L['hi'] >= cl['pmin'] - p['Tol'] * u for cl in st_all['clusters'])
            n_vp += 1; n_vp_hit += hit
            if L['band']: nb_vp += 1; nb_hit += hit
        st = C.st(j, p)
        zs = H.display(S, st, now, p)
        nz.append(len(zs)); ns.append(sum(1 for z in zs if z['side'] > 0)); nr.append(sum(1 for z in zs if z['side'] < 0))
        for z in zs:
            w = z['hi'] - z['lo']; wt.append(w / TICK); wu.append(w / u); ncomp.append(z['ncomp']); nlan.append(z['n']); band.append(z['band'])
            cl = next(c for c in st['clusters'] if c['pmin'] == z['pmin'] and c['pmax'] == z['pmax'])
            hb = [L for L in st['levels'] if L['band'] and L['lo'] <= cl['pmax'] + p['Tol'] * u and L['hi'] >= cl['pmin'] - p['Tol'] * u]
            if hb:
                ratio_vp.append(w / max(max(L['hi'] - L['lo'] for L in hb), TICK))
                ratio_un.append(w / (max(cl['pmax'], cl['vp_hi']) - min(cl['pmin'], cl['vp_lo'])))
        cur = {(z['lo'], z['hi'], z['side']) for z in zs}
        if prev is not None and S.day_of[j] == S.day_of[j - 1]: tot += len(prev); same += len(prev & cur)
        prev = cur
    q = lambda x, a: float(np.percentile(x, a))
    nz = np.array(nz)
    print('thời điểm (mỗi nến M30): %d · U trung vị %.1f điểm (%.0f tick)' % (len(nz), np.median(us), np.median(us) / TICK))
    print('số vùng mỗi thời điểm: TB %.2f · trung vị %d · tối đa %d · 0 vùng %.0f %% · hỗ trợ TB %.2f · kháng cự TB %.2f' % (nz.mean(), np.median(nz), nz.max(), (nz == 0).mean() * 100, np.mean(ns), np.mean(nr)))
    print('phân bố số vùng:', {int(k): int((nz == k).sum()) for k in np.unique(nz)})
    print('bề rộng: trung vị %.0f tick (%.2f U) · p25 %.0f · p75 %.0f · tối đa %.0f tick' % (q(wt, 50), q(wu, 50), q(wt, 25), q(wt, 75), max(wt)))
    print('so với hộp HVN rộng nhất chạm cụm (n=%d): bề rộng vùng / hộp trung vị %.2f · hẹp hơn hộp %.0f %% ca' % (len(ratio_vp), q(ratio_vp, 50), np.mean(np.array(ratio_vp) < 1) * 100))
    print('so với hợp (union) cụm S/R ∪ VP: trung vị %.2f' % q(ratio_un, 50))
    print('cụm S/R (≥ %d lần, trong bán kính): %d · có VP %.0f %% · bị loại vì đứng một mình %.0f %%' % (p['NMin'], n_sr, n_sr_hit / n_sr * 100, 100 - n_sr_hit / n_sr * 100))
    print('thành phần VP trong bán kính: %d · có cụm S/R %.0f %% · bị loại %.0f %%   (riêng hộp HVN: %d · bị loại %.0f %%)' % (n_vp, n_vp_hit / n_vp * 100, 100 - n_vp_hit / n_vp * 100, nb_vp, 100 - nb_hit / max(nb_vp, 1) * 100))
    print('số thành phần VP mỗi vùng: TB %.1f · 1: %.0f %% · ≥3: %.0f %% · có hộp HVN %.0f %% · số lần va đập trung vị %d' % (np.mean(ncomp), np.mean(np.array(ncomp) == 1) * 100, np.mean(np.array(ncomp) >= 3) * 100, np.mean(band) * 100, np.median(nlan)))
    print('ổn định: %.1f %% vùng giữ nguyên biên sang nến M30 kế tiếp (n=%d)' % (same / max(tot, 1) * 100, tot))


def pu(C, P=H.P):
    print('A  chốt: mọi vùng hợp lưu                     ', stat(react(C, P)))
    print('A2 chốt, chỉ vùng được vẽ (≤ 2 mỗi phía)      ', stat(react(C, P, drawn=True)))
    print('A3 chốt, biên = chỉ dải cụm S/R               ', stat(react(C, P, mode='sr')))
    kc = lambda z: (z['nhigh'] / z['n'] >= 0.6) if z['side'] < 0 else (z['nhigh'] / z['n'] <= 0.4)
    print('B  vùng đúng vai cũ (đỉnh làm kháng cự…)      ', stat(react(C, P, sel=kc)))
    print('B2 vùng đổi vai / lẫn đỉnh đáy                ', stat(react(C, P, sel=lambda z: not kc(z))))
    print('C  cụm S/R đứng một mình (không VP)           ', stat(react(C, P, keep_all=True, sel=lambda z: z['ncomp'] == 0)))
    print('D  vùng có hộp HVN                            ', stat(react(C, P, sel=lambda z: z['band'])))
    print('E  vùng chỉ có đường (POC/VAH/VAL/VWAP)       ', stat(react(C, P, sel=lambda z: not z['band'])))
    print('F  ≥ 2 thành phần                             ', stat(react(C, P, sel=lambda z: z['ncomp'] >= 2)))
    print('G  1 thành phần                               ', stat(react(C, P, sel=lambda z: z['ncomp'] == 1)))
    for nm in (2, 4, 5): print('H  NMin = %d                                  ' % nm, stat(react(C, dict(P, NMin=nm))))
    for wc in (0.2, 0.45): print('I  WC = %.2f U                                ' % wc, stat(react(C, dict(P, WC=wc))))
    for lb in (3, 8, 10): print('J  LB = %2d phiên                              ' % lb, stat(react(C, dict(P, LB=lb))))
    for wm in (0.3, 0.6, 1.0): print('K  HlWMax = %.1f U                            ' % wm, stat(react(C, dict(P, HlWMax=wm))))
    for sp in (0.15, 0.5): print('L  HlSep = %.2f U (chỉ vùng được vẽ)           ' % sp, stat(react(C, dict(P, HlSep=sp), drawn=True)))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    C = Ctx()
    if what in ('so', 'all'): so(C)
    if what in ('pu', 'all'): pu(C)
