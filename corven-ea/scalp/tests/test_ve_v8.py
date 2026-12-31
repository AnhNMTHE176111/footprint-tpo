# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 8 (ve_v8.py): một mục Tại zone (không tách hướng), chữ và cờ của từng lệnh khớp bảng v8.bang_review, dòng stop-loss và dòng
"bên thắng" của bản 8, bộ lọc ca kiểm, và trang đã dựng trong out/ đúng là trang của mã hiện tại."""
import json
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import bc8
import r27_ban7 as r27
import r28_ban8 as r28
import v2
import v8
import ve_v6
import ve_v7
import ve_v8
import vung
from trap import BUF, data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
TRANG = os.path.join(ve_v8.HERE, 'out', 'xem_lenh_v8.html')
NS = types.SimpleNamespace
META = dict(ROLL_OFFSET='294.0', roll_time_utc='2026-09-14 22:00:00')
T0 = int(pd.Timestamp('2026-07-01 23:00').timestamp())                         # 06:00 giờ VN ngày 02/07


# ================================================================ hàm lẻ, không cần dữ liệu thật
def test_muc_va_bo_loc():
    """Sáu mục: ba mục được vào rồi ba mục không vào; chỉ MỘT mục cho mọi lệnh tại zone còn hiệu lực — không còn mục "đảo chiều" / "đi tiếp"."""
    assert ve_v8.CTX[:3] == list(bc8.VAO8) and set(ve_v8.CTX) == set(bc8.NHOM8) and len(ve_v8.MUC) == 6
    assert all(t.startswith('Không vào') == (k not in bc8.VAO8) for k, t, _ in ve_v8.MUC)
    ten = [t for _, t, _ in ve_v8.MUC]
    assert ten[0] == 'Tại zone' and sum('zone' in t.lower() for t in ten) == 2 and not any('đảo chiều' in t or 'đi tiếp' in t for t in ten)
    assert 'ngược hay cùng hướng giá đã đi tới zone, đều nằm chung ở mục này' in ve_v8.MUC[0][2]
    assert len(ve_v8.FILTERS) == len(set(ve_v8.FILTERS)) == 26 <= 30                         # cờ gói trong một số 32 bit của trình duyệt
    assert ve_v8.FILTERS[10:12] == ['Zone: lệnh ngược hướng giá đã đi tới', 'Zone: lệnh cùng hướng giá đã đi tới'] and ve_v8.FILTERS[16] == 'Zone: đã bị xuyên qua từ 4 lần'


def test_gio_vn():
    D = NS(t=np.array([T0, T0 + 17 * 3600 + 59 * 60]))
    assert ve_v8.gio_vn(D, 0) == '06:00 ngày 02/07' and ve_v8.gio_vn(D, 1) == '23:59 ngày 02/07'


def test_sl_cham():
    """Nến SAU nến trap xa nhất, tới hết nến xác nhận, đã chạm mức stop-loss (chạm đúng mức cũng tính); nến trap thì không xét."""
    P = dict(l=np.array([90., 90., 96., 94., 96., 95.25, 95., 80.]), h=np.array([110., 110., 104., 106., 104., 104.75, 105., 120.]))
    T = pd.DataFrame(dict(k0_TRAPB=[1, 1, 3, 3, 3, 4, 1, 1, 6, -1], i_sig=[3, 2, 5, 6, 6, 5, 3, 3, 6, 3], side=[1, 1, 1, 1, -1, -1, 1, 1, 1, 1],
                          sl=[95., 95., 95., 95., 105., 104.75, 95., 95., 95., 95.], sl_src=list('ttttttwttt'), is_trap=[True] * 7 + [False, True, True]))
    assert ve_v8.sl_cham(P, T).tolist() == [True, False, False, True, True, True, False, False, False, False]
    assert ve_v8.sl_cham(P, T.iloc[:0]).tolist() == []


def test_sl_text8():
    """Nến 0 trước chỗ nối hợp đồng (giá trên trang = giá dữ liệu − 294), nến 1 và 2 sau chỗ nối."""
    D = NS(meta=META, t=np.array([0, 2 * 10 ** 9, 2 * 10 ** 9 + 60]))
    w = lambda **k: NS(**dict(dict(side=-1, i_sig=1, i_fill=2, sl_src='t', sl=108.75, fill=100., slw=108.75), **k))
    f = lambda cham=False, **k: ve_v8.sl_text8(D, w(**k), cham)
    assert f() == 'sau bóng trap xa nhất: mép ngoài của bóng ở 107,75, stop-loss cách đó 1 điểm'
    assert f(True) == 'sau bóng trap xa nhất: mép ngoài của bóng ở 107,75, stop-loss cách đó 1 điểm (các nến sau nến trap đã chạm qua mức này trước khi vào lệnh)'
    assert f(True, slw=111.) == ('sau bóng trap xa nhất: mép ngoài của bóng ở 107,75, stop-loss cách đó 1 điểm (các nến sau nến trap đã chạm qua mức này trước khi vào lệnh)'
                                 ' — đặt qua râu thì cách 11 điểm')
    assert f(side=1, sl=91.25, slw=91.25) == 'sau bóng trap xa nhất: mép ngoài của bóng ở 92,25, stop-loss cách đó 1 điểm'
    assert f(i_sig=0, i_fill=0, sl=30389.75, slw=30389.75) == 'sau bóng trap xa nhất: mép ngoài của bóng ở 30.094,75, stop-loss cách đó 1 điểm'      # lệnh 759
    assert f(sl_src='r', sl=111., slw=111.) == 'qua râu xa nhất của các nến từ lúc chạm zone tới nến xác nhận'
    assert f(sl_src='w', sl=111., slw=111.) == 'qua râu xa nhất của cụm nến setup' and f(sl_src='z', sl=105., slw=105.) == 'ngay sau mép chuỗi mất cân bằng'
    assert f(sl_src='z', sl=105., slw=107.5) == 'ngay sau mép chuỗi mất cân bằng — đặt qua râu thì cách 7,5 điểm'
    assert 'nến xác nhận' not in f(sl=111., slw=111.)                                       # không còn ngoại lệ "ngay sau râu nến xác nhận" của bản 5 – 7


def test_ben_thang8():
    w = lambda **k: NS(**dict(dict(w_dot=False, w_stk=False, w_wick=False, w_beyond=False, w_body=False, sl_src='t', is_trap=True, tu_xn=False, side=1), **k))
    f = lambda **k: ve_v8.ben_thang8(w(**k))
    assert f(w_dot=True, w_body=True) == 'bóng nổ trong thân, thân dài' and f(w_beyond=True, sl_src='r', is_trap=False) == 'đóng vượt cụm nến setup'
    assert f() == 'đóng vượt đỉnh nến trap' and f(side=-1) == 'đóng dưới đáy nến trap' and f(tu_xn=True) == 'nến trap tự đóng về phía lệnh'
    assert f(sl_src='r', is_trap=False) == 'nến xác nhận đóng mạnh lên trên zone (thân và delta thuận lệnh, râu phía đóng cửa không quá 1/3 biên độ)'
    assert f(sl_src='r', is_trap=False, side=-1).startswith('nến xác nhận đóng mạnh xuống dưới zone') and f(sl_src='w', is_trap=False) == ''


def test_chu_zone8():
    D = NS(t=np.array([T0, T0 + 60]))
    w = lambda **k: NS(**dict(dict(zv_id=3, zv_den=1, zv_rt=False, zv_vt='trong', zv_dist=0.0, side=1, zv_dc=True, zv_qua=0, zv_gt=False, zv_gt_tu=-1), **k))
    f = lambda **k: ve_v8.chu_zone8(D, w(**k), 'Z')
    assert f(zv_id=-1) == 'không ghé zone nào'
    assert f() == 'Z (giá tới từ trên; nến xác nhận đóng trong zone; giá đóng cửa chưa xuyên qua zone lần nào) → lệnh buy ngược hướng giá đã đi tới'
    assert f(zv_den=-1, zv_rt=True, zv_vt='qua', zv_dist=7.75, zv_dc=False, zv_qua=3) == (
        'Z (giá tới từ dưới; lần quay lại đầu tiên sau khi zone bị phá; nến xác nhận đóng đã xuyên qua zone 7,75 điểm; giá đóng cửa đã xuyên qua zone 3 lần) → lệnh buy cùng hướng giá đã đi tới')
    assert f(zv_vt='truoc', zv_dist=17.5, side=-1, zv_den=-1, zv_qua=5, zv_gt=True, zv_gt_tu=1) == (
        'Z (giá tới từ dưới; nến xác nhận đóng cách zone 17,5 điểm, còn ở phía giá tới; giá đóng cửa đã xuyên qua zone 5 lần) → lệnh sell ngược hướng giá đã đi tới'
        ' — zone đã thành vùng giá trị từ 06:01 ngày 02/07 (bị xuyên đủ 4 lần và có range đè lên): không vào')
    assert not any(t in f() + f(zv_dc=False) for t in ('đảo chiều', 'đi tiếp'))               # hướng chỉ còn được ghi ra, không còn là tên mục


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def tr():
    D = data.load('NQ')
    out, T = ve_v8.build(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m)
    G = ve_v6.nguon(D)
    P = v8.prep(D)
    return dict(D=D, R=out, T=T, P=P, G=G, X=v8.bang_review(D, P, m, G)[1].reset_index(drop=True), A=int(im[0]), N=int(im[-1]) + 1)


def so(tr, s, sd):
    """Số thứ tự trên trang của lệnh có nến xác nhận s (giờ VN) và phía sd; 0 nếu không có."""
    X = tr['X']
    x = np.flatnonzero((X.i_sig.values == r27.nen(tr['D'], s)) & (X.side.values == sd))
    assert len(x) <= 1, s
    return int(x[0]) + 1 if len(x) else 0


@need_cache
def test_boi_canh_khop(tr):
    """Mục, dòng chữ và cờ của từng lệnh khớp với đúng bảng của v8.bang_review."""
    R, T, X = tr['R'], tr['T'], tr['X']
    assert (X.i_sig.values == T.i_sig.values).all() and (X.side.values == T.side.values).all() and len(R['tr']) == len(X) > 4500
    assert [t['t'] for t in R['tabs']] == [m[1] for m in ve_v8.MUC] and R['K'] == ve_v7.K7 and R['KL'] == ve_v7.KL7 and [t for _, t in R['fo']] == ve_v8.FILTERS
    bit = {t: b for b, t in R['fo']}
    co = lambda r, t: bool(r[17] & bit[t])
    F = ve_v8.FILTERS
    for r, w in zip(R['tr'], X.itertuples()):
        tai = w.zv_id >= 0
        assert ve_v8.CTX[r[20]] == w.nhom and r[3] == w.side and r[18] == w.ten
        s = [R['w'][k] for k in r[21]]
        assert s[0] == bc8.TEN8[w.nhom] + (f' (hồi {w.ct_hoi}, sau {w.ct_pha})' if w.nhom == 'thuan_ct' else '' if w.nhom in bc8.VAO8 else ' (không vào)')
        assert s[1].startswith({1: 'uptrend', -1: 'downtrend', 0: 'chưa rõ'}[w.tr]) and ('đang trong range' in s[2]) == w.in_rg
        assert (r[22] >= 0) == tai == (s[3] != 'không ghé zone nào') == (w.nhom in ('zone', 'zone_gt'))
        assert (' ngược hướng giá đã đi tới' in s[3]) == (tai and bool(w.zv_dc)) == co(r, F[10]) and (' cùng hướng giá đã đi tới' in s[3]) == (tai and not w.zv_dc) == co(r, F[11])
        assert ('zone đã thành vùng giá trị từ ' + ve_v8.gio_vn(tr['D'], max(w.zv_gt_tu, 0)) in s[3]) == bool(w.zv_gt) == (w.nhom == 'zone_gt') == s[3].endswith(': không vào')
        assert (f'giá đóng cửa đã xuyên qua zone {w.zv_qua} lần)' in s[3]) == (tai and w.zv_qua > 0) and ('giá đóng cửa chưa xuyên qua zone lần nào)' in s[3]) == (tai and w.zv_qua == 0)
        assert co(r, F[16]) == (tai and w.zv_qua >= bc8.N_QUA)
        assert ('giá tới từ trên' in s[3]) == (tai and w.zv_den > 0) and ('giá tới từ dưới' in s[3]) == (tai and w.zv_den < 0)
        assert ('lần quay lại đầu tiên sau khi zone bị phá' in s[3]) == (tai and bool(w.zv_rt)) == co(r, F[12])
        assert [co(r, t) for t in F[13:16]] == [w.zv_vt == k for k in ('trong', 'qua', 'truoc')]
        assert ('đóng trong zone' in s[3], 'nến xác nhận đóng đã xuyên qua zone' in s[3], 'còn ở phía giá tới' in s[3]) == tuple(w.zv_vt == k for k in ('trong', 'qua', 'truoc'))
        assert s[4] == {1: 'thuận', -1: 'ngược', 0: 'chưa rõ'}[w.big]
        assert [co(r, t) for t in F[:7]] == [bool(w.is_trap), bool(w.is_div1 or w.is_div2 or w.kem_div), bool(w.is_exh or w.kem_exh), bool(w.is_abs or w.kem_abs),
                                             bool(w.is_stk), bool(w.is_rtz), bool(w.tu_xn)]
        assert [co(r, t) for t in F[18:22]] == [w.big > 0, w.big < 0, bool(w.brk_fail), w.hop8 >= 2]
        assert [co(r, t) for t in F[22:]] == [w.nhom == 'thuan_ct' and x for x in (w.ct_hoi == 'nông', w.ct_hoi == 'sâu', w.ct_pha == 'CHoCH', w.ct_pha == 'BOS')]
        if tai:
            z = R['z'][r[22]]
            assert z[2:4] == [round(w.zv_lo * 4), round(w.zv_hi * 4)] and z[0] <= r[0] <= z[1] and s[3].startswith(z[4] + ' (')
        assert (len(r) == 24) == bool(w.dong_som) == r[12].startswith('Đóng trước')
    n = np.bincount([r[20] for r in R['tr']], minlength=6)
    assert n.tolist() == [(X.nhom == k).sum() for k in ve_v8.CTX] and n.min() > 30
    assert not any('đảo chiều' in t or 'đi tiếp' in t for t in R['w'] + [t['t'] for t in R['tabs']])      # lời dặn: không tách lệnh tại zone theo hướng nữa


@need_cache
def test_chi_so_nen_va_nhan_nen(tr):
    """Mọi chỉ số nến nằm trong trang; nhãn nến của ba loại riêng (retest zone, nến trap tự xác nhận, chạm zone + xác nhận) đúng nến."""
    R, n, A, X, P, Z = tr['R'], tr['R']['n'], tr['A'], tr['X'], tr['P'], tr['G'].Z
    assert n == tr['N'] - A
    trong = lambda *x: all(0 <= i < n for i in x)
    dem = np.zeros(10, int)
    for r, w in zip(R['tr'], X.itertuples()):
        e = r[13]
        assert r[0] < r[1] <= r[2] and trong(*r[:3]) and r[0] == w.i_sig - A and trong(e[1], e[2]) and (e[0] is None or trong(e[0]) and e[0] <= e[1])
        assert all(trong(i) and i not in (e[2], r[0]) for i, _ in e[7]) and -1 <= r[22] < len(R['z']) and 0 <= r[5] < 10
        dem[r[5]] += 1
        key = e[2] + A
        if w.sl_src == 'r':                                                 # chỉ có retest zone: nến chạm zone đã bị phá, trong cửa sổ của tín hiệu
            z = Z.loc[w.rtz_zone]
            assert r[5] == (ve_v7.iRT0 if key == w.i_sig else ve_v7.iRT) and w.i_k0 <= key <= w.i_sig and P['h'][key] >= z.lo and P['l'][key] <= z.hi and e[7] == []
            assert not any(P['h'][t] >= z.lo and P['l'][t] <= z.hi for t in range(w.i_k0, key))
            assert r[19][2] == 'qua râu xa nhất của các nến từ lúc chạm zone tới nến xác nhận'
        elif r[5] == ve_v7.iTU:
            assert w.tu_xn and key == w.i_sig and 'nến trap tự đóng mạnh' in r[19][0]
        else:
            assert r[5] < 7 and (not w.tu_xn or r[5] != v2.KINDS.index('TRAPB'))
        if w.is_rtz:                                                        # thay đổi 8: lý do ghi rõ có bóng phe thua bị kẹt
            assert f'zone bị phá {"lên" if w.side > 0 else "xuống"} rồi giá quay lại test, có bóng {"sell" if w.side > 0 else "buy"} bị kẹt sau giá đóng' in r[19][0]
        if w.is_trap and r[5] != ve_v7.iTU and e[2] != w.k0_TRAPB - A and w.k0_TRAPB - A != r[0]:
            assert [w.k0_TRAPB - A, 'Nến trap'] in e[7]                     # nến trap xa nhất luôn được đánh dấu
    assert dem[ve_v7.iRT] > 20 and dem[ve_v7.iTU] > 300 and dem[ve_v7.iRT0] > 0 and dem[v2.KINDS.index('TRAPB')] > 2500


@need_cache
def test_dong_stop_loss_va_ben_thang(tr):
    """Lệnh bóng trap: dòng "SL đặt" luôn ghi mép ngoài của bóng (= stop-loss lùi lại 1 điểm) và có ghi chú khi các nến sau nến trap đã chạm qua mức
    đó; dòng "bên thắng" không bao giờ trống ở lệnh bóng trap và lệnh retest zone."""
    R, A, X, P = tr['R'], tr['A'], tr['X'], tr['P']
    bit = {t: b for b, t in R['fo']}
    off, roll = R['off'], R['roll']
    vn = lambda x: f'{x:,.2f}'.translate(str.maketrans(',.', '.,'))
    dem = np.zeros(3, int)
    for r, w in zip(R['tr'], X.itertuples()):
        t, cham = r[19][2], bool(r[17] & bit['SL đã bị chạm qua trước khi vào lệnh'])
        gia_sl = (r[14] - (off if r[1] < roll else 0)) / 4                   # stop-loss theo giá in trên trang
        if w.is_trap:
            assert w.sl_src == 't' and t.startswith(f'sau bóng trap xa nhất: mép ngoài của bóng ở {vn(gia_sl + w.side * BUF)}, stop-loss cách đó 1 điểm')
            a, b = int(w.k0_TRAPB), int(w.i_sig)
            that = b > a and (P['l'][a + 1:b + 1].min() <= w.sl if w.side > 0 else P['h'][a + 1:b + 1].max() >= w.sl)
            assert cham == bool(that) == ('đã chạm qua mức này trước khi vào lệnh' in t) and not (cham and w.tu_xn and w.k0_TRAPB == w.k_TRAPB)
            assert r[19][1] != ''
            dem += [cham, not any(getattr(w, k) for k in v2.WIN_NAMES), 0]
        else:
            assert not cham and 'bóng trap' not in t
            if w.sl_src == 'r':
                assert r[19][1] != ''
                dem[2] += not any(getattr(w, k) for k in v2.WIN_NAMES)
        assert ('đặt qua râu thì cách' in t) == (abs(w.slw - w.sl) > 1e-9)
        assert r[15] - r[4] == -2 * (r[14] - r[4]) and (r[4] - r[14]) * w.side > 0          # đích = 2 lần stop-loss, stop-loss đúng phía
    assert (dem > [800, 0, 0]).all(), dem


@need_cache
def test_bo_loc_ca_kiem(tr):
    """Ba bộ lọc ca kiểm: 12 lệnh ứng với nhận xét trên trang bản 7 (11 ca có lệnh + lệnh 743), 32 lệnh liên quan tới vòng 4, và lệnh mới so với bản 7."""
    R, D = tr['R'], tr['D']
    bit = {t: b for b, t in R['fo']}
    chon = lambda t: [i + 1 for i, r in enumerate(R['tr']) if r[17] & bit[t]]
    ca = [so(tr, s, sd) for s, sd, *_ in r28.CA]
    assert [n > 0 for n in ca] == [True, True, False, True, False, True, True, True, True, True, True, True, False, False, True]
    ngo = [so(tr, s, sd) for s, sd, _ in r28.DE_NGO]
    assert ngo[0] > 0 and ngo[1] == 0
    assert chon('Lệnh liên quan tới nhận xét trên trang bản 7') == sorted([n for n in ca if n] + ngo[:1]) and len(chon('Lệnh liên quan tới nhận xét trên trang bản 7')) == 12
    assert [ve_v8.CTX[R['tr'][n - 1][20]] for n in ca if n] == ['zone'] * 11                 # kể cả lệnh 748: chưa loại được
    bo_lo = [so(tr, s, sd) for s, sd, *_ in r27.BO_LO]
    v4 = chon('Lệnh liên quan tới nhận xét vòng 4 (trang bản 6)')
    assert all(bo_lo) and set(bo_lo) <= set(v4) and len(v4) == 32
    assert [ve_v8.CTX[R['tr'][n - 1][20]] for n in bo_lo] == ['khac'] + ['zone'] * 7
    moi = set(chon('Lệnh mới so với bản 7'))
    n = lambda s, sd: so(tr, '2026-' + s, sd)
    assert {n('07-01 21:36', 1), n('07-02 05:44', -1), n('07-02 06:09', -1)} <= moi and not {n('07-02 05:09', -1), n('07-01 19:55', 1), n('07-02 07:46', 1)} & moi
    assert 500 < len(moi) < 900
    r = R['tr'][n('07-01 21:36', 1) - 1]                                                      # lệnh 742 làm lại: vào 30.228,50, stop-loss 30.212,00 dưới bóng trap
    gia = lambda t: (t - R['off']) / 4
    assert (gia(r[4]), gia(r[14]), gia(r[15])) == (30228.5, 30212.0, 30261.5) and r[1] < R['roll'] and r[12] == 'Thắng' and r[1] - r[0] == 1
    assert r[19][2].startswith('sau bóng trap xa nhất: mép ngoài của bóng ở 30.213,00, stop-loss cách đó 1 điểm (các nến sau nến trap đã chạm qua mức này trước khi vào lệnh)')
    r = R['tr'][n('07-02 06:09', -1) - 1]                                                     # lệnh 762 làm lại: vào ngay tại nến trap
    assert r[5] == ve_v7.iTU and r[12] == 'Thắng' and gia(r[14]) == 30093.75


@need_cache
def test_luu_y_va_khoa(tr):
    R = tr['R']
    assert R['key'] == 'nq-v8-vong1-review' and R['exp'] == 'nhan-xet-lenh-v8-vong1.csv' and R['png'] == 'lenh-v8-vong1' and R['tabcol'] == 'boi_canh' and R['mode'] == 'trap'
    assert R['title'].startswith('Bản 8: một mục Tại zone')
    a = dict(R['all'])
    assert list(a)[0] == 'Lưu ý' and 'đạt 14 / 15 ca kiểm (chưa đạt: lệnh 748)' in a['Lưu ý'] and 'CHƯA có lợi thế nào được kiểm định' in a['Lưu ý']
    assert 'bản 7: 2.162 lệnh, thắng 32,2 %, −0,06R mỗi lệnh; bản 8: 2.374 lệnh, thắng 33,4 %, −0,03R mỗi lệnh (hoà vốn 34,9 %)' in a['Lưu ý']
    assert 'Riêng mục Tại zone của bản 8: 754 lệnh, thắng 35,8 %, +0,05R mỗi lệnh' in a['Lưu ý'] and 'Số đo ba mục được vào' in a
    assert all(t['a'][0][0] == 'Bối cảnh' and t['a'][-1][0] == 'Số đo' for t in R['tabs'])
    assert R['tabs'][0]['a'][-1][1].startswith('754 lệnh · 11,6 lệnh/ngày') and R['tabs'][3]['a'][-1][1].startswith('283 lệnh')
    assert 'không dời ra sau râu nến xác nhận nữa' in dict(R['tabs'][0]['a'])['SL']


@need_cache
def test_trang_da_dung_la_trang_cua_ma_hien_tai(tr):
    """out/xem_lenh_v8.html chứa đúng dữ liệu mà ve_v8.build() vừa dựng."""
    if not os.path.exists(TRANG):
        pytest.skip('chưa dựng out/xem_lenh_v8.html')
    s = open(TRANG, encoding='utf-8').read()
    cu = json.JSONDecoder().raw_decode(s[s.index('const R=') + 8:])[0]
    moi = json.loads(json.dumps(tr['R'], ensure_ascii=False))
    assert set(cu) == set(moi)
    for k in moi:
        assert cu[k] == moi[k], k
    assert "' (nhiều nhất tại '+fp(z[4],off)+')'" in s and '${fp(z[1]*8+4,off)} – ${fp(z[1]*8+11,off)}' in s
