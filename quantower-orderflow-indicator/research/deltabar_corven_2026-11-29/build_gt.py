"""Gộp panel_bars.csv thành đáp án theo nến: gt_panel.csv (sym, t_utc, y: 1 = cột delta tô xanh/đỏ, 0 = xám; sgn; n_vis; agree).
Bỏ cột không đọc được màu ('?') và nến mà các khung hình không thống nhất."""
import pandas as pd, numpy as np
R = pd.read_csv('panel_bars.csv', parse_dates=['t_utc']); R = R[R.color != '?']
rows = []; bad = 0; multi = 0
for (sym, t), g in R.groupby(['sym', 't_utc']):
    cs = set(g.color)
    if len(g) > 1: multi += 1
    if len(cs) > 1: bad += 1; continue
    c = cs.pop(); rows.append(dict(sym=sym, t_utc=t, color=c, y=int(c != 'X'), n_vis=len(g), delta=g.delta.iloc[0], vol=g.vol.iloc[0]))
G = pd.DataFrame(rows); G.to_csv('gt_panel.csv', index=False)
if __name__ == '__main__':
    print('nen co >=2 khung:', multi, '| khong thong nhat (bo):', bad)
    print(pd.crosstab(G.sym, G.color))
    G['ad'] = G.delta.abs(); G['dp'] = (G.delta / G.vol).abs()
    wrong = G[(G.color == 'G') & (G.delta <= 0) | (G.color == 'R') & (G.delta >= 0)]
    print('mau nguoc dau delta:', len(wrong)); print(wrong.to_string())
    for sym in ('NQ', 'GC'):
        D = G[G.sym == sym]
        print(sym, 'to mau |delta| phan vi 0/5/25/50:', np.percentile(D.ad[D.y == 1], [0, 5, 25, 50]), '| xam |delta| 50/75/95/100:', np.percentile(D.ad[D.y == 0], [50, 75, 95, 100]))
