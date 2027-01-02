# -*- coding: utf-8 -*-
"""Test v10.py (bản 10, SPEC-BAN10.md): ca dựng tay cho từng thay đổi (cả hai phía, lật gương), đối chiếu bản Python thuần viết theo lời đặc tả, bộ
công tắc CU9 ra đúng bản 9 tới từng cột, các lệnh người học đã chấm, và không nhìn tương lai. Dữ liệu thật chỉ xét giai đoạn học."""
import os
import types

import numpy as np
import pandas as pd
import pytest

import bc
import r27_ban7 as r27
import r28_ban8 as r28
import trap
import v2
import v8
import v9
import v10
import ve_v7
import vung
from trap import BUF, HALF, data
from test_trap import Bars, need_cache as _nc, side, conf_ref, _dev_end, SEEDS
from test_v5 import rnd, rnd_dots, F, I, NAN
from test_v8 import P8, guong, khoa8, them, KEY, MID, POKE
from test_v7 import _cat, rnd_b

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace


def test_mac_dinh():
    assert (v10.D_SL, v10.K_DM, v10.W_DM, v10.K_CAP, v10.N_THUA) == (0.25, 1.0, 0.25, 1.6, 3)
    assert v10.CU9 == dict(trap_kw=dict(slv='mep', buf=1.0, kdm=0.0), manh_stk=False, k_cap=0.0, rtz_kw=dict(ro=False))
    assert v10.tran([10., 18.75, 20., 26.5]).tolist() == [30., 30., 32., 1.6 * 26.5] and v10.tran([50.], 0).tolist() == [30.]


# ================================================================ nến trap và nến xác nhận
def P10(b, tb, ts, r, lui=True):
    """P ngẫu nhiên đủ khoá cho trap_c10: giá chấm bóng = mép hàng lùi về phía thân nến 0 .. 1,75 điểm."""
    P = P8(b, tb, ts, r)
    d = r.integers(0, 8, (2, b.n)) / 4 if lui else np.zeros((2, b.n))
    P['tbg'], P['tsg'] = tb - d[0], ts + d[1]
    return P


@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c10_tat_cong_tac_ra_dung_ban_8(seed):
    b, tb, ts, r = rnd(seed)
    P = P10(b, tb, ts, r)
    A = v10.trap_c10(P, slv='mep', buf=BUF, kdm=0.0)
    pd.testing.assert_frame_equal(A, v8.trap_c8(P))
    B = v10.trap_c10(P, kdm=0.0)                                               # chỉ đổi chỗ đặt stop-loss: cùng nến, khác giá
    assert B.i_sig.tolist() == A.i_sig.tolist() and (B.sl.values != A.sl.values).any() and len(A) > 20
    gan = A.side.values * (B.sl.values - A.sl.values)
    assert (gan >= .75 - 1e-9).all()                                           # stop-loss luôn gần giá vào hơn bản 8 ít nhất 0,75 điểm


@pytest.mark.parametrize('kdm, wdm', [(1.0, .25), (.5, .5), (0., .25)])
@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c10_doi_chieu(seed, kdm, wdm):
    """Viết lại theo lời đặc tả mục 1 và 2, không cộng dồn trạng thái."""
    b, tb, ts, r = rnd(seed)
    P = P10(b, tb, ts, r)
    arr, keys = khoa8(b, tb, ts)
    winb, wins = v8.win_nen(P)
    want, them_ = [], 0
    for i, sd, _, ext, edge, edge2, yeu in keys:
        ch = lambda j: P['tsg'][j] if sd > 0 else P['tbg'][j]                   # giá chấm bóng trap của nến j
        duoi = lambda j: (b.h[j] - b.c[j]) if sd > 0 else (b.c[j] - b.l[j])
        du = lambda j: abs(b.dl[j]) >= .05 * P['madl'][j]
        cd = P['wb'] if sd > 0 else P['ws']
        win = winb if sd > 0 else wins
        rg = b.h - b.l
        vuot = lambda j, t: b.c[j] > b.h[t] if sd > 0 else b.c[j] < b.l[t]
        xa = lambda js: (min if sd > 0 else max)(ch(t) for t in js if np.isfinite(ch(t))) - sd * .25
        if not yeu and rg[i] > 0 and sd * (b.c[i] - b.o[i]) > 0 and sd * b.dl[i] > 0 and du(i) and duoi(i) <= rg[i] / 3 + 1e-9 and (abs(b.c[i] - b.o[i]) >= rg[i] / 2 - 1e-9 or cd[i]):
            want.append((sd, i, i, xa([i]), 0)); continue
        for j in range(i + 1, min(i + 8, b.n - 1) + 1):
            if b.sess[j] != b.sess[i] or any(sd * (ext - b.c[t]) > 1 for t in range(i + 1, j)):
                break
            if not conf_ref(b, j, sd, .6) or not du(j):
                continue
            if not sd * (b.c[j] - edge) > 0:
                dot, dm = cd[j] and duoi(j) <= rg[j] / 3 + 1e-9, kdm > 0 and abs(b.dl[j]) >= kdm * P['madl'][j] and duoi(j) <= wdm * rg[j] + 1e-9
                if not (dot or dm) or not sd * (b.c[j] - edge2) > 0:
                    continue
            und = any((ext - b.l[t] if sd > 0 else b.h[t] - ext) > 0 for t in range(i + 1, j))
            if (yeu and not vuot(j, i)) or (und and not all(vuot(j, t) for t in range(i, j))) or not (win[j] or vuot(j, i)):
                continue
            want.append((sd, i, j, xa(range(i, j + 1)), int(und))); break
    A = v10.trap_c10(P, kdm=kdm, wdm=wdm)
    got = list(zip(A.side.tolist(), A.i_k0.tolist(), A.i_sig.tolist(), A.sl.tolist(), A.und.tolist()))
    assert sorted(got) == sorted(want) and len(want) > 20
    M = v10.trap_c10(dict(guong(P), tbg=-P['tsg'], tsg=-P['tbg']), kdm=kdm, wdm=wdm)      # lật gương
    assert sorted((-a, i, j, -x, u) for a, i, j, x, u in zip(M.side.tolist(), M.i_k0.tolist(), M.i_sig.tolist(), M.sl.tolist(), M.und.tolist())) == sorted(got)


@side
def test_nen_xac_nhan_bang_delta_manh(sd):
    """Nến trap sell: thân 101 – 104 (giá đóng 104). Nến sau đóng 102 — mới vào trong thân, chưa xuống dưới 101: chỉ nhận khi delta đủ mạnh và râu dưới ngắn."""
    def f(cf, madl=23., **kw):
        b = Bars([(101, 112, 100, 104, 5), cf])
        x = np.full(2, NAN); y = x.copy(); x[0] = 108.
        z = np.zeros(2, bool); md = np.full(2, madl)
        P = dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess, madl=md, tbx=x + 1, tsx=y, tbg=x, tsg=y, uw=b.h - np.maximum(b.o, b.c), lw=np.minimum(b.o, b.c) - b.l,
                 wb=z, ws=z, bb=z * 1., bs=z * 1., zB=z, zS=z)
        if sd > 0:
            P = dict(guong(P), tbg=-P['tsg'], tsg=-P['tbg'])
        A = v10.trap_c10(P, **kw)
        return [(int(j), -sd * s) for j, s in zip(A.i_sig, A.sl)]
    ok = (109, 110, 101.75, 102, -23)
    assert f(ok) == [(1, 108.25)]                                             # delta đúng bằng trung bình; stop-loss cách giá chấm 108 đúng 0,25 điểm
    assert f((109, 110, 101.75, 102, -22)) == [] and f(ok, kdm=0.) == [] and f(ok, kdm=.9) == [(1, 108.25)]
    assert f((109, 110, 99, 102, -23)) == []                                  # râu dưới 3 / 11 > 1/4
    assert f((109, 110, 99.5, 102, -23), wdm=.25) == [(1, 108.25)]            # râu dưới 2,5 / 10,5 < 1/4
    assert f((109, 110, 103.75, 104, -50)) == []                              # chưa vào trong thân nến trap
    assert f(ok, madl=NAN) == [] and f(ok, slv='mep', buf=1.) == [(1, 110.)]


# ================================================================ giá chấm bóng
@need_cache
def test_gia_cham_dung_gia_ve_tren_chart(real):
    """dot_g = đúng giá trang vẽ chấm (ve_v7.gia_nang_nhat); tbg / tsg nằm trong hàng của bóng trap xa nhất."""
    P, D = real.P, real.D
    pt, e = P['dot_ptr'], _dev_end(real.D)
    i = np.repeat(np.arange(len(pt) - 1), np.diff(pt)); q = np.random.default_rng(1).choice(pt[e], 3000, replace=False)
    import bong
    Bg = bong.load(D)
    hang = np.rint((P['dot_p'][q] * 4 - 7.5) / 8).astype(int)
    dd = [[int(a), int(r), int(s), float(v)] for a, r, s, v in zip(i[q], hang, P['dot_side'][q], Bg['dot_val'][q])]
    assert (ve_v7.gia_nang_nhat(D, 0, dd) / 4 == P['dot_g'][q]).all()
    for g, x, s in ((P['tbg'], P['tbx'], 1), (P['tsg'], P['tsx'], -1)):
        k = np.flatnonzero(np.isfinite(g[:e]))
        d = s * (x[k] - g[k])
        assert len(k) > 3000 and (d >= -1e-9).all() and (d <= 2 * HALF + 1e-9).all() and d.max() == 1.75 and (np.isfinite(g) == np.isfinite(x)).all()
        assert (P['h'][k] >= g[k]).all() and (P['l'][k] <= g[k]).all()


# ================================================================ test xong chuỗi rồi đóng mạnh hẳn
def stk(rows, sd, lo=100., hi=104., z=0, sess=None, madl=10., look=20, Gb=2, kdl=.05):
    """Ca viết theo phía BUY, sd = −1 thì lật gương. Nến z tạo chuỗi [lo, hi]."""
    b = Bars(rows, sess); n = b.n
    b = b if sd > 0 else b.mirror()
    zz = np.zeros(n, bool); zz[z] = True
    a, c = (lo, hi) if sd > 0 else (-hi, -lo)
    return v10._stk10(b.o, b.h, b.l, b.c, b.dl, np.full(n, madl), b.sess, zz, np.full(n, a), np.full(n, c), sd, look, Gb, .5, 1 / 3, kdl)


TAO, TEST, MANH = (100, 110, 100, 109, 50), (109, 109, 103, 105, -8), (105, 112, 104, 111, 0)


@side
def test_stk_dong_manh_hon_sau_khi_test(sd):
    assert stk([TAO, TEST, MANH], sd) == [(2, 1, 0)]                           # delta bằng 0 vẫn được
    assert stk([TAO, TEST, (105, 112, 104, 111, -.5)], sd) == [(2, 1, 0)] and stk([TAO, TEST, (105, 112, 104, 111, -1)], sd) == []      # delta ngược quá 5 %
    assert stk([TAO, (109, 109, 104.25, 105, -8), MANH], sd) == [] or stk([TAO, (109, 109, 104.25, 105, -8), MANH], sd)[0][1] == 2      # nến 1 chưa chạm mép gần
    assert stk([TAO, TEST, (105, 112, 104, 109, 0)], sd) == []                 # đóng 109 = đỉnh nến test, chưa vượt
    assert stk([TAO, TEST, (105, 115, 104, 111, 0)], sd) == []                 # râu trên 4 / 11 > 1/3
    assert stk([TAO, TEST, (107, 112, 102, 111, 0)], sd) == []                 # thân 4 / 10 < 1/2
    assert stk([TAO, TEST, (105, 106, 104, 105, 0), MANH], sd) == [(3, 1, 0)] and stk([TAO, TEST] + [(105, 106, 104, 105, 0)] * 2 + [MANH], sd) == []      # chờ tối đa 2 nến
    assert stk([TAO, TEST, (105, 106, 98, 99.75, 0), MANH], sd) == []          # đóng xuyên mép xa của chuỗi: chuỗi chết
    assert stk([TAO, (109, 109, 98, 99, -8), MANH], sd) == [] and stk([(100, 110, 98, 99, 5), TEST, MANH], sd) == []
    assert stk([TAO, TEST, MANH], sd, sess=[0, 0, 1]) == [] and stk([TAO, TEST, MANH], sd, sess=[0, 1, 1]) == []
    assert stk([TAO] + [(109, 112, 106, 108, 1)] * 3 + [TEST, (105, 113, 104, 112.5, 0)], sd, look=4) == [(5, 4, 0)] and stk([TAO] + [(109, 112, 106, 108, 1)] * 3 + [TEST, MANH], sd, look=3) == []
    assert stk([TAO, TEST, MANH], sd, madl=NAN) == []                          # chưa có trung bình 20 nến thì không nhận


@pytest.mark.parametrize('seed', SEEDS)
def test_stk_doi_chieu(seed):
    """Viết lại theo lời trên nến ngẫu nhiên, hai phía."""
    b, r, tong = rnd_b(seed, 3000)[0], np.random.default_rng(seed + 50), 0
    n = b.n; z = r.random(n) < .5; lo = b.l + np.floor(r.random(n) * 8) / 4; hi = lo + r.integers(2, 12, n) / 4
    madl = np.where(r.random(n) < .05, NAN, r.integers(1, 100, n).astype(float))
    for sd in (1, -1):
        want = []
        xau = lambda j, i: b.c[j] < lo[i] - 1e-9 if sd > 0 else b.c[j] > hi[i] + 1e-9
        for i in np.flatnonzero(z):
            cung = [k for k in range(i + 1, min(i + 20, n - 1) + 1) if b.sess[k] == b.sess[i]]
            ts = [k for k in cung if (b.l[k] <= hi[i] + 1e-9 if sd > 0 else b.h[k] >= lo[i] - 1e-9)]
            if xau(i, i) or not ts:
                continue
            t = ts[0]
            for j in range(t + 1, min(t + 2, n - 1) + 1):
                if b.sess[j] != b.sess[i] or any(xau(k, i) for k in range(t, j + 1)):
                    break
                rg = b.h[j] - b.l[j]; wk = b.h[j] - b.c[j] if sd > 0 else b.c[j] - b.l[j]
                moc = max(b.h[t:j].max(), hi[i]) if sd > 0 else min(b.l[t:j].min(), lo[i])
                if rg > 0 and sd * (b.c[j] - b.o[j]) >= rg / 2 - 1e-9 and wk <= rg / 3 + 1e-9 and sd * (b.c[j] - moc) > 1e-9 and sd * b.dl[j] >= -.05 * madl[j]:
                    want.append((j, t, int(i))); break
        got = v10._stk10(b.o, b.h, b.l, b.c, b.dl, madl, b.sess, z, lo, hi, sd, 20, 2, .5, 1 / 3, .05)
        assert got == want
        tong += len(want)
    assert tong > 20


def test_gop_stk_giu_nen_xac_nhan_som_nhat():
    f = lambda rows, g: pd.DataFrame(rows, columns=['tf', 'side', 'i_ref', 'i_sig']).assign(nguon=g)
    A, B = f([(1, 1, 5, 9), (1, -1, 5, 9), (5, 1, 5, 12)], 'A'), f([(1, 1, 5, 8), (1, -1, 5, 9), (5, 1, 5, 13), (1, 1, 6, 8)], 'B')
    X = v10.gop_stk(A, B)
    assert sorted(X.itertuples(index=False, name=None)) == [(1, -1, 5, 9, 'A'), (1, 1, 5, 8, 'B'), (1, 1, 6, 8, 'B'), (5, 1, 5, 12, 'A')] and X.index.tolist() == [0, 1, 2, 3]


# ================================================================ retest: phải thấy rõ bên thua
def ket(rows, dots, sd, j=None, sess=None, trap_=(), **kw):
    """Viết theo phía SELL (bên thua = buy). dots = [(nến, giá giữa hàng, phía theo ca sell: +1 = buy)]; trap_ = nến có bóng trap buy. → (nến, giá)"""
    b = Bars(rows, sess); g = -sd
    b = b if sd < 0 else b.mirror()
    dots = sorted(dots)
    n = b.n; ptr = np.searchsorted([d[0] for d in dots], np.arange(n + 1))
    p = F([d[1] for d in dots]); s = I([d[2] for d in dots])
    x = np.full(n, NAN); x[list(trap_)] = 1.; no = np.full(n, NAN)
    P = dict(o=b.o, h=b.h, l=b.l, c=b.c, sess=b.sess, dot_ptr=ptr, dot_p=g * p, dot_side=g * s, dot_g=g * (p + .5), tbx=x if sd < 0 else no, tsx=no if sd < 0 else x)
    t, v = v10.ben_thua(P, n - 1 if j is None else j, sd, **kw)
    return (t, g * v) if t >= 0 else None


LEN, XUONG, CFS = (100, 106, 99, 105, 3), (105, 106, 100, 101, -3), (101, 102, 94, 95, -5)


@side
def test_ben_thua(sd):
    d = lambda i, p=103., s=1: (i, p, s)
    assert ket([LEN, XUONG, CFS], [d(0)], sd) == (0, 103.5)                    # bóng buy trên nến đang đẩy lên, giá quay xuống dưới bóng
    assert ket([LEN, XUONG, CFS], [d(1)], sd) is None and ket([LEN, XUONG, CFS], [d(1)], sd, ro=False) == (1, 103.5)      # lệnh 41: bóng buy trên nến đang giảm
    assert ket([LEN, XUONG, CFS], [d(2, 99.)], sd) == (2, 99.5)                # nổ ngay trên nến xác nhận (bị hấp thụ)
    assert ket([LEN, XUONG, CFS], [d(1, 105.9)], sd) is None and ket([LEN, (104, 110, 100, 101, -3), CFS], [d(1, 107.)], sd, trap_=[1]) == (1, 107.5)      # nằm hẳn trong râu: bóng trap
    assert ket([LEN, (104, 110, 100, 101, -3), CFS], [d(1, 102.)], sd, trap_=[1]) is None      # nến có bóng trap nhưng bóng này nằm trong thân nến giảm
    assert ket([LEN, XUONG, CFS], [d(0, 103., -1)], sd) is None                # bóng của bên thắng không tính
    assert ket([LEN, XUONG, CFS], [d(0, 95.5)], sd) is None and ket([LEN, XUONG, CFS], [d(0, 95 + HALF)], sd) == (0, 95 + HALF + .5)      # cả hàng phải nằm sau giá đóng
    assert ket([LEN, XUONG, XUONG, CFS], [d(0)], sd) == (0, 103.5) and ket([LEN, XUONG, XUONG, XUONG, CFS], [d(0)], sd) is None      # chỉ ba nến trước nến xác nhận
    assert ket([LEN, LEN, CFS], [d(0), d(1, 104.)], sd) == (1, 104.5)          # lấy bóng gần nhất
    assert ket([LEN, XUONG, CFS], [d(0)], sd, sess=[0, 1, 1]) is None


# ================================================================ hai luật theo thứ tự thời gian
def A_(rows):
    """rows = [(nến xác nhận, phía, zone, R, nến đóng, bằng chứng mới nhất)]"""
    X = pd.DataFrame(rows, columns=['i_sig', 'side', 'zv_id', 'R_p', 'i_exit_p', 'i_k1'])
    return X.assign(nhom='zone', sl_src='t', k_thua=-1)


def chay(rows, **kw):
    T, L = v10.loc10(A_(rows), **kw)
    return T.i_sig.tolist(), list(zip(L.i_sig.tolist(), L.vi_sao.tolist())), T.zv_thua.tolist()


def test_loc10_ba_lenh_thua_lien_tiep():
    z = lambda j, r, e=None, zone=7, s=1: (j, s, zone, r, j + 2 if e is None else e, j)
    assert chay([z(10, -1), z(20, -1), z(30, -1), z(40, 2), z(50, 2)]) == ([10, 20, 30], [(40, 'thua'), (50, 'thua')], [0, 1, 2])
    assert chay([z(10, -1), z(20, -1), z(30, 2), z(40, -1), z(50, -1), z(60, -1), z(70, 2)])[:2] == ([10, 20, 30, 40, 50, 60], [(70, 'thua')])      # thắng thì đếm lại
    assert chay([z(10, -1), z(20, -1), z(30, -1, 45), z(40, 2, 48), z(50, 2)]) == ([10, 20, 30, 40], [(50, 'thua')], [0, 1, 2, 2])      # lệnh thứ ba chưa đóng thì chưa tính
    assert chay([z(10, -1), z(20, -1), z(30, -1, 40), z(40, 2)])[1] == [(40, 'thua')]      # đóng đúng trên nến xác nhận là đã biết
    assert chay([z(10, -1), z(20, -1), z(30, -1), z(40, 2, zone=8)])[0] == [10, 20, 30, 40]      # zone khác không bị ảnh hưởng
    assert chay([z(10, -1), z(20, -1, s=-1), z(30, -1), z(40, 2)])[1] == [(40, 'thua')]      # đếm cả hai phía
    assert chay([z(10, -1), z(20, 0.0), z(30, -1), z(40, -1), z(50, 2)])[1] == []      # lệnh hoà không phải lệnh thua
    assert chay([z(10, -1, 60), z(20, -1), z(30, -1), z(40, 2, 42), z(70, 2)])[1] == []      # xếp theo lúc ĐÓNG: thua, thua, thắng, thua
    a = [z(j, -1) for j in (10, 20, 30, 40)]
    assert chay(a, n_thua=2)[0] == [10, 20] and chay(a, n_thua=4)[0] == [10, 20, 30, 40] and chay(a, n_thua=0)[2] == [0, 1, 2, 3]


def test_loc10_mot_lan_that_bai_mot_lenh():
    """Lệnh sau cùng zone, cùng phía mà bằng chứng mới nhất không mới hơn nến xác nhận của lệnh trước → không vào."""
    r = lambda j, k1, s=1, zone=7: (j, s, zone, 1.9, j + 1, k1)
    assert chay([r(10, 9), r(12, 9)])[:2] == ([10], [(12, 'cu')]) and chay([r(10, 9), r(12, 10)])[1] == [(12, 'cu')] and chay([r(10, 9), r(12, 11)])[1] == []
    assert chay([r(10, 9), r(12, 9, -1)])[1] == [] and chay([r(10, 9), r(12, 9, 1, 8)])[1] == [] and chay([r(10, 9), r(12, 9)], mot=False)[1] == []
    assert chay([r(10, 9), r(12, 9), r(13, 12)])[1] == [(12, 'cu')]           # lệnh bị bỏ không được coi là lệnh đã vào
    X = A_([r(10, 9), r(12, 5)]); X.loc[1, ['sl_src', 'k_thua']] = ['r', 11]
    assert v10.moi_nhat(X).tolist() == [9, 11] and len(v10.loc10(X)[0]) == 2   # lệnh chỉ có retest: bằng chứng là bóng bên thua bị kẹt


def test_loc10_chi_lay_lenh_tai_zone():
    X = A_([(j, 1, 7, -1., j + 1, j) for j in (10, 20, 30, 40, 50)]).assign(nhom=['zone', 'zone_cu', 'zone', 'momen', 'zone'], tag=list('abcde'))
    T, L = v10.loc10(X)
    assert T.tag.tolist() == ['a', 'c', 'e'] and len(L) == 0 and T.index.tolist() == [0, 1, 2] and 'zv_thua' not in X      # tín hiệu ở nhóm bị tắt không được đếm là lệnh thua


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v10.prep(D); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    S, A = v10.bang_tin_hieu(D, P, m, N)
    T, L = v10.loc10(A)
    return NS(D=D, P=P, m=m, N=N, S=S, A=A, T=T, L=L)


@need_cache
def test_that_cu9_ra_dung_ban_9(real):
    """Tắt mọi công tắc → bảng lệnh của trang bản 9 y hệt (mọi cột chung)."""
    R = real
    S9, A9 = v9.bang_tin_hieu(R.D, v8.prep(R.D), R.m, R.N)
    S, A = v10.bang_tin_hieu(R.D, R.P, R.m, R.N, ctx_kw=dict(n_o=0, n10=0), **v10.CU9)
    pd.testing.assert_frame_equal(S[S9.columns], S9)
    pd.testing.assert_frame_equal(A[A9.columns], A9)
    pd.testing.assert_frame_equal(v10.loc10(A, 0, False)[0][A9.columns], v9.loc9(A9))
    assert len(v9.loc9(A9)) == 479 and len(S9) == 4994


@need_cache
def test_that_bat_bien(real):
    R = real; T, P, S = R.T, R.P, R.S
    pd.testing.assert_frame_equal(v10.bang_review(R.D, R.P, R.m, R.N)[1], T)
    assert len(T) == 381 and len(R.L) == 81 and R.L.vi_sao.value_counts().to_dict() == {'thua': 69, 'cu': 12}
    assert (T.nhom == 'zone').all() and (T.zv_den.values == T.side.values).all() and (T.zv_o.values <= 120).all() and not T.mo.any() and (T.moc_cam == '').all()
    assert (T.s.values >= 2).all() and (T.s.values < np.maximum(30, 1.6 * T.ar20.values)).all() and (T.s.values >= 30).sum() == 8 and (T.ar20.values < 30).all()
    t = T[T.sl_src == 't']                                                    # stop-loss cách giá chấm của bóng trap xa nhất (nến trap .. nến xác nhận) đúng 1 tick
    for r in t.itertuples():
        g = (P['tsg'] if r.side > 0 else P['tbg'])[r.k0_TRAPB:r.i_sig + 1]
        assert r.sl == (np.nanmin(g) - .25 if r.side > 0 else np.nanmax(g) + .25)
    assert len(t) == T.is_trap.sum() == 307
    rt = S[S.is_rtz]                                                          # mọi lệnh retest đều chỉ ra được bóng bên thua bị kẹt
    assert (rt.k_thua.values >= 0).all() and (rt.i_sig.values - rt.k_thua.values <= 3).all() and (rt.side.values * (P['c'][rt.i_sig.values] - rt.g_thua.values) >= -1e-9).all()
    assert (S.k_thua.values[~S.is_rtz.values & (S.sl_src.values != 'r')] == -1).all() and not ((S.sl_src == 'r') & ~S.is_rtz).any()
    assert not S.ten[~S.is_rtz].str.contains('Retest zone').any() and S.ten[S.is_rtz].str.contains('Retest zone').all()


@need_cache
def test_that_ba_lenh_thua_dem_lai(real):
    """Đếm lại từ bảng đã ra: trước mỗi lệnh của trang, zone chưa từng có ba lệnh thua liền nhau đã đóng; trước mỗi lệnh bị bỏ vì 'thua' thì đã có."""
    T, L = real.T, real.L

    def dai(z, j):
        k = mx = 0
        for r in T[(T.zv_id == z) & (T.i_sig < j) & (T.i_exit_p <= j)].sort_values(['i_exit_p', 'i_sig']).R_p:
            k = k + 1 if r < 0 else 0
            mx = max(mx, k)
        return mx
    assert all(dai(r.zv_id, r.i_sig) < 3 for r in T.itertuples()) and all(dai(r.zv_id, r.i_sig) >= 3 for r in L[L.vi_sao == 'thua'].itertuples())


@need_cache
def test_that_cac_lenh_nguoi_hoc_yeu_cau(real):
    """Ba nến vào lệnh và ba chỗ đặt stop-loss người học chỉ ra trên trang bản 9 (giá trang)."""
    D, T, S = real.D, real.T, real.S
    def w(s, sd, X=T):
        r = X[(X.i_sig == r27.nen(D, '2026-' + s)) & (X.side == sd)]
        assert len(r) <= 1
        return None if not len(r) else r.iloc[0]
    gia = lambda r: (r.fill - r28.lech(D, int(r.i_sig)), r.sl - r28.lech(D, int(r.i_sig)))
    assert gia(w('07-01 22:12', 1)) == (30249.25, 30207.75) and w('07-01 22:12', 1).k0_TRAPB == r27.nen(D, '2026-07-01 22:09') and w('07-01 22:12', 1).tran > 41.5
    a = w('07-02 12:03', 1)
    assert a.is_stk and not a.is_trap and a.k_STKR == r27.nen(D, '2026-07-02 12:02') and real.P['dl'][int(a.i_sig)] == 0 and w('07-02 12:04', 1, S) is None
    assert gia(w('07-02 17:40', -1)) == (29993.5, 30001.0) and w('07-02 17:44', -1, S) is None
    assert [gia(w(s, -1))[1] for s in ('08-17 05:55', '08-17 07:29', '08-17 08:10')] == [30210.0, 30200.5, 30228.5]
    assert w('08-17 06:15', -1, S) is None and w('07-02 07:58', -1) is None and w('07-03 09:30', -1) is None


@need_cache
def test_that_khong_nhin_tuong_lai(real):
    """Cắt dữ liệu NGAY SAU nến xác nhận của các loại tín hiệu mới: mọi tín hiệu trước đó y hệt, kể cả cột bối cảnh."""
    R = real; r = np.random.default_rng(10)
    full = R.S.drop(columns='moc_cam')
    j, pool = R.S.i_sig.values, (R.S.i_sig.values > 20000) & (R.S.i_sig.values < _dev_end(R.D) - 10)
    for f in (R.S.is_stk.values & ~R.S.is_trap.values, R.S.sl_src.values == 'r', R.S.nhom.values == 'zone_cu'):
        q = int(r.choice(j[pool & f])) + 1
        d, _, M = _cat(R, q)
        P = {k: (x[:q + 1] if k == 'dot_ptr' else x[:R.P['dot_ptr'][q]] if k in ('dot_p', 'dot_side', 'dot_g') else x[:q] if len(x) == R.D.n else x) if isinstance(x, np.ndarray) else x for k, x in R.P.items()}
        want = full[full.i_sig < q].reset_index(drop=True)
        got = v10.boi_canh(d, P, v10.signals10(d, P, R.m[:q], Z=M.Z), M)
        assert len(want) > 400
        pd.testing.assert_frame_equal(got, want, check_dtype=False)
