"""Test bộ máy swing: chỉ báo tính tay, từng quy tắc khớp, phí, không chồng lệnh, không nhìn trước."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from engine import swing as sw  # noqa: E402

FREE = dict(round_trip=0.0, financing=False)


def frame(bars, rate=0.0):
    df = pd.DataFrame(bars, columns=list("ohlc"), dtype=float)
    df.index = pd.bdate_range("2020-01-01", periods=len(df))
    df["rate"] = rate
    return df


def indicators(df, atr=1.0, sma_exit=1e9):
    return pd.DataFrame({"atr": atr, "sma_exit": sma_exit, "trend": True, "signal": False}, index=df.index)


def trade(bars, ex, signal_at=(0,), rate=0.0, rule=sw.Rule(), **ind):
    df = frame(bars, rate)
    sig = np.isin(np.arange(len(df)), signal_at)
    return sw.run(df, rule, ex, signal=sig, ind=indicators(df, **ind))


FLAT = (100, 100.5, 99.5, 100)
B = sw.exit_b(2, 3, **FREE)  # ATR = 1, vào 100: stop 98, đích 106


# ------------------------------------------------------------ chỉ báo
def test_sma_tinh_tay():
    x = sw.sma(pd.Series([1.0, 2, 3, 7]), 3)
    assert np.isnan(x[1]) and x[2] == 2 and x[3] == 4


def test_rsi_tinh_tay():
    # Δ = +2, −1, −1: up = 2, 1, 0.5 ; dn = 0, 0.5, 0.75
    x = sw.rsi(pd.Series([10.0, 12, 11, 10]))
    assert np.isnan(x[0])
    assert x[1:].tolist() == pytest.approx([100, 100 - 100 / (1 + 1 / 0.5), 100 - 100 / (1 + 0.5 / 0.75)])


def test_atr_co_khoang_trong_gia():
    df = frame([(10, 11, 9, 10), (14, 15, 13, 14), (10, 11, 10, 10)])
    assert sw.atr(df, 2).iloc[2] == pytest.approx((5 + 4) / 2)  # TR: 15−10 ; 14−10


def test_ibs():
    assert sw.ibs(frame([(10, 12, 8, 9)])).iloc[0] == 0.25


def test_tin_hieu_dung_dinh_nghia():
    df = sw.load("QQQ")
    s = sw.signals(df)
    c, r = df["c"].to_numpy(), s["rsi"].to_numpy()
    for d in range(200, len(df), 7):
        trend = c[d] > c[d - 199:d + 1].mean()
        dip = r[d] < 10 or c[d] < c[d - 1] < c[d - 2] < c[d - 3]
        assert s["signal"].iloc[d] == (trend and dip)
    assert not s["signal"].iloc[:199].any()


# ------------------------------------------------------------ quy tắc khớp
@pytest.mark.parametrize("bar, reason, price", [
    ((97, 107, 96, 100), 1, 97),      # mở cửa vượt stop: thoát ở giá mở
    ((107, 108, 97, 100), 2, 107),    # mở cửa vượt đích: chốt ở giá mở dù sau đó thủng stop
    ((100, 107, 97, 100), 3, 98),     # cùng ngày chạm cả hai: tính stop
    ((100, 101, 98, 100), 3, 98),     # chạm đúng giá stop
    ((100, 106, 99, 100), 4, 106),    # chạm đúng giá đích
])
def test_khop_stop_dich(bar, reason, price):
    t = trade([FLAT, FLAT, bar, FLAT], B).iloc[0]
    assert (t.reason, t.exit, t.i_exit, t.days) == (reason, price, 2, 2)
    assert t.R == pytest.approx((price - 100) / 2)


def test_ngay_tin_hieu_khong_cham_stop():
    assert trade([(100, 120, 80, 100), FLAT, FLAT], B).iloc[0].reason == 0


def test_het_so_ngay_giu():
    bars = [FLAT] * 3 + [(100, 101, 99, 100.7)] + [FLAT] * 3
    t = trade(bars, sw.exit_b(2, 3, max_hold=3, **FREE)).iloc[0]
    assert (t.reason, t.i_exit, t.exit) == (6, 3, 100.7)


def test_thoat_a_khi_dong_tren_sma():
    bars = [FLAT, (100, 100, 97, 98), (98, 103, 98, 102), FLAT]
    t = trade(bars, sw.exit_a(**FREE), sma_exit=[99, 99, 101, 99]).iloc[0]
    assert (t.reason, t.i_exit, t.exit) == (5, 2, 102)
    assert t.mae == pytest.approx(-0.03) and t.i_mae == 1


def test_thoat_a_stop_phan_tram_uu_tien_hon_sma():
    bars = [FLAT, (100, 104, 96, 103)]
    t = trade(bars, sw.exit_a(stop_pct=0.03, **FREE), sma_exit=99).iloc[0]
    assert (t.reason, t.exit) == (3, 97)
    assert t.mae == pytest.approx(-0.03)  # đáy 96 nằm sau lúc đã thoát


def test_vao_gia_mo_hom_sau():
    bars = [FLAT, (102, 103, 99.9, 101), FLAT]
    t = trade(bars, sw.exit_b(2, 3, entry="next_open", **FREE)).iloc[0]
    assert (t.i_entry, t.entry, t.exit, t.i_exit, t.days) == (1, 102, 100, 1, 0)


def test_vao_tre_mot_ngay():
    t = trade([FLAT, (100, 103, 90, 102), FLAT, FLAT], sw.exit_b(2, 3, entry="next_close", **FREE)).iloc[0]
    assert (t.i_entry, t.entry, t.exit, t.i_exit) == (1, 102, 100, 2)


def test_phia_sell_doi_xung():
    t = trade([FLAT, (100, 101, 93, 95)], B, rule=sw.Rule(side=-1)).iloc[0]
    assert (t.reason, t.exit) == (4, 94) and t.ret == pytest.approx(0.06)


# ------------------------------------------------------------ phí, chồng lệnh, đường vốn
def test_phi_giu_lenh_dung_so_ngay():
    df = frame([FLAT] * 6)
    df["rate"] = [2.52, 5.04, 7.56, 99, 99, 99]  # đêm 0→1, 1→2, 2→3
    ex = sw.exit_a(max_hold=3, surcharge=0.0252)
    t = sw.run(df, ex=ex, signal=np.arange(6) == 0, ind=indicators(df)).iloc[0]
    assert t.days == 3
    assert t.fee_hold == pytest.approx(0.0001 + 0.0002 + 0.0003 + 3 * 0.0001)
    assert t.ret == pytest.approx(-0.0002 - 0.0009)


def test_khong_chong_lenh():
    t = trade([FLAT] * 10, sw.exit_a(max_hold=3, **FREE), signal_at=range(10))
    assert t.i_entry.tolist() == [0, 3, 6, 9]
    for ex in (sw.exit_a(), sw.exit_b(), sw.exit_a(entry="next_open"), sw.exit_a(entry="next_close")):
        t = sw.run(sw.load("QQQ"), ex=ex)
        assert (t.i_entry.to_numpy()[1:] >= t.i_exit.to_numpy()[:-1]).all()


@pytest.mark.parametrize("ex", [sw.exit_a(), sw.exit_b(2, 3), sw.exit_a(entry="next_open")])
def test_duong_von_khop_bang_lenh(ex):
    df = sw.load("QQQ")
    t = sw.run(df, ex=ex)
    eq = sw.equity(df, t, ex)
    assert eq.iloc[-1] == pytest.approx((1 + t.ret).prod())


def test_duong_von_danh_gia_theo_ngay():
    df = frame([FLAT, (100, 100, 90, 90), (90, 105, 90, 105), FLAT])
    ex = sw.exit_a(max_hold=2, **FREE)
    t = sw.run(df, ex=ex, signal=np.arange(4) == 0, ind=indicators(df))
    eq = sw.equity(df, t, ex)
    assert eq.tolist() == pytest.approx([1, 0.9, 1.05, 1.05])
    assert sw.curve_stats(eq)["maxdd"] == pytest.approx(-0.1)


# ------------------------------------------------------------ không nhìn trước, đổi hợp đồng
@pytest.mark.parametrize("m", [900, 2500, 5000])
@pytest.mark.parametrize("ex", [sw.exit_a(stop_atr=3), sw.exit_b(2, 3)])
def test_khong_nhin_truoc(m, ex):
    df = sw.load("QQQ")
    full, cut = sw.run(df, ex=ex), sw.run(df.iloc[:m], ex=ex)
    full = full[full.i_exit < m].reset_index(drop=True)
    cut = cut[cut.closed].reset_index(drop=True)
    assert len(cut) >= 3
    pd.testing.assert_frame_equal(full, cut)


def test_ngay_doi_hop_dong():
    idx = pd.bdate_range("2024-01-01", "2024-12-31")
    d = idx[sw.roll_days(idx)].strftime("%m-%d").tolist()
    assert d[:4] == ["03-15", "03-18", "06-21", "06-24"]
    t = pd.DataFrame({"i_entry": [0, 5, 6], "i_exit": [5, 6, 9]})
    assert sw.crosses(t, np.array([6])).tolist() == [False, True, False]


def test_bu_gia_hop_dong_noi():
    idx = pd.bdate_range("2024-01-01", "2024-12-31")
    rng = np.random.default_rng(0)
    c = 100 * np.cumprod(1 + rng.normal(0, .01, len(idx)))
    ndx = pd.DataFrame({k: c for k in "ohlc"}, index=idx)
    jump = np.where(idx >= "2024-06-24", 1.02, 1) * np.where(idx >= "2024-09-23", 1.01, 1)
    adj = sw.back_adjust(ndx.mul(jump, axis=0), ndx)
    assert adj["c"].pct_change().to_numpy()[1:] == pytest.approx(ndx["c"].pct_change().to_numpy()[1:])
    assert adj["c"].iloc[-1] == pytest.approx(c[-1] * 1.02 * 1.01)
