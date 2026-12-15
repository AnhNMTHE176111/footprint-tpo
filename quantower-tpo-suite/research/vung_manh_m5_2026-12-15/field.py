"""Trường mốc quanh từng sự kiện (đếm mốc thật khác đang còn hạn quanh ref của sự kiện) -> field2_{mode}.pkl trong cache.

    python field.py [--mode s25]          # cache = $VM5_CACHE (mặc định %TEMP%/vm5_nq)
    import field; f = field.build(cache, 's25')

Đầu vào: events.pkl, levels_all.pkl, near.pkl (engine.py run), m1.npz (lib).
Đầu ra: bảng sự kiện của mode (đã gắn f_* + label của mốc gốc, n_near, half) + các cột đếm:

Nhóm (cột {nhóm}_{tag}, tag a = |Δ| ≤ 0,15 U, b = ≤ 0,25 U; Δ = ref mốc khác − ref sự kiện, theo U lúc chạm):
  Ssame / Sopp   điểm quay đầu cùng vai / khác vai (vai: hỗ trợ side +1 ↔ piv_lo, kháng cự side −1 ↔ piv_hi)
  VPd (poc/vah/val/vwap kỳ d, r) · VPw (kỳ w) · VPc (c5, c10, w0) · VPon (on)
  HVNd / LVNd (kỳ d, r, on) · HVNw / LVNw (w, c5, c10, w0)
  Rd (pdh, pdl, rth_hi, rth_lo) · Ron (onh, onl) · Rw (wkh, wkl) · Rm (settle, rth_open, ib_hi, ib_lo, wk_open)
  Chl / Cbox (họ C: hl / hvnbox)
  {nhóm}maj_{tag}: chỉ điểm quay đầu "lớn" (f_left_h ≥ 23 giờ).
Điểm quay đầu theo tuổi (tag a, b, c = 0,08 U; tuổi = sess0 của sự kiện − phiên chứa nến đỉnh / đáy src_a):
  s_today / s_1_2 / s_3_5 / s_6p   cùng vai, tuổi 0 / 1–2 / 3–5 / ≥ 6 phiên
  o_today / o_1_5 / o_6p           khác vai, tuổi 0 / 1–5 / ≥ 6
  s_days / o_days                  số phiên khác nhau chứa các điểm cùng vai / khác vai
Sự kiện thật (ctl = 0) tự đếm chính mốc của nó (Δ = 0); sự kiện đối chứng thì không.
Các cột đếm là int16, thiếu = 0. Cột nhóm chỉ có khi nhóm đó xuất hiện ít nhất một lần.
"""
import os, sys, argparse
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import lib
import tab

TOL1 = ((0.15, 'a'), (0.25, 'b'))
TOL2 = ((0.15, 'a'), (0.25, 'b'), (0.08, 'c'))
MAJ_LEFT_H = 23


def load_events(cache, mode, near):
    """Như tab.load() nhưng chỉ giữ mode (đỡ RAM); thứ tự cột y như tab.load() + half."""
    ev = pd.read_pickle(os.path.join(cache, 'events.pkl'))
    ev = ev[ev['mode'] == mode]
    lv = pd.read_pickle(os.path.join(cache, 'levels_all.pkl'))
    extra = [k for k in lv.columns if k.startswith('f_') or k == 'label']
    if extra:
        ev = ev.join(lv.set_index('lid')[extra], on='parent')
    cnt = near.groupby('eid').size()
    ev['n_near'] = np.where(ev['mode'].isin(['s25', 'nat']), cnt.reindex(ev.eid.values).fillna(0).values, np.nan)
    if 'half' not in ev:
        ev['half'] = tab.half_of(ev['date'])
    return ev.copy(), lv


def _with_self(near, ev):
    selfr = ev.loc[ev.ctl == 0, ['eid', 'lid']].rename(columns={'lid': 'lid_other'})
    selfr['d_u'] = 0.0
    return pd.concat([near, selfr], ignore_index=True)


GROUPS = ['Ssame', 'Sopp', 'VPd', 'VPw', 'VPc', 'VPon', 'HVNd', 'HVNw', 'LVNd', 'LVNw', 'Rd', 'Ron', 'Rw', 'Rm', 'Chl', 'Cbox']


def _groups(lid, eside, L):
    """Mã nhóm (chỉ số trong [''] + GROUPS, 0 = không nhóm) và cờ 'lớn' của từng dòng lân cận."""
    k = L['kind'].reindex(lid).values
    f = L['fam'].reindex(lid).values
    p = L['per'].reindex(lid).values
    left_h = L['f_left_h'].reindex(lid).values if 'f_left_h' in L else np.full(len(lid), np.nan)
    s = eside
    same = ((k == 'piv_lo') & (s == 1)) | ((k == 'piv_hi') & (s == -1))
    isS = f == 'S'
    line = np.isin(k, ['poc', 'vah', 'val', 'vwap'])
    G = {g: j + 1 for j, g in enumerate(GROUPS)}
    grp = np.zeros(len(lid), np.int8)
    grp[isS & same] = G['Ssame']; grp[isS & ~same] = G['Sopp']
    grp[(f == 'V') & line & np.isin(p, ['d', 'r'])] = G['VPd']
    grp[(f == 'V') & line & (p == 'w')] = G['VPw']
    grp[(f == 'V') & line & np.isin(p, ['c5', 'c10', 'w0'])] = G['VPc']
    grp[(f == 'V') & line & (p == 'on')] = G['VPon']
    grp[(f == 'V') & (k == 'hvn') & np.isin(p, ['d', 'r', 'on'])] = G['HVNd']
    grp[(f == 'V') & (k == 'hvn') & np.isin(p, ['w', 'c5', 'c10', 'w0'])] = G['HVNw']
    grp[(f == 'V') & (k == 'lvn') & np.isin(p, ['d', 'r', 'on'])] = G['LVNd']
    grp[(f == 'V') & (k == 'lvn') & np.isin(p, ['w', 'c5', 'c10', 'w0'])] = G['LVNw']
    grp[(f == 'R') & np.isin(k, ['pdh', 'pdl', 'rth_hi', 'rth_lo'])] = G['Rd']
    grp[(f == 'R') & np.isin(k, ['onh', 'onl'])] = G['Ron']
    grp[(f == 'R') & np.isin(k, ['wkh', 'wkl'])] = G['Rw']
    grp[(f == 'R') & np.isin(k, ['settle', 'rth_open', 'ib_hi', 'ib_lo', 'wk_open'])] = G['Rm']
    grp[(f == 'C') & (k == 'hl')] = G['Chl']
    grp[(f == 'C') & (k == 'hvnbox')] = G['Cbox']
    maj = isS & (left_h >= MAJ_LEFT_H)
    return grp, maj


def _count_cols(out, row, grp, m, suffix):
    """Thêm cột đếm {nhóm}{suffix} cho các nhóm có mặt trong m, theo thứ tự tên (như groupby().unstack())."""
    names = [''] + GROUPS
    ng = len(names); ne = len(out)
    cnt = np.bincount(row[m].astype(np.int64) * ng + grp[m], minlength=ne * ng).reshape(ne, ng)
    present = np.flatnonzero(np.bincount(grp[m], minlength=ng) > 0)
    for j in sorted(present, key=lambda j: names[j]):
        out[names[j] + suffix] = cnt[:, j].astype(np.int16)


def build(cache=None, mode='s25', save=True):
    """Dựng bảng trường mốc của mode -> DataFrame (và ghi field2_{mode}.pkl vào cache nếu save)."""
    cache = cache or lib.CACHE
    D = lib.load(cache)
    near0 = pd.read_pickle(os.path.join(cache, 'near.pkl'))
    ev, lv = load_events(cache, mode, near0)
    near0 = near0[near0.eid.isin(ev.eid.values)]
    near = _with_self(near0, ev)
    del near0
    L = lv.set_index('lid')
    out = ev.set_index('eid')
    del ev
    row = out.index.get_indexer(near.eid.values)                 # dòng sự kiện của từng dòng lân cận
    assert (row >= 0).all()
    lid = near.lid_other.values
    adu = np.abs(near.d_u.values)
    del near

    # ---- nhóm mốc trong ± 0,15 / 0,25 U
    grp, maj = _groups(lid, out['side'].values[row], L)
    for tol, tag in TOL1:
        m = adu <= tol
        _count_cols(out, row, grp, m, f'_{tag}')
        _count_cols(out, row, grp, m & maj, f'maj_{tag}')
    del grp, maj

    # ---- điểm quay đầu theo tuổi
    isS = L['fam'].reindex(lid).values == 'S'
    row, lid, adu = row[isS], lid[isS], adu[isS]
    kind = L['kind'].reindex(lid).values
    ext_i = L['src_a'].reindex(lid).values.astype(int)
    side = out['side'].values[row]
    psess = D.sess[ext_i].astype(np.int64)
    age = out['sess0'].values[row] - psess
    same = ((kind == 'piv_lo') & (side == 1)) | ((kind == 'piv_hi') & (side == -1))
    ne = len(out)
    cnt = lambda m: np.bincount(row[m], minlength=ne).astype(np.int16)
    def ndays(m):
        u = np.unique(row[m].astype(np.int64) * (int(psess.max()) + 1) + psess[m])
        return np.bincount(u // (int(psess.max()) + 1), minlength=ne).astype(np.int16)
    for tol, tag in TOL2:
        w = adu <= tol
        for nm, m in [('s_today', same & (age == 0)), ('s_1_2', same & (age >= 1) & (age <= 2)), ('s_3_5', same & (age >= 3) & (age <= 5)),
                      ('s_6p', same & (age >= 6)), ('o_today', ~same & (age == 0)), ('o_1_5', ~same & (age >= 1) & (age <= 5)),
                      ('o_6p', ~same & (age >= 6))]:
            out[f'{nm}_{tag}'] = cnt(w & m)
        out[f's_days_{tag}'] = ndays(w & same)
        out[f'o_days_{tag}'] = ndays(w & ~same)
    out = out.reset_index()
    if save:
        out.to_pickle(os.path.join(cache, f'field2_{mode}.pkl'))
    return out


def load(cache=None, mode='s25'):
    return pd.read_pickle(os.path.join(cache or lib.CACHE, f'field2_{mode}.pkl'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='s25')
    ap.add_argument('--cache', default=None)
    a = ap.parse_args()
    o = build(a.cache, a.mode)
    print(o.shape)
    print(o[[c for c in o.columns if c.endswith('_a')]].describe().T[['mean', 'max']].to_string())
