# -*- coding: utf-8 -*-
"""Vòng 13 — setup "trap + phân kỳ CVD" có đứng vững không khi đổi tham số, đổi tháng, và bỏ bóng đi (giai đoạn học, R:R 1:2).
    python r13_vung_chac.py"""
import sys
import numpy as np, pandas as pd
import trap
from trap import data
from r12_bien_the import row
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500)


def sig(D, P, dev, W=60, skip=3, traps=None, **kw):
    S = trap.setup_a(P, traps=traps, **kw); S = S[dev[S.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    X = trap.features(D, P, S, W=W, skip=skip)
    return pd.concat([S, X[[c for c in X.columns if c not in S.columns]]], axis=1)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    D = data.load('NQ'); P = trap.prep(D)
    dev = data.split_mask(D, 'DEV'); su = np.unique(D.sess[dev]); days = len(su); mid = np.median(su)
    R = lambda S, nm, **kw: row(D, S, days, mid, nm, **kw)
    S0 = sig(D, P, dev); V3 = S0[S0.div1]
    rows = [R(V3, 'V3 chuẩn: W=60, bỏ 3 nến sát, G=3, đóng ≥ 60 %, đệm 1 điểm')]
    for W in (20, 40, 90, 120, 240):
        S = sig(D, P, dev, W=W); rows.append(R(S[S.div1], f'đỉnh / đáy trước tìm trong {W} nến'))
    for sk in (2, 5, 8):
        S = sig(D, P, dev, skip=sk); rows.append(R(S[S.div1], f'bỏ {sk} nến sát trap'))
    for G in (1, 2, 4, 5):
        S = sig(D, P, dev, G=G); rows.append(R(S[S.div1], f'nến xác nhận trong {G} nến'))
    for cl in (0.5, 0.7, 0.8):
        S = sig(D, P, dev, clv=cl); rows.append(R(S[S.div1], f'nến xác nhận đóng ≥ {cl:.0%} biên độ'))
    S = sig(D, P, dev, need_body=False); rows.append(R(S[S.div1], 'không cần đóng vượt thân nến trap'))
    S = sig(D, P, dev, gap0=False); rows.append(R(S[S.div1], 'không vào ngay nến trap'))
    for b in (0.25, 2.0, 3.0, 5.0):
        s = V3.copy(); s['sl'] = s.sl - s.side * (b - trap.BUF); rows.append(R(s, f'đệm qua râu {b:g} điểm'))
    print('### Đổi từng tham số một (mọi thứ khác giữ chuẩn)')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    # ---- bỏ bóng: râu dài không bóng + phân kỳ; và mọi nến xác nhận + phân kỳ
    uw, lw = P['uw'], P['lw']
    nb = (P['tb'] == 0) & (P['gb'] == 0) & (uw >= np.percentile(uw[P['tb'] > 0], 25))
    ns = (P['ts'] == 0) & (P['gs'] == 0) & (lw >= np.percentile(lw[P['ts'] > 0], 25))
    C = sig(D, P, dev, traps=(nb, ns))
    rows = [R(V3, 'V3: có bóng trap + phân kỳ'), R(C[C.div1], 'ĐC: râu dài KHÔNG bóng + phân kỳ'), R(C[~C.div1], 'ĐC: râu dài không bóng, không phân kỳ'),
            R(S0[~S0.div1], 'có bóng trap, không phân kỳ')]
    print('\n### Bóng trap có thêm gì cho phân kỳ không')
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    # ---- theo tháng, theo biên độ, theo phía, theo giờ
    T = trap.score(D, V3)
    mo = pd.to_datetime(D.t[T.i_sig.values], unit='s').strftime('%Y-%m')
    g = lambda key: pd.DataFrame([dict(nhom=k, n=len(t), wr_lo=(t.res_p == 1).mean(), wr_hi=(t.res_o == 1).mean(), R_lo=t.R_p.mean(), sl_tv=t.s.median())
                                  for k, t in T.groupby(key)]).round(3).to_string(index=False)
    print('\n### V3 theo tháng'); print(g(mo))
    print('\n### V3 theo biên độ nến trung bình lúc vào (điểm)'); print(g(pd.cut(T.ar20, [0, 6, 9, 13, 20, 99]).astype(str)))
    print('\n### V3 theo phía'); print(g(np.where(T.side > 0, 'buy', 'sell')))
    m = T.mod_ny.values
    print('\n### V3 theo giờ'); print(g(np.where((m >= 1080) | (m < 180), '1 Á', np.where(m < 570, '2 Âu', np.where(m < 690, '3 Mỹ 09:30-11:30', '4 Mỹ sau 11:30')))))
    print('\n### V3 theo số nến từ trap tới xác nhận'); print(g(T.gap))
