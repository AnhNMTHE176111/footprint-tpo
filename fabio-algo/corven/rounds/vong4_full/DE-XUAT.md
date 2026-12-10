# Vòng 4 (giai đoạn 3) — đề xuất sửa đổi (Fable, 2026-12-10)

> Theo SPEC-V2 mục 14 (điều kiện mục 13.4–13.5). Dữ liệu học: 2026-09-16 → 12-02, 54 ngày, mốc chia hai nửa 2026-10-23.
> Fable **không gọi `run()`, không gọi `simulate()`**. Số dưới đây là đếm trên 28 lệnh của [trades.csv](../vong2_full/trades.csv) và 40 ứng viên `scan()` của cấu hình vòng 2, tức là **ước lượng**. Đếm cũng là một lần nhìn kết quả; mục 5 liệt kê đủ.
> Ảnh đã tự xem: cả 11 lệnh SL; 6 lệnh TP (11-12, 11-16, 12-02, 10-27, 10-19, 10-21).
> Khai báo: bảng lệnh có kết cục đã nằm trong đề bài, nên Fable thấy nó **trước** khi viết giả thuyết.

## Kết luận

- **Một đề xuất đạt mục 13.4–13.5: lệnh đánh ngược phải có kiệt sức** (lọc). Ước lượng loại 1 TP / 5 SL, còn **22 lệnh**, Tổng khoảng +23,6R.
- **Không có đề xuất thứ hai.** Mười giả thuyết còn lại đều hỏng khi đặt lên lệnh thắng, hoặc không có con số từ nguồn.
- **Đề xuất này không chữa được nửa sau.** Sau lọc, nửa sau còn 7 lệnh, khoảng +1,7R (3 TP / 4 SL), vẫn quanh hoà vốn.
- **Không tìm ra luật tự thích nghi theo biên độ nào có nguồn và tách được lệnh thua.** Mọi cách viết theo Z, `medr`, `mbr` đều loại nhiều TP hơn SL (mục 2, giả thuyết 3–5, 7).
- **Cấu trúc M5 / M15 không dùng được:** 13 trong 17 lệnh thắng cũng vào khi cấu trúc M5 còn ngược hướng lệnh.
- Sau vòng này còn 22 lệnh. Mọi bộ lọc tiếp theo loại từ 3 lệnh trở lên sẽ chạm sàn 20. Fable đề nghị **đóng băng sau vòng 4** và chờ dữ liệu mới.

## 0. Vì sao nửa sau mất hiệu quả — điều Fable nghĩ thật

1. **Không tách được "đổi chế độ biên độ" với "luật khớp quá mức vào nửa đầu".** Hai luật vòng 1–2 được chọn trên dữ liệu trước 11-07. Nửa sau 12 lệnh, thắng 33 %. Với đích 2R, 33 % chính là mức hoà vốn, tức là hình dạng của "không có lợi thế". Mười hai lệnh không đủ để nói hơn.
2. **Biên độ có đổi thật.** Đếm trên nến 03:00–15:30 (không có lời lỗ):

| | Nửa đầu (27 ngày) | 10-23 → 10-30 (6 ngày) | Từ 11-02 (21 ngày) |
|---|---|---|---|
| Biên độ trung bình một nến M1 (điểm) | 12,4 | 14,7 | **22,5** |
| Z trung vị (điểm) | 7,75 | 9,25 | **13,25** (cao nhất 25,75) |
| Chấm lớn / nến | 0,32 | 0,32 | **0,51** |
| Dấu kiệt sức / nến | 0,096 | 0,090 | **0,151** |
| Vùng stacked / nến | 0,064 | 0,055 | **0,118** |
| Tỷ lệ nến đóng trong một vùng | 22,6 % | 15,1 % | 19,2 % |

3. **Điều đáng ngờ nhất là dòng 3–5:** dấu footprint trong tháng 11 **dày hơn khoảng 1,6 lần**. Mật độ kiệt sức trên các mẫu CORVEN là 0,10–0,12 dấu/nến (NQ M1, [README](../../../../quantower-orderflow-indicator/research/exh_2026-11-26/README.md) mục 6). Nửa đầu khớp con số đó, tháng 11 vượt. Dấu dày hơn thì mỗi dấu nói ít hơn, nên cổng xác nhận lỏng đi. Fable **chưa** có luật một con số cho việc này: `signals/marks.csv` sinh từ lõi C#, sửa ngưỡng ở đó là việc khác, phải đo riêng.
4. **Vùng không "phủ kín giá" khi Z rộng** (dòng cuối: 19 % so với 23 %). Giả thuyết đó sai.

## 1. Kiểm lại bảng mổ SL của Opus

Mười một dòng mô tả khớp ảnh. Sửa và bổ sung:

| Chỗ | Sửa / bổ sung |
|---|---|
| [11-30 09:01 sell](../vong2_full/sl/2026-11-30_0901_sell.png): "nhịp mở cửa 09:30 bùng lên xuyên vùng" | Sai giờ. Lệnh dính SL lúc **09:19**, 11 phút trước giờ mở. Từ 09:05 giá lì trong vùng rồi nhích dần lên 26942. Đây là "phản ứng yếu" (Fabio Bài 5 mục 7), không phải nhịp mở cửa. Nhóm "trước 09:30" vì vậy chỉ còn **1 lệnh** (10-23 09:21). |
| Nhóm "vùng rộng / stop rất dài" 6 lệnh | Đang gộp hai thứ. **Z ≥ 15:** 4 lệnh (11-19 ×2, 11-24, 11-30). **Stop dự kiến > 36 điểm:** 5 lệnh (11-03, 11-13, 11-19 14:15, 11-24, 11-30). Lệnh 11-03 và 11-13 có Z 12,25–12,5, không rộng hơn lệnh thắng 10-19 (12,5) hay 11-16 (13,5). Stop của hai lệnh đó dài vì giá vào xa mốc. Lệnh 11-19 06:40 có vùng rộng nhưng stop chỉ 25,5. |
| [11-19 14:15 buy](../vong2_full/sl/2026-11-19_1415_buy.png): "cản tàu khung lớn" | Fable đọc khác. Giá đã tạo đáy 26690 lúc 14:07, bật lên, rồi test lại. Lệnh vào 26753,5, stop 26711, đáy sau đó khoảng 26708: **thủng stop chừng 3 điểm** rồi tăng 170 điểm. Ý tưởng đúng, stop bị quét. |
| [11-13 14:01 sell](../vong2_full/sl/2026-11-13_1401_sell.png): "cản tàu khung lớn" | Đồng ý với mô tả. Nhưng [11-12 12:56 sell](../vong2_full/tp/2026-11-12_1256_sell.png) có cùng hình: cùng mốc DEV VAH, cùng tín hiệu `stacked_moi+hap_thu`, giá cũng vừa tăng 110 điểm trong 30 phút, và thắng. Hai chart này Fable không tìm ra điểm khác nhau viết được thành luật. |
| [11-24 07:20 sell](../vong2_full/sl/2026-11-24_0720_sell.png) | Đúng. Đếm thêm: nến tín hiệu đóng dưới mép dưới vùng 13,75 điểm; đỉnh 3 nến chỉ chạm mép dưới, cách mốc VAH 14 điểm. Luật "tới vùng từ đúng phía" (2.5c) vẫn qua vì ba nến ngay trước đã đóng dưới vùng. |
| [11-19 06:40 sell](../vong2_full/sl/2026-11-19_0640_sell.png) | Đúng: stop 27827,75, đỉnh khoảng 27830, thủng chừng 2 điểm rồi rơi. |
| Số liệu nhóm | Khớp: đánh ngược 13 lệnh 5 TP / 8 SL; thuận 15 lệnh 11 TP / 3 SL / 1 TIME; bốn lệnh bị quét rồi chạy ≥ 3R. |

## 2. Bảng giả thuyết (viết trước khi đếm)

Giờ New York. `mbr` = trung vị (High − Low) của 100 nến M1 gần nhất. "M5 ngược" = hướng cấu trúc tính bằng `structure_dir` trên nến M5 đã đóng, ngược hướng lệnh.

| # | Giả thuyết · cơ chế | Nguồn | Luật một cách viết | Loại | Dự đoán | Đếm | Số phận |
|---|---|---|---|---|---|---|---|
| 1 | **Đánh ngược phải có kiệt sức.** Hấp thụ chỉ cho thấy một cụm lệnh bị kẹt trong 3 nến; ngược hướng ưu tiên thì phe kia còn đông. | CORVEN [transcript.md](../../../../corven-meet/2026-11-07/transcript.md) [0:36:21]: "đảo chiều thì [cần] kiệt sức buy, với lại quan trọng phải phá được cấu trúc — đừng nhìn mỗi cái đấy"; [1:00:09]: "trap đáy một lần nữa và bị kiệt sức đáy → vào được" | `danh_nguoc = 1` phải có `kiet_suc` trong tín hiệu thứ hai | lọc | loại 5 SL / 1 TP | Ứng viên 40 → 29. Lệnh 28 → **22**: loại **1 TP / 5 SL**. Năm ứng viên đang bị che cũng bị loại, **không mở lệnh mới** | **Đề xuất 1** |
| 2 | **Cấu trúc khung lớn hơn (M5).** Cấu trúc M1 đổi chiều nhờ một nhịp hồi nhỏ, sóng lớn vẫn nguyên. | CORVEN A17 [0:49:20]: "cấu trúc nhỏ trong cấu trúc to — một sóng tăng nhỏ trong một sóng giảm to… khi phá qua đây thì cấu trúc giảm mới gãy"; Fabio [GIAO-AN.md](../../../../video-notes/fabio-bootcamp/GIAO-AN.md) Bài 6 "Kết hợp giá với volume": "nếu chưa phá [vùng cầu gần nhất] thì mình đang short ngược xu hướng tăng". **Nguồn chống:** CORVEN A10 "dùng khung nào thì tìm cấu trúc của khung đấy" | Không vào khi cấu trúc M5 (nến M5 đã đóng) ngược hướng lệnh | lọc | loại nhiều TP: lệnh ở mốc luôn đón giá đang đi tới | M5 ngược ở **21/28 lệnh: 13 TP/TIME và 8 SL**. Bảy lệnh thuận M5: 3 TP / 4 SL. M15: ngược ở 19 lệnh, 12 TP / 7 SL | **Bỏ**: không tách; nhóm "thuận M5" còn tệ hơn |
| 3 | **Trần stop quay về số của CORVEN: 3 × `mbr`.** Trần hiện tại = `medr` phiên trước, tháng 11 lên 50–95 điểm nên stop 40–58 điểm vẫn qua. | CORVEN [0:51:16]: "SL bị xa quá thì thôi"; SPEC-SETUP-NQ luật 20 (3 × mbr) | Bỏ mốc nếu `R_dự kiến > 3 × mbr` | lọc | không chắc: tháng 11 `mbr` cũng lớn | Loại **4 TP + 1 TIME, 0 SL** (10-05, 10-09 ×2, 10-16 04:58, 10-21). Năm SL stop dài có R/mbr chỉ 1,0–3,0 | **Bỏ** |
| 4 | **Trần stop không co giãn theo biên độ.** CORVEN nói stop bằng số tuyệt đối ("SL 5 giá ổn", "từ 2–4 giá" trên vàng). | THU-THAP-1 E3, G3; SPEC-SETUP-NQ mục quy đổi: 5 giá vàng ≈ **26 điểm** NQ | (a) `R_dự kiến ≤ 26`. (b) trần = min(`medr` phiên trước, trung vị `medr` mọi phiên trước) | lọc | (a) loại nhiều TP. (b) loại 5 SL tháng 11 | (a) loại **8 TP + 1 TIME / 6 SL**. (b) loại 4 TP + 1 TIME / 6 SL; nhóm bị loại ở nửa đầu **+7,5R** | **Bỏ cả hai.** Xem ghi chú dưới bảng |
| 5 | **Vùng rộng thì phải chạm chính mốc**, không chỉ chạm mép vùng. Tự thích nghi: vùng hẹp thì mép ≈ mốc. | Fabio Bài 4: "từ một vùng rộng thu hẹp lại thành một mức giá cụ thể"; mục 5 "không đánh ở giữa vùng" | Buy: `wl ≤ L`; sell: `wh ≥ L` | lọc | loại 11-24, 11-03, vài TP | Không chạm mốc 6 lệnh: **3 TP / 3 SL** (TP: 10-16 ×2, 10-27; SL: 09-29, 10-14, 11-24) | **Bỏ** |
| 6 | **Mở khoá mốc sau SL**, vào lại khi có xác nhận lần hai. Bốn lệnh bị quét stop rồi giá chạy đúng hướng ≥ 3R. | CORVEN D6 [1:00:09] "confirm lại lần 2"; Fabio Bài 4 ảnh g07: "lần đầu vọt xuyên lên trên khung rồi mới rơi, lần hai là chỗ vào lệnh" | `Cfg.lock = False` | nới | bắt lại vài lệnh trong 4 lệnh bị quét | Chỉ **3** ứng viên đang bị khoá (09-29 14:05, 10-08 05:28, 11-13 14:33). **Không ứng viên nào** nằm sau 4 lệnh bị quét: sau cú quét, giá chạy luôn, không có nến xác nhận mới ở vùng | **Bỏ**: không chạm đúng nhóm lỗi |
| 7 | **Z làm mượt theo 5 phiên.** `medr` một phiên nhảy mạnh (11-05: 102 điểm) làm vùng hôm sau rộng gấp đôi. | Không có nguồn; chỉ là cấu trúc D1…D5 sẵn có | Z = 0,25 × trung vị `medr` của 5 phiên trước | tham số | ít đổi | Ngày có SL tháng 11: Z 15,75 → 13,5; 19,75 → 19,6; 23,75 → 23,3. Cả tháng biên độ đều lớn nên gần như không đổi | **Bỏ** |
| 8 | **Mốc khác chắn trước đích 2R.** Stop dài thì đích 80–117 điểm phải đi xuyên nhiều mốc. | Fabio Bài 1 mục 4 "HVN chặn giá"; Bài 7 mục 2 "đích tự nhiên gần hơn 2R thì chưa đáng vào" | Bỏ lệnh nếu có mốc D1…D5/DEV khác nằm trong 2R theo hướng lệnh | lọc | mốc dày, sẽ loại gần hết | Có mốc chắn trong 2R: **7 TP + 1 TIME / 5 SL** | **Bỏ** |
| 9 | **Vùng mất tính chọn lọc khi Z rộng** (vùng phủ gần hết giá, bot thành "xác nhận không zone"). | — (chẩn đoán) | — | — | tháng 11 tỷ lệ nến trong vùng tăng mạnh | 22,6 % → 19,2 %: **không tăng** | **Sai**, bỏ |
| 10 | **Dấu footprint dày lên theo biên độ**, cổng xác nhận lỏng đi. | Mật độ mẫu CORVEN 0,10–0,12 dấu kiệt sức/nến (THU-THAP-2 C40) | Chưa có cách viết một con số trên `marks.csv` cố định | — | — | Chấm 0,32 → 0,51; kiệt sức 0,096 → 0,151; stacked 0,064 → 0,118 mỗi nến | **Ghi nhận, chưa thành luật**; việc đo riêng ở lõi C# |
| 11 | **Đệm stop co giãn** thay 2 điểm cố định: hai lệnh 11-19 thủng stop 2–3 điểm. | CORVEN E1 [0:50:25] "đặt gần thì dễ bị quét" | Nguồn không cho số | quản lý | cứu tối đa 2 lệnh; stop dài hơn làm vài TP 2,0–2,2R không tới đích | Không đếm (phải mô phỏng) | **Bỏ**: không có con số, không đạt 2a |

**Ghi chú giả thuyết 4 — điều thấy được nhưng không thành luật.** Trên 28 lệnh, stop dự kiến của 17 lệnh TP/TIME đều ≤ 33,5 điểm; 5 lệnh stop ≥ 37,75 điểm đều SL. Một ngưỡng tuyệt đối bất kỳ trong khe 34–37 điểm sẽ loại 0 TP / 5 SL. Fable **không đề xuất** vì: con số chỉ tồn tại sau khi nhìn kết quả; khe hẹp 4 điểm; số có nguồn (26 điểm) và cách viết có cấu trúc (b) đều hỏng; và 5 lệnh đó cũng chính là "tháng 11", không tách được hai thứ. Mục 8.2c cấm đúng kiểu chọn số này. Nó chỉ vào phần bài học, dạng thói quen trade tay.

Không lặp lại các luật đã bỏ ở nhật ký mục 11: lọc giờ sát 09:30, đóng lệnh trước 09:30, đuổi giá (đóng ngoài vùng), vùng đã bị đóng xuyên, "đang giảm mạnh", không đánh ngược ngày Giảm, hoà vốn +1R, mốc đổi vai.

## 3. Đề xuất 1 — lệnh đánh ngược phải có kiệt sức (lọc)

Đây là đề xuất 2 của vòng 3 ([DE-XUAT vòng 3](../vong3/DE-XUAT.md) mục 4), khi đó **không chạy** vì đứng một mình còn 16 < 20 lệnh. Nó chưa từng được mô phỏng, nên không thuộc diện "đã thử và bỏ". Cách viết giữ nguyên từng chữ.

### Luật và chỗ sửa code

```python
# round_rules.py — thêm
def nguoc_can_kiet_suc(c, day, cand, zone):
    """Vòng 4: lệnh đánh ngược (danh_nguoc = 1) phải có kiệt sức cùng phía trong W. Xét theo từng mốc."""
    return not zone['danh_nguoc'] or 'kiet_suc' in zone['sec'].split('+')

# rounds_cfg.py — ROUND_RULES, thêm khoá 4
4: [('nguoc_can_kiet_suc', RR.nguoc_can_kiet_suc)],
```

Không có con số. Không sửa `corven_bot.py`. Chạy: `python round_train.py <cache> 4 full` (ra chính thư mục này).

Test: đánh ngược `hap_thu` loại; `stacked_moi+hap_thu` loại; `kiet_suc` và `kiet_suc+stop_hunt+hap_thu` giữ; lệnh thuận `hap_thu` giữ; mốc D1 đánh ngược không kiệt sức + mốc D2 thuận có hấp thụ → lệnh thuộc D2.

### Vì sao (2a, 2b)

- **Nguồn:** CORVEN [0:36:21] nói thẳng hai vế cho lệnh đảo chiều: kiệt sức **và** phá cấu trúc. Vế phá cấu trúc đã vào bot từ vòng 1. Vế kiệt sức chưa được mã hoá cho lệnh đánh ngược. Đây là luật của CORVEN; Fabio không tách kiệt sức với hấp thụ.
- **Trên chart (5 SL):** [10-08 05:09](../vong2_full/sl/2026-10-08_0509_buy.png), [10-23 09:21](../vong2_full/sl/2026-10-23_0921_buy.png), [10-23 12:37](../vong2_full/sl/2026-10-23_1237_buy.png), [11-03 10:48](../vong2_full/sl/2026-11-03_1048_buy.png), [11-13 14:01](../vong2_full/sl/2026-11-13_1401_sell.png): trong 3 nến tín hiệu không có tam giác kiệt sức ở cực trị; chỉ có một chấm lớn của phe kia bị giá đóng vượt.
- **Cả 13 lệnh đánh ngược:** có kiệt sức 7 lệnh, 4 TP / 3 SL (+4,6R); không có kiệt sức 6 lệnh, 1 TP / 5 SL (−3,2R).

### Lệnh dự kiến bị ảnh hưởng

| Nửa | Lệnh bị loại | R nhóm bị loại |
|---|---|---|
| Đầu (< 10-23) | 10-08 05:09 SL | −1,05 (1 lệnh, **không tính** theo 13.5) |
| Sau | 10-23 09:21 SL · 10-23 12:37 SL · 11-03 10:48 SL · **11-12 12:56 TP** · 11-13 14:01 SL | −2,16R, tức −0,43R/lệnh |

Ứng viên bị loại mà vốn không thành lệnh: 09-29 05:43, 10-08 05:28, 10-21 03:03, 10-23 09:25, 11-13 14:33. Không ứng viên nào được mở ra.

| Ước lượng | Lệnh | Kết cục | Tổng R | Nửa đầu | Nửa sau |
|---|---|---|---|---|---|
| Vòng 2 (hiện tại) | 28 | TP 16 / SL 11 / TIME 1 | +20,4 | 16 lệnh, +20,8 | 12 lệnh, −0,4 |
| Sau đề xuất 1 | **22** | TP 15 / SL 6 / TIME 1 | **≈ +23,6** | 15 lệnh, ≈ +21,9 | 7 lệnh, ≈ +1,7 |

### Điều kiện nhận (mục 13.5 dòng "lọc", mục 14.5)

Nhóm bị loại R/lệnh < 0 ở nửa sau (nửa đầu chỉ 1 lệnh, không tính) · số TP bị loại < số SL bị loại · còn **≥ 20 lệnh** · Tổng R không giảm. Trượt một điều kiện thì bỏ hẳn, hoàn về vòng 2, **dừng**. Không chỉnh (không thêm "chỉ VAL", "chỉ buy", "kiệt sức 5 nến").

### Giới hạn, nói thẳng

1. **Bằng chứng mới gần như bằng không.** Luật được viết ở vòng 3 khi chưa mở dữ liệu ≥ 11-07. Trên 16 ngày chưa nhìn đó (11-09 → 12-02) nó loại đúng 2 lệnh: 1 TP (11-12) và 1 SL (11-13), tức là mất khoảng 1R. Nhóm được giữ (đánh ngược có kiệt sức) trong 16 ngày đó: 1 TP / 2 SL. Luật qua điều kiện nhận là nhờ 4 lệnh SL cũ của TRAIN, chính những lệnh đã gợi ra nó.
2. **Tháng 11 dấu kiệt sức dày hơn 1,6 lần** (mục 0). Đòi kiệt sức vì vậy lọc lỏng hơn đúng lúc cần chặt hơn.
3. Cả 5 SL bị loại gồm 4 lệnh buy ở VAL. Luật có thể chỉ đang bắt "buy ở VAL trong giai đoạn giảm".
4. Còn 22 lệnh / 54 ngày = 0,41 lệnh/ngày. Kiểm tra mù cần n ≥ 30 (mục 9), tức khoảng **74 ngày giao dịch** dữ liệu mới. Với cấu hình vòng 2 (0,52 lệnh/ngày) là khoảng 58 ngày.
5. Lý do Fable vẫn đề xuất: câu của CORVEN rõ, luật không có con số để chỉnh, và nó đạt điều kiện đã chốt trước. Nếu người học muốn kiểm tra mù sớm hơn, giữ cấu hình vòng 2 là lựa chọn hợp lý ngang bằng.

## 4. Việc Opus làm

1. Cài `nguoc_can_kiet_suc` + khoá 4 trong `ROUND_RULES`, viết test, chạy `round_train.py <cache> 4 full`. **Biến thể 6.** Nhận / bỏ theo mục 3.
2. Ghi nhật ký mục 11: biến thể 6 và dòng "chỉ đếm" cho giả thuyết 2–11.
3. Sửa [VONG-4-MO-SL.md](VONG-4-MO-SL.md): lệnh 11-30 dính SL lúc 09:19 (trước giờ mở); tách nhóm "vùng rộng" (4 lệnh) với "stop > 36 điểm" (5 lệnh).
4. Dù nhận hay bỏ: Fable đề nghị **không mở vòng 5**, đóng băng (`DONG-BANG-3.md`). Sau đề xuất 1 không còn chỗ cho bộ lọc nào, và không còn giả thuyết nới / quản lý nào có nguồn.

## 5. Những gì Fable đã đếm (ghi nhật ký dạng "chỉ đếm")

1. Trên 28 lệnh **có kết cục**: hướng cấu trúc M1 / M5 / M15 tại nến tín hiệu; `R_dự kiến` so với `mbr`, với 26 điểm, với trung vị `medr` các phiên trước (cùng trung vị 20 phiên và 5 phiên); chạm mốc hay chỉ chạm mép vùng; khoảng đóng cửa ngoài vùng; khoảng tới mốc kế tiếp tính theo R; có kiệt sức hay không.
2. Trên 40 ứng viên: ứng viên nào không thành lệnh vì đang có lệnh, ứng viên nào vì mốc bị khoá; `scan()` thêm luật của đề xuất 1 (29 ứng viên).
3. Trên nến 03:00–15:30 của 54 ngày, không có lời lỗ: Z, `medr`, biên độ nến M1, mật độ chấm / kiệt sức / stacked, tỷ lệ nến đóng trong vùng, phễu ứng viên theo ba giai đoạn.
4. Ngưỡng stop tuyệt đối: Fable **đã thấy** khe 33,5–37,75 điểm trên bảng lệnh. Không đề xuất.

Script: `scratchpad/fable_v4/cnt.py`, `cnt2.py`, `cnt3.py`, `cnt4.py`.

## 6. Bài học cho người học

- **Đánh ngược hướng chính thì chờ kiệt sức, hấp thụ thôi chưa đủ.** Trong 13 lệnh đánh ngược: có kiệt sức ở đáy/đỉnh thì 4 thắng / 3 thua; chỉ có hấp thụ thì 1 thắng / 5 thua. So [10-21 03:01](../vong2_full/tp/2026-10-21_0301_buy.png) (tam giác kiệt sức ngay đáy, thắng) với [10-23 12:37](../vong2_full/sl/2026-10-23_1237_buy.png) (không có, thua ngay nến vào). CORVEN: "đảo chiều thì cần kiệt sức, với lại quan trọng phải phá được cấu trúc".
- **Stop dài bất thường thì bỏ lệnh, đừng cố vào.** Cả 17 lệnh không thua có stop khoảng 35 điểm trở xuống. Năm lệnh stop từ 38 điểm trở lên đều thua, ví dụ [11-24 07:20](../vong2_full/sl/2026-11-24_0720_sell.png) stop 58 điểm và [11-13 14:01](../vong2_full/sl/2026-11-13_1401_sell.png) stop 49 điểm. CORVEN: "SL bị xa quá thì thôi". Con số 35 điểm là nhìn sau mới thấy, nên chỉ là thói quen trade tay, chưa phải luật máy.
- **Biên độ (độ dài trung bình của nến) tăng gấp đôi thì mọi thứ đo bằng điểm đều đổi.** Tháng 11 nến M1 dài trung bình 22 điểm so với 12 điểm trước đó, vùng quanh mốc rộng tới 47 điểm. Ở [11-19 06:40](../vong2_full/sl/2026-11-19_0640_sell.png) lệnh sell đúng hướng, giá chọc quá stop 2 điểm rồi mới rơi hơn 100 điểm. Ngày biên độ lớn: giảm khối lượng, hoặc đứng ngoài.
- **Sell ở VAH thì giá phải đi từ dưới lên chạm VAH.** Ở [11-24 07:20](../vong2_full/sl/2026-11-24_0720_sell.png) giá rơi từ trên xuyên qua VAH, lệnh sell nằm dưới vùng 14 điểm. Đó là đuổi giá: stop phải đặt tận trên vùng nên dài 58 điểm, giá hồi lên test lại VAH là dính.
- **Chạm vùng xong mà giá cứ lì thì vùng yếu.** [11-30 09:01](../vong2_full/sl/2026-11-30_0901_sell.png): sau lệnh sell giá không rơi, đi ngang 15 phút rồi nhích dần lên quét stop. Fabio: phản ứng mạnh là bị đẩy đi xa và nhanh; giá lì ngay tại vùng thì thoát sớm.
- **Đừng cố tìm lý do cho từng lệnh thua.** [11-12 12:56](../vong2_full/tp/2026-11-12_1256_sell.png) thắng và [11-13 14:01](../vong2_full/sl/2026-11-13_1401_sell.png) thua có cùng mốc, cùng tín hiệu, cùng kiểu giá tăng mạnh trước đó. "Không cản tàu khung lớn" nghe hợp lý, nhưng 13 trong 17 lệnh thắng cũng vào ngược cấu trúc M5. Nửa đầu +20,8R, nửa sau −0,4R: số đẹp trên dữ liệu đã dùng để sửa luật chưa phải lợi thế, phải chờ dữ liệu mới.
