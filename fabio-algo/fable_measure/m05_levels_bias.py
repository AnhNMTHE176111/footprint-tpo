from common import *; from prof import *
bars, lv = load('A'); add_session(bars); add_session(lv)
G = 20
def levels(x):
    rows, v, d = profile(x.tk.values, x.volume.values, G, 0, x.bid_vol.values, x.ask_vol.values)
    p, lo, hi = value_area(v)
    return dict(poc=(rows[p] * G + G / 2) * TICK, val=rows[lo] * G * TICK, vah=(rows[hi] + 1) * G * TICK, rows=rows, v=v, d=d)
rth = lv[lv.seg == 'RTH']; days = sorted(rth.day.unique())
L = {d: levels(rth[rth.day == d]) for d in days}
D = pd.DataFrame([dict(day=d, poc=L[d]['poc'], val=L[d]['val'], vah=L[d]['vah']) for d in days]).set_index('day')
br = bars[bars.seg == 'RTH']
D = D.join(br.groupby('day').agg(o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), vol=('volume', 'sum')))
D['w'] = D.vah - D.val
# M5
br = br.copy(); br['m5'] = br.t.dt.floor('5min')
m5 = br.groupby('m5').agg(day=('day', 'first'), o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), v=('volume', 'sum'), d=('delta', 'sum'), hm=('hm', 'first'))
m5['rng'] = m5.h - m5.l
print('M5 RTH range: med %.1f mean %.1f p25 %.1f p75 %.1f p90 %.1f' % (m5.rng.median(), m5.rng.mean(), m5.rng.quantile(.25), m5.rng.quantile(.75), m5.rng.quantile(.9)))
print('M5 range med theo ngay: min %.1f med %.1f max %.1f' % tuple(m5.groupby('day').rng.median().quantile([0, .5, 1])))
print('  bo 30 phut dau/cuoi:', m5[(m5.hm >= 600) & (m5.hm < 930)].rng.median())
# bias: do chong VA
rec = []
for i in range(1, len(days)):
    a, b = D.iloc[i - 1], D.iloc[i]
    ov = max(0, min(a.vah, b.vah) - max(a.val, b.val))
    rec.append(dict(day=days[i], ov_min=ov / min(a.w, b.w), ov_max=ov / max(a.w, b.w), ov_today=ov / b.w, dmid=((b.vah + b.val) - (a.vah + a.val)) / 2, dpoc=b.poc - a.poc, both_up=(b.vah > a.vah) and (b.val > a.val), both_dn=(b.vah < a.vah) and (b.val < a.val)))
R = pd.DataFrame(rec).set_index('day')
print(R.round(2).to_string())
print('ov_min quantiles', R.ov_min.quantile([.1, .25, .5, .75, .9]).round(2).to_dict())
for th in (0.3, 0.5, 0.6, 0.7, 0.8):
    st = np.where(R.ov_min >= th, 'Chong', np.where(R.dmid > 0, 'Tang', 'Giam'))
    print('nguong chong (ov/min width) >= %.1f:' % th, pd.Series(st).value_counts().to_dict())
for th in (0.3, 0.5, 0.6, 0.7):
    st = np.where(R.ov_max >= th, 'Chong', np.where(R.dmid > 0, 'Tang', 'Giam'))
    print('nguong chong (ov/max width) >= %.1f:' % th, pd.Series(st).value_counts().to_dict())
print('ca VAH va VAL cung len: %d, cung xuong: %d, bao/long nhau: %d' % (R.both_up.sum(), R.both_dn.sum(), (~R.both_up & ~R.both_dn).sum()))
D.to_pickle(os.path.join(CACHE, 'D20.pkl')); m5.to_pickle(os.path.join(CACHE, 'm5.pkl')); pickle.dump(L, open(os.path.join(CACHE, 'L20.pkl'), 'wb'))
