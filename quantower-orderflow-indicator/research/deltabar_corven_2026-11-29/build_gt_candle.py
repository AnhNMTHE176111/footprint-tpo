"""Đáp án NẾN DELTA (thân tô) từ gap_samples.csv -> gt_candle.csv. Chỉ GC (NQ khe quá nhỏ, không lộ màu).
y=1: lộ đoạn xanh lá/đỏ; y=0: khe chỉ có râu. Bỏ nhãn chưa chắc ('red?', 'unknown'), bỏ nhãn 'red' chỉ dựa 1 hàng điểm ảnh (dễ lẫn bóng sell),
bỏ nến mà hai khung hình cho kết quả khác nhau."""
import pandas as pd
S = pd.read_csv('gap_samples.csv', parse_dates=['t_utc']); S = S[(S.sym == 'GC') & S.label.isin(['green', 'red', 'wick'])]
S = S[~((S.label == 'red') & (S.rows.str.count('R') < 2))]
rows = []; bad = 0
for t, g in S.groupby('t_utc'):
    if g.label.nunique() > 1: bad += 1; continue
    r = g.iloc[0]; rows.append(dict(sym='GC', t_utc=t, dir=r['dir'], y=int(r.label != 'wick'), label=r.label, n_vis=len(g), gap_ticks=r.gap_ticks, delta=r.delta, vol=r.vol))
G = pd.DataFrame(rows); G.to_csv('gt_candle.csv', index=False)
if __name__ == '__main__':
    print('khong thong nhat:', bad); print(pd.crosstab(G['dir'], G.label))
