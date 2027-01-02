# -*- coding: utf-8 -*-
"""Test r29_ban9.py: bảng đối chiếu mọi lệnh tại zone đã nhận xét (không trùng, đủ, chỉ giai đoạn học), phép xét từng dòng trên bảng giả, và trên dữ
liệu thật: số lần tái hiện hướng theo từng cách tính, file out/ban9_do.txt đúng là kết quả của mã hiện tại và không có số đo nào của lệnh ngoài zone."""
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc9
import r28_ban8 as r28
import r29_ban9 as r29
import v8
import v9
import vung
from trap import data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace
FILE = os.path.join(r29.HERE, 'out', 'ban9_do.txt')
T0 = int(pd.Timestamp('2026-07-01 23:00').timestamp())                         # 06:00 giờ VN ngày 02/07
META = dict(ROLL_OFFSET='294.0', roll_time_utc='2026-09-14 22:00:00')


def test_bang_doi_chieu_khong_trung_va_du():
    """42 dòng: 30 của trang bản 6, 11 của trang bản 7, 1 của trang bản 8; 41 dòng được chấm (25 phải có lệnh, 16 phải không có), 37 lần chấm hướng."""
    k = [(r[0], r[1]) for r in r29.DOI_CHIEU]
    assert len(k) == len(set(k)) == 42 and all(len(r) == 7 for r in r29.DOI_CHIEU)
    mong = [r[2] for r in r29.DOI_CHIEU]
    assert (mong.count('vao'), mong.count('khong'), mong.count('ghi')) == (25, 16, 1) and set(mong) == set(r29.MONG)
    assert all(r[1] in (1, -1) and r[3] in (1, 0, -1) and set(r[4]) <= {'sl', 'trap', 'tu_xn', 'tu', 'den'} and r[5] and r[6] for r in r29.DOI_CHIEU)
    assert len(r29.HUONG) == 37 and sum(r[3] > 0 for r in r29.HUONG) == 26 and sum(r[3] < 0 for r in r29.HUONG) == 11
    assert all(r[2] == 'khong' for r in r29.DOI_CHIEU if r[3] < 0)                           # đã chấm sai hướng thì phải không có lệnh
    assert all(r[2] in ('vao', 'ghi') for r in r29.DOI_CHIEU if r[3] > 0)                    # đã chấm đúng hướng thì không dòng nào đòi bỏ
    assert [r[0][5:] for r in r29.DOI_CHIEU if r[2] == 'khong' and r[3] == 0] == ['07-02 06:11', '07-01 20:56', '07-01 21:37', '07-01 23:12', '07-02 07:18']
    assert all(pd.Timestamp('2026-06-18') <= pd.Timestamp(r[0]) < pd.Timestamp('2026-10-17') for r in r29.DOI_CHIEU)      # chỉ giai đoạn học
    nguon = [r[5] for r in r29.DOI_CHIEU]
    assert sum('bản 8' in t for t in nguon) == 1 and r29.DOI_CHIEU[-1][:3] == ('2026-06-30 20:26', -1, 'khong') and 'ảnh' in nguon[-1]
    # mọi ca kiểm của vòng trước (r28.CA, r28.DE_NGO, lệnh bỏ lỡ tại zone của r27) đều có mặt ở đây
    cu = {(s, sd) for s, sd, *_ in r28.CA} | {(s, sd) for s, sd, _ in r28.DE_NGO} | {(s, sd) for s, sd, w, _ in r28.BO_LO if w == 'zone'} | set(r28.DUNG)
    assert cu <= set(k) and len(cu) == 32
    assert (1.0, 3) in r29.LUOI and (1.0, 1) in r29.LUOI and len(set(r29.LUOI)) == len(r29.LUOI) == 12 and set(r29.TAT) == set(bc9.NHOM9)


def bang_gia(rows):
    """rows = [(nến, phía, sl, is_trap, tu_xn)]"""
    return pd.DataFrame(rows, columns=['i_sig', 'side', 'sl', 'is_trap', 'tu_xn'])


def test_xet_va_dem():
    D = NS(meta=META, t=T0 + 60 * np.arange(8))
    T = bang_gia([(0, 1, 394., True, False), (1, 1, 394., True, True), (3, -1, 394., False, False), (5, 1, 394., False, False)])
    g = lambda phut: f'2026-07-02 06:0{phut}'
    d = lambda s, sd, mong, them=None: (s, sd, mong, 0, them or {}, 'x', 'y')
    ds = (d(g(0), 1, 'vao'), d(g(0), -1, 'vao'), d(g(2), 1, 'vao'),                          # có đúng nến đúng phía / sai phía / không có
          d(g(6), 1, 'khong'), d(g(5), 1, 'khong'), d(g(3), -1, 'ghi'), d(g(4), -1, 'ghi'),
          d(g(0), 1, 'vao', dict(sl=100.0)), d(g(0), 1, 'vao', dict(sl=100.25)),            # stop-loss theo giá trên trang (trừ khoảng nối 294)
          d(g(0), 1, 'vao', dict(trap=True)), d(g(5), 1, 'vao', dict(trap=True)),
          d(g(1), 1, 'vao', dict(trap=True, tu_xn=True)), d(g(0), 1, 'vao', dict(tu_xn=True)),
          d(g(4), 1, 'vao', dict(tu=g(4), den=g(6))), d(g(4), 1, 'vao', dict(tu=g(2), den=g(4))), d(g(4), -1, 'vao', dict(tu=g(2), den=g(4))),      # khoảng nến xác nhận
          d(g(4), 1, 'khong', dict(tu=g(4), den=g(5))), d(g(4), 1, 'vao', dict(tu=g(0), den=g(7))))
    got = r29.xet(D, T, ds)
    assert got == [(True, 0), (False, -1), (False, -1), (True, -1), (False, 3), (None, 2), (None, -1), (True, 0), (False, 0), (True, 0), (False, 3),
                   (True, 1), (False, 0), (True, 3), (False, -1), (True, 2), (False, 3), (True, 0)]
    assert r29.dem(got) == (8, 16) and r29.dem([]) == (0, 0) and r29.dem([(None, 3)]) == (0, 0)
    with pytest.raises(AssertionError):
        r29.xet(NS(meta=META, t=T0 + 120 * np.arange(4)), T, (d(g(1), 1, 'khong'),))         # phút không có nến


def test_dong_lenh_va_gio():
    D = NS(meta=META, t=np.array([T0, T0 + 60]))
    T = pd.DataFrame(dict(i_sig=[0, 1], ten=['Bóng trap', 'Hấp thụ'], fill=[30389.75, 30400.], sl=[30404.75, 30380.], s=[15., 20.], res_p=[2, 1], R_p=[-1.03, 1.97]))
    assert r29.dong_lenh(D, T, 0) == 'lệnh số    1 · Bóng trap                                    · vào 30095.75, stop-loss 30110.75 (15.00 điểm) · thua -1.03R'
    assert r29.dong_lenh(D, T, 1).endswith('· vào 30106.00, stop-loss 30086.00 (20.00 điểm) · thắng +1.97R') and r29.gio(D, 1) == '06:01'


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v8.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S, A = v9.bang_tin_hieu(D, P, m, N)
    return NS(D=D, P=P, N=N, A=A, T=v9.loc9(A))


@need_cache
def test_that_doi_chieu_38_tren_41(real):
    """Bản 9 tái hiện 38 / 41 nhận xét; ba dòng chưa đạt đúng là ba dòng đã ghi ở SPEC-BAN9.md mục 5 (lệnh 561, 744, 748)."""
    X = r29.xet(real.D, real.T)
    assert r29.dem(X) == (38, 41)
    assert [(r[0][5:], r[1]) for r, (ok, _) in zip(r29.DOI_CHIEU, X) if ok is False] == [('07-02 07:59', 1), ('07-01 22:10', 1), ('07-01 23:12', 1)]
    co = {r[0][5:]: x for r, (_, x) in zip(r29.DOI_CHIEU, X)}
    assert co['06-30 20:25'] == 0 and co['06-30 20:26'] == -1 and co['07-01 22:06'] == -1 and co['07-01 23:12'] == 4 and co['07-02 16:05'] >= 0
    assert sum(x >= 0 for _, x in X) == 25
    k = r29._khoa(real.A)
    ly_do = lambda s, sd: real.A.nhom.values[k[(r29.nen(real.D, '2026-' + s), sd)]]
    assert [ly_do(s, sd) for s, sd in (('06-30 20:26', -1), ('06-30 19:30', -1), ('07-02 07:59', 1), ('07-02 06:01', 1), ('07-02 12:00', -1), ('08-17 06:48', 1))] == ['zone_sai'] * 6
    assert not any((r29.nen(real.D, '2026-' + s), sd) in k for s, sd in (('07-01 22:10', 1), ('07-01 20:56', -1), ('07-02 07:18', -1), ('07-02 06:11', -1)))      # không có tín hiệu


@need_cache
@pytest.mark.parametrize('kx, nlt, truot', [(1.0, 3, ['07-02 07:59']), (1.0, 2, ['07-02 07:59']), (1.0, 10, ['07-02 07:59']), (1.25, 1, ['07-02 07:59']),
                                            (1.0, 1, ['07-02 07:59', '07-01 22:06', '07-01 22:10']),
                                            (0.5, 3, ['07-02 07:59', '07-02 11:50', '07-02 12:00', '07-02 12:01', '07-01 22:06', '07-01 22:10']),
                                            (1.5, 3, ['07-02 07:59', '07-02 19:02'])], ids=str)
def test_that_kiem_huong(real, kx, nlt, truot):
    """37 lần người học chấm hướng tại zone: KX = 1 với 2 – 10 nến liên tiếp tái hiện 36 (chỉ trượt lệnh 561); một nến (bản 7, 8) trượt thêm lệnh 743
    và 744; nới quá hay siết quá đều trượt thêm."""
    hg = r29.kiem_huong(real.D, real.P, real.A, real.N, kx, nlt)
    assert len(hg) == 37 and [r[0][5:] for r, ok in zip(r29.HUONG, hg) if not ok] == truot
    assert r29.kiem_huong.__defaults__[:2] == (1.0, 3)


@need_cache
def test_file_da_ghi_la_ket_qua_cua_ma_hien_tai():
    """out/ban9_do.txt phải đúng từng chữ với r29.bao_cao(); và không có dòng số đo nào của tín hiệu ngoài zone."""
    with open(FILE, encoding='utf-8') as f:
        cu = f.read()
    moi = r29.bao_cao() + '\n'
    if moi != cu:
        a, b = cu.split('\n'), moi.split('\n')
        khac = [i for i, (x, y) in enumerate(zip(a, b)) if x != y][:3]
        pytest.fail(f'out/ban9_do.txt đã cũ: {len(a)} dòng so với {len(b)} dòng; dòng lệch đầu tiên {khac}: ' + ' | '.join(f'{a[i]!r} → {b[i]!r}' for i in khac[:1]))
    so = lambda ten: re.search(re.escape(ten) + r'\s+(\d+)\s+([\d.]+)\s+[\d.]+\s+([\d.]+)\s+[\d.]+\s+(-?[\d.]+)\s', cu).groups()      # n, lệnh/ngày, tỉ lệ thắng, R mỗi lệnh
    assert so('BẢN 9: tại zone, lệnh đảo chiều') == ('479', '7.369', '0.370', '0.073') and '-0.03..+0.18        10281 xx.' in cu
    assert so('ĐÃ TẮT: tại zone, lệnh cùng hướng giá đã đi tới') == ('348', '5.354', '0.345', '0.027')
    assert so('ĐÃ TẮT: zone đã thành vùng giá trị (cả hai hướng)') == ('323', '4.969', '0.294', '-0.126')
    assert so('để đối chiếu: mục Tại zone của trang bản 8 (cả hai hướng)') == ('754', '11.600', '0.358', '0.048')      # đúng con số của out/ban8_do.txt
    assert so('KX 1, 3 nến  ← BẢN 9') == ('479', '7.369', '0.370', '0.073') and so('KX 1, 1 nến  ← bản 7, 8')[0] == '443'
    assert 'ĐỐI CHIẾU TỪNG LỆNH TẠI ZONE ĐÃ NHẬN XÉT: đạt 38 / 41' in cu and cu.count(' ĐẠT      (') == 38 and cu.count(' CHƯA ĐẠT (') == 3 and 'Các dòng chưa đạt (3):' in cu
    assert 'Mục Tại zone của trang bản 8 chấm theo cùng bảng: đạt 28 / 41; lệnh phải KHÔNG có mà trang bản 8 có: 06-30 19:30 sell, 07-02 06:01 buy,' in cu and '07-01 23:12 buy, 06-30 20:26 sell.' in cu
    assert '06-30 20:26 sell ĐẠT      (phải KHÔNG có lệnh) · không có lệnh (tín hiệu bị tắt: lệnh cùng hướng giá đã đi tới zone)   ← lệnh 699 bản 8 (ảnh)' in cu
    assert '06-30 20:25 buy  ĐẠT      (phải có lệnh) · lệnh số    1 · Hấp thụ' in cu and '07-01 21:36 buy  ĐẠT      (phải có lệnh) · lệnh số    3 · Bóng trap' in cu
    assert '07-01 23:12 buy  CHƯA ĐẠT (phải KHÔNG có lệnh) · lệnh số    5' in cu and 'chỉ hết hiệu lực từ 23:17 (xuyên lần thứ 4 lúc 22:03, range đè lên được xác nhận lúc 23:17)' in cu
    assert '22:10 mở 30226.75 cao 30231.75 thấp 30204.25 đóng 30227.25 delta +2 (cửa 5 %: 5.8)' in cu and 'stop-loss sau bóng trap (30206.00) cách giá đóng 42.75 điểm' in cu
    assert re.search(r'KX 1, 3 nến  ← BẢN 9\s+hướng 36 / 37 · đối chiếu 38 / 41 · trượt hướng: 07-02 07:59 buy\n', cu)
    assert re.search(r'KX 1, 1 nến  ← bản 7, 8\s+hướng 34 / 37 · đối chiếu 37 / 41 · trượt hướng: 07-02 07:59 buy, 07-01 22:06 sell, 07-01 22:10 buy\n', cu)
    # lời dặn: không báo cáo gì về lệnh không ở zone
    assert not any(t in cu for t in ('Thuận cấu trúc', 'Phá range', 'Không có bối cảnh', 'Đang trong range', 'mọi tín hiệu', 'thuan_ct', 'pha_range'))
    assert 'Tín hiệu không ở zone đã TẮT' in cu and 'chưa có gì là kiểm định' in cu
    dong = [x for x in cu.split('\n') if re.search(r'\s\d+\s+\d+\.\d{3}\s', x)]              # mọi dòng số đo: không dòng nào nhiều lệnh hơn số tín hiệu tại zone
    assert len(dong) >= 29 and all(int(re.search(r'\s(\d+)\s+\d+\.\d{3}\s', x).group(1)) <= 754 for x in dong)
