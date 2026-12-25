"""Bảng từng lệnh thua (toàn bộ dữ liệu, ghi sau khi các vòng đã chốt) + giá của stop thảm hoạ + kết quả theo năm.

    PYTHONIOENCODING=utf-8 python nq-swing/research/bang_lenh_thua.py
"""
import numpy as np
import pandas as pd

import mo_lib as mo
from mo_lib import sw
from vong_mua_them import add_on, curve

pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 200)


def classify_a(t):
    return np.select([t.ret > 0, t.below200, t.days >= 5], ["thắng", "thua: đóng dưới SMA200 trong lúc giữ", "thua: rơi tiếp từ 5 ngày"],
                     "thua: hồi yếu, lỗ nhỏ")


def classify_b(t):
    r = t.mfe * t.entry / t.risk
    stop = t.reason.isin([1, 3])
    return np.select([~stop, t.reason == 1, t.days <= 5, r >= 1.5, r >= 0.5],
                     ["chạm đích / hết ngày", "stop: mở cửa nhảy qua stop", "stop: dính trong 5 ngày đầu", "stop: đã lãi ≥ 1,5 R rồi quay đầu",
                      "stop: đã lãi 0,5–1,5 R rồi quay đầu"], "stop: chưa từng lãi 0,5 R")


def main():
    mk = mo.markets()
    q = mk["QQQ"]
    cols = ["date_in", "date_out", "days", "ret", "mae", "mfe", "loai", "atr_so_1nam", "cach_sma200", "cach_sma50", "tu_dinh20", "rsi2",
            "ibs", "vix"]

    a = q.run(q.exit_a())
    a["loai"] = classify_a(a)
    a[cols].to_csv(mo.OUT / "mo_tung_lenh_A_QQQ.csv", index=False, encoding="utf-8-sig", float_format="%.4f")
    print("=" * 110 + "\n1. THOÁT KHI HỒI, QQQ 1999–2026 — phân loại mọi lệnh")
    g = a.groupby("loai").agg(so_lenh=("ret", "size"), tong=("ret", "sum"), tb=("ret", "mean"), di_nguoc_tb=("mae", "mean"), ngay=("days", "mean"))
    g[["tong", "tb", "di_nguoc_tb"]] *= 100
    print(g.to_string(float_format=lambda v: f"{v:.2f}"))

    for rr in (3, 4):
        b = q.run(q.exit_b(2, rr))
        b["loai"] = classify_b(b)
        b[["date_in", "date_out", "days", "R", "why", "loai", "atr_pct", "atr_so_1nam", "cach_sma200", "tu_dinh20", "ibs", "vix"]].to_csv(
            mo.OUT / f"mo_tung_lenh_B_1{rr}_QQQ.csv", index=False, encoding="utf-8-sig", float_format="%.4f")
        print(f"\n2. STOP 2×ATR + ĐÍCH 1:{rr}, QQQ 1999–2026 — phân loại mọi lệnh")
        g = b.groupby("loai").agg(so_lenh=("R", "size"), tong_R=("R", "sum"), ngay=("days", "mean"))
        print(g.to_string(float_format=lambda v: f"{v:.1f}"))

    print("\n" + "=" * 110 + "\n3. GIÁ CỦA STOP THẢM HOẠ cho cách thoát khi hồi (toàn bộ dữ liệu từng mã)")
    for sym in ("QQQ", "NQ", "NDX"):
        m = mk[sym]
        for name, ex in (("không stop", m.exit_a()), ("stop 4×ATR", m.exit_a(stop_atr=4)), ("stop 6×ATR", m.exit_a(stop_atr=6)),
                         ("stop 8×ATR", m.exit_a(stop_atr=8)), ("stop 10 %", m.exit_a(stop_pct=0.10))):
            t = m.run(ex)
            hit = int(t.reason.isin([1, 3]).sum())
            print(f"  {sym:<3} {name:<11}: {mo.fmt(mo.sa(t))} · dính stop {hit} lần")

    print("\n" + "=" * 110 + "\n4. THEO NĂM — % trên vốn, lãi kép trong năm (QQQ và NQ đã bù giá)")
    rows = {}
    for sym in ("QQQ", "NQ"):
        m = mk[sym]
        start = sw.first_live(m.ind)
        t = m.run(m.exit_a())
        a1 = add_on(m, t, 1.0)
        for name, lots in (("gốc 100 %", [(t, 1.0)]), ("gốc 100 % + thêm 100 %", [(t, 1.0), (a1, 1.0)]), ("gốc 50 % + thêm 50 %", [(t, .5), (a1, .5)])):
            eq = curve(m, lots, start)
            rows[f"{sym} {name}"] = (eq.groupby(eq.index.year).last().pct_change() * 100).round(1)
        rows[f"{sym} số lệnh gốc"] = t.groupby(t.date_in.dt.year).size()
        rows[f"{sym} số lần mua thêm"] = a1.groupby(a1.date_in.dt.year).size()
    y = pd.DataFrame(rows).loc[2000:]
    print(y.to_string(na_rep="–", float_format=lambda v: f"{v:.1f}"))
    y.to_csv(mo.OUT / "theo_nam_mua_them.csv", encoding="utf-8-sig")


if __name__ == "__main__":
    main()
