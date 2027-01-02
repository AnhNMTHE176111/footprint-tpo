# -*- coding: utf-8 -*-
"""Test r31_ban10.py: bảng đối chiếu bốn vòng nhận xét (không trùng, đủ, khớp file nhận xét của người học), các hàm đo trên bảng giả, và trên dữ liệu
thật: số dòng đạt, file out/ban10_do.txt đúng là kết quả của mã hiện tại, không có số đo nào của lệnh ngoài zone."""
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import bc10
import r29_ban9 as r29
import r31_ban10 as r31
import v10
import vung
from trap import data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace
FILE = os.path.join(r31.HERE, 'out', 'ban10_do.txt')


def test_bang_doi_chieu():
    """64 dòng: 42 dòng của r29 (5 dòng được thay bằng nhận xét mới) + 22 dòng mới; không dòng nào còn để ngỏ."""
    k = [(r[0], r[1]) for r in r31.DOI_CHIEU]
    assert len(k) == len(set(k)) == 64 == len(r29.DOI_CHIEU) + len(r31.MOI) and all(len(r) == 7 for r in r31.DOI_CHIEU)
    assert set(r31.DOI) <= {(r[0], r[1]) for r in r29.DOI_CHIEU} and len(r31.DOI) == 5
    mong = [r[2] for r in r31.DOI_CHIEU]
    assert (mong.count('vao'), mong.count('khong')) == (36, 28) and set(mong) == {'vao', 'khong'}
    giu = [(a, b) for a, b in zip(r29.DOI_CHIEU, r31.DOI_CHIEU) if (a[0], a[1]) not in r31.DOI]
    assert len(giu) == 37 and all(a is b for a, b in giu)
    assert all(r[1] in (1, -1) and set(r[4]) <= {'sl', 'trap', 'tu_xn', 'tu', 'den'} and r[5] and r[6] for r in r31.DOI_CHIEU)
    assert all(pd.Timestamp('2026-06-18') <= pd.Timestamp(r[0]) < pd.Timestamp('2026-10-17') for r in r31.DOI_CHIEU)
    assert set(r31.TAT) == set(bc10.NHOM10) and set(r31.VI_SAO) == {'thua', 'cu'}


def test_bang_doi_chieu_khop_file_nhan_xet():
    """Mọi lệnh trong nhan-xet-lenh-v9-vong1.csv đều có dòng ở bảng đối chiếu, cùng nến và phía; "Vào đúng" và "SL đặt sai chỗ" → phải có lệnh; các
    lệnh bị chê (không chấm điểm hoặc "Vào sớm / muộn", trừ lệnh 44 chỉ chê stop-loss) → phải KHÔNG có lệnh."""
    X = pd.read_csv(r31.CSV, encoding='utf-8-sig')
    assert len(X) == 39 and X.so_lenh.is_unique and (X.boi_canh == '1. Tại zone').all()
    k = {(r[0], r[1]): r for r in r31.DOI_CHIEU}
    for r in X.itertuples():
        s = (pd.Timestamp(r.gio_vn) - pd.Timedelta(minutes=1)).strftime('%Y-%m-%d %H:%M')
        d = k[(s, 1 if r.phia == 'buy' else -1)]
        giu = r.danh_gia in ('Vào đúng', 'SL đặt sai chỗ') or r.so_lenh == 44
        assert d[2] == ('vao' if giu else 'khong'), (r.so_lenh, d)
        assert f'{r.so_lenh} bản 9' in d[5] or (d[0], d[1]) not in r31.DOI and d in r29.DOI_CHIEU, (r.so_lenh, d)
        if r.so_lenh in (40, 43, 44):
            assert 'sl' in d[4] and 'bóng trap' in r.nhan_xet
    assert 'trap 22h09 và entry' in X.nhan_xet[X.so_lenh == 3].iloc[0] and k[('2026-07-01 22:12', 1)][2] == 'vao'
    assert '12h03' in X.nhan_xet[X.so_lenh == 20].iloc[0] and '17h40' in X.nhan_xet[X.so_lenh == 25].iloc[0]


def test_chuoi_thua_va_khoa():
    T = pd.DataFrame(dict(R_p=[1., -1, -1, 2, -1, -1, -1, .5], i_sig=range(8), side=1))
    assert r31.chuoi_thua(T) == (3, 3.0) and r31.chuoi_thua(T.iloc[:0]) == (0, 0.0) and r31.chuoi_thua(T.iloc[1:3]) == (2, 2.0)
    assert r31.khoa(T)[:2] == [(0, 1), (1, 1)]


def test_tinh_trang(monkeypatch):
    f = lambda **k: pd.DataFrame(dict(dict(i_sig=[], side=[]), **k))
    monkeypatch.setattr(r31.r29, 'dong_lenh', lambda D, T, x: f'dòng {x}')
    T, L = f(i_sig=[5], side=[1]), f(i_sig=[6, 7], side=[1, -1], vi_sao=['thua', 'cu'])
    A = f(i_sig=[5, 6, 7, 8, 9], side=[1, 1, -1, 1, 1], nhom=['zone', 'zone', 'zone', 'zone_cu', 'momen'])
    g = lambda j, s: r31.tinh_trang(None, T, L, A, j, s)
    assert g(5, 1) == 'dòng 0' and g(6, 1) == 'không có lệnh (zone đã có ba lệnh thua liên tiếp)' and g(7, -1) == 'không có lệnh (cùng một lần thất bại với lệnh đã vào)'
    assert g(8, 1) == 'không có lệnh (giá đã ở zone quá lâu)' and g(9, 1) == 'không có lệnh (momentum đi tới zone đang mạnh)' and g(5, -1) == 'không có lệnh (không có tín hiệu)'


@need_cache
def test_file_da_ghi_la_ket_qua_cua_ma_hien_tai():
    """out/ban10_do.txt phải đúng từng chữ với r31.bao_cao(); vài con số trích trong SPEC-BAN10.md."""
    with open(FILE, encoding='utf-8') as f:
        cu = f.read()
    moi = r31.bao_cao() + '\n'
    if moi != cu:
        a, b = cu.split('\n'), moi.split('\n')
        khac = [i for i, (x, y) in enumerate(zip(a, b)) if x != y][:3]
        pytest.fail(f'out/ban10_do.txt đã cũ: {len(a)} dòng so với {len(b)} dòng; dòng lệch đầu tiên {khac}: ' + ' | '.join(f'{a[i]!r} → {b[i]!r}' for i in khac[:1]))
    so = lambda ten, s=cu: re.search(re.escape(ten) + r'\s+(\d+)\s+([\d.]+)\s+[\d.]+\s+([\d.]+)\s+[\d.]+\s+(-?[\d.]+)\s', s).groups()
    m1, m2 = cu.split('NGÀY CHƯA NHẬN XÉT:')
    m2, m3 = m2.split('NGÀY ĐÃ NHẬN XÉT:')
    assert so('BẢN 10', m1.split('\n1. ')[1]) == ('381', '5.862', '0.404', '0.168') and so('BẢN 9', m1.split('\n1. ')[1]) == ('479', '7.369', '0.370', '0.073')
    assert so('bản 10', m2) == ('329', '7.477', '0.374', '0.071') and so('bản 9', m2) == ('426', '9.682', '0.366', '0.059')
    assert so('bản 10', m3) == ('52', '2.476', '0.596', '0.781') and so('bản 9', m3) == ('53', '2.524', '0.396', '0.179')
    assert 'bản 10 đạt 63 / 64; bản 9 chấm theo cùng bảng đạt 43 / 64' in cu and cu.count(' CHƯA ĐẠT (') == 1 and '07-02 07:59 buy  CHƯA ĐẠT' in cu
    assert cu.count('bản 9: stop-loss') == 39 and 'Chuỗi thua liên tiếp dài nhất: bản 10 11 lệnh, bản 9 12 lệnh' in cu
    for ten, g in (('0.25', '63 / 64'), ('120', '63 / 64'), ('5', '63 / 64'), ('1.6', '63 / 64'), ('3', '63 / 64'), ('1', '63 / 64')):
        assert re.search(r'\n    ' + re.escape(ten) + r'  ← đang dùng\s+đối chiếu ' + g, cu)
    khong_zone = [x for x in cu.split('\n') if 'ngoài zone' in x or 'không ở zone nào' in x]      # chỉ dòng đối chiếu lệnh 743 được nhắc, không có số đo nào
    assert len(khong_zone) == 1 and khong_zone[0].startswith('  07-01 22:06 sell ĐẠT      (phải KHÔNG có lệnh)')
