# SPEC bản 7 — zone đứng trước, tại zone chỉ đánh đảo chiều; nới bóng trap theo các lệnh bỏ lỡ

Ngày 2026-12-30. Nguồn yêu cầu: `nhan-xet-lenh-v6-vong4.csv` ở gốc repo — nhận xét của người học trên 23 lệnh của trang
`out/xem_lenh_v6.html` (bản 6 vòng 6; các ngày 18/06, 30/06, 02/07, 03/07, 17/08), nhắc thêm lệnh 563 và 564, và chỉ ra 8 lệnh bỏ lỡ.

Một câu: bản 7 khớp cách đọc của người học hơn hẳn bản 6 (có đủ 8 / 8 lệnh bỏ lỡ, tái hiện 28 / 29 lần chấm hướng tại zone), nhưng
KHÔNG thắng nhiều hơn bản 6 — vẫn chưa có lợi thế nào được kiểm định (mục 7).

## 0. Quy ước

- Như SPEC-BAN6.md mục 0: chỉ NQ, chỉ giai đoạn học (65 phiên, tới 16/10/2026), không nhìn tương lai, lệnh vào market ở giá mở nến kế nến
  xác nhận, đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm như bản 6. Giai đoạn 2 chưa mở.
- Bản 6 đóng băng. Code mới nằm ở file mới: `v7.py` (tín hiệu), `bc7.py` (bối cảnh), `r27_ban7.py` (đo), `ve_v7.py` (trang). Hai file cũ
  bị chạm: `v6.py` thêm tham số `cv_back` (mặc định 1 = như cũ) và `ve_sl.template.html` (chú thích của bóng, nhãn SL / TP).
  Trang `out/xem_lenh_v6.html` không dựng lại; mọi script r21 – r26 cho kết quả như trước.
- Tham số của bản 7 chọn để tái hiện nhận xét (ca kiểm ở mục 6), KHÔNG chọn theo tỉ lệ thắng. Giả thuyết ghi trước khi đo (mục 5).
- Giờ là giờ VN. Người học gọi "entry ở cây X" = X là nến xác nhận (vào ở giá đóng của nó, tức giá mở nến kế); cột giờ của trang và của
  file nhận xét là nến VÀO lệnh (nến kế). Trong tài liệu này giờ của một lệnh là giờ nến xác nhận, trừ khi ghi khác.
- Giá là giá trên trang. Dữ liệu đã nối hợp đồng nên trước 15/09 giá trong bộ đệm (và trong `out/ban7_do.txt`) cao hơn 294 điểm.
- Zone của SessionZones chỉ có từ 30/06 05:00 (cần dữ liệu tuần trước): 8 phiên đầu không có zone nào, kể cả ba lệnh ngày 18/06.

## 1. Đọc từng nhận xét

### 1.1 Zone đứng trước range và cấu trúc

| Lệnh | Bản 6 xếp | Người học | Đọc ra |
|---|---|---|---|
| 497 buy 30/06 | Đang trong range (không vào) | "Entry chuẩn xác. Lệnh này là của zone chứ không phải lệnh trong range" | zone thắng range |
| 556 sell 02/07 | Thuận cấu trúc | "Setup đúng, chuẩn. Nhưng lệnh này là của zone" | zone thắng cấu trúc |
| 557 buy 02/07 | Thuận cấu trúc | "lệnh đang ở zone thì canh lệnh để đánh đảo chiều" | đã ở zone thì thuận cấu trúc cũng không cứu được lệnh đi tiếp |

Bản 6 xét theo thứ tự range → phá range → thuận cấu trúc → zone. Ba nhận xét đều nói ngược lại: giá đang ở zone thì zone quyết định.

### 1.2 Tại zone chỉ canh đảo chiều

| Lệnh (bản 6) | Chấm | Lời người học (rút gọn) |
|---|---|---|
| 496 sell | (thắng) | "vào đúng… tôi canh ở zone thì vẫn ưu tiên canh setup để đánh đảo chiều, may mắn là TP ngắn và chạm được" |
| 558 sell | | "vào chính xác, đến zone thì cứ canh lệnh để đánh đảo chiều thôi" |
| 563, 564 | | (ghi ở lệnh 566) "ở trong zone, không khuyến khích entry vì đang canh đảo chiều. Cả hai lệnh đều SL" |
| 573 sell | (thắng) | "không khuyến khích, đang canh đảo chiều, việc TP rất thấp" |
| 574, 576 sell; 611, 1027 buy | Sai hướng | 576: "giá giảm đến zone, delta đầy xuống nhưng kết quả lại đi lên ⇒ phe sell thất bại" |
| 566, 567, 592, 598, 600, 601, 608, 620 sell | Vào đúng | |
| 588 sell | Vào sớm / muộn | hướng đúng, vào muộn (mục 1.4) |
| 561 buy | | "Vào lệnh chính xác" — xem ngoại lệ ở mục 8 |

Đọc ra: tại zone, lệnh ngược hướng giá đã đi tới zone (đảo chiều) là lệnh được canh; lệnh cùng hướng (đi tiếp qua zone) không vào, kể cả
khi nó thắng (496, 573). Bản 6 không xét hướng: 17 trong 22 lệnh này nó xếp "Tại zone" và cho vào hết.

### 1.3 Thế nào là "đang ở zone"

Lệnh 573: "Các lệnh này vẫn được tính là ở zone". Lúc đó (02/07, 11:37 → 11:50) 14 nến liền đóng cửa DƯỚI zone 30.087,75 – 30.118,00; râu
thấp nhất 30.050,00 (dưới mép zone 37,75 điểm), giá đóng thấp nhất 30.064,25 (dưới mép 23,5 điểm). Zone cao 30,25 điểm. Vậy "ở zone" không
phải là "chạm zone": giá xuyên qua zone gần một lần chiều cao của nó vẫn còn là chuyện của zone đó, và lệnh buy 11:50 ở dưới zone là lệnh
đảo chiều của zone.

### 1.4 Tám lệnh bỏ lỡ

| Nến xác nhận | Phía | Người học | Vì sao bản 6 không có | Sửa (mục 3) |
|---|---|---|---|---|
| 18/06 14:06 | sell | lệnh 1: "entry từ nến 14h06" | râu dưới của nến 14:06 bằng 38 % biên độ, quá cửa 1/3 ⇒ bản 6 chờ nến 14:07 | 2 |
| 02/07 06:00 | sell | lệnh 557: phân kỳ CVD ở hai đỉnh 05:36 và 05:58, nến xác nhận có bóng giữa thân, đóng rất mạnh | CVD đạt đỉnh ở nến 05:33, sớm hơn đỉnh giá 3 nến; bản 6 chỉ lấy CVD từ 1 nến trước đỉnh | 6 |
| 02/07 07:46 | buy | lệnh 561: "có trap tại 7h44 và entry được ở cây 7h46" | nến 07:45 đóng thấp hơn đáy nến trap 1 điểm ⇒ luật huỷ của bản 5 | 7 |
| 02/07 09:16 | sell | lệnh 566: "trap tại 9h15 và entry được ở 9h16" | hàng của bóng chứa giá đóng cửa, lấn vào thân 0,25 – 0,5 điểm ⇒ không phải bóng trap theo bản 5 | 1 |
| 02/07 11:50 | buy | lệnh 573: "11h49 có trap và entry tại cây ngay sau 11h50 hoặc 11h51 đóng mạnh" | râu trên của nến 11:50 bằng 35 % biên độ | 2 |
| 02/07 12:01 | buy | lệnh 576: "tại nến 12h01 có trap sell + nến đóng mạnh ⇒ có thể entry buy" | bản 6 đòi nến xác nhận là nến SAU nến trap | 4 |
| 02/07 16:00 | sell | lệnh 588: "vào muộn quá, có trap 15h58 và entry tại 16h" | nến 15:58 có bóng ở cả hai râu (bóng buy ở râu ngắn), bóng lấn thân; nến 15:59 thò râu lên trên nến trap; nến 16:00 chưa đóng dưới đáy 10 nến | 1, 3, 5 |
| 02/07 19:02 | buy | lệnh 600: "phá mạnh qua zone khá xa, sau đó quay lại test 19h02 thì có thể entry, nhóm phá hồi retest" | không có bóng nào; bản 6 không có loại bằng chứng này | 7 |

Bảy lệnh ngày 02/07 đều ở zone và đều là lệnh đảo chiều. Cả tám lệnh đều thắng trong dữ liệu — người học chỉ ra chúng SAU khi đã thấy giá
chạy, nên tám lệnh thắng này không nói gì về tỉ lệ thắng của luật.

### 1.5 Stop-loss của lệnh 556

"Bóng ở 30093 thì SL ở 30094 hoặc 30095, sao lại 30095,75". Bóng là một HÀNG 8 tick: hàng này phủ 30.093,00 – 30.094,75 và giá có nhiều Ask
nhất là 30.094,75. Chú thích cũ chỉ in mép dưới của hàng (30.093). Stop-loss = mép ngoài của hàng + 1 điểm = 30.095,75 — tức vẫn là "bóng
cộng 1 điểm", chỉ là bóng nằm cao hơn con số trang đã in. Sửa ở trang, không sửa luật (mục 4, dòng cuối).

### 1.6 Các lệnh được chấm đúng mà không kèm yêu cầu

Lệnh 5 và 6 (18/06) "Vào đúng" dù nằm ở mục "không có bối cảnh": ngày 18/06 chưa có zone nào (mục 0). Bản 7 giữ nguyên hai lệnh này.

## 2. Bối cảnh bản 7 — `bc7.py`

**Ghé zone.** Cho một zone [lo, hi], cao H = hi − lo, X = KX · H với KX = 1:

- Nến RA XA: giá đóng cửa cao hơn hi + X (ra xa phía trên) hoặc thấp hơn lo − X (ra xa phía dưới).
- PHÍA GIÁ TỚI tại nến j = phía của nến ra xa gần nhất tính tới j (từ trên / từ dưới / chưa biết).
- ĐANG GHÉ: sau nến ra xa gần nhất đã có nến chạm zone, và nến j không phải nến ra xa.
- PHÁ RỒI RETEST: lần ghé này là lần quay lại ĐẦU TIÊN sau khi zone bị phá — lần ghé liền trước tới từ phía bên kia rồi giá ra xa qua phía
  này (giá nhảy qua cả zone không chạm cũng tính là phá).

Mỗi zone chạy từ 2.880 nến trước lúc được biết tới lúc hết hạn; đổi đoạn dữ liệu thì trạng thái về 0. Mọi giá trị tại nến j chỉ dùng nến ≤ j.

**Tín hiệu tại zone**: zone còn hạn và đang ghé tại nến xác nhận, và cụm nến chạm zone HOẶC cả cụm nằm quá zone về phía bên kia phía giá tới
(đã xuyên qua zone nhưng chưa ra xa). Nhiều zone đạt: zone gần giá đóng nhất → mép gần nhất → zone hẹp hơn. Vị trí giá đóng nến xác nhận:
trong zone / đã xuyên qua zone / còn ở phía giá tới.

**Đảo chiều** = lệnh ngược hướng giá đã đi tới: giá tới từ trên → buy, từ dưới → sell. Lần quay lại sau khi phá cũng là lệnh này.

| Cột `nhom` (xét theo thứ tự) | Điều kiện | Vào? |
|---|---|---|
| `zone` — Tại zone | tại zone + đảo chiều; nếu giá đóng còn ở phía giá tới thì zone không xa hơn stop-loss | có |
| `zone_tiep` — Tại zone nhưng đi tiếp | tại zone + lệnh cùng hướng giá đã đi tới | KHÔNG, kể cả khi thuận cấu trúc hay phá range |
| `range` — Đang trong range | như bản 6 | không |
| `pha_range` — Phá range rồi retest | như bản 6 | có |
| `thuan_ct` — Thuận cấu trúc | như bản 6 | có |
| `khac` — Không có bối cảnh | còn lại | không |

`bc7.context7` = mọi cột của `bc.context` (cột `nhom` của bản 6 đổi tên thành `nhom6`) + các cột `zv_*` + `nhom` mới.

## 3. Tín hiệu bản 7 — `v7.py`

Bảy thay đổi, mỗi thay đổi sinh ra từ một lệnh bỏ lỡ; mỗi thay đổi có công tắc để đo riêng (mặc định = luật đang dùng).

1. **Bóng trap rộng hơn.** Bản 5: cả hàng 8 tick của bóng nằm trọn trong râu. Thêm: TÂM hàng nằm trong râu (buy: mép trên thân < tâm ≤ high;
   sell: low ≤ tâm < mép dưới thân). Mức của bóng vẫn là mép ngoài của hàng, không vượt râu nến.
2. **Nến xác nhận của bóng trap bỏ cửa râu 1/3.** Còn cửa của bản 5: giá đóng trong 40 % biên độ phía thuận lệnh. Cửa 1/3 chỉ còn cho bốn
   loại bằng chứng không phải bóng trap (nó sinh ra từ một lệnh "test lại chuỗi" của bản 5).
3. **Nến trap đã bị thò râu qua**: thay "nến xác nhận đóng vượt đỉnh / đáy 10 nến" bằng "đóng vượt MỌI nến từ nến trap tới trước nó" (buy:
   đóng trên high cao nhất của các nến đó) — đúng chữ người học dùng từ bản 4: "nến đóng cao hơn nến trap". Luật huỷ của bản 5 (có nến ĐÓNG
   CỬA vượt râu nến trap thì nến trap hết hiệu lực) giữ nguyên.
4. **Nến trap tự xác nhận**: nến có bóng trap mà chính nó có thân + delta thuận lệnh, thân ≥ nửa biên độ, râu phía đóng cửa ≤ 1/3 biên độ thì
   vào ở giá mở nến kế. Hai mốc lấy từ hằng số đã có (`v2.BODY_MIN`, `v6.WICK_CF`).
5. **Nến có bóng trap ở cả hai râu**: phía râu dài hơn như cũ; phía râu ngắn hơn (hoặc bằng) nay cũng tính, nhưng nến xác nhận phải đóng vượt
   hẳn nến trap (buy: trên high nến trap; sell: dưới low) và nến trap không được tự xác nhận.
6. **Phân kỳ CVD**: CVD của một đỉnh lấy từ 3 nến trước đỉnh tới 1 nến sau đỉnh (`CV_BACK = 3`; bản 6: 1 nến trước).
7. **Bằng chứng thứ sáu — retest zone đã phá, không cần bóng**: trong lần quay lại đầu tiên sau khi zone bị phá, nến ĐẦU TIÊN đóng mạnh rời
   zone về phía giá tới (thân + delta thuận lệnh, đóng trong 40 % biên độ phía thuận, râu ≤ 1/3, giá đóng ngoài mép zone) mà trong 3 nến trước
   nó hoặc chính nó có nến chạm zone. Stop-loss sau cực trị của mấy nến đó, cách 1 điểm. Mỗi lần ghé nhiều nhất một tín hiệu; trùng nến và
   phía với một tín hiệu khác thì chỉ ghi thêm tên. Qua cùng các cửa stop-loss của bản 6.

Không đổi: stop-loss (sau bóng trap xa nhất, cách 1 điểm; bị thò râu qua thì sau râu nến xác nhận), điều kiện "bên thắng" của lệnh bóng trap,
stop-loss ≤ 3 lần biên độ trung bình 20 nến và dưới 30 điểm, bốn loại bằng chứng còn lại, cách gộp, giờ cấm.

`v7.signals7` → mọi tín hiệu; `v7.bang_review` → mọi tín hiệu kèm bối cảnh và bảng đã chấm (dùng chung với trang); `v7.ban7` → lệnh của
bản 7 (bối cảnh được vào, ngoài giờ cấm).

## 4. Phương án đã cân nhắc

| Vấn đề | Phương án | Chọn | Lý do |
|---|---|---|---|
| Thế nào là "ở zone" | (a) cụm nến chạm zone, như bản 6; (b) cách zone không quá một số điểm cố định; (c) chưa ĐÓNG CỬA xa zone quá KX lần chiều cao zone | (c) | (a) loại lệnh 11:50 (giá đang dưới zone 7,75 điểm) mà người học tính là ở zone; (b) không co giãn theo zone rộng hẹp; (c) dùng chính chiều cao zone làm thước |
| KX | 0,5 · 0,75 · 0,9 · 1 · 1,1 · 1,25 · 1,5 · 2 | 1 | 0,9 – 1,5 tái hiện 28 / 29 lần chấm hướng; 0,75 còn 24 (đợt giá dưới zone 11:37 – 11:50 bị coi là đã rời zone); 0,5 còn 22; 2 còn 27. Lấy số tròn ở giữa khoảng |
| Hướng giá đi tới zone | (a) nến đóng ngoài zone gần nhất trong 20 nến trước cụm (bản 6, `r25`); (b) phía của nến ra xa gần nhất | (b) | (a) tái hiện 20 / 29 lần chấm (16 / 22 lệnh bản 6, 4 / 7 lệnh bỏ lỡ; `out/ban7_do.txt` mục 5b): giá lình xình quanh zone thì 20 nến gần nhất đổi phía liên tục; (b) tái hiện 28 / 29 |
| Thứ tự bối cảnh | giữ range / cấu trúc trước zone; hay zone trước | zone trước | lệnh 497, 556, 557 (mục 1.1) |
| Lệnh đi tiếp tại zone | cho vào như bản 6; chặn | chặn | mục 1.2. Số đo không ủng hộ việc chặn (mục 7) — đây là luật theo nhận xét, chưa phải luật đã kiểm |
| Lệnh 07:46 | (a) bỏ luật huỷ nến trap (`kill = 0`); (b) bằng chứng "retest zone đã phá" | (b) | (b) cũng chính là thứ người học tả ở lệnh 19:02; có (b) rồi thì 07:46 không cần (a); 124 lệnh mà (a) đưa thêm vào các bối cảnh được vào chỉ thắng 21,0 % (R −0,405) |
| Lệnh 16:00 (trap bị thò râu qua) | (a) giữ luật 10 nến; (b) bỏ hẳn điều kiện; (c) đóng vượt mọi nến từ nến trap | (c) | (a) loại lệnh 16:00; (b) nhận cả nến xác nhận còn nằm dưới râu vừa thò; (c) là câu người học vẫn dùng |
| Bóng ở râu ngắn của nến hai râu | bỏ qua như bản 5; tính ngang râu dài; tính nhưng đòi đóng vượt hẳn nến trap | cách thứ ba | nến 15:58 chỉ thành trap buy vì nến 16:00 đóng dưới cả nến; không có điều kiện đó thì mỗi nến hai râu ra tín hiệu cả hai phía |
| CVD của đỉnh lấy lùi mấy nến | 1 · 2 · 3 · 5 | 3 | 2, 3, 5 đều tái hiện ca 06:00 và 10 / 10 ca kiểm cũ; đỉnh CVD thật cách đỉnh giá 3 nến |
| Bóng trap ở 05:36 của lệnh 06:00 ("dù hơi xa") | nới khoảng chờ nến xác nhận từ 5 lên 24 nến | không làm | lệnh 06:00 đã có nhờ phân kỳ; nới khoảng chờ cho một ca sẽ đổi mọi lệnh bóng trap |
| Mỗi hướng một vị thế | bật; tắt | tắt | người học chấm đúng cả các lệnh chồng nhau (566 và 567; 600 và 601); bật lên còn 1.784 lệnh, thắng 31,2 % |
| Đệm stop-loss sau bóng trap | 0,25 · 1 · 2 điểm | 1 (giữ) | R mỗi lệnh −0,044 / −0,041 / −0,038: không khác nhau; lệnh 556 là chuyện hiển thị (mục 1.5) |

## 5. Giả thuyết

H1 – H3 viết ở đầu `r27_ban7.py` trước lần chạy đầu tiên. H4 viết sau khi đã đo thử nên không tính là giả thuyết viết trước.

- **H1** Tại zone, lệnh đảo chiều thắng nhiều hơn lệnh đi tiếp.
- **H2** Các lệnh bóng trap có thêm nhờ luật nới không kém các lệnh bóng trap sẵn có.
- **H3** Bản 7 (các bối cảnh được vào) có R mỗi lệnh cao hơn bản 6 vòng 6.
- **H4** Retest zone đã phá (không cần bóng) thắng trên mức hoà vốn.

"Có dấu hiệu" = thắng trên hoà vốn ở cả hai nửa giai đoạn học VÀ cận dưới khoảng 90 % của R (bốc lại theo phiên) lớn hơn 0.

## 6. Ca kiểm (`r27_ban7.py`: `BO_LO`, `HUONG`, `NGOAI_LE`, `DA_CHAM`; test đánh dấu `need_cache`)

**6.1 Tám lệnh bỏ lỡ** — đều có trong bản 7, đúng nến xác nhận, đúng phía, đúng bối cảnh:

| Nến xác nhận | Lệnh bản 7 | Bối cảnh | Bằng chứng | Mất khi tắt thay đổi |
|---|---|---|---|---|
| 18/06 14:06 sell | 3 | Không có bối cảnh (không vào) | Bóng trap + phân kỳ CVD | 2 |
| 02/07 06:00 sell | 760 | Tại zone | Phân kỳ CVD | 6 |
| 02/07 07:46 buy | 768 | Tại zone | Retest zone đã phá | 7 |
| 02/07 09:16 sell | 778 | Tại zone | Bóng trap | 1 |
| 02/07 11:50 buy | 793 | Tại zone (giá đã xuyên qua zone) | Bóng trap | 2 |
| 02/07 12:01 buy | 795 | Tại zone | Bóng trap, nến trap tự xác nhận | 4 |
| 02/07 16:00 sell | 815 | Tại zone | Bóng trap | 1, 3 hoặc 5 |
| 02/07 19:02 buy | 835 | Tại zone | Retest zone đã phá | 7 |

**6.2 Hướng tại zone — 29 lần chấm** (22 lệnh bản 6 + 7 lệnh bỏ lỡ tại zone). Phải ra `zone`: 497, 556, 558, 566, 567, 588, 592, 598, 600, 601,
608, 620 và bảy lệnh bỏ lỡ. Phải ra `zone_tiep`: 496, 557, 563, 564, 573, 574, 576, 611, 1027. Tái hiện 28 / 29; lệch duy nhất: lệnh 561.

**6.3 Hai mươi lăm lệnh bản 6 được nhắc** phải còn trong bảng bản 7 (cùng nến xác nhận), hoặc được thay bằng lệnh xác nhận sớm hơn của cùng
nến trap. Số lệnh bản 6 → bản 7: 1 → 3 (sớm hơn 1 nến), 5 → 11, 6 → 12, 496 → 665, 497 → 666, 556 → 759, 557 → 761, 558 → 762 (sớm hơn 2 nến),
561 → 770, 563 → 775, 564 → 776, 566 → 780, 567 → 781, 573 → 790, 574 → 791, 576 → 794, 588 → 816, 592 → 820, 598 → 830, 600 → 831, 601 → 832,
608 → 848, 611 → 854, 620 → 872, 1027 → 1476. 23 lệnh còn nguyên, 2 lệnh xác nhận sớm hơn, không lệnh nào mất.

**6.4 Phân kỳ**: 10 ca của SPEC-BAN6.md mục 3.5 + ca 06:00 ngày 02/07 (đỉnh 05:58 so với đỉnh 05:36, kiểu "giá phá đỉnh cũ, CVD không phá").

## 7. Kết quả đo (giai đoạn học; bảng đầy đủ: `out/ban7_do.txt`, KET-QUA.md mục 4o)

| | Lệnh | Thắng | R mỗi lệnh | 90 % của R |
|---|---|---|---|---|
| Bản 6 vòng 6 | 1.489 | 32,7 % | −0,036 | −0,10..+0,03 |
| Tín hiệu bản 6, bối cảnh bản 7 | 1.331 | 31,8 % | −0,066 | −0,13..−0,00 |
| **Bản 7** | 2.162 | 32,2 % | −0,059 | −0,11..−0,01 |

Hoà vốn 34,8 %. Bản 7 trừ bản 6: thắng −0,5 điểm phần trăm (90 %: −2,2..+1,2), R −0,023 (−0,08..+0,03).

- **H3 không đạt.** Bản 7 không hơn bản 6; cả hai dưới hoà vốn.
- **H1 không được ủng hộ.** Theo luật ghé zone, đảo chiều trừ đi tiếp: −2,4 điểm phần trăm (−9,0..+3,4) trên tín hiệu bản 7; −7,7 (−13,9..−2,2)
  trên tín hiệu bản 6; −3,5 (−7,3..+0,2) trên khoảng 8.000 nến xác nhận bất kỳ. Cùng các lệnh bản 6 nhưng gọi "đảo chiều" theo cách 20 nến của
  `r25` (KET-QUA.md mục 4m) thì ra +3,9 (−2,9..+10,0). Hai cách ngược dấu vì chúng chỉ khác nhau ở khoảng 200 lệnh giáp ranh: ở các lệnh mà
  hai cách gọi GIỐNG nhau, đảo chiều thắng 33,8 % (222 lệnh), đi tiếp thắng 33,3 % (171 lệnh) — không chênh (bảng chéo: `out/ban7_do.txt`
  mục 2d, thêm vào sau khi thấy H1 trái với mục 4m). Kết luận: chưa có bằng chứng nào cho thấy hướng lệnh tại zone đổi được tỉ lệ thắng,
  theo chiều nào cũng vậy.
- Nhóm đảo chiều mà giá đóng **đã xuyên qua zone** (kiểu lệnh 11:50): 58 lệnh, thắng 10 (17,2 %), R −0,522 (−0,77..−0,26). Tệ nhất bảng.
- **H2**: 1.511 lệnh bóng trap có thêm so với 2.102 lệnh có ở cả hai bản: thắng −1,7 điểm phần trăm (−4,5..+1,0), R −0,065 (−0,15..+0,01).
  Không kém rõ, không hơn.
- **H4**: chỉ có retest zone đã phá: 183 lệnh, thắng 35,5 %, R +0,037 (−0,15..+0,25); nửa đầu 40,7 %, nửa sau 33,3 %. Chưa đạt.
- Từng thay đổi tắt riêng: số lệnh được vào đổi từ 1.698 tới 2.156, R mỗi lệnh từ −0,051 tới −0,070 — không thay đổi nào tách được khỏi nhiễu.

## 8. Ngoại lệ, hạn chế, điều cần người học quyết

1. **Lệnh 561** (buy 07:59 ngày 02/07, "Vào lệnh chính xác") là lệnh đi tiếp qua zone theo luật ghé zone ở mọi KX đã thử ⇒ bản 7 không vào.
   Không sửa luật theo một ca; cần người học nói rõ vì sao lệnh này khác 563, 564, 573.
2. **Lệnh 588** (vào muộn) vẫn còn, là lệnh 816 đứng ngay sau lệnh 16:00 mới (815): nó là tín hiệu của một nến trap khác. Không có luật
   "mỗi hướng một vị thế" (mục 4).
3. **Lệnh 558** nay xác nhận sớm hơn 2 nến (06:11 thay vì 06:13; vào 30.080,50 thay vì 30.068,25, cùng stop-loss) vì bỏ cửa râu 1/3.
   Người học đã chấm lệnh cũ là "vào chính xác"; chưa biết nến 06:11 có được chấp nhận không.
4. Chặn lệnh đi tiếp tại zone và nhận lệnh đảo chiều khi giá đã xuyên qua zone là luật chép từ nhận xét. Số đo không ủng hộ cả hai (mục 7).
5. Tám lệnh bỏ lỡ được chọn sau khi đã biết kết quả; bảy lệnh cùng một ngày (02/07). Luật nới theo chúng thêm 1.733 tín hiệu mới
   (thắng 32,5 %, R −0,059).
6. Số thứ tự lệnh đổi so với trang bản 6 (mục 6.3). Trang mới lưu nhận xét dưới khoá riêng và xuất file `nhan-xet-lenh-v7-vong1.csv`.

## 9. File, test, chạy lại

```
cd corven-ea/scalp
python r27_ban7.py      # đo -> out/ban7_do.txt (khoảng 1 phút)
python ve_v7.py         # trang -> out/xem_lenh_v7.html
python -m pytest tests/test_v7.py tests/test_bc7.py tests/test_r27.py tests/test_ve_v7.py -q
```

- `tests/test_bc7.py`: ghé zone (ca dựng tay, bản Python thuần viết độc lập, lật gương, cắt cụt), chọn zone, bối cảnh, 22 lần chấm hướng, lưới KX.
- `tests/test_v7.py`: từng thay đổi (ca dựng tay, bản đối chiếu, lật gương, cắt cụt); công tắc cũ ra đúng tín hiệu bản 6; 8 lệnh bỏ lỡ; tắt
  từng thay đổi thì đúng lệnh ấy mất; ca kiểm phân kỳ; không nhìn tương lai.
- `tests/test_r27.py`: hàm lẻ của phần đo; `out/ban7_do.txt` đúng từng chữ với kết quả chạy lại.
- `tests/test_ve_v7.py`: chữ và cờ của trang khớp bảng lệnh; giá nặng nhất của từng bóng; dòng stop-loss của lệnh 556; trang trong `out/`
  đúng là trang của mã hiện tại.

Trang: sáu mục theo `nhom`; bộ lọc "Lệnh bỏ lỡ người học chỉ ra ở vòng 4" (8 lệnh) và "Lệnh được nhắc trong nhận xét vòng 4" (25 lệnh);
chú thích của bóng ghi cả khoảng giá của hàng và giá có nhiều lệnh chủ động nhất; ba nhãn nến mới: "Nến chạm zone", "Nến trap + xác nhận",
"Chạm zone + xác nhận".
