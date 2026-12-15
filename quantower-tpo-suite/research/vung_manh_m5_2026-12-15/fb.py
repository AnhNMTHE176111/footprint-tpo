"""Bảng Fail Break (KE-HOACH-FAILBREAK.md §4) từ events.pkl đã có cột fb_*.

    python fb.py --stage train                    # NQ: kiểm bất biến + tỉ lệ NaN + chỉ nửa TRAIN
    python fb.py --stage all  --out FB-SO-LIEU-NQ.md
    set VM5_CACHE=%TEMP%\\vm5_gc & python fb.py --stage gc --out FB-SO-LIEU-GC.md
"""
import os, sys, argparse
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import tab

MAIN = ('react_10', 'home_10')
DESC = ('bnc_10', 'pha', 'bk_10', 'reactE_10', 'fb_r1', 'fb_r2', 'fb_r3')
COND = ('fb', 'fb_10', 'fbacc1', 'fbE')          # tỉ lệ có điều kiện pha = 1 (chỉ mô tả)
NBOOT = 2000


def derive(ev):
    b = ev['bnc_10'].values
    ev['pha'] = np.where(np.isnan(b), np.nan, (b == 0).astype(float))
    ev['react_10'] = np.where(np.isnan(b), np.nan, np.where(b == 1, 1.0, ev['fb_10'].values))
    ev['reactE_10'] = np.where(np.isnan(b), np.nan, np.where(b == 1, 1.0, ev['fbE_10'].values))
    ev['bk_10'] = 1.0 - ev['home_10'].values
    ev['fbacc1'] = np.where(ev['fb'].values == 1, (ev['fb_acc'].values >= 1).astype(float), ev['fb'].values)
    hy = pd.to_datetime(ev['date'].astype(str))
    ev['hy'] = hy.dt.year.astype(str) + np.where(hy.dt.month <= 6, 'H1', 'H2')
    return ev


def invariants(ev):
    out = []
    m = ev[['bnc_10', 'react_10', 'home_10']].notna().all(axis=1)
    e = ev[m]
    out.append(('bnc_10 ≤ react_10 ≤ home_10 (%d dòng đủ)' % len(e),
                int(((e.bnc_10 > e.react_10) | (e.react_10 > e.home_10)).sum())))
    out.append(('fb = 1 ⇒ bnc_10 = 0', int(((ev.fb == 1) & (ev.bnc_10 != 0)).sum())))
    out.append(('fb = 1 ⇒ fb_risk_u > 0', int(((ev.fb == 1) & ~(ev.fb_risk_u > 0)).sum())))
    out.append(('fbE = 1 ⇒ fbE_risk_u > 0', int(((ev.fbE == 1) & ~(ev.fbE_risk_u > 0)).sum())))
    return out


def nan_rates(ev, keys):
    g = ev.groupby(keys + ['ctl'], observed=True)
    r = g.agg(n=('react_10', 'size'), nan_react=('react_10', lambda x: x.isna().mean()), nan_home=('home_10', lambda x: x.isna().mean()),
              pha=('pha', 'mean'))
    return r.reset_index()


def table(ev, query=None, split=True, by=('fam', 'mode'), metrics=MAIN, ctl_min_shift=None):
    e = ev if query is None else ev.query(query)
    if ctl_min_shift is not None:
        e = e[(e.ctl == 0) | (e.shift_u.abs() >= ctl_min_shift)]
    return tab.cmp(e, by=list(by), metrics=metrics, split=split, nboot=NBOOT, seed=0)


def section(title, df, metrics):
    return '### %s\n\n%s\n' % (title, tab.md(df, metrics=list(metrics)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', choices=['train', 'all', 'gc'], required=True)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    ev, lv, near = tab.load()
    ev = ev[ev['mode'].isin(['s25', 's50'])].copy()
    ev['mode'] = ev['mode'].astype(str)
    ev = derive(ev)
    import lib
    parts = ['# Số liệu Fail Break — %s (cache %s)\n' % (a.stage, os.path.basename(lib.CACHE))]
    inv = invariants(ev)
    parts.append('## Bất biến (số dòng vi phạm)\n\n' + '\n'.join('- %s: %d' % x for x in inv) + '\n')
    if a.stage == 'train':
        ev = ev.assign(half=tab.half_of(ev['date']))
        ev = ev[ev.half == 'TRAIN']
    nr = nan_rates(ev, ['fam', 'mode'])
    parts.append('## Tỉ lệ NaN và tỉ lệ PHÁ (thật ctl=0 / đối chứng ctl=1)\n\n' + nr.to_markdown(index=False, floatfmt='.3f') + '\n')
    split = a.stage != 'gc'
    if a.stage == 'train':
        split = False
    parts.append('## Thước chính (mọi lần chạm)\n')
    parts.append(section('react_10, home_10', table(ev, split=split), MAIN))
    parts.append(section('s50, đối chứng chỉ |shift_u| ≥ 1,5', table(ev, "mode == 's50'", split=split, ctl_min_shift=1.5), MAIN))
    parts.append('## Mô tả (không dùng kết luận)\n')
    parts.append(section('bnc_10, pha, bk_10, reactE_10, fb_r*', table(ev, split=split, metrics=DESC), DESC))
    parts.append(section('có điều kiện PHÁ: fb, fb_10, fb có nến đóng ngoài, fbE', table(ev, 'pha == 1', split=split, metrics=COND), COND))
    if a.stage == 'gc':
        parts.append('## GC theo nửa năm (thước chính)\n')
        parts.append(section('react_10, home_10 theo nửa năm', table(ev, split=False, by=('fam', 'mode', 'hy')), MAIN))
    txt = '\n'.join(parts)
    print(txt)
    if a.out:
        with open(os.path.join(HERE, a.out), 'w', encoding='utf-8') as f:
            f.write(txt)


if __name__ == '__main__':
    main()
