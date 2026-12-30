"""Dựng bộ đệm dữ liệu NQ M1 (đã bù giá nối hợp đồng) cho nghiên cứu vùng mạnh M5.

    python prep.py          # dựng bộ đệm  -> $VM5_CACHE (mặc định %TEMP%/vm5_nq)
    python prep.py --check  # kiểm tra bộ đệm, in ra và ghi DATA-CHECK.md
"""
import os, sys, json, time, tempfile, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SRC_DIR = os.path.join(ROOT, 'data-export', 'data-footprint')
SRC_LV = os.path.join(SRC_DIR, 'fp_NQ_XCME_Time_20260618-20261215_180d.csv')
SRC_BARS = os.path.join(SRC_DIR, 'fp_NQ_XCME_Time_20260618-20261215_180d_bars.csv')
SRC_Z26 = os.path.join(SRC_DIR, 'fp_NQZ26_XCME_Time_20260826-20261124_90d_bars.csv')
CACHE = os.environ.get('VM5_CACHE', os.path.join(tempfile.gettempdir(), 'vm5_nq'))

TICK = 0.25
ROLL_T = '2026-09-14 22:00:00'          # nến đầu tiên của NQZ26 trong mã liên tục
ROLL_WIN = ('2026-09-13 22:00:00', '2026-09-14 20:59:00')
CUT_T = '2026-12-12 00:00:00'           # bỏ mọi nến từ mốc này (nối NQZ26 -> NQH27)
ROLL_OFFSET_DA_DO = 294.0               # đã đo từ file NQZ26 (DATA-CHECK.md: trung vị 1380 nến khớp phút); dùng khi máy thiếu file đó
JUMP_ADJ_DA_DO = 0.75                   # bước nhảy tại chỗ nối sau khi bù (DATA-CHECK.md) — để soát lại khi dùng số đã đo
SEG_GAP = 4 * 86400
SESS_GAP = 75 * 60                       # đo trên giờ mở nến M30 (xem build())
WEEK_GAP = 30 * 3600
CHUNK = 2_500_000


def ts(s):
    return int(pd.Timestamp(s, tz='UTC').timestamp())


def to_sec(col):
    return pd.to_datetime(col, format='%Y-%m-%d %H:%M:%S').values.astype('datetime64[s]').astype(np.int64)


def fmt(t):
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime('%Y-%m-%d %H:%M')


def ids_from_gaps(t, gap, seg=None):
    brk = np.diff(t) > gap
    if seg is not None:
        brk |= np.diff(seg) != 0
    return np.r_[0, np.cumsum(brk)].astype(np.int32)


def aggregate(t, o, h, l, c, v, d, sess, secs):
    key = t // secs
    st = np.flatnonzero(np.r_[True, (np.diff(key) != 0) | (np.diff(sess) != 0)])
    en = np.r_[st[1:] - 1, len(t) - 1]
    return dict(t=key[st] * secs, o=o[st], h=np.maximum.reduceat(h, st), l=np.minimum.reduceat(l, st),
                c=c[en], v=np.add.reduceat(v, st), delta=np.add.reduceat(d, st),
                a=st.astype(np.int64), b=en.astype(np.int64))


def build():
    t0 = time.time()
    log = []
    def say(*a):
        s = ' '.join(str(x) for x in a); print(s); log.append(s)

    # ---------- nến M1
    bars = pd.read_csv(SRC_BARS, usecols=['bar_idx', 'datetime', 'open', 'high', 'low', 'close',
                                          'bid_vol', 'ask_vol', 'volume'])
    bars['t'] = to_sec(bars['datetime'])
    say(f'bars thô: {len(bars)} nến, {fmt(bars.t.min())} -> {fmt(bars.t.max())}')
    assert bars.bar_idx.is_unique, 'bar_idx trùng'
    ndup = int(bars.t.duplicated().sum())
    if ndup:
        say(f'CẢNH BÁO: {ndup} nến trùng giờ -> giữ nến đầu')
        bars = bars.drop_duplicates('t', keep='first')
    if not bars.t.is_monotonic_increasing:
        say('CẢNH BÁO: bars không sắp theo giờ -> sắp lại')
        bars = bars.sort_values('t', kind='stable')
    for k in ('open', 'high', 'low', 'close'):
        x = bars[k].values * 4
        assert np.all(np.abs(x - np.round(x)) < 1e-6), f'{k}*4 không nguyên'
    ncut = int((bars.t >= ts(CUT_T)).sum())
    bars = bars[bars.t < ts(CUT_T)].reset_index(drop=True)
    say(f'cắt bỏ {ncut} nến từ {CUT_T} UTC; còn {len(bars)}')

    # ---------- ROLL_OFFSET
    co_z26 = os.path.exists(SRC_Z26)
    if co_z26:
        z = pd.read_csv(SRC_Z26, usecols=['datetime', 'close'])
        z['t'] = to_sec(z['datetime'])
    else:                                # không có file NQZ26 riêng: không đo lại được, dùng số đã đo và soát bằng bước nhảy sau bù
        say(f'CẢNH BÁO: thiếu {os.path.basename(SRC_Z26)} -> dùng ROLL_OFFSET đã đo = {ROLL_OFFSET_DA_DO} (DATA-CHECK.md)')
        z = pd.DataFrame(dict(t=np.zeros(0, np.int64), close=np.zeros(0)))
    w0, w1 = ts(ROLL_WIN[0]), ts(ROLL_WIN[1])
    m = bars[(bars.t >= w0) & (bars.t <= w1)][['t', 'close']].merge(z[['t', 'close']], on='t', suffixes=('_nq', '_z'))
    diff = (m.close_z - m.close_nq).values
    if co_z26:
        offset = float(np.round(np.median(diff) / TICK) * TICK)
        say(f'ROLL_OFFSET = {offset} (n={len(diff)} nến khớp phút, khác biệt min/trung vị/max = '
            f'{diff.min()}/{np.median(diff)}/{diff.max()})')
    else:
        offset = ROLL_OFFSET_DA_DO
    # sau mốc nối: mã liên tục phải trùng NQZ26
    rt = ts(ROLL_T)
    m2 = bars[(bars.t >= rt) & (bars.t < rt + 86400 * 5)][['t', 'close']].merge(z[['t', 'close']], on='t', suffixes=('_nq', '_z'))
    d2 = (m2.close_z - m2.close_nq).values
    say(f'sau mốc nối 5 ngày: NQZ26 − NQ liên tục: n={len(d2)}, số nến lệch ≠ 0 = {int((d2 != 0).sum())}')
    # trước mốc nối 5 ngày (ngoài cửa sổ) để thấy ổn định
    m3 = bars[(bars.t >= rt - 86400 * 6) & (bars.t < w0)][['t', 'close']].merge(z[['t', 'close']], on='t', suffixes=('_nq', '_z'))
    d3 = (m3.close_z - m3.close_nq).values
    if len(d3):
        say(f'6 ngày trước cửa sổ: NQZ26 − NQ: n={len(d3)}, min/trung vị/max = {d3.min()}/{np.median(d3)}/{d3.max()}')
    i_last = int(np.flatnonzero(bars.t.values < rt)[-1]); i_first = i_last + 1
    assert bars.t.values[i_first] == rt, f'không có nến đúng {ROLL_T}'
    jump_raw = bars.open.values[i_first] - bars.close.values[i_last]
    say(f'nến trước nối {fmt(bars.t.values[i_last])} close={bars.close.values[i_last]}; '
        f'nến sau nối {fmt(rt)} open={bars.open.values[i_first]}')
    pre = bars.t.values < rt
    for k in ('open', 'high', 'low', 'close'):
        bars.loc[pre, k] = bars.loc[pre, k] + offset
    jump_adj = bars.open.values[i_first] - bars.close.values[i_last]
    say(f'bước nhảy tại nối: trước bù {jump_raw:+.2f}, sau bù {jump_adj:+.2f}')
    assert co_z26 or abs(jump_adj - JUMP_ADJ_DA_DO) < 1e-9, 'bước nhảy sau bù khác số đã đo: file nguồn không còn là file cũ'

    t = bars.t.values.astype(np.int64); n = len(t)
    o, h, l, c = (bars[k].values.astype(np.float64) for k in ('open', 'high', 'low', 'close'))
    v = bars.volume.values.astype(np.float64)
    bid = bars.bid_vol.values.astype(np.float64); ask = bars.ask_vol.values.astype(np.float64)
    nbad = int(np.sum(bid + ask != v))
    say(f'bars: số nến bid_vol+ask_vol ≠ volume: {nbad}')
    delta = ask - bid

    # ---------- segment / phiên / tuần / RTH
    seg = ids_from_gaps(t, SEG_GAP).astype(np.int16)
    # Khoảng trống đo giữa giờ mở NẾN M30 chứa nến M1 (như SzSeries chạy trên M30): nghỉ ngày
    # 20:59 -> 22:00 chỉ là 61 phút giữa hai nến M1, nhưng 20:30 -> 22:00 = 90 phút giữa hai nến M30.
    t30 = t // 1800 * 1800
    sess = ids_from_gaps(t30, SESS_GAP, seg)
    week = ids_from_gaps(t30, WEEK_GAP, seg)
    ny = pd.DatetimeIndex(pd.to_datetime(t, unit='s', utc=True)).tz_convert('America/New_York')
    mins = ny.hour.values * 60 + ny.minute.values
    rth = (mins >= 9 * 60 + 30) & (mins < 16 * 60)

    # ---------- khối lượng theo giá (CSR)
    pos_of = np.full(int(bars.bar_idx.max()) + 1, -1, np.int64)
    pos_of[bars.bar_idx.values] = np.arange(n)
    off_ticks = int(round(offset / TICK))
    P, K, B, A = [], [], [], []
    nraw = ndrop = 0; frac_bad = 0
    for ch in pd.read_csv(SRC_LV, usecols=['bar_idx', 'price', 'bid_vol', 'ask_vol'], chunksize=CHUNK,
                          dtype={'bar_idx': np.int64, 'price': np.float64, 'bid_vol': np.float64, 'ask_vol': np.float64}):
        nraw += len(ch)
        bi = ch.bar_idx.values
        ok = bi < len(pos_of)
        p = np.full(len(bi), -1, np.int64); p[ok] = pos_of[bi[ok]]
        keep = p >= 0; ndrop += int((~keep).sum())
        x = ch.price.values[keep] * 4
        frac_bad += int(np.sum(np.abs(x - np.round(x)) > 1e-6))
        tk = np.round(x).astype(np.int64)
        pk = p[keep]
        tk[t[pk] < rt] += off_ticks
        P.append(pk); K.append(tk)
        B.append(ch.bid_vol.values[keep]); A.append(ch.ask_vol.values[keep])
        print(f'  ... đã đọc {nraw:,} dòng mức giá', flush=True)
    P = np.concatenate(P); K = np.concatenate(K); B = np.concatenate(B); A = np.concatenate(A)
    say(f'mức giá: {nraw:,} dòng thô, bỏ {ndrop:,} dòng (nến bị cắt / không có trong bars), giá*4 không nguyên: {frac_bad}')
    assert frac_bad == 0
    key = P * 1_000_000 + (K - K.min())
    if not np.all(np.diff(key) > 0):
        nd = int(np.sum(np.diff(key) == 0)); unsorted = int(np.sum(np.diff(key) < 0))
        say(f'mức giá: {unsorted} chỗ không tăng dần, {nd} cặp (nến, tick) trùng -> sắp + gộp')
        order = np.argsort(key, kind='stable'); key = key[order]; P = P[order]; K = K[order]; B = B[order]; A = A[order]
        u, st = np.unique(key, return_index=True)
        P = P[st]; K = K[st]; B = np.add.reduceat(B, st); A = np.add.reduceat(A, st)
    lv_ptr = np.searchsorted(P, np.arange(n + 1)).astype(np.int64)
    lv_tick = K.astype(np.int32); lv_bid = B.astype(np.float32); lv_ask = A.astype(np.float32)
    assert np.allclose(lv_bid, B) and np.allclose(lv_ask, A)
    say(f'CSR: {len(lv_tick):,} mức, nến không có mức: {int(np.sum(np.diff(lv_ptr) == 0))}')

    # ---------- bảng phiên
    S = int(sess[-1]) + 1
    st = np.flatnonzero(np.r_[True, np.diff(sess) != 0]); en = np.r_[st[1:] - 1, n - 1]
    s_vol = np.add.reduceat(v, st); s_nbar = (en - st + 1).astype(np.int32)
    s_seg = seg[st].astype(np.int16); s_week = week[st]
    s_date = np.array([d.strftime('%Y-%m-%d') for d in ny[en]])
    s_thin = np.zeros(S, bool)
    for g in np.unique(s_seg):
        mk = s_seg == g
        s_thin[mk] = s_vol[mk] < 0.5 * np.median(s_vol[mk])

    m5 = aggregate(t, o, h, l, c, v, delta, sess, 300)
    m30 = aggregate(t, o, h, l, c, v, delta, sess, 1800)
    # s_U: trung bình biên M30 của tối đa 5 phiên đã đóng liền trước, cùng segment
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
    meta = dict(ROLL_OFFSET=offset, roll_time_utc=ROLL_T, roll_window_utc=list(ROLL_WIN), roll_n_match=int(len(diff)),
                jump_raw=float(jump_raw), jump_adj=float(jump_adj), cut_from_utc=CUT_T, tick=TICK, n_bars=n,
                n_levels=int(len(lv_tick)), n_sess=S, segments=segs,
                sources=dict(levels=SRC_LV, bars=SRC_BARS, nqz26=SRC_Z26),
                created=dt.datetime.now().isoformat(timespec='seconds'), build_log=log)
    with open(os.path.join(CACHE, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    say(f'xong trong {time.time() - t0:.1f}s -> {CACHE}')
    for s in segs: say(f'  segment {s}')


def check():
    sys.path.insert(0, HERE)
    import lib
    t0 = time.time(); D = lib.load(); tload = time.time() - t0
    meta = json.load(open(os.path.join(CACHE, 'meta.json'), encoding='utf-8'))
    out = []
    def say(s=''):
        print(s); out.append(s)

    say('# Kiểm tra bộ đệm NQ M1 — vung_manh_m5')
    say(f'\nTạo lúc {meta["created"]}; bộ đệm `{CACHE}` (ngoài repo, dựng lại bằng `python prep.py`).')
    say('\n## Nối hợp đồng và cắt')
    say(f'- ROLL_OFFSET = **{meta["ROLL_OFFSET"]:+.2f}** điểm (trung vị close NQZ26 − close NQ liên tục, '
        f'{meta["roll_n_match"]} nến M1 cùng phút, {meta["roll_window_utc"][0]} → {meta["roll_window_utc"][1]} UTC), '
        f'cộng vào mọi giá trước {meta["roll_time_utc"]} UTC.')
    say(f'- Bước nhảy open({meta["roll_time_utc"][:16]}) − close nến liền trước: trước bù {meta["jump_raw"]:+.2f}, '
        f'sau bù **{meta["jump_adj"]:+.2f}**.')
    say(f'- Cắt bỏ mọi nến từ {meta["cut_from_utc"]} UTC (nối NQZ26 → NQH27).')
    say('\n## Kích thước')
    say(f'- n = {D.n:,} nến M1, {fmt(D.t[0])} → {fmt(D.t[-1])} UTC; {len(D.lv_tick):,} mức giá; '
        f'{len(D.m5_t):,} nến M5; {len(D.m30_t):,} nến M30.')
    for s in meta['segments']:
        say(f'- Segment {s["seg"]}: {s["first"]} → {s["last"]} UTC, {s["n_bars"]:,} nến, '
            f'{s["n_sess"]} phiên, {s["n_week"]} tuần.')
    th = np.flatnonzero(D.s_thin)
    say(f'- Phiên mỏng (`s_thin`, volume < 50 % trung vị segment): {len(th)} — ' +
        ', '.join(f'{D.s_date[k]} ({D.s_nbar[k]} nến, {D.s_vol[k] / np.median(D.s_vol[D.s_seg == D.s_seg[k]]):.0%})' for k in th))
    say(f'- Phiên ít nến bất thường (< 600 nến): ' +
        (', '.join(f'{D.s_date[k]} ({fmt(D.t[D.s_a[k]])}→{fmt(D.t[D.s_b[k]])}, {D.s_nbar[k]} nến)'
                   for k in np.flatnonzero(D.s_nbar < 600)) or 'không có'))

    say('\n## Khớp khối lượng theo giá (mẫu ngẫu nhiên)')
    rs = np.random.default_rng(7); idx = rs.choice(D.n, 3000, replace=False)
    okv = okh = okl = 0; empty = 0
    for i in idx:
        s, e = D.lv_ptr[i], D.lv_ptr[i + 1]
        if e == s:
            empty += 1; continue
        okv += abs(float(D.lv_bid[s:e].sum() + D.lv_ask[s:e].sum()) - D.v[i]) < 1e-6
        okh += D.price(D.lv_tick[e - 1]) == D.h[i]
        okl += D.price(D.lv_tick[s]) == D.l[i]
    say(f'- 3 000 nến ngẫu nhiên: tổng lv_bid+lv_ask == v: {okv}/{3000 - empty} '
        f'({okv / (3000 - empty):.2%}); mức cao nhất == high: {okh / (3000 - empty):.2%}; '
        f'mức thấp nhất == low: {okl / (3000 - empty):.2%}; nến rỗng mức: {empty}.')
    sv = np.add.reduceat((D.lv_bid + D.lv_ask).astype(np.float64), D.lv_ptr[:-1].clip(max=len(D.lv_tick) - 1))
    has = np.diff(D.lv_ptr) > 0
    sv = np.where(has, sv, 0)
    say(f'- Toàn bộ {D.n:,} nến: volume khớp {np.mean(np.abs(sv - D.v) < 1e-6):.4%}; '
        f'nến lệch: {int(np.sum(np.abs(sv - D.v) >= 1e-6))}.')
    tk_ok = np.all(np.diff(D.lv_tick)[np.repeat(np.arange(D.n), np.diff(D.lv_ptr))[1:] ==
                                       np.repeat(np.arange(D.n), np.diff(D.lv_ptr))[:-1]] > 0)
    say(f'- Tick trong mỗi nến tăng dần nghiêm ngặt: {bool(tk_ok)}; giá nến ×4 nguyên: '
        f'{bool(np.all(np.abs(np.r_[D.o, D.h, D.l, D.c] * 4 - np.round(np.r_[D.o, D.h, D.l, D.c] * 4)) < 1e-9))}.')

    say('\n## Lỗ trong phiên')
    g = np.diff(D.t); same = np.diff(D.sess) == 0
    holes = np.flatnonzero(same & (g > 300))
    say(f'- Số lỗ > 5 phút giữa hai nến cùng phiên: {len(holes)}' + (
        ' — ' + ', '.join(f'{fmt(D.t[i])}→{fmt(D.t[i + 1])} ({g[i] // 60} ph)' for i in holes[:30]) if len(holes) else ''))
    say(f'- Lỗ 2–5 phút trong phiên: {int(np.sum(same & (g > 60) & (g <= 300)))}; '
        f'lỗ 1 phút (thiếu 1 nến) không đếm riêng.')
    bg = np.flatnonzero(~same)
    say('- Khoảng nghỉ giữa phiên (giờ UTC nến cuối → nến đầu, số lần): ' + ', '.join(
        f'{a}→{b}: {c}' for (a, b), c in sorted(pd.Series([(fmt(D.t[i])[11:], fmt(D.t[i + 1])[11:]) for i in bg]).value_counts().items())))

    say('\n## Đơn vị U (s_U, trung bình biên M30 của ≤ 5 phiên trước, cùng segment)')
    fin = np.isfinite(D.s_U)
    say(f'- Phiên có s_U hữu hạn: {int(fin.sum())}/{len(D.s_U)}.')
    mon = pd.Series(D.s_U[fin], index=[d[:7] for d in D.s_date[fin]]).groupby(level=0).median()
    say('- Trung vị theo tháng: ' + '; '.join(f'{k}: {v:.1f}' for k, v in mon.items()))

    say('\n## Bất thường')
    say('- Phiên tách khi khoảng trống giữa giờ mở **nến M30** > 75 phút (như SzSeries chạy trên M30). Đo trên M1 '
        'thì nghỉ ngày chỉ là 61 phút (20:59 → 22:00) nên luật 75 phút không tách được phiên.')
    say(f'- Phiên đầu mỗi segment bị cụt: {fmt(D.t[D.s_a[0]])} ({D.s_nbar[0]} nến) và '
        f'{fmt(D.t[D.s_a[D.s_seg == 1][0]])} ({D.s_nbar[D.s_seg == 1][0]} nến); vẫn được tính vào s_U của các phiên sau.')
    bad = np.flatnonzero(np.abs(D.bid + D.ask - D.v) > 1e-6)
    say(f'- {len(bad)} nến có volume > bid_vol + ask_vol (khối lượng không phân loại, tổng '
        f'{(D.v - D.bid - D.ask)[bad].sum():.0f} hợp đồng = {(D.v - D.bid - D.ask)[bad].sum() / D.v.sum():.3%}); '
        f'lv_bid+lv_ask luôn khớp bid+ask của nến.')
    big = np.flatnonzero((D.h - D.l) > 300)
    say('- Nến M1 biên > 300 điểm: ' + ', '.join(f'{fmt(D.t[i])} (H {D.h[i]}, L {D.l[i]})' for i in big)
        + ' — có y hệt trong file NQZ26 riêng, không phải lỗi nối.')
    jp = np.flatnonzero(np.abs(D.o[1:] - D.c[:-1]) > 150)
    say('- Bước nhảy open − close trước > 150 điểm: ' + ', '.join(f'{fmt(D.t[i + 1])} ({D.o[i + 1] - D.c[i]:+.2f})' for i in jp))

    say('\n## Bộ đệm')
    sz = sum(os.path.getsize(os.path.join(CACHE, f)) for f in os.listdir(CACHE))
    say(f'- Dung lượng {sz / 1e6:.1f} MB; `lib.load()` mất {tload:.2f} s.')
    a, b = D.s_a[10], D.s_b[10]; t1 = time.time(); tk, vv, bb, aa = D.profile(a, b)
    say(f'- profile() phiên {D.s_date[10]} ({b - a + 1} nến): {len(tk)} tick, tổng {vv.sum():.0f} vs s_vol {D.s_vol[10]:.0f} '
        f'(lệch = volume không phân loại); '
        f'{(time.time() - t1) * 1000:.1f} ms.')
    with open(os.path.join(HERE, 'DATA-CHECK.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    check() if '--check' in sys.argv else build()
