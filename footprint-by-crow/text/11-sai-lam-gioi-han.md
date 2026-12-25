# Chương 11 — Sai lầm thường gặp và giới hạn của dữ liệu

[← Mục lục tra cứu](../README.md)

---

**Trang 40** · ảnh gốc: [p040.png](../images/p040.png)

## 11.1 Sai lầm khi đọc

1. **Soi từng con số trong từng nến** rồi tê liệt, hoặc vào lệnh quá nhiều. Footprint chỉ cần nhìn kỹ ở mốc.

2. **Mở quá nhiều khung và mã cùng lúc.** Một mã, ba khung (tuần/ngày, 15–30 phút, 1–5 phút) là đủ.

3. **So Bid và Ask theo hàng ngang** thay vì đường chéo; không có ngưỡng khối lượng tối thiểu.

4. **Bỏ qua khung lớn**: lấy tín hiệu 1 phút đánh ngược xu hướng H1.

5. **Đánh ngược ngày xu hướng** vì "giá đã quá xa" hoặc vì thấy phân kỳ.

6. **Vào lệnh chỉ vì thấy chữ Bull Div, Bear Div** hoặc nghe chuông, không xem giá đang ở vùng nào.

7. **Coi delta lớn là tín hiệu.** Delta lớn mà giá không đi thường là hấp thụ, tức ngược với kỳ vọng.

8. **Coi POC, VA, POC trần là nam châm** trong mọi bối cảnh; tin quy tắc 80% đúng 80%.

9. **Gắn nhãn loại ngày quá sớm**; dùng IB của profile 24 giờ như IB phiên Mỹ.

10. **Đổi gộp giá, khung thời gian liên tục** rồi so các hình với nhau.

11. **Vào lệnh quanh giờ tin**; dùng mức profile thay cho dừng lỗ.

## 11.2 Giới hạn của dữ liệu

**Footprint chỉ thấy lệnh đã khớp.** Nó không thấy lệnh chờ trong sổ lệnh; lệnh chờ lớn có thể được đặt rồi rút trước khi khớp.

**BTC là dữ liệu của một sàn** (Binance, hợp đồng vĩnh cửu). Thị trường giao ngay và các sàn khác có thể cho delta khác. Thanh lý dây chuyền (liquidation cascade) tạo ra delta một chiều cực mạnh: đó là lệnh bị ép đóng, không phải ý định của ai. Điểm kết thúc thường là nến đầu tiên mà lực bán không đẩy giá xuống được nữa.

**NQ, GC đổi hợp đồng** theo quý (NQ) hoặc theo tháng giao dịch chính (GC). Ở khung lớn, chỗ chuyển hợp đồng có vạch tím; chênh giá ở đó không phải gap thật.

**Nến theo thời gian** cắt nhịp đấu giá ở những chỗ tuỳ ý. Một tín hiệu ở khung này có thể không có ở khung khác; nên kiểm tra ở 2 khung.

**Nguồn dữ liệu đôi khi thiếu.** Nếu thấy nến 1 phút có những khoảng hở bất thường, đó là dữ liệu nguồn bị thiếu; tool không tự vẽ bù để tránh tạo ra số liệu giả.
