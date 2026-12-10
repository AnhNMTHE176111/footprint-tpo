# -*- coding: utf-8 -*-
"""Vẽ chart M1 một lệnh (dùng chung cho round_train.py và run_test2.py)."""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(c, t, OUT, folder):
    i = t['i_sig']; s = t['side']
    ix = int(np.nonzero(c.t == t['t_exit'])[0][0])
    a, b = max(0, i - 60), min(len(c.c), ix + 30)
    xs = np.arange(a, b)
    fig, (ax, ad) = plt.subplots(2, 1, figsize=(14, 7.5), sharex=True, gridspec_kw=dict(height_ratios=[4, 1]))
    for k in xs:
        col = '#2a9d55' if c.c[k] >= c.o[k] else '#c0392b'
        ax.plot([k, k], [c.l[k], c.h[k]], color='#555', lw=0.6, zorder=1)
        ax.add_patch(plt.Rectangle((k - 0.35, min(c.o[k], c.c[k])), 0.7, max(abs(c.c[k] - c.o[k]), 0.25), color=col, alpha=0.65, zorder=2))
        for p in c.dotB.get(k, ()):
            ax.scatter(k + 0.15, p, s=18, color='#1f77b4', edgecolor='k', lw=0.3, zorder=3)
        for p in c.dotS.get(k, ()):
            ax.scatter(k - 0.15, p, s=18, color='#d62728', edgecolor='k', lw=0.3, zorder=3)
        if k in c.exhT:
            ax.scatter(k, c.h[k] + 1.5, marker='v', s=40, color='#e67e22', zorder=4)
        if k in c.exhB:
            ax.scatter(k, c.l[k] - 1.5, marker='^', s=40, color='#e67e22', zorder=4)
        for sd, lv in c.sh.get(k, ()):
            ax.scatter(k, lv, marker='X', s=60, color='#8e44ad', zorder=5)
        for sd, lo, hi in c.zones.get(k, ()):
            ax.add_patch(plt.Rectangle((k - 0.5, lo), 6, max(hi - lo, 0.25), color='#1f77b4' if sd > 0 else '#d62728', alpha=0.15, zorder=0))
        ad.bar(k, c.d[k], color='#1f77b4' if c.d[k] >= 0 else '#d62728', width=0.8)
    ad.plot(xs, c.tb[a:b], color='k', lw=0.8); ad.plot(xs, -c.tb[a:b], color='k', lw=0.8)
    L0, Z = t['gia_moc'], t['Z']
    ax.axhspan(L0 - Z, L0 + Z, color='#f4d03f', alpha=0.3, zorder=0); ax.axhline(L0, color='#b7950b', lw=1, ls='--')
    tp = t['entry'] + s * 2 * t['R']
    ax.hlines([t['entry']], i + 0.5, ix + 0.5, color='k', lw=1.3)
    ax.hlines([t['sl']], i + 0.5, ix + 0.5, color='#c0392b', lw=1.3, ls=':')
    ax.hlines([tp], i + 0.5, ix + 0.5, color='#2a9d55', lw=1.3, ls=':')
    ax.axvline(i, color='#888', lw=0.8, ls='--'); ad.axvline(i, color='#888', lw=0.8, ls='--')
    ax.axvspan(i - 2.5, i + 0.5, color='#aaa', alpha=0.15)
    ticks = list(range(a, b, 15))
    ad.set_xticks(ticks); ad.set_xticklabels(['%02d:%02d' % (c.hm[k] // 60, c.hm[k] % 60) for k in ticks])
    ad.set_xlabel('giờ New York (nến M1) · cột dưới: delta, đường đen: ±TB|delta|20')
    hu = {'Tang': 'Tăng', 'Giam': 'Giảm', 'CanBang': 'Cân bằng'}[t['huong']]
    ax.set_title('%s · %s · %s %s @ %.2f ±%.2f · %s · hướng ưu tiên %s · tín hiệu thứ hai: %s · %s %+.2fR' % (
        t['date'], 'buy' if s == 1 else 'sell', t['nhom'], t['moc'], L0, Z, 'đánh ngược' if t['danh_nguoc'] else 'thuận', hu,
        t['sec'], t['outcome'], t['r']), fontsize=9)
    ax.grid(alpha=0.2)
    fn = os.path.join(OUT, folder, '%s_%02d%02d_%s.png' % (t['date'], t['hm'] // 60, t['hm'] % 60, 'buy' if s == 1 else 'sell'))
    fig.tight_layout(); fig.savefig(fn, dpi=80); plt.close(fig)
    return os.path.relpath(fn, OUT).replace('\\', '/')


