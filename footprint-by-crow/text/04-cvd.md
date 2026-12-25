# Chương 4 — Delta tích luỹ (CVD): đồng thuận, phân kỳ, hội tụ

[← Mục lục tra cứu](../README.md)

---

**Trang 17** · ảnh gốc: [p017.png](../images/p017.png)

## 4.1 CVD là gì

**CVD** (cumulative volume delta) cộng dồn delta của từng nến theo thời gian. Nó cho biết từ đầu phiên tới giờ, tổng cộng bên mua chủ động hay bên bán chủ động đã ra tay nhiều hơn. Trên Footprint by Crow, CVD nằm dưới thanh Delta và được vẽ thành **nến**:

**Nến xanh**: trong khoảng thời gian đó mua chủ động nhiều hơn, CVD đi lên. **Nến đỏ**: bán chủ động nhiều hơn, CVD đi xuống. Màu này nói về CVD, không nói giá tăng hay giảm.

**Thân nến** chính là delta của nến đó; **râu** là mức CVD cao nhất và thấp nhất chạm tới trong nến. Râu dài phía trên nghĩa là có lúc phe mua đẩy mạnh rồi bị bán lại ngay trong nến.

Mặc định CVD bắt đầu lại từ 0 ở đầu mỗi phiên (H4, H8: mỗi tuần; D: mỗi tháng). Có thể đổi sang **Không reset** (mục 12.1). Con số cạnh chữ "CVD phiên" là CVD của nến cuối cùng trên màn hình.

Điều quan trọng không phải là CVD đang âm hay dương, mà là **CVD có đi cùng giá hay không**.

### Hiểu đúng và hiểu sai: CVD

**Đúng:** CVD cho biết trong phiên bên nào ra tay chủ động nhiều hơn, và quan trọng nhất là nó có đi cùng giá hay không.

**Sai:** CVD âm là phe bán đang thắng, nên bán. Ở ví dụ GC ngày 15/12 (mục 4.3), CVD âm suốt buổi chiều trong khi giá vẫn lên đỉnh mới: lệnh mua chờ đã nâng giá dù bán chủ động nhiều hơn.

**Đúng:** so độ dốc CVD với độ dốc giá. CVD dốc mà giá đi ít là bị hấp thụ; giá đi nhiều mà CVD đi ít là thị trường mỏng hoặc phía bên kia đã rút lệnh.

**Sai:** so con số CVD giữa các ngày hoặc giữa các mã. Khối lượng mỗi ngày khác nhau và CVD về 0 đầu phiên; chỉ so hình dạng trong cùng một lần reset.

**Sai:** phân kỳ hay hội tụ là tín hiệu vào lệnh. Chúng chỉ là cảnh báo; điểm vào cần đúng chỗ và cần cấu trúc xác nhận (mục 4.4, 4.5).

## 4.2 Bốn tình huống cần nhận ra

**Hình 4.1.** Đường đen là giá, đường tím là CVD (vẽ gọn thành đường cho dễ hiểu, trên tool là nến). Nét đứt nối hai đỉnh hoặc hai đáy để so.

> *Chữ trong hình (xem ảnh trang):* A. Đồng thuận tăng (xác nhận) · Giá · CVD · Giá: đỉnh cao hơn · CVD: đỉnh cao hơn · → Xu hướng khoẻ, đi theo · B. Phân kỳ giảm · Giá · CVD · Giá: đỉnh cao hơn · CVD: đỉnh THẤP hơn · → Lực mua yếu dần · C. Hội tụ (phân kỳ tăng) · Giá · CVD · Giá: đáy thấp hơn · CVD: đáy CAO hơn · → Lực bán yếu dần · D. Bị hấp thụ · Giá · CVD · Giá: đi ngang ở đỉnh · CVD: tăng dồn dập · → Người bán chờ đang nuốt

---

**Trang 18** · ảnh gốc: [p018.png](../images/p018.png)

| Tình huống | Giá và CVD | Ý nghĩa |
|---|---|---|
| Đồng thuận (xác nhận) | Cùng tạo đỉnh cao hơn, hoặc cùng tạo đáy thấp hơn | Lực chủ động đứng sau chuyển động giá. Xu hướng khoẻ, ưu tiên đi theo. |
| Phân kỳ (phân kỳ giảm) | Giá đỉnh cao hơn, CVD đỉnh thấp hơn | Đỉnh mới được tạo với ít mua chủ động hơn: phe mua yếu dần (kiệt sức), hoặc giá được kéo lên bởi người bán khống đóng lệnh. |
| Hội tụ (phân kỳ tăng) | Giá đáy thấp hơn, CVD đáy cao hơn | Đáy mới được tạo với ít bán chủ động hơn: phe bán yếu dần. |
| Bị hấp thụ | CVD tăng (giảm) dồn dập nhưng giá đi ngang hoặc ngược chiều | Bên chủ động đổ lệnh mà không đẩy được giá: có lệnh chờ lớn đang nuốt. Thường báo đảo chiều ngược hướng CVD. |

#### VỀ CHỮ "HỘI TỤ"

Trong cộng đồng trader Việt Nam, "phân kỳ" thường dùng cho tín hiệu giảm (đỉnh giá cao hơn, đỉnh chỉ báo thấp hơn) và "hội tụ" cho tín hiệu tăng (đáy giá thấp hơn, đáy chỉ báo cao hơn). Tài liệu nước ngoài gọi cả hai là divergence (bearish / bullish). Tài liệu này dùng theo cách gọi quen thuộc ở Việt Nam. Còn khi giá và CVD cùng hướng, tài liệu gọi là **đồng thuận** để khỏi nhầm.

## 4.3 Ví dụ thật: đỉnh GC ngày 15/12

**Hình 4.2.** GC 5 phút ngày 15/12, khung dưới cùng là nến CVD (đã kéo cao để dễ nhìn). Đỉnh 1 lúc 17:05 ở 3.730,3; đỉnh 2 lúc 20:15 cao hơn, ở 3.734,5, nhưng CVD tại đỉnh 2 thấp hơn (−217 so với −148). Kết hợp với Hình 3.6 (hàng cao nhất 0 × 3, mua chủ động mỏng dần), đây là một đỉnh kiệt sức có phân kỳ. Sau đó giá giảm hơn 30 USD và CVD gãy theo. Đường hồng **Bear Div** là do tool tự vẽ: nó đã báo từ đỉnh 19:30, tức sớm hơn đỉnh thật 45 phút và 3 USD, một ví dụ rõ vì sao không bán ngay khi thấy chữ.

Chú ý: độ lệch CVD giữa hai đỉnh ở ví dụ này không lớn. Phân kỳ hiếm khi "đẹp như sách". Điều làm nó đáng tin là **nhiều dấu hiệu cùng chỉ một hướng**: đỉnh mới ở vùng giá cao của ngày, footprint kiệt sức ở đỉnh, CVD không theo, và nến sau không vượt được đỉnh.

> *Chữ trong hình (xem ảnh trang):* 1 · 2 · 1 · 2 · Giá: đỉnh 2 cao hơn đỉnh 1 · CVD: đỉnh 2 thấp hơn đỉnh 1

---

**Trang 19** · ảnh gốc: [p019.png](../images/p019.png)

## 4.4 Dùng CVD có kỷ luật

1. **Chỉ xét phân kỳ tại mức giá đã đánh dấu** (VAH/VAL, đỉnh đáy hôm trước, dải ±2σ, POC tuần). Phân kỳ ở giữa vùng giá hầu như là nhiễu.

2. **Phân kỳ là cảnh báo, không phải điểm vào.** Chờ cấu trúc xác nhận: nến đóng ngược, gãy đáy (đỉnh) gần nhất ở khung vào lệnh, delta lật chiều.

3. **So hai điểm trong cùng một lần reset.** CVD về 0 đầu phiên, nên so đỉnh hôm nay với đỉnh hôm qua bằng CVD phiên là sai. Với so sánh qua nhiều ngày, dùng khung H4 (CVD tuần).

4. **Trong ngày xu hướng mạnh, phân kỳ có thể chồng lên phân kỳ hàng giờ** mà giá vẫn chạy. Nếu vùng giá trị đang dịch mạnh một chiều (chương 7), đừng bắt đỉnh bằng phân kỳ.

5. **Nhìn trường hợp "bị hấp thụ" kỹ nhất.** CVD tăng vọt mà giá không lên là tín hiệu rõ ràng hơn phân kỳ đỉnh–đỉnh nhiều.

#### PHẢN BIỆN

Có những ngày xuất hiện rất nhiều phân kỳ và phần lớn đều thua: đây là nhận xét lặp lại nhiều lần trên diễn đàn trader.

CVD của BTC trên tool là CVD của Binance. Một sàn khác có thể cho CVD khác. Giá BTC tăng do hợp đồng vĩnh cửu dẫn dắt trong khi thị trường giao ngay đứng yên thường được xem là mong manh.

CVD đo lực chủ động, không đo ý định: người bán khống đóng lệnh cũng là "mua chủ động".

Đừng đổi điểm reset hay khung thời gian sau khi đã thấy phân kỳ để "cho khớp": đó là tự lừa mình.

## 4.5 Divergence tự động: Bull Div và Bear Div

**Hình 4.3.** GC 15 phút ngày 24/12 trên điện thoại, bật Divergence.

Bật ô **Divergence** trên thanh công cụ, tool tự tìm chỗ bất thường giữa giá và CVD rồi nối hai đỉnh (đáy) trên cả hai khung:

**Bear Div**: giá lên đỉnh cao hơn nhưng CVD thấp hơn đỉnh trước.

**Bull Div**: giá xuống đáy thấp hơn nhưng CVD cao hơn đáy trước.

Cách tool chọn: đỉnh (đáy) phải vượt hẳn 10 nến bên trái, và chờ thêm **2 nến đóng** bên phải mới xác nhận. Vì vậy chữ hiện trễ 2 nến, nhưng đã hiện là **giữ nguyên, không tự xoá**. Hai đỉnh cách nhau từ 3 đến 60 nến. CVD có reset thì chỉ so trong cùng một phiên.

### Hiểu đúng và hiểu sai: Bull Div, Bear Div

**Đúng:** đây là chuông báo "nhìn vào đây". Nó giúp bạn khỏi bỏ sót, không quyết định thay bạn.

**Sai:** thấy Bear Div là bán. Tự nó chỉ đúng khoảng một nửa số lần (bảng dưới).

**Đúng:** chỉ dùng khi giá đang ở vùng đã đánh dấu: Base hoặc Order Block của H1, VAH/VAL, đỉnh đáy hôm trước, và thuận xu hướng khung lớn.

**Sai:** không có Div thì không đảo chiều. Phần lớn đỉnh đáy lớn không có dấu này.

Số đo trên dữ liệu thật của tool. "Đúng" nghĩa là từ lúc chữ hiện ra, giá đi đúng hướng một đoạn bằng 1 ATR (biên độ trung bình một nến) trước khi đi sai hướng 1 ATR. Tung đồng xu là 50%.

---

**Trang 20** · ảnh gốc: [p020.png](../images/p020.png)

| Trường hợp | BTC 15 phút, 1 năm | GC và NQ, 5 và 15 phút, khoảng 1 tháng |
|---|---|---|
| Mọi Bull / Bear Div | 50% (174/347) | 48% (97/203) |
| Div nằm trong Order Block của H1 | 49% (53/109) | 58% (34/59) |
| Đỉnh đáy lớn có Div đi kèm | 11,5% (139/1.206) | 12,5% (70/559) |

#### PHẢN BIỆN: ĐỪNG TIN CON SỐ ĐẸP

Nhiều nơi quảng cáo phân kỳ đúng 70–80%. Khi đo hẳn hoi, tín hiệu tự động đứng một mình gần như tung đồng xu, và cứ 8–9 đỉnh đáy lớn thì chỉ có 1 cái có dấu này. Giá trị của nó nằm ở **chỗ xuất hiện** và **cách vào lệnh**, không ở bản thân chữ Div. Setup 7 ở chương 10 cho thấy khi thêm vùng Base H1 và xu hướng H1 thì kết quả khá hơn, nhưng số mẫu vẫn còn ít.
