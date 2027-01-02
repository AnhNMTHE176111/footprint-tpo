# Kết quả sổ M5 — lệnh ngoài zone, setup trên nến M5 (2027-01-02)

`r30_m5.py` → `out/m5_do.txt`; luật, bảng quan điểm rút từ nhận xét, phương án đã bỏ: SPEC-M5.md; trang soi lệnh: `out/xem_lenh_m5.html`.
Chỉ NQ, giai đoạn học (65 phiên, 18/06 → 16/10/2026), R:R 1:2, hoà vốn 34,3 %. Lệnh tại zone không nằm ở đây (KET-QUA.md mục 4q).

**Bốn con số của sổ M5:** 1,8 lệnh/ngày · thắng 38,7 % · R:R 1:2 · tài khoản 10.000 $ với 25 $ mỗi lệnh sau 1 tháng (21 phiên) ≈ 10.159 $
(khoảng 90 % của R là −0,09..+0,40, tức từ khoảng 9.910 $ tới 10.380 $). CHƯA kiểm định: hai luật mới được chọn sau khi xem số trên chính
giai đoạn này.

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Mốc M1: hai mục được vào ngoài zone của trang bản 8 | 1.620 | 24,9 | 12,5 | 32,2 % | −0,064 | −0,12..−0,00 | 9.168 |
| Bê nguyên bản 8 lên nến M5 | 181 | 2,8 | 19,5 | 31,5 % | −0,063 | −0,26..+0,13 | 9.908 |
| – chỉ thêm: nến trap phải được nến sau xác nhận | 149 | 2,3 | 20,5 | 34,2 % | +0,029 | −0,19..+0,24 | 10.035 |
| – chỉ thêm: thuận cấu trúc phải có nhịp hồi rõ | 138 | 2,1 | 18,5 | 34,8 % | +0,038 | −0,20..+0,25 | 10.043 |
| **Sổ M5: cả hai luật** | 119 | 1,8 | 19,25 | 38,7 % | +0,165 | −0,09..+0,40 | 10.159 |
| – mỗi lúc chỉ giữ một lệnh | 109 | 1,7 | 19,25 | 36,7 % | +0,109 | −0,15..+0,34 | 10.096 |

Theo mục của trang (455 tín hiệu M5 không ở zone còn hiệu lực):

| Mục | Lệnh | Thắng | R mỗi lệnh |
|---|---|---|---|
| Phá range rồi retest (vào) | 8 | 37,5 % | +0,095 |
| Thuận cấu trúc (vào) | 111 | 38,7 % | +0,170 |
| Không vào: chưa có nhịp hồi rõ | 30 | 16,7 % | −0,509 |
| Không vào: nến trap tự xác nhận | 23 | 8,7 % | −0,730 |
| Không vào: zone đã thành vùng giá trị | 49 | 24,5 % | −0,210 |
| Không vào: đang trong range | 63 | 28,6 % | −0,118 |
| Không vào: không có bối cảnh | 171 | 29,8 % | −0,062 |

111 tín hiệu M5 khác đang ở zone còn hiệu lực: nhường sổ zone, không chấm ở đây.

**Đọc các con số**

- Lên M5 làm số lệnh ngoài zone giảm từ 24,9 xuống 2,8 lệnh/ngày, nhưng tỉ lệ thắng của luật cũ vẫn dưới hoà vốn (31,5 %): bớt nhiễu về số
  lượng, chưa phải về chất lượng.
- Hai luật rút từ nhận xét loại 67 lệnh của cách bê nguyên (nhóm này thắng 16,4 %, R −0,51, khoảng 90 % −0,71..−0,30) và đưa sổ lên trên
  hoà vốn ở cả hai nửa giai đoạn (38,2 % và 39,5 %).
  Cận dưới khoảng 90 % của R vẫn dưới 0, và R đổi từ +0,02 tới +0,25 khi xê dịch ngưỡng nhịp hồi hay trần stop-loss: chưa đạt "có dấu hiệu".
- Trần stop-loss 30 điểm loại hơn nửa số setup M5 hợp bối cảnh (nhóm bị loại: 169 lệnh, thắng 19,5 % ở 1:2). Tháng 6 biến động mạnh nhất (một
  nến M5 thường rộng 31 điểm, tháng 8 – 10 là 18 – 21) nên chỉ còn 9 lệnh trong 9 phiên; riêng tháng 8 có 57 lệnh trong 19 phiên, gần nửa cả sổ.
- 23 setup M1 ngày 18 – 19/06 mà người học đã chấm đúng hoặc chỉ ra: sổ M5 không bắt setup nào khi giữ trần 30 điểm (6 setup khi bỏ trần).
  Sổ M5 là bộ setup khác, cỡ lớn hơn.

**Thiếu gì để đi tiếp:** nhận xét của người học trên trang M5 (chưa có nhận xét nào viết khi xem nến M5), và NQ có footprint sau 11/12/2026
(ít nhất 30 phiên) để kiểm mù.

**Chạy lại:** xem SPEC-M5.md mục 8.
