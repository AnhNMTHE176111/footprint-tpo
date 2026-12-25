"""Test bộ máy trong ngày: gom dữ liệu, giờ New York, phiên, từng nhánh khớp lệnh, chống nhìn trước."""
import datetime as dt
import lzma
import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from intraday import core  # noqa: E402

fd = core.fd
NY = "America/New_York"


# ------------------------------------------------------------ gom dữ liệu
def put(raw, sym, day, rows):
    p = raw / fd.day_path(sym, day)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = b"".join(struct.pack(">5If", t, *(round(x * 1000) for x in (o, c, l, h)), v) for t, o, h, l, c, v in rows)
    p.write_bytes(lzma.compress(data, format=lzma.FORMAT_ALONE) if rows else b"")
    return p


def test_build_m1(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NQ_SWING_CACHE", str(tmp_path))
    monkeypatch.setattr(fd, "yesterday", lambda: dt.date(2024, 1, 9))
    raw, d2 = fd.raw_dir(), dt.date(2024, 1, 2)
    t0 = fd.utc_seconds(d2)
    # nến lộn xộn, có nến v == 0, và một nến trùng thời điểm với file ngày hôm sau
    put(raw, "S", d2, [(120, 3, 3, 3, 3, 1), (0, 1, 2, 0.5, 1.5, 1), (60, 9, 9, 9, 9, 0), (86400, 5, 5, 5, 5, 1)])
    put(raw, "S", dt.date(2024, 1, 3), [(0, 6, 6, 6, 6, 1), (60, 7, 7, 7, 7, 1)])
    put(raw, "S", dt.date(2024, 1, 1), [])
    p4 = raw / fd.day_path("S", dt.date(2024, 1, 4))
    p4.parent.mkdir(parents=True)
    Path(str(p4) + ".404").touch()
    p5 = put(raw, "S", dt.date(2024, 1, 5), [])
    p5.write_bytes(b"hong")
    Path(str(raw / fd.day_path("S", dt.date(2024, 1, 5))) + ".tmp").touch()  # file ghi dở: bỏ qua

    out = core.build_m1("S", y0=2024)
    m = core.load_m1("S")
    assert out == tmp_path / "duka" / "S_1m.npz"
    assert m.t.tolist() == [t0, t0 + 120, t0 + 86400, t0 + 86460] and len(m) == 4
    assert m.c.tolist() == [1.5, 3, 5, 7] and (m.o[0], m.h[0], m.l[0]) == (1, 2, 0.5)
    assert [x.dtype.str for x in (m.t, m.o, m.v)] == ["<i8", "<f8", "<f4"]
    # 01/01 → 09/01 trừ thứ bảy = 8 ngày
    assert core.load_coverage("S").loc[2024].to_dict() == {"co_du_lieu": 2, "rong": 1, "404": 1, "thieu": 3, "hong": 1}
    assert "bỏ 1 nến trùng" in capsys.readouterr().out

    put(raw, "S", dt.date(2024, 1, 8), [(0, 8, 8, 8, 8, 1)])  # bộ đệm lớn thêm → chạy lại
    core.build_m1("S", y0=2024)
    assert core.load_m1("S").c.tolist() == [1.5, 3, 5, 7, 8]


# ------------------------------------------------------------ giờ New York
@pytest.mark.parametrize("utc, day, hhmm", [
    ("2024-03-10 06:59", "2024-03-10", (1, 59)), ("2024-03-10 07:00", "2024-03-10", (3, 0)),
    ("2024-03-11 13:30", "2024-03-11", (9, 30)),
    ("2024-11-03 05:59", "2024-11-03", (1, 59)), ("2024-11-03 06:00", "2024-11-03", (1, 0)),
    ("2024-11-04 14:30", "2024-11-04", (9, 30)),
    ("2024-01-15 04:59", "2024-01-14", (23, 59)), ("2024-01-15 05:00", "2024-01-15", (0, 0))])
def test_ny_clock_moc(utc, day, hhmm):
    d, m = core.ny_clock(np.array([pd.Timestamp(utc, tz="UTC").timestamp()], "i8"))
    assert (d.dtype, m.dtype) == (np.int32, np.int16)
    assert (d[0], m[0]) == ((pd.Timestamp(day) - pd.Timestamp(0)).days, hhmm[0] * 60 + hhmm[1])


def test_ny_clock_khop_mui_gio_he_thong():
    ts = pd.date_range("2012-01-01", "2026-12-31", freq="37min", tz="UTC")
    d, m = core.ny_clock(ts.as_unit("s").asi8)
    loc = ts.tz_convert(NY)
    assert (m == loc.hour * 60 + loc.minute).all()
    assert (d == (loc.tz_localize(None).normalize() - pd.Timestamp(0)).days).all()


# ------------------------------------------------------------ phiên
def day_bars(day, start="09:30", end="15:59", price=100.0, drop=()):
    ts = pd.date_range(f"{day} {start}", f"{day} {end}", freq="min", tz=NY)
    ts = ts.delete(list(drop)) if len(drop) else ts
    return pd.DataFrame({"t": ts.tz_convert("UTC").as_unit("s").asi8, "c": price + np.arange(len(ts)) / 1000})


def to_m1(*parts):
    df = pd.concat(parts)
    c = df["c"].to_numpy()
    return core.M1(df["t"].to_numpy(), c - 0.25, c + 1, c - 1, c, np.ones(len(df), "f4"))


def test_sessions():
    m = to_m1(
        day_bars("2024-07-02", "04:00", "17:00", 100),       # đủ, có cả nến ngoài phiên
        day_bars("2024-07-04", price=200),                   # ngày lễ
        day_bars("2024-07-05", price=300, drop=range(100, 121)),  # 369 nến: thiếu
        day_bars("2024-07-06", price=350),                   # thứ bảy
        day_bars("2024-07-08", price=400, drop=range(100, 120)),  # 370 nến: vừa đủ
        day_bars("2024-07-09", "09:32", price=500),          # mở muộn
        day_bars("2024-07-10", "09:31", "15:58", 600),       # còn trong ngưỡng
        day_bars("2024-07-11", "09:30", "15:57", 700),       # hết sớm
        day_bars("2024-11-29", price=800),                   # đóng cửa sớm
        day_bars("2024-12-02", price=900))
    s = core.sessions(m)
    ok = {d.strftime("%m-%d"): x for d, x in s["ok"].items()}
    assert ok == {"07-02": True, "07-04": False, "07-05": False, "07-06": False, "07-08": True, "07-09": False,
                  "07-10": True, "07-11": False, "11-29": False, "12-02": True}
    a = s.loc["2024-07-02"]
    assert (a.i_open, a.i_close, a.n) == (330, 719, 390)
    assert (a.o, a.h, a.l, a.c) == pytest.approx((100.33 - .25, 101.719, 99.33, 100.719))
    assert np.isnan(a.prev_c) and a.i_prev_close == -1
    assert s["n"].tolist()[2] == 369 and s["n"].tolist()[4] == 370
    # prev_c bỏ qua phiên không ok
    for d in ("2024-07-04", "2024-07-05", "2024-07-08"):
        assert (s.loc[d].prev_c, s.loc[d].i_prev_close) == (a.c, a.i_close)
    assert s.loc["2024-07-10"].prev_c == s.loc["2024-07-08"].c
    assert s.loc["2024-12-02"].prev_c == s.loc["2024-07-10"].c
    assert m.c[int(s.loc["2024-12-02"].i_prev_close)] == s.loc["2024-07-10"].c

    k = core.day_index(m, s)
    assert k.dtype == np.int32 and (k[:330] == -1).all() and (k[330:720] == 0).all() and (k[720:781] == -1).all()
    assert (np.bincount(k[k >= 0]) == s["n"]).all()
    k = core.day_index(m, s[s["ok"]])  # bảng đã lọc: số thứ tự theo bảng truyền vào
    assert np.bincount(k[k >= 0]).tolist() == [390, 370, 388, 390]


def test_sessions_rong():
    e = np.empty(0)
    assert len(core.sessions(core.M1(e.astype("i8"), e, e, e, e, e))) == 0


# ------------------------------------------------------------ mô phỏng
T0 = int(pd.Timestamp("2024-01-10 10:00", tz=NY).timestamp())
FLAT = (100, 100.5, 99.5, 100)


def bars(rows, side=1):
    """Nến (o,h,l,c) viết cho phía buy; side = −1 thì lật gương quanh 100."""
    o, h, l, c = np.array(rows, float).T
    if side < 0:
        o, h, l, c = 200 - o, 200 - l, 200 - h, 200 - c
    return core.M1(T0 + 60 * np.arange(len(o)), o, h, l, c, np.ones(len(o), "f4"))


def order(side=1, **kw):
    x = {**dict(mode="close", side=side, stop=98.0, target=106.0, i=0, i_last=3), **kw}
    if side < 0:
        x.update({k: 200 - x[k] for k in ("stop", "target", "level") if k in x})
    return pd.DataFrame([x])


def one(rows, side=1, cost=0.0, **kw):
    t = core.simulate(bars(rows, side), order(side, **kw), cost)
    assert len(t) == 1
    r = t.iloc[0].copy()
    if side < 0:
        r["entry"], r["exit"] = 200 - r["entry"], 200 - r["exit"]
    return r


both_sides = pytest.mark.parametrize("side", [1, -1])


@both_sides
@pytest.mark.parametrize("bar, reason, price, mfe, mae", [
    ((100, 101, 97, 99), "chạm stop", 98, 0, 1),
    ((100, 101, 98, 99), "chạm stop", 98, 0, 1),                 # chạm đúng mức
    ((100, 107, 99, 105), "chạm đích", 106, 3, 0.5),
    ((100, 106, 99, 105), "chạm đích", 106, 3, 0.5),
    ((101, 107, 97, 105), "chạm stop", 98, 0.5, 1),              # cả hai trong một nến → stop
    ((96, 107, 95, 105), "mở cửa vượt stop", 96, 0, 2),
    ((108, 109, 97, 100), "mở cửa vượt đích", 108, 4, 0),
])
def test_close_tung_nhanh(side, bar, reason, price, mfe, mae):
    r = one([FLAT, bar, FLAT, FLAT], side)
    assert (r.reason, r.entry, r.exit, r.i_entry, r.i_exit, r.bars) == (reason, 100, price, 0, 1, 1)
    assert (r.pnl, r.R, r.mfe_R, r.mae_R) == pytest.approx((price - 100, (price - 100) / 2, mfe, mae))


@both_sides
def test_het_gio(side):
    r = one([FLAT, (100, 103, 99, 102), (102, 104, 101, 101), (90, 90, 90, 90)], side, i_last=2)
    assert (r.reason, r.exit, r.i_exit, r.bars) == ("hết giờ", 101, 2, 2)
    assert (r.R, r.mfe_R, r.mae_R) == (0.5, 2, 0.5)


def test_khong_dich_va_vao_dung_nen_cuoi():
    r = one([FLAT, (100, 500, 99, 400), FLAT, FLAT], target=np.nan)
    assert (r.reason, r.exit, r.i_exit) == ("hết giờ", 100, 3)
    r = one([FLAT, FLAT], i_last=0, cost=0.001)
    assert (r.reason, r.i_exit, r.bars) == ("hết giờ", 0, 0) and r.pnl == pytest.approx(-0.1)


@both_sides
def test_nen_vao_khong_tinh_khi_vao_o_gia_dong(side):
    r = one([(100, 120, 80, 100), FLAT, FLAT, FLAT], side)
    assert (r.reason, r.mfe_R, r.mae_R) == ("hết giờ", 0.25, 0.25)


STOP = dict(mode="stop", level=101.0, i_from=1, i_to=2, stop=99.0, target=105.0, i_last=4, i=np.nan)


@both_sides
def test_lenh_cho_khop_dung_muc(side):
    r = one([(100, 110, 90, 100), FLAT, (100, 101, 99.5, 101), (101, 105, 100, 104), FLAT], side, **STOP)
    assert (r.entry, r.i_entry, r.exit, r.i_exit, r.reason, r.risk, r.R) == (101, 2, 105, 3, "chạm đích", 2, 2)


@both_sides
def test_lenh_cho_khop_o_gia_mo_khi_nhay_gia(side):
    r = one([FLAT, (103, 104, 102, 103), (103, 103, 98, 100), FLAT, FLAT], side, **STOP)
    assert (r.entry, r.i_entry, r.exit, r.reason) == (103, 1, 99, "chạm stop")
    assert (r.risk, r.R) == (4, -1)  # R theo giá vào thật, không theo mức chờ


@both_sides
def test_lenh_cho_khong_khop(side):
    rows = [FLAT, FLAT, FLAT, (101, 103, 100, 102), FLAT]  # chỉ chạm mức sau i_to
    t = core.simulate(bars(rows, side), order(side, **STOP))
    assert len(t) == 0 and {"R", "reason", "date"} <= set(t.columns)
    rows = [FLAT, FLAT, (101, 103, 100, 102), FLAT, FLAT]  # chạm mức trước i_to nhưng sau i_last
    assert len(core.simulate(bars(rows, side), order(side, **{**STOP, "i_last": 1}))) == 0


@both_sides
@pytest.mark.parametrize("bar, reason, price, mfe, mae", [
    ((100, 102, 98.5, 102), "chạm stop", 99, 0, 1),
    ((98, 106, 97, 106), "chạm stop", 99, 0, 1),        # mở dưới stop rồi mới lên khớp: vẫn tính thua ở stop
    ((100, 106, 98.5, 105), "chạm stop", 99, 0, 1),
    ((100, 106, 99.5, 105), "chạm đích", 105, 2, 0.75),
    ((107, 108, 106, 107), "chạm đích", 107, 0, 0.125),  # nhảy qua cả đích: thoát ngay ở giá vào
])
def test_lenh_cho_trong_chinh_nen_khop(side, bar, reason, price, mfe, mae):
    r = one([FLAT, bar, FLAT, FLAT, FLAT], side, **STOP)
    assert (r.i_entry, r.i_exit, r.reason, r.exit, r.bars) == (1, 1, reason, price, 0)
    assert (r.mfe_R, r.mae_R) == pytest.approx((mfe, mae))


def test_lenh_cho_khop_dung_nen_cuoi():
    r = one([FLAT, FLAT, (100, 102, 99.5, 101.5), FLAT, FLAT], **{**STOP, "i_last": 2})
    assert (r.reason, r.exit, r.i_exit) == ("hết giờ", 101.5, 2)


@both_sides
def test_chi_phi(side):
    r = core.simulate(bars([FLAT, (100, 107, 99, 105), FLAT, FLAT], side), order(side), 0.001).iloc[0]
    assert (r.pnl, r.ret, r.R) == pytest.approx((5.9, 0.059, 2.95))
    assert r.mfe_R == 3  # không trừ phí


def test_giu_cot_phu_chi_muc_va_thoi_gian():
    od = pd.concat([order(tag="a"), order(**STOP, tag="b"), order(tag="c", i=1)])
    od.index = [7, 5, 7]
    t = core.simulate(bars([FLAT] * 5), od)
    assert t.index.tolist() == [7, 7] and t["tag"].tolist() == ["a", "c"]
    assert t["t_in"].tolist() == [pd.Timestamp("2024-01-10 10:00"), pd.Timestamp("2024-01-10 10:01")]
    assert t["t_out"].iloc[0] == pd.Timestamp("2024-01-10 10:03")
    assert t["date"].iloc[0] == pd.Timestamp("2024-01-10")
    assert len(core.simulate(bars([FLAT] * 5), od.iloc[:0])) == 0


@pytest.mark.parametrize("bad", [dict(stop=101.0), dict(stop=100.0), dict(stop=np.nan), dict(target=99.0), dict(side=0),
                                 dict(i_last=99), dict(i=2, i_last=1), dict(mode="limit"), dict(i=np.nan)])
def test_lenh_vo_ly_thi_bao_loi(bad):
    with pytest.raises(ValueError):
        core.simulate(bars([FLAT] * 5), order(**bad))


# ------------------------------------------------------------ chống nhìn trước
def random_case(seed=3, n=3000, m=400):
    rng = np.random.default_rng(seed)
    c = 1000 + np.cumsum(rng.normal(0, 1, n))
    o = np.r_[1000, c[:-1]] + rng.normal(0, 0.6, n)
    h = np.maximum(o, c) + rng.exponential(0.7, n)
    l = np.minimum(o, c) - rng.exponential(0.7, n)
    m1 = core.M1(T0 + 60 * np.arange(n), o, h, l, c, np.ones(n, "f4"))
    i = rng.integers(0, n - 200, m)
    side = rng.choice([-1, 1], m)
    is_stop = rng.random(m) < 0.5
    ref = c[i] + np.where(is_stop, side * 2, 0)
    risk = rng.uniform(1, 15, m)
    od = pd.DataFrame(dict(mode=np.where(is_stop, "stop", "close"), side=side, i=i, i_from=i + 1, i_to=i + 40,
                           level=ref, stop=ref - side * risk, i_last=i + rng.integers(41, 150, m),
                           target=np.where(rng.random(m) < 0.2, np.nan, ref + side * 2 * risk)))
    return m1, od


def cut(m1, k):
    return core.M1(*(getattr(m1, x)[:k] for x in "tohlcv"))


def test_cat_cut_du_lieu_sau_i_last():
    m1, od = random_case()
    full = core.simulate(m1, od)
    assert full["reason"].nunique() == 5 and 0 < len(full) < len(od)  # đủ mọi nhánh, có lệnh không khớp
    for j in od.index[:150]:
        part = core.simulate(cut(m1, od.at[j, "i_last"] + 1), od.loc[[j]])
        pd.testing.assert_frame_equal(part, full.loc[full.index == j])


def test_doi_gia_sau_nen_thoat():
    m1, od = random_case()
    full = core.simulate(m1, od)
    for j in full.index[:150]:
        fake = core.M1(*(getattr(m1, x).copy() for x in "tohlcv"))
        for x in "ohlc":
            getattr(fake, x)[full.at[j, "i_exit"] + 1:] *= 3
        pd.testing.assert_frame_equal(core.simulate(fake, od.loc[[j]]), full.loc[[j]])


def test_doi_chieu_ban_viet_cham():
    """So với bản viết lại độc lập bằng Python thuần, theo đúng từng câu của đặc tả."""
    m1, od = random_case(seed=9)
    full = core.simulate(m1, od, 0.0)
    for j, x in od.iterrows():
        buy = x.side > 0
        # phía sell: lật dấu giá để dùng chung luật của phía buy
        o, h, l, c = (m1.o, m1.h, m1.l, m1.c) if buy else (-m1.o, -m1.l, -m1.h, -m1.c)
        st, tg, lv = (x.stop, x.target, x.level) if buy else (-x.stop, -x.target, -x.level)
        res = None
        if x["mode"] == "close":
            e, entry = x.i, c[x.i]
        else:
            hits = [k for k in range(x.i_from, x.i_to + 1) if h[k] >= lv]
            if not hits:
                assert j not in full.index
                continue
            e = hits[0]
            entry = max(lv, o[e])
            res = (e, st) if l[e] <= st else (e, max(tg, entry)) if h[e] >= tg else None
        k = e
        while res is None:
            if k == x.i_last:
                res = (k, c[k])
                break
            k += 1
            if o[k] <= st or o[k] >= tg:
                res = (k, o[k])
            elif l[k] <= st:
                res = (k, st)
            elif h[k] >= tg:
                res = (k, tg)
        r = full.loc[j]
        assert (r.i_entry, r.i_exit) == (e, res[0])
        assert r.pnl == pytest.approx(res[1] - entry)


# ------------------------------------------------------------ số đo
def trades(rows):
    d, R, reason = zip(*rows)
    return pd.DataFrame({"date": pd.to_datetime(list(d)), "R": R, "ret": np.array(R) / 1000, "reason": reason})


T = trades([("2024-07-01", 2.0, "chạm đích"), ("2024-07-02", -1.0, "chạm stop"), ("2024-07-05", 3.0, "mở cửa vượt đích"),
            ("2024-09-03", -1.0, "chạm stop"), ("2024-09-04", 0.0, "hết giờ")])


def test_summary():
    s = core.summary(T, ("2024-07-01", "2024-07-08"))
    assert s["per_day"] == 1.0  # 1,2,3,5,8 tháng 7: bỏ ngày lễ 4/7 và cuối tuần
    assert s["per_year"] == pytest.approx(5 / (8 / 365.25))
    assert (s["n"], s["win_pct"], s["target_pct"], s["total_R"]) == (5, 40, 40, 3)
    assert (s["avg_R"], s["avg_win_R"], s["pf"], s["exp_pct"]) == pytest.approx((0.6, 2.5, 2.5, 0.06))
    assert s["avg_loss_R"] == pytest.approx(-2 / 3)
    e = core.summary(T.iloc[:0])
    assert e["n"] == 0 and e["total_R"] == 0 and np.isnan(e["avg_R"])


def test_by_span():
    x = core.by_span(T, {"bảy": ("2024-07-01", "2024-07-05"), "tám": ("2024-08-01", "2024-08-31"),
                         "chín": ("2024-09-04", "2024-09-30")})
    assert x["n"].tolist() == [3, 0, 1] and x.loc["bảy", "total_R"] == 4 and x.loc["tám", "per_day"] == 0


def test_boot_blocks():
    b = core.boot_blocks(T, reps=20000)
    assert b == core.boot_blocks(T, reps=20000) and b["mean"] == pytest.approx(0.6)
    # 3 tháng (+4/3 lệnh, 0/0 lệnh, −1/2 lệnh); bỏ mẫu toàn tháng trống → liệt kê hết 26 tổ hợp
    import itertools
    combos = [(sum(x[0] for x in p), sum(x[1] for x in p)) for p in itertools.product([(4, 3), (0, 0), (-1, 2)], repeat=3)]
    exact = [a / k for a, k in combos if k]
    assert b["p_le0"] == pytest.approx(np.mean([x <= 0 for x in exact]), abs=0.015)
    assert (b["p5"], b["p95"]) == pytest.approx((-0.5, 4 / 3))
    assert np.isnan(core.boot_blocks(T.iloc[:0])["mean"])


# ------------------------------------------------------------ dữ liệu thật
@pytest.fixture(scope="module")
def real():
    if not core.m1_path().exists():
        pytest.skip("chưa có npz trong bộ đệm")
    return core.sessions(core.load_m1())


def test_that_du_phien(real):
    cov = core.load_coverage()
    full = [y for y in cov.index if y >= 2019 and cov.at[y, "thieu"] + cov.at[y, "hong"] == 0]
    if not full:
        pytest.skip("chưa tải trọn năm nào từ 2019")
    per_year = real["ok"].groupby(real.index.year).sum()
    assert all(per_year.get(y, 0) >= 200 for y in full), per_year


def test_that_khop_ndx(real):
    ndx = pd.read_csv(Path(core.__file__).parents[1] / "data" / "NDX_1d.csv")
    ndx.index = pd.to_datetime(ndx["t"], unit="s", utc=True).dt.tz_convert(NY).dt.tz_localize(None).dt.normalize()
    gap = (real.loc[real["ok"], "c"] / ndx["c"] - 1).abs().dropna()
    if len(gap) < 20:
        pytest.skip("chưa đủ phiên ok để so")
    assert gap.median() < 0.001
