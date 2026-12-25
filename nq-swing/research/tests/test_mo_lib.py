"""Test thư viện mổ lệnh: đặc điểm không nhìn trước, mô phỏng B viết lại trùng engine, biến thể dời stop đúng tay."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mo_lib as mo  # noqa: E402
from mo_lib import sw  # noqa: E402


@pytest.fixture(scope="module")
def qqq():
    return mo.Market("QQQ")


def test_dac_diem_khong_nhin_truoc(qqq):
    cut = 3000
    df = qqq.df.iloc[:cut]
    f = mo.features(df, sw.signals(df), mo.load_vix())
    pd.testing.assert_frame_equal(f, qqq.f.iloc[:cut])


def test_dac_diem_tinh_tay(qqq):
    d, c, h = 2500, qqq.df["c"].to_numpy(), qqq.df["h"].to_numpy()
    f = qqq.f.iloc[d]
    assert f["cach_sma200"] == pytest.approx(c[d] / c[d - 199:d + 1].mean() - 1)
    assert f["tu_dinh20"] == pytest.approx(c[d] / h[d - 19:d + 1].max() - 1)
    assert f["loi_60ngay"] == pytest.approx(c[d] / c[d - 60] - 1)
    atr_pct = (qqq.ind["atr"] / qqq.df["c"]).to_numpy()
    assert f["atr_so_1nam"] == pytest.approx(atr_pct[d] / np.median(atr_pct[d - 249:d + 1]))


@pytest.mark.parametrize("k, rr", [(2, 3), (2, 4), (1, 3)])
def test_sim_b_trung_engine(qqq, k, rr):
    a = qqq.run(qqq.exit_b(k, rr))
    b = mo.sim_b(qqq, k=k, rr=rr)
    assert len(a) == len(b) > 50
    for col in ("i_entry", "i_exit", "reason"):
        assert a[col].tolist() == b[col].tolist()
    assert b["R"].to_numpy() == pytest.approx(a["R"].to_numpy(), abs=1e-12)


def test_duong_di_cua_lenh(qqq):
    t = qqq.run(qqq.exit_a())
    c, h = qqq.df["c"].to_numpy(), qqq.df["h"].to_numpy()
    for _, x in t.iloc[::17].iterrows():
        e, j = int(x.i_entry), int(x.i_exit)
        assert x.mfe == pytest.approx(max(h[e + 1:j + 1].max() / x.entry - 1, 0))
        if j - e >= 2:
            assert x.r2 == pytest.approx(c[e + 2] / x.entry - 1)
        else:
            assert np.isnan(x.r2)


def _toy(bars, atr=1.0):
    df = pd.DataFrame(bars, columns=list("ohlc"), dtype=float)
    df.index = pd.bdate_range("2020-01-01", periods=len(df))
    df["rate"] = 0.0
    m = mo.Market.__new__(mo.Market)
    m.symbol, m.financing, m.df = "toy", False, df
    m.ind = pd.DataFrame({"atr": atr, "sma_trend": 0.0, "sma_exit": 1e9}, index=df.index)
    m.f = pd.DataFrame(index=df.index)
    m.sig = np.arange(len(df)) == 0
    return m


FLAT = (100, 100.5, 99.5, 100)


def test_doi_stop_ve_hoa_von():
    # vào 100, stop 98, đích 106. Ngày 1 đóng 103 (+1,5 R) → stop dời về 100. Ngày 2 thủng 100 → thoát 100.
    m = _toy([FLAT, (100, 103.5, 100, 103), (103, 103, 99, 99.5), FLAT])
    t = mo.sim_b(m, be_at=1.5).iloc[0]
    assert (t.reason, t.exit, t.i_exit) == (3, 100, 2)
    t = mo.sim_b(m, max_hold=3).iloc[0]            # không dời stop: 99 chưa chạm 98, giữ tới hết số ngày
    assert (t.reason, t.i_exit) == (6, 3)


def test_doi_stop_chi_co_hieu_luc_tu_hom_sau():
    # cùng ngày vừa lên 103 vừa về 99,5: stop vẫn là 98 nên chưa thoát trong ngày đó
    m = _toy([FLAT, (100, 103.5, 99.5, 103), (103, 104, 102, 103), (103, 106.5, 103, 106)])
    t = mo.sim_b(m, be_at=1.5).iloc[0]
    assert (t.reason, t.exit, t.i_exit) == (4, 106, 3)


def test_thoat_theo_thoi_gian():
    # tới ngày thứ 2 giá đóng chưa lãi 0,5 R (= 101) → thoát ở giá đóng
    m = _toy([FLAT, (100, 100.6, 99.6, 100.2), (100.2, 100.9, 99.9, 100.4), FLAT])
    t = mo.sim_b(m, time_days=2, time_min=0.5).iloc[0]
    assert (t.reason, t.exit, t.i_exit) == (8, 100.4, 2)


def test_thoat_khi_dong_duoi_sma200():
    m = _toy([FLAT, (100, 100.5, 99, 99.2), FLAT])
    m.ind["sma_trend"] = 99.5
    t = mo.sim_b(m, exit_below_trend=True).iloc[0]
    assert (t.reason, t.exit, t.i_exit) == (7, 99.2, 1)


def test_thoat_a_khi_dong_duoi_sma200(qqq):
    ind = qqq.ind_exit_below_trend()
    t = qqq.run(qqq.exit_a(), ind=ind)
    c, s200, s5 = qqq.c, qqq.ind["sma_trend"].to_numpy(), qqq.ind["sma_exit"].to_numpy()
    for _, x in t.iterrows():
        e, j = int(x.i_entry), int(x.i_exit)
        for q in range(e + 1, j):                       # trước ngày thoát: chưa hồi và chưa gãy
            assert not c[q] > s5[q] and not c[q] < s200[q]
        assert c[j] > s5[j] or c[j] < s200[j] or j - e >= 20


def test_xac_suat_hoan_vi():
    rng = np.random.default_rng(0)
    assert mo.perm_p(rng.normal(1, 1, 200), rng.normal(0, 1, 200)) < 0.001
    assert 0.2 < mo.perm_p(rng.normal(0, 1, 200), rng.normal(0, 1, 200)) < 0.8
