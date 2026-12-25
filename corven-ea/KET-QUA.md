# corven-ea — kết quả đo (2026-12-25)

**Câu hỏi:** dùng bias, zone và setup trong tài liệu "Đọc dòng lệnh cho người mới" (Footprint by Crow, bản 12/2026)
để làm bot scalping thắng 60–80 % ở R:R 1:2 được không?

**Trả lời:** không. Trên dữ liệu đang có, không mảnh nào của tài liệu — đứng riêng hay ghép lại — đẩy tỉ lệ chạm đích
1:2 lên quá mức vào lệnh ngẫu nhiên (31–34 %). Vì vậy **chưa viết EA**: chưa có luật nào đủ tư cách thành tín hiệu.

## 1. Mốc để so

- Vào lệnh ngẫu nhiên, stop cỡ scalping, đích 2R, đã trừ phí (GC 0,2 USD, NQ 0,5 điểm mỗi lệnh): chạm đích **31–34 %**.
- Không có lợi thế thì tỉ lệ chạm đích = 1 / (1 + R:R): 1:1 → 50 %, 1:1,5 → 40 %, 1:2 → 33 %, 1:3 → 25 %.
  Thắng 60–80 % mà không có lợi thế chỉ có ở R:R khoảng 1:0,25 đến 1:0,65 — và khi đó phí ăn hết.
- Thắng 60 % ở 1:2 nghĩa là mỗi lệnh lãi trung bình +0,8R. Ba lệnh một ngày là khoảng +600R một năm.
  Để so: 40 % ở 1:2 đã là +0,2R mỗi lệnh.

## 2. Dữ liệu và cách chia

| Mã | Dữ liệu M1 có footprint | Giai đoạn học | Giai đoạn kiểm | Niêm phong |
|---|---|---|---|---|
| GC | 08/2024 → 11/2026, 589 phiên | 08/2024 → 02/2026 (409 phiên) | 03 → 06/2026 (86 phiên) | từ 07/2026 (94 phiên) |
| NQ | 06 → 12/2026, 105 phiên | 06 → 18/10/2026 (65 phiên) | — | từ 19/10/2026 (40 phiên) |

- Mọi luật được tìm và sửa trên giai đoạn học. Giai đoạn kiểm chỉ nhìn một lần cho danh sách đã đóng băng.
- **Giai đoạn niêm phong chưa mở** (riêng mô hình thăm dò ở vòng 0 có chạy qua toàn bộ GC ở mức tổng hợp, không chỉnh luật
  nào theo nó). Giữ nguyên để kiểm mù ý tưởng mới sau này.
- Lệnh: tín hiệu biết lúc đóng nến M1 → vào ở giá mở nến kế. Stop sau cực trị của tín hiệu + đệm (GC 0,6 USD, NQ 3 điểm).
  Nến chạm cả stop lẫn đích tính là stop. Đóng lệnh cuối phiên.
- `U` trong các bảng = biên độ trung bình nến M30 của 5 phiên trước (thước đo "một nhịp" của thị trường lúc đó).

## 3. Các vòng đo

### Vòng 0 — vào lệnh ở mọi nến M1
- Chạm đích 31–34 % với mọi cỡ stop scalping, R trung bình −0,04 đến −0,16 (stop càng hẹp phí càng nặng).
- Mô hình cây học 84 biến (đà giá, VWAP, đỉnh đáy phiên, delta, CVD, footprint), kiểm tiến dần theo thời gian trên GC:
  nhóm 1 % tốt nhất chạm đích 46 / 40 / 36 / 37 / 25 % (buy) và 34 / 39 / 24 / 47 / 47 % (sell) qua 5 quãng thời gian —
  không quãng nào tới 50 %, và không ổn định.

### Vòng 1 — sáu loại tín hiệu của tài liệu (GC, giai đoạn học, R:R 1:2)

"Đối chứng" = vào cùng phía, cùng khoảng stop, ở một phút ngẫu nhiên trong 60 phút sau tín hiệu.

| Tín hiệu | Khung | Số lệnh | Chạm đích | R trung bình | Đối chứng chạm đích |
|---|---|---|---|---|---|
| Phân kỳ CVD + nến xác nhận | M1 | 10 038 | 31,6 % | −0,09 | 30,8 % |
| | M3 | 3 426 | 29,0 % | −0,06 | 27,2 % |
| | M5 | 2 045 | 27,8 % | −0,02 | 26,0 % |
| | M15 | 636 | 16,8 % (31,1 % nếu giữ qua phiên) | −0,08 | 16,0 % |
| Hấp thụ rồi test lại | M1 | 1 465 | 32,2 % | −0,10 | 31,7 % |
| | M5 | 69 | 39,1 % | +0,22 (khoảng tin cậy −0,07 … +0,50) | 35,5 % |
| Kiệt sức | M1 | 510 | 30,0 % | −0,10 | 30,9 % |
| | M5 | 128 | 27,3 % | +0,13 (−0,06 … +0,34) | 26,8 % |
| Phá vỡ thất bại | M5 | 7 245 | 30,8 % | −0,09 | 30,0 % |
| | M15 | 2 115 | 28,2 % | −0,07 | 27,0 % |
| Ô POC lệch hẳn một bên | M1 | 6 598 | 32,7 % | −0,15 | 31,6 % |
| Test lại chuỗi mất cân bằng | M1 | 10 260 | 32,1 % | −0,24 | 31,4 % |
| | M5 | 2 847 | 32,2 % | −0,12 | 32,0 % |

NQ (61 phiên) cho cùng bức tranh: các loại có từ 30 lệnh trở lên chạm đích 21–32 %, không loại nào hơn đối chứng quá 3,5 điểm phần trăm.

**Thêm bias** (gộp mọi tín hiệu, GC): thuận xu hướng cấu trúc M5 / M15 / H1 / H4 chạm đích 31–32 %, ngược xu hướng 30–31 %.

**Thêm zone** (cực trị của tín hiệu nằm trong Order Block): 28,5–30,5 %, so với 31,2–31,6 % khi không ở trong vùng.
Lần chạm đầu của Order Block H1: 32,4 % (744 lệnh), R +0,05, khoảng tin cậy −0,09 … +0,20.

**Thêm mức giá** (VAH / VAL / POC phiên trước, phiên trước nữa, tuần trước; VWAP và ±1σ, ±2σ; đỉnh đáy phiên trước,
qua đêm, IB…): 27 loại mức, kiểu "quét rồi lấy lại" hoặc "cực trị nằm sát mức" — 22–35 %.

### Setup 7 đúng như tài liệu (GC, giữ lệnh tới khi chạm đích hoặc stop)

| | Số lệnh | Chạm đích 1:2 | Chạm đích 1:1,5 |
|---|---|---|---|
| Phân kỳ M15, mọi chỗ | 636 | 31,1 % | 38,8 % |
| Phân kỳ M15 trong Order Block H1 | 213 | 27,2 % | 37,6 % |
| Phân kỳ M15 trong Order Block H1 + xu hướng H1 thuận | 87 | 26,4 % | 32,2 % |
| Phân kỳ M5 trong Order Block H1 + xu hướng H1 thuận | 238 | 32,4 % | 41,6 % |

Tài liệu ghi 44 % và 55 % ở 1:1,5 trên BTC (81 và 38 lệnh); hoà vốn ở 1:1,5 là 40 %. Trên GC không lặp lại được.
NQ chỉ có 14 lệnh M15 đủ điều kiện (6 thắng) — quá ít để nói gì.

### Trần của "tín hiệu × bối cảnh"
Mô hình cây được dùng tuỳ ý 179 biến bias / zone / mức giá / footprint của từng lệnh, kiểm tiến dần theo thời gian:
nhóm 5 % lệnh nó chấm cao nhất chạm đích **34,7 %** trên GC (1 638 lệnh) và 36,4 % trên NQ (184 lệnh); nhóm 1 % là 32,3 %.

### Vòng 2 — săn luật có hệ thống rồi kiểm ngoài mẫu (GC)
- Quét 1 454 luật dạng "tín hiệu + 1 hoặc 2 điều kiện" trên giai đoạn học. 16 luật đẹp nhất: 37–45 %, R +0,17 … +0,40.
- Đóng băng đúng 16 luật đó ([rules_GC.json](research/rules_GC.json)), chấm trên giai đoạn kiểm: **30,6 %, R −0,03**.
  Luật đẹp nhất (lần chạm đầu Order Block H1 + vừa CHoCH H1 thuận): 44,7 % → 35,7 % (28 lệnh).
- Tức là 45 % trên giai đoạn học là do chọn cái đẹp nhất trong 1 454 lần thử, không phải lợi thế.

### Vòng 3 — mổ lệnh thua (GC, giai đoạn học)

| | Tín hiệu của tài liệu | Lệnh ngẫu nhiên |
|---|---|---|
| Chạm đích ở 1:1 / 1:1,5 / 1:2 / 1:3 | 48,0 / 37,8 / 31,1 / 22,3 % | 50 / 40 / 33 / 25 % (chưa trừ phí) |
| Lệnh thua từng lãi ≥ 1R trước khi chạm stop | 22 % | 24 % |
| Bị chạm stop rồi giá mới tới đích cũ trong phiên | 65 % | 64 % |

Lệnh thua của các setup giống hệt lệnh thua của vào lệnh ngẫu nhiên: không có kiểu thua riêng nào để sửa
(không phải "stop đặt sát quá", không phải "vào sớm quá").

### Đòn bẩy duy nhất có tín hiệu: bias + stop rộng (không còn là scalping)
Buy GC khi giá đã vượt đỉnh phiên trước hơn 0,74U, stop 1,2U, đích 2,4U:
giai đoạn học 44,0 %, R +0,31 → giai đoạn kiểm **29,0 %, R −0,14**.
Cùng lúc đó "buy bất kỳ lúc nào" đi từ 37,3 % xuống 29,0 %, "sell bất kỳ lúc nào" từ 30,8 % lên 40,7 %.
Thứ đo được là vàng tăng suốt 2024–2025 rồi đổi chiều, không phải lợi thế của luật.

## 4. Sai lầm của chính đợt đo này (đã sửa)

1. **Đối chứng lệch.** Bản đầu lấy lệnh đối chứng cả trước lẫn sau tín hiệu. Lệnh đối chứng đứng trước một tín hiệu đảo chiều
   thì "biết trước" giá sắp chạy tới chỗ sinh tín hiệu, nên thua nặng (phá vỡ thất bại M5: −0,65R trước, −0,08R sau),
   làm tín hiệu trông hơn ngẫu nhiên 5–9 điểm phần trăm. Chỉ lấy đối chứng phía sau thì phần hơn còn 0–2 điểm.
2. **Setup 7 trên M15 bị chấm thiệt.** Đóng lệnh cuối phiên làm 1/3 số lệnh M15 thoát giữa chừng (16,8 %). Chấm lại, giữ tới
   khi chạm đích hoặc stop: 26–31 %.
3. **Bias trông có ích ở vòng 0** (44 %) — kiểm ngoài mẫu mới thấy là xu hướng dài hạn của vàng.

## 5. Chưa đo được

- **Bóng (lệnh lớn) và cấu hình bóng nổ.** Dữ liệu xuất ra là khối lượng Bid / Ask theo từng mức giá của nến M1, không có từng
  lệnh lớn theo thời gian. "Ô POC lệch hẳn một bên" chỉ là bản thay thế thô. Muốn đo phần này cần xuất dữ liệu từng lệnh (tick).
- **Phần đọc bằng mắt.** Các ngưỡng tài liệu không cho số (hấp thụ, kiệt sức…) do Fable chọn, ghi rõ trong [SPEC.md](SPEC.md).
  Người đọc chart giỏi có thể lọc thêm thứ mà code không bắt được; cái đó không kiểm định được bằng cách này.
- NQ mới có 105 phiên; kết luận trên NQ yếu hơn GC.

## 6. Bộ máy để lại

Thử một ý tưởng mới mất vài phút: thêm tín hiệu vào `engine/trig.py` hoặc điều kiện vào `research/an4_search.py`.

```
cd corven-ea/engine   && python -m pytest tests -q          # 162 test
python ctx.py GC NQ   && python trig.py GC NQ                 # bối cảnh + tín hiệu  → %TEMP%/corven_ea
cd ../research        && python build_ev.py GC NQ             # bảng lệnh tổng (tín hiệu × bối cảnh × kết quả)
python an2.py GC      # tín hiệu trần, Setup 7      python an3_gbm.py GC     # trần mô hình
python an4_search.py GC search | valid              python an5_dissect.py GC # mổ lệnh thua
```

- `engine/data.py` lớp dữ liệu và cách chia giai đoạn · `structure.py` đỉnh đáy, BOS / CHoCH, Order Block ·
  `vprofile.py` vùng giá trị · `ctx.py` 157 mảng bối cảnh theo nến M1 · `fp.py` hàng footprint, mất cân bằng chéo ·
  `trig.py` sáu loại tín hiệu · `bt.py` chấm lệnh, đối chứng, lấy mẫu lại theo phiên.
- Cần bộ đệm M1 của `quantower-tpo-suite/research/vung_manh_m5_2026-12-15` (`prep.py`, `prep_gc.py`).
- Mọi mảng đều có test "cắt dữ liệu": cắt ở một điểm bất kỳ thì phần trước đó không đổi, tức không nhìn trước.
