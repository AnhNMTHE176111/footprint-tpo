# -*- coding: utf-8 -*-
"""Test range đẹp (range_dep.py, vung.range_m1). Dữ liệu thật chỉ xét giai đoạn học; không chấm lệnh nào."""
import numpy as np
import pandas as pd
import pytest

import gio
import range_dep as rd
import vung
from vung import data
from test_trap import need_cache, _dev_end
from test_vung import ARR, consistent, cut, fake, flip


def nen(c, r=2.0):
    """Nến giả từ chuỗi giá đóng: mở = đóng nến trước, râu r / 2 mỗi bên."""
    c = np.asarray(c, float); o = np.r_[c[0], c[:-1]]
    return o, np.maximum(o, c) + r / 2, np.minimum(o, c) - r / 2, c


def bo(c, moc=(), **kw):
    o, h, l, c = nen(c)
    D = type('D', (), dict(n=len(c), o=o, h=h, l=l, c=c, seg=np.zeros(len(c), int)))
    return rd.run(D, rd.Params(**kw), moc)


def song(k, cao=10, nua=6):
    """k nửa nhịp lên xuống giữa 100 và 100 + cao, mỗi nửa nhịp `nua` nến."""
    x = np.concatenate([np.linspace(0, cao, nua + 1)[1:] if q % 2 == 0 else np.linspace(cao, 0, nua + 1)[1:] for q in range(k)])
    return 100 + x


def test_di_ngang_ro_thi_ve():
    R = bo(song(12))[3]
    assert len(R) == 1 and abs(R.top0[0] - 111) < 1e-9 and abs(R.bot0[0] - 99) < 1e-9 and R.birth[0] - R.start[0] + 1 >= 30


@pytest.mark.parametrize('sd', [1, -1])
def test_trend_khong_ve(sd):
    """Tăng / giảm bậc thang đều: mỗi nhịp đỉnh đáy dời đi nên không có range."""
    c = song(30) + np.arange(180) * 0.8
    assert len(bo(c if sd > 0 else -c)[3]) == 0


def test_nhip_nghi_ngan_khong_ve():
    c = np.r_[np.arange(60, 100, 2.0), song(4, 8, 6)[:24], np.arange(100, 160, 2.0)]
    assert len(bo(c)[3]) == 0


def test_khong_vat_qua_mo_cua():
    c = song(12)
    b = int(bo(c)[3].birth[0])
    R = bo(c, moc=[b - 5])[3]
    assert (R.start >= b - 5).all() and (len(R) == 0 or R.birth[0] >= b - 5 + 29)


def test_doan_khong_lien_mach():
    D = fake(1, n=100, cuts=(50,)); D.seg = np.arange(100) % 2
    with pytest.raises(ValueError):
        rd.run(D)


def bat_bien(R, D, p=rd.Params()):
    consistent(R, D)
    r = R['ranges']
    assert (r.birth - r.start + 1 >= p.MinBars).all() and (r.birth - r.start < p.MaxLook).all()
    assert ((r.top0 - r.bot0) >= p.HminA * r.abr - 1e-9).all()
    assert ((r.birth - r.start + 1) * r.abr >= p.LenK * (r.top0 - r.bot0) - 1e-6).all()
    assert (r.start.values[1:] > r['last'].values[:-1]).all()                    # không chồng thời gian
    for w in r.itertuples():
        x = D.c[w.start:w.birth + 1]
        assert x.max() <= w.top0 + w.tol and x.min() >= w.bot0 - w.tol
    np.testing.assert_array_equal(R['rg_busy'], np.isin(R['rg_state'], (0, 1)))


@pytest.mark.parametrize('seed', range(4))
def test_gia_lap(seed):
    D = fake(seed + 70, n=6000, cuts=(2500,))
    R = vung._dep(D, rd.Params(), [])
    assert len(R['ranges']) > 5
    bat_bien(R, D)
    G = vung._dep(flip(D), rd.Params(), [])                                      # lật gương
    np.testing.assert_array_equal(R['rg_id'], G['rg_id'])
    np.testing.assert_allclose(R['rg_top'], 40000 - G['rg_bot'])
    np.testing.assert_array_equal(R['lb_side'], -G['lb_side'])
    for k in (1700, 4100, 5555):                                                 # cắt cụt: quá khứ không đổi
        Q = vung._dep(cut(D, k), rd.Params(), [])
        for q in ARR:
            np.testing.assert_array_equal(R[q][:k], Q[q])


@pytest.fixture(scope='module')
def real():
    D = data.load('NQ')
    return D, vung.range_m1(D), _dev_end(D)


@need_cache
def test_that_bat_bien(real):
    D, R, _ = real
    bat_bien(R, D)
    M = gio.moc_nen(D, tin=False).bar.to_numpy()
    r = R['ranges']
    x = M[np.searchsorted(M, r.birth.to_numpy(), side='right') - 1]              # nến mở cửa gần nhất trước nến biết
    assert (r.start.to_numpy()[r.birth.to_numpy() >= M[0]] >= x[r.birth.to_numpy() >= M[0]]).all()


@need_cache
def test_that_cat_cut(real):
    D, R, n = real
    for k in (15523, n):
        Q = vung.range_m1(cut(D, k), cache=False)
        for q in ARR:
            np.testing.assert_array_equal(R[q][:k], Q[q])


@need_cache
def test_that_nhip_tang_18_06(real):
    """Người học: 18/06 18:41 → 20:27 là một nhịp tăng, không được có range nào sinh ra."""
    D, R, _ = real
    i = [int(np.searchsorted(D.t, pd.Timestamp(f'2026-06-18 {h}', tz='Asia/Ho_Chi_Minh').timestamp())) for h in ('18:41', '20:27')]
    assert D.t[i[0]] == pd.Timestamp('2026-06-18 18:41', tz='Asia/Ho_Chi_Minh').timestamp()
    r = R['ranges']
    assert not ((r.birth >= i[0]) & (r.start <= i[1])).any() and not R['rg_busy'][i[0]:i[1] + 1].any()
