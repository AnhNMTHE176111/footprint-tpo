# Kiệt sức trên NQ: hàng footprint ít tick hơn 8 có tốt hơn không? (2026-12-02)

Phạm vi: **chỉ NQ**, M1 và M5 (gộp từ M1). Không sửa C#, không commit. Tiếp nối `../exh_value_2026-12-02/SPEC.md` (cùng dữ liệu, cùng nhãn, cùng mốc cắt train/holdout).
File này do `r9_spec.py` ghép từ `spec_tpl.md` và các bảng của `r8_tables.py` (số lấy thẳng từ `out_*.csv`, không chép tay).

## 0. Trả lời thẳng

**Không. Giảm số tick mỗi hàng (6, 4, 3, 2, 1) không làm tăng tỉ lệ dấu kiệt sức có giá trị, và đặc điểm chung của nhóm có giá trị không đổi. Không nên đổi lưới 8 tick.**

1. **Giữ 3 hàng, râu 2 hàng trên lưới mịn hơn (cách a):** ở ngưỡng gốc 0,35 số dấu tăng mạnh (NQ M1: 0,046 dấu/nến ở 8 tick → 0,126 ở 4 tick → 0,232 ở 2 tick → 0,326 ở 1 tick) nhưng tỉ lệ có giá trị **giảm**: holdout M1, R từ 25,7% xuống 22,8%, D từ 74,2% lên 77,2%; holdout M5, R từ 26,3% xuống 21,5%. Hạ ngưỡng để còn đúng số dấu như hiện tại thì R vẫn thấp hơn hiện tại (1 tick, M1: −6,0 điểm ở train, −3,4 ở holdout, hai khoảng tin cậy đều nằm dưới 0). Lý do cơ học: vùng soi chỉ còn 3–18 tick nên dấu rơi vào nến râu ngắn hơn (râu trung vị holdout M1: 35 tick ở lưới 8 → 23 tick ở lưới 1), mức gần giá đóng hơn nên dễ bị quét hơn.
2. **Giữ độ dài theo tick, khoảng 24 tick soi và râu 16 tick (cách b):** sau khi chỉnh ngưỡng cho cùng số dấu, luật chọn ra phần lớn **cùng các dấu** với luật hiện tại (trùng 58–70% ở M1, 67–78% ở M5) và R bằng hiện tại (lệch từ −0,8 đến +1,7 điểm, khoảng tin cậy chứa 0; riêng lưới 4 tick ở M5 train +2,5 nhưng holdout chỉ +0,2).
3. **So với nền công bằng** (phía nến không có dấu, cùng bối cảnh, cùng `dstop`, cùng độ dài râu theo tick): mọi lưới, mọi cách quy đổi, mọi mức "sạch" đều **bằng nền**. Lệch trung bình của 235 phép so sánh: M1 train +0,0, M1 holdout −1,7, M5 train −2,7, M5 holdout +1,9 điểm %. Không biến thể nào dương ở cả bốn ô train/holdout × M1/M5 một cách có ý nghĩa; chỗ dương ở M5 holdout thì luật hiện tại cũng dương (+2,2) và cùng biến thể đó âm ở M5 train và ở M1 holdout → hiệu ứng giai đoạn, không phải do lưới.
4. **Mô hình cây:** footprint ở lưới 4, 2, 1 tick (kể cả gộp mọi lưới, 105 cột) không thêm gì so với hình dạng nến: AUC dự báo R ở M1 là 0,675–0,676 so với 0,677 của riêng hình dạng; phép thử đối xứng 0,49–0,50 ở mọi lưới. Đặc trưng quan trọng nhất ở mọi lưới vẫn là `dstop` (giá đóng cách cực trị bao xa); các hàng footprint gần cực trị gần như bằng 0.
5. **Lưới 1 tick còn kém bền với sai số dữ liệu:** để giữ cùng số dấu, ngưỡng ở M1 tương đương 0,6 hợp đồng mỗi tick (tức cả 3 tick sát cực trị phải bằng 0). Chỉ cần mỗi ô lệch ±1 hợp đồng là còn 58% số dấu giữ nguyên và 55% số dấu là dấu mới; lưới 8 tick giữ 88%.

Số phép thử: xem mục 8.

## 1. Cách đo

- Dữ liệu: `fp_NQZ26_XCME_Time_20260826-20261124_90d.csv` (+ `_bars.csv`), từ 14/09: 71.047 nến M1 (69.977 nến đủ 20 nến tương lai), 14.210 nến M5; 52 ngày giao dịch (31 train, 22 holdout, ngày cắt nằm ở cả hai). Mốc cắt 60/40 như nghiên cứu trước: 26/10 20:29 UTC (M1), 20:30 (M5).
- Lưới hàng M tick: `row = floor((tick + M div 2) / M)`, tức đúng kiểu indicator đang dùng (lưới tuyệt đối theo giá, độ lệch M div 2; với M = 8 là `floor((tick + 4) / 8)`, với M = 1 mỗi tick một hàng). Bộ dựng lại ở M = 8 khớp tuyệt đối cache của nghiên cứu trước (0 ô lệch, `python rs_feat.py`).
- `rowBase(M)` = TB (volume nến ÷ số hàng có giao dịch theo lưới M) của 20 nến đóng trước có giao dịch (cần ≥ 5); `volBase` không phụ thuộc lưới. Trung vị `rowBase` M1: 28,1 hợp đồng ở lưới 8; 15,5 ở lưới 4; 8,4 ở lưới 2; 4,6 ở lưới 1 (M5: 67,5 / 35,4 / 18,3 / 9,5).
- Luật ở lưới M: K hàng sát cực trị đều ≤ ngưỡng × `rowBase(M)`; râu ≥ W hàng; volume nến ≥ 0,8 × `volBase`.
  - **Cách (a), giữ số hàng:** K = 3, W = 2 với mọi M. Ký hiệu trong bảng: M4a = lưới 4 tick cách (a).
  - **Cách (b), giữ độ dài theo tick:** K × M ≈ 24 tick, W × M ≈ 16 tick: lưới 6 → 4 hàng / râu 3; lưới 4 → 6 / 4; lưới 3 → 8 / 5; lưới 2 → 12 / 8; lưới 1 → 24 / 16. (Lưới 3 và 6 không chia chẵn: râu 15 và 18 tick.)
  - **M8neo** (thêm để tách ảnh hưởng của vị trí lưới): 3 dải 8 tick đếm từ chính tick đỉnh/đáy thay vì theo lưới tuyệt đối, râu ≥ 16 tick, nền hàng của lưới 8.
- Mức ngưỡng: **gốc 0,35**; **cùng số dấu** (lấy đúng N phía nến có điểm "sạch" thấp nhất, N = số dấu của luật hiện tại trên cả mẫu: 3.205 ở M1, 2.185 ở M5; cột Ngưỡng là ngưỡng tương đương); và chỉ lấy 1/2, 1/4, 1/10 số dấu đó.
- Nhãn như nghiên cứu trước: R = đi ngược ≥ 2 atr trước khi mức bị quét 1 tick trong 20 nến; giữ mức 5 / 20 nến; cuối đà, ủng hộ đà; A/B/C/D (bối cảnh ủng hộ đà tính lại theo tập dấu của từng biến thể).
- Nền: phía nến không có dấu, râu ≥ 1 tick, cùng phần train/holdout, cân lại theo ô (bối cảnh × khoảng `dstop` × khoảng râu theo tick: 1–3, 4–7, 8–11, 12–15, 16–23, 24–31, 32–47, ≥ 48). Ít nhất 94% số dấu có ô nền đối ứng. Khoảng tin cậy 95%: bootstrap lấy lại **ngày giao dịch** (1.000 lần), tính lại cả dấu lẫn nền.
- `dstop` = (cực trị − giá đóng) ÷ atr; atr = TB (high − low) của 20 nến đóng trước.

## 2. Bảng chính: dấu so với nền, cùng số dấu

R = % dấu đi ngược 2 atr trước khi bị quét; Lệch = R dấu − R nền (điểm %); D = % dấu không có giá trị.

<<T:NQ M1, CÙNG>>

<<T:NQ M5, CÙNG>>

Đọc: không dòng nào có lệch dương ở cả train lẫn holdout với khoảng tin cậy nằm trên 0. M1 holdout âm ở hầu hết các dòng (kể cả luật hiện tại −1,2), M5 holdout dương ở hầu hết các dòng (kể cả luật hiện tại +2,2), còn train thì ngược dấu lại.

## 3. Ngưỡng gốc 0,35

<<T:NQ M1, ngưỡng>>

<<T:NQ M5, ngưỡng>>

Cách (a) ở ngưỡng gốc: càng mịn càng nhiều dấu, R càng thấp, D càng cao. Cách (b) ở ngưỡng gốc: quá ít dấu (24 hàng 1 tick đều phải ≤ 1,6 hợp đồng), R thô cao hơn vì chỉ còn nến râu rất dài, nhưng nền cùng râu cũng cao như vậy.

## 4. So thẳng với luật hiện tại (câu hỏi gốc)

<<T:So thẳng với luật hiện tại, cùng>>

<<T:So thẳng với luật hiện tại, ngưỡng>>

Cách (a) kém hơn hiện tại và kém dần khi lưới mịn dần. Cách (b) và M8neo bằng hiện tại khi cùng số dấu; ở ngưỡng gốc chúng nhỉnh hơn 0–4 điểm nhưng chỉ vì ít dấu hơn và râu dài hơn (so với nền cùng râu ở mục 3 thì không hơn).

## 5. Chỉ lấy phần "sạch" nhất, giữ mức, nhãn, bối cảnh

<<T:Chỉ lấy phần>>

Dấu càng "sạch" không tốt dần ở lưới nào. Các ô có dấu * đổi chiều giữa train và holdout hoặc giữa M1 và M5 (ví dụ M3b 1/2 số dấu: M5 train −4,9*, M5 holdout +5,0*).

<<T:Giữ mức và nhãn>>

Khoảng 3/4 số dấu vẫn là D ở mọi lưới; cách (a) lưới 1 tick là cao nhất (77,7% ở M1).

<<T:Theo bối cảnh>>

Trong từng bối cảnh cũng không có lưới nào hơn nền ổn định; cuối đà ít dấu nên dao động lớn (M6a M1 train +19,6 với 54 dấu, holdout −0,0 với 178 dấu).

## 6. Đặc điểm chung của nhóm có giá trị, theo từng lưới

**Mô hình cây** (cùng cấu hình `e2_model.py`; tập: mọi phía nến có râu ≥ 1 hàng 8 tick; R = đi ngược 2 atr trước khi bị quét; đối xứng = đi ngược 2 atr trước khi đi tiếp 2 atr, nền 50%). Footprint lưới M gồm: từng hàng trong 24 tick sát cực trị ÷ nền, max và tổng nhiều hàng, phe đối diện, độ sâu vùng mỏng, số tick liền không có lệnh chủ động, số hàng râu, số hàng nến, volume nến ÷ nền (`vrel`), delta nến (`dlt`), delta 3 nến trước.

<<T:Mô hình cây>>

- Thêm footprint vào hình dạng: AUC dự báo R đổi −0,001 đến −0,002 ở M1 và −0,001 đến −0,004 ở M5, mọi lưới; không khoảng tin cậy nào nằm trên 0. Lưới mịn không thêm thông tin; lưới 1 tick còn hơi kém (nhiều cột nhiễu hơn).
- Chỉ footprint đạt 0,62–0,64 ở mọi lưới, và phần đó đến từ ba cột thay thế cho hình dạng nến (bảng dưới): số hàng râu, volume nến, delta nến. Các hàng sát cực trị đóng góp ≤ 0,01.
- Phép thử đối xứng (hướng đi thuần): 0,49–0,51 ở mọi lưới.

<<T:Đặc trưng quan trọng>>

**Trong chính các dấu** (cùng số dấu), nhóm có giá trị (A/B/C) khác D ở đâu. AUC một biến: 0,5 = không phân biệt; trên 0,5 = giá trị lớn đi với nhóm có giá trị.

<<T:Trong các dấu>>

Giải thích cột: `body` thân nến theo chiều phe kiệt sức ÷ atr; `rng` biên độ ÷ atr; `wick` râu ÷ atr; `tr5` xu hướng 5 nến; `s0` hàng cực trị ÷ nền; `max3` hàng lớn nhất trong 3 hàng sát cực trị; `sum24t` tổng 24 tick sát cực trị; `thin` độ sâu vùng mỏng liền từ cực trị; `zero` số tick liền từ cực trị không có lệnh chủ động của phe đó.

- Giống nhau ở mọi lưới và cả hai khung: dấu có giá trị là dấu mà **giá đóng nằm xa cực trị** (`dstop` 0,65–0,72), **thân nến ngược phe kiệt sức** (`body` 0,31–0,40), nến rộng hơn, volume cao hơn, delta nến nghiêng về phe ngược lại (`dlt` 0,38–0,46). Tất cả là hình dạng và delta của cả nến, không phải của các hàng sát cực trị.
- Các đặc trưng theo hàng (`s0`, `max3`, `thin`, `zero`) nằm quanh 0,5 (0,45–0,57) ở mọi lưới. `sum24t` thấp hơn ở dấu có giá trị (0,41–0,50) nhưng đó là cùng một thông tin với râu dài, mô hình có `dstop` thì không cần nó.
- Kết luận: đặc điểm chung **không đổi theo lưới**.

## 7. Độ nhạy và độ bền

<<T:Độ nhạy nhãn>>

Đổi X (1, 3 atr) hay K (10, 60 nến) không làm lưới mịn hơn nền: các dấu * dương gần như chỉ nằm ở M5 holdout, có cả ở luật hiện tại (M8a), và M5 train cùng dòng thì âm hoặc quanh 0 (ngoại lệ duy nhất: M2a với X 3 ở M1 holdout +2,1, train +0,2).

<<T:Độ bền>>

Cách thử: cộng ngẫu nhiên −1…+1 (hoặc −2…+2) hợp đồng vào Bid và Ask của mỗi ô có giao dịch, hoặc bỏ ngẫu nhiên 5% số hợp đồng; giữ nguyên luật và ngưỡng; TB 3 lần. Lưới càng mịn và ngưỡng càng thấp thì dấu càng phụ thuộc vào từng hợp đồng lẻ. Export và chart CORVEN/Sierra có thể lệch vài hợp đồng mỗi ô, nên ở lưới 1–2 tick cách (a) dấu trên chart của mình và của CORVEN sẽ khác nhau nhiều dù cùng luật.

## 8. Số phép thử và so sánh bội

| Nhóm | Số phép | Khoảng tin cậy 95% không chứa 0 |
|---|---|---|
| Dấu − nền, bảng chính (12 biến thể × 5 mức × 2 khung × 2 phần) | 235 | 22 (9 dương, 13 âm) |
| Dấu − nền theo bối cảnh | 144 | 9 (3 dương, 6 âm) |
| Dấu − nền, 4 bộ nhãn khác (X 1 / 3, K 10 / 60) | 364 | 50 (32 dương, 18 âm) |
| Dấu lưới M − dấu hiện tại | 87 | 22 (6 dương, 16 âm) |
| Mô hình cây | 60 | – |
| AUC một biến trong các dấu | 1.444 | – |

Tổng 830 phép so sánh tỉ lệ R, 60 mô hình. Các phép thử dùng chung dữ liệu và các tập dấu trùng nhau nhiều nên không độc lập; số ô "có ý nghĩa" cao hơn 5% là do cả cụm cùng lệch theo giai đoạn: mọi ô dương có ý nghĩa của bảng chính nằm ở M5 holdout, mọi ô âm nằm ở M1 holdout và M5 train. Không ô nào lặp lại cùng chiều ở cả hai phần của cùng một khung.

## 9. Đề xuất

- **Giữ lưới 8 tick cố định cho NQ / MNQ.** Không có biến thể nào đáng triển khai.
- Không nên dùng lưới mịn hơn với cách (a): nhiều dấu hơn nhưng tỉ lệ D cao hơn, và dấu kém bền với sai số dữ liệu.
- Cách (b) và M8neo cho kết quả bằng luật hiện tại; đổi sang chúng chỉ thêm chi phí (lệch với chart CORVEN, phải làm lại golden C#).
- Kết luận của nghiên cứu trước giữ nguyên: dấu kiệt sức không tách được khỏi nền cùng hình dạng nến, ở mọi cỡ hàng.

## 10. Giới hạn

- 10 tuần của một hợp đồng; holdout biến động hơn train. Hai nửa lệch ngược chiều nhau ở mức 2–3 điểm, đó là độ nhiễu nền của phép đo này; chênh lệch nhỏ hơn mức đó không đo được.
- Ngưỡng "cùng số dấu" lấy trên cả mẫu (theo mật độ, không theo kết quả giá), nên số dấu ở train/holdout của các lưới không bằng nhau tuyệt đối (lưới mịn cho nhiều dấu hơn ở giai đoạn yên).
- Chỉ thử lưới tuyệt đối với độ lệch M div 2 và một biến thể neo cực trị; chưa thử lưới tự động theo tool VAP ở cỡ nhỏ.
- Mô hình nhiễu ±1 / ±2 hợp đồng là giả định, chưa đối chiếu từng ô với chart CORVEN; ô không có giao dịch trong export không bị thêm nhiễu.
- Nhãn chỉ đo tới lúc mức bị quét 1 tick và đích theo atr, chưa đo theo cách vào lệnh cụ thể.
- Chưa có chart CORVEN nào ở lưới nhỏ hơn 8 tick để so số dấu trùng.

## 11. File

- `rs_feat.py` (đặc trưng theo hàng cho lưới M bất kỳ, tự kiểm với cache cũ), `rs_lib.py` (luật tổng quát, nền, bootstrap theo ngày, bảng đặc trưng footprint).
- `r1_grid.py` → `out_r1_grid.csv`, `out_r1_context.csv`; chạy `python r1_grid.py X K` → `out_r4_sens_X*_K*.csv`.
- `r2_feats.py` → `out_r2_feats.csv`; `r3_model.py` (cần scikit-learn) → `out_r3_model.csv`, `out_r3_importance.csv`.
- `r5_noise.py` → `out_r5_noise.csv`; `r7_vs8.py` → `out_r7_vs8.csv`; `r6_summary.py` (đếm phép thử, trùng dấu giữa các lưới).
- `r8_tables.py` in bảng; `r9_spec.py` ghép `spec_tpl.md` thành file này.
- Tái dùng `../exh_value_2026-12-02/` (`sides.py`, `labels.py`, `lib.py`) và cache `%TEMP%/exh_value_cache`; cache mới ở `%TEMP%/exh_rowsize_cache` (ngoài repo).
