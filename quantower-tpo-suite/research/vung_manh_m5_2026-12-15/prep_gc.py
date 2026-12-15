"""Dựng bộ đệm vàng GC M1 (cùng schema với bộ đệm NQ của prep.py) cho nghiên cứu vùng mạnh M5.

    python prep_gc.py          # dựng -> $VM5_CACHE (mặc định %TEMP%/vm5_gc)
    python prep_gc.py --check  # kiểm, in ra và ghi DATA-CHECK-GC.md

Nguồn (UTC, M1, tick 0,1):
  A = fp_GC_XCEC_Time_20240801-20260819_748d9h (mã liên tục /GC:XCEC, nối hợp đồng KHÔNG bù giá)
  B = fp_GCZ26_XCEC_Time_20260811-20261109_90d (một hợp đồng)
  Dùng A cho nến trước nến đầu tiên của B (2026-08-11 08:02), từ đó dùng B (A đã bám GCZ26 từ 2026-07-29).

Chỗ nối hợp đồng: ứng viên = bước |Open − Close nến trước| ≥ 20 giá sau khoảng nghỉ ≤ 150 phút
(luật 30–150 phút + cả bước nhảy trong phiên, xem ROLL_RULE), được XÁC NHẬN khi open interest (hợp đồng chính)
tăng ≥ OI_CONFIRM lần trong 5 ngày sau (mã liên tục đổi sang hợp đồng có OI lớn hơn hẳn).
Mỗi chỗ nối: cộng bù lượng nhảy (số tick nguyên) vào mọi giá trước đó, luỹ tiến ⇒ cả chuỗi theo thang của hợp đồng cuối.
"""
import os, sys, json, time, tempfile, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
from prep import ids_from_gaps, aggregate, to_sec, fmt, SEG_GAP, SESS_GAP, WEEK_GAP   # cùng luật tách với NQ

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC_DIR = os.path.join(ROOT, 'data-export', 'data-footprint')
STEM_A = 'fp_GC_XCEC_Time_20240801-20260819_748d9h'
STEM_B = 'fp_GCZ26_XCEC_Time_20260811-20261109_90d'
CACHE = os.environ.get('VM5_CACHE', os.path.join(tempfile.gettempdir(), 'vm5_gc'))

TICK = 0.1
TPP = 10                 # tick mỗi đơn vị giá
ROW_TICKS = 2            # hàng profile GC = 2 tick (như indicator)
SPLICE_JUMP = 20.0
SPLICE_GAP = (30, 150)   # phút — luật gốc
OI_CONFIRM = 2.0
OI_WIN = 5 * 86400
THIN_WIN, THIN_MIN = 60, 10
CHUNK = 2_500_000
BAR_COLS = ['bar_idx', 'datetime', 'open', 'high', 'low', 'close', 'bid_vol', 'ask_vol', 'volume', 'open_interest']


def path(stem, kind):
    """kind '' = mức giá, '_bars' = nến. Dùng .csv nếu có, không thì .csv.gz."""
    p = os.path.join(SRC_DIR, stem + kind + '.csv')
    return p if os.path.exists(p) else p + '.gz'


def to_ticks(x):
    y = np.asarray(x, np.float64) * TPP
    r = np.round(y)
    return r.astype(np.int64), int(np.sum(np.abs(y - r) > 1e-6))


def read_bars(stem, say):
    b = pd.read_csv(path(stem, '_bars'), usecols=BAR_COLS)
    b['t'] = to_sec(b['datetime'])
    say(f'{stem}: {len(b):,} nến, {fmt(b.t.min())} → {fmt(b.t.max())} UTC ({os.path.basename(path(stem, "_bars"))})')
    assert b.bar_idx.is_unique, 'bar_idx trùng'
    nd = int(b.t.duplicated().sum())
    if nd:
        say(f'  CẢNH BÁO: {nd} nến trùng giờ -> giữ nến đầu'); b = b.drop_duplicates('t', keep='first')
    if not b.t.is_monotonic_increasing:
        say('  CẢNH BÁO: không sắp theo giờ -> sắp lại'); b = b.sort_values('t', kind='stable')
    return b.reset_index(drop=True)


def read_levels(stem, pos_of, say):
    """-> (P vị trí nến trong chuỗi ghép, K tick, B, A) của các nến được giữ."""
    P, K, Bv, Av = [], [], [], []
    nraw = ndrop = bad = 0
    for ch in pd.read_csv(path(stem, ''), usecols=['bar_idx', 'price', 'bid_vol', 'ask_vol'], chunksize=CHUNK,
                          dtype={'bar_idx': np.int64, 'price': np.float64, 'bid_vol': np.float32, 'ask_vol': np.float32}):
        nraw += len(ch)
        bi = ch.bar_idx.values
        ok = bi < len(pos_of)
        p = np.full(len(bi), -1, np.int64); p[ok] = pos_of[bi[ok]]
        keep = p >= 0; ndrop += int((~keep).sum())
        tk, nb = to_ticks(ch.price.values[keep]); bad += nb
        P.append(p[keep]); K.append(tk.astype(np.int32))
        Bv.append(ch.bid_vol.values[keep]); Av.append(ch.ask_vol.values[keep])
        print(f'  ... {stem[-22:]}: {nraw:,} dòng', flush=True)
    say(f'  mức giá {stem}: {nraw:,} dòng, bỏ {ndrop:,} (nến không dùng), giá×10 không nguyên: {bad}')
    assert bad == 0
    return np.concatenate(P), np.concatenate(K), np.concatenate(Bv), np.concatenate(Av)


def build():
    t0 = time.time()
    log = []
    def say(*a):
        s = ' '.join(str(x) for x in a); print(s, flush=True); log.append(s)

    A = read_bars(STEM_A, say)
    B = read_bars(STEM_B, say)
    t_sw = int(B.t.iloc[0])
    say(f'mốc chuyển nguồn: {fmt(t_sw)} UTC (nến đầu của {STEM_B})')

    # ---------- đoạn chồng lấn A ∩ B
    m = A[['t', 'open', 'high', 'low', 'close', 'volume']].merge(B[['t', 'open', 'high', 'low', 'close', 'volume']], on='t', suffixes=('_a', '_b'))
    ov = dict(n_match=int(len(m)), n_a=int((A.t >= t_sw).sum()), n_b=int((B.t <= A.t.max()).sum()))
    for k in ('open', 'high', 'low', 'close', 'volume'):
        d = (m[k + '_b'] - m[k + '_a']).values
        ov[k] = dict(n_diff=int(np.sum(np.abs(d) > 1e-9)), min=float(d.min()) if len(d) else 0.0, max=float(d.max()) if len(d) else 0.0,
                     med=float(np.median(d)) if len(d) else 0.0)
    say(f'chồng lấn {fmt(t_sw)} → {fmt(A.t.max())}: A {ov["n_a"]} nến, B {ov["n_b"]} nến, cùng phút {ov["n_match"]}; '
        + '; '.join(f'{k} lệch ≠ 0: {ov[k]["n_diff"]} (min {ov[k]["min"]:+g}, trung vị {ov[k]["med"]:+g}, max {ov[k]["max"]:+g})'
                    for k in ('open', 'high', 'low', 'close', 'volume')))

    A = A[A.t < t_sw].reset_index(drop=True)
    na = len(A)
    bars = pd.concat([A.assign(src=0), B.assign(src=1)], ignore_index=True)
    t = bars.t.values.astype(np.int64); n = len(t)
    assert np.all(np.diff(t) > 0)
    tk = {}
    for k in ('open', 'high', 'low', 'close'):
        tk[k], nb = to_ticks(bars[k].values)
        assert nb == 0, f'{k}×10 không nguyên ({nb})'

    # ---------- chỗ nối hợp đồng
    gap = np.r_[np.inf, np.diff(t) / 60.0]
    jump_t = np.r_[0, tk['open'][1:] - tk['close'][:-1]]
    cand = np.flatnonzero((gap <= SPLICE_GAP[1]) & (np.abs(jump_t) >= SPLICE_JUMP * TPP))
    oi = bars.open_interest.values.astype(np.float64)
    oi_ok = np.where(oi > 1000, oi, np.nan)                       # bỏ giá trị OI hỏng (0,5…)
    splices = []
    for i in cand:
        prev = oi_ok[:i][np.isfinite(oi_ok[:i])]
        pre = float(prev[-1]) if len(prev) else np.nan
        w = oi_ok[(t >= t[i]) & (t < t[i] + OI_WIN)]
        post = float(np.nanmax(w)) if np.isfinite(w).any() else np.nan
        ratio = post / pre if pre > 0 else np.nan
        rule = bool(SPLICE_GAP[0] <= gap[i] <= SPLICE_GAP[1])
        acc = bool(np.isfinite(ratio) and ratio >= OI_CONFIRM)
        splices.append(dict(i=int(i), time_utc=fmt(t[i]), gap_min=float(gap[i]), jump=float(jump_t[i] / TPP), jump_ticks=int(jump_t[i]),
                            oi_before=pre, oi_max_5d=post, oi_ratio=float(ratio), rule_30_150=rule, accepted=acc, src=int(bars.src.values[i])))
    say('ứng viên chỗ nối (|Open − Close trước| ≥ 20, nghỉ ≤ 150 phút):')
    for s in splices:
        say(f'  {s["time_utc"]}  nghỉ {s["gap_min"]:5.0f} ph  nhảy {s["jump"]:+7.1f}  OI {s["oi_before"]:>9.0f} → max5d {s["oi_max_5d"]:>9.0f} '
            f'(×{s["oi_ratio"]:.2f})  luật 30–150: {"có" if s["rule_30_150"] else "KHÔNG"}  ⇒ {"NỐI" if s["accepted"] else "bỏ (không đổi hợp đồng)"}')
    off = np.zeros(n, np.int64)
    for s in splices:
        if s['accepted']:
            off[:s['i']] += s['jump_ticks']
    cum = 0
    for s in reversed(splices):
        if s['accepted']:
            cum += s['jump_ticks']; s['cum_offset'] = cum / TPP
    for k in tk:
        tk[k] = tk[k] + off
    o, h, l, c = (tk[k] / TPP for k in ('open', 'high', 'low', 'close'))
    acc = [s for s in splices if s['accepted']]
    for s in acc:
        i = s['i']; s['jump_after'] = float((tk['open'][i] - tk['close'][i - 1]) / TPP)
    say(f'chấp nhận {len(acc)} chỗ nối, tổng bù cho nến đầu tiên {off[0] / TPP:+.1f}; bước nhảy sau bù: '
        + ', '.join(f'{s["time_utc"]} {s["jump_after"]:+.1f}' for s in acc))

    v = bars.volume.values.astype(np.float64)
    bid = bars.bid_vol.values.astype(np.float64); ask = bars.ask_vol.values.astype(np.float64)
    say(f'nến có bid_vol + ask_vol ≠ volume: {int(np.sum(bid + ask != v))}')
    delta = ask - bid

    # ---------- segment / phiên / tuần / RTH (y như prep.py)
    seg = ids_from_gaps(t, SEG_GAP).astype(np.int16)
    t30 = t // 1800 * 1800
    sess = ids_from_gaps(t30, SESS_GAP, seg)
    week = ids_from_gaps(t30, WEEK_GAP, seg)
    ny = pd.DatetimeIndex(pd.to_datetime(t, unit='s', utc=True)).tz_convert('America/New_York')
    mins = ny.hour.values * 60 + ny.minute.values
    rth = (mins >= 9 * 60 + 30) & (mins < 16 * 60)

    # ---------- khối lượng theo giá (CSR)
    parts = []
    for src, stem, df, base in ((0, STEM_A, A, 0), (1, STEM_B, B, na)):
        pos_of = np.full(int(df.bar_idx.max()) + 1, -1, np.int64)
        pos_of[df.bar_idx.values] = base + np.arange(len(df))
        parts.append(read_levels(stem, pos_of, say))
        del pos_of
    P = np.concatenate([x[0] for x in parts]); K = np.concatenate([x[1] for x in parts])
    Bv = np.concatenate([x[2] for x in parts]); Av = np.concatenate([x[3] for x in parts])
    del parts
    K = (K.astype(np.int64) + off[P]).astype(np.int32)
    span = int(K.max()) - int(K.min()) + 1
    key = P * span + (K.astype(np.int64) - int(K.min()))
    if not np.all(np.diff(key) > 0):
        nd = int(np.sum(np.diff(key) == 0)); uns = int(np.sum(np.diff(key) < 0))
        say(f'mức giá: {uns} chỗ không tăng dần, {nd} cặp (nến, tick) trùng -> sắp + gộp')
        order = np.argsort(key, kind='stable'); key = key[order]; P = P[order]; K = K[order]; Bv = Bv[order]; Av = Av[order]
        _, st = np.unique(key, return_index=True)
        P = P[st]; K = K[st]; Bv = np.add.reduceat(Bv.astype(np.float64), st).astype(np.float32); Av = np.add.reduceat(Av.astype(np.float64), st).astype(np.float32)
    del key
    lv_ptr = np.searchsorted(P, np.arange(n + 1)).astype(np.int64)
    lv_tick = K.astype(np.int32); lv_bid = Bv.astype(np.float32); lv_ask = Av.astype(np.float32)
    say(f'CSR: {len(lv_tick):,} mức, nến không có mức: {int(np.sum(np.diff(lv_ptr) == 0))}')
    del P, K, Bv, Av

    # ---------- bảng phiên
    S = int(sess[-1]) + 1
    st = np.flatnonzero(np.r_[True, np.diff(sess) != 0]); en = np.r_[st[1:] - 1, n - 1]
    s_vol = np.add.reduceat(v, st); s_nbar = (en - st + 1).astype(np.int32)
    s_seg = seg[st].astype(np.int16); s_week = week[st]
    s_date = np.array([d.strftime('%Y-%m-%d') for d in ny[en]])
    # phiên mỏng: volume < 50 % trung vị của 60 phiên liền trước (cùng segment), không nhìn trước; < 10 phiên trước ⇒ False
    s_thin = np.zeros(S, bool)
    for k in range(S):
        prev = [q for q in range(max(0, k - THIN_WIN), k) if s_seg[q] == s_seg[k]]
        if len(prev) >= THIN_MIN:
            s_thin[k] = s_vol[k] < 0.5 * np.median(s_vol[prev])

    m5 = aggregate(t, o, h, l, c, v, delta, sess, 300)
    m30 = aggregate(t, o, h, l, c, v, delta, sess, 1800)
    m30_sess = sess[m30['a']]
    rng_sum = np.bincount(m30_sess, weights=m30['h'] - m30['l'], minlength=S)
    rng_cnt = np.bincount(m30_sess, minlength=S).astype(np.float64)
    cs = np.r_[0, np.cumsum(rng_sum)]; cc = np.r_[0, np.cumsum(rng_cnt)]
    seg_first = np.zeros(S, np.int64)
    for k in range(1, S):
        seg_first[k] = seg_first[k - 1] if s_seg[k] == s_seg[k - 1] else k
    s_U = np.full(S, np.nan)
    for k in range(S):
        lo = max(seg_first[k], k - 5)
        if k - lo < 2: continue
        s_U[k] = (cs[k] - cs[lo]) / (cc[k] - cc[lo])

    os.makedirs(CACHE, exist_ok=True)
    arrs = dict(t=t, o=o, h=h, l=l, c=c, v=v, bid=bid, ask=ask, delta=delta, seg=seg, sess=sess, week=week, rth=rth,
                lv_ptr=lv_ptr, lv_tick=lv_tick, lv_bid=lv_bid, lv_ask=lv_ask,
                s_a=st.astype(np.int64), s_b=en.astype(np.int64), s_seg=s_seg, s_week=s_week, s_vol=s_vol,
                s_nbar=s_nbar, s_date=s_date, s_thin=s_thin, s_U=s_U)
    arrs.update({f'm5_{k}': x for k, x in m5.items()})
    arrs.update({f'm30_{k}': x for k, x in m30.items()})
    np.savez(os.path.join(CACHE, 'm1.npz'), **arrs)

    segs = []
    for g in np.unique(seg):
        mk = seg == g; sk = s_seg == g
        segs.append(dict(seg=int(g), first=fmt(t[mk][0]), last=fmt(t[mk][-1]), n_bars=int(mk.sum()),
                         n_sess=int(sk.sum()), n_week=int(len(np.unique(s_week[sk])))))
    meta = dict(symbol='GC', tick=TICK, row_ticks=ROW_TICKS, switch_time_utc=fmt(t_sw), n_bars_A=int(na), n_bars_B=int(n - na),
                overlap=ov, splice_rule=dict(jump=SPLICE_JUMP, gap_max_min=SPLICE_GAP[1], gap_rule_min=list(SPLICE_GAP),
                                             oi_confirm=OI_CONFIRM, oi_window_days=OI_WIN / 86400),
                splices=splices, total_offset_first_bar=float(off[0] / TPP), n_bars=n, n_levels=int(len(lv_tick)), n_sess=S,
                thin_rule=f'volume phiên < 50 % trung vị {THIN_WIN} phiên liền trước cùng segment; < {THIN_MIN} phiên trước ⇒ False',
                segments=segs, sources=dict(A=STEM_A, B=STEM_B),
                created=dt.datetime.now().isoformat(timespec='seconds'), build_log=log)
    with open(os.path.join(CACHE, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    say(f'xong trong {time.time() - t0:.1f}s -> {CACHE}')
    for s in segs: say(f'  segment {s}')


# ============================================================================ kiểm
def check():
    import lib
    t0 = time.time(); D = lib.load(CACHE); tload = time.time() - t0
    meta = D.meta
    out = []
    def say(s=''):
        print(s); out.append(s)

    say('# Kiểm tra bộ đệm GC M1 — vung_manh_m5')
    say(f'\nTạo lúc {meta["created"]}; bộ đệm `{CACHE}` (ngoài repo, dựng lại bằng `python prep_gc.py`). '
        f'Tick {D.tick}, hàng profile {D.row_ticks} tick.')
    say('\n## Nguồn và chỗ ghép')
    say(f'- A = `{meta["sources"]["A"]}` (mã liên tục) cho nến trước **{meta["switch_time_utc"]} UTC**; '
        f'B = `{meta["sources"]["B"]}` (GCZ26) từ mốc đó. A: {meta["n_bars_A"]:,} nến, B: {meta["n_bars_B"]:,} nến.')
    ov = meta['overlap']
    say(f'- Đoạn chồng lấn (A sau mốc chuyển: {ov["n_a"]} nến, B tới hết A: {ov["n_b"]} nến, cùng phút {ov["n_match"]}): '
        + '; '.join(f'{k} B − A lệch ≠ 0 ở {ov[k]["n_diff"]} nến (min {ov[k]["min"]:+g}, max {ov[k]["max"]:+g})'
                    for k in ('open', 'high', 'low', 'close', 'volume')) + '.')
    say('\n## Chỗ nối hợp đồng (bù luỹ tiến về thang GCZ26)')
    say('Ứng viên: |Open − Close nến trước| ≥ 20 giá sau khoảng nghỉ ≤ 150 phút. Nhận là chỗ nối khi open interest tăng ≥ 2 lần '
        'trong 5 ngày sau (mã liên tục chuyển sang hợp đồng chính mới).\n')
    say('| thời điểm (UTC) | nghỉ (phút) | nhảy (giá) | OI trước → max 5 ngày | luật 30–150 | kết luận | bù luỹ tiến cho giá trước đó |')
    say('|---|---|---|---|---|---|---|')
    for s in meta['splices']:
        say(f'| {s["time_utc"]} | {s["gap_min"]:.0f} | {s["jump"]:+.1f} | {s["oi_before"]:,.0f} → {s["oi_max_5d"]:,.0f} (×{s["oi_ratio"]:.2f}) | '
            f'{"có" if s["rule_30_150"] else "không"} | {"NỐI" if s["accepted"] else "không nối"} | '
            f'{("%+.1f" % s["cum_offset"]) if s["accepted"] else "—"} |')
    say(f'\nGiá nến đầu tiên được cộng tổng **{meta["total_offset_first_bar"]:+.1f}**.')

    say('\n## Kích thước')
    say(f'- n = {D.n:,} nến M1, {fmt(D.t[0])} → {fmt(D.t[-1])} UTC; {len(D.lv_tick):,} mức giá; '
        f'{len(D.m5_t):,} nến M5; {len(D.m30_t):,} nến M30; {D.S} phiên; {len(np.unique(D.s_week))} tuần.')
    for s in meta['segments']:
        say(f'- Segment {s["seg"]}: {s["first"]} → {s["last"]} UTC, {s["n_bars"]:,} nến, {s["n_sess"]} phiên, {s["n_week"]} tuần.')
    th = np.flatnonzero(D.s_thin)
    say(f'- Phiên mỏng (`s_thin`: {meta["thin_rule"]}): {len(th)} — ' + ', '.join(f'{D.s_date[k]} ({D.s_nbar[k]} nến)' for k in th))
    few = np.flatnonzero(D.s_nbar < 600)
    say(f'- Phiên < 600 nến: {len(few)} — ' + ', '.join(f'{D.s_date[k]} ({D.s_nbar[k]})' for k in few))
    say(f'- Nến M1 mỗi phiên: trung vị {np.median(D.s_nbar):.0f}; volume phiên trung vị {np.median(D.s_vol):,.0f}.')

    say('\n## Khớp khối lượng theo giá')
    has = np.diff(D.lv_ptr) > 0
    sv = np.add.reduceat((D.lv_bid + D.lv_ask).astype(np.float64), D.lv_ptr[:-1].clip(max=len(D.lv_tick) - 1))
    sv = np.where(has, sv, 0)
    bad = np.abs(sv - D.v) >= 1e-6
    say(f'- Σ(lv_bid + lv_ask) == volume nến: {np.mean(~bad):.4%} ({int(bad.sum())} nến lệch, tổng lệch {np.sum(D.v - sv):,.0f} '
        f'= {np.sum(D.v - sv) / D.v.sum():.4%} volume); nến không có mức giá: {int((~has).sum())}.')
    sb = np.abs(sv - (D.bid + D.ask)) >= 1e-6
    say(f'- Σ(lv_bid + lv_ask) == bid_vol + ask_vol của nến: {np.mean(~sb):.4%} ({int(sb.sum())} nến lệch).')
    nb = np.flatnonzero(has)
    hi_t = D.lv_tick[D.lv_ptr[nb + 1] - 1]; lo_t = D.lv_tick[D.lv_ptr[nb]]
    say(f'- Mức cao nhất == high: {np.mean(hi_t == np.round(D.h[nb] * 10)):.4%}; mức thấp nhất == low: {np.mean(lo_t == np.round(D.l[nb] * 10)):.4%}.')
    allp = np.r_[D.o, D.h, D.l, D.c]
    say(f'- Giá nến ×10 nguyên: {bool(np.all(np.abs(allp * 10 - np.round(allp * 10)) < 1e-6))}; '
        f'giá == tick/10 đúng số thực: {bool(np.all(allp == np.round(allp * 10) / 10))}.')

    say('\n## Đơn vị U (s_U)')
    fin = np.isfinite(D.s_U)
    say(f'- Phiên có s_U hữu hạn: {int(fin.sum())}/{D.S}.')
    yr = pd.Series(D.s_U[fin], index=[d[:4] for d in D.s_date[fin]]).groupby(level=0).agg(['median', 'count'])
    say('- Trung vị theo năm: ' + '; '.join(f'{k}: {r["median"]:.2f} ({int(r["count"])} phiên)' for k, r in yr.iterrows()))
    hy = pd.Series(D.s_U[fin], index=[d[:4] + ('H1' if d[5:7] <= '06' else 'H2') for d in D.s_date[fin]]).groupby(level=0).median()
    say('- Trung vị theo nửa năm: ' + '; '.join(f'{k}: {x:.2f}' for k, x in hy.items()))

    say('\n## Lỗ và bất thường')
    g = np.diff(D.t); same = np.diff(D.sess) == 0
    holes = np.flatnonzero(same & (g > 300))
    say(f'- Lỗ > 5 phút trong phiên: {len(holes)}' + (' — ' + ', '.join(f'{fmt(D.t[i])}→{fmt(D.t[i + 1])} ({g[i] // 60} ph)' for i in holes[:40]) if len(holes) else ''))
    bg = np.flatnonzero(~same)
    say('- Khoảng nghỉ giữa phiên (giờ UTC nến cuối → nến đầu, số lần): ' + ', '.join(
        f'{a}→{b}: {c}' for (a, b), c in sorted(pd.Series([(fmt(D.t[i])[11:], fmt(D.t[i + 1])[11:]) for i in bg]).value_counts().items())))
    Ub = D.s_U[D.sess]
    rr = (D.h - D.l) / Ub
    big = np.flatnonzero(np.isfinite(rr) & (rr > 3))
    say(f'- Nến M1 biên > 3 U: {len(big)} — ' + ', '.join(f'{fmt(D.t[i])} ({D.h[i] - D.l[i]:.1f} giá = {rr[i]:.1f} U)' for i in big[:30]))
    say(f'- Nến M1 biên lớn nhất: ' + ', '.join(f'{fmt(D.t[i])} ({D.h[i] - D.l[i]:.1f})' for i in np.argsort(D.h - D.l)[::-1][:8]))
    jp = np.flatnonzero(np.abs(D.o[1:] - D.c[:-1]) >= 15)
    say(f'- Bước |open − close trước| ≥ 15 giá sau khi bù: {len(jp)} — ' + ', '.join(
        f'{fmt(D.t[i + 1])} ({D.o[i + 1] - D.c[i]:+.1f}, nghỉ {(D.t[i + 1] - D.t[i]) // 60} ph)' for i in jp))
    say(f'- Giá thấp nhất / cao nhất sau bù: {D.l.min():.1f} / {D.h.max():.1f}.')

    say('\n## Bộ đệm')
    sz = sum(os.path.getsize(os.path.join(CACHE, f)) for f in ('m1.npz', 'meta.json'))
    say(f'- m1.npz + meta.json {sz / 1e6:.1f} MB; `lib.load()` mất {tload:.2f} s.')
    with open(os.path.join(HERE, 'DATA-CHECK-GC.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    check() if '--check' in sys.argv else build()
