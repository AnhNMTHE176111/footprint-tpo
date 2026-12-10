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

import chart_m1 as CM
import corven_bot as CB
import rounds_cfg as RC

CACHE, R = sys.argv[1], int(sys.argv[2])
FULL = len(sys.argv) > 3 and sys.argv[3] == 'full'     # giai đoạn 3 (SPEC-V2 mục 14): học trên toàn bộ dữ liệu 09-16 → 12-02
cfg = RC.cfg_of(R)
OUT = os.path.join(CB.HERE, 'rounds', 'vong%d%s' % (R, '_full' if FULL else ''))
os.makedirs(os.path.join(OUT, 'sl'), exist_ok=True); os.makedirs(os.path.join(OUT, 'tp'), exist_ok=True)

if FULL:
    pk = os.path.join(CACHE, 'corven_full_ctx.pkl')
    if os.path.exists(pk):
        c = pickle.load(open(pk, 'rb'))
    else:
        c = CB.build(CACHE, until=CB.FULL_END, allow_test=True); pickle.dump(c, open(pk, 'wb'), protocol=4)
    assert c.until == CB.FULL_END
    days = CB.trading_days(c, CB.FULL)
else:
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


w('# Vòng %d — %s (%s → %s, %d ngày)\n' % (R, 'TOÀN BỘ DỮ LIỆU' if FULL else 'TRAIN', days[0].date, days[-1].date, ND))
w('Luật thêm của vòng: %s\n' % (', '.join([n for n, _ in cfg.extra] + [k for k in ('sl_close', 'doi_vai') if getattr(cfg, k)]) or 'không (bản gốc SPEC-V2)'))
w('Ứng viên trước quản lý vị thế: %d (%.2f/ngày).\n' % (len(cands), len(cands) / ND))
w(HDR); w(row('**Cả TRAIN**', tr))
rc = CB.random_control(days, tr, cfg, c=c)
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
    return CM.plot(c, t, OUT, folder)


rows = []
for t in tr:
    folder = 'sl' if t['outcome'] == 'SL' else 'tp'
    img = plot(t, folder)
    rows.append(dict({k: t[k] for k in ['date', 't_sig', 't_entry', 'hm', 'side', 'nhom', 'moc', 'gia_moc', 'Z', 'sec', 'danh_nguoc', 'huong',
                                       'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']}, **describe(t), img=img))
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'trades.csv'), index=False)
print('\n'.join(L))
