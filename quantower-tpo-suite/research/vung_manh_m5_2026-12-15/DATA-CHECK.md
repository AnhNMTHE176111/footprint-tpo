# Kiểm tra bộ đệm NQ M1 — vung_manh_m5

Tạo lúc 2026-12-15T14:10:58; bộ đệm `C:\Users\anhla\AppData\Local\Temp\vm5_nq` (ngoài repo, dựng lại bằng `python prep.py`).

## Nối hợp đồng và cắt
- ROLL_OFFSET = **+294.00** điểm (trung vị close NQZ26 − close NQ liên tục, 1380 nến M1 cùng phút, 2026-09-13 22:00:00 → 2026-09-14 20:59:00 UTC), cộng vào mọi giá trước 2026-09-14 22:00:00 UTC.
- Bước nhảy open(2026-09-14 22:00) − close nến liền trước: trước bù +294.75, sau bù **+0.75**.
- Cắt bỏ mọi nến từ 2026-12-12 00:00:00 UTC (nối NQZ26 → NQH27).

## Kích thước
- n = 142,966 nến M1, 2026-06-18 06:34 → 2026-12-11 21:59 UTC; 7,231,109 mức giá; 28,598 nến M5; 4,769 nến M30.
- Segment 0: 2026-06-18 06:34 → 2026-07-03 16:59 UTC, 15,523 nến, 12 phiên, 3 tuần.
- Segment 1: 2026-08-05 00:21 → 2026-12-11 21:59 UTC, 127,443 nến, 93 phiên, 19 tuần.
- Phiên mỏng (`s_thin`, volume < 50 % trung vị segment): 4 — 2026-06-19 (1140 nến, 20%), 2026-07-03 (1139 nến, 18%), 2026-09-07 (1140 nến, 15%), 2026-11-26 (1140 nến, 21%)
- Phiên ít nến bất thường (< 600 nến): không có

## Khớp khối lượng theo giá (mẫu ngẫu nhiên)
- 3 000 nến ngẫu nhiên: tổng lv_bid+lv_ask == v: 2996/3000 (99.87%); mức cao nhất == high: 100.00%; mức thấp nhất == low: 100.00%; nến rỗng mức: 0.
- Toàn bộ 142,966 nến: volume khớp 99.9084%; nến lệch: 131.
- Tick trong mỗi nến tăng dần nghiêm ngặt: True; giá nến ×4 nguyên: True.

## Lỗ trong phiên
- Số lỗ > 5 phút giữa hai nến cùng phiên: 4 — 2026-06-23 10:26→2026-06-23 11:09 (43 ph), 2026-08-17 06:34→2026-08-17 06:41 (7 ph), 2026-09-22 10:21→2026-09-22 10:36 (15 ph), 2026-11-13 11:21→2026-11-13 11:50 (29 ph)
- Lỗ 2–5 phút trong phiên: 4; lỗ 1 phút (thiếu 1 nến) không đếm riêng.
- Khoảng nghỉ giữa phiên (giờ UTC nến cuối → nến đầu, số lần): 16:59→00:21: 1, 16:59→22:00: 2, 17:59→23:00: 1, 18:14→23:00: 1, 20:59→22:00: 71, 20:59→23:00: 1, 21:59→23:00: 27

## Đơn vị U (s_U, trung bình biên M30 của ≤ 5 phiên trước, cùng segment)
- Phiên có s_U hữu hạn: 101/105.
- Trung vị theo tháng: 2026-06: 93.2; 2026-07: 98.6; 2026-08: 61.9; 2026-09: 55.2; 2026-10: 70.0; 2026-11: 121.8; 2026-12: 99.0

## Bất thường
- Phiên tách khi khoảng trống giữa giờ mở **nến M30** > 75 phút (như SzSeries chạy trên M30). Đo trên M1 thì nghỉ ngày chỉ là 61 phút (20:59 → 22:00) nên luật 75 phút không tách được phiên.
- Phiên đầu mỗi segment bị cụt: 2026-06-18 06:34 (866 nến) và 2026-08-05 00:21 (1239 nến); vẫn được tính vào s_U của các phiên sau.
- 131 nến có volume > bid_vol + ask_vol (khối lượng không phân loại, tổng 6713 hợp đồng = 0.010%); lv_bid+lv_ask luôn khớp bid+ask của nến.
- Nến M1 biên > 300 điểm: 2026-11-23 13:55 (H 26188.75, L 25862.75), 2026-12-09 21:40 (H 26876.0, L 26310.0) — có y hệt trong file NQZ26 riêng, không phải lỗi nối.
- Bước nhảy open − close trước > 150 điểm: 2026-09-13 22:00 (-394.00), 2026-10-18 22:00 (-164.25), 2026-11-08 23:00 (-229.00), 2026-11-17 23:00 (+256.00), 2026-11-22 23:00 (+270.50), 2026-12-09 21:41 (+182.25)

## Bộ đệm
- Dung lượng 102.2 MB; `lib.load()` mất 0.17 s.
- profile() phiên 2026-07-02 (1380 nến): 3966 tick, tổng 631040 vs s_vol 631070 (lệch = volume không phân loại); 6.0 ms.
