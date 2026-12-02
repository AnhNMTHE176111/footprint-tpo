"""Bảng chính: lưới M × cách quy đổi × mức ngưỡng × M1/M5 × train/holdout. Dấu so với nền (cùng bối cảnh + cùng dstop + cùng râu theo tick), KTC 95% bootstrap theo ngày.
Mức ngưỡng: 'goc 0.35' = như luật; 'N8' = chỉnh ngưỡng để SỐ DẤU bằng luật hiện tại (M=8); 'N8/2', 'N8/4', 'N8/10' = chỉ lấy phần 'sạch' nhất.
Chạy thêm với tham số X K (vd `python r1_grid.py 1 20`) để kiểm độ nhạy nhãn -> out_r4_sens_X{X}_K{K}.csv."""
import sys, numpy as np, pandas as pd, rs_lib as L, sides, labels
X, K = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2, 20)
MAIN = (X, K) == (2, 20)
rows = []; ctxrows = []
for mins in (1, 5):
    d = L.load(mins); v = sides.valid(d, K); nb = {False: (v & ~d.hold).sum() / 2, True: (v & d.hold).sum() / 2}
    f8 = L.fp(d, mins, 8); N8 = int((L.eligible(d, f8, 2) & (L.score(f8, 3) <= 0.35) & v).sum())
    for var in L.VARIANTS:
        M, sch, Kr, W, anc = var; f = L.fp(d, mins, M, anchor=anc) if anc else L.fp(d, mins, M)
        if anc: f['S'] = f['Sraw'] / f8['rb'][:, None]; f['rb'] = f8['rb']; f['vrel'] = f8['vrel']      # dải 8 tick neo cực trị: dùng nền hàng của lưới 8
        el = L.eligible(d, f, W) & v; sc = L.score(f, Kr); sc2 = f['S'][:, :Kr].sum(1)
        levels = [('goc 0.35', el & (sc <= 0.35), 0.35)]
        for nm, n in (('N8', N8), ('N8/2', N8 // 2), ('N8/4', N8 // 4), ('N8/10', N8 // 10)):
            mk, th = L.topn(el, sc, sc2, n); levels.append((nm, mk, th))
        if not MAIN: levels = levels[:2]
        for lv, mk, th in levels:
            Lb = labels.label(d, mk, X=X, K=K)
            ctx = np.where(Lb.W.values, 2, np.where(Lb.E.values, 1, 0)); k1, k2 = L.keys(d, ctx)
            Y = np.c_[Lb.R.values, sides.hold(d, 5), Lb.H.values, Lb.lab.values == 'A', Lb.lab.values == 'B', Lb.lab.values == 'C', Lb.lab.values != 'D'].astype(float)
            for part in (False, True):
                pm = (d.hold.values == part); m = mk & v & pm; b = ~mk & v & pm & (d.wtick.values >= 1)
                if m.sum() < 30: continue
                c2 = L.compare(Y, m, b, k2, d.day.values); c1 = L.compare(Y, m, b, k1, d.day.values, B=200)
                r = dict(phut=mins, bien_the=L.vname(var), M=M, quy_doi=sch, hang_soi=Kr, rau_min=W, muc=lv, nguong=round(float(th), 4), phan='holdout' if part else 'train',
                         n=int(m.sum()), mat_do=round(m.sum() / nb[part], 4), co_nen=round(float(c2['cover']), 3),
                         rau_tick_tv=float(np.median(d.wtick.values[m])), dstop_tv=round(float(np.median(d.dstop.values[m])), 3))
                for j, nm in enumerate(('R', 'giu5', 'giu20', 'A', 'B', 'C', 'ABC')):
                    r[nm] = round(Y[m, j].mean() * 100, 1); r[nm + '_nen'] = round(c2['nen'][j] * 100, 1)
                    if nm in ('R', 'giu5', 'giu20', 'ABC'):
                        r[nm + '_lech'] = round(c2['diff'][j] * 100, 1); r[nm + '_lo'] = round(c2['lo'][j] * 100, 1); r[nm + '_hi'] = round(c2['hi'][j] * 100, 1)
                r['D'] = round(100 - r['ABC'], 1); r['R_nen_chi_dstop'] = round(c1['nen'][0] * 100, 1)
                r['R_moi_phia_nen'] = round(Y[v & pm, 0].mean() * 100, 1)
                rows.append(r); print(mins, L.vname(var), lv, r['phan'], r['n'], r['mat_do'], 'thr', r['nguong'], 'R', r['R'], r['R_nen'], r['R_lech'], (r['R_lo'], r['R_hi']), 'ABC', r['ABC'], r['ABC_nen'], flush=True)
                if lv == 'N8' and MAIN:
                    for cn, cv in (('khong boi canh', 0), ('cuoi da', 1), ('ung ho da', 2)):
                        mm = m & (ctx == cv); bb = b & (ctx == cv)
                        if mm.sum() < 30: continue
                        cc = L.compare(Y, mm, bb, k2, d.day.values, B=500)
                        ctxrows.append(dict(phut=mins, bien_the=L.vname(var), phan=r['phan'], boi_canh=cn, n=int(mm.sum()), R=round(Y[mm, 0].mean() * 100, 1), R_nen=round(cc['nen'][0] * 100, 1),
                                            R_lech=round(cc['diff'][0] * 100, 1), R_lo=round(cc['lo'][0] * 100, 1), R_hi=round(cc['hi'][0] * 100, 1),
                                            giu20=round(Y[mm, 2].mean() * 100, 1), giu20_nen=round(cc['nen'][2] * 100, 1)))
if MAIN:
    pd.DataFrame(rows).to_csv('out_r1_grid.csv', index=False); pd.DataFrame(ctxrows).to_csv('out_r1_context.csv', index=False)
else:
    pd.DataFrame(rows).to_csv(f'out_r4_sens_X{X}_K{K}.csv', index=False)
