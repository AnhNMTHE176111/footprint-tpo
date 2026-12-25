# -*- coding: utf-8 -*-
"""Tiện ích phân tích bảng lệnh (chỉ đọc DEV trừ khi gọi rõ split khác)."""
import os, sys
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, bt   # noqa: E402
import build_ev   # noqa: E402

pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 60)


def boot_ci(R, sess, n_boot=1000, seed=7):
    """Khoảng 5–95 % của R trung bình, lấy mẫu lại theo phiên."""
    R = np.asarray(R, float); sess = np.asarray(sess)
    if len(R) == 0:
        return np.nan, np.nan
    u, g = np.unique(sess, return_inverse=True)
    s, m = np.bincount(g, weights=R), np.bincount(g)
    pick = np.random.default_rng(seed).integers(0, len(u), (n_boot, len(u)))
    den = m[pick].sum(1)
    return tuple(np.percentile(s[pick].sum(1) / np.maximum(den, 1), [5, 95]))


def row(E, label=None, rcol='R2', xcol='x2', ci=True):
    """Một dòng thống kê của tập lệnh E (đã bỏ lệnh không vào được)."""
    E = E[E[rcol].notna()]
    n = len(E)
    if n == 0:
        return dict(label=label, n=0)
    hit = (E[xcol] == 1).mean()
    d = dict(label=label, n=n, ses=E.sess.nunique(), hit=hit, R=E[rcol].mean(), tot=E[rcol].sum())
    if rcol == 'R2':
        d.update(cHit=E.cHit.mean(), cR=E.cR2.mean(), lift=hit - E.cHit.mean(), dR=E[rcol].mean() - E.cR2.mean())
    if ci:
        d['lo5'], d['hi95'] = boot_ci(E[rcol].values, E.sess.values)
    return d


def table(E, by, rcol='R2', xcol='x2', min_n=1, ci=True):
    rows = []
    for key, g in E.groupby(by, observed=True, dropna=False):
        r = row(g, key, rcol, xcol, ci)
        if r['n'] >= min_n:
            rows.append(r)
    return pd.DataFrame(rows)


def show(df, title=None):
    if title:
        print('\n### ' + title)
    if len(df) == 0:
        print('(trống)'); return
    f = {c: (lambda v: f'{v:.3f}') for c in df.columns if df[c].dtype.kind == 'f'}
    print(df.to_string(index=False, formatters=f))


def dedup(E):
    """Bỏ tín hiệu ra khi lệnh trước của CÙNG tập chưa đóng (một vị thế tại một thời điểm)."""
    E = E[E.R2.notna()].sort_values('i_sig', kind='stable')
    keep = bt.dedup(E.i_sig.values, E.i_exit.values)
    return E[keep]
