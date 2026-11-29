"""Mật độ nến delta trên dữ liệu 90 ngày (NQ từ 14/09, GC từ 11/08): luật hiện tại và luật đề xuất, M1 và M5.
Ngày = ngày giao dịch CME (đổi ngày lúc 22:00 UTC). Ghi out_density.csv."""
import sys, numpy as np, pandas as pd
from feats import load
from rules import cur_rule, ref_rule
sys.stdout.reconfigure(encoding='utf-8')
rows = []
for sym in ('NQ', 'GC'):
    for mins in (1, 5):
        b = load(sym, mins); day = (b.t + pd.Timedelta(hours=2)).dt.date
        nd = day.nunique()
        for name, p in (('hiện tại', cur_rule(b)), ('đề xuất N=15 K=2,0', ref_rule(b)), ('đề xuất K=2,05', ref_rule(b, k=2.05)), ('đề xuất, không cần cùng chiều', ref_rule(b, same_dir=False))):
            per = pd.Series(p != 0).groupby(day.values).sum()
            rows.append(dict(ma=sym, khung='M%d' % mins, luat=name, so_nen=len(b), so_ngay=nd, nen_to=int((p != 0).sum()), xanh=int((p == 1).sum()), do=int((p == -1).sum()),
                             ty_le='%.1f%%' % (100 * (p != 0).mean()), moi_ngay_TB=round(per.mean(), 1), moi_ngay_trung_vi=float(per.median()), p10=float(per.quantile(.1)), p90=float(per.quantile(.9))))
R = pd.DataFrame(rows); R.to_csv('out_density.csv', index=False); pd.set_option('display.width', 250); print(R.to_string(index=False))
