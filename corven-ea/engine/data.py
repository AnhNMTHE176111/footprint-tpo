# -*- coding: utf-8 -*-
"""Lớp dữ liệu chung của corven-ea (Fable viết, hai agent Opus cùng import — KHÔNG sửa chữ ký hàm).

Nguồn: bộ đệm M1 của quantower-tpo-suite/research/vung_manh_m5_2026-12-15 (prep.py / prep_gc.py):
  GC  %TEMP%/vm5_gc  2024-08-01 → 2026-11-09 UTC, giá đã bù nối hợp đồng, tick 0,1
  NQ  %TEMP%/vm5_nq  2026-06-18 → 2026-12-11 UTC, tick 0,25
Mọi mảng đánh chỉ số theo nến M1 i. "Biết tại i" = tính được chỉ từ các nến ≤ i (lúc nến M1 i đóng).
"""
import os, sys, tempfile
import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
VM5 = os.path.join(ROOT, 'quantower-tpo-suite', 'research', 'vung_manh_m5_2026-12-15')
if VM5 not in sys.path:
    sys.path.insert(0, VM5)
import lib as _vm5lib   # noqa: E402

CACHE_IN = {'GC': os.path.join(tempfile.gettempdir(), 'vm5_gc'),
            'NQ': os.path.join(tempfile.gettempdir(), 'vm5_nq')}
OUT_DIR = os.path.join(tempfile.gettempdir(), 'corven_ea')          # bộ đệm kết quả (ngoài repo)

# Chi phí khứ hồi (giá) và đệm stop mặc định (giá). 1 lệnh = spread + phí.
COST = {'GC': 0.2, 'NQ': 0.5}
SL_BUF = {'GC': 0.6, 'NQ': 3.0}
# Giờ mở phiên chính theo giờ New York (phút trong ngày): GC pit 08:20, NQ 09:30. Đóng 16:00 NQ / 13:30 GC pit.
RTH_OPEN_NY = {'GC': 8 * 60 + 20, 'NQ': 9 * 60 + 30}
RTH_CLOSE_NY = {'GC': 13 * 60 + 30, 'NQ': 16 * 60}

# Chia dữ liệu theo NGÀY PHIÊN (s_date). LOCK chỉ Fable được chấm, một lần, ở bước cuối.
SPLITS = {
    'GC': {'DEV': ('2024-08-01', '2026-03-01'), 'VALID': ('2026-03-01', '2026-07-01'), 'LOCK': ('2026-07-01', '2100-01-01')},
    'NQ': {'DEV': ('2026-06-01', '2026-10-19'), 'LOCK': ('2026-10-19', '2100-01-01')},
}


def load(sym):
    """-> Data của vm5 lib (t,o,h,l,c,v,bid,ask,delta,sess,week,rth,lv_ptr,lv_tick,lv_bid,lv_ask,s_*...) + .sym"""
    D = _vm5lib.load(CACHE_IN[sym])
    D.sym = sym
    return D


def out_dir(sym):
    p = os.path.join(OUT_DIR, sym)
    os.makedirs(p, exist_ok=True)
    return p


def split_mask(D, name):
    """Mặt nạ theo nến M1: nến thuộc phiên có s_date trong khoảng [a, b) của SPLITS[sym][name]."""
    a, b = SPLITS[D.sym][name]
    ok = (D.s_date >= a) & (D.s_date < b)
    return ok[D.sess]


def U_of(D):
    """Đơn vị U (trung bình biên M30 của ≤ 5 phiên trước) theo nến M1; NaN ở các phiên đầu."""
    return D.s_U[D.sess]


def tfbars(D, minutes):
    """Gộp M1 -> nến khung `minutes` phút theo đồng hồ UTC, tách thêm ở chỗ đổi phiên.
    Trả dict: t (giờ mở xô), o,h,l,c,v,delta, a,b (chỉ số M1 đầu/cuối, bao gồm), sess,
    avail (chỉ số M1 mà TẠI LÚC ĐÓNG nến đó ta biết chắc nến khung lớn đã xong:
           = b nếu nến M1 cuối đúng là phút cuối của xô, ngược lại = b+1 (nến M1 đầu của nến kế);
           nến cuối dữ liệu chưa đủ phút cuối ⇒ avail = n, tức chưa bao giờ biết)."""
    secs = int(minutes) * 60
    t, n = D.t, D.n
    key = t // secs
    st = np.flatnonzero(np.r_[True, (np.diff(key) != 0) | (np.diff(D.sess) != 0)])
    en = np.r_[st[1:] - 1, n - 1]
    full = t[en] == (key[st] + 1) * secs - 60
    avail = np.where(full, en, en + 1).astype(np.int64)
    return dict(t=key[st] * secs, o=D.o[st], h=np.maximum.reduceat(D.h, st), l=np.minimum.reduceat(D.l, st),
                c=D.c[en], v=np.add.reduceat(D.v, st), delta=np.add.reduceat(D.delta, st),
                a=st.astype(np.int64), b=en.astype(np.int64), sess=D.sess[st].astype(np.int64), avail=avail,
                minutes=int(minutes))


def last_closed(avail, n):
    """Với mỗi nến M1 i: chỉ số nến khung lớn mới nhất đã biết xong tại i (−1 nếu chưa có)."""
    return (np.searchsorted(avail, np.arange(n), side='right') - 1).astype(np.int64)


@njit(cache=True)
def atr_ema(h, l, c, n):
    """EMA của true range M1; mỗi TR bị chặn ≤ 5 × ATR trước đó (khe hở đầu phiên không thổi phồng)."""
    m = len(h)
    out = np.empty(m)
    a = 2.0 / (n + 1.0)
    out[0] = h[0] - l[0]
    for i in range(1, m):
        tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        if out[i - 1] > 0 and tr > 5.0 * out[i - 1]:
            tr = 5.0 * out[i - 1]
        out[i] = out[i - 1] + a * (tr - out[i - 1])
    return out


@njit(cache=True)
def session_cvd(delta, sess):
    """CVD cộng dồn, về 0 đầu mỗi phiên (giá trị SAU nến i)."""
    n = len(delta)
    out = np.empty(n)
    acc = 0.0
    for i in range(n):
        if i > 0 and sess[i] != sess[i - 1]:
            acc = 0.0
        acc += delta[i]
        out[i] = acc
    return out
