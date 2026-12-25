# -*- coding: utf-8 -*-
"""Tín hiệu: ca dựng tay, đối chiếu bản viết lại ngây thơ theo SPEC B3 trên dữ liệu thật, soi gương, cắt dữ liệu."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import fp
import trig, data, dutil
import numpy as np
import pandas as pd
import pytest

ALL = [(f, tf) for f, tfs in trig.SPECS for tf in tfs]
IDS = ['%s-M%d' % (f.__name__, tf) for f, tf in ALL]


def flip(bars, C=999):
    """C + 1 chia hết cho 2 nên hàng 2 tick cũng soi gương đúng."""
    out = []
    for b in bars:
        r = (C - b[0], C - b[2], C - b[1], C - b[3])
        out.append(r + ({C - k: (v[1], v[0]) for k, v in b[4].items()},) if len(b) > 4 else r)
    return out


def both(f, bars, tf=1, sess=None):
    """Chạy ca dựng tay và ảnh gương của nó; ảnh gương phải cho đúng tín hiệu đối xứng."""
    d = f(dutil.make_data(bars, sess=sess), tf)
    g = f(dutil.make_data(flip(bars), sess=sess), tf)
    assert g.i_sig.tolist() == d.i_sig.tolist() and (g.side == -d.side).all() and (g.ext == 999 - d.ext).all()
    return d


# ---------------------------------------------------------------- ca dựng tay (hàng GC M1 = 2 tick, tpp = 1)
def flat(n, p=500, lv=None):
    b = (p, p + 1, p - 1, p)
    return [b + (lv,) if lv else b] * n


def div_bars():
    b = [[500, 501, 499, 500, {500: (5, 5)}] for _ in range(25)]
    b[11] = [500, 510, 499, 505, {505: (5, 25)}]        # đỉnh p1 = 11, CVD +20
    b[15] = [505, 512, 503, 508, {508: (30, 5)}]        # đỉnh p2 = 15 cao hơn, CVD −5; nến tăng, thân mở 505
    b[16] = [508, 509, 503, 504, {504: (5, 5)}]         # đóng dưới 505 nhưng quá sớm (k phải ≥ p2+2)
    b[17] = [506, 509, 505, 507, {507: (5, 5)}]
    b[18] = [507, 508, 503, 504, {504: (5, 5)}]         # xác nhận
    return [tuple(x) for x in b]


def test_div7():
    d = both(trig.div7, div_bars())
    assert len(d) == 1
    r = d.iloc[0]
    assert (r.side, r.i_sig, r.ext, r.p1_i, r.p2_i, r.i_div) == (-1, 18, 512, 11, 15, 17)
    assert (r.h1, r.cvd1, r.cvd2, r.body) == (510, 20, -5, 505)


def test_div7_huy_va_ranh_gioi():
    b = div_bars()
    b[17] = (506, 512, 505, 507, {507: (5, 5)})         # bằng đỉnh: không tính là vượt
    assert both(trig.div7, b).i_sig.tolist() == [18]
    b = div_bars()
    for k in range(17, 22):
        b[k] = (506, 509, 505, 507)                     # không nến nào đóng dưới thân tới p2+6 = 21
    b[22] = (506, 509, 500, 501)
    assert both(trig.div7, b).i_sig.tolist() == [-1]
    b = div_bars()
    b[17] = (506, 509, 505, 507)
    b[18] = (507, 513, 503, 504)                        # nến xác nhận vượt đỉnh ⇒ không có xác nhận
    assert both(trig.div7, b).i_sig.iloc[0] == -1
    # p1 thiếu 10 nến trước cùng phiên ⇒ không phải pivot
    assert len(both(trig.div7, div_bars(), sess=[0] * 2 + [1] * 23)) == 0
    # phiên đổi ngay sau p2+2: vẫn có dòng, không có xác nhận
    assert both(trig.div7, div_bars(), sess=[0] * 18 + [1] * 7).i_sig.tolist() == [-1]


def abs_bars():
    q = {498: (1, 1), 500: (1, 1), 502: (1, 1), 504: (1, 1)}
    b = [(500, 505, 498, 502, q)] * 22
    # A = 22: hàng 490.. ; bid 2 hàng đáy = 80 (TB 40), bid TB mỗi hàng = 100/6
    b.append((500, 501, 490, 492, {490: (50, 0), 492: (30, 5), 494: (10, 5), 496: (5, 5), 498: (3, 5), 500: (2, 5)}))
    b.append((492, 499, 491, 498, {491: (5, 9), 494: (6, 9), 496: (40, 9), 498: (4, 9)}))     # B: bid ở ≤ đáy+2 hàng = 11
    b.append((498, 503, 497, 502, {497: (2, 9), 502: (2, 9)}))                                # đóng 502 > 501
    return b + flat(3, 502)


def test_abs():
    d = both(trig.abs_, abs_bars())
    assert len(d) == 1
    r = d.iloc[0]
    assert (r.side, r.i_sig, r.ext, r.A_i, r.B_i) == (1, 24, 490, 22, 23)
    assert r.abs_ratio == pytest.approx(80 / (2 * 100 / 6)) and r.retest_ratio == pytest.approx(11 / 80)


def test_abs_huy():
    b = abs_bars()
    b[23] = b[23][:2] + (487,) + b[23][3:]              # thủng quá đáy − 1 hàng (488)
    assert len(both(trig.abs_, b)) == 0
    b = abs_bars()
    b[23] = b[23][:2] + (488,) + b[23][3:]              # đúng mép: chưa thủng, ext theo đáy mới
    assert both(trig.abs_, b).ext.tolist() == [488]
    b = abs_bars()
    b[23] = b[23][:4] + ({491: (29, 9), 496: (4, 9)},)  # 29 > 0,35 × 80 = 28
    b[24] = b[24][:4] + ({497: (2, 9), 502: (2, 9)},)
    assert len(both(trig.abs_, b)) == 0


def exh_bars():
    b = flat(21)
    b.append((502, 511, 502, 510, {502: (9, 40), 504: (9, 40), 506: (9, 3), 508: (3, 2), 510: (1, 1)}))
    b.append((509, 511, 504, 505))                      # bằng đỉnh, chưa đóng dưới 502
    b.append((505, 506, 499, 501))                      # xác nhận
    return b + flat(3)


def test_exh():
    d = both(trig.exh, exh_bars())
    assert len(d) == 1
    r = d.iloc[0]
    assert (r.side, r.i_sig, r.ext, r.E_i) == (-1, 23, 511, 21) and r.thin == pytest.approx(2 / 17.2)
    b = exh_bars()
    b[22] = (509, 512, 504, 505)
    assert len(both(trig.exh, b)) == 0
    b = exh_bars()
    b[21] = b[21][:4] + ({**b[21][4], 510: (2, 1)},)    # top_bid = 2
    assert len(both(trig.exh, b)) == 0


def test_trap():
    # tf = 5 ⇒ mỗi nến khung dựng bằng 5 nến M1 giống nhau; hai phiên, đỉnh phiên trước = 520
    five = lambda *x: [x] * 5
    s0 = five(500, 520, 499, 500) + five(500, 501, 499, 500) * 2
    s1 = five(500, 501, 499, 500) * 10 + five(500, 510, 499, 505) + five(500, 509, 499, 500) * 2     # pivot ở nến 10
    s1 += five(505, 512, 504, 511) + five(511, 513, 508, 508) + five(508, 509, 499, 500)             # phá ở nến 13, đóng lại ở 14
    s1 += five(505, 521, 504, 519) + five(500, 501, 499, 500)                                        # phá đỉnh phiên trước, đóng dưới ngay
    d = both(trig.trap, s0 + s1, tf=5, sess=[0] * 15 + [1] * len(s1))
    d = d[d.side == -1]
    M = lambda k: 15 + 5 * k + 4
    assert d.ref_kind.tolist() == ['pivot', 'prev']
    assert d.i_sig.tolist() == [M(14), M(16)] and d.X_i.tolist() == [M(13), M(16)]
    assert d.R.tolist() == [510, 520] and d.ext.tolist() == [513, 521] and d.over.tolist() == [3, 1]


def test_pocl():
    q = {500: (4, 5)}
    b = [(500, 501, 499, 500, q)] * 101
    b += [(500, 504, 498, 503, {500: (4, 24), 503: (1, 1)})] + flat(2)      # dom 24 = 6 × 4, ≥ 3 × 5
    d = both(trig.pocl, b)
    r = d.iloc[0]
    assert len(d) == 1 and (r.side, r.i_sig, r.ext, r.dom, r.oth, r.bar_hi, r.bar_lo) == (1, 101, 498, 24, 4, 504, 498)
    assert len(both(trig.pocl, b[2:])) == 0                                 # mới có 99 nến trước
    b[101] = b[101][:4] + ({500: (4, 23), 503: (1, 1)},)
    assert len(both(trig.pocl, b)) == 0


def stk_bars():
    b = flat(3)
    b.append((500, 506, 500, 506, {500: (1, 9), 502: (1, 9), 504: (1, 9)}))  # vùng 500 … 505
    b.append((506, 512, 505, 511))                      # chạm khi chưa rời vùng: không tính
    b.append((511, 513, 510, 512))                      # rời: đáy 510 > 505 + 4
    b.append((512, 512, 506, 507))
    b.append((507, 508, 505, 506))                      # test lại
    return b + flat(4, 503)


def test_stkr():
    d = both(trig.stkr, stk_bars())
    assert len(d) == 1
    r = d.iloc[0]
    assert (r.side, r.i_sig, r.ext, r.zone_lo, r.zone_hi, r.n_rows, r.age_bars, r.beyond) == (1, 7, 500, 500, 505, 3, 4, False)
    b = stk_bars()
    b[5] = (511, 513, 509, 512)                         # 509 không > 509 ⇒ chưa rời vùng
    assert len(both(trig.stkr, b)) == 0
    b = stk_bars()
    b[4] = (506, 512, 498, 499)                         # đóng dưới mép dưới trước khi test ⇒ huỷ
    assert len(both(trig.stkr, b)) == 0
    far = lambda n: stk_bars()[:6] + [(512, 513, 510, 512)] * n + [(507, 508, 505, 506)]
    assert both(trig.stkr, far(17)).age_bars.tolist() == [20]
    assert len(both(trig.stkr, far(18))) == 0


# ---------------------------------------------------------------- bản viết lại ngây thơ, thẳng theo SPEC, hai phía tách riêng
def naive(D, name, tf):
    """-> tập (side, i_sig, tick ext) với i_sig ≥ 0."""
    T, tpp = data.tfbars(D, tf), D.tpp
    rt = fp.default_row_ticks(D.sym, tf)
    I = lambda x: [int(round(v * tpp)) for v in x]
    o, h, l, c, ss, av, b_ = I(T['o']), I(T['h']), I(T['l']), I(T['c']), T['sess'].tolist(), T['avail'].tolist(), T['b'].tolist()
    vol, m, out = T['v'].tolist(), len(T['o']), set()
    same = lambda *k: all(0 <= x < m for x in k) and len({ss[x] for x in k}) == 1
    rows = []
    for k in range(m):
        d = {}
        for x in range(D.lv_ptr[T['a'][k]], D.lv_ptr[T['b'][k] + 1]):
            p = d.setdefault(int(D.lv_tick[x]) // rt, [0.0, 0.0])
            p[0] += float(D.lv_bid[x]); p[1] += float(D.lv_ask[x])
        rows.append({r: d[r] for r in sorted(d) if sum(d[r]) > 0})

    def emit(side, k, ext):
        if av[k] < D.n and D.sess[av[k]] == ss[k]:
            out.add((side, av[k], ext))

    def is_hi(p):
        return same(p - 10, p, p + 2) and all(h[q] < h[p] for q in range(p - 10, p)) and h[p + 1] <= h[p] and h[p + 2] <= h[p]

    def is_lo(p):
        return same(p - 10, p, p + 2) and all(l[q] > l[p] for q in range(p - 10, p)) and l[p + 1] >= l[p] and l[p + 2] >= l[p]

    if name == 'div7':
        cvd, acc = [], 0
        for i in range(D.n):
            acc = D.delta[i] + (acc if i and D.sess[i] == D.sess[i - 1] else 0)
            cvd.append(acc)
        cvd = [cvd[x] for x in b_]
        H, L = [p for p in range(m) if is_hi(p)], [p for p in range(m) if is_lo(p)]
        for p1, p2 in zip(H, H[1:]):
            if same(p1, p2) and 3 <= p2 - p1 <= 60 and h[p2] > h[p1] and cvd[p2] < cvd[p1]:
                ups = [q for q in (p2, p2 - 1, p2 - 2, p2 - 3) if same(p2, q) and c[q] > o[q]]
                body = o[ups[0]] if ups else min(o[p2], c[p2])
                ks = [k for k in range(p2 + 2, p2 + 7) if same(p2, k) and c[k] < body]
                if ks and max(h[p2 + 1:ks[0] + 1]) <= h[p2]:
                    emit(-1, ks[0], h[p2])
        for p1, p2 in zip(L, L[1:]):
            if same(p1, p2) and 3 <= p2 - p1 <= 60 and l[p2] < l[p1] and cvd[p2] > cvd[p1]:
                dn = [q for q in (p2, p2 - 1, p2 - 2, p2 - 3) if same(p2, q) and c[q] < o[q]]
                body = o[dn[0]] if dn else max(o[p2], c[p2])
                ks = [k for k in range(p2 + 2, p2 + 7) if same(p2, k) and c[k] > body]
                if ks and min(l[p2 + 1:ks[0] + 1]) >= l[p2]:
                    emit(1, ks[0], l[p2])
    if name == 'abs_':
        for A in range(20, m):
            r = rows[A]
            if len(r) < 4 or not same(A - 20, A) or vol[A] < np.median(vol[A - 20:A]):
                continue
            ks, bid, ask = list(r), sum(v[0] for v in r.values()), sum(v[1] for v in r.values())
            b2, a2 = r[ks[0]][0] + r[ks[1]][0], r[ks[-1]][1] + r[ks[-2]][1]
            for side in (1, -1):
                if side == 1 and not (ask - bid < 0 and b2 / 2 >= 2 * bid / len(r)):
                    continue
                if side == -1 and not (ask - bid > 0 and a2 / 2 >= 2 * ask / len(r)):
                    continue
                hit = []
                for B in range(A + 1, A + 4):
                    if not same(A, B):
                        continue
                    if side == 1:
                        ok = l[A] - rt <= l[B] <= l[A] + 2 * rt and sum(v[0] for x, v in rows[B].items() if x <= ks[0] + 2) <= .35 * b2
                        kk = [k for k in range(B, B + 4) if same(A, k) and c[k] > h[A]]
                        ok = ok and kk and min(l[A + 1:kk[0] + 1]) >= l[A] - rt
                    else:
                        ok = h[A] - 2 * rt <= h[B] <= h[A] + rt and sum(v[1] for x, v in rows[B].items() if x >= ks[-1] - 2) <= .35 * a2
                        kk = [k for k in range(B, B + 4) if same(A, k) and c[k] < l[A]]
                        ok = ok and kk and max(h[A + 1:kk[0] + 1]) <= h[A] + rt
                    if ok:
                        hit.append(kk[0])
                if hit:
                    emit(side, hit[0], min(l[A:hit[0] + 1]) if side == 1 else max(h[A:hit[0] + 1]))
    if name == 'exh':
        for E in range(19, m):
            r = rows[E]
            if len(r) < 5 or not same(E - 19, E):
                continue
            v, nr = list(r.values()), len(r)
            bid, ask = sum(x[0] for x in v), sum(x[1] for x in v)
            if h[E] > max(h[E - 19:E]) and ask > 0 and sum(x[1] for x in v[-3:]) / 3 <= .35 * ask / nr and v[-1][0] <= 1:
                ks = [k for k in range(E + 1, E + 5) if same(E, k) and c[k] < l[E]]
                if ks and max(h[E + 1:ks[0] + 1]) <= h[E]:
                    emit(-1, ks[0], h[E])
            if l[E] < min(l[E - 19:E]) and bid > 0 and sum(x[0] for x in v[:3]) / 3 <= .35 * bid / nr and v[0][1] <= 1:
                ks = [k for k in range(E + 1, E + 5) if same(E, k) and c[k] > h[E]]
                if ks and min(l[E + 1:ks[0] + 1]) >= l[E]:
                    emit(1, ks[0], l[E])
    if name == 'trap':
        PH, PL = [p for p in range(m) if is_hi(p)], [p for p in range(m) if is_lo(p)]
        for x in range(m):
            day = [q for q in range(max(0, x - 1500), x) if ss[q] == ss[x]]
            up, dn = [], []
            a = [p for p in PH if p + 2 < x and same(p, x) and max(h[p + 1:x]) <= h[p]]
            z = [p for p in PL if p + 2 < x and same(p, x) and min(l[p + 1:x]) >= l[p]]
            if a and h[x] > h[a[-1]]: up.append(h[a[-1]])
            if z and l[x] < l[z[-1]]: dn.append(l[z[-1]])
            pv = [q for q in range(max(0, x - 3000), x) if ss[q] == ss[x] - 1]
            if pv and D.s_seg[ss[x]] == D.s_seg[ss[x] - 1]:
                R = max(h[q] for q in pv)
                if h[x] > R and all(h[q] <= R for q in day): up.append(R)
                R = min(l[q] for q in pv)
                if l[x] < R and all(l[q] >= R for q in day): dn.append(R)
            for R in up:
                ks = [k for k in range(x, x + 4) if same(x, k) and c[k] < R]
                if ks: emit(-1, ks[0], max(h[x:ks[0] + 1]))
            for R in dn:
                ks = [k for k in range(x, x + 4) if same(x, k) and c[k] > R]
                if ks: emit(1, ks[0], min(l[x:ks[0] + 1]))
    if name == 'pocl':
        F = trig.Frame(D, tf).F                        # ô POC đã kiểm riêng ở test_fp
        pb, pa = F['poc_bid'], F['poc_ask']
        dom = np.maximum(pb, pa)
        for k in range(100, m):
            if same(k - 100, k) and dom[k] >= 6 * min(pb[k], pa[k]) and vol[k] >= 1.5 * vol[k - 1] \
                    and dom[k] >= 3 * np.median(dom[k - 100:k]):
                emit(1 if pa[k] > pb[k] else -1, k, l[k] if pa[k] > pb[k] else h[k])
    if name == 'stkr':
        m1l, m1h = I(D.l), I(D.h)
        for z in range(m):
            r = rows[z]
            iB = [x for x in r if r[x][1] >= 5 and r[x][1] >= 3 * r.get(x - 1, (0, 0))[0]]
            iS = [x for x in r if r[x][0] >= 5 and r[x][0] >= 3 * r.get(x + 1, (0, 0))[1]]
            for side, im in ((1, iB), (-1, iS)):
                runs = []
                for x in im:
                    if runs and runs[-1][-1] == x - 1: runs[-1].append(x)
                    else: runs.append([x])
                if not runs or max(map(len, runs)) < 3 or not (av[z] < D.n and D.sess[av[z]] == ss[z]):
                    continue
                best = [q for q in runs if len(q) == max(map(len, runs))][-1 if side == 1 else 0]
                lo, hi = best[0] * rt, best[-1] * rt + rt - 1
                last = max(k for k in range(z, min(z + 21, m)) if ss[k] == ss[z])
                left = None
                for i in range(av[z], b_[last] + 1):
                    if left is None:
                        if (m1l[i] > hi + 2 * rt) if side == 1 else (m1h[i] < lo - 2 * rt): left = i
                    elif (m1l[i] <= hi) if side == 1 else (m1h[i] >= lo):
                        cl = [c[k] for k in range(z, last + 1) if av[k] < i]
                        if not any((x < lo) if side == 1 else (x > hi) for x in cl):
                            out.add((side, i, lo if side == 1 else hi))
                        break
    return out


@pytest.fixture(scope='module')
def gc40k():
    return dutil.slice_data(data.load('GC'), 250000, 290000)


def key(d, tpp):
    d = d[d.i_sig >= 0]
    return set(zip(d.side.tolist(), d.i_sig.tolist(), np.rint(d.ext * tpp).astype(int).tolist()))


@pytest.mark.parametrize('sym,a,n', [('GC', 250000, 12000), ('NQ', 60000, 8000)])
@pytest.mark.parametrize('f,tf', ALL, ids=IDS)
def test_bang_ban_ngay_tho(sym, a, n, f, tf):
    D = dutil.slice_data(data.load(sym), a, a + n)
    got, ref = key(f(D, tf), D.tpp), naive(D, f.__name__, tf)
    assert got == ref


@pytest.mark.parametrize('f,tf', ALL, ids=IDS)
def test_soi_guong(gc40k, f, tf):
    """Lật giá và đổi bid/ask ⇒ đúng các tín hiệu đó với phía ngược lại."""
    D = gc40k
    C = 99999
    M = dutil.mirror_data(D, C)
    a, b = key(f(D, tf), D.tpp), key(f(M, tf), D.tpp)
    assert len(a) > 0 or f.__name__ in ('abs_', 'pocl')
    assert {(-s, i, C - e) for s, i, e in b} == a


@pytest.mark.parametrize('f,tf', ALL, ids=IDS)
def test_khong_nhin_truoc(gc40k, f, tf):
    """Cắt dữ liệu tại m: mọi tín hiệu có i_sig < m − 10 phải y hệt, đủ mọi cột."""
    D = gc40k
    full = f(D, tf)
    tot = 0
    for m in (7001, 15013, 22222, 29998, 36607):
        cut = f(dutil.slice_data(D, 0, m), tf)
        x = full[(full.i_sig >= 0) & (full.i_sig < m - 10)].reset_index(drop=True)
        y = cut[(cut.i_sig >= 0) & (cut.i_sig < m - 10)].reset_index(drop=True)
        pd.testing.assert_frame_equal(x, y)
        tot += len(x)
        assert cut.i_sig.max() < m if len(cut) else True
    assert tot > 0 or f.__name__ in ('abs_', 'pocl')


@pytest.mark.parametrize('f,tf', ALL, ids=IDS)
def test_du_lieu_sau_i_sig_khong_anh_huong(gc40k, f, tf):
    """Chặt hơn bản cắt có lề 10 nến: cắt ngay sau i_sig (n = i_sig + 1) thì tín hiệu đã phải có mặt."""
    D = gc40k
    d = f(D, tf)
    d = d[d.i_sig >= 0].reset_index(drop=True)
    for r in d.iloc[np.linspace(0, len(d) - 1, min(len(d), 12)).astype(int)].itertuples() if len(d) else []:
        cut = f(dutil.slice_data(D, 0, r.i_sig + 1), tf)
        assert ((cut.i_sig == r.i_sig) & (cut.side == r.side) & (cut.ext == r.ext)).any()


def test_luu_nap_va_gop(gc40k, tmp_path, monkeypatch):
    monkeypatch.setattr(data, 'OUT_DIR', str(tmp_path))
    d = trig.all_triggers(gc40k)
    trig.save(d, 'GC')
    pd.testing.assert_frame_equal(trig.load('GC'), d)
    assert set(zip(d.kind, d.tf)) <= {(f.__name__.strip('_').upper(), tf) for f, tf in ALL}
    ok = d[d.i_sig >= 0]
    assert (gc40k.sess[ok.i_sig] >= 0).all() and set(ok.side) == {1, -1}
