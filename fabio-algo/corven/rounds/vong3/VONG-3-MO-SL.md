# Vòng 3 — mổ 6 lệnh SL của cấu hình vòng 2 (chỉ TRAIN 2026-09-16 → 11-06)

Cấu hình vòng 2 = bản gốc + cấu trúc M1 + "stacked mới một mình không đủ". 20 lệnh: TP 13 / SL 6 / TIME 1, +0,984R/lệnh, Tổng +19,7R.
Ảnh: `../vong2/sl/`, `../vong2/tp/`. Giờ New York lúc vào lệnh.

## Từng lệnh SL

| Ngày | Giờ | Lệnh | Mốc | Thuận/ngược | Hướng ưu tiên | Tín hiệu 2 | MFE R | Vì sao thua |
|---|---|---|---|---|---|---|---|---|
| 09-29 | 05:48 | buy | [D3 VAL](../vong2/sl/2026-09-29_0548_buy.png) | ngược | Giảm | kiet_suc | 0,45 | Chạm lại VAL 7 phút sau lệnh TP 05:41 ở cùng mốc; lần này giá đóng cửa xuyên vùng. |
| 10-08 | 05:09 | buy | [D1 VAL](../vong2/sl/2026-10-08_0509_buy.png) | ngược | Giảm | hap_thu | 0,87 | Đã thủng vùng rồi bật lên; vào trên mép vùng sau 4 nến xanh (đuổi giá), quay về thủng. |
| 10-14 | 03:01 | sell | [D1 VAH](../vong2/sl/2026-10-14_0301_sell.png) | thuận | Giảm | kiet_suc | 0,19 | Phút đầu cửa sổ, TB\|delta\| thấp; SL sau 2 nến. |
| 10-23 | 09:21 | buy | [D1 VAL](../vong2/sl/2026-10-23_0921_buy.png) | ngược | Giảm | hap_thu | 0,48 | 9 phút trước 09:30, nhịp mở cửa quét SL. |
| 10-23 | 12:37 | buy | [D5 VAL](../vong2/sl/2026-10-23_1237_buy.png) | ngược | Giảm | stacked_moi+hap_thu | 0,00 | Tới vùng từ dưới (vùng đang là kháng cự); SL ngay nến vào. |
| 11-03 | 10:48 | buy | [D1 VAL](../vong2/sl/2026-11-03_1048_buy.png) | ngược | Cân bằng | hap_thu | 1,94 | Giằng co quanh VAL cả sáng; chạm 1,94R rồi rơi về SL. |

## Nhận xét

- **5/6 SL là buy đánh ngược ở VAL** (ngày Giảm hoặc Cân bằng). Đánh ngược: 8 lệnh, 3 TP / 5 SL, Tổng +0,5R (buy đánh ngược 7 lệnh −1,3R). Thuận: 12 lệnh, 10 TP / 1 SL / 1 TIME, Tổng +19,2R.
- Trong lệnh đánh ngược: **có kiệt sức** (`kiet_suc`) 3 TP / 1 SL; **không có kiệt sức** 0 TP / 4 SL (10-08, 10-23 09:21, 10-23 12:37, 11-03).
- **Ràng buộc:** còn đúng 20 lệnh, nên theo mục 13.5 mọi luật **lọc** đều không nhận được (sẽ < 20). Vòng 3 chỉ còn **quản lý lệnh** hoặc **nới vào lệnh**, hoặc một cặp "nới + lọc" nếu nới mang thêm đủ lệnh.
