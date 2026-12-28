# -*- coding: utf-8 -*-
"""Vòng 16 — thuật toán tổng thể bản 3 (v2.py): CHỜ NẾN XÁC NHẬN + STOP-LOSS QUA RÂU, chỉ giữ lệnh "rõ ràng", xếp hạng A / B;
chấm tổng thể, từng hạng, từng setup, kèm các nhóm ĐÃ BỎ (để đối chiếu) và hai đối chứng.
    python r16_tong_the.py DEV        # giai đoạn học
    python r16_tong_the.py LOCK       # giai đoạn 19/10 → 11/12 (đã mở hai lần cho các luật trước — không còn mù); chỉ chạy MỘT lần
                                      # sau khi v2.py đã commit, script không cho chấm lại
Ghi ra out/tong_the_<giai đoạn>.txt."""
import os, sys
import numpy as np, pandas as pd
import trap, v2
from trap import data
from r12_bien_the import boot
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 200)
HERE = os.path.dirname(os.path.abspath(__file__))
RISK, START, DAYS_MONTH = 25.0, 10000.0, 21


def row(D, T, days, nm, mid):
    r = trap.line(T, days, nm, v2.RR)
    if len(T):
        h = D.sess[T.i_sig.values] <= mid
        for k, t in (('nua_dau', T[h]), ('nua_sau', T[~h])):
            r[k] = f'{len(t)}: {(t.res_p.values == 1).mean():.3f} R{t.R_p.mean():+.2f}' if len(t) else ''
        r['R_90'] = '%+.2f..%+.2f' % boot(D, T)
        r['thang_10000'] = round(START + DAYS_MONTH * r['per_day'] * r['R_lo'] * RISK), round(START + DAYS_MONTH * r['per_day'] * r['R_hi'] * RISK)
    return r


def report(D, split):
    P = trap.prep(D); m = data.split_mask(D, split)
    ses = np.unique(D.sess[m]); days = len(ses); mid = np.median(ses)
    S = v2.signals(D, P, m)                                             # bản 3
    S2 = v2.signals(D, P, m, v2.entries(D, P, drop=()), ban=2)          # bản 2: mọi setup, chưa bỏ gì — chỉ để đối chiếu
    out = [f'===== {split}: {days} phiên, {D.s_date[ses[0]]} → {D.s_date[ses[-1]]}; R:R 1:{v2.RR:g}, phí {trap.COST} điểm; wr_lo .. wr_hi = kịch bản xấu .. tốt',
           f'{len(S)} tín hiệu bản 3 sau hai phép lọc chung và luật "rõ ràng" (trước khi gộp một vị thế một lúc); bản 2 có {len(S2)} tín hiệu.',
           'Mỗi dòng là một sổ riêng, một vị thế một lúc trong sổ đó.']
    rows = []
    add = lambda nm, f=None, src=None: rows.append(row(D, v2.trades(D, S if src is None else src, f), days, nm, mid))
    T = v2.trades(D, S); T.to_pickle(os.path.join(data.out_dir('NQ'), f'scalp_v2_{split}.pkl'))
    rows.append(row(D, T, days, 'TỔNG THỂ BẢN 3: hạng A + hạng B', mid))
    g = S.grade.values; tb, st = v2.has(S, 'TRAPB'), v2.has(S, 'STKR')
    add('HẠNG A: bóng trap + lý do đi kèm', g == 'A')
    add('    A: phân kỳ CVD + bóng trap', tb & v2.has(S, 'DIV'))
    for tf in v2.TFS['DIV']:
        add(f'        phân kỳ CVD M{tf} + bóng trap', tb & v2.has(S, 'DIV', tf))
    add('    A: Fail Break + bóng trap', tb & v2.has(S, 'FB'))
    add('    A: kiệt sức + bóng trap', tb & v2.has(S, 'EXH'))
    add('    A: test lại chuỗi + bóng trap', tb & st)
    add('HẠNG B: bóng trap đứng một mình / test lại chuỗi không có bóng trap', g == 'B')
    add('    B: bóng trap đứng một mình', tb & (g == 'B'))
    add('    B: test lại chuỗi, không có bóng trap', st & ~tb)
    for tf in v2.TFS['STKR']:
        add(f'        test lại chuỗi M{tf}, không có bóng trap', v2.has(S, 'STKR', tf) & ~tb)
    add('Mọi lệnh có bóng trap (A + phần bóng trap của B)', tb)
    for nm, f in (('Bản 3, thuận H1', S.tr_60.values > 0), ('Bản 3, ngược H1', S.tr_60.values < 0)):
        add(nm, f)
    # để đối chiếu: bản 2 và các nhóm đã bỏ
    add('ĐỐI CHIẾU — bản 2: mọi setup, chưa bỏ gì', None, S2)
    lone = ~v2.has(S2, 'TRAPB') & ~v2.has(S2, 'STKR')
    add('ĐÃ BỎ: setup không có bóng trap, không phải test lại chuỗi', lone, S2)
    for kd in ('DIV', 'FB', 'EXH', 'ABS', 'POCL'):
        add(f'    đã bỏ: {v2.NAMES[v2.KINDS.index(kd)]}, không có bóng trap', lone & v2.has(S2, kd), S2)
    add('    (bản 2) Hấp thụ, mọi lệnh', v2.has(S2, 'ABS'), S2)
    add('    (bản 2) Ô POC lệch, mọi lệnh', v2.has(S2, 'POCL'), S2)
    # đối chứng: mọi nến xác nhận (không cần setup), stop-loss qua râu 2 nến; vào ngẫu nhiên cùng khoảng stop-loss
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    ix = np.flatnonzero(m)[1:-2]
    C = []
    for sd in (1, -1):
        j = np.array([i for i in ix if trap._conf(o, h, l, c, P['dl'], i, sd, v2.CLV) and D.sess[i - 1] == D.sess[i]])
        C.append(pd.DataFrame(dict(i_sig=j, side=sd, sl=(np.minimum(l[j], l[j - 1]) - trap.BUF) if sd > 0 else (np.maximum(h[j], h[j - 1]) + trap.BUF))))
    rows.append(row(D, trap.score(D, pd.concat(C), rr=v2.RR, max_bars=v2.MAX_BARS), days, 'ĐỐI CHỨNG: mọi nến xác nhận, không cần setup', mid))
    rng = np.random.default_rng(16)
    ri = np.sort(rng.choice(ix, min(20000, len(ix)), replace=False)); rs = rng.choice(np.array([-1, 1]), len(ri))
    rows.append(row(D, trap.score(D, pd.DataFrame(dict(i_sig=ri, side=rs, sl=D.o[ri + 1] - rs * rng.choice(T.s.values, len(ri)))), rr=v2.RR, max_bars=v2.MAX_BARS),
                    days, 'ĐỐI CHỨNG: vào ngẫu nhiên, cùng khoảng stop-loss', mid))
    out.append(pd.DataFrame(rows).round(3).to_string(index=False))
    for nm, t in (('Tổng thể bản 3', T), ('Hạng A', v2.trades(D, S, g == 'A'))):
        mo = pd.to_datetime(D.t[t.i_sig.values], unit='s').strftime('%m')
        out.append(f'\n{nm} theo tháng: ' + ' · '.join(f'{k}: {len(x)} lệnh {(x.res_p.values == 1).mean():.1%} R{x.R_p.mean():+.2f}' for k, x in t.groupby(mo)))
    return '\n'.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    split = sys.argv[1]
    out = os.path.join(HERE, 'out', f'tong_the_{split}.txt')
    if split == 'LOCK' and os.path.exists(out):
        sys.exit(f'Giai đoạn 19/10 → 11/12 đã chấm rồi ({out}). Không chấm lại.')
    txt = report(data.load('NQ'), split)
    print(txt)
    open(out, 'w', encoding='utf-8').write(txt + '\n')
