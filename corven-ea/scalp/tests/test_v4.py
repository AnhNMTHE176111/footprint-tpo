# -*- coding: utf-8 -*-
"""Test luật hai điều kiện (bản 4, v2.conds): điều kiện cần = một bên thất bại, điều kiện đủ = một bên thắng trên nến xác nhận."""
import numpy as np
import pandas as pd
import pytest

import trap
import v2
from test_trap import side, need_cache

BIT = {k: 1 << i for i, k in enumerate(v2.KINDS)}


def one(sd, cf, kinds, dot=0, stk=False, wrong=False):
    """Nến 0 = nến setup (đỉnh 110, đáy 100), nến 1 = nến xác nhận viết theo phía BUY; sd = −1 lật gương."""
    R = np.array([(105, 110, 100, 104), cf], float)
    o, h, l, c = R.T if sd > 0 else (-R[:, [0, 2, 1, 3]]).T
    z = lambda v: np.array([0, v])
    b = (sd > 0) != wrong                      # wrong = bằng chứng nằm ở phía NGƯỢC lệnh
    P = dict(o=o, h=h, l=l, c=c, bb=z(dot if b else 0), bs=z(0 if b else dot), zB=z(stk and b).astype(bool), zS=z(stk and not b).astype(bool))
    S = pd.DataFrame(dict(i_sig=[1], side=[sd], kinds=[sum(BIT[k] for k in kinds)], i_k0=[0], i_key=[0]))
    return v2.conds(P, S).iloc[0]


POOR = (105, 110, 100, 107)                    # thân 0,2; râu phía đóng cửa 0,3; không vượt 110: không có bằng chứng nào


@side
@pytest.mark.parametrize('cf, col', [((105, 110, 100, 107.5), 'w_wick'), ((109, 116, 100, 111), 'w_beyond'), ((102, 110, 100, 107), 'w_body')])
def test_than_du_lon_tung_cach(sd, cf, col):
    X = one(sd, cf, ['TRAPB'])
    assert [k for k in v2.WIN_NAMES if X[k]] == [col] and X.win and X.ok4


@side
def test_khong_ben_nao_thang_thi_bo(sd):
    X = one(sd, POOR, ['TRAPB', 'STKR'])
    assert X.fail and not X.win and not X.ok4


@side
@pytest.mark.parametrize('kw', [dict(dot=30), dict(stk=True)])
def test_bong_no_va_chuoi_phai_dung_phia(sd, kw):
    assert one(sd, POOR, ['DIV'], **kw).ok4
    assert not one(sd, POOR, ['DIV'], wrong=True, **kw).ok4


@side
@pytest.mark.parametrize('kinds, fail, ok', [(['TRAPB'], 1, 1), (['DIV'], 1, 1), (['ABS'], 1, 1), (['EXH'], 1, 1), (['STKR'], 0, 1), (['FB'], 0, 0),
                                             (['POCL'], 0, 0), (['FB', 'EXH'], 1, 1)])
def test_dieu_kien_can(sd, kinds, fail, ok):
    X = one(sd, (102, 110, 100, 109), kinds)
    assert bool(X.fail) == bool(fail) and bool(X.ok4) == bool(ok)


@need_cache
def test_du_lieu_that_moi_lenh_dat_luat():
    from trap import data
    D = data.load('NQ'); P = trap.prep(D); m = data.split_mask(D, 'DEV')
    S = v2.signals(D, P, m, ban=4)
    f = np.any([v2.has(S, k) for k in v2.FAIL], axis=0)
    assert len(S) and (f | v2.has(S, 'STKR')).all() and S.win.all() and not v2.has(S, 'POCL').any()
    for k in v2.FAIL:                          # cả bốn loại đều tự ra lệnh được
        assert (S.kinds.values == BIT[k]).any()
    assert m[S.i_sig.values].all()
