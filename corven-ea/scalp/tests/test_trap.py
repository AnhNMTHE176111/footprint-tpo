# -*- coding: utf-8 -*-
"""Test trap.py: ca dựng tay cho từng hàm lõi, đối chiếu với bản Python viết độc lập theo docstring, đối xứng gương,
không nhìn tương lai (cắt cụt / xáo dữ liệu phía sau), và các nến người học chỉ ra ngày 18/06 (bỏ qua nếu thiếu bộ đệm).

Không test nào chấm lệnh trên dữ liệu thật; phần dữ liệu thật chỉ đọc nến của giai đoạn học (DEV)."""
import os
import types

import numpy as np
import pandas as pd
import pytest

import trap
from trap import BUF, data, feat

side = pytest.mark.parametrize('sd', [1, -1], ids=['buy', 'sell'])


# ================================================================ công cụ
class Bars:
    """Bộ nến giả. Mỗi nến (o, h, l, c, delta)."""

    def __init__(self, rows, sess=None):
        a = np.array(rows, float).reshape(-1, 5)
        self.o, self.h, self.l, self.c, self.dl = (a[:, k].copy() for k in range(5))
        self.n = len(a)
        self.sess = np.zeros(self.n, np.int64) if sess is None else np.array(sess, np.int64)
        self.t = np.arange(self.n, dtype=np.int64) * 60
        assert (self.h >= np.maximum(self.o, self.c)).all() and (self.l <= np.minimum(self.o, self.c)).all()

    def mirror(self):
        return Bars(np.c_[-self.o, -self.l, -self.h, -self.c, -self.dl], self.sess)

    def cut(self, k):
        return Bars(np.c_[self.o, self.h, self.l, self.c, self.dl][:k], self.sess[:k])


def flags(n, idx):
    x = np.zeros(n, np.bool_)
    x[list(idx)] = True
    return x


def run_a(b, tb, ts, G=3, clv=0.6, need_body=True, g0=True, first=True):
    return trap._a(b.o, b.h, b.l, b.c, b.dl, b.sess, tb, ts, G, clv, need_body, g0, first)


def play_a(sd, rows, traps, sess=None, **kw):
    """Ca viết theo phía SELL (trap buy ở râu trên); sd = +1 lật gương thành buy. -> [(j, sl theo phía sell, i_trap, n_trap)]"""
    b = Bars(rows, sess)
    f, z = flags(b.n, traps), np.zeros(b.n, np.bool_)
    R = run_a(b, f, z, **kw) if sd < 0 else run_a(b.mirror(), z, f, **kw)
    assert all(r[1] == sd for r in R)
    return [(r[0], -sd * r[2], r[3], r[4]) for r in R]


def zones(n, z=None):
    """z = {nến: (lo, hi)} -> (cờ, lo, hi)."""
    k, lo, hi = np.zeros(n, np.bool_), np.full(n, np.nan), np.full(n, np.nan)
    for i, (a, c) in (z or {}).items():
        k[i], lo[i], hi[i] = True, a, c
    return k, lo, hi


def run_b(b, zb, zs, look=20, Gb=2, clv=0.6, j0=0):
    return trap._b(b.o, b.h, b.l, b.c, b.dl, b.sess, *zb, *zs, look, Gb, clv, j0)


def play_b(sd, rows, z, sess=None, **kw):
    """Ca viết theo phía BUY; sd = −1 lật gương. -> [(j, sl, sl_c, z, t)] đổi lại về phía buy."""
    b = Bars(rows, sess)
    if sd > 0:
        R = run_b(b, zones(b.n, z), zones(b.n), **kw)
    else:
        R = run_b(b.mirror(), zones(b.n), zones(b.n, {i: (-hi, -lo) for i, (lo, hi) in z.items()}), **kw)
    assert all(r[1] == sd for r in R)
    return [(r[0], sd * r[2], sd * r[3], r[4], r[5]) for r in R]


# ================================================================ _bar_dots
def dots_of(o, c, dots=(), bigs=()):
    """Một nến; dots / bigs = [(giá, phía, cỡ)]."""
    f = lambda x, k, t=float: np.array([r[k] for r in x], t)
    P = lambda x: np.array([0, len(x)], np.int64)
    r = trap._bar_dots(np.array([float(o)]), np.array([float(c)]),
                       P(dots), f(dots, 0) * 4, f(dots, 1, np.int64), f(dots, 2),
                       P(bigs), f(bigs, 0) * 4, f(bigs, 1, np.int64), f(bigs, 2))
    return dict(zip(('tb', 'ts', 'bb', 'bs', 'gb', 'gs'), (float(x[0]) for x in r)))


H = trap.HALF


@pytest.mark.parametrize('oc', [(100, 102), (102, 100)], ids=['nến tăng', 'nến giảm'])
@pytest.mark.parametrize('p, trapped', [(105, True), (102 + H, True), (102 + H - 0.25, False), (102, False), (101, False), (95, False)],
                         ids=['trọn trong râu', 'đáy hàng = đỉnh thân', 'lấn thân 1 tick', 'giữa hàng ở đỉnh thân', 'trong thân', 'râu dưới'])
def test_bong_buy(oc, p, trapped):
    r = dots_of(*oc, dots=[(p, 1, 30)])
    assert (r['tb'], r['bb']) == ((30, 0) if trapped else (0, 30))
    assert r['ts'] == r['bs'] == r['gb'] == r['gs'] == 0


@pytest.mark.parametrize('oc', [(100, 102), (102, 100)], ids=['nến tăng', 'nến giảm'])
@pytest.mark.parametrize('p, trapped', [(97, True), (100 - H, True), (100 - H + 0.25, False), (100, False), (101, False), (105, False)])
def test_bong_sell(oc, p, trapped):
    r = dots_of(*oc, dots=[(p, -1, 30)])
    assert (r['ts'], r['bs']) == ((30, 0) if trapped else (0, 30))
    assert r['tb'] == r['bb'] == r['gb'] == r['gs'] == 0


def test_bong_lay_cai_lon_nhat_tung_nhom():
    r = dots_of(100, 102, dots=[(104, 1, 10), (106, 1, 25), (108, 1, 15), (101, 1, 40), (101, 1, 12), (98, -1, 7), (96, -1, 9)])
    assert r == dict(tb=25, ts=9, bb=40, bs=0, gb=0, gs=0)


@pytest.mark.parametrize('p, sd, gb, gs', [(103, 1, 5, 0), (102.25, 1, 5, 0), (102, 1, 0, 0), (101.75, 1, 0, 0), (99, 1, 0, 0),
                                           (99, -1, 0, 5), (99.75, -1, 0, 5), (100, -1, 0, 0), (100.25, -1, 0, 0), (103, -1, 0, 0)])
def test_vong_lenh_lon(p, sd, gb, gs):
    """Vòng to so bằng ĐÚNG giá của nó và phải nằm HẲN ngoài thân; đứng ngay mép thân thì không tính là trong râu."""
    r = dots_of(100, 102, bigs=[(p, sd, 5)])
    assert (r['gb'], r['gs']) == (gb, gs)
    assert r['tb'] == r['ts'] == r['bb'] == r['bs'] == 0


def test_bong_cua_nen_nao_o_nen_do():
    r = trap._bar_dots(np.array([100., 100, 100]), np.array([102., 102, 102]), np.array([0, 1, 1, 2]), np.array([105., 95]) * 4,
                       np.array([1, -1]), np.array([11., 12]), np.zeros(4, np.int64), np.zeros(0), np.zeros(0, np.int64), np.zeros(0))
    np.testing.assert_array_equal(r[0], [11, 0, 0])
    np.testing.assert_array_equal(r[1], [0, 0, 12])


# ================================================================ _conf
def conf(sd, row, clv=0.6):
    b = Bars([row])
    b = b if sd > 0 else b.mirror()
    return bool(trap._conf(b.o, b.h, b.l, b.c, b.dl, 0, sd, clv))


@side
@pytest.mark.parametrize('row, ok', [
    ((101, 110, 100, 108, 5), True),
    ((108, 110, 100, 108, 5), False),       # thân bằng 0
    ((109, 110, 100, 108, 5), False),       # thân ngược
    ((101, 110, 100, 108, 0), False),       # delta 0
    ((101, 110, 100, 108, -5), False),      # delta ngược
    ((101, 110, 100, 106, 5), True),        # đóng đúng 60 %
    ((101, 110, 100, 105.75, 5), False),    # thiếu một tick
    ((100, 100, 100, 100, 5), False),       # biên độ 0
])
def test_conf(sd, row, ok):
    assert conf(sd, row) is ok


@side
def test_conf_sai_phia(sd):
    b = Bars([(101, 110, 100, 108, 5)])
    b = b if sd > 0 else b.mirror()
    assert not trap._conf(b.o, b.h, b.l, b.c, b.dl, 0, -sd, 0.0)


# ================================================================ _a (viết theo phía sell)
T0 = (100, 110, 99, 102, 5)                 # nến trap: râu trên tới 110, thân 100–102, không tự xác nhận
MID = (102, 105, 100, 102, 0)               # nến giữa, không vượt râu
CF = (102, 103, 94, 95, -5)                 # nến xác nhận sell, đóng dưới thân nến trap
SLA = 110 + BUF


@side
@pytest.mark.parametrize('gap', [1, 2, 3])
def test_a_trong_G(sd, gap):
    assert play_a(sd, [T0] + [MID] * (gap - 1) + [CF], [0]) == [(gap, SLA, 0, 1)]


@side
def test_a_ngoai_G(sd):
    assert play_a(sd, [T0] + [MID] * 3 + [CF], [0]) == []
    assert play_a(sd, [T0, MID, CF], [0], G=1) == []


@side
def test_a_khong_co_trap(sd):
    assert play_a(sd, [T0, CF], []) == []


def test_a_trap_sai_phia():
    b = Bars([T0, CF])
    assert run_a(b, flags(2, []), flags(2, [0])) == []      # trap sell không cho lệnh sell


@side
def test_a_nen_trap_tu_xac_nhan(sd):
    rows = [MID, (102, 110, 94, 95, -5)]
    assert play_a(sd, rows, [1]) == [(1, SLA, 1, 1)]
    assert play_a(sd, rows, [1], g0=False) == []


@side
def test_a_nen_giua_vuot_rau(sd):
    f = lambda hi: [T0, (102, hi, 100, 102, 0), CF]
    assert play_a(sd, f(110.25), [0]) == []
    assert play_a(sd, f(110), [0]) == [(2, SLA, 0, 1)]      # bằng râu thì chưa vượt


@side
def test_a_dong_vuot_than(sd):
    f = lambda c: [T0, (102, 103, c - 1, c, -5)]
    assert play_a(sd, f(100), [0], clv=0.5) == []           # đúng mép thân: chưa vượt
    assert play_a(sd, f(99.75), [0], clv=0.5) == [(1, SLA, 0, 1)]
    assert play_a(sd, f(100), [0], clv=0.5, need_body=False) == [(1, SLA, 0, 1)]


@side
def test_a_chua_vuot_than_thi_nen_sau_van_dung_duoc(sd):
    yeu = (102, 103, 100, 100.5, -5)
    assert play_a(sd, [T0, yeu, CF], [0]) == [(2, SLA, 0, 1)]


@side
def test_a_nen_xac_nhan_lap_cuc_tri_xa_hon(sd):
    assert play_a(sd, [T0, (102, 112.5, 90, 91, -5)], [0]) == [(1, 112.5 + BUF, 0, 1)]


@side
def test_a_first(sd):
    rows = [T0, CF, (95, 96, 89, 90, -5)]
    assert play_a(sd, rows, [0]) == [(1, SLA, 0, 1)]
    assert play_a(sd, rows, [0], first=False) == [(1, SLA, 0, 1), (2, SLA, 0, 1)]


@side
def test_a_hai_trap(sd):
    gan = (102, 108, 99, 101, 5)
    assert play_a(sd, [T0, gan, CF], [0, 1]) == [(2, SLA, 0, 2)]                       # trap xa cao hơn: SL và nến trap đều là trap xa
    cao = (102, 115, 99, 101, 5)
    assert play_a(sd, [T0, cao, CF], [0, 1]) == [(2, 115 + BUF, 1, 1)]                 # trap sau cao hơn: trap trước đã hỏng
    assert play_a(sd, [T0, gan, CF, (95, 96, 89, 90, -5)], [0, 1]) == [(2, SLA, 0, 2)]  # cả hai trap đều đã dùng
    bang = (102, 110, 99, 101, 5)
    assert play_a(sd, [T0, bang, CF], [0, 1]) == [(2, SLA, 1, 2)]                      # râu bằng nhau: lấy nến trap gần hơn
    tu = (102, 112, 94, 95, -5)                                                        # nến xác nhận cũng là trap, râu xa nhất
    assert play_a(sd, [T0, MID, tu], [0, 2]) == [(2, 112 + BUF, 2, 2)]


@side
def test_a_doi_phien(sd):
    assert play_a(sd, [T0, CF], [0], sess=[0, 1]) == []
    assert play_a(sd, [T0, MID, CF], [0], sess=[0, 1, 1]) == []
    assert play_a(sd, [MID, T0, CF], [1], sess=[0, 1, 1]) == [(2, SLA, 1, 1)]


# ================================================================ _b (viết theo phía buy; vùng 100–102)
Z = {0: (100, 102)}
AW = (110, 112, 108, 110, 0)                # chưa về vùng
TS = (104, 105, 101, 103, -3)               # test, chưa xác nhận
OK = (103, 108, 102.5, 107, 5)              # xác nhận buy


@side
def test_b_test_ngay_nen_sau(sd):
    assert play_b(sd, [AW, (103, 108, 101, 107, 5)], Z) == [(1, 101 - BUF, 101 - BUF, 0, 1)]


@side
def test_b_nen_tao_vung_khong_phai_nen_test(sd):
    assert play_b(sd, [(103, 108, 101, 107, 5), AW, AW], Z) == []


@side
def test_b_nen_cham_dau_tien(sd):
    f = lambda lo: [AW, AW, (104, 105, lo, 103, -3), OK]
    assert play_b(sd, f(102), Z) == [(3, 102 - BUF, 102.5 - BUF, 0, 2)]       # chạm đúng mép gần
    assert play_b(sd, f(102.25), Z) == []                                    # thiếu một tick; OK cũng không chạm


@side
def test_b_look(sd):
    rows = [AW] * 5 + [(103, 108, 101, 107, 5)]
    assert len(play_b(sd, rows, Z, look=5)) == 1
    assert play_b(sd, rows, Z, look=4) == []


@side
def test_b_vung_chet(sd):
    f = lambda c: [AW, (104, 105, 98, c, -3), OK]
    assert play_b(sd, f(99.75), Z) == []
    assert play_b(sd, f(100), Z) == [(2, 98 - BUF, 102.5 - BUF, 0, 1)]        # đóng đúng mép xa: còn sống


@side
@pytest.mark.parametrize('k', [1, 2, 3])
def test_b_Gb(sd, k):
    rows = [AW, TS] + [(103, 104, 102.5, 103, 0)] * (k - 1) + [OK]
    assert play_b(sd, rows, Z) == ([(1 + k, 101 - BUF, 102.5 - BUF, 0, 1)] if k <= 2 else [])


@side
def test_b_sl_qua_rau_xa_nhat(sd):
    rows = [AW, TS, (103, 104, 99, 102, -1), OK]
    assert play_b(sd, rows, Z) == [(3, 99 - BUF, 102.5 - BUF, 0, 1)]


@side
def test_b_mot_vung_mot_tin_hieu(sd):
    assert len(play_b(sd, [AW, TS, OK, OK], Z)) == 1


@side
def test_b_doi_phien(sd):
    assert play_b(sd, [AW, TS, OK], Z, sess=[0, 1, 1]) == []
    assert play_b(sd, [AW, TS, OK], Z, sess=[0, 0, 1]) == []


@side
def test_b_nen_test_khong_tu_xac_nhan(sd):
    """j0 = 1 (bản 2): nến test dù đóng mạnh thuận lệnh cũng không là nến xác nhận; phải chờ nến sau. Stop-loss vẫn tính cả râu nến test."""
    tu = (104, 108, 101, 107, 5)                # chạm vùng 100–102 rồi đóng mạnh lên
    assert play_b(sd, [AW, tu], Z) == [(1, 101 - BUF, 101 - BUF, 0, 1)]
    assert play_b(sd, [AW, tu], Z, j0=1) == []
    assert play_b(sd, [AW, tu, OK], Z, j0=1) == [(2, 101 - BUF, 102.5 - BUF, 0, 1)]


@side
def test_b_vung_chet_tu_luc_sinh(sd):
    """Nến tạo vùng đóng dưới mép xa của vùng buy ⇒ không có vùng để test lại."""
    chet = (110, 112, 98, 99.75, 0)
    song = (110, 112, 98, 100, 0)
    assert play_b(sd, [chet, TS, OK], Z) == []
    assert len(play_b(sd, [song, TS, OK], Z)) == 1


@side
def test_setup_b_gop_nhieu_vung(sd):
    """Hai vùng cùng nến xác nhận -> một dòng: vùng mới nhất kèm nến test CỦA CHÍNH NÓ, stop-loss xa nhất trong các vùng."""
    b = Bars([AW, AW, (106, 107, 103, 105, -3), (105, 106, 100.5, 104, -3), OK])
    z = {0: (102, 104), 1: (100, 101)}      # vùng 0 test ở nến 2, vùng 1 test ở nến 3
    b, zb, zs = (b, zones(5, z), zones(5)) if sd > 0 else (b.mirror(), zones(5), zones(5, {i: (-y, -x) for i, (x, y) in z.items()}))
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, zB=zb[0], zB_lo=zb[1], zB_hi=zb[2], zS=zs[0], zS_lo=zs[1], zS_hi=zs[2])
    S = trap.setup_b(P)
    assert len(S) == 1
    r = S.iloc[0]
    assert (r.i_sig, r.side, r.i_zone, r.i_test, r.gap, r.kind) == (4, sd, 1, 3, 1, 'B')
    assert sd * r.sl == 100.5 - BUF and sd * r.sl_c == 102.5 - BUF


@side
def test_setup_b_vung_cu_co_stop_xa_hon(sd):
    """Vùng cũ test ở nến 2 (râu tới 99), vùng mới sinh ở nến 2 và test ở nến 3 (râu tới 100,5): giữ vùng mới + nến test của nó,
    nhưng stop-loss lấy cái xa hơn (của vùng cũ)."""
    b = Bars([AW, AW, (106, 107, 99, 105, -3), (105, 106, 100.5, 104, -3), OK])
    z = {0: (102, 104), 2: (100, 101)}
    b, zb, zs = (b, zones(5, z), zones(5)) if sd > 0 else (b.mirror(), zones(5), zones(5, {i: (-y, -x) for i, (x, y) in z.items()}))
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, zB=zb[0], zB_lo=zb[1], zB_hi=zb[2], zS=zs[0], zS_lo=zs[1], zS_hi=zs[2])
    S = trap.setup_b(P)
    assert len(S) == 1
    r = S.iloc[0]
    assert (r.i_sig, r.side, r.i_zone, r.i_test, r.gap) == (4, sd, 2, 3, 1)
    assert sd * r.sl == 99 - BUF and sd * r.sl_c == 102.5 - BUF


# ================================================================ dữ liệu ngẫu nhiên
def random_bars(seed, n=400):
    r = np.random.default_rng(seed)
    c = np.cumsum(r.integers(-8, 9, n)) / 4 + 100
    o = np.r_[100.0, c[:-1]] + r.integers(-1, 2, n) / 4
    h = np.maximum(o, c) + r.integers(0, 9, n) / 4
    l = np.minimum(o, c) - r.integers(0, 9, n) / 4
    return Bars(np.c_[o, h, l, c, r.integers(-20, 21, n)], np.cumsum(r.random(n) < 0.02)), r


def random_traps(b, r, p=0.35):
    return r.random(b.n) < p, r.random(b.n) < p


def random_zones(b, r, p=0.15):
    def one(sd):
        a = (b.l if sd > 0 else b.h - 1.5) + r.integers(-4, 9, b.n) / 4
        w = r.integers(4, 9, b.n) / 4
        return r.random(b.n) < p, a, a + w
    return one(1), one(-1)


def conf_ref(b, j, sd, clv):
    lo, hi = (b.l[j], b.h[j])
    if hi <= lo or np.sign(b.c[j] - b.o[j]) != sd or np.sign(b.dl[j]) != sd:
        return False
    return (b.c[j] - lo if sd > 0 else hi - b.c[j]) >= clv * (hi - lo) - 1e-9


def ref_a(b, tb, ts, G=3, clv=0.6, need_body=True, g0=True, first=True):
    """Viết lại theo docstring, không nhìn cách làm của bản numba: SL qua râu xa nhất của MỌI nến từ trap xa nhất tới nến xác nhận."""
    out, used = [], set()
    for j in range(b.n):
        for sd in (1, -1):
            if not conf_ref(b, j, sd, clv):
                continue
            far = (lambda a, z: b.l[a:z].min()) if sd > 0 else (lambda a, z: b.h[a:z].max())
            ok = []
            for i in range(max(0, j - G), j + 1):
                if not (ts if sd > 0 else tb)[i] or b.sess[i] != b.sess[j] or (first and (sd, i) in used):
                    continue
                if i == j:
                    if g0:
                        ok.append(i)
                    continue
                if j > i + 1 and sd * (far(i + 1, j) - far(i, i + 1)) < 0:
                    continue
                edge = max(b.o[i], b.c[i]) if sd > 0 else min(b.o[i], b.c[i])
                if need_body and not sd * (b.c[j] - edge) > 0:
                    continue
                ok.append(i)
            if ok:
                used |= {(sd, i) for i in ok}
                w = [(b.l[i], -i) if sd > 0 else (-b.h[i], -i) for i in ok]      # râu xa nhất; bằng nhau thì nến gần hơn
                out.append((j, sd, far(min(ok), j + 1) - sd * BUF, ok[w.index(min(w))], len(ok)))
    return out


def ref_b(b, zb, zs, look=20, Gb=2, clv=0.6, j0=0):
    out = []
    for z in range(b.n):
        for sd, (k, lo, hi) in ((1, zb), (-1, zs)):
            if not k[z] or (b.c[z] < lo[z] if sd > 0 else b.c[z] > hi[z]):      # nến tạo vùng đóng xuyên mép xa: không có vùng
                continue
            same = [i for i in range(z + 1, min(z + look, b.n - 1) + 1) if b.sess[i] == b.sess[z]]
            t = next((i for i in same if (b.l[i] <= hi[z] if sd > 0 else b.h[i] >= lo[z])), None)
            if t is None:
                continue
            for j in range(t, min(t + Gb, b.n - 1) + 1):
                if b.sess[j] != b.sess[z] or (b.c[j] < lo[z] if sd > 0 else b.c[j] > hi[z]):
                    break
                if j >= t + j0 and conf_ref(b, j, sd, clv):
                    e = b.l[t:j + 1].min() if sd > 0 else b.h[t:j + 1].max()
                    out.append((j, sd, e - sd * BUF, (b.l[j] if sd > 0 else b.h[j]) - sd * BUF, z, t))
                    break
    return out


CFG_A = [dict(), dict(first=False), dict(G=1), dict(G=5, need_body=False), dict(g0=False), dict(clv=0.8, first=False)]
CFG_B = [dict(), dict(look=3, Gb=0), dict(Gb=5, clv=0.5), dict(j0=1), dict(Gb=4, j0=1)]
SEEDS = range(6)


@pytest.mark.parametrize('kw', CFG_A, ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_a_doi_chieu(seed, kw):
    b, r = random_bars(seed)
    tb, ts = random_traps(b, r)
    R = run_a(b, tb, ts, **kw)
    assert len(R) > 5
    assert R == ref_a(b, tb, ts, **kw)


@pytest.mark.parametrize('kw', CFG_B, ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_b_doi_chieu(seed, kw):
    b, r = random_bars(seed)
    zb, zs = random_zones(b, r)
    R = run_b(b, zb, zs, **kw)
    assert len(R) > 3
    assert R == ref_b(b, zb, zs, **kw)


@pytest.mark.parametrize('seed', SEEDS)
def test_guong(seed):
    b, r = random_bars(seed)
    m = b.mirror()
    tb, ts = random_traps(b, r)
    flip = lambda R: sorted((x[0], -x[1], -x[2]) + tuple(x[3:]) for x in R)
    assert sorted(run_a(m, ts, tb)) == flip(run_a(b, tb, ts))
    zb, zs = random_zones(b, r)
    neg = lambda z: (z[0], -z[2], -z[1])
    flip_b = lambda R: sorted((x[0], -x[1], -x[2], -x[3], x[4], x[5]) for x in R)
    assert sorted(run_b(m, neg(zs), neg(zb))) == flip_b(run_b(b, zb, zs))


@pytest.mark.parametrize('seed', SEEDS)
def test_khong_nhin_tuong_lai_a_b(seed):
    b, r = random_bars(seed)
    tb, ts = random_traps(b, r)
    zb, zs = random_zones(b, r)
    for kw in CFG_A:
        full = run_a(b, tb, ts, **kw)
        for k in r.integers(2, b.n, 12):
            assert run_a(b.cut(k), tb[:k], ts[:k], **kw) == [x for x in full if x[0] < k]
    for kw in CFG_B:
        full = run_b(b, zb, zs, **kw)
        for k in r.integers(2, b.n, 12):
            cut = lambda z: tuple(x[:k] for x in z)
            assert run_b(b.cut(k), cut(zb), cut(zs), **kw) == [x for x in full if x[0] < k]


# ================================================================ score
def sig(*rows):
    return pd.DataFrame(rows, columns=['i_sig', 'side', 'sl'])


Q = (100, 100.5, 99.5, 100, 0)


@side
def test_score_do_tu_gia_mo_nen_ke(sd):
    """Đóng 100, nến kế mở 101, SL 97 ⇒ s = 4 (không phải 3), đích 109."""
    b = Bars([Q, (101, 103, 100, 102, 0), (102, 109, 101, 108, 0), Q])
    S = sig((0, sd, sd * 97.0))
    T = trap.score(b if sd > 0 else b.mirror(), S)
    r = T.iloc[0]
    assert (r.s, sd * r.fill, r.i_fill, r.res_p, r.res_o, r.i_exit_p) == (4, 101, 1, 1, 1, 2)
    assert r.pnl_p == 8 and r.R_p == pytest.approx((8 - trap.COST) / 4)
    assert r.fill - sd * r.s == r.sl


@side
def test_score_cham_dung_stop_loss(sd):
    f = lambda lo: Bars([Q, (101, 103, lo, 102, 0), Q])
    go = lambda b: trap.score(b if sd > 0 else b.mirror(), sig((0, sd, sd * 97.0))).iloc[0]
    a = go(f(97))
    assert a.res_p == a.res_o == 2 and a.pnl_p == -4 and a.R_p == pytest.approx(-(4 + trap.COST) / 4)
    assert go(f(97.25)).res_p == 4


@side
def test_score_loc_khoang_stop(sd):
    b = Bars([Q] * 60)
    b = b if sd > 0 else b.mirror()
    S = sig(*[(i * 5, sd, sd * x) for i, x in enumerate((98.25, 98.0, 100.0, 103.0, np.nan, -np.inf, 95.0))])
    k = lambda **kw: trap.score(b, S, one=False, **kw).i_sig.tolist()
    assert k() == [5, 30]
    assert k(smin=0.0) == [0, 5, 30]        # s = 0 / âm không bao giờ thành lệnh
    assert k(smax=2.0) == [5]


def test_score_nen_cuoi_va_doi_phien():
    b = Bars([Q] * 4, sess=[0, 0, 1, 1])
    assert trap.score(b, sig((1, 1, 97.0), (3, 1, 97.0)), one=False).empty


def test_score_mot_vi_the():
    """Lệnh đầu vào ở nến 1, thoát ở nến 3: bỏ tín hiệu nến 1, 2; nhận tín hiệu ở đúng nến thoát (khớp nến 4)."""
    b = Bars([Q, Q, Q, (100, 100.5, 96, 99, 0)] + [Q] * 6)
    S = sig((3, -1, 104.0), (2, 1, 97.0), (0, 1, 97.0), (1, -1, 104.0))      # cố ý xáo thứ tự
    T = trap.score(b, S, max_bars=3)
    assert T.i_sig.tolist() == [0, 3] and T.side.tolist() == [1, -1]
    assert (T.i_fill.values[1:] > T.i_exit_p.values[:-1]).all()
    assert len(trap.score(b, S, max_bars=3, one=False)) == 4


def test_score_cot_theo_dung_dong():
    b = Bars([Q] * 20)
    S = sig((9, 1, 97.0), (4, 1, 99.0), (0, 1, 96.0))
    S['nhan'] = ['c', 'b', 'a']
    T = trap.score(b, S, one=False)
    assert T.nhan.tolist() == ['a', 'c'] and T.sl.tolist() == [96, 97]


# ================================================================ features trên dữ liệu giả
F_KEYS = (['rng', 'ar5', 'ar20', 'ar60', 'body', 'clv', 'lw', 'uw', 'v_rel', 'run', 'lo_bid', 'hi_ask', 'lo_ask', 'hi_bid', 'mod_ny', 'vw_z',
           'vw_slope30', 'atr60', 'sesspos', 'sess_w', 'lvl_up', 'lvl_dn', 'rn25_up', 'rn25_dn', 'rn100_up', 'rn100_dn']
          + [f'ret{k}' for k in feat.RET_K] + [f'{a}{k}' for a in ('hi', 'lo') for k in feat.EXT_K] + [f'd{k}' for k in (1, 3, 5, 15)]
          + [f'fp_{k}' for k in ('nrows', 'poc_pos', 'nB', 'nS', 'stkB', 'stkS', 'mean_bid_row', 'mean_ask_row', 'bidBot2', 'askTop2')]
          + [f'{a}_{m}' for a in ('tr', 'swpos') for m, _ in feat.TRENDS])


def make_P(b, r):
    n = b.n
    big = lambda: np.where(r.random(n) < 0.35, r.integers(9, 60, n), 0).astype(float)
    rng = b.h - b.l
    P = dict(n=n, t=b.t, o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, v=r.integers(20, 200, n).astype(float), sess=b.sess,
             uw=b.h - np.maximum(b.o, b.c), lw=np.minimum(b.o, b.c) - b.l, rng=rng,
             ar20=pd.Series(rng).rolling(20, min_periods=1).mean().values + 0.25, cvd=data.session_cvd(b.dl, b.sess))
    P.update({k: big() for k in ('tb', 'ts', 'bb', 'bs', 'gb', 'gs')})
    return P


def splice(a, z, k):
    return {q: np.r_[a[q][:k], z[q][k:]] if isinstance(a[q], np.ndarray) else a[q] for q in a}


def check_unchanged(X, Y):
    free = {'s', 's_rel'}                   # theo thiết kế dùng giá mở nến kế (giá khớp)
    for q in X.columns:
        if q not in free:
            np.testing.assert_array_equal(X[q].values, Y[q].values, err_msg=q)


@pytest.mark.parametrize('seed', SEEDS)
def test_features_khong_nhin_tuong_lai(seed, monkeypatch):
    """Xáo MỌI mảng đầu vào sau nến k−1: biến của tín hiệu i_sig < k không đổi. Các cột lấy từ feat.signed chỉ được kiểm là
    "đọc đúng tại nến ≤ i_sig"; bản thân feat / ctx có nhìn tương lai không thì xem test_du_lieu_that_cat_cut."""
    b, r = random_bars(seed)
    b2, r2 = random_bars(seed + 100)
    P, P2 = make_P(b, r), make_P(b2, r2)
    F, F2 = ({k: q.normal(size=b.n) for k in F_KEYS} for q in (r, r2))
    S = trap.setup_a(P, src='any')
    X = None
    n1 = 0
    monkeypatch.setattr(feat, 'load', lambda D: F)
    X = trap.features(b, P, S)
    n1 = int(X.div1.sum() + X.div2.sum())
    assert n1 > 0
    for k in r.integers(60, b.n, 8):
        Pk = splice(P, P2, k)
        Fk = splice(F, F2, k)
        Dk = types.SimpleNamespace(n=b.n, o=Pk['o'])
        s = S[S.i_sig < k].reset_index(drop=True)
        monkeypatch.setattr(feat, 'load', lambda D: Fk)
        check_unchanged(X.iloc[:len(s)] if (S.i_sig.values[:len(s)] == s.i_sig.values).all() else None, trap.features(Dk, Pk, s))


def test_features_div1_va_wick(monkeypatch):
    """Đỉnh cụm cao hơn đỉnh trước, đỉnh CVD thấp hơn ⇒ div1 sell; lật gương ⇒ div1 buy."""
    rows = [(100, 101, 99, 100, 0)] * 5 + [(100, 105, 99, 101, 50)] + [(100, 101, 99, 100, -5)] * 6 + [(100, 107, 99, 100.5, 5), (100, 101, 95, 95.5, -5)]
    for sd in (-1, 1):
        for d_trap, want in ((5, True), (60, False)):
            rr = list(rows); rr[12] = rr[12][:4] + (d_trap,)
            b = Bars(rr)
            b = b if sd < 0 else b.mirror()
            P = make_P(b, np.random.default_rng(0))
            monkeypatch.setattr(feat, 'load', lambda D: {k: np.zeros(b.n) for k in F_KEYS})
            S = pd.DataFrame(dict(i_sig=[13], side=[sd], sl=[-sd * 108.0], i_trap=[12]))
            x = trap.features(b, P, S).iloc[0]
            assert bool(x.div1) is want
            assert x.wick == 6.5 and x.since == 12
            assert x.s0_rel == pytest.approx((108 - 95.5) / P['ar20'][13])


def _feat1(b, i_trap, i_sig, sd, monkeypatch, **kw):
    P = make_P(b, np.random.default_rng(0))
    monkeypatch.setattr(feat, 'load', lambda D: {k: np.zeros(b.n) for k in F_KEYS})
    S = pd.DataFrame(dict(i_sig=[i_sig], side=[sd], sl=[-sd * 200.0], i_trap=[i_trap]))
    return trap.features(b, P, S, **kw).iloc[0]


N0 = (100, 101, 99, 100, 0)


@side
def test_div1_phai_la_cuc_tri_moi(sd, monkeypatch):
    """Đỉnh cũ 105 (CVD cao). Cụm trap lên 107, CVD thấp hơn ⇒ phân kỳ; nhưng nếu một trong 2 nến sát nến trap đã lên 108
    (cao hơn cụm) thì cụm không phải đỉnh mới ⇒ không phân kỳ. Nến sát lên 106,75 (thấp hơn cụm) thì vẫn là phân kỳ."""
    def rows(near_hi):
        return ([N0] * 5 + [(100, 105, 99, 101, 50)] + [(100, 101, 99, 100, -5)] * 5 + [(100, near_hi, 99, 100, -5)]
                + [(100, 107, 99, 100.5, 5), (100, 101, 95, 95.5, -5)])
    for near_hi, want in ((101, True), (106.75, True), (107, False), (108, False)):
        b = Bars(rows(near_hi))
        x = _feat1(b if sd < 0 else b.mirror(), 12, 13, sd, monkeypatch)
        assert bool(x.div1) is want, near_hi
        assert not x.div2


@side
def test_div1_cvd_dau_phien_tinh_tu_0(sd, monkeypatch):
    """Phiên trước kết thúc với CVD rất cao. Đỉnh cũ là nến ĐẦU phiên mới (delta −10 ⇒ đỉnh CVD của nó là 0, không phải số
    của phiên trước). Cụm trap: CVD −14 → đỉnh −14 < 0 ⇒ phân kỳ. Nếu lấy nhầm CVD phiên trước làm mốc mở nến thì kết quả
    vẫn đúng ở ca này, nên thêm ca đối chứng: cụm trap có đỉnh CVD +3 (> 0) ⇒ KHÔNG phân kỳ (lấy nhầm 500 thì lại ra phân kỳ)."""
    truoc = [(100, 101, 99, 100, 250)] * 2
    for d_trap, want in ((1, True), (18, False)):
        sau = [(100, 105, 99, 100, -10)] + [(100, 101, 99, 100, -1)] * 5 + [(100, 107, 99, 100.5, d_trap), (100, 101, 95, 95.5, -5)]
        b = Bars(truoc + sau, sess=[0, 0] + [1] * len(sau))
        x = _feat1(b if sd < 0 else b.mirror(), 8, 9, sd, monkeypatch)
        assert bool(x.div1) is want, d_trap


@side
def test_prev_swing_bo_nen_sat_va_phien_truoc(sd):
    b = Bars([(100, 120, 99, 100, 0), N0, (100, 104, 99, 100, 0), N0, (100, 109, 99, 100, 0), (100, 111, 99, 100, 0), N0], sess=[0, 1, 1, 1, 1, 1, 1])
    b = b if sd < 0 else b.mirror()
    P = dict(h=b.h, l=b.l, sess=b.sess)
    assert trap._prev_swing(P, 6, sd, 60, 3) == 2          # nến 4, 5 sát nến 6 bị bỏ; nến 0 thuộc phiên trước
    assert trap._prev_swing(P, 6, sd, 60, 2) == 4
    assert trap._prev_swing(P, 3, sd, 60, 3) == -1         # chỉ còn nến của phiên trước
    assert trap._prev_swing(P, 6, sd, 3, 3) == 3           # cửa sổ 3 nến, bỏ 2 nến sát: chỉ còn nến 3


def test_luat_bo_15_phut_dau_phien_my_theo_gio_vao_lenh(monkeypatch):
    """Lọc theo phút của nến VÀO lệnh (nến kế nến tín hiệu): tín hiệu 09:29 (vào 09:30) và 09:43 (vào 09:44) bị bỏ;
    tín hiệu 09:28 (vào 09:29) và 09:44 (vào 09:45) được giữ. Lệnh có stop-loss quá 3 lần biên độ cũng bị bỏ."""
    import luat_trap
    mod = np.array([568, 569, 583, 584, 600, 600])
    s0 = np.array([1, 1, 1, 1, 3.0, 3.01])
    n = len(mod)
    S = pd.DataFrame(dict(i_sig=np.arange(n), side=1, sl=0.0, i_trap=np.arange(n)))
    monkeypatch.setattr(trap, 'setup_a', lambda P, **kw: S.copy())
    monkeypatch.setattr(trap, 'features', lambda D, P, S, **kw: pd.DataFrame(dict(mod_ny=mod, s0_rel=s0)))
    R = luat_trap.signals(None, None, np.ones(n, bool))
    assert R.i_sig.tolist() == [0, 3, 4]


# ================================================================ dữ liệu thật (bỏ qua nếu thiếu bộ đệm)
def _cache_ok():
    out = os.path.join(data.OUT_DIR, 'NQ')
    return (all(os.path.exists(os.path.join(data.CACHE_IN['NQ'], f)) for f in ('m1.npz', 'meta.json'))
            and all(os.path.exists(os.path.join(out, f)) for f in ('ctx.npz', 'scalp_bars.npz', 'scalp_bong.npz')))


need_cache = pytest.mark.skipif(not _cache_ok(), reason='thiếu bộ đệm NQ')


@pytest.fixture(scope='module')
def real():
    D = data.load('NQ')
    return D, trap.prep(D)


@pytest.fixture(scope='module')
def real_signals(real):
    _, P = real
    return trap.setup_a(P, first=False), trap.setup_b(P)


EX = [('A', *x) for x in (('14:06', -1, 30439.50), ('15:13', -1, 30501.00), ('18:12', 1, 30382.75), ('19:59', -1, 30539.00),
                          ('20:05', 1, 30466.50), ('21:26', -1, 30645.00), ('22:14', -1, 30676.75), ('22:47', 1, 30495.25))]
EX += [('B', '17:31', -1, 30487.00), ('B', '22:43', -1, 30577.25)]


@need_cache
@pytest.mark.parametrize('kind, hm, sd, sl', EX, ids=lambda x: str(x))
def test_nen_nguoi_hoc_chi_ra(real, real_signals, kind, hm, sd, sl):
    D, _ = real
    t = int(pd.Timestamp('2026-06-18 ' + hm, tz='UTC').timestamp()) - 7 * 3600
    j = int(np.searchsorted(D.t, t))
    assert D.t[j] == t
    S = real_signals[kind == 'B']
    r = S[(S.i_sig == j) & (S.side == sd)]
    assert len(r) == 1
    assert r.sl.iloc[0] - 294 == sl


def _dev_end(D):
    return int(np.flatnonzero(data.split_mask(D, 'DEV'))[-1]) + 1


@need_cache
def test_features_du_lieu_that_xao_phia_sau(real):
    """Đảo ngẫu nhiên mọi mảng sau nến k (trong DEV) rồi tính lại biến của tín hiệu trước k; không chấm lệnh."""
    D, P = real
    N = _dev_end(D)
    P = {q: x[:N] if isinstance(x, np.ndarray) else x for q, x in P.items()}
    F = {q: x[:N] for q, x in feat.load(D).items()}
    r = np.random.default_rng(5)
    S = trap.setup_a(P, src='any')
    old = feat.load
    try:
        for k in r.integers(3000, N - 500, 3):
            s = S[(S.i_sig < k) & (S.i_sig >= k - 3000)].reset_index(drop=True)
            assert len(s) > 20
            feat.load = lambda D_: F
            X = trap.features(types.SimpleNamespace(n=N, o=P['o']), P, s)
            ix = k + r.permutation(N - k)
            sh = lambda d: {q: np.r_[x[:k], x[ix]] if isinstance(x, np.ndarray) else x for q, x in d.items()}
            Pk, Fk = sh(P), sh(F)
            feat.load = lambda D_: Fk
            check_unchanged(X, trap.features(types.SimpleNamespace(n=N, o=Pk['o']), Pk, s))
    finally:
        feat.load = old


def _cut(D, K):
    d = types.SimpleNamespace(**D.__dict__)
    for k in ('t', 'o', 'h', 'l', 'c', 'v', 'bid', 'ask', 'delta', 'seg', 'sess', 'week', 'rth'):
        setattr(d, k, getattr(D, k)[:K])
    d.lv_ptr = D.lv_ptr[:K + 1]
    for k in ('lv_tick', 'lv_bid', 'lv_ask'):
        setattr(d, k, getattr(D, k)[:D.lv_ptr[K]])
    d.n, d.S = K, int(D.sess[K - 1]) + 1
    for k in D.__dict__:
        if k.startswith('s_'):
            setattr(d, k, getattr(D, k)[:d.S].copy())
    d.s_b[-1] = K - 1
    return d


@need_cache
def test_du_lieu_that_cat_cut(real):
    """Dựng lại ctx, feat và chấm / vòng to từ dữ liệu cắt cụt giữa giai đoạn học: phải trùng bộ đệm dựng từ toàn bộ dữ liệu
    (bắt cả lỗi nhìn tương lai lẫn bộ đệm cũ)."""
    import bong, ctx, ve_sl
    if not os.path.exists(ve_sl.RAW):
        pytest.skip('thiếu file xuất NQ')
    D, _ = real
    C, F, Bg = ctx.load('NQ'), feat.load(D), bong.load(D)
    roll = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    for K in (20100, 72565):
        assert K < _dev_end(D)
        d = _cut(D, K)
        c = ctx.build(d)
        f = feat.bars(d, c)
        for new, old in ((c, C), (f, F)):
            for q in new:
                np.testing.assert_allclose(np.asarray(new[q], float), np.asarray(old[q][:K], float), rtol=1e-9, atol=1e-7, err_msg=q)
        ptr, tk, bid, ask = d.lv_ptr.astype(np.int64), d.lv_tick.astype(np.int64), d.lv_bid.astype(float), d.lv_ask.astype(float)
        p, x = bong._pack(ve_sl.dots(ptr, tk, bid, ask), K, 4)
        np.testing.assert_array_equal(p, Bg['dot_ptr'][:K + 1])
        np.testing.assert_array_equal(np.c_[x[:, 1] * 8 + 7.5, x[:, 2:]], np.c_[Bg['dot_tick'], Bg['dot_side'], Bg['dot_val']][:p[-1]])
        p, x = bong._pack(ve_sl.big_trades(ptr, tk, bid, ask, ve_sl.level_trades(d, float(D.meta['ROLL_OFFSET']), roll)), K, 5)
        np.testing.assert_array_equal(p, Bg['big_ptr'][:K + 1])
        np.testing.assert_array_equal(x[:, 1:], np.c_[Bg['big_tick'], Bg['big_side'], Bg['big_val'], Bg['big_thr']][:p[-1]])
