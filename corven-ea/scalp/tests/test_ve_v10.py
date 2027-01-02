# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 10 (ve_v10.py): chữ stop-loss ghi đúng giá chấm bóng trap, không còn nhãn "Nến chạm zone", mọi lệnh retest chỉ ra bóng bên thua bị
kẹt, chữ và cờ của từng lệnh khớp bảng v10.bang_review, và trang đã dựng trong out/ đúng là trang của mã hiện tại."""
import json
import os
import re
import types

import numpy as np
import pandas as pd
import pytest

import r27_ban7 as r27
import r31_ban10 as r31
import v10
import ve_v6
import ve_v7
import ve_v9
import ve_v10
import vung
from trap import data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
TRANG = os.path.join(ve_v10.HERE, 'out', 'xem_lenh_v10.html')
NS = types.SimpleNamespace
so_vn = lambda t: float(t.replace('.', '').replace(',', '.'))


def test_muc_bo_loc_va_nhan():
    assert ve_v10.CTX == ['zone'] and len(ve_v10.MUC) == 1 and ve_v10.MUC[0][1] == 'Tại zone'
    mo_ta = ve_v10.MUC[0][2]
    assert all(t in mo_ta for t in ('giá tới từ trên thì chỉ buy, tới từ dưới thì chỉ sell', 'quá 120 nến M1', '3 lệnh thua liên tiếp', 'vùng giá trị', 'momentum', 'mọi tín hiệu không ở zone'))
    assert len(ve_v10.FILTERS) == len(set(ve_v10.FILTERS)) == 21 <= 30
    assert 'chạm zone' not in ' '.join(ve_v10.KL10 + ve_v10.K10 + ve_v10.FILTERS).lower()      # nhãn bị bỏ
    assert ve_v10.KL10[ve_v7.iRT] == 'Bóng bên thua bị kẹt' and ve_v7.KL7[ve_v7.iRT] == 'Nến chạm zone'      # không sửa danh sách của trang cũ
    assert 'giá chấm của bóng trap xa nhất' in ve_v10.SL_INFO and '0,25 điểm (1 tick)' in ve_v10.SL_INFO and '1,6 lần' in ve_v10.SL_INFO
    assert (ve_v10.ten_ket(1), ve_v10.ten_ket(-1)) == ('Bóng sell bị kẹt', 'Bóng buy bị kẹt')


def test_chu_zone10():
    w = lambda **k: NS(**dict(dict(zv_den=1, zv_rt=False, zv_vt='trong', zv_dist=0.0, side=1, zv_qua=0, zv_o=17, zv_thua=0), **k))
    assert ve_v10.chu_zone10(w(), 'Z') == ('Z (giá tới từ trên; nến xác nhận đóng trong zone; giá đóng cửa chưa xuyên qua zone lần nào; giá đã ở zone 17 nến M1) '
                                          '→ lệnh buy đảo chiều, ngược hướng giá đã đi tới')
    assert 'giá đã ở zone 120 nến M1; zone đang có 2 lệnh thua liên tiếp) → lệnh' in ve_v10.chu_zone10(w(zv_o=120, zv_thua=2), 'Z')


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def tr():
    D = data.load('NQ')
    out, T = ve_v10.build(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m)
    return dict(D=D, R=out, T=T, P=v10.prep(D), A0=int(im[0]), N=int(im[-1]) + 1)


@need_cache
def test_chu_va_co_khop_bang(tr):
    R, T = tr['R'], tr['T']
    assert len(R['tr']) == len(T) == 381 and [t['t'] for t in R['tabs']] == ['Tại zone'] and R['K'] == ve_v10.K10 and R['KL'] == ve_v10.KL10
    bit = {t: b for b, t in R['fo']}
    F = ve_v10.FILTERS
    co = lambda r, t: bool(r[17] & bit[t])
    for r, w in zip(R['tr'], T.itertuples()):
        assert r[20] == 0 and r[3] == w.side == w.zv_den and r[18] == w.ten and r[0] == w.i_sig - tr['A0'] and r[1] - r[0] >= 1
        s = [R['w'][k] for k in r[21]]
        assert s[0] == 'Tại zone' and s[3].endswith(f'→ lệnh {"buy" if w.side > 0 else "sell"} đảo chiều, ngược hướng giá đã đi tới')
        assert f'; giá đã ở zone {w.zv_o} nến M1' in s[3] and (f'zone đang có {w.zv_thua} lệnh thua liên tiếp' in s[3]) == (w.zv_thua > 0)
        assert co(r, F[15]) == (w.zv_o >= 60) and co(r, F[16]) == (w.zv_thua >= 2) and co(r, F[17]) == (w.s >= 30) and w.zv_thua <= 2
        assert [co(r, t) for t in F[:7]] == [bool(w.is_trap), bool(w.is_div1 or w.is_div2 or w.kem_div), bool(w.is_exh or w.kem_exh), bool(w.is_abs or w.kem_abs), bool(w.is_stk),
                                             bool(w.is_rtz), bool(w.tu_xn)]
        assert r[15] - r[4] == -2 * (r[14] - r[4]) and (r[4] - r[14]) * w.side > 0 and r[19][1] and r[19][2]
    assert R['n'] == tr['N'] - tr['A0'] and sum(len(r) == 24 for r in R['tr']) == int(T.dong_som.sum())


@need_cache
def test_stop_loss_ghi_dung_gia_cham_tren_chart(tr):
    """Lệnh bóng trap: giá bóng in ở dòng stop-loss là giá của một chấm được vẽ trên chart (phần tử thứ năm của R['dd']) hoặc của một vòng lệnh lớn,
    đúng phía, nằm giữa nến trap và nến xác nhận; stop-loss vẽ trên chart cách giá đó đúng 1 tick."""
    R, T = tr['R'], tr['T']
    dd = next(v for v in R.values() if isinstance(v, list) and len(v) > 5000 and isinstance(v[0], list) and len(v[0]) == 5 and max(abs(x[2]) for x in v[:50]) == 1 and v[0][4] > 1000)
    cham = {}
    for i, _, s, _, g in dd:
        cham.setdefault((i, s), set()).add(g)
    n = lon = 0
    for r, w in zip(R['tr'], T.itertuples()):
        if w.sl_src != 't':
            assert 'bóng trap xa nhất' not in r[19][2]
            continue
        m = re.match(r'ngay (dưới|trên) bóng trap xa nhất: bóng ở ([\d.,]+), stop-loss cách đó 0,25 điểm', r[19][2])
        assert m and (m[1] == 'dưới') == (w.side > 0)
        t = r[14] + w.side                                                    # tick của bóng: ngược lại 1 tick so với stop-loss
        off = R['off'] if r[1] < R['roll'] else 0
        assert so_vn(m[2]) * 4 + off == t
        co = any(t in cham.get((i, -w.side), ()) for i in range(w.k0_TRAPB - tr['A0'], r[0] + 1))
        n += co; lon += not co
    assert n + lon == 307 and n > 290


@need_cache
def test_retest_chi_ra_bong_ben_thua(tr):
    """Không nhãn nào còn chữ "Nến chạm zone"; lệnh chỉ có retest đánh dấu nến có bóng bên thua; lệnh có retest kèm bằng chứng khác cũng có dấu đó (trừ
    khi nến đó đã có nhãn khác)."""
    R, T, D, P = tr['R'], tr['T'], tr['D'], tr['P']
    assert 'Nến chạm zone' not in json.dumps([R['tr'], R['KL'], R['all'], R['tabs']], ensure_ascii=False)
    so = 0
    for r, w in zip(R['tr'], T.itertuples()):
        nhan = {ve_v10.ten_ket(1), ve_v10.ten_ket(-1)}
        if not w.is_rtz:
            assert 'bị kẹt ở' not in r[19][0] and not {m[1] for m in r[13][7]} & nhan
            continue
        so += 1
        ten = ve_v10.ten_ket(w.side)
        assert f'; {ten.lower()} ở {ve_v7.gia_trang(D, int(w.k_thua), w.g_thua)} (nến {r31.r29.gio(D, w.k_thua)})' in r[19][0]
        k = int(w.k_thua) - tr['A0']
        if w.sl_src == 'r':
            assert r[13][2] == k and r[5] == (ve_v7.iRT0 if k == r[0] else ve_v7.iRT)
        else:
            assert [k, ten] in r[13][7] or k in {r[13][2], r[0]} | {m[0] for m in r[13][7]}
        pt = P['dot_ptr']; q = slice(pt[w.k_thua], pt[w.k_thua + 1])
        assert ((P['dot_side'][q] == -w.side) & (P['dot_g'][q] == w.g_thua)).any() and w.side * (P['c'][w.i_sig] - w.g_thua) >= 0
    assert so == int(T.is_rtz.sum()) == 49


@need_cache
def test_bo_loc_lenh_moi_va_nhan_xet(tr):
    R, D, T = tr['R'], tr['D'], tr['T']
    bit = {t: b for b, t in R['fo']}
    chon = lambda t: [i for i, r in enumerate(R['tr']) if r[17] & bit[t]]
    dc = r31.xet(D, T, r31.DOI_CHIEU)
    assert r31.dem(dc) == (63, 64) and chon('Lệnh đã có nhận xét ở các vòng trước') == sorted({x for _, x in dc if x >= 0})
    x9 = json.JSONDecoder().raw_decode((lambda s: s[s.index('const R=') + 8:])(open(os.path.join(ve_v10.HERE, 'out', 'xem_lenh_v9.html'), encoding='utf-8').read()))[0]
    k9 = {(r[0], r[3]) for r in x9['tr']}                                      # lệnh của chính trang bản 9 người học đã nhận xét
    assert len(k9) == 479 and chon('Lệnh mới so với trang bản 9') == [i for i, r in enumerate(R['tr']) if (r[0], r[3]) not in k9]
    n = lambda s: r27.nen(D, '2026-' + s) - tr['A0']
    so = {(r[0], r[3]): i + 1 for i, r in enumerate(R['tr'])}
    assert [so[(n(s), sd)] for s, sd in (('07-01 22:12', 1), ('07-02 12:03', 1), ('07-02 17:40', -1), ('08-17 05:55', -1), ('08-17 07:29', -1), ('08-17 08:10', -1))] == [5, 26, 31, 48, 50, 51]
    assert 'nến xác nhận đóng vào trong thân nến trap (delta −35 so với trung bình 23' in R['tr'][30][19][1]
    assert R['tr'][25][19][1].startswith(('nến xác nhận', 'thân', 'đóng', 'râu', 'bóng', 'chuỗi'))


@need_cache
def test_luu_y_va_khoa(tr):
    R = tr['R']
    assert R['key'] == 'nq-v10-vong1-review' and R['exp'] == 'nhan-xet-lenh-v10-vong1.csv' and R['png'] == 'lenh-v10-vong1' and R['ot'] == 1
    a = dict(R['all'])
    assert list(a) == ['Lưu ý', 'SL', 'Giờ tin', 'Số đo'] and 'đạt 63 / 64 (chưa đạt: lệnh 561 bản 6)' in a['Lưu ý']
    assert 'Số đo: 381 lệnh (5,9 lệnh/ngày), thắng 40,4 % (hoà vốn 35,1 %), +0,17R mỗi lệnh' in a['Lưu ý']
    assert 'Riêng những ngày chưa nhận xét (từ 18/08): 329 lệnh (7,5 lệnh/ngày), thắng 37,4 % (hoà vốn 35,2 %), +0,07R mỗi lệnh' in a['Lưu ý'] and 'CHƯA có lợi thế nào được kiểm định' in a['Lưu ý']


@need_cache
def test_trang_da_dung_la_trang_cua_ma_hien_tai(tr):
    s = open(TRANG, encoding='utf-8').read()
    cu = json.JSONDecoder().raw_decode(s[s.index('const R=') + 8:])[0]
    moi = json.loads(json.dumps(tr['R'], ensure_ascii=False))
    assert set(cu) == set(moi)
    for k in moi:
        assert cu[k] == moi[k], k
