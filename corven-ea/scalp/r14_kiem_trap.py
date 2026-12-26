# -*- coding: utf-8 -*-
"""Chấm các luật đóng băng trong luat_trap.py trên một giai đoạn, ghi ra out/kiem_trap_<giai đoạn>.txt.
    python r14_kiem_trap.py DEV        # giai đoạn học
    python r14_kiem_trap.py LOCK       # giai đoạn niêm phong — chỉ chạy MỘT lần, sau khi luat_trap.py đã commit"""
import os, sys
import numpy as np, pandas as pd
import trap, luat_trap
from trap import data
from r12_bien_the import boot
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 200)
HERE = os.path.dirname(os.path.abspath(__file__))
RISK, START, DAYS_MONTH = 25.0, 10000.0, 21


def report(D, split):
    P = trap.prep(D); m = data.split_mask(D, split)
    ses = np.unique(D.sess[m]); days = len(ses); mid = np.median(ses)
    S = luat_trap.signals(D, P, m)
    out = [f'===== {split}: {days} phiên, {D.s_date[ses[0]]} → {D.s_date[ses[-1]]}; R:R 1:{luat_trap.RR:g}, phí {trap.COST} điểm; wr_lo .. wr_hi = kịch bản xấu .. tốt']
    rows, mon = [], []
    for q, (nm, _) in enumerate(luat_trap.RULES):
        T = luat_trap.trades(D, S, q)
        r = trap.line(T, days, nm, luat_trap.RR)
        if len(T):
            h = D.sess[T.i_sig.values] <= mid
            for k, t in (('nua_dau', T[h]), ('nua_sau', T[~h])):
                r[k] = f'{len(t)}: {(t.res_p.values == 1).mean():.3f} R{t.R_p.mean():+.2f}' if len(t) else ''
            r['R_90'] = '%+.2f..%+.2f' % boot(D, T)
            r['thang_10000'] = round(START + DAYS_MONTH * r['per_day'] * r['R_lo'] * RISK), round(START + DAYS_MONTH * r['per_day'] * r['R_hi'] * RISK)
            mo = pd.to_datetime(D.t[T.i_sig.values], unit='s').strftime('%m')
            mon.append(nm + ' | ' + ' · '.join(f'{k}: {len(t)} lệnh {(t.res_p.values == 1).mean():.0%} R{t.R_p.mean():+.2f}' for k, t in T.groupby(mo)))
        rows.append(r)
        T.to_pickle(os.path.join(data.out_dir('NQ'), f'scalp_trap_{split}_T{q}.pkl'))
    out.append(pd.DataFrame(rows).round(3).to_string(index=False))
    out.append('\nTheo tháng (số lệnh, thắng kịch bản xấu, R mỗi lệnh):'); out += mon
    return '\n'.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    split = sys.argv[1]
    out = os.path.join(HERE, 'out', f'kiem_trap_{split}.txt')
    if split == 'LOCK' and os.path.exists(out):
        sys.exit(f'Giai đoạn niêm phong đã chấm rồi ({out}). Không chấm lại.')
    txt = report(data.load('NQ'), split)
    print(txt)
    open(out, 'w', encoding='utf-8').write(txt + '\n')
