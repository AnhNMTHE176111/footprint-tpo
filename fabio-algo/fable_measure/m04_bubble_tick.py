from common import *
bars, lv = load('A'); add_session(lv)
r = lv[lv.seg == 'RTH'].copy(); r['m5'] = r.t.dt.floor('5min'); bars_m5 = r.m5.unique()
def rep(name, nb, ns, hh=False):
    k = (nb + ns).groupby(r.m5).sum().reindex(bars_m5, fill_value=0)
    kb = nb.groupby(r.m5).sum().reindex(bars_m5, fill_value=0); ks = ns.groupby(r.m5).sum().reindex(bars_m5, fill_value=0)
    d = (nb + ns).groupby(r.day).sum()
    print('%-22s bong/nen M5 %.2f | nen co bong %.0f%% | ca buy+sell %.0f%% | >3 bong %.1f%% | p50 %d p90 %d | /ngay min %d med %d max %d' % (name, k.mean(), (k > 0).mean() * 100, ((kb > 0) & (ks > 0)).mean() * 100, (k > 3).mean() * 100, k.median(), k.quantile(.9), d.min(), d.median(), d.max()))
    if hh:
        x = (nb + ns)
        print('   theo nua gio:', (x.groupby((r.hm // 30) * 30).sum() / r.groupby((r.hm // 30) * 30).m5.nunique()).round(2).to_dict())
        print('   theo ngay:', d.values.tolist())
for T in (40, 50, 60, 75, 100):
    rep('tick 1 phia >= %d' % T, (r.ask_vol >= T).astype(int), (r.bid_vol >= T).astype(int), hh=T in (60, 75))
