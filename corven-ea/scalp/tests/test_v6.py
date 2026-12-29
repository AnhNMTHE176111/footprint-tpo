# -*- coding: utf-8 -*-
"""Test v6.py (tín hiệu bản 6, mục 3 của SPEC-BAN6.md): ca dựng tay từng nhánh, đối chiếu bản Python thuần viết theo lời đặc tả, lật gương,
cắt cụt (nến ngẫu nhiên + dữ liệu thật giai đoạn học), và các ca kiểm từ nhận xét của người học (mục 3.5).
Không test nào chấm lệnh trên dữ liệu thật; dữ liệu thật chỉ xét lệnh của giai đoạn học (DEV)."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import r22_ban6 as r22
import v2
import v5
import v6
from trap import BUF, HALF, data
from test_trap import Bars, random_bars, side, need_cache, _cut, _dev_end, SEEDS
from test_v5 import at, I, F, NAN, rnd_dots, P_of

K = v6.iK


# ================================================================ 3.0 bóng chạm thân
def wb(sd, bar, dots=(), bigs=()):
    """Một nến (o, c); dots / bigs = [(giá, phía)], viết theo phía buy; sd = −1 lật gương. -> (cờ phía sd, cờ phía kia)."""
    f = lambda x: (I([0, len(x)]), F([sd * p for p, _ in x]), I([sd * s for _, s in x]))
    b, s = v6._body_dots(F([sd * bar[0]]), F([sd * bar[1]]), *f(dots), *f(bigs))
    return (bool(b[0]), bool(s[0])) if sd > 0 else (bool(s[0]), bool(b[0]))


@side
@pytest.mark.parametrize('oc', [(100, 104), (104, 100)], ids=['nến tăng', 'nến giảm'])
@pytest.mark.parametrize('p, cham', [(102, True), (104 + HALF, True), (104 + HALF + .25, False), (100 - HALF, True), (100 - HALF - .25, False),
                                     (104, True), (110, False), (95, False)],
                         ids=['trong thân', 'chạm mép trên', 'râu trên sát thân', 'chạm mép dưới', 'râu dưới sát thân', 'lấn mép', 'râu trên', 'râu dưới'])
def test_cham_dac(sd, oc, p, cham):
    assert wb(sd, oc, [(p, 1)]) == (cham, False)
    assert wb(sd, oc, [(p, -1)]) == (False, cham)


@side
def test_vong_lenh_lon(sd):
    for p, cham in ((102, True), (104, True), (100, True), (104.25, False), (99.75, False)):
        assert wb(sd, (100, 104), [], [(p, 1)]) == (cham, False)
    assert wb(sd, (100, 104), [(110, 1), (95, 1)], [(102, 1)]) == (True, False)          # chấm ở râu, vòng trong thân


def test_cham_dung_nen():
    a, b = v6._body_dots(F([100] * 3), F([104] * 3), I([0, 0, 1, 2]), F([102, 102]), I([1, -1]), I([0, 0, 0, 0]), F([]), I([]))
    assert a.tolist() == [False, True, False] and b.tolist() == [False, False, True]


# ================================================================ 3.1 cf6
def cf(sd, bar, dot=(1, 0), chuoi=(0, 0), **kw):
    """bar = (o, h, l, c, delta) theo phía buy; dot / chuoi = (phe thắng có, phe thua có) bóng chạm thân / chuỗi mất cân bằng."""
    b = Bars([bar]); b = b if sd > 0 else b.mirror()
    x, z = ([np.array([bool(q)]) for q in (y if sd > 0 else y[::-1])] for y in (dot, chuoi))
    r = v6.cf6(dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, wb=x[0], ws=x[1], zB=z[0], zS=z[1]), **kw)
    assert not r[1 if sd > 0 else 0][0]
    return bool(r[0 if sd > 0 else 1][0])


@side
def test_cf6_tung_cua(sd):
    G_ = (100, 109, 97, 105, 5)                                           # râu trên 4 / 12 = đúng 1/3
    assert cf(sd, G_)
    assert not cf(sd, (100, 109.25, 97, 105, 5))                          # râu 4,25 / 12,25 > 1/3
    assert cf(sd, (100, 109.25, 97, 105, 5), wick=1)
    assert not cf(sd, (100, 109, 97, 105, 0)) and not cf(sd, (100, 109, 97, 105, -5))      # delta
    assert not cf(sd, (105, 109, 97, 105, 5)) and not cf(sd, (106, 109, 97, 105, 5))       # doji, thân ngược
    assert not cf(sd, G_, dot=(0, 1)) and not cf(sd, G_, dot=(0, 0))         # chỉ có bóng phe thua / không có bóng
    assert cf(sd, G_, dot=(0, 0), chuoi=(1, 0)) and not cf(sd, G_, dot=(0, 0), chuoi=(0, 1))      # chuỗi của phe thắng thay được bóng
    assert not cf(sd, G_, dot=(0, 0), chuoi=(1, 0), stk=False)
    assert not cf(sd, (100, 109, 97, 105, -5), chuoi=(1, 0)) and not cf(sd, (100, 109.25, 97, 105, 5), chuoi=(1, 0))      # delta và râu vẫn bắt buộc
    b = Bars([G_])
    assert v6.cf6(dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, wb=np.zeros(1, bool), ws=np.zeros(1, bool)), dot=False)[0][0]


# ================================================================ 3.1 _xn6
def rnd_trap(seed):
    b, r = random_bars(seed)
    ptr, dp, ds = rnd_dots(b, r)
    bptr, bp, bs = rnd_dots(b, r)
    return b, P_of(b, *v5._dot_lv(b.o, b.h, b.l, b.c, ptr, dp, ds, bptr, bp, bs), (ptr, dp, ds))


@pytest.mark.parametrize('kw', [{}, dict(G=3), dict(kill=2), dict(kill=0), dict(both='all'), dict(res=0, und_sl=False), dict(buf=.25)], ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_xn6_rau_1_ra_dung_ban_5(seed, kw):
    _, P = rnd_trap(seed)
    a, b = v5.trap_c(P, **kw), v6.trap_c(P, wick=1.0, **kw)
    assert len(a) > 5
    pd.testing.assert_frame_equal(a[['side', 'i_key', 'i_k0', 'i_sig', 'sl', 'und']].rename(columns=dict(i_key='i_ev')),
                                  b[['side', 'i_ev', 'i_k0', 'i_sig', 'sl', 'und']], check_dtype=False)


@pytest.mark.parametrize('seed', SEEDS)
def test_xn6_cua_rau(seed):
    """Có cửa râu: mỗi nến trap thì nến xác nhận = nến đầu tiên của v5 mà râu ≤ 1/3 — dựng lại bằng cách gọi v5 trên từng G."""
    _, P = rnd_trap(seed)
    A = v6.trap_c(P)
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    j, s = A.i_sig.values, A.side.values
    assert (np.where(s > 0, h[j] - c[j], c[j] - l[j]) <= (h - l)[j] / 3 + 1e-9).all()
    full = {(r.i_ev, r.side): r.i_sig for r in v6.trap_c(P, wick=1.0).itertuples()}
    late = 0
    for r in A.itertuples():
        assert (r.i_ev, r.side) in full and full[r.i_ev, r.side] <= r.i_sig
        late += full[r.i_ev, r.side] < r.i_sig
    assert len(A) < len(full)


@side
def test_xn6_rau_dai_thi_cho_nen_sau(sd):
    """Nến trap đỉnh 110, thân 100–101; nến 1 đóng 95, râu dưới 38 % → bỏ; nến 2 râu ngắn → nến xác nhận."""
    rows = [(100, 110, 99, 101, 5), (100, 100, 87, 92, -5), (95, 96, 89, 90, -5)]
    b = Bars(rows); b = b if sd < 0 else b.mirror()
    lv = F([107, NAN, NAN])
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, uw=b.h - np.maximum(b.o, b.c), lw=np.minimum(b.o, b.c) - b.l,
             tbx=lv if sd < 0 else lv * NAN, tsx=-lv if sd > 0 else lv * NAN)
    r, r1 = v6.trap_c(P), v6.trap_c(P, wick=1.0)
    assert (r.i_sig.tolist(), r1.i_sig.tolist(), r.side.tolist()) == ([2], [1], [sd])
    assert -sd * r.sl.iloc[0] == 108


# ================================================================ 3.2b phân kỳ — ca dựng tay
def mk(sd, pts, dl, sess=None, mbr=2.0, madl=10.0):
    """Nến một giá quanh đường gấp khúc `pts` (viết theo SELL: nhìn đỉnh; high = giá, low = giá − 1). dl = delta. sd = +1 lật gương."""
    p, dl = F(pts), F(dl)
    n = len(p)
    b = Bars(np.c_[p - .5, p, p - 1, p - .5, dl], sess)
    b = b if sd < 0 else b.mirror()
    return dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, seg=np.zeros(n, np.int64), cvd=data.session_cvd(b.dl, b.sess),
                mbr=np.full(n, float(mbr)), madl=np.full(n, float(madl)))


def st(sd, P, j, **kw):
    E, R, T, V = v6.div_state(P, mb=P['mbr'], **{'k_micro': 1.5, **kw})
    u = 1 if sd < 0 else 0
    return int(E[j, u]), int(R[j, u]), int(T[j, u]), (-sd * V[j, u]).tolist()


#       0    1    2    3    4    5    6    7    8    9
PT1 = [100, 103, 106, 110, 106, 102, 105, 109, 112, 109]                     # đỉnh 1 ở nến 3 (110), đỉnh 2 ở nến 8 (112)
DL1 = [0, 0, 0, 50, 0, -60, 0, 0, 20, 0]                                     # CVD tới đỉnh 1 = 50, tới đỉnh 2 = 10


@side
def test_kieu_mot(sd):
    P = mk(sd, PT1, DL1)
    assert st(sd, P, 8) == (8, 3, 1, [10., 50.])
    assert st(sd, P, 9)[:3] == (8, 3, 1)                                     # nến sau, đỉnh vẫn là nến 8 (nến 9 vừa đủ xác nhận nó)
    assert st(sd, P, 7)[:3] == (7, 3, 0)                                     # nến 7 thấp hơn đỉnh cũ: không thể là kiểu một


@side
def test_cvd_chi_kem_vai_hop_dong_thi_khong(sd):
    """Kém đúng M_DIV · madl thì là phân kỳ, thiếu 1 hợp đồng thì không."""
    for d8, t in ((50, 1), (51, 0), (57, 0), (60, 0), (100, 0)):             # CVD đỉnh 2 = −10 + d8; ngưỡng 50 − 10 = 40
        assert st(sd, mk(sd, PT1, DL1[:8] + [d8, 0]), 8)[2] == t, d8
    P = mk(sd, PT1, DL1[:8] + [54, 0])
    assert [st(sd, P, 8, m_div=m)[2] for m in (.5, 1, 2)] == [1, 0, 0]
    assert [st(sd, mk(sd, PT1, DL1[:8] + [51, 0], madl=q), 8)[2] for q in (9, 10)] == [1, 0]


@side
def test_kieu_hai(sd):
    """Đỉnh 2 = 108 thấp hơn đỉnh 1 = 110 đúng 2 điểm; CVD cao hơn hẳn."""
    pt, dl = PT1[:7] + [107, 108, 107], DL1[:8] + [70, 0]                    # CVD đỉnh 2 = 60 = 50 + 10
    f = lambda d2=2.0, mbr=2.0, d8=70, **kw: st(sd, mk(sd, pt, dl[:8] + [d8, 0], mbr=mbr), 8, d2=d2, **kw)[:3]
    assert f() == (8, 3, 2)
    assert f(d8=69)[2] == 0                                                  # chỉ hơn 9
    assert f(d2=1)[2] == 2 and f(d2=.99)[2] == 0                             # cách 2 điểm = 1 × mbr
    assert st(sd, mk(sd, PT1[:7] + [109, 110, 109], dl), 8)[:3] == (8, 3, 2)      # bằng giá đỉnh cũ vẫn là kiểu hai


@side
def test_dinh_cu_cach_qua_D2(sd):
    pt = [100, 110, 120, 130, 120, 102, 105, 107, 108, 107]
    P = mk(sd, pt, DL1[:8] + [200, 0])
    assert st(sd, P, 8, d2=2)[2] == 0 and st(sd, P, 8, d2=10.99)[2] == 0 and st(sd, P, 8, d2=11)[2] == 2


@side
def test_dinh_cu_khac_phien_hoac_qua_60_nen(sd):
    assert st(sd, mk(sd, PT1, DL1, sess=[0] * 5 + [1] * 5), 8)[:3] == (8, -1, 0)
    for k, t in ((60, 1), (61, 0)):
        n = k - 5                                                            # chèn nến đi ngang (nhích 0,25, không tạo swing) giữa hai đỉnh
        pt, dl = PT1[:6] + [102 + .25 * (i % 2) for i in range(n)] + PT1[6:], DL1[:6] + [0] * n + DL1[6:]
        E = st(sd, mk(sd, pt, dl), 8 + n)
        assert (E[0], E[0] - 3, E[2]) == (8 + n, k, t)
    assert st(sd, mk(sd, pt, dl), 8 + n, W=100)[2] == 1


@side
def test_dinh_hien_tai_qua_G(sd):
    """Đỉnh nến 8, đi ngang sau đó: tới 3 nến sau còn dùng được, 4 nến sau thì không."""
    P = mk(sd, PT1[:9] + [110] * 5, DL1[:9] + [0] * 5)
    assert [st(sd, P, j)[2] for j in range(8, 14)] == [1, 1, 1, 1, 0, 0]
    assert [st(sd, P, j, G=5)[2] for j in range(8, 14)] == [1] * 6


@side
def test_ref_back(sd):
    """Đỉnh A 110 (CVD 50), đỉnh B 106 (CVD −60), đỉnh C 112 (CVD −20): so với B thì CVD lên theo giá; so với A thì phân kỳ kiểu một."""
    pt = [100, 105, 110, 105, 101, 103, 106, 101, 106, 112]
    P = mk(sd, pt, [0, 0, 50, 0, -110, 0, 0, 0, 0, 40])
    assert st(sd, P, 9)[:3] == (9, 6, 0)
    assert st(sd, P, 9, ref_back=2)[:3] == (9, 2, 1)
    with pytest.raises(ValueError):
        v6.div_state(P, ref_back=3)


@side
def test_cvd_quanh_dinh(sd):
    """CVD ở đỉnh = lớn nhất lúc mở / đóng của nến p − 1 .. p + 1, nhưng không vượt quá nến j đang xét."""
    dl = [0, 0, 0, 50, 9, -69, 0, 0, 20, 45]                                 # đỉnh 1: nến kế đẩy CVD lên 59; đỉnh 2: 10, nến 9 lên 55
    P = mk(sd, PT1, dl)
    assert st(sd, P, 8)[2:] == (1, [10., 59.])
    assert st(sd, P, 9)[2:] == (0, [55., 59.])                               # tới nến 9 thì hết phân kỳ
    P = mk(sd, PT1, DL1, sess=[0, 0, 0] + [1] * 7)                           # đỉnh 1 là nến đầu phiên: CVD lúc mở = 0, không lấy phiên trước
    assert st(sd, P, 8)[3] == [10., 50.]


# ---------------------------------------------------------------- nến xác nhận của phân kỳ
def pick(sd, rows, E, T, ok):
    """rows (o, h, l, c, δ) theo SELL; E / T / ok theo nến. -> [(j, e, sl)] theo phía sell."""
    b = Bars(rows); b = b if sd < 0 else b.mirror()
    u, n = (1 if sd < 0 else 0), len(rows)
    e, t, z = np.full((n, 2), -1, np.int64), np.zeros((n, 2), np.int64), np.zeros(n, bool)
    e[:, u], t[:, u] = E, T
    k = np.array(ok, bool)
    q, sl = v6._div_pick(b.h, b.l, b.c, e, t, *((z, k) if sd < 0 else (k, z)))
    assert (q[:, 1] == u).all()
    return [(int(j), E[j], float(-sd * x)) for (j, _), x in zip(q, sl)]


@side
def test_pick(sd):
    R = [(100, 110, 99, 105, 0), (105, 109, 100, 101, 0), (101, 108, 95, 96, 0), (96, 97, 90, 91, 0)]
    assert pick(sd, R, [0] * 4, [1] * 4, [1, 1, 1, 1]) == [(0, 0, 111)]          # nến đỉnh tự làm nến xác nhận; mỗi đỉnh một lần
    assert pick(sd, R, [0] * 4, [1] * 4, [0, 0, 1, 1]) == [(2, 0, 111)]
    assert pick(sd, R, [0] * 4, [0, 0, 0, 1], [1, 1, 1, 1]) == [(3, 0, 111)]     # chỉ tính nến mà lúc đó phân kỳ đang đúng
    assert pick(sd, R, [0, 0, 2, 2], [2] * 4, [0, 1, 0, 1]) == [(1, 0, 111), (3, 2, 109)]
    P = [R[0], (105, 112, 100, 101, 0), R[2]]
    assert pick(sd, P, [0] * 3, [1] * 3, [0, 0, 1]) == [(2, 0, 113)]             # thò râu qua: không huỷ, stop-loss sau râu xa nhất
    for c, want in ((110, [(2, 0, 113)]), (110.25, [])):                         # đóng cửa VƯỢT cực trị thì huỷ, bằng thì chưa
        P[1] = (105, 112, 100, c, 0)
        assert pick(sd, P, [0] * 3, [1] * 3, [0, 0, 1]) == want


# ================================================================ 3.2c kiệt sức: _first
def first(sd, rows, ev, known, ok, G=3, sess=None):
    b = Bars(rows, sess); b = b if sd < 0 else b.mirror()
    k, z = np.array(ok, bool), np.zeros(len(rows), bool)
    q, sl = v6._first(b.h, b.l, b.c, b.sess, I([ev]), I([known]), I([sd]), *((z, k) if sd < 0 else (k, z)), G)
    return [(int(q[0, 1]), float(-sd * sl[0]))] if len(q) else []


@side
def test_first(sd):
    R = [(100, 110, 99, 105, 0)] + [(105, 108, 100, 101, 0)] * 6
    on = lambda *j: [i in j for i in range(7)]
    assert first(sd, R, 0, 0, on(0, 1)) == [(0, 111)]                        # nến bằng chứng tự làm nến xác nhận
    assert first(sd, R, 0, 2, on(1, 3)) == [(3, 111)]                        # chưa biết bằng chứng thì chưa xét
    assert first(sd, R, 0, 2, on(2)) == [(2, 111)]                           # chính nến i_known
    assert first(sd, R, 0, 0, on(3)) == [(3, 111)] and first(sd, R, 0, 0, on(4)) == []           # G_O = 3
    assert first(sd, R, 0, 0, on(3), G=2) == [] and first(sd, R, 0, 0, on(5), G=5) == [(5, 111)]
    assert first(sd, R, 0, 1, on(4)) == [(4, 111)]                           # đếm từ i_known, không từ e
    assert first(sd, R, 0, 0, on(2), sess=[0, 0, 1, 1, 1, 1, 1]) == []
    R[1] = (105, 112, 100, 110.25, 0)
    assert first(sd, R, 0, 0, on(2)) == []                                   # nến 1 đóng vượt cực trị → huỷ
    R[1] = (105, 112, 100, 110, 0)
    assert first(sd, R, 0, 0, on(2)) == [(2, 113)]


# ================================================================ 3.2d hấp thụ: đối chiếu v5._ht
@pytest.mark.parametrize('seed', SEEDS)
def test_abs_khop_v5_khi_cung_nen_xac_nhan(seed):
    """Cùng tập nến xác nhận của bản 5 thì phải ra đúng v5.ht_c (kể cả stop-loss)."""
    b, r = random_bars(seed)
    P = P_of(b, dots=rnd_dots(b, r))
    ok = [np.array([v2._cf(b.o, b.h, b.l, b.c, b.dl, j, s, v2.CLV, True) for j in range(b.n)]) for s in (1, -1)]
    a, x = v5.ht_c(P), v6.abs_c(P, ok)
    assert len(a) > 3
    pd.testing.assert_frame_equal(a[['side', 'i_key', 'i_k0', 'i_sig', 'sl', 'n_dot']].rename(columns=dict(i_key='i_ev')),
                                  x[['side', 'i_ev', 'i_k0', 'i_sig', 'sl', 'n_dot']], check_dtype=False)
    assert len(v6.abs_c(P, [ok[0] & False, ok[1]]).query('side > 0')) == 0


def test_stk_loc_theo_cf6():
    Z = pd.DataFrame(dict(side=[1, -1, 1], tf=[1, 5, 5], i_key=[1, 2, 3], i_sig=[2, 3, 4], sl=[9., 20., 8.], zlo=[1., 2, 3], zhi=[4., 5, 6], i_ref=[0, 1, 2]))
    x = v6.stk_c({}, Z, (np.array([0, 0, 1, 1, 0]) > 0, np.array([0, 0, 0, 1, 1]) > 0))
    assert x[['side', 'tf', 'i_ev', 'i_sig', 'sl', 'zlo', 'zhi', 'i_ref']].values.tolist() == [[1, 1, 1, 2, 9, 1, 4, 0], [-1, 5, 2, 3, 20, 2, 5, 1]]


# ================================================================ dữ liệu ngẫu nhiên: đối chiếu, lật gương, cắt cụt
def rnd_P(seed, mirror=False, cut=None):
    """P đủ cho mọi loại bằng chứng; mỗi đoạn dữ liệu 3 phiên."""
    b, r = random_bars(seed)
    dots, bigs = rnd_dots(b, r), rnd_dots(b, r)
    zB, zS = r.random((2, len(b.o))) < .1
    if mirror:
        zB, zS = zS, zB
        b = b.mirror(); dots, bigs = ((p, -x, -s) for p, x, s in (dots, bigs))
    if cut:
        b = b.cut(cut); dots, bigs = ((p[:cut + 1], x[:p[cut]], s[:p[cut]]) for p, x, s in (dots, bigs))
    P = P_of(b, *v5._dot_lv(b.o, b.h, b.l, b.c, *dots, *bigs), dots)
    P['wb'], P['ws'] = v6._body_dots(b.o, b.c, *dots, *bigs)
    P['zB'], P['zS'] = zB[:len(b.o)], zS[:len(b.o)]
    s = b.sess
    P['seg'] = (s // 3).astype(np.int64)
    P['cvd'] = data.session_cvd(b.dl, s)
    P['mbr'], P['madl'] = v6.mbr_micro(P), v6.madl_of(b.dl)          # 'mbr' của P giả = đơn vị biên độ mà phân kỳ dùng
    return P


def ref_swings(P, a, j, k):
    """Máy đỉnh đáy viết theo lời mục 1.1, chạy từ đầu đoạn a tới j. -> (hướng, nến ứng viên, [đỉnh xác nhận], [đáy xác nhận])."""
    h, l, mb = P['h'], P['l'], P['mbr']
    mode, e, tops, bots = 0, None, [], []
    late = lambda x, i, z, s: max(range(i, z + 1), key=lambda t: (s * x[t], t))
    for i in range(a, j + 1):
        need = k * mb[i]
        if mode == 0:
            hi, lo = late(h, a, i, 1), late(l, a, i, -1)
            dn, up = h[hi] - l[i], h[i] - l[lo]
            T, B = hi < i and dn >= need, lo < i and up >= need
            if T and B:
                T = dn > up or (dn == up and P['c'][i] < P['o'][i]); B = not T
            if T:
                tops.append(hi); mode, e = -1, late(l, hi + 1, i, -1)
            elif B:
                bots.append(lo); mode, e = 1, late(h, lo + 1, i, 1)
        elif mode == 1:
            if h[i] >= h[e]:
                e = i
            elif h[e] - l[i] >= need:
                tops.append(e); mode, e = -1, late(l, e + 1, i, -1)
        else:
            if l[i] <= l[e]:
                e = i
            elif h[i] - l[e] >= need:
                bots.append(e); mode, e = 1, late(h, e + 1, i, 1)
    return mode, e, tops, bots


def ref_div(P, j, s, k, back, M, d2, G, W=60):
    """Mục 3.2b tại nến j cho lệnh phía s, chỉ đọc nến ≤ j. -> (e, đỉnh trước, kiểu) hoặc None."""
    sess, sg = P['sess'], P['seg']
    a = min(i for i in range(j + 1) if sg[i] == sg[j])
    mode, e, tops, bots = ref_swings(P, a, j, k)
    seq, want = (tops, 1) if s < 0 else (bots, -1)
    if mode == 0:
        return None
    if mode == want:
        old = seq
    else:
        if not seq:
            return None
        e, old = seq[-1], seq[:-1]
    if j - e > G or sess[e] != sess[j]:
        return None

    def cv(p):
        v = []
        for i in (p - 1, p, p + 1):
            if 0 <= i <= j and sess[i] == sess[p]:
                v += [P['cvd'][i], P['cvd'][i] - P['dl'][i]]                  # CVD lúc đóng, lúc mở
        return max(v) if s < 0 else -min(v)
    px = (lambda i: P['h'][i]) if s < 0 else (lambda i: -P['l'][i])
    q = M * np.abs(P['dl'][j - 20:j]).mean() if j >= 20 else NAN
    for p in old[::-1][:back]:
        if sess[p] != sess[e] or e - p > W:
            continue
        if px(e) > px(p) and cv(e) <= cv(p) - q:
            return e, p, 1
        if px(p) - d2 * P['mbr'][j] <= px(e) <= px(p) and cv(e) >= cv(p) + q:
            return e, p, 2
    return None


GRID = [dict(k_micro=1.5, ref_back=1, m_div=1, d2=2, G=3), dict(k_micro=1, ref_back=2, m_div=.5, d2=4, G=5), dict(k_micro=2, ref_back=2, m_div=.5, d2=1, G=2)]


@pytest.mark.parametrize('kw', GRID, ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_phan_ky_doi_chieu(seed, kw):
    """Trạng thái phân kỳ tại MỌI nến, rồi lệnh, so với bản Python chỉ đọc nến ≤ j."""
    P = rnd_P(seed)
    E, R, T, _ = v6.div_state(P, **kw)
    a = (kw['k_micro'], kw['ref_back'], kw['m_div'], kw['d2'], kw['G'])
    ok, want, cnt = v6.cf6(P, dot=False), [], {1: 0, 2: 0}
    done = set()
    for j in range(len(P['h'])):
        for u, s in enumerate((1, -1)):
            w = ref_div(P, j, s, *a)
            assert (T[j, u] > 0) == (w is not None), (j, s)
            if w is None:
                continue
            assert (E[j, u], R[j, u], T[j, u]) == w
            cnt[w[2]] += 1
            e = w[0]
            x, c = (P['h'], P['c']) if s < 0 else (-P['l'], -P['c'])
            if ok[u][j] and (e, s) not in done and not any(c[t] > x[e] for t in range(e + 1, j)):
                done.add((e, s))
                want.append((s, e, j, -s * (max(x[e:j + 1]) + BUF), w[1], w[2]))
    D_ = v6.div_c(P, ok, **kw)
    assert sorted(D_[['side', 'i_ev', 'i_sig', 'sl', 'i_ref', 'd_type']].itertuples(index=False, name=None)) == sorted(want)
    assert min(cnt.values()) > 3 and len(want) > 1


def five(P):
    """Bốn loại bằng chứng không cần footprint (chuỗi / kiệt sức có nến setup lấy từ v5 / v2, đã test riêng)."""
    ok = v6.cf6(P)
    K_ = pd.DataFrame([dict(side=s, tf=1, e=e, known=e + (e % 3)) for e in range(25, len(P['h']) - 3) for s in (1, -1) if e % 5 == 0 and P['sess'][e] == P['sess'][e + e % 3]])
    return pd.concat([v6.trap_c(P), v6.div_c(P, ok, m_div=.5), v6.exh_c(P, K_, ok), v6.abs_c(P, ok)], ignore_index=True)


@pytest.mark.parametrize('seed', SEEDS)
def test_guong(seed):
    A, B = five(rnd_P(seed)), five(rnd_P(seed, mirror=True))
    B = B.assign(side=-B.side, sl=-B.sl, d_px=-B.d_px, d_ref_px=-B.d_ref_px, d_cvd=-B.d_cvd, d_ref_cvd=-B.d_ref_cvd)
    f = lambda x: x.sort_values(['kind', 'i_sig', 'side', 'i_ev'], ignore_index=True)
    pd.testing.assert_frame_equal(f(A), f(B))
    assert A.kind.nunique() >= 3
    a, b = v6.merge(A), v6.merge(B)
    pd.testing.assert_frame_equal(a[['i_sig', 'side', 'sl', 'nf', 'i_k0', 'i_k1']], b[['i_sig', 'side', 'sl', 'nf', 'i_k0', 'i_k1']])


@pytest.mark.parametrize('seed', SEEDS)
def test_cat_cut(seed):
    P = rnd_P(seed)
    full, S0 = v6.div_state(P), five(P)
    for k in np.random.default_rng(seed).integers(60, 400, 12):
        Q = rnd_P(seed, cut=int(k))
        for x, y in zip(v6.div_state(Q), full):
            np.testing.assert_array_equal(x, y[:k])
        f = lambda x: x[x.i_sig < k].reset_index(drop=True)
        a, b = five(Q), f(S0)
        a, b = (x[x.kind != K('EXH')].reset_index(drop=True) for x in (a, b))        # danh sách nến kiệt sức giả phụ thuộc độ dài
        pd.testing.assert_frame_equal(a, b)


# ================================================================ 3.3 gộp, lọc, tên
GRP = dict(TRAPB='t', STKR='z', DIV='w', EXH='w', ABS='w')


def ev(kind, i_ev, sl, side=1, i_sig=20, i_k0=None, **kw):
    return v6._tab(kind, [side], GRP[kind], i_ev=i_ev, i_k0=i_ev if i_k0 is None else i_k0, i_sig=i_sig, sl=float(sl), **kw)


def mg(*rows):
    return v6.merge(pd.concat(rows, ignore_index=True))


@pytest.mark.parametrize('kinds, src', [(('TRAPB', 'STKR', 'DIV', 'ABS'), 't'), (('STKR', 'DIV', 'EXH'), 'z'), (('DIV', 'ABS'), 'w'), (('EXH',), 'w'), (('ABS',), 'w')])
def test_merge_uu_tien(kinds, src):
    lv = dict(TRAPB=95, STKR=90, DIV=85, EXH=84, ABS=60)
    for sd in (1, -1):
        g = lambda v: v if sd > 0 else 200 - v
        rows = [ev(k, 15, g(lv[k]), sd) for k in kinds]
        for x in (rows, rows[::-1]):
            r = mg(*x).iloc[0]
            assert (r.sl_src, r.sl) == (src, g(dict(t=95, z=90, w=min(lv[k] for k in kinds))[src]))
            assert r.nf == len([k for k in kinds if k != 'STKR'])
            assert v5.has(pd.DataFrame([r]), kinds[0])[0]


def test_merge_cot():
    S = mg(ev('ABS', 18, 80, i_k0=15, n_dot=4), ev('TRAPB', 17, 94), ev('TRAPB', 16, 93, und=1), ev('DIV', 19, 90, i_ref=5, d_type=2, d_px=91., d_ref_px=89., d_cvd=-9., d_ref_cvd=-1.),
           ev('EXH', 17, 88, tf=5), ev('EXH', 18, 89, tf=1), ev('STKR', 19, 87, tf=5, i_ref=2, zlo=88., zhi=92.), ev('STKR', 19, 86, tf=1, i_ref=3, zlo=87., zhi=91.),
           ev('ABS', 18, 80, i_k0=15, i_sig=21), ev('DIV', 20, 82, i_sig=21, i_ref=5, d_type=1), ev('STKR', 19, 110, side=-1, tf=5, i_ref=9))
    a, b, c = S.iloc[1], S.iloc[2], S.iloc[0]
    assert list(zip(S.i_sig, S.side)) == [(20, -1), (20, 1), (21, 1)]
    assert (a.sl_src, a.sl, a.und, a.k_TRAPB, a.k0_TRAPB, a.i_k0, a.i_k1, a.nf) == ('t', 93, 1, 17, 16, 16, 19, 4)       # hấp thụ không kéo dài cụm
    assert (a.k_DIV, a.d_ref, a.d_type, a.d_px, a.d_ref_px, a.d_cvd, a.d_ref_cvd) == (19, 5, 2, 91, 89, -9, -1)
    assert (a.k_EXH, a.exh_tf, a.k0_ABS, a.k_ABS, a.n_dot, a.k_STKR, a.z_ref, a.stk_tf, a.zlo, a.zhi) == (18, 1, 15, 18, 4, 19, 3, 1, 87, 91)
    assert (b.sl_src, b.sl, b.i_k0, b.i_k1, b.is_div1, b.is_div2, b.k_TRAPB) == ('w', 80, 15, 20, True, False, -1)       # stop-loss qua râu: cụm gồm cả hấp thụ
    assert (c.nf, c.is_stk, c.z_ref, c.d_type) == (0, True, 9, 0) and np.isnan(c.d_px)
    assert v6._ten(a) == ('Bóng trap + Phân kỳ CVD (lực sell mạnh hơn mà giá không qua đáy cũ) + Kiệt sức M1 + Hấp thụ + Test lại chuỗi mất cân bằng M1')
    assert v6._ten(b) == 'Phân kỳ CVD (giá phá đáy cũ, CVD không phá) + Hấp thụ'


@pytest.fixture
def sig(monkeypatch):
    """v6.signals6 trên một nến xác nhận giả: nến 70, phía buy, đóng 100."""
    monkeypatch.setattr(v5.trap.feat, 'load', lambda D: None)
    monkeypatch.setattr(v5.trap.feat, 'signed', lambda F_, j, sd: pd.DataFrame({k: np.zeros(len(j)) for k in ('tr_15', 'tr_60', 'tr_240', 'mod_ny')}))

    def run(rows, ar20=100., win=True, mask=True, **kw):
        n = 80
        o, h, l, c = np.full(n, 99.), np.full(n, 150.), np.full(n, 50.), np.full(n, 99.)
        o[70], h[70], l[70], c[70] = (92., 101., 90., 100.) if win else (97., 104., 90., 100.)
        z = np.zeros(n)
        P = dict(o=o, h=h, l=l, c=c, bb=z, bs=z, zB=z > 0, zS=z > 0, ar20=np.full(n, float(ar20)))
        return v6.signals6(None, P, np.full(n, mask), pd.concat([ev(k, 68, 100 - s, i_sig=70) for k, s in rows], ignore_index=True), di_kem=False, **kw)
    return run


def test_loc(sig):
    n = lambda *a, **k: len(sig(*a, **k))
    for k in GRP:
        assert n([(k, 10)]) == 1, k                                          # cả năm loại đều tự ra lệnh, chuỗi được miễn nf ≥ 1
        assert n([(k, 10)], win=False) == (k != 'TRAPB'), k                  # điều kiện "bên thắng" chỉ áp cho lệnh có bóng trap
        assert n([(k, 0)]) == 0 and n([(k, -3)]) == 0
        assert n([(k, 29.75)]) == 1 and n([(k, 30)]) == 0 and n([(k, 30)], cap=0) == 1
        assert n([(k, 24)], ar20=8) == 1 and n([(k, 24.25)], ar20=8) == 0 and n([(k, 24.25)], ar20=8, s_max=0) == 1
    assert n([('TRAPB', 10), ('DIV', 10)], win=False) == 0
    assert n([('TRAPB', 31), ('DIV', 31)]) == 0                              # nhiều bằng chứng cũng không được miễn
    assert n([('DIV', 10)], mask=False) == 0                                 # bảng rỗng vẫn chạy
    r = sig([('TRAPB', 10), ('EXH', 10)]).iloc[0]
    assert (r.s0, r.ar20, r.gap, r.nf, r.ten) == (10, 100, 2, 2, 'Bóng trap + Kiệt sức M1')


# ---------------------------------------------------------------- mục 6: đơn vị biên độ, bằng chứng đi kèm, ghép bối cảnh
@pytest.mark.parametrize('n', [20, 30, 100])
def test_mbr_micro(n):
    r = np.random.default_rng(n)
    k = 260
    l = np.zeros(k); h = r.choice([.25, .5, 1, 2, 5, 9], k); seg = np.repeat([0, 1, 2], [130, 5, 125])
    x = v6.mbr_micro(dict(h=h, l=l, seg=seg), n)
    for j in range(k):
        a = max(int(np.flatnonzero(seg == seg[j])[0]), j - n + 1)
        w = h[a:j + 1]
        np.testing.assert_equal(x[j], max(np.median(w), 1.) if len(w) >= 10 else NAN)
    np.testing.assert_array_equal(v6.mbr_micro(dict(h=h[:150], l=l[:150], seg=seg[:150]), n), x[:150])


def kem_P(sd):
    """80 nến phẳng 99 – 101, đóng 100, lật gương nếu sd = −1; nến 70 là nến xác nhận."""
    n = 80
    return dict(h=np.full(n, 101. if sd > 0 else -99.), l=np.full(n, 99. if sd > 0 else -101.), c=np.full(n, 100. * sd))


def kem_src(sd, e=69, ref=60, t=0, exh=(), ab=()):
    u, n = (0 if sd > 0 else 1), 80
    E, R, T, V = np.full((n, 2), -1), np.full((n, 2), -1), np.zeros((n, 2), int), np.full((n, 2, 2), NAN)
    E[70, u], R[70, u], T[70, u], V[70, u] = e, ref, t, (-5, -9)
    X = pd.DataFrame([dict(side=s * sd, tf=tf, e=e_, known=k) for s, tf, e_, k in exh], columns=['side', 'tf', 'e', 'known']).astype(np.int64)
    A = pd.concat([ev('ABS', 9, 90, i_sig=9)] + [ev('ABS', 69, 90 * sd, s * sd, 70, i_k0=66, n_dot=4) for s in ab], ignore_index=True)
    return dict(div=(E, R, T, V), exh=X, abs=A)


@side
def test_kem(sd):
    def run(rows, P=None, **src):
        S = mg(*[ev(k, i, 90 * sd, sd, 70) for k, i in rows])
        x = v6.kem(P or kem_P(sd), S, kem_src(sd, **src))
        for c in ('sl', 'sl_src', 'i_k0', 'i_k1', 'kinds', 'k_TRAPB'):
            assert x[c].tolist() == S[c].tolist()                            # đi kèm không đổi stop-loss, cụm nến, bằng chứng tự ra lệnh
        return x.iloc[0]
    T = [('TRAPB', 67)]
    r = run(T)
    assert (r.nf, r.nf_kem, r.kem_div, r.kem_exh, r.kem_abs) == (1, 0, False, False, False)
    for t in (1, 2):
        r = run(T, t=t)
        assert (r.nf, r.nf_kem, r.kem_div, r.is_div1, r.is_div2, r.k_DIV, r.d_ref, r.d_cvd, r.d_ref_cvd) == (2, 1, True, t == 1, t == 2, 69, 60, -5, -9)
        assert (r.d_px, r.d_ref_px) == (99. * sd, 99. * sd) and '(đi kèm; ' in v6._ten(r)
    r = run([('DIV', 69)], t=1)                                              # đã tự ra lệnh thì không phải đi kèm
    assert (r.nf, r.nf_kem, r.kem_div) == (1, 0, False)
    P = kem_P(sd); P['c'][69] = 98.75 * sd                                   # nến 69 đóng vượt cực trị của nến 68 → huỷ
    assert run(T, P, e=68, t=1).nf_kem == 0 and run(T, P, e=69, t=1).nf_kem == 1
    assert run(T, P, exh=[(1, 1, 68, 68)]).nf_kem == 0
    # kiệt sức: trong cụm 67 .. 70, đã biết tại nến 70, đúng phía; nhiều cái thì lấy nến muộn nhất, khung nhỏ nhất
    for x, ok in (((1, 1, 67, 67), 1), ((1, 1, 70, 70), 1), ((1, 1, 66, 66), 0), ((1, 5, 69, 71), 0), ((1, 5, 69, 70), 1), ((-1, 1, 69, 69), 0)):
        r = run(T, exh=[x])
        assert (r.nf_kem, r.kem_exh, r.is_exh) == (ok, bool(ok), bool(ok)) and (not ok or (r.k_EXH, r.exh_tf) == (x[2], x[1]))
    r = run(T, exh=[(1, 1, 67, 67), (1, 5, 69, 70), (1, 1, 69, 69)])
    assert (r.k_EXH, r.exh_tf, r.nf_kem) == (69, 1, 1)
    r = run(T, ab=[1])
    assert (r.kem_abs, r.is_abs, r.n_dot, r.k0_ABS, r.k_ABS, r.i_k0, r.nf) == (True, True, 4, 66, 69, 67, 2)
    assert run(T, ab=[-1]).nf_kem == 0 and run([('ABS', 69)], ab=[1]).nf_kem == 0
    r = run(T, t=1, exh=[(1, 1, 69, 69)], ab=[1])
    assert (r.nf, r.nf_kem) == (4, 3)
    x = v6.kem(P, mg(ev('TRAPB', 67, 90 * sd, sd, 70)), None).iloc[0]
    assert (x.nf, x.nf_kem, x.kem_div) == (1, 0, False)


def test_ghep_giu_thu_tu(monkeypatch):
    """bc.context đưa cột nào vào thì cột đó, không đổi số dòng, thứ tự, index; ban6 chỉ giữ ba bối cảnh được vào."""
    ctx = ['range', 'zone', 'khac', 'pha_range', 'xu_huong', 'dao_chieu']
    nh = [k if k in bc.NHOM else 'thuan_ct' for k in ctx]
    S = pd.DataFrame(dict(i_sig=[3, 1, 2, 9, 5, 4], a=range(6)))
    monkeypatch.setattr(bc, 'context', lambda D, P, s, N=None, **k: pd.DataFrame(dict(ctx=ctx, nhom=nh), index=s.index))
    monkeypatch.setattr(v6, 'signals6', lambda *a, **k: S)
    x = v6.boi_canh(None, None, S)
    pd.testing.assert_frame_equal(x, S.assign(ctx=ctx, nhom=nh))
    y = v6.ban6(None, None, None, gio=False)
    assert y.ctx.tolist() == ['zone', 'pha_range', 'xu_huong', 'dao_chieu'] and y.a.tolist() == [1, 3, 4, 5] and y.index.tolist() == [0, 1, 2, 3]
    with pytest.raises(AssertionError):
        v6.boi_canh(None, None, S.assign(ctx='x'))                           # trùng tên cột


@side
def test_truoc_weak(sd):
    T = pd.DataFrame(dict(side=sd, fill=100. * sd, s=5., weak=[x * sd for x in (110., 109.75, 120., NAN)]))
    assert r22.truoc_weak(T).tolist() == [True, False, True, False]          # đích = 110; tới đúng đỉnh cũ vẫn là "trước"


def test_mo_sl():
    T = pd.DataFrame(dict(res_p=[2, 2, 2, 2, 1], s=10., mfe=[4.9, 5., 10., 15., 0.], sure=[True, True, True, False, True]))
    M = pd.DataFrame(dict(nhan=[r22.NHAN[0], r22.NHAN[2], r22.NHAN[2], r22.NHAN[3], r22.NHAN[0]]))
    q = r22.mo_sl(T, M)
    assert (q['lenh'], q['thua'], q['M1_khong_phan_xu']) == (5, 4, 25)
    assert [q[k] for k in r22.NHAN] == [25, 0, 50, 25] and [q[k] for k, _, _ in r22.MFE] == [25] * 4


def test_luat_cu(sig, monkeypatch):
    for m, k in ((v6, 'S_CAP'), (v6, 'CAP_CU'), (v6, 'STK_CF'), (v6.giocam, 'TIN'), (v6.giocam, 'LICH'), (v6.vung, 'ZONE'), (v6.vung, 'RANGE_M1')):
        monkeypatch.setattr(m, k, getattr(m, k))                             # trả lại sau test
    v6.luat_cu()
    n = lambda *a: len(sig(*a))
    assert n([('DIV', 40)]) == 1 and n([('DIV', 40.25)]) == 0 and n([('TRAPB', 41), ('DIV', 41)]) == 1
    assert v6.giocam.TIN == v6.giocam.TIN_CU and not v6.STK_CF and v6.vung.RANGE_M1 == 'cu'


def test_trades6(monkeypatch):
    got = {}
    monkeypatch.setattr(v6.trap, 'score', lambda D, S, **kw: got.update(kw, n=len(S)) or 'T')
    monkeypatch.setattr(v6.giocam, 'ap', lambda D, T, **kw: (T, kw))
    S, f = pd.DataFrame(dict(a=[1, 2, 3])), np.array([True, False, True])
    assert v6.trades6(None, S, f, gio=False) == 'T' and got == dict(rr=2.0, max_bars=240, one=False, n=2, smax=30 - 1e-9)
    assert v6.trades6(None, S) == ('T', dict(cost=.5)) and v6.trades6(None, S, gio=dict(truoc=5)) == ('T', dict(cost=.5, truoc=5))      # mặc định BẬT


def test_mac_dinh():
    assert (v6.WICK_CF, v6.G_O, v6.K_MICRO, v6.REF_BACK, v6.M_DIV, v6.D2, v6.W_DIV) == (1 / 3, 3, 2, 1, 1, 2, 60)
    assert v6.MBR_N == 30 and v6.cau_truc.MBR_FLOOR == 1
    assert (v6.S_CAP, v6.CAP_CU, v6.STK_CF, v6.S_MAX, v5.G_TRAP) == (30, 0, True, 3, 5)


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v6.prep(D); m = data.split_mask(D, 'DEV')
    B = v6.base6(D, P)
    C = v6.cands(D, P, B)
    return types.SimpleNamespace(D=D, P=P, m=m, B=B, C=C[m[C.i_sig.values]], S=v6.signals6(D, P, m, C))


@need_cache
def test_that_khong_nhin_tuong_lai(real):
    """Cắt dữ liệu tại 2 điểm ngẫu nhiên và NGAY SAU 4 nến xác nhận (mỗi loại bằng chứng ít có một cái): mọi lệnh trước đó y hệt, mọi cột."""
    r = np.random.default_rng(6)
    N, S = _dev_end(real.D), real.S
    pool = S[(S.i_sig > 20000) & (S.i_sig < N - 10)]
    ks = [int(k) for k in r.integers(20000, N - 10, 2)] + [int(r.choice(pool.i_sig.values[pool[f].values])) + 1 for f in ('is_div1', 'is_div2', 'is_exh', 'is_abs')]
    for k in ks:
        d = _cut(real.D, k); d.tpp = real.D.tpp
        P = v6.prep(d)
        assert len(P['wb']) == len(P['mbr']) == k
        e = P['dot_ptr'][k]
        P = {q: (x[:k + 1] if q == 'dot_ptr' else x[:e] if q in ('dot_p', 'dot_side') else x[:k]) if isinstance(x, np.ndarray) else x for q, x in P.items()}
        full = S[S.i_sig < k].reset_index(drop=True)
        assert len(full) > 500
        pd.testing.assert_frame_equal(v6.signals6(d, P, real.m[:k]), full, check_dtype=False)


@need_cache
def test_that_bang_review(real):
    """Bảng dùng chung với trang review: cùng dòng, cùng thứ tự với signals6; T sắp theo i_sig; bối cảnh của T = bối cảnh của S; cắt cụt."""
    N = bc.Nguon(real.D)
    S, T = v6.bang_review(real.D, real.P, real.m, N)
    pd.testing.assert_frame_equal(S[real.S.columns], real.S)
    assert (np.diff(T.i_sig) >= 0).all() and real.m[T.i_sig.values].all() and T.index.equals(pd.RangeIndex(len(T)))
    x = S.set_index(['i_sig', 'side']).loc[list(zip(T.i_sig, T.side))]
    for c in ('ctx', 'hop_luu', 'z_id', 'nf', 'ten', 'pb', 'lb_side'):
        assert (x[c].values == T[c].values).all()
    assert S.ctx.isin(bc.UU_TIEN).all() and (T.moc_cam == '').all() and 0 <= (S.moc_cam == '').sum() - len(T) < 40
    y = v6.ban6(real.D, real.P, real.m, N)
    pd.testing.assert_frame_equal(y, S[S.nhom.isin(bc.VAO3) & (S.moc_cam == '')].drop(columns='moc_cam').reset_index(drop=True))
    assert set(y.nhom) == set(bc.VAO3) and set(y.ct_hoi[y.nhom == 'thuan_ct']) == {'nông', 'sâu'}
    S0, T0 = v6.bang_review(real.D, real.P, real.m, N, gio=False)            # tắt luật giờ: đúng bảng chấm cũ
    assert (S0.moc_cam == '').all() and 'dong_som' not in T0
    pd.testing.assert_frame_equal(T0, v6.trap.score(real.D, S0, rr=2.0, max_bars=240, one=False, smax=29.999))
    assert T.s.max() < 30 and S.s0.max() < 30
    pd.testing.assert_frame_equal(S0.drop(columns='moc_cam'), S.drop(columns='moc_cam'))
    # cắt dữ liệu ngay sau nến xác nhận của một lệnh bản 6: mọi dòng trước đó y hệt, kể cả cột bối cảnh
    k = int(np.random.default_rng(4).choice(y.i_sig.values[y.i_sig.values > 30000])) + 1
    d = _cut(real.D, k); d.tpp = real.D.tpp
    P = v6.prep(d)
    e = P['dot_ptr'][k]
    P = {q: (v[:k + 1] if q == 'dot_ptr' else v[:e] if q in ('dot_p', 'dot_side') else v[:k]) if isinstance(v, np.ndarray) else v for q, v in P.items()}
    Z = N.Z[N.Z.i_known < k]
    M = bc.Nguon(d, Z=Z.assign(i_exp=Z.i_exp.clip(upper=k - 1)), cache=False)
    full = S[S.i_sig < k].drop(columns='moc_cam').reset_index(drop=True)
    assert len(full) > 500
    pd.testing.assert_frame_equal(v6.boi_canh(d, P, v6.signals6(d, P, real.m[:k]), M), full, check_dtype=False)


@need_cache
def test_that_di_kem_khong_doi_tap_lenh(real):
    """Không còn luật 40 điểm: đếm bằng chứng đi kèm không đổi tập lệnh, chỉ đổi nf."""
    a, b = v6.signals6(real.D, real.P, real.m, base=real.B, di_kem=False), real.S
    ka, kb = (set(zip(x.i_sig, x.side)) for x in (a, b))
    assert ka == kb and (b.nf_kem >= 1).any() and (a.nf_kem == 0).all()


@need_cache
def test_that_bat_bien(real):
    S, P = real.S, real.P
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    j, sd = S.i_sig.values, S.side.values
    assert len(S) > 1000 and real.m[j].all() and not S.duplicated(['i_sig', 'side']).any()
    assert (sd * (c[j] - o[j]) > 0).all() and (sd * P['dl'][j] > 0).all()
    assert (np.where(sd > 0, h[j] - c[j], c[j] - l[j]) <= (h - l)[j] / 3 + 1e-9).all()
    f = ~S.is_trap.values
    bg, ch = np.where(sd > 0, P['wb'][j], P['ws'][j]), np.where(sd > 0, P['zB'][j], P['zS'][j])
    assert (bg | ch)[f].all() and (~bg)[f].any() and not (bg | ch)[~f].all()
    assert S.win.values[~f].all() and ((S.nf >= 1) | S.is_stk).all() and (S.s0 < 30).all() and (S.s0 <= 3 * S.ar20).all()
    tu = lambda k: v5.has(S, k)                                              # bằng chứng tự ra lệnh
    for k, co, dk in (('DIV', S.is_div1 | S.is_div2, S.kem_div), ('EXH', S.is_exh, S.kem_exh), ('ABS', S.is_abs, S.kem_abs)):
        assert not (tu(k) & dk).any() and ((tu(k) | dk) == co).all() and dk.any()
    assert (S.nf == S.is_trap.astype(int) + (S.is_div1 | S.is_div2) + S.is_exh + S.is_abs).all()
    assert (S.nf_kem == S.kem_div.astype(int) + S.kem_exh + S.kem_abs).all()
    e = S[S.kem_exh]
    assert ((e.i_k0 <= e.k_EXH) & (e.k_EXH <= e.i_sig)).all() and (S.n_dot[S.is_abs] >= 3).all()
    w = S.sl_src.values == 'w'
    np.testing.assert_array_equal(S.sl[w], S.slw[w])                         # stop-loss râu cụm = râu xa nhất i_k0 .. i_sig ± 1 điểm
    np.testing.assert_array_equal(S.sl_src == 't', S.is_trap)
    for k, G in (('k_DIV', 3), ('k_EXH', 7), ('k_TRAPB', 5)):
        x = (S.i_sig - S[k])[S[k] >= 0]
        assert x.between(0 if k != 'k_TRAPB' else 1, G).all() and len(x) > 10
    assert (S.i_k0 <= S.i_k1).all() and (S.i_k1 <= S.i_sig).all() and (S.is_div1 & S.is_div2).sum() == 0
    d = S[S.k_DIV >= 0]
    assert ((d.k_DIV - d.d_ref).between(1, 60)).all() and (P['sess'][d.k_DIV] == P['sess'][d.d_ref]).all()
    np.testing.assert_array_equal(d.d_px, np.where(d.side < 0, h[d.k_DIV], l[d.k_DIV]))
    far = -d.side * (d.d_px - d.d_ref_px)
    dc = -d.side * (d.d_cvd - d.d_ref_cvd)
    assert ((far > 0) == d.is_div1).all() and (np.where(d.is_div1, -dc, dc) >= P['madl'][d.i_sig] - 1e-9).all()


@need_cache
def test_that_doi_chieu_phan_ky(real):
    """600 nến ngẫu nhiên của giai đoạn học: trạng thái phân kỳ khớp bản Python thuần (chạy trên 3.000 nến gần nhất)."""
    P, T, mb = real.P, v6.div_state(real.P), v6.mbr_micro(real.P)
    r = np.random.default_rng(1)
    hit = 0
    J = np.r_[r.choice(np.flatnonzero(real.m)[3000:], 200), r.choice(np.flatnonzero((T[2] > 0).any(axis=1) & real.m), 100)]
    for j in J:
        a = max(int(j) - 1500, 0)
        Q = {k: P[k][a:j + 1] for k in ('o', 'h', 'l', 'c', 'dl', 'cvd', 'sess', 'seg', 'madl')}
        Q['mbr'] = mb[a:j + 1]
        for u, s in enumerate((1, -1)):
            w = ref_div(Q, int(j) - a, s, 2, 1, 1, 2, 3)
            got = (T[0][j, u] - a, T[1][j, u] - a, T[2][j, u]) if T[2][j, u] else None
            assert got == w
            hit += w is not None
    assert hit >= 100


@need_cache
def test_that_rau_1_la_trap_c_ban_5(real):
    a, b = v5.trap_c(real.P), v6.trap_c(real.P, wick=1.0)
    f = lambda x: x[real.m[x.i_sig.values]].reset_index(drop=True)
    pd.testing.assert_frame_equal(f(a)[['side', 'i_k0', 'i_sig', 'sl', 'und']], f(b)[['side', 'i_k0', 'i_sig', 'sl', 'und']], check_dtype=False)


@need_cache
def test_that_bong_cham_than(real):
    """Khớp cột "chạm" của out/mo_nhan_xet_v5.txt (agent khác tính)."""
    for hm, b, s in (('21:47', 1, 1), ('21:48', 1, 1), ('21:49', 0, 1), ('23:37', 0, 0), ('23:39', 0, 0), ('23:40', 0, 1), ('23:50', 0, 0), ('14:34', 1, 1),
                     ('29:44', 1, 0), ('14:33', 0, 0), ('26:22', 1, 0), ('30:48', 0, 0)):
        j = at(real.D, hm)
        assert (real.P['wb'][j], real.P['ws'][j]) == (b, s), hm


# ---------------------------------------------------------------- ca kiểm mục 3.5 với tham số mặc định (24:00 trở đi = ngày 19/06, giờ VN)
def lenh(R, hm, sd):
    return R.S[(R.S.i_sig == at(R.D, hm)) & (R.S.side == sd)]


@need_cache
def test_ca_2_hai_cap_dinh_0222_khong_phai_phan_ky(real):
    """02:26 – 02:29 không phân kỳ với 02:22 / 02:23. Ghi nhận hiện trạng: với đơn vị biên độ 30 nến (mặc định) không phân kỳ với đỉnh nào;
    với 20 nến, đỉnh liền trước là 02:00 và so với NÓ thì là kiểu hai (lý do chọn 30)."""
    ref = (at(real.D, '26:22'), at(real.D, '26:23'))
    for n, t in ((20, 2), (30, 0), (100, 0)):
        E, R, T, _ = v6.div_state(real.P, mbr_n=n)
        for e, js in (('26:26', ['26:26']), ('26:27', ['26:27', '26:28']), ('26:29', ['26:29', '26:30', '26:31', '26:32'])):
            for hm in js:
                j = at(real.D, hm)
                assert (E[j, 1], T[j, 1]) == (at(real.D, e), t)
                assert T[j, 1] == 0 or R[j, 1] not in ref
                assert n > 20 or R[j, 1] == at(real.D, '26:00')


@need_cache
def test_ca_1_sell_2149(real):
    """Mặc định (K_MICRO = 2): đỉnh liền trước của 21:48 là 21:24 → kiểu một, thành lệnh. K_MICRO = 1,5: đỉnh liền trước là 21:40, CVD cũng cao hơn."""
    j = at(real.D, '21:49')
    for k, p, t in ((2, '21:24', 1), (1.5, '21:40', 0)):
        E, R, T, _ = v6.div_state(real.P, k_micro=k)
        assert (E[j, 1], R[j, 1], T[j, 1]) == (at(real.D, '21:48'), at(real.D, p), t)
    r = lenh(real, '21:49', -1)
    assert len(r) == 1 and (r.sl.iloc[0] - 294, r.is_div1.iloc[0], r.kem_div.iloc[0]) == (30661.75, True, False)


@need_cache
def test_ca_4_hai_day_2044_2058(real):
    """Trung vị 20 / 30 nến: đáy liền trước của 20:58 là 20:44, kiểu hai. Trung vị 100 nến phản ứng chậm nên không tái hiện được."""
    j = at(real.D, '20:58')
    for n, ok in ((20, True), (30, True), (100, False)):
        E, R, T, _ = v6.div_state(real.P, mbr_n=n)
        assert E[j, 0] == j and ((R[j, 0], T[j, 0]) == (at(real.D, '20:44'), 2)) == ok


@need_cache
def test_ca_5_buy_0544(real):
    """Nến 05:44 đạt cf6 nhưng không bằng chứng nào."""
    j = at(real.D, '29:44')
    assert v6.cf6(real.P)[0][j] and v6.div_state(real.P)[2][j, 0] == 0
    assert not ((real.C.i_sig == j) & (real.C.side == 1)).any() and not len(lenh(real, '29:44', 1))


@need_cache
def test_ca_3_sell_1433_khong_con(real):
    assert not len(lenh(real, '14:33', -1))
    j = at(real.D, '14:33')
    assert not v6.cf6(real.P, dot=False)[1][j] and not real.P['ws'][j]       # râu dưới 38 % và cũng không có bóng sell


@need_cache
@pytest.mark.parametrize('hm, sd', [('26:35', 1), ('27:33', -1), ('30:51', -1)], ids=['lệnh 53', 'lệnh 57', 'lệnh 68'])
def test_ba_lenh_vao_dung_mat_vi_khong_co_bong(real, hm, sd):
    """Ghi nhận hiện trạng (không phải mong muốn): nến xác nhận của ba lệnh đạt thân / delta / râu nhưng không có bóng phe thắng chạm thân."""
    j, u = at(real.D, hm), 0 if sd > 0 else 1
    assert not len(lenh(real, hm, sd))
    assert v6.cf6(real.P, dot=False)[u][j] and not v6.cf6(real.P)[u][j]
