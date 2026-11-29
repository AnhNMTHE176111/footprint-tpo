"""Kiểm giả thuyết căn hàng: hàng = bội số GẦN NHẤT của m (nửa thì lên) <=> cộng m // 2 trước khi chia. So với các lệch khác."""
import numpy as np, pandas as pd, rules, gt, t2_fit as T
orig = rules.group
def with_shift(sh):
    def g(b, m, shift=None): return orig(b, m, sh)
    return g
rows = []
for k, m, key, tol in (('NQ', 8, 'nqA', 8), ('GC', 2, 'gc', 3), ('GC18', 2, 'gcM5', 2)):
    d = T.D[k]; i0 = d['idx'][min(t for t in d['idx'] if t >= pd.Timestamp(T.START[k]))]
    for sh in range(m):
        rules.group = with_shift(sh); st = rules.Stats(d['bars'])
        ro = rules.row_of; rules.row_of = lambda t, mm, sh=sh: (t + sh) // mm
        res = rules.run(d['bars'], np.full(len(d['bars']), m), i0=i0, st=st)
        rules.row_of = ro
        e = T.gt.exh_score(T.G, k, d['bars'], res, i0); tp = sum(v[2] for v in e.values()); fp = sum(v[3] for v in e.values()); fn = sum(v[4] for v in e.values())
        C, cover = T.GT[key]
        # tâm hàng theo lệch sh
        cov = set(pd.Timestamp(x) for x in cover); rr = []
        for j, r in enumerate(res):
            b = d['bars'][i0 + j]
            if b['t'] in cov:
                for side, row, v in r['dots']: rr.append((b['t'], 'B' if side > 0 else 'S', min(b['h'], max(b['l'], row * m - sh + (m - 1) / 2.0))))
        nc, nr, h, h2 = gt.dot_match(C, pd.DataFrame(rr, columns=['t', 'col', 'tk']), tol if k != 'NQ' else 4)
        row = dict(ma=k, m=m, cong_truoc_khi_chia=sh, gia_thuyet='<= bội gần nhất' if sh == m // 2 else ('làm tròn lên (.cpp)' if sh == m - 1 else ''), kiet_suc='%d/%d/%d F%.2f' % (tp, fp, fn, 2 * tp / max(1, 2 * tp + fp + fn)),
                   cham='%d R%.2f P%.2f' % (nr, h / max(1, nc), h2 / max(1, nr)))
        if k == 'NQ':
            z = []
            for j, r in enumerate(res):
                t = d['bars'][i0 + j]['t']
                if pd.Timestamp('2026-11-06 07:39') <= t <= pd.Timestamp('2026-11-06 09:01'):
                    for side, lo, hi in r['si']: z.append(((t.hour + 7) * 60 + t.minute, side, (lo * m - sh) * .25, ((hi + 1) * m - sh) * .25))
            hit = sum(1 for tt, s, lo, hi in gt.SI_NQ if any(x[1] == s and abs(x[0] - (int(tt[:2]) * 60 + int(tt[3:]))) <= 1 and x[2] <= hi + 1 and x[3] >= lo - 1 for x in z))
            row['SI'] = '%d vung, %d/10' % (len(z), hit)
        rows.append(row)
rules.group = orig
df = pd.DataFrame(rows).fillna(''); print(df.to_string(index=False)); df.to_csv('out_align.csv', index=False)
