"""Kiểm phần Fail Break của engine.py (KE-HOACH-FAILBREAK.md §6). In PASS / FAIL từng ca.

    python test_failbreak.py            # đủ (gồm dữ liệu thật: khớp bản Python thuần)
    python test_failbreak.py --quick    # chỉ dữ liệu dựng tay

Chart dựng tay: mỗi số trong danh sách là một điểm giá; nến M1 thứ k đi từ điểm k−1 tới điểm k
(o = điểm trước, c = điểm này) ⇒ giá liền mạch, không tự tạo khoảng trống. Một tuple (o, h, l, c) là nến M1 viết sẵn.
Nhóm 5 điểm = một nến M5. Ca kháng cự: U = 10, s25 quanh 102,5 ⇒ vùng [100; 105], E = 100, F = 105.
"""
import os, sys, math, types
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import engine as E
import test_engine as TE

RES = []
FBC = E.COLS[E.FB0:]


def check(name, ok, info=''):
    RES.append((name, bool(ok)))
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', name, ('  — ' + info) if info else ''))


def expect(name, ev, exp):
    bad = [(k, ev[k], v) for k, v in exp.items() if not TE.close(ev[k], v)]
    check(name, not bad, 'lệch: ' + ', '.join('%s=%r (cần %r)' % b for b in bad) if bad else '')


def path(groups):
    """groups: list các nhóm 5 phần tử (số hoặc tuple o,h,l,c) -> list nến (o, h, l, c)."""
    bars = []
    prev = None
    for g in groups:
        assert len(g) == 5, g
        for p in g:
            if isinstance(p, tuple):
                bars.append(p); prev = p[3]
            else:
                q = p if prev is None else prev
                bars.append((q, max(q, p), min(q, p), p)); prev = p
    return bars


def run(groups, ref=102.5, mode='s25', seg=None):
    D = TE.synth(path(groups))
    if seg is not None:
        D.seg = np.asarray(seg, np.int16)
    return TE.run_one(D, ref=ref, mode=mode)


def mirror(groups):
    out = []
    for g in groups:
        out.append([(200 - p[0], 200 - p[2], 200 - p[1], 200 - p[3]) if isinstance(p, tuple) else 200 - p for p in g])
    return out


def ev_derived(e):
    b = e['bnc_10']
    react = np.nan if b != b else (1.0 if b == 1 else e['fb_10'])
    return react


ARM = [88] * 5
CASES = {}


def hand():
    # 1 — ảnh 1: râu lên 103 rồi rơi 89
    g = [ARM, [95, 103, 97, 92, 89], [89] * 5]
    CASES['1'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('1 râu chạm rồi rơi ⇒ bật, không fail break', e, dict(bnc_10=1, brk=0, fb=0, fb_10=0, home_10=1, fbE=0))
    check('1 react_10 = 1', ev_derived(e) == 1)

    # 2 — ảnh 2: nến chạm cũng là nến phá, đóng 108; 109; 108; quay lại 103; 101–104; rơi 85; lên 112
    g = [ARM, [95, 108, 108, 108, 108], [111, 109, 110, 109, 109], [111, 108, 109, 108, 108], [106, 104, 103, 103, 103],
         [102, 104, 101, 103, 102], [101, 104, 102, 103, 102], [103, 101, 104, 102, 102],
         [95, 90, 85, 85, 85], [95, 100, 105, 110, 112], [112] * 5]
    CASES['2'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('2 Fail Break kiểu ảnh 2', e, dict(i0=6, t_brk=0, bnc_10=0, fb=1, fb_wait=3, fb_acc=3, fb_ext_u=0.6, fb_ent_u=0.2, fb_risk_u=0.85,
                                             fb_10=1, fb_20=0, fb_r1=1, fb_r2=2, fb_r3=-1, home_10=1, fbE=1, fbE_10=1))
    check('2 react_10 = 1', ev_derived(e) == 1)

    # 3 — ảnh 3, s50 (vùng [97,5; 107,5]): 6 nến M5 trong 99–106, đóng 109 / 110 / 109 (đỉnh 112), đóng 104, sập 85
    g = [[85] * 5, [92, 99, 101, 100, 102], [104, 106, 103, 100, 101], [99, 102, 105, 103, 104], [106, 104, 100, 99, 101],
         [103, 105, 102, 104, 105], [106, 103, 101, 104, 103],
         [106, 109, 108, 109, 109], [112, 110, 111, 110, 110], [111, 109, 110, 109, 109], [107, 105, 104, 104, 104],
         [100, 95, 90, 85, 85], [85] * 5]
    CASES['3'] = (g, 102.5, 's50')
    e = run(g, mode='s50')[0]
    expect('3 Fail Break kiểu ảnh 3 (s50)', e, dict(E=97.5, F=107.5, bnc_10=0, fb=1, fb_wait=3, fb_acc=3, fb_10=1, home_10=1))
    check('3 react_10 = 1', ev_derived(e) == 1)

    # 4 — phá thật
    g = [ARM, [95, 108, 108, 108, 108], [110, 112, 114, 116, 116], [116] * 5]
    CASES['4'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('4 phá thật ⇒ Break thành công', e, dict(bnc_10=0, fb=0, fb_10=0, home_10=0, fbE=0))
    check('4 react_10 = 0, bk_10 = 1', ev_derived(e) == 0 and 1 - e['home_10'] == 1)

    # 5 — quay lại rồi dính dừng lỗ, sau đó mới sập
    g = [ARM, [95, 109, 107, 105, 104], [106, 110, 108, 106, 105], [100, 95, 89, 89, 89], [89] * 5]
    CASES['5'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('5 quay lại rồi dính dừng lỗ', e, dict(fb=1, fb_wait=0, fb_acc=0, fb_10=0, fb_20=0, fb_r1=-1, fb_r2=-1, fb_r3=-1, home_10=1))
    check('5 react_10 = 0, home_10 = 1', ev_derived(e) == 0)

    # 6 — Break đủ 1 U rồi mới quay lại
    g = [ARM, [95, 108, 112, 115.5, 110], [105, 103, 103, 103, 103], [95, 90, 85, 85, 85], [85] * 5]
    CASES['6'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('6 Break đủ rồi mới quay lại ⇒ không tính', e, dict(fb=0, home_10=0))

    # 7 — râu quét
    g = [ARM, [95, 106.5, 104, 103, 102], [95, 90, 85, 85, 85], [85] * 5]
    CASES['7'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('7 râu quét', e, dict(fb=1, fb_wait=0, fb_acc=0, fb_ext_u=0.15, fb_10=1))

    # 8 — biên N_RC
    br = [95, 107, 107, 107, 107]
    ret = [106, 104, 103, 103, 103]
    e = run([ARM, br] + [[107] * 5] * 11 + [ret, [95, 90, 85, 85, 85]])[0]
    expect('8a quay lại ở Jb + 12 ⇒ có', e, dict(fb=1, fb_wait=12))
    e = run([ARM, br] + [[107] * 5] * 12 + [ret, [95, 90, 85, 85, 85]])[0]
    expect('8b quay lại ở Jb + 13 ⇒ không', e, dict(fb=0, fb_10=0))

    # 9 — bật 1 U trước, sau đó mới phá rồi quay lại
    g = [ARM, [95, 103, 95, 89, 89], [95, 100, 108, 108, 108], [104] * 5, [95, 90, 85, 85, 85]]
    CASES['9'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('9 bật trước ⇒ không phải PHÁ', e, dict(bnc_10=1, fb=0))
    check('9 react_10 = 1', ev_derived(e) == 1)

    # 10 — biên giá
    tail = [[95, 90, 85, 85, 85], [85] * 5]
    e = run([ARM, [95, 106, 103, 103, 103]] + tail)[0]
    expect('10a đỉnh 106,00 là phá', e, dict(bnc_10=0, fb=1))
    e = run([ARM, [95, 105.75, 103, 103, 103]] + tail)[0]
    expect('10b đỉnh 105,75 không phá', e, dict(bnc_10=1, fb=0))
    e = run([ARM, [95, 108, 106, 105, 105], [104, 104, 104, 104, 104.75]] + tail)[0]
    expect('10c đóng 105,00 không là quay lại, 104,75 là có', e, dict(fb=1, fb_wait=1))
    e = run([ARM, [95, 109, 107, 105, 104], [106, 109.5, 105, 104, 104]] + tail)[0]
    expect('10d chạm đúng dừng lỗ là thua', e, dict(fb=1, fb_risk_u=0.55, fb_r1=-1, fb_10=0))
    e = run([ARM, [95, 109, 107, 105, 104], [(104, 109.5, 80, 80), 80, 80, 80, 80]] + tail)[0]
    expect('10e một nến vừa dừng lỗ vừa đích ⇒ thua', e, dict(fb=1, fb_r1=-1, fb_r3=-1, fb_10=0, fb_20=0))

    # 11 — segment / hết dữ liệu
    g = [ARM, [95, 108, 108, 108, 108], [108] * 5, [103] * 5, [95, 90, 85, 85, 85]]
    n = 25
    seg = [0] * 15 + [1] * (n - 15)
    e = run(g, seg=seg)[0]
    expect('11a chỗ hở giữa nến phá và nến quay lại ⇒ NaN', e, dict(bnc_10=0, fb=np.nan, fb_10=np.nan, fbE=np.nan))
    e = run([ARM, [95, 108, 108, 108, 108], [104] * 5, [103] * 5])[0]
    expect('11b quay lại nhưng hết dữ liệu chưa ngã ngũ', e, dict(fb=1, fb_10=np.nan, fb_r1=np.nan, fb_r3=np.nan, home_10=np.nan))

    # 12 — đích đạt trong chính nến quay lại
    e = run([ARM, [95, 108, 95, 88, 95], [95] * 5])[0]
    expect('12 đích 1 U trong nến quay lại ⇒ fb_10 = 1', e, dict(bnc_10=0, fb=1, fb_wait=0, fb_10=1))

    # 13 — gapthru
    g = [ARM, [(106, 107, 106, 107), 107, 104, 103, 103], [95, 90, 85, 85, 85], [85] * 5]
    CASES['13'] = (g, 102.5, 's25')
    e = run(g)[0]
    expect('13 gapthru rồi quay lại', e, dict(gapthru=1, t_brk=0, bnc_10=0, fb=1, fb_wait=0, fb_10=1))

    # 14 — gương: hỗ trợ
    allok = True; info = []
    for name in ('1', '2', '3', '4', '5', '6', '7', '13'):
        g, ref, mode = CASES[name]
        a = run(g, ref=ref, mode=mode)[0]
        b = run(mirror(g), ref=200 - ref, mode=mode)[0]
        bad = [k for k in FBC if not TE.close(a[k], b[k], 1e-9)]
        if b['side'] != -a['side']: bad.append('side')
        if bad: allok = False; info.append('%s: %s' % (name, bad))
    check('14 lật gương thành hỗ trợ ⇒ mọi cột Fail Break giống hệt', allok, '; '.join(info))

    # 15 — không nhìn trước (ca 2: Jr = nến M5 thứ 4, kết thúc ở nến M1 24)
    g, ref, mode = CASES['2']
    a = run(g)[0]
    g2 = g[:5] + [[106, 112, 118, 120, 125]] * 6
    b = run(g2)[0]
    k15 = ['fb', 'fb_wait', 'fb_acc', 'fb_ext_u', 'fb_ent_u', 'fb_risk_u']
    bad = [k for k in k15 if not TE.close(a[k], b[k])]
    check('15a đổi dữ liệu sau nến quay lại ⇒ cột vào lệnh không đổi', not bad, str(bad))
    g3 = g[:10] + [[150, 60, 150, 60, 150]] * 3            # sau khi dính dừng lỗ (nến M5 thứ 9) mọi thứ đã ngã ngũ
    b = run(g3)[0]
    bad = [k for k in FBC + ['bnc_10', 'brk', 't_brk'] if not TE.close(a[k], b[k])]
    check('15b đổi dữ liệu sau khi ngã ngũ ⇒ cột Fail Break không đổi', not bad, str(bad))


# ============================================================================ bản Python thuần (không lật giá, rẽ nhánh theo phía)
def ref_fb_one(R, e, useE, kb):
    nan = float('nan')
    side = e['side']; Ev = e['E']; Fv = e['F']; u = e['u']; i0 = e['i0']
    h, l = R.h, R.l
    g = R.seg[i0]
    m5_a, m5_b, m5_c = R.m5_a, R.m5_b, R.m5_c
    m5_of = lambda k: int(np.searchsorted(R.m5_a_np, k, side='right') - 1)
    thr = Ev if useE else Fv
    if side == 1:
        X = min(l[i0:kb]) if kb > i0 else float('inf')
    else:
        X = max(h[i0:kb]) if kb > i0 else -float('inf')
    Jb = m5_of(kb); fin1 = fin2 = False; Jr = None
    NA = dict(fb=nan, fb_wait=nan, fb_acc=nan, fb_ext_u=nan, fb_ent_u=nan, fb_risk_u=nan, fb_10=nan, fb_20=nan, fb_r1=nan, fb_r2=nan, fb_r3=nan)
    ZERO = dict(NA, fb=0.0, fb_10=0.0, fb_20=0.0)
    for J in range(Jb, Jb + E.N_RC + 1):
        if J >= len(m5_a) or R.seg[m5_a[J]] != g:
            return NA
        for k in range((kb if J == Jb else m5_a[J]), m5_b[J] + 1):
            if side == 1:
                if l[k] <= Fv - E.BK * u: return ZERO
                X = min(X, l[k])
                if k > kb:
                    fin1 |= h[k] >= Ev + 1.0 * u; fin2 |= h[k] >= Ev + 2.0 * u
            else:
                if h[k] >= Fv + E.BK * u: return ZERO
                X = max(X, h[k])
                if k > kb:
                    fin1 |= l[k] <= Ev - 1.0 * u; fin2 |= l[k] <= Ev - 2.0 * u
        if (m5_c[J] > thr) if side == 1 else (m5_c[J] < thr):
            Jr = J; break
    if Jr is None:
        return ZERO
    P = m5_c[Jr]
    if side == 1:
        S = X - E.FB_PAD * u; Rk = P - S
        acc = sum(1 for J in range(m5_of(i0), Jr) if m5_c[J] < Fv)
        ext = (Fv - X) / u; ent = (P - Fv) / u
    else:
        S = X + E.FB_PAD * u; Rk = S - P
        acc = sum(1 for J in range(m5_of(i0), Jr) if m5_c[J] > Fv)
        ext = (X - Fv) / u; ent = (Fv - P) / u
    r = [nan, nan, nan]; f = [1.0 if fin1 else nan, 1.0 if fin2 else nan]
    for k in range(m5_b[Jr] + 1, min(m5_b[Jr] + E.HZ, R.seg_end[g]) + 1):
        stop = l[k] <= S if side == 1 else h[k] >= S
        if stop:
            r = [-1.0 if math.isnan(x) else x for x in r]; f = [0.0 if math.isnan(x) else x for x in f]
            break
        for q in range(3):
            hit = h[k] >= P + (q + 1.0) * Rk if side == 1 else l[k] <= P - (q + 1.0) * Rk
            if math.isnan(r[q]) and hit: r[q] = q + 1.0
        for T in range(2):
            hit = h[k] >= Ev + (T + 1.0) * u if side == 1 else l[k] <= Ev - (T + 1.0) * u
            if math.isnan(f[T]) and hit: f[T] = 1.0
        if not math.isnan(r[2]) and not math.isnan(f[1]):
            break
    return dict(fb=1.0, fb_wait=float(Jr - Jb), fb_acc=float(acc), fb_ext_u=ext, fb_ent_u=ent, fb_risk_u=Rk / u,
                fb_10=f[0], fb_20=f[1], fb_r1=r[0], fb_r2=r[1], fb_r3=r[2])


def ref_fb(R, e):
    nan = float('nan')
    side = e['side']; Ev = e['E']; Fv = e['F']; u = e['u']; i0 = e['i0']
    g = R.seg[i0]
    home = nan
    for k in range(i0, min(i0 + E.HZ_HOME, R.seg_end[g]) + 1):
        if side == 1:
            if R.l[k] <= Fv - E.BK * u: home = 0.0; break
            if k > i0 and R.h[k] >= Ev + 1.0 * u: home = 1.0; break
        else:
            if R.h[k] >= Fv + E.BK * u: home = 0.0; break
            if k > i0 and R.l[k] <= Ev - 1.0 * u: home = 1.0; break
    out = {k: nan for k in FBC}
    out['home_10'] = home
    b = e['bnc_10']
    if math.isnan(b):
        return out
    if b == 1:
        out.update(fb=0.0, fb_10=0.0, fb_20=0.0, fbE=0.0, fbE_10=0.0)
        return out
    kb = i0 + int(e['t_brk'])
    out.update(ref_fb_one(R, e, False, kb))
    q = ref_fb_one(R, e, True, kb)
    out.update(fbE=q['fb'], fbE_10=q['fb_10'], fbE_r2=q['fb_r2'], fbE_risk_u=q['fb_risk_u'])
    return out


def t16(A, lv, nlev=400, seed=17):
    rng = np.random.default_rng(seed)
    sub = lv.iloc[rng.choice(len(lv), nlev, replace=False)]
    runs = E.build_runs(A, sub, modes=('s25', 's50'))
    runs = runs[runs.cid <= 2].reset_index(drop=True)
    ev = E.score(A, runs)
    R = TE.RefData(A)
    rows = []
    for rid, r in enumerate(runs.itertuples(index=False)):
        for e in TE.ref_run(R, r.ref, r.lo, r.hi, int(r.i_known), int(min(r.i_exp, A['n'] - 1)), E.MODES[r.mcode]):
            d = ref_fb(R, e); d['run'] = rid; d['i0'] = e['i0']; rows.append(d)
    ref = pd.DataFrame(rows)
    ok_n = len(ref) == len(ev)
    bad = {}
    if ok_n:
        ref = ref.sort_values(['run', 'i0']).reset_index(drop=True)
        evs = ev.sort_values(['run', 'i0']).reset_index(drop=True)
        for k in FBC:
            x = evs[k].values.astype(float); y = ref[k].values.astype(float)
            eq = (x == y) | (np.isnan(x) & np.isnan(y))
            if not eq.all(): bad[k] = int((~eq).sum())
    nfb = int((ev.fb == 1).sum()); nE = int((ev.fbE == 1).sum())
    check('16 numba = Python thuần, bit-exact (%d run, %d sự kiện, fb=1: %d, fbE=1: %d, %d cột)' % (len(runs), len(ev), nfb, nE, len(FBC)),
          ok_n and not bad and nfb > 50, ('số sự kiện %d vs %d' % (len(ev), len(ref))) if not ok_n else str(bad))


if __name__ == '__main__':
    quick = '--quick' in sys.argv
    hand()
    if not quick:
        import lib
        D = lib.load(); A = E.prepare(D)
        lv = E.load_levels(['S', 'V', 'R', 'C'], lib.CACHE)
        lv = lv[np.isfinite(A['Ub'][lv.i_known.values])].reset_index(drop=True)
        t16(A, lv)
    nf = sum(1 for _, ok in RES if not ok)
    print('\n%s: %d/%d ca PASS' % ('TẤT CẢ PASS' if nf == 0 else 'CÓ FAIL', len(RES) - nf, len(RES)))
    sys.exit(1 if nf else 0)
