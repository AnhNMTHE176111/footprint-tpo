"""In mọi bảng của SPEC mục 5 và ghi ra research/out/*.csv.

    PYTHONIOENCODING=utf-8 python nq-swing/research/run_all.py
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import swing as sw  # noqa: E402

OUT = Path(__file__).parent / "out"
RULE = sw.Rule()
A = {"A không stop": sw.exit_a(), "A stop 3×ATR": sw.exit_a(stop_atr=3), "A stop 3 %": sw.exit_a(stop_pct=.03),
     "A stop 5 %": sw.exit_a(stop_pct=.05)}
B = {f"B {k}×ATR 1:{rr}": sw.exit_b(k, rr) for k in (1, 2, 3) for rr in (2, 3, 4)}
CORE = {k: (A | B)[k] for k in ("A không stop", "A stop 3×ATR", "B 2×ATR 1:3", "B 2×ATR 1:4")}
PCT = ["win", "avg_win", "avg_loss", "exp", "worst", "mae", "sum", "hit", "cagr", "maxdd", "in_market", "p5", "p95",
       "p_le0", "mean", "ctl_mean", "ctl_p5", "ctl_p95", "rule"]
NAMES = {"name": "bản", "n": "số lệnh", "n_year": "lệnh/năm", "win": "thắng %", "avg_win": "lãi TB %",
         "avg_loss": "lỗ TB %", "payoff": "lãi/lỗ", "exp": "kỳ vọng %", "pf": "hệ số LN", "days": "ngày giữ",
         "worst": "lỗ nặng nhất %", "worst_date": "ngày vào lệnh đó", "mae": "đi ngược xấu nhất %",
         "mae_date": "ngày xảy ra", "sum": "tổng %", "hit": "chạm đích %", "R_year": "R/năm", "sum_R": "tổng R",
         "period": "giai đoạn", "year": "năm", "wins": "thắng", "cagr": "lãi kép/năm %", "maxdd": "sụt giảm lớn nhất %",
         "dd_peak": "từ đỉnh", "dd_low": "đáy", "dd_back": "về lại đỉnh", "sharpe": "Sharpe", "years": "số năm",
         "in_market": "thời gian có lệnh %", "mean": "TB", "p5": "phân vị 5", "p95": "phân vị 95", "p_le0": "P(≤0) %",
         "metric": "số đo", "rule": "luật thật", "ctl_mean": "ngẫu nhiên TB", "ctl_p5": "ngẫu nhiên 5 %",
         "ctl_p95": "ngẫu nhiên 95 %", "pctile": "luật ở phân vị", "symbol": "mã"}


def show(title: str, rows, file: str) -> pd.DataFrame:
    """In bảng (tỉ lệ đổi sang %) và ghi bản số gốc ra CSV."""
    raw = pd.DataFrame(rows)
    raw.to_csv(OUT / f"{file}.csv", index=False, encoding="utf-8-sig")
    view = raw.copy()
    for col in PCT:
        if col in view:
            # riêng dòng đo bằng R thì không phải tỉ lệ phần trăm
            is_r = view["metric"].eq("R") if "metric" in view else pd.Series(False, index=view.index)
            view[col] = view[col].where(is_r & (col != "p_le0"), view[col] * 100)
    print(f"\n### {title}\n" + view.rename(columns=NAMES).to_string(index=False, float_format=lambda x: f"{x:.2f}",
                                                                   na_rep="–"))
    return raw


class Market:
    """Một nguồn dữ liệu cùng chỉ báo mặc định và ngày đầu có thể phát tín hiệu."""

    def __init__(self, symbol, df=None):
        self.symbol, self.df = symbol, sw.load(symbol) if df is None else df
        self.ind = sw.signals(self.df, RULE)
        self.start = sw.first_live(self.ind)
        self.years = sw.years_live(self.df, self.start)

    def trades(self, ex, rule=RULE):
        return sw.run(self.df, rule, ex, ind=self.ind if rule == RULE else None)

    def row(self, name, ex, rule=RULE):
        return {"name": name} | sw.stats(self.trades(ex, rule), self.years)


def main_tables(m: Market, skip_roll=False, exits=None, tag=""):
    """Mục 5.1 và 5.2."""
    rolls = sw.roll_days(m.df.index) if skip_roll else np.array([], int)
    name = m.symbol + (" — bỏ lệnh vắt qua ngày đổi hợp đồng" if skip_roll else "") + tag
    file = m.symbol + ("_boroll" if skip_roll else "") + ("_khongphi" if tag else "")
    rows, periods = [], []
    for label, ex in (exits or A | B).items():
        t = m.trades(ex)
        t = t[~sw.crosses(t, rolls)] if skip_roll else t
        rows.append({"name": label} | sw.stats(t, m.years))
        if label in CORE:
            periods.append(sw.by_period(m.df, t, m.start).assign(name=label))
            if not tag:
                y = sw.by_year(m.df, t, m.start).reset_index()
                show(f"5.2 {name} — {label}, theo năm", y, f"2_nam_{file}_{list(CORE).index(label)}")
                bad = y[y["sum"] < 0]
                print(f"Năm lỗ: {len(bad)}/{len(y)} → " + ", ".join(f"{a} ({b * 100:+.1f} %)" for a, b in
                                                                    zip(bad["year"], bad["sum"])))
    show(f"5.1 {name} ({m.df.index[m.start].date()} → {m.df.index[-1].date()})", rows, f"1_chinh_{file}")
    cols = ["name", "period", "n", "win", "exp", "pf", "sum", "worst", "R", "R_year", "hit"]
    show(f"5.2 {name}, theo giai đoạn", pd.concat(periods)[cols], f"2_giaidoan_{file}")


def equity_table(m: Market):
    """Mục 5.3."""
    rows = []
    for label, ex in CORE.items():
        t = m.trades(ex)
        eq = sw.equity(m.df, t, ex, start=m.start)
        rows.append({"name": label} | sw.curve_stats(eq) | {"in_market": sw.time_in_market(m.df, t, m.start)})
    c = m.df["c"].iloc[m.start:]
    rows.append({"name": "Mua-giữ (không vay)"} | sw.curve_stats(c / c.iloc[0]) | {"in_market": 1.0})
    # cùng cách tính phí với luật: trừ lãi suất mỗi ngày, để Sharpe hai bên so được với nhau
    fee = np.diff(sw.fee_curve(m.df, sw.Exit()))[m.start:]
    net = pd.Series(np.r_[1, np.cumprod(1 + c.pct_change().to_numpy()[1:] - fee)], index=c.index)
    rows.append({"name": "Mua-giữ, trừ phí giữ lệnh"} | sw.curve_stats(net) | {"in_market": 1.0})
    show(f"5.3 {m.symbol} — đường vốn theo ngày, danh nghĩa 1× vốn", rows, f"3_duongvon_{m.symbol}")


def control_table(m: Market, spans, reps=1000):
    """Mục 5.4, đo riêng cho từng khoảng năm trong `spans` (trống = toàn kỳ)."""
    rows = []
    for span in spans:
        a, b = span or (1900, 2100)
        cut = (m.df.index.year >= a) & (m.df.index.year <= b)
        for label in ("A không stop", "B 2×ATR 1:3"):
            ex, t = CORE[label], m.trades(CORE[label])
            t = t[cut[t["i_entry"]] & t["closed"]]
            if label.startswith("A"):
                s = sw.random_hold(m.df, t, m.ind["trend"] & cut, ex, reps)
            else:
                s = sw.random_entry(m.df, m.ind.assign(trend=m.ind["trend"] & cut), t, ex, reps=reps)
            real = {"n": len(t), "win": (t["ret"] > 0).mean(), "exp": t["ret"].mean(), "R": t["R"].mean(),
                    "hit": t["reason"].isin([2, 4]).mean()}
            for k in ("win", "exp") if label.startswith("A") else ("win", "hit", "exp", "R"):
                rows.append({"name": label + (f", {a}–{b}" if span else ""), "metric": k, "n": len(t),
                             "rule": real[k], "ctl_mean": s[k].mean(), "ctl_p5": s[k].quantile(.05),
                             "ctl_p95": s[k].quantile(.95), "pctile": sw.percentile(s[k], real[k]),
                             "n_ngẫu_nhiên": s["n"].mean()})
    show(f"5.4 {m.symbol} — đối chứng {reps} lần vào ngày ngẫu nhiên trong xu hướng", rows, f"4_doichung_{m.symbol}")


def neighbour_table(m: Market):
    """Mục 5.5: mỗi lần đổi một tham số, chỉ để xem có phẳng không."""
    grid = {"rsi_level": ("RSI <", (5, 10, 15, 20)), "down_days": ("số ngày giảm", (2, 3, 4)),
            "trend_sma": ("SMA xu hướng", (100, 150, 200, 250)), "exit_sma": ("SMA thoát", (3, 5, 8, 10))}
    for label in ("A không stop", "B 2×ATR 1:3"):
        rows = []
        for field, (text, values) in grid.items():
            if field == "exit_sma" and label.startswith("B"):
                continue  # cách thoát B không dùng SMA thoát
            for v in values:
                star = " *" if v == getattr(RULE, field) else ""
                rows.append(m.row(f"{text} {v}{star}", CORE[label], replace(RULE, **{field: v})))
        show(f"5.5 {m.symbol} — {label}, lân cận tham số (* = mặc định)", rows, f"5_lancan_{label[0]}")


def variant_table(m: Market):
    """Mục 5.6, 5.7 và độ nhạy phụ phí qua đêm."""
    rows = []
    for label, ex in CORE.items():
        rows += [m.row(f"{label} | mặc định", ex),
                 m.row(f"{label} | vào giá mở hôm sau", replace(ex, entry="next_open")),
                 m.row(f"{label} | vào trễ một ngày", replace(ex, entry="next_close")),
                 m.row(f"{label} | bản rộng có IBS", ex, replace(RULE, use_ibs=True)),
                 m.row(f"{label} | phụ phí 3 %/năm", replace(ex, surcharge=.03))]
    show(f"5.6 {m.symbol} — biến thể thực thi và phụ phí", rows, "6_bienthe")
    sell = replace(RULE, side=-1)
    show(f"5.7 {m.symbol} — phía sell đối xứng", [m.row(f"sell {k}", ex, sell) for k, ex in CORE.items()], "7_sell")


def confidence_table(m: Market):
    """Mục 5.8."""
    rows = []
    for since in (m.df.index[m.start].year, 2010):
        first = m.df.index.searchsorted(pd.Timestamp(since, 1, 1))
        for label, ex in CORE.items():
            t = m.trades(ex)
            t = t[t["i_entry"] >= first]
            for col in ["ret"] + (["R"] if ex.stop_atr else []):
                rows.append({"name": f"{label}, từ {since}", "metric": "R" if col == "R" else "exp"}
                            | sw.bootstrap_years(m.df, t, max(first, m.start), col))
    show(f"5.8 {m.symbol} — kỳ vọng mỗi lệnh (% hoặc R), lấy mẫu lại theo năm", rows, f"8_khoangtincay_{m.symbol}")


def main():
    OUT.mkdir(exist_ok=True)
    pd.set_option("display.width", 300)
    qqq, ndx, nq = Market("QQQ"), Market("NDX"), Market("NQ")
    main_tables(qqq)
    main_tables(ndx)
    main_tables(nq)
    main_tables(nq, skip_roll=True)
    adj = Market("NQ_bugia", sw.back_adjust(nq.df, ndx.df))
    main_tables(adj)
    # giá hợp đồng tương lai đã chứa sẵn phí giữ (chênh lệch so với chỉ số tan dần) nên bản này không trừ lãi suất nữa
    main_tables(adj, exits={k: replace(v, financing=False) for k, v in (A | B).items()}, tag=" — không trừ lãi suất")
    equity_table(qqq)
    control_table(qqq, [None, (2010, 2026)])
    control_table(ndx, [None, (1985, 1998), (1999, 2026)])
    neighbour_table(qqq)
    variant_table(qqq)
    confidence_table(qqq)
    for label, ex in CORE.items():
        qqq.trades(ex).to_csv(OUT / f"lenh_QQQ_{list(CORE).index(label)}.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
