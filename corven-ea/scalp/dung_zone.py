# -*- coding: utf-8 -*-
"""Dựng lại bảng zone của SessionZones cho NQ theo hl_ref.py HIỆN HÀNH -> vung.ZONE (bộ đệm ngoài repo). Không đụng levels_C.pkl cũ.

    python dung_zone.py          # chạy lại mỗi khi hl_ref.py đổi; test_vung.py::test_that_zone_khong_nhin_tuong_lai báo hỏng nếu quên

Vẫn thiếu các zone lớp gần chỉ dựa vào delta level (gen_rc không đưa delta theo giá vào), như bảng cũ."""
import os, sys
import vung
from vung import data
sys.path.insert(0, os.path.abspath(os.path.join(vung.HERE, '..', '..', 'quantower-tpo-suite', 'research', 'vung_manh_m5_2026-12-15')))


def main():
    import gen_rc
    D = data.load('NQ')
    gen_rc.configure(D)
    Z, st = gen_rc.gen_C(D, nproc=8)
    tam = vung.ZONE + '.tam'
    Z.to_pickle(tam); os.replace(tam, vung.ZONE)
    print(len(Z), 'zone ->', vung.ZONE, st)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
