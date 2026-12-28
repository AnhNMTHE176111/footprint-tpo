# -*- coding: utf-8 -*-
"""Vòng 18 — 10 vòng review bản 2 theo cách người học nhận xét (lệnh sai + lệnh bỏ lỡ). CHỈ giai đoạn học (tới 16/10/2026).
    python r18_review.py            # ghi out/review_10_vong.txt
Mỗi vòng: một câu hỏi rút từ nhận xét của người học → số đo trên giai đoạn học (cả hai nửa) → quyết định giữ / đổi.
Quy ước chấp nhận một thay đổi: có cơ chế trong nhận xét của người học, lợi ở CẢ hai nửa giai đoạn học, mẫu đủ lớn, và không làm
mất các nến người học đã khen. "Chấm độc lập" = chấm từng tín hiệu riêng (nhiều mẫu, để mổ xẻ); quyết định thì chấm "một vị thế một lúc"."""
import os, sys
import numpy as np, pandas as pd
import rv, v2, trap, sim
from r1_mo_sl import post_mortem
pd.set_option('display.width', 320); pd.set_option('display.max_rows', 400); pd.set_option('display.max_colwidth', 120)
HERE = os.path.dirname(os.path.abspath(__file__))
inf = np.inf
KI = {k: q for q, k in enumerate(v2.KINDS)}
SKIP = {'i_sig', 'side', 's', 'i_fill', 'fill', 'res_p', 'pnl_p', 'i_exit_p', 'res_o', 'pnl_o', 'i_exit_o', 'mfe', 'mae', 'R_p', 'R_o', 'sure', 'kind', 'tf', 'i_key',
        'i_k0', 'lvl', 'i_ref', 'sl', 'zlo', 'zhi', 'kinds', 'kt', 'grade', 'in_v2'}


def cuts(B, T, specs, min_n=40):
    rows = []
    for col, bins in specs:
        rows += rv.cut(B, T, col, bins, min_n=min_n)
    return rv.table(rows)


def keyset(S):
    return set(zip(S.i_sig.values.tolist(), S.side.values.tolist()))


def isin(S, ks):
    return np.array([(i, s) in ks for i, s in zip(S.i_sig.values.tolist(), S.side.values.tolist())], bool)


# ---------------------------------------------------------------- vòng 1: mổ lệnh thua + lệnh bỏ lỡ ở từng cửa chặn
def vong1(B, C):
    S0, T0, A0 = C['S0'], C['T0'], C['A0']
    out = ['VÒNG 1 — Lệnh thua đã thua thế nào; các cửa chặn của bản 2 có chặn mất lệnh tốt không?']
    out.append(rv.table([rv.line(B, T0, 'bản 2, một vị thế một lúc', mo=True), rv.line(B, A0, 'bản 2, chấm độc lập mọi tín hiệu')]))
    Pm = post_mortem(B.D, T0); los = T0.res_p.values == 2
    out.append('Lệnh thua, chuyện xảy ra sau khi chạm stop-loss: ' + ' · '.join(f'{k}: {v}' for k, v in Pm[los].nhan.value_counts().items()))
    mfe = (T0.mfe / T0.s).values; held = (T0.i_exit_p - T0.i_fill).values
    out.append(f'Lệnh thua từng lãi ≥ 1R: {(mfe[los] >= 1).mean():.1%}; từng lãi ≥ 0,5R: {(mfe[los] >= .5).mean():.1%}; chưa từng lãi 0,25R: {(mfe[los] < .25).mean():.1%}; '
               f'thua trong ≤ 2 nến: {(held[los] <= 2).mean():.1%}; số nến giữ lệnh trung vị thua {np.median(held[los]):.0f} / thắng {np.median(held[T0.res_p.values == 1]):.0f}.')
    rows = [rv.line(B, A0[~isin(A0, keyset(T0))], 'đang có vị thế nên bỏ (một vị thế một lúc)')]

    def gate(nm, E=None, **kw):
        S = rv.sig(B, C['E0'] if E is None else E, feats=False, **kw)
        rows.append(rv.line(B, rv.score(B, rv.diff(S, S0), one=False), nm + ' — riêng lệnh được thêm'))
        rows.append(rv.line(B, rv.score(B, S), nm + ' — cả sổ'))
    gate('bỏ lọc stop-loss > 3 nến trung bình', s_max=np.inf)
    gate('bỏ lọc 15 phút đầu phiên Mỹ', open_skip=0)
    gate('chờ nến xác nhận lâu gấp đôi (6 nến khung)', rv.cands(B, gmul=2))
    gate('nến vượt râu nến setup không huỷ setup', rv.cands(B, kill=False))
    gate('nến xác nhận chỉ cần đóng ở nửa thuận lệnh', rv.cands(B, clv=0.5))
    gate('nến xác nhận không cần delta thuận lệnh', rv.cands(B, need_delta=False))
    gate('nến xác nhận không cần đóng vượt thân nến setup', rv.cands(B, need_edge=False))
    gate('test lại chuỗi: chờ tới 4 nến sau nến test', rv.cands(B, Gb=4))
    gate('test lại chuỗi: nến test được tự xác nhận', rv.cands(B, jb=0))
    out.append('Lệnh bị từng cửa chặn loại ra (lệnh "bỏ lỡ"):\n' + rv.table(rows))
    # mọi nến xác nhận, có hay không có setup
    U = C['U']
    tb = (B.P['tb'] > 0) | (B.P['gb'] > 0); ts = (B.P['ts'] > 0) | (B.P['gs'] > 0)
    j, sd = U.i_sig.values, U.side.values
    trap2 = np.where(sd > 0, ts[j] | ts[j - 1], tb[j] | tb[j - 1])
    rows = [rv.line(B, U, 'MỌI nến xác nhận (stop-loss qua râu 2 nến), chấm độc lập'), rv.line(B, U[U.in_v2], '   bản 2 có setup'), rv.line(B, U[~U.in_v2], '   bản 2 không có setup'),
            rv.line(B, U[~U.in_v2 & U.cf_dot], '   không setup + bóng phe thắng nổ trong thân nến xác nhận'), rv.line(B, U[~U.in_v2 & trap2], '   không setup + bóng phe thua trong râu 2 nến'),
            rv.line(B, U[~trap2 & ~U.cf_dot], '   không có bóng nào')]
    out.append('Lệnh bỏ lỡ nhìn rộng nhất — mọi nến xác nhận trong giai đoạn học:\n' + rv.table(rows))
    out.append('KẾT LUẬN 1: không cửa chặn nào chặn mất lệnh tốt (lệnh bị chặn thắng 25–34 %, không hơn lệnh đã vào). Bỏ điều kiện delta thuận thì tệ hẳn '
               '(29 %) → giữ. Nới "đóng vượt thân nến setup" cho bóng trap: lệnh thêm 33,6 % nhưng hai nửa lệch nhau (35,6 / 31,1 %), cả sổ kém đi và '
               'mất nến 22:14 người học đã khen → không nới. 46 nghìn nến xác nhận bất kỳ thắng 32,6 %; có setup hay không cũng vậy. KHÔNG ĐỔI.')
    return '\n'.join(out)


# ---------------------------------------------------------------- vòng 2–5: các biến người học nhắc tới
def vong2(B, C):
    A = C['A0']
    return '\n'.join(['VÒNG 2 — Nến xác nhận mạnh hay yếu có khác nhau không? (nhận xét 3, 5, 9, 10: "đóng mạnh, dài, delta lớn, có bóng nổ ở thân nến")',
                      'cf_body / cf_rng = thân / biên độ nến xác nhận chia cho nến trung bình; cf_d = delta / khối lượng; cf_dabs = |delta| so với trung bình 20 nến; '
                      'cf_dot = có bóng phe thắng trong thân; cf_eng = đóng vượt hết các nến của cụm; cf_ctrap = phe mình kẹt bóng ở râu nến xác nhận.',
                      cuts(B, A, [('cf_body', [-inf, .3, .6, 1, 1.5, inf]), ('cf_rng', [-inf, .7, 1, 1.5, 2, inf]), ('cf_d', [-inf, .05, .15, .3, inf]), ('cf_dabs', [-inf, .5, 1, 2, 3, inf]),
                                  ('cf_clv', [-inf, .7, .85, .95, inf]), ('cf_dot', None), ('cf_eng', None), ('cf_ctrap', None), ('v_rel', [-inf, .6, 1, 1.5, 2.5, inf])]),
                      'KẾT LUẬN 2: nến xác nhận to hơn, delta lớn hơn, đóng sát đỉnh hơn hay có bóng nổ trong thân đều KHÔNG thắng nhiều hơn (31–34 % ở mọi mức; '
                      'bóng trong thân 32,6 % so với 31,2 %, nửa đầu còn ngược lại). KHÔNG ĐỔI.'])


def vong3(B, C):
    A = C['A0']; tr = A[A.is_TRAPB]
    ev = A.is_TRAPB | A.is_DIV | A.is_ABS | A.is_EXH
    rows = [rv.line(B, A[np.asarray(m)], nm) for nm, m in (
        ('có bóng trap', A.is_TRAPB), ('không có bóng trap', ~A.is_TRAPB),
        ('phân kỳ CVD', A.is_DIV), ('   phân kỳ + bóng trap', A.is_DIV & A.is_TRAPB), ('   phân kỳ, không bóng trap', A.is_DIV & ~A.is_TRAPB),
        ('hấp thụ', A.is_ABS), ('   hấp thụ + bóng trap', A.is_ABS & A.is_TRAPB), ('kiệt sức', A.is_EXH), ('Ô POC lệch', A.is_POCL),
        ('Fail Break', A.is_FB), ('   Fail Break + bóng trap', A.is_FB & A.is_TRAPB), ('   Fail Break, không bóng trap', A.is_FB & ~A.is_TRAPB),
        ('test lại chuỗi', A.is_STKR), ('   test lại chuỗi + bóng trap', A.is_STKR & A.is_TRAPB), ('   test lại chuỗi, không bóng trap', A.is_STKR & ~A.is_TRAPB),
        ('   test lại chuỗi + (bóng trap | phân kỳ | hấp thụ | kiệt sức)', A.is_STKR & ev), ('   test lại chuỗi trơ trọi', A.is_STKR & ~ev),
        ('bóng trap + setup bản gốc', A.is_TRAPB & A.old), ('bóng trap đứng một mình', A.is_TRAPB & ~A.old),
        ('bóng trap + bóng phe thắng (ở thân nến trap hoặc nến xác nhận)', A.is_TRAPB & ((A.tr_win == 1) | A.cf_dot)), ('bóng trap, không có bóng phe thắng', A.is_TRAPB & ~((A.tr_win == 1) | A.cf_dot)),
        ('không bóng trap nhưng có bóng phe thắng ở nến xác nhận', ~A.is_TRAPB & A.cf_dot), ('không có bóng nào', ~A.is_TRAPB & ~A.cf_dot))]
    return '\n'.join(['VÒNG 3 — Bằng chứng "một phe thất bại": bóng trap, phân kỳ CVD, hấp thụ, kiệt sức — cái nào thật sự phân biệt được? (nhận xét 2, 8 + lời dặn giữa chừng)',
                      rv.table(rows),
                      'Riêng lệnh có bóng trap — tr_wick = râu nến trap / nến trung bình; tr_dot = cỡ bóng (hợp đồng); tr_dotv = bóng / khối lượng nến; tr_win = có bóng phe thắng trong thân nến trap; '
                      'wk_rel = râu chung của cả cụm:',
                      cuts(B, tr, [('tr_wick', [-inf, .2, .4, .6, .9, inf]), ('wk_rel', [-inf, .2, .4, .6, .9, inf]), ('tr_dot', [-inf, 30, 50, 80, 130, inf]), ('tr_dotv', [-inf, .1, .2, .3, inf]), ('tr_win', None)]),
                      'KẾT LUẬN 3: (a) bóng trap có ích thật nhưng nhỏ: 32,9 % so với 30,6 %, đều ở hai nửa. (b) Phân kỳ, hấp thụ, kiệt sức, Fail Break KHÔNG có bóng trap thắng '
                      '29,4 / 26,9 / 27,5 / 28,8 % — thấp hơn cả nến xác nhận bất kỳ (32,6 %), tức đứng một mình chúng không cho thấy phe nào thất bại. (c) Phân kỳ + bóng trap 41 % '
                      '(247 tín hiệu, hai nửa 41,0 / 41,6 %) là ô duy nhất nổi hẳn lên — nhưng họ luật "bóng trap + phân kỳ" trước đây đã rớt từ 40 % xuống 31 % ở giai đoạn 2. '
                      '(d) Râu trap dài hơn KHÔNG tốt hơn (râu ≥ 0,9 nến trung bình: 28,7 %), bóng thật to (≥ 130) cũng tệ hơn (27,3 %). '
                      'ĐỔI: bỏ hẳn Hấp thụ và Ô POC lệch; phân kỳ / Fail Break / kiệt sức chỉ còn là lý do đi kèm một lệnh đã có bóng trap hoặc test lại chuỗi.'])


def vong4(B, C):
    A, U = C['A0'], C['U']
    sp = [('pre10', [-inf, -2, -1, 0, 1, 2, 3.5, inf]), ('pos30', [-inf, .15, .3, .5, .7, .85, inf]), ('since', [-inf, 0, 2, 5, 15, 40, 120, inf]), ('swgap15', [-inf, 0, .5, 1.5, 3, inf]),
          ('ret15_rel', [-inf, -3, -1.5, 0, 1.5, 3, inf]), ('ret60_rel', [-inf, -5, -2, 0, 2, 5, inf]), ('tr_15', None), ('tr_60', None), ('tr_240', None)]
    return '\n'.join(['VÒNG 4 — Xu hướng, nhịp hồi, "đà cuối con sóng" (nhận xét 6, 7)',
                      'pre10 = 10 nến trước cụm giá đã chạy NGƯỢC lệnh bao nhiêu nến trung bình (âm = đã chạy thuận lệnh); pos30 = giá đóng nến xác nhận nằm đâu trong biên 30 nến, '
                      'nhìn theo hướng lệnh (1 = đã ở sát đầu thuận lệnh); since = số nến liền trước không vượt cực trị của cụm; swgap15 = đỉnh/đáy 15 nến nằm sau stop-loss bao xa; '
                      'ret15_rel / ret60_rel = giá đã chạy thuận lệnh trong 15 / 60 nến; tr_15 / tr_60 / tr_240 = thuận (+1) hay ngược (−1) xu hướng cấu trúc M15 / H1 / H4.',
                      'Lệnh của bản 2 (chấm độc lập):', cuts(B, A, sp),
                      'Đối chiếu trên MỌI nến xác nhận (46 nghìn):', cuts(B, U, sp[:6]),
                      'KẾT LUẬN 4: thuận hay ngược xu hướng M15 / H1 / H4 không khác (31–32 %). Trong lệnh của bản 2, vào khi giá vừa chạy mạnh THUẬN lệnh thắng 35,9 % còn đánh ngược '
                      'một nhịp chạy mạnh chỉ 28–29 % — tức "đu theo" không tệ hơn "chờ hồi", ngược với nhận xét 6. Nhưng trên toàn bộ nến xác nhận thì chênh lệch này gần như biến mất '
                      '(32–34 %), nên chưa đủ tin để thành luật. KHÔNG ĐỔI.'])


def vong5(B, C):
    A = C['A0'].copy()
    A['cvd_gia'] = np.where(A.d15 > 0, 1, -1) * 2 + np.where(A.ret15 > 0, 1, -1)
    return '\n'.join(['VÒNG 5 — CVD đi đồng thuận với giá; bằng chứng ngược phía ngay trước lệnh (nhận xét 3, 7)',
                      'd15 / d5 = delta gộp 15 / 5 nến chia khối lượng, dấu + là thuận lệnh; opp_trap = số nến trong 6 nến gần nhất có bóng phe MÌNH bị kẹt (ngược lệnh); '
                      'imb_ag = số hàng mất cân bằng ngược lệnh trong nến xác nhận; cvd_gia: 3 = CVD và giá 15 nến cùng thuận lệnh, −3 = cùng ngược, 1 = CVD thuận mà giá ngược, −1 = CVD ngược mà giá thuận.',
                      cuts(B, A, [('d15', [-inf, -.06, -.02, .02, .06, inf]), ('d5', [-inf, -.08, -.02, .04, .12, inf]), ('cvd_gia', None), ('opp_trap', None), ('imb_ag', [-inf, 0, 1, 2, inf])]),
                      'KẾT LUẬN 5: CVD đồng thuận hay phân kỳ với giá trong 15 nến không tách được lệnh thắng thua (30,7–32,3 %); có trap ngược phía gần đó cũng không làm lệnh tệ đi. KHÔNG ĐỔI.'])


# ---------------------------------------------------------------- vòng 6: stop-loss
def vong6(B, C):
    S0 = C['S0']; P = B.P; ar = P['ar20']
    j, sd = S0.i_sig.values, S0.side.values
    rows = [rv.line(B, C['T0'], 'bản 2: qua râu xa nhất của cụm + 1 điểm')]
    rows.append(rv.line(B, rv.score(B, S0.assign(sl=np.where(sd > 0, P['l'][j] - trap.BUF, P['h'][j] + trap.BUF))), 'chỉ qua râu nến xác nhận (hẹp hơn)'))
    for nm, add in (('đệm 0,25 điểm', -0.75), ('đệm 2 điểm', 1.0), ('đệm 3 điểm', 2.0), ('đệm 5 điểm', 4.0), ('đệm 1 điểm + 0,5 nến trung bình', 0.5 * ar[j]), ('đệm 1 điểm + 1 nến trung bình', ar[j])):
        rows.append(rv.line(B, rv.score(B, S0.assign(sl=S0.sl.values - sd * add)), 'qua râu cụm, ' + nm))
    g = S0.swgap15.values
    for lim in (0.5, 1.0):
        m = (g > 0) & (g <= lim)
        far = np.where(m, S0.sl.values - sd * g * ar[j], S0.sl.values)
        rows.append(rv.line(B, rv.score(B, S0.assign(sl=far)), f'dời qua đỉnh/đáy 15 nến khi nó nằm sau stop-loss ≤ {lim:g} nến trung bình — cả sổ'))
        rows.append(rv.line(B, rv.score(B, S0[m], one=False), f'      riêng {int(m.sum())} lệnh đó, stop-loss cũ'))
        rows.append(rv.line(B, rv.score(B, S0[m].assign(sl=far[m]), one=False), f'      riêng {int(m.sum())} lệnh đó, stop-loss mới'))
    return '\n'.join(['VÒNG 6 — Stop-loss đặt đâu? (nhận xét 1, 4, 5, 11: "SL quá ngắn, phải qua râu nến trap / qua nhịp hồi test")', rv.table(rows),
                      'Theo độ rộng stop-loss (s0_rel = khoảng stop-loss / nến trung bình), chấm độc lập:', cuts(B, C['A0'], [('s0_rel', [-inf, .8, 1.2, 1.6, 2, 2.5, inf])]),
                      'KẾT LUẬN 6: stop-loss chỉ qua nến xác nhận tệ hơn hẳn (R −0,10 so với −0,04) → luật "qua râu xa nhất của cả cụm" của người học là đúng, GIỮ. '
                      'Nới đệm rộng thêm hay dời qua đỉnh/đáy 15 nến chỉ nhích R trong vùng nhiễu (đệm 3 điểm tốt cho cả sổ nhưng lại làm ô "phân kỳ + bóng trap" kém đi). KHÔNG ĐỔI.'])


# ---------------------------------------------------------------- vòng 7: test lại chuỗi
def vong7(B, C):
    A = C['A0']; P = B.P
    K = A[A.kind == KI['STKR']].copy()
    t, g = K.k_STKR.values, K.side.values
    K['delay'] = K.k_STKR - K.i_ref
    K['deep'] = np.where(g > 0, K.zhi.values - P['l'][t], P['h'][t] - K.zlo.values) / np.maximum(K.zhi.values - K.zlo.values, 0.25)
    K['t_gap'] = K.i_sig - K.k_STKR
    return '\n'.join(['VÒNG 7 — Test lại chuỗi mất cân bằng (nhận xét 3, 4, 6, 11)',
                      'delay = nến test cách nến tạo vùng mấy nến; deep = nến test ăn vào vùng bao sâu (1 = râu chạm mép xa, > 1 = râu xuyên qua vùng); t_gap = nến xác nhận cách nến test mấy nến.',
                      f'{len(K)} tín hiệu test lại chuỗi (đứng tên), thắng {(K.res_p.values == 1).mean():.1%}',
                      cuts(B, K, [('tf', None), ('delay', [-inf, 1, 2, 4, 8, 20, inf]), ('t_gap', None), ('deep', [-inf, .34, .67, 1, 1.5, inf]), ('pre10', [-inf, -2, -1, 0, 1, 2, inf]),
                                  ('pos30', [-inf, .3, .5, .7, .85, inf]), ('is_TRAPB', None), ('cf_dot', None)], min_n=25),
                      'KẾT LUẬN 7: nến test ăn nông (≤ 1/3 vùng) thắng 34,9 %, ăn sâu từ 2/3 vùng trở lên chỉ khoảng 30 %, đều ở hai nửa. Nhưng hai lệnh test lại chuỗi người học khen '
                      '(17:31 và 22:43 ngày 18/06) đều là nến test có râu xuyên vùng (deep 1,04 và 2,48) — thêm luật này sẽ loại đúng hai lệnh đó. Không thấy dấu hiệu "fomo cuối sóng": '
                      'vào khi giá đã ở sát đầu thuận lệnh (pos30 ≥ 0,85) thắng 34,6 %. KHÔNG ĐỔI.'])


# ---------------------------------------------------------------- vòng 8: thời điểm vào lệnh
def vong8(B, C):
    S0, A = C['S0'], C['A0']; D, P = B.D, B.P
    o, h, l, c, ar = P['o'], P['h'], P['l'], P['c'], P['ar20']
    tbm = (P['tb'] > 0) | (P['gb'] > 0); tsm = (P['ts'] > 0) | (P['gs'] > 0)
    ix = np.flatnonzero(B.m)[:-2]
    G = []
    for g2, tr, win in ((-1, tbm, P['bs'] > 0), (1, tsm, P['bb'] > 0)):
        k = np.array([i for i in ix if tr[i] and trap._conf(o, h, l, c, P['dl'], i, g2, v2.CLV)])
        G.append(pd.DataFrame(dict(i_sig=k, side=g2, sl=np.where(g2 > 0, l[k] - trap.BUF, h[k] + trap.BUF), win=win[k])))
    G = pd.concat(G, ignore_index=True).sort_values('i_sig', kind='stable').reset_index(drop=True)
    G = G[G.side * (c[G.i_sig.values] - G.sl) / ar[G.i_sig.values] <= v2.S_MAX]
    rows = [rv.line(B, A, 'bản 2: market ở giá mở nến kế nến xác nhận (chấm độc lập)'),
            rv.line(B, rv.score(B, G, one=False), 'vào ngay ở nến trap khi chính nó đóng mạnh ngược phía bị trap'),
            rv.line(B, rv.score(B, G[G.win], one=False), '      + có bóng phe thắng trong thân nến trap (nhận xét 9)')]
    j, sd = S0.i_sig.values, S0.side.values
    for frac, nm in ((0.33, 'lùi 1/3'), (0.5, 'lùi 1/2'), (0.67, 'lùi 2/3')):
        px = np.where(sd > 0, c[j] - frac * (c[j] - l[j]), c[j] + frac * (h[j] - c[j]))
        s = sd * (px - S0.sl.values); ok = s >= 2
        T = sim.run2(D, j[ok], sd[ok], s[ok], rr=v2.RR, entry_px=px[ok], wait=3, max_bars=v2.MAX_BARS, cost=trap.COST)
        fill = (T.res_p > 0).mean()
        rows.append(rv.line(B, T[T.res_p > 0].reset_index(drop=True), f'buy limit / sell limit {nm} biên độ nến xác nhận, chờ 3 nến — khớp {fill:.0%}'))
        if frac == 0.5:
            nf = keyset(T[T.res_p == 0])
            rows.append(rv.line(B, A[isin(A, nf)], '      lệnh mà limit 1/2 KHÔNG khớp (giá chạy luôn) — nếu vào market'))
            rows.append(rv.line(B, A[~isin(A, nf)], '      lệnh mà limit 1/2 có khớp (giá hồi về) — nếu vào market'))
    return '\n'.join(['VÒNG 8 — Vào ở nến nào, vào bằng market hay chờ giá hồi? (nhận xét 9, 10)', rv.table(rows),
                      'Nến xác nhận cách nến trap mấy nến (tr_gap; −1 = lệnh không có bóng trap):', cuts(B, A, [('tr_gap', None)]),
                      'KẾT LUẬN 8: vào ngay ở nến trap không hơn chờ nến xác nhận (33,5 %). Đặt limit chờ giá hồi về giữa nến xác nhận thì tệ hơn (30 %): lệnh nào giá hồi về '
                      'được tới đó là lệnh xấu (22 %), lệnh tốt là lệnh chạy luôn không hồi (50 %) — nên luật "chờ nến xác nhận rồi vào market" của người học là hợp lý, GIỮ. KHÔNG ĐỔI.'])


# ---------------------------------------------------------------- vòng 9: quản lý vị thế
def vong9(B, C):
    S0, T, A = C['S0'], C['T0'], C['A0']; D = B.D; o = B.P['o']
    si, ss = S0.i_sig.values, S0.side.values
    first = np.full(len(T), -1)
    for q, (f, x, g) in enumerate(zip(T.i_fill.values, T.i_exit_p.values, T.side.values)):
        a, b = np.searchsorted(si, f, 'left'), np.searchsorted(si, x, 'left')
        k = np.flatnonzero(ss[a:b] == -g)
        if len(k):
            first[q] = si[a + k[0]]
    has = first >= 0; Rh = T.R_p.values; alt = Rh.copy()
    alt[has] = (T.side.values[has] * (o[first[has] + 1] - T.fill.values[has]) - trap.COST) / T.s.values[has]
    h1 = D.sess[T.i_sig.values] <= B.mid; w = T.res_p.values == 1
    out = ['VÒNG 9 — Quản lý vị thế: tín hiệu ngược khi đang giữ lệnh, vào lại sau khi thua, chuỗi thua',
           f'{has.sum()} / {len(T)} lệnh có tín hiệu ngược phía xuất hiện khi đang giữ; nếu giữ tới cùng các lệnh đó thắng {w[has].mean():.1%} (lệnh còn lại {w[~has].mean():.1%}).',
           f'R mỗi lệnh cả sổ: giữ tới stop-loss / đích {Rh.mean():+.3f} (hai nửa {Rh[h1].mean():+.3f} / {Rh[~h1].mean():+.3f}); thoát ngay khi có tín hiệu ngược {alt.mean():+.3f} '
           f'(hai nửa {alt[h1].mean():+.3f} / {alt[~h1].mean():+.3f}).']
    rows = []
    ai, asd = A.i_sig.values, A.side.values
    cf = np.zeros(len(A), bool)
    for q in range(len(A)):
        a, b = np.searchsorted(si, ai[q] - 5, 'left'), np.searchsorted(si, ai[q], 'right')
        cf[q] = (ss[a:b] == -asd[q]).any()
    rows += [rv.line(B, A[cf], 'lúc vào có tín hiệu ngược phía trong 5 nến trước (chấm độc lập)'), rv.line(B, A[~cf], 'không có tín hiệu ngược trong 5 nến trước')]
    res, sd, ex, ig = T.res_p.values, T.side.values, T.i_exit_p.values, T.i_sig.values; ses = D.sess[ig]
    ls, lo, ws = (np.zeros(len(T), bool) for _ in range(3)); streak = np.zeros(len(T), int)
    st = 0
    for q in range(len(T)):
        if q == 0 or ses[q] != ses[q - 1]:
            st = 0
        streak[q] = st
        if q > 0 and ses[q] == ses[q - 1] and ig[q] - ex[q - 1] <= 10:
            if res[q - 1] == 2:
                ls[q] = sd[q] == sd[q - 1]; lo[q] = sd[q] != sd[q - 1]
            elif res[q - 1] == 1:
                ws[q] = sd[q] == sd[q - 1]
        st = st + 1 if res[q] == 2 else 0
    rows += [rv.line(B, T[m], nm) for nm, m in (('ngay sau một lệnh thua (≤ 10 nến), vào lại cùng phía', ls), ('ngay sau một lệnh thua, đảo ngược phía', lo),
                                               ('ngay sau một lệnh thắng, vào tiếp cùng phía', ws), ('trong phiên đang thua liền 0–1 lệnh', streak <= 1),
                                               ('đang thua liền 2 lệnh', streak == 2), ('đang thua liền ≥ 3 lệnh', streak >= 3))]
    out += [rv.table(rows), 'KẾT LUẬN 9: thoát lệnh khi có tín hiệu ngược làm kết quả kém đi (−0,063 so với −0,042) → giữ lệnh tới stop-loss / đích. Vào lại sau khi thua, '
                            'đảo chiều, hay đang trong chuỗi thua đều không khác mức chung. KHÔNG ĐỔI.']
    return '\n'.join(out)


# ---------------------------------------------------------------- vòng 10: tổng hợp
def vong10(B, C):
    A = C['A0']; D = B.D
    rows = [rv.line(B, C['T0'], 'bản 2 (trước review): mọi setup', mo=True)]
    E3 = rv.cands(B, drop=v2.DROP); S3 = rv.sig(B, E3, feats=False, ban=3)
    S2b = rv.sig(B, E3, feats=False)
    rows.append(rv.line(B, rv.score(B, S2b), 'chỉ bỏ Hấp thụ + Ô POC lệch', mo=True))
    rows.append(rv.line(B, rv.score(B, S3), 'BẢN 3: thêm luật "rõ ràng" (phân kỳ / Fail Break / kiệt sức phải đi kèm bóng trap hoặc test lại chuỗi)', mo=True))
    for g, nm in (('A', 'HẠNG A: bóng trap + lý do đi kèm (sổ riêng)'), ('B', 'HẠNG B: bóng trap đứng một mình / test lại chuỗi không bóng (sổ riêng)')):
        rows.append(rv.line(B, rv.score(B, S3[S3.grade.values == g]), nm, mo=True))
    for nm, m in (('   A: phân kỳ + bóng trap', S3.is_TRAPB & S3.is_DIV), ('   A: Fail Break + bóng trap', S3.is_TRAPB & S3.is_FB), ('   A: test lại chuỗi + bóng trap', S3.is_TRAPB & S3.is_STKR),
                  ('   B: bóng trap đứng một mình', S3.is_TRAPB & ~S3.old), ('   B: test lại chuỗi, không bóng trap', S3.is_STKR & ~S3.is_TRAPB)):
        rows.append(rv.line(B, rv.score(B, S3[np.asarray(m)]), nm, mo=True))
    S0 = C['S0']
    rows.append(rv.line(B, rv.score(B, S0[(~S0.is_TRAPB & ~S0.is_STKR).values]), 'ĐÃ BỎ: setup không có bóng trap, không phải test lại chuỗi (sổ riêng)', mo=True))
    out = ['VÒNG 10 — Tổng hợp: bản 3 và kiểm tra "trần"', rv.table(rows)]
    # trần: mô hình học nửa này, chọn lệnh ở nửa kia
    try:
        from sklearn.ensemble import HistGradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        from sklearn.impute import SimpleImputer
        cols = [k for k in A.columns if k not in SKIP and not k.startswith('k_') and A[k].dtype != object]
        X = A[cols].astype(float).values; y = (A.res_p.values == 1).astype(int); R = A.R_p.values; h1 = D.sess[A.i_sig.values] <= B.mid
        out.append(f'Kiểm tra trần: cho mô hình máy học xem {len(cols)} biến bối cảnh của {len(A)} tín hiệu bản 2, học ở một nửa rồi chọn lệnh ở nửa kia:')
        for nm, mk in (('cây tăng cường', lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=60, random_state=0)),
                       ('hồi quy logistic', lambda: make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=0.05, max_iter=2000)))):
            for tr, te, lab in ((h1, ~h1, 'học nửa đầu → chấm nửa sau'), (~h1, h1, 'học nửa sau → chấm nửa đầu')):
                p = mk().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]; q = np.quantile(p, 0.7)
                out.append(f'   {nm}, {lab}: mọi lệnh {y[te].mean():.1%} · 30 % lệnh được chấm "đẹp nhất" {y[te][p >= q].mean():.1%} (R {R[te][p >= q].mean():+.3f}, {(p >= q).sum()} lệnh)')
    except ImportError:
        out.append('(không có scikit-learn — bỏ qua kiểm tra trần)')
    cols = [k for k in A.columns if k not in SKIP and not k.startswith('k_') and A[k].dtype != object]
    out.append('Quét mọi biến: chênh lệch tỉ lệ thắng giữa 1/4 cao nhất và 1/4 thấp nhất, ở từng nửa (20 biến đứng đầu; nho_nhat = chênh lệch nhỏ hơn trong hai nửa):')
    out.append(rv.spread(B, A, cols).head(20).round(3).to_string(index=False))
    out.append('KẾT LUẬN 10: không biến bối cảnh nào (đơn lẻ hay gộp bằng mô hình) nâng được nhóm lệnh "đẹp nhất" lên quá 32–35 % ở nửa chưa thấy — đúng bằng mức hoà vốn 34,6 %. '
               'Bản 3 = bản 2 bỏ các lệnh không rõ ràng; tổng thể vẫn quanh 32,5 % (chưa có lợi thế). Chỉ hạng A dương ở giai đoạn học.')
    return '\n'.join(out)


def main():
    B = rv.base(); D, P = B.D, B.P
    E0 = rv.cands(B); S0 = rv.sig(B, E0)
    C = dict(E0=E0, S0=S0, T0=rv.score(B, S0), A0=rv.score(B, S0, one=False))
    # mọi nến xác nhận (để tìm lệnh bỏ lỡ): stop-loss qua râu 2 nến, cùng hai phép lọc chung
    o, h, l, c = P['o'], P['h'], P['l'], P['c']; ix = np.flatnonzero(B.m)[1:-2]
    U = []
    for sd in (1, -1):
        j = np.array([i for i in ix if trap._conf(o, h, l, c, P['dl'], i, sd, v2.CLV) and D.sess[i - 1] == D.sess[i]])
        U.append(pd.DataFrame(dict(i_sig=j, side=sd, i_k0=j - 1, sl=(np.minimum(l[j], l[j - 1]) - trap.BUF) if sd > 0 else (np.maximum(h[j], h[j - 1]) + trap.BUF))))
    U = pd.concat(U, ignore_index=True).sort_values('i_sig', kind='stable').reset_index(drop=True)
    X = rv.ctx(B, U); U = pd.concat([U, X[[k for k in X.columns if k not in U.columns]]], axis=1)
    m = (U.mod_ny.values + 1) % 1440
    U = U[(U.s0_rel <= v2.S_MAX) & ~((m >= v2.OPEN_NY) & (m < v2.OPEN_NY + v2.OPEN_SKIP))].reset_index(drop=True)
    U['in_v2'] = isin(U, keyset(S0))
    C['U'] = rv.score(B, U, one=False)
    head = (f'10 VÒNG REVIEW BẢN 2 — NQ, CHỈ giai đoạn học: {B.days} phiên, {D.s_date[np.unique(D.sess[B.m])[0]]} → {D.s_date[np.unique(D.sess[B.m])[-1]]}. '
            f'R:R 1:{v2.RR:g}, phí {trap.COST} điểm. Cột: n, lệnh/ngày, stop-loss trung vị (điểm), thắng kịch bản xấu (wr_lo) .. tốt (wr_hi), mức thắng cần để hoà vốn, '
            f'R mỗi lệnh, hai nửa giai đoạn học ("số lệnh: thắng R"), khoảng tin cậy 90 % của R, tài khoản 10.000 $ sau 1 tháng với 25 $ mỗi lệnh.')
    txt = '\n\n'.join([head] + [f(B, C) for f in (vong1, vong2, vong3, vong4, vong5, vong6, vong7, vong8, vong9, vong10)])
    print(txt)
    open(os.path.join(HERE, 'out', 'review_10_vong.txt'), 'w', encoding='utf-8').write(txt + '\n')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
