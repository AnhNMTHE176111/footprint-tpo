"""Bảng so thật / đối chứng cho bảng sự kiện của engine.py (lấy mẫu lại theo khối phiên).

    import tab
    ev, lv, near = tab.load()
    t = tab.cmp(ev, query="mode == 's25'", by=['fam', 'kind'])
    print(tab.md(t))
"""
import os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

TRAIN_END = '2026-10-16'
TEST_START = '2026-10-19'
METRICS = ('bnc_10', 'bnc_20', 'r2', 'c_r2', 'cf')


def load(cache=None):
    """-> (events đã gắn f_* + label của mốc gốc + n_near, levels_all, near)."""
    if cache is None:
        import lib
        cache = lib.CACHE
    ev = pd.read_pickle(os.path.join(cache, 'events.pkl'))
    lv = pd.read_pickle(os.path.join(cache, 'levels_all.pkl'))
    near = pd.read_pickle(os.path.join(cache, 'near.pkl'))
    extra = [k for k in lv.columns if k.startswith('f_') or k == 'label']
    if extra:
        ev = ev.join(lv.set_index('lid')[extra], on='parent')
    cnt = near.groupby('eid').size()
    ev['n_near'] = np.where(ev['mode'].isin(['s25', 'nat']), cnt.reindex(ev.eid.values).fillna(0).values, np.nan)
    return ev, lv, near


def half_of(date):
    d = np.asarray(date).astype(str)
    return np.where(d <= TRAIN_END, 'TRAIN', np.where(d >= TEST_START, 'TEST', ''))


def _sums(g, metrics, dates_idx, nd):
    X = g[list(metrics)].to_numpy(np.float64)
    ok = np.isfinite(X)
    S = np.zeros((nd, len(metrics))); N = np.zeros((nd, len(metrics)))
    np.add.at(S, dates_idx, np.where(ok, X, 0.0))
    np.add.at(N, dates_idx, ok.astype(np.float64))
    return S, N


def _one(g, metrics, nboot, seed):
    real = g[g.ctl == 0]; ctl = g[g.ctl == 1]
    dates, inv = np.unique(g['date'].astype(str).values, return_inverse=True)
    nd = len(dates)
    isr = (g.ctl.values == 0)
    Sr, Nr = _sums(real, metrics, inv[isr], nd)
    Sc, Nc = _sums(ctl, metrics, inv[~isr], nd)
    row = dict(n_real=len(real), n_ctl=len(ctl), n_days=nd)
    with np.errstate(invalid='ignore', divide='ignore'):
        mr = Sr.sum(0) / Nr.sum(0); mc = Sc.sum(0) / Nc.sum(0)
        if nboot and nd > 0:
            rng = np.random.default_rng(seed)
            pick = rng.integers(0, nd, size=(nboot, nd))
            W = np.zeros((nboot, nd))
            np.add.at(W, (np.repeat(np.arange(nboot), nd), pick.ravel()), 1.0)
            db = (W @ Sr) / (W @ Nr) - (W @ Sc) / (W @ Nc)
            lo = np.nanpercentile(db, 5, axis=0) if np.isfinite(db).any() else np.full(len(metrics), np.nan)
            hi = np.nanpercentile(db, 95, axis=0) if np.isfinite(db).any() else np.full(len(metrics), np.nan)
        else:
            lo = hi = np.full(len(metrics), np.nan)
    for j, m in enumerate(metrics):
        row[m + '_real'] = mr[j]; row[m + '_ctl'] = mc[j]; row[m + '_d'] = mr[j] - mc[j]
        row[m + '_lo'] = lo[j]; row[m + '_hi'] = hi[j]
    return row


def cmp(ev, query=None, by=None, metrics=METRICS, split=True, nboot=1000, seed=0):
    """So thật (ctl = 0) với đối chứng (ctl = 1) theo nhóm `by` (+ nửa TRAIN / TEST nếu split).
    Mỗi metric: trung bình thật / đối chứng (bỏ NaN), hiệu _d, khoảng 5–95 % của hiệu (_lo, _hi) bằng lấy mẫu lại các ngày (date) có hoàn lại."""
    e = ev.query(query) if query else ev
    keys = [] if by is None else ([by] if isinstance(by, str) else list(by))
    if split:
        e = e.assign(half=half_of(e['date']))
        e = e[e.half != '']
        keys = keys + ['half']
    metrics = tuple(metrics)
    rows = []
    if keys:
        for k, g in e.groupby(keys, observed=True, sort=True):
            k = k if isinstance(k, tuple) else (k,)
            r = dict(zip(keys, k)); r.update(_one(g, metrics, nboot, seed)); rows.append(r)
    else:
        rows.append(_one(e, metrics, nboot, seed))
    out = pd.DataFrame(rows)
    if split and len(out):
        out['half'] = pd.Categorical(out['half'], ['TRAIN', 'TEST'])
        out = out.sort_values(keys, kind='stable').reset_index(drop=True)
    return out


def cmp_parent(ev, lids, query=None, by=None, metrics=METRICS, split=True, nboot=1000, seed=0):
    """Như cmp, nhưng thật = sự kiện ctl = 0 có lid ∈ lids, đối chứng = mọi sự kiện ctl = 1 có parent ∈ lids."""
    lids = np.asarray(list(lids))
    e = ev[((ev.ctl == 0) & ev.lid.isin(lids)) | ((ev.ctl == 1) & ev.parent.isin(lids))]
    return cmp(e, query=query, by=by, metrics=metrics, split=split, nboot=nboot, seed=seed)


def md(df, digits=3, ci=True, metrics=None):
    """Bảng markdown gọn: mỗi metric một ô 'thật / đối chứng / Δ [lo, hi]'."""
    if metrics is None:
        metrics = [c[:-5] for c in df.columns if c.endswith('_real') and c != 'n_real']
    keys = [c for c in df.columns if not any(c.startswith(m + '_') for m in metrics) and c not in ('n_real', 'n_ctl', 'n_days')]
    f = lambda x: '—' if not np.isfinite(x) else ('%.*f' % (digits, x))
    head = keys + ['n_real', 'n_ctl'] + list(metrics)
    lines = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for _, r in df.iterrows():
        cells = [str(r[k]) for k in keys] + [str(int(r['n_real'])), str(int(r['n_ctl']))]
        for m in metrics:
            s = '%s / %s / Δ %s' % (f(r[m + '_real']), f(r[m + '_ctl']), f(r[m + '_d']))
            if ci:
                s += ' [%s, %s]' % (f(r[m + '_lo']), f(r[m + '_hi']))
            cells.append(s)
        lines.append('| ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def show(df, **kw):
    print(md(df, **kw))


if __name__ == '__main__':
    ev, lv, near = load()
    t = cmp(ev, query="mode == 's25'", by=['fam', 'kind'], metrics=('bnc_10', 'bnc_20', 'r2', 'cf', 'c_r2'), split=False)
    show(t)
