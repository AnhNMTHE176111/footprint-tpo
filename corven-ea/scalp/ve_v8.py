# -*- coding: utf-8 -*-
"""Dựng trang xem từng lệnh của BẢN 8 (v8.py + bc8.py) — CHỈ NQ, CHỈ giai đoạn học (tới 16/10/2026).

    python ve_v8.py              # bảng v8.bang_review (tín hiệu + bối cảnh bản 8)  -> out/xem_lenh_v8.html
    --out <file>                 # ghi ra chỗ khác

Dùng chung khuôn ve_sl.template.html, mọi lớp vẽ của ve_v6.py và các hàm phụ của ve_v7.py; dữ liệu trang cùng dạng với trang bản 7.
Khác trang bản 7:
  · MỘT mục "Tại zone": lệnh ngược hay cùng hướng giá đã đi tới zone đều nằm chung (lời dặn kèm file nhan-xet-lenh-v7-vong1.csv). Hướng giá tới
    vẫn ghi ở dòng "Zone" của từng lệnh và có hai bộ lọc để người học tự phân tích. Sáu mục: ba mục được vào (tại zone, phá range rồi retest,
    thuận cấu trúc) rồi ba mục KHÔNG vào (zone đã thành vùng giá trị, đang trong range, không có bối cảnh).
  · Số thứ tự lệnh = số dòng của v8.bang_review + 1, khác hẳn số của trang bản 7 → khoá lưu nhận xét và tên file xuất đổi sang v8.
  · Dòng "Zone" ghi thêm: giá đóng cửa đã xuyên qua zone mấy lần, và zone đã thành vùng giá trị từ lúc nào (nếu có).
  · Dòng "SL đặt" của lệnh bóng trap luôn ghi mép ngoài của bóng nằm ở giá nào; nếu các nến sau nến trap đã chạm qua mức stop-loss trước khi
    vào lệnh thì ghi rõ (stop-loss của bản 8 luôn sau bóng trap, không dời ra sau râu nến xác nhận nữa).
  · Bộ lọc: lệnh mới so với bản 7, lệnh liên quan tới nhận xét trên trang bản 7 (r28_ban8.CA), lệnh liên quan tới nhận xét vòng 4, hai hướng tại
    zone, zone đã bị xuyên từ 4 lần, stop-loss đã bị chạm qua trước khi vào.
Trang chỉ để người học soi từng lệnh: chưa có lợi thế nào được kiểm định (out/ban8_do.txt), ghi ngay ở dòng "Lưu ý" của trang."""
import argparse, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import bc, bc7, bc8, bong, v2, v6, v7, v8, ve_sl, ve_v6, ve_v7
from trap import data, BUF
import ctx   # noqa: E402
import rv
import r27_ban7 as r27
import r28_ban8 as r28
from r1_mo_sl import post_mortem
from ve_v6 import q, vn, gon, GIO_INFO, DONG_SOM
from ve_v7 import gia_nang_nhat, gia_trang, nen_cham, ghi, K7, KL7, iRT, iTU, iRT0, WL, VT

# mục theo thứ tự trên trang: ba mục được vào rồi ba mục không vào
MUC = [('zone', 'Tại zone',
        'giá đang ghé một zone hợp lưu còn hiệu lực: sau lần ra xa gần nhất đã có nến chạm zone, và giá đóng chưa lệch khỏi zone quá một lần chiều cao zone. Lệnh buy hay sell, '
        'ngược hay cùng hướng giá đã đi tới zone, đều nằm chung ở mục này để tự phân tích hướng: dòng <b>Zone</b> của từng lệnh ghi giá tới từ phía nào, bộ lọc có sẵn hai hướng. '
        'Zone đứng trước mọi bối cảnh khác'),
       ('pha_range', 'Phá range rồi retest',
        'không ở zone nào; range đã được xác nhận phá đúng phía lệnh (trong 60 nến M1), sau nến xác nhận phá giá quay về chạm lại cạnh đó rồi đóng cửa vẫn ở ngoài range'),
       ('thuan_ct', 'Thuận cấu trúc',
        'không ở zone nào; vừa có BOS hoặc CHoCH về phía lệnh, giá lùi lại (nông hay sâu) mà chưa chạm mốc bảo vệ. <b>Hồi sâu</b> = đã lùi ít nhất 3 lần nến thường, <b>hồi nông</b> = chưa tới'),
       ('zone_gt', 'Không vào: zone đã thành vùng giá trị',
        f'giá đang ghé một zone mà giá đóng cửa đã đổi bên qua zone ít nhất {bc8.N_QUA} lần VÀ đã có một range được xác nhận đè lên zone: zone bị quét qua quét lại, không còn là mốc để canh lệnh. '
        'Đứng ngoài mọi lệnh tại zone đó cho tới khi zone hết hạn, kể cả khi thuận cấu trúc. Luật tạm, viết từ nhận xét lệnh 748 của trang bản 7'),
       ('range', 'Không vào: đang trong range', 'không ở zone nào; có tín hiệu nhưng giá còn trong một range chưa bị phá, nên đứng ngoài'),
       ('khac', 'Không vào: không có bối cảnh', 'có tín hiệu nhưng không thuộc bối cảnh nào ở ba mục đầu, nên đứng ngoài')]
CTX = [m[0] for m in MUC]
SL_INFO = ('lệnh có bóng trap: LUÔN sau bóng trap xa nhất (mép ngoài của hàng 8 tick chứa bóng, không vượt râu nến), cách 1 điểm — không dời ra sau râu nến xác nhận nữa; '
           'không có bóng trap thì sau mép xa của chuỗi; còn lại sau râu xa nhất của cụm nến, cách 1 điểm; bỏ lệnh có SL từ 30 điểm trở lên')
FILTERS = ['Có bóng trap', 'Có phân kỳ CVD', 'Có kiệt sức', 'Có hấp thụ', 'Có test lại chuỗi', 'Có retest zone đã phá', 'Nến trap tự xác nhận', 'Lệnh mới so với bản 7',
           'Lệnh liên quan tới nhận xét trên trang bản 7', 'Lệnh liên quan tới nhận xét vòng 4 (trang bản 6)', 'Zone: lệnh ngược hướng giá đã đi tới', 'Zone: lệnh cùng hướng giá đã đi tới',
           'Zone: lần quay lại đầu tiên sau khi bị phá', 'Zone: giá đóng trong zone', 'Zone: giá đóng đã xuyên qua zone', 'Zone: giá đóng còn ở phía giá tới',
           f'Zone: đã bị xuyên qua từ {bc8.N_QUA} lần', 'SL đã bị chạm qua trước khi vào lệnh', 'Thuận cấu trúc lớn', 'Ngược cấu trúc lớn', 'Phá range thất bại', 'Từ hai bối cảnh trở lên',
           'Thuận cấu trúc: hồi nông', 'Thuận cấu trúc: hồi sâu', 'Thuận cấu trúc: sau CHoCH', 'Thuận cấu trúc: sau BOS']


# ---------------------------------------------------------------- lệnh của bản 8
def gio_vn(D, i):
    """Nến i → 'HH:MM ngày dd/mm' (giờ VN)."""
    return pd.Timestamp(int(D.t[int(i)]) + 7 * 3600, unit='s').strftime('%H:%M ngày %d/%m')


def sl_cham(P, T):
    """Mảng cờ theo từng lệnh: stop-loss đặt sau bóng trap mà các nến SAU nến trap xa nhất, tới hết nến xác nhận, đã chạm qua mức đó (buy: có đáy
    ≤ stop-loss). Nến trap tự xác nhận và lệnh không đặt stop-loss theo bóng trap: False."""
    out = np.zeros(len(T), bool)
    l, h = P['l'], P['h']
    for x, (a, b, sd, sl, src, tr) in enumerate(zip(T.k0_TRAPB.values, T.i_sig.values, T.side.values, T.sl.values, T.sl_src.values, T.is_trap.values)):
        if tr and src == 't' and b > a >= 0:
            out[x] = (l[a + 1:b + 1].min() <= sl) if sd > 0 else (h[a + 1:b + 1].max() >= sl)
    return out


def sl_text8(D, w, cham):
    """Stop-loss nằm sau cái gì (đọc lại từ kết quả). Lệnh bóng trap: luôn ghi mép ngoài của bóng nằm ở giá nào."""
    sd = int(w.side)
    if w.sl_src == 'r':
        t = 'qua râu xa nhất của các nến từ lúc chạm zone tới nến xác nhận'
    elif w.sl_src == 'w':
        t = 'qua râu xa nhất của cụm nến setup'
    elif w.sl_src == 't':
        t = f'sau bóng trap xa nhất: mép ngoài của bóng ở {gia_trang(D, int(w.i_fill), w.sl + sd * BUF)}, stop-loss cách đó {gon(BUF)} điểm'
        if cham:
            t += ' (các nến sau nến trap đã chạm qua mức này trước khi vào lệnh)'
    else:
        t = 'ngay sau mép chuỗi mất cân bằng'
    return t + (f' — đặt qua râu thì cách {gon(abs(w.fill - w.slw))} điểm' if abs(w.slw - w.sl) > 1e-9 else '')


def ben_thang8(w):
    """Dòng "bên thắng". Lệnh bóng trap có thể đạt nhờ đóng vượt cực trị của nến trap (v8._xn8), khi đó không có cột w_* nào bật; lệnh chỉ có
    retest zone đã phá thì ghi điều kiện của nến xác nhận retest (v8._rtz8)."""
    t = ve_v6.ben_thang(w)
    if t:
        return t
    if w.sl_src == 'r':                                   # chỉ có retest zone đã phá: dòng của them_rtz không có cột w_* nào bật
        return f'nến xác nhận đóng mạnh {"lên trên" if w.side > 0 else "xuống dưới"} zone (thân và delta thuận lệnh, râu phía đóng cửa không quá 1/3 biên độ)'
    if not w.is_trap:
        return t
    return 'nến trap tự đóng về phía lệnh' if w.tu_xn else ('đóng vượt đỉnh nến trap' if w.side > 0 else 'đóng dưới đáy nến trap')


def lenh_8(D, m, A, N=None):
    """-> P, T, danh sách theo từng lệnh dict(kind, tf, key, mark, div, tag, chu = [bên thất bại, bên thắng, stop-loss]), ma trận bằng chứng (n × 6:
    bóng trap, phân kỳ, kiệt sức, hấp thụ, test lại chuỗi, retest zone đã phá), cờ stop-loss đã bị chạm qua.
    Tín hiệu + bối cảnh lấy NGUYÊN từ v8.bang_review(D, P, m) → (S, T): số thứ tự lệnh trên trang = số dòng của T + 1."""
    N = ve_v6.nguon(D) if N is None else N
    P = v8.prep(D); T = v8.bang_review(D, P, m, N)[1].reset_index(drop=True)
    return (P, T) + chu_lenh(D, P, T, A, N)


def chu_lenh(D, P, T, A, N):
    """Ba phần sau của lenh_8 cho một bảng lệnh T có sẵn (các cột của v8.signals8 + v8.trades8, sắp theo i_sig): danh sách dict theo từng lệnh, ma
    trận bằng chứng, cờ stop-loss đã bị chạm qua. Trang bản 9 (ve_v9.py) dùng lại hàm này với bảng chỉ gồm lệnh tại zone."""
    assert (np.diff(T.i_sig.values) >= 0).all(), 'bảng lệnh phải sắp theo i_sig'
    cham = sl_cham(P, T)
    iK, out, ev = v6.iK, [], []
    for x, w in enumerate(T.itertuples()):
        sd, j = int(w.side), int(w.i_sig)
        kem = {k: bool(getattr(w, 'kem_' + c, False)) for k, c in (('DIV', 'div'), ('EXH', 'exh'), ('ABS', 'abs'))}
        d1, d2 = bool(w.is_div1), bool(w.is_div2)
        co = [(k, bool(ok) or kem.get(k, False), int(i), int(tf)) for k, ok, i, tf in
              (('TRAPB', w.is_trap, w.k_TRAPB, 1), ('DIV', d1 or d2, w.k_DIV, 1), ('EXH', w.is_exh, w.k_EXH, w.exh_tf), ('STKR', w.is_stk, w.k_STKR, w.stk_tf),
               ('ABS', w.is_abs, w.k_ABS, 1))]
        ev.append([ok for _, ok, _, _ in (co[0], co[1], co[2], co[4], co[3])] + [bool(w.is_rtz)])
        co = sorted([c for c in co if c[1]], key=lambda c: kem.get(c[0], False))      # bằng chứng tự ra lệnh đứng tên trước bằng chứng đi kèm
        chu = dict(TRAPB='bóng trap' + (' (nến trap tự đóng mạnh, không chờ nến sau)' if w.tu_xn else ''), DIV='phân kỳ CVD', EXH='kiệt sức',
                   ABS=f'hấp thụ ({int(w.n_dot)} bóng {"sell" if sd > 0 else "buy"} bị vượt qua)')
        why = [chu[k] + (' (đi kèm)' if kem.get(k) else '') for k, *_ in co if k != 'STKR']
        if w.is_rtz:
            why.append(f'zone bị phá {"lên" if sd > 0 else "xuống"} rồi giá quay lại test, có bóng {"sell" if sd > 0 else "buy"} bị kẹt sau giá đóng')
        if w.sl_src == 'r':                                                  # chỉ có retest zone đã phá
            key = nen_cham(P, N.Z, w)
            kind, tf, mark = (iRT0 if key == j else iRT), 1, []
        else:
            kd, _, key, tf = co[0]
            kind = iTU if (kd == 'TRAPB' and w.tu_xn) else iK(kd)
            mark = [[i, v2.KEY_LABEL[iK(k)]] for k, _, i, _ in co[1:] if i >= A]
            if w.is_trap:
                mark.insert(0, [int(w.k0_TRAPB), 'Nến trap'])
        div = None
        if (d1 or d2 or kem['DIV']) and w.k_DIV >= A and w.d_ref >= A:
            div = (int(w.d_ref), int(w.k_DIV), [int(round(w.d_ref_cvd)), int(round(w.d_cvd))] if np.isfinite(w.d_cvd + w.d_ref_cvd) else None)
        out.append(dict(kind=kind, tf=max(tf, 1), key=key if key >= A else j, mark=mark, div=div, tag=w.ten, chu=[', '.join(why), ben_thang8(w), sl_text8(D, w, cham[x])]))
    return out, np.array(ev, bool).reshape(len(T), 6), cham


# ---------------------------------------------------------------- chữ bối cảnh
def chu_zone8(D, w, zten):
    """Dòng "Zone": giá tới từ phía nào, lệnh ngược hay cùng hướng đó (chỉ ghi, không dùng để lọc), zone đã bị xuyên mấy lần, còn hiệu lực không."""
    if w.zv_id < 0:
        return 'không ghé zone nào'
    s = f'{zten} (giá tới từ {"trên" if w.zv_den > 0 else "dưới"}' + ('; lần quay lại đầu tiên sau khi zone bị phá' if w.zv_rt else '') + '; ' + VT[w.zv_vt].format(d=gon(w.zv_dist))
    s += f'; giá đóng cửa đã xuyên qua zone {int(w.zv_qua)} lần)' if w.zv_qua else '; giá đóng cửa chưa xuyên qua zone lần nào)'
    s += f' → lệnh {"buy" if w.side > 0 else "sell"} ' + ('ngược' if w.zv_dc else 'cùng') + ' hướng giá đã đi tới'
    if w.zv_gt:
        s += f' — zone đã thành vùng giá trị từ {gio_vn(D, w.zv_gt_tu)} (bị xuyên đủ {bc8.N_QUA} lần và có range đè lên): không vào'
    return s


def chu_boi_canh8(D, w, thu, zten):
    """Năm chuỗi ứng với WL cho một lệnh của bản 8. Dòng cấu trúc, range, cấu trúc lớn lấy nguyên cách viết của trang bản 6."""
    _, s, r, _, big = ve_v6.chu_boi_canh(w._replace(nhom=w.nhom6), thu, '')
    c = bc8.TEN8[w.nhom] + (f' (hồi {w.ct_hoi}, sau {w.ct_pha})' if w.nhom == 'thuan_ct' else '' if w.nhom in bc8.VAO8 else ' (không vào)')
    return [c, s, r, chu_zone8(D, w, zten), big]


def luu_y(B, T7, T, ca):
    """Dòng "Lưu ý" của trang, tính lại từ chính hai bảng lệnh và danh sách ca kiểm (kết quả của r28.xet_ca)."""
    def so(X):
        r = rv.line(B, X, '')
        return f'{vn(r["n"], 0)} lệnh, thắng {vn(100 * r["wr_lo"])} %, ' + f'{r["R_lo"]:+.2f}'.replace('.', ',').replace('-', '−') + 'R mỗi lệnh'
    a, b, z = T7[T7.nhom.isin(bc7.VAO7)], T[T.nhom.isin(bc8.VAO8)], T[T.nhom == 'zone']
    hv = vn(100 * rv.line(B, b, '')['hoa_von'])
    hong = [c[4].split(':')[0] for c, (ok, _) in zip(r28.CA, ca) if not ok]
    return (f'bản 8 sửa theo nhận xét trên 14 lệnh của trang bản 7: đạt {sum(ok for ok, _ in ca)} / {len(ca)} ca kiểm' + (f' (chưa đạt: {", ".join(hong)})' if hong else '') + '. '
            f'Các mục được vào — bản 7: {so(a)}; bản 8: {so(b)} (hoà vốn {hv} %). Riêng mục Tại zone của bản 8: {so(z)}. '
            'Mọi con số đo trên chính giai đoạn đã dùng để viết luật nên CHƯA có lợi thế nào được kiểm định: trang này để soi từng lệnh, chưa phải luật để vào tiền thật')


def muc_info(D, T, kb, ses, ghi_chu):
    B, out = types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), []
    for j, (_, t, mo_ta) in enumerate(MUC):
        a = [['Bối cảnh', mo_ta], ['SL', SL_INFO], ['Giờ tin', GIO_INFO]]
        if (kb == j).any():
            a.append(ve_v6.so_do(B, T[kb == j], t))
        out.append(dict(t=t, a=a))
    vao = np.isin(kb, [CTX.index(k) for k in bc8.VAO8])
    return out, [['Lưu ý', ghi_chu], ['SL', SL_INFO], ['Giờ tin', GIO_INFO], ['Số đo ba mục được vào', ve_v6.so_do(B, T[vao], 'vào')[1]],
                 ['Số đo mọi tín hiệu', ve_v6.so_do(B, T, 'Tất cả')[1]]]


# ---------------------------------------------------------------- dựng trang
def build(D=None):
    """-> (dữ liệu trang, T)."""
    D = data.load('NQ') if D is None else D
    C, Bg = ctx.load('NQ'), bong.load(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    G = ve_v6.nguon(D)
    P, T, L, ev, cham = lenh_8(D, m, A, G)
    st = G.st(3.0, 'P'); assert T.columns.is_unique
    Pm = post_mortem(D, T)
    T6 = v6.bang_review(D, v6.prep(D), m, G)[1].reset_index(drop=True)           # bảng của trang bản 6 và bản 7: để biết lệnh nào mới, lệnh nào đã được nhận xét
    T7 = v7.bang_review(D, P, m, G)[1].reset_index(drop=True)
    khoa = lambda X: list(zip(X.i_sig.values.tolist(), X.side.values.tolist()))
    k7, kt = set(khoa(T7)), khoa(T)
    ca = r28.xet_ca(D, T)
    lq7 = {x for _, x in ca if x >= 0} | {x for x, k in enumerate(kt) if k in {(r28.nen(D, s), sd) for s, sd, _ in r28.DE_NGO}}      # dòng của T ứng với nhận xét trên trang bản 7
    v4 = {x for _, x, _ in r27.kiem_cu(T6, T) if x >= 0} | {x for x, k in enumerate(kt) if k in {(r27.nen(D, s), sd) for s, sd, *_ in r27.BO_LO}}
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64)
    dd = np.c_[dd, gia_nang_nhat(D, A, dd.tolist())].tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    Z = G.Z; out = ve_sl.base(D, C, N, dd, bt, A, Z)
    zi = Z.index[(Z.i_known < N) & (Z.i_exp > A)]; zt = {int(z): x for x, z in enumerate(zi)}      # cùng phép lọc với ve_sl.base
    assert len(zi) == len(out['z'])
    thu = ve_v6.bos_thu(st['breaks'], D.n)
    kb = np.array([CTX.index(x) for x in T.nhom])
    tz = T.zv_id.values >= 0
    co = [ev, T.tu_xn, [x not in k7 for x in kt], [x in lq7 for x in range(len(T))], [x in v4 for x in range(len(T))], tz & T.zv_dc.values, tz & ~T.zv_dc.values, tz & T.zv_rt.values]
    co += [tz & (T.zv_vt.values == v) for v in ('trong', 'qua', 'truoc')] + [tz & (T.zv_qua.values >= bc8.N_QUA), cham]
    co += [T.big > 0, T.big < 0, T.brk_fail, T.hop8 >= 2] + [(T.nhom == 'thuan_ct') & (T[k] == v) for k, v in (('ct_hoi', 'nông'), ('ct_hoi', 'sâu'), ('ct_pha', 'CHoCH'), ('ct_pha', 'BOS'))]
    co = np.column_stack(co).astype(np.int64)
    assert co.shape[1] == len(FILTERS) <= 30
    flag = co @ (1 << np.arange(co.shape[1]))
    n0 = lambda v: 0 if pd.isna(v) else int(v)
    bang, tr = {}, []
    for x, (w, p, b) in enumerate(zip(T.itertuples(), Pm.itertuples(), L)):
        sd, j, res = int(w.side), int(w.i_sig), int(w.res_p)
        lab = (f'Đóng trước {w.moc_ten}: ' + f'{w.R_p:+.2f}R'.replace('.', ',').replace('-', '−') if w.dong_som else 'M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        dv = b['div']
        e = [None if dv is None else dv[0] - A, (j if dv is None else dv[1]) - A, b['key'] - A, None]
        e += [int(q(w.zlo)), int(q(w.zhi)), max(int(w.z_ref) - A, 0)] if ev[x, 4] else [None] * 3
        mark, da = [], {b['key'], j}                             # mỗi nến chỉ đánh dấu một lần
        for i, t in b['mark']:
            if i not in da:
                da.add(i); mark.append([i - A, t])
        e += [mark] + ([dv[2]] if dv and dv[2] else [])
        z = zt.get(int(w.zv_id), -1)
        chu = chu_boi_canh8(D, w, int(thu[j]), out['z'][z][4] if z >= 0 else '')
        tr.append([j - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), b['kind'], b['tf'], n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, int(flag[x]), b['tag'], b['chu'], int(kb[x]),
                   [bang.setdefault(t, len(bang)) for t in chu], z] + ([DONG_SOM] if w.dong_som else []))
    rg, sk = ve_v6.lop_range(G.rg(1), A, N); moc, mn = ve_v6.lop_gio(D, A, N)
    ses = np.unique(D.sess[m])
    ghi_chu = luu_y(types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), T7, T, ca)
    tabs, tat_ca = muc_info(D, T, kb, ses, ghi_chu)
    out.update(tr=tr, mode='trap', K=K7, KL=KL7, hide0=1, before=90, after=40, st=ve_v6.lop_cau_truc(st, A, N), rg=rg, re=sk, ot=1, moc=moc, mn=mn, all=tat_ca,
               wl=WL, w=list(bang), tabcol='boi_canh', fo=[[1 << i, t] for i, t in enumerate(FILTERS)], tabs=tabs,
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               title='Bản 8: một mục Tại zone, tín hiệu sửa theo nhận xét trên trang bản 7 — NQ, giai đoạn học', key='nq-v8-vong1-review', exp='nhan-xet-lenh-v8-vong1.csv',
               png='lenh-v8-vong1')      # số thứ tự lệnh đổi thì đổi khoá
    return out, T


def main():
    a = argparse.ArgumentParser(description='Trang xem lệnh của bản 8 (NQ, giai đoạn học)')
    a.add_argument('--out')
    a = a.parse_args()
    D = data.load('NQ')
    out, T = build(D)
    path = a.out or os.path.join(HERE, 'out', 'xem_lenh_v8.html')
    ghi(out, path)
    print(f'{len(out["tr"])} lệnh, {out["n"]} nến -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    kb, fl = np.array([r[20] for r in out['tr']]), np.array([r[17] for r in out['tr']])
    for j, t in enumerate(out['tabs']):
        print(f'  {j + 1}. {t["t"]}: {(kb == j).sum()} lệnh')
    for b, t in out['fo']:
        print(f'  lọc "{t}": {((fl & b) > 0).sum()} lệnh')
    for (s, sd, w, _, ghi_), (ok, x) in zip(r28.CA, r28.xet_ca(D, T)):
        print(f'  {"ĐẠT     " if ok else "CHƯA ĐẠT"} {s[5:]} {"buy " if sd > 0 else "sell"}: ' + (f'lệnh số {x + 1}' if x >= 0 else 'không có lệnh') + f'   ← {ghi_}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
