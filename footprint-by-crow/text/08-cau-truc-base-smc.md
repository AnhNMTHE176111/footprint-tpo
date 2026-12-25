# Chương 8 — Cấu trúc giá, Base và SMC

[← Mục lục tra cứu](../README.md)

---

**Trang 29** · ảnh gốc: [p029.png](../images/p029.png)

TPO và volume profile trả lời câu hỏi "ở đâu" bằng thời gian và khối lượng. **Cấu trúc giá** trả lời cùng câu hỏi đó bằng đỉnh và đáy: xu hướng đang đi đâu, đã đổi chưa, và vùng nào là nơi cú chạy lớn bắt đầu. Đây cũng là phần khung của cách giao dịch Footprint by Crow: **H1 cho biết vùng nào đáng canh, M15 và CVD cho biết lúc nào vào**.

## 8.1 Quy tắc quan trọng: chỉ giao dịch theo xu hướng

| Tên | Là gì | Nói lên điều gì |
|---|---|---|
| HH, HL | Đỉnh cao hơn, đáy cao hơn đỉnh đáy trước | Xu hướng tăng |
| LH, LL | Đỉnh thấp hơn, đáy thấp hơn đỉnh đáy trước | Xu hướng giảm |
| BOS (break of structure) | Giá đóng cửa vượt đỉnh (đáy) gần nhất, cùng hướng xu hướng đang có | Xu hướng còn tiếp tục |
| CHoCH (change of character) | Giá đóng cửa vượt đỉnh (đáy) gần nhất, ngược hướng xu hướng đang có | Dấu hiệu đầu tiên cho thấy xu hướng có thể đổi |

**Hình 8.1.** Trình tự chờ một xu hướng mới. **1** Giá tạo cực trị cuối của xu hướng cũ. Sau đó CHoCH: lần đầu giá phá ngược. **2** BOS: giá phá tiếp theo hướng mới, xác nhận xu hướng đã đổi; nhịp hồi ngay trước cú phá để lại vùng **Base**. **3** Giá hồi về Base: chỗ bắt đầu tìm tín hiệu vào lệnh.

Đọc hình từ trái sang phải thành ba câu:

1. **Có CHoCH chưa?** Chưa có thì xu hướng cũ vẫn còn, không đánh ngược.

2. **Có BOS xác nhận chưa?** Một CHoCH đơn lẻ hay chỉ là nhịp hồi mạnh. Chờ thêm cú phá cùng hướng mới.

3. **Giá đã hồi về Base chưa?** Không đuổi theo cú phá. Chờ giá quay lại vùng Base rồi mới xem CVD và footprint ở khung nhỏ.

### Hiểu đúng và hiểu sai: xu hướng, BOS, CHoCH

**Đúng:** phá vỡ tính bằng giá **đóng cửa**. Râu nến chọc qua rồi đóng lại bên trong là quét thanh khoản, không phải BOS.

**Sai:** thấy CHoCH là vào lệnh ngược ngay. CHoCH chỉ nói xu hướng cũ yếu đi; điểm vào phải chờ nhịp hồi.

**Đúng:** mỗi khung có xu hướng riêng. H1 giảm trong khi M15 tăng thường là nhịp hồi của H1. Xu hướng để chọn phía mua hay bán lấy từ khung lớn hơn (H1, H4), khung nhỏ chỉ để tìm điểm vào.

**Sai:** đổi khung liên tục cho tới khi thấy cấu trúc đúng ý mình. Chọn cố định một cặp khung, ví dụ H1 và M15.

> *Chữ trong hình (xem ảnh trang):* Đảo sang TĂNG: canh mua · BASE · CHoCH · BOS · LH · LL · LH · LL · HH · 3 · 1 · 2 · 1 cực trị cuối → 2 phá cấu trúc → 3 hồi về Base: chờ tín hiệu · Đảo sang GIẢM: canh bán · BASE · CHoCH · BOS · HL · HH · HL · HH · LL · 3 · 1 · 2 · 1 cực trị cuối → 2 phá cấu trúc → 3 hồi về Base: chờ tín hiệu

---

**Trang 30** · ảnh gốc: [p030.png](../images/p030.png)

## 8.2 Base: vùng giá là "điểm timing"

**Base** là vùng giá đứng lại ngắn (thường 1 đến vài nến) ngay trước khi chạy mạnh và phá cấu trúc. Ở đó một bên đã vào đủ lớn để đẩy giá đi. Khi giá quay lại, đây là chỗ đáng chờ phản ứng nhất. Trong ngôn ngữ SMC, Base gần như trùng với **Order Block (OB)**: nến ngược màu cuối cùng trước cú chạy.

**Cách kẻ Base trên H1:**

1. Tìm một cú chạy mạnh đã **phá cấu trúc** (có BOS hoặc CHoCH). Không phá cấu trúc thì không phải Base.

2. Lùi lại nơi cú chạy bắt đầu, lấy nến ngược màu cuối cùng hoặc cụm nến đi ngang ngắn ở đó.

3. Kẻ hộp bao vùng giá giao dịch chính của cụm nến và kéo dài sang phải. Râu quá dài có thể bỏ bớt.

4. Bỏ hộp đi khi có nến H1 **đóng cửa xuyên qua** nó.

**Hình 8.2.** GC khung 1 giờ. **1** Ngày 21/12, 11:00–12:00: giá đứng lại quanh 3.673–3.686 rồi đổ xuống, đó là Base phía bán. **2** Giá rơi khoảng 100 USD, thấp nhất gần 3.581 đêm 23/12. **3** Chiều 24/12 giá quay lại Base lần đầu, chạm 3.677,6 rồi quay xuống gần 3.640. Điểm vào cụ thể ở khung 15 phút nằm trong Setup 7 (chương 10).

### Hiểu đúng và hiểu sai: Base, Order Block

**Đúng:** Base cho biết chỗ cần nhìn kỹ. Lần quay lại đầu tiên đáng tin nhất; chạm nhiều lần thì lệnh chờ ở đó cạn dần.

**Sai:** đặt lệnh chờ sẵn ở mép Base rồi đi ngủ. Giá có thể đi xuyên qua mà không dừng. Phải có tín hiệu ở khung nhỏ trong vùng.

**Đúng:** Base thuận xu hướng khung lớn, trùng thêm VAH/VAL, POC tuần hoặc VWAP thì mạnh hơn.

**Sai:** kẻ Base ở mọi chỗ giá đi ngang. Chart đầy hộp thì hộp nào cũng "đúng", và không hộp nào giúp được bạn.

## 8.3 Các thành phần SMC

SMC (Smart Money Concepts) là một cách đặt tên phổ biến cho cấu trúc giá. Tên nghe lạ nhưng mỗi thứ là một ý đơn giản:

> *Chữ trong hình (xem ảnh trang):* BASE H1: 3.673–3.686 · 1 · 2 · 3

---

**Trang 31** · ảnh gốc: [p031.png](../images/p031.png)

**Hình 8.3.** Bốn nhóm thành phần của SMC. Hình vẽ cho phía tăng (OB, FVG) và phía đỉnh (EQH); phía còn lại đối xứng.

**Hình 8.4.** GC 15 phút, 23–25/12, bật SMC và Divergence. **1** CHoCH: nét liền là cấu trúc lớn, nét đứt là cấu trúc nhỏ. **2** BOS: xu hướng tăng tiếp tục. **3** OB phía mua (xanh). **4** OB phía bán (đỏ). **5** Weak High: đỉnh dễ bị vượt. **6** Strong Low: đáy đã tạo ra cú phá, khó phá hơn. **7** Bear Div xuất hiện đúng lúc giá chạm Base H1 của Hình 8.2.

> *Chữ trong hình (xem ảnh trang):* Order Block (OB) · OB · phá đỉnh · Nến ngược màu cuối cùng trước cú chạy phá cấu trúc. · Hết hiệu lực khi có nến đóng cửa xuyên qua vùng. · Fair Value Gap (FVG) · FVG · 1 · 2 · 3 · Khoảng hở giữa râu nến 1 và râu nến 3: giá chạy quá nhanh, · gần như chỉ một bên giao dịch. Giá hay quay lại lấp. · EQH, EQL: hai đỉnh, hai đáy gần bằng nhau · EQH · quét qua rồi quay đầu · Dừng lỗ của người bán hay dồn ngay phía trên hai đỉnh bằng nhau: · chỗ có "thanh khoản", giá dễ chọc qua rồi mới quay. · Premium, Discount, Strong, Weak · Premium: đắt · mốc 50% · Discount: rẻ · Strong Low · Weak High · Xu hướng tăng: đáy tạo ra cú phá là Strong (khó phá), · đỉnh là Weak (dễ bị vượt). Ưu tiên mua ở nửa dưới. · 1 · 2 · 3 · 4 · 5 · 6 · 7

---

**Trang 32** · ảnh gốc: [p032.png](../images/p032.png)

| Trên tool | Cách tool tính |
|---|---|
| Internal / Swing Structure | Đỉnh đáy được xác nhận sau khi có thêm 5 nến (cấu trúc nhỏ) hoặc 20 nến (cấu trúc lớn) ở bên phải. Tín hiệu hiện trễ nhưng không nhấp nháy, không tự xoá |
| Order Block | Nến ngược màu cuối cùng trước cú phá cấu trúc. Vẽ tối đa 5 vùng còn hiệu lực gần nhất; mất khi có nến đóng cửa xuyên qua |
| FVG | Khoảng hở giữa râu nến 1 và râu nến 3, bỏ qua khe quá nhỏ; mất khi giá đã lấp hết |
| EQH, EQL | Hai đỉnh (đáy) nhỏ liền nhau gần bằng giá, ở giữa chưa bị vượt |
| Strong / Weak, Premium / Discount | Theo hướng của cấu trúc lớn; mốc 50% là giữa biên độ đang xét |

### Hiểu đúng và hiểu sai: SMC

**Đúng:** SMC giúp đánh dấu vùng nhanh và nhất quán. Bật OB và Structure là đủ dùng; các phần khác bật khi cần.

**Sai:** OB là nơi "ngân hàng đặt lệnh". Không ai thấy được điều đó từ nến. OB chỉ cho biết cú chạy bắt đầu ở đâu; footprint và CVD mới cho biết lần này có ai bảo vệ nó không.

**Đúng:** EQH, EQL là nơi hay có nhiều lệnh dừng. Giá chọc qua rồi đóng ngược lại là bối cảnh của Setup 6.

**Sai:** FVG nào cũng phải được lấp. Trong xu hướng mạnh, nhiều khoảng hở để lại rất lâu.

## 8.4 Ghép với CVD: tìm bất thường trong Base

Khi giá đã vào Base H1, xuống khung M15 và so giá với CVD:

| Giá ở Base phía bán | CVD | Làm gì |
|---|---|---|
| Giá tăng | Tăng theo | Không có gì bất thường, không vào lệnh |
| Giá lên đỉnh cao hơn | Thấp hơn đỉnh trước | Bất thường: giá lên mà mua chủ động yếu đi. Bắt đầu canh bán |
| Giá đứng yên trong Base | Tăng vọt | Bất thường: mua mạnh mà không đẩy được giá, có người bán chờ đang nuốt (hấp thụ) |
| Nến đóng cửa vượt hẳn Base | Tăng mạnh | Base đã hỏng, bỏ kịch bản bán |

Base phía mua thì đảo ngược lại: giá xuống đáy thấp hơn mà CVD cao hơn là bất thường. Cách vào lệnh, dừng lỗ, chốt lời ở **Setup 7, chương 10**.

#### PHẢN BIỆN

Hai người kẻ Base cùng một chart có thể ra hai hộp khác nhau. Hãy viết quy tắc kẻ của mình ra giấy và theo đúng nó.

Nhìn lại quá khứ, hộp nào giá bật cũng dễ thấy, hộp bị xuyên qua thì dễ quên. Khi luyện, đếm cả hai.

Hình 8.2 là một ví dụ đẹp. Nó cho thấy cách đọc, không chứng minh phương pháp luôn đúng. Số đo trên một năm dữ liệu nằm ở cuối Setup 7.

#### BÀI TẬP CHƯƠNG 8

Mở GC khung 1 giờ, tự kẻ Base của tuần này **trước**, rồi mới bật SMC và so với các ô OB tool vẽ. Ghi lại mỗi vùng: giá quay lại lần đầu thì bật, đi ngang hay xuyên qua? Lúc đó CVD ở M15 có bất thường không?
