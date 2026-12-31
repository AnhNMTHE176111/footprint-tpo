# SPEC bản 8 — một mục "Tại zone", tám thay đổi ở tín hiệu, zone đã thành vùng giá trị thì đứng ngoài

Ngày 2026-12-31. Nguồn yêu cầu: `nhan-xet-lenh-v7-vong1.csv` ở gốc repo — nhận xét của người học trên 14 lệnh của trang
`out/xem_lenh_v7.html` (bản 7; các ngày 30/06, 01/07, 02/07), một lệnh bỏ lỡ, một câu hỏi cần đo (stop-loss ngay tại bóng trap) — và lời dặn
kèm theo: "đừng phân tách lệnh tại zone thành tại zone quay đầu và zone đi tiếp nữa, gom chung lại tại zone để tôi phân tích".

Một câu: bản 8 khớp 14 / 15 ca kiểm rút từ nhận xét (ca còn lại — lệnh 748 — không viết được thành luật không nhìn tương lai, mục 8.1); mục
"Tại zone" gộp có 754 lệnh, thắng 35,8 % (hoà vốn 34,9 %), R mỗi lệnh +0,048 với khoảng 90 % còn chứa số 0 — CHƯA có gì được kiểm định (mục 6).

## 0. Quy ước

- Như SPEC-BAN7.md mục 0: chỉ NQ, chỉ giai đoạn học (65 phiên, 18/06 → 16/10/2026), không nhìn tương lai, lệnh vào market ở giá mở nến kế nến
  xác nhận, đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm như bản 6. Giai đoạn 2 chưa mở.
- Bản 7 đóng băng. Code mới ở file mới: `v8.py` (tín hiệu), `bc8.py` (bối cảnh), `r28_ban8.py` (đo), `ve_v8.py` (trang). Không file cũ nào bị
  sửa; trang `out/xem_lenh_v7.html` không dựng lại; `v8.signals8(**v8.CU7)` ra đúng từng dòng của `v7.signals7` (có test).
- Tham số chọn để tái hiện nhận xét (ca kiểm ở mục 5), KHÔNG chọn theo tỉ lệ thắng. Vòng này không có giả thuyết viết trước; phép đo duy nhất
  được đặt hàng là câu hỏi về stop-loss của lệnh 759 (mục 7).
- Giờ là giờ VN. Cột giờ của file nhận xét là nến VÀO lệnh; trong tài liệu này giờ của một lệnh là giờ NẾN XÁC NHẬN (sớm hơn 1 phút), trừ khi
  ghi khác. Giá là giá trên trang (trước 15/09 thấp hơn giá trong bộ đệm 294 điểm).
- Số lệnh: "lệnh 748" = số trên trang bản 7 (số người học dùng); "#787" = số trên trang bản 8.

## 1. Đọc từng nhận xét

| Lệnh bản 7 | Nến xác nhận | Người học | Đọc ra | Bản 8 |
|---|---|---|---|---|
| 666 buy | 30/06 20:25 | Vào đúng | giữ | #698, Tại zone |
| 736 buy | 01/07 19:55 | Vào đúng | giữ (retest zone đã phá, có bóng sell bị kẹt) | #778, Tại zone |
| 740 sell | 01/07 20:56 | Không nên vào: "biên độ đang rất mạnh", "nến cf có delta chỉ là −3 gần bằng 0 trong khi xung quanh delta rất lớn" | hai lý do riêng → thay đổi 1 và 2 | không còn lệnh |
| 742 buy | 01/07 21:37 | Vào sớm / muộn: "entry ngay nến 21h36… nổ bóng trong thân nến + đóng mạnh + delta đẹp. Sl đặt dưới bóng trap" | nến xác nhận mạnh được nhận sớm hơn; stop-loss luôn sau bóng → thay đổi 3 và 4 | #781: xác nhận 21:36, vào 30.228,50, stop-loss 30.212,00 (bản 7: vào 30.253,50, stop-loss 30.227,50, thua) |
| 743 sell | 01/07 22:06 | Sai hướng: giá mới phá qua zone chứ chưa đi hẳn, hai đáy 21:46 và 21:58 có phân kỳ CVD, giá bứt range 22:04 rồi test + trap 22:09 → hướng đúng là buy | cách người học đọc HƯỚNG tại zone; chưa viết thành luật (mục 8.3) | #782, vẫn ở Tại zone |
| 744 buy | 01/07 22:10 | Vào sớm / muộn (không ghi nến nào) | không đủ thông tin (mục 8.2) | không còn lệnh |
| 746 buy | 01/07 22:56 | Vào đúng | giữ | #784, Tại zone |
| 748 buy | 01/07 23:12 | zone "VAL hôm qua" bị quét qua quét lại, tạo thành range, giá ở lâu → đã thành vùng giá trị, "phải loại bỏ các entry tại đây" kể cả hai hướng | luật zone hết hiệu lực (mục 2) | #787 VẪN CÒN: zone chỉ hết hiệu lực từ 23:17 (mục 8.1); 8 lệnh sau đó tại zone này bị loại |
| 758 buy | 02/07 03:37 | "khi sang zone mới chạm lại thì nó lại có hiệu lực ngay" | hết hiệu lực là chuyện của TỪNG zone | #798, Tại zone |
| 759 sell | 02/07 05:09 | hụt đích rồi dính stop-loss; yêu cầu đo: đặt stop-loss ngay tại bóng trap thì tỉ lệ tốt lên hay xấu đi | phép đo ở mục 7 | #799, giữ nguyên stop-loss |
| (bỏ lỡ) sell | 02/07 05:44 | "trap 5h36 và entry tại 5h44, lệnh vẫn đang ở zone và thuận bias" | chờ nến xác nhận lâu hơn, nến chưa đạt thì tìm tiếp → thay đổi 6 | #802: vào 30.104,75, stop-loss 30.114,00 |
| 760 sell | 02/07 06:00 | "rất tốt" | giữ | #803 |
| 762 sell | 02/07 06:11 | Vào sớm / muộn: "entry tại nến trap luôn nhé" | nến trap 06:09 tự xác nhận → thay đổi 5 | #805: xác nhận 06:09, vào 30.081,75, stop-loss 30.093,75 |
| 766 sell | 02/07 07:18 | "nến chạm zone thì sao, làm gì có tín hiệu phe nào thất bại đâu" | retest zone đã phá phải có bên thất bại → thay đổi 8 | không còn lệnh |
| 768 buy | 02/07 07:46 | "tín hiệu là trap sell ở 7h44 nhé" | nến trap 07:44 không được chết vì nến 07:45 đóng thấp hơn đáy nó 1 điểm → thay đổi 7 | #810: bóng trap + retest, stop-loss 30.010,00 sau bóng (bản 7: 30.005,50 sau râu) |

Mười lăm ca kiểm ở mục 5 lấy từ bảng này (hai dòng 742 và 762 mỗi dòng sinh hai ca: phải có lệnh ở nến mới, phải mất lệnh ở nến cũ).

## 2. Bối cảnh bản 8 — `bc8.py`

**Một mục "Tại zone".** Lệnh tại zone = giá đang ghé một zone theo luật ghé zone của bản 7 (SPEC-BAN7.md mục 2: zone còn hạn, sau nến ra xa
gần nhất đã có nến chạm zone, cụm nến của tín hiệu chạm zone hoặc nằm quá zone về phía bên kia). Buy hay sell, ngược hay cùng hướng giá đã đi tới,
đều vào chung mục `zone`. Điều kiện "zone không xa hơn stop-loss" của bản 7 cũng bỏ. Hướng giá tới, lần quay lại sau khi phá, vị trí giá đóng vẫn
được tính (các cột `zv_*`) để ghi lên trang và để lọc — không dùng để chặn lệnh.

**Zone đã thành vùng giá trị** (lệnh 748). Câu của người học có ba ý: quét qua quét lại · tạo thành range · giá ở lâu. Viết thành hai điều kiện
đo được, cả hai phải đúng tại nến xác nhận:

1. *Quét qua quét lại*: từ lúc zone được biết, giá ĐÓNG CỬA đã đổi bên qua zone ít nhất `N_QUA = 4` lần (nến đóng trên zone là bên trên, đóng
   dưới zone là bên dưới, đóng trong zone thì bỏ qua; đổi bên = một lần xuyên).
2. *Tạo thành range*: sau lúc zone được biết đã có một range đẹp M1 (`vung.range_m1`, loại đang vẽ trên trang) được xác nhận mà hộp lúc xác nhận
   đè lên zone. Range chỉ tính từ nến nó được XÁC NHẬN, không tính từ nến đầu của hộp — tính từ nến đầu là nhìn tương lai.

Đạt cả hai thì zone hết hiệu lực từ nến đó tới lúc hết hạn; tín hiệu tại zone xếp vào mục `zone_gt` — không vào, kể cả khi thuận cấu trúc. Zone
khác không bị ảnh hưởng (lệnh 758). "Giá ở lâu" không thành điều kiện riêng: số nến đóng trong zone, số nến chạm zone ở lệnh 748 (37 và 57) thấp
hơn ở nhiều lệnh đã được chấm đúng (lệnh 19:02 ngày 02/07: 84 và 120).

| Cột `nhom` (xét theo thứ tự) | Điều kiện | Vào? |
|---|---|---|
| `zone` — Tại zone | đang ghé một zone còn hiệu lực | có |
| `zone_gt` — Zone đã thành vùng giá trị | đang ghé một zone đã hết hiệu lực | KHÔNG |
| `range` — Đang trong range | như bản 6 | không |
| `pha_range` — Phá range rồi retest | như bản 6 | có |
| `thuan_ct` — Thuận cấu trúc | như bản 6 | có |
| `khac` — Không có bối cảnh | còn lại | không |

`bc8.context8` = mọi cột của `bc7.context7` (cột `nhom` của bản 7 đổi tên thành `nhom7`) + `zv_qua` (số lần đã xuyên), `zv_gt`, `zv_gt_tu`,
`zv_gt_rid`, `nhom`, `hop8`. Mốc hết hiệu lực còn nằm ở tương lai thì không được ghi ra cột nào (có test cắt cụt).

## 3. Tín hiệu bản 8 — `v8.py`

Tám thay đổi; mỗi thay đổi có công tắc để đo riêng (mặc định = luật đang dùng; `v8.CU7` = tắt hết = bản 7).

1. **Cửa delta của nến xác nhận** (lệnh 740). |delta| của nến xác nhận ≥ `K_DL = 5 %` của |delta| trung bình 20 nến trước nó. Nến 20:56: 3 / 121
   = 2,5 %. Áp cho mọi loại bằng chứng, kể cả nến trap tự xác nhận và retest zone đã phá.
2. **Biên độ quá lớn thì đứng ngoài** (lệnh 740). Biên độ trung bình 20 nến tại nến xác nhận từ `AR_CAP = 30` điểm trở lên thì không có lệnh
   (bằng mức stop-loss tối đa). Lệnh 740: 40,9 điểm.
3. **Nến xác nhận mạnh không cần đóng vượt thân nến trap** (lệnh 742). Nến chưa đóng vượt mép xa của thân nến trap vẫn là nến xác nhận khi: có
   bóng phe thắng chạm thân, râu phía đóng cửa ≤ 1/3 biên độ, và đã đóng vượt mép GẦN của thân nến trap. Nến 21:36 đóng 30.228,50; thân nến trap
   21:35 từ 30.214,25 tới 30.236,50.
4. **Stop-loss luôn sau bóng trap** (lệnh 742; trước đó lệnh 12 bản 4, lệnh 556 bản 6). Bỏ ngoại lệ của bản 5 – 7 (nến xác nhận lập cực trị mới,
   hoặc nến trap đã bị thò râu qua, thì dời stop-loss ra sau râu nến xác nhận). Stop-loss = mép ngoài của bóng trap xa nhất của các nến từ nến
   trap tới nến xác nhận, cách 1 điểm. Hệ quả: stop-loss có thể nằm PHÍA TRONG râu nến xác nhận (lệnh #781: stop-loss 30.212,00, đáy nến xác
   nhận 30.203,50) — trang ghi rõ ở dòng "SL đặt" và có bộ lọc "SL đã bị chạm qua trước khi vào lệnh" (1.181 lệnh).
5. **Nến trap tự xác nhận nhờ bóng phe thắng** (lệnh 762). Điều kiện "thân ≥ nửa biên độ" của bản 7 thành "thân ≥ nửa biên độ HOẶC có bóng phe
   thắng chạm thân". Giữ: thân + delta thuận lệnh, râu phía đóng cửa ≤ 1/3 biên độ, không phải phía râu ngắn của nến hai râu. Nến 06:09: thân
   46 % biên độ, có bóng sell trong thân, delta −69.
6. **Chờ nến xác nhận tới 8 nến, nến chưa đạt "bên thắng" thì tìm tiếp** (lệnh bỏ lỡ 05:44). (a) Điều kiện "bên thắng" của lệnh bóng trap xét
   ngay lúc tìm nến xác nhận; trước đây nến đầu tiên đạt hình dạng là nến chốt, không đạt "bên thắng" thì mất cả nến trap (nến 05:38 làm mất
   lệnh 05:44). (b) `G_TRAP` 5 → 8 nến: 05:36 → 05:44 đúng 8 nến.
7. **Luật huỷ nến trap nới 1 điểm** (lệnh 768). Nến trap chỉ hết hiệu lực khi có nến ĐÓNG CỬA vượt râu nến trap quá `KILL_TOL = 1` điểm (bằng
   khoảng đệm của stop-loss). Nến trap đã bị thò râu qua thì nến xác nhận vẫn phải đóng vượt mọi nến từ nến trap (luật bản 7).
8. **Retest zone đã phá phải có bên thất bại** (lệnh 766). Bằng chứng thứ sáu của bản 7 nay đòi thêm: trong 3 nến trước nến xác nhận hoặc ở
   chính nó có ít nhất một bóng của phe thua mà cả hàng 8 tick của bóng nằm sau giá đóng của nến xác nhận (bóng bị kẹt). Bốn lần retest đã
   được chấm đúng (19:55, 22:56 ngày 01/07; 07:46, 19:02 ngày 02/07) đều có bóng như vậy; lệnh 766 không có bóng nào.

Không đổi: bóng trap rộng, nến hai râu, phân kỳ `CV_BACK = 3`, bốn loại bằng chứng còn lại, cách gộp, stop-loss ≤ 3 lần biên độ trung bình và
dưới 30 điểm, giờ cấm.

`v8.signals8` → mọi tín hiệu; `v8.bang_review` → mọi tín hiệu kèm bối cảnh và bảng đã chấm (dùng chung với trang); `v8.ban8` → lệnh của bản 8.

## 4. Phương án đã cân nhắc

| Vấn đề | Phương án | Chọn | Lý do |
|---|---|---|---|
| Mốc cửa delta | 3 · 5 · 10 · 20 % | 5 % | nằm giữa ca bị chê (2,5 %) và nến xác nhận yếu nhất từng được chấm đúng (7 %); 10 % làm mất 1 trong 25 lệnh tại zone đã chấm đúng, 20 % mất 2 |
| Mốc biên độ | 20 · 25 · 30 · 40 điểm | 30 | 25 điểm làm mất hai lệnh đã chấm đúng (19:55 và 21:36 ngày 01/07), 20 điểm mất ba; 30 = mức stop-loss tối đa đang dùng |
| Lệnh 740: cần luật nào | chỉ 1 · chỉ 2 · cả hai | cả hai | người học nêu hai lý do riêng; mỗi luật một mình đã đủ bỏ lệnh 740, tắt cả hai thì lệnh quay lại |
| Lệnh 742 | (a) nhận mọi nến đóng vượt mép gần thân nến trap; (b) chỉ nhận khi nến xác nhận có bóng phe thắng chạm thân + râu ≤ 1/3 | (b) | đúng ba thứ người học kể ở nến 21:36; (a) nhận cả nến yếu |
| Stop-loss khi nến trap đã bị thò râu qua | sau râu nến xác nhận (bản 5 – 7) · luôn sau bóng | luôn sau bóng | lời dặn "Sl đặt dưới bóng trap" lặp lại lần thứ ba; đo: R các lệnh được vào −0,028 so với −0,044 khi giữ ngoại lệ cũ |
| Lệnh 762 | hạ mốc thân xuống 46 % · thêm đường "có bóng phe thắng chạm thân" | đường bóng | hạ mốc thân là chỉnh số theo một ca; bóng trong thân là thứ người học vẫn gọi là dấu hiệu bên thắng |
| Lệnh 05:44 | chỉ nới 8 nến · chỉ xét "bên thắng" lúc tìm · cả hai | cả hai | thiếu một trong hai thì lệnh 05:44 không có |
| Số nến chờ | 6 · 8 · 10 | 8 | 6 mất lệnh 05:44; 10 không cần cho ca nào |
| Lệnh 768 | bỏ luật huỷ · nới 1 · 2 · 4 điểm | nới 1 điểm | mức nới nhỏ nhất tái hiện được ca; bỏ hẳn: 2.544 lệnh được vào, R −0,045 (bản 8: −0,028) |
| Lệnh 766 | đòi bóng phe thua bị kẹt · đòi phân kỳ / hấp thụ | bóng bị kẹt | là thứ có ở cả bốn lần retest đã được chấm đúng và không có ở lệnh 766 |
| Zone hết hiệu lực: số lần xuyên | 2 · 3 · 4 · 5 · 6 · 8 (kèm range) | 4 | 2 và 3 đụng 1 lệnh đã chấm đúng (lệnh 666: zone có range, mới xuyên 3 lần); từ 4 trở lên không đụng lệnh nào; lấy mốc thấp nhất |
| Zone hết hiệu lực: có cần range | cần · không cần | cần | không cần range, xuyên ≥ 4 lần: lệnh 748 bị loại nhưng 9 trong 25 lệnh đã chấm đúng bị loại theo; nâng lên ≥ 6 hay ≥ 8 lần thì lệnh 748 lại còn mà vẫn đụng 7 và 1 lệnh |
| Loại range dùng cho luật trên | range đẹp M1 · range thô M1 · range M5 | range đẹp M1 | hai loại kia loại được lệnh 748 nhưng loại luôn lệnh 746 ("Vào đúng", cùng zone, 16 phút trước) và 5 – 7 lệnh đã chấm đúng khác |
| Đệm stop-loss sau bóng trap | qua râu · 2 · 1 · 0,5 · 0,25 · 0 · −0,75 · −1,75 điểm | 1 (giữ) | mục 7 |

## 5. Ca kiểm (`r28_ban8.py`: `CA`, `DE_NGO`, `DUNG`; `r27_ban7.py`: `BO_LO`, `DA_CHAM`)

**5.1 Mười lăm ca của vòng này — đạt 14.**

| Nến xác nhận | Phải ra | Bản 8 | Mất khi tắt thay đổi |
|---|---|---|---|
| 30/06 20:25 buy | lệnh ở Tại zone | #698 | |
| 01/07 19:55 buy | lệnh ở Tại zone | #778 | |
| 01/07 20:56 sell | không có lệnh | không có | 1 và 2 cùng tắt |
| 01/07 21:36 buy | lệnh ở Tại zone, có bóng trap, stop-loss 30.212,00 | #781, thắng | 3; hoặc 4 (stop-loss khác) |
| 01/07 21:37 buy | không có lệnh | không có | |
| 01/07 22:56 buy | lệnh ở Tại zone | #784 | |
| 01/07 23:12 buy | không được vào | **#787 vẫn ở Tại zone — CHƯA ĐẠT** | |
| 02/07 03:37 buy | lệnh ở Tại zone | #798 | |
| 02/07 05:09 sell | lệnh ở Tại zone, có bóng trap | #799 | |
| 02/07 05:44 sell | lệnh ở Tại zone, có bóng trap | #802, thắng | 6a hoặc 6b |
| 02/07 06:00 sell | lệnh ở Tại zone | #803 | |
| 02/07 06:09 sell | lệnh ở Tại zone, nến trap tự xác nhận | #805, thắng | 5 |
| 02/07 06:11 sell | không có lệnh | không có | 5 |
| 02/07 07:18 sell | không có lệnh | không có | 8 |
| 02/07 07:46 buy | lệnh ở Tại zone, có bóng trap | #810, thắng | 7 |

**5.2 Vòng 4 không được hỏng.** Tám lệnh bỏ lỡ của vòng 4 đều còn, đúng nến, đúng phía. 25 lệnh bản 6 được nhắc: 23 còn nguyên nến xác nhận, 2
xác nhận sớm hơn trên cùng nến trap (lệnh 1; lệnh 558 nay là #805 ở nến 06:09), 0 mất. 25 lệnh tại zone đã được chấm đúng ở cả hai vòng đều nằm
ở mục Tại zone (không lệnh nào rơi vào mục zone đã thành vùng giá trị).

**5.3 Hai lệnh có nhận xét nhưng không thành luật**: 743 và 744 (mục 8.2, 8.3).

## 6. Kết quả đo (giai đoạn học; bảng đầy đủ: `out/ban8_do.txt`, KET-QUA.md mục 4p)

4.994 tín hiệu, 4.882 lệnh chấm được. Hoà vốn 34,9 %.

| | Lệnh | Mỗi ngày | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|
| Bản 7 (ba bối cảnh được vào) | 2.162 | 33,3 | 32,2 % | −0,059 | −0,11..−0,01 | 8.964 |
| Bản 7, tại zone cả hai hướng | 1.061 | 16,3 | 33,4 % | −0,022 | −0,10..+0,05 | 9.812 |
| **Bản 8 (ba bối cảnh được vào)** | 2.374 | 36,5 | 33,4 % | −0,028 | −0,08..+0,03 | 9.461 |
| **– Tại zone** | 754 | 11,6 | 35,8 % | +0,048 | −0,04..+0,14 | 10.294 |
| – Phá range rồi retest | 42 | 0,6 | 26,2 % | −0,232 | −0,59..+0,11 | 9.921 |
| – Thuận cấu trúc | 1.578 | 24,3 | 32,4 % | −0,059 | −0,12..+0,01 | 9.246 |
| Không vào: zone đã thành vùng giá trị | 283 | 4,4 | 30,0 % | −0,113 | −0,23..+0,01 | 9.741 |
| Không vào: đang trong range | 518 | 8,0 | 33,2 % | −0,024 | −0,12..+0,08 | 9.900 |
| Không vào: không có bối cảnh | 1.707 | 26,3 | 32,5 % | −0,059 | −0,12..−0,00 | 9.189 |
| Bản 8, một vị thế một lúc | 1.811 | 27,9 | 33,0 % | −0,038 | −0,09..+0,02 | 9.449 |

- Bản 8 trừ bản 7 (lệnh được vào): thắng +1,2 điểm phần trăm (90 %: −0,1..+2,4), R +0,031 (−0,01..+0,07). Tại zone bản 8 trừ tại zone bản 7
  (cả hai hướng): +2,4 điểm phần trăm (+0,7..+4,2), R +0,070 (+0,02..+0,12).
- **Tại zone chưa đạt "có dấu hiệu"**: thắng trên hoà vốn ở cả hai nửa (36,6 % và 35,3 %) nhưng cận dưới khoảng 90 % của R là −0,04.
- Zone còn hiệu lực trừ zone đã thành vùng giá trị: thắng +5,8 điểm phần trăm (+1,0..+10,5), R +0,162 (+0,02..+0,29). Luật này viết từ một ca
  (lệnh 748), mốc chọn sao cho không đụng lệnh đã chấm đúng — số trên đo trên chính dữ liệu đó.
- Trong mục Tại zone (để người học phân tích, bản 8 KHÔNG lọc theo các dòng này):

| Nhóm con | Lệnh | Thắng | R mỗi lệnh | 90 % của R |
|---|---|---|---|---|
| lệnh ngược hướng giá đã đi tới zone | 443 | 36,8 % | +0,068 | −0,04..+0,17 |
| lệnh cùng hướng giá đã đi tới zone | 311 | 34,4 % | +0,020 | −0,14..+0,20 |
| lần quay lại đầu tiên sau khi zone bị phá | 300 | 38,0 % | +0,103 | −0,04..+0,25 |
| nến xác nhận đóng trong zone | 370 | 33,5 % | −0,016 | −0,14..+0,12 |
| nến xác nhận đóng đã xuyên qua zone | 135 | 32,6 % | −0,073 | −0,32..+0,19 |
| nến xác nhận đóng còn ở phía giá tới | 249 | 41,0 % | +0,209 | +0,07..+0,35 |
| zone chưa bị giá đóng cửa xuyên qua lần nào | 204 | 39,2 % | +0,151 | +0,00..+0,30 |
| zone đã bị xuyên 1 – 3 lần | 376 | 35,4 % | +0,033 | −0,09..+0,16 |
| zone đã bị xuyên từ 4 lần, chưa có range đè lên | 174 | 32,8 % | −0,040 | −0,24..+0,15 |
| có bóng trap | 615 | 35,1 % | +0,023 | −0,07..+0,11 |
| chỉ có retest zone đã phá (có bóng phe thua bị kẹt) | 47 | 48,9 % | +0,460 | +0,11..+0,79 |

  Ngược hướng trừ cùng hướng: +2,4 điểm phần trăm (−4,9..+9,1) — không tách được. Ba dòng có cận dưới trên 0 (giá đóng còn ở phía giá tới; zone
  chưa bị xuyên; retest có bóng bị kẹt) là ba dòng trong hơn chục dòng cùng soi một lúc trên dữ liệu đã dùng để viết luật: ghi lại để theo dõi,
  không phải kết quả kiểm định.
- Từng thay đổi, cộng dồn, tính trên lệnh mới có thêm (mọi bối cảnh): thay đổi 3 thêm 147 lệnh (thắng 36,1 %, R +0,034); 5 thêm 199 lệnh (32,2 %,
  R −0,116, khoảng 90 % −0,23..−0,00); 6b thêm 189 lệnh (31,2 %, −0,083); 7 thêm 84 lệnh (27,4 %, −0,202). Bỏ riêng từng thay đổi khỏi bản 8 thì R
  các lệnh được vào đi từ −0,024 tới −0,044 (bản 8: −0,028): không thay đổi nào tách được khỏi nhiễu. Thay đổi 5, 6b và 7 thêm lệnh dưới hoà vốn —
  chúng có mặt vì nhận xét, không vì số.

## 7. Stop-loss ngay tại bóng trap (yêu cầu ở nhận xét lệnh 759)

Cách đo: giữ nguyên từng lệnh (cùng nến xác nhận, cùng giá vào), chỉ dời stop-loss; đích luôn bằng 2 lần stop-loss. So trên TẬP CHUNG = các lệnh
chấm được ở mọi cách đặt. "Mép ngoài của bóng" = mép xa giá vào của hàng 8 tick chứa bóng trap xa nhất.

Lệnh tại zone có bóng trap — 632 tín hiệu, 562 lệnh ở tập chung:

| Stop-loss đặt ở | SL giữa (điểm) | Thắng | R mỗi lệnh | 10.000 $ sau 1 tháng | So với đang dùng: R (90 %) |
|---|---|---|---|---|---|
| qua râu xa nhất của cụm nến + 1 điểm | 14,0 | 35,1 % | +0,048 | 10.219 | −0,005 (−0,05..+0,05) |
| mép ngoài của bóng + 2 điểm | 12,75 | 35,1 % | +0,030 | 10.137 | −0,023 (−0,05..+0,01) |
| **mép ngoài của bóng + 1 điểm (đang dùng)** | 11,75 | 35,9 % | +0,053 | 10.240 | |
| mép ngoài + 0,5 điểm | 11,25 | 35,9 % | +0,047 | 10.215 | −0,005 (−0,04..+0,02) |
| mép ngoài + 1 tick | 11,0 | 35,1 % | +0,019 | 10.087 | −0,034 (−0,08..+0,01) |
| ngay mép ngoài của bóng | 10,75 | 35,4 % | +0,028 | 10.129 | −0,024 (−0,08..+0,02) |
| giữa hàng của bóng | 10,0 | 35,6 % | +0,020 | 10.092 | −0,033 (−0,09..+0,02) |
| mép trong của bóng | 9,0 | 35,2 % | −0,005 | 9.976 | −0,058 (−0,13..+0,01) |

Nhóm rộng hơn cho cùng chiều và rõ hơn: mọi lệnh bóng trap được vào (1.831 lệnh): + 1 tick R −0,023 (−0,04..−0,00), mép trong −0,050
(−0,09..−0,02); mọi tín hiệu bóng trap (3.701 lệnh): + 1 tick −0,022 (−0,03..−0,01), ngay mép ngoài −0,017 (−0,03..−0,00), giữa hàng −0,030
(−0,05..−0,01), mép trong −0,035 (−0,06..−0,01). Dựng lại cả bảng tín hiệu với đệm 0,25 / 0 điểm: R lệnh tại zone có bóng trap +0,001 / +0,006
so với +0,023; lệnh được vào −0,045 / −0,038 so với −0,028.

Riêng lệnh 759: vào 30.080,75, stop-loss 30.095,75, đích 30.050,75 → thua. Với đệm từ 0,5 điểm trở xuống (stop-loss ≤ 30.095,25, đích gần hơn)
lệnh này thắng. Một lệnh đổi kết quả, nhưng trên cả nhóm thì kéo stop-loss sát bóng KHÔNG tốt lên: tại zone hơi xấu đi trong vùng nhiễu, nhóm
rộng xấu đi rõ. Theo đúng lời dặn ("nếu xấu đi thì để như cũ"): giữ mép ngoài của bóng + 1 điểm.

## 8. Ngoại lệ, hạn chế, điều cần người học quyết

1. **Lệnh 748 chưa loại được.** Zone "VAL hôm qua" 30.197 – 30.239: xuyên lần thứ tư lúc 22:03; range 22:47 → 23:50 được xác nhận lúc 23:17 ⇒
   hết hiệu lực từ 23:17. Lệnh 748 xác nhận lúc 23:12, năm phút trước mốc đó, nên vẫn còn (#787), cùng hai lệnh sell 23:04 và 23:09 (#785, #786).
   Tám lệnh tại zone này từ 23:54 tới 02:11 bị loại. Không có luật không nhìn tương lai nào trong các luật đã thử loại được 748 mà giữ được
   lệnh 746: lúc 22:56 (lệnh 746, "Vào đúng") và lúc 23:12 zone ở cùng một trạng thái — 4 lần xuyên, 37 nến đóng trong zone, 52 so với 57 nến
   chạm zone. Cần người học nói rõ lúc 23:12 đã thấy gì mà lúc 22:56 chưa thấy.
2. **Lệnh 744** ("Vào sớm / muộn", không ghi nến) không còn: nến 22:10 có delta +2 (1,7 % của trung bình) nên không qua cửa delta — đúng luật
   sinh ra từ lệnh 740; nến 22:11 không phải nến buy; nến 22:12 đủ điều kiện nhưng stop-loss sau bóng 22:09 sẽ là 42,75 điểm, quá mức 30.
   Cần người học cho biết nến nào là nến vào đúng.
3. **Lệnh 743** ("Sai hướng") vẫn ở mục Tại zone (#782, thua). Cách người học đọc hướng ở đây (phân kỳ CVD ở hai đáy + cú phá range + test lại)
   chưa viết thành luật: theo lời dặn, hướng tại zone để người học tự phân tích trên mục gộp.
4. **Lệnh 496 và 561 của bản 6** (đã được chấm đúng, từng thắng) nay thua vì stop-loss luôn sau bóng: 30.051,75 thay cho 30.049,00; 30.100,00
   thay cho 30.095,00. Hệ quả trực tiếp của thay đổi 4.
5. **Zone đã thành vùng giá trị là luật tạm**: viết từ một zone của một ngày; 81 trong 627 zone hết hiệu lực trước hạn; 283 lệnh bị loại nằm ở
   37 zone, 26 phiên.
6. Mọi ca kiểm của vòng này nằm trong ba ngày (30/06 – 02/07) và được chấm sau khi đã thấy giá chạy. Mọi con số đo trên chính giai đoạn dùng để
   viết luật. Luật mới cần NQ sau 11/12/2026 để kiểm mù.
7. Số thứ tự lệnh đổi so với trang bản 7. Trang mới lưu nhận xét dưới khoá riêng và xuất file `nhan-xet-lenh-v8-vong1.csv`.

## 9. File, test, chạy lại

```
cd corven-ea/scalp
python r28_ban8.py      # đo -> out/ban8_do.txt (khoảng 1 phút)
python ve_v8.py         # trang -> out/xem_lenh_v8.html
python -m pytest tests/test_v8.py tests/test_bc8.py tests/test_r28.py tests/test_ve_v8.py -q
```

- `tests/test_v8.py`: từng thay đổi bằng ca dựng tay (mỗi ca có bản lật gương), bản Python thuần viết độc lập so trên số ngẫu nhiên, lật gương,
  cắt cụt; tắt hết công tắc ra đúng bản 7 (hàm lõi, bảng ứng viên, cả bảng tín hiệu thật); 15 ca kiểm; tắt từng thay đổi thì đúng ca ấy hỏng;
  không nhìn tương lai.
- `tests/test_bc8.py`: đếm lần xuyên, mốc hết hiệu lực (ca dựng tay, bản đối chiếu, lật gương, cắt cụt), thứ tự mục, mốc tương lai không lộ ra,
  zone của lệnh 748, luật tạm không đụng 25 lệnh đã chấm đúng.
- `tests/test_r28.py`: hàm lẻ của phần đo; `out/ban8_do.txt` đúng từng chữ với kết quả chạy lại.
- `tests/test_ve_v8.py`: sáu mục và bộ lọc, không còn chữ "đảo chiều" / "đi tiếp" ở tên mục và dòng bối cảnh, dòng stop-loss và "bên thắng",
  trang trong `out/` đúng là trang của mã hiện tại.
- Thử đột biến: 43 chỗ cố ý sửa sai trong bốn file mã, mỗi lần một chỗ — test bắt được cả 43 (một chỗ ban đầu lọt, đã thêm test).

Trang: sáu mục — Tại zone 754 · Phá range rồi retest 42 · Thuận cấu trúc 1.578 · Không vào: zone đã thành vùng giá trị 283 · đang trong range
518 · không có bối cảnh 1.707. Bộ lọc mới: lệnh mới so với bản 7 (682), lệnh liên quan tới nhận xét trên trang bản 7 (12), hai hướng tại zone
(624 ngược / 413 cùng, tính cả mục zone đã thành vùng giá trị), zone đã bị xuyên từ 4 lần (457), stop-loss đã bị chạm qua trước khi vào (1.181).
