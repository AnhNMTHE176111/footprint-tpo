# -*- coding: utf-8 -*-
import numpy as np, pandas as pd
def rows_of(tk, G, off=0): return (tk - off) // G
def profile(tk, vol, G=4, off=0, bid=None, ask=None):
    """-> dict row->vol (day du hang trong = 0 giua min..max), tra (rows array lien tuc, vol array[, delta array])"""
    r = rows_of(np.asarray(tk), G, off); lo, hi = r.min(), r.max()
    v = np.bincount(r - lo, weights=vol, minlength=hi - lo + 1)
    rows = np.arange(lo, hi + 1)
    if bid is None: return rows, v
    d = np.bincount(r - lo, weights=np.asarray(ask) - np.asarray(bid), minlength=hi - lo + 1)
    return rows, v, d
def value_area(v, frac=0.70):
    """Kieu co dien 2 hang (giong kernel.value_area / ProfileEngine), chay tren day hang LIEN TUC (hang trong = 0).
    POC = hang volume lon nhat (hoa -> hang thap nhat). Moi buoc: tong 2 hang ke tren vs 2 hang ke duoi, lay ben lon hon (hoa -> ben tren),
    het hang mot ben thi lay ben kia; dung khi tong >= frac * tong. Tra (i_poc, i_val, i_vah)."""
    n = len(v); tot = float(v.sum()); poc = int(np.argmax(v))
    lo = hi = poc; acc = float(v[poc]); target = frac * tot
    while acc < target and (lo > 0 or hi < n - 1):
        up = (v[hi + 1] if hi < n - 1 else 0) + (v[hi + 2] if hi < n - 2 else 0)
        dn = (v[lo - 1] if lo > 0 else 0) + (v[lo - 2] if lo > 1 else 0)
        if hi >= n - 1: acc += dn; lo = max(0, lo - 2)
        elif lo <= 0: acc += up; hi = min(n - 1, hi + 2)
        elif up >= dn: acc += up; hi = min(n - 1, hi + 2)
        else: acc += dn; lo = max(0, lo - 2)
    return poc, lo, hi
