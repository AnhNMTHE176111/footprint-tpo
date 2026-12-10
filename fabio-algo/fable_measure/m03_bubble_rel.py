from common import *
c = pd.read_pickle(os.path.join(CACHE, 'cells_m1_g8.pkl'))
# rowBase: trung binh 20 nen M1 da dong lien truoc cua (tong vol nen / so hang co giao dich)
st = c.groupby('t').agg(v=('vol', 'sum'), n=('row', 'size'))
st['stat'] = st.v / st.n
st['base'] = st.stat.shift(1).rolling(20, min_periods=5).mean()
c = c.join(st['base'], on='t')
c['m5'] = c.t.dt.floor('5min')
c.to_pickle(os.path.join(CACHE, 'cells_m1_g8_base.pkl'))
r = c[c.seg == 'RTH']
bars_m5 = r.m5.unique()
def rep(name, nb, ns):
    k = (nb + ns).groupby(r.m5).sum().reindex(bars_m5, fill_value=0)
    kb = nb.groupby(r.m5).sum().reindex(bars_m5, fill_value=0); ks = ns.groupby(r.m5).sum().reindex(bars_m5, fill_value=0)
    d = (nb + ns).groupby(r.day).sum()
    both = ((kb > 0) & (ks > 0)).mean()
    print('%-28s bong/nen M5 %.2f | nen co bong %.0f%% | co ca buy+sell %.0f%% | >3 bong %.1f%% | p90 %d | /ngay min %d med %d max %d' % (name, k.mean(), (k > 0).mean() * 100, both * 100, (k > 3).mean() * 100, k.quantile(.9), d.min(), d.median(), d.max()))
    return k
for K in (4.25, 3.5, 3.0):
    big = r.vol / r.base >= K
    k = rep('V1 tong>=%.2f (phia lon)' % K, (big & (r.ask > r.bid)).astype(int), (big & ~(r.ask > r.bid)).astype(int))
for K in (3.5, 3.0, 2.5, 2.0):
    k = rep('V2 mot phia>=%.2f x nen' % K, (r.ask / r.base >= K).astype(int), (r.bid / r.base >= K).astype(int))
    if K in (3.5, 2.5):
        hh = (r.ask / r.base >= K).astype(int) + (r.bid / r.base >= K).astype(int)
        print('   theo nua gio:', (hh.groupby((r.hm // 30) * 30).sum() / r.groupby((r.hm // 30) * 30).m5.nunique()).round(2).to_dict())
        f5 = r.hm < 575
        print('   nen 09:30 dau tien: bong tb', hh[f5].groupby(r.day[f5]).sum().mean())
print('base RTH med', r.base.median(), 'side/base q:', (r.side / r.base).quantile([.5, .9, .99, .999]).round(2).to_dict())
