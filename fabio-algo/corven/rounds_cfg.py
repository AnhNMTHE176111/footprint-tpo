# -*- coding: utf-8 -*-
"""Cấu hình từng vòng tối ưu (SPEC-V2 mục 8, 11). Vòng r = vòng r−1 + các luật được NHẬN ở vòng r.
Luật bị bỏ vẫn ghi ở đây (comment) và trong nhật ký SPEC-V2 mục 11."""
from dataclasses import replace

from corven_bot import Cfg
import round_rules as RR

ROUND_RULES = {
    0: [],          # bản gốc SPEC-V2
    # Vòng 1 — KHÔNG NHẬN (biến thể 3, SPEC-V2 mục 11): cấu trúc M1 ngược hướng lệnh -> 26 lệnh < 30.
    # 1: [('cau_truc_m1', RR.cau_truc_m1)],
}


REJECTED = {1: [('cau_truc_m1', RR.cau_truc_m1)]}   # chỉ để tái lập rounds/vong1/, không dùng cho TEST


def cfg_of(r):
    extra = []
    for k in sorted(ROUND_RULES):
        if k <= r:
            extra += ROUND_RULES[k]
    return replace(Cfg(), extra=tuple(extra))
