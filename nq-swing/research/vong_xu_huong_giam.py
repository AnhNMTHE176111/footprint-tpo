"""Đợt 2 — mổ các lệnh THÊM khi bỏ lọc xu hướng (buy lúc giảm sâu dù giá dưới SMA200), rồi thử sửa.

    python research/vong_xu_huong_giam.py > research/out/vong_xu_huong_giam.txt

Giả thuyết chỉ rút từ QQQ 1999–2012; kiểm ở QQQ 2013–2026, NDX 1985–1998, NQ 2013–2026.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import mo_lib as mo  # noqa: E402
import tang_so_lenh as ts  # noqa: E402
from mo_lib import sw  # noqa: E402

PLACES = [("TÌM  QQQ 1999–2012", "QQQ", mo.FIND), ("KIỂM QQQ 2013–2026", "QQQ", mo.CHECK), ("KIỂM NDX 1985–1998", "NDX", mo.OLD),
          ("      NQ  2013–2026", "NQ", mo.CHECK)]
FEATURES = ["cach_sma200", "doc_sma200", "tu_dinh250", "tu_dinh20", "atr_pct", "atr_so_1nam", "vix", "rsi2", "ibs", "giam3_atr",
            "so_ngay_giam", "loi_20ngay", "loi_60ngay"]


def down_trades(m: mo.Market) -> pd.DataFrame:
    """Lệnh của luật gốc không lọc xu hướng mà ngày tín hiệu nằm DƯỚI SMA200."""
    v = ts.variants(m.df, m.ind)
    t = m.run(m.exit_a(), signal=v[ts.BOTH].to_numpy(bool))
    return t[~m.ind["trend"].to_numpy(bool)[t["i_signal"].to_numpy()]].reset_index(drop=True)


def main():
    mk = mo.markets()
    q = mk["QQQ"]
    t = mo.part(down_trades(q), mo.FIND)
    lose = t[t["ret"] <= 0]
    print(f"# 0. Mổ lệnh ở xu hướng giảm — QQQ 1999–2012: {mo.fmt(mo.sa(t))}")
    print(f"   {len(lose)} lệnh thua, tổng lỗ {100 * lose['ret'].sum():+.1f} %; 5 lệnh nặng nhất:")
    for r in lose.nsmallest(5, "ret").itertuples():
        print(f"     vào {r.date_in.date()} ra {r.date_out.date()} ({r.days} ngày) {100 * r.ret:+6.1f} % · cách SMA200 {100 * r.cach_sma200:+5.1f} % · "
              f"ATR {100 * r.atr_pct:.1f} % · VIX {r.vix:.0f} · từ đỉnh 1 năm {100 * r.tu_dinh250:+.0f} %")
    by = t.groupby(t["date_in"].dt.year)["ret"].agg(["size", "sum"])
    print("   theo năm: " + " · ".join(f"{y}: {int(r['size'])} lệnh {100 * r['sum']:+.0f} %" for y, r in by.iterrows()))
    print("\n   Chia 3 nhóm theo từng đặc điểm lúc vào (thắng % / kỳ vọng %):")
    for col in FEATURES:
        g = mo.tercile(t, col, "ret", t["ret"] > 0)
        if g:
            print(f"     {col:14s} thấp {100 * g['low'].good:3.0f} % / {100 * g['low'].v:+.2f} | giữa {100 * g['mid'].good:3.0f} % / {100 * g['mid'].v:+.2f} | "
                  f"cao {100 * g['high'].good:3.0f} % / {100 * g['high'].v:+.2f}   (mốc {g['cut1']:.3f}, {g['cut2']:.3f})")
    print("\n   Lệnh thua giữ bao lâu, phần còn lại nếu giữ tiếp:")
    print(f"     giữ ≥ 5 ngày: {int((lose['days'] >= 5).sum())}/{len(lose)} lệnh thua; lãi sau ngày 1 của mọi lệnh: {100 * t['r1'].mean():+.2f} %, "
          f"sau ngày 2: {100 * t['r2'].mean():+.2f} %, sau ngày 3: {100 * t['r3'].mean():+.2f} %")

    print("\n# 1. Các vòng sửa — mỗi dòng: phần GIỮ | phần LOẠI (kỳ vọng %), xác suất ngẫu nhiên một phía của hiệu số")
    cut = {c: mo.tercile(t, c, "ret", t["ret"] > 0) for c in ("atr_so_1nam", "vix", "cach_sma200", "tu_dinh250", "doc_sma200")}
    rules = {
        "D1 bỏ lúc biên độ đang thấp (ATR so 1 năm ≤ mốc dưới)": lambda x: x["atr_so_1nam"] > cut["atr_so_1nam"]["cut1"],
        "D2 bỏ lúc VIX thấp (≤ mốc dưới)": lambda x: x["vix"] > cut["vix"]["cut1"],
        "D3 bỏ lúc giá chỉ vừa dưới SMA200 (cách > mốc trên)": lambda x: x["cach_sma200"] <= cut["cach_sma200"]["cut2"],
        "D4 bỏ lúc đã rơi quá sâu từ đỉnh 1 năm (≤ mốc dưới)": lambda x: x["tu_dinh250"] > cut["tu_dinh250"]["cut1"],
        "D5 bỏ lúc SMA200 đang dốc xuống mạnh (≤ mốc dưới)": lambda x: x["doc_sma200"] > cut["doc_sma200"]["cut1"],
    }
    for name, keep in rules.items():
        print(f"## {name}")
        for label, sym, span in PLACES:
            x = mo.part(down_trades(mk[sym]), span)
            k = keep(x).fillna(False)
            a, b = x[k], x[~k]
            if len(a) < 5 or len(b) < 5:
                print(f"   {label}: quá ít lệnh ({len(a)} | {len(b)})")
                continue
            print(f"   {label}: giữ {len(a):3d} lệnh {100 * a['ret'].mean():+.2f} % | loại {len(b):3d} lệnh {100 * b['ret'].mean():+.2f} % | "
                  f"p = {mo.perm_p(a['ret'], b['ret']):.3f}")

    print("\n# 2. Stop thảm hoạ cho riêng lệnh ở xu hướng giảm (stop k×ATR tính từ giá vào, thoát khi hồi như cũ)")
    for k in (0, 3, 4, 6, 8):
        cells = []
        for label, sym, span in PLACES:
            m = mk[sym]
            v = ts.variants(m.df, m.ind)
            ex = m.exit_a(stop_atr=float(k)) if k else m.exit_a()
            x = m.run(ex, signal=v[ts.BOTH].to_numpy(bool))
            x = mo.part(x[~m.ind["trend"].to_numpy(bool)[x["i_signal"].to_numpy()]], span)
            cells.append(f"{sym} {span[0][:4]}–{span[1][:4]}: {100 * x['ret'].mean():+.2f} % (tệ nhất {100 * x['ret'].min():+.0f} %)")
        print(f"   {'không stop' if not k else f'stop {k}×ATR':11s} " + " | ".join(cells))


if __name__ == "__main__":
    main()
