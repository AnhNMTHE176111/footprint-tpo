# -*- coding: utf-8 -*-
"""Vòng 10 — hai setup theo nhận xét của người học (trap + nến xác nhận; test chuỗi mất cân bằng + nến xác nhận),
stop-loss qua râu, R:R 1:2, giai đoạn học.      python r10_trap.py

In: (1) setup có bắt đúng các nến người học chỉ ra không; (2) kết quả từng setup, từng nửa giai đoạn học;
(3) đối chứng: cùng nến xác nhận + cùng cách đặt stop-loss nhưng KHÔNG có bóng trap / không có vùng — để biết bóng có thêm gì không."""
import sys
import numpy as np, pandas as pd
import trap
from trap import data
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500)

# nến xác nhận người học chỉ ra ngày 18/06 (giờ VN, phía lệnh)
EX_A = (('14:06', -1), ('15:13', -1), ('18:12', 1), ('19:59', -1), ('20:05', 1), ('21:26', -1), ('22:14', -1), ('22:47', 1))
EX_B = (('17:31', -1), ('22:43', -1))


def idx(D, hm):
    return int(np.searchsorted(D.t, pd.Timestamp('2026-06-18 ' + hm).timestamp() - 25200))


def halves(D, T, days, label, rr=2.0):
    ses = D.sess[T.i_sig.values]; mid = np.median(np.unique(D.sess[data.split_mask(D, 'DEV')]))
    r = trap.line(T, days, label, rr)
    for nm, m in (('nua_dau', ses <= mid), ('nua_sau', ses > mid)):
        t = T[m]
        r[nm] = f"{(t.res_p.values == 1).mean():.3f}..{(t.res_o.values == 1).mean():.3f} R{t.R_p.mean():+.2f}" if len(t) else ''
    return r


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); P = trap.prep(D)
    dev = data.split_mask(D, 'DEV'); days = len(np.unique(D.sess[dev]))
    inD = lambda S: S[dev[S.i_sig.values]].reset_index(drop=True)
    A, B = trap.setup_a(P), trap.setup_b(P)
    print('### Setup có bắt đúng nến người học chỉ ra (18/06)?')
    for S, EX in ((A, EX_A), (B, EX_B)):
        for hm, sd in EX:
            j = idx(D, hm); r = S[(S.i_sig == j) & (S.side == sd)]
            e = S[(S.i_sig < j) & (S.i_sig >= j - 3) & (S.side == sd)]      # mỗi nến trap chỉ dùng một lần: có thể đã vào ở nến xác nhận sớm hơn
            vn = lambda i: pd.Timestamp(D.t[i] + 25200, unit='s').strftime('%H:%M')
            print(f"  {S.kind.iloc[0]} {hm} {'buy ' if sd > 0 else 'sell'}: " + (
                f"bắt, stop-loss {r.sl.iloc[0] - 294:.2f}, cách nến trap / test {int(r.gap.iloc[0])} nến" if len(r) else
                f"vào SỚM hơn, ở nến {vn(e.i_sig.iloc[-1])} (cách nến trap / test {int(e.gap.iloc[-1])} nến), stop-loss {e.sl.iloc[-1] - 294:.2f}" if len(e) else 'KHÔNG BẮT'))
    print(f'\ntrap buy {int((P["tb"] > 0)[dev].sum())} nến, trap sell {int((P["ts"] > 0)[dev].sum())} nến trong {int(dev.sum())} nến; tín hiệu A {len(inD(A))}, B {len(inD(B))}')

    rows = []
    A, B = inD(A), inD(B)
    TA = trap.score(D, A); TB = trap.score(D, B); TBc = trap.score(D, B, sl='sl_c')
    rows.append(halves(D, TA, days, 'A trap + xác nhận'))
    for g in range(4):
        rows.append(halves(D, TA[TA.gap == g], days, f'  A, nến xác nhận cách trap {g} nến'))
    rows.append(halves(D, TB, days, 'B test chuỗi + xác nhận, SL qua râu nhịp test'))
    rows.append(halves(D, TBc, days, 'B, SL chỉ qua nến xác nhận'))
    AB = pd.concat([A, B], ignore_index=True)
    rows.append(halves(D, trap.score(D, AB), days, 'A + B gộp, một vị thế một lúc'))
    # ---- đối chứng 1: râu dài tương đương nhưng KHÔNG có bóng trong râu, rồi cùng nến xác nhận
    uw, lw = P['uw'], P['lw']
    wb = np.median(uw[P['tb'] > 0]); ws = np.median(lw[P['ts'] > 0])
    nb = (P['tb'] == 0) & (P['gb'] == 0) & (uw >= np.percentile(uw[P['tb'] > 0], 25))
    ns = (P['ts'] == 0) & (P['gs'] == 0) & (lw >= np.percentile(lw[P['ts'] > 0], 25))
    C1 = inD(trap.setup_a(P, traps=(nb, ns)))
    rows.append(halves(D, trap.score(D, C1), days, f'ĐC1: râu dài không bóng + xác nhận (râu trap trung vị {wb:.1f} / {ws:.1f})'))
    # ---- đối chứng 2: mọi nến "xác nhận", stop-loss qua râu của 2 nến gần nhất
    allb = np.ones(D.n, bool)
    C2 = inD(trap.setup_a(P, G=1, need_body=False, gap0=False, traps=(allb, allb), first=False))
    rows.append(halves(D, trap.score(D, C2), days, 'ĐC2: mọi nến xác nhận, SL qua râu 2 nến'))
    # ---- đối chứng 3: vào ngẫu nhiên, khoảng stop-loss bốc từ chính setup A
    rng = np.random.default_rng(11)
    ri = np.sort(rng.choice(np.flatnonzero(dev)[:-2], 20000, replace=False)); rs = rng.choice(np.array([-1, 1]), len(ri))
    s = rng.choice(TA.s.values, len(ri))
    C3 = pd.DataFrame(dict(i_sig=ri, side=rs, sl=D.o[ri + 1] - rs * s))
    rows.append(halves(D, trap.score(D, C3, one=False), days, 'ĐC3: vào ngẫu nhiên, cùng khoảng stop-loss'))
    print('\n### Giai đoạn học, R:R 1:2, phí 0,5 điểm. wr_lo .. wr_hi = kịch bản xấu .. tốt; R đã trừ phí')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    TA.to_pickle(data.out_dir('NQ') + '/scalp_TA.pkl'); TB.to_pickle(data.out_dir('NQ') + '/scalp_TB.pkl')
