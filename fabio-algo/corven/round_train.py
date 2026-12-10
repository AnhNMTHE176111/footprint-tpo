# -*- coding: utf-8 -*-
"""Một vòng tối ưu trên TRAIN (SPEC-V2 mục 8): chạy cấu hình của vòng, in bảng + đối chứng, ghi lệnh, vẽ chart M1 từng lệnh.
Chạy: python round_train.py <thư mục cache> <số vòng>
Ra: rounds/vong<r>/trades.csv, rounds/vong<r>/bang.md, rounds/vong<r>/sl/*.png (mỗi lệnh SL), rounds/vong<r>/tp/*.png"""
import os, pickle, sys
from collections import defaultdict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import corven_bot as CB
import rounds_cfg as RC

CACHE, R = sys.argv[1], int(sys.argv[2])
cfg = RC.cfg_of(R)
OUT = os.path.join(CB.HERE, 'rounds', 'vong%d' % R)
os.makedirs(os.path.join(OUT, 'sl'), exist_ok=True); os.makedirs(os.path.join(OUT, 'tp'), exist_ok=True)

pk = os.path.join(CACHE, 'corven_train_ctx.pkl')
if os.path.exists(pk):
    c = pickle.load(open(pk, 'rb'))
else:
    c = CB.build(CACHE); pickle.dump(c, open(pk, 'wb'), protocol=4)
assert c.until == CB.TRAIN_END
days = CB.trading_days(c, CB.TRAIN)
ND = len(days)
cands = CB.scan(c, days, cfg)
tr = CB.run(c, days, cands, cfg)
half = days[len(days) // 2].date

L = []
w = L.append
HDR = '| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |\n|---|---|---|---|---|---|---|---|---|---|---|'


def row(name, ts):
    s = CB.stats(ts, ND)
    if s['n'] == 0:
        return '| %s | 0 | | | | | | | | | |' % name
    return '| %s | %d | %.0f %% | %+.3f | %+.3f | %+.1f | %d | %.1f | %.2f | %.1f | %s |' % (
        name, s['n'], 100 * s['wr'], s['avg'], s['avg_g'], s['tot'], s['streak'], s['dd'], s['perday'], s['medR'], s['oc'])


def split(title, key):
    w('\n### ' + title + '\n'); w(HDR)
    g = defaultdict(list)
    for t in tr:
        ks = key(t)
        for k in (ks if isinstance(ks, list) else [ks]):
            g[k].append(t)
    for k in sorted(g):
        w(row(k, g[k]))


w('# Vòng %d — TRAIN (%s → %s, %d ngày)\n' % (R, days[0].date, days[-1].date, ND))
w('Luật thêm của vòng: %s\n' % (', '.join(n for n, _ in cfg.extra) or 'không (bản gốc SPEC-V2)'))
w('Ứng viên trước quản lý vị thế: %d (%.2f/ngày).\n' % (len(cands), len(cands) / ND))
w(HDR); w(row('**Cả TRAIN**', tr))
rc = CB.random_control(days, tr, cfg)
w('\nĐối chứng vào ngẫu nhiên: trung vị %+.3f · phân vị 95 %+.3f · vị trí lệnh thật **%.0f %%**' % (rc['med'], rc['p95'], 100 * rc['pos']))
best2 = sorted({t['date'] for t in tr}, key=lambda d: -sum(t['r'] for t in tr if t['date'] == d))[:2]
rest = [t for t in tr if t['date'] not in best2]
w('\nBỏ 2 ngày lời nhất (%s): %d lệnh, R/lệnh %+.3f' % (', '.join(best2), len(rest), np.mean([t['r'] for t in rest])))
zo = CB.run(c, days, CB.scan_zone_only(c, days, cfg), cfg)
co = CB.run(c, days, CB.scan_confirm_only(c, days, cfg), cfg)
w('\n' + HDR); w(row('Đối chứng: zone, không xác nhận', zo)); w(row('Đối chứng: xác nhận, không zone', co))
split('Hai nửa TRAIN', lambda t: 'nửa đầu (< %s)' % half if t['date'] < half else 'nửa sau')
split('Hướng', lambda t: 'buy' if t['side'] == 1 else 'sell')
split('Loại mốc', lambda t: t['moc'])
split('Nhóm mốc', lambda t: 'D1' if t['nhom'] == 'D1' else 'DEV' if t['nhom'] == 'DEV' else 'D2–5')
split('Thuận / đánh ngược', lambda t: 'đánh ngược' if t['danh_nguoc'] else 'thuận')
split('Tín hiệu thứ hai', lambda t: t['sec'].split('+'))
split('Phiên', lambda t: 'Âu (03:00–09:30)' if t['hm'] < 570 else 'Mỹ')
split('Hướng ưu tiên', lambda t: t['huong'])
open(os.path.join(OUT, 'bang.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')


# ---------------------------------------------------------------- mổ lệnh: số liệu + chart
def describe(t):
    """Số liệu để mổ: cách giá tới vùng, đi được bao xa trước khi SL, sau SL giá có chạy về hướng lệnh không."""
    i = t['i_sig']; s = t['side']; e = t['entry']; Rr = t['R']
    ie = i + 1
    ix = int(np.nonzero(c.t == t['t_exit'])[0][0])
    path_h = c.h[ie:ix + 1].max(); path_l = c.l[ie:ix + 1].min()
    mfe = ((path_h - e) if s == 1 else (e - path_l)) / Rr                 # đi được tối đa theo hướng lệnh (R)
    after = slice(ix + 1, min(len(c.c), ix + 61))
    post = ((c.h[after].max() - e) if s == 1 else (e - c.l[after].min())) / Rr if ix + 1 < len(c.c) else np.nan
    pre = slice(max(0, i - 32), i - 2)
    move30 = (c.c[i - 3] - c.c[i - 33]) * s                               # 30 nến trước: đi CÙNG hướng lệnh (+) hay ngược (−)
    rng30 = c.h[pre].max() - c.l[pre].min()
    cum_d = c.d[max(0, i - 30):i - 2].sum() * s                           # delta cộng dồn 30 nến trước, theo hướng lệnh
    return dict(mfe_R=round(mfe, 2), sau_SL_60nen_R=round(post, 2), di_toi_vung_30nen=round(move30, 2), bien_do_30nen=round(rng30, 2),
                delta30_theo_huong=int(cum_d), nen_giu=ix - ie + 1, delta_nen_tin_hieu=int(c.d[i]), tb_delta=round(c.tb[i], 1))


def plot(t, folder):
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


rows = []
for t in tr:
    folder = 'sl' if t['outcome'] == 'SL' else 'tp'
    img = plot(t, folder)
    rows.append(dict({k: t[k] for k in ['date', 't_sig', 't_entry', 'hm', 'side', 'nhom', 'moc', 'gia_moc', 'Z', 'sec', 'danh_nguoc', 'huong',
                                       'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']}, **describe(t), img=img))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'trades.csv'), index=False)
print('\n'.join(L))
