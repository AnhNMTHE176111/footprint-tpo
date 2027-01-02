# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 9 (ve_v9.py): chỉ MỘT mục Tại zone, chỉ lệnh đảo chiều, không còn lệnh nào khác trên trang; chữ và cờ của từng lệnh khớp bảng
v9.bang_review; bộ lọc nhận xét cũ; và trang đã dựng trong out/ đúng là trang của mã hiện tại."""
import json
import os
import types

import numpy as np
import pandas as pd
import pytest

import bc8
import bc9
import r27_ban7 as r27
import r29_ban9 as r29
import v8
import v9
import ve_v6
import ve_v7
import ve_v8
import ve_v9
import vung
from trap import data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
TRANG = os.path.join(ve_v9.HERE, 'out', 'xem_lenh_v9.html')
NS = types.SimpleNamespace


# ================================================================ hàm lẻ, không cần dữ liệu thật
def test_muc_va_bo_loc():
    """Chỉ một mục, tên "Tại zone"; mô tả nói rõ chỉ lệnh ngược hướng giá đã đi tới và ba loại đã tắt; không còn bộ lọc nào của lệnh ngoài zone."""
    assert ve_v9.CTX == list(bc9.VAO9) == ['zone'] and len(ve_v9.MUC) == 1 and ve_v9.MUC[0][1] == 'Tại zone'
    mo_ta = ve_v9.MUC[0][2]
    assert 'ngược hướng giá đã đi tới zone' in mo_ta and 'giá tới từ trên thì chỉ buy, tới từ dưới thì chỉ sell' in mo_ta and '3 nến liên tiếp' in mo_ta
    assert all(t in mo_ta for t in ('tín hiệu cùng hướng giá đã đi tới zone', 'zone đã thành vùng giá trị', 'mọi tín hiệu không ở zone'))
    F = ve_v9.FILTERS
    assert len(F) == len(set(F)) == 18 <= 30 and F[:7] == ve_v8.FILTERS[:7]
    assert F[7:9] == ['Lệnh đã có nhận xét ở các vòng trước', 'Trang bản 8 không xếp ở mục Tại zone'] and F[14] == 'Zone: đã bị xuyên qua từ 4 lần'
    assert not any(t in ' '.join(F) for t in ('cùng hướng', 'Thuận cấu trúc:', 'Phá range', 'Từ hai bối cảnh'))
    assert ve_v9.SL_INFO is ve_v8.SL_INFO and ve_v9.WL == ve_v6.WL


def test_chu_zone9():
    w = lambda **k: NS(**dict(dict(zv_den=1, zv_rt=False, zv_vt='trong', zv_dist=0.0, side=1, zv_qua=0), **k))
    f = lambda **k: ve_v9.chu_zone9(w(**k), 'Z')
    assert f() == 'Z (giá tới từ trên; nến xác nhận đóng trong zone; giá đóng cửa chưa xuyên qua zone lần nào) → lệnh buy đảo chiều, ngược hướng giá đã đi tới'
    assert f(zv_den=-1, side=-1, zv_rt=True, zv_vt='qua', zv_dist=7.75, zv_qua=3) == (
        'Z (giá tới từ dưới; lần quay lại đầu tiên sau khi zone bị phá; nến xác nhận đóng đã xuyên qua zone 7,75 điểm; giá đóng cửa đã xuyên qua zone 3 lần) '
        '→ lệnh sell đảo chiều, ngược hướng giá đã đi tới')
    assert f(zv_vt='truoc', zv_dist=17.5, zv_qua=5).startswith('Z (giá tới từ trên; nến xác nhận đóng cách zone 17,5 điểm, còn ở phía giá tới; giá đóng cửa đã xuyên qua zone 5 lần)')
    assert 'cùng hướng' not in f() + f(zv_den=-1, side=-1) and 'không vào' not in f()


def test_chu_lenh_bang_rong():
    """ve_v8.chu_lenh (phần dùng chung với trang bản 8) chạy được trên bảng không có lệnh nào."""
    T = pd.DataFrame(dict(i_sig=np.zeros(0, np.int64), k0_TRAPB=np.zeros(0, np.int64), side=np.zeros(0, np.int64), sl=np.zeros(0), sl_src=np.zeros(0, object), is_trap=np.zeros(0, bool)))
    out, ev, cham = ve_v8.chu_lenh(None, dict(l=np.zeros(3), h=np.zeros(3)), T, 0, None)
    assert out == [] and ev.shape == (0, 6) and cham.tolist() == []
    with pytest.raises(AssertionError):
        ve_v8.chu_lenh(None, None, pd.DataFrame(dict(i_sig=[5, 3])), 0, None)               # bảng phải sắp theo i_sig


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def tr():
    D = data.load('NQ')
    out, T = ve_v9.build(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m)
    G = ve_v6.nguon(D)
    P = v8.prep(D)
    S, A = v9.bang_tin_hieu(D, P, m, G)
    return dict(D=D, R=out, T=T, P=P, G=G, A=A, X=v9.loc9(A), T8=v8.bang_review(D, P, m, G)[1].reset_index(drop=True), A0=int(im[0]), N=int(im[-1]) + 1)


@need_cache
def test_chi_mot_muc_chi_lenh_dao_chieu(tr):
    """Mọi lệnh trên trang đều ở mục Tại zone, đều là lệnh đảo chiều tại zone còn hiệu lực; dòng chữ và cờ khớp đúng bảng của v9.bang_review."""
    R, T, X = tr['R'], tr['T'], tr['X']
    pd.testing.assert_frame_equal(T, X)
    assert len(R['tr']) == len(X) == 479 and [t['t'] for t in R['tabs']] == ['Tại zone'] and R['K'] == ve_v7.K7 and R['KL'] == ve_v7.KL7 and [t for _, t in R['fo']] == ve_v9.FILTERS
    bit = {t: b for b, t in R['fo']}
    co = lambda r, t: bool(r[17] & bit[t])
    F = ve_v9.FILTERS
    for r, w in zip(R['tr'], X.itertuples()):
        assert r[20] == 0 and w.nhom == 'zone' and r[3] == w.side == w.zv_den and r[18] == w.ten and r[0] == w.i_sig - tr['A0']
        s = [R['w'][k] for k in r[21]]
        assert s[0] == 'Tại zone' and s[1].startswith({1: 'uptrend', -1: 'downtrend', 0: 'chưa rõ'}[w.tr]) and ('đang trong range' in s[2]) == w.in_rg
        assert s[3].endswith(f'→ lệnh {"buy" if w.side > 0 else "sell"} đảo chiều, ngược hướng giá đã đi tới') and 'cùng hướng' not in s[3] and 'vùng giá trị' not in s[3]
        assert ('giá tới từ trên' in s[3]) == (w.side > 0) and ('giá tới từ dưới' in s[3]) == (w.side < 0)      # từ trên thì buy, từ dưới thì sell
        assert (f'giá đóng cửa đã xuyên qua zone {w.zv_qua} lần)' in s[3]) == (w.zv_qua > 0) == (not co(r, F[13])) and ('chưa xuyên qua zone lần nào)' in s[3]) == (w.zv_qua == 0)
        assert ('lần quay lại đầu tiên sau khi zone bị phá' in s[3]) == bool(w.zv_rt) == co(r, F[9]) and co(r, F[14]) == (w.zv_qua >= bc8.N_QUA)
        assert [co(r, t) for t in F[10:13]] == [w.zv_vt == k for k in ('trong', 'qua', 'truoc')]
        assert ('đóng trong zone' in s[3], 'nến xác nhận đóng đã xuyên qua zone' in s[3], 'còn ở phía giá tới' in s[3]) == tuple(w.zv_vt == k for k in ('trong', 'qua', 'truoc'))
        assert s[4] == {1: 'thuận', -1: 'ngược', 0: 'chưa rõ'}[w.big] and [co(r, t) for t in F[16:]] == [w.big > 0, w.big < 0]
        assert [co(r, t) for t in F[:7]] == [bool(w.is_trap), bool(w.is_div1 or w.is_div2 or w.kem_div), bool(w.is_exh or w.kem_exh), bool(w.is_abs or w.kem_abs),
                                             bool(w.is_stk), bool(w.is_rtz), bool(w.tu_xn)]
        z = R['z'][r[22]]
        assert z[2:4] == [round(w.zv_lo * 4), round(w.zv_hi * 4)] and z[0] <= r[0] <= z[1] and s[3].startswith(z[4] + ' (')
        assert (len(r) == 24) == bool(w.dong_som) == r[12].startswith('Đóng trước')
        assert r[0] < r[1] <= r[2] < R['n'] and r[15] - r[4] == -2 * (r[14] - r[4]) and (r[4] - r[14]) * w.side > 0      # đích = 2 lần stop-loss, stop-loss đúng phía
    assert R['n'] == tr['N'] - tr['A0'] and not any('đi tiếp' in t or 'cùng hướng' in t or 'không vào' in t.lower() for t in R['w'] + [t['t'] for t in R['tabs']])


@need_cache
def test_khong_con_lenh_nao_khac_tren_trang(tr):
    """Tín hiệu ngoài zone, tín hiệu cùng hướng giá tới và tín hiệu tại zone đã thành vùng giá trị không có trên trang (kể cả làm dấu "lệnh khác");
    lệnh 699 của trang bản 8 đã mất, lệnh buy 698 đứng liền trước nó là lệnh số 1."""
    R, D, A, A0 = tr['R'], tr['D'], tr['A'], tr['A0']
    tren = {(r[0] + A0, r[3]) for r in R['tr']}
    for g in ('zone_sai', 'zone_gt', 'ngoai'):
        x = A[A.nhom == g]
        assert len(x) > 300 and not tren & set(zip(x.i_sig.values.tolist(), x.side.values.tolist()))
    assert len(tren) == 479 and R['ot'] == 1                                                  # dấu "lệnh khác" trên chart lấy từ chính danh sách này
    n = lambda s: r27.nen(D, '2026-' + s)
    assert (n('06-30 20:26'), -1) not in tren and (n('06-30 19:30'), -1) not in tren and (n('07-01 22:06'), -1) not in tren
    r = R['tr'][0]
    assert (r[0] + A0, r[3], r[18]) == (n('06-30 20:25'), 1, 'Hấp thụ') and r[1] - r[0] == 1
    gia = lambda t: (t - R['off']) / 4
    assert (gia(r[4]), gia(r[14])) == (30025.0, 29996.0) and r[1] < R['roll']


@need_cache
def test_bo_loc_nhan_xet_va_lenh_moi_tai_zone(tr):
    """Bộ lọc "đã có nhận xét": đúng 25 lệnh ứng với bảng đối chiếu; bộ lọc "trang bản 8 không xếp ở mục Tại zone": đúng các lệnh mà bản 8 xếp ngoài
    zone hoặc ở mục zone đã thành vùng giá trị."""
    R, D, T, T8 = tr['R'], tr['D'], tr['T'], tr['T8']
    bit = {t: b for b, t in R['fo']}
    chon = lambda t: [i for i, r in enumerate(R['tr']) if r[17] & bit[t]]
    dc = r29.xet(D, T)
    assert chon('Lệnh đã có nhận xét ở các vòng trước') == sorted({x for _, x in dc if x >= 0}) and len(chon('Lệnh đã có nhận xét ở các vòng trước')) == 25
    z8 = set(zip(T8.i_sig.values[T8.nhom.values == 'zone'].tolist(), T8.side.values[T8.nhom.values == 'zone'].tolist()))
    moi = [i for i, k in enumerate(zip(T.i_sig.values.tolist(), T.side.values.tolist())) if k not in z8]
    assert chon('Trang bản 8 không xếp ở mục Tại zone') == moi and len(moi) == 40
    cham = chon('SL đã bị chạm qua trước khi vào lệnh')
    assert cham == np.flatnonzero(ve_v8.sl_cham(tr['P'], T)).tolist() and len(cham) > 50


@need_cache
def test_luu_y_va_khoa(tr):
    R = tr['R']
    assert R['key'] == 'nq-v9-vong1-review' and R['exp'] == 'nhan-xet-lenh-v9-vong1.csv' and R['png'] == 'lenh-v9-vong1' and R['tabcol'] == 'boi_canh' and R['mode'] == 'trap'
    assert R['title'] == 'Bản 9: chỉ lệnh tại zone, chỉ đánh đảo chiều — NQ, giai đoạn học'
    a = dict(R['all'])
    assert list(a) == ['Lưu ý', 'SL', 'Giờ tin', 'Số đo']
    assert 'đạt 38 / 41 (chưa đạt: lệnh 561 bản 6, lệnh 744 bản 7, lệnh 748 bản 7)' in a['Lưu ý'] and 'CHƯA có lợi thế nào được kiểm định' in a['Lưu ý']
    assert 'Số đo: 479 lệnh (7,4 lệnh/ngày), thắng 37,0 % (hoà vốn 35,0 %), +0,07R mỗi lệnh' in a['Lưu ý'] and 'tín hiệu ngoài zone đã tắt' in a['Lưu ý']
    t = R['tabs'][0]['a']
    assert [x[0] for x in t] == ['Bối cảnh', 'SL', 'Giờ tin', 'Số đo'] and t[0][1] == ve_v9.MUC[0][2] and t[3][1].startswith('479 lệnh · 7,4 lệnh/ngày') and t[3] == R['all'][3]
    assert not any(k in json.dumps(R['all'] + t, ensure_ascii=False) for k in ('ba mục được vào', 'Số đo mọi tín hiệu', 'Thuận cấu trúc'))


@need_cache
def test_trang_da_dung_la_trang_cua_ma_hien_tai(tr):
    """out/xem_lenh_v9.html chứa đúng dữ liệu mà ve_v9.build() vừa dựng."""
    if not os.path.exists(TRANG):
        pytest.skip('chưa dựng out/xem_lenh_v9.html')
    s = open(TRANG, encoding='utf-8').read()
    cu = json.JSONDecoder().raw_decode(s[s.index('const R=') + 8:])[0]
    moi = json.loads(json.dumps(tr['R'], ensure_ascii=False))
    assert set(cu) == set(moi)
    for k in moi:
        assert cu[k] == moi[k], k
