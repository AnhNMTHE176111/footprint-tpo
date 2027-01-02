# -*- coding: utf-8 -*-
"""Vòng 30 — đo SỔ M5: lệnh NGOÀI ZONE tìm setup trên nến M5 (m5.py + m5d.py). SPEC-M5.md. CHỈ NQ, CHỈ giai đoạn học (18/06 – 16/10/2026).
Chỉ đo: không dòng nào ở đây là luật đã kiểm định.
    python r30_m5.py              # ghi out/m5_do.txt (khoảng một phút)

Mỗi mục là một hàm muc_…(K) trả về bảng / dict để test gọi lại; bao_cao() chỉ ghép chữ. K = nguon() giữ dữ liệu, cấu trúc, range và bảng lệnh.
Dòng số đo dùng rv.line trên dữ liệu M1 (i_sig của bảng đã chấm là chỉ số nến M1).

CA = 23 setup M1 ngày 18 – 19/06 mà người học đã chấm đúng hoặc chỉ ra là lệnh bỏ lỡ; nguồn: các file nhan-xet-lenh-*.csv ở gốc repo (trang bản 4,
  bản 5 và 11 lệnh thua đầu). Chép nguyên từ lần đối chiếu đầu tiên: (giờ VN của nến xác nhận M1, phía, ghi chú)."""
import contextlib
import os
import sys
import types
import warnings

import numpy as np
import pandas as pd
warnings.simplefilter('ignore')
import bc
import bong
import m5
import m5d
import r27_ban7 as r27
import r28_ban8 as r28
import rv
import trap
import v2
import v8
import ve_v8
from trap import data
HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, 'out', 'm5_do.txt')
HET_HOC = pd.Timestamp('2026-10-17')                     # mọi nến dùng để đo phải trước mốc này

CA = (('2026-06-18 14:06', -1, 'trap 14:05, nến −25'), ('2026-06-18 14:18', 1, 'bản 4 lệnh 2, vào đúng'), ('2026-06-18 15:05', 1, 'trap sell 15:02, xác nhận 15:05'),
      ('2026-06-18 15:13', -1, 'trap 15:10, xác nhận 15:13'), ('2026-06-18 16:02', 1, 'trap 15:57, xác nhận 16:02'), ('2026-06-18 17:47', 1, 'bản 4 lệnh 7, vào đúng'),
      ('2026-06-18 18:12', 1, 'trap sell 18:11, nến +31'), ('2026-06-18 18:31', 1, 'bản 4 lệnh 9, vào đúng'), ('2026-06-18 19:19', 1, 'bản 4 lệnh 10, vào đúng'),
      ('2026-06-18 19:59', -1, 'trap buy 19:58'), ('2026-06-18 20:05', 1, 'trap sell 20:04, nến +59'), ('2026-06-18 20:33', -1, 'trap buy 20:30, xác nhận 20:33'),
      ('2026-06-18 21:00', 1, 'trap 20:58 + phân kỳ 20:44 / 20:58'), ('2026-06-18 21:26', -1, 'trap buy 21:24, xác nhận 21:26'),
      ('2026-06-18 21:49', -1, 'bản 5 lệnh 32, vào ngay 21:49'), ('2026-06-18 22:14', -1, 'trap 22:11 + phân kỳ, xác nhận 22:14'),
      ('2026-06-18 22:47', 1, 'trap sell 22:46 + phân kỳ, xác nhận 22:47'), ('2026-06-18 23:44', -1, 'bản 5 lệnh 46, vào từ 23:44'),
      ('2026-06-19 02:27', -1, 'bản 5 lệnh 51, vào từ 02:27'), ('2026-06-19 02:35', 1, 'bản 5 lệnh 53, vào đúng'), ('2026-06-19 03:33', -1, 'bản 5 lệnh 57, vào đúng'),
      ('2026-06-19 05:44', 1, 'bản 5 lệnh 61, vào luôn 05:44'), ('2026-06-19 06:51', -1, 'bản 5 lệnh 68, vào đúng'))
V1 = dict(tu=False, ung=False, cap=29.75)                 # luật vòng 1: không tự xác nhận, không bắt buộc bóng / chuỗi, stop-loss dưới 30 điểm
MOC_M1 = dict(pha_range=42, thuan_ct=1578, zone_gt=283, range=518, khac=1707)          # số lệnh từng mục ngoài zone trên trang bản 8 (ảnh người học gửi)
TEN_M1 = dict(pha_range='Phá range rồi retest', thuan_ct='Thuận cấu trúc', zone_gt='Không vào: zone đã thành vùng giá trị', range='Không vào: đang trong range',
              khac='Không vào: không có bối cảnh')
PHIEN = (('phiên Á (18:00 – 03:00 New York = 05:00 – 14:00 giờ VN)', 0, 540), ('phiên Âu (03:00 – 09:30 New York = 14:00 – 20:30 giờ VN)', 540, 930),
         ('phiên Mỹ (09:30 – 17:00 New York = 20:30 – 04:00 giờ VN)', 930, 1440))


# ================================================================ công cụ
def chi_giai_doan_hoc(D, T):
    """Chặn mọi bảng có nến (tín hiệu, vào, thoát) sau ngày 16/10/2026 hoặc ngoài mặt nạ DEV. Trả lại chính T."""
    if len(T):
        i = T.i_sig.to_numpy(np.int64)
        assert data.split_mask(D, 'DEV')[i].all(), 'có tín hiệu ngoài giai đoạn học'
        cuoi = max(int(T[k].max()) for k in ('i_sig', 'i_exit_p', 'i_exit_o') if k in T)
        assert pd.Timestamp(int(D.t[cuoi]), unit='s') < HET_HOC, 'có nến của giai đoạn 2'
    return T


def mot_lenh(T):
    """Mỗi lúc chỉ giữ một lệnh: đi theo thứ tự vào lệnh, bỏ lệnh có nến vào ≤ nến thoát (kịch bản xấu) của lệnh đang giữ. -> mặt nạ theo dòng của T."""
    giu, ban = np.zeros(len(T), bool), -1
    vao, ra = T.i_fill.to_numpy(np.int64), T.i_exit_p.to_numpy(np.int64)
    for x in np.argsort(vao, kind='stable'):
        if vao[x] > ban:
            giu[x], ban = True, ra[x]
    return giu


def chia(x, moc):
    """Chia một biến thành các khoảng [moc[i], moc[i+1]) -> danh sách (cận dưới, cận trên, mặt nạ). Giá trị NaN không thuộc khoảng nào."""
    x = np.asarray(x, float)
    with np.errstate(invalid='ignore'):
        return [(a, b, (x >= a) & (x < b)) for a, b in zip(moc[:-1], moc[1:])]


@contextlib.contextmanager
def doi_kt(k):
    """Gán tạm m5.K_T (hệ số của cấu trúc giao dịch), ra khỏi khối thì trả lại."""
    cu = m5.K_T
    m5.K_T = float(k)
    try:
        yield
    finally:
        m5.K_T = cu


def dong(K, T, ten):
    """rv.line, bỏ các cột trùng ý để dòng khỏi quá dài."""
    r = rv.line(K.B, chi_giai_doan_hoc(K.D, T), ten)
    for k in ('wr_sure', 'wr_hi', 'R_hi', 'het_gio'):
        r.pop(k, None)
    return r


def in_bang(rows):
    """rv.table, ô không có số (mẫu quá ít) để trống."""
    return '\n'.join(x.rstrip() for x in rv.table(rows).replace('NaN', '   ').replace('+nan..+nan', ' ' * 10).split('\n'))


def bang(K, ds):
    return in_bang([dong(K, T, ten) for ten, T in ds])


def ngan(K, ten, T):
    """Dòng ngắn của bảng độ nhạy."""
    if not len(T):
        return dict(nhom=ten, n=0)
    chi_giai_doan_hoc(K.D, T)
    return dict(nhom=ten, n=len(T), per_day=len(T) / K.B.days, wr_lo=(T.res_p == 1).mean(), R_lo=T.R_p.mean(), R_90='%+.2f..%+.2f' % rv.boot(K.D, T))


def nguon():
    """Dữ liệu + cấu trúc / range dựng một lần + các bảng lệnh dùng ở nhiều mục."""
    D = data.load('NQ'); D5 = m5d.load(D); P5 = m5.prep(D5)
    m1, m = data.split_mask(D, 'DEV'), data.split_mask(D5, 'DEV')
    ses = np.unique(D.sess[m1])
    K = types.SimpleNamespace(D=D, D5=D5, P5=P5, m1=m1, m=m, B=types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), N1=bc.Nguon(D), N5=bc.Nguon(D5),
                              base=m5.base5(D5, P5))
    K.chay = lambda **kw: m5.bang_review5(D, D5, P5, m, N5=K.N5, N1=K.N1, base=K.base, **kw)
    K.S, K.T = K.chay()
    chi_giai_doan_hoc(D, K.T)
    K.P = v8.prep(D)
    K.S8, K.T8 = v8.bang_review(D, K.P, m1, K.N1)
    return K


# ================================================================ 1. dữ liệu
def muc_du_lieu(K):
    """Đếm trong giai đoạn học -> dict khung → (số nến, % nến có chấm đặc, số chấm, số vòng lệnh lớn, số range đẹp, số lần phá cấu trúc, trong đó CHoCH,
    ar_moc = mốc biên độ đứng ngoài của khung, ar_hiem = % số nến có biên độ trung bình 20 nến từ mốc đó, ar_30 = như vậy với mốc của M1,
    rong_tv = biên độ trung vị của một nến, điểm)."""
    out = {}
    for ten, D, N, m, P, moc in (('M1', K.D, K.N1, K.m1, K.P, v8.AR_CAP), ('M5', K.D5, K.N5, K.m, K.P5, m5.AR_CAP5)):
        ar = P['ar20'][m]
        G = bong.load(D); nd, nb = np.diff(G['dot_ptr'])[m], np.diff(G['big_ptr'])[m]
        R, Q = N.rg(1)['ranges'], N.st(m5.K_T, 'P')['breaks']
        q = m[Q.j.values]
        out[ten] = dict(nen=int(m.sum()), co_cham=100 * (nd > 0).mean(), cham=int(nd.sum()), vong=int(nb.sum()), rg=int(m[R.birth.values].sum()), pha=int(q.sum()),
                        choch=int((q & (Q.kind.values == bc.cau_truc.CHOCH)).sum()), ar_moc=float(moc), ar_hiem=100 * float((ar >= moc).mean()),
                        ar_30=100 * float((ar >= v8.AR_CAP).mean()), rong_tv=float(np.median((D.h - D.l)[m])))
    return out


# ================================================================ 2. mốc so sánh M1
def muc_moc_m1(K):
    """Các mục ngoài zone của trang bản 8 (nến M1) -> danh sách (tên, bảng lệnh); số lệnh phải đúng như trang."""
    ds = [(ten, K.T8[(K.T8.nhom == k).values]) for k, ten in TEN_M1.items()]
    assert {k: len(T) for k, (_, T) in zip(TEN_M1, ds)} == MOC_M1, 'mốc M1 lệch trang bản 8'
    return [('M1: hai mục được vào ngoài zone', K.T8[K.T8.nhom.isin(m5.VAO5).values])] + [('    ' + t, T) for t, T in ds]


# ================================================================ 3, 4. bảng chính và hiệu ứng từng thay đổi
def muc_bang_chinh(K):
    """-> danh sách (tên, bảng lệnh được vào): luật vòng 1 rồi thêm dần ba điều người học dặn ngày 02/01/2027."""
    return [(ten, m5.ban_m5(K.chay(**dict(V1, **kw))[1])) for ten, kw in (
        ('vòng 1 (119 lệnh)', {}), ('+ nến xác nhận phải có bóng / chuỗi', dict(ung=True)), ('+ nến trap được tự xác nhận', dict(ung=True, tu=True)),
        ('+ stop-loss tới 40 điểm = SỔ M5', dict(ung=True, tu=True, cap=m5.S_CAP5)))]


def theo_thang(D, T):
    """Số đo theo tháng (giờ VN của nến xác nhận) -> DataFrame thang, n, cham_tp (số lệnh thắng = chạm đích), wr_lo, R_lo, R_tong."""
    return pd.DataFrame([dict(thang=k, n=len(x), cham_tp=int((x.res_p == 1).sum()), wr_lo=(x.res_p == 1).mean(), R_lo=x.R_p.mean(), R_tong=x.R_p.sum())
                         for k, x in T.groupby(thang_vn(D.t[T.i_sig.to_numpy(np.int64)]))])


def thang_vn(t):
    """Mốc giây UTC -> mảng chuỗi 'mm/yyyy' theo giờ VN."""
    return pd.to_datetime(np.asarray(t, np.int64) + 7 * 3600, unit='s').strftime('%m/%Y').to_numpy()


def thang_phu(D, m1, D5, m, T0):
    """Bối cảnh cho bảng theo tháng -> DataFrame thang, phien (số phiên; mỗi phiên tính vào tháng của nến M1 đầu tiên của nó trong mặt nạ m1),
    nen_m5_tv (biên độ trung vị của một nến M5 trong mặt nạ m, điểm), bo_tran (số lệnh của bảng T0 = sổ khi bỏ trần stop-loss)."""
    i1 = np.flatnonzero(m1)
    dau = i1[np.unique(D.sess[i1], return_index=True)[1]]
    X = pd.DataFrame(dict(phien=pd.Series(thang_vn(D.t[dau])).value_counts(), nen_m5_tv=pd.Series((D5.h - D5.l)[m]).groupby(thang_vn(D5.t[m])).median(),
                          bo_tran=pd.Series(thang_vn(D.t[T0.i_sig.to_numpy(np.int64)])).value_counts()))
    return X.sort_index().fillna(dict(phien=0, bo_tran=0)).astype(dict(phien=int, bo_tran=int)).rename_axis('thang').reset_index()


def bang_thang(K, A, T0):
    """Ghép thang_phu với theo_thang của sổ A -> DataFrame thang, phien, nen_m5_tv, bo_tran, n, cham_tp, wr_lo, R_lo, R_tong (tháng không có lệnh: n = 0)."""
    X = thang_phu(K.D, K.m1, K.D5, K.m, T0).merge(theo_thang(K.D, A), on='thang', how='outer').sort_values('thang').reset_index(drop=True)
    for k in ('phien', 'bo_tran', 'n', 'cham_tp'):
        X[k] = X[k].fillna(0).astype(int)
    return X


def khoa(T):
    return list(zip(T.i_sig.tolist(), T.side.tolist()))


def tru(A, B):
    """Các lệnh của A không có trong B (so theo nến xác nhận + phía)."""
    k = set(khoa(B))
    return A[[x not in k for x in khoa(A)]]


def muc_hieu_ung(K, bon):
    """bon = muc_bang_chinh(K). -> danh sách (tên, bảng lệnh) mà từng thay đổi loại ra / thêm vào, hai nửa của sổ theo cách xác nhận, và nlt = 1."""
    a, b, c, d = (T for _, T in bon)
    nlt1 = m5.ban_m5(K.chay(nlt=1)[1]); tu = d.tu_xn.to_numpy(bool)
    return [('bắt buộc bóng / chuỗi: lệnh mất đi', tru(a, b)), ('bắt buộc bóng / chuỗi: lệnh mới (chờ được nến sau)', tru(b, a)),
            ('cho tự xác nhận: lệnh mất đi', tru(b, c)), ('cho tự xác nhận: lệnh mới', tru(c, b)), ('stop-loss tới 40 điểm: lệnh mất đi', tru(c, d)), ('stop-loss tới 40 điểm: lệnh mới', tru(d, c)),
            ('trong sổ: vào ngay tại nến trap', d[tu]), ('trong sổ: có nến sau xác nhận', d[~tu]),
            ('luật zone 1 nến (bản 7, 8) thay cho 3 nến: cả sổ', nlt1), ('    lệnh chỉ có với luật 1 nến', tru(nlt1, d)), ('    lệnh chỉ có với luật 3 nến', tru(d, nlt1))]


# ================================================================ 5. độ nhạy
def muc_do_nhay(K):
    """Mỗi lần đổi MỘT tham số, giữ nguyên phần còn lại -> danh sách (tên, bảng lệnh được vào). Dòng có ← là giá trị đang dùng."""
    vao = lambda **kw: m5.ban_m5(K.chay(**kw)[1])
    dau = lambda a, b: '  ← đang dùng' if a == b else ''
    chu = lambda x: f'{x:g}' if x else 'bỏ'
    out = [(f'stop-loss tối đa {chu(x)}{dau(x, m5.S_CAP5)}', vao(cap=x)) for x in (20, 25, 30, 40, 50, 0)]
    out += [(f'mốc biên độ 20 nến M5 {chu(x)}{dau(x, m5.AR_CAP5)}', vao(ar_cap=x)) for x in (30, 48, 64, 80, 0)]
    for x in (2, 3, 4):
        with doi_kt(x):
            out.append((f'hệ số cấu trúc {x}{dau(x, 3)}', vao()))
    S = K.S[(K.S.nhom5 != 'zone').values]
    out += [(f'giữ tối đa {x} nến M1{dau(x, m5.MAX_BARS5)}', m5.ban_m5(m5.cham5(K.D, K.D5, S, max_bars=x))) for x in (240, 600, 1200)]
    out += [('thuận cấu trúc không đòi nhịp hồi (hoi = False)', vao(hoi=False)), ('râu phía đóng cửa nến xác nhận ≤ 1/3 cả ở bóng trap', vao(trap_kw=dict(wick=1 / 3))), ('bỏ nến xác nhận mạnh (manh = False)', vao(trap_kw=dict(manh=False))),
            ('stop-loss sau râu như bản 7 (slb = False)', vao(trap_kw=dict(slb=False)))]
    out += [(f'chờ nến xác nhận tối đa {x} nến M5{dau(x, v8.G_TRAP)}', vao(trap_kw=dict(G=x))) for x in (2, 3, 5, 8)]
    out += [(f'rời zone: {x} nến M1 đóng xa{dau(x, m5.N_XA5)}', vao(nlt=x)) for x in (1, 3)]
    return out


def muc_tran_sl(K):
    """Bỏ trần stop-loss (cap = 0), giữ mọi thứ khác -> (T0 = bảng lệnh được vào, bo = các lệnh của T0 không có trong sổ M5 = lệnh mà trần loại ra,
    q = mặt nạ trên T0: stop-loss lúc vào trên m5.S_CAP5 điểm). Trần xét khoảng cách từ giá ĐÓNG nến xác nhận nên bo rộng hơn q một chút."""
    T0 = m5.ban_m5(K.chay(cap=0)[1])
    return T0, tru(T0, m5.ban_m5(K.T)), T0.s.to_numpy(float) > m5.S_CAP5


# ================================================================ 6. lát cắt
def phut_phien(D, i):
    """Phút kể từ 18:00 giờ New York của nến M1 i."""
    return (m5.gio.phut_ny(D.t[np.asarray(i, np.int64)]) - 1080) % 1440


def sl_da_cham(K, T):
    """Stop-loss sau bóng trap đã bị một nến M5 sau nến trap (tới hết nến xác nhận) chạm qua trước khi vào (ve_v8.sl_cham, chỉ số nến M5)."""
    return ve_v8.sl_cham(K.P5, T.assign(i_sig=T.j5))


def muc_lat_cat(K, A):
    """A = lệnh của sổ M5. -> danh sách (tên nhóm lát cắt, phủ kín, [(tên, mặt nạ)]); phủ kín = các lát không chồng nhau và cộng lại đủ A."""
    u, big, cham = phut_phien(K.D, A.i_fill.values), A.big.values, sl_da_cham(K, A)
    c = lambda k: A[k].to_numpy(bool)
    tr, kc = c('is_trap'), (A.j5 - A.k_TRAPB).to_numpy(np.int64)                # số nến M5 từ nến có bóng trap (gần nhất) tới nến xác nhận
    return [('cấu trúc lớn', True, [('thuận', big > 0), ('ngược', big < 0), ('chưa rõ', big == 0)]),
            ('bằng chứng (một lệnh có thể có nhiều loại)', False, [('bóng trap', c('is_trap')), ('phân kỳ CVD: giá phá đỉnh / đáy cũ, CVD không phá', c('is_div1')),
             ('phân kỳ CVD: lực mạnh hơn mà giá không qua đỉnh / đáy cũ', c('is_div2')), ('kiệt sức', c('is_exh')), ('hấp thụ', c('is_abs')), ('test lại chuỗi mất cân bằng', c('is_stk'))]),
            ('lần phá cấu trúc gần nhất', True, [('sau CHoCH', A.ct_pha.values == 'CHoCH'), ('sau BOS', A.ct_pha.values == 'BOS'),
             ('không thuận cấu trúc (chỉ có phá range)', A.ct_pha.values == '')]),
            ('cỡ stop-loss (điểm)', True, [(f'{a:g} – {min(b, m5.S_CAP5):g}', q) for a, b, q in chia(A.s, (0, 10, 20, 30, 40.01))]),
            ('phiên của nến vào', True, [(ten, (u >= a) & (u < b)) for ten, a, b in PHIEN]),
            ('stop-loss đã bị chạm qua trước khi vào', True, [('đã bị chạm', cham), ('chưa bị chạm', ~cham)]),
            ('nến xác nhận đến sau nến có bóng trap mấy nến M5', True, [('ngay tại nến trap', tr & (kc == 0)), ('liền sau (1 nến)', tr & (kc == 1)), ('cách 2 nến', tr & (kc == 2)), ('cách từ 3 nến', tr & (kc >= 3)),
             ('lệnh không có bóng trap', ~tr)]),
            ('độ sâu nhịp hồi (0 = ở đỉnh / đáy nhịp, 1 = chạm mốc bảo vệ)', True, [(f'{a:g} – {min(b, 1):g}', q) for a, b, q in chia(A.pb_depth, (0, .382, .618, .8, 1.01))]
             + [('chưa có nhịp hồi (chỉ vào nhờ phá range)', ~np.isfinite(A.pb_depth.values.astype(float)))])]


# ================================================================ 7. đối chiếu với nhận xét
def nen_m5(D, D5, s):
    """'2026-06-18 14:06' (giờ VN) -> chỉ số nến M5 chứa phút đó."""
    return int(D5.m1_of[r27.nen(D, s)])


def doi_chieu_ca(D, D5, S, ca=CA):
    """Với từng ca: dòng đầu tiên của S (chỉ số nến M5) cùng phía, xác nhận ở nến M5 chứa phút đó hoặc nến M5 kế tiếp; −1 nếu không có."""
    j, sd = S.i_sig.to_numpy(np.int64), S.side.to_numpy(np.int64)
    out = []
    for s, p, _ in ca:
        k = nen_m5(D, D5, s)
        x = np.flatnonzero((sd == p) & (j >= k) & (j <= k + 1))
        out.append(int(x[0]) if len(x) else -1)
    return out


def muc_doi_chieu(K):
    """-> danh sách (tên bộ tín hiệu, S, kết quả doi_chieu_ca). Tín hiệu chưa xét bối cảnh."""
    f = lambda **kw: m5.signals5(K.D5, K.P5, K.m, base=K.base, **kw)
    bo = dict(cap=0, ar_cap=0, s_max=0)
    ds = [('bỏ cửa stop-loss, cửa biên độ và điều kiện bóng / chuỗi', f(ung=False, **bo)), ('bỏ cửa stop-loss và cửa biên độ', f(**bo)), ('tín hiệu của sổ M5', f())]
    return [(ten, S, doi_chieu_ca(K.D, K.D5, S)) for ten, S in ds]


def rau_trap(P, k, side):
    """(râu phía có bóng trap, biên độ) của nến k: lệnh sell → râu trên, lệnh buy → râu dưới."""
    o, h, l, c = (P[x][k] for x in 'ohlc')
    return np.where(np.asarray(side) < 0, h - np.maximum(o, c), np.minimum(o, c) - l), h - l


def muc_rau(K):
    """Râu nến trap M1 xa nhất ở các lệnh bóng trap người học đã chấm đúng / chỉ ra. -> (bảng từng lệnh, các ca không phải bóng trap / không có tín
    hiệu, tỉ lệ % MỌI tín hiệu bóng trap M1 có râu dưới 1/4 biên độ)."""
    ds = list(dict.fromkeys(list(r28.DUNG) + [(s, sd) for s, sd, *_ in r27.BO_LO] + [(s, sd) for s, sd, w, *_ in r28.CA if w == 'zone']))
    S, P = K.S8, K.P
    vt = {k: x for x, k in enumerate(khoa(S))}
    rows, bo = [], []
    for s, sd in ds:
        x = vt.get((r27.nen(K.D, s), sd), -1)
        if x < 0 or not S.is_trap.values[x]:
            bo.append((s, sd, 'không có tín hiệu' if x < 0 else 'không phải bóng trap')); continue
        w = S.iloc[x]
        r, bd = rau_trap(P, int(w.k0_TRAPB), sd)
        rows.append(dict(lenh=s[5:], phia='buy' if sd > 0 else 'sell', rau=float(r), bien_do=float(bd), rau_tren_bien_do=float(r / bd), rau_tren_ar20=float(r / w.ar20), tu_xn=bool(w.tu_xn)))
    St = S[S.is_trap.values]
    r, bd = rau_trap(P, St.k0_TRAPB.to_numpy(np.int64), St.side.values)
    return pd.DataFrame(rows), bo, 100 * float((r / np.maximum(bd, 1e-9) < .25).mean())


# ================================================================ báo cáo
def bao_cao(K=None):
    """Toàn bộ nội dung của out/m5_do.txt (một chuỗi, chưa có dấu xuống dòng cuối)."""
    K = nguon() if K is None else K
    D, D5, S, T = K.D, K.D5, K.S, K.T
    A = m5.ban_m5(T)
    ngay = lambda i: pd.Timestamp(int(D.t[i]) + 7 * 3600, unit='s').strftime('%d/%m/%Y')
    out = [f'SỔ M5 = LỆNH NGOÀI ZONE, SETUP TÌM TRÊN NẾN M5, CHẤM TRÊN NẾN M1. NQ, giai đoạn học: {K.B.days} phiên ({ngay(np.flatnonzero(K.m1)[0])} – 16/10/2026). R:R 1:2, phí {trap.COST} điểm, '
           'mỗi tín hiệu một lệnh (trừ dòng ghi khác).',
           'wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; nua_dau / nua_sau = hai nửa giai đoạn học; R_90 = khoảng 90 % của R (bốc lại theo phiên, '
           'trống nếu dưới 20 lệnh); thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           'Mọi con số đo trên chính giai đoạn đã dùng để chọn luật: chưa có gì ở đây là kiểm định.']

    X = muc_du_lieu(K)
    out += [f'\n1. DỮ LIỆU ({K.B.days} phiên của giai đoạn học)',
            '   Nến M5 gộp từ nến M1 nên ít hơn năm lần; chấm đặc, vòng lệnh lớn, range và cấu trúc đều dựng lại trên nến M5. Ít range và ít lần phá cấu trúc hơn = bối cảnh ít đổi hơn.']
    for ten, x in X.items():
        out.append(f'   {ten}: {x["nen"]:6d} nến · {x["co_cham"]:4.1f} % số nến có chấm đặc ({x["cham"]} chấm) · {x["vong"]:4d} vòng lệnh lớn · {x["rg"]:3d} range đẹp · {x["pha"]:4d} lần phá cấu trúc '
                   f'(CHoCH {x["choch"]}, BOS {x["pha"] - x["choch"]})')
    a, b = X['M1'], X['M5']
    out.append(f'   Một nến thường rộng (trung vị) {a["rong_tv"]:.2f} điểm ở M1, {b["rong_tv"]:.2f} điểm ở M5. Biên độ trung bình 20 nến từ mốc đứng ngoài: M1 từ {a["ar_moc"]:g} điểm = '
               f'{a["ar_hiem"]:.1f} % số nến; M5 từ {b["ar_moc"]:g} điểm = {b["ar_hiem"]:.1f} % số nến (nếu giữ mốc {a["ar_moc"]:g} điểm trên M5: {b["ar_30"]:.1f} %).')

    out += ['\n2. MỐC SO SÁNH: CÁC MỤC NGOÀI ZONE CỦA TRANG BẢN 8 TRÊN NẾN M1',
            '   Số lệnh từng mục đúng như trên trang bản 8. Đây là cách tìm lệnh ngoài zone mà sổ M5 thay thế.', bang(K, muc_moc_m1(K))]

    bon = muc_bang_chinh(K)
    giu = mot_lenh(A)
    T0, bo, q = muc_tran_sl(K)
    out += ['\n3. BẢNG CHÍNH',
            '   Luật vòng 1 rồi thêm dần ba điều người học dặn ngày 02/01/2027 (chỉ tính lệnh được vào: phá range rồi retest + thuận cấu trúc), rồi sổ M5 theo từng mục. Mục ghi "Không vào" chỉ để soi, không phải lệnh.',
            bang(K, bon + [('    ' + m5.TEN5[k], T[(T.nhom5 == k).values]) for k in m5.MUC5] + [('SỔ M5, mỗi lúc chỉ giữ một lệnh', A[giu])]),
            '   Sổ M5 theo từng tháng (giờ VN; phien = số phiên của tháng; nen_m5_tv = biên độ trung vị một nến M5, điểm; bo_tran = số lệnh nếu bỏ trần stop-loss; n = số lệnh của sổ; '
            'cham_tp = số lệnh thắng; R_tong = tổng R của tháng):', bang_thang(K, A, T0).round(3).to_string(index=False)]

    ns = S.nhom5.value_counts()
    out += ['\n4. HIỆU ỨNG TỪNG THAY ĐỔI',
            '   Mỗi thay đổi bỏ đi và thêm vào những lệnh nào, thêm dần theo thứ tự của bảng chính.', bang(K, muc_hieu_ung(K, bon)),
            f'   Tín hiệu M5 đang ở một zone còn hiệu lực, nhường cho sổ zone trên M1 (không chấm ở đây): {ns["zone"]} trên {len(S)} tín hiệu.']

    out += ['\n5. ĐỘ NHẠY — mỗi lần đổi MỘT tham số',
            '   Xem kết quả có phụ thuộc vào một con số chọn khéo hay không; không dùng bảng này để chọn lại tham số.',
            in_bang([ngan(K, ten, x) for ten, x in muc_do_nhay(K)]),
            f'   Trần stop-loss {m5.S_CAP5:g} điểm loại những lệnh nào: bỏ trần thì có {len(T0)} lệnh, stop-loss trung vị {np.median(T0.s):.2f} điểm, {100 * q.mean():.1f} % số lệnh có stop-loss lúc vào trên '
            f'{m5.S_CAP5:g} điểm.',
            in_bang([ngan(K, ten, x) for ten, x in (('lệnh mà trần loại ra (có khi bỏ trần, không có trong sổ)', bo), (f'    trong đó stop-loss lúc vào trên {m5.S_CAP5:g} điểm', T0[q]))])]

    out += [f'\n6. LÁT CẮT CỦA SỔ M5 ({len(A)} lệnh)', '   CHỈ ĐỂ THEO DÕI, KHÔNG PHẢI LUẬT: chia nhỏ thì mỗi ô vài chục lệnh, chênh lệch giữa các ô phần lớn là ngẫu nhiên.']
    for ten, _, ds in muc_lat_cat(K, A):
        out += [f'   {ten}:', in_bang([ngan(K, t, A[q]) for t, q in ds])]

    dc = muc_doi_chieu(K)
    out += ['\n7. ĐỐI CHIẾU VỚI NHẬN XÉT CỦA NGƯỜI HỌC',
            f'   (i) {len(CA)} setup M1 ngày 18 – 19/06 người học đã chấm đúng hoặc chỉ ra: bộ máy M5 có tín hiệu cùng phía ở nến M5 chứa phút đó hoặc nến M5 kế tiếp không (chưa xét bối cảnh).']
    out += [f'       {ten}: {sum(x >= 0 for x in kq)} / {len(CA)}' for ten, _, kq in dc]
    _, S0, kq = dc[0]
    for (s, sd, ghi), x in zip(CA, kq):
        w = S0.iloc[x] if x >= 0 else None
        out.append(f'       {s[5:]} {"buy " if sd > 0 else "sell"} {ghi:42s} ' + ('—' if w is None else
                   f'nến M5 {pd.Timestamp(int(D5.t[int(w.i_sig)]) + 7 * 3600, unit="s"):%H:%M} · {w.ten} · stop-loss {w.s0:.2f} điểm'))
    out.append('       Nghĩa là sổ M5 KHÔNG thay được các setup M1 này: phần lớn không thành tín hiệu trên nến M5, phần còn lại có stop-loss quá mức tối đa.' if not any(x >= 0 for x in dc[-1][2])
               else '       Một phần setup M1 có tín hiệu M5 tương ứng.')
    R, bo, ti_le = muc_rau(K)
    ngan_ = int((R.rau_tren_bien_do < .25).sum())
    out += ['   (ii) Râu của nến trap ở các lệnh bóng trap M1 người học đã chấm đúng hoặc chỉ ra là lệnh bỏ lỡ (rau, bien_do tính bằng điểm):', R.round(2).to_string(index=False),
            '       Không tính: ' + ', '.join(f'{s[5:]} {"buy" if sd > 0 else "sell"} ({t})' for s, sd, t in bo) + '.',
            f'       {ngan_} / {len(R)} lệnh có râu ngắn hơn 1/4 biên độ nến (trong mọi tín hiệu bóng trap M1: {ti_le:.1f} %) → KHÔNG thêm luật "râu phải dài".']

    lo, hi = rv.boot(D, A)
    out += ['\n8. GHI CHÚ',
            f'   · Luật nhịp hồi rõ được chọn SAU KHI đã xem số trên chính {K.B.days} phiên này; ba điều thêm ở vòng 2 là lời dặn của người học, không chọn theo số.',
            f'   · Khoảng 90 % của R mỗi lệnh của sổ M5 là {lo:+.2f}..{hi:+.2f}' + (', còn chứa 0: chưa phân biệt được với ngẫu nhiên.' if lo <= 0 <= hi else '.'),
            '   · Giai đoạn 2 (từ 19/10/2026) chưa mở với sổ này; file này không chấm, không in tín hiệu nào của giai đoạn đó.',
            '   · Muốn kiểm định cần dữ liệu NQ mới sau ngày 11/12/2026.']
    return '\n'.join(out)


def main():
    s = bao_cao()
    with open(FILE, 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(f'đã ghi {FILE} ({len(s.splitlines())} dòng)')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
