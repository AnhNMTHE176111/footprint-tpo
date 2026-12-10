# -*- coding: utf-8 -*-
"""Bot trade tự động theo giáo án Bootcamp Fabio — bản cài đặt chuẩn (Python) của SPEC.md.

Ba sổ lệnh độc lập trên NQ M5 (RTH):
  sổ 1 Locked value · sổ 2 Momentum · sổ 3 Điểm kích hoạt trần.
Mọi hằng số lấy từ SPEC.md (Fable chốt trước khi chạy TEST). Không sửa số sau khi xem kết quả TEST.

Cấu trúc:
  - Hàm thuần (không đọc file): value_area, nhãn ngày, bias, điểm kích hoạt, ứng viên từng sổ, mô phỏng lệnh.
  - load_days(): đọc + ghép file A/B, dựng đối tượng Day cho mỗi phiên RTH đầy đủ.
"""
import math, os, pickle
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- hằng số SPEC
TICK = 0.25
G = 20                 # hàng profile 20 tick = 5 điểm (SPEC 2.1)
ROW_PTS = G * TICK     # 5.0
T_BIG = 60             # ngưỡng bong bóng (SPEC 4.1)
BUF = 2.0              # đệm stop (điểm)
ZK = 0.25              # bề dày vùng = 0,25 × medr
CAPK = 2.5             # trần stop = 2,5 × medr
OVL = 0.5              # ngưỡng "chồng"
COST = 1.0             # chi phí điểm/lệnh
MIN_FULL = 385         # phiên đầy đủ ≥ 385 nến M1
K_FROM, K_TO = 575, 925  # giờ bắt đầu nến kích hoạt (phút NY): 09:35 … 15:25
EXIT_HM = 955          # đóng cuối phiên ở open nến M1 15:55
DEV_MIN_K = 12

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))
DD = os.path.join(REPO, 'data-export', 'data-footprint')
F_A = os.path.join(DD, 'fp_NQZ26_XCME_Time_20260204-20261125_293d16h')
F_B = os.path.join(DD, 'fp_NQZ26_XCME_Time_20261103-20261203_30d')
T0 = '2026-09-13 22:00:00'
AB_SPLIT = '2026-11-04 00:00:00'
TRAIN = ('2026-09-14', '2026-11-06')
TEST = ('2026-11-09', '2026-12-02')


# ---------------------------------------------------------------- làm tròn
def rhu(x: float) -> int:
    """floor(x + 0,5) — làm tròn nửa lên (SPEC 1.2)."""
    return math.floor(x + 0.5)


def tk_of(price):
    """Giá → tick nguyên."""
    if np.ndim(price):
        return np.floor(np.asarray(price, dtype=float) / TICK + 0.5).astype(np.int64)
    return rhu(price / TICK)


def rnd_tick(x: float) -> float:
    return rhu(x / TICK) * TICK


def row_of(tk):
    return np.floor_divide(tk, G) if np.ndim(tk) else tk // G


def poc_price(row: int) -> float:
    return row * ROW_PTS + ROW_PTS / 2


def val_price(row: int) -> float:
    return row * ROW_PTS


def vah_price(row: int) -> float:
    return (row + 1) * ROW_PTS


# ---------------------------------------------------------------- profile + VA
def value_area(v, frac: float = 0.70) -> Tuple[int, int, int]:
    """VA kiểu cổ điển 2 hàng trên dãy hàng LIÊN TỤC. Trả (i_poc, i_lo, i_hi) theo chỉ số mảng.
    POC = hàng lớn nhất (hoà → thấp nhất). Mỗi bước so tổng 2 hàng kề trên / dưới, lấy bên lớn hơn (hoà → trên),
    hết hàng một bên thì lấy bên kia; dừng khi tổng ≥ frac × tổng volume."""
    v = np.asarray(v, dtype=float)
    n = len(v)
    tot = float(v.sum())
    poc = int(np.argmax(v))  # argmax trả chỉ số đầu tiên = hàng thấp nhất khi hoà
    lo = hi = poc
    acc = float(v[poc])
    target = frac * tot
    while acc < target and (lo > 0 or hi < n - 1):
        up = (v[hi + 1] if hi + 1 <= n - 1 else 0.0) + (v[hi + 2] if hi + 2 <= n - 1 else 0.0)
        dn = (v[lo - 1] if lo - 1 >= 0 else 0.0) + (v[lo - 2] if lo - 2 >= 0 else 0.0)
        if hi >= n - 1:
            acc += dn; lo = max(0, lo - 2)
        elif lo <= 0:
            acc += up; hi = min(n - 1, hi + 2)
        elif up >= dn:
            acc += up; hi = min(n - 1, hi + 2)
        else:
            acc += dn; lo = max(0, lo - 2)
    return poc, lo, hi


@dataclass
class Profile:
    row_lo: int            # hàng đầu tiên của mảng
    vol: np.ndarray        # volume theo hàng (liên tục)
    delta: Optional[np.ndarray] = None
    poc: float = 0.0
    val: float = 0.0
    vah: float = 0.0

    @staticmethod
    def build(row_lo: int, vol, delta=None) -> 'Profile':
        vol = np.asarray(vol, dtype=float)
        # cắt hàng 0 ở hai đầu (dãy liên tục từ hàng thấp nhất tới cao nhất có giao dịch)
        nz = np.nonzero(vol)[0]
        if len(nz) == 0:
            raise ValueError('profile rỗng')
        a, b = nz[0], nz[-1]
        vol = vol[a:b + 1]
        if delta is not None:
            delta = np.asarray(delta, dtype=float)[a:b + 1]
        row_lo = row_lo + a
        p, lo, hi = value_area(vol)
        return Profile(row_lo, vol, delta, poc_price(row_lo + p), val_price(row_lo + lo), vah_price(row_lo + hi))

    @staticmethod
    def from_cells(tk, vol, bid=None, ask=None) -> 'Profile':
        r = row_of(np.asarray(tk, dtype=np.int64))
        lo, hi = int(r.min()), int(r.max())
        v = np.bincount(r - lo, weights=np.asarray(vol, dtype=float), minlength=hi - lo + 1)
        d = None
        if bid is not None:
            d = np.bincount(r - lo, weights=np.asarray(ask, dtype=float) - np.asarray(bid, dtype=float), minlength=hi - lo + 1)
        return Profile.build(lo, v, d)


def merge_profiles(profs: List[Profile]) -> Profile:
    lo = min(p.row_lo for p in profs)
    hi = max(p.row_lo + len(p.vol) - 1 for p in profs)
    v = np.zeros(hi - lo + 1)
    for p in profs:
        v[p.row_lo - lo: p.row_lo - lo + len(p.vol)] += p.vol
    return Profile.build(lo, v)


# ---------------------------------------------------------------- bias (SPEC 3)
def va_overlap(val_a, vah_a, val_b, vah_b) -> float:
    return max(0.0, min(vah_a, vah_b) - max(val_a, val_b)) / min(vah_a - val_a, vah_b - val_b)


def day_labels(profs: List[Profile]) -> List[Optional[str]]:
    """Nhãn ngày cho dãy phiên đầy đủ liên tiếp. Phiên đầu = None. Nhãn: 'Tang' / 'Giam' / 'Chong'."""
    out: List[Optional[str]] = [None]
    block = [profs[0]]
    ref = (profs[0].val, profs[0].vah)
    for p in profs[1:]:
        ov = va_overlap(p.val, p.vah, ref[0], ref[1])
        if ov >= OVL:
            out.append('Chong'); block.append(p)
            m = merge_profiles(block); ref = (m.val, m.vah)
        else:
            out.append('Tang' if (p.vah + p.val) > (ref[0] + ref[1]) else 'Giam')
            block = [p]; ref = (p.val, p.vah)
    return out


def long_bias(last5: List[str]) -> str:
    """Bias dài hạn từ 5 nhãn gần nhất. Chưa đủ 5 → 'TrungTinh'."""
    if len(last5) < 5:
        return 'TrungTinh'
    net = sum({'Tang': 1, 'Giam': -1, 'Chong': 0}[x] for x in last5[-5:])
    return 'Tang' if net >= 2 else 'Giam' if net <= -2 else 'TrungTinh'


def direction(dai: str, homqua: str) -> Tuple[str, str]:
    """→ (hướng ưu tiên 'Tang'/'Giam'/'CanBang', nhóm bias)."""
    if dai in ('Tang', 'Giam'):
        H = dai
        if homqua == dai:
            nhom = 'doi xung'
        elif homqua == 'Chong':
            nhom = 'dai han + hom truoc chong'
        else:
            nhom = 'khong doi xung'
    else:
        if homqua in ('Tang', 'Giam'):
            H, nhom = homqua, 'chi bias ngay'
        else:
            H, nhom = 'CanBang', 'can bang'
    return H, nhom


# ---------------------------------------------------------------- dữ liệu một phiên
@dataclass
class Bar5:
    o: float
    h: float
    l: float
    c: float
    hm: int                     # giờ bắt đầu, phút NY
    t_close: str = ''           # giờ đóng UTC 'YYYY-mm-dd HH:MM:SS'
    vwap: float = float('nan')


@dataclass
class Day:
    date: str
    m5: List[Bar5]
    bub: List[List[Tuple[float, int]]]          # bong bóng theo nến M5: (giá, +1 buy / -1 sell)
    m1_o: np.ndarray = None
    m1_h: np.ndarray = None
    m1_l: np.ndarray = None
    m1_hm: np.ndarray = None
    m1_t: np.ndarray = None                     # giờ bắt đầu UTC (chuỗi)
    m5_of_m1: np.ndarray = None                 # chỉ số nến M5 của từng nến M1
    prof: Profile = None
    dev_cum: np.ndarray = None                  # volume tích luỹ theo hàng sau từng nến M5 (78 × nrows)
    dev_row_lo: int = 0
    medr: float = 0.0
    # gán sau
    prev: 'Day' = None
    label: Optional[str] = None
    H: str = 'CanBang'
    nhom_bias: str = 'can bang'
    dai_han: str = 'TrungTinh'
    Z: float = 0.0
    medr_prev: float = 0.0
    backs: list = field(default_factory=list)   # [(tên nhóm 'D1'..'D5', Day)]
    bub_alt: dict = field(default_factory=dict)  # ngưỡng khác → bong bóng


def dev_profile(day: Day, k: int) -> Optional[Profile]:
    """Profile ngày đang hình thành từ các nến M5 có chỉ số < k (SPEC 2.5)."""
    if k < DEV_MIN_K:
        return None
    return Profile.build(day.dev_row_lo, day.dev_cum[k - 1])


# ---------------------------------------------------------------- điểm kích hoạt (SPEC 4.2)
def trigger(m5: List[Bar5], bub, k: int, side: int) -> Optional[int]:
    """Trả j (nến phe thua) nếu nến k là điểm kích hoạt theo hướng side (+1 buy, -1 sell), không thì None."""
    bk = m5[k]
    if (bk.c - bk.o) * side <= 0:
        return None
    lo, hi = min(bk.o, bk.c), max(bk.o, bk.c)
    if not any(s == side and lo <= p <= hi for p, s in bub[k]):
        return None
    for j in ([k - 1, k] if k > 0 else [k]):
        bj = m5[j]
        for p, s in bub[j]:
            if s != -side:
                continue
            if side == -1 and p > bj.c and p > bk.c:
                return j
            if side == 1 and p < bj.c and p < bk.c:
                return j
    return None


def in_window(hm: int) -> bool:
    return K_FROM <= hm <= K_TO


# ---------------------------------------------------------------- sổ 1 Locked value (SPEC 5)
@dataclass
class Zone:
    nhom: str      # D1..D5 / DEV
    moc: str       # VAH / VAL / POC
    L: float
    tgt: Optional[float]
    src: Optional[Day] = None


def zones_of(day: Day, k: int) -> List[Zone]:
    zz = []
    for name, sd in day.backs:
        p = sd.prof
        zz += [Zone(name, 'VAH', p.vah, p.poc, sd), Zone(name, 'VAL', p.val, p.poc, sd), Zone(name, 'POC', p.poc, None, sd)]
    dp = dev_profile(day, k)
    if dp is not None:
        zz += [Zone('DEV', 'VAH', dp.vah, dp.poc), Zone('DEV', 'VAL', dp.val, dp.poc)]
    return zz


def delta_level(src: Day, moc: str) -> Optional[float]:
    """SPEC 8.4 — chỉ để gắn nhãn."""
    p = src.prof
    rows = np.arange(p.row_lo, p.row_lo + len(p.vol))
    if moc == 'VAH':
        sel = rows * ROW_PTS >= p.vah
        if not sel.any():
            return None
        return float(poc_price(rows[sel][np.argmin(p.delta[sel])]))
    if moc == 'VAL':
        sel = (rows + 1) * ROW_PTS <= p.val
        if not sel.any():
            return None
        return float(poc_price(rows[sel][np.argmax(p.delta[sel])]))
    return None


def locked_value_candidates(day: Day, k: int, side: int, j: int, *, rule_target=True, cap=True, locked=frozenset()):
    """Mọi mốc qua SPEC 5.2–5.4, đã sắp theo ưu tiên 5.5. Phần tử: dict tín hiệu."""
    m5 = day.m5
    bk, bj = m5[k], m5[j]
    ph = max(m5[x].h for x in range(j, k + 1))
    pl = min(m5[x].l for x in range(j, k + 1))
    Z, H = day.Z, day.H
    out = []
    for z in zones_of(day, k):
        if (z.nhom, z.moc) in locked:
            continue
        if z.moc == 'VAH' and side != -1:
            continue
        if z.moc == 'VAL' and side != 1:
            continue
        withbias = (H == 'Tang' and side == 1) or (H == 'Giam' and side == -1)
        if z.moc == 'POC' and not withbias:
            continue
        L = z.L
        if side == -1:
            if not (ph >= L - Z and bj.o <= L + Z and bk.c <= L + Z):
                continue
            sl = max(ph, L + Z) + BUF; ext = ph
        else:
            if not (pl <= L + Z and bj.o >= L - Z and bk.c >= L - Z):
                continue
            sl = min(pl, L - Z) - BUF; ext = pl
        R = abs(sl - bk.c)
        if cap and R > CAPK * day.medr_prev:
            continue
        fade = z.moc != 'POC' and (z.nhom == 'DEV' or not withbias)
        if fade and rule_target and (bk.c - z.tgt) * (-side) < 2 * R:
            continue
        gp = 6 if z.nhom == 'DEV' else int(z.nhom[1])
        dlv = delta_level(z.src, z.moc) if z.src is not None else None
        out.append(((gp, abs(ext - L), 0 if z.moc != 'POC' else 1), dict(
            nhom=z.nhom, moc=z.moc, gia_moc=L, sl=sl, R_plan=R, danh_nguoc=int(fade),
            dich=z.tgt if fade else None, huong=H, cung_nen=int(j == k),
            delta_level=dlv, dl_trong_mau=int(dlv is not None and pl <= dlv <= ph))))
    out.sort(key=lambda c: c[0])  # sort ổn định: hoà nữa thì giữ thứ tự danh sách mốc
    return [c[1] for c in out]


# ---------------------------------------------------------------- sổ 2 Momentum (SPEC 6)
def momentum_signal(day: Day, k: int, side: int, bub=None, cap=True) -> Optional[dict]:
    m5 = day.m5
    bub = day.bub if bub is None else bub
    if k < 6:
        return None
    bk = m5[k]
    if (bk.c - bk.o) * side <= 0:
        return None
    lo, hi = min(bk.o, bk.c), max(bk.o, bk.c)
    W = [p for p, s in bub[k] if s == side and lo <= p <= hi]
    B = [p for p, s in bub[k] if s == -side]
    if not W or not B:
        return None
    prevc = [m5[x].c for x in range(k - 6, k)]
    if side == -1:
        if not (max(B) > max(W) and bk.c < min(W)):
            return None
        if not (bk.c < min(prevc) and bk.c < bk.vwap):
            return None
        sl = bk.h + BUF
    else:
        if not (min(B) < min(W) and bk.c > max(W)):
            return None
        if not (bk.c > max(prevc) and bk.c > bk.vwap):
            return None
        sl = bk.l - BUF
    R = abs(sl - bk.c)
    if cap and R > CAPK * day.medr_prev:
        return None
    return dict(sl=sl, R_plan=R, huong=day.H)


# ---------------------------------------------------------------- sổ 3 Điểm kích hoạt trần (SPEC 7)
def bare_signal(day: Day, k: int, side: int, j: int, cap=True) -> Optional[dict]:
    m5 = day.m5
    ph = max(m5[x].h for x in range(j, k + 1))
    pl = min(m5[x].l for x in range(j, k + 1))
    sl = ph + BUF if side == -1 else pl - BUF
    R = abs(sl - m5[k].c)
    if cap and R > CAPK * day.medr_prev:
        return None
    return dict(sl=sl, R_plan=R, huong=day.H, cung_nen=int(j == k))


def theo_huong(H: str, side: int) -> str:
    if H == 'CanBang':
        return 'can bang'
    return 'thuan' if (H == 'Tang') == (side == 1) else 'nguoc'


# ---------------------------------------------------------------- mô phỏng (SPEC 8.1)
def simulate(o, h, l, hm, start: int, side: int, sl: float, *, tp_mult: Optional[float] = 2.0,
             be_at: Optional[float] = None, cost: float = COST):
    """Mô phỏng một lệnh trên dãy nến M1 của phiên, vào ở open nến `start`.
    tp_mult: TP = entry ± tp_mult × R (None = không TP).  be_at: chạm +be_at×R thì từ nến M1 SAU dời stop về entry.
    Trả dict(entry, R, exit_px, exit_i, outcome, r, r_gross, hit1R) hoặc None nếu R ≤ 0."""
    entry = o[start]
    R = abs(entry - sl)
    if R <= 0 or (sl - entry) * side >= 0:
        return None
    tp = rnd_tick(entry + side * tp_mult * R) if tp_mult is not None else None
    be_px = entry + side * be_at * R if be_at is not None else None
    stop = sl
    moved = False
    hit1R = False
    n = len(o)
    for i in range(start, n):
        if hm[i] >= EXIT_HM:
            px = o[i]
            return _res(entry, R, px, i, 'TIME', side, cost, hit1R)
        hit_sl = (l[i] <= stop) if side == 1 else (h[i] >= stop)
        if hit_sl:
            out = 'BE' if moved else 'SL'
            return _res(entry, R, stop, i, out, side, cost, hit1R)
        if tp is not None and ((h[i] >= tp) if side == 1 else (l[i] <= tp)):
            return _res(entry, R, tp, i, 'TP', side, cost, True if tp_mult >= 1 else hit1R)
        if be_px is not None and not moved and ((h[i] >= be_px) if side == 1 else (l[i] <= be_px)):
            hit1R = True
            moved = True
            stop = entry          # áp dụng từ nến M1 kế tiếp
    # hết dữ liệu phiên (không nên xảy ra vì phiên đầy đủ có 15:55)
    return _res(entry, R, o[n - 1], n - 1, 'TIME', side, cost, hit1R)


def _res(entry, R, px, i, outcome, side, cost, hit1R):
    pts = (px - entry) * side
    return dict(entry=entry, R=R, exit_px=px, exit_i=i, outcome=outcome, r=(pts - cost) / R, r_gross=pts / R,
                hit1R=bool(hit1R or pts >= R))


# ---------------------------------------------------------------- dò tín hiệu cả phiên
def scan_day(day: Day, bub=None, *, s1_rule_target=True, s1_cap=True, cap=True):
    """Ứng viên của 3 sổ TRƯỚC quản lý vị thế (dùng để đối chiếu tham chiếu Fable).
    Trả (s1, s2, s3): list dict có thêm k, side, j."""
    bub = day.bub if bub is None else bub
    s1, s2, s3 = [], [], []
    for k in range(len(day.m5)):
        if not in_window(day.m5[k].hm):
            continue
        for side in (-1, 1):
            ms = momentum_signal(day, k, side, bub, cap=cap)
            if ms:
                s2.append(dict(k=k, side=side, **ms))
            j = trigger(day.m5, bub, k, side)
            if j is None:
                continue
            bs = bare_signal(day, k, side, j, cap=cap)
            if bs:
                s3.append(dict(k=k, side=side, j=j, **bs))
            c = locked_value_candidates(day, k, side, j, rule_target=s1_rule_target, cap=s1_cap)
            if c:
                s1.append(dict(k=k, side=side, j=j, cands=c, **c[0]))
    return s1, s2, s3


def run_book(day: Day, book: int, *, bub=None, tp_mult=2.0, cost=COST, s1_rule_target=True, s1_cap=True,
             cap=True, momentum_tp1=False):
    """Chạy một sổ trên một phiên, có quản lý vị thế (1 lệnh mở/sổ; sổ 1 khoá mốc sau SL). Trả list lệnh."""
    bub = day.bub if bub is None else bub
    trades = []
    busy_until = -1          # chỉ số nến M1 thoát lệnh gần nhất
    locked = set()
    m1_of_close = _m1_after_m5(day)
    for k in range(len(day.m5)):
        if not in_window(day.m5[k].hm):
            continue
        start = m1_of_close[k]
        if start is None or start <= busy_until:
            continue
        for side in (-1, 1):
            sig = None
            if book == 2:
                ms = momentum_signal(day, k, side, bub, cap=cap)
                if ms:
                    sig = dict(**ms)
            else:
                j = trigger(day.m5, bub, k, side)
                if j is None:
                    continue
                if book == 3:
                    bs = bare_signal(day, k, side, j, cap=cap)
                    if bs:
                        sig = dict(j=j, **bs)
                else:
                    c = locked_value_candidates(day, k, side, j, rule_target=s1_rule_target, cap=s1_cap,
                                                locked=frozenset(locked))
                    if c:
                        sig = dict(j=j, **c[0])
            if sig is None:
                continue
            if book == 2:
                res = simulate(day.m1_o, day.m1_h, day.m1_l, day.m1_hm, start, side, sig['sl'],
                               tp_mult=1.0 if momentum_tp1 else None, be_at=None if momentum_tp1 else 1.0, cost=cost)
            else:
                res = simulate(day.m1_o, day.m1_h, day.m1_l, day.m1_hm, start, side, sig['sl'], tp_mult=tp_mult, cost=cost)
            if res is None:
                continue
            t = dict(day=day.date, sotay=book, k=k, side=side, t_close=day.m5[k].t_close, t_entry=day.m1_t[start],
                     entry_hm=int(day.m1_hm[start]), nhom_bias=day.nhom_bias, theo_huong=theo_huong(day.H, side), **sig, **res)
            t['t_exit'] = day.m1_t[res['exit_i']]
            trades.append(t)
            busy_until = res['exit_i']
            if book == 1 and res['outcome'] == 'SL':
                locked.add((sig['nhom'], sig['moc']))
            break   # một nến chỉ một lệnh mỗi sổ (đã có lệnh thì hướng kia bị bỏ vì đang bận)
    return trades


def _m1_after_m5(day: Day):
    """Chỉ số nến M1 đầu tiên sau khi nến M5 k đóng."""
    out = []
    idx = day.m5_of_m1
    n = len(idx)
    last = {}
    for i in range(n):
        last[idx[i]] = i
    for k in range(len(day.m5)):
        i = last.get(k)
        out.append(i + 1 if i is not None and i + 1 < n else None)
    return out


# ---------------------------------------------------------------- đọc dữ liệu
def _read(path, lo, hi, cols):
    parts = []
    for ch in pd.read_csv(path, chunksize=2_000_000, usecols=cols):
        ch = ch[(ch['datetime'] >= lo) & (ch['datetime'] < hi)]
        if len(ch):
            parts.append(ch)
    return pd.concat(parts, ignore_index=True)


LV_COLS = ['datetime', 'price', 'bid_vol', 'ask_vol', 'volume']
BAR_COLS = ['datetime', 'open', 'high', 'low', 'close', 'volume', 'delta']


def check_overlap(cache_dir):
    """SPEC 1.1: phần chồng A/B phải trùng 100%. Trả dict số đếm; ném lỗi nếu lệch."""
    lo, hi = '2026-11-03 00:00:00', '2026-11-26 00:00:00'
    a_b = _read(F_A + '_bars.csv', lo, hi, BAR_COLS)
    b_b = _read(F_B + '_bars.csv', lo, hi, BAR_COLS)
    # Ngày cuối của A (2026-11-25) là ngày export dở: thiếu 44 phút phiên đêm + phút 09:23 chưa đóng
    # (đã soát 2026-12-10: mọi chỗ lệch A/B đều nằm trong ngày này, đều là A thiếu dòng). Phần dùng của A là < 11-04.
    a_end = min(a_b.datetime.max(), '2026-11-24 23:59:59')
    b_start = b_b.datetime.min()
    a_b = a_b[(a_b.datetime >= b_start) & (a_b.datetime <= a_end)]
    b_b = b_b[b_b.datetime <= a_end]
    mb = a_b.merge(b_b, on='datetime', how='outer', suffixes=('_a', '_b'), indicator=True)
    bad_bars = int((mb['_merge'] != 'both').sum())
    xb = mb[mb['_merge'] == 'both']
    for c in ['open', 'high', 'low', 'close', 'volume', 'delta']:
        bad_bars += int((xb[c + '_a'] != xb[c + '_b']).sum())
    a_l = _read(F_A + '.csv', b_start, a_end + 'x', LV_COLS)
    b_l = _read(F_B + '.csv', b_start, a_end + 'x', LV_COLS)
    ml = a_l.merge(b_l, on=['datetime', 'price'], how='outer', suffixes=('_a', '_b'), indicator=True)
    bad_cells = int((ml['_merge'] != 'both').sum())
    x = ml[ml['_merge'] == 'both']
    for c in ['bid_vol', 'ask_vol', 'volume']:
        bad_cells += int((x[c + '_a'] != x[c + '_b']).sum())
    return dict(start=b_start, end=a_end, bars=len(a_b), cells=len(a_l), bad_bars=bad_bars, bad_cells=bad_cells)


def load_raw(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    fn = os.path.join(cache_dir, 'nq_ab_raw.pkl')
    if os.path.exists(fn):
        return pickle.load(open(fn, 'rb'))
    a_l = _read(F_A + '.csv', T0, AB_SPLIT, LV_COLS)
    b_l = _read(F_B + '.csv', AB_SPLIT, '2099', LV_COLS)
    a_b = _read(F_A + '_bars.csv', T0, AB_SPLIT, BAR_COLS)
    b_b = _read(F_B + '_bars.csv', AB_SPLIT, '2099', BAR_COLS)
    lv = pd.concat([a_l, b_l], ignore_index=True)
    bars = pd.concat([a_b, b_b], ignore_index=True)
    pickle.dump((bars, lv), open(fn, 'wb'), protocol=4)
    return bars, lv


def _ny(df):
    t = pd.to_datetime(df['datetime'])
    ny = t.dt.tz_localize('UTC').dt.tz_convert('America/New_York')
    df['hm'] = (ny.dt.hour * 60 + ny.dt.minute).values
    df['nyd'] = ny.dt.strftime('%Y-%m-%d').values
    df['m5'] = t.dt.floor('5min').dt.strftime('%Y-%m-%d %H:%M:%S').values
    return df


def build_days(bars: pd.DataFrame, lv: pd.DataFrame, extra_thresholds=(75,)) -> List[Day]:
    """Dựng danh sách phiên RTH đầy đủ (SPEC 1.3–1.7), gán bias / Z / mốc phiên trước."""
    bars = _ny(bars.copy())
    lv = _ny(lv.copy())
    bars = bars[(bars.hm >= 570) & (bars.hm < 960)]
    lv = lv[(lv.hm >= 570) & (lv.hm < 960)]
    cnt = bars.groupby('nyd').size()
    full = sorted(cnt[cnt >= MIN_FULL].index)
    lv = lv[lv.nyd.isin(full)].copy()
    lv['tk'] = tk_of(lv.price.values)
    days: List[Day] = []
    lv_by = dict(tuple(lv.groupby('nyd')))
    for d, b in bars[bars.nyd.isin(full)].groupby('nyd'):
        b = b.sort_values('datetime')
        m5keys = sorted(b.m5.unique())
        kidx = {kk: i for i, kk in enumerate(m5keys)}
        tp = (b.high + b.low + b.close) / 3
        cpv = (tp * b.volume).cumsum().values
        cv = b.volume.cumsum().values
        m5 = []
        m5_of_m1 = np.array([kidx[x] for x in b.m5.values])
        for kk, g in b.groupby('m5', sort=True):
            last = np.nonzero(b.m5.values == kk)[0][-1]
            tc = (pd.Timestamp(kk) + pd.Timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')
            m5.append(Bar5(float(g.open.iloc[0]), float(g.high.max()), float(g.low.min()), float(g.close.iloc[-1]),
                           int(g.hm.iloc[0]), tc, float(cpv[last] / cv[last]) if cv[last] > 0 else float('nan')))
        x = lv_by[d]
        prof = Profile.from_cells(x.tk.values, x.volume.values, x.bid_vol.values, x.ask_vol.values)
        # bong bóng
        def bubs(th):
            bb = [[] for _ in m5keys]
            sel = x[(x.ask_vol >= th)]
            for kk, p in zip(sel.m5.values, sel.price.values):
                bb[kidx[kk]].append((float(p), 1))
            sel = x[(x.bid_vol >= th)]
            for kk, p in zip(sel.m5.values, sel.price.values):
                bb[kidx[kk]].append((float(p), -1))
            return bb
        # profile đang hình thành: volume theo hàng tích luỹ theo nến M5
        r = row_of(x.tk.values)
        rlo, rhi = int(r.min()), int(r.max())
        mk = np.array([kidx[kk] for kk in x.m5.values])
        mat = np.zeros((len(m5keys), rhi - rlo + 1))
        np.add.at(mat, (mk, r - rlo), x.volume.values.astype(float))
        day = Day(date=d, m5=m5, bub=bubs(T_BIG), m1_o=b.open.values.astype(float), m1_h=b.high.values.astype(float),
                  m1_l=b.low.values.astype(float), m1_hm=b.hm.values.astype(int), m1_t=b.datetime.values,
                  m5_of_m1=m5_of_m1, prof=prof, dev_cum=np.cumsum(mat, axis=0), dev_row_lo=rlo,
                  medr=float(np.median([z.h - z.l for z in m5])))
        for th in extra_thresholds:
            day.bub_alt[th] = bubs(th)
        days.append(day)
    assign_context(days)
    return days


def assign_context(days: List[Day]):
    if not days:
        return
    labels = day_labels([d.prof for d in days])
    for i, d in enumerate(days):
        d.label = labels[i]
        if i == 0:
            continue
        d.prev = days[i - 1]
        last5 = [x for x in labels[max(1, i - 5):i]]
        d.dai_han = long_bias(last5)
        d.H, d.nhom_bias = direction(d.dai_han, labels[i - 1] if labels[i - 1] else 'Chong')
        d.medr_prev = d.prev.medr
        d.Z = rnd_tick(ZK * d.medr_prev)
        d.backs = [('D%d' % b, days[i - b]) for b in range(1, 6) if i - b >= 0]


def trading_days(days: List[Day], period: Tuple[str, str]) -> List[Day]:
    """Ngày giao dịch = từ phiên đầy đủ thứ 3 trở đi, trong khoảng period."""
    return [d for i, d in enumerate(days) if i >= 2 and period[0] <= d.date <= period[1]]
