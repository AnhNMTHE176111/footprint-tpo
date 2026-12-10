# Vòng 2 — mổ 11 lệnh SL của cấu hình vòng 1 (chỉ TRAIN 2026-09-16 → 11-06)

Cấu hình vòng 1 = bản gốc + "không vào khi cấu trúc M1 còn ngược hướng lệnh". 26 lệnh: TP 14 / SL 11 / TIME 1, +0,633R/lệnh.
Ảnh: `../vong1/sl/`, `../vong1/tp/`. Giờ New York lúc vào lệnh.

## Từng lệnh SL

| Ngày | Giờ | Lệnh | Mốc | Thuận/ngược | Tín hiệu 2 | MFE R | Giá tới vùng thế nào, vì sao thua | Nhóm |
|---|---|---|---|---|---|---|---|---|
| 09-29 | 05:48 | buy | [D3 VAL](../vong1/sl/2026-09-29_0548_buy.png) | ngược | kiet_suc | 0,45 | Lần thứ hai về cùng VAL, **7 phút sau lệnh TP 05:41** cũng ở mốc này; lần này giá đã đóng cửa xuyên vùng. | chạm lại mốc vừa dùng |
| 10-01 | 12:44 | buy | [D3 POC](../vong1/sl/2026-10-01_1244_buy.png) | thuận | **stacked_moi** | 0,58 | POC giữa biên, giá cắt qua lại nhiều lần; xác nhận chỉ là một vùng stacked mới, không có hấp thụ/kiệt sức. | stacked một mình · giằng co |
| 10-05 | 07:57 | buy | [D1 VAL](../vong1/sl/2026-10-05_0757_buy.png) | thuận | **stacked_moi** | 0,35 | **Lần thứ hai về cùng VAL sau lệnh TP 07:19**; giằng co 27 nến rồi thủng. | stacked một mình · chạm lại mốc vừa dùng |
| 10-08 | 05:09 | buy | [D1 VAL](../vong1/sl/2026-10-08_0509_buy.png) | ngược | hap_thu | 0,87 | Giá đã thủng xuống dưới vùng (04:55, tam giác kiệt sức ở đáy) rồi bật lên; tín hiệu sau 4 nến xanh, **vào ở 31251 — trên mép vùng**, đuổi giá. Quay về vùng, thủng. | vào xa mốc · giằng co |
| 10-09 | 04:36 | buy | [D4 POC](../vong1/sl/2026-10-09_0436_buy.png) | thuận | **stacked_moi** | 1,01 | POC giữa biên, giữ 70 nến, chạm +1R rồi trôi về SL. | stacked một mình · giằng co |
| 10-14 | 03:01 | sell | [D1 VAH](../vong1/sl/2026-10-14_0301_sell.png) | thuận | kiet_suc | 0,19 | Phút đầu cửa sổ 03:00, TB\|delta\| thấp; SL sau 2 nến. | phút đầu phiên |
| 10-21 | 08:01 | sell | [D2 VAH](../vong1/sl/2026-10-21_0801_sell.png) | thuận | **stacked_moi** | 0,36 | **Lần thứ ba về VAH trong ngày**; giằng co trong vùng. | stacked một mình · chạm lại mốc |
| 10-23 | 09:21 | buy | [D1 VAL](../vong1/sl/2026-10-23_0921_buy.png) | ngược | hap_thu | 0,48 | 9 phút trước 09:30, nhịp mở cửa quét SL. | trước mở cửa |
| 10-23 | 12:37 | buy | [D5 VAL](../vong1/sl/2026-10-23_1237_buy.png) | ngược | stacked_moi+hap_thu | 0,00 | Giá nằm **dưới** VAL hơn 20 phút rồi mới chạm đáy vùng từ dưới (vùng đang là kháng cự); SL ngay nến vào. | tới từ phía sai |
| 11-03 | 10:48 | buy | [D1 VAL](../vong1/sl/2026-11-03_1048_buy.png) | ngược | hap_thu | **1,94** | Cả sáng giằng co quanh VAL; vào sau nhịp tăng 10:40, **chạm 1,94R (sát TP)** rồi rơi về SL. | giằng co · gần TP rồi mất |
| 11-05 | 05:06 | sell | [D2 VAH](../vong1/sl/2026-11-05_0506_sell.png) | thuận | **stacked_moi** | 0,02 | Tăng 100 điểm trong 15 phút lao lên VAH; một nhịp hồi đóng dưới đáy gần nhất làm cấu trúc M1 đổi sang giảm, nhưng đà lớn vẫn tăng; SL sau 6 nến. | stacked một mình · cản tàu khung lớn |

## Nhóm thấy nhiều

| Nhóm | SL | Ở lệnh thắng? |
|---|---|---|
| **Xác nhận thứ hai chỉ có `stacked_moi`** (không hấp thụ, không kiệt sức, không stop hunt) | **5** (10-01 12:44, 10-05 07:57, 10-09 04:36, 10-21 08:01, 11-05 05:06) | 1 TP ([10-01 08:00](../vong1/tp/2026-10-01_0800_sell.png)) |
| Chạm lại mốc đã dùng trong ngày (đã có lệnh ở cùng mốc) | 3 (09-29 05:48, 10-05 07:57, 10-21 08:01) | 10-09: VAL D4 06:53 TP rồi 09:02 TP (lần 2 vẫn thắng) |
| Giằng co giữa biên, phản ứng yếu | 5 (10-01 12:44, 10-08 05:09, 10-09 04:36, 10-21 08:01, 11-03) | có ở TP (10-09 06:53, 10-16 04:58) — chưa tách được |
| Đi được ≥ 0,85R rồi quay về SL | 3 (10-08 0,87; 10-09 1,01; 11-03 1,94) | cần xem TP có lùi về giá vào sau khi đạt 1R không |
| Trước 09:30 / phút đầu 03:00 / tới từ phía sai | 1 / 1 / 1 | — |

## Xem lại các lệnh vòng 1 đã loại so với vòng 0

- Loại 6 TP: 09-22 06:45, 09-29 04:24, 10-01 07:28, 10-21 05:37, 10-23 06:38, 11-02 10:31 — đều là cú đảo chiều mạnh ngay trong vùng nhưng chưa đóng qua đỉnh/đáy gần nhất lúc tín hiệu.
- Thêm 3 lệnh mới (vì khoá mốc/một lệnh một lúc thay đổi): [10-01 08:00 TP](../vong1/tp/2026-10-01_0800_sell.png), 10-08 05:09 SL, 11-05 05:06 SL.
