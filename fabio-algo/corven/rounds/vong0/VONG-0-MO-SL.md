# Vòng 0 — mổ từng lệnh SL (chỉ TRAIN 2026-09-16 → 11-06)

30 lệnh SL, mỗi lệnh một dòng. Giờ New York (giờ vào lệnh). Ảnh M1 ±60 nến trong thư mục `sl/`.

## Nhóm lỗi

| Nhóm | Nghĩa | Số SL | Trong đó đánh ngược |
|---|---|---|---|
| a | cản tàu: đỡ ngược một cú đi mạnh đang diễn ra | 8 | 5 |
| b | vùng đã gãy / tới vùng từ phía sai | 4 | 3 |
| c | lao tới vùng dễ dàng (dốc, ít nghỉ) | 5 | 1 |
| d | giữa biên giằng co, phản ứng yếu | 8 | 4 |
| e | vào ngay trước giờ mở cửa 09:30 | 2 | 1 |
| f | phút đầu cửa sổ 03:00 | 2 | 0 |
| g | đúng hướng nhưng SL bị quét rồi giá chạy | 1 | 1 |

## Từng lệnh

| Ngày | Giờ NY | Lệnh | Mốc | Thuận/ngược | Hướng ưu tiên | Tín hiệu 2 | MFE R | Sau SL 60 nến R | Nhóm | Giá tới vùng thế nào, vì sao thua |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-24 | 13:47 | buy | [D3 POC](sl/2026-09-24_1347_buy.png) | thuận | Tang | hap_thu | 0.76 | 4.10 | a | Bán dồn dập 30 nến trước (delta theo hướng −1316, biên độ 123 điểm) lao xuống POC; mua đỡ giữa cú đổ, phản ứng 0,76R rồi thủng. |
| 2026-09-28 | 03:46 | buy | [D2 VAL](sl/2026-09-28_0346_buy.png) | thuận | Tang | stacked_moi+hap_thu | 1.67 | 0.59 | c | Giá đi xuống trơn vào VAL, nảy lên 1,67R nhưng không tới TP; giằng co 80 nến rồi quay về SL. |
| 2026-09-29 | 05:48 | buy | [D3 VAL](sl/2026-09-29_0548_buy.png) | ngược | Giam | kiet_suc | 0.45 | 2.12 | b | Lần mua thứ hai cùng VAL sau lệnh TP 05:41; giá đã đóng cửa xuyên vùng trước đó, vùng không còn giữ. |
| 2026-09-30 | 04:12 | buy | [D5 VAL](sl/2026-09-30_0412_buy.png) | ngược | CanBang | hap_thu | 0.37 | -0.43 | d | Giữa biên giằng co, chấm hai phía đan xen; phản ứng yếu (MFE 0,37R), trôi xuống SL. |
| 2026-09-30 | 07:13 | buy | [D1 VAL](sl/2026-09-30_0713_buy.png) | ngược | CanBang | hap_thu | 0.27 | 2.42 | b | Giá đã đóng cửa dưới VAL trước tín hiệu; mua lại khi vùng đã thủng, SL sau 3 nến. |
| 2026-10-01 | 05:15 | sell | [D1 VAH](sl/2026-10-01_0515_sell.png) | ngược | Tang | kiet_suc | 1.76 | 10.05 | a | Ngày Tăng, đà tăng mạnh vào VAH; sell ngược đà, giảm được 1,76R rồi bị đẩy xuyên vùng. |
| 2026-10-01 | 12:44 | buy | [D3 POC](sl/2026-10-01_1244_buy.png) | thuận | Tang | stacked_moi | 0.58 | 7.82 | d | Quanh POC đã nhiều lần cắt qua, không có phe nào thắng rõ; SL sau 8 nến. |
| 2026-10-01 | 14:03 | buy | [D1 VAL](sl/2026-10-01_1403_buy.png) | thuận | Tang | hap_thu | 0.23 | 2.30 | c | Lao xuống VAL dễ dàng (delta theo hướng −597, biên độ 108); mua ngay nến đầu chạm, SL sau 2 nến. |
| 2026-10-05 | 07:57 | buy | [D1 VAL](sl/2026-10-05_0757_buy.png) | thuận | Tang | stacked_moi | 0.35 | -0.01 | d | Lần thứ hai về cùng VAL trong ngày (lần đầu TP 07:19); giằng co 27 nến, MFE 0,35R. |
| 2026-10-05 | 14:59 | sell | [DEV VAH](sl/2026-10-05_1459_sell.png) | ngược | Tang | hap_thu | 0.09 | 2.50 | a | Ngày Tăng, sell DEV VAH khi giá đang đi lên; SL sau 3 nến. |
| 2026-10-08 | 04:43 | buy | [D1 VAL](sl/2026-10-08_0443_buy.png) | ngược | Giam | hap_thu | 1.07 | 1.63 | d | Biên giằng co 31220–31290 cả tiếng; mua ở mép trên vùng, nảy 1,07R rồi trôi xuống SL. |
| 2026-10-08 | 09:13 | sell | [D3 POC](sl/2026-10-08_0913_sell.png) | thuận | Giam | hap_thu | 0.42 | 4.27 | e | Vào 09:13, trước giờ mở cửa 17 phút; nhịp mở cửa 09:30 quét SL. |
| 2026-10-08 | 12:45 | buy | [D3 VAL](sl/2026-10-08_1245_buy.png) | ngược | Giam | hap_thu | 0.17 | -3.21 | a | Cú đổ dài vào VAL ngay trước tín hiệu (biên độ 123 điểm/30 nến); mua đỡ, SL sau 3 nến. |
| 2026-10-09 | 04:36 | buy | [D4 POC](sl/2026-10-09_0436_buy.png) | thuận | Tang | stacked_moi | 1.01 | -0.32 | d | POC giữa biên, giằng co 70 nến; MFE 1,01R rồi thủng. |
| 2026-10-14 | 03:01 | sell | [D1 VAH](sl/2026-10-14_0301_sell.png) | thuận | Giam | kiet_suc | 0.19 | 0.08 | f | Phút đầu cửa sổ 03:00, TB|delta| thấp (18,7); SL sau 2 nến. |
| 2026-10-16 | 06:01 | buy | [D2 VAL](sl/2026-10-16_0601_buy.png) | ngược | Giam | kiet_suc+hap_thu | 0.11 | 2.20 | c | Lao xuống 66 điểm/30 nến vào VAL (ngày Giảm, mua ngược); SL sau 2 nến. |
| 2026-10-21 | 06:22 | sell | [D1 POC](sl/2026-10-21_0622_sell.png) | thuận | Giam | stacked_moi | 0.01 | -0.51 | b | POC đã bị giá vượt lên từ dưới (đi lên 48,5 điểm/30 nến); sell khi vùng đã gãy, SL sau 2 nến. |
| 2026-10-21 | 07:08 | sell | [D1 VAH](sl/2026-10-21_0708_sell.png) | thuận | Giam | kiet_suc+hap_thu | 0.39 | -0.14 | a | Đà tăng mạnh vào VAH; sell đỡ, MFE 0,39R rồi bị đẩy qua. |
| 2026-10-21 | 08:01 | sell | [D2 VAH](sl/2026-10-21_0801_sell.png) | thuận | Giam | stacked_moi | 0.36 | 0.89 | d | VAH lần ba trong ngày, giằng co trong vùng; MFE 0,36R. |
| 2026-10-21 | 15:19 | sell | [D4 POC](sl/2026-10-21_1519_sell.png) | thuận | Giam | stacked_moi | 0.02 | 0.38 | a | Giá vừa tăng 106,75 điểm/30 nến (biên độ 190) vào POC; sell, SL ngay nến vào. |
| 2026-10-23 | 09:21 | buy | [D1 VAL](sl/2026-10-23_0921_buy.png) | ngược | Giam | hap_thu | 0.48 | 4.52 | e | Vào 09:21, 9 phút trước giờ mở cửa; nhịp mở cửa quét SL. |
| 2026-10-23 | 12:37 | buy | [D5 VAL](sl/2026-10-23_1237_buy.png) | ngược | Giam | stacked_moi+hap_thu | 0.00 | 0.72 | b | Giá đã nằm dưới VAL hơn 20 phút; buy khi giá chạm đáy vùng từ dưới (vùng đang là kháng cự); SL ngay nến vào. |
| 2026-10-26 | 03:50 | buy | [D1 VAL](sl/2026-10-26_0350_buy.png) | ngược | CanBang | hap_thu | 0.14 | 4.03 | d | Ngày cân bằng, giá trôi xuống xuyên vùng, phản ứng 0,14R. |
| 2026-10-26 | 04:04 | buy | [D2 VAL](sl/2026-10-26_0404_buy.png) | ngược | CanBang | hap_thu | 1.01 | 5.70 | g | Nảy yếu, SL 04:10 bị quét rồi giá lên +5,7R; vào đúng chỗ nhưng SL nằm ngay dưới chỗ quét. |
| 2026-10-29 | 07:42 | buy | [D2 VAL](sl/2026-10-29_0742_buy.png) | ngược | CanBang | kiet_suc | 0.19 | 0.83 | a | Đổ dốc 07:20–07:40, delta đỏ −140; buy ở mép trên vùng, nảy 0,19R rồi thủng. |
| 2026-11-02 | 03:03 | sell | [D1 POC](sl/2026-11-02_0303_sell.png) | thuận | Giam | kiet_suc | 1.62 | 0.08 | f | Phút đầu cửa sổ; nến 03:01 tăng 25 điểm một nhịp lên POC; giằng co 74 nến, MFE 1,62R rồi chạm SL. |
| 2026-11-03 | 10:48 | buy | [D1 VAL](sl/2026-11-03_1048_buy.png) | ngược | CanBang | hap_thu | 1.94 | 0.86 | d | Cả sáng giằng co quanh VAL (28290–28350); buy sau nhịp tăng 10:40, MFE 1,94R (sát TP) rồi rơi về SL. |
| 2026-11-04 | 14:11 | sell | [D2 POC](sl/2026-11-04_1411_sell.png) | thuận | Giam | hap_thu | 0.12 | 7.89 | c | Tăng 85 điểm trong 15 phút lao lên POC; SL hẹp 16 điểm bị râu quét, sau đó giá rơi +7,9R. |
| 2026-11-05 | 04:04 | buy | [D3 VAL](sl/2026-11-05_0404_buy.png) | ngược | Giam | hap_thu | 0.48 | 3.79 | a | Nến đỏ dài 04:01 đập vào VAL (ngày Giảm, mua ngược); SL sau 6 nến. |
| 2026-11-05 | 04:46 | sell | [D2 VAH](sl/2026-11-05_0446_sell.png) | thuận | Giam | hap_thu | 0.11 | -0.29 | c | Tăng 100 điểm trong 15 phút lao lên VAH; sell, giá xuyên luôn vùng, SL sau 4 nến. |

## Xem lướt 19 lệnh TP + 1 lệnh TIME (thư mục `tp/`)

- **Lao tới vùng dễ dàng (nhóm c) có ở nhiều lệnh thắng:** 10-01 06:10 (đổ thẳng xuống VAL), 10-01 07:28 (rơi 110 điểm xuống POC), 10-21 05:37 (tăng thẳng lên VAH), 11-02 10:31 (tăng 200 điểm lên VAH), 10-19 11:56. Khác biệt là ở lệnh thắng có nến đảo chiều mạnh ngay trong vùng; ở lệnh thua chỉ là nhịp nghỉ nhỏ giữa cú đi. Chưa có cách viết một con số tách được → **nhóm c chưa đủ điều kiện sửa**.
- **Giằng co (nhóm d) cũng có ở lệnh thắng:** 10-09 06:53, 10-09 09:02, 10-16 04:58, 10-23 06:38 đều vào giữa đoạn giằng co rồi mới chạy. → **nhóm d chưa tách được**.
- **Đánh ngược:** chỉ 4 TP (09-17 03:45 sell VAH ngày Cân bằng sau cú tăng; 09-22 06:45 sell VAH ngày Tăng; 09-29 05:41 buy VAL ngày Giảm; 10-21 03:01 buy VAL ngày Giảm) so với 15 SL. Lệnh thuận: 15 TP / 15 SL.
- Nhóm b (4), e (2), f (2), g (1) dưới 5 lệnh SL → không đạt điều kiện 2a.
