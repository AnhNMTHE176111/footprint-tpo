# -*- coding: utf-8 -*-
"""Test m5d.py (dữ liệu nến M5 dựng từ M1): gộp mức giá, cỡ lệnh chắc chắn, vòng lệnh lớn theo khung (ca tay, đối chiếu bản Python thuần viết theo lời,
m = 1 trùng bản M1), bộ đệm; và trên dữ liệu thật: nến, footprint, chấm đặc, biến bối cảnh của M5 đúng bằng tổng / giá trị cuối của các nến M1 thuộc
nó, khung 1 phút cho lại đúng dữ liệu M1, cắt cụt dữ liệu thì các nến đã đóng trước điểm cắt không đổi. Không test nào chấm lệnh.
Dữ liệu thử luôn dùng mã riêng ('NQT1' = khung 1 phút, 'NQTC…' = cắt cụt, 'NQTD' = thử bộ đệm), không đụng bộ đệm của 'NQ5' và 'NQ'."""
import os
import shutil
import types

import numpy as np
import pytest

import bong
import ctx
import m5d
import v8
import ve_sl
from trap import data, feat
from test_trap import need_cache as _nc, _cut, _dev_end

need_cache = pytest.mark.skipif(_nc.args[0] or not any(os.path.exists(ve_sl.RAW + x) for x in ('', '.gz')), reason='thiếu bộ đệm NQ hoặc file xuất NQ')
NS = types.SimpleNamespace
MA_CAT = f'NQTC{os.getpid()}'                        # riêng cho từng tiến trình: hai lượt pytest chạy cùng lúc không ghi đè nhau
I = lambda x: np.array(x, np.int64)
F = lambda x: np.array(x, float)
MUC = ('lv_ptr', 'lv_tick', 'lv_bid', 'lv_ask', 'lv_v', 'lv_k')
NEN = ('t', 'o', 'h', 'l', 'c', 'v', 'delta', 'bid', 'ask', 'sess', 'seg', 'week', 'rth')


# ================================================================ gop_muc
def test_gop_muc_ca_tay():
    """Hai nến lớn gộp từ 3 + 2 nến M1; tick trùng nhau cộng dồn; nến M1 thứ hai không có mức giá nào."""
    ptr = I([0, 2, 2, 5, 6, 8])
    tick = I([10, 11, 9, 10, 12, 10, 11, 20])
    bid, k = F([1, 2, 3, 4, 5, 6, 7, 8]), I([1, 1, 2, 2, 3, 3, 4, 4])
    p, t, (b, kk) = m5d.gop_muc(ptr, tick, I([0, 3]), [bid, k])
    assert p.tolist() == [0, 4, 7] and t.tolist() == [9, 10, 11, 12, 10, 11, 20]
    assert b.tolist() == [3, 5, 2, 5, 6, 7, 8] and kk.tolist() == [2, 3, 1, 3, 3, 4, 4]


def test_gop_muc_rong():
    p, t, c = m5d.gop_muc(I([0, 0, 0]), I([]), I([0, 1]), [F([]), F([])])
    assert p.tolist() == [0, 0, 0] and len(t) == 0 and [len(x) for x in c] == [0, 0]
    p, t, (b,) = m5d.gop_muc(I([0, 0, 0, 2, 2]), I([5, 7]), I([0, 1, 3]), [F([1, 2])])      # nến lớn đầu và cuối không có mức giá nào
    assert p.tolist() == [0, 0, 2, 2] and t.tolist() == [5, 7] and b.tolist() == [1, 2]


def muc_ngau_nhien(seed, n=60, rong=True):
    """Mức giá M1 giả: mỗi nến 0 – 8 mức (rong = False: 1 – 8), tick tăng dần."""
    r = np.random.default_rng(seed)
    so = r.integers(0 if rong else 1, 9, n)
    ptr = np.r_[0, np.cumsum(so)]
    tick = np.concatenate([np.sort(r.choice(np.arange(100, 125), q, replace=False)) for q in so]).astype(np.int64)
    m = len(tick)
    return r, ptr, tick, r.integers(0, 30, m).astype(float), r.integers(0, 30, m).astype(float), r.integers(1, 9, m)


@pytest.mark.parametrize('seed', range(8))
def test_gop_muc_doi_chieu(seed):
    r, ptr, tick, bid, ask, k = muc_ngau_nhien(seed)
    n = len(ptr) - 1
    a = np.r_[0, np.sort(r.choice(np.arange(1, n), 13, replace=False))]
    p, t, cot = m5d.gop_muc(ptr, tick, a, [bid, ask, k])
    bien = a.tolist() + [n]
    assert p[0] == 0 and p[-1] == len(t)
    for q in range(len(a)):
        d = {}
        for i in range(bien[q], bien[q + 1]):
            for x in range(ptr[i], ptr[i + 1]):
                z = d.setdefault(int(tick[x]), [0, 0, 0])
                z[0] += bid[x]; z[1] += ask[x]; z[2] += k[x]
        assert t[p[q]:p[q + 1]].tolist() == sorted(d)                          # tăng dần, không trùng
        assert [[c[x] for c in cot] for x in range(p[q], p[q + 1])] == [d[u] for u in sorted(d)]
    assert [c.sum() for c in cot] == [bid.sum(), ask.sum(), k.sum()]


def test_co_lenh():
    """Làm tròn lên(khối lượng / số lệnh); không có số lệnh → 0."""
    got = m5d.co_lenh([10, 9, 1, 7, 0, 5, 100], [3, 3, 1, 0, 0, 4, 1])
    assert got.tolist() == [4, 3, 1, 0, 0, 2, 100] and got.dtype == np.int64


# ================================================================ big_tf
def lenh_lon(seed, n, rong=False):
    """Bộ số cho vòng lệnh lớn: cỡ lệnh phần lớn nhỏ, thỉnh thoảng rất lớn (có ô vượt CAP)."""
    r, ptr, tick, bid, ask, _ = muc_ngau_nhien(seed, n, rong)
    sure = np.minimum(r.pareto(1.3, len(tick)) * 4, 6000).astype(np.int64)
    return ptr, tick, bid, ask, sure


def ref_big(ptr, tick, bid, ask, sure, phut, tran=4095):
    """Viết lại theo docstring của big_tf. Ngưỡng tại nến i = cỡ lệnh lớn thứ K của `cua_so` nến trước i (không đủ K ô khác 0 thì 0)."""
    tron = lambda x: int(np.floor(x + 0.5))
    cua_so = max(1, tron(5 * 1380 / phut))
    out = []
    for i in range(len(ptr) - 1):
        if i * phut < 1380:                                                    # chưa đủ một ngày dữ liệu
            continue
        K = max(1, tron(8 * min(i, cua_so) * phut / 1380))
        cu = np.sort(np.minimum(sure[ptr[max(i - cua_so, 0)]:ptr[i]], tran))[::-1]
        nguong = int(cu[K - 1]) if len(cu) >= K else 0
        bien_do = [tick[ptr[j + 1] - 1] - tick[ptr[j]] if ptr[j + 1] > ptr[j] else 0 for j in range(i - 20, i)]
        g = max(2, tron(sum(bien_do) / 20 / 8))
        giu = []
        for x in sorted(range(ptr[i], ptr[i + 1]), key=lambda x: (-sure[x], x)):      # ô lớn trước, bằng nhau thì giá thấp trước
            if sure[x] > nguong and all(abs(tick[x] - tick[y]) > g for y in giu):
                giu.append(x)
                out.append((i, int(tick[x]), 1 if ask[x] > bid[x] else -1, int(sure[x]), nguong))
    return out


@pytest.mark.parametrize('seed', range(4))
def test_big_tf_khung_5_doi_chieu(seed):
    """1.700 nến M5: qua đủ lúc chưa có ngưỡng (276 nến đầu), cửa sổ đang đầy dần và cửa sổ đã trượt (từ nến 1.380)."""
    d = lenh_lon(seed, 1700, rong=True)
    got = [tuple(int(v) for v in z) for z in m5d.vong_lon(*d, 5)]
    assert got == ref_big(*d, 5)
    i = [z[0] for z in got]
    assert min(i) >= 276 and sum(x >= 1380 for x in i) > 3 and len(got) > 25 and {z[2] for z in got} == {1, -1}


@pytest.mark.parametrize('seed', range(4))
def test_big_tf_khung_1_la_big_trades(seed):
    d = lenh_lon(seed + 20, 9000)
    a, b = m5d.vong_lon(*d, 1), ve_sl.big_trades(*d)
    assert list(a) == list(b) and len(a) > 30 and max(z[0] for z in a) > 6900


def test_big_tf_khoang_cach_va_du_mot_ngay():
    """Nến 276 là nến M5 đầu tiên có ngưỡng; hai ô cách nhau ≤ g = 2 tick thì chỉ giữ ô lớn hơn."""
    n = 278
    ptr = np.arange(n + 1) * 4
    tick = np.tile([100, 102, 103, 110], n)
    sure = np.ones(4 * n, np.int64); sure[4 * 275:4 * 276] = 50; sure[4 * 276:4 * 277] = [60, 70, 65, 55]
    z = m5d.vong_lon(ptr, tick, np.zeros(4 * n), np.ones(4 * n), sure, 5)
    # K = 8; tại nến 276 cỡ lớn thứ 8 là 1 → bốn ô đều vượt; 102 (70) giữ, 103 cách 1 và 100 cách 2 thì bỏ, 110 giữ
    assert [tuple(int(v) for v in q) for q in z] == [(276, 102, 1, 70, 1), (276, 110, 1, 55, 1)]


@pytest.mark.parametrize('seed', range(3))
def test_big_tf_khong_nhin_truoc(seed):
    """Đổi dữ liệu của nến ≥ k không làm đổi vòng của nến < k."""
    ptr, tick, bid, ask, sure = lenh_lon(seed + 40, 1700)
    full = list(m5d.vong_lon(ptr, tick, bid, ask, sure, 5))
    r = np.random.default_rng(seed)
    for k in (400, 1390, 1600):
        s2, a2 = sure.copy(), ask.copy()
        s2[ptr[k]:] = r.integers(0, 5000, len(s2) - ptr[k]); a2[ptr[k]:] = r.integers(0, 99, len(a2) - ptr[k])
        moi = list(m5d.vong_lon(ptr, tick, bid, a2, s2, 5))
        truoc = [z for z in full if z[0] < k]
        assert [z for z in moi if z[0] < k] == truoc and len(truoc) >= 3 and moi != full


# ================================================================ dữ liệu thật
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); D5 = m5d.load(D)
    return NS(D=D, D5=D5, C=ctx.load('NQ'), vk=m5d.level_vk(D), P5=v8.prep(D5), Bg=bong.load(D5), F5=feat.load(D5))


def xoa(sym):
    shutil.rmtree(os.path.join(data.OUT_DIR, sym), ignore_errors=True)
    m5d.fp.ROW_TICKS.pop(sym, None); data.SPLITS.pop(sym, None)


def cat(real, K):
    """(Data M1 cắt còn K nến, ctx cắt cùng độ dài, D5 dựng từ dữ liệu cắt với mã MA_CAT)."""
    d = _cut(real.D, K); d.tpp = real.D.tpp
    C = {k: (v[:K] if isinstance(v, np.ndarray) and len(v) == real.D.n else v) for k, v in real.C.items()}
    return d, C, m5d.load(d, sym=MA_CAT, C=C)


def diem_cat(real):
    """Ba điểm cắt trong giai đoạn học: đúng ranh xô 5 phút, lệch ranh 1 nến và 3 nến."""
    D5, N = real.D5, _dev_end(real.D)
    a = lambda i: int(D5.a[D5.m1_of[i]])
    out = [a(30000), a(52000) + 1, a(81000) + 3]
    assert max(out) < N and all(D5.b[D5.m1_of[k]] - D5.a[D5.m1_of[k]] == 4 for k in out)
    return out


@need_cache
def test_that_level_vk(real):
    """Khối lượng / số lệnh từng mức: cho lại đúng cỡ lệnh của ve_sl.level_trades; khối lượng ≥ Bid + Ask của mức đó."""
    D, (v, k) = real.D, real.vk
    off, roll = float(D.meta['ROLL_OFFSET']), m5d.pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp()
    if os.path.exists(ve_sl.RAW):
        assert (m5d.co_lenh(v, k) == ve_sl.level_trades(D, off, int(roll))).all()
    assert len(v) == len(D.lv_tick) and (v >= D.lv_bid + D.lv_ask - 1e-6).all() and (k >= 1).all()


@need_cache
def test_that_nen(real):
    D, D5 = real.D, real.D5
    a, b = D5.a, D5.b
    assert D5.sym == 'NQ5' and D5.minutes == 5 and (D.n, D5.n) == (142966, 28598)
    assert a[0] == 0 and (a[1:] == b[:-1] + 1).all() and b[-1] == D.n - 1 and ((b - a >= 0) & (b - a <= 4)).all()
    assert (D5.o == D.o[a]).all() and (D5.c == D.c[b]).all()
    for k in range(D5.n):
        s = slice(a[k], b[k] + 1)
        assert D5.h[k] == D.h[s].max() and D5.l[k] == D.l[s].min()
        assert (D.t[s] // 300 * 300 == D5.t[k]).all() and (D.sess[s] == D5.sess[k]).all() and (D.seg[s] == D5.seg[k]).all()
    for k in ('v', 'delta', 'bid', 'ask'):
        np.testing.assert_allclose(getattr(D5, k), [getattr(D, k)[x:y + 1].sum() for x, y in zip(a, b)], rtol=0, atol=1e-6)
    # hai nến M5 liền nhau khác xô hoặc khác phiên: không xô nào bị tách đôi vô cớ
    assert ((D5.t[1:] != D5.t[:-1]) | (D5.sess[1:] != D5.sess[:-1])).all()
    m = D5.m1_of
    assert len(m) == D.n and (a[m] <= np.arange(D.n)).all() and (np.arange(D.n) <= b[m]).all()
    assert all((getattr(D5, k) == np.asarray(getattr(D, k))[b]).all() for k in ('sess', 'seg', 'week', 'rth'))
    assert (data.split_mask(D5, 'DEV') == data.split_mask(D, 'DEV')[b]).all()


@need_cache
def test_that_muc_gia(real):
    """Bid / Ask / khối lượng / số lệnh của từng nến M5 = tổng của các nến M1 thuộc nó; 300 nến ngẫu nhiên đối chiếu từng mức giá bằng dict."""
    D, D5, (v, k) = real.D, real.D5, real.vk
    for cu, moi in ((D.lv_bid, D5.lv_bid), (D.lv_ask, D5.lv_ask), (v, D5.lv_v), (k, D5.lv_k)):
        x = np.add.reduceat(cu.astype(float), D.lv_ptr[D5.a])
        np.testing.assert_allclose(np.add.reduceat(moi.astype(float), D5.lv_ptr[:-1]), x, rtol=0, atol=1e-6)
    assert (np.diff(D5.lv_ptr) > 0).all() and D5.lv_ptr[-1] == len(D5.lv_tick)
    trong = np.ones(len(D5.lv_tick) - 1, bool); trong[D5.lv_ptr[1:-1] - 1] = False
    assert (np.diff(D5.lv_tick)[trong] > 0).all()
    dau, cuoi = D5.lv_tick[D5.lv_ptr[:-1]], D5.lv_tick[D5.lv_ptr[1:] - 1]
    d1, c1 = D.lv_tick[D.lv_ptr[:-1]], D.lv_tick[D.lv_ptr[1:] - 1]
    assert (dau == np.minimum.reduceat(d1, D5.a)).all() and (cuoi == np.maximum.reduceat(c1, D5.a)).all()
    lech = (d1 / 4 != D.l) | (c1 / 4 != D.h)                                   # 13 nến M1 có râu không kèm mức giá trong chính file xuất
    assert lech.sum() == 13
    sach = ~np.logical_or.reduceat(lech, D5.a)
    assert (dau / 4 == D5.l)[sach].all() and (cuoi / 4 == D5.h)[sach].all()
    for q in np.random.default_rng(1).choice(D5.n, 300, replace=False):
        d = {}
        for x in range(D.lv_ptr[D5.a[q]], D.lv_ptr[D5.b[q] + 1]):
            z = d.setdefault(int(D.lv_tick[x]), np.zeros(4))
            z += (D.lv_bid[x], D.lv_ask[x], v[x], k[x])
        s = slice(D5.lv_ptr[q], D5.lv_ptr[q + 1])
        assert D5.lv_tick[s].tolist() == sorted(d)
        assert (np.c_[D5.lv_bid[s], D5.lv_ask[s], D5.lv_v[s], D5.lv_k[s]] == np.array([d[u] for u in sorted(d)])).all()


def hang(D5, q):
    """Footprint của nến q gộp hàng 8 tick (mốc lẻ 4 như ve_sl.dots) -> {hàng: [Bid, Ask]}."""
    d = {}
    for x in range(D5.lv_ptr[q], D5.lv_ptr[q + 1]):
        z = d.setdefault((int(D5.lv_tick[x]) - 4) // 8, [0.0, 0.0])
        z[0] += D5.lv_bid[x]; z[1] += D5.lv_ask[x]
    return d


@need_cache
def test_that_cham_dac_dung_luat(real):
    """Chấm đặc của nến M5 dựng lại từ footprint M5: Bid hoặc Ask của hàng ≥ max(1,8 × trung bình 20 trung vị khối lượng hàng của 20 nến trước; 9)
    và lớn hơn hẳn hai hàng kề. 250 nến có chấm + 150 nến bất kỳ."""
    D5, B = real.D5, real.Bg
    r = np.random.default_rng(2)
    co = np.flatnonzero(np.diff(B['dot_ptr']) > 0); co = co[co >= 25]
    tong = 0
    for q in np.r_[r.choice(co, 250, replace=False), r.integers(25, D5.n, 150)]:
        tv = [np.median([b + a for b, a in hang(D5, p).values() if b + a > 0]) for p in range(q - 20, q)]
        nguong = max(1.8 * sum(tv) / 20, 9.0)
        d = hang(D5, q)
        mong = {(h * 8 + 7.5, sd, z[x]) for h, z in d.items() for sd, x in ((-1, 0), (1, 1))
                if z[x] >= nguong and z[x] > d.get(h - 1, [0, 0])[x] and z[x] > d.get(h + 1, [0, 0])[x]}
        s = slice(B['dot_ptr'][q], B['dot_ptr'][q + 1])
        co_ = list(zip(B['dot_tick'][s], B['dot_side'][s], B['dot_val'][s]))
        assert set(co_) == mong and len(co_) == len(mong)
        tong += len(mong)
    assert tong > 250


@need_cache
def test_that_vong_lenh_lon(real):
    """m = 1 trên dữ liệu thật ra đúng vòng của M1 (bong.load(D)); M5: đúng bản Python thuần trên 3.000 nến đầu."""
    D, D5, B1, B = real.D, real.D5, bong.load(real.D), real.Bg
    p, x = bong._pack(m5d.vong_lon(D.lv_ptr, D.lv_tick, D.lv_bid, D.lv_ask, m5d.co_lenh(*real.vk), 1), D.n, 5)
    np.testing.assert_array_equal(p, B1['big_ptr'])
    np.testing.assert_array_equal(x[:, 1:], np.c_[B1['big_tick'], B1['big_side'], B1['big_val'], B1['big_thr']])
    n = 3000; e = D5.lv_ptr[n]
    ref = ref_big(D5.lv_ptr[:n + 1], D5.lv_tick[:e], D5.lv_bid[:e], D5.lv_ask[:e], m5d.co_lenh(D5.lv_v, D5.lv_k)[:e], 5)
    q = B['big_ptr'][n]
    nen = np.repeat(np.arange(n), np.diff(B['big_ptr'][:n + 1]))
    assert [tuple(z) for z in np.c_[nen, B['big_tick'][:q], B['big_side'][:q], B['big_val'][:q], B['big_thr'][:q]].astype(int).tolist()] == ref and len(ref) > 30


@need_cache
def test_that_ctx5_va_feat(real):
    D, D5, C = real.D, real.D5, real.C
    X = m5d.ctx5(D, D5, C)
    assert set(X) == {k for k in C if len(C[k]) == D.n} and len(X) > 100
    for k in X:
        np.testing.assert_array_equal(X[k], C[k][D5.b], err_msg=k)
    with pytest.raises(AssertionError, match='độ dài'):
        m5d.ctx5(D, D5, {k: v[:-1] for k, v in C.items()})
    G = feat.bars(D5, X)
    assert set(G) == set(real.F5)
    for k in G:
        np.testing.assert_array_equal(G[k], real.F5[k], err_msg=k)
    np.testing.assert_array_equal(real.F5['mod_ny'], C['mod_ny'][D5.b].astype(float))
    for q in (19, 5000, 20000):
        assert real.F5['ar20'][q] == pytest.approx((D5.h - D5.l)[q - 19:q + 1].mean())


@need_cache
def test_that_khung_1_phut_la_du_lieu_m1(real):
    """phut = 1: nến, footprint, chấm đặc, vòng lệnh lớn, feat và v8.prep đúng bằng của M1."""
    D = real.D
    D1 = m5d.load(D, sym='NQT1', phut=1)
    assert D1.sym == 'NQT1' and D1.n == D.n and D1.minutes == 1
    for k in NEN + ('lv_ptr', 'lv_tick', 'lv_bid', 'lv_ask'):
        np.testing.assert_array_equal(getattr(D1, k), getattr(D, k), err_msg=k)
    assert (D1.a == np.arange(D.n)).all() and (D1.b == D1.a).all() and (D1.m1_of == D1.a).all()
    assert (D1.lv_v == real.vk[0]).all() and (D1.lv_k == real.vk[1]).all()
    for f in (bong.load, feat.load, v8.prep):
        x, y = f(D1), f(D)
        assert set(x) == set(y)
        for k in x:
            np.testing.assert_array_equal(x[k], y[k], err_msg=k)


@need_cache
def test_that_cat_cut(real, monkeypatch):
    """Cắt dữ liệu M1 tại ranh xô 5 phút và lệch ranh: nến, footprint, bóng, feat, v8.prep của mọi nến M5 đã đóng trước điểm cắt không đổi."""
    monkeypatch.setattr(m5d, 'level_vk', lambda d: tuple(x[:len(d.lv_tick)] for x in real.vk))      # khỏi đọc lại file xuất gốc ba lần
    try:
        for K in diem_cat(real):
            d, C, X = cat(real, K)
            n = int((real.D5.b < K).sum())                                     # số nến M5 đã đóng trước điểm cắt
            le = real.D5.a[real.D5.m1_of[K]] < K
            assert X.sym == MA_CAT and X.n == n + int(le) and X.b[-1] == K - 1
            for k in NEN + ('a', 'b'):
                np.testing.assert_array_equal(getattr(X, k)[:n], getattr(real.D5, k)[:n], err_msg=k)
            e = real.D5.lv_ptr[n]
            np.testing.assert_array_equal(X.lv_ptr[:n + 1], real.D5.lv_ptr[:n + 1])
            for k in MUC[1:]:
                np.testing.assert_array_equal(getattr(X, k)[:e], getattr(real.D5, k)[:e], err_msg=k)
            B = bong.load(X)
            for nhom in ('dot', 'big'):
                p = real.Bg[nhom + '_ptr'][:n + 1]
                np.testing.assert_array_equal(B[nhom + '_ptr'][:n + 1], p)
                for k in real.Bg:
                    if k.startswith(nhom) and not k.endswith('ptr'):
                        np.testing.assert_array_equal(B[k][:p[-1]], real.Bg[k][:p[-1]], err_msg=k)
            for cu, moi in ((real.F5, feat.load(X)), (real.P5, v8.prep(X))):
                assert set(cu) == set(moi)
                for k in cu:
                    if isinstance(cu[k], np.ndarray) and len(cu[k]) == real.D5.n:
                        np.testing.assert_array_equal(moi[k][:n], cu[k][:n], err_msg=k)
            if le:                                                             # nến dở dang cuối dữ liệu cắt thật sự khác nến đầy đủ: test có nói lên điều gì đó
                assert X.v[n] < real.D5.v[n]
    finally:
        xoa(MA_CAT)


# ================================================================ bộ đệm
@need_cache
def test_dau_van(real):
    """Đổi bất kỳ mảng nào của dữ liệu M1 (kể cả giá mở / cao / thấp mà feat dùng), đổi phut hay VER thì dấu vân đổi."""
    d = _cut(real.D, 3000); fv = m5d.dau_van(d)
    assert fv == m5d.dau_van(_cut(real.D, 3000)) and m5d.dau_van(d, 1) != fv and m5d.dau_van(_cut(real.D, 2999)) != fv
    for k in ('t', 'o', 'h', 'l', 'c', 'v', 'delta', 'bid', 'ask', 'sess', 'seg', 'lv_tick', 'lv_bid', 'lv_ask'):
        e = _cut(real.D, 3000)
        x = np.array(getattr(e, k)); x[1234] += 1; setattr(e, k, x)
        assert m5d.dau_van(e) != fv, k


@pytest.fixture
def nho(real, tmp_path, monkeypatch):
    """Dữ liệu 3.000 nến M1 với thư mục bộ đệm tạm; đếm số lần dựng mức giá và dựng bóng."""
    d = _cut(real.D, 3000); d.tpp = real.D.tpp
    C = {k: v[:3000] for k, v in real.C.items()}
    dem = dict(vk=0, bong=0)
    monkeypatch.setattr(data, 'OUT_DIR', str(tmp_path))
    monkeypatch.setattr(m5d, 'level_vk', lambda x: (dem.__setitem__('vk', dem['vk'] + 1), tuple(z[:len(x.lv_tick)] for z in real.vk))[1])
    goc = m5d.bong5
    monkeypatch.setattr(m5d, 'bong5', lambda x: (dem.__setitem__('bong', dem['bong'] + 1), goc(x))[1])
    yield NS(d=d, C=C, dem=dem, od=tmp_path / 'NQTD', load=lambda e=d, **kw: m5d.load(e, sym='NQTD', C=C, **kw))
    m5d.fp.ROW_TICKS.pop('NQTD', None); data.SPLITS.pop('NQTD', None)


def doi(d):
    """Cùng dữ liệu nhưng khối lượng Ask của một mức giá khác đi."""
    e = NS(**d.__dict__); e.lv_ask = d.lv_ask.copy(); e.lv_ask[20000] += 5000
    return e


@need_cache
def test_bo_dem(nho):
    """Lần hai đọc bộ đệm và cho cùng mảng; dữ liệu khác hoặc thiếu một file thì dựng lại; không để lại file tạm."""
    A = nho.load(); ba = bong.load(A)
    assert nho.dem == dict(vk=1, bong=1) and (nho.od / 'm5_dau_van.txt').read_text().strip() == m5d.dau_van(nho.d)
    B = nho.load()
    assert nho.dem == dict(vk=1, bong=1)
    for k in NEN + MUC + ('a', 'b', 'm1_of'):
        np.testing.assert_array_equal(getattr(A, k), getattr(B, k), err_msg=k)
    e = doi(nho.d)
    X = nho.load(e); bx = bong.load(X)
    assert nho.dem == dict(vk=2, bong=2) and X.lv_ask.sum() == A.lv_ask.sum() + 5000 and bx['dot_val'].max() >= 5000 > ba['dot_val'].max()
    assert sorted(p.name for p in nho.od.iterdir()) == sorted(['m5_dau_van.txt', f'm5_muc_{m5d.dau_van(e)}.npz', 'scalp_bars.npz', 'scalp_bong.npz'])
    nho.load(); assert nho.dem == dict(vk=3, bong=3) and bong.load(A)['dot_val'].max() == ba['dot_val'].max()
    (nho.od / 'scalp_bars.npz').unlink()
    nho.load(); assert nho.dem == dict(vk=3, bong=4) and (nho.od / 'scalp_bars.npz').exists()
    nho.load(rebuild=True); assert nho.dem == dict(vk=4, bong=5)


@need_cache
def test_bo_dem_hong_giua_chung(nho, monkeypatch):
    """Đứt giữa lúc ghi bộ đệm của dữ liệu khác (bóng đã ghi, feat chưa): lần sau mở lại dữ liệu cũ phải dựng lại, không được đọc nhầm bóng của dữ liệu kia."""
    A = nho.load(); ba = bong.load(A)['dot_val'].max()
    goc = feat.bars
    monkeypatch.setattr(feat, 'bars', lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        nho.load(doi(nho.d))
    monkeypatch.setattr(feat, 'bars', goc)
    assert bong.load(nho.load())['dot_val'].max() == ba


def test_ghi_qua_file_tam(tmp_path, monkeypatch):
    """Ghi dở thì file cũ còn nguyên: nội dung mới chỉ thay vào bằng os.replace sau khi đã ghi xong file tạm."""
    p = str(tmp_path / 'x.npz')
    m5d._ghi(p, dict(a=I([1, 2])))
    goi = []
    that = os.replace
    monkeypatch.setattr(m5d.os, 'replace', lambda s, d: (goi.append((os.path.basename(s), d, os.path.exists(s))), that(s, d))[1])
    m5d._ghi(p, dict(a=I([3])))
    assert len(goi) == 1 and goi[0][0].endswith('.tmp.npz') and goi[0][1:] == (p, True)
    monkeypatch.setattr(m5d.np, 'savez_compressed', lambda *a, **k: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        m5d._ghi(p, dict(a=I([9])))
    with np.load(p) as z:
        assert z['a'].tolist() == [3]
    assert os.listdir(tmp_path) == ['x.npz']


def test_dang_ky():
    try:
        m5d.dang_ky('NQTD'); m5d.dang_ky('NQTD')
        assert m5d.fp.default_row_ticks('NQTD', 1) == 8 and data.SPLITS['NQTD'] == data.SPLITS['NQ'] == data.SPLITS['NQ5']
    finally:
        m5d.fp.ROW_TICKS.pop('NQTD', None); data.SPLITS.pop('NQTD', None)
    assert (m5d.SYM5, m5d.PHUT, m5d.ROW, m5d.NGAY_PHUT, m5d.SO_NGAY, m5d.MOI_NGAY) == ('NQ5', 5, 8, 1380, 5, 8)
