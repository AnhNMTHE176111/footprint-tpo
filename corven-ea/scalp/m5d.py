# -*- coding: utf-8 -*-
"""Dữ liệu nến M5 cho sổ lệnh NGOÀI ZONE (SPEC-M5.md mục 2). Chỉ NQ, chỉ dữ liệu trong data-export/.

    D5 = m5d.load()            # hoặc m5d.load(D) với D = data.load('NQ'); lần đầu đọc file xuất gốc (~10 giây), sau đó nạp từ bộ đệm ngoài repo

D5 là một "Data" giống hệt D của nến M1 (t, o, h, l, c, v, delta, bid, ask, sess, seg, lv_ptr, lv_tick, lv_bid, lv_ask, s_*, meta …) nhưng mỗi dòng
là MỘT NẾN 5 PHÚT, nên mọi hàm của bộ máy bản 8 (v8.prep, v8.signals8, bc.Nguon, cau_truc.build, vung.range_m1 …) chạy thẳng trên nó mà không
phải sửa file cũ nào. Mã riêng 'NQ5' để bộ đệm theo mã (bóng, feat) không lẫn với M1.

CÁCH DỰNG (mọi thứ của nến M5 thứ k chỉ dùng các nến M1 thuộc nó hoặc trước nó):
  · Nến: data.tfbars(D, 5) — xô 5 phút theo đồng hồ UTC, tách ở chỗ đổi phiên. t = giờ MỞ xô. a / b = nến M1 đầu / cuối của xô.
  · Footprint: mức giá của 1 – 5 nến M1 trong xô gộp lại theo từng tick (Bid, Ask, khối lượng, số lệnh cộng dồn); hàng footprint 8 tick như
    indicator vẽ NQ ở mọi khung (fp.ROW_TICKS['NQ5']).
  · Bóng (chấm đặc): ve_sl.dots trên footprint M5 — cùng luật với M1 (Bid hoặc Ask của hàng ≥ max(1,8 × trung vị khối lượng mỗi hàng của 20 nến
    trước; 9) và lớn hơn hai hàng kề), ngưỡng tự lớn theo khung vì trung vị lấy từ chính nến M5.
  · Vòng lệnh lớn: big_tf — luật BigTradeWhale của indicator (CellBigLogic.cs) viết theo số phút của khung: cửa sổ 5 ngày × 1.380 phút, mỗi
    ngày 8 lệnh lớn nhất, cỡ lệnh chắc chắn của một ô = làm tròn lên(khối lượng / số lệnh) cộng dồn trong nến M5. m = 1 ra đúng ve_sl.big_trades.
  · Biến bối cảnh theo nến (feat.bars): các mảng ctx của M1 lấy tại nến M1 CUỐI của xô (giá trị đã biết lúc nến M5 đóng).

BỘ ĐỆM (ngoài repo, thư mục data.out_dir('NQ5')): m5_muc_<dấu vân>.npz (mức giá M5), scalp_bong.npz, scalp_bars.npz (hai file mà bong.load và
feat.load đọc theo mã), m5_dau_van.txt. Dấu vân = băm dữ liệu M1 + phiên bản cách dựng; lệch thì dựng lại — không bao giờ dùng bộ đệm của dữ liệu khác.
"""
import glob
import hashlib
import os
import types

import numpy as np
import pandas as pd
from numba import njit

import trap                      # kéo corven-ea/engine vào sys.path
from trap import data, fp, feat
import bong
import ctx
import ve_sl

SYM5 = 'NQ5'
PHUT = 5                         # số phút của một nến
ROW = 8                          # số tick của một hàng footprint (NQ: cố định 8 tick ở mọi khung)
VER = 1                          # tăng khi đổi cách dựng bộ đệm
NGAY_PHUT, SO_NGAY, MOI_NGAY = 1380, 5, 8      # BigTradeWhale: một ngày 1.380 phút, cửa sổ 5 ngày, 8 lệnh lớn nhất mỗi ngày


def dang_ky(sym=SYM5):
    """Cho bộ máy biết mã mới: hàng footprint 8 tick, chia giai đoạn như NQ. Gọi nhiều lần không sao."""
    fp.ROW_TICKS[sym] = {1: ROW}
    data.SPLITS[sym] = data.SPLITS['NQ']


dang_ky()


# ---------------------------------------------------------------- mức giá
def level_vk(D):
    """(khối lượng, số lệnh) của từng mức giá M1, thứ tự như D.lv_* — đọc file xuất gốc, khớp mức như ve_sl.level_trades."""
    off = float(D.meta['ROLL_OFFSET']); roll_t = int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    p = ve_sl.RAW if os.path.exists(ve_sl.RAW) else ve_sl.RAW + '.gz'
    L = pd.read_csv(p, usecols=['datetime', 'price', 'volume', 'trades'])
    u, inv = np.unique(L.datetime.values, return_inverse=True)
    t = (pd.to_datetime(pd.Series(u)).values.astype('datetime64[s]').astype(np.int64))[inv]
    tk = np.rint((L.price.values + np.where(t < roll_t, off, 0.0)) * 4).astype(np.int64)
    key = t * 1000000 + tk
    o = np.argsort(key, kind='stable'); key = key[o]
    want = np.repeat(D.t, np.diff(D.lv_ptr)) * 1000000 + D.lv_tick
    j = np.searchsorted(key, want)
    assert (key[np.minimum(j, len(key) - 1)] == want).all(), 'mức giá không khớp file xuất'
    return L.volume.values[o][j].astype(np.int64), L.trades.values[o][j].astype(np.int64)


def gop_muc(lv_ptr, lv_tick, a, cot):
    """Gộp mức giá của nến M1 thành mức giá của nến khung lớn. a = nến M1 đầu của từng nến khung lớn (tăng dần, a[0] = 0); cot = danh sách mảng
    theo mức giá M1 cần cộng dồn. -> (ptr, tick, [cột đã cộng]); trong mỗi nến khung lớn tick tăng dần và không trùng."""
    n1, m = len(lv_ptr) - 1, len(a)
    bar1 = np.repeat(np.arange(n1), np.diff(lv_ptr))
    k5 = np.searchsorted(a, bar1, side='right') - 1
    tick = np.asarray(lv_tick, np.int64)
    if not len(tick):
        return np.zeros(m + 1, np.int64), tick, [np.zeros(0) for _ in cot]
    tmin = int(tick.min())
    assert int(tick.max()) - tmin < (1 << 22)
    key = k5.astype(np.int64) * (1 << 22) + (tick - tmin)
    o = np.argsort(key, kind='stable'); ks = key[o]
    st = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]])
    ptr = np.zeros(m + 1, np.int64)
    np.add.at(ptr, (ks[st] >> 22) + 1, 1)
    return np.cumsum(ptr), (ks[st] & ((1 << 22) - 1)) + tmin, [np.add.reduceat(np.asarray(x)[o], st) for x in cot]


def co_lenh(v, k):
    """Cỡ lệnh chắc chắn của một ô = làm tròn lên(khối lượng / số lệnh); ô không có số lệnh → 0."""
    v, k = np.asarray(v, float), np.asarray(k, float)
    return np.where(k > 0, np.ceil(v / np.maximum(k, 1) - 1e-9), 0).astype(np.int64)


# ---------------------------------------------------------------- vòng lệnh lớn theo khung
@njit(cache=True)
def big_tf(ptr, tick, bid, ask, sure, m, CAP, ngay_phut, so_ngay, moi_ngay):
    """Vòng lệnh lớn (BigTradeWhale) cho nến khung m phút -> [(nến, tick, phía, cỡ lệnh, ngưỡng)].
    Ngưỡng tại nến i = cỡ lệnh lớn thứ K trong cửa sổ `win` nến TRƯỚC i, K = moi_ngay × (số phút đã có trong cửa sổ) / ngay_phut (làm tròn, ≥ 1);
    chỉ có ngưỡng khi đã đủ một ngày dữ liệu. Ô có cỡ lệnh LỚN HƠN HẲN ngưỡng thành vòng; các vòng của một nến cách nhau hơn g tick
    (g = max(2, biên độ trung bình 20 nến trước / 8)), ô lớn hơn được giữ trước. m = 1 ra đúng ve_sl.big_trades."""
    n = len(ptr) - 1
    win = max(1, int(np.floor(so_ngay * ngay_phut / m + 0.5)))
    hist = np.zeros(CAP + 1, np.int64)
    rg = np.zeros(20); cnt = 0
    out = []
    for i in range(n):
        a, b = ptr[i], ptr[i + 1]
        if cnt * m >= ngay_phut:
            k = max(1, int(np.floor(moi_ngay * min(cnt, win) * m / ngay_phut + 0.5)))
            c = 0; thr = 0
            for v in range(CAP, 0, -1):
                c += hist[v]
                if c >= k:
                    thr = v; break
            g = max(2, int(np.floor(np.mean(rg) / 8 + 0.5)))
            kept = [np.int64(0) for _ in range(0)]
            for x in a + np.argsort(-sure[a:b], kind='mergesort'):
                if sure[x] <= thr:
                    break
                far = True
                for y in kept:
                    if abs(tick[x] - tick[y]) <= g:
                        far = False
                        break
                if far:
                    kept.append(x); out.append((i, tick[x], 1 if ask[x] > bid[x] else -1, sure[x], thr))
        for x in range(a, b):
            hist[min(sure[x], CAP)] += 1
        rg[cnt % 20] = tick[b - 1] - tick[a] if b > a else 0
        cnt += 1
        if cnt > win:
            for x in range(ptr[i - win], ptr[i - win + 1]):
                hist[min(sure[x], CAP)] -= 1
    return out


def vong_lon(ptr, tick, bid, ask, sure, phut):
    """big_tf với hằng số của indicator. -> list (nến, tick, phía, cỡ lệnh, ngưỡng)."""
    return big_tf(np.asarray(ptr, np.int64), np.asarray(tick, np.int64), np.asarray(bid, float), np.asarray(ask, float), np.asarray(sure, np.int64),
                  float(phut), ve_sl.CAP, float(NGAY_PHUT), float(SO_NGAY), float(MOI_NGAY))


# ---------------------------------------------------------------- Data M5
def make_d5(D, muc=None, sym=SYM5, phut=PHUT):
    """Data của nến `phut` phút dựng từ Data M1. muc = (ptr, tick, bid, ask, v, k) của gop_muc; None → tự dựng (đọc file xuất gốc).
    Thuộc tính thêm so với Data M1: a, b (nến M1 đầu / cuối của từng nến), m1_of (nến M1 → nến M5 chứa nó), lv_v, lv_k, minutes.
    LƯU Ý: các bảng theo phiên chép nguyên từ D (s_a, s_b, s_nbar …) vẫn mang chỉ số nến M1 — đừng gọi ctx.py hay vprofile.py trên Data này."""
    dang_ky(sym)
    T = data.tfbars(D, phut)
    if muc is None:
        v1, k1 = level_vk(D)
        ptr, tick, (bid, ask, vv, kk) = gop_muc(D.lv_ptr, D.lv_tick, T['a'], [D.lv_bid.astype(float), D.lv_ask.astype(float), v1, k1])
    else:
        ptr, tick, bid, ask, vv, kk = muc
    X = types.SimpleNamespace()
    for k in dir(D):
        if k.startswith('s_') or k in ('meta', 'S', 'tick', 'row_ticks', 'tpp'):
            setattr(X, k, getattr(D, k))
    X.sym, X.minutes = sym, int(phut)
    X.t, X.o, X.h, X.l, X.c = T['t'], T['o'], T['h'], T['l'], T['c']
    X.v, X.delta = T['v'], T['delta']
    X.a, X.b = T['a'], T['b']
    X.sess = T['sess']
    X.seg = np.asarray(D.seg)[T['a']]
    for k in ('week', 'rth'):
        if hasattr(D, k):
            setattr(X, k, np.asarray(getattr(D, k))[T['a']])
    X.n = len(X.t)
    X.bid = np.add.reduceat(D.bid, T['a']); X.ask = np.add.reduceat(D.ask, T['a'])
    X.lv_ptr, X.lv_tick = np.asarray(ptr, np.int64), np.asarray(tick, np.int64)
    X.lv_bid, X.lv_ask = np.asarray(bid, float), np.asarray(ask, float)
    X.lv_v, X.lv_k = np.asarray(vv, np.int64), np.asarray(kk, np.int64)
    X.m1_of = np.searchsorted(T['a'], np.arange(D.n), side='right') - 1
    return X


def bong5(D5):
    """Bóng của nến M5, cùng dạng với bong.build (dot_* = chấm đặc, big_* = vòng lệnh lớn)."""
    ptr, tick, bid, ask = D5.lv_ptr, D5.lv_tick, D5.lv_bid, D5.lv_ask
    dp, d = bong._pack(ve_sl.dots(ptr, tick, bid, ask), D5.n, 4)
    bp, b = bong._pack(vong_lon(ptr, tick, bid, ask, co_lenh(D5.lv_v, D5.lv_k), D5.minutes), D5.n, 5)
    return dict(dot_ptr=dp, dot_tick=d[:, 1] * 8 + 7.5, dot_side=d[:, 2].astype(np.int64), dot_val=d[:, 3],
                big_ptr=bp, big_tick=b[:, 1], big_side=b[:, 2].astype(np.int64), big_val=b[:, 3], big_thr=b[:, 4])


def ctx5(D, D5, C=None):
    """Các mảng ctx của M1 lấy tại nến M1 cuối của từng nến M5 (giá trị đã biết lúc nến M5 đóng). C = None → ctx.load('NQ'); dữ liệu cắt cụt
    thì phải đưa C đã cắt cùng độ dài."""
    C = ctx.load('NQ') if C is None else C
    out = {k: np.asarray(C[k])[D5.b] for k in C if isinstance(C[k], np.ndarray) and C[k].ndim == 1 and len(C[k]) == D.n}
    assert out, 'ctx không cùng độ dài với dữ liệu M1'
    return out


# ---------------------------------------------------------------- bộ đệm
def dau_van(D, phut=PHUT):
    """Băm dữ liệu M1 + phiên bản cách dựng. Đổi dữ liệu hoặc đổi VER / PHUT / ROW thì mọi bộ đệm M5 dựng lại."""
    h = hashlib.sha1(f'{VER}|{phut}|{ROW}|{D.n}|{len(D.lv_tick)}'.encode())
    for a in (D.t, D.o, D.h, D.l, D.c, D.v, D.bid, D.ask, D.delta, D.sess, D.seg, D.lv_ptr, D.lv_tick, D.lv_bid, D.lv_ask):
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()[:16]


def _ghi(path, arrays):
    tmp = path[:-4] + f'.{os.getpid()}.tmp.npz'
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def dem(D, D5, fv, C=None):
    """Ghi hai bộ đệm mà bong.load(D5) và feat.load(D5) đọc theo mã, rồi ghi dấu vân (ghi sau cùng). Dấu vân cũ xoá trước khi ghi:
    đứt giữa chừng thì lần sau dựng lại, không đọc nhầm bóng của dữ liệu này cho dữ liệu cũ."""
    od = data.out_dir(D5.sym)
    pv = os.path.join(od, 'm5_dau_van.txt')
    if os.path.exists(pv):
        os.remove(pv)
    _ghi(os.path.join(od, 'scalp_bong.npz'), bong5(D5))
    _ghi(feat.cache_path(D5.sym), feat.bars(D5, ctx5(D, D5, C)))
    with open(pv, 'w') as f:
        f.write(fv)


def load(D=None, rebuild=False, sym=SYM5, phut=PHUT, C=None):
    """-> D5, với bộ đệm bóng và feat của mã `sym` chắc chắn là của đúng dữ liệu này. D = None → data.load('NQ'). C: ctx của đúng dữ liệu D
    (None → ctx.load('NQ'), chỉ đúng khi D là dữ liệu đầy đủ). Dữ liệu thử (cắt cụt, khung khác) phải dùng mã `sym` riêng."""
    D = data.load('NQ') if D is None else D
    dang_ky(sym)
    fv = dau_van(D, phut)
    od = data.out_dir(sym)
    p = os.path.join(od, f'm5_muc_{fv}.npz')
    if os.path.exists(p) and not rebuild:
        with np.load(p) as z:
            muc = tuple(z[k] for k in ('ptr', 'tick', 'bid', 'ask', 'v', 'k'))
    else:
        X = make_d5(D, None, sym, phut)
        muc = (X.lv_ptr, X.lv_tick, X.lv_bid, X.lv_ask, X.lv_v, X.lv_k)
        for q in glob.glob(os.path.join(od, 'm5_muc_*.npz')):
            os.remove(q)
        _ghi(p, dict(zip(('ptr', 'tick', 'bid', 'ask', 'v', 'k'), muc)))
    D5 = make_d5(D, muc, sym, phut)
    pv = os.path.join(od, 'm5_dau_van.txt')
    cu = open(pv).read().strip() if os.path.exists(pv) else ''
    if rebuild or cu != fv or not os.path.exists(os.path.join(od, 'scalp_bong.npz')) or not os.path.exists(feat.cache_path(sym)):
        dem(D, D5, fv, C)
    return D5


if __name__ == '__main__':
    import sys
    import time
    sys.stdout.reconfigure(encoding='utf-8')
    t0 = time.time()
    D = data.load('NQ'); D5 = load(D, rebuild='--dung-lai' in sys.argv)
    Bg = bong.load(D5); nd, nb = np.diff(Bg['dot_ptr']), np.diff(Bg['big_ptr'])
    print(f'M1 {D.n} nến → M5 {D5.n} nến; chấm đặc {nd.sum()} ({100 * (nd > 0).mean():.1f} % số nến có chấm); vòng lệnh lớn {nb.sum()}; {time.time() - t0:.1f} giây')
