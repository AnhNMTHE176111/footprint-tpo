# -*- coding: utf-8 -*-
"""Luật "trap + nến xác nhận" ĐÓNG BĂNG ngày 2026-12-26, dựng từ nhận xét của người học về 11 lệnh thua đầu
(nhan-xet-lenh-thua.csv) và tìm tham số trên giai đoạn học NQ 18/06 → 16/10/2026, TRƯỚC khi chấm giai đoạn niêm phong (từ 19/10).

Nền chung (mọi luật):
  • Trap: nến M1 có bóng (chấm hoặc vòng lệnh lớn, đúng như trang xem lệnh) nằm TRỌN trong râu — bóng buy trong râu trên = trap buy,
    bóng sell trong râu dưới = trap sell.
  • Nến xác nhận: nến ĐẦU TIÊN trong 3 nến sau nến trap (hoặc chính nến trap) có thân và delta ngược phía bị trap, giá đóng nằm
    trong 40 % biên độ phía thuận lệnh, đóng vượt thân nến trap; các nến ở giữa không vượt râu trap. Mỗi nến trap dùng một lần.
  • Vào market ở giá mở nến kế. Stop-loss = qua râu xa nhất của cụm (nến trap .. nến xác nhận) 1 điểm. Đích = 2 lần khoảng stop-loss.
    Nếu trong 3 nến có nhiều nến trap hợp lệ thì lấy nến có râu xa nhất làm nến trap (stop-loss, độ dài râu, phân kỳ đều tính theo nó).
  • Bỏ lệnh nếu khoảng stop-loss (tính từ giá đóng nến xác nhận) lớn hơn 3 lần biên độ trung bình 20 nến M1.
  • Không vào lệnh nếu nến vào lệnh mở trong 15 phút đầu phiên Mỹ (09:30–09:44 New York): lúc đó nến nào cũng nổ bóng.
  • Một vị thế một lúc; thoát ở giá đóng nếu sau 240 nến chưa chạm gì hoặc hết phiên; phí 0,5 điểm mỗi lệnh.

  T0 — chỉ nền (mọi trap có xác nhận). Dùng làm mốc so sánh.
  T1 — T0 + phân kỳ CVD (sell; buy thì ngược lại): cụm trap lập đỉnh MỚI, cao hơn mọi nến trong 60 nến trước nến trap; đỉnh cũ để so
       là nến cao nhất trong các nến thứ 3 .. 60 trước nến trap (2 nến sát nến trap không làm đỉnh cũ); đỉnh CVD của cụm trap
       (CVD cao nhất lúc mở / đóng các nến trong cụm) thấp hơn đỉnh CVD quanh đỉnh cũ (nến đó và hai nến kề). LUẬT CHÍNH.
  T2 — T1 + râu nến trap dài từ 0,5 lần biên độ trung bình 20 nến.         (thăm dò)
  T3 — T1 + thuận xu hướng cấu trúc H1.                                     (thăm dò)
  T4 — T1 + râu dài + thuận H1.                                             (thăm dò)
  T5 — T1, chỉ lấy tín hiệu ngoài giờ Á: nến tín hiệu trong 03:00–17:59 New York (thăm dò). Lý do: giờ Á thị trường mỏng,
       ngưỡng bóng tính theo khối lượng quanh đó nên "bóng" chỉ là vài hợp đồng; ở giai đoạn học nhóm giờ Á thắng 31 % (85 lệnh).

Số của giai đoạn học (R:R 1:2, kịch bản xấu .. tốt): xem out/kiem_trap_DEV.txt.
Tiêu chí đặt trước cho giai đoạn niêm phong (ghi trước khi nhìn):
  • T1 "giữ được" nếu tỉ lệ thắng kịch bản xấu ≥ mức hoà vốn của chính nó (khoảng 34,5 %) VÀ cao hơn T0 cùng giai đoạn.
  • T0 dự kiến quanh 33 % (không có lợi thế). Nếu T1 không hơn T0 thì phân kỳ CVD không thêm gì.
  • T2, T3, T4, T5 chỉ để xem; cả 6 luật đều chấm trong một lần mở duy nhất, không chỉnh rồi chấm lại.
Giai đoạn niêm phong của NQ đã mở một lần (2026-12-26) cho họ luật phá cực trị; đây là lần mở thứ hai, cho họ luật khác.
"""
import numpy as np, pandas as pd
import trap
from trap import data

G, CLV, W, SKIP, RR, MAX_BARS = 3, 0.6, 60, 3, 2.0, 240
S_MAX, WICK_MIN, OPEN_NY, OPEN_SKIP = 3.0, 0.5, 570, 15
ASIA_END, ASIA_START = 180, 1080                         # giờ Á = 18:00 → 02:59 New York


def signals(D, P, mask):
    """Mọi tín hiệu nền trong các nến thuộc `mask`, kèm bối cảnh. -> DataFrame."""
    S = trap.setup_a(P, G=G, clv=CLV, src='any')
    S = S[mask[S.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    X = trap.features(D, P, S, W=W, skip=SKIP)
    S = pd.concat([S, X[[c for c in X.columns if c not in S.columns]]], axis=1)
    m = (S.mod_ny.values + 1) % 1440                      # phút (giờ New York) của nến VÀO lệnh = nến kế nến tín hiệu
    ok = (S.s0_rel.values <= S_MAX) & ~((m >= OPEN_NY) & (m < OPEN_NY + OPEN_SKIP))
    return S[ok].reset_index(drop=True)


RULES = (('T0 mọi trap có xác nhận', lambda S: np.ones(len(S), bool)),
         ('T1 trap + phân kỳ CVD (LUẬT CHÍNH)', lambda S: S.div1.values),
         ('T2 = T1 + râu trap dài', lambda S: S.div1.values & (S.wick_rel.values >= WICK_MIN)),
         ('T3 = T1 + thuận H1', lambda S: S.div1.values & (S.tr_60.values > 0)),
         ('T4 = T1 + râu dài + thuận H1', lambda S: S.div1.values & (S.wick_rel.values >= WICK_MIN) & (S.tr_60.values > 0)),
         ('T5 = T1 ngoài giờ Á', lambda S: S.div1.values & (S.mod_ny.values >= ASIA_END) & (S.mod_ny.values < ASIA_START)))


def trades(D, S, rule):
    """Chấm một luật (chỉ số trong RULES hoặc hàm lọc). -> bảng lệnh của trap.score."""
    f = RULES[rule][1] if isinstance(rule, int) else rule
    return trap.score(D, S[f(S)], rr=RR, max_bars=MAX_BARS)
