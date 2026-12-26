# -*- coding: utf-8 -*-
"""Dựng trang xem MỌI lệnh (thắng lẫn thua) của luật chính T1 "trap + phân kỳ CVD" trong giai đoạn học: out/xem_lenh_trap.html

    python ve_trap.py

Dùng chung khuôn ve_sl.template.html với trang xem lệnh thua cũ. Trên hình có thêm: nến trap, nến xác nhận, đường nối hai đỉnh / đáy
phân kỳ trên giá và trên CVD, stop-loss qua râu, đích gấp đôi. Chỉ vẽ giai đoạn học (tới 16/10/2026) — không vẽ giai đoạn niêm phong."""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import trap, luat_trap, bong, ve_sl
from trap import data
import ctx   # noqa: E402
from r1_mo_sl import post_mortem


def main():
    D = data.load('NQ'); C = ctx.load('NQ'); P = trap.prep(D); Bg = bong.load(D)
    dev = data.split_mask(D, 'DEV'); N = int(np.flatnonzero(dev)[-1]) + 1
    S = luat_trap.signals(D, P, dev); T = luat_trap.trades(D, S, 1)
    Pm = post_mortem(D, T)
    q = lambda x: np.rint(np.asarray(x, float) * 4)
    k = Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[:k]
    dd = np.c_[di, np.rint((Bg['dot_tick'][:k] - 7.5) / 8), Bg['dot_side'][:k], Bg['dot_val'][:k]].astype(np.int64).tolist()
    k = Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[:k]
    bt = np.c_[bi, Bg['big_tick'][:k], Bg['big_side'][:k], Bg['big_val'][:k], Bg['big_thr'][:k]].astype(np.int64).tolist()
    out = ve_sl.base(D, C, N, dd, bt)
    tr = []
    for w, p in zip(T.itertuples(), Pm.itertuples()):
        sd, a, b = int(w.side), int(w.i_trap), int(w.i_sig)
        p0 = trap._prev_swing(P, a, sd, luat_trap.W, luat_trap.SKIP)
        ix = a + int(np.argmax(D.h[a:b + 1] if sd < 0 else -D.l[a:b + 1]))
        res = int(w.res_p)
        lab = ('M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        n0 = lambda v: 0 if pd.isna(v) else int(v)
        tr.append([b, int(w.i_fill), int(w.i_exit_p), sd, int(q(w.fill)), 0, 1, n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, [p0 if p0 >= 0 else None, ix, a],
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * luat_trap.RR * w.s)), res,
                   (1 if w.wick_rel >= luat_trap.WICK_MIN else 0) | (2 if w.tr_60 > 0 else 0)])
    out.update(tr=tr, mode='trap', K=['Trap + phân kỳ CVD'], title='Xem lệnh trap + phân kỳ CVD — NQ', key='nq-trap-t1-review',
               exp='nhan-xet-lenh-trap.csv', png='lenh-trap', verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'])
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    p = os.path.join(HERE, 'out', 'xem_lenh_trap.html')
    open(p, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))
    w = (T.res_p.values == 1).sum()
    print(f'{len(tr)} lệnh ({w} thắng, {len(tr) - w} không thắng), {N} nến -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
