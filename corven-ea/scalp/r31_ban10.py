# -*- coding: utf-8 -*-
"""Vòng 31 — đo BẢN 10 (v10.py + bc10.py), sửa theo nhan-xet-lenh-v9-vong1.csv. SPEC-BAN10.md. CHỈ NQ, CHỈ giai đoạn học, CHỈ lệnh tại zone.
Chỉ đo: không dòng nào ở đây là luật đã kiểm định.
    python r31_ban10.py           # ghi out/ban10_do.txt (khoảng một phút)

Bảng lệnh = v10.bang_review(D, P, m): số thứ tự lệnh = số dòng của bảng đó + 1 (trùng với trang out/xem_lenh_v10.html).
DOI_CHIEU = MỌI lệnh tại zone người học đã nhận xét ở bốn vòng có zone: các dòng của r29_ban9.DOI_CHIEU (trang bản 6, 7, 8; dòng nào nhận xét mới đổi
  kết luận thì lấy nhận xét mới — bảng DOI) và các dòng mới của trang bản 9 (MOI). Cách đọc một dòng: xem r29_ban9.py.
NGAY_MOI = nến đầu của phiên 18/08/2026: từ đó trở đi người học chưa chấm lệnh nào, nên mọi bảng đều tách "ngày đã nhận xét" và "ngày chưa nhận xét";
  cột thứ hai mới nói được luật có chạy ngoài những ca dùng để viết ra nó hay không."""
import os, sys, types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import bc, bc9, bc10, trap, v6, v10
import r29_ban9 as r29
from r1_mo_sl import dedup
from r27_ban7 import nen, bang, hieu
from r28_ban8 import lech, kq
from trap import data
HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, '..', '..', 'nhan-xet-lenh-v9-vong1.csv')
NGAY_MOI = '2026-08-18 05:05'

# nhận xét mới đổi kết luận của dòng cũ: (nến xác nhận, phía) cũ -> dòng mới
DOI = {
    ('2026-07-01 21:36', 1): ('2026-07-01 21:36', 1, 'vao', 1, dict(trap=True, sl=30213.50), 'lệnh 742 bản 7 = 3 bản 9',
                              '"entry ngay nến 21h36… Sl đặt dưới bóng trap"; "Vào đúng"; stop-loss nay sát giá chấm bóng (30213,75)'),
    ('2026-07-01 22:10', 1): ('2026-07-01 22:12', 1, 'vao', 1, dict(trap=True), 'lệnh 744 bản 7 = lệnh bỏ lỡ (nhận xét 3 bản 9)', '"1 lệnh bỏ lỡ tại trap 22h09 và entry tại 22h12"'),
    ('2026-07-01 23:12', 1): ('2026-07-01 23:12', 1, 'vao', 1, {}, 'lệnh 748 bản 7 = 5 bản 9', 'vòng trước: "phải loại bỏ các entry tại đây"; vòng này chấm "Vào đúng" → lấy nhận xét mới'),
    ('2026-07-02 16:05', -1): ('2026-07-02 16:05', -1, 'vao', 1, {}, 'lệnh 588 bản 6 = 23 bản 9', 'vòng trước: "Vào muộn quá"; vòng này chấm "Vào đúng" → lấy nhận xét mới'),
    ('2026-07-03 09:19', -1): ('2026-07-03 09:19', -1, 'khong', 1, {}, 'lệnh 620 bản 6 = 38 bản 9', 'vòng trước: "Vào đúng"; nhận xét 39 bản 9: "ở 1 zone mà có 3 lệnh thua liên tiếp thì dừng, bỏ zone đó" → lấy nhận xét mới')}
LAU = '"giá đã sideway, ở lâu và va chạm quá nhiều ở vùng này rồi nên vùng ko còn có ý nghĩa để đánh quay đầu nữa"'
BA = '"ở 1 zone mà có 3 lệnh thua liên tiếp thì dừng, bỏ zone đó và đợi zone khác"'
MOI = (
    ('2026-07-02 07:58', -1, 'khong', 1, {}, 'lệnh 12 bản 9', '"momen tăng đang mạnh. Vậy nên cần cấu trúc đảo chiều để giảm chứ ko thể cần 1 tín hiệu nhỏ (trap)"'),
    ('2026-07-02 08:38', -1, 'vao', 1, {}, 'lệnh 13 bản 9', '"Vào đúng"'),
    ('2026-07-02 11:45', 1, 'vao', 1, {}, 'lệnh 17 bản 9', '"Vào đúng"'),
    ('2026-07-02 12:03', 1, 'vao', 1, {}, 'lệnh 20 bản 9 (vào sớm hơn)', '"vào từ cây 12h03 nhé. Khi test stack imbl xong và nến đóng mạnh hẳn lên trên như thế cũng vào được"'),
    ('2026-07-02 12:04', 1, 'khong', 0, {}, 'lệnh 20 bản 9 (xác nhận muộn)', 'phải được thay bằng lệnh 12:03'),
    ('2026-07-02 13:06', 1, 'vao', 1, {}, 'lệnh 21 bản 9', '"Vào đúng"'),
    ('2026-07-02 17:40', -1, 'vao', 1, dict(trap=True), 'lệnh 25 bản 9 (vào sớm hơn)', '"Vào từ cây 17h40 chứ"'),
    ('2026-07-02 17:44', -1, 'khong', 0, {}, 'lệnh 25 bản 9 (xác nhận muộn)', 'phải được thay bằng lệnh 17:40'),
    ('2026-07-03 09:12', -1, 'khong', 1, {}, 'lệnh 37 bản 9', 'nhận xét 39: ' + BA),
    ('2026-07-03 09:30', -1, 'khong', 1, {}, 'lệnh 39 bản 9', BA),
    ('2026-08-17 05:55', -1, 'vao', 1, dict(trap=True, sl=30210.00), 'lệnh 40 bản 9', '"SL đặt trên bóng trap chứ"'),
    ('2026-08-17 06:15', -1, 'khong', 0, {}, 'lệnh 41 bản 9', '"nến chạm zone có tín hiệu gì cho bên thua mà bạn vẫn giữ lại"'),
    ('2026-08-17 07:06', -1, 'vao', 1, {}, 'lệnh 42 bản 9', '"Vào đúng"'),
    ('2026-08-17 07:29', -1, 'vao', 1, dict(trap=True, sl=30200.50), 'lệnh 43 bản 9', '"SL đặt trên bóng trap xuất hiện chứ, đặt dài quá khó TP"'),
    ('2026-08-17 08:10', -1, 'vao', 1, dict(trap=True, sl=30228.50), 'lệnh 44 bản 9', '"lệnh này cũng đặt SL ngay trên nơi bóng trap xuất hiện"'),
    ('2026-08-17 08:24', -1, 'vao', 1, {}, 'lệnh 45 bản 9', '"Vào đúng"'),
    ('2026-08-17 09:19', -1, 'khong', 1, {}, 'lệnh 47 bản 9', LAU),
    ('2026-08-17 09:53', -1, 'khong', 1, {}, 'lệnh 48 bản 9', '"rất nhiễu và ko còn giá trị nên SL sẽ bị nhiều lên"'),
    ('2026-08-17 10:11', -1, 'khong', 1, {}, 'lệnh 49 bản 9', 'như lệnh 48'), ('2026-08-17 10:44', -1, 'khong', 1, {}, 'lệnh 50 bản 9', 'như lệnh 48'),
    ('2026-08-17 11:01', -1, 'khong', 1, {}, 'lệnh 51 bản 9', 'như lệnh 48'), ('2026-08-17 11:06', -1, 'khong', 1, {}, 'lệnh 52 bản 9', 'như lệnh 48'))
DOI_CHIEU = tuple(DOI.get((r[0], r[1]), r) for r in r29.DOI_CHIEU) + MOI
xet, dem = r29.xet, r29.dem
MONG = r29.MONG
TAT = dict(r29.TAT, zone_cu='giá đã ở zone quá lâu', momen='momentum đi tới zone đang mạnh')
VI_SAO = dict(thua='zone đã có ba lệnh thua liên tiếp', cu='cùng một lần thất bại với lệnh đã vào')
TAT_BC = dict(n_o=0, n10=0)                                                     # tắt hai cửa bối cảnh mới

# từng thay đổi bật MỘT MÌNH trên nền bản 9: (tên, khoá của CU9 cần thay, ctx_kw, loc_kw)
_CU = v10.CU9['trap_kw']
DON = (('stop-loss sát giá chấm bóng trap', dict(trap_kw=dict(_CU, slv='cham', buf=v10.D_SL)), {}, {}),
       ('nến xác nhận bằng delta mạnh', dict(trap_kw=dict(_CU, kdm=v10.K_DM)), {}, {}),
       ('test xong chuỗi rồi đóng mạnh hẳn', dict(manh_stk=True), {}, {}),
       ('trần stop-loss theo biên độ', dict(k_cap=v10.K_CAP), {}, {}),
       ('retest phải thấy rõ bên thua', dict(rtz_kw=dict(ro=True)), {}, {}),
       ('bỏ zone giá đã ở quá lâu', {}, dict(n_o=bc10.N_O), {}),
       ('momentum mạnh thì không đánh ngược', {}, dict(n10=bc10.N10), {}),
       ('ba lệnh thua liên tiếp thì bỏ zone', {}, {}, dict(n_thua=v10.N_THUA)),
       ('một lần thất bại một lệnh', {}, {}, dict(mot=True)))
LUOI_TH = (('stop-loss cách giá chấm bóng', 'buf', (0.0, 0.25, 0.5, 0.75, 1.0)), ('delta mạnh từ … lần trung bình', 'kdm', (0.75, 1.0, 1.25, 1.5)),
           ('trần stop-loss … lần biên độ', 'k_cap', (1.5, 1.6, 1.75, 2.0)))
LUOI_BC = (('zone bị chạm quá … nến', 'n_o', (90, 110, 120, 130, 150, 200)), ('momentum từ … lần biên độ', 'n10', (4.0, 4.5, 5.0, 5.5)),
           ('số lệnh thua liên tiếp thì bỏ zone', 'n_thua', (2, 3, 4, 5)))


def khoa(T):
    return list(zip(T.i_sig.values.tolist(), T.side.values.tolist()))


def tach(D, T):
    """-> (lệnh ở những ngày người học đã nhận xét, lệnh từ NGAY_MOI trở đi)."""
    a = T.i_sig.values < nen(D, NGAY_MOI)
    return T[a], T[~a]


def boi_canh_lai(D, P, A, N, n_o=bc10.N_O, n10=bc10.N10):
    """A với cột nhom tính lại theo hai mốc bối cảnh (không phải tính lại tín hiệu)."""
    return A.assign(nhom=bc10.nhom10(D, P, A[['side', 'i_k0', 'i_sig']], N, n_o, n10).nhom.values)


def tinh_trang(D, T, loai, A, j, sd):
    """Lệnh (nến xác nhận j, phía sd) trên trang bản 10 ra sao: dòng lệnh, hoặc lý do không có."""
    for X, f in ((T, lambda x: r29.dong_lenh(D, T, x)), (loai, lambda x: f'không có lệnh ({VI_SAO[loai.vi_sao.values[x]]})'),
                 (A, lambda x: f'không có lệnh ({TAT[A.nhom.values[x]]})')):
        k = r29._khoa(X)
        if (j, sd) in k:
            return f(k[(j, sd)])
    return 'không có lệnh (không có tín hiệu)'


def moc_cham(D, T):
    """Mỗi lệnh tại zone của trang bản 9 mà người học có nhận xét: (số, nến xác nhận, phía, đánh giá), lấy thẳng từ file nhận xét."""
    X = pd.read_csv(CSV, encoding='utf-8-sig')
    out = []
    for r in X.itertuples():
        j = nen(D, r.gio_vn) - 1
        sd = 1 if r.phia == 'buy' else -1
        x = int(r.so_lenh) - 1
        assert T.i_sig.values[x] == j and T.side.values[x] == sd, 'số lệnh trong file nhận xét không khớp trang bản 9'
        out.append((int(r.so_lenh), j, sd, '(chỉ ghi chú)' if pd.isna(r.danh_gia) else r.danh_gia))
    return out


def chuoi_thua(T):
    """Chuỗi lệnh thua liên tiếp dài nhất (theo thứ tự vào lệnh) và mức lùi sâu nhất của tổng R."""
    k = mx = 0
    for r in T.R_p.values:
        k = k + 1 if r < 0 else 0
        mx = max(mx, k)
    s = np.r_[0.0, np.cumsum(T.R_p.values)]
    return mx, float((np.maximum.accumulate(s) - s).max())


def bao_cao():
    """Toàn bộ nội dung của out/ban10_do.txt (một chuỗi, chưa có dấu xuống dòng cuối)."""
    D = data.load('NQ'); m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    P = v10.prep(D); N = bc.Nguon(D)
    B = types.SimpleNamespace(D=D, P=P, m=m, days=len(ses), mid=np.median(ses))
    dn = nen(D, NGAY_MOI); d1 = int((ses < D.sess[dn]).sum())
    B1, B2 = types.SimpleNamespace(D=D, days=d1, mid=B.mid), types.SimpleNamespace(D=D, days=len(ses) - d1, mid=B.mid)
    chung = dict(base=v6.base6(D, P), CH=v10.chuoi(D, P))
    chay = lambda ctx_kw=None, **kw: v10.bang_tin_hieu(D, P, m, N, ctx_kw=ctx_kw, **chung, **kw)[1]
    A = chay(); T, loai = v10.loc10(A)
    A9 = chay(TAT_BC, **v10.CU9); T9 = v10.loc10(A9, 0, False)[0]
    X = xet(D, T, DOI_CHIEU); dat, tong = dem(X)
    k9, kt = set(khoa(T9)), set(khoa(T))
    moi, mat = T[[k not in k9 for k in khoa(T)]], T9[[k not in kt for k in khoa(T9)]]
    (a10, b10), (a9, b9) = tach(D, T), tach(D, T9)
    c10, c9 = chuoi_thua(T), chuoi_thua(T9)
    cham = len(np.unique(D.sess[[nen(D, r[0]) for r in DOI_CHIEU]]))
    out = [f'BẢN 10 = BẢN 9 SỬA THEO 39 DÒNG NHẬN XÉT TRÊN TRANG BẢN 9. NQ, giai đoạn học: {B.days} phiên, chỉ lệnh đảo chiều tại zone. R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh (trừ dòng ghi khác).',
           'wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 % (bốc lại theo phiên); thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           'dat = ba dấu: thắng trên hoà vốn ở nửa đầu / ở nửa sau / cận dưới khoảng 90 % của R trên 0 (x = đạt).',
           f'Ngày đã nhận xét = {d1} phiên trước 18/08/2026 (người học đã chấm lệnh tại zone ở {cham} phiên trong đó); ngày chưa nhận xét = {B2.days} phiên từ 18/08/2026. Mốc của mọi luật chọn theo ca đã chấm nên số đo ở ngày đã nhận xét đẹp '
           'lên là đương nhiên; chỉ cột ngày chưa nhận xét mới cho biết luật có ích ở chỗ khác hay không. Chưa có gì là kiểm định.',
           f'\n1. BẢN 10 ({len(T)} lệnh trên trang)',
           bang(B, [('BẢN 10', T), ('    một vị thế một lúc', T[dedup(T)]), ('BẢN 9', T9), ('    một vị thế một lúc', T9[dedup(T9)])]),
           '  Bản 10 trừ bản 9: ' + hieu(D, T, T9),
           '  NGÀY CHƯA NHẬN XÉT:', bang(B2, [('bản 10', b10), ('bản 9', b9)]), '  Bản 10 trừ bản 9: ' + hieu(D, b10, b9),
           '  NGÀY ĐÃ NHẬN XÉT:', bang(B1, [('bản 10', a10), ('bản 9', a9)]),
           f'  Chuỗi thua liên tiếp dài nhất: bản 10 {c10[0]} lệnh, bản 9 {c9[0]} lệnh. Lùi sâu nhất từ đỉnh: bản 10 {c10[1]:.1f}R, bản 9 {c9[1]:.1f}R.',
           '\n  Chia nhỏ bản 10 và những gì bị bỏ:',
           bang(B, [('có bóng trap', T[T.is_trap.values]), ('không bóng trap', T[~T.is_trap.values & (T.sl_src.values != 'r')]), ('chỉ có retest zone đã phá', T[T.sl_src.values == 'r']),
                    ('lệnh buy', T[T.side.values > 0]), ('lệnh sell', T[T.side.values < 0]), ('stop-loss từ 30 điểm (trần mở theo biên độ)', T[T.s.values >= v10.S_CAP]),
                    ('lệnh mới so với bản 9', moi), ('lệnh bản 9 không còn', mat),
                    ('BỎ: ' + VI_SAO['thua'], loai[loai.vi_sao == 'thua']), ('BỎ: ' + VI_SAO['cu'], loai[loai.vi_sao == 'cu']),
                    ('BỎ: ' + TAT['zone_cu'], A[A.nhom == 'zone_cu']), ('BỎ: ' + TAT['momen'], A[A.nhom == 'momen'])])]

    # ------------------------------------------------ 2. mổ từng lệnh của trang bản 9
    out.append('\n2. TỪNG LỆNH NGƯỜI HỌC ĐÃ NHẬN XÉT TRÊN TRANG BẢN 9 → BẢN 10 (nến xác nhận, giờ VN; giá in theo trang)')
    for so, j, sd, dg in moc_cham(D, T9):
        r = T9.iloc[so - 1]
        out.append(f'  #{so:<3d}{r29.gio(D, j, "%m-%d %H:%M")} {"buy " if sd > 0 else "sell"} {dg:15s} bản 9: stop-loss {r.s:5.2f} điểm, {kq(r):16s} → bản 10: {tinh_trang(D, T, loai, A, j, sd)}')

    # ------------------------------------------------ 3. đối chiếu mọi nhận xét
    X9 = xet(D, T9, DOI_CHIEU)
    out.append(f'\n3. ĐỐI CHIẾU VỚI MỌI NHẬN XÉT TẠI ZONE Ở BỐN VÒNG: bản 10 đạt {dat} / {tong}; bản 9 chấm theo cùng bảng đạt %d / %d' % dem(X9))
    for (s, sd, mong, _, them, ng, loi), (ok, x), (ok9, _) in zip(DOI_CHIEU, X, X9):
        out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} {"ĐẠT     " if ok else "CHƯA ĐẠT"} ({MONG[mong]}{"" if ok9 else "; bản 9 chưa đạt"}) · '
                   f'{r29.dong_lenh(D, T, x) if x >= 0 else tinh_trang(D, T, loai, A, nen(D, s), sd)}   ← {ng}: {loi}')

    # ------------------------------------------------ 4. từng thay đổi một mình
    ds = []
    for ten, kw, ctx, loc in DON:
        Ax = chay(TAT_BC, **dict(v10.CU9, **kw)) if kw else A9
        if ctx:
            Ax = boi_canh_lai(D, P, Ax, N, **dict(TAT_BC, **ctx))
        ds.append((ten, v10.loc10(Ax, **dict(dict(n_thua=0, mot=False), **loc))[0]))
    out += ['\n4. TỪNG THAY ĐỔI BẬT MỘT MÌNH TRÊN NỀN BẢN 9', '  Cả giai đoạn học:', bang(B, [('bản 9', T9)] + ds),
            '  Chỉ ngày chưa nhận xét:', bang(B2, [('bản 9', b9)] + [(t, tach(D, x)[1]) for t, x in ds])]

    # ------------------------------------------------ 5. lưới mốc
    out.append('\n5. LƯỚI MỐC (các luật khác giữ như bản 10). "đối chiếu" = số dòng của mục 3 đạt; mốc chọn theo cột đó, không theo bảng số.')
    sl = {}
    for ten, k, gt in LUOI_TH:
        ds = []
        for g in gt:
            dang = g == dict(buf=v10.D_SL, kdm=v10.K_DM, k_cap=v10.K_CAP)[k]
            Ax = A if dang else chay(**(dict(k_cap=g) if k == 'k_cap' else dict(trap_kw={k: g})))
            if k == 'buf':
                sl[f'giá chấm bóng + {g:g} điểm'] = Ax
            ds.append((g, dang, v10.loc10(Ax)[0]))
        out += _luoi(B, D, ten, ds)
    for ten, k, gt in LUOI_BC:
        ds = []
        for g in gt:
            dang = g == dict(n_o=bc10.N_O, n10=bc10.N10, n_thua=v10.N_THUA)[k]
            ds.append((g, dang, v10.loc10(A, n_thua=g)[0] if k == 'n_thua' else v10.loc10(boi_canh_lai(D, P, A, N, **{k: g}))[0]))
        out += _luoi(B, D, ten, ds)

    # ------------------------------------------------ 6. cùng tín hiệu, khác cách đặt stop-loss
    sl['mép ngoài của hàng + 1 điểm (bản 9)'] = chay(trap_kw=dict(slv='mep', buf=trap.BUF))
    sl = {k: x[(x.nhom == 'zone') & (x.sl_src == 't')] for k, x in sl.items()}
    ks = set.intersection(*[set(khoa(x)) for x in sl.values()])
    sl = {k: x[[q in ks for q in khoa(x)]] for k, x in sl.items()}
    dang = sl[f'giá chấm bóng + {v10.D_SL:g} điểm']
    out += [f'\n6. CÙNG MỘT TẬP {len(ks)} TÍN HIỆU BÓNG TRAP TẠI ZONE, CHỈ KHÁC CHỖ ĐẶT STOP-LOSS (chưa áp luật bỏ zone sau ba lệnh thua)', bang(B, list(sl.items())),
            '  Đang dùng trừ cách của bản 9: ' + hieu(D, dang, sl['mép ngoài của hàng + 1 điểm (bản 9)'])]
    return '\n'.join(out)


def _luoi(B, D, ten, ds):
    """Một lưới: bảng số + số dòng đối chiếu đạt của từng mốc."""
    nm = lambda g, dang: f'{g:g}' + ('  ← đang dùng' if dang else '')
    ghi = []
    for g, dang, T in ds:
        X = xet(D, T, DOI_CHIEU)
        hong = [f'{r[0][5:]} {"buy" if r[1] > 0 else "sell"}' for r, (ok, _) in zip(DOI_CHIEU, X) if not ok]
        ghi.append(f'    {nm(g, dang):18s} đối chiếu %d / %d' % dem(X) + (' · trượt: ' + ', '.join(hong) if hong else ''))
    return [f'  {ten}:', bang(B, [(nm(g, dang), T) for g, dang, T in ds])] + ghi


def main():
    s = bao_cao()
    with open(os.path.join(HERE, 'out', 'ban10_do.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
