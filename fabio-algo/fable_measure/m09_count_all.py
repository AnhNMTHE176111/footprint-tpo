# Dem so TIN HIEU (chua mo phong lenh, KHONG tinh loi lo) cho toan bo nhom moc + luat huong. 
from common import *; from prof import *
import sys
T_BIG = int(sys.argv[1]) if len(sys.argv) > 1 else 60
bars, lv = load('A'); add_session(bars); add_session(lv)
D = pd.read_pickle(os.path.join(CACHE, 'D20.pkl')); B = pd.read_pickle(os.path.join(CACHE, 'bias.pkl')).set_index('trade_day')
G = 20
br = bars[bars.seg == 'RTH'].copy(); br['m5'] = br.t.dt.floor('5min')
m5 = br.groupby('m5').agg(day=('day', 'first'), o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), hm=('hm', 'first')).reset_index()
r = lv[lv.seg == 'RTH'].copy(); r['m5'] = r.t.dt.floor('5min'); r['row'] = r.tk // G
bub = pd.concat([r[r.ask_vol >= T_BIG][['m5', 'price']].assign(side=1), r[r.bid_vol >= T_BIG][['m5', 'price']].assign(side=-1)])
BU = {k: g[['price', 'side']].values for k, g in bub.groupby('m5')}
medr = (m5.h - m5.l).groupby(m5.day).median(); days = sorted(m5.day.unique())
on = lv[lv.seg == 'ON']; ONL = {}
for d, x in on.groupby('day'):
    rows, v = profile(x.tk.values, x.volume.values, G); p, lo, hi = value_area(v)
    ONL[d] = dict(poc=(rows[p] * G + G / 2) * TICK, val=rows[lo] * G * TICK, vah=(rows[hi] + 1) * G * TICK)
# profile dang hinh thanh: volume theo (m5,row)
RV = r.groupby(['day', 'm5', 'row']).volume.sum().reset_index()
def trig(i, side, m):
    k = m.iloc[i]
    if side == -1 and not (k.c < k.o): return None
    if side == 1 and not (k.c > k.o): return None
    bk = BU.get(k.m5)
    if bk is None: return None
    lo, hi = min(k.o, k.c), max(k.o, k.c)
    if not any(s == side and lo <= p <= hi for p, s in bk): return None
    js = []
    for j in ([i, i - 1] if i > 0 else [i]):
        x = m.iloc[j]; bj = BU.get(x.m5)
        if bj is None: continue
        if any(s == -side and ((p > x.c and p > k.c) if side == -1 else (p < x.c and p < k.c)) for p, s in bj): js.append(j)
    return min(js) if js else None     # nen thua som nhat
rows = []
for di, d in enumerate(days):
    if di == 0 or d not in B.index: continue
    Z = round(0.25 * medr[days[di - 1]] / TICK) * TICK; h = B.loc[d, 'huong']
    zones = []
    for back in range(1, 6):
        if di - back < 0: break
        lev = D.loc[days[di - back]]; g = 'D1' if back == 1 else 'D2-5'
        zones += [(g, 'VAH', lev.vah, lev.poc), (g, 'POC', lev.poc, None), (g, 'VAL', lev.val, lev.poc)]
    if d in ONL: zones += [('ON', 'VAH', ONL[d]['vah'], ONL[d]['poc']), ('ON', 'VAL', ONL[d]['val'], ONL[d]['poc'])]
    m = m5[m5.day == d].reset_index(drop=True); rv = RV[RV.day == d]
    for i in range(len(m)):
        k = m.iloc[i]
        if not (575 <= k.hm < 930): continue
        for side in (-1, 1):
            j = trig(i, side, m)
            if j is None: continue
            first = m.iloc[j]; ph = max(first.h, k.h); pl = min(first.l, k.l)
            zz = list(zones)
            if i >= 12:
                x = rv[rv.m5 < k.m5].groupby('row').volume.sum(); lo_, hi_ = x.index.min(), x.index.max(); v = np.zeros(hi_ - lo_ + 1); v[x.index - lo_] = x.values
                p, a, b = value_area(v); dp = ((lo_ + p) * G + G / 2) * TICK
                zz += [('DEV', 'VAH', (lo_ + b + 1) * G * TICK, dp), ('DEV', 'VAL', (lo_ + a) * G * TICK, dp)]
            for grp, name, Lv, tgt in zz:
                if name == 'VAH' and side != -1: continue
                if name == 'VAL' and side != 1: continue
                if name == 'POC' and not ((h == 'Tang' and side == 1) or (h == 'Giam' and side == -1)): continue
                if side == -1:
                    ok = (ph >= Lv - Z) and (first.o <= Lv + Z) and (k.c <= Lv + Z); R = max(ph, Lv + Z) + 2.0 - k.c
                else:
                    ok = (pl <= Lv + Z) and (first.o >= Lv - Z) and (k.c >= Lv - Z); R = k.c - (min(pl, Lv - Z) - 2.0)
                if not ok: continue
                withbias = (h == 'Tang' and side == 1) or (h == 'Giam' and side == -1)
                fade = name != 'POC' and (grp in ('ON', 'DEV') or not withbias)
                tgt_ok = (not fade) or ((k.c - tgt) * (-side) >= 2 * R)
                rows.append(dict(day=d, t=k.m5, hm=k.hm, grp=grp, lvl=name, side=side, huong=h, R=R, medr=medr[days[di - 1]], fade=fade, tgt_ok=tgt_ok, withbias=withbias, same=(j == i)))
X = pd.DataFrame(rows); nd = len(days) - 1
print('T_BIG', T_BIG, 'so (tin hieu x moc):', len(X))
print(X.groupby(['grp', 'lvl']).agg(n=('R', 'size'), tgt_ok=('tgt_ok', 'sum'), fade=('fade', 'sum'), Rmed=('R', 'median')).to_string())
pr = {'D1': 0, 'ON': 1, 'D2-5': 2, 'DEV': 3}
X['pr'] = X.grp.map(pr)
for nm, sel in (('khong loc dich', X), ('loc dich tu nhien >=2R cho lenh danh nguoc', X[X.tgt_ok])):
    U = sel.sort_values(['t', 'side', 'pr']).groupby(['t', 'side']).head(1)
    print('==', nm, ': tin hieu rieng biet', len(U), '= %.2f/ngay' % (len(U) / nd), '| ngay co tin hieu', U.day.nunique(), '/', nd)
    print('   theo nhom:', U.groupby('grp').size().to_dict(), '| buy/sell:', U.groupby('side').size().to_dict(), '| thuan bias:', int(U.withbias.sum()))
    print('   R diem q10/25/50/75/90:', U.R.quantile([.1, .25, .5, .75, .9]).round(1).tolist(), '| R/medRange:', (U.R / U.medr).quantile([.25, .5, .75, .9]).round(2).tolist())
    print('   theo gio NY:', U.groupby(U.hm // 60).size().to_dict(), '| cung nen:', round(U.same.mean(), 2))
X.to_pickle(os.path.join(CACHE, 'count_%d.pkl' % T_BIG))
