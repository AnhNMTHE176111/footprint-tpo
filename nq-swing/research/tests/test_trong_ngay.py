"""Test thư viện luật trong ngày: lưới phiên × phút, biên độ thường lệ, và CHỐNG NHÌN TRƯỚC cho từng họ."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import trong_ngay_lib as tn  # noqa: E402
from trong_ngay_lib import core  # noqa: E402
import trong_ngay as runner  # noqa: E402

NY_OPEN_UTC = 14 * 3600 + 30 * 60      # 09:30 New York mùa đông = 14:30 UTC


def make(seed=0, n_days=45, skip=()):
    """Nến 1 phút giả: các ngày làm việc từ 2024-01-08 (mùa đông), mỗi phiên 390 nến; `skip` = [(ngày thứ, phút)] bị thiếu."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2024-01-08", periods=n_days)
    t, o, h, l, c = [], [], [], [], []
    px = 17000.0
    for k, day in enumerate(days):
        px *= 1 + rng.normal(0, 0.004)                           # khoảng trống qua đêm
        for m in range(390):
            if (k, m) in skip:
                continue
            a = px
            px *= 1 + rng.normal(0, 0.0006)
            hi, lo = max(a, px) * (1 + abs(rng.normal(0, 0.0002))), min(a, px) * (1 - abs(rng.normal(0, 0.0002)))
            t.append(int(day.timestamp()) + NY_OPEN_UTC + 60 * m)
            o.append(a); h.append(hi); l.append(lo); c.append(px)
    f = lambda x: np.array(x, float)  # noqa: E731
    m1 = core.M1(np.array(t, "i8"), f(o), f(h), f(l), f(c), np.ones(len(t), "f4"))
    ctx = pd.DataFrame({"atr_pct": 0.012, "up": rng.random(len(days) + 5) < 0.6, "dip": rng.random(len(days) + 5) < 0.3, "ibs": 0.5},
                       index=pd.bdate_range("2024-01-01", periods=len(days) + 5))
    return m1, ctx


def test_grid_and_sigma():
    m1, ctx = make(skip={(20, 0), (20, 100), (20, 101)})
    d = tn.build(m1, ctx)
    assert d.n > 30 and d.C.shape == (d.n, 390)
    s = int(np.flatnonzero(d.ses.index == pd.bdate_range("2024-01-08", periods=45)[20])[0])
    a = d.ses["i_open"].iloc[s]
    assert d.I[s, 0] == a and d.I[s, 1] == a                    # nến 09:30 thiếu: phút 0 mượn nến 09:31
    assert d.I[s, 101] == d.I[s, 99] and np.isnan(d.H[s, 100])  # phút thiếu giữ nến liền trước, không có đỉnh đáy riêng
    assert (d.m1.c[d.I] == d.C).all()
    k = 20
    want = np.abs(d.C[k - 14:k] / d.ses["o"].to_numpy()[k - 14:k, None] - 1).mean(0)
    assert np.allclose(d.sigma[k], want) and np.isnan(d.sigma[13]).all() and not np.isnan(d.sigma[14]).any()


def test_previous_day_columns_use_only_the_past():
    m1, ctx = make()
    d = tn.build(m1, ctx)
    full = core.sessions(m1)
    for s in (5, 17, 30):
        day = d.ses.index[s]
        before = full[full.index < day].iloc[-1]
        assert d.ses["pdh"].iloc[s] == before["h"] and d.ses["prev_c"].iloc[s] == before["c"]
        assert d.ses["up"].iloc[s] == ctx["up"][ctx.index < day].iloc[-1]


FAMILIES = [(fn, kw) for cfgs in runner.configs().values() for fn, kw, _ in cfgs.values()]


def decided_at(o):
    """Nến cuối cùng mà lệnh cần biết để được đặt."""
    return np.where(o["mode"] == "close", o["i"], o["i_from"] - 1).astype("i8")


@pytest.mark.parametrize("seed", [1, 2])
def test_no_lookahead_in_any_family(seed):
    """Xáo mọi nến SAU một thời điểm: các lệnh đã được quyết định tới thời điểm đó không được đổi."""
    m1, ctx = make(seed)
    d = tn.build(m1, ctx)
    s, m = 31, 200
    cut = d.I[s, m]
    rng = np.random.default_rng(99)
    noise = lambda x: np.r_[x[:cut + 1], x[cut + 1:] * (1 + rng.normal(0, 0.01, len(x) - cut - 1))]  # noqa: E731
    c2 = noise(m1.c)
    m2 = core.M1(m1.t, noise(m1.o), np.maximum(noise(m1.h), c2), np.minimum(noise(m1.l), c2), c2, m1.v)
    d2 = tn.build(m2, ctx)
    assert (d.ses.index == d2.ses.index).all()
    seen = 0
    for fn, kw in FAMILIES:
        a, b = fn(d, **kw), fn(d2, **kw)
        a, b = a[decided_at(a) <= cut].reset_index(drop=True), b[decided_at(b) <= cut].reset_index(drop=True)
        seen += len(a)
        pd.testing.assert_frame_equal(a.drop(columns=["i_to", "i_last"]), b.drop(columns=["i_to", "i_last"]), check_dtype=False)
    assert seen > 200


def test_orb_levels_and_first_fill():
    m1, ctx = make(3)
    d = tn.build(m1, ctx)
    o = tn.orb(d, 15)
    s = 20
    x = o[o["s"] == s]
    hi, lo = np.nanmax(d.H[s, :15]), np.nanmin(d.L[s, :15])
    buy, sell = x[x["side"] == 1].iloc[0], x[x["side"] == -1].iloc[0]
    assert (buy["level"], buy["stop"], sell["level"], sell["stop"]) == (hi, lo, lo, hi)
    assert buy["target"] == pytest.approx(hi + 2 * (hi - lo)) and buy["i_from"] == d.I[s, 14] + 1
    t = tn.run(d, o, one_per_day=True)
    assert t["s"].is_unique and len(t) > 20
    both = tn.run(d, o)
    first = both.sort_values("i_entry").groupby("s").head(1)
    assert set(t.index) <= set(first.index)


def test_gap_target_is_previous_close_and_last_hour_holds_to_close():
    m1, ctx = make(4)
    d = tn.build(m1, ctx)
    g = tn.gap(d, 0.1)
    assert len(g) > 5
    pc = d.ses["prev_c"].to_numpy()[g["s"].to_numpy(int)]
    assert np.allclose(g["target"], pc) and np.allclose(np.abs(g["target"] - d.C[g["s"], 0]), 2 * np.abs(g["stop"] - d.C[g["s"], 0]))
    lh = tn.last_hour(d, 360, "day")
    t = tn.run(d, lh)
    assert (t["i_exit"] == d.I[t["s"], 389]).all() and (t["reason"] == "hết giờ").all()


def test_fail_break_enters_after_close_back_inside():
    m1, ctx = make(5)
    d = tn.build(m1, ctx)
    o = tn.prev_extreme_fail(d, wait=60)
    assert len(o) > 3
    for r in o.itertuples():
        s = int(r.s)
        m = int(np.flatnonzero(d.I[s] == r.i)[-1])
        level = d.ses["pdh"].iloc[s] if r.side < 0 else d.ses["pdl"].iloc[s]
        assert m % 5 == 4 and r.side * (d.C[s, m] - level) > 0                       # nến 5 phút đã đóng trở lại bên trong
        ext = np.nanmax(d.H[s, :m + 1]) if r.side < 0 else np.nanmin(d.L[s, :m + 1])
        assert r.side * (level - ext) >= 0 and r.side * (r.stop - d.C[s, m]) < 0      # đã từng vượt mức; stop nằm phía lỗ


def test_bar_dip_one_position_and_exit_rule():
    m1, ctx = make(6)
    ctx["up"] = True
    d = tn.build(m1, ctx)
    o = tn.bar_dip(d, 30, rsi_level=30)
    assert len(o) > 20
    assert (o["i"].to_numpy()[1:] >= o["i_last"].to_numpy()[:-1]).all()            # không chồng lệnh
    ends = np.arange(29, 390, 30)
    close = d.C[:, ends].ravel()
    bar_i = d.I[:, ends].ravel()
    sma = pd.Series(close).rolling(5).mean().to_numpy()
    for r in o.head(15).itertuples():
        k, j = int(np.flatnonzero(bar_i == r.i)[0]), int(np.flatnonzero(bar_i == r.i_last)[0])
        assert j > k and not (close[k + 1:j] > sma[k + 1:j]).any()                  # chưa hồi trước nến thoát
        assert close[j] > sma[j] or j - k == 20 or j == len(close) - 1
    intraday = tn.bar_dip(d, 30, rsi_level=30, overnight=False)
    t = tn.run(d, intraday)
    assert (t["t_in"].dt.normalize() == t["t_out"].dt.normalize()).all() and len(t) > 10
