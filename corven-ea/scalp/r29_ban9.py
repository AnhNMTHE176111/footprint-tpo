# -*- coding: utf-8 -*-
"""Vòng 29 — đo BẢN 9: CHỈ LỆNH TẠI ZONE, tại zone chỉ vào lệnh ĐẢO CHIỀU (v9.py + bc9.py). SPEC-BAN9.md. CHỈ NQ, CHỈ giai đoạn học.
Chỉ đo: không dòng nào ở đây là luật đã kiểm định.
    python r29_ban9.py            # ghi out/ban9_do.txt (khoảng nửa phút)

Người học dặn ngày 02/01/2027: "Tắt hết các lệnh ko ở zone, ko báo cáo thông tin gì những lệnh đó nữa" → file này KHÔNG in số đo nào của tín hiệu
ngoài zone. Bảng lệnh = v9.bang_review(D, P, m): số thứ tự lệnh = số dòng của bảng đó + 1 (trùng với trang out/xem_lenh_v9.html).

DOI_CHIEU = MỌI lệnh tại zone người học đã nhận xét ở ba vòng có zone (trang bản 6: nhan-xet-lenh-v6-vong4.csv; trang bản 7:
  nhan-xet-lenh-v7-vong1.csv; trang bản 8: ảnh lệnh 699), mỗi dòng: nến xác nhận (giờ VN), phía, kết quả phải ra trên trang bản 9
    'vao'   = phải có lệnh (đúng nến xác nhận, đúng phía; có 'tu' / 'den' thì nến xác nhận nằm trong khoảng đó),
    'khong' = phải KHÔNG có lệnh,
    'ghi'   = chỉ ghi lại, không chấm (người học không nói rõ giữ hay bỏ),
  hướng người học đã chấm (+1 = lệnh đúng hướng / đảo chiều, −1 = sai hướng / đi tiếp, 0 = nhận xét không nói về hướng), điều kiện thêm (stop-loss
  theo giá trên trang, có bóng trap, nến trap tự xác nhận), lệnh nào, và lời nhận xét. Hai vòng đầu (18 – 19/06, chưa có zone) không nằm ở đây.
HUONG = các dòng có hướng ≠ 0: 37 lần người học chấm hướng tại zone — dùng để chọn cách tính "giá tới zone từ phía nào" (mục 3), không chọn theo
  tỉ lệ thắng."""
import os, sys, types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import bc, bc7, bc8, bc9, trap, v2, v8, v9
from r1_mo_sl import dedup
from r27_ban7 import nen, bang, hieu
from r28_ban8 import lech, kq
from trap import data
pd.set_option('display.width', 360); pd.set_option('display.max_rows', 600); pd.set_option('display.max_colwidth', 130)
HERE = os.path.dirname(os.path.abspath(__file__))

DOI_CHIEU = (
    # ---- trang bản 6 (vòng 4)
    ('2026-06-30 19:30', -1, 'khong', -1, {}, 'lệnh 496 bản 6', '"ở zone thì vẫn ưu tiên canh setup để đánh đảo chiều, vậy nên may mắn là TP ngắn và chạm được"'),
    ('2026-06-30 20:25', 1, 'vao', 1, {}, 'lệnh 497 bản 6 = 666 bản 7', '"Entry chuẩn xác… Lệnh này là của zone"; "Vào đúng"'),
    ('2026-07-02 05:09', -1, 'vao', 1, dict(trap=True), 'lệnh 556 bản 6 = 759 bản 7', '"Setup đúng, chuẩn. Nhưng lệnh này là của zone"'),
    ('2026-07-02 06:00', -1, 'vao', 1, {}, 'lệnh bỏ lỡ (nhận xét 557) = 760 bản 7', '"Giá đang ở zone, bias đảo chiều, tín hiệu rõ ràng"; "rất tốt"'),
    ('2026-07-02 06:01', 1, 'khong', -1, {}, 'lệnh 557 bản 6', '"lệnh đang ở zone thì canh lệnh để đánh đảo chiều để winrate cao hơn"'),
    ('2026-07-02 06:09', -1, 'vao', 1, dict(trap=True, tu_xn=True), 'lệnh 558 bản 6 = 762 bản 7', '"vào chính xác, đến zone thì cứ canh lệnh để đánh đảo chiều thôi"; "entry tại nến trap luôn nhé"'),
    ('2026-07-02 06:11', -1, 'khong', 0, {}, 'lệnh 762 bản 7 (xác nhận muộn)', 'phải được thay bằng lệnh 06:09'),
    ('2026-07-02 07:46', 1, 'vao', 1, dict(trap=True), 'lệnh bỏ lỡ (nhận xét 561) = 768 bản 7', '"có trap tại 7h44 và entry được ở cây 7h46"; "tín hiệu là trap sell ở 7h44"'),
    ('2026-07-02 07:59', 1, 'vao', 1, {}, 'lệnh 561 bản 6', '"Vào lệnh chính xác"'),
    ('2026-07-02 08:39', 1, 'khong', -1, {}, 'lệnh 563 bản 6', '"ko khuyến khích entry vì đang canh đảo chiều. Cả 2 lệnh đều SL"'),
    ('2026-07-02 08:43', 1, 'khong', -1, {}, 'lệnh 564 bản 6', '"ko khuyến khích entry vì đang canh đảo chiều. Cả 2 lệnh đều SL"'),
    ('2026-07-02 09:16', -1, 'vao', 1, dict(trap=True), 'lệnh bỏ lỡ (nhận xét 566)', '"trap tại 9h15 và entry được ở 9h16"'),
    ('2026-07-02 09:49', -1, 'vao', 1, {}, 'lệnh 566 bản 6', '"oke lệnh chính xác"'),
    ('2026-07-02 10:01', -1, 'vao', 1, {}, 'lệnh 567 bản 6', '"Vào đúng"'),
    ('2026-07-02 11:37', -1, 'khong', -1, {}, 'lệnh 573 bản 6', '"Lệnh này ko khuyến khích, đang canh đảo chiều"'),
    ('2026-07-02 11:41', -1, 'khong', -1, {}, 'lệnh 574 bản 6', '"Sai hướng"'),
    ('2026-07-02 11:50', 1, 'vao', 1, dict(trap=True), 'lệnh bỏ lỡ (nhận xét 573)', '"11h49 có trap và entry tại cây ngay sau 11h50 hoặc 11h51… vẫn được tính là ở zone"'),
    ('2026-07-02 12:00', -1, 'khong', -1, {}, 'lệnh 576 bản 6', '"Sai hướng": "Giá giảm đến zone, delta đầy xuống nhưng kết quả lại đi lên => phe sell thất bại"'),
    ('2026-07-02 12:01', 1, 'vao', 1, dict(trap=True), 'lệnh bỏ lỡ (nhận xét 576)', '"nến 12h01 có trap sell + nến đóng mạnh => có thể entry buy ở đây đánh đảo chiều"'),
    ('2026-07-02 16:00', -1, 'vao', 1, dict(trap=True), 'lệnh bỏ lỡ (nhận xét 588)', '"có trap 15h58 và entry tại 16h"'),
    ('2026-07-02 16:05', -1, 'ghi', 1, {}, 'lệnh 588 bản 6', '"Vào muộn quá" — lệnh 16:00 đã có; lệnh 16:05 của bản 8, 9 đi từ nến trap khác (16:02), người học chưa nói giữ hay bỏ'),
    ('2026-07-02 16:45', -1, 'vao', 1, {}, 'lệnh 592 bản 6', '"Vào đúng"'),
    ('2026-07-02 18:03', -1, 'vao', 1, {}, 'lệnh 598 bản 6', '"Vào đúng"'),
    ('2026-07-02 18:28', -1, 'vao', 1, {}, 'lệnh 600 bản 6', '"lệnh vào đúng"'),
    ('2026-07-02 18:34', -1, 'vao', 1, {}, 'lệnh 601 bản 6', '"Vào đúng"'),
    ('2026-07-02 19:02', 1, 'vao', 1, {}, 'lệnh bỏ lỡ (nhận xét 600)', '"phá mạnh qua zone khá xa, sau đó quay lại test 19h02 thì có thể entry"'),
    ('2026-07-03 05:18', -1, 'vao', 1, {}, 'lệnh 608 bản 6', '"Vào đúng"'),
    ('2026-07-03 06:32', 1, 'khong', -1, {}, 'lệnh 611 bản 6', '"Sai hướng"'),
    ('2026-07-03 09:19', -1, 'vao', 1, {}, 'lệnh 620 bản 6', '"Vào đúng"'),
    ('2026-08-17 06:48', 1, 'khong', -1, {}, 'lệnh 1027 bản 6', '"Sai hướng"'),
    # ---- trang bản 7 (vòng 5)
    ('2026-07-01 19:55', 1, 'vao', 1, {}, 'lệnh 736 bản 7', '"Vào đúng"'),
    ('2026-07-01 20:56', -1, 'khong', 0, {}, 'lệnh 740 bản 7', '"Không nên vào": "biên độ đang rất mạnh… nến cf có delta chỉ là -3 gần bằng 0"'),
    ('2026-07-01 21:36', 1, 'vao', 1, dict(trap=True, sl=30212.00), 'lệnh 742 bản 7', '"entry ngay nến 21h36… Sl đặt dưới bóng trap"'),
    ('2026-07-01 21:37', 1, 'khong', 0, {}, 'lệnh 742 bản 7 (xác nhận muộn)', 'phải được thay bằng lệnh 21:36'),
    ('2026-07-01 22:06', -1, 'khong', -1, {}, 'lệnh 743 bản 7', '"Sai hướng": "giá phá quá zone nhưng chưa tạo thành move đi quá hẳn zone. Giá vẫn đang loanh quanh zone thôi… sai bias"'),
    ('2026-07-01 22:10', 1, 'vao', 1, dict(tu='2026-07-01 22:09', den='2026-07-01 22:12'), 'lệnh 744 bản 7',
     '"vào range test + trap tại 22h09, khi đó có 1 entry #744, hướng buy" (chấm "Vào sớm / muộn", không ghi nến nào)'),
    ('2026-07-01 22:56', 1, 'vao', 1, {}, 'lệnh 746 bản 7', '"Vào đúng"'),
    ('2026-07-01 23:12', 1, 'khong', 0, {}, 'lệnh 748 bản 7', '"VAL hôm qua đã trở thành 1 vùng giá trị… bạn phải loại bỏ các entry tại đây kể cả đảo chiều (1) hoặc zone đi tiếp (4)"'),
    ('2026-07-02 03:37', 1, 'vao', 1, {}, 'lệnh 758 bản 7', '"khi sang zone mới chạm lại thì nó lại có hiệu lực ngay"'),
    ('2026-07-02 05:44', -1, 'vao', 1, dict(trap=True), 'lệnh bỏ lỡ (nhận xét 759)', '"trap 5h36 và entry tại 5h44, lệnh vẫn đang ở zone và thuận bias"'),
    ('2026-07-02 07:18', -1, 'khong', 0, {}, 'lệnh 766 bản 7', '"làm gì có tín hiệu phe nào thất bại đâu"'),
    # ---- trang bản 8 (vòng 6)
    ('2026-06-30 20:26', -1, 'khong', -1, {}, 'lệnh 699 bản 8 (ảnh)', '"tại sao ở zone mà vẫn có những entry ngược hướng thế này"'))
HUONG = tuple(r for r in DOI_CHIEU if r[3] != 0)
LUOI = ((1.0, 1), (1.25, 1), (1.5, 1), (2.0, 1), (1.0, 2), (1.0, 3), (1.0, 5), (1.0, 10), (0.75, 3), (0.5, 3), (0.5, 5), (1.5, 3))      # (KX, số nến liên tiếp)
MONG = dict(vao='phải có lệnh', khong='phải KHÔNG có lệnh', ghi='chỉ ghi lại')
TAT = dict(zone_sai='tín hiệu bị tắt: lệnh cùng hướng giá đã đi tới zone', zone_gt='tín hiệu bị tắt: zone đã thành vùng giá trị',
           ngoai='tín hiệu bị tắt: không ở zone nào', zone='')


def _khoa(T):
    return {k: x for x, k in enumerate(zip(T.i_sig.values.tolist(), T.side.values.tolist()))}


def xet(D, T, ds=DOI_CHIEU):
    """T = bảng lệnh của trang (v9.bang_review). -> danh sách (đạt: True / False / None với dòng 'ghi', dòng của T hoặc −1) theo từng dòng của ds."""
    k, out = _khoa(T), []
    for s, sd, mong, _, them, _, _ in ds:
        a, b = nen(D, them.get('tu', s)), nen(D, them.get('den', s))
        x = next((k[(j, sd)] for j in range(a, b + 1) if (j, sd) in k), -1)
        if mong == 'ghi':
            ok = None
        elif mong == 'khong':
            ok = x < 0
        else:
            ok = x >= 0
            if ok and 'sl' in them:
                ok = abs(T.sl.values[x] - lech(D, int(T.i_sig.values[x])) - them['sl']) < 1e-9
            if ok and them.get('trap'):
                ok = bool(T.is_trap.values[x])
            if ok and them.get('tu_xn'):
                ok = bool(T.tu_xn.values[x])
        out.append((ok, x))
    return out


def dem(kq_xet):
    """-> (số dòng đạt, số dòng được chấm)."""
    c = [ok for ok, _ in kq_xet if ok is not None]
    return sum(c), len(c)


def kiem_huong(D, P, A, N, kx=bc7.KX, nlt=bc9.N_XA, ds=HUONG):
    """Từng lần người học chấm hướng tại zone có được luật ghé zone (kx, nlt) tái hiện không -> danh sách bool theo ds.
    Tái hiện = (tại zone và là lệnh đảo chiều) đúng bằng (người học chấm đúng hướng). Cụm nến lấy của tín hiệu cùng nến xác nhận, cùng phía trong A
    (mọi tín hiệu); không có tín hiệu thì cụm chỉ gồm nến xác nhận."""
    k = _khoa(A)
    j = np.array([nen(D, r[0]) for r in ds], np.int64)
    sd = np.array([r[1] for r in ds], np.int64)
    k0 = np.array([min(int(A.i_k0.values[k[(a, b)]]), a) if (a, b) in k else a for a, b in zip(j.tolist(), sd.tolist())], np.int64)
    V = bc9.zone9(N.Z, P, pd.DataFrame(dict(side=sd, i_k0=k0, i_sig=j)), D.seg, kx, bc7.LB, nlt)
    dao = (V.zv_id.values >= 0) & V.zv_dc.values
    return [bool(a == (r[3] > 0)) for a, r in zip(dao, ds)]


def dong_lenh(D, T, x):
    r = T.iloc[x]; of = lech(D, int(r.i_sig))
    return f'lệnh số {x + 1:4d} · {r.ten[:44]:44s} · vào {r.fill - of:.2f}, stop-loss {r.sl - of:.2f} ({r.s:.2f} điểm) · {kq(r)}'


def gio(D, i, f='%H:%M'):
    return pd.Timestamp(int(D.t[int(i)]) + 7 * 3600, unit='s').strftime(f)


def bao_cao():
    """Toàn bộ nội dung của out/ban9_do.txt (một chuỗi, chưa có dấu xuống dòng cuối)."""
    D = data.load('NQ'); m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    P = v8.prep(D)
    B = types.SimpleNamespace(D=D, P=P, m=m, days=len(ses), mid=np.median(ses))
    N = bc.Nguon(D)
    S, A = v9.bang_tin_hieu(D, P, m, N)
    T = v9.loc9(A)
    s3 = A[['side', 'i_k0', 'i_sig']]
    n8 = bc9.nhom9(D, P, s3, N, nlt=1).nhom.values                       # nlt = 1: luật ghé zone của bản 7, 8
    z8 = A[np.isin(n8, ('zone', 'zone_sai'))]                            # mục Tại zone của trang bản 8 (cả hai hướng, zone còn hiệu lực)
    sai, gt = A[A.nhom == 'zone_sai'], A[A.nhom == 'zone_gt']
    chi_rt = T.is_rtz.values & (T.sl_src.values == 'r')
    q = T.zv_qua.values
    X = xet(D, T); dat, tong = dem(X)
    out = [f'BẢN 9 = CHỈ LỆNH TẠI ZONE, TẠI ZONE CHỈ VÀO LỆNH ĐẢO CHIỀU (ngược hướng giá đã đi tới zone). Tín hiệu giữ nguyên của bản 8. NQ, giai đoạn học: {B.days} phiên. '
           f'R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh (trừ dòng ghi khác).',
           'Tín hiệu không ở zone đã TẮT theo lời dặn ngày 02/01/2027: không có trên trang, không có số đo nào ở file này.',
           'wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 % (bốc lại theo phiên); thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           'dat = ba dấu: thắng trên hoà vốn ở nửa đầu / ở nửa sau / cận dưới khoảng 90 % của R trên 0 (x = đạt). "Có dấu hiệu" cần cả ba.',
           'Luật hướng và số nến liên tiếp chọn theo nhận xét của người học (mục 2, 3), không theo các bảng số. Mọi con số đo trên chính giai đoạn đã dùng để viết luật: chưa có gì là kiểm định.',
           f'\n1. BẢN 9 — TẠI ZONE ({len(T)} lệnh trên trang)',
           bang(B, [('BẢN 9: tại zone, lệnh đảo chiều', T), ('    một vị thế một lúc', T[dedup(T)]),
                    ('    có bóng trap', T[T.is_trap.values]), ('    không bóng trap (năm loại cũ)', T[~T.is_trap.values & ~chi_rt]), ('    chỉ có retest zone đã phá', T[chi_rt]),
                    ('    lần quay lại đầu tiên sau khi zone bị phá', T[T.zv_rt.values]), ('    các lần ghé khác', T[~T.zv_rt.values]),
                    ('    nến xác nhận đóng trong zone', T[T.zv_vt.values == 'trong']), ('    nến xác nhận đóng đã xuyên qua zone', T[T.zv_vt.values == 'qua']),
                    ('    nến xác nhận đóng còn ở phía giá tới', T[T.zv_vt.values == 'truoc']),
                    ('    zone chưa bị giá đóng cửa xuyên qua lần nào', T[q == 0]), ('    zone đã bị xuyên 1 – 3 lần', T[(q >= 1) & (q <= 3)]),
                    ('    zone đã bị xuyên từ 4 lần (chưa có range đè lên)', T[q >= 4]),
                    ('    lệnh buy', T[T.side.values > 0]), ('    lệnh sell', T[T.side.values < 0]),
                    ('ĐÃ TẮT: tại zone, lệnh cùng hướng giá đã đi tới', sai), ('ĐÃ TẮT: zone đã thành vùng giá trị (cả hai hướng)', gt),
                    ('để đối chiếu: mục Tại zone của trang bản 8 (cả hai hướng)', z8)]),
           '  Lệnh đảo chiều trừ lệnh cùng hướng giá đã đi tới (zone còn hiệu lực): ' + hieu(D, T, sai),
           '  Bản 9 trừ mục Tại zone của trang bản 8: ' + hieu(D, T, z8)]

    # ------------------------------------------------ 2. đối chiếu từng lệnh đã nhận xét
    ka = _khoa(A)
    out.append(f'\n2. ĐỐI CHIẾU TỪNG LỆNH TẠI ZONE ĐÃ NHẬN XÉT: đạt {dat} / {tong} (nến xác nhận, giờ VN; giá in theo trang — trước 15/09 thấp hơn giá của dữ liệu đã nối hợp đồng 294 điểm)')
    X8 = xet(D, z8.reset_index(drop=True))
    out.append('  Mục Tại zone của trang bản 8 chấm theo cùng bảng: đạt %d / %d; lệnh phải KHÔNG có mà trang bản 8 có: ' % dem(X8)
               + ', '.join(f'{r[0][5:]} {"buy" if r[1] > 0 else "sell"}' for r, (ok, _) in zip(DOI_CHIEU, X8) if ok is False and r[2] == 'khong') + '.')
    for (s, sd, mong, _, them, ng, loi), (ok, x) in zip(DOI_CHIEU, X):
        j = nen(D, s)
        if x >= 0:
            co = dong_lenh(D, T, x)
        else:
            y = ka.get((j, sd), -1)
            co = 'không có lệnh' + (f' ({TAT[A.nhom.values[y]]})' if y >= 0 else ' (không có tín hiệu)')
        out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} {"        " if ok is None else "ĐẠT     " if ok else "CHƯA ĐẠT"} ({MONG[mong]}) · {co}   ← {ng}: {loi}')
    hong = [(r, x) for r, (ok, x) in zip(DOI_CHIEU, X) if ok is False]
    out.append(f'  Các dòng chưa đạt ({len(hong)}):')
    Z = N.Z
    H = bc8.het_hieu_luc(Z, P, D.seg, N.rg(1)['ranges'])
    for (s, sd, mong, _, them, ng, _), x in hong:
        j = nen(D, s); of = lech(D, j); y = ka.get((j, sd), -1)
        if mong == 'vao' and y >= 0 and A.nhom.values[y] == 'zone_sai':
            r = A.iloc[y]
            out.append(f'  · {s[5:]} ({ng}): giá tới zone "{r.zv_label}" ({r.zv_lo - of:.2f} – {r.zv_hi - of:.2f}) từ {"trên" if r.zv_den > 0 else "dưới"} nên lệnh {"buy" if sd > 0 else "sell"} là lệnh '
                       'cùng hướng giá đã đi tới → tắt. Không cách tính nào ở mục 3 biến lệnh này thành lệnh đảo chiều. Người học ghi "vào lệnh chính xác" nhưng mọi nhận xét khác về hướng '
                       'đều nói tại zone chỉ canh đảo chiều: giữ luật chung, chờ người học nói rõ.')
        elif mong == 'vao':
            a, b = nen(D, them.get('tu', s)), nen(D, them.get('den', s))
            nn = ' · '.join(f'{gio(D, i)} mở {P["o"][i] - of:.2f} cao {P["h"][i] - of:.2f} thấp {P["l"][i] - of:.2f} đóng {P["c"][i] - of:.2f} delta {P["dl"][i]:+.0f} '
                            f'(cửa 5 %: {v8.K_DL * P["madl"][i]:.1f})' for i in range(a, b + 1))
            sl = P['tsx'][a] - trap.BUF if sd > 0 else P['tbx'][a] + trap.BUF
            out.append(f'  · {s[5:]} ({ng}): {nn}. Hai nến giữa có |delta| dưới cửa 5 % (luật viết từ nhận xét lệnh 740) nên không phải nến xác nhận; nến {gio(D, b)} đóng mạnh nhưng stop-loss sau bóng '
                       f'trap ({sl - of:.2f}) cách giá đóng {abs(P["c"][b] - sl):.2f} điểm, quá mức 30 điểm. Hướng buy nay đã đúng luật (không còn bị coi là đi tiếp), nhưng chưa có tín hiệu nào đủ điều kiện.')
        elif x >= 0:
            r = T.iloc[x]; h = H.loc[int(r.zv_id)]
            tu = f'chỉ hết hiệu lực từ {gio(D, h.gt_tu)} (xuyên lần thứ {bc8.N_QUA} lúc {gio(D, h.gt_qua)}, range đè lên được xác nhận lúc {gio(D, h.gt_rg)})' if h.gt_tu < bc8.XA else 'chưa hết hiệu lực'
            out.append(f'  · {s[5:]} ({ng}): zone "{r.zv_label}" theo luật tạm của bản 8 {tu}; nến xác nhận {gio(D, j)} đứng trước mốc đó nên lệnh còn. Chưa tìm được điều kiện đo được nào '
                       'tách lệnh này khỏi lệnh 22:56 cùng zone mà người học chấm "Vào đúng" (out/ban8_do.txt mục 7).')

    # ------------------------------------------------ 3. chọn cách tính phía giá tới
    out += [f'\n3. GIÁ TỚI ZONE TỪ PHÍA NÀO — lưới (KX, số nến liên tiếp phải đóng cửa xa zone hơn KX lần chiều cao zone). {len(HUONG)} lần người học chấm hướng tại zone.',
            '   "hướng" = số lần tái hiện; "đối chiếu" = số dòng của mục 2 đạt nếu dùng cách tính đó; bảng số chỉ để biết, không dùng để chọn.']
    ds, ghi = [], []
    for kx, nlt in LUOI:
        hg = kiem_huong(D, P, A, N, kx, nlt)
        Tk = v9.loc9(A.assign(nhom=bc9.nhom9(D, P, s3, N, kx=kx, nlt=nlt).nhom.values))
        ten = f'KX {kx:g}, {nlt} nến' + ('  ← BẢN 9' if (kx, nlt) == (bc7.KX, bc9.N_XA) else '  ← bản 7, 8' if (kx, nlt) == (bc7.KX, 1) else '')
        ds.append((ten, Tk))
        truot = [f'{r[0][5:]} {"buy" if r[1] > 0 else "sell"}' for r, ok in zip(HUONG, hg) if not ok]
        d, t = dem(xet(D, Tk))
        ghi.append(f'    {ten:28s} hướng {sum(hg):2d} / {len(hg)} · đối chiếu {d:2d} / {t}' + (' · trượt hướng: ' + ', '.join(truot) if truot else ''))
    out += [bang(B, ds)] + ghi
    return '\n'.join(out)


def main():
    s = bao_cao()
    with open(os.path.join(HERE, 'out', 'ban9_do.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
