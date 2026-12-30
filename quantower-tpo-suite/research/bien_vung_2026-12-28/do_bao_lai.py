#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""do_bao_lai.py — đếm số lần báo chạm vùng mỗi phiên, luật cũ và luật 2026-12-30 (HlAlertLog), trên NQ M1 trong bộ đệm vm5_nq.
Trong mỗi nến M1 giá đi O→L→H→C (nến tăng) hoặc O→H→L→C (nến giảm). Chạy: python do_bao_lai.py"""
import math, sys
import multiprocessing as mp
import numpy as np
from do_bien import load, series, H

same = lambda a, b: max(a[0], b[0]) <= min(a[1], b[1])


def walk(job):
    D = load(); ck = {}; res = {}; prev = {}
    for L in range(*job):
        S = series(D, L); st = H.structure(S, H.P, None, None, None, cache=ck)
        if not np.isfinite(st['u']): continue
        a, b = int(D.m30_a[L]), int(D.m30_b[L]); ses = int(D.sess[a])
        r = res.setdefault(ses, dict(old=set(), log=[], new=[], lech=0, cham=0, cho={10: [], 15: []}))
        zs = [(z['lo'], z['hi'], z['side']) for z in H.display(S, st, float(D.o[a]), H.P)]
        inside = {}
        for z in zs:                                    # trạng thái mang sang từ nến M30 trước
            o = [v for k, v in prev.items() if same(k, z)]
            inside[z] = o[0] if o else None
        for k in range(a, b + 1):
            o, h, l, c = D.o[k], D.h[k], D.l[k], D.c[k]
            pts = (o, l, h, c) if c >= o else (o, h, l, c)
            p0 = pts[0]
            for p in pts:
                hit = []
                for z in zs:
                    lo, hi, sd = z; s0 = inside[z]
                    if s0 not in (None, 0) and min(p0, p) <= hi and max(p0, p) >= lo: hit.append((lo if p > p0 else -hi, z, s0))
                    inside[z] = 1 if p > hi else -1 if p < lo else 0
                for _, z, s0 in sorted(hit):
                    r['cham'] += 1; r['lech'] += H.side_of(S.c, z[0], z[1], st['j'], H.P['SideLookback']) != s0
                    r['old'].add((z[0], z[1], s0))
                    ok = True
                    for e in reversed(r['log']):
                        if not same(e, z): break
                        if e[2] == s0: ok = False; break
                    if ok: r['log'].append((z[0], z[1], s0)); r['new'].append(int(D.t[k]))
                    if ok:                              # thử thêm: cùng vùng cùng vai phải cách lần báo trước ≥ m phút
                        for m, q in r['cho'].items():
                            if not any(e[2] == s0 and same(e, z) and D.t[k] - e[3] < m * 60 for e in q): q.append((z[0], z[1], s0, int(D.t[k])))
                p0 = p
        prev = inside
    return res


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = load(); s30 = D.sess[D.m30_a]; n = len(D.m30_t)
    st = [L for L in range(D.L0, n) if L == D.L0 or s30[L] != s30[L - 1]]
    cuts = st[::max(1, math.ceil(len(st) / 8))] + [n]
    with mp.Pool(8) as pool: parts = pool.map(walk, list(zip(cuts[:-1], cuts[1:])))
    R = {k: v for p in parts for k, v in p.items()}
    old = np.array([len(r['old']) for r in R.values()]); new = np.array([len(r['new']) for r in R.values()])
    gap = np.concatenate([np.diff(r['new']) for r in R.values() if len(r['new']) > 1]) / 60
    print('phiên', len(R))
    for nm, x in [('cũ', old), ('mới', new)] + [('mới + chờ %d phút' % m, np.array([len(r['cho'][m]) for r in R.values()])) for m in (10, 15)]: print(nm, 'TB %.1f trung vị %.0f p90 %.0f max %d' % (x.mean(), np.median(x), np.percentile(x, 90), x.max()))
    print('khoảng cách giữa hai lần báo (phút): trung vị %.0f, ≤ 2 phút %.0f %%, ≤ 5 phút %.0f %%' % (np.median(gap), 100 * (gap <= 2).mean(), 100 * (gap <= 5).mean()))
    print('lần chạm mà vai theo nến M30 khác phía giá đi vào:', sum(r['lech'] for r in R.values()), '/', sum(r['cham'] for r in R.values()))
