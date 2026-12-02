"""Gộp số cho SPEC: đếm phép thử, số KTC không chứa 0, đổi dấu train/holdout, độ nhạy nhãn, trùng dấu giữa các lưới."""
import glob, numpy as np, pandas as pd, rs_lib as L, sides
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
r = pd.read_csv('out_r1_grid.csv'); r = r[~((r.bien_the == 'M8a') & (r.muc == 'N8'))]          # M8a N8 = M8a gốc (trùng)
print('so phep so sanh dau - nen (R):', len(r))
sig = r[(r.R_lo > 0) | (r.R_hi < 0)]
print('KTC 95% khong chua 0:', len(sig), '(ky vong do may ~', round(len(r) * .05, 1), ') duong:', (sig.R_lo > 0).sum(), 'am:', (sig.R_hi < 0).sum())
print(sig.groupby(['phut', 'phan']).R_lech.agg(['count', 'mean']))
p = r.pivot_table(index=['bien_the', 'muc'], columns=['phut', 'phan'], values='R_lech', sort=False); p.columns = [f'M{a}_{b}' for a, b in p.columns]
p['cung_dau_4_o'] = (np.sign(p).abs().sum(1) == 4) & (np.sign(p).sum(1).abs() == 4); print(p.to_string())
print('bien the co 4 o cung duong:', ((p.iloc[:, :4] > 0).all(1)).sum(), ' cung am:', ((p.iloc[:, :4] < 0).all(1)).sum(), '/', len(p))
print(r.groupby(['phut', 'phan']).agg(R_lech_tb=('R_lech', 'mean'), R_lech_min=('R_lech', 'min'), R_lech_max=('R_lech', 'max'), ABC_lech_tb=('ABC_lech', 'mean'), giu20_lech_tb=('giu20_lech', 'mean'), giu5_lech_tb=('giu5_lech', 'mean')).round(2))
m = r[r.muc.isin(['goc 0.35', 'N8'])]
print(m[['phut', 'bien_the', 'muc', 'nguong', 'phan', 'n', 'mat_do', 'rau_tick_tv', 'R', 'R_nen', 'R_lech', 'R_lo', 'R_hi', 'giu5', 'giu5_nen', 'giu20', 'giu20_nen', 'A', 'B', 'C', 'D', 'ABC_nen', 'R_nen_chi_dstop', 'R_moi_phia_nen']].to_string(index=False))
print('--- do nhay nhan (muc N8 va goc), R_lech')
S = []
for f in sorted(glob.glob('out_r4_sens_*.csv')):
    s = pd.read_csv(f); s['nhan'] = f[12:-4]; S.append(s)
S = pd.concat(S); S = S[~((S.bien_the == 'M8a') & (S.muc == 'N8'))]
print('so phep thu do nhay:', len(S), 'KTC khong chua 0:', ((S.R_lo > 0) | (S.R_hi < 0)).sum(), 'duong', (S.R_lo > 0).sum(), 'am', (S.R_hi < 0).sum())
q = S[S.muc == 'N8'].pivot_table(index=['nhan', 'bien_the'], columns=['phut', 'phan'], values='R_lech', sort=False); print(q.to_string())
q2 = S[(S.muc == 'goc 0.35') & S.bien_the.isin(['M8a'])].pivot_table(index=['nhan', 'bien_the'], columns=['phut', 'phan'], values=['R', 'R_nen'], sort=False); print(q2.to_string())
print('--- trung dau giua cac luoi (muc N8): % dau cua bien the cung la dau M8a')
for mins in (1, 5):
    d = L.load(mins); v = sides.valid(d, 20); f8 = L.fp(d, mins, 8); m8 = L.eligible(d, f8, 2) & (L.score(f8, 3) <= 0.35) & v; N8 = int(m8.sum())
    for var in L.VARIANTS[1:]:
        M, sch, Kr, W, anc = var; f = L.fp(d, mins, M, anchor=anc) if anc else L.fp(d, mins, M)
        if anc: f['S'] = f['Sraw'] / f8['rb'][:, None]; f['rb'] = f8['rb']; f['vrel'] = f8['vrel']
        el = L.eligible(d, f, W) & v; mk, _ = L.topn(el, L.score(f, Kr), f['S'][:, :Kr].sum(1), N8)
        print(mins, L.vname(var), round(100 * (mk & m8).sum() / N8, 1), ' | goc 0.35: n', int((el & (L.score(f, Kr) <= .35)).sum()), 'trung M8a %', round(100 * (el & (L.score(f, Kr) <= .35) & m8).sum() / N8, 1))
print(pd.read_csv('out_r1_context.csv').to_string(index=False))
