# -*- coding: utf-8 -*-
"""Test v7.py (tín hiệu bản 7, SPEC-BAN7.md mục 3): ca dựng tay từng nhánh, đối chiếu bản Python thuần viết theo lời đặc tả, lật gương, cắt cụt
(nến ngẫu nhiên + dữ liệu thật giai đoạn học), công tắc của bản 6 ra đúng bản 6, và tám lệnh bỏ lỡ người học chỉ ra ở vòng 4.
Không test nào chấm lệnh trên dữ liệu thật; dữ liệu thật chỉ xét lệnh của giai đoạn học (DEV)."""
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc7
import r27_ban7 as r27
import v2
import v5
import v6
import v7
from trap import BUF, HALF, data
from test_trap import Bars, random_bars, side, need_cache, conf_ref, _cut, _dev_end, SEEDS
from test_v5 import I, F, NAN, rnd, rnd_dots, P_of, trap_P
from test_v6 import ev
from test_bc7 import zone_tab

T3 = 1 / 3


# ================================================================ 1. _dot_lv7: bóng trap rộng (tâm hàng nằm trong râu)
def dot_lv7(sd, bars, dots=(), bigs=(), rong=True):
    """Viết theo phía bóng BUY ở râu trên (lệnh sell). bars = [(o, h, l, c)], dots / bigs = [(nến, giá tâm, phía)]. sd = +1 lật gương.
    -> (mức phía bị trap, mức phía kia), đã đổi lại dấu."""
    g = 1 if sd < 0 else -1
    o, h, l, c = F(bars).T
    o, h, l, c = (o, h, l, c) if g > 0 else (-o, -l, -h, -c)

    def pack(x):
        x = sorted(x, key=lambda r: r[0])
        ptr = np.searchsorted([r[0] for r in x], np.arange(len(bars) + 1)).astype(np.int64)
        return ptr, F([g * r[1] for r in x]), I([g * r[2] for r in x])
    tb, ts = v7._dot_lv7(o, h, l, c, *pack(dots), *pack(bigs), rong)
    return (tb, ts) if g > 0 else (-ts, -tb)


BAR = (100, 110, 90, 102)                      # thân 100 – 102, râu trên tới 110, râu dưới tới 90


@side
@pytest.mark.parametrize('p, cu, moi', [(105, 105 + HALF, 105 + HALF), (102 + HALF, 102 + 2 * HALF, 102 + 2 * HALF),
                                        (102 + HALF - .25, NAN, 103.5), (102.25, NAN, 102.25 + HALF), (102, NAN, NAN), (101, NAN, NAN), (95, NAN, NAN),
                                        (110, 110, 110), (110.25, 110, 110)],
                         ids=['trong râu', 'sát thân', 'lấn thân 1 tick', 'tâm trên thân 1 tick', 'tâm đúng mép thân', 'trong thân', 'râu dưới',
                              'tâm = đỉnh', 'tâm vượt đỉnh, hàng còn trọn trong râu'])
def test_muc_bong_rong(sd, p, cu, moi):
    """cu = mức theo luật bản 5 (cả hàng 8 tick nằm trọn trong râu); moi = luật bản 7 (thêm: tâm hàng nằm trong râu)."""
    for rong, lv in ((False, cu), (True, moi)):
        a, b = dot_lv7(sd, [BAR], [(0, p, 1)], rong=rong)
        np.testing.assert_array_equal(a, [lv])
        assert np.isnan(b).all()


@side
def test_bong_rong_tam_phai_nam_trong_nen(sd):
    """Râu trên chỉ 0,5 điểm (thân tới 102, đỉnh 102,5): hàng có tâm 102,25 / 102,5 là bóng trap; tâm 102,75 nằm ngoài nến thì không."""
    bar = (100, 102.5, 90, 102)
    f = lambda p: dot_lv7(sd, [bar], [(0, p, 1)])[0][0]
    assert f(102.25) == 102.5 and f(102.5) == 102.5 and np.isnan(f(102.75)) and np.isnan(f(102))
    assert np.isnan(dot_lv7(sd, [bar], [(0, 102.25, -1)])[0][0])                          # sai phía
    assert np.isnan(dot_lv7(sd, [(100, 102, 90, 102)], [(0, 102.25, 1)])[0][0])          # nến không có râu trên


@side
def test_bong_rong_lay_cai_xa_nhat_va_vong_lenh_lon_nhu_cu(sd):
    f = lambda *a, **k: dot_lv7(sd, [BAR], *a, **k)[0][0]
    assert f([(0, 102.5, 1), (0, 107, 1), (0, 104, 1)]) == 107 + HALF
    assert f([], [(0, 106, 1)]) == 106 and np.isnan(f([], [(0, 102, 1)])) and np.isnan(f([], [(0, 106, -1)]))
    assert f([(0, 102.5, 1)], [(0, 108, 1)]) == 108 and f([(0, 102.5, 1)], [(0, 103, 1)]) == 102.5 + HALF


def ref_dot_lv7(b, dots, bigs, rong):
    """Viết theo lời: bóng trap = hàng nằm trọn trong râu, hoặc (rong) tâm hàng nằm trong râu; mức = mép ngoài của hàng, không vượt râu."""
    (ptr, dp, ds), (bptr, bp, bs) = dots, bigs
    tb, ts = np.full(b.n, NAN), np.full(b.n, NAN)
    for i in range(b.n):
        top, bot = max(b.o[i], b.c[i]), min(b.o[i], b.c[i])
        up = [min(p + HALF, b.h[i]) for p, s in zip(dp[ptr[i]:ptr[i + 1]], ds[ptr[i]:ptr[i + 1]]) if s > 0 and (p - HALF >= top or (rong and top < p <= b.h[i]))]
        dn = [max(p - HALF, b.l[i]) for p, s in zip(dp[ptr[i]:ptr[i + 1]], ds[ptr[i]:ptr[i + 1]]) if s < 0 and (p + HALF <= bot or (rong and b.l[i] <= p < bot))]
        up += [p for p, s in zip(bp[bptr[i]:bptr[i + 1]], bs[bptr[i]:bptr[i + 1]]) if s > 0 and p > top]
        dn += [p for p, s in zip(bp[bptr[i]:bptr[i + 1]], bs[bptr[i]:bptr[i + 1]]) if s < 0 and p < bot]
        if up:
            tb[i] = max(up)
        if dn:
            ts[i] = min(dn)
    return tb, ts


@pytest.mark.parametrize('seed', SEEDS)
def test_dot_lv7_doi_chieu_va_bao_ham(seed):
    """rong = False ra đúng v5._dot_lv; rong = True khớp bản viết lại; mọi bóng trap của bản 5 vẫn là bóng trap và mức không gần hơn; lật gương."""
    b, r = random_bars(seed)
    dots, bigs = rnd_dots(b, r), rnd_dots(b, r)
    cu = v5._dot_lv(b.o, b.h, b.l, b.c, *dots, *bigs)
    for rong in (False, True):
        got = v7._dot_lv7(b.o, b.h, b.l, b.c, *dots, *bigs, rong)
        for x, y in zip(got, ref_dot_lv7(b, dots, bigs, rong)):
            np.testing.assert_array_equal(x, y)
        if not rong:
            for x, y in zip(got, cu):
                np.testing.assert_array_equal(x, y)
    tb, ts = got
    assert (np.isfinite(tb) >= np.isfinite(cu[0])).all() and (np.isfinite(ts) >= np.isfinite(cu[1])).all()
    with np.errstate(invalid='ignore'):
        assert (tb >= cu[0])[np.isfinite(cu[0])].all() and (ts <= cu[1])[np.isfinite(cu[1])].all()
    assert np.isfinite(tb).sum() > np.isfinite(cu[0]).sum() + 5 and np.isfinite(ts).sum() > np.isfinite(cu[1]).sum() + 5
    m = b.mirror()
    f = lambda d: (d[0], -d[1], -d[2])
    mb, ms = v7._dot_lv7(m.o, m.h, m.l, m.c, *f(dots), *f(bigs), True)
    np.testing.assert_array_equal(-ms, tb)
    np.testing.assert_array_equal(-mb, ts)


# ================================================================ 5. k_trap7: nến có bóng trap ở cả hai râu
def test_k_trap7_yeu():
    P = trap_P([(100, 110, 95, 102, 108, 96),          # râu trên dài hơn: phía sell (bóng buy ở râu trên) chính, phía buy yếu
                (100, 105, 90, 102, 104, 92),          # râu dưới dài hơn: phía buy chính, phía sell yếu
                (100, 107, 95, 102, 106, 96),          # hai râu bằng nhau: cả hai phía đều yếu
                (100, 103, 80, 102, 103, NAN),         # chỉ một bóng: không yếu dù râu ngắn hơn
                (100, 130, 99, 102, NAN, 99),
                (100, 105, 95, 102, NAN, NAN)])
    f = lambda hai: list(v7.k_trap7(P, hai)[['i_key', 'side', 'lv', 'ext', 'edge', 'yeu']].itertuples(index=False, name=None))
    assert f(True) == [(0, -1, 108, 110, 100, 0), (0, 1, 96, 95, 102, 1), (1, -1, 104, 105, 100, 1), (1, 1, 92, 90, 102, 0),
                       (2, -1, 106, 107, 100, 1), (2, 1, 96, 95, 102, 1), (3, -1, 103, 103, 100, 0), (4, 1, 99, 99, 102, 0)]
    assert f(False) == [(0, -1, 108, 110, 100, 0), (1, 1, 92, 90, 102, 0), (3, -1, 103, 103, 100, 0), (4, 1, 99, 99, 102, 0)]
    assert list(v7.k_trap7(P).yeu) == [0, 1, 1, 0, 1, 1, 0, 0]                              # mặc định: tính cả phía yếu


@pytest.mark.parametrize('seed', SEEDS)
def test_k_trap7_bo_phia_yeu_ra_dung_ban_5(seed):
    b, tb, ts, _ = rnd(seed)
    P = P_of(b, tb, ts)
    a, c = v7.k_trap7(P, hai=False), v5.k_trap(P, 'long')
    pd.testing.assert_frame_equal(a.drop(columns='yeu'), c[a.columns.drop('yeu')].reset_index(drop=True), check_dtype=False)
    assert (a.yeu == 0).all() and v7.k_trap7(P).yeu.sum() > 10 and len(v7.k_trap7(P)) == len(v5.k_trap(P, 'all'))


# ================================================================ 2 – 5. _xn7: nến xác nhận của nến trap
KEY = (100, 110, 99, 101, 5)                   # nến trap phía sell: đỉnh 110, thân 100 – 101, đáy 99
MID = (101, 105, 100, 101, 0)                  # không vượt râu, không phải nến xác nhận
POKE = (101, 112, 100, 101, 0)                 # thò râu qua 110, đóng lại bên trong
CF = (101, 102, 94, 95, -5)                    # nến xác nhận sell, đóng dưới cả nến trap
CF2 = (101, 101.5, 99.25, 99.5, -5)            # nến xác nhận sell đóng dưới thân nến trap (100) nhưng chưa dưới đáy nến trap (99)
TU = (108, 110, 99, 100, -5)                   # nến trap tự đóng mạnh xuống: thân 8 / 11, râu dưới 1 / 11
MAC = dict(G=5, clv=.6, wick=1.0, kill=1, buf=BUF, res=-1, usl=1, tu=1, tu_wick=T3, tu_body=.5)


def xn7(sd, rows, lv=107.0, tb=None, sess=None, key=0, yeu=0, **kw):
    """Ca viết theo phía SELL (bóng buy ở râu trên), sd = +1 lật gương. tb = {nến: mức bóng trap buy}.
    -> None hoặc (nến xác nhận, und, stop-loss, stop-loss qua râu cả cụm) theo phía sell."""
    a = dict(MAC, **kw)
    b = Bars(rows, sess)
    x = np.full(b.n, NAN); x[key] = lv
    for i, v in (tb or {}).items():
        x[i] = v
    no = np.full(b.n, NAN)
    ext, edge = b.h[key], min(b.o[key], b.c[key])
    q, tbx, tsx = (b, x, no) if sd < 0 else (b.mirror(), no, -x)
    g = -sd
    R, sl, slw = v7._xn7(q.o, q.h, q.l, q.c, q.dl, q.sess, tbx, tsx, I([key]), I([sd]), F([g * lv]), F([g * ext]), F([g * edge]), I([yeu]),
                         a['G'], a['clv'], float(a['wick']), a['kill'], float(a['buf']), a['res'], a['usl'], a['tu'], a['tu_wick'], a['tu_body'])
    assert len(R) == len(sl) == len(slw) <= 1
    return (int(R[0, 1]), int(R[0, 2]), g * float(sl[0]), g * float(slw[0])) if len(R) else None


@side
def test_xn7_nen_ngay_sau_va_het_G(sd):
    assert xn7(sd, [KEY, CF]) == (1, 0, 108, 111) and xn7(sd, [KEY, CF], buf=.25) == (1, 0, 107.25, 111)
    for k in range(1, 6):
        assert xn7(sd, [KEY] + [MID] * (k - 1) + [CF])[0] == k
    assert xn7(sd, [KEY] + [MID] * 5 + [CF]) is None and xn7(sd, [KEY] + [MID] * 3 + [CF], G=3) is None
    assert xn7(sd, [KEY, CF], sess=[0, 1]) is None and xn7(sd, [KEY, MID, CF], sess=[0, 0, 1]) is None
    assert xn7(sd, [KEY, (103, 104, 99.5, 100, -5)]) is None                                # đóng đúng mép thân nến trap
    assert xn7(sd, [KEY, CF2]) == (1, 0, 108, 111)                                          # chưa bị thò râu: đóng dưới thân là đủ


@side
def test_xn7_nen_trap_tu_xac_nhan(sd):
    """Thay đổi 4. Nến trap tự đóng mạnh về phía lệnh → nến xác nhận là chính nó; stop-loss sau bóng trap, không tìm tiếp nến sau."""
    assert xn7(sd, [TU, CF]) == (0, 0, 108, 111) and xn7(sd, [TU]) == (0, 0, 108, 111)
    assert xn7(sd, [TU, CF], tu=0) == (1, 0, 108, 111)                                      # tắt công tắc: chờ nến sau như bản 5
    assert xn7(sd, [TU, CF], yeu=1) == (1, 0, 108, 111)                                     # phía râu ngắn không được tự xác nhận
    assert xn7(sd, [(108, 110, 99, 100, 5), CF]) == (1, 0, 108, 111)                        # delta ngược
    assert xn7(sd, [(100, 110, 99, 108, 5), CF])[0] == 1                                    # thân ngược
    assert xn7(sd, [(105.5, 110, 99, 100, -5)])[0] == 0 and xn7(sd, [(105.25, 110, 99, 100, -5)]) is None        # thân đúng nửa biên độ / thiếu 1 tick
    assert xn7(sd, [(108, 110, 95, 100, -5)])[0] == 0 and xn7(sd, [(108, 110, 94.75, 100, -5)]) is None          # râu đúng 1/3 / dài hơn
    assert xn7(sd, [(108, 110, 94.75, 100, -5)], tu_wick=.5)[0] == 0 and xn7(sd, [(105.25, 110, 99, 100, -5)], tu_body=.4)[0] == 0
    assert xn7(sd, [(100, 100, 100, 100, -5)], lv=100.0) is None                            # nến không biên độ
    assert xn7(sd, [TU], buf=.25) == (0, 0, 107.25, 111)


@side
def test_xn7_cua_rau(sd):
    """Thay đổi 2. wick = 1 (mặc định của bản 7): nến xác nhận râu 38 % vẫn nhận; wick = 1/3: chờ nến sau."""
    rows = [KEY, (100, 100, 87, 92, -5), (95, 96, 89, 90, -5)]
    assert xn7(sd, rows) == (1, 0, 108, 111) and xn7(sd, rows, wick=T3) == (2, 0, 108, 111)
    assert xn7(sd, [KEY, (101, 101, 95, 97, -5)], wick=T3) == (1, 0, 108, 111)              # râu đúng 1/3
    assert v7.trap_c7.__defaults__[0] == 1.0


@side
def test_xn7_bi_tho_rau_dong_vuot_moi_nen_tu_nen_trap(sd):
    """Thay đổi 3. Bị thò râu qua: res = −1 đòi đóng dưới đáy mọi nến từ nến trap (99, 100), không nhìn nến trước nến trap; res = 10 là luật
    bản 5 (đáy 10 nến trước, gồm cả nến trước nến trap)."""
    lo = (100, 101, 90, 100, 0)                 # nến trước nến trap, đáy 90
    assert xn7(sd, [KEY, POKE, CF]) == (2, 1, 103, 113)
    assert xn7(sd, [lo, KEY, POKE, CF], key=1) == (3, 1, 103, 113) and xn7(sd, [lo, KEY, POKE, CF], key=1, res=10) is None
    assert xn7(sd, [KEY, POKE, CF2]) is None and xn7(sd, [KEY, POKE, CF2], res=0) == (2, 1, 102.5, 113)      # 99,5 chưa dưới đáy nến trap 99
    assert xn7(sd, [KEY, POKE, (101, 101.5, 98.5, 99, -5)]) is None                        # đóng đúng bằng đáy: chưa vượt
    assert xn7(sd, [KEY, POKE, (101, 101.5, 98.5, 98.75, -5)])[:2] == (2, 1)
    deep = (101, 113, 96, 101, 0)               # nến thò râu có đáy 96: nến xác nhận phải đóng dưới 96
    assert xn7(sd, [KEY, deep, (101, 102, 96, 96.5, -5)]) is None and xn7(sd, [KEY, deep, (101, 102, 95, 95.75, -5)])[:2] == (2, 1)
    assert xn7(sd, [KEY, POKE, CF2, CF]) == (3, 1, 103, 113)                                # bị loại vì chưa vượt thì chờ nến sau
    assert xn7(sd, [KEY, MID, CF2]) == (2, 0, 108, 111)                                     # không bị thò râu: không đòi gì thêm


@side
def test_xn7_phia_rau_ngan_phai_dong_vuot_han_nen_trap(sd):
    """Thay đổi 5. yeu = 1: nến xác nhận phải đóng dưới đáy nến trap (99), kể cả khi chưa bị thò râu."""
    assert xn7(sd, [KEY, CF2], yeu=1) is None and xn7(sd, [KEY, CF2]) == (1, 0, 108, 111)
    assert xn7(sd, [KEY, CF], yeu=1) == (1, 0, 108, 111) and xn7(sd, [KEY, CF2, CF], yeu=1) == (2, 0, 108, 111)
    assert xn7(sd, [KEY, (101, 101.5, 98.5, 99, -5)], yeu=1) is None and xn7(sd, [KEY, (101, 101.5, 98.5, 98.75, -5)], yeu=1)[0] == 1


@side
def test_xn7_luat_huy_va_stop_loss_nhu_ban_5(sd):
    out = (101, 113, 100, 111, 5)               # đóng cửa trên râu nến trap
    assert xn7(sd, [KEY, out, CF]) is None and xn7(sd, [KEY, out, CF], kill=0) == (2, 1, 103, 114)
    assert xn7(sd, [KEY, POKE, CF], kill=2) is None and xn7(sd, [KEY, (101, 110, 100, 101, 0), CF], kill=2) == (2, 0, 108, 111)
    assert xn7(sd, [KEY, POKE, CF], usl=0) == (2, 1, 108, 113)                              # usl = 0: stop-loss vẫn theo bóng
    assert xn7(sd, [KEY, MID, CF], tb={1: 109}) == (2, 0, 110, 111) and xn7(sd, [KEY, MID, CF, MID], tb={3: 109}) == (2, 0, 108, 111)
    assert xn7(sd, [KEY, (101, 114, 80, 85, -5)]) == (1, 0, 115, 115)                       # nến xác nhận lập cực trị mới


def ref_xn7(b, tb, ts, keys, G, clv, wick, kill, buf, res, usl, tu, tu_wick, tu_body):
    """Viết lại theo lời của v7._xn7, không cộng dồn trạng thái: với mỗi nến j xét lại cả đoạn nến giữa."""
    out = []
    for q, (i, sd, lv, ext, edge, yeu) in enumerate(keys):
        up = lambda x: x if sd < 0 else -x                                # càng lớn càng xa giá vào
        H, C, X = up(b.h if sd < 0 else b.l), up(b.c), up(tb if sd < 0 else ts)
        duoi = lambda j: (b.c[j] - b.l[j]) if sd < 0 else (b.h[j] - b.c[j])        # râu phía đóng cửa
        rg = b.h[i] - b.l[i]
        if tu and not yeu and rg > 0 and sd * (b.c[i] - b.o[i]) > 0 and sd * b.dl[i] > 0 and abs(b.c[i] - b.o[i]) >= tu_body * rg - 1e-9 \
                and duoi(i) <= tu_wick * rg + 1e-9:
            out.append((q, i, 0, up(up(lv) + buf), up(up(ext) + BUF)))
            continue
        for j in range(i + 1, min(i + G, b.n - 1) + 1):
            if len(set(b.sess[i:j + 1])) > 1:
                break
            mid = slice(i + 1, j)
            if (kill == 1 and (C[mid] > up(ext)).any()) or (kill == 2 and (H[mid] > up(ext)).any()):
                break
            und = bool((H[mid] > up(ext)).any())
            if not conf_ref(b, j, sd, clv) or not C[j] < up(edge) or duoi(j) > wick * (b.h[j] - b.l[j]) + 1e-9:
                continue
            if yeu and not (b.c[j] < b.l[i] if sd < 0 else b.c[j] > b.h[i]):
                continue
            if und and res > 0 and any((b.l[t] <= b.c[j]) if sd < 0 else (b.h[t] >= b.c[j]) for t in range(max(0, j - res), j) if b.sess[t] == b.sess[j]):
                continue
            if und and res < 0 and not (b.c[j] < b.l[i:j].min() if sd < 0 else b.c[j] > b.h[i:j].max()):
                continue
            far = np.nanmax(np.r_[up(lv), X[i + 1:j + 1]])
            if H[j] > up(ext):
                far = max(far, H[j])
            if und and usl:
                far = H[j]
            out.append((q, j, int(und), up(far + buf), up(H[i:j + 1].max() + BUF)))
            break
    return out


def run7(b, tb, ts, hai=True, **kw):
    a = dict(MAC, **kw)
    K = v7.k_trap7(P_of(b, tb, ts), hai)
    f = lambda k, t=np.int64: K[k].values.astype(t)
    R, sl, slw = v7._xn7(b.o, b.h, b.l, b.c, b.dl, b.sess, tb, ts, f('i_key'), f('side'), f('lv', float), f('ext', float), f('edge', float), f('yeu'),
                         a['G'], a['clv'], float(a['wick']), a['kill'], float(a['buf']), a['res'], a['usl'], a['tu'], a['tu_wick'], a['tu_body'])
    keys = [(int(r.i_key), int(r.side), r.lv, r.ext, r.edge, int(r.yeu)) for r in K.itertuples()]
    return keys, [(int(q), int(j), int(u), x, y) for (q, j, u), x, y in zip(R, sl, slw)], a


CFG7 = [dict(), dict(kill=0), dict(kill=2), dict(res=0), dict(res=10), dict(usl=0), dict(tu=0), dict(wick=T3), dict(hai=False),
        dict(wick=T3, res=10, tu=0, hai=False), dict(res=3, G=8, tu_wick=.5, tu_body=.3), dict(G=3, clv=.8, buf=.25, wick=.5, kill=0)]


@pytest.mark.parametrize('kw', CFG7, ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_xn7_doi_chieu(seed, kw):
    b, tb, ts, _ = rnd(seed)
    keys, got, a = run7(b, tb, ts, **kw)
    assert len(got) > 10 and got == ref_xn7(b, tb, ts, keys, **a)


def test_xn7_du_nhanh():
    """Bộ số ngẫu nhiên ở trên đi qua đủ các nhánh mới: tự xác nhận, phía râu ngắn, bị thò râu qua; phía râu ngắn không bao giờ tự xác nhận."""
    tong = np.zeros(4, np.int64)
    for seed in SEEDS:
        keys, got, _ = run7(*rnd(seed)[:3])
        y = np.array([k[5] for k in keys])[[g[0] for g in got]]
        tu = np.array([keys[g[0]][0] == g[1] for g in got])
        assert not (tu & (y == 1)).any()
        tong += [tu.sum(), (~tu).sum(), y.sum(), sum(g[2] for g in got)]
    assert (tong > [30, 200, 30, 20]).all()


@pytest.mark.parametrize('kw', [{}, dict(G=3), dict(kill=2), dict(kill=0), dict(res=0, und_sl=False), dict(buf=.25)], ids=str)
@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c7_cong_tac_cu_ra_dung_ban_5_va_ban_6(seed, kw):
    """wick = 1, res = 10 nến, không tự xác nhận, bỏ phía râu ngắn = bảng ứng viên bóng trap của bản 5; thêm cửa râu 1/3 = của bản 6."""
    b, tb, ts, _ = rnd(seed)
    P = P_of(b, tb, ts)
    cu = dict(dict(res=v5.N_RES, tu=False, hai=False), **kw)
    a5 = v5.trap_c(P, **kw)[['side', 'i_key', 'i_k0', 'i_sig', 'sl', 'und']].rename(columns=dict(i_key='i_ev'))
    cot = ['side', 'i_ev', 'i_k0', 'i_sig', 'sl', 'und']
    pd.testing.assert_frame_equal(v7.trap_c7(P, wick=1.0, **cu)[cot], a5, check_dtype=False)
    pd.testing.assert_frame_equal(v7.trap_c7(P, wick=v6.WICK_CF, **cu), v6.trap_c(P, **kw))
    assert len(a5) > 5 and list(v7.trap_c7(P).columns) == v6.COLS


@pytest.mark.parametrize('seed', SEEDS)
def test_trap_c7_guong_va_cat_cut(seed):
    b, tb, ts, r = rnd(seed)
    A = v7.trap_c7(P_of(b, tb, ts))
    M = v7.trap_c7(P_of(b.mirror(), -ts, -tb))
    k = ['i_ev', 'i_sig', 'side']
    pd.testing.assert_frame_equal(A.sort_values(k, ignore_index=True), M.assign(side=-M.side, sl=-M.sl).sort_values(k, ignore_index=True))
    assert (A.i_ev == A.i_sig).any() and (A.i_ev < A.i_sig).any() and (A.i_k0 == A.i_ev).all() and len(A) > 30
    for n in r.integers(40, b.n, 8):
        cut = v7.trap_c7(P_of(b.cut(int(n)), tb[:n], ts[:n]))
        pd.testing.assert_frame_equal(cut, A[A.i_sig < n].reset_index(drop=True))


# ================================================================ 7. _rtz: retest zone đã phá
LO, HI = 100.0, 110.0                           # zone cao 10 điểm; ra xa = đóng trên 120 hoặc dưới 90
B0 = (86, 87, 84, 85, 0)                        # xa phía dưới
B1 = (99, 104, 96, 103, 0)                      # chạm zone từ dưới
B2 = (104, 126, 104, 125, 0)                    # đóng xa phía trên: zone bị phá lên
B3 = (124, 124, 113, 114, 0)                    # quay xuống, chưa chạm
B4 = (109, 113, 108, 112.5, 5)                  # chạm zone rồi đóng mạnh lên trên zone: nến xác nhận buy
TCH = (112, 113, 108, 109, -3)                  # chạm zone, đóng trong zone, chưa xác nhận
STR = (109, 115, 108.5, 114.5, 5)               # đóng mạnh lên trên zone, đáy 108,5 còn chạm zone
FAR = (112, 116, 111.5, 115.5, 5)               # đóng mạnh nhưng không chạm zone
NO = (112, 114, 111, 112, 0)                    # đứng trên zone, không chạm
PHA = [B0, B1, B2, B3]                          # zone bị phá lên rồi giá quay xuống


def rtz(sd, rows, zone=(LO, HI), k0=0, sess=None, G=3, wick=T3, clv=.6, kx=1.0):
    """rows = [(o, h, l, c, delta)] viết cho lệnh BUY (zone bị phá lên, giá quay xuống test); sd = −1 lật gương.
    -> [(nến xác nhận, nến đầu của cửa sổ, stop-loss theo phía buy)]."""
    b = Bars(rows, sess); lo, hi = zone
    if sd < 0:
        b, lo, hi = b.mirror(), -hi, -lo
    den, act, rt = bc7.ghe(b.h, b.l, b.c, np.zeros(b.n, np.int64), 0, b.n - 1, float(lo), float(hi), kx * (hi - lo))
    R, sl = v7._rtz(b.o, b.h, b.l, b.c, b.dl, b.sess, 0, b.n - 1, k0, float(lo), float(hi), den, act, rt, G, clv, wick)
    assert (R[:, 1] == sd).all() and len(R) == len(sl)
    return [(int(j), int(w), sd * float(s)) for (j, _, w), s in zip(R, sl)]


@side
def test_rtz_nen_cham_roi_dong_manh(sd):
    assert rtz(sd, PHA + [B4]) == [(4, 4, 107)]                                             # stop-loss = đáy cửa sổ 108 − 1
    assert rtz(sd, PHA + [TCH, STR]) == [(5, 4, 107)]
    assert rtz(sd, PHA + [(110.5, 112, 104, 106, -3), STR]) == [(5, 4, 103)]                # đáy thấp nhất của cửa sổ là của nến chạm
    assert rtz(sd, PHA + [B4, STR, B4]) == [(4, 4, 107)]                                    # mỗi lần ghé một tín hiệu
    assert rtz(sd, PHA) == [] and rtz(sd, PHA + [TCH]) == []


@side
def test_rtz_phai_la_lan_quay_lai_dau_tien_sau_khi_pha(sd):
    xa = (126, 127, 124, 125, 0)
    assert rtz(sd, [xa, B3, B4]) == []                                                      # tới từ trên, chưa hề bị phá
    assert rtz(sd, [B0, B1, B3, B4]) == []                                                  # chưa ra xa phía trên thì vẫn là lần ghé từ dưới
    ra = (113, 126, 112, 125, 0)                                                            # ra xa phía trên lần nữa rồi quay lại
    assert rtz(sd, PHA + [B4, ra, B3, B4]) == [(4, 4, 107)]                                 # lần ghé thứ hai cùng phía: không tính
    assert rtz(sd, PHA + [TCH, ra, B3, B4]) == []                                           # kể cả khi lần đầu không ra tín hiệu
    assert rtz(sd, [B0, B2, B3, B4]) == [(3, 3, 107)]                                       # nhảy qua cả zone không chạm cũng là phá
    assert rtz(sd, [xa, (89, 91, 80, 85, 0), B2, B3, B4]) == [(4, 4, 107)]                  # nhảy xuống rồi nhảy lên: cú nhảy sau cùng là cú phá


@side
def test_rtz_tung_dieu_kien_cua_nen_xac_nhan(sd):
    f = lambda *rows, **kw: rtz(sd, PHA + list(rows), **kw)
    assert f((105, 110, 104, 109.75, 5), STR) == [(5, 4, 103)]                              # đóng còn trong zone → chờ nến sau
    assert f((106, 110.5, 105, 110, 5)) == [] and f((106, 110.5, 105, 110.25, 5)) == [(4, 4, 104)]      # đóng đúng mép zone chưa là rời zone
    assert f((109, 118, 108, 114, 5)) == [] and f((109, 118, 108, 114, 5), wick=1.0) == [(4, 4, 107)]   # râu trên 40 %
    assert f((109, 117, 108, 114, 5)) == [(4, 4, 107)]                                      # râu đúng 1/3
    assert f((109, 113, 108, 112.5, -5)) == [] and f((113, 113.5, 108, 112.5, 5)) == []     # delta ngược / thân ngược
    assert f((109, 118, 108, 114, 5), wick=1.0, clv=.7) == []                               # đóng ở 60 % biên độ, cần 70 %
    assert f(B4, k0=5) == [] and f(B4, STR, k0=5) == [(5, 4, 107)]                          # zone chưa được biết ở nến 4 → nến đạt đầu tiên từ nến 5


@side
def test_rtz_cua_so_cham_zone(sd):
    """Zone phải được chạm trong G nến trước nến xác nhận (hoặc ở chính nó); cửa sổ không lùi quá nến đầu của lần ghé, không sang phiên khác."""
    f = lambda *rows, **kw: rtz(sd, PHA + list(rows), **kw)
    assert f(TCH, NO, NO, FAR) == [(7, 4, 107)]                                             # chạm cách 3 nến: còn trong cửa sổ
    assert f(TCH, NO, NO, NO, FAR) == []                                                    # cách 4 nến
    assert f(TCH, NO, NO, NO, FAR, G=4) == [(8, 4, 107)] and f(TCH, NO, NO, FAR, G=2) == []
    assert f(TCH, NO, NO, NO, FAR, B4) == [(9, 6, 107)]                                     # nến sau chạm lại rồi đóng mạnh: cửa sổ 6 .. 9
    assert f(TCH, NO, NO, NO, FAR, STR) == [(9, 6, 107.5)]
    assert f(TCH, FAR, sess=[0] * 5 + [1]) == []                                            # nến chạm thuộc phiên trước
    assert f(TCH, STR, sess=[0] * 5 + [1]) == [(5, 5, 107.5)]                               # tự chạm ở phiên mới: cửa sổ chỉ gồm nến cùng phiên
    assert f(B4, zone=(100, 107.75)) == []                                                  # zone thấp hơn: nến đáy 108 không chạm


def rnd_b(seed, n=800):
    """Nến dao động quanh 105 (tự kéo về), đủ rộng để zone 100 – 110 bị phá và được test lại nhiều lần."""
    r = np.random.default_rng(seed)
    x, c = 0.0, np.empty(n)
    for i, e in enumerate(r.integers(-28, 29, n) / 4):
        x = 0.97 * x + e
        c[i] = 105 + np.round(x * 4) / 4
    o = np.r_[105.0, c[:-1]] + r.integers(-1, 2, n) / 4
    h, l = np.maximum(o, c) + r.integers(0, 9, n) / 4, np.minimum(o, c) - r.integers(0, 9, n) / 4
    return Bars(np.c_[o, h, l, c, r.integers(-20, 21, n)], np.cumsum(r.random(n) < 0.02)), np.cumsum(r.random(n) < 0.004), r


def ref_rtz(b, den, act, rt, k0, lo, hi, G, clv, wick):
    """Viết theo lời: tách các lần ghé (đoạn nến liền nhau đang ghé), mỗi lần lấy nến đầu tiên đạt đủ."""
    out, j = [], 0
    while j < b.n:
        if not act[j]:
            j += 1
            continue
        e = j
        while e + 1 < b.n and act[e + 1]:
            e += 1
        for t in range(j, e + 1):
            s = den[t]
            if t < k0 or not rt[t] or not conf_ref(b, t, s, clv):
                continue
            if ((b.h[t] - b.c[t]) if s > 0 else (b.c[t] - b.l[t])) > wick * (b.h[t] - b.l[t]) + 1e-9 or not (b.c[t] > hi if s > 0 else b.c[t] < lo):
                continue
            win = [u for u in range(max(t - G, j), t + 1) if b.sess[u] == b.sess[t]]
            if any(b.h[u] >= lo and b.l[u] <= hi for u in win):
                out.append((t, int(s), win[0], min(b.l[u] for u in win) - BUF if s > 0 else max(b.h[u] for u in win) + BUF))
                break
        j = e + 1
    return out


def run_rtz(b, seg, lo, hi, x, k0=0, G=3, clv=.6, wick=T3):
    den, act, rt = bc7.ghe(b.h, b.l, b.c, seg, 0, b.n - 1, float(lo), float(hi), float(x))
    R, sl = v7._rtz(b.o, b.h, b.l, b.c, b.dl, b.sess, 0, b.n - 1, k0, float(lo), float(hi), den, act, rt, G, clv, wick)
    return [(int(j), int(s), int(w), float(v)) for (j, s, w), v in zip(R, sl)], (den, act, rt)


@pytest.mark.parametrize('kw', [dict(), dict(G=1), dict(G=6, wick=1.0), dict(clv=.8, k0=300)], ids=str)
@pytest.mark.parametrize('zone', [(100, 110, 10), (104, 106, 2), (95, 112, 8.5)], ids=str)
@pytest.mark.parametrize('seed', range(6))
def test_rtz_doi_chieu(seed, zone, kw):
    b, seg, _ = rnd_b(seed)
    lo, hi, x = zone
    got, (den, act, rt) = run_rtz(b, seg, lo, hi, x, **kw)
    a = dict(dict(k0=0, G=3, clv=.6, wick=T3), **kw)
    assert got == ref_rtz(b, den, act, rt, a['k0'], lo, hi, a['G'], a['clv'], a['wick'])


@pytest.mark.parametrize('zone', [(100, 110, 10), (104, 106, 2), (95, 112, 8.5)], ids=str)
def test_rtz_guong_cat_cut_va_du_nhanh(zone):
    lo, hi, x = zone
    tong = np.zeros(3, np.int64)
    for seed in range(6):
        b, seg, r = rnd_b(seed)
        got, (den, act, rt) = run_rtz(b, seg, lo, hi, x)
        m = b.mirror()
        assert [(j, -s, w, -v) for j, s, w, v in run_rtz(m, seg, -hi, -lo, x)[0]] == got
        for n in r.integers(30, b.n, 6):
            assert run_rtz(b.cut(int(n)), seg[:n], lo, hi, x)[0] == [g for g in got if g[0] < n]
        tong += [sum(g[1] > 0 for g in got), sum(g[1] < 0 for g in got), sum(g[0] != g[2] for g in got)]
        for j, s, w, v in got:                                                # bất biến đọc thẳng từ lời
            assert act[j] and rt[j] and den[j] == s and j - 3 <= w <= j and (b.c[j] > hi if s > 0 else b.c[j] < lo)
            assert s * (b.c[j] - v) > 0 and (v == b.l[w:j + 1].min() - BUF if s > 0 else v == b.h[w:j + 1].max() + BUF) or b.sess[w] != b.sess[j]
    assert (tong > 5).all()


# ---------------------------------------------------------------- rtz_c: mọi zone, chọn zone khi trùng nến
def P_rt(rows, sess=None):
    b = Bars(rows, sess)
    return dict(o=b.o, h=b.h, l=b.l, c=b.c, dl=b.dl, sess=b.sess), np.zeros(b.n, np.int64)


def test_rtz_c_chon_zone_va_cot():
    P, seg = P_rt(PHA + [B4])
    f = lambda rows, **kw: v7.rtz_c(P, zone_tab(rows), seg, lb=50, **kw)
    R = f([(100, 110, 0, 99)])
    assert list(R.columns) == ['i_sig', 'side', 'sl', 'i_k0', 'zone'] and R.values.tolist() == [[4, 1, 107, 4, 0]]
    assert f([(100, 110, 0, 99), (105, 110, 0, 99)]).zone.tolist() == [1]                   # mép cùng cách giá đóng 2,5 điểm → zone hẹp hơn
    assert f([(100, 110, 0, 99), (100, 111, 0, 99)]).zone.tolist() == [1]                   # mép gần giá đóng hơn (1,5 so với 2,5) dù zone rộng hơn
    assert f([(100, 111, 0, 99), (100, 110, 0, 99)]).zone.tolist() == [0]
    assert len(f([(100, 110, 5, 99)])) == 0 and len(f([(100, 110, 0, 3)])) == 0             # zone chưa được biết / đã hết hạn ở nến 4
    assert f([(100, 110, 4, 4)]).i_sig.tolist() == [4]                                      # biết đúng lúc đó: trạng thái ghé đã có nhờ chạy lùi LB nến
    assert len(f([(100, 110, 4, 4)], kx=3.0)) == 0                                          # KX = 3: nến đóng 125 chưa là ra xa → chưa bị phá
    E = v7.rtz_c(P, zone_tab([]), seg)
    assert len(E) == 0 and list(E.columns) == list(R.columns)
    Z = zone_tab([(100, 110, 0, 99), (100, 111, 0, 99)]); Z.index = [17, 42]                # cột zone = nhãn dòng của bảng zone
    assert v7.rtz_c(P, Z, seg, lb=50).zone.tolist() == [42]


def test_rtz_c_hai_phia_va_thu_tu():
    """Hai zone ra tín hiệu ở hai nến khác nhau và một zone ra tín hiệu sell: bảng sắp theo (i_sig, side), không gộp khác phía."""
    len_ = PHA + [B4]                                                                       # buy ở nến 4 (zone 100 – 110)
    m = Bars(PHA + [TCH, STR]).mirror()                                                     # sell ở nến 5 của đoạn lật gương, zone −110 .. −100
    rows = len_ + [(float(o) + 300, float(h) + 300, float(l) + 300, float(c) + 300, float(d)) for o, h, l, c, d in zip(m.o, m.h, m.l, m.c, m.dl)]
    P, seg = P_rt(rows, sess=[0] * 5 + [1] * 6)
    seg[5:] = 1
    R = v7.rtz_c(P, zone_tab([(190, 200, 0, 99), (100, 110, 0, 99)]), seg, lb=50)
    assert R[['i_sig', 'side', 'sl', 'i_k0', 'zone']].values.tolist() == [[4, 1, 107, 4, 1], [10, -1, 193, 9, 0]]


# ---------------------------------------------------------------- them_rtz: ghép vào bảng tín hiệu
@pytest.fixture
def s7(monkeypatch):
    """Bảng tín hiệu giả của v6.signals6: một lệnh bóng trap buy ở nến 70 (đóng 100, stop-loss 90); mọi nến khác đóng 99."""
    monkeypatch.setattr(v5.trap.feat, 'load', lambda D: None)
    monkeypatch.setattr(v5.trap.feat, 'signed', lambda F_, j, sd: pd.DataFrame({k: np.full(len(j), 7.) for k in ('tr_15', 'tr_60', 'tr_240', 'mod_ny')}))
    n = 80
    o, h, l, c = np.full(n, 99.), np.full(n, 150.), np.full(n, 50.), np.full(n, 99.)
    o[70], h[70], l[70], c[70] = 92., 101., 90., 100.
    z = np.zeros(n)
    P = dict(o=o, h=h, l=l, c=c, bb=z, bs=z, zB=z > 0, zS=z > 0, ar20=np.full(n, 20.))
    S = v6.signals6(None, P, np.ones(n, bool), ev('TRAPB', 68, 90., i_sig=70), di_kem=False)
    S['tu_xn'] = False
    R = lambda *rows: pd.DataFrame(list(rows), columns=['i_sig', 'side', 'sl', 'i_k0', 'zone']).astype(dict(i_sig=np.int64, side=np.int64, sl=float, i_k0=np.int64, zone=np.int64))
    return types.SimpleNamespace(P=P, S=S, R=R, run=lambda *rows, **kw: v7.them_rtz(None, P, S, R(*rows), **kw))


def test_them_rtz_trung_lenh_san_co_chi_bat_co(s7):
    X = s7.run((70, 1, 80., 68, 3))
    assert len(X) == 1 and X.is_rtz.tolist() == [True] and X.rtz_zone.tolist() == [3] and X.ten.tolist() == ['Bóng trap + Retest zone đã phá']
    pd.testing.assert_frame_equal(X.drop(columns=['is_rtz', 'rtz_zone', 'ten']), s7.S.drop(columns='ten'))          # stop-loss, cụm nến, bằng chứng cũ giữ nguyên
    Y = s7.run()
    assert Y.is_rtz.tolist() == [False] and Y.rtz_zone.tolist() == [-1] and Y.ten.tolist() == ['Bóng trap']
    Y = s7.run((70, -1, 110., 68, 3))
    assert Y.is_rtz.tolist() == [True, False] and Y.rtz_zone.tolist() == [3, -1]                    # khác phía là lệnh khác


def test_them_rtz_dong_moi(s7):
    X = s7.run((60, 1, 89., 58, 3), (75, -1, 105.5, 75, 4))
    assert X.i_sig.tolist() == [60, 70, 75] and X.side.tolist() == [1, 1, -1] and X.is_rtz.tolist() == [True, False, True]
    assert list(X.columns) == list(s7.S.columns) + ['is_rtz', 'rtz_zone'] and (X.dtypes[s7.S.columns] == s7.S.dtypes).all() and X.rtz_zone.tolist() == [3, -1, 4]
    a = X.iloc[0]
    assert (a.sl, a.s0, a.slw, a.sl_src, a.i_k0, a.i_k1, a.ar20, a.ten) == (89, 10, 89, 'r', 58, 60, 20, v7.TEN_RT)
    assert (a.kinds, a.nf, a.und, a.gap, a.n_dot, a.d_type, a.tr_15, a.mod_ny) == (0, 0, 0, 0, 0, 0, 7, 7)
    assert all(a[k] == -1 for k in X.columns if k.startswith(('k_', 'k0_')) or k in ('d_ref', 'z_ref'))
    assert not any(a[k] for k in ('is_trap', 'is_exh', 'is_abs', 'is_stk', 'is_div1', 'is_div2', 'tu_xn')) and np.isnan(a.d_px) and np.isnan(a.zlo)
    assert X.iloc[2].s0 == 6.5 and X.iloc[2].sl_src == 'r' and not v5.has(X, 'TRAPB')[[0, 2]].any()
    assert bool(a.w_body) is False and bool(X.iloc[1].win) is True                          # cột của v2.conds tính lại cho dòng mới


def test_them_rtz_cua_stop_loss(s7):
    n = lambda sl, sd=1, **kw: len(s7.run((60, sd, sl, 58, 3), **kw)) - 1
    assert n(89.) == 1 and n(99.) == 0 and n(101.) == 0 and n(109., -1) == 1 and n(98., -1) == 0          # stop-loss phải đúng phía
    assert n(69.25) == 1 and n(69.) == 0 and n(69., cap=0) == 1 and n(69., cap=40) == 1                   # dưới 30 điểm (cap)
    s7.P['ar20'][:] = 8.
    assert n(75.) == 1 and n(74.75) == 0 and n(74.75, s_max=0) == 1 and n(74.75, s_max=4) == 1            # ≤ 3 lần biên độ trung bình 20 nến


def test_mac_dinh():
    assert (v7.CV_BACK, v7.TU_WICK, v7.TU_BODY, v7.RES_TU_TRAP, v7.G_TRAP, v7.G_RT, v7.S_CAP, v7.S_MAX) == (3, 1 / 3, .5, -1, 5, 3, 30, 3)
    d = dict(zip(v7.trap_c7.__code__.co_varnames[1:], v7.trap_c7.__defaults__))
    assert d == dict(wick=1.0, G=5, clv=.6, kill=1, buf=1.0, res=-1, und_sl=True, tu=True, hai=True, tu_wick=1 / 3, tu_body=.5)
    assert v7.rtz_c.__defaults__ == (3, .6, 1 / 3, 1.0, 2880) and v7.prep.__defaults__ == (True,) and v6.CV_BACK == 1
    assert v7.trades7 is v6.trades6 and v7.TEN_RT == 'Retest zone đã phá'


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); m = data.split_mask(D, 'DEV'); N = bc.Nguon(D)
    P6, P7 = v6.prep(D), v7.prep(D)
    base = v6.base6(D, P6)
    S, T = v7.bang_review(D, P7, m, N)
    return types.SimpleNamespace(D=D, m=m, N=N, P6=P6, P7=P7, base=base, S=S, T=T.reset_index(drop=True))


def _cat(R, k):
    """Dữ liệu, P của bản 7 và bảng zone cắt tại nến k (chỉ còn nến < k và zone đã biết trước k)."""
    d = _cut(R.D, k); d.tpp = R.D.tpp
    P = v7.prep(d)
    e = P['dot_ptr'][k]
    P = {q: (x[:k + 1] if q == 'dot_ptr' else x[:e] if q in ('dot_p', 'dot_side') else x[:k]) if isinstance(x, np.ndarray) else x for q, x in P.items()}
    Z = R.N.Z[R.N.Z.i_known < k]
    return d, P, bc.Nguon(d, Z=Z.assign(i_exp=Z.i_exp.clip(upper=k - 1)), cache=False)


@need_cache
def test_that_cong_tac_cu_ra_dung_ban_6(real):
    """Tắt cả bảy thay đổi bằng công tắc → đúng bảng tín hiệu của v6.signals6, mọi cột."""
    a = v7.signals7(real.D, real.P6, real.m, base=real.base, cv_back=1, trap_kw=r27.CU, rtz=False)
    b = v6.signals6(real.D, real.P6, real.m, base=real.base)
    pd.testing.assert_frame_equal(a.drop(columns=['tu_xn', 'is_rtz', 'rtz_zone']), b)
    assert len(b) > 3000 and not a.tu_xn.any() and not a.is_rtz.any() and (a.rtz_zone == -1).all()
    for k in ('tbx', 'tsx'):                                                 # P của bản 7 giữ mức bóng trap bản 6 ở tbx6 / tsx6
        np.testing.assert_array_equal(real.P7[k + '6'], real.P6[k])
    P = v7.prep(real.D, rong=False)
    np.testing.assert_array_equal(P['tbx'], real.P6['tbx']); np.testing.assert_array_equal(P['tsx'], real.P6['tsx'])


@need_cache
def test_that_bong_rong_bao_ham_bong_ban_5(real):
    P, m = real.P7, real.m
    for k, sg in (('tbx', 1), ('tsx', -1)):
        cu, moi = np.isfinite(P[k + '6']), np.isfinite(P[k])
        assert (moi >= cu).all() and (sg * (P[k] - P[k + '6']) >= 0)[cu].all()
        assert 1.2 < moi[m].sum() / cu[m].sum() < 1.6
    top, bot = np.maximum(P['o'], P['c']), np.minimum(P['o'], P['c'])
    with np.errstate(invalid='ignore'):                                      # mức của bóng không ra ngoài râu của chính nến đó
        assert ((P['tbx'] >= top) & (P['tbx'] <= P['h']))[np.isfinite(P['tbx'])].all() and ((P['tsx'] <= bot) & (P['tsx'] >= P['l']))[np.isfinite(P['tsx'])].all()
        them_b, them_s = np.isfinite(P['tbx']) & np.isnan(P['tbx6']), np.isfinite(P['tsx']) & np.isnan(P['tsx6'])
        assert (P['tbx'] > top)[them_b].all() and (P['tsx'] < bot)[them_s].all()            # bóng có thêm: nến phải có râu phía đó


@need_cache
def test_that_tam_lenh_bo_lo(real):
    """Tám lệnh người học chỉ ra là bỏ lỡ ở vòng 4 đều có trong bảng của bản 7: đúng nến xác nhận, đúng phía, đúng bối cảnh, đúng loại bằng chứng."""
    D, T, P = real.D, real.T, real.P7
    g = {}
    for s, sd, nhom, _ in r27.BO_LO:
        x = T[(T.i_sig == r27.nen(D, s)) & (T.side == sd)]
        assert len(x) == 1 and x.nhom.iloc[0] == nhom, s
        g[s[5:]] = x.iloc[0]
    n = lambda s: r27.nen(D, '2026-' + s)
    a = g['06-18 14:06']                                                     # lệnh 1: nến xác nhận râu 38 % (thay đổi 2)
    assert a.is_trap and a.kem_div and a.k_TRAPB == n('06-18 14:05') and not a.tu_xn
    j = a.i_sig
    assert T3 < (P['c'][j] - P['l'][j]) / (P['h'][j] - P['l'][j]) < .4
    a = g['07-02 06:00']                                                     # phân kỳ hai đỉnh 05:36 – 05:58 (thay đổi 6)
    assert a.is_div1 and not a.kem_div and (a.d_ref, a.k_DIV) == (n('07-02 05:36'), n('07-02 05:58')) and not a.is_trap
    for s in ('07-02 07:46', '07-02 19:02'):                                 # retest zone đã phá (thay đổi 7): không cần bóng trap
        a = g[s]
        assert a.is_rtz and a.sl_src == 'r' and a.ten == v7.TEN_RT and a.zv_rt and a.zv_dc and a.zv_den == 1 and a.zv_cham and a.zv_vt == 'truoc'
        assert 0 < a.i_sig - a.i_k0 <= v7.G_RT and not a.is_trap and a.nf == 0
    assert g['07-02 07:46'].i_k0 <= n('07-02 07:44') and g['07-02 07:46'].zv_id == g['07-02 19:02'].zv_id      # cửa sổ gồm nến 07:44; cùng một zone
    a = g['07-02 09:16']                                                     # bóng trap rộng (thay đổi 1): nến 09:15 không có bóng trap theo luật bản 5
    assert a.is_trap and a.k_TRAPB == n('07-02 09:15') and np.isnan(P['tbx6'][a.k_TRAPB]) and np.isfinite(P['tbx'][a.k_TRAPB]) and a.und == 0
    a = g['07-02 11:50']                                                     # nến xác nhận râu 35 % (thay đổi 2)
    assert a.is_trap and a.k_TRAPB == n('07-02 11:49') and a.zv_vt == 'qua' and not a.zv_cham       # giá đã xuyên xuống dưới zone, "vẫn được tính là ở zone"
    j = a.i_sig
    assert T3 < (P['h'][j] - P['c'][j]) / (P['h'][j] - P['l'][j]) < .4
    a = g['07-02 12:01']                                                     # nến trap tự xác nhận (thay đổi 4)
    assert a.is_trap and a.tu_xn and a.k_TRAPB == a.i_sig and a.gap == 0 and a.zv_vt == 'trong' and a.zv_id == g['07-02 11:50'].zv_id
    a = g['07-02 16:00']                                                     # 15:58 hai râu đều có bóng, râu trên ngắn hơn; 15:59 thò râu qua (thay đổi 1, 3, 5)
    k = n('07-02 15:58')
    assert a.is_trap and a.k_TRAPB == k and a.und == 1 and np.isfinite(P['tbx'][k]) and np.isfinite(P['tsx'][k]) and P['uw'][k] < P['lw'][k]
    assert np.isnan(P['tbx6'][k]) and P['h'][k + 1] > P['h'][k] and P['c'][k + 2] < P['l'][k:k + 2].min()
    assert P['c'][k + 2] > P['l'][k - 8:k + 2].min()                         # … nhưng chưa dưới đáy 10 nến: luật của bản 5 không cho vào
    assert all(g[s].zv_id >= 0 and g[s].zv_dc for s in g if s != '06-18 14:06')


@need_cache
def test_that_khong_co_lenh_bo_lo_nao_khi_tat_cong_tac(real):
    """Mỗi lệnh bỏ lỡ cần đúng thay đổi đã ghi ở đầu v7.py: tắt thay đổi đó thì lệnh mất (đo lại bằng r27_ban7.py mục 4)."""
    D, m, N = real.D, real.m, real.N
    co = lambda S: {s[5:] for s, sd, *_ in r27.BO_LO if ((S.i_sig == r27.nen(D, s)) & (S.side == sd)).any()}
    du = {s[5:] for s, *_ in r27.BO_LO}
    assert co(real.S) == du
    run = lambda P=real.P7, cv=v7.CV_BACK, rtz=True, **kw: v7.signals7(D, P, m, base=real.base, cv_back=cv, trap_kw=kw, rtz=rtz, Z=N.Z)
    assert du - co(run(real.P6)) == {'07-02 09:16', '07-02 16:00'}
    assert du - co(run(wick=v6.WICK_CF)) == {'06-18 14:06', '07-02 11:50'}
    assert du - co(run(res=v5.N_RES)) == {'07-02 16:00'} and du - co(run(hai=False)) == {'07-02 16:00'}
    assert du - co(run(tu=False)) == {'07-02 12:01'} and du - co(run(cv=1)) == {'07-02 06:00'}
    assert du - co(run(rtz=False)) == {'07-02 07:46', '07-02 19:02'}


@need_cache
@pytest.mark.parametrize('cb, moi', [(1, False), (2, True), (3, True), (5, True)])
def test_that_ca_kiem_phan_ky(real, cb, moi):
    """CVD của đỉnh lấy từ 2 – 5 nến trước đỉnh: mười ca kiểm cũ của SPEC-BAN6 mục 3.5 vẫn đúng và ca mới (sell 06:00 ngày 02/07) đúng; 1 nến thì
    ca mới sai."""
    assert r27.kiem_phan_ky(real.D, real.P7, cb) == (10, 10, moi) and len(r27.PK_CU) == 10


@need_cache
def test_that_bat_bien(real):
    S, P = real.S, real.P7
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    j, sd = S.i_sig.values, S.side.values
    assert len(S) > 4000 and real.m[j].all() and not S.duplicated(['i_sig', 'side']).any() and (np.diff(j) >= 0).all()
    assert (sd * (c[j] - o[j]) > 0).all() and (sd * P['dl'][j] > 0).all()                  # mọi nến xác nhận: thân + delta thuận lệnh
    assert (S.s0 > 0).all() and (S.s0 < 30).all() and (S.s0 <= 3 * S.ar20).all()
    rg, tail = (h - l)[j], np.where(sd > 0, h[j] - c[j], c[j] - l[j])
    tr, tu, moi = S.is_trap.values, S.tu_xn.values, S.sl_src.values == 'r'
    assert (tail <= .4 * rg + 1e-9).all() and (tail <= rg / 3 + 1e-9)[~tr].all() and (tail > rg / 3 + 1e-9)[tr].sum() > 50
    # nến trap tự xác nhận
    assert 100 < tu.sum() < tr.sum() and (S.k_TRAPB.values[tu] == j[tu]).all() and (S.gap.values[tu] == 0).all() and not (tu & ~tr).any()
    assert (np.abs(c - o)[j] >= .5 * rg - 1e-9)[tu].all() and (tail <= rg / 3 + 1e-9)[tu].all()
    assert (S.und.values[tu & (S.k0_TRAPB.values == S.k_TRAPB.values)] == 0).all()         # und = 1 chỉ có thể tới từ một nến trap khác, sớm hơn
    assert S.gap[tr & ~tu].between(1, 5).all() and S.win.values[tr].all()
    lv = np.where(sd > 0, P['tsx'][S.k_TRAPB.values], P['tbx'][S.k_TRAPB.values])
    assert np.isfinite(lv[tr]).all()                                                       # nến trap có bóng trap (rộng) đúng phía
    # bị thò râu qua: nến xác nhận đóng vượt mọi nến từ nến trap gần nhất
    u = np.flatnonzero(tr & (S.und.values == 1) & (S.k_TRAPB.values == S.k0_TRAPB.values))
    assert len(u) > 50
    for q in u:
        k = S.k_TRAPB.values[q]
        assert c[j[q]] > h[k:j[q]].max() if sd[q] > 0 else c[j[q]] < l[k:j[q]].min()
    # dòng chỉ có retest zone đã phá
    assert 150 < moi.sum() < 400 and S.is_rtz.values[moi].all() and (S.ten.values[moi] == v7.TEN_RT).all() and (S.kinds.values[moi] == 0).all()
    assert (S.nf.values[moi] == 0).all() and (S.k_TRAPB.values[moi] == -1).all() and ((j - S.i_k0.values)[moi] <= v7.G_RT).all() and (S.i_k1.values[moi] == j[moi]).all()
    np.testing.assert_array_equal(S.sl.values[moi], S.slw.values[moi])
    for q in np.flatnonzero(moi)[:60]:
        a = S.i_k0.values[q]
        assert S.sl.values[q] == (l[a:j[q] + 1].min() - BUF if sd[q] > 0 else h[a:j[q] + 1].max() + BUF)
    k = S.is_rtz.values & ~moi                                                             # trùng lệnh sẵn có: chỉ nối tên
    assert k.sum() > 10 and all(t.endswith(' + ' + v7.TEN_RT) for t in S.ten.values[k]) and not any(v7.TEN_RT in t for t in S.ten.values[~S.is_rtz.values])
    assert (S.nhom.values[moi] == 'zone').mean() > .95 and S.zv_rt.values[moi].mean() > .95
    Z = real.N.Z                                                                           # zone đã bị phá: còn hạn, đã được biết, giá đóng đã rời zone về phía lệnh
    z = Z.loc[S.rtz_zone.values[S.is_rtz.values]]
    jj, ss = j[S.is_rtz.values], sd[S.is_rtz.values]
    assert (S.rtz_zone.values[~S.is_rtz.values] == -1).all() and (z.i_known.values <= jj).all() and (z.i_exp.values >= jj).all()
    assert np.where(ss > 0, c[jj] > z.hi.values, c[jj] < z.lo.values).all() and (S.rtz_zone.values[moi] == S.zv_id.values[moi]).mean() > .9
    assert ((S.nf >= 1) | S.is_stk | moi).all()


@need_cache
def test_that_bang_review(real):
    """S = signals7 + bối cảnh; T sắp theo i_sig, không có lệnh giờ cấm; ban7 = các dòng được vào; tắt retest thì mất đúng các dòng 'r'."""
    D, P, m, N, S, T = real.D, real.P7, real.m, real.N, real.S, real.T
    S0 = v7.signals7(D, P, m, base=real.base, Z=N.Z)
    pd.testing.assert_frame_equal(S[S0.columns], S0)
    assert (np.diff(T.i_sig) >= 0).all() and (T.moc_cam == '').all() and 0 <= (S.moc_cam == '').sum() - len(T) < 60 and set(S.nhom) == set(bc7.NHOM7)
    x = S.set_index(['i_sig', 'side']).loc[list(zip(T.i_sig, T.side))]
    for k in ('nhom', 'zv_id', 'zv_vt', 'ten', 'is_rtz', 'tu_xn', 'nhom6'):
        assert (x[k].values == T[k].values).all()
    y = v7.ban7(D, P, m, N, base=real.base)
    pd.testing.assert_frame_equal(y, S[S.nhom.isin(bc7.VAO7) & (S.moc_cam == '')].drop(columns='moc_cam').reset_index(drop=True))
    assert set(y.nhom) == set(bc7.VAO7) and len(y) > 2000
    S1 = v7.signals7(D, P, m, base=real.base, rtz=False)
    cot = ['is_rtz', 'rtz_zone', 'ten']
    pd.testing.assert_frame_equal(S1.drop(columns=cot), S0[S0.sl_src != 'r'].drop(columns=cot).reset_index(drop=True))
    assert not S1.is_rtz.any() and (S1.rtz_zone == -1).all()


@need_cache
def test_that_khong_nhin_tuong_lai(real):
    """Cắt dữ liệu NGAY SAU nến xác nhận của bốn lệnh (tự xác nhận, retest zone, bóng trap rộng, bị thò râu qua) và tại một điểm ngẫu nhiên: mọi
    tín hiệu trước đó y hệt, kể cả các cột bối cảnh của bc7."""
    S, P = real.S, real.P7
    r = np.random.default_rng(7)
    full = S.drop(columns='moc_cam')
    pool = (S.i_sig.values > 20000) & (S.i_sig.values < _dev_end(real.D) - 10)
    rong = S.is_trap.values & np.isnan(np.where(S.side.values > 0, P['tsx6'][S.k_TRAPB.values], P['tbx6'][S.k_TRAPB.values]))
    ks = [int(r.choice(S.i_sig.values[pool & f])) + 1 for f in (S.tu_xn.values, S.sl_src.values == 'r', rong, S.is_trap.values & (S.und.values == 1))]
    for k in ks + [int(r.integers(20000, _dev_end(real.D) - 10))]:
        d, Pk, M = _cat(real, k)
        want = full[full.i_sig < k].reset_index(drop=True)
        got = v7.boi_canh(d, Pk, v7.signals7(d, Pk, real.m[:k], Z=M.Z), M)
        assert len(want) > 500
        pd.testing.assert_frame_equal(got, want, check_dtype=False)
