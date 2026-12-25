"""Đợt 2 — khung ngày: mọi cách tăng số lệnh của luật mua khi giảm sâu (SPEC mục 8.1).

    python research/tang_so_lenh.py > research/out/tang_so_lenh.txt

Kỷ luật: chọn bản nới trên QQQ 1999–2012, kiểm ở QQQ 2013–2026, NDX 1985–1998, NQ 2013–2026 và các chỉ số khác.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import mo_lib as mo  # noqa: E402
from mo_lib import sw  # noqa: E402

COMBO = "*gốc (tăng) + gốc (giảm) + IBS<0,3 (tăng)"
WIDE_BOTH = "*gốc hoặc IBS<0,2, cả hai xu hướng"   # = EA bật cả InpUseIbs và InpBelowTrend
OTHERS = ["SPY", "DIA", "IWM", "GSPC", "DJI", "RUT", "DAX", "FTSE", "CAC", "N225", "HSI", "AXJO", "STOXX"]
SP500 = "SPY — S&P 500 (NGOÀI Nasdaq)"
SPANS = {"trước 1999": ("1900-01-01", "1998-12-31"), "1999–2012": mo.FIND, "2013–2026": mo.CHECK}


def load(symbol: str) -> pd.DataFrame:
    """Nến ngày đã điều chỉnh; mã ngoài bộ chính nằm ở data/moi (tải bằng data/fetch_yahoo.py). NQ thì bù giá chỗ nối."""
    if symbol == "NQ":
        return sw.back_adjust(sw.load("NQ"), sw.load("NDX"))
    if (sw.DATA_DIR / f"{symbol}_1d.csv").exists():
        return sw.load(symbol)
    df = sw._read(sw.DATA_DIR / "moi" / f"{symbol}_1d.csv")
    df = df[df["h"] != df["l"]]
    out = df[["o", "h", "l", "c"]].mul(df["adj"] / df["c"], axis=0)
    out["rate"] = sw._read(sw.DATA_DIR / "IRX_1d.csv")["c"].reindex(out.index, method="ffill").fillna(sw.DEFAULT_RATE)
    return out


def variants(df: pd.DataFrame, ind: pd.DataFrame) -> dict[str, pd.Series]:
    """Các điều kiện vào, xét lúc đóng nến ngày (chỉ dùng nến <= ngày đó). Tên có '*' = không lọc xu hướng."""
    c, rsi, ibs = df["c"], ind["rsi"], ind["ibs"]
    has = ind["sma_trend"].notna() & ind["atr"].notna()
    up = has & (c > ind["sma_trend"])
    dn = c < c.shift(1)
    dn2 = dn & dn.shift(1, fill_value=False)
    dn3 = dn2 & dn.shift(2, fill_value=False)
    base = (rsi < 10) | dn3
    return {
        "gốc: RSI2<10 hoặc 3 ngày giảm": up & base,
        "RSI2<15 hoặc 3 ngày giảm": up & ((rsi < 15) | dn3),
        "RSI2<20 hoặc 3 ngày giảm": up & ((rsi < 20) | dn3),
        "RSI2<25 hoặc 2 ngày giảm": up & ((rsi < 25) | dn2),
        "RSI2<30 hoặc 2 ngày giảm": up & ((rsi < 30) | dn2),
        "1 ngày giảm": up & dn,
        "IBS<0,2": up & (ibs < 0.2),
        "IBS<0,3": up & (ibs < 0.3),
        "IBS<0,3 và ngày giảm": up & (ibs < 0.3) & dn,
        "gốc hoặc IBS<0,2": up & (base | (ibs < 0.2)),
        "gốc hoặc IBS<0,3": up & (base | (ibs < 0.3)),
        "gốc hoặc RSI2<25 hoặc IBS<0,3": up & (base | (rsi < 25) | (ibs < 0.3)),
        "mọi ngày trong xu hướng tăng": up,
        "*gốc, cả hai xu hướng": has & base,
        "*gốc (tăng) + gốc (giảm) + IBS<0,3 (tăng)": has & (base | (up & (ibs < 0.3))),
        "*gốc hoặc IBS<0,3, cả hai xu hướng": has & (base | (ibs < 0.3)),
        "*mọi ngày": has,
        "*gốc hoặc IBS<0,2, cả hai xu hướng": has & (base | (ibs < 0.2)),
    }


BASE = "gốc: RSI2<10 hoặc 3 ngày giảm"
WIDE = "gốc hoặc IBS<0,2"            # đã có sẵn trong EA (InpUseIbs)
BOTH = "*gốc, cả hai xu hướng"


class M:
    def __init__(self, symbol: str):
        self.symbol, self.df = symbol, load(symbol)
        self.ind = sw.signals(self.df)
        self.v = variants(self.df, self.ind)
        self.fin = symbol != "NQ"

    def run(self, name: str, ex=None) -> pd.DataFrame:
        ex = sw.exit_a(financing=self.fin) if ex is None else ex
        t = sw.run(self.df, sw.Rule(), ex, signal=self.v[name].to_numpy(bool), ind=self.ind)
        return t[t["closed"]].reset_index(drop=True)

    def years(self, span) -> float:
        live = self.ind["sma_trend"].notna()
        return float((live & self.df.index.to_series().between(*span)).sum()) / 252


def row(m: M, t: pd.DataFrame, span) -> dict:
    t, y = mo.part(t, span), m.years(span)
    if len(t) < 5 or y < 1:
        return dict(n=len(t))
    r, w = t["ret"], t["ret"] > 0
    by = t.groupby(t["date_in"].dt.year)["ret"].sum()
    return dict(n=len(t), nam=len(t) / y, thang=100 * w.mean(), ty_le=r[w].mean() / -r[~w].mean() if (~w).any() else np.inf,
                kv=100 * r.mean(), tong_nam=100 * r.sum() / y, te=100 * r.min(), nam_lo=f"{int((by < 0).sum())}/{len(by)}",
                giu=t["days"].mean())


def show(d: dict) -> str:
    if d["n"] < 5 or "nam" not in d:
        return f"{d['n']} lệnh (quá ít)"
    return (f"{d['nam']:5.1f} lệnh/năm · thắng {d['thang']:4.1f} % · lãi:lỗ {d['ty_le']:.2f} · kỳ vọng {d['kv']:+.3f} % · "
            f"tổng {d['tong_nam']:+5.1f} %/năm · tệ nhất {d['te']:+5.1f} % · năm lỗ {d['nam_lo']} · giữ {d['giu']:.1f} ngày")


def added(m: M, name: str) -> pd.DataFrame:
    """Các lệnh của bản nới có ngày tín hiệu KHÔNG phải ngày tín hiệu của luật gốc."""
    t = m.run(name)
    return t[~m.v[BASE].to_numpy(bool)[t["i_signal"].to_numpy()]].reset_index(drop=True)


def boot_year(t: pd.DataFrame, span, reps=10_000, seed=1) -> float:
    """Xác suất kỳ vọng mỗi lệnh <= 0 khi lấy mẫu lại theo năm (gồm cả năm không có lệnh)."""
    years = np.arange(pd.Timestamp(span[0]).year, pd.Timestamp(span[1]).year + 1)
    g = t.groupby(t["date_in"].dt.year)["ret"]
    s, n = g.sum().reindex(years, fill_value=0).to_numpy(), g.size().reindex(years, fill_value=0).to_numpy()
    pick = np.random.default_rng(seed).integers(0, len(years), (reps, len(years)))
    return float((s[pick].sum(1) / np.maximum(n[pick].sum(1), 1) <= 0).mean())


def drawdown(m: M, t: pd.DataFrame, span) -> float:
    """Sụt giảm lớn nhất của đường vốn 1× danh nghĩa mỗi lệnh trong khoảng `span`."""
    eq = sw.equity(m.df, t, sw.exit_a(financing=m.fin)).loc[span[0]:span[1]]
    return float((eq / eq.cummax() - 1).min()) * 100


def pick_wide(m: M) -> str:
    """Luật chọn viết trước (SPEC 8.1): trong các bản CÓ lọc xu hướng, kỳ vọng >= 0,30 % thì lấy bản tổng %/năm cao nhất."""
    best, top = None, -np.inf
    for name in m.v:
        if name.startswith("*") or name == BASE:
            continue
        d = row(m, m.run(name), mo.FIND)
        if d.get("kv", 0) >= 0.30 and d["tong_nam"] > top:
            best, top = name, d["tong_nam"]
    return best


def night_split(m: M, name: str, span) -> str:
    """Sau ngày tín hiệu: lợi suất qua đêm (đóng → mở hôm sau) và trong ngày hôm sau (mở → đóng), chưa trừ phí."""
    c, o = m.df["c"], m.df["o"]
    s = m.v[name] & m.df.index.to_series().between(*span)
    out = [f"{s.sum() / m.years(span):5.1f} ngày/năm"]
    for label, x in (("qua đêm", o.shift(-1) / c - 1), ("trong ngày hôm sau", c.shift(-1) / o.shift(-1) - 1)):
        x = x[s].dropna()
        out.append(f"{label} {100 * x.mean():+.3f} % (thắng {100 * (x > 0).mean():4.1f} %, t = {x.mean() / x.std() * np.sqrt(len(x)):+.1f})")
    return " · ".join(out)


def bracket(m: M, name: str, span, k: float) -> str:
    t = mo.part(m.run(name, sw.exit_b(k, 2.0, financing=m.fin)), span)
    if len(t) < 5:
        return "quá ít"
    return f"{len(t) / m.years(span):4.1f} lệnh/năm, chạm đích {100 * t['reason'].isin([2, 4]).mean():4.1f} %, {t['R'].mean():+.2f} R"


def equity_table(names):
    """Đường vốn theo ngày trên toàn bộ dữ liệu của từng mã: 100 % vốn mỗi lệnh gốc, có / không lệnh mua thêm 100 % khi lỗ 1×ATR."""
    import vong_mua_them as vm
    for sym, m in mo.markets().items():
        start = sw.first_live(m.ind)
        v = variants(m.df, m.ind)
        print(f"## {sym} {m.df.index[start].date()} → {m.df.index[-1].date()}")
        for name in names:
            t = m.run(m.exit_a(), signal=v[name].to_numpy(bool))
            a = vm.add_on(m, t, 1.0)
            for plan, lots in (("không mua thêm", [(t, 1.0)]), ("có mua thêm   ", [(t, 1.0), (a, 1.0)])):
                eq = vm.curve(m, lots, start)
                st = sw.curve_stats(eq)
                yr = eq.resample("YE").last().pct_change().dropna()
                print(f"  {name:42s} {plan} {len(t) / st['years']:5.1f} lệnh/năm + {len(a) / st['years']:4.1f} mua thêm · lãi kép "
                      f"{100 * st['cagr']:5.1f} %/năm · sụt {100 * st['maxdd']:6.1f} % · Sharpe {st['sharpe']:.2f} · năm lỗ "
                      f"{int((yr < 0).sum())}/{len(yr)} · ngày tệ nhất {100 * eq.pct_change().min():+.1f} %")
        print()


def half_size_table():
    """Bỏ lọc xu hướng nhưng lệnh vào DƯỚI SMA200 chỉ dùng nửa khối lượng — so đường vốn với luật gốc trên toàn bộ dữ liệu."""
    import vong_mua_them as vm
    for sym, m in mo.markets().items():
        start = sw.first_live(m.ind)
        v = variants(m.df, m.ind)
        tb = m.run(m.exit_a(), signal=v[BASE].to_numpy(bool))
        ab = vm.add_on(m, tb, 1.0)
        t = m.run(m.exit_a(), signal=v[BOTH].to_numpy(bool))
        up = m.ind["trend"].to_numpy(bool)[t["i_signal"].to_numpy()]
        tu, td = t[up], t[~up]
        au, ad = vm.add_on(m, tu, 1.0), vm.add_on(m, td, 1.0)
        years = sw.years_live(m.df, start)
        print(f"## {sym} — lệnh dưới SMA200: {len(td) / years:.1f} lệnh/năm, kỳ vọng {100 * td['ret'].mean():+.2f} %; lệnh mua thêm của chúng: "
              f"{len(ad)} lệnh, kỳ vọng {100 * ad['ret'].mean():+.2f} %, thắng {100 * (ad['ret'] > 0).mean():.0f} %, tệ nhất {100 * ad['ret'].min():+.1f} %")
        plans = {"luật gốc": [(tb, 1.0)],
                 "luật gốc + mua thêm": [(tb, 1.0), (ab, 1.0)],
                 "thêm lệnh dưới SMA200, đủ khối lượng": [(tu, 1.0), (td, 1.0)],
                 "thêm lệnh dưới SMA200, NỬA khối lượng": [(tu, 1.0), (td, 0.5)],
                 "như trên + mua thêm (dưới SMA200: nửa)": [(tu, 1.0), (au, 1.0), (td, 0.5), (ad, 0.5)],
                 "đủ khối lượng + mua thêm": [(tu, 1.0), (au, 1.0), (td, 1.0), (ad, 1.0)]}
        for name, lots in plans.items():
            eq = vm.curve(m, lots, start)
            st = sw.curve_stats(eq)
            yr = eq.resample("YE").last().pct_change().dropna()
            print(f"  {name:40s} lãi kép {100 * st['cagr']:5.1f} %/năm · sụt {100 * st['maxdd']:6.1f} % · Sharpe {st['sharpe']:.2f} · "
                  f"năm lỗ {int((yr < 0).sum())}/{len(yr)} · ngày tệ nhất {100 * eq.pct_change().min():+.1f} %")
        print()


def quick_table(risk_usd: float = 25.0, account: float = 10_000.0):
    """Trả lời theo mẫu người dùng hỏi: số lệnh mỗi ngày, tỉ lệ thắng, lãi:lỗ, và tài khoản `account` $ với `risk_usd` $ mỗi lệnh
    thì trung bình mỗi tháng lãi bao nhiêu. Luật không có stop nên quy ước: khối lượng lệnh thường được chỉnh sao cho mức LỖ
    TRUNG BÌNH của một lệnh gốc đủ khối lượng = `risk_usd`; lệnh dưới SMA200 dùng nửa khối lượng đó."""
    import vong_mua_them as vm
    ms = {k: m for k, m in mo.markets().items() if k != "NDX"}
    try:
        ms[SP500] = mo.Market("SPY", load("SPY"))
    except FileNotFoundError:
        print("(thiếu data/moi/SPY_1d.csv — chạy data/fetch_yahoo.py để có thêm bảng S&P 500)\n")
    held = {}                                                 # mã → các ngày đang giữ lệnh gốc của bản 1.20
    for sym, m in ms.items():
        start = sw.first_live(m.ind)
        years = sw.years_live(m.df, start)
        v = variants(m.df, m.ind)
        up_at = m.ind["trend"].to_numpy(bool)
        tb = m.run(m.exit_a(), signal=v[BOTH].to_numpy(bool))
        held[sym] = (tb["date_in"], {d for e, j in zip(tb["i_entry"], tb["i_exit"]) for d in m.df.index[int(e):int(j) + 1]})
        print(f"## {sym} {m.df.index[start].date()} → {m.df.index[-1].date()} ({years:.1f} năm)")
        for name, key, below, add in (("luật gốc (bản 1.00)", BASE, 1.0, False), ("luật gốc + mua thêm (bản 1.10)", BASE, 1.0, True),
                                      ("+ lệnh dưới SMA200 nửa khối lượng (bản 1.20)", BOTH, 0.5, True),
                                      ("+ thêm điều kiện IBS < 0,2 (tuỳ chọn, kém chắc hơn)", WIDE_BOTH, 0.5, True)):
            t = m.run(m.exit_a(), signal=v[key].to_numpy(bool))
            w = np.where(up_at[t["i_signal"].to_numpy()], 1.0, below)
            unit = risk_usd / -t.loc[(t["ret"] <= 0) & (w == 1.0), "ret"].mean()      # danh nghĩa $ của một lệnh đủ khối lượng
            pnl = [w * unit * t["ret"].to_numpy()]
            if add:
                a = vm.add_on(m, t, 1.0)
                wa = pd.Series(w, index=t["date_in"]).reindex(a["base_date"]).to_numpy()
                pnl.append(wa * unit * a["ret"].to_numpy())
            x = np.concatenate(pnl)
            win = x > 0
            print(f"  {name:52s} {len(x) / years:5.1f} lệnh/năm = {len(x) / years / 252:.3f} lệnh/ngày · thắng {100 * win.mean():4.1f} % · "
                  f"lãi:lỗ {x[win].mean() / -x[~win].mean():.2f} · lãi TB {x.sum() / years / 12:+6.1f} $/tháng "
                  f"({100 * x.sum() / years / 12 / account:+.2f} %/tháng) · mỗi lệnh thường ≈ {unit:,.0f} $ danh nghĩa")
        print()
    if SP500 in held:
        print(f"Trùng nhau: {100 * overlap(held[SP500][0], held['QQQ'][1]):.0f} % lệnh gốc bản 1.20 trên S&P 500 vào đúng lúc đang "
              f"giữ lệnh Nasdaq (QQQ) — chạy cả hai thì số lệnh gấp đôi nhưng rủi ro dồn vào cùng những ngày đó.\n")


def overlap(dates_in: pd.Series, held_days: set) -> float:
    """Tỉ lệ lệnh (theo ngày vào) rơi vào ngày mà bên kia đang giữ lệnh."""
    since = min(held_days)
    d = dates_in[dates_in >= since]
    return float(d.isin(held_days).mean())


def short_rows(m: M, both: bool) -> pd.DataFrame:
    """Luật đối xứng phía sell: RSI(2) > 90 hoặc 3 ngày tăng liên tiếp, thoát khi đóng dưới SMA5.
    `both` = False: chỉ khi giá dưới SMA200 (đúng đối xứng); True: bỏ lọc xu hướng."""
    rule = sw.Rule(side=-1)
    ind = sw.signals(m.df, rule)
    has = ind["sma_trend"].notna() & ind["atr"].notna()
    r = 100 - ind["rsi"]
    up3 = (m.df["c"].diff() > 0).astype(float).rolling(3).sum() == 3
    sig = has & ((r < 10) | up3) & (True if both else ind["trend"])
    t = sw.run(m.df, rule, sw.exit_a(financing=m.fin), signal=sig.to_numpy(bool), ind=ind)
    return t[t["closed"]].reset_index(drop=True)


def short_table(q: M, ndx: M, nq: M):
    places = [("QQQ 1999–2012 (tìm)", q, mo.FIND), ("QQQ 2013–2026", q, mo.CHECK), ("NQ 2013–2026", nq, mo.CHECK),
              ("NDX 1985–1998", ndx, mo.OLD)]
    for label, both in (("sell khi tăng quá đà, chỉ khi giá dưới SMA200", False), ("sell khi tăng quá đà, cả hai xu hướng", True)):
        print(f"## {label}")
        for place, m, span in places:
            t = short_rows(m, both)
            print(f"  {place:20s} {show(row(m, t, span))} · xác suất ngẫu nhiên {boot_year(mo.part(t, span), span):.3f}")
        print()


def month_turn_rows(m: M) -> pd.DataFrame:
    """Hiệu ứng đầu tháng (SPEC 8.1): buy ở giá đóng ngày giao dịch áp chót của tháng, thoát ở giá đóng ngày giao dịch thứ 3
    tháng sau. Chỉ dùng lịch: ngày áp chót được biết trước nên không nhìn trước giá."""
    c, idx = m.df["c"].to_numpy(), m.df.index
    fees = sw.fee_curve(m.df, sw.exit_a(financing=m.fin))
    ym = idx.year * 12 + idx.month
    live = m.ind["sma_trend"].notna().to_numpy()             # cùng khoảng thời gian với các bảng khác
    last = np.flatnonzero(ym[1:] != ym[:-1])                 # vị trí ngày giao dịch cuối mỗi tháng
    rows = [dict(i_signal=e, i_entry=e, i_exit=j, date_in=idx[e], days=j - e,
                 ret=c[j] / c[e] - 1 - 0.0002 - (fees[j] - fees[e]))
            for e, j in ((k - 1, k + 3) for k in last) if e >= 0 and j < len(c) and live[e]]
    return pd.DataFrame(rows)


def month_turn_table(q: M, ndx: M, nq: M):
    for place, m, span in [("QQQ 1999–2012 (tìm)", q, mo.FIND), ("QQQ 2013–2026", q, mo.CHECK), ("NQ 2013–2026", nq, mo.CHECK),
                           ("NDX 1985–1998", ndx, mo.OLD)]:
        t = mo.part(month_turn_rows(m), span)
        c = m.df["c"].loc[span[0]:span[1]]
        drift = float((c.shift(-4) / c - 1).mean())           # lợi suất 4 phiên trung bình của cùng giai đoạn
        ex = t.assign(ret=t["ret"] - drift)
        print(f"  {place:20s} {len(t) / m.years(span):4.1f} lệnh/năm · thắng {100 * (t['ret'] > 0).mean():4.1f} % · kỳ vọng "
              f"{100 * t['ret'].mean():+.3f} % · 4 phiên bất kỳ {100 * drift:+.3f} % · phần hơn {100 * ex['ret'].mean():+.3f} % · "
              f"xác suất ngẫu nhiên của phần hơn {boot_year(ex, span):.3f}")
    print()


def main():
    q, ndx, nq = M("QQQ"), M("NDX"), M("NQ")
    print("# 1. Bậc thang nới điều kiện — QQQ 1999–2012 (giai đoạn tìm), thoát khi hồi, mỗi lúc một lệnh\n")
    for name in q.v:
        print(f"{name:42s} {show(row(q, q.run(name), mo.FIND))}")
    chosen = pick_wide(q)
    print(f"\nLuật chọn (kỳ vọng >= 0,30 %, tổng %/năm cao nhất, có lọc xu hướng) → **{chosen}**")

    print("\n# 2. Kiểm ba bản nới ở nơi chưa nhìn\n")
    places = [("QQQ 1999–2012 (tìm)", q, mo.FIND), ("QQQ 2013–2026", q, mo.CHECK), ("NQ 2013–2026", nq, mo.CHECK),
              ("NDX 1985–1998", ndx, mo.OLD)]
    for name in dict.fromkeys([BASE, chosen, WIDE, BOTH, COMBO]):
        print(f"## {name}")
        for label, m, span in places:
            t = m.run(name)
            line = f"  {label:20s} {show(row(m, t, span))} · sụt vốn {drawdown(m, t, span):+.1f} %"
            if name != BASE:
                a = mo.part(added(m, name), span)
                line += (f"\n  {'':20s} phần lệnh thêm: {len(a)} lệnh, kỳ vọng {100 * a['ret'].mean():+.3f} %, "
                         f"xác suất ngẫu nhiên {boot_year(a, span):.3f}, tệ nhất {100 * a['ret'].min():+.1f} %")
            print(line)
        print()

    print("# 3. Cùng luật trên chỉ số khác (thoát khi hồi) — kỳ vọng % mỗi lệnh / số lệnh mỗi năm\n")
    for name in dict.fromkeys([BASE, chosen, WIDE, BOTH, COMBO]):
        print(f"## {name}")
        for sym in ["QQQ"] + OTHERS:
            try:
                m = q if sym == "QQQ" else M(sym)
            except FileNotFoundError:
                print(f"  {sym:6s} thiếu file data/moi/{sym}_1d.csv (chạy data/fetch_yahoo.py)")
                continue
            cells = []
            for label, span in SPANS.items():
                d = row(m, m.run(name), span)
                cells.append(f"{label}: {d['kv']:+.2f} % × {d['nam']:4.1f}" if "kv" in d else f"{label}: —")
            print(f"  {sym:6s} " + " | ".join(cells))
        print()

    print("# 4. Lợi nhuận sau ngày tín hiệu nằm ở đâu: qua đêm hay trong ngày (QQQ, chưa trừ phí)\n")
    for name in [BASE, "IBS<0,2", "IBS<0,3", "1 ngày giảm", "mọi ngày trong xu hướng tăng", "*mọi ngày"]:
        for label, span in (("1999–2012", mo.FIND), ("2013–2026", mo.CHECK)):
            print(f"{name:32s} {label}: {night_split(q, name, span)}")

    print("\n# 5. Stop k×ATR + đích 2R trên nến ngày (QQQ) — 33,3 % là mức không có lợi thế\n")
    for name in [BASE, WIDE, "IBS<0,3", "mọi ngày trong xu hướng tăng"]:
        for label, span in (("1999–2012", mo.FIND), ("2013–2026", mo.CHECK)):
            print(f"{name:32s} {label}: " + " | ".join(f"k={k}: {bracket(q, name, span, k)}" for k in (1.0, 1.5, 2.0)))

    print("\n# 6. Đường vốn theo ngày — rủi ro của từng bản nới (không đòn bẩy: mỗi lệnh 100 % vốn)\n")
    equity_table(dict.fromkeys([BASE, WIDE, chosen, BOTH, COMBO]))


if __name__ == "__main__":
    main()

    print("# 7. Lệnh dưới SMA200 với nửa khối lượng (100 % vốn mỗi lệnh thường, 50 % mỗi lệnh dưới SMA200)\n")
    half_size_table()

    print("# 8. Bảng trả lời nhanh: tài khoản 10.000 $, mỗi lệnh 25 $ (= mức lỗ trung bình của một lệnh gốc)\n")
    quick_table()

    print("# 9. Phía sell — luật đối xứng (RSI2 > 90 hoặc 3 ngày tăng, thoát khi đóng dưới SMA5)\n")
    short_table(M("QQQ"), M("NDX"), M("NQ"))

    print("# 10. Hiệu ứng đầu tháng — buy đóng cửa ngày áp chót của tháng, thoát đóng cửa ngày thứ 3 tháng sau\n")
    month_turn_table(M("QQQ"), M("NDX"), M("NQ"))
