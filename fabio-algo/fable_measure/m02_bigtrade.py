from common import *; from prof import *
bars, lv = load('A'); add_session(bars); add_session(lv)
G, OFF = 8, 4
lv['row'] = (lv.tk - OFF) // G
c = lv.groupby(['t', 'row'], sort=True).agg(bid=('bid_vol', 'sum'), ask=('ask_vol', 'sum'), vol=('volume', 'sum'), day=('day', 'first'), seg=('seg', 'first'), hm=('hm', 'first')).reset_index()
c['side'] = np.maximum(c.bid, c.ask)
c.to_pickle(os.path.join(CACHE, 'cells_m1_g8.pkl'))
r = c[c.seg == 'RTH']
print('RTH M1-row cells', len(r), 'per day', len(r) / r.day.nunique())
print('side-vol quantiles:', r.side.quantile([.5, .9, .95, .98, .99, .995, .998, .999]).round(0).to_dict())
print('tick-level one-side quantiles RTH:', np.maximum(lv[lv.seg=='RTH'].bid_vol, lv[lv.seg=='RTH'].ask_vol).quantile([.5,.9,.99,.999,.9999]).to_dict())
r = r.copy(); r['m5'] = r.t.dt.floor('5min')
nbar = r.m5.nunique()
for T in (40, 50, 60, 75, 90, 100, 120, 150, 200):
    for name, cnt in (('1 phia', ((r.bid >= T).astype(int) + (r.ask >= T).astype(int))),):
        k = cnt.groupby(r.m5).sum().reindex(r.m5.unique(), fill_value=0)
        byday = cnt.groupby(r.day).sum()
        print('T=%3d %s: bong/nen M5 tb %.2f | nen co >=1: %.0f%% | nen >3 bong: %.1f%% | p90 %d p99 %d | bong/ngay min %d med %d max %d' % (T, name, k.mean(), (k > 0).mean() * 100, (k > 3).mean() * 100, k.quantile(.9), k.quantile(.99), byday.min(), byday.median(), byday.max()))
# theo gio
T = 75
cnt = ((r.bid >= T).astype(int) + (r.ask >= T).astype(int))
print('T=75 theo nua gio NY (bong/nen M5):'); print((cnt.groupby((r.hm // 30) * 30).sum() / r.groupby((r.hm // 30) * 30).m5.nunique()).round(2).to_dict())
print('theo ngay:', cnt.groupby(r.day).sum().values.tolist())
