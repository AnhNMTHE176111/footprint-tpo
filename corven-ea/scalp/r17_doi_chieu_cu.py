# -*- coding: utf-8 -*-
"""Vòng 17 — đối chiếu từng lệnh của bản gốc (vào ngay, stop-loss 3 điểm) với bản 3 (chờ nến xác nhận, stop-loss qua râu, chỉ lệnh "rõ ràng").
    python r17_doi_chieu_cu.py            # chỉ giai đoạn học

Một lệnh bản gốc được coi là "còn" nếu bản 3 có lệnh cùng phía với nến xác nhận cách nến tín hiệu cũ không quá 8 nến M1 (trước hoặc
sau); không có thì là "bỏ" (không có nến xác nhận, setup bị phá trước khi có nến xác nhận, stop-loss quá xa, bản 3 không còn
coi đó là setup — ví dụ Fail Break chỉ quét râu — hoặc lệnh không có bóng trap / test lại chuỗi nên bị coi là không rõ ràng). Bảng chỉ để mô tả, không dùng để ra lệnh. Ghi out/doi_chieu_cu.txt."""
import os, sys
import numpy as np, pandas as pd
import trap, v2
from trap import data, sim
import trig
from r1_mo_sl import dedup
pd.set_option('display.width', 250)
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = dict(DIV7='Phân kỳ CVD', ABS='Hấp thụ rồi test lại', EXH='Kiệt sức', TRAP='Fail Break (phá vỡ thất bại)', POCL='Ô POC lệch hẳn một bên', STKR='Test lại chuỗi mất cân bằng')
WIN = 8

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); P = trap.prep(D); dev = data.split_mask(D, 'DEV')
    G = trig.load('NQ'); G = G[G.i_sig >= 0]
    G = G[dev[G.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    T0 = sim.run2(D, G.i_sig.values.astype(np.int64), G.side.values.astype(np.int64), 3.0, cost=trap.COST)
    k = dedup(T0); G, T0 = G[k].reset_index(drop=True), T0[k].reset_index(drop=True)
    S = v2.signals(D, P, dev)
    T2 = trap.score(D, S, rr=v2.RR, max_bars=v2.MAX_BARS, one=False)            # từng lệnh bản 3, chưa gộp
    key = {}
    for q, (j, sd) in enumerate(zip(T2.i_sig.values, T2.side.values)):
        key.setdefault((int(sd)), []).append((int(j), q))
    arr = {sd: np.array(v) for sd, v in key.items()}
    m = np.full(len(G), -1)
    for q, (i, sd) in enumerate(zip(G.i_sig.values, G.side.values)):
        a = arr[int(sd)]; lo, hi = np.searchsorted(a[:, 0], i - WIN), np.searchsorted(a[:, 0], i + WIN, side='right')
        if hi > lo:
            m[q] = a[lo + np.argmin(np.abs(a[lo:hi, 0] - i)), 1]
    kept = m >= 0
    win0, lose0 = T0.res_p.values == 1, T0.sure.values & (T0.res_p.values == 2)
    r2 = np.where(kept, T2.res_p.values[np.maximum(m, 0)], 0)
    rows = []
    for nm, f in [('Mọi lệnh bản gốc', np.ones(len(G), bool))] + [(OLD[kd], G.kind.values == kd) for kd in OLD]:
        n = f.sum(); kp = f & kept
        rows.append(dict(setup_ban_goc=nm, lenh_cu=n, thang_cu=f'{(win0 & f).sum() / n:.1%}', con=kp.sum(), ti_le_con=f'{kp.sum() / n:.1%}', bo=n - kp.sum(),
                         con_thang_moi=f'{(r2[kp] == 1).mean():.1%}' if kp.sum() else '', thua_cu=(lose0 & f).sum(), thua_cu_bo=(lose0 & f & ~kept).sum(),
                         thua_cu_thanh_thang=(lose0 & kp & (r2 == 1)).sum(), thua_cu_van_thua=(lose0 & kp & (r2 != 1)).sum(),
                         thang_cu_bo=(win0 & f & ~kept).sum(), thang_cu_thanh_thua=(win0 & kp & (r2 != 1)).sum()))
    txt = (f'Giai đoạn học: {len(G)} lệnh bản gốc (vào ngay, stop-loss 3 điểm, một vị thế một lúc) so với {len(T2)} tín hiệu bản 3 (chưa gộp).\n'
           f'"còn" = bản 3 có lệnh cùng phía, nến xác nhận cách nến tín hiệu cũ ≤ {WIN} nến M1. thang_cu tính theo kịch bản xấu.\n'
           + pd.DataFrame(rows).to_string(index=False))
    d = T2.s.values[np.maximum(m, 0)][kept]
    txt += f'\nKhoảng stop-loss của các lệnh còn: trung vị {np.median(d):.1f} điểm (25 % / 75 %: {np.percentile(d, 25):.1f} / {np.percentile(d, 75):.1f}); bản gốc 3 điểm.'
    lag = (T2.i_sig.values[np.maximum(m, 0)] - G.i_sig.values)[kept]
    txt += f'\nNến xác nhận so với nến tín hiệu cũ: sớm hơn {(lag < 0).mean():.0%}, cùng nến {(lag == 0).mean():.0%}, muộn hơn {(lag > 0).mean():.0%}.'
    print(txt); open(os.path.join(HERE, 'out', 'doi_chieu_cu.txt'), 'w', encoding='utf-8').write(txt + '\n')
