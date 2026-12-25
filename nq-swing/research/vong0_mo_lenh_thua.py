"""Vòng 0 — mổ từng lệnh thua trên giai đoạn TÌM (QQQ 1999–2012). Chưa sửa gì, chỉ nhìn để đặt giả thuyết.

    PYTHONIOENCODING=utf-8 python nq-swing/research/vong0_mo_lenh_thua.py
"""
import numpy as np
import pandas as pd

import mo_lib as mo

pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 300)
F = lambda v: f"{v:.3f}"  # noqa: E731


def remaining(m, t, cond, label):
    """Với mỗi ngày giữ lệnh thoả `cond(lệnh, ngày q)`: nếu KHÔNG thoát ở giá đóng ngày q thì phần còn lại lãi lỗ bao nhiêu?"""
    c = m.c
    rows = []
    for _, x in t.iterrows():
        e, j = int(x.i_entry), int(x.i_exit)
        for q in range(e + 1, j):
            if cond(x, q):
                rows.append((x.exit / c[q] - 1, x.date_in))
                break                                   # mỗi lệnh chỉ tính lần đầu thoả điều kiện
    r = np.array([a for a, _ in rows])
    if len(r) == 0:
        print(f"  {label}: không có lệnh nào")
        return
    print(f"  {label}: {len(r)} lệnh · phần còn lại nếu giữ tiếp {100 * r.mean():+.2f} % · thắng {100 * (r > 0).mean():.0f} %"
          f" · xấu nhất {100 * r.min():+.1f} %")


def dissect_a(m):
    t = mo.part(m.run(m.exit_a()), mo.FIND)
    lose, win = t[t.ret <= 0], t[t.ret > 0]
    print("=" * 110, "\nCÁCH THOÁT KHI HỒI — QQQ 1999–2012\n", mo.fmt(mo.sa(t)))
    print(f"Thua {len(lose)} lệnh, tổng lỗ {100 * lose.ret.sum():.1f} % | thắng {len(win)} lệnh, tổng lãi {100 * win.ret.sum():+.1f} %")

    print("\n— Lệnh thua xếp theo số ngày giữ:")
    for a, b in ((1, 2), (3, 4), (5, 7), (8, 20)):
        g, w = lose[lose.days.between(a, b)], win[win.days.between(a, b)]
        print(f"  giữ {a}–{b} ngày: thua {len(g):>2} lệnh, lỗ {100 * g.ret.sum():6.1f} % (TB {100 * g.ret.mean() if len(g) else 0:+.2f} %)"
              f" | thắng {len(w):>2} lệnh, lãi {100 * w.ret.sum():+6.1f} %")

    print("\n— Phân loại lệnh thua (mỗi lệnh một loại, xét theo thứ tự):")
    cls = np.select([lose.below200, lose.days >= 5, lose.mfe >= 0.01], ["đóng dưới SMA200 trong lúc giữ", "rơi tiếp ≥ 5 ngày",
                                                                       "đã lãi ≥ 1 % rồi mới lỗ"], "hồi yếu, thoát lỗ nhỏ")
    g = lose.assign(loai=cls).groupby("loai").agg(so_lenh=("ret", "size"), tong_lo=("ret", "sum"), lo_tb=("ret", "mean"),
                                                  di_nguoc_tb=("mae", "mean"), ngay=("days", "mean"))
    g[["tong_lo", "lo_tb", "di_nguoc_tb"]] *= 100
    print(g.sort_values("tong_lo").to_string(float_format=lambda v: f"{v:.2f}"))

    print("\n— Lãi lỗ tính tới giá đóng ngày thứ 1 / 2 / 3 / 5 (chỉ lệnh còn mở tới ngày đó):")
    for d in (1, 2, 3, 5):
        a, b = win[f"r{d}"].dropna(), lose[f"r{d}"].dropna()
        print(f"  ngày {d}: lệnh sẽ thắng {len(a):>2} lệnh TB {100 * a.mean():+.2f} % | lệnh sẽ thua {len(b):>2} lệnh TB {100 * b.mean():+.2f} %")

    print("\n— Nếu không thoát thì phần còn lại ra sao? (đo kỳ vọng của việc GIỮ TIẾP từ giá đóng hôm đó)")
    for n in (3, 5, 7, 10):
        remaining(m, t, lambda x, q, n=n: q - x.i_entry == n, f"còn mở sau {n} ngày")
    s200, atr = m.ind["sma_trend"].to_numpy(), m.ind["atr"].to_numpy()
    remaining(m, t, lambda x, q: m.c[q] < s200[q], "ngày đầu tiên đóng dưới SMA200")
    for k in (1, 2, 3):
        remaining(m, t, lambda x, q, k=k: m.c[q] <= x.entry - k * atr[int(x.i_signal)], f"ngày đầu tiên đóng lỗ ≥ {k}×ATR")

    print("\n— Từng lệnh thua (lỗ nặng trước):")
    cols = ["date_in", "date_out", "days", "ret", "mae", "mfe", "day_low", "below200", "r1", "r3", "atr_so_1nam", "cach_sma200",
            "cach_sma50", "tu_dinh20", "ibs", "vix"]
    print(lose.sort_values("ret")[cols].to_string(index=False, float_format=F))
    return t


def bracket_all(m, k, rr, span):
    """Chấm MỌI ngày có tín hiệu một cách độc lập (cho chồng nhau) — nhiều mẫu hơn để tìm đặc điểm, không dùng để báo lãi."""
    df = m.df
    o, h, l = (df[x].to_numpy() for x in "ohl")
    atr = m.ind["atr"].to_numpy()
    rows = []
    for i in np.flatnonzero(m.sig & df.index.to_series().between(*span).to_numpy()):
        entry, dist = m.c[i], k * atr[i]
        stop, target, hit = entry - dist, entry + rr * dist, np.nan
        for q in range(i + 1, min(i + 251, len(df))):
            if o[q] <= stop or l[q] <= stop and not o[q] >= target:
                hit = 0.0
                break
            if h[q] >= target:
                hit = 1.0
                break
        rows.append((i, hit))
    t = pd.DataFrame(rows, columns=["i_signal", "hit"]).dropna()
    t["R"] = np.where(t.hit > 0, rr, -1.0)
    return t.join(m.f.iloc[t.i_signal.to_numpy()].reset_index(drop=True).set_axis(t.index))


def dissect_b(m, rr):
    t = mo.part(m.run(m.exit_b(2, rr)), mo.FIND)
    stop = t[t.reason.isin([1, 3])]
    print("=" * 110, f"\nSTOP 2×ATR + ĐÍCH 1:{rr} — QQQ 1999–2012\n", mo.fmt(mo.sb(t)))
    mfe_r = stop.mfe * stop.entry / stop.risk
    print(f"Chạm stop {len(stop)} lệnh. Trước khi dính stop, lệnh đã từng lãi (theo giá cao nhất):")
    for a in (0.5, 1, 1.5, 2, 2.5):
        print(f"  ≥ {a} R: {int((mfe_r >= a).sum()):>2} lệnh ({100 * (mfe_r >= a).mean():.0f} %)")
    print("Số ngày từ lúc vào tới lúc dính stop: " + ", ".join(
        f"{a}–{b} ngày: {int(stop.days.between(a, b).sum())}" for a, b in ((1, 2), (3, 5), (6, 10), (11, 20), (21, 250))))
    print(f"Mở cửa nhảy qua stop: {int((stop.reason == 1).sum())} lệnh, R trung bình {stop[stop.reason == 1].R.mean():.2f}")
    print(f"Đã đóng dưới SMA200 trước khi dính stop: {int(stop.below200.sum())} lệnh")
    print("\n— Từng lệnh chạm stop:")
    cols = ["date_in", "date_out", "days", "R", "atr_so_1nam", "atr_pct", "cach_sma200", "cach_sma50", "tu_dinh20", "ibs", "vix"]
    print(stop.assign(da_lai_R=mfe_r)[cols + ["da_lai_R"]].to_string(index=False, float_format=F))
    return t


def tercile_table(t, value, good, title):
    cols = ["cach_sma200", "doc_sma200", "cach_sma50", "sma50_tren_200", "cach_sma20", "tu_dinh20", "tu_dinh250", "giam1_atr",
            "giam3_atr", "rsi2", "ibs", "atr_pct", "atr_so_1nam", "atr_so_3thang", "bien_do_ngay", "gap_atr", "loi_20ngay",
            "loi_60ngay", "vix", "vix_so_1nam"]
    rows = []
    for col in cols:
        r = mo.tercile(t, col, value, good)
        if r:
            cell = lambda g: f"{100 * g.good:3.0f} % {g.v:+.2f}"  # noqa: E731
            rows.append(dict(bien=col, nguong=f"{r['cut1']:.3f} | {r['cut2']:.3f}", thap=cell(r["low"]), giua=cell(r["mid"]),
                             cao=cell(r["high"]), chenh=r["high"].v - r["low"].v))
    print(f"\n— {title}\n" + pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    q = mo.Market("QQQ")
    a = dissect_a(q)
    tercile_table(a.assign(pct=a.ret * 100), "pct", a.ret > 0, "Thoát khi hồi: tỉ lệ thắng và kỳ vọng % theo 3 nhóm thấp / giữa / cao của đặc điểm lúc vào")
    for rr in (3, 4):
        dissect_b(q, rr)
        allsig = bracket_all(q, 2, rr, mo.FIND)
        tercile_table(allsig, "R", allsig.hit > 0, f"Stop 2×ATR + đích 1:{rr}, MỌI ngày tín hiệu ({len(allsig)} ngày, chồng nhau): tỉ lệ chạm đích và R")
