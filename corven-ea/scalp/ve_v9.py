# -*- coding: utf-8 -*-
"""Dựng trang xem từng lệnh của BẢN 9 (v9.py + bc9.py) — CHỈ NQ, CHỈ giai đoạn học (tới 16/10/2026), CHỈ LỆNH TẠI ZONE.

    python ve_v9.py              # bảng v9.bang_review (tín hiệu bản 8 + bối cảnh bản 9)  -> out/xem_lenh_v9.html
    --out <file>                 # ghi ra chỗ khác

Dùng chung khuôn ve_sl.template.html, mọi lớp vẽ của ve_v6.py, các hàm phụ của ve_v7.py và phần chữ của từng lệnh của ve_v8.py (chu_lenh).
Khác trang bản 8 (lời dặn của người học ngày 02/01/2027):
  · CHỈ CÒN MỘT MỤC "Tại zone" và chỉ còn lệnh ĐẢO CHIỀU (ngược hướng giá đã đi tới zone, zone còn hiệu lực). Tín hiệu ngoài zone, tín hiệu tại zone
    nhưng cùng hướng giá đã đi tới, tín hiệu tại zone đã thành vùng giá trị: KHÔNG có trên trang (kể cả dấu tam giác "lệnh khác" trên chart).
  · "Giá tới từ phía nào" tính theo luật ghé zone của bc9 (phải đủ 3 nến liên tiếp đóng cửa xa zone hơn một lần chiều cao zone mới là đã ra xa).
  · Số thứ tự lệnh = số dòng của v9.bang_review + 1, khác hẳn số của trang bản 8 → khoá lưu nhận xét và tên file xuất đổi sang v9.
  · Bộ lọc chỉ còn các điều kiện dùng được tại zone; thêm "lệnh đã có nhận xét ở các vòng trước" (r29_ban9.DOI_CHIEU) và "trang bản 8 không xếp ở mục
    Tại zone" (lệnh chỉ thành lệnh tại zone nhờ luật ghé zone mới).
Trang chỉ để người học soi từng lệnh: chưa có lợi thế nào được kiểm định (out/ban9_do.txt), ghi ngay ở dòng "Lưu ý" của trang."""
import argparse, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import bc8, bc9, bong, v2, v8, v9, ve_sl, ve_v6, ve_v8
from trap import data
import ctx   # noqa: E402
import rv
import r29_ban9 as r29
from r1_mo_sl import post_mortem
from ve_v6 import q, vn, gon, GIO_INFO, DONG_SOM, WL
from ve_v7 import gia_nang_nhat, ghi, K7, KL7, VT
from ve_v8 import SL_INFO, gio_vn

MUC = [('zone', 'Tại zone',
        'giá đang ghé một zone hợp lưu còn hiệu lực (sau lần ra xa gần nhất đã có nến chạm zone, và chưa có 3 nến liên tiếp đóng cửa xa zone hơn một lần chiều cao zone), '
        'và lệnh <b>ngược hướng giá đã đi tới zone</b>: giá tới từ trên thì chỉ buy, tới từ dưới thì chỉ sell. '
        'Đã tắt, không có trên trang: tín hiệu cùng hướng giá đã đi tới zone, tín hiệu tại zone đã thành vùng giá trị '
        f'(giá đóng cửa đổi bên qua zone từ {bc8.N_QUA} lần và đã có range đè lên), và mọi tín hiệu không ở zone')]
CTX = [m[0] for m in MUC]
FILTERS = ['Có bóng trap', 'Có phân kỳ CVD', 'Có kiệt sức', 'Có hấp thụ', 'Có test lại chuỗi', 'Có retest zone đã phá', 'Nến trap tự xác nhận',
           'Lệnh đã có nhận xét ở các vòng trước', 'Trang bản 8 không xếp ở mục Tại zone',
           'Zone: lần quay lại đầu tiên sau khi bị phá', 'Zone: giá đóng trong zone', 'Zone: giá đóng đã xuyên qua zone', 'Zone: giá đóng còn ở phía giá tới',
           'Zone: chưa bị giá đóng cửa xuyên qua lần nào', f'Zone: đã bị xuyên qua từ {bc8.N_QUA} lần', 'SL đã bị chạm qua trước khi vào lệnh', 'Thuận cấu trúc lớn', 'Ngược cấu trúc lớn']


# ---------------------------------------------------------------- chữ bối cảnh
def chu_zone9(w, zten):
    """Dòng "Zone" của một lệnh bản 9: giá tới từ phía nào (nên lệnh đảo chiều là buy hay sell), giá đóng nến xác nhận ở đâu so với zone, zone đã bị
    giá đóng cửa xuyên qua mấy lần."""
    s = f'{zten} (giá tới từ {"trên" if w.zv_den > 0 else "dưới"}' + ('; lần quay lại đầu tiên sau khi zone bị phá' if w.zv_rt else '') + '; ' + VT[w.zv_vt].format(d=gon(w.zv_dist))
    s += f'; giá đóng cửa đã xuyên qua zone {int(w.zv_qua)} lần)' if w.zv_qua else '; giá đóng cửa chưa xuyên qua zone lần nào)'
    return s + f' → lệnh {"buy" if w.side > 0 else "sell"} đảo chiều, ngược hướng giá đã đi tới'


def chu_boi_canh9(w, thu, zten):
    """Năm chuỗi ứng với WL cho một lệnh của bản 9. Dòng cấu trúc, range, cấu trúc lớn lấy nguyên cách viết của trang bản 6 (chỉ để đọc thêm,
    bản 9 không dùng chúng để quyết định vào lệnh)."""
    _, s, r, _, big = ve_v6.chu_boi_canh(w._replace(nhom=w.nhom6), thu, '')
    return [bc9.TEN9[w.nhom], s, r, chu_zone9(w, zten), big]


def luu_y(B, T, dc):
    """Dòng "Lưu ý" của trang, tính lại từ chính bảng lệnh và kết quả đối chiếu (r29.xet)."""
    r = rv.line(B, T, '')
    so = f'{vn(r["n"], 0)} lệnh ({vn(r["per_day"])} lệnh/ngày), thắng {vn(100 * r["wr_lo"])} % (hoà vốn {vn(100 * r["hoa_von"])} %), ' + f'{r["R_lo"]:+.2f}'.replace('.', ',').replace('-', '−') + 'R mỗi lệnh'
    dat, tong = r29.dem(dc)
    hong = [c[5] for c, (ok, _) in zip(r29.DOI_CHIEU, dc) if ok is False]
    return ('bản 9 chỉ còn lệnh tại zone và chỉ lệnh đảo chiều (ngược hướng giá đã đi tới zone); tín hiệu ngoài zone đã tắt. '
            f'Đối chiếu với mọi lệnh tại zone đã nhận xét ở các vòng trước: đạt {dat} / {tong}' + (f' (chưa đạt: {", ".join(hong)})' if hong else '') + f'. Số đo: {so}. '
            'Con số đo trên chính giai đoạn đã dùng để viết luật nên CHƯA có lợi thế nào được kiểm định: trang này để soi từng lệnh, chưa phải luật để vào tiền thật')


def muc_info(B, T, ghi_chu):
    so = ve_v6.so_do(B, T, 'Tại zone')
    return [dict(t=MUC[0][1], a=[['Bối cảnh', MUC[0][2]], ['SL', SL_INFO], ['Giờ tin', GIO_INFO], so])], [['Lưu ý', ghi_chu], ['SL', SL_INFO], ['Giờ tin', GIO_INFO], so]


# ---------------------------------------------------------------- dựng trang
def build(D=None):
    """-> (dữ liệu trang, T). T = v9.bang_review(D, P, m)[1]: chỉ lệnh tại zone còn hiệu lực + đảo chiều."""
    D = data.load('NQ') if D is None else D
    C, Bg = ctx.load('NQ'), bong.load(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    G = ve_v6.nguon(D)
    P = v8.prep(D)
    S, T = v9.bang_review(D, P, m, G)
    assert T.columns.is_unique and set(T.nhom) <= set(bc9.VAO9) and (T.zv_id.values >= 0).all() and T.zv_dc.values.all() and not T.zv_gt.values.any()
    L, ev, cham = ve_v8.chu_lenh(D, P, T, A, G)
    st = G.st(3.0, 'P')
    Pm = post_mortem(D, T)
    dc = r29.xet(D, T)
    lq = {x for _, x in dc if x >= 0}                                       # dòng của T ứng với một nhận xét ở các vòng trước
    n8 = bc9.nhom9(D, P, T[['side', 'i_k0', 'i_sig']], G, nlt=1).nhom.values      # luật ghé zone của bản 7, 8: mục Tại zone của trang bản 8 = 'zone' + 'zone_sai'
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
    co = [ev, T.tu_xn, [x in lq for x in range(len(T))], ~np.isin(n8, ('zone', 'zone_sai')), T.zv_rt.values]
    co += [T.zv_vt.values == v for v in ('trong', 'qua', 'truoc')] + [T.zv_qua.values == 0, T.zv_qua.values >= bc8.N_QUA, cham, T.big > 0, T.big < 0]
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
        chu = chu_boi_canh9(w, int(thu[j]), out['z'][z][4])
        tr.append([j - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), b['kind'], b['tf'], n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, int(flag[x]), b['tag'], b['chu'], int(kb[x]),
                   [bang.setdefault(t, len(bang)) for t in chu], z] + ([DONG_SOM] if w.dong_som else []))
    rg, sk = ve_v6.lop_range(G.rg(1), A, N); moc, mn = ve_v6.lop_gio(D, A, N)
    ses = np.unique(D.sess[m])
    B = types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses))
    tabs, tat_ca = muc_info(B, T, luu_y(B, T, dc))
    out.update(tr=tr, mode='trap', K=K7, KL=KL7, hide0=1, before=90, after=40, st=ve_v6.lop_cau_truc(st, A, N), rg=rg, re=sk, ot=1, moc=moc, mn=mn, all=tat_ca,
               wl=WL, w=list(bang), tabcol='boi_canh', fo=[[1 << i, t] for i, t in enumerate(FILTERS)], tabs=tabs,
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               title='Bản 9: chỉ lệnh tại zone, chỉ đánh đảo chiều — NQ, giai đoạn học', key='nq-v9-vong1-review', exp='nhan-xet-lenh-v9-vong1.csv',
               png='lenh-v9-vong1')      # số thứ tự lệnh đổi thì đổi khoá
    return out, T


def main():
    a = argparse.ArgumentParser(description='Trang xem lệnh của bản 9 (NQ, giai đoạn học, chỉ lệnh tại zone)')
    a.add_argument('--out')
    a = a.parse_args()
    D = data.load('NQ')
    out, T = build(D)
    path = a.out or os.path.join(HERE, 'out', 'xem_lenh_v9.html')
    ghi(out, path)
    print(f'{len(out["tr"])} lệnh, {out["n"]} nến -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    fl = np.array([r[17] for r in out['tr']])
    for b, t in out['fo']:
        print(f'  lọc "{t}": {((fl & b) > 0).sum()} lệnh')
    dc = r29.xet(D, T)
    print('  đối chiếu nhận xét: đạt %d / %d' % r29.dem(dc))
    for c, (ok, x) in zip(r29.DOI_CHIEU, dc):
        if ok is False:
            print(f'  CHƯA ĐẠT {c[0][5:]} {"buy " if c[1] > 0 else "sell"}: ' + (f'lệnh số {x + 1}' if x >= 0 else 'không có lệnh') + f'   ← {c[5]}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
