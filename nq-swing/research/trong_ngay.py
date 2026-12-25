"""Đợt 2 — đo các họ luật trong ngày (SPEC mục 8.2).

    python research/trong_ngay.py tim     # chỉ giai đoạn tìm 2012–2018; ghi cấu hình được chọn vào out/trong_ngay_chon.json
    python research/trong_ngay.py kiem    # đọc cấu hình đã chọn, đo trên giai đoạn kiểm 2019–2026

Hai bước tách rời để không vô tình nhìn giai đoạn kiểm khi chọn tham số.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import trong_ngay_lib as tn  # noqa: E402
from trong_ngay_lib import core  # noqa: E402

OUT = Path(__file__).parent / "out"
PICKS = OUT / "trong_ngay_chon.json"
MIN_TRADES = 150
T = {30: "10:00", 60: "10:30", 90: "11:00", 150: "12:00", 210: "13:00", 270: "14:00", 330: "15:00", 360: "15:30"}


def configs() -> dict[str, dict[str, tuple]]:
    """họ → {tên cấu hình: (hàm, tham số, một_lệnh_mỗi_ngày)}."""
    f: dict[str, dict[str, tuple]] = {}
    f["1 phá vùng mở cửa"] = {f"{m} phút đầu, stop {'mép kia' if sf == 1 else 'giữa vùng'}": (tn.orb, dict(minutes=m, stop_frac=sf), True)
                              for m in (5, 15, 30, 60) for sf in (1.0, 0.5)}
    f["2 đi theo đà"] = {f"{T[m]} đã đi >= {k} biên độ": (tn.at_time, dict(m=m, k=k, follow=True), False)
                         for m in (30, 60, 90, 150, 210, 270) for k in (0.5, 1.0, 1.5)}
    f["2 đi theo đà"]["lần đầu ra khỏi dải 1 biên độ (xét mỗi 30 phút)"] = (tn.noise_band, dict(k=1.0), False)
    f["2 đi theo đà"]["lần đầu ra khỏi dải 1,5 biên độ (xét mỗi 30 phút)"] = (tn.noise_band, dict(k=1.5), False)
    f["3 đánh ngược"] = {f"{T[m]} đã đi >= {k} biên độ": (tn.at_time, dict(m=m, k=k, follow=False), False)
                         for m in (30, 60, 90, 150, 210, 270) for k in (0.5, 1.0, 1.5)}
    f["3b đánh ngược, chỉ cùng xu hướng ngày"] = {f"{T[m]} đã đi >= {k} biên độ": (tn.at_time, dict(m=m, k=k, follow=False, only="trend"), False)
                                                  for m in (30, 60, 90, 150, 210, 270) for k in (0.5, 1.0, 1.5)}
    f["4 khoảng trống mở cửa"] = {f"{'lấp' if fd else 'đi theo'} khoảng trống >= {a} ATR": (tn.gap, dict(a=a, fade=fd), False)
                                  for fd in (True, False) for a in (0.1, 0.25, 0.5)}
    f["5 giờ cuối (không có đích)"] = {f"{T[m]} theo {name}": (tn.last_hour, dict(m=m, signal=sg), False)
                                       for m in (330, 360) for sg, name in (("first30", "nửa giờ đầu"), ("day", "cả phiên"), ("prev30", "30 phút trước"))}
    f["6 đỉnh / đáy hôm trước"] = {f"phá rồi đi theo, stop {x} ATR": (tn.prev_extreme_go, dict(dist_atr=x), False) for x in (0.15, 0.25)}
    f["6 đỉnh / đáy hôm trước"] |= {f"phá hỏng, chờ {w} phút": (tn.prev_extreme_fail, dict(wait=w), False) for w in (30, 60)}
    f["8 sau ngày giảm sâu"] = {f"buy lúc {'09:31' if m == 0 else T[m]}, stop {x} ATR": (tn.after_dip, dict(m=m, dist_atr=x), False)
                                for m in (0, 30) for x in (0.25, 0.5)}
    f["9 giảm sâu trên nến 30 / 60 phút (thoát khi hồi, không có đích)"] = {
        f"nến {b} phút, RSI2 < {lv}, {'giữ qua đêm' if on else 'thoát trong ngày'}": (tn.bar_dip, dict(bar=b, rsi_level=lv, overnight=on), False)
        for b in (30, 60) for lv in (10, 5) for on in (True, False)}
    return f


def measure(d, cfg, span, cost=0.0001):
    fn, kw, one = cfg
    return tn.line(tn.run(d, fn(d, **kw), cost, one), span)


def score(family: str, r: dict) -> float:
    """Luật chọn viết trước: R trung bình cao nhất trong các cấu hình có >= 150 lệnh ở giai đoạn tìm."""
    return r["R"] if r.get("n", 0) >= MIN_TRADES and "R" in r else -np.inf


def find(d):
    days = tn.n_days(d, tn.FIND)
    print(f"# Giai đoạn tìm {tn.FIND[0]} → {tn.FIND[1]}: {days} phiên dùng được. Phí khứ hồi 0,01 %. Không lợi thế ở 1:2 = chạm đích 33,3 %.\n")
    picks = {}
    for family, cfgs in configs().items():
        print(f"## Họ {family}")
        best, top = None, -np.inf
        for name, cfg in cfgs.items():
            r = measure(d, cfg, tn.FIND)
            print(f"  {name:48s} {tn.fmt(r, days)}")
            if score(family, r) > top:
                best, top = name, score(family, r)
        picks[family] = best
        print(f"  → mang sang giai đoạn kiểm: {best}\n")
    PICKS.write_text(json.dumps(picks, ensure_ascii=False, indent=1), encoding="utf-8")


def check(d):
    picks = json.loads(PICKS.read_text(encoding="utf-8"))
    all_cfg = configs()
    df, dc = tn.n_days(d, tn.FIND), tn.n_days(d, tn.CHECK)
    print(f"# Giai đoạn kiểm {tn.CHECK[0]} → {tn.CHECK[1]}: {dc} phiên dùng được (giai đoạn tìm: {df} phiên).\n")
    for family, name in picks.items():
        if name is None:
            print(f"## Họ {family}: không cấu hình nào đủ {MIN_TRADES} lệnh ở giai đoạn tìm\n")
            continue
        cfg = all_cfg[family][name]
        print(f"## Họ {family} — {name}")
        print(f"  tìm            {tn.fmt(measure(d, cfg, tn.FIND), df)}")
        r = measure(d, cfg, tn.CHECK)
        print(f"  kiểm           {tn.fmt(r, dc)}")
        print(f"  kiểm, phí gấp đôi {tn.fmt(measure(d, cfg, tn.CHECK, 0.0002), dc)}")
        keep = r.get("R", -1) > 0 and r.get("p", 1) < 0.05 and measure(d, cfg, tn.FIND).get("R", -1) > 0
        print(f"  → {'GIỮ' if keep else 'LOẠI'}" + (" · đạt mục tiêu 50 %" if keep and r.get("dich", 0) >= 50 else "") + "\n")


if __name__ == "__main__":
    day = tn.build(core.load_m1())
    {"tim": find, "kiem": check}[sys.argv[1]](day)
