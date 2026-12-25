# Chương 9 — Ghép lại: quy trình đọc từ trên xuống

[← Mục lục tra cứu](../README.md)

---

**Trang 33** · ảnh gốc: [p033.png](../images/p033.png)

Các trader dùng order flow lâu năm (Axia, Jigsaw, ShadowTrader và nhiều người khác) đều làm theo một trình tự giống nhau: **bối cảnh trước, mốc giá sau, footprint cuối cùng**. Footprint là công cụ xác nhận và tinh chỉnh điểm vào, không phải công cụ tìm ý tưởng.

## 9.1 Trước phiên (10–15 phút)

1. **Khung tuần.** Mở TPO Tuần và khung H4 (VWAP tuần). Thị trường đang cân bằng nhiều ngày hay có xu hướng? Vùng giá trị tuần ở đâu? Giá đang trong hay ngoài?

2. **Khung ngày.** Mở TPO Ngày. Đánh dấu VAH, VAL, POC hôm qua; xem vùng giá trị hôm qua so với hôm kia (dịch lên, dịch xuống, chồng lấn); đánh dấu đỉnh/đáy xấu, chữ đơn chưa lấp, POC trần gần giá.

3. **Khung H1.** Xu hướng H1 đang tăng hay giảm (BOS, CHoCH gần nhất)? Kẻ sẵn các vùng Base / Order Block chưa bị chạm lại, và chỉ canh lệnh thuận hướng H1 (chương 8).

4. **Phiên đêm** (NQ, GC). TPO Phiên: phiên Á, Âu đang xây giá trị ở đâu so với VA hôm qua? Đỉnh, đáy đêm là bao nhiêu?

5. **Viết kịch bản nếu–thì**, 2–3 dòng. Ví dụ: "Nếu mở trong VA và giữ trên POC thì chờ mua ở VAL. Nếu phá VAH và đứng được 2 khối thì mua khi hồi về VAH, mục tiêu POC tuần. Nếu chọc lên VAH thất bại thì bán về POC."

6. **Lịch tin.** Tin Mỹ thường ra lúc 20:30 hoặc 22:00 giờ VN (mùa đông), FOMC khoảng 02:00 sáng. Không vào lệnh mới quanh giờ tin.

## 9.2 Trong phiên

Chỉ phóng vào footprint 1–5 phút **khi giá đã tới mốc** trong kịch bản. Giữa hai mốc, ngồi yên.

Với NQ, GC: theo dõi IB phiên Mỹ (hai khối chữ đỏ đầu tiên), mở rộng biên độ, kiểu mở cửa, và các khối 30 phút có giữ đáy cao dần (one-timeframing) hay không.

Cập nhật kịch bản khi có thông tin mới: giá được chấp nhận ở vùng mới thì bỏ kịch bản đánh ngược.

#### 6 CÂU HỎI TRƯỚC KHI BẤM LỆNH

1. Đây có phải mốc tôi đã đánh dấu trước khi giá tới không?

2. Bối cảnh (cân bằng hay xu hướng, vùng giá trị dịch về đâu) có cho phép hướng này không?

3. Footprint có xác nhận không: hấp thụ, kiệt sức, chuỗi mất cân bằng, nến xác nhận đã đóng?

4. CVD đồng thuận với hướng vào, hay phân kỳ ủng hộ cú đảo?

5. Dừng lỗ đặt ở đâu và vì sao (cấu trúc nào sai thì mình sai)? Chốt lời đầu tiên có ít nhất 1,5 lần khoảng dừng lỗ không?

6. Có tin lớn trong 15 phút tới không?

Thiếu một câu "có" thì không vào. Đứng ngoài cũng là một quyết định giao dịch.

## 9.3 Sau phiên

Chụp lại chart TPO Ngày và vài footprint tại các mốc, ghi nhật ký: kịch bản đúng hay sai, vào lệnh ở đâu, vì sao, cảm xúc lúc đó. Một bài tập được cộng đồng Market Profile gợi ý: trước 22:30 giờ VN, ghi "cân bằng" hoặc "xu hướng" cho phiên Mỹ hôm đó; cuối phiên chấm lại. Làm liên tục 2 tuần, khả năng đọc bối cảnh sẽ khác hẳn.
