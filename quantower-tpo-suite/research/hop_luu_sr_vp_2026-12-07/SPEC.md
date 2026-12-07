# SPEC — Lớp "Vùng hợp lưu": kháng cự / hỗ trợ từ nến × volume profile (SessionZones)

Fable viết 2026-12-07 để Opus port sang C#. Nguồn sự thật: `hl_ref.py`. Fixture: `fixture/`. Ảnh mô phỏng: `ui/`.
Chỉ đo trên NQZ26; mọi ngưỡng tính theo U nên mã khác vẫn chạy.

## 0. Ý tưởng một câu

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

## 5. Số đo trên NQZ26 (dữ liệu 14/09 → 03/12/2026; đo 2 302 thời điểm = mỗi nến M30 từ phiên thứ 8)

Chạy lại: `python prep.py` rồi `python do.py`.

| | |
|---|---|
| U trung vị | 80,5 điểm (322 tick) |
| Số vùng mỗi thời điểm | TB 1,17 · trung vị 1 · tối đa 5 · 39 % thời điểm không có vùng nào |
| Hỗ trợ / kháng cự | TB 0,58 / 0,59 |
| Bề rộng vùng | trung vị 103 tick = 25,75 điểm (0,29 U) · p25 81 · p75 124 · tối đa 275 tick |
| So với hộp HVN chạm cụm | vùng rộng bằng 0,69 hộp (trung vị); hẹp hơn hộp ở 87 % ca |
| So với hợp (union) cụm ∪ VP | 0,56 (trung vị) |
| Cụm S/R bị loại vì đứng một mình | 49 % |
| Thành phần VP bị loại vì không có S/R | 66 % (riêng hộp HVN: 57 %) |
| Thành phần mỗi vùng | TB 1,7 · 50 % vùng có 1 · 14 % có ≥ 3 · 66 % vùng có hộp HVN |
| Ổn định | 88 % vùng giữ nguyên biên sang nến M30 kế tiếp |

Phản ứng giá khi chạm vùng lần đầu sau thời điểm đo (chấm trên M1, "đảo trong vùng" = bật ngược ≥ 1 U mà cực trị không vượt mép xa quá 0,1 U),
so với chính vùng đó dời ±1,5–4 U. Khoảng [5–95 %] bootstrap theo phiên. Chỉ đo phản ứng giá, không giả lập lệnh.

| Phương án | n | Đảo trong vùng | Đối chứng | Δ |
|---|---|---|---|---|
| **Chốt** (vùng được vẽ) | 208 | 40,4 % | 33,5 % | **+6,8 [+1,9, +12,6]** |
| Biên chỉ là dải cụm S/R (không nới theo VP) | 213 | 33,8 % | 29,4 % | +4,4 [−0,8, +10,7] |
| Cụm S/R đứng một mình (bị loại) | 171 | 28,1 % | 25,5 % | +2,6 [−3,9, +9,6] |
| Vùng đổi vai / lẫn đỉnh đáy | 128 | 45,3 % | 29,2 % | +16,1 [+7,8, +25,2] |
| Vùng giữ vai cũ (đỉnh làm kháng cự…) | 83 | 34,9 % | 38,5 % | −3,5 [−14,8, +6,2] |
| NMin = 2 / 4 / 5 | 331 / 111 / 51 | | | +3,4 / +12,8 / +14,3 |
| WC = 0,20 / 0,45 U | 134 / 248 | | | +8,0 / +4,5 |
| LB = 3 / 8 / 10 phiên | 139 / 257 / 268 | | | +4,9 / +6,8 / +6,6 |
| HlWMax = 0,3 / 0,6 / 1,0 U | | | | +3,2 / +8,4 / +7,7 |
| HlSep = 0,15 / 0,50 U | 220 / 189 | | | +6,6 / +5,1 |

Lý do chốt:
- **Có VP hơn không có VP** (+6,8 so với +2,6) và **nới mép gần theo VP hơn chỉ lấy dải cụm** (+6,8 so với +4,4) — đúng hướng yêu cầu.
- **Không bỏ vùng đã bị phá**: bản thử "bỏ vùng có nến đóng vượt mép xa sau điểm quay đầu mới nhất" (đo ở vòng đầu, HlWMax 0,60) cho Δ +6,8 với n = 83,
  không hơn bản không bỏ (+7,3, n = 215) mà mất 53 % số vùng (59 % thời điểm trống). Vùng đổi vai còn phản ứng tốt hơn vùng giữ vai.
- **NMin = 3**: NMin = 4 cho Δ cao hơn nhưng 59 % thời điểm không có vùng (TB 0,65 vùng). Nhãn đã ghi số lần nên người dùng tự thấy vùng 5–6 lần.
- **HlWMax = 0,45 U**: bằng bề rộng đích của một hộp HVN, nên vùng hẹp hơn hộp ở 87 % ca (0,60 U chỉ 73 %); Δ gần như nhau.
- **HlSep = 0,30 U**: bỏ được cặp vùng xếp sát nhau trông như một dải kép.
- Mẫu nhỏ (khoảng 50 phiên, một hợp đồng); các khoảng tin cậy rộng, chênh giữa các biến thể phần lớn nằm trong nhiễu.

## 6. Khi nào vùng hết hiệu lực

- Điểm quay đầu cũ hơn `LB = 5` phiên rơi khỏi cụm ⇒ cụm còn < 3 điểm thì mất.
- Sang phiên mới, thành phần VP đổi ⇒ cụm không còn chạm thành phần nào thì mất.
- Giá đi xa quá 4 U ⇒ tạm ẩn.
- Giá đóng vượt qua vùng ⇒ vùng đổi vai và đổi màu (đỏ ↔ xanh), biên tính lại theo phía mới.

## 7. Giao diện

Ảnh mô phỏng (nến M15, giờ VN):
[13:30 24/11 — giá trong kháng cự](ui/nq_2026-11-24_1330_gia_trong_khang_cu.png) ·
[23:30 27/11 — hai hỗ trợ, một kháng cự](ui/nq_2026-11-27_2330_hai_ho_tro_mot_khang_cu.png) ·
[15:30 01/12 — hai hỗ trợ](ui/nq_2026-12-01_1530_hai_ho_tro.png) ·
[16:00 03/12 — hỗ trợ và kháng cự](ui/nq_2026-12-03_1600_ho_tro_va_khang_cu.png) ·
[02:00 02/12 — không có vùng](ui/nq_2026-12-02_0200_khong_co_vung.png).
Bản `_thanh_phan.png` vẽ thêm khung cam nét đứt của thành phần VP gốc để so; **indicator không vẽ khung đó**.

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

`fixture/hl_m30_bars.csv` + `fixture/hl_m30_levels.csv.gz` — cùng định dạng fixture vùng mạnh (`LoadFixture` đọc được với tiền tố `hl_`, tick 0,25).
1 461 nến M30 NQZ26 (20/10 → 03/12/2026), 619 338 mức. `fixture/hl_expected.json`: 24 ca.

Mỗi ca: `last` = chỉ số nến đang chạy trong file, `start` = `CanonicalStart(t[0..last], 35)`, `j = last − 1`, `now`, `u`,
`levels` (bước 1), `clusters` (bước 2–3, chỉ cụm có VP), `zones` (bước 4–6, kèm `label`, `pts`). Mọi chỉ số nến là chỉ số trong file.
Dựng `SzSeries` trên `[start..last]` với `SpliceJump = 0`.

Ca có trong fixture: giá trong vùng kháng cự; giá trong phần nới của vùng hỗ trợ (ngoài lõi); `now` nằm trong lõi cụm (dùng `SideOf`); 3 kháng cự bị cắt còn 2;
ba cụm cùng đổi vai khi `now` ở phía trên; không có vùng (2 ca); VP dạng đường (VAL, VAH, VAH tuần); bề rộng tối thiểu; kẹp bề rộng tối đa;
3–4 thành phần chồng; `HVN ngày + tuần`; POC + VWAP hôm qua; hai vùng sát nhau chỉ giữ một (`HlSep`).

Chưa có trong fixture, cần test dựng tay: nhãn `+n` (≥ 4 cụm từ), ví dụ 50–100 × 55–80 ⇒ 50–80 và bản đối xứng, U = NaN, `SideOf` trả 0.

**Đã kiểm chéo với C# hiện có**: `U`, `j`, toàn bộ mức (HVN ngày/tuần, VAH/VAL/VWAP từ `DayLevels`; POC từ `ProfileStats`) và hình học mọi cụm
(`pmin, pmax, n, nhigh, newest, oldest`) của Python khớp `StrongZones.Compute` ở cả 24 ca (lệch 0). Phần còn phải port là bước 3–6.

## 11. Điểm cần chú ý khi port

1. So `levels` theo **tập** (tên, lo, hi), không theo thứ tự.
2. `vwap_*` không nằm trên tick; chỉ làm tròn ở bước 4 (floor cho mép dưới của kháng cự, ceil cho mép trên của hỗ trợ).
3. Giá NQ là bội của 0,25 và khối lượng là số nguyên nên mọi tổng đều chính xác; với tick 0,1 (vàng) nên so `1e-9` như test cũ.
4. Sắp xếp ở bước 5 phải ổn định (`OrderBy…ThenBy`), khoá cuối là `lo`.
5. `names.Count` đếm `hvn_w` và `hvn_d` là hai thành phần; chỉ **nhãn** mới gộp thành `HVN ngày + tuần`.
6. Phía được quyết theo **lõi** `[pmin, pmax]`, còn `inside` theo **vùng** `[lo, hi]`: giá nằm trong phần nới (ngoài lõi) vẫn là inside và giữ nguyên phía.
7. Vùng đổi biên khi đổi vai ⇒ khoá Telegram dùng mép xa + phía, không dùng `lo–hi`.
8. Bất biến theo khung chart đã có sẵn nhờ `CanonicalStart` + history M30 phụ; nên thêm một test như test [5] của vùng mạnh.
