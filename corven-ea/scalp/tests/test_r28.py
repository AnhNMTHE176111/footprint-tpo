# -*- coding: utf-8 -*-
"""Test r28_ban8.py: bộ công tắc từng thay đổi, bảng ca kiểm, phép dời stop-loss của mục 6, và trên dữ liệu thật: file out/ban8_do.txt đúng là kết
quả của mã hiện tại."""
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import r27_ban7 as r27
import r28_ban8 as r28
import trap
import v8
import vung
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace
FILE = os.path.join(r28.HERE, 'out', 'ban8_do.txt')
T0 = int(pd.Timestamp('2026-07-01 23:00').timestamp())                         # 06:00 giờ VN ngày 02/07
META = dict(ROLL_OFFSET='294.0', roll_time_utc='2026-09-14 22:00:00')


def mac_dinh(f, bo=1):
    return dict(zip(f.__code__.co_varnames[bo:], f.__defaults__))


def test_kw_buoc():
    """Không bật gì = bộ công tắc CU7 (tín hiệu bản 7); bật đủ chín bước = mặc định của v8; mỗi bước chỉ đổi đúng công tắc của nó."""
    ten = [b for b, _ in r28.BUOC]
    assert ten == ['1', '2', '3', '4', '5', '6a', '6b', '7', '8'] and r28.kw_buoc([]) == v8.CU7
    du = r28.kw_buoc(ten)
    tr, rt, sg = mac_dinh(v8.trap_c8), mac_dinh(v8.rtz_c8, 3), mac_dinh(v8.signals8, 3)
    assert all(tr[k] == v for k, v in du['trap_kw'].items()) and all(rt[k] == v for k, v in du['rtz_kw'].items())
    assert all(sg[k] == v for k, v in du.items() if k not in ('trap_kw', 'rtz_kw')) and set(du) == {'kdl', 'ar_cap', 'win_sau', 'trap_kw', 'rtz_kw'}
    khac = lambda b: {(k, q) for k, v in r28.kw_buoc([b]).items() for q in (v if isinstance(v, dict) else [None]) if (v[q] if q else v) != (v8.CU7[k][q] if q else v8.CU7[k])}
    assert khac('1') == {('kdl', None), ('trap_kw', 'kdl'), ('rtz_kw', 'kdl')} and khac('2') == {('ar_cap', None)}
    assert khac('3') == {('trap_kw', 'manh')} and khac('4') == {('trap_kw', 'slb')} and khac('5') == {('trap_kw', 'tu_dot')}
    assert khac('6a') == {('trap_kw', 'win_in'), ('win_sau', None)} and khac('6b') == {('trap_kw', 'G')} and khac('7') == {('trap_kw', 'kill')}
    assert khac('8') == {('rtz_kw', 'bong')}
    a = r28.kw_buoc(['6a', '7'])
    assert (a['trap_kw']['win_in'], a['win_sau'], a['trap_kw']['kill'], a['trap_kw']['G'], a['kdl']) == (True, False, 3, 5, 0.0)
    assert v8.CU7['trap_kw']['kill'] == 1 and r28.kw_buoc([])['trap_kw'] is not v8.CU7_TRAP                # không sửa vào bộ công tắc gốc


def test_lech():
    roll = int(pd.Timestamp(META['roll_time_utc'], tz='UTC').timestamp())
    D = NS(meta=META, t=np.array([roll - 60, roll, roll + 60]))
    assert [r28.lech(D, j) for j in range(3)] == [294.0, 0.0, 0.0]


def bang_gia(rows):
    """rows = [(nến, phía, nhom, sl, is_trap, tu_xn)]"""
    return pd.DataFrame(rows, columns=['i_sig', 'side', 'nhom', 'sl', 'is_trap', 'tu_xn'])


def test_xet_ca():
    D = NS(meta=META, t=T0 + 60 * np.arange(8))
    T = bang_gia([(0, 1, 'zone', 394., True, False), (1, 1, 'thuan_ct', 394., True, True), (2, -1, 'zone_gt', 394., False, False), (3, -1, 'zone', 394., False, False),
                  (4, 1, 'zone', 394., True, True), (5, 1, 'khac', 394., False, False)])
    g = lambda phut: f'2026-07-02 06:0{phut}'
    ca = ((g(0), 1, 'zone', {}, ''), (g(0), -1, 'zone', {}, ''), (g(1), 1, 'zone', {}, ''),                       # có đúng mục / sai phía / sai mục
          (g(6), 1, 'khong', {}, ''), (g(5), 1, 'khong', {}, ''),                                                 # không có lệnh / có lệnh (dù ở mục không vào)
          (g(6), 1, 'khong_vao', {}, ''), (g(2), -1, 'khong_vao', {}, ''), (g(5), 1, 'khong_vao', {}, ''), (g(3), -1, 'khong_vao', {}, ''), (g(1), 1, 'khong_vao', {}, ''),
          (g(0), 1, 'zone', dict(sl=100.0), ''), (g(0), 1, 'zone', dict(sl=100.25), ''),                           # stop-loss theo giá trên trang (trừ khoảng nối 294)
          (g(0), 1, 'zone', dict(trap=True), ''), (g(3), -1, 'zone', dict(trap=True), ''),
          (g(4), 1, 'zone', dict(trap=True, tu=True), ''), (g(0), 1, 'zone', dict(trap=True, tu=True), ''))
    got = r28.xet_ca(D, T, ca)
    assert got == [(True, 0), (False, -1), (False, 1), (True, -1), (False, 5), (True, -1), (True, 2), (True, 5), (False, 3), (False, 1),
                   (True, 0), (False, 0), (True, 0), (False, 3), (True, 4), (False, 0)]
    assert r28.chuoi_ca(D, T, ca[:5]) == '06:00✓ 06:00✗ 06:01✗ 06:06✓ 06:05✗'
    assert r28.con_dung(D, T, ((g(0), 1), (g(1), 1), (g(3), -1), (g(3), 1), (g(6), 1), (g(2), -1))) == 2
    with pytest.raises(AssertionError):
        r28.xet_ca(NS(meta=META, t=T0 + 120 * np.arange(4)), T, ((g(1), 1, 'khong', {}, ''),))                     # phút không có nến


def test_do_sl_va_trong(monkeypatch):
    """Mỗi cách đặt chỉ đổi cột sl: mép ngoài của bóng (= sl đang dùng lùi lại 1 điểm) ∓ đệm; 'rau' = cột slw. Tập chung = lệnh chấm được ở mọi cách."""
    S = pd.DataFrame(dict(i_sig=[10, 11, 12], side=[1, -1, 1], sl=[99., 111., 199.], slw=[95., 115., 150.], c=[105., 105., 201.]), index=[7, 8, 9])
    thay = []
    def cham(D, Y):                                                             # bản giả của trades8: giữ lệnh có stop-loss từ 2 tới dưới 30 điểm tính từ c
        thay.append(Y.sl.tolist())
        s = Y.side.values * (Y.c.values - Y.sl.values)
        return Y[(s >= 2) & (s < 30)]
    monkeypatch.setattr(r28.v8, 'trades8', cham)
    R, chung = r28.do_sl(None, S)
    assert list(R) == [b for b, _ in r28.SL_DEM] == ['rau', 2.0, 1.0, .5, .25, 0.0, -.75, -1.75]
    assert thay == [[95., 115., 150.], [98., 112., 198.], [99., 111., 199.], [99.5, 110.5, 199.5], [99.75, 110.25, 199.75], [100., 110., 200.],
                    [100.75, 109.25, 200.75], [101.75, 108.25, 201.75]]
    assert [len(R[b]) for b in R] == [2, 3, 3, 2, 2, 2, 2, 2] and chung == {(10, 1), (11, -1)} and R[1.0].index.tolist() == [0, 1, 2]
    assert S.sl.tolist() == [99., 111., 199.]                                   # bảng gốc không bị sửa
    R2, chung2 = r28.do_sl(None, S, dem=((1.0, ''), (0.0, '')), buf=2.0)        # đệm đang dùng 2 điểm: mép ngoài = sl ± 2
    assert thay[-2:] == [[100., 110., 200.], [101., 109., 201.]] and chung2 == {(10, 1), (11, -1)}
    T = pd.DataFrame(dict(i_sig=[10, 10, 11, 12], side=[1, -1, -1, 1], x=[1, 2, 3, 4]))
    assert r28.trong(T, chung).x.tolist() == [1, 3] and r28.trong(T, set()).x.tolist() == []
    assert [b for b, t in r28.SL_DEM if 'ĐANG DÙNG' in t] == [trap.BUF] and len({t for _, t in r28.SL_DEM}) == 8


def test_kq_va_ba_dong():
    assert [r28.kq(NS(res_p=r, R_p=x)) for r, x in ((1, 1.97), (2, -1.03), (4, 0.741), (3, -0.2))] == ['thắng +1.97R', 'thua -1.03R', 'hết giờ +0.74R', 'hết giờ -0.20R']
    T = pd.DataFrame(dict(nhom=['zone', 'zone_gt', 'thuan_ct', 'khac', 'pha_range', 'range']))
    a = r28.ba_dong('x', T)
    assert [t for t, _ in a] == ['x | mọi tín hiệu', '    được vào', '    tại zone'] and [len(d) for _, d in a] == [6, 3, 1]


def test_ca_kiem_khong_trung_va_du():
    """15 ca của vòng này (10 phải có ở mục Tại zone, 4 phải không có, 1 phải không được vào), 2 lệnh để ngỏ, 25 lệnh tại zone đã chấm đúng."""
    ca = [(s, sd) for s, sd, *_ in r28.CA]
    assert len(ca) == len(set(ca)) == 15 and [w for _, _, w, _, _ in r28.CA].count('zone') == 10 and [w for _, _, w, _, _ in r28.CA].count('khong') == 4
    assert [c[0][5:] for c in r28.CA if c[2] == 'khong_vao'] == ['07-01 23:12'] and all(set(c[3]) <= {'sl', 'trap', 'tu'} for c in r28.CA)
    assert len(r28.DE_NGO) == 2 and not {(s, sd) for s, sd, _ in r28.DE_NGO} & set(ca)
    assert len(r28.DUNG) == len(set(r28.DUNG)) == 25
    assert {(s, sd) for s, sd, w, _, _ in r28.CA if w == 'zone'} | {(s, sd) for s, sd, w, _ in r27.BO_LO if w == 'zone'} <= set(r28.DUNG)
    assert not set(r28.DUNG) & {(s, sd) for s, sd, w, _, _ in r28.CA if w != 'zone'}
    assert all(pd.Timestamp('2026-06-18') <= pd.Timestamp(s) < pd.Timestamp('2026-10-17') for s, _ in list(r28.DUNG) + ca)      # chỉ giai đoạn học


@need_cache
def test_file_da_ghi_la_ket_qua_cua_ma_hien_tai():
    """out/ban8_do.txt phải đúng từng chữ với r28.bao_cao() (chạy lại toàn bộ phép đo, khoảng 1 phút)."""
    with open(FILE, encoding='utf-8') as f:
        cu = f.read()
    moi = r28.bao_cao() + '\n'
    if moi != cu:
        a, b = cu.split('\n'), moi.split('\n')
        khac = [i for i, (x, y) in enumerate(zip(a, b)) if x != y][:3]
        pytest.fail(f'out/ban8_do.txt đã cũ: {len(a)} dòng so với {len(b)} dòng; dòng lệch đầu tiên {khac}: ' + ' | '.join(f'{a[i]!r} → {b[i]!r}' for i in khac[:1]))
    # vài con số báo cáo dựa vào: đọc thẳng từ file
    so = lambda ten: re.search(re.escape(ten) + r'\s+(\d+)\s+[\d.]+\s+[\d.]+\s+([\d.]+)\s+[\d.]+\s+(-?[\d.]+)\s', cu).groups()      # n, tỉ lệ thắng, R mỗi lệnh
    assert '(4994 tín hiệu, 4882 lệnh chấm được; 2374 lệnh thuộc bản 8)' in cu
    assert so('BẢN 7 (ba bối cảnh được vào của bc7.py)') == ('2162', '0.322', '-0.059')
    assert so('BẢN 8 (tín hiệu mới + bối cảnh mới)') == ('2374', '0.334', '-0.028')
    assert so('Tại zone (zone còn hiệu lực)') == ('754', '0.358', '0.048') and so('Zone đã thành vùng giá trị  [không vào]') == ('283', '0.300', '-0.113')
    # mục 5: 14 / 15 ca kiểm, ca chưa đạt là lệnh 748; không mất lệnh nào đã được nhắc ở vòng 4
    assert cu.count(' ĐẠT      (') == 14 and cu.count(' CHƯA ĐẠT (') == 1 and '07-01 23:12 buy  CHƯA ĐẠT (phải không được vào)' in cu
    assert '07-01 21:36 buy  ĐẠT      (phải có lệnh ở mục Tại zone) · lệnh số  781' in cu and 'vào 30228.50, stop-loss 30212.00 (16.50 điểm) · thắng +1.97R' in cu
    assert cu.count(' · ĐÚNG\n') == 8 and 'KHÔNG CÓ LỆNH' not in cu and 'SAI bối cảnh' not in cu and 'KHÔNG CÒN' not in cu
    assert '23 lệnh còn nguyên (cùng nến xác nhận), 2 lệnh nay xác nhận sớm hơn trên cùng nến trap, 0 lệnh mất' in cu
    assert '5d. 25 lệnh tại zone người học đã chấm là vào đúng (hai vòng): 25 lệnh nằm ở mục Tại zone của bản 8. Lệch:\n\n6.' in cu
    # mục 6: câu hỏi của nhận xét lệnh 759
    assert 'Tại zone, có bóng trap: 632 tín hiệu, 562 lệnh chấm được ở mọi cách đặt (tập chung)' in cu
    assert so('cách mép ngoài 1 điểm (ĐANG DÙNG)') == ('562', '0.359', '0.053') and so('ngay mép ngoài của bóng') == ('562', '0.354', '0.028')
    assert so('lùi vào trong bóng 1,75 điểm (mép trong)') == ('562', '0.352', '-0.005') and so('cách mép ngoài 1 tick (0,25 điểm)') == ('562', '0.351', '0.019')
    assert 'cách mép ngoài 1 điểm (ĐANG DÙNG)           : vào 30080.75, stop-loss 30095.75 (15.00 điểm), đích 30050.75 → thua -1.03R' in cu
    assert 'cách mép ngoài 0,5 điểm                     : vào 30080.75, stop-loss 30095.25 (14.50 điểm), đích 30051.75 → thắng +1.97R' in cu
    # mục 7: luật tạm "zone đã thành vùng giá trị"
    assert '627 zone; 152 zone bị xuyên đủ 4 lần, 119 zone có range đè lên, 81 zone hết hiệu lực trước lúc hết hạn. Lệnh rơi vào mục này: 283 lệnh ở 37 zone, 26 phiên.' in cu
    assert re.search(r'xuyên ≥ 4 lần \+ có range  ← BẢN 8\s+đụng 0 / 25 · 748 CÒN\n', cu) and re.search(r'xuyên ≥ 4 lần, không cần range\s+đụng 9 / 25 · 748 bị loại\n', cu)
    assert 'bị xuyên lần thứ 4 lúc 22:03, range đè lên được xác nhận lúc 23:17 → hết hiệu lực từ 23:17; nến xác nhận của lệnh 748 là 23:12 nên luật này KHÔNG bỏ được lệnh 748.' in cu
