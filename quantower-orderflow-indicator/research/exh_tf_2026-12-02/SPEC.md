# Kiệt sức trên NQ theo khung M1 / M5 / M15 / M30, hàng 8 tick (2026-12-02)

Phạm vi: **chỉ NQ**, hàng footprint cố định 8 tick (đã chốt). Không sửa C#, không commit. Tiếp nối `../exh_value_2026-12-02/SPEC.md` và `../exh_rowsize_2026-12-02/SPEC.md`.
File này do `t7_spec.py` ghép từ `spec_tpl.md` và các bảng lấy thẳng từ `out_*.csv` (không chép tay).

Cách đọc bảng: "lệch" = tỉ lệ của dấu − tỉ lệ của nền, đơn vị điểm %. Trong ngoặc là khoảng tin cậy 95% (lấy lại theo **ngày**, 1.000 lần). Dấu * = khoảng tin cậy không chứa 0. Train = 60% thời gian đầu (31 ngày), holdout = 40% cuối (21 ngày).

## 0. Trả lời thẳng

**Không. Ở M5, M15, M30, dấu kiệt sức không tốt hơn nền, và không tốt hơn dấu M1. Đặc điểm chung của nhóm có giá trị giống hệt nhau ở cả bốn khung. Không có khung hay bối cảnh nào đáng bật riêng. Đề xuất: không đổi luật.**

1. **Dấu so với nền** (mục 4): lệch tỉ lệ R ở train / holdout — M1 −0,3 / −0,7; M5 −3,0 / +2,6; M15 −0,9 / +1,7; M30 −0,4 / −3,4 điểm %. Mọi khoảng tin cậy đều chứa 0, và M5, M15 đổi chiều giữa hai nửa. Trong 1.224 phép so của bảng chính (408 cặp train / holdout), **không có cặp nào** khác nền ở cả hai nửa theo cùng một chiều (mục 9).
2. **So các khung bằng một thước chung** (mục 5): tỉ lệ dấu đi ngược được 2 lần khoảng dừng trước khi mức bị quét là 32–33% ở cả bốn khung; nền 32–34%; ngẫu nhiên thuần là 33,3%. Kỳ vọng của cách vào 1:2 bằng 0 ở mọi khung. Khung lớn không cho dấu "chắc" hơn, chỉ cho khoảng dừng to hơn (trung vị 72 tick ở M1, 170 tick ở M30).
3. **Khung càng lớn dấu càng dày** (mục 2): 0,045 dấu/nến ở M1 → 0,167 ở M5 → 0,379 ở M15 → **0,523 ở M30** (40% số nến M30 có dấu; giờ Mỹ 0,62 dấu/nến). Lý do: nến M30 trung bình 43 hàng nên 88% phía nến đủ râu 2 hàng và 59% đủ 3 hàng nhỏ; luật gần như hết chọn lọc.
4. **Bối cảnh** (mục 4.3): cuối đà, ủng hộ đà, không bối cảnh — không bối cảnh nào hơn nền ổn định ở khung nào. Cuối đà ở M15 / M30 chỉ có 48–88 dấu mỗi nửa nên khoảng tin cậy rộng ±10 đến ±20 điểm; không kết luận được gì từ đó.
5. **Một chỗ trông như khác biệt nhưng là lỗi của nền** (mục 6): ở M30, mức của dấu bị quét sớm hơn nền gốc (giữ mức 20 nến: −5,5* ở holdout). Khi bắt nền cũng phải có volume nến ≥ 0,80 nền (như dấu) thì còn −0,8. Tức dấu M30 rơi vào nến sôi động, sau nến sôi động giá chạy nhanh cả hai chiều; không phải thông tin về hướng.
6. **Đặc điểm chung** (mục 7): ở cả bốn khung, đặc trưng duy nhất dự báo được R là khoảng cách từ giá đóng tới mức (`dstop`), tức hình dạng nến. Thêm toàn bộ footprint (kể cả bộ mở rộng cho nến nhiều hàng) không tăng độ chính xác ở khung nào; dự báo hướng thuần (phép thử đối xứng) ở mức tung đồng xu ở mọi khung.
7. **Số nến nền** (mục 8): đổi nền M15 / M30 sang 20 nến làm ít dấu hơn (M30: 0,523 → 0,376 dấu/nến) và đổi gần một nửa số dấu, nhưng dấu vẫn không hơn nền (M30 còn hơi kém). Nền ngắn không phải là vấn đề; nền dài cũng không phải lời giải.

## 1. Dữ liệu, cách gộp, cỡ mẫu

- File `fp_NQZ26_XCME_Time_20260826-20261124_90d.csv` (+ `_bars.csv`), dùng từ 14/09 đến 24/11 (52 ngày giao dịch). File 293 ngày đã kiểm lại: trước 14/09 mỗi tuần chỉ 1–60 nghìn hợp đồng (từ 14/09 là 2,2–5,1 triệu), và chỉ dài hơn 21 giờ ở cuối → không dùng.
- Gộp M1 → M5 / M15 / M30: mốc nến = thời điểm làm tròn xuống theo giờ UTC (00, 05, 10…; 00, 15, 30, 45; 00, 30) như Quantower / Sierra; Ask / Bid cộng theo từng mức giá rồi mới chia hàng 8 tick. Nghỉ phiên hằng ngày (21–22h hoặc 22–23h UTC) rơi đúng mốc giờ nên không có nến cụt; cả file chỉ có 2 nến thiếu phút (đầu và cuối file).
- Luật chạy đúng như indicator: `ref_rule_v2.step` (bản đã khớp C#) với số nến nền N = `BaselineWindow.BarsFor` = min(20, max(5, làm tròn(120 phút ÷ phút mỗi nến))) → **M1 20, M5 20, M15 8, M30 5** (đã đọc lại `CellBigLogic.cs` và `OrderFlowBubbles.cs` dòng 592, 1703). atr 20 nến, cuối đà 20 nến, ủng hộ đà 30 nến: đếm theo số nến, không đổi theo khung.
- Đối chiếu với nghiên cứu trước (cùng cách ngắt đoạn cũ): M1 3.205 dấu, R 26,8%; M5 2.185 dấu, R 25,3% — trùng tuyệt đối.

| Khung | Số nến nền N | Số nến | Số ngày | Hàng / nến | atr (tick, trung vị) | Dấu chuẩn | Dấu v2 | Dấu chuẩn chấm được: train / holdout | Số ngày: train / holdout | Khoảng dừng trung vị (tick): train / holdout |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 | 20 | 71.047 | 52 | 8,2 | 47 | 3.231 | 7.417 | 832 / 2.388 | 31 / 21 | 58 / 79 |
| M5 | 20 | 14.210 | 52 | 17,8 | 113 | 2.376 | 2.601 | 914 / 1.403 | 31 / 21 | 89 / 123 |
| M15 | 8 | 4.737 | 52 | 30,6 | 203 | 1.793 | 1.901 | 803 / 881 | 31 / 21 | 120 / 163 |
| M30 | 5 | 2.369 | 52 | 43,2 | 304 | 1.240 | 1.312 | 541 / 541 | 31 / 21 | 146 / 202 |

"Chấm được" = còn đủ 20 nến phía sau trước cuối tuần. Ở M30, 20 nến là 10 giờ nên mất các dấu cuối tuần: còn 541 + 541 dấu. Với cỡ đó khoảng tin cậy của lệch R rộng khoảng **±4 đến ±5 điểm %** mỗi nửa ở M30, ±4 ở M15, ±3 ở M5, ±2 đến ±3 ở M1. Hiệu ứng nhỏ hơn mức đó thì dữ liệu này không thấy được.

## 2. Mật độ dấu

Chuẩn = luật cũ (3 hàng sát cực trị ≤ 0,35 nền hàng, râu ≥ 2 hàng, volume nến ≥ 0,80 nền). v2 = chuẩn + dấu nới ở bối cảnh cuối đà / ủng hộ đà (luật đang chạy cho NQ). Giờ Mỹ = 13–21h UTC.

| Khung | Phiên | Chuẩn: dấu / nến | v2: dấu / nến | Chuẩn: dấu / ngày | v2: dấu / ngày | Nến có dấu chuẩn | Chuẩn: train → holdout | v2: train → holdout |
|---|---|---|---|---|---|---|---|---|
| M1 | cả ngày | 0,045 | 0,104 | 62,1 | 142,6 | 4% | 0,020 → 0,084 | 0,093 → 0,121 |
| M1 | giờ Mỹ | 0,086 | 0,140 | 41,1 | 67,4 | 8% | 0,035 → 0,163 | 0,104 → 0,197 |
| M1 | ngoài giờ Mỹ | 0,024 | 0,085 | 21,8 | 76,6 | 2% | 0,011 → 0,044 | 0,087 → 0,083 |
| M5 | cả ngày | 0,167 | 0,183 | 45,7 | 50,0 | 14% | 0,109 → 0,254 | 0,124 → 0,272 |
| M5 | giờ Mỹ | 0,252 | 0,272 | 24,2 | 26,1 | 21% | 0,163 → 0,390 | 0,179 → 0,414 |
| M5 | ngoài giờ Mỹ | 0,123 | 0,136 | 21,9 | 24,4 | 11% | 0,081 → 0,184 | 0,094 → 0,199 |
| M15 | cả ngày | 0,379 | 0,401 | 34,5 | 36,6 | 30% | 0,299 → 0,498 | 0,319 → 0,524 |
| M15 | giờ Mỹ | 0,497 | 0,518 | 15,9 | 16,6 | 37% | 0,377 → 0,682 | 0,392 → 0,712 |
| M15 | ngoài giờ Mỹ | 0,316 | 0,340 | 18,9 | 20,3 | 27% | 0,257 → 0,404 | 0,281 → 0,428 |
| M30 | cả ngày | 0,523 | 0,554 | 23,8 | 25,2 | 40% | 0,433 → 0,658 | 0,466 → 0,686 |
| M30 | giờ Mỹ | 0,620 | 0,638 | 9,9 | 10,2 | 43% | 0,501 → 0,804 | 0,521 → 0,819 |
| M30 | ngoài giờ Mỹ | 0,473 | 0,509 | 14,1 | 15,2 | 38% | 0,397 → 0,584 | 0,436 → 0,617 |

| Khung | Phía nến có râu ≥ 2 hàng | Phía nến có 3 hàng sát cực trị đều nhỏ | Chuẩn: không bối cảnh | cuối đà | ủng hộ đà | v2: không bối cảnh | cuối đà | ủng hộ đà |
|---|---|---|---|---|---|---|---|---|
| M1 | 41% | 14% | 0,028 | 0,004 | 0,014 | 0,028 | 0,029 | 0,048 |
| M5 | 71% | 28% | 0,089 | 0,015 | 0,063 | 0,089 | 0,017 | 0,076 |
| M15 | 83% | 46% | 0,167 | 0,036 | 0,175 | 0,167 | 0,038 | 0,196 |
| M30 | 88% | 59% | 0,206 | 0,053 | 0,265 | 0,206 | 0,056 | 0,293 |

- v2 chỉ khác chuẩn nhiều ở M1 (0,045 → 0,104). Từ M5 trở lên dấu nới gần như không thêm gì (M30: 0,523 → 0,554) vì nến đã đủ hàng.
- Ở M15 / M30 phần lớn dấu mang bối cảnh "ủng hộ đà" (M30: 0,265 trong 0,523 dấu/nến). Bối cảnh này tự nuôi: dấu dày thì gần như lúc nào cũng có một dấu cũ cùng phía chưa bị quét.
- Holdout biến động hơn train nên dày hơn ở mọi khung (M30 giờ Mỹ: 0,50 → 0,80 dấu/nến).

## 3. Nhãn: theo số nến hay theo thời gian thực

Mức = đỉnh / đáy của nến dấu. Tính từ giá đóng nến dấu. atr = trung bình (high − low) của 20 nến trước, **của chính khung đó**.
- **R (a), theo số nến** (như hai nghiên cứu trước): giá đi ngược ≥ X atr trước khi mức bị quét 1 tick, trong K nến của khung. Mặc định X 2, K 20. Giữ mức K nến = mức không bị quét trong K nến.
- **R (b), theo thời gian thực**: cùng định nghĩa nhưng chấm trên đường giá M1 và giới hạn bằng số phút giao dịch (100 hoặc 600 phút) giống nhau cho mọi khung. Đích vẫn là X atr của khung.
- **Đi r lần khoảng dừng**: giá đi ngược ≥ r × (mức + 1 tick − giá đóng) trước khi mức bị quét, trong 600 phút, chấm trên M1. Đây là kết quả của cách vào "dừng lỗ sau mức, chốt lời r lần".
- **A / B / C / D** như cũ: B = ủng hộ đà và R; C = cuối đà và (R hoặc giữ mức); A = R ngoài hai bối cảnh; D = còn lại. Bối cảnh lấy đúng cái indicator ghi lúc nến đóng.
- Đoạn chấm chỉ ngắt ở cuối tuần / ngày lễ (khoảng trống ≥ 3 giờ), không ngắt ở nghỉ phiên 1 giờ hằng ngày, vì 20 nến M30 dài hơn nửa phiên.

Cách nào hợp lý hơn:
- Để xét **dấu của một khung có đáng tin trên chính chart khung đó không**, (a) hợp lý hơn: người nhìn chart M30 thì dừng lỗ, đích và thời gian chờ đều theo nến M30. (b) với 600 phút trùng với (a) ở M30 và gần như "không giới hạn thời gian" ở M1; (b) với 100 phút thì chỉ là 3 nến M30, quá ngắn để đi 2 atr của M30 (dấu M30 chỉ đạt 12–13%).
- Để **so khung này với khung kia**, cả (a) và (b) đều lệch vì atr mỗi khung một khác. Thước công bằng nhất là "đi r lần khoảng dừng": không phụ thuộc atr, ngẫu nhiên thuần cho 1/(1 + r) ở mọi khung (50% · 33,3% · 20%).
- Mọi bảng dưới báo cả ba. Kết luận không đổi theo cách gắn nhãn (mục 8).

## 4. Dấu so với nền công bằng

Nền = phía nến **không có dấu**, râu ≥ 1 tick, cùng nửa dữ liệu, cân lại cho giống dấu về: bối cảnh × `dstop` (khoảng từ giá đóng tới mức, theo atr) × độ dài râu. M1 / M5 dùng khoá mịn (25 ngăn `dstop` × 8 ngăn râu); M15 / M30 dùng khoá thô (8 × 4 ngăn theo phân vị) vì ít mẫu. Ô ghi: dấu / nền · lệch (khoảng tin cậy).

### 4.1 Luật chuẩn

| Khung | Phần | Số dấu | R (a) | Giữ mức 20 nến | A+B+C | R (b) 600 phút | Đi 2 lần khoảng dừng |
|---|---|---|---|---|---|---|---|
| M1 | train | 832 | 30,0 / 30,3 · −0,3 (−3,5; +3,0) | 27,5 / 24,3 · +3,2 (−0,2; +6,7) | 30,3 / 30,4 · −0,1 (−3,4; +3,2) | 32,3 / 31,8 · +0,4 (−3,3; +4,0) | 30,3 / 32,4 · −2,1 (−6,0; +1,2) |
| M1 | holdout | 2.388 | 25,7 / 26,4 · −0,7 (−2,5; +1,0) | 22,5 / 20,9 · +1,5 (−0,6; +3,4) | 25,9 / 26,6 · −0,7 (−2,6; +1,1) | 28,1 / 27,8 · +0,1 (−1,5; +1,6) | 32,8 / 32,3 · +0,4 (−1,2; +1,8) |
| M5 | train | 914 | 24,2 / 26,2 · −3,0 (−6,1; +0,6) | 21,4 / 21,6 · −1,0 (−4,3; +2,3) | 24,4 / 26,5 · −3,1 (−6,2; +0,6) | 26,3 / 28,2 · −2,7 (−6,1; +1,1) | 30,4 / 33,5 · −3,4 (−7,2; +0,6) |
| M5 | holdout | 1.403 | 26,2 / 23,1 · +2,6 (−0,5; +5,6) | 21,9 / 19,5 · +2,4 (−0,7; +5,4) | 26,2 / 23,2 · +2,6 (−0,6; +5,7) | 27,9 / 23,7 · +3,7 (−0,3; +6,9) | 34,2 / 31,9 · +2,3 (−1,4; +5,9) |
| M15 | train | 803 | 24,0 / 24,9 · −0,9 (−5,1; +3,2) | 20,9 / 21,8 · −0,9 (−4,8; +2,8) | 24,4 / 25,0 · −0,6 (−4,8; +3,4) | 26,1 / 26,0 · +0,1 (−4,2; +4,8) | 31,8 / 33,6 · −1,8 (−5,8; +1,9) |
| M15 | holdout | 881 | 23,7 / 22,1 · +1,7 (−1,9; +5,6) | 19,3 / 19,5 · −0,1 (−3,8; +3,6) | 24,1 / 22,1 · +2,0 (−1,7; +6,2) | 25,6 / 22,9 · +2,8 (−1,0; +7,1) | 34,4 / 32,9 · +1,5 (−2,8; +5,8) |
| M30 | train | 541 | 24,4 / 24,8 · −0,4 (−4,4; +3,8) | 20,0 / 21,7 · −1,8 (−6,0; +2,3) | 24,6 / 24,9 · −0,3 (−4,4; +3,8) | 24,6 / 24,9 · −0,3 (−4,2; +3,9) | 32,3 / 33,6 · −1,2 (−4,5; +2,3) |
| M30 | holdout | 541 | 19,8 / 22,2 · −3,4 (−8,2; +2,3) | 14,2 / 18,7 · −5,5* (−9,5; −0,9) | 20,1 / 22,5 · −3,4 (−8,4; +2,8) | 20,6 / 22,4 · −2,8 (−7,7; +3,0) | 32,8 / 34,5 · −2,0 (−7,6; +4,0) |

### 4.2 Luật v2 (đang chạy)

| Khung | Phần | Số dấu | R (a) | Giữ mức 20 nến | A+B+C | R (b) 600 phút | Đi 2 lần khoảng dừng |
|---|---|---|---|---|---|---|---|
| M1 | train | 3.954 | 25,3 / 24,8 · +0,2 (−1,5; +1,7) | 20,0 / 20,2 · −0,5 (−2,0; +1,0) | 25,6 / 25,3 · +0,0 (−1,7; +1,6) | 26,4 / 25,9 · +0,2 (−1,8; +1,9) | 30,3 / 31,7 · −1,4 (−3,1; +0,3) |
| M1 | holdout | 3.431 | 25,9 / 26,1 · −0,3 (−2,2; +1,5) | 21,0 / 20,4 · +0,4 (−1,5; +2,3) | 26,1 / 26,4 · −0,4 (−2,3; +1,5) | 27,8 / 27,4 · +0,3 (−1,9; +2,0) | 32,6 / 32,1 · +0,5 (−1,0; +1,8) |
| M5 | train | 1.037 | 24,8 / 25,4 · −1,7 (−4,8; +1,3) | 21,6 / 21,4 · −0,5 (−3,8; +2,5) | 25,1 / 25,7 · −1,8 (−5,0; +1,2) | 27,2 / 27,1 · −0,9 (−4,7; +2,3) | 31,3 / 32,7 · −1,6 (−5,3; +1,5) |
| M5 | holdout | 1.502 | 25,8 / 23,1 · +2,3 (−0,6; +4,8) | 21,6 / 19,9 · +1,5 (−1,2; +4,2) | 25,8 / 23,2 · +2,3 (−0,6; +4,8) | 27,5 / 23,7 · +3,3* (+0,1; +5,9) | 33,8 / 32,0 · +2,0 (−1,4; +5,2) |
| M15 | train | 861 | 24,2 / 25,0 · −0,9 (−5,6; +3,2) | 20,7 / 21,6 · −1,0 (−5,2; +2,7) | 24,5 / 25,1 · −0,6 (−5,2; +3,6) | 26,2 / 26,2 · +0,1 (−4,6; +4,5) | 32,2 / 33,2 · −1,0 (−5,4; +3,1) |
| M15 | holdout | 927 | 22,9 / 22,6 · +0,3 (−3,4; +4,4) | 18,9 / 19,5 · −0,6 (−4,4; +3,4) | 23,2 / 22,6 · +0,6 (−3,2; +4,9) | 24,9 / 23,4 · +1,5 (−2,5; +5,8) | 33,3 / 33,8 · −0,5 (−4,7; +4,2) |
| M30 | train | 587 | 24,0 / 24,6 · −0,5 (−4,5; +4,0) | 19,4 / 22,1 · −2,7 (−6,8; +1,3) | 24,2 / 24,6 · −0,5 (−4,5; +3,9) | 24,2 / 24,7 · −0,5 (−4,6; +3,9) | 31,9 / 33,8 · −1,9 (−5,5; +1,7) |
| M30 | holdout | 564 | 19,7 / 21,5 · −2,4 (−6,7; +3,2) | 14,2 / 19,2 · −5,7* (−10,0; −0,9) | 20,0 / 21,8 · −2,3 (−7,1; +3,6) | 20,5 / 21,7 · −1,8 (−6,5; +3,9) | 32,6 / 34,2 · −1,8 (−7,9; +4,4) |

Ba cách ước lượng nền cho cùng kết luận (luật chuẩn; "mô hình" = cây quyết định học trên các phía nến không dấu từ hình dạng nến + bối cảnh rồi dự báo cho dấu):

| Khung | Phần | R: khoá mịn | R: khoá thô | R: mô hình | RR2: khoá mịn | RR2: khoá thô | RR2: mô hình | Dấu có nền (mịn / thô) |
|---|---|---|---|---|---|---|---|---|
| M1 | train | −0,3 (−3,5; +3,0) | +0,2 (−3,0; +3,6) | −0,2 (−3,6; +3,4) | −2,1 (−6,0; +1,2) | −1,9 (−5,8; +1,7) | −2,0 (−5,8; +1,6) | 99% / 100% |
| M1 | holdout | −0,7 (−2,5; +1,0) | −0,9 (−2,7; +0,9) | −1,0 (−2,7; +0,6) | +0,4 (−1,2; +1,8) | +0,3 (−1,0; +1,8) | +0,5 (−0,9; +1,9) | 99% / 100% |
| M5 | train | −3,0 (−6,1; +0,6) | −2,0 (−5,1; +1,0) | −1,6 (−4,4; +1,1) | −3,4 (−7,2; +0,6) | −3,0 (−6,7; +0,3) | −2,9 (−6,3; +0,2) | 97% / 100% |
| M5 | holdout | +2,6 (−0,5; +5,6) | +2,4 (−0,2; +5,5) | +2,1 (−0,0; +4,4) | +2,3 (−1,4; +5,9) | +1,7 (−1,6; +5,3) | +1,6 (−1,0; +4,0) | 97% / 100% |
| M15 | train | −1,8 (−6,3; +2,9) | −0,9 (−5,1; +3,2) | −2,0 (−4,7; +0,9) | −3,1 (−7,2; +1,2) | −1,8 (−5,8; +1,9) | −2,2 (−5,2; +0,9) | 94% / 100% |
| M15 | holdout | +1,5 (−3,6; +6,6) | +1,7 (−1,9; +5,6) | +2,8 (−1,0; +7,0) | +2,0 (−3,4; +7,2) | +1,5 (−2,8; +5,8) | +2,2 (−1,9; +6,3) | 92% / 100% |
| M30 | train | +1,1 (−3,3; +6,9) | −0,4 (−4,4; +3,8) | −0,8 (−4,7; +3,2) | −0,4 (−3,7; +5,1) | −1,2 (−4,5; +2,3) | −0,7 (−3,5; +2,3) | 91% / 99% |
| M30 | holdout | −0,9 (−5,3; +3,8) | −3,4 (−8,2; +2,3) | −2,2 (−6,5; +2,2) | +1,0 (−3,9; +6,3) | −2,0 (−7,6; +4,0) | −1,3 (−6,2; +2,9) | 85% / 98% |

- Không khung nào có lệch R khác 0. M5 và M15 dương ở holdout nhưng âm ở train; M30 âm ở cả hai.
- "Giữ mức 20 nến" ở M1 nhỉnh hơn nền 1,5–3,2 điểm ở cả hai nửa (mục 6 cho thấy còn nguyên sau khi cân volume), nhưng **không chuyển thành R**: mức giữ lâu hơn một chút, giá không đi ngược xa hơn. Ở M15 / M30 không có cả điều này.

### 4.3 Theo bối cảnh

Lệch so với nền cùng bối cảnh, train / holdout (n = số dấu):

| Luật | Bối cảnh | Nhãn | M1: train / holdout | M5: train / holdout | M15: train / holdout | M30: train / holdout |
|---|---|---|---|---|---|---|
| chuẩn | không bối cảnh | R (a) | −1,0 (n 625) / −1,3 (n 1.376) | −4,7* (n 581) / +4,1 (n 673) | −1,0 (n 393) / +2,9 (n 371) | +0,7 (n 224) / −4,0 (n 210) |
| chuẩn | không bối cảnh | đi 2 lần khoảng dừng | −3,5* (n 518) / −0,7 (n 1.138) | −4,2* (n 508) / +5,2 (n 585) | −2,4 (n 369) / +4,0 (n 348) | +1,0 (n 224) / −5,0 (n 209) |
| chuẩn | cuối đà | R (a) | +6,5 (n 49) / +1,4 (n 206) | −8,6* (n 70) / +2,9 (n 132) | −6,5 (n 73) / +4,5 (n 83) | +7,4 (n 55) / −13,6 (n 48) |
| chuẩn | cuối đà | đi 2 lần khoảng dừng | +8,0 (n 44) / −0,8 (n 165) | −14,2* (n 60) / +2,4 (n 113) | −1,8 (n 68) / +6,3 (n 77) | +4,2 (n 55) / −14,0 (n 48) |
| chuẩn | ủng hộ đà | R (a) | +3,1 (n 158) / −0,9 (n 806) | +5,7 (n 263) / +0,4 (n 598) | +0,4 (n 337) / +0,1 (n 427) | −2,8 (n 262) / −1,3 (n 283) |
| chuẩn | ủng hộ đà | đi 2 lần khoảng dừng | +0,8 (n 135) / +2,6 (n 617) | +2,8 (n 222) / −2,4 (n 513) | −1,2 (n 309) / −1,6 (n 398) | −4,1 (n 262) / +2,2 (n 282) |
| v2 | không bối cảnh | R (a) | −1,0 (n 625) / −1,1 (n 1.376) | −4,9* (n 581) / +4,1 (n 673) | −1,3 (n 393) / +2,3 (n 371) | +0,4 (n 224) / −3,3 (n 210) |
| v2 | không bối cảnh | đi 2 lần khoảng dừng | −3,5* (n 518) / −0,6 (n 1.138) | −4,4* (n 508) / +5,3 (n 585) | −2,3 (n 369) / +3,3 (n 348) | +1,0 (n 224) / −4,2 (n 209) |
| v2 | cuối đà | R (a) | +0,8 (n 1.417) / +0,7 (n 598) | −4,9 (n 95) / +2,1 (n 140) | −5,2 (n 76) / +3,4 (n 88) | +6,3 (n 58) / −8,8 (n 50) |
| v2 | cuối đà | đi 2 lần khoảng dừng | +0,4 (n 1.330) / −0,3 (n 551) | −7,6 (n 84) / +0,5 (n 120) | −2,3 (n 71) / +2,6 (n 81) | +1,4 (n 58) / −12,8 (n 50) |
| v2 | ủng hộ đà | R (a) | +0,2 (n 1.912) / +0,6 (n 1.457) | +5,9* (n 361) / +0,4 (n 689) | +0,5 (n 392) / −1,9 (n 468) | −2,5 (n 305) / −0,7 (n 304) |
| v2 | ủng hộ đà | đi 2 lần khoảng dừng | −2,1 (n 1.778) / +2,3 (n 1.227) | +4,1 (n 306) / −2,5 (n 591) | +0,7 (n 361) / −4,0 (n 436) | −4,5 (n 305) / +1,6 (n 303) |

Khoảng tin cậy của lệch R theo bối cảnh, luật chuẩn:

| Bối cảnh | Phần | M1: số dấu · lệch R (KTC 95%) | M5: số dấu · lệch R (KTC 95%) | M15: số dấu · lệch R (KTC 95%) | M30: số dấu · lệch R (KTC 95%) |
|---|---|---|---|---|---|
| không bối cảnh | train | 625 · −1,0 (−4,1; +2,0) | 581 · −4,7* (−8,2; −1,0) | 393 · −1,0 (−6,5; +4,4) | 224 · +0,7 (−3,6; +5,8) |
| không bối cảnh | holdout | 1.376 · −1,3 (−3,5; +1,2) | 673 · +4,1 (−0,6; +9,1) | 371 · +2,9 (−1,8; +8,4) | 210 · −4,0 (−11,7; +3,2) |
| cuối đà | train | 49 · +6,5 (−3,8; +19,4) | 70 · −8,6* (−15,1; −1,1) | 73 · −6,5 (−16,9; +4,1) | 55 · +7,4 (−5,7; +20,9) |
| cuối đà | holdout | 206 · +1,4 (−3,9; +6,2) | 132 · +2,9 (−4,5; +11,9) | 83 · +4,5 (−7,9; +14,7) | 48 · −13,6 (−28,1; +8,4) |
| ủng hộ đà | train | 158 · +3,1 (−5,3; +11,9) | 263 · +5,7 (−0,2; +12,2) | 337 · +0,4 (−6,8; +6,3) | 262 · −2,8 (−10,3; +4,7) |
| ủng hộ đà | holdout | 806 · −0,9 (−4,3; +2,7) | 598 · +0,4 (−4,2; +5,3) | 427 · +0,1 (−4,9; +5,7) | 283 · −1,3 (−8,9; +6,7) |

- Cuối đà ở M5: train −8,6* nhưng holdout +2,9. Ủng hộ đà ở M5: train +5,7, holdout +0,4. Cuối đà ở M30: train +7,4, holdout −13,6 với 55 và 48 dấu. Không ô nào giữ chiều và giữ độ lớn qua hai nửa.
- Vì vậy **không có đề xuất kiểu "chỉ bật bối cảnh X ở khung Y"**.

### 4.4 A / B / C / D

| Khung | Luật | Phần | Số dấu | A | B | C | D | A+B+C | Nền A+B+C |
|---|---|---|---|---|---|---|---|---|---|
| M1 | chuẩn | train | 832 | 21,3% | 6,5% | 2,5% | 69,7% | 30,3% | 30,4% |
| M1 | chuẩn | holdout | 2.388 | 14,6% | 8,7% | 2,6% | 74,1% | 25,9% | 26,6% |
| M1 | v2 | train | 3.954 | 4,5% | 12,6% | 8,5% | 74,4% | 25,6% | 25,3% |
| M1 | v2 | holdout | 3.431 | 10,2% | 11,5% | 4,5% | 73,9% | 26,1% | 26,4% |
| M5 | chuẩn | train | 914 | 13,7% | 9,3% | 1,4% | 75,6% | 24,4% | 26,5% |
| M5 | chuẩn | holdout | 1.403 | 12,8% | 10,8% | 2,6% | 73,8% | 26,2% | 23,2% |
| M5 | v2 | train | 1.037 | 12,1% | 11,0% | 2,0% | 74,9% | 25,1% | 25,7% |
| M5 | v2 | holdout | 1.502 | 11,9% | 11,5% | 2,5% | 74,2% | 25,8% | 23,2% |
| M15 | chuẩn | train | 803 | 12,0% | 10,7% | 1,7% | 75,6% | 24,4% | 25,0% |
| M15 | chuẩn | holdout | 881 | 10,0% | 10,7% | 3,4% | 75,9% | 24,1% | 22,1% |
| M15 | v2 | train | 861 | 11,1% | 11,7% | 1,6% | 75,5% | 24,5% | 25,1% |
| M15 | v2 | holdout | 927 | 9,5% | 10,5% | 3,2% | 76,8% | 23,2% | 22,6% |
| M30 | chuẩn | train | 541 | 10,2% | 11,8% | 2,6% | 75,4% | 24,6% | 24,9% |
| M30 | chuẩn | holdout | 541 | 7,6% | 10,2% | 2,4% | 79,9% | 20,1% | 22,5% |
| M30 | v2 | train | 587 | 9,4% | 12,4% | 2,4% | 75,8% | 24,2% | 24,6% |
| M30 | v2 | holdout | 564 | 7,3% | 10,5% | 2,3% | 80,0% | 20,0% | 21,8% |

Khoảng 3/4 số dấu là D ở mọi khung (M30 holdout 80%). Khung lớn không làm nhóm có giá trị to ra.

## 5. Dấu khung lớn có tốt hơn dấu M1 không

Luật chuẩn, cả 52 ngày, chấm trên đường giá M1 trong 600 phút:

| Khung | Đi 1 lần khoảng dừng: dấu / nền · lệch | Đi 2 lần | Đi 4 lần | Kỳ vọng 1:2 (dấu / nền, đơn vị khoảng dừng) | Kỳ vọng 1:4 | Chưa ngã ngũ sau 600 phút | Số dấu |
|---|---|---|---|---|---|---|---|
| M1 | 46,0 / 46,1 · −0,0 (−1,8; +1,9) | 32,1 / 32,5 · −0,4 (−2,0; +1,1) | 20,4 / 20,3 · +0,0 (−1,5; +1,6) | −0,04 / −0,03 | +0,02 / +0,01 | 0,0% | 2.617 |
| M5 | 47,4 / 48,0 · −0,6 (−3,4; +1,6) | 32,7 / 32,9 · −0,2 (−3,1; +2,0) | 19,9 / 20,1 · −0,1 (−2,6; +2,0) | −0,02 / −0,01 | −0,01 / +0,00 | 0,2% | 2.001 |
| M15 | 48,4 / 49,3 · −1,0 (−3,8; +1,7) | 33,1 / 33,1 · +0,0 (−3,1; +2,9) | 19,9 / 18,5 · +1,4 (−1,3; +4,1) | −0,01 / −0,01 | −0,01 / −0,07 | 1,4% | 1.569 |
| M30 | 47,1 / 49,8 · −2,6 (−5,8; +0,7) | 32,6 / 33,7 · −1,0 (−4,2; +2,3) | 17,4 / 16,8 · +0,6 (−2,1; +3,2) | −0,02 / +0,01 | −0,13 / −0,16 | 3,4% | 1.080 |

- Tỉ lệ đạt 1 lần / 2 lần / 4 lần khoảng dừng của dấu sát mức ngẫu nhiên (50 / 33,3 / 20%) ở cả bốn khung, và bằng nền.
- Kỳ vọng tính bằng đơn vị khoảng dừng, chưa trừ phí và trượt giá: quanh 0 ở mọi khung. Dấu M30 không tốt hơn dấu M1; nó chỉ là cùng một ván cược với khoảng dừng lớn gấp hơn hai lần.
- Tỉ lệ R tuyệt đối giảm dần theo khung (M1 26,8% → M30 22,1%) nhưng nền cũng giảm đúng như vậy (dấu khung lớn đóng cửa gần mức hơn tính theo atr), nên không đọc được gì từ con số tuyệt đối.

## 6. Kiểm nền: hiệu ứng "mức M30 bị quét sớm hơn" là do volume

Dấu đòi volume nến ≥ 0,80 nền volume; nền gốc thì không. Ở khung lớn atr lấy trên 20 nến = 5–10 giờ, lẫn cả giờ vắng, nên nến sôi động được theo sau bởi giá chạy nhanh hơn atr (quét mức sớm hơn **và** chạm đích sớm hơn). Thêm điều kiện volume cho nền (lệch train / holdout, luật chuẩn, khoá thô):

| Nhãn | Nền | M1: train / holdout | M5: train / holdout | M15: train / holdout | M30: train / holdout |
|---|---|---|---|---|---|
| Giữ mức 5 nến | nền gốc | +1,3 / +0,0 | −1,2 / +0,3 | −1,6 / −0,9 | +0,8 / −7,2* |
| Giữ mức 5 nến | nền cùng điều kiện volume | +2,1 / +1,0 | +0,2 / +2,7 | −0,2 / +1,4 | +3,1 / −1,2 |
| Giữ mức 5 nến | + cùng biên độ nến, cùng phiên | +2,4 / +1,4 | +0,3 / +3,6* | −1,3 / +3,3 | +2,7 / −1,8 |
| Giữ mức 20 nến | nền gốc | +3,4* / +1,4 | −0,1 / +1,8 | −0,9 / −0,1 | −1,8 / −5,5* |
| Giữ mức 20 nến | nền cùng điều kiện volume | +3,9* / +1,9 | +0,7 / +3,3* | −0,7 / +2,2 | −0,4 / −0,8 |
| Giữ mức 20 nến | + cùng biên độ nến, cùng phiên | +4,2* / +1,8 | +0,2 / +3,0 | −1,8 / +2,6 | −1,4 / −2,9 |
| Giữ mức 100 phút | nền gốc | +2,4* / +1,6 | −0,1 / +1,8 | −0,7 / −0,8 | +0,4 / −7,2* |
| Giữ mức 100 phút | nền cùng điều kiện volume | +2,5* / +1,7 | +0,7 / +3,3* | +0,6 / +2,3 | +2,7 / −1,3 |
| Giữ mức 100 phút | + cùng biên độ nến, cùng phiên | +2,5* / +1,5 | +0,2 / +3,0 | −0,4 / +4,1 | +3,0 / +0,0 |
| R (a) | nền gốc | +0,2 / −0,9 | −2,0 / +2,4 | −0,9 / +1,7 | −0,4 / −3,4 |
| R (a) | nền cùng điều kiện volume | −0,0 / −1,2 | −2,5 / +2,7 | −1,0 / +2,2 | +0,6 / −0,3 |
| R (a) | + cùng biên độ nến, cùng phiên | +0,4 / −0,8 | −2,7 / +2,3 | −1,1 / +2,2 | +0,9 / −1,3 |
| R, 100 phút | nền gốc | +0,4 / −0,3 | −2,1 / +2,6 | +0,9 / +3,3* | +2,6* / +3,3 |
| R, 100 phút | nền cùng điều kiện volume | +0,3 / −0,4 | −2,7 / +2,9* | −0,3 / +2,7 | +1,6 / +3,7 |
| R, 100 phút | + cùng biên độ nến, cùng phiên | +0,7 / −0,0 | −3,0 / +2,5 | −0,9 / +1,3 | +1,7 / +3,5 |
| Đi 2 lần khoảng dừng | nền gốc | −1,9 / +0,3 | −3,0 / +1,7 | −1,8 / +1,5 | −1,2 / −2,0 |
| Đi 2 lần khoảng dừng | nền cùng điều kiện volume | −1,9 / +0,6 | −3,3 / +2,4 | −2,3 / +3,1 | −0,7 / +2,5 |
| Đi 2 lần khoảng dừng | + cùng biên độ nến, cùng phiên | −1,3 / +0,8 | −3,5 / +2,4 | −3,4 / +3,2 | −1,0 / +1,8 |
| Đối xứng 2 atr | nền gốc | +0,2 / −1,0 | −0,8 / +3,6 | −3,4 / −0,2 | −2,5 / −3,3 |
| Đối xứng 2 atr | nền cùng điều kiện volume | +0,2 / −1,2 | −1,1 / +3,5 | −4,2 / −0,2 | −2,5 / −5,7 |
| Đối xứng 2 atr | + cùng biên độ nến, cùng phiên | +0,5 / −1,1 | −1,2 / +3,7 | −5,8 / +2,8 | −2,7 / +0,6 |

- M30, giữ mức 5 nến: −7,2* ở holdout với nền gốc → −1,2 khi nền cùng điều kiện volume. Giữ mức 20 nến: −5,5* → −0,8. "R trong 100 phút" +2,6* / +3,3 → +1,6 / +3,7, khoảng tin cậy chứa 0.
- Sau khi cân volume, R, đi 2 lần khoảng dừng và phép thử đối xứng vẫn bằng nền ở mọi khung.
- M1 và M5: mức của dấu giữ được lâu hơn nền 2–4 điểm (M1 train +3,9*, holdout +1,9; M5 +0,7 / +3,3*). Đây là khác biệt duy nhất cùng chiều ở hai nửa, nhỏ, và chỉ ở "giữ mức", không ở R.

## 7. Đặc điểm chung của nhóm có giá trị, theo khung

Mô hình cây (cấu hình như `e2_model.py`; lá tối thiểu 200 phía nến ở M1 / M5, 60 ở M15, 30 ở M30). Tập: mọi phía nến chấm được có râu ≥ 1 hàng. Học 60% đầu, chấm 40% cuối.

| Khung | Phía nến để học | Phía nến để chấm | Số ngày chấm | Tỉ lệ R |
|---|---|---|---|---|
| M1 | 58.580 | 44.920 | 22 | 19,6% |
| M5 | 14.595 | 10.153 | 22 | 18,1% |
| M15 | 5.024 | 3.398 | 22 | 17,3% |
| M30 | 2.431 | 1.637 | 22 | 17,2% |

Footprint (17 cột như cũ): Ask / Bid 6 hàng sát cực trị ÷ nền, max 2 / 3 / 4 hàng, tổng 3 hàng, phe đối diện, so với volume trung bình hàng của chính nến, số hàng râu, số hàng nến, volume nến ÷ nền, delta nến, delta 3 nến trước. **Footprint mở rộng** (thêm 17 cột cho nến nhiều hàng): hàng 7–12 sát cực trị, tổng 12 hàng của hai phe, số hàng mỏng liền từ cực trị, số hàng liền không có lệnh chủ động, vị trí POC trong nến, phần volume và delta ở 1/4 nến sát cực trị, phần volume và delta nằm trong râu. **Footprint thuần** = bộ mở rộng bỏ 4 cột thay thế cho hình dạng nến (số hàng râu, số hàng nến, volume nến, delta nến).

**AUC dự báo R trên holdout** (dòng đầu: khoảng tin cậy của AUC; các dòng sau: khoảng tin cậy của chênh lệch so với "chỉ hình dạng nến")

| Đặc trưng đưa vào | M1 | M5 | M15 | M30 |
|---|---|---|---|---|
| Chỉ hình dạng nến | 0,677 (0,671; 0,683) | 0,699 (0,688; 0,710) | 0,698 (0,672; 0,723) | 0,685 (0,658; 0,713) |
| + bối cảnh | 0,676 (−0,002; +0,000) | 0,692 (−0,012; −0,002) | 0,685 (−0,034; +0,009) | 0,649 (−0,071; +0,006) |
| + footprint | 0,676 (−0,002; +0,000) | 0,698 (−0,004; +0,002) | 0,697 (−0,013; +0,012) | 0,669 (−0,040; +0,007) |
| Hình dạng + bối cảnh + footprint | 0,676 (−0,002; +0,000) | 0,696 (−0,008; +0,002) | 0,681 (−0,034; +0,000) | 0,644 (−0,075; −0,005) |
| Chỉ footprint | 0,626 (−0,056; −0,046) | 0,643 (−0,069; −0,042) | 0,638 (−0,079; −0,042) | 0,589 (−0,131; −0,057) |
| Hình dạng + footprint mở rộng | 0,676 (−0,002; +0,001) | 0,698 (−0,003; +0,002) | 0,697 (−0,012; +0,012) | 0,673 (−0,045; +0,018) |
| Tất cả + footprint mở rộng | 0,676 (−0,002; +0,000) | 0,697 (−0,007; +0,002) | 0,689 (−0,025; +0,008) | 0,649 (−0,074; +0,003) |
| Chỉ footprint mở rộng | 0,629 (−0,052; −0,044) | 0,650 (−0,057; −0,039) | 0,633 (−0,083; −0,046) | 0,612 (−0,128; −0,030) |
| Chỉ footprint thuần | 0,602 (−0,079; −0,070) | 0,605 (−0,107; −0,082) | 0,590 (−0,134; −0,083) | 0,595 (−0,127; −0,059) |

**AUC phép thử đối xứng** (đi ngược 2 atr trước khi đi tiếp 2 atr, nền 50%; trong ngoặc: khoảng tin cậy của AUC)

| Đặc trưng đưa vào | M1 | M5 | M15 | M30 |
|---|---|---|---|---|
| Chỉ hình dạng nến | 0,498 (0,494; 0,502) | 0,501 (0,493; 0,508) | 0,510 (0,488; 0,532) | 0,464 (0,430; 0,498) |
| + bối cảnh | 0,497 (0,487; 0,506) | 0,507 (0,477; 0,538) | 0,528 (0,470; 0,582) | 0,435 (0,364; 0,524) |
| + footprint | 0,499 (0,495; 0,502) | 0,513 (0,502; 0,525) | 0,492 (0,474; 0,508) | 0,496 (0,471; 0,523) |
| Hình dạng + bối cảnh + footprint | 0,495 (0,486; 0,504) | 0,518 (0,485; 0,553) | 0,503 (0,454; 0,547) | 0,440 (0,366; 0,521) |
| Chỉ footprint | 0,497 (0,493; 0,502) | 0,499 (0,488; 0,511) | 0,493 (0,474; 0,510) | 0,501 (0,462; 0,536) |
| Hình dạng + footprint mở rộng | 0,502 (0,498; 0,506) | 0,505 (0,492; 0,516) | 0,486 (0,468; 0,506) | 0,510 (0,477; 0,543) |
| Tất cả + footprint mở rộng | 0,495 (0,485; 0,503) | 0,510 (0,484; 0,540) | 0,506 (0,457; 0,553) | 0,458 (0,372; 0,547) |
| Chỉ footprint mở rộng | 0,499 (0,494; 0,504) | 0,504 (0,494; 0,515) | 0,489 (0,470; 0,512) | 0,531 (0,485; 0,572) |
| Chỉ footprint thuần | 0,499 (0,494; 0,505) | 0,500 (0,489; 0,511) | 0,503 (0,482; 0,527) | 0,534 (0,491; 0,576) |

**AUC dự báo "đi 2 lần khoảng dừng"** (trong ngoặc: khoảng tin cậy của AUC)

| Đặc trưng đưa vào | M1 | M5 | M15 | M30 |
|---|---|---|---|---|
| Chỉ hình dạng nến | 0,555 (0,549; 0,561) | 0,521 (0,511; 0,533) | 0,506 (0,485; 0,527) | 0,525 (0,491; 0,556) |
| + bối cảnh | 0,556 (0,549; 0,564) | 0,527 (0,517; 0,538) | 0,533 (0,513; 0,556) | 0,520 (0,492; 0,550) |
| + footprint | 0,550 (0,544; 0,557) | 0,521 (0,510; 0,533) | 0,523 (0,504; 0,541) | 0,506 (0,481; 0,536) |
| Hình dạng + bối cảnh + footprint | 0,556 (0,549; 0,564) | 0,531 (0,518; 0,544) | 0,524 (0,506; 0,545) | 0,509 (0,487; 0,532) |
| Chỉ footprint | 0,534 (0,529; 0,539) | 0,511 (0,500; 0,524) | 0,524 (0,502; 0,549) | 0,511 (0,490; 0,533) |
| Hình dạng + footprint mở rộng | 0,551 (0,547; 0,556) | 0,519 (0,511; 0,528) | 0,510 (0,494; 0,529) | 0,521 (0,502; 0,542) |
| Tất cả + footprint mở rộng | 0,554 (0,547; 0,561) | 0,530 (0,518; 0,544) | 0,527 (0,509; 0,549) | 0,516 (0,495; 0,533) |
| Chỉ footprint mở rộng | 0,532 (0,528; 0,536) | 0,514 (0,503; 0,526) | 0,506 (0,488; 0,525) | 0,506 (0,487; 0,524) |
| Chỉ footprint thuần | 0,530 (0,526; 0,534) | 0,516 (0,506; 0,528) | 0,515 (0,495; 0,539) | 0,510 (0,485; 0,535) |

**Chiều ngược để kiểm** (học 40% cuối, chấm 60% đầu; AUC và khoảng tin cậy)

| Mục tiêu | Đặc trưng | M1 | M5 | M15 | M30 |
|---|---|---|---|---|---|
| R | Chỉ hình dạng nến | 0,665 (0,659; 0,671) | 0,691 (0,680; 0,702) | 0,677 (0,659; 0,697) | 0,673 (0,645; 0,700) |
| R | Hình dạng + footprint mở rộng | 0,666 (0,659; 0,671) | 0,692 (0,681; 0,702) | 0,670 (0,651; 0,691) | 0,668 (0,634; 0,695) |
| R | Tất cả + footprint mở rộng | 0,665 (0,659; 0,671) | 0,693 (0,684; 0,701) | 0,661 (0,641; 0,684) | 0,643 (0,605; 0,680) |
| R | Chỉ footprint thuần | 0,596 (0,589; 0,604) | 0,600 (0,589; 0,611) | 0,575 (0,553; 0,600) | 0,575 (0,552; 0,599) |
| đối xứng | Chỉ hình dạng nến | 0,504 (0,500; 0,510) | 0,495 (0,482; 0,508) | 0,508 (0,492; 0,528) | 0,484 (0,456; 0,515) |
| đối xứng | Hình dạng + footprint mở rộng | 0,498 (0,494; 0,503) | 0,508 (0,494; 0,521) | 0,493 (0,478; 0,514) | 0,509 (0,477; 0,539) |
| đối xứng | Tất cả + footprint mở rộng | 0,499 (0,487; 0,513) | 0,516 (0,493; 0,534) | 0,505 (0,468; 0,545) | 0,456 (0,406; 0,513) |
| đối xứng | Chỉ footprint thuần | 0,502 (0,497; 0,506) | 0,503 (0,491; 0,515) | 0,499 (0,484; 0,519) | 0,527 (0,500; 0,554) |
| RR2 | Chỉ hình dạng nến | 0,537 (0,530; 0,545) | 0,517 (0,504; 0,529) | 0,500 (0,482; 0,518) | 0,512 (0,492; 0,531) |
| RR2 | Hình dạng + footprint mở rộng | 0,534 (0,526; 0,543) | 0,520 (0,510; 0,530) | 0,505 (0,486; 0,524) | 0,504 (0,484; 0,522) |
| RR2 | Tất cả + footprint mở rộng | 0,536 (0,527; 0,544) | 0,519 (0,510; 0,528) | 0,518 (0,497; 0,536) | 0,498 (0,469; 0,528) |
| RR2 | Chỉ footprint thuần | 0,525 (0,518; 0,531) | 0,512 (0,503; 0,519) | 0,520 (0,502; 0,536) | 0,516 (0,493; 0,534) |

**Đặc trưng quan trọng nhất** (AUC giảm khi xáo cột trên holdout)

| Khung | R, mô hình tất cả | R, mô hình chỉ footprint mở rộng | RR2, mô hình tất cả |
|---|---|---|---|
| M1 | dstop 0,169, rng 0,001, run50 0,000, vrel 0,000, gap5 0,000 | vrel 0,062, dlt 0,038, vw 0,032, wrows 0,007, sum12 0,007 | dstop 0,051, gap50 0,001, nrows 0,001, tr20 0,001, body 0,001 |
| M5 | dstop 0,179, run10 0,001, s4 0,001, wick 0,001, gap50 0,001 | dlt 0,054, vrel 0,050, vw 0,030, wrows 0,007, sum12 0,004 | dstop 0,027, gap50 0,004, wick 0,004, max4 0,003, gap5 0,002 |
| M15 | dstop 0,148, wick 0,004, rng 0,004, s9 0,003, vrel 0,002 | dlt 0,040, vrel 0,029, wrows 0,024, vw 0,019, nrows 0,006 | gap20 0,014, dstop 0,007, dq 0,007, op3 0,006, run50 0,005 |
| M30 | dstop 0,133, wick 0,009, s9 0,005, gap20 0,003, tr10 0,003 | vrel 0,021, nrows 0,020, vw 0,020, dlt 0,017, wrows 0,009 | op3 0,013, s10 0,007, s4 0,006, dw 0,005, gap5 0,005 |

- **Hình dạng nến dự báo R như nhau ở mọi khung** (AUC 0,68–0,70), và gần như toàn bộ đến từ `dstop` (xáo cột này AUC giảm 0,13–0,18; cột đứng thứ hai giảm dưới 0,01).
- **Thêm footprint không tăng AUC ở khung nào**: chênh lệch từ −0,001 (M1, M5, M15) đến −0,012 / −0,016 (M30), không khoảng tin cậy nào nằm trên 0. Bộ footprint mở rộng cho nến nhiều hàng cũng vậy. Ở M30 thêm cột còn làm kém đi (mô hình tất cả: −0,041*), vì 2.500 phía nến để học không đủ cho 37–54 cột.
- **Chỉ footprint** đạt 0,59–0,65, nhờ các cột thay thế hình dạng nến (volume nến, delta nến, số hàng râu, phần volume trong râu). Bỏ các cột đó (footprint thuần) còn 0,59–0,61 ở mọi khung.
- **Hướng đi thuần** (phép thử đối xứng): 0,43–0,53 ở mọi khung, mọi nhóm đặc trưng. Chỉ hai ô có khoảng tin cậy không chứa 0,5: M5 "+ footprint" 0,513 (0,502; 0,525), không lặp lại ở bộ mở rộng (0,505) hay ở chiều ngược; và M30 "chỉ hình dạng nến" 0,464, lệch **xuống dưới** 0,5. Riêng "chỉ footprint thuần" ở M30 đạt 0,534 (0,491; 0,576) chiều thuận và 0,527 (0,500; 0,554) chiều ngược; đây là ô duy nhất nhỉnh trên 0,5 ở cả hai chiều, cận dưới chạm 0,5, và khi ghép với hình dạng nến thì còn 0,51. Với 1.294 phía nến chấm, chưa đủ để gọi là thật; đáng đo lại khi có thêm dữ liệu M30.
- **Đi 2 lần khoảng dừng**: AUC 0,51–0,56. M1 cao nhất (0,555) và cũng đến từ `dstop` (khoảng dừng rất ngắn thì khó đạt 2 lần hơn); khung lớn về sát 0,5.
- Đặc trưng quan trọng nhất **không đổi theo khung**: `dstop`. Trong mô hình chỉ footprint, thứ tự đổi nhẹ (M1: volume nến; M5, M15: delta nến; M30: volume nến và số hàng nến) nhưng đều là cột mô tả cả nến, không phải các hàng sát cực trị.

**Trong chính các dấu chuẩn: AUC một biến, nhóm A / B / C so với D** (0,5 = không phân biệt)

| Đặc trưng | M1: train / holdout | M5: train / holdout | M15: train / holdout | M30: train / holdout |
|---|---|---|---|---|
| dstop | 0,68 / 0,68 | 0,66 / 0,70 | 0,67 / 0,70 | 0,68 / 0,72 |
| body | 0,38 / 0,35 | 0,39 / 0,33 | 0,39 / 0,36 | 0,37 / 0,34 |
| rng | 0,64 / 0,62 | 0,57 / 0,59 | 0,60 / 0,59 | 0,58 / 0,61 |
| wick | 0,58 / 0,55 | 0,57 / 0,58 | 0,61 / 0,60 | 0,57 / 0,57 |
| vrel | 0,59 / 0,58 | 0,54 / 0,60 | 0,56 / 0,55 | 0,55 / 0,60 |
| dlt | 0,46 / 0,42 | 0,43 / 0,42 | 0,44 / 0,42 | 0,42 / 0,42 |
| tr5 | 0,44 / 0,42 | 0,45 / 0,45 | 0,44 / 0,43 | 0,43 / 0,44 |
| run20 | 0,56 / 0,52 | 0,53 / 0,53 | 0,50 / 0,56 | 0,48 / 0,57 |
| s0 | 0,56 / 0,50 | 0,49 / 0,51 | 0,51 / 0,50 | 0,52 / 0,46 |
| max3 | 0,49 / 0,48 | 0,50 / 0,47 | 0,48 / 0,51 | 0,49 / 0,44 |
| sum12 | 0,43 / 0,43 | 0,47 / 0,46 | 0,46 / 0,47 | 0,45 / 0,41 |
| op12 | 0,47 / 0,46 | 0,48 / 0,50 | 0,47 / 0,48 | 0,47 / 0,42 |
| thin | 0,56 / 0,57 | 0,52 / 0,55 | 0,53 / 0,50 | 0,53 / 0,54 |
| pocpos | 0,56 / 0,55 | 0,51 / 0,52 | 0,52 / 0,55 | 0,56 / 0,52 |
| vq | 0,49 / 0,47 | 0,50 / 0,47 | 0,51 / 0,53 | 0,48 / 0,48 |
| dq | 0,47 / 0,46 | 0,47 / 0,45 | 0,47 / 0,45 | 0,46 / 0,41 |
| vw | 0,50 / 0,49 | 0,53 / 0,52 | 0,56 / 0,55 | 0,53 / 0,49 |
| dw | 0,51 / 0,49 | 0,46 / 0,46 | 0,47 / 0,44 | 0,49 / 0,47 |

**Trong chính các dấu chuẩn: AUC một biến với "đi 2 lần khoảng dừng"** (thước không phụ thuộc độ dài râu)

| Đặc trưng | M1: train / holdout | M5: train / holdout | M15: train / holdout | M30: train / holdout |
|---|---|---|---|---|
| dstop | 0,56 / 0,55 | 0,49 / 0,53 | 0,50 / 0,49 | 0,47 / 0,46 |
| body | 0,48 / 0,46 | 0,52 / 0,47 | 0,52 / 0,51 | 0,54 / 0,52 |
| rng | 0,55 / 0,52 | 0,47 / 0,49 | 0,49 / 0,47 | 0,43 / 0,46 |
| wick | 0,55 / 0,51 | 0,52 / 0,51 | 0,53 / 0,49 | 0,51 / 0,46 |
| vrel | 0,52 / 0,52 | 0,49 / 0,52 | 0,53 / 0,48 | 0,47 / 0,45 |
| dlt | 0,51 / 0,49 | 0,51 / 0,49 | 0,51 / 0,50 | 0,47 / 0,49 |
| tr5 | 0,48 / 0,45 | 0,50 / 0,52 | 0,51 / 0,49 | 0,52 / 0,51 |
| run20 | 0,53 / 0,49 | 0,49 / 0,50 | 0,48 / 0,49 | 0,46 / 0,51 |
| s0 | 0,56 / 0,49 | 0,49 / 0,54 | 0,47 / 0,49 | 0,49 / 0,54 |
| max3 | 0,52 / 0,48 | 0,49 / 0,53 | 0,47 / 0,55 | 0,49 / 0,50 |
| sum12 | 0,47 / 0,49 | 0,53 / 0,54 | 0,52 / 0,53 | 0,52 / 0,48 |
| op12 | 0,47 / 0,49 | 0,52 / 0,55 | 0,53 / 0,53 | 0,53 / 0,48 |
| thin | 0,51 / 0,54 | 0,50 / 0,51 | 0,47 / 0,45 | 0,49 / 0,47 |
| pocpos | 0,53 / 0,51 | 0,52 / 0,48 | 0,49 / 0,48 | 0,48 / 0,51 |
| vq | 0,49 / 0,48 | 0,49 / 0,50 | 0,48 / 0,53 | 0,49 / 0,49 |
| dq | 0,50 / 0,47 | 0,53 / 0,48 | 0,52 / 0,54 | 0,55 / 0,49 |
| vw | 0,52 / 0,49 | 0,53 / 0,52 | 0,52 / 0,51 | 0,54 / 0,48 |
| dw | 0,52 / 0,48 | 0,49 / 0,47 | 0,52 / 0,52 | 0,50 / 0,51 |

- Dấu A / B / C khác D ở đúng một chỗ, giống nhau ở cả bốn khung: `dstop` lớn (0,66–0,72), kéo theo thân nến ngược chiều (`body` 0,33–0,39) và biên độ lớn. Tức nến dấu đã tự đóng cửa xa mức.
- Các cột footprint sát cực trị (`s0`, `max3`, tổng 12 hàng, số hàng mỏng, vị trí POC, volume và delta trong râu) nằm trong 0,41–0,58 và không giữ chiều qua hai nửa ở khung lớn.
- Với thước không phụ thuộc râu, không còn đặc trưng nào tách được: mọi ô trong 0,43–0,56, khung lớn dao động quanh 0,5 theo cả hai phía.

## 8. Độ nhạy

### 8.1 Đổi nhãn

Luật chuẩn. Ô ghi: tỉ lệ của dấu (%) → lệch so với nền, train / holdout.

| Nhãn | M1: train / holdout | M5: train / holdout | M15: train / holdout | M30: train / holdout |
|---|---|---|---|---|
| X 1, K 20 nến | 45 → −1,2 / 40 → −0,4 | 40 → −2,1 / 38 → +0,4 | 38 → −2,1 / 35 → −0,6 | 38 → +1,6 / 32 → −5,4 |
| X 2, K 10 | 27 → −0,0 / 22 → −0,6 | 20 → −3,1 / 23 → +3,7* | 21 → −0,2 / 20 → +2,5 | 21 → +1,0 / 17 → −2,6 |
| X 2, K 20 (mặc định) | 30 → −0,3 / 26 → −0,7 | 24 → −3,0 / 26 → +2,6 | 24 → −0,9 / 24 → +1,7 | 24 → −0,4 / 20 → −3,4 |
| X 2, K 60 | 31 → −0,1 / 27 → −0,0 | 26 → −2,6 / 28 → +3,7* | 25 → −0,5 / 25 → +2,3 | 26 → +0,3 / 22 → −3,7 |
| X 3, K 20 | 21 → +0,8 / 18 → −0,2 | 15 → −2,7 / 18 → +2,5 | 17 → −0,5 / 16 → +1,6 | 16 → −1,6 / 13 → −3,4 |
| X 2, 20 nến, chấm trên M1 | 30 → −0,3 / 26 → −0,7 | 24 → −3,1 / 26 → +2,8 | 25 → −0,7 / 24 → +1,8 | 25 → −0,3 / 21 → −2,8 |
| X 2, 100 phút | 32 → +0,0 / 27 → −0,0 | 24 → −3,1 / 26 → +2,8 | 18 → +0,9 / 18 → +3,3* | 13 → +2,6* / 12 → +3,3 |
| X 2, 600 phút | 32 → +0,4 / 28 → +0,1 | 26 → −2,7 / 28 → +3,7 | 26 → +0,1 / 26 → +2,8 | 25 → −0,3 / 21 → −2,8 |
| X 1, 600 phút | 45 → −1,1 / 41 → −0,3 | 40 → −2,7 / 39 → +1,0 | 39 → −1,1 / 36 → +0,0 | 39 → +1,5 / 33 → −4,8 |
| X 3, 600 phút | 25 → +0,9 / 22 → +0,9 | 19 → −2,3 / 21 → +2,2 | 19 → −0,4 / 17 → +1,3 | 16 → −1,6 / 14 → −2,8 |
| đối xứng 2 atr (nền 50%) | 50 → +0,5 / 49 → −0,9 | 50 → −1,4 / 53 → +4,0 | 48 → −3,4 / 52 → −0,2 | 50 → −2,5 / 50 → −3,3 |
| giữ mức 5 nến | 46 → +0,9 / 40 → +0,3 | 39 → −2,2 / 37 → +1,0 | 37 → −1,6 / 34 → −0,9 | 38 → +0,8 / 30 → −7,2* |
| giữ mức 20 nến | 28 → +3,2 / 22 → +1,5 | 21 → −1,0 / 22 → +2,4 | 21 → −0,9 / 19 → −0,1 | 20 → −1,8 / 14 → −5,5* |
| giữ mức 60 nến | 17 → +2,5* / 14 → +1,4 | 14 → +0,4 / 14 → +2,0 | 11 → −0,0 / 10 → −1,8 | 10 → −2,2 / 8 → −4,7 |
| giữ mức 100 phút | 14 → +2,0 / 11 → +1,6 | 21 → −1,0 / 22 → +2,4 | 34 → −0,7 / 31 → −0,8 | 44 → +0,4 / 35 → −7,2* |
| giữ mức 600 phút | 6 → +0,9 / 6 → +1,6 | 10 → −1,4 / 10 → +1,3 | 15 → +0,0 / 12 → −1,2 | 20 → −1,8 / 14 → −5,5* |

Ô có dấu * không lặp lại ở nửa kia. Ba nhóm cùng chiều ở hai nửa: "giữ mức" ở M1 (dương nhẹ), "giữ mức" ở M30 (âm) và "X 2, 100 phút" ở M15 / M30 (dương); hai nhóm sau mất đi khi nền cùng điều kiện volume (mục 6).

### 8.2 Đổi số nến nền N ở M15, M30

| Khung | Số nến nền N | Dấu chuẩn / nến (giờ Mỹ / ngoài giờ) | Trùng với dấu đang dùng | Lệch R: train / holdout | Lệch giữ mức 20 nến | Lệch RR2 |
|---|---|---|---|---|---|---|
| M15 | 5 | 0,407 (0,55 / 0,33) | 84% | −0,7 / +0,2 | −0,0 / +0,6 | −0,3 / +1,4 |
| M15 | 8 (đang dùng) | 0,379 (0,50 / 0,32) | 100% | −0,9 / +1,7 | −0,9 / −0,1 | −1,8 / +1,5 |
| M15 | 20 | 0,293 (0,38 / 0,25) | 59% | −2,7 / −0,4 | −2,4 / −2,8 | −3,4 / +1,6 |
| M30 | 5 (đang dùng) | 0,523 (0,62 / 0,47) | 100% | −0,4 / −3,4 | −1,8 / −5,5* | −1,2 / −2,0 |
| M30 | 10 | 0,445 (0,54 / 0,39) | 67% | +0,4 / −1,1 | −3,5 / −5,9 | −1,5 / −0,9 |
| M30 | 20 | 0,376 (0,59 / 0,27) | 51% | −1,7 / −2,2 | −3,4 / −6,5* | −3,1 / −3,4 |

- N dài hơn → ít dấu hơn và lệch hẳn về giờ Mỹ (M30, N 20: 0,59 dấu/nến giờ Mỹ, 0,27 ngoài giờ; N 5: 0,62 và 0,47). Đây chính là lý do ngày 24/11 đã co nền theo khung.
- Đổi N thay 15–49% số dấu nhưng không làm dấu hơn nền. M30 với N 20 còn kém nền ở giữ mức (−3,4 / −6,5*) và đi 2 lần khoảng dừng (−3,1 / −3,4).

### 8.3 Soi sâu hơn / khắt khe hơn ở nến nhiều hàng

Mọi biến thể giữ volume nến ≥ 0,80 nền và râu ≥ 2 hàng; nền đã cùng điều kiện volume (`t8_gradient.py`, bảng đầy đủ ở `out_t8_gradient.csv`). Lệch R, train / holdout:

| Biến thể | M1: train / holdout | M5: train / holdout | M15: train / holdout | M30: train / holdout |
|---|---|---|---|---|
| chuẩn: 3 hàng ≤ 0,35 | −0,0 (n 832) / −1,2 (n 2.388) | −2,5 (n 914) / +2,7 (n 1.403) | −1,0 (n 803) / +2,2 (n 881) | +0,6 (n 541) / −0,3 (n 541) |
| 6 hàng ≤ 0,35 | +3,0 (n 146) / −0,4 (n 554) | −2,5 (n 198) / +1,8 (n 379) | −2,0 (n 183) / −3,8 (n 292) | −2,5 (n 172) / −4,0 (n 235) |
| 9 hàng ≤ 0,35 | −4,6 (n 44) / +0,3 (n 210) | −11,9 (n 64) / +4,1 (n 172) | −9,7 (n 69) / −0,9 (n 156) | −10,6 (n 77) / −1,9 (n 122) |
| 12 hàng ≤ 0,35 | – / −0,8 (n 86) | – / +1,2 (n 80) | −4,4 (n 36) / −5,0 (n 85) | −6,1 (n 39) / −4,6 (n 77) |
| 3 hàng ≤ 0,10 | – / +8,0* (n 108) | −11,5 (n 30) / +3,3 (n 95) | +5,8 (n 36) / −4,7 (n 103) | −7,2 (n 36) / −0,7 (n 76) |
| chuẩn + râu ≥ 1/3 nến | +1,3 (n 296) / −2,0 (n 853) | −0,1 (n 315) / +3,2 (n 452) | +2,8 (n 287) / +4,2 (n 289) | −1,5 (n 194) / +1,6 (n 180) |
| chuẩn + delta trong râu ngược phe | +0,9 (n 227) / −0,5 (n 615) | −1,4 (n 153) / +3,8 (n 279) | +0,7 (n 125) / +8,4* (n 171) | −3,6 (n 88) / +3,9 (n 109) |
| chuẩn + là đỉnh / đáy 20 nến | +5,1 (n 58) / +2,5 (n 252) | −6,4 (n 89) / +3,2 (n 163) | −4,3 (n 93) / +1,2 (n 102) | +0,5 (n 71) / −10,0 (n 60) |

- Ở M15 / M30, đòi vùng mỏng sâu 6–12 hàng (48–96 tick) cho R **thấp hơn** nền ở cả hai nửa (9 hàng: M15 −9,7 / −0,9; M30 −10,6 / −1,9), không cao hơn. Khoảng tin cậy rộng (36–235 dấu), nên chỉ nói được là không có lợi.
- Ở M1 / M5, vùng mỏng sâu hơn làm mức giữ lâu hơn (6 hàng, giữ mức 20 nến: M1 +6,4 / +6,6*; M5 +5,1 / +5,4) nhưng R không đổi (M1 +3,0 / −0,4).

## 9. Trung thực: số phép thử

| Lượt đo | Khoá cân | Số phép so dấu − nền | Số cặp train / holdout | KTC loại 0 ở train | ở holdout | Ở cả hai, cùng chiều | Ở cả hai, ngược chiều |
|---|---|---|---|---|---|---|---|
| Bảng chính (nền như indicator) | khoá thô | 1224 | 408 | 42 | 23 | 0 | 0 |
| Bảng chính (nền như indicator) | khoá mịn | 1224 | 408 | 25 | 21 | 0 | 5 |
| Nền N = 20 (M15, M30) | khoá thô | 612 | 204 | 11 | 22 | 4 | 0 |
| Nền N = 20 (M15, M30) | khoá mịn | 612 | 204 | 4 | 9 | 0 | 0 |
| Nền N = 5 (M15), 10 (M30) | khoá thô | 612 | 204 | 4 | 15 | 0 | 0 |
| Nền N = 5 (M15), 10 (M30) | khoá mịn | 612 | 204 | 1 | 3 | 0 | 0 |

- Tổng số phép so dấu − nền: 1.224 (bảng chính) + 612 + 612 (đổi N) + 400 (kiểm nền) + 185 (soi sâu) = **3.033**; cộng 156 mô hình cây và 1.392 AUC một biến. Tổng cộng **4.581 phép thử**.
- Với ngần ấy phép thử, khoảng 5% ô sẽ có dấu * do may rủi. Tiêu chí "thật" = khoảng tin cậy loại 0 ở **cả** train và holdout, cùng chiều. Bảng chính: 0 cặp. Lượt N = 20: 4 cặp, đều là "giữ mức" của M30 theo chiều **kém hơn** nền với khoá thô (khoá mịn: 0 cặp).
- Train và holdout là hai giai đoạn biến động khác nhau (holdout biến động hơn). M5 lệch âm ở train, dương ở holdout trên hầu hết các nhãn; đó là khác biệt giữa hai giai đoạn, không phải lợi thế của dấu.

## 10. Đề xuất

1. **Không đổi luật kiệt sức theo khung.** Không bật / tắt bối cảnh riêng cho khung nào. Không đổi số nến nền.
2. Dấu kiệt sức ở mọi khung nên được đọc như đã viết ở nghiên cứu trước: **chỉ chỗ để nhìn**, không phải tín hiệu. Lên khung lớn không làm nó thành tín hiệu.
3. Việc duy nhất đáng cân nhắc ở M15 / M30 là **hiển thị**: 0,38–0,52 dấu/nến (M30 giờ Mỹ 0,62) là quá dày để dấu còn nghĩa "chỗ để nhìn". Nếu người học thấy rối, có thể giảm bằng cách đòi vùng mỏng sâu hơn theo số hàng của nến; mục 8.3 cho thấy làm vậy không lợi cũng không hại rõ ràng về kết quả giá, nên đó thuần là quyết định về mật độ và cần chart CORVEN ở M15 / M30 để khớp. Chưa có chart đó nên chưa đề xuất con số.

## 11. Giới hạn

- 52 ngày của một hợp đồng, biến động tăng dần về cuối. M30 chỉ có 2.369 nến, 1.082 dấu chuẩn chấm được; mỗi nửa 541 dấu trong 31 và 21 ngày. Hiệu ứng dưới khoảng 4–5 điểm % ở M30 (3–4 ở M15) nằm ngoài khả năng phát hiện.
- Theo bối cảnh ở M15 / M30: cuối đà chỉ 48–88 dấu mỗi nửa. Không kết luận được theo chiều nào.
- Nhãn chỉ đo tới lúc mức bị quét 1 tick, đích theo atr hoặc theo khoảng dừng; chưa đo theo cách vào lệnh cụ thể của CORVEN, chưa trừ phí và trượt giá.
- Khoảng tin cậy của ước lượng "mô hình" ở mục 4 chỉ lấy lại phần dấu (mô hình nền giữ nguyên) nên hơi hẹp hơn thực tế ở M15 / M30.
- Khung M5 / M15 / M30 gộp từ M1 của file export; đã kiểm M1 và M5 trùng tuyệt đối với nghiên cứu trước, chưa đối chiếu M15 / M30 với chart Quantower thật.
- Không có chart CORVEN nào ở M5 / M15 / M30 để so mật độ.

## 12. File

- `tf_lib.py`: gộp khung, đặc trưng theo hàng, chạy `ref_rule_v2` với N theo khung, bảng phía nến, nhãn (a) / (b) / khoảng dừng, khoá cân nền. `t2_main_labels.py`: bộ nhãn.
- `t1_density.py` → `out_t1_density.csv` · `t2_main.py` → `out_t2_main.csv` (`python t2_main.py 20 20 N20`, `python t2_main.py 5 10 Nalt` → `out_t2_main_N20.csv`, `out_t2_main_Nalt.csv`) · `t3_model.py` (cần scikit-learn, chạy khoảng 1 giờ) → `out_t3_model.csv`, `out_t3_importance.csv` · `t4_feats.py` → `out_t4_feats.csv` · `t5_checks.py` → `out_t5_checks.csv` · `t6_nbase.py` → `out_t6_nbase.csv` · `t8_gradient.py` → `out_t8_gradient.csv` · `t7_spec.py` ghép `SPEC.md`.
- Cache ở `%TEMP%/exh_tf_cache` (cùng `exh_rowsize_cache`, `vap_multiplier_cache`), ngoài repo, đừng commit.
