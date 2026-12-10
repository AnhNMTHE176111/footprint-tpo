# SPEC-V2 — Zone Fabio + xác nhận footprint CORVEN trên M1 (NQ)

> Fable viết 2026-12-10 cho Opus implement + test. Yêu cầu người học: "dùng zone Fabio, dùng footprint CORVEN đã dạy để xác nhận; xong thì review từng SL rồi tối ưu, cứ round như vậy."
> Nguồn luật zone: [SPEC.md](../SPEC.md) (bản Fabio vòng trước). Nguồn luật xác nhận: [SPEC-SETUP-NQ.md](../../benzo-trader/research/nq_setup_2026-11-26/SPEC-SETUP-NQ.md) Tầng D, E (lời CORVEN đã mã hoá).
> Script đo và file tham chiếu của Fable: [fable_v0/](fable_v0/). Fable **chỉ đọc dòng có giờ < 2026-11-07** (nến, footprint, tín hiệu).
> **Đây là luật đang tối ưu trên TRAIN. Mọi số TRAIN trong file này không phải bằng chứng lợi thế.** Chỉ TEST (chạy một lần, mục 9) mới được dùng để kết luận.

## 0. Tóm tắt thiết kế vòng 0

- **Zone (giữ của Fabio):** VAH / POC / VAL của 5 phiên RTH trước + VAH / VAL của profile đang hình thành; vùng = mốc ± Z; VAH chỉ sell, VAL chỉ buy, POC theo hướng ưu tiên; lệnh đánh ngược phải còn ≥ 2R tới POC đích. Thêm một luật vị trí: giá phải **đi tới vùng từ đúng phía** (lỗi đã thấy trên chart SL vòng trước: buy ở VAL sau khi giá chạy 240 điểm từ dưới lên xuyên vùng).
- **Xác nhận (CORVEN, nến M1 đã đóng):** nến tín hiệu đóng đẹp + delta cùng phe ≥ 1× trung bình 20 nến + có chấm cùng phe trong chính nến đó + thêm ≥ 1 tín hiệu thứ hai trong 3 nến gần nhất (**hấp thụ** / kiệt sức / stop hunt / stacked mới) + không bị kiệt sức ngược hướng chặn.
- **Hấp thụ ("thằng to thất bại")** là tín hiệu thứ hai mới, gắn với vùng: phe kia có chấm lớn tại vùng mà nến tín hiệu đóng vượt giá chấm đó (họ đang lỗ).
- **Lệnh (CORVEN):** market ở open nến M1 kế tiếp; SL sau cực trị 3 nến và sau mép xa của vùng, cộng 2 điểm, sàn 5 điểm; TP 2R; một lệnh mở; mốc vừa SL thì khoá tới hết ngày.
- **Khung giờ: 03:00 → 15:30 New York** (phiên Âu + Mỹ), bỏ 09:30–09:49. Đóng hết lệnh 15:55.
- Bỏ so với bản cũ: bong bóng ô 1 tick ≥ 60, điểm kích hoạt M5, sổ Momentum, sổ kích hoạt trần.

### Vì sao chọn như vậy
| Quyết định | Lý do |
|---|---|
| Khung giờ 03:00–15:30, không chỉ RTH | Đếm tần suất (không nhìn lời lỗ): RTH chỉ 0,42 ứng viên/ngày ⇒ TEST 16 ngày được ~6 lệnh, không kiểm định nổi. Từ 03:00: 1,97/ngày. Mốc các phiên trước đã cố định từ 16:00 hôm trước nên dùng được ở phiên Âu; CORVEN đánh cả ba phiên; giờ người học ngồi máy (tối VN) rơi vào khoảng này. Phiên Á bỏ vì mỏng, chi phí 1 điểm quá nặng so với stop. Lưu ý trung thực ở mục 11 (đã thấy lời lỗ bản RTH trước khi đổi). |
| Bỏ 09:30–09:49 | `TB\|delta\|20` lúc đó tính trên nến trước giờ mở (delta nhỏ) nên cổng delta gần như ai cũng qua. |
| SL/TP theo CORVEN, không theo Fabio | Xác nhận ở M1 thì stop phải đi theo khung M1. Stop M5 cũ trung vị 44 điểm, TP 2R = 88 điểm, quá xa so với phản ứng tại một mốc; stop mới trung vị 25 điểm. |
| Giữ luật đích ≥ 2R cho lệnh đánh ngược | Trùng ý cả hai nguồn: Fabio "đích tự nhiên gần hơn 2R thì chưa đáng vào", CORVEN "không 2R thì không chơi". |
| Giữ luật hướng VAH sell / VAL buy / POC theo bias | Người học yêu cầu dùng zone Fabio. Không thêm lệnh "Break rồi retest" kiểu CORVEN tại VAH/VAL. |
| Trần stop = 1,0 × `medr` phiên trước (không dùng 3 × mbr của CORVEN) | `mbr` 100 nến lúc đầu phiên Mỹ còn chứa nến trước giờ mở ⇒ trần co lại, thành bộ lọc giờ ẩn. `medr` cùng thước với Z (Z = 0,25 medr ⇒ trần = 4Z), trung vị 34 điểm ≈ 3 × mbr phiên Mỹ (35). |
| Chấm cùng phe phải nằm đúng nến tín hiệu; mọi cửa sổ = 3 nến | Đúng chữ CORVEN ("delta buy với bóng xanh phải vào"), đúng `W` của SPEC-SETUP-NQ. Bản nới (chấm trong 3 nến, hấp thụ trong 10 nến) cho 4,6 ứng viên/ngày nhưng là số agent tự nới ⇒ không dùng. |

## 1. Dữ liệu

1. Nến + footprint: đúng [SPEC.md](../SPEC.md) mục 1.1–1.4 (ghép A/B tại 2026-11-04, `fabio_bot.load_raw`, `build_days`). Phiên đầy đủ, profile, VA, bias, `medr`, Z, `backs` (D1…D5): **dùng nguyên `fabio_bot.build_days` + `assign_context`, không viết lại.**
2. **Dãy nến M1 liên tục** `G` = mọi nến trong `_bars.csv` đã ghép (mọi giờ), xếp theo giờ, chỉ số toàn cục `i`. Cột dùng: open, high, low, close, `delta`. "Nến trước" = nến liền trước **trong file** (phút không có giao dịch thì không có nến).
3. `TB|delta|20`[i] = trung bình `|delta|` của 20 nến `i−20 … i−1` trong `G` (không gồm nến i).
4. **Phiên giao dịch của ngày d** (d phải là phiên RTH đầy đủ và là ngày giao dịch): các nến `G` có ngày New York = d và giờ NY < 16:00, đánh số `j = 0, 1, …`. Mọi việc mô phỏng lệnh của ngày d chạy trên dãy này.
5. Tín hiệu OrderFlowBubbles (lõi C# thật, chế độ Theo CORVEN, hàng 8 tick): [signals/marks.csv](signals/marks.csv), [signals/sh.csv](signals/sh.csv). Giờ UTC, `t` = giờ bắt đầu nến M1; nối vào `G` bằng `t + ":00"`; dòng không khớp nến nào thì bỏ.
   - `dotB` / `dotS`: chấm Ask lớn / Bid lớn, kèm giá. `exhB` / `exhT`: kiệt sức đáy / đỉnh. `zoneB` / `zoneS`: vùng stacked, giá `lo-hi`. `bt`: **không dùng** (không có phía, gần như trống).
   - `sh.csv`: `side = day` → quét đáy, ủng hộ **buy**; `dinh` → ủng hộ **sell**. Hai dòng trùng (`sweep_time`, `side`, `level`) tính một. Cột `bid`, `ask`, `orig_side` không dùng.
   - `marks_exh.csv` (bối cảnh `wave/end/plain`): vòng 0 **không dùng**, chỉ ghi nhãn lên lệnh để mổ SL.
6. Chia dữ liệu: **TRAIN = ngày giao dịch 2026-09-16 → 2026-11-06 (38 ngày)**. **TEST = 2026-11-09 → 2026-12-02 (16 ngày)**. Máy trạng thái (profile, bias) chạy liền từ 09-14.
7. Quy ước: buy `s = +1`, sell `s = −1`. Các luật dưới viết cho **buy**; sell đối xứng (đổi Low ↔ High, đổi chiều so sánh, `dotB` ↔ `dotS`, `exhB` ↔ `exhT`, `zoneB` ↔ `zoneS`). `W` = 3 nến `[i−2, i]` trong `G`.

## 2. Zone

1. Danh sách mốc tại nến tín hiệu `i` của ngày d = `fabio_bot.zones_of(day, k5)`:
   - `D1…D5`: VAH, POC, VAL của 5 phiên đầy đủ liền trước. Đích của VAH/VAL = POC cùng phiên.
   - `DEV`: VAH, VAL của profile đang hình thành, dựng từ các nến M5 RTH hôm nay có chỉ số < `k5`, với `k5` = chỉ số nến M5 chứa nến i; chỉ có khi `k5 ≥ 12`. Nến i ngoài RTH (trước 09:30) → `k5 = −1`, không có mốc DEV.
2. Vùng của mốc `L` = `[L − Z, L + Z]`, `Z = day.Z` (0,25 × `medr` phiên trước, làm tròn tick).
3. **Hướng:** VAH chỉ sell; VAL chỉ buy; POC chỉ theo hướng ưu tiên `day.H` (Tăng → buy, Giảm → sell, Cân bằng → không lệnh).
4. **Lệnh đánh ngược** = lệnh ở VAH/VAL của `DEV`, hoặc ở VAH/VAL `D1…D5` mà không cùng hướng ưu tiên. Còn lại là **lệnh thuận**.
5. **Vị trí (buy tại L):** đặt `wl = min(Low[i−2 … i])`.
   - a. Chạm vùng: `wl ≤ L + Z`.
   - b. Không đóng dưới vùng: `Close[i] ≥ L − Z`.
   - c. Tới vùng từ phía trên: `max(Close[i−32 … i−3]) > L + Z` (30 nến ngay trước `W`, tính trên `G`, được phép lấn sang nến trước 03:00).
   - Sell: `wh = max(High[i−2 … i]) ≥ L − Z`; `Close[i] ≤ L + Z`; `min(Close[i−32 … i−3]) < L − Z`.
6. **Stop dự kiến:** `SL = min(wl, L − Z) − 2,0` (sell: `max(wh, L + Z) + 2,0`). `R_dự kiến = |SL − Close[i]|`. Bỏ mốc nếu `R_dự kiến > 1,0 × medr(phiên trước)`.
7. **Đích tự nhiên:** lệnh đánh ngược bị bỏ nếu khoảng từ `Close[i]` tới POC đích theo chiều lệnh `< 2 × R_dự kiến` (bằng đúng 2R thì nhận). Lệnh thuận không xét.
8. **Thứ tự ưu tiên** khi nhiều mốc qua 2.3–2.7: nhóm `D1, D2, D3, D4, D5, DEV` → `|wl − L|` nhỏ hơn (sell: `|wh − L|`) → VAH/VAL trước POC → thứ tự của `zones_of` (sort ổn định).

## 3. Xác nhận CORVEN tại nến M1 `i` (buy)

Tất cả phải đúng:

| # | Luật | Công thức | Nguồn (SPEC-SETUP-NQ) |
|---|---|---|---|
| X1 | Nến tín hiệu đóng đẹp | `High > Low`, `Close > Open`, `(Close − Low) / (High − Low) ≥ 0,5` | luật 14 |
| X2 | Delta cùng phe, không nhỏ | `delta[i] > 0` và `|delta[i]| ≥ 1,0 × TB|delta|20[i]` | luật 15 |
| X3 | Chấm cùng phe | nến i có ≥ 1 `dotB` | luật 15 |
| X4 | Không bị kiệt sức ngược hướng chặn | không có nến `m ∈ [i−4, i]` mang `exhT` mà còn hiệu lực (chưa nến nào trong `m+1 … i` có High > High[m]) | luật 17 |
| X5 | Có ≥ 1 tín hiệu thứ hai | ít nhất một trong X5a–X5d | luật 16 |

Tín hiệu thứ hai (buy):
- **X5a `hap_thu` — hấp thụ, phe sell lớn thất bại (phụ thuộc mốc L):** có nến `m ∈ W` mang `dotS` ở giá `p ≤ L + Z` **và** `Close[i] > p`. (Sell: `dotB` ở `p ≥ L − Z` và `Close[i] < p`.) Nguồn: CORVEN "Hấp thụ là: mua nhiều không tăng, bán nhiều không giảm", "bán nhiều mà bị hấp thụ thì chờ theo hướng hấp thụ mà đánh" (THU-THAP-2 C80, C81). Công thức là **[số do agent chọn]**.
- **X5b `kiet_suc`:** có nến `m ∈ W` mang `exhB` còn hiệu lực (chưa nến nào trong `m+1 … i` có Low < Low[m]).
- **X5c `stop_hunt`:** có dòng `sh.csv` phía buy với `sweep_time ∈ W` và `Close[i] > level`.
- **X5d `stacked_moi`:** có `zoneB` sinh ở nến `m ∈ W` và **đạt** không muộn hơn nến i. Đạt (luật 7b): gọi thân nến m = `[min(O,C), max(O,C)]`, `ov` = phần vùng nằm trong thân; đạt tại m nếu `ov ≥ 0,5 × (hi − lo)` (vùng cao 0 thì: `lo` nằm trong thân); không thì đạt tại `m+1` nếu `Close[m+1] > hi` (sell: `< lo`) và `m+1 ≤ i`.

Ghép với zone: với nến i và hướng s qua X1–X4, duyệt các mốc qua mục 2 theo thứ tự ưu tiên; mỗi mốc có danh sách tín hiệu thứ hai = (X5b, X5c, X5d chung) + (X5a tính riêng cho mốc đó). Mốc nào danh sách rỗng thì loại. **Ứng viên** = (nến i, hướng s, danh sách mốc còn lại theo thứ tự ưu tiên); mốc đầu danh sách là mốc của lệnh. Một nến chỉ có thể là ứng viên một hướng (X1).

## 4. Khung giờ

- Nến tín hiệu có giờ bắt đầu (NY) trong `[03:00, 15:29]`, **trừ** `[09:30, 09:49]`. Phải còn nến kế tiếp trong phiên giao dịch của ngày.
- Chỉ giao dịch ngày d là ngày giao dịch (phiên RTH đầy đủ thứ 3 trở đi). Phiên Âu của một ngày RTH thiếu (lễ, nửa ngày) cũng bỏ.
- Lưu ý: lúc chạy thật không biết trước hôm nay RTH có đầy đủ không; với backtest chấp nhận (lịch nghỉ biết trước). Ghi chú trong báo cáo.

## 5. Vào lệnh, SL/TP, quản lý, mô phỏng

1. Duyệt ứng viên của ngày theo `j` tăng dần. **Một lệnh mở:** bỏ ứng viên có `j <` chỉ số nến thoát của lệnh trước (nến tín hiệu trùng nến thoát thì được xét).
2. **Khoá mốc:** mốc vừa cho lệnh kết cục `SL` bị khoá tới hết ngày theo định danh (nhóm, loại mốc), vd (`D2`, `VAL`). Khi xét ứng viên, lấy mốc đầu tiên trong danh sách ưu tiên **chưa bị khoá**; hết mốc thì bỏ ứng viên.
3. **Vào:** market ở `Open` của nến `j + 1`. `SL` = stop dự kiến của mốc được chọn (2.6). **Sàn:** nếu `(giá vào − SL) × s < 5,0` thì `SL = giá vào − s × 5,0`. `R = |giá vào − SL|`. Không xét lại trần stop tại giá vào.
4. `TP = giá vào + s × 2R`, làm tròn về tick gần nhất (`floor(x / 0,25 + 0,5) × 0,25`).
5. Duyệt từng nến M1 từ chính nến vào (dùng `fabio_bot.simulate` trên dãy phiên giao dịch): nến có giờ NY ≥ **15:55** → thoát ở open nến đó (`TIME`); không thì chạm SL → thua tại SL; không thì chạm TP → thắng tại TP. **Cùng nến chạm SL và TP → SL.** Không dời stop, không chốt từng phần.
6. Chi phí **1,0 điểm/lệnh**: `r = (điểm lời lỗ − 1,0) / R`.

## 6. Báo cáo

Bảng (TRAIN mỗi vòng; TEST + gộp chỉ ở lần chạy cuối): số lệnh · WR (r > 0) · R/lệnh sau phí · trước phí · tổng R · chuỗi thua · sụt giảm (R) · lệnh/ngày · stop trung vị · TP / SL / TIME.

Dòng tách: nửa đầu (ngày < 2026-10-13, 19 ngày) / nửa sau TRAIN (từ 2026-10-13, 19 ngày) · buy / sell · loại mốc · nhóm mốc (D1 / D2–5 / DEV) · thuận / đánh ngược · tín hiệu thứ hai (một lệnh có thể vào nhiều dòng) · phiên Âu / Mỹ · hướng ưu tiên · bối cảnh kiệt sức (`wave/end/plain`, nếu có).

Cột phụ chốt trước, **không dùng để chọn**: chi phí 1,5 điểm · TP 1R · TP 3R · bỏ luật 2.5c · bỏ luật 2.7.

### Chống tự lừa (bắt buộc in mỗi vòng)
1. **Đối chứng vào ngẫu nhiên:** mỗi lệnh thật 200 lệnh ngẫu nhiên cùng hướng, cùng khoảng stop (điểm), cùng TP 2R / đóng 15:55 / chi phí; vào ở open nến có giờ NY = giờ vào thật ± 30 phút (trong `[03:00, 15:30]`, ngày nào không có nến đúng phút đó thì bốc lại), thuộc ngày giao dịch bất kỳ cùng giai đoạn. 1.000 bộ; báo trung vị, phân vị 95, vị trí của R/lệnh thật. Hạt giống 20261210.
2. **Đối chứng "zone, không xác nhận":** mục 2 + X1, bỏ X2–X5; cùng luật lệnh.
3. **Đối chứng "xác nhận, không zone":** X1–X4 + tín hiệu thứ hai (hấp thụ bản không mốc: có chấm phe kia trong `W` mà `Close[i]` vượt giá chấm); `SL = wl − 2,0`; cùng trần, sàn, TP; không khoá mốc.
4. **Hai nửa TRAIN** phải cùng dấu mới được gọi là "ổn định trên TRAIN".
5. **Bỏ 2 ngày lời nhất** rồi tính lại R/lệnh (kết quả có dựa vào vài ngày không).

## 7. Số đo TRAIN vòng 0 (Fable, `fable_v0/v0.py`)

Phễu tần suất, 38 ngày, 03:00–15:30 (`fable_v0/funnel.py`):

| Cổng | Số nến-hướng | /ngày |
|---|---|---|
| Nến đẹp (X1) | 22.942 | 604 |
| + ở vùng, đúng hướng (2.3, 2.5a, b) | 4.555 | 120 |
| + tới vùng đúng phía (2.5c) | 3.804 | 100 |
| + trần stop (2.6) | 2.714 | 71 |
| + đích ≥ 2R (2.7) | 2.110 | 56 |
| + delta (X2) | 676 | 17,8 |
| + chấm cùng phe (X3) | 161 | 4,2 |
| + không bị kiệt sức chặn (X4) | 132 | 3,5 |
| + tín hiệu thứ hai (X5) = **ứng viên** | **75** | **1,97** |

39% nến đạt cổng delta; 0,33 chấm/nến (hai phe). 23/38 ngày có ứng viên. Stop dự kiến trung vị 24 điểm.

Kết quả mô phỏng vòng 0 (sau quản lý vị thế):

| Nhóm | Lệnh | WR | R/lệnh sau phí | Tổng R | Kết cục |
|---|---|---|---|---|---|
| **Vòng 0, cả TRAIN** | **50** | 40% | **+0,125** | +6,2 | TP 19 / SL 30 / TIME 1 |
| Đối chứng ngẫu nhiên | | | trung vị −0,029 · phân vị 95 +0,271 | | **vị trí 81% — chưa vượt 95%** |
| Đối chứng zone, không xác nhận | 222 | 33% | −0,056 | −12,4 | |
| Đối chứng xác nhận, không zone | 573 | 34% | −0,040 | −23,0 | |
| Nửa đầu / nửa sau | 24 / 26 | 42% / 38% | +0,138 / +0,113 | | |
| Buy / sell | 28 / 22 | 32% / 50% | −0,125 / +0,443 | | |
| POC / VAH / VAL | 17 / 11 / 22 | 53% / 45% / 27% | +0,465 / +0,300 / −0,226 | | |
| D1 / D2–5 / DEV | 23 / 26 / 1 | | +0,382 / −0,056 / −1,09 | | |
| Thuận / đánh ngược | 31 / 19 | 52% / 21% | +0,463 / −0,428 | | SL đánh ngược: 15 (13 ở VAL) |
| Hấp thụ / kiệt sức / stacked mới / stop hunt | 33 / 16 / 11 / 2 | 42% / 56% / 27% / 100% | +0,226 / +0,551 / −0,341 / +1,97 | | |
| Phiên Âu / Mỹ | 36 / 14 | 42% / 36% | +0,199 / −0,066 | | |

Đọc đúng mức: 50 lệnh, chưa vượt đối chứng ngẫu nhiên ở mức 95% ⇒ **vòng 0 chưa cho thấy lợi thế**, mới chỉ "dương và hai nửa cùng dấu". Các dòng tách có 2–33 lệnh, **không được đọc thành luật**; chúng chỉ là chỗ để Opus nhìn chart trước.

File tham chiếu (TRAIN): [fable_v0/ref_candidates_train.csv](fable_v0/ref_candidates_train.csv) (75 ứng viên trước quản lý vị thế, giờ UTC) và [fable_v0/ref_trades_train.csv](fable_v0/ref_trades_train.csv) (50 lệnh).

## 8. Quy trình vòng tối ưu và luật dừng

Mỗi vòng `r` (bắt đầu từ vòng 1, sau khi bản cài đặt của Opus khớp tham chiếu vòng 0):
1. Opus chạy **chỉ TRAIN**, vẽ chart M1 từng lệnh `SL` (vùng, chấm, kiệt sức, stop hunt, vùng stacked, ±60 nến), viết `VONG-r-MO-SL.md`: mỗi SL một dòng — giá tới vùng thế nào, phe thua/phe thắng ở đâu, vì sao thua, **nhóm lỗi**. Cũng xem lướt các lệnh TP để biết nhóm lỗi đó có xuất hiện ở lệnh thắng không.
2. Fable đề xuất sửa. Mỗi đề xuất phải đủ **cả bốn**:
   - a. Nhóm lỗi thấy trên chart ở **≥ 5 lệnh SL**.
   - b. Có **lý do cơ chế** từ lời Fabio hoặc CORVEN (trích nguồn), hoặc là lỗi mã hoá (luật viết ra không đúng ý nguồn).
   - c. **Một cách viết, một con số.** Số lấy từ nguồn hoặc từ cấu trúc sẵn có (W, Z, medr). Không quét ngưỡng. Đề xuất hỏng thì bỏ hẳn, không chỉnh số thử lại.
   - d. Viết luật xong mới chạy; chạy xong ghi vào nhật ký (mục 11) dù giữ hay bỏ.
3. **Nhận** một sửa đổi chỉ khi: nhóm lệnh bị loại có R/lệnh < 0 ở **cả hai nửa TRAIN** (nửa nào có < 3 lệnh bị loại thì không tính nửa đó, nhưng phải còn ít nhất một nửa tính được); số lệnh TP bị loại < số lệnh SL bị loại; còn **≥ 30 lệnh** trên TRAIN.
4. Giới hạn: **tối đa 3 vòng sửa**, mỗi vòng **tối đa 2 sửa đổi**, tổng cộng tối đa **8 biến thể có mô phỏng lời lỗ** (đã dùng 2, mục 11).
5. **Dừng** khi gặp một trong: hết 3 vòng · mổ SL không ra nhóm lỗi nào đạt 2a · sửa nữa thì TRAIN còn < 30 lệnh · R/lệnh TRAIN sau vòng thấp hơn trước vòng (hoàn lại bản trước rồi dừng).
6. Cấm: chọn sửa đổi bằng cách đọc bảng tách nhóm mà không nhìn chart · dùng kết quả [KET-QUA-THANG-KIEM-TRA-ban3.md](../../benzo-trader/research/nq_setup_2026-11-26/KET-QUA-THANG-KIEM-TRA-ban3.md) làm lý do (tháng đó phủ 2026-10-26 → 11-25, **trùng phần đầu TEST, 11-09 → 11-25**) · mở bất kỳ dòng dữ liệu, tín hiệu, chart nào ≥ 2026-11-07 trước lần chạy TEST.
7. Sau vòng cuối: đóng băng code + SPEC (ghi hash file), rồi mới chạy TEST **một lần**.

Gợi ý chỗ nhìn trước ở vòng 1 (giả thuyết, chưa phải sửa đổi): 15/30 lệnh SL là lệnh đánh ngược, 13 trong đó là buy ở VAL; nhóm `stacked_moi` 8 SL / 11 lệnh. Cần chart để biết đó là "cản tàu" (CORVEN: không đánh ngược khi cấu trúc đã gãy) hay chỉ là ngẫu nhiên của 38 ngày giảm nhiều.

## 9. Luật kết luận cho TEST (chốt trước)

- "**Có bằng chứng lợi thế**" chỉ khi trên TEST: n ≥ 30 **và** R/lệnh sau phí > 0 **và** vượt phân vị 95 của đối chứng ngẫu nhiên TEST.
- n < 30 → ghi "**không đủ mẫu để kết luận**", chỉ báo số, không diễn giải WR. Với 1,3 lệnh/ngày ở vòng 0, TEST 16 ngày dự kiến ~21 lệnh, và mỗi bộ lọc thêm còn làm ít đi ⇒ **khả năng cao kết cục là "không đủ mẫu"**; nói trước để không ai bất ngờ.
- n ≥ 30 mà trượt một trong hai điều kiện còn lại → "**không có bằng chứng lợi thế**".
- **Không gộp TRAIN + TEST để kết luận** (TRAIN đã bị tối ưu). Số TRAIN cuối chỉ in bên cạnh để thấy mức sụt TRAIN → TEST.
- TEST không còn sạch hoàn toàn, phải ghi trong báo cáo: (i) vòng trước đã xem 4 lệnh sổ Locked value + lệnh hai sổ kia trên TEST (cùng mốc zone, khác cách vào); (ii) bản CORVEN thuần từng chạy trên 2026-10-26 → 11-25. Chưa ai xem luật V2 này trên TEST.
- Kết quả xấu thì báo nguyên. Muốn sửa sau TEST thì cần dữ liệu mới (NQH27).

## 10. Test Opus phải viết

Unit test ca dựng tay (không đọc file dữ liệu):
1. X1: `Close = Open` loại; vị trí đóng đúng 0,5 nhận; `High = Low` loại; đối xứng sell.
2. X2: delta đúng bằng ngưỡng nhận; sai dấu loại; `TB|delta|20` không gồm nến i; chưa đủ 20 nến trước → loại.
3. X3: chấm ở nến i−1 không tính; `dotS` không tính cho buy.
4. X4: `exhT` ở i−4 còn hiệu lực → chặn buy; ở i−5 → không chặn; đã bị High cao hơn quét → không chặn; `exhB` không chặn buy.
5. X5a: chấm đúng `p = L + Z` nhận; `p > L + Z` loại; `Close[i] = p` loại; chấm ở i−3 loại; cùng nến i nhận. X5b: hiệu lực mất khi có Low thấp hơn. X5c: `Close[i] = level` loại; `sweep_time` ở i−3 loại; sai phía loại. X5d: vùng trong thân đúng 50% nhận; vùng ở râu chỉ đạt khi nến kế đóng vượt và nến kế ≤ i; vùng cao 0.
6. Vị trí 2.5: sai từng điều kiện a/b/c → loại; 2.5c đúng bằng `L + Z` → loại (phải lớn hơn hẳn); cửa sổ 30 nến đúng là `i−32 … i−3`.
7. Stop 2.6: lấy mép vùng khi `wl` nằm trong vùng; lấy `wl` khi thò qua vùng; trần đúng bằng `medr` nhận; 2.7 đúng bằng 2R nhận; lệnh thuận không xét 2.7.
8. Ưu tiên 2.8 và ghép X5a theo từng mốc: mốc D1 không có tín hiệu thứ hai, D2 có hấp thụ → lệnh thuộc D2.
9. Quản lý: đang có lệnh thì bỏ; nến tín hiệu trùng nến thoát thì nhận; khoá mốc sau SL, không khoá sau TP/TIME; mốc đầu bị khoá thì lấy mốc kế; sàn 5 điểm tính từ giá vào.
10. Mô phỏng: cùng nến SL và TP → SL; thoát 15:55; lệnh phiên Âu giữ qua 09:30; chi phí.
11. Khung giờ: 02:59 loại, 03:00 nhận, 09:29 nhận, 09:30 và 09:49 loại, 09:50 nhận, 15:29 nhận, 15:30 loại; nến ngoài RTH không có mốc DEV; ngày đổi giờ 2026-11-01.

Test trên dữ liệu thật:
12. **Khớp tham chiếu TRAIN từng dòng:** ứng viên = `ref_candidates_train.csv` (75 dòng: giờ, hướng, mốc, SL, tín hiệu thứ hai, số mốc), lệnh = `ref_trades_train.csv` (50 dòng: giá vào, SL, kết cục, r). Lệch thì tìm bên sai; **spec là chuẩn**, tham chiếu cũng có thể sai.
13. Không nhìn trước: cắt `G` và tín hiệu tại một nến bất kỳ, ứng viên trước nến đó không đổi. Chạy riêng cho `sh.csv` (mục 12 điểm 1).
14. Kỷ luật TRAIN: mọi hàm đọc dữ liệu của vòng tối ưu có tham số cắt `< 2026-11-07` và assert; script TEST là file riêng, chỉ chạy khi có cờ rõ ràng.

## 11. Nhật ký biến thể (bắt buộc cập nhật mỗi lần mô phỏng)

| # | Ai | Biến thể | Đã thấy lời lỗ? | Kết quả TRAIN | Số phận |
|---|---|---|---|---|---|
| 1 | Fable | Vòng 0, chỉ RTH 09:50–15:30 | Có | 15 lệnh, −0,130 R/lệnh, vị trí 48% | Bỏ **vì 0,42 ứng viên/ngày**; nhưng lời lỗ đã bị nhìn trước khi đổi giờ |
| 2 | Fable | Vòng 0, 03:00–15:30 (bản trong spec này) | Có | 50 lệnh, +0,125, vị trí 81% | **Bản gốc vòng 0** |
| — | Fable | 8 tổ hợp giờ × cửa sổ chấm (1/3 nến) × cửa sổ hấp thụ (3/10 nến) | Không, chỉ đếm ứng viên | 0,42 → 4,58 /ngày | Chọn bản đúng chữ CORVEN nhất (1 nến, 3 nến) |
| — | Fable | Vòng 1: "vùng đã bị nến đóng xuyên trong 33 nến trước" | Không, chỉ đếm trên 50 lệnh vòng 0 | loại 13 TP / 14 SL, nhóm bị loại +0,39 | **Bỏ** (không tách được lệnh thua), chưa mô phỏng |
| 3 | Opus | Vòng 1: không vào khi cấu trúc M1 còn ngược hướng lệnh (`round_rules.cau_truc_m1`) | Có | 26 lệnh, +0,633, vị trí 99%; hai nửa +0,688 / +0,578; bỏ 2 ngày lời nhất +0,453 | **Không nhận**: còn 26 < 30 lệnh (mục 8.3) ⇒ dừng tối ưu (mục 8.5), bản cuối = vòng 0 |
| — | Fable | Vòng 2, chỉ đếm (không mô phỏng): hoà vốn tại +1R · chờ gãy cấu trúc thêm 1–2 nến · lọc đuổi giá (đóng ngoài vùng) · giá chưa rời vùng · mỗi mốc một lệnh/ngày · kiệt sức hiệu lực 5 nến · lọc giờ sát 09:30/03:00 | Đếm trên lệnh/ứng viên vòng 1 (đã thấy kết quả) | xem rounds/vong2/DE-XUAT.md | Bỏ cả 7, không mô phỏng |
| 4 | Opus | Giai đoạn 2 vòng 2: tín hiệu thứ hai chỉ có `stacked_moi` thì không vào (`round_rules.stacked_can_kem`) | Có | 20 lệnh, +0,984, Tổng +19,7R, vị trí 100%; hai nửa +1,122 / +0,872; bỏ 2 ngày lời nhất +0,749. Nhóm bị loại 1 TP / 5 SL, nửa đầu −0,29, nửa sau −1,03 | **Nhận** (mục 13.5, đúng sàn 20 lệnh) |
| — | Fable | Vòng 3, chỉ đếm: TP = POC · hoà vốn +1R riêng lệnh đánh ngược · POC ngày Cân bằng hai hướng · luật đích 1,7R · không đánh ngược ngày Giảm · "đang giảm mạnh" · đóng lệnh trước 09:30 | Đếm trên lệnh vòng 0–2 | xem rounds/vong3/DE-XUAT.md | Bỏ cả 7 |
| 5 | Opus | Giai đoạn 2 vòng 3: mốc đổi vai — VAL cho sell ngày Giảm, VAH cho buy ngày Tăng (`Cfg.doi_vai`) | Có | 27 lệnh, +0,571, Tổng +15,4R (từ +19,7); nửa đầu +7,4 (từ +9,6), nửa sau +8,0 (từ +10,1). 7 lệnh mới: 1 TP / 6 SL | **Không nhận** (Tổng R giảm). Hoàn về vòng 2 |
| — | Opus | Vòng 3 đề xuất 2: lệnh đánh ngược phải có kiệt sức | Không mô phỏng | Chỉ chạy khi đề xuất 1 nhận và còn ≥ 24 lệnh; đứng một mình còn 16 < 20 | **Không chạy** ⇒ dừng giai đoạn 2 (mục 13.6), cấu hình cuối = vòng 2 |
| — | Opus | Giai đoạn 3: cấu hình vòng 2 chạy lại trên toàn bộ dữ liệu 09-16 → 12-02 (điểm xuất phát, không phải biến thể) | Có | 28 lệnh, +0,728, Tổng +20,4R; nửa đầu +20,8R, nửa sau −0,4R | Điểm xuất phát giai đoạn 3 |
| — | Fable | Vòng 4, chỉ đếm: cấu trúc M5/M15 · trần stop 3 × mbr · trần stop 26 điểm · trần theo medr dài hạn · phải chạm chính mốc · mở khoá mốc sau SL · Z làm mượt 5 phiên · mốc chắn trước đích 2R · đệm stop co giãn · ngưỡng stop 34–37 điểm (không nguồn) | Đếm trên lệnh vòng 2 toàn bộ dữ liệu | xem rounds/vong4_full/DE-XUAT.md | Bỏ cả 10 |
| 6 | Opus | Giai đoạn 3 vòng 4: lệnh đánh ngược phải có kiệt sức (`round_rules.nguoc_can_kiet_suc`) | Có | 22 lệnh, WR 73 %, +1,073, Tổng +23,6R; nửa đầu +21,9R, nửa sau +1,7R. Nhóm bị loại 1 TP / 5 SL, nửa sau −0,43R/lệnh (nửa đầu 1 lệnh, không tính) | **Nhận**. Dừng giai đoạn 3 (còn 22 lệnh, không còn chỗ cho luật lọc; Fable đề nghị đóng băng) |
| — | Fable | Vòng 5, chỉ đếm/dò đường giá: đệm stop max(2; 0,25 × Z) · cấm vào 09:00–09:30 · lọc dấu kiệt sức nhãn `plain` · vào lại sau khi bị quét · thoát sớm khi giá lì · lọc đuổi giá · stop sau đáy 10 nến | Có (dò đường giá từng lệnh) | xem rounds/vong5_full/DE-XUAT.md | Bỏ cả 7 |
| 7 | Opus | Giai đoạn 3 vòng 5: thoát lỗ khi nến M1 ĐÓNG qua SL (`Cfg.sl_close`, `simulate_close`) | Có | 23 lệnh, WR 83 %, +1,366, Tổng +31,4R; nửa đầu +23,7R (từ +21,9), nửa sau +7,7R (từ +1,7). 3 SL thành TP (09-29 05:48, 11-19 06:40, 11-19 14:15), thêm 1 lệnh SL 09-29 14:06 (−1,11R); lỗ lớn nhất −1,11R. Cùng cách thoát trên bản gốc vòng 0: gần hoà (Fable dò) | **Nhận**. Dừng giai đoạn 3 (Fable đề nghị đóng băng) |

Ghi chú biến thể 3: số đẹp nhưng luật dừng đã chốt trước khi chạy; không chỉnh luật để cứu số lệnh. Kết quả lưu ở `rounds/vong1/` để tham khảo, không dùng cho TEST.

Trung thực: việc chuyển từ RTH sang 03:00–15:30 có lý do tần suất, nhưng diễn ra **sau** khi thấy bản RTH âm, và bản mới dương. Riêng điều này đã là một lần chọn có lợi cho TRAIN; số +0,125 phải đọc kèm ghi chú này.

## 12. Điều Fable chưa chắc

1. **Stop hunt có thể nhìn trước.** `sh.csv` ghi theo `sweep_time`, nhưng dấu có thể chỉ xác lập tới 2 nến sau. Luật X5c dùng `Close[i] > level` làm điều kiện "đã biết" (như SPEC-SETUP-NQ 4.2), chưa đối chiếu với điều kiện xác lập thật trong lõi C#. Opus cần kiểm trong code C#; nếu không chắc thì chỉ dùng dòng có `sweep_time ≤ i − 2`. Vòng 0 chỉ có 2 lệnh dính.
2. **Hấp thụ** là công thức agent tự chọn từ câu "bán nhiều không giảm"; CORVEN xem Max Delta và Bid×Ask bằng mắt. Cần người học so vài lệnh `hap_thu` với cách CORVEN đọc.
3. **Phiên Âu** chiếm 36/50 lệnh. Mốc profile RTH hôm trước có ý nghĩa gì ở phiên Âu là điều Fabio không dạy; chi phí 1,0 điểm ở phiên Âu có thể thấp so với thật.
4. **TRAIN giảm nhiều** (hướng ưu tiên Giảm 16 / Tăng 13 / Cân bằng 9 ngày): sell +0,44, buy −0,13 có thể chỉ là chế độ thị trường.
5. Mốc `DEV` gần như không ra lệnh (1/50): trần stop và luật đích loại gần hết.
6. Mô phỏng khớp SL đúng giá stop kể cả khi nến mở nhảy qua; phiên Âu có thể có khoảng trống giữa hai nến M1.
7. 38 ngày, 50 lệnh: sai số chuẩn của R/lệnh khoảng ±0,2R. Mọi khác biệt nhỏ hơn mức đó giữa hai biến thể là nhiễu.

## 13. Giai đoạn 2 — thêm 3 vòng mổ SL theo yêu cầu người học (chốt 2026-12-10, trước khi mổ)

Người học yêu cầu sau khi đã thấy TEST (27 lệnh, −0,035R): "mổ SL tiếp 3 vòng nữa". Giai đoạn 2 vì vậy **không còn kiểm tra mù**; mọi số đọc kèm ghi chú này.

1. **Điểm xuất phát:** vòng 1 (`cau_truc_m1`) được **nhận theo yêu cầu người học**, phá điều kiện ≥ 30 lệnh của mục 8.3 (26 lệnh). Ghi rõ đây là quyết định sau khi đã thấy số.
2. **Vòng 2, 3, 4** chỉ chạy TRAIN 2026-09-16 → 11-06. Không mở chart/lệnh nào ≥ 2026-11-07.
3. Mỗi vòng:
   - Opus mổ **mọi** lệnh SL của cấu hình hiện tại + xem lướt TP + xem lại các lệnh mà vòng trước loại (để biết đã loại nhầm TP nào). Viết `rounds/vong<r>/VONG-<r>-MO-SL.md`.
   - Fable brainstorm: liệt kê **≥ 6 giả thuyết** trước khi đếm/đo; mỗi giả thuyết có cơ chế + nguồn (Fabio/CORVEN) + cách viết một con số + dự đoán lệnh nào bị ảnh hưởng. Rồi chọn **≤ 2** để mô phỏng.
   - Loại sửa đổi được phép: **lọc** (bỏ lệnh), **quản lý lệnh** (SL, TP, thoát sớm, hoà vốn), **nới vào lệnh** (thêm lệnh).
4. **Điều kiện 2a giai đoạn 2:** lọc — nhóm lỗi thấy trên chart ở **≥ 3 SL**; quản lý/nới — thấy trên chart ở ≥ 3 lệnh. 2b, 2c giữ nguyên (nguồn cơ chế; một cách viết, một con số, không quét).
5. **Nhận:**
   - lọc: nhóm bị loại R/lệnh < 0 ở cả hai nửa TRAIN (nửa có < 2 lệnh bị loại không tính), số TP bị loại < số SL bị loại, còn **≥ 20 lệnh**;
   - quản lý / nới: **Tổng R** TRAIN tăng và không nửa nào giảm Tổng R; còn ≥ 20 lệnh.
6. **Ngân sách:** tối đa **6 biến thể có mô phỏng** (biến thể 4–9). **Dừng** khi không có đề xuất đạt 2a hoặc Tổng R TRAIN giảm sau vòng.
7. **Cuối giai đoạn:** chạy lại TEST 11-09 → 12-02 **một lần** với cấu hình cuối, ghi "**lần nhìn thứ hai — không mù**" (quyết định tối ưu tiếp đã được đưa ra sau khi thấy TEST âm). Kiểm tra mù thật chỉ có trên dữ liệu NQ mới ≥ 2026-12-03 chưa ai xem.
8. Mỗi vòng ghi thêm bài học vào `HOC-TU-SL.md` (cách mổ SL → giả thuyết → luật → kiểm chứng, bằng ví dụ thật của vòng).

## 14. Giai đoạn 3 — học trên toàn bộ dữ liệu, kiểm tra mù trên dữ liệu mới của người học (chốt 2026-12-10, trước khi chạy)

Người học: "train luôn trên toàn bộ dữ liệu, học từ các SL; sau tôi đưa data mới để test". TEST 11-09 → 12-02 thôi làm vai kiểm tra, nhập vào dữ liệu học.

1. **Dữ liệu học:** 2026-09-16 → 12-02 (`CB.FULL`), chạy `python round_train.py <cache> <r> full`, ra `rounds/vong<r>_full/`. Hai nửa = chia đôi số ngày.
2. **Điểm xuất phát:** cấu hình vòng 2 (cấu trúc M1 + stacked phải kèm phe thua), chạy lại trên toàn bộ dữ liệu → `rounds/vong2_full/`.
3. **Vòng 4, 5, 6** (tối đa 3 vòng, mỗi vòng ≤ 2 sửa đổi, tổng ≤ 6 biến thể có mô phỏng — biến thể 6–11). Quy trình mỗi vòng như mục 13.3 (Opus mổ mọi SL + xem TP; Fable ≥ 6 giả thuyết trước khi đếm; chọn ≤ 2).
4. **Điều kiện 2a, 2b, 2c và điều kiện nhận:** như mục 13.4–13.5, sàn **20 lệnh**. Các luật đã thử và bỏ ở giai đoạn 1–2 (nhật ký mục 11) không được thử lại nguyên dạng; muốn thử lại phải có cơ chế mới thấy trên chart mới.
5. **Dừng:** không có đề xuất đạt, hoặc Tổng R giảm sau vòng (hoàn bản trước), hoặc hết 3 vòng.
6. **Sau vòng cuối:** đóng băng (`rounds/DONG-BANG-3.md`, hash file). Kiểm tra mù **chỉ** trên dữ liệu NQ người học đưa sau, có ngày ≥ 2026-12-03, chạy một lần, luật kết luận mục 9 (n ≥ 30, R/lệnh > 0, vượt p95 ngẫu nhiên; n < 30 → "không đủ mẫu", có thể gộp nhiều đợt dữ liệu mới liên tiếp cho đủ 30 lệnh nhưng phải chốt trước cách gộp).
