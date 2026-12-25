"""Test phần đo "tăng số lệnh" khung ngày: điều kiện vào không nhìn trước, tách đúng phần lệnh thêm, luật chọn."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mo_lib as mo  # noqa: E402
import tang_so_lenh as ts  # noqa: E402
from mo_lib import sw  # noqa: E402


@pytest.fixture(scope="module")
def q():
    return ts.M("QQQ")


def test_variants_do_not_look_ahead(q):
    cut = 4000
    df = q.df.iloc[:cut]
    short = ts.variants(df, sw.signals(df))
    for name, s in q.v.items():
        assert (s.iloc[:cut].to_numpy(bool) == short[name].to_numpy(bool)).all(), name


def test_variant_nesting_and_base_matches_engine(q):
    v = q.v
    assert (v[ts.BASE] == q.ind["signal"]).all()                            # luật gốc trùng tín hiệu của engine
    for wide in (ts.WIDE, "gốc hoặc IBS<0,3", "gốc hoặc RSI2<25 hoặc IBS<0,3", ts.BOTH, ts.COMBO):
        assert not (v[ts.BASE] & ~v[wide]).any(), wide                      # bản nới chứa trọn luật gốc
    below = v[ts.BOTH] & ~v[ts.BASE]
    assert below.any() and not (below & q.ind["trend"]).any()               # phần thêm của BOTH chỉ nằm dưới SMA200


def test_added_trades_are_exactly_the_non_base_signals(q):
    a, t = ts.added(q, ts.WIDE), q.run(ts.WIDE)
    base = q.v[ts.BASE].to_numpy(bool)
    assert not base[a["i_signal"]].any() and len(a) == int((~base[t["i_signal"]]).sum()) and 0 < len(a) < len(t)


def test_row_counts_and_years(q):
    t = q.run(ts.BASE)
    d = ts.row(q, t, mo.CHECK)
    x = mo.part(t, mo.CHECK)
    assert d["n"] == len(x) and d["kv"] == pytest.approx(100 * x["ret"].mean())
    assert d["nam"] == pytest.approx(len(x) / q.years(mo.CHECK)) and 13 < q.years(mo.CHECK) < 14.2


def test_pick_follows_the_written_rule(q):
    best = ts.pick_wide(q)
    rows = {n: ts.row(q, q.run(n), mo.FIND) for n in q.v if not n.startswith("*") and n != ts.BASE}
    ok = {n: r["tong_nam"] for n, r in rows.items() if r.get("kv", 0) >= 0.30}
    assert best == max(ok, key=ok.get)


def test_boot_year_extremes():
    span = ("2001-01-01", "2010-12-31")
    dates = pd.to_datetime([f"{y}-06-01" for y in range(2001, 2011)])
    win = pd.DataFrame({"date_in": dates, "ret": 0.01})
    mix = pd.DataFrame({"date_in": dates, "ret": np.tile([0.01, -0.01], 5)})
    assert ts.boot_year(win, span) == 0 and 0.3 < ts.boot_year(mix, span) < 0.8


def test_short_mirror_is_sell_side_and_respects_trend_filter(q):
    t, b = ts.short_rows(q, both=False), ts.short_rows(q, both=True)
    c, sma200 = q.df["c"].to_numpy(), q.ind["sma_trend"].to_numpy()
    i = t["i_signal"].to_numpy()
    assert len(t) > 50 and (c[i] < sma200[i]).all()                          # đúng đối xứng: chỉ sell khi giá dưới SMA200
    assert len(b) > len(t) and (c[b["i_signal"].to_numpy()] > sma200[b["i_signal"].to_numpy()]).any()
    k = t.iloc[0]
    gross = -(c[int(k["i_exit"])] / c[int(k["i_entry"])] - 1)                # sell: lãi khi giá giảm
    assert k["ret"] == pytest.approx(gross, abs=0.01) and np.sign(k["ret"]) == np.sign(gross) or abs(gross) < 0.002
    rule = sw.Rule(side=-1)
    assert (sw.signals(q.df, rule)["signal"].to_numpy(bool)[i]).all()        # trùng tín hiệu sell của engine


def test_month_turn_uses_calendar_only(q):
    t = ts.month_turn_rows(q)
    idx, c = q.df.index, q.df["c"].to_numpy()
    e, j = t["i_entry"].to_numpy(), t["i_exit"].to_numpy()
    assert (j - e == 4).all() and 11.5 <= len(t) / q.years(("1900-01-01", "2100-01-01")) <= 12.1
    assert (idx[e + 1].month != idx[e + 2].month).all() and (idx[e].month == idx[e + 1].month).all()   # e = ngày áp chót
    assert (idx[j].month == idx[e + 2].month).all()                                                      # thoát ở tháng mới
    k = t.iloc[10]
    assert k["ret"] < c[int(k["i_exit"])] / c[int(k["i_entry"])] - 1                                    # đã trừ phí
    assert k["ret"] == pytest.approx(c[int(k["i_exit"])] / c[int(k["i_entry"])] - 1, abs=0.003)


def test_overlap_counts_entries_inside_other_holding_days():
    held = set(pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"]))
    d = pd.Series(pd.to_datetime(["2019-12-30", "2020-01-03", "2020-01-07", "2020-01-06"]))
    assert ts.overlap(d, held) == pytest.approx(2 / 3)          # lệnh 2019-12-30 nằm trước dữ liệu bên kia nên không tính
