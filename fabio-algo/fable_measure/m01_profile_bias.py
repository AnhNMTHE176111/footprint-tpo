from common import *; from prof import *
bars, lv = load('A'); add_session(bars); add_session(lv)
rth = lv[lv.seg=='RTH']
days = sorted(rth.day.unique())
out = {}
for G in (1, 4, 8, 20):
    rec = []
    for d in days:
        x = rth[rth.day==d]; rows, v = profile(x.tk.values, x.volume.values, G)
        p, lo, hi = value_area(v)
        # gia: POC = tam hang, VAL = day hang lo, VAH = dinh hang hi
        rec.append(dict(day=d, poc=(rows[p]*G + (G-1)/2)*TICK, val=rows[lo]*G*TICK, vah=(rows[hi]*G+G-1)*TICK, lo=x.price.min(), hi=x.price.max(), pocshare=v[p]/v.sum(), top2=np.sort(v)[-2]/v[p]))
    out[G] = pd.DataFrame(rec).set_index('day')
b = out[4]
print('so sanh POC/VAH/VAL theo co hang (lech tuyet doi trung vi / max so voi G=4), diem:')
for G in (1, 8, 20):
    o = out[G]
    print(G, 'poc med %.2f p90 %.2f max %.2f | vah med %.2f max %.2f | val med %.2f max %.2f | top2/poc med %.3f' % ((o.poc-b.poc).abs().median(), (o.poc-b.poc).abs().quantile(.9), (o.poc-b.poc).abs().max(), (o.vah-b.vah).abs().median(), (o.vah-b.vah).abs().max(), (o.val-b.val).abs().median(), (o.val-b.val).abs().max(), o.top2.median()))
print('G=4 top2/poc med %.3f' % b.top2.median())
b['w'] = b.vah - b.val; b['rng'] = b.hi - b.lo
print(b.round(2).to_string())
print('VA width med %.1f, range med %.1f, VA/range med %.2f' % (b.w.median(), b.rng.median(), (b.w/b.rng).median()))
b.to_pickle(os.path.join(CACHE, 'daily_G4.pkl')); out[8].to_pickle(os.path.join(CACHE, 'daily_G8.pkl'))
