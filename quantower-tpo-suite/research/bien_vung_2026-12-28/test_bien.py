#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_bien.py — kiểm do_bien.py: (1) luật U (phủ cả hai) trần 0,30 U phải ra đúng vùng của hl_ref.display (từ 28/12 display dùng luật này; trước đó là luật F, đã kiểm 658 / 658); (2) biên U / L / V ca dựng tay;
(3) bộ chấm lệnh trên chuỗi giá dựng tay. Chạy: python test_bien.py"""
import sys, types
import numpy as np
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import do_bien as B
H = B.H
fail = 0


def check(ok, name, extra=''):
    global fail
    if not ok: fail += 1
    print('  %s %s %s' % ('OK  ' if ok else 'FAIL', name, extra))


def t_display():
    print('[1] luật U 0,30 U = hl_ref.display (vùng hợp lưu)')
    D = B.load(); rs = np.random.RandomState(3); ck = {}
    n30 = len(D.m30_t); tot = bad = nz = 0
    for L in rs.randint(D.L0, n30, 60):
        S = B.series(D, int(L)); st = H.structure(S, H.P, None, None, None, cache=ck)
        if not np.isfinite(st['u']): continue
        cls = B.prep_clusters(S, st)
        a, b = int(D.m30_a[L]), int(D.m30_b[L])
        lo_w, hi_w = float(S.l[-60:].min()), float(S.h[-60:].max())
        nows = list(D.c[a:b + 1][::6]) + list(rs.uniform(lo_w, hi_w, 6).round(2))
        for now in nows:
            now = float(now)
            ref = sorted((z['lo'], z['hi']) for z in H.display(S, st, now) if z['kind'] == 'hl')
            sides = tuple(1 if now > c['pmax'] else -1 if now < c['pmin'] else c['side_in'] for c in cls)
            got = sorted((z[0], z[1]) for z in B.disp(cls, sides, 'U', 0.30, H.P['HlSep'] * st['u']))
            tot += 1; bad += ref != got; nz += len(ref)
    check(bad == 0 and tot > 400 and nz > 1000, 'khớp mọi thời điểm thử', '%d / %d lệch, %d vùng' % (bad, tot, nz))


def t_bounds():
    print('[2] biên U / L / V')
    cl = dict(pmin=100.0, pmax=105.0, vp_lo=90.0, vp_hi=120.0, n=2, nhigh=2, names=['hvn_w1'], band=True, newest=5, oldest=1, pts=[])
    S = types.SimpleNamespace(c=np.array([0.0]), tick=0.25)
    st = dict(u=100.0, j=0, clusters=[cl], near=[])
    c = B.prep_clusters(S, st)
    check(c[0]['b'][0.30][-1] == (85.0, 105.0) and c[0]['b'][0.30][1] == (100.0, 120.0), 'hai vị trí của luật F: 85–105 (kháng cự) và 100–120 (hỗ trợ)', str(c[0]['b'][0.30]))
    z = lambda rule: [(x[0], x[1]) for x in B.disp(c, [1], rule, 0.30, 30.0)]
    check(z('U') == [(85.0, 120.0)], 'U phủ cả hai: 85–120', str(z('U')))
    check(z('L') == [(85.0, 105.0)], 'L: toàn đỉnh ⇒ nới xuống 85–105', str(z('L')))
    check(z('V') == [(100.0, 120.0)], 'V: thành phần VP vươn lên xa hơn ⇒ 100–120', str(z('V')))
    cl2 = dict(cl, pmin=100.0, pmax=140.0, vp_lo=100.0, vp_hi=140.0, nhigh=1, n=2)       # lõi 40 > trần 30
    c2 = B.prep_clusters(S, dict(st, clusters=[cl2]))
    check([(x[0], x[1]) for x in B.disp(c2, [1], 'U', 0.30, 30.0)] == [(100.0, 140.0)], 'lõi rộng hơn trần ⇒ U = cả lõi 100–140')
    check(c2[0]['tie'] and c2[0]['L'] == c2[0]['V'], 'hoà số đỉnh / đáy ⇒ L theo phía VP')
    two = B.prep_clusters(S, dict(st, clusters=[cl, dict(cl, pmin=130.0, pmax=135.0, vp_lo=130.0, vp_hi=135.0, names=['hvn_w1', 'poc_w1'])]))
    check(len(B.disp(two, [1, 1], 'U', 0.30, 30.0)) == 1 and len(B.disp(two, [-1, -1], 'F', 0.30, 30.0)) == 1, 'hai vùng cách nhau dưới HlSep ⇒ giữ vùng ưu tiên hơn')


def fake(c, h, l, o=None):
    c, h, l = (np.array(x, float) for x in (c, h, l)); n = len(c)
    o = np.r_[c[0], c[:-1]] if o is None else np.array(o, float)
    a = np.arange(0, n, 5); b = np.minimum(a + 4, n - 1)
    return types.SimpleNamespace(c=c, h=h, l=l, o=o, n=n, m5_a=a, m5_b=b, m5_h=np.maximum.reduceat(h, a), m5_l=np.minimum.reduceat(l, a))


def t_score():
    print('[3] chấm lệnh (vùng 90–100, giá tới từ trên, mua ở 100, dừng lỗ 89, rủi ro 11)')
    ev = lambda k: [(0, k, 1, 90.0, 100.0, 50.0, 0, 4, 0, 90.0, 100.0)]
    c = [110, 99, 104, 112, 123, 123, 123, 123, 123, 123, 123]; h = [111, 110, 105, 113, 124, 123, 123, 123, 123, 123, 123]; l = [109, 98, 99, 104, 112, 123, 123, 123, 123, 123, 123]
    R = B.outcomes(fake(c, h, l), ev(1))
    check(abs(R['risk'][0] - 11) < 1e-9 and abs(R['r2'][0] - (2 - 0.5 / 11)) < 1e-9 and abs(R['r1'][0] - (1 - 0.5 / 11)) < 1e-9, 'đi tới 1:2 trước dừng lỗ ⇒ +2 R trừ phí', str(R['r2'][0]))
    check(R['wick5'][0] == 0 and R['close5'][0] == 0, 'nến M5 chứa lần chạm không vượt mép xa')
    l2 = list(l); l2[2] = 88.5
    R = B.outcomes(fake(c, h, l2), ev(1))
    check(abs(R['r2'][0] - (-1 - 0.5 / 11)) < 1e-9 and R['wick5'][0] == 1 and R['close5'][0] == 0, 'thủng 89 trước ⇒ −1 R trừ phí; râu M5 vượt mép xa')
    h3 = list(h); h3[2] = 125; l3 = list(l); l3[2] = 88
    R = B.outcomes(fake(c, h3, l3), ev(1))
    check(R['r2'][0] < 0, 'cùng một nến M1 chạm cả đích lẫn dừng lỗ ⇒ tính thua')
    h4 = list(h); h4[1] = 125
    R = B.outcomes(fake(c, h4, l), ev(1))
    check(abs(R['r2'][0] - (2 - 0.5 / 11)) < 1e-9, 'đỉnh của chính nến chạm không được tính là tới đích (đích tính từ nến sau)')
    cs = [-x for x in c]; hs = [-x for x in l]; ls = [-x for x in h]
    R = B.outcomes(fake(cs, hs, ls), [(0, 1, -1, -100.0, -90.0, 50.0, 0, 4, 0, -100.0, -90.0)])
    check(abs(R['r2'][0] - (2 - 0.5 / 11)) < 1e-9, 'chiều bán đối xứng')
    # bật 1 U (50 điểm) trước khi thủng: giá lấn tới 93 rồi lên 150
    c5 = [110, 99, 95, 120, 151] + [151] * 6; h5 = [111, 110, 100, 121, 152] + [151] * 6; l5 = [109, 98, 93, 95, 120] + [151] * 6
    R = B.outcomes(fake(c5, h5, l5), ev(1))
    check(R['b1u'][0] == 1 and abs(R['mae'][0] - 7) < 1e-9, 'bật 1 U, lấn sâu 7 điểm từ mép gần', '%s %s' % (R['b1u'][0], R['mae'][0]))
    # E2: nến M5 đầu (nến 0–4) đóng 102 > mép gần ⇒ vào 102, dừng lỗ ngoài râu 93 − 1 = 92? không: mép xa 90 thấp hơn ⇒ 89
    c6 = [110, 99, 95, 98, 102, 108, 115, 121, 129, 129, 129, 129]; h6 = [111, 110, 100, 99, 103, 109, 116, 122, 130, 129, 129, 129]; l6 = [109, 98, 93, 94, 97, 101, 107, 114, 120, 129, 129, 129]
    R = B.outcomes(fake(c6, h6, l6), ev(1))
    check(abs(R['e2_risk'][0] - 13) < 1e-9 and abs(R['e2_r2'][0] - (2 - 0.5 / 13)) < 1e-9, 'E2: vào ở giá đóng 102, dừng lỗ 89, tới 128 ⇒ +2 R', '%s %s' % (R['e2_risk'][0], R['e2_r2'][0]))
    c7 = list(c6); c7[4] = 88; l7 = list(l6); l7[4] = 87
    R = B.outcomes(fake(c7, h6, l7), ev(1))
    check(np.isnan(R['e2_r2'][0]), 'E2: nến M5 đóng dưới mép xa ⇒ không vào lệnh')
    l8 = list(l6); l8[3] = 86; c8 = list(c6)
    R = B.outcomes(fake(c8, h6, l8), ev(1))
    check(abs(R['e2_risk'][0] - 17) < 1e-9, 'E2: râu 86 sâu hơn mép xa ⇒ dừng lỗ 85', str(R['e2_risk'][0]))


if __name__ == '__main__':
    t_bounds(); t_score(); t_display()
    print('\n=> ' + ('TẤT CẢ ĐẠT' if fail == 0 else 'CÓ %d CA HỎNG' % fail))
    sys.exit(1 if fail else 0)
