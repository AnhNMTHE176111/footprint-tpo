# -*- coding: utf-8 -*-
"""Dựng trang xem từng lệnh của BẢN 10 (v10.py + bc10.py) — CHỈ NQ, CHỈ giai đoạn học (tới 16/10/2026), CHỈ LỆNH TẠI ZONE, chỉ đánh đảo chiều.

    python ve_v10.py             # bảng v10.bang_review  -> out/xem_lenh_v10.html
    --out <file>                 # ghi ra chỗ khác

Dùng chung khuôn ve_sl.template.html, mọi lớp vẽ của ve_v6.py và phần chữ của từng lệnh của ve_v8.py (chu_lenh), rồi sửa các chỗ bản 10 khác:
  · Stop-loss: ghi đúng giá chấm bóng trap trên chart và khoảng cách 1 tick (bản 9 ghi mép ngoài của hàng + 1 điểm).
  · KHÔNG CÒN NHÃN "Nến chạm zone" (nhận xét lệnh 41: nhãn này không nói bên nào thua). Lệnh retest zone đã phá nay đánh dấu đúng nến có bóng của bên
    thua bị kẹt ("Bóng buy bị kẹt" / "Bóng sell bị kẹt") và ghi giá của bóng đó.
  · Dòng "Zone" ghi thêm giá đã ở zone bao nhiêu nến M1 và zone đang có mấy lệnh thua liên tiếp.
  · Bộ lọc thêm: lệnh mới so với trang bản 9, zone giá đã ở từ một giờ, stop-loss từ 30 điểm.
  · Số thứ tự lệnh = số dòng của v10.bang_review + 1, khác số của trang bản 9 → khoá lưu nhận xét và tên file xuất đổi sang v10.
Trang chỉ để người học soi từng lệnh: chưa có lợi thế nào được kiểm định (out/ban10_do.txt), ghi ngay ở dòng "Lưu ý" của trang."""
import argparse, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import bc8, bc9, bc10, bong, v2, v7, v10, ve_sl, ve_v6, ve_v8, ve_v9
from trap import data
import ctx   # noqa: E402
import rv
import r31_ban10 as r31
from r1_mo_sl import post_mortem
from ve_v6 import q, vn, gon, GIO_INFO, DONG_SOM, WL
from ve_v7 import gia_nang_nhat, gia_trang, ghi, K7, KL7, iRT, iRT0

O_LAU = 60                                                                     # bộ lọc "giá đã ở zone từ một giờ"
MUC = [('zone', 'Tại zone',
        'giá đang ghé một zone hợp lưu còn hiệu lực, và lệnh <b>ngược hướng giá đã đi tới zone</b>: giá tới từ trên thì chỉ buy, tới từ dưới thì chỉ sell. '
        f'Đã bỏ, không có trên trang: zone mà giá đã ở quá {bc10.N_O} nến M1 (cộng dồn), zone đã có {v10.N_THUA} lệnh thua liên tiếp, zone đã thành vùng giá trị, '
        'lệnh đánh ngược khi momentum đi tới zone đang mạnh, lệnh vào lại cùng một lần thất bại, lệnh cùng hướng giá đã đi tới zone, và mọi tín hiệu không ở zone')]
CTX = [m[0] for m in MUC]
SL_INFO = (f'lệnh có bóng trap: ngay trên (sell) hoặc ngay dưới (buy) <b>giá chấm của bóng trap xa nhất</b>, cách {gon(v10.D_SL)} điểm (1 tick); '
           'test lại chuỗi mất cân bằng thì sau mép xa của chuỗi 1 điểm; còn lại sau râu xa nhất của cụm nến 1 điểm. '
           f'Bỏ lệnh có SL từ {gon(v10.S_CAP)} điểm trở lên, riêng lúc biên độ lớn thì trần là {gon(v10.K_CAP)} lần biên độ trung bình 20 nến')
FILTERS = ['Có bóng trap', 'Có phân kỳ CVD', 'Có kiệt sức', 'Có hấp thụ', 'Có test lại chuỗi', 'Có retest zone đã phá', 'Nến trap tự xác nhận',
           'Lệnh mới so với trang bản 9', 'Lệnh đã có nhận xét ở các vòng trước',
           'Zone: lần quay lại đầu tiên sau khi bị phá', 'Zone: giá đóng trong zone', 'Zone: giá đóng đã xuyên qua zone', 'Zone: giá đóng còn ở phía giá tới',
           'Zone: chưa bị giá đóng cửa xuyên qua lần nào', f'Zone: đã bị xuyên qua từ {bc8.N_QUA} lần', f'Zone: giá đã ở từ {O_LAU} nến M1', 'Zone: đang có 2 lệnh thua liên tiếp',
           'SL từ 30 điểm (biên độ lớn)', 'SL đã bị chạm qua trước khi vào lệnh', 'Thuận cấu trúc lớn', 'Ngược cấu trúc lớn']
K10 = list(K7)
K10[iRT0] = v7.TEN_RT + ' (bóng bên thua nổ ngay trên nến xác nhận)'
KL10 = list(KL7)
KL10[iRT], KL10[iRT0] = 'Bóng bên thua bị kẹt', 'Bóng bên thua bị kẹt + xác nhận'


# ---------------------------------------------------------------- chữ của từng lệnh
def ten_ket(sd):
    """Nhãn trên chart của bóng bên thua ở lệnh phía sd."""
    return f'Bóng {"sell" if sd > 0 else "buy"} bị kẹt'


def sl_text10(D, w, cham):
    """Stop-loss nằm sau cái gì (đọc lại từ kết quả). Lệnh bóng trap: ghi giá chấm của bóng đúng như trên chart."""
    sd = int(w.side)
    if w.sl_src != 't':
        return ve_v8.sl_text8(D, w, cham)
    t = f'ngay {"dưới" if sd > 0 else "trên"} bóng trap xa nhất: bóng ở {gia_trang(D, int(w.i_fill), w.sl + sd * v10.D_SL)}, stop-loss cách đó {gon(v10.D_SL)} điểm'
    if cham:
        t += ' (các nến sau nến trap đã chạm qua mức này trước khi vào lệnh)'
    return t + (f' — đặt qua râu thì cách {gon(abs(w.fill - w.slw))} điểm' if abs(w.slw - w.sl) > 1e-9 else '')


def ben_thang10(P, w):
    """Dòng "bên thắng": như trang bản 8, thêm hai đường xác nhận mới của bản 10."""
    sd, j = int(w.side), int(w.i_sig)
    if w.is_trap and not w.tu_xn:                         # nến xác nhận chưa đóng vượt thân nến trap thì nói rõ vì sao vẫn được nhận
        i = int(w.k0_TRAPB)
        xa = max(P['o'][i], P['c'][i]) if sd > 0 else min(P['o'][i], P['c'][i])
        if sd * (P['c'][j] - xa) <= 0:
            t = ve_v6.ben_thang(w)
            m = P['madl'][j]
            d = f'delta {P["dl"][j]:+.0f}'.replace('-', '−') + f' so với trung bình {gon(round(float(m), 1))}' if np.isfinite(m) else ''
            return (t + ', ' if t else '') + f'nến xác nhận đóng vào trong thân nến trap ({d})'
    t = ve_v8.ben_thang8(w)
    if t:
        return t
    return f'nến xác nhận đóng mạnh hẳn {"lên" if sd > 0 else "xuống"} sau khi test chuỗi (thân từ nửa biên độ, râu phía đóng cửa không quá 1/3)' if w.is_stk else ''


def chu_lenh10(D, P, T, A, N):
    """ve_v8.chu_lenh với ba chỗ khác của bản 10: chữ stop-loss, chữ bên thắng, và nến có bóng bên thua bị kẹt thay cho "nến chạm zone"."""
    L, ev, cham = ve_v8.chu_lenh(D, P, T, A, N)
    for b, w, ch in zip(L, T.itertuples(), cham):
        sd, j = int(w.side), int(w.i_sig)
        b['chu'] = [b['chu'][0], ben_thang10(P, w), sl_text10(D, w, ch)]
        if not w.is_rtz:
            continue
        k = int(w.k_thua)
        assert j - v10.G_RT <= k <= j, 'lệnh retest phải có bóng bên thua bị kẹt'
        cu = f', có bóng {"sell" if sd > 0 else "buy"} bị kẹt sau giá đóng'
        assert cu in b['chu'][0]
        b['chu'][0] = b['chu'][0].replace(cu, f'; {ten_ket(sd).lower()} ở {gia_trang(D, k, w.g_thua)} (nến {r31.r29.gio(D, k)})')
        if w.sl_src == 'r':
            b['key'], b['kind'] = (k, iRT0 if k == j else iRT) if k >= A else (j, iRT0)
        elif k >= A:
            b['mark'].append([k, ten_ket(sd)])
    return L, ev, cham


def chu_zone10(w, zten):
    """Dòng "Zone" của trang bản 9 thêm: giá đã ở zone bao nhiêu nến M1, zone đang có mấy lệnh thua liên tiếp."""
    s = ve_v9.chu_zone9(w, zten)
    assert s.count(') → lệnh ') == 1
    them = f'; giá đã ở zone {int(w.zv_o)} nến M1' + (f'; zone đang có {int(w.zv_thua)} lệnh thua liên tiếp' if w.zv_thua else '')
    return s.replace(') → lệnh ', them + ') → lệnh ')


def chu_boi_canh10(w, thu, zten):
    """Năm chuỗi ứng với WL cho một lệnh của bản 10."""
    _, s, r, _, big = ve_v6.chu_boi_canh(w._replace(nhom=w.nhom6), thu, '')
    return [bc10.TEN10[w.nhom], s, r, chu_zone10(w, zten), big]


def luu_y(B, T, dc):
    """Dòng "Lưu ý" của trang, tính lại từ chính bảng lệnh và kết quả đối chiếu (r31.xet)."""
    def so(X, days):
        r = rv.line(types.SimpleNamespace(D=B.D, days=days, mid=B.mid), X, '')
        return f'{vn(r["n"], 0)} lệnh ({vn(r["per_day"])} lệnh/ngày), thắng {vn(100 * r["wr_lo"])} % (hoà vốn {vn(100 * r["hoa_von"])} %), ' + f'{r["R_lo"]:+.2f}'.replace('.', ',').replace('-', '−') + 'R mỗi lệnh'
    dat, tong = r31.dem(dc)
    hong = [c[5] for c, (ok, _) in zip(r31.DOI_CHIEU, dc) if not ok]
    _, b = r31.tach(B.D, T)
    return (f'bản 10 sửa theo 39 lệnh đã nhận xét trên trang bản 9. Đối chiếu với mọi nhận xét tại zone ở bốn vòng: đạt {dat} / {tong}' + (f' (chưa đạt: {", ".join(hong)})' if hong else '')
            + f'. Số đo: {so(T, B.days)}. Riêng những ngày chưa nhận xét (từ 18/08): {so(b, B.days_moi)}. '
            'Phần lớn mức tăng nằm ở chính những ngày đã nhận xét nên CHƯA có lợi thế nào được kiểm định: trang này để soi từng lệnh, chưa phải luật để vào tiền thật')


def muc_info(B, T, ghi_chu):
    so = ve_v6.so_do(B, T, 'Tại zone')
    return [dict(t=MUC[0][1], a=[['Bối cảnh', MUC[0][2]], ['SL', SL_INFO], ['Giờ tin', GIO_INFO], so])], [['Lưu ý', ghi_chu], ['SL', SL_INFO], ['Giờ tin', GIO_INFO], so]


# ---------------------------------------------------------------- dựng trang
def build(D=None):
    """-> (dữ liệu trang, T). T = v10.bang_review(D, P, m)[1]."""
    D = data.load('NQ') if D is None else D
    C, Bg = ctx.load('NQ'), bong.load(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    G = ve_v6.nguon(D)
    P = v10.prep(D)
    S, T = v10.bang_review(D, P, m, G)
    assert T.columns.is_unique and set(T.nhom) <= set(bc10.VAO10) and (T.zv_id.values >= 0).all() and T.zv_dc.values.all() and (T.zv_o.values <= bc10.N_O).all()
    L, ev, cham = chu_lenh10(D, P, T, A, G)
    assert all(b['chu'][1] and b['chu'][2] for b in L)
    st = G.st(3.0, 'P')
    Pm = post_mortem(D, T)
    dc = r31.xet(D, T, r31.DOI_CHIEU)
    lq = {x for _, x in dc if x >= 0}                                       # dòng của T ứng với một nhận xét ở các vòng trước
    A9 = v10.trades10(D, bc9_bang(D, P, m, G))                              # lệnh của trang bản 9
    k9 = set(r31.khoa(A9))
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64)
    dd = np.c_[dd, gia_nang_nhat(D, A, dd.tolist())].tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    Z = G.Z; out = ve_sl.base(D, C, N, dd, bt, A, Z)
    zi = Z.index[(Z.i_known < N) & (Z.i_exp > A)]; zt = {int(z): x for x, z in enumerate(zi)}      # cùng phép lọc với ve_sl.base
    assert len(zi) == len(out['z'])
    thu = ve_v6.bos_thu(st['breaks'], D.n)
    kb = np.array([CTX.index(x) for x in T.nhom], np.int64)
    co = [ev, T.tu_xn, [x not in k9 for x in r31.khoa(T)], [x in lq for x in range(len(T))], T.zv_rt.values]
    co += [T.zv_vt.values == v for v in ('trong', 'qua', 'truoc')] + [T.zv_qua.values == 0, T.zv_qua.values >= bc8.N_QUA, T.zv_o.values >= O_LAU, T.zv_thua.values >= 2]
    co += [T.s.values >= v10.S_CAP, cham, T.big > 0, T.big < 0]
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
        z = zt[int(w.zv_id)]
        chu = chu_boi_canh10(w, int(thu[j]), out['z'][z][4])
        tr.append([j - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), b['kind'], b['tf'], n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, int(flag[x]), b['tag'], b['chu'], int(kb[x]),
                   [bang.setdefault(t, len(bang)) for t in chu], z] + ([DONG_SOM] if w.dong_som else []))
    rg, sk = ve_v6.lop_range(G.rg(1), A, N); moc, mn = ve_v6.lop_gio(D, A, N)
    ses = np.unique(D.sess[m])
    B = types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses), days_moi=int((ses >= D.sess[r31.nen(D, r31.NGAY_MOI)]).sum()))
    tabs, tat_ca = muc_info(B, T, luu_y(B, T, dc))
    out.update(tr=tr, mode='trap', K=K10, KL=KL10, hide0=1, before=90, after=40, st=ve_v6.lop_cau_truc(st, A, N), rg=rg, re=sk, ot=1, moc=moc, mn=mn, all=tat_ca,
               wl=WL, w=list(bang), tabcol='boi_canh', fo=[[1 << i, t] for i, t in enumerate(FILTERS)], tabs=tabs,
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               title='Bản 10: lệnh đảo chiều tại zone, sửa theo nhận xét trên trang bản 9 — NQ, giai đoạn học', key='nq-v10-vong1-review', exp='nhan-xet-lenh-v10-vong1.csv',
               png='lenh-v10-vong1')      # số thứ tự lệnh đổi thì đổi khoá
    return out, T


def bc9_bang(D, P, m, G):
    """Tín hiệu của trang bản 9 (chưa chấm): tín hiệu bản 8, chỉ lệnh đảo chiều tại zone theo bc9."""
    S = v10.signals10(D, P, m, Z=G.Z, **v10.CU9)
    return S[np.isin(bc9.nhom9(D, P, S[['side', 'i_k0', 'i_sig']], G).nhom.values, bc9.VAO9)].reset_index(drop=True)


def main():
    a = argparse.ArgumentParser(description='Trang xem lệnh của bản 10 (NQ, giai đoạn học, chỉ lệnh tại zone)')
    a.add_argument('--out')
    a = a.parse_args()
    D = data.load('NQ')
    out, T = build(D)
    path = a.out or os.path.join(HERE, 'out', 'xem_lenh_v10.html')
    ghi(out, path)
    print(f'{len(out["tr"])} lệnh, {out["n"]} nến -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    fl = np.array([r[17] for r in out['tr']])
    for b, t in out['fo']:
        print(f'  lọc "{t}": {((fl & b) > 0).sum()} lệnh')
    dc = r31.xet(D, T, r31.DOI_CHIEU)
    print('  đối chiếu nhận xét: đạt %d / %d' % r31.dem(dc))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
