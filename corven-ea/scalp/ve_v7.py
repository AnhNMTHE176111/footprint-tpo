# -*- coding: utf-8 -*-
"""Dựng trang xem từng lệnh của BẢN 7 (v7.py + bc7.py) — CHỈ NQ, CHỈ giai đoạn học (tới 16/10/2026).

    python ve_v7.py              # bảng v7.bang_review (tín hiệu + bối cảnh bản 7)  -> out/xem_lenh_v7.html
    --out <file>                 # ghi ra chỗ khác

Dùng chung khuôn ve_sl.template.html và mọi lớp vẽ của ve_v6.py (cấu trúc, range, zone, mốc giờ); dữ liệu trang cùng dạng với trang bản 6.
Khác trang bản 6:
  · Sáu mục theo bc7: ba mục được vào (tại zone — đảo chiều, phá range rồi retest, thuận cấu trúc) rồi ba mục KHÔNG vào (tại zone nhưng đi tiếp,
    đang trong range, không có bối cảnh). Số thứ tự lệnh = số dòng của v7.bang_review + 1, khác hẳn số của trang bản 6.
  · K / KL có thêm ba loại để ghi nhãn nến: retest zone đã phá (nến chạm zone), nến trap tự xác nhận, nến chạm zone cũng là nến xác nhận.
  · Dòng "Zone" ghi theo luật ghé zone: giá tới từ phía nào, có phải lần quay lại đầu tiên sau khi zone bị phá, nến xác nhận đóng ở đâu so với zone,
    lệnh là đảo chiều hay đi tiếp. Dòng "Bối cảnh" ghi thêm bản 6 đã xếp lệnh này vào mục nào nếu khác.
  · Dòng "SL đặt" của lệnh đặt sau bóng trap ghi rõ mép ngoài của bóng nằm ở giá nào (nhận xét lệnh 556 vòng 4).
  · Mỗi bóng (chấm) có thêm phần tử thứ năm: giá có khối lượng bên nổ lớn nhất trong hàng 8 tick của bóng; khuôn ghi cả khoảng giá của hàng.
  · Bộ lọc điều kiện có thêm: retest zone đã phá, nến trap tự xác nhận, lệnh mới so với bản 6, tám lệnh bỏ lỡ người học chỉ ra ở vòng 4, các lệnh
    bản 6 được nhắc trong nhận xét vòng 4 (r27_ban7.kiem_cu: cùng nến xác nhận, hoặc cùng nến trap mà xác nhận sớm hơn), vị trí giá đóng so với
    zone, bản 6 xếp bối cảnh khác.
Trang chỉ để người học soi từng lệnh: số đo của bản 7 không tốt hơn bản 6 (out/ban7_do.txt), ghi ngay ở dòng "Lưu ý" của trang."""
import argparse, json, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import bc, bc7, bong, gio, v2, v6, v7, ve_sl, ve_v6
from trap import data, BUF
import ctx   # noqa: E402
import rv
import r27_ban7 as r27
from r1_mo_sl import post_mortem
from ve_v6 import q, vn, gon, GIO_INFO, DONG_SOM

# mục theo thứ tự trên trang: ba mục được vào rồi ba mục không vào
MUC = [('zone', 'Tại zone (đảo chiều)',
        'giá đang ghé một zone hợp lưu và lệnh NGƯỢC hướng giá đã đi tới zone: giá tới từ trên thì buy, tới từ dưới thì sell. Lần quay lại đầu tiên sau khi zone bị phá cũng thuộc mục này '
        '(lệnh thuận hướng phá). Giá đóng lệch khỏi zone chưa quá một lần chiều cao zone vẫn tính là đang ở zone. Zone đứng trước mọi bối cảnh khác'),
       ('pha_range', 'Phá range rồi retest',
        'không ở zone nào; range đã được xác nhận phá đúng phía lệnh (trong 60 nến M1), sau nến xác nhận phá giá quay về chạm lại cạnh đó rồi đóng cửa vẫn ở ngoài range'),
       ('thuan_ct', 'Thuận cấu trúc',
        'không ở zone nào; vừa có BOS hoặc CHoCH về phía lệnh, giá lùi lại (nông hay sâu) mà chưa chạm mốc bảo vệ. <b>Hồi sâu</b> = đã lùi ít nhất 3 lần nến thường, <b>hồi nông</b> = chưa tới'),
       ('zone_tiep', 'Không vào: tại zone nhưng đi tiếp',
        'giá đang ghé zone mà lệnh CÙNG hướng giá đã đi tới (đi tiếp qua zone): đứng ngoài, kể cả khi thuận cấu trúc hay vừa phá range — tại zone chỉ canh lệnh đảo chiều'),
       ('range', 'Không vào: đang trong range', 'không ở zone nào; có tín hiệu nhưng giá còn trong một range chưa bị phá, nên đứng ngoài'),
       ('khac', 'Không vào: không có bối cảnh', 'có tín hiệu nhưng không thuộc bối cảnh nào ở ba mục đầu (kể cả khi lệnh đảo chiều mà zone xa hơn stop-loss), nên đứng ngoài')]
CTX = [m[0] for m in MUC]
SL_INFO = ('sau bóng trap xa nhất (mép ngoài của hàng 8 tick chứa bóng, không vượt râu nến); không có bóng trap thì sau mép xa của chuỗi; còn lại sau râu xa nhất của cụm nến; '
           'đều cách 1 điểm; bỏ lệnh có SL từ 30 điểm trở lên')
FILTERS = ['Có bóng trap', 'Có phân kỳ CVD', 'Có kiệt sức', 'Có hấp thụ', 'Có test lại chuỗi', 'Có retest zone đã phá', 'Nến trap tự xác nhận', 'Lệnh mới so với bản 6',
           'Lệnh bỏ lỡ người học chỉ ra ở vòng 4', 'Lệnh được nhắc trong nhận xét vòng 4', 'Zone: giá đóng trong zone', 'Zone: giá đóng đã xuyên qua zone', 'Zone: giá đóng còn ở phía giá tới',
           'Zone: lần quay lại đầu tiên sau khi bị phá', 'Bản 6 xếp bối cảnh khác', 'Thuận cấu trúc lớn', 'Ngược cấu trúc lớn', 'Phá range thất bại', 'Từ hai bối cảnh trở lên',
           'Thuận cấu trúc: hồi nông', 'Thuận cấu trúc: hồi sâu', 'Thuận cấu trúc: sau CHoCH', 'Thuận cấu trúc: sau BOS']
WL = ve_v6.WL
K7 = list(v2.NAMES) + [v7.TEN_RT, 'Bóng trap (nến trap tự xác nhận)', v7.TEN_RT + ' (nến chạm zone tự xác nhận)']
KL7 = list(v2.KEY_LABEL) + ['Nến chạm zone', 'Nến trap + xác nhận', 'Chạm zone + xác nhận']
iRT, iTU, iRT0 = len(v2.NAMES), len(v2.NAMES) + 1, len(v2.NAMES) + 2
VT = dict(trong='nến xác nhận đóng trong zone', qua='nến xác nhận đóng đã xuyên qua zone {d} điểm', truoc='nến xác nhận đóng cách zone {d} điểm, còn ở phía giá tới')


# ---------------------------------------------------------------- bóng: giá nặng nhất trong hàng
def gia_nang_nhat(D, A, dd):
    """dd = [[nến tính từ A, hàng, phía, giá trị], …] (hàng r phủ tick 8r + 4 .. 8r + 11). -> tick có khối lượng bên nổ (Ask nếu buy, Bid nếu sell)
    lớn nhất trong hàng của từng bóng; bằng nhau thì lấy giá thấp hơn. Tổng bên nổ của cả hàng phải đúng bằng giá trị của bóng."""
    ptr, tick = D.lv_ptr, D.lv_tick
    out = np.empty(len(dd), np.int64)
    for x, (i, r, sd, val) in enumerate(dd):
        a, b = int(ptr[i + A]), int(ptr[i + A + 1])
        t = np.asarray(tick[a:b], np.int64)
        k = (t - 4) // 8 == r
        v = np.asarray((D.lv_ask if sd > 0 else D.lv_bid)[a:b], float)[k]
        assert len(v) and abs(v.sum() - val) < 1e-6, 'bóng không khớp dữ liệu từng mức giá'
        out[x] = t[k][int(np.argmax(v))]
    return out


# ---------------------------------------------------------------- lệnh của bản 7
def gia_trang(D, j, p):
    """Giá của dữ liệu đã nối hợp đồng → giá in trên trang (nến j trước chỗ nối thì trừ khoảng nối, như khuôn làm với nến vào lệnh), viết kiểu Việt."""
    off = float(D.meta['ROLL_OFFSET']) if D.t[j] < int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp()) else 0.0
    return vn(p - off, 2)


def sl_text7(D, P, w):
    """Stop-loss nằm sau cái gì (đọc lại từ kết quả). Lệnh đặt sau bóng trap: ghi mép ngoài của bóng nằm ở giá nào."""
    sd, j = int(w.side), int(w.i_sig)
    wick = (P['l'][j] if sd > 0 else P['h'][j]) - sd * BUF
    if w.sl_src == 'r':
        t = 'qua râu xa nhất của các nến từ lúc chạm zone tới nến xác nhận'
    elif w.sl_src == 'w':
        t = 'qua râu xa nhất của cụm nến setup'
    elif abs(w.sl - wick) < 1e-9:
        t = 'ngay sau râu nến xác nhận' + (' (nến trap đã bị thò râu qua)' if w.sl_src == 't' and w.und == 1 else '')
    elif w.sl_src == 't':
        t = f'sau bóng trap xa nhất: mép ngoài của bóng ở {gia_trang(D, int(w.i_fill), w.sl + sd * BUF)}, stop-loss cách đó {gon(BUF)} điểm'
    else:
        t = 'ngay sau mép chuỗi mất cân bằng'
    return t + (f' — đặt qua râu thì cách {gon(abs(w.fill - w.slw))} điểm' if abs(w.slw - w.sl) > 1e-9 else '')


def nen_cham(P, Z, w):
    """Nến đầu tiên của cửa sổ i_k0 .. i_sig chạm zone đã bị phá (lệnh chỉ có retest zone). Không tìm được thì nến xác nhận."""
    z = Z.loc[int(w.rtz_zone)]
    for t in range(int(w.i_k0), int(w.i_sig) + 1):
        if P['h'][t] >= z.lo and P['l'][t] <= z.hi:
            return t
    return int(w.i_sig)


def lenh_7(D, m, A, N=None):
    """-> P, T, danh sách theo từng lệnh dict(kind, tf, key, mark, div, tag, chu = [bên thất bại, bên thắng, stop-loss]), ma trận bằng chứng (n × 6:
    bóng trap, phân kỳ, kiệt sức, hấp thụ, test lại chuỗi, retest zone đã phá).
    Tín hiệu + bối cảnh lấy NGUYÊN từ v7.bang_review(D, P, m) → (S, T): số thứ tự lệnh trên trang = số dòng của T + 1."""
    N = ve_v6.nguon(D) if N is None else N
    P = v7.prep(D); T = v7.bang_review(D, P, m, N)[1].reset_index(drop=True)
    assert (np.diff(T.i_sig.values) >= 0).all(), 'bảng của v7.bang_review phải sắp theo i_sig'
    iK, out, ev = v6.iK, [], []
    for w in T.itertuples():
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
            why.append(f'zone bị phá {"lên" if sd > 0 else "xuống"} rồi giá quay lại test (không cần bóng)')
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
        out.append(dict(kind=kind, tf=max(tf, 1), key=key if key >= A else j, mark=mark, div=div, tag=w.ten, chu=[', '.join(why), ve_v6.ben_thang(w), sl_text7(D, P, w)]))
    return P, T, out, np.array(ev, bool)


# ---------------------------------------------------------------- chữ bối cảnh
def chu_zone7(w, zten):
    """Dòng "Zone" theo luật ghé zone của bc7."""
    if w.zv_id < 0:
        return 'không ghé zone nào'
    d = gon(w.zv_dist)
    s = f'{zten} (giá tới từ {"trên" if w.zv_den > 0 else "dưới"}' + ('; lần quay lại đầu tiên sau khi zone bị phá' if w.zv_rt else '') + '; ' + VT[w.zv_vt].format(d=d) + ')'
    s += f' → lệnh {"buy" if w.side > 0 else "sell"} = ' + ('đảo chiều' if w.zv_dc else 'đi tiếp qua zone, không vào')
    if w.zv_dc and not w.zv_ok:
        s += ' — zone xa hơn stop-loss, không tính là bối cảnh zone'
    return s


def chu_boi_canh7(w, thu, zten):
    """Năm chuỗi ứng với WL cho một lệnh của bản 7. Dòng cấu trúc, range, cấu trúc lớn lấy nguyên cách viết của trang bản 6."""
    _, s, r, _, big = ve_v6.chu_boi_canh(w._replace(nhom=w.nhom6), thu, '')
    c = bc7.TEN7[w.nhom] + (f' (hồi {w.ct_hoi}, sau {w.ct_pha})' if w.nhom == 'thuan_ct' else '' if w.nhom in bc7.VAO7 else ' (không vào)')
    if w.nhom6 != w.nhom:
        c += f' · bản 6 xếp: {bc.TEN3[w.nhom6]}'
    return [c, s, r, chu_zone7(w, zten), big]


def luu_y(B, T6, T, khop, tong, bo_lo):
    """Dòng "Lưu ý" của trang, tính lại từ chính hai bảng lệnh: bản 7 khớp nhận xét hơn nhưng số đo không tốt hơn bản 6."""
    def so(X):
        r = rv.line(B, X, '')
        return f'{vn(r["n"], 0)} lệnh, thắng {vn(100 * r["wr_lo"])} %, ' + f'{r["R_lo"]:+.2f}'.replace('.', ',').replace('-', '−') + 'R mỗi lệnh'
    a, b = T6[T6.nhom.isin(bc.VAO3)], T[T.nhom.isin(bc7.VAO7)]
    hv = vn(100 * rv.line(B, b, '')['hoa_von'])
    return (f'bản 7 sửa theo nhận xét vòng 4 nên khớp cách đọc của người học hơn (có {bo_lo} / {len(r27.BO_LO)} lệnh bỏ lỡ, tái hiện {khop} / {tong} lần chấm hướng tại zone), '
            f'nhưng số đo KHÔNG tốt hơn. Các mục được vào — bản 6: {so(a)}; bản 7: {so(b)} (hoà vốn {hv} %). '
            'Chưa có lợi thế nào được kiểm định: trang này để soi từng lệnh, chưa phải luật để vào tiền thật')


def muc_info(D, T, kb, ses, ghi_chu):
    B, out = types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), []
    for j, (_, t, mo_ta) in enumerate(MUC):
        a = [['Bối cảnh', mo_ta], ['SL', SL_INFO], ['Giờ tin', GIO_INFO]]
        if (kb == j).any():
            a.append(ve_v6.so_do(B, T[kb == j], t))
        out.append(dict(t=t, a=a))
    vao = np.isin(kb, [CTX.index(k) for k in bc7.VAO7])
    return out, [['Lưu ý', ghi_chu], ['SL', SL_INFO], ['Giờ tin', GIO_INFO], ['Số đo ba mục được vào', ve_v6.so_do(B, T[vao], 'vào')[1]],
                 ['Số đo mọi tín hiệu', ve_v6.so_do(B, T, 'Tất cả')[1]]]


# ---------------------------------------------------------------- dựng trang
def build(D=None):
    """-> (dữ liệu trang, T)."""
    D = data.load('NQ') if D is None else D
    C, Bg = ctx.load('NQ'), bong.load(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    G = ve_v6.nguon(D)
    P, T, L, ev = lenh_7(D, m, A, G)
    st = G.st(3.0, 'P'); assert T.columns.is_unique
    Pm = post_mortem(D, T)
    T6 = v6.bang_review(D, v6.prep(D), m, G)[1].reset_index(drop=True)           # bảng của trang bản 6: để biết lệnh nào mới, lệnh nào đã được nhận xét
    khoa = lambda X: list(zip(X.i_sig.values.tolist(), X.side.values.tolist()))
    k6 = set(khoa(T6))
    cham = {x for _, x, _ in r27.kiem_cu(T6, T) if x >= 0}                      # dòng của T ứng với 25 lệnh bản 6 được nhắc trong nhận xét vòng 4
    bo_lo = {(r27.nen(D, s), sd) for s, sd, *_ in r27.BO_LO}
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
    kt = khoa(T)
    tz = T.zv_id.values >= 0
    co = [ev, T.tu_xn, [x not in k6 for x in kt], [x in bo_lo for x in kt], [x in cham for x in range(len(T))]]
    co += [tz & (T.zv_vt.values == v) for v in ('trong', 'qua', 'truoc')] + [tz & T.zv_rt.values, T.nhom.values != T.nhom6.values]
    co += [T.big > 0, T.big < 0, T.brk_fail, T.hop7 >= 2] + [(T.nhom == 'thuan_ct') & (T[k] == v) for k, v in (('ct_hoi', 'nông'), ('ct_hoi', 'sâu'), ('ct_pha', 'CHoCH'), ('ct_pha', 'BOS'))]
    co = np.column_stack(co).astype(np.int64)
    assert co.shape[1] == len(FILTERS)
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
        chu = chu_boi_canh7(w, int(thu[j]), out['z'][z][4] if z >= 0 else '')
        tr.append([j - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), b['kind'], b['tf'], n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, int(flag[x]), b['tag'], b['chu'], int(kb[x]),
                   [bang.setdefault(t, len(bang)) for t in chu], z] + ([DONG_SOM] if w.dong_som else []))
    rg, sk = ve_v6.lop_range(G.rg(1), A, N); moc, mn = ve_v6.lop_gio(D, A, N)
    ses = np.unique(D.sess[m])
    KH = r27.kiem_huong(D, P, T6, T, G)
    ghi_chu = luu_y(types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), T6, T, sum(w == g for _, w, g in KH), len(KH), len(bo_lo & set(kt)))
    tabs, tat_ca = muc_info(D, T, kb, ses, ghi_chu)
    out.update(tr=tr, mode='trap', K=K7, KL=KL7, hide0=1, before=90, after=40, st=ve_v6.lop_cau_truc(st, A, N), rg=rg, re=sk, ot=1, moc=moc, mn=mn, all=tat_ca,
               wl=WL, w=list(bang), tabcol='boi_canh', fo=[[1 << i, t] for i, t in enumerate(FILTERS)], tabs=tabs,
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               title='Bản 7: zone đứng trước, tại zone chỉ đánh đảo chiều — NQ, giai đoạn học', key='nq-v7-vong1-review', exp='nhan-xet-lenh-v7-vong1.csv', png='lenh-v7-vong1')      # số thứ tự lệnh đổi thì đổi khoá
    return out, T


def ghi(out, path):
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))


def main():
    a = argparse.ArgumentParser(description='Trang xem lệnh của bản 7 (NQ, giai đoạn học)')
    a.add_argument('--out')
    a = a.parse_args()
    out, T = build()
    path = a.out or os.path.join(HERE, 'out', 'xem_lenh_v7.html')
    ghi(out, path)
    print(f'{len(out["tr"])} lệnh, {out["n"]} nến -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    kb, fl = np.array([r[20] for r in out['tr']]), np.array([r[17] for r in out['tr']])
    for j, t in enumerate(out['tabs']):
        print(f'  {j + 1}. {t["t"]}: {(kb == j).sum()} lệnh')
    for b, t in out['fo']:
        print(f'  lọc "{t}": {((fl & b) > 0).sum()} lệnh')
    for s, sd, *_ in r27.BO_LO:
        x = T[(T.i_sig == r27.nen(data.load('NQ'), s)) & (T.side == sd)]
        print(f'  lệnh bỏ lỡ {s[5:]} {"buy" if sd > 0 else "sell"}: ' + (f'lệnh số {x.index[0] + 1}' if len(x) else 'KHÔNG CÓ'))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
