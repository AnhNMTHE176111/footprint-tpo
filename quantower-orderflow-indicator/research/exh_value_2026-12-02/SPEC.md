# Kiệt sức "có giá trị" trên NQ — đo đạc và luật đề xuất v2 (2026-12-02)

Phạm vi: **chỉ NQ / MNQ** (M1 và M5 gộp từ M1). Mã khác (GC, MGC…) **giữ nguyên luật hiện tại**.
Chưa sửa C#, chưa commit. Bản chuẩn: `ref_rule_v2.py`. File đối chiếu: `ref_marks_v2_NQ_M1_90d.csv`, `ref_marks_v2_NQ_M1_1105-1106.csv`.

Dữ liệu: `fp_NQZ26_XCME_Time_20260826-20261124_90d.csv`, dùng từ 14/09 (trước đó NQZ26 chưa là hợp đồng chính, 3 hợp đồng mỗi nến): 71.047 nến M1, 14.210 nến M5. File 293 ngày không thêm được gì (trước 14/09 cũng mỏng như vậy, chỉ dài hơn 1 ngày ở cuối).
Lưới hàng: đúng như indicator đang chạy với NQ — hàng cố định 8 tick, `row = floor((tick + 4) / 8)`.

## 0. Kết luận ngắn

1. **Không có đặc trưng nào tách được nhóm "có giá trị" khỏi nền ngẫu nhiên.** Dấu kiệt sức (luật hiện tại, mọi kiểu nới, mọi bối cảnh) cho kết quả sau đó **bằng** một phía nến bất kỳ có cùng độ dài râu và cùng bối cảnh. Mô hình cây dùng toàn bộ đặc trưng footprint + bối cảnh không dự báo được hướng đi (AUC holdout 0,50) và không thêm gì so với riêng hình dạng nến (AUC 0,676 so với 0,677). Xem mục 3.
2. Vì vậy luật v2 **không phải tín hiệu**. Nó làm hai việc: (a) tăng số dấu ở chỗ người đọc chart cần nhìn (cuối đà, đỉnh/đáy hồi trong sóng), (b) ghi rõ bối cảnh của từng dấu. Tỉ lệ A/B/C của v2 bằng nền (mục 5).
3. **Vì sao hiện tại quá ít dấu:** hàng 8 tick cố định. Nến từ 5 hàng trở xuống (38% số nến M1) **gần như không bao giờ** ra dấu vì luật đòi 3 hàng nhỏ + râu 2 hàng. Tuần yên (tháng 9–10, nến TB 5–6 hàng) chỉ 0,01–0,04 dấu/nến; tuần biến động (cuối tháng 11, nến 16 hàng) 0,25–0,32. Xem mục 4.
4. Luật v2: giữ nguyên dấu hiện tại ("chuẩn") + thêm dấu "nới" (soi ít hàng hơn khi nến ngắn, râu chỉ cần 1 hàng) **chỉ khi ở bối cảnh cuối đà hoặc ủng hộ đà**. NQ M1: 0,045 → **0,104 dấu/nến**, và đều giữa các giai đoạn (0,08–0,20 thay vì 0,01–0,16). NQ M5: 0,168 → 0,183 (gần như không đổi, M5 vốn không thiếu).
5. Trùng CORVEN (chỉ NQ, 32 dấu): hiện tại 28 trùng / 12 thừa / 4 sót → v2 **29 trùng / 14 thừa / 3 sót**.

## 1. Tập ứng viên và đặc trưng

Mỗi nến cho 2 "phía nến" (đỉnh soi Ask, đáy soi Bid; đáy được soi gương để đọc như đỉnh). Mọi phía nến đều được ghi đặc trưng tại lúc nến đóng, tập ứng viên là bộ lọc trên bảng đó (`feat.py`, `sides.py`):
- Footprint: Ask của 6 hàng sát đỉnh chia cho nền hàng (từng hàng, max 2/3/4 hàng, tổng 3 hàng), Bid ở cùng các hàng, so với volume TB hàng của chính nến, số hàng râu, số hàng nến, volume nến / nền, delta nến, delta 3 nến trước.
- Hình dạng: `dstop` = (đỉnh − giá đóng) / atr, râu, biên độ, thân.
- Bối cảnh: có phải đỉnh 5/10/20/50 nến, khoảng cách tới đỉnh N nến, quãng đã đi lên trong N nến, xu hướng 5/10/20 nến, giờ.
- `atr` = TB (high − low) của 20 nến đóng trước.

## 2. Định nghĩa nhãn (dùng tương lai để gắn nhãn, luật không được nhìn)

Mặc định X = 2 atr, K = 20 nến. Tính từ **giá đóng** của nến dấu (lúc biết dấu), mức = đỉnh/đáy nến.
- **R** (phe thất bại thật): giá đi ngược ≥ X atr **trước khi** mức bị quét 1 tick, trong K nến. Cùng một nến vừa quét vừa chạm đích: tính là không.
- **Giữ mức**: mức không bị quét trong K nến.
- Bối cảnh **cuối đà** (biết lúc nến đóng): cực trị nến là cực trị 20 nến và quãng đi tới đó trong 20 nến ≥ 4 atr.
- Bối cảnh **ủng hộ đà** (biết lúc nến đóng): trong 30 nến trước có dấu cùng phía, mức của nó chưa bị quét, và giá đã đi ngược ≥ 2 atr từ giá đóng nến đó.
- **B** = ủng hộ đà và R. **C** = cuối đà và (R hoặc giữ mức). **A** = R, ngoài hai bối cảnh trên. **D** = còn lại.

Nền so sánh: phía nến **không có dấu**, có râu ≥ 1 hàng, **cùng bối cảnh**, cân lại cho cùng phân bố `dstop`. Phải cân theo `dstop` vì râu càng dài thì mức càng xa giá đóng, tự nhiên khó bị quét hơn (đây là lý do dấu kiệt sức trông "đúng" hơn nến bất kỳ: 26,8% so với 18,8%, nhưng bằng nến có cùng râu: 27,5%).

## 3. Kết quả đo: không tách được khỏi nền

**Luật hiện tại so với nền** (`e1_current.py`, cả 90 ngày):

| Đo | NQ M1 dấu (3.205) | nền cùng râu | NQ M5 dấu (2.185) | nền cùng râu |
|---|---|---|---|---|
| R, X 1 | 41,4% | 42,3% | 38,4% | 39,1% |
| R, X 2 | 26,8% | 27,5% | 25,3% | 25,0% |
| R, X 4 | 12,3% | 11,7% | 11,4% | 10,3% |
| Giữ mức 5 nến | 41,2% | 41,3% | 37,8% | 38,3% |
| Giữ mức 20 nến | 23,8% | 22,2% | 21,5% | 20,8% |

**Mô hình cây, train 60% đầu, chấm 40% cuối** (`e2_model.py`), mọi phía nến có râu ≥ 1 hàng:

| Đặc trưng đưa vào | M1: AUC dự báo R | M1: AUC đi ngược 2 atr trước khi đi tiếp 2 atr | M5: R | M5: đối xứng |
|---|---|---|---|---|
| Chỉ hình dạng nến | 0,677 | 0,497 | 0,701 | 0,509 |
| + bối cảnh | 0,676 | 0,501 | 0,690 | 0,499 |
| + footprint | 0,676 | 0,498 | 0,698 | 0,507 |
| Tất cả | 0,676 | 0,497 | 0,691 | 0,507 |
| Chỉ footprint | 0,628 | 0,501 | 0,647 | 0,498 |

Phép thử đối xứng (nền đúng 50%) là phép thử hướng đi sạch nhất: mọi nhóm đặc trưng đều 0,50.

**Kiểm từng giả thuyết** (`e4_gradient.py`, holdout, dấu / nền cùng râu, R với X 2):

| Tập | M1 | M5 |
|---|---|---|
| 3 hàng ≤ 0,50 | 22,1 / 22,8 | 19,7 / 20,6 |
| 3 hàng ≤ 0,35 | 23,5 / 24,0 | 22,2 / 20,7 |
| 3 hàng ≤ 0,20 | 26,2 / 26,6 | 22,9 / 23,0 |
| 3 hàng ≤ 0,10 | 33,8 / 29,5 (train 32,1 / 32,7) | 26,3 / 25,6 |
| Hàng cực trị = 0 | 22,4 / 20,8 | 29,2 / 22,3 (72 dấu) |
| Hiện tại + volume ≥ 1,5 nền | 35,2 / 35,8 | 38,5 / 28,9 (train 26,0 / 33,6) |
| Hiện tại + là đỉnh 20 nến | 26,8 / 25,6 | 28,4 / 21,7 (train 14,8 / 24,0) |
| Hiện tại + delta nến cùng phe | 18,0 / 19,8 | 16,1 / 15,8 |
| Hiện tại + delta nến ngược phe | 32,7 / 33,8 | 33,1 / 33,6 |
| Hiện tại + 1 nến xác nhận (trễ 1 nến) | 46,6 / 48,5 | 52,0 / 46,8 (train 42,9 / 50,8) |

Chỗ nào holdout nhỉnh hơn nền thì train lại thấp hơn nền (đổi dấu) → nhiễu. Kiệt sức "sạch" hơn không tốt dần. Nến xác nhận nâng tỉ lệ R lên 45–50% nhưng nền có cùng nến xác nhận cũng lên y như vậy, nên không đáng đổi lấy độ trễ 1 nến.

**Theo bối cảnh** (`e3_labels.py`): trong cuối đà, trong sóng, và chỗ còn lại, R của dấu đều bằng nền cùng bối cảnh (lệch ≤ 3 điểm %, cả hai chiều).

## 4. Vì sao hiện tại ít dấu

Mật độ luật hiện tại theo số hàng của nến (NQ M1):

| Số hàng của nến | ≤ 5 | 6 | 7–8 | 9–10 | 11–15 | > 15 |
|---|---|---|---|---|---|---|
| Tỉ lệ nến | 38% | 12% | 18% | 11% | 13% | 9% |
| Dấu / nến | 0,000–0,001 | 0,005 | 0,016 | 0,039 | 0,087 | 0,299 |

Theo tuần, giờ Mỹ (13–21h UTC): 0,02 (14/09, nến TB 5 hàng) → 0,06 (cuối tháng 10, 8 hàng) → 0,26–0,32 (16–24/11, 16–17 hàng). Ngoài giờ Mỹ: 0,006–0,06. Mẫu chart CORVEN 06/11 (0,10–0,12 dấu/nến) rơi vào tuần biến động, ở đó luật hiện tại đã ra nhiều hơn CORVEN (40 so với 32).

## 5. Luật đề xuất v2 (chỉ NQ / MNQ)

### 5.1 Công thức

Mỗi nến đóng, mỗi phía:
- **Chuẩn** = luật hiện tại, không đổi: 3 hàng sát cực trị đều ≤ 0,35 × nền hàng; râu ≥ 2 hàng; volume nến ≥ 0,80 × nền volume.
- **Nới**: k hàng sát cực trị đều ≤ 0,35 × nền hàng; râu ≥ 1 hàng; volume nến ≥ 0,80 × nền volume. k = 3 nếu số hàng TB mỗi nến của 20 nến đóng trước ≥ 9; k = 2 nếu ≥ 6; còn lại k = 1.
- **Bối cảnh** (tên ưu tiên theo thứ tự): ủng hộ đà → cuối đà → không có.
  - Ủng hộ đà: còn ít nhất một dấu cùng phía **đã vẽ** trong 30 nến trước, mức chưa bị quét 1 tick (tính cả nến đang xét), và từ sau nến dấu đó giá đã đi ngược ≥ 2 × atr (atr và giá đóng lấy tại nến dấu đó).
  - Cuối đà: đỉnh nến ≥ đỉnh cao nhất 20 nến trước **và** (đỉnh nến − đáy thấp nhất của 20 nến trước và nến này) ≥ 4 × atr. Đáy đối xứng.
- **Vẽ dấu khi:** chuẩn (mọi bối cảnh) **hoặc** nới và có bối cảnh.
- Dấu đã vẽ (cả hai loại) làm mốc "ủng hộ đà" cho các nến sau. Luật hết hiệu lực khi bị quét giữ nguyên.

Quyết định tại lúc nến đóng, **không trễ**. Bối cảnh ghi lúc đóng, sau đó không đổi.

### 5.2 Tham số cuối

| Tên | Giá trị |
|---|---|
| M (tick mỗi hàng), ROWS | 8, 3 |
| STRICT_SMALL, STRICT_VOL, STRICT_WICK | 0,35 · 0,80 · 2 |
| LOOSE_SMALL, LOOSE_VOL, LOOSE_WICK | 0,35 · 0,80 · 1 |
| LOOSE_ROWS_HI, LOOSE_ROWS_MID | 9,0 · 6,0 |
| BASE_BARS, BASE_MIN | 20 (theo `DesiredBaseBars()`), 5 |
| ATR_BARS | 20 |
| END_BARS, END_ATR | 20 · 4,0 |
| WAVE_BARS, MOVE_ATR | 30 · 2,0 |
| SWEEP_TICKS | 1 |

### 5.3 Mật độ (dấu / nến, `e6_final.py`)

| Giai đoạn | M1 hiện tại | M1 v2 | ủng hộ đà | cuối đà | không bối cảnh | M5 hiện tại | M5 v2 |
|---|---|---|---|---|---|---|---|
| 60% đầu, ngoài giờ Mỹ | 0,011 | 0,088 | 0,044 | 0,035 | 0,008 | 0,081 | 0,095 |
| 60% đầu, giờ Mỹ | 0,036 | 0,104 | 0,046 | 0,031 | 0,027 | 0,163 | 0,180 |
| 40% cuối, ngoài giờ Mỹ | 0,044 | 0,083 | 0,031 | 0,020 | 0,031 | 0,184 | 0,199 |
| 40% cuối, giờ Mỹ | 0,163 | 0,197 | 0,092 | 0,023 | 0,083 | 0,391 | 0,414 |
| Tất cả | 0,045 | **0,104** | 0,048 | 0,029 | 0,028 | 0,168 | 0,183 |

Mục tiêu: NQ M1 khoảng 0,10 dấu/nến (bằng chart CORVEN), không tụt về 0 ở giai đoạn yên. M5 để gần như nguyên vì nến M5 hầu hết ≥ 9 hàng.

Muốn nhiều hơn nữa (đo ở `out_e5_variants.csv`, M1 train/holdout · M5 train/holdout): LOOSE_VOL 0,5 → 0,13/0,16 · 0,16/0,38; LOOSE_SMALL 0,5 → 0,15/0,18 · 0,18/0,37; cả hai → 0,22/0,25 · 0,25/0,55. Tỉ lệ nhãn không đổi (vẫn bằng nền).

### 5.4 Tỉ lệ nhãn, holdout theo thời gian (X 2, K 20; `out_e6_labels.csv`)

| NQ M1 | Số dấu | A | B | C | D | A+B+C | Nền A+B+C |
|---|---|---|---|---|---|---|---|
| Train, hiện tại | 829 | 21,1% | 6,5% | 2,5% | 69,8% | 30,2% | 30,3% |
| Train, v2 | 3.897 | 4,5% | 12,7% | 8,4% | 74,5% | 25,5% | 25,9% |
| Holdout, hiện tại | 2.376 | 14,6% | 8,7% | 2,6% | 74,2% | 25,8% | 26,6% |
| Holdout, v2 | 3.382 | 10,2% | 11,3% | 4,4% | 74,1% | 25,9% | 26,3% |

| NQ M5 | Số dấu | A | B | C | D | A+B+C | Nền A+B+C |
|---|---|---|---|---|---|---|---|
| Train, hiện tại | 864 | 13,8% | 8,9% | 1,3% | 76,0% | 24,0% | 26,7% |
| Train, v2 | 973 | 12,2% | 10,5% | 1,6% | 75,6% | 24,4% | 26,6% |
| Holdout, hiện tại | 1.321 | 12,9% | 10,8% | 2,5% | 73,7% | 26,3% | 24,1% |
| Holdout, v2 | 1.415 | 12,1% | 11,4% | 2,3% | 74,1% | 25,9% | 24,0% |

Theo bối cảnh, v2 holdout M1: ủng hộ đà R 26,6% (nền 26,2%); cuối đà C 25,8% (nền 26,2%); không bối cảnh A 25,3% (nền 26,5%).
Đọc thẳng: khoảng **3/4 số dấu vẫn là D** dù ở bối cảnh nào, và v2 không đổi được con số đó. v2 chỉ chuyển dấu từ "không bối cảnh" sang hai bối cảnh người học quan tâm và tăng số dấu.

Độ nhạy khi đổi ngưỡng nhãn (M1 holdout, v2, A+B+C / nền): X 1: 40,0 / 40,3 · X 3: 18,1 / 18,3 · K 10: 23,6 / 23,5 · K 60: 26,7 / 26,8 · X 4 K 60: 16,0 / 15,8. Kết luận không đổi.
Độ nhạy khi đổi tham số luật (END_ATR 3–6, WAVE_BARS 15–60, MOVE_ATR 1–3): mật độ M1 0,05–0,13, A+B+C trong ±2 điểm % quanh nền ở M1, ±3 ở M5 (lệch cả hai chiều).

### 5.5 Trùng CORVEN, chỉ NQ (`out_e6_corven_nq.csv`)

| Mẫu | CORVEN | Hiện tại: mình / trùng / thừa / sót | v2: mình / trùng / thừa / sót |
|---|---|---|---|
| Ảnh NQ M1 06/11 (83 nến) | 8 | 9 / 7 / 2 / 1 | 9 / 7 / 2 / 1 |
| 3 khung Meet NQ M1 06/11 (208 nến) | 24 | 31 / 21 / 10 / 3 | 34 / 22 / 12 / 2 |
| Cộng | 32 | 40 / 28 / 12 / 4 | 43 / 29 / 14 / 3 |

32 dấu CORVEN theo bối cảnh v2: 7 ủng hộ đà, 2 cuối đà, 23 không bối cảnh. Tức CORVEN không chỉ đánh dấu ở hai bối cảnh này, nên **không nên ẩn** dấu chuẩn ngoài bối cảnh.

### 5.6 Hiển thị (không thêm ô Settings)

- Có bối cảnh: tam giác đặc như hiện nay. Chữ rê chuột:
  - đỉnh, cuối đà: "Kiệt sức buy · cuối đà tăng"; đáy: "Kiệt sức sell · cuối đà giảm"
  - đỉnh, ủng hộ đà: "Kiệt sức buy · đỉnh hồi, ủng hộ đà giảm"; đáy: "Kiệt sức sell · đáy hồi, ủng hộ đà tăng"
- Không bối cảnh (chỉ dấu chuẩn): tam giác **rỗng** (chỉ viền) cùng màu, chữ "Kiệt sức buy" / "Kiệt sức sell".
- Hết hiệu lực khi bị quét: giữ cách hiện nay (mờ + " · hết hiệu lực").
- Không cần phân biệt dấu chuẩn và dấu nới trên chart.

## 6. Chi tiết để C# = Python lệch 0

Thứ tự xử lý **một nến đóng** i (`ref_rule_v2.step`):
1. Nền: `rowBase` = TB (volume ÷ số hàng có volume), `volBase` = TB tổng volume, trên tối đa 20 nến đóng trước **có giao dịch**, cộng từ cũ tới mới, cần ≥ 5 nến. Giống `ExhRowBaseline` hiện tại.
2. Gộp ô volume > 0 theo hàng `row = FloorDiv(tick + 4, 8)` (cùng cách chia hàng với `ExhRowGrid` (8, 4)). Tổng volume nến cộng theo hàng tăng dần (volume NQ là số nguyên nên thứ tự cộng không ảnh hưởng).
3. Vòng (high, low) của 20 nến đóng trước (**mọi** nến của chart, kể cả nến không có footprint). Đủ 20 nến mới có:
   - `atr = (double)tổng(high − low) / 20,0` (tổng số nguyên theo tick). `atr ≤ 0` → coi như chưa có.
   - `rowsAvg = (double)tổng(row(high) − row(low) + 1) / 20,0`; k = 3 nếu `rowsAvg ≥ 9,0`, 2 nếu `≥ 6,0`, còn lại 1. Chưa đủ 20 nến: không có dấu nới.
4. Footprint: `maxT` = max Ask của hàng `rH − j`, j = 0..2 (hàng trống hoặc dưới `rL` = 0); giá trị cho dấu nới = max của k hàng đầu. Râu đỉnh = `rH − row(max(open, close))`. Đáy đối xứng với Bid. Nến high ≤ low, chưa đủ nền, không có giao dịch: không dấu. So sánh dùng `≤` và `≥` như bản Python.
5. Cập nhật danh sách mốc từng phía bằng nến i, theo thứ tự: mốc cũ hơn 30 nến (`i − idx > 30`) → bỏ; nến i quét mốc (`high ≥ mức + 1` với đỉnh, `low ≤ mức − 1` với đáy) → bỏ; chưa có cờ thì bật cờ nếu `low ≤ closeMốc − 2,0 × atrMốc` (đỉnh) hoặc `high ≥ closeMốc + 2,0 × atrMốc` (đáy). Nến vừa quét vừa chạm đích: bỏ.
6. Bối cảnh (chỉ khi có atr): ủng hộ đà = có mốc cùng phía đang bật cờ; cuối đà = `high ≥ max(high 20 nến trước)` và `(high − min(low nến này, low 20 nến trước)) ≥ 4,0 × atr`.
7. Vẽ khi chuẩn, hoặc nới và có bối cảnh. Loại ghi ra: chuẩn thắng nới. Dấu vừa vẽ thêm vào danh sách mốc (idx, mức, giá đóng, atr, cờ tắt); **chưa có atr thì không làm mốc**.
8. Nến đóng nộp nền (nếu có giao dịch, kể cả high = low) và nộp (high, low) vào vòng.

Ca biên:
- Nghỉ phiên: không xử lý riêng, mọi cửa sổ đếm theo số nến.
- Nến đang chạy: tính tạm như nến đóng nhưng **không** cập nhật mốc và không làm mốc (như `isClosed` hiện nay).
- Lưới hàng NQ cố định nên không có chuyện đổi số tick. Nếu sau này NQ quay lại lưới tự động thì phải viết lại bước 1–4 theo `ref_vap.RowBaseline`.
- Giá → tick: `(long)Math.Round(price / tickSize)`. Mọi phép chia nguyên làm tròn xuống.
- Đổi khoá cache (vd `exh-v2ctx`); loại và bối cảnh của dấu phải nằm trong dữ liệu niêm phong của nến.

Đối chiếu:
```
python ref_rule_v2.py --levels <fp_NQZ26_…_90d.csv> --tick 0.25 --out marks.csv
python ref_rule_v2.py --levels <fp_NQZ26_…_90d.csv> --tick 0.25 --from "2026-11-05 00:00" --to "2026-11-06 23:59" --out marks_2d.csv
```
Cột: `t,kind,price,tier,context` (kind exhT/exhB; price = high/low; tier strict/loose; context wave/end/plain). Giờ UTC như file.

| File | Nến | Dấu | chuẩn: wave / end / plain | nới: wave / end |
|---|---|---|---|---|
| `ref_marks_v2_NQ_M1_90d.csv` (cả file, từ 26/08) | 78.464 | 7.595 | 980 / 271 / 2.059 | 2.455 / 1.830 |
| `ref_marks_v2_NQ_M1_1105-1106.csv` (cắt rồi mới chạy) | 2.700 | 426 | 144 / 37 / 194 | 39 / 12 |

Đã kiểm: dấu chuẩn của v2 = `ref_rule.py` cũ trên cả file (3.310 dấu, lệch 0) và = file golden `marks_NQ_M1_1104-1106_fixed8.csv` đã khớp C# (538 dấu, lệch 0).

## 7. Chưa chắc chắn, giới hạn

- Chỉ 10 tuần của một hợp đồng, biến động tăng dần về cuối; holdout (từ 26/10 20:29 UTC) biến động hơn train. Kết luận "bằng nền" lặp lại ở cả hai nửa, cả M1 và M5, nên khá vững; còn con số mật độ thì phụ thuộc giai đoạn.
- Tham số v2 chọn theo **mật độ và cách đọc chart**, không theo kết quả giá (không có gì để tối ưu). Ngưỡng k 9 / 6 chọn sau khi nhìn mật độ trên cả 90 ngày, không riêng train.
- Nhãn A/B/C/D là định nghĩa của nghiên cứu này (X, K, 4 atr, 30 nến tự chọn). Đổi ngưỡng thì tỉ lệ đổi nhưng quan hệ với nền không đổi.
- Dấu nới soi 1–2 hàng ở nến ngắn chưa có chart CORVEN nào để đối chiếu (mẫu CORVEN chỉ có 291 nến của một ngày biến động). 2 dấu thừa thêm trong mẫu đó là dấu nới.
- "Ủng hộ đà" tự nuôi: dấu nới đã vẽ lại làm mốc cho dấu sau. Trong giờ biến động gần nửa số dấu mang tên này.
- Chỉ đo tới lúc mức bị quét 1 tick và đích theo atr; chưa đo theo cách vào lệnh cụ thể nào của CORVEN.
- NQ M5 không có chart CORVEN; MNQ chưa có dữ liệu.

## 8. File

- Luật: `ref_rule_v2.py`. Dấu chuẩn: `ref_marks_v2_NQ_M1_90d.csv`, `ref_marks_v2_NQ_M1_1105-1106.csv`.
- Đo: `feat.py` (đặc trưng theo hàng) → `sides.py` (bảng phía nến + kết quả) → `lib.py`, `labels.py`; `e1_current.py`, `e2_model.py` (cần scikit-learn), `e3_labels.py`, `e4_gradient.py`, `e5_variants.py`, `e6_final.py`; kết quả `out_e*.csv`.
- Cache nằm ở thư mục tạm `%TEMP%/exh_value_cache` và `%TEMP%/vap_multiplier_cache` (vài trăm MB), không nằm trong repo, đừng commit.
