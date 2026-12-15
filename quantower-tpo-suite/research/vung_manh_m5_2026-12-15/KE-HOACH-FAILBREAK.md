# Kế hoạch đo Fail Break tại vùng (Fable, 2026-12-15)

Bổ sung cho [KE-HOACH-DO.md](KE-HOACH-DO.md) §4. Fable thiết kế, Opus code + test. **Mọi định nghĩa dưới đây chốt trước khi chạy; không sửa sau khi đã nhìn số.**

## 0. Vì sao phải đo lại

Phép đo cũ chỉ có hai kết cục: *bật 1 U từ mép gần trước khi thủng* hoặc *thủng* (quá mép xa 0,1 U). Kiểu phản ứng thứ ba bị chấm thành "thủng":
giá phá qua vùng, không giữ được, quay lại và chạy ngược (**Fail Break**). Nếu vùng thật sinh Fail Break nhiều hơn chỗ bất kỳ thì kết luận
"vùng không hơn ngẫu nhiên" trong [KET-QUA.md](KET-QUA.md) là thiếu. Câu hỏi lần này:

> Tính trên **mọi lần chạm**, vùng thật có tỉ lệ "giá cuối cùng quay về phía cũ" (bật **hoặc** Fail Break) cao hơn vùng dời ngẫu nhiên không?

## 1. Quy ước

Dùng lại nguyên máy trạng thái chạm (`_scan`) và sự kiện chạm (`_event`): **không đổi** cách lên đạn, cách chạm, `E`, `F`, `u`, `brk`, `t_brk`, `bnc_*`.
Fail Break là phần chấm **nối tiếp trong cùng một sự kiện chạm**, không tạo lần chạm mới. Vùng và `u` đóng băng tại nến chạm `i0`.

Giá lật theo phía như lõi hiện có (`side = +1` dùng nguyên, `side = −1` đổi dấu), nên mọi công thức viết cho **một chiều**: giá đến từ trên,
mép gần `E'` ở trên, mép xa `F'` ở dưới, "phá" là đi xuống, "quay về" là đi lên. `L_k`, `H_k` = đáy / đỉnh (đã lật) nến M1 thứ k; `C5_J` = giá đóng (đã lật) nến M5 thứ J.

Hằng số mới: `N_RC = 12` (nến M5) · `PAD = 0,05` (× u, bằng `CONF_PAD`) · `BK = 1,0` (× u) · `HZ_HOME = 1440` (nến M1). Dùng lại `B = 0,10`, `HZ = 720`.

## 2. Định nghĩa

### 2.1 Phá (Break)
Sự kiện là **PHÁ** khi `bnc_10 == 0`, tức giá đi quá `F' − B·u` **trước khi** bật đủ 1 U từ `E'` (gồm cả `gapthru`).
Nến phá `kb = i0 + t_brk` (nến M1). `kb` được phép trùng `i0` (ảnh 2: nến chạm cũng là nến phá). `Jb = m5_of[kb]`.
`bnc_10 == 1` ⇒ không phải PHÁ (kể cả về sau có thủng). `bnc_10` NaN ⇒ chưa ngã ngũ.

### 2.2 Nến quay lại (bộ chính: qua mép xa `F`)
Duyệt nến M5 `J = Jb … Jb + N_RC`. Trong mỗi nến, duyệt nến M1 `k` theo thứ tự (nến `Jb` bắt đầu từ `kb`, các nến sau từ `m5_a[J]`):

1. Nếu `L_k ≤ F' − BK·u` ⇒ **Break đã chạy đủ 1 U**: dừng, `fb = 0`.
2. Cập nhật `X = min(L)` từ `i0` tới k (cực trị nhịp phá). Với `k > kb`, ghi nhớ `fin_T = 1` nếu `H_k ≥ E' + T·u` (T = 1; 2).
3. Hết nến J: nếu `C5_J > F'` (đóng **hẳn** vào trong mép xa, dấu `>` chặt) ⇒ J là **nến quay lại** `Jr`, `fb = 1`, dừng duyệt.

Hết `N_RC` nến mà không có nến quay lại ⇒ `fb = 0`. Nến M5 khác segment với `i0`, hoặc hết dữ liệu, trước khi ngã ngũ ⇒ `fb = NaN`.
Nến `Jb` tự đóng lại vào trong (râu quét qua mép xa) **được tính** là quay lại; phân biệt bằng `fb_acc` bên dưới.

### 2.3 Lệnh Fail Break kiểu CORVEN
- Vào `P = C5_Jr` tại lúc nến `Jr` đóng. Dừng lỗ `S = X − PAD·u`. Rủi ro `R = P − S`.
- Chấm từ nến M1 `m5_b[Jr] + 1` tới `min(m5_b[Jr] + HZ, seg_hi)`. Mỗi nến **xét dừng lỗ trước**: `L_k ≤ S` ⇒ mọi mục chưa ngã ngũ thành thua, dừng.
- `fb_r1, fb_r2, fb_r3`: `H_k ≥ P + q·R` ⇒ `+q`; dính dừng lỗ trước ⇒ `−1`; hết hạn ⇒ NaN.
- `fb_10`, `fb_20` (**Fail Break đạt đích**): `H_k ≥ E' + T·u` trước khi dính dừng lỗ ⇒ 1; dính trước ⇒ 0; hết hạn ⇒ NaN.
  Nếu `fin_T` đã bật ở bước 2.2 (giá đã tới đích trước khi nến quay lại đóng) ⇒ `fb_T = 1` ngay.
  Đích đặt ở `E' + T·u` — cùng vạch đích với `bnc_T` — để "bật" và "Fail Break" cộng được với nhau.
- Chỉ lấy **nến quay lại đầu tiên**, không vào lại lần hai.

### 2.4 Về phía cũ, không cần cấu trúc (`home_10`) và Break thành công (`bk_10`)
Cuộc đua hai vạch tính từ `i0`, hạn `min(i0 + HZ_HOME, seg_hi)`, mỗi nến xét chiều bất lợi trước:
`L_k ≤ F' − BK·u` ⇒ `home_10 = 0`; (k > i0) `H_k ≥ E' + 1·u` ⇒ `home_10 = 1`; hết hạn ⇒ NaN.
**Break thành công** `bk_10 = 1 − home_10` (đi tiếp ≥ 1 U qua mép xa trước khi về đủ 1 U phía cũ).
`home_10` không phụ thuộc nến M5, số nến chờ hay dừng lỗ ⇒ là thước đối chiếu ít tham số nhất. `bnc_10 = 1` kéo theo `home_10 = 1`.

### 2.5 Chỉ số tổng hợp "vùng có phản ứng"
`react_10 = 1` nếu `bnc_10 == 1`; nếu `bnc_10 == 0` thì `react_10 = fb_10` (0 khi `fb = 0`); còn lại NaN.
Quan hệ: `bnc_10 ≤ react_10 ≤ home_10` (ca lệch giữa hai cái sau: quay lại rồi dính dừng lỗ, sau đó mới sập — vẫn tính `home_10`).

### 2.6 Biến thể nhạy (chỉ 2, không dùng để kết luận, chỉ để xem dấu có lật không)
- **Mép gần** (`fbE`, `fbE_10`, `fbE_r2`, `reactE_10`): như 2.2–2.5 nhưng nến quay lại phải đóng `C5_J > E'` (ra hẳn khỏi vùng về phía cũ).
- **Có nến đóng ngoài** : lát cắt `fb_acc ≥ 1` của bộ chính (loại râu quét) — đúng hình ảnh 2 và 3. Không cần cột mới.

Không quét `N_RC`, `PAD`, `BK`, `T`.

## 3. Cột mới (nối **cuối** `COLS`, không dịch chỉ số cột cũ)

| Cột | Nghĩa |
|---|---|
| `fb` | 1 có nến quay lại hợp lệ · 0 không (gồm cả sự kiện không PHÁ) · NaN chưa ngã ngũ |
| `fb_wait` | `Jr − Jb` (0 = chính nến phá đóng lại vào trong) |
| `fb_acc` | số nến M5 từ `m5_of[i0]` tới `Jr − 1` có `C5 < F'` (đã đóng ngoài mép xa) |
| `fb_ext_u` | `(F' − X) / u` độ sâu nhịp phá |
| `fb_ent_u` | `(P − F') / u` chỗ vào lệnh so với mép xa (lớn hơn `W_u` = đã ra ngoài mép gần) |
| `fb_risk_u` | `R / u` |
| `fb_10`, `fb_20` | Fail Break đạt đích 1 U / 2 U (0 khi `fb = 0`) |
| `fb_r1`, `fb_r2`, `fb_r3` | kết quả lệnh (NaN khi `fb ≠ 1`) |
| `home_10` | §2.4 |
| `fbE`, `fbE_10`, `fbE_r2`, `fbE_risk_u` | biến thể mép gần |

Tính trong `tab` (không lưu): `react_10`, `reactE_10`, `bk_10`, `pha = (bnc_10 == 0)`.
Nên viết thành hàm njit riêng `_failbreak(...)` gọi ở cuối `_event`; giá trị trả về của `_event` giữ nguyên.

## 4. Cách so

Chạy lại `engine.py run` với mode `s25,s50`: NQ đủ họ S, V, R, C; GC họ S, V, R (GC chưa có C ⇒ họ C chỉ kết luận trên NQ, ghi rõ "chưa kiểm lặp").
Mỗi ô = (họ × mode) × {NQ TRAIN, NQ TEST, GC toàn bộ}. So thật − 6 bản dời bằng `tab.cmp`, lấy mẫu lại theo ngày, `nboot = 2000`, khoảng 5–95 %.

**Thước chính (2, tính trên mọi lần chạm đã ngã ngũ):** `react_10`, `home_10`.
**Thước mô tả (không dùng để kết luận):** `bnc_10` (số cũ), `pha`, `bk_10`, `fb | pha`, `fb_10 | pha`, `fb_r1..3`, `fb_risk_u`, tỉ lệ NaN, hai biến thể §2.6.

**Gọi là "hơn ngẫu nhiên" khi đủ cả:**
1. Hiệu `Δ` cùng dấu ở NQ TRAIN, NQ TEST và GC; khoảng 5–95 % của cả ba **không chứa 0**.
2. `n_real ≥ 100` ở mỗi mẫu; `|Δ| ≥ 2` điểm % (nhiễu cũ là ±3).
3. GC chia 5 nửa năm: cùng dấu ở ≥ 4 / 5.
4. Biến thể mép gần không lật dấu; hiệu còn giữ khi thêm hiệu ứng cố định (ngày × giờ chính) như `hyp.py`.

Tổng số phép thử chính: 4 họ × 2 mode × 2 thước = 16. Không đạt ⇒ kết luận cũ đứng vững cả với Fail Break. Lát cắt theo `kind` / đặc điểm chỉ soi sau, ghi là giả thuyết.
Lệnh `fb_r*`: báo trung bình R thật / đối chứng và so với 0; **không** cộng R qua các mốc như thể độc lập.

## 5. Bẫy

- **Nhìn trước:** `X`, `P`, `S` chỉ dùng nến M1 ≤ `m5_b[Jr]`; chấm lệnh bắt đầu từ `m5_b[Jr] + 1`. Nến M5 chỉ dùng giá đóng khi nến đã xong.
- **Bản dời có số lần phá khác:** thước chính có mẫu số là **mọi lần chạm**, không phải số lần phá. `fb | pha` là tỉ lệ có điều kiện ⇒ chỉ mô tả. Luôn in `n`, tỉ lệ `pha` và tỉ lệ NaN của thật / đối chứng cạnh nhau; NaN lệch nhau > 1 điểm % thì phải nêu.
- **Vùng rộng đè lên bản dời:** ở `s50` vùng rộng 1 U, bản dời 0,75 U còn chồng 0,25 U lên vùng thật ⇒ làm nhạt hiệu. Chạy thêm một lần với đối chứng `|shift_u| ≥ 1,5` cho `s50` (kiểm tra, không phải thước mới).
- **Đếm trùng:** một cú Fail Break được nhiều mốc chồng nhau cùng ghi; cùng mốc có 2 mode. Chỉ so trong từng mode; khoảng tin cậy lấy mẫu theo ngày; không cộng số sự kiện giữa các họ.
- **Không chồng lần chạm:** muốn lên đạn lại, giá phải cách vùng ≥ 1 U, tức `home_10` của lần chạm trước đã ngã ngũ ⇒ một nhịp Fail Break không thể vừa thuộc lần chạm cũ vừa là lần chạm mới (ngoại lệ nhỏ khi U đổi qua phiên — chấp nhận).
- **Chỗ hở dữ liệu / segment:** nến M5 khác segment với `i0` không dùng; cắt bởi segment ⇒ NaN, không ép 0. Không sự kiện nào vắt qua chỗ nối hợp đồng chưa bù.
- **HZ:** Fail Break kéo dài hơn bật (tối đa `HZ` tới lúc phá + 60 phút chờ + `HZ` chấm lệnh). Hết hạn ⇒ NaN; không coi là thua.
- **Trong một nến M1:** luôn xét chiều bất lợi trước (Break đủ 1 U, dừng lỗ) rồi mới xét đích.
- **Bề rộng:** tỉ lệ Fail Break phụ thuộc bề rộng vùng ⇒ không so `s25` với `s50`.
- **Giới hạn đã biết:** bản dời vẫn có thể rơi trúng một mốc thật khác (mật độ mốc cao) ⇒ hiệu đo được là cận dưới.

## 6. Test Opus phải viết (`test_failbreak.py`, chart dựng tay)

Mẫu số chung cho ca kháng cự: `u = 10`, vùng `[100; 105]` (s25), `E = 100`, `F = 105`. Phá khi đỉnh ≥ 106; Break đủ khi đỉnh ≥ 115; đích 1 U khi đáy ≤ 90; lên đạn bằng nến có đỉnh ≤ 90.

| # | Chart | Kỳ vọng |
|---|---|---|
| 1 | Ảnh 1: râu lên 103, rơi xuống 89 | `bnc_10 = 1`, `brk = 0`, `fb = 0`, `react_10 = 1`, `home_10 = 1` |
| 2 | Ảnh 2: nến chạm cũng là nến phá, đóng 108; hai nến sau đỉnh 111, đóng 109 và 108; nến kế đóng 103; ba nến quanh 101–104; rơi tới 85; rồi lên 112 | `bnc_10 = 0`, `fb = 1`, `fb_wait = 3`, `fb_acc = 3`, `P = 103`, `X = 111`, `fb_risk_u = 0,85`, `fb_10 = 1`, `fb_r1 = 1`, `fb_r2 = 2`, `fb_r3 = −1`, `react_10 = 1`, `home_10 = 1`; biến thể mép gần: `fbE = 1` tại nến đầu tiên đóng < 100 |
| 3 | Ảnh 3, mode s50 (vùng `[97,5; 107,5]`): sáu nến M5 trong 99–106, ba nến đóng 109 / 110 / 109 (đỉnh 112), nến kế đóng 104, sập tới 85 | `fb = 1`, `fb_acc = 3`, `fb_10 = 1`, `react_10 = 1` |
| 4 | Phá thật: đóng 108, đi thẳng tới 116, không nến nào đóng < 105 | `fb = 0`, `home_10 = 0` (`bk_10 = 1`), `react_10 = 0` |
| 5 | Quay lại rồi dính dừng lỗ: đỉnh 109, đóng 104, lên 110, rồi sập tới 89 | `fb = 1`, `fb_10 = 0`, `fb_r* = −1`, `react_10 = 0`, `home_10 = 1` |
| 6 | Break đủ rồi mới quay lại: đỉnh 115,5, sau đó đóng 103, rơi tới 85 | `fb = 0`, `home_10 = 0` |
| 7 | Râu quét: một nến M5 đỉnh 106,5 đóng 102 | `fb = 1`, `fb_wait = 0`, `fb_acc = 0`, `X = 106,5` |
| 8 | Quay lại đúng nến `Jb + 12` ⇒ `fb = 1`; đúng nến `Jb + 13` ⇒ `fb = 0` | biên `N_RC` |
| 9 | Bật 1 U trước, sau đó mới phá rồi quay lại | `bnc_10 = 1`, `fb = 0`, `react_10 = 1` |
| 10 | Biên giá: đỉnh 106,00 là phá, 105,75 không; đóng 105,00 **không** là quay lại, 104,75 là có; đáy đúng bằng `S` là dính dừng lỗ; một nến M1 vừa chạm `S` vừa chạm đích ⇒ thua | dấu `≥`, `>` đúng như §2 |
| 11 | Chỗ hở dữ liệu nằm giữa nến phá và nến quay lại ⇒ `fb = NaN`; có quay lại nhưng hết `HZ` chưa tới đích / dừng lỗ ⇒ `fb = 1`, `fb_10 = NaN`, `fb_r* = NaN` | segment, HZ |
| 12 | Đích 1 U đạt ngay trong nến quay lại (trước khi nến đóng) | `fb_10 = 1` nhờ `fin_T` |
| 13 | `gapthru`: nến chạm nhảy hẳn qua vùng rồi các nến sau đóng lại vào trong | PHÁ với `t_brk = 0`, Fail Break chấm bình thường |
| 14 | Đối xứng: lật gương toàn bộ ca 1–7 thành hỗ trợ | mọi cột giống hệt |
| 15 | Không nhìn trước: đổi dữ liệu sau `m5_b[Jr]` ⇒ `fb`, `fb_wait`, `fb_acc`, `fb_risk_u`, `fb_ent_u` không đổi; đổi dữ liệu sau nến ngã ngũ ⇒ không cột nào đổi | |
| 16 | Bản numba = bản Python thuần trên bước ngẫu nhiên (bit-exact) cho mọi cột mới | |
| 17 | Hồi quy: 34 test cũ vẫn qua; mọi cột cũ của `events.pkl` giống hệt bản trước khi sửa | |
| 18 | Bất biến trên dữ liệu thật: `bnc_10 ≤ react_10 ≤ home_10` ở mọi dòng không NaN; `fb = 1 ⇒ bnc_10 = 0`; `fb_risk_u > 0` | |

## 7. Việc và file

| File | Ai | Việc |
|---|---|---|
| `engine.py` | Opus | thêm `_failbreak` + cột mới (§3), giữ nguyên cột cũ |
| `test_failbreak.py` | Opus | §6 |
| `fb.py` | Opus | cột suy ra (§3), bảng §4 cho NQ và GC, kiểm tra `|shift_u| ≥ 1,5` |
| `KET-QUA-FAILBREAK.md` | Fable | đọc số, kết luận |

Thứ tự: test dựng tay qua hết ⇒ chạy NQ, **chỉ xem TRAIN** ⇒ kiểm bất biến + tỉ lệ NaN ⇒ mở TEST và GC một lần.
