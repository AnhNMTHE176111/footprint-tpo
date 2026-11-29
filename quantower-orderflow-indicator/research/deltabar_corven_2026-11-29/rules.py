"""Hai luật tô NẾN DELTA, tính trên bảng nến (cột: delta, volume, open, close). Trả về mảng dấu: +1 xanh, -1 đỏ, 0 không tô.

cur_rule  = luật đang chạy trong OrderFlowBubbles.cs (dòng ~704-711): nền 100 nến đã đóng, cần >= 40 nến;
            volume >= 20, volume >= 0,8 x trung vị volume, |delta/volume| >= 0,30, ModZ(|delta|) >= 3,0; màu theo dấu delta.
ref_rule  = luật đề xuất (khớp chart CORVEN): |delta| >= K x trung bình |delta| của N nến đã đóng liền trước (N = 15, K = 2,0)
            VÀ delta cùng chiều nến (delta > 0 và close > open -> xanh; delta < 0 và close < open -> đỏ)."""
import numpy as np, pandas as pd


def cur_rule(b, base=100, min_bars=40, vol_floor=20, vol_gate=0.8, dp_floor=0.30, sig_z=3.0, detail=False):
    d = b.delta.values.astype(float); v = b.volume.values.astype(float); ad = np.abs(d); n = len(b)
    out = np.zeros(n, int); Z = np.full(n, np.nan); MV = np.full(n, np.nan)
    for i in range(n):
        lo = max(0, i - base)
        if i - lo < min_bars: continue
        w = ad[lo:i]; med = np.median(w); mad = np.median(np.abs(w - med)); mv = np.median(v[lo:i])
        z = 0.6745 * (ad[i] - med) / mad if mad > 1e-9 else ((ad[i] - med) / med if med > 1e-9 else 0.0)
        Z[i] = z; MV[i] = mv
        if v[i] >= vol_floor and v[i] >= mv * vol_gate and abs(d[i] / v[i]) >= dp_floor and z >= sig_z: out[i] = 1 if d[i] > 0 else -1
    return (out, Z, MV) if detail else out


def ref_rule(b, n=15, k=2.0, same_dir=True, detail=False):
    d = b.delta.values.astype(float); ad = pd.Series(np.abs(d))
    base = ad.shift(1).rolling(n, min_periods=n).mean().values      # chưa đủ N nến -> NaN -> không tô
    with np.errstate(invalid='ignore'): big = ad.values >= k * base
    up = b.close.values > b.open.values; dn = b.close.values < b.open.values
    if same_dir: out = np.where(big & (d > 0) & up, 1, np.where(big & (d < 0) & dn, -1, 0))
    else: out = np.where(big & (d > 0), 1, np.where(big & (d < 0), -1, 0))
    return (out, ad.values / base) if detail else out
