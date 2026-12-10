# Dem TAN SUAT diem kich hoat (khong tinh loi lo).
from common import *
import sys
T_BIG = int(sys.argv[1]) if len(sys.argv) > 1 else 60
bars, lv = load('A'); add_session(bars); add_session(lv)
D = pd.read_pickle(os.path.join(CACHE, 'D20.pkl')); B = pd.read_pickle(os.path.join(CACHE, 'bias.pkl')).set_index('trade_day')
br = bars[bars.seg == 'RTH'].copy(); br['m5'] = br.t.dt.floor('5min')
m5 = br.groupby('m5').agg(day=('day', 'first'), o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), hm=('hm', 'first'), n=('open', 'size')).reset_index()
r = lv[lv.seg == 'RTH']
bb = r[r.ask_vol >= T_BIG][['t', 'price', 'ask_vol']].assign(side=1).rename(columns={'ask_vol': 'q'})
bs = r[r.bid_vol >= T_BIG][['t', 'price', 'bid_vol']].assign(side=-1).rename(columns={'bid_vol': 'q'})
bub = pd.concat([bb, bs]); bub['m5'] = bub.t.dt.floor('5min')
BU = {k: g[['price', 'side', 'q']].values for k, g in bub.groupby('m5')}
medr = (m5.h - m5.l).groupby(m5.day).median()
days = sorted(m5.day.unique())
def trig(i, side, m):
    """side=-1: sell. tra (j_loser, gia bong thua xa nhat) hoac None. m = m5 cua 1 ngay (reset index)"""
    k = m.iloc[i]
    if side == -1 and not (k.c < k.o): return None
    if side == 1 and not (k.c > k.o): return None
    bk = BU.get(k.m5)
    if bk is None: return None
    lo, hi = min(k.o, k.c), max(k.o, k.c)
    win = [p for p, s, q in bk if s == side and lo <= p <= hi]
    if not win: return None
    best = None
    for j in ([i, i - 1] if i > 0 else [i]):
        x = m.iloc[j]; bj = BU.get(x.m5)
        if bj is None: continue
        if side == -1: los = [p for p, s, q in bj if s == 1 and p > x.c and p > k.c]
        else: los = [p for p, s, q in bj if s == -1 and p < x.c and p < k.c]
        if los:
            ext = max(los) if side == -1 else min(los)
            if best is None or (side == -1 and ext > best[1]) or (side == 1 and ext < best[1]): best = (j, ext)
    return best
rows = []; allt = 0; nb = 0
for d in days:
    if d not in B.index or days.index(d) == 0: continue
    pd_ = days[days.index(d) - 1]; lev = D.loc[pd_]; Z = round(0.25 * medr[pd_] / TICK) * TICK; h = B.loc[d, 'huong']
    m = m5[m5.day == d].reset_index(drop=True)
    for i in range(len(m)):
        k = m.iloc[i]
        if not (575 <= k.hm < 930): continue   # nen dong 09:40..15:30
        nb += 1
        for side in (-1, 1):
            t = trig(i, side, m)
            if t is None: continue
            allt += 1
            j, ext = t; first = m.iloc[min(i, j)]
            ph = max(m.iloc[j].h, k.h); pl = min(m.iloc[j].l, k.l)
            for name, Lv in (('VAH', lev.vah), ('POC', lev.poc), ('VAL', lev.val)):
                if side == -1:
                    ok = (ext >= Lv - Z) and (first.o <= Lv + Z) and (k.c <= Lv + Z)
                    sl = max(ph, Lv + Z) + 2.0; R = sl - k.c
                else:
                    ok = (ext <= Lv + Z) and (first.o >= Lv - Z) and (k.c >= Lv - Z)
                    sl = min(pl, Lv - Z) - 2.0; R = k.c - sl
                if not ok: continue
                allowed = (name == 'VAH' and side == -1) or (name == 'VAL' and side == 1) or (name == 'POC' and ((h == 'Tang' and side == 1) or (h == 'Giam' and side == -1)))
                fade = (name == 'VAH' and h != 'Giam') or (name == 'VAL' and h != 'Tang')
                dpoc = abs(k.c - lev.poc)
                rows.append(dict(day=d, t=k.m5, hm=k.hm, lvl=name, side=side, huong=h, same=(j == i), R=R, Z=Z, allowed=allowed, fade=fade, poc_ok=(not fade) or dpoc >= 2 * R, medr=medr[pd_]))
X = pd.DataFrame(rows)
print('T_BIG', T_BIG, '| nen M5 trong khung gio:', nb, '| diem kich hoat (moi noi, ca 2 huong):', allt, '= %.2f / ngay' % (allt / (len(days) - 1)))
print('tai moc hom truoc (moi huong):', len(X), '| dung huong theo luat:', X.allowed.sum())
A = X[X.allowed]
print(A.groupby(['lvl', 'side']).size().to_dict())
print('cung nen:', A.same.mean().round(2), '| R diem: ', A.R.describe().round(1).to_dict())
print('R / medRange M5 hom truoc:', (A.R / A.medr).quantile([.1, .25, .5, .75, .9]).round(2).to_dict())
print('fade:', A.fade.sum(), 'fade & POC>=2R:', (A.fade & A.poc_ok).sum())
A2 = A[A.poc_ok]
print('sau loc dich tu nhien:', len(A2), '| so ngay co >=1:', A2.day.nunique(), '/', len(days) - 1)
f = A2.sort_values('t').groupby(['day', 'lvl']).head(1)
print('chi lay lan dau moi moc moi ngay:', len(f), '= %.2f / ngay' % (len(f) / (len(days) - 1)), f.groupby('lvl').size().to_dict(), f.groupby('huong').size().to_dict())
print('theo gio (lan dau):', f.groupby((f.hm // 60)).size().to_dict())
print('R lan dau:', f.R.quantile([.1, .25, .5, .75, .9, 1]).round(1).to_dict())
X.to_pickle(os.path.join(CACHE, 'trig_%d.pkl' % T_BIG))
