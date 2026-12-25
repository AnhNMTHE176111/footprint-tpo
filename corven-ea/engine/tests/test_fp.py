# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import fp
import data, dutil
import numpy as np
import pytest


def feats(levels, rt=1, tpp=1):
    tk = sorted(levels)
    D = dutil.make_data([(tk[0], tk[-1], tk[0], tk[-1], levels)], tpp=tpp)
    B = fp.build(D, 1, rt)
    return B, {k: v[0] for k, v in fp.features(B).items()}


def test_build_gop_hang_va_gop_nen():
    # hai nến M1 trong cùng nến M5, hàng 2 tick; tick 10,11 -> hàng 5; 12 -> 6; 15 -> 7; mức (0,0) không tạo hàng
    D = dutil.make_data([(10, 12, 10, 12, {10: (1, 2), 11: (3, 4), 12: (5, 6)}),
                         (12, 15, 11, 15, {11: (10, 0), 13: (0, 0), 15: (0, 7), 18: (0, 0)})])
    B = fp.build(D, 5, 2)
    assert B['ptr'].tolist() == [0, 3]
    assert B['row'].tolist() == [5, 6, 7]
    assert B['bid'].tolist() == [14, 5, 0] and B['ask'].tolist() == [6, 6, 7]


def test_poc_va_mep_nen():
    B, F = feats({10: (4, 1), 11: (2, 3), 12: (20, 10), 13: (0, 8), 14: (1, 2)})
    assert (F['nrows'], F['poc_row'], F['poc_bid'], F['poc_ask'], F['poc_pos']) == (5, 12, 20, 10, 0.5)
    assert (F['bot_bid'], F['bot_ask'], F['top_bid'], F['top_ask']) == (4, 1, 1, 2)
    assert (F['bidBot2'], F['askTop2']) == (6, 10)
    assert F['delta'] == 24 - 27 and F['vol'] == 51
    assert F['mean_bid_row'] == pytest.approx(27 / 5) and F['mean_ask_row'] == pytest.approx(24 / 5)
    assert F['askTop3mean'] == pytest.approx(20 / 3) and F['bidBot3mean'] == pytest.approx(26 / 3)


def test_mat_can_bang_cheo_buy():
    # buy tại r so với bid[r−1]: 11: 15≥3·5 ✓; 12: 9≥3·3 ✓; 13: 4<5 ✗; 14: 30≥3·2 ✓; đáy 10: ask 4 < 5 ✗
    _, F = feats({10: (5, 4), 11: (3, 15), 12: (1, 9), 13: (2, 4), 14: (9, 30)})
    assert (F['nB'], F['stkB'], F['stkB_lo'], F['stkB_hi']) == (3, 2, 11, 12)
    # ngay dưới ngưỡng 3 lần
    _, F = feats({10: (5, 0), 11: (3, 14)})
    assert F['nB'] == 0


def test_mat_can_bang_cheo_sell():
    # sell tại r so với ask[r+1]: 13 (đỉnh, không có hàng trên ⇒ ask = 0): 6 ✓; 12: 9≥3·3 ✓; 11: 6≥3·2 ✓; 10: 5<3·9
    _, F = feats({10: (5, 0), 11: (6, 9), 12: (9, 2), 13: (6, 3)})
    assert (F['nS'], F['stkS'], F['stkS_lo'], F['stkS_hi']) == (3, 3, 11, 13)


def test_chuoi_dut_khi_thieu_hang():
    # hàng 12 không có: 13 vẫn là mất cân bằng (bid hàng 12 = 0) nhưng không nối chuỗi với 11
    _, F = feats({10: (0, 9), 11: (0, 9), 13: (0, 9)})
    assert (F['nB'], F['stkB'], F['stkB_lo'], F['stkB_hi']) == (3, 2, 10, 11)


def test_gia_mep_chuoi_voi_hang_nhieu_tick():
    _, F = feats({20: (0, 9), 22: (0, 9), 24: (0, 9)}, rt=2, tpp=10)
    assert (F['stkB'], F['stkB_lo'], F['stkB_hi']) == (3, 2.0, 2.5)      # tick 20 … 25
    assert np.isnan(F['stkS_lo'])


def test_du_lieu_that_khop_tong():
    D = data.load('GC')
    D = dutil.slice_data(D, 300000, 310000)
    for tf in (1, 5, 15):
        B = fp.build(D, tf)
        F = fp.features(B)
        assert np.array_equal(F['delta'], B['bars']['delta'])
        ab = np.add.reduceat(D.bid + D.ask, B['bars']['a'])
        assert np.array_equal(F['vol_ba'], ab)
        # Python thuần cho vài nến
        for k in range(50, len(F['nrows']), 397):
            d = {}
            for x in range(D.lv_ptr[B['bars']['a'][k]], D.lv_ptr[B['bars']['b'][k] + 1]):
                r = int(D.lv_tick[x]) // B['row_ticks']
                p = d.setdefault(r, [0, 0])
                p[0] += D.lv_bid[x]; p[1] += D.lv_ask[x]
            d = {r: p for r, p in d.items() if sum(p) > 0}
            nB = sum(p[1] >= 5 and p[1] >= 3 * d.get(r - 1, (0, 0))[0] for r, p in d.items())
            nS = sum(p[0] >= 5 and p[0] >= 3 * d.get(r + 1, (0, 0))[1] for r, p in d.items())
            assert (F['nrows'][k], F['nB'][k], F['nS'][k]) == (len(d), nB, nS)
            assert sum(d[F['poc_row'][k]]) == max(sum(p) for p in d.values())
