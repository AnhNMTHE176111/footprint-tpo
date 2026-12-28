# -*- coding: utf-8 -*-
"""Vẽ PNG cấu trúc thị trường (cau_truc.py) một cửa sổ nến M1, giờ VN (UTC+7).
  python ve_cau_truc.py --tu "2026-06-18 20:00" --den "2026-06-18 23:59" --K 3 --mode P --out anh.png

Nhãn HH / HL / LH / LL ở đúng nến đỉnh / đáy (chấm tròn); mũi tên nhỏ ở nến XÁC NHẬN; đường ngang từ mốc bị phá tới nến phá kèm chữ
BOS / CHoCH; đường liền = mốc bảo vệ (strong), đường đứt = mốc sẽ bị phá tiếp (weak); dải màu dưới đáy = trend. Chỉ hiện đỉnh / đáy đã
được xác nhận tính tới nến cuối cửa sổ. Trục ngang theo thứ tự nến (khoảng nghỉ không chiếm chỗ, có vạch dọc)."""
import argparse
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import cau_truc as ct
from cau_truc import data
from matplotlib.transforms import Bbox

BG, FG, GRID = '#0f1318', '#d7dde5', '#232a33'
UP, DN, FLAT = '#26c281', '#e5484d', '#6b7480'
C_UP, C_DN = '#cfd6de', '#5d6672'                   # nến trắng / xám để màu dành cho cấu trúc
STRONG, WEAK = '#4aa8ff', '#f5b83d'
VN = 7 * 3600


def _vn(s):
    return int(pd.Timestamp(s, tz='UTC').timestamp()) - VN


class Placer:
    """Đặt chữ không chồng nhau: thử lần lượt các vị trí (lệch theo điểm ảnh), lấy vị trí đầu tiên không đụng ô đã có."""

    def __init__(self, ax):
        self.ax, self.r, self.box = ax, ax.figure.canvas.get_renderer(), []

    def block(self, x, y, dx0, dy0, dx1, dy1):
        """Chừa chỗ quanh điểm dữ liệu (x, y): ô lệch theo điểm in."""
        px, py = self.ax.transData.transform((x, y))
        k = self.ax.figure.dpi / 72
        self.box.append(Bbox.from_extents(px + dx0 * k, py + dy0 * k, px + dx1 * k, py + dy1 * k))

    def put(self, text, cands, **kw):
        best = None
        for x, y, dx, dy in cands:
            t = self.ax.annotate(text, (x, y), xytext=(dx, dy), textcoords='offset points', ha='center', va='center',
                                 path_effects=[pe.withStroke(linewidth=2.5, foreground=BG)] if 'bbox' not in kw else None, **kw)
            b = t.get_window_extent(self.r).expanded(1.04, 1.08)
            hit = sum(b.overlaps(q) for q in self.box)
            if best is None or hit < best[0]:
                if best:
                    best[1].remove()
                best = (hit, t, b)
            else:
                t.remove()
            if hit == 0:
                break
        self.box.append(best[2])


def runs(y):
    """Các đoạn [a, b] mà y không đổi và khác NaN."""
    st = np.flatnonzero(np.r_[True, (y[1:] != y[:-1]) & ~(np.isnan(y[1:]) & np.isnan(y[:-1]))])
    for a, b in zip(st, np.r_[st[1:], len(y)] - 1):
        if np.isfinite(y[a]):
            yield a, b, y[a]


def draw(D, R, tu, den, K, mode, out):
    i0, i1 = np.searchsorted(D.t, _vn(tu)), np.searchsorted(D.t, _vn(den), side='right') - 1
    if i1 <= i0:
        raise SystemExit('Cửa sổ không có nến nào.')
    n = i1 - i0 + 1
    x = np.arange(n)
    o, h, l, c = (np.asarray(v[i0:i1 + 1], float) for v in (D.o, D.h, D.l, D.c))
    fig, ax = plt.subplots(figsize=(18, 9), dpi=100, facecolor=BG)
    fig.subplots_adjust(left=0.012, right=0.945, top=0.93, bottom=0.055)
    ax.set_facecolor(BG)
    pad = 0.09 * (h.max() - l.min())
    y0, y1 = l.min() - 1.3 * pad, h.max() + pad
    ax.set_xlim(-1.5, n + 0.5); ax.set_ylim(y0, y1)
    up = c >= o
    ax.vlines(x, l, h, color=np.where(up, C_UP, C_DN), lw=1.0, zorder=2)
    ax.bar(x, np.maximum(np.abs(c - o), 0.0012 * (y1 - y0)), 0.68, np.minimum(o, c), color=np.where(up, C_UP, C_DN), zorder=3)
    for k, col, ls, lb in (('strong', STRONG, '-', 'mốc bảo vệ (strong)'), ('weak', WEAK, (0, (4, 3)), 'mốc sẽ bị phá tiếp (weak)')):
        for q, (a, b, y) in enumerate(runs(R[k][i0:i1 + 1])):
            ax.plot([a - 0.5, b + 0.5], [y, y], color=col, lw=1.5, ls=ls, alpha=0.85, zorder=1.5)
        ax.plot([], [], color=col, lw=1.8, ls=ls, label=lb)
    tr = R['trend'][i0:i1 + 1]
    ax.bar(x, 0.022 * (y1 - y0), 1.0, y0, color=[{1: UP, -1: DN, 0: FLAT}[v] for v in tr], zorder=4, lw=0)
    fig.canvas.draw()
    P = Placer(ax)
    S = R['swings']
    S = S[(S.bar >= i0) & (S.i_conf <= i1)]
    for s in S.itertuples():                           # chấm và mũi tên trước, để nhãn tránh chúng
        d, j = s.kind, s.i_conf - i0
        ax.plot(s.bar - i0, s.price, 'o', ms=4.5, color=FG, zorder=6)
        P.block(s.bar - i0, s.price, -3, -3, 3, 3)
        y = l[j] if d > 0 else h[j]                    # mũi tên ở nến xác nhận, chỉ theo chiều giá vừa quay
        ax.annotate('', (j, y), xytext=(0, d * -15), textcoords='offset points', zorder=5,
                    arrowprops=dict(arrowstyle='<|-', color='#a78bfa', lw=1.1, mutation_scale=9, shrinkA=0, shrinkB=2))
        P.block(j, y, -3, min(0, -16 * d), 3, max(0, -16 * d))
    for s in S.itertuples():
        d = s.kind
        P.put(s.label or ('đỉnh' if d > 0 else 'đáy'),
              [(s.bar - i0, s.price, dx, d * dy) for dy in (12, 18, 25, 32, 40, 50) for dx in (0, -9, 9, -15, 15)],
              color=UP if s.label in ('HH', 'HL') else DN if s.label in ('LH', 'LL') else FG, fontsize=12, fontweight='bold', zorder=7)
    B = R['breaks']
    for b in B[(B.j >= i0) & (B.j <= i1)].itertuples():
        a, j, d = max(b.sw_bar - i0, -1), b.j - i0, b.dir
        col = UP if d > 0 else DN
        ax.plot([a, j], [b.level] * 2, color=col, lw=2.0, zorder=5)
        ax.plot(j, b.level, '>' if j else 'o', ms=4, color=col, zorder=6)
        xs = [a + f * (j - a) for f in (0.5, 0.3, 0.7, 0.1, 0.9)]
        P.put('BOS' if b.kind == ct.BOS else 'CHoCH', [(q, b.level, 0, s * d * dy) for dy, s in ((9, 1), (9, -1), (21, 1), (21, -1), (33, 1), (33, -1))
                                                       for q in xs],
              color=BG if b.kind == ct.CHOCH else col, fontsize=11, fontweight='bold', zorder=8,
              bbox=dict(boxstyle='round,pad=0.12', fc=col if b.kind == ct.CHOCH else BG, ec=col, lw=0.8, alpha=0.92))
    tv = np.asarray(D.t[i0:i1 + 1]) + VN
    step = next(s for s in (5, 10, 15, 30, 60, 120, 240) if n / s <= 24) * 60
    tk = np.flatnonzero(tv % step == 0)
    ax.set_xticks(tk, [pd.to_datetime(tv[i], unit='s').strftime('%H:%M') for i in tk])
    for i in np.flatnonzero(np.diff(tv) > 600):
        ax.axvline(i + 0.5, color=FG, lw=0.8, ls=':', alpha=0.6)
    ax.yaxis.tick_right()
    ax.tick_params(colors=FG, labelsize=12, length=0)
    ax.ticklabel_format(axis='y', useOffset=False, style='plain')
    ax.grid(color=GRID, lw=0.7, zorder=0); ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f'NQ M1   {tu} → {den} (giờ VN)   K = {K:g}, chế độ {mode}', color=FG, fontsize=15, loc='left', pad=9)
    ax.plot([], [], color='#a78bfa', marker='^', ls='', ms=7, label='nến xác nhận đỉnh / đáy')
    fig.legend(*ax.get_legend_handles_labels(), loc='upper right', bbox_to_anchor=(0.945, 0.985), ncols=3, frameon=False, labelcolor=FG,
               fontsize=11.5)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fig.savefig(out, facecolor=BG)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description='Vẽ cấu trúc thị trường NQ M1 (giờ VN)')
    p.add_argument('--tu', required=True); p.add_argument('--den', required=True)
    p.add_argument('--K', type=float, default=3.0); p.add_argument('--mode', choices=['P', 'N'], default='P')
    p.add_argument('--out', required=True)
    a = p.parse_args()
    D = data.load('NQ')
    draw(D, ct.build(D, a.K, a.mode), a.tu, a.den, a.K, a.mode, a.out)
    print(a.out)


if __name__ == '__main__':
    main()
