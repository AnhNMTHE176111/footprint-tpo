# Bai "Muc 2" (Bai 1-2 giao an): lan cham dau tien moi moc hom truoc trong RTH -> bat lai >= 1R hay xuyen qua >= 1R truoc. 1R = trung vi bien do M5 cua phien truoc.
from common import *
bars, lv = load('A'); add_session(bars)
D = pd.read_pickle(os.path.join(CACHE, 'D20.pkl')); B = pd.read_pickle(os.path.join(CACHE, 'bias.pkl')).set_index('trade_day')
br = bars[bars.seg == 'RTH'].copy(); br['m5'] = br.t.dt.floor('5min')
medr = br.groupby(['day', 'm5']).agg(h=('high', 'max'), l=('low', 'min')).eval('h-l').groupby('day').median()
days = sorted(br.day.unique()); rec = []
for di, d in enumerate(days):
    if di == 0: continue
    R = medr[days[di - 1]]; x = br[br.day == d].reset_index(drop=True); lev = D.loc[days[di - 1]]
    for name in ('vah', 'poc', 'val'):
        L = lev[name]; o = x.open[0]
        if abs(o - L) < R: frm = 0
        else: frm = 1 if o > L else -1          # gia den tu tren (1) hay duoi (-1)
        if frm == 0: rec.append(dict(day=d, lvl=name, res='mo cua sat moc')); continue
        hit = x[(x.low <= L) & (x.high >= L)].index
        if len(hit) == 0: rec.append(dict(day=d, lvl=name, res='khong cham')); continue
        res = 'chua nga ngu'
        for _, b in x.iloc[hit[0]:].iterrows():
            pen = (b.low <= L - R) if frm == 1 else (b.high >= L + R); bnc = (b.high >= L + R) if frm == 1 else (b.low <= L - R)
            if pen: res = 'xuyen'; break       # cung nen ca hai -> tinh xuyen (bat loi)
            if bnc and b.name > hit[0]: res = 'bat'; break
        rec.append(dict(day=d, lvl=name, res=res, frm=frm, huong=B.loc[d, 'huong'] if d in B.index else '?'))
X = pd.DataFrame(rec)
print(X.groupby(['lvl', 'res']).size().unstack(fill_value=0).to_string())
t = X[X.res.isin(['bat', 'xuyen'])]
print('tong: bat %d / %d = %.0f%%' % ((t.res == 'bat').sum(), len(t), (t.res == 'bat').mean() * 100))
t = t.assign(thuan=((t.huong == 'Tang') & (t.frm == 1)) | ((t.huong == 'Giam') & (t.frm == -1)))
print(t.groupby(['thuan', 'res']).size().unstack(fill_value=0).to_string())
print(t.groupby(['lvl', 'frm', 'res']).size().unstack(fill_value=0).to_string())
