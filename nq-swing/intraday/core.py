# -*- coding: utf-8 -*-
"""Bộ máy đo TRONG NGÀY trên nến 1 phút (CFD Nasdaq-100 của Dukascopy, giá BID).

Quy ước chung
- `t` = giây UTC lúc BẮT ĐẦU nến; ngày / phút New York đã tính giờ mùa hè Mỹ.
- Phiên chính New York = nến có phút 570..959 (09:30–16:00).
- Khớp lệnh theo hướng thận trọng: một nến chạm cả stop lẫn đích thì tính là stop.
- Ngày và giờ trả về là Timestamp New York không gắn múi giờ.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

_ROOT = Path(__file__).resolve().parents[1]
for _p in ("data", "ea"):
    if str(_ROOT / _p) not in sys.path:
        sys.path.append(str(_ROOT / _p))
import fetch_dukascopy as fd  # noqa: E402
from ea_ref import IsUsEarlyClose, IsUsHoliday, NthWeekday  # noqa: E402

OPEN_MIN, LAST_MIN = 570, 959
MIN_BARS = 370
COV_COLS = ["year", "co_du_lieu", "rong", "404", "thieu", "hong"]
REASONS = {1: "mở cửa vượt stop", 2: "mở cửa vượt đích", 3: "chạm stop", 4: "chạm đích", 5: "hết giờ"}
HIT_TARGET = (REASONS[2], REASONS[4])


# ---------------------------------------------------------------- dữ liệu
@dataclass
class M1:
    t: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray

    def __len__(self):
        return len(self.t)


def m1_path(symbol: str = "USATECHIDXUSD") -> Path:
    return fd.cache_dir() / "duka" / f"{symbol}_1m.npz"


def build_m1(symbol: str = "USATECHIDXUSD", scale: float = 1000, y0: int = 2012, y1: int = 2100) -> Path:
    """Gom các file ngày trong bộ đệm thô thành một file .npz; chạy lại được khi bộ đệm lớn thêm.

    Cột đếm: có dữ liệu | rỗng (0 byte hoặc toàn nến v == 0) | 404 | thiếu (chưa tải) | hỏng (không giải mã được).
    """
    root, parts, cov = fd.raw_dir(), [], {}
    for d in fd.trading_dates(y0, y1):
        cnt = cov.setdefault(d.year, dict.fromkeys(COV_COLS[1:], 0))
        path = root / fd.day_path(symbol, d)
        try:
            bars = fd.decode(path.read_bytes(), fd.utc_seconds(d), scale)
        except FileNotFoundError:
            cnt["404" if Path(str(path) + ".404").exists() else "thieu"] += 1
            continue
        except Exception as e:
            cnt["hong"] += 1
            print(f"file hỏng {path}: {e}")
            continue
        bars = bars[bars["v"] > 0]
        cnt["co_du_lieu" if len(bars) else "rong"] += 1
        parts.append(bars)
    bars = np.concatenate(parts) if parts else np.empty(0, fd.BAR_DTYPE)
    _, first = np.unique(bars["t"], return_index=True)  # xếp theo t, giữ bản ghi đầu khi trùng
    n_dup, bars = len(bars) - len(first), bars[first]

    table = pd.DataFrame.from_dict(cov, orient="index").rename_axis("year").reset_index()
    out = m1_path(symbol)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{symbol}_1m.tmp.npz")
    np.savez(tmp, coverage=table[COV_COLS].to_numpy("i8"), **{k: bars[k] for k in fd.BAR_DTYPE.names})
    os.replace(tmp, out)
    print(table.to_string(index=False))
    print(f"{symbol}: {len(bars)} nến, bỏ {n_dup} nến trùng, tổng ngày "
          + ", ".join(f"{k} {table[k].sum()}" for k in COV_COLS[1:]) + f" → {out}")
    return out


def load_m1(symbol: str = "USATECHIDXUSD") -> M1:
    with np.load(m1_path(symbol)) as z:
        return M1(*(z[k] for k in "tohlcv"))


def load_coverage(symbol: str = "USATECHIDXUSD") -> pd.DataFrame:
    """Bảng đếm ngày theo năm tại lần build_m1 gần nhất."""
    with np.load(m1_path(symbol)) as z:
        return pd.DataFrame(z["coverage"], columns=COV_COLS).set_index("year")


# ---------------------------------------------------------------- giờ New York và phiên
def _ny_seconds(t) -> np.ndarray:
    """Giây địa phương New York (đọc như thể là UTC). Luật giờ mùa hè từ 2007, giống IsUsDst của ea_ref."""
    t = np.asarray(t, "i8")
    if not t.size:
        return t
    y0, y1 = (int(x.astype("datetime64[s]").astype("datetime64[Y]").astype(int)) + 1970 for x in (t.min(), t.max()))
    edges = np.array([e for y in range(y0, y1 + 1)
                      for e in (NthWeekday(y, 3, 0, 2) * 86400 + 7 * 3600, NthWeekday(y, 11, 0, 1) * 86400 + 6 * 3600)])
    summer = np.searchsorted(edges, t, side="right") % 2 == 1
    return t - np.where(summer, 4 * 3600, 5 * 3600)


def ny_clock(t):
    """(ngày New York tính từ 1970-01-01 kiểu int32, phút trong ngày 0..1439 kiểu int16)."""
    ny = _ny_seconds(t)
    return (ny // 86400).astype("i4"), (ny % 86400 // 60).astype("i2")


def _ny_stamp(t) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(_ny_seconds(t).astype("datetime64[s]").astype("datetime64[ns]"))


def sessions(m1: M1) -> pd.DataFrame:
    """Mỗi dòng một phiên chính New York có trong dữ liệu. `i_prev_close` = −1 khi chưa có phiên ok nào trước đó."""
    day, minute = ny_clock(m1.t)
    idx = np.flatnonzero((minute >= OPEN_MIN) & (minute <= LAST_MIN))
    cols = ["i_open", "i_close", "n", "o", "h", "l", "c", "ok", "prev_c", "i_prev_close"]
    if not len(idx):
        return pd.DataFrame(columns=cols, index=pd.DatetimeIndex([], name="date"))
    d = day[idx]
    start = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
    end = np.r_[start[1:], len(idx)] - 1
    i0, i1, days = idx[start], idx[end], d[start]
    out = pd.DataFrame({
        "i_open": i0, "i_close": i1, "n": end - start + 1, "o": m1.o[i0],
        "h": np.maximum.reduceat(m1.h[idx], start), "l": np.minimum.reduceat(m1.l[idx], start), "c": m1.c[i1],
    }, index=pd.DatetimeIndex(days.astype("datetime64[D]").astype("datetime64[ns]"), name="date"))
    normal = np.array([not IsUsHoliday(int(x)) and not IsUsEarlyClose(int(x)) for x in days])
    out["ok"] = (normal & (out.index.dayofweek < 5) & (out["n"] >= MIN_BARS)
                 & (minute[i0] <= OPEN_MIN + 1) & (minute[i1] >= LAST_MIN - 1))
    out["prev_c"] = out["c"].where(out["ok"]).ffill().shift()
    out["i_prev_close"] = out["i_close"].where(out["ok"]).ffill().shift().fillna(-1).astype("i8")
    return out[cols]


def day_index(m1: M1, ses: pd.DataFrame) -> np.ndarray:
    """Với mỗi nến: số thứ tự dòng trong `ses` (được phép đã lọc bớt) nếu nến thuộc phiên đó, ngược lại −1."""
    out = np.full(len(m1), -1, "i4")
    for k, (a, b) in enumerate(zip(ses["i_open"], ses["i_close"])):
        out[a:b + 1] = k
    return out


# ---------------------------------------------------------------- mô phỏng
@njit(cache=True)
def _simulate(o, h, l, c, side, stop, target, i_last, is_stop, i_from, i_to, level):
    """Trả về (i_entry, i_exit, reason) và (entry, exit, mfe, mae theo điểm); i_entry = −1 nếu không khớp."""
    m = len(side)
    pos = np.full((m, 3), -1, np.int64)
    px = np.full((m, 4), np.nan)
    for j in range(m):
        s, st, tg, last = side[j], stop[j], target[j], i_last[j]
        if is_stop[j]:
            e = -1
            for k in range(i_from[j], min(i_to[j], last) + 1):
                if s * ((h[k] if s > 0 else l[k]) - level[j]) >= 0:
                    e = k
                    break
            if e < 0:
                continue
            entry = o[e] if s * (o[e] - level[j]) > 0 else level[j]
            k = e
        else:
            e = i_from[j]
            entry = c[e]
            k = e + 1
        mfe = mae = 0.0
        reason, price = 5, c[last]  # vào đúng nến i_last thì thoát ngay ở giá đóng
        while k <= last:
            low = l[k] if s > 0 else h[k]
            high = h[k] if s > 0 else l[k]
            hit = 0
            if k > e and s * (o[k] - st) <= 0:
                hit, price = 1, o[k]
            elif k > e and s * (o[k] - tg) >= 0:
                hit, price = 2, o[k]
            elif s * (low - st) <= 0:
                hit, price = 3, st
            elif s * (high - tg) >= 0:
                # khớp ở giá mở đã vượt đích: đích khớp ngay tại giá vào, không thể thoát ở giá xấu hơn
                hit, price = 4, tg if s * (tg - entry) > 0 else entry
            # nến thoát ở giá mở / ở stop: chỉ tính phần giá chắc chắn đã đi qua trước khi thoát
            if hit in (1, 2):
                best = worst = price
            elif hit == 3:
                best, worst = (o[k] if k > e else entry), st
            else:
                best, worst = (price if hit == 4 else high), low
            mfe = max(mfe, s * (best - entry))
            mae = max(mae, s * (entry - worst))
            if hit:
                reason = hit
                break
            k += 1
        if reason == 5:
            k, price = last, c[last]
        pos[j, 0], pos[j, 1], pos[j, 2] = e, k, reason
        px[j, 0], px[j, 1], px[j, 2], px[j, 3] = entry, price, mfe, mae
    return pos, px


def _column(orders, name, used, kind):
    """Lấy cột số; ô không dùng tới (thuộc kiểu vào lệnh kia) được phép trống."""
    if name not in orders:
        if used.any():
            raise ValueError(f"orders thiếu cột {name}")
        return np.zeros(len(orders), kind)
    x = orders[name].to_numpy(float)
    if np.isnan(x[used]).any():
        raise ValueError(f"cột {name} có ô trống")
    return np.where(used, x, 0).astype(kind)


def _check(bad, orders, message):
    if bad.any():
        raise ValueError(f"{message}: {bad.sum()} lệnh, ví dụ chỉ mục {list(orders.index[bad][:5])}")


def simulate(m1: M1, orders: pd.DataFrame, cost_pct: float = 0.0001) -> pd.DataFrame:
    """Mô phỏng từng lệnh độc lập; giữ nguyên chỉ mục và các cột của `orders`. Lệnh chờ không khớp thì không có dòng.

    Cột vào: side, stop, target, i_last, mode ('close': i | 'stop': i_from, i_to, level).
    `mfe_R`, `mae_R` đều là số không âm. `t_in`, `t_out` = lúc bắt đầu nến vào / nến thoát.
    """
    n, every = len(m1), np.ones(len(orders), bool)
    mode = orders["mode"].to_numpy(object)
    is_stop, is_close = mode == "stop", mode == "close"
    _check(~(is_stop | is_close), orders, "mode phải là 'close' hoặc 'stop'")
    side = _column(orders, "side", every, "i8")
    stop = _column(orders, "stop", every, "f8")
    target = orders["target"].to_numpy(float)
    i_last = _column(orders, "i_last", every, "i8")
    level = _column(orders, "level", is_stop, "f8")
    i_from = np.where(is_stop, _column(orders, "i_from", is_stop, "i8"), _column(orders, "i", is_close, "i8"))
    i_to = _column(orders, "i_to", is_stop, "i8")
    _check(np.abs(side) != 1, orders, "side phải là +1 hoặc −1")
    _check((i_from < 0) | (i_last < 0) | (i_last >= n) | (is_close & (i_from > i_last)), orders,
           "chỉ số nến nằm ngoài dữ liệu hoặc i > i_last")
    ref = level.copy()  # giá vào dự kiến
    ref[is_close] = m1.c[i_from[is_close]]
    _check(~(side * (ref - stop) > 0), orders, "stop không nằm phía lỗ của giá vào")
    _check(side * (target - ref) <= 0, orders, "đích không nằm phía lãi của giá vào")

    pos, px = _simulate(m1.o, m1.h, m1.l, m1.c, side, stop, target, i_last, is_stop, i_from, i_to, level)
    ok = pos[:, 0] >= 0
    (a, b, why), (entry, exit_, mfe, mae), side = pos[ok].T, px[ok].T, side[ok]
    risk = np.abs(entry - stop[ok])
    pnl = side * (exit_ - entry) - cost_pct * entry
    t_in = _ny_stamp(m1.t[a])
    res = dict(i_entry=a, i_exit=b, entry=entry, exit=exit_, reason=np.array([REASONS[x] for x in why], object),
               pnl=pnl, ret=pnl / entry, risk=risk, R=pnl / risk, mfe_R=mfe / risk, mae_R=mae / risk, t_in=t_in, t_out=_ny_stamp(m1.t[b]),
               date=t_in.normalize(), bars=b - a)
    out = orders[ok].copy()
    for k, x in res.items():
        out[k] = x
    return out


# ---------------------------------------------------------------- số đo
def _span(trades, span):
    if span is not None:
        return pd.Timestamp(span[0]).normalize(), pd.Timestamp(span[1]).normalize()
    return trades["date"].min(), trades["date"].max()


def _trading_days(start, end) -> int:
    if pd.isna(start):
        return 0
    return sum(not IsUsHoliday(d.toordinal() - 719163) for d in pd.bdate_range(start, end))


def summary(trades: pd.DataFrame, span=None) -> dict:
    """Số đo gọn. `span` = (đầu, cuối) để chia số lệnh mỗi ngày / mỗi năm; mặc định từ lệnh đầu tới lệnh cuối."""
    n, R = len(trades), trades["R"].to_numpy(float)
    start, end = _span(trades, span)
    days = _trading_days(start, end)
    years = ((end - start).days + 1) / 365.25 if days else np.nan
    win, loss = R[R > 0], R[R <= 0]
    mean = lambda x: float(x.mean()) if len(x) else np.nan  # noqa: E731
    return dict(
        n=n, per_day=n / days if days else np.nan, per_year=n / years if days else np.nan,
        win_pct=100 * mean(R > 0), target_pct=100 * mean(trades["reason"].isin(HIT_TARGET).to_numpy()),
        avg_R=mean(R), total_R=float(R.sum()), avg_win_R=mean(win), avg_loss_R=mean(loss),
        pf=float(win.sum() / -loss.sum()) if loss.sum() < 0 else (np.inf if len(win) else np.nan),
        exp_pct=100 * mean(trades["ret"].to_numpy(float)))


def by_span(trades: pd.DataFrame, spans: dict) -> pd.DataFrame:
    """Một dòng mỗi giai đoạn; hai đầu (start, end) đều tính vào."""
    rows = {}
    for name, sp in spans.items():
        a, b = _span(trades, sp)
        rows[name] = summary(trades[(trades["date"] >= a) & (trades["date"] <= b)], (a, b))
    return pd.DataFrame.from_dict(rows, orient="index")


def boot_blocks(trades: pd.DataFrame, col: str = "R", block: str = "M", reps: int = 10000, seed: int = 1,
                span=None) -> dict:
    """Lấy mẫu lại theo tháng lịch, kể cả tháng không có lệnh. Số đo = trung bình của `col` trên MỖI LỆNH."""
    if not len(trades):
        return dict(mean=np.nan, p5=np.nan, p95=np.nan, p_le0=np.nan)
    a, b = _span(trades, span)
    inside = trades[(trades["date"] >= a) & (trades["date"] <= b)]
    g = inside.groupby(inside["date"].dt.to_period(block))[col].agg(["sum", "count"])
    g = g.reindex(pd.period_range(a, b, freq=block), fill_value=0)
    pick = np.random.default_rng(seed).integers(0, len(g), (reps, len(g)))
    total, count = g["sum"].to_numpy(float)[pick].sum(1), g["count"].to_numpy()[pick].sum(1)
    x = total[count > 0] / count[count > 0]
    return dict(mean=float(inside[col].mean()), p5=float(np.percentile(x, 5)), p95=float(np.percentile(x, 95)),
                p_le0=float((x <= 0).mean()))
