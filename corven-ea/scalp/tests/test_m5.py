# -*- coding: utf-8 -*-
"""Test m5.py (sổ lệnh ngoài zone trên nến M5): khối khung_goc, thứ tự của cột nhom5, zone xét trên nến M1, đổi chỉ số nến M5 → M1, chấm lệnh (mô
phỏng lại độc lập từng nến M1), bảng review, số nền; khung 1 phút cho lại đúng bản 8 (lớp bọc M5 không làm đổi luật); cắt cụt dữ liệu không đổi
tín hiệu, bối cảnh và lệnh đã thoát (không nhìn trước); vài phép làm hỏng cố ý để chắc rằng test bắt được lỗi. Dữ liệu thật chỉ xét giai đoạn học."""
import copy
import itertools
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bc8
import bc9
import bong
import ctx
import m5
import m5d
import trap
import v2
import v6
import v8
import vung
from trap import data
from test_bc7 import zone_tab
from test_bc8 import RGT
from test_m5d import MA_CAT, need_cache as _nc, cat, diem_cat, xoa

need_cache = pytest.mark.skipif(_nc.args[0] or not m5d.os.path.exists(vung.ZONE), reason='không có bộ đệm NQ, file xuất NQ hoặc chưa chạy dung_zone.py')
NS = types.SimpleNamespace
I = lambda x: np.array(x, np.int64)
F = lambda x: np.array(x, float)


# ================================================================ khung_goc
def test_khung_goc():
    cu = v2.TFS
    with m5.khung_goc():
        trong = v2.TFS
        assert trong is not cu and trong['EXH'] == (1,) and trong['STKR'] == (1,) and {k: v for k, v in trong.items() if k not in ('EXH', 'STKR')} == \
            {k: v for k, v in cu.items() if k not in ('EXH', 'STKR')}
        with m5.khung_goc():
            assert v2.TFS['EXH'] == v2.TFS['STKR'] == (1,)
        assert v2.TFS is trong                                                 # ra khỏi khối trong: vẫn là khối ngoài
        with pytest.raises(ValueError):
            with m5.khung_goc():
                raise ValueError
        assert v2.TFS is trong
    assert v2.TFS is cu and cu['EXH'] == cu['STKR'] == (1, 5)
    with pytest.raises(ZeroDivisionError):
        with m5.khung_goc():
            1 / 0
    assert v2.TFS is cu


# ================================================================ nhom_cua
CO = ('tai_zone', 'zv_gt', 'in_rg', 'brk_rt_sau', 'pb', 'no_pb')


def test_nhom_cua_ca_tay():
    ca = [  # tai_zone zv_gt in_rg brk pb no_pb      hoi=True      hoi=False
        ((1, 0, 1, 1, 1, 0), 'zone', 'zone'), ((1, 1, 1, 1, 1, 0), 'zone_gt', 'zone_gt'), ((0, 0, 1, 1, 1, 0), 'range', 'range'),
        ((0, 0, 0, 1, 1, 0), 'pha_range', 'pha_range'), ((0, 0, 0, 1, 0, 1), 'pha_range', 'pha_range'), ((0, 0, 0, 0, 1, 0), 'thuan_ct', 'thuan_ct'),
        ((0, 0, 0, 0, 0, 1), 'chua_hoi', 'thuan_ct'), ((0, 0, 0, 0, 0, 0), 'khac', 'khac'), ((0, 0, 1, 0, 0, 1), 'range', 'range')]
    X = pd.DataFrame([c[0] for c in ca], columns=CO).astype(bool)
    assert m5.nhom_cua(X).tolist() == m5.nhom_cua(X, True).tolist() == [c[1] for c in ca]
    assert m5.nhom_cua(X, False).tolist() == [c[2] for c in ca]


@pytest.mark.parametrize('hoi', [True, False])
def test_nhom_cua_du_bang_chan_tri(hoi):
    def ref(z, gt, rg, brk, pb, no):
        if gt:
            return 'zone_gt'
        if z:
            return 'zone'
        if rg:
            return 'range'
        if brk:
            return 'pha_range'
        if pb or (no and not hoi):
            return 'thuan_ct'
        return 'chua_hoi' if no else 'khac'
    ds = [c for c in itertools.product((False, True), repeat=6) if not (c[1] and not c[0])]      # zone thành vùng giá trị thì phải đang ở zone
    X = pd.DataFrame(ds, columns=CO)
    got = m5.nhom_cua(X, hoi).tolist()
    assert got == [ref(*c) for c in ds] and set(got) == set(m5.NHOM5) - (set() if hoi else {'chua_hoi'})


def test_hang_so():
    assert (m5.S_CAP5, m5.AR_CAP5, m5.MAX_BARS5, m5.TU_XN5, m5.UNG5, m5.HOI5, m5.K_T, m5.K_BIG, m5.N_XA5) == (30, 64.0, 1200, False, True, True, 3.0, 6.0, 3)
    assert m5.VAO5 == ('pha_range', 'thuan_ct') and set(m5.TEN5) == set(m5.NHOM5) | {'thieu_ung'} == set(m5.MUC5) | {'zone'}


# ================================================================ zone_m1, sang_m1: ca tay
def test_zone_m1_ca_tay():
    """Zone 100 – 110. Nến M5 số 0: năm nến M1 đóng trên 120 (giá ra xa phía trên). Nến M5 số 1: chạm zone ở nến M1 số 7. Nến M5 số 2: giá đóng cửa
    xuyên qua zone lần thứ tư ở nến M1 số 13, đúng nến range đè lên zone được xác nhận → zone thành vùng giá trị từ nến 13."""
    bars = [(126, 121, 125)] * 5 + [(119, 113, 115)] * 2 + [(116, 108, 112)] + [(118, 111, 115)] * 2 + [(112, 94, 95), (116, 94, 115), (115, 94, 95), (116, 94, 115), (115, 94, 95)]
    h, l, c = F(bars).T
    D = NS(h=h, l=l, c=c, seg=np.zeros(15, np.int64), n=15)
    D5 = NS(a=I([0, 5, 10]), b=I([4, 9, 14]))
    N1 = NS(Z=zone_tab([(100, 110, 0, 99)]), rg=lambda tf: dict(ranges=RGT((3, 13, 120, 105))))
    S5 = pd.DataFrame(dict(side=[1, -1, 1, 1, 1], i_k0=[1, 1, 0, 2, 1], i_sig=[1, 1, 0, 2, 2]), index=[7, 3, 5, 1, 9])
    V = m5.zone_m1(D, D5, S5, N1)
    assert V.index.equals(S5.index) and V.nhom9.tolist() == ['zone', 'zone_sai', 'ngoai', 'zone_gt', 'zone_gt']
    assert V.tai_zone.tolist() == [True, True, False, True, True] and V.zv_gt_tu.tolist() == [-1, -1, -1, 13, 13] and V.zv_dc.tolist() == [True, False, False, True, True]
    N1.rg = lambda tf: dict(ranges=RGT((3, 14, 120, 105)))                       # range xác nhận ở nến cuối của nến M5 số 2: vẫn kịp; nến M5 số 1 không biết
    assert m5.zone_m1(D, D5, S5, N1).zv_gt_tu.tolist() == [-1, -1, -1, 14, 14]
    N1.rg = lambda tf: dict(ranges=RGT())
    assert m5.zone_m1(D, D5, S5, N1).nhom9.tolist() == ['zone', 'zone_sai', 'ngoai', 'zone', 'zone']


def test_zone_m1_luat_ba_nen():
    """Chỉ hai nến M1 đóng xa zone trước khi chạm: luật 3 nến coi chưa biết giá tới từ đâu (ngoài zone); nlt = 1 thì đã là tại zone."""
    h, l, c = F([(119, 111, 115)] * 3 + [(126, 121, 125)] * 2 + [(116, 108, 112)] * 5).T
    D = NS(h=h, l=l, c=c, seg=np.zeros(10, np.int64), n=10)
    D5, N1 = NS(a=I([0, 5]), b=I([4, 9])), NS(Z=zone_tab([(100, 110, 0, 99)]), rg=lambda tf: dict(ranges=RGT()))
    S5 = pd.DataFrame(dict(side=[1], i_k0=[1], i_sig=[1]))
    assert m5.zone_m1(D, D5, S5, N1).nhom9.tolist() == ['ngoai'] and m5.zone_m1(D, D5, S5, N1, nlt=1).nhom9.tolist() == ['zone']


def test_sang_m1_ca_tay():
    D5 = NS(a=I([0, 5, 9]), b=I([4, 8, 13]))
    S = pd.DataFrame(dict(side=[1, -1, 1], i_k0=[0, 2, 2], i_sig=[1, 2, 1], k_TRAPB=[0, 2, -1]))
    T = m5.sang_m1(D5, S)
    assert T.i_sig.tolist() == [8, 13, 8] and T.i_k0.tolist() == [0, 9, 5] and T.j5.tolist() == [1, 2, 1] and T.k0_5.tolist() == [0, 2, 1]      # dòng cuối: i_k0 > i_sig thì coi như bằng
    assert T.k_TRAPB.tolist() == [0, 2, -1] and S.i_sig.tolist() == [1, 2, 1] and 'j5' not in S


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); D5 = m5d.load(D); P5 = m5.prep(D5)
    N5, N1, base = bc.Nguon(D5), bc.Nguon(D), m5.base5(D5, P5)
    S, T = m5.bang_review5(D, D5, P5, N5=N5, N1=N1, base=base)
    R = NS(D=D, D5=D5, P5=P5, N5=N5, N1=N1, base=base, S=S, T=T, m=data.split_mask(D5, 'DEV'), C=ctx.load('NQ'))
    R.chay = lambda **kw: m5.bang_review5(D, D5, P5, N5=N5, N1=N1, base=base, **kw)
    return R


@pytest.fixture(scope='module')
def mot_phut(real):
    """Dữ liệu khung 1 phút đi qua lớp bọc M5, và bản 8 chạy thẳng trên M1 (chỉ khung gốc cho kiệt sức / test lại chuỗi, không có retest zone đã phá)."""
    D, D1 = real.D, m5d.load(real.D, sym='NQT1', phut=1)
    P, P1, m = v8.prep(D), m5.prep(D1), data.split_mask(D, 'DEV')
    with m5.khung_goc():
        S8 = v8.signals8(D, P, m, rtz=False)
    return NS(D1=D1, P=P, P1=P1, S8=S8, S=m5.signals5(D1, P1, data.split_mask(D1, 'DEV'), tu=True, ung=False, cap=30.0, ar_cap=v8.AR_CAP))


@need_cache
def test_ngang_bang_tin_hieu_ban_8(mot_phut):
    """Khung 1 phút: signals5 (tu = True, ung = False, stop-loss và mốc biên độ của bản 8) bằng từng cột với v8.signals8; chỉ chữ M1 → M5 trong tên khác."""
    S, S8 = mot_phut.S, mot_phut.S8
    assert list(S.columns) == list(S8.columns) and len(S) == len(S8) > 3000
    assert S.ten.tolist() == [t.replace(' M1', ' M5') for t in S8.ten] and (S.ten != S8.ten).any()
    pd.testing.assert_frame_equal(S.drop(columns='ten'), S8.drop(columns='ten'))


@need_cache
def test_ngang_bang_cham_ban_8(real, mot_phut):
    """Chấm với mức giữ 240 nến: cham5 = v8.trades8 = v6.trades6 trên cùng tín hiệu (có và không có giờ cấm)."""
    S = mot_phut.S
    for gio_ in (True, False):
        T = m5.cham5(real.D, mot_phut.D1, S, cap=30.0, max_bars=v2.MAX_BARS, gio_=gio_)
        T8 = v8.trades8(real.D, S, gio=gio_)
        assert (T.j5 == T.i_sig).all() and (T.k0_5 == T.i_k0).all() and len(T) == len(T8) > 2500
        pd.testing.assert_frame_equal(T[T8.columns], T8)


@need_cache
def test_ngang_bang_boi_canh_ban_8(real, mot_phut):
    """Khung 1 phút, hoi = False, nlt = 1: nhom5 trùng nhom của bc8.context8 ở MỌI tín hiệu, mọi cột cấu trúc / range / zone ghé (zv_*) trùng.
    Lệch duy nhất, đều là cột chỉ để đo và KHÔNG tham gia nhom5:
      · in_rg5, brk_rt5, brk_fail5: bản 8 đọc Range Box khung 5 phút (N.rg(5)), sổ M5 đưa cùng bảng range đẹp của khung mình cho cả hai tham số R, R5
        của bc.loi → ba cột này bằng in_rg, brk_rt, brk_fail;
      · nhóm cột zone cũ của bc.loi (at_zone, z_*) và các cột gộp có đếm zone đó (ctx, ctx_ten, hop_luu, hop3; nhom, nhom_ten của bản 6 = nhom6 …
        ở bc8): sổ M5 để trống vì zone xét riêng bằng bc9.nhom9."""
    D, S = real.D, mot_phut.S
    X = m5.boi_canh5(D, mot_phut.D1, mot_phut.P1, S, N1=real.N1, hoi=False, nlt=1)
    Y = bc8.context8(D, mot_phut.P, S, N=real.N1)
    assert X.nhom5.tolist() == Y.nhom.tolist() and set(X.nhom5) == set(bc8.NHOM8)
    chung = [k for k in X.columns if k in Y.columns and k not in ('nhom', 'nhom_ten')]
    lech = {k for k in chung if not X[k].reset_index(drop=True).equals(Y[k].reset_index(drop=True))}
    zone_cu = {'at_zone', 'z_id', 'z_lo', 'z_hi', 'z_label', 'z_kind', 'z_pierce', 'z_in', 'z_dist', 'z_mid_ok', 'z_gan', 'z_den', 'ctx', 'ctx_ten', 'hop_luu', 'hop3'}
    assert lech <= zone_cu | {'in_rg5', 'brk_rt5', 'brk_fail5'} and {'in_rg5', 'at_zone', 'ctx', 'hop3'} <= lech
    assert {'in_rg', 'rg_pos', 'brk_rt_sau', 'pb', 'no_pb', 'pb_depth', 'big', 'strong', 'weak_bar', 'ct_hoi', 'ct_pha', 'lb_conf', 'zv_id', 'zv_den', 'zv_gt', 'zv_gt_tu'} <= set(chung) - lech
    for a, b in (('in_rg5', 'in_rg'), ('brk_rt5', 'brk_rt'), ('brk_fail5', 'brk_fail')):
        assert (X[a] == X[b]).all()
    assert not X.at_zone.any() and (X.z_id == -1).all()


@need_cache
def test_chay_m5_khong_dung_toi_ban_m1(real, mot_phut):
    """Chạy signals5 xong thì v8.signals8 trên M1 cho kết quả y như trước khi gọi (v2.TFS không bị rò)."""
    D, P = real.D, mot_phut.P
    m = data.split_mask(D, 'DEV') & (D.sess < 6)
    truoc = v8.signals8(D, P, m, Z=real.N1.Z)
    m5.signals5(real.D5, real.P5, real.m, base=real.base)
    sau = v8.signals8(D, P, m, Z=real.N1.Z)
    pd.testing.assert_frame_equal(truoc, sau)
    assert len(truoc) > 200 and v2.TFS['EXH'] == (1, 5) and (truoc.exh_tf == 5).any()      # bản M1 vẫn dùng kiệt sức khung 5 phút


@need_cache
def test_so_nen(real):
    """Số nền của giai đoạn học (65 phiên)."""
    S, T = real.S, real.T
    assert len(np.unique(real.D5.sess[real.m])) == 65 and (len(S), len(T)) == (331, 271)
    assert S.nhom5.value_counts().to_dict() == dict(khac=86, thieu_ung=74, zone=48, thuan_ct=48, range=33, chua_hoi=20, zone_gt=19, pha_range=3)
    so = lambda x: (len(x), round(100 * float((x.res_p == 1).mean()), 1), round(float(x.R_p.mean()), 3))
    assert {k: so(T[T.nhom5 == k]) for k in m5.MUC5} == dict(pha_range=(2, 100.0, 1.969), thuan_ct=(45, 37.8, .13), chua_hoi=(18, 16.7, -.499),
                                                              thieu_ung=(74, 33.8, .024), zone_gt=(19, 15.8, -.51), range=(32, 34.4, .047), khac=(81, 33.3, .064))
    assert so(m5.ban_m5(T)) == (47, 40.4, .208) and not S.tu_xn.any()
    assert so(m5.ban_m5(real.chay(tu=True, cap=40.25)[1])) == (95, 33.7, .019)      # vòng 2
    cu = dict(ung=False, cap=30.0)                                             # ba công tắc trả về đúng sổ vòng 1 và cách bê nguyên bản 8
    assert so(m5.ban_m5(real.chay(tu=False, **cu)[1])) == (119, 38.7, .165)
    assert so(m5.ban_m5(real.chay(tu=True, hoi=False, **cu)[1])) == (181, 31.5, -.063)


@need_cache
def test_bang_review5_bat_bien(real):
    S, T = real.S, real.T
    for X in (S, T):
        assert X.columns.is_unique and X.index.equals(pd.RangeIndex(len(X)))
        k = list(zip(X.i_sig, X.side))
        assert k == sorted(k) and len(set(k)) == len(k)
    assert real.m[S.i_sig.values].all() and real.m[T.j5.values].all()           # chỉ giai đoạn học
    assert pd.Timestamp(int(real.D.t[T.i_exit_o.max()]), unit='s') < pd.Timestamp('2026-10-17')
    assert set(S.nhom5) == set(m5.NHOM5) | {'thieu_ung'} and set(T.nhom5) == set(m5.MUC5) and (S.nhom5_ten == S.nhom5.map(m5.TEN5)).all()
    assert set(zip(T.j5, T.side)) <= set(zip(S.i_sig[S.nhom5 != 'zone'], S.side[S.nhom5 != 'zone']))
    assert not S.is_rtz.any() and S.exh_tf.max() == 1 and S.stk_tf.max() == 1 and not S.ten.str.contains(' M1').any() and S.ten.str.contains(' M5').any()
    assert (S.s0 < 30).all() and (S.ar20 < 64).all() and (T.s < 30).all() and (T.s >= 2).all()
    S2, T2 = m5.bang_review5(real.D, real.D5)                                    # chạy lại từ đầu, không đưa sẵn gì
    pd.testing.assert_frame_equal(S, S2); pd.testing.assert_frame_equal(T, T2)


@need_cache
def test_nhom_thieu_ung(real):
    """'thieu_ung' = tín hiệu chỉ có khi bỏ điều kiện bóng / chuỗi, nến xác nhận không có gì ủng hộ, bối cảnh gốc thuộc VAO5."""
    S = real.S
    q = (S.nhom5 == 'thieu_ung').to_numpy()
    khoa = lambda X: set(zip(X.i_sig, X.side))
    S0 = m5.signals5(real.D5, real.P5, real.m, base=real.base)
    assert khoa(S0) == khoa(S[~q]) and not khoa(S[q]) & khoa(S0)
    assert set(m5.nhom_cua(S[q])) <= set(m5.VAO5) and (m5.nhom_cua(S[~q]) == S.nhom5[~q]).all()
    b, s = m5.co_ung(real.P5); j = S.i_sig.to_numpy()
    assert (np.where(S.side > 0, b[j], s[j]) == ~q).all()                       # MỌI tín hiệu còn lại đều có bóng hoặc chuỗi ở nến xác nhận
    B = real.chay(ung=False)[0]
    assert khoa(S[q]) <= khoa(B[B.nhom5.isin(m5.VAO5)]) and not S.tu_xn.any()


@need_cache
def test_nen_xac_nhan_co_bong_hoac_chuoi(real):
    """Kiểm lại từ dữ liệu gốc, không qua P5: bóng phe thắng chạm thân (chấm đặc 8 tick hoặc vòng lệnh lớn), hoặc ≥ 3 hàng mất cân bằng chồng nhau."""
    D5, Bg, Z = real.D5, bong.load(real.D5), m5d.fp.features(m5d.fp.build(real.D5, 1))
    A = m5.ban_m5(real.T); n_bong = n_chuoi = 0
    for w in A.itertuples():
        j = w.j5; tren, duoi = max(D5.o[j], D5.c[j]), min(D5.o[j], D5.c[j]); co = False
        for k, nua in (('dot', trap.HALF), ('big', 0)):
            for x in range(Bg[k + '_ptr'][j], Bg[k + '_ptr'][j + 1]):
                g = Bg[k + '_tick'][x] / 4
                co |= Bg[k + '_side'][x] == w.side and g - nua <= tren + 1e-9 and g + nua >= duoi - 1e-9
        ch = Z['stkB' if w.side > 0 else 'stkS'][j] >= 3
        assert co or ch
        assert w.side * (D5.c[j] - D5.o[j]) > 0 and w.side * D5.delta[j] > 0     # vẫn phải đóng đúng hướng, delta thuận
        n_bong += co; n_chuoi += ch
    assert n_bong > 25 and n_chuoi > 0


def test_p_ung_ca_tay():
    """Delta chỉ bị xoá ở nến mà phía của delta không có gì ủng hộ; bảng gốc không đổi; chuỗi được tính ngang với bóng."""
    P = dict(dl=F([5, 5, 5, -5, -5, -5, 0]), wb=I([1, 0, 0, 1, 0, 0, 0]) > 0, zB=I([0, 1, 0, 0, 0, 1, 0]) > 0, ws=I([0, 0, 1, 0, 1, 0, 0]) > 0, zS=I([0, 0, 0, 0, 0, 1, 0]) > 0, x=1)
    Q = m5.p_ung(P)
    assert Q['dl'].tolist() == [5, 5, 0, 0, -5, -5, 0] and P['dl'].tolist() == [5, 5, 5, -5, -5, -5, 0] and Q['x'] == 1
    assert Q['wb'].tolist() == [1, 1, 0, 1, 0, 1, 0] and (Q['bb'] == Q['wb']).all() and Q['ws'].tolist() == [0, 0, 1, 0, 1, 1, 0]


@need_cache
@pytest.mark.parametrize('tu', [False, True])
def test_bong_trap_co_ung_hai_cach(real, tu):
    """Ứng viên bóng trap: viết lại thẳng luật tìm nến xác nhận (nến trap tự xác nhận, hoặc nến ĐẦU TIÊN trong 8 nến sau có đủ điều kiện kể cả bóng /
    chuỗi) rồi so với cách của m5.ung_vien trên mọi nến trap của giai đoạn học."""
    P = real.P5; o, h, l, c, dl, md, se = (P[k] for k in ('o', 'h', 'l', 'c', 'dl', 'madl', 'sess')); ub, us = m5.co_ung(P)
    K = v8.v7.k_trap7(P, True); K = K[real.m[K.i_key]]
    ref = set()
    for w in K.itertuples():
        i, s = w.i_key, w.side; u = ub if s > 0 else us
        rau = lambda j: h[j] - c[j] if s > 0 else c[j] - l[j]
        nen = lambda j: h[j] > l[j] and s * (c[j] - o[j]) > 0 and s * dl[j] > 0 and abs(dl[j]) >= .05 * md[j] and u[j]
        if tu and not w.yeu and nen(i) and rau(i) <= (h[i] - l[i]) / 3 + 1e-9:
            ref.add((i, i, s)); continue
        xa, gan = (max(o[i], c[i]), min(o[i], c[i])) if s > 0 else (min(o[i], c[i]), max(o[i], c[i]))
        duoi = l[i] if s > 0 else h[i]; qua = False
        for j in range(i + 1, min(i + 8, len(c) - 1) + 1):
            if se[j] != se[i]:
                break
            truoc = h[i:j].max() if s > 0 else l[i:j].min()
            ok = nen(j) and rau(j) <= .4 * (h[j] - l[j]) + 1e-9
            ok = ok and (s * (c[j] - xa) > 0 or (rau(j) <= (h[j] - l[j]) / 3 + 1e-9 and s * (c[j] - gan) > 0))
            ok = ok and (not w.yeu or s * (c[j] - (h[i] if s > 0 else l[i])) > 0) and (not qua or s * (c[j] - truoc) > 0)
            if ok:
                ref.add((i, j, s)); break
            qua |= s * ((l[j] if s > 0 else h[j]) - duoi) < 0
            if s * (c[j] - duoi) < -1:
                break
    B = v8.trap_c8(m5.p_ung(P), tu=tu); B = B[real.m[B.i_k0]]
    got = set(zip(B.i_k0, B.i_sig, B.side))
    assert got == ref and len(ref) > 800 and (sum(a == b for a, b, _ in ref) > 100) == tu


@need_cache
@pytest.mark.parametrize('nlt', [3, 1])
def test_zone_m1_la_nhom9(real, nlt):
    """Cột zone của tín hiệu M5 = bc9.nhom9 gọi thẳng trên M1 với cụm nến đã đổi chỉ số; nhom5 và nhom9 khớp nhau."""
    D, D5 = real.D, real.D5
    S = (real.S if nlt == 3 else real.chay(nlt=1)[0]).reset_index(drop=True)
    k0 = [min(a, b) for a, b in zip(S.i_k0, S.i_sig)]
    s1 = pd.DataFrame(dict(side=S.side, i_k0=[int(D5.a[x]) for x in k0], i_sig=[int(D5.b[x]) for x in S.i_sig]))
    V = bc9.nhom9(D, dict(h=D.h, l=D.l, c=D.c), s1, real.N1, nlt=nlt)
    for k in bc9.COT_ZONE[:-2]:
        pd.testing.assert_series_equal(S[k], V[k], check_names=False)
    assert S.nhom9.tolist() == V.nhom.tolist() and (S.tai_zone == (V.zv_id >= 0)).all()
    assert ((S.nhom5 == 'zone') == S.nhom9.isin(('zone', 'zone_sai'))).all() and ((S.nhom5 == 'zone_gt') == (S.nhom9 == 'zone_gt')).all()
    assert (S.nhom9[~S.nhom5.isin(('zone', 'zone_gt'))] == 'ngoai').all() and (S.zv_gt_tu <= D5.b[S.i_sig.values]).all()


# ---------------------------------------------------------------- chấm
def kiem_anh_xa(D, D5, T):
    """Mọi cột chỉ số M1 của bảng đã chấm đúng là của nến M5 tương ứng."""
    j, k = T.j5.values, T.k0_5.values
    assert (T.i_sig.values == D5.b[j]).all() and (T.i_k0.values == D5.a[k]).all() and (k <= j).all()
    assert (T.i_fill.values == D5.b[j] + 1).all() and (T.fill.values == D.o[T.i_fill.values]).all()
    assert (T.i_fill.values == D5.a[j + 1]).all()                               # nến M1 vào lệnh = nến đầu tiên của nến M5 kế tiếp
    assert (D5.m1_of[T.i_sig.values] == j).all() and (D.sess[T.i_fill.values] == D5.sess[j]).all()
    np.testing.assert_allclose(T.side * (T.fill - T.sl), T.s)


def phut_phien(t):
    """Phút kể từ 18:00 giờ New York; mở cửa phiên Mỹ 09:30 = 930."""
    x = pd.to_datetime(np.asarray(t), unit='s', utc=True).tz_convert('America/New_York')
    return np.asarray((x.hour * 60 + x.minute - 1080) % 1440)


def mo_phong(D, u, i, sd, sl, toi_da=1200):
    """Đi từng nến M1 từ nến i + 1, kịch bản xấu (một nến chạm cả stop-loss lẫn đích → thua). -> (kết quả, nến thoát, R)."""
    e = i + 1
    vao = D.o[e]; s = sd * (vao - sl); dich = vao + 2 * sd * s
    xong = lambda kq, j, gia: (kq, j, (sd * (gia - vao) - 0.5) / s)
    for j in range(e, min(e + toi_da, D.n)):
        if j > e:
            if D.sess[j] != D.sess[e] or u[j - 1] < 930 <= u[j]:                # hết phiên, hoặc nến trước là nến cuối trước giờ mở cửa phiên Mỹ
                return xong(4, j - 1, D.c[j - 1])
            if sd * (D.o[j] - sl) <= 0:                                        # mở cửa đã vượt stop-loss: thoát ở giá mở
                return xong(2, j, D.o[j])
            if sd * (D.o[j] - dich) >= 0:
                return xong(1, j, D.o[j])
        xau, tot = (D.l[j], D.h[j]) if sd > 0 else (D.h[j], D.l[j])
        if sd * (xau - sl) <= 0:
            return xong(2, j, sl)
        if sd * (tot - dich) >= 0:
            return xong(1, j, dich)
    return xong(4, j, D.c[j])


@need_cache
def test_cham_anh_xa_va_mo_phong_lai(real):
    """Mô phỏng lại độc lập MỌI lệnh, kể cả lệnh bị đóng sớm trước giờ mở cửa phiên Mỹ: kết quả, nến thoát và R trùng bảng đã chấm."""
    D, T = real.D, real.T
    kiem_anh_xa(D, real.D5, T)
    u = phut_phien(D.t)
    uv = u[T.i_fill.values]
    assert not ((uv >= 930) & (uv < 945)).any() and (T.i_exit_p - T.i_fill < 1200).all()      # không lệnh nào vào trong giờ cấm
    K = [mo_phong(D, u, int(i), int(sd), float(sl)) for i, sd, sl in zip(T.i_sig, T.side, T.sl)]
    assert [k[0] for k in K] == T.res_p.tolist() and [k[1] for k in K] == T.i_exit_p.tolist()
    np.testing.assert_allclose([k[2] for k in K], T.R_p, atol=1e-9)
    som = T[T.dong_som]
    assert len(som) >= 1 and (som.res_p == 4).all() and (u[som.i_exit_p.values + 1] >= 930).all() and (u[som.i_exit_p.values] < 930).all()
    assert set(T.res_p) == {1, 2, 4}


@need_cache
def test_tin_hieu_vang_mat_co_ly_do(real):
    """Tín hiệu ngoài zone mà không có trong T: chỉ vì giờ cấm, stop-loss tính từ giá vào ngoài [2, 30) điểm, hoặc nến kế khác phiên / cách quá 5 phút."""
    D, D5 = real.D, real.D5
    S = real.S[real.S.nhom5 != 'zone']
    co = set(zip(real.T.j5, real.T.side)); u = phut_phien(D.t); dem = 0
    for w in S.itertuples():
        i = int(D5.b[w.i_sig]); e = i + 1; s = w.side * (D.o[e] - w.sl)
        bo = 930 <= u[e] < 945 or not 2 <= s < 30 or D.sess[e] != D.sess[i] or D.t[e] - D.t[i] > 300
        assert bo == ((w.i_sig, w.side) not in co); dem += bo
    assert dem == len(S) - len(real.T) == 12


@need_cache
def test_cham_tuy_chon(real):
    """cap = 0 bỏ cửa stop-loss; max_bars ngắn hơn thì thoát vì hết giờ; gio_ = False giữ cả lệnh trong giờ cấm."""
    D, D5 = real.D, real.D5
    S = m5.signals5(D5, real.P5, real.m, base=real.base, cap=0, ar_cap=0, s_max=0)
    T = m5.cham5(D, D5, S, cap=0)
    assert T.s.max() > 60 and len(m5.cham5(D, D5, S)) < len(T) and m5.cham5(D, D5, S).s.max() < 30
    T = m5.cham5(D, D5, real.S, max_bars=10)
    assert (T.i_exit_p - T.i_fill).max() == 9 and (T.res_p == 4).any()
    u = phut_phien(D.t)[m5.cham5(D, D5, real.S, gio_=False).i_fill.values]
    assert ((u >= 930) & (u < 945)).any()


# ---------------------------------------------------------------- không nhìn trước
@need_cache
def test_cat_cut_ca_chuoi(real, monkeypatch):
    """Cắt dữ liệu M1 tại ranh xô 5 phút và lệch ranh: tín hiệu + bối cảnh của mọi nến M5 đã đóng trước điểm cắt y hệt bản đầy đủ; lệnh đã thoát
    trước điểm cắt có cùng kết quả."""
    v, k = m5d.level_vk(real.D)
    monkeypatch.setattr(m5d, 'level_vk', lambda d: (v[:len(d.lv_tick)], k[:len(d.lv_tick)]))
    try:
        for K in diem_cat(real):
            d, _, X = cat(real, K)
            n = int((real.D5.b < K).sum())
            Z = real.N1.Z[real.N1.Z.i_known < K]
            N1 = bc.Nguon(d, Z=Z.assign(i_exp=Z.i_exp.clip(upper=K - 1)), cache=False)
            S, T = m5.bang_review5(d, X, m5.prep(X), N5=bc.Nguon(X, cache=False), N1=N1)
            a, b = real.S[real.S.i_sig < n], S[S.i_sig < n]
            assert len(a) > 40 and a.tai_zone.sum() > 3 and (a.nhom5 == 'thieu_ung').any()
            pd.testing.assert_frame_equal(b.reset_index(drop=True), a.reset_index(drop=True), check_dtype=False)
            xong = lambda T: T[np.maximum(T.i_exit_p, T.i_exit_o) < K - 1].reset_index(drop=True)
            a, b = xong(real.T), xong(T)
            assert len(a) > 30
            pd.testing.assert_frame_equal(b, a, check_dtype=False)
    finally:
        xoa(MA_CAT)


# ---------------------------------------------------------------- làm hỏng cố ý: test phải bắt được
@need_cache
def test_hong_ngoai_khung_goc(real, monkeypatch):
    """Quên khung_goc: v8.signals8 trên D5 đòi footprint khung 5 của mã NQ5 (không có) nên dừng ngay. Nếu ai đó khai thêm hàng cho khung 5 thì nến
    "M5 của M5" lọt vào bằng chứng, kết quả khác đi, và signals5 chặn lại khi được đưa bộ dựng sẵn (base) như vậy."""
    D5, P5 = real.D5, real.P5
    with pytest.raises(KeyError):
        v8.signals8(D5, P5, real.m, rtz=False)
    monkeypatch.setitem(m5d.fp.ROW_TICKS, 'NQ5', {1: 8, 5: 8})
    sai = v8.signals8(D5, P5, real.m, rtz=False, ar_cap=64, trap_kw=dict(tu=False))
    assert max(sai.exh_tf.max(), sai.stk_tf.max()) == 5
    with pytest.raises(AssertionError):
        m5.signals5(D5, P5, real.m, base=v6.base6(D5, P5))


@need_cache
def test_hong_doi_chi_so(real):
    """Dời D5.b một nến (vào sớm một phút hoặc muộn một phút): phép kiểm ánh xạ phải đỏ."""
    for lech in (-1, 1):
        X = copy.copy(real.D5); X.b = real.D5.b + lech
        T = m5.cham5(real.D, X, real.S[real.S.nhom5 != 'zone'])
        with pytest.raises(AssertionError):
            kiem_anh_xa(real.D, real.D5, T)
    kiem_anh_xa(real.D, real.D5, m5.cham5(real.D, real.D5, real.S[real.S.nhom5 != 'zone']))


@need_cache
def test_hong_doi_muc_stop_loss(real):
    """Mô phỏng bắt được lỗi stop-loss lệch một điểm: đổi mức stop-loss thì kết quả nhiều lệnh khác bảng đã chấm."""
    T, u = real.T, phut_phien(real.D.t)
    K = [mo_phong(real.D, u, int(i), int(sd), float(sl - sd)) for i, sd, sl in zip(T.i_sig, T.side, T.sl)]
    assert sum(abs(k[2] - r) > 1e-9 for k, r in zip(K, T.R_p)) > 100
