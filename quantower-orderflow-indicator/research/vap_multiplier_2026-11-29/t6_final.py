"""Chấm điểm BẢN THAM CHIẾU ref_vap.py (đúng spec) so với đáp án CORVEN, cạnh luật hiện tại của indicator."""
import numpy as np, pandas as pd, common, gt, ref_vap, t2_fit as T
pd.set_option('display.width', 320)
EP = pd.Timestamp('1970-01-01')
def conv(bars): return [((b['t'] - EP).total_seconds() / 60.0, b['o'], b['h'], b['l'], b['c'], list(zip(b['tk'].tolist(), b['bid'].tolist(), b['ask'].tolist(), b['vol'].tolist()))) for b in bars]
def score(name, **kw):
    row = dict(luat=name); tot = [0, 0, 0]
    for k, sym, mins in (('NQ', 'NQZ26', 1), ('GC', 'GCZ26', 1), ('GC18', 'GCZ26', 5)):
        d = T.D[k]; res = ref_vap.run(conv(d['bars']), sym, mins, **{a: (b[k] if isinstance(b, dict) else b) for a, b in kw.items()})
        for r in res: r['dots'] = [x[:3] for x in r['dots']]
        for s, v in gt.exh_score(T.G, k, d['bars'], res, 0).items():
            row['KS ' + s] = '%d/%d/%d/%d' % (v[1], v[2], v[3], v[4]); tot[0] += v[2]; tot[1] += v[3]; tot[2] += v[4]
        for key, tol in ((('nqA', 8), ('nqB', 4)) if k == 'NQ' else ((('gc', 3),) if k == 'GC' else (('gcM5', 2),))):
            C, cover = T.GT[key]; Rr = gt.dots_frame(d['bars'], res, 0, cover); nc, nr, h, h2 = gt.dot_match(C, Rr, tol)
            rc = h / max(nc, 1); pr = h2 / max(nr, 1); row['cham ' + key] = '%d R%.2f P%.2f F%.2f' % (nr, rc, pr, 2 * rc * pr / max(1e-9, rc + pr))
            cov = set(pd.Timestamp(x) for x in cover); mm = [r['m'] for j, r in enumerate(res) if d['bars'][j]['t'] in cov]; row['m ' + key] = '%d-%d(%g)' % (min(mm), max(mm), np.median(mm))
        if k == 'NQ': row['SI nqA'] = '%d v, %d/10' % gt.si_score(d['bars'], res, 0)
    p = tot[0] / max(1, tot[0] + tot[1]); r = tot[0] / max(1, tot[0] + tot[2]); row['KS tong'] = '%d/%d/%d F%.2f' % (*tot, 2 * p * r / max(1e-9, p + r))
    return row
rows = [score('m co dinh theo ma (NQ 8, GC 2), luat hang chung', fixed_m=dict(NQ=8, GC=2, GC18=2)),
        score('TU DONG mac dinh (M1: 8-16; tu M5: 20-35)'),
        score('tu dong 8-16 moi khung', tmin=8, tmax=16),
        score('tu dong 20-35 moi khung', tmin=20, tmax=35)]
df = pd.DataFrame(rows); print(df.to_string(index=False)); df.to_csv('out_final_fit.csv', index=False)
