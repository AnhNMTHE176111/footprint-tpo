# -*- coding: utf-8 -*-
"""Bối cảnh bản 8 (2026-12-31): MỘT mục "Tại zone" (không tách đảo chiều / đi tiếp nữa) và zone đã thành vùng giá trị thì không vào —
mục 2 của SPEC-BAN8.md. Chỉ NQ. Không chấm lệnh. Nguồn: lệnh 748, 758 và lời dặn kèm file nhan-xet-lenh-v7-vong1.csv.

    X = bc8.context8(D, P, S, N=N)          # mọi cột của bc7.context7 (cột nhom của bản 7 đổi tên thành nhom7) + zv_qua, zv_gt, zv_gt_tu, nhom

TẠI ZONE = giá đang ghé một zone theo luật ghé zone của bc7 (zv_id ≥ 0: zone còn hạn, đã có nến chạm zone sau nến ra xa gần nhất, cụm nến của
  tín hiệu chạm zone hoặc nằm quá zone về phía bên kia). Lệnh buy hay sell, ngược hay cùng hướng giá đã đi tới, đều vào chung một mục 'zone' —
  người học tự phân tích hướng ("đừng phân tách lệnh tại zone thành tại zone quay đầu và zone đi tiếp nữa"). Các cột zv_den, zv_dc, zv_rt, zv_vt
  của bc7 vẫn còn để lọc và để ghi chữ trên trang.

ZONE ĐÃ THÀNH VÙNG GIÁ TRỊ (lệnh 748: "nếu zone bị quét qua quét lại và tạo thành nhiều range, giá ở đây lâu thì nó đã thành 1 vùng giá trị…
  bạn phải loại bỏ các entry tại đây"). Viết thành hai điều kiện đo được, cả hai phải đúng tại nến xác nhận j:
    1. QUÉT QUA QUÉT LẠI: từ lúc zone được biết, giá đóng cửa đã đổi bên qua zone ít nhất N_QUA = 4 lần (hai lượt qua lại). Mỗi nến đóng cửa
       trên zone (c > hi) là bên +1, dưới zone (c < lo) là bên −1, đóng trong zone thì bỏ qua; đổi bên = một lần xuyên qua.
    2. TẠO THÀNH RANGE: sau lúc zone được biết đã có một range (vung.range_m1 — range đẹp M1) được xác nhận mà hộp lúc xác nhận (top0, bot0)
       đè lên zone (bot0 ≤ hi và top0 ≥ lo). Range chỉ tính từ nến nó được xác nhận (birth), không tính từ nến đầu của hộp.
  Zone đạt cả hai thì hết hiệu lực từ nến đó tới lúc hết hạn: tín hiệu tại zone xếp vào mục 'zone_gt' — KHÔNG VÀO, kể cả khi thuận cấu trúc.
  Zone 30.197 – 30.239 ngày 01/07: xuyên lần thứ tư lúc 22:03, range 22:47 → 23:50 được xác nhận lúc 23:17 ⇒ hết hiệu lực từ 23:17.
  Lệnh 748 (nến xác nhận 23:12) đứng trước mốc đó 5 phút nên luật này KHÔNG bỏ được nó; các lệnh sau 23:17 tại zone này thì bỏ.
  Hai mốc (4 lần, phải có range) là mốc thấp nhất không đụng tới lệnh nào người học đã chấm đúng: zone của lệnh 666 có range đè lên nhưng
  mới bị xuyên 3 lần; zone của lệnh 768 và 835 (số trên trang bản 7) bị xuyên 4 – 8 lần nhưng không có range nào đè lên. Bỏ điều kiện range thì
  lệnh 748 bị loại nhưng 9 lệnh người học đã chấm đúng cũng bị loại theo (out/ban8_do.txt mục 7). Chưa đo trên số liệu nào khác — luật tạm.

Thứ tự của cột nhom: 'zone' → 'zone_gt' → 'range' → 'pha_range' → 'thuan_ct' → 'khac'. Được vào: VAO8.
Mọi giá trị tại nến j chỉ dùng nến ≤ j."""
import numpy as np
import pandas as pd
from numba import njit

import bc
import bc7

N_QUA = 4                     # số lần giá đóng cửa đổi bên qua zone
NHOM8 = ('zone', 'zone_gt', 'range', 'pha_range', 'thuan_ct', 'khac')
VAO8 = ('zone', 'pha_range', 'thuan_ct')
TEN8 = dict(zone='Tại zone', zone_gt='Zone đã thành vùng giá trị', range='Đang trong range', pha_range='Phá range rồi retest',
            thuan_ct='Thuận cấu trúc', khac='Không có bối cảnh')
XA = np.iinfo(np.int64).max // 4      # "không bao giờ"


@njit(cache=True)
def _qua(c, seg, a, b, lo, hi, k):
    """Zone [lo, hi], các nến a .. b. -> (số lần giá đóng cửa đổi bên qua zone tính tới hết nến b, nến có lần đổi bên thứ k hoặc −1).
    Đổi đoạn dữ liệu (seg) thì quên bên đang đứng, số đếm giữ nguyên."""
    last, n, at = 0, 0, -1
    for i in range(a, b + 1):
        if i > a and seg[i] != seg[i - 1]:
            last = 0
        p = 1 if c[i] > hi else (-1 if c[i] < lo else 0)
        if p != 0:
            if last != 0 and p != last:
                n += 1
                if n == k:
                    at = i
            last = p
    return n, at


def het_hieu_luc(Z, P, seg, RG, n_qua=N_QUA, can_rg=True):
    """Nến đầu tiên mà từng zone của bảng Z bị coi là đã thành vùng giá trị (xem đầu file) -> DataFrame cùng index với Z:
    gt_tu (XA = không bao giờ), gt_qua (nến có lần xuyên thứ n_qua, −1 nếu chưa tới), gt_rg (nến range đè lên zone được xác nhận, −1 nếu không có),
    gt_rid (số hiệu range đó, −1). RG = bảng range của vung.range_m1(D)['ranges'] (cần rid, birth, top0, bot0).
    Hai công tắc chỉ để ĐO (r28_ban8.py mục 7): n_qua = 0 bỏ điều kiện 1; can_rg = False bỏ điều kiện 2."""
    c, seg = np.asarray(P['c'], float), np.asarray(seg, np.int64)
    kn = Z.i_known.to_numpy(np.int64)
    ex = np.minimum(Z.i_exp.to_numpy(np.int64), len(c) - 1)
    lo, hi = Z.lo.to_numpy(float), Z.hi.to_numpy(float)
    rb, rt, rd, rid = (RG[k].to_numpy() for k in ('birth', 'top0', 'bot0', 'rid'))
    o = np.argsort(rb, kind='stable'); rb, rt, rd, rid = rb[o].astype(np.int64), rt[o].astype(float), rd[o].astype(float), rid[o].astype(np.int64)
    qua, rg, rr = np.full(len(Z), -1, np.int64), np.full(len(Z), -1, np.int64), np.full(len(Z), -1, np.int64)
    for z in range(len(Z)):
        if ex[z] < kn[z]:
            continue
        qua[z] = kn[z] if n_qua <= 0 else _qua(c, seg, kn[z], ex[z], lo[z], hi[z], int(n_qua))[1]
        k = np.flatnonzero((rb >= kn[z]) & (rb <= ex[z]) & (rd <= hi[z]) & (rt >= lo[z]))
        if len(k):
            rg[z], rr[z] = rb[k[0]], rid[k[0]]
    tu = np.where((qua >= 0) & (rg >= 0), np.maximum(qua, rg), XA) if can_rg else np.where(qua >= 0, qua, XA)
    return pd.DataFrame(dict(gt_tu=tu, gt_qua=qua, gt_rg=rg, gt_rid=rr), index=Z.index)


def context8(D, P, S, N=None, n_qua=N_QUA, can_rg=True, **kw):
    """Bối cảnh bản 8 của từng dòng của S (cần side, i_k0, i_sig và s0 hoặc sl). n_qua, can_rg → het_hieu_luc; kw → bc7.context7 (kx, lb và tham số
    của bc.context).
    Cột thêm so với bc7.context7: nhom7 / nhom7_ten (cột nhom của bản 7), zv_qua (số lần giá đã xuyên qua zone tính tới nến xác nhận),
    zv_gt (zone đã thành vùng giá trị tại nến xác nhận), zv_gt_tu (nến zone hết hiệu lực; −1 = tới nến xác nhận vẫn chưa), zv_gt_rid (số hiệu
    range đè lên zone đó; −1),
    nhom / nhom_ten (bản 8), hop8 (số bối cảnh được vào cùng đạt: zone còn hiệu lực, phá range rồi retest, thuận cấu trúc)."""
    N = bc.Nguon(D) if N is None else N
    X = bc7.context7(D, P, S, N=N, **kw).rename(columns=dict(nhom='nhom7', nhom_ten='nhom7_ten'))
    j = S.i_sig.to_numpy(np.int64)
    Z = N.Z
    H = het_hieu_luc(Z, P, D.seg, N.rg(1)['ranges'], n_qua, can_rg)
    zid = X.zv_id.to_numpy(np.int64)
    tai = zid >= 0
    c, seg = np.asarray(P['c'], float), np.asarray(D.seg, np.int64)
    qua, tu, rid = np.zeros(len(S), np.int64), np.full(len(S), -1, np.int64), np.full(len(S), -1, np.int64)
    if tai.any():
        z = Z.loc[zid[tai]]
        qua[tai] = [_qua(c, seg, int(a), int(b), float(lo), float(hi), 0)[0] for a, b, lo, hi in zip(z.i_known.values, j[tai], z.lo.values, z.hi.values)]
        h = H.loc[zid[tai]]
        t = h.gt_tu.to_numpy(np.int64)
        da = t <= j[tai]                                  # zone đã hết hiệu lực tại nến xác nhận; mốc còn ở tương lai thì không được ghi ra
        tu[tai] = np.where(da, t, -1)
        rid[tai] = np.where(da & (h.gt_rg.to_numpy(np.int64) <= j[tai]), h.gt_rid.to_numpy(np.int64), -1)
    gt = tu >= 0
    ct = (X.pb | X.no_pb).to_numpy()
    X['zv_qua'], X['zv_gt'], X['zv_gt_tu'], X['zv_gt_rid'] = qua, gt, tu, rid
    X['nhom'] = np.select([tai & ~gt, gt, X.in_rg.to_numpy(), X.brk_rt_sau.to_numpy(), ct], NHOM8[:-1], NHOM8[-1]).astype(object)
    X['nhom_ten'] = np.array([TEN8[k] for k in X['nhom']], object)
    X['hop8'] = (tai & ~gt).astype(np.int64) + X.brk_rt_sau.to_numpy().astype(np.int64) + ct.astype(np.int64)
    return X
