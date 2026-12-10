# Pheu: gia co cham moc khong, cham roi co diem kich hoat khong. Nhieu loai moc. KHONG tinh loi lo.
from common import *; from prof import *
import sys
T_BIG = int(sys.argv[1]) if len(sys.argv) > 1 else 60
bars, lv = load('A'); add_session(bars); add_session(lv)
D = pd.read_pickle(os.path.join(CACHE, 'D20.pkl')); B = pd.read_pickle(os.path.join(CACHE, 'bias.pkl')).set_index('trade_day')
G = 20
br = bars[bars.seg == 'RTH'].copy(); br['m5'] = br.t.dt.floor('5min')
m5 = br.groupby('m5').agg(day=('day', 'first'), o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), hm=('hm', 'first')).reset_index()
r = lv[lv.seg == 'RTH']
bub = pd.concat([r[r.ask_vol >= T_BIG][['t', 'price']].assign(side=1), r[r.bid_vol >= T_BIG][['t', 'price']].assign(side=-1)]); bub['m5'] = bub.t.dt.floor('5min')
BU = {k: g[['price', 'side']].values for k, g in bub.groupby('m5')}
medr = (m5.h - m5.l).groupby(m5.day).median(); days = sorted(m5.day.unique())
# profile phien dem (18:00 -> 09:30) moi ngay
on = lv[lv.seg == 'ON']; ONL = {}
for d, x in on.groupby('day'):
    rows, v = profile(x.tk.values, x.volume.values, G); p, lo, hi = value_area(v)
    ONL[d] = dict(poc=(rows[p] * G + G / 2) * TICK, val=rows[lo] * G * TICK, vah=(rows[hi] + 1) * G * TICK, vol=v.sum())
print('volume phien dem / RTH (trung vi):', np.median([ONL[d]['vol'] / D.vol[d] for d in days if d in ONL]).round(2))
def trig(i, side, m):
    k = m.iloc[i]
    if side == -1 and not (k.c < k.o): return None
    if side == 1 and not (k.c > k.o): return None
    bk = BU.get(k.m5)
    if bk is None: return None
    lo, hi = min(k.o, k.c), max(k.o, k.c)
    if not any(s == side and lo <= p <= hi for p, s in bk): return None
    best = None
    for j in ([i, i - 1] if i > 0 else [i]):
        x = m.iloc[j]; bj = BU.get(x.m5)
        if bj is None: continue
        los = [p for p, s in bj if s == -side and ((p > x.c and p > k.c) if side == -1 else (p < x.c and p < k.c))]
        if los:
            ext = max(los) if side == -1 else min(los)
            if best is None or (side == -1 and ext > best[1]) or (side == 1 and ext < best[1]): best = (j, ext)
    return best
rows = []; touch = []
for di, d in enumerate(days):
    if di == 0 or d not in B.index: continue
    Z = round(0.25 * medr[days[di - 1]] / TICK) * TICK; h = B.loc[d, 'huong']
    zones = []
    for back in range(1, 6):
        if di - back < 0: break
        lev = D.loc[days[di - back]]
        zones += [('D%d' % back, 'VAH', lev.vah), ('D%d' % back, 'POC', lev.poc), ('D%d' % back, 'VAL', lev.val)]
    if d in ONL: zones += [('ON', 'VAH', ONL[d]['vah']), ('ON', 'POC', ONL[d]['poc']), ('ON', 'VAL', ONL[d]['val'])]
    m = m5[m5.day == d].reset_index(drop=True); mm = m[(m.hm >= 575) & (m.hm < 930)]
    for grp, name, Lv in zones:
        touch.append(dict(day=d, grp=grp, lvl=name, bars=int(((mm.h >= Lv - Z) & (mm.l <= Lv + Z)).sum())))
    for i in range(len(m)):
        k = m.iloc[i]
        if not (575 <= k.hm < 930): continue
        for side in (-1, 1):
            t = trig(i, side, m)
            if t is None: continue
            j, ext = t; first = m.iloc[min(i, j)]; ph = max(m.iloc[j].h, k.h); pl = min(m.iloc[j].l, k.l)
            for grp, name, Lv in zones:
                if side == -1:
                    g1 = (ext >= Lv - Z) and (first.o <= Lv + Z) and (k.c <= Lv + Z); g2 = (ph >= Lv - Z) and (first.o <= Lv + Z) and (k.c <= Lv + Z)
                    R = max(ph, Lv + Z) + 2.0 - k.c
                else:
                    g1 = (ext <= Lv + Z) and (first.o >= Lv - Z) and (k.c >= Lv - Z); g2 = (pl <= Lv + Z) and (first.o >= Lv - Z) and (k.c >= Lv - Z)
                    R = k.c - (min(pl, Lv - Z) - 2.0)
                if g2: rows.append(dict(day=d, t=k.m5, grp=grp, lvl=name, side=side, huong=h, g1=g1, R=R, medr=medr[days[di - 1]]))
Tch = pd.DataFrame(touch); X = pd.DataFrame(rows); nd = len(days) - 1
print('T_BIG', T_BIG)
print('--- % ngay moc bi cham trong khung gio (>=1 nen M5 giao vung) | so nen cham trung vi khi co cham')
print(Tch.groupby(['grp', 'lvl']).bars.agg(pct=lambda s: round((s > 0).mean() * 100), med=lambda s: s[s > 0].median()).unstack(0).to_string())
print('--- diem kich hoat co hinh hoc long (g2) theo nhom moc x muc x huong:'); print(X.groupby(['grp', 'lvl', 'side']).size().unstack([1, 2]).fillna(0).astype(int).to_string())
print('--- hinh hoc chat (g1):'); print(X[X.g1].groupby(['grp', 'lvl', 'side']).size().unstack([1, 2]).fillna(0).astype(int).to_string())
X.to_pickle(os.path.join(CACHE, 'funnel_%d.pkl' % T_BIG))
