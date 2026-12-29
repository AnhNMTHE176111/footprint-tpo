# SPEC bản 6 — vào lệnh theo cấu trúc thị trường, range và zone

Ngày 2026-12-28. Fable viết (kế hoạch, đặc tả, review); Opus cài đặt và đo. Nguồn yêu cầu: luật mới của người học
(5 điểm, chép ở mục 9) + file `nhan-xet-lenh-v5.csv` ở gốc repo (10 nhận xét trên trang bản 5).

## 0. Quy ước chung (mọi agent)

- **Chỉ NQ**, chỉ dữ liệu qua `data.load('NQ')` (bộ đệm M1 đã có). Không dùng, không nhắc dữ liệu / kết quả GC hay nguồn ngoài.
- **Chỉ giai đoạn học** `data.split_mask(D, 'DEV')` (65 phiên, tới 16/10/2026) cho mọi phép đo. KHÔNG chấm, không in số nào của
  giai đoạn 2 (`LOCK`).
- **Không nhìn tương lai**: mọi mảng "tại nến j" chỉ dùng nến M1 ≤ j (biết lúc nến j đóng). Lệnh vào market ở giá mở nến j + 1.
- Bản 4 / bản 5 đã đóng băng: KHÔNG sửa hành vi của `trap.py`, `v2.py`, `v5.py`, `trig.py`, `bong.py`, `feat.py`, `engine/*`
  (được import). Code mới nằm ở file mới trong `corven-ea/scalp/`.
- Test viết trong `tests/` (pytest, chạy `python -m pytest -q` từ `corven-ea/scalp`): ca dựng tay, đối chiếu với bản Python thuần viết
  độc lập theo lời mô tả, lật gương (đổi dấu giá ⇒ buy ↔ sell), cắt cụt (chạy trên k nến đầu cho đúng kết quả của các nến < k).
  Cả bộ test cũ (813) phải còn qua.
- KHÔNG `git commit` / `git push` (Fable commit). Không ghi vào Downloads. File tạm để ở thư mục scratchpad được giao.
- Docstring tiếng Việt có dấu. Chữ hiện ra cho người học (trang HTML, báo cáo): giữ tiếng Anh cho buy, sell, limit, market, stop-loss,
  BOS, CHoCH, HH / HL / LH / LL; không dùng mã tự đặt.
- Báo cáo cuối của agent: việc đã làm, file, số đo chính, test đã chạy (số test qua), điều CHƯA làm được hoặc còn nghi ngờ. Không tô hồng.

Đơn vị biên độ dùng chung: `mbr[j]` = trung vị (high − low) của 100 nến M1 gần nhất tính cả nến j, tính riêng từng đoạn dữ liệu
(`D.seg`); đoạn mới có < 20 nến thì NaN; sàn 1,0 điểm. (Cùng định nghĩa với Range Box.)

## 1. `cau_truc.py` — cấu trúc thị trường (agent A)

### 1.1 Đỉnh / đáy (swing) — đảo chiều đủ lớn, hệ số K

`swings(h, l, mbr, seg, K)` chạy từng nến, mỗi đoạn `seg` chạy lại từ đầu:

- Trạng thái `mode`: 0 chưa rõ, +1 đang đi lên (giữ **đỉnh ứng viên** Hc tại nến e), −1 đang đi xuống (giữ **đáy ứng viên** Lc tại nến e).
- `mode = +1`, nến j: nếu `h[j] ≥ Hc` thì Hc = h[j], e = j (nến này không xét đảo chiều). Ngược lại nếu `Hc − l[j] ≥ K · mbr[j]`
  thì **xác nhận đỉnh** (nến e, giá Hc, biết tại j); chuyển `mode = −1` với đáy ứng viên = low thấp nhất của các nến e + 1 .. j
  (bằng nhau lấy nến muộn nhất).
- `mode = −1`: đối xứng (`l[j] ≤ Lc` cập nhật; `h[j] − Lc ≥ K · mbr[j]` xác nhận đáy; đỉnh ứng viên = high cao nhất của e + 1 .. j).
- `mode = 0` (đầu đoạn): giữ high cao nhất và low thấp nhất từ đầu đoạn (bằng nhau lấy nến muộn nhất). Nến j có
  `hi0 − l[j] ≥ K · mbr[j]` với nến của hi0 < j ⇒ xác nhận đỉnh, sang −1; `h[j] − lo0 ≥ K · mbr[j]` với nến của lo0 < j ⇒ xác nhận đáy,
  sang +1. Cả hai cùng đạt ở một nến: lấy bên có (khoảng cách / (K · mbr)) lớn hơn; hoà thì lấy đỉnh nếu nến đỏ, đáy nếu nến xanh
  hoặc doji (ghi rõ trong docstring; test lật gương phải qua).
- `mbr[j]` NaN ⇒ nến đó không xác nhận gì (vẫn cập nhật ứng viên).
- Ra bảng `swings`: `bar` (nến của đỉnh / đáy), `price`, `kind` (+1 đỉnh, −1 đáy), `i_conf` (nến biết), `label`.
  Đỉnh và đáy luôn xen kẽ trong một đoạn.
- Nhãn so với đỉnh (đáy) đã xác nhận liền trước cùng loại trong cùng đoạn: đỉnh cao hơn `HH`, thấp hơn `LH`, bằng `EQH`;
  đáy cao hơn `HL`, thấp hơn `LL`, bằng `EQL`; cái đầu tiên để rỗng.

### 1.2 Trạng thái cấu trúc — BOS / CHoCH tính bằng giá ĐÓNG CỬA

`structure(o, h, l, c, mbr, seg, K, mode)`; mỗi nến j: (a) cập nhật swing (mục 1.1) rồi (b) xét phá cấu trúc. Hai chế độ:

**Chế độ `'P'` (mốc được bảo vệ — mặc định dự kiến).** Trạng thái: `trend` ∈ {0, +1, −1}; `strong` = mốc được bảo vệ (uptrend: đáy
đã sinh ra cú phá gần nhất; downtrend: đỉnh); `weak` = mốc sẽ bị phá tiếp (uptrend: đỉnh ĐÃ XÁC NHẬN cao nhất kể từ lần phá gần nhất,
chưa bị phá; chưa có thì None).

- Uptrend, nến j:
  1. có đỉnh mới được xác nhận tại j (nến e, giá p): `weak = (p, e)` nếu weak đang None hoặc p > weak.giá.
  2. `weak` có và `c[j] > weak.giá` ⇒ **BOS lên**: `strong` = low thấp nhất của các nến (weak.nến, j] (bằng nhau lấy muộn nhất);
     `weak = None`; `n_brk += 1`.
  3. `c[j] < strong.giá` ⇒ **CHoCH xuống**: `trend = −1`; `strong` mới = high cao nhất của các nến [strong.nến cũ, j] (đỉnh sinh ra cú
     phá); `weak = None`; `n_brk = 1`.
  (2 và 3 không thể cùng xảy ra.)
- Downtrend: đối xứng.
- `trend = 0` (đầu đoạn): theo dõi đỉnh và đáy đã xác nhận gần nhất. Nến đầu tiên đóng trên đỉnh đó ⇒ `trend = +1`, ghi BOS,
  `n_brk = 1`, `strong` = low thấp nhất của (nến đỉnh, j]; đóng dưới đáy đó ⇒ đối xứng.

**Chế độ `'N'` (mốc gần nhất).** `ref_hi` / `ref_lo` = đỉnh / đáy đã xác nhận GẦN NHẤT, mỗi cái bị phá tối đa một lần (đỉnh mới xác
nhận thay đỉnh cũ làm `ref_hi`). `c[j] > ref_hi` ⇒ phá lên: CHoCH nếu `trend = −1`, ngược lại BOS; `trend = +1`; `ref_hi = None`.
Đối xứng cho phá xuống. `n_brk` = số lần phá liên tiếp cùng hướng kể từ CHoCH (CHoCH tính là 1). Để mảng ra cùng dạng với chế độ P:
uptrend `strong = ref_lo`, `weak = ref_hi` (NaN nếu None); downtrend ngược lại.

**Mảng theo nến (giá trị tại j biết lúc nến j đóng):** `trend`, `n_brk`, `brk_j` (nến của lần phá gần nhất, −1), `brk_kind` (1 BOS,
2 CHoCH, 0), `brk_dir`, `brk_level`, `strong`, `strong_bar`, `weak`, `weak_bar`, `leg_ext` / `leg_ext_bar` (uptrend: high cao nhất kể từ
nến phá gần nhất, tính cả nến đó; downtrend: low thấp nhất), `sw_hi`, `sw_hi_bar`, `sw_lo`, `sw_lo_bar` (đỉnh / đáy đã xác nhận gần
nhất), `cand`, `cand_bar`, `cand_kind` (ứng viên đang giữ), `mbr`.
**Bảng `breaks`:** `j`, `dir`, `kind`, `level`, `sw_bar` (nến của mốc bị phá), `strong`, `strong_bar` (mốc bảo vệ mới sau lần phá).

### 1.3 API, test, số mô tả, ảnh

- `build(D, K=3.0, mode='P')` → dict (mảng theo nến + `swings`, `breaks` là DataFrame). Lõi numba. Không cần bộ đệm nếu < 2 giây.
- Test `tests/test_cau_truc.py`: ca dựng tay cho từng nhánh (xác nhận đỉnh / đáy, nhãn, BOS, CHoCH ở cả hai chế độ, đổi đoạn);
  đối chiếu bản Python thuần trên nến ngẫu nhiên (≥ 200 hạt giống); lật gương; cắt cụt; bất biến trên dữ liệu thật giai đoạn học
  (đỉnh đáy xen kẽ, `i_conf > bar`, mỗi lần phá có `c[j]` vượt `level`, CHoCH luôn đổi dấu `trend`, BOS thì không).
- `r20_cau_truc.py` → `out/cau_truc_do.txt`, giai đoạn học, cho K ∈ {2, 3, 4, 6} × chế độ {N, P}: số swing mỗi phiên; cỡ swing trung
  vị (điểm và theo mbr); số nến trung vị giữa hai swing; độ trễ xác nhận trung vị (nến); số BOS, CHoCH mỗi phiên; tỉ lệ nến ở
  trend +1 / −1 / 0; độ dài trung vị một xu hướng (nến, và số lần phá); sau một CHoCH: tỉ lệ lần phá kế tiếp là BOS cùng hướng (xu
  hướng mới đi tiếp) so với CHoCH ngược lại; sau BOS thứ k (k = 1, 2, 3+): tỉ lệ lần phá kế tiếp vẫn là BOS. Tách thêm phiên Á / Âu / Mỹ.
- `ve_cau_truc.py`: vẽ PNG (matplotlib, nền tối) một cửa sổ nến M1: nến, đỉnh / đáy có nhãn HH / HL / LH / LL đặt đúng nến, mũi tên nhỏ
  ở nến xác nhận, đường ngang mốc bị phá từ nến của mốc tới nến phá kèm chữ BOS / CHoCH, đường `strong` (liền) và `weak` (đứt) theo thời
  gian, dải màu mỏng dưới đáy hình theo `trend`. Trục thời gian giờ VN (UTC+7). Dòng lệnh:
  `python ve_cau_truc.py --tu "2026-06-18 20:00" --den "2026-06-18 23:59" --K 3 --mode P --out <file.png>` (giờ VN).

## 2. `vung.py` — range và zone (agent B)

### 2.1 Range Box trên NQ

- Dùng NGUYÊN máy trạng thái `quantower-range/research/range_proto.py` (`RangeEngine`, `Params()` mặc định, `tick = 0.25`) — không
  sửa file đó, import qua `sys.path`. Chạy trên nến M1, mỗi đoạn `D.seg` một engine mới. Thêm tuỳ chọn khung M5
  (`data.tfbars(D, 5)`; mọi thứ của nến M5 chỉ biết tại nến M1 `avail`).
- Kết quả lưu đệm ngoài repo (`data.out_dir('NQ')`, tên file kèm khung + tham số) vì engine thuần Python chậm.
- **Mảng theo nến M1 (biết lúc nến j đóng):** `rg_id` (range Active / Pending / Broken mới nhất tại j, −1 nếu không), `rg_state`,
  `rg_top`, `rg_bot`, `rg_tol` (điểm), `rg_start`, `rg_birth` (nến M1; range chỉ BIẾT từ `rg_birth`), `rg_pos` = (c − bot)/(top − bot).
  **Lần phá gần nhất** (giữ W_BRK = 60 nến M1 sau nến xác nhận phá, kể cả khi range đã Dead; range mới sinh hoặc lần phá mới thì thay):
  `lb_id`, `lb_side` (+1 phá cạnh trên), `lb_edge` (cạnh bị phá), `lb_other` (cạnh kia), `lb_j` (nến đầu đóng ngoài), `lb_conf` (nến
  phát BreakConfirmed), `lb_back` (True từ nến đầu tiên sau `lb_conf` đóng cửa trở lại TRONG [bot, top] — phá vỡ thất bại).
  **Bảng `events`** (nến M1 biết, loại, phía, top, bottom, start, ref, id range) và **bảng `ranges`**.
- Test: sự kiện khớp 100 % với chạy thẳng `RangeEngine` trên cùng nến; cắt cụt; mảng theo nến nhất quán với bảng sự kiện.

### 2.2 Zone (SessionZones)

- Nguồn: `levels_C.pkl` trong `data.CACHE_IN['NQ']` (cột `lo`, `hi`, `i_known`, `i_exp`, `label`, `kind`, `f_side0`…). Đọc
  `quantower-tpo-suite/research/vung_manh_m5_2026-12-15/` để xác nhận `i_known` đúng là nến M1 mà từ đó zone đã biết (không nhìn tương
  lai) và `i_exp` là hết hạn; ghi kết luận vào docstring và báo cáo.
- `zone_at(Z, P, S)`: với mỗi tín hiệu (cột `side`, `i_k0`, `i_sig`): các zone còn hạn tại `i_sig` (`i_known ≤ i_sig < i_exp`).
  Buy "tại zone" nếu low thấp nhất của cụm nến `i_k0 .. i_sig` ≤ `zone.hi` VÀ `c[i_sig] ≥ zone.lo`; sell đối xứng. Nhiều zone đạt:
  lấy zone có mép gần giá đóng nhất. Ra cột: `z_id` (−1 nếu không), `z_lo`, `z_hi`, `z_label`, `z_kind`, `z_pierce` (cụm đã xuyên
  hẳn mép xa của zone rồi đóng trở lại), `z_in` (giá đóng nằm trong zone), `z_dist` (điểm từ giá đóng tới mép gần của zone, 0 nếu trong).

### 2.3 Số mô tả → `out/vung_do.txt` (giai đoạn học)

Range M1 và M5: số range mỗi phiên, tỉ lệ nến nằm trong range Active / Pending, độ dài và chiều cao trung vị (điểm, theo mbr); mỗi
BreakConfirmed: tỉ lệ có nến chạm lại cạnh bị phá (±tol) trong 60 nến, tỉ lệ `lb_back`. Zone: số zone còn hạn trung bình mỗi nến, bề rộng.

## 3. Tín hiệu bản 6 — `v6.py` (agent D)

Căn cứ: luật 1, 2 của người học + bảng mổ `out/mo_nhan_xet_v5.txt` (agent C). Ký hiệu: phía lệnh s (+1 buy); "phe thắng" = phía s.
Hằng số ghi IN HOA là mặc định; cái nào có "lưới" thì hàm phải nhận tham số để đo.

### 3.0 Bóng chạm thân

`wb[j]` / `ws[j]` (bool) = nến j có bóng buy / sell **chạm thân**: chấm có hàng 8 tick [p − HALF, p + HALF] giao với thân
[min(o, c), max(o, c)] (chạm mép cũng tính), hoặc vòng lệnh lớn có giá nằm trong thân. (Bóng nằm trọn trong râu thì không tính.)

### 3.1 Nến xác nhận

- **Nến xác nhận có bóng** (mọi tín hiệu KHÔNG phải trap) `cf6(j, s)`: thân thuận (s·(c − o) > 0), delta thuận (s·delta > 0), có bóng
  phe thắng chạm thân (`wb` nếu buy, `ws` nếu sell), râu phía đóng cửa (buy: râu trên; sell: râu dưới) ≤ `WICK_CF = 1/3` biên độ.
  KHÔNG đòi "đóng vượt thân nến setup".
- **Nến xác nhận của trap** (luật 1 — không cần bóng): như bản 5 (thân + delta thuận, đóng trong 40 % biên độ phía thuận lệnh, đóng
  vượt thân nến trap, các luật huỷ / thò râu / 10 nến của `v5._xn5`) + râu phía đóng cửa ≤ `WICK_CF`. Nến không đạt cửa râu thì KHÔNG
  phải nến xác nhận, tìm tiếp nến sau (viết `_xn6` = `_xn5` thêm tham số râu; râu = 1,0 phải ra đúng `v5.trap_c` — có test).
- Nguồn của cửa râu: lệnh 4 ("nến cf rút râu dài, ko nên vào" — nến 14:33 râu dưới 38 % biên độ); các nến người học muốn vào có râu
  21–29 %. Số đo trên bản 5 KHÔNG cho thấy cửa này làm tăng tỉ lệ thắng — nó là luật của người học, không phải phát hiện.

### 3.2 Bằng chứng "một bên thất bại" và cụm nến

Mỗi ứng viên có: nến bằng chứng `e` (nến M1 có cực trị), nến `i_known` (nến M1 mà tại lúc đóng ta biết bằng chứng), nến xác nhận `j`.
Với loại không phải trap: `j` = nến ĐẦU TIÊN trong `i_known .. i_known + G_O` (cùng phiên, `G_O = 3`, lưới {2, 3, 5}) đạt `cf6`; chính
nến `i_known` cũng được làm nến xác nhận (lệnh 61: "vào luôn nến 5h44"). Trước `j` mà có nến ĐÓNG CỬA vượt cực trị của bằng chứng thì
huỷ. Stop-loss = qua râu xa nhất của cụm `e .. j` thêm 1 điểm (BUF).

a. **Bóng trap** — nến trap như `v5.k_trap`; stop-loss như bản 5 (sau bóng trap xa nhất; đã bị thò râu qua hoặc nến xác nhận vượt râu
   nến trap thì sau râu nến xác nhận).

b. **Phân kỳ CVD trên đỉnh đáy nhỏ** (thay toàn bộ phân kỳ M1 / M3 / M5 / M15 của bản 4 và `div2` của bản 5; nguồn: lệnh 52 "xác định
   sai 2 đỉnh… chưa phải là phân kì", lệnh 47 "xa điểm phân kì quá", lệnh bỏ lỡ hai đáy 20:44 và 20:58). Viết cho SELL (buy đối xứng):
   - Đỉnh đáy nhỏ = `cau_truc.swings` với `K_MICRO = 1.5` (lưới {1, 1.5, 2}).
   - **Đỉnh hiện tại** tại nến j: nếu máy swing đang đi lên thì là đỉnh ứng viên (giá Hc, nến e); nếu vừa xác nhận đỉnh (đang đi xuống)
     thì là đỉnh đã xác nhận gần nhất. Cần `j − e ≤ G_O` (e = j được).
   - **Đỉnh trước** = đỉnh ĐÃ XÁC NHẬN liền trước đỉnh hiện tại (hai đỉnh liền nhau), cùng phiên, cách không quá 60 nến. Tham số
     `REF_BACK = 1` (lưới {1, 2}: cho phép lùi thêm một đỉnh nếu đỉnh liền trước không cho phân kỳ).
   - CVD tại một đỉnh ở nến p = giá trị lớn nhất của CVD lúc mở và lúc đóng của các nến p − 1 .. p + 1 (không vượt quá j, cùng phiên).
   - `madl[j]` = trung bình |delta| của 20 nến trước j.
   - **Kiểu một** (giá phá đỉnh mà CVD không phá): giá đỉnh hiện tại > giá đỉnh trước VÀ CVD đỉnh hiện tại ≤ CVD đỉnh trước −
     `M_DIV · madl` (`M_DIV = 1`, lưới {0.5, 1, 2}).
   - **Kiểu hai** (lực mạnh hơn mà giá không qua): giá đỉnh hiện tại ≤ giá đỉnh trước, cách không quá `D2 · mbr` (`D2 = 2`, lưới
     {1, 2, 4}) VÀ CVD đỉnh hiện tại ≥ CVD đỉnh trước + `M_DIV · madl`.
   - Nến bằng chứng `e` = nến của đỉnh hiện tại; `i_known = e`; nến xác nhận = nến đầu tiên trong `e .. e + G_O` đạt `cf6` mà TẠI NẾN ĐÓ
     điều kiện phân kỳ đang đúng (đỉnh hiện tại không đổi kể từ e).
   - Việc chọn `K_MICRO`, `REF_BACK`, `M_DIV`, `D2` dựa trên việc TÁI HIỆN nhận xét của người học (liệt kê ở 3.5), không dựa trên tỉ lệ thắng.

c. **Kiệt sức** — nến setup như `v2.k_exh` (M1, M5). `e` = nến M1 có cực trị trong nến khung đó; `i_known` = nến M1 cuối của nến khung.

d. **Hấp thụ theo bóng** — như `v5._ht` nhưng nến j phải đạt `cf6` (thay cho `v2._cf`): trong 5 nến trước j có ≥ 3 bóng phe thua thuộc
   ≥ 3 nến mà j đã đóng vượt qua. Stop-loss qua râu xa nhất từ nến đầu có bóng thua tới j.

e. **Test lại chuỗi mất cân bằng** — các dòng của `v5.stk_c` mà nến xác nhận đạt thêm `cf6` (bóng chạm thân + râu). Vẫn được miễn
   điều kiện "một bên thất bại" (người học chưa chốt).

Fail Break của bản 4 bỏ khỏi bản 6 (phá range thất bại do mục 4 lo). Ô POC lệch đã bỏ từ bản 5.

### 3.3 Gộp và lọc

- Nhiều ứng viên chung nến xác nhận + phía ⇒ một lệnh; stop-loss theo ưu tiên: bóng trap → mép chuỗi → râu cụm. Ghi đủ mọi bằng chứng.
- `nf` = số loại bằng chứng thất bại (bóng trap, phân kỳ — hai kiểu tính một, kiệt sức, hấp thụ).
- Lọc: có ít nhất một bằng chứng tự ra lệnh (a–e); `nf ≥ 1` trừ lệnh test lại chuỗi; lệnh có bóng trap còn phải đạt điều kiện "bên
  thắng" của bản 5 (`v2.conds.win`); stop-loss đúng phía; khoảng stop-loss (từ giá đóng nến xác nhận) ≤ 3 × `ar20`; trên 40 điểm thì
  cần `nf ≥ 2`. Mỗi tín hiệu một lệnh. Đích = 2 × stop-loss, phí 0,5 điểm, thoát sau 240 nến hoặc hết phiên (`trap.score`).

### 3.4 Bảng ra `signals6(D, P, mask, ...)`

Mỗi lệnh: `side`, `i_sig`, `i_k0`, `i_k1`, `sl`, `sl_src`, `s0`, `ar20`, `kinds` (tập bằng chứng), cờ từng loại (`is_trap`, `is_div1`,
`is_div2`, `is_exh`, `is_abs`, `is_stk`), `nf`, nến bằng chứng từng loại, với phân kỳ: nến + giá + CVD của hai đỉnh; `und`, `zlo`,
`zhi`; các cột bối cảnh của mục 4; tên hiển thị tiếng Việt (`ten`).

### 3.5 Ca kiểm từ nhận xét của người học (ngày 18–19/06, giờ VN; test `need_cache`)

Phải đúng: (1) sell với nến xác nhận 21:49 ngày 18/06 có trong bản 6 dưới dạng phân kỳ (đỉnh 21:48) hoặc bằng chứng khác — nếu không
tái hiện được thì BÁO CÁO vì sao, không vặn tham số; (2) cặp đỉnh 02:22 – 02:26 và 02:22 – 02:29 ngày 19/06 KHÔNG phải phân kỳ;
(3) lệnh 4 bản 5 (sell, nến xác nhận 14:33 ngày 18/06) không còn; (4) hai đáy 20:44 – 20:58 ngày 18/06 là phân kỳ kiểu hai phía buy;
(5) buy với nến xác nhận 05:44 ngày 19/06 (nến có bóng buy chạm thân, delta +59): có hay không, vì sao.
Báo cáo thêm: các lệnh người học chấm "Vào đúng" ở bản 5 (số 53, 57, 68 — phân kỳ M1 / M3) còn trong bản 6 không, nếu mất thì vì cửa nào.

## 4. Bối cảnh — cấu trúc, range, zone: `bc.py` (agent D2)

`bc.context(D, P, S, K_T=3.0, MODE_T='P', K_BIG=6.0, rg_tf=1)` nhận BẤT KỲ bảng tín hiệu nào có cột `side`, `i_k0`, `i_sig` (bản 5
hay bản 6) và trả DataFrame cùng thứ tự gồm các cột bối cảnh dưới đây. Tính tại nến xác nhận j = `i_sig`, phía s, chỉ dùng mảng tại
j. `lo_c` / `hi_c` = low thấp nhất / high cao nhất của cụm `i_k0 .. j`.

**Fable đã chốt sau khi xem ảnh của agent A (không dựa trên kết quả lệnh):** cấu trúc "giao dịch" = `cau_truc.build(D, 3.0, 'P')`
(đọc giống cách trader đánh dấu nhất; chế độ N lật hướng liên tục khi đi ngang; K = 2 quá vụn); cấu trúc "lớn" = `cau_truc.build(D,
6.0, 'P')`. Range chính = Range Box trên M1 (`vung.range_ctx(D, 1)`); Range Box M5 đo kèm (các cột có đuôi `5`).
Ghi chú từ pha 1: (i) `in_rg` dùng `rg_busy` (có BẤT KỲ range nào Active / Pending), không chỉ range mới nhất; (ii) zone còn hạn khi
`i_known ≤ i_sig ≤ i_exp`; (iii) agent A đã đối chứng: tỉ lệ "đi tiếp" sau BOS / CHoCH trên NQ M1 không khác nến đảo dấu ngẫu nhiên
— `trend` mô tả bối cảnh, CHƯA có bằng chứng nó dự báo hướng; phép đo ở mục 5 phải cho thấy điều đó đúng hay sai trên lệnh thật.

Cột bối cảnh (viết cho BUY; sell đối xứng):

- `in_rg` : tại j có range Active hoặc Pending (`rg_busy`) ⇒ **đang trong range**. Kèm `rg_pos`. `in_rg5`: cùng nghĩa với Range Box M5.
- `brk_rt` (**phá range rồi retest**): `lb_id[j] ≥ 0`, `lb_side[j] = +1`, `j ≥ lb_conf[j]`, chưa `lb_back[j]`, `lo_c ≤ lb_edge + rg_tol`
  (cụm đã chạm lại cạnh vừa phá) và `c[j] > lb_edge`.
  `brk_fail` : có lần phá còn giữ nhưng `lb_back[j]` đã bật (phá vỡ thất bại) — chỉ để đo. `brk_rt5` / `brk_fail5`: với Range Box M5.
  `brk_age` = số nến từ `lb_conf` tới j; `brk_ext` = (high cao nhất từ `lb_j` tới j − `lb_edge`) / (chiều cao range) — giá đã chạy xa cạnh bao nhiêu trước khi retest.
- `tr` = `trend[j]` của cấu trúc giao dịch; `n_brk`; `brk_kind`.
  `pb` (**nhịp hồi**): `tr = +1` và `weak[j]` có (đã có đỉnh được xác nhận sau lần phá gần nhất, tức giá đã hồi ≥ K · mbr) và
  `lo_c > strong[j]`. `pb_depth` = (`weak` − `lo_c`) / (`weak` − `strong`). `pb_low` = cụm chứa low thấp nhất kể từ nến của `weak`.
  `ctx_trend` (**xu hướng — nhịp hồi**) = `pb` và `n_brk ≥ 2`; `ctx_rev` (**vừa đảo chiều — nhịp hồi đầu**) = `pb` và `n_brk = 1` và
  lần phá gần nhất là CHoCH.
  `no_pb` : `tr = +1` nhưng chưa có nhịp hồi (chỉ để đo); `counter` : `tr = −1` (ngược cấu trúc).
- `big` = `trend[j]` của cấu trúc lớn (thuận / ngược / chưa rõ) — chỉ để đo, chưa là cửa.
- `at_zone` : `vung.zone_at` cho `z_id ≥ 0`; kèm `z_label`, `z_pierce`, `z_in`.
- **Bối cảnh chính** `ctx` (một giá trị, theo thứ tự ưu tiên): `'range'` nếu `in_rg` (KHÔNG vào) → `'pha_range'` nếu `brk_rt` →
  `'xu_huong'` nếu `ctx_trend` → `'dao_chieu'` nếu `ctx_rev` → `'zone'` nếu `at_zone` → `'khac'` (KHÔNG vào).
  Lệnh của bản 6 = tín hiệu mục 3 có `ctx` ∈ {pha_range, xu_huong, dao_chieu, zone}. Cột `hop_luu` = số bối cảnh cùng đạt
  (trong bốn loại `brk_rt`, `ctx_trend`, `ctx_rev`, `at_zone`). Cột `ctx_ten` = tên tiếng Việt để hiện cho người học
  ("Phá range rồi retest", "Xu hướng — nhịp hồi", "Vừa đảo chiều — nhịp hồi đầu", "Tại zone", "Đang trong range", "Không có bối cảnh").
  (`at_zone` trong lúc `in_rg`: không vào, nhưng đo riêng.)

## 5. Đo (giai đoạn học; mỗi dòng như `rv.line` trong `r19_ban5.py`: n, lệnh/ngày, SL trung vị, thắng kịch bản xấu, hoà vốn, R,
hai nửa, khoảng 90 %, tài khoản 10.000 $)

Chia việc: agent D1 (`v6.py`) đo các mục 0, 1, 4 (phần tín hiệu), 5 → `r21_tin_hieu.py` → `out/ban6_tin_hieu.txt`.
Agent D2 (`bc.py`) đo các mục 2, 3 TRÊN LỆNH BẢN 5 (`v5.trades(D, v5.signals(D, P, m))`, 5.475 lệnh — có sẵn ngay) →
`r21_boi_canh.py` → `out/boi_canh_ban5.txt`; script nhận tham số để sau này chạy lại trên lệnh bản 6. Bản ghép cuối (tín hiệu bản 6
+ bối cảnh) → `r22_ban6.py` → `out/ban6_do.txt` do Fable giao sau.

0. Bản 5 → tín hiệu bản 6 chưa lọc bối cảnh → bản 6 (có bối cảnh).
1. Tín hiệu bản 6 chưa lọc bối cảnh, theo từng loại bằng chứng (đếm trùng và không trùng); riêng nhóm không trap: so với cùng nhóm ở
   bản 5.
2. Theo bối cảnh chính (cả hai nhóm KHÔNG vào: `range`, `khac`) × (có bóng trap / không); theo từng cờ không loại trừ (`in_rg`,
   `brk_rt`, `brk_fail`, `ctx_trend`, `ctx_rev`, `no_pb`, `counter`, `at_zone`, `big` thuận / ngược, `hop_luu` ≥ 2).
3. Trong bản 6: theo `pb_depth` (0–0,25 / 0,25–0,5 / 0,5–0,75 / 0,75–1), `pb_low`, `n_brk` (2 / 3 / 4+), `rg_pos` (với nhóm range),
   `z_pierce`, `z_in`, phiên Á / Âu / Mỹ, buy / sell, tháng.
4. Đổi ngược từng cửa một (bỏ cửa râu; `G_O` 2 / 5; bỏ cửa bóng cho nhóm không trap; bỏ lọc bối cảnh từng loại).
5. Bảng tái hiện ca kiểm 3.5 theo lưới `K_MICRO` × `REF_BACK` × `M_DIV` × `D2` (chỉ đúng / sai từng ca, KHÔNG kèm tỉ lệ thắng).

## 6. Chốt sau pha 2 (Fable, 2026-12-28) và việc ghép — `r22_ban6.py` → `out/ban6_do.txt` (agent D1)

Đã có: `out/ban6_tin_hieu.txt` (tín hiệu bản 6 chưa lọc bối cảnh: 3.268 lệnh, thắng 33,0 %, hoà vốn 34,6 %; nhóm không trap 28,9 %)
và `out/boi_canh_ban5.txt` (bối cảnh áp lên lệnh bản 5: bốn bối cảnh được vào 30,9 %, phần bị loại 32,5 %). Chưa có lợi thế.

Quyết định (chọn theo việc tái hiện nhận xét của người học, KHÔNG theo tỉ lệ thắng):

1. `K_MICRO = 2`, `REF_BACK = 1`, `M_DIV = 1`, `D2 = 2` (đạt ca 1, 2, 3 mà không phải lùi đỉnh).
2. Đơn vị biên độ của ĐỈNH ĐÁY NHỎ (chỉ cho phân kỳ): thêm tham số `mbr_n` (số nến lấy trung vị; mặc định dự kiến 20; lưới {20, 30, 100})
   vì trung vị 100 nến phản ứng chậm lúc biên độ bung ở giờ mở cửa Mỹ (ca 4: hai đáy 20:44 – 20:58). Chọn `mbr_n` nhỏ nhất trong lưới tái
   hiện được nhiều ca kiểm 3.5 nhất; hoà thì giữ 100. Cấu trúc giao dịch (K = 3) KHÔNG đổi đơn vị.
3. `nf` (số bằng chứng thất bại) của MỌI lệnh đếm cả bằng chứng đi kèm KHÔNG cần bóng: phân kỳ (điều kiện giá / CVD đúng tại nến xác
   nhận), kiệt sức (nến kiệt sức nằm trong cụm), hấp thụ (≥ 3 bóng thua thuộc ≥ 3 nến trong 5 nến trước mà nến xác nhận đã đóng vượt).
   Cửa bóng (luật 2) chỉ là điều kiện để loại KHÔNG phải trap tự ra lệnh.
4. Bối cảnh "phá range rồi retest" dùng bản chặt: cú chạm lại cạnh phải xảy ra SAU nến xác nhận phá (`brk_rt_sau` của `bc.py`). Cho
   phép sửa `bc.py` tối thiểu để `ctx` dùng bản chặt (tham số, mặc định chặt) + cập nhật test của nó.
5. Luật 2 giữ nguyên dù làm mất ba lệnh người học chấm "Vào đúng" ở bản 5 (53, 57, 68) — báo người học.

Giả thuyết GHI TRƯỚC khi đo bản ghép (mỗi cái chỉ đo, in riêng, không tự động thành luật):

- H1 "đủ chỗ tới đích": lệnh `xu_huong` / `dao_chieu` mà đích (2 × stop-loss) nằm TRƯỚC `weak` (chưa cần phá đỉnh / đáy cũ) so với đích
  nằm sau `weak`.
- H2 "thuận cấu trúc, chưa có nhịp hồi" (`no_pb`): trên lệnh bản 5 thắng 37,0 % (473 lệnh, hai nửa 37,4 / 36,5) — thấy SAU khi đo nên
  chỉ là giả thuyết; đo lại trên tín hiệu bản 6 (mẫu trùng phần lớn ⇒ không phải kiểm độc lập).
- H3 "sát zone": `at_zone` với `z_dist ≤ 5` điểm (bản 5: 38,6 %, 132 lệnh).
- H4 phiên: Á / Âu / Mỹ (tín hiệu bản 6: 35,5 / 33,0 / 28,6 %).
- H5 "bóng trap + bối cảnh": lệnh có bóng trap trong từng bối cảnh so với ngoài bối cảnh (bản 5: ngoài 34,9 %, trong 31,7 %).

`r22_ban6.py` in: (0) bản 5 → tín hiệu bản 6 → bản 6 có bối cảnh; (1) theo bối cảnh chính × (trap / không trap), kèm đối chứng "nến
`cf6` bất kỳ" và "nến xác nhận bất kỳ" trong cùng bối cảnh; (2) theo cờ; (3) các lát của mục 5.3; (4) H1 – H5; (5) mổ stop-loss:
với các lệnh thua của từng bối cảnh, bảng phân loại của `r1_mo_sl.post_mortem` (quét stop rồi đi tới đích cũ / sai hướng / đi ngang
quanh stop…) + khoảng đi thuận lớn nhất trước khi thua (MFE theo R: < 0,5 / 0,5–1 / 1–1,5 / ≥ 1,5); (6) danh sách 40 lệnh để Fable
soi chart: mỗi bối cảnh được vào 10 lệnh (5 thua "quét stop rồi tới đích", 5 thua "sai hướng"), ghi số thứ tự lệnh trên trang review.

## 7. Vòng cải tiến 1 (Fable, 2026-12-28) — sau khi đo bản ghép và soi 11 chart lệnh thua

Kết quả bản ghép (`out/ban6_do.txt`, commit 7a081c3): bốn bối cảnh được vào 887 lệnh thắng 29,3 %, phần bị loại 34,7 %; không
nhóm nào đủ ba dấu trừ `no_pb` (H2). Soi chart 11 lệnh thua (342, 1546, 2790, 726, 1600, 2713, 897, 906, 1827, 1823, 2184) thấy:

- (c1) Range Box M1 quá vụn: một vùng đi ngang mà mắt người coi là MỘT range bị cắt thành nhiều hộp nhỏ lồng nhau (342, 1546, 2790);
  "phá range" của hộp nhỏ không phải cú phá có nghĩa.
- (c2) Chế độ P giữ hướng cũ quá lâu khi giá bò chậm ngược lại mà không tạo đỉnh đáy ≥ K · mbr (1827: "uptrend" trong lúc giá giảm đều
  80 phút; 1600: "downtrend" trong lúc giá đã hồi 71 % bằng một nhịp tăng 58 nến).
- (c3) "Tại zone" không xét phía: lệnh buy ngay mép DƯỚI một zone nằm chắn phía trên (1823).
- (c4) 6 / 11 lệnh chạm stop-loss ngay phút vào lệnh hoặc 1 phút sau (342, 1600, 2713, 906, 1827, 2184).
- (c5) 906 vào 9 phút sau giờ mở cửa Mỹ, giữa cú đảo chiều chữ V.

### 7.1 Thay đổi THUẬT TOÁN (mặc định mới)

**A. Giờ cấm — luật người học bổ sung 2026-12-28:** "tránh lệnh theo khung mở cửa và tin tức; nếu có lệnh thì đóng trước lúc ra
tin / mở cửa phiên; chỉ vào lệnh sau 15 phút tin / mở cửa phiên". File mới `gio.py`:

- Mốc (giờ New York, tính theo `mod_ny` của nến; kiểm tra lại `mod_ny` là phút mở nến, đã tính giờ mùa hè):
  mở cửa phiên Á 18:00, phiên Âu 03:00, phiên Mỹ 09:30 (đúng ranh phiên đang dùng trong `r21_tin_hieu.SES`);
  tin: repo KHÔNG có lịch tin của giai đoạn học (và không được tải) ⇒ mặc định chặn theo GIỜ CỐ ĐỊNH 08:30 và 10:00 mỗi ngày.
  Nếu có file `lich_tin.csv` (cột `ngay` YYYY-MM-DD theo lịch New York, `gio_ny` HH:MM, `ten`) với ≥ 1 dòng thì mốc tin lấy từ file,
  bỏ giờ cố định. Ghi định dạng này trong docstring; KHÔNG tạo file mẫu.
- Làm việc trên trục "phút kể từ 18:00" `u = (mod_ny − 1080) mod 1440` trong từng phiên. Nến của mốc T = nến đầu tiên trong phiên có
  `u ≥ uT`.
- KHÔNG vào lệnh khi nến VÀO (nến kế nến xác nhận) có `uT ≤ u < uT + SAU` với bất kỳ mốc nào; `SAU = 15`. Tham số `TRUOC` (số phút
  trước mốc cũng không vào), mặc định 0.
- Lệnh đang mở: nến giữ cuối cùng = nến cuối có `u < uT` của mốc kế tiếp sau nến vào. Tới hết nến đó chưa chạm stop-loss / đích thì
  thoát ở giá ĐÓNG của nến đó (trừ phí), tính như lệnh "hết giờ" (`res = 4`, R dở dang), thêm cột `dong_som` (bool) và `moc_ten`.
- `v6.trades6` / `v6.bang_review` / `v6.ban6` áp luật này mặc định; có tham số tắt (`gio=False`) để so. Không sửa `../engine/`;
  `trap.py` chỉ được thêm tham số tuỳ chọn không đổi hành vi cũ. Test: mốc đúng nến (kể cả phiên thiếu nến, ngày đổi giờ mùa hè), lệnh
  vào trong 15 phút bị chặn, lệnh qua mốc bị đóng đúng giá, lệnh chạm đích trước mốc không đổi, `gio=False` cho đúng số cũ.

**B. `mbr_n = 30`** cho đỉnh đáy nhỏ của phân kỳ (20 và 30 cùng đạt ca 1–4; 30 không sinh "phân kỳ kiểu hai với đỉnh 02:00" tại cụm
02:22 – 02:29 mà người học đã bảo chưa phải phân kỳ). Chọn theo ca kiểm, không theo tỉ lệ thắng.

**C. Zone phải nằm SAU LƯNG lệnh (c3):** `bc.context` thêm `z_mid_ok` = buy: `c[j] ≥ (z_lo + z_hi) / 2`; sell: `c[j] ≤` giữa zone.
Bối cảnh `'zone'` cần `at_zone & z_mid_ok`. Thêm cột đo `z_den` = phía giá đi tới zone: `'tren'` nếu close cao nhất của 20 nến trước
cụm (cùng phiên) > `z_hi`, `'duoi'` nếu close thấp nhất < `z_lo`, cả hai ⇒ lấy phía của nến gần cụm hơn, không có ⇒ `'trong'`.

Bối cảnh range / cấu trúc CHƯA đổi ở vòng này (c1, c2 chỉ đo, mục 7.2), để mỗi vòng tách được tác dụng của từng thay đổi.

### 7.2 Chỉ ĐO (ghi trước, không tự thành luật) — `r23_vong1.py` → `out/ban6_vong1.txt`

- G0 Tác dụng của từng thay đổi A / B / C: bản 7a081c3 → +B → +B+C → +A (mặc định mới), trên "mọi tín hiệu" và "lệnh bản 6".
  Riêng A: không luật / chỉ ba mốc mở cửa / mở cửa + tin giờ cố định (mặc định) / thêm `TRUOC = 5`; số lệnh bị chặn, số lệnh bị đóng
  sớm, và tỉ lệ thắng (chấm kiểu cũ) của chính các lệnh bị chặn / bị đóng sớm — để biết luật bỏ đi lệnh tốt hay xấu.
- G1 (c1, c2) Thang đo bối cảnh: `bc.context` với (`rg_tf`, `K_T`) ∈ {(1, 3) hiện hành, (5, 3), (1, 6), (5, 6)}: sáu bối cảnh chính +
  "cả bốn được vào" + đối chứng nến `cf6` bất kỳ.
- H2' `no_pb` đo lại dưới luật mới (mọi tín hiệu / có trap / không trap / trong range / ngoài range).
- H6 (c2) Tuổi nhịp hồi: `pb_bars` = số nến từ nến của `weak` tới j: ≤ 15 / 15–30 / 30–60 / > 60; `brk_tuoi` = số nến từ lần BOS /
  CHoCH gần nhất tới j: ≤ 30 / 30–60 / 60–120 / > 120. Giả thuyết: nhịp hồi kéo dài > 60 nến xấu hơn.
- H7 Stop-loss so với biên độ: `s / mbr[j]`: < 1 / 1–1,5 / 1,5–2,5 / > 2,5. Giả thuyết: stop-loss < 1 mbr nằm trong nhiễu.
- H8 (c4) Vào bằng limit thay vì market: sau nến xác nhận j đặt buy limit tại giữa nến xác nhận `(h[j] + l[j]) / 2`, chờ tối đa 3 nến
  (j + 1 .. j + 3), không khớp thì bỏ. Stop-loss giữ nguyên (cách giá limit < 2 điểm thì bỏ), đích = 2 lần khoảng stop-loss mới.
  Kịch bản xấu: nến khớp mà low ≤ stop-loss ⇒ thua; nến khớp không được tính chạm đích. Áp luật giờ cấm (không đặt / huỷ ở mốc).
  In: tỉ lệ khớp; n, thắng, R, hai nửa của lệnh limit; lệnh market của ĐÚNG tập khớp và của tập không khớp. Tự viết trong r23, không
  sửa bộ chấm chung.
- G2 Thời gian tới lúc chạm stop-loss của lệnh thua: ngay nến vào / nến kế / 2–3 nến / 4–10 / > 10; theo bối cảnh và đối chứng `cf6`.
- G3 Danh sách soi chart mới (số thứ tự trên trang review SAU khi dựng lại): mỗi bối cảnh được vào 4 lệnh thua chạm stop ≤ 1 nến, 4
  lệnh thua khác, 4 lệnh thắng; bốc ngẫu nhiên, seed cố định.

Chạy lại `r22_ban6.py` (bảng chính theo mặc định mới) và giữ nguyên định dạng. Tiêu chí như cũ: vượt hoà vốn cả hai nửa VÀ cận dưới
khoảng 90 % của R > 0 mới gọi là "có dấu hiệu"; đếm tổng số dòng đã in để biết bao nhiêu dòng đạt do may.

## 8. Vòng cải tiến 2 (Fable, 2026-12-28) — sau `out/ban6_vong1.txt`

Vòng 1 cho thấy (giai đoạn học): A / B / C không đổi được kết quả (lệnh bản 6: 739 lệnh, thắng 28,0 %, R −0,133); Range Box M5 không
giúp; K = 6 đỡ xấu hơn K = 3 nhưng lệnh trong bối cảnh vẫn không hơn lệnh ngoài; H6, H7, H8 không ủng hộ. Ba bối cảnh "phá range rồi
retest", "xu hướng — nhịp hồi", "vừa đảo chiều — nhịp hồi đầu" thua ở mọi thang đo. Hai nhóm còn dương: "tại zone" sau khi xét phía
(128 lệnh, R +0,133, cận dưới còn âm) và `no_pb` (280 lệnh, 38,6 %, R +0,216, hai nửa 38,8 / 38,3, khoảng 90 % +0,07..+0,37).

`no_pb` là nhóm tốt nhất chọn ra SAU khi đã in khoảng 500 dòng số đo trên cùng 65 phiên ⇒ mức +2,4 độ lệch chuẩn của nó hoàn toàn
có thể do may. Nó chỉ được coi là giả thuyết cho tới khi chấm một lần trên dữ liệu chưa xem (giai đoạn 2 — chờ người học cho phép).

**Thay đổi vòng 2 — thêm bối cảnh thứ năm `'pha_ct'` = "Vừa phá cấu trúc — chưa hồi":** lệnh thuận hướng cấu trúc giao dịch
(`tr = side`) khi sau lần BOS / CHoCH gần nhất giá CHƯA hồi đủ K · mbr (chưa có `weak`) — đúng cột `no_pb` hiện có. Căn cứ luật: câu
cuối luật 4 của người học ("phá cấu trúc, đảo chiều ⇒ lại dùng các setup để entry"). Thứ tự ưu tiên của `ctx`:
`range` → `pha_range` → `xu_huong` → `dao_chieu` → `pha_ct` → `zone` → `khac`. `bc.VAO` (bốn bối cảnh gốc) GIỮ NGUYÊN; thêm
`bc.VAO5 = VAO + ('pha_ct',)`. `hop_luu` không đổi. Tên hiển thị: "Vừa phá cấu trúc — chưa hồi".

`r22_ban6.py` thêm: dòng "BẢN 6 + bối cảnh thứ năm" (và bản một vị thế một lúc) ở bảng (0); khối `pha_ct` ở bảng (1) kèm hai đối
chứng; mục mới (8) mô tả `pha_ct` (chỉ để người học hiểu nhóm này, không chọn lát nào làm luật): sau CHoCH / sau BOS; số nến từ lần
phá tới j: ≤ 10 / 10–30 / > 30; có trap / không; phiên Á / Âu / Mỹ; từng tháng; buy / sell; mổ stop-loss + thời gian tới lúc chạm
stop như G2. Cập nhật test của `bc.py`.

### 8.1 Vòng 3 (sửa lỗi nhỏ thấy khi soi chart trang mới)

Lệnh 2259 (sell) được xếp "Tại zone" dù giá đóng nến xác nhận cách zone 70,25 điểm và stop-loss (52,75 điểm) còn chưa tới zone: cụm
nến chỉ chạm zone bằng một râu rồi giá chạy xa. Sửa: bối cảnh `'zone'` cần thêm `z_gan` = `z_dist ≤ s0` (khoảng từ giá đóng nến xác
nhận tới mép gần của zone không lớn hơn khoảng stop-loss tính từ giá đóng ⇒ stop-loss nằm trong hoặc sau zone, zone thật sự che lưng
lệnh). Lệnh đóng cửa trong zone có `z_dist = 0` nên luôn đạt. Chọn theo logic, không theo kết quả. `hop_luu` dùng cùng điều kiện.

### 8.2 Người học sửa luật giờ (2026-12-28, sau báo cáo vòng 3)

"Chỉ cần mở cửa phiên Mỹ thôi, phiên Âu không cần khoá" ⇒ `gio.MO_CUA` chỉ còn mốc 09:30 New York; bỏ mốc 18:00 và 03:00 (mục 7.1 A
ghi ba mốc là bản đầu; `r23_vong1.py` ghim `gio.BA_MOC` để giữ nguyên `out/ban6_vong1.txt`). Mốc tin giữ nguyên. Kết quả: thêm 72
lệnh (thắng 30,6 %, R −0,12); bản 6 bốn bối cảnh 728 lệnh, R −0,136; bối cảnh thứ năm 199 lệnh, R +0,154 (khoảng 90 % −0,02..+0,33).

### 8.3 Vòng 4 — người học review bối cảnh và tín hiệu (2026-12-28)

Thay các chỗ trái ngược ở trên: tại zone không cần `z_mid_ok`; `cf6` nhận bóng chạm thân hoặc chuỗi mất cân bằng của phe thắng; stop-loss < 30 điểm; giờ tin = mở cửa phiên
Mỹ + tin đỏ USD Forex Factory (`lich_tin.csv`), không còn giờ cố định. `v6.luat_cu()` trả lại luật cũ cho r21 / r23. Số đo: KET-QUA.md mục 4i.

### 8.4 Vòng 5 — gộp còn ba bối cảnh (2026-12-28)

Được vào: `pha_range`, `thuan_ct` (= `pb` hoặc `no_pb`), `zone` (`bc.VAO3`, cột `nhom`); `ct_hoi` và `ct_pha` chỉ là nhãn phụ. Cột `ctx` bảy loại giữ lại để đo.
Zone: `vung.ZONE` dựng bằng `dung_zone.py` từ SessionZones hiện tại; `vung.ZONE_CU` chỉ cho r21 / r23. Số đo: KET-QUA.md mục 4j.

### 8.5 Range đẹp (2026-12-29)

Người học: chỉ vẽ range khi "thực sự là range đẹp và rõ ràng, không bị nhiễu động hay chồng chéo nhau"; 18/06 18:41 → 20:27 là nhịp tăng, không được có range.
Range M1 của bối cảnh và trang review = `vung.range_m1(D)` = `range_dep.py` (luật đầy đủ ở đầu file): ≥ 30 nến đi ngang, ≥ 5 lượt chạm luân phiên hai cạnh,
mỗi cạnh ≥ 2 lượt, dài ≥ 12 nến cho mỗi 1 lần biên độ nến trung bình của chiều cao, lần chạm cuối không nới biên, nến xác nhận đóng ở nửa giữa hộp, không vắt qua
mở cửa phiên Mỹ, mỗi lúc một range. Thay cho Range Box ở mục 2.1 / 4 trên khung M1; Range Box M5 giữ nguyên để đo. `vung.RANGE_M1 = 'cu'` (r21, r23) trả về range cũ.
Ngưỡng chọn theo hình dáng, không theo lãi lỗ. Số đo: KET-QUA.md mục 4k.

## 9. Luật của người học (2026-12-28) — nguyên văn rút gọn

1. Trap thì không cần nến xác nhận nổ bóng.
2. Các trường hợp thất bại còn lại: phe thắng bắt buộc có bóng nổ trong thân nến (ví dụ: phe thất bại kiệt sức; phe thắng: nến delta
   thuận + bóng nổ).
3. Đánh theo cấu trúc thị trường và range. Thị trường có hai trạng thái: đi ngang theo range / đi theo xu hướng. Range đã có Range
   Box. Cấu trúc thị trường: đỉnh đáy HH – HL, LH – LL; BOS, CHoCH.
4. Đang range: quan sát, chưa vào. Break range rồi retest, xuất hiện trap / kiệt sức… rồi có nến xác nhận thuận chiều break ⇒ entry.
   Break rồi vào lại nhanh trong range ⇒ fail break, không entry. Đang có xu hướng rõ: đợi nhịp hồi, có tín hiệu một bên thua + một bên
   thắng ⇒ entry. Phá cấu trúc, đảo chiều ⇒ lại dùng các setup để entry.
5. Entry tại các zone của SessionZones: giá tại zone (nằm trong, hoặc phá qua rồi quay lại zone) + tín hiệu rõ một bên thắng, một bên
   thua ⇒ entry.
