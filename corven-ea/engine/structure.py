# -*- coding: utf-8 -*-
"""Cấu trúc giá (SPEC A1): đỉnh/đáy kiểu "leg", BOS / CHoCH bằng giá đóng cửa, Order Block.

TÊN FILE: SPEC ghi `struct.py`, nhưng một file `struct.py` trong thư mục engine che mất module chuẩn `struct`
của Python (numpy / pickle / zipfile đều import nó) nên `python ctx.py` hỏng ngay ở `import numpy`.
Vì vậy đổi thành `structure.py`. Đừng tạo lại `struct.py` trong thư mục này.

    import data, structure
    D = data.load('GC')
    s = structure.build(D, 15, 5)      # s['breaks'], s['obs'] là DataFrame; s['trend'], s['sw_hi']... theo nến khung lớn
"""
import numpy as np
import pandas as pd
from numba import njit

import data

OB_BACK = 5          # lùi tối đa 5 nến từ nến cực trị để tìm nến ngược màu (Fable chọn)
BOS, CHOCH = 1, 2


@njit(cache=True)
def _core(o, h, l, c, size):
    n = len(c)
    trend = np.zeros(n, np.int8)
    sw_hi = np.full(n, np.nan); sw_lo = np.full(n, np.nan)
    sw_hi_bar = np.full(n, -1, np.int64); sw_lo_bar = np.full(n, -1, np.int64)
    last_brk = np.full(n, -1, np.int64)
    # mỗi đỉnh/đáy bị phá tối đa một lần và mỗi nến ghi tối đa một đỉnh/đáy => số lần phá <= n
    b_j = np.empty(n, np.int64); b_dir = np.empty(n, np.int8); b_kind = np.empty(n, np.int8)
    b_level = np.empty(n); b_origin = np.empty(n)
    z_lo = np.empty(n); z_hi = np.empty(n); z_dead = np.empty(n, np.int64)
    alive = np.empty(n, np.int64); na = 0
    nb = 0
    leg = -1                       # chưa xác định: đỉnh/đáy đầu tiên theo hướng nào cũng được ghi
    H = np.nan; L = np.nan; Hb = -1; Lb = -1
    Hx = True; Lx = True           # True = đã bị phá (hoặc chưa có)
    tr = 0
    for j in range(n):
        # vùng cũ chết khi nến j đóng cửa xuyên qua (vùng tạo ở nến j chỉ xét từ j + 1)
        w = 0
        for q in range(na):
            z = alive[q]
            if (b_dir[z] == 1 and c[j] < z_lo[z]) or (b_dir[z] == -1 and c[j] > z_hi[z]):
                z_dead[z] = j
            else:
                alive[w] = z; w += 1
        na = w
        # 1. đỉnh / đáy
        if j >= size:
            p = j - size
            nh = True; nl = True
            for q in range(p + 1, j + 1):
                if h[q] >= h[p]: nh = False
                if l[q] <= l[p]: nl = False
            new = 0 if nh else (1 if nl else leg)
            if new != leg:
                leg = new
                if new == 0:
                    H = h[p]; Hb = p; Hx = False
                else:
                    L = l[p]; Lb = p; Lx = False
        # 2 + 3. phá cấu trúc và Order Block
        if not Hx and c[j] > H:
            Hx = True
            m = Hb
            for q in range(Hb, j + 1):
                if l[q] <= l[m]: m = q
            q0 = m
            for q in range(m, max(Hb, m - OB_BACK) - 1, -1):
                if c[q] < o[q]:
                    q0 = q; break
            b_j[nb] = j; b_dir[nb] = 1; b_kind[nb] = CHOCH if tr == -1 else BOS
            b_level[nb] = H; b_origin[nb] = l[m]
            z_lo[nb] = l[q0:m + 1].min(); z_hi[nb] = h[q0]; z_dead[nb] = -1
            alive[na] = nb; na += 1; nb += 1
            tr = 1
        if not Lx and c[j] < L:
            Lx = True
            m = Lb
            for q in range(Lb, j + 1):
                if h[q] >= h[m]: m = q
            q0 = m
            for q in range(m, max(Lb, m - OB_BACK) - 1, -1):
                if c[q] > o[q]:
                    q0 = q; break
            b_j[nb] = j; b_dir[nb] = -1; b_kind[nb] = CHOCH if tr == 1 else BOS
            b_level[nb] = L; b_origin[nb] = h[m]
            z_hi[nb] = h[q0:m + 1].max(); z_lo[nb] = l[q0]; z_dead[nb] = -1
            alive[na] = nb; na += 1; nb += 1
            tr = -1
        trend[j] = tr
        sw_hi[j] = H; sw_lo[j] = L; sw_hi_bar[j] = Hb; sw_lo_bar[j] = Lb
        last_brk[j] = nb - 1
    return (trend, sw_hi, sw_lo, sw_hi_bar, sw_lo_bar, last_brk,
            b_j[:nb].copy(), b_dir[:nb].copy(), b_kind[:nb].copy(), b_level[:nb].copy(), b_origin[:nb].copy(),
            z_lo[:nb].copy(), z_hi[:nb].copy(), z_dead[:nb].copy())


KEYS = ('trend', 'sw_hi', 'sw_lo', 'sw_hi_bar', 'sw_lo_bar', 'last_brk',
        'j', 'dir', 'kind', 'level', 'origin', 'ob_lo', 'ob_hi', 'j_dead')


def structure(o, h, l, c, size):
    """Chạy trên một chuỗi nến bất kỳ. Trả dict:
      theo nến: trend, sw_hi, sw_lo, sw_hi_bar, sw_lo_bar, last_brk (chỉ số lần phá gần nhất, −1 nếu chưa có);
      theo lần phá (mỗi lần phá sinh đúng một Order Block cùng chỉ số): j, dir, kind (1 BOS, 2 CHoCH), level,
      origin, ob_lo, ob_hi, j_dead (nến đóng cửa xuyên vùng, −1 nếu chưa)."""
    f = lambda x: np.ascontiguousarray(x, dtype=np.float64)
    return dict(zip(KEYS, _core(f(o), f(h), f(l), f(c), int(size))))


def structure_py(o, h, l, c, size):
    """Bản Python thuần, viết độc lập theo từng câu của SPEC A1 (chậm) — chỉ để đối chiếu trong test."""
    o, h, l, c = (list(map(float, x)) for x in (o, h, l, c))
    n = len(c); nan = float('nan')
    leg, trend = None, 0
    top = dict(level=nan, bar=-1, crossed=True); bot = dict(level=nan, bar=-1, crossed=True)
    rows, brk = [], []
    for j in range(n):
        if j >= size:
            p = j - size
            if h[p] > max(h[p + 1:j + 1]):
                new = 0
            elif l[p] < min(l[p + 1:j + 1]):
                new = 1
            else:
                new = leg
            if new != leg:
                leg = new
                if leg == 0:
                    top = dict(level=h[p], bar=p, crossed=False)
                else:
                    bot = dict(level=l[p], bar=p, crossed=False)
        if not top['crossed'] and c[j] > top['level']:
            ph = top['bar']; lo = min(l[ph:j + 1])
            m = max(k for k in range(ph, j + 1) if l[k] == lo)
            red = [k for k in range(max(ph, m - 5), m + 1) if c[k] < o[k]]
            q = red[-1] if red else m
            brk.append((j, 1, 2 if trend == -1 else 1, top['level'], l[m], min(l[q:m + 1]), h[q]))
            trend = 1; top['crossed'] = True
        if not bot['crossed'] and c[j] < bot['level']:
            pl = bot['bar']; hi = max(h[pl:j + 1])
            m = max(k for k in range(pl, j + 1) if h[k] == hi)
            green = [k for k in range(max(pl, m - 5), m + 1) if c[k] > o[k]]
            q = green[-1] if green else m
            brk.append((j, -1, 2 if trend == 1 else 1, bot['level'], h[m], l[q], max(h[q:m + 1])))
            trend = -1; bot['crossed'] = True
        rows.append((trend, top['level'], bot['level'], top['bar'], bot['bar'], len(brk) - 1))
    dead = []
    for (j, d, _, _, _, lo, hi) in brk:
        dead.append(next((k for k in range(j + 1, n) if (c[k] < lo if d == 1 else c[k] > hi)), -1))
    cols = [np.array(x) for x in zip(*rows)] if rows else [np.zeros(0)] * 6
    bcols = [np.array(x) for x in zip(*brk)] if brk else [np.zeros(0)] * 7
    return dict(zip(KEYS, cols + bcols + [np.array(dead, dtype=np.int64)]))


def build(D, minutes, size):
    """Cấu trúc trên nến khung `minutes` của D. Trả dict:
      bars  : kết quả data.tfbars (a, b, avail, o, h, l, c...);
      trend, sw_hi, sw_lo, sw_hi_bar, sw_lo_bar : theo nến khung lớn k (dùng được từ M1 avail[k]);
      last_brk : chỉ số dòng `breaks_all` của lần phá gần nhất tính tới nến k (nội bộ cho ctx);
      breaks : DataFrame j, i_avail, dir, kind, level, origin, ob_id;
      obs    : DataFrame id, side, lo, hi, j_create, i_avail, kind, i_dead (n nếu chưa chết).
    Mỗi segment dữ liệu (D.seg, cách nhau > 4 ngày) chạy riêng: không nối cấu trúc qua lỗ dữ liệu, vùng còn sống
    ở cuối segment coi như chết tại nến M1 đầu segment sau.
    Dòng có i_avail = n (nến khung lớn cuối chưa biết xong) hoặc rơi sang segment khác bị bỏ khỏi hai bảng."""
    B = data.tfbars(D, minutes)
    n, K = D.n, len(B['a'])
    seg = np.asarray(D.seg)
    bseg = seg[B['a']]
    cut = np.r_[0, np.flatnonzero(np.diff(bseg) != 0) + 1, K]
    per = {k: [] for k in KEYS}
    ends = []
    nb = 0
    for s, e in zip(cut[:-1], cut[1:]):
        r = structure(B['o'][s:e], B['h'][s:e], B['l'][s:e], B['c'][s:e], size)
        for k in ('sw_hi_bar', 'sw_lo_bar', 'j_dead'):
            r[k] = np.where(r[k] >= 0, r[k] + s, -1)
        r['last_brk'] = np.where(r['last_brk'] >= 0, r['last_brk'] + nb, -1)
        r['j'] = r['j'] + s
        nb += len(r['j'])
        ends.append(np.full(len(r['j']), B['a'][e] if e < K else n, np.int64))
        for k in KEYS:
            per[k].append(r[k])
    r = {k: np.concatenate(x) for k, x in per.items()}
    end = np.concatenate(ends)
    av = B['avail']
    ia = av[r['j']]
    i_dead = np.where(r['j_dead'] >= 0, av[r['j_dead']], end)
    i_dead = np.minimum(i_dead, end)
    ids = np.arange(nb)
    keep = ia < end
    breaks = pd.DataFrame(dict(j=r['j'], i_avail=ia, dir=r['dir'], kind=r['kind'], level=r['level'],
                               origin=r['origin'], ob_id=ids))
    obs = pd.DataFrame(dict(id=ids, side=r['dir'], lo=r['ob_lo'], hi=r['ob_hi'], j_create=r['j'], i_avail=ia,
                            kind=r['kind'], i_dead=i_dead))
    out = {k: r[k] for k in ('trend', 'sw_hi', 'sw_lo', 'sw_hi_bar', 'sw_lo_bar', 'last_brk')}
    out.update(bars=B, minutes=int(minutes), size=int(size), breaks_all=breaks,
               breaks=breaks[keep].reset_index(drop=True), obs=obs[keep].reset_index(drop=True))
    return out
