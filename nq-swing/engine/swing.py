"""Bộ máy đo swing khung ngày trên Nasdaq-100 (xem nq-swing/SPEC.md, mục 0–5).

Quy ước chung
- Mọi mảng xếp theo ngày; chỉ báo ngày `d` chỉ dùng nến <= `d`.
- Lợi nhuận tính theo tỉ lệ của giá vào (0,01 = 1 %), đã trừ phí khứ hồi và phí giữ lệnh.
- Mỗi lúc một lệnh. Lệnh cũ thoát ở ngày `j` thì tín hiệu lúc đóng cửa ngày `j` được phép vào lệnh mới
  (giống thứ tự của EA: đóng lệnh trước, xét vào lệnh sau).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_RATE = 3.0  # % một năm, dùng khi chưa có dữ liệu lãi suất
PERIODS = [(1985, 1998), (1999, 2009), (2010, 2019), (2020, 2023), (2024, 2026)]
REASONS = {0: "chưa đóng", 1: "mở cửa vượt stop", 2: "mở cửa vượt đích", 3: "chạm stop",
           4: "chạm đích", 5: "hồi về SMA", 6: "hết số ngày giữ"}


# ---------------------------------------------------------------- mục 0: dữ liệu
def _read(path) -> pd.DataFrame:
    df = pd.read_csv(path).dropna(subset=["o", "h", "l", "c", "adj"])
    ts = pd.to_datetime(df["t"], unit="s", utc=True).dt.tz_convert("America/New_York")
    df["date"] = ts.dt.tz_localize(None).dt.normalize()
    return df.drop_duplicates("date", keep="first").set_index("date").sort_index()


def load(symbol: str, data_dir=DATA_DIR) -> pd.DataFrame:
    """Nạp nến ngày đã điều chỉnh cổ tức; cột o,h,l,c và rate (lãi suất % một năm biết được ở ngày đó)."""
    data_dir = Path(data_dir)
    df = _read(data_dir / f"{symbol}_1d.csv")
    df = df[df["h"] != df["l"]]
    factor = df["adj"] / df["c"]
    out = df[["o", "h", "l", "c"]].mul(factor, axis=0)
    irx = _read(data_dir / "IRX_1d.csv")["c"]  # giữ cả ngày h == l: lãi suất thường đứng yên
    out["rate"] = irx.reindex(out.index, method="ffill").fillna(DEFAULT_RATE)
    return out


# ---------------------------------------------------------------- mục 1: chỉ báo
def sma(x: pd.Series, n: int) -> pd.Series:
    return x.rolling(n, min_periods=n).mean()


def rsi(close: pd.Series, n: int = 2) -> pd.Series:
    """RSI Wilder, trung bình mũ alpha = 1/n, khởi tạo bằng thay đổi giá đầu tiên."""
    delta = close.diff().iloc[1:]
    up = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-delta).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    total = up + dn
    out = (100 * up / total).where(total > 0, 50.0)  # tương đương 100 − 100/(1 + up/dn)
    return out.reindex(close.index)


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    prev = df["c"].shift()
    tr = np.maximum(df["h"] - df["l"], np.maximum((df["h"] - prev).abs(), (df["l"] - prev).abs()))
    return tr.where(prev.notna()).rolling(n, min_periods=n).mean()


def ibs(df: pd.DataFrame) -> pd.Series:
    return (df["c"] - df["l"]) / (df["h"] - df["l"])


# ---------------------------------------------------------------- mục 2: tín hiệu
@dataclass(frozen=True)
class Rule:
    """Tham số luật vào lệnh và SMA thoát; mặc định đúng spec."""
    side: int = 1           # +1 = buy, −1 = sell đối xứng
    rsi_level: float = 10
    down_days: int = 3
    trend_sma: int = 200
    exit_sma: int = 5
    use_ibs: bool = False


def signals(df: pd.DataFrame, rule: Rule = Rule()) -> pd.DataFrame:
    """Trả về bảng chỉ báo kèm cột trend và signal (xét lúc đóng nến)."""
    s, c = rule.side, df["c"]
    out = pd.DataFrame(index=df.index)
    out["sma_trend"] = sma(c, rule.trend_sma)
    out["sma_exit"] = sma(c, rule.exit_sma)
    out["rsi"] = rsi(c)
    out["atr"] = atr(df)
    out["ibs"] = ibs(df)
    out["trend"] = s * (c - out["sma_trend"]) > 0
    against = (s * c.diff() < 0).astype(float)
    streak = against.rolling(rule.down_days).sum() == rule.down_days
    r = out["rsi"] if s > 0 else 100 - out["rsi"]
    dip = (r < rule.rsi_level) | streak
    if rule.use_ibs:
        dip |= (out["ibs"] if s > 0 else 1 - out["ibs"]) < 0.2
    out["signal"] = out["trend"] & dip
    return out


# ---------------------------------------------------------------- mục 3 + 4: mô phỏng
@dataclass(frozen=True)
class Exit:
    """Cách thoát, cách vào và chi phí. Khoảng cách stop = 0 nghĩa là không có stop."""
    use_sma: bool = True
    stop_atr: float = 0.0
    stop_pct: float = 0.0
    rr: float = 0.0
    max_hold: int = 20
    entry: str = "close"          # close | next_open | next_close
    round_trip: float = 0.0002
    surcharge: float = 0.0        # phụ phí qua đêm, tỉ lệ một năm
    financing: bool = True        # False = bỏ hẳn phần lãi suất (hợp đồng tương lai)


def exit_a(**kw) -> Exit:
    return Exit(**kw)


def exit_b(stop_atr: float = 2.0, rr: float = 3.0, **kw) -> Exit:
    return Exit(**{**dict(use_sma=False, stop_atr=stop_atr, rr=rr, max_hold=250), **kw})


@njit(cache=True)
def _simulate(o, h, l, c, sma_exit, atr_, signal, side, mode, use_sma, stop_atr, stop_pct, rr, max_hold):
    n = len(c)
    rows = []
    i = 0
    while i < n:
        if not signal[i]:
            i += 1
            continue
        e = i if mode == 0 else i + 1
        if e >= n:
            break
        entry = o[e] if mode == 1 else c[e]
        dist = stop_atr * atr_[i] if stop_atr > 0 else stop_pct * entry
        if stop_atr > 0 and not dist > 0:  # ATR chưa đủ dữ liệu
            i += 1
            continue
        stop, target = entry - side * dist, entry + side * rr * dist
        has_stop, has_target = dist > 0, dist > 0 and rr > 0
        worst, worst_day = 0.0, e
        reason, price, j = 0, c[n - 1], n - 1
        k = e if mode == 1 else e + 1  # vào ở giá mở thì chính ngày đó đã có thể chạm stop
        while k < n:
            low = l[k] if side > 0 else h[k]
            high = h[k] if side > 0 else l[k]
            if has_stop and side * (o[k] - stop) <= 0:
                reason, price = 1, o[k]
            elif has_target and side * (o[k] - target) >= 0:
                reason, price = 2, o[k]
            elif has_stop and side * (low - stop) <= 0:
                reason, price = 3, stop
            elif has_target and side * (high - target) >= 0:
                reason, price = 4, target
            elif use_sma and side * (c[k] - sma_exit[k]) > 0:
                reason, price = 5, c[k]
            elif k - e >= max_hold:
                reason, price = 6, c[k]
            # thoát ở giá mở / giá stop: phần giá sau đó của ngày không còn ảnh hưởng tới lệnh
            seen = price if reason in (1, 2, 3) else low
            move = side * (seen / entry - 1)
            if move < worst:
                worst, worst_day = move, k
            if reason:
                j = k
                break
            k += 1
        rows.append((float(i), float(e), float(j), entry, price, dist, worst, float(worst_day), float(reason)))
        if reason == 0:
            break
        i = max(j, i + 1)
    return rows


COLS = ["i_signal", "i_entry", "i_exit", "entry", "exit", "risk", "mae", "i_mae", "reason"]


def fee_curve(df: pd.DataFrame, ex: Exit, side: int = 1) -> np.ndarray:
    """Phí giữ lệnh cộng dồn; phí của lệnh = F[ngày ra] − F[ngày vào]. Đêm k−1→k dùng lãi suất ngày k−1.

    Phía sell: không cộng lãi suất nhận được (thận trọng), chỉ tính phụ phí.
    """
    base = df["rate"].to_numpy() / 100 if ex.financing and side > 0 else np.zeros(len(df))
    daily = (base + ex.surcharge) / 252
    return np.concatenate([[0.0], np.cumsum(daily[:-1])])


def run(df: pd.DataFrame, rule: Rule = Rule(), ex: Exit = Exit(), signal=None, ind=None) -> pd.DataFrame:
    """Chạy luật, trả về bảng lệnh. `signal` thay tín hiệu của luật (dùng cho đối chứng)."""
    ind = signals(df, rule) if ind is None else ind
    sig = ind["signal"].to_numpy(bool) if signal is None else np.asarray(signal, bool)
    mode = {"close": 0, "next_open": 1, "next_close": 2}[ex.entry]
    a = {k: df[k].to_numpy(float) for k in "ohlc"}
    rows = _simulate(a["o"], a["h"], a["l"], a["c"], ind["sma_exit"].to_numpy(float), ind["atr"].to_numpy(float),
                     sig, rule.side, mode, ex.use_sma, float(ex.stop_atr), float(ex.stop_pct), float(ex.rr),
                     ex.max_hold) if sig.any() else []
    t = pd.DataFrame(rows, columns=COLS)
    for k in ("i_signal", "i_entry", "i_exit", "i_mae", "reason"):
        t[k] = t[k].astype(int)
    fees = fee_curve(df, ex, rule.side)
    t["days"] = t["i_exit"] - t["i_entry"]
    t["fee_hold"] = fees[t["i_exit"]] - fees[t["i_entry"]]
    t["ret"] = rule.side * (t["exit"] / t["entry"] - 1) - ex.round_trip - t["fee_hold"]
    t["R"] = np.where(t["risk"] > 0, t["ret"] * t["entry"] / t["risk"].where(t["risk"] > 0), np.nan)
    t["date_in"], t["date_out"] = df.index[t["i_entry"]], df.index[t["i_exit"]]
    t["date_mae"] = df.index[t["i_mae"]]
    t["closed"] = t["reason"] > 0
    t["why"] = t["reason"].map(REASONS)
    return t


# ---------------------------------------------------------------- đường vốn và số đo
def first_live(ind: pd.DataFrame) -> int:
    """Chỉ số ngày đầu tiên luật có thể phát tín hiệu (SMA xu hướng đã đủ dữ liệu)."""
    return int(np.argmax(ind["sma_trend"].notna().to_numpy()))


def equity(df: pd.DataFrame, trades: pd.DataFrame, ex: Exit = Exit(), side: int = 1, start: int = 0) -> pd.Series:
    """Đường vốn theo ngày từ ngày `start`, danh nghĩa mỗi lệnh = 1 × vốn lúc vào (gồm cả lệnh chưa đóng).

    Phí khứ hồi trừ lúc vào, phí giữ lệnh trừ mỗi ngày. Tiền nhàn rỗi không sinh lãi.
    """
    c, fees = df["c"].to_numpy(), fee_curve(df, ex, side)
    eq = np.ones(len(df))
    capital = 1.0
    prev_exit = 0
    for e, j, entry, price in zip(trades["i_entry"], trades["i_exit"], trades["entry"], trades["exit"]):
        eq[prev_exit:e] = capital
        k = np.arange(e, j + 1)
        mark = c[k].copy()
        mark[-1] = price
        path = 1 + side * (mark / entry - 1) - ex.round_trip - (fees[k] - fees[e])
        eq[e:j + 1] = capital * path  # lệnh cũ thoát đúng ngày e: phần lãi của nó đã nằm trong capital
        capital *= path[-1]
        prev_exit = j
    eq[prev_exit:] = capital
    return pd.Series(eq, index=df.index).iloc[start:]


def curve_stats(eq: pd.Series) -> dict:
    """Lãi kép/năm, sụt giảm lớn nhất (kèm ngày đỉnh, đáy, ngày về lại đỉnh), Sharpe theo ngày."""
    r = eq.pct_change().dropna()
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    dd = eq / eq.cummax() - 1
    low = dd.idxmin()
    peak = eq.loc[:low].idxmax()
    back = eq.loc[low:]
    back = back[back >= eq.loc[peak]]
    return {"cagr": (eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1, "years": years, "maxdd": dd.min(), "dd_peak": peak.date(),
            "dd_low": low.date(), "dd_back": back.index[0].date() if len(back) else None,
            "sharpe": r.mean() / r.std() * np.sqrt(252)}


def time_in_market(df: pd.DataFrame, trades: pd.DataFrame, start: int = 0) -> float:
    """Tỉ lệ số đêm có lệnh trên tổng số đêm kể từ `start`."""
    return trades["days"].sum() / (len(df) - 1 - start)


def stats(trades: pd.DataFrame, years: float) -> dict:
    """Số đo mục 5.1 trên các lệnh đã đóng; `years` = độ dài khoảng đo."""
    t = trades[trades["closed"]]
    if t.empty:
        return {"n": 0}
    r = t["ret"]
    win, loss = r[r > 0], r[r <= 0]
    avg_w, avg_l = win.mean() if len(win) else 0.0, loss.mean() if len(loss) else 0.0
    m = t["mae"].idxmin()
    out = {"n": len(t), "n_year": len(t) / years, "win": len(win) / len(t), "avg_win": avg_w, "avg_loss": avg_l,
           "payoff": avg_w / -avg_l if avg_l else np.inf, "exp": r.mean(),
           "pf": win.sum() / -loss.sum() if loss.sum() else np.inf, "days": t["days"].mean(), "worst": r.min(),
           "worst_date": t.loc[r.idxmin(), "date_in"].date(), "mae": t.loc[m, "mae"],
           "mae_date": t.loc[m, "date_mae"].date(), "sum": r.sum()}
    if t["risk"].gt(0).all():
        out |= {"R": t["R"].mean(), "R_year": t["R"].sum() / years}
    if t["reason"].isin([2, 4]).any():
        out["hit"] = t["reason"].isin([2, 4]).mean()
    return out


def years_live(df: pd.DataFrame, start: int = 0) -> float:
    return (df.index[-1] - df.index[start]).days / 365.25


def by_period(df: pd.DataFrame, trades: pd.DataFrame, start: int) -> pd.DataFrame:
    """Số đo theo giai đoạn, xếp lệnh theo ngày vào."""
    rows = []
    for a, b in PERIODS:
        lo = max(pd.Timestamp(a, 1, 1), df.index[start])
        hi = min(pd.Timestamp(b, 12, 31), df.index[-1])
        if lo < hi:
            t = trades[trades["date_in"].between(lo, hi)]
            rows.append({"period": f"{a}–{b}"} | stats(t, (hi - lo).days / 365.25))
    return pd.DataFrame(rows)


def by_year(df: pd.DataFrame, trades: pd.DataFrame, start: int) -> pd.DataFrame:
    """Theo năm (ngày vào): số lệnh, số thắng, tổng %, tổng R — gồm cả năm không có lệnh."""
    t = trades[trades["closed"]]
    g = t.groupby(t["date_in"].dt.year)
    out = pd.DataFrame({"n": g.size(), "wins": g["ret"].apply(lambda x: int((x > 0).sum())), "sum": g["ret"].sum(),
                        "sum_R": g["R"].sum(min_count=1)})
    out = out.reindex(range(df.index[start].year, df.index[-1].year + 1))
    out[["n", "wins", "sum"]] = out[["n", "wins", "sum"]].fillna(0)
    return out.astype({"n": int, "wins": int}).rename_axis("year")


# ---------------------------------------------------------------- mục 5.4, 5.8
def bootstrap_years(df, trades, start, col="ret", reps=10_000, seed=1) -> dict:
    """Lấy mẫu lại theo năm (cả năm trống): khoảng 5–95 % của trung bình mỗi lệnh."""
    t = trades[trades["closed"]]
    years = np.arange(df.index[start].year, df.index[-1].year + 1)
    g = t.groupby(t["date_in"].dt.year)[col]
    s, n = g.sum().reindex(years, fill_value=0).to_numpy(), g.size().reindex(years, fill_value=0).to_numpy()
    pick = np.random.default_rng(seed).integers(0, len(years), (reps, len(years)))
    m = s[pick].sum(1) / np.maximum(n[pick].sum(1), 1)
    return {"mean": t[col].mean(), "p5": np.quantile(m, .05), "p95": np.quantile(m, .95), "p_le0": (m <= 0).mean()}


def random_hold(df, trades, trend, ex: Exit = Exit(), reps=1000, seed=1) -> pd.DataFrame:
    """Đối chứng A: ngày vào ngẫu nhiên trong xu hướng, số ngày giữ lấy đúng bộ của luật (xáo trộn), không chồng nhau."""
    rng = np.random.default_rng(seed)
    c, fees, n = df["c"].to_numpy(), fee_curve(df, ex), len(df)
    days_ok = np.flatnonzero(np.asarray(trend, bool))
    hold = np.sort(trades.loc[trades["closed"], "days"].to_numpy())[::-1]
    out = []
    for _ in range(reps):
        busy = np.zeros(n, bool)  # busy[k]: đêm k→k+1 đã có lệnh
        rets = np.empty(len(hold))
        for q, d in enumerate(hold):  # xếp lệnh dài trước cho dễ đặt
            while True:
                e = days_ok[rng.integers(len(days_ok))]
                if e + d < n and not busy[e:e + d].any():
                    break
            busy[e:e + d] = True
            rets[q] = c[e + d] / c[e] - 1 - ex.round_trip - (fees[e + d] - fees[e])
        out.append((len(rets), (rets > 0).mean(), rets.mean(), np.nan, np.nan))
    return pd.DataFrame(out, columns=["n", "win", "exp", "R", "hit"])


def random_entry(df, ind, trades, ex: Exit, rule: Rule = Rule(), reps=1000, seed=1) -> pd.DataFrame:
    """Đối chứng B: mỗi ngày có xu hướng vào lệnh với xác suất p, cùng stop / đích; p chỉnh để số lệnh TB bằng luật."""
    rng = np.random.default_rng(seed)
    trend = ind["trend"].to_numpy(bool) & ind["atr"].notna().to_numpy()
    want = int(trades["closed"].sum())

    def once(p):
        t = run(df, rule, ex, signal=trend & (rng.random(len(df)) < p), ind=ind)
        return t[t["closed"]]

    lo, hi = 0.0, 1.0
    for _ in range(12):
        p = (lo + hi) / 2
        if np.mean([len(once(p)) for _ in range(40)]) < want:
            lo = p
        else:
            hi = p
    out = []
    for _ in range(reps):
        t = once((lo + hi) / 2)
        out.append((len(t), (t["ret"] > 0).mean(), t["ret"].mean(), t["R"].mean(), t["reason"].isin([2, 4]).mean()))
    return pd.DataFrame(out, columns=["n", "win", "exp", "R", "hit"])


def percentile(sample, value) -> float:
    """Phần trăm số lần ngẫu nhiên thấp hơn giá trị thật."""
    return 100 * float(np.mean(np.asarray(sample) < value))


# ---------------------------------------------------------------- hợp đồng NQ nối
def roll_days(index: pd.DatetimeIndex) -> np.ndarray:
    """Vị trí các ngày méo vì đổi hợp đồng: phiên đáo hạn (thứ Sáu thứ ba tháng 3/6/9/12, nghỉ lễ thì phiên liền
    trước) và phiên kế tiếp. Trong dữ liệu Yahoo, giá đóng phiên đáo hạn là giá tất toán, phiên sau nhảy sang hợp đồng mới."""
    out = []
    for y in range(index[0].year, index[-1].year + 1):
        for m in (3, 6, 9, 12):
            first = pd.Timestamp(y, m, 1)
            friday = first + pd.Timedelta(days=(4 - first.dayofweek) % 7 + 14)
            if index[0] <= friday <= index[-1]:
                k = index.searchsorted(friday, side="right") - 1
                out += [k] + ([k + 1] if k + 1 < len(index) else [])
    return np.array(out)


def back_adjust(nq: pd.DataFrame, ndx: pd.DataFrame) -> pd.DataFrame:
    """Bù giá hợp đồng NQ nối: bước nhảy = lợi suất 2 phiên quanh ngày đổi của NQ so với NDX, nhân vào phần giá trước đó.

    Giá đóng phiên đáo hạn (giá tất toán, chốt từ lúc mở cửa) giữ nguyên nên riêng phiên đó vẫn còn méo nhẹ.
    """
    ref = ndx["c"].reindex(nq.index, method="ffill").to_numpy()
    c, n = nq["c"].to_numpy(), len(nq)
    step = np.ones(n)
    for k in roll_days(nq.index)[1::2]:  # phiên đầu tiên của hợp đồng mới
        if 2 <= k < n:
            step[k] = (c[k] / c[k - 2]) / (ref[k] / ref[k - 2])
    later = np.append(np.cumprod(step[::-1])[::-1][1:], 1.0)  # tích các bước nhảy nằm sau mỗi ngày
    out = nq.copy()
    out[["o", "h", "l", "c"]] = nq[["o", "h", "l", "c"]].mul(later, axis=0)
    return out


def crosses(trades: pd.DataFrame, days: np.ndarray) -> np.ndarray:
    """Lệnh nào giữ qua ít nhất một ngày trong `days` (vào < ngày <= ra)."""
    d = np.sort(days)
    return np.searchsorted(d, trades["i_exit"], "right") > np.searchsorted(d, trades["i_entry"], "right")
