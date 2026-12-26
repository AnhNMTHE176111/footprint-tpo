# -*- coding: utf-8 -*-
"""Dựng trang xem MỌI lệnh (thắng lẫn thua) của luật chính "trap + phân kỳ CVD".

    python ve_trap.py            # giai đoạn học (tới 16/10/2026)      -> out/xem_lenh_trap.html
    python ve_trap.py LOCK       # giai đoạn kiểm mù (từ 19/10/2026)   -> out/xem_lenh_trap_kiem_mu.html; chỉ chạy được SAU khi đã chấm
                                 #                                        giai đoạn đó bằng r14_kiem_trap.py (có out/kiem_trap_LOCK.txt)

Dùng chung khuôn ve_sl.template.html với trang xem lệnh thua cũ. Trên hình có thêm: nến trap, nến xác nhận, đường nối hai đỉnh / đáy
phân kỳ trên giá và trên CVD, stop-loss qua râu, đích gấp đôi."""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import trap, luat_trap, bong, ve_sl
from trap import data
import ctx   # noqa: E402
from r1_mo_sl import post_mortem


def main(split='DEV'):
    lock = split == 'LOCK'
    if lock and not os.path.exists(os.path.join(HERE, 'out', 'kiem_trap_LOCK.txt')):
        sys.exit('Chưa chấm giai đoạn niêm phong (r14_kiem_trap.py LOCK) thì không vẽ lệnh của giai đoạn đó.')
    D = data.load('NQ'); C = ctx.load('NQ'); P = trap.prep(D); Bg = bong.load(D)
    dev = data.split_mask(D, split); im = np.flatnonzero(dev); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    S = luat_trap.signals(D, P, dev); T = luat_trap.trades(D, S, 1)
    Pm = post_mortem(D, T)
    q = lambda x: np.rint(np.asarray(x, float) * 4)
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64).tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    out = ve_sl.base(D, C, N, dd, bt, A)
    tr = []
    for w, p in zip(T.itertuples(), Pm.itertuples()):
        sd, a, b = int(w.side), int(w.i_trap), int(w.i_sig)
        p0 = trap._prev_swing(P, a, sd, luat_trap.W, luat_trap.SKIP)
        ix = a + int(np.argmax(D.h[a:b + 1] if sd < 0 else -D.l[a:b + 1]))
        res = int(w.res_p)
        lab = ('M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        n0 = lambda v: 0 if pd.isna(v) else int(v)
        tr.append([b - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), 0, 1, n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, [p0 - A if p0 >= A else None, ix - A, a - A],
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * luat_trap.RR * w.s)), res,
                   (1 if w.wick_rel >= luat_trap.WICK_MIN else 0) | (2 if w.tr_60 > 0 else 0)])
    nm = ('Xem lệnh trap + phân kỳ CVD — NQ, giai đoạn kiểm mù', 'nq-trap-t1-review-kiem-mu', 'nhan-xet-lenh-trap-kiem-mu.csv', 'lenh-trap-kiem-mu', 'xem_lenh_trap_kiem_mu.html') if lock else \
         ('Xem lệnh trap + phân kỳ CVD — NQ', 'nq-trap-t1-review', 'nhan-xet-lenh-trap.csv', 'lenh-trap', 'xem_lenh_trap.html')
    out.update(tr=tr, mode='trap', K=['Trap + phân kỳ CVD'], title=nm[0], key=nm[1], exp=nm[2], png=nm[3],
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'])
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    p = os.path.join(HERE, 'out', nm[4])
    open(p, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))
    w = (T.res_p.values == 1).sum()
    print(f'{len(tr)} lệnh ({w} thắng, {len(tr) - w} không thắng), {N - A} nến -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1] if len(sys.argv) > 1 else 'DEV')
