# -*- coding: utf-8 -*-
"""Vòng 21 — đo TÍN HIỆU bản 6 (v6.py), chưa lọc bối cảnh. CHỈ giai đoạn học. SPEC-BAN6.md mục 5 (các mục con 0, 1, 4 phần tín hiệu, 5).
    python r21_tin_hieu.py            # ghi out/ban6_tin_hieu.txt
Mỗi tín hiệu một lệnh. Các lưới tham số chỉ để xem, KHÔNG dùng để chọn theo tỉ lệ thắng; bảng tái hiện ca kiểm chỉ ghi đúng / sai.

Đây là số đo VÒNG 1: tham số phân kỳ cũ (V1: K_MICRO = 1,5, trung vị 100 nến) và nf chưa đếm bằng chứng đi kèm. Bản đã chốt đo ở r22_ban6.py."""
import calendar, itertools, os, sys, types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import trap, v2, v5, v6, rv
from trap import data
from r19_ban5 import L, ny_min
pd.set_option('display.width', 340); pd.set_option('display.max_rows', 400); pd.set_option('display.max_colwidth', 110)
HERE = os.path.dirname(os.path.abspath(__file__))
T0 = calendar.timegm((2026, 6, 18, 0, 0, 0)) - 7 * 3600          # 00:00 ngày 18/06 giờ VN
SES = (('phiên Á (18:00–03:00 New York)', 1080, 180), ('phiên Âu (03:00–09:30)', 180, 570), ('phiên Mỹ (09:30–17:00)', 570, 1020))
V1 = dict(k_micro=1.5, mbr_n=100)          # tham số phân kỳ của vòng 1
QS = (.1, .25, .5, .75, .9)


def base():
    D = data.load('NQ'); P = v6.prep(D)
    m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    return types.SimpleNamespace(D=D, P=P, m=m, days=len(ses), mid=np.median(ses), frames={})


def at(D, hm):
    """'24:00' trở đi = ngày 19/06."""
    t = T0 + int(hm[:2]) * 3600 + int(hm[3:]) * 60
    j = int(np.searchsorted(D.t, t)); assert D.t[j] == t
    return j


def gio(D, i):
    return pd.to_datetime(D.t[i] + 7 * 3600, unit='s').strftime('%H:%M') if i >= 0 else '—'


def keys(S):
    return set(zip(S.i_sig.values.tolist(), S.side.values.tolist()))


def quant(T, nm):
    q = np.quantile(T.s.values, QS)
    return dict(nhom=nm, n=len(T), **{f'{int(a * 100)} %': round(b, 2) for a, b in zip(QS, q)})


# ---------------------------------------------------------------- ca kiểm 3.5
ORD = (('1: sell 21:49', '21:49', -1), ('3: sell 14:33', '14:33', -1), ('5: buy 05:44', '29:44', 1), ('53: buy 02:35', '26:35', 1), ('57: sell 03:33', '27:33', -1),
       ('68: sell 06:51', '30:51', -1), ('trap 21:26 sell', '21:26', -1), ('trap 22:14 sell', '22:14', -1), ('hai đáy → buy 20:59', '20:59', 1))


def ca_kiem(B, C0, st, div, **kw):
    """Một dòng của bảng tái hiện: st = v6.div_state(...), C0 = ứng viên các loại khác (đã giới hạn ngày 18–19/06), div = ứng viên phân kỳ;
    kw → signals6."""
    D, P = B.D, B.P
    E, R, T, _ = st
    a = {h: at(D, h) for h in ('26:22', '26:23', '26:26', '26:27', '26:29', '20:44', '20:58')}
    w = np.arange(at(D, '20:58'), at(D, '26:40'))
    r = {}

    def cap(u, es, ps, typ=None):
        q = [j for j in w if E[j, u] in es and T[j, u] > 0]
        return any(R[j, u] in ps and typ in (None, T[j, u]) for j in q), any(R[j, u] not in ps for j in q)
    for nm, es in (('2a: 02:22–02:26 không phân kỳ', ('26:26', '26:27')), ('2b: 02:22–02:29 không phân kỳ', ('26:29',))):
        hit, oth = cap(1, [a[e] for e in es], (a['26:22'], a['26:23']))
        r[nm] = 'SAI' if hit else 'đúng*' if oth else 'đúng'
    r['4: 20:44–20:58 kiểu hai'] = 'đúng' if cap(0, (a['20:58'],), (a['20:44'],), 2)[0] else 'SAI'
    for nm, h, u in (('pk 21:49', '21:49', 1), ('pk 05:44', '29:44', 0), ('pk #53', '26:35', 0), ('pk #57', '27:33', 1), ('pk #68', '30:51', 1)):
        j = at(D, h); r[nm] = f'kiểu {T[j, u]}/{gio(D, R[j, u])}' if T[j, u] else '-'
    S = keys(v6.signals6(D, P, B.day, pd.concat([C0, div], ignore_index=True), **kw))
    r['1: sell 21:49 có'] = 'đúng' if (at(D, '21:49'), -1) in S else 'SAI'
    r['3: sell 14:33 không còn'] = 'SAI' if (at(D, '14:33'), -1) in S else 'đúng'
    for nm, h, s in ORD[2:]:
        r[nm] = 'có' if (at(D, h), s) in S else 'không'
    return r


def cua(B, hm, sd):
    """Số của từng cửa tại một nến xác nhận."""
    D, P = B.D, B.P
    j, u = at(D, hm), 0 if sd > 0 else 1
    o, h, l, c = (P[k][j] for k in 'ohlc')
    E, R, T, V = B.st
    e, r = E[j, u], R[j, u]
    x = P['h'] if sd < 0 else P['l']
    g = -sd
    s = (f'thân {"thuận" if sd * (c - o) > 0 else "KHÔNG thuận"}, delta {P["dl"][j]:+.0f}, '
         f'râu phía đóng cửa {(h - c if sd > 0 else c - l) / max(h - l, 1e-9):.0%}, bóng phe thắng chạm thân {"có" if P["wb" if sd > 0 else "ws"][j] else "KHÔNG"}')
    if e >= 0 and r >= 0:
        s += (f' | {"đỉnh" if sd < 0 else "đáy"} hiện tại {gio(D, e)} so với {gio(D, r)}: giá {"vượt" if g * (x[e] - x[r]) > 0 else "không vượt"} ({x[e] - x[r]:+.2f} điểm; D2 · mbr = '
              f'{v6.D2 * P["mbr"][j]:.1f}), CVD {V[j, u, 0]:.0f} so với {V[j, u, 1]:.0f} (M_DIV · madl = {v6.M_DIV * P["madl"][j]:.0f}), '
              f'nến {j - e} sau {"đỉnh" if sd < 0 else "đáy"} → {"kiểu %d" % T[j, u] if T[j, u] else "không phân kỳ"}')
    # ứng viên và cửa lọc cuối
    C = B.C[(B.C.i_sig == j) & (B.C.side == sd)]
    if len(C):
        q = v6.merge(C).iloc[0]; s0 = sd * (c - q.sl)
        s += f' | ứng viên: {v6._ten(q)}; stop-loss cách {s0:g} điểm, nf = {q.nf}, 3 × ar20 = {3 * P["ar20"][j]:.1f}'
        s += '; THÀNH LỆNH' if (j, sd) in B.K6 else '; BỊ LOẠI' + (' vì trên 40 điểm mà chỉ một bằng chứng thất bại' if s0 > 40 and q.nf < 2 else '')
    else:
        s += ' | không có ứng viên nào'
    return s


def them_bang_chung(B, C, base):
    """Chỉ để đo: lệnh có bóng trap được đếm thêm phân kỳ / kiệt sức / hấp thụ dù nến xác nhận KHÔNG có bóng (bằng chứng đi kèm, không tự ra lệnh)."""
    t = C[C.kind == v6.iK('TRAPB')]
    ok = [np.zeros(B.D.n, bool), np.zeros(B.D.n, bool)]               # coi nến xác nhận của nến trap là nến xác nhận của các bằng chứng kia
    for u, s in enumerate((1, -1)):
        ok[u][t.i_sig.values[t.side.values == s]] = True
    X = pd.concat([v6.div_c(B.P, ok, **V1), v6.exh_c(B.P, base['exh'], ok), v6.abs_c(B.P, ok)])
    return pd.concat([C, X], ignore_index=True).drop_duplicates(['kind', 'side', 'tf', 'i_ev', 'i_sig'], ignore_index=True)


def main():
    v6.luat_cu()
    B = base(); D, P, m = B.D, B.P, B.m
    B6 = v6.base6(D, P, B.frames)
    out = [f'TÍN HIỆU BẢN 6, CHƯA LỌC BỐI CẢNH. Giai đoạn học: {B.days} phiên. R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh. wr_lo = tỉ lệ thắng kịch bản xấu; '
           'hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí;\nR_90 = khoảng 90 %; thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.']
    add = lambda rows, T, nm: rows.append(L(B, T, nm))
    sc = lambda S: v6.trades6(D, S, gio=False)

    # ------------------------------------------------ 5.0
    S5 = v5.signals(D, P, m); T5 = v5.trades(D, S5)
    B.C = v6.cands(D, P, B6, **V1)
    S6 = v6.signals6(D, P, m, B.C, di_kem=False); T6 = sc(S6)
    B.K6, k5 = keys(S6), keys(S5)
    tb5, tb6 = v5.has(T5, 'TRAPB'), T6.is_trap.values
    rows = []
    add(rows, T5, 'BẢN 5'); add(rows, T6, 'TÍN HIỆU BẢN 6 (chưa lọc bối cảnh)')
    add(rows, T5[tb5], 'bản 5: có bóng trap'); add(rows, T6[tb6], 'bản 6: có bóng trap')
    add(rows, T5[~tb5], 'bản 5: không bóng trap'); add(rows, T6[~tb6], 'bản 6: không bóng trap')
    i5 = np.array([k in B.K6 for k in zip(T5.i_sig, T5.side)]); i6 = np.array([k in k5 for k in zip(T6.i_sig, T6.side)])
    add(rows, T5[i5], 'lệnh bản 5 còn trong bản 6 (chấm theo bản 5)'); add(rows, T5[~i5], 'lệnh bản 5 bị bỏ'); add(rows, T6[~i6], 'lệnh chỉ có ở bản 6')
    out += [f'\n5.0. BẢN 5 → TÍN HIỆU BẢN 6 ({len(S6)} tín hiệu, {len(T6)} lệnh chấm được)', rv.table(rows)]

    # ------------------------------------------------ đối chứng
    rows, f = [], lambda S: S[(S.s0 > 0) & (S.s0 <= v6.S_MAX * S.ar20) & (S.s0 <= v5.S_CAP)]
    for nm, kw in (('nến đạt cf6 bất kỳ', {}), ('nến đạt cf6 bất kỳ, bỏ cửa bóng', dict(dot=False))):
        q = []
        for s, ok in zip((1, -1), v6.cf6(P, **kw)):
            j = np.flatnonzero(ok & m); j = j[(j > 0) & (P['sess'][j - 1] == P['sess'][j])]
            sl = np.minimum(P['l'][j], P['l'][j - 1]) - 1 if s > 0 else np.maximum(P['h'][j], P['h'][j - 1]) + 1
            q.append(pd.DataFrame(dict(i_sig=j, side=s, sl=sl, s0=s * (P['c'][j] - sl), ar20=P['ar20'][j])))
        q = pd.concat(q)
        add(rows, trap.score(D, f(q), one=False), 'đối chứng: ' + nm + ', stop-loss qua râu 2 nến (cùng phép lọc ≤ 3 × ar20 và ≤ 40 điểm)')
        if not kw:
            add(rows, trap.score(D, f(q)[[k not in B.K6 for k in zip(f(q).i_sig, f(q).side)]], one=False), '    trong đó: không phải lệnh bản 6')
    out += ['Mức nền:', rv.table(rows)]

    # ------------------------------------------------ 5.1
    KD = (('is_trap', 'bóng trap'), ('is_div1', 'phân kỳ kiểu một (giá phá, CVD không phá)'), ('is_div2', 'phân kỳ kiểu hai (lực mạnh hơn, giá không qua)'),
          ('is_exh', 'kiệt sức'), ('is_abs', 'hấp thụ'), ('is_stk', 'test lại chuỗi'))
    nk = sum(T6[k].values.astype(int) for k, _ in KD)
    rows = []
    for k, t in KD:
        add(rows, T6[T6[k].values], 'có ' + t)
    out += ['\n5.1a. THEO LOẠI BẰNG CHỨNG — ĐẾM TRÙNG (lệnh nhiều bằng chứng có mặt ở nhiều dòng)', rv.table(rows)]
    rows = []
    for k, t in KD:
        add(rows, T6[T6[k].values & (nk == 1)], 'chỉ ' + t)
    add(rows, T6[nk >= 2], 'từ hai loại bằng chứng trở lên')
    add(rows, T6[T6.nf.values >= 2], '    từ hai bằng chứng THẤT BẠI (nf ≥ 2)')
    add(rows, T6[tb6 & T6.is_abs.values], '    bóng trap + hấp thụ'); add(rows, T6[tb6 & (T6.d_type.values > 0)], '    bóng trap + phân kỳ')
    add(rows, T6[~tb6 & (nk >= 2)], '    không bóng trap')
    out += ['\n5.1b. THEO LOẠI BẰNG CHỨNG — KHÔNG TRÙNG (sáu dòng "chỉ" + dòng "từ hai loại" cộng lại đủ mọi lệnh)', rv.table(rows)]
    rows, h5 = [], lambda k: v5.has(T5, k)
    j5 = T5.i_sig.values; dot5 = np.where(T5.side.values > 0, P['wb'][j5], P['ws'][j5])
    d6 = T6.d_type.values > 0
    add(rows, T5[~tb5], 'bản 5, không bóng trap'); add(rows, T5[~tb5 & dot5], '    trong đó nến xác nhận có bóng chạm thân'); add(rows, T6[~tb6], 'bản 6, không bóng trap')
    add(rows, T5[~tb5 & h5('DIV')], 'bản 5: phân kỳ (M1–M15)'); add(rows, T6[~tb6 & d6], 'bản 6: phân kỳ (đỉnh đáy nhỏ, hai kiểu)')
    add(rows, T5[~tb5 & h5('EXH')], 'bản 5: kiệt sức'); add(rows, T6[~tb6 & T6.is_exh.values], 'bản 6: kiệt sức')
    add(rows, T5[~tb5 & h5('STKR')], 'bản 5: test lại chuỗi'); add(rows, T6[~tb6 & T6.is_stk.values], 'bản 6: test lại chuỗi')
    add(rows, T5[~tb5 & h5('ABS')], 'bản 5: hấp thụ đi kèm (không tự ra lệnh)'); add(rows, T6[~tb6 & T6.is_abs.values], 'bản 6: hấp thụ (tự ra lệnh)')
    out += ['\n5.1c. NHÓM KHÔNG BÓNG TRAP — bản 5 và bản 6', rv.table(rows)]

    # ------------------------------------------------ phân bố
    rows = [quant(T5, 'bản 5'), quant(T6, 'bản 6'), quant(T6[tb6], 'bản 6: có bóng trap'), quant(T6[~tb6], 'bản 6: không bóng trap'), quant(T6[d6], 'bản 6: phân kỳ'),
            quant(T6[T6.is_abs.values], 'bản 6: hấp thụ'), quant(T6[T6.is_stk.values], 'bản 6: test lại chuỗi')]
    out += ['\nKHOẢNG STOP-LOSS (điểm, từ giá vào lệnh)', pd.DataFrame(rows).to_string(index=False)]
    rows, mn = [], ny_min(B, T6)
    add(rows, T6[T6.side.values > 0], 'buy'); add(rows, T6[T6.side.values < 0], 'sell')
    for nm, a, b in SES:
        add(rows, T6[((mn >= a) & (mn < b)) if a < b else ((mn >= a) | (mn < b))], nm)
    mo = pd.to_datetime(D.t[T6.i_sig.values], unit='s').strftime('%m')
    for k, x in T6.groupby(mo):
        add(rows, x, 'tháng ' + k)
    out += ['\nTHEO PHÍA, PHIÊN, THÁNG (bản 6, chưa lọc bối cảnh)', rv.table(rows)]

    # ------------------------------------------------ 5.4
    rows = []
    var = [('mặc định', {}), ('bỏ cửa râu', dict(wick=1.0)), ('G_O = 2', dict(G=2)), ('G_O = 5', dict(G=5)), ('bỏ cửa bóng cho nhóm không trap', dict(dot=False)),
           ('M_DIV = 0,5', dict(m_div=.5)), ('M_DIV = 2', dict(m_div=2)), ('D2 = 1', dict(d2=1)), ('D2 = 4', dict(d2=4)), ('K_MICRO = 1', dict(k_micro=1)),
           ('K_MICRO = 2', dict(k_micro=2)), ('REF_BACK = 2', dict(ref_back=2))]
    Cp = them_bang_chung(B, B.C, B6)
    TV = {nm: sc(v6.signals6(D, P, m, base=B6, di_kem=False, **{**V1, **kw})) for nm, kw in var}
    pl = 'bóng trap: đếm cả bằng chứng đi kèm khi nến xác nhận không có bóng'
    TV[pl] = sc(v6.signals6(D, P, m, Cp, di_kem=False)); var.append((pl, None))
    grp = (('cả tập lệnh', lambda T: np.ones(len(T), bool), var), ('chỉ nhóm không bóng trap', lambda T: ~T.is_trap.values, var),
           ('chỉ lệnh có phân kỳ', lambda T: T.d_type.values > 0, var))
    for t, f, vs in grp:
        rows = []
        for nm, _ in vs:
            add(rows, TV[nm][f(TV[nm])], nm)
        out += [('\n5.4. ĐỔI NGƯỢC TỪNG CỬA MỘT — ' if t == grp[0][0] else '— ') + t, rv.table(rows)]

    # ------------------------------------------------ 5.5
    B.day = m & (D.t >= T0) & (D.t < T0 + 31 * 3600)
    cf = v6.cf6(P)
    B.st = v6.div_state(P, **V1)
    j = B.C.i_sig.values
    C0 = B.C[B.day[j] & (B.C.kind.values != v6.iK('DIV'))]
    rows = []
    for k, rb, md, d2 in itertools.product((1, 1.5, 2), (1, 2), (.5, 1, 2), (1, 2, 4)):
        kw = dict(k_micro=k, ref_back=rb, m_div=md, d2=d2, mbr_n=100)
        df = (k, rb, md, d2) == (V1['k_micro'], v6.REF_BACK, v6.M_DIV, v6.D2)
        rows.append(dict(K_MICRO=k, REF_BACK=rb, M_DIV=md, D2=d2, md='◄' if df else '', **ca_kiem(B, C0, v6.div_state(P, **kw), v6.div_c(P, cf, **kw), di_kem=False)))
    G = pd.DataFrame(rows)
    out += ['\n5.5. TÁI HIỆN CA KIỂM THEO LƯỚI THAM SỐ PHÂN KỲ (◄ = mặc định; không kèm tỉ lệ thắng)',
            'pk = trạng thái phân kỳ tại nến đó, "kiểu / đỉnh (đáy) trước", CHƯA xét nến xác nhận có bóng hay không; các cột "có / không" = có thành lệnh bản 6 không. '
            'đúng* = cặp này không phải phân kỳ, nhưng đỉnh đó lại phân kỳ với một đỉnh khác.\nCột giống hệt nhau ở cả 54 dòng được gom xuống dưới bảng.']
    cst = [c for c in G.columns[5:] if G[c].nunique() == 1]
    out += [G.drop(columns=cst).to_string(index=False), 'Không đổi ở cả 54 dòng: ' + '; '.join(f'{c} = {G[c].iloc[0]}' for c in cst)]
    rows = []
    for nm, kw in (('mặc định', {}), ('bỏ cửa râu', dict(wick=1.0)), ('bỏ cửa bóng (nhóm không trap)', dict(dot=False)), ('G_O = 5', dict(G=5)), ('không có luật 40 điểm', dict(cap=0))):
        S = keys(v6.signals6(D, P, B.day, base=B6, di_kem=False, **{**V1, **kw}))
        rows.append(dict(cua=nm, **{t: 'có' if (at(D, h), s) in S else 'không' for t, h, s in ORD}))
    S = keys(v6.signals6(D, P, B.day, Cp, di_kem=False)); rows.append(dict(cua=pl, **{t: 'có' if (at(D, h), s) in S else 'không' for t, h, s in ORD}))
    out += ['\nCùng các ca đó khi bỏ từng cửa (tham số phân kỳ mặc định): có thành lệnh không', pd.DataFrame(rows).to_string(index=False)]
    out += ['\nSỐ CỦA TỪNG CỬA tại các ca (mặc định):'] + ['  [' + t + '] ' + cua(B, h, s) for t, h, s in ORD]
    return '\n'.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    txt = main()
    print(txt)
    open(os.path.join(HERE, 'out', 'ban6_tin_hieu.txt'), 'w', encoding='utf-8').write(txt + '\n')
