# -*- coding: utf-8 -*-
"""Test r27_ban7.py: các hàm lẻ của phần đo bản 7 (tìm nến theo giờ VN, so hai nhóm lệnh, dò lệnh bản 6 trong bảng bản 7, đối chiếu hai cách gọi
"đảo chiều tại zone"), và trên dữ liệu thật: file out/ban7_do.txt đúng là kết quả của mã hiện tại."""
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import r27_ban7 as r27
import vung
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace
FILE = os.path.join(r27.HERE, 'out', 'ban7_do.txt')


def test_nen():
    """Giờ ghi trong nhận xét là giờ VN (UTC + 7); D.t là giây UTC."""
    t0 = int(pd.Timestamp('2026-07-01 23:00').timestamp())                    # 06:00 giờ VN ngày 02/07
    D = NS(t=np.array([t0 - 120, t0 - 60, t0, t0 + 60, t0 + 180]))
    assert r27.nen(D, '2026-07-02 06:00') == 2 and r27.nen(D, '2026-07-02 05:58') == 0 and r27.nen(D, '2026-07-02 06:03') == 4
    with pytest.raises(AssertionError):
        r27.nen(D, '2026-07-02 06:02')                                         # phút không có nến


def test_khoa_va_co_lenh():
    t0 = int(pd.Timestamp('2026-07-01 23:00').timestamp())
    D = NS(t=t0 + 60 * np.arange(5))
    T = pd.DataFrame(dict(i_sig=[0, 2, 2, 4], side=[1, 1, -1, -1]))
    assert r27.khoa(T) == {(0, 1), (2, 1), (2, -1), (4, -1)}
    ca = (('2026-07-02 06:00', 1), ('2026-07-02 06:00', -1, 'thừa'), ('2026-07-02 06:02', -1), ('2026-07-02 06:04', 1), ('2026-07-02 06:03', 1))
    assert r27.co_lenh(D, T, ca) == '06:00✓ 06:00✗ 06:02✓ 06:04✗ 06:03✗'      # đúng nến nhưng sai phía thì không tính


def _T(sess, thang, R=None):
    thang = np.asarray(thang, bool)
    return pd.DataFrame(dict(i_sig=np.asarray(sess), res_p=np.where(thang, 1, 2), R_p=np.where(thang, 2.0, -1.0) if R is None else np.asarray(R, float)))


def test_hieu():
    D = NS(sess=np.arange(40))                                                 # nến i thuộc phiên i
    A = _T(range(40), [1] * 40)
    C = _T(range(40), [0] * 40)
    assert r27.hieu(D, A, C) == 'thắng +100.0 điểm phần trăm (90 %: +100.0..+100.0); R +3.000 (90 %: +3.00..+3.00)'
    assert r27.hieu(D, C, A) == 'thắng -100.0 điểm phần trăm (90 %: -100.0..-100.0); R -3.000 (90 %: -3.00..-3.00)'
    assert r27.hieu(D, A, A) == 'thắng +0.0 điểm phần trăm (90 %: +0.0..+0.0); R +0.000 (90 %: +0.00..+0.00)'
    assert r27.hieu(D, A.iloc[:19], C) == r27.hieu(D, A, C.iloc[:19]) == 'mẫu dưới 20 lệnh, không so'
    # 20 phiên đầu thắng hết, 20 phiên sau thua hết, so với nhóm thắng một nửa ở MỖI phiên: chênh 0, khoảng 90 % phải ôm số 0 và đối xứng
    X = _T(range(40), [1] * 20 + [0] * 20)
    Y = _T(list(range(40)) * 2, [1] * 40 + [0] * 40)
    s = r27.hieu(D, X, Y)
    lo, hi = (float(v) for v in s.split('(90 %: ')[1].split(')')[0].split('..'))
    assert s.startswith('thắng +0.0 điểm phần trăm') and lo < -10 and hi > 10 and abs(lo + hi) < 6
    assert r27.hieu(D, X, Y) == s                                              # cùng hạt giống thì lặp lại y hệt


def test_kiem_cu():
    T6 = pd.DataFrame(dict(i_sig=[10, 20, 30, 40, 50, 60], side=[1, -1, 1, -1, 1, 1], is_trap=[True, True, False, True, True, True],
                           k_TRAPB=[8, 17, -1, 37, 48, 57]))
    T7 = pd.DataFrame(dict(i_sig=[10, 18, 19, 20, 39, 49, 55, 62], side=[1, -1, -1, 1, 1, 1, 1, 1],
                           is_trap=[True, True, True, True, True, False, True, True], k_TRAPB=[8, 17, 17, 17, 37, 48, 44, 57]))
    got = r27.kiem_cu(T6, T7, ds=(1, 2, 3, 4, 5, 6))
    assert got[0] == (1, 0, 0)                      # cùng nến xác nhận, cùng phía
    assert got[1] == (2, 2, 1)                      # lệnh sell nến 20 không còn; cùng nến trap 17 có hai lệnh sell sớm hơn → lấy lệnh gần nhất (nến 19)
    assert got[2] == (3, -1, 0)                     # không phải bóng trap thì không dò theo nến trap
    assert got[3] == (4, -1, 0)                     # cùng nến trap nhưng khác phía
    assert got[4] == (5, -1, 0)                     # cùng nến trap, sớm hơn, nhưng lệnh kia không phải bóng trap; nến 55 là nến trap khác
    assert got[5] == (6, -1, 0)                     # cùng nến trap nhưng xác nhận MUỘN hơn thì không tính


def test_nhan_r25_va_bang_cheo():
    n = 60
    P = dict(sess=np.zeros(n, np.int64), l=np.full(n, 100.0), h=np.full(n, 101.0))
    T = pd.DataFrame(dict(
        side=[1, 1, -1, 1, 1, 1, -1], i_k0=[30] * 7, i_sig=[31] * 7,
        at_zone=[True, True, True, True, True, False, True], z_gan=[True, True, True, True, False, False, True],
        z_den=['tren', 'tren', 'tren', '', 'tren', 'tren', 'duoi'],
        zv_id=[0, 0, -1, 2, 1, -1, 3], zv_dc=[True, False, False, True, False, False, True],
        res_p=[1, 2, 1, 2, 1, 3, 2], R_p=[2.0, -1, 2, -1, 2, 0.3, -1]))
    A, G = r27.nhan_r25(P, T)
    assert A.tolist() == ['đảo chiều', 'đảo chiều', 'đi tiếp', 'ở trong zone', 'không tại zone', 'không tại zone', 'đảo chiều']
    assert G.tolist() == ['đảo chiều', 'đi tiếp', 'không tại zone', 'đảo chiều', 'đi tiếp', 'không tại zone', 'đảo chiều']
    L = r27.doi_chieu_r25(NS(P=P, D=NS(sess=P['sess'])), T).split('\n')
    o = lambda s: s.split()
    assert len(L) == 7 and L[0].split('→')[1].split() == ['đảo', 'chiều', 'đi', 'tiếp', 'không', 'tại', 'zone', 'cộng']
    assert o(L[1]) == ['đảo', 'chiều', '2', '(50.0', '%)', '1', '(0.0', '%)', '0', '3', '(33.3', '%)']
    assert o(L[2]) == ['đi', 'tiếp', '0', '0', '1', '(100.0', '%)', '1', '(100.0', '%)']
    assert o(L[3]) == ['ở', 'trong', 'zone', '1', '(0.0', '%)', '0', '0', '1', '(0.0', '%)']
    assert o(L[4]) == ['không', 'tại', 'zone', '0', '1', '(100.0', '%)', '1', '(0.0', '%)', '2', '(50.0', '%)']
    assert o(L[5]) == ['cộng', '3', '(33.3', '%)', '2', '(50.0', '%)', '2', '(50.0', '%)', '7', '(42.9', '%)']
    assert L[6] == '  Cách 20 nến, đảo chiều trừ đi tiếp: mẫu dưới 20 lệnh, không so'


def test_ca_kiem_khong_trung_va_du():
    """8 lệnh bỏ lỡ, 21 + 1 lệnh đã chấm hướng, 25 lệnh được nhắc: không trùng nhau, và mọi lệnh đã chấm hướng đều thuộc 25 lệnh được nhắc."""
    assert len(r27.BO_LO) == len({(s, sd) for s, sd, *_ in r27.BO_LO}) == 8 and sum(w == 'zone' for *_, w, _ in r27.BO_LO) == 7
    huong = [n for n, _ in r27.HUONG + r27.NGOAI_LE]
    assert len(huong) == len(set(huong)) == 22 and set(huong) < set(r27.DA_CHAM) and len(set(r27.DA_CHAM)) == len(r27.DA_CHAM) == 25
    assert set(r27.DA_CHAM) - set(huong) == {1, 5, 6}                          # ba lệnh ngày 18/06 không ở zone nào
    assert {w for _, w in r27.HUONG} == {'zone', 'zone_tiep'}


@need_cache
def test_file_da_ghi_la_ket_qua_cua_ma_hien_tai():
    """out/ban7_do.txt phải đúng từng chữ với r27.bao_cao() (chạy lại toàn bộ phép đo, khoảng 1 phút)."""
    with open(FILE, encoding='utf-8') as f:
        cu = f.read()
    moi = r27.bao_cao() + '\n'
    if moi != cu:
        a, b = cu.split('\n'), moi.split('\n')
        khac = [i for i, (x, y) in enumerate(zip(a, b)) if x != y][:3]
        pytest.fail(f'out/ban7_do.txt đã cũ: {len(a)} dòng so với {len(b)} dòng; dòng lệch đầu tiên {khac}: ' + ' | '.join(f'{a[i]!r} → {b[i]!r}' for i in khac[:1]))
    # vài con số báo cáo dựa vào: đọc thẳng từ file
    so = lambda ten: re.search(re.escape(ten) + r'\s+(\d+)\s+[\d.]+\s+[\d.]+\s+([\d.]+)\s+[\d.]+\s+(-?[\d.]+)\s', cu).groups()      # n, tỉ lệ thắng, R mỗi lệnh
    assert '(4673 tín hiệu, 4586 lệnh chấm được; 2162 lệnh thuộc bản 7)' in cu
    assert so('BẢN 6 vòng 6 (ba bối cảnh được vào của bc.py)') == ('1489', '0.327', '-0.036')
    assert so('BẢN 7 (tín hiệu mới + bối cảnh mới)') == ('2162', '0.322', '-0.059')
    assert '5b. Hướng tại zone: 28 / 29 phán đoán' in cu and 'lệnh 561 bản 6: người học → Tại zone; bản 7 → Tại zone nhưng đi tiếp' in cu
    assert 'xếp theo cách 20 nến của r25 (KET-QUA.md mục 4m): tái hiện 20 / 29.' in cu
    # bảng chéo 2d: tổng hàng theo cách 20 nến phải đúng số của out/zone_dao_chieu.txt (287 lệnh đảo chiều rộng, 240 lệnh đi tiếp ở R:R 1:2)
    assert re.search(r'\n  đảo chiều\s+222 \(33\.8 %\)\s+53 \(43\.4 %\)\s+12 \(33\.3 %\)\s+287 \(35\.5 %\)\n', cu)
    assert re.search(r'\n  đi tiếp\s+69 \(27\.5 %\)\s+171 \(33\.3 %\)\s+0\s+240 \(31\.7 %\)\n', cu)
    assert '23 lệnh còn nguyên (cùng nến xác nhận), 2 lệnh nay xác nhận sớm hơn trên cùng nến trap, 0 lệnh mất' in cu
    assert cu.count('· ĐÚNG   ←') == 8 and 'KHÔNG CÓ LỆNH' not in cu and 'SAI bối cảnh' not in cu and 'KHÔNG CÒN' not in cu
