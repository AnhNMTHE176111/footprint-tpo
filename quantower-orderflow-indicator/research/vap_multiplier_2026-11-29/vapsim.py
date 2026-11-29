"""Mô phỏng tool VAP Multiplier Recommendation của CORVEN (nhân quả, từng nến). Dùng numpy cho nhanh; ref_vap.py là bản chuẩn thuần."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '../../../data-export/data-footprint/')
FILES = {'NQ': ('fp_NQZ26_XCME_Time_20260826-20261124_90d', 0.25, '2026-09-14'),
         'GC': ('fp_GCZ26_XCEC_Time_20260811-20261109_90d', 0.1, '2026-08-11'),
         'GC18': ('fp_GCZ26_XCEC_Time_20261108-20261118_9d16h', 0.1, '2026-11-08')}
MMAX = 400

def bars(sym, mins=1):
    f, tick, since = FILES[sym]
    B = pd.read_csv(DATA + f + '_bars.csv', usecols=['datetime', 'open', 'high', 'low', 'close', 'volume'])
    B['t'] = pd.to_datetime(B.datetime); B = B[B.t >= since]
    for c in ('open', 'high', 'low', 'close'): B[c] = np.round(B[c] / tick).astype(np.int64)
    if mins != 1:
        g = B.groupby(B.t.dt.floor(f'{mins}min'))
        B = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), volume=g.volume.sum())).reset_index()
    return B[['t', 'open', 'high', 'low', 'close', 'volume']].sort_values('t').reset_index(drop=True)

def ceil_div(a, m): return -((-a) // m)

class Sim:
    """avg(i, m) = số hàng TB của tối đa 50 nến đóng gần nhất kết thúc ở nến i (cách đếm Round Up của file .cpp)."""
    def __init__(self, H, L, lookback=50, minvalid=40, mmax=MMAX):
        self.n = len(H); self.lb = lookback; self.mv = min(minvalid, lookback); self.mmax = mmax
        self.H = np.asarray(H, np.int64); self.L = np.asarray(L, np.int64); self.cs = {}
    def _cs(self, m):
        c = self.cs.get(m)
        if c is None:
            lv = ceil_div(self.H, m) - ceil_div(self.L, m) + 1
            c = np.concatenate([[0], np.cumsum(lv)]); self.cs[m] = c
        return c
    def avg(self, i, m):
        a = max(0, i - self.lb + 1); nv = i - a + 1
        if nv < self.mv: return None
        c = self._cs(m); return (c[i + 1] - c[a]) / nv
    def suggest(self, i, m, tmin, tmax):
        """Một lần bấm của tool: trả (trạng thái, m đề xuất, avg)."""
        av = self.avg(i, m)
        if av is None: return 'insufficient', m, None
        if tmin <= av <= tmax: return 'keep', m, av
        mid = (tmin + tmax) * 0.5
        est = int(np.floor(m * (av / mid) + 0.5)); est = max(est, 1)
        if av > tmax:
            if est <= m: est = m + 1
            return 'increase', min(est, self.mmax), av
        if est >= m: est = max(1, m - 1)
        return ('decrease' if est < m else 'keep'), est, av
    def settle(self, i, m, tmin, tmax, maxit=16):
        """'Chỉnh rồi check lại': lặp đề xuất tới khi Keep. Nếu đề xuất quay lại một m đã thử (không m nào vào được band):
        giữ m ban đầu nếu nó nằm trong vòng lặp, ngược lại lấy m đã thử có |avg - mid| nhỏ nhất (hoà: m lớn hơn)."""
        mid = (tmin + tmax) * 0.5; seen = {}; m0 = m
        for _ in range(maxit):
            st, m2, av = self.suggest(i, m, tmin, tmax)
            if st in ('insufficient', 'keep'): return m
            seen[m] = av
            if m2 in seen: break
            m = m2
        else:
            return m
        if m0 in (m, m2): return m0
        return min((m, m2), key=lambda k: (abs(seen[k] - mid), -k))
    def run(self, tmin, tmax, m0=1, start=0, t=None, gap_min=None, stateless=False):
        """m[i] = multiplier dùng CHO nến i (quyết định từ các nến đã đóng <= i-1).
        t + gap_min: mốc neo = nến mở sau nến trước >= gap_min phút -> đặt lại m = m0 rồi mới lặp đề xuất (kết quả không phụ thuộc lịch sử trước mốc).
        stateless: nến nào cũng đặt lại m = m0 trước khi lặp."""
        out = np.zeros(self.n, np.int64); m = m0
        anchor = np.zeros(self.n, bool)
        if t is not None and gap_min is not None:
            tt = np.asarray(t).astype('datetime64[s]').astype(np.int64); anchor[1:] = (tt[1:] - tt[:-1]) >= gap_min * 60
        lb = self.lb
        for i in range(start, self.n):
            if i - 1 >= start:
                if stateless or anchor[i]: m = m0
                self.lb = min(lb, i - start)
                if i - start >= self.mv: m = self.settle(i - 1, m, tmin, tmax)
                self.lb = lb
            out[i] = m
        return out
