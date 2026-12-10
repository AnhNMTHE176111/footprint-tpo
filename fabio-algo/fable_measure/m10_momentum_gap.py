# Tan suat mo hinh Momentum (cung nen) voi vai dinh nghia "dang co da" + tan suat gap M5. KHONG tinh loi lo.
from common import *
T_BIG = 60
bars, lv = load('A'); add_session(bars); add_session(lv)
B = pd.read_pickle(os.path.join(CACHE, 'bias.pkl')).set_index('trade_day')
br = bars[bars.seg == 'RTH'].copy(); br['m5'] = br.t.dt.floor('5min')
br['pv'] = (br.high + br.low + br.close) / 3 * br.volume
m5 = br.groupby('m5').agg(day=('day', 'first'), o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), hm=('hm', 'first'), pv=('pv', 'sum'), v=('volume', 'sum')).reset_index()
m5['vwap'] = m5.groupby('day').pv.cumsum() / m5.groupby('day').v.cumsum()
r = lv[lv.seg == 'RTH'].copy(); r['m5'] = r.t.dt.floor('5min')
bub = pd.concat([r[r.ask_vol >= T_BIG][['m5', 'price']].assign(side=1), r[r.bid_vol >= T_BIG][['m5', 'price']].assign(side=-1)])
BU = {k: g[['price', 'side']].values for k, g in bub.groupby('m5')}
days = sorted(m5.day.unique()); medr = (m5.h - m5.l).groupby(m5.day).median()
# gap
m5['pc'] = m5.groupby('day').c.shift(1); gp = (m5.o - m5.pc).abs().dropna()
print('gap M5 trong RTH (|open - close truoc|): med %.2f p99 %.2f max %.2f | so nen gap >= 5 diem: %d / %d | nen mo cua ngoai [low,high] nen truoc: %d' % (gp.median(), gp.quantile(.99), gp.max(), (gp >= 5).sum(), len(gp), ((m5.o > m5.groupby('day').h.shift(1)) | (m5.o < m5.groupby('day').l.shift(1))).sum()))
rows = []
for di, d in enumerate(days):
    if di == 0 or d not in B.index: continue
    h = B.loc[d, 'huong']; m = m5[m5.day == d].reset_index(drop=True)
    for i in range(len(m)):
        k = m.iloc[i]
        if not (575 <= k.hm < 930): continue
        bk = BU.get(k.m5)
        if bk is None: continue
        for side in (-1, 1):
            if (k.c - k.o) * side <= 0: continue
            lo, hi = min(k.o, k.c), max(k.o, k.c)
            win = [p for p, s in bk if s == side and lo <= p <= hi]; opp = [p for p, s in bk if s == -side]
            if not win or not opp: continue
            if side == -1: ok = max(opp) > max(win) and k.c < min(win)
            else: ok = min(opp) < min(win) and k.c > max(win)
            if not ok: continue
            prev = m.iloc[max(0, i - 6):i]
            newext = len(prev) >= 6 and ((k.c < prev.c.min()) if side == -1 else (k.c > prev.c.max()))
            vw = (k.c < k.vwap) if side == -1 else (k.c > k.vwap)
            wb = (h == 'Tang' and side == 1) or (h == 'Giam' and side == -1)
            R = (k.h + 2 - k.c) if side == -1 else (k.c - k.l + 2)
            rows.append(dict(day=d, t=k.m5, side=side, newext=newext, vwap=vw, withbias=wb, canbang=(h == 'CanBang'), R=R, medr=medr[days[di - 1]], hm=k.hm))
X = pd.DataFrame(rows); nd = len(days) - 1
print('nen momentum (cung nen, dung hinh):', len(X), '= %.2f/ngay' % (len(X) / nd))
for nm, s in (('+ dong cua vuot 6 nen truoc', X.newext), ('+ dung phia VWAP', X.vwap), ('+ ca hai', X.newext & X.vwap), ('+ ca hai + thuan huong uu tien', X.newext & X.vwap & X.withbias), ('+ ca hai + khong nguoc huong (thuan hoac can bang)', X.newext & X.vwap & (X.withbias | X.canbang))):
    print('  %-50s %d = %.2f/ngay, ngay co: %d' % (nm, s.sum(), s.sum() / nd, X[s].day.nunique()))
S = X[X.newext & X.vwap]
print('R diem:', S.R.quantile([.1, .25, .5, .75, .9]).round(1).tolist(), 'R/medr:', (S.R / S.medr).quantile([.25, .5, .75]).round(2).tolist(), 'buy/sell', S.groupby('side').size().to_dict(), 'gio', S.groupby(S.hm // 60).size().to_dict())
