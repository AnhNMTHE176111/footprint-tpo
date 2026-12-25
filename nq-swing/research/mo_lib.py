"""Thư viện mổ lệnh thua: đặc điểm lúc vào, đường đi của từng lệnh, chia giai đoạn tìm giả thuyết / kiểm.

Kỷ luật: giả thuyết chỉ được rút từ giai đoạn TÌM (QQQ 1999–2012). Ba nơi kiểm không được nhìn khi đặt giả thuyết:
QQQ 2013–2026, NDX 1985–1998, và NQ đã bù giá 2013–2026 (cùng thời gian với QQQ, chỉ để chắc là mang được sang
hợp đồng tương lai / CFD).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import swing as sw  # noqa: E402

FIND = ("1999-01-01", "2012-12-31")
CHECK = ("2013-01-01", "2026-12-31")
OLD = ("1985-01-01", "1998-12-31")
OUT = Path(__file__).parent / "out"


# ---------------------------------------------------------------- đặc điểm lúc vào (chỉ dùng nến <= ngày tín hiệu)
def features(df: pd.DataFrame, ind: pd.DataFrame, vix: pd.Series | None = None) -> pd.DataFrame:
    c, o, h, l, atr = df["c"], df["o"], df["h"], df["l"], ind["atr"]
    s200, s50, s20 = ind["sma_trend"], sw.sma(c, 50), sw.sma(c, 20)
    f = pd.DataFrame(index=df.index)
    f["cach_sma200"] = c / s200 - 1                     # giá cách SMA200 bao xa
    f["doc_sma200"] = s200 / s200.shift(20) - 1         # SMA200 dốc lên bao nhiêu trong 20 ngày
    f["cach_sma50"] = c / s50 - 1
    f["sma50_tren_200"] = s50 / s200 - 1
    f["cach_sma20"] = c / s20 - 1
    f["tu_dinh20"] = c / h.rolling(20).max() - 1        # đã rơi bao nhiêu từ đỉnh 20 ngày
    f["tu_dinh250"] = c / h.rolling(250).max() - 1
    f["giam1_atr"] = (c - c.shift(1)) / atr
    f["giam3_atr"] = (c - c.shift(3)) / atr
    f["rsi2"] = ind["rsi"]
    f["ibs"] = ind["ibs"]
    f["atr_pct"] = atr / c
    f["atr_so_1nam"] = f["atr_pct"] / f["atr_pct"].rolling(250).median()   # biên độ so với trung vị 1 năm của chính nó
    f["atr_so_3thang"] = f["atr_pct"] / f["atr_pct"].rolling(60).median()
    f["bien_do_ngay"] = (h - l) / atr
    f["gap_atr"] = (o - c.shift(1)) / atr
    f["loi_20ngay"] = c / c.shift(20) - 1
    f["loi_60ngay"] = c / c.shift(60) - 1
    f["so_ngay_giam"] = (c < c.shift(1)).astype(int).groupby((c >= c.shift(1)).cumsum()).cumsum()
    if vix is not None:
        v = vix.reindex(df.index, method="ffill")
        f["vix"] = v
        f["vix_so_1nam"] = v / v.rolling(250).median()
    return f


def load_vix() -> pd.Series:
    return sw._read(sw.DATA_DIR / "VIX_1d.csv")["c"]


class Market:
    """Một nguồn giá + chỉ báo + đặc điểm; `financing=False` cho hợp đồng tương lai đã bù giá."""

    def __init__(self, symbol: str, df: pd.DataFrame | None = None, financing: bool = True):
        self.symbol, self.financing = symbol, financing
        self.df = sw.load(symbol) if df is None else df
        self.ind = sw.signals(self.df)
        self.f = features(self.df, self.ind, load_vix())
        self.c = self.df["c"].to_numpy()
        self.sig = self.ind["signal"].to_numpy(bool)

    def exit_a(self, **kw):
        return sw.exit_a(financing=self.financing, **kw)

    def exit_b(self, k=2.0, rr=3.0, **kw):
        return sw.exit_b(k, rr, financing=self.financing, **kw)

    def run(self, ex, signal=None, ind=None) -> pd.DataFrame:
        """Bảng lệnh đã đóng, kèm đặc điểm lúc tín hiệu và đường đi của lệnh."""
        t = sw.run(self.df, sw.Rule(), ex, signal=self.sig if signal is None else signal,
                   ind=self.ind if ind is None else ind)
        t = t[t["closed"]].reset_index(drop=True)
        t = t.join(self.f.iloc[t["i_signal"].to_numpy()].reset_index(drop=True))
        return t.join(path(self.df, self.ind, t))

    def ind_exit_below_trend(self) -> pd.DataFrame:
        """Bản chỉ báo để cách thoát A thoát thêm khi đóng cửa DƯỚI SMA200 (xu hướng không còn)."""
        ind = self.ind.copy()
        ind.loc[self.df["c"] < ind["sma_trend"], "sma_exit"] = -np.inf   # C > −inf: luôn thoát
        return ind


def markets() -> dict:
    ndx = sw.load("NDX")
    return {"QQQ": Market("QQQ"), "NDX": Market("NDX", ndx),
            "NQ": Market("NQ", sw.back_adjust(sw.load("NQ"), ndx), financing=False)}


def part(t: pd.DataFrame, span) -> pd.DataFrame:
    return t[t["date_in"].between(*span)]


# ---------------------------------------------------------------- đường đi của từng lệnh
def path(df: pd.DataFrame, ind: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Cho mỗi lệnh: lãi cao nhất trước khi thoát, ngày chạm đáy, có đóng dưới SMA200 không, lãi lỗ sau 1/2/3/5 ngày."""
    c, h, l, o = (df[k].to_numpy() for k in "chlo")
    s200, atr = ind["sma_trend"].to_numpy(), ind["atr"].to_numpy()
    rows = []
    for e, j, entry, s in zip(t["i_entry"], t["i_exit"], t["entry"], t["i_signal"]):
        k = np.arange(e + 1, j + 1)
        if len(k) == 0:
            rows.append(dict(mfe=0.0, i_mfe=e, day_low=0, below200=False, gap_min=0.0, r1=np.nan, r2=np.nan, r3=np.nan,
                             r5=np.nan, mfe_atr=0.0, low_before_mfe=0.0))
            continue
        hi = h[k] / entry - 1
        lo = l[k] / entry - 1
        im = int(np.argmax(hi))
        row = dict(mfe=max(hi.max(), 0.0), i_mfe=int(k[im]), day_low=int(np.argmin(lo)) + 1,
                   below200=bool((c[k] < s200[k]).any()), gap_min=float(((o[k] - c[k - 1]) / atr[s]).min()),
                   mfe_atr=max(hi.max(), 0.0) * entry / atr[s], low_before_mfe=float(min(lo[:im + 1].min(), 0.0)))
        for d in (1, 2, 3, 5):
            row[f"r{d}"] = c[min(e + d, j)] / entry - 1 if e + d <= j else np.nan
        rows.append(row)
    return pd.DataFrame(rows, index=t.index)


# ---------------------------------------------------------------- số đo gọn
def sa(t: pd.DataFrame) -> dict:
    """Cách thoát A: số lệnh, thắng %, kỳ vọng %, hệ số lợi nhuận, tổng %, lỗ nặng nhất %, ngày giữ."""
    if len(t) == 0:
        return dict(n=0)
    r = t["ret"]
    loss = -r[r <= 0].sum()
    return dict(n=len(t), thang=100 * (r > 0).mean(), kv=100 * r.mean(), hsln=r[r > 0].sum() / loss if loss else np.inf,
                tong=100 * r.sum(), te_nhat=100 * r.min(), ngay=t["days"].mean())


def sb(t: pd.DataFrame) -> dict:
    """Cách thoát B: số lệnh, chạm đích %, R trung bình, tổng R, hệ số lợi nhuận, ngày giữ."""
    if len(t) == 0:
        return dict(n=0)
    r = t["R"]
    loss = -r[r <= 0].sum()
    return dict(n=len(t), dich=100 * t["reason"].isin([2, 4]).mean(), R=r.mean(), tong_R=r.sum(),
                hsln=r[r > 0].sum() / loss if loss else np.inf, ngay=t["days"].mean())


def fmt(d: dict) -> str:
    if not d.get("n"):
        return "0 lệnh"
    if "thang" in d:
        return (f"{d['n']:>3} lệnh · thắng {d['thang']:4.1f} % · kỳ vọng {d['kv']:+.2f} % · hệ số LN {d['hsln']:.2f} · "
                f"tổng {d['tong']:+6.1f} % · lỗ nặng nhất {d['te_nhat']:+.1f} % · {d['ngay']:.1f} ngày")
    return (f"{d['n']:>3} lệnh · chạm đích {d['dich']:4.1f} % · {d['R']:+.2f} R/lệnh · tổng {d['tong_R']:+6.1f} R · "
            f"hệ số LN {d['hsln']:.2f} · {d['ngay']:.0f} ngày")


def perm_p(a, b, reps=20_000, seed=7) -> float:
    """Xác suất một phía: xáo nhãn ngẫu nhiên vẫn cho trung bình(a) − trung bình(b) lớn bằng mức đo được."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return np.nan
    x, n, real = np.r_[a, b], len(a), a.mean() - b.mean()
    rng = np.random.default_rng(seed)
    idx = np.argsort(rng.random((reps, len(x))), axis=1)[:, :n]
    ma = x[idx].mean(1)
    mb = (x.sum() - ma * n) / (len(x) - n)
    return float((ma - mb >= real).mean())


def tercile(t: pd.DataFrame, col: str, value: str, good) -> dict | None:
    """Chia 3 nhóm theo `col`: mỗi nhóm trả (tỉ lệ `good`, trung bình `value`)."""
    x = t[col]
    ok = x.notna()
    if ok.sum() < 30:
        return None
    try:
        q = pd.qcut(x[ok], 3, labels=False, duplicates="drop")
    except ValueError:
        return None
    if q.nunique() < 3:
        return None
    g = pd.DataFrame({"q": q, "good": good[ok], "v": t.loc[ok, value]}).groupby("q").agg(n=("v", "size"),
                                                                                         good=("good", "mean"), v=("v", "mean"))
    cuts = x[ok].quantile([1 / 3, 2 / 3]).to_numpy()
    return dict(col=col, cut1=cuts[0], cut2=cuts[1], low=g.iloc[0], mid=g.iloc[1], high=g.iloc[2])


# ---------------------------------------------------------------- mô phỏng B có biến thể (dời stop / thoát theo thời gian)
def sim_b(m: Market, signal=None, k=2.0, rr=3.0, max_hold=250, be_at=0.0, be_to=0.0, time_days=0, time_min=0.0,
          exit_below_trend=False) -> pd.DataFrame:
    """Cách thoát B viết lại bằng Python để thử biến thể. Mặc định (không biến thể) phải trùng engine.

    be_at > 0: khi giá ĐÓNG CỬA đã lãi >= be_at × R thì từ ngày hôm sau stop dời lên giá vào + be_to × R.
    time_days > 0: tới ngày thứ time_days mà giá đóng chưa lãi >= time_min × R thì thoát ở giá đóng.
    exit_below_trend: thoát ở giá đóng khi đóng dưới SMA200.
    """
    df, ind = m.df, m.ind
    o, h, l, c = (df[x].to_numpy() for x in "ohlc")
    atr, s200 = ind["atr"].to_numpy(), ind["sma_trend"].to_numpy()
    sig = m.sig if signal is None else np.asarray(signal, bool)
    fees = sw.fee_curve(df, m.exit_b(k, rr))
    rows, i, n = [], 0, len(c)
    while i < n:
        if not sig[i] or not atr[i] > 0:
            i += 1
            continue
        entry, dist = c[i], k * atr[i]
        stop, target = entry - dist, entry + rr * dist
        reason, price, j = 0, c[-1], n - 1
        for q in range(i + 1, n):
            if o[q] <= stop:
                reason, price = 1, o[q]
            elif o[q] >= target:
                reason, price = 2, o[q]
            elif l[q] <= stop:
                reason, price = 3, stop
            elif h[q] >= target:
                reason, price = 4, target
            elif exit_below_trend and c[q] < s200[q]:
                reason, price = 7, c[q]
            elif time_days and q - i >= time_days and c[q] < entry + time_min * dist and stop < entry:
                reason, price = 8, c[q]
            elif q - i >= max_hold:
                reason, price = 6, c[q]
            if reason:
                j = q
                break
            if be_at > 0 and c[q] >= entry + be_at * dist:
                stop = max(stop, entry + be_to * dist)
        if reason == 0:
            break
        ret = price / entry - 1 - 0.0002 - (fees[j] - fees[i])
        rows.append(dict(i_signal=i, i_entry=i, i_exit=j, entry=entry, exit=price, risk=dist, reason=reason, days=j - i,
                         ret=ret, R=ret * entry / dist, date_in=df.index[i], date_out=df.index[j], closed=True))
        i = max(j, i + 1)
    t = pd.DataFrame(rows)
    return t.join(m.f.iloc[t["i_signal"].to_numpy()].reset_index(drop=True)) if len(t) else t
