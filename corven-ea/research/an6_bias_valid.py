# -*- coding: utf-8 -*-
"""Kiểm đòn bẩy duy nhất có tín hiệu ở vòng 0: bias + stop rộng trên GC.
Luật đóng băng từ DEV: buy khi giá đóng M1 đã ở trên đỉnh phiên trước > 0,74U; stop 1,2U; đích 2,4U; giữ tối đa 2760 nến.
(và ảnh gương: sell khi dưới đáy phiên trước > 0,74U). Chấm DEV rồi VALID. Lấy mẫu mỗi 30 phút để bớt trùng lặp."""
import sys
from an_lib import *
import ctx
sym = 'GC'
D = data.load(sym); C = ctx.load(sym, ['U', 'p_hi', 'p_lo'])
U = C['U']
for split in ('DEV', 'VALID'):
    m = data.split_mask(D, split) & np.isfinite(U) & np.isfinite(C['p_hi'])
    rows = []
    for side, cond, nm in ((1, (D.c - C['p_hi']) / U > 0.74, 'buy: trên đỉnh phiên trước > 0,74U'),
                           (-1, (C['p_lo'] - D.c) / U > 0.74, 'sell: dưới đáy phiên trước > 0,74U'),
                           (1, np.ones(D.n, bool), 'buy bất kỳ lúc nào'), (-1, np.ones(D.n, bool), 'sell bất kỳ lúc nào')):
        i = np.flatnonzero(m & cond)[::30]
        r = bt.run(D, i, side, D.c[i] - side * 1.2 * U[i], rr=2.0, max_bars=2760, flat_eos=False)
        ok = ~np.isnan(r['R'])
        lo, hi = boot_ci(r['R'][ok], D.sess[i][ok])
        rows.append(dict(luật=nm, n=int(ok.sum()), phiên=len(np.unique(D.sess[i][ok])), hit=(r['exit'][ok] == 1).mean(), R=r['R'][ok].mean(), lo5=lo, hi95=hi))
    show(pd.DataFrame(rows), f'GC {split}: stop 1,2U, đích 2,4U')
