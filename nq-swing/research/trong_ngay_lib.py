"""Đợt 2 — các họ luật TRONG NGÀY trên nến 1 phút (SPEC mục 8.2). Mỗi hàm họ trả về bảng `orders` cho intraday.core.simulate.

Quy ước chống nhìn trước
- Mọi quyết định ở phút m của phiên chỉ dùng: nến của phiên tới hết phút m, và các số của NGÀY HÔM TRƯỚC trở về trước
  (giá đóng hôm trước, đỉnh đáy hôm trước, ATR ngày, xu hướng SMA200, biên độ thường lệ theo giờ của 14 phiên trước).
- Phút m tính từ 09:30 New York (m = 0 là nến 09:30). Lệnh kiểu 'close' ở phút m vào tại giá ĐÓNG của nến phút m.
- Mọi lệnh thoát muộn nhất ở giá đóng nến 15:55 (m = 385), trừ họ giờ cuối (15:59).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import swing as sw  # noqa: E402
from intraday import core  # noqa: E402

FIND = ("2012-01-01", "2018-12-31")
CHECK = ("2019-01-01", "2026-12-31")
NBAR = 390          # số phút của phiên chính
M_EXIT = 385        # 15:55
MIN_BARS = 385      # phiên thiếu quá 5 nến thì không dùng (2013–2014 có nhiều phiên mất một đoạn 15 phút)
SIGMA_DAYS = 14


@dataclass
class Day:
    """Dữ liệu đã xếp thành lưới phiên × phút. Hàng s = phiên thứ s (đã lọc), cột m = phút tính từ 09:30."""
    m1: core.M1
    ses: pd.DataFrame       # các phiên dùng được, kèm cột ngày hôm trước
    I: np.ndarray           # chỉ số nến trong m1 của (s, m): nến cuối cùng có phút <= m
    C: np.ndarray           # giá đóng tới phút m
    H: np.ndarray           # đỉnh của riêng nến phút m (NaN nếu phút đó không có nến)
    L: np.ndarray
    sigma: np.ndarray       # biên độ thường lệ: TB 14 phiên trước của |C[s', m] / giá mở − 1|; NaN khi chưa đủ

    @property
    def n(self) -> int:
        return len(self.ses)


def daily_context(symbol: str = "QQQ") -> pd.DataFrame:
    """Số của khung ngày (từ QQQ) biết được SAU khi đóng cửa ngày đó: ATR14 theo % giá, trên SMA200 hay không, tín hiệu giảm sâu."""
    df = sw.load(symbol)
    ind = sw.signals(df)
    return pd.DataFrame({"atr_pct": ind["atr"] / df["c"], "up": ind["trend"], "dip": ind["signal"], "ibs": ind["ibs"]})


def build(m1: core.M1, ctx: pd.DataFrame | None = None) -> Day:
    ses = core.sessions(m1)
    ses = ses[ses["ok"] & (ses["n"] >= MIN_BARS)].copy()
    ctx = daily_context() if ctx is None else ctx
    prev = ctx.shift(1).reindex(ses.index)            # số của ngày giao dịch liền trước trong lịch QQQ
    ses["atr_pct"], ses["up"], ses["dip_prev"] = prev["atr_pct"], prev["up"], prev["dip"]
    ses["pdh"], ses["pdl"] = ses["h"].shift(1), ses["l"].shift(1)
    gap_days = ses.index.to_series().diff().dt.days
    ses.loc[gap_days > 4, ["pdh", "pdl"]] = np.nan   # phiên trước cách quá xa (lỗ dữ liệu): không dùng đỉnh đáy cũ
    ses = ses[ses["prev_c"].notna() & ses["atr_pct"].notna()].copy()
    ses["up"], ses["dip_prev"] = ses["up"].astype(bool), ses["dip_prev"].astype(bool)
    _, minute = core.ny_clock(m1.t)
    S = len(ses)
    I = np.zeros((S, NBAR), "i8")
    H, L = np.full((S, NBAR), np.nan), np.full((S, NBAR), np.nan)
    for s, (a, b) in enumerate(zip(ses["i_open"], ses["i_close"])):
        m = minute[a:b + 1].astype("i8") - core.OPEN_MIN
        last = np.full(NBAR, -1, "i8")
        last[m] = np.arange(a, b + 1)
        I[s] = np.maximum.accumulate(last)
        I[s][I[s] < 0] = a                              # chỉ xảy ra ở m = 0 khi nến đầu là 09:31
        H[s, m], L[s, m] = m1.h[a:b + 1], m1.l[a:b + 1]
    C = m1.c[I]
    move = np.abs(C / ses["o"].to_numpy()[:, None] - 1)
    csum = np.vstack([np.zeros((1, NBAR)), np.cumsum(move, axis=0)])
    sigma = np.full((S, NBAR), np.nan)
    sigma[SIGMA_DAYS:] = (csum[SIGMA_DAYS:-1] - csum[:-SIGMA_DAYS - 1]) / SIGMA_DAYS   # chỉ các phiên TRƯỚC s
    return Day(m1, ses, I, C, H, L, sigma)


def _orders(d: Day, rows: list[dict]) -> pd.DataFrame:
    cols = ["s", "mode", "side", "i", "i_from", "i_to", "level", "stop", "target", "i_last", "tag"]
    o = pd.DataFrame(rows, columns=cols)
    o["date"] = d.ses.index[o["s"].to_numpy(int)] if len(o) else pd.NaT
    return o


def _close_order(d: Day, s: int, m: int, side: int, dist: float, rr: float = 2.0, tag: str = "", m_exit: int = M_EXIT) -> dict:
    px = d.C[s, m]
    return dict(s=s, mode="close", side=side, i=d.I[s, m], stop=px - side * dist, target=px + side * rr * dist if rr else np.nan,
                i_last=d.I[s, m_exit], tag=tag)


# ---------------------------------------------------------------- họ 1: phá vùng mở cửa
def orb(d: Day, minutes: int, stop_frac: float = 1.0, rr: float = 2.0) -> pd.DataFrame:
    """Vùng = đỉnh / đáy của `minutes` phút đầu. Buy stop ở đỉnh vùng, sell stop ở đáy vùng; chỉ lấy lệnh khớp TRƯỚC.

    stop = cách giá vào `stop_frac` × bề rộng vùng (1.0 = mép kia của vùng), đích = rr × khoảng cách stop.
    """
    rows = []
    for s in range(d.n):
        hi, lo = np.nanmax(d.H[s, :minutes]), np.nanmin(d.L[s, :minutes])
        w = hi - lo
        if not w > 0:
            continue
        for side, level in ((1, hi), (-1, lo)):
            rows.append(dict(s=s, mode="stop", side=side, i_from=d.I[s, minutes - 1] + 1, i_to=d.I[s, M_EXIT - 1], level=level,
                             stop=level - side * stop_frac * w, target=level + side * rr * stop_frac * w, i_last=d.I[s, M_EXIT],
                             tag="buy" if side > 0 else "sell"))
    return _orders(d, rows)


def first_fill(trades: pd.DataFrame) -> pd.DataFrame:
    """Mỗi phiên chỉ giữ lệnh khớp sớm nhất; hai lệnh khớp cùng một nến (không biết cái nào trước) thì bỏ cả phiên."""
    if not len(trades):
        return trades
    first = trades.groupby("s")["i_entry"].transform("min")
    t = trades[trades["i_entry"] == first]
    return t[~t["s"].duplicated(keep=False)]


# ---------------------------------------------------------------- họ 2 + 3: đi theo đà / đánh ngược ở giờ cố định
def at_time(d: Day, m: int, k: float, follow: bool, stop_sigma: float = 1.0, rr: float = 2.0, only: str = "") -> pd.DataFrame:
    """Phút m: giá đã đi |C/mở − 1| >= k × biên độ thường lệ của phút đó → đi theo (follow) hoặc đánh ngược.

    stop = stop_sigma × biên độ thường lệ × giá. only = 'trend': chỉ lấy lệnh cùng chiều xu hướng ngày (buy khi trên SMA200).
    """
    o, up = d.ses["o"].to_numpy(), d.ses["up"].to_numpy(bool)
    rows = []
    for s in range(d.n):
        sg = d.sigma[s, m]
        if not sg > 0:
            continue
        mv = d.C[s, m] / o[s] - 1
        if abs(mv) < k * sg:
            continue
        side = int(np.sign(mv)) * (1 if follow else -1)
        if only == "trend" and side != (1 if up[s] else -1):
            continue
        rows.append(_close_order(d, s, m, side, stop_sigma * sg * d.C[s, m], rr, "buy" if side > 0 else "sell"))
    return _orders(d, rows)


def noise_band(d: Day, k: float = 1.0, stop_sigma: float = 1.0, rr: float = 2.0, first_m: int = 30, step: int = 30) -> pd.DataFrame:
    """Xét mỗi `step` phút từ phút `first_m`: lần ĐẦU giá ra ngoài dải mở cửa × (1 ± k × biên độ thường lệ) thì đi theo."""
    o = d.ses["o"].to_numpy()
    rows = []
    for s in range(d.n):
        for m in range(first_m, M_EXIT - 29, step):
            sg = d.sigma[s, m]
            if not sg > 0:
                break
            mv = d.C[s, m] / o[s] - 1
            if abs(mv) >= k * sg:
                side = int(np.sign(mv))
                rows.append(_close_order(d, s, m, side, stop_sigma * sg * d.C[s, m], rr, "buy" if side > 0 else "sell"))
                break
    return _orders(d, rows)


# ---------------------------------------------------------------- họ 4: khoảng trống mở cửa
def gap(d: Day, a: float, fade: bool = True, amax: float = 1.5) -> pd.DataFrame:
    """Khoảng trống = giá đóng nến 09:30 so với giá đóng hôm trước, tính bằng ATR ngày. Trong [a, amax] × ATR thì vào ở giá
    đóng nến 09:30. fade: đích = giá đóng hôm trước, stop = nửa quãng đó (1:2). Không fade: đi theo khoảng trống, cùng khoảng cách."""
    pc, atr = d.ses["prev_c"].to_numpy(), d.ses["atr_pct"].to_numpy()
    rows = []
    for s in range(d.n):
        px = d.C[s, 0]
        g = px / pc[s] - 1
        if not a * atr[s] <= abs(g) <= amax * atr[s]:
            continue
        side = -int(np.sign(g)) if fade else int(np.sign(g))
        rows.append(_close_order(d, s, 0, side, abs(px - pc[s]) / 2, 2.0, "buy" if side > 0 else "sell"))
    return _orders(d, rows)


# ---------------------------------------------------------------- họ 5: giờ cuối
def last_hour(d: Day, m: int, signal: str) -> pd.DataFrame:
    """Phút m (330 = 15:00, 360 = 15:30): đi theo hướng của `signal` rồi giữ tới giá đóng 15:59. Không có đích.

    signal: 'first30' = từ giá đóng hôm trước tới 10:00 | 'day' = từ giá mở tới phút m | 'prev30' = 30 phút ngay trước.
    Stop đặt xa (1 ATR ngày) chỉ để có đơn vị R; số chính là % và tỉ lệ thắng.
    """
    pc, o, atr = d.ses["prev_c"].to_numpy(), d.ses["o"].to_numpy(), d.ses["atr_pct"].to_numpy()
    rows = []
    for s in range(d.n):
        r = {"first30": d.C[s, 29] / pc[s] - 1, "day": d.C[s, m] / o[s] - 1, "prev30": d.C[s, m] / d.C[s, m - 30] - 1}[signal]
        if r == 0:
            continue
        side = int(np.sign(r))
        rows.append(_close_order(d, s, m, side, atr[s] * d.C[s, m], 0.0, "buy" if side > 0 else "sell", NBAR - 1))
    return _orders(d, rows)


# ---------------------------------------------------------------- họ 6: đỉnh / đáy hôm trước
def prev_extreme_go(d: Day, dist_atr: float, rr: float = 2.0) -> pd.DataFrame:
    """Giá mở nằm trong vùng hôm trước: buy stop ở đỉnh hôm trước, sell stop ở đáy hôm trước; stop = dist_atr × ATR ngày."""
    o, atr = d.ses["o"].to_numpy(), d.ses["atr_pct"].to_numpy()
    hi, lo = d.ses["pdh"].to_numpy(), d.ses["pdl"].to_numpy()
    rows = []
    for s in range(d.n):
        if not lo[s] < o[s] < hi[s]:
            continue
        dist = dist_atr * atr[s] * o[s]
        for side, level in ((1, hi[s]), (-1, lo[s])):
            rows.append(dict(s=s, mode="stop", side=side, i_from=d.I[s, 0] + 1, i_to=d.I[s, M_EXIT - 1], level=level,
                             stop=level - side * dist, target=level + side * rr * dist, i_last=d.I[s, M_EXIT],
                             tag="buy" if side > 0 else "sell"))
    return _orders(d, rows)


def prev_extreme_fail(d: Day, wait: int = 60, bar: int = 5, rmin: float = 0.05, rmax: float = 0.5, rr: float = 2.0) -> pd.DataFrame:
    """Phá hỏng: giá vượt đỉnh hôm trước, rồi trong `wait` phút có một nến `bar` phút ĐÓNG trở lại dưới đỉnh đó → sell ở giá
    đóng ấy, stop trên đỉnh của cú vượt. Đối xứng với đáy hôm trước. Bỏ lệnh có stop < rmin hoặc > rmax × ATR ngày."""
    o, atr = d.ses["o"].to_numpy(), d.ses["atr_pct"].to_numpy()
    hi, lo = d.ses["pdh"].to_numpy(), d.ses["pdl"].to_numpy()
    rows = []
    for s in range(d.n):
        if not lo[s] < o[s] < hi[s]:
            continue
        for side, level in ((-1, hi[s]), (1, lo[s])):          # side = phía của lệnh đánh ngược
            ext = d.H[s] if side < 0 else -d.L[s]              # đi quá mức theo chiều phá
            lv = level if side < 0 else -level
            out = np.flatnonzero(np.nan_to_num(ext, nan=-np.inf) >= lv)
            if not len(out) or out[0] >= M_EXIT - bar:
                continue
            k = out[0]
            for m in range((k // bar + 1) * bar - 1, min(k + wait, M_EXIT - 1), bar):   # phút cuối của từng nến `bar` phút
                px = d.C[s, m]
                if side * (px - level) > 0:                     # đã đóng trở lại bên trong
                    peak = np.nanmax(ext[k:m + 1])
                    stop = peak if side < 0 else -peak
                    dist = abs(stop - px)
                    if rmin * atr[s] * px <= dist <= rmax * atr[s] * px:
                        rows.append(dict(s=s, mode="close", side=side, i=d.I[s, m], stop=stop, target=px + side * rr * dist,
                                         i_last=d.I[s, M_EXIT], tag="buy" if side > 0 else "sell"))
                    break
    return _orders(d, rows)


# ---------------------------------------------------------------- họ 8: sau ngày giảm sâu của khung ngày
def after_dip(d: Day, m: int, dist_atr: float, rr: float = 2.0) -> pd.DataFrame:
    """Hôm trước có tín hiệu giảm sâu trong xu hướng tăng (luật khung ngày): buy ở phút m, stop dist_atr × ATR ngày."""
    atr, dip = d.ses["atr_pct"].to_numpy(), d.ses["dip_prev"].to_numpy(bool)
    rows = [_close_order(d, s, m, 1, dist_atr * atr[s] * d.C[s, m], rr, "buy") for s in range(d.n) if dip[s]]
    return _orders(d, rows)


# ---------------------------------------------------------------- họ 9: luật giảm sâu của khung ngày, hạ xuống nến 30 / 60 phút
def bar_dip(d: Day, bar: int, rsi_level: float = 10.0, exit_sma: int = 5, max_bars: int = 20, overnight: bool = True,
            stop_atr: float = 1.0) -> pd.DataFrame:
    """Nến `bar` phút của phiên chính, nối liền qua các ngày. Trên SMA200 ngày (tính tới hôm trước) và RSI(2) của giá đóng
    nến < rsi_level → buy ở giá đóng nến đó. Thoát ở giá đóng nến đầu tiên nằm trên SMA `exit_sma` nến, hoặc sau `max_bars` nến.
    overnight = False: thoát muộn nhất ở nến cuối của phiên (không giữ qua đêm). Mỗi lúc một lệnh. Không có đích;
    stop đặt xa (stop_atr × ATR ngày) như chốt an toàn và để có đơn vị R."""
    ends = np.arange(bar - 1, NBAR, bar)                       # phút cuối của từng nến trong phiên
    close = d.C[:, ends].ravel()
    ses_of = np.repeat(np.arange(d.n), len(ends))
    min_of = np.tile(ends, d.n)
    delta = np.diff(close, prepend=close[0])
    up_ = pd.Series(np.maximum(delta, 0)).ewm(alpha=0.5, adjust=False).mean().to_numpy()
    dn_ = pd.Series(np.maximum(-delta, 0)).ewm(alpha=0.5, adjust=False).mean().to_numpy()
    rsi = np.where(up_ + dn_ > 0, 100 * up_ / np.where(up_ + dn_ > 0, up_ + dn_, 1), 50.0)
    sma = pd.Series(close).rolling(exit_sma).mean().to_numpy()
    trend, atr = d.ses["up"].to_numpy(bool), d.ses["atr_pct"].to_numpy()
    rows, k, n = [], exit_sma, len(close)
    while k < n - 1:
        s = ses_of[k]
        if not (trend[s] and rsi[k] < rsi_level) or (not overnight and min_of[k] == ends[-1]):
            k += 1
            continue
        j = k + 1
        while j < n - 1 and not close[j] > sma[j] and j - k < max_bars and (overnight or min_of[j] != ends[-1]):
            j += 1
        rows.append(dict(s=s, mode="close", side=1, i=d.I[s, min_of[k]], stop=close[k] * (1 - stop_atr * atr[s]), target=np.nan,
                         i_last=d.I[ses_of[j], min_of[j]], tag="buy"))
        k = j                                                    # nến thoát được phép là nến vào của lệnh kế
    return _orders(d, rows)


# ---------------------------------------------------------------- chạy và tóm tắt
def run(d: Day, orders: pd.DataFrame, cost_pct: float = 0.0001, one_per_day: bool = False) -> pd.DataFrame:
    if not len(orders):
        return pd.DataFrame(columns=list(orders.columns) + ["R", "ret", "reason", "date", "i_entry"])
    t = core.simulate(d.m1, orders.drop(columns="date"), cost_pct)
    t["date"] = d.ses.index[t["s"].to_numpy(int)]      # ngày của phiên (trùng với ngày New York của lúc vào)
    return first_fill(t) if one_per_day else t


def line(t: pd.DataFrame, span) -> dict:
    """Số đo của các lệnh trong `span`: số lệnh mỗi phiên dùng được không tính ở đây — chỉ số đếm thô và chất lượng."""
    a, b = pd.Timestamp(span[0]), pd.Timestamp(span[1])
    x = t[(t["date"] >= a) & (t["date"] <= b)]
    if len(x) < 30:
        return dict(n=len(x))
    R = x["R"].to_numpy(float)
    w = R > 0
    boot = core.boot_blocks(x, "R", span=(max(a, x["date"].min()), min(b, x["date"].max())))
    return dict(n=len(x), dich=100 * x["reason"].isin(core.HIT_TARGET).mean(), thang=100 * w.mean(), R=R.mean(), tong_R=R.sum(),
                lai_lo=R[w].mean() / -R[~w].mean() if (~w).any() and w.any() else np.nan, ret=100 * x["ret"].mean(),
                p=boot["p_le0"], stop_pct=100 * (x["risk"] / x["entry"]).median())


def fmt(d: dict, days: int) -> str:
    if "R" not in d:
        return f"{d['n']:5d} lệnh (quá ít)"
    return (f"{d['n']:5d} lệnh ({d['n'] / days:4.2f}/ngày) · chạm đích {d['dich']:4.1f} % · thắng {d['thang']:4.1f} % · "
            f"lãi:lỗ {d['lai_lo']:4.2f} · {d['R']:+.3f} R/lệnh · tổng {d['tong_R']:+7.1f} R · p = {d['p']:.3f} · stop {d['stop_pct']:.2f} %")


def n_days(d: Day, span) -> int:
    return int(((d.ses.index >= span[0]) & (d.ses.index <= span[1])).sum())
