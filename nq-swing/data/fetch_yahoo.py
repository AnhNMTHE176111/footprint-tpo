"""Tải lại dữ liệu công khai từ API chart của Yahoo Finance.

    python nq-swing/data/fetch_yahoo.py <thư mục ghi>

Mặc định ghi vào thư mục con `moi/` cạnh file này, KHÔNG ghi đè data/*.csv đang dùng để đo.
"""
import csv
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}?{}"
SYMBOLS = {"QQQ": "QQQ", "NDX": "^NDX", "NQ": "NQ=F", "IRX": "^IRX", "VIX": "^VIX"}
# Chỉ số khác, chỉ dùng để xem luật có lặp lại ở thị trường khác không (research/tang_so_lenh.py đọc từ data/moi/)
OTHERS = {"SPY": "SPY", "DIA": "DIA", "IWM": "IWM", "GSPC": "^GSPC", "DJI": "^DJI", "RUT": "^RUT", "DAX": "^GDAXI",
          "FTSE": "^FTSE", "N225": "^N225", "CAC": "^FCHI", "HSI": "^HSI", "AXJO": "^AXJO", "STOXX": "^STOXX50E"}


def fetch(symbol: str, **params) -> list[list]:
    url = URL.format(urllib.parse.quote(symbol), urllib.parse.urlencode(params))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        res = json.load(resp)["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]  # nến giờ không có adjclose
    rows = zip(res["timestamp"], q["open"], q["high"], q["low"], q["close"], adj, q["volume"])
    return [list(r) for r in rows if None not in r[:6]]


def save(path: Path, rows: list[list]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "o", "h", "l", "c", "adj", "v"])
        w.writerows(rows)
    print(f"{path}: {len(rows)} nến")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "moi"
    out.mkdir(parents=True, exist_ok=True)
    daily = dict(interval="1d", period1=0, period2=int(time.time()), events="div,splits", includeAdjustedClose="true")
    for name, symbol in {**SYMBOLS, **OTHERS}.items():
        save(out / f"{name}_1d.csv", fetch(symbol, **daily))
    for name in ("QQQ", "NQ"):
        save(out / f"{name}_1h.csv", fetch(SYMBOLS[name], interval="1h", range="730d"))
