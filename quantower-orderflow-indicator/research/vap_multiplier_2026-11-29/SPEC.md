# Tự động chọn số tick mỗi hàng footprint (VAP multiplier) như tool của CORVEN — SPEC (2026-11-29)

Chỉ đo **độ khớp hiển thị** với chart Sierra của CORVEN. Chưa sửa C#, chưa commit.
Bản tham chiếu: `ref_vap.py` (thư viện chuẩn, tuần tự từng nến). File chuẩn để test C#: `golden/`.
Ký hiệu duy nhất dùng trong file: **m** = số tick mỗi hàng footprint (VAP multiplier của Sierra).

## 0. Kết luận ngắn

1. **Không phân xử được band bằng dữ liệu đang có.** Mọi đáp án CORVEN trong kho (05–18/11) có trước khi có tool, và khớp nhất với m **cố định theo mã** (NQ 8, GC 2 ở cả M1 lẫn M5). Band 8–16 tái tạo được NQ M1 = 8 và GC M1 = 2 nhưng cho GC M5 = 5 (đáp án: 2). Band 20–35 tái tạo được GC M5 = 2 nhưng cho NQ M1 = 3–4 và GC M1 = 1. Ảnh tool của CORVEN (m 20, 19,6 hàng, band 20–35, đề xuất 14) đúng công thức `làm tròn(20 × 19,6 / 27,5) = 14`; biên độ suy ra khoảng 370 tick mỗi nến, cỡ NQ M15–M30, không phải M1.
2. Giả thuyết giải thích được cả 4 bằng chứng: **M1 dùng 8–16, từ M5 trở lên dùng 20–35**. Đề xuất lấy làm mặc định, kèm 2 ô Target Min / Target Max để người dùng gõ đúng số CORVEN đang đặt. Chỉ có 4 điểm dữ liệu, nên **cần hỏi CORVEN một câu**: band 20–35 dùng cho mọi chart hay riêng khung lớn.
3. Trên đáp án cũ, m tự động **kém** m cố định theo mã (kiệt sức trùng 60, thừa 42, sót 35 so với 82 / 35 / 13), vì chart cũ của CORVEN không đổi m trong ngày. Đây là giá phải trả của việc tự đổi m, không sửa được bằng tham số. Nên giữ một ô "m cố định (0 = tự động)".
4. Căn hàng: hàng = **bội số gần nhất của m, nửa thì làm tròn lên**: `row = floor((tick + m div 2) / m)`. Khớp NQ m 8 (hàng bắt đầu ở tick ≡ 4 mod 8) và GC m 2 (tick lẻ). Cách "Round Up" trong file .cpp **không** phải cách Sierra căn hàng thật trên NQ (kiệt sức F1 0,60 so với 0,78; vùng stacked imbalance 7/10 so với 10/10).
5. Một bộ luật theo hàng cho mọi mã: chấm theo luật `NqRows`, stacked imbalance theo hàng, kiệt sức theo `ExhRowGrid`. Với vàng, chấm theo hàng 2 tick khớp CORVEN tốt hơn luật từng tick hiện tại (GC M1: F1 0,83 so với 0,72).
6. m đổi khoảng 12 lần mỗi ngày ở M1, 4–5 lần ở M5, 0,4–2 lần ở M15 trở lên; gần như không nhấp nháy (≤ 3%) nếu giữ m khi đề xuất lặp vòng. Thêm **mốc neo** (đặt lại sau khoảng trống ≥ 30 phút) để m không phụ thuộc điểm bắt đầu nạp lịch sử quá một phiên.
7. Khi m đổi, **phải tính lại nền** của các nến trước theo m mới: nền lẫn lệch trên 25% ở khoảng 90% lần đổi (M1) và làm 24–37% nến trong 20 nến sau lần đổi ra chấm khác.
8. Big Trade giữ nguyên theo từng tick. Vị trí chấm giữ tâm hàng kẹp trong [low, high].

## 1. Band nào giải thích bằng chứng cũ (`t1_bands.py`, `t2_fit.py`)

Số hàng trung bình của 50 nến đã đóng trước thời điểm, đếm đúng cách của tool:

| Mẫu (giờ UTC) | Biên độ TB (tick) | m 1 | m 2 | m 4 | m 8 | m trong band 8–16 | m trong band 20–35 | Bằng chứng cũ |
|---|---|---|---|---|---|---|---|---|
| NQ M1 06/11 07:39 | 75 | 76 | 38,5 | 19,8 | 10,4 | 6–10 | 3 | 8 |
| NQ M1 06/11 09:01 | 79 | 80 | 40,6 | 20,8 | 10,8 | 6–11 | 3–4 | 8 |
| NQ M1 06/11 12:32 | 91 | 92 | 46,5 | 23,7 | 12,4 | 7–12 | 3–4 | 8 |
| NQ M1 06/11 14:30 | 112 | 113 | 56,7 | 28,9 | 15,0 | 8–16 | 4–5 | 8 |
| GC M1 05/11 08:37 | 21 | 22 | 11,6 | 6,2 | 3,5 | 2–3 | 1 | 2 |
| GC M1 05/11 14:00 | 22 | 23 | 12,0 | 6,5 | 3,7 | 2–3 | 1 | 2 |
| GC M1 06/11 08:00 | 19 | 20 | 10,8 | 5,9 | 3,5 | 2 | 1 | 2 |
| GC M1 06/11 14:00 | 46 | 47 | 24,0 | 12,6 | 6,8 | 4–6 | 2 | 2 |
| GC M5 18/11 12:15 | 45 | 46 | 23,3 | 12,1 | 6,6 | 3–6 | 2 | 2 (kiệt sức 10/11; m 1: 10/11 nhưng thừa 6) |
| GC M5 18/11 14:20 | 51 | 52 | 26,6 | 13,8 | 7,4 | 4–7 | 2 | 2 |

Đáp án kiệt sức GC M1 nằm ở 05/11 08:00–21:00 và 06/11 00:00–13:00 UTC, tức phần lớn lúc biên độ khoảng 20 tick.

m tự động trên chính các nến có đáp án (chuỗi nhân quả, có mốc neo):

| Band | NQ M1 ảnh 06/11 | NQ M1 các khung Meet | GC M1 | GC M5 |
|---|---|---|---|---|
| 8–16 | 7 | 7–10 (trung vị 7) | 1–4 (trung vị 2) | 5 |
| 10–20 | 5–7 | 5–7 | 1–3 (2) | 4 |
| 12–24 | 5 | 5–7 | 1–3 (1) | 3–4 |
| 16–30 | 4 | 4–5 | 1–2 (1) | 2 |
| 20–35 | 3–4 | 3–4 | 1–2 (1) | 2 |

## 2. Khớp hiển thị với đáp án CORVEN (`t6_final.py` → `out_final_fit.csv`, `t2_fit.py` → `out_fit.csv`)

Kiệt sức: mình / trùng / thừa / sót. Chấm: số chấm mình, R = tỉ lệ chấm CORVEN có chấm mình trùng, P = tỉ lệ chấm mình trùng chấm CORVEN. Stacked imbalance: số vùng mình trong 14:39–16:01 VN và số vùng CORVEN (10) có vùng mình trùng.

| Luật | Kiệt sức NQ ảnh (8 dấu) | Kiệt sức NQ Meet (24) | Kiệt sức GC M1 (52) | Kiệt sức GC M5 (11) | Kiệt sức tổng (95) | Chấm NQ ảnh (95) | Chấm GC M1 (885) | Stacked imbalance NQ |
|---|---|---|---|---|---|---|---|---|
| Hiện tại của indicator | 9/7/2/1 | 31/21/10/3 | 66/44/22/8 | 11/10/1/1 | 82/35/13 (F1 0,77) | 73, R 0,68, P 0,88 | 482, R 0,60, P 0,90 (từng tick) | 19 vùng, 10/10 |
| m cố định NQ 8, GC 2, luật hàng chung | 9/7/2/1 | 31/21/10/3 | 66/44/22/8 | 11/10/1/1 | 82/35/13 (0,77) | 73, R 0,68, P 0,88 | 629, R 0,74, P 0,96 | 17 vùng, 10/10 |
| **Tự động mặc định (M1 8–16, từ M5 20–35)** | 11/6/5/2 | 30/17/13/7 | 50/27/23/25 | 11/10/1/1 | 60/42/35 (0,61) | 83, R 0,65, P 0,80 | 543, R 0,64, P 0,94 | 20 vùng, 8/10 |
| Tự động 8–16 mọi khung | 11/6/5/2 | 30/17/13/7 | 50/27/23/25 | 4/4/0/7 | 54/41/41 (0,57) | 83, R 0,65, P 0,80 | 543, R 0,64, P 0,94 | 20 vùng, 8/10 |
| Tự động 20–35 mọi khung | 17/5/12/3 | 69/22/47/2 | 110/34/76/18 | 11/10/1/1 | 71/136/24 (0,47) | 182, R 0,85, P 0,58 | 721, R 0,67, P 0,88 | 48 vùng, 8/10 |

Cách đọc:
- Dòng "m cố định" là trần trên của đáp án cũ, vì chart cũ không đổi m. Tự động thua chủ yếu ở GC M1: phiên Á m tự động về 1, phiên Mỹ lên 3–4, còn chart CORVEN đứng ở 2.
- Một m cố định chung cho mọi mã (1, 2, 3, 4, 6, 8, 10, 12) đều kém hơn: kiệt sức F1 0,22–0,55 (`out_fit.csv`).
- Chưa có chart CORVEN nào chụp **sau khi có tool** kèm bảng tool, nên chưa kiểm được chế độ tự động trên dữ liệu đúng nghĩa. Cần 1 ảnh M1 có bảng tool.

Căn hàng (`t2b_align.py` → `out_align.csv`), m cố định, số cộng trước khi chia:

| Mã, m | Số cộng | Kiệt sức trùng/thừa/sót | Stacked imbalance |
|---|---|---|---|
| NQ 8 | 4 (bội gần nhất) | 28/12/4, F1 0,78 | 19 vùng, 10/10 |
| NQ 8 | 7 (Round Up của .cpp) | 22/19/10, F1 0,60 | 20 vùng, 7/10 |
| NQ 8 | 0, 1, 2, 3, 5, 6 | F1 0,57–0,74 | 5–9/10 |
| GC M1 2 | 1 (bội gần nhất) | 44/22/8, F1 0,75 | |
| GC M1 2 | 0 | 34/31/18, F1 0,58 | |
| GC M5 2 | 1 / 0 | 10/1/1 và 11/2/0 | không phân biệt được (26 nến) |

Sàn volume của stacked imbalance theo hàng (NQ ảnh, m 8): sàn 1 → 19 vùng 10/10; sàn 2 → 18, 10/10; **sàn 3 → 17, 10/10**; sàn 4 → 14, 7/10; sàn 5 → 11, 5/10. Vàng không có đáp án vùng; mật độ GC M1 tự động 8–16: sàn 1 → 0,37 vùng/nến, sàn 3 → 0,18, sàn 5 → 0,09 (hiện tại theo tick sàn 5: 0,12). Đề xuất **sàn 3 cho mọi mã**; số này nằm sát mép (sàn 4 mất 3 vùng CORVEN) và chỉ dựa trên 10 vùng.

## 3. Độ ổn định trên 90 ngày (`t3_stability.py` → `out_stability.csv`)

Chế độ "giữ + neo" (mục 5). Hội tụ = số nến để chuỗi bắt đầu muộn trùng hẳn chuỗi gốc (12 điểm bắt đầu).

| Mã, khung, band | m phân vị 5/25/50/75/95 | Lần đổi mỗi ngày | Nến giữa 2 lần đổi (trung vị) | Nhấp nháy | Hội tụ trung vị / lớn nhất |
|---|---|---|---|---|---|
| NQ M1, 8–16 | 2/3/5/7/12 | 12,4 | 73 | 1,6% | 131 / 600 |
| NQ M5, 20–35 | 2/3/4/6/10 | 5,2 | 38 | 0,7% | 57 / 294 |
| NQ M15, 20–35 | 5/6/8/11/16 | 2,0 | 39 | 0% | 55 / 106 |
| NQ M30, 20–35 | 7/9/11/15/23 | 1,0 | 46 | 0% | 56 / 94 |
| NQ H1, 20–35 | 10/12/16/21/32 | 0,8 | 23 | 0% | 49 / 68 |
| GC M1, 8–16 | 1/1/2/2/3 | 12,7 | 81 | 2,9% | 40 / 40 |
| GC M5, 20–35 | 1/2/2/2/3 | 4,0 | 48 | 3,1% | 40 / 72 |
| GC M15, 20–35 | 2/3/3/4/4 | 1,0 | 59 | 0% | 40 / 70 |
| GC M30, 20–35 | 3/4/4/5/5 | 0,5 | 63 | 0% | 40 / 74 |
| GC H1, 20–35 | 5/5/6/7/8 | 0,4 | 48 | 0% | 40 / 63 |

- Nhấp nháy = đổi A → B rồi quay lại A trong 10 nến, tính trên số lần đổi.
- Không giữ m (nến nào cũng tính lại từ m = 1): 25–70 lần đổi mỗi ngày ở M1, nhấp nháy 20–55%. Loại.
- Giữ m nhưng không neo: hội tụ lớn nhất 3.295 nến (NQ M5, band 8–16), 3.452 nến (NQ M15). Có neo: không quá một phiên.
- NQ M1 chỉ lên m 8 ở giờ sôi động; cả ngày trung vị là 5, phiên Á 2–3.

Mật độ dấu 20 ngày cuối (`t5_base_density.py` → `out_density.csv`), dấu mỗi nến:

| Mã, khung | Chấm: hiện tại → tự động mặc định | Stacked imbalance (sàn 3) | Kiệt sức |
|---|---|---|---|
| NQ M1 | 0,51 → 0,67 | 0,14 → 0,17 | 0,079 → 0,078 |
| NQ M5 | 0,96 → 1,38 | 0,18 → 0,25 | 0,245 → 0,315 |
| NQ M15 | 2,31 → 1,80 | 0,19 → 0,11 | 0,49 → 0,38 |
| NQ M30 | 4,64 → 2,27 | 0,21 → 0,08 | 0,67 → 0,41 |
| GC M1 | 0,68 → 0,82 | 0,12 → 0,18 | 0,058 → 0,069 |
| GC M5 | 1,36 → 2,06 | 0,38 → 0,41 | 0,23 → 0,28 |
| GC M15 | 1,62 → 1,50 | 0,62 → 0,22 | 0,45 → 0,35 |
| GC M30 | 1,71 → 1,37 | 0,76 → 0,13 | 0,62 → 0,40 |

Chart GC M5 của CORVEN 18/11 có 0,42 dấu kiệt sức mỗi nến; band 8–16 ở M5 chỉ cho 0,11 (GC) nên không hợp, band 20–35 cho 0,28.

## 4. Nền khi m đổi (`t5_base_density.py` → `out_base_recalc_vs_mixed.csv`)

"Nền lẫn" = mỗi nến nộp nền theo m lúc nó đóng. "Tính lại" = nền của nến đang xét luôn tính theo m của nến đó trên dữ liệu từng tick của các nến trước.

| Mã, khung, band | Tỉ số nền lẫn / tính lại ngay sau lần đổi (phân vị 10/50/90) | Lần đổi lệch trên 25% | Nến khác chấm trong 20 nến sau lần đổi | Nến khác chấm ngoài đó | Nến khác kiệt sức (mọi nến) |
|---|---|---|---|---|---|
| NQ M1, 8–16 | 0,68 / 0,80 / 1,56 | 92% | 23,9% | 0% | 0,69% |
| NQ M5, 20–35 | 0,68 / 0,83 / 1,49 | 83% | 28,6% | 0% | 2,54% |
| GC M1, 8–16 | 0,52 / 1,06 / 1,92 | 97% | 25,0% | 0% | 0,69% |
| GC M5, 20–35 | 0,51 / 1,10 / 1,99 | 98% | 52,2% | 0% | 3,21% |

Khuyến nghị: **tính lại**. Chi phí: giữ ô gốc của 20 nến đóng gần nhất, gom lại 20 nến mỗi lần m đổi (vài lần mỗi ngày).

## 5. Thuật toán

Mọi phép chia nguyên là **làm tròn xuống đúng với số âm** (`CellBigLogic.FloorDiv`); `CeilDiv(a, b) = −FloorDiv(−a, b)`; `m div 2` là chia nguyên của số dương. Làm tròn số thực: `Floor(x + 0,5)`, không dùng `Math.Round`. Giá → tick: `(long)Math.Round(price / tickSize)` như hiện nay.

### 5.1 Hằng số

| Tên | Giá trị | Ghi chú |
|---|---|---|
| Lookback | 50 nến đã đóng | như tool |
| MinValid | 40 | như tool |
| WarmMin | 5 | số nến đóng tối thiểu để bắt đầu tính (mục 5.3) |
| Band mặc định | nến dưới 5 phút hoặc không phải nến thời gian: 8–16; từ 5 phút trở lên: 20–35 | 2 ô Target Min / Target Max, 0 = mặc định theo khung |
| m cố định | 0 = tự động; số dương = dùng số đó | 1 ô |
| Hạt giống theo mã | NQ, MNQ: 8; GC, MGC: 2; mã khác: 1 | dùng khi chưa đủ 5 nến đóng |
| MaxIter | 16 | số vòng "chỉnh rồi check lại" tối đa |
| Trần m | 1.000.000 | chỉ để chặn tràn số |
| Khoảng trống mốc neo | số phút một nến + 30 phút (nến không phải thời gian: 30 phút) | |
| Chấm | k 1,8; lớn hơn hẳn hàng kề ±1; không che; sàn = ô "Sàn tối thiểu" (9); nền 20 nến, cần ≥ 5 | như `NqRows` |
| Stacked imbalance | tỉ lệ và số hàng liên tiếp lấy từ ô người dùng (250%, 3); sàn volume bên áp đảo 3 | hiện NQ sàn 1, vàng theo tick sàn 5 |
| Kiệt sức | 3 hàng; ≤ 0,35 × nền hàng; volume nến ≥ 0,80 × nền volume; râu ≥ 2 hàng; nền `DesiredBaseBars()` nến, cần ≥ 5 | như `ExhRowGrid` |

### 5.2 Đếm hàng của một nến (đúng file .cpp, chế độ Round Up)

`Li(m) = CeilDiv(highTick, m) − CeilDiv(lowTick, m) + 1`. Bỏ nến có high < low, hoặc high = low = 0, hoặc Li < 1. Nến high = low hợp lệ, Li = 1.
`Avg(m) = tổng Li(m) / số nến hợp lệ` trên cửa sổ (tối đa 50 nến **đã đóng** gần nhất, mọi nến của chart kể cả nến chưa có footprint).

Lưu ý: tool đếm kiểu Round Up còn hàng thật căn theo bội gần nhất (mục 5.5); hai cách đếm lệch nhau nhiều nhất 1 hàng mỗi nến. Giữ cách đếm của tool để số hiện ra trùng bảng của CORVEN.

### 5.3 m cho nến mới (gọi một lần khi nến mở; m không đổi trong suốt đời nến đó)

Trạng thái: `m` hiện tại, vòng 50 cặp (high, low), `closed` = tổng số nến đã đóng, giờ mở của nến trước.

1. `anchor` = có nến trước **và** (giờ mở nến này − giờ mở nến trước) ≥ khoảng trống mốc neo.
2. `closed < 5`: `m = hạt giống`, xong.
3. `need = 40` nếu `closed ≥ 40`, ngược lại `5`. Số nến hợp lệ trong cửa sổ `< need`: giữ `m`, xong.
4. `m0 = 1` nếu `anchor`, ngược lại `m0 = m`. `m = Settle(m0)`.
5. Nếu ô "m cố định" > 0: nến dùng số đó (trạng thái tự động vẫn chạy ngầm như trên).

Sau khi nến đóng: nộp (high, low) vào vòng, `closed += 1`.

**Suggest(m, avg)**, một lần đọc bảng tool, `mid = (Tmin + Tmax) / 2`:
- `Tmin ≤ avg ≤ Tmax` → trả `m` (Keep).
- `est = (int)Floor(m × (avg / mid) + 0,5)`; `est < 1` → 1.
- `avg > Tmax` (Increase): `est ≤ m` → `est = m + 1`; `est > trần` → trần.
- `avg < Tmin` (Decrease): `est ≥ m` → `est = max(1, m − 1)` (đang ở 1 thì trả 1 = Keep).

**Settle(m0)**, "chỉnh rồi check lại":
```
m = m0; seen = {}
lặp tối đa 16 lần:
    avg = Avg(m); est = Suggest(m, avg)
    nếu est == m: trả m
    seen[m] = avg
    nếu est có trong seen:                       # đề xuất lặp vòng, không m nào vào được band
        nếu m0 == m hoặc m0 == est: trả m0        # giữ m đang dùng
        trả m hoặc est, cái nào có |avg − mid| nhỏ hơn; bằng nhau lấy số lớn hơn
    m = est
trả m
```
Thứ tự phép tính số thực phải giữ đúng: `avg = (double)tổng / số nến`, rồi `m * (avg / mid)`.

Ca lặp vòng có thật: band 20–35 có tỉ lệ max/min 1,75 < 2 nên m 1 cho 36 hàng (Increase → 2) còn m 2 cho 18,5 hàng (Decrease → 1). Không giữ m đang dùng thì nhấp nháy 23–28% số lần đổi.

### 5.4 Trạng thái ban đầu

- Dưới 5 nến đóng: hạt giống theo mã. Trong giai đoạn này chấm và kiệt sức chưa có nền nên chỉ stacked imbalance bị ảnh hưởng.
- 5 đến 39 nến đóng: chạy đúng mục 5.3 với mọi nến đang có (yêu cầu tối thiểu 5 thay cho 40).
- Từ 40 nến: đúng tool.
- m của vài chục nến đầu phụ thuộc điểm bắt đầu nạp; từ mốc neo đầu tiên sau 40 nến thì không còn phụ thuộc. Chuỗi 24/7 không có khoảng trống thì không có mốc neo (chấp nhận).

### 5.5 Hàng giá

```
row(tick)        = FloorDiv(tick + m div 2, m)
rowLowTick(row)  = row × m − m div 2
rowHighTick(row) = rowLowTick(row) + m − 1
tâm hàng (tick)  = rowLowTick(row) + (m − 1) / 2,0
```
m 8: hàng [8k − 4, 8k + 3], trùng `NqRows` (hàng bắt đầu ở tick ≡ 4 mod 8), chỉ số hàng lệch +1 so với `NqRows.RowOf`. m 2: hàng {2k − 1, 2k}, trùng `ExhRowGrid` (2, 1). m 1: từng tick.
Gộp theo hàng: cộng Ask, Bid, Volume của các ô volume > 0.

### 5.6 Nền theo hàng (tính lại khi m đổi)

Giữ **ô gốc theo tick** (tick, Bid, Ask, Volume) của `max(20, DesiredBaseBars())` nến đóng gần nhất có giao dịch (có ít nhất một ô volume > 0), kể cả nến high = low. Nộp sau khi nến đóng, sau khi đã xét nến đó.
Thống kê của một nến theo m: gộp hàng → `trung vị volume hàng`, `volume TB mỗi hàng = tổng / số hàng`, `tổng volume` (cộng theo hàng tăng dần). Nhớ kèm m; m khác thì tính lại.
- Nền chấm = trung bình `trung vị volume hàng` của 20 nến gần nhất trong hàng đợi (cộng từ cũ tới mới), cần ≥ 5 nến, phải > 0.
- Nền kiệt sức = trung bình `volume TB mỗi hàng` và trung bình `tổng volume` của `DesiredBaseBars()` nến gần nhất, cần ≥ 5 nến.

### 5.7 Chấm (như `NqRows` + `CellBigLogic.Evaluate` với cửa sổ ±1 hàng, không che)

`ngưỡng = max(1,8 × nền chấm, sàn)`. Hàng r có chấm đỏ khi Bid(r) > 0, Bid(r) ≥ ngưỡng, và Bid(r) > Bid(r − 1), Bid(r) > Bid(r + 1) (hàng vắng = 0). Chấm xanh tương tự với Ask. Trả xanh (hàng tăng dần) rồi đỏ.
Giá vẽ = tâm hàng × tickSize, kẹp trong [low, high] của nến. Khoảng tick của chấm (cho tô tím stop hunt, gộp): [rowLowTick, rowHighTick].

### 5.8 Stacked imbalance theo hàng

Mảng Ask, Bid từ hàng thấp nhất tới hàng cao nhất có giao dịch (hàng trống = 0), rồi `StackedImbalanceCalc.Detect` như đang gọi cho NQ, với sàn 3. Vùng: giá dưới = `rowLowTick(hàng thấp nhất) × tickSize`, giá trên = `rowLowTick(hàng cao nhất) × tickSize` (giữ cách vẽ hiện tại của NQ).

### 5.9 Kiệt sức theo hàng

`ExhRowGrid.Detect` với hàng của mục 5.5 (g = m), nền của mục 5.6. Giá dấu và luật quét râu giữ nguyên.

### 5.10 Ca biên

- Nến high = low: Li = 1; không kiệt sức; vẫn có thể có chấm (1 hàng); vẫn nộp nền.
- Nến không có footprint: vẫn nộp (high, low) cho m; không dấu; không nộp nền.
- Tick âm: mọi công thức dùng chia làm tròn xuống nên vẫn đúng.
- Khung không phải thời gian (phút ≤ 0): band 8–16, khoảng trống mốc neo 30 phút, nền kiệt sức 20 nến.
- Target Min > Target Max hoặc ≤ 0: dùng mặc định theo khung.
- Chế độ "Không theo CORVEN (thống kê)": không đổi, vẫn theo từng tick.
- Khoá cache: thêm band, m cố định và phiên bản luật; m của từng nến phải nằm trong dữ liệu niêm phong của nến đó.

## 6. Big Trade và phần khác

- **Big Trade (`BigTradeWhale`) giữ theo từng tick, vẽ đúng giá khớp.** Cỡ một lệnh đơn không cộng được theo hàng (lệnh lớn nhất của hàng = lớn nhất của các tick, không phải tổng), ngưỡng lấy từ hàng đợi mọi mức giá nên không phụ thuộc m, và tâm vòng trên chart GC M5 của CORVEN không nằm trên lưới hàng. Khoảng gộp vòng giữ nguyên.
- Tô tím stop hunt cho chấm: dùng khoảng tick của hàng (mục 5.7).
- Chữ rê chuột của chấm nên ghi m, vd "hàng 8 tick".
- Nên hiện một dòng nhỏ như bảng tool: m đang dùng, số hàng TB, band.
- Đánh dấu "đấu giá chưa xong" và các dấu riêng của người dùng: chưa đụng tới.

## 7. Chưa chắc chắn

- Band thật CORVEN dùng cho từng khung: chỉ suy từ 4 bằng chứng. Mốc 5 phút tách hai band là đoán (chưa có chart M2, M3).
- Căn hàng mới kiểm với m 8 và m 2; m lẻ suy từ quy tắc bội gần nhất.
- Luật chấm, kiệt sức được fit ở khoảng 10–12 hàng mỗi nến; ở 20–35 hàng mỗi nến mới chỉ kiểm được kiệt sức trên 26 nến GC M5.
- Chấm GC M5: mọi phương án đều kém (P khoảng 0,3) vì chấm CORVEN chồng nhau, không đếm được.
- Sàn stacked imbalance 3 cho vàng: không có đáp án.
- Chưa có dữ liệu MGC, MNQ.

## 8. Đối chiếu C# = Python

```
python ref_vap.py --levels <fp.csv> --tick 0.25 --symbol NQZ26 --minutes 1 --from "2026-11-04 00:00" --to "2026-11-06 23:59" --out-m m.csv --out-marks marks.csv
```
`--from/--to` cắt file trước khi chạy (chuỗi m bắt đầu từ nến đầu của đoạn cắt). File m: `t,m,avg_levels`. File dấu: `t,kind,price,price_hi,value` với kind `dotB`, `dotS` (price = giá vẽ, value = Ask hoặc Bid của hàng), `siB`, `siS` (price, price_hi = hai mép vùng, value = số hàng), `exhT`, `exhB` (price = high hoặc low).

| File chuẩn | Lệnh | Nến | m | Lần đổi | Chấm xanh/đỏ | Vùng buy/sell | Kiệt sức đỉnh/đáy |
|---|---|---|---|---|---|---|---|
| `golden/m_NQ_M1_1104-1106.csv`, `golden/marks_NQ_M1_1104-1106.csv` | file NQ 90 ngày, cắt 04–06/11, phút 1 | 4.080 | 3–21 | 33 | 1.246 / 1.269 | 331 / 318 | 191 / 174 |
| `golden/m_GC_M1_1104-1106.csv`, `golden/marks_GC_M1_1104-1106.csv` | file GC 90 ngày, cắt 04–06/11, phút 1 | 4.059 | 1–4 | 45 | 1.831 / 1.749 | 315 / 358 | 159 / 169 |
| `golden/m_GC_M5_1108-1118.csv`, `golden/marks_GC_M5_1108-1118.csv` | file GC 9d16h (M5), cả file, phút 5 | 2.127 | 1–3 | 30 | 2.216 / 2.083 | 470 / 395 | 286 / 288 |
| `golden/m_NQ_M1_1104-1106_band20-35.csv` | như dòng 1, thêm `--target-min 20 --target-max 35` | 4.080 | 1–10 | 48 | | | |

Bản đo (`vapsim.py` + `rules.py`, viết độc lập) và `ref_vap.py` cho cùng điểm số trên mọi mẫu.

## 9. File

- Chuẩn: `ref_vap.py`, `golden/`.
- Đo: `vapsim.py` (mô phỏng tool), `rules.py` (luật theo hàng), `gt.py` (đáp án + chấm điểm), `common.py` (nạp dữ liệu, cache ở thư mục tạm của máy).
- Script: `t1_bands.py`, `t2_fit.py`, `t2b_align.py`, `t3_stability.py`, `t5_base_density.py`, `t6_final.py`.
- Kết quả: `out_fit.csv`, `out_final_fit.csv`, `out_align.csv`, `out_stability.csv`, `out_base_recalc_vs_mixed.csv`, `out_density.csv`.
