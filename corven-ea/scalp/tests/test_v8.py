# -*- coding: utf-8 -*-
"""Test v8.py (tín hiệu bản 8, SPEC-BAN8.md mục 3): ca dựng tay cho từng thay đổi trong tám thay đổi, đối chiếu bản Python thuần viết theo lời đặc
tả, lật gương, cắt cụt (nến ngẫu nhiên + dữ liệu thật giai đoạn học), bộ công tắc CU7 ra đúng bản 7, và 15 ca kiểm lấy từ nhận xét của người học
trên trang bản 7. Không test nào chấm lệnh trên dữ liệu thật; dữ liệu thật chỉ xét lệnh của giai đoạn học (DEV)."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc7
import bc8
import r27_ban7 as r27
import r28_ban8 as r28
import v2
import v5
import v6
import v7
import v8
from trap import BUF, HALF, data
from test_trap import Bars, flags, side, need_cache, conf_ref, _dev_end, SEEDS
from test_v5 import I, F, NAN, rnd, rnd_dots, P_of
from test_bc7 import zone_tab
from test_v7 import PHA, B4, STR, LO, HI, rnd_b, ref_rtz, _cat

T3 = 1 / 3


# ================================================================ win_nen, cf8: phần "bên thắng" của riêng nến j và cửa delta
def P_nen(rows, **kw):
    """rows = [(o, h, l, c, delta)] -> P đủ khoá cho win_nen / cf8; kw ghi đè (bb, bs, zB, zS, wb, ws, madl)."""
    b = Bars(rows); z = np.zeros(b.n)
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, bb=z, bs=z, zB=z > 0, zS=z > 0, wb=z > 0, ws=z > 0, madl=np.full(b.n, 10.))
    P.update({k: np.asarray(v) for k, v in kw.items()})
    return P


def test_win_nen():
    """Bốn cách đạt của riêng nến j (v2.conds: w_dot, w_stk, w_wick, w_body), tính cho cả hai phía; mốc 1/4 và 1/2 tính cả dấu bằng."""
    rows = [(100, 110, 100, 102, 0),          # thân 20 %, râu trên 80 %, không râu dưới
            (100, 104, 96, 101, 0),           # thân 12,5 %, râu trên 37,5 %, râu dưới 50 %
            (100, 108, 100, 106, 0),          # thân 75 %
            (100, 108, 100, 104, 0),          # thân đúng 50 %
            (100, 108, 100, 103.75, 0),       # thân thiếu 1 tick, râu trên 53 %, râu dưới 47 %
            (101, 104, 96, 102, 0),           # râu trên đúng 25 %
            (101, 104.25, 96, 102, 0)]        # râu trên hơn 25 %, râu dưới 61 %
    f = lambda **kw: tuple(x.tolist() for x in v8.win_nen(P_nen(rows, **kw)))
    assert f() == ([False, False, True, True, False, True, False], [True, False, True, True, False, False, False])
    one = lambda i: np.eye(len(rows))[i]
    assert f(bb=one(1))[0][1] and not f(bb=one(1))[1][1] and f(bs=one(1))[1][1] and not f(bs=one(1))[0][1]          # bóng phe thắng nổ trong thân
    assert f(zB=one(6) > 0)[0][6] and not f(zB=one(6) > 0)[1][6] and f(zS=one(6) > 0)[1][6]                          # chuỗi mất cân bằng
    P = P_nen(rows)
    S = pd.DataFrame(dict(i_sig=np.arange(7), side=1, kinds=0, i_k0=np.arange(7), i_key=np.arange(7)))
    for sd, got in zip((1, -1), v8.win_nen(P)):                                 # khớp bốn cột của v2.conds
        W = v2.conds(P, S.assign(side=sd))
        assert got.tolist() == (W.w_dot | W.w_stk | W.w_wick | W.w_body).tolist()


def test_cf8_cua_delta():
    rows = [(100, 105, 99, 104.5, 5), (104, 105, 98, 98.5, -5), (100, 105, 99, 104.5, 5), (100, 105, 99, 104.5, 4)]
    on = np.ones(4, bool)
    f = lambda madl, **kw: tuple(x.tolist() for x in v8.cf8(P_nen(rows, wb=on, ws=on, madl=madl), **kw))
    assert f([10] * 4) == ([True, False, True, True], [False, True, False, False])
    assert f([100, 100, 100.25, 80]) == ([True, False, False, True], [False, True, False, False])         # 5 = 5 % của 100: đạt; 5 < 5 % của 100,25; 4 = 5 % của 80
    assert f([NAN] * 4) == ([False] * 4, [False] * 4) and f([NAN] * 4, kdl=0) == f([10] * 4)             # chưa đủ 20 nến trước: không đạt
    assert f([40] * 4, kdl=.2) == ([False] * 4, [False] * 4) and f([25, 25, 25, 20], kdl=.2) == f([10] * 4)
    assert v8.cf8.__defaults__[-1] == v8.K_DL == .05


@pytest.mark.parametrize('seed', SEEDS)
def test_cf8_doi_chieu(seed):
    b, tb, ts, r = rnd(seed)
    P = P8(b, tb, ts, r)
    with np.errstate(invalid='ignore'):
        ok = np.abs(b.dl) >= .05 * P['madl']
    bo = 0
    for kw in (dict(), dict(wick=1.0), dict(dot=False), dict(stk=False)):
        cu = v6.cf6(P, **kw)
        for x, y in zip(v8.cf8(P, kdl=0, **kw), cu):
            np.testing.assert_array_equal(x, y)
        for x, y in zip(v8.cf8(P, **kw), cu):
            np.testing.assert_array_equal(x, y & ok)
        bo += (cu[0] & ~ok).sum() + (cu[1] & ~ok).sum()
    assert bo > 10                                                             # cửa delta có bỏ bớt nến xác nhận thật


# ================================================================ _xn8: nến xác nhận của nến trap
KEY = (100, 110, 99, 101, 5)                   # nến trap phía sell: đỉnh 110, thân 100 – 101, đáy 99
MID = (101, 105, 100, 101, 0)                  # không vượt râu, không phải nến xác nhận
POKE = (101, 112, 100, 101, 0)                 # thò râu qua 110, đóng lại bên trong
CF = (101, 102, 94, 95, -5)                    # nến xác nhận sell, đóng dưới cả nến trap
CF2 = (101, 101.5, 99.25, 99.5, -5)            # nến xác nhận sell đóng dưới thân nến trap (100) nhưng chưa dưới đáy nến trap (99)
TU = (108, 110, 99, 100, -5)                   # nến trap tự đóng mạnh xuống: thân 8 / 11, râu dưới 1 / 11
MAC8 = dict(G=8, clv=.6, wick=1.0, kdl=.05, kill=3, kill_tol=1.0, buf=BUF, slb=1, tu=1, tu_wick=T3, tu_body=.5, tu_dot=1, manh=1, manh_wick=T3, win_in=1)
CU = dict(G=5, kdl=0.0, kill=1, slb=0, tu_dot=0, manh=0, win_in=0)                 # bảy công tắc đưa _xn8 về v7._xn7


def goi8(b, tbx, tsx, madl, wb, ws, winb, wins, ik, sd, lv, ext, edge, edge2, yeu, a):
    return v8._xn8(b.o, b.h, b.l, b.c, b.dl, madl, b.sess, tbx, tsx, wb, ws, winb, wins, ik, sd, lv, ext, edge, edge2, yeu, int(a['G']), float(a['clv']),
                   float(a['wick']), float(a['kdl']), int(a['kill']), float(a['kill_tol']), float(a['buf']), int(a['slb']), int(a['tu']), float(a['tu_wick']),
                   float(a['tu_body']), int(a['tu_dot']), int(a['manh']), float(a['manh_wick']), int(a['win_in']))


def xn8(sd, rows, lv=107.0, tb=None, sess=None, key=0, yeu=0, madl=10.0, dot=(), win=None, **kw):
    """Ca viết theo phía SELL (bóng buy ở râu trên), sd = +1 lật gương. tb = {nến: mức bóng trap buy}; madl = trung bình |delta| 20 nến trước
    (một số hoặc từng nến); dot = các nến có bóng phe thắng (sell) chạm thân; win = các nến đạt phần "bên thắng" của riêng nó (None = tính từ râu
    và thân của nến: râu phía đóng cửa ≤ 1/4 hoặc thân ≥ 1/2, không có bóng / chuỗi).
    -> None hoặc (nến xác nhận, und, stop-loss, stop-loss qua râu cả cụm) theo phía sell."""
    a = dict(MAC8, **kw)
    b = Bars(rows, sess)
    x = np.full(b.n, NAN); x[key] = lv
    for i, v in (tb or {}).items():
        x[i] = v
    no, z = np.full(b.n, NAN), np.zeros(b.n, bool)
    ext, edge, edge2 = b.h[key], min(b.o[key], b.c[key]), max(b.o[key], b.c[key])
    md = np.full(b.n, float(madl)) if np.isscalar(madl) else F(madl)
    d = flags(b.n, dot)
    if win is None:
        rg = np.maximum(b.h - b.l, 1e-9)
        w = ((b.c - b.l) / rg <= .25 + 1e-9) | (np.abs(b.c - b.o) / rg >= .5 - 1e-9)
    else:
        w = flags(b.n, win)
    q, tbx, tsx, wb, ws, winb, wins = (b, x, no, z, d, z, w) if sd < 0 else (b.mirror(), no, -x, d, z, w, z)
    g = -sd
    R, sl, slw = goi8(q, tbx, tsx, md, wb, ws, winb, wins, I([key]), I([sd]), F([g * lv]), F([g * ext]), F([g * edge]), F([g * edge2]), I([yeu]), a)
    assert len(R) == len(sl) == len(slw) <= 1
    return (int(R[0, 1]), int(R[0, 2]), g * float(sl[0]), g * float(slw[0])) if len(R) else None


@side
def test_xn8_cho_toi_8_nen(sd):
    """Thay đổi 6b: G_TRAP 5 → 8."""
    assert xn8(sd, [KEY, CF]) == (1, 0, 108, 111) and xn8(sd, [KEY, CF], buf=.25) == (1, 0, 107.25, 111)
    for k in range(1, 9):
        assert xn8(sd, [KEY] + [MID] * (k - 1) + [CF])[0] == k
    assert xn8(sd, [KEY] + [MID] * 8 + [CF]) is None and xn8(sd, [KEY] + [MID] * 5 + [CF], G=5) is None
    assert xn8(sd, [KEY, CF], sess=[0, 1]) is None and xn8(sd, [KEY, MID, CF], sess=[0, 0, 1]) is None
    assert xn8(sd, [KEY, (103, 104, 99.5, 100, -5)]) is None                                # đóng đúng mép thân nến trap, không có bóng phe thắng
    assert v8.G_TRAP == 8 and v5.G_TRAP == 5


@side
def test_xn8_cua_delta(sd):
    """Thay đổi 1: |delta| nến xác nhận ≥ 5 % trung bình |delta| 20 nến trước; không đạt thì tìm tiếp nến sau; nến trap tự xác nhận cũng phải đạt."""
    assert xn8(sd, [KEY, CF], madl=100) == (1, 0, 108, 111)                                 # 5 = 5 % của 100: đạt
    assert xn8(sd, [KEY, CF], madl=100.25) is None and xn8(sd, [KEY, CF], madl=100.25, kdl=0) == (1, 0, 108, 111)
    assert xn8(sd, [KEY, CF], madl=40, kdl=.2) is None and xn8(sd, [KEY, CF], madl=25, kdl=.2) == (1, 0, 108, 111)
    assert xn8(sd, [KEY, CF, CF], madl=[10, 200, 10]) == (2, 0, 108, 111)                   # nến 1 delta quá nhỏ: bỏ qua, nến 2 đạt
    assert xn8(sd, [KEY, CF], madl=NAN) is None and xn8(sd, [KEY, CF], madl=NAN, kdl=0) == (1, 0, 108, 111)
    assert xn8(sd, [TU, CF]) == (0, 0, 108, 111) and xn8(sd, [TU, CF], madl=[200, 10]) == (1, 0, 108, 111)
    assert xn8(sd, [TU, CF], madl=[200, 10], kdl=0) == (0, 0, 108, 111)
    assert v8.K_DL == .05


@side
def test_xn8_luat_huy_noi_1_diem(sd):
    """Thay đổi 7: nến đóng cửa vượt râu nến trap đúng 1 điểm thì nến trap còn hiệu lực; quá 1 điểm mới huỷ."""
    out1, out2 = (101, 113, 100, 111, 5), (101, 113, 100, 111.25, 5)
    assert xn8(sd, [KEY, out1, CF]) == (2, 1, 108, 114)
    assert xn8(sd, [KEY, out2, CF]) is None and xn8(sd, [KEY, out2, CF], kill_tol=2.) == (2, 1, 108, 114)
    assert xn8(sd, [KEY, out1, CF], kill=1) is None and xn8(sd, [KEY, out1, CF], kill_tol=0.) is None
    assert xn8(sd, [KEY, out2, CF], kill=0) == (2, 1, 108, 114)
    assert xn8(sd, [KEY, POKE, CF], kill=2) is None and xn8(sd, [KEY, (101, 110, 100, 101, 0), CF], kill=2) == (2, 0, 108, 111)
    assert xn8(sd, [KEY, out1, MID, out2, CF]) is None and xn8(sd, [KEY, out1, MID, out1, CF]) == (4, 1, 108, 114)
    assert v8.KILL_TOL == BUF == 1.0


@side
def test_xn8_stop_loss_luon_sau_bong(sd):
    """Thay đổi 4: bỏ ngoại lệ "nến xác nhận lập cực trị mới / nến trap đã bị thò râu qua thì stop-loss sau râu nến xác nhận"."""
    assert xn8(sd, [KEY, POKE, CF]) == (2, 1, 108, 113) and xn8(sd, [KEY, POKE, CF], slb=0) == (2, 1, 103, 113)
    moi = (101, 114, 80, 85, -5)                                                            # nến xác nhận lập đỉnh mới trên râu nến trap
    assert xn8(sd, [KEY, moi]) == (1, 0, 108, 115) and xn8(sd, [KEY, moi], slb=0) == (1, 0, 115, 115)
    assert xn8(sd, [KEY, MID, CF], tb={1: 109}) == (2, 0, 110, 111)                         # bóng trap xa hơn ở nến sau: stop-loss theo bóng đó
    assert xn8(sd, [KEY, MID, CF], tb={1: 105}) == (2, 0, 108, 111)                         # bóng gần hơn không kéo stop-loss vào
    assert xn8(sd, [KEY, MID, CF, MID], tb={3: 109}) == (2, 0, 108, 111)                    # bóng sau nến xác nhận: không nhìn
    assert xn8(sd, [KEY, POKE, CF], tb={1: 111.5}) == (2, 1, 112.5, 113)                    # nến thò râu có bóng trap của chính nó
    assert xn8(sd, [KEY, moi], tb={1: 113}) == (1, 0, 114, 115)                             # bóng trap ở chính nến xác nhận


@side
def test_xn8_nen_trap_tu_xac_nhan_nho_bong(sd):
    """Thay đổi 5: thân chưa tới nửa biên độ vẫn tự xác nhận khi có bóng phe thắng chạm thân; các điều kiện còn lại giữ nguyên."""
    t46 = (105, 110, 99, 100, -5)                                                           # thân 5 / 11, râu dưới 1 / 11
    assert xn8(sd, [t46]) is None and xn8(sd, [t46], dot=[0]) == (0, 0, 108, 111)
    assert xn8(sd, [t46], dot=[0], tu_dot=0) is None and xn8(sd, [t46, CF], dot=[0], tu_dot=0) == (1, 0, 108, 111)
    assert xn8(sd, [TU]) == (0, 0, 108, 111) and xn8(sd, [TU], tu_dot=0) == (0, 0, 108, 111)        # thân ≥ nửa biên độ: không cần bóng
    assert xn8(sd, [(105, 110, 95, 100, -5)], dot=[0])[0] == 0 and xn8(sd, [(105, 110, 94.75, 100, -5)], dot=[0]) is None       # râu đúng 1/3 / dài hơn
    assert xn8(sd, [t46], dot=[0], yeu=1) is None and xn8(sd, [t46], dot=[0], tu=0) is None         # phía râu ngắn / tắt tự xác nhận
    assert xn8(sd, [(105, 110, 99, 100, 5)], dot=[0]) is None and xn8(sd, [(100, 110, 99, 105, -5)], dot=[0]) is None           # delta ngược / thân ngược
    assert xn8(sd, [t46], dot=[0], madl=100.25) is None and xn8(sd, [t46], dot=[0], madl=100)[0] == 0
    assert xn8(sd, [t46, CF], dot=[1]) == (1, 0, 108, 111)                                  # bóng ở nến khác không tính cho nến trap


@side
def test_xn8_nen_xac_nhan_manh(sd):
    """Thay đổi 3: chưa đóng vượt mép xa của thân nến trap (100) vẫn nhận khi có bóng phe thắng chạm thân, râu phía đóng cửa ≤ 1/3 và đã đóng vượt
    mép gần của thân (104)."""
    k2 = (100, 110, 99, 104, 5)                                                             # nến trap thân 100 – 104
    s1 = (103.5, 104, 101.5, 102, -5)                                                       # đóng 102: trong thân nến trap; râu dưới 0,5 / 2,5
    assert xn8(sd, [k2, s1]) is None and xn8(sd, [k2, s1], dot=[1]) == (1, 0, 108, 111)
    assert xn8(sd, [k2, s1], dot=[1], manh=0) is None and xn8(sd, [k2, s1], dot=[0]) is None
    assert xn8(sd, [k2, (105, 105.5, 103.75, 104, -5)], dot=[1]) is None                    # đóng đúng mép gần của thân
    assert xn8(sd, [k2, (105, 105.5, 103.5, 103.75, -5)], dot=[1]) == (1, 0, 108, 111)      # dưới mép gần 1 tick
    r13, r14 = (103.5, 104, 101, 102, -5), (103.5, 104, 100.75, 102, -5)                    # râu dưới đúng 1/3 / 38 %
    assert xn8(sd, [k2, r13], dot=[1], win=[1])[0] == 1 and xn8(sd, [k2, r14], dot=[1], win=[1]) is None
    assert xn8(sd, [k2, r14], dot=[1], win=[1], manh_wick=.5)[0] == 1
    assert xn8(sd, [k2, s1, CF]) == (2, 0, 108, 111) and xn8(sd, [k2, s1, CF], dot=[1])[0] == 1          # không đạt thì chờ nến sau
    assert xn8(sd, [k2, s1], dot=[1], yeu=1) is None                                        # phía râu ngắn vẫn phải đóng vượt hẳn nến trap
    assert xn8(sd, [k2, POKE, s1], dot=[2]) is None                                         # bị thò râu qua vẫn phải đóng vượt mọi nến từ nến trap
    assert xn8(sd, [k2, s1], dot=[1], madl=100.25) is None and xn8(sd, [k2, s1], dot=[1], win=[]) is None
    assert v8.M_WICK == T3


@side
def test_xn8_ben_thang_xet_luc_tim(sd):
    """Thay đổi 6a: nến đạt mọi điều kiện của nến xác nhận nhưng chưa đạt "bên thắng" thì bỏ qua và tìm tiếp, không làm mất nến trap."""
    w = (100.5, 103, 98, 99.5, -5)                                                          # đóng dưới thân nến trap; râu dưới 30 %, thân 20 %, chưa dưới đáy nến trap
    assert xn8(sd, [KEY, w]) is None and xn8(sd, [KEY, w], win_in=0) == (1, 0, 108, 111)
    assert xn8(sd, [KEY, w, CF]) == (2, 0, 108, 111) and xn8(sd, [KEY, w, CF], win_in=0) == (1, 0, 108, 111)
    assert xn8(sd, [KEY, w], win=[1]) == (1, 0, 108, 111)                                   # nến có bóng / chuỗi của phe thắng
    v = (100.5, 104, 96.5, 98.75, -5)                                                       # râu 30 %, thân 23 % nhưng đóng dưới đáy nến trap (99)
    assert xn8(sd, [KEY, v], win=[]) == (1, 0, 108, 111) and xn8(sd, [KEY, (100.5, 104, 96.5, 99, -5)], win=[]) is None
    assert xn8(sd, [(100, 110, 97, 101, 5), v], win=[]) is None                             # đáy nến trap 97: chưa vượt


@side
def test_xn8_luat_ban_7_con_nguyen(sd):
    """Phía râu ngắn phải đóng vượt hẳn nến trap; nến trap đã bị thò râu qua thì nến xác nhận phải đóng vượt mọi nến từ nến trap."""
    assert xn8(sd, [KEY, CF2], yeu=1) is None and xn8(sd, [KEY, CF2]) == (1, 0, 108, 111)
    assert xn8(sd, [KEY, CF2, CF], yeu=1) == (2, 0, 108, 111)
    assert xn8(sd, [KEY, POKE, CF2]) is None and xn8(sd, [KEY, POKE, CF2, CF]) == (3, 1, 108, 113)
    assert xn8(sd, [KEY, MID, CF2]) == (2, 0, 108, 111)
    assert xn8(sd, [KEY, (101, 101, 95, 97, -5)], wick=T3) == (1, 0, 108, 111) and xn8(sd, [KEY, (100, 100, 87, 92, -5)], wick=T3) is None


def them(b, r):
    """Mảng phụ ngẫu nhiên cho _xn8: madl (5 % chưa có), bóng phe thắng chạm thân (buy, sell), phần "bên thắng" của riêng nến (buy, sell)."""
    madl = np.where(r.random(b.n) < .05, NAN, r.integers(1, 200, b.n).astype(float))
    return madl, r.random(b.n) < .3, r.random(b.n) < .3, r.random(b.n) < .5, r.random(b.n) < .5


def khoa8(b, tb, ts, hai=True):
    K = v7.k_trap7(P_of(b, tb, ts), hai)
    f = lambda k, t=np.int64: K[k].values.astype(t)
    ik, sd = f('i_key'), f('side')
    e2 = np.where(sd > 0, np.minimum(b.o, b.c)[ik], np.maximum(b.o, b.c)[ik]).astype(float)
    return (ik, sd, f('lv', float), f('ext', float), f('edge', float), e2, f('yeu')), [(int(r.i_key), int(r.side), r.lv, r.ext, r.edge, float(x), int(r.yeu)) for r, x in zip(K.itertuples(), e2)]


def run8(b, tb, ts, ex, hai=True, **kw):
    a = dict(MAC8, **kw)
    arr, keys = khoa8(b, tb, ts, hai)
    R, sl, slw = goi8(b, tb, ts, *ex, *arr, a)
    return keys, [(int(q), int(j), int(u), x, y) for (q, j, u), x, y in zip(R, sl, slw)], a


def ref_xn8(b, tb, ts, keys, madl, wb, ws, winb, wins, G, clv, wick, kdl, kill, kill_tol, buf, slb, tu, tu_wick, tu_body, tu_dot, manh, manh_wick, win_in):
    """Viết lại theo lời của v8._xn8, không cộng dồn trạng thái: với mỗi nến j xét lại cả đoạn nến giữa."""
    out = []
    for q, (i, sd, lv, ext, edge, edge2, yeu) in enumerate(keys):
        up = lambda x: x if sd < 0 else -x                                # càng lớn càng xa giá vào
        H, C, X = up(b.h if sd < 0 else b.l), up(b.c), up(tb if sd < 0 else ts)
        duoi = lambda j: (b.c[j] - b.l[j]) if sd < 0 else (b.h[j] - b.c[j])        # râu phía đóng cửa
        dot, win = (ws if sd < 0 else wb), (wins if sd < 0 else winb)
        dl_ok = lambda j: kdl <= 0 or bool(abs(b.dl[j]) >= kdl * madl[j])
        vuot = lambda j, t: (b.c[j] < b.l[t]) if sd < 0 else (b.c[j] > b.h[t])     # đóng vượt cực trị phía thuận lệnh của nến t
        rg = b.h[i] - b.l[i]
        if tu and not yeu and rg > 0 and sd * (b.c[i] - b.o[i]) > 0 and sd * b.dl[i] > 0 and dl_ok(i) and duoi(i) <= tu_wick * rg + 1e-9 \
                and (abs(b.c[i] - b.o[i]) >= tu_body * rg - 1e-9 or (tu_dot and dot[i])):
            out.append((q, i, 0, up(up(lv) + buf), up(up(ext) + BUF)))
            continue
        for j in range(i + 1, min(i + G, b.n - 1) + 1):
            if len(set(b.sess[i:j + 1])) > 1:
                break
            mid = slice(i + 1, j)
            if (kill == 1 and (C[mid] > up(ext)).any()) or (kill == 2 and (H[mid] > up(ext)).any()) or (kill == 3 and (C[mid] > up(ext) + kill_tol).any()):
                break
            und = bool((H[mid] > up(ext)).any())
            rj = b.h[j] - b.l[j]
            if not conf_ref(b, j, sd, clv) or not dl_ok(j) or duoi(j) > wick * rj + 1e-9:
                continue
            if not sd * (b.c[j] - edge) > 0 and not (manh and dot[j] and duoi(j) <= manh_wick * rj + 1e-9 and sd * (b.c[j] - edge2) > 0):
                continue
            if yeu and not vuot(j, i):
                continue
            if und and not all(vuot(j, t) for t in range(i, j)):
                continue
            if win_in and not (win[j] or vuot(j, i)):
                continue
            far = np.nanmax(np.r_[up(lv), X[i + 1:j + 1]])
            if not slb and (und or (H[j] > up(ext) and H[j] > far)):
                far = H[j]
            out.append((q, j, int(und), up(far + buf), up(H[i:j + 1].max() + BUF)))
            break
    return out


CFG8 = [dict(), dict(CU), dict(kill=0), dict(kill=1), dict(kill=2), dict(kill_tol=0.), dict(kill_tol=2.5), dict(slb=0), dict(tu=0), dict(tu_dot=0), dict(manh=0),
        dict(win_in=0), dict(kdl=0.), dict(kdl=.2), dict(wick=T3), dict(hai=False), dict(G=3, clv=.8, buf=.25, wick=.5, manh_wick=.6),
        dict(G=12, tu_wick=.5, tu_body=.3, hai=False, slb=0, kill=1)]


@pytest.mark.parametrize('kw', CFG8, ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_xn8_doi_chieu(seed, kw):
    b, tb, ts, r = rnd(seed)
    ex = them(b, r)
    keys, got, a = run8(b, tb, ts, ex, **kw)
    assert len(got) > 10 and got == ref_xn8(b, tb, ts, keys, *ex, **a)


def test_xn8_du_nhanh():
    """Bộ số ngẫu nhiên đi qua đủ các nhánh mới: tự xác nhận nhờ bóng, nến xác nhận mạnh, chờ quá 5 nến, bỏ qua nến chưa đạt "bên thắng", luật huỷ
    nới, cửa delta, stop-loss sau bóng dù bị thò râu."""
    tong = np.zeros(7, np.int64)
    for seed in SEEDS:
        b, tb, ts, r = rnd(seed)
        ex = them(b, r)
        keys, got, _ = run8(b, tb, ts, ex)
        body = np.abs(b.c - b.o) >= .5 * (b.h - b.l) - 1e-9
        tu = [g for g in got if keys[g[0]][0] == g[1]]
        xa = [g for g in got if keys[g[0]][0] != g[1] and not keys[g[0]][1] * (b.c[g[1]] - keys[g[0]][4]) > 0]
        khac = lambda **kw: len(set(got) ^ set(run8(b, tb, ts, ex, **kw)[1]))
        tong += [sum(not body[g[1]] for g in tu), len(xa), sum(g[1] - keys[g[0]][0] > 5 for g in got), khac(win_in=0), khac(kill=1), khac(kdl=0.), khac(slb=0)]
        assert all(b.dl[g[1]] != 0 and abs(b.dl[g[1]]) >= .05 * ex[0][g[1]] for g in got)
    assert (tong > [10, 5, 10, 20, 5, 20, 20]).all(), tong


@pytest.mark.parametrize('kw', [dict(), dict(kill=0), dict(kill=2), dict(tu=0), dict(wick=T3), dict(G=3, clv=.8, buf=.25, wick=.5), dict(G=8, tu_wick=.5, tu_body=.3)], ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_xn8_cong_tac_cu_ra_dung_xn7(seed, kw):
    """Tắt bảy công tắc (CU) → từng dòng, từng stop-loss đúng như v7._xn7 với res = −1, usl = 1, dù các mảng phụ có giá trị gì."""
    b, tb, ts, r = rnd(seed)
    ex = them(b, r)
    a = dict(dict(MAC8, **CU), **kw)
    (ik, sd, lv, ext, edge, e2, yeu), _ = khoa8(b, tb, ts)
    got = goi8(b, tb, ts, *ex, ik, sd, lv, ext, edge, e2, yeu, a)
    cu = v7._xn7(b.o, b.h, b.l, b.c, b.dl, b.sess, tb, ts, ik, sd, lv, ext, edge, yeu, a['G'], a['clv'], float(a['wick']), a['kill'], float(a['buf']), -1, 1,
                 a['tu'], a['tu_wick'], a['tu_body'])
    assert len(cu[0]) > 10
    for x, y in zip(got, cu):
        np.testing.assert_array_equal(x, y)


# ---------------------------------------------------------------- trap_c8: bảng ứng viên
def P8(b, tb, ts, r):
    """P ngẫu nhiên đủ khoá cho trap_c8 / cf8: thêm madl, bóng phe thắng chạm thân (wb, ws), bóng lớn nhất trong thân (bb, bs), chuỗi (zB, zS)."""
    P = P_of(b, tb, ts)
    madl, wb, ws, _, _ = them(b, r)
    P.update(madl=madl, wb=wb, ws=ws, bb=np.where(r.random(b.n) < .15, 50., 0.), bs=np.where(r.random(b.n) < .15, 50., 0.), zB=r.random(b.n) < .1, zS=r.random(b.n) < .1)
    return P


def guong(P):
    M = dict(P, o=-P['o'], h=-P['l'], l=-P['h'], c=-P['c'], dl=-P['dl'], tbx=-P['tsx'], tsx=-P['tbx'], uw=P['lw'], lw=P['uw'])
    for a, b in (('wb', 'ws'), ('bb', 'bs'), ('zB', 'zS')):
        M[a], M[b] = P[b], P[a]
    return M


@pytest.mark.parametrize('kw', [{}, dict(G=3), dict(kill=2), dict(kill=0), dict(buf=.25), dict(wick=T3), dict(tu=False), dict(hai=False)], ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c8_cong_tac_cu_ra_dung_ban_7(seed, kw):
    b, tb, ts, r = rnd(seed)
    P = P8(b, tb, ts, r)
    A = v8.trap_c8(P, **dict(v8.CU7_TRAP, **kw))
    pd.testing.assert_frame_equal(A, v7.trap_c7(P, **kw))
    assert len(A) > 20 and list(v8.trap_c8(P).columns) == v6.COLS


@pytest.mark.parametrize('kw', [dict(), dict(manh=False), dict(G=5, kill=1), dict(hai=False, buf=.25, kdl=.2, tu_dot=False)], ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c8_doi_chieu(seed, kw):
    """Bảng ứng viên = bản viết theo lời chạy trên đúng các mảng của P: mép gần của thân nến trap, bóng phe thắng chạm thân (wb / ws), phần "bên thắng"
    của riêng nến (win_nen), trung bình |delta| (madl)."""
    b, tb, ts, r = rnd(seed)
    P = P8(b, tb, ts, r)
    _, keys = khoa8(b, tb, ts, kw.get('hai', True))
    ref = ref_xn8(b, tb, ts, keys, P['madl'], P['wb'], P['ws'], *v8.win_nen(P), **dict(MAC8, **{k: v for k, v in kw.items() if k != 'hai'}))
    A = v8.trap_c8(P, **kw)
    assert list(zip(A.i_ev, A.i_sig, A.side, A.und, A.sl)) == [(keys[q][0], j, keys[q][1], u, sl) for q, j, u, sl, _ in ref] and len(A) > 10
    assert (A.kind == v6.iK('TRAPB')).all() and (A.grp == 't').all() and (A.i_k0 == A.i_ev).all()


@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c8_guong_va_cat_cut(seed):
    b, tb, ts, r = rnd(seed)
    P = P8(b, tb, ts, r)
    A = v8.trap_c8(P)
    M = v8.trap_c8(guong(P))
    k = ['i_ev', 'i_sig', 'side']
    pd.testing.assert_frame_equal(A.sort_values(k, ignore_index=True), M.assign(side=-M.side, sl=-M.sl).sort_values(k, ignore_index=True))
    assert (A.i_ev == A.i_sig).any() and (A.i_sig - A.i_ev > 5).any() and (A.i_k0 == A.i_ev).all() and len(A) > 30 and (A.i_sig - A.i_ev <= 8).all()
    for n in r.integers(40, b.n, 8):
        cut = v8.trap_c8({q: x[:n] for q, x in P.items()})
        pd.testing.assert_frame_equal(cut, A[A.i_sig < n].reset_index(drop=True))


def test_mac_dinh():
    assert (v8.G_TRAP, v8.K_DL, v8.AR_CAP, v8.KILL_TOL, v8.M_WICK, v8.G_RT, v8.CV_BACK, v8.S_CAP, v8.S_MAX) == (8, .05, 30, 1.0, 1 / 3, 3, 3, 30, 3)
    d = dict(zip(v8.trap_c8.__code__.co_varnames[1:], v8.trap_c8.__defaults__))
    assert d == dict(G=8, clv=.6, wick=1.0, kdl=.05, kill=3, kill_tol=1.0, buf=1.0, slb=True, tu=True, hai=True, tu_wick=1 / 3, tu_body=.5, tu_dot=True, manh=True,
                     manh_wick=1 / 3, win_in=True)
    d = dict(zip(v8.rtz_c8.__code__.co_varnames[3:], v8.rtz_c8.__defaults__))
    assert d == dict(G=3, clv=.6, wick=1 / 3, kx=1.0, lb=2880, kdl=.05, bong=True)
    k = v8.signals8.__kwdefaults__ or dict(zip(v8.signals8.__code__.co_varnames[3:], v8.signals8.__defaults__))
    assert (k['kdl'], k['ar_cap'], k['win_sau'], k['rtz'], k['cv_back'], k['s_max'], k['di_kem']) == (.05, 30, False, True, 3, 3, True)
    assert v8.CU7 == dict(trap_kw=dict(G=5, kdl=0.0, kill=1, slb=False, tu_dot=False, manh=False, win_in=False), kdl=0.0, ar_cap=0.0, win_sau=True,
                          rtz_kw=dict(bong=False, kdl=0.0))
    assert v8.trades8 is v6.trades6 and v8.prep is v7.prep


# ================================================================ 8. _rtz8: retest zone đã phá phải có bóng phe thua bị kẹt
def rtz8(sd, rows, dots=(), zone=(LO, HI), k0=0, sess=None, G=3, wick=T3, clv=.6, kx=1.0, kdl=.05, madl=10., bong=1):
    """rows = [(o, h, l, c, delta)] viết cho lệnh BUY (zone bị phá lên, giá quay xuống test); dots = [(nến, giá tâm hàng, phía)] cũng theo phía buy
    (phe thua là sell = −1); sd = −1 lật gương. -> [(nến xác nhận, nến đầu của cửa sổ, stop-loss theo phía buy)]."""
    b = Bars(rows, sess); lo, hi = zone
    d = sorted(dots)
    ptr = np.searchsorted(I([x[0] for x in d]), np.arange(b.n + 1)).astype(np.int64)
    dp, ds = F([x[1] for x in d]), I([x[2] for x in d])
    if sd < 0:
        b, lo, hi, dp, ds = b.mirror(), -hi, -lo, -dp, -ds
    den, act, rt = bc7.ghe(b.h, b.l, b.c, np.zeros(b.n, np.int64), 0, b.n - 1, float(lo), float(hi), kx * (hi - lo))
    md = np.full(b.n, float(madl)) if np.isscalar(madl) else F(madl)
    R, sl = v8._rtz8(b.o, b.h, b.l, b.c, b.dl, md, b.sess, ptr, dp, ds, 0, b.n - 1, k0, float(lo), float(hi), den, act, rt, G, clv, wick, float(kdl), int(bong))
    assert (R[:, 1] == sd).all() and len(R) == len(sl)
    return [(int(j), int(w), sd * float(s)) for (j, _, w), s in zip(R, sl)]


@side
def test_rtz8_phai_co_bong_phe_thua_bi_ket(sd):
    """B4 đóng 112,5. Bóng sell bị kẹt = cả hàng 8 tick nằm dưới giá đóng: tâm hàng ≤ 112,5 − 0,875 = 111,625."""
    f = lambda *dots, **kw: rtz8(sd, PHA + [B4], dots, **kw)
    assert f() == [] and f(bong=0) == [(4, 4, 107)]                                          # lệnh 766: không có bóng nào → không có tín hiệu
    assert f((4, 110, -1)) == [(4, 4, 107)] and f((4, 110, 1)) == []                        # bóng của phe thắng không tính
    assert f((4, 111.625, -1)) == [(4, 4, 107)] and f((4, 111.875, -1)) == []               # mép trên của hàng đúng bằng giá đóng / cao hơn 1 tick
    assert f((3, 118, -1)) == [] and f((3, 118, -1), (2, 105, -1)) == [(4, 4, 107)]         # bóng nằm trên giá đóng chưa bị kẹt
    assert f((1, 100, -1)) == [(4, 4, 107)] and f((0, 86, -1)) == []                        # bóng cách 3 nến còn trong cửa sổ, cách 4 nến thì không
    assert f((0, 86, -1), G=4) == [(4, 4, 107)]
    assert f((3, 105, -1), sess=[0, 0, 0, 0, 1]) == [] and f((4, 110, -1), sess=[0, 0, 0, 0, 1]) == [(4, 4, 107)]      # bóng của phiên trước không tính


@side
def test_rtz8_cua_delta_va_tim_tiep(sd):
    f = lambda rows, dots, **kw: rtz8(sd, PHA + list(rows), dots, **kw)
    d = [(4, 110, -1)]
    assert f([B4], d, madl=100) == [(4, 4, 107)] and f([B4], d, madl=100.25) == [] and f([B4], d, madl=100.25, kdl=0) == [(4, 4, 107)]
    assert f([B4, STR], d, madl=[10] * 4 + [200, 10]) == [(5, 4, 107)]                       # nến 4 delta quá nhỏ: tìm tiếp trong cùng lần ghé
    assert f([B4, STR], [(5, 112, -1)]) == [(5, 4, 107)]                                    # nến 4 chưa có bóng kẹt, nến 5 có
    assert f([B4, STR], [(5, 113.75, -1)]) == [] and f([B4, STR], [(5, 113.625, -1)]) == [(5, 4, 107)]
    assert f([B4, STR, B4], d) == [(4, 4, 107)]                                             # mỗi lần ghé một tín hiệu


def ref_rtz8(b, dots, madl, den, act, rt, k0, lo, hi, G, clv, wick, kdl, bong):
    """ref_rtz của test_v7 (viết theo lời) thêm hai cửa của bản 8."""
    ptr, dp, ds = dots
    out, j = [], 0
    while j < b.n:
        if not act[j]:
            j += 1
            continue
        e = j
        while e + 1 < b.n and act[e + 1]:
            e += 1
        for t in range(j, e + 1):
            s = den[t]
            if t < k0 or not rt[t] or not conf_ref(b, t, s, clv) or not (kdl <= 0 or abs(b.dl[t]) >= kdl * madl[t]):
                continue
            if ((b.h[t] - b.c[t]) if s > 0 else (b.c[t] - b.l[t])) > wick * (b.h[t] - b.l[t]) + 1e-9 or not (b.c[t] > hi if s > 0 else b.c[t] < lo):
                continue
            win = [u for u in range(max(t - G, j), t + 1) if b.sess[u] == b.sess[t]]
            if not any(b.h[u] >= lo and b.l[u] <= hi for u in win):
                continue
            ket = [k for u in range(max(t - G, 0), t + 1) if b.sess[u] == b.sess[t] for k in range(ptr[u], ptr[u + 1])
                   if ds[k] == -s and (b.c[t] - dp[k] if s > 0 else dp[k] - b.c[t]) >= HALF - 1e-9]
            if bong and not ket:
                continue
            out.append((t, int(s), win[0], min(b.l[u] for u in win) - BUF if s > 0 else max(b.h[u] for u in win) + BUF))
            break
        j = e + 1
    return out


def run_rtz8(b, seg, dots, madl, lo, hi, x, k0=0, G=3, clv=.6, wick=T3, kdl=.05, bong=1):
    den, act, rt = bc7.ghe(b.h, b.l, b.c, seg, 0, b.n - 1, float(lo), float(hi), float(x))
    R, sl = v8._rtz8(b.o, b.h, b.l, b.c, b.dl, madl, b.sess, *dots, 0, b.n - 1, k0, float(lo), float(hi), den, act, rt, G, clv, wick, float(kdl), int(bong))
    return [(int(j), int(s), int(w), float(v)) for (j, s, w), v in zip(R, sl)], (den, act, rt)


def rnd_rt(seed):
    b, seg, r = rnd_b(seed)
    return b, seg, rnd_dots(b, r), np.where(r.random(b.n) < .05, NAN, r.integers(1, 200, b.n).astype(float)), r


@pytest.mark.parametrize('kw', [dict(), dict(bong=0), dict(kdl=0.), dict(kdl=0., bong=0), dict(G=1), dict(G=6, wick=1.0, kdl=.2), dict(clv=.8, k0=300)], ids=str)
@pytest.mark.parametrize('zone', [(100, 110, 10), (104, 106, 2), (95, 112, 8.5)], ids=str)
@pytest.mark.parametrize('seed', range(6))
def test_rtz8_doi_chieu(seed, zone, kw):
    b, seg, dots, madl, _ = rnd_rt(seed)
    lo, hi, x = zone
    got, (den, act, rt) = run_rtz8(b, seg, dots, madl, lo, hi, x, **kw)
    a = dict(dict(k0=0, G=3, clv=.6, wick=T3, kdl=.05, bong=1), **kw)
    assert got == ref_rtz8(b, dots, madl, den, act, rt, a['k0'], lo, hi, a['G'], a['clv'], a['wick'], a['kdl'], a['bong'])
    if a['kdl'] == 0 and not a['bong']:                                          # hai công tắc tắt: đúng v7._rtz
        R, sl = v7._rtz(b.o, b.h, b.l, b.c, b.dl, b.sess, 0, b.n - 1, a['k0'], float(lo), float(hi), den, act, rt, a['G'], a['clv'], a['wick'])
        assert got == [(int(j), int(s), int(w), float(v)) for (j, s, w), v in zip(R, sl)] == ref_rtz(b, den, act, rt, a['k0'], lo, hi, a['G'], a['clv'], a['wick'])


def test_rtz8_guong_cat_cut_va_du_nhanh():
    tong = np.zeros(4, np.int64)
    for (lo, hi, x), seed in [(z, s) for z in ((100, 110, 10), (104, 106, 2), (95, 112, 8.5)) for s in range(6)]:
        b, seg, (ptr, dp, ds), madl, r = rnd_rt(seed)
        got, _ = run_rtz8(b, seg, (ptr, dp, ds), madl, lo, hi, x)
        assert [(j, -s, w, -v) for j, s, w, v in run_rtz8(b.mirror(), seg, (ptr, -dp, -ds), madl, -hi, -lo, x)[0]] == got
        for n in r.integers(30, b.n, 6):
            n = int(n)
            assert run_rtz8(b.cut(n), seg[:n], (ptr[:n + 1], dp[:ptr[n]], ds[:ptr[n]]), madl[:n], lo, hi, x)[0] == [g for g in got if g[0] < n]
        cu = run_rtz8(b, seg, (ptr, dp, ds), madl, lo, hi, x, kdl=0., bong=0)[0]
        tong += [sum(g[1] > 0 for g in got), sum(g[1] < 0 for g in got), len(set(cu) - set(got)), len(set(got) - set(cu))]
        for j, s, w, v in got:                                                 # bất biến đọc thẳng từ lời: có ít nhất một bóng phe thua bị kẹt trong 3 nến
            assert abs(b.dl[j]) >= .05 * madl[j]
            assert any(ds[k] == -s and s * (b.c[j] - dp[k]) >= HALF - 1e-9 for u in range(max(j - 3, 0), j + 1) if b.sess[u] == b.sess[j] for k in range(ptr[u], ptr[u + 1]))
    assert (tong > [10, 10, 20, 3]).all(), tong           # tín hiệu hai phía; hai cửa mới có bỏ bớt; có lần ghé bỏ nến đầu rồi ra tín hiệu ở nến sau


def P_rt8(rows, dots=(), sess=None, madl=10.):
    b = Bars(rows, sess)
    d = sorted(dots)
    return dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, madl=np.full(b.n, float(madl)),
                dot_ptr=np.searchsorted(I([x[0] for x in d]), np.arange(b.n + 1)).astype(np.int64), dot_p=F([x[1] for x in d]), dot_side=I([x[2] for x in d])), np.zeros(b.n, np.int64)


def test_rtz_c8_cot_va_cong_tac():
    Z = zone_tab([(100, 110, 0, 99), (105, 110, 0, 99)])
    P, seg = P_rt8(PHA + [B4], [(4, 110, -1)])
    R = v8.rtz_c8(P, Z, seg, lb=50)
    assert list(R.columns) == ['i_sig', 'side', 'sl', 'i_k0', 'zone'] and R.values.tolist() == [[4, 1, 107, 4, 1]]          # chọn zone như v7.rtz_c: zone hẹp hơn
    P0, _ = P_rt8(PHA + [B4])
    E = v8.rtz_c8(P0, Z, seg, lb=50)
    assert len(E) == 0 and list(E.columns) == list(R.columns) and len(v8.rtz_c8(P, zone_tab([]), seg)) == 0
    pd.testing.assert_frame_equal(v8.rtz_c8(P0, Z, seg, lb=50, bong=False), R)
    pd.testing.assert_frame_equal(v8.rtz_c8(P0, Z, seg, lb=50, bong=False, kdl=0), v7.rtz_c(P0, Z, seg, lb=50))
    Pm, _ = P_rt8(PHA + [B4], [(4, 110, -1)], madl=100.25)
    assert len(v8.rtz_c8(Pm, Z, seg, lb=50)) == 0 and len(v8.rtz_c8(Pm, Z, seg, lb=50, kdl=0)) == 1


def test_rtz_c8_tat_cong_tac_ra_dung_ban_7():
    na = nc = 0
    for seed in range(6):
        b, seg, (ptr, dp, ds), madl, r = rnd_rt(seed)
        P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, madl=madl, dot_ptr=ptr, dot_p=dp, dot_side=ds)
        Z = zone_tab([(100, 110, 0, 799), (104, 106, 50, 600), (95, 112, 200, 799), (90, 96, 0, 400)])
        A = v8.rtz_c8(P, Z, seg, lb=50, kdl=0, bong=False)
        pd.testing.assert_frame_equal(A, v7.rtz_c(P, Z, seg, lb=50))
        C = v8.rtz_c8(P, Z, seg, lb=50)
        assert not C.duplicated(['i_sig', 'side']).any()
        na, nc = na + len(A), nc + len(C)
    assert na > 40 and 10 < nc < na


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    P = v8.prep(D)
    base = v6.base6(D, P)
    S, T = v8.bang_review(D, P, m, N)
    return types.SimpleNamespace(D=D, m=m, N=N, P=P, base=base, S=S, T=T.reset_index(drop=True))


def lenh(real, s, sd):
    """Dòng của bảng tín hiệu có nến xác nhận s (giờ VN) và phía sd; None nếu không có."""
    x = real.S[(real.S.i_sig == r27.nen(real.D, s)) & (real.S.side == sd)]
    assert len(x) <= 1
    return x.iloc[0] if len(x) else None


@need_cache
def test_that_cong_tac_cu_ra_dung_ban_7(real):
    """Bộ công tắc CU7 → đúng bảng tín hiệu của v7.signals7, mọi cột; không có công tắc thì khác."""
    a = v8.signals8(real.D, real.P, real.m, base=real.base, Z=real.N.Z, **v8.CU7)
    b = v7.signals7(real.D, real.P, real.m, base=real.base, Z=real.N.Z)
    pd.testing.assert_frame_equal(a, b)
    assert len(b) > 4000 and len(real.S) != len(b) and list(real.S.columns[:len(b.columns)]) == list(b.columns)


@need_cache
def test_that_bat_bien(real):
    """Tám thay đổi đọc thẳng trên bảng tín hiệu của giai đoạn học."""
    S, P = real.S, real.P
    o, h, l, c, dl = P['o'], P['h'], P['l'], P['c'], P['dl']
    j, sd = S.i_sig.values, S.side.values
    assert len(S) > 4500 and real.m[j].all() and not S.duplicated(['i_sig', 'side']).any() and (np.diff(j) >= 0).all()
    assert (sd * (c[j] - o[j]) > 0).all() and (sd * dl[j] > 0).all()                       # mọi nến xác nhận: thân + delta thuận lệnh
    assert (S.s0 > 0).all() and (S.s0 < 30).all() and (S.s0 <= 3 * S.ar20).all()
    assert (np.abs(dl[j]) >= v8.K_DL * P['madl'][j]).all() and (np.abs(dl[j]) < 2 * v8.K_DL * P['madl'][j]).sum() > 20      # 1. cửa delta
    assert (S.ar20 < v8.AR_CAP).all() and (S.ar20 > v8.AR_CAP - 5).sum() > 20                                          # 2. biên độ quá lớn thì đứng ngoài
    rg, tail, body = (h - l)[j], np.where(sd > 0, h[j] - c[j], c[j] - l[j]), np.abs(c - o)[j]
    dot = np.where(sd > 0, P['wb'][j], P['ws'][j]).astype(bool)
    tr, tu, moi = S.is_trap.values, S.tu_xn.values, S.sl_src.values == 'r'
    assert (tail <= .4 * rg + 1e-9).all() and (tail <= rg / 3 + 1e-9)[~tr].all()
    # 4. stop-loss của lệnh bóng trap: luôn sau bóng trap xa nhất của các nến từ nến trap sớm nhất tới nến xác nhận
    assert (S.sl_src.values[tr] == 't').all() and tr.sum() > 3500
    xa = np.array([np.nanmin(P['tsx'][a:b + 1]) - BUF if s > 0 else np.nanmax(P['tbx'][a:b + 1]) + BUF for a, b, s in zip(S.k0_TRAPB.values[tr], j[tr], sd[tr])])
    np.testing.assert_array_equal(S.sl.values[tr], xa)
    sau = np.where(sd > 0, S.sl.values > S.slw.values, S.sl.values < S.slw.values)         # stop-loss nằm trong râu của cụm nến: ngoại lệ của bản 5 – 7 đã bỏ
    assert (sau & tr & (S.und.values == 1)).sum() > 200
    # 5. nến trap tự xác nhận: thân ≥ nửa biên độ hoặc có bóng phe thắng chạm thân
    assert 400 < tu.sum() < tr.sum() and (S.k_TRAPB.values[tu] == j[tu]).all() and (S.gap.values[tu] == 0).all() and not (tu & ~tr).any()
    assert ((body >= .5 * rg - 1e-9) | dot)[tu].all() and (tail <= rg / 3 + 1e-9)[tu].all() and (tu & (body < .5 * rg - 1e-9)).sum() > 150
    # 6. chờ tới 8 nến
    assert S.gap[tr & ~tu].between(1, 8).all() and (S.gap > 5).sum() > 100
    lv = np.where(sd > 0, P['tsx'][S.k_TRAPB.values], P['tbx'][S.k_TRAPB.values])
    assert np.isfinite(lv[tr]).all()
    # 8. retest zone đã phá: luôn có bóng phe thua bị kẹt sau giá đóng trong G_RT nến
    ptr, dp, ds = P['dot_ptr'], P['dot_p'], P['dot_side']
    assert 30 < moi.sum() < 150 and S.is_rtz.values[moi].all() and (S.ten.values[moi] == v8.TEN_RT).all() and (S.kinds.values[moi] == 0).all()
    for q in np.flatnonzero(S.is_rtz.values):
        t = j[q]
        assert any(ds[k] == -sd[q] and sd[q] * (c[t] - dp[k]) >= HALF - 1e-9 for u in range(t - v8.G_RT, t + 1) if P['sess'][u] == P['sess'][t] for k in range(ptr[u], ptr[u + 1]))
    np.testing.assert_array_equal(S.sl.values[moi], S.slw.values[moi])
    assert ((S.nf >= 1) | S.is_stk | moi).all() and np.isin(S.nhom.values[moi], ('zone', 'zone_gt')).mean() > .95       # retest thì đang ghé chính zone đó


@need_cache
def test_that_ung_vien_bong_trap(real):
    """Từng dòng của bảng ứng viên trap_c8 trên dữ liệu thật (lấy mẫu 600 dòng) đúng lời đặc tả: nến xác nhận đầu tiên đạt đủ, kể cả ba nhánh mới."""
    P = real.P
    o, h, l, c, dl, madl = P['o'], P['h'], P['l'], P['c'], P['dl'], P['madl']
    C = v8.trap_c8(P)
    C = C[real.m[C.i_sig.values]].reset_index(drop=True)
    K = v7.k_trap7(P).set_index(['i_key', 'side'])
    winb, wins = v8.win_nen(P)
    dem = np.zeros(4, np.int64)
    r = np.random.default_rng(8)
    for q in r.choice(len(C), 600, replace=False):
        i, j, s = int(C.i_ev[q]), int(C.i_sig[q]), int(C.side[q])
        k = K.loc[(i, s)]
        dot, win = (P['wb'], winb) if s > 0 else (P['ws'], wins)
        rg, tail = h[j] - l[j], (h[j] - c[j]) if s > 0 else (c[j] - l[j])
        assert s * (c[j] - o[j]) > 0 and s * dl[j] > 0 and abs(dl[j]) >= v8.K_DL * madl[j] and 0 <= j - i <= v8.G_TRAP and P['sess'][i] == P['sess'][j]
        assert C.sl[q] == (np.nanmin(P['tsx'][i:j + 1]) - BUF if s > 0 else np.nanmax(P['tbx'][i:j + 1]) + BUF)
        if j == i:                                                               # nến trap tự xác nhận
            assert k.yeu == 0 and tail <= rg / 3 + 1e-9 and (abs(c[j] - o[j]) >= .5 * rg - 1e-9 or dot[j])
            dem[0] += not abs(c[j] - o[j]) >= .5 * rg - 1e-9
            continue
        gan = min(o[i], c[i]) if s > 0 else max(o[i], c[i])                       # mép gần của thân nến trap
        vuot = c[j] > h[i] if s > 0 else c[j] < l[i]
        if not s * (c[j] - k.edge) > 0:                                          # nến xác nhận mạnh
            assert dot[j] and tail <= rg / 3 + 1e-9 and s * (c[j] - gan) > 0
            dem[1] += 1
        assert (win[j] or vuot) and (not k.yeu or vuot)                          # 6a. bên thắng; phía râu ngắn phải đóng vượt hẳn nến trap
        mid = np.arange(i + 1, j)
        if C.und[q]:                                                             # nến trap đã bị thò râu qua: đóng vượt mọi nến từ nến trap
            assert (h[mid] > k.ext).any() if s < 0 else (l[mid] < k.ext).any()
            assert c[j] > h[i:j].max() if s > 0 else c[j] < l[i:j].min()
        qua = (k.ext - c[mid]) if s > 0 else (c[mid] - k.ext)                    # nến giữa đóng cửa vượt râu nến trap bao nhiêu điểm
        assert (qua <= v8.KILL_TOL + 1e-9).all()                                 # 7. chưa nến nào đóng vượt quá 1 điểm
        dem[2] += (qua > 0).any()
        dem[3] += j - i > 5
    assert (dem > [20, 5, 3, 10]).all(), dem


@need_cache
def test_that_ca_kiem(real):
    """15 ca kiểm lấy từ nhận xét trên trang bản 7: 14 ca đạt; ca chưa đạt là lệnh 748 (zone của nó chỉ hết hiệu lực sau nến xác nhận 5 phút)."""
    D, P, S = real.D, real.P, real.S
    kq = r28.xet_ca(D, S)
    assert [c[0][5:] for c, (ok, _) in zip(r28.CA, kq) if not ok] == ['07-01 23:12'] and len(kq) == 15
    assert r28.chuoi_ca(D, S) == r28.chuoi_ca(D, real.T)                                   # bảng đã chấm (bỏ lệnh giờ cấm) cho cùng kết quả
    n = lambda s: r27.nen(D, '2026-' + s)
    off = r28.lech(D, n('07-01 21:36'))
    a = lenh(real, '2026-07-01 21:36', 1)                                                  # lệnh 742: nến xác nhận mạnh ngay sau nến trap, stop-loss dưới bóng trap
    k = n('07-01 21:35')
    assert a.is_trap and a.k_TRAPB == k and a.gap == 1 and a.sl - off == 30212.0 and a.sl_src == 't' and a.nhom == 'zone'
    assert (min(P['o'][k], P['c'][k]) - off, max(P['o'][k], P['c'][k]) - off, P['c'][a.i_sig] - off) == (30214.25, 30236.5, 30228.5) and P['wb'][a.i_sig]
    assert P['l'][a.i_sig] - off == 30203.5 < a.sl - off                                   # nến xác nhận đã quét qua mức stop-loss: đúng như lời "Sl đặt dưới bóng trap"
    assert lenh(real, '2026-07-01 21:37', 1) is None
    j = n('07-01 20:56')                                                                   # lệnh 740: delta −3 trên trung bình 121, biên độ trung bình 40,9 điểm
    assert lenh(real, '2026-07-01 20:56', -1) is None and P['dl'][j] == -3 and round(P['madl'][j]) == 121 and round(P['ar20'][j], 1) == 40.9
    a = lenh(real, '2026-07-02 06:09', -1)                                                 # lệnh 762: nến trap tự xác nhận nhờ bóng sell chạm thân, thân 46 %
    j = a.i_sig
    assert a.tu_xn and a.k_TRAPB == j and P['ws'][j] and .45 < (P['o'][j] - P['c'][j]) / (P['h'][j] - P['l'][j]) < .5 and P['dl'][j] == -69
    assert lenh(real, '2026-07-02 06:11', -1) is None
    a = lenh(real, '2026-07-02 05:44', -1)                                                 # lệnh bỏ lỡ: nến trap 05:36, vào ở nến thứ tám
    assert a.is_trap and a.k_TRAPB == n('07-02 05:36') and a.gap == 8 and a.nhom == 'zone' and a.zv_dc
    a = lenh(real, '2026-07-02 07:46', 1)                                                  # lệnh 768: nến 07:45 đóng dưới đáy nến trap 07:44 đúng 1 điểm
    k = n('07-02 07:44')
    assert a.is_trap and a.is_rtz and a.k_TRAPB == k and P['l'][k] - P['c'][k + 1] == 1.0 and a.ten == 'Bóng trap + ' + v8.TEN_RT
    assert lenh(real, '2026-07-02 07:18', -1) is None                                      # lệnh 766: không có bóng buy nào bị kẹt
    a = lenh(real, '2026-07-01 23:12', 1)                                                  # lệnh 748 còn nằm ở mục Tại zone
    assert a.nhom == 'zone' and not a.zv_gt and a.zv_gt_tu == -1 and a.zv_qua >= bc8.N_QUA
    assert all(lenh(real, s, sd) is not None for s, sd, _ in r28.DE_NGO[:1]) and lenh(real, *r28.DE_NGO[1][:2]) is None      # lệnh 743 còn, lệnh 744 mất
    assert r28.co_lenh(D, S) == '14:06✓ 06:00✓ 07:46✓ 09:16✓ 11:50✓ 12:01✓ 16:00✓ 19:02✓' and r28.con_dung(D, S) == len(r28.DUNG) == 25


@need_cache
def test_that_bo_tung_thay_doi(real):
    """Mỗi ca kiểm cần đúng thay đổi đã ghi ở đầu v8.py: bỏ thay đổi đó thì ca đó hỏng (đo lại bằng r28_ban8.py mục 4). Lệnh 740 bị cả luật 1 lẫn
    luật 2 loại nên phải bỏ cả hai mới thấy lại."""
    D, P, m, N = real.D, real.P, real.m, real.N
    ten = [b for b, _ in r28.BUOC]
    def hong(on):
        S = v8.boi_canh(D, P, v8.signals8(D, P, m, base=real.base, Z=N.Z, **r28.kw_buoc(on)), N)
        return {c[0][11:] for c, (ok, _) in zip(r28.CA, r28.xet_ca(D, S)) if not ok} - {'23:12'}
    bo = lambda *b: hong([x for x in ten if x not in b])
    assert hong(ten) == set() and bo('1') == set() and bo('2') == set() and bo('1', '2') == {'20:56'}
    assert bo('3') == {'21:36'} and bo('4') == {'21:36'} and bo('5') == {'06:09', '06:11'}
    assert bo('6a') == {'05:44'} and bo('6b') == {'05:44'} and bo('7') == {'07:46'} and bo('8') == {'07:18'}
    assert hong([]) == {'20:56', '21:36', '21:37', '05:44', '06:09', '06:11', '07:18', '07:46'}


@need_cache
def test_that_bang_review(real):
    """S = signals8 + bối cảnh; T sắp theo i_sig, không có lệnh giờ cấm; ban8 = các dòng được vào."""
    D, P, m, N, S, T = real.D, real.P, real.m, real.N, real.S, real.T
    S0 = v8.signals8(D, P, m, base=real.base, Z=N.Z)
    pd.testing.assert_frame_equal(S[S0.columns], S0)
    assert (np.diff(T.i_sig) >= 0).all() and (T.moc_cam == '').all() and 0 <= (S.moc_cam == '').sum() - len(T) < 60 and set(S.nhom) == set(bc8.NHOM8)
    x = S.set_index(['i_sig', 'side']).loc[list(zip(T.i_sig, T.side))]
    for k in ('nhom', 'nhom7', 'zv_id', 'zv_vt', 'zv_qua', 'zv_gt', 'ten', 'is_rtz', 'tu_xn', 'nhom6'):
        assert (x[k].values == T[k].values).all()
    y = v8.ban8(D, P, m, N, base=real.base)
    pd.testing.assert_frame_equal(y, S[S.nhom.isin(bc8.VAO8) & (S.moc_cam == '')].drop(columns='moc_cam').reset_index(drop=True))
    assert set(y.nhom) == set(bc8.VAO8) and len(y) > 2000
    S1 = v8.signals8(D, P, m, base=real.base, rtz=False)
    cot = ['is_rtz', 'rtz_zone', 'ten']
    pd.testing.assert_frame_equal(S1.drop(columns=cot), S0[S0.sl_src != 'r'].drop(columns=cot).reset_index(drop=True))
    assert not S1.is_rtz.any() and (S1.rtz_zone == -1).all()


@need_cache
def test_that_khong_nhin_tuong_lai(real):
    """Cắt dữ liệu NGAY SAU nến xác nhận của năm lệnh (tự xác nhận nhờ bóng, nến xác nhận mạnh, chờ quá 5 nến, retest zone, zone đã thành vùng giá
    trị) và tại một điểm ngẫu nhiên: mọi tín hiệu trước đó y hệt, kể cả các cột bối cảnh của bc8."""
    S, P = real.S, real.P
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    r = np.random.default_rng(8)
    full = S.drop(columns='moc_cam')
    j, sd, k = S.i_sig.values, S.side.values, np.maximum(S.k_TRAPB.values, 0)
    pool = (j > 20000) & (j < _dev_end(real.D) - 10)
    tr, tu = S.is_trap.values, S.tu_xn.values
    nho = tu & (np.abs(c - o)[j] < .5 * (h - l)[j] - 1e-9)
    manh = tr & ~tu & ~(sd * (c[j] - np.where(sd > 0, np.maximum(o, c)[k], np.minimum(o, c)[k])) > 0) & (S.k_TRAPB.values == S.k0_TRAPB.values)
    ks = [int(r.choice(j[pool & f])) + 1 for f in (nho, manh, S.gap.values > 5, S.sl_src.values == 'r', S.zv_gt.values)]
    for q in ks + [int(r.integers(20000, _dev_end(real.D) - 10))]:
        d, Pk, M = _cat(real, q)
        want = full[full.i_sig < q].reset_index(drop=True)
        got = v8.boi_canh(d, Pk, v8.signals8(d, Pk, real.m[:q], Z=M.Z), M)
        assert len(want) > 500
        pd.testing.assert_frame_equal(got, want, check_dtype=False)
