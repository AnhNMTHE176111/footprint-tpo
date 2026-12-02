# Kiệt sức trên NQ theo khung M1 / M5 / M15 / M30, hàng 8 tick (2026-12-02)

Phạm vi: **chỉ NQ**, hàng footprint cố định 8 tick (đã chốt). Không sửa C#, không commit. Tiếp nối `../exh_value_2026-12-02/SPEC.md` và `../exh_rowsize_2026-12-02/SPEC.md`.
File này do `t7_spec.py` ghép từ `spec_tpl.md` và các bảng lấy thẳng từ `out_*.csv` (không chép tay).

Cách đọc bảng: "lệch" = tỉ lệ của dấu − tỉ lệ của nền, đơn vị điểm %. Trong ngoặc là khoảng tin cậy 95% (lấy lại theo **ngày**, 1.000 lần). Dấu * = khoảng tin cậy không chứa 0. Train = 60% thời gian đầu (31 ngày), holdout = 40% cuối (21 ngày).

## 0. Trả lời thẳng

**Không. Ở M5, M15, M30, dấu kiệt sức không tốt hơn nền, và không tốt hơn dấu M1. Đặc điểm chung của nhóm có giá trị giống hệt nhau ở cả bốn khung. Không có khung hay bối cảnh nào đáng bật riêng. Đề xuất: không đổi luật.**

1. **Dấu so với nền** (mục 4): lệch tỉ lệ R ở train / holdout — M1 −0,3 / −0,7; M5 −3,0 / +2,6; M15 −0,9 / +1,7; M30 −0,4 / −3,4 điểm %. Mọi khoảng tin cậy đều chứa 0, và M5, M15 đổi chiều giữa hai nửa. Trong {{N_t2}} phép so của bảng chính (408 cặp train / holdout), **không có cặp nào** khác nền ở cả hai nửa theo cùng một chiều (mục 9).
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

{{SIZE}}

"Chấm được" = còn đủ 20 nến phía sau trước cuối tuần. Ở M30, 20 nến là 10 giờ nên mất các dấu cuối tuần: còn 541 + 541 dấu. Với cỡ đó khoảng tin cậy của lệch R rộng khoảng **±4 đến ±5 điểm %** mỗi nửa ở M30, ±4 ở M15, ±3 ở M5, ±2 đến ±3 ở M1. Hiệu ứng nhỏ hơn mức đó thì dữ liệu này không thấy được.

## 2. Mật độ dấu

Chuẩn = luật cũ (3 hàng sát cực trị ≤ 0,35 nền hàng, râu ≥ 2 hàng, volume nến ≥ 0,80 nền). v2 = chuẩn + dấu nới ở bối cảnh cuối đà / ủng hộ đà (luật đang chạy cho NQ). Giờ Mỹ = 13–21h UTC.

{{DENS}}

{{DENS2}}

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

{{MAIN_chuan}}

### 4.2 Luật v2 (đang chạy)

{{MAIN_v2}}

Ba cách ước lượng nền cho cùng kết luận (luật chuẩn; "mô hình" = cây quyết định học trên các phía nến không dấu từ hình dạng nến + bối cảnh rồi dự báo cho dấu):

{{EST}}

- Không khung nào có lệch R khác 0. M5 và M15 dương ở holdout nhưng âm ở train; M30 âm ở cả hai.
- "Giữ mức 20 nến" ở M1 nhỉnh hơn nền 1,5–3,2 điểm ở cả hai nửa (mục 6 cho thấy còn nguyên sau khi cân volume), nhưng **không chuyển thành R**: mức giữ lâu hơn một chút, giá không đi ngược xa hơn. Ở M15 / M30 không có cả điều này.

### 4.3 Theo bối cảnh

Lệch so với nền cùng bối cảnh, train / holdout (n = số dấu):

{{CTX}}

Khoảng tin cậy của lệch R theo bối cảnh, luật chuẩn:

{{CTXCI}}

- Cuối đà ở M5: train −8,6* nhưng holdout +2,9. Ủng hộ đà ở M5: train +5,7, holdout +0,4. Cuối đà ở M30: train +7,4, holdout −13,6 với 55 và 48 dấu. Không ô nào giữ chiều và giữ độ lớn qua hai nửa.
- Vì vậy **không có đề xuất kiểu "chỉ bật bối cảnh X ở khung Y"**.

### 4.4 A / B / C / D

{{ABCD}}

Khoảng 3/4 số dấu là D ở mọi khung (M30 holdout 80%). Khung lớn không làm nhóm có giá trị to ra.

## 5. Dấu khung lớn có tốt hơn dấu M1 không

Luật chuẩn, cả 52 ngày, chấm trên đường giá M1 trong 600 phút:

{{RR}}

- Tỉ lệ đạt 1 lần / 2 lần / 4 lần khoảng dừng của dấu sát mức ngẫu nhiên (50 / 33,3 / 20%) ở cả bốn khung, và bằng nền.
- Kỳ vọng tính bằng đơn vị khoảng dừng, chưa trừ phí và trượt giá: quanh 0 ở mọi khung. Dấu M30 không tốt hơn dấu M1; nó chỉ là cùng một ván cược với khoảng dừng lớn gấp hơn hai lần.
- Tỉ lệ R tuyệt đối giảm dần theo khung (M1 26,8% → M30 22,1%) nhưng nền cũng giảm đúng như vậy (dấu khung lớn đóng cửa gần mức hơn tính theo atr), nên không đọc được gì từ con số tuyệt đối.

## 6. Kiểm nền: hiệu ứng "mức M30 bị quét sớm hơn" là do volume

Dấu đòi volume nến ≥ 0,80 nền volume; nền gốc thì không. Ở khung lớn atr lấy trên 20 nến = 5–10 giờ, lẫn cả giờ vắng, nên nến sôi động được theo sau bởi giá chạy nhanh hơn atr (quét mức sớm hơn **và** chạm đích sớm hơn). Thêm điều kiện volume cho nền (lệch train / holdout, luật chuẩn, khoá thô):

{{VOL}}

- M30, giữ mức 5 nến: −7,2* ở holdout với nền gốc → −1,2 khi nền cùng điều kiện volume. Giữ mức 20 nến: −5,5* → −0,8. "R trong 100 phút" +2,6* / +3,3 → +1,6 / +3,7, khoảng tin cậy chứa 0.
- Sau khi cân volume, R, đi 2 lần khoảng dừng và phép thử đối xứng vẫn bằng nền ở mọi khung.
- M1 và M5: mức của dấu giữ được lâu hơn nền 2–4 điểm (M1 train +3,9*, holdout +1,9; M5 +0,7 / +3,3*). Đây là khác biệt duy nhất cùng chiều ở hai nửa, nhỏ, và chỉ ở "giữ mức", không ở R.

## 7. Đặc điểm chung của nhóm có giá trị, theo khung

Mô hình cây (cấu hình như `e2_model.py`; lá tối thiểu 200 phía nến ở M1 / M5, 60 ở M15, 30 ở M30). Tập: mọi phía nến chấm được có râu ≥ 1 hàng. Học 60% đầu, chấm 40% cuối.

{{MODEL_N}}

Footprint (17 cột như cũ): Ask / Bid 6 hàng sát cực trị ÷ nền, max 2 / 3 / 4 hàng, tổng 3 hàng, phe đối diện, so với volume trung bình hàng của chính nến, số hàng râu, số hàng nến, volume nến ÷ nền, delta nến, delta 3 nến trước. **Footprint mở rộng** (thêm 17 cột cho nến nhiều hàng): hàng 7–12 sát cực trị, tổng 12 hàng của hai phe, số hàng mỏng liền từ cực trị, số hàng liền không có lệnh chủ động, vị trí POC trong nến, phần volume và delta ở 1/4 nến sát cực trị, phần volume và delta nằm trong râu. **Footprint thuần** = bộ mở rộng bỏ 4 cột thay thế cho hình dạng nến (số hàng râu, số hàng nến, volume nến, delta nến).

**AUC dự báo R trên holdout** (dòng đầu: khoảng tin cậy của AUC; các dòng sau: khoảng tin cậy của chênh lệch so với "chỉ hình dạng nến")

{{MODEL_R2}}

**AUC phép thử đối xứng** (đi ngược 2 atr trước khi đi tiếp 2 atr, nền 50%; trong ngoặc: khoảng tin cậy của AUC)

{{MODEL_DX2}}

**AUC dự báo "đi 2 lần khoảng dừng"** (trong ngoặc: khoảng tin cậy của AUC)

{{MODEL_RR2}}

**Chiều ngược để kiểm** (học 40% cuối, chấm 60% đầu; AUC và khoảng tin cậy)

{{MODEL_REV}}

**Đặc trưng quan trọng nhất** (AUC giảm khi xáo cột trên holdout)

{{IMP}}

- **Hình dạng nến dự báo R như nhau ở mọi khung** (AUC 0,68–0,70), và gần như toàn bộ đến từ `dstop` (xáo cột này AUC giảm 0,13–0,18; cột đứng thứ hai giảm dưới 0,01).
- **Thêm footprint không tăng AUC ở khung nào**: chênh lệch từ −0,001 (M1, M5, M15) đến −0,012 / −0,016 (M30), không khoảng tin cậy nào nằm trên 0. Bộ footprint mở rộng cho nến nhiều hàng cũng vậy. Ở M30 thêm cột còn làm kém đi (mô hình tất cả: −0,041*), vì 2.500 phía nến để học không đủ cho 37–54 cột.
- **Chỉ footprint** đạt 0,59–0,65, nhờ các cột thay thế hình dạng nến (volume nến, delta nến, số hàng râu, phần volume trong râu). Bỏ các cột đó (footprint thuần) còn 0,59–0,61 ở mọi khung.
- **Hướng đi thuần** (phép thử đối xứng): 0,43–0,53 ở mọi khung, mọi nhóm đặc trưng. Chỉ hai ô có khoảng tin cậy không chứa 0,5: M5 "+ footprint" 0,513 (0,502; 0,525), không lặp lại ở bộ mở rộng (0,505) hay ở chiều ngược; và M30 "chỉ hình dạng nến" 0,464, lệch **xuống dưới** 0,5. Riêng "chỉ footprint thuần" ở M30 đạt 0,534 (0,491; 0,576) chiều thuận và 0,527 (0,500; 0,554) chiều ngược; đây là ô duy nhất nhỉnh trên 0,5 ở cả hai chiều, cận dưới chạm 0,5, và khi ghép với hình dạng nến thì còn 0,51. Với 1.294 phía nến chấm, chưa đủ để gọi là thật; đáng đo lại khi có thêm dữ liệu M30.
- **Đi 2 lần khoảng dừng**: AUC 0,51–0,56. M1 cao nhất (0,555) và cũng đến từ `dstop` (khoảng dừng rất ngắn thì khó đạt 2 lần hơn); khung lớn về sát 0,5.
- Đặc trưng quan trọng nhất **không đổi theo khung**: `dstop`. Trong mô hình chỉ footprint, thứ tự đổi nhẹ (M1: volume nến; M5, M15: delta nến; M30: volume nến và số hàng nến) nhưng đều là cột mô tả cả nến, không phải các hàng sát cực trị.

**Trong chính các dấu chuẩn: AUC một biến, nhóm A / B / C so với D** (0,5 = không phân biệt)

{{FEAT_ABC}}

**Trong chính các dấu chuẩn: AUC một biến với "đi 2 lần khoảng dừng"** (thước không phụ thuộc độ dài râu)

{{FEAT_RR2}}

- Dấu A / B / C khác D ở đúng một chỗ, giống nhau ở cả bốn khung: `dstop` lớn (0,66–0,72), kéo theo thân nến ngược chiều (`body` 0,33–0,39) và biên độ lớn. Tức nến dấu đã tự đóng cửa xa mức.
- Các cột footprint sát cực trị (`s0`, `max3`, tổng 12 hàng, số hàng mỏng, vị trí POC, volume và delta trong râu) nằm trong 0,41–0,58 và không giữ chiều qua hai nửa ở khung lớn.
- Với thước không phụ thuộc râu, không còn đặc trưng nào tách được: mọi ô trong 0,43–0,56, khung lớn dao động quanh 0,5 theo cả hai phía.

## 8. Độ nhạy

### 8.1 Đổi nhãn

Luật chuẩn. Ô ghi: tỉ lệ của dấu (%) → lệch so với nền, train / holdout.

{{SENS}}

Ô có dấu * không lặp lại ở nửa kia. Ba nhóm cùng chiều ở hai nửa: "giữ mức" ở M1 (dương nhẹ), "giữ mức" ở M30 (âm) và "X 2, 100 phút" ở M15 / M30 (dương); hai nhóm sau mất đi khi nền cùng điều kiện volume (mục 6).

### 8.2 Đổi số nến nền N ở M15, M30

{{NBASE}}

- N dài hơn → ít dấu hơn và lệch hẳn về giờ Mỹ (M30, N 20: 0,59 dấu/nến giờ Mỹ, 0,27 ngoài giờ; N 5: 0,62 và 0,47). Đây chính là lý do ngày 24/11 đã co nền theo khung.
- Đổi N thay 15–49% số dấu nhưng không làm dấu hơn nền. M30 với N 20 còn kém nền ở giữ mức (−3,4 / −6,5*) và đi 2 lần khoảng dừng (−3,1 / −3,4).

### 8.3 Soi sâu hơn / khắt khe hơn ở nến nhiều hàng

Mọi biến thể giữ volume nến ≥ 0,80 nền và râu ≥ 2 hàng; nền đã cùng điều kiện volume (`t8_gradient.py`, bảng đầy đủ ở `out_t8_gradient.csv`). Lệch R, train / holdout:

{{GRAD}}

- Ở M15 / M30, đòi vùng mỏng sâu 6–12 hàng (48–96 tick) cho R **thấp hơn** nền ở cả hai nửa (9 hàng: M15 −9,7 / −0,9; M30 −10,6 / −1,9), không cao hơn. Khoảng tin cậy rộng (36–235 dấu), nên chỉ nói được là không có lợi.
- Ở M1 / M5, vùng mỏng sâu hơn làm mức giữ lâu hơn (6 hàng, giữ mức 20 nến: M1 +6,4 / +6,6*; M5 +5,1 / +5,4) nhưng R không đổi (M1 +3,0 / −0,4).

## 9. Trung thực: số phép thử

{{COUNT}}

- Tổng số phép so dấu − nền: {{N_t2}} (bảng chính) + {{N_n20}} + {{N_nalt}} (đổi N) + {{N_t5}} (kiểm nền) + {{N_t8}} (soi sâu) = **{{N_sosanh}}**; cộng {{N_t3}} mô hình cây và {{N_t4}} AUC một biến. Tổng cộng **{{N_tong}} phép thử**.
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
