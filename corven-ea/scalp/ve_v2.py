# -*- coding: utf-8 -*-
"""Dựng trang xem MỌI lệnh (thắng lẫn thua) của thuật toán tổng thể bản 3 (v2.py): chờ nến xác nhận + stop-loss qua râu, chỉ lệnh
"rõ ràng" (bóng trap hoặc test lại chuỗi), xếp hạng A / B.

    python ve_v2.py            # giai đoạn học (tới 16/10/2026)        -> out/xem_lenh_v3.html
    python ve_v2.py LOCK       # giai đoạn 2 (19/10 → 11/12/2026)      -> out/xem_lenh_v3_giai_doan_2.html; chỉ chạy được SAU khi đã chấm
                               #                                          giai đoạn đó bằng r16_tong_the.py (có out/tong_the_LOCK.txt)
    python ve_v2.py DEV 4      # bản 4 (đủ hai điều kiện: một bên thất bại + một bên thắng), giai đoạn học -> out/xem_lenh_v4.html

Dùng chung khuôn ve_sl.template.html. Trên hình: nến setup (tên theo loại), nến xác nhận, đường phân kỳ, mức bị phá, vùng chuỗi mất
cân bằng, stop-loss qua râu, đích gấp đôi. Lệnh có nhiều setup thì dòng thông tin ghi đủ tên kèm hạng; bộ lọc "tín hiệu" xếp theo setup đứng tên;
bộ lọc điều kiện lọc được hạng A (bóng trap + lý do đi kèm)."""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import trap, v2, bong, ve_sl
from trap import data
import ctx   # noqa: E402
from r1_mo_sl import post_mortem


def main(split='DEV', ban=3):
    lock = split == 'LOCK'
    if lock and ban == 4:
        sys.exit('Bản 4 còn đang review: chưa mở giai đoạn 2.')
    if lock and not os.path.exists(os.path.join(HERE, 'out', 'tong_the_LOCK.txt')):
        sys.exit('Chưa chấm giai đoạn 2 (r16_tong_the.py LOCK) thì không vẽ lệnh của giai đoạn đó.')
    D = data.load('NQ'); C = ctx.load('NQ'); P = trap.prep(D); Bg = bong.load(D)
    m = data.split_mask(D, split); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    T = v2.trades(D, v2.signals(D, P, m, ban=ban))
    Pm = post_mortem(D, T)
    q = lambda x: np.rint(np.asarray(x, float) * 4)
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64).tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    out = ve_sl.base(D, C, N, dd, bt, A)
    ext = lambda a, b, sd: a + int(np.argmax(D.h[a:b + 1] if sd < 0 else -D.l[a:b + 1]))           # nến M1 có cực trị trong đoạn a .. b
    span = lambda i, tf: max(i - tf + 1, A, int(np.flatnonzero(D.sess[max(i - tf + 1, 0):i + 1] == D.sess[i])[0]) + max(i - tf + 1, 0))
    DIV, FB, STK = (v2.KINDS.index(x) for x in ('DIV', 'FB', 'STKR'))
    n0 = lambda v: 0 if pd.isna(v) else int(v)
    tr = []
    for w, p in zip(T.itertuples(), Pm.itertuples()):
        sd, b, kd, tf = int(w.side), int(w.i_sig), int(w.kind), int(w.tf)
        ik = int(w.i_key)
        key = ik if tf == 1 or kd == STK else ext(span(ik, tf), ik, sd)                              # nến setup khung lớn: đánh dấu ở nến M1 có cực trị
        p0 = ext(span(int(w.i_ref), tf), int(w.i_ref), sd) if kd == DIV and w.i_ref >= A else None
        res = int(w.res_p)
        lab = ('M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        e = [p0 - A if p0 is not None else None, ext(max(int(w.i_k0), A), b, sd) - A, key - A,
             int(q(w.lvl)) if kd == FB and not pd.isna(w.lvl) else None]
        if kd == STK:
            e += [int(q(w.zlo)), int(q(w.zhi)), max(int(w.i_ref) - A, 0)]
        if ban == 4:
            why = [v2.NAMES[v2.KINDS.index(x)] for x in v2.FAIL if w.kinds >> v2.KINDS.index(x) & 1]
            won = [t for x, t in v2.WIN_NAMES.items() if getattr(w, x)]
            flag, tag = (1 if w.fail else 2) | (4 if w.tr_60 > 0 else 0) | (8 if w.kinds >> STK & 1 else 0), v2.tags(w.kt)
        else:
            flag, tag = (1 if w.grade == 'A' else 0) | (2 if w.tr_60 > 0 else 0), v2.tags(w.kt) + ' · hạng ' + w.grade
        tr.append([b - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), kd, tf, n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res,
                   flag, tag] + ([[', '.join(why).lower().replace('cvd', 'CVD'), ', '.join(won)]] if ban == 4 else []))
    nm = ('Thuật toán tổng thể bản 3 — NQ, giai đoạn 2 (19/10 → 11/12)', 'nq-v3-review-gd2', 'nhan-xet-lenh-v3-giai-doan-2.csv', 'lenh-v3-gd2', 'xem_lenh_v3_giai_doan_2.html') if lock else \
         ('Thuật toán tổng thể bản 3 — NQ, giai đoạn học', 'nq-v3-review', 'nhan-xet-lenh-v3.csv', 'lenh-v3', 'xem_lenh_v3.html')
    out.update(tr=tr, mode='trap', K=list(v2.NAMES), KL=list(v2.KEY_LABEL), title=nm[0], key=nm[1], exp=nm[2], png=nm[3], flag='Hạng A',
               fq=['Hạng A + thuận H1', 'Hạng A: bóng trap + lý do đi kèm', 'Thuận H1'], verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'])
    if ban == 4:
        nm = ('Bản 4: đủ hai điều kiện — NQ, giai đoạn học', 'nq-v4-review', 'nhan-xet-lenh-v4.csv', 'lenh-v4', 'xem_lenh_v4.html')
        out.update(title=nm[0], key=nm[1], exp=nm[2], png=nm[3],
                   fo=[[1, 'Đủ cả hai điều kiện'], [2, 'Test lại chuỗi, chưa thấy bên thất bại'], [9, 'Test lại chuỗi, có bên thất bại'], [5, 'Đủ cả hai + thuận H1']])
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    p = os.path.join(HERE, 'out', nm[4])
    open(p, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))
    w = (T.res_p.values == 1).sum()
    print(f'{len(tr)} lệnh ({w} thắng, {len(tr) - w} không thắng), {N - A} nến -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1] if len(sys.argv) > 1 else 'DEV', int(sys.argv[2]) if len(sys.argv) > 2 else 3)
