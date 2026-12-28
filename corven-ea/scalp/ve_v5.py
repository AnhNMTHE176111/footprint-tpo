# -*- coding: utf-8 -*-
"""Dựng trang xem MỌI lệnh (thắng lẫn thua) của bản 5 (v5.py) — CHỈ giai đoạn học (tới 16/10/2026).

    python ve_v5.py            # -> out/xem_lenh_v5.html

Dùng chung khuôn ve_sl.template.html. Mỗi tín hiệu là một lệnh (không còn "một vị thế một lúc"). Trên hình: nến trap / nến test / nến
phân kỳ, nến xác nhận, đường phân kỳ (cả hai kiểu), vùng chuỗi mất cân bằng, stop-loss theo cấu trúc, đích gấp đôi. Dòng thông tin ghi
bên thất bại, bên thắng, stop-loss đặt sau cái gì và nếu đặt qua râu như bản 4 thì cách bao nhiêu điểm. Bộ lọc "điều kiện" lọc được
từng kiểu lệnh mà bản 5 thêm vào / đổi so với trang bản 4 để soi riêng.
Trang chia 6 mục theo kịch bản vào lệnh (kich_ban) — mỗi lệnh thuộc đúng một mục; số thứ tự lệnh không đổi khi chia mục."""
import json, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import trap, v2, v5, bong, ve_sl
from trap import data, BUF
import ctx   # noqa: E402
import rv
from r1_mo_sl import post_mortem

FLAGS = dict(fail=1, nofail=2, h1=4, stk=8, trapb=16, und=32, late=64, open_ny=128, wide=256, two=512, ht=1024, div2=2048, new=4096, moved=8192)
FILTERS = [('fail', 'Đủ cả hai điều kiện (có bên thất bại)'), ('two', 'Từ hai bằng chứng thất bại'), ('nofail', 'Test lại chuỗi, chưa thấy bên thất bại'),
           ('new', 'Lệnh chưa có trên trang bản 4'), ('moved', 'Lệnh đã có ở bản 4, stop-loss đặt lại'),
           ('und', 'Nến trap bị thò râu qua rồi mới xác nhận (kiểu 15:05)'), ('late', 'Nến xác nhận đến sau 4–5 nến (kiểu 16:02)'),
           ('open_ny', 'Vào trong 15 phút đầu phiên Mỹ (kiểu 20:33)'), ('wide', 'Stop-loss trên 40 điểm (kiểu lệnh 15)'),
           ('ht', 'Có hấp thụ đi kèm'), ('div2', 'Có phân kỳ CVD: lực mạnh hơn mà giá không qua'), ('trapb', 'Có bóng trap'), ('h1', 'Thuận H1')]

SL_T = 'sau bóng trap xa nhất 1 điểm; sau râu nến xác nhận nếu nó vượt râu nến trap, hoặc nến trap đã bị thò râu qua'
SL_W = 'sau râu xa nhất của cụm nến 1 điểm'
MUC = [('Bóng trap', 'bóng phe thua nằm trọn trong râu nến M1, xác nhận trong 5 nến', SL_T),
       ('Bóng trap + phân kỳ CVD / kiệt sức', 'bóng trap, kèm phân kỳ CVD (giá phá đỉnh / đáy mà CVD không phá) hoặc kiệt sức', SL_T),
       ('Bóng trap + test lại chuỗi', 'bóng trap, kèm giá chạm lại lần đầu chuỗi mất cân bằng', SL_T),
       ('Test lại chuỗi', 'giá chạm lại lần đầu vùng từ 3 hàng mất cân bằng liên tiếp (M1, M5), xác nhận trong 2 nến; không có bóng trap',
        'sau mép xa của chuỗi 1 điểm; sau râu nến xác nhận nếu nó vượt cả mép đó'),
       ('Phân kỳ CVD', 'giá phá đỉnh / đáy gần nhất mà CVD không phá (M1, M3, M5, M15); không có bóng trap hay chuỗi', SL_W),
       ('Kiệt sức', 'giá lập đỉnh / đáy 20 nến, 3 hàng giá ngoài cùng rất mỏng (M1, M5); không có setup nào ở trên', SL_W)]


def kich_ban(S):
    """Mục 0–5 (thứ tự MUC) của từng lệnh; mỗi lệnh đúng một mục."""
    t, z, d, e = (v5.has(S, k) for k in ('TRAPB', 'STKR', 'DIV', 'EXH'))
    return np.select([t & z, t & (d | e), t, z, d, e], [2, 1, 0, 3, 4, 5], -1)


def muc_info(D, T, kb, ses):
    """Phần giới thiệu từng mục: setup, cách đặt stop-loss, số đo."""
    vn = lambda x, k=1: f'{x:,.{k}f}'.translate(str.maketrans(',.', '.,'))
    out = []
    for j, (t, su, sl) in enumerate(MUC):
        r = rv.line(types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), T[kb == j], t)
        sl_tv = f'{r["sl_tv"]:g}'.replace('.', ',')
        out.append(dict(t=t, a=[['Setup', su], ['SL', sl], ['Số đo', f'{vn(r["n"], 0)} lệnh · {vn(r["per_day"])} lệnh/ngày · SL trung vị {sl_tv} điểm · '
                                                         f'thắng {vn(100 * r["wr_lo"])} % (hoà vốn {vn(100 * r["hoa_von"])} %)']]))
    return out


def sl_text(P, w):
    """Stop-loss của lệnh nằm sau cái gì (đọc lại từ kết quả, không tính lại luật)."""
    sd, j = int(w.side), int(w.i_sig)
    wick = (P['l'][j] if sd > 0 else P['h'][j]) - sd * BUF
    if w.sl_src == 'w':
        return 'qua râu xa nhất của cụm nến setup'
    if abs(w.sl - wick) < 1e-9:
        why = 'nến trap đã bị thò râu qua' if w.sl_src == 't' and w.und == 1 else f'nến xác nhận lập {"đáy" if sd > 0 else "đỉnh"} mới'
        return f'ngay sau râu nến xác nhận ({why})'
    return 'ngay sau bóng trap xa nhất' if w.sl_src == 't' else 'ngay sau mép chuỗi mất cân bằng'


def main():
    D = data.load('NQ'); C = ctx.load('NQ'); P = v5.prep(D); Bg = bong.load(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    T = v5.trades(D, v5.signals(D, P, m))
    T4 = v2.trades(D, v2.signals(D, P, m, ban=4))                                                  # các lệnh của trang bản 4
    old = {(int(i), int(s)): float(x) for i, s, x in zip(T4.i_sig.values, T4.side.values, T4.sl.values)}
    Pm = post_mortem(D, T)
    kb = kich_ban(T); assert (kb >= 0).all()
    q = lambda x: np.rint(np.asarray(x, float) * 4)
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64).tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    out = ve_sl.base(D, C, N, dd, bt, A)
    ext = lambda a, b, sd: a + int(np.argmax(D.h[a:b + 1] if sd < 0 else -D.l[a:b + 1]))           # nến M1 có cực trị trong đoạn a .. b
    span = lambda i, tf: max(i - tf + 1, A, int(np.flatnonzero(D.sess[max(i - tf + 1, 0):i + 1] == D.sess[i])[0]) + max(i - tf + 1, 0))
    iK = v2.KINDS.index
    n0 = lambda v: 0 if pd.isna(v) else int(v)
    h = {k: v5.has(T, k) for k in v2.KINDS}
    mn = (T.mod_ny.values + 1) % 1440                                                              # phút New York của nến vào lệnh
    tr = []
    for x, (w, p) in enumerate(zip(T.itertuples(), Pm.itertuples())):
        sd, b, kd, tf, ik = int(w.side), int(w.i_sig), int(w.kind), int(w.tf), int(w.i_key)
        res = int(w.res_p)
        lab = ('M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        key = int(w.k_TRAPB) if h['TRAPB'][x] else ik if tf == 1 or kd == iK('STKR') else ext(span(ik, tf), ik, sd)
        d1 = bool(h['DIV'][x]); d2 = bool(w.div2) and not d1
        p0 = ext(span(int(w.div_ref), int(w.div_tf)), int(w.div_ref), sd) if d1 and w.div_ref >= A else int(w.d2_ref) if d2 and w.d2_ref >= A else None
        e = [p0 - A if p0 is not None else None, ext(max(min(int(w.i_k0), b), A), b, sd) - A, key - A,
             int(q(w.lvl)) if h['FB'][x] and not pd.isna(w.lvl) else None]
        mark = []
        if h['STKR'][x]:
            e += [int(q(w.zlo)), int(q(w.zhi)), max(int(w.z_ref) - A, 0)]
            if int(w.k_STKR) != key:
                mark.append([int(w.k_STKR) - A, 'Nến test'])
        else:
            e += [None, None, None]
        if h['TRAPB'][x] and int(w.k0_TRAPB) != key:
            mark.append([int(w.k0_TRAPB) - A, 'Nến trap'])
        if h['DIV'][x] and h['TRAPB'][x]:
            kv = int(w.k_DIV); kv = kv if w.div_tf == 1 else ext(span(kv, int(w.div_tf)), kv, sd)
            if kv != key and all(kv - A != z[0] for z in mark):
                mark.append([kv - A, 'Nến phân kỳ'])
        e.append(mark)
        why = [v5.NAME[k].lower().replace('cvd', 'CVD') for k in v5.FAIL if h[k][x]]
        if d2:
            why.append(f'phân kỳ CVD (lực {"sell" if sd > 0 else "buy"} mạnh hơn mà giá không phá {"đáy" if sd > 0 else "đỉnh"} cũ)')
        won = [t for c, t in v2.WIN_NAMES.items() if getattr(w, c)]
        sw = abs(w.fill - w.slw)
        st = sl_text(P, w) + (f' — đặt qua râu như bản 4 thì cách {sw:g} điểm' if abs(w.slw - w.sl) > 1e-9 else '')
        o4 = old.get((b, sd))
        f = FLAGS
        flag = ((f['fail'] if w.nf >= 1 else f['nofail']) | (f['h1'] if w.tr_60 > 0 else 0) | (f['stk'] if h['STKR'][x] else 0) | (f['trapb'] if h['TRAPB'][x] else 0)
                | (f['und'] if w.und == 1 and h['TRAPB'][x] else 0) | (f['late'] if h['TRAPB'][x] and w.gap >= 4 else 0)
                | (f['open_ny'] if 570 <= mn[x] < 585 else 0) | (f['wide'] if w.s0 > v5.S_CAP else 0) | (f['two'] if w.nf >= 2 else 0)
                | (f['ht'] if h['ABS'][x] else 0) | (f['div2'] if w.div2 else 0) | (f['new'] if o4 is None else f['moved'] if abs(o4 - w.sl) > 1e-9 else 0))
        tag = v5.tags(w.kt) + (' + Phân kỳ CVD (lực mạnh hơn, giá không qua)' if d2 else '')
        tr.append([b - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), kd, tf, n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, flag, tag, [', '.join(why), ', '.join(won), st], int(kb[x])])
    out.update(tr=tr, mode='trap', K=list(v2.NAMES), KL=list(v2.KEY_LABEL), title='Bản 5: sửa theo 15 nhận xét trên trang bản 4 — NQ, giai đoạn học',
               key='nq-v5-review', exp='nhan-xet-lenh-v5.csv', png='lenh-v5', verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               fo=[[FLAGS[k], t] for k, t in FILTERS], hide0=1,
               tabs=muc_info(D, T, kb, np.unique(D.sess[m])))
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    path = os.path.join(HERE, 'out', 'xem_lenh_v5.html')
    open(path, 'w', encoding='utf-8').write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))
    win = (T.res_p.values == 1).sum()
    print(f'{len(tr)} lệnh ({win} thắng, {len(tr) - win} không thắng), {N - A} nến -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    fl = np.array([r[17] for r in tr])
    for k, t in FILTERS:
        g = (fl & FLAGS[k]) > 0
        print(f'  {t}: {g.sum()} lệnh, thắng {(T.res_p.values[g] == 1).mean():.1%}' if g.any() else f'  {t}: 0 lệnh')
    return T, tr


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
