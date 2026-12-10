# Vòng 5 (giai đoạn 3) — đề xuất sửa đổi (Fable, 2026-12-10)

> Theo SPEC-V2 mục 14 (điều kiện mục 13.4–13.5). Dữ liệu học: 2026-09-16 → 12-02, 54 ngày, mốc chia hai nửa 2026-10-23.
> Cấu hình hiện hành: vòng 4, 22 lệnh, +23,6R ([trades.csv](../vong4_full/trades.csv)).
> Fable **không gọi `run()`**. Riêng hai giả thuyết về stop (1 và 2) là loại "quản lý lệnh", nên Fable **có dò lại đường giá từng nến M1** (High, Low, Close) cho từng lệnh để ước lượng kết cục. Đó thực chất là mô phỏng từng lệnh rời, chưa có quản lý vị thế; mọi số ở mục 3 là **ước lượng**, Opus chạy thật mới là số chính thức.
> Khai báo: bảng lệnh có kết cục và số đo của Opus nằm trong đề bài, Fable thấy **trước** khi viết giả thuyết.
> Ảnh đã tự xem: 4 SL nửa sau của bản hiện hành, 2 TP nửa sau (11-16, 12-02), 2 SL của bản gốc (11-09 09:30, 11-18 03:57).

## Kết luận

- **Một đề xuất: stop tính theo giá đóng nến M1** (quản lý lệnh, không có con số). Râu nến chọc qua mức stop thì chưa thoát; nến **đóng** qua mức stop mới thoát. Ước lượng: 3 SL thành TP, thêm 1 lệnh mới thua, Tổng khoảng +23,6R → **+31,4R**, 23 lệnh, hai nửa đều tăng.
- **Đệm stop co giãn theo Z: bỏ.** Viết theo cách duy nhất có lý do cấu trúc (đệm = 0,25 × Z) chỉ cứu 1 lệnh đúng 1 tick, lại biến 1 lệnh TP nửa đầu thành SL. Nửa đầu giảm 3R.
- **Lệnh vào 09:00–09:30: không phải lỗi mã hoá, không đủ lệnh.** Bản hiện hành chỉ có 2 lệnh (1 TP / 1 SL).
- **Dấu footprint dày lên: tìm ra chỗ dày, chưa thành luật.** Phần dày thêm của dấu kiệt sức gần như toàn là loại không gắn với sóng (nhãn `plain`), nhưng lệnh mang nhãn đó đang 2 TP / 1 SL.
- **Bằng chứng mỏng, nói trước:** đề xuất dựa trên 3 lệnh. Trên 77 lệnh của bản gốc, cùng cách thoát đó gần như hoà (+1,9R, nửa đầu còn giảm 4R). Xem mục 3 "Giới hạn".

## 0. Vì sao nửa sau thua nhiều

1. **Ở bản gốc:** 40 lệnh nửa sau, −5,5R. Phần thua nằm gần hết ở 23 lệnh đánh ngược (−8,8R): buy/sell chặn một nhịp giá đang chạy mạnh, hoặc giằng co quanh mốc. Ba luật vòng 1, 2, 4 đã bỏ gần hết nhóm này: bản hiện hành không vào 14/18 lệnh SL mới của bảng Opus.
2. **Ở bản hiện hành:** nửa sau chỉ còn **7 lệnh**, 3 TP / 4 SL, +1,7R. Bốn lệnh thua là ba kiểu khác nhau:
   - 2 lệnh ngày 11-19: **đúng hướng, râu nến chọc qua stop 1,75–2,75 điểm rồi giá chạy tới đích.** Không nến nào đóng qua stop.
   - 11-24 07:20: sell đuổi theo giá **dưới** vùng VAH, stop 58,5 điểm. Giá hồi lên test VAH, vượt stop 8,25 điểm, có nến đóng trên stop, rồi mới sập.
   - 11-30 09:01: vùng yếu. Giá lì 18 phút rồi đi lên 300 điểm. Lệnh sai, không cách đặt stop nào cứu.
3. **Bảy lệnh là quá ít để gọi là "luật hỏng ở nửa sau".** Đổi 2 lệnh 11-19 từ thua thành thắng thì nửa sau đã là +7,7R. Fable không tách được "thị trường đổi" với "ngẫu nhiên của 7 lệnh".
4. **Điều đổi thật trong tháng 11:** nến M1 dài gần gấp đôi (12,4 → 22,5 điểm), trong khi đệm stop vẫn 2 điểm. Râu chọc qua đỉnh/đáy 2–3 điểm trở thành chuyện thường.

## 1. Kiểm bảng mổ SL của Opus

Mười tám dòng mục 2 và nhóm lỗi: khớp với các ảnh Fable xem. Sửa ở mục 3:

| Chỗ | Sửa |
|---|---|
| "11-24 07:20 quét 1,5 điểm" | Sai lệnh. 11-24 vượt stop **8,25 điểm** (0,42 × Z) và có nến đóng trên stop. Con số 1,5 điểm là của [09-29 05:48 buy](../vong0_full/sl/2026-09-29_0548_buy.png) ở nửa đầu. |
| "Cộng lệnh 10-23 09:21 (8,2 điểm)" | Lệnh 10-23 09:21 **không có** trong bản vòng 4 (luật vòng 4 đã loại). Lệnh thứ tư là 09-29 05:48. |
| "5/6 SL về sau chạm mức 2R" | Đúng số đếm, nhưng một trong năm là [10-14 03:01](../vong4_full/sl/2026-10-14_0301_sell.png): giá đi ngược **3,26R** (59 điểm quá stop) rồi mới quay lại. Đó không phải "bị quét". Bị quét thật: **4 lệnh**. |
| "3 lệnh nửa sau bị quét rồi chạy tới 2R" | Còn 2 lệnh sạch (11-19 ×2). 11-24 thuộc loại nến đóng hẳn qua stop. |

Bảng đúng của 6 SL bản hiện hành (đo trên nến M1, tới lúc giá chạm đích 2R cũ hoặc hết phiên):

| Lệnh | Z | Stop (điểm) | Vượt stop tối đa | Tính theo Z | Có nến đóng qua stop? | Sau đó chạm đích 2R? |
|---|---|---|---|---|---|---|
| [09-29 05:48 buy](../vong0_full/sl/2026-09-29_0548_buy.png) | 8,5 | 26,25 | 1,5 | 0,18 | không | có |
| [10-14 03:01 sell](../vong4_full/sl/2026-10-14_0301_sell.png) | 6,0 | 26,0 | 58,75 | 9,8 | có | có (sau khi đi ngược 3,26R) |
| [11-19 06:40 sell](../vong4_full/sl/2026-11-19_0640_sell.png) | 15,75 | 25,5 | 2,75 | 0,17 | không | có |
| [11-19 14:15 buy](../vong0_full/sl/2026-11-19_1415_buy.png) | 15,75 | 42,5 | 1,75 | 0,11 | không | có |
| [11-24 07:20 sell](../vong0_full/sl/2026-11-24_0720_sell.png) | 19,75 | 58,5 | 8,25 | 0,42 | có (đóng quá 0,5 điểm) | có |
| [11-30 09:01 sell](../vong0_full/sl/2026-11-30_0901_sell.png) | 23,75 | 37,75 | 298,75 | 12,6 | có | không |

16 lệnh không thua: đi ngược tối đa 0,81R (10-09 06:53 và 10-16 04:58), tính theo giá đóng nến tối đa 0,77R. Khớp số của Opus.

## 2. Bảng giả thuyết (viết trước khi đếm thêm)

| # | Giả thuyết · cơ chế | Nguồn | Luật một cách viết | Loại | Dự đoán | Đếm / ước lượng | Số phận |
|---|---|---|---|---|---|---|---|
| 1 | **Đệm stop theo biên độ.** Đệm 2 điểm được chọn lúc Z ≈ 8; tháng 11 Z = 13–24. | CORVEN: "đặt gần thì dễ bị quét", "trên đỉnh này một tí". **Không nguồn nào cho con số.** 2 điểm = 1 hàng footprint 8 tick, mà hàng NQ là cố định. | `BUF = max(2, 0,25 × Z)`, làm tròn tick. Lý do con số: 0,25 × Z trung vị nửa đầu (7,75) = 1,94 ≈ 2 điểm, tức giữ đúng tỷ lệ lúc số 2 được chọn | quản lý | cứu 2–3 lệnh; stop dài hơn thì đích xa hơn, có thể mất TP sát nút | Cứu **1** lệnh (11-19 14:15, thoát đúng 1 tick). 11-19 06:40 cần đệm 4,75, luật cho 4,0. 11-24 cần 10,25, luật cho 5,0. **Mất 1 TP:** 10-09 06:53 (đệm 2,25, đích xa thêm 0,5 điểm, giá không tới). Nửa đầu 21,9 → 18,9R, nửa sau 1,7 → 4,7R, Tổng không đổi | **Bỏ**: nửa đầu giảm |
| 2 | **Stop theo giá đóng nến.** Râu chọc qua mốc là quét stop; nến đóng qua mốc mới là phá. | Mục 3 | Thoát khi nến M1 **đóng** qua mức stop, ở giá mở nến kế. Không con số | quản lý | cứu các lệnh bị quét; lệnh thua thật lỗ nhiều hơn 1R một chút | Mục 3 | **Đề xuất 1** |
| 3 | **Lệnh vào 09:00–09:30 là lỗi mã hoá ý "tránh cú mở cửa".** | SPEC-V2 mục 4: lý do bỏ 09:30–09:49 là cổng delta lúc đó quá lỏng, **không phải** tránh biến động. Test 10–11 của spec ghi rõ "09:29 nhận", "lệnh phiên Âu giữ qua 09:30" | Không vào lệnh 09:00–09:29 | lọc | ít lệnh | Bản hiện hành: 2 lệnh, **1 TP / 1 SL** (10-09 09:02 TP, 11-30 09:01 SL). Lệnh 11-30 dính stop lúc 09:19, trước giờ mở. Lệnh 11-09 09:30 không có trong bản hiện hành | **Bỏ**: không phải lỗi mã hoá; TP loại = SL loại. Dạng gần giống (lọc giờ sát 09:30, đóng lệnh trước 09:30) đã bỏ ở vòng 2, 3 |
| 4 | **Dấu kiệt sức dày lên là loại không gắn sóng.** `marks_exh.csv` có nhãn bối cảnh `wave` / `end` / `plain` (trong sóng / cuối sóng / không gắn sóng nào). Nếu phần dày thêm là `plain` thì lọc được ngoài lõi C#. | CORVEN: kiệt sức có nghĩa ở cuối một nhịp đẩy. Nhãn đã có sẵn, không cần số | Kiệt sức nhãn `plain` không tính là tín hiệu thứ hai | lọc | phần dày thêm tháng 11 là `plain` | Số dấu nửa đầu → nửa sau: `plain` **568 → 1.847** (gấp 3,3); `wave` + `end` 3.237 → 2.700. Dự đoán về dấu **đúng**. Nhưng trên lệnh có kiệt sức: `plain` 3 lệnh, **2 TP / 1 SL** (10-19 TP, 11-16 TP, 11-19 14:15 SL); `wave`/`end` 12 lệnh, 8 TP / 1 TIME / 3 SL | **Bỏ**: TP loại > SL loại. Ghi nhận để theo dõi trên dữ liệu mới |
| 5 | **Vào lại sau khi bị quét** (mở khoá mốc). | CORVEN "confirm lại lần 2" | `lock = False` | nới | — | Đã đếm ở vòng 4: sau cú quét không có nến xác nhận mới. 11-19 06:42 có ứng viên nhưng rơi vào lúc lệnh trước còn mở | **Bỏ** (đã bỏ vòng 4, không có cơ chế mới) |
| 6 | **Giá lì thì thoát sớm** (kiểu 11-30). | Fabio Bài 5: phản ứng mạnh là bị đẩy đi xa và nhanh; nhích dần ngược lại là vùng yếu, thoát sớm | Thoát nếu sau N nến chưa đạt +1R | quản lý | cần con số N | Số nến giữ lệnh: SL 2, 3, 8, 11, 19, 35; TP 1 → 69. Không có N nào tách được, nguồn không cho N | **Bỏ**: không có con số |
| 7 | **Sell dưới vùng / buy trên vùng là đuổi giá** (11-24). | Fabio "không đánh ở giữa", CORVEN "SL xa quá thì thôi" | Nến tín hiệu phải đóng trong vùng | lọc | — | Chỉ 1 SL; "đóng ngoài vùng" đã bỏ nguyên dạng ở vòng 2 | **Bỏ** |
| 8 | **Stop đặt sau đáy/đỉnh rõ gần nhất** thay vì cực trị 3 nến (11-19 14:15: đáy thật 26690 lúc 14:07, stop 26711). | CORVEN "đặt dưới cái đáy mới quét" | Stop = cực trị 10 nến | quản lý | stop dài hơn nhiều, vướng trần stop và đích 2R | Lệnh 11-19 14:15: stop sẽ là 65 điểm > trần 63. 11-19 06:40: không có đỉnh nào cao hơn trong 30 nến. Con số 10 không có nguồn | **Bỏ** |

Không lặp lại các luật đã bỏ ở nhật ký mục 11 (trần stop các dạng, cấu trúc M5/M15, hoà vốn +1R, mốc đổi vai, Z làm mượt…).

## 3. Đề xuất 1 — stop theo giá đóng nến M1 (quản lý lệnh)

### Luật

Mức stop, R, đích 2R, sàn 5 điểm: **giữ nguyên**. Chỉ đổi điều kiện thoát lỗ:

```
duyệt từng nến k từ nến vào lệnh:
    giờ NY ≥ 15:55            → thoát ở Open[k]                (TIME)   # như cũ
    nến chạm đích 2R          → thắng tại đích                 (TP)     # xét TRƯỚC stop
    buy: Close[k] < SL        → thoát market ở Open[k+1]       (SL)
    sell: Close[k] > SL       → thoát market ở Open[k+1]       (SL)
r = (điểm lời lỗ − 1,0) / R        # R = |giá vào − SL| như cũ, nên r có thể < −1
```

- Close bằng đúng SL: chưa thoát. Không còn nến `k+1` trong phiên: thoát ở `Close[k]`.
- Cùng nến chạm đích và đóng qua stop: tính **TP** (lệnh chờ ở đích khớp trong nến, trước khi nến đóng). Luật cũ "cùng nến chạm SL và TP → SL" không còn áp dụng cho stop kiểu này.
- Kết cục vẫn ghi `SL`; khoá mốc sau SL như cũ. Nến thoát = `k+1` (dùng cho luật một lệnh mở).
- Không có stop cứng dự phòng trong bản thử. Lỗ một lệnh vì vậy **không có trần** (xem Giới hạn).

### Chỗ sửa code

- `corven_bot.py`: thêm `Cfg.sl_close: bool = False`. Thêm hàm `simulate_close(o, h, l, cl, hm, start, side, sl, tp_mult, cost)` ngay trong file này (**không sửa** `fabio_bot.simulate`). Trong `run()`: `cfg.sl_close` thì gọi hàm mới với `cl = c.c[day.s_i]` (file cache `corven_full_ctx.pkl` chưa có `day.s_c`). `random_control()` phải dùng cùng hàm thoát, nếu không đối chứng lệch.
- `rounds_cfg.py`: `ROUND_CFG = {5: dict(sl_close=True)}`.
- Test: râu chọc qua stop, đóng bên trong → chưa thoát · đóng qua stop → thoát ở Open nến kế, r < −1 khi giá mở xa hơn · Close = SL không thoát · cùng nến chạm đích và đóng qua stop → TP · 15:55 vẫn TIME · nến đóng qua stop là nến cuối phiên · `sl_close=False` cho kết quả y hệt vòng 4 (22 lệnh, +23,6R).
- Chạy: `python round_train.py <cache> 5 full`. **Biến thể 7.**

### Nguồn (2b)

Cả hai nguồn đều định nghĩa "phá" bằng giá **đóng nến**, và coi râu chọc qua là quét stop:
- CORVEN, SPEC-SETUP-NQ luật 2–4: gãy cấu trúc tính bằng giá đóng cửa vượt đỉnh/đáy. Luật 11–12 (Range Box): râu thò qua cạnh rồi đóng lại trong range là Fail Break (stop hunt), đóng ngoài mới là Break. THU-THAP-1 E4: SL ngắn "dễ quét lắm", "vào chưa được 5s đã SL".
- Fabio, [GIAO-AN.md](../../../../video-notes/fabio-bootcamp/GIAO-AN.md) Bài 6, bảng mô hình "Phá vùng cân bằng": dấu hiệu là "**đóng nến ngoài** VA"; phe kia kéo vượt rồi đóng lại bên trong là failed auction (phá hụt). Bài 4 ảnh g07: "lần đầu vọt xuyên lên trên khung rồi mới rơi… đã bị quét stop". Bài 4 mục 5: "quanh POC giá hay giật hai đầu, quét stop".

Nguồn chống, phải ghi: **không nguồn nào dạy thoát lỗ theo giá đóng nến.** CORVEN đặt stop cứng sau đáy vừa quét; THU-THAP-1 E22 ghi rõ không có lời nào về quản lý stop. Đề xuất này là suy ra từ định nghĩa "phá" của họ, không phải luật của họ.

### Trên chart (2a: ≥ 3 lệnh)

- [09-29 05:48 buy](../vong0_full/sl/2026-09-29_0548_buy.png): râu thủng stop 1,5 điểm, không nến nào đóng dưới stop, 68 phút sau chạm đích.
- [11-19 06:40 sell](../vong4_full/sl/2026-11-19_0640_sell.png): stop 27827,75; năm nến trong 06:47–06:55 có râu chạm stop (cao nhất 27830,5), đóng cao nhất dưới stop 1,5 điểm; 07:15 chạm đích.
- [11-19 14:15 buy](../vong0_full/sl/2026-11-19_1415_buy.png): stop 26711, râu tới 26709,25, đóng thấp nhất trên stop 7,75 điểm; 14:26 chạm đích.

### Ước lượng (dò đường giá từng lệnh, chưa qua `run()`)

| Lệnh | Hiện tại | Sau sửa |
|---|---|---|
| 09-29 05:48 buy | SL −1,04 | TP +1,96 (06:56) |
| 09-29 14:05 buy D3 VAL (**lệnh mới**: mốc không còn bị khoá vì lệnh 05:48 không SL) | không vào | SL −1,11 |
| 10-14 03:01 sell | SL −1,04 | SL −1,06 |
| 11-19 06:40 sell | SL −1,04 | TP +1,96 (07:15) |
| 11-19 14:15 buy | SL −1,02 | TP +1,98 (14:26) |
| 11-24 07:20 sell | SL −1,02 | SL −1,01 |
| 11-30 09:01 sell | SL −1,03 | SL −1,07 |
| 16 lệnh TP / TIME | — | không đổi (không lệnh nào có nến đóng qua stop) |

| | Lệnh | Tổng R | Nửa đầu | Nửa sau |
|---|---|---|---|---|
| Vòng 4 (hiện tại) | 22 | +23,6 | 15 lệnh, +21,9 | 7 lệnh, +1,7 |
| Sau đề xuất 1 (ước lượng) | 23 | **≈ +31,4** | 16 lệnh, ≈ +23,7 | 7 lệnh, ≈ +7,7 |

Ứng viên khác trong các ngày bị ảnh hưởng (11-19 06:42, 11-24 07:20 lần hai) vẫn rơi vào lúc đang có lệnh, không mở thêm.

### Điều kiện nhận (mục 13.5 dòng "quản lý / nới", mục 14.5)

**Tổng R tăng · không nửa nào giảm Tổng R · còn ≥ 20 lệnh.** Trượt một điều kiện thì bỏ hẳn, hoàn về vòng 4, dừng. Không chỉnh (không thêm stop cứng ở −1,5R, không đổi sang "đóng 2 nến", không đổi nến M1 thành M5).

Cột phụ phải in, **không dùng để chọn**: bản gốc vòng 0 chạy với `sl_close=True`; lỗ lớn nhất một lệnh (R); R/lệnh trung bình của các lệnh SL.

### Giới hạn, nói thẳng

1. **Dựa trên 3 lệnh.** Mọi phần tăng đến từ 3 SL thành TP (+9R). Đó cũng chính là 3 lệnh gợi ra luật.
2. **Trên mẫu rộng hơn thì gần như hoà.** Fable dò cùng cách thoát trên 77 lệnh rời của bản gốc vòng 0: 48 SL, chỉ **5 lệnh được cứu** (khoảng 10 %); 43 lệnh còn lại lỗ trung bình −1,35R thay cho −1,04R. Tổng +5,3R → +7,2R; nửa đầu **giảm** 10,8 → 6,8R, nửa sau tăng −5,5 → +0,4R. Tỷ lệ cứu 10 % đúng bằng mức hoà vốn của luật này. Bản hiện hành cứu 3/6 có thể vì các luật vòng 1, 2, 4 đã bỏ nhóm "cản tàu" (nhóm bị nến đóng xuyên stop một mạch), hoặc chỉ là may của 6 lệnh. Fable không phân biệt được.
3. **Lỗ không có trần.** Trên 77 lệnh bản gốc, lệnh tệ nhất là **−3,3R** ([10-08 12:45](../vong0_full/sl/2026-10-08_1245_buy.png)): một nến dài đóng xa dưới stop. Ở bản hiện hành tệ nhất −1,11R, nhưng chỉ có 4 mẫu. Lệnh kiểu [11-09 09:30](../vong0_full/sl/2026-11-09_0930_sell.png) (giá chạy 400 điểm lúc mở cửa) sẽ lỗ −1,7R thay vì −1,0R. Chạy thật thì phải có stop cứng dự phòng đặt xa; bản thử không có.
4. **Fabio nói ngược một nửa:** "ý nghĩ 'nó săn stop của mình' là sai, giá đi vì thằng to có lý do để đi" (Bài 1). Râu chọc qua stop không phải lúc nào cũng là quét.
5. Ước lượng dùng giá mở nến kế làm giá thoát, phí vẫn 1 điểm. Thoát market sau một nến mạnh thì trượt giá thật có thể hơn.
6. Nếu nhận: bản đóng băng mới có 23 lệnh / 54 ngày. Kết luận vẫn phải chờ dữ liệu ≥ 2026-12-03.

## 4. Việc Opus làm

1. Cài `sl_close` + `simulate_close` + test, chạy `round_train.py <cache> 5 full`. **Biến thể 7.** Nhận / bỏ theo mục 3.
2. Ghi nhật ký mục 11: biến thể 7, và dòng "chỉ đếm" cho giả thuyết 1, 3–8 (riêng giả thuyết 1 và 2 ghi rõ Fable đã dò đường giá từng lệnh).
3. Sửa [NUA-SAU-MO-SL.md](NUA-SAU-MO-SL.md) mục 3 theo bảng ở mục 1 file này.
4. Fable đề nghị **không mở vòng 6**: không còn giả thuyết nào có nguồn và có đủ lệnh. Sau vòng 5 thì đóng băng lại (`DONG-BANG-3.md`, hash mới).

## 5. Những gì Fable đã đếm

1. Trên 22 lệnh vòng 4 và 77 lệnh vòng 0 (**có kết cục**): đường giá M1 từ lúc vào tới lúc chạm đích 2R hoặc hết phiên; mức vượt stop tối đa theo râu và theo giá đóng; kết cục ước lượng với đệm `max(2, 0,25Z)` và với stop theo giá đóng.
2. `scan()` cấu hình vòng 4 trên các ngày 09-29, 10-14, 11-19, 11-24, 11-30 để tìm ứng viên được mở ra; dò đường giá lệnh mới 09-29 14:05.
3. Nhãn `wave/end/plain` của dấu kiệt sức trên 15 lệnh có kiệt sức; số dấu theo nhãn ở hai nửa (không có lời lỗ).
4. Giờ vào và số nến giữ lệnh từ `trades.csv`.

Script: `scratchpad/fable_v5/c1.py`, `c2.py`, `c3.py`.

## 6. Bài học cho người học

- **Râu nến chọc qua stop khác với nến đóng qua stop.** Ở [11-19 06:40](../vong4_full/sl/2026-11-19_0640_sell.png), lệnh sell đặt stop 27827,75; năm nến có râu lên tới 27830 nhưng không nến nào đóng trên stop, rồi giá rơi hơn 100 điểm. [11-19 14:15](../vong0_full/sl/2026-11-19_1415_buy.png) cũng vậy: râu thủng stop chưa tới 2 điểm, sau đó tăng hơn 120 điểm. CORVEN và Fabio đều gọi "phá" là khi nến **đóng** ra ngoài; râu thò ra rồi rút về là quét stop.
- **Đừng vội tin bài học trên.** Thử cùng cách đó trên 48 lệnh thua của bản chưa lọc: chỉ 5 lệnh được cứu, 43 lệnh còn lại lỗ nặng hơn, có lệnh mất 3,3R ([10-08 12:45](../vong0_full/sl/2026-10-08_1245_buy.png)). Chờ nến đóng chỉ có lợi khi lệnh vốn đã đúng hướng.
- **Nới stop thêm vài điểm không miễn phí.** Stop dài hơn thì đích 2R cũng xa hơn. Thử nới đệm theo độ rộng vùng: cứu được đúng 1 lệnh, nhưng lệnh thắng 10-09 06:53 thành thua vì đích xa thêm nửa điểm mà giá không tới.
- **Sell dưới vùng là đuổi giá.** [11-24 07:20](../vong0_full/sl/2026-11-24_0720_sell.png): giá đã rơi xuyên VAH, lệnh sell nằm dưới vùng nên stop phải dài 58 điểm. Giá hồi lên test lại VAH, vượt stop 8 điểm, rồi mới sập. Muốn sell thì chờ giá hồi lên vùng.
- **Chạm vùng mà giá lì là vùng yếu.** [11-30 09:01](../vong0_full/sl/2026-11-30_0901_sell.png): sau lệnh sell giá đi ngang 18 phút, nhích dần lên, rồi chạy 300 điểm. Lệnh này không stop nào cứu được; chỉ có thoát sớm bằng tay.
- **Nửa sau chỉ có 7 lệnh.** Hai lệnh 11-19 đổi kết cục là nửa sau từ +1,7R thành +7,7R. Mẫu nhỏ như vậy thì "tại sao sai nhiều" có một phần câu trả lời là ngẫu nhiên; phải chờ dữ liệu mới.
