"""Bộ nhãn dùng chung (t2_main, t5_checks)."""
import numpy as np, tf_lib as L

def labels(d, mins):
    """list (tên, Y, hợp lệ, nhóm). Nhóm a = theo số nến của khung; b = theo thời gian thực (đường giá M1); rr = theo khoảng dừng."""
    v20 = L.V_bars(d, 20); v60 = L.V_bars(d, 60); out = []
    R = L.R_bars(d, 2, 20); H = L.H_bars(d, 20); lab = L.abcd(d, R, H)
    out += [('R_X2K20', R, v20, 'a'), ('giu5', L.H_bars(d, 5), v20, 'a'), ('giu20', H, v20, 'a'), ('A', lab == 'A', v20, 'a'), ('B', lab == 'B', v20, 'a'), ('C', lab == 'C', v20, 'a'), ('ABC', lab != 'D', v20, 'a')]
    for X, K in ((1, 20), (3, 20), (2, 10)): out.append((f'R_X{X}K{K}', L.R_bars(d, X, K), v20, 'a'))
    out += [('R_X2K60', L.R_bars(d, 2, 60), v60, 'a'), ('giu60', L.H_bars(d, 60), v60, 'a')]
    un = ((d.t_tg2 > 20) & (d.t_up2 > 20) | (d.t_tg2 == d.t_up2)).values
    out.append(('DX2', ((d.t_tg2 < d.t_up2) & (d.t_tg2 <= 20)).values, v20 & ~un, 'a'))                 # đối xứng: đi ngược 2 atr trước khi đi tiếp 2 atr (nền 50%)
    T0 = 20 * mins
    out.append(('Rt_X2T20nen', L.R_time(d, 2, T0), L.V_time(d, T0), 'b'))                              # như R_X2K20 nhưng chấm trên đường giá M1
    for T in (100, 600):
        vt = L.V_time(d, T); out += [(f'Rt_X2T{T}', L.R_time(d, 2, T), vt, 'b'), (f'giu_T{T}', L.H_time(d, T), vt, 'b')]
    vt = L.V_time(d, 600); out += [('Rt_X1T600', L.R_time(d, 1, 600), vt, 'b'), ('Rt_X3T600', L.R_time(d, 3, 600), vt, 'b')]
    for r in (1, 2, 4): out.append((f'RR{r}', L.RR(d, r, 600), vt, 'rr'))
    out.append(('RR_chua_xong', ((d.rr2 > 600) & (d.ts1 > 600)).values, vt, 'rr'))
    return out

