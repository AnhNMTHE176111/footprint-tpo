# -*- coding: utf-8 -*-
"""Các luật lọc thêm của từng vòng tối ưu (SPEC-V2 mục 8). Mỗi luật: fn(c, day, cand, zone) -> True = giữ.
Chỉ dùng nến <= cand['i'] (không nhìn tương lai)."""
import numpy as np


def structure_dir(h, l, cl):
    """Hướng cấu trúc M1 sau mỗi nến (+1/-1/0), y hệt nq_setup.Machine._structure (SPEC-SETUP-NQ luật 2–4):
    đỉnh/đáy một nến mỗi bên (xác nhận bằng nến i), gãy cấu trúc tính bằng giá ĐÓNG CỬA vượt đỉnh/đáy gần nhất."""
    n = len(cl)
    out = np.zeros(n, dtype=int)
    d = 0; ph = []; pl = []
    for i in range(n):
        if i >= 2:
            j = i - 1
            newp = False
            if h[j] > h[j - 1] and h[j] >= h[i]:
                ph.append(h[j]); newp = True
            if l[j] < l[j - 1] and l[j] <= l[i]:
                pl.append(l[j]); newp = True
            if newp and len(ph) >= 2 and len(pl) >= 2:
                if ph[-1] > ph[-2] and pl[-1] > pl[-2]:
                    d = 1
                elif ph[-1] < ph[-2] and pl[-1] < pl[-2]:
                    d = -1
            if ph and cl[i] > ph[-1]:
                d = 1
            elif pl and cl[i] < pl[-1]:
                d = -1
            if len(ph) > 50: ph = ph[-10:]
            if len(pl) > 50: pl = pl[-10:]
        out[i] = d
    return out


def dir_m1(c):
    if getattr(c, 'dir_m1', None) is None or len(c.dir_m1) != len(c.c):
        c.dir_m1 = structure_dir(c.h, c.l, c.c)
    return c.dir_m1


def cau_truc_m1(c, day, cand, zone):
    """Vòng 1 (Fable, rounds/vong1/DE-XUAT.md): không vào khi cấu trúc M1 tại nến tín hiệu còn NGƯỢC hướng lệnh
    (không cản tàu). dir = 0 thì giữ."""
    return dir_m1(c)[cand['i']] != -cand['side']


def stacked_can_kem(c, day, cand, zone):
    """Vòng 2 (Fable, rounds/vong2/DE-XUAT.md): tín hiệu thứ hai CHỈ có vùng stacked mới thì không vào;
    phải kèm hấp thụ / kiệt sức / stop hunt (một phe thua + một phe thắng). Xét theo từng mốc."""
    return zone['sec'] != 'stacked_moi'


def nguoc_can_kiet_suc(c, day, cand, zone):
    """Vòng 4 giai đoạn 3 (Fable, rounds/vong4_full/DE-XUAT.md): lệnh đánh ngược phải có kiệt sức trong tín hiệu thứ hai
    (CORVEN: "đảo chiều thì cần kiệt sức, với lại quan trọng phải phá được cấu trúc"). Lệnh thuận không đổi."""
    return (not zone['danh_nguoc']) or ('kiet_suc' in zone['sec'].split('+'))
