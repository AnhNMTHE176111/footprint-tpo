# -*- coding: utf-8 -*-
"""Test r26_bong_ngoai_zone.py: giải mã trang review, bóng chạm thân, luật lọc; trên trang thật: số đọc lại phải khớp dòng "Số đo" của chính trang đó."""
import os
import re

import numpy as np
import pandas as pd
import pytest

import r26_bong_ngoai_zone as r26

co_trang = pytest.mark.skipif(not os.path.exists(r26.TRANG), reason='chưa có out/xem_lenh_v6.html')


def test_nen():
    o, h, l, c = r26.nen(dict(c=[100, 5, -3], o=[98, 1, 2], h=[4, 0, 1], l=[2, 3, 0]))
    assert c.tolist() == [100, 105, 102] and o.tolist() == [98, 101, 107]          # o = mở − đóng nến trước (nến đầu: đóng trước = 0)
    assert h.tolist() == [104, 105, 108] and l.tolist() == [96, 98, 102]


def test_bong_cham_than_tung_ca():
    o, c = np.array([100, 99, 120, 100, 100]), np.array([120, 120, 100, 100, 120])
    f = lambda dots=(), big=(): [x.tolist() for x in r26.bong_cham_than(o, c, list(dots), list(big))]
    khong = [False] * 5
    # hàng 11 phủ tick 92 .. 99 (tâm 95,5): dưới thân nến 0 (đáy thân 100), chạm ĐÚNG mép thân nến 1 (đáy thân 99)
    assert f([[0, 11, 1, 30]]) == [khong, khong]
    assert f([[1, 11, 1, 30]]) == [[False, True, False, False, False], khong]
    assert f([[0, 12, 1, 30]]) == [[True, False, False, False, False], khong]        # hàng 12 phủ 100 .. 107: trong thân
    assert f([[0, 14, -1, 30]]) == [khong, [True, False, False, False, False]]       # hàng 14 phủ 116 .. 123: giao thân, phía sell
    assert f([[0, 15, 1, 30]]) == [khong, khong]                                     # hàng 15 phủ 124 .. 131: trọn trong râu trên
    assert f([[2, 13, 1, 30]]) == [[False, False, True, False, False], khong]        # nến đỏ: thân vẫn là 100 .. 120
    assert f([[3, 12, -1, 30]]) == [khong, [False, False, False, True, False]]       # doji: thân là một giá, hàng phủ giá đó vẫn tính
    # lệnh lớn: giá trong thân kể cả mép; lệch một tick thì không
    assert f(big=[[4, 120, 1, 50, 10]]) == [[False, False, False, False, True], khong]
    assert f(big=[[4, 121, 1, 50, 10]]) == [khong, khong]
    assert f(big=[[4, 100, -1, 50, 10]]) == [khong, [False, False, False, False, True]]
    assert f() == [khong, khong]


def test_bong_cham_than_khop_v6():
    """Đối chiếu với v6._body_dots (giá theo điểm, con trỏ theo nến) trên bóng ngẫu nhiên."""
    pytest.importorskip('numba')
    import trap
    import v6
    assert r26.HALF == trap.HALF * 4 and r26.COST == trap.COST and r26.RR == v6.v2.RR
    assert (r26.W_DOT, r26.W_STK) == (v6.v2.WIN_NAMES['w_dot'], v6.v2.WIN_NAMES['w_stk'])
    rng = np.random.default_rng(26)
    for _ in range(40):
        n = 60
        o = rng.integers(400, 480, n); c = o + rng.integers(-25, 26, n)
        dots = np.c_[np.sort(rng.integers(0, n, 150)), rng.integers(45, 65, 150), rng.choice([-1, 1], 150), rng.integers(20, 90, 150)]
        big = np.c_[np.sort(rng.integers(0, n, 40)), rng.integers(380, 500, 40), rng.choice([-1, 1], 40), rng.integers(20, 90, 40), np.full(40, 10)]
        ptr = lambda i: np.searchsorted(i, np.arange(n + 1)).astype(np.int64)
        wb, ws = v6._body_dots(o / 4.0, c / 4.0, ptr(dots[:, 0]), (dots[:, 1] * 8 + 7.5) / 4.0, dots[:, 2].astype(np.int64),
                               ptr(big[:, 0]), big[:, 1] / 4.0, big[:, 2].astype(np.int64))
        mb, ms = r26.bong_cham_than(o, c, dots.tolist(), big.tolist())
        assert (wb == mb).all() and (ws == ms).all() and mb.any() and ms.any() and not mb.all()


def trang_gia():
    """Trang 6 nến, 2 phiên, 4 lệnh: buy thắng tại zone; sell thua, zone xa hơn stop-loss; buy hết giờ không zone; sell thắng không bóng trap."""
    c = [400, 8, 8, -8, -8, 4]                                   # đóng: 400 408 416 408 400 404
    o = [-4, 0, 0, 0, 0, 0]                                      # mở = đóng nến trước (nến đầu 396)
    w = ['bc', 'ct', 'rg', 'Hợp lưu (trong zone; giá tới zone từ trên)', 'thuận', 'không ở zone nào', 'Hợp lưu (cách 3 điểm; giá tới zone từ dưới) — zone xa hơn stop-loss — không tính là bối cảnh zone']
    lenh = lambda j, ex, sd, fill, sl, res, flag, thang, muc, z: [j, j + 1, ex, sd, fill, 0, 1, 0, 0, 0, 0, 1.0, '', [], sl, fill + 2 * (fill - sl), res, flag,
                                                                  '', ['', thang, ''], muc, [0, 1, 2, z, 4], -1]
    tr = [lenh(1, 2, 1, 408, 400, 1, 1 | 128, 'chuỗi mất cân bằng, thân dài', 2, 3),
          lenh(2, 3, -1, 416, 424, 2, 1 | 2 | 128, 'râu phía đóng cửa ngắn', 1, 6),
          lenh(3, 5, 1, 408, 392, 4, 1, 'bóng nổ trong thân', 1, 5),
          lenh(4, 5, -1, 400, 408, 1, 4, 'bóng nổ trong thân, chuỗi mất cân bằng', 0, 5)]
    return dict(c=c, o=o, h=[0] * 6, l=[0] * 6, ses=[[0], [3]], dots=[[3, 50, 1, 30], [4, 50, -1, 30], [2, 99, -1, 30]], big=[], tr=tr, w=w)


def test_bang_lenh():
    T = r26.bang_lenh(trang_gia())
    assert T.i_sig.tolist() == [1, 2, 3, 4] and T.side.tolist() == [1, -1, 1, -1] and T.muc.tolist() == [2, 1, 1, 0]
    assert T.trap.tolist() == [True, True, True, False] and T.khac.tolist() == [False, True, False, True]
    assert T.zone.tolist() == [True, False, False, False]                             # lệnh 2 có at_zone nhưng zone xa hơn stop-loss
    assert T.chuoi.tolist() == [True, False, False, True] and T.bong_rv.tolist() == [False, False, True, True]
    assert T.bong.tolist() == [False, False, True, True]                              # hàng 50 phủ tick 404 .. 411: nến 3 (buy), nến 4 (sell); nến 2 không có bóng trong thân
    assert T.cf.tolist() == [True, False, True, True] and T.w.tolist() == [True, False, False, True]
    assert T.s.tolist() == [2.0, 2.0, 4.0, 2.0]
    assert np.allclose(T.R, [(4 - .5) / 2, (-2 - .5) / 2, ((404 - 408) / 4 - .5) / 4, (4 - .5) / 2])       # hết giờ: theo giá đóng nến thoát (404), trừ phí
    assert T.sess.tolist() == [0, 0, 1, 1] and T.nua_dau.tolist() == [True, True, False, False]


def test_giu():
    T = pd.DataFrame(dict(zone=[True, False, False, False], muc=[1, 2, 1, 0], cf=[False, False, True, False], x=[False, False, False, True]))
    assert r26.giu(T).tolist() == [True, False, True, False]                           # theo cờ: lệnh 0 tại zone dù xếp mục khác
    assert r26.giu(T, 'muc').tolist() == [False, True, True, False]
    assert r26.giu(T, 'co', 'x').tolist() == [True, False, False, True]
    with pytest.raises(ValueError):
        r26.giu(T, 'khac')


def test_boot_va_dong():
    T = r26.bang_lenh(trang_gia())
    r = r26.dong(T, 'x', 2)
    assert r['n'] == 4 and r['per_day'] == 2 and r['wr_lo'] == .5 and np.isclose(r['R_lo'], T.R.mean()) and r['nua_dau'].startswith('2: 0.500')
    assert np.isclose(r['hoa_von'], ((1 + .5 / T.s) / 3).mean()) and r['thang_10000'] == round(10000 + 21 * 2 * T.R.mean() * 25)
    assert r26.dong(T[:0], 'x', 2) == dict(nhom='x', n=0) and np.isnan(r26.boot(T[:0])).all()
    lo, hi = r26.boot(T)
    assert T.R.min() <= lo <= hi <= T.R.max()
    assert r26.boot_hieu(T, T, 'R') == (0.0, 0.0)
    a, b = r26.boot_hieu(T[T.w], T[~T.w], 'R')
    assert a > 0 and b > 0                                                             # lệnh thắng trừ lệnh thua luôn dương dù bốc phiên nào


@co_trang
def test_trang_that():
    R = r26.doc_trang(); T = r26.bang_lenh(R)
    assert len(T) == len(R['tr']) and [t['t'] for t in R['tabs'][:3]] == list(r26.MUC)
    so = lambda s: float(s.replace('.', '').replace(',', '.').replace('−', '-'))
    for k, tab in enumerate(R['tabs']):                                               # số đọc lại khớp dòng "Số đo" mà ve_v6.py ghi từ bảng gốc
        x = T[T.muc == k]
        m = re.search(r'^([\d.]+) lệnh · .* · SL trung vị ([\d,]+) điểm · <b>([+−][\d,]+)R mỗi lệnh</b> .* thắng ([\d,]+) %', dict(tab['a'])['Số đo'])
        assert len(x) == so(m[1]) and x.s.median() == so(m[2]) and round(x.R.mean(), 2) == so(m[3]) and round(100 * x.w.mean(), 1) == so(m[4]), tab['t']
    assert T[~T.trap].cf.all()                                                         # lệnh không bóng trap nào cũng đã qua cửa bóng / chuỗi của v6.cf6
    assert T[T.muc == 2].zone.all() and not T[T.muc == 4].zone.any()                   # mục "Tại zone" ⊂ cờ zone; "không có bối cảnh" thì không tại zone
    assert T.res.isin((1, 2, 4)).all() and (T.s >= 2).all() and (T.s < 30).all()
    B = T[T.muc < 3]
    for zone in ('co', 'muc'):
        k = r26.giu(B, zone)
        loai = B[~k]
        assert loai.trap.all() and not loai.cf.any() and (B.muc[k] == 2).sum() == (B.muc == 2).sum() and 0 < len(loai) < len(B)
    assert not B[~r26.giu(B)].zone.any() and (r26.giu(B) | ~r26.giu(B, 'muc')).all()      # theo cờ chỉ loại lệnh ngoài zone; và loại ít hơn theo mục
