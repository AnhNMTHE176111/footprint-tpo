"""Khớp hiển thị với đáp án CORVEN: một bộ luật theo hàng, m cố định / m tự động theo các band."""
import sys, numpy as np, pandas as pd, common, rules, gt, vapsim
pd.set_option('display.width', 320); pd.set_option('display.max_columns', 50)
G = gt.exh_gt()
SETS = {'NQ': ('NQ', '2026-11-04 00:00', '2026-11-06 22:00'), 'GC': ('GC', '2026-11-03 00:00', '2026-11-06 22:00'), 'GC18': ('GC18', '2026-11-08 00:00', '2026-11-18 15:10')}
START = {'NQ': '2026-11-05 12:00', 'GC': '2026-11-04 12:00', 'GC18': '2026-11-18 08:00'}
D = {}
for k, (sym, a, b) in SETS.items():
    bars, tick = common.load(sym, a, b); Bf = vapsim.bars(sym)
    D[k] = dict(bars=bars, st=rules.Stats(bars), full=Bf, sim=vapsim.Sim(Bf.high.values, Bf.low.values), idx={x['t']: i for i, x in enumerate(bars)})
GT = dict(nqA=gt.nqA_gt(), nqB=gt.nqB_gt(), gc=gt.gc_gt(), gcM5=gt.gcM5_gt())
_ms = {}
def mseq(k, spec):
    d = D[k]; n = len(d['bars'])
    if isinstance(spec, int): return np.full(n, spec)
    if (k, spec) not in _ms:
        mins = 5 if k == 'GC18' else 1
        full = d['sim'].run(spec[0], spec[1], m0=1, **(dict(t=d['full'].t.values, gap_min=mins + 30) if len(spec) > 2 and spec[2] == 'neo' else {}))
        pos = np.searchsorted(d['full'].t.values, np.array([np.datetime64(b['t']) for b in d['bars']]))
        _ms[(k, spec)] = full[pos]
    return _ms[(k, spec)]
def evaluate(name, spec, base='recalc', dot_kw=None, si_kw=None, exh_kw=None, runner=None):
    row = dict(luat=name); tot = [0, 0, 0]
    for k in ('NQ', 'GC', 'GC18'):
        d = D[k]; ms = mseq(k, spec[k] if isinstance(spec, dict) else spec)
        i0 = d['idx'][min(t for t in d['idx'] if t >= pd.Timestamp(START[k]))]
        res = (runner or rules.run)(d['bars'], ms, base=base, i0=i0, st=d['st'], dot_kw=dot_kw, si_kw=si_kw, exh_kw=exh_kw)
        for s, v in gt.exh_score(G, k, d['bars'], res, i0).items():
            row['KS ' + s] = '%d/%d/%d/%d' % (v[1], v[2], v[3], v[4]); tot[0] += v[2]; tot[1] += v[3]; tot[2] += v[4]
        for key, tol in ((('nqA', 8), ('nqB', 4)) if k == 'NQ' else ((('gc', 3),) if k == 'GC' else (('gcM5', 2),))):
            C, cover = GT[key]; Rr = gt.dots_frame(d['bars'], res, i0, cover); nc, nr, h, h2 = gt.dot_match(C, Rr, tol)
            rc = h / max(nc, 1); pr = h2 / max(nr, 1)
            row['cham ' + key] = '%d R%.2f P%.2f F%.2f' % (nr, rc, pr, 2 * rc * pr / max(1e-9, rc + pr))
            cov = set(pd.Timestamp(x) for x in cover); mm = [r['m'] for j, r in enumerate(res) if d['bars'][i0 + j]['t'] in cov]
            row['m ' + key] = '%d-%d(%g)' % (min(mm), max(mm), np.median(mm))
        if k == 'NQ': row['SI nqA'] = '%d v, %d/10' % gt.si_score(d['bars'], res, i0)
    p = tot[0] / max(1, tot[0] + tot[1]); r = tot[0] / max(1, tot[0] + tot[2]); row['KS tong'] = '%d/%d/%d F%.2f' % (*tot, 2 * p * r / max(1e-9, p + r))
    return row
def tick_runner(bars, ms, base, i0, st, dot_kw, si_kw, exh_kw):
    """Luật chấm THEO TỪNG TICK hiện tại của indicator cho vàng (UnifiedDots bộ Không sót: k 2,0, w = max(4, làm tròn(biên độ TB / 6)), che 2, sàn 9) + SI từng tick sàn 5; kiệt sức như ms."""
    res = rules.run(bars, ms, base=base, i0=i0, st=st, exh_kw=exh_kw, want=('exh',))
    valid = [j for j in range(max(0, i0 - 80), i0) if len(bars[j]['tk'])]
    for k, r in enumerate(res):
        i = i0 + k; b = bars[i]; js = valid[-20:]
        if len(js) >= 5 and len(b['tk']):
            B = sum(st.get(j, 1)[0] for j in js) / len(js); rng = sum(int(bars[j]['tk'].max() - bars[j]['tk'].min()) for j in js) / len(js)
            w = max(4, int(np.floor(rng / 6 + 0.5))); g = rules.group(b, 1)
            r['dots'] = rules.dots_bar(g, B, k=2.0, floor=9, local=w, hide=2); r['si'] = rules.si_bar(g, minvol=5)
        r['m_exh'] = r['m']; r['m'] = 1
        if len(b['tk']): valid.append(i)
    return res
if __name__ == '__main__':
    rows = []
    rows.append(evaluate('HIEN TAI: NQ hang 8; GC cham tung tick, kiet suc hang 2', dict(NQ=8, GC=2, GC18=2)))
    r = evaluate('  (GC: cham theo tung tick hien tai)', dict(NQ=8, GC=2, GC18=2), runner=tick_runner); rows.append({k: v for k, v in r.items() if k in ('luat', 'cham gc', 'cham gcM5')})
    rows.append(evaluate('m co dinh NQ 8, GC 2 (luat hang chung)', dict(NQ=8, GC=2, GC18=2)))
    for band in ((8, 16), (10, 20), (12, 24), (16, 30), (20, 35)):
        rows.append(evaluate('tu dong %d-%d giu+neo, nen tinh lai' % band, band + ('neo',), 'recalc'))
    rows.append(evaluate('tu dong 8-16 giu+neo, nen lan', (8, 16, 'neo'), 'mixed'))
    rows.append(evaluate('tu dong 20-35 giu+neo, nen lan', (20, 35, 'neo'), 'mixed'))
    for m in (1, 2, 3, 4, 6, 8, 10, 12): rows.append(evaluate('m co dinh %d moi ma' % m, m))
    df = pd.DataFrame(rows).fillna(''); print('KS = kiet suc: minh/trung/thua/sot. cham: so cham minh, R = recall, P = precision')
    print(df.to_string(index=False)); df.to_csv('out_fit.csv', index=False)
