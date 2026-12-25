# Chương 7 — TPO / Market Profile

[← Mục lục tra cứu](../README.md)

---

**Trang 23** · ảnh gốc: [p023.png](../images/p023.png)

Market Profile do J. Peter Steidlmayer (trader sàn CBOT) phát triển và được công bố năm 1985; James Dalton sau đó hệ thống hoá thành phương pháp đọc thị trường qua các cuốn Mind Over Markets và Markets in Profile. Ý tưởng chính: **thời gian giá ở lại một mức cho biết thị trường chấp nhận mức đó đến đâu**.

## 7.1 Dựng một profile TPO

**Hình 7.1.** Mỗi khối 30 phút mang một chữ cái (A, B, C…). Giá chạm mức nào trong khối nào thì mức đó in chữ của khối ấy. Dồn tất cả chữ sang trái sẽ ra profile. Ở đây POC là mức có 4 chữ; vùng giá trị gồm các mức quanh POC chứa khoảng 70% số chữ.

## 7.2 Các mốc cần biết

| Mốc | Là gì | Đọc thế nào |
|---|---|---|
| POC | Mức có nhiều chữ nhất | Giá "công bằng" của phiên; nam châm trong ngày cân bằng |
| Vùng giá trị (VA), VAH, VAL | Vùng quanh POC chứa khoảng 70% số TPO, cộng dần các hàng lớn hơn ở hai bên | Trong VA là "giá hợp lý", ngoài VA là đắt hoặc rẻ |
| Initial Balance (IB) | Biên độ của 2 chữ đầu (giờ đầu tiên) | IB hẹp dễ có ngày mở rộng mạnh; IB rộng hay là ngày xoay |
| Mở rộng biên độ (range extension) | Giá đi ra ngoài IB | Dấu hiệu người tham gia khung lớn vào cuộc |
| Chữ đơn (single prints) | Mức chỉ có 1 chữ, nằm giữa profile | Dấu vết cú đi nhanh một chiều; còn chưa bị lấp thì phe tạo ra nó vẫn kiểm soát |
| Đuôi (tail, excess) | Từ 2 chữ đơn trở lên ở đỉnh hoặc đáy phiên | Bị từ chối mạnh: phiên đấu giá ở cực trị đó đã xong |
| Đỉnh/đáy xấu (poor high/low) | Cực trị phẳng, ≥ 2 chữ cùng giá, không có đuôi | Đấu giá chưa xong, phiên dừng vì hết giờ chứ không vì hết người |
| POC trần (naked / virgin POC) | POC phiên cũ giá chưa quay lại chạm | Mục tiêu tham chiếu (xem phản biện ở mục 7.9) |

### Hiểu đúng và hiểu sai: các mốc TPO

**Đúng:** vùng giá trị là nơi thị trường ở lâu nhất trong phiên, tức nơi hai bên chấp nhận giá.

**Sai:** VAH luôn là kháng cự, VAL luôn là hỗ trợ. Đó là mốc để xem phản ứng. Trong ngày xu hướng giá đi xuyên qua mà không dừng.

**Sai:** giá vượt VAH là phá vỡ. Đó mới là thăm dò. Phá vỡ thật cần chấp nhận: ở ngoài ít nhất 2 khối 30 phút và TPO tích luỹ ở vùng mới.

> *Chữ trong hình (xem ảnh trang):* Giá chạy trong 4 khối 30 phút · A · 21:30 · B · 22:00 · C · 22:30 · D · 23:00 · 102 · 103 · 104 · 105 · 106 · 107 · 108 · 109 · 110 · dồn sang trái · A · B · D · A · B · C · D · A · B · C · D · A · C · A · C · B · C · VAH · VAL · POC (4 chữ) · IB = biên độ khối A + B · ← chữ đơn ở đỉnh (tail) · ← chữ đơn ở đáy · Cách đọc · Mỗi khối 30 phút mang 1 chữ cái. · Giá chạm mức nào thì in chữ ở mức đó. · Dồn chữ sang trái ra hình phân phối. · Mức nhiều chữ nhất là POC. · Vùng chứa ~70% số chữ quanh POC · là vùng giá trị (Value Area). · Chữ đỏ: giờ Mỹ (như tool).

---

**Trang 24** · ảnh gốc: [p024.png](../images/p024.png)

**Đúng:** đuôi (từ 2 chữ đơn trở lên ở cực trị) cho thấy thị trường từ chối mạnh mức đó. Đỉnh, đáy có đuôi là chỗ tốt để đặt dừng lỗ phía sau.

**Sai:** một chữ đơn ở đỉnh là đuôi. Một chữ có thể chỉ là một cú chọc trong 30 phút; cần từ 2 chữ trở lên.

**Sai:** đỉnh xấu chắc chắn sẽ bị phá lại. Thống kê công khai cho tỷ lệ chỉ cao hơn một mức giá bất kỳ một chút (mục 7.9). Dùng làm mục tiêu, không làm lý do vào lệnh.

## 7.3 TPO trên Footprint by Crow

**Hình 7.2.** BTC, TPO Ngày, từ 17/12 đến 21/12 (đang chạy), mỗi ô 50 USD, 30 phút một chữ. **1** Đường vàng: POC theo TPO. **2** Đường gạch xám: VAH và VAL, kéo dài sang ngày sau để thấy vùng giá trị dịch chuyển. Nền sáng hơn phía sau chữ là vùng giá trị; chữ ngoài vùng giá trị được làm mờ. **3** Vạch xanh lá: Initial Balance. **4** Chữ đỏ: giờ Mỹ (9:30–16:00 New York, thứ Hai đến thứ Sáu); thứ Bảy 19/12 và Chủ nhật 20/12 không có chữ đỏ. **5** Volume profile của ngày, màu theo bên thắng. **6** Ô viền vàng: POC theo khối lượng. **7** Tam giác đỏ: giá đóng cửa (hoặc giá hiện tại). **8** Nhãn: ngày, tổng khối lượng V, delta Δ của cả ngày.

#### LƯU Ý QUAN TRỌNG VỀ IB TRÊN TOOL

Vạch xanh IB là biên độ của **2 chữ đầu tiên của profile đang xem**. Với TPO Ngày, đó là giờ đầu của phiên CME (khoảng 06:00–07:00 sáng VN) với NQ, GC, hoặc 07:00–08:00 sáng VN với BTC: giờ châu Á, thanh khoản thấp. IB "kinh điển" của Dalton là giờ đầu phiên Mỹ (9:30–10:30 New York, tức 21:30–22:30 giờ VN mùa đông). Muốn dùng IB phiên Mỹ: tìm **hai khối chữ đỏ đầu tiên** trong ngày và tự kẻ biên độ của chúng. Mọi thống kê về IB trên mạng đều nói về IB phiên Mỹ, đừng áp vào vạch xanh của profile 24 giờ.

> *Chữ trong hình (xem ảnh trang):* 1 · 2 · 3 · 4 · 5 · 6 · 7 · 8 · 19/12: dáng P

---

**Trang 25** · ảnh gốc: [p025.png](../images/p025.png)

## 7.4 Bốn loại TPO trên tool

**Hình 7.3.** NQ, TPO Phiên: mỗi ngày chia 3 profile Á (từ khi CME mở tới 15:00 VN), Âu (15:00–20:00) và Mỹ (từ 20:00 tới khi CME đóng).

**Hình 7.4.** BTC, TPO Tuần, 8 tuần. Profile tuần cho thấy vùng cân bằng nhiều ngày và các vùng giá trị lớn.

| Loại | Một profile là | Dùng khi |
|---|---|---|
| M30 | 30 phút, 1 giờ hoặc 4 giờ (chọn trong "Độ dài") | Xem cấu trúc trong ngày rất chi tiết, ví dụ giá đang xây giá trị cao dần hay thấp dần |
| Phiên | Một phiên Á, Âu hoặc Mỹ | NQ, GC: tách phiên Mỹ khỏi phần còn lại; xem phiên đêm tạo giá trị ở đâu trước khi Mỹ mở |
| Ngày | Một phiên CME (NQ, GC) hoặc một ngày UTC (BTC) | Bản đồ chính hằng ngày: VAH, VAL, POC hôm qua |
| Tuần | Một tuần | Bối cảnh lớn: vùng cân bằng nhiều ngày, POC tuần, VA tuần |

#### NÊN DÙNG LOẠI NÀO CHO TỪNG MÃ

**BTC** không có giờ mở hay đóng cửa chính thức nên tách phiên chỉ là quy ước. Dùng **TPO Ngày và TPO Tuần** làm khung chính; đây cũng là đồng thuận của cộng đồng crypto (ngày bắt đầu 00:00 UTC, tuần bắt đầu thứ Hai). Profile cuối tuần mỏng (khối lượng thường thấp hơn hẳn ngày thường) nên kém tin cậy hơn; thứ Hai là lúc kiểm tra lại khi thanh khoản quay về.

**NQ, GC**: TPO Ngày cho bối cảnh, TPO Phiên để xem riêng phiên Mỹ. Phần lớn trader Market Profile lấy cấu trúc từ giờ Mỹ và coi phiên đêm là tham chiếu riêng (đỉnh, đáy đêm). Với vàng, nhiều người coi phiên chính bắt đầu sớm hơn chứng khoán (khoảng 8:20 New York).

## 7.5 Hình dạng profile

**Hình 7.5.** Năm hình dạng hay gặp. Thanh vàng là POC.

**D (cân bằng)**: chuông cân đối, POC ở giữa. Hai bên chấp nhận giá, hay đánh từ biên về giữa.

**P**: phần dày ở trên, đuôi mỏng ở dưới. Thường là người bán khống đóng lệnh hơn là người mua mới. Một ngày P giữa xu hướng giảm chưa phải đáy bền.

**b**: ngược lại, thường là người mua thoát lệnh.

> *Chữ trong hình (xem ảnh trang):* D (cân bằng) · Hai bên chấp nhận giá, · POC ở giữa · P · Dày ở trên, đuôi dưới: · thường là đóng lệnh bán · b · Dày ở dưới, đuôi trên: · thường là thoát lệnh mua · B (phân phối kép) · Hai vùng giá trị, giữa · là chữ đơn: hỗ trợ/kháng cự · Xu hướng (mỏng) · Dài, mỏng, giá trị · dịch một chiều

---

**Trang 26** · ảnh gốc: [p026.png](../images/p026.png)

**B (phân phối kép)**: hai vùng giá trị nối bằng chữ đơn; vùng mỏng ở giữa hay thành hỗ trợ/kháng cự.

**Xu hướng**: dài, mỏng, vùng giá trị dịch một chiều. Đừng bắt đỉnh đáy.

**Hình 7.6.** NQ ngày 18/12, mỗi ô 10 điểm.

**Ví dụ Hình 7.6**: NQ ngày 18/12 là một ngày xu hướng tăng dạng phân phối kép. Phần dưới (giờ Á, Âu, chữ xám, và đầu giờ Mỹ) cân bằng quanh 27.400–27.700; trong giờ Mỹ (chữ đỏ) giá bứt lên, đi rất nhanh qua vùng 27.800–27.950 (ít chữ) rồi tạo vùng giá trị thứ hai ở 28.000–28.150 và đóng cửa gần đỉnh. Chú ý: **POC theo TPO** (đường vàng) nằm ở vùng dưới, nơi giá ở lâu nhất, nhưng **POC theo khối lượng** (ô vàng bên phải) nằm ở vùng trên, nơi tiền vào nhiều nhất. Thời gian và tiền đã kể hai câu chuyện khác nhau; câu chuyện của tiền mới là câu chuyện của phiên Mỹ.

Theo các tóm tắt sách Dalton, chính ông cũng cảnh báo rằng một profile đang có dáng P hay b chưa chứng minh được nguyên nhân. Hình dạng là gợi ý để đặt câu hỏi, rồi footprint và delta trả lời.

## 7.6 Loại ngày và kiểu mở cửa

| Loại ngày | IB | Mở rộng biên độ | Cách đánh |
|---|---|---|---|
| Normal | Rộng | Gần như không | Đánh từ biên về giữa. Hiếm gặp |
| Normal Variation | Vừa | Một phía, khoảng ≤ 1 lần IB | Theo phía đã phá; biên IB phía kia thường giữ. Phổ biến nhất |
| Trend | Hẹp | Liên tục một chiều | Không đánh ngược; vào lệnh khi giá hồi |
| Double Distribution | Hẹp | Yên rồi bứt sang vùng mới | Vùng chữ đơn ở giữa là hỗ trợ/kháng cự |
| Neutral | — | Cả hai phía | Đóng giữa: lưỡng lự; đóng ở cực trị: một bên thắng cuối phiên |
| Non-trend | Rất hẹp | Gần như không | Ít cơ hội; hay xảy ra trước tin lớn |

#### PHẢN BIỆN

Loại ngày chỉ rõ về cuối phiên; đừng gắn nhãn sớm, ít nhất phải chờ hết IB. Bộ phân loại này được thiết kế cho thị trường có **một phiên chính**: áp lên profile 24 giờ (BTC, hoặc NQ/GC xem cả ngày) thì gần như ngày nào cũng thành "Neutral".

**Kiểu mở cửa**, xếp theo độ tin cậy giảm dần: **Open Drive** (mở là đi thẳng một chiều, không quay lại giá mở); **Open Test Drive** (thử một mốc như đỉnh hôm qua, không tìm được giao dịch, quay đầu đi mạnh chiều ngược lại); **Open Rejection Reverse** (đi một chiều, gặp lực đối nghịch và bị đẩy ngược qua vùng mở cửa); **Open Auction** (xoay hai phía quanh giá mở; nằm trong biên độ hôm trước thì ngày thường thiếu niềm tin). Vị trí mở

---

**Trang 27** · ảnh gốc: [p027.png](../images/p027.png)

cửa so với hôm trước cũng quan trọng: mở trong VA và được chấp nhận thường là ngày cân bằng; mở ngoài VA hoặc ngoài biên độ và được chấp nhận thì dễ thành ngày có hướng. Kiểu mở cửa chỉ có nghĩa với phiên Mỹ của NQ, GC.

## 7.7 Dịch chuyển vùng giá trị

Đây là công cụ quan trọng nhất của TPO để biết thị trường đang **cân bằng hay có xu hướng**, và xu hướng còn khoẻ hay đã già. So vùng giá trị hôm nay với hôm qua:

**Hình 7.7.** Sáu kiểu quan hệ giữa vùng giá trị hai ngày liền nhau.

**Không chồng lấn** (cao hơn hẳn hoặc thấp hơn hẳn) là tín hiệu có hướng mạnh nhất: một bên đã kéo được "giá hợp lý" sang vùng mới.

**Chồng lấn nhiều** là cân bằng: đánh từ biên về giữa, đừng đuổi theo cú phá.

**Bên trong** (VA hôm nay nằm gọn trong VA hôm qua): thị trường co lại, đang chờ; cú bứt sau đó thường mạnh.

**Khoảng dịch ngắn dần qua nhiều ngày** trong một xu hướng: xu hướng già, sắp cân bằng hoặc đảo. Đây là dạng **kiệt sức nhiều ngày** trên TPO (Dalton theo dõi khoảng dịch của VA và POC mỗi ngày chính vì điều này).

**Đọc Hình 7.2 (BTC):** ngày 18/12 vùng giá trị thấp (khoảng 44.300–45.600). Sang thứ Bảy 19/12, vùng giá trị **cao hơn hẳn, không chồng lấn** (46.800–47.300) với dáng P: tăng mạnh nhưng nhiều khả năng là đóng lệnh bán, lại vào cuối tuần thanh khoản mỏng. Chủ nhật 20/12 vùng giá trị **thấp hơn, gần như không chồng lấn** (46.250–46.850). Thứ Hai 21/12 tiếp tục **thấp hơn hẳn** (45.450–46.050). Hai ngày giá trị dịch xuống liên tiếp sau một cú tăng cuối tuần: cú tăng ngày 19/12 không được chấp nhận. Người mua đuổi theo ngày thứ Bảy đang bị kẹt.

Ngưỡng "chồng lấn" mỗi nguồn một kiểu (60%, 70% hay 80% diện tích). Chọn một ngưỡng và dùng nhất quán.

### Hiểu đúng và hiểu sai: dịch chuyển vùng giá trị

**Đúng:** vùng giá trị dịch cùng một hướng nhiều ngày liền, không chồng lấn, là xu hướng thật. Đi theo nó: mua khi giá hồi về vùng giá trị hôm trước (bán, nếu xu hướng giảm).

**Sai:** một ngày vùng giá trị cao hơn là xu hướng tăng đã bắt đầu. BTC ngày 19/12 có vùng giá trị cao hơn hẳn, nhưng dáng P và vào cuối tuần; hai ngày sau vùng giá trị quay xuống. Cần ngày tiếp theo xác nhận.

**Đúng:** vùng giá trị dịch ngắn dần rồi chồng lấn là xu hướng đang già, sắp chuyển sang cân bằng.

**Sai:** giá đóng cửa cao hơn hôm qua là giá trị đã lên. Thứ cần so là cả vùng giá trị, không phải giá đóng cửa; giá có thể đóng cao mà phần lớn thời gian vẫn giao dịch ở dưới.

## 7.8 Hấp thụ và kiệt sức trên TPO

Hấp thụ và kiệt sức không chỉ có trong footprint. TPO và volume profile bên cạnh nó cho thấy cùng hiện tượng ở khung lớn hơn, và đây thường là chỗ các thế vào lệnh mạnh nhất xuất hiện: **khi footprint và TPO cùng kể một câu chuyện**.

> *Chữ trong hình (xem ảnh trang):* Cao hơn · Hôm qua · Hôm nay · Không chồng lấn: · bên mua kiểm soát · Cao hơn, chồng lấn · Hôm qua · Hôm nay · Nghiêng về tăng, · niềm tin vừa · Chồng lấn / không đổi · Hôm qua · Hôm nay · Cân bằng: đánh · từ biên về giữa · Thấp hơn, chồng lấn · Hôm qua · Hôm nay · Nghiêng về giảm, · niềm tin vừa · Thấp hơn · Hôm qua · Hôm nay · Không chồng lấn: · bên bán kiểm soát · Bên trong (co hẹp) · Hôm qua · Hôm nay · Thị trường chờ, · hay có cú bứt

---

**Trang 28** · ảnh gốc: [p028.png](../images/p028.png)

| Hiện tượng | Trên footprint | Trên TPO và volume profile | Ý nghĩa |
|---|---|---|---|
| Kiệt sức ở đỉnh | Khối lượng mỏng dần lên đỉnh, hàng cao nhất Bid ≈ 0, delta yếu dần, CVD phân kỳ | Mỗi khối 30 phút mới chỉ mở rộng thêm 1–2 ô rồi thôi; đỉnh phẳng (poor high) không có đuôi; volume ở phần mở rộng rất mỏng | Không còn ai muốn mua cao hơn. Đỉnh xấu dễ bị quay lại phá về sau, nhưng trước mắt giá hay xoay xuống về POC |
| Hấp thụ ở đỉnh | Mua chủ động rất lớn ở cực trị nhưng giá không lên; delta dương lớn, giá đứng | Nhiều chữ dồn ở rìa trên mà không mở rộng được; volume profile ở rìa dày và xanh đậm (mua chủ động thắng) nhưng giá vẫn không đi | Có người bán chờ lớn. Khi họ thắng, giá rơi nhanh và để lại đuôi bán |
| Từ chối mạnh | Đảo chiều nhanh sau hấp thụ, chuỗi mất cân bằng ngược chiều | Đuôi (≥ 2 chữ đơn) ở cực trị | Đấu giá ở cực trị đã xong; mức đó là hỗ trợ/kháng cự tốt |
| Chấp nhận | Chuỗi mất cân bằng theo hướng phá, nhịp hồi có delta nhỏ và bị đỡ | Giá ở ngoài VA cũ ≥ 2 khối 30 phút liền, TPO tích luỹ ở vùng mới, POC và VA dịch theo | Giá trị đã dịch chuyển: đi theo, đừng đánh ngược |
| Kiệt sức nhiều ngày | Delta các nhịp đẩy theo xu hướng nhỏ dần, CVD tuần phân kỳ | Vùng giá trị mỗi ngày dịch ít dần, rồi chồng lấn | Xu hướng già, chuyển sang cân bằng |

#### MẸO TRÊN TOOL

Rê chuột vào một mức giá trên TPO, dòng trên cùng hiện số TPO, khối lượng, bid, ask và delta của mức đó, kèm chữ cái và khung giờ. Muốn kiểm tra hấp thụ ở rìa profile, rê lên vài mức trên cùng: delta lớn một phía mà profile không mở rộng thêm là dấu hiệu cần xem footprint.

## 7.9 Quy tắc 80% và các "nam châm": số liệu nói gì

**Quy tắc 80%**: nếu giá mở cửa ngoài vùng giá trị hôm trước, quay vào trong và ở lại 2 khối 30 phút, thì "80%" giá sẽ chạy sang biên đối diện. Đây là quy tắc được nhắc nhiều nhất, và cũng bị kiểm chứng nhiều nhất:

| Ai kiểm tra | Thị trường, mẫu | Tỷ lệ chạm biên đối diện |
|---|---|---|
| TeamLBR (2008) | ES | 39% (16/41) |
| Traders Laboratory (2014) | Không rõ | 62,5% (75/120) |
| pitmate | NQ / ES | 45% / 57% |
| tick-stream | NQ 2019–2026 | khoảng 45%; một dải giá ngẫu nhiên cùng độ rộng: 47% |

Tương tự, các thống kê công khai về "POC trần", chữ đơn, đỉnh xấu đều cho tỷ lệ quay lại cao (khoảng 55– 80% trong vài ngày), nhưng gần bằng tỷ lệ của **một mức giá bất kỳ cùng khoảng cách**. Ví dụ một nghiên cứu trên 11.062 ngày cho thấy POC hôm qua được chạm 67,7% số ngày, so với 67,1% ở mức đối chứng. Lý do chính khiến các mức này "hay được quay lại" là **chúng ở gần giá**.

#### KẾT LUẬN PHẢN BIỆN

Quy tắc 80% thực tế là quy tắc 45–60% và phụ thuộc mạnh vào định nghĩa (phiên Mỹ hay 24 giờ, chạm hay đóng khối). POC trần, chữ đơn, đỉnh xấu là **mục tiêu chốt lời hợp lý** vì ở gần, không phải lý do để vào lệnh. Các số liệu trên do bên thứ ba tự công bố, chưa được kiểm chứng độc lập, nhưng chúng đủ để thấy những con số 80– 90% trên mạng là phóng đại.
