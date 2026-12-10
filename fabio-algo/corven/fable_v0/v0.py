# -*- coding: utf-8 -*-
"""Fable — vòng 0 của SPEC-V2: zone Fabio + xác nhận footprint CORVEN trên M1. CHỈ TRAIN.
TUYỆT ĐỐI không đọc dòng nào có giờ >= 2026-11-07 (nến, footprint, tín hiệu).
Chạy:  python v0.py            -> in bảng + ghi ref_candidates_train.csv, ref_trades_train.csv
Cache: %TEMP%/fabio_cache (do fable_measure/common.py tạo, đã cắt tại TRAIN_END)."""
import os, sys, csv, random
sys.stdout.reconfigure(encoding='utf-8')
from collections import defaultdict
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ALGO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ALGO); sys.path.insert(0, os.path.join(ALGO, 'fable_measure'))
import common as CM
import fabio_bot as FB

TRAIN_END = '2026-11-07 00:00:00'
assert CM.TRAIN_END == TRAIN_END
SIG = os.path.join(HERE, '..', 'signals')
TRADE_FROM, TRADE_TO = '2026-09-16', '2026-11-06'

# ---- tham số SPEC-V2 (vòng 0)
W = 3            # cửa sổ phản ứng [i-2, i]
DELTA_N, DELTA_K = 20, 1.0
EXH_BLOCK = 5
APPROACH_N = 30  # 30 nến trước W
BUF, FLOOR = 2.0, 5.0
CAPK = 1.0       # trần stop = 1,0 × medr(phiên trước)
HM_FROM, HM_TO = 3 * 60, 15 * 60 + 29        # giờ bắt đầu nến tín hiệu (NY): 03:00 -> 15:29
HM_SKIP = (9 * 60 + 30, 9 * 60 + 49)         # bỏ 20 phút đầu RTH
HM_EXIT = 15 * 60 + 55
DOT_WIN = 1      # chấm cùng phe phải nằm trong DOT_WIN nến cuối (1 = đúng nến tín hiệu)
ABS_WIN = 3      # cửa sổ tìm chấm phe kia bị hấp thụ
SEED = 20261210


def load_train():
    a_b, a_l = CM.load('A')
    b_b, b_l = CM.load('B', lo='2026-11-03 00:00:00')
    sp = FB.AB_SPLIT
    bars = pd.concat([a_b[a_b.datetime < sp], b_b[b_b.datetime >= sp]], ignore_index=True)
    lv = pd.concat([a_l[a_l.datetime < sp], b_l[b_l.datetime >= sp]], ignore_index=True)
    assert bars.datetime.max() < TRAIN_END and lv.datetime.max() < TRAIN_END
    bars = bars.sort_values('datetime').reset_index(drop=True)
    return bars, lv


class G:  # dãy nến M1 liên tục (mọi giờ)
    pass


def build():
    bars, lv = load_train()
    days = FB.build_days(bars[FB.BAR_COLS].copy(), lv[FB.LV_COLS].copy(), extra_thresholds=())
    g = G()
    g.t = bars.datetime.values
    g.o = bars.open.values.astype(float); g.h = bars.high.values.astype(float)
    g.l = bars.low.values.astype(float); g.c = bars.close.values.astype(float)
    g.d = bars.delta.values.astype(float)
    g.pos = {t: i for i, t in enumerate(g.t)}
    ny = pd.to_datetime(bars.datetime).dt.tz_localize('UTC').dt.tz_convert('America/New_York')
    g.hm = (ny.dt.hour * 60 + ny.dt.minute).values.astype(int)
    g.nyd = ny.dt.strftime('%Y-%m-%d').values
    # dãy nến của "phiên giao dịch" mỗi ngày: cùng ngày NY, 00:00 -> 16:00 (gồm phiên Âu + RTH)
    for d in days:
        idx = np.nonzero((g.nyd == d.date) & (g.hm < 960))[0]
        k5 = {t: int(k) for t, k in zip(d.m1_t, d.m5_of_m1)}
        d.s_i = idx; d.s_o = g.o[idx]; d.s_h = g.h[idx]; d.s_l = g.l[idx]; d.s_hm = g.hm[idx]; d.s_t = g.t[idx]
        d.s_k5 = np.array([k5.get(t, -1) for t in d.s_t])
    ad = np.abs(g.d); cs = np.concatenate([[0.0], np.cumsum(ad)])
    g.tb = np.full(len(ad), np.nan)
    g.tb[DELTA_N:] = (cs[DELTA_N:-1] - cs[:-DELTA_N - 1]) / DELTA_N    # TB |delta| của 20 nến TRƯỚC nến i
    # tín hiệu
    g.dotB = defaultdict(list); g.dotS = defaultdict(list); g.exhT = set(); g.exhB = set(); g.zones = defaultdict(list)
    with open(os.path.join(SIG, 'marks.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['t'] + ':00' >= TRAIN_END:
                break                                   # file xếp theo giờ: dừng đọc, không nhìn TEST
            i = g.pos.get(r['t'] + ':00')
            if i is None:
                continue
            k = r['kind']
            if k == 'dotB': g.dotB[i].append(float(r['price']))
            elif k == 'dotS': g.dotS[i].append(float(r['price']))
            elif k == 'exhT': g.exhT.add(i)
            elif k == 'exhB': g.exhB.add(i)
            elif k in ('zoneB', 'zoneS'):
                lo, hi = r['price'].split('-')
                g.zones[i].append((1 if k == 'zoneB' else -1, float(lo), float(hi)))
    g.sh = defaultdict(set)
    with open(os.path.join(SIG, 'sh.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['sweep_time'] + ':00' >= TRAIN_END:
                break
            i = g.pos.get(r['sweep_time'] + ':00')
            if i is not None:
                g.sh[i].add((1 if r['side'] == 'day' else -1, float(r['level'])))   # day = quét đáy -> ủng hộ buy
    return days, g


# ---------------------------------------------------------------- Tầng xác nhận CORVEN (M1)
def candle_ok(g, i, s):
    rng = g.h[i] - g.l[i]
    if rng <= 0: return False
    if s > 0: return g.c[i] > g.o[i] and (g.c[i] - g.l[i]) / rng >= 0.5
    return g.c[i] < g.o[i] and (g.h[i] - g.c[i]) / rng >= 0.5


def delta_ok(g, i, s):
    return g.d[i] * s > 0 and abs(g.d[i]) >= DELTA_K * g.tb[i]


def dot_ok(g, i, s):
    d = g.dotB if s > 0 else g.dotS
    return any(d.get(m) for m in range(i - DOT_WIN + 1, i + 1))


def exh_valid(g, m, i, s):
    """kiệt sức đáy (s=+1) / đỉnh (s=-1) ở nến m còn hiệu lực tới nến i."""
    if s > 0: return all(g.l[k] >= g.l[m] for k in range(m + 1, i + 1))
    return all(g.h[k] <= g.h[m] for k in range(m + 1, i + 1))


def exh_block(g, i, s):
    ex = g.exhT if s > 0 else g.exhB
    return any(m in ex and exh_valid(g, m, i, -s) for m in range(i - EXH_BLOCK + 1, i + 1))


def zone_ok_at(g, m, s, lo, hi):
    """luật 7b: trả chỉ số nến mà vùng stacked sinh ở nến m 'đạt', hoặc None."""
    bl, bh = min(g.o[m], g.c[m]), max(g.o[m], g.c[m])
    ov = max(0.0, min(hi, bh) - max(lo, bl)); hgt = hi - lo
    inside = (ov >= 0.5 * hgt - 1e-9) if hgt > 0 else (bl <= lo <= bh)
    if inside: return m
    if m + 1 < len(g.c) and ((s > 0 and g.c[m + 1] > hi) or (s < 0 and g.c[m + 1] < lo)): return m + 1
    return None


def second_generic(g, i, s):
    """tín hiệu thứ hai không phụ thuộc mốc: kiệt sức / stop hunt / stacked mới."""
    out = []
    Wr = range(i - W + 1, i + 1)
    ex = g.exhB if s > 0 else g.exhT
    if any(m in ex and exh_valid(g, m, i, s) for m in Wr): out.append('kiet_suc')
    if any(sd == s and (g.c[i] - lv) * s > 0 for m in Wr for (sd, lv) in g.sh.get(m, ())): out.append('stop_hunt')
    done = False
    for m in Wr:
        for (sd, lo, hi) in g.zones.get(m, ()):
            if sd == s:
                ok = zone_ok_at(g, m, s, lo, hi)
                if ok is not None and ok <= i: done = True
    if done: out.append('stacked_moi')
    return out


def absorb(g, i, s, L, Z):
    """Hấp thụ: trong W có nến a mang chấm của PHE KIA tại giá p nằm trong vùng hoặc quá vùng (buy: p <= L+Z; sell: p >= L-Z)
    và nến tín hiệu đóng vượt p (buy: Close[i] > p)  => phe kia ra tay lớn tại vùng mà đang lỗ."""
    dots = g.dotS if s > 0 else g.dotB
    for m in range(i - ABS_WIN + 1, i + 1):
        for p in dots.get(m, ()):
            if s > 0 and p <= L + Z and g.c[i] > p: return True
            if s < 0 and p >= L - Z and g.c[i] < p: return True
    return False


def absorb_any(g, i, s):
    """bản không cần mốc (cho đối chứng 'xác nhận không zone'): chấm phe kia trong W đang lỗ lúc nến i đóng."""
    dots = g.dotS if s > 0 else g.dotB
    return any((g.c[i] - p) * s > 0 for m in range(i - ABS_WIN + 1, i + 1) for p in dots.get(m, ()))


# ---------------------------------------------------------------- mốc Fabio + vị trí
def level_cands(day, g, i, s, k5, *, need_approach=True, rule_target=True):
    """Trả list (khoá ưu tiên, dict) các mốc qua luật hướng + vị trí + stop + đích. i = chỉ số toàn cục nến tín hiệu."""
    Z, H = day.Z, day.H
    wl = min(g.l[i - W + 1:i + 1]); wh = max(g.h[i - W + 1:i + 1])
    pc = g.c[i - W - APPROACH_N + 1:i - W + 1]          # 30 nến ngay trước W
    out = []
    for z in FB.zones_of(day, k5):
        if z.moc == 'VAH' and s != -1: continue
        if z.moc == 'VAL' and s != 1: continue
        withbias = (H == 'Tang' and s == 1) or (H == 'Giam' and s == -1)
        if z.moc == 'POC' and not withbias: continue
        L = z.L
        if s == 1:
            if not (wl <= L + Z and g.c[i] >= L - Z): continue
            if need_approach and not (pc.max() > L + Z): continue
            sl = min(wl, L - Z) - BUF; ext = wl
        else:
            if not (wh >= L - Z and g.c[i] <= L + Z): continue
            if need_approach and not (pc.min() < L - Z): continue
            sl = max(wh, L + Z) + BUF; ext = wh
        R = abs(sl - g.c[i])
        if R > CAPK * day.medr_prev: continue
        fade = z.moc != 'POC' and (z.nhom == 'DEV' or not withbias)
        if fade and rule_target and (g.c[i] - z.tgt) * (-s) < 2 * R: continue
        gp = 6 if z.nhom == 'DEV' else int(z.nhom[1])
        out.append(((gp, abs(ext - L), 0 if z.moc != 'POC' else 1),
                    dict(nhom=z.nhom, moc=z.moc, gia_moc=L, sl=sl, R_plan=R, danh_nguoc=int(fade), huong=H)))
    out.sort(key=lambda c: c[0])
    return out


def scan(days, g, mode='full'):
    """mode: 'full' = zone + xác nhận CORVEN; 'zone_only' = zone + nến đẹp (bỏ luật 15-17);
    'confirm_only' = xác nhận CORVEN không cần zone. Trả ứng viên TRƯỚC quản lý vị thế."""
    cands = []
    for day in days:
        if not (TRADE_FROM <= day.date <= TRADE_TO) or day.prev is None or len(day.backs) < 2: continue
        for j in range(len(day.s_t)):
            hm = int(day.s_hm[j])
            if not (HM_FROM <= hm <= HM_TO) or HM_SKIP[0] <= hm <= HM_SKIP[1] or j + 1 >= len(day.s_t): continue
            i = int(day.s_i[j])
            k5 = int(day.s_k5[j])
            for s in (1, -1):
                if not candle_ok(g, i, s): continue
                if mode != 'zone_only':
                    if not (delta_ok(g, i, s) and dot_ok(g, i, s)) or exh_block(g, i, s): continue
                gen = second_generic(g, i, s) if mode != 'zone_only' else []
                if mode == 'confirm_only':
                    sec = gen + (['hap_thu'] if absorb_any(g, i, s) else [])
                    if not sec: continue
                    wl = min(g.l[i - W + 1:i + 1]); wh = max(g.h[i - W + 1:i + 1])
                    sl = wl - BUF if s == 1 else wh + BUF
                    R = abs(sl - g.c[i])
                    if R > CAPK * day.medr_prev: continue
                    cands.append(dict(date=day.date, t=day.s_t[j], j=j, side=s, nhom='-', moc='-', gia_moc=np.nan, sl=sl,
                                      R_plan=R, danh_nguoc=0, huong=day.H, sec='+'.join(sec), n_moc=0))
                    continue
                lc = level_cands(day, g, i, s, k5)
                if mode == 'full':
                    lc2 = []
                    for key, c in lc:
                        sec = gen + (['hap_thu'] if absorb(g, i, s, c['gia_moc'], day.Z) else [])
                        if sec:
                            c['sec'] = '+'.join(sec); lc2.append((key, c))
                    lc = lc2
                else:
                    for key, c in lc: c['sec'] = ''
                if not lc: continue
                c = dict(lc[0][1]); c.update(date=day.date, t=day.s_t[j], j=j, side=s, n_moc=len(lc))
                c['all'] = [x[1] for x in lc]
                cands.append(c)
    return cands


def run(days, cands, *, lock=True, tp_mult=2.0, cost=1.0):
    """quản lý vị thế: 1 lệnh mở; mốc vừa SL thì khoá tới hết ngày (thử mốc kế trong danh sách ưu tiên)."""
    dd = {d.date: d for d in days}
    by = defaultdict(list)
    for c in cands: by[c['date']].append(c)
    trades = []
    for date in sorted(by):
        day = dd[date]; busy_until = -1; locked = set()
        for c in sorted(by[date], key=lambda x: (x['j'], -x['side'])):
            if c['j'] < busy_until: continue          # lệnh trước chưa thoát xong (thoát ở nến x thì nến tín hiệu >= x mới được xét)
            pick = None
            for m in c.get('all', [c]):
                if (m['nhom'], m['moc']) not in locked or m['nhom'] == '-':
                    pick = m; break
            if pick is None: continue
            start = c['j'] + 1
            entry = day.s_o[start]; s = c['side']; sl = pick['sl']
            if (entry - sl) * s < FLOOR: sl = entry - s * FLOOR
            r = FB.simulate(day.s_o, day.s_h, day.s_l, day.s_hm, start, s, sl, tp_mult=tp_mult, cost=cost)
            if r is None: continue
            t = dict(date=date, t_sig=c['t'], t_entry=day.s_t[start], side=s, nhom=pick['nhom'], moc=pick['moc'],
                     gia_moc=pick['gia_moc'], sec=pick.get('sec', c.get('sec', '')), danh_nguoc=pick['danh_nguoc'], huong=c['huong'],
                     entry=entry, sl=sl, R=r['R'], outcome=r['outcome'], exit_px=r['exit_px'], t_exit=day.s_t[r['exit_i']],
                     r=r['r'], r_gross=r['r_gross'], hm=int(day.s_hm[start]))
            trades.append(t)
            busy_until = r['exit_i']
            if lock and r['outcome'] == 'SL' and pick['nhom'] != '-': locked.add((pick['nhom'], pick['moc']))
    return trades


def stats(tr):
    if not tr: return 'n=0'
    r = np.array([t['r'] for t in tr]); rg = np.array([t['r_gross'] for t in tr])
    oc = defaultdict(int)
    for t in tr: oc[t['outcome']] += 1
    cum = np.cumsum(r); ddn = float((np.maximum.accumulate(np.concatenate([[0], cum])) - np.concatenate([[0], cum])).max())
    return 'n=%3d WR=%3.0f%% R/lệnh=%+.3f (trước phí %+.3f) tổngR=%+6.1f sụt=%.1f stop_tv=%.1f TP%d/SL%d/TIME%d' % (
        len(r), 100 * (r > 0).mean(), r.mean(), rg.mean(), r.sum(), ddn, np.median([t['R'] for t in tr]), oc['TP'], oc['SL'], oc['TIME'])


def random_control(days, tr, n_per=200, n_sets=1000, tp_mult=2.0, seed=SEED):
    """mỗi lệnh thật: 200 lệnh ngẫu nhiên cùng hướng, cùng khoảng stop (điểm), giờ NY ±30 phút, ngày giao dịch bất kỳ trong TRAIN."""
    if not tr: return None
    rnd = random.Random(seed)
    tdays = [d for d in days if TRADE_FROM <= d.date <= TRADE_TO and d.prev is not None and len(d.backs) >= 2]
    pool = []
    for t in tr:
        rs = []
        while len(rs) < n_per:
            d = rnd.choice(tdays)
            hm = t['hm'] + rnd.randint(-30, 30)
            if hm < HM_FROM or hm > 930: continue
            js = np.nonzero(d.s_hm == hm)[0]
            if not len(js): continue
            j = int(js[0]); e = d.s_o[j]
            r = FB.simulate(d.s_o, d.s_h, d.s_l, d.s_hm, j, t['side'], e - t['side'] * t['R'], tp_mult=tp_mult)
            rs.append(r['r'])
        pool.append(rs)
    pool = np.array(pool)
    nrng = np.random.default_rng(seed)
    idx = nrng.integers(0, n_per, size=(n_sets, len(tr)))
    means = pool[np.arange(len(tr))[None, :], idx].mean(axis=1)
    real = np.mean([t['r'] for t in tr])
    return dict(med=float(np.median(means)), p95=float(np.percentile(means, 95)), pct=float((means < real).mean() * 100), real=real)


def show(name, days, tr, ctrl=True):
    print('%-34s %s' % (name, stats(tr)))
    if ctrl and tr:
        rc = random_control(days, tr)
        print('%-34s ngẫu nhiên: trung vị %+.3f · phân vị 95 %+.3f · vị trí lệnh thật %.0f%%' % ('', rc['med'], rc['p95'], rc['pct']))


def split(name, tr, key):
    gp = defaultdict(list)
    for t in tr:
        ks = key(t)
        for k in (ks if isinstance(ks, list) else [ks]): gp[k].append(t)
    for k in sorted(gp): print('   %-30s %s' % ('%s: %s' % (name, k), stats(gp[k])))


if __name__ == '__main__':
    cache = os.path.join(CM.CACHE, 'v0_build2.pkl')
    import pickle
    if os.path.exists(cache): days, g = pickle.load(open(cache, 'rb'))
    else:
        days, g = build(); pickle.dump((days, g), open(cache, 'wb'), protocol=4)
    tdays = [d for d in days if TRADE_FROM <= d.date <= TRADE_TO and len(d.backs) >= 2]
    print('ngày giao dịch TRAIN:', len(tdays), tdays[0].date, '->', tdays[-1].date, '| nến M1 cuối:', g.t[-1])
    if len(sys.argv) > 1 and sys.argv[1] == 'count':     # CHỈ ĐẾM tần suất các phương án (không mô phỏng)
        import itertools
        g_ = globals()
        for hf, dw, aw in itertools.product((9 * 60 + 30, 3 * 60), (1, 3), (3, 10)):
            g_['HM_FROM'] = hf; g_['DOT_WIN'] = dw; g_['ABS_WIN'] = aw
            cc = scan(days, g, 'full')
            print('từ %02d:%02d · chấm trong %d nến · hấp thụ trong %2d nến: %3d ứng viên = %.2f/ngày, %d ngày có, stop dự kiến trung vị %.1f' % (
                hf // 60, hf % 60, dw, aw, len(cc), len(cc) / len(tdays), len({c['date'] for c in cc}), np.median([c['R_plan'] for c in cc])))
        sys.exit()
    full = scan(days, g, 'full')
    print('ứng viên (trước quản lý vị thế):', len(full), '= %.2f/ngày' % (len(full) / len(tdays)),
          '| ngày có ứng viên:', len({c['date'] for c in full}), '| stop dự kiến trung vị %.1f' % np.median([c['R_plan'] for c in full]))
    tr = run(days, full)
    show('VÒNG 0 — zone + xác nhận CORVEN', days, tr)
    half = tdays[len(tdays) // 2].date
    split('nửa TRAIN', tr, lambda t: 'đầu (< %s)' % half if t['date'] < half else 'sau')
    split('hướng', tr, lambda t: 'buy' if t['side'] == 1 else 'sell')
    split('loại mốc', tr, lambda t: t['moc'])
    split('nhóm mốc', tr, lambda t: 'D1' if t['nhom'] == 'D1' else ('DEV' if t['nhom'] == 'DEV' else 'D2-5'))
    split('thuận/ngược', tr, lambda t: 'đánh ngược' if t['danh_nguoc'] else 'thuận')
    split('tín hiệu thứ hai', tr, lambda t: t['sec'].split('+'))
    split('phiên', tr, lambda t: 'Âu (03:00–09:30)' if t['hm'] < 570 else 'Mỹ (RTH)')
    split('bias', tr, lambda t: t['huong'])
    print()
    zo = run(days, scan(days, g, 'zone_only')); show('Đối chứng: zone, bỏ luật 15–17', days, zo, ctrl=False)
    co = run(days, scan(days, g, 'confirm_only'), lock=False); show('Đối chứng: xác nhận, không zone', days, co, ctrl=False)
    # file tham chiếu
    cols = ['date', 't', 'side', 'nhom', 'moc', 'gia_moc', 'sl', 'R_plan', 'danh_nguoc', 'huong', 'sec', 'n_moc']
    with open(os.path.join(HERE, 'ref_candidates_train.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(cols)
        for c in full: w.writerow([c[k] if not isinstance(c[k], float) else '%.2f' % c[k] for k in cols])
    cols = ['date', 't_sig', 't_entry', 'side', 'nhom', 'moc', 'gia_moc', 'sec', 'danh_nguoc', 'huong', 'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']
    with open(os.path.join(HERE, 'ref_trades_train.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(cols)
        for t in tr: w.writerow([t[k] if not isinstance(t[k], float) else '%.4f' % t[k] for k in cols])
