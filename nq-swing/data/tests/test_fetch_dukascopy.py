"""Test tải + giải mã Dukascopy. Không gọi mạng: phiên kết nối được thay bằng đồ giả."""
import datetime as dt
import lzma
import os
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fetch_dukascopy as fd  # noqa: E402

END = dt.date(2024, 3, 5)


def bi5(rows):
    """rows: (giây, o, h, l, c, v) theo giá thật → file .bi5 (thứ tự trong file là o, c, l, h)."""
    raw = b"".join(struct.pack(">5If", t, *(round(x * 1000) for x in (o, c, l, h)), v) for t, o, h, l, c, v in rows)
    return lzma.compress(raw, format=lzma.FORMAT_ALONE)


class Reply:
    def __init__(self, status, content=b""):
        self.status_code, self.content = status, content


class FakeSession:
    """Trả lần lượt các câu trả lời đã soạn; hết thì lặp câu cuối."""
    script, urls = [], []

    def __init__(self):
        self.headers = {}

    def get(self, url, timeout=None):
        FakeSession.urls.append(url)
        r = FakeSession.script.pop(0) if len(FakeSession.script) > 1 else FakeSession.script[0]
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("NQ_SWING_CACHE", str(tmp_path))
    monkeypatch.setattr(fd.requests, "Session", FakeSession)
    monkeypatch.setattr(fd.time, "sleep", lambda s: None)
    FakeSession.urls = []
    return tmp_path / "duka" / "raw"


GOOD = bi5([(0, 100, 102, 99, 101, 5)])


def test_giai_ma_ngay():
    t0 = fd.utc_seconds(dt.date(2024, 1, 2))
    x = fd.decode(bi5([(0, 100.5, 102.25, 99.125, 101, 5.5), (60, 101, 101, 101, 101, 0)]), t0)
    assert t0 == 1704153600
    assert x["t"].tolist() == [t0, t0 + 60]
    assert x[0].tolist() == (t0, 100.5, 102.25, 99.125, 101.0, 5.5)
    assert x["v"][1] == 0  # giải mã giữ nguyên, việc bỏ nến v == 0 là của build_m1


def test_giai_ma_gio_tinh_tu_dau_thang():
    t0 = fd.utc_seconds(dt.date(2024, 2, 1))
    x = fd.decode(bi5([(3600 * 30, 1, 2, 0.5, 1.5, 1)]), t0)
    assert dt.datetime.fromtimestamp(int(x["t"][0]), dt.timezone.utc).isoformat() == "2024-02-02T06:00:00+00:00"


def test_giai_ma_rong_va_hong():
    assert len(fd.decode(b"", 0)) == 0
    with pytest.raises(lzma.LZMAError):
        fd.decode(b"<html>loi</html>", 0)
    with pytest.raises(ValueError):
        fd.decode(lzma.compress(b"x" * 25), 0)


def test_thang_tinh_tu_0_va_bo_thu_bay():
    m1 = [rel for rel, _ in fd.jobs("m1", "S", 2024, 2024, END)]
    assert m1[0] == "S/2024/00/01/BID_candles_min_1.bi5"
    assert m1[-1] == "S/2024/02/05/BID_candles_min_1.bi5"
    assert "S/2024/00/06/BID_candles_min_1.bi5" not in m1  # thứ bảy
    assert "S/2024/00/07/BID_candles_min_1.bi5" in m1      # Chủ nhật
    h1 = fd.jobs("h1", "S", 2023, 2024, END)
    assert h1[0][0] == "S/2023/00/BID_candles_hour_1.bi5" and len(h1) == 15
    assert h1[11] == ("S/2023/11/BID_candles_hour_1.bi5", fd.utc_seconds(dt.date(2024, 1, 1)))


def test_tai_tiep_bo_qua_file_da_co_va_404(cache):
    rels = [rel for rel, _ in fd.jobs("m1", "S", 2024, 2024, END)]
    for rel in rels[:-2]:
        p = cache / rel
        p.parent.mkdir(parents=True)
        (Path(str(p) + ".404") if rel == rels[3] else p).touch()
    FakeSession.script = [Reply(200, GOOD), Reply(404)]
    assert fd.fetch("m1", ["S"], 2024, 2024, 1, END) == {"ok": 1, "404": 1}
    assert FakeSession.urls == [fd.BASE + r for r in rels[-2:]]
    assert (cache / rels[-2]).read_bytes() == GOOD
    assert not (cache / rels[-1]).exists() and Path(str(cache / rels[-1]) + ".404").exists()
    FakeSession.urls = []
    assert fd.fetch("m1", ["S"], 2024, 2024, 1, END) == {} and FakeSession.urls == []


def test_file_thang_tai_khi_thang_chua_het_thi_tai_lai(cache):
    rel, t_end = fd.jobs("h1", "S", 2024, 2024, END)[-1]
    p = cache / rel
    p.parent.mkdir(parents=True)
    p.write_bytes(GOOD)
    os.utime(p, (t_end - 10, t_end - 10))
    assert not fd.is_done(p, t_end)
    os.utime(p, (t_end + 10, t_end + 10))
    assert fd.is_done(p, t_end)


@pytest.mark.parametrize("bad", [Reply(503), Reply(200, b"<html>"), Reply(200, GOOD[:-20]), ConnectionError("rớt")])
def test_loi_thi_thu_lai_roi_thanh_cong(cache, bad):
    FakeSession.script = [bad, bad, Reply(200, GOOD)]
    assert fd.fetch("h1", ["S"], 2024, 2024, 1, dt.date(2024, 1, 31)) == {"ok": 1}
    assert len(FakeSession.urls) == 3


@pytest.mark.parametrize("bad", [Reply(503), Reply(200, b"<html>"), ConnectionError("rớt")])
def test_loi_mai_khong_thanh_khong_co_du_lieu(cache, bad):
    FakeSession.script = [bad]
    assert fd.fetch("h1", ["S"], 2024, 2024, 1, dt.date(2024, 1, 31)) == {"LOI": 1}
    assert len(FakeSession.urls) == fd.MAX_TRIES + 1
    assert not list(cache.rglob("*.*"))
