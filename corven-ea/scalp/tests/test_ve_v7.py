# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 7 (ve_v7.py): chữ và cờ của từng lệnh khớp bảng v7.bang_review, nhãn nến của ba loại mới, giá nặng nhất của từng bóng,
dòng stop-loss của lệnh 556 vòng 4, bộ lọc ca kiểm, và trang đã dựng trong out/ đúng là trang của mã hiện tại."""
import json
import os
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc7
import r27_ban7 as r27
import v2
import v7
import ve_v6
import ve_v7
import vung
from trap import data
from test_trap import need_cache as _nc

# trang lấy zone từ vung.ZONE (dung_zone.py), không còn đọc levels_C.pkl
need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
TRANG = os.path.join(ve_v7.HERE, 'out', 'xem_lenh_v7.html')
NS = types.SimpleNamespace


# ================================================================ hàm lẻ, không cần dữ liệu thật
def test_muc_va_bo_loc():
    assert ve_v7.CTX[:3] == list(bc7.VAO7) and set(ve_v7.CTX) == set(bc7.NHOM7) and len(ve_v7.MUC) == 6
    assert all(t.startswith('Không vào') == (k not in bc7.VAO7) for k, t, _ in ve_v7.MUC)
    assert len(ve_v7.FILTERS) == len(set(ve_v7.FILTERS)) == 23                                # cờ gói trong một số 32 bit của trình duyệt
    assert len(ve_v7.K7) == len(ve_v7.KL7) == 10 and ve_v7.K7[:7] == list(v2.NAMES) and ve_v7.KL7[:7] == list(v2.KEY_LABEL)
    assert (ve_v7.iRT, ve_v7.iTU, ve_v7.iRT0) == (7, 8, 9) and ve_v7.K7[7] == v7.TEN_RT and ve_v7.KL7[7:] == ['Nến chạm zone', 'Nến trap + xác nhận', 'Chạm zone + xác nhận']


def test_gia_nang_nhat():
    """Hàng r phủ tick 8r + 4 .. 8r + 11. Nến 1 (A = 1 → nến 0 của trang): hàng 12 có tick 100 .. 107."""
    D = NS(lv_ptr=np.array([0, 2, 8, 9]), lv_tick=np.array([90, 99, 99, 100, 103, 107, 108, 116, 101]),
           lv_ask=np.array([1., 1, 50, 5, 9, 9, 70, 3, 4]), lv_bid=np.array([1., 1, 60, 8, 2, 1, 90, 6, 7]))
    f = lambda *dd: ve_v7.gia_nang_nhat(D, 1, [list(d) for d in dd]).tolist()
    assert f((0, 12, 1, 23)) == [103]                       # Ask 5, 9, 9 → lớn nhất 9, bằng nhau lấy giá thấp hơn; tick 99 và 108 thuộc hàng khác
    assert f((0, 12, -1, 11)) == [100]                      # Bid 8, 2, 1
    assert f((0, 11, 1, 50), (0, 13, -1, 90), (0, 14, 1, 3), (1, 12, -1, 7)) == [99, 108, 116, 101]
    for sai in ((0, 12, 1, 24), (0, 15, 1, 0), (1, 13, 1, 1)):                              # giá trị không khớp / hàng không có giao dịch
        with pytest.raises(AssertionError):
            f(sai)


def test_chu_zone7():
    w = lambda **k: NS(**dict(dict(zv_id=3, zv_den=1, zv_rt=False, zv_vt='trong', zv_dist=0.0, side=1, zv_dc=True, zv_ok=True), **k))
    f = lambda **k: ve_v7.chu_zone7(w(**k), 'Z')
    assert f(zv_id=-1) == 'không ghé zone nào'
    assert f() == 'Z (giá tới từ trên; nến xác nhận đóng trong zone) → lệnh buy = đảo chiều'
    assert f(zv_den=-1, zv_rt=True, zv_vt='qua', zv_dist=7.75, zv_dc=False) == ('Z (giá tới từ dưới; lần quay lại đầu tiên sau khi zone bị phá; nến xác nhận đóng đã xuyên qua zone '
                                                                             '7,75 điểm) → lệnh buy = đi tiếp qua zone, không vào')
    assert f(zv_vt='truoc', zv_dist=17.5, side=-1, zv_den=-1, zv_ok=False) == ('Z (giá tới từ dưới; nến xác nhận đóng cách zone 17,5 điểm, còn ở phía giá tới) → lệnh sell = đảo chiều'
                                                                             ' — zone xa hơn stop-loss, không tính là bối cảnh zone')


def test_sl_text7():
    """Nến 0 trước chỗ nối hợp đồng (giá trên trang = giá dữ liệu − 294), nến 1 và 2 sau chỗ nối."""
    D = NS(meta=dict(ROLL_OFFSET='294.0', roll_time_utc='2026-09-14 22:00:00'), t=np.array([0, 2 * 10 ** 9, 2 * 10 ** 9 + 60]))
    P = dict(h=np.array([30390., 110., 110.]), l=np.array([30370., 90., 90.]))
    w = lambda **k: NS(**dict(dict(side=-1, i_sig=1, i_fill=2, sl_src='t', sl=108.75, und=0, fill=100., slw=108.75), **k))
    f = lambda **k: ve_v7.sl_text7(D, P, w(**k))
    assert f() == 'sau bóng trap xa nhất: mép ngoài của bóng ở 107,75, stop-loss cách đó 1 điểm'
    assert f(slw=111.) == 'sau bóng trap xa nhất: mép ngoài của bóng ở 107,75, stop-loss cách đó 1 điểm — đặt qua râu thì cách 11 điểm'
    assert f(side=1, sl=91.25, slw=91.25) == 'sau bóng trap xa nhất: mép ngoài của bóng ở 92,25, stop-loss cách đó 1 điểm'
    assert f(i_sig=0, i_fill=0, sl=30389.75, slw=30389.75) == 'sau bóng trap xa nhất: mép ngoài của bóng ở 30.094,75, stop-loss cách đó 1 điểm'      # lệnh 556 vòng 4
    assert f(sl=111., slw=111., und=1) == 'ngay sau râu nến xác nhận (nến trap đã bị thò râu qua)' and f(sl=111., slw=111.) == 'ngay sau râu nến xác nhận'
    assert f(sl_src='r', sl=111., slw=111.) == 'qua râu xa nhất của các nến từ lúc chạm zone tới nến xác nhận'
    assert f(sl_src='w', sl=111., slw=111.) == 'qua râu xa nhất của cụm nến setup' and f(sl_src='z', sl=105., slw=105.) == 'ngay sau mép chuỗi mất cân bằng'


def test_nen_cham():
    P = dict(h=np.array([120., 115., 111., 109.5, 113.]), l=np.array([116., 112., 110.5, 108., 109.]))
    Z = pd.DataFrame(dict(lo=[100., 100.], hi=[110., 112.]), index=[7, 9])
    f = lambda z, a, j: ve_v7.nen_cham(P, Z, NS(rtz_zone=z, i_k0=a, i_sig=j))
    assert f(7, 1, 4) == 3 and f(9, 1, 4) == 1 and f(7, 4, 4) == 4 and f(7, 0, 2) == 2       # không nến nào chạm thì lấy nến xác nhận


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def tr():
    D = data.load('NQ')
    out, T = ve_v7.build(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m)
    G = ve_v6.nguon(D)
    P = v7.prep(D)
    return dict(D=D, R=out, T=T, P=P, G=G, X=v7.bang_review(D, P, m, G)[1].reset_index(drop=True), A=int(im[0]), N=int(im[-1]) + 1)


def so(tr, s, sd):
    """Số thứ tự trên trang của lệnh có nến xác nhận s (giờ VN) và phía sd."""
    X = tr['X']
    x = np.flatnonzero((X.i_sig.values == r27.nen(tr['D'], s)) & (X.side.values == sd))
    assert len(x) == 1, s
    return int(x[0]) + 1


@need_cache
def test_boi_canh_khop(tr):
    """Mục, dòng chữ và cờ của từng lệnh khớp với đúng bảng của v7.bang_review."""
    R, T, X = tr['R'], tr['T'], tr['X']
    assert (X.i_sig.values == T.i_sig.values).all() and (X.side.values == T.side.values).all() and len(R['tr']) == len(X) > 4000
    assert [t['t'] for t in R['tabs']] == [m[1] for m in ve_v7.MUC] and R['K'] == ve_v7.K7 and R['KL'] == ve_v7.KL7
    bit = {t: b for b, t in R['fo']}
    co = lambda r, t: bool(r[17] & bit[t])
    for r, w in zip(R['tr'], X.itertuples()):
        tai = w.zv_id >= 0
        assert ve_v7.CTX[r[20]] == w.nhom and r[3] == w.side and r[18] == w.ten
        s = [R['w'][k] for k in r[21]]
        assert s[0].startswith(bc7.TEN7[w.nhom]) and ('(không vào)' in s[0]) == (w.nhom not in bc7.VAO7) and (f'(hồi {w.ct_hoi}, sau {w.ct_pha})' in s[0]) == (w.nhom == 'thuan_ct')
        assert (' · bản 6 xếp: ' + bc.TEN3[w.nhom6] in s[0]) == (w.nhom6 != w.nhom) == co(r, 'Bản 6 xếp bối cảnh khác')
        assert s[1].startswith({1: 'uptrend', -1: 'downtrend', 0: 'chưa rõ'}[w.tr]) and ('đang trong range' in s[2]) == w.in_rg
        assert (r[22] >= 0) == tai == (s[3] != 'không ghé zone nào')
        assert ('= đảo chiều' in s[3]) == bool(w.zv_dc) and ('đi tiếp qua zone, không vào' in s[3]) == (tai and not w.zv_dc) == (w.nhom == 'zone_tiep')
        assert ('không tính là bối cảnh zone' in s[3]) == (bool(w.zv_dc) and not w.zv_ok) and (w.nhom == 'zone') == bool(w.zv_ok)
        assert ('giá tới từ trên' in s[3]) == (tai and w.zv_den > 0) and ('giá tới từ dưới' in s[3]) == (tai and w.zv_den < 0)
        assert ('lần quay lại đầu tiên sau khi zone bị phá' in s[3]) == (tai and bool(w.zv_rt)) == co(r, 'Zone: lần quay lại đầu tiên sau khi bị phá')
        assert [co(r, 'Zone: ' + t) for t in ('giá đóng trong zone', 'giá đóng đã xuyên qua zone', 'giá đóng còn ở phía giá tới')] == [w.zv_vt == k for k in ('trong', 'qua', 'truoc')]
        assert ('đóng trong zone' in s[3], 'đã xuyên qua zone' in s[3], 'còn ở phía giá tới' in s[3]) == tuple(w.zv_vt == k for k in ('trong', 'qua', 'truoc'))
        assert s[4] == {1: 'thuận', -1: 'ngược', 0: 'chưa rõ'}[w.big]
        assert [co(r, t) for t in ve_v7.FILTERS[:7]] == [bool(w.is_trap), bool(w.is_div1 or w.is_div2 or w.kem_div), bool(w.is_exh or w.kem_exh), bool(w.is_abs or w.kem_abs),
                                                         bool(w.is_stk), bool(w.is_rtz), bool(w.tu_xn)]
        assert [co(r, t) for t in ve_v7.FILTERS[15:19]] == [w.big > 0, w.big < 0, bool(w.brk_fail), w.hop7 >= 2]
        assert [co(r, t) for t in ve_v7.FILTERS[19:]] == [w.nhom == 'thuan_ct' and x for x in (w.ct_hoi == 'nông', w.ct_hoi == 'sâu', w.ct_pha == 'CHoCH', w.ct_pha == 'BOS')]
        if tai:
            z = R['z'][r[22]]
            assert z[2:4] == [round(w.zv_lo * 4), round(w.zv_hi * 4)] and z[0] <= r[0] <= z[1] and s[3].startswith(z[4] + ' (')
        assert (len(r) == 24) == bool(w.dong_som) == r[12].startswith('Đóng trước')
    n = np.bincount([r[20] for r in R['tr']], minlength=6)
    assert n.tolist() == [(X.nhom == k).sum() for k in ve_v7.CTX] and n.min() > 30


@need_cache
def test_chi_so_nen_va_nhan_nen(tr):
    """Mọi chỉ số nến nằm trong trang; nhãn nến của ba loại mới đúng nến."""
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
            assert not any(P['h'][t] >= z.lo and P['l'][t] <= z.hi for t in range(w.i_k0, key)) and 'zone bị phá' in r[19][0] and 'không cần bóng' in r[19][0]
            assert r[19][2] == 'qua râu xa nhất của các nến từ lúc chạm zone tới nến xác nhận'
        elif r[5] == ve_v7.iTU:
            assert w.tu_xn and key == w.i_sig and 'nến trap tự đóng mạnh' in r[19][0]
        else:
            assert r[5] < 7 and (not w.tu_xn or r[5] != v2.KINDS.index('TRAPB'))
        if w.is_rtz:
            assert f'zone bị phá {"lên" if w.side > 0 else "xuống"} rồi giá quay lại test' in r[19][0]
    assert dem[ve_v7.iRT] > 100 and dem[ve_v7.iTU] > 100 and dem[ve_v7.iRT0] > 0 and dem[v2.KINDS.index('TRAPB')] > 2000


@need_cache
def test_bong_co_gia_nang_nhat(tr):
    """Phần tử thứ năm của mỗi bóng: nằm trong hàng 8 tick của bóng và đúng là giá có khối lượng bên nổ lớn nhất của hàng (soi lại 400 bóng)."""
    D, R, A = tr['D'], tr['R'], tr['A']
    d = np.array(R['dots'])
    assert d.shape[1] == 5 and len(d) > 30000 and ((d[:, 4] >= d[:, 1] * 8 + 4) & (d[:, 4] <= d[:, 1] * 8 + 11)).all()
    for i, r, sd, val, top in d[np.random.default_rng(5).choice(len(d), 400, replace=False)]:
        a, b = D.lv_ptr[i + A], D.lv_ptr[i + A + 1]
        t, v = D.lv_tick[a:b].astype(int), (D.lv_ask if sd > 0 else D.lv_bid)[a:b].astype(float)
        k = (t >= 8 * r + 4) & (t <= 8 * r + 11)
        assert v[k].sum() == val and v[t == top][0] == v[k].max() and not (v[k & (t < top)] == v[k].max()).any()


@need_cache
def test_lenh_556_vong_4_stop_loss_ghi_ro_mep_bong(tr):
    """Nhận xét lệnh 556 vòng 4: "bóng ở 30093 thì SL ở 30094 hoặc 30095, sao lại 30095,75". Hàng của bóng là 30.093,00 – 30.094,75, khối lượng nằm
    nhiều nhất ở 30.094,75; stop-loss = mép ngoài của hàng + 1 điểm. Trang phải ghi đủ các số đó."""
    R, A, X = tr['R'], tr['A'], tr['X']
    n = so(tr, '2026-07-02 05:09', -1)
    r, w, off = R['tr'][n - 1], X.iloc[n - 1], R['off']
    gia = lambda t: (t - off) / 4
    assert r[19][2].startswith('sau bóng trap xa nhất: mép ngoài của bóng ở 30.094,75, stop-loss cách đó 1 điểm') and gia(r[14]) == 30095.75 and r[1] < R['roll']
    b = [z for z in R['dots'] if z[0] == w.k_TRAPB - A and z[2] > 0]
    assert [(gia(z[1] * 8 + 4), gia(z[1] * 8 + 11), gia(z[4])) for z in b] == [(30093.0, 30094.75, 30094.75)]


@need_cache
def test_bo_loc_ca_kiem(tr):
    """Hai bộ lọc ca kiểm: đúng 8 lệnh bỏ lỡ của vòng 4; 25 lệnh bản 6 được nhắc trong nhận xét (23 còn nguyên, 2 nay xác nhận sớm hơn)."""
    R = tr['R']
    bit = {t: b for b, t in R['fo']}
    chon = lambda t: [i + 1 for i, r in enumerate(R['tr']) if r[17] & bit[t]]
    bo_lo = [so(tr, s, sd) for s, sd, *_ in r27.BO_LO]
    assert chon('Lệnh bỏ lỡ người học chỉ ra ở vòng 4') == sorted(bo_lo) and len(bo_lo) == 8
    assert [ve_v7.CTX[R['tr'][n - 1][20]] for n in bo_lo] == [c for *_, c, _ in r27.BO_LO]
    cu = chon('Lệnh được nhắc trong nhận xét vòng 4')
    assert len(cu) == len(r27.DA_CHAM) == 25 and so(tr, '2026-06-18 14:06', -1) in cu and so(tr, '2026-07-02 06:11', -1) in cu
    moi = set(chon('Lệnh mới so với bản 6'))
    assert set(bo_lo) <= moi and len(set(cu) & moi) == 2 and 1500 < len(moi) < 2000


@need_cache
def test_luu_y_va_khoa(tr):
    R = tr['R']
    assert R['key'] == 'nq-v7-vong1-review' and R['exp'] == 'nhan-xet-lenh-v7-vong1.csv' and R['tabcol'] == 'boi_canh' and R['mode'] == 'trap'
    a = dict(R['all'])
    assert list(a)[0] == 'Lưu ý' and 'KHÔNG tốt hơn' in a['Lưu ý'] and 'có 8 / 8 lệnh bỏ lỡ' in a['Lưu ý'] and 'tái hiện 28 / 29 lần chấm hướng' in a['Lưu ý']
    assert 'Chưa có lợi thế nào được kiểm định' in a['Lưu ý'] and 'bản 6: 1.489 lệnh' in a['Lưu ý'] and 'Số đo ba mục được vào' in a
    assert all(t['a'][0][0] == 'Bối cảnh' and t['a'][-1][0] == 'Số đo' for t in R['tabs'])


@need_cache
def test_trang_da_dung_la_trang_cua_ma_hien_tai(tr):
    """out/xem_lenh_v7.html chứa đúng dữ liệu mà ve_v7.build() vừa dựng, và khuôn ghi được khoảng giá của hàng bóng."""
    if not os.path.exists(TRANG):
        pytest.skip('chưa dựng out/xem_lenh_v7.html')
    s = open(TRANG, encoding='utf-8').read()
    cu = json.JSONDecoder().raw_decode(s[s.index('const R=') + 8:])[0]
    moi = json.loads(json.dumps(tr['R'], ensure_ascii=False))
    assert set(cu) == set(moi)
    for k in moi:
        assert cu[k] == moi[k], k
    assert "' (nhiều nhất tại '+fp(z[4],off)+')'" in s and '${fp(z[1]*8+4,off)} – ${fp(z[1]*8+11,off)}' in s
