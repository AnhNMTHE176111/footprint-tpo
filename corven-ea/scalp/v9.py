# -*- coding: utf-8 -*-
"""Bản 9 (2027-01-02) — CHỈ LỆNH TẠI ZONE, tại zone chỉ vào lệnh ĐẢO CHIỀU. SPEC-BAN9.md. Chỉ NQ.

    P = v8.prep(D)
    S, T = v9.bang_review(D, P, m, N)        # T = các lệnh của bản 9 (đã chấm) — lệnh số x trên trang xem_lenh_v9.html là dòng x − 1 của T
    S, A = v9.bang_tin_hieu(D, P, m, N)      # A = MỌI tín hiệu đã chấm kèm cột nhom của bản 9 — chỉ để đối chiếu nhận xét (vì sao một lệnh vắng mặt)

TÍN HIỆU: giữ nguyên của bản 8 (v8.signals8 — tám thay đổi viết từ nhận xét trên trang bản 7). Bản 9 không đổi tham số tín hiệu nào.
BỐI CẢNH: bc9.context9. Được vào = nhom thuộc bc9.VAO9 = tại một zone còn hiệu lực + lệnh ngược hướng giá đã đi tới zone. Ba loại còn lại đều TẮT:
  tại zone nhưng cùng hướng giá đã đi tới, zone đã thành vùng giá trị, và mọi tín hiệu không ở zone (không hiện trên trang, không báo cáo).
Chấm lệnh: v8.trades8 (market ở giá mở nến sau nến xác nhận, R:R 1:2, phí 0,5 điểm, giờ cấm như bản 6 – 8). Mỗi tín hiệu một lệnh.

Lưu ý: bằng chứng "retest zone đã phá" nằm trong v8.signals8 vẫn tính zone bị phá theo luật ghé zone của bản 7 (một nến đóng lệch xa là đủ); hướng được
vào thì theo luật của bản 9 (ba nến liên tiếp). Hai cách tính có thể lệch nhau ở vài lệnh — đã ghi ở SPEC-BAN9.md mục 6, chưa sửa vì sửa sẽ làm mất
lệnh 746 của trang bản 7 mà người học đã chấm "Vào đúng"."""
import pandas as pd

import bc
import bc9
import v6
import v8

prep = v8.prep
trades9 = v8.trades8


def boi_canh(D, P, S, N=None, **kw):
    """S + mọi cột của bc9.context9, giữ nguyên thứ tự và số dòng. kw → bc9.context9 (nlt, kx, n_qua…)."""
    X = bc9.context9(D, P, S, N=N, **kw)
    assert X.index.equals(S.index) and not set(X.columns) & set(S.columns)
    return pd.concat([S, X], axis=1)


def bang_tin_hieu(D, P, m, N=None, gio=True, ctx_kw=None, **kw):
    """-> (S, A): MỌI tín hiệu của v8.signals8 kèm bối cảnh bản 9 và moc_cam; A = bảng đã chấm, sắp theo i_sig, không có lệnh bị giờ cấm.
    kw → v8.signals8; ctx_kw → bc9.context9."""
    N = bc.Nguon(D) if N is None else N
    S = boi_canh(D, P, v8.signals8(D, P, m, **dict(dict(Z=N.Z), **kw)), N, **(ctx_kw or {}))
    S['moc_cam'] = v6._moc_cam(D, S, gio)
    return S, trades9(D, S, gio=gio).reset_index(drop=True)


def loc9(A):
    """Các lệnh của bản 9 trong một bảng có cột nhom của bc9: chỉ nhom thuộc bc9.VAO9, đánh số lại từ 0."""
    return A[A.nhom.isin(bc9.VAO9).values].reset_index(drop=True)


def bang_review(D, P, m, N=None, gio=True, ctx_kw=None, **kw):
    """-> (S, T): S như bang_tin_hieu; T = các lệnh của bản 9 (tại zone còn hiệu lực + đảo chiều), sắp theo i_sig.
    Lệnh số x trên trang xem_lenh_v9.html là dòng x − 1 của T."""
    S, A = bang_tin_hieu(D, P, m, N, gio, ctx_kw, **kw)
    return S, loc9(A)
