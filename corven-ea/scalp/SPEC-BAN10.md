# SPEC bản 10 — sửa theo 39 lệnh người học nhận xét trên trang bản 9

Ngày 2027-01-02. Nguồn: `nhan-xet-lenh-v9-vong1.csv` (gốc repo), số lệnh ghi `#n` là số trên trang `out/xem_lenh_v9.html`.

Một câu: bản 10 làm đúng mọi nhận xét mới (khớp 63 / 64 nhận xét tại zone của bốn vòng; bản 9 chấm theo cùng bảng chỉ 43 / 64); 381 lệnh, 5,9
lệnh/ngày, thắng 40,4 % (hoà vốn 35,1 %) — nhưng gần như toàn bộ mức tăng nằm ở chính những ngày đã được nhận xét; ở 44 phiên chưa ai nhận xét,
bản 10 thắng 37,4 % so với 36,6 % của bản 9, tức là CHƯA thấy khác. Chưa có gì được kiểm định.

## 0. Quy ước

- Như SPEC-BAN9.md mục 0: chỉ NQ, chỉ giai đoạn học (65 phiên, 18/06 → 16/10/2026), chỉ lệnh đảo chiều tại zone, vào market ở giá mở nến kế nến xác
  nhận, đích 2 lần stop-loss (người học chốt giữ 1:2), phí 0,5 điểm, giờ cấm như bản 6. Giai đoạn 2 chưa mở.
- Bản 8, 9 đóng băng. Code mới: `v10.py` (tín hiệu + hai luật theo thứ tự thời gian), `bc10.py` (bối cảnh), `r31_ban10.py` (đo), `ve_v10.py` (trang).
  Bộ công tắc `v10.CU9` tắt mọi thay đổi và ra đúng bảng lệnh của bản 9 tới từng cột (có test).
- Mọi mốc số chọn theo ca người học đã chấm, không theo tỉ lệ thắng.
- Giờ là giờ VN, là giờ NẾN XÁC NHẬN (cột giờ của file nhận xét là nến vào lệnh, muộn hơn 1 phút). Giá là giá trên trang.

## 1. Mổ từng lệnh

Hai mươi bốn lệnh "Vào đúng" không kèm yêu cầu sửa: giữ nguyên cách vào, kể cả sáu lệnh đã thua trên trang bản 9 (#5, 7, 13, 21, 23, 26) — người học chấm
cách vào, không chấm kết quả. Các lệnh còn lại:

| Lệnh | Người học nói | Thấy gì trong số liệu | Sửa |
|---|---|---|---|
| #3 | bỏ lỡ trap 22:09, vào 22:12 | nến 22:12 đủ điều kiện nhưng stop-loss sau bóng cách 41,5 điểm, quá trần 30; biên độ trung bình lúc đó 26,5 điểm/nến | luật 5 |
| #12 | momentum tăng mạnh, cần cấu trúc đảo chiều | nhịp xuống 66 nến, nhịp lên chỉ 53 nến; 10 nến cuối đi 5,55 lần biên độ trung bình | luật 9 |
| #20 | vào từ nến 12:03 | nến 12:02 test chuỗi mất cân bằng; nến 12:03 thân 65 %, đóng vượt nến test, delta 0 nên bản 9 loại | luật 3 |
| #25 | vào từ nến 17:40 | nến 17:40 delta −35 (trung bình 23), râu dưới gần bằng 0, nhưng mới đóng vào trong thân nến trap | luật 2 |
| #39 | ba lệnh thua liên tiếp thì bỏ zone | zone kháng cự sáng 03/07 thua sáu lệnh liền (#34 – 39) | luật 6 |
| #40, 43, 44 | SL ngay trên bóng trap, đặt dài khó TP | bản 9 đặt ở mép ngoài của hàng 8 tick + 1 điểm, xa chấm trên chart 1,5 – 2 điểm | luật 1 |
| #41 | "nến chạm zone" nói gì về bên thua? | không nói gì — xem mục 2 | luật 4 |
| #47 – 52 | giá ở zone lâu, va chạm quá nhiều | zone bị chạm 134 nến M1 trở lên trước các lệnh này | luật 8 |

## 2. Trả lời câu hỏi ở lệnh 41: "nến chạm zone" là tín hiệu gì

Không phải tín hiệu. Đó chỉ là nhãn tôi gắn cho nến đầu tiên chạm lại zone trong setup "retest zone đã phá"; nó không cho biết bên nào thua. Bản 8, 9 có đòi
thêm "một bóng của bên thua bị kẹt trong ba nến gần nhất" nhưng điều kiện quá lỏng: ở lệnh 41 nó nhận một bóng buy nổ trên nến ĐANG GIẢM lúc 06:12, khi
giá đã rời zone đi xuống — không có phe buy nào vừa đẩy giá lên rồi thất bại. Bản 10 bỏ nhãn đó; lệnh retest chỉ còn khi chỉ ra được bóng của bên thua, và
trang đánh dấu đúng bóng ấy.

## 3. Luật mới

**Tín hiệu — `v10.signals10`**

1. **Stop-loss ngay trên bóng trap**: giá chấm bóng vẽ trên chart (mức nhiều khối lượng nhất trong hàng) + 0,25 điểm (1 tick). Nhiều bóng thì bóng xa nhất.
2. **Nến xác nhận bằng delta mạnh**: chưa đóng vượt thân nến trap vẫn nhận nếu đã vào trong thân, |delta| ≥ trung bình 20 nến và râu phía đóng cửa ≤ 1/4 biên độ.
3. **Test xong chuỗi mất cân bằng rồi đóng mạnh hẳn**: trong 2 nến sau nến test, thân ≥ nửa biên độ, râu ≤ 1/3, đóng vượt mọi nến từ nến test và vượt mép gần
   của chuỗi; không cần bóng, delta chỉ cần không ngược lệnh quá 5 % trung bình. Mỗi chuỗi lấy nến xác nhận sớm nhất.
4. **Retest zone đã phá phải thấy rõ bên thua**: bóng bên thua (trong 3 nến gần nhất, cả hàng nằm sau giá đóng) phải là bóng trap trong râu, hoặc nổ trên nến đang
   đẩy ngược lệnh, hoặc nổ ngay trên nến xác nhận (bị hấp thụ).
5. **Trần stop-loss theo biên độ**: 30 điểm, hoặc 1,6 lần biên độ trung bình 20 nến nếu lớn hơn. Chỉ 8 trong 381 lệnh có stop-loss từ 30 điểm.

**Theo thứ tự thời gian — `v10.loc10`**

6. **Ba lệnh thua liên tiếp ở một zone thì bỏ zone đó** tới khi zone hết hạn. Chỉ đếm lệnh đã đóng trước khi nến xác nhận mới đóng.
7. **Một lần thất bại một lệnh** (tôi suy ra từ "vào ở nến xác nhận đầu tiên", "vào muộn quá"; người học chưa nói thẳng): cùng zone, cùng phía, mà bằng chứng mới nhất
   không mới hơn nến xác nhận của lệnh đã vào thì không vào thêm.

**Bối cảnh — `bc10.nhom10`**

8. **Giá đã ở zone quá lâu**: cộng dồn quá 120 nến M1 (2 giờ) chạm zone thì bỏ zone. Lệnh chấm đúng: nhiều nhất 120 nến; lệnh bị chê: ít nhất 134.
9. **Momentum mạnh thì không đánh ngược**: nhịp đi tới zone nhanh hơn nhịp ngược trước đó VÀ 10 nến cuối đi ròng ≥ 5 lần biên độ trung bình. Lệnh chấm đúng: cao
   nhất 4,4; lệnh 12: 5,55. Luật rút từ đúng một ca, và "chờ cấu trúc đảo chiều rồi mới vào" mới làm được vế đầu (không vào), chưa có vế sau.

## 4. Đối chiếu bốn vòng nhận xét — `r31_ban10.DOI_CHIEU`, `out/ban10_do.txt` mục 2, 3

64 dòng (36 phải có lệnh, 28 phải không có). Năm dòng cũ được thay bằng nhận xét mới: 748 bản 7 và 588 bản 6 nay được chấm "Vào đúng"; 744 bản 7 là lệnh 22:12;
620 bản 6 (sell 09:19 ngày 03/07, vòng trước "Vào đúng") nay rơi vào luật ba lệnh thua; 742 đổi giá stop-loss.

**Dòng duy nhất chưa đạt: lệnh 561 bản 6** (buy 07:59 ngày 02/07, "Vào lệnh chính xác") — vẫn là lệnh cùng hướng giá đã đi tới zone nên bị tắt. Nhận xét #12 nói đúng
thời điểm đó momentum tăng đang mạnh, khớp với lý do người học thích lệnh buy này; nhưng cho nó vào là mở lại lệnh đi tiếp qua zone.

## 5. Kết quả đo (giai đoạn học, R:R 1:2)

| | Lệnh | Mỗi ngày | SL giữa | Thắng | Hoà vốn | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|---|
| **Bản 10** | 381 | 5,9 | 11,5 | 40,4 % | 35,1 % | +0,168 | +0,03..+0,32 | 10.517 |
| – một vị thế một lúc | 336 | 5,2 | 11,5 | 39,0 % | 35,1 % | +0,126 | −0,01..+0,27 | 10.342 |
| Bản 9 | 479 | 7,4 | 12,5 | 37,0 % | 35,0 % | +0,073 | −0,03..+0,18 | 10.281 |
| **Ngày chưa nhận xét** (44 phiên từ 18/08): bản 10 | 329 | 7,5 | 11,0 | 37,4 % | 35,2 % | +0,071 | −0,05..+0,19 | 10.280 |
| – bản 9 | 426 | 9,7 | 12,25 | 36,6 % | 35,0 % | +0,059 | −0,03..+0,16 | 10.302 |
| Ngày đã nhận xét (21 phiên trước 18/08): bản 10 | 52 | 2,5 | 16,6 | 59,6 % | 34,7 % | +0,781 | +0,35..+1,04 | 11.015 |
| – bản 9 | 53 | 2,5 | 14,75 | 39,6 % | 34,8 % | +0,179 | −0,45..+0,73 | 10.237 |

- **Đọc bảng này thế nào:** luật được viết để sửa các lệnh ở ngày đã nhận xét nên 59,6 % ở đó là đương nhiên. Ở ngày chưa nhận xét, bản 10 trừ bản 9 là +0,8 điểm phần
  trăm (90 %: −2,0..+3,5), R +0,012 (−0,07..+0,10): không tách được khỏi 0. Nửa sau giai đoạn học thắng 34,9 %, đúng bằng hoà vốn.
- Chuỗi thua dài nhất 11 lệnh (bản 9: 12); lùi sâu nhất 17,7R (bản 9: 20,9R).
- **Từng luật một mình trên ngày chưa nhận xét** (`out/ban10_do.txt` mục 4): khá nhất là bỏ zone giá ở quá lâu (+0,082 so với +0,059 R mỗi lệnh); các luật khác đều trong
  khoảng ±0,011. Nhóm bị bỏ vì giá ở zone quá lâu: 44 lệnh, 27,3 %; riêng ngày chưa nhận xét 36 lệnh, 33,3 %.
- **Ba lệnh thua thì bỏ zone**: 69 lệnh bị bỏ thắng 36,2 %, R +0,04 — ngang các lệnh khác, không tệ hơn. Luật này giữ vốn và kỷ luật, số đo không cho thấy nó làm tăng lãi.
- **Stop-loss sát bóng**: trên cùng 359 tín hiệu, thắng 39,6 % ở cả hai cách đặt, R −0,010 (−0,07..+0,05): không tốt lên cũng không xấu đi. Giữ theo yêu cầu người học.

## 6. Hệ quả cần người học biết

1. **#42** (sell 17/08 07:06, "Vào đúng") từ thắng thành thua: giá lên chạm đúng stop-loss 30.225,00 rồi mới rơi. Cách bóng 0,5 điểm thì cứu được lệnh này
   nhưng làm #43 thua trở lại.
2. Lệnh 12:03 (#20) và lệnh 22:12 (#3) nay đã có: 22:12 thắng, 12:03 thua (giá lên 30.159,75, thiếu 2 tick là chạm đích 30.160,25).
3. Luật ba lệnh thua nhạy với từng tick: đặt stop-loss xa thêm 0,5 điểm thì lệnh 05:09 ngày 02/07 thành lệnh thua, zone đủ ba lệnh thua và bị bỏ, mất luôn bốn lệnh
   thắng sau đó (ba lệnh đã chấm đúng). Và luật chỉ đếm lệnh ĐÃ ĐÓNG: sáng 03/07 zone vẫn thua bốn lệnh vì lệnh thứ ba chưa đóng khi lệnh thứ tư được vào.
4. Mười hai lệnh mới trong những ngày đã nhận xét mà người học chưa thấy: trang bản 10 số 1, 9, 11, 15, 16, 20, 38, 40, 42, 43, 44, 45 (bộ lọc "Lệnh mới so với trang bản 9").

## 7. Hạn chế

- Nhận xét nằm trong năm phiên, chấm sau khi đã thấy giá chạy. Cần NQ sau 11/12/2026 để kiểm mù; giai đoạn 2 chưa chấm với bản 4 – 10.
- Luật 2, 3, 5, 9 mỗi luật rút từ đúng một ca.

## 8. File, test, chạy lại

```
cd corven-ea/scalp
python r31_ban10.py              # -> out/ban10_do.txt
python ve_v10.py                 # -> out/xem_lenh_v10.html
python -m pytest tests/test_v10.py tests/test_bc10.py tests/test_r31.py tests/test_ve_v10.py -q      # 75 test
```
