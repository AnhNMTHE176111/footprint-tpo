#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ve.py — PNG mô phỏng giao diện lớp "Vùng hợp lưu" của NQZ26 (đúng thứ indicator sẽ vẽ, SPEC.md §0.8). Chạy: python ve.py → ui/*.png
  kiểu 'thang' : nến M30 của cả cửa sổ 30 ngày — thấy ĐỦ mọi vùng, vạch chia tuần, chấm điểm quay đầu
  kiểu 'gan'   : nến M15 của 3 ngày gần nhất, trục giá theo nến (như chart thật) — chỉ thấy các vùng nằm trong khung giá
Mỗi ảnh dựng lại đúng cửa sổ chuẩn (canonical_start) như indicator."""
import os, sys, pickle, tempfile, datetime as dt
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import hl_ref as H

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('HL_CACHE', os.path.join(tempfile.gettempdir(), 'hl_nq_cache.pkl'))
TICK = 0.25
SUP, RES, BG, FG, GRID = '#26A69A', '#EF5350', '#131722', '#B2B5BE', '#1E222D'
# (giờ UTC của nến đang chạy, kiểu, tên file)
CASES = [('2026-11-30 13:30', 'thang', 'thu_hai_ca_thang'), ('2026-11-30 13:30', 'gan', 'thu_hai_3_ngay'),
         ('2026-11-27 14:30', 'gan', 'hop_hvn_quay_lai_lan_dau'), ('2026-12-03 09:00', 'thang', 'thu_nam_ca_thang')]


def candles(ax, O, Hh, L, C, w):
    up = C >= O
    for msk, col in ((up, SUP), (~up, RES)):
        x = np.nonzero(msk)[0]
        ax.vlines(x, L[msk], Hh[msk], color=col, lw=0.7, zorder=3)
        ax.bar(x, np.maximum(np.abs(C - O)[msk], TICK), w, bottom=np.minimum(O, C)[msk], color=col, zorder=3, lw=0)


def main():
    d = pickle.load(open(CACHE, 'rb'))
    m30, m1 = d['m30'], d['m1']; li, lt, lw, ld = d['lv']
    ptr = np.searchsorted(li, np.arange(len(m30['t']) + 1))
    os.makedirs(os.path.join(HERE, 'ui'), exist_ok=True)
    ts = lambda s: int(dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp())
    vn = lambda t: dt.datetime.utcfromtimestamp(int(t) + 7 * 3600)
    for when, kieu, name in CASES:
        last = int(np.searchsorted(m30['t'], ts(when)))
        s0 = H.canonical_start(m30['t'][:last + 1]); a, b = ptr[s0], ptr[last + 1]
        S = H.Series(*(m30[k][s0:last + 1] for k in 'tohlc'), li[a:b] - s0, lt[a:b], lw[a:b], TICK, 2, lv_dlt=ld[a:b])
        st = H.structure(S); now = float(S.c[-1]); u = st['u']
        zs = H.display(S, st, now)
        t_end = int(S.t[-1]) + 1800
        if kieu == 'thang':
            T, O, Hh, L, C = S.t, S.o, S.h, S.l, S.c; step = 1800
        else:
            m = (m1['t'] >= t_end - 3 * 86400) & (m1['t'] < t_end)
            t1, o1, h1, l1, c1 = (m1[k][m] for k in 'tohlc')
            key = t1 // 900; ks, first = np.unique(key, return_index=True)
            lastx = np.r_[first[1:] - 1, len(key) - 1]
            O = o1[first]; C = c1[lastx]; Hh = np.maximum.reduceat(h1, first); L = np.minimum.reduceat(l1, first); T = ks * 900; step = 900
        n = len(T)
        xi = lambda t: int(np.clip(np.searchsorted(T, t, side='right') - 1, 0, n - 1))
        fig, ax = plt.subplots(figsize=(16, 8.4), dpi=110); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
        candles(ax, O, Hh, L, C, 0.7)
        xr = n + int(n * 0.24)                                  # lề phải cho nhãn
        ylo, yhi = L.min(), Hh.max()
        if kieu == 'thang':
            for z in zs: ylo, yhi = min(ylo, z['lo']), max(yhi, z['hi'])
        pad = (yhi - ylo) * 0.04
        vis = [z for z in zs if z['hi'] >= ylo - pad and z['lo'] <= yhi + pad]
        labels = []
        for z in vis:
            col = SUP if z['side'] > 0 else RES
            x0 = xi(int(S.t[z['oldest']])) - 0.5 if S.t[z['oldest']] >= T[0] else -1
            if z['kind'] == 'hvn':                           # hộp HVN chờ: nền nhạt, hai mép nét đứt, không chấm
                x0 = min(n - 1, x0 + 1)
                ax.add_patch(Rectangle((x0, z['lo']), xr - x0, z['hi'] - z['lo'], fc=col, alpha=0.20 if z['inside'] else 0.09, lw=0, zorder=1))
                for y in (z['lo'], z['hi']): ax.hlines(y, x0, xr, color=col, lw=1.0, alpha=0.75, zorder=2, ls=(0, (5, 3)))
            else:
                ax.add_patch(Rectangle((x0, z['lo']), xr - x0, z['hi'] - z['lo'], fc=col, alpha=0.27 if z['inside'] else 0.16, lw=0, zorder=1))
                far, near = (z['hi'], z['lo']) if z['side'] < 0 else (z['lo'], z['hi'])
                near_sr = z['pmin'] if z['side'] < 0 else z['pmax']
                ax.hlines(far, x0, xr, color=col, lw=1.4, alpha=0.9, zorder=2)
                ax.hlines(near, x0, xr, color=col, lw=1.0, alpha=0.75, zorder=2, ls='-' if abs(near - near_sr) < 1e-9 else (0, (5, 3)))
                for i30, pr, kind in z['pts']:
                    if S.t[i30] < T[0]: continue
                    aa = xi(int(S.t[i30])); bb = min(n - 1, aa + 1)
                    xx = aa if (Hh[aa] == pr if kind > 0 else L[aa] == pr) else bb
                    off = (yhi - ylo) * 0.007
                    ax.plot([xx], [pr + off if kind > 0 else pr - off], marker='v' if kind > 0 else '^', ms=4.5, color=col, mec=BG, mew=0.5, zorder=5)
            labels.append(((z['lo'] + z['hi']) / 2, z['label'], col, z['kind']))
        labels.sort(key=lambda q: q[0]); hstep = (yhi - ylo + 2 * pad) * 0.034; prev = -1e18
        for y, txt, col, kind in labels:
            y = max(y, prev + hstep); prev = y
            ax.text(xr - 0.6, y, txt, color=col, fontsize=9, fontweight='bold' if kind == 'hl' else 'normal', fontstyle='normal' if kind == 'hl' else 'italic',
                    ha='right', va='center', zorder=7, bbox=dict(fc='#101014', ec='none', alpha=0.85, pad=1.5))
        if kieu == 'thang':                                   # vạch chia tuần + tên kỳ
            w_now = int(S.week_of[-1])
            for k, (wa, wb) in enumerate(S.weeks):
                if k: ax.axvline(wa - 0.5, color='#434651', lw=0.8, ls=(0, (2, 3)), zorder=0)
                kk = w_now - k
                ten = 'tuần đầu cửa sổ (bị cắt, không dựng profile)' if k == 0 else st['ky_ten'].get('w%d' % kk, '')
                ax.text((wa + wb) / 2, yhi + pad * 0.55, ten, color=FG, fontsize=8.5, ha='center', va='center')
        ax.hlines(now, 0, xr, color=FG, lw=0.6, ls=':', zorder=2)
        ax.text(xr, now, ' %.2f' % now, color=FG, fontsize=8, va='center', clip_on=False)
        ax.set_xlim(-1, xr); ax.set_ylim(ylo - pad, yhi + pad)
        tk = []
        per = 86400 if kieu == 'thang' else 6 * 3600
        for i in range(n):
            if (T[i] + 7 * 3600) % per < step and (not tk or i - tk[-1] >= (60 if kieu == 'thang' else 12)): tk.append(i)
        ax.set_xticks(tk); ax.set_xticklabels([vn(T[i]).strftime('%d/%m' if kieu == 'thang' else '%d/%m %H:%M') for i in tk], color=FG, fontsize=8)
        ax.tick_params(colors=FG, labelsize=8); ax.yaxis.tick_right()
        for sp in ax.spines.values(): sp.set_color(GRID)
        ax.grid(color=GRID, lw=0.5, zorder=0)
        nh = sum(z['kind'] == 'hl' for z in zs); nf = len(zs) - nh
        ttl = 'NQZ26 · %s · %s giờ VN · Session Zones — %d vùng hợp lưu + %d hộp HVN chờ (U = %.0f điểm)' % (
            'M30, cả cửa sổ 30 ngày' if kieu == 'thang' else 'M15, 3 ngày', vn(S.t[-1]).strftime('%a %d/%m/%Y %H:%M'), nh, nf, u)
        if kieu == 'gan': ttl += ' · trong khung giá: %d' % len(vis)
        ax.set_title(ttl, color=FG, fontsize=10, loc='left')
        fn = os.path.join(HERE, 'ui', 'nq_%s_%s.png' % (vn(S.t[-1]).strftime('%Y-%m-%d_%H%M'), name))
        fig.tight_layout(); fig.savefig(fn, facecolor=BG); plt.close(fig)
        print(fn)
        for z in zs: print('    %.2f–%.2f %s' % (z['lo'], z['hi'], z['label']))


if __name__ == '__main__':
    main()
