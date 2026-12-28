# -*- coding: utf-8 -*-
"""Số mô tả range và zone trên giai đoạn học (SPEC-BAN6 mục 2.3) → out/vung_do.txt. Không chấm lệnh, không đọc giai đoạn 2:
mọi cửa sổ nhìn về sau phải nằm trọn trong giai đoạn học và trong một đoạn dữ liệu, không đủ thì bỏ và ghi số bị bỏ."""
import os

import numpy as np

import vung
from vung import data

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'vung_do.txt')
L = []


def say(s=''):
    print(s)
    L.append(s)


def pc(x):
    return ('%.1f %%' % (100 * np.mean(x))).replace('.', ',') if len(x) else 'không có'


def f(x, k=1):
    return ('%.*f' % (k, x)).replace('.', ',')


def q3(x, k=1):
    a = np.percentile(x, (25, 50, 75))
    return '%s (nửa giữa %s – %s)' % (f(a[1], k), f(a[0], k), f(a[2], k))


def after_break(D, E, tol, N, W):
    """Mỗi lần xác nhận phá: trong W nến M1 sau đó có nến chạm dải cạnh ± tol / có nến đóng cửa trong [bot, top] không."""
    seg_end = np.array([np.flatnonzero(D.seg[:N] == D.seg[j])[-1] for j in E.j])
    E = E[E.j.to_numpy() + W <= seg_end]
    touch, back, t1, keep = [], [], [], []
    for v in E.itertuples():
        s = slice(v.j + 1, v.j + W + 1)
        e, d = (v.top if v.side > 0 else v.bot), tol[v.rid]
        a = (D.l[s] <= e + d) & (D.h[s] >= e - d)
        b = (D.c[s] >= v.bot) & (D.c[s] <= v.top)
        touch.append(a.any()); back.append(b.any())
        if a.any():
            t1.append(int(np.argmax(a)) + 1)
        keep.append(v.side * (D.c[v.j] - e))
    return E, np.array(touch), np.array(back), np.array(t1), np.array(keep)


def ranges(D, N, nses, tf):
    R = vung.range_ctx(D, tf)
    ev = R['events']; ev = ev[ev.j < N]
    rg = R['ranges']; rg = rg[rg.birth < N]
    say('RANGE KHUNG M%d' % tf)
    say('  Số range sinh ra: %d, tức %s / phiên' % (len(rg), f(len(rg) / nses)))
    st = R['rg_state'][:N]
    say('  Tỉ lệ nến M1 mà range mới nhất đang Active / Pending: %s · đang Broken: %s · không có range: %s'
        % (pc(np.isin(st, (0, 1))), pc(st == 2), pc(st < 0)))
    say('  Tỉ lệ nến M1 có bất kỳ range nào đang Active / Pending: %s' % pc(R['rg_busy'][:N]))
    say('  Trong đó range mới nhất đang Broken nhưng một range cũ hơn đang Active / Pending: %s số nến' % pc((st == 2) & R['rg_busy'][:N]))
    z = rg[rg['last'] < N]
    say('  Độ dài (nến bắt đầu → nến cuối còn đóng trong range), số nến M%d: %s' % (tf, q3(z.n_bar, 0)))
    say('  Từ nến bắt đầu tới lúc BIẾT là range, số nến M1: %s' % q3(rg.birth - rg.start, 0))
    say('  Chiều cao lúc sinh, điểm: %s · theo mbr M%d: %s' % (q3(rg.top0 - rg.bot0), tf, q3((rg.top0 - rg.bot0) / rg.mbr, 2)))
    say('  Dung sai cạnh, điểm: %s' % q3(rg.tol))
    n = ev.kind.value_counts()
    co, fb, bk = n['CloseOutside'], n['FailBreak'], n['BreakConfirmed']
    say('  Đóng cửa ra ngoài: %d lần → quay vào trước khi xác nhận (FailBreak) %s · thành BreakConfirmed %s (%d, tức %s / phiên)'
        % (co, f(100 * fb / co) + ' %', f(100 * bk / co) + ' %', bk, f(bk / nses)))
    say('  StopHunt %d · ReEntry %d · Merge %d' % (n.get('StopHunt', 0), n.get('ReEntry', 0), n.get('Merge', 0)))
    tol = R['ranges'].set_index('rid').tol
    B = ev[ev.kind == 'BreakConfirmed']
    for W in ((60,) if tf == 1 else (60, 300)):
        E, t, b, t1, far = after_break(D, B, tol, N, W)
        say('  Sau BreakConfirmed, trong %d nến M1 (%d lần đủ cửa sổ, bỏ %d):' % (W, len(E), len(B) - len(E)))
        say('    chạm lại cạnh bị phá (± dung sai): %s, lần chạm đầu sau %s nến M1' % (pc(t), q3(t1, 0)))
        say('    có nến đóng cửa trở lại trong range: %s · chạm lại mà KHÔNG đóng vào trong: %s · không chạm lại: %s' % (pc(b), pc(t & ~b), pc(~t)))
        if W == 60:
            say('    lúc xác nhận, giá đóng cách cạnh bị phá: %s điểm; đã nằm sẵn trong dải dung sai: %s'
                % (q3(far), pc(far <= tol.loc[E.rid].to_numpy())))
            up, first = E.side.to_numpy() > 0, ~B.rid.duplicated().loc[E.index].to_numpy()
            say('    đóng trở lại trong range — phá lên %s, phá xuống %s; lần phá đầu của range %s, các lần sau %s'
                % (pc(b[up]), pc(b[~up]), pc(b[first]), pc(b[~first])))
    lb, cf, bk = R['lb_id'][:N], R['lb_conf'][:N], R['lb_back'][:N]
    full = E.j.to_numpy() if tf == 1 else after_break(D, B, tol, N, 60)[0].j.to_numpy()
    k = lb >= 0
    held = np.bincount(cf[k], minlength=N)[full]
    said = np.bincount(cf[k & bk], minlength=N)[full] > 0
    say('  Mảng lb_*: tỉ lệ nến M1 đang giữ một lần phá: %s, trong đó lb_back bật: %s' % (pc(k), pc(bk[k])))
    say('    cửa sổ 60 nến bị cắt sớm vì có range mới / lần phá mới: %s số lần phá; lb_back từng bật trong phần còn giữ: %s'
        % (pc(held < vung.W_BRK + 1), pc(said)))
    K = ev[ev.kind.isin(('Birth', 'BreakConfirmed'))]
    nk, nj = K.kind.shift(-1).to_numpy(), K.j.shift(-1).to_numpy()
    m = (K.kind == 'BreakConfirmed').to_numpy() & np.isin(K.j, full)
    c = m & (nj - K.j.to_numpy() <= vung.W_BRK)
    say('    cắt vì range mới sinh: %s số lần phá (sau %s nến M1) · cắt vì lần phá mới: %s'
        % (pc((c & (nk == 'Birth'))[m]), q3((nj - K.j.to_numpy())[c & (nk == 'Birth')], 0), pc((c & (nk != 'Birth'))[m])))
    say()


def zones(D, N):
    Z = vung.zones(vung.ZONE_CU)
    say('ZONE (levels_C.pkl)')
    Y = Z[Z.i_known < N]
    say('  Số dòng zone biết trong giai đoạn học: %d (%s). Zone đổi biên một chút là thành dòng mới.'
        % (len(Y), ', '.join('%s %d' % x for x in Y.kind.value_counts().items())))
    d = np.zeros(N + 1, np.int64)
    np.add.at(d, Y.i_known.to_numpy(), 1); np.add.at(d, np.minimum(Y.i_exp.to_numpy() + 1, N), -1)
    n = np.cumsum(d)[:N]
    say('  Số zone còn hạn mỗi nến M1: trung bình %s, trung vị %d, nhiều nhất %d; nến không có zone nào: %s' % (f(n.mean(), 2), np.median(n), n.max(), pc(n == 0)))
    seg_first = [int(Z[Z.seg == g].i_known.min()) for g in np.unique(Y.seg)]
    warm = np.ones(N, bool)
    for g, i0 in zip(np.unique(Y.seg), seg_first):
        s = np.flatnonzero(D.seg[:N] == g); warm[s[0]:i0] = False
    say('    chỉ tính từ zone đầu tiên của từng đoạn (%d nến; trước đó chưa đủ 8 phiên nền): trung bình %s, không có zone nào %s' % (warm.sum(), f(n[warm].mean(), 2), pc(n[warm] == 0)))
    say('  Bề rộng, điểm: %s · theo U: %s' % (q3(Y.hi - Y.lo), q3(Y.f_width_u, 2)))
    for kd in Y.kind.unique():
        say('    %s: %s điểm' % (kd, q3((Y.hi - Y.lo)[Y.kind == kd])))
    W = Y[Y.i_exp < N]
    say('  Tuổi thọ một dòng zone, nến M1: %s' % q3(W.i_exp - W.i_known + 1, 0))
    ins, gap = np.zeros(N, bool), np.full(N, np.inf)
    for z in Y.itertuples():
        s = slice(z.i_known, min(z.i_exp + 1, N)); c = D.c[s]
        ins[s] |= (c >= z.lo) & (c <= z.hi)
        gap[s] = np.minimum(gap[s], np.maximum(np.maximum(z.lo - c, c - z.hi), 0))
    say('  Tỉ lệ nến M1 đóng cửa nằm trong một zone: %s · cách zone gần nhất ≤ 10 điểm: %s · ≤ 20 điểm: %s (mẫu số: nến có zone)'
        % (pc(ins[n > 0]), pc(gap[n > 0] <= 10), pc(gap[n > 0] <= 20)))


def main():
    D = data.load('NQ')
    dev = data.split_mask(D, 'DEV'); N = int(np.flatnonzero(dev)[-1]) + 1
    assert dev[:N].all()
    nses = len(np.unique(D.sess[:N]))
    say('Số mô tả range và zone — NQ, giai đoạn học: %d phiên, %d nến M1 (tới phiên %s). Không chấm lệnh.' % (nses, N, D.s_date[D.sess[N - 1]]))
    say('Số dạng "a (nửa giữa b – c)" = trung vị và khoảng chứa 50 % ở giữa. mbr = trung vị biên độ 100 nến cùng khung.')
    say()
    for tf in (1, 5):
        ranges(D, N, nses, tf)
    zones(D, N)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
