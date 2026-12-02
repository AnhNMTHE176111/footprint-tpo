"""Dấu so với nền công bằng, theo khung x luật (chuẩn / v2) x phần (train / holdout / tất cả) x bối cảnh x nhãn.
Nền = phía nến KHÔNG có dấu, râu >= 1 tick, cùng phần dữ liệu, cân theo: bối cảnh x dstop x râu.
  nen_min : khoá mịn (dstop 25 ngăn x râu 8 ngăn)        nen_tho : khoá thô (dstop 8 x râu 4 ngăn phân vị) — khung lớn ít mẫu
  nen_mh  : mô hình cây học trên các phía nến không dấu (dstop, râu, biên độ, thân, bối cảnh) rồi dự báo cho dấu
KTC 95%: bootstrap lấy lại NGÀY (1000 lần; nen_mh chỉ lấy lại phần dấu, mô hình giữ nguyên).
Chạy: python t2_main.py [N15 N30 hậu_tố]  — mặc định nền như indicator (8, 5); vd `python t2_main.py 20 20 N20` để đo độ nhạy nền."""
import sys, numpy as np, pandas as pd, tf_lib as L
from sklearn.ensemble import HistGradientBoostingClassifier as G
NOV = {15: int(sys.argv[1]), 30: int(sys.argv[2])} if len(sys.argv) > 3 else {}
SFX = '_' + sys.argv[3] if len(sys.argv) > 3 else ''
TFS = L.TFS if not NOV else (15, 30)
MAINLAB = ('R_X2K20', 'giu20', 'ABC', 'Rt_X2T600', 'RR2')

from t2_main_labels import labels

def model_base(d, y, m, b):
    """Dự báo P(y) cho các dấu m từ mô hình học trên nền b (hình dạng + bối cảnh)."""
    X = np.c_[d[L.GEO].values.astype(float), d.end.values, d.wave.values]
    g = G(max_iter=120, learning_rate=0.06, max_leaf_nodes=8, min_samples_leaf=max(20, int(b.sum() // 80)), random_state=0); g.fit(X[b], y[b]); return g.predict_proba(X[m])[:, 1]

rows = []
for mins in TFS:
    d = L.get(mins, NOV.get(mins)); labs = labels(d, mins); day = d.day.values; wt = d.wtick.values >= 1
    for rule, mk in (('chuan', d.strict.values & d.has.values), ('v2', d.shown.values & d.has.values)):
        kf = L.keys(d, mk, True); kc = L.keys(d, mk, False)
        for part, pm in (('train', ~d.hold.values), ('holdout', d.hold.values), ('tat ca', np.ones(len(d), bool))):
            for nm, y, v, grp in labs:
                m0 = mk & v & pm; b0 = ~mk & v & pm & wt
                if m0.sum() < 30: continue
                yf = y.astype(float); p = np.full(len(d), np.nan)
                if nm in MAINLAB: p[m0] = model_base(d, y, m0, b0)
                for cn, cv in (('moi boi canh', None), ('khong boi canh', 0), ('cuoi da', 1), ('ung ho da', 2)):
                    if cv is not None and (nm not in MAINLAB and nm not in ('giu5', 'RR4', 'DX2', 'Rt_X2T100')): continue
                    m = m0 if cv is None else m0 & (d.ctx.values == cv); b = b0 if cv is None else b0 & (d.ctx.values == cv)
                    if m.sum() < 20: continue
                    c1 = L.compare(yf[:, None], m, b, kf, day, B=1000); c2 = L.compare(yf[:, None], m, b, kc, day, B=1000)
                    r = dict(phut=mins, N_nen=NOV.get(mins) or L.nbase(mins), luat=rule, phan=part, boi_canh=cn, nhan=nm, nhom=grp, n=int(m.sum()), n_nen=int(b.sum()), so_ngay=int(len(np.unique(day[m]))),
                             dau=round(yf[m].mean() * 100, 1), moi_phia_nen=round(yf[v & pm & d.has.values].mean() * 100, 1))
                    for tag, c in (('min', c1), ('tho', c2)):
                        r[f'nen_{tag}'] = round(c['nen'][0] * 100, 1); r[f'lech_{tag}'] = round(c['diff'][0] * 100, 1); r[f'lo_{tag}'] = round(c['lo'][0] * 100, 1); r[f'hi_{tag}'] = round(c['hi'][0] * 100, 1); r[f'co_nen_{tag}'] = round(float(c['cover']), 3)
                    if nm in MAINLAB:
                        res = yf[m] - p[m]; ud, di = np.unique(day[m], return_inverse=True); S = np.bincount(di, res); C = np.bincount(di)
                        w = np.random.default_rng(0).multinomial(len(ud), np.ones(len(ud)) / len(ud), size=1000); bs = (w @ S) / np.maximum(1, w @ C)
                        r['nen_mh'] = round(p[m].mean() * 100, 1); r['lech_mh'] = round(res.mean() * 100, 1); r['lo_mh'] = round(np.percentile(bs, 2.5) * 100, 1); r['hi_mh'] = round(np.percentile(bs, 97.5) * 100, 1)
                    r['dstop_tv'] = round(float(np.median(d.dstop.values[m])), 3); r['dstop_tick_tv'] = float(np.median((d.L.values - d.c.values)[m]))
                    rows.append(r)
                    if cv is None and nm in MAINLAB: print(mins, rule, part, nm, r['n'], 'dau', r['dau'], '| min', r['nen_min'], r['lech_min'], (r['lo_min'], r['hi_min']), r['co_nen_min'], '| tho', r['nen_tho'], r['lech_tho'], (r['lo_tho'], r['hi_tho']), r['co_nen_tho'], '| mh', r.get('lech_mh'), (r.get('lo_mh'), r.get('hi_mh')), flush=True)
R = pd.DataFrame(rows); R.to_csv(f'out_t2_main{SFX}.csv', index=False); print('so phep so sanh (dong):', len(R))
