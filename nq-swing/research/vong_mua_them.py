"""Sau khi vòng A5 được giữ: đo kỹ lệnh mua thêm — lân cận ngưỡng, lần mua thêm thứ hai, đường vốn theo ngày.

    PYTHONIOENCODING=utf-8 python nq-swing/research/vong_mua_them.py
"""
import numpy as np
import pandas as pd

import mo_lib as mo
from mo_lib import sw

pd.set_option("display.width", 250)
PLACES = [("TÌM  QQQ 1999–2012", "QQQ", mo.FIND), ("KIỂM QQQ 2013–2026", "QQQ", mo.CHECK), ("KIỂM NDX 1985–1998", "NDX", mo.OLD),
          ("      NQ  2013–2026", "NQ", mo.CHECK)]


def add_on(m, t, k, after=None):
    """Lệnh mua thêm ở giá đóng ngày đầu tiên lệnh gốc lỗ >= k × ATR (ATR của ngày tín hiệu). Thoát cùng lệnh gốc."""
    atr = m.ind["atr"].to_numpy()
    fees = sw.fee_curve(m.df, m.exit_a())
    rows = []
    for _, x in t.iterrows():
        e, j = int(x.i_entry), int(x.i_exit)
        for q in range(e + 1, j):
            if m.c[q] <= x.entry - k * atr[int(x.i_signal)]:
                rows.append(dict(i_entry=q, i_exit=j, entry=m.c[q], exit=x.exit, date_in=m.df.index[q], days=j - q,
                                 ret=x.exit / m.c[q] - 1 - 0.0002 - (fees[j] - fees[q]), base_ret=x.ret, base_date=x.date_in))
                break
    cols = ["i_entry", "i_exit", "entry", "exit", "date_in", "days", "ret", "base_ret", "base_date"]
    return pd.DataFrame(rows, columns=cols)


def curve(m, lots, start):
    """Đường vốn theo ngày. `lots` = [(bảng lệnh, tỉ lệ danh nghĩa so với vốn lúc vào)]. Vào ở giá đóng; ngày ra tính theo
    giá thoát thật của lệnh (giá đóng, hoặc giá stop nếu dính stop)."""
    c, n = m.c, len(m.c)
    night = np.diff(sw.fee_curve(m.df, m.exit_a()), prepend=0.0)   # phí đêm d−1 → d
    buys = {}
    for t, w in lots:
        for e, j, px in zip(t["i_entry"], t["i_exit"], t["exit"]):
            buys.setdefault(int(e), []).append((w, int(j), float(px)))
    eq, open_ = np.ones(n), []                                      # open_: [số đơn vị, ngày ra, giá ra]
    for d in range(1, n):
        eq[d] = eq[d - 1] + sum(u * ((px if j == d else c[d]) - c[d - 1]) - u * c[d - 1] * night[d] for u, j, px in open_)
        open_ = [x for x in open_ if x[1] != d]
        for w, j, px in buys.get(d, []):
            eq[d] -= 0.0002 * w * eq[d]
            open_.append((w * eq[d] / c[d], j, px))
    return pd.Series(eq, index=m.df.index).iloc[start:]


def expo(m, lots, start):
    """Tỉ lệ số đêm có lệnh và mức danh nghĩa lớn nhất (bội số vốn, xấp xỉ theo trọng số lúc vào)."""
    w = np.zeros(len(m.c))
    for t, x in lots:
        for e, j in zip(t["i_entry"], t["i_exit"]):
            w[int(e):int(j)] += x
    w = w[start:]
    return (w > 0).mean(), w.max()


def main():
    mk = mo.markets()

    print("=" * 118 + "\n1. LÂN CẬN NGƯỠNG MUA THÊM (đã chốt 1×ATR từ giai đoạn TÌM; bảng này chỉ để xem có phẳng không)")
    for label, sym, span in PLACES:
        m = mk[sym]
        t = mo.part(m.run(m.exit_a()), span)
        print(f"  {label} | lệnh gốc: {mo.fmt(mo.sa(t))}")
        for k in (0.5, 1.0, 1.5, 2.0, 3.0):
            print(f"{'':>22}| mua thêm khi lỗ ≥ {k:g}×ATR: {mo.fmt(mo.sa(add_on(m, t, k)))}")

    print("\n" + "=" * 118 + "\n2. VÒNG A6 — lần mua thêm THỨ HAI khi lệnh gốc lỗ ≥ 2×ATR\nVì sao: ở giai đoạn TÌM phần còn lại sau khi lỗ ≥ 2×ATR "
          "vẫn +1,01 % (13 lệnh). Luật giữ: kỳ vọng của lần mua thêm thứ hai phải cao hơn lệnh gốc ở cả hai nơi kiểm.")
    out = {}
    for label, sym, span in PLACES:
        m = mk[sym]
        t = mo.part(m.run(m.exit_a()), span)
        a2 = add_on(m, t, 2.0)
        s0, s2 = mo.sa(t), mo.sa(a2)
        out[label] = (s0["kv"], s2.get("kv", np.nan))
        print(f"  {label} | lần hai: {mo.fmt(s2)} (lệnh gốc {s0['kv']:+.2f} %)")
    ok = all(out[k][1] > out[k][0] for k in ("KIỂM QQQ 2013–2026", "KIỂM NDX 1985–1998"))
    print(f"  → KẾT LUẬN: {'GIỮ' if ok else 'BỎ'}")

    print("\n" + "=" * 118 + "\n3. ĐƯỜNG VỐN THEO NGÀY — toàn bộ dữ liệu của từng mã (lãi kép/năm, sụt giảm lớn nhất, Sharpe)")
    for sym in ("QQQ", "NQ", "NDX"):
        m = mk[sym]
        start = sw.first_live(m.ind)
        t = m.run(m.exit_a())
        a1, a2 = add_on(m, t, 1.0), add_on(m, t, 2.0)
        plans = {"gốc 100 %": [(t, 1.0)],
                 "gốc 100 % + thêm 100 %": [(t, 1.0), (a1, 1.0)],
                 "gốc 50 % + thêm 50 %": [(t, 0.5), (a1, 0.5)],
                 "gốc 50 % + thêm 100 %": [(t, 0.5), (a1, 1.0)],
                 "gốc 150 % (không thêm)": [(t, 1.5)],
                 "gốc 100 % + thêm 100 % + thêm lần hai 100 %": [(t, 1.0), (a1, 1.0), (a2, 1.0)]}
        print(f"\n  {sym} ({m.df.index[start].date()} → {m.df.index[-1].date()}); lệnh gốc {len(t)}, mua thêm {len(a1)}, lần hai {len(a2)}")
        rows = []
        for name, lots in plans.items():
            eq = curve(m, lots, start)
            s = sw.curve_stats(eq)
            tm, mx = expo(m, lots, start)
            yr = eq.groupby(eq.index.year).last().pct_change().dropna()
            rows.append(dict(ke_hoach=name, lai_kep_nam=100 * s["cagr"], sut_giam=100 * s["maxdd"], day=str(s["dd_low"]), sharpe=s["sharpe"],
                             lai_tren_sut=s["cagr"] / -s["maxdd"], co_lenh=100 * tm, danh_nghia_max=mx, nam_lo=int((yr < 0).sum()),
                             nam_te_nhat=100 * yr.min()))
        print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))

    print("\n" + "=" * 118 + "\n3b. CÓ STOP THẢM HOẠ 8×ATR (tính từ giá vào lệnh gốc, dùng chung cho cả lệnh mua thêm)")
    for sym in ("QQQ", "NQ", "NDX"):
        m = mk[sym]
        start = sw.first_live(m.ind)
        rows = []
        for stop in (0, 8, 6):
            t = m.run(m.exit_a(stop_atr=stop) if stop else m.exit_a())
            a1 = add_on(m, t, 1.0)
            for name, lots in (("gốc 100 %", [(t, 1.0)]), ("gốc 100 % + thêm 100 %", [(t, 1.0), (a1, 1.0)]), ("gốc 50 % + thêm 50 %", [(t, .5), (a1, .5)])):
                s = sw.curve_stats(curve(m, lots, start))
                worst = min(t.ret.min(), (a1.ret + a1.base_ret).min()) if len(lots) > 1 else t.ret.min()
                rows.append(dict(stop=f"{stop}×ATR" if stop else "không", ke_hoach=name, lai_kep_nam=100 * s["cagr"], sut_giam=100 * s["maxdd"],
                                 day=str(s["dd_low"]), sharpe=s["sharpe"], lenh_goc=len(t), mua_them=len(a1), dinh_stop=int(t.reason.isin([1, 3]).sum()),
                                 mot_lan_vao_te_nhat=100 * worst * lots[0][1]))
        print(f"\n  {sym}\n" + pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))

    print("\n" + "=" * 118 + "\n4. TỪNG GIAI ĐOẠN — kế hoạch gốc 100 % so với gốc 100 % + thêm 100 % (tổng % trên vốn, không lãi kép)")
    for sym in ("QQQ", "NQ", "NDX"):
        m = mk[sym]
        t = m.run(m.exit_a())
        a1 = add_on(m, t, 1.0)
        for a, b in sw.PERIODS:
            x, y = t[t.date_in.dt.year.between(a, b)], a1[a1.date_in.dt.year.between(a, b)]
            if len(x):
                print(f"  {sym} {a}–{b}: gốc {mo.fmt(mo.sa(x))}\n{'':>17}thêm {mo.fmt(mo.sa(y))}")

    print("\n" + "=" * 118 + "\n5. MỖI LẦN MUA THÊM BỊ LỖ (toàn bộ QQQ 1999–2026) — đây là rủi ro còn lại, không lọc được")
    m = mk["QQQ"]
    a1 = add_on(m, m.run(m.exit_a()), 1.0)
    bad = a1[a1.ret <= 0].sort_values("ret")
    print(bad.assign(ret=bad.ret * 100, base_ret=bad.base_ret * 100, gop=(bad.ret + bad.base_ret) * 100)[
        ["base_date", "date_in", "days", "base_ret", "ret", "gop"]].to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    a1.to_csv(mo.OUT / "lenh_mua_them_QQQ.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
