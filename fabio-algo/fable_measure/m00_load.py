from common import *
bars, lv = load('A')
print(len(bars), len(lv), bars['datetime'].min(), bars['datetime'].max())
add_session(bars)
g = bars[bars.seg=='RTH'].groupby('day').agg(n=('volume','size'), vol=('volume','sum'), lo=('low','min'), hi=('high','max'), mot=('max_one_trade','max'))
print(g.to_string())
print('max_one_trade >0 cells:', (lv.max_one_trade>0).sum(), 'of', len(lv))
print(lv[lv.max_one_trade>0].groupby(lv['datetime'].str[:10]).size())
# overlap check with B on 11-03..11-06
b2, l2 = load('B', '2026-11-03 00:00:00', TRAIN_END)
print('B', len(b2), len(l2), b2['datetime'].min(), b2['datetime'].max())
m = bars.merge(b2, on='datetime', suffixes=('','_b'))
print('overlap bars', len(m), 'A in range', ((bars.datetime>=b2.datetime.min())).sum())
for c in ['open','high','low','close','volume','delta']:
    print(c, 'diff rows', (m[c]!=m[c+'_b']).sum(), 'max abs', (m[c]-m[c+'_b']).abs().max())
la = lv[lv.datetime>=l2.datetime.min()]
mm = la.merge(l2, on=['datetime','price'], how='outer', suffixes=('','_b'), indicator=True)
print(mm['_merge'].value_counts())
both = mm[mm._merge=='both']
for c in ['bid_vol','ask_vol','volume']:
    print(c, (both[c]!=both[c+'_b']).sum())
print('mot B >0', (l2.max_one_trade>0).sum())
