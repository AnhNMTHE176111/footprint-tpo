# -*- coding: utf-8 -*-
"""Bối cảnh bản 7 (2026-12-30): ZONE ĐỨNG TRƯỚC, và tại zone chỉ vào lệnh ĐẢO CHIỀU — mục 2 của SPEC-BAN7.md. Chỉ NQ. Không chấm lệnh.
Nguồn: nhận xét của người học trên các lệnh 496, 497, 556 – 558, 563 – 567, 573 – 576, 588, 600, 611, 1027 (nhan-xet-lenh-v6-vong4.csv).

    X = bc7.context7(D, P, S, N=N)           # mọi cột của bc.context (bản 6; cột nhom cũ đổi tên thành nhom6) + cột zv_* + nhom của bản 7
    den, act, rt = bc7.ghe(h, l, c, seg, a, b, lo, hi, X)       # lõi: trạng thái "ghé zone" của một zone theo từng nến a .. b

GHÉ ZONE (lời viết cho một zone [lo, hi], cao H = hi − lo, X = KX · H, KX = 1):
  · Nến RA XA: giá đóng cửa cao hơn hi + X (ra xa phía trên) hoặc thấp hơn lo − X (ra xa phía dưới). Chưa ra xa thì coi như giá còn quanh zone:
    thò râu hay đóng cửa lệch khỏi zone dưới một lần chiều cao zone không đổi được gì (lệnh 573: giá xuống dưới zone 37 điểm "vẫn được tính là
    ở zone").
  · PHÍA GIÁ TỚI (den) tại nến j = phía của nến ra xa gần nhất tính tới j: +1 từ trên, −1 từ dưới, 0 chưa biết.
  · ĐANG GHÉ (act): sau nến ra xa gần nhất đã có nến chạm zone (high ≥ lo và low ≤ hi), và nến j không phải nến ra xa.
  · PHÁ RỒI RETEST (rt): lần ghé này là lần quay lại ĐẦU TIÊN sau khi zone bị phá — lần ghé liền trước tới từ phía bên kia rồi giá ra xa qua
    phía này (hoặc giá nhảy qua cả zone không chạm). Ngược lại là giá quay lại test zone từ cùng phía như lần trước.
  Mọi giá trị tại nến j chỉ dùng nến ≤ j. Mỗi zone chạy một lần từ LB nến trước lúc zone được biết (i_known) tới lúc hết hạn; đổi đoạn dữ liệu
  (D.seg) thì trạng thái về 0.

TÍN HIỆU TẠI ZONE (cụm nến i_k0 .. i_sig, phía s): zone còn hạn tại i_sig, đang ghé tại i_sig, và cụm chạm zone HOẶC cả cụm nằm quá zone về
  phía bên kia phía giá tới (giá đã xuyên qua zone nhưng chưa ra xa). Nhiều zone đạt: zone gần giá đóng nhất → mép gần nhất → zone hẹp hơn.
  zv_vt = vị trí giá đóng nến xác nhận: 'trong' zone · 'qua' = đã xuyên qua zone (bên kia phía giá tới) · 'truoc' = còn ở phía giá tới.
  zv_dc (đảo chiều) = lệnh ngược hướng giá đã đi tới: giá tới từ trên → buy, từ dưới → sell. Lần quay lại sau khi phá cũng là lệnh này.
  BỐI CẢNH 'zone'      = tại zone + đảo chiều; riêng khi giá đóng còn ở phía giá tới thì zone không được xa hơn stop-loss (zv_dist ≤ s0, như z_gan).
  BỐI CẢNH 'zone_tiep' = tại zone + lệnh cùng hướng giá đã đi tới (đi tiếp qua zone) → KHÔNG VÀO, kể cả khi thuận cấu trúc hay phá range.
  Thứ tự của cột nhom: 'zone' → 'zone_tiep' → 'range' → 'pha_range' → 'thuan_ct' → 'khac'. Được vào: VAO7.

CHỌN KX: không theo tỉ lệ thắng. Người học đã chấm hướng tại zone 29 lần (22 lệnh bản 6 + 7 lệnh bỏ lỡ tại zone). KX từ 0,9 tới 1,5 tái hiện 28;
0,75 còn 24 (đợt giá xuống dưới zone 11:33 – 12:00 ngày 02/07 bị coi là đã rời zone); 0,5 còn 22; 2,0 còn 27. Lấy 1,0. Ca duy nhất không tái hiện ở
mọi KX: lệnh 561 (buy 07:59 đi tiếp qua zone, người học chấm "vào chính xác"). Bảng: out/ban7_do.txt mục 6a.
"""
import numpy as np
import pandas as pd
from numba import njit

import bc

KX = 1.0                      # giá đóng cửa xa mép zone hơn KX lần chiều cao zone = đã ra xa
LB = 2880                     # số nến M1 chạy trước lúc zone được biết để có phía giá tới (2 ngày)
NHOM7 = ('zone', 'zone_tiep', 'range', 'pha_range', 'thuan_ct', 'khac')
VAO7 = ('zone', 'pha_range', 'thuan_ct')
TEN7 = dict(zone='Tại zone', zone_tiep='Tại zone nhưng đi tiếp', range='Đang trong range', pha_range='Phá range rồi retest',
            thuan_ct='Thuận cấu trúc', khac='Không có bối cảnh')
VT = np.array(['', 'trong', 'qua', 'truoc'], object)


@njit(cache=True)
def ghe(h, l, c, seg, a, b, lo, hi, X):
    """Trạng thái ghé zone [lo, hi] tại các nến a .. b (xem đầu file) -> den (±1, 0), act, rt: ba mảng dài b − a + 1."""
    n = b - a + 1
    den, act, rt = np.zeros(n, np.int64), np.zeros(n, np.bool_), np.zeros(n, np.bool_)
    d, A, R, last = 0, False, False, 0
    for i in range(a, b + 1):
        if i > a and seg[i] != seg[i - 1]:
            d, A, R, last = 0, False, False, 0
        out = 1 if c[i] > hi + X else (-1 if c[i] < lo - X else 0)
        if out != 0:
            if A or out != d:                             # một lần ghé vừa kết thúc, hoặc giá nhảy qua zone không chạm
                last = d
            d, A, R = out, False, False
        elif d != 0 and not A and h[i] >= lo and l[i] <= hi:
            A, R = True, last == -d
        den[i - a], act[i - a], rt[i - a] = d, A, R
    return den, act, rt


@njit(cache=True)
def _pick(h, l, c, zlo, zhi, zk, ze, za, zp, den, act, rt, side, k0, sig):
    """Chọn zone cho từng tín hiệu. za[z] = nến đầu của mảng trạng thái của zone z, zp[z] = vị trí của nó trong den / act / rt (các zone nối nhau).
    -> pick (−1 không có), den, rt, vt (1 trong, 2 qua, 3 truoc), dist, cham."""
    n = len(side)
    pick, od, ort = np.full(n, -1, np.int64), np.zeros(n, np.int64), np.zeros(n, np.bool_)
    ovt, dist, cham = np.zeros(n, np.int64), np.full(n, np.nan), np.zeros(n, np.bool_)
    for x in range(n):
        i = sig[x]
        lo = l[k0[x]:i + 1].min(); hi = h[k0[x]:i + 1].max(); p = c[i]
        b0 = b1 = b2 = np.inf
        for z in range(len(zlo)):
            if not (zk[z] <= i <= ze[z]):
                continue
            q = zp[z] + i - za[z]
            d = den[q]
            if not act[q] or d == 0:
                continue
            ch = lo <= zhi[z] and hi >= zlo[z]
            if not (ch or (hi < zlo[z] if d > 0 else lo > zhi[z])):
                continue
            dd = max(0.0, max(zlo[z] - p, p - zhi[z]))
            e = min(abs(p - zlo[z]), abs(p - zhi[z])); w = zhi[z] - zlo[z]
            if dd < b0 or (dd == b0 and (e < b1 or (e == b1 and w < b2))):
                b0, b1, b2 = dd, e, w
                pick[x], od[x], ort[x], dist[x], cham[x] = z, d, rt[q], dd, ch
                ovt[x] = 1 if dd == 0 else (2 if (p < zlo[z]) == (d > 0) else 3)
    return pick, od, ort, ovt, dist, cham


def trang_thai(Z, P, seg, kx=KX, lb=LB):
    """Chạy ghe() cho mọi zone của bảng Z. -> (za, zp, den, act, rt): nến đầu và vị trí của từng zone trong ba mảng nối."""
    h, l, c = (np.asarray(P[k], float) for k in ('h', 'l', 'c'))
    seg, n = np.asarray(seg, np.int64), len(c)
    za = np.maximum(Z.i_known.to_numpy(np.int64) - int(lb), 0)
    zb = np.minimum(Z.i_exp.to_numpy(np.int64), n - 1)
    lo, hi = Z.lo.to_numpy(float), Z.hi.to_numpy(float)
    parts, zp, pos = [], np.zeros(len(Z), np.int64), 0
    for z in range(len(Z)):
        zp[z] = pos
        if zb[z] < za[z]:
            continue
        parts.append(ghe(h, l, c, seg, za[z], zb[z], lo[z], hi[z], kx * (hi[z] - lo[z])))
        pos += zb[z] - za[z] + 1
    cat = lambda k, t: np.concatenate([p[k] for p in parts]) if parts else np.zeros(0, t)
    return za, zp, cat(0, np.int64), cat(1, np.bool_), cat(2, np.bool_)


def zone7(Z, P, S, seg, kx=KX, lb=LB):
    """Zone của từng tín hiệu theo luật ghé zone. Z = vung.zones() (cần lo, hi, i_known, i_exp, label, kind); S có side, i_k0, i_sig.
    -> DataFrame cùng index với S: zv_id (−1 không tại zone nào), zv_lo, zv_hi, zv_label, zv_kind, zv_den, zv_rt, zv_vt, zv_dist, zv_cham, zv_dc."""
    side, k0, sig = (S[k].to_numpy(np.int64) for k in ('side', 'i_k0', 'i_sig'))
    h, l, c = (np.asarray(P[k], float) for k in ('h', 'l', 'c'))
    if len(S) and (not np.isin(side, (1, -1)).all() or (k0 > sig).any() or k0.min() < 0 or sig.max() >= len(c)):
        raise ValueError('tín hiệu hỏng: side phải là ±1 và 0 ≤ i_k0 ≤ i_sig < số nến')
    za, zp, den, act, rt = trang_thai(Z, P, seg, kx, lb)
    lo, hi = Z.lo.to_numpy(float), Z.hi.to_numpy(float)
    ze = np.minimum(Z.i_exp.to_numpy(np.int64), len(c) - 1)
    pick, d, r, vt, dist, cham = _pick(h, l, c, lo, hi, Z.i_known.to_numpy(np.int64), ze, za, zp, den, act, rt, side, k0, sig)
    ok = pick >= 0
    out = pd.DataFrame(dict(zv_id=np.full(len(S), -1, np.int64), zv_lo=np.nan, zv_hi=np.nan, zv_label='', zv_kind='', zv_den=d, zv_rt=r,
                            zv_vt=VT[vt], zv_dist=dist, zv_cham=cham, zv_dc=ok & (d == side)), index=S.index)
    if ok.any():
        q = pick[ok]
        for k, v in (('zv_id', Z.index.to_numpy()), ('zv_lo', lo), ('zv_hi', hi), ('zv_label', Z.label.to_numpy(object)), ('zv_kind', Z.kind.to_numpy(object))):
            a = out[k].to_numpy(copy=True)
            a[ok] = v[q]
            out[k] = a
    return out


def context7(D, P, S, N=None, kx=KX, lb=LB, **kw):
    """Bối cảnh bản 7 của từng dòng của S (cần side, i_k0, i_sig và s0 hoặc sl). kw → bc.context. Cột thêm so với bc.context:
    zv_* (zone7), tai_zone, zv_ok (đạt bối cảnh 'zone'), nhom6 / nhom6_ten (cột nhom của bản 6), nhom / nhom_ten (bản 7), hop7 (số bối cảnh được
    vào cùng đạt: zone, phá range rồi retest, thuận cấu trúc)."""
    N = bc.Nguon(D) if N is None else N
    X = bc.context(D, P, S, N=N, **kw).rename(columns=dict(nhom='nhom6', nhom_ten='nhom6_ten'))
    j = S.i_sig.to_numpy(np.int64)
    k0 = np.minimum(S.i_k0.to_numpy(np.int64), j)
    if 's0' in S:
        s0 = S.s0.to_numpy(float)
    elif 'sl' in S:
        s0 = S.side.to_numpy() * (np.asarray(P['c'], float)[j] - S.sl.to_numpy(float))
    else:
        raise ValueError('bảng tín hiệu phải có cột s0 hoặc sl để biết zone có gần hơn stop-loss không')
    V = zone7(N.Z, P, pd.DataFrame(dict(side=S.side.to_numpy(np.int64), i_k0=k0, i_sig=j), index=S.index), D.seg, kx, lb)
    tai = V.zv_id.to_numpy() >= 0
    dc = V.zv_dc.to_numpy()
    with np.errstate(invalid='ignore'):
        ok = tai & dc & ((V.zv_vt.to_numpy() != 'truoc') | (V.zv_dist.to_numpy(float) <= s0))
    tiep = tai & ~dc
    ct = (X.pb | X.no_pb).to_numpy()
    for k in V.columns:
        X[k] = V[k].to_numpy()
    X['tai_zone'], X['zv_ok'] = tai, ok
    X['nhom'] = np.select([ok, tiep, X.in_rg.to_numpy(), X.brk_rt_sau.to_numpy(), ct], NHOM7[:-1], NHOM7[-1]).astype(object)
    X['nhom_ten'] = np.array([TEN7[k] for k in X['nhom']], object)
    X['hop7'] = ok.astype(np.int64) + X.brk_rt_sau.to_numpy().astype(np.int64) + ct.astype(np.int64)
    return X
