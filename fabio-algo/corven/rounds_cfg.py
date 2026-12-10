# -*- coding: utf-8 -*-
"""Cấu hình từng vòng tối ưu (SPEC-V2 mục 8, 11). Vòng r = vòng r−1 + các luật được NHẬN ở vòng r.
Luật bị bỏ vẫn ghi ở đây (comment) và trong nhật ký SPEC-V2 mục 11."""
from dataclasses import replace

from corven_bot import Cfg
import round_rules as RR

ROUND_RULES = {
    0: [],          # bản gốc SPEC-V2
    # Vòng 1 — giai đoạn 1 KHÔNG NHẬN (26 < 30 lệnh); giai đoạn 2 NHẬN theo yêu cầu người học (SPEC-V2 mục 13.1).
    1: [('cau_truc_m1', RR.cau_truc_m1)],
    2: [('stacked_can_kem', RR.stacked_can_kem)],   # vòng 2: stacked mới một mình không đủ xác nhận
    4: [('nguoc_can_kiet_suc', RR.nguoc_can_kiet_suc)],   # vòng 4 (giai đoạn 3, toàn bộ dữ liệu): đánh ngược phải có kiệt sức
}


ROUND_CFG = {
    5: dict(sl_close=True),   # vòng 5 (giai đoạn 3): thoát lỗ theo giá đóng nến M1
    # 3: dict(doi_vai=True),   # vòng 3: mốc đổi vai (nới) — KHÔNG NHẬN (biến thể 5: Tổng R 19,7 → 15,4)
}


def cfg_of(r):
    extra = []
    for k in sorted(ROUND_RULES):
        if k <= r:
            extra += ROUND_RULES[k]
    kw = {k: v for q in sorted(ROUND_CFG) if q <= r for k, v in ROUND_CFG[q].items()}
    return replace(Cfg(), extra=tuple(extra), **kw)
