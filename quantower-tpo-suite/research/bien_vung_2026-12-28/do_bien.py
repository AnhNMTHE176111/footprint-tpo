#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""do_bien.py — đo các cách đặt BIÊN vùng hợp lưu của SessionZones trên NQ M1 (2026-12-28).
Câu hỏi: khi giá phá qua vùng, biên hiện tại nhảy sang phía bên kia lõi. Sửa theo hướng nào?
  F = như hiện tại (mép gần nới về phía giá, giá qua lõi thì đổi bên)   U = phủ cả hai vị trí
  L = khoá một vị trí theo loại điểm quay đầu (đa số đỉnh ⇒ nới xuống, đa số đáy ⇒ nới lên; hoà ⇒ phía thành phần VP vươn xa hơn)
  V = khoá một vị trí theo phía thành phần VP vươn xa hơn            số sau chữ = trần bề rộng HlWMax × 100 (30 = 0,30 U)
Cấu trúc vùng (cụm điểm quay đầu + thành phần VP) lấy nguyên từ hl_ref.py, tính lại mỗi nến M30 trên cửa sổ 30 ngày như indicator.
Dữ liệu: bộ đệm vm5_nq (prep.py của vung_manh_m5_2026-12-15: /NQ M1 18/06 → 11/12/2026, đã bù chỗ nối 14/09).
Chạy: python do_bien.py [số tiến trình]   → in bảng + ghi ket_qua.json
"""
import os, sys, json, math, pickle, tempfile, time
import numpy as np
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'hop_luu_sr_vp_2026-12-07'))
sys.path.insert(0, os.path.join(HERE, '..', 'vung_manh_m5_2026-12-15'))
import hl_ref as H
import lib

TICK = 0.25
OPTS = [('F30', 'F', 0.30), ('U30', 'U', 0.30), ('L30', 'L', 0.30), ('V30', 'V', 0.30),
        ('F50', 'F', 0.50), ('U50', 'U', 0.50), ('L50', 'L', 0.50)]
WS = sorted({w for _, _, w in OPTS})
WARM_DAYS = 37          # 30 ngày cửa sổ + 1 tuần, tính từ đầu đoạn dữ liệu liền mạch
BUF = 1.0               # dừng lỗ đặt ngoài mép xa 1 điểm
COST = 0.5              # phí + trượt giá mỗi lệnh (điểm)
HZ = 2760               # theo lệnh tối đa 2 phiên (nến M1)
E2_WAIT = 12            # lệnh "nến M5 đóng lại ra ngoài": chờ tối đa 12 nến M5


def load():
    D = lib.load()
    n30 = len(D.m30_t)
    cnt = D.m30_b - D.m30_a + 1
    assert cnt.sum() == D.n and D.m30_a[0] == 0
    f = os.path.join(tempfile.gettempdir(), 'bien_vung_m30lv.pkl')
    src = os.path.join(lib.CACHE, 'm1.npz')
    if os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(src):
        lv = pickle.load(open(f, 'rb'))
    else:
        i30 = np.repeat(np.arange(n30), cnt)
        m1i = np.repeat(np.arange(D.n), np.diff(D.lv_ptr))
        key = (i30[m1i].astype(np.int64) << 22) | D.lv_tick.astype(np.int64)
        uq, inv = np.unique(key, return_inverse=True)
        vol = np.bincount(inv, weights=D.lv_bid.astype(float) + D.lv_ask.astype(float))
        dlt = np.bincount(inv, weights=D.lv_ask.astype(float) - D.lv_bid.astype(float))
        lv = ((uq >> 22).astype(np.int64), (uq & ((1 << 22) - 1)).astype(np.int64), vol, dlt)
        pickle.dump(lv, open(f, 'wb'), protocol=4)
    D.lv30 = lv
    D.ptr30 = np.searchsorted(lv[0], np.arange(n30 + 1))
    seg1 = int(np.flatnonzero(D.seg == D.seg[-1])[0])
    D.t_from = int(D.t[seg1]) + WARM_DAYS * 86400
    D.L0 = int(np.searchsorted(D.m30_t, D.t_from))
    return D


def series(D, L):
    T = D.m30_t
    st = H.canonical_start(T[:L + 1]); a, b = D.ptr30[st], D.ptr30[L + 1]
    li, lt, lw, ld = D.lv30
    return H.Series(T[st:L + 1], D.m30_o[st:L + 1], D.m30_h[st:L + 1], D.m30_l[st:L + 1], D.m30_c[st:L + 1],
                    li[a:b] - st, lt[a:b], lw[a:b], TICK, 2, lv_dlt=ld[a:b])


def prep_clusters(S, st):
    """Mỗi cụm: biên theo từng trần bề rộng và từng phía, hình khoá L / V, thứ tự ưu tiên như display()."""
    u = st['u']; out = []
    for cl in list(st['clusters']) + list(st.get('near', [])):
        c = dict(pmin=cl['pmin'], pmax=cl['pmax'], near=bool(cl.get('near', False)), n=cl['n'], nhigh=cl['nhigh'],
                 id=(cl['pmin'], cl['pmax'], bool(cl.get('near', False))))
        c['side_in'] = H.side_of(S.c, cl['pmin'], cl['pmax'], st['j'], H.P['SideLookback'])
        c['b'] = {}
        for w in WS:
            p = dict(H.P, HlWMax=w)
            c['b'][w] = {-1: H.bounds(cl, -1, u, TICK, p), 1: H.bounds(cl, 1, u, TICK, p)}
        up = max(cl['pmax'], cl['vp_hi']) - cl['pmax']; dn = cl['pmin'] - min(cl['pmin'], cl['vp_lo'])
        vshape = 1 if up > dn else -1
        c['V'] = vshape
        c['L'] = -1 if 2 * cl['nhigh'] > cl['n'] else 1 if 2 * cl['nhigh'] < cl['n'] else vshape
        c['tie'] = 2 * cl['nhigh'] == cl['n']
        c['prio'] = (1 if c['near'] else 0, 0 if cl['band'] else 1, -len(cl['names']), -cl['n'], -cl['newest'], cl['pmin'])
        out.append(c)
    out.sort(key=lambda c: c['prio'])
    return out


def disp(cls, sides, rule, w, sep):
    out = []
    for c, sd in zip(cls, sides):
        if rule == 'F':
            if sd == 0: continue
            lo, hi = c['b'][w][sd]
        elif rule == 'U':
            lo, hi = min(c['b'][w][-1][0], c['b'][w][1][0]), max(c['b'][w][-1][1], c['b'][w][1][1])
        else:
            lo, hi = c['b'][w][c[rule]]
        ok = True
        for k in out:
            if max(lo, k[0]) - min(hi, k[1]) < sep: ok = False; break
        if ok: out.append((lo, hi, c))
    return out


def walk(args):
    """Đi qua các nến M30 [La, Lb): sinh sự kiện chạm, lần đổi bên, mẫu số vùng / bề rộng."""
    La, Lb = args
    D = load(); ck = {}
    c1, h1, l1, o1 = D.c, D.h, D.l, D.o
    ev = []; flips = []; samp = []; ties = [0, 0]
    seen = set(); prev_side = {}; prev_disp = {w: set() for w in WS}
    for L in range(La, Lb):
        S = series(D, L)
        st = H.structure(S, H.P, None, None, None, cache=ck)
        u = st['u']
        if not np.isfinite(u): continue
        cls = prep_clusters(S, st)
        sep = H.P['HlSep'] * u
        fixed = {name: disp(cls, None if rule == 'F' else [0] * len(cls), rule, w, sep) for name, rule, w in OPTS if rule != 'F'}
        fc = {}
        a, b = int(D.m30_a[L]), int(D.m30_b[L])
        for c in cls: ties[0] += c['tie']; ties[1] += 1
        for k in range(max(a, 1), b + 1):
            pc = c1[k - 1]; lo_k, hi_k = l1[k], h1[k]; ses = int(D.sess[k])
            sides = tuple(1 if pc > c['pmax'] else -1 if pc < c['pmin'] else c['side_in'] for c in cls)
            for oi, (name, rule, w) in enumerate(OPTS):
                if rule == 'F':
                    zs = fc.get((w, sides))
                    if zs is None: zs = fc[(w, sides)] = disp(cls, sides, 'F', w, sep)
                else:
                    zs = fixed[name]
                if k == max(a, 1):
                    samp.append((oi, ses, len(zs), [z[1] - z[0] for z in zs], u,
                                 [(abs((z[2]['b'][w][1][0] + z[2]['b'][w][1][1]) - (z[2]['b'][w][-1][0] + z[2]['b'][w][-1][1])) / 2, z[2]['near'],
                                   max(z[2]['b'][w][1][1], z[2]['b'][w][-1][1]) - min(z[2]['b'][w][1][0], z[2]['b'][w][-1][0]) - (z[1] - z[0])) for z in zs]))
                for lo, hi, c in zs:
                    if lo <= pc <= hi or lo_k > hi or hi_k < lo: continue
                    dr = 1 if pc > hi else -1
                    key = (oi, lo, hi, dr, ses)
                    if key in seen: continue
                    seen.add(key)
                    ev.append((oi, k, dr, lo, hi, u, int(c['near']), c['n'], ses, c['pmin'], c['pmax']))
            # lần đổi bên của luật F: cụm đang được vẽ ở bước trước, giá vừa sang phía kia của lõi
            for w in WS:
                zs = fc[(w, sides)]
                cur = {z[2]['id'] for z in zs}
                if w == WS[0]:
                    for c, sd in zip(cls, sides):
                        ps = prev_side.get(c['id'])
                        if ps is not None and sd != 0 and ps != 0 and sd != ps and c['id'] in prev_disp[w]:
                            for ww in WS:
                                bo, bn = c['b'][ww][ps], c['b'][ww][sd]
                                flips.append((ww, k, ses, abs((bn[0] + bn[1]) - (bo[0] + bo[1])) / 2, u, max(0.0, min(bo[1], bn[1]) - max(bo[0], bn[0])), bo[1] - bo[0], c['near'], c['id']))
                prev_disp[w] = cur
            for c, sd in zip(cls, sides): prev_side[c['id']] = sd
    return ev, flips, samp, ties


def outcomes(D, ev):
    """Chấm từng lần chạm. Trả dict các mảng song song với ev."""
    n = len(ev); c1, h1, l1, o1 = D.c, D.h, D.l, D.o
    R = {k: np.full(n, np.nan) for k in ('risk', 'r1', 'r2', 'r3', 'b1u', 'mae', 'wick5', 'close5', 'e2_risk', 'e2_r2', 'e2_r1', 'rng5')}
    N = D.n
    for i, (oi, k, dr, lo, hi, u, near, nn, ses, pmin, pmax) in enumerate(ev):
        near_e, far_e = (hi, lo) if dr > 0 else (lo, hi)
        op = o1[k]
        if dr > 0:
            if op < lo: continue
            entry = min(near_e, op)
        else:
            if op > hi: continue
            entry = max(near_e, op)
        sl = far_e - dr * BUF
        risk = abs(entry - sl); R['risk'][i] = risk
        e = min(N - 1, k + HZ)
        adv = (l1[k:e + 1] if dr > 0 else -h1[k:e + 1]); fav = (h1[k + 1:e + 1] if dr > 0 else -l1[k + 1:e + 1])
        hit_sl = adv <= dr * sl
        i_sl = int(np.argmax(hit_sl)) if hit_sl.any() else 10 ** 9
        for nm, mult in (('r1', 1), ('r2', 2), ('r3', 3)):
            tp = fav >= dr * (entry + dr * mult * risk)
            i_tp = int(np.argmax(tp)) + 1 if tp.any() else 10 ** 9
            if i_tp < i_sl: r = float(mult)
            elif i_sl < 10 ** 9: r = -1.0
            else: r = max(-1.0, min(float(mult), dr * (c1[e] - entry) / risk))
            R[nm][i] = r - COST / risk
        # bật 1 U trước khi thủng mép xa; và độ lấn sâu trước khi bật 1 U (không xét dừng lỗ)
        tp = fav >= dr * (entry + dr * u)
        if tp.any():
            i_tp = int(np.argmax(tp)) + 1
            R['b1u'][i] = 1.0 if i_tp < i_sl else 0.0
            R['mae'][i] = dr * entry - float(adv[:i_tp].min())
        else:
            R['b1u'][i] = 0.0 if i_sl < 10 ** 9 else np.nan
        # nến M5 chứa lần chạm: râu / giá đóng vượt mép xa
        m = int(np.searchsorted(D.m5_a, k, side='right')) - 1
        mb = int(D.m5_b[m])
        ext = float((l1[k:mb + 1].min() if dr > 0 else -h1[k:mb + 1].max()))
        R['wick5'][i] = 1.0 if ext < dr * far_e else 0.0
        R['close5'][i] = 1.0 if dr * c1[mb] < dr * far_e else 0.0
        R['rng5'][i] = D.m5_h[m] - D.m5_l[m]
        # lệnh E2: nến M5 đóng lại ra ngoài mép gần (về phía giá tới); dừng lỗ ngoài mép xa hoặc ngoài râu sâu nhất
        worst = ext
        for q in range(m, min(m + E2_WAIT, len(D.m5_a))):
            qb = int(D.m5_b[q])
            if q > m: worst = min(worst, float(D.m5_l[q] if dr > 0 else -D.m5_h[q]))
            cl = c1[qb]
            if dr * cl < dr * far_e: break
            if dr * cl > dr * near_e:
                sl2 = dr * min(dr * far_e, worst) - dr * BUF
                rk = abs(cl - sl2); R['e2_risk'][i] = rk
                e2 = min(N - 1, qb + HZ)
                if e2 <= qb: break
                adv2 = (l1[qb + 1:e2 + 1] if dr > 0 else -h1[qb + 1:e2 + 1]); fav2 = (h1[qb + 1:e2 + 1] if dr > 0 else -l1[qb + 1:e2 + 1])
                hs = adv2 <= dr * sl2; j_sl = int(np.argmax(hs)) if hs.any() else 10 ** 9
                for nm, mult in (('e2_r1', 1), ('e2_r2', 2)):
                    tp2 = fav2 >= dr * (cl + dr * mult * rk); j_tp = int(np.argmax(tp2)) if tp2.any() else 10 ** 9
                    if j_tp < j_sl: r = float(mult)
                    elif j_sl < 10 ** 9: r = -1.0
                    else: r = max(-1.0, min(float(mult), dr * (c1[e2] - cl) / rk))
                    R[nm][i] = r - COST / rk
                break
    return R


def boot_day(day_vals, B=4000, seed=11):
    """Khoảng 5–95 % của trung bình theo phiên (lấy mẫu lại theo phiên)."""
    rs = np.random.RandomState(seed); x = np.asarray(day_vals, float); n = len(x)
    m = x[rs.randint(0, n, (B, n))].mean(1)
    return float(np.percentile(m, 5)), float(np.percentile(m, 95))


def boot_ratio(num, den, B=4000, seed=11):
    rs = np.random.RandomState(seed); num = np.asarray(num, float); den = np.asarray(den, float); n = len(num)
    ix = rs.randint(0, n, (B, n)); r = num[ix].sum(1) / np.maximum(den[ix].sum(1), 1e-9)
    return float(np.percentile(r, 5)), float(np.percentile(r, 95))


def main():
    t0 = time.time()
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    D = load()
    n30 = len(D.m30_t)
    # cắt theo ranh phiên để trạng thái "đã báo trong phiên" không vắt qua hai tiến trình
    s30 = D.sess[D.m30_a]
    starts = [L for L in range(D.L0, n30) if L == D.L0 or s30[L] != s30[L - 1]]
    sess_ids = sorted({int(s30[L]) for L in range(D.L0, n30)})
    per = max(1, math.ceil(len(starts) / nproc))
    cuts = starts[::per] + [n30]
    jobs = list(zip(cuts[:-1], cuts[1:]))
    if nproc > 1:
        import multiprocessing as mp
        with mp.Pool(nproc) as pool: parts = pool.map(walk, jobs)
    else:
        parts = [walk(j) for j in jobs]
    ev = [e for p in parts for e in p[0]]; flips = [e for p in parts for e in p[1]]; samp = [e for p in parts for e in p[2]]
    ties = [sum(p[3][0] for p in parts), sum(p[3][1] for p in parts)]
    R = outcomes(D, ev)
    ns = len(sess_ids); half = sess_ids[ns // 2]
    f = lambda t: time.strftime('%Y-%m-%d', time.gmtime(int(t)))
    print('Dữ liệu: /NQ M1 đã bù chỗ nối, đo %s → %s, %d phiên; %d lần chạm (mọi phương án); %.0f s'
          % (f(D.m30_t[D.L0]), f(D.t[-1]), ns, len(ev), time.time() - t0))
    eo = np.array([e[0] for e in ev]); ek = np.array([e[1] for e in ev]); es = np.array([e[8] for e in ev]); eu = np.array([e[5] for e in ev])
    ewid = np.array([e[4] - e[3] for e in ev])
    sidx = {s: i for i, s in enumerate(sess_ids)}
    out = dict(meta=dict(tu=f(D.m30_t[D.L0]), den=f(D.t[-1]), so_phien=ns, buf=BUF, cost=COST, hz=HZ), opts={})
    # nến M5 trong giai đoạn đo
    m5ok = D.m5_t >= D.m30_t[D.L0]
    r5 = (D.m5_h - D.m5_l)[m5ok]; u5 = D.s_U[D.sess[D.m5_a[m5ok]]]; rth5 = D.rth[D.m5_a[m5ok]]
    out['m5'] = dict(rth_pts=float(np.median(r5[rth5])), rth_u=float(np.median((r5 / u5)[rth5])), rth_u_p75=float(np.percentile((r5 / u5)[rth5], 75)),
                     off_pts=float(np.median(r5[~rth5])), off_u=float(np.median((r5 / u5)[~rth5])), u_med=float(np.median(D.s_U[sess_ids])))
    print('Nến M5: giờ chính trung vị %.1f điểm = %.2f U (p75 %.2f U); ngoài giờ chính %.1f điểm = %.2f U; U trung vị %.1f điểm'
          % (out['m5']['rth_pts'], out['m5']['rth_u'], out['m5']['rth_u_p75'], out['m5']['off_pts'], out['m5']['off_u'], out['m5']['u_med']))
    print('Cụm hoà số đỉnh = số đáy (luật L phải dùng phía VP): %.0f %%' % (100 * ties[0] / max(1, ties[1])))
    day_r2 = {}
    for oi, (name, rule, w) in enumerate(OPTS):
        m = eo == oi; ok = m & np.isfinite(R['risk'])
        sm = [s for s in samp if s[0] == oi]
        nz = np.array([s[2] for s in sm]); wd = np.array([x for s in sm for x in s[3]]); wu = np.array([x / s[4] for s in sm for x in s[3]])
        d = dict(vung_tb=float(nz.mean()), rong_med=float(np.median(wd)), rong_p25=float(np.percentile(wd, 25)), rong_p75=float(np.percentile(wd, 75)),
                 rong_u=float(np.median(wu)), rong_p90=float(np.percentile(wd, 90)), rong_max=float(wd.max()), rong_u_p90=float(np.percentile(wu, 90)), rong_u_max=float(wu.max()),
                 rong_tren_040u=float((wu > 0.40 + 1e-9).mean()), rong_tren_28d=float((wd > 28).mean()), cham=int(ok.sum()), cham_ngay=float(ok.sum() / ns), risk_med=float(np.nanmedian(R['risk'][ok])))
        for nm in ('r1', 'r2', 'r3'):
            x = R[nm][ok]; mult = int(nm[1])
            d[nm + '_win'] = float(np.mean(x > 0)); d[nm + '_avg'] = float(x.mean())
        dn = np.zeros(ns); dc = np.zeros(ns)
        for s, x in zip(es[ok], R['r2'][ok]): dn[sidx[s]] += x; dc[sidx[s]] += 1
        day_r2[name] = dn
        d['r2_ci'] = boot_ratio(dn, dc); d['r2_ngay'] = float(dn.mean()); d['r2_ngay_ci'] = boot_day(dn)
        d['r2_thang_usd'] = float(10000 + dn.mean() * 21 * 25)
        h1 = ok & (es < half); h2 = ok & (es >= half)
        d['r2_nua1'] = float(R['r2'][h1].mean()); d['r2_nua2'] = float(R['r2'][h2].mean()); d['n_nua1'] = int(h1.sum()); d['n_nua2'] = int(h2.sum())
        b = R['b1u'][ok]; d['bat1u'] = float(np.nanmean(b))
        d['wick5'] = float(np.nanmean(R['wick5'][ok])); d['close5'] = float(np.nanmean(R['close5'][ok]))
        d['rng5_tren_rong'] = float(np.nanmedian(R['rng5'][ok] / ewid[ok]))
        # độ lấn sâu (từ mép gần) của những lần bật được 1 U
        mae = R['mae'][ok] / eu[ok]; got = np.isfinite(mae)
        d['mae_p50'], d['mae_p75'], d['mae_p90'] = (float(np.percentile(mae[got], q)) for q in (50, 75, 90))
        d['mae_pts_p50'], d['mae_pts_p75'] = (float(np.percentile(R['mae'][ok][got], q)) for q in (50, 75))
        d['curve'] = {('%.2f' % x): float(np.mean(got & (mae < x))) for x in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 1.0)}
        e2 = ok & np.isfinite(R['e2_r2'])
        d['e2_n'] = int(e2.sum()); d['e2_ngay'] = float(e2.sum() / ns); d['e2_risk'] = float(np.nanmedian(R['e2_risk'][e2]))
        d['e2_r2_win'] = float(np.mean(R['e2_r2'][e2] > 0)); d['e2_r2_avg'] = float(R['e2_r2'][e2].mean())
        d['e2_r1_win'] = float(np.mean(R['e2_r1'][e2] > 0)); d['e2_r1_avg'] = float(R['e2_r1'][e2].mean())
        de = np.zeros(ns)
        for s, x in zip(es[e2], R['e2_r2'][e2]): de[sidx[s]] += x
        d['e2_r2_ngay'] = float(de.mean()); d['e2_r2_ngay_ci'] = boot_day(de); d['e2_thang_usd'] = float(10000 + de.mean() * 21 * 25)
        day_r2['e2_' + name] = de
        out['opts'][name] = d
    base = day_r2['F30']
    for name, _, _ in OPTS:
        if name == 'F30': continue
        out['opts'][name]['r2_ngay_vs_F30'] = float((day_r2[name] - base).mean()); out['opts'][name]['r2_ngay_vs_F30_ci'] = boot_day(day_r2[name] - base)
        out['opts'][name]['e2_ngay_vs_F30_ci'] = boot_day(day_r2['e2_' + name] - day_r2['e2_F30'])
    # lần đổi bên (luật F) + khoảng lệch giữa hai vị trí của các vùng đang vẽ
    out['flip'] = {}
    for w in WS:
        fl = sorted([x for x in flips if x[0] == w], key=lambda x: x[1])
        sh = np.array([x[3] for x in fl]); u_ = np.array([x[4] for x in fl]); nr = np.array([x[7] for x in fl], bool)
        last = {}; back = np.zeros(len(fl), bool)          # đổi bên rồi đổi lại trong 30 phút
        for i, x in enumerate(fl):
            j = last.get(x[8])
            if j is not None and x[1] - fl[j][1] <= 30: back[j] = True
            last[x[8]] = i
        per = lambda m: float(np.bincount([sidx[x[2]] for x, q in zip(fl, m) if q], minlength=ns).mean())
        big5 = sh >= 5.0; big10 = sh >= 10.0; bigu = sh >= 0.10 * u_
        oi = [i for i, o in enumerate(OPTS) if o[1] == 'F' and o[2] == w][0]
        pot = np.array([p[0] for s in samp if s[0] == oi for p in s[5]]); pnr = np.array([p[1] for s in samp if s[0] == oi for p in s[5]], bool)
        pu = np.array([p[0] / s[4] for s in samp if s[0] == oi for p in s[5]])
        gr = np.array([p[2] for s in samp if s[0] == oi for p in s[5]])        # phủ cả hai thì vùng đang vẽ rộng thêm bao nhiêu
        out['flip']['%.2f' % w] = dict(
            n=len(fl), ngay=per(np.ones(len(fl), bool)), quay_lai_30ph=float(back.mean()),
            doi_med=float(np.median(sh)), doi_p75=float(np.percentile(sh, 75)), doi_p90=float(np.percentile(sh, 90)), doi_max=float(sh.max()),
            ngay_5d=per(big5), ngay_10d=per(big10), ngay_01u=per(bigu), ty_le_5d=float(big5.mean()), ty_le_10d=float(big10.mean()),
            lop_gan=float(nr.mean()), doi_med_gan=float(np.median(sh[nr])), doi_med_30ng=float(np.median(sh[~nr])),
            them_med=float(np.median(gr)), them_p75=float(np.percentile(gr, 75)), them_p90=float(np.percentile(gr, 90)), them_max=float(gr.max()),
            them_duoi_5d=float((gr < 5).mean()), them_10d=float((gr >= 10).mean()),
            lech_med=float(np.median(pot)), lech_p75=float(np.percentile(pot, 75)), lech_p90=float(np.percentile(pot, 90)),
            lech_5d=float((pot >= 5).mean()), lech_10d=float((pot >= 10).mean()), lech_01u=float((pu >= 0.10).mean()),
            lech_med_gan=float(np.median(pot[pnr])), lech_med_30ng=float(np.median(pot[~pnr])), lech_10d_gan=float((pot[pnr] >= 10).mean()), lech_10d_30ng=float((pot[~pnr] >= 10).mean()))
    json.dump(out, open(os.path.join(HERE, 'ket_qua.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    show(out)
    print('%.0f s' % (time.time() - t0))


def show(out):
    for w, v in out['flip'].items():
        print('\nLuật F, trần %s U — đổi bên %.1f lần/phiên (%.0f %% đổi lại trong 30 phút; %.0f %% là vùng lớp gần). Biên dời: trung vị %.1f · p75 %.1f · p90 %.1f · tối đa %.1f điểm'
              % (w, v['ngay'], 100 * v['quay_lai_30ph'], 100 * v['lop_gan'], v['doi_med'], v['doi_p75'], v['doi_p90'], v['doi_max']))
        print('   dời ≥ 5 điểm: %.1f lần/phiên (%.0f %%) · ≥ 10 điểm: %.1f lần/phiên (%.0f %%) · ≥ 0,10 U: %.1f lần/phiên | trung vị lớp gần %.1f · lớp 30 ngày %.1f điểm'
              % (v['ngay_5d'], 100 * v['ty_le_5d'], v['ngay_10d'], 100 * v['ty_le_10d'], v['ngay_01u'], v['doi_med_gan'], v['doi_med_30ng']))
        print('   phủ cả hai vị trí thì vùng đang vẽ rộng thêm: trung vị %.1f · p75 %.1f · p90 %.1f · tối đa %.1f điểm; thêm dưới 5 điểm %.0f %% · thêm ≥ 10 điểm %.0f %%'
              % (v['them_med'], v['them_p75'], v['them_p90'], v['them_max'], 100 * v['them_duoi_5d'], 100 * v['them_10d']))
        print('   các vùng đang vẽ: hai vị trí lệch nhau trung vị %.1f · p75 %.1f · p90 %.1f điểm; lệch ≥ 5 điểm %.0f %% · ≥ 10 điểm %.0f %% (lớp gần %.0f %%, lớp 30 ngày %.0f %%) · ≥ 0,10 U %.0f %%'
              % (v['lech_med'], v['lech_p75'], v['lech_p90'], 100 * v['lech_5d'], 100 * v['lech_10d'], 100 * v['lech_10d_gan'], 100 * v['lech_10d_30ng'], 100 * v['lech_01u']))
    print('\n%-5s %5s %15s %6s %6s %6s | %14s %14s %14s %21s %8s | %6s %6s %6s' % ('', 'vùng', 'rộng (điểm)', 'U', 'chạm/ng', 'SL', '1:1 thắng/TB', '1:2 thắng/TB', '1:3 thắng/TB', '1:2 khoảng TB', '$1tháng', 'bật1U', 'râuM5', 'đóngM5'))
    for name, d in out['opts'].items():
        print('%-5s %5.1f %5.1f (%4.1f–%4.1f) %6.2f %6.1f %6.1f | %5.1f%% %+6.3f %5.1f%% %+6.3f %5.1f%% %+6.3f  [%+.3f; %+.3f] %8.0f | %5.1f%% %5.1f%% %5.1f%%'
              % (name, d['vung_tb'], d['rong_med'], d['rong_p25'], d['rong_p75'], d['rong_u'], d['cham_ngay'], d['risk_med'],
                 100 * d['r1_win'], d['r1_avg'], 100 * d['r2_win'], d['r2_avg'], 100 * d['r3_win'], d['r3_avg'], d['r2_ci'][0], d['r2_ci'][1], d['r2_thang_usd'],
                 100 * d['bat1u'], 100 * d['wick5'], 100 * d['close5']))
    print('\nBề rộng vùng — p90 / tối đa (điểm; U) · tỉ lệ vùng rộng hơn 28 điểm · rộng hơn 0,40 U:')
    for name, d in out['opts'].items():
        print('  %-5s %.1f / %.1f điểm; %.2f / %.2f U · %.0f %% · %.0f %%' % (name, d['rong_p90'], d['rong_max'], d['rong_u_p90'], d['rong_u_max'], 100 * d['rong_tren_28d'], 100 * d['rong_tren_040u']))
    print('\n1:2 theo nửa (TB R mỗi lệnh, n) và R mỗi phiên so với F30:')
    for name, d in out['opts'].items():
        print('  %-5s nửa đầu %+.3f (n %d) · nửa sau %+.3f (n %d) · R/phiên %+.2f [%+.2f; %+.2f]%s'
              % (name, d['r2_nua1'], d['n_nua1'], d['r2_nua2'], d['n_nua2'], d['r2_ngay'], d['r2_ngay_ci'][0], d['r2_ngay_ci'][1],
                 '' if name == 'F30' else ' · hiệu với F30 %+.2f [%+.2f; %+.2f]' % (d['r2_ngay_vs_F30'], d['r2_ngay_vs_F30_ci'][0], d['r2_ngay_vs_F30_ci'][1])))
    print('\nĐộ lấn sâu từ mép gần của các lần bật được 1 U (U): p50 / p75 / p90; và tỉ lệ "bật 1 U mà lấn chưa tới x U":')
    for name, d in out['opts'].items():
        print('  %-5s %.2f / %.2f / %.2f U (%.1f / %.1f điểm) · nến M5 chạm = %.1f × bề rộng vùng · ' % (name, d['mae_p50'], d['mae_p75'], d['mae_p90'], d['mae_pts_p50'], d['mae_pts_p75'], d['rng5_tren_rong'])
              + ' '.join('%s:%.0f%%' % (k, 100 * v) for k, v in d['curve'].items()))
    print('\nLệnh E2 (nến M5 đóng lại ra ngoài mép gần, dừng lỗ ngoài mép xa / râu):')
    for name, d in out['opts'].items():
        print('  %-5s %4d lệnh (%.1f/phiên) · SL trung vị %.1f điểm · 1:1 thắng %.1f%% TB %+.3f · 1:2 thắng %.1f%% TB %+.3f · R/phiên %+.2f [%+.2f; %+.2f] · $ sau 1 tháng %.0f'
              % (name, d['e2_n'], d['e2_ngay'], d['e2_risk'], 100 * d['e2_r1_win'], d['e2_r1_avg'], 100 * d['e2_r2_win'], d['e2_r2_avg'], d['e2_r2_ngay'], d['e2_r2_ngay_ci'][0], d['e2_r2_ngay_ci'][1], d['e2_thang_usd']))


if __name__ == '__main__':
    main()
