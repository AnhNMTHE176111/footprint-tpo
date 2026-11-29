"""(a) Nền khi m đổi: tính lại theo m mới hay giữ nền lẫn — đo chênh lệch. (b) Mật độ dấu: hiện tại so với tự động. 20 ngày cuối mỗi file."""
import numpy as np, pandas as pd, common, rules, vapsim, t2_fit
pd.set_option('display.width', 300)
RANGE = {'NQ': ('2026-10-26', '2026-11-21'), 'GC': ('2026-10-12', '2026-11-07')}
FIX = {'NQ': 8, 'GC': 2}
ra, rb = [], []
for sym in ('NQ', 'GC'):
    for mins in (1, 5, 15, 30):
        bars, tick = common.load(sym, *RANGE[sym], mins=mins); st = rules.Stats(bars); n = len(bars)
        Bf = vapsim.bars(sym, mins); S = vapsim.Sim(Bf.high.values, Bf.low.values)
        pos = np.searchsorted(Bf.t.values, np.array([np.datetime64(b['t']) for b in bars]))
        nb = int(min(20, max(5, np.floor(120 / mins + 0.5))))
        def dens(name, res):
            k = len(res); rb.append(dict(ma=sym, khung=mins, luat=name, nen=k, cham_moi_nen=round(sum(len(r['dots']) for r in res) / k, 2), SI_moi_nen=round(sum(len(r['si']) for r in res) / k, 3),
                                         kiet_suc_moi_nen=round(sum(r['exh'][0] + r['exh'][1] for r in res) / k, 3)))
        i0 = 100
        cur = rules.run(bars, np.full(n, FIX[sym]), i0=i0, st=st, n_exh=nb)
        if sym == 'GC':
            tk = t2_fit.tick_runner(bars, np.full(n, 2), 'recalc', i0, st, None, None, None)
            for a, b in zip(cur, tk): a['dots'] = b['dots']; a['si'] = b['si']
        dens('hien tai', cur)
        for band in ((8, 16), (20, 35)):
            ms = S.run(*band, m0=1, t=Bf.t.values, gap_min=mins + 30)[pos]
            R = rules.run(bars, ms, base='recalc', i0=i0, st=st, n_exh=nb); dens('tu dong %d-%d' % band, R)
            for fl in (3, 5): 
                R2 = rules.run(bars, ms, base='recalc', i0=i0, st=st, n_exh=nb, si_kw=dict(minvol=fl), want=('si',)); rb.append(dict(ma=sym, khung=mins, luat='tu dong %d-%d, SI san %d' % (*band, fl), nen=len(R2), SI_moi_nen=round(sum(len(r['si']) for r in R2) / len(R2), 3)))
            M = rules.run(bars, ms, base='mixed', i0=i0, st=st, n_exh=nb)
            ch = np.flatnonzero(ms[1:] != ms[:-1]) + 1; near = np.zeros(n, bool)
            for c in ch: near[c:c + 20] = True
            near = near[i0:]
            dd = np.array([sorted(a['dots']) != sorted(b['dots']) for a, b in zip(R, M)]); de = np.array([a['exh'] != b['exh'] for a, b in zip(R, M)])
            nd = np.array([len(a['dots']) for a in R]); md = np.array([len(b['dots']) for b in M])
            # tỉ số nền (lẫn / tính lại) tại nến ngay sau khi m đổi
            rat = []
            for c in ch[ch >= i0 + 25]:
                js = [j for j in range(c - 40, c) if st.get(j, 1) is not None][-20:]
                if len(js) < 5: continue
                rat.append(sum(st.get(j, int(ms[j]))[0] for j in js) / max(1e-9, sum(st.get(j, int(ms[c]))[0] for j in js)))
            rat = np.array(rat) if rat else np.array([1.0])
            ra.append(dict(ma=sym, khung=mins, band='%d-%d' % band, nen=len(R), so_lan_doi_m=len(ch), nen_trong_20_sau_doi_pct=round(100 * near.mean(), 1),
                           nen_khac_cham_pct=round(100 * dd.mean(), 2), trong_20_sau_doi_khac_cham_pct=round(100 * dd[near].mean(), 2) if near.any() else 0, ngoai_khac_cham_pct=round(100 * dd[~near].mean(), 2),
                           cham_tinh_lai=int(nd.sum()), cham_nen_lan=int(md.sum()), nen_khac_kiet_suc_pct=round(100 * de.mean(), 2),
                           ti_so_nen_lan_tren_tinh_lai_p10_50_90='%.2f/%.2f/%.2f' % tuple(np.percentile(rat, [10, 50, 90])), lech_tren_25pct=round(100 * (np.abs(np.log(rat)) > np.log(1.25)).mean(), 0)))
A = pd.DataFrame(ra); B = pd.DataFrame(rb).fillna('')
print(A.to_string(index=False)); print(B.to_string(index=False)); A.to_csv('out_base_recalc_vs_mixed.csv', index=False); B.to_csv('out_density.csv', index=False)
