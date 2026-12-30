# SPEC — Lớp "Vùng hợp lưu": kháng cự / hỗ trợ từ nến × volume profile (SessionZones)

Fable viết 2026-12-07 để Opus port sang C#. **Đọc §0 trước** (thay đổi lần 3), rồi **§0c** (2026-12-24: lớp gần + chỗ nối). Nguồn sự thật: `hl_ref.py`. Fixture: `fixture/`. Ảnh mô phỏng: `ui/`.
Chỉ đo trên NQZ26; mọi ngưỡng tính theo U nên mã khác vẫn chạy.

> **2026-12-15 (người dùng chốt): mọi vùng hợp lưu BẮT BUỘC có HVN.** Cụm S/R chỉ thành vùng khi có ít nhất một HVN (ngày / tuần này / tuần đã đóng) chạm nó; POC / VAH / VAL / VWAP chỉ được đi kèm (vd "HVN tuần trước + VWAP tuần 16/11"). "Kháng cự + VAL" không có HVN ⇒ không vẽ. Hộp HVN chờ giữ nguyên. Fixture 28 ca: 175 → 107 vùng.
>
> **2026-12-15 (lần 2): HVN ngày của MỌI phiên đã đóng trong tuần này** (thứ 4 ⇒ HVN ngày thứ 3 + thứ 2), không chỉ hôm qua (`HlDayWeek`). Tuần đã đóng vẫn dùng HVN tuần (đã bao các ngày của nó). POC/VAH/VAL/VWAP ngày vẫn chỉ hôm qua. Fixture: 113 vùng, 31 hộp chờ.
>
> **2026-12-15 (lần 3): gom điểm quay đầu của vùng hợp lưu trong 0,35 U** (`HlWC`, trước dùng chung WC 0,30 với vùng mạnh — vùng mạnh giữ 0,30). Ca NQZ26 21/10: 4 điểm 29 727,5 → 29 754 trải 26,5 điểm (> 0,30 U = 24) nên rớt; nay thành "Hỗ trợ · HVN tuần này + HVN/POC hôm qua + HVN ngày 19/10". Fixture: 96 vùng hợp lưu + 22 hộp chờ (trước 87 + 26).
>
> **2026-12-24 (người dùng chốt): thêm LỚP GẦN — xem §0c.** Điểm quay đầu của 5 phiên gần nhất, ≥ 2 lần, chạm HVN **hoặc** VAH / VAL của kỳ gần **hoặc** delta level ⇒ cũng thành vùng hợp lưu (nới luật "bắt buộc có HVN" riêng cho lớp này). Đỉnh / đáy bằng nhau không có thành phần VP: chưa vẽ. Lớp 30 ngày giữ nguyên. Kèm sửa bộ chặn chỗ nối hợp đồng cho mã chỉ số CME (§0c.8). Fixture: 96 vùng 30 ngày + 123 vùng lớp gần + 9 hộp chờ.

## 0. THAY ĐỔI 2026-12-07 LẦN 3 — đi từ volume profile, nguồn là cả cửa sổ 1 tháng, vẽ đủ vùng

Mục này **thắng** mọi mục phía dưới (bản lần 1–2). Nguồn sự thật: `hl_ref.py`. Chỉ đo hình học vùng, không đo phản ứng giá.

### 0.1 Luồng mới (theo đúng ý người dùng)

1. Dựng **thành phần volume profile** trong cửa sổ 30 ngày: 3 tuần đã đóng (tuần trước, tuần trước nữa, tuần trước đó nữa), tuần này tới hết hôm qua, hôm qua.
2. Dựng **cụm điểm quay đầu** từ mọi nến M30 trong cửa sổ (không còn "5 phiên gần nhất").
3. Đi **từ từng thành phần VP**, tìm cụm chạm nó:
   - có cụm chạm ⇒ **vùng hợp lưu**, thu hẹp theo cụm (luật biên cũ);
   - hộp HVN "đẹp" không chạm cụm nào, giá đã rời đi ≥ 2 U và chưa quay lại ⇒ **hộp HVN chờ**, vẽ nguyên bề rộng hộp;
   - còn lại ⇒ không vẽ. POC / VAH / VAL / VWAP không có cụm ⇒ không vẽ. Cụm S/R không có VP ⇒ không vẽ.
4. Vẽ **hết** (bỏ bán kính 4 U, bỏ trần 2 vùng mỗi phía); chỉ bỏ vùng nằm sát vùng mạnh hơn (< 0,30 U).

### 0.2 Hằng số

| Tên | Giá trị | Ghi chú |
|---|---|---|
| `HistoryDays` | **30** (trước 35) | cửa sổ chuẩn = 30 ngày lịch trước nến đang chạy; người dùng luôn đặt range 1 tháng |
| `NMin` | **4** (trước 3) | xem §0.9: với cả tháng, "≥ 3 lần" không còn chọn lọc |
| `HlWeeks` | 9 | số tuần đã đóng tối đa; cửa sổ 30 ngày luôn cho đúng 3 |
| `HlDayHvn` | 1 | chỉ lấy HVN ngày của hôm qua (trước: 5 phiên, `HvnDays`) |
| `HlAway` | 2,0 | = `HvnAway` đang có: "đã rời đi" tính từ mép hộp, × U |
| `HlFreshBoth` | bật | hộp "đẹp" = `HvnCluster.Lon` **và** `HvnCluster.Noi` |
| `VnOffsetHours` | 7 | ngày trong nhãn tuần lấy theo giờ VN |
| `HlWMax`, `HlSep`, `HlMaxNames`, `WC`, `Tol`, `WMin`, `K`, `M`, `R`, nhóm `Hvn*`, `MinDayBars`, `MinWeekBars`, `UnitDays`, `GapMinutes`, `WeekGapHours`, `SideLookback`, `VaFrac` | giữ nguyên | |

**Bỏ hẳn** khỏi lớp này: `LB`, `HvnDays`, `HlRadius`, `HlMaxSide`. Không thêm ô Settings nào.

Đơn vị **U giữ nguyên** (TB High − Low nến M30 của 5 phiên đã đóng): U chỉ là thước đo biên độ hiện tại để đặt bề rộng vùng và ngưỡng,
không phải nguồn vùng. Đổi U sang TB cả tháng sẽ làm bề rộng vùng trễ theo biên độ cũ.

### 0.3 Cửa sổ dữ liệu (bất biến theo khung chart)

- `start = CanonicalStart(t, 30)` = nến M30 đầu tiên có `t ≥ t(nến đang chạy) − 30 ngày`. Dựng `SzSeries` trên `[start..last]` như cũ.
- History M30 phụ vẫn tải 45 ngày. Điều kiện dùng history phụ ở `SessionZones.cs` (`TotalDays < HistoryDays + 1`) tự đổi theo `HistoryDays`.
- **Tuần đầu của cửa sổ (`Weeks[0]`) không bao giờ dựng profile tuần**, kể cả khi nó trọn vẹn hay còn ≥ `MinWeekBars` nến
  (từ trong cửa sổ không biết chắc nó có bị cắt hay không ⇒ bỏ luôn cho chính xác và ổn định). Hệ quả: lúc nào cũng có đúng **3 tuần đã đóng** (w1, w2, w3).
- **Phiên đầu của cửa sổ (`Days[0]`) không bao giờ dựng profile ngày** (cùng lý do).
- Điểm quay đầu vẫn lấy từ mọi nến của cửa sổ, kể cả trong tuần đầu (điểm quay đầu không cần profile trọn vẹn). Hai phiên đầu không có U ⇒ không có điểm (như cũ).
- Tuần này là `Weeks[0]` (chỉ xảy ra khi dữ liệu < 30 ngày) ⇒ không có `hvn_w0`.

### 0.4 Bước 1 — thành phần VP của phiên d (cache theo phiên) — `day_levels`

Viết mới, **không gọi `StrongZones.DayLevels` nữa** (tên mức khác, số kỳ khác). Vẫn dùng `ProfileStats` và `HvnClusters` nguyên trạng.
`a0 = Days[d].a`, `w = WeekOf[a0]`. Phát mức theo đúng thứ tự sau:

1. **Tuần này tới hết hôm qua**: nếu `w ≥ 1` và `(a0 − 1) − Weeks[w].a + 1 ≥ MinWeekBars` ⇒ `HvnClusters` trên `[Weeks[w].a, a0 − 1]` với `HvnMassWeek` ⇒ các dải `hvn_w0`.
2. **Tuần đã đóng** `k = 1, 2, …, HlWeeks`: `wk = w − k`; `wk < 1` ⇒ dừng. `(a, b) = Weeks[wk]`.
   Ghi tên kỳ: `w1` = "tuần trước"; `wk` (k ≥ 2) = "tuần dd/MM" với dd/MM = ngày **giờ VN** (UTC + 7) của nến đầu tuần đó (`T[a]`), hai chữ số.
   Tuần có < `MinWeekBars` nến ⇒ bỏ qua (vẫn ghi tên kỳ). Ngược lại: `ProfileStats(a, b)` ⇒ bốn đường `poc_wk, vah_wk, val_wk, vwap_wk` (theo thứ tự đó), rồi `HvnClusters(a, b, HvnMassWeek)` ⇒ các dải `hvn_wk`.
3. **Hôm qua**: `y` lùi từ `d − 1` tới **1** (không lấy `Days[0]`), phiên đầu tiên có ≥ `MinDayBars` nến ⇒ kỳ `d1` = "hôm qua":
   `ProfileStats` ⇒ `poc_d1, vah_d1, val_d1, vwap_d1`; `HvnClusters(…, HvnMassDay)` ⇒ dải `hvn_d1`.
   (`HlDayHvn > 1` — chỉ để đo — lấy thêm `hvn_d2…` với tên kỳ "ngày dd/MM".)

Mỗi dải HVN mang thêm: `end` = nến cuối của profile nguồn, `mass`, `lon`, `noi` (= `HvnCluster.Lon / .Noi`). `up` của `HvnClusters` = TB (High − Low) các nến của chính profile đó (như `DayLevels`).
Không có VWAP ±1σ. Không áp `HvnOk` cho vùng hợp lưu.

Chỗ nối hợp đồng (C#; bản Python chỉ chạy một hợp đồng): kỳ nào có nến đầu nằm trước `lastSp` (chỗ nối gần nhất ≤ `a0`) ⇒ **bỏ cả kỳ** (không cắt bớt như cũ — profile bị cắt là profile sai); riêng `hvn_w0` vẫn lấy `a = max(Weeks[w].a, lastSp)`.

### 0.5 Bước 2 — cụm điểm quay đầu

`Pivots(s, p)` → giữ điểm có `Conf ≤ j` (cùng `Seg` với nến đang chạy) — **không còn điều kiện `I ≥ Days[d − LB].a`** → sắp ổn định theo `Conf` rồi `Price`
→ `Cluster(prices, WC × U)` → giữ nhóm ≥ `NMin = 4` điểm.

### 0.6 Bước 3 — đi từ VP

`chạm(L, cụm)` ⇔ `L.Lo ≤ pmax + Tol × U` và `L.Hi ≥ pmin − Tol × U`.

Duyệt từng thành phần L (thứ tự bước 1), với từng cụm:
- L chạm cụm ⇒ ghi L vào `hits` của cụm đó.
- L là dải HVN, **không chạm cụm nào**, và (`L.lon` và `L.noi`) ⇒ tính `fresh_state` (bên dưới); khác None ⇒ thêm vào danh sách **hộp HVN chờ**.

Sau đó mỗi cụm có `hits` khác rỗng thành **một** vùng hợp lưu (y như lần 2):
`names` = tập tên thành phần chạm, sắp theo khoá `(kỳ tuần trước kỳ ngày, số kỳ, loại)` — tức `w0, w1, w2, w3, d1`, trong kỳ theo `hvn, poc, vah, val, vwap`;
`band` = có dải HVN; `vp_lo` = min `L.Lo`; `vp_hi` = max `L.Hi`; kèm `pmin, pmax, n, nhigh, newest, oldest, pts`.

Vì vùng hợp lưu khoá theo **cụm** nên không bao giờ vẽ trùng:
- một hộp HVN rộng chạm hai cụm ⇒ hai vùng hẹp riêng (mỗi vùng thu hẹp theo cụm của nó; hai vùng sát nhau thì §0.7 bỏ bớt một);
- một cụm chạm hai thành phần VP rời nhau ⇒ vẫn một vùng, nhãn ghi cả hai, mép gần lấy thành phần vươn về phía giá xa hơn rồi kẹp 0,30 U.

**`fresh_state(L, j, U, a0)`** — hộp "giá đã rời đi và chưa quay lại" (chỉ dùng nến M30 **đã đóng**, `U` của phiên đang chạy):
1. Quét `i = L.end + 1 … j`, lấy nến **đầu tiên** thoả `High[i] − L.Hi ≥ HlAway × U` (hướng rời `dir = +1`) hoặc, nếu không, `L.Lo − Low[i] ≥ HlAway × U` (`dir = −1`). Không có ⇒ None (chưa rời đi ⇒ không vẽ).
2. Quét tiếp `i = away + 1 … j`, lấy nến **đầu tiên** có `High[i] ≥ L.Lo` và `Low[i] ≤ L.Hi` (nến chạm hộp):
   - không có ⇒ trạng thái `moi` ("chưa quay lại");
   - có, và `i ≥ a0` (trong phiên đang chạy) ⇒ trạng thái `lan1` ("quay lại lần đầu") — **hộp vẫn vẽ tới hết phiên** để người dùng thấy lần quay lại đầu tiên;
   - có, và `i < a0` ⇒ None: đã quay lại từ phiên trước ⇒ hết hiệu lực. (Nếu chỗ đó sau này đủ 4 điểm quay đầu thì tự thành vùng hợp lưu.)

Bước 1–3 chỉ tính lại khi có nến M30 mới.

### 0.7 Bước 4–5 — biên, chọn vùng vẽ (chạy lại mỗi khi giá đổi)

> **2026-12-28 — thay luật biên và luật phía bên dưới:** `lo, hi` = phủ cả hai kết quả `Bounds(side = −1)` và `Bounds(side = +1)` (`BoundsBoth` / `bounds_both`),
> không phụ thuộc giá ⇒ vùng đứng yên khi giá phá qua. Phía xét theo biên đã phủ: `now > hi` ⇒ hỗ trợ, `now < lo` ⇒ kháng cự, trong vùng ⇒ `SideOf(closes, lo, hi)`.
> Mép vẽ nét liền khi trùng điểm quay đầu ngoài cùng, nét đứt khi đã nới (cả mép xa lẫn mép gần). Số đo: `../bien_vung_2026-12-28/KET-QUA.md`.

**Vùng hợp lưu**: phía và biên **y như lần 2** (§4 bước 4 bên dưới: mép xa = điểm quay đầu ngoài cùng, mép gần = mép VP về phía giá, kẹp `[WMin; HlWMax] × U`).
Bỏ điều kiện `dist > HlRadius × U`. Sắp ứng viên: có dải HVN trước → nhiều tên hơn → `n` lớn hơn → `newest` lớn hơn → `lo` nhỏ hơn (ổn định);
duyệt, giữ vùng z nếu với mọi vùng k đã giữ `max(z.lo, k.lo) − min(z.hi, k.hi) ≥ HlSep × U`.

**Hộp HVN chờ** — xét **sau** khi đã chốt hết vùng hợp lưu (vùng hợp lưu luôn thắng), theo thứ tự khoá tên (w0, w1, w2, w3, d1) rồi `lo`:
- `lo, hi` = nguyên hộp HVN (không thu hẹp, không làm tròn thêm);
- `inside = lo ≤ now ≤ hi`; phía: `now > hi` ⇒ hỗ trợ; `now < lo` ⇒ kháng cự; `inside` ⇒ lấy `dir` (hướng đã rời đi);
- trạng thái hiển thị = `lan1` nếu `inside` hoặc trạng thái cấu trúc là `lan1`; ngược lại `moi`;
- giữ nếu cách mọi vùng đã giữ (cả hợp lưu lẫn hộp chờ) ≥ `HlSep × U` theo đúng công thức trên. (Hộp HVN hôm qua nằm trùng hộp HVN tuần này ⇒ chỉ còn hộp tuần.)

Kết quả = mọi vùng đã giữ, sắp theo `lo`. **Không còn trần số vùng.** Mỗi vùng có `kind` = `hl` | `hvn`.

> **2026-12-29 — hộp chờ không bị quên khi sang tuần mới:** HVN ngày của mọi phiên đã đóng thuộc các tuần cũ (`HlFreshDays` = 99 ⇒ cả cửa sổ 30 ngày) được phát
> thêm với cờ `fresh_only` / `FreshOnly`: chỉ xét hộp chờ, không vào `hits` của cụm nào ⇒ vùng hợp lưu không đổi. Luật rời đi ≥ 2 U, quay lại, HVN "đẹp" giữ nguyên.
> Trước đó HVN ngày chỉ lấy hôm qua + tuần này nên vùng giá chưa quay lại biến mất vào thứ Hai / thứ Ba (ca người dùng: HVN + POC ngày 24/12 ở ~28.351, xem ngày 29/12).
> Đo NQZ26: số hộp chờ TB 0,28 → 1,88 (tối đa 4); chỉ 5 phiên: 0,59.

### 0.8 Nhãn và cách vẽ

**Nhãn vùng hợp lưu**: `"{Kháng cự|Hỗ trợ} · {n} lần · {thành phần}"`. Thành phần: **mỗi kỳ một cụm từ**, các loại trong kỳ nối bằng `/`, rồi tới tên kỳ;
các cụm từ nối bằng ` + `, theo thứ tự kỳ `tuần này, tuần trước, tuần dd/MM (gần → xa), hôm qua`; quá `HlMaxNames = 3` cụm từ thì cắt và thêm ` +n`.
Bỏ luật gộp "HVN ngày + tuần" của lần 2.

Ví dụ thật trong fixture: `Kháng cự · 5 lần · HVN/POC tuần trước + VAL tuần 02/11` · `Hỗ trợ · 4 lần · HVN tuần trước + VWAP tuần 16/11 + VAH hôm qua` ·
`Hỗ trợ · 6 lần · HVN/POC/VWAP hôm qua` · `Kháng cự · 4 lần · HVN tuần này + VWAP tuần trước`.

**Nhãn hộp HVN chờ**: `"HVN {tên kỳ} · chưa quay lại"` hoặc `"HVN {tên kỳ} · quay lại lần đầu"` (vd `HVN tuần trước · chưa quay lại`, `HVN tuần 16/11 · chưa quay lại`). Không ghi "Kháng cự / Hỗ trợ", không ghi số lần.

**Vẽ vùng hợp lưu**: y như §7 bên dưới (nền alpha 40 / 70, mép xa nét liền 1,5 px, mép gần nét đứt nếu đã nới, tam giác tại điểm quay đầu, chữ đậm).

**Vẽ hộp HVN chờ** — phải nhìn ra ngay là loại khác:
- màu theo phía (`SupColor` / `ResColor`), nền **alpha 22** (giá trong hộp: 50);
- **cả hai mép nét đứt** 1 px (alpha 190), không có mép liền, không có tam giác;
- dải bắt đầu từ nến **sau** `end` (lúc profile nguồn chốt) tới mép phải;
- nhãn chữ **thường, nghiêng** 8 pt, cùng cột nhãn sát mép phải, xếp chung bằng `LayoutLabels`.

Vùng nằm ngoài khung giá đang xem thì không vẽ (như cũ) — nhờ đó bỏ bán kính mà chart M1 / M5 không rối.

Ảnh mô phỏng: [thứ Hai 30/11, M30 cả cửa sổ](ui/nq_2026-11-30_2030_thu_hai_ca_thang.png) · [thứ Hai 30/11, M15 3 ngày](ui/nq_2026-11-30_2030_thu_hai_3_ngay.png) ·
[27/11, hộp HVN quay lại lần đầu](ui/nq_2026-11-27_2130_hop_hvn_quay_lai_lan_dau.png) · [thứ Năm 03/12, M30 cả cửa sổ](ui/nq_2026-12-03_1600_thu_nam_ca_thang.png).

**Telegram**: báo chạm vùng hợp lưu giữ nguyên (§8). Hộp HVN chờ: báo một lần khi hộp được vẽ chuyển sang `inside`,
khoá `{symbol}|HVN|{round(lo / tick)}|{round(hi / tick)}|{Ticks của T[end]}`, nội dung `NQZ26: giá quay lại lần đầu hộp HVN tuần trước 26252.75–26317.75`.
Dòng tóm tắt thêm hộp chờ dạng `HVN 26252.75–26317.75`.

### 0.9 Số đo NQZ26 (1 434 thời điểm = mọi nến M30 từ 21/10 → 03/12/2026; `python do.py`)

| | |
|---|---|
| U trung vị | 106 điểm |
| Vùng hợp lưu mỗi thời điểm | TB 6,2 · trung vị 7 · tối đa 10 · không bao giờ 0 (bản cũ: vẽ TB 1,2) |
| — trong 4 U quanh giá | TB 1,6 · trung vị 1 · tối đa 6 · 32 % thời điểm không có vùng nào trong 4 U |
| Bề rộng vùng hợp lưu | trung vị 27,75 điểm (0,29 U) · p25 23,5 · p75 34 · tối đa 45,75 điểm |
| Hộp HVN chờ mỗi thời điểm | TB 0,95 · trung vị 1 · tối đa 2 · có ít nhất một hộp ở **75 %** thời điểm |
| — nguồn | 61 % từ profile tuần, 39 % từ hôm qua · đang "quay lại lần đầu": TB 0,27 |
| Bề rộng hộp HVN chờ | trung vị 44,75 điểm (0,45 U) · p25 28,25 · p75 65 · tối đa 85,75 điểm |
| Tổng vùng vẽ | TB 7,2 · trung vị 8 · tối đa 10 |
| Khe giữa hai vùng kề | nhỏ nhất 0,30 U · p10 0,53 U · trung vị 1,68 U ⇒ không có hai vùng chồng nhau |
| Tổng bề rộng vùng hợp lưu | 4,8 % biên độ giá của cửa sổ |
| Cụm S/R (≥ 4 lần) | TB 21,2 mỗi thời điểm; 36 % có VP, 64 % bị loại vì đứng một mình |
| Thành phần VP | phủ 18 % biên độ cửa sổ (kể cả ± Tol) |
| Nhãn vùng hợp lưu | 1 cụm từ 74 % · 2 cụm từ 24 % · 3 cụm từ 2 % · có "+n" 0 % |
| Số lần va đập mỗi vùng | trung vị 5 · tối đa 12 |
| Ổn định | 96,8 % vùng giữ nguyên biên sang nến M30 kế tiếp |

Trong dữ liệu này giá nằm gần đáy cửa sổ nên kháng cự (TB 5,2) nhiều hơn hỗ trợ (TB 1,0).

**Vì sao HVN ngày chỉ lấy hôm qua** (độ chọn lọc của "có VP"; đo trên 359 thời điểm, mỗi 4 nến):

| Nguồn HVN ngày | VP phủ biên độ cửa sổ | Cụm S/R "có VP" | Vùng hợp lưu TB | Hộp chờ TB |
|---|---|---|---|---|
| không lấy | 18 % | 36 % | 6,2 | 0,58 |
| **hôm qua (chốt)** | 18 % | 36 % | 6,2 | 0,94 |
| 5 phiên | 21 % | 37 % | 6,25 | 1,35 |
| mọi phiên trong cửa sổ | **33 %** | **53 %** | 8,3 | 2,56 |

Lấy HVN ngày của mọi phiên thì hơn nửa số cụm S/R tự nhiên thành "hợp lưu" và một phần ba biên độ giá đã là VP ⇒ mất ý "chỉ vùng mạnh thật". Chỉ 2 tuần đã đóng: 4,8 vùng hợp lưu (28 % cụm có VP).

**Vì sao NMin 3 → 4** — số cụm thật so với khi rải ngẫu nhiên cùng số điểm quay đầu trong cùng biên độ (`python do.py nn`):

| Nguồn điểm | Điểm quay đầu | ≥ 3 lần: thật / ngẫu nhiên | ≥ 4 lần | ≥ 5 lần | ≥ 6 lần |
|---|---|---|---|---|---|
| 5 phiên (bản cũ) | 56 | 7,3 / 6,7 = **1,08** | 1,43 | 2,09 | 3,73 |
| cả cửa sổ 30 ngày | 205 | 34,5 / 36,6 = 0,94 | 21,1 / 20,0 = **1,06** | 1,30 | 2,32 |

Với 205 điểm quay đầu, "3 điểm trong 0,30 U" xảy ra còn ít hơn ngẫu nhiên; `NMin = 4` giữ đúng mức chọn lọc của bản cũ (1,06 so với 1,08).
`NMin = 3` cho 10,2 vùng hợp lưu (tối đa 15); `NMin = 5` cho 4,1; `NMin = 6` cho 3,4. Phép rải ngẫu nhiên là mốc thô (giá thật không rải đều), chỉ để so tương đối.

**Hộp chờ "đẹp"**: mọi hộp `HvnClusters` (Lon hoặc Noi) ⇒ TB 2,2 hộp chờ, tối đa 4; chỉ hộp đạt cả Lon và Noi (39 % số hộp) ⇒ TB 0,95, tối đa 2.
Rời đi ≥ 1 U / 3 U ⇒ TB 0,78 / 0,79 (gần như không đổi) ⇒ giữ 2 U sẵn có.

`HlSep = 0` (chỉ bỏ vùng chồng hẳn) ⇒ 7,7 vùng hợp lưu nhưng có cặp vùng dính nhau; giữ 0,30 U.

### 0.10 Fixture (đã xuất lại)

`fixture/hl_m30_bars.csv` (1 294 nến M30 NQZ26, 25/10 → 03/12/2026) + `fixture/hl_m30_levels.csv.gz` (566 175 mức) + `fixture/hl_expected.json` (**28 ca**), tổng 2,3 MB.
Mỗi ca: `last`, `start = CanonicalStart(t[0..last], 30)`, `j`, `now`, `u`, `ky_ten` (tên kỳ), `levels` (bước 1; dải HVN có `end, mass, lon, noi`),
`clusters` (cụm có VP), `fresh` (hộp chờ **trước** khi lọc chồng: `state, dir, away, touch`), `zones` (thứ được vẽ: `kind, state, lo, hi, side, inside, dist, n, names, label, pmin, pmax, oldest, newest, pts`).
Mọi chỉ số nến là chỉ số trong file. Hộp chờ trong `zones`: `n = 0`, `pts = []`, `oldest = newest = end`, `pmin = lo`, `pmax = hi`.

Ca đáng chú ý: thứ Hai 30/11 (6 ca: tuần trước + tuần 16/11 + tuần 09/11; nhãn 3 cụm từ; hộp chờ `HVN tuần trước`); nến đầu tuần 29/11 23:00 UTC (profile tuần vừa đóng, chưa có nến rời đi);
tuần 0 trọn 230 nến vẫn bỏ (24/11 06:30); tuần 0 bị cắt còn 122 nến vẫn bỏ (27/11); hộp chờ vừa đủ điều kiện (25/11 03:00), hai hộp chờ trùng chỗ chỉ giữ hộp tuần;
nến đang chạy chạm hộp ⇒ "quay lại lần đầu" khi cấu trúc còn `moi` (27/11 14:30) và khi đã `lan1` (27/11 15:00); `now` trong hộp chờ / dưới hộp chờ (30/11 13:30);
`now` trong lõi cụm (`SideOf`); đổi vai; bề rộng tối thiểu / tối đa; 7 vùng không cụm nào bị bỏ.

Cần test dựng tay: nhãn `+n` (≥ 4 kỳ trong một vùng — không có trong dữ liệu thật), hộp chờ mà giá nhảy khoảng trống qua hộp, U = NaN, kỳ nằm vắt qua chỗ nối hợp đồng.

### 0.11 Việc Opus cần port (C#)

1. `StrongZoneParams`: `HistoryDays 35 → 30`; thêm `HlAway = 2.0`, `HlWeeks = 9`, `HlDayHvn = 1`, `HlFreshBoth = true`; lớp hợp lưu dùng số lần tối thiểu **4** (nếu `NMin` còn được `StrongZones.Compute` cũ và test cũ dùng thì thêm `HlNMin = 4` riêng); bỏ dùng `LB`, `HvnDays`, `HlRadius`, `HlMaxSide`.
2. `Confluence.Levels`: viết lại theo §0.4 (không gọi `DayLevels`); trả thêm bảng tên kỳ. `SzLevel` cần `End`, `Mass`, `Lon`, `Noi` (đã có `End`, `Mass`; thêm hai cờ từ `HvnCluster`).
3. `Confluence.Compute`: bỏ lọc `lbStart`; ghép theo §0.6; thêm `FreshState` và danh sách hộp chờ vào `HlResult`.
4. `Confluence.Display`: bỏ bán kính và trần mỗi phía; thêm hộp chờ sau vùng hợp lưu (§0.7); `HlZone` thêm `Kind`, `State`.
5. `Confluence.CompText` / `LabelOf`: nhãn theo kỳ (§0.8); thêm nhãn hộp chờ. Bỏ `ThuTu` / `Ten` tĩnh.
6. `ConfluencePainter`: kiểu vẽ hộp chờ (§0.8).
7. Telegram: thêm báo hộp chờ + dòng tóm tắt (§0.8).
8. `ConfluenceTests.cs`: đổi sang 28 ca mới + test dựng tay ở §0.10 + test bất biến theo khung chart với cửa sổ 30 ngày.

### 0.12 Chỗ dễ lệch khi port

1. **Thứ tự phát mức** ở bước 1 quyết định thứ tự `fresh` trước khi sắp; so `levels` theo tập, so `zones` theo thứ tự `lo`.
2. Khoá sắp tên: `(0 nếu kỳ tuần, 1 nếu kỳ ngày; số kỳ; chỉ số loại)`. So **số** kỳ, không so chuỗi.
3. Ngày trong nhãn: `T[a]` là UTC ⇒ cộng 7 giờ rồi lấy `dd/MM`. Tuần mở 22:00 hoặc 23:00 UTC Chủ nhật đều ra ngày thứ Hai giờ VN.
4. `Weeks[0]` và `Days[0]` luôn bỏ, kể cả khi đủ nến. Vòng lặp hôm qua dừng ở `y ≥ 1`.
5. `fresh_state`: trong cùng một nến xét **High trước, Low sau**; nến chạm chỉ tính từ `away + 1`; so `i ≥ a0` với `a0 = Days[d].a` của phiên chứa nến đang chạy.
6. `fresh_state` dùng U của phiên đang chạy ⇒ sang phiên mới U tăng thì một hộp `moi` có thể mất (không còn đủ 2 U). Đúng thiết kế, đừng cache qua phiên.
7. Hộp chờ chỉ xét cho dải HVN **không chạm cụm nào ≥ NMin** — kể cả khi cụm đó về sau bị `HlSep` bỏ. Đừng đổi thành "không chạm vùng được vẽ".
8. Hộp chờ có `inside`: nhãn đổi sang "quay lại lần đầu" dù trạng thái cấu trúc còn `moi` (nến chạm chưa đóng).
9. Phép so `HlSep` dùng chung cho cả hai loại; vùng hợp lưu được duyệt hết trước rồi mới tới hộp chờ.
10. Biên vùng hợp lưu không đổi so với lần 2 (floor / ceil ra tick, kẹp `wmax` trước rồi `wmin`). Biên hộp chờ là giá tick của `HvnClusters`, không làm tròn lại.
11. `names.Count` (dùng để xếp hạng) đếm từng tên (`hvn_w1` và `poc_w1` là hai), còn số cụm từ trong nhãn đếm theo kỳ.
12. "Hôm qua" vào thứ Hai là phiên thứ Sáu (phiên đã đóng gần nhất) — giữ chữ "hôm qua" như cũ.

## 0c. THAY ĐỔI 2026-12-24 — LỚP GẦN (5 phiên) + bộ chặn chỗ nối hợp đồng theo lịch

Người dùng chốt 2026-12-24: (1) **cho phép** vùng lớp gần không có HVN, miễn có VAH / VAL của kỳ gần hoặc delta level;
(2) đỉnh / đáy bằng nhau **không có** thành phần VP nào: **chưa vẽ**. Mục này **thêm vào** §0: lớp 30 ngày giữ nguyên từng số
(kiểm: tắt lớp gần ⇒ 28 ca ra đúng bản 15/12, `zones_no_near` trong fixture). Nguồn sự thật: `hl_ref.py` (lớp gần), `splice_ref.py` (chỗ nối).
Chỉ đo hình học vùng, không đo phản ứng giá.

### 0c.1 Vì sao
Lớp 30 ngày đòi ≥ 4 lần quay đầu + HVN ⇒ quanh giá thường trống: NQZ26, 43 % thời điểm không có vùng nào trong 4 U; vùng người dùng tự khoanh để
canh trong ngày (7 vùng ngày 24/12, rộng 16–28 điểm) phần lớn là cấu trúc của vài phiên gần nhất (2–3 lần quay đầu) trùng VAH / VAL / HVN / delta level của phiên, tuần đang chạy.

### 0c.2 Hằng số mới (không thêm ô Settings)

| Tên | Giá trị | Ghi chú |
|---|---|---|
| `HlNearDays` | 5 | điểm quay đầu của 5 phiên **đã đóng** gần nhất + phiên đang chạy (đúng 5 phiên đang dùng tính U) |
| `HlNearMin` | 2 | số lần quay đầu tối thiểu của cụm lớp gần; **0 = tắt lớp gần** |
| `DltRowTicks` | 8 | delta level: hàng 8 tick (NQ = 2 điểm, cỡ hàng footprint của giáo án) |
| `DltMult` | 3,0 | delta level: \|delta\| hàng ≥ 3 × trung vị \|delta\| các hàng |
| `DltMinRows` | 10 | profile dưới 10 hàng ⇒ không có delta level |
| `SpliceRoot` | "" | gốc mã (vd "NQ") — chọn luật chỗ nối, §0c.8 |
| `SpliceRollPct` | 0,003 | chỗ nối (mã đáo hạn quý): \|nhảy\| ≥ 0,3 % giá |
| `SpliceRollDays` | 9 | cửa sổ đổi hợp đồng = [E − 9 ngày ; E] |

`LOAI = hvn, poc, vah, val, vwap, dsell, dbuy` (thêm hai loại cuối); chữ trong nhãn: `dsell` = "delta sell", `dbuy` = "delta buy".

### 0c.3 Thành phần chỉ dành cho lớp gần — phát thêm ở cuối `day_levels`

**Kỳ gần** (theo đúng thứ tự này): `w0` nếu `hvn_w0` được dựng (cùng điều kiện, cùng đoạn nến `[a, a0 − 1]`), rồi `d1, d2, …` = đúng các kỳ ngày được dựng HVN
(hôm qua + mọi phiên đã đóng của tuần này). Sau **mọi** mức cũ, với từng kỳ gần `(ky, a, b)`: `st = ProfileStats(a, b)`; `st` null ⇒ bỏ kỳ. Ngược lại phát:
1. `vah_ky`, `val_ky` (đường) — **trừ `d1`** (đã có ở mức cũ, không phát lại);
2. các delta level của `delta_levels(a, b, st.vah, st.val)` theo đúng thứ tự hàm trả: tên `dsell_ky` (sign −1) / `dbuy_ky` (sign +1), `lo..hi` = hàng 8 tick, có `x`.

Mọi mức này mang cờ `near = true`, `band = false`. **Lớp 30 ngày và hộp HVN chờ bỏ qua mức `near`** (không ghi vào `hits`, không xét hộp chờ).
C#, chỗ nối: kỳ ngày chỉ phát khi `a ≥ lastSp` (như `AddHvn`); `w0` dùng `a = max(Weeks[w].a, lastSp)` (như `hvn_w0`).

**`delta_levels(a, b, vah, val)`** — delta level theo giáo án Fabio (hàng delta gấp ≥ 3 lần mức thường, vùng cân bằng chỉ lấy ngoài vùng giá trị, "tuyến phòng thủ cuối" ở hai đầu profile):
1. Không có delta theo giá ⇒ rỗng. Gom mọi mức giá của nến `a..b` theo hàng `r = floor(tick / R)`, `R = DltRowTicks`; delta hàng = tổng delta.
   Hàng "có mặt" = có ít nhất một mức giá trong dữ liệu (delta có thể bằng 0). Số hàng < `DltMinRows` ⇒ rỗng.
2. `med` = trung vị `|delta|` của mọi hàng có mặt (số hàng chẵn ⇒ **trung bình hai giá trị giữa**). `med ≤ 0` ⇒ rỗng.
3. Giá hàng: `lo = PriceOfTick(r·R)`, `hi = PriceOfTick(r·R + R − 1)`. Đầu trên = các hàng `lo > vah + 1e-9`; đầu dưới = các hàng `hi < val − 1e-9`.
4. Ở **mỗi đầu, mỗi phe tối đa một hàng**: phe sell = hàng delta **< 0** có `|delta|` lớn nhất; phe buy = hàng delta **> 0** có `|delta|` lớn nhất;
   hoà ⇒ hàng **giá thấp hơn**. Hàng đó là delta level ⇔ `|delta| ≥ DltMult × med` (so thẳng, **không** so qua `x`; fixture có 4 hàng đúng bằng 3,0).
5. Trả theo thứ tự: đầu trên sell, đầu trên buy, đầu dưới sell, đầu dưới buy; mỗi phần tử `(lo, hi, sign, x = |delta| / med)`. Một profile có 0 … 4 delta level.

Lấy cả hai phe (khác câu "hàng có |delta| lớn nhất" lúc brainstorm): "phe bảo vệ rìa" và "phe đánh mạnh mà giá không đi" đều là mức người dùng tự khoanh; nhãn ghi rõ phe.
Chỉ lấy hàng lớn nhất không kể phe thì mất vùng Buy 2 (27 875–27 890) của ngày 24/12.

### 0c.4 Cụm lớp gần — trong `structure`, sau khi xong cụm 30 ngày

`HlNearMin ≤ 0` ⇒ bỏ cả mục. `i0 = Days[max(0, d − HlNearDays)].a`. Lấy từ `act` (đã lọc `Conf ≤ j`, cùng `Seg`, đã sắp ổn định theo `Conf` rồi `Price`) các điểm có `I ≥ i0`
→ `Cluster(prices, HlWC × U)` → nhóm ≥ `HlNearMin` điểm. Với mỗi nhóm: `hits` = **mọi** mức (cũ lẫn `near`) chạm nhóm (`Touches`, cùng `Tol`).
Nhóm thành cụm lớp gần ⇔ `hits` có ít nhất một mức **đủ điều kiện** (`near_ok`):
- dải HVN (kỳ nào cũng được), hoặc
- delta level (`dsell_*`, `dbuy_*`), hoặc
- `vah_*` / `val_*` của kỳ gần: kỳ `w0` hoặc kỳ ngày bất kỳ (`d1, d2, …`).

POC, VWAP mọi kỳ và VAH / VAL của tuần **đã đóng** (`w1, w2, …`) chỉ đi kèm trong nhãn, không đủ để thành vùng.
Cụm lớp gần mang: `pmin, pmax, n, nhigh, newest, oldest, pts` như cụm thường; `names` = tên mọi mức trong `hits`, sắp theo `OrderKey`;
`band` = `hits` có dải HVN; `vp_lo / vp_hi` = min `lo` / max `hi` trên `hits`; cờ `near = true`. Lưu ở danh sách riêng `res.near` (không trộn vào `clusters`).

### 0c.5 Hiển thị

Ứng viên = cụm 30 ngày **rồi** cụm lớp gần; phía, biên (`Bounds`), nhãn (`LabelOf` + `CompText`) y như cũ; `kind` vẫn là `hl`, vùng mang cờ `near`.
Khoá sắp: `(near ? 1 : 0, band ? 0 : 1, −số tên, −n, −newest, lo)` ⇒ **mọi vùng 30 ngày xét trước mọi vùng lớp gần**; lọc `HlSep` như cũ.
Hộp HVN chờ vẫn xét sau cùng ⇒ vùng lớp gần chạm hộp sẽ thay hộp (hẹp hơn, khoá theo điểm quay đầu). Fixture: 13 hộp chờ bị thay, cả 13 lần vùng thay thế mang đúng tên HVN của hộp; 0 vùng 30 ngày bị mất.
Vẽ, Telegram, gọi điện: **không đổi** (vùng lớp gần là vùng hợp lưu bình thường). Nhãn ví dụ thật: `Kháng cự · 3 lần · VAH tuần này` ·
`Hỗ trợ · 2 lần · delta sell ngày 22/12` · `Kháng cự · 3 lần · VAH/delta sell tuần này + VAH hôm qua + delta sell ngày 01/12`.

### 0c.6 Số đo

NQZ26, 1 434 thời điểm (`do.py`, các biến thể lớp gần):

| | Không lớp gần (15/12) | **Chốt** | Lớp gần ≥ 3 lần | Không delta level | Lớp gần 3 phiên |
|---|---|---|---|---|---|
| Vùng hợp lưu TB / tối đa | 4,35 / 6 | **8,65 / 14** | 7,05 / 12 | 7,82 / 12 | 7,60 / 12 |
| — trong đó lớp gần TB | 0 | 4,30 | 2,69 | 3,47 | 3,25 |
| Trong 4 U quanh giá TB | 1,18 | 3,09 | 2,39 | 2,69 | 2,86 |
| Thời điểm không có vùng nào trong 4 U | 43 % | **15 %** | 26 % | 17 % | 17 % |
| Hộp HVN chờ TB | 0,73 | 0,28 | 0,47 | 0,28 | 0,35 |
| Tổng vùng vẽ TB / tối đa | 5,08 / 8 | 8,93 / 14 | 7,51 / 13 | 8,10 / 13 | 7,95 / 12 |

Bản chốt: bề rộng trung vị 29,5 điểm (0,30 U), tối đa 45,75; khe nhỏ nhất giữa hai vùng 0,30 U (p10 0,37 U); 95,9 % vùng giữ nguyên biên sang nến M30 kế; nhãn 1 cụm từ 59 %, 2: 32 %, 3: 7 %, có "+n" 1 %.

/NQ đã bù giá chỗ nối, 654 thời điểm / 50 ngày tới 24/12: tổng vùng TB 5,6 → 8,9 (tối đa 13); trong ± 3 U TB 1,5 → 2,9; thời điểm có vùng trong 1,5 U ở **cả hai phía** giá 19 % → 45 %; vùng mới mỗi ngày 1,3 → 2,6.
So với 7 vùng người dùng tự khoanh ngày 24/12 (dữ liệu đã bù, đủ 30 ngày): trùng 4, sát bên 2, không ra 1 (đỉnh bằng nhau không có VP — đúng quyết định "chưa vẽ").
Trên /NQ thô sau khi bỏ dữ liệu trước chỗ nối 13/12 (đúng thứ indicator thấy): 8 vùng — trùng 4, sát bên 1, không ra 2; bản C# cũ cùng lúc đó chỉ vẽ 2 vùng
([ảnh so sánh](../cau_truc_gan_2026-12-24/so-sanh-vung-2026-12-24.png)).
Thử thêm cả đỉnh / đáy bằng nhau không VP: TB 13,4 vùng, tối đa 20 ⇒ rối.

### 0c.7 Fixture (đã xuất lại, `python fixture.py`)

- `fixture/hl_m30_levels.csv.gz`: thêm cột thứ 4 — `i,price,volume,delta`. `hl_m30_bars.csv` không đổi.
- `fixture/hl_expected.json` (vẫn 28 ca): `params` có 5 hằng số mới; `loai`, `chu` có `dsell`, `dbuy`; mỗi ca thêm
  `near` (cụm lớp gần **đủ điều kiện**, cùng trường với `clusters`), mỗi phần tử `levels` có `near` (và `x` nếu là delta level), mỗi vùng trong `zones` có `near`,
  và `zones_no_near` = thứ được vẽ khi `HlNearMin = 0` (`kind, state, lo, hi, side, label`) = đúng `zones` của bản 15/12.
- Tổng: 228 vùng = 96 vùng 30 ngày + 123 vùng lớp gần + 9 hộp chờ (bản 15/12: 96 + 22 hộp chờ); 189 cụm lớp gần đủ điều kiện;
  vùng lớp gần theo thành phần đủ điều kiện: có HVN 46 · chỉ VAH / VAL kỳ gần 52 · nhờ delta level 25; số lần: 2 → 66, 3 → 37, 4 → 10, 5 → 5, 6 → 5;
  mức `near`: dsell 105, dbuy 102, vah 41, val 41; `x` từ đúng 3,0 (4 mức) tới 23,64.
- Chỗ nối: `fixture/splice_nq_m30.csv` (5 146 nến M30 /NQ thô 18/06 → 24/12/2026: `i,datetime,open,close`) + `fixture/splice_expected.json`
  (`root`, `tick`, `jump` = 50, `params`, `splices` = luật mới, `splices_old` = luật cũ, `rolls_true`, ca dựng tay cho `root_of`, `third_friday`, `in_roll_window`). Xuất bằng `python splice_fixture.py`.

### 0c.8 Bộ chặn chỗ nối hợp đồng — luật theo lịch cho mã chỉ số CME (`splice_ref.py`)

**Lỗi đang chạy** (đo trên /NQ:XCME thô): luật cũ = nghỉ 30–150 phút + |nhảy| ≥ 20 × 10 × tick = **50 điểm NQ ≈ 0,18 %**.
- Bắt **nhầm** khoảng trống thật qua giờ nghỉ hằng ngày: 11/11 (−138), 17/11 (+256), 19/11 (+94,5), 25/11 (+68), 01/12 (−64), 09/12 (+86,5), 14/12 23:00 UTC (−54,75) — 7 lần / 7 tuần.
  Mỗi lần vứt hết dữ liệu trước đó ⇒ lớp 30 ngày thực tế chỉ còn vài phiên (24/12: chỉ vẽ 2 vùng).
- Bỏ **sót** chỗ nối thật NQZ26 → NQH27 lúc mở cửa Chủ nhật 13/12 23:00 UTC (nghỉ 49 giờ > 150 phút; nhảy +400,75 = lệch hợp đồng 284,5 + khoảng trống thật 116,25).
- Độ lớn cú nhảy không tách được hai thứ: khoảng trống thật cuối tuần trong 6 tháng tới −1,36 % / +1,06 %, chỗ nối ≈ +1,0 % ± khoảng trống.

**Luật mới** — `IsSplice(tPrev, t, open, prevClose, root, jump, p)`:
- `jump ≤ 0` (mã một hợp đồng) ⇒ không bao giờ.
- `gap = t − tPrev` (phút) `< SpliceMinGapMin` (30) ⇒ không.
- `root ∈ {NQ, MNQ, ES, MES, YM, MYM, RTY, M2K}` (đáo hạn quý): là chỗ nối ⇔ **ngày UTC** của `t` nằm trong `[E − SpliceRollDays ; E]` với `E` = thứ Sáu tuần thứ ba của tháng 3 / 6 / 9 / 12
  (xét năm của `t` và năm kế) **và** `|open − prevClose| ≥ SpliceRollPct × prevClose`. **Không có trần khoảng nghỉ** (tính cả cuối tuần). Ngoài cửa sổ: không bao giờ.
- root khác / rỗng (vàng /GC…): **giữ luật cũ** — `gap ≤ SpliceMaxGapMin` (150) và `|open − prevClose| ≥ jump`.

`root_of(tên)`: bỏ khoảng trắng, chữ hoa, bỏ "/" đầu, cắt tại ký tự đầu tiên trong `: . @ khoảng trắng`; còn lại nếu khớp `^([A-Z0-9]{1,4}?)[FGHJKMNQUVXZ][0-9]{1,2}$`
(và bản thân nó không thuộc danh sách trên) thì lấy nhóm 1 (`MNQH27` → `MNQ`), ngược lại giữ nguyên (`/NQ:XCME` → `NQ`). Rỗng / null ⇒ "".

Kết quả trên /NQ 18/06 → 24/12/2026 (5 146 nến M30): luật mới bắt 13/09 22:00 (−394, khoảng trống thật trong cửa sổ — vô hại vì trước chỗ nối thật), **14/09 22:00 (+294,75, chỗ nối U26 → Z26)**,
09/12 23:00 (+86,5, vô hại), **13/12 23:00 (+400,75, chỗ nối Z26 → H27)**. Luật cũ: 9 lần, chỉ 1 lần thật.

Giới hạn đã biết: (1) không bù giá — dữ liệu trước chỗ nối vẫn bị bỏ (hành vi sẵn có), sau khi đổi hợp đồng lớp 30 ngày dựng lại dần trong ~3 tuần;
(2) trong cửa sổ, khoảng trống thật ≥ 0,3 % **sau** chỗ nối thật sẽ bỏ thêm vài phiên đầu của hợp đồng mới (≈ 1 lần / 9 phiên trên dữ liệu đo);
(3) chỗ nối cuối tuần mà tổng cú nhảy lọt trong ± 0,3 % sẽ sót; (4) chỉ đo 2 lần đổi hợp đồng (E − 4 và E − 5 ngày).
Đã thử "mỗi cửa sổ chỉ lấy cú nhảy lớn nhất": tháng 9 chọn nhầm khoảng trống cuối tuần 13/09 (−394) thay vì chỗ nối 14/09 (+294,75) ⇒ không dùng.

### 0c.9 Việc Opus cần port (C#)

1. `StrongZoneParams`: 8 trường ở §0c.2 (`Fingerprint` tự lấy). `Confluence.Loai` / `Chu` thêm `dsell`, `dbuy`.
2. `SzSeries`: nhận thêm delta theo giá (tham số tuỳ chọn ở **cuối** constructor, vd `Func<int, IEnumerable<KeyValuePair<double, double>>> deltaOf = null` — mọi lời gọi cũ phải còn biên dịch);
   hàm gom delta theo hàng trên `[a..b]` (mọi mức giá có mặt, kể cả delta 0). Vòng lặp chỗ nối gọi `ZonePolicy.IsSplice`.
3. `StrongZones.DeltaLevels(s, a, b, vah, val, p)` theo §0c.3. `SzLevel` thêm cờ "chỉ lớp gần" + `X`.
4. `Confluence.Levels`: phát mức lớp gần (§0c.3, kể cả luật `lastSp`). `Confluence.Compute`: lớp 30 ngày + hộp chờ bỏ qua mức lớp gần; thêm cụm lớp gần (§0c.4) vào danh sách riêng của `HlResult`.
5. `Confluence.Display`: §0c.5. `HlZone` / `HlCluster` thêm cờ lớp gần — **`HlZone.Near` đã là "mép gần"**, đặt tên khác (vd `NearLayer`).
6. `ZonePolicy`: `RootOf`, `ThirdFriday`, `InRollWindow`, `IsSplice` (§0c.8). `ProfileEngine.LastSpliceIndex` (cả hai bản) nhận thêm `root` tuỳ chọn và dùng chung `IsSplice`
   (không truyền root ⇒ luật cũ ⇒ test cũ không đổi).
7. `SessionZones.cs`: `BuildSeries` truyền `kv.Value.Delta` (cùng `PriceLevels`); `SzParams` gán `SpliceRoot = ZonePolicy.RootOf(Symbol?.Name)`; hai chỗ gọi `LastSpliceIndex` truyền root;
   `MarkPoints` duyệt cả điểm của cụm lớp gần; sửa `Description` (đang ghi "≥ 3 lần", thiếu lớp gần) và chú thích cũ. Không thêm ô Settings. `ConfluencePainter`, Telegram, gọi điện không đổi.
8. Test (`tests/`): bộ nạp fixture đọc cột `delta` khi có (fixture vùng mạnh vẫn 3 cột); 28 ca C# = Python gồm `levels` (cờ `near`, `x` ≤ 1e-9), `near`, `zones` (cờ `near`);
   hồi quy `HlNearMin = 0` ⇒ đúng `zones_no_near` và không có mức / cụm lớp gần nào ảnh hưởng; chỗ nối: C# = `splices` (root "NQ", jump 50) và = `splices_old` (root ""), ca dựng tay trong JSON;
   test dựng tay: delta level (dưới 10 hàng, trung vị số hàng chẵn, hoà ⇒ giá thấp, đúng bằng 3,0 × trung vị, hàng trong vùng giá trị bị bỏ, không có delta ⇒ rỗng),
   cụm lớp gần chỉ chạm POC / VWAP / VAH tuần đã đóng ⇒ không thành vùng, mức lớp gần không tạo vùng 30 ngày và không thành hộp chờ, vùng lớp gần thắng hộp chờ chồng nó, vùng 30 ngày thắng vùng lớp gần sát nó,
   kỳ ngày nằm trước `lastSp` không phát mức lớp gần, bất biến theo khung chart vẫn đúng.

### 0c.10 Chỗ dễ lệch khi port

1. Trung vị: sắp `|delta|` tăng dần, số hàng chẵn ⇒ trung bình hai giá trị giữa (như `numpy.median`).
2. `floor(tick / R)` là chia sàn (tick âm không xảy ra với giá thật nhưng đừng dùng phép chia cắt cụt nếu viết hàm chung).
3. Hàng "có mặt" tính theo mức giá có trong dữ liệu, kể cả khi tổng delta = 0 — nó vẫn vào trung vị.
4. Ngưỡng so `|delta| ≥ DltMult × med` bằng số thực gốc; delta là số nguyên hợp đồng nên so sánh chính xác.
5. Hoà `|delta|` ⇒ hàng giá thấp (chỉ số nhỏ nhất khi hàng sắp tăng dần). Xét riêng từng phe: hàng delta = 0 không thuộc phe nào.
6. Thứ tự phát mức lớp gần: sau **mọi** mức cũ; theo kỳ `w0, d1, d2, …`; trong kỳ: `vah`, `val` (trừ `d1`), rồi delta level theo thứ tự hàm trả.
7. `hits` của cụm lớp gần lấy trên **mọi** mức, kể cả mức cũ không đủ điều kiện (POC, VWAP…) — chúng vẫn vào `names`, `vp_lo / vp_hi` và số tên khi xếp hạng.
8. Cụm lớp gần gom lại từ đầu trên tập điểm 5 phiên (không phải cắt từ cụm 30 ngày) ⇒ có thể trùng chỗ với một cụm 30 ngày; `HlSep` lo việc bỏ bớt, vùng 30 ngày luôn thắng.
9. `i0` dùng `Days[max(0, d − HlNearDays)].a` — chỉ số trong cửa sổ, không lọc `MinDayBars`.
10. Cửa sổ đổi hợp đồng so theo **ngày UTC** của nến sau khoảng nghỉ (`T[i].Date`), hai đầu đều tính; `ThirdFriday` = ngày 1 + ((5 − thứ của ngày 1 + 7) mod 7) + 14 với Chủ nhật = 0 (.NET `DayOfWeek`).
11. Mã một hợp đồng (`SpliceJump = 0`) không có chỗ nối kể cả khi root là NQ — test fixture 28 ca chạy với `SpliceJump = 0`.

### 0c.11 Đã port (2026-12-24, Opus) — tên thật trong C#

`SzLevel.NearOnly`, `SzLevel.X` · `SzSeries(…, deltaOf = null)`, `HasDelta`, `DeltaRowsOver(a, b, rowTicks)` · `StrongZones.DeltaLevels` · `HlCluster.NearLayer`, `HlZone.NearLayer`,
`HlResult.NearClusters` · `Confluence.NearOk` · `ZonePolicy.QuarterlyRoots / RootOf / ThirdFriday / InRollWindow / IsSplice` · `LastSpliceIndex(…, root = null)`.
Test: `tests/ConfluenceTests.cs` [8b] 28/28 + hồi quy `zones_no_near`, `tests/ConfluenceNearTests.cs` [8e] delta level, [8f] lớp gần dựng tay, [8g] chỗ nối = `splice_ref.py`.

Khác bản Python (không ảnh hưởng fixture): kỳ gần thiếu khối lượng theo giá ⇒ C# vẫn phát `vah_* / val_*` từ profile gần đúng (TPO) như `AddPoints` đang làm với `d1`; delta level thì rỗng.
Có sẵn từ trước, cần nhớ khi đối chiếu qua chỗ nối: `StrongZones.Pivots` bỏ điểm quay đầu trong `M` nến đầu sau chỗ nối (`seg[i − M] ≠ seg[i]`: cửa sổ đo "bật lại" vắt qua hai hợp đồng).

Kiểm đầu-cuối một lần (không commit dữ liệu): C# trên /NQ thô 30 ngày (root "NQ", jump 50) tại 8 thời điểm 16–24/12 = Python (bỏ kỳ / điểm trước chỗ nối 13/12 23:00) — 13/13 lượt khớp;
cuối file 24/12: bản mới 8 vùng, bản cũ (luật chỗ nối cũ, không lớp gần) 2 vùng. Thứ Hai 21/12 21:30 UTC cả hai bản đều 0 vùng (một tuần sau chỗ nối, giá ở đỉnh cửa sổ).

---

> **Các mục 0b–11 dưới đây là bản lần 1–2.** Còn dùng: §1, §4 bước 4 (phía và biên), §7 (vẽ vùng hợp lưu), §8, §9, §11.
> Đã bị §0 thay: §2–§3 (cửa sổ 35 ngày, `LB`, `HlRadius`, `HlMaxSide`, `NMin = 3`), §4 bước 1–3 và 5–6, §6. Số đo và fixture cũ đã gỡ (xem §0.9, §0.10).

## 0b. Ý tưởng một câu (lần 1–2)

Một vùng chỉ được vẽ khi **nến thật đã quay đầu ở đó ≥ 3 lần** (cụm điểm quay đầu M30) **và** cụm đó chạm ít nhất một
thành phần volume profile của phiên / tuần đã đóng. S/R đứng một mình không vẽ. HVN / POC / VAH / VAL / VWAP đứng một mình không vẽ.

## 1. Thuật toán S/R đã xem, chọn gì

| Thuật toán | Cách làm | Dùng? |
|---|---|---|
| **Support Resistance Channels** (LonesomeTheBlue, TradingView) | pivot high/low → mỗi pivot làm hạt giống, gom pivot khác vào kênh rộng tối đa x % biên độ → sức mạnh = số pivot + số nến chạm → lấy kênh mạnh nhất, bỏ ra, lặp | **Có** — `StrongZones.Pivots` + `StrongZones.Cluster` đang có chính là dạng này (cửa sổ rộng tối đa 0,30 U, lấy cửa sổ nhiều điểm nhất, lặp). Hơn bản gốc ở chỗ pivot phải **bật lại ≥ 1 U** mới tính, nên là điểm quay đầu thật chứ không phải mọi đỉnh nhỏ. |
| LuxAlgo Support & Resistance with Breaks | mỗi pivot là một đường; báo phá khi nến đóng vượt | Không — đường đơn lẻ, không có khái niệm "nhiều lần va đập" |
| `vung-canh-lenh/VclCore.cs` | gom các **mốc** (đỉnh/đáy M5/M15, POC trần, VA…) theo khoảng cách, kẹp bề rộng 2–5 giá | Không — bề rộng theo giá tuyệt đối của vàng M1; README của nó ghi vị trí vùng không hơn vùng giả |
| `quantower-range/RangeLogic.cs` (`BestCluster`) | gom pivot quanh trung vị ± dung sai để tìm trần/sàn hộp đi ngang | Không — tìm một hộp range, không tìm nhiều mức |

Kết luận: giữ nguyên phần S/R đang có trong `StrongZones` (đã có test), chỉ thay **luật hợp lưu, luật biên, luật hiển thị**.

## 2. Đầu vào

Đúng thứ `StrongStructure()` trong `SessionZones.cs` đang dựng — không cần thêm nguồn dữ liệu nào:

- Nến M30 (history M30 của chart hoặc history phụ 45 ngày), cắt bằng `StrongZones.CanonicalStart(t, 35)`.
- `PriceLevels` (khối lượng theo giá) của từng nến M30.
- `tick`, `rowStep = 2 × tick`, `now` = giá hiện tại.
- Nến cuối luôn coi là nến **đang chạy**; cấu trúc tính tại `j = n − 2`.

**Không cần nến M15 phụ nữa** (`_hd15`, `ClusterStructure`).

## 3. Hằng số

Giữ nguyên từ `StrongZoneParams`: `K=2, M=6, R=1.0, LB=5, WC=0.30, NMin=3, Tol=0.10, WMin=0.20, SideLookback=400`,
toàn bộ nhóm `Hvn*`, `MinDayBars=20, UnitDays=5, MinWeekBars=60, GapMinutes=75, WeekGapHours=30, VaFrac=0.70, HistoryDays=35`.

Mới:

| Tên | Giá trị | Nghĩa |
|---|---|---|
| `HlWMax` | **0,30** (2026-12-07, trước là 0,45 — người dùng thấy vùng rộng quá) | bề rộng vùng tối đa (× U), tính từ mép xa |
| `HlSep` | 0,30 | hai vùng cách nhau dưới bấy nhiêu (× U) thì chỉ giữ vùng mạnh hơn |
| `HlRadius` | 4,0 | chỉ vẽ vùng có mép gần cách giá ≤ 4 U |
| `HlMaxSide` | 2 | tối đa 2 vùng mỗi phía giá (vùng đang chứa giá không tính vào) |
| `HlMaxNames` | 3 | nhãn ghi tối đa 3 thành phần, còn lại ghi `+n` |

Không dùng trong lớp mới: `Pad`, `Sep`, `Radius`, `MaxSide`, `MinGroup`, `GoldMin`, `GroupEdges`, `HvnAway` (`HvnOk`), `HvnRadius`, `HvnMaxSide`, vùng đệm HVN.

## 4. Thuật toán

U = `SzSeries.UnitDay[d]` của phiên chứa nến đang chạy (TB High − Low nến M30 của 5 phiên đã đóng). U là NaN ⇒ không có vùng.

### Bước 1 — Thành phần volume profile của phiên d (cố định suốt phiên, nên cache theo phiên)

Lấy `StrongZones.DayLevels(s, d, p)` rồi:

1. **Bỏ** các mức tên kết thúc bằng `_tren`, `_duoi` (VWAP ±1σ — gần trùng VAH/VAL, chỉ làm nhãn dài).
2. **Thêm** `poc_d` = `ProfileStats(hôm qua).Poc` và `poc_w` = `ProfileStats(tuần trước).Poc`, chọn "hôm qua" và "tuần trước" đúng như `DayLevels`
   (hôm qua = phiên đã đóng gần nhất có ≥ `MinDayBars` nến; tuần trước cần ≥ `MinWeekBars` nến; giữ nguyên phần cắt chỗ nối `Seg` / `lastSp`).
3. **Không** áp `HvnOk` (điều kiện "đã rời xa 2 U").

Kết quả: dải (`hvn_d` của 5 phiên, `hvn_w` của tuần trước và của tuần này tính tới hết hôm qua) và đường (`lo = hi`):
`poc_d, vah_d, val_d, vwap_d, poc_w, vah_w, val_w, vwap_w`.

Đừng thêm POC thẳng vào `DayLevels`: `StrongZones.Grade` tra `Group[name]` và test cũ so số mức.

### Bước 2 — Cụm điểm quay đầu (y như đầu `StrongZones.Compute`)

`Pivots(s, p)` → giữ điểm có `Conf ≤ j` và `I ≥ Days[max(0, d − LB)].a` (cùng `Seg`) → sắp ổn định theo `Conf` rồi theo `Price`
→ `Cluster(prices, WC × U)` → bỏ nhóm < `NMin` điểm. Mỗi cụm: `pmin`, `pmax`, `n`, `nhigh`, `newest`, `oldest`, danh sách điểm `(nến, giá, loại)`.

### Bước 3 — Hợp lưu

Thành phần L **chạm** cụm khi `L.Lo ≤ pmax + Tol × U` và `L.Hi ≥ pmin − Tol × U`.

- Không thành phần nào chạm ⇒ **bỏ cụm**.
- `names` = các tên có mặt, theo thứ tự cố định
  `hvn_w, hvn_d, poc_w, vah_w, val_w, vwap_w, poc_d, vah_d, val_d, vwap_d` (mỗi tên một lần).
- `band` = có ít nhất một dải HVN chạm.
- `vp_lo` = min `L.Lo`, `vp_hi` = max `L.Hi` trên mọi thành phần chạm.

Bước 1–3 chỉ tính lại khi có nến M30 mới (dùng lại khoá của `StrongZoneEngine`).

### Bước 4 — Phía và biên (chạy lại mỗi khi giá đổi)

**Phía** so với lõi cụm `[pmin, pmax]`:
- `now > pmax` ⇒ hỗ trợ (+1); `now < pmin` ⇒ kháng cự (−1);
- `now` trong lõi ⇒ `StrongZones.SideOf(closes, pmin, pmax, j, SideLookback)`; ra 0 ⇒ bỏ cụm.

**Biên** — mép xa bám điểm quay đầu thật, mép gần lấy mép nào tới giá trước:

```
wmin = ceil (WMin   × U / tick − 1e-6) × tick
wmax = floor(HlWMax × U / tick + 1e-6) × tick

Kháng cự:  hi = pmax
           lo = floor(min(pmin, vp_lo) / tick + 1e-6) × tick
           lo = max(lo, hi − wmax);  lo = min(lo, hi − wmin)      // đúng thứ tự này
Hỗ trợ:    lo = pmin
           hi = ceil(max(pmax, vp_hi) / tick − 1e-6) × tick
           hi = min(hi, lo + wmax);  hi = max(hi, lo + wmin)
```

Ví dụ của người dùng: HVN tuần 50–100, năm đỉnh 55–80, giá ở dưới ⇒ `hi = 80`, `lo = min(55, 50) = 50` ⇒ vẽ 50–80.
Phần HVN 80–100 nằm trên đỉnh cao nhất nên cắt bỏ.

Các ca biên, đều theo đúng công thức trên:
- **VP là đường** nằm trong lõi ⇒ vùng = lõi cụm. Đường nằm ngoài mép gần (trong `Tol`) ⇒ mép gần nới tới đường. Đường nằm ngoài mép xa ⇒ tính là hợp lưu nhưng không nới.
- **Nhiều thành phần chồng** ⇒ mép gần lấy thành phần vươn về phía giá xa nhất, rồi kẹp `wmax`.
- **HVN nằm hẳn phía ngoài mép xa** (chỉ chạm mép) ⇒ vùng = lõi cụm; đây là ca "giá bật ngay tại mép hộp HVN".
- **Cụm quá hẹp** ⇒ nới về phía giá cho đủ `wmin`; mép xa không đổi.
- **Giá vượt qua cụm** ⇒ phía đổi, công thức đổi theo: cùng cụm đó thành vùng vai ngược lại (kháng cự bị phá thành hỗ trợ). Không có luật "bị phá thì xoá" (xem §6).

`inside = lo ≤ now ≤ hi`; `dist` = 0 nếu inside, ngược lại là khoảng cách từ giá tới mép gần. `dist > HlRadius × U` ⇒ bỏ.

### Bước 5 — Chọn vùng vẽ

1. Sắp ứng viên theo: có dải HVN trước → nhiều thành phần hơn (`names.Count`) → nhiều lần va đập hơn (`n`) → `newest` lớn hơn → `lo` nhỏ hơn. Sắp **ổn định**.
2. Duyệt theo thứ tự đó, giữ vùng z nếu với mọi vùng k đã giữ: `max(z.lo, k.lo) − min(z.hi, k.hi) ≥ HlSep × U`.
3. Kết quả = mọi vùng `inside` + mỗi phía `HlMaxSide` vùng không inside gần giá nhất (theo `dist`, rồi `lo`). Trả theo `lo` tăng dần.

Tối đa 5 vùng (1 chứa giá + 2 + 2); trên NQ trung vị là 1.

### Bước 6 — Nhãn

`"{Kháng cự|Hỗ trợ} · {n} lần · {thành phần}"`

- Có cả `hvn_w` và `hvn_d` ⇒ gộp thành một cụm từ `HVN ngày + tuần` (đứng đầu), các tên còn lại theo thứ tự cố định.
- Tên: `HVN tuần`, `HVN ngày`, `POC tuần trước`, `VAH tuần trước`, `VAL tuần trước`, `VWAP tuần trước`, `POC hôm qua`, `VAH hôm qua`, `VAL hôm qua`, `VWAP hôm qua`.
- Nối bằng ` + `; quá `HlMaxNames` cụm từ thì cắt và thêm ` +n` (vd `… + VAL hôm qua +1`).

Ví dụ thật: `Kháng cự · 4 lần · HVN ngày + VAH hôm qua`, `Hỗ trợ · 4 lần · HVN ngày + tuần`.

## 5. Số đo

Xem §0.9 (số đo cũ theo nguồn 5 phiên đã gỡ).

## 6. Khi nào vùng hết hiệu lực

- Điểm quay đầu cũ hơn `LB = 5` phiên rơi khỏi cụm ⇒ cụm còn < 3 điểm thì mất.
- Sang phiên mới, thành phần VP đổi ⇒ cụm không còn chạm thành phần nào thì mất.
- Giá đi xa quá 4 U ⇒ tạm ẩn.
- Giá đóng vượt qua vùng ⇒ vùng đổi vai và đổi màu (đỏ ↔ xanh), biên tính lại theo phía mới.

## 7. Giao diện

Ảnh mô phỏng: xem §0.8.

Quy tắc vẽ:
1. **Màu**: `SupColor` cho hỗ trợ, `ResColor` cho kháng cự. Không vàng, không xám.
2. **Dải**: từ nến chứa điểm quay đầu cũ nhất của cụm (`oldest`) tới mép phải; điểm đó nằm ngoài màn hình thì từ mép trái. Nền alpha 40; **giá đang trong vùng ⇒ alpha 70**.
3. **Mép xa**: nét liền 1,5 px (alpha 230) — đây là đỉnh cao nhất / đáy thấp nhất thật.
4. **Mép gần**: 1 px (alpha 190); nét liền nếu trùng mép lõi cụm (`pmin` với kháng cự, `pmax` với hỗ trợ), **nét đứt nếu đã nới theo VP hoặc theo bề rộng tối thiểu**.
5. **Chấm điểm quay đầu**: tam giác 5 px cùng màu vùng tại từng điểm của cụm (▼ trên đỉnh, ▲ dưới đáy). Hoành độ = nến của chart trong `[t, t + 30′)` có High (đỉnh) / Low (đáy) bằng giá điểm đó; không thấy thì đặt ở `t`. Người dùng đếm được đúng "n lần".
6. **Nhãn**: sát mép phải, chữ đậm 8 pt màu vùng trên nền tối, xếp bằng `StrongZonePainter.LayoutLabels` để không đè nhau. Không ghi khoảng cách, không ghi giá (trục giá đã có).
7. Không vẽ gì khác của lớp này: không vẽ hộp HVN gốc, không vẽ đường POC/VAH/VAL thành phần.

## 8. Telegram

- **Báo chạm** (thay báo chạm vùng cụm vol; giữ ô `TeleTouchAlert`, giữ `SendOnce` + khoá file):
  - Điều kiện: vùng được vẽ chuyển từ không `inside` sang `inside` giữa hai lần tính liên tiếp (trạng thái trong bộ nhớ, theo khoá bên dưới).
    Lần tính đầu sau khi nạp indicator chỉ ghi trạng thái, không gửi.
  - Chỉ gửi khi dữ liệu là live: `UtcNow − TimeLeft(nến M30 cuối) ≤ 35 phút`.
  - Khoá chống trùng: `{symbol}|HL|{side}|{round(mép xa / tick)}|{Ticks của nến đầu phiên d}` ⇒ mỗi vùng, mỗi vai, mỗi phiên tối đa một tin.
  - **2026-12-30 — thay khoá trên** (người dùng chốt): vùng vừa báo thì im tới khi giá chạm một vùng khác (khi đó được báo lại) hoặc vùng đổi vai;
    phiên mới thì sổ trống; hộp HVN chờ theo cùng luật. Vai trong tin = phía giá đi vào. Sổ: `%LOCALAPPDATA%\TpoSuite\touchlog_<mã>.txt` (`HlAlertLog`).
  - Nội dung (mẫu cũ của người dùng): `NQZ26: giá chạm vùng kháng cự 27532–27560 – 4 lần + VAH hôm qua, canh sell`
    (hỗ trợ ⇒ `canh buy`; phần sau "lần + " là đúng chuỗi thành phần của nhãn).
- **Dòng tóm tắt** trong tin định kỳ: `Vùng hợp lưu: R 27532–27560 · S 27022–27049` (gần giá trước, tối đa 4). Bỏ dòng vùng cụm vol, vùng mạnh.

## 9. Settings và lớp cũ

Mặc định chỉ còn lớp mới. Số ô giảm, không thêm ô chỉnh số nào.

| Ô hiện có | Xử lý |
|---|---|
| 9 `ShowClusterZones` "Hiện vùng cụm vol…" | **Bỏ**. Thay bằng `ShowConfluence` = "Hiện vùng hợp lưu (kháng cự / hỗ trợ trùng volume profile)", mặc định **bật** (tên thuộc tính mới để giá trị cũ không dính sang) |
| 10 `ShowStrongZones` | **Bỏ** (lớp mới là bản kế nhiệm: cùng điểm quay đầu, khác luật hợp lưu và biên) |
| 11 `ShowHvnBox` | Giữ, mặc định tắt (để soi thành phần gốc khi cần) |
| 12–15 LVN, VAH/VAL hôm nay, VWAP, công tắc lớp phụ | Giữ nguyên |
| 22 `StrongGoldColor` | **Bỏ** (không còn vùng vàng) |
| 46 `TeleTouchAlert` | Giữ thuộc tính, đổi chữ: "Báo Telegram khi giá chạm vùng hợp lưu (1 tin mỗi vùng mỗi phiên)" |

Gỡ khỏi `SessionZones.cs`: `_hd15`, `Period15`, `CzHistoryDays`, `ClusterStructure`, `_czRows`, `_czSent`, phần ghép `rs.Cluster` vào painter.
Class `ClusterZones`, `StrongZones.Display/LabelOf/SummaryLine` và test của chúng có thể để lại (không còn được gọi) hoặc xoá kèm test — tuỳ Opus.
Sửa chú thích đầu file và `Description`; **không ghi "chưa kiểm định" trong nhãn, tin Telegram hay mô tả**.

## 10. Fixture và test

Xem §0.10.

## 11. Điểm cần chú ý khi port

1. So `levels` theo **tập** (tên, lo, hi), không theo thứ tự.
2. `vwap_*` không nằm trên tick; chỉ làm tròn ở bước 4 (floor cho mép dưới của kháng cự, ceil cho mép trên của hỗ trợ).
3. Giá NQ là bội của 0,25 và khối lượng là số nguyên nên mọi tổng đều chính xác; với tick 0,1 (vàng) nên so `1e-9` như test cũ.
4. Sắp xếp ở bước 5 phải ổn định (`OrderBy…ThenBy`), khoá cuối là `lo`.
5. `names.Count` đếm `hvn_w` và `hvn_d` là hai thành phần; chỉ **nhãn** mới gộp thành `HVN ngày + tuần`.
6. Phía được quyết theo **lõi** `[pmin, pmax]`, còn `inside` theo **vùng** `[lo, hi]`: giá nằm trong phần nới (ngoài lõi) vẫn là inside và giữ nguyên phía.
7. Vùng đổi biên khi đổi vai ⇒ khoá Telegram dùng mép xa + phía, không dùng `lo–hi`.
8. Bất biến theo khung chart đã có sẵn nhờ `CanonicalStart` + history M30 phụ; nên thêm một test như test [5] của vùng mạnh.
