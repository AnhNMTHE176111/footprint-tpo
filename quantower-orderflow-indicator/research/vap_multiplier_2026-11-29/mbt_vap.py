import sys, numpy as np, pandas as pd
sys.path.insert(0,'.')
import vapsim
vapsim.FILES['MBT']=('fp_MBTZ26_XCME_Time_20261108-20261208_29d22h',5,'2026-11-27')
for mins,(a,b) in [(1,(8,16)),(5,(20,35)),(15,(20,35))]:
    B=vapsim.bars('MBT',mins)
    s=vapsim.Sim(B.high.values,B.low.values)
    m=s.run(a,b,m0=1,t=B.t.values,gap_min=mins+30)
    m=m[50:]; 
    vc=pd.Series(m).value_counts(normalize=True).sort_index()
    flips=(np.diff(m)!=0).sum()
    days=B.t.dt.date.nunique()
    rng=(B.high-B.low).values[50:]
    print(f'M{mins}: nen {len(m)}, doi m {flips} lan (~{flips/days:.1f}/ngay), bien do TB {rng.mean():.1f} tick, trung vi {np.median(rng):.0f}')
    print('  ty le m:', ', '.join(f'{k}:{v:.0%}' for k,v in vc.items() if v>=0.01))
    # by day
    B2=B.iloc[50:].assign(m=m)
    print('  m trung vi theo ngay:', B2.groupby(B2.t.dt.date).m.median().astype(int).to_dict())
    # rows/bar for candidate fixed m
    for fm in (1,2,3,4,5,6,8,10):
        lv=vapsim.ceil_div(B.high.values,fm)-vapsim.ceil_div(B.low.values,fm)+1
        print(f'   fixed {fm}: hang/nen TB {lv[50:].mean():.1f}, trung vi {np.median(lv[50:]):.0f}')
