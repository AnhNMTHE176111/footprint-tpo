# -*- coding: utf-8 -*-
import os, sys, pickle
from types import SimpleNamespace

import numpy as np
import pytest

import round_rules as RR

NQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'benzo-trader', 'research', 'nq_setup_2026-11-26')
CACHE = os.environ.get('FABIO_CACHE', '')


def _ref(h, l, cl):
    sys.path.insert(0, NQ)
    import nq_setup
    m = SimpleNamespace(b=SimpleNamespace(h=h, l=l, c=cl), ph=[], pl=[], dir=[])
    for i in range(len(cl)):
        nq_setup.Machine._structure(m, i)
    return np.array(m.dir)


def _walk(n, seed):
    r = np.random.default_rng(seed)
    cl = 100 + np.cumsum(r.normal(0, 1, n)).round(2)
    o = np.r_[cl[0], cl[:-1]]
    h = np.maximum(o, cl) + r.uniform(0, 1, n).round(2)
    l = np.minimum(o, cl) - r.uniform(0, 1, n).round(2)
    return h, l, cl


@pytest.mark.parametrize('seed', [1, 2, 3])
def test_khop_nq_setup(seed):
    h, l, cl = _walk(3000, seed)          # đủ dài để kích hoạt cắt danh sách đỉnh/đáy (>50)
    assert (RR.structure_dir(h, l, cl) == _ref(h, l, cl)).all()


def test_khong_nhin_truoc():
    h, l, cl = _walk(2000, 7)
    full = RR.structure_dir(h, l, cl)
    for k in (5, 100, 777, 1999):
        assert (RR.structure_dir(h[:k], l[:k], cl[:k]) == full[:k]).all()


def test_tay_dinh_day_va_gay():
    # đáy cao dần + đỉnh cao dần -> +1; nến đóng dưới đáy gần nhất -> -1
    h = np.array([10, 12, 11, 14, 13, 16, 15, 15.5, 9.0])
    l = np.array([8, 10, 9, 12, 11, 14, 13, 13.5, 7.0])
    cl = np.array([9, 11, 10, 13, 12, 15, 14, 14.5, 8.0])
    d = RR.structure_dir(h, l, cl)
    assert d[5] == 1 and d[8] == -1
    assert (d == _ref(h, l, cl)).all()


def test_luat_loc_chieu():
    c = SimpleNamespace(h=np.zeros(3), l=np.zeros(3), c=np.zeros(3), dir_m1=np.array([1, -1, 0]))
    f = RR.cau_truc_m1
    assert f(c, None, dict(i=0, side=1), None) and not f(c, None, dict(i=0, side=-1), None)
    assert f(c, None, dict(i=1, side=-1), None) and not f(c, None, dict(i=1, side=1), None)
    assert f(c, None, dict(i=2, side=1), None) and f(c, None, dict(i=2, side=-1), None)


@pytest.mark.skipif(not CACHE, reason='cần FABIO_CACHE')
def test_du_lieu_that_khop_nq_setup():
    c = pickle.load(open(os.path.join(CACHE, 'corven_train_ctx.pkl'), 'rb'))
    a = slice(0, 20000)
    assert (RR.structure_dir(c.h[a], c.l[a], c.c[a]) == _ref(c.h[a], c.l[a], c.c[a])).all()


def test_stacked_can_kem():
    f = RR.stacked_can_kem
    assert not f(None, None, {}, dict(sec='stacked_moi'))
    for s in ('stacked_moi+hap_thu', 'kiet_suc+stacked_moi', 'hap_thu', 'stop_hunt', 'kiet_suc'):
        assert f(None, None, {}, dict(sec=s))


def test_cfg_vong():
    import rounds_cfg as RC
    assert [n for n, _ in RC.cfg_of(0).extra] == []
    assert [n for n, _ in RC.cfg_of(1).extra] == ['cau_truc_m1']
    assert [n for n, _ in RC.cfg_of(2).extra] == ['cau_truc_m1', 'stacked_can_kem']


def test_nguoc_can_kiet_suc():
    f = RR.nguoc_can_kiet_suc
    assert f(None, None, {}, dict(danh_nguoc=0, sec='hap_thu'))
    assert not f(None, None, {}, dict(danh_nguoc=1, sec='hap_thu'))
    assert not f(None, None, {}, dict(danh_nguoc=1, sec='stacked_moi+hap_thu'))
    assert f(None, None, {}, dict(danh_nguoc=1, sec='kiet_suc+stacked_moi'))


def test_cfg_vong4():
    import rounds_cfg as RC
    assert [n for n, _ in RC.cfg_of(3).extra] == ['cau_truc_m1', 'stacked_can_kem'] and not RC.cfg_of(3).doi_vai
    assert [n for n, _ in RC.cfg_of(4).extra] == ['cau_truc_m1', 'stacked_can_kem', 'nguoc_can_kiet_suc']
