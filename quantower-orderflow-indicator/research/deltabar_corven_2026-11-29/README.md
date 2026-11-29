# Nến delta: thuật toán trên chart CORVEN và luật đề xuất (2026-11-29)

Chỉ đo **độ khớp hiển thị** với chart Sierra của CORVEN. Không sửa C#, không commit.

## 1. Kết luận

Luật khớp chart CORVEN:

```
nền   = trung bình |delta| của 15 nến đã đóng liền trước (không gồm nến đang xét)
to    = |delta nến| >= 2,0 x nền
xanh  = to VÀ delta > 0 VÀ close > open
đỏ    = to VÀ delta < 0 VÀ close < open
```

Không có điều kiện delta%, không có cổng volume, không có sàn volume. Nền 15 nến tính theo nến của khung đang xem.

| Bộ đáp án | Số nến (tô) | Hiện tại: trùng/thừa/sót | Đề xuất: trùng/thừa/sót |
|---|---|---|---|
| Khe GC M1 | 134 (14) | 4 / 1 / 10 | 14 / 1 / 0 |
| Tiêu đề GC M1 | 19 (3) | 0 / 0 / 3 | 3 / 0 / 0 |
| Tiêu đề NQ M1 | 5 (2) | 0 / 0 / 2 | 2 / 0 / 0 |
| Cộng | 158 (19) | 4 / 1 / 15, F1 0,33 | 19 / 1 / 0, F1 0,97 |

## 2. Chart CORVEN vẽ nến delta thế nào

Dòng tiêu đề chart ghi tên study và hai subgraph: `Big Volume + Delta + Exhaustion + Stack Imbalance | Delta Candle: Delta+ & Up Bar (Green) | Delta Candle: Delta- & Down Bar (Red)` (ảnh `dbg/header_*.png`). Đây là study tự viết, không phải study có sẵn của Sierra.

Trên chart GC, thân nến trắng/đen được vẽ từ **giá đóng nến trước** tới giá đóng. Thân tô xanh lá/đỏ của nến delta vẽ từ **giá mở thật** tới giá đóng và nằm **dưới** lớp trắng/đen, nên gần như bị che hết. Nó chỉ lộ ra một đoạn ngắn giữa giá mở và giá đóng nến trước khi giá mở nằm ngoài thân trắng/đen:

- nến tăng mở dưới giá đóng nến trước: lộ đoạn xanh lá ở chân thân;
- nến giảm mở trên giá đóng nến trước: lộ đoạn đỏ sẫm ở đỉnh thân.

Đo 6 đoạn xanh: mép dưới trùng giá mở, mép trên trùng giá đóng nến trước, lệch dưới 1 tick (`green_segments.csv`, ảnh `dbg/sheet_0-31-20_150.png`: vạch đỏ = giá mở, vạch xanh dương = giá đóng nến trước).

Hệ quả: trên chart CORVEN nến delta gần như **không nhìn thấy** (không có nến nào xanh/đỏ nguyên thân trong 23 khung hình). Bản của mình tô cả thân sẽ nổi hơn hẳn chart CORVEN dù cùng luật.

## 3. Đáp án

| Bộ | Cách lấy | Số nến | Nến tô |
|---|---|---|---|
| Khe GC M1 (`gt_candle.csv`) | 18 khung Meet GC M1 05–06/11. Nến có khe giữa giá mở và giá đóng nến trước từ 3 điểm ảnh trở lên, nằm ngoài thân trắng/đen. Mỗi hàng điểm ảnh trong khe xếp loại xanh lá / đỏ sẫm hẹp như thân / râu (1 cột tối, hai bên là nền) / bị che. Có hàng râu thì chắc chắn không tô. | 134 | 14 (5 xanh, 9 đỏ) |
| Tiêu đề (`gt_header.csv`) | Dòng tiêu đề in giá trị subgraph của nến cuối: chữ xanh `(Green): 1.00` = nến delta xanh, chữ đỏ ở ô Red = nến delta đỏ. Đọc bằng mắt, kèm V/BV/AV của Sierra. | 24 (19 GC, 5 NQ) | 5 (4 xanh, 1 đỏ) |
| Bảng dưới (`gt_panel.csv`) | Cột của study `CC Delta Bar (Buyer/Seller) v1 (15, No, #00C800, #1E1EE6, #787878)`: xanh/đỏ/xám. Không phải nến delta, chỉ dùng làm bằng chứng phụ cho tham số 15. | 1.104 (811 GC, 293 NQ) | 414 có màu |

- Bộ Khe: bỏ 39 lượt nến bị bóng/vùng/nét vẽ che (`dbg/review_GC_bo_*.png`), bỏ 3 nhãn đỏ chỉ dựa 1 hàng điểm ảnh. Nến xuất hiện ở hai khung hình: 0 ca mâu thuẫn. Ảnh soát nến tô: `dbg/review_GC_to_0.png`; nến râu: `dbg/review_GC_rau_*.png`.
- Màu thân nến delta: xanh lá lõi khoảng (0, 70, 0), đỏ sẫm lõi khoảng (70, 0, 0), rộng 4–5 điểm ảnh như thân nến. Bóng sell đỏ tươi (220, 0, 0) và rộng hơn nên tách được. Nến tăng/giảm thường của Sierra là trắng/đen.
- NQ: khe giữa giá mở và giá đóng nến trước chỉ 1–3 tick (dưới 2 điểm ảnh), không lộ màu. NQ chỉ có 5 nến từ dòng tiêu đề.
- Độ khớp dữ liệu: delta Sierra (AV − BV trên tiêu đề) so với dữ liệu của mình lệch 0 ở 17/24 nến, lệch 1–5 hợp đồng ở 7 nến.

## 4. Các họ luật đã thử

**Trên bộ Khe GC, chỉ nến có delta cùng chiều nến (93 nến, 14 tô)** — `fit_candle.py` → `out_fit_candle.txt`. Ngưỡng quét tự do; cột cuối cho biết có tách sạch không.

| Đại lượng | F1 tốt nhất | Nến tô thấp nhất / nến không tô cao nhất |
|---|---|---|
| \|delta\| ÷ TB \|delta\| **15** nến trước | 1,00 | 2,10 / 2,02 (tách sạch) |
| ÷ TB 16 nến | 1,00 | 2,19 / 2,09 (tách sạch) |
| ÷ TB 14 nến | 0,97 | 2,05 / 2,26 |
| ÷ TB 15 nến gồm cả nến đang xét | 0,97 | 1,91 / 2,08 |
| ÷ trung vị 15 nến | 1,00 | 3,40 / 3,00 (tách sạch, nhưng trượt bộ Tiêu đề) |
| ÷ TB 12 nến | 0,88 | 1,89 / 2,35 |
| ÷ TB 10 nến | 0,85 | 1,85 / 2,99 |
| ÷ TB 20 nến | 0,90 | 1,37 / 2,46 |
| ÷ TB 30 / 50 / 100 nến | 0,84 / 0,80 / 0,75 | chồng lấn |
| ÷ độ lệch chuẩn 15 nến | 0,88 | 1,40 / 1,86 |
| ÷ EMA 15 / 20 | 0,83 / 0,88 | chồng lấn |
| ÷ TB volume 15 / 20 nến | 0,83 / 0,85 | chồng lấn |
| ÷ max \|delta\| 10–100 nến | 0,67–0,81 | chồng lấn |
| ModZ(\|delta\|) nền 100 (lõi luật hiện tại) | 0,69 | 0,52 / 3,28 |
| \|delta\| ÷ volume nến (delta%) | 0,53 | 0,14 / 0,58 |

**Tham số cố định, chấm trên cả 3 bộ (158 nến, 19 tô)** — `eval_all.py` → `out_variants.csv`. Bộ Tiêu đề **không dùng để tìm tham số**.

| Luật | Khe GC | Tiêu đề GC | Tiêu đề NQ | Tổng | F1 |
|---|---|---|---|---|---|
| Hiện tại (ModZ ≥ 3, delta% ≥ 30%, nền 100) | 4/1/10 | 0/0/3 | 0/0/2 | 4/1/15 | 0,33 |
| Hiện tại, ModZ ≥ 2 | 6/4/8 | 1/1/2 | 0/0/2 | 7/5/12 | 0,45 |
| Hiện tại, bỏ delta% | 6/1/8 | 0/0/3 | 2/0/0 | 8/1/11 | 0,57 |
| **Đề xuất: N = 15, K = 2,0, cùng chiều nến** | 14/1/0 | 3/0/0 | 2/0/0 | 19/1/0 | **0,97** |
| N = 15, K = 2,05 | 14/0/0 | 3/0/0 | 2/0/0 | 19/0/0 | 1,00 |
| N = 15, K = 1,8 | 14/5/0 | 3/0/0 | 2/0/0 | 19/5/0 | 0,88 |
| N = 15, K = 2,2 | 12/0/2 | 2/0/1 | 1/0/1 | 15/0/4 | 0,88 |
| N = 15, K = 2,5 | 10/0/4 | 1/0/2 | 0/0/2 | 11/0/8 | 0,73 |
| N = 15, K = 2,0, không cần cùng chiều nến | 14/1/0 | 3/2/0 | 2/0/0 | 19/3/0 | 0,93 |
| N = 10 / 12 / 14 / 16 / 20, K = 2,0 | | | | | 0,72 / 0,82 / 0,95 / 0,95 / 0,86 |
| N = 30 / 50 / 100, K = 2,0 | | | | | 0,79 / 0,73 / 0,72 |
| \|delta\| ≥ 30 cố định | 12/9/2 | 1/0/2 | 2/0/0 | 15/9/4 | 0,70 |
| delta% ≥ 30% | 8/13/6 | 2/0/1 | 0/0/2 | 10/13/9 | 0,48 |
| ≥ 0,45 × TB volume 15 nến | 10/2/4 | 0/0/3 | 0/0/2 | 10/2/9 | 0,65 |
| ≥ 1,4 × độ lệch chuẩn 15 nến | 14/4/0 | 3/0/0 | 2/0/0 | 19/4/0 | 0,90 |
| ≥ 3,4 × trung vị 15 nến | 14/0/0 | 0/0/3 | 0/0/2 | 14/0/5 | 0,85 |
| ≥ max \|delta\| 15 nến trước | 6/0/8 | 1/0/2 | 0/0/2 | 7/0/12 | 0,54 |
| ≥ phân vị 90 của 20 nến | 12/2/2 | 0/0/3 | 1/0/1 | 13/2/6 | 0,76 |

Mỗi ô: trùng/thừa/sót.

## 5. Vì sao tin luật này

1. **Cửa sổ 15 nến** hiện ra ở ba nguồn độc lập: bộ Khe (chỉ N = 15 và 16 tách sạch), bảng dưới (TB 15 nến cho F1 cao nhất ở cả NQ 0,85 và GC 0,86, cùng ngưỡng 1,2 — `out_fit_panel.txt`, `out_fit_panel2.txt`), và tham số đầu tiên `15` in trên study bảng dưới.
2. **Kiểm chéo.** N và K tìm trên bộ Khe (GC). Bộ Tiêu đề chấm sau, có cả NQ: 5 nến tô có tỉ số 2,08 – 2,52; 17 nến không tô còn lại (ngoài 2 ca ngược chiều ở mục 3) đều có tỉ số ≤ 1,12.
3. **Điều kiện cùng chiều nến** có 2 ca trực tiếp trong bộ Tiêu đề: GC 05/11 17:50 UTC (delta +73, tỉ số 2,19, nến giảm) và GC 06/11 04:56 UTC (delta +16, tỉ số 2,58, nến giảm) đều có Green = 0; ca đầu đọc được cả Red = 0.
4. **Không có điều kiện delta%:** NQ 06/11 14:36 UTC delta +191 trên volume 4.791 (4%) vẫn là nến delta xanh (tỉ số 2,15). GC 05/11 09:03 UTC delta +33 / volume 229 (14%) có đoạn xanh.

## 6. Luật hiện tại lệch ở đâu

- Trong 19 nến tô của CORVEN: 9 nến trượt delta% ≥ 30%, 11 nến trượt ModZ ≥ 3 (nền 100 nến), 2 nến trượt cổng volume; cộng lại sót 15/19.
- Màu chỉ theo dấu delta, CORVEN đòi thêm cùng chiều nến.

## 7. Mật độ trên dữ liệu 90 ngày (`density.py` → `out_density.csv`)

| Mã, khung | Số nến / ngày | Hiện tại: nến tô, mỗi ngày | Đề xuất: nến tô, mỗi ngày |
|---|---|---|---|
| NQ M1 (từ 14/09) | 71.047 / 52 | 2.207 (3,1%), 42 | 9.450 (13,3%), 182 (xanh 4.711, đỏ 4.739) |
| NQ M5 | 14.210 / 52 | 46 (0,3%), 0,9 | 1.870 (13,2%), 36 |
| GC M1 | 87.362 / 65 | 5.026 (5,8%), 77 | 11.050 (12,6%), 170 (xanh 5.412, đỏ 5.638) |
| GC M5 | 17.623 / 65 | 219 (1,2%), 3,4 | 2.188 (12,4%), 34 |

Mật độ luật đề xuất ổn định giữa các ngày (NQ M1: phân vị 10–90 là 172–194 nến/ngày). Trên mẫu CORVEN: bộ Khe 14/134 = 10%, bộ Tiêu đề 5/24 = 21%.

## 8. Ca delta 89 được tô, delta 160 không tô (`case_89_160.py` → `out_case_89_160.txt`)

Dữ liệu NQ chỉ tới 25/11 nên không có đúng nến trong ảnh chụp 29/11. Cặp trùng số gần nhau nhất trong tháng 11 (NQ M1, 03/11, giờ VN):

| Nến | Volume | Delta | delta% | ModZ | Hiện tại | Tỉ số 15 nến | Đề xuất |
|---|---|---|---|---|---|---|---|
| 19:13 | 534 | +160 | 29,96% | 9,85 | không tô (trượt delta% ≥ 30%) | 3,98 | xanh |
| 19:28 | 273 | +89 | 32,6% | 4,41 | tô | 2,02 | xanh |

Trong tháng 11 có 1.860 nến |delta| ≥ 150; luật hiện tại bỏ 1.675 nến, trong đó 1.653 nến trượt delta% ≥ 30%, 923 nến trượt ModZ, 218 nến trượt cổng volume. Luật đề xuất tô 975 trong số 1.675 nến đó. Ngược lại có 177 nến |delta| ≤ 90 được luật hiện tại tô (volume trung vị 189, delta% trung vị 37%).

Luật đề xuất vẫn có thể tô nến 89 mà không tô nến 160, nhưng chỉ khi 15 nến trước nến 160 có |delta| trung bình trên 80.

## 9. Spec đề xuất

Bản tham chiếu: `rules.py` → `ref_rule`.

1. Giữ hàng đợi |delta| của 15 nến **đã đóng** gần nhất có giao dịch. Chưa đủ 15 nến: không tô.
2. Với nến đang xét: `ratio = |delta| / trung bình hàng đợi`. Trung bình = 0: không tô.
3. `ratio >= 2,0` và `delta > 0` và `close > open` → xanh. `ratio >= 2,0` và `delta < 0` và `close < open` → đỏ. Còn lại không tô.
4. Sau khi nến đóng: nộp |delta| vào hàng đợi.

Tham số: `DeltaBarBaseBars = 15`, `DeltaBarRatio = 2,0`. Bỏ `DeltaPctFloor`, `DeltaBarSigZ`, `DeltaBarVolGate` và điều kiện `MinBarVolFloor` cho nến delta. README của indicator đang ghi z ≥ 2 trong khi code là 3,0.

## 10. Chưa chắc chắn

- **K nằm trong khoảng nào đó quanh 2,0–2,08.** K từ 2,03 tới 2,08 khớp cả 19 nến; K = 2,0 thừa 1 nến (GC 05/11 09:16 UTC, tỉ số 2,02, lệch 1 hợp đồng là đổi kết quả). Chọn 2,0 vì là số tròn; chưa có nến nào nằm giữa 2,02 và 2,08 để phân xử.
- **Đáp án ít nến tô:** 19 nến tô, trong đó NQ chỉ 2. NQ không có nến "không tô" nào có tỉ số trên 1,10 để thử ngưỡng.
- Nền gồm hay không gồm nến đang xét: không gồm tách sạch, gồm thì chồng lấn 1 nến. Nghiêng về không gồm, chưa chắc tuyệt đối.
- Điều kiện cùng chiều nến dựa trên tên subgraph và 2 ca ở dòng tiêu đề. Bộ Khe không nhìn được màu ngược chiều nến. Nến doji (close = open) chưa có ca nào.
- "Nến tăng" tính theo close > open (giá mở thật). Chưa có ca phân biệt với close > giá đóng nến trước.
- Chỉ có chart M1. Khung M5 trở lên giả định cùng luật với 15 nến của khung đó; ảnh GC M5 18/11 không lộ đoạn tô nào để kiểm.
- Bảng dưới `CC Delta Bar` chỉ khớp F1 0,85 với ngưỡng 1,2 × TB 15 nến; còn khoảng 15% cột chưa giải thích (có cột xanh với delta chỉ +8, +9, có thể dùng delta trong nến mà dữ liệu của mình không có). Không ảnh hưởng luật nến delta.
- Chưa tra tài liệu Sierra trên web vì study là bản tự viết, tên subgraph đã đủ.

## 11. File

- Trích đáp án: `green_scan.py` (dò mảng xanh lá) → `gap_scan.py` → `gap_samples.csv` → `build_gt_candle.py` → `gt_candle.csv`; `header_gt.py` → `gt_header.csv`; `panel_scan.py` → `panel_bars.csv` → `build_gt.py` → `gt_panel.csv`.
- Ảnh soát: `dbg_sheet.py`, `review_sheet.py`, thư mục `dbg/`.
- Luật và đo: `feats.py`, `rules.py`, `fit_candle.py`, `fit_panel.py`, `fit_panel2.py`, `eval_all.py`, `density.py`, `case_89_160.py`; kết quả `out_*.csv`, `out_*.txt`.
- Calib pixel → nến/giá dùng lại `../calib.json` (GC) và `../exh_2026-11-26/nq_calib.json` (NQ). `panel_scan.py` đọc thêm ảnh NQ 06/11 14:39–16:01 ở thư mục tạm của phiên làm việc.
