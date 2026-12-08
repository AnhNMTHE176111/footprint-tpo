import sys, numpy as np, pandas as pd
sys.path.insert(0,'.')
import vapsim
vapsim.FILES['MBT']=('fp_MBTZ26_XCME_Time_20261108-20261208_29d22h',5,'2026-11-27')
for mins,(a,b) in [(1,(8,16)),(5,(20,35))]:
    B=vapsim.bars('MBT',mins)
    for fm in (1,2,3):
        lv=vapsim.ceil_div(B.high.values,fm)-vapsim.ceil_div(B.low.values,fm)+1
        r=pd.Series(lv).rolling(50).mean().values[50:]
        print(f'M{mins} fixed {fm}: TB 50 nen nam trong band {a}-{b}: {((r>=a)&(r<=b)).mean():.0%}, duoi {(r<a).mean():.0%}, tren {(r>b).mean():.0%}')
