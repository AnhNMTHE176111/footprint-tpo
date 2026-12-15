"""Đọc footprint M1, gộp khung, chạy luật chấm của ref_vap.py (chế độ Theo CORVEN). Dùng chung cho các phép đo MBT."""
import os, sys, pickle, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../vap_multiplier_2026-11-29'))
import ref_vap as R
DATA = os.path.join(HERE, '../../../data-export/data-footprint/')
FILES = {
    'MBT': ('fp_MBTZ26_XCME_Time_20261115-20261215_30d11h.csv', 5.0, 'MBTZ26', None),
    'NQ':  ('fp_NQZ26_XCME_Time_20261109-20261210_30d14h.csv', 0.25, 'NQZ26', '2026-11-24'),
    'GC':  ('fp_GCZ26_XCEC_Time_20261108-20261118_9d16h.csv', 0.1, 'GCZ26', None),
}

def load(sym):
    f, tick, name, since = FILES[sym]
    pk = os.path.join(HERE, f'_cache_{sym}.pkl')
    if os.path.exists(pk):
        return pickle.load(open(pk, 'rb'))
    B = R.load_csv(DATA + f, tick, since)
    pickle.dump(B, open(pk, 'wb'))
    return B

def resample(B, mins):
    """B: list (t_str, t_phut, o, h, l, c, cells). Gộp theo mins phút (mốc chia hết)."""
    if mins == 1: return B
    out = []; cur = None
    for t, tm, o, h, l, c, cells in B:
        k = int(tm // mins) * mins
        if cur is None or cur[1] != k:
            if cur: out.append(fin(cur))
            cur = [t, k, o, h, l, c, {}]
        cur[3] = max(cur[3], h); cur[4] = min(cur[4], l); cur[5] = c
        for tk, b, a, v in cells:
            x = cur[6].get(tk)
            cur[6][tk] = (b, a, v) if x is None else (x[0] + b, x[1] + a, x[2] + v)
    if cur: out.append(fin(cur))
    return out

def fin(c):
    return (c[0], float(c[1]), c[2], c[3], c[4], c[5], sorted((tk, *x) for tk, x in c[6].items()))

def vn_hour(tm):
    return int(((tm / 60.0) + 7) % 24)
