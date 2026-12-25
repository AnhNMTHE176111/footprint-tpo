# -*- coding: utf-8 -*-
"""Bản Python đối chiếu của NqDipSwing.mq5 — cùng tên hàm, cùng thuật toán với khối "HAM THUAN" trong file .mq5.

Chuỗi xử lý: nến M30 (giờ máy chủ + độ lệch máy chủ so với UTC) -> nến ngày phiên chính New York -> chỉ báo -> quyết định.
Không phụ thuộc MT5. Sửa một bên thì phải sửa bên kia: tests/test_mq5_parity.py biên dịch khối hàm thuần của .mq5
bằng trình biên dịch C++ rồi so số với file này.

Quy ước: giờ New York biểu diễn bằng "giây địa phương" (đọc như thể là UTC); `day` = số ngày kể từ 1970-01-01.
Chỉ báo chưa đủ dữ liệu = NA (−1; mọi chỉ báo ở đây đều không âm nên không nhầm).
"""
from dataclasses import dataclass

NA = -1.0
RTH_OPEN_MIN = 570      # 09:30
RTH_CLOSE_MIN = 960     # 16:00
MIN_BARS_PER_DAY = 6
ACT_NONE, ACT_BUY, ACT_CLOSE, ACT_ADD = 0, 1, 2, 3
EXIT_A, EXIT_B = 0, 1


@dataclass
class DayBar:
    day: int
    o: float
    h: float
    l: float
    c: float
    n: int              # số nến M30 trong phiên
    lastMin: int        # phút mở (New York) của nến M30 cuối cùng


@dataclass
class RuleParams:
    rsiBuy: float = 10.0
    downDays: int = 3
    trendSma: int = 200
    exitSma: int = 5
    atrLen: int = 14
    useIbs: bool = False
    ibsMax: float = 0.2
    exitMode: int = EXIT_A
    maxHoldA: int = 20
    maxHoldB: int = 250
    minDays: int = 215
    addOnAtr: float = 1.0       # mua thêm khi lỗ >= số này × ATR lúc vào; <= 0 là tắt
    belowTrend: bool = True     # vào cả khi C <= SMA xu hướng (chỉ cách thoát A)


@dataclass
class Indic:
    smaTrend: float
    smaExit: float
    rsi2: float
    atr: float
    ibs: float
    down: bool


# ---------------------------------------------------------------- lịch
def DaysFromCivil(y, m, d):
    yy = y - 1 if m <= 2 else y
    era = yy // 400
    yoe = yy - era * 400
    mp = m - 3 if m > 2 else m + 9
    doy = (153 * mp + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def CivilFromDays(day):
    z = day + 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    y = yoe + era * 400 + (1 if m <= 2 else 0)
    return y, m, d


def DayOfWeek(day):
    """0 = Chủ nhật ... 6 = thứ bảy."""
    return (day + 4) % 7


def NthWeekday(y, m, dow, n):
    """Ngày thứ n (1, 2, ...) rơi vào thứ `dow` trong tháng."""
    first = DaysFromCivil(y, m, 1)
    return first + (dow - DayOfWeek(first) + 7) % 7 + 7 * (n - 1)


def EasterSunday(y):
    a = y % 19
    b = y // 100
    c = y % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mon = (h + l - 7 * m + 114) // 31
    dd = (h + l - 7 * m + 114) % 31 + 1
    return DaysFromCivil(y, mon, dd)


def IsUsHoliday(day):
    """Ngày thường mà sàn chứng khoán Mỹ nghỉ cả ngày (không gồm ngày nghỉ đột xuất như quốc tang)."""
    y, m, d = CivilFromDays(day)
    w = DayOfWeek(day)
    if m == 1 and ((d == 1) or (d == 2 and w == 1)):
        return True
    if day == NthWeekday(y, 1, 1, 3) or day == NthWeekday(y, 2, 1, 3):
        return True
    if day == EasterSunday(y) - 2:
        return True
    if m == 5 and w == 1 and d >= 25:
        return True
    if y >= 2022 and m == 6 and (d == 19 or (d == 18 and w == 5) or (d == 20 and w == 1)):
        return True
    if m == 7 and (d == 4 or (d == 3 and w == 5) or (d == 5 and w == 1)):
        return True
    if day == NthWeekday(y, 9, 1, 1) or day == NthWeekday(y, 11, 4, 4):
        return True
    if m == 12 and (d == 25 or (d == 24 and w == 5) or (d == 26 and w == 1)):
        return True
    return False


def IsUsEarlyClose(day):
    """Ngày đóng cửa sớm 13:00: 03/07, hôm sau lễ Tạ ơn, 24/12 (khi không phải ngày nghỉ hẳn)."""
    w = DayOfWeek(day)
    if w == 0 or w == 6 or IsUsHoliday(day):
        return False
    y, m, d = CivilFromDays(day)
    return (m == 7 and d == 3) or (m == 12 and d == 24) or day == NthWeekday(y, 11, 4, 4) + 1


# ---------------------------------------------------------------- giờ
def IsUsDst(utc):
    y, _, _ = CivilFromDays(utc // 86400)
    start = NthWeekday(y, 3, 0, 2) * 86400 + 7 * 3600     # 02:00 giờ chuẩn miền Đông
    end = NthWeekday(y, 11, 0, 1) * 86400 + 6 * 3600      # 02:00 giờ mùa hè miền Đông
    return start <= utc < end


def ServerToNewYork(serverTime, offsetSec):
    utc = serverTime - offsetSec
    return utc - (4 if IsUsDst(utc) else 5) * 3600


# ---------------------------------------------------------------- nến phiên chính
def BuildSessionBars(t, o, h, l, c, offsetSec, skipHolidays=True):
    """t tăng dần, giờ máy chủ lúc mở nến M30."""
    out = []

    def keep():
        if out and out[-1].n < MIN_BARS_PER_DAY:
            out.pop()

    for i in range(len(t)):
        ny = ServerToNewYork(int(t[i]), offsetSec)
        day = ny // 86400
        mn = (ny % 86400) // 60
        if mn < RTH_OPEN_MIN or mn >= RTH_CLOSE_MIN:
            continue
        w = DayOfWeek(day)
        if w == 0 or w == 6 or (skipHolidays and IsUsHoliday(day)):
            continue
        if not out or out[-1].day != day:
            keep()
            out.append(DayBar(int(day), float(o[i]), float(h[i]), float(l[i]), float(c[i]), 1, int(mn)))
        else:
            b = out[-1]
            b.h = max(b.h, float(h[i]))
            b.l = min(b.l, float(l[i]))
            b.c = float(c[i])
            b.n += 1
            b.lastMin = int(mn)
    keep()
    return out


def DropUnfinishedDay(bars, nyNow):
    """Bỏ nến của hôm nay khi phiên chính chưa đóng."""
    if bars and nyNow < bars[-1].day * 86400 + RTH_CLOSE_MIN * 60:
        bars.pop()


def CountMissingDays(bars, lookback):
    """Số ngày giao dịch bị thiếu giữa `lookback` nến ngày cuối (lỗ dữ liệu)."""
    miss = 0
    for i in range(max(1, len(bars) - lookback + 1), len(bars)):
        for day in range(bars[i - 1].day + 1, bars[i].day):
            w = DayOfWeek(day)
            if w != 0 and w != 6 and not IsUsHoliday(day):
                miss += 1
    return miss


# ---------------------------------------------------------------- chỉ báo tại nến i
def CalcSma(b, i, n):
    if n <= 0 or i + 1 < n:
        return NA
    s = 0.0
    for k in range(i - n + 1, i + 1):
        s += b[k].c
    return s / n


def CalcRsi(b, i, n):
    if n <= 0 or i < 1:
        return NA
    up = dn = 0.0
    for k in range(1, i + 1):
        d = b[k].c - b[k - 1].c
        u = d if d > 0 else 0.0
        v = -d if d < 0 else 0.0
        if k == 1:
            up, dn = u, v
        else:
            up += (u - up) / n
            dn += (v - dn) / n
    if dn <= 0.0:
        return 100.0 if up > 0.0 else 50.0
    return 100.0 - 100.0 / (1.0 + up / dn)


def CalcAtr(b, i, n):
    if n <= 0 or i < n:
        return NA
    s = 0.0
    for k in range(i - n + 1, i + 1):
        pc = b[k - 1].c
        s += max(b[k].h - b[k].l, abs(b[k].h - pc), abs(b[k].l - pc))
    return s / n


def CalcIbs(x):
    return (x.c - x.l) / (x.h - x.l) if x.h > x.l else NA


def IsDownStreak(b, i, n):
    if n <= 0 or i < n:
        return False
    for k in range(n):
        if not b[i - k].c < b[i - k - 1].c:
            return False
    return True


def CalcIndicators(b, i, p):
    return Indic(CalcSma(b, i, p.trendSma), CalcSma(b, i, p.exitSma), CalcRsi(b, i, 2),
                 CalcAtr(b, i, p.atrLen), CalcIbs(b[i]), IsDownStreak(b, i, p.downDays))


# ---------------------------------------------------------------- quyết định
def IsDeepDip(x, p):
    return (0.0 <= x.rsi2 < p.rsiBuy) or x.down


def BelowTrendAllowed(p):
    """Có được vào khi C <= SMA xu hướng không. Cách thoát B chưa đo trường hợp đó nên luôn là không."""
    return p.belowTrend and p.exitMode == EXIT_A


def FindDay(b, day):
    """Vị trí nến của ngày `day`, -1 = không có."""
    for k in range(len(b) - 1, -1, -1):
        if b[k].day < day:
            break
        if b[k].day == day:
            return k
    return -1


def BelowTrendAt(b, idx, p):
    """Nến idx đóng dưới (hoặc bằng) SMA xu hướng. Không có nến / chưa đủ dữ liệu: coi là "dưới" (khối lượng nhỏ = an toàn)."""
    if idx < 0 or idx >= len(b):
        return True
    sma = CalcSma(b, idx, p.trendSma)
    return sma < 0 or not b[idx].c > sma


def EntrySignal(b, i, x, p):
    if i + 1 < p.minDays or x.smaTrend < 0 or x.atr <= 0:
        return False
    if not b[i].c > x.smaTrend and not BelowTrendAllowed(p):
        return False
    return IsDeepDip(x, p) or (p.useIbs and 0.0 <= x.ibs < p.ibsMax)


def HeldDays(b, i, entryDay):
    """Số nến ngày phiên chính sau ngày vào, tính tới nến i."""
    n = 0
    for k in range(i, -1, -1):
        if b[k].day <= entryDay:
            break
        n += 1
    return n


def ExitSignal(b, i, x, entryDay, p):
    held = HeldDays(b, i, entryDay)
    if held < 1:
        return False
    if p.exitMode == EXIT_B:
        return held >= p.maxHoldB
    return (x.smaExit > 0 and b[i].c > x.smaExit) or held >= p.maxHoldA


def AddOnSignal(b, i, entryDay, refPrice, refAtr, added, p):
    """Mua thêm: một ngày SAU ngày vào, giá đóng <= P0 − addOnAtr × ATR0, mỗi lệnh gốc một lần, chỉ cách thoát A.
    refPrice = P0 (giá đóng phiên chính ngày vào), refAtr = ATR0 (ATR của ngày đó)."""
    if p.exitMode != EXIT_A or p.addOnAtr <= 0 or added or refPrice <= 0 or refAtr <= 0:
        return False
    if HeldDays(b, i, entryDay) < 1:
        return False
    return b[i].c <= refPrice - p.addOnAtr * refAtr


def Decide(b, i, x, hasPos, entryDay, refPrice, refAtr, added, p):
    if not hasPos:
        return ACT_BUY if EntrySignal(b, i, x, p) else ACT_NONE
    if ExitSignal(b, i, x, entryDay, p):                # thoát luôn được ưu tiên
        return ACT_CLOSE
    return ACT_ADD if AddOnSignal(b, i, entryDay, refPrice, refAtr, added, p) else ACT_NONE


def DayHit(x, stop, target):
    """Sổ lệnh ảo: (1 = chạm stop / 2 = chạm đích / 0 = không, giá khớp). Mức <= 0 là không đặt. XẤP XỈ theo nến ngày:
    chạm cả hai thì tính stop; giá mở đã vượt mức thì khớp ở giá mở. Trong .mq5 giá trả qua tham chiếu."""
    if stop > 0 and x.l <= stop:
        return 1, min(x.o, stop)
    if target > 0 and x.h >= target:
        return 2, max(x.o, target)
    return 0, 0.0


# ---------------------------------------------------------------- chỉ có ở Python
def Replay(bars, p, window=300):
    """Quyết định từng ngày (khớp ở giá đóng, KHÔNG mô phỏng stop / đích trong ngày — việc đó do máy chủ sàn làm).
    Mỗi ngày chỉ nhìn `window` nến cuối, như EA. Trả danh sách (day, action, Indic)."""
    out, hasPos, added, entryDay, refPrice, refAtr = [], False, False, 0, 0.0, 0.0
    for k in range(len(bars)):
        b = bars[max(0, k - window + 1):k + 1]
        i = len(b) - 1
        x = CalcIndicators(b, i, p)
        a = Decide(b, i, x, hasPos, entryDay, refPrice, refAtr, added, p)
        if a == ACT_BUY:
            hasPos, added, entryDay, refPrice, refAtr = True, False, b[i].day, b[i].c, x.atr
        elif a == ACT_ADD:
            added = True
        elif a == ACT_CLOSE:
            hasPos = False
        out.append((b[i].day, a, x))
    return out
