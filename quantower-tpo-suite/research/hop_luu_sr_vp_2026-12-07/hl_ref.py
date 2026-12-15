#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hl_ref.py — BẢN THAM CHIẾU (nguồn sự thật) của lớp "Vùng hợp lưu" trong SessionZones. Fable 2026-12-07, LẦN 3. Thuật toán: SPEC.md §0.
ĐI TỪ VOLUME PROFILE: thành phần VP của các tuần / phiên ĐÃ ĐÓNG trong cửa sổ 30 ngày → tìm cụm điểm quay đầu M30 (cả cửa sổ) chạm nó
  → có cụm: vùng hợp lưu, thu hẹp theo cụm · hộp HVN đẹp chưa có cụm, giá đã rời đi và chưa quay lại: hộp HVN chờ · còn lại: không vẽ.

Chỉ nhận MẢNG THUẦN (không đọc file, không pandas):
    compute(t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks=2, now=None, p=P) -> dict
      t        : giây UTC của nến M30 (tăng dần), đã cắt về cửa sổ chuẩn 30 ngày bằng canonical_start (= StrongZones.CanonicalStart)
      o,h,l,c  : giá thật
      lv_*     : khối lượng theo giá của từng nến M30: lv_i = chỉ số nến (tăng dần), lv_tick = round(giá / tick), lv_vol
      now      : giá hiện tại (mặc định = giá đóng nến cuối, nến cuối coi là nến ĐANG CHẠY)
Series, value_area_idx, hvn_clusters, profile_points, pivots, cluster, side_of, bounds là bản dịch 1:1 của code C# đã có
(SzSeries, StrongZones.ValueAreaIdx / HvnClusters / ProfileStats / Pivots / Cluster / SideOf, Confluence.Bounds).
MỚI ở lần 3: day_levels, fresh_state, structure, comp_text, label_fresh, display.
"""
import math
import datetime as _dt
import numpy as np

P = dict(
    # ---- có sẵn trong StrongZoneParams (giữ nguyên giá trị) ----
    K=2, M=6, R=1.0, WC=0.30, Tol=0.10, WMin=0.20,
    HvnSmooth=0.05, HvnBody=0.80, HvnWidth=0.45, HvnWidenFloor=0.50, HvnWidenClimb=0.05,
    HvnAround=3.0, HvnContrast=2.0, HvnBars=4.5, HvnMassDay=0.12, HvnMassWeek=0.08, HvnMinWidth=0.20,
    HvnMaxPerProfile=2, HvnMaxStep=6.0, HvnMaxCap=4, HvnFloor=0.10,
    MinDayBars=20, UnitDays=5, MinWeekBars=60, GapMinutes=75, WeekGapHours=30, SideLookback=400, VaFrac=0.70,
    # ---- lớp hợp lưu ----
    HistoryDays=30,   # LẦN 3: cửa sổ chuẩn = 30 ngày lịch trước nến đang chạy (trước là 35). MỌI nguồn vùng lấy trong cả cửa sổ này.
    NMin=4,           # LẦN 3: 3 → 4 lần va đập (nguồn điểm tăng từ 5 phiên lên cả cửa sổ; đo ở SPEC §0.6)
    HlWeeks=9,        # LẦN 3: số tuần ĐÃ ĐÓNG tối đa lấy profile tuần (9 = lấy hết; cửa sổ 30 ngày luôn cho đúng 3 tuần)
    HlDayHvn=1,       # LẦN 3: số phiên đã đóng gần nhất lấy HVN ngày (1 = chỉ hôm qua; trước là 5)
    HlDayWeek=1,      # 2026-12-15: thêm HVN ngày của MỌI phiên đã đóng trong tuần này (thứ 4 ⇒ thứ 3 + thứ 2); tuần cũ dùng HVN tuần
    HlAway=2.0,       # LẦN 3 — hộp HVN "chưa quay lại": sau khi profile chốt, giá từng cách MÉP hộp ≥ 2 U (= HvnAway đang có)
    HlFreshBoth=1,    # LẦN 3 — hộp "đẹp" = đạt CẢ HAI điều kiện của HvnClusters (Lon và Noi); 0 = đạt một trong hai là đủ
    HlWC=0.35,        # 2026-12-15: bề rộng gom điểm quay đầu của vùng hợp lưu (×U); WC 0,30 của vùng mạnh giữ nguyên
    HlWMax=0.30,      # bề rộng vùng tối đa (×U), tính từ mép xa
    HlSep=0.30,       # hai vùng cách nhau dưới bấy nhiêu (×U) ⇒ chỉ giữ vùng mạnh hơn
    HlMaxNames=3,     # nhãn: tối đa 3 cụm từ (mỗi kỳ một cụm từ), còn lại ghi "+n"
    VnOffsetHours=7,  # ngày ghi trong nhãn tuần = ngày (giờ VN) của nến đầu tuần đó
)
# ĐÃ BỎ ở lần 3: LB (5 phiên), HvnDays (5 phiên), HlRadius (4 U), HlMaxSide (2 vùng mỗi phía).

LOAI = ['hvn', 'poc', 'vah', 'val', 'vwap']                       # thứ tự loại trong một kỳ
CHU = dict(hvn='HVN', poc='POC', vah='VAH', val='VAL', vwap='VWAP')


def ky_of(name):
    """'hvn_w2' → ('hvn', 'w2'); 'poc_d1' → ('poc', 'd1')."""
    q = name.split('_'); return q[0], q[1]


def thu_tu_key(name):
    """Thứ tự cố định của thành phần: theo KỲ (w0 = tuần này, w1 = tuần trước, w2, w3, …, rồi d1 = hôm qua, d2, …), trong kỳ theo LOAI."""
    loai, ky = ky_of(name)
    return (0 if ky[0] == 'w' else 1, int(ky[1:]), LOAI.index(loai))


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
    """StrongZones.HvnClusters (không lấy vùng đệm). Trả list (lo_tick, hi_tick, peak_tick, mass, lon, noi)
    — lon / noi = HvnCluster.Lon / .Noi của C# (qua nhờ tỉ trọng khối lượng / qua nhờ nổi bật tại chỗ)."""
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
        out.append((t0 + lo, t0 + hi, t0 + ib, vIn / tot, lon, noi))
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


def vn_date(S, i, p=P):
    g = _dt.datetime.utcfromtimestamp(int(S.t[i]) + p['VnOffsetHours'] * 3600)
    return '%02d/%02d' % (g.day, g.month)


def day_levels(S, d, p=P, cache=None):
    """BƯỚC 1 — thành phần VP của phiên d (cố định suốt phiên): chỉ từ phiên / tuần ĐÃ ĐÓNG trước d, nằm TRỌN trong cửa sổ.
    Trả (levels, ky_ten): levels = list dict(name, lo, hi, band [, end, mass, lon, noi]); ky_ten = {kỳ: chữ ghi trong nhãn}.
      tuần đã đóng k = 1 (tuần trước), 2, 3, … : hvn_wk (dải), poc_wk / vah_wk / val_wk / vwap_wk (đường)
      tuần này tới hết hôm qua                 : hvn_w0 (dải)
      k phiên đã đóng gần nhất (k ≤ HlDayHvn, và mọi phiên đã đóng của tuần này nếu HlDayWeek) : hvn_dk (dải); riêng d1 = hôm qua có thêm poc_d1 / vah_d1 / val_d1 / vwap_d1 (đường)
    Tuần đầu của cửa sổ (Weeks[0]) và phiên đầu của cửa sổ (Days[0]) có thể bị cắt ⇒ KHÔNG BAO GIỜ dựng profile từ chúng.
    end = nến cuối của profile nguồn (chỉ số trong cửa sổ). cache: chỉ để ĐO nhanh — kết quả không đổi."""
    out = []; ky_ten = {}
    a0 = S.days[d][0]

    def memo(kind, a, b, fn):
        if cache is None: return fn()
        key = (kind, int(S.t[a]), int(S.t[b]))
        if key not in cache: cache[key] = fn()
        return cache[key]

    def add_points(a, b, ky):
        st = memo('pt', a, b, lambda: profile_points(S, a, b, p))
        if not st: return
        for nm in ('poc', 'vah', 'val', 'vwap'):
            out.append(dict(name=nm + '_' + ky, lo=st[nm], hi=st[nm], band=False))

    def add_hvn(a, b, ky, mass):
        def fn():
            tk, tv = S.ticks_over(a, b)
            if len(tk) < 1: return []
            up = 0.0
            for i in range(a, b + 1): up += S.h[i] - S.l[i]
            up /= (b - a + 1)
            return [(S.price(lo), S.price(hi), ms, bool(lon), bool(noi)) for lo, hi, pk, ms, lon, noi in hvn_clusters(tk, tv, S.tick, up, b - a + 1, mass, p)]
        for lo, hi, ms, lon, noi in memo('hvn', a, b, fn):
            out.append(dict(name='hvn_' + ky, lo=lo, hi=hi, band=True, end=b, mass=ms, lon=lon, noi=noi))

    # --- tuần
    w = int(S.week_of[a0])
    ky_ten['w0'] = 'tuần này'
    a, b = S.weeks[w][0], a0 - 1
    if w >= 1 and b - a + 1 >= p['MinWeekBars']: add_hvn(a, b, 'w0', p['HvnMassWeek'])
    for k in range(1, p['HlWeeks'] + 1):
        wk = w - k
        if wk < 1: break                                   # Weeks[0] = tuần đầu cửa sổ ⇒ bỏ
        a, b = S.weeks[wk]
        ky = 'w%d' % k
        ky_ten[ky] = 'tuần trước' if k == 1 else 'tuần ' + vn_date(S, a, p)
        if b - a + 1 < p['MinWeekBars']: continue
        add_points(a, b, ky)
        add_hvn(a, b, ky, p['HvnMassWeek'])
    # --- ngày
    k, y = 0, d - 1
    while y >= 1:                                          # Days[0] = phiên đầu cửa sổ ⇒ bỏ
        a, b = S.days[y]
        inwk = bool(p['HlDayWeek']) and int(S.week_of[a]) == w   # 2026-12-15: mọi phiên đã đóng của TUẦN NÀY đều lấy HVN ngày
        if k >= max(1, p['HlDayHvn']) and not inwk: break
        if b - a + 1 >= p['MinDayBars']:
            k += 1; ky = 'd%d' % k
            ky_ten[ky] = 'hôm qua' if k == 1 else 'ngày ' + vn_date(S, a, p)
            if k == 1: add_points(a, b, ky)
            if k <= p['HlDayHvn'] or inwk: add_hvn(a, b, ky, p['HvnMassDay'])
        y -= 1
    ky_ten.setdefault('d1', 'hôm qua')
    return out, ky_ten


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
def touches(L, pmin, pmax, u, p=P):
    return L['lo'] <= pmax + p['Tol'] * u and L['hi'] >= pmin - p['Tol'] * u


def fresh_state(S, L, j, u, a0, p=P):
    """Hộp HVN L tại nến đã đóng j. Trả None | dict(state, dir, away, touch).
    Quét nến đã đóng i = L.end + 1 … j:
      1) 'rời đi' = nến ĐẦU TIÊN có High − L.hi ≥ HlAway × U (dir = +1, giá rời lên) hoặc L.lo − Low ≥ HlAway × U (dir = −1);
         một nến thoả cả hai ⇒ lấy +1. Chưa có nến nào ⇒ None.
      2) 'quay lại' = nến ĐẦU TIÊN sau nến rời đi có High ≥ L.lo và Low ≤ L.hi.
         chưa có            ⇒ state 'moi'  (chưa quay lại)
         có, chỉ số ≥ a0    ⇒ state 'lan1' (quay lại lần đầu, ngay trong phiên đang chạy) — vẫn vẽ tới hết phiên
         có, chỉ số < a0    ⇒ None (đã quay lại từ phiên trước ⇒ hết hiệu lực)
    U là U của phiên đang chạy (như HvnOk)."""
    aw = -1; dr = 0
    for i in range(L['end'] + 1, j + 1):
        if S.h[i] - L['hi'] >= p['HlAway'] * u: aw, dr = i, 1; break
        if L['lo'] - S.l[i] >= p['HlAway'] * u: aw, dr = i, -1; break
    if aw < 0: return None
    for i in range(aw + 1, j + 1):
        if S.h[i] >= L['lo'] and S.l[i] <= L['hi']:
            return dict(state='lan1', dir=dr, away=aw, touch=i) if i >= a0 else None
    return dict(state='moi', dir=dr, away=aw, touch=-1)


def structure(S, p=P, j=None, piv=None, levels=None, keep_all=False, cache=None):
    """ĐI TỪ VOLUME PROFILE (lần 3): bước 1 thành phần VP → bước 2 cụm điểm quay đầu (mọi điểm trong cửa sổ, ≥ NMin)
    → bước 3 mỗi thành phần VP tìm cụm chạm nó:
         có cụm chạm    ⇒ vùng HỢP LƯU, khoá theo CỤM (một cụm = một vùng, mang tên mọi thành phần chạm nó);
         hộp HVN đẹp không chạm cụm nào, giá đã rời đi và chưa quay lại ⇒ hộp HVN CHỜ (res['fresh']);
         còn lại ⇒ không vẽ.
    j mặc định = n − 2 (nến cuối là nến đang chạy). keep_all: chỉ dùng khi ĐO (giữ cả cụm không có VP)."""
    if j is None: j = S.n - 2
    jn = j + 1
    res = dict(j=j, u=float('nan'), clusters=[], fresh=[], levels=[], ky_ten={})
    if j < 1: return res
    d = int(S.day_of[jn]); u = float(S.unit_day[d])
    res['u'] = u
    if not np.isfinite(u): return res
    if levels is None: levels = day_levels(S, d, p, cache)
    levels, ky_ten = levels
    res['levels'] = levels; res['ky_ten'] = ky_ten
    if piv is None: piv = pivots(S, p)
    act = [q for q in piv if q[1] <= j]                                # LẦN 3: không còn lọc 5 phiên
    act.sort(key=lambda q: q[1]); act.sort(key=lambda q: q[3])      # ổn định: theo conf rồi theo giá
    cls = []
    if act:
        for g in cluster([q[3] for q in act], p['HlWC'] * u):
            if len(g) < p['NMin']: continue
            pts = [act[ix] for ix in g]
            cls.append(dict(pmin=min(q[3] for q in pts), pmax=max(q[3] for q in pts), pts=pts, hits=[]))
    # đi từ VP: từng thành phần → các cụm nó chạm
    for L in levels:
        hit = False
        for c in cls:
            if touches(L, c['pmin'], c['pmax'], u, p): c['hits'].append(L); hit = True
        if hit or not L['band']: continue
        if p['HlFreshBoth'] and not (L['lon'] and L['noi']): continue
        fs = fresh_state(S, L, j, u, S.days[d][0], p)
        if fs: res['fresh'].append(dict(name=L['name'], lo=L['lo'], hi=L['hi'], end=L['end'], mass=L['mass'], **fs))
    for c in cls:
        hits, pts = c['hits'], c['pts']
        # 2026-12-15: vùng hợp lưu BẮT BUỘC có HVN chạm cụm (vd HVN tuần + VWAP); "kháng cự + VAL" không HVN ⇒ không vẽ
        if not any(L['band'] for L in hits) and not keep_all: continue
        names = sorted({L['name'] for L in hits}, key=thu_tu_key)
        res['clusters'].append(dict(
            pmin=c['pmin'], pmax=c['pmax'], n=len(pts), nhigh=sum(1 for q in pts if q[2] > 0), newest=max(q[0] for q in pts),
            names=names, band=any(L['band'] for L in hits),
            vp_lo=min([L['lo'] for L in hits] or [c['pmin']]), vp_hi=max([L['hi'] for L in hits] or [c['pmax']]),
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


def comp_text(names, ky_ten, p=P):
    """Mỗi KỲ một cụm từ: các loại của kỳ đó nối bằng '/', rồi tới tên kỳ. Vd 'HVN/VAH tuần trước + POC tuần 16/11 + VAL hôm qua'.
    names đã sắp theo thu_tu_key ⇒ cụm từ ra theo thứ tự: tuần này, tuần trước, tuần cũ hơn…, hôm qua."""
    ph = []; cur = None
    for nm in names:
        loai, ky = ky_of(nm)
        if ky != cur: ph.append([ky, []]); cur = ky
        if CHU[loai] not in ph[-1][1]: ph[-1][1].append(CHU[loai])
    ten = ['/'.join(ls) + ' ' + ky_ten[ky] for ky, ls in ph]
    k = p['HlMaxNames']
    more = ' +%d' % (len(ten) - k) if len(ten) > k else ''
    return ' + '.join(ten[:k]) + more


def label(z, ky_ten, p=P):
    return '%s · %d lần · %s' % ('Hỗ trợ' if z['side'] > 0 else 'Kháng cự', z['n'], comp_text(z['names'], ky_ten, p))


def label_fresh(name, state, ky_ten):
    return 'HVN %s · %s' % (ky_ten[ky_of(name)[1]], 'chưa quay lại' if state == 'moi' else 'quay lại lần đầu')


# ====================================================================== 6. hiển thị (chạy lại mỗi khi giá đổi — rẻ)
def display(S, st, now, p=P):
    """LẦN 3: vẽ HẾT — không lọc bán kính, không trần số vùng mỗi phía. Chỉ bỏ vùng chồng / sát vùng mạnh hơn (< HlSep × U).
    Trả list vùng theo lo tăng dần; kind = 'hl' (vùng hợp lưu, đã thu hẹp theo cụm) | 'hvn' (hộp HVN chờ, nguyên bề rộng hộp)."""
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
        z = dict(kind='hl', lo=lo, hi=hi, side=side, inside=inside, dist=dist, n=cl['n'], nhigh=cl['nhigh'], names=list(cl['names']),
                 ncomp=len(cl['names']), band=cl['band'], newest=cl['newest'], oldest=cl['oldest'], pmin=cl['pmin'], pmax=cl['pmax'],
                 pts=cl['pts'], state='')
        z['label'] = label(z, st['ky_ten'], p)
        cand.append(z)
    cand.sort(key=lambda z: (0 if z['band'] else 1, -z['ncomp'], -z['n'], -z['newest'], z['lo']))
    far = lambda z, k: max(z['lo'], k['lo']) - min(z['hi'], k['hi']) >= p['HlSep'] * u
    for z in cand:
        if all(far(z, k) for k in out): out.append(z)
    # hộp HVN chờ: xét SAU vùng hợp lưu (vùng hợp lưu luôn thắng), theo thứ tự kỳ rồi lo
    for f in sorted(st.get('fresh', []), key=lambda f: (thu_tu_key(f['name']), f['lo'])):
        inside = f['lo'] <= now <= f['hi']
        side = 1 if now > f['hi'] else -1 if now < f['lo'] else f['dir']       # giá trong hộp ⇒ theo hướng đã rời đi
        state = 'lan1' if (inside or f['state'] == 'lan1') else 'moi'
        z = dict(kind='hvn', lo=f['lo'], hi=f['hi'], side=side, inside=inside, dist=0.0 if inside else (now - f['hi'] if now > f['hi'] else f['lo'] - now),
                 n=0, nhigh=0, names=[f['name']], ncomp=1, band=True, newest=f['end'], oldest=f['end'], pmin=f['lo'], pmax=f['hi'], pts=[],
                 state=state, label=label_fresh(f['name'], state, st['ky_ten']))
        if all(far(z, k) for k in out): out.append(z)
    out.sort(key=lambda z: z['lo'])
    return out


def compute(t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks=2, now=None, p=P, cache=None):
    S = Series(t, o, h, l, c, lv_i, lv_tick, lv_vol, tick, row_ticks, p)
    st = structure(S, p, cache=cache)
    if now is None: now = float(S.c[-1]) if S.n else float('nan')
    return dict(j=st['j'], u=st['u'], now=now, levels=st['levels'], ky_ten=st['ky_ten'], clusters=st['clusters'], fresh=st['fresh'], zones=display(S, st, now, p))


def canonical_start(t, days=None):
    """StrongZones.CanonicalStart: nến đầu có t ≥ t_cuối − days ngày (t_cuối = nến ĐANG CHẠY). Mặc định P['HistoryDays'] = 30."""
    if days is None: days = P['HistoryDays']
    t = np.asarray(t, np.int64)
    return int(np.searchsorted(t, t[-1] - days * 86400, side='left')) if len(t) else 0
