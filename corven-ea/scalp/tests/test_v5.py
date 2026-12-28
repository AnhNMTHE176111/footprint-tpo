# -*- coding: utf-8 -*-
"""Test v5.py (bản 5), viết độc lập theo docstring đầu file: ca dựng tay cho từng hàm lõi, đối chiếu với bản Python viết lại bằng
lời mô tả, lật gương, cắt cụt (không nhìn tương lai), bất biến trên giai đoạn học và các nến người học đã soi ngày 18/06.

Không test nào chấm lệnh; phần dữ liệu thật chỉ xét lệnh của giai đoạn học (DEV)."""
import calendar
import types

import numpy as np
import pandas as pd
import pytest

import bong
import trap
import v2
import v5
from trap import BUF, HALF, data
from test_trap import Bars, random_bars, side, need_cache, conf_ref, _cut, _dev_end, SEEDS

NAN = np.nan
I = lambda x: np.array(x, np.int64)
F = lambda x: np.array(x, float)
K = v5.iK
BIT = {k: 1 << i for i, k in enumerate(v5.KINDS)}


# ================================================================ _dot_lv: mức của bóng
def dot_lv(sd, bars, dots=(), bigs=()):
    """Viết theo phía bóng BUY ở râu trên (lệnh sell). bars = [(o, h, l, c)], dots / bigs = [(nến, giá tâm, phía)].
    sd = +1 lật gương. -> (mức phía bị trap, mức phía kia), đã đổi lại dấu."""
    g = 1 if sd < 0 else -1
    o, h, l, c = F(bars).T
    o, h, l, c = (o, h, l, c) if g > 0 else (-o, -l, -h, -c)

    def pack(x):
        x = sorted(x, key=lambda r: r[0])
        ptr = np.searchsorted([r[0] for r in x], np.arange(len(bars) + 1)).astype(np.int64)
        return ptr, F([g * r[1] for r in x]), I([g * r[2] for r in x])
    tb, ts = v5._dot_lv(o, h, l, c, *pack(dots), *pack(bigs))
    return (tb, ts) if g > 0 else (-ts, -tb)


BAR = (100, 110, 90, 102)                      # thân 100–102, râu trên tới 110, râu dưới tới 90


@side
@pytest.mark.parametrize('p, lv', [(105, 105 + HALF), (102 + HALF, 102 + 2 * HALF), (102 + HALF - .25, NAN), (101, NAN), (95, NAN),
                                   (110 - HALF, 110), (109.75, 110)],
                         ids=['trong râu', 'sát thân', 'lấn thân 1 tick', 'trong thân', 'râu dưới', 'mép = đỉnh', 'mép vượt đỉnh'])
def test_muc_cham_trong_rau(sd, p, lv):
    a, b = dot_lv(sd, [BAR], [(0, p, 1)])
    np.testing.assert_array_equal(a, [lv])
    assert np.isnan(b).all()


@side
def test_muc_nhieu_cham_lay_cai_xa_nhat(sd):
    for ps in ((104, 107, 105), (107, 104), (104, 107)):
        assert dot_lv(sd, [BAR], [(0, p, 1) for p in ps])[0][0] == 107 + HALF


@side
def test_muc_vong_lenh_lon(sd):
    f = lambda *a: dot_lv(sd, [BAR], *a)[0][0]
    assert f([], [(0, 106, 1)]) == 106
    assert np.isnan(f([], [(0, 102, 1)])) and np.isnan(f([], [(0, 101, 1)])) and np.isnan(f([], [(0, 106, -1)]))   # mép thân / trong thân / sai phía
    assert f([(0, 104, 1)], [(0, 108, 1)]) == 108                       # vòng xa hơn chấm
    assert f([(0, 107, 1)], [(0, 104, 1)]) == 107 + HALF                # chấm xa hơn vòng


@side
def test_muc_dung_nen_dung_phia(sd):
    a, b = dot_lv(sd, [BAR] * 4, [(1, 105, 1), (3, 95, -1), (3, 105, -1)])
    np.testing.assert_array_equal(a, [NAN, 105 + HALF, NAN, NAN])
    np.testing.assert_array_equal(b, [NAN, NAN, NAN, 95 - HALF])


@side
def test_muc_vong_lenh_lon_dung_gia(sd):
    """Vòng lệnh lớn: mức = đúng giá của lệnh, không phải mép hàng 8 tick (106,75)."""
    assert dot_lv(sd, [BAR], [], [(0, 105, 1)])[0][0] == 105


# ================================================================ k_trap: nến có bóng trap hai râu
def trap_P(rows):
    """rows = [(o, h, l, c, tbx, tsx)]"""
    o, h, l, c, tb, ts = F(rows).T
    return dict(o=o, h=h, l=l, c=c, tbx=tb, tsx=ts, uw=h - np.maximum(o, c), lw=np.minimum(o, c) - l)


def test_k_trap_hai_rau():
    P = trap_P([(100, 110, 95, 102, 108, 96),          # râu trên dài hơn → chỉ trap buy (sell)
                (100, 105, 90, 102, 104, 92),          # râu dưới dài hơn → chỉ trap sell (buy)
                (100, 107, 95, 102, 106, 96),          # bằng nhau → bỏ cả hai
                (100, 103, 80, 102, 103, NAN),         # chỉ một bóng: râu ngắn hơn vẫn giữ
                (100, 130, 99, 102, NAN, 99),
                (100, 105, 95, 102, NAN, NAN)])
    f = lambda both: list(v5.k_trap(P, both)[['i_key', 'side', 'lv', 'ext', 'edge']].itertuples(index=False, name=None))
    one = [(0, -1, 108, 110, 100), (1, 1, 92, 90, 102), (3, -1, 103, 103, 100), (4, 1, 99, 99, 102)]
    assert f('long') == one
    assert f('all') == sorted(one + [(0, 1, 96, 95, 102), (1, -1, 104, 105, 100), (2, -1, 106, 107, 100), (2, 1, 96, 95, 102)])
    d = v5.k_trap(P)                                    # mặc định = luật đang dùng
    assert list(d.i_key) == [0, 1, 3, 4]


# ================================================================ _xn5: nến xác nhận và stop-loss theo bóng
KEY = (100, 110, 99, 101, 5)                   # nến trap phía sell: đỉnh 110, thân 100–101
MID = (101, 105, 100, 101, 0)                  # không vượt râu, không phải nến xác nhận
POKE = (101, 112, 100, 101, 0)                 # thò râu qua 110, đóng lại bên trong
CF = (101, 102, 94, 95, -5)                    # nến xác nhận sell


def xn(sd, rows, lv=107.0, tb=None, sess=None, G=5, kill=1, res=10, buf=BUF, key=0, usl=1):
    """Ca viết theo phía SELL, sd = +1 lật gương. tb = {nến: mức bóng trap buy}. -> None hoặc (nến xác nhận, und, sl, slw) theo phía sell."""
    b = Bars(rows, sess)
    x = np.full(b.n, NAN); x[key] = lv
    for i, v in (tb or {}).items():
        x[i] = v
    no = np.full(b.n, NAN)
    ext, edge = b.h[key], min(b.o[key], b.c[key])
    q, tbx, tsx = (b, x, no) if sd < 0 else (b.mirror(), no, -x)
    g = -sd
    R, sl, slw = v5._xn5(q.o, q.h, q.l, q.c, q.dl, q.sess, tbx, tsx, I([key]), I([sd]), F([g * lv]), F([g * ext]), F([g * edge]),
                         G, 0.6, kill, float(buf), res, usl)
    assert len(R) == len(sl) == len(slw) <= 1
    return (int(R[0, 1]), int(R[0, 2]), g * float(sl[0]), g * float(slw[0])) if len(R) else None


@side
def test_xn_nen_ngay_sau(sd):
    assert xn(sd, [KEY, CF]) == (1, 0, 108, 111)
    assert xn(sd, [KEY, CF], buf=0.25) == (1, 0, 107.25, 111)            # buf chỉ đổi stop-loss theo bóng


@side
def test_xn_bi_tho_rau(sd):
    """Nến giữa thò râu 112 > 110. kill 2: huỷ; kill 1: vào khi nến xác nhận đóng dưới đáy của res nến trước,
    stop-loss sau râu nến xác nhận (102 + 1) dù bóng trap ở 107 xa hơn."""
    lo = (100, 101, 90, 100, 0)                 # nến trước nến trap, đáy 90 < 95
    assert xn(sd, [KEY, POKE, CF], kill=2) is None
    assert xn(sd, [KEY, POKE, CF]) == (2, 1, 103, 113)
    assert xn(sd, [lo, KEY, POKE, CF], key=1) is None                    # đóng 95 không dưới đáy 90
    assert xn(sd, [lo, KEY, POKE, CF], key=1, res=2) == (3, 1, 103, 113) # chỉ xét 2 nến trước: không gồm nến đáy 90
    assert xn(sd, [lo, KEY, POKE, CF], key=1, res=3) is None
    assert xn(sd, [lo, KEY, POKE, CF], key=1, res=0) == (3, 1, 103, 113)
    assert xn(sd, [lo, KEY, POKE, CF], key=1, sess=[0, 1, 1, 1]) == (3, 1, 103, 113)      # phiên trước không tính
    assert xn(sd, [lo, KEY, MID, CF], key=1) == (3, 0, 108, 111)         # không bị thò râu: không đòi điều kiện này
    eq = (100, 101, 95, 100, 0)
    assert xn(sd, [eq, KEY, POKE, CF], key=1) is None                    # đóng đúng bằng đáy cũ: chưa vượt


@side
def test_xn_bi_tho_rau_stop_loss_theo_nen_xac_nhan(sd):
    """und = 1: luôn sau râu nến xác nhận, cách buf; usl = 0: theo bóng như cũ. Không bị thò râu thì usl không đổi gì."""
    f = lambda rows, **kw: xn(sd, rows, **kw)
    assert f([KEY, POKE, CF]) == (2, 1, 103, 113) and f([KEY, POKE, CF], usl=0) == (2, 1, 108, 113)      # râu gần hơn bóng
    assert f([KEY, POKE, CF], buf=.25)[2] == 102.25
    assert f([KEY, POKE, CF], tb={1: 111, 2: 102})[2] == 103 and f([KEY, POKE, CF], tb={1: 111}, usl=0)[2] == 112
    w = (101, 109, 80, 85, -5)                                           # râu nến xác nhận xa hơn bóng, chưa vượt râu nến trap
    assert f([KEY, POKE, w])[2] == 110 and f([KEY, POKE, w], usl=0)[2] == 108
    w = (101, 114, 80, 85, -5)                                           # lập cực trị mới
    assert f([KEY, POKE, w])[2] == f([KEY, POKE, w], usl=0)[2] == 115
    assert f([KEY, MID, CF]) == f([KEY, MID, CF], usl=0) == (2, 0, 108, 111)


@side
def test_xn_cham_dung_rau_khong_phai_tho_qua(sd):
    t = (101, 110, 100, 101, 0)
    assert xn(sd, [KEY, t, CF], kill=2) == (2, 0, 108, 111)


@side
def test_xn_dong_cua_vuot_rau_thi_huy(sd):
    out = (101, 113, 100, 111, 5)
    assert xn(sd, [KEY, out, CF]) is None
    assert xn(sd, [KEY, out, CF], kill=0) == (2, 1, 103, 114)
    assert xn(sd, [KEY, (101, 113, 100, 110, 5), CF]) == (2, 1, 103, 114)       # đóng đúng bằng râu: chưa vượt


@side
def test_xn_nen_xac_nhan_lap_cuc_tri_moi(sd):
    w = (101, 114, 80, 85, -5)
    assert xn(sd, [KEY, w]) == (1, 0, 115, 115)
    assert xn(sd, [KEY, (101, 109, 80, 85, -5)]) == (1, 0, 108, 111)     # vượt bóng nhưng không vượt râu: vẫn sau bóng


@side
def test_xn_bong_xa_hon_o_nen_sau(sd):
    assert xn(sd, [KEY, MID, CF], tb={1: 109}) == (2, 0, 110, 111)
    assert xn(sd, [KEY, MID, CF], tb={1: 104}) == (2, 0, 108, 111)
    assert xn(sd, [KEY, MID, CF], tb={2: 109}) == (2, 0, 110, 111)       # bóng của chính nến xác nhận
    assert xn(sd, [KEY, MID, CF, MID], tb={3: 109}) == (2, 0, 108, 111)  # bóng của nến SAU nến xác nhận: không được dùng


@side
def test_xn_het_G(sd):
    for k in range(1, 6):
        assert xn(sd, [KEY] + [MID] * (k - 1) + [CF])[0] == k
    assert xn(sd, [KEY] + [MID] * 5 + [CF]) is None
    assert xn(sd, [KEY] + [MID] * 3 + [CF], G=3) is None


@side
def test_xn_khac_phien_thi_dung(sd):
    assert xn(sd, [KEY, CF], sess=[0, 1]) is None
    assert xn(sd, [KEY, MID, CF], sess=[0, 0, 1]) is None


@side
def test_xn_bi_loai_vi_res_thi_cho_tiep(sd):
    lo = (100, 101, 94.5, 100, 0)
    cf2 = (95, 96, 90, 91, -5)
    assert xn(sd, [lo, KEY, POKE, CF, cf2], key=1) == (4, 1, 97, 113)


@side
def test_xn_phai_dong_vuot_than(sd):
    assert xn(sd, [KEY, (103, 104, 99.5, 100, -5)]) is None              # đóng đúng mép thân 100
    assert xn(sd, [KEY, (103, 104, 99.5, 99.75, -5)]) == (1, 0, 108, 111)


def ref_xn5(b, tb, ts, keys, G, clv, kill, buf, res, usl):
    """Viết lại theo lời: tìm nến xác nhận đầu tiên bằng cách xét cả đoạn nến giữa, không cộng dồn trạng thái."""
    out = []
    for q, (i, sd, lv, ext, edge) in enumerate(keys):
        up = lambda x: x if sd < 0 else -x                                # càng lớn càng xa giá vào
        H, C, X = up(b.h if sd < 0 else b.l), up(b.c), up(tb if sd < 0 else ts)
        for j in range(i + 1, min(i + G, b.n - 1) + 1):
            if len(set(b.sess[i:j + 1])) > 1:
                break
            mid = slice(i + 1, j)
            if (kill == 1 and (C[mid] > up(ext)).any()) or (kill == 2 and (H[mid] > up(ext)).any()):
                break
            und = bool((H[mid] > up(ext)).any())
            if not conf_ref(b, j, sd, clv) or not C[j] < up(edge):
                continue
            prev = [t for t in range(max(0, j - res), j) if b.sess[t] == b.sess[j]]
            if und and res and any((b.l[t] <= b.c[j]) if sd < 0 else (b.h[t] >= b.c[j]) for t in prev):
                continue
            far = np.nanmax(np.r_[up(lv), X[i + 1:j + 1]])
            if H[j] > up(ext):
                far = max(far, H[j])
            if und and usl:
                far = H[j]
            out.append((q, j, int(und), up(far + buf), up(H[i:j + 1].max() + BUF)))
            break
    return out


def rnd(seed):
    """Nến ngẫu nhiên + mức bóng trap ngẫu nhiên nằm trong râu."""
    b, r = random_bars(seed)
    top, bot = np.maximum(b.o, b.c), np.minimum(b.o, b.c)
    a, z = np.floor(r.random(b.n) * (b.h - top) * 4) / 4, np.floor(r.random(b.n) * (bot - b.l) * 4) / 4
    tb = np.where((r.random(b.n) < .4) & (b.h > top), b.h - a, NAN)
    ts = np.where((r.random(b.n) < .4) & (b.l < bot), b.l + z, NAN)
    return b, tb, ts, r


def run_trap(b, tb, ts, G=5, clv=0.6, kill=1, buf=1.0, res=10, usl=1):
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, tbx=tb, tsx=ts, uw=b.h - np.maximum(b.o, b.c), lw=np.minimum(b.o, b.c) - b.l)
    k = v5.k_trap(P)
    keys = list(k.itertuples(index=False, name=None))
    f = lambda q, t: k.iloc[:, q].values.astype(t)
    R, sl, slw = v5._xn5(b.o, b.h, b.l, b.c, b.dl, b.sess, tb, ts, f(1, np.int64), f(0, np.int64), f(2, float), f(3, float), f(4, float), G, clv, kill, buf, res, usl)
    return [(int(i), int(s), lv, e, g) for s, i, lv, e, g in keys], [(int(a), int(j), int(u), x, y) for (a, j, u), x, y in zip(R, sl, slw)]


CFG = [dict(), dict(kill=0), dict(kill=2), dict(res=0), dict(usl=0), dict(res=0, usl=0), dict(res=3, G=8), dict(G=3, clv=.8, buf=.25)]


@pytest.mark.parametrize('kw', CFG, ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_xn_doi_chieu(seed, kw):
    b, tb, ts, _ = rnd(seed)
    keys, got = run_trap(b, tb, ts, **kw)
    assert len(got) > 10
    assert got == ref_xn5(b, tb, ts, keys, **{**dict(G=5, clv=.6, kill=1, buf=1.0, res=10, usl=1), **kw})


# ================================================================ _ht: hấp thụ theo bóng
FLAT = (100, 104, 96, 100, 0)
HCF = (100, 101, 94, 95, -5)                   # nến xác nhận sell, đóng 95


def ht(sd, dots, rows=None, sess=None, W=5, k=3, B=3):
    """Ca viết theo phía SELL: dots = [(nến, giá tâm, phía)]. -> [(j, nến đầu, nến cuối, số bóng)]"""
    b = Bars(rows or [FLAT] * 6 + [HCF], sess)
    g = -sd
    dots = sorted(dots)
    ptr = np.searchsorted([d[0] for d in dots], np.arange(b.n + 1)).astype(np.int64)
    b = b if sd < 0 else b.mirror()
    R = v5._ht(b.o, b.h, b.l, b.c, b.dl, b.sess, ptr, F([g * d[1] for d in dots]), I([g * d[2] for d in dots]), W, k, B, 0.6)
    assert (R[:, 1] == sd).all()
    return [tuple(int(x) for x in r[[0, 2, 3, 4]]) for r in R]


@side
def test_ht_du_dieu_kien(sd):
    D3 = [(2, 100, 1), (3, 99, 1), (5, 101, 1)]
    assert ht(sd, D3) == [(6, 2, 5, 3)]
    assert ht(sd, D3[1:]) == []                                          # 2 bóng
    assert ht(sd, [(3, 100, 1), (3, 102, 1), (5, 101, 1)]) == []         # 3 bóng nhưng thuộc 2 nến
    assert ht(sd, [(3, 100, 1), (3, 102, 1), (5, 101, 1)], B=2) == [(6, 3, 5, 3)]
    assert ht(sd, D3, k=4) == []
    assert ht(sd, [(1, 100, 1), (3, 99, 1), (5, 101, 1)]) == [(6, 1, 5, 3)]      # nến xa nhất của cửa sổ 5 nến
    assert ht(sd, [(0, 100, 1), (3, 99, 1), (5, 101, 1)]) == []          # ngoài 5 nến
    assert ht(sd, [(6, 100, 1), (3, 99, 1), (5, 101, 1)]) == []          # bóng của chính nến xác nhận không tính
    assert ht(sd, [(2, 100, -1), (3, 99, 1), (5, 101, 1)]) == []         # sai phía


@side
def test_ht_bong_phai_nam_han_sau_gia_dong(sd):
    f = lambda p: ht(sd, [(2, 100, 1), (3, 99, 1), (5, p, 1)])
    assert f(95 + HALF) == [(6, 2, 5, 3)]                                # mép hàng chạm đúng giá đóng
    assert f(95 + HALF - .25) == [] and f(95) == [] and f(93) == []


@side
def test_ht_khong_vuot_phien_va_can_nen_xac_nhan(sd):
    D3 = [(2, 100, 1), (3, 99, 1), (5, 101, 1)]
    assert ht(sd, D3, sess=[0, 0, 0, 1, 1, 1, 1]) == []
    assert ht(sd, D3, rows=[FLAT] * 6 + [(100, 101, 94, 95, 5)]) == []   # delta ngược


def rnd_dots(b, r):
    cnt = r.integers(0, 3, b.n)
    ptr = np.r_[0, np.cumsum(cnt)].astype(np.int64)
    i = np.repeat(np.arange(b.n), cnt)
    return ptr, b.l[i] + np.floor(r.random(len(i)) * (b.h - b.l)[i] * 4) / 4 + .125, r.choice([-1, 1], len(i)).astype(np.int64)


def ref_ht(b, ptr, dp, ds, W, k, B):
    out = []
    for j in range(b.n):
        for sd in (1, -1):
            if not conf_ref(b, j, sd, .6):
                continue
            hit = [i for i in range(max(0, j - W), j) if b.sess[i] == b.sess[j] for q in range(ptr[i], ptr[i + 1])
                   if ds[q] == -sd and (dp[q] + HALF <= b.c[j] if sd > 0 else dp[q] - HALF >= b.c[j])]
            if len(hit) >= k and len(set(hit)) >= B:
                out.append((j, sd, hit[0], hit[-1], len(hit)))
    return out


@pytest.mark.parametrize('seed', SEEDS)
@pytest.mark.parametrize('kw', [dict(W=5, k=3, B=3), dict(W=5, k=3, B=2), dict(W=8, k=5, B=3)], ids=str)
def test_ht_doi_chieu(seed, kw):
    b, r = random_bars(seed)
    d = rnd_dots(b, r)
    R = [tuple(map(int, x)) for x in v5._ht(b.o, b.h, b.l, b.c, b.dl, b.sess, *d, kw['W'], kw['k'], kw['B'], .6)]
    assert R == ref_ht(b, *d, **kw) and len(R) > 2


def P_of(b, tb=None, ts=None, dots=None):
    no = np.full(b.n, NAN)
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, tbx=no if tb is None else tb, tsx=no if ts is None else ts,
             uw=b.h - np.maximum(b.o, b.c), lw=np.minimum(b.o, b.c) - b.l)
    if dots is not None:
        P.update(zip(('dot_ptr', 'dot_p', 'dot_side'), dots))
    return P


def test_mac_dinh_dang_dung():
    """Mặc định của trap_c / ht_c đúng số ghi trong docstring: chờ 5 nến; 10 nến trước; 1 điểm; hấp thụ 5 nến, 3 bóng, 3 nến."""
    def tr(rows, key):
        b = Bars(rows); x = np.full(b.n, NAN); x[key] = 107
        E = v5.trap_c(P_of(b, x))
        return [(r.side, r.i_key, r.i_k0, r.i_sig, r.sl, r.slw, r.und, r.kind, r.grp) for r in E.itertuples()]
    assert tr([KEY] + [MID] * 4 + [CF], 0) == [(-1, 0, 0, 5, 108, 111, 0, K('TRAPB'), 't')]
    assert tr([KEY] + [MID] * 5 + [CF], 0) == []
    assert tr([KEY, (101, 113, 100, 111, 5), CF], 0) == []                # nến giữa đóng cửa vượt râu → huỷ
    lo, up = (100, 101, 90, 100, 0), (100, 101, 97, 100, 0)
    mk = lambda gap: [lo] + [up] * (gap - 3) + [KEY, POKE, CF]            # nến đáy 90 đứng trước nến xác nhận đúng `gap` nến
    assert tr(mk(10), 8) == []
    assert tr(mk(11), 9) == [(-1, 9, 9, 11, 103, 113, 1, K('TRAPB'), 't')]
    b = Bars(mk(11)); x = np.full(b.n, NAN); x[9] = 107
    assert v5.trap_c(P_of(b, x), und_sl=False).sl.tolist() == [108]

    def h(dots):
        b = Bars([FLAT] * 6 + [HCF])
        ptr = np.searchsorted([d[0] for d in dots], np.arange(b.n + 1)).astype(np.int64)
        E = v5.ht_c(P_of(b, dots=(ptr, F([d[1] for d in dots]), I([1] * len(dots)))))
        return [(r.side, r.i_k0, r.i_key, r.i_sig, r.sl, r.kind, r.grp) for r in E.itertuples()]
    assert h([(1, 100), (3, 99), (5, 101)]) == [(-1, 1, 5, 6, 105, K('ABS'), 'a')]
    assert h([(1, 100), (5, 99), (5, 101)]) == [] and h([(1, 100), (5, 99)]) == [] and h([(0, 100), (3, 99), (5, 101)]) == []


# ================================================================ stk_c: stop-loss sau mép xa của chuỗi
@side
@pytest.mark.parametrize('j_low, sl', [(103, 99), (101.5, 99), (97, 96), (100, 99), (99.75, 98.75)],
                         ids=['không có đáy mới', 'đáy mới còn trong chuỗi', 'đáy mới dưới mép chuỗi', 'đáy mới đúng mép', 'dưới mép 1 tick'])
def test_stk_stop_loss(sd, j_low, sl, monkeypatch):
    """Vùng 100–102, nến test 0 (đáy 101,75), nến giữa 1 (đáy 102), nến xác nhận 2. Viết theo phía buy: stop-loss không bao giờ nằm trong vùng."""
    stk_check(sd, 101.75, j_low, sl, monkeypatch)


@side
@pytest.mark.parametrize('j_low', [98, 99])
def test_stk_nen_test_da_xuyen_mep(sd, j_low, monkeypatch):
    """Nến test đã xuống 98 (dưới mép 100): nến xác nhận không lập đáy mới thì vẫn sau mép chuỗi."""
    stk_check(sd, 98, j_low, 99, monkeypatch)


def stk_check(sd, t_low, j_low, sl, monkeypatch):
    b = Bars([(104, 105, t_low, 103, 0), (103, 105, 102, 103, 0), (103, 110, j_low, 109, 5)])
    b = b if sd > 0 else b.mirror()
    z = (100., 102.) if sd > 0 else (-102., -100.)
    E = pd.DataFrame(dict(i_key=[0], i_sig=[2], side=[sd], zlo=[z[0]], zhi=[z[1]], sl=[sd * 96.]))
    monkeypatch.setattr(v5.v2, 'stkr', lambda *a: E.copy())
    r = v5.stk_c(None, P_of(b), {}).iloc[0]
    assert (sd * r.sl, sd * r.slw, r.grp) == (sl, 96, 'z')


# ================================================================ _div2: phân kỳ CVD kiểu hai
def div2(sd, low, cvd, a, b, sess=None, W=60, skip=3):
    """Viết theo phía BUY (đáy); sd = −1 lật gương. -> (có, nến đáy cũ)"""
    low, cvd = F(low), F(cvd)
    s = I(np.zeros(len(low)) if sess is None else sess)
    h, l = (low + 5, low) if sd > 0 else (-low, -low - 5)
    o, r = v5._div2(h, l, sd * cvd, s, I([a]), I([b]), I([sd]), W, skip)
    return bool(o[0]), int(r[0])


LOW = [20, 10, 20, 20, 20, 20, 12, 13, 20]        # đáy cũ 10 ở nến 1; cụm 6..7 đáy 12
CVD = [0, -50, -20, 0, 0, 0, -80, -70, 0]


@side
def test_div2_co_ban(sd):
    put = lambda x, i, v: [v if k == i else q for k, q in enumerate(x)]
    assert div2(sd, LOW, CVD, 6, 7) == (True, 1)
    assert div2(sd, put(LOW, 7, 9), CVD, 6, 7) == (False, -1)            # cụm phá đáy cũ
    assert div2(sd, put(LOW, 7, 10), CVD, 6, 7) == (True, 1)             # bằng đáy: không phá
    assert div2(sd, LOW, put(put(CVD, 6, -50), 7, -50), 6, 7) == (False, -1)    # CVD chỉ bằng: không thấp hơn
    assert div2(sd, LOW, put(put(CVD, 6, 0), 7, -51), 6, 7) == (True, 1)        # đáy CVD ở nến cuối cụm
    assert div2(sd, LOW, put(put(CVD, 6, 0), 8, -90), 6, 7) == (True, 1)        # nến 7 = −70 vẫn đủ
    assert div2(sd, LOW, put(put(put(CVD, 6, 0), 7, 0), 8, -90), 6, 7) == (False, -1)   # nến SAU cụm không được dùng


@side
def test_div2_bo_nen_sat_cum(sd):
    low = [20, 15, 20, 11, 10, 8, 12]                                     # cụm = nến 6; nến 4, 5 (sát cụm) bị bỏ
    cvd = [0, 0, 0, -10, -10, -10, -80]
    assert div2(sd, low, cvd, 6, 6) == (True, 3)
    assert div2(sd, low, cvd, 6, 6, skip=2) == (True, 4)
    assert div2(sd, [20, 10, 20], [0, 0, -80], 2, 2) == (False, -1)       # chưa có nến nào đủ xa


@side
def test_div2_cua_so_va_phien(sd):
    low, cvd = [5] + [20] * 4 + [12], [0] * 5 + [-80]
    assert div2(sd, low, cvd, 5, 5, W=5) == (True, 0)                     # nến cách đúng W còn trong cửa sổ
    low, cvd = [15, 10, 20, 20, 20, 20, 12], [0, 0, 0, 0, 0, 0, -80]
    assert div2(sd, low, cvd, 6, 6, W=5) == (True, 1)
    assert div2(sd, low, cvd, 6, 6, W=4) == (False, -1)                   # nến 1 ra ngoài cửa sổ: cụm phá đáy 20 của các nến còn lại
    assert div2(sd, low, cvd, 6, 6, sess=[0, 0, 1, 1, 1, 1, 1]) == (False, -1)    # không vượt ranh phiên
    assert div2(sd, low, cvd, 6, 6, sess=[0, 0, 0, 0, 1, 1, 1]) == (False, -1)
    # CVD lúc mở nến đầu phiên = 0, không lấy −999 của phiên trước
    low[2] = 11
    assert div2(sd, low, [0, -999, -10, 0, 0, 0, -80], 6, 6, sess=[0, 0, 1, 1, 1, 1, 1]) == (True, 2)


def ref_div2(b, cvd, a, z, sd, W, skip):
    op = np.array([cvd[i - 1] if i and b.sess[i - 1] == b.sess[i] else 0.0 for i in range(b.n)])       # CVD lúc mở nến
    far, cv = (-b.l, -np.minimum(op, cvd)) if sd > 0 else (b.h, np.maximum(op, cvd))                   # càng lớn càng "mạnh phía thua"
    old = [i for i in range(max(0, a - W), a - skip + 1) if b.sess[i] == b.sess[a]]
    if not old:
        return False, -1
    p = max(old, key=lambda i: (far[i], -i))
    near = [i for i in (p - 1, p, p + 1) if i >= 0 and b.sess[i] == b.sess[p]]
    ok = far[a:z + 1].max() <= far[p] and cv[a:z + 1].max() > cv[near].max()
    return bool(ok), p if ok else -1


@pytest.mark.parametrize('W, skip', [(60, 3), (10, 1), (20, 5)])
@pytest.mark.parametrize('seed', SEEDS)
def test_div2_doi_chieu(seed, W, skip):
    b, r = random_bars(seed)
    cvd = data.session_cvd(b.dl, b.sess)
    A = [(a, z, s) for a in range(b.n) for z in [min(b.n - 1, a + int(r.integers(0, 6)))] if b.sess[a] == b.sess[z] for s in (1, -1)]
    a, z, s = I(A).T.copy()
    o, p = v5._div2(b.h, b.l, cvd, b.sess, a, z, s, W, skip)
    got = [(bool(x), int(y)) for x, y in zip(o, p)]
    assert got == [ref_div2(b, cvd, *q, W, skip) for q in A] and 10 < sum(x for x, _ in got) < len(A) - 10


# ================================================================ lật gương trên dữ liệu ngẫu nhiên
@pytest.mark.parametrize('seed', SEEDS)
def test_guong(seed):
    b, r = random_bars(seed)
    q = b.mirror()
    ptr, dp, ds = rnd_dots(b, r)
    bptr, bp, bs = rnd_dots(b, r)
    tb, ts = v5._dot_lv(b.o, b.h, b.l, b.c, ptr, dp, ds, bptr, bp, bs)
    tb2, ts2 = v5._dot_lv(q.o, q.h, q.l, q.c, ptr, -dp, -ds, bptr, -bp, -bs)
    np.testing.assert_array_equal(tb, -ts2); np.testing.assert_array_equal(ts, -tb2)
    assert np.isfinite(tb).sum() > 20
    P, Q = P_of(b, tb, ts, (ptr, dp, ds)), P_of(q, tb2, ts2, (ptr, -dp, -ds))
    for f, cols in ((v5.trap_c, ['i_key', 'i_sig', 'und', 'side', 'sl', 'slw']), (v5.ht_c, ['i_k0', 'i_key', 'i_sig', 'side', 'sl', 'n_dot'])):
        A, B = f(P)[cols], f(Q)[cols]
        B = B.assign(side=-B.side, sl=-B.sl, **({'slw': -B.slw} if 'slw' in B else {}))
        srt = lambda x: x.sort_values(['i_sig', 'side', 'i_key'], ignore_index=True)
        pd.testing.assert_frame_equal(srt(A), srt(B))
        assert len(A) > 2
    cvd, a = data.session_cvd(b.dl, b.sess), np.arange(3, b.n)
    for s in (1, -1):
        x = v5._div2(b.h, b.l, cvd, b.sess, a, a, np.full(len(a), s), 60, 3)
        y = v5._div2(q.h, q.l, -cvd, b.sess, a, a, np.full(len(a), -s), 60, 3)
        np.testing.assert_array_equal(x, y)


# ================================================================ merge + tags
GRP = dict(TRAPB='t', STKR='z', ABS='a', DIV='w', EXH='w', FB='w')


def ev(kind, i_key, sl, slw=None, tf=None, side=1, i_sig=20, i_k0=None, und=0, i_ref=-1, zlo=NAN, zhi=NAN, lvl=NAN):
    tf = tf or v2.TFS.get(kind, (1,))[0]
    return dict(side=side, i_key=i_key, kind=K(kind), tf=tf, i_k0=i_key if i_k0 is None else i_k0, i_sig=i_sig, sl=float(sl),
                slw=float(sl if slw is None else slw), grp=GRP[kind], und=und, zlo=zlo, zhi=zhi, i_ref=i_ref, lvl=lvl)


def mg(rows, **kw):
    return v5.merge(pd.DataFrame(rows)[v5.COLS], **kw)


@pytest.mark.parametrize('side_', [1, -1])
@pytest.mark.parametrize('kinds, src', [(('TRAPB', 'STKR', 'DIV', 'ABS'), 't'), (('STKR', 'DIV', 'ABS', 'EXH'), 'z'), (('DIV', 'ABS'), 'w'),
                                        (('EXH', 'ABS'), 'w'), (('FB', 'ABS'), 'w'), (('ABS',), 'a')])
def test_merge_uu_tien_stop_loss(side_, kinds, src):
    """Hấp thụ có stop-loss xa nhất nhưng không bao giờ quyết định; bóng trap gần nhất vẫn được chọn trước."""
    lv = dict(TRAPB=95, STKR=90, DIV=85, EXH=84, FB=83, ABS=60)
    g = lambda v: v if side_ > 0 else 200 - v
    rows = [ev(k, 15, g(lv[k]), g(lv[k] - 2), side=side_) for k in kinds]
    for x in (rows, rows[::-1]):
        r = mg(x).iloc[0]
        want = dict(t=95, z=90, a=60, w=min([lv[k] for k in kinds if GRP[k] == 'w'], default=0))[src]
        assert (r.sl_src, r.sl, r.slw) == (src, g(want), g(min(lv[k] for k in kinds) - 2))
        assert r.kinds == sum(BIT[k] for k in kinds)


def test_merge_xa_nhat_trong_cung_loai():
    for sd, g in ((1, lambda v: v), (-1, lambda v: 200 - v)):
        r = mg([ev('TRAPB', 17, g(94), side=sd), ev('TRAPB', 16, g(91), side=sd, und=1), ev('TRAPB', 18, g(96), side=sd)]).iloc[0]
        assert (r.sl, r.und, r.k0_TRAPB, r.k_TRAPB) == (g(91), 1, 16, 18)


ROWS = [ev('ABS', 19, 70, i_k0=8), ev('DIV', 14, 84, tf=5, i_k0=10, i_ref=3), ev('STKR', 18, 90, tf=5, i_ref=5, zlo=88, zhi=92),
        ev('TRAPB', 16, 95), ev('DIV', 17, 85, i_ref=4), ev('TRAPB', 13, 94, und=1), ev('STKR', 19, 91, i_ref=7, zlo=89, zhi=93),
        ev('FB', 15, 80, tf=15, i_k0=12, lvl=99), ev('EXH', 19, 86, i_sig=20),
        ev('TRAPB', 18, 105, side=-1), ev('DIV', 29, 77, tf=3, i_sig=30, i_ref=22, i_k0=27)]


@pytest.mark.parametrize('seed', range(8))
def test_merge_thu_tu_dong_bat_ky(seed):
    """Mọi cột riêng từng loại phải lấy đúng dòng dù bảng ứng viên bị xáo (từng có lỗi mặt nạ tính trước khi sort)."""
    ix = np.random.default_rng(seed).permutation(len(ROWS))
    S = mg([ROWS[i] for i in ix])
    assert list(zip(S.i_sig, S.side)) == [(20, -1), (20, 1), (30, 1)]
    a, r, z = (S.iloc[k] for k in range(3))
    assert (r.sl_src, r.sl, r.slw, r.und) == ('t', 94, 70, 1)
    assert (r.k_TRAPB, r.k0_TRAPB, r.k_STKR, r.z_ref, r.k_DIV, r.div_ref, r.div_tf) == (16, 13, 19, 7, 17, 4, 1)      # khung nhỏ đứng trước
    assert (r.zlo, r.zhi, r.lvl) == (89, 93, 99)
    assert (r.i_k1, a.i_k1, z.i_k1) == (19, 18, 29)                      # STKR / EXH ở nến 19
    assert r.i_k0 == 10                                                  # không tính các nến của hấp thụ (nến 8)
    assert r.kinds == sum(BIT[k] for k in ('TRAPB', 'DIV', 'EXH', 'STKR', 'ABS', 'FB'))
    assert v5.tags(r.kt) == ('Bóng trap M1 + Phân kỳ CVD M1 + Phân kỳ CVD M5 + Kiệt sức M1 + Test lại chuỗi mất cân bằng M1 + '
                             'Test lại chuỗi mất cân bằng M5 + Hấp thụ M1 + Fail Break M15')
    assert (a.k_TRAPB, a.k0_TRAPB, a.k_STKR, a.z_ref, a.k_DIV, a.div_ref, a.div_tf, a.und, a.sl) == (18, 18, -1, -1, -1, -1, -1, 0, 105)
    assert (z.k_DIV, z.div_ref, z.div_tf, z.k_TRAPB, z.sl_src, z.i_k0) == (29, 22, 3, -1, 'w', 27)


def test_merge_i_k1():
    """Nến setup cuối của cụm, không tính hấp thụ; chỉ có hấp thụ thì lấy nến của nó."""
    f = lambda *k: int(mg([ev(a, i, 90) for a, i in k]).i_k1.iloc[0])
    assert f(('TRAPB', 14), ('DIV', 16), ('ABS', 19)) == 16
    assert f(('TRAPB', 17), ('DIV', 12)) == 17 and f(('TRAPB', 13), ('TRAPB', 15)) == 15 and f(('ABS', 19)) == 19


def test_merge_khong_sua_dau_vao():
    E = pd.DataFrame(ROWS)[v5.COLS]; E0 = E.copy()
    v5.merge(E)
    pd.testing.assert_frame_equal(E, E0)


def test_tags_tung_ten():
    kt = lambda *x: sum(1 << v2.COMBOS.index((K(k), tf)) for k, tf in x)
    assert v5.tags(kt(('FB', 5), ('TRAPB', 1), ('DIV', 5))) == 'Bóng trap M1 + Phân kỳ CVD M5 + Fail Break M5'
    assert v5.tags(kt(('ABS', 1), ('STKR', 1))) == 'Test lại chuỗi mất cân bằng M1 + Hấp thụ M1'
    assert v5.tags(kt(('EXH', 5), ('DIV', 15), ('DIV', 3))) == 'Phân kỳ CVD M3 + Phân kỳ CVD M15 + Kiệt sức M5'
    assert v5.tags(0) == ''


# ================================================================ signals: các luật lọc
@pytest.fixture
def sig(monkeypatch):
    """Chạy v5.signals trên một nến xác nhận giả (nến 70, phía buy, đóng 100, thân dài); d2 = tạo phân kỳ kiểu hai với nến 40."""
    monkeypatch.setattr(v5.trap.feat, 'load', lambda D: None)
    monkeypatch.setattr(v5.trap.feat, 'signed', lambda F_, j, sd: pd.DataFrame({k: np.zeros(len(j)) for k in ('tr_15', 'tr_60', 'tr_240', 'mod_ny')}))

    def run(rows, ar20=100., d2=False, win=True, mask=True, **kw):
        n = 80
        o, h, l, c = np.full(n, 99.), np.full(n, 150.), np.full(n, 50.), np.full(n, 99.)
        l[40] = 40; o[70], h[70], l[70], c[70] = (92., 101., 90., 100.) if win else (97., 104., 90., 100.)
        cvd = np.zeros(n); cvd[68] = -100. if d2 else 0.
        z = np.zeros(n)
        P = dict(o=o, h=h, l=l, c=c, bb=z, bs=z, zB=z > 0, zS=z > 0, cvd=cvd, sess=I(z), ar20=np.full(n, float(ar20)))
        S = mg([ev(k, 68, 100 - s, i_sig=70) for k, s in rows])
        return v5.signals(None, P, np.full(n, mask), S, **kw)
    return run


def test_signals_bon_loai_tu_ra_lenh(sig):
    for k in v5.KINDS:
        if k in GRP:
            assert len(sig([(k, 10)])) == (k in ('TRAPB', 'DIV', 'EXH', 'STKR')), k
    assert len(sig([('ABS', 10), ('FB', 10)], d2=True)) == 0             # hai lý do đi kèm + phân kỳ kiểu hai vẫn không tự ra lệnh


def test_signals_dieu_kien_du_va_phia_stop_loss(sig):
    assert len(sig([('TRAPB', 10)], win=False)) == 0
    assert len(sig([('TRAPB', 0)])) == 0 and len(sig([('TRAPB', -5)])) == 0
    assert len(sig([('TRAPB', 10)], mask=False)) == 0


def test_signals_tran_3_lan_bien_do(sig):
    assert len(sig([('TRAPB', 30)], ar20=10)) == 1 and len(sig([('TRAPB', 30.25)], ar20=10)) == 0
    assert len(sig([('TRAPB', 30.25)], ar20=10, s_max=0)) == 1


def test_signals_luat_40_diem(sig):
    n = lambda *a, **k: len(sig(*a, **k))
    assert n([('TRAPB', 40)]) == 1 and n([('TRAPB', 40.25)]) == 0        # đúng 40 vẫn nhận
    assert n([('STKR', 40.25)]) == 0 and n([('STKR', 40.25)], d2=True) == 0
    for x in ('DIV', 'ABS', 'EXH'):
        assert n([('TRAPB', 41), (x, 41)]) == 1, x
    assert n([('TRAPB', 41)], d2=True) == 1                              # phân kỳ kiểu hai cũng là bằng chứng
    assert n([('DIV', 41)], d2=True) == 0                                # hai kiểu phân kỳ chỉ tính một
    assert n([('TRAPB', 41), ('STKR', 41), ('FB', 41)]) == 0             # chuỗi / Fail Break không phải bằng chứng thất bại
    assert n([('TRAPB', 41)], cap=0) == 1


def test_signals_nf_va_div2(sig):
    r = sig([('TRAPB', 10), ('ABS', 10), ('EXH', 10), ('DIV', 10)], d2=True).iloc[0]
    assert (r.nf, r.div2, r.d2_ref, r.gap, r.s0) == (4, True, 40, 2, 10)
    r = sig([('TRAPB', 10)]).iloc[0]
    assert (r.nf, r.div2, r.d2_ref) == (1, False, -1)
    r = sig([('TRAPB', 10)], d2=True, div2=False).iloc[0]
    assert (r.nf, r.div2) == (1, False)
    assert sig([('STKR', 10)]).iloc[0].nf == 0


def test_trades_moi_tin_hieu_mot_lenh(monkeypatch):
    """Đích gấp đôi stop-loss, thoát sau 240 nến, không áp luật một vị thế một lúc."""
    got = {}
    monkeypatch.setattr(v5.trap, 'score', lambda D, S, **kw: got.update(kw, n=len(S)))
    v5.trades(None, pd.DataFrame(dict(a=[1, 2, 3])), np.array([True, False, True]))
    assert got == dict(rr=2.0, max_bars=240, one=False, n=2)


@side
@pytest.mark.parametrize('cf, vuot', [((109, 120, 98, 112), False), ((112, 124, 98, 116), True)], ids=['đóng 112', 'đóng 116'])
def test_w_beyond_phai_xet_ca_cum(sig, sd, cf, vuot):
    """Hai nến trap 0 (đỉnh 110) và 1 (đỉnh 115): đóng 112 chưa vượt cực trị cụm nên không có bằng chứng nào (bỏ lệnh); đóng 116 thì vượt."""
    b = Bars([(102, 110, 100, 103, 0), (103, 115, 99, 104, 0), (*cf, 5)])
    b = b if sd > 0 else b.mirror()
    z = np.zeros(3)
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, bb=z, bs=z, zB=z > 0, zS=z > 0, cvd=z, sess=b.sess, ar20=z + 100)
    for rows in ([('TRAPB', 0), ('TRAPB', 1)], [('TRAPB', 0), ('DIV', 1)], [('DIV', 0), ('STKR', 1)]):
        S = v5.signals(None, P, z == 0, mg([ev(k, i, sd * 97, i_sig=2, side=sd) for k, i in rows]))
        assert len(S) == vuot
        if vuot:
            assert [k for k in v2.WIN_NAMES if S[k].iloc[0]] == ['w_beyond']


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ')
    P = v5.prep(D)
    m = data.split_mask(D, 'DEV')
    C = v5.cands(D, P)
    E = v5.merge(C)
    S = v5.signals(D, P, m)
    return types.SimpleNamespace(D=D, P=P, m=m, N=_dev_end(D), C=C[m[C.i_sig.values]], E=E[m[E.i_sig.values]].reset_index(drop=True), S=S)


def cut_all(R, k):
    """Dựng lại mọi thứ từ dữ liệu cắt cụt còn k nến: (E, S). Bóng và biên độ trung bình đọc từ bộ đệm (test_trap đã kiểm cắt cụt)."""
    d = _cut(R.D, k); d.tpp = R.D.tpp
    P = v5.prep(d)
    e = P['dot_ptr'][k]
    P = {q: (x[:k + 1] if q == 'dot_ptr' else x[:e] if q in ('dot_p', 'dot_side') else x[:k]) if isinstance(x, np.ndarray) else x for q, x in P.items()}
    return v5.entries(d, P), v5.signals(d, P, R.m[:k])


@need_cache
def test_that_khong_nhin_tuong_lai(real):
    """Cắt tại 3 điểm ngẫu nhiên và tại NGAY SAU 5 nến xác nhận: mọi lệnh tới điểm cắt phải y hệt, mọi cột."""
    r = np.random.default_rng(20261228)
    T = real.S[(real.S.i_sig > 20000) & (real.S.i_sig < real.N - 10)]
    ks = [int(k) for k in r.integers(20000, real.N - 10, 3)] + [int(k) + 1 for k in r.choice(T.i_sig.values, 5, replace=False)]
    for k in ks:
        assert k < real.N
        for new, full in zip(cut_all(real, k), (real.E, real.S)):
            full = full[full.i_sig < k].reset_index(drop=True)
            assert len(full) > 500
            pd.testing.assert_frame_equal(new.reset_index(drop=True), full, check_dtype=False)
    assert {'side', 'sl', 'kinds', 'und', 'div2', 'nf'} <= set(real.S.columns)


@need_cache
def test_that_cat_ngay_sau_nen_xac_nhan(real):
    """100 nến xác nhận ngẫu nhiên: xoá sạch mọi nến sau đó thì dòng bóng trap / hấp thụ của chính nến ấy không đổi."""
    P, n = real.P, real.D.n
    A = {f: f(P) for f in (v5.trap_c, v5.ht_c)}
    T = real.S[(real.S.sl_src == 't') & (real.S.i_sig > 3000)]
    for j in np.random.default_rng(7).choice(T.i_sig.values, 100, replace=False):
        w = slice(j - 2000, j + 1)
        Q = {k: x[w] for k, x in P.items() if isinstance(x, np.ndarray) and len(x) == n}
        Q.update(dot_ptr=P['dot_ptr'][j - 2000:j + 2], dot_p=P['dot_p'], dot_side=P['dot_side'])
        for f, full in A.items():
            x, y = f(Q), full[full.i_sig == j].reset_index(drop=True)
            x = x[x.i_sig == 2000].reset_index(drop=True)
            x[['i_key', 'i_k0', 'i_sig']] += j - 2000
            pd.testing.assert_frame_equal(x, y, check_dtype=False)


@need_cache
def test_that_bat_bien_chung(real):
    S, P = real.S, real.P
    j, sd = S.i_sig.values, S.side.values
    assert len(S) > 3000 and real.m[j].all()
    has = lambda k: (S.kinds.values & BIT[k]) > 0
    assert (has('TRAPB') | has('DIV') | has('EXH') | has('STKR')).all()
    assert not has('POCL').any()
    pd.testing.assert_series_equal(v2.conds(P, S.assign(i_key=S.i_k1)).win, S.win)
    assert S.win.all()
    s0 = sd * (P['c'][j] - S.sl.values)
    np.testing.assert_array_equal(s0, S.s0)
    ar = np.array([(P['h'] - P['l'])[i - 19:i + 1].mean() for i in j])
    assert (s0 > 0).all() and (s0 <= 3 * ar + 1e-6).all()
    nf = has('TRAPB').astype(int) + has('ABS') + has('EXH') + (has('DIV') | S.div2.values)
    np.testing.assert_array_equal(nf, S.nf)
    assert ((s0 <= 40) | (nf >= 2)).all() and (s0 > 40).any()
    t = S.sl_src.values == 't'
    np.testing.assert_array_equal(t, has('TRAPB'))
    np.testing.assert_array_equal(S.sl_src.values == 'z', has('STKR') & ~t)
    assert not (S.sl_src == 'a').any()
    assert (sd * (S.sl - S.slw) >= 0)[t].all()
    conf = [trap._conf(P['o'], P['h'], P['l'], P['c'], P['dl'], i, s, 0.6) for i, s in zip(j, sd)]
    assert all(conf) and not S.duplicated(['i_sig', 'side']).any()


@need_cache
def test_that_phan_ky_kieu_hai_tinh_lai(real):
    """div2 và nến đáy / đỉnh cũ của MỌI lệnh khớp bản viết lại theo lời, với đúng số trong docstring: 60 nến, bỏ 2 nến sát cụm."""
    P, S = real.P, real.S
    for r in S.itertuples():
        x = max(min(r.i_k0, r.i_sig) - 70, 0)
        w = slice(x, r.i_sig + 1)
        b = types.SimpleNamespace(n=r.i_sig + 1 - x, h=P['h'][w], l=P['l'][w], sess=P['sess'][w])
        ok, p = ref_div2(b, P['cvd'][w], min(r.i_k0, r.i_sig) - x, r.i_sig - x, r.side, 60, 3)
        assert (r.div2, r.d2_ref) == (ok, p + x if ok else -1)
    assert 200 < S.div2.sum() < len(S) - 200


@need_cache
def test_that_bi_tho_rau_thi_dong_vuot_10_nen(real):
    P, U = real.P, real.S[real.S.und == 1]
    assert len(U) > 30
    for r in U.itertuples():
        w = np.arange(r.i_sig - 10, r.i_sig)
        w = w[P['sess'][w] == P['sess'][r.i_sig]]
        c = P['c'][r.i_sig]
        assert c > P['h'][w].max() if r.side > 0 else c < P['l'][w].min()


@need_cache
def test_that_nen_trap_hai_rau_chi_phia_dai(real):
    P, T = real.P, real.S[real.S.k_TRAPB >= 0]
    two = np.isfinite(P['tbx']) & np.isfinite(P['tsx'])
    seen = 0
    for c in ('k_TRAPB', 'k0_TRAPB'):
        k = T[c].values
        dai, ngan = np.where(T.side > 0, P['lw'][k], P['uw'][k]), np.where(T.side > 0, P['uw'][k], P['lw'][k])
        assert (dai > ngan)[two[k]].all()
        seen += two[k].sum()
    assert seen > 0
    assert ((T.i_sig - T.k_TRAPB).between(1, 5) & (T.i_sig - T.k0_TRAPB).between(1, 5)).all()


def raw_levels(P, B, i, sd):
    """Mức mọi bóng trap của nến i, tính thẳng từ danh sách bóng: hàng 8 tick = tâm ± 3,5 tick; vòng lệnh lớn = đúng giá."""
    top, bot = max(P['o'][i], P['c'][i]), min(P['o'][i], P['c'][i])
    a, z = B['dot_ptr'][i:i + 2]
    f = B['dot_side'][a:z] == -sd
    lo, hi = (B['dot_tick'][a:z][f] - 3.5) / 4, (B['dot_tick'][a:z][f] + 3.5) / 4
    a, z = B['big_ptr'][i:i + 2]
    p = B['big_tick'][a:z][B['big_side'][a:z] == -sd] / 4
    if sd > 0:
        return np.r_[np.maximum(lo[hi <= bot], P['l'][i]), p[p < bot]]
    return np.r_[np.minimum(hi[lo >= top], P['h'][i]), p[p > top]]


@need_cache
def test_that_tinh_lai_stop_loss_bong_trap(real):
    """Tính lại từng nến trap của mọi ứng viên rồi lấy cái xa nhất cho từng lệnh. Một nến trap: đã bị nến giữa thò râu qua, hoặc nến xác
    nhận vượt cả râu lẫn mọi bóng → 1 điểm sau râu nến xác nhận; còn lại → 1 điểm sau bóng trap xa nhất từ nến trap tới nến xác nhận."""
    P, B, C = real.P, bong.load(real.D), real.C[real.C.kind == K('TRAPB')]
    far, lai = {}, {0: 0, 1: 0}
    for r in C.itertuples():
        i, j, sd = r.i_key, r.i_sig, r.side
        H = -P['l'] if sd > 0 else P['h']                                # càng lớn càng xa giá vào
        lv = np.concatenate([raw_levels(P, B, k, sd) for k in range(i, j + 1)])
        b = (-lv if sd > 0 else lv).max()
        und = bool((H[i + 1:j] > H[i]).any())
        w = H[j] if und or H[j] > max(H[i], b) else b
        assert (r.und, -sd * r.sl) == (und, w + BUF)
        far[j, sd] = max(far.get((j, sd), -np.inf), w + BUF)
        lai[und] += 1
    T = real.S[real.S.sl_src == 't']
    assert len(T) > 2000 and min(lai.values()) > 100
    assert all(-r.side * r.sl == far[r.i_sig, r.side] for r in T.itertuples())


@need_cache
def test_that_und_stop_loss_sau_rau_nen_xac_nhan(real):
    """Lệnh und = 1: stop-loss = râu nến xác nhận ∓ 1 điểm; chỉ được xa hơn khi cụm còn nến trap KHÔNG bị thò râu cho mức xa hơn."""
    P, C = real.P, real.C[real.C.kind == K('TRAPB')]
    U = real.S[(real.S.sl_src == 't') & (real.S.und == 1)]
    assert len(U) > 30
    for r in U.itertuples():
        w = P['l'][r.i_sig] - 1 if r.side > 0 else P['h'][r.i_sig] + 1
        if r.sl != w:
            o = C[(C.i_sig == r.i_sig) & (C.side == r.side) & (C.und == 0)]
            assert len(o) and r.side * (r.sl - w) < 0 and r.sl in o.sl.values


@need_cache
def test_that_stop_loss_mep_chuoi(real):
    """Từng ứng viên test lại chuỗi: 1 điểm sau mép xa của chuỗi, trừ khi nến xác nhận vượt mọi nến từ nến test VÀ mép xa → sau râu nến xác nhận.
    Lệnh sl_src = 'z': lấy cái xa nhất trong các chuỗi chung một nến xác nhận."""
    P, C = real.P, real.C[real.C.kind == K('STKR')]
    h, l, far = P['h'], P['l'], {}
    for r in C.itertuples():
        j, t = r.i_sig, r.i_key
        if r.side > 0:
            want = (l[j] if l[j] < min(l[t:j].min(), r.zlo) else r.zlo) - 1
        else:
            want = (h[j] if h[j] > max(h[t:j].max(), r.zhi) else r.zhi) + 1
        assert r.sl == want
        far[j, r.side] = min(far.get((j, r.side), np.inf), r.side * want)
    Z = real.S[real.S.sl_src == 'z']
    assert len(Z) > 500 and all(r.side * r.sl == far[r.i_sig, r.side] for r in Z.itertuples())
    assert (np.where(Z.side > 0, Z.sl <= Z.zlo - 1, Z.sl >= Z.zhi + 1)).all()      # không bao giờ nằm trong chuỗi


# ---------------------------------------------------------------- các nến người học đã soi ngày 18/06/2026 (giờ Việt Nam)
T0 = calendar.timegm((2026, 6, 18, 0, 0, 0)) - 7 * 3600


def at(D, hm):
    t = T0 + int(hm[:2]) * 3600 + int(hm[3:]) * 60
    j = int(np.searchsorted(D.t, t))
    assert D.t[j] == t
    return j


TB, CV, CH, HT_ = 'Bóng trap M1', 'Phân kỳ CVD M1', 'Test lại chuỗi mất cân bằng M1', 'Hấp thụ M1'
EX = [('14:06', -1, f'{TB} + {CV}', 30437.75, {}),
      ('15:05', 1, TB, 30447.75, dict(k_TRAPB='15:02', und=1)),
      ('15:13', -1, TB, 30501.00, dict(k_TRAPB='15:10')),
      ('15:38', 1, CH, 30431.00, dict(sl_src='z')),
      ('16:02', 1, f'{TB} + {CH}', 30390.00, dict(k_TRAPB='15:58', gap=4)),
      ('19:59', -1, TB, 30533.75, dict(k_TRAPB='19:58')),
      ('20:30', -1, f'{TB} + {HT_}', 30605.75, dict(k_TRAPB='20:26')),
      ('20:33', -1, f'{TB} + {HT_}', 30605.75, dict(k_TRAPB='20:30', nf=2)),
      ('20:59', 1, TB, 30414.00, dict(k_TRAPB='20:58', div2=True, d2_ref='20:44', nf=2)),
      ('21:26', -1, f'{TB} + Phân kỳ CVD M5 + Fail Break M5', 30637.75, {}),
      ('22:47', 1, TB, 30495.25, {})]


@need_cache
@pytest.mark.parametrize('hm, sd, ten, sl, kw', EX, ids=[x[0] for x in EX])
def test_1806_co_lenh(real, hm, sd, ten, sl, kw):
    S = real.S[(real.S.i_sig == at(real.D, hm)) & (real.S.side == sd)]
    assert len(S) == 1
    r = S.iloc[0]
    assert (v5.tags(r.kt), r.sl - 294) == (ten, sl)
    for k, v in kw.items():
        assert r[k] == (at(real.D, v) if isinstance(v, str) and ':' in v else v), k
    if hm == '19:59':
        assert r.sl < r.slw
    if hm == '22:47':
        assert r.sl == r.slw == real.P['l'][r.i_sig] - 1
    if hm in ('20:33', '20:59'):
        assert r.s0 > 40


@need_cache
@pytest.mark.parametrize('hm, sd', [('20:27', 1), ('20:49', 1), ('20:43', -1), ('21:27', -1)])
def test_1806_khong_co_lenh(real, hm, sd):
    assert not ((real.S.i_sig == at(real.D, hm)) & (real.S.side == sd)).any()


@need_cache
def test_1806_sell_2043_bi_loai_vi_40_diem(real):
    r = v5.signals(real.D, real.P, real.m, cap=0)
    r = r[(r.i_sig == at(real.D, '20:43')) & (r.side == -1)]
    assert len(r) == 1 and r.s0.iloc[0] > 40 and r.nf.iloc[0] == 1


# ---------------------------------------------------------------- 6 mục kịch bản của trang review
def test_kich_ban_moi_to_hop_dung_mot_muc():
    import ve_v5
    T, D, E, Z, F, A = (1 << v5.iK(k) for k in ('TRAPB', 'DIV', 'EXH', 'STKR', 'FB', 'ABS'))
    cases = [(T, 0), (T | F | A, 0), (T | D, 1), (T | E, 1), (T | Z, 2), (T | Z | D | E, 2), (Z, 3), (Z | D, 3), (Z | E | A, 3),
             (D, 4), (D | E, 4), (E, 5), (E | F, 5)]
    assert ve_v5.kich_ban(pd.DataFrame(dict(kinds=[k for k, _ in cases]))).tolist() == [m for _, m in cases]


@need_cache
def test_kich_ban_phu_het_lenh_that(real):
    import ve_v5
    assert np.bincount(ve_v5.kich_ban(v5.trades(real.D, real.S)), minlength=6).tolist() == [2234, 299, 114, 1303, 1513, 12]
