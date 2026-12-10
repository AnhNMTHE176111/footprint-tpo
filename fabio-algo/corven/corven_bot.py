# -*- coding: utf-8 -*-
"""SPEC-V2: zone Fabio + xác nhận footprint CORVEN trên nến M1 (NQ). Bản cài đặt chuẩn (Opus).

- Zone, bias, profile: dùng nguyên fabio_bot.build_days / zones_of (SPEC-V2 mục 1.1, 2).
- Xác nhận: X1–X5 (SPEC-V2 mục 3) trên dãy nến M1 liên tục G, tín hiệu OrderFlowBubbles C# thật (signals/).
- Mọi tham số nằm trong Cfg; các vòng tối ưu chỉ được thêm/bật luật qua Cfg, ghi vào nhật ký SPEC-V2 mục 11.
- Kỷ luật dữ liệu: build(until=TRAIN_END) mặc định; đọc TEST chỉ qua build(..., allow_test=True) trong run_test.py.
"""
import csv, math, os, random, sys
from collections import defaultdict
from dataclasses import dataclass, field, replace
from typing import Callable, List, Optional

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..')))
import fabio_bot as FB  # noqa: E402

TRAIN_END = '2026-11-07 00:00:00'
TRAIN = ('2026-09-16', '2026-11-06')
TEST = ('2026-11-09', '2026-12-02')
FULL_END = '2026-12-03 00:00:00'          # giai đoạn 3: học trên toàn bộ dữ liệu đang có
FULL = ('2026-09-16', '2026-12-02')
SIG = os.path.join(HERE, 'signals')
SEED = 20261210


@dataclass
class Cfg:
    W: int = 3                 # cửa sổ phản ứng [i-2, i]
    DELTA_N: int = 20
    DELTA_K: float = 1.0
    EXH_BLOCK: int = 5
    APPROACH_N: int = 30
    BUF: float = 2.0
    FLOOR: float = 5.0
    CAPK: float = 1.0          # trần stop = CAPK × medr phiên trước
    HM_FROM: int = 180         # 03:00 NY
    HM_TO: int = 929           # 15:29 NY
    SKIP: tuple = (570, 589)   # bỏ 09:30–09:49
    DOT_WIN: int = 1
    ABS_WIN: int = 3
    need_approach: bool = True
    rule_target: bool = True
    tp_mult: float = 2.0
    cost: float = 1.0
    lock: bool = True
    # luật thêm của các vòng tối ưu: hàm (ctx, day, cand, zone) -> True nếu GIỮ; tên để báo cáo
    extra: tuple = ()
    sl_close: bool = False         # giai đoạn 3 vòng 5: thoát lỗ khi NẾN M1 ĐÓNG qua SL (thoát ở open nến kế), không thoát vì râu
    doi_vai: bool = False          # giai đoạn 2 vòng 3: VAL sell ngày Giảm / VAH buy ngày Tăng (D1…D5), mốc đổi vai


# ---------------------------------------------------------------- dữ liệu
class Ctx:
    """Dãy nến M1 liên tục G (mọi giờ) + tín hiệu + danh sách phiên RTH đầy đủ (days)."""


def build(cache_dir, until=TRAIN_END, allow_test=False):
    if until > TRAIN_END and not allow_test:
        raise AssertionError('vòng tối ưu chỉ được đọc dữ liệu < %s' % TRAIN_END)
    bars, lv = FB.load_raw(cache_dir)
    bars = bars[bars.datetime < until].sort_values('datetime').reset_index(drop=True)
    lv = lv[lv.datetime < until]
    assert bars.datetime.max() < until
    c = Ctx()
    c.until = until
    c.days = FB.build_days(bars, lv, extra_thresholds=())
    c.t = bars.datetime.values
    c.o = bars.open.values.astype(float); c.h = bars.high.values.astype(float)
    c.l = bars.low.values.astype(float); c.c = bars.close.values.astype(float)
    c.d = bars.delta.values.astype(float)
    c.pos = {t: i for i, t in enumerate(c.t)}
    ny = pd.to_datetime(bars.datetime).dt.tz_localize('UTC').dt.tz_convert('America/New_York')
    c.hm = (ny.dt.hour * 60 + ny.dt.minute).values.astype(int)
    c.nyd = ny.dt.strftime('%Y-%m-%d').values
    load_signals(c, until)
    attach_sessions(c)
    return c


def tb_delta(d, n):
    """TB|delta| của n nến TRƯỚC nến i (không gồm i); NaN khi chưa đủ n nến."""
    ad = np.abs(np.asarray(d, float))
    cs = np.concatenate([[0.0], np.cumsum(ad)])
    out = np.full(len(ad), np.nan)
    if len(ad) > n:
        out[n:] = (cs[n:-1] - cs[:-n - 1]) / n
    return out


def load_signals(c, until):
    c.dotB = defaultdict(list); c.dotS = defaultdict(list)
    c.exhT = set(); c.exhB = set(); c.zones = defaultdict(list); c.exh_ctx = {}
    with open(os.path.join(SIG, 'marks.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            t = r['t'] + ':00'
            if t >= until:
                continue
            i = c.pos.get(t)
            if i is None:
                continue
            k = r['kind']
            if k == 'dotB':
                c.dotB[i].append(float(r['price']))
            elif k == 'dotS':
                c.dotS[i].append(float(r['price']))
            elif k == 'exhT':
                c.exhT.add(i)
            elif k == 'exhB':
                c.exhB.add(i)
            elif k in ('zoneB', 'zoneS'):
                lo, hi = r['price'].split('-')
                c.zones[i].append((1 if k == 'zoneB' else -1, float(lo), float(hi)))
    with open(os.path.join(SIG, 'marks_exh.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            t = r['t'] + ':00'
            if t < until and t in c.pos:
                c.exh_ctx[(c.pos[t], r['kind'])] = r['context']
    c.sh = defaultdict(set)
    with open(os.path.join(SIG, 'sh.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            t = r['sweep_time'] + ':00'
            if t >= until:
                continue
            i = c.pos.get(t)
            if i is not None:
                c.sh[i].add((1 if r['side'] == 'day' else -1, float(r['level'])))   # quét đáy → ủng hộ buy
    c.tb = tb_delta(c.d, Cfg.DELTA_N)


def attach_sessions(c):
    """Phiên giao dịch của ngày d = nến G có ngày NY = d và giờ NY < 16:00."""
    by = defaultdict(list)
    for i, (d, hm) in enumerate(zip(c.nyd, c.hm)):
        if hm < 960:
            by[d].append(i)
    for day in c.days:
        idx = np.array(by.get(day.date, []), dtype=int)
        k5 = {t: int(k) for t, k in zip(day.m1_t, day.m5_of_m1)}
        day.s_i = idx
        day.s_o = c.o[idx]; day.s_h = c.h[idx]; day.s_l = c.l[idx]; day.s_hm = c.hm[idx]; day.s_t = c.t[idx]
        day.s_k5 = np.array([k5.get(t, -1) for t in day.s_t], dtype=int)


def trading_days(c, period):
    return FB.trading_days(c.days, period)


# ---------------------------------------------------------------- X1–X5
def candle_ok(c, i, s):
    rng = c.h[i] - c.l[i]
    if rng <= 0:
        return False
    if s > 0:
        return c.c[i] > c.o[i] and (c.c[i] - c.l[i]) / rng >= 0.5
    return c.c[i] < c.o[i] and (c.h[i] - c.c[i]) / rng >= 0.5


def delta_ok(c, i, s, cfg):
    tb = c.tb[i]
    if not np.isfinite(tb):
        return False
    return c.d[i] * s > 0 and abs(c.d[i]) >= cfg.DELTA_K * tb


def dot_ok(c, i, s, cfg):
    dd = c.dotB if s > 0 else c.dotS
    return any(dd.get(m) for m in range(i - cfg.DOT_WIN + 1, i + 1))


def exh_alive(c, m, i, s):
    """Kiệt sức ở nến m còn hiệu lực tới nến i. s=+1: kiệt sức đáy (Low[m] chưa bị râu thấp hơn); s=-1: đỉnh."""
    if s > 0:
        return all(c.l[k] >= c.l[m] for k in range(m + 1, i + 1))
    return all(c.h[k] <= c.h[m] for k in range(m + 1, i + 1))


def exh_block(c, i, s, cfg):
    """X4: muốn buy mà có kiệt sức ĐỈNH còn hiệu lực trong [i-4, i] → chặn (sell đối xứng)."""
    ex = c.exhT if s > 0 else c.exhB
    return any(m in ex and exh_alive(c, m, i, -s) for m in range(i - cfg.EXH_BLOCK + 1, i + 1))


def zone_ready_at(c, m, s, lo, hi):
    """Luật 7b: vùng stacked sinh ở nến m 'đạt' tại m (≥ 50% chiều cao vùng nằm trong thân) hoặc tại m+1 (nến kế đóng vượt)."""
    bl, bh = min(c.o[m], c.c[m]), max(c.o[m], c.c[m])
    hgt = hi - lo
    if hgt > 0:
        ov = max(0.0, min(hi, bh) - max(lo, bl))
        inside = ov >= 0.5 * hgt - 1e-9
    else:
        inside = bl <= lo <= bh
    if inside:
        return m
    if m + 1 < len(c.c) and ((s > 0 and c.c[m + 1] > hi) or (s < 0 and c.c[m + 1] < lo)):
        return m + 1
    return None


def second_generic(c, i, s, cfg):
    out = []
    win = range(i - cfg.W + 1, i + 1)
    ex = c.exhB if s > 0 else c.exhT
    if any(m in ex and exh_alive(c, m, i, s) for m in win):
        out.append('kiet_suc')
    if any(sd == s and (c.c[i] - lv) * s > 0 for m in win for sd, lv in c.sh.get(m, ())):
        out.append('stop_hunt')
    for m in win:
        if any(sd == s and (z := zone_ready_at(c, m, s, lo, hi)) is not None and z <= i for sd, lo, hi in c.zones.get(m, ())):
            out.append('stacked_moi')
            break
    return out


def absorb(c, i, s, L, Z, cfg):
    """X5a hấp thụ: trong W có chấm của PHE KIA ở giá p trong/quá vùng (buy: p ≤ L+Z) và Close[i] vượt p."""
    dots = c.dotS if s > 0 else c.dotB
    for m in range(i - cfg.ABS_WIN + 1, i + 1):
        for p in dots.get(m, ()):
            if s > 0 and p <= L + Z and c.c[i] > p:
                return True
            if s < 0 and p >= L - Z and c.c[i] < p:
                return True
    return False


# ---------------------------------------------------------------- zone + vị trí (SPEC-V2 mục 2)
def zone_cands(c, day, i, s, k5, cfg):
    Z, H = day.Z, day.H
    w0 = i - cfg.W + 1
    wl = c.l[w0:i + 1].min(); wh = c.h[w0:i + 1].max()
    a0 = w0 - cfg.APPROACH_N
    if a0 < 0:
        return []
    pc = c.c[a0:w0]
    out = []
    for z in FB.zones_of(day, k5):
        withbias = (H == 'Tang' and s == 1) or (H == 'Giam' and s == -1)
        flip = cfg.doi_vai and withbias and z.nhom != 'DEV'
        if z.moc == 'VAH' and s != -1 and not flip:
            continue
        if z.moc == 'VAL' and s != 1 and not flip:
            continue
        if z.moc == 'POC' and not withbias:
            continue
        L = z.L
        if s == 1:
            if not (wl <= L + Z and c.c[i] >= L - Z):
                continue
            if cfg.need_approach and not (pc.max() > L + Z):
                continue
            sl = min(wl, L - Z) - cfg.BUF; ext = wl
        else:
            if not (wh >= L - Z and c.c[i] <= L + Z):
                continue
            if cfg.need_approach and not (pc.min() < L - Z):
                continue
            sl = max(wh, L + Z) + cfg.BUF; ext = wh
        R = abs(sl - c.c[i])
        if R > cfg.CAPK * day.medr_prev:
            continue
        fade = z.moc != 'POC' and (z.nhom == 'DEV' or not withbias)
        if fade and cfg.rule_target and (c.c[i] - z.tgt) * (-s) < 2 * R:
            continue
        gp = 6 if z.nhom == 'DEV' else int(z.nhom[1])
        out.append(((gp, abs(ext - L), 0 if z.moc != 'POC' else 1),
                    dict(nhom=z.nhom, moc=z.moc, gia_moc=L, tgt=z.tgt, sl=sl, R_plan=R, danh_nguoc=int(fade))))
    out.sort(key=lambda x: x[0])
    return [x[1] for x in out]


def in_window(hm, cfg):
    return cfg.HM_FROM <= hm <= cfg.HM_TO and not (cfg.SKIP[0] <= hm <= cfg.SKIP[1])


def scan(c, days, cfg=Cfg()):
    """Ứng viên TRƯỚC quản lý vị thế."""
    out = []
    for day in days:
        n = len(day.s_i)
        for j in range(n - 1):
            if not in_window(int(day.s_hm[j]), cfg):
                continue
            i = int(day.s_i[j])
            k5 = int(day.s_k5[j])
            for s in (1, -1):
                if not candle_ok(c, i, s):
                    continue
                if not (delta_ok(c, i, s, cfg) and dot_ok(c, i, s, cfg)) or exh_block(c, i, s, cfg):
                    continue
                gen = second_generic(c, i, s, cfg)
                zs = []
                for z in zone_cands(c, day, i, s, k5, cfg):
                    sec = gen + (['hap_thu'] if absorb(c, i, s, z['gia_moc'], day.Z, cfg) else [])
                    if not sec:
                        continue
                    z = dict(z, sec='+'.join(sec))
                    cand = dict(date=day.date, t=day.s_t[j], j=j, i=i, side=s, huong=day.H, nhom_bias=day.nhom_bias)
                    if all(f(c, day, cand, z) for _, f in cfg.extra):
                        zs.append(z)
                if not zs:
                    continue
                out.append(dict(date=day.date, t=day.s_t[j], j=j, i=i, side=s, huong=day.H, nhom_bias=day.nhom_bias,
                                n_moc=len(zs), zones=zs, **zs[0]))
    return out


def simulate_close(o, h, l, cl, hm, start, side, sl, tp_mult=2.0, cost=1.0):
    """Như FB.simulate nhưng stop xét bằng GIÁ ĐÓNG nến M1 (Fable vòng 5, rounds/vong5_full/DE-XUAT.md).
    Mỗi nến: giờ >= 15:55 -> TIME ở open; chạm đích -> TP (xét trước stop); Close vượt SL -> thoát ở Open nến kế (ghi 'SL').
    Close đúng bằng SL chưa thoát. r có thể < -1."""
    entry = o[start]
    R = abs(entry - sl)
    if R <= 0 or (sl - entry) * side >= 0:
        return None
    tp = FB.rnd_tick(entry + side * tp_mult * R)
    n = len(o)
    for i in range(start, n):
        if hm[i] >= FB.EXIT_HM:
            return FB._res(entry, R, o[i], i, 'TIME', side, cost, False)
        if (h[i] >= tp) if side == 1 else (l[i] <= tp):
            return FB._res(entry, R, tp, i, 'TP', side, cost, True)
        if (cl[i] < sl) if side == 1 else (cl[i] > sl):
            if i + 1 < n:
                return FB._res(entry, R, o[i + 1], i + 1, 'SL', side, cost, False)
            return FB._res(entry, R, cl[i], i, 'SL', side, cost, False)
    return FB._res(entry, R, cl[n - 1], n - 1, 'TIME', side, cost, False)


def _sim(c, day, start, s, sl, cfg):
    if cfg.sl_close:
        return simulate_close(day.s_o, day.s_h, day.s_l, c.c[day.s_i], day.s_hm, start, s, sl, tp_mult=cfg.tp_mult, cost=cfg.cost)
    return FB.simulate(day.s_o, day.s_h, day.s_l, day.s_hm, start, s, sl, tp_mult=cfg.tp_mult, cost=cfg.cost)


def run(c, days, cands, cfg=Cfg()):
    """Quản lý vị thế (SPEC-V2 mục 5)."""
    dd = {d.date: d for d in days}
    by = defaultdict(list)
    for x in cands:
        by[x['date']].append(x)
    trades = []
    for date in sorted(by):
        day = dd[date]
        busy = -1
        locked = set()
        for x in sorted(by[date], key=lambda q: q['j']):
            if x['j'] < busy:
                continue
            pick = next((z for z in x['zones'] if (z['nhom'], z['moc']) not in locked), None)
            if pick is None:
                continue
            start = x['j'] + 1
            s = x['side']
            entry = day.s_o[start]
            sl = pick['sl']
            if (entry - sl) * s < cfg.FLOOR:
                sl = entry - s * cfg.FLOOR
            r = _sim(c, day, start, s, sl, cfg)
            if r is None:
                continue
            t = dict(date=date, t_sig=x['t'], i_sig=x['i'], j_sig=x['j'], t_entry=day.s_t[start], hm=int(day.s_hm[start]),
                     side=s, huong=x['huong'], nhom_bias=x['nhom_bias'], nhom=pick['nhom'], moc=pick['moc'],
                     gia_moc=pick['gia_moc'], Z=day.Z, sec=pick['sec'], danh_nguoc=pick['danh_nguoc'], entry=entry, sl=sl,
                     R=r['R'], outcome=r['outcome'], exit_px=r['exit_px'], t_exit=day.s_t[r['exit_i']], r=r['r'],
                     r_gross=r['r_gross'], exit_j=r['exit_i'])
            trades.append(t)
            busy = r['exit_i']
            if cfg.lock and r['outcome'] == 'SL':
                locked.add((pick['nhom'], pick['moc']))
    return trades


# ---------------------------------------------------------------- đối chứng (SPEC-V2 mục 6)
def scan_zone_only(c, days, cfg=Cfg()):
    """Zone + X1, bỏ X2–X5."""
    out = []
    for day in days:
        for j in range(len(day.s_i) - 1):
            if not in_window(int(day.s_hm[j]), cfg):
                continue
            i = int(day.s_i[j]); k5 = int(day.s_k5[j])
            for s in (1, -1):
                if not candle_ok(c, i, s):
                    continue
                zs = [dict(z, sec='') for z in zone_cands(c, day, i, s, k5, cfg)]
                if zs:
                    out.append(dict(date=day.date, t=day.s_t[j], j=j, i=i, side=s, huong=day.H, nhom_bias=day.nhom_bias,
                                    n_moc=len(zs), zones=zs, **zs[0]))
    return out


def scan_confirm_only(c, days, cfg=Cfg()):
    """X1–X4 + tín hiệu thứ hai (hấp thụ không mốc), SL = cực trị W ± 2; không khoá mốc."""
    out = []
    for day in days:
        for j in range(len(day.s_i) - 1):
            if not in_window(int(day.s_hm[j]), cfg):
                continue
            i = int(day.s_i[j])
            for s in (1, -1):
                if not candle_ok(c, i, s):
                    continue
                if not (delta_ok(c, i, s, cfg) and dot_ok(c, i, s, cfg)) or exh_block(c, i, s, cfg):
                    continue
                sec = second_generic(c, i, s, cfg)
                dots = c.dotS if s > 0 else c.dotB
                if any((c.c[i] - p) * s > 0 for m in range(i - cfg.ABS_WIN + 1, i + 1) for p in dots.get(m, ())):
                    sec = sec + ['hap_thu']
                if not sec:
                    continue
                w0 = i - cfg.W + 1
                sl = c.l[w0:i + 1].min() - cfg.BUF if s == 1 else c.h[w0:i + 1].max() + cfg.BUF
                R = abs(sl - c.c[i])
                if R > cfg.CAPK * day.medr_prev:
                    continue
                z = dict(nhom='-%d' % len(out), moc='-', gia_moc=float('nan'), tgt=None, sl=sl, R_plan=R, danh_nguoc=0,
                         sec='+'.join(sec))
                out.append(dict(date=day.date, t=day.s_t[j], j=j, i=i, side=s, huong=day.H, nhom_bias=day.nhom_bias,
                                n_moc=0, zones=[z], **z))
    return out


def random_control(days, trades, cfg=Cfg(), n_per=200, n_sets=1000, seed=SEED, c=None):
    if not trades:
        return None
    rnd = random.Random(seed)
    pools = []
    for t in trades:
        rs = []
        while len(rs) < n_per:
            d = rnd.choice(days)
            hm = t['hm'] + rnd.randint(-30, 30)
            if hm < cfg.HM_FROM or hm > 930:
                continue
            js = np.nonzero(d.s_hm == hm)[0]
            if not len(js) or js[0] + 1 >= len(d.s_hm):
                continue
            j = int(js[0])
            e = d.s_o[j]
            if cfg.sl_close:
                assert c is not None, 'random_control cần c khi sl_close'
            r = _sim(c, d, j, t['side'], e - t['side'] * t['R'], cfg)
            rs.append(r['r'])
        pools.append(rs)
    pools = np.array(pools)
    g = np.random.default_rng(seed)
    idx = g.integers(0, n_per, size=(n_sets, len(trades)))
    means = pools[np.arange(len(trades))[None, :], idx].mean(axis=1)
    real = float(np.mean([t['r'] for t in trades]))
    return dict(med=float(np.median(means)), p95=float(np.percentile(means, 95)), pos=float((means < real).mean()), real=real)


def stats(tr, nd=None):
    if not tr:
        return dict(n=0)
    tr = sorted(tr, key=lambda t: t['t_entry'])
    r = np.array([t['r'] for t in tr])
    cum = np.concatenate([[0.0], np.cumsum(r)])
    dd = float((np.maximum.accumulate(cum) - cum).max())
    st = mx = 0
    for x in r:
        st = st + 1 if x <= 0 else 0
        mx = max(mx, st)
    oc = defaultdict(int)
    for t in tr:
        oc[t['outcome']] += 1
    return dict(n=len(r), wr=float((r > 0).mean()), avg=float(r.mean()), avg_g=float(np.mean([t['r_gross'] for t in tr])),
                tot=float(r.sum()), streak=mx, dd=dd, perday=len(r) / nd if nd else float('nan'),
                medR=float(np.median([t['R'] for t in tr])), oc='TP %d / SL %d / TIME %d' % (oc['TP'], oc['SL'], oc['TIME']))
