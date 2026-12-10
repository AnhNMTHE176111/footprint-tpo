# -*- coding: utf-8 -*-
"""Ban tham chieu cua Fable: sinh UNG VIEN TIN HIEU theo SPEC.md tren TRAIN (truoc quan ly vi the, KHONG mo phong lenh, KHONG tinh loi lo).
Opus dung de doi chieu ban cai dat chinh: cung du lieu TRAIN phai ra dung cac dong trong ref_signals_train.csv / ref_days_train.csv.
Chay: python ref_signals_train.py   (doc common.py: chi doc datetime < 2026-11-07)"""
from common import *; from prof import *
G, T_BIG, BUF, ZK, CAPK, OVL = 20, 60, 2.0, 0.25, 2.5, 0.5
def rnd_tick(x): return math.floor(x / TICK + 0.5) * TICK
import math
bars, lv = load('A'); add_session(bars); add_session(lv)
br = bars[bars.seg == 'RTH'].copy(); br['m5'] = br.t.dt.floor('5min'); br['pv'] = (br.high + br.low + br.close) / 3 * br.volume
full = br.groupby('day').size(); days = sorted(full[full >= 385].index)
m5 = br[br.day.isin(days)].groupby('m5').agg(day=('day', 'first'), o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), hm=('hm', 'first'), pv=('pv', 'sum'), v=('volume', 'sum')).reset_index()
m5['vwap'] = m5.groupby('day').pv.cumsum() / m5.groupby('day').v.cumsum()
medr = (m5.h - m5.l).groupby(m5.day).median()
r = lv[(lv.seg == 'RTH') & lv.day.isin(days)].copy(); r['m5'] = r.t.dt.floor('5min'); r['row'] = r.tk // G
# --- profile ngay
P = {}
for d, x in r.groupby('day'):
    rows, v, dl = profile(x.tk.values, x.volume.values, G, 0, x.bid_vol.values, x.ask_vol.values); p, a, b = value_area(v)
    P[d] = dict(rows=rows, v=v, dl=dl, poc=rows[p] * G * TICK + G * TICK / 2, val=rows[a] * G * TICK, vah=(rows[b] + 1) * G * TICK)
def merged_va(block):
    lo = min(P[d]['rows'][0] for d in block); hi = max(P[d]['rows'][-1] for d in block); v = np.zeros(hi - lo + 1)
    for d in block: v[P[d]['rows'][0] - lo: P[d]['rows'][-1] - lo + 1] += P[d]['v']
    p, a, b = value_area(v); return (lo + a) * G * TICK, (lo + b + 1) * G * TICK
# --- bias
lab = {}; block = [days[0]]; ref = (P[days[0]]['val'], P[days[0]]['vah'])
for d in days[1:]:
    val, vah = P[d]['val'], P[d]['vah']; ov = max(0.0, min(vah, ref[1]) - max(val, ref[0])) / min(vah - val, ref[1] - ref[0])
    if ov >= OVL: lab[d] = 'Chong'; block.append(d); ref = merged_va(block)
    else: lab[d] = 'Tang' if (vah + val) > (ref[0] + ref[1]) else 'Giam'; block = [d]; ref = (val, vah)
DAY = []
for di, d in enumerate(days):
    if di < 2: continue                      # ngay giao dich dau tien = phien day du thu 3
    prev = days[di - 1]; last5 = [lab[x] for x in days[max(1, di - 5):di]]
    net = sum({'Tang': 1, 'Giam': -1, 'Chong': 0}[x] for x in last5) if len(last5) == 5 else None
    dai = 'ChuaDu' if net is None else ('Tang' if net >= 2 else 'Giam' if net <= -2 else 'TrungTinh'); ng = lab[prev]
    H = dai if dai in ('Tang', 'Giam') else (ng if ng in ('Tang', 'Giam') else 'CanBang')
    nhom = 'can bang' if H == 'CanBang' else ('chi bias ngay' if dai not in ('Tang', 'Giam') else 'doi xung' if ng == dai else 'dai han + hom qua chong' if ng == 'Chong' else 'khong doi xung')
    DAY.append(dict(day=str(d)[:10], hom_qua=ng, net5=net, dai_han=dai, huong=H, nhom_bias=nhom, Z=rnd_tick(ZK * medr[prev]), medr_prev=medr[prev], poc1=P[prev]['poc'], vah1=P[prev]['vah'], val1=P[prev]['val']))
DAY = pd.DataFrame(DAY).set_index('day'); DAY.to_csv(os.path.join(HERE, 'ref_days_train.csv'))
# --- bong bong
bub = pd.concat([r[r.ask_vol >= T_BIG][['m5', 'price']].assign(side=1), r[r.bid_vol >= T_BIG][['m5', 'price']].assign(side=-1)])
BU = {k: g[['price', 'side']].values for k, g in bub.groupby('m5')}
RV = r.groupby(['day', 'm5', 'row']).volume.sum().reset_index()
def trig(i, side, m):
    k = m.iloc[i]
    if (k.c - k.o) * side <= 0: return None
    bk = BU.get(k.m5)
    if bk is None: return None
    lo, hi = min(k.o, k.c), max(k.o, k.c)
    if not any(s == side and lo <= p <= hi for p, s in bk): return None
    js = []
    for j in ([i - 1, i] if i > 0 else [i]):
        x = m.iloc[j]; bj = BU.get(x.m5)
        if bj is not None and any(s == -side and ((p > x.c and p > k.c) if side == -1 else (p < x.c and p < k.c)) for p, s in bj): js.append(j)
    return js[0] if js else None
def delta_level(d, name):
    pr = P[d]; rows, dl = pr['rows'], pr['dl']
    if name == 'VAH': sel = rows * G * TICK >= pr['vah']; return None if not sel.any() else float(rows[sel][np.argmin(dl[sel])] * G * TICK + G * TICK / 2)
    if name == 'VAL': sel = (rows + 1) * G * TICK <= pr['val']; return None if not sel.any() else float(rows[sel][np.argmax(dl[sel])] * G * TICK + G * TICK / 2)
    return None
S1, S2, SA = [], [], []
for di, d in enumerate(days):
    if di < 2: continue
    info = DAY.loc[str(d)[:10]]; Z, H, mr = info.Z, info.huong, info.medr_prev
    zones = []
    for back in range(1, 6):
        if di - back < 0: break
        sd = days[di - back]; pr = P[sd]
        zones += [('D%d' % back, 'VAH', pr['vah'], pr['poc'], sd), ('D%d' % back, 'VAL', pr['val'], pr['poc'], sd), ('D%d' % back, 'POC', pr['poc'], None, sd)]
    m = m5[m5.day == d].reset_index(drop=True); rv = RV[RV.day == d]
    for i in range(len(m)):
        k = m.iloc[i]
        if not (575 <= k.hm < 930): continue
        bk = BU.get(k.m5)
        for side in (-1, 1):
            # ---- Mo hinh 2: Momentum
            if bk is not None and (k.c - k.o) * side > 0 and i >= 6:
                lo, hi = min(k.o, k.c), max(k.o, k.c); win = [p for p, s in bk if s == side and lo <= p <= hi]; opp = [p for p, s in bk if s == -side]
                if win and opp:
                    shape = (max(opp) > max(win) and k.c < min(win)) if side == -1 else (min(opp) < min(win) and k.c > max(win))
                    prev = m.iloc[i - 6:i]
                    ctx = ((k.c < prev.c.min()) and (k.c < k.vwap)) if side == -1 else ((k.c > prev.c.max()) and (k.c > k.vwap))
                    if shape and ctx:
                        sl = k.h + BUF if side == -1 else k.l - BUF
                        if abs(sl - k.c) <= CAPK * mr: S2.append(dict(t_close=str(k.m5 + pd.Timedelta(minutes=5)), side=side, sl=sl, R_plan=abs(sl - k.c), huong=H))
            j = trig(i, side, m)
            if j is None: continue
            first = m.iloc[j]; ph = max(first.h, k.h); pl = min(first.l, k.l)
            sl0 = ph + BUF if side == -1 else pl - BUF
            if abs(sl0 - k.c) <= CAPK * mr: SA.append(dict(t_close=str(k.m5 + pd.Timedelta(minutes=5)), side=side, sl=sl0, R_plan=abs(sl0 - k.c), huong=H, cung_nen=int(j == i)))
            zz = list(zones)
            if i >= 12:
                x = rv[rv.m5 < k.m5].groupby('row').volume.sum(); lo_, hi_ = x.index.min(), x.index.max(); v = np.zeros(hi_ - lo_ + 1); v[x.index - lo_] = x.values
                p, a, b = value_area(v); dp = (lo_ + p) * G * TICK + G * TICK / 2
                zz += [('DEV', 'VAH', (lo_ + b + 1) * G * TICK, dp, None), ('DEV', 'VAL', (lo_ + a) * G * TICK, dp, None)]
            cand = []
            for order, (grp, name, Lv, tgt, sd) in enumerate(zz):
                if name == 'VAH' and side != -1: continue
                if name == 'VAL' and side != 1: continue
                if name == 'POC' and not ((H == 'Tang' and side == 1) or (H == 'Giam' and side == -1)): continue
                if side == -1:
                    if not ((ph >= Lv - Z) and (first.o <= Lv + Z) and (k.c <= Lv + Z)): continue
                    sl = max(ph, Lv + Z) + BUF; ext = ph
                else:
                    if not ((pl <= Lv + Z) and (first.o >= Lv - Z) and (k.c >= Lv - Z)): continue
                    sl = min(pl, Lv - Z) - BUF; ext = pl
                R = abs(sl - k.c)
                if R > CAPK * mr: continue
                withbias = (H == 'Tang' and side == 1) or (H == 'Giam' and side == -1)
                fade = name != 'POC' and (grp == 'DEV' or not withbias)
                if fade and (k.c - tgt) * (-side) < 2 * R: continue
                gp = 6 if grp == 'DEV' else int(grp[1])
                dlv = delta_level(sd, name) if sd is not None else None
                cand.append((gp, abs(ext - Lv), 0 if name != 'POC' else 1, dict(t_close=str(k.m5 + pd.Timedelta(minutes=5)), side=side, nhom=grp, moc=name, gia_moc=Lv, sl=sl, R_plan=R, danh_nguoc=int(fade), dich=tgt if fade else '', huong=H, cung_nen=int(j == i), delta_level=dlv if dlv is not None else '', dl_trong_mau=int(dlv is not None and pl <= dlv <= ph))))
            if cand: cand.sort(key=lambda c: c[:3]); S1.append(cand[0][3])
S1, S2, SA = pd.DataFrame(S1), pd.DataFrame(S2), pd.DataFrame(SA); nd = len(DAY)
S1.to_csv(os.path.join(HERE, 'ref_signals_train.csv'), index=False); S2.to_csv(os.path.join(HERE, 'ref_momentum_train.csv'), index=False); SA.to_csv(os.path.join(HERE, 'ref_trigger_tran_train.csv'), index=False)
print('ngay giao dich TRAIN:', nd, DAY.index[0], '->', DAY.index[-1]); print(DAY.huong.value_counts().to_dict(), DAY.nhom_bias.value_counts().to_dict()); print('Z:', DAY.Z.describe().round(2).to_dict())
print('Mo hinh 1 ung vien:', len(S1), '= %.2f/ngay' % (len(S1) / nd), S1.groupby(['nhom', 'moc']).size().to_dict(), 'danh nguoc', int(S1.danh_nguoc.sum()), 'buy/sell', S1.groupby('side').size().to_dict())
print('  R_plan q:', S1.R_plan.quantile([.1, .25, .5, .75, .9]).round(1).tolist(), '| dl_trong_mau', int(S1.dl_trong_mau.sum()), '| ngay co tin hieu', S1.t_close.str[:10].nunique())
print('Mo hinh 2 (momentum) ung vien:', len(S2), '= %.2f/ngay' % (len(S2) / nd), 'R_plan q:', S2.R_plan.quantile([.25, .5, .75]).round(1).tolist())
print('Phu A (trigger tran) ung vien:', len(SA), '= %.2f/ngay' % (len(SA) / nd), 'R_plan q:', SA.R_plan.quantile([.25, .5, .75]).round(1).tolist(), 'cung nen', SA.cung_nen.mean().round(2))
