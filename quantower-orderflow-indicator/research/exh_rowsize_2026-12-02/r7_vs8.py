"""So THẲNG với luật hiện tại (M8a): tỉ lệ R và tỉ lệ có giá trị (A/B/C) thô của dấu lưới M trừ của dấu M8a, KTC 95% bootstrap theo ngày.
Đây là câu hỏi gốc: đổi sang hàng ít tick hơn thì tỉ lệ dấu có giá trị có tăng không."""
import numpy as np, pandas as pd, rs_lib as L, sides, labels
rows = []
def rate(y, m, di, w):                                       # tỉ lệ theo trọng số ngày, w [B, nd]
    s = np.zeros(w.shape[1]); c = np.zeros(w.shape[1]); np.add.at(s, di[m], y[m]); np.add.at(c, di[m], 1); return (w @ s) / (w @ c)
for mins in (1, 5):
    d = L.load(mins); v = sides.valid(d, 20); ud, di = np.unique(d.day.values, return_inverse=True)
    f8 = L.fp(d, mins, 8); m8 = L.eligible(d, f8, 2) & (L.score(f8, 3) <= 0.35) & v; N8 = int(m8.sum())
    L8 = labels.label(d, m8); y8 = {'R': L8.R.values.astype(float), 'ABC': (L8.lab.values != 'D').astype(float)}
    for var in L.VARIANTS[1:]:
        M, sch, Kr, W, anc = var; f = L.fp(d, mins, M, anchor=anc) if anc else L.fp(d, mins, M)
        if anc: f['S'] = f['Sraw'] / f8['rb'][:, None]; f['rb'] = f8['rb']; f['vrel'] = f8['vrel']
        el = L.eligible(d, f, W) & v; sc = L.score(f, Kr)
        for lv, mk in (('goc 0.35', el & (sc <= 0.35)), ('N8', L.topn(el, sc, f['S'][:, :Kr].sum(1), N8)[0])):
            Lm = labels.label(d, mk); ym = {'R': Lm.R.values.astype(float), 'ABC': (Lm.lab.values != 'D').astype(float)}
            for part in (False, True):
                pm = d.hold.values == part; days = np.unique(di[pm]); rng = np.random.default_rng(0)
                w = np.zeros((1001, len(ud))); w[0, days] = 1
                for b in range(1, 1001): np.add.at(w[b], rng.choice(days, len(days)), 1)
                r = dict(phut=mins, bien_the=L.vname(var), muc=lv, phan='holdout' if part else 'train', n=int((mk & pm).sum()), n_M8a=int((m8 & pm).sum()))
                if r['n'] < 30: continue
                for k in ('R', 'ABC'):
                    a = rate(ym[k], mk & pm, di, w) * 100; b_ = rate(y8[k], m8 & pm, di, w) * 100; df = a - b_
                    r[k] = round(a[0], 1); r[k + '_M8a'] = round(b_[0], 1); r[k + '_chenh'] = round(df[0], 1); r[k + '_lo'], r[k + '_hi'] = np.round(np.nanpercentile(df[1:], [2.5, 97.5]), 1)
                rows.append(r)
r = pd.DataFrame(rows); r.to_csv('out_r7_vs8.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
print(r[r.muc == 'N8'][['phut', 'bien_the', 'phan', 'n', 'R', 'R_M8a', 'R_chenh', 'R_lo', 'R_hi', 'ABC', 'ABC_chenh', 'ABC_lo', 'ABC_hi']].to_string(index=False))
print('so phep thu:', len(r), 'KTC khong chua 0 (R): duong', (r.R_lo > 0).sum(), 'am', (r.R_hi < 0).sum())
