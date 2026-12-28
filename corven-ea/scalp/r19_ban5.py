# -*- coding: utf-8 -*-
"""Vòng 19 — đo từng thay đổi của bản 5 (v5.py) rút từ 15 nhận xét của người học trên trang xem_lenh_v4.html. CHỈ giai đoạn học.
    python r19_ban5.py            # ghi out/ban5_do.txt
Mỗi mục: một nhận xét → một thay đổi → số đo (cả hai nửa giai đoạn học). "Chấm độc lập" = mỗi tín hiệu một lệnh."""
import os, sys, types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import trap, v2, v5, rv
from trap import data
pd.set_option('display.width', 320); pd.set_option('display.max_rows', 400); pd.set_option('display.max_colwidth', 90)
HERE = os.path.dirname(os.path.abspath(__file__))


def base():
    D = data.load('NQ'); P = v5.prep(D)
    m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    return types.SimpleNamespace(D=D, P=P, m=m, days=len(ses), mid=np.median(ses), frames={})


def L(B, T, label):
    r = rv.line(B, T, label)
    for k in ('wr_sure', 'wr_hi', 'R_hi', 'het_gio'):
        r.pop(k, None)
    return r


def ny_min(B, S):
    return (S.mod_ny.values + 1) % 1440


def main():
    B = base(); D, P, m = B.D, B.P, B.m
    out = [f'Giai đoạn học: {B.days} phiên. R:R 1:2, phí {trap.COST} điểm. wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; '
           'R_lo = R mỗi lệnh sau phí; thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.']
    sc = lambda S, f=None, one=False: v5.trades(D, S, f, one=one)
    add = lambda rows, T, nm: rows.append(L(B, T, nm))

    # ------------------------------------------------ 0. bản 4 và bản 5
    S4 = v2.signals(D, P, m, ban=4)
    C5 = v5.cands(D, P, B.frames)
    S5 = v5.signals(D, P, m, v5.merge(C5))
    T5 = sc(S5)
    rows = []
    add(rows, sc(S4, one=True), 'bản 4, một vị thế một lúc (số đã báo)')
    add(rows, sc(S4), 'bản 4, mỗi tín hiệu một lệnh')
    add(rows, T5, 'BẢN 5, mỗi tín hiệu một lệnh')
    add(rows, sc(S5, one=True), 'bản 5, một vị thế một lúc')
    out += ['\n0. BẢN 4 → BẢN 5', rv.table(rows)]

    # ------------------------------------------------ 1. stop-loss theo cấu trúc so với qua râu, CÙNG tín hiệu
    rows = []
    Sw = S5.assign(sl=S5.slw.values)
    for nm, f in (('lệnh có bóng trap', S5.sl_src.values == 't'), ('lệnh test lại chuỗi, không bóng trap', S5.sl_src.values == 'z')):
        add(rows, sc(S5, f), nm + ' — stop-loss ' + ('sau bóng trap' if 'bóng' in nm and 'không' not in nm else 'sau mép chuỗi'))
        add(rows, sc(Sw, f), nm + ' — stop-loss qua râu cả cụm (bản 4)')
    Su = v5.signals(D, P, m, v5.entries(D, P, B.frames, und_sl=False))
    add(rows, sc(S5, v5.has(S5, 'TRAPB') & (S5.und.values == 1)), 'nến trap bị thò râu qua — stop-loss sau râu nến xác nhận (đang dùng)')
    add(rows, sc(Su, v5.has(Su, 'TRAPB') & (Su.und.values == 1)), 'nến trap bị thò râu qua — stop-loss sau bóng trap')
    out += ['\n1. STOP-LOSS theo cấu trúc so với qua râu xa nhất của cụm — cùng một tập tín hiệu', rv.table(rows)]
    rows = []
    for buf in (0.25, 1.0, 2.0):
        Sb = v5.signals(D, P, m, v5.entries(D, P, B.frames, buf=buf))
        add(rows, sc(Sb, Sb.sl_src.values == 't'), f'lệnh có bóng trap, stop-loss cách bóng {buf:g} điểm')
    out += ['Khoảng cách sau bóng:', rv.table(rows)]

    # ------------------------------------------------ 2. từng thay đổi về tín hiệu: bật lại cách cũ từng cái một
    rows = []
    add(rows, T5, 'bản 5')
    var = (('huỷ nến trap khi nến sau thò RÂU qua râu nó (cách bản 4)', dict(kill=2)), ('nến trap bị thò râu qua: nhận mọi nến xác nhận', dict(res=0)),
           ('chờ nến xác nhận 3 nến (cách bản 4)', dict(G=3)), ('chờ 8 nến', dict(G=8)),
           ('nến trap hai phía: tính cả hai (cách bản 4)', dict(both='all')))
    C = {}
    for nm, kw in var:
        C[nm] = v5.signals(D, P, m, v5.entries(D, P, B.frames, **kw))
        add(rows, sc(C[nm]), nm)
    Sn = v5.signals(D, P, m, v5.merge(C5), cap=0)
    add(rows, sc(Sn), 'không có luật 40 điểm')
    S3 = v5.signals(D, P, m, v5.merge(C5), s_max=0)
    T3 = sc(S3)
    add(rows, T3, 'không có phép lọc stop-loss ≤ 3 lần biên độ trung bình')
    add(rows, sc(v5.signals(D, P, m, v5.merge(C5), div2=False)), 'không tính phân kỳ CVD kiểu hai là bằng chứng thất bại')
    out += ['\n2. TỪNG THAY ĐỔI VỀ TÍN HIỆU — đổi ngược lại từng cái một (cả tập lệnh)', rv.table(rows)]
    rows = []
    ks = lambda S: set(zip(S.i_sig.values.tolist(), S.side.values.tolist()))
    k5 = ks(S5)
    only = lambda S, K: np.array([(i, s) not in K for i, s in zip(S.i_sig.values.tolist(), S.side.values.tolist())], bool)
    tb = v5.has(T5, 'TRAPB')
    add(rows, T5[tb & (T5.und.values == 0) & (T5.gap.values <= 3)], 'lệnh bóng trap kiểu bản 4: không nến nào thò râu qua nến trap, xác nhận trong 3 nến')
    add(rows, T5[tb & (T5.und.values == 1)], 'CÓ THÊM: bị thò râu qua, nến xác nhận đóng vượt đỉnh / đáy 10 nến (kiểu lệnh bỏ lỡ 15:05)')
    Sr = C[var[1][0]]
    add(rows, sc(Sr, v5.has(Sr, 'TRAPB') & (Sr.und.values == 1)), '    cả nhóm bị thò râu qua, nhận mọi nến xác nhận')
    add(rows, sc(Sr, only(Sr, k5)), '    phần KHÔNG nhận: nến xác nhận không vượt đỉnh / đáy 10 nến')
    add(rows, T5[tb & (T5.und.values == 0) & (T5.gap.values >= 4)], 'CÓ THÊM: nến xác nhận đến sau 4–5 nến (kiểu lệnh bỏ lỡ 15:57 → 16:02)')
    Sa = C[var[4][0]]
    add(rows, sc(Sa, only(Sa, k5)), 'ĐÃ BỎ: nến trap hai phía, phía râu ngắn hơn (kiểu lệnh 13)')
    big = Sn.s0.values > v5.S_CAP
    add(rows, sc(Sn, big & (Sn.nf.values == 0)), 'ĐÃ BỎ: stop-loss > 40 điểm, không có bên thất bại (kiểu lệnh 14)')
    add(rows, sc(Sn, big & (Sn.nf.values == 1)), 'ĐÃ BỎ: stop-loss > 40 điểm, một bằng chứng thất bại')
    add(rows, sc(Sn, big & (Sn.nf.values >= 2)), 'GIỮ: stop-loss > 40 điểm, từ hai bằng chứng thất bại (kiểu lệnh 15)')
    add(rows, sc(Sn, big & (Sn.nf.values >= 2) & Sn.div2.values & ~v5.has(Sn, 'DIV') & ((Sn.nf.values == 2))), '    trong đó: đủ hai bằng chứng là nhờ phân kỳ CVD kiểu hai')
    mn = ny_min(B, T5)
    add(rows, T5[(mn >= 570) & (mn < 585)], 'CÓ THÊM: vào trong 15 phút đầu phiên Mỹ (kiểu lệnh bỏ lỡ 20:33)')
    add(rows, T3[T3.s0.values > 3 * T3.ar20.values], 'ĐÃ BỎ: stop-loss > 3 lần biên độ trung bình 20 nến (phép lọc giữ lại)')
    out += ['Riêng các lệnh mà mỗi thay đổi thêm vào / bỏ đi:', rv.table(rows)]

    # ------------------------------------------------ 3. hấp thụ theo bóng: nếu cho tự ra lệnh
    rows = []
    AB = 1 << v5.iK('ABS'); FBb = 1 << v5.iK('FB')
    for nm, ht in (('≥ 3 bóng thuộc ≥ 3 nến (đang dùng)', None), ('≥ 3 bóng thuộc ≥ 2 nến', dict(B=2)), ('≥ 4 bóng thuộc ≥ 3 nến', dict(K=4)), ('≥ 2 bóng thuộc ≥ 2 nến', dict(K=2, B=2))):
        Sh = v5.signals(D, P, m, v5.merge(v5.cands(D, P, B.frames, ht=ht), ht_sl=True), alone=v5.TRIG + ('ABS',))
        add(rows, sc(Sh, (Sh.kinds.values & ~FBb) == AB), 'hấp thụ đứng một mình, stop-loss qua râu cụm: ' + nm)
    add(rows, sc(S4, v2.has(S4, 'ABS')), 'hấp thụ theo hàng giá (định nghĩa cũ của tài liệu), bản 4')
    add(rows, T5[v5.has(T5, 'ABS')], 'bản 5: lệnh có hấp thụ đi kèm'); add(rows, T5[~v5.has(T5, 'ABS')], 'bản 5: lệnh không có hấp thụ')
    add(rows, T5[tb & v5.has(T5, 'ABS')], 'bản 5: bóng trap + hấp thụ'); add(rows, T5[tb & ~v5.has(T5, 'ABS')], 'bản 5: bóng trap, không hấp thụ')
    out += ['\n3. HẤP THỤ THEO BÓNG: nhiều bóng một phía nổ trong 5 nến mà nến xác nhận đóng vượt qua hết', rv.table(rows)]

    # ------------------------------------------------ 4. từng nhóm lệnh của bản 5
    rows = []
    h = lambda k: v5.has(T5, k)
    nf = T5.nf.values
    add(rows, T5, 'BẢN 5')
    add(rows, T5[nf >= 1], 'đủ cả hai điều kiện (có bên thất bại)')
    add(rows, T5[nf >= 2], '    từ hai bằng chứng thất bại')
    add(rows, T5[nf == 1], '    một bằng chứng thất bại')
    for k in ('TRAPB', 'DIV', 'EXH'):
        add(rows, T5[h(k)], f'    có {v5.NAME[k].lower()}')
        add(rows, T5[h(k) & (nf == 1) & ~h('STKR')], f'        chỉ {v5.NAME[k].lower()}')
    add(rows, T5[h('TRAPB') & h('DIV')], '    bóng trap + phân kỳ CVD (kiểu một: giá phá đáy / đỉnh mà CVD không phá)')
    d2 = T5.div2.values
    add(rows, T5[d2], '    có phân kỳ CVD kiểu hai (CVD phá đáy / đỉnh mà giá không phá — kiểu lệnh 15)')
    add(rows, T5[~d2], '    không có phân kỳ CVD kiểu hai')
    add(rows, T5[h('TRAPB') & d2 & ~h('DIV')], '    bóng trap + phân kỳ CVD kiểu hai')
    add(rows, T5[h('TRAPB') & ~d2 & ~h('DIV')], '    bóng trap, không phân kỳ nào')
    add(rows, T5[h('TRAPB') & h('STKR')], '    bóng trap + test lại chuỗi')
    add(rows, T5[h('STKR')], 'có test lại chuỗi')
    add(rows, T5[(nf == 0)], '    test lại chuỗi, chưa thấy bên thất bại')
    for k, t in v2.WIN_NAMES.items():
        add(rows, T5[T5[k].values], 'bên thắng: ' + t)
    add(rows, T5[T5.side.values > 0], 'buy'); add(rows, T5[T5.side.values < 0], 'sell')
    add(rows, T5[T5.tr_60.values > 0], 'thuận H1'); add(rows, T5[T5.tr_60.values < 0], 'ngược H1')
    for nm, a, b in (('phiên Á (18:00–03:00 New York)', 1080, 180), ('phiên Âu (03:00–09:30)', 180, 570), ('phiên Mỹ (09:30–17:00)', 570, 1020)):
        add(rows, T5[((mn >= a) & (mn < b)) if a < b else ((mn >= a) | (mn < b))], nm)
    out += ['\n4. TỪNG NHÓM LỆNH CỦA BẢN 5 (các dòng đếm trùng khi lệnh có nhiều bằng chứng)', rv.table(rows)]
    mo = pd.to_datetime(D.t[T5.i_sig.values], unit='s').strftime('%m')
    out.append('Bản 5 theo tháng: ' + ' · '.join(f'{k}: {len(x)} lệnh {(x.res_p.values == 1).mean():.1%} R{x.R_p.mean():+.2f}' for k, x in T5.groupby(mo)))
    out.append('Khoảng stop-loss (điểm) của bản 5: ' + ' · '.join(f'{int(q * 100)} %: {v:.1f}' for q, v in zip((.1, .25, .5, .75, .9), np.quantile(T5.s.values, (.1, .25, .5, .75, .9)))))

    # ------------------------------------------------ 5. "phải đợi nhịp hồi rõ ràng": bóng trap nằm ở đâu
    o, h_, l, c = P['o'], P['h'], P['l'], P['c']
    Tt = T5[tb].reset_index(drop=True)
    j, sd, k = Tt.i_sig.values, Tt.side.values, Tt.k_TRAPB.values
    N = 20
    dext = np.zeros(len(Tt)); pos2 = np.full(len(Tt), np.nan); top = np.zeros(len(Tt), bool)
    for q in range(len(Tt)):
        a = max(j[q] - N, 0)
        while D.sess[a] != D.sess[j[q]]:
            a += 1
        x = h_[a:j[q]] if sd[q] > 0 else -l[a:j[q]]             # buy: đỉnh cao nhất N nến trước nến xác nhận cách bao nhiêu nến
        if len(x):
            dext[q] = j[q] - (a + len(x) - 1 - int(np.argmax(x[::-1])))
        kk = k[q]
        if kk - 2 >= 0 and D.sess[kk - 2] == D.sess[kk]:
            hi, lo = h_[kk - 2:kk].max(), l[kk - 2:kk].min()
            lv = P['tsx'][kk] if sd[q] > 0 else P['tbx'][kk]
            if hi > lo and np.isfinite(lv):
                pos2[q] = (lv - lo) / (hi - lo) if sd[q] > 0 else (hi - lv) / (hi - lo)
        x2 = h_[max(kk - N, 0):kk] if sd[q] > 0 else -l[max(kk - N, 0):kk]
        top[q] = len(x2) > 0 and (h_[kk] if sd[q] > 0 else -l[kk]) > x2.max()      # nến trap tự lập đỉnh N nến (buy) — không có nhịp hồi
    Tt['dext'], Tt['pos2'], Tt['top'] = dext, pos2, top
    rows = (rv.cut(B, Tt, 'dext', [-np.inf, 1, 2, 3, 5, 10, np.inf]) + rv.cut(B, Tt, 'pos2', [-np.inf, 0, 0.25, 0.5, 0.75, 1, np.inf]) + rv.cut(B, Tt, 'top')
            + rv.cut(B, Tt, 'gap') + rv.cut(B, Tt, 'und'))
    out += ['\n5. LỆNH CÓ BÓNG TRAP — vị trí so với nhịp hồi (lệnh 13: "đang tăng thì phải đợi nhịp hồi rõ ràng")',
            'dext = số nến từ đỉnh cao nhất 20 nến (lệnh buy; sell thì đáy) tới nến xác nhận — 1 nghĩa là mua ngay sau nến lập đỉnh (kiểu lệnh 13); '
            'pos2 = bóng trap nằm ở đâu trong biên của 2 nến trước (dưới 0 = bóng trap sell nằm dưới đáy cả 2 nến trước); '
            'top = chính nến trap lập đỉnh 20 nến (buy) / đáy 20 nến (sell); gap = số nến từ nến trap tới nến xác nhận; und = có nến thò râu qua nến trap.',
            rv.table(rows)]
    # đối chứng cho "top": nến xác nhận bất kỳ ngay sau nến lập đỉnh / đáy 20 nến theo hướng lệnh
    ix = np.flatnonzero(m)[25:-2]; Cc = []
    for s in (1, -1):
        jj = np.array([i for i in ix if trap._conf(o, h_, l, c, P['dl'], i, s, v2.CLV) and D.sess[i - 21] == D.sess[i]])
        tp = np.array([(h_[i - 1] > h_[i - 21:i - 1].max()) if s > 0 else (l[i - 1] < l[i - 21:i - 1].min()) for i in jj])
        Cc.append(pd.DataFrame(dict(i_sig=jj, side=s, sl=(np.minimum(l[jj], l[jj - 1]) - 1) if s > 0 else (np.maximum(h_[jj], h_[jj - 1]) + 1), top=tp)))
    Tc = trap.score(D, pd.concat(Cc), one=False)
    out.append(rv.table([L(B, Tc[Tc.top.values], 'đối chứng: nến xác nhận bất kỳ ngay sau nến lập đỉnh / đáy 20 nến theo hướng lệnh'),
                         L(B, Tc[~Tc.top.values], 'đối chứng: nến xác nhận bất kỳ khác')]))

    # ------------------------------------------------ 6. đã đo thêm khi brainstorm, KHÔNG đưa vào luật
    rows = []
    dptr, dp, dsd = P['dot_ptr'], P['dot_p'], P['dot_side']
    j5, s5, a5 = S5.i_sig.values, S5.side.values, np.minimum(S5.i_k0.values, S5.i_sig.values)

    def any_dot(mask):
        """Stop-loss ngay sau bóng phe thua xa nhất của cụm nến setup .. nến xác nhận — MỌI bóng nằm sau giá đóng nến xác nhận, không
        chỉ bóng ở râu. -> (bảng tín hiệu với stop-loss mới, mặt nạ lệnh có bóng như vậy)."""
        alt, got = S5.sl.values.copy(), np.zeros(len(S5), bool)
        for q in np.flatnonzero(mask):
            best = None
            for i in range(a5[q], j5[q] + 1):
                for t in range(dptr[i], dptr[i + 1]):
                    if dsd[t] != -s5[q]:
                        continue
                    p = dp[t]
                    if s5[q] < 0 and p - trap.HALF >= c[j5[q]] - 1e-9:
                        v = min(p + trap.HALF, h_[i]); best = v if best is None else max(best, v)
                    if s5[q] > 0 and p + trap.HALF <= c[j5[q]] + 1e-9:
                        v = max(p - trap.HALF, l[i]); best = v if best is None else min(best, v)
            if best is not None:
                alt[q], got[q] = best - s5[q] * trap.BUF, True
        return S5.assign(sl=alt), got
    for nm, src in (('lệnh phân kỳ CVD / kiệt sức có bóng phe thua trong cụm', 'w'), ('lệnh test lại chuỗi có bóng phe thua trong cụm', 'z')):
        Sd, got = any_dot(S5.sl_src.values == src)
        add(rows, sc(S5, got), nm + ' — stop-loss đang dùng'); add(rows, sc(Sd, got), nm + ' — stop-loss ngay sau bóng xa nhất (mọi bóng, không chỉ ở râu)')
    j, sd = T5.i_sig.values, T5.side.values
    opp = np.zeros(len(T5), bool)
    for q in range(len(T5)):
        for i in range(max(j[q] - 9, 0), j[q] + 1):
            x = P['tbx'][i] if sd[q] > 0 else P['tsx'][i]
            if D.sess[i] == D.sess[j[q]] and np.isfinite(x) and (x > c[j[q]] if sd[q] > 0 else x < c[j[q]]):
                opp[q] = True
                break
    add(rows, T5[tb & opp], 'lệnh bóng trap: 10 nến gần nhất có bóng trap NGƯỢC phía mà giá đóng nến xác nhận chưa vượt qua (kiểu lệnh 13)')
    add(rows, T5[tb & ~opp], 'lệnh bóng trap: không có bóng trap ngược phía như vậy')
    nw = sum(T5[k].values.astype(int) for k in v2.WIN_NAMES)
    for k in range(1, 6):
        add(rows, T5[nw == k], f'số bằng chứng bên thắng trên nến xác nhận = {k}')
    K = v5.k_trap(P); K = K[m[K.i_key.values]]
    f = np.array([v2._cf(o, h_, l, c, P['dl'], int(i), int(s), v2.CLV, True) for i, s in zip(K.i_key.values, K.side.values)])
    Sx = pd.DataFrame(dict(i_sig=K.i_key.values[f], side=K.side.values[f], sl=(K.lv.values - K.side.values * trap.BUF)[f]))
    s0 = Sx.side.values * (c[Sx.i_sig.values] - Sx.sl.values)
    Sx = Sx[(s0 > 0) & (s0 <= v5.S_MAX * P['ar20'][Sx.i_sig.values]) & (s0 <= v5.S_CAP)]
    add(rows, trap.score(D, Sx, rr=v2.RR, max_bars=v2.MAX_BARS, one=False), 'nến trap tự là nến xác nhận: vào ngay sau nến trap, stop-loss sau bóng trap (lệnh 13: "ngay nến đó vẫn có thể entry")')
    out += ['\n6. ĐÃ ĐO THÊM KHI BRAINSTORM — không đưa vào luật (không nhất quán hoặc không khác)', rv.table(rows)]
    return '\n'.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    txt = main()
    print(txt)
    open(os.path.join(HERE, 'out', 'ban5_do.txt'), 'w', encoding='utf-8').write(txt + '\n')
