"""KIỆT SỨC v2 — bản Python CHUẨN (chỉ thư viện chuẩn, tuần tự từng nến) để đối chiếu C# = Python. Xem SPEC.md.
CHỈ áp cho NQ / MNQ (hàng cố định M = 8 tick). Mã khác giữ luật hiện tại.

Mỗi nến ĐÓNG, mỗi phía (đỉnh = kiệt sức buy soi Ask, đáy = kiệt sức sell soi Bid):
  chuẩn  = luật hiện tại: 3 hàng sát cực trị đều <= 0,35 x rowBase; râu >= 2 hàng; volume nến >= 0,80 x volBase
  nới    = k hàng sát cực trị đều <= LOOSE_SMALL x rowBase; râu >= LOOSE_WICK hàng; volume nến >= LOOSE_VOL x volBase;
           k = 3 / 2 / 1 theo số hàng TB mỗi nến của ATR_BARS nến đóng trước (>= 9 / >= 6 / nhỏ hơn) — nến ngắn thì soi ít hàng hơn
  bối cảnh (chỉ dùng nến đã đóng, tính tới hết nến đang xét):
    'wave' (ủng hộ đà): còn một dấu CÙNG PHÍA đã vẽ trong WAVE_BARS nến trước, mức của nó chưa bị quét, và giá đã đi ngược >= MOVE_ATR x atr
                        kể từ giá đóng của nến dấu đó
    'end'  (cuối đà)  : cực trị nến là cực trị END_BARS nến VÀ quãng đi tới cực trị này trong END_BARS nến >= END_ATR x atr
    'plain'           : không thuộc hai loại trên
  VẼ dấu khi: chuẩn (mọi bối cảnh)  HOẶC  nới và bối cảnh là 'wave' / 'end'.   Ưu tiên tên bối cảnh: wave > end > plain.
atr = TB (high - low) của ATR_BARS nến đóng ngay trước (tick); chưa đủ ATR_BARS nến thì bối cảnh = 'plain' và dấu không làm mốc 'wave'.

Chạy: python ref_rule_v2.py --levels <fp_*.csv> --tick 0.25 [--from "2026-11-05 00:00" --to "2026-11-06 23:59"] --out marks.csv
File ra: t,kind,price,tier,context   (kind exhT/exhB; price = high/low nến; tier strict/loose; context wave/end/plain). Giờ = giờ trong file (UTC).
"""
M, ROWS = 8, 3
STRICT_SMALL, STRICT_VOL, STRICT_WICK = 0.35, 0.80, 2
LOOSE_SMALL, LOOSE_VOL, LOOSE_WICK = 0.35, 0.80, 1
LOOSE_ROWS_HI, LOOSE_ROWS_MID = 9.0, 6.0     # số hàng soi của dấu nới: 3 nếu nến gần đây TB >= 9 hàng; 2 nếu >= 6; còn lại 1
BASE_BARS, BASE_MIN = 20, 5
ATR_BARS = 20
END_BARS, END_ATR = 20, 4.0
WAVE_BARS, MOVE_ATR = 30, 2.0
SWEEP_TICKS = 1


def row_of(tick, m=M):
    return (tick + m // 2) // m          # hàng = bội số gần nhất của m (nửa thì lên); // của Python làm tròn XUỐNG kể cả số âm


def group_rows(cells, m=M):
    """cells: list (tick, bid, ask, vol). Trả dict hàng -> [ask, bid, vol], chỉ ô vol > 0."""
    g = {}
    for tk, b, a, v in cells:
        if v <= 0: continue
        r = row_of(tk, m); x = g.get(r)
        if x is None: g[r] = [a, b, v]
        else: x[0] += a; x[1] += b; x[2] += v
    return g


def footprint_side(o, h, l, c, g, row_base, vol_base, k_loose, m=M):
    """Trả ((chuẩn đỉnh, nới đỉnh), (chuẩn đáy, nới đáy)). Chưa đủ nền / nến không có giao dịch / high <= low: tất cả False."""
    F = ((False, False), (False, False))
    if not g or h <= l or row_base is None or vol_base is None or not row_base > 0: return F
    rH, rL = row_of(h, m), row_of(l, m)
    tot = 0.0
    for r in sorted(g): tot += g[r][2]
    maxT = 0.0; maxB = 0.0; looT = 0.0; looB = 0.0       # max trên ROWS hàng (chuẩn) và trên k_loose hàng (nới)
    for j in range(ROWS):
        if rH - j >= rL and (rH - j) in g: maxT = max(maxT, g[rH - j][0])       # Ask
        if rL + j <= rH and (rL + j) in g: maxB = max(maxB, g[rL + j][1])       # Bid
        if j + 1 == k_loose: looT = maxT; looB = maxB
    wT = rH - row_of(max(o, c), m); wB = row_of(min(o, c), m) - rL

    def side(mx, mxl, w):
        st = tot >= STRICT_VOL * vol_base and w >= STRICT_WICK and mx <= STRICT_SMALL * row_base
        lo = k_loose > 0 and tot >= LOOSE_VOL * vol_base and w >= LOOSE_WICK and mxl <= LOOSE_SMALL * row_base
        return st, lo
    return side(maxT, looT, wT), side(maxB, looB, wB)


def bar_stats(g):
    """(volume TB mỗi hàng có giao dịch, tổng volume); None nếu nến không có giao dịch. Cộng theo hàng tăng dần."""
    if not g: return None
    tot = 0.0
    for r in sorted(g): tot += g[r][2]
    return tot / len(g), tot


class State:
    def __init__(self):
        self.qm = []; self.qv = []            # nền: (volume TB mỗi hàng, tổng volume) của tối đa BASE_BARS nến đóng gần nhất CÓ giao dịch
        self.hl = []                          # (high, low) của tối đa max(ATR_BARS, END_BARS) nến đóng gần nhất (mọi nến)
        self.anc = {True: [], False: []}      # mốc 'wave' theo phía: [idx, mức (tick), giá đóng (tick), atr lúc đó, đã_đi_ngược]
        self.idx = -1
        self.last = {}


def step(S, o, h, l, c, cells):
    """Xét MỘT nến đã đóng. Trả list dấu của nến: (top: bool, tier 'strict'/'loose', context 'wave'/'end'/'plain'), đỉnh trước đáy sau.
    Kèm S.last = cờ từng phía (để đo): strict, loose, end, wave, shown."""
    S.idx += 1; i = S.idx
    rb = sum(S.qm) / len(S.qm) if len(S.qm) >= BASE_MIN else None       # cộng từ cũ tới mới
    vb = sum(S.qv) / len(S.qv) if len(S.qv) >= BASE_MIN else None
    g = group_rows(cells)
    atr = None; k_loose = 0
    if len(S.hl) >= ATR_BARS:
        s = 0; sr = 0
        for hh, ll in S.hl[-ATR_BARS:]: s += hh - ll; sr += row_of(hh) - row_of(ll) + 1     # tổng số nguyên
        atr = s / float(ATR_BARS)
        if not atr > 0: atr = None
        rows_avg = sr / float(ATR_BARS)                               # số hàng TB mỗi nến của ATR_BARS nến đóng trước
        k_loose = 3 if rows_avg >= LOOSE_ROWS_HI else 2 if rows_avg >= LOOSE_ROWS_MID else 1
    fp = footprint_side(o, h, l, c, g, rb, vb, k_loose)
    # 1) cập nhật mốc 'wave' bằng nến i: quá WAVE_BARS nến -> bỏ; quét -> bỏ; chạm đích đi ngược -> bật cờ. (Nến vừa quét vừa chạm đích: bỏ.)
    for top in (True, False):
        keep = []
        for a in S.anc[top]:
            if i - a[0] > WAVE_BARS: continue
            if (h >= a[1] + SWEEP_TICKS) if top else (l <= a[1] - SWEEP_TICKS): continue
            if not a[4]:
                if top: a[4] = l <= a[2] - MOVE_ATR * a[3]
                else:   a[4] = h >= a[2] + MOVE_ATR * a[3]
            keep.append(a)
        S.anc[top] = keep
    # 2) bối cảnh + quyết định vẽ
    out = []; S.last = {}
    for k, top in enumerate((True, False)):
        strict, loose = fp[k]
        wave = False; end = False
        if atr is not None:
            wave = any(a[4] for a in S.anc[top])
            if len(S.hl) >= END_BARS:
                w = S.hl[-END_BARS:]
                if top: end = h >= max(x[0] for x in w) and (h - min(l, min(x[1] for x in w))) >= END_ATR * atr
                else:   end = l <= min(x[1] for x in w) and (max(h, max(x[0] for x in w)) - l) >= END_ATR * atr
        ctx = 'wave' if wave else 'end' if end else 'plain'
        shown = strict or (loose and ctx != 'plain')
        S.last[top] = dict(strict=strict, loose=loose, end=end, wave=wave, shown=shown)
        if shown:
            out.append((top, 'strict' if strict else 'loose', ctx))
            if atr is not None: S.anc[top].append([i, h if top else l, c, atr, False])     # dấu mới làm mốc cho các nến SAU
    # 3) nến đóng nộp nền
    st = bar_stats(g)
    if st:
        S.qm.append(st[0]); S.qv.append(st[1])
        if len(S.qm) > BASE_BARS: del S.qm[0]; del S.qv[0]
    S.hl.append((h, l))
    if len(S.hl) > max(ATR_BARS, END_BARS): del S.hl[0]
    return out


def run(bars):
    """bars: list (o, h, l, c, cells) theo thời gian. Trả (list dấu từng nến, list cờ từng nến)."""
    S = State(); marks = []; flags = []
    for o, h, l, c, cells in bars:
        marks.append(step(S, o, h, l, c, cells)); flags.append(S.last)
    return marks, flags


def load_csv(levels_csv, tick, t_from=None, t_to=None):
    """Đọc fp_*.csv + _bars.csv -> list (t, o, h, l, c, cells): MỌI nến của file bars (nến không có footprint: cells rỗng), cells theo tick tăng dần."""
    import csv
    cells = {}
    with open(levels_csv, newline='') as f:
        for r in csv.DictReader(f):
            t = r['datetime']
            if (t_from and t < t_from) or (t_to and t > t_to): continue
            v = float(r['volume'])
            if v > 0: cells.setdefault(t, []).append((int(round(float(r['price']) / tick)), float(r['bid_vol']), float(r['ask_vol']), v))
    out = []
    with open(levels_csv.replace('.csv', '_bars.csv'), newline='') as f:
        for r in csv.DictReader(f):
            t = r['datetime']
            if (t_from and t < t_from) or (t_to and t > t_to): continue
            out.append((t, *(int(round(float(r[k]) / tick)) for k in ('open', 'high', 'low', 'close')), sorted(cells.get(t, []))))
    out.sort(key=lambda x: x[0]); return out


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--levels', required=True); ap.add_argument('--tick', type=float, default=0.25)
    ap.add_argument('--from', dest='t_from'); ap.add_argument('--to', dest='t_to'); ap.add_argument('--out', required=True); a = ap.parse_args()
    B = load_csv(a.levels, a.tick, a.t_from, a.t_to); marks, _ = run([b[1:] for b in B])
    nl = chr(10); cnt = {}
    with open(a.out, 'w') as f:
        f.write('t,kind,price,tier,context' + nl)
        for b, ms in zip(B, marks):
            for top, tier, ctx in ms:
                f.write('%s,%s,%s,%s,%s' % (b[0][:16], 'exhT' if top else 'exhB', repr(round((b[2] if top else b[3]) * a.tick, 10)), tier, ctx) + nl)
                cnt[tier + '/' + ctx] = cnt.get(tier + '/' + ctx, 0) + 1
    print('%d nen | %d dau | %s -> %s' % (len(B), sum(cnt.values()), sorted(cnt.items()), a.out))
