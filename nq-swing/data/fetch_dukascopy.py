# -*- coding: utf-8 -*-
"""Tải nến BID của Dukascopy (file thô .bi5) vào bộ đệm ngoài repo, và giải mã.

    python fetch_dukascopy.py m1|h1 SYMBOLS Y0 Y1 [luồng]      (SYMBOLS cách nhau bằng dấu phẩy)

Bố cục bộ đệm: {CACHE}/duka/raw/{SYM}/{YYYY}/{MM0}/{DD}/BID_candles_min_1.bi5, MM0 = tháng tính từ 0.
File `.404` = máy chủ trả 404; file 0 byte = ngày không giao dịch; `.tmp` = đang ghi dở.
Lỗi mạng không bao giờ được ghi thành "không có dữ liệu": thử lại, hết lượt thì đếm vào LOI để lần sau tải tiếp.
"""
import calendar
import datetime as dt
import lzma
import os
import queue
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np
import requests

BASE = "https://datafeed.dukascopy.com/datafeed/"
RAW_DTYPE = np.dtype([(k, ">u4") for k in ("t", "o", "c", "l", "h")] + [("v", ">f4")])
BAR_DTYPE = np.dtype([("t", "i8"), ("o", "f8"), ("h", "f8"), ("l", "f8"), ("c", "f8"), ("v", "f4")])
MAX_TRIES = 12


def cache_dir() -> Path:
    return Path(os.environ.get("NQ_SWING_CACHE", "C:/Users/anhla/AppData/Local/nq-swing-cache"))


def raw_dir() -> Path:
    return cache_dir() / "duka" / "raw"


def utc_seconds(d: dt.date) -> int:
    return calendar.timegm(d.timetuple())


# ---------------------------------------------------------------- giải mã
def decode(raw_bytes: bytes, t0: int, scale: float = 1000) -> np.ndarray:
    """File .bi5 → mảng có cấu trúc (t,o,h,l,c,v). `t0` = giây UTC của đầu ngày (nến phút) / đầu tháng (nến giờ).

    Giữ cả nến v == 0; file 0 byte cho mảng rỗng; dữ liệu hỏng thì báo lỗi.
    """
    data = lzma.decompress(raw_bytes) if raw_bytes else b""
    if len(data) % RAW_DTYPE.itemsize:
        raise ValueError(f"độ dài {len(data)} không chia hết cho {RAW_DTYPE.itemsize}")
    raw = np.frombuffer(data, RAW_DTYPE)
    out = np.empty(len(raw), BAR_DTYPE)
    out["t"] = raw["t"].astype("i8") + t0
    for k in "ohlc":
        out[k] = raw[k] / scale
    out["v"] = raw["v"]
    return out


# ---------------------------------------------------------------- danh sách file
def day_path(sym: str, d: dt.date) -> str:
    return f"{sym}/{d.year}/{d.month - 1:02d}/{d.day:02d}/BID_candles_min_1.bi5"


def month_path(sym: str, y: int, m: int) -> str:
    return f"{sym}/{y}/{m - 1:02d}/BID_candles_hour_1.bi5"


def yesterday() -> dt.date:
    """Ngày UTC gần nhất đã trọn vẹn."""
    return dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)


def trading_dates(y0: int, y1: int, end: dt.date = None) -> list:
    """Mọi ngày trừ thứ bảy (tối Chủ nhật có giao dịch), không vượt quá `end` (mặc định: hôm qua)."""
    last = min(end or yesterday(), dt.date(y1, 12, 31))
    first = dt.date(y0, 1, 1)
    days = (first + dt.timedelta(days=i) for i in range((last - first).days + 1))
    return [d for d in days if d.weekday() != 5]


def jobs(kind: str, sym: str, y0: int, y1: int, end: dt.date = None) -> list:
    """Danh sách (đường dẫn, giây UTC lúc khoảng thời gian của file kết thúc)."""
    if kind == "m1":
        return [(day_path(sym, d), utc_seconds(d) + 86400) for d in trading_dates(y0, y1, end)]
    if kind != "h1":
        raise ValueError(f"kind phải là m1 hoặc h1, không phải {kind!r}")
    end, out = end or yesterday(), []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            if dt.date(y, m, 1) <= end:
                nxt = dt.date(y + m // 12, m % 12 + 1, 1)
                out.append((month_path(sym, y, m), utc_seconds(nxt)))
    return out


def is_done(path: Path, t_end: int) -> bool:
    """Đã có file (hoặc dấu .404) tải SAU khi ngày/tháng đó kết thúc. File của tháng đang chạy dở sẽ được tải lại."""
    for p in (path, Path(str(path) + ".404")):
        if p.exists() and p.stat().st_mtime >= t_end:
            return True
    return False


# ---------------------------------------------------------------- tải
def fetch_one(session, rel: str, root: Path):
    """Tải một file: 'ok' | '404' | None (lỗi, cần thử lại). Nội dung hỏng cũng là lỗi."""
    r = session.get(BASE + rel, timeout=(25, 60))
    path = root / rel
    mark = Path(str(path) + ".404")
    if r.status_code == 404:
        path.parent.mkdir(parents=True, exist_ok=True)
        mark.touch()
        return "404"
    if r.status_code != 200:
        return None
    decode(r.content, 0)  # hỏng / cụt → ném lỗi, không ghi vào bộ đệm
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    tmp.write_bytes(r.content)
    os.replace(tmp, path)
    mark.unlink(missing_ok=True)
    return "ok"


def _worker(q, root, count, lock, t_start):
    s = None
    while True:
        try:
            rel, tries = q.get_nowait()
        except queue.Empty:
            return
        res = None
        try:
            if s is None:
                s = requests.Session()
                s.headers["User-Agent"] = "Mozilla/5.0"
            res = fetch_one(s, rel, root)
        except Exception:  # rớt kết nối, hết giờ, nội dung hỏng: mở kết nối mới rồi thử lại
            s = None
        if res is None:
            time.sleep(1 + random.random() * 2)
            if tries < MAX_TRIES:
                q.put((rel, tries + 1))
                continue
            res = "LOI"
        with lock:
            count[res] = count.get(res, 0) + 1
            if sum(count.values()) % 200 == 0:
                print(count, f"{time.time() - t_start:.0f}s", flush=True)


def fetch(kind: str, symbols, y0: int, y1: int, threads: int = 4, end: dt.date = None) -> dict:
    """Tải phần còn thiếu; trả về số file theo kết quả {'ok', '404', 'LOI'}."""
    root = raw_dir()
    todo = [rel for s in symbols for rel, t_end in jobs(kind, s, y0, y1, end) if not is_done(root / rel, t_end)]
    print("cần tải", len(todo), flush=True)
    q = queue.Queue()
    for rel in todo:
        q.put((rel, 0))
    count, lock, t_start = {}, threading.Lock(), time.time()
    pool = [threading.Thread(target=_worker, args=(q, root, count, lock, t_start)) for _ in range(threads)]
    for t in pool:
        t.start()
    for t in pool:
        t.join()
    print("XONG", count, f"{time.time() - t_start:.0f}s", flush=True)
    return count


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = fetch(sys.argv[1], sys.argv[2].split(","), int(sys.argv[3]), int(sys.argv[4]),
                   int(sys.argv[5]) if len(sys.argv) > 5 else 4)
    sys.exit(1 if result.get("LOI") else 0)
