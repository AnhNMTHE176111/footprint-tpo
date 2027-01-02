# SPEC sổ M5 — lệnh ngoài zone tìm setup trên nến M5

Ngày 2027-01-02. Nguồn yêu cầu: ảnh năm mục ngoài zone của trang `out/xem_lenh_v8.html` (Phá range rồi retest 42 lệnh, Thuận cấu trúc 1.578,
zone đã thành vùng giá trị 283, đang trong range 518, không có bối cảnh 1.707) kèm lời dặn:

> hiện tại EA scalping của tôi đang tập trung vào zone (1 session đang chạy nghiên cứu). Và bây giờ những nơi ko còn ở zone (như ảnh upload) tôi
> muốn sẽ đẩy setup lên m5, ko chạy lệnh ở M1 nữa vì lệnh nhiễu quá. Thì bạn hãy đẩy lên M5 nhé. Sau đó thì lấy file nhận xét của tôi ở các vòng
> mà có liên quan đến các lệnh (có ở zone và ko ở zone) để lấy quan điểm nhận xét để entry vào lệnh đúng và chính xác hơn. Cải thiện thuật toán nhé.

Một câu: ngoài zone, setup nay được tìm trên nến M5 bằng đúng bộ luật tín hiệu của bản 8 cộng hai luật rút từ nhận xét (nến trap phải được một
nến sau xác nhận; thuận cấu trúc phải có nhịp hồi rõ) — 119 lệnh trong 65 phiên (1,8 lệnh/ngày, trên M1 là 24,9), thắng 38,7 % (hoà vốn 34,3 %),
R mỗi lệnh +0,165 với khoảng 90 % từ −0,09 tới +0,40: còn chứa số 0, CHƯA có gì được kiểm định (mục 6, 7).

## 0. Quy ước

- Chỉ NQ trong `data-export/`, chỉ giai đoạn học (65 phiên, 18/06 → 16/10/2026). Giai đoạn 2 (từ 19/10) chưa mở với sổ này.
- Sổ này CHỈ lo tín hiệu không ở zone. Tín hiệu M5 đang ở một zone còn hiệu lực bị bỏ qua: lệnh tại zone vẫn do sổ zone trên M1 lo
  (bản 9, SPEC-BAN9.md, phiên làm việc khác). File cũ không đổi dòng nào; code mới: `m5d.py`, `m5.py`, `r30_m5.py`, `ve_m5.py`.
- Vào lệnh market ở giá mở nến ngay sau nến M5 xác nhận, đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm như bản 6 (15 phút sau mở cửa phiên Mỹ;
  tin đỏ USD). Lệnh được CHẤM TRÊN NẾN M1 (stop-loss và đích dò từng phút), giữ tối đa 1.200 phút hoặc hết phiên.
- Giờ là giờ VN, là giờ MỞ của nến M5 xác nhận. "Lệnh thua 6", "lệnh 13 bản 4", "lệnh 740 bản 7" = số trong các file nhận xét ở gốc repo.

## 1. Hiểu yêu cầu thế nào (tôi tự chốt — cần người học xác nhận)

1. "Đẩy setup lên M5" = cả bên thất bại lẫn nến xác nhận đều đọc trên NẾN M5: footprint M5, bóng M5, cấu trúc M5, range M5. Không còn lệnh
   nào sinh từ nến M1 ở ngoài zone. Không làm kiểu "setup M5, bấm lệnh theo nến M1".
2. "Những nơi không còn ở zone" = mọi tín hiệu mà sổ zone không nhận: không ghé zone nào, hoặc zone đã thành vùng giá trị. Zone xét bằng
   chính hàm của bản 9 (`bc9.nhom9`: ba nến M1 liên tiếp đóng xa zone mới tính là rời zone) nên hai sổ không chồng nhau.
3. Năm mục trong ảnh giữ nguyên nghĩa: hai mục được vào (phá range rồi retest, thuận cấu trúc), ba mục không vào. Sổ M5 thêm hai mục không
   vào, sinh từ hai luật mới ở mục 4.

## 2. Nến M5 dựng thế nào — `m5d.py`

Mỗi nến M5 gộp từ 1 – 5 nến M1 cùng xô 5 phút (tách ở chỗ đổi phiên); giai đoạn học: 88.260 nến M1 → 17.656 nến M5; một nến M5 thường rộng
20,75 điểm (M1: 8,75). Mọi thứ của một nến M5 chỉ dùng các nến M1 thuộc nó hoặc trước nó. Số đếm dưới đây là của giai đoạn học
(`out/m5_do.txt` mục 1).

- **Footprint M5**: Bid / Ask / khối lượng / số lệnh của từng mức giá cộng dồn qua các nến M1; hàng 8 tick như indicator vẽ NQ ở mọi khung.
- **Chấm đặc (bóng)**: cùng luật với M1 — Bid hoặc Ask của một hàng ≥ max(1,8 × trung vị khối lượng mỗi hàng của 20 nến trước; 9) và lớn hơn hai
  hàng kề. Ngưỡng tự lớn theo khung vì trung vị lấy từ chính nến M5: 28,4 % số nến M5 có chấm (M1: 24,0 %).
- **Vòng lệnh lớn**: luật BigTradeWhale của indicator viết theo số phút của khung (cửa sổ 5 ngày, mỗi ngày 8 lệnh lớn nhất): 412 vòng (M1: 441).
- **Cấu trúc và range**: chạy nguyên `cau_truc.py`, `vung.py` trên nến M5: 294 lần phá cấu trúc (M1: 1.205) và 82 range đẹp (M1: 396) —
  thưa hơn bốn, năm lần, đúng mục đích "bớt nhiễu".
- Mọi tham số tính bằng SỐ NẾN giữ nguyên (chờ nến xác nhận tối đa 8 nến, range ít nhất 30 nến, phá range trong 60 nến…), nên về thời gian
  chúng dài gấp 5: cùng một hình trên chart, chỉ khác khung.

Kiểm chứng lớp dựng: đặt khung = 1 phút thì cả chuỗi (nến, footprint, bóng, tín hiệu, bối cảnh, kết quả chấm) ra lại đúng bản 8 trên M1 ở mọi
tín hiệu (`tests/test_m5d.py`, `tests/test_m5.py`).

## 3. Quan điểm rút từ nhận xét → luật trên M5

Đọc lại năm file `nhan-xet-lenh-thua.csv`, `-v4`, `-v5`, `-v6-vong4`, `-v7-vong1`. Cột cuối là số đo trên M5 (giai đoạn học).

| # | Quan điểm (lời người học, lệnh nào) | Trên M5 | Đo được |
|---|---|---|---|
| 1 | "Không có bóng nến thì ko entry gì cả… khi ko có bóng nổ tức là chưa rõ ràng bên nào thắng hay thua" (thua 8, 9). Bên thất bại: trap ở đầu râu, phân kỳ CVD ở hai đỉnh / đáy, hấp thụ, kiệt sức; chuỗi mất cân bằng chỉ tính lần test đầu (thua 3, 6) | Giữ nguyên bộ tín hiệu bản 8, đọc trên nến M5 | 103 / 119 lệnh của sổ có bóng trap |
| 2 | Nến xác nhận đóng mạnh, delta thuận hướng, đẹp nhất có bóng phe thắng trong thân (thua 2, 3, 9, 10; lệnh 3 bản 4; 742 bản 7). "Nến cf rút râu dài, ko nên vào" (lệnh 4 bản 5). Delta gần 0 không phải xác nhận (740 bản 7) | Giữ các cửa của bản 8 trên nến M5 xác nhận | — |
| 3 | Vào ở nến xác nhận hợp lệ sớm nhất, vào muộn là lỗi (thua 1, 10; lệnh 32, 46, 51, 61 bản 5; 1, 588 bản 6) | Tín hiệu phát ở nến M5 xác nhận đầu tiên; vào market ở giá mở nến kế | — |
| 4 | Nến trap tự đóng mạnh: "có thể entry vào ngay nến đấy hoặc cẩn thận đợi đến nến 21h26 đóng rất mạnh" (thua 9). "Entry tại nến trap luôn" là hai lệnh TẠI ZONE (742, 762 bản 7) | **Mới:** ngoài zone chọn cách cẩn thận — nến có bóng trap phải được một nến M5 SAU xác nhận | 23 lệnh vào ngay tại nến trap: thắng 8,7 %, R −0,73 |
| 5 | "Giá đang tăng như này thì phải đợi nhịp hồi rõ ràng thì mới entry đẹp được" (thua 6, 7); "đang là tăng, thì phải đợi nhịp hồi rõ ràng thì mới trap sell được, thế mới lành mạnh và an toàn" (lệnh 13 bản 4); "đà cuối của 1 con sóng tăng… fomo buy" (thua 6) | **Mới:** thuận cấu trúc chỉ khi cấu trúc M5 đã ghi nhận nhịp hồi (giá lùi ít nhất 3 lần biên độ nến M5 thường, chưa chạm mốc bảo vệ) | 30 lệnh chưa có nhịp hồi: thắng 16,7 %, R −0,51 |
| 6 | Stop-loss ngay sau bóng trap, bóng xa hơn nếu có hai (lệnh 12, 15, 16 bản 4; 556 bản 6; 742 bản 7). "Nếu ko xuất hiện bên thất bại thì SL không bao giờ quá 40 giá. Biên độ rộng thế này ko entry được" (lệnh 14 bản 4) | Mép ngoài của bóng trap M5 xa nhất + 1 điểm; trần 30 điểm giữ nguyên (mốc rủi ro không đổi theo khung) | Nới trần lên 40 / 50 / bỏ trần: thắng 32,6 / 30,3 / 27,4 % |
| 7 | "Biên độ đang rất mạnh" thì đứng ngoài (740 bản 7) | Biên độ trung bình 20 nến M5 từ 64 điểm thì đứng ngoài — cùng độ hiếm (3 % số nến) với mốc 30 điểm của M1 | Gần như không còn tác dụng: trần stop-loss đã loại các lúc đó (bỏ cửa này chỉ thêm 1 lệnh) |
| 8 | Phá range rồi retest thì vào theo hướng phá; đang trong range thì đứng ngoài; mức bị phá tính theo giá đóng cửa (thua 5; các vòng của trang bản 6) | Range đẹp dựng trên nến M5 | 8 lệnh phá range rồi retest; 63 lệnh trong range thắng 28,6 % |
| 9 | Tới zone chỉ canh đảo chiều (bản 6 vòng 4); zone bị quét qua quét lại thành vùng giá trị thì bỏ (748 bản 7) | Tại zone còn hiệu lực: nhường sổ zone (111 tín hiệu M5). Zone đã thành vùng giá trị: không vào | 49 lệnh, thắng 24,5 % |
| 10 | "Trap thì phải rút râu đủ dài" (thua 2) | KHÔNG thêm luật độ dài râu — xem mục 5 | — |

Luật 4 và 5 là hai chỗ sổ M5 KHÁC bản 8. Cả hai có công tắc trong `m5.py` (`tu`, `hoi`) để đo riêng.

## 4. Luật của sổ M5 — `m5.py`

**Tín hiệu** = `v8.signals8` chạy trên nến M5, bỏ bằng chứng "retest zone đã phá" (chỉ có nghĩa ở zone), không cho nến trap tự xác nhận.
Bằng chứng kiệt sức và test lại chuỗi chỉ đọc ở chính khung M5.

**Bối cảnh**, xét theo thứ tự, lấy mục đầu tiên đúng:

| Mục | Điều kiện | Vào? |
|---|---|---|
| (tại zone còn hiệu lực) | theo `bc9.nhom9` trên nến M1 | nhường sổ zone, không có trên trang |
| Zone đã thành vùng giá trị | đang ghé zone mà giá đóng cửa đã đổi bên ≥ 4 lần và có range đè lên (luật tạm của bản 8) | không |
| Đang trong range | giá còn trong một range đẹp M5 chưa bị phá | không |
| Phá range rồi retest | range M5 đã bị phá đúng phía lệnh (trong 60 nến), giá quay về chạm lại cạnh đó rồi đóng cửa vẫn ở ngoài | **vào** |
| Thuận cấu trúc | cấu trúc M5 thuận phía lệnh (sau BOS hoặc CHoCH) VÀ đã có nhịp hồi rõ, chưa chạm mốc bảo vệ | **vào** |
| Chưa có nhịp hồi rõ | thuận cấu trúc nhưng giá chưa lùi đủ | không |
| Không có bối cảnh | còn lại | không |

Thêm mục "nến trap tự xác nhận" (không vào): tín hiệu chỉ có khi cho vào ngay tại nến trap, bối cảnh thuộc hai mục được vào — để người học soi.

**Stop-loss**: sau bóng trap xa nhất + 1 điểm; không có bóng trap thì sau mép chuỗi hoặc sau râu xa nhất của cụm nến. Bỏ lệnh có stop-loss từ
30 điểm. **Chấm**: trên nến M1, mỗi tín hiệu một lệnh.

## 5. Phương án đã cân nhắc và bỏ

- **Râu nến trap phải dài** (quan điểm 10). Trong 20 lệnh bóng trap M1 người học đã chấm đúng, 5 lệnh có râu ngắn hơn 1/4 biên độ nến trap
  (nến 21:36 ngày 01/07 của lệnh 742: 0,19), trong khi chỉ 12 % tín hiệu trap M1 có râu ngắn vậy. Luật theo số đo sẽ loại chính các lệnh
  người học khen → không thêm; cần người học nói rõ "đủ dài" là so với gì.
- **Ngưỡng độ sâu nhịp hồi.** Hai ví dụ của chính người học trên M1 ngày 18/06: nhịp lùi 15:00 – 15:03 (21 điểm = 2,1 lần biên độ nến thường)
  được gọi là nhịp hồi; nhịp lùi 20:26 – 20:27 trước lệnh 13 bản 4 (40,5 điểm = 2,5 lần) bị chê là chưa rõ → một con số không tách được. Giữ
  định nghĩa theo cấu trúc (đã có đáy / đỉnh hồi được ghi nhận).
- **Chỉ đánh thuận cấu trúc lớn.** Lát cắt đẹp (mục 6) nhưng không có nhận xét nào của người học nói vậy và là soi sau trên 119 lệnh → chỉ
  làm bộ lọc trên trang.
- **Nới trần stop-loss cho hợp khung M5.** Càng nới càng tệ (quan điểm 6): bỏ trần thì có thêm 169 lệnh, nhóm này thắng 19,5 %, R −0,23
  (−0,38..−0,08).
- **Mốc biên độ 30 điểm của M1**: trên M5 loại nhầm lúc bình thường (còn 105 lệnh, thắng 35,2 %) → đổi theo độ hiếm thành 64 điểm.
- **Rút ngắn thời gian chờ nến xác nhận** (8 nến M5 = 40 phút): chờ tối đa 2 / 3 / 5 nến cho 106 / 113 / 118 lệnh, thắng 41,5 / 39,8 / 39,0 %.
  Trong sổ, 17 lệnh có nến xác nhận đến sau nến trap từ 3 nến chỉ thắng 17,6 % (liền sau: 58 lệnh, 39,7 %; cách 2 nến: 28 lệnh, 46,4 %). Mẫu nhỏ,
  soi sau, và người học từng nhận nến xác nhận cách nến trap tới 5 nến trên M1 → chưa thành luật; trang có bộ lọc riêng để soi 17 lệnh này.
- **Dời stop-loss khi mức đó đã bị chạm qua trước lúc vào**: nhóm này (60 lệnh) thắng 40,0 %, nhóm còn lại 37,3 % → không đổi.

## 6. Kết quả đo (giai đoạn học; bảng đầy đủ: `out/m5_do.txt`, KET-QUA-M5.md)

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Mốc M1: hai mục được vào ngoài zone của trang bản 8 | 1.620 | 24,9 | 12,5 | 32,2 % | −0,064 | −0,12..−0,00 | 9.168 |
| Bê nguyên bản 8 lên nến M5 | 181 | 2,8 | 19,5 | 31,5 % | −0,063 | −0,26..+0,13 | 9.908 |
| – chỉ thêm luật 4 (nến sau xác nhận) | 149 | 2,3 | 20,5 | 34,2 % | +0,029 | −0,19..+0,24 | 10.035 |
| – chỉ thêm luật 5 (nhịp hồi rõ) | 138 | 2,1 | 18,5 | 34,8 % | +0,038 | −0,20..+0,25 | 10.043 |
| **Sổ M5: cả hai luật** | 119 | 1,8 | 19,25 | 38,7 % | +0,165 | −0,09..+0,40 | 10.159 |
| – mỗi lúc chỉ giữ một lệnh | 109 | 1,7 | 19,25 | 36,7 % | +0,109 | −0,15..+0,34 | 10.096 |

Hoà vốn 34,3 %. "10.000 $ sau 1 tháng" = 21 phiên, 25 $ mỗi lệnh. Sổ M5 theo mục: phá range rồi retest 8 lệnh (37,5 %), thuận cấu trúc 111 (38,7 %).

- **Lên M5 tự nó không làm tỉ lệ thắng cao hơn**: bê nguyên luật thì 31,5 %, vẫn dưới hoà vốn. Cái đổi chắc chắn là số lệnh: 24,9 → 2,8 lệnh/ngày.
- Hai luật mới loại 67 lệnh của cách bê nguyên: nhóm này thắng 16,4 %, R −0,51 (−0,71..−0,30). Sổ còn lại trên hoà vốn ở cả hai nửa giai
  đoạn (38,2 % và 39,5 %), nhưng hai luật được chọn SAU KHI xem số trên chính 65 phiên này và cận dưới khoảng 90 % của sổ còn dưới 0: chưa
  đạt "có dấu hiệu".
- Kết quả đổi nhiều khi xê dịch tham số: ngưỡng nhịp hồi 2 / 3 / 4 lần biên độ cho R +0,02 / +0,165 / +0,25; trần stop-loss 20 / 25 / 30 điểm
  cho +0,24 / +0,06 / +0,165. Con số +0,165 vì vậy không nên đọc là lợi thế.
- Trần 30 điểm quyết định số lệnh: bỏ trần thì có 288 lệnh (stop-loss trung vị 32,5 điểm), trần giữ lại 119. Tháng 6 biến động mạnh nhất (một
  nến M5 thường rộng 31 điểm; tháng 8 – 10: 18 – 21 điểm) nên trần chỉ giữ 9 trên 45 setup trong 9 phiên; tháng 8 giữ 57 trên 115 trong 19 phiên
  — gần nửa số lệnh của sổ nằm trong riêng tháng 8.
- Lát cắt trong 119 lệnh (soi sau, chỉ để biết chỗ cần review): thuận cấu trúc lớn 82 lệnh, thắng 43,9 %, R +0,33 (+0,04..+0,61); ngược cấu
  trúc lớn 32 lệnh, 31,2 %, −0,08; phiên Á (05:00 – 14:00 giờ VN) 47 lệnh, 46,8 %; phiên Âu (14:00 – 20:30) 56 lệnh, 28,6 %.
- **Đối chiếu với lệnh người học đã chấm đúng:** 23 setup M1 ngày 18 – 19/06 được khen hoặc chỉ ra là bỏ lỡ — trên M5 có tín hiệu cùng phía
  ở 6 setup khi bỏ trần stop-loss (stop-loss 32 – 124 điểm) và 0 setup khi giữ trần 30 điểm. Sổ M5 bắt các setup KHÁC, cỡ lớn hơn; nó không
  thay được các lệnh M1 người học thấy đẹp.

## 7. Hạn chế và điều cần người học quyết

1. Chưa có nhận xét nào của người học trên nến M5: mọi quan điểm ở mục 3 được viết khi xem chart M1. Trang `out/xem_lenh_m5.html` là vòng
   review đầu tiên của sổ này.
2. Luật 5 (nhịp hồi rõ) KHÁC quyết định vòng 5 của trang bản 6 trên M1 (hồi nông hay sâu đều tính là thuận cấu trúc). Nếu người học muốn giữ
   cách cũ: tắt công tắc `hoi` — sổ thành 149 lệnh, thắng 34,2 %.
3. Luật 4 bỏ cách "vào ngay tại nến trap" mà người học cho phép. 23 lệnh đó nằm ở mục riêng trên trang để soi lại.
4. Bóng M5 là luật của indicator áp lên footprint M5 gộp từ M1; chưa so với chart M5 thật trên Quantower. Nếu bóng trên chart M5 của người
   học khác trang này thì phải sửa lớp dựng trước khi bàn luật.
5. Mọi con số đo trên chính giai đoạn dùng để chọn luật. Kiểm định cần NQ có footprint sau 11/12/2026, ít nhất 30 phiên (khoảng 55 lệnh).
6. Lệnh vào ở giá mở nến sau nến M5 xác nhận; sổ này chưa thử vào bằng limit hay tinh chỉnh điểm vào trên M1.

## 8. File, test, chạy lại

```
cd corven-ea/scalp
python m5d.py           # dựng / kiểm bộ đệm nến M5 (lần đầu khoảng 25 giây)
python r30_m5.py        # đo -> out/m5_do.txt
python ve_m5.py         # trang -> out/xem_lenh_m5.html (455 lệnh, 7 mục)
python -m pytest tests/test_m5d.py tests/test_m5.py tests/test_r30_m5.py tests/test_ve_m5.py -q
```

| File | Làm gì |
|---|---|
| `m5d.py` | Gộp footprint M1 thành nến M5, tính bóng và vòng lệnh lớn theo luật của indicator, lưu bộ đệm ngoài repo. |
| `m5.py` | Luật của sổ M5: tín hiệu, bối cảnh, lọc zone, chấm điểm trên M1. |
| `r30_m5.py` | Đo và ghi `out/m5_do.txt`; có chốt chặn không cho đọc dữ liệu sau 16/10/2026. |
| `ve_m5.py` | Dựng trang xem lệnh từ khuôn chung `ve_sl.template.html` (không sửa khuôn, chỉ vá chữ lúc dựng). |

Test mới: **105 test** (toàn bộ thư mục `tests/`: 2.953 test, đều qua).

| File test | Số test | Kiểm gì |
|---|---|---|
| `tests/test_m5d.py` | 36 | Gộp mức giá đúng từng hợp đồng (ca tính tay + so với bản viết thẳng); khung 1 phút cho đúng bóng của `ve_sl.big_trades`; khung 5 phút so với bản đối chiếu độc lập; cắt cụt dữ liệu thì kết quả phía trước không đổi (không nhìn trước); bộ đệm hỏng giữa chừng thì dựng lại. |
| `tests/test_m5.py` | 24 | Chạy ở khung 1 phút thì trùng bản 8 từng cột (tín hiệu, chấm điểm, nhóm bối cảnh); lọc zone đúng là hàm `bc9.nhom9` của sổ zone; mô phỏng lại độc lập cả 455 lệnh khớp kết quả, nến thoát và R; 13 tín hiệu không chấm đều có lý do; cố ý làm hỏng chỉ số / mức stop-loss thì test phải đỏ. |
| `tests/test_r30_m5.py` | 18 | Từng hàm đo trên ca tính tay; chặn giai đoạn 2; các lát cắt phủ kín không trùng; nhóm mà trần stop-loss loại ra và bảng theo tháng cộng lại đủ; `out/m5_do.txt` đang nằm trong repo đúng là kết quả của mã hiện tại. |
| `tests/test_ve_m5.py` | 27 | Chỉ số nến và giá trên trang là nến M5; thắng / thua rơi đúng nến; số lệnh từng mục và từng bộ lọc khớp bảng; khuôn thiếu một chuỗi cần vá thì báo lỗi; trang đang nằm trong repo đúng là trang của mã hiện tại. |
