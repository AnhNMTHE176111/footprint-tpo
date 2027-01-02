# -*- coding: utf-8 -*-
"""Sổ lệnh NGOÀI ZONE trên nến M5 (2027-01-02). Đặc tả, bảng quan điểm rút từ nhận xét của người học và số đo: SPEC-M5.md, KET-QUA-M5.md.
Chỉ NQ, chỉ giai đoạn học. Lệnh TẠI ZONE vẫn do sổ zone trên M1 lo (bản 9, phiên làm việc khác) — file này không đụng tới.

    D = data.load('NQ'); D5 = m5d.load(D); P5 = m5.prep(D5)
    S, T = m5.bang_review5(D, D5, P5)          # S: mọi tín hiệu M5 + bối cảnh; T: bảng đã chấm của các tín hiệu không ở zone còn hiệu lực
    T[T.nhom5.isin(m5.VAO5)]                   # lệnh của sổ M5

CÁCH LÀM
  · TÍN HIỆU = nguyên luật tín hiệu của bản 8 (v8.signals8: một bên thất bại — bóng trap, phân kỳ CVD, kiệt sức, hấp thụ, test lại chuỗi — rồi
    một bên thắng ở nến xác nhận) nhưng chạy trên NẾN M5: nến, footprint, bóng, cấu trúc, range đều của khung M5 (m5d.load). Không dùng bằng chứng
    "retest zone đã phá" (chỉ có nghĩa ở zone).
  · BỐI CẢNH: cấu trúc M5 (cau_truc.build trên nến M5) và range đẹp M5 (vung.range_m1 trên nến M5) qua lõi bc.loi. Zone: xét trên nến M1 bằng
    chính hàm của sổ zone hiện hành — bản 9 (bc9.nhom9: ba nến M1 liên tiếp đóng xa zone mới tính là rời zone; zone đã thành vùng giá trị
    theo luật tạm của bc8) — với cụm nến M1 nằm trong các nến M5 của tín hiệu. Nhờ vậy hai sổ không chồng nhau: tín hiệu M5 đang ở một zone còn
    hiệu lực thì sổ này bỏ qua.
  · CHẤM trên nến M1: vào lệnh market ở giá mở nến M1 ngay sau nến M5 xác nhận, stop-loss và đích 2R dò từng phút, phí 0,5 điểm, giờ cấm như bản 6.

BỐN ĐIỂM KHÁC BẢN 8 (SPEC-M5.md mục 3, 4; đều có công tắc / tham số để đo riêng):
  1. NẾN XÁC NHẬN PHẢI CÓ BÓNG HOẶC CHUỖI ỦNG HỘ (ung; người học, 02/01/2027: "bên M5 xác nhận phải có bóng nổ ủng hộ hoặc stack imbl chứ, sao
     chỉ cần mỗi đóng mạnh + delta thuận hướng được"): bóng phe thắng chạm thân, hoặc chuỗi mất cân bằng phe thắng, ngay ở nến xác nhận. Trước
     đó bốn loại bằng chứng kia đã đòi (v6.cf6), riêng bóng trap thì đóng mạnh là đủ. Nến không đạt thì chờ nến sau (tối đa 8 nến).
  2. STOP-LOSS TỐI ĐA 40 ĐIỂM (người học, 02/01/2027; bản 8 và vòng 1: dưới 30).
  3. THUẬN CẤU TRÚC PHẢI CÓ NHỊP HỒI RÕ (hoi): chỉ 'thuan_ct' khi cấu trúc M5 đã ghi nhận nhịp hồi (bc.loi: pb); vừa phá cấu trúc mà giá chưa lùi
     đủ (no_pb) → 'chua_hoi', không vào ("giá đang tăng như này thì phải đợi nhịp hồi rõ ràng thì mới entry đẹp được" — lệnh thua số 6, 7; lệnh
     13 bản 4). Tự chọn sau khi xem số của giai đoạn học; khác quyết định vòng 5 trên M1 → cần người học xác nhận.
  4. Mốc biên độ đứng ngoài đổi theo độ hiếm (AR_CAP5).
Nến trap TỰ XÁC NHẬN được, như bản 8 (người học, 02/01/2027: "nến trap mà có confirm được ở cùng nến thì vẫn xác nhận được"), miễn đạt điểm 1;
vòng 1 của sổ này đã bỏ cách đó (tu = False). Chưa có gì ở đây là luật đã kiểm định.

CHỈ SỐ NẾN: bảng tín hiệu S dùng chỉ số nến M5 ở mọi cột. Bảng đã chấm T: i_sig, i_k0, i_fill, i_exit_p, i_exit_o là chỉ số nến M1 (i_sig = nến
M1 cuối của nến M5 xác nhận); j5, k0_5 và mọi cột k_* / d_ref / z_ref / strong_bar / weak_bar / lb_conf còn lại là chỉ số nến M5.
"""
import contextlib
import warnings

import numpy as np
import pandas as pd

import bc
import bc9
import gio
import m5d
import trap
import v2
import v6
import v8
from trap import data

S_CAP5 = 40.0                          # stop-loss tối đa 40 điểm, đúng 40 vẫn được (người học, 02/01/2027; vòng 1: dưới 30)
EPS = 0.01                             # v8 / trap so "nhỏ hơn cap"; cộng EPS để "đúng bằng mức tối đa" vẫn được vào (bước giá 0,25)
AR_CAP5 = 64.0                         # biên độ trung bình 20 nến M5 từ 64 điểm thì đứng ngoài: cùng độ hiếm với mốc 30 điểm của M1 (3 % số nến)
MAX_BARS5 = v2.MAX_BARS * m5d.PHUT     # giữ lệnh tối đa 240 nến M5 = 1.200 nến M1 (hoặc hết phiên)
TU_XN5 = True                          # nến trap được tự xác nhận (người học, 02/01/2027; vòng 1: không)
UNG5 = True                            # nến xác nhận phải có bóng phe thắng chạm thân hoặc chuỗi mất cân bằng phe thắng (người học, 02/01/2027)
HOI5 = True                            # thuận cấu trúc phải có nhịp hồi rõ
K_T, K_BIG = 3.0, 6.0                  # cấu trúc giao dịch / cấu trúc lớn, như bc.context
N_XA5 = bc9.N_XA                       # luật rời zone của sổ zone hiện hành (bản 9): 3 nến M1 liên tiếp đóng xa zone; 1 = luật của bản 7, 8

NHOM5 = ('zone', 'zone_gt', 'range', 'pha_range', 'thuan_ct', 'chua_hoi', 'khac')       # thứ tự xét; 'thieu_ung' gán sau (xem bang_review5)
VAO5 = ('pha_range', 'thuan_ct')                                                       # bối cảnh được vào
TEN5 = dict(pha_range='Phá range rồi retest', thuan_ct='Thuận cấu trúc', chua_hoi='Không vào: chưa có nhịp hồi rõ',
            thieu_ung='Không vào: nến xác nhận không có bóng, không có chuỗi', zone_gt='Không vào: zone đã thành vùng giá trị', range='Không vào: đang trong range',
            khac='Không vào: không có bối cảnh', zone='Tại zone còn hiệu lực (sổ zone M1 lo)')
MUC5 = ('pha_range', 'thuan_ct', 'chua_hoi', 'thieu_ung', 'zone_gt', 'range', 'khac')      # thứ tự mục trên trang và trong báo cáo


# ---------------------------------------------------------------- tín hiệu
@contextlib.contextmanager
def khung_goc():
    """Trong khối này bằng chứng "kiệt sức" và "test lại chuỗi" chỉ dùng khung gốc của dữ liệu (tf = 1 = chính nến M5 của D5). Ngoài khối,
    v2.TFS trở lại như cũ — các bản M1 không bị ảnh hưởng."""
    cu = v2.TFS
    v2.TFS = dict(cu, EXH=(1,), STKR=(1,))
    try:
        yield
    finally:
        v2.TFS = cu


def prep(D5):
    return v8.prep(D5)


def base5(D5, P5):
    with khung_goc():
        return v6.base6(D5, P5)


def co_ung(P):
    """-> (buy, sell): nến j có bóng phe thắng chạm thân hoặc chuỗi mất cân bằng (≥ 3 hàng) của phe thắng."""
    return np.asarray(P['wb'], bool) | np.asarray(P['zB'], bool), np.asarray(P['ws'], bool) | np.asarray(P['zS'], bool)


def p_ung(P):
    """Bảng nến để TÌM NẾN XÁC NHẬN của bóng trap khi bắt buộc có bóng / chuỗi ủng hộ. v8._xn8 đòi delta thuận lệnh ở mọi nến xác nhận (kể cả nến
    trap tự xác nhận) và chỉ dùng delta vào việc đó, nên xoá delta ở nến không có gì ủng hộ phía của delta = thêm đúng một điều kiện, và nến
    không đạt thì bộ máy tìm tiếp nến sau. Chuỗi mất cân bằng được coi ngang với bóng ở mọi chỗ v8 hỏi "có bóng phe thắng"."""
    b, s = co_ung(P)
    return dict(P, dl=np.where(np.where(P['dl'] > 0, b, s), P['dl'], 0), wb=b, ws=s, bb=b.astype(np.int64), bs=s.astype(np.int64))


def ung_vien(D5, P5, base, trap_kw, ung, **kw):
    """Mọi ứng viên như v8.cands8; ung: nến xác nhận của bóng trap tìm trên p_ung (bốn loại bằng chứng kia vốn đã đòi bóng / chuỗi — v6.cf6)."""
    C = v8.cands8(D5, P5, base, trap_kw=trap_kw, **kw)
    if not ung:
        return C
    B = v8.trap_c8(p_ung(P5), **trap_kw)
    return pd.concat([B, C[(C.kind != v8.iK('TRAPB')).to_numpy()]], ignore_index=True)


def signals5(D5, P5, mask, base=None, tu=TU_XN5, cap=S_CAP5, ar_cap=AR_CAP5, trap_kw=None, ung=UNG5, **kw):
    """Mọi tín hiệu M5 (chưa có bối cảnh) có nến xác nhận thuộc mask. Cột như v8.signals8, chỉ số nến là nến M5; tên bằng chứng ghi "M5".
    tu: cho nến trap tự xác nhận hay không; ung: nến xác nhận phải có bóng / chuỗi ủng hộ; cap: stop-loss tối đa (0 = bỏ cửa); ar_cap: mốc biên độ (0 = bỏ cửa); trap_kw, kw → v8.signals8."""
    tk = dict(dict(tu=bool(tu)), **(trap_kw or {}))
    with khung_goc():
        base = v6.base6(D5, P5) if base is None else base
        C = ung_vien(D5, P5, base, tk, ung, **{k: kw[k] for k in ('cv_back', 'kdl') if k in kw})
        S = v8.signals8(D5, P5, mask, C=C, base=base, rtz=False, cap=cap + EPS if cap else 0, ar_cap=ar_cap, **kw)
    assert not len(S) or (int(S.exh_tf.max()) <= 1 and int(S.stk_tf.max()) <= 1)
    S['ten'] = [t.replace(' M1', ' M5') for t in S.ten]
    return S


# ---------------------------------------------------------------- bối cảnh
def zt_rong(n, index):
    """Bảng zone rỗng cho bc.loi (zone của sổ này xét riêng trên nến M1)."""
    return pd.DataFrame(dict(z_id=np.full(n, -1, np.int64), z_lo=np.nan, z_hi=np.nan, z_label='', z_kind='', z_pierce=False, z_in=False, z_dist=np.nan),
                        index=index)


def zone_m1(D, D5, S5, N1, nlt=N_XA5):
    """Zone của từng tín hiệu M5, xét trên nến M1 bằng CHÍNH HÀM của sổ zone hiện hành (bc9.nhom9; nlt = 1 cho lại luật ghé zone của bản 7, 8):
    cụm nến đem xét = các nến M1 từ nến đầu của nến M5 đầu cụm tới nến cuối của nến M5 xác nhận.
    -> DataFrame cùng index với S5: các cột zv_* của bc9.nhom9 (zv_gt_tu là chỉ số nến M1), nhom9 / nhom9_ten (nhóm mà sổ zone xếp cho tín hiệu:
    'ngoai', 'zone', 'zone_sai', 'zone_gt') và tai_zone (đang ghé một zone, còn hiệu lực hay không)."""
    j5 = S5.i_sig.to_numpy(np.int64); k5 = np.minimum(S5.i_k0.to_numpy(np.int64), j5)
    S1 = pd.DataFrame(dict(side=S5.side.to_numpy(np.int64), i_k0=D5.a[k5], i_sig=D5.b[j5]), index=S5.index)
    V = bc9.nhom9(D, dict(h=D.h, l=D.l, c=D.c), S1, N1, nlt=nlt).rename(columns=dict(nhom='nhom9', nhom_ten='nhom9_ten'))
    V['tai_zone'] = V.zv_id.to_numpy(np.int64) >= 0
    return V


def nhom_cua(X, hoi=HOI5):
    """Cột nhom5 từ các cột tai_zone, zv_gt, in_rg, brk_rt_sau, pb, no_pb (xét theo thứ tự NHOM5)."""
    f = lambda k: np.asarray(X[k], bool)
    ct = f('pb') if hoi else f('pb') | f('no_pb')
    return np.select([f('tai_zone') & ~f('zv_gt'), f('zv_gt'), f('in_rg'), f('brk_rt_sau'), ct, f('no_pb')], NHOM5[:-1], NHOM5[-1]).astype(object)


def boi_canh5(D, D5, P5, S5, N5=None, N1=None, hoi=HOI5, nlt=N_XA5):
    """Bối cảnh của từng tín hiệu M5 -> DataFrame cùng index với S5: mọi cột của bc.loi đọc trên cấu trúc M5 và range đẹp M5 (cột zone của bc.loi
    để trống) + cột của zone_m1 + nhom5, nhom5_ten."""
    N5 = bc.Nguon(D5) if N5 is None else N5
    N1 = bc.Nguon(D) if N1 is None else N1
    j5 = S5.i_sig.to_numpy(np.int64); k5 = np.minimum(S5.i_k0.to_numpy(np.int64), j5)
    R = N5.rg(1)
    X = bc.loi(P5['h'], P5['l'], P5['c'], S5.side.to_numpy(np.int64), k5, j5, N5.st(K_T, 'P'), N5.st(K_BIG, 'P')['trend'], R, R, zt_rong(len(S5), S5.index),
               sess=D5.sess, s0=S5.s0.to_numpy(float))
    X = pd.DataFrame(X, index=S5.index)
    V = zone_m1(D, D5, S5, N1, nlt)
    for k in V.columns:
        X[k] = V[k].to_numpy()
    X['nhom5'] = nhom_cua(X, hoi)
    X['nhom5_ten'] = [TEN5[k] for k in X.nhom5]
    return X


# ---------------------------------------------------------------- chấm
def sang_m1(D5, S5):
    """Bảng tín hiệu M5 → bảng để chấm trên M1: i_sig = nến M1 cuối của nến M5 xác nhận, i_k0 = nến M1 đầu của nến M5 đầu cụm; giữ j5, k0_5."""
    S = S5.copy()
    j5 = S5.i_sig.to_numpy(np.int64); k5 = np.minimum(S5.i_k0.to_numpy(np.int64), j5)
    S['j5'], S['k0_5'] = j5, k5
    S['i_sig'], S['i_k0'] = D5.b[j5], D5.a[k5]
    return S


def cham5(D, D5, S5, cap=S_CAP5, max_bars=MAX_BARS5, gio_=True):
    """Chấm từng tín hiệu M5 trên nến M1 (trap.score): vào ở giá mở nến M1 kế nến xác nhận, đích 2R, phí 0,5 điểm, thoát sau max_bars nến M1
    hoặc hết phiên; stop-loss tính từ giá vào phải dưới cap. gio_: bỏ lệnh vào trong giờ cấm, đóng sớm lệnh vắt qua mốc (gio.ap)."""
    with warnings.catch_warnings():                       # trap.score thêm từng cột vào bảng rộng: pandas chỉ cảnh báo về tốc độ
        warnings.simplefilter('ignore', pd.errors.PerformanceWarning)
        T = trap.score(D, sang_m1(D5, S5), rr=v2.RR, max_bars=max_bars, one=False, smax=(cap + EPS) if cap else np.inf).copy()
    return T if gio_ is False else gio.ap(D, T, cost=trap.COST, **({} if gio_ is True else gio_))


def bang_review5(D, D5, P5=None, mask=None, N5=None, N1=None, gio_=True, tu=TU_XN5, ung=UNG5, hoi=HOI5, nlt=N_XA5, base=None, **kw):
    """-> (S, T).
    S: MỌI tín hiệu M5 có nến xác nhận thuộc mask (mặc định: giai đoạn học) kèm bối cảnh, kể cả tín hiệu tại zone còn hiệu lực (nhom5 = 'zone').
       Khi ung = True, thêm các tín hiệu chỉ có nếu bỏ điều kiện đó (nến xác nhận không có bóng lẫn chuỗi ủng hộ) mà bối cảnh thuộc VAO5:
       nhom5 = 'thieu_ung' (không vào; để người học soi).
    T: bảng đã chấm trên M1 của mọi dòng S có nhom5 khác 'zone', sắp theo (i_sig, side); lệnh số x trên trang là dòng x − 1 của T.
    tu, ung, hoi: ba công tắc ở đầu file; nlt → zone_m1; kw → signals5."""
    P5 = prep(D5) if P5 is None else P5
    mask = data.split_mask(D5, 'DEV') if mask is None else mask
    N5 = bc.Nguon(D5) if N5 is None else N5
    N1 = bc.Nguon(D) if N1 is None else N1
    base = base5(D5, P5) if base is None else base

    def mot(ung_):
        S = signals5(D5, P5, mask, base=base, tu=tu, ung=ung_, **kw)
        return pd.concat([S, boi_canh5(D, D5, P5, S, N5, N1, hoi, nlt)], axis=1)
    S = mot(ung)
    if ung:
        A = mot(False)
        co = set(zip(S.i_sig.tolist(), S.side.tolist()))
        moi = np.array([k not in co for k in zip(A.i_sig.tolist(), A.side.tolist())], bool)
        b, s_ = co_ung(P5); j = A.i_sig.to_numpy(np.int64)
        A = A[moi & ~np.where(A.side.values > 0, b[j], s_[j]) & A.nhom5.isin(VAO5).to_numpy()].copy()
        A['nhom5'] = 'thieu_ung'; A['nhom5_ten'] = TEN5['thieu_ung']
        S = pd.concat([S, A], ignore_index=True)
    S = S.sort_values(['i_sig', 'side'], kind='stable', ignore_index=True)
    T = cham5(D, D5, S[S.nhom5.values != 'zone'], gio_=gio_, **({'cap': kw['cap']} if 'cap' in kw else {}))
    return S, T.sort_values(['i_sig', 'side'], kind='stable', ignore_index=True)


def ban_m5(T):
    """Lệnh của sổ M5 trong bảng đã chấm: bối cảnh thuộc VAO5."""
    return T[T.nhom5.isin(VAO5).values]
