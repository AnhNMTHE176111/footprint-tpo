# corven-ea — SPEC vòng 1 (Fable viết, Opus cài đặt)

Nguồn luật: tài liệu "Đọc dòng lệnh cho người mới" (Footprint by Crow, bản 12/2026) — gọi tắt **PDF**.
Mục tiêu người học đặt: bot scalping, tỉ lệ thắng 60–80 % ở R:R 1:2. Việc của bộ máy này là **đo trung thực**
từng mảnh bias / zone / setup của PDF trên dữ liệu thật, để Fable chọn, mổ lệnh thua và sửa.

## 0. Quy ước chung (bắt buộc)

- Dữ liệu: `engine/data.py` (đã có, **không sửa chữ ký**): `load(sym)`, `tfbars`, `last_closed`, `atr_ema`,
  `session_cvd`, `U_of`, `split_mask`, `out_dir`, `COST`, `SL_BUF`, `RTH_OPEN_NY`. Mã: `GC`, `NQ`.
- Mọi mảng theo nến M1 `i`. Giá trị tại `i` chỉ được dùng dữ liệu của các nến M1 ≤ `i`.
  Nến khung lớn `k` chỉ được dùng từ nến M1 `avail[k]` trở đi (xem `tfbars`).
- Lệnh: tín hiệu biết lúc **đóng** nến M1 `i_sig` ⇒ vào ở **giá mở** nến `i_sig + 1`.
- Chia dữ liệu `SPLITS`: Opus chỉ chạy thử / in số trên **DEV**. Không in, không lưu số chấm của VALID và LOCK.
- Ngưỡng nào PDF không cho số thì ghi chú `(Fable chọn)` — là lựa chọn của agent, không phải của PDF.
- Code Python 3.10 + numpy + pandas + numba. Hàm lõi viết numba, có bản Python thuần nhỏ để test đối chiếu.
- Kết quả lớn lưu ở `data.out_dir(sym)` (ngoài repo). Trong repo chỉ có code, test, và file `.md` kết quả.
- Mỗi agent: viết test (pytest) trong `engine/tests/`, chạy xanh, rồi chạy thật trên GC và NQ, báo thời gian chạy.

## A. Bối cảnh — `structure.py`, `vprofile.py`, `ctx.py` (agent A)

> Tên file khác bản nháp đầu (`struct.py`, `profile.py`) vì hai tên đó che module chuẩn của Python. Trong mục này
> `struct.structure` / `struct.build` nghĩa là `structure.structure` / `structure.build`.

### A1. Cấu trúc giá (PDF chương 8, bảng "Cách tool tính")

`struct.structure(o, h, l, c, size)` trên một chuỗi nến bất kỳ (numba), xử lý lần lượt từng nến `j`:

1. **Đỉnh / đáy** (xác nhận sau `size` nến bên phải): với `j ≥ size`, `p = j − size`.
   `newHigh = h[p] > max(h[p+1..j])`, `newLow = l[p] < min(l[p+1..j])`.
   Biến `leg`: `newHigh` ⇒ `leg = 0`; ngược lại nếu `newLow` ⇒ `leg = 1`; không thì giữ.
   `leg` đổi sang 0 ⇒ ghi **đỉnh** tại `p` (mức `h[p]`, `crossed = False`); đổi sang 1 ⇒ ghi **đáy** tại `p`.
2. **Phá cấu trúc** (xét sau bước 1, bằng **giá đóng cửa**): `c[j] >` mức đỉnh hiện hành chưa `crossed` ⇒ phá lên:
   loại = `CHoCH` nếu `trend == −1`, ngược lại `BOS`; `trend = +1`; `crossed = True`. Đối xứng cho phá xuống.
3. **Order Block / Base** tạo ngay lúc phá (PDF 8.2: "nến ngược màu cuối cùng trước cú chạy phá cấu trúc"):
   phá lên tại `j`, đỉnh bị phá ở nến `ph` ⇒ `m` = nến có `l` nhỏ nhất trong `[ph, j]` (trùng thì lấy nến sau cùng);
   `q` = nến giảm (`c < o`) sau cùng trong `[max(ph, m − 5), m]`, không có thì `q = m` `(Fable chọn: lùi tối đa 5 nến)`.
   Vùng `lo = min(l[q..m])`, `hi = h[q]`; `side = +1` (vùng cầu). Phá xuống: đối xứng, `side = −1` (vùng cung).
4. **Hết hiệu lực**: vùng cầu chết khi có nến **đóng cửa** `< lo`; vùng cung khi đóng cửa `> hi`.

`struct.build(D, minutes, size)` → dict:
- theo nến khung lớn: `trend`, `sw_hi`, `sw_lo` (mức đỉnh/đáy hiện hành), `sw_hi_bar`, `sw_lo_bar`;
- bảng `breaks`: `j`, `i_avail` (= `avail[j]`), `dir` (±1), `kind` (1 BOS, 2 CHoCH), `level`, `origin` (giá cực trị
  nơi cú chạy bắt đầu = `l[m]` hoặc `h[m]`), `ob_id`;
- bảng `obs`: `id`, `side`, `lo`, `hi`, `j_create`, `i_avail`, `kind`, `i_dead` (M1 đầu tiên biết vùng chết, n nếu chưa).

### A2. Mảng bối cảnh theo M1 — `ctx.build(D)` → lưu `ctx.npz`, `ctx.load(sym)`

Cho mỗi cặp (khung, size) ∈ {(5,5), (15,5), (15,20), (60,5), (60,20), (240,5)}, tiền tố `s{khung}_{size}_`:
- `trend` (−1/0/+1), `brk_kind` (±1 BOS, ±2 CHoCH của lần phá gần nhất), `brk_age` (phút từ lần phá gần nhất),
  `sw_hi`, `sw_lo`, `sw_pos = (c − sw_lo) / (sw_hi − sw_lo)`.
- Vùng cầu gần nhất `obD_*` = trong các vùng cầu còn sống tại `i` (chỉ giữ 5 vùng mới nhất mỗi phía) có `lo < c[i]`,
  lấy vùng có `hi` lớn nhất: `obD_lo`, `obD_hi`, `obD_age` (phút từ `i_avail`), `obD_kind`,
  `obD_in` (nến M1 `i` có `l ≤ hi` và `h ≥ lo`), `obD_dist = (c − hi) / U`,
  `obD_touch` = số thứ tự lần chạm (một lần chạm = một chuỗi nến M1 liên tiếp có `l ≤ hi`, tính từ `i_avail`;
  0 nếu chưa chạm; đang ở trong lần chạm thứ k thì = k).
- Vùng cung gần nhất `obS_*`: đối xứng (`hi > c[i]`, lấy `lo` nhỏ nhất; chạm = `h ≥ lo`).

Phiên và VWAP:
- `atr60`, `U`, `mod_ny` (phút trong ngày giờ New York, có giờ mùa hè), `dow`, `since_open` (số nến M1 từ đầu phiên CME).
- VWAP phiên: `vwap`, `vw_sig` (độ lệch chuẩn có trọng số khối lượng của giá điển hình (h+l+c)/3 M1), `vw_z`,
  `vw_slope30 = (vwap[i] − vwap[i−30]) / atr60` (NaN nếu khác phiên). VWAP tuần: `wvwap`, `wvw_z` (neo theo `D.week`).
- `sess_o`, `sess_hi`, `sess_lo` (tính tới `i`); phiên trước: `p_hi`, `p_lo`, `p_c`.
- Phiên chính (mở lúc `RTH_OPEN_NY[sym]` giờ New York): `rth_min` (phút từ lúc mở phiên chính hôm nay; NaN trước giờ mở),
  `on_hi`, `on_lo` (đỉnh/đáy từ đầu phiên CME tới trước giờ mở phiên chính; NaN trước giờ mở),
  `ib_hi`, `ib_lo` (60 phút đầu phiên chính; NaN tới khi đủ 60 phút), `rth_o`.

Volume profile (từ `lv_*`, gom hàng `D.row_ticks` tick; vùng giá trị 70 %: từ POC mở dần, mỗi bước thêm hàng kề
lớn hơn giữa trên và dưới, bằng nhau thì thêm cả hai):
- phiên trước: `pv_poc`, `pv_vah`, `pv_val`; phiên trước nữa: `pv2_poc`, `pv2_vah`, `pv2_val`;
  `va_shift = (giữa VA phiên trước − giữa VA phiên trước nữa) / U`, `va_ovl` = phần chồng / bề rộng VA hẹp hơn;
- tuần trước: `wk_poc`, `wk_vah`, `wk_val`;
- đang hình thành: `d_poc`, `d_vah`, `d_val`, cập nhật mỗi 5 nến M1 (giá trị tại `i` chỉ dùng nến ≤ lần cập nhật gần nhất ≤ `i`).

### A3. Test của agent A

1. Không nhìn trước: `ctx.build` trên dữ liệu cắt tại 3 điểm ngẫu nhiên `m` phải cho đúng các mảng của bản đầy đủ trên `[0, m)`.
2. `structure` trên chuỗi dựng tay: đỉnh/đáy, BOS và CHoCH, vùng tạo đúng nến, vùng chết đúng nến; bản numba = bản Python thuần.
3. Vùng giá trị trên profile dựng tay; `obD_touch` trên chuỗi dựng tay.

## B. Footprint, tín hiệu kích hoạt, chấm lệnh — `fp.py`, `trig.py`, `bt.py` (agent B)

### B1. Hàng footprint
`fp.build(D, minutes, row_ticks)`: gộp mức giá của các nến M1 trong mỗi nến khung `minutes` thành hàng
`row = floor(tick / row_ticks)`; trả CSR (`ptr`, `row`, `bid`, `ask`) + `tfbars`.
`row_ticks` mặc định `(Fable chọn theo bảng 3.4 của PDF)`: GC M1 2, M5 5, M15 10; NQ M1 8, M5 16, M15 32.

### B2. Số đo mỗi nến (numba) — `fp.features(...)` → dict mảng theo nến khung đó
`nrows`, `vol`, `delta`, `poc_row`, `poc_pos` (0 đáy … 1 đỉnh), `poc_bid`, `poc_ask`,
`top_bid`, `top_ask`, `bot_bid`, `bot_ask`,
mất cân bằng chéo (PDF 3.3): buy tại hàng r nếu `ask[r] ≥ 3 × bid[r−1]` và `ask[r] ≥ 5` (hàng r−1 không có ⇒ bid = 0);
sell tại r nếu `bid[r] ≥ 3 × ask[r+1]` và `bid[r] ≥ 5`: `nB`, `nS`, chuỗi liên tiếp dài nhất `stkB`, `stkS` và
giá mép dưới / mép trên của chuỗi đó (`stkB_lo`, `stkB_hi`, `stkS_lo`, `stkS_hi`),
`bidBot2` (bid của 2 hàng thấp nhất), `askTop2`, `mean_bid_row`, `mean_ask_row`, `askTop3mean`, `bidBot3mean`.

### B3. Tín hiệu kích hoạt — `trig.py`. Mỗi loại trả DataFrame cột chung:
`kind`, `tf`, `side` (+1 buy / −1 sell), `i_sig`, `ext` (giá cực trị để đặt stop), cộng cột riêng.
Stop = `ext − side × SL_BUF[sym]`. Tất cả tính trên nến khung `tf`, cùng phiên; `i_sig = avail[nến xác nhận]`.

**DIV7 — phân kỳ CVD + nến xác nhận (PDF 4.5 và Setup 7).** `tf ∈ {1, 3, 5, 15}`.
- CVD = `session_cvd` lấy tại lúc đóng nến khung `tf`.
- Đỉnh `p`: `h[p] >` mọi `h` của 10 nến trước (cùng phiên, đủ 10 nến) và 2 nến sau không vượt (`h[p+1] ≤ h[p]`, `h[p+2] ≤ h[p]`). Đáy đối xứng.
- Bear Div tại đỉnh `p2`: `p1` = đỉnh liền trước (cùng phiên), `3 ≤ p2 − p1 ≤ 60`, `h[p2] > h[p1]`, `cvd[p2] < cvd[p1]`.
  Bull Div đối xứng (đáy thấp hơn, CVD cao hơn).
- Mốc thân: Bear — nếu nến `p2` tăng thì `body = o[p2]`; nếu không, lấy `o` của nến tăng gần nhất trong `[p2−3, p2]`,
  không có thì `min(o, c)[p2]` `(Fable chọn)`. Bull đối xứng.
- Nến xác nhận `k` = nến đầu tiên trong `[p2+2, p2+6]` có `c[k] < body` (Bear), với điều kiện không nến nào trong
  `(p2, k]` có `h > h[p2]` `(cửa sổ 4 nến sau khi chữ Div hiện: Fable chọn)`. Không có ⇒ `i_sig = −1` (vẫn ghi dòng).
- Cột riêng: `p1_i`, `p2_i` (M1 cuối của nến p1, p2), `i_div` (= `avail[p2+2]`), `h1`, `cvd1`, `cvd2`, `body`.

**ABS — hấp thụ rồi test lại (PDF 3.6, Setup 2).** `tf ∈ {1, 5}`. Phía buy (hấp thụ ở đáy), sell đối xứng. Số `(Fable chọn)`.
- Nến A: `nrows ≥ 4`, `vol ≥` trung vị vol 20 nến trước, `delta < 0`, `bidBot2 / 2 ≥ 2 × mean_bid_row`.
- Nến B ∈ `[A+1, A+3]`: `l[A] − 1 hàng ≤ l[B] ≤ l[A] + 2 hàng`; tổng bid của B ở các hàng `≤ hàng đáy của A + 2` phải `≤ 0,35 × bidBot2(A)`.
- Xác nhận `k` ∈ `[B, B+3]` đầu tiên có `c[k] > h[A]`; huỷ nếu có nến trong `(A, k]` thủng `l[A] − 1 hàng`.
- `ext = min(l[A..k])`. Cột riêng: `A_i`, `B_i`, `abs_ratio = bidBot2 / (2 × mean_bid_row)`, `retest_ratio`.

**EXH — kiệt sức (PDF 3.7, Setup 3).** `tf ∈ {1, 5}`. Phía sell (kiệt sức ở đỉnh), buy đối xứng. Số `(Fable chọn)`.
- Nến E: `h[E]` là đỉnh cao nhất 20 nến (cùng phiên), `nrows ≥ 5`, `askTop3mean ≤ 0,35 × mean_ask_row`, `top_bid ≤ 1`.
- `h[E+1] ≤ h[E]`. Xác nhận `k` ∈ `[E+1, E+4]` đầu tiên có `c[k] < l[E]`, không nến nào trong `(E, k]` vượt `h[E]`.
- `ext = h[E]`. Cột riêng: `E_i`, `thin = askTop3mean / mean_ask_row`.

**TRAP — phá vỡ thất bại (PDF 3.8, Setup 6).** `tf ∈ {5, 15}`. Phía sell (phá đỉnh thất bại), buy đối xứng.
- Mốc `R` ∈ {đỉnh pivot gần nhất (pivot 10 trái / 2 phải như DIV7, cùng phiên, chưa bị vượt), đỉnh phiên trước}; cột `ref_kind`.
- Nến phá `X`: nến đầu tiên có `h[X] > R`. Xác nhận `k` ∈ `[X, X+3]` đầu tiên có `c[k] < R`.
- `ext = max(h[X..k])`. Cột riêng: `X_i`, `R`, `x_delta_ratio = delta[X] / vol[X]`, `over = (ext − R)`.

**POCL — ô POC lệch hẳn một bên (PDF 12.4).** `tf ∈ {1, 5}`.
- `dom = max(poc_bid, poc_ask)`, `oth = min(...)`; `dom ≥ 6 × oth`; `vol ≥ 1,5 × vol` nến trước;
  `dom ≥ 3 ×` trung vị `dom` của 100 nến trước `(Fable chọn, thay cho "50 hợp đồng" chỉ đúng với NQ M5)`.
- `side = +1` nếu Ask áp đảo. `ext = l` nến (buy) / `h` nến (sell). Cột riêng: `bar_hi`, `bar_lo`, `dom`, `oth`, `poc_pos`.

**STKR — test lại chuỗi mất cân bằng (PDF 3.3).** `tf ∈ {1, 5}`.
- Vùng buy: nến có `stkB ≥ 3` ⇒ vùng `[stkB_lo, stkB_hi]`, biết từ `avail`. Giá phải rời vùng: có nến M1 với `l > stkB_hi + 2 hàng`.
- Tín hiệu = nến M1 đầu tiên sau đó có `l ≤ stkB_hi` (lần test đầu), trong vòng 20 nến khung `tf` kể từ lúc tạo
  `(Fable chọn; CORVEN: "dùng gần thôi")`, và trước đó chưa có nến khung `tf` nào đóng cửa `< stkB_lo`.
- `i_sig` = nến M1 chạm; `ext = stkB_lo`. Sell đối xứng. Cột riêng: `zone_lo`, `zone_hi`, `n_rows`, `age_bars`.

### B4. Chấm lệnh — `bt.py`
`bt.run(D, i_sig, side, sl_price, rr=2.0, max_bars=600, cost=None, flat_eos=True)` (numba lõi) → mảng:
`R` (đã trừ `cost / khoảng stop`), `exit` (1 TP, 2 SL, 3 hết giờ, 4 hết phiên, 5 khe hở), `held`, `mfe`, `mae` (đơn vị R),
`entry`, `i_exit`. Luật:
- Vào ở `o[i_sig+1]`; bỏ (NaN) nếu nến kế cách > 5 phút hoặc khác phiên, hoặc khoảng stop ≤ 0.
- Một nến chạm cả stop lẫn đích ⇒ tính **stop**. Nến mở vượt stop ⇒ thoát ở giá mở (lỗ hơn 1R). Nến mở vượt đích ⇒ chốt ở giá mở.
- `flat_eos`: thoát ở giá đóng nến M1 cuối phiên. `max_bars`: thoát ở giá đóng.
`bt.controls(D, ev, k=20, seed)`: mỗi lệnh sinh `k` lệnh đối chứng cùng phiên, cùng phía, giờ lệch ≤ 60 phút,
cùng khoảng stop ⇒ `R` đối chứng. `bt.stats(R, sess)`: n, tỉ lệ chạm đích, R trung bình, tổng R, khoảng 5–95 % lấy mẫu lại theo phiên,
bảng theo nửa năm. `bt.dedup(i_sig, i_exit)`: bỏ tín hiệu ra khi lệnh trước của cùng bộ chưa đóng.

### B5. Test của agent B
1. `bt.run` trên nến dựng tay: chạm đích, chạm stop, cùng nến cả hai, khe hở, hết phiên, hết giờ, chi phí; numba = Python thuần.
2. Mỗi loại tín hiệu: ít nhất một ca dựng tay ra đúng `i_sig`, `ext`; cắt dữ liệu tại `m` ⇒ các tín hiệu có `i_sig < m − 10` không đổi.
3. `fp.features` trên nến dựng tay (mất cân bằng chéo, chuỗi, POC).

## C. Việc của Fable sau khi có bộ máy
Ghép tín hiệu × bối cảnh, đo từng Setup 1–7 của PDF ở R:R 1:2 so với đối chứng, dựng trần bằng mô hình cây
(kiểm tra tiến dần theo thời gian), mổ lệnh thua, viết luật sửa. VALID nhìn có hạn; LOCK nhìn một lần.
