"""Các vòng cải thiện: mỗi vòng một giả thuyết rút từ lệnh thua ở giai đoạn TÌM (QQQ 1999–2012), rồi kiểm ở nơi chưa nhìn.

    PYTHONIOENCODING=utf-8 python nq-swing/research/vong_cai_thien.py

LUẬT GIỮ / BỎ (viết ra trước khi nhìn số kiểm):
- Bộ lọc (bỏ bớt lệnh): GIỮ khi ở QQQ 2013–2026 nhóm bị bỏ kém nhóm được giữ với xác suất hoán vị một phía < 0,10,
  VÀ ở NDX 1985–1998 nhóm bị bỏ cũng kém hơn (cùng chiều), VÀ chuỗi lệnh thật sau lọc không giảm kỳ vọng mỗi lệnh.
- Đổi cách thoát / thêm lệnh: GIỮ khi tổng lãi và hệ số lợi nhuận cùng tăng ở QQQ 2013–2026 và không giảm ở NDX 1985–1998.
- NQ đã bù giá 2013–2026 chỉ để xem có mang sang hợp đồng tương lai được không; không dùng để quyết định (trùng thời gian).
Bộ lọc được giữ ở vòng trước là nền của vòng sau.
"""
import numpy as np
import pandas as pd

import mo_lib as mo
from mo_lib import sw

pd.set_option("display.width", 250)
PLACES = [("TÌM  QQQ 1999–2012", "QQQ", mo.FIND), ("KIỂM QQQ 2013–2026", "QQQ", mo.CHECK), ("KIỂM NDX 1985–1998", "NDX", mo.OLD),
          ("      NQ  2013–2026", "NQ", mo.CHECK)]
LOG = []


def col(m, name):
    return m.f[name].to_numpy()


def base_signal(m, allowed):
    return m.sig & allowed(m) if allowed else m.sig


def decide_filter(res, value):
    q, o = res["KIỂM QQQ 2013–2026"], res["KIỂM NDX 1985–1998"]
    ok = (q["p"] < 0.10 and q["bo"] < q["giu"] and o["bo"] < o["giu"] and q["moi"] >= q["nen"])
    return "GIỮ" if ok else "BỎ"


def filter_round(mk, title, why, test, kind, base=None, exits=None):
    """`test(m)` trả mảng True = ngày được phép vào. So với nền `base` (bộ lọc đã giữ từ vòng trước)."""
    print("\n" + "=" * 118 + f"\n{title}\nVì sao: {why}")
    out = {}
    for label, sym, span in PLACES:
        m = mk[sym]
        for name, ex in (exits or default_exits(m, kind)).items():
            stat, value = (mo.sa, "ret") if kind == "A" else (mo.sb, "R")
            sig0 = base_signal(m, base)
            t0 = mo.part(m.run(ex, signal=sig0), span)
            ok = test(m)[t0["i_signal"].to_numpy()]
            keep, drop = t0[ok], t0[~ok]
            t1 = mo.part(m.run(ex, signal=sig0 & test(m)), span)
            p = mo.perm_p(keep[value], drop[value])
            unit = 100 if kind == "A" else 1
            row = dict(giu=keep[value].mean() * unit, bo=drop[value].mean() * unit if len(drop) else np.nan, p=p,
                       nen=t0[value].mean() * unit, moi=t1[value].mean() * unit if len(t1) else np.nan)
            u = "%" if kind == "A" else "R"
            print(f"  {label} | {name:<13} | giữ {len(keep):>3} lệnh {row['giu']:+.2f} {u} · bỏ {len(drop):>3} lệnh {row['bo']:+.2f} {u} · "
                  f"p = {p:.3f} || nền: {mo.fmt(stat(t0))}\n{'':>41}|| sau lọc: {mo.fmt(stat(t1))}")
            if name == list(exits or default_exits(m, kind))[0]:
                out[label] = row
    verdict = decide_filter(out, None)
    print(f"  → KẾT LUẬN: {verdict}")
    LOG.append(dict(vong=title, ket_luan=verdict, **{f"{k} {a}": round(v[a], 3) for k, v in out.items() for a in ("giu", "bo", "p", "nen", "moi")}))
    return verdict == "GIỮ"


def default_exits(m, kind):
    return {"thoát khi hồi": m.exit_a()} if kind == "A" else {"đích 1:3": m.exit_b(2, 3), "đích 1:4": m.exit_b(2, 4)}


def exit_round(mk, title, why, variants, base=None):
    """`variants(m)` trả {tên: hàm chạy → bảng lệnh}; tên đầu tiên là nền."""
    print("\n" + "=" * 118 + f"\n{title}\nVì sao: {why}")
    res = {}
    for label, sym, span in PLACES:
        m = mk[sym]
        for name, fn in variants(m, base_signal(m, base)).items():
            t = mo.part(fn(), span)
            s = mo.sa(t) if "ret" in t and "thang" else None
            kind_b = t["risk"].gt(0).all() and "R" in t and t["R"].notna().all() and name.startswith("B")
            s = mo.sb(t) if kind_b else mo.sa(t)
            res[(label, name)] = s
            print(f"  {label} | {name:<34} | {mo.fmt(s)}")
    return res


def decide_exit(res, base_name, new_name, total, title):
    q0, q1 = res[("KIỂM QQQ 2013–2026", base_name)], res[("KIỂM QQQ 2013–2026", new_name)]
    o0, o1 = res[("KIỂM NDX 1985–1998", base_name)], res[("KIỂM NDX 1985–1998", new_name)]
    ok = q1[total] > q0[total] and q1["hsln"] > q0["hsln"] and o1[total] >= o0[total]
    verdict = "GIỮ" if ok else "BỎ"
    print(f"  → {new_name}: {verdict}  (QQQ 2013–26 tổng {q0[total]:+.1f} → {q1[total]:+.1f}, hệ số LN {q0['hsln']:.2f} → {q1['hsln']:.2f};"
          f" NDX 1985–98 tổng {o0[total]:+.1f} → {o1[total]:+.1f})")
    LOG.append(dict(vong=f"{title} — {new_name}", ket_luan=verdict, qqq_kiem_nen=round(q0[total], 2), qqq_kiem_moi=round(q1[total], 2),
                    ndx_cu_nen=round(o0[total], 2), ndx_cu_moi=round(o1[total], 2)))
    return ok


# ---------------------------------------------------------------- lệnh mua thêm (cách thoát khi hồi)
def add_on(m, t, k):
    """Mua thêm một phần ở giá đóng của ngày đầu tiên lệnh đang lỗ >= k × ATR; thoát cùng lúc với lệnh gốc."""
    atr = m.ind["atr"].to_numpy()
    fees = sw.fee_curve(m.df, m.exit_a())
    rows = []
    for _, x in t.iterrows():
        e, j = int(x.i_entry), int(x.i_exit)
        for q in range(e + 1, j):
            if m.c[q] <= x.entry - k * atr[int(x.i_signal)]:
                rows.append(dict(date_in=m.df.index[q], ret=x.exit / m.c[q] - 1 - 0.0002 - (fees[j] - fees[q]), days=j - q,
                                 base_ret=x.ret))
                break
    return pd.DataFrame(rows)


def add_round(mk, base, k=1.0):
    title = f"VÒNG A5 — mua thêm một phần khi lệnh đang lỗ ≥ {k:g}×ATR (tính ở giá đóng), thoát cùng lệnh gốc"
    print("\n" + "=" * 118 + f"\n{title}\nVì sao: ở giai đoạn TÌM, lệnh đã lỗ ≥ 1×ATR mà giữ tiếp thì phần còn lại vẫn +1,28 % (thắng 81 %) — "
          "lệnh thua là lệnh vào SỚM, không phải vào SAI.")
    out = {}
    for label, sym, span in PLACES:
        m = mk[sym]
        t = mo.part(m.run(m.exit_a(), signal=base_signal(m, base)), span)
        a = add_on(m, t, k)
        s0, s1 = mo.sa(t), mo.sa(a)
        both = pd.concat([t[["ret"]], a[["ret"]]]) if len(a) else t[["ret"]]
        loss = -both.ret[both.ret <= 0].sum()
        print(f"  {label} | lệnh gốc: {mo.fmt(s0)}\n{'':>22}| lệnh mua thêm: {mo.fmt(s1)}\n{'':>22}| gộp: tổng "
              f"{100 * both.ret.sum():+.1f} % · hệ số LN {both.ret[both.ret > 0].sum() / loss:.2f} · lỗ nặng nhất của một lần vào (gốc + thêm) "
              f"{100 * (t.ret.min() if not len(a) else min(t.ret.min(), (a.ret + a.base_ret).min())):+.1f} %")
        out[label] = dict(goc=s0["kv"], them=s1.get("kv", np.nan), n=s1.get("n", 0), thang=s1.get("thang", np.nan))
    q, o = out["KIỂM QQQ 2013–2026"], out["KIỂM NDX 1985–1998"]
    verdict = "GIỮ" if q["them"] > q["goc"] and o["them"] > o["goc"] else "BỎ"
    print(f"  → KẾT LUẬN: {verdict} (lệnh mua thêm phải có kỳ vọng cao hơn lệnh gốc ở cả hai nơi kiểm)")
    LOG.append(dict(vong=title, ket_luan=verdict, **{f"{k_} {a}": round(v[a], 3) for k_, v in out.items() for a in v}))
    return verdict == "GIỮ"


# ---------------------------------------------------------------- chạy các vòng
def rounds_a(mk):
    print("\n" + "#" * 118 + "\n# CÁCH THOÁT KHI HỒI (mua khi giảm sâu trong xu hướng tăng, thoát ở ngày đầu tiên đóng trên SMA5)\n" + "#" * 118)
    kept = []
    allow = lambda m: np.logical_and.reduce([f(m) for f in kept]) if kept else np.ones(len(m.df), bool)  # noqa: E731

    tests = [
        ("VÒNG A1 — bỏ tín hiệu khi biên độ (ATR14 / giá) đang CAO HƠN trung vị 1 năm của chính nó",
         "ở giai đoạn TÌM, 1/3 số lệnh có biên độ tương đối cao nhất chỉ thắng 62 %, kỳ vọng +0,05 %; 7 trong 10 lệnh lỗ nặng nhất "
         "nằm ở đây (08/2011, 12/2007, 06/2010, 03–04/2000, 11/2007, 05/2010). Biên độ đang nở ra = nhịp giảm chưa xong.",
         lambda m: ~(col(m, "atr_so_1nam") > 1.0)),
        ("VÒNG A2 — bỏ tín hiệu khi giá đóng DƯỚI SMA50",
         "nhóm giá nằm dưới SMA50 thắng 62 %, +0,17 %; nhóm cách trên SMA50 hơn 2 % thắng 79 %, +1,34 %. Nhịp giảm nông trong xu hướng "
         "mạnh hồi nhanh hơn nhịp giảm đã thủng trung bình 50 ngày.",
         lambda m: ~(col(m, "cach_sma50") < 0)),
        ("VÒNG A3 — chỉ vào khi giá đóng nằm trong 20 % đáy của nến ngày (IBS < 0,2)",
         "nhóm đóng sát đáy ngày (IBS < 0,11) thắng 74 %, +1,00 %; hai nhóm còn lại +0,43…+0,49 %. Bán tháo tới cuối phiên thì hôm sau "
         "dễ bật lại hơn.",
         lambda m: col(m, "ibs") < 0.2),
        ("VÒNG A4 — bỏ tín hiệu khi VIX dưới 16,4 (giả thuyết yếu, đưa vào để tự kiểm phương pháp)",
         "nhóm VIX thấp thắng 61 %, +0,12 %. Nhưng ATR tuyệt đối không cho thấy điều tương tự, nên nhiều khả năng đây chỉ là dấu vết "
         "của giai đoạn 2004–2007.",
         lambda m: ~(col(m, "vix") < 16.4)),
    ]
    for title, why, test in tests:
        if filter_round(mk, title, why, test, "A", base=allow if kept else None):
            kept.append(test)

    # --- cắt lỗ: giai đoạn TÌM nói là KHÔNG nên; kiểm lại ở nơi chưa nhìn
    title = "VÒNG A-cắt lỗ — bốn kiểu cắt lệnh thua sớm"
    res = exit_round(mk, title,
                     "24 trong 33 lệnh thua giữ ≥ 5 ngày và 12 lệnh đã đóng dưới SMA200. Nhưng đo phần còn lại nếu GIỮ TIẾP: sau 5 ngày "
                     "+1,43 %, sau ngày đầu đóng dưới SMA200 +1,05 %, sau khi lỗ ≥ 2×ATR +1,01 %. Tức cắt là vứt đi phần hồi.",
                     lambda m, s: {"nền (không cắt)": lambda: m.run(m.exit_a(), signal=s),
                                   "thoát sau 5 ngày nếu chưa hồi": lambda: m.run(m.exit_a(max_hold=5), signal=s),
                                   "thoát khi đóng dưới SMA200": lambda: m.run(m.exit_a(), signal=s, ind=m.ind_exit_below_trend()),
                                   "stop 2×ATR": lambda: m.run(m.exit_a(stop_atr=2), signal=s),
                                   "stop 4×ATR": lambda: m.run(m.exit_a(stop_atr=4), signal=s)},
                     base=allow if kept else None)
    for name in ("thoát sau 5 ngày nếu chưa hồi", "thoát khi đóng dưới SMA200", "stop 2×ATR", "stop 4×ATR"):
        decide_exit(res, "nền (không cắt)", name, "tong", title)

    add_round(mk, allow if kept else None)
    return allow if kept else None


def rounds_b(mk):
    print("\n" + "#" * 118 + "\n# STOP 2×ATR + ĐÍCH 1:3 / 1:4\n" + "#" * 118)
    kept = []
    allow = lambda m: np.logical_and.reduce([f(m) for f in kept]) if kept else np.ones(len(m.df), bool)  # noqa: E731
    tests = [
        ("VÒNG B1 — bỏ tín hiệu khi thị trường quá êm: ATR14 dưới 1,4 % giá",
         "ở giai đoạn TÌM nhóm ATR thấp chỉ chạm đích 20 % (1:3) và 11 % (1:4); nhóm VIX dưới 17 chỉ 11 %. Stop 2×ATR đo lúc thị "
         "trường êm là stop rất chật; biên độ nở lại là quét. Dùng ATR thay VIX để kiểm được cả trước 1990.",
         lambda m: ~(col(m, "atr_pct") < 0.014)),
        ("VÒNG B2 — bỏ tín hiệu khi biên độ đang cao hơn trung vị 1 năm của chính nó",
         "nhóm biên độ tương đối cao nhất chạm đích 22 % (−0,13 R) so với 34–36 % ở hai nhóm kia.",
         lambda m: ~(col(m, "atr_so_1nam") > 1.0)),
        ("VÒNG B3 — chỉ vào khi giá đóng nằm trong 20 % đáy của nến ngày (IBS < 0,2)",
         "nhóm đóng sát đáy ngày chạm đích 40 % (+0,60 R); hai nhóm còn lại 23–29 %.",
         lambda m: col(m, "ibs") < 0.2),
        ("VÒNG B4 — bỏ tín hiệu khi giá còn cách đỉnh 1 năm chưa tới 4,4 %",
         "nhóm sát đỉnh 1 năm chạm đích 20 % (−0,19 R), hai nhóm đã lùi sâu hơn 34–36 %.",
         lambda m: ~(col(m, "tu_dinh250") > -0.044)),
    ]
    for title, why, test in tests:
        if filter_round(mk, title, why, test, "B", base=allow if kept else None):
            kept.append(test)

    title = "VÒNG B5 — đổi cách quản lý lệnh sau khi vào"
    res = exit_round(mk, title,
                     "41 % lệnh dính stop đã từng lãi ≥ 1 R, 22 % đã lãi ≥ 1,5 R; 14 trong 37 lệnh dính stop sau hơn 20 ngày; 15 lệnh đã "
                     "đóng dưới SMA200 trước khi dính stop. Thử: dời stop về hoà vốn, thoát khi mất xu hướng, thoát nếu ì.",
                     lambda m, s: {"B nền 1:3": lambda: mo.sim_b(m, s, 2, 3),
                                   "B 1:3 dời stop về hoà vốn sau +1,5 R": lambda: mo.sim_b(m, s, 2, 3, be_at=1.5),
                                   "B 1:3 dời stop về hoà vốn sau +2 R": lambda: mo.sim_b(m, s, 2, 3, be_at=2.0),
                                   "B 1:3 thoát khi đóng dưới SMA200": lambda: mo.sim_b(m, s, 2, 3, exit_below_trend=True),
                                   "B 1:3 thoát nếu 10 ngày chưa lãi 0,5 R": lambda: mo.sim_b(m, s, 2, 3, time_days=10, time_min=0.5),
                                   "B nền 1:4": lambda: mo.sim_b(m, s, 2, 4),
                                   "B 1:4 dời stop về hoà vốn sau +2 R": lambda: mo.sim_b(m, s, 2, 4, be_at=2.0),
                                   "B 1:4 thoát khi đóng dưới SMA200": lambda: mo.sim_b(m, s, 2, 4, exit_below_trend=True)},
                     base=allow if kept else None)
    for b, names in (("B nền 1:3", ["B 1:3 dời stop về hoà vốn sau +1,5 R", "B 1:3 dời stop về hoà vốn sau +2 R",
                                    "B 1:3 thoát khi đóng dưới SMA200", "B 1:3 thoát nếu 10 ngày chưa lãi 0,5 R"]),
                     ("B nền 1:4", ["B 1:4 dời stop về hoà vốn sau +2 R", "B 1:4 thoát khi đóng dưới SMA200"])):
        for name in names:
            decide_exit(res, b, name, "tong_R", title)
    return allow if kept else None


if __name__ == "__main__":
    mk = mo.markets()
    rounds_a(mk)
    rounds_b(mk)
    pd.DataFrame(LOG).to_csv(mo.OUT / "vong_cai_thien.csv", index=False, encoding="utf-8-sig")
    print("\n" + "=" * 118 + "\nTỔNG KẾT CÁC VÒNG")
    for r in LOG:
        print(f"  {r['ket_luan']:<4} {r['vong']}")
