# -*- coding: utf-8 -*-
"""Vòng 28 — đo BẢN 8: tín hiệu (v8.py) + bối cảnh (bc8.py), dựng theo nhận xét của người học trên 14 lệnh của trang bản 7
(nhan-xet-lenh-v7-vong1.csv ở gốc repo). SPEC-BAN8.md. CHỈ NQ, CHỈ giai đoạn học. Chỉ đo: không dòng nào ở đây là luật đã kiểm định.
    python r28_ban8.py            # ghi out/ban8_do.txt (khoảng 1 phút rưỡi)

Bảng lệnh = v8.bang_review(D, P, m): MỌI tín hiệu kèm bối cảnh, mỗi tín hiệu một lệnh; "bản 8" = các lệnh có nhom thuộc bc8.VAO8.
Số thứ tự lệnh = số dòng của bảng đó + 1 (trùng với trang out/xem_lenh_v8.html).

CA KIỂM (tham số của bản 8 được chọn để tái hiện các ca này, không chọn theo tỉ lệ thắng):
  CA       15 ca lấy từ 14 nhận xét của vòng này: nến xác nhận (giờ VN), phía, kết quả phải ra ('zone' = có lệnh ở mục Tại zone; 'khong' = không có
           lệnh; 'khong_vao' = không có lệnh hoặc lệnh nằm ở mục không vào), điều kiện thêm (stop-loss theo giá trên trang, có bóng trap, nến
           trap tự xác nhận).
  DE_NGO   2 lệnh có nhận xét nhưng KHÔNG viết thành luật: lệnh 743 (sai hướng — người học tự phân tích hướng tại zone) và lệnh 744 (vào sớm /
           muộn, không ghi nến nào).
  r27.BO_LO, r27.DA_CHAM   8 lệnh bỏ lỡ và 25 lệnh đã được nhắc ở vòng 4: phải còn trong bảng của bản 8.
  DUNG     các lệnh tại zone người học đã chấm là vào đúng ở cả hai vòng: không lệnh nào được rơi vào mục "zone đã thành vùng giá trị".

CÂU HỎI ĐO THEO YÊU CẦU (nhận xét lệnh 759): "ở các lệnh có trap thế này mà ở zone ấy, khi mà đặt SL ngay ở bóng trap thì tỉ lệ có xấu đi hay
tốt lên" → mục 6. Cách đo: giữ nguyên từng lệnh (cùng nến xác nhận, cùng giá vào), chỉ dời stop-loss; đích luôn bằng 2 lần stop-loss. So trên TẬP
CHUNG = các lệnh chấm được ở mọi cách đặt (stop-loss tính từ giá vào từ 2 điểm tới dưới 30 điểm)."""
import os, sys, types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import bc, bc7, bc8, trap, v2, v6, v7, v8
from r1_mo_sl import dedup
from r27_ban7 import nen, dong, bang, hieu, khoa, co_lenh, kiem_cu, BO_LO, DA_CHAM
from trap import data
pd.set_option('display.width', 360); pd.set_option('display.max_rows', 600); pd.set_option('display.max_colwidth', 130)
HERE = os.path.dirname(os.path.abspath(__file__))

CA = (('2026-06-30 20:25', 1, 'zone', {}, 'lệnh 666: "Vào đúng"'),
      ('2026-07-01 19:55', 1, 'zone', {}, 'lệnh 736: "Vào đúng"'),
      ('2026-07-01 20:56', -1, 'khong', {}, 'lệnh 740: "nến cf có delta chỉ là −3 gần bằng 0", "biên độ đang rất mạnh"'),
      ('2026-07-01 21:36', 1, 'zone', dict(sl=30212.00, trap=True), 'lệnh 742: "entry ngay nến 21h36… Sl đặt dưới bóng trap"'),
      ('2026-07-01 21:37', 1, 'khong', {}, 'lệnh 742 của bản 7 (xác nhận muộn một nến) phải được thay bằng lệnh 21:36'),
      ('2026-07-01 22:56', 1, 'zone', {}, 'lệnh 746: "Vào đúng"'),
      ('2026-07-01 23:12', 1, 'khong_vao', {}, 'lệnh 748: zone đã thành vùng giá trị, "phải loại bỏ các entry tại đây"'),
      ('2026-07-02 03:37', 1, 'zone', {}, 'lệnh 758: "khi sang zone mới chạm lại thì nó lại có hiệu lực ngay"'),
      ('2026-07-02 05:09', -1, 'zone', dict(trap=True), 'lệnh 759: lệnh hợp lệ, người học tiếc vì hụt đích'),
      ('2026-07-02 05:44', -1, 'zone', dict(trap=True), 'lệnh bỏ lỡ: "trap 5h36 và entry tại 5h44"'),
      ('2026-07-02 06:00', -1, 'zone', {}, 'lệnh 760: "rất tốt"'),
      ('2026-07-02 06:09', -1, 'zone', dict(trap=True, tu=True), 'lệnh 762: "entry tại nến trap luôn nhé"'),
      ('2026-07-02 06:11', -1, 'khong', {}, 'lệnh 762 của bản 7 (xác nhận muộn hai nến) phải được thay bằng lệnh 06:09'),
      ('2026-07-02 07:18', -1, 'khong', {}, 'lệnh 766: "làm gì có tín hiệu phe nào thất bại đâu"'),
      ('2026-07-02 07:46', 1, 'zone', dict(trap=True), 'lệnh 768: "tín hiệu là trap sell ở 7h44 nhé"'))
DE_NGO = (('2026-07-01 22:06', -1, 'lệnh 743 "Sai hướng": người học đọc hướng bằng phân kỳ CVD ở hai đáy 21:46 – 21:58 và cú phá range 22:04. Chưa viết thành luật'),
          ('2026-07-01 22:10', 1, 'lệnh 744 "Vào sớm / muộn", không ghi nến nào. Nến xác nhận 22:10 có delta +2 nên luật 1 bỏ; nến trap 22:09 không tự xác nhận'))
# các lệnh tại zone người học đã chấm là vào đúng: vòng 4 (lệnh bản 6 số 496, 497, 556, 561, 566, 567, 592, 598, 600, 601, 608, 620 + 7 lệnh bỏ lỡ tại zone) và vòng này
DUNG = tuple((s, sd) for s, sd, w, _, _ in CA if w == 'zone') + tuple((s, sd) for s, sd, w, _ in BO_LO if w == 'zone') + (
    ('2026-06-30 19:30', -1), ('2026-07-02 07:59', 1), ('2026-07-02 09:49', -1), ('2026-07-02 10:01', -1), ('2026-07-02 16:45', -1), ('2026-07-02 18:03', -1),
    ('2026-07-02 18:28', -1), ('2026-07-02 18:34', -1), ('2026-07-03 05:18', -1), ('2026-07-03 09:19', -1))
DUNG = tuple(dict.fromkeys(DUNG))
BUOC = (('1', 'cửa delta của nến xác nhận (|delta| ≥ 5 % trung bình 20 nến)'), ('2', 'biên độ trung bình 20 nến từ 30 điểm thì đứng ngoài'),
        ('3', 'nến xác nhận mạnh không cần đóng vượt thân nến trap'), ('4', 'stop-loss luôn sau bóng trap'),
        ('5', 'nến trap tự xác nhận khi có bóng phe thắng chạm thân'), ('6a', 'xét "bên thắng" ngay lúc tìm nến xác nhận'),
        ('6b', 'chờ nến xác nhận tới 8 nến'), ('7', 'luật huỷ nến trap nới 1 điểm'), ('8', 'retest zone đã phá phải có bóng phe thua bị kẹt'))
SL_DEM = (('rau', 'qua râu xa nhất của cụm nến, cách 1 điểm'), (2.0, 'cách mép ngoài của bóng 2 điểm'), (1.0, 'cách mép ngoài 1 điểm (ĐANG DÙNG)'), (0.5, 'cách mép ngoài 0,5 điểm'),
          (0.25, 'cách mép ngoài 1 tick (0,25 điểm)'), (0.0, 'ngay mép ngoài của bóng'), (-0.75, 'lùi vào trong bóng 0,75 điểm (giữa hàng)'),
          (-1.75, 'lùi vào trong bóng 1,75 điểm (mép trong)'))


def kw_buoc(on):
    """Tham số của v8.signals8 khi chỉ bật các thay đổi có tên trong `on` (tên ở BUOC). Không bật gì = tín hiệu bản 7; bật hết = bản 8."""
    t, r, k = dict(v8.CU7_TRAP), dict(bong=False, kdl=0.0), dict(kdl=0.0, ar_cap=0.0, win_sau=True)
    if '1' in on:
        t['kdl'] = r['kdl'] = k['kdl'] = v8.K_DL
    if '2' in on:
        k['ar_cap'] = v8.AR_CAP
    if '3' in on:
        t['manh'] = True
    if '4' in on:
        t['slb'] = True
    if '5' in on:
        t['tu_dot'] = True
    if '6a' in on:
        t['win_in'], k['win_sau'] = True, False
    if '6b' in on:
        t['G'] = v8.G_TRAP
    if '7' in on:
        t['kill'] = 3
    if '8' in on:
        r['bong'] = True
    return dict(k, trap_kw=t, rtz_kw=r)


def chay(D, P, m, N, base, **kw):
    """Bảng lệnh đã chấm của một biến thể tín hiệu, bối cảnh bản 8, luật giờ cấm như bản 8."""
    S = v8.boi_canh(D, P, v8.signals8(D, P, m, base=base, Z=N.Z, **kw), N)
    S['moc_cam'] = v6._moc_cam(D, S, True)
    return v8.trades8(D, S).reset_index(drop=True)


def lech(D, j):
    """Khoảng phải trừ để ra giá in trên trang: nến trước chỗ nối hợp đồng thì dữ liệu cao hơn giá trên trang đúng khoảng nối."""
    return float(D.meta['ROLL_OFFSET']) if D.t[j] < int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp()) else 0.0


def xet_ca(D, T, ca=CA):
    """-> danh sách (đạt hay không, dòng của T hoặc −1) của từng ca kiểm."""
    k = {x: i for i, x in enumerate(zip(T.i_sig.values.tolist(), T.side.values.tolist()))}
    out = []
    for s, sd, mong, them, _ in ca:
        j = nen(D, s)
        x = k.get((j, sd), -1)
        if mong == 'khong':
            ok = x < 0
        elif mong == 'khong_vao':
            ok = x < 0 or T.nhom.values[x] not in bc8.VAO8
        else:
            ok = x >= 0 and T.nhom.values[x] == mong
            if ok and 'sl' in them:
                ok = abs(T.sl.values[x] - lech(D, j) - them['sl']) < 1e-9
            if ok and them.get('trap'):
                ok = bool(T.is_trap.values[x])
            if ok and them.get('tu'):
                ok = bool(T.tu_xn.values[x])
        out.append((bool(ok), x))
    return out


def chuoi_ca(D, T, ca=CA):
    """Chuỗi '20:25✓ 19:55✓ 20:56✗ …': từng ca kiểm đạt hay không."""
    return ' '.join(c[0][11:] + ('✓' if ok else '✗') for c, (ok, _) in zip(ca, xet_ca(D, T, ca)))


def con_dung(D, T, ds=DUNG):
    """Số lệnh của ds (nến xác nhận, phía) có mặt trong T ở mục Tại zone."""
    k = {x: n for x, n in zip(zip(T.i_sig.values.tolist(), T.side.values.tolist()), T.nhom.values)}
    return sum(k.get((nen(D, s), sd)) == 'zone' for s, sd in ds)


def ba_dong(ten, T):
    return [(ten + ' | mọi tín hiệu', T), ('    được vào', T[T.nhom.isin(bc8.VAO8)]), ('    tại zone', T[T.nhom == 'zone'])]


def kq(t):
    return f'{"thắng" if t.res_p == 1 else "thua" if t.res_p == 2 else "hết giờ"} {t.R_p:+.2f}R'


def do_sl(D, S, dem=SL_DEM, buf=trap.BUF):
    """S = các tín hiệu có stop-loss đặt sau bóng trap (sl_src = 't', sl = mép ngoài của bóng ∓ buf). -> ({đệm: bảng đã chấm}, tập chung):
    giữ nguyên từng tín hiệu, chỉ dời stop-loss tới mép ngoài của bóng ∓ đệm ('rau' = tới cột slw: qua râu xa nhất của cụm nến, cách 1 điểm);
    tập chung = các (i_sig, side) chấm được ở mọi cách đặt."""
    S = S.reset_index(drop=True)
    mep = S.sl.values + S.side.values * buf
    R = {}
    for b, _ in dem:
        Y = S.copy()
        Y['sl'] = Y.slw.values if b == 'rau' else mep - Y.side.values * b
        R[b] = v8.trades8(D, Y).reset_index(drop=True)
    return R, set.intersection(*[khoa(T) for T in R.values()])


def trong(T, ks):
    return T[[k in ks for k in zip(T.i_sig.values.tolist(), T.side.values.tolist())]]


def muc_sl(B, S, ten, mot=None):
    """Bảng của mục 6 cho một nhóm tín hiệu S. mot = (i_sig, side) của một lệnh cần in riêng."""
    D = B.D
    R, chung = do_sl(D, S)
    ds = []
    for b, t in SL_DEM:
        ds += [(t, trong(R[b], chung))]
    out = [f'{ten}: {len(S)} tín hiệu, {len(chung)} lệnh chấm được ở mọi cách đặt (tập chung)', bang(B, ds)]
    c1 = trong(R[trap.BUF], chung)
    out += [f'    {t:44s} trừ đang dùng: ' + hieu(D, trong(R[b], chung), c1) for b, t in SL_DEM if b != trap.BUF]
    out.append('  Tập riêng của từng cách đặt (lệnh có stop-loss dưới 2 điểm hoặc từ 30 điểm bị bỏ nên số lệnh khác nhau):')
    out.append(bang(B, [(t, R[b]) for b, t in SL_DEM]))
    if mot is not None:
        for b, t in SL_DEM:
            x = R[b][(R[b].i_sig == mot[0]) & (R[b].side == mot[1])]
            if len(x):
                r = x.iloc[0]; of = lech(D, mot[0])
                out.append(f'    lệnh 759 (sell 05:09 ngày 02/07) — {t:44s}: vào {r.fill - of:.2f}, stop-loss {r.sl - of:.2f} ({r.s:.2f} điểm), đích {r.fill - of + r.side * v2.RR * r.s:.2f} → {kq(r)}')
    return out


def bao_cao():
    """Toàn bộ nội dung của out/ban8_do.txt (một chuỗi, chưa có dấu xuống dòng cuối)."""
    D = data.load('NQ'); m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    P = v8.prep(D)
    B = types.SimpleNamespace(D=D, P=P, m=m, days=len(ses), mid=np.median(ses))
    N = bc.Nguon(D); base = v6.base6(D, P)
    T6 = v6.bang_review(D, v6.prep(D), m, N)[1].reset_index(drop=True)
    T7 = v7.bang_review(D, P, m, N)[1].reset_index(drop=True)
    S8, T8 = v8.bang_review(D, P, m, N); T8 = T8.reset_index(drop=True)
    run = lambda **kw: chay(D, P, m, N, base, **kw)
    T0 = run(**v8.CU7)                                                           # tín hiệu bản 7, bối cảnh bản 8
    assert khoa(T0) == khoa(T7) and len(T0) == len(T7) and np.allclose(T0.sl.values, T7.sl.values), 'công tắc CU7 không ra đúng tín hiệu bản 7'
    Tall = run(**kw_buoc([b for b, _ in BUOC]))
    assert khoa(Tall) == khoa(T8) and np.allclose(Tall.sl.values, T8.sl.values), 'bật đủ chín công tắc phải ra đúng bản 8'
    vao7, vao8 = T7[T7.nhom.isin(bc7.VAO7)], T8[T8.nhom.isin(bc8.VAO8)]
    z8, gt8 = T8[T8.nhom == 'zone'], T8[T8.nhom == 'zone_gt']
    chi_rt = T8.is_rtz.values & (T8.sl_src.values == 'r')
    k7 = khoa(T7)
    moi = np.array([k not in k7 for k in zip(T8.i_sig, T8.side)])
    out = [f'BẢN 8 = BẢN 7 SỬA THEO NHẬN XÉT TRÊN 14 LỆNH CỦA TRANG BẢN 7. NQ, giai đoạn học: {B.days} phiên. R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh (trừ dòng ghi khác).',
           'wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 % (bốc lại theo phiên); thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           'dat = ba dấu: thắng trên hoà vốn ở nửa đầu / ở nửa sau / cận dưới khoảng 90 % của R trên 0 (x = đạt). "Có dấu hiệu" cần cả ba.',
           'Tham số của bản 8 chọn theo ca kiểm (mục 5), không theo các bảng dưới đây. Mọi con số đều đo trên chính giai đoạn đã dùng để viết luật: chưa có gì là kiểm định.',
           f'\n0. BẢN 7 → BẢN 8 ({len(S8)} tín hiệu, {len(T8)} lệnh chấm được; {len(vao8)} lệnh thuộc bản 8)',
           bang(B, [('BẢN 7 (ba bối cảnh được vào của bc7.py)', vao7), ('    tại zone, đảo chiều (mục 1 của trang bản 7)', T7[T7.nhom == 'zone']),
                    ('    tại zone, đi tiếp (mục 4 của trang bản 7, không vào)', T7[T7.nhom == 'zone_tiep']),
                    ('    tại zone, cả hai hướng (gộp như bản 8)', T7[T7.zv_id.values >= 0]),
                    ('tín hiệu bản 7, bối cảnh bản 8 (chỉ đổi bối cảnh)', T0[T0.nhom.isin(bc8.VAO8)]), ('    tại zone', T0[T0.nhom == 'zone']),
                    ('    zone đã thành vùng giá trị (không vào)', T0[T0.nhom == 'zone_gt']),
                    ('BẢN 8 (tín hiệu mới + bối cảnh mới)', vao8), ('    có bóng trap', vao8[vao8.is_trap]),
                    ('    không bóng trap (năm loại cũ)', vao8[~vao8.is_trap & ~chi_rt[vao8.index]]), ('    chỉ có retest zone đã phá', vao8[chi_rt[vao8.index]]),
                    ('BẢN 8, một vị thế một lúc', vao8[dedup(vao8)]),
                    ('mọi tín hiệu bản 7 (chưa lọc bối cảnh)', T7), ('mọi tín hiệu bản 8 (chưa lọc bối cảnh)', T8),
                    ('    có ở cả hai bản', T8[~moi]), ('    chỉ bản 8 có', T8[moi]),
                    ('    chỉ bản 7 có (bản 8 đã bỏ hoặc xác nhận ở nến khác)', T7[[k not in khoa(T8) for k in zip(T7.i_sig, T7.side)]])]),
           '  Bản 8 trừ bản 7 (các lệnh được vào): ' + hieu(D, vao8, vao7),
           '  Tại zone bản 8 trừ tại zone bản 7 (cả hai hướng): ' + hieu(D, z8, T7[T7.zv_id.values >= 0])]

    # ------------------------------------------------ 1. theo bối cảnh
    ds = []
    for k in bc8.NHOM8:
        x = T8[T8.nhom == k]; r = chi_rt[x.index]
        ds += [(bc8.TEN8[k] + ('' if k in bc8.VAO8 else '  [không vào]'), x), ('    có bóng trap', x[x.is_trap]), ('    không bóng trap (năm loại cũ)', x[~x.is_trap & ~r]),
               ('    chỉ có retest zone đã phá', x[r])]
    out += ['\n1. BẢN 8 THEO BỐI CẢNH × BẰNG CHỨNG', bang(B, [d for d in ds if len(d[1])])]

    # ------------------------------------------------ 2. tại zone: một mục
    q = z8.zv_qua.values
    ds = [('Tại zone (zone còn hiệu lực)', z8), ('    lệnh ngược hướng giá đã đi tới zone', z8[z8.zv_dc.values]), ('    lệnh cùng hướng giá đã đi tới zone', z8[~z8.zv_dc.values]),
          ('    lần quay lại đầu tiên sau khi zone bị phá', z8[z8.zv_rt.values]), ('    các lần ghé khác', z8[~z8.zv_rt.values]),
          ('    nến xác nhận đóng trong zone', z8[z8.zv_vt.values == 'trong']), ('    nến xác nhận đóng đã xuyên qua zone', z8[z8.zv_vt.values == 'qua']),
          ('    nến xác nhận đóng còn ở phía giá tới', z8[z8.zv_vt.values == 'truoc']),
          ('    zone chưa bị giá đóng cửa xuyên qua lần nào', z8[q == 0]), ('    zone đã bị xuyên 1 – 3 lần', z8[(q >= 1) & (q <= 3)]),
          ('    zone đã bị xuyên từ 4 lần (chưa có range đè lên)', z8[q >= 4]),
          ('Zone đã thành vùng giá trị  [không vào]', gt8), ('    lệnh ngược hướng giá đã đi tới zone', gt8[gt8.zv_dc.values]),
          ('    lệnh cùng hướng giá đã đi tới zone', gt8[~gt8.zv_dc.values])]
    out += ['\n2. TẠI ZONE — MỘT MỤC (các dòng thụt vào chỉ để người học phân tích, bản 8 không lọc theo chúng)', bang(B, ds),
            '  Zone còn hiệu lực trừ zone đã thành vùng giá trị: ' + hieu(D, z8, gt8),
            '  Ngược hướng giá tới trừ cùng hướng giá tới (zone còn hiệu lực): ' + hieu(D, z8[z8.zv_dc.values], z8[~z8.zv_dc.values])]

    # ------------------------------------------------ 3. tách từng thay đổi (cộng dồn)
    V, on = [('0 tín hiệu bản 7', T0)], []
    for b, t in BUOC:
        on.append(b)
        V.append((f'{b} + {t}', T8 if len(on) == len(BUOC) else run(**kw_buoc(on))))
    ds, cu = [], None
    for ten, T in V:
        ds += ba_dong(ten, T)
        if cu is not None:
            ds.append(('    lệnh mới so với dòng trên (mọi tín hiệu)', T[[k not in cu for k in zip(T.i_sig, T.side)]]))
        cu = khoa(T)
    out += ['\n3. TÁCH TỪNG THAY ĐỔI CỦA TÍN HIỆU (cộng dồn; bối cảnh luôn là của bản 8)', bang(B, ds),
            '  Ca kiểm của vòng này đạt ở từng bước (✓ = đúng như người học nhận xét):'] + [f'    {ten:62s} {chuoi_ca(D, T)}' for ten, T in V]
    out += ['  Lệnh bỏ lỡ của vòng 4 còn mặt ở từng bước:'] + [f'    {ten:62s} {co_lenh(D, T)}' for ten, T in V]

    # ------------------------------------------------ 4. bỏ từng thay đổi
    L = [('bản 8', T8)]
    for b, t in BUOC:
        L.append((f'bỏ {b} ({t})', run(**kw_buoc([x for x, _ in BUOC if x != b]))))
    ds = []
    for ten, T in L:
        ds += [(ten + ' | được vào', T[T.nhom.isin(bc8.VAO8)]), ('    tại zone', T[T.nhom == 'zone'])]
    out += ['\n4. BỎ TỪNG THAY ĐỔI RA KHỎI BẢN 8', bang(B, ds), '  Ca kiểm của vòng này:'] + [f'    {ten:66s} {chuoi_ca(D, T)}' for ten, T in L]

    # ------------------------------------------------ 5. ca kiểm
    out.append('\n5. CA KIỂM\n5a. Mười lăm ca của vòng này (nến xác nhận, giờ VN; giá in theo trang — trước 15/09 thấp hơn giá của dữ liệu đã nối hợp đồng 294 điểm)')
    mong = dict(zone='phải có lệnh ở mục Tại zone', khong='phải KHÔNG có lệnh', khong_vao='phải không được vào')
    for (s, sd, w, them, ghi), (ok, x) in zip(CA, xet_ca(D, T8)):
        j = nen(D, s)
        if x >= 0:
            r = T8.iloc[x]; of = lech(D, j)
            co = (f'lệnh số {x + 1:4d} · {bc8.TEN8[r.nhom]:26s} · {r.ten[:52]:52s} · vào {r.fill - of:.2f}, stop-loss {r.sl - of:.2f} ({r.s:.2f} điểm) · {kq(r)}')
        else:
            co = 'không có lệnh'
        out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} {"ĐẠT     " if ok else "CHƯA ĐẠT"} ({mong[w]}) · {co}   ← {ghi}')
    out.append('  Hai lệnh có nhận xét nhưng không viết thành luật:')
    for s, sd, ghi in DE_NGO:
        x = T8[(T8.i_sig == nen(D, s)) & (T8.side == sd)]
        out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} ' + (f'lệnh số {x.index[0] + 1} · {bc8.TEN8[x.nhom.values[0]]} · {kq(x.iloc[0])}' if len(x) else 'không có lệnh') + f'   ← {ghi}')
    out.append('5b. Tám lệnh bỏ lỡ của vòng 4 (r27.BO_LO)')
    for s, sd, w, ghi in BO_LO:
        x = T8[(T8.i_sig == nen(D, s)) & (T8.side == sd)]
        if len(x):
            r = x.iloc[0]; of = lech(D, int(r.i_sig))
            out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} lệnh số {x.index[0] + 1:4d} · {bc8.TEN8[r.nhom]:26s} · {r.ten[:52]:52s} · vào {r.fill - of:.2f}, stop-loss {r.sl - of:.2f} ({r.s:.2f} điểm) · '
                       f'{kq(r)} · {"ĐÚNG" if r.nhom == w else "SAI bối cảnh (cần " + w + ")"}')
        else:
            out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} KHÔNG CÓ LỆNH   ← {ghi}')
    KC = kiem_cu(T6, T8)
    out.append(f'5c. 25 lệnh của trang bản 6 được nhắc trong nhận xét vòng 4: {sum(x >= 0 and d == 0 for _, x, d in KC)} lệnh còn nguyên (cùng nến xác nhận), '
               f'{sum(x >= 0 and d > 0 for _, x, d in KC)} lệnh nay xác nhận sớm hơn trên cùng nến trap, {sum(x < 0 for _, x, _ in KC)} lệnh mất')
    for n, x, d in KC:
        w = T6.iloc[n - 1]
        if x < 0:
            out.append(f'  lệnh {n} bản 6: KHÔNG CÒN trong bản 8')
            continue
        r = T8.iloc[x]
        out.append(f'  lệnh {n:4d} bản 6 ({kq(w)}) → lệnh {x + 1:4d} bản 8 · {bc8.TEN8[r.nhom]}' + ('' if r.nhom in bc8.VAO8 else '  [không vào]')
                   + (f' · xác nhận sớm hơn {d} nến, {kq(r)}' if d else '') + ('' if abs(r.sl - w.sl) < 1e-9 else f' · stop-loss {r.sl - lech(D, int(r.i_sig)):.2f} thay vì {w.sl - lech(D, int(w.i_sig)):.2f}, {kq(r)}'))
    k8 = {k: x for x, k in enumerate(zip(T8.i_sig.values.tolist(), T8.side.values.tolist()))}
    dg = [(s, sd, k8.get((nen(D, s), sd), -1)) for s, sd in DUNG]
    out.append(f'5d. {len(DUNG)} lệnh tại zone người học đã chấm là vào đúng (hai vòng): {sum(x >= 0 and T8.nhom.values[x] == "zone" for _, _, x in dg)} lệnh nằm ở mục Tại zone của bản 8. Lệch:')
    out += [f'  {s[5:]} {"buy" if sd > 0 else "sell"}: ' + ('không có lệnh' if x < 0 else bc8.TEN8[T8.nhom.values[x]]) for s, sd, x in dg if x < 0 or T8.nhom.values[x] != 'zone']

    # ------------------------------------------------ 6. stop-loss ngay tại bóng trap
    st = S8.is_trap.values & (S8.sl_src.values == 't')
    j759 = (nen(D, '2026-07-02 05:09'), -1)
    out += ['\n6. STOP-LOSS NGAY TẠI BÓNG TRAP (yêu cầu ở nhận xét lệnh 759). Giữ nguyên từng lệnh, chỉ dời stop-loss; đích luôn = 2 lần stop-loss.',
            '   "Mép ngoài của bóng" = mép xa giá vào của hàng 8 tick chứa bóng trap xa nhất (không vượt râu nến). Bản 8 đặt stop-loss cách mép đó 1 điểm.',
            '6a. Lệnh TẠI ZONE có bóng trap (đúng nhóm người học hỏi)'] + muc_sl(B, S8[st & (S8.nhom.values == 'zone')], 'Tại zone, có bóng trap', j759)
    out += ['6b. Cùng phép đo trên nhóm rộng hơn (để biết kết quả ở 6a có phải ngẫu nhiên của mẫu nhỏ)'] + muc_sl(B, S8[st & S8.nhom.isin(bc8.VAO8).values], 'Ba bối cảnh được vào, có bóng trap')
    out += muc_sl(B, S8[st], 'Mọi tín hiệu có bóng trap')
    ds = []
    for b in (0.25, 0.0):
        T = run(trap_kw=dict(buf=b))
        ds += [(f'đệm {b:g} điểm, dựng lại cả tín hiệu | tại zone, có bóng trap', T[(T.nhom == 'zone') & T.is_trap]), ('    được vào', T[T.nhom.isin(bc8.VAO8)])]
    out += ['6c. Dựng lại cả bảng tín hiệu với đệm mới (stop-loss ngắn lại làm thêm / bớt vài lệnh qua các cửa "stop-loss ≤ 3 lần biên độ, dưới 30 điểm"); dòng đối chiếu: bản 8',
            bang(B, [('bản 8 (đệm 1 điểm) | tại zone, có bóng trap', z8[z8.is_trap]), ('    được vào', vao8)] + ds)]

    # ------------------------------------------------ 7. zone đã thành vùng giá trị
    Z = N.Z
    H = bc8.het_hieu_luc(Z, P, D.seg, N.rg(1)['ranges'])
    dk = lambda X: [nen(D, s) in set(X.i_sig[(X.side == sd) & (X.nhom == 'zone_gt')].values.tolist()) for s, sd in DUNG]
    j748 = nen(D, '2026-07-01 23:12')
    out += ['\n7. ZONE ĐÃ THÀNH VÙNG GIÁ TRỊ (lệnh 748). Luật tạm của bc8: giá đóng cửa đã đổi bên qua zone ≥ 4 lần VÀ đã có một range đẹp M1 được xác nhận đè lên zone.',
            f'  {len(Z)} zone; {int((H.gt_qua >= 0).sum())} zone bị xuyên đủ 4 lần, {int((H.gt_rg >= 0).sum())} zone có range đè lên, {int((H.gt_tu < bc8.XA).sum())} zone hết hiệu lực trước lúc hết hạn. '
            f'Lệnh rơi vào mục này: {len(gt8)} lệnh ở {gt8.zv_id.nunique()} zone, {len(np.unique(D.sess[gt8.i_sig.values]))} phiên.',
            '  Lưới (tín hiệu giữ nguyên của bản 8, chỉ xếp lại bối cảnh). "đụng" = số lệnh trong ' + str(len(DUNG)) + ' lệnh tại zone người học đã chấm đúng bị xếp vào mục không vào; "748" = lệnh 748 có bị loại không']
    ds, ghi = [], []
    for nq, rg in ((2, True), (3, True), (4, True), (5, True), (6, True), (8, True), (2, False), (4, False), (6, False), (8, False), (0, True)):
        X = bc8.context8(D, P, T8[['side', 'i_k0', 'i_sig', 's0']], N=N, n_qua=nq, can_rg=rg)
        X = pd.concat([T8[['side', 'i_sig']], X[['nhom']]], axis=1)
        ten = (f'xuyên ≥ {nq} lần' if nq else 'không cần xuyên') + (' + có range' if rg else ', không cần range') + ('  ← BẢN 8' if (nq, rg) == (bc8.N_QUA, True) else '')
        ds += [(ten + ' | tại zone', T8[(X.nhom == 'zone').values]), ('    zone đã thành vùng giá trị', T8[(X.nhom == 'zone_gt').values])]
        ghi.append(f'    {ten:44s} đụng {sum(dk(X))} / {len(DUNG)} · 748 {"bị loại" if ((X.i_sig == j748) & (X.side == 1) & (X.nhom == "zone_gt")).any() else "CÒN"}')
    out += [bang(B, ds)] + ghi
    x = T8[(T8.i_sig == j748) & (T8.side == 1)]
    if len(x):
        r = x.iloc[0]; h = H.loc[int(r.zv_id)]
        gio = lambda i: pd.Timestamp(int(D.t[int(i)]) + 7 * 3600, unit='s').strftime('%H:%M')
        out.append(f'  Zone của lệnh 748 ({r.zv_label}): bị xuyên lần thứ 4 lúc {gio(h.gt_qua)}, range đè lên được xác nhận lúc {gio(h.gt_rg)} → hết hiệu lực từ {gio(h.gt_tu)}; '
                   f'nến xác nhận của lệnh 748 là 23:12 nên luật này {"KHÔNG bỏ được" if r.nhom != "zone_gt" else "bỏ được"} lệnh 748.')

    # ------------------------------------------------ 8. lưới tham số
    G = [('bản 8', T8)]
    for ten, kw in (('K_DL = 3 %', dict(kdl=0.03, trap_kw=dict(kdl=0.03), rtz_kw=dict(kdl=0.03))), ('K_DL = 10 %', dict(kdl=0.10, trap_kw=dict(kdl=0.10), rtz_kw=dict(kdl=0.10))),
                    ('K_DL = 20 %', dict(kdl=0.20, trap_kw=dict(kdl=0.20), rtz_kw=dict(kdl=0.20))),
                    ('AR_CAP = 20 điểm', dict(ar_cap=20.0)), ('AR_CAP = 25 điểm', dict(ar_cap=25.0)), ('AR_CAP = 40 điểm', dict(ar_cap=40.0)),
                    ('KILL_TOL = 2 điểm', dict(trap_kw=dict(kill_tol=2.0))), ('KILL_TOL = 4 điểm', dict(trap_kw=dict(kill_tol=4.0))), ('không huỷ nến trap', dict(trap_kw=dict(kill=0))),
                    ('G_TRAP = 6 nến', dict(trap_kw=dict(G=6))), ('G_TRAP = 10 nến', dict(trap_kw=dict(G=10)))):
        G.append((ten, run(**kw)))
    ds = []
    for ten, T in G:
        ds += [(ten + ' | được vào', T[T.nhom.isin(bc8.VAO8)]), ('    tại zone', T[T.nhom == 'zone'])]
    out += ['\n8. LƯỚI THAM SỐ (mỗi dòng đổi MỘT tham số so với bản 8)', bang(B, ds), f'  Ca kiểm của vòng này, và số lệnh trong {len(DUNG)} lệnh tại zone đã chấm đúng còn ở mục Tại zone:'] + [f'    {ten:24s} {chuoi_ca(D, T)} · {con_dung(D, T)} / {len(DUNG)}' for ten, T in G]
    return '\n'.join(out)


def main():
    s = bao_cao()
    with open(os.path.join(HERE, 'out', 'ban8_do.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
