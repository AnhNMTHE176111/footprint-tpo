"""Bước 2: bảng theo PHÍA NẾN (mỗi nến 2 dòng: đỉnh s=+1, đáy s=-1), soi gương để mọi thứ đọc như ĐỈNH.
Đặc trưng NHÂN QUẢ (chỉ dùng nến đã đóng tới nến i) + KẾT QUẢ (tương lai, chỉ để gắn nhãn).
Đơn vị giá = atr = TB (high - low) của 20 nến đóng trước (tick)."""
import numpy as np, pandas as pd, feat
KMAX = 60

def roll_max_prev(x, n):
    """max của x[i-n..i-1] (không gồm i); thiếu thì nan."""
    s = pd.Series(x); return s.shift(1).rolling(n, min_periods=n).max().values
def roll_min_incl(x, n): return pd.Series(x).rolling(n + 1, min_periods=n + 1).min().values

def future(x, K):
    """ma trận [i, j] = x[i+1+j], j < K; ngoài mảng = nan."""
    n = len(x); pad = np.r_[x.astype(float), np.full(K + 1, np.nan)]
    idx = np.arange(n)[:, None] + 1 + np.arange(K)[None, :]
    return pad[idx]

def build(sym, mins):
    D = feat.build(sym, mins); n = len(D['t'])
    t = pd.Series(D['t']); gap = t.diff().dt.total_seconds().div(60).fillna(0).values
    seg = np.cumsum(gap >= mins + 30)                         # đoạn liên tục (nghỉ phiên >= 30 phút thì sang đoạn mới)
    rng = (D['h'] - D['l']).astype(float)
    atr = pd.Series(rng).shift(1).rolling(20, min_periods=20).mean().values
    cvd = np.cumsum(np.nan_to_num(D['delta']))
    out = []
    for s in (1, -1):
        hi = (D['h'] if s > 0 else -D['l']).astype(float); lo = (D['l'] if s > 0 else -D['h']).astype(float)
        o = s * D['o'].astype(float); c = s * D['c'].astype(float)
        S = D['aT'] if s > 0 else D['bB']; OP = D['bT'] if s > 0 else D['aB']; w = D['wT'] if s > 0 else D['wB']
        rb = D['rowBase']; vb = D['volBase']
        d = pd.DataFrame(dict(i=np.arange(n), t=D['t'], s=s, seg=seg, m=D['m'], atr=atr, L=hi, c=c,
            hour=t.dt.hour.values, has=D['has'] & (D['h'] > D['l']) & ~np.isnan(rb) & (atr > 0)))
        for j in range(feat.NJ): d[f's{j}'] = S[:, j] / rb
        d['max2'] = S[:, :2].max(1) / rb; d['max3'] = S[:, :3].max(1) / rb; d['max4'] = S[:, :4].max(1) / rb
        d['sum3'] = S[:, :3].sum(1) / rb; d['op3'] = OP[:, :3].sum(1) / rb
        own = D['tot'] / np.maximum(1, D['nrows'])
        d['own3'] = S[:, :3].max(1) / own                    # so với volume TB mỗi hàng của CHÍNH nến
        d['wrows'] = w; d['nrows'] = D['nrows']
        d['vrel'] = D['tot'] / vb
        d['dstop'] = (hi - c) / atr                           # khoảng từ giá đóng tới mức (đỉnh nến)
        d['wick'] = (hi - np.maximum(o, c)) / atr
        d['rng'] = rng / atr; d['body'] = (c - o) / atr
        d['dlt'] = s * D['delta'] / D['tot']                  # delta nến theo chiều phe kiệt sức (đỉnh: + = buy trội)
        sd = pd.Series(s * np.nan_to_num(D['delta'])); sv = pd.Series(np.nan_to_num(D['tot']))
        d['dlt3p'] = (sd.shift(1).rolling(3).sum() / sv.shift(1).rolling(3).sum()).values   # delta 3 nến trước
        for N in (5, 10, 20, 50):
            ph = roll_max_prev(hi, N)
            d[f'isHi{N}'] = hi >= ph                          # đỉnh nến này >= đỉnh N nến trước
            d[f'gap{N}'] = (ph - hi) / atr                    # > 0: còn dưới đỉnh N nến
            d[f'run{N}'] = (hi - roll_min_incl(lo, N)) / atr  # đã đi lên bao nhiêu trong N nến tới đỉnh này
        for k in (5, 10, 20): d[f'tr{k}'] = (c - pd.Series(c).shift(k).values) / atr
        # ---- tương lai (gắn nhãn) ----
        FH = future(hi, KMAX); FL = future(lo, KMAX); FS = future(seg, KMAX)
        bad = ~(FS == seg[:, None])                           # nến tương lai ngoài đoạn liên tục
        swept = (FH >= hi[:, None] + 1) & ~bad
        ts = np.where(swept.any(1), swept.argmax(1) + 1, KMAX + 1)       # nến thứ mấy thì bị quét (1 = nến ngay sau)
        d['t_sweep'] = ts
        d['n_ok'] = (~bad).sum(1)                             # số nến tương lai còn trong đoạn
        for X in (1, 2, 3, 4, 6):
            hit = (FL <= (c - X * atr)[:, None]) & ~bad
            tt = np.where(hit.any(1), hit.argmax(1) + 1, KMAX + 1)
            d[f't_tg{X}'] = tt
            up = (FH >= (c + X * atr)[:, None]) & ~bad
            d[f't_up{X}'] = np.where(up.any(1), up.argmax(1) + 1, KMAX + 1)   # đi TIẾP X atr (từ giá đóng) — cho phép thử đối xứng
        # đi ngược xa nhất (tính từ giá đóng) trước khi bị quét, trong K nến
        for K in (20, 60):
            jj = np.arange(K)[None, :] + 1
            alive = (jj < ts[:, None]) & ~bad[:, :K]          # nến trước nến quét
            fl = np.where(alive, FL[:, :K], np.inf)
            d[f'mfe{K}'] = np.maximum(0, (c - fl.min(1)) / atr)
        for K in (5, 10, 20):
            cK = pd.Series(c).shift(-K).values; okK = pd.Series(seg).shift(-K).values == seg
            d[f'ret{K}'] = np.where(okK, (c - cK) / atr, np.nan)          # > 0: giá đi NGƯỢC phe kiệt sức (đỉnh -> giảm)
        out.append(d)
    return pd.concat(out, ignore_index=True)

def outcome(d, X=2, K=20):
    """R = đi ngược >= X atr (từ giá đóng) TRƯỚC khi mức bị quét, trong K nến. Cùng nến vừa quét vừa chạm đích: tính là KHÔNG."""
    return ((d[f't_tg{X}'] <= K) & (d[f't_tg{X}'] < d.t_sweep)).values
def hold(d, K=20): return (d.t_sweep > K).values
def valid(d, K=20): return (d.has & (d.n_ok >= K)).values

if __name__ == '__main__':
    for sym in ('NQ',):   # 2026-12-02: bỏ GC, chỉ NQ
        for mins in (1, 5):
            d = build(sym, mins); v = d[valid(d)]
            print(sym, mins, len(v), 'R2', outcome(v).mean().round(4), 'hold20', hold(v).mean().round(4), 'atr med', v.atr.median())
