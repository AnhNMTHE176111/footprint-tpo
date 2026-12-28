# -*- coding: utf-8 -*-
"""Test cau_truc.py: ca dựng tay từng nhánh, đối chiếu bản Python thuần viết độc lập theo SPEC-BAN6 mục 1, lật gương, cắt cụt,
bất biến trên dữ liệu thật (chỉ giai đoạn học)."""
import os

import numpy as np
import pandas as pd
import pytest

import cau_truc as ct
from cau_truc import data

side = pytest.mark.parametrize('sd', [1, -1], ids=['xuôi', 'gương'])
both = pytest.mark.parametrize('mode', ['P', 'N'])
ARR = ct.F_COLS + ct.I_COLS + ('cand', 'cand_bar', 'cand_kind')
nan = np.nan


# ================================================================ bản Python thuần, viết theo lời mô tả
def latest(xs, idx, best):
    """Nến muộn nhất trong idx có giá trị tốt nhất (best = max / min)."""
    v = best(xs[i] for i in idx)
    return max(i for i in idx if xs[i] == v)


def ref_swings(o, h, l, c, mbr, K):
    """Một đoạn. -> [(nến, giá, loại, nến biết, nhãn)], [ứng viên (giá, nến, loại) theo nến]. Ứng viên tính lại từ đầu ở mỗi nến:
    cực trị của các nến sau đỉnh / đáy vừa xác nhận."""
    out, cand = [], []
    for j in range(len(h)):
        got = None
        if not out:
            rng = range(0, j + 1)
            a, b = latest(h, rng, max), latest(l, rng, min)
            opts = []
            if not np.isnan(mbr[j]):
                if a < j and h[a] - l[j] >= K * mbr[j]:
                    opts.append((h[a] - l[j], +1, a))
                if b < j and h[j] - l[b] >= K * mbr[j]:
                    opts.append((h[j] - l[b], -1, b))
            if len(opts) == 2 and opts[0][0] == opts[1][0]:
                got = opts[0] if c[j] < o[j] else opts[1]
            elif opts:
                got = max(opts)
        else:
            e0, k0 = out[-1][0], out[-1][2]
            rng = range(e0 + 1, j + 1)
            if k0 < 0:                                     # sau đáy: đi lên, giữ đỉnh ứng viên
                e = latest(h, rng, max)
                if e < j and h[e] - l[j] >= K * mbr[j]:
                    got = (0, +1, e)
            else:
                e = latest(l, rng, min)
                if e < j and h[j] - l[e] >= K * mbr[j]:
                    got = (0, -1, e)
        if got:
            _, k, e = got
            p = h[e] if k > 0 else l[e]
            prev = [s[1] for s in out if s[2] == k]
            lab = '' if not prev else (('HH', 'LH', 'EQH') if k > 0 else ('HL', 'LL', 'EQL'))[0 if p > prev[-1] else 1 if p < prev[-1] else 2]
            out.append((e, p, k, j, lab))
        if not out:
            cand.append((nan, -1, 0))
        else:
            rng = range(out[-1][0] + 1, j + 1)
            e = latest(h, rng, max) if out[-1][2] < 0 else latest(l, rng, min)
            cand.append((h[e], e, 1) if out[-1][2] < 0 else (l[e], e, -1))
    return out, cand


NONE = (nan, -1)


def ref_struct(h, l, c, sw, mode):
    """Một đoạn. Trạng thái giữ bằng cặp (giá, nến). -> (dòng mảng theo nến, bảng lần phá)."""
    conf = {s[3]: s for s in sw}
    trend = n_brk = 0
    strong = weak = ref_hi = ref_lo = last_hi = last_lo = NONE
    brk = (-1, 0, 0, nan)
    rows, B = [], []
    lowest = lambda a, j: (min(l[a:j + 1]), latest(l, range(a, j + 1), min))
    highest = lambda a, j: (max(h[a:j + 1]), latest(h, range(a, j + 1), max))
    for j in range(len(h)):
        s = conf.get(j)
        if s:
            m = (s[1], s[0])
            if s[2] > 0:
                last_hi = ref_hi = m
            else:
                last_lo = ref_lo = m
        ev = None                                          # (hướng, loại, mốc bị phá)
        if mode == 'N':
            if c[j] > ref_hi[0]:
                ev = (1, 'CHoCH' if trend == -1 else 'BOS', ref_hi); ref_hi = NONE
            elif c[j] < ref_lo[0]:
                ev = (-1, 'CHoCH' if trend == 1 else 'BOS', ref_lo); ref_lo = NONE
        elif trend == 0:
            if c[j] > last_hi[0]:
                ev = (1, 'BOS', last_hi); strong = lowest(last_hi[1] + 1, j)
            elif c[j] < last_lo[0]:
                ev = (-1, 'BOS', last_lo); strong = highest(last_lo[1] + 1, j)
        elif trend == 1:
            if s and s[2] > 0 and (weak == NONE or s[1] > weak[0]):
                weak = (s[1], s[0])
            if c[j] > weak[0]:
                ev = (1, 'BOS', weak); strong = lowest(weak[1] + 1, j); weak = NONE
            elif c[j] < strong[0]:
                ev = (-1, 'CHoCH', strong); strong = highest(strong[1], j); weak = NONE
        else:
            if s and s[2] < 0 and (weak == NONE or s[1] < weak[0]):
                weak = (s[1], s[0])
            if c[j] < weak[0]:
                ev = (-1, 'BOS', weak); strong = highest(weak[1] + 1, j); weak = NONE
            elif c[j] > strong[0]:
                ev = (1, 'CHoCH', strong); strong = lowest(strong[1], j); weak = NONE
        if ev:
            trend = ev[0]
            n_brk = 1 if ev[1] == 'CHoCH' else n_brk + 1
            brk = (j, 1 if ev[1] == 'BOS' else 2, trend, ev[2][0])
        if mode == 'N' and trend:
            strong, weak = (ref_lo, ref_hi) if trend > 0 else (ref_hi, ref_lo)
        if ev:
            B.append((j, trend, brk[1], ev[2][0], ev[2][1], strong[0], strong[1]))
        leg = NONE if not trend else (highest if trend > 0 else lowest)(brk[0], j)
        rows.append(dict(trend=trend, n_brk=n_brk, brk_j=brk[0], brk_kind=brk[1], brk_dir=brk[2], brk_level=brk[3],
                         strong=strong[0], strong_bar=strong[1], weak=weak[0], weak_bar=weak[1], leg_ext=leg[0], leg_ext_bar=leg[1],
                         sw_hi=last_hi[0], sw_hi_bar=last_hi[1], sw_lo=last_lo[0], sw_lo_bar=last_lo[1]))
    return rows, B


def ref(X, mbr, seg, K, mode):
    """Ghép các đoạn, cộng độ lệch chỉ số nến."""
    S, B, rows = [], [], []
    seg = np.asarray(seg)
    st = [0] + [i for i in range(1, len(seg)) if seg[i] != seg[i - 1]] + [len(seg)]
    for a, b in zip(st, st[1:]):
        o, h, l, c, m = ([float(v) for v in x[a:b]] for x in (*X, mbr))
        sw, cand = ref_swings(o, h, l, c, m, K)
        rr, bb = ref_struct(h, l, c, sw, mode)
        S += [(e + a, p, k, j + a, lab) for e, p, k, j, lab in sw]
        B += [(j + a, d, k, lv, w + a, p, e + a if e >= 0 else -1) for j, d, k, lv, w, p, e in bb]
        for r, (p, e, k) in zip(rr, cand):
            r.update(cand=p, cand_bar=e, cand_kind=k)
            rows.append({q: v + a if v >= 0 and (q == 'brk_j' or q.endswith('_bar')) else v for q, v in r.items()})
    return S, B, pd.DataFrame(rows)


def check_ref(X, mbr, seg, K, mode):
    R = ct.structure(*X, mbr, seg, K, mode)
    S, B, A = ref(X, mbr, seg, K, mode)
    assert list(R['swings'].itertuples(index=False, name=None)) == S
    np.testing.assert_array_equal(R['breaks'].to_numpy(float), np.array(B, float).reshape(-1, 7))
    for k in ARR:
        np.testing.assert_array_equal(R[k], A[k].to_numpy(), err_msg=k)
    return R


# ================================================================ nến giả
def path(closes):
    """Nến theo dãy giá đóng, mở lệch 0,25 so với giá đóng trước (để không trùng cực trị), không râu."""
    c = np.array(closes, float)
    p = np.r_[c[0], c[:-1]]
    o = p + 0.25 * np.sign(c - p)
    return o, np.maximum(o, c), np.minimum(o, c), c


def flip(X):
    o, h, l, c = X
    return -o, -l, -h, -c


def run(X, sd=1, K=3, mode='P', mbr=None, seg=None):
    n = len(X[0])
    return ct.structure(*(X if sd > 0 else flip(X)), np.ones(n) if mbr is None else np.array(mbr, float),
                        np.zeros(n, int) if seg is None else seg, K, mode)


LAB = dict(HH='LL', LL='HH', HL='LH', LH='HL', EQH='EQL', EQL='EQH')
LAB[''] = ''


def sw_of(R, sd=1):
    """Bảng swings đổi về phía xuôi: (nến, giá, loại, nến biết, nhãn)."""
    return [(b, sd * p, sd * k, j, x if sd > 0 else LAB[x]) for b, p, k, j, x in R['swings'].itertuples(index=False, name=None)]


def br_of(R, sd=1):
    return [(j, sd * d, k, sd * lv, w, sd * s, sb) for j, d, k, lv, w, s, sb in R['breaks'].itertuples(index=False, name=None)]


def random_case(seed, n=350, tick=4):
    r = np.random.default_rng(seed)
    c = np.cumsum(r.integers(-6, 7, n)) / tick + 100
    o = np.r_[100.0, c[:-1]] + r.integers(-1, 2, n) / tick
    h = np.maximum(o, c) + r.integers(0, 6, n) / tick
    l = np.minimum(o, c) - r.integers(0, 6, n) / tick
    seg = np.cumsum(r.random(n) < 0.012)
    mbr = 1 + r.integers(0, 9, n) / 8
    mbr[r.random(n) < 0.05] = nan
    return (o, h, l, c), mbr, seg


# ================================================================ ca dựng tay
A = [100, 105, 101, 103, 107, 103, 108, 104, 102, 106, 101, 104, 107]
A_SW = [(0, 100, -1, 1, ''), (1, 105, 1, 2, ''), (2, 101, -1, 4, 'HL'), (4, 107, 1, 5, 'HH'), (5, 103, -1, 6, 'HL'), (6, 108, 1, 7, 'HH'),
        (8, 102, -1, 9, 'LL'), (9, 106, 1, 10, 'LH'), (10, 101, -1, 11, 'LL')]
A_BR = [(4, 1, 1, 105, 1, 101, 2), (6, 1, 1, 107, 4, 103, 5), (8, -1, 2, 103, 5, 108, 6), (10, -1, 1, 102, 8, 106, 9),
        (12, 1, 2, 106, 9, 101, 10)]


@side
@both
def test_xu_huong_bos_choch(sd, mode):
    R = run(path(A), sd, mode=mode)
    assert sw_of(R, sd) == A_SW
    assert br_of(R, sd) == A_BR
    np.testing.assert_array_equal(sd * R['trend'], [0] * 4 + [1] * 4 + [-1] * 4 + [1])
    np.testing.assert_array_equal(R['n_brk'], [0] * 4 + [1, 1, 2, 2, 1, 1, 2, 2, 1])
    np.testing.assert_array_equal(R['brk_j'], [-1] * 4 + [4, 4, 6, 6, 8, 8, 10, 10, 12])
    np.testing.assert_array_equal(R['brk_kind'], [0] * 4 + [1, 1, 1, 1, 2, 2, 1, 1, 2])
    np.testing.assert_array_equal(sd * R['weak'], [nan] * 5 + [107, nan, 108, nan, 102, nan, 101, nan])
    np.testing.assert_array_equal(sd * R['leg_ext'], [nan] * 4 + [107, 107, 108, 108, 102, 102, 101, 101, 107])
    np.testing.assert_array_equal(R['cand_bar'], [-1, 1, 2, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12])


Bp = A[:7] + [112, 108, 111, 107.5, 111.5, 113]        # sau BOS thứ hai có nhịp nhỏ bên trong, chưa mất mốc bảo vệ 103


@side
def test_hai_che_do_khac_nhau(sd):
    P, N = run(path(Bp), sd, mode='P'), run(path(Bp), sd, mode='N')
    assert sw_of(P, sd) == sw_of(N, sd)
    assert sw_of(P, sd)[5:] == [(7, 112, 1, 8, 'HH'), (8, 108, -1, 9, 'HL'), (9, 111, 1, 10, 'LH'), (10, 107.5, -1, 11, 'LL')]
    assert br_of(P, sd)[2:] == [(12, 1, 1, 112, 7, 107.5, 10)]            # P: đỉnh 111 thấp hơn không thay weak 112
    np.testing.assert_array_equal(sd * P['weak'][8:], [112, 112, 112, 112, nan])
    np.testing.assert_array_equal(sd * P['strong'][6:], [103] * 6 + [107.5])
    assert br_of(N, sd)[2:] == [(10, -1, 2, 108, 8, 111, 9), (11, 1, 2, 111, 9, 107.5, 10)]
    assert sd * N['trend'][12] == 1 and N['n_brk'][12] == 1               # mỗi mốc chỉ phá một lần: 113 không phá gì nữa


@side
@both
def test_dong_bang_moc_khong_pha(sd, mode):
    """Râu vượt mốc, hoặc đóng ĐÚNG mốc, đều không phải phá cấu trúc."""
    o, h, l, c = path([100, 105, 101, 103, 105])
    h[4] = 106
    R = run((o, h, l, c), sd, mode=mode)
    assert len(R['breaks']) == 0 and (R['trend'] == 0).all() and np.isnan(R['strong']).all()


@side
def test_nguong_K_dung_bang(sd):
    x = lambda c: sw_of(run(path([100, 105, c]), sd), sd)
    assert x(102.25) == [(0, 100, -1, 1, '')]
    assert x(102) == [(0, 100, -1, 1, ''), (1, 105, 1, 2, '')]


@side
def test_nen_lap_dinh_moi_khong_xet_dao_chieu(sd):
    o, h, l, c = path([100, 105, 101])
    h[2] = 105                                             # bằng đỉnh cũ: dời ứng viên sang nến 2, không xác nhận
    R = run((o, h, l, c), sd)
    assert sw_of(R, sd) == [(0, 100, -1, 1, '')] and R['cand_bar'][2] == 2


@side
def test_nhan_bang_nhau(sd):
    R = run(path([100, 105, 100, 105, 100, 105]), sd)
    assert [s[4] for s in sw_of(R, sd)] == ['', '', 'EQL', 'EQH', 'EQL']


@side
def test_mbr_nan_khong_xac_nhan_nhung_van_cap_nhat(sd):
    X = path([100, 105, 101, 99, 103])
    R = run(X, sd, mbr=[1, 1, nan, nan, 1])
    # nến 2, 3 không xác nhận được đỉnh 105; nến 4 (low 99,25) mới xác nhận, đáy ứng viên lấy lại từ nến 3
    assert sw_of(R, sd) == [(0, 100, -1, 1, ''), (1, 105, 1, 4, '')]
    assert R['cand_bar'][4] == 3 and sd * R['cand'][4] == 99


def mode0(row):
    """Bốn nến, mbr NaN tới nến cuối: hi0 = 104 (nến 1), lo0 = 100 (nến 2), cả hai cùng đạt ở nến 3."""
    a = np.array([(102, 102, 102, 102), (102, 104, 102, 102), (102, 102, 100, 102), row], float)
    return tuple(a[:, k] for k in range(4))


@side
@pytest.mark.parametrize('row, kind', [((102, 103.5, 100.25, 102, ), 1), ((102, 103.5, 101, 102), -1),
                                       ((103, 103.5, 100.5, 101), 1), ((101, 103.5, 100.5, 103), -1)],
                         ids=['phía đỉnh xa hơn', 'phía đáy xa hơn', 'hoà nến đỏ', 'hoà nến xanh'])
def test_dau_doan_ca_hai_cung_dat(sd, row, kind):
    R = run(mode0(row), sd, mbr=[nan] * 3 + [1])
    assert [(s[2], s[3]) for s in sw_of(R, sd)] == [(kind, 3)]


@side
def test_dau_doan_hoa_doji_luon_lay_day(sd):
    """Ca duy nhất không đối xứng gương (SPEC ghi: doji lấy đáy)."""
    X = mode0((102, 103.5, 100.5, 102))
    R = run(X, sd, mbr=[nan] * 3 + [1])
    assert R['swings'].kind.tolist() == [-1]
    Y = X if sd > 0 else flip(X)
    assert ct.swings(Y[1], Y[2], [nan] * 3 + [1], [0] * 4, 3).kind.tolist() == [-1]


@side
@both
def test_doi_doan_chay_lai_tu_dau(sd, mode):
    X = path(A)
    XX = tuple(np.r_[x, x + 50] if sd > 0 else np.r_[x, x - 50] for x in X)
    n = len(A)
    R, one = run(XX, sd, mode=mode, seg=[0] * n + [1] * n), run(X, sd, mode=mode)
    s = sw_of(R, sd)
    assert s[:9] == A_SW and [(b - n, k, j - n, x) for b, _, k, j, x in s[9:]] == [(b, k, j, x) for b, _, k, j, x in A_SW]
    for k in ct.I_COLS + ('cand_bar', 'cand_kind'):
        y = R[k][n:].copy()
        if k == 'brk_j' or k.endswith('_bar'):
            y[y >= 0] -= n
        np.testing.assert_array_equal(y, one[k], err_msg=k)


def test_mode_sai():
    with pytest.raises(ValueError):
        run(path(A), mode='X')


def test_mbr():
    r = np.random.default_rng(3)
    l = np.zeros(400); h = r.integers(1, 40, 400) / 4
    seg = np.r_[np.zeros(250, int), np.ones(10, int), np.full(140, 2)]
    m = ct.mbr_of(h, l, seg)
    for j in range(400):
        a = max(j - 99, {0: 0, 1: 250, 2: 260}[seg[j]])
        x = h[a:j + 1]
        if len(x) < 20:
            assert np.isnan(m[j])
        else:
            assert m[j] == max(1.0, np.median(x))
    assert (ct.mbr_of(np.full(30, 0.25), np.zeros(30), np.zeros(30))[19:] == 1).all()


# ================================================================ ngẫu nhiên
@both
@pytest.mark.parametrize('seed', range(240))
def test_doi_chieu(seed, mode):
    X, mbr, seg = random_case(seed, tick=(4, 1)[seed % 2])     # tick = 1: giá thô, nhiều ca bằng nhau
    K = (1.5, 2, 3, 4)[seed % 4] * (1 if seed % 2 == 0 else 3)
    R = check_ref(X, mbr, seg, K, mode)
    assert len(R['swings']) > 3


def test_ngau_nhien_co_du_cac_nhanh():
    """Các hạt giống trên thật sự đi qua mọi loại nhãn, mọi loại phá."""
    lab, br = set(), set()
    for seed in range(240):
        X, mbr, seg = random_case(seed, tick=(4, 1)[seed % 2])
        R = ct.structure(*X, mbr, seg, (1.5, 2, 3, 4)[seed % 4] * (1 if seed % 2 == 0 else 3), 'P')
        lab |= set(R['swings'].label)
        br |= set(zip(R['breaks'].dir, R['breaks'].kind))
    assert lab == set(LAB) and br == {(1, 1), (1, 2), (-1, 1), (-1, 2)}


def doji_tie(X, mbr, seg, K):
    """Có đoạn nào mà lần xác nhận đầu tiên rơi vào ca hoà doji không (ca không đối xứng theo SPEC)?"""
    o, h, l, c = X
    S = ct.swings(h, l, mbr, seg, K, o, c)
    for j in S.groupby(np.asarray(seg)[S.i_conf]).i_conf.first():
        a = int(np.flatnonzero(np.asarray(seg) == seg[j])[0])
        if o[j] == c[j] and h[a:j + 1].max() - l[j] == h[j] - l[a:j + 1].min():
            return True
    return False


@both
def test_lat_guong(mode):
    done = 0
    for seed in range(200):
        X, mbr, seg = random_case(seed)
        K = (1.5, 2, 3, 4)[seed % 4]
        if doji_tie(X, mbr, seg, K):
            continue
        done += 1
        a, b = ct.structure(*X, mbr, seg, K, mode), ct.structure(*flip(X), mbr, seg, K, mode)
        assert sw_of(b, -1) == sw_of(a)
        np.testing.assert_array_equal(np.array(br_of(b, -1)), np.array(br_of(a)))
        for k in ('strong', 'weak', 'leg_ext', 'brk_level', 'trend', 'brk_dir', 'cand', 'cand_kind'):
            np.testing.assert_array_equal(-b[k], a[k], err_msg=k)
        for k in ('strong_bar', 'weak_bar', 'leg_ext_bar', 'n_brk', 'brk_j', 'brk_kind', 'cand_bar'):
            np.testing.assert_array_equal(b[k], a[k], err_msg=k)
        np.testing.assert_array_equal(-b['sw_lo'], a['sw_hi'])
        np.testing.assert_array_equal(b['sw_hi_bar'], a['sw_lo_bar'])
    assert done > 180


def same_prefix(cut, full, k):
    for q in ARR + ('mbr',):
        np.testing.assert_array_equal(cut[q], full[q][:k], err_msg=q)
    for t, col in (('swings', 'i_conf'), ('breaks', 'j')):
        x = full[t]
        pd.testing.assert_frame_equal(cut[t], x[x[col] < k].reset_index(drop=True))


@both
@pytest.mark.parametrize('seed', range(20))
def test_cat_cut(seed, mode):
    X, mbr, seg = random_case(seed)
    full = ct.structure(*X, mbr, seg, 2, mode)
    for k in np.random.default_rng(seed).integers(1, len(seg), 15):
        same_prefix(ct.structure(*(x[:k] for x in X), mbr[:k], seg[:k], 2, mode), full, k)


# ================================================================ dữ liệu thật, giai đoạn học
need_cache = pytest.mark.skipif(not os.path.exists(os.path.join(data.CACHE_IN['NQ'], 'm1.npz')), reason='thiếu bộ đệm NQ')


@pytest.fixture(scope='module')
def real():
    D = data.load('NQ')
    n = int(np.flatnonzero(data.split_mask(D, 'DEV'))[-1]) + 1
    X = tuple(np.asarray(x[:n], float) for x in (D.o, D.h, D.l, D.c))
    return X, np.asarray(D.seg[:n], int), n, D


@need_cache
@both
@pytest.mark.parametrize('K', [2, 3, 4, 6])
def test_that_bat_bien(real, K, mode):
    (o, h, l, c), seg, n, D = real
    R = {k: v[v.i_conf < n] if k == 'swings' else v[v.j < n] if k == 'breaks' else v[:n] for k, v in ct.build(D, K, mode).items()}
    S, B, tr = R['swings'], R['breaks'], R['trend']
    assert len(S) > 500 and len(B) > 200
    assert (S.i_conf > S.bar).all() and (np.diff(S.i_conf) > 0).all() and (seg[S.i_conf] == seg[S.bar]).all()
    same = np.diff(seg[S.i_conf]) == 0
    assert (np.diff(S.kind)[same] != 0).all() and (np.diff(S.bar)[same] > 0).all()
    j, d = B.j.values, B.dir.values
    assert (d * (c[j] - B.level.values) > 0).all() and (B.sw_bar.values < j).all()
    np.testing.assert_array_equal(np.where(d > 0, h[B.sw_bar], l[B.sw_bar]), B.level)
    prev = np.where((j > 0) & (seg[j] == seg[j - 1]), tr[j - 1], 0)
    assert (tr[j] == d).all()
    assert ((prev == -d) == (B.kind.values == ct.CHOCH)).all()          # CHoCH luôn đổi dấu, BOS thì không
    moved = np.flatnonzero((np.diff(tr) != 0) & (np.diff(seg) == 0)) + 1
    assert set(moved) <= set(j)                                          # trend chỉ đổi tại nến phá
    up = tr != 0
    if mode == 'P':
        assert np.isfinite(R['strong'][up]).all()
        assert (tr * (c - R['strong']))[up].min() >= 0                   # chưa đóng cửa mất mốc bảo vệ
        w = np.isfinite(R['weak'])
        assert (tr * (R['weak'] - R['strong']))[w].min() > 0             # bước 2 và 3 không thể cùng xảy ra
        assert (tr * (R['weak'] - c))[w].min() >= 0


@need_cache
@both
def test_that_doi_chieu(real, mode):
    (o, h, l, c), seg, n, _ = real
    w = slice(15523 - 1500, 15523 + 2500)                                 # vắt qua chỗ đổi đoạn dữ liệu
    X = tuple(x[w] for x in (o, h, l, c))
    assert len(set(seg[w])) == 2
    check_ref(X, ct.mbr_of(X[1], X[2], seg[w]), seg[w], 3, mode)


@need_cache
@both
def test_that_cat_cut(real, mode):
    X, seg, n, D = real
    full = ct.build(D, 3, mode)
    for k in (15530, 40000, 71234, n):
        x = tuple(v[:k] for v in X)
        same_prefix(ct.structure(*x, ct.mbr_of(x[1], x[2], seg[:k]), seg[:k], 3, mode), full, k)
