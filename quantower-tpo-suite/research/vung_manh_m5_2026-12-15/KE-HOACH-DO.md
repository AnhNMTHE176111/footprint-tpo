# Kế hoạch đo — chắt lọc vùng mạnh cho SessionZones khi trade M5 (Fable, 2026-12-15)

Fable thiết kế phép đo và đọc kết quả. Opus viết code, chạy, kiểm. File này là hợp đồng giữa các script.

## 0. Câu hỏi

Người dùng đã chuyển từ M1 lên M5 và cần **ít vùng hơn, rõ hơn, mạnh thật**: vẫn là kháng cự / hỗ trợ từ nến × volume profile,
vùng được phép rộng hơn bản hiện tại (tối đa 0,30 U). Cách đo người dùng yêu cầu: **đứng ở một mốc trong quá khứ, vẽ vùng chỉ bằng
dữ liệu trước mốc đó, rồi xem giá phản ứng thế nào khi quay lại.**

Hai lần đo trước (`../vung_manh_2026-11-25/`) cho thấy cụm điểm quay đầu M30 (≥ 3 lần) × VP **không hơn vùng dời ngẫu nhiên** trên GC 2,3 năm.
Vì vậy lần này không chỉnh thông số của cùng một định nghĩa nữa mà **mở rộng loại mốc + đặc điểm của mốc**, đo tất cả bằng một bộ máy chung,
rồi mới chọn.

## 1. Dữ liệu

`fp_NQ_XCME_Time_20260618-20261215_180d` (M1, UTC). Bộ đệm do `prep.py` dựng, nạp bằng `lib.load()`.

- Mã liên tục, nối NQU26 → NQZ26 lúc 2026-09-14 22:00 UTC: giá trước mốc được **cộng bù** `ROLL_OFFSET` (≈ +295).
- Cắt từ 2026-12-12 (đã sang NQH27).
- **Lỗ dữ liệu 03/07 → 05/08** ⇒ 2 đoạn: A (18/06 → 03/07, 12 phiên) và B (05/08 → 11/12, ~93 phiên). Không mốc nào vắt qua hai đoạn.
- U của phiên = TB (High − Low) nến M30 của 5 phiên đã đóng liền trước (như indicator). Mọi ngưỡng tính theo U.
- **TRAIN** = lần chạm có ngày phiên ≤ 2026-10-16. **TEST** = từ 2026-10-19. Chỉ nhìn TEST một lần, sau khi đã chốt danh sách ngắn trên TRAIN.

## 2. Bảng mốc (`levels_*.pkl`, pandas DataFrame, mỗi dòng một mốc)

| Cột | Nghĩa |
|---|---|
| `fam` | `S` điểm quay đầu · `R` mốc giá tham chiếu · `V` volume profile · `C` vùng của thuật toán hiện tại |
| `kind` | xem §3 |
| `per` | kỳ nguồn (`d`, `r`, `on`, `w`, `w0`, `c5`, `c10`); rỗng nếu không có |
| `ref` | giá của mốc (bội 0,25) |
| `lo`, `hi` | dải tự nhiên của mốc (`lo = hi = ref` nếu là đường) |
| `i_known` | chỉ số nến M1 **đầu tiên được phép dùng mốc** (mọi dữ liệu tạo ra mốc phải nằm ở nến < `i_known`) |
| `i_exp` | nến M1 cuối còn xét chạm (bao gồm) |
| `src_a`, `src_b` | khoảng nến M1 nguồn (để tra cứu) |
| `f_*` | đặc điểm của mốc, biết được tại `i_known` |

Mốc không vắt qua đoạn dữ liệu. Phiên có `s_U` NaN không sinh mốc và không xét chạm.

## 3. Các họ mốc

### S — điểm quay đầu (zigzag M1, ngưỡng đảo 1,0 U)
Đỉnh được xác nhận khi giá rơi ≥ 1 U từ đỉnh (đáy: ngược lại). `kind` = `piv_hi` / `piv_lo`, `ref` = giá đỉnh / đáy.
`i_known` = nến sau nến xác nhận. Hết hạn sau 20 phiên. Dải tự nhiên: 0,25 U từ đỉnh / đáy vào trong.

Đặc điểm (để phân lớp "điểm quay đầu mạnh"):
- `f_leg_in_u` độ dài nhịp đi vào · `f_left_h` số giờ giao dịch trước đó không có giá nào vượt mốc (trần 20 phiên) · `f_spd_out_min` số phút để bật đủ 1 U
- `f_rth_form`, `f_hour_ny`
- Từ khối lượng theo giá trong cửa sổ [nến đỉnh − 60 phút, nến xác nhận]:
  `f_tip_ratio` mật độ khối lượng ở 0,10 U sát đỉnh so với 0,30 U kế trong (thấp = đuôi mỏng, bị từ chối nhanh; cao = khối lượng dồn ở đỉnh) ·
  `f_zone_vol` khối lượng trong 0,30 U sát đỉnh so với một phiên điển hình ·
  `f_tip_absorb` tỉ lệ delta của phe đẩy vào đỉnh trong 0,15 U sát đỉnh (dương = phe chủ động bị hấp thụ) ·
  `f_turn_delta`, `f_vol_peak_z`
- `f_n_same`, `f_n_opp` số điểm quay đầu cũ cùng loại / khác loại trong ± 0,15 U (20 phiên)

### R — mốc giá tham chiếu (đều là đường)
`pdh`, `pdl` (đỉnh / đáy phiên đã đóng, hạn 5 phiên) · `rth_hi`, `rth_lo` (đỉnh / đáy giờ chính 09:30–16:00 New York, hạn 5 phiên) ·
`onh`, `onl` (đỉnh / đáy qua đêm, biết lúc 09:30, hạn hết phiên) · `wkh`, `wkl` (tuần đã đóng, hạn 10 phiên) ·
`rth_open`, `settle`, `ib_hi`, `ib_lo`, `wk_open`.

### V — volume profile của kỳ đã đóng
Kỳ: `d` phiên đã đóng (hạn 5 phiên) · `r` giờ chính của phiên (hạn 5 phiên) · `on` qua đêm (biết lúc 09:30, hạn hết phiên) ·
`w` tuần đã đóng (hạn 15 phiên) · `w0` tuần này tới hết hôm qua (hạn 1 phiên) · `c5`, `c10` gộp 5 / 10 phiên gần nhất (hạn 1 phiên).
`kind`: `poc`, `vah`, `val`, `vwap` (hàng 8 tick, vùng giá trị 70 %), `hvn` (đỉnh khối lượng nổi bật), `lvn` (đáy khối lượng nằm giữa hai đỉnh).
Đặc điểm: `f_prom`, `f_h_rel`, `f_mass`, `f_depth`, `f_sep_u`, `f_width_u`, `f_range_u`, `f_poc_pos`, `f_va_frac`, `f_pvol`, `f_dist_close_u`.

### C — thuật toán hiện tại (mốc so sánh)
Chạy `hl_ref.py` tại mỗi nến M30: vùng hợp lưu (`hl`) và hộp HVN chờ (`hvnbox`) đúng như indicator đang vẽ. `lo`, `hi` = biên được vẽ.

## 4. Bộ máy chấm (`engine.py`, dùng chung cho mọi họ)

Hằng số: `ARM = 1,0` · `B = 0,10` · `HZ = 720` nến M1 · nửa rộng `h ∈ {0,15; 0,25; 0,50}` (× U) + chế độ `nat` cho mốc dạng dải.

**Vùng** của một mốc ở nến i: `[ref − h·U_i, ref + h·U_i]` (`nat`: `[lo, hi]`, nới / cắt đối xứng về bề rộng 0,20–0,80 U). `U_i` = U của phiên chứa nến i.

**Chạm**: máy trạng thái chạy từ `i_known` tới `i_exp`.
1. *Lên đạn*: một nến nằm trọn ngoài vùng, cách mép vùng ≥ `ARM × U`. Giá ở trên ⇒ vùng là hỗ trợ (`side = +1`), ở dưới ⇒ kháng cự (`side = −1`).
2. *Chạm*: nến đầu tiên có Low ≤ mép trên (hỗ trợ) / High ≥ mép dưới (kháng cự). Ghi một sự kiện, tháo đạn; muốn có lần chạm sau phải lên đạn lại.
3. Nến nhảy khoảng trống qua hẳn vùng ⇒ sự kiện `gapthru = 1`, tính là thủng.

**Kết quả** của một lần chạm (đánh ngược: hỗ trợ thì mua). `E` = mép gần, `F` = mép xa, `W = |E − F|`, `u` = U lúc chạm:
- *Thủng*: giá đi quá `F` thêm `B × u`. Trong một nến luôn xét thủng trước. Nến chạm chỉ tính chiều bất lợi.
- `bnc_T` (T = 0,5; 1; 1,5; 2; 3): giá bật `T × u` tính từ `E` **trước khi** thủng (1 / 0; NaN nếu hết `HZ` chưa ngã ngũ).
- `r1, r2, r3`: lệnh chờ ở `E`, dừng lỗ ở `F − B·u`, mục tiêu k lần rủi ro (+k / −1 / NaN).
- `mfe_u`, `depth_u` (lún sâu nhất tính từ `E` trước khi bật đủ 1 U).
- `turn_ref_u`: giá quay đầu (bật ≥ 1 U từ đáy chạy) ở đâu so với `ref` — dương = quay đầu trước khi tới mốc, âm = đã xuyên qua mốc.
- **Vào lệnh có xác nhận nến M5** (`cf`, `c_r1..3`, `c_risk_u`, `c_wait`): trong 12 nến M5 sau chạm, nến M5 đầu tiên có chạm vùng, **đóng lại ra ngoài mép gần** và là nến thuận (hỗ trợ: Close > Open). Vào tại giá đóng, dừng lỗ dưới đáy thấp nhất từ lúc chạm − 0,05 U. Nếu trước đó có nến M5 đóng quá `F − B·u` ⇒ không vào.
- Bối cảnh lúc chạm: `touch_no`, `prev_brk`, `age_bars`, `rth0`, `hour_ny`, `appr30_u`, `appr120_u`, `away_u`, `trend1d_u`, `trend5d_u`, `sesspos`.

**Đối chứng**: mỗi mốc sinh 6 bản dời `ref ± U × uniform(0,75; 4,0)` (dấu ngẫu nhiên, hạt giống cố định theo mốc), cùng `i_known`, `i_exp`, cùng bề rộng, chấm bằng đúng bộ máy. `ctl = 1`, `shift_u` có dấu.

**Bảng lân cận** (`near`): với mỗi sự kiện (chế độ h = 0,25 và `nat`), mọi mốc thật khác đang còn hạn tại lúc chạm và nằm trong ± 0,5 U quanh `ref` ⇒ dùng để đếm hợp lưu.

## 5. Cách đọc

- So **thật − đối chứng** trên cùng thước đo, khoảng 5–95 % bằng lấy mẫu lại theo khối phiên.
- Một lát cắt chỉ được coi là "đáng giữ" khi: cùng dấu ở TRAIN và TEST, khoảng TEST không chứa 0, n ≥ 100 mỗi nửa, và có cơ chế giải thích được.
- Số lát cắt đã soi phải ghi lại; lát cắt tìm ra sau khi soi nhiều thì ghi rõ là giả thuyết.

## 6. File

| File | Ai | Việc |
|---|---|---|
| `prep.py`, `lib.py`, `DATA-CHECK.md` | Opus | bộ đệm M1 + khối lượng theo giá, kiểm dữ liệu |
| `gen_sv.py` | Opus | họ S và V ⇒ `levels_S.pkl`, `levels_V.pkl` |
| `engine.py` | Opus | họ R, họ C, bộ máy chấm, đối chứng, bảng lân cận ⇒ `events.pkl`, `near.pkl` |
| `tab.py` | Opus | bảng so thật / đối chứng + lấy mẫu lại theo khối phiên |
| `KET-QUA.md` | Fable | kết quả và kết luận |
