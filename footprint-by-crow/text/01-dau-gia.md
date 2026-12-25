# Chương 1 — Thị trường là một cuộc đấu giá

[← Mục lục tra cứu](../README.md)

---

**Trang 4** · ảnh gốc: [p004.png](../images/p004.png)

## 1.1 Hai loại lệnh và "bên chủ động"

Mọi giao dịch đều có hai phía. Một phía đặt **lệnh chờ** (limit order): "tôi mua 10 hợp đồng nếu giá về 100.02" rồi nằm im trong sổ lệnh. Phía kia đặt **lệnh thị trường** (market order): "mua ngay, giá nào cũng được", và lệnh này "ăn" vào các lệnh chờ đang có. Người đặt lệnh thị trường là **bên chủ động** (aggressor): họ chấp nhận trả giá kém hơn để được khớp ngay, vì vội.

**Hình 1.1.** Sổ lệnh đơn giản. Lệnh mua thị trường khớp ở giá Ask nên được ghi vào cột Ask (mua chủ động). Lệnh bán thị trường khớp ở giá Bid nên ghi vào cột Bid (bán chủ động). Footprint chỉ là bảng thống kê các lần khớp này theo từng mức giá.

Hiểu đúng điểm này sẽ tránh được nhầm lẫn lớn nhất của người mới: **số ở cột Bid không phải "lệnh mua"**. Cột Bid là khối lượng đã khớp tại giá bid, do người bán chủ động tạo ra. Người mua ở đó là người mua bị động, đã đặt sẵn lệnh chờ.

Một điểm nữa: bên chủ động không phải lúc nào cũng thắng. Lệnh chờ lớn có thể "nuốt" hết lực chủ động mà giá vẫn không đi. Phần lớn kỹ năng đọc order flow là nhận ra lúc nào lực chủ động có tác dụng và lúc nào bị hấp thụ.

### Hiểu đúng và hiểu sai: người mua, người bán

**Sai:** "giá lên vì có nhiều người mua hơn người bán". Mỗi hợp đồng khớp luôn có đúng một người mua và một người bán, nên tổng khối lượng mua luôn bằng tổng khối lượng bán.

**Đúng:** giá lên khi người mua chủ động sốt ruột hơn, ăn hết lệnh bán chờ ở mức này rồi phải lên mức cao hơn; hoặc khi người bán rút lệnh chờ lên cao. Giá xuống thì ngược lại.

**Sai:** khối lượng lớn ở một mức giá nghĩa là "tiền lớn đổ vào" theo một hướng.

**Đúng:** khối lượng lớn chỉ cho biết hai bên trao đổi nhiều ở đó, tức cả hai đều thấy mức giá đó hợp lý. Muốn biết ai thắng phải nhìn delta và xem giá có đi tiếp khỏi mức đó hay không.

## 1.2 Giá đi tìm người giao dịch

Lý thuyết đấu giá (Auction Market Theory, gốc từ J. Peter Steidlmayer và sau này là James Dalton) nhìn thị trường như một phiên đấu giá không bao giờ kết thúc. Giá tăng để **đi tìm người bán**, giảm để **đi tìm người mua**. Khi giá đến một vùng mà hai bên đều sẵn sàng giao dịch nhiều, thị trường dừng lại ở đó lâu. Vùng đó gọi là **giá trị** (value).

**Cân bằng** (balance): giá xoay quanh một vùng giá trị, chạm biên trên thì bị đẩy xuống, chạm biên dưới thì được đỡ lên. Phần lớn thời gian thị trường ở trạng thái này.

**Mất cân bằng** (imbalance, xu hướng): một bên lấn át, giá rời vùng cũ để tìm vùng giá trị mới. Đây là lúc có những cú chạy dài.

> *Chữ trong hình (xem ảnh trang):* Lệnh MUA chờ (Bid) · Giá · Lệnh BÁN chờ (Ask) · 100.06 · 42 · 100.05 · 35 · 100.04 · 28 · 100.03 · 30 · 100.02 · 25 · 100.01 · 33 · 100.00 · 40 · Lệnh MUA thị trường 30 · khớp ở giá Ask 100.03 · → ghi vào cột Ask = mua chủ động · Lệnh BÁN thị trường 20 · khớp ở giá Bid 100.02 · → ghi vào cột Bid = bán chủ động · Lệnh chờ (limit) nằm im trong sổ, là bên bị động. Lệnh thị trường (market) chủ động "ăn" lệnh chờ: footprint ghi lại phía chủ động này.

---

**Trang 5** · ảnh gốc: [p005.png](../images/p005.png)

**Chấp nhận** (acceptance): giá ra khỏi vùng cũ và ở lại đủ lâu, giao dịch nhiều ở vùng mới, vùng giá trị dịch theo.

**Từ chối** (rejection): giá thò ra rồi bị đẩy về nhanh, để lại ít giao dịch ở vùng mới.

Hai kiểu người tham gia hay được nhắc:

**Chủ động theo hướng mới** (initiative): mua ở trên vùng giá trị cũ, hoặc bán ở dưới nó. Họ chấp nhận giá "đắt" hoặc "rẻ" vì tin giá trị đang dịch chuyển.

**Phản ứng** (responsive): bán khi giá lên trên vùng giá trị, mua khi giá xuống dưới, vì cho rằng giá đã đi quá xa. Trong thị trường cân bằng, nhóm này thắng. Trong xu hướng, họ thua.

Người tham gia "khung thời gian khác" (other timeframe, OTF) như quỹ hay người giữ lệnh nhiều ngày là những người tạo ra các cú dịch chuyển giá trị lớn. Dấu vết của họ là những cú đi một chiều, profile dài và mỏng, đuôi từ chối rõ ở cực trị.

## 1.3 Ba câu hỏi khi nhìn chart

Mọi công cụ trong tài liệu này đều trả lời một trong ba câu hỏi. Nhớ ba câu này, bạn sẽ biết lúc nào dùng công cụ nào và không bị ngợp số liệu.

| Câu hỏi | Công cụ | Trên Footprint by Crow |
|---|---|---|
| 1. Ở đâu? Mức giá nào quan trọng, giá đang đắt hay rẻ so với giá trị | TPO / Market Profile, Volume Profile, VWAP và dải độ lệch chuẩn, cấu trúc giá và Base | Chế độ TPO (M30, Phiên, Ngày, Tuần), volume profile bên phải chart, VWAP phiên, tuần, tháng, nút SMC |
| 2. Ai đang chủ động? Bên mua hay bán đang tấn công | Footprint, delta, mất cân bằng chéo, CVD | Chế độ Footprint: các ô Bid × Ask, số đậm, Δ dưới nến, thanh Delta, nến CVD, Divergence |
| 3. Có ai đứng ra nhận không? Lực tấn công có tác dụng hay bị nuốt | Hấp thụ, kiệt sức, phân kỳ CVD, chấp nhận hay từ chối trên TPO | So delta với chuyển động giá, đọc cực trị của nến và của profile |

#### NGUYÊN TẮC VÀNG

Câu hỏi 1 luôn đi trước. Một tín hiệu footprint đẹp ở giữa hư không thường là nhiễu. Cùng tín hiệu đó ở VAH hôm qua, ở POC tuần hoặc ở dải +2σ của VWAP mới đáng để ý. Cộng đồng gần như đồng thuận ở điểm này: **profile cho biết ở đâu, footprint cho biết chuyện gì đang xảy ra ở đó**.
