# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import fp
import bt, data, dutil
import numpy as np
import pandas as pd
import pytest


def one(bars, side=1, sl=98.0, i=0, **kw):
    """Vào ở giá mở nến 1. Mặc định mua 100, stop 98 ⇒ 1R = 2, đích 104."""
    sess, t = kw.pop('sess', None), kw.pop('t', None)
    D = dutil.make_data(bars, sess=sess, t=t)
    kw.setdefault('cost', 0.0)
    r, p = bt.run(D, [i], [side], [sl], **kw), bt.run_py(D, [i], [side], [sl], **kw)
    for k in bt.KEYS:
        np.testing.assert_allclose(r[k], p[k], err_msg=k)
    return {k: v[0] for k, v in r.items()}


N = (100, 100, 100, 100)
FLIP = lambda bars: [(200 - o, 200 - l, 200 - h, 200 - c) for o, h, l, c in bars]
CASES = {   # tên: (nến, R, exit, held, mfe, mae)
    'dich': ([N, (100, 101, 99, 101), (101, 104, 100, 103), N], 2.0, 1, 2, 2.0, 0.5),
    'stop': ([N, (100, 103, 99, 101), (101, 103.5, 98, 103), N], -1.0, 2, 2, 1.5, 1.0),
    'ca_hai': ([N, (100, 105, 97, 101), N], -1.0, 2, 1, 0.0, 1.0),
    'khe_ho_stop': ([N, (100, 101, 99, 100), (95, 105, 94, 104), N], -2.5, 5, 2, 0.5, 2.5),
    'khe_ho_dich': ([N, (100, 101, 99, 100), (106, 107, 97, 98), N], 3.0, 1, 2, 3.0, 0.5),
    'mo_dung_stop': ([N, (100, 101, 99, 100), (98, 105, 97, 104), N], -1.0, 2, 2, 0.5, 1.0),
}


@pytest.mark.parametrize('name', CASES)
@pytest.mark.parametrize('side', [1, -1])
def test_ca_dung_tay(name, side):
    bars, R, ex, held, mfe, mae = CASES[name]
    r = one(bars if side > 0 else FLIP(bars), side, 98.0 if side > 0 else 102.0)
    assert (r['R'], r['exit'], r['held'], r['mfe'], r['mae']) == pytest.approx((R, ex, held, mfe, mae))
    assert (r['entry'], r['i_exit'], r['sl_dist']) == (100, held, 2)


def test_het_gio_het_phien_chi_phi():
    B = [N] + [(100, 101, 99, 101)] * 6
    r = one(B, max_bars=3)
    assert (r['R'], r['exit'], r['i_exit']) == (0.5, 3, 3)
    s = [0, 0, 0, 1, 1, 1, 1]
    r = one(B, sess=s)
    assert (r['R'], r['exit'], r['i_exit']) == (0.5, 4, 2)
    r = one(B, sess=s, flat_eos=False, max_bars=4)
    assert (r['exit'], r['i_exit']) == (3, 4)
    assert one(B, max_bars=3, cost=0.4)['R'] == pytest.approx(0.5 - 0.2)
    D = dutil.make_data(B)
    assert bt.run(D, [0], [1], [98.0], max_bars=3)['R'][0] == pytest.approx(0.5 - data.COST['GC'] / 2)


def test_khong_vao_duoc():
    B = [N, (100, 105, 99, 104), N]
    assert np.isnan(one(B, sess=[0, 1, 1])['R'])                 # khác phiên
    assert np.isnan(one(B, t=[0, 301, 361])['R'])                # nến kế cách > 5 phút
    assert one(B, t=[0, 300, 360])['exit'] == 1                  # đúng 5 phút vẫn vào
    for kw in (dict(sl=100.0), dict(sl=101.0), dict(i=-1), dict(i=2), dict(sl=np.nan)):
        r = one(B, **kw)
        assert np.isnan(r['R']) and r['exit'] == 0 and r['i_exit'] == -1


@pytest.fixture(scope='module')
def real():
    D = dutil.slice_data(data.load('GC'), 200000, 215000)
    rng = np.random.default_rng(1)
    i = np.sort(rng.integers(0, D.n, 3000))
    s = rng.choice([-1, 1], 3000)
    sl = D.c[i] - s * np.round(rng.uniform(-0.3, 6, 3000), 1)
    return D, i, s, sl


@pytest.mark.parametrize('kw', [{}, dict(rr=1.0, max_bars=20), dict(rr=3.0, flat_eos=False)])
def test_numba_bang_python(real, kw):
    D, i, s, sl = real
    a, b = bt.run(D, i, s, sl, **kw), bt.run_py(D, i, s, sl, **kw)
    for k in bt.KEYS:
        np.testing.assert_allclose(a[k], b[k], rtol=1e-12, err_msg=k)
    assert set(a['exit']) >= {0, 1, 2}


def test_doi_chung(real):
    D, i, s, sl = real
    ev = pd.DataFrame(dict(i_sig=i, side=s, sl=sl))
    r = bt.run(D, i, s, sl)
    C = bt.controls(D, ev, k=20, seed=3, full=True)
    assert C['R'].shape == (len(i), 20)
    assert np.array_equal(C['R'], bt.controls(D, ev, k=20, seed=3), equal_nan=True)
    ok = C['i_sig'] >= 0
    assert np.array_equal(ok.any(1), ~np.isnan(r['R'])) and np.array_equal(ok, ~np.isnan(C['R']))
    I = np.repeat(i[:, None], 20, 1)
    j, i0 = C['i_sig'][ok], I[ok]
    assert (j != i0).all() and (D.sess[j] == D.sess[i0]).all() and (np.abs(D.t[j] - D.t[i0]) <= 3600).all()
    d = (j - i0)
    assert abs(d.mean()) < 1.0 and d.min() == -60 and d.max() == 60
    # chấm lại từng lệnh đối chứng bằng run() với cùng khoảng stop
    sd = np.repeat(s[:, None], 20, 1)[ok]
    dist = np.repeat(r['sl_dist'][:, None], 20, 1)[ok]
    z = bt.run(D, j, sd, D.o[j + 1] - sd * dist)
    np.testing.assert_allclose(z['R'], C['R'][ok], atol=1e-9)
    # ext -> stop mặc định
    e2 = pd.DataFrame(dict(i_sig=i, side=s, ext=sl + s * data.SL_BUF['GC']))
    np.testing.assert_allclose(bt.sl_of(D, e2), sl)


def test_stats():
    D = dutil.make_data([N] * 4, sess=[0, 1, 2, 3])
    D.s_date = np.array(['2024-12-30', '2025-06-30', '2025-07-01', '2025-07-02'])
    R, x = np.array([2, -1, -1, 0.5, np.nan]), np.array([1, 2, 2, 3, 0])
    s = bt.stats(R, [0, 1, 2, 3, 3], exit=x, D=D)
    assert (s['n'], s['hit'], s['win'], s['mean'], s['total']) == (4, 0.25, 0.5, 0.125, 0.5)
    assert s['half'].index.tolist() == ['2024H2', '2025H1', '2025H2'] and s['half'].n.tolist() == [1, 1, 2]
    assert s['lo5'] < s['mean'] < s['hi95']
    assert bt.stats(np.array([[1, 3], [2, 2.]]), [0, 1])['mean'] == 2
    assert bt.stats([], [])['n'] == 0
    # mọi lệnh nằm trong một phiên ⇒ lấy mẫu lại theo phiên không có dao động
    s = bt.stats([1, -1, 2.], [5, 5, 5])
    assert s['lo5'] == s['hi95'] == pytest.approx(2 / 3)
    # nhiều phiên độc lập: khoảng 5–95 % gần công thức chuẩn
    r = np.random.default_rng(0).normal(0, 1, 4000)
    s = bt.stats(r, np.arange(4000))
    assert s['hi95'] - s['lo5'] == pytest.approx(2 * 1.645 / 4000 ** 0.5, rel=0.1)


def test_dedup():
    #            giữ  trong lệnh  đúng nến thoát  không vào được  sau
    assert bt.dedup([10, 15, 20, 25, 40], [20, 18, 30, -1, 50]).tolist() == [True, False, True, False, True]
    assert bt.dedup([20, 10], [30, 25]).tolist() == [False, True]      # không cần xếp sẵn
