# -*- coding: utf-8 -*-
"""Bối cảnh bản 9 (2027-01-02): CHỈ XÉT LỆNH TẠI ZONE, và tại zone chỉ vào lệnh ĐẢO CHIỀU — mục 1 và 2 của SPEC-BAN9.md. Chỉ NQ. Không chấm lệnh.
Nguồn: ảnh lệnh 699 của trang bản 8 (sell ngay tại zone hỗ trợ, liền sau lệnh buy 698 đã được chấm đúng) kèm lời dặn ngày 02/01/2027 "tại sao ở
zone mà vẫn có những entry ngược hướng thế này… Tắt hết các lệnh ko ở zone", và toàn bộ nhận xét về hướng tại zone ở hai file
nhan-xet-lenh-v6-vong4.csv, nhan-xet-lenh-v7-vong1.csv ("đến zone thì cứ canh lệnh để đánh đảo chiều thôi").

    X = bc9.context9(D, P, S, N=N)           # mọi cột của bc.context (cột nhom của bản 6 đổi tên thành nhom6) + zv_* + nhom của bản 9
    V = bc9.nhom9(D, P, S, N=N)              # chỉ các cột zv_* + nhom (nhanh, dùng khi đo lưới tham số)
    den, act, rt = bc9.ghe9(h, l, c, seg, a, b, lo, hi, X, nlt)     # lõi: trạng thái ghé zone, nến ra xa phải đủ nlt nến liên tiếp

BẢN 8 SAI Ở ĐÂU. Lời dặn "đừng phân tách lệnh tại zone thành tại zone quay đầu và zone đi tiếp nữa, gom chung lại" bị hiểu thành "lệnh đi tiếp qua
zone cũng là lệnh được vào". Người học chỉ muốn gộp MỤC trên trang; luật hướng vẫn như cũ: giá tới zone từ trên thì chỉ canh buy, từ dưới thì chỉ
canh sell. Bản 9 trả luật đó về, và sửa cách tính "giá tới từ phía nào" (dưới đây).

GHÉ ZONE (zone [lo, hi], cao H = hi − lo, X = KX · H, KX = 1) — như bc7, chỉ khác định nghĩa nến ra xa:
  · Nến RA XA: nến thứ N_XA = 3 trở đi của một dãy nến LIÊN TIẾP cùng đóng cửa cao hơn hi + X (ra xa phía trên) hoặc cùng thấp hơn lo − X (ra xa
    phía dưới). Một, hai nến đóng lệch xa rồi giá quay lại ngay thì chưa phải ra xa: giá "vẫn đang loanh quanh zone" (lệnh 743 của trang bản 7:
    hai nến 21:45 và 21:58 ngày 01/07 mỗi nến đóng dưới zone hơn một lần chiều cao rồi giá bật lên ngay; bản 7 và 8 coi đó là giá đã xuống hẳn
    dưới zone nên lệnh sell 22:06 thành "đảo chiều" và lệnh buy sau nến trap 22:09 thành "đi tiếp" — ngược với nhận xét của người học).
  · PHÍA GIÁ TỚI (den), ĐANG GHÉ (act), PHÁ RỒI RETEST (rt): y như bc7.ghe, tính trên các nến ra xa theo định nghĩa mới. Nến đóng lệch xa mà chưa
    đủ N_XA nến liên tiếp được coi như nến thường (râu còn chạm zone thì vẫn là nến chạm).
  Đổi đoạn dữ liệu (D.seg) thì trạng thái và dãy đang đếm về 0. nlt = 1 cho lại đúng bc7.ghe. Mọi giá trị tại nến j chỉ dùng nến ≤ j.

TÍN HIỆU TẠI ZONE: cách chọn zone cho tín hiệu (bc7._pick) và các cột zv_id, zv_lo, zv_hi, zv_label, zv_kind, zv_den, zv_rt, zv_vt, zv_dist, zv_cham,
  zv_dc giữ nguyên nghĩa của bc7.zone7. zv_dc = lệnh ĐẢO CHIỀU = ngược hướng giá đã đi tới: giá tới từ trên → buy, từ dưới → sell.
ZONE ĐÃ THÀNH VÙNG GIÁ TRỊ: luật tạm của bc8 (giá đóng cửa đã đổi bên qua zone ≥ 4 lần VÀ đã có một range đẹp M1 được xác nhận đè lên zone), không đổi.

CỘT nhom (theo thứ tự xét):
  'ngoai'     không tại zone nào                          → ĐÃ TẮT: không vào, không hiện trên trang, không báo cáo
  'zone_gt'   tại zone nhưng zone đã thành vùng giá trị   → không vào (cả hai hướng)
  'zone'      tại zone còn hiệu lực + lệnh đảo chiều       → ĐƯỢC VÀO (VAO9) — mục duy nhất của trang
  'zone_sai'  tại zone còn hiệu lực + lệnh cùng hướng giá đã đi tới → không vào (lệnh 699 của trang bản 8 thuộc loại này)

CHỌN N_XA: không theo tỉ lệ thắng. Người học đã chấm hướng tại zone 37 lần (r29_ban9.HUONG). KX = 1 với N_XA từ 2 tới 10 đều tái hiện 36 / 37 (ca
duy nhất không tái hiện ở mọi cách: lệnh buy 07:59 ngày 02/07, người học ghi "vào lệnh chính xác" nhưng là lệnh đi tiếp qua zone). N_XA = 1 (bản 7,
8) sai 3 ca. Lấy 3 — giữa khoảng đạt. Chỉ nới khoảng cách (KX = 1,25 với một nến) cũng đạt 36 / 37 nhưng lọt qua ca 743 chỉ nhờ 2,75 điểm. Bảng:
out/ban9_do.txt mục 3. Đây là luật viết lại từ nhận xét, CHƯA được kiểm định trên số liệu nào khác."""
import numpy as np
import pandas as pd
from numba import njit

import bc
import bc7
import bc8

N_XA = 3                      # số nến liên tiếp phải cùng đóng cửa xa zone hơn KX lần chiều cao zone thì mới tính là giá đã ra xa
NHOM9 = ('zone', 'zone_sai', 'zone_gt', 'ngoai')
VAO9 = ('zone',)
TEN9 = dict(zone='Tại zone', zone_sai='Tại zone nhưng lệnh cùng hướng giá đã đi tới', zone_gt='Zone đã thành vùng giá trị', ngoai='Không ở zone')
COT_ZONE = ('zv_id', 'zv_lo', 'zv_hi', 'zv_label', 'zv_kind', 'zv_den', 'zv_rt', 'zv_vt', 'zv_dist', 'zv_cham', 'zv_dc', 'zv_qua', 'zv_gt', 'zv_gt_tu', 'zv_gt_rid',
            'nhom', 'nhom_ten')


@njit(cache=True)
def ghe9(h, l, c, seg, a, b, lo, hi, X, nlt):
    """Trạng thái ghé zone [lo, hi] tại các nến a .. b (xem đầu file) -> den (±1, 0), act, rt: ba mảng dài b − a + 1.
    nlt = số nến liên tiếp cùng đóng cửa xa hơn X về một phía thì nến đó (và các nến nối tiếp dãy) mới là nến ra xa."""
    n = b - a + 1
    den, act, rt = np.zeros(n, np.int64), np.zeros(n, np.bool_), np.zeros(n, np.bool_)
    d, A, R, last = 0, False, False, 0
    run, rs = 0, 0                                        # độ dài và phía của dãy nến đang đóng lệch xa liên tiếp
    for i in range(a, b + 1):
        if i > a and seg[i] != seg[i - 1]:
            d, A, R, last, run, rs = 0, False, False, 0, 0, 0
        o1 = 1 if c[i] > hi + X else (-1 if c[i] < lo - X else 0)
        if o1 != 0 and o1 == rs:
            run += 1
        elif o1 != 0:
            rs, run = o1, 1
        else:
            rs, run = 0, 0
        out = o1 if run >= nlt else 0
        if out != 0:
            if A or out != d:                             # một lần ghé vừa kết thúc, hoặc giá nhảy qua zone không chạm
                last = d
            d, A, R = out, False, False
        elif d != 0 and not A and h[i] >= lo and l[i] <= hi:
            A, R = True, last == -d
        den[i - a], act[i - a], rt[i - a] = d, A, R
    return den, act, rt


def trang_thai9(Z, P, seg, kx=bc7.KX, lb=bc7.LB, nlt=N_XA):
    """Chạy ghe9() cho mọi zone của bảng Z. -> (za, zp, den, act, rt) cùng dạng với bc7.trang_thai."""
    if int(nlt) < 1:
        raise ValueError('nlt phải từ 1 trở lên')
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
        parts.append(ghe9(h, l, c, seg, za[z], zb[z], lo[z], hi[z], kx * (hi[z] - lo[z]), int(nlt)))
        pos += zb[z] - za[z] + 1
    cat = lambda k, t: np.concatenate([p[k] for p in parts]) if parts else np.zeros(0, t)
    return za, zp, cat(0, np.int64), cat(1, np.bool_), cat(2, np.bool_)


def zone9(Z, P, S, seg, kx=bc7.KX, lb=bc7.LB, nlt=N_XA):
    """Zone của từng tín hiệu theo luật ghé zone của bản 9. Vào và ra như bc7.zone7 (S có side, i_k0, i_sig) -> DataFrame cùng index với S:
    zv_id (−1 không tại zone nào), zv_lo, zv_hi, zv_label, zv_kind, zv_den, zv_rt, zv_vt, zv_dist, zv_cham, zv_dc."""
    side, k0, sig = (S[k].to_numpy(np.int64) for k in ('side', 'i_k0', 'i_sig'))
    h, l, c = (np.asarray(P[k], float) for k in ('h', 'l', 'c'))
    if len(S) and (not np.isin(side, (1, -1)).all() or (k0 > sig).any() or k0.min() < 0 or sig.max() >= len(c)):
        raise ValueError('tín hiệu hỏng: side phải là ±1 và 0 ≤ i_k0 ≤ i_sig < số nến')
    za, zp, den, act, rt = trang_thai9(Z, P, seg, kx, lb, nlt)
    lo, hi = Z.lo.to_numpy(float), Z.hi.to_numpy(float)
    ze = np.minimum(Z.i_exp.to_numpy(np.int64), len(c) - 1)
    pick, d, r, vt, dist, cham = bc7._pick(h, l, c, lo, hi, Z.i_known.to_numpy(np.int64), ze, za, zp, den, act, rt, side, k0, sig)
    ok = pick >= 0
    out = pd.DataFrame(dict(zv_id=np.full(len(S), -1, np.int64), zv_lo=np.nan, zv_hi=np.nan, zv_label='', zv_kind='', zv_den=d, zv_rt=r,
                            zv_vt=bc7.VT[vt], zv_dist=dist, zv_cham=cham, zv_dc=ok & (d == side)), index=S.index)
    if ok.any():
        q = pick[ok]
        for k, v in (('zv_id', Z.index.to_numpy()), ('zv_lo', lo), ('zv_hi', hi), ('zv_label', Z.label.to_numpy(object)), ('zv_kind', Z.kind.to_numpy(object))):
            a = out[k].to_numpy(copy=True)
            a[ok] = v[q]
            out[k] = a
    return out


def nhom9(D, P, S, N=None, kx=bc7.KX, lb=bc7.LB, nlt=N_XA, n_qua=bc8.N_QUA, can_rg=True):
    """Các cột COT_ZONE của từng dòng của S (cần side, i_k0, i_sig): zone9 + zv_qua (số lần giá đóng cửa đã xuyên qua zone tính tới nến xác nhận),
    zv_gt (zone đã thành vùng giá trị tại nến xác nhận), zv_gt_tu (nến zone hết hiệu lực; −1 = tới nến xác nhận vẫn chưa), zv_gt_rid (số hiệu range
    đè lên zone; −1) — ba cột sau tính như bc8.context8 nhưng cho zone chọn theo luật bản 9 — rồi nhom / nhom_ten.
    n_qua, can_rg → bc8.het_hieu_luc; kx, lb, nlt → zone9."""
    N = bc.Nguon(D) if N is None else N
    j = S.i_sig.to_numpy(np.int64)
    k0 = np.minimum(S.i_k0.to_numpy(np.int64), j)
    Z = N.Z
    V = zone9(Z, P, pd.DataFrame(dict(side=S.side.to_numpy(np.int64), i_k0=k0, i_sig=j), index=S.index), D.seg, kx, lb, nlt)
    H = bc8.het_hieu_luc(Z, P, D.seg, N.rg(1)['ranges'], n_qua, can_rg)
    zid = V.zv_id.to_numpy(np.int64)
    tai, dc = zid >= 0, V.zv_dc.to_numpy()
    c, seg = np.asarray(P['c'], float), np.asarray(D.seg, np.int64)
    qua, tu, rid = np.zeros(len(S), np.int64), np.full(len(S), -1, np.int64), np.full(len(S), -1, np.int64)
    if tai.any():
        z = Z.loc[zid[tai]]
        qua[tai] = [bc8._qua(c, seg, int(a), int(b), float(lo), float(hi), 0)[0] for a, b, lo, hi in zip(z.i_known.values, j[tai], z.lo.values, z.hi.values)]
        h = H.loc[zid[tai]]
        t = h.gt_tu.to_numpy(np.int64)
        da = t <= j[tai]                                  # zone đã hết hiệu lực tại nến xác nhận; mốc còn ở tương lai thì không được ghi ra
        tu[tai] = np.where(da, t, -1)
        rid[tai] = np.where(da & (h.gt_rg.to_numpy(np.int64) <= j[tai]), h.gt_rid.to_numpy(np.int64), -1)
    gt = tu >= 0
    V['zv_qua'], V['zv_gt'], V['zv_gt_tu'], V['zv_gt_rid'] = qua, gt, tu, rid
    V['nhom'] = np.select([~tai, gt, dc], ('ngoai', 'zone_gt', 'zone'), 'zone_sai').astype(object)
    V['nhom_ten'] = np.array([TEN9[k] for k in V['nhom']], object)
    assert tuple(V.columns) == COT_ZONE
    return V


def context9(D, P, S, N=None, kx=bc7.KX, lb=bc7.LB, nlt=N_XA, n_qua=bc8.N_QUA, can_rg=True, **kw):
    """Bối cảnh bản 9 của từng dòng của S (cần side, i_k0, i_sig và s0 hoặc sl). kw → bc.context.
    = mọi cột của bc.context (cấu trúc, range, cấu trúc lớn — chỉ để ghi chữ trên trang; cột nhom của bản 6 đổi tên thành nhom6 / nhom6_ten)
    + các cột của nhom9. Bản 9 chỉ dùng cột nhom: được vào khi nhom thuộc VAO9."""
    N = bc.Nguon(D) if N is None else N
    X = bc.context(D, P, S, N=N, **kw).rename(columns=dict(nhom='nhom6', nhom_ten='nhom6_ten'))
    V = nhom9(D, P, S, N, kx, lb, nlt, n_qua, can_rg)
    assert not set(V.columns) & set(X.columns)
    for k in V.columns:
        X[k] = V[k].to_numpy()
    return X
