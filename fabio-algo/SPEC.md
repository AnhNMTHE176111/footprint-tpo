# SPEC — Thuật toán trade tự động theo giáo án Bootcamp Fabio (NQ, M5)

> Fable viết 2026-12-10 cho Opus implement + test. Nguồn luật: [GIAO-AN.md](../video-notes/fabio-bootcamp/GIAO-AN.md).
> Mọi con số trong file này **chốt trước khi chạy TEST**. Chạy TEST **một lần**, không chỉnh số sau khi xem.
> Fable chỉ đọc dữ liệu `datetime < 2026-11-07` và **chỉ đếm tần suất, không mô phỏng lệnh, không tính lời lỗ** — kể cả trên TRAIN.
> Script đo: [fable_measure/](fable_measure/). Chưa có kết quả backtest nào ⇒ **chưa được nói bot này có lợi thế**.

## 0. Tóm tắt thiết kế

Ba sổ lệnh chạy **độc lập** (mỗi sổ tối đa 1 lệnh mở, không ảnh hưởng nhau):

| Sổ | Tên báo cáo | Ý | Vai trò |
|---|---|---|---|
| 1 | **Locked value** | Điểm kích hoạt 2 vế tại mốc profile cố định (POC/VAH/VAL 5 phiên trước) và rìa VA của profile ngày đang hình thành | Mô hình chính của giáo án (Bài 6, quy trình 2026 Bài 7) |
| 2 | **Momentum** | Nến M5 có phe thua ở đầu nến, phe thắng trong thân, đóng vượt cụm phe thắng, đang có đà | Mô hình phụ; kiểm luôn câu "thắng ~75% ở 1:1" |
| 3 | **Điểm kích hoạt trần** | Điểm kích hoạt 2 vế ở bất kỳ đâu, không cần zone | Thí nghiệm chẩn đoán: riêng điểm kích hoạt có lợi thế không |

Cảnh báo cỡ mẫu (đo trên TRAIN, mục 9): sổ 1 chỉ có **0,47 ứng viên/ngày** ⇒ TEST (~16 phiên) chỉ khoảng 8 lệnh. Sổ 1 **không thể kết luận** bằng TEST riêng; xem luật kết luận ở mục 8.

## 1. Dữ liệu và tiền xử lý

1. File (UTC, nến M1, tick 0,25):
   - A = `data-export/data-footprint/fp_NQZ26_XCME_Time_20260204-20261125_293d16h.csv` (+ `_bars.csv`)
   - B = `data-export/data-footprint/fp_NQZ26_XCME_Time_20261103-20261203_30d.csv` (+ `_bars.csv`)
   - Ghép: lấy A cho `datetime < 2026-11-04 00:00:00`, lấy B cho phần còn lại. Bỏ mọi dòng `datetime < 2026-09-13 22:00:00`.
   - Kiểm tra bắt buộc: trên toàn bộ phần chồng (2026-11-03 10:17 → hết A), A và B phải trùng 100% theo (`datetime`, `price`) ở `bid_vol, ask_vol, volume` và theo `datetime` ở `open, high, low, close, volume, delta`. Fable đã kiểm tới 2026-11-06: trùng 100% (4.843 nến, 415.462 ô). Lệch thì dừng, báo lại.
2. Giá → số nguyên tick: `tk = floor(price / 0,25 + 0,5)`. Mọi phép làm tròn trong spec dùng `floor(x + 0,5)`, không dùng `round()` của Python.
3. Giờ: đổi UTC → `America/New_York` bằng `zoneinfo` (tự xử lý đổi giờ 2026-11-01). **RTH** = nến M1 có giờ NY trong [09:30, 16:00). Ngày giao dịch = ngày NY của RTH.
4. **Phiên đầy đủ** = RTH có ≥ 385 nến M1. Phiên thiếu (nghỉ lễ, nửa ngày, ngày cuối file) bị bỏ hẳn: không giao dịch, không làm "hôm trước". "Phiên trước" luôn là phiên đầy đủ liền trước. TRAIN có 40 phiên đầy đủ (2026-09-14 → 11-06), đều đủ 390 nến.
5. **Nến M5**: gộp nến M1 của RTH theo `floor(giờ UTC, 5 phút)`; O = open nến M1 đầu, C = close nến M1 cuối, H/L = max/min. Chỉ số nến M5 trong phiên `i = 0` là nến 09:30. Mỗi phiên 78 nến.
6. **VWAP phiên**: tại nến M5 thứ `i` = Σ(tp × volume) / Σ(volume) trên mọi nến M1 của RTH từ 09:30 tới hết nến `i`, `tp = (high + low + close) / 3` của nến M1.
7. `medr(phiên)` = trung vị của (H − L) trên 78 nến M5 của phiên đó. Thước đo biên độ; mọi ngưỡng theo điểm đều tính từ `medr` của **phiên trước** (không nhìn trước). TRAIN: trung vị 34 điểm, nhỏ nhất 17, lớn nhất 102.
8. Chia dữ liệu: **TRAIN = 2026-09-14 → 2026-11-06**, **TEST = 2026-11-09 → 2026-12-02**. Ngày giao dịch đầu tiên là phiên đầy đủ thứ 3 (2026-09-16). Máy trạng thái (profile, bias) chạy liền từ 09-14 qua cả hai giai đoạn.

## 2. Profile và value area

1. **Hàng giá của profile = 20 tick (5 điểm)**: `row = floor(tk / 20)`, hàng phủ giá [row × 5; row × 5 + 4,75].
2. Profile một phiên = Σ `volume` theo hàng, trên mọi ô footprint của RTH phiên đó; delta hàng = Σ(`ask_vol − bid_vol`). Dãy hàng **liên tục** từ hàng thấp nhất tới cao nhất (hàng trống = 0).
3. **POC** = hàng volume lớn nhất (hoà → hàng thấp nhất). **VA 70%**, kiểu cổ điển 2 hàng: bắt đầu từ POC; mỗi bước so tổng 2 hàng kề trên với tổng 2 hàng kề dưới, lấy bên lớn hơn (hoà → bên trên); hết hàng một bên thì lấy bên kia; dừng khi tổng ≥ 0,70 × tổng volume. Code chuẩn: `fable_measure/prof.py::value_area`.
4. Giá mốc: `POC = row × 5 + 2,5` (giữa hàng) · `VAL = row_thấp × 5` (đáy hàng) · `VAH = (row_cao + 1) × 5` (đỉnh hàng).
5. **Profile ngày đang hình thành** tại nến kích hoạt `k`: cùng cách tính, trên các ô footprint RTH hôm nay của mọi nến M5 **trước** nến `k` (chỉ số < k). Chỉ dùng khi `k ≥ 12` (đã có ≥ 60 phút).

## 3. Bias

Tính sau khi mỗi phiên đóng, dùng cho phiên sau.

1. **Nhãn ngày** (so VA phiên `d` với VA tham chiếu):
   - Khởi tạo: khối tham chiếu = {phiên đầu tiên}, VA tham chiếu = VA của nó. Phiên đầu không có nhãn.
   - `độ chồng = max(0, min(VAH_d, VAH_ref) − max(VAL_d, VAL_ref)) / min(bề rộng VA_d, bề rộng VA_ref)`.
   - `độ chồng ≥ 0,5` → nhãn **Chồng**; thêm `d` vào khối; VA tham chiếu = VA của profile **gộp** cả khối (cộng volume theo hàng rồi tính lại VA).
   - Ngược lại → **Tăng** nếu `VAH_d + VAL_d > VAH_ref + VAL_ref`, không thì **Giảm**; khối = {d}; VA tham chiếu = VA_d.
2. **Bias dài hạn** = cộng 5 nhãn gần nhất (Tăng +1, Giảm −1, Chồng 0): tổng ≥ +2 → Tăng; ≤ −2 → Giảm; còn lại → Trung tính. Chưa đủ 5 nhãn → coi là Trung tính.
3. **Hướng ưu tiên** của ngày giao dịch (từ nhãn tính tới hết phiên trước):
   - Bias dài hạn là Tăng/Giảm → hướng ưu tiên = bias dài hạn.
   - Không thì: nhãn phiên trước là Tăng/Giảm → lấy nhãn đó; nhãn Chồng → **Cân bằng**.
4. **Nhóm bias** (chỉ để báo cáo): `đối xứng` (dài hạn và nhãn hôm trước cùng chiều) · `không đối xứng` (ngược chiều; hướng ưu tiên theo dài hạn) · `dài hạn + hôm trước chồng` · `chỉ bias ngày` (dài hạn trung tính) · `cân bằng`.
5. Composition 3 tháng: **không dùng** (dữ liệu dày chỉ có từ 14/09). Xem mục 10.

## 4. Big trade (proxy) và điểm kích hoạt

1. **Bong bóng** = một ô footprint (1 nến M1 × 1 mức giá 1 tick) trong RTH có `ask_vol ≥ 60` → bong bóng **buy** tại giá đó; `bid_vol ≥ 60` → bong bóng **sell**. Một ô có thể sinh cả hai. Bong bóng thuộc nến M5 chứa phút đó. Ngưỡng cố định **60**; cột phụ chạy lại với 75.
2. **Điểm kích hoạt sell** tại nến M5 `k` (đối xứng cho buy: đổi vai buy/sell, đổi chiều so sánh):
   - Vế thắng: `C_k < O_k`, và có ≥ 1 bong bóng sell của nến `k` có giá `p` thoả `C_k ≤ p ≤ O_k` (nằm trong thân).
   - Vế thua: có nến `j ∈ {k−1, k}` (cùng phiên) chứa ≥ 1 bong bóng buy có giá `p > C_j` **và** `p > C_k` (phe mua đang lỗ lúc nến của họ đóng và lúc nến kích hoạt đóng). Nếu cả `k−1` và `k` đều thoả, lấy `j = k−1`.
   - **Mẫu** = các nến `j..k`. `H_mẫu = max(high)`, `L_mẫu = min(low)`, `O_đầu = O_j`.
3. Khung giờ: nến kích hoạt `k` có giờ bắt đầu trong [09:35, 15:25] NY (đóng từ 09:40 tới 15:30). Nến 09:30 chỉ được làm nến thua `j`.

## 5. Sổ 1 — Locked value

### 5.1 Danh sách mốc của ngày
- **Mốc các phiên trước**: VAH, POC, VAL của 5 phiên đầy đủ liền trước (`D1` = hôm trước … `D5`). Đích của VAH/VAL = POC của cùng phiên đó.
- **Mốc profile đang hình thành** (`DEV`): VAH, VAL của profile ngày đang hình thành (mục 2.5). Đích = POC đang hình thành. Không dùng POC đang hình thành làm mốc vào lệnh.
- **Bề dày vùng**: `Z = floor(0,25 × medr(phiên trước) / 0,25 + 0,5) × 0,25` điểm. Vùng của mốc `L` = [L − Z, L + Z]. TRAIN: Z trung vị 8,6 điểm (4,25 → 25,75).

### 5.2 Hướng được phép tại mỗi mốc
| Mốc | Lệnh được phép |
|---|---|
| VAH (mọi nhóm) | chỉ **sell** |
| VAL (mọi nhóm) | chỉ **buy** |
| POC các phiên trước | **buy** nếu hướng ưu tiên Tăng, **sell** nếu Giảm, không lệnh nếu Cân bằng |

**Lệnh đánh ngược** = lệnh ở VAH/VAL của `DEV` (luôn luôn), hoặc ở VAH/VAL các phiên trước mà **không cùng** hướng ưu tiên (sell VAH khi hướng ≠ Giảm; buy VAL khi hướng ≠ Tăng). Lệnh ở POC và lệnh VAH/VAL cùng hướng ưu tiên là **lệnh thuận**.

### 5.3 Điều kiện vị trí (sell tại mốc L; buy thì đối xứng)
- `H_mẫu ≥ L − Z` (mẫu đã chạm vùng),
- `O_đầu ≤ L + Z` (giá đi lên vào vùng, không phải rơi từ trên xuống),
- `C_k ≤ L + Z` (nến kích hoạt không đóng trên vùng).

Buy: `L_mẫu ≤ L + Z`, `O_đầu ≥ L − Z`, `C_k ≥ L − Z`.

### 5.4 Stop, cỡ stop, đích
- `SL sell = max(H_mẫu, L + Z) + 2,0` · `SL buy = min(L_mẫu, L − Z) − 2,0`.
- `R_dự kiến = |SL − C_k|`. Bỏ nếu `R_dự kiến > 2,5 × medr(phiên trước)`.
- Lệnh đánh ngược: bỏ nếu khoảng từ `C_k` tới POC đích (theo chiều lệnh) `< 2 × R_dự kiến` (luật "đích tự nhiên gần hơn 2R thì chưa đáng vào"). Lệnh thuận không xét luật này.

### 5.5 Một điểm kích hoạt khớp nhiều mốc
Trong các mốc qua hết 5.2–5.4, chọn theo thứ tự: nhóm `D1, D2, D3, D4, D5, DEV` → mốc gần đầu mút mẫu nhất (`|H_mẫu − L|` với sell, `|L_mẫu − L|` với buy) → VAH/VAL trước POC. Mỗi điểm kích hoạt tối đa 1 lệnh.

### 5.6 Quản lý
- Đang có lệnh mở trong sổ 1 → bỏ qua tín hiệu mới (không xếp hàng).
- Một mốc vừa cho lệnh **thua** (kết cục SL) → khoá mốc đó tới hết ngày. Khoá theo định danh (nhóm, loại mốc); `DEV-VAH` và `DEV-VAL` là hai định danh.
- Không giới hạn số lệnh/ngày.

## 6. Sổ 2 — Momentum

Tại nến M5 `k` trong khung giờ mục 4.3, `k ≥ 6`. Sell (buy đối xứng):
1. `C_k < O_k`; `W` = các bong bóng sell của nến `k` có `C_k ≤ p ≤ O_k`, khác rỗng; `B` = mọi bong bóng buy của nến `k`, khác rỗng.
2. Phe mua ở trên: `max(B) > max(W)`. Đóng dưới cụm bán: `C_k < min(W)`.
3. Đang có đà: `C_k < min(C_{k−6} … C_{k−1})` **và** `C_k < VWAP_k`.
4. `SL = H_k + 2,0` (buy: `L_k − 2,0`). Bỏ nếu `R_dự kiến > 2,5 × medr(phiên trước)`.
5. Không lọc theo hướng ưu tiên; ghi nhãn `thuận / ngược / cân bằng` để báo cáo.
6. Quản lý: khi giá chạm **+1R** thì từ nến M1 kế tiếp dời stop về giá vào (hoà vốn); sau đó giữ tới khi chạm stop hoà vốn hoặc tới giờ đóng cuối phiên. Không có TP cố định.

## 7. Sổ 3 — Điểm kích hoạt trần

Mọi điểm kích hoạt mục 4, cả hai hướng, không xét mốc, không xét bias. `SL = H_mẫu + 2,0` (buy: `L_mẫu − 2,0`); bỏ nếu `R_dự kiến > 2,5 × medr(phiên trước)`; TP 2R; quản lý như sổ 1 (không có khoá mốc).

## 8. Khớp lệnh, mô phỏng, báo cáo

### 8.1 Khớp lệnh (cả ba sổ)
- Vào ở **open của nến M1 đầu tiên sau khi nến `k` đóng**. `R = |giá vào − SL|`; `R ≤ 0` thì bỏ. Sổ 1, 3: `TP = giá vào ± 2R`, làm tròn về tick gần nhất.
- Duyệt từng nến M1 từ nến vào lệnh: chạm SL → thua tại SL; không thì chạm TP → thắng tại TP. **Cùng một nến M1 chạm cả SL và TP (hoặc SL và mốc +1R của sổ 2) → tính SL.**
- Đóng cuối phiên: còn lệnh tới nến M1 **15:55 NY** thì thoát ở open nến đó (kết cục `TIME`).
- Chi phí **1,0 điểm/lệnh**: `r = (điểm lời lỗ − 1,0) / R`. Lệnh sổ 2 thoát ở hoà vốn có `r = −1,0 / R`.
- Lệnh "thua" để khoá mốc (5.6) = kết cục SL.

### 8.2 Bảng phải ra (mỗi sổ; riêng TRAIN, riêng TEST, và gộp)
Cột: số lệnh · WR · R/lệnh sau phí · R/lệnh trước phí · tổng R · chuỗi thua dài nhất · sụt giảm lớn nhất (R) · lệnh/ngày · R trung vị (điểm) · số kết cục TP / SL / TIME.

Dòng tách nhóm:
- Sổ 1: theo nhóm mốc (`mốc hôm trước` = D1, `mốc 2–5 phiên trước`, `rìa profile đang hình thành`); theo loại mốc (POC / VAH / VAL); lệnh thuận / đánh ngược; nhóm bias (mục 3.4); buy / sell; cùng nến / hai nến; có delta level trong mẫu hay không (mục 8.4).
- Sổ 2: thuận / ngược / cân bằng; buy / sell; **tỉ lệ chạm +1R trước stop** (so với câu "~75%" của video); cột phụ "chốt hẳn ở 1R".
- Sổ 3: thuận / ngược / cân bằng; buy / sell; cùng nến / hai nến; nửa giờ đầu (kích hoạt đóng trước 10:00) / phần còn lại.

Cột phụ, **chốt trước, không dùng để chọn tham số**: ngưỡng bong bóng 75 · sổ 1 bỏ luật đích tự nhiên · sổ 1 bỏ trần cỡ stop · chi phí 1,5 điểm · sổ 1, 3 với TP 1R.

### 8.3 Đối chứng vào ngẫu nhiên
Mỗi lệnh thật sinh 200 lệnh ngẫu nhiên: cùng sổ, cùng hướng, cùng khoảng stop theo điểm, cùng luật TP/hoà vốn/đóng cuối phiên/chi phí; vào ở open một nến M1 ngẫu nhiên có giờ NY trong ±30 phút quanh giờ vào của lệnh thật, thuộc một ngày giao dịch bất kỳ **trong cùng giai đoạn** (TRAIN với TRAIN, TEST với TEST), không vào sau 15:30. Lập 1.000 bộ (mỗi bộ bốc 1 lệnh ngẫu nhiên cho mỗi lệnh thật), lấy R/lệnh của từng bộ. Báo: trung vị, phân vị 95, và vị trí phần trăm của R/lệnh thật. Hạt giống cố định, ghi vào báo cáo.

### 8.4 Nhãn delta level (chỉ báo cáo, không lọc)
Với lệnh ở VAH/VAL của các phiên trước: delta level = giữa hàng (5 điểm) có delta **âm nhất** trong các hàng nằm từ VAH trở lên của profile phiên đó (cho sell VAH); delta **dương nhất** trong các hàng nằm từ VAL trở xuống (cho buy VAL). Nhãn `có delta level trong mẫu` = `L_mẫu ≤ delta level ≤ H_mẫu`. TRAIN: chỉ 1/18 ứng viên có nhãn này, nên dòng tách sẽ gần như trống.

### 8.5 Luật kết luận (chốt trước)
- "Có bằng chứng lợi thế" cho một sổ chỉ khi **trên TEST**: n ≥ 30, R/lệnh sau phí > 0, và vượt phân vị 95 của đối chứng ngẫu nhiên.
- Sổ 1 gần như chắc chắn n < 30 trên TEST ⇒ kết luận cho sổ 1 đọc trên **gộp TRAIN + TEST** với cùng hai điều kiện sau, và phải ghi rõ đây là bằng chứng yếu hơn: Fable chưa nhìn lời lỗ trên TRAIN, nhưng định nghĩa được chọn sau khi đếm tần suất trên TRAIN. Gộp mà n < 30 → ghi "**không đủ mẫu để kết luận**", không diễn giải WR.
- Kết quả xấu thì báo nguyên. Không chạy lại với tham số khác rồi gọi đó là kiểm tra mù.

## 9. Số đo trên TRAIN (chỉ tần suất)

| Đo | Kết quả |
|---|---|
| Phiên đầy đủ / ngày giao dịch | 40 / 38 |
| Nhãn ngày (39 nhãn) | Giảm 14 · Chồng 13 · Tăng 12 |
| Độ chồng VA hai ngày liền | 23/39 cặp bằng 0; 14 cặp ≥ 0,5; **không cặp nào trong 0,3–0,5** ⇒ ngưỡng 0,5 không nhạy |
| Hướng ưu tiên (38 ngày) | Giảm 16 · Tăng 13 · Cân bằng 9 |
| Nhóm bias | chỉ bias ngày 12 · đối xứng 12 · cân bằng 9 · dài hạn + hôm trước chồng 3 · **không đối xứng 2** |
| Bề rộng VA / biên độ RTH | trung vị 169 / 340 điểm |
| POC theo hàng 1 điểm | hàng lớn nhì = 97% hàng POC (trung vị) ⇒ POC rất dễ nhảy; vì vậy dùng hàng 5 điểm + vùng ±Z |
| Ngày RTH có chạm mốc hôm trước (trong khung giờ) | POC 39% · VAH 39% · VAL 37% |
| Lần chạm đầu mốc hôm trước, 1R = `medr` | bật lại 15 · xuyên qua 20 (43% bật, n = 35) — không thấy mốc "giữ" hơn tung đồng xu |
| `max_one_trade` | bằng 0 ở cả 2.570.065 ô ⇒ không có lệnh đơn |
| Bong bóng (ô 1 tick × M1, một phía ≥ 60) | 2,08 bong bóng/nến M5; 50% nến có bong bóng; 11,4% nến có > 3; 15:30–16:00 vọt lên 11,7/nến |
| Cùng luật với ngưỡng 75 | 1,15/nến; 4,5% nến có > 3 |
| Điểm kích hoạt 2 vế, mọi nơi | 7,8/ngày (ngưỡng 60) · 3,1/ngày (ngưỡng 75) |
| Sổ 1, ứng viên (trước quản lý vị thế) | **18 trong 38 ngày = 0,47/ngày**; 10 ngày có tín hiệu; D1 9 · D4–D5 4 · DEV 5; đánh ngược 9; sell 10 / buy 8 |
| Sổ 1, `R_dự kiến` | phân vị 10/25/50/75/90 = 28 / 38 / 44 / 71 / 104 điểm |
| Sổ 1 nếu bỏ luật đích tự nhiên và trần stop | khoảng 40 tín hiệu ≈ 1/ngày |
| Sổ 2 (Momentum), ứng viên | 56 = 1,47/ngày; `R_dự kiến` trung vị 43 điểm |
| Sổ 3 (kích hoạt trần), ứng viên | 203 = 5,34/ngày; `R_dự kiến` trung vị 48 điểm |
| Gap giữa hai nến M5 trong RTH | trung vị 0,25 điểm; chỉ 1/3.080 nến lệch ≥ 5 điểm |
| Mốc phiên đêm (VAH/VAL) | 14 tín hiệu đánh ngược, **0** qua luật đích ≥ 2R (stop 85–98 điểm, VA phiên đêm hẹp) |

Ứng viên tham chiếu để đối chiếu: `fable_measure/ref_signals_train.csv` (sổ 1), `ref_momentum_train.csv` (sổ 2), `ref_trigger_tran_train.csv` (sổ 3), `ref_days_train.csv` (bias, Z, mốc hôm trước từng ngày). Sinh bởi `fable_measure/ref_signals_train.py`.

## 10. Mô hình trong giáo án: chọn và loại

| Mô hình | Quyết định | Lý do |
|---|---|---|
| Locked value | **Chọn** (sổ 1) | Mốc và điểm kích hoạt đều định nghĩa được bằng số |
| Đánh ngược ở rìa về POC | **Gộp vào sổ 1** | VAH/VAL các phiên trước + rìa profile đang hình thành, kèm luật đích ≥ 2R |
| Momentum | **Chọn** (sổ 2) | Hình nến mô tả rõ; "đang có đà" phải tự định nghĩa |
| Điểm kích hoạt | **Tách thành sổ 3** | Sổ 1 quá ít lệnh; sổ 3 đủ mẫu để biết riêng điểm kích hoạt có giá trị không |
| Sniper level / delta level | Loại, chỉ gắn nhãn (8.4) | Phải "kéo profile qua đúng đoạn phe chủ động ra tay" bằng mắt; "delta lớn bất thường" không có số |
| Reload, Bậc thang | Loại | Cần định nghĩa swing, nấc, "cụm big trade của nhịp trước"; mỗi cách chọn ra một bot khác |
| Khoảng trống (gap) | Loại | NQ trong RTH gần như không có gap giữa nến M5 (1/3.080) |
| Phá vùng cân bằng / failed auction | Loại | "Nhịp giá nhanh hẳn lên" không có số; phần failed auction trùng với vế thua của điểm kích hoạt |
| Mốc profile phiên đêm, tuyến phòng thủ cuối | Loại | Đo được: 0/14 tín hiệu qua luật đích ≥ 2R |
| Best effort (range 40 tick) | Loại | Học viên chỉ đoán cách tính |
| Composition 3 tháng, VWAP làm zone | Loại | Dữ liệu dày chưa đủ 3 tháng; VWAP chỉ dùng làm điều kiện đà ở sổ 2 |

## 11. Chỗ giáo án mơ hồ, agent tự chọn

Mọi dòng dưới đây là **lựa chọn của Fable, không phải của Fabio hay học viên làm video**.

1. **Proxy big trade** = ô 1 tick × 1 phút có một phía ≥ 60. Dữ liệu không có lệnh đơn; ô này đo "khối lượng chủ động dồn vào một giá trong một phút", gồm cả trường hợp nhiều lệnh nhỏ đập vào một lệnh limit lớn. Lý do chọn: có phía buy/sell rõ; ngưỡng 60 của video áp vào cho đúng mật độ video mô tả (11% nến có > 3 bong bóng); bong bóng rải cả phiên. Hai phương án bị loại: luật "Big volume theo hàng" kiểu CORVEN (≥ 4,25 × nền 20 nến) dồn gần hết vào 09:30–10:00 và 15:30–16:00, giữa phiên chỉ 0,02 bong bóng/nến; ngưỡng tuyệt đối trên hàng 8 tick thì trung vị một phía đã 56 hợp đồng nên 60–75 vô nghĩa.
2. **"Bị kẹt / hấp thụ"** = bong bóng của phe thua đang lỗ lúc đóng nến. Không dùng định nghĩa hấp thụ theo delta không có bong bóng.
3. **"Trong thân nến"** tính cả hai đầu thân; không yêu cầu bong bóng phe thua nằm trong vùng, chỉ cần mẫu chạm vùng.
4. **Ngưỡng "chồng phần lớn" = 0,5** bề rộng VA hẹp hơn; so với profile gộp của cả khối chồng.
5. **Bias dài hạn** = tổng 5 nhãn, ngưỡng ±2; ngày không đối xứng đi theo dài hạn.
6. **Hàng profile 5 điểm, vùng ±0,25 × medr, đệm stop 2 điểm, trần stop 2,5 × medr.**
7. **Mốc 2–5 phiên trước** dùng cùng luật hướng với mốc hôm trước (giáo án chỉ nói "các ngày trước" cho locked value, quy trình 2026 chỉ nói hôm trước).
8. **Sell ở VAH cả khi hướng ưu tiên Tăng** (đánh ngược về POC) theo quy trình 2026; con số "VAH ~30%" của học viên chưa kiểm.
9. **Luật đích tự nhiên chỉ áp cho lệnh đánh ngược**, đích = POC của chính profile đó.
10. **Điều kiện vị trí 5.3**, thứ tự ưu tiên mốc 5.5, khoá mốc sau lệnh thua 5.6.
11. **Momentum:** "đang có đà" = đóng vượt 6 nến trước + đúng phía VWAP; "để chạy" = giữ tới cuối phiên với stop hoà vốn; chỉ vào ngay lúc đóng nến (bỏ cách "chờ hồi vào thân").
12. **Khung giờ** 09:40–15:30, đóng lệnh 15:55; chi phí 1,0 điểm; cùng nến chạm SL và TP tính SL.
13. **Bỏ qua** "cách giá đi tới vùng" (vất vả hay dễ dàng), "giá đã phá vùng cầu gần nhất", phản ứng mạnh/yếu: chưa có định nghĩa bằng số.

## 12. Test Opus phải viết

Unit test trên ca dựng tay (không đọc file dữ liệu):
1. `value_area`: profile 1 đỉnh; 2 đỉnh bằng nhau (POC = hàng thấp); hoà hai bên (lấy bên trên); chạm biên một bên; hàng trống ở giữa; tổng VA ≥ 70% và bỏ bước cuối thì < 70%.
2. Giá mốc: hàng → POC giữa hàng, VAL đáy, VAH đỉnh; `tk` âm/biên hàng (giá chia hết cho 5 và giá x,75).
3. Nhãn ngày: chồng đúng 0,5 (→ Chồng); 0,49 (→ Tăng/Giảm theo tổng VAH + VAL); khối chồng 3 ngày dùng VA gộp; reset khối sau ngày Tăng.
4. Bias dài hạn và hướng ưu tiên: đủ 5 nhánh nhóm bias; chưa đủ 5 nhãn.
5. Bong bóng: ô có cả bid và ask ≥ 60 sinh 2 bong bóng; ô 59 không sinh; gán đúng nến M5 ở phút biên (xx:04 và xx:05).
6. Điểm kích hoạt: cùng nến; hai nến; bong bóng thắng nằm đúng mép thân (tính); nằm ở râu (không tính); bong bóng thua bằng đúng giá đóng (không tính); nến doji `C = O` (không kích hoạt); cả `k−1` và `k` thoả → `j = k−1`; đối xứng buy/sell bằng cách lật dấu giá.
7. Sổ 1: từng điều kiện 5.3 sai một cái → loại; trần stop; luật đích đúng biên 2R (bằng 2R → nhận); ưu tiên mốc 5.5; khoá mốc sau SL, không khoá sau TP/TIME; đang có lệnh thì bỏ tín hiệu.
8. Sổ 2: `max(B) = max(W)` → loại; `C_k = min(W)` → loại; đóng bằng đúng đáy 6 nến → loại; dời hoà vốn bắt đầu từ nến M1 **sau** nến chạm 1R; nến chạm cả SL và 1R → SL.
9. Mô phỏng: cùng nến chạm SL và TP → SL; đóng 15:55; chi phí; `R ≤ 0` bỏ; lệnh vào ở nến M1 ngay sau nến `k`.
10. Lịch: ngày đổi giờ 2026-11-01 (RTH 13:30 UTC ngày 30/10, 14:30 UTC ngày 02/11); phiên < 385 nến bị bỏ và không làm "hôm trước".

Test trên dữ liệu thật:
11. **Khớp tham chiếu TRAIN**: ứng viên của bản cài đặt (trước quản lý vị thế) trùng từng dòng với `ref_signals_train.csv`, `ref_momentum_train.csv`, `ref_trigger_tran_train.csv`; bảng ngày trùng `ref_days_train.csv`. Lệch thì tìm bên sai trước khi chạy TEST (bản tham chiếu cũng có thể sai so với spec; spec là chuẩn).
12. Ghép file: kiểm tra trùng khớp phần chồng A/B (mục 1.1).
13. Không nhìn trước: cắt dữ liệu tại một nến bất kỳ, tín hiệu trước nến đó không đổi.
14. Nếu sau này port C#: so danh sách ứng viên Python ↔ C# trên cùng file, cộng bù múi giờ (indicator C# chạy UTC+7).

## 13. Điều Fable chưa chắc

1. Proxy bong bóng có thể không giống bong bóng big trade trên Optimus Flow. Nên xuất 1 ngày bong bóng ra chart để người học so bằng mắt trước khi tin kết quả.
2. Sổ 1 quá hiếm (0,47/ngày) để kiểm định trong 54 ngày giao dịch. Muốn kết luận cần thêm dữ liệu NQ dày (hợp đồng NQU26, NQH27).
3. TRAIN rất xu hướng (23/39 cặp ngày VA không chồng nhau, có ngày biên độ 1.510 điểm); TEST có thể khác chế độ.
4. `medr` của phiên trước có thể lệch xa biên độ hôm nay sau ngày biến động mạnh (Z từng lên 25,75 điểm).
5. Stop trung vị 44 điểm, TP 2R = 88 điểm trên nền biên độ RTH 340 điểm: nhiều lệnh có thể kết thúc bằng `TIME`.
