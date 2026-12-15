"""Kiểm engine.py / tab.py (yêu cầu §Kiểm tra bắt buộc). In PASS / FAIL từng ca.

    python test_engine.py            # đủ (gồm dữ liệu thật)
    python test_engine.py --quick    # chỉ dữ liệu dựng tay
"""
import os, sys, time, math, types
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import engine as E

RES = []


def check(name, ok, info=''):
    RES.append((name, bool(ok)))
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, ('  — ' + info) if info else ''))


def close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is b
    a = float(a); b = float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol


def expect(name, ev, exp):
    bad = [(k, ev[k], v) for k, v in exp.items() if not close(ev[k], v)]
    check(name, not bad, 'lệch: ' + ', '.join('%s=%r (cần %r)' % b for b in bad) if bad else '')


# ============================================================================ dữ liệu dựng tay
T0 = int(pd.Timestamp('2026-10-05 14:00', tz='UTC').timestamp())     # 10:00 New York, bội 300 s


def synth(bars, U=10.0):
    """bars: list (l, h) hoặc (o, h, l, c). Một phiên, một seg, U cố định, nến M5 = 5 nến M1 từ nến 0."""
    o, h, l, c = [], [], [], []
    for b in bars:
        if len(b) == 2:
            m = (b[0] + b[1]) / 2; o.append(m); h.append(b[1]); l.append(b[0]); c.append(m)
        else:
            o.append(b[0]); h.append(b[1]); l.append(b[2]); c.append(b[3])
    n = len(bars)
    t = T0 + 60 * np.arange(n)
    key = t // 300
    a = np.flatnonzero(np.r_[True, np.diff(key) != 0]); bb = np.r_[a[1:] - 1, n - 1]
    o, h, l, c = (np.array(x, float) for x in (o, h, l, c))
    D = types.SimpleNamespace(t=t, o=o, h=h, l=l, c=c, seg=np.zeros(n, np.int16), sess=np.zeros(n, np.int32), rth=np.ones(n, bool),
                              s_U=np.array([U]), s_a=np.array([0]), s_b=np.array([n - 1]), s_date=np.array(['2026-10-05']),
                              m5_o=o[a], m5_c=c[bb], m5_a=a, m5_b=bb)
    return D


def run_one(D, ref=100.0, lo=None, hi=None, mode='s25', ik=0, ie=None):
    A = E.prepare(D)
    lo = ref if lo is None else lo; hi = ref if hi is None else hi
    ie = A['n'] - 1 if ie is None else ie
    runs = pd.DataFrame(dict(lid=[0], cid=[0], shift_u=[0.0], mcode=[E.MODES.index(mode)], ref=[ref], lo=[lo], hi=[hi],
                             i_known=[ik], i_exp=[ie], ctl=[0]))
    ev = E.score(A, runs)
    return [r for _, r in ev.iterrows()]


FILL_LOW = [(95, 97)] * 5


def t1():
    # 1a: bật 1 U trước thủng — vùng s25 quanh 100, U 10 ⇒ [97,5; 102,5], lên đạn khi Low ≥ 112,5, thủng khi Low ≤ 96,5
    bars = [(115, 118), (110, 114), (101, 105), (100.5, 108), (103, 113), (110, 115), (96, 104)] + FILL_LOW
    ev = run_one(synth(bars))
    check('1a một sự kiện', len(ev) == 1, 'n=%d' % len(ev))
    expect('1a bật trước thủng', ev[0], dict(i0=2, side=1, E=102.5, F=97.5, W_u=0.5, bnc_05=1, bnc_10=1, bnc_15=0, bnc_20=0, bnc_30=0,
                                             r1=1, r2=2, r3=-1, mfe_u=1.25, depth_u=0.2, brk=1, t_res=2, t_brk=4, turn_ref_u=0.05,
                                             gapthru=0, touch_no=1, prev_brk=0, age_bars=2, away_u=(118 - 102.5) / 10))
    # 1b: thủng trước
    bars = [(115, 118), (101, 104), (96, 104)] + FILL_LOW
    ev = run_one(synth(bars))
    expect('1b thủng trước', ev[0], dict(i0=1, bnc_05=0, bnc_10=0, bnc_30=0, r1=-1, r2=-1, r3=-1, brk=1, t_res=1, t_brk=1, mfe_u=0, depth_u=0.65))
    # 1c: cùng một nến vừa thủng vừa đạt mục tiêu ⇒ thua
    bars = [(115, 118), (101, 104), (96, 140)] + FILL_LOW
    ev = run_one(synth(bars))
    expect('1c cùng nến thủng + mục tiêu ⇒ thua', ev[0], dict(bnc_05=0, bnc_10=0, bnc_30=0, r1=-1, r2=-1, r3=-1, brk=1, mfe_u=0))
    # 1d: nến chạm có High rất cao không tính có lợi
    bars = [(115, 118), (101, 130)] + [(101.5, 104)] * 10
    ev = run_one(synth(bars))
    expect('1d High nến chạm không tính', ev[0], dict(bnc_05=np.nan, bnc_10=np.nan, r1=np.nan, brk=0, mfe_u=0.15, t_res=np.nan, t_brk=np.nan))


def t2():
    # 2a: chưa cách đủ ARM
    ev = run_one(synth([(112, 114), (101, 104)] + FILL_LOW))
    check('2a chưa đủ ARM ⇒ không có sự kiện', len(ev) == 0, 'n=%d' % len(ev))
    # 2b: chạm lại khi chưa lên đạn lại ⇒ không tính; lên đạn lại ⇒ touch_no = 2
    bars = [(115, 118), (101, 105), (104, 108), (105, 111), (101, 104), (113, 116), (110, 113), (102, 106)] + [(103, 106)] * 5
    ev = run_one(synth(bars))
    check('2b số sự kiện = 2', len(ev) == 2, 'n=%d' % len(ev))
    if len(ev) == 2:
        expect('2b lần chạm thứ 2', ev[1], dict(i0=7, side=1, touch_no=2, prev_brk=0, age_bars=7, away_u=(116 - 102.5) / 10))
    # 2c: thủng rồi đổi phía
    bars = [(115, 118), (101, 104), (95, 99), (85, 87), (88, 92), (93, 98)] + [(90, 95)] * 5
    ev = run_one(synth(bars))
    check('2c số sự kiện = 2', len(ev) == 2, 'n=%d' % len(ev))
    if len(ev) == 2:
        expect('2c đổi phía sau thủng', ev[1], dict(i0=5, side=-1, E=97.5, F=102.5, touch_no=2, prev_brk=1, away_u=(97.5 - 85) / 10))
        expect('2c sự kiện 1 thủng', ev[0], dict(brk=1, t_brk=1))
    # 2d: prev_brk không nhìn trước — lần 1 thủng SAU lần chạm 2 ⇒ prev_brk của lần 2 = 0
    bars = [(115, 118), (101, 105), (113, 116), (102, 106), (96, 100)] + FILL_LOW
    ev = run_one(synth(bars))
    ok = len(ev) == 2
    check('2d số sự kiện = 2', ok, 'n=%d' % len(ev))
    if ok:
        expect('2d prev_brk chỉ đếm thủng đã xảy ra', ev[1], dict(i0=3, touch_no=2, prev_brk=0))
        expect('2d lần 1 vẫn thủng (sau đó)', ev[0], dict(brk=1, t_brk=3))


def t3():
    ev = run_one(synth([(115, 118), (96, 97, 95, 96)] + FILL_LOW))
    expect('3a gapthru (hỗ trợ)', ev[0], dict(gapthru=1, gapin=1, bnc_05=0, bnc_30=0, r1=-1, r3=-1, brk=1, cf=0, t_brk=0, c_r1=np.nan))
    ev = run_one(synth([(82, 85), (103, 104, 103, 103.5)] + [(104, 106)] * 5))
    expect('3b gapthru (kháng cự)', ev[0], dict(side=-1, gapthru=1, gapin=1, bnc_10=0, r2=-1, brk=1, cf=0))
    ev = run_one(synth([(115, 118), (101, 101.5, 99, 100)] + [(100, 104)] * 5))
    expect('3c gapin, không gapthru', ev[0], dict(gapthru=0, gapin=1))
    ev = run_one(synth([(115, 118), (104, 105, 102, 103)] + [(100, 104)] * 5))
    expect('3d mở cửa ngoài vùng ⇒ gapin = 0', ev[0], dict(gapthru=0, gapin=0))


def t4():
    ev = run_one(synth([(115, 118), (101, 104), (98, 103), (102, 109)] + [(103, 106)] * 5))
    expect('4a turn_ref âm (hỗ trợ, xuyên qua ref)', ev[0], dict(turn_ref_u=-0.2))
    ev = run_one(synth([(82, 85), (96, 98), (95, 101), (90, 96)] + [(90, 95)] * 5))
    expect('4b turn_ref âm (kháng cự)', ev[0], dict(side=-1, turn_ref_u=-0.1))
    ev = run_one(synth([(82, 85), (96, 98), (87, 95)] + [(90, 95)] * 5))
    expect('4c turn_ref dương (kháng cự)', ev[0], dict(side=-1, turn_ref_u=0.2))
    ev = run_one(synth([(115, 118), (101, 104), (103, 108)] + [(104, 106)] * 5))
    expect('4d chưa quay đầu đủ 1 U ⇒ NaN', ev[0], dict(turn_ref_u=np.nan))


def head5():
    return [(116.5, 118, 115, 116.5)] + [(115.5, 117, 114, 115.5)] * 4 + [(114, 115, 113, 113.5)]   # nến 0..5; lên đạn ở nến 0


def t5():
    # 5a: xác nhận ngay nến M5 chứa i0 (J0 = nến M5 thứ 1: nến M1 5..9); c_r2 thắng
    bars = head5() + [(107, 113, 101, 107), (107, 110, 104, 107), (108, 112, 105, 108), (111, 118, 110, 116),
                      (120, 150, 117, 140), (102, 105, 100, 101)] + [(100, 105)] * 10
    ev = run_one(synth(bars))
    expect('5a xác nhận ở nến chứa i0, c_r2 thắng', ev[0], dict(i0=6, cf=1, c_wait=0, c_risk_u=1.55, c_ext_u=1.35, c_r1=1, c_r2=2, c_r3=-1))
    # 5b: xác nhận ở nến M5 thứ 3 (J0 + 2); c_r2 thua
    bars = head5() + [(103, 106, 101, 103), (102.5, 104, 101.5, 102.5), (102.5, 104, 101.5, 102.5), (102, 103, 99.5, 100),
                      (110, 111, 104, 105), (104, 106, 102, 104), (104, 106, 102, 104), (105, 107, 103, 105), (106, 107, 104, 105),
                      (104, 105, 103, 104), (104, 106, 102, 104), (105, 107, 103, 105), (106, 108, 104, 106), (107, 109, 106, 108),
                      (103, 104, 98.5, 100)] + [(100, 104)] * 5
    ev = run_one(synth(bars))
    expect('5b xác nhận ở nến M5 thứ 3, c_r2 thua', ev[0], dict(cf=1, c_wait=2, c_risk_u=0.9, c_ext_u=0.55, c_r1=-1, c_r2=-1, c_r3=-1))
    # 5c: bị huỷ vì nến M5 đóng dưới F − B·u = 96,5 (dù sau đó có nến đẹp)
    bars = head5() + [(103, 106, 101, 103), (101, 103, 99, 100), (99, 100, 97, 98), (99, 99.5, 96, 96),
                      (100, 104, 99, 103), (103, 106, 102, 105), (105, 108, 104, 107), (107, 109, 106, 108), (108, 111, 107, 110)] + [(108, 110)] * 5
    ev = run_one(synth(bars))
    expect('5c huỷ vì đóng quá F − B·u', ev[0], dict(cf=0, c_wait=np.nan, c_r2=np.nan))
    # 5d / 5e: 12 nến M5 sau J0 không có ⇒ cf = 0; nến xác nhận đúng ở J0 + 12 ⇒ cf = 1, c_wait = 12
    flat = [(101, 102, 100, 101)]
    good = [(101, 102, 100, 101)] * 4 + [(101, 107, 100, 106)]
    base = head5() + [(103, 106, 101, 103)] + flat * 3            # nến 0..9 (J0 = 1 kết thúc ở nến 9)
    bars_d = base + flat * 60 + good + flat * 10                 # J0 + 1 … J0 + 12 phẳng, nến tốt ở J0 + 13
    ev = run_one(synth(bars_d))
    expect('5d hết 12 nến M5 không có ⇒ cf = 0', ev[0], dict(cf=0))
    bars_e = base + flat * 55 + good + flat * 10                 # nến tốt ở J0 + 12
    ev = run_one(synth(bars_e))
    expect('5e xác nhận đúng ở J0 + 12', ev[0], dict(cf=1, c_wait=12))


# ============================================================================ bản Python thuần (chậm, độc lập với lõi numba)
def ref_zone(mode, ref, lo, hi, u):
    if mode in ('s15', 's25', 's50'):
        hw = {'s15': 0.15, 's25': 0.25, 's50': 0.50}[mode] * u
        return ref - hw, ref + hw
    w = hi - lo; cc = (lo + hi) / 2.0
    if w < 0.2 * u:
        return cc - 0.1 * u, cc + 0.1 * u
    if w > 0.8 * u:
        return cc - 0.4 * u, cc + 0.4 * u
    return lo, hi


class RefData:
    def __init__(self, A):
        for k in ('o', 'h', 'l', 'c', 'Ub', 'seg', 'sess', 's_a', 'rth', 'hour', 'm5_o', 'm5_c', 'm5_a', 'm5_b'):
            setattr(self, k, A[k].tolist())
        self.n = A['n']
        seg = A['seg']
        self.seg_end = {}; self.seg_start = {}
        for g in np.unique(seg):
            ix = np.flatnonzero(seg == g); self.seg_start[int(g)] = int(ix[0]); self.seg_end[int(g)] = int(ix[-1])
        self.m5_a_np = A['m5_a']


def ref_run(R, ref, lo, hi, ik, ie, mode):
    o, h, l, c, U = R.o, R.h, R.l, R.c, R.Ub
    evs = []
    armed = False; side = 0; arm_i = -1
    for i in range(ik, ie + 1):
        u = U[i]
        if math.isnan(u):
            armed = False; continue
        zlo, zhi = ref_zone(mode, ref, lo, hi, u)
        if not armed:
            if l[i] - zhi >= u:
                armed, side, arm_i = True, 1, i
            elif zlo - h[i] >= u:
                armed, side, arm_i = True, -1, i
            continue
        hit = l[i] <= zhi if side == 1 else h[i] >= zlo
        if hit:
            pb = sum(1 for e in evs if not math.isnan(e['t_brk']) and e['i0'] + e['t_brk'] <= i - 1)
            evs.append(ref_event(R, i, side, zlo, zhi, u, ref, ik, arm_i, len(evs) + 1, pb))
            armed = False
    return evs


def ref_event(R, i0, side, zlo, zhi, u, ref, ik, arm_i, touch_no, prev_brk):
    o, h, l, c = R.o, R.h, R.l, R.c
    nan = float('nan')
    g = R.seg[i0]; slo = R.seg_start[g]; end = min(i0 + E.HZ, R.seg_end[g])
    if side == 1:
        Ev, Fv = zhi, zlo
        adv = lambda k: Ev - l[k]
        fav = lambda k: h[k] - Ev
    else:
        Ev, Fv = zlo, zhi
        adv = lambda k: h[k] - Ev
        fav = lambda k: Ev - l[k]
    W = zhi - zlo
    e = dict(i0=i0, side=side, u=u, E=Ev, F=Fv, W_u=W / u, touch_no=touch_no, prev_brk=prev_brk, age_bars=i0 - ik,
             rth0=R.rth[i0], hour_ny=R.hour[i0])
    e['gapthru'] = int(h[i0] < zlo) if side == 1 else int(l[i0] > zhi)
    e['gapin'] = int(o[i0] < Ev) if side == 1 else int(o[i0] > Ev)
    e['appr30_u'] = side * (c[i0 - 31] - c[i0 - 1]) / u if i0 - 31 >= slo else nan
    e['appr120_u'] = side * (c[i0 - 121] - c[i0 - 1]) / u if i0 - 121 >= slo else nan
    e['trend1d_u'] = side * (c[i0 - 1] - c[i0 - 1 - 1380]) / u if i0 - 1 - 1380 >= slo else nan
    e['trend5d_u'] = side * (c[i0 - 1] - c[i0 - 1 - 6900]) / u if i0 - 1 - 6900 >= slo else nan
    if side == 1:
        e['away_u'] = (max(h[arm_i:i0]) - Ev) / u
    else:
        e['away_u'] = (Ev - min(l[arm_i:i0])) / u
    sa = R.s_a[R.sess[i0]]
    e['sesspos'] = nan
    if i0 - sa >= 5:
        sl = min(l[sa:i0]); sh = max(h[sa:i0])
        if sh > sl: e['sesspos'] = (ref - sl) / (sh - sl)
    # quay đầu
    e['turn_ref_u'] = nan
    if side == 1:
        m = l[i0]; im = i0
        for k in range(i0, end + 1):
            if l[k] < m: m = l[k]; im = k
            elif k > im and h[k] - m >= u: e['turn_ref_u'] = (m - ref) / u; break
    else:
        M = h[i0]; im = i0
        for k in range(i0, end + 1):
            if h[k] > M: M = h[k]; im = k
            elif k > im and M - l[k] >= u: e['turn_ref_u'] = (ref - M) / u; break
    names_b = ['bnc_05', 'bnc_10', 'bnc_15', 'bnc_20', 'bnc_30']
    for k in names_b + ['r1', 'r2', 'r3', 'c_wait', 'c_risk_u', 'c_ext_u', 'c_r1', 'c_r2', 'c_r3', 't_brk', 't_res']:
        e[k] = nan
    if e['gapthru']:
        for k in names_b: e[k] = 0
        for k in ('r1', 'r2', 'r3'): e[k] = -1
        e.update(mfe_u=0.0, depth_u=adv(i0) / u, brk=1, t_res=0, t_brk=0, cf=0)
        return e
    R0 = W + E.B * u
    mfe = 0.0; depth = 0.0; k1 = None; kb = None
    for k in range(i0, end + 1):
        a = adv(k)
        if a >= R0:
            kb = k
            if k1 is None: depth = max(depth, a)
            break
        if k > i0:
            f = fav(k)
            mfe = max(mfe, f)
            for T, nm in zip(E.TG, names_b):
                if math.isnan(e[nm]) and f >= T * u: e[nm] = 1
            for q in (1, 2, 3):
                if math.isnan(e['r%d' % q]) and f >= q * R0: e['r%d' % q] = q
            if k1 is None and f >= 1.0 * u:
                k1 = k
        if k1 is None: depth = max(depth, a)
    if kb is not None:
        for nm in names_b:
            if math.isnan(e[nm]): e[nm] = 0
        for q in (1, 2, 3):
            if math.isnan(e['r%d' % q]): e['r%d' % q] = -1
    e['mfe_u'] = mfe / u; e['depth_u'] = depth / u
    e['brk'] = int(kb is not None)
    e['t_brk'] = (kb - i0) if kb is not None else nan
    firsts = [x for x in (k1, kb) if x is not None]
    e['t_res'] = (min(firsts) - i0) if firsts else nan
    # xác nhận M5
    e['cf'] = 0
    J0 = int(np.searchsorted(R.m5_a_np, i0, side='right') - 1)
    low_since = None
    for J in range(J0, J0 + E.CONF_N + 1):
        if J >= len(R.m5_a) or R.seg[R.m5_a[J]] != g: break
        a, b = max(i0, R.m5_a[J]), R.m5_b[J]
        if side == 1:
            ext = min(l[a:b + 1]); low_since = ext if low_since is None else min(low_since, ext)
            if R.m5_c[J] < Fv - E.B * u: break
            ok = ext <= Ev and R.m5_c[J] > Ev and R.m5_c[J] > R.m5_o[J]
        else:
            ext = max(h[a:b + 1]); low_since = ext if low_since is None else max(low_since, ext)
            if R.m5_c[J] > Fv + E.B * u: break
            ok = ext >= Ev and R.m5_c[J] < Ev and R.m5_c[J] < R.m5_o[J]
        if ok:
            ce = R.m5_c[J]
            cs = low_since - 0.05 * u if side == 1 else low_since + 0.05 * u
            risk = ce - cs if side == 1 else cs - ce
            e.update(cf=1, c_wait=J - J0, c_risk_u=risk / u, c_ext_u=(ce - Ev) / u if side == 1 else (Ev - ce) / u)
            en2 = min(b + E.HZ, R.seg_end[g])
            for k in range(b + 1, en2 + 1):
                stop = l[k] <= cs if side == 1 else h[k] >= cs
                if stop:
                    for q in (1, 2, 3):
                        if math.isnan(e['c_r%d' % q]): e['c_r%d' % q] = -1
                    break
                for q in (1, 2, 3):
                    hit = h[k] >= ce + q * risk if side == 1 else l[k] <= ce - q * risk
                    if math.isnan(e['c_r%d' % q]) and hit: e['c_r%d' % q] = q
                if not math.isnan(e['c_r3']): break
            break
    return e


CMP_COLS = [k for k in E.COLS[:E.FB0] if k != 'run']      # cột Fail Break do test_failbreak.py kiểm


# ============================================================================ dữ liệu thật
def real_setup():
    import lib
    D = lib.load(); A = E.prepare(D)
    lv = E.load_levels(['S', 'V', 'R', 'C'], lib.CACHE)
    lv = lv[np.isfinite(A['Ub'][lv.i_known.values])].reset_index(drop=True)
    return D, A, lv


def t6(D, A, lv, ncut=12, seed=3):
    """Không nhìn trước: cắt mảng tại i0 − 1 (giữ nến 0 … i0 − 1) rồi chạy lại."""
    rng = np.random.default_rng(seed)
    sub = lv.iloc[rng.choice(len(lv), 600, replace=False)]
    runs = E.build_runs(A, sub)
    ev = E.score(A, runs)
    ctx = ['side', 'u', 'E', 'F', 'W_u', 'gapthru', 'gapin', 'touch_no', 'prev_brk', 'age_bars', 'rth0', 'hour_ny', 'appr30_u', 'appr120_u',
           'away_u', 'trend1d_u', 'trend5d_u', 'sesspos']
    cuts = np.sort(rng.choice(ev.i0.values[ev.i0.values > 2000], ncut, replace=False))
    allok = True; tot = 0; info = []
    for cut in cuts:
        cut = int(cut)                                      # giữ nến 0 … cut − 1 (cut = i0 của một sự kiện ⇒ cắt tại i0 − 1)
        Dc = truncate(D, cut)
        Ac = E.prepare(Dc)
        rc = runs[runs.i_known < cut].copy(); rc['i_exp'] = np.minimum(rc.i_exp, cut - 1)
        evc = E.score(Ac, rc.reset_index(drop=True))
        a = ev[ev.i0 < cut].sort_values(['lid', 'cid', 'mode', 'i0']).reset_index(drop=True)
        b = evc.sort_values(['lid', 'cid', 'mode', 'i0']).reset_index(drop=True)
        k = ['lid', 'cid', 'mode', 'i0', 'side']
        same_set = len(a) == len(b) and (a[k].astype(str).values == b[k].astype(str).values).all()
        same_ctx = same_set and all(np.array_equal(a[c].values.astype(float), b[c].values.astype(float), equal_nan=True) for c in ctx)
        allok &= bool(same_set and same_ctx); tot += len(a)
        if not (same_set and same_ctx): info.append('cut %d: tập %s, bối cảnh %s (%d vs %d)' % (cut, same_set, same_ctx, len(a), len(b)))
    check('6 không nhìn trước (%d điểm cắt, %d sự kiện trước điểm cắt)' % (len(cuts), tot), allok, '; '.join(info))


def truncate(D, cut):
    k = types.SimpleNamespace()
    for f in ('t', 'o', 'h', 'l', 'c', 'seg', 'sess', 'rth'):
        setattr(k, f, getattr(D, f)[:cut])
    ns = int(D.sess[cut - 1]) + 1
    k.s_U = D.s_U[:ns]; k.s_a = D.s_a[:ns]; k.s_b = np.minimum(D.s_b[:ns], cut - 1); k.s_date = D.s_date[:ns]
    m = D.m5_a < cut
    k.m5_a = D.m5_a[m]; k.m5_b = np.minimum(D.m5_b[m], cut - 1); k.m5_o = D.m5_o[m]
    k.m5_c = D.c[k.m5_b]                                    # nến M5 cuối bị cắt dở: đóng = close nến M1 cuối còn lại
    return k


def t7(D, A, lv, nlev=320, seed=11):
    rng = np.random.default_rng(seed)
    # lấy đều các họ, ưu tiên mốc dạng dải để mode nat có đủ ca
    sub = lv.iloc[rng.choice(len(lv), nlev, replace=False)]
    runs = E.build_runs(A, sub)
    runs = runs[runs.cid <= 2].reset_index(drop=True)       # thật + 2 bản dời đầu
    t0 = time.time(); ev = E.score(A, runs); tn = time.time() - t0
    R = RefData(A)
    t0 = time.time()
    rows = []
    for rid, r in enumerate(runs.itertuples(index=False)):
        for e in ref_run(R, r.ref, r.lo, r.hi, int(r.i_known), int(min(r.i_exp, A['n'] - 1)), E.MODES[r.mcode]):
            e['run'] = rid; rows.append(e)
    tr = time.time() - t0
    ref = pd.DataFrame(rows)
    ok_n = len(ref) == len(ev)
    bad = {}
    if ok_n:
        ref = ref.sort_values(['run', 'i0']).reset_index(drop=True)
        evs = ev.sort_values(['run', 'i0']).reset_index(drop=True)
        for k in CMP_COLS:
            x = evs[k].values.astype(float); y = ref[k].values.astype(float)
            eq = (x == y) | (np.isnan(x) & np.isnan(y))
            if not eq.all():
                bad[k] = int((~eq).sum())
    modes = runs.mcode.map(lambda m: E.MODES[m]).value_counts().to_dict()
    check('7 khớp bản Python thuần (%d mốc, %d run %s, %d sự kiện, %d cột; numba %.1fs, Python %.1fs)'
          % (nlev, len(runs), modes, len(ev), len(CMP_COLS), tn, tr), ok_n and not bad,
          ('số sự kiện %d vs %d' % (len(ev), len(ref))) if not ok_n else ('cột lệch: %s' % bad if bad else ''))
    by_fam = sub.fam.value_counts().to_dict()
    print('      mốc theo họ: %s; sự kiện theo mode: %s; cf=1: %d; gapthru: %d' % (by_fam, ev['mode'].value_counts().to_dict(), int(ev.cf.sum()), int(ev.gapthru.sum())))


def t8(A, lv):
    r1 = E.build_runs(A, lv); r2 = E.build_runs(A, lv)
    same = r1.equals(r2)
    c = r1[r1.ctl == 1]
    rng_ok = bool(((c.shift_u.abs() >= 0.75) & (c.shift_u.abs() <= 4.0)).all())
    Uk = A['Ub'][c.i_known.values]
    base = r1[r1.ctl == 0].drop_duplicates('lid').set_index('lid')
    d = c.ref.values - base.ref.reindex(c.lid.values).values
    exp = np.round(c.shift_u.values * Uk / 0.25) * 0.25
    shift_ok = np.allclose(d, exp) and np.allclose(c.hi.values - c.lo.values, base.hi.reindex(c.lid.values).values - base.lo.reindex(c.lid.values).values)
    ncl = c.groupby(['lid', 'mcode']).size()
    check('8 đối chứng tất định + |shift_u| ∈ [0,75; 4,0] + dời đúng (%d bản dời, min |shift| %.3f, max %.3f, tỉ lệ dấu + %.2f)'
          % (len(c), c.shift_u.abs().min(), c.shift_u.abs().max(), (c.shift_u > 0).mean()),
          same and rng_ok and shift_ok and (ncl == E.K_CTL).all(), '' if same else 'hai lần chạy khác nhau')


def t9():
    import tab
    # 3 ngày; thật: bnc_10 = [1,0,1 | 1 | 0,NaN], đối chứng: [0,0 | 1,0 | 0]
    ev = pd.DataFrame(dict(
        date=['2026-09-01'] * 5 + ['2026-09-02'] * 3 + ['2026-10-20'] * 3,
        ctl=[0, 0, 0, 1, 1, 0, 1, 1, 0, 0, 1],
        bnc_10=[1, 0, 1, 0, 0, 1, 1, 0, 0, np.nan, 0],
        r2=[2, -1, 2, -1, -1, 2, 2, -1, -1, -1, -1], g=['a'] * 11))
    t = tab.cmp(ev, by='g', metrics=('bnc_10', 'r2'), split=False, nboot=2000, seed=1)
    r = t.iloc[0]
    exp_r = 3 / 5; exp_c = 1 / 5
    ok = close(r.bnc_10_real, exp_r) and close(r.bnc_10_ctl, exp_c) and close(r.bnc_10_d, exp_r - exp_c) and r.n_real == 6 and r.n_ctl == 5
    ok &= close(r.r2_real, (2 - 1 + 2 + 2 - 1 - 1) / 6) and close(r.r2_ctl, (-1 - 1 + 2 - 1 - 1) / 5)
    ok &= r.bnc_10_lo <= r.bnc_10_d <= r.bnc_10_hi and r.r2_lo <= r.r2_d <= r.r2_hi
    check('9a tab.cmp trung bình đúng, khoảng chứa Δ', ok,
          'bnc_10 %.3f/%.3f Δ %.3f [%.3f, %.3f]; r2 Δ %.3f [%.3f, %.3f]' % (r.bnc_10_real, r.bnc_10_ctl, r.bnc_10_d, r.bnc_10_lo, r.bnc_10_hi, r.r2_d, r.r2_lo, r.r2_hi))
    t2 = tab.cmp(ev, metrics=('bnc_10',), split=True, nboot=500)
    tr = t2[t2.half == 'TRAIN'].iloc[0]; te = t2[t2.half == 'TEST'].iloc[0]
    ok2 = close(tr.bnc_10_real, 3 / 4) and close(tr.bnc_10_ctl, 1 / 4) and close(te.bnc_10_real, 0) and close(te.bnc_10_ctl, 0) and tr.n_real == 4 and te.n_real == 2
    check('9b tab.cmp tách TRAIN / TEST', ok2)
    # lấy mẫu lại theo khối ngày: một ngày duy nhất ⇒ khoảng suy biến về đúng Δ
    one = ev[ev.date == '2026-09-01']
    t3 = tab.cmp(one, metrics=('bnc_10',), split=False, nboot=200).iloc[0]
    check('9c một ngày ⇒ khoảng = Δ (bốc theo ngày, không theo dòng)', close(t3.bnc_10_lo, t3.bnc_10_d) and close(t3.bnc_10_hi, t3.bnc_10_d))
    lids = [5]
    ev2 = pd.DataFrame(dict(date=['2026-09-01'] * 4, ctl=[0, 1, 1, 0], lid=[5, 5, 5, 6], parent=[5, 5, 5, 6], bnc_10=[1, 0, 1, 0]))
    t4 = tab.cmp_parent(ev2, lids, metrics=('bnc_10',), split=False, nboot=50).iloc[0]
    check('9d cmp_parent', t4.n_real == 1 and t4.n_ctl == 2 and close(t4.bnc_10_real, 1) and close(t4.bnc_10_ctl, 0.5))


if __name__ == '__main__':
    quick = '--quick' in sys.argv
    t1(); t2(); t3(); t4(); t5(); t9()
    if not quick:
        D, A, lv = real_setup()
        print('      dữ liệu thật: %d mốc (%s)' % (len(lv), lv.fam.value_counts().to_dict()))
        t8(A, lv)
        t6(D, A, lv)
        t7(D, A, lv)
    nf = sum(1 for _, ok in RES if not ok)
    print('\n%s: %d/%d ca PASS' % ('TẤT CẢ PASS' if nf == 0 else 'CÓ FAIL', len(RES) - nf, len(RES)))
    sys.exit(1 if nf else 0)
