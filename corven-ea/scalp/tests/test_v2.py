# -*- coding: utf-8 -*-
"""Test v2.py: lõi nến xác nhận + stop-loss qua râu (ca dựng tay, bản viết độc lập, lật gương, cắt cụt), các bộ tìm nến setup
(phân kỳ CVD, Fail Break theo giá đóng cửa, đỉnh 20 nến), phép gộp, hai phép lọc chung, và dữ liệu thật của giai đoạn học
(10 nến người học chỉ ra ngày 18/06; dựng lại từ dữ liệu cắt cụt phải ra đúng các lệnh cũ). Không test nào chấm lệnh."""
import types

import numpy as np
import pandas as pd
import pytest

import trap
import v2
from trap import BUF, feat
import trig
from test_trap import Bars, random_bars, side, need_cache, conf_ref, _cut, _dev_end, SEEDS

KEY = (100, 110, 99, 101, 5)                # nến setup (phía sell): đỉnh 110, thân 100–101
MID = (101, 105, 100, 101, 0)               # nến giữa: không vượt râu, không phải nến xác nhận
CF = (101, 102, 94, 95, -5)                 # nến xác nhận sell: thân giảm, delta âm, đóng sát đáy, dưới thân nến setup


def run_xn(b, keys, clv=0.6, **kw):
    """keys = [(nến setup, phía, cực trị, mép phải đóng vượt, số nến chờ, tự do)] -> [(vị trí nến setup, nến xác nhận, stop-loss)]
    kw = công tắc đo của các vòng review (kill, need_delta, need_edge, j0); bỏ trống = luật đang dùng."""
    f = lambda k, t: np.array([x[k] for x in keys], t)
    R, sl = v2._xn(b.o, b.h, b.l, b.c, b.dl, b.sess, f(0, np.int64), f(1, np.int64), f(2, float), f(3, float), f(4, np.int64), f(5, np.bool_), clv, **kw)
    return [(int(q), int(j), float(s)) for (q, j), s in zip(R, sl)]


def play(sd, rows, keys, sess=None, **kw):
    """Ca viết theo phía SELL; sd = +1 lật gương thành buy. keys = [(nến, cực trị, mép, số nến chờ, tự do)] -> [(nến setup, nến xn, sl phía sell)]"""
    b = Bars(rows, sess)
    b = b if sd < 0 else b.mirror()
    R = run_xn(b, [(i, sd, -sd * e, -sd * g, n, fr) for i, e, g, n, fr in keys], **kw)
    return [(keys[q][0], j, -sd * s) for q, j, s in R]


K0 = (0, 110, 100, 3, False)


@side
@pytest.mark.parametrize('gap', [1, 2, 3])
def test_xn_trong_so_nen_cho(sd, gap):
    assert play(sd, [KEY] + [MID] * (gap - 1) + [CF], [K0]) == [(0, gap, 110 + BUF)]


@side
def test_xn_ngoai_so_nen_cho(sd):
    assert play(sd, [KEY] + [MID] * 3 + [CF], [K0]) == []
    assert play(sd, [KEY] + [MID] * 3 + [CF], [(0, 110, 100, 4, False)]) == [(0, 4, 110 + BUF)]


@side
def test_xn_nen_setup_khong_tu_xac_nhan(sd):
    """Điều bắt buộc 1: phải CHỜ một nến xác nhận đến sau nến setup, kể cả khi chính nến setup đã đóng mạnh thuận lệnh."""
    tu = (108, 110, 94, 95, -5)
    assert play(sd, [tu], [(0, 110, 108, 3, False)]) == []
    assert play(sd, [tu, (95, 96, 89, 90, -5)], [(0, 110, 108, 3, False)]) == [(0, 1, 110 + BUF)]


@side
def test_xn_nen_giua_vuot_rau(sd):
    f = lambda hi: [KEY, (101, hi, 100, 101, 0), CF]
    assert play(sd, f(110.25), [K0]) == []                              # vượt râu nến setup: setup huỷ
    assert play(sd, f(110), [K0]) == [(0, 2, 110 + BUF)]                # bằng râu thì chưa vượt
    assert play(sd, f(112), [(0, 110, 100, 3, True)]) == [(0, 2, 112 + BUF)]   # setup "tự do" (Fail Break): stop-loss dời theo cực trị mới


@side
def test_xn_nen_xac_nhan_lap_cuc_tri_xa_hon(sd):
    """Điều bắt buộc 2: stop-loss qua râu xa nhất của cụm — ở đây là râu của chính nến xác nhận."""
    assert play(sd, [KEY, (101, 113, 94, 95, -5)], [K0]) == [(0, 1, 113 + BUF)]


@side
def test_xn_phai_dong_vuot_mep(sd):
    assert play(sd, [KEY, CF], [(0, 110, 95, 3, False)]) == []          # đóng đúng mép: chưa vượt
    assert play(sd, [KEY, CF], [(0, 110, 95.25, 3, False)]) == [(0, 1, 110 + BUF)]
    yeu = (101, 102, 100, 100.5, -5)                                    # chưa vượt thân nến setup; nến sau vẫn dùng được
    assert play(sd, [KEY, yeu, CF], [K0]) == [(0, 2, 110 + BUF)]


@side
def test_xn_chi_nen_xac_nhan_dau_tien(sd):
    assert play(sd, [KEY, CF, (95, 96, 89, 90, -5)], [K0]) == [(0, 1, 110 + BUF)]


@side
def test_xn_nen_khong_du_dieu_kien_thi_cho_tiep(sd):
    sai_delta = (101, 102, 94, 95, 5)
    dong_yeu = (101, 102, 94, 99, -5)
    assert play(sd, [KEY, sai_delta, CF], [K0]) == [(0, 2, 110 + BUF)]
    assert play(sd, [KEY, dong_yeu, CF], [K0]) == [(0, 2, 110 + BUF)]
    assert play(sd, [KEY, dong_yeu, CF], [K0], clv=0.3) == [(0, 1, 110 + BUF)]


@side
def test_xn_doi_phien(sd):
    assert play(sd, [KEY, CF], [K0], sess=[0, 1]) == []
    assert play(sd, [KEY, MID, CF], [K0], sess=[0, 0, 1]) == []


@side
def test_xn_cuc_tri_setup_xa_hon_rau_nen_m1(sd):
    """Nến setup khung lớn: cực trị của nó (115) nằm ở một nến M1 trước nến khoá; stop-loss vẫn phải qua 115."""
    assert play(sd, [KEY, CF], [(0, 115, 100, 3, False)]) == [(0, 1, 115 + BUF)]
    assert play(sd, [KEY, (101, 114, 100, 101, 0), CF], [(0, 115, 100, 3, False)]) == [(0, 2, 115 + BUF)]


def test_xn_sai_phia():
    b = Bars([KEY, CF])
    assert run_xn(b, [(0, 1, 99, 101, 3, False)]) == []                 # nến xác nhận sell không xác nhận cho lệnh buy


def test_xn_cuoi_du_lieu():
    b = Bars([KEY])
    assert run_xn(b, [(0, -1, 110, 100, 3, False)]) == []


def ref_xn(b, keys, clv=0.6):
    """Viết lại theo docstring của v2.py, không nhìn lõi numba."""
    out = []
    for q, (i, sd, ext, edge, n, fr) in enumerate(keys):
        far = ext
        for j in range(i + 1, min(i + n, b.n - 1) + 1):
            if b.sess[j] != b.sess[i]:
                break
            w = b.l[j] if sd > 0 else b.h[j]
            if conf_ref(b, j, sd, clv) and sd * (b.c[j] - edge) > 0:
                out.append((q, j, (min(far, w) if sd > 0 else max(far, w)) - sd * BUF))
                break
            if sd * (far - w) > 0:
                if not fr:
                    break
                far = w
    return out


def random_keys(b, r, n=160):
    i = np.sort(r.integers(0, b.n, n))
    sd = r.choice(np.array([-1, 1]), n)
    ext = np.where(sd > 0, b.l[i], b.h[i]) - sd * r.integers(0, 5, n) / 4
    edge = np.where(sd > 0, np.maximum(b.o[i], b.c[i]), np.minimum(b.o[i], b.c[i])) + r.integers(-3, 4, n) / 4
    return [(int(a), int(s), float(e), float(g), int(w), bool(f)) for a, s, e, g, w, f in zip(i, sd, ext, edge, r.integers(1, 8, n), r.random(n) < 0.3)]


@pytest.mark.parametrize('clv', [0.6, 0.3])
@pytest.mark.parametrize('seed', SEEDS)
def test_xn_doi_chieu(seed, clv):
    b, r = random_bars(seed)
    keys = random_keys(b, r)
    R = run_xn(b, keys, clv)
    assert len(R) > 10
    assert R == ref_xn(b, keys, clv)


@pytest.mark.parametrize('seed', SEEDS)
def test_xn_guong(seed):
    b, r = random_bars(seed)
    keys = random_keys(b, r)
    mk = [(i, -sd, -e, -g, n, f) for i, sd, e, g, n, f in keys]
    assert run_xn(b.mirror(), mk) == [(q, j, -s) for q, j, s in run_xn(b, keys)]


@pytest.mark.parametrize('seed', SEEDS)
def test_xn_khong_nhin_tuong_lai(seed):
    b, r = random_bars(seed)
    keys = random_keys(b, r)
    full = run_xn(b, keys)
    for k in r.integers(2, b.n, 12):
        sub = [x for x in keys if x[0] < k]
        assert run_xn(b.cut(k), sub) == [x for x in full if x[1] < k]


# ================================================================ nến setup: phân kỳ CVD
def piv_ref(h, s0, s1, L, R):
    m = len(h)
    return np.array([p - L >= s0[p] and p + R <= s1[p] and h[p] > h[p - L:p].max() and h[p] >= h[p + 1:p + R + 1].max() for p in range(m)])


def div_ref(h, cvd, s0, s1, L=10, R=2):
    piv = piv_ref(h, s0, s1, L, R)
    out = []
    for p in range(len(h)):
        if p - L < s0[p] or not h[p] > h[p - L:p].max():
            continue
        prev = [a for a in range(s0[p], p - R) if piv[a]]             # pivot đã thành hình khi nến p đóng: a + R ≤ p − 1
        if prev and p - prev[-1] <= 60 and h[p] > h[prev[-1]] and cvd[p] < cvd[prev[-1]]:
            out.append((prev[-1], p))
    return out


def frame_arrays(seed, n=600):
    r = np.random.default_rng(seed)
    h = (np.cumsum(r.integers(-6, 7, n)) + r.integers(0, 5, n)).astype(np.int64) + 4000
    cvd = np.cumsum(r.integers(-30, 31, n)).astype(np.int64)
    ss = np.cumsum(r.random(n) < 0.01)
    st = np.flatnonzero(np.r_[True, ss[1:] != ss[:-1]]); en = np.r_[st[1:] - 1, n - 1]; g = np.cumsum(np.r_[True, ss[1:] != ss[:-1]]) - 1
    return h, cvd, st[g], en[g], r


def test_div_ca_dung_tay():
    """Pivot đỉnh ở nến 12 (110). Nến 20 lập đỉnh 111 với CVD thấp hơn ⇒ phân kỳ; CVD không thấp hơn ⇒ không."""
    h = np.array([100] * 12 + [110, 105, 104] + [103] * 5 + [111, 100], np.int64)
    s0, s1 = np.zeros(len(h), np.int64), np.full(len(h), len(h) - 1)
    piv = trig._pivots(h, s0, s1, 10, 2)
    assert np.flatnonzero(piv).tolist() == [12]
    cvd = np.zeros(len(h), np.int64); cvd[12] = 50
    assert v2._div_cand(h, cvd, s0, piv, 10, 2).tolist() == [[12, 20]]
    cvd[20] = 50
    assert len(v2._div_cand(h, cvd, s0, piv, 10, 2)) == 0
    cvd[20] = 0; h[20] = 110                                            # không cao hơn pivot trước
    assert len(v2._div_cand(h, cvd, s0, piv, 10, 2)) == 0


def test_div_pivot_chua_thanh_hinh_thi_chua_dung():
    """Nến 14 cao hơn pivot 12 nhưng lúc nến 14 đóng pivot 12 chưa đủ 2 nến sau ⇒ chưa có phân kỳ; nến 15 thì có."""
    h = np.array([100] * 12 + [110, 105, 111, 112, 100, 100, 100], np.int64)
    s0, s1 = np.zeros(len(h), np.int64), np.full(len(h), len(h) - 1)
    piv = np.zeros(len(h), np.bool_); piv[12] = True
    cvd = np.zeros(len(h), np.int64); cvd[12] = 50
    assert v2._div_cand(h, cvd, s0, piv, 10, 2).tolist() == [[12, 15]]


def test_div_qua_60_nen_va_phien_khac():
    h = np.array([100] * 12 + [110] + [100] * 60 + [111, 100, 100], np.int64)
    n = len(h); s0, s1 = np.zeros(n, np.int64), np.full(n, n - 1)
    piv = np.zeros(n, np.bool_); piv[12] = True
    cvd = np.zeros(n, np.int64); cvd[12] = 50
    assert len(v2._div_cand(h, cvd, s0, piv, 10, 2)) == 0               # cách 61 nến
    h2 = np.r_[h[:72], h[73:]]; n = len(h2); s0, s1 = np.zeros(n, np.int64), np.full(n, n - 1)
    assert v2._div_cand(h2, cvd[:n], s0, piv[:n], 10, 2).tolist() == [[12, 72]]
    s0[40:] = 40                                                        # pivot thuộc phiên trước
    assert len(v2._div_cand(h2, cvd[:n], s0, piv[:n], 10, 2)) == 0


@pytest.mark.parametrize('seed', SEEDS)
def test_div_doi_chieu_va_cat_cut(seed):
    h, cvd, s0, s1, r = frame_arrays(seed)
    piv = trig._pivots(h, s0, s1, 10, 2)
    np.testing.assert_array_equal(piv, piv_ref(h, s0, s1, 10, 2))
    full = [tuple(x) for x in v2._div_cand(h, cvd, s0, piv, 10, 2)]
    assert len(full) > 3
    assert full == div_ref(h, cvd, s0, s1)
    for k in r.integers(30, len(h), 10):                                # cắt cụt: phiên cuối kết thúc ở k − 1
        s1k = np.minimum(s1[:k], k - 1)
        pk = trig._pivots(h[:k], s0[:k], s1k, 10, 2)
        assert [tuple(x) for x in v2._div_cand(h[:k], cvd[:k], s0[:k], pk, 10, 2)] == [x for x in full if x[1] < k]


# ================================================================ nến setup: Fail Break theo giá đóng cửa, đỉnh 20 nến
def fb(h, c, piv_at=(), has_prev=False, p_hi=0, s0=None):
    n = len(h)
    piv = np.zeros(n, np.bool_); piv[list(piv_at)] = True
    s0 = np.zeros(n, np.int64) if s0 is None else np.array(s0, np.int64)
    return v2._fb(np.array(h, np.int64), np.array(c, np.int64), s0, piv, np.full(n, has_prev), np.full(n, p_hi, np.int64)).tolist()


def test_fb_pha_bang_gia_dong_cua():
    """Pivot đỉnh 110 ở nến 0 (dùng được từ nến 3). Nến 4: râu lên 112 — đóng trên 110 thì là phá vỡ, đóng dưới thì không."""
    h = [110, 100, 100, 100, 112, 100]
    assert fb(h, [105, 99, 99, 99, 111, 99], piv_at=[0]) == [[0, 4, 110]]
    assert fb(h, [105, 99, 99, 99, 110, 99], piv_at=[0]) == []          # đóng đúng mức: chưa phá
    assert fb(h, [105, 99, 99, 99, 109, 99], piv_at=[0]) == []          # chỉ quét râu


def test_fb_muc_da_bi_rau_quet_thi_khong_dung_lai():
    h = [110, 100, 100, 100, 112, 113, 100]
    assert fb(h, [105, 99, 99, 99, 109, 112, 99], piv_at=[0]) == []


def test_fb_pivot_chua_thanh_hinh():
    assert fb([110, 100, 112, 100, 100], [105, 99, 111, 99, 99], piv_at=[0]) == []      # nến 2: pivot 0 chưa dùng được
    assert fb([110, 100, 100, 112, 100], [105, 99, 99, 111, 99], piv_at=[0]) == [[0, 3, 110]]


def test_fb_muc_gan_nhat_va_dinh_phien_truoc():
    """Hai pivot còn nguyên 120 (cũ) và 110 (mới): mức xét là 110. Đỉnh phiên trước 115: phá một lần mỗi phiên."""
    h = [120, 100, 100, 110, 100, 100, 100, 116, 117]
    c = [105, 99, 99, 105, 99, 99, 99, 116, 117]
    assert fb(h, c, piv_at=[0, 3]) == [[0, 7, 110]]
    assert fb(h, c, piv_at=[0, 3], has_prev=True, p_hi=115) == [[0, 7, 110]]             # nến 0 đã quét đỉnh phiên trước bằng râu
    assert fb([100, 100, 116, 117], [99, 99, 116, 117], has_prev=True, p_hi=115) == [[1, 2, 115]]   # chỉ một lần
    assert fb([100, 100, 116, 117], [99, 99, 116, 117], has_prev=False, p_hi=115) == []
    assert fb([100, 116, 117], [99, 114, 117], has_prev=True, p_hi=115) == []           # râu quét trước, lần sau không tính nữa


def test_fb_sang_phien_moi_xoa_muc_cu():
    assert fb([110, 100, 100, 100, 112], [105, 99, 99, 99, 111], piv_at=[0], s0=[0, 0, 0, 0, 4]) == []


def test_hi20():
    h = np.array([100] * 19 + [101, 101, 102], np.int64)
    s0 = np.zeros(len(h), np.int64)
    assert v2._hi20(h, s0, np.ones(len(h), np.bool_)).tolist() == [False] * 19 + [True, False, True]
    assert not v2._hi20(h, s0, np.zeros(len(h), np.bool_)).any()
    s0[:] = 1
    assert v2._hi20(h, s0, np.ones(len(h), np.bool_)).tolist() == [False] * 21 + [True]      # nến 19 chưa đủ 19 nến trước trong phiên


# ================================================================ công tắc đo của các vòng review (mặc định phải = luật đang dùng)
@pytest.mark.parametrize('seed', SEEDS)
def test_cf_giong_conf(seed):
    b, _ = random_bars(seed)
    for j in range(b.n):
        for sd in (1, -1):
            for clv in (0.6, 0.3):
                assert v2._cf(b.o, b.h, b.l, b.c, b.dl, j, sd, clv, True) == trap._conf(b.o, b.h, b.l, b.c, b.dl, j, sd, clv) == conf_ref(b, j, sd, clv)
                rng = b.h[j] - b.l[j]
                khong_delta = rng > 0 and sd * (b.c[j] - b.o[j]) > 0 and (b.c[j] - b.l[j] if sd > 0 else b.h[j] - b.c[j]) >= clv * rng - 1e-9
                assert v2._cf(b.o, b.h, b.l, b.c, b.dl, j, sd, clv, False) == khong_delta


@pytest.mark.parametrize('seed', SEEDS)
def test_xn_cong_tac_mac_dinh(seed):
    b, r = random_bars(seed)
    keys = random_keys(b, r)
    assert run_xn(b, keys) == run_xn(b, keys, kill=True, need_delta=True, need_edge=True, j0=1) == ref_xn(b, keys)


@side
def test_xn_cong_tac_do(sd):
    vuot = (101, 112, 100, 101, 0)                                      # nến giữa vượt râu nến setup
    assert play(sd, [KEY, vuot, CF], [K0]) == []
    assert play(sd, [KEY, vuot, CF], [K0], kill=False) == [(0, 2, 112 + BUF)]          # không huỷ thì stop-loss vẫn phải qua râu xa nhất
    sai_delta = (101, 102, 94, 95, 5)
    assert play(sd, [KEY, sai_delta], [K0]) == []
    assert play(sd, [KEY, sai_delta], [K0], need_delta=False) == [(0, 1, 110 + BUF)]
    assert play(sd, [KEY, CF], [(0, 110, 95, 3, False)]) == []                         # đóng đúng mép
    assert play(sd, [KEY, CF], [(0, 110, 95, 3, False)], need_edge=False) == [(0, 1, 110 + BUF)]
    tu = (108, 110, 94, 95, -5)                                                        # nến setup tự đóng mạnh thuận lệnh
    assert play(sd, [tu], [(0, 110, 95, 3, False)], j0=0) == []                        # mép = đáy thân của chính nó: không thể tự đóng vượt
    assert play(sd, [tu], [(0, 110, 95, 3, False)], j0=0, need_edge=False) == [(0, 0, 110 + BUF)]


# ================================================================ bản 3: bỏ setup, luật "rõ ràng", xếp hạng
def test_clear_va_grade():
    K = lambda *names: sum(1 << v2.KINDS.index(x) for x in names)
    ca = [(K('TRAPB'), True, 'B'), (K('STKR'), True, 'B'), (K('STKR', 'DIV'), True, 'B'), (K('TRAPB', 'DIV'), True, 'A'), (K('TRAPB', 'FB'), True, 'A'),
          (K('TRAPB', 'EXH'), True, 'A'), (K('TRAPB', 'STKR'), True, 'A'), (K('TRAPB', 'ABS'), True, 'B'), (K('TRAPB', 'POCL'), True, 'B'),
          (K('DIV'), False, 'B'), (K('FB'), False, 'B'), (K('EXH'), False, 'B'), (K('DIV', 'FB', 'EXH'), False, 'B'), (K('ABS'), False, 'B'), (K('POCL'), False, 'B')]
    S = pd.DataFrame(dict(kinds=[x[0] for x in ca]))
    assert v2.clear(S).tolist() == [x[1] for x in ca]
    assert v2.grade(S).tolist() == [x[2] for x in ca]
    assert set(v2.TRIG) == {'TRAPB', 'STKR'} and set(v2.DROP) == {'ABS', 'POCL'} and not set(v2.REASON) & set(v2.DROP)


def test_signals_ban_3_bo_lenh_khong_ro(monkeypatch):
    K = lambda *names: sum(1 << v2.KINDS.index(x) for x in names)
    kinds = [K('TRAPB'), K('DIV'), K('TRAPB', 'DIV'), K('STKR'), K('FB'), K('EXH', 'FB')]
    n = len(kinds)
    S = pd.DataFrame(dict(i_sig=np.arange(n), side=1, sl=99.0, kinds=kinds, kt=1))
    monkeypatch.setattr(feat, 'load', lambda D: None)
    monkeypatch.setattr(feat, 'signed', lambda F, j, sd: pd.DataFrame(dict(tr_15=0, tr_60=0, tr_240=0, mod_ny=np.full(len(j), 600))))
    P = dict(c=np.full(n, 100.0), ar20=np.ones(n))
    R3 = v2.signals(None, P, np.ones(n, bool), S)
    assert R3.i_sig.tolist() == [0, 2, 3] and R3.grade.tolist() == ['B', 'A', 'B']
    R2 = v2.signals(None, P, np.ones(n, bool), S, ban=2)
    assert R2.i_sig.tolist() == list(range(n))


# ================================================================ gộp, tên, phép lọc chung
def cand(*rows):
    """(kind, tf, side, i_sig, sl, i_key, i_k0)"""
    d = pd.DataFrame(rows, columns=['kind', 'tf', 'side', 'i_sig', 'sl', 'i_key', 'i_k0'])
    for k, v in (('ext', 0.0), ('edge', 0.0), ('G', 3), ('free', False), ('lvl', np.nan), ('i_ref', -1), ('zlo', np.nan), ('zhi', np.nan)):
        d[k] = v
    return d


def test_merge():
    K = v2.KINDS.index
    S = v2.merge(cand((K('TRAPB'), 1, -1, 50, 111.0, 48, 48), (K('DIV'), 5, -1, 50, 115.0, 49, 45), (K('DIV'), 1, -1, 50, 112.0, 47, 47),
                      (K('STKR'), 1, 1, 50, 90.0, 49, 49), (K('ABS'), 1, 1, 60, 80.0, 58, 58), (K('FB'), 15, 1, 60, 70.0, 59, 45)))
    assert len(S) == 3
    a = S[(S.i_sig == 50) & (S.side == -1)].iloc[0]
    assert (a.kind, a.tf, a.i_key, a.i_k0, a.sl) == (K('DIV'), 1, 47, 45, 115.0)       # đứng tên: setup bản gốc, khung nhỏ nhất; stop-loss xa nhất
    assert a.kinds == (1 << K('TRAPB')) | (1 << K('DIV'))
    assert v2.tags(a.kt) == 'Phân kỳ CVD M1 + Phân kỳ CVD M5 + Bóng trap M1'
    b = S[(S.i_sig == 50) & (S.side == 1)].iloc[0]
    assert (b.kind, b.sl, b.kinds) == (K('STKR'), 90.0, 1 << K('STKR'))
    c = S[S.i_sig == 60].iloc[0]
    assert (c.kind, c.sl) == (K('ABS'), 70.0)                                          # buy: stop-loss xa nhất là giá thấp nhất
    assert v2.has(S, 'DIV').sum() == 1 and v2.has(S, 'TRAPB').sum() == 1 and v2.has(S, 'POCL').sum() == 0
    assert v2.has(S, 'DIV', 5).sum() == 1 and v2.has(S, 'DIV', 3).sum() == 0 and v2.has(S, 'FB', 15).sum() == 1


def test_combos_khong_trung():
    assert len(set(v2.COMBOS)) == len(v2.COMBOS) == 15 and v2.COMBOS[0] == (0, 1)
    assert sorted(v2.SHOW) == list(range(len(v2.KINDS)))


def test_signals_hai_phep_loc(monkeypatch):
    """Bỏ lệnh vào trong 09:30–09:44 New York (tính theo nến VÀO lệnh) và lệnh có stop-loss > 3 nến trung bình."""
    mod = np.array([568, 569, 583, 584, 600, 600])
    n = len(mod)
    c = np.full(n, 100.0)
    S = pd.DataFrame(dict(i_sig=np.arange(n), side=1, sl=[99.0, 99, 99, 99, 97.0, 96.99], kinds=1, kt=1))
    monkeypatch.setattr(feat, 'load', lambda D: None)
    monkeypatch.setattr(feat, 'signed', lambda F, j, sd: pd.DataFrame(dict(tr_15=0, tr_60=0, tr_240=0, mod_ny=mod[j])))
    R = v2.signals(None, dict(c=c, ar20=np.ones(n)), np.ones(n, bool), S)
    assert R.i_sig.tolist() == [0, 3, 4]
    assert R.s0_rel.tolist() == [1, 1, 3]


def test_trapb_keys():
    n = 4
    z = np.zeros(n)
    P = dict(o=np.array([100., 100, 100, 100]), h=np.array([110., 111, 112, 113]), l=np.array([90., 91, 92, 93]), c=np.array([102., 98, 102, 98]),
             tb=np.array([0., 5, 0, 0]), gb=z, ts=z, gs=np.array([0., 0, 0, 7]))
    K = v2.k_trapb(None, P)
    assert K[['side', 'i_key', 'ext', 'edge']].values.tolist() == [[-1, 1, 111, 98], [1, 3, 93, 100]]
    assert (K.kind == 0).all() and (K.G == v2.G).all() and not K.free.any()


# ================================================================ dữ liệu thật (bỏ qua nếu thiếu bộ đệm)
@pytest.fixture(scope='module')
def real():
    from trap import data
    D = data.load('NQ')
    P = trap.prep(D)
    return D, P, v2.entries(D, P)


EX = [('14:06', -1, 30439.50, 'TRAPB'), ('14:06', -1, 30439.50, 'DIV'), ('15:13', -1, 30501.00, 'TRAPB'), ('18:12', 1, 30382.75, 'TRAPB'),
      ('19:59', -1, 30539.00, 'TRAPB'), ('20:05', 1, 30466.50, 'TRAPB'), ('21:26', -1, 30645.00, 'TRAPB'), ('22:14', -1, 30676.75, 'TRAPB'),
      ('22:14', -1, 30676.75, 'DIV'), ('22:47', 1, 30495.25, 'TRAPB'), ('17:31', -1, 30487.00, 'STKR'), ('22:43', -1, 30577.25, 'STKR')]


@need_cache
@pytest.mark.parametrize('hm, sd, sl, kind', EX, ids=lambda x: str(x))
def test_nen_nguoi_hoc_chi_ra(real, hm, sd, sl, kind):
    """Vào ĐÚNG nến người học chỉ ra (không sớm, không muộn), stop-loss đúng chỗ họ nói."""
    D, _, S = real
    t = int(pd.Timestamp('2026-06-18 ' + hm, tz='UTC').timestamp()) - 7 * 3600
    j = int(np.searchsorted(D.t, t))
    assert D.t[j] == t
    r = S[(S.i_sig == j) & (S.side == sd)]
    assert len(r) == 1
    assert r.sl.iloc[0] - 294 == sl and v2.has(r, kind)[0]


@need_cache
def test_ban_3_tren_du_lieu_that(real):
    """Bản 3 không còn Hấp thụ / Ô POC lệch; mọi lệnh có bóng trap hoặc test lại chuỗi; 10 nến người học chỉ ra vẫn còn đủ
    (ba nến có bóng trap kèm phân kỳ / Fail Break là hạng A); bỏ luật "rõ ràng" (ban=2) thì ra đúng tập lớn hơn chứa tập bản 3."""
    from trap import data
    D, P, S = real
    assert not v2.has(S, 'ABS').any() and not v2.has(S, 'POCL').any()
    K2 = v2.keys(D, P, drop=()); K3 = v2.keys(D, P)
    bo = np.isin(K2.kind.values, [v2.KINDS.index(x) for x in v2.DROP])
    assert bo.sum() > 1000
    pd.testing.assert_frame_equal(K2[~bo].reset_index(drop=True), K3.reset_index(drop=True))
    m = data.split_mask(D, 'DEV')
    S3 = v2.signals(D, P, m, S); S2 = v2.signals(D, P, m, S, ban=2)
    assert (v2.has(S3, 'TRAPB') | v2.has(S3, 'STKR')).all() and 0 < len(S3) < len(S2)
    k3 = set(zip(S3.i_sig.tolist(), S3.side.tolist())); k2 = set(zip(S2.i_sig.tolist(), S2.side.tolist()))
    assert k3 < k2
    bo2 = S2[[(i, sd) not in k3 for i, sd in zip(S2.i_sig.tolist(), S2.side.tolist())]]
    assert not (v2.has(bo2, 'TRAPB') | v2.has(bo2, 'STKR')).any()                # thứ bị bỏ đúng là lệnh không có bóng trap / test lại chuỗi
    for hm, sd, sl, kind in EX:
        j = int(np.searchsorted(D.t, int(pd.Timestamp('2026-06-18 ' + hm, tz='UTC').timestamp()) - 7 * 3600))
        r = S3[(S3.i_sig == j) & (S3.side == sd)]
        assert len(r) == 1 and r.sl.iloc[0] - 294 == sl
        assert r.grade.iloc[0] == ('A' if hm in ('14:06', '21:26', '22:14') else 'B')     # ba nến có phân kỳ / Fail Break đi kèm bóng trap


@need_cache
def test_du_lieu_that_cat_cut(real):
    """Dựng lại mọi khung nến, footprint, nến setup và nến xác nhận từ dữ liệu cắt cụt giữa giai đoạn học: các lệnh có nến xác nhận
    trước điểm cắt phải y hệt bản dựng từ toàn bộ dữ liệu (bắt lỗi nhìn tương lai ở mọi loại setup và mọi khung)."""
    D, P, S = real
    cols = ['i_sig', 'side', 'sl', 'kind', 'tf', 'i_key', 'i_k0', 'kinds', 'kt', 'i_ref']
    for K in (20100, 72565):
        assert K < _dev_end(D)
        d = _cut(D, K)
        d.tpp = D.tpp
        Pk = {q: x[:K] if isinstance(x, np.ndarray) else x for q, x in P.items()}
        Sk = v2.entries(d, Pk)
        full = S[S.i_sig < K].reset_index(drop=True)
        assert len(Sk) == len(full) > 500
        pd.testing.assert_frame_equal(Sk[cols].reset_index(drop=True), full[cols], check_dtype=False)
        for q in ('lvl', 'zlo', 'zhi'):
            np.testing.assert_allclose(Sk[q].values, full[q].values, equal_nan=True)


@need_cache
def test_moi_lenh_dung_hai_dieu_bat_buoc(real):
    """Trên giai đoạn học: nến xác nhận luôn đến SAU nến setup và đủ điều kiện xác nhận; stop-loss nằm ngoài râu của mọi nến M1 từ
    nến đầu của cụm tới nến xác nhận, cách râu xa nhất đúng 1 điểm hoặc hơn (khi cực trị setup thuộc nến khung lớn / vùng test)."""
    D, P, S = real
    S = S[S.i_sig < _dev_end(D)]
    assert (S.i_sig.values > S.i_key.values).all()                       # mọi loại setup, kể cả test lại chuỗi mất cân bằng
    for r in S.sample(1500, random_state=3).itertuples():
        assert trap._conf(P['o'], P['h'], P['l'], P['c'], P['dl'], r.i_sig, r.side, v2.CLV)
        a = min(r.i_k0, r.i_key)
        far = P['l'][a:r.i_sig + 1].min() if r.side > 0 else P['h'][a:r.i_sig + 1].max()
        assert r.side * (far - r.sl) >= BUF - 1e-9
