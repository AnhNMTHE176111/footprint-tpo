"""Tự phản biện lệnh mua thêm: lợi thế đến từ ĐỘ SÂU hay chỉ vì "lệnh còn mở"? + khoảng tin cậy theo năm.

    PYTHONIOENCODING=utf-8 python nq-swing/research/vong_kiem_mua_them.py
"""
import numpy as np
import pandas as pd

import mo_lib as mo
from mo_lib import sw
from vong_mua_them import PLACES, add_on


def open_days(m, t):
    """Mọi cặp (lệnh, ngày q) mà lệnh còn mở sau giá đóng ngày q: độ sâu so với giá vào (bội số ATR) và phần còn lại."""
    atr = m.ind["atr"].to_numpy()
    rows = []
    for _, x in t.iterrows():
        e, j = int(x.i_entry), int(x.i_exit)
        for q in range(e + 1, j):
            rows.append(dict(year=x.date_in.year, trade=e, day=q - e, depth=(x.entry - m.c[q]) / atr[int(x.i_signal)],
                             rest=x.exit / m.c[q] - 1 - 0.0002))
    return pd.DataFrame(rows)


def boot(years, a, b, reps=10_000, seed=3):
    """Lấy mẫu lại theo năm: khoảng 5–95 % của (TB a − TB b) và xác suất hiệu ≤ 0. a, b: (năm, giá trị)."""
    ya, yb = np.asarray(a[0]), np.asarray(b[0])
    sa = pd.Series(a[1]).groupby(ya).agg(["sum", "size"]).reindex(years, fill_value=0)
    sb_ = pd.Series(b[1]).groupby(yb).agg(["sum", "size"]).reindex(years, fill_value=0)
    pick = np.random.default_rng(seed).integers(0, len(years), (reps, len(years)))
    da = sa["sum"].to_numpy()[pick].sum(1) / np.maximum(sa["size"].to_numpy()[pick].sum(1), 1)
    db = sb_["sum"].to_numpy()[pick].sum(1) / np.maximum(sb_["size"].to_numpy()[pick].sum(1), 1)
    d = da - db
    return np.quantile(d, .05), np.quantile(d, .95), (d <= 0).mean()


def main():
    mk = mo.markets()
    print("=" * 110 + "\n1. Ngày đầu tiên sau khi vào mà lệnh CHƯA thoát: giữ tiếp từ giá đóng hôm đó thì được bao nhiêu, chia theo độ sâu")
    for label, sym, span in PLACES:
        m = mk[sym]
        t = mo.part(m.run(m.exit_a()), span)
        d = open_days(m, t)
        first = d[d.day == 1]
        for name, g in (("đang lỗ ≥ 1×ATR", first[first.depth >= 1]), ("lỗ 0…1×ATR", first[(first.depth >= 0) & (first.depth < 1)]),
                        ("đang lãi (chưa vượt SMA5)", first[first.depth < 0])):
            print(f"  {label} | {name:<26}: {len(g):>3} lệnh · phần còn lại {100 * g.rest.mean():+.2f} % · thắng {100 * (g.rest > 0).mean():.0f} %")

    print("\n" + "=" * 110 + "\n2. Đối chứng: mua thêm ở MỘT NGÀY NGẪU NHIÊN lúc lệnh còn mở (không cần sâu), 1 000 lần — so với mua thêm theo luật")
    rng = np.random.default_rng(11)
    for label, sym, span in PLACES:
        m = mk[sym]
        t = mo.part(m.run(m.exit_a()), span)
        d, a = open_days(m, t), add_on(m, t, 1.0)
        groups = [g.rest.to_numpy() for _, g in d.groupby("trade")]
        sims = np.array([np.mean([g[rng.integers(len(g))] for g in groups]) for _ in range(1000)])
        real = a.ret.mean()
        print(f"  {label} | theo luật {100 * real:+.2f} % ({len(a)} lệnh) · ngẫu nhiên TB {100 * sims.mean():+.2f} % [{100 * np.quantile(sims, .05):+.2f} … "
              f"{100 * np.quantile(sims, .95):+.2f}] ({len(groups)} lệnh có thể mua thêm) · luật ở phân vị {100 * (sims < real).mean():.0f}")

    print("\n" + "=" * 110 + "\n3. Lấy mẫu lại theo năm: kỳ vọng lệnh mua thêm − kỳ vọng lệnh gốc (điểm %)")
    for label, sym, span in PLACES:
        m = mk[sym]
        t = mo.part(m.run(m.exit_a()), span)
        a = add_on(m, t, 1.0)
        years = np.arange(pd.Timestamp(span[0]).year, pd.Timestamp(span[1]).year + 1)
        lo, hi, p = boot(years, (a.date_in.dt.year, a.ret * 100), (t.date_in.dt.year, t.ret * 100))
        print(f"  {label} | hiệu {100 * (a.ret.mean() - t.ret.mean()):+.2f} · khoảng 5–95 % [{lo:+.2f} … {hi:+.2f}] · P(hiệu ≤ 0) = {p:.3f}")


if __name__ == "__main__":
    main()
