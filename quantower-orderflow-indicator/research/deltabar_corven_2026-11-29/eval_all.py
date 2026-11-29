"""Chấm luật hiện tại + luật đề xuất + các biến thể trên 2 bộ đáp án NẾN DELTA của CORVEN:
  KHE_GC    = gt_candle.csv  (GC M1, nến lộ / không lộ đoạn tô trong khe giá mở - giá đóng nến trước)
  TIEUDE_*  = gt_header.csv  (giá trị subgraph Delta Candle của nến cuối mỗi khung hình; có cả NQ)
Ghi out_variants.csv, out_compare.csv."""
import sys, numpy as np, pandas as pd
from feats import load
from rules import cur_rule, ref_rule
sys.stdout.reconfigure(encoding='utf-8')
B = {s: load(s) for s in ('NQ', 'GC')}
C = pd.read_csv('gt_candle.csv', parse_dates=['t_utc']); C['sample'] = 'KHE_GC'; C['sgn'] = np.where(C.y == 0, 0, np.where(C.label == 'green', 1, -1))
H = pd.read_csv('gt_header.csv', parse_dates=['t_utc']); H['sample'] = 'TIEUDE_' + H.sym; H['sgn'] = np.where(H.green == 1, 1, np.where(H.red == 1, -1, 0))
GT = pd.concat([C[['sample', 'sym', 't_utc', 'sgn']], H[['sample', 'sym', 't_utc', 'sgn', 'green', 'red']]], ignore_index=True)
SAMPLES = ('KHE_GC', 'TIEUDE_GC', 'TIEUDE_NQ')


def sided(b, big):
    return np.where(big & (b.delta > 0) & (b.close > b.open), 1, np.where(big & (b.delta < 0) & (b.close < b.open), -1, 0))


def run(name, fn):
    P = {s: pd.Series(np.asarray(fn(B[s])), index=B[s].t.values) for s in B}
    pred = np.array([P[s].get(t, 0) for s, t in zip(GT.sym, GT.t_utc)])
    # khung tiêu đề bị cắt mất ô Red: nến dự đoán đỏ ở đó không chấm được -> coi như không tô
    cut = (GT['red'].isna() & GT['sample'].str.startswith('TIEUDE')).values & (pred == -1); pred = np.where(cut, 0, pred)
    # đáp án KHE chỉ nhìn được màu cùng chiều nến (xanh trên nến tăng, đỏ trên nến giảm)
    row = dict(luat=name); T = [0, 0, 0]
    for smp in SAMPLES:
        m = (GT['sample'] == smp).values; g = GT.sgn.values[m]; p = pred[m]
        tp = int(((p != 0) & (p == g)).sum()); fp = int(((p != 0) & (p != g)).sum()); fn_ = int(((g != 0) & (p != g)).sum())
        row[smp] = '%d/%d/%d' % (tp, fp, fn_); T = [T[0] + tp, T[1] + fp, T[2] + fn_]
    row['tong'] = '%d/%d/%d' % tuple(T); row['F1'] = round(2 * T[0] / (2 * T[0] + T[1] + T[2]), 2) if T[0] else 0.0
    return row, pred


V = [('Hiện tại (ModZ>=3, delta%>=30%, nền 100)', lambda b: cur_rule(b)),
     ('Hiện tại nhưng ModZ>=2 (README cũ)', lambda b: cur_rule(b, sig_z=2.0)),
     ('Hiện tại bỏ điều kiện delta%', lambda b: cur_rule(b, dp_floor=0)),
     ('ĐỀ XUẤT: N=15, K=2,0, cùng chiều nến', lambda b: ref_rule(b)),
     ('N=15, K=2,05', lambda b: ref_rule(b, k=2.05)),
     ('N=15, K=1,8', lambda b: ref_rule(b, k=1.8)),
     ('N=15, K=2,2', lambda b: ref_rule(b, k=2.2)),
     ('N=15, K=2,5', lambda b: ref_rule(b, k=2.5)),
     ('N=15, K=2,0, KHÔNG cần cùng chiều nến', lambda b: ref_rule(b, same_dir=False)),
     ('N=10, K=2,0', lambda b: ref_rule(b, n=10)),
     ('N=12, K=2,0', lambda b: ref_rule(b, n=12)),
     ('N=14, K=2,0', lambda b: ref_rule(b, n=14)),
     ('N=16, K=2,0', lambda b: ref_rule(b, n=16)),
     ('N=20, K=2,0', lambda b: ref_rule(b, n=20)),
     ('N=30, K=2,0', lambda b: ref_rule(b, n=30)),
     ('N=50, K=2,0', lambda b: ref_rule(b, n=50)),
     ('N=100, K=2,0', lambda b: ref_rule(b, n=100)),
     ('|delta| >= 30 cố định, cùng chiều', lambda b: sided(b, b.ad >= 30)),
     ('|delta|/vol >= 0,30, cùng chiều', lambda b: sided(b, b.dp.abs() >= 0.30)),
     ('|delta| >= 0,45 x TB volume 15, cùng chiều', lambda b: sided(b, b.ad >= 0.45 * b.mv15)),
     ('|delta| >= 1,4 x độ lệch chuẩn 15, cùng chiều', lambda b: sided(b, b.ad >= 1.4 * b.sd15)),
     ('|delta| >= 3,4 x trung vị 15, cùng chiều', lambda b: sided(b, b.ad >= 3.4 * b.med15)),
     ('|delta| >= max|delta| 15 nến trước, cùng chiều', lambda b: sided(b, b.ad >= b.max15)),
     ('|delta| >= phân vị 90 của 20 nến, cùng chiều', lambda b: sided(b, b.ad >= b.p90_20))]

if __name__ == '__main__':
    print('Đáp án (số nến, số nến tô):', {s: (int((GT['sample'] == s).sum()), int(((GT['sample'] == s) & (GT.sgn != 0)).sum())) for s in SAMPLES})
    rows = []; keep = {}
    for name, fn in V:
        r, p = run(name, fn); rows.append(r); keep[name] = p
    R = pd.DataFrame(rows); R.to_csv('out_variants.csv', index=False); pd.set_option('display.width', 250)
    print('(mỗi ô: trùng/thừa/sót)'); print(R.to_string(index=False))
    O = GT.copy(); O['hien_tai'] = keep[V[0][0]]; O['de_xuat'] = keep[V[3][0]]
    for s in B:
        _, ratio = ref_rule(B[s], detail=True); m = pd.Series(ratio, index=B[s].t.values); d = B[s].set_index('t')
        i = (O.sym == s).values
        O.loc[i, 'ratio15'] = [round(float(m.get(t, np.nan)), 2) for t in O.t_utc[i]]
        for c in ('delta', 'volume', 'open', 'close'): O.loc[i, c] = [d[c].get(t, np.nan) for t in O.t_utc[i]]
    O = O.drop(columns=['green', 'red']); O.to_csv('out_compare.csv', index=False)
    print('\nNến luật đề xuất chấm khác đáp án:'); print(O[O.de_xuat != O.sgn].to_string(index=False))
    print('\nNến luật hiện tại chấm khác đáp án:', int((O.hien_tai != O.sgn).sum()))
