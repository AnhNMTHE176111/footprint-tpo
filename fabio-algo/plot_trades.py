# -*- coding: utf-8 -*-
"""Vẽ từng lệnh sổ 1 (Locked value) trên nến M5 RTH: bong bóng proxy (xanh buy / đỏ sell), vùng mốc, entry / SL / TP.
Chạy: python plot_trades.py <thư mục cache>   → images/s1_*.png"""
import os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import fabio_bot as fb

CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get('TEMP', '.'), 'fabio_cache')
OUT = os.path.join(fb.HERE, 'images')
os.makedirs(OUT, exist_ok=True)
bars, lv = fb.load_raw(CACHE)
DAYS = {d.date: d for d in fb.build_days(bars, lv, extra_thresholds=())}
T = pd.read_csv(os.path.join(fb.HERE, 'trades.csv'))
T = T[T.sotay == 1]

for _, t in T.iterrows():
    d = DAYS[t.day]
    k = int(d.m5.index(next(b for b in d.m5 if b.t_close == t.t_close)))
    exit_m5 = int(d.m5_of_m1[list(d.m1_t).index(t.t_exit)])
    a, b = max(0, k - 24), min(len(d.m5), exit_m5 + 8)
    fig, ax = plt.subplots(figsize=(12, 6))
    for i in range(a, b):
        x = d.m5[i]
        col = '#2a9d55' if x.c >= x.o else '#c0392b'
        ax.plot([i, i], [x.l, x.h], color='#555', lw=0.8, zorder=1)
        ax.add_patch(plt.Rectangle((i - 0.35, min(x.o, x.c)), 0.7, max(abs(x.c - x.o), 0.25), color=col, alpha=0.6, zorder=2))
        for p, s in d.bub[i]:
            ax.scatter(i + (0.18 if s == 1 else -0.18), p, s=28, color='#1f77b4' if s == 1 else '#d62728',
                       edgecolor='k', lw=0.3, zorder=3)
    Z = d.Z
    ax.axhspan(t.gia_moc - Z, t.gia_moc + Z, color='#f4d03f', alpha=0.35, zorder=0)
    ax.axhline(t.gia_moc, color='#b7950b', lw=1, ls='--')
    side = int(t.side)
    tp = t.entry + side * 2 * t.R
    ax.hlines([t.entry], k + 0.5, exit_m5 + 0.5, color='k', lw=1.2)
    ax.hlines([t.sl], k + 0.5, exit_m5 + 0.5, color='#c0392b', lw=1.2, ls=':')
    ax.hlines([tp], k + 0.5, exit_m5 + 0.5, color='#2a9d55', lw=1.2, ls=':')
    ax.axvline(k, color='#888', lw=0.8, ls='--')
    labels = [(i, d.m5[i].hm) for i in range(a, b, 6)]
    ax.set_xticks([i for i, _ in labels]); ax.set_xticklabels(['%02d:%02d' % (h // 60, h % 60) for _, h in labels])
    huong = {'Tang': 'Tăng', 'Giam': 'Giảm', 'CanBang': 'Cân bằng'}[t.huong]
    ax.set_title('%s · %s %s · %s %s @ %.2f (vùng ±%.2f) · hướng ưu tiên %s · %s %+.2fR' % (
        t.day, 'buy' if side == 1 else 'sell', t.giai_doan, t.nhom, t.moc, t.gia_moc, Z, huong, t.outcome, t.r), fontsize=10)
    ax.set_xlabel('giờ New York (nến M5)'); ax.grid(alpha=0.2)
    ehm = int(d.m1_hm[list(d.m1_t).index(t.t_entry)])
    fn = os.path.join(OUT, 's1_%s_%02d%02d_NY.png' % (t.day, ehm // 60, ehm % 60))
    fig.tight_layout(); fig.savefig(fn, dpi=90); plt.close(fig)
    print(fn)
