# Vòng 5 (giai đoạn 3) — vì sao nửa sau (23/10 → 02/12) thua nhiều, mổ từng SL

## 1. Nửa sau khác nửa đầu ở đâu

| | Nửa đầu 16/09 → 22/10 | Nửa sau 23/10 → 02/12 |
|---|---|---|
| Biên độ nến M1 trung bình (Fable đo) | 12,4 điểm | 22,5 điểm (từ 02/11) |
| Độ rộng vùng Z trung vị | 8,5 | 12,4 |
| Stop trung vị (bản gốc) | 25 điểm | 31,75 điểm |
| Dấu kiệt sức mỗi nến (Fable đo) | 0,096 | 0,151 |
| **Bản gốc (vòng 0)** | 37 lệnh, +10,8R | **40 lệnh, 12 TP / 28 SL, −5,5R** |
| — trong đó lệnh thuận | 25 lệnh, +11,6R | 17 lệnh, +3,4R |
| — trong đó lệnh đánh ngược | 12 lệnh, −0,9R | **23 lệnh, 5 TP, −8,8R** |
| **Bản hiện hành (vòng 4)** | 15 lệnh, +21,9R | 7 lệnh, 3 TP / 4 SL, +1,7R |

Đọc bảng:
- Thị trường tháng 11 "to" gấp đôi: nến dài gấp đôi, vùng rộng hơn, stop dài hơn, và footprint ra dấu dày hơn khoảng 1,6 lần. Ngưỡng dấu của lõi C# cố định, nên cổng xác nhận dễ qua hơn, nhiều tín hiệu giả hơn.
- Ở bản gốc, phần thua của nửa sau gần như hoàn toàn nằm ở **lệnh đánh ngược** (23 lệnh, −8,8R). Lệnh thuận vẫn dương.
- Bản hiện hành đã lọc gần hết lệnh đánh ngược. Ở nửa sau nó chỉ còn 7 lệnh, và 4 SL còn lại là kiểu khác (mục 3).

## 2. Mổ 18 SL mới của bản gốc từ 09/11 (10 SL 23/10 → 05/11 đã mổ ở vòng 0)

Ảnh: `../vong0_full/sl/`. Giờ New York lúc vào lệnh.

| Ngày | Giờ | Lệnh | Mốc | Thuận/ngược | Bản vòng 4 có vào? | Chuyện gì xảy ra | Nhóm |
|---|---|---|---|---|---|---|---|
| 11-09 | 09:30 | sell | [D2 VAH](../vong0_full/sl/2026-11-09_0930_sell.png) | ngược | không | Tín hiệu 09:29, **vào đúng 09:30**; cú mở cửa đẩy giá lên 400 điểm. | trước/đúng giờ mở cửa |
| 11-10 | 05:39 | buy | [D1 POC](../vong0_full/sl/2026-11-10_0539_buy.png) | thuận | không | Giá trôi xuống xuyên POC; buy ở nến nghỉ, giá rơi tiếp 40 điểm. | cản tàu |
| 11-10 | 12:27 | buy | [DEV VAL](../vong0_full/sl/2026-11-10_1227_buy.png) | ngược | không | Giằng co quanh VAL, đi được 1,36R rồi rơi. | giằng co |
| 11-11 | 12:05 | sell | [D5 POC](../vong0_full/sl/2026-11-11_1205_sell.png) | thuận | không | Giá tăng đều 1,5 giờ (28470 → 28620); sell ở POC, giá đi tiếp. | cản tàu khung lớn |
| 11-12 | 08:39 | sell | [D3 VAH](../vong0_full/sl/2026-11-12_0839_sell.png) | ngược | không | Sập 08:05 rồi hồi chữ V lên VAH; sell giữa nhịp hồi mạnh. | cản tàu |
| 11-13 | 14:01 | sell | [DEV VAH](../vong0_full/sl/2026-11-13_1401_sell.png) | ngược | không | Tăng đều 1 giờ vào DEV VAH; đi tiếp. | cản tàu khung lớn |
| 11-16 | 03:07 | buy | [D5 VAL](../vong0_full/sl/2026-11-16_0307_buy.png) | ngược | không | Giằng co quanh vùng; đi được 1,87R rồi quay về. | giằng co |
| 11-16 | 05:20 | sell | [D1 POC](../vong0_full/sl/2026-11-16_0520_sell.png) | thuận | không | Đi ngang dưới vùng; MFE 0,72R; một cú giật lên quét SL. | giằng co |
| 11-16 | 07:24 | buy | [D4 VAL](../vong0_full/sl/2026-11-16_0724_buy.png) | ngược | không | Rơi 200 điểm một mạch vào VAL; buy, rơi tiếp 50 điểm. | cản tàu |
| 11-17 | 03:09 | buy | [D1 VAL](../vong0_full/sl/2026-11-17_0309_buy.png) | ngược | không | Phút đầu cửa sổ; giật lên rồi rơi lại vào vùng; buy, rơi tiếp. | phút đầu · tới từ phía sai |
| 11-18 | 03:57 | buy | [D2 VAL](../vong0_full/sl/2026-11-18_0357_buy.png) | ngược | không | Stop 17,5 điểm trong khi vùng rộng ±17; bị quét rồi tăng +5,5R. | SL bị quét |
| 11-19 | 06:39 | sell | [D4 POC](../vong0_full/sl/2026-11-19_0639_sell.png) | thuận | **có** | Vùng ±15,75; quét qua SL vài điểm rồi rơi +8,8R. | SL bị quét |
| 11-19 | 14:15 | buy | [D2 VAL](../vong0_full/sl/2026-11-19_1415_buy.png) | ngược | **có** | Quét qua SL khoảng 3 điểm rồi tăng 170 điểm. | SL bị quét |
| 11-24 | 07:20 | sell | [D2 VAH](../vong0_full/sl/2026-11-24_0720_sell.png) | ngược | **có** | Sell **dưới** VAH sau khi giá rơi xuyên vùng; stop 58 điểm; giá hồi lên test vùng quét SL rồi sập. | tới từ phía sai · stop quá dài |
| 11-30 | 09:01 | sell | [D3 VAH](../vong0_full/sl/2026-11-30_0901_sell.png) | thuận | **có** | Vào 09:01, giá lì rồi nhích lên quét SL lúc 09:19. | trước giờ mở cửa |
| 12-01 | 12:48 | sell | [DEV VAH](../vong0_full/sl/2026-12-01_1248_sell.png) | ngược | không | Hồi chữ V 27420 → 27495; sell, đi tiếp. | cản tàu |
| 12-02 | 04:31 | buy | [D1 VAL](../vong0_full/sl/2026-12-02_0431_buy.png) | thuận | không | Giá bị đẩy xuống xuyên vùng từ trên; buy ở đáy vùng, rơi tiếp. | tới từ phía sai |
| 12-02 | 13:43 | buy | [D1 POC](../vong0_full/sl/2026-12-02_1343_buy.png) | thuận | không | Stacked một mình, giằng co quanh POC. | giằng co |

Nhóm của 28 SL nửa sau (bản gốc): cản tàu / cản tàu khung lớn 10 · giằng co 6 · SL bị quét rồi giá chạy 4 · tới từ phía sai 4 · trước hoặc đúng giờ mở cửa 3 · phút đầu 03:00 1–2.
**Các luật vòng 1, 2, 4 đã loại hầu hết nhóm cản tàu, giằng co và đánh ngược không kiệt sức.** Bản vòng 4 không vào 14/18 SL mới ở trên.

## 3. Bốn SL còn lại của bản hiện hành ở nửa sau, và số đo

- **3 lệnh bị quét SL rồi chạy đúng hướng tới 2R:** 11-19 06:40 (quét 2,8 điểm), 11-19 14:15 (1,8 điểm), 11-24 07:20 (1,5 điểm). Cộng lệnh 10-23 09:21 ở nửa đầu (8,2 điểm). Mức quét đều ≤ 0,42 × Z.
  - Toàn bộ 54 ngày, bản vòng 4: 5/6 SL về sau chạm mức 2R trong phiên, và 4 trong 5 lệnh đó bị quét ≤ 0,42 × Z. 16 lệnh thắng có MAE (đi ngược tối đa trước khi thắng) cao nhất 0,81R.
  - Đệm stop hiện là **2 điểm cố định** (`BUF`), không co giãn theo biên độ. Tháng 11 vùng rộng gấp rưỡi, nên 2 điểm còn quá ít.
- **1 lệnh vào trước giờ mở cửa:** 11-30 09:01. Bản gốc trên 54 ngày có 5 lệnh vào 09:00–09:30: 1 TP / 4 SL, −2,2R; bản vòng 4 có 2 lệnh: 1 TP / 1 SL. Luật khung giờ chỉ cấm **tín hiệu** 09:30–09:49, nên lệnh vào 09:00–09:30 vẫn nằm trong lệnh đúng lúc mở cửa (11-09: tín hiệu 09:29, vào đúng 09:30). Có thể là lỗi mã hoá ý "tránh cú mở cửa".
