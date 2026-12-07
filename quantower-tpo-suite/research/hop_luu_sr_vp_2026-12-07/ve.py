#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ve.py — PNG mô phỏng giao diện lớp "Vùng hợp lưu" trên nến M15 của NQZ26 (đúng thứ indicator sẽ vẽ, SPEC.md §7).
Chạy: python ve.py   → ui/*.png. Bản "_thanh_phan" vẽ thêm khung nét đứt của thành phần VP gốc để thấy vùng hẹp lại thế nào
(khung đó KHÔNG có trong indicator)."""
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
SUP, RES, BG, FG, GRID, HVN = '#26A69A', '#EF5350', '#131722', '#B2B5BE', '#1E222D', '#FF8F00'
CASES = [('2026-11-24 06:30', 'gia_trong_khang_cu'), ('2026-11-27 16:30', 'hai_ho_tro_mot_khang_cu'), ('2026-12-01 08:30', 'hai_ho_tro'),
         ('2026-12-03 09:00', 'ho_tro_va_khang_cu'), ('2026-12-01 19:00', 'khong_co_vung')]


def main():
    d = pickle.load(open(CACHE, 'rb'))
    m30, m1 = d['m30'], d['m1']
    S = H.Series(m30['t'], m30['o'], m30['h'], m30['l'], m30['c'], *d['lv'], TICK, 2)
    piv = H.pivots(S)
    os.makedirs(os.path.join(HERE, 'ui'), exist_ok=True)
    ts = lambda s: int(dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp())
    vn = lambda t: dt.datetime.utcfromtimestamp(int(t) + 7 * 3600)
    for when, name in CASES:
        jn = int(np.searchsorted(S.t, ts(when))); j = jn - 1
        t_end = int(S.t[jn]) + 1800
        st = H.structure(S, H.P, j, piv)
        now = float(S.c[jn]); u = st['u']
        zs = H.display(S, st, now)
        for extra in (False, True):
            if extra and not zs: continue
            # nến M15 từ M1: 3 ngày lịch trước thời điểm (bỏ khoảng nghỉ ⇒ trục x theo chỉ số nến)
            m = (m1['t'] >= t_end - 3 * 86400) & (m1['t'] < t_end)
            t1, o1, h1, l1, c1 = (m1[k][m] for k in 'tohlc')
            key = t1 // 900; ks, first = np.unique(key, return_index=True)
            last = np.r_[first[1:] - 1, len(key) - 1]
            O = o1[first]; C = c1[last]; Hh = np.maximum.reduceat(h1, first); L = np.minimum.reduceat(l1, first); T = ks * 900
            n = len(T)
            xi = lambda t: int(np.clip(np.searchsorted(T, t, side='right') - 1, 0, n - 1))
            fig, ax = plt.subplots(figsize=(15, 7.6), dpi=110); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
            up = C >= O
            for msk, col in ((up, SUP), (~up, RES)):
                x = np.nonzero(msk)[0]
                ax.vlines(x, L[msk], Hh[msk], color=col, lw=0.8, zorder=3)
                ax.bar(x, np.maximum(np.abs(C - O)[msk], TICK), 0.7, bottom=np.minimum(O, C)[msk], color=col, zorder=3, lw=0)
            xr = n + 34                                  # lề phải cho nhãn
            ylo, yhi = L.min(), Hh.max()
            for z in zs: ylo, yhi = min(ylo, z['lo']), max(yhi, z['hi'])
            pad = (yhi - ylo) * 0.04
            labels = []; kx = 0; seen = set()
            for z in zs:
                col = SUP if z['side'] > 0 else RES
                x0 = xi(int(S.t[z['oldest']])) - 0.5 if S.t[z['oldest']] >= T[0] else -1
                ax.add_patch(Rectangle((x0, z['lo']), xr - x0, z['hi'] - z['lo'], fc=col, alpha=0.16, lw=0, zorder=1))
                far, near = (z['hi'], z['lo']) if z['side'] < 0 else (z['lo'], z['hi'])
                near_sr = z['pmin'] if z['side'] < 0 else z['pmax']
                ax.hlines(far, x0, xr, color=col, lw=1.4, alpha=0.9, zorder=2)                       # mép xa = điểm quay đầu ngoài cùng
                ax.hlines(near, x0, xr, color=col, lw=1.0, alpha=0.75, zorder=2, ls='-' if abs(near - near_sr) < 1e-9 else (0, (5, 3)))
                for i30, pr, kind in z['pts']:           # chấm tại từng điểm quay đầu
                    a = xi(int(S.t[i30])); b = min(n - 1, a + 1)
                    if S.t[i30] < T[0]: continue
                    xx = a if (Hh[a] == pr if kind > 0 else L[a] == pr) else b
                    off = (yhi - ylo) * 0.007
                    ax.plot([xx], [pr + off if kind > 0 else pr - off], marker='v' if kind > 0 else '^', ms=5, color=col, mec=BG, mew=0.5, zorder=5)
                labels.append(((z['lo'] + z['hi']) / 2, z['label'], col))
                if extra:
                    for Lv in st['levels']:
                        if not (Lv['lo'] <= z['pmax'] + H.P['Tol'] * u and Lv['hi'] >= z['pmin'] - H.P['Tol'] * u): continue
                        if (Lv['name'], Lv['lo'], Lv['hi']) in seen: continue
                        seen.add((Lv['name'], Lv['lo'], Lv['hi'])); kx += 1
                        if Lv['band']:
                            ax.add_patch(Rectangle((-1, Lv['lo']), n + 1, Lv['hi'] - Lv['lo'], fill=False, ec=HVN, lw=1.0, ls=(0, (2, 3)), zorder=2))
                            ax.text(1 + 17 * ((kx - 1) % 6), Lv['hi'], '%s %.0f–%.0f' % (H.TEN[Lv['name']], Lv['lo'], Lv['hi']), color=HVN, fontsize=7.5, va='bottom', zorder=6)
                        else:
                            ax.hlines(Lv['lo'], -1, n, color=HVN, lw=0.9, ls=(0, (2, 3)), zorder=2)
                            ax.text(1 + 17 * ((kx - 1) % 6), Lv['lo'], '%s %.0f' % (H.TEN[Lv['name']], Lv['lo']), color=HVN, fontsize=7.5, va='bottom', zorder=6)
            # nhãn sát mép phải, đẩy cho khỏi đè nhau
            labels.sort(key=lambda q: q[0]); hstep = (yhi - ylo + 2 * pad) * 0.035; prev = -1e18
            for y, txt, col in labels:
                y = max(y, prev + hstep); prev = y
                ax.text(xr - 0.6, y, txt, color=col, fontsize=9, fontweight='bold', ha='right', va='center', zorder=7,
                        bbox=dict(fc='#101014', ec='none', alpha=0.85, pad=1.5))
            ax.hlines(now, 0, xr, color=FG, lw=0.6, ls=':', zorder=2)
            ax.text(xr, now, ' %.2f' % now, color=FG, fontsize=8, va='center', clip_on=False)
            ax.set_xlim(-1, xr); ax.set_ylim(ylo - pad, yhi + pad)
            tk = []
            for i in range(n):
                if (T[i] + 7 * 3600) % (6 * 3600) == 0 and (not tk or i - tk[-1] >= 12): tk.append(i)
            ax.set_xticks(tk); ax.set_xticklabels([vn(T[i]).strftime('%d/%m %H:%M') for i in tk], color=FG, fontsize=8)
            ax.tick_params(colors=FG, labelsize=8); ax.yaxis.tick_right()
            for sp in ax.spines.values(): sp.set_color(GRID)
            ax.grid(color=GRID, lw=0.5, zorder=0)
            ttl = 'NQZ26 · M15 · %s giờ VN · Session Zones — vùng hợp lưu (U = %.0f điểm)' % (vn(S.t[jn]).strftime('%d/%m/%Y %H:%M'), u)
            if not zs: ttl += ' · không có vùng nào đủ điều kiện'
            if extra: ttl += ' · khung cam nét đứt = thành phần VP gốc (chỉ để so, indicator không vẽ)'
            ax.set_title(ttl, color=FG, fontsize=10, loc='left')
            fn = os.path.join(HERE, 'ui', 'nq_%s_%s%s.png' % (vn(S.t[jn]).strftime('%Y-%m-%d_%H%M'), name, '_thanh_phan' if extra else ''))
            fig.tight_layout(); fig.savefig(fn, facecolor=BG); plt.close(fig)
            print(fn, '|', ' | '.join('%s %.2f–%.2f' % (z['label'], z['lo'], z['hi']) for z in zs))


if __name__ == '__main__':
    main()
