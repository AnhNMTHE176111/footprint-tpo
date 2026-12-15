"""Nạp bộ đệm M1 do prep.py (NQ) / prep_gc.py (GC) dựng (giá đã bù nối hợp đồng, giờ UTC).
Bước giá `tick` và số tick mỗi hàng profile `row_ticks` đọc từ meta.json (mặc định 0,25 và 8 như NQ)."""
import os, json, tempfile
import numpy as np

CACHE = os.environ.get('VM5_CACHE', os.path.join(tempfile.gettempdir(), 'vm5_nq'))
TICK = 0.25          # mặc định khi meta.json không có 'tick'
ROW_TICKS = 8        # mặc định khi meta.json không có 'row_ticks'


def tpp_of(tick):
    """Số tick trong một đơn vị giá (4 với 0,25; 10 với 0,1) — mọi đổi tick <-> giá đi qua số nguyên này."""
    r = round(1.0 / tick)
    assert abs(1.0 / tick - r) < 1e-9, 'tick phải là 1/số nguyên'
    return int(r)


class Data:
    """Mọi mảng của m1.npz là thuộc tính (t, o, h, l, c, v, bid, ask, delta, seg, sess, week, rth,
    lv_ptr, lv_tick, lv_bid, lv_ask, s_*, m5_*, m30_*); meta = nội dung meta.json."""

    def __init__(self, cache=CACHE):
        with np.load(os.path.join(cache, 'm1.npz')) as z:
            for k in z.files:
                setattr(self, k, z[k])
        with open(os.path.join(cache, 'meta.json'), encoding='utf-8') as f:
            self.meta = json.load(f)
        self.n = len(self.t)
        self.S = len(self.s_a)
        self.tick = float(self.meta.get('tick', TICK))
        self.row_ticks = int(self.meta.get('row_ticks', ROW_TICKS))
        self.tpp = tpp_of(self.tick)

    def __getitem__(self, k):
        return getattr(self, k)

    def profile(self, a, b):
        """Gộp khối lượng theo tick của nến M1 a..b (bao gồm) -> (ticks int64 tăng dần, vol, bid, ask)."""
        s, e = self.lv_ptr[max(0, a)], self.lv_ptr[min(self.n, b + 1)]
        if e <= s:
            z = np.zeros(0)
            return np.zeros(0, np.int64), z, z, z
        u, inv = np.unique(self.lv_tick[s:e], return_inverse=True)
        bid = np.bincount(inv, weights=self.lv_bid[s:e])
        ask = np.bincount(inv, weights=self.lv_ask[s:e])
        return u.astype(np.int64), bid + ask, bid, ask

    def price(self, tick):
        """Giá của tick (tick / tpp: chia cho số nguyên nên ra đúng số thực gần nhất của giá)."""
        return np.asarray(tick) / self.tpp if np.ndim(tick) else tick / self.tpp

    def sess_of(self, i):
        """Chỉ số phiên của nến M1 i."""
        return int(self.sess[i])

    def U_at(self, i):
        """Đơn vị U của phiên chứa nến M1 i (NaN nếu chưa đủ 2 phiên trước trong segment)."""
        return float(self.s_U[self.sess[i]])


def load(cache=CACHE):
    """Nạp bộ đệm -> Data."""
    return Data(cache)
