# -*- coding: utf-8 -*-
"""Bối cảnh bản 10 (2027-01-02) = bối cảnh bản 9 (bc9: chỉ lệnh đảo chiều tại zone) thêm hai cửa rút từ nhan-xet-lenh-v9-vong1.csv. Chỉ NQ.

    V = bc10.nhom10(D, P, S, N=N)       # các cột của bc9.nhom9 + zv_o, zv_o_tu, mo_*  + nhom của bản 10
    X = bc10.context10(D, P, S, N=N)    # thêm các cột bối cảnh cũ để ghi chữ trên trang

1. ZONE GIÁ ĐÃ Ở QUÁ LÂU (lệnh 47 – 52: "ở Vùng này giá đã sideway, ở lâu và va chạm quá nhiều ở vùng này rồi nên vùng ko còn có ý nghĩa để đánh
   quay đầu nữa"). Đếm số nến M1 chạm zone (high ≥ lo và low ≤ hi) từ lúc zone được biết, cộng dồn qua mọi lần ghé. Quá N_O = 120 nến (2 giờ) thì
   zone hết hiệu lực tới lúc hết hạn → nhom 'zone_cu'. Mốc: trong các lệnh người học chấm đúng, zone bị chạm nhiều nhất là 120 nến (lệnh 29), 111
   (lệnh 28), 108 (lệnh 45); trong các lệnh họ chê vì zone ở lâu, ít nhất là 134 nến (lệnh 47).
2. MOMENTUM MẠNH (lệnh 12: "momen tăng đang mạnh. Vậy nên cần cấu trúc đảo chiều để giảm chứ ko thể cần 1 tín hiệu nhỏ (trap) rồi mới entry"). Hai
   điều người học chỉ ra, phải đúng cả hai (viết cho lệnh sell; lệnh buy lật gương). Cực trị e = đỉnh cao nhất của cụm nến tín hiệu:
     · nhịp đi lên nhanh hơn nhịp đi xuống trước nó: từ đỉnh cũ cùng mức (nến gần nhất trước e có high ≥ đỉnh e, và ở giữa giá đã lùi ít nhất
       L_MO = 3 lần biên độ trung bình) xuống đáy thấp nhất ở giữa mất nhiều nến hơn từ đáy đó lên e;
     · nến M5 lớn liên tiếp: trong 10 nến M1 tới e (hai nến M5) giá đi ròng về phía zone từ N10 = 5 lần biên độ trung bình một nến M1 trở lên.
   Đạt cả hai → nhom 'momen', không vào. Lệnh 12: xuống 66 nến, lên 53 nến; 10 nến cuối đi 5,55 lần. Trong các lệnh chấm đúng, mức cao nhất là 4,4.
Thứ tự: 'ngoai' → 'zone_gt' (luật vùng giá trị của bản 8) → 'zone_sai' (cùng hướng giá đã đi tới) → 'zone_cu' → 'momen' → 'zone' (được vào).
Mọi giá trị tại nến j chỉ dùng nến ≤ j. Chưa kiểm định trên số liệu nào khác."""
import numpy as np
import pandas as pd
from numba import njit

import bc
import bc9

N_O = 120                     # zone bị chạm quá N_O nến M1 (cộng dồn từ lúc được biết) thì hết hiệu lực
N10, W_MO = 5.0, 10           # momentum: W_MO nến M1 trước cực trị đi ròng ≥ N10 lần biên độ trung bình
L_MO = 3.0                    # nhịp ngược trước đó phải dài ít nhất L_MO lần biên độ trung bình
LB_MO = 1440                  # chỉ tìm đỉnh / đáy cũ cùng mức trong chừng này nến M1
NHOM10 = ('zone', 'momen', 'zone_cu', 'zone_sai', 'zone_gt', 'ngoai')
VAO10 = ('zone',)
TEN10 = dict(bc9.TEN9, momen='Momentum đi tới zone đang mạnh', zone_cu='Giá đã ở zone quá lâu')
XA = np.iinfo(np.int64).max // 4


@njit(cache=True)
def _o_lau(h, l, a, b, lo, hi, n_o):
    """-> (số nến a .. b chạm [lo, hi], nến đầu tiên mà số đó VƯỢT n_o; −1 = chưa)."""
    n, at = 0, -1
    for i in range(a, b + 1):
        if h[i] >= lo and l[i] <= hi:
            n += 1
            if n == n_o + 1:
                at = i
    return n, at


@njit(cache=True)
def _mo(h, l, c, ar, seg, side, k0, sig, w, leg, lb):
    """Momentum đi tới zone của từng tín hiệu -> (nến cực trị e, số nến nhịp đi tới, số nến nhịp ngược trước đó, đi ròng w nến cuối / biên độ).
    Không tìm được đỉnh cũ cùng mức thì nhịp ngược = −1."""
    n = len(side)
    E, up, dn, net = np.zeros(n, np.int64), np.zeros(n, np.int64), np.full(n, -1, np.int64), np.zeros(n)
    for q in range(n):
        s, j = -side[q], sig[q]                           # s = hướng giá đi tới zone
        e = k0[q]
        for i in range(k0[q], j + 1):
            if (h[i] > h[e]) if s > 0 else (l[i] < l[e]):
                e = i
        top = h[e] if s > 0 else -l[e]
        day, d = (l[e] if s > 0 else -h[e]), e
        i, thay = e - 1, False
        while i >= 0 and i >= j - lb and seg[i] == seg[j]:
            x = l[i] if s > 0 else -h[i]
            if x < day:
                day, d = x, i
            if (h[i] if s > 0 else -l[i]) >= top and top - day >= leg * ar[j]:
                thay = True
                break
            i -= 1
        E[q], up[q] = e, e - d
        if thay:
            dn[q] = d - i
        k = max(e - w, 0)
        while seg[k] != seg[e]:
            k += 1
        net[q] = s * (c[e] - c[k]) / ar[j] if ar[j] > 0 else 0.0
    return E, up, dn, net


def nhom10(D, P, S, N=None, n_o=N_O, n10=N10, **kw):
    """bc9.nhom9 (kw → nhom9) + zv_o (số nến đã chạm zone tính tới nến xác nhận), zv_o_tu (nến zone hết hiệu lực vì giá ở quá lâu, −1 = chưa),
    mo_e / mo_len / mo_xuong / mo_10 (xem _mo), mo (momentum mạnh) và nhom / nhom_ten của bản 10. n_o = 0 / n10 = 0: tắt từng cửa."""
    N = bc.Nguon(D) if N is None else N
    V = bc9.nhom9(D, P, S, N, **kw)
    h, l, c, ar = (np.ascontiguousarray(P[k], float) for k in ('h', 'l', 'c', 'ar20'))
    j = S.i_sig.to_numpy(np.int64)
    k0 = np.minimum(S.i_k0.to_numpy(np.int64), j)
    zid = V.zv_id.to_numpy(np.int64)
    o, tu = np.zeros(len(S), np.int64), np.full(len(S), -1, np.int64)
    Z = N.Z
    for x in np.flatnonzero(zid >= 0):
        o[x], tu[x] = _o_lau(h, l, int(Z.i_known[zid[x]]), int(j[x]), float(Z.lo[zid[x]]), float(Z.hi[zid[x]]), int(n_o) if n_o else XA)
    E, up, dn, net = _mo(h, l, c, ar, np.asarray(D.seg, np.int64), S.side.to_numpy(np.int64), k0, j, W_MO, L_MO, LB_MO)
    mo = (dn > up) & (net >= n10) if n10 else np.zeros(len(S), bool)
    V['zv_o'], V['zv_o_tu'], V['mo_e'], V['mo_len'], V['mo_xuong'], V['mo_10'], V['mo'] = o, tu, E, up, dn, net, mo
    n9 = V.nhom.to_numpy(object)
    V['nhom'] = np.select([n9 != 'zone', tu >= 0, mo], [n9, 'zone_cu', 'momen'], 'zone').astype(object)
    V['nhom_ten'] = np.array([TEN10[k] for k in V['nhom']], object)
    return V


def context10(D, P, S, N=None, n_o=N_O, n10=N10, kw9=None, **kw):
    """Mọi cột của bc.context (kw; cột nhom của bản 6 đổi tên thành nhom6 / nhom6_ten) + các cột của nhom10 (kw9 → bc9.nhom9)."""
    N = bc.Nguon(D) if N is None else N
    X = bc.context(D, P, S, N=N, **kw).rename(columns=dict(nhom='nhom6', nhom_ten='nhom6_ten'))
    V = nhom10(D, P, S, N, n_o, n10, **(kw9 or {}))
    assert not set(V.columns) & set(X.columns)
    for k in V.columns:
        X[k] = V[k].to_numpy()
    return X
