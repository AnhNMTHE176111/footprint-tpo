# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 6 (ve_v6.py): dữ liệu trang khớp bc.context, cau_truc, vung; mọi chỉ số nến nằm trong trang."""
import os

import numpy as np
import pandas as pd
import pytest

import bc
import cau_truc
import v6
import ve_v6
import vung
from trap import data

need_cache = pytest.mark.skipif(not os.path.exists(os.path.join(data.CACHE_IN['NQ'], 'levels_C.pkl')), reason='không có bộ đệm NQ')


def test_doan():
    y = [np.nan, 1, 1, 2, np.nan, np.nan, 2, 2]
    assert ve_v6.doan(y, 0) == [[1, 2, 1], [3, 3, 2], [6, 7, 2]]
    assert ve_v6.doan([5], 0) == [[0, 0, 5]] and ve_v6.doan([np.nan] * 3, 0) == []


def test_bos_thu():
    B = pd.DataFrame(dict(j=[2, 4, 5, 8], kind=[1, 1, 2, 1]))
    assert ve_v6.bos_thu(B, 10).tolist() == [-1, -1, 1, 1, 2, 0, 0, 0, 1, 1]


@pytest.fixture(scope='module', params=[5, 6])
def tr(request):
    if request.param == 6 and not hasattr(v6, 'bang_review'):
        pytest.skip('v6.py chưa có bang_review')
    D = data.load('NQ')
    out, T = ve_v6.build(request.param, D)
    im = np.flatnonzero(data.split_mask(D, 'DEV'))
    return dict(ban=request.param, D=D, R=out, T=T, A=int(im[0]), N=int(im[-1]) + 1)


@need_cache
def test_boi_canh_khop(tr):
    """Mục, dòng chữ và cờ của từng lệnh khớp với bối cảnh. Bản 5: bc.context gọi lại từ đầu; bản 6: đúng bảng của v6.bang_review."""
    D, R, T = tr['D'], tr['R'], tr['T']
    if tr['ban'] == 5:
        X = bc.context(D, dict(h=D.h, l=D.l, c=D.c), T[['side', 'i_k0', 'i_sig']])
    else:
        im = data.split_mask(D, 'DEV'); X = v6.bang_review(D, v6.prep(D), im)[1].reset_index(drop=True)
        assert (X.i_sig.values == T.i_sig.values).all() and (X.side.values == T.side.values).all()
    assert len(R['tr']) == len(X) and R['tabs'][-1]['t'].startswith('Không vào')
    for r, w in zip(R['tr'], X.itertuples()):
        assert ve_v6.CTX[r[20]] == w.ctx
        s = [R['w'][k] for k in r[21]]
        assert s[0].startswith(bc.TEN[w.ctx]) and ('không vào' in s[0]) == (w.ctx not in bc.VAO)
        assert s[1].startswith({1: 'uptrend', -1: 'downtrend', 0: 'chưa rõ'}[w.tr]) and ('nhịp hồi sâu' in s[1]) == w.pb
        assert ('đang trong range' in s[2]) == w.in_rg and ('quay lại trong range' in s[2]) == (w.brk_fail or w.brk_fail_ng)
        assert (r[22] >= 0) == w.at_zone and (s[3] == 'không ở zone nào') == (not w.at_zone)
        assert s[4] == {1: 'thuận', -1: 'ngược', 0: 'chưa rõ'}[w.big]
        assert [bool(r[17] >> b & 1) for b in (5, 6, 7, 8, 9)] == [w.big > 0, w.big < 0, w.at_zone, w.brk_fail, w.hop_luu >= 2]
        if w.at_zone:
            z = R['z'][r[22]]
            assert z[2:4] == [round(w.z_lo * 4), round(w.z_hi * 4)] and z[0] <= r[0] <= z[1]
    n = np.bincount([r[20] for r in R['tr']], minlength=6)
    assert n.tolist() == [(X.ctx == k).sum() for k in ve_v6.CTX]


@need_cache
def test_chi_so_nen(tr):
    R, n, A, D = tr['R'], tr['R']['n'], tr['A'], tr['D']
    assert n == tr['N'] - A and data.split_mask(D, 'DEV')[A + n - 1] and not data.split_mask(D, 'LOCK')[A:A + n].any()
    trong = lambda *x: all(0 <= i < n for i in x)
    for k, r in enumerate(R['tr']):
        assert r[0] < r[1] <= r[2] and trong(*r[:3]) and r[0] == tr['T'].i_sig.iloc[k] - A
        e = r[13]
        assert trong(e[1], e[2]) and (e[0] is None or trong(e[0]) and e[0] <= e[1]) and all(trong(i) for i, _ in e[7]) and -1 <= r[22] < len(R['z'])
    S = R['st']
    assert all(trong(a, b) and a < b and k in (1, -1) and 0 <= q < len(S['lb']) for a, b, k, q in S['sw'])
    assert all(trong(j, w) and w < j for j, _, _, w in S['br'])
    for k in ('tr', 'so', 'wk'):
        assert all(trong(a, b) and a <= b for a, b, _ in S[k]) and all(x[1] < y[0] for x, y in zip(S[k], S[k][1:]))
    for s, bi, end, d, giu, sg in R['rg']:
        assert trong(s, bi, end, giu) and s <= bi <= end and d in (0, 1, -1) and sg[0][0] == s
        assert all(x[0] < y[0] <= end for x, y in zip(sg, sg[1:])) and all(t > b for _, t, b in sg)
    assert all(trong(j) and k in (0, 1, 2) for j, k, _, _ in R['re'])


@need_cache
def test_lop_ve_khop_mang(tr):
    """Trải các đoạn / hộp trong trang ra lại từng nến thì đúng bằng mảng của cau_truc và vung."""
    D, R, A, N = tr['D'], tr['R'], tr['A'], tr['N']
    G, V = cau_truc.build(D, 3.0, 'P'), vung.range_ctx(D, 1)
    for k, a, f in (('tr', 'trend', 1), ('so', 'strong', 4), ('wk', 'weak', 4)):
        y = np.full(N - A, np.nan)
        for i, j, v in R['st'][k]:
            y[i:j + 1] = v
        np.testing.assert_array_equal(y, G[a][A:N] * f)
    B = G['breaks']; B = B[(B.j < N) & (B.sw_bar >= A)]
    assert [x[0] + A for x in R['st']['br']] == B.j.tolist()
    muc = np.where(B.dir > 0, D.h[B.sw_bar], D.l[B.sw_bar])                    # trang lấy mức bị phá từ râu nến của mốc
    np.testing.assert_array_equal(muc, B.level)
    r = V['ranges']; r = r[r.birth < N]
    assert len(r) == len(R['rg'])
    for x, w in zip(R['rg'], r.itertuples()):
        sg = np.array(x[5])
        for j in range(w.birth, min(int(w.last), N - 1) + 1, 7):
            if V['rg_id'][j] == w.rid:
                q = sg[np.searchsorted(sg[:, 0], j - A, side='right') - 1]
                assert abs(q[1] - 4 * V['rg_top'][j]) < .06 and abs(q[2] - 4 * V['rg_bot'][j]) < .06
