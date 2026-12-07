#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hl_ref.py — BẢN THAM CHIẾU (nguồn sự thật) của lớp "Vùng hợp lưu" trong SessionZones: kháng cự / hỗ trợ từ nến M30
× thành phần volume profile của phiên / tuần ĐÃ ĐÓNG. Fable 2026-12-07. Thuật toán từng bước: SPEC.md.

Chỉ nhận MẢNG THUẦN (không đọc file, không pandas):
    compute(t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks=2, now=None, p=P) -> dict
      t        : giây UTC của nến M30 (tăng dần), đã cắt về cửa sổ chuẩn 35 ngày như StrongZones.CanonicalStart
      o,h,l,c  : giá thật
      lv_*     : khối lượng theo giá của từng nến M30: lv_i = chỉ số nến (tăng dần), lv_tick = round(giá / tick), lv_vol
      now      : giá hiện tại (mặc định = giá đóng nến cuối, nến cuối coi là nến ĐANG CHẠY)
Các bước 1–3 (phiên, U, điểm quay đầu, gom cụm, hộp HVN, POC/VAH/VAL/VWAP) là bản dịch 1:1 của code C# đã có
(SzSeries, StrongZones.Pivots / Cluster / HvnClusters / ProfileStats / DayLevels). Phần MỚI là bước 4–6.
"""
import math
import numpy as np

P = dict(
    # ---- có sẵn trong StrongZoneParams (giữ nguyên giá trị) ----
    K=2, M=6, R=1.0, LB=5, WC=0.30, NMin=3, Tol=0.10, WMin=0.20,
    HvnDays=5, HvnSmooth=0.05, HvnBody=0.80, HvnWidth=0.45, HvnWidenFloor=0.50, HvnWidenClimb=0.05,
    HvnAround=3.0, HvnContrast=2.0, HvnBars=4.5, HvnMassDay=0.12, HvnMassWeek=0.08, HvnMinWidth=0.20,
    HvnMaxPerProfile=2, HvnMaxStep=6.0, HvnMaxCap=4, HvnFloor=0.10,
    MinDayBars=20, UnitDays=5, MinWeekBars=60, GapMinutes=75, WeekGapHours=30, SideLookback=400, VaFrac=0.70,
    # ---- MỚI (lớp hợp lưu) ----
    HlWMax=0.30,      # bề rộng vùng tối đa (×U), tính từ mép xa (2026-12-07: 0,45 → 0,30 theo phản hồi "vùng rộng quá")
    HlSep=0.30,       # hai vùng cách nhau dưới bấy nhiêu (×U) ⇒ chỉ giữ vùng mạnh hơn
    HlRadius=4.0,     # hiển thị: mép gần cách giá ≤ 4 U
    HlMaxSide=2,      # hiển thị: tối đa 2 vùng mỗi phía giá
    HlMaxNames=3,     # nhãn: tối đa 3 tên thành phần, còn lại ghi "+n"
)

# thứ tự cố định của tên thành phần (xếp hạng + nhãn)
THU_TU = ['hvn_w', 'hvn_d', 'poc_w', 'vah_w', 'val_w', 'vwap_w', 'poc_d', 'vah_d', 'val_d', 'vwap_d']
TEN = dict(hvn_w='HVN tuần', hvn_d='HVN ngày', poc_w='POC tuần trước', vah_w='VAH tuần trước', val_w='VAL tuần trước',
           vwap_w='VWAP tuần trước', poc_d='POC hôm qua', vah_d='VAH hôm qua', val_d='VAL hôm qua', vwap_d='VWAP hôm qua')


# ====================================================================== 1. chuỗi nến (SzSeries)
class Series:
    def __init__(self, t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks=2, p=P):
        self.t = np.asarray(t, np.int64); self.n = n = len(self.t)
        self.o, self.h, self.l, self.c = (np.asarray(x, float) for x in (o, h, l, c))
        self.tick = float(tick); self.row = row_ticks * self.tick
        self.lv_tick = np.asarray(lv_tick, np.int64); self.lv_vol = np.asarray(lv_vol, float)
        self.lv_ptr = np.searchsorted(np.asarray(lv_i, np.int64), np.arange(n + 1))
        gap = np.diff(self.t) / 60.0
        cut = np.where(gap > p['GapMinutes'])[0] + 1
        self.days = list(zip(np.r_[0, cut].tolist(), np.r_[cut - 1, n - 1].tolist()))
        cut = np.where(gap > p['WeekGapHours'] * 60)[0] + 1
        self.weeks = list(zip(np.r_[0, cut].tolist(), np.r_[cut - 1, n - 1].tolist()))
        self.day_of = np.zeros(n, np.int64); self.week_of = np.zeros(n, np.int64)
        for k, (a, b) in enumerate(self.days): self.day_of[a:b + 1] = k
        for k, (a, b) in enumerate(self.weeks): self.week_of[a:b + 1] = k
        rng = self.h - self.l
        self.unit_day = np.full(len(self.days), np.nan)
        for k in range(len(self.days)):
            lo = max(0, k - p['UnitDays'])
            if k - lo < 2: continue
            a, b = self.days[lo][0], self.days[k - 1][1]
            s = 0.0
            for i in range(a, b + 1): s += rng[i]
            self.unit_day[k] = s / (b - a + 1)

    def u(self, i): return self.unit_day[self.day_of[i]]

    def ticks_over(self, a, b):
        s, e = self.lv_ptr[max(0, a)], self.lv_ptr[min(self.n, b + 1)]
        if e <= s: return np.zeros(0, np.int64), np.zeros(0)
        u, inv = np.unique(self.lv_tick[s:e], return_inverse=True)
        return u.astype(np.int64), np.bincount(inv, weights=self.lv_vol[s:e])

    def price(self, k):                      # PriceOfTick: k / (1/tick) khi 1/tick nguyên
        inv = 1.0 / self.tick
        return k / round(inv) if abs(inv - round(inv)) < 1e-9 else k * self.tick


# ====================================================================== 2. thành phần volume profile
def value_area_idx(w, frac=0.70):
    """StrongZones.ValueAreaIdx — luật 2 hàng. Trả (poc, hi, lo)."""
    n = len(w); tot = float(np.sum(w))
    if n == 0 or tot <= 0: return -1, -1, -1
    poc = int(np.argmax(w))                 # hoà ⇒ chỉ số nhỏ nhất
    acc = w[poc]; target = tot * frac; lo = hi = poc
    while acc < target and (lo > 0 or hi < n - 1):
        up = (w[hi + 1] if hi < n - 1 else 0) + (w[hi + 2] if hi < n - 2 else 0)
        dn = (w[lo - 1] if lo > 0 else 0) + (w[lo - 2] if lo > 1 else 0)
        if hi >= n - 1: acc += dn; lo = max(0, lo - 2)
        elif lo <= 0: acc += up; hi = min(n - 1, hi + 2)
        elif up >= dn: acc += up; hi = min(n - 1, hi + 2)
        else: acc += dn; lo = max(0, lo - 2)
    return poc, hi, lo


def hvn_clusters(tk, v, tick, up, nbars, mass_min, p=P):
    """StrongZones.HvnClusters (không lấy vùng đệm). Trả list (lo_tick, hi_tick, peak_tick, mass)."""
    out = []
    if len(tk) == 0 or not np.isfinite(up) or up <= 0: return out
    t0 = int(tk[0]); n = int(tk[-1]) - t0 + 1
    if n < 3: return out
    w = np.zeros(n); np.add.at(w, np.asarray(tk, np.int64) - t0, v)
    tot = float(w.sum())
    if tot <= 0: return out
    upT = up / tick
    h = max(1, int(math.floor(p['HvnSmooth'] * up / tick + 0.5)))
    dn = max(1, int(math.floor(min(p['HvnAround'] * up / tick, 1e9) + 0.5)))
    wt = p['HvnWidth'] * upT
    f = math.floor((n - 1) / (p['HvnMaxStep'] * upT))
    max_boxes = int(min(p['HvnMaxCap'], max(p['HvnMaxPerProfile'], f)))
    cs = np.r_[0.0, np.cumsum(w)]
    ii = np.arange(n)
    S = cs[np.minimum(n, ii + h + 1)] - cs[np.maximum(0, ii - h)]
    p1 = float(S.max())
    used = np.zeros(n, bool)
    for _ in range(2000):
        cnd = np.where(used, -1.0, S)
        ib = int(np.argmax(cnd)); Pk = float(cnd[ib])
        if Pk <= 0 or Pk < p['HvnFloor'] * p1: break
        thr = p['HvnBody'] * Pk
        lo = hi = ib
        while lo > 0 and not used[lo - 1] and S[lo - 1] >= thr: lo -= 1
        while hi < n - 1 and not used[hi + 1] and S[hi + 1] >= thr: hi += 1
        vai = (lo > 0 and used[lo - 1] and S[lo - 1] >= thr) or (hi < n - 1 and used[hi + 1] and S[hi + 1] >= thr)
        if vai: used[lo:hi + 1] = True; continue
        if Pk < float(S[max(0, ib - dn):min(n - 1, ib + dn) + 1].max()): used[lo:hi + 1] = True; continue
        fl = p['HvnWidenFloor'] * Pk; vd = p['HvnWidenClimb'] * Pk
        mL = float(S[lo:ib + 1].min()); mR = float(S[ib:hi + 1].min())
        while (hi - lo) < wt:
            okL = lo > 0 and not used[lo - 1] and S[lo - 1] >= fl and S[lo - 1] <= mL + vd
            okR = hi < n - 1 and not used[hi + 1] and S[hi + 1] >= fl and S[hi + 1] <= mR + vd
            if not okL and not okR: break
            if okL and (not okR or S[lo - 1] >= S[hi + 1]): lo -= 1; mL = min(mL, float(S[lo]))
            else: hi += 1; mR = min(mR, float(S[hi]))
        used[lo:hi + 1] = True
        if (hi - lo) < p['HvnMinWidth'] * upT: continue
        vIn = float(w[lo:hi + 1].sum()); nIn = hi - lo + 1
        A = max(0, lo - dn); Z = min(n - 1, hi + dn)
        nOut = (lo - A) + (Z - hi)
        vOut = float(w[A:lo].sum()) + float(w[hi + 1:Z + 1].sum())
        lon = vIn >= mass_min * tot
        noi = vIn * nbars >= p['HvnBars'] * tot and vIn * nOut >= p['HvnContrast'] * vOut * nIn
        if not (lon or noi): continue
        out.append((t0 + lo, t0 + hi, t0 + ib, vIn / tot))
        if len(out) >= max_boxes: break
    return out


def profile_points(S, a, b, p=P):
    """StrongZones.ProfileStats: POC / VAH / VAL trên hàng row (2 tick), VWAP trên từng tick. None nếu thiếu khối lượng theo giá."""
    tk, tv = S.ticks_over(a, b)
    if len(tk) == 0: return None
    px = np.array([S.price(int(k)) for k in tk])
    rid = np.round(px / S.row).astype(np.int64)        # làm tròn nửa về chẵn, như Math.Round của C#
    ur, inv = np.unique(rid, return_inverse=True)
    w = np.bincount(inv, weights=tv)
    if len(w) < 3: return None
    poc, vh, vl = value_area_idx(w, p['VaFrac'])
    if poc < 0: return None
    sv = spv = 0.0
    for q in range(len(px)): sv += tv[q]; spv += px[q] * tv[q]
    return dict(poc=float(ur[poc] * S.row), vah=float(ur[vh] * S.row), val=float(ur[vl] * S.row), vwap=spv / sv)


def day_levels(S, d, p=P):
    """Thành phần VP của phiên d (cố định suốt phiên) — chỉ từ phiên / tuần đã đóng trước d.
    Trả list dict(name, lo, hi, band, end, src). Khác StrongZones.DayLevels: thêm POC, bỏ VWAP ±1σ, không cắt chỗ nối
    (bản tham chiếu chỉ chạy một hợp đồng; C# giữ nguyên phần Seg / lastSp đang có)."""
    out = []
    a0 = S.days[d][0]

    def add_points(st, pre):
        for nm in ('poc', 'vah', 'val', 'vwap'):
            out.append(dict(name=nm + '_' + pre, lo=st[nm], hi=st[nm], band=False, end=-1, src=0))

    def add_hvn(a, b, name, src):
        tk, tv = S.ticks_over(a, b)
        if len(tk) < 1: return
        up = 0.0
        for i in range(a, b + 1): up += S.h[i] - S.l[i]
        up /= (b - a + 1)
        for lo, hi, pk, mass in hvn_clusters(tk, tv, S.tick, up, b - a + 1, p['HvnMassWeek'] if name == 'hvn_w' else p['HvnMassDay'], p):
            out.append(dict(name=name, lo=S.price(lo), hi=S.price(hi), band=True, end=b, src=src, mass=mass))

    y = d - 1
    while y >= 0 and (S.days[y][1] - S.days[y][0] + 1) < p['MinDayBars']: y -= 1
    if y >= 0:
        st = profile_points(S, S.days[y][0], S.days[y][1], p)
        if st: add_points(st, 'd')
    cnt, yy = 0, d - 1
    while yy >= 0 and cnt < p['HvnDays']:
        a, b = S.days[yy]
        if b - a + 1 >= p['MinDayBars']: add_hvn(a, b, 'hvn_d', d - yy); cnt += 1
        yy -= 1
    w = int(S.week_of[a0])
    if w >= 1:
        a, b = S.weeks[w - 1]
        if b - a + 1 >= p['MinWeekBars']:
            st = profile_points(S, a, b, p)
            if st: add_points(st, 'w')
            add_hvn(a, b, 'hvn_w', 1)
    a, b = S.weeks[w][0], a0 - 1
    if b - a + 1 >= p['MinWeekBars']: add_hvn(a, b, 'hvn_w', 0)
    return out


# ====================================================================== 3. điểm quay đầu + gom cụm (StrongZones.Pivots / Cluster)
def pivots(S, p=P):
    """Trả list (i, conf, kind, price); kind +1 = đỉnh, −1 = đáy."""
    res = []
    n, k, m = S.n, p['K'], p['M']
    h, l = S.h, S.l
    for i in range(m, n - 1):
        u = S.u(i)
        if not np.isfinite(u): continue
        if i + k >= n: continue
        e = min(n - 1, i + m)
        if all(h[i] > h[q] for q in range(i - k, i)) and all(h[i] >= h[q] for q in range(i + 1, i + k + 1)) \
                and h[i] - min(l[i - m:i + 1]) >= p['R'] * u:
            for q in range(i + 1, e + 1):
                if h[q] > h[i]: break
                if h[i] - l[q] >= p['R'] * u: res.append((i, max(i + k, q), 1, float(h[i]))); break
        if all(l[i] < l[q] for q in range(i - k, i)) and all(l[i] <= l[q] for q in range(i + 1, i + k + 1)) \
                and max(h[i - m:i + 1]) - l[i] >= p['R'] * u:
            for q in range(i + 1, e + 1):
                if l[q] < l[i]: break
                if h[q] - l[i] >= p['R'] * u: res.append((i, max(i + k, q), -1, float(l[i]))); break
    return res


def cluster(prices, wc):
    """prices tăng dần. Lặp: cửa sổ [p, p + wc] chứa nhiều điểm nhất (hoà ⇒ neo thấp hơn) → tách ra. Trả list nhóm chỉ số."""
    alive = list(range(len(prices))); res = []
    while alive:
        best_a, best_c, z = 0, -1, 0
        for a in range(len(alive)):
            lim = prices[alive[a]] + wc + 1e-9
            if z < a: z = a
            while z < len(alive) and prices[alive[z]] <= lim: z += 1
            if z - a > best_c: best_c, best_a = z - a, a
        res.append(alive[best_a:best_a + best_c])
        del alive[best_a:best_a + best_c]
    return res


# ====================================================================== 4. cấu trúc tại j = n − 2 (tính lại khi có nến M30 mới)
def structure(S, p=P, j=None, piv=None, levels=None, keep_all=False):
    """Cụm điểm quay đầu (≥ NMin) + thành phần VP chạm cụm. j mặc định = n − 2 (nến cuối là nến đang chạy).
    piv / levels: truyền sẵn để đo nhanh (kết quả không đổi). keep_all: chỉ dùng khi ĐO (giữ cả cụm không có VP)."""
    if j is None: j = S.n - 2
    jn = j + 1
    res = dict(j=j, u=float('nan'), clusters=[], levels=[])
    if j < 1: return res
    d = int(S.day_of[jn]); u = float(S.unit_day[d])
    res['u'] = u
    if not np.isfinite(u): return res
    if levels is None: levels = day_levels(S, d, p)
    res['levels'] = levels
    if piv is None: piv = pivots(S, p)
    lb_start = S.days[max(0, d - p['LB'])][0]
    act = [q for q in piv if q[1] <= j and q[0] >= lb_start]
    act.sort(key=lambda q: q[1]); act.sort(key=lambda q: q[3])      # ổn định: theo conf rồi theo giá
    if not act: return res
    for g in cluster([q[3] for q in act], p['WC'] * u):
        if len(g) < p['NMin']: continue
        pts = [act[ix] for ix in g]
        pmin = min(q[3] for q in pts); pmax = max(q[3] for q in pts)
        newest = max(q[0] for q in pts)
        hits = [L for L in levels if L['lo'] <= pmax + p['Tol'] * u and L['hi'] >= pmin - p['Tol'] * u]
        if not hits and not keep_all: continue                                    # S/R đứng một mình ⇒ không vẽ
        names = [nm for nm in THU_TU if any(L['name'] == nm for L in hits)]
        res['clusters'].append(dict(
            pmin=pmin, pmax=pmax, n=len(pts), nhigh=sum(1 for q in pts if q[2] > 0), newest=newest,
            names=names, band=any(L['band'] for L in hits),
            vp_lo=min([L['lo'] for L in hits] or [pmin]), vp_hi=max([L['hi'] for L in hits] or [pmax]),
            oldest=min(q[0] for q in pts),
            pts=sorted([(int(q[0]), q[3], int(q[2])) for q in pts])))      # (nến, giá, +1 đỉnh / −1 đáy) — để vẽ chấm
    return res


# ====================================================================== 5. biên vùng theo phía giá
def side_of(closes, lo, hi, j, back):
    for i in range(j, max(j - back, -1), -1):
        if closes[i] > hi: return 1
        if closes[i] < lo: return -1
    return 0


def bounds(cl, side, u, tick, p=P):
    """Mép XA = điểm quay đầu ngoài cùng của cụm (đỉnh cao nhất nếu kháng cự, đáy thấp nhất nếu hỗ trợ).
    Mép GẦN = mép xa hơn về phía giá trong hai vùng (cụm S/R, thành phần VP), kẹp bề rộng trong [WMin, HlWMax] × U."""
    wmin = math.ceil(p['WMin'] * u / tick - 1e-6) * tick
    wmax = math.floor(p['HlWMax'] * u / tick + 1e-6) * tick
    if side < 0:
        hi = cl['pmax']
        lo = min(cl['pmin'], cl['vp_lo'])
        lo = math.floor(lo / tick + 1e-6) * tick
        lo = max(lo, hi - wmax); lo = min(lo, hi - wmin)
    else:
        lo = cl['pmin']
        hi = max(cl['pmax'], cl['vp_hi'])
        hi = math.ceil(hi / tick - 1e-6) * tick
        hi = min(hi, lo + wmax); hi = max(hi, lo + wmin)
    return lo, hi


def label(z, p=P):
    head = 'Hỗ trợ' if z['side'] > 0 else 'Kháng cự'
    nm = list(z['names'])
    ten = ['HVN ngày + tuần'] if 'hvn_w' in nm and 'hvn_d' in nm else []      # hai hộp HVN gộp thành một cụm từ
    ten += [TEN[x] for x in nm if not (ten and x in ('hvn_w', 'hvn_d'))]
    k = p['HlMaxNames']
    more = ' +%d' % (len(ten) - k) if len(ten) > k else ''
    return '%s · %d lần · %s%s' % (head, z['n'], ' + '.join(ten[:k]), more)


# ====================================================================== 6. hiển thị (chạy lại mỗi khi giá đổi — rẻ)
def display(S, st, now, p=P):
    u = st['u']; out = []
    if not np.isfinite(u) or not np.isfinite(now): return out
    cand = []
    for cl in st['clusters']:
        if now > cl['pmax']: side = 1
        elif now < cl['pmin']: side = -1
        else: side = side_of(S.c, cl['pmin'], cl['pmax'], st['j'], p['SideLookback'])
        if side == 0: continue
        lo, hi = bounds(cl, side, u, S.tick, p)
        inside = lo <= now <= hi
        dist = 0.0 if inside else (now - hi if now > hi else lo - now)
        if dist > p['HlRadius'] * u: continue
        z = dict(lo=lo, hi=hi, side=side, inside=inside, dist=dist, n=cl['n'], nhigh=cl['nhigh'], names=list(cl['names']),
                 ncomp=len(cl['names']), band=cl['band'], newest=cl['newest'], oldest=cl['oldest'], pmin=cl['pmin'], pmax=cl['pmax'],
                 pts=cl['pts'])
        z['label'] = label(z, p)
        cand.append(z)
    # vùng chồng / sát nhau (< Sep × U): giữ vùng mạnh hơn
    cand.sort(key=lambda z: (0 if z['band'] else 1, -z['ncomp'], -z['n'], -z['newest'], z['lo']))
    kept = []
    for z in cand:
        if all(max(z['lo'], k['lo']) - min(z['hi'], k['hi']) >= p['HlSep'] * u for k in kept): kept.append(z)
    out = [z for z in kept if z['inside']]
    for sd in (1, -1):
        out += sorted([z for z in kept if not z['inside'] and z['side'] == sd], key=lambda z: (z['dist'], z['lo']))[:p['HlMaxSide']]
    out.sort(key=lambda z: z['lo'])
    return out


def compute(t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks=2, now=None, p=P):
    S = Series(t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks, p)
    st = structure(S, p)
    if now is None: now = float(S.c[-1]) if S.n else float('nan')
    return dict(j=st['j'], u=st['u'], now=now, levels=st['levels'], clusters=st['clusters'], zones=display(S, st, now, p))


def canonical_start(t, days=35):
    """StrongZones.CanonicalStart: nến đầu có t ≥ t_cuối − days ngày."""
    t = np.asarray(t, np.int64)
    return int(np.searchsorted(t, t[-1] - days * 86400, side='left')) if len(t) else 0
