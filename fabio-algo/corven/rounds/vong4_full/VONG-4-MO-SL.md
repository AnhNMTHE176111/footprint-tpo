# Vòng 4 (giai đoạn 3) — mổ 11 SL của cấu hình vòng 2 trên toàn bộ dữ liệu 2026-09-16 → 12-02

Cấu hình vòng 2 chạy trên 54 ngày: **28 lệnh**, TP 16 / SL 11 / TIME 1, +0,728R/lệnh, Tổng +20,4R ([bang.md](../vong2_full/bang.md)).
**Nửa đầu (< 10-23): 16 lệnh +20,8R; nửa sau: 12 lệnh −0,4R** — các luật vòng 1–2 được chọn trên dữ liệu trước 11-07, và hiệu quả gần như mất ở phần sau.
Ảnh: `../vong2_full/sl/`, `../vong2_full/tp/`. Giờ New York lúc vào.

## Từng lệnh SL

| Ngày | Giờ | Lệnh | Mốc (Z) | Thuận/ngược | Tín hiệu 2 | Stop (điểm) | MFE R | Vì sao thua |
|---|---|---|---|---|---|---|---|---|
| 09-29 | 05:48 | buy | [D3 VAL](../vong2_full/sl/2026-09-29_0548_buy.png) (8,5) | ngược | kiet_suc | 26 | 0,45 | Chạm lại VAL 7 phút sau lệnh TP cùng mốc; nhịp bật đã hết. |
| 10-08 | 05:09 | buy | [D1 VAL](../vong2_full/sl/2026-10-08_0509_buy.png) (5,75) | ngược | hap_thu | 19 | 0,87 | Đã thủng vùng rồi bật; vào trên mép vùng sau 4 nến xanh (đuổi giá). |
| 10-14 | 03:01 | sell | [D1 VAH](../vong2_full/sl/2026-10-14_0301_sell.png) (6) | thuận | kiet_suc | 26 | 0,19 | Phút đầu cửa sổ, TB\|delta\| thấp. |
| 10-23 | 09:21 | buy | [D1 VAL](../vong2_full/sl/2026-10-23_0921_buy.png) (11,25) | ngược | hap_thu | 31 | 0,48 | 9 phút trước 09:30; nhịp mở cửa quét SL. |
| 10-23 | 12:37 | buy | [D5 VAL](../vong2_full/sl/2026-10-23_1237_buy.png) (11,25) | ngược | stacked+hap_thu | 21,5 | 0,00 | Tới vùng từ dưới (vùng đang là kháng cự). |
| 11-03 | 10:48 | buy | [D1 VAL](../vong2_full/sl/2026-11-03_1048_buy.png) (12,25) | ngược | hap_thu | 42 | 1,94 | Giằng co quanh VAL; vào xa mép vùng 15 điểm; chạm 1,94R rồi quay về. |
| 11-13 | 14:01 | sell | [DEV VAH](../vong2_full/sl/2026-11-13_1401_sell.png) (12,5) | ngược | stacked+hap_thu | **49** | 0,11 | Giá tăng đều suốt 1 giờ (27870 → 28000) vào DEV VAH; một nến đỏ nhỏ làm cấu trúc M1 đổi chiều, nhưng nhịp tăng lớn vẫn nguyên; giá đi tiếp lên 28045. **Cản tàu khung lớn.** |
| 11-19 | 06:40 | sell | [D4 POC](../vong2_full/sl/2026-11-19_0640_sell.png) (**15,75**) | thuận | hap_thu | 25,5 | 0,49 | Vùng rất rộng (32 điểm); giá lao lên vùng, sell giữa vùng, giá chọc lên mép trên quét SL rồi mới rơi (+4,2R sau SL). |
| 11-19 | 14:15 | buy | [D2 VAL](../vong2_full/sl/2026-11-19_1415_buy.png) (**15,75**) | ngược | kiet_suc+stacked | **42,5** | 0,17 | Giá rơi 200 điểm trong 1 giờ (26900 → 26700) vào VAL; giá quét qua SL khoảng 3 điểm rồi tăng 170 điểm (+3R sau SL). **Bị quét stop** *(Fable sửa: không phải cản tàu khung lớn)*. |
| 11-24 | 07:20 | sell | [D2 VAH](../vong2_full/sl/2026-11-24_0720_sell.png) (**19,75**) | ngược | kiet_suc | **58,5** | 0,85 | Giá rơi từ 26460 xuyên VAH xuống, sell **dưới** vùng ở 26330 (vùng đang ở trên); giá hồi xuyên lại vùng quét SL rồi mới sập (+3,3R sau SL). Stop 58 điểm. |
| 11-30 | 09:01 | sell | [D3 VAH](../vong2_full/sl/2026-11-30_0901_sell.png) (**23,75**) | thuận | hap_thu | 38 | 0,25 | Giằng co trong vùng rộng 47 điểm; vào 09:01, giá lì rồi nhích lên chạm SL lúc 09:19 (trước giờ mở cửa); 09:30 mới bùng lên. *(Fable sửa)* |

## Nhóm thấy nhiều

| Nhóm | SL | Ghi chú |
|---|---|---|
| **Vùng rộng / stop rất dài** — Fable tách: Z ≥ 15 có 4 SL (11-19 ×2, 11-24, 11-30); stop > 36 điểm có 5 SL (11-03, 11-13, 11-19 14:15, 11-24, 11-30) | đều tháng 11 | Biên độ tháng 11 lớn hơn hẳn: Z 15–24 so với 5–12 ở tháng 9–10. TP tháng 11: 11-12 (Z 8,25), 11-16 (Z 13,5), 12-02 (Z 9,5). |
| **Cản tàu khung lớn**: nhịp 1 giờ vẫn một chiều, cấu trúc M1 chỉ đổi nhờ một nhịp hồi nhỏ | 1–2 (11-13; có thể 11-24) | Luật cấu trúc M1 (vòng 1) không bắt được vì M1 quá nhạy. |
| **Trước 09:30** | 2 (10-23 09:21, 11-30 09:01) | |
| SL bị quét rồi giá chạy đúng hướng (sau SL ≥ 3R) | 4 (10-23 09:21, 11-19 ×2, 11-24) | Hay đi kèm vùng rộng: stop đặt ngay ngoài mép vùng rộng vẫn bị quét. |
| Đánh ngược | 8/11 SL | Đánh ngược 13 lệnh: 5 TP / 8 SL, +1,3R; thuận 15 lệnh: 11 TP / 3 SL / 1 TIME, +19,0R. |

## Đối chiếu nhanh với lệnh thắng

- TP tháng 11 ([11-12](../vong2_full/tp/2026-11-12_1256_sell.png), [11-16](../vong2_full/tp/2026-11-16_0401_sell.png), [12-02](../vong2_full/tp/2026-12-02_1515_sell.png)): vùng hẹp hơn (Z 8–14), stop 15–30 điểm, đảo chiều rõ ngay trong vùng.
