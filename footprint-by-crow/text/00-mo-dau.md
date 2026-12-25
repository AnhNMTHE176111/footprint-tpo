# Bìa, mục lục, trước khi đọc

[← Mục lục tra cứu](../README.md)

---

**Trang 1** · ảnh gốc: [p001.png](../images/p001.png)

**F O O T P R I N T B Y C R O W**

**ĐỌC DÒNG LỆNH CHO NGƯỜI MỚI**

Footprint · Delta & CVD · VWAP · Volume Profile · TPO · Cấu trúc giá Cẩm nang tiếng Việt cho cộng đồng, từ cơ bản tới các thế vào lệnh, kèm hướng dẫn cài đặt viewfp.com và MT5 từng bước có hình

NQ · Nasdaq 100 GC · Vàng BTC · Bitcoin Web · Điện thoại · MT5

**viewfp.com**  ·  Telegram: t.me/crowconcept Phiên bản 12/2026

---

**Trang 2** · ảnh gốc: [p002.png](../images/p002.png)

**0** Trước khi đọc

Tài liệu này dành cho ai, cách đọc, quy ước màu và giờ

**1** Thị trường là một cuộc đấu giá

Lệnh chờ và lệnh thị trường, cân bằng và mất cân bằng, ba câu hỏi khi nhìn chart

**2** Làm quen Footprint by Crow

Màn hình, ba mã NQ, GC, BTC, thao tác trên máy tính và điện thoại, khung lớn

**3** Footprint

Bid × Ask, delta, mất cân bằng chéo, gộp giá, POC nến, hấp thụ, kiệt sức, người bị kẹt

**4** Delta tích luỹ (CVD): đồng thuận, phân kỳ, hội tụ

Đọc CVD đúng cách và những cái bẫy

**5** VWAP và dải độ lệch chuẩn

Giá trung bình theo khối lượng, ngày cân bằng và ngày xu hướng

**6** Volume Profile

POC, vùng khối lượng dày và mỏng, khác gì TPO

**7** TPO / Market Profile

Dựng profile, các mốc, hình dạng, loại ngày, dịch chuyển vùng giá trị, hấp thụ và kiệt sức trên TPO

**8** Cấu trúc giá, Base và SMC

BOS, CHoCH, vùng Base / Order Block, FVG, và quy tắc chỉ giao dịch theo xu hướng

**9** Ghép lại: quy trình đọc từ trên xuống

Trước phiên, trong phiên, sau phiên

**10** Các thế vào lệnh: điểm vào, dừng lỗ, chốt lời

7 setup có điều kiện, SL, TP, khi nào huỷ, và phản biện

**11** Sai lầm thường gặp và giới hạn của dữ liệu

Những điều cộng đồng hay hiểu sai

**12** Hướng dẫn các tính năng

Nến CVD, Divergence, SMC, chuông, bản MT5, điện thoại, thông báo về máy

**13** Đăng ký Exness và cài đặt từng bước

Mở tài khoản, chuyển đối tác, đăng nhập web, cài MT5 có hình từng bước, xử lý lỗi

**PL** Phụ lục: thuật ngữ Anh – Việt

Tra nhanh khi đọc tài liệu nước ngoài

## Trước khi đọc

**Tài liệu dành cho ai.** Cho thành viên cộng đồng đã biết đọc nến cơ bản và muốn nhìn sâu hơn vào bên trong cây nến: ai đang mua, ai đang bán, ở mức giá nào, và thị trường đang chấp nhận hay từ chối mức giá đó. Không cần biết lập trình hay toán.

**Cách đọc. Chưa có tài khoản hoặc chưa cài được tool thì đọc chương 13 trước.** Sau đó đọc lần lượt chương 1 đến 8 để nắm từng công cụ, chương 9 và 10 ghép chúng lại thành quy trình và thế vào lệnh.

---

**Trang 3** · ảnh gốc: [p003.png](../images/p003.png)

Chương 12 để tra khi cần bật tắt một tính năng. Nên mở viewfp.com song song và tìm lại đúng các ví dụ trong hình. Mỗi chương có hộp **Phản biện**: những chỗ cộng đồng hay nói quá, hoặc số liệu kiểm chứng cho thấy không như lời đồn.

**Nguồn:** by Crowconcept 3.0

| Quy ước trong tài liệu | Ý nghĩa |
|---|---|
| Bid (đỏ) | Khối lượng khớp ở giá bid, tức là người bán chủ động đập lệnh vào lệnh mua đang chờ |
| Ask (xanh dương) | Khối lượng khớp ở giá ask, tức là người mua chủ động quét lệnh bán đang chờ |
| Delta (Δ) | Ask − Bid: dương là mua chủ động nhiều hơn, âm là bán chủ động nhiều hơn |
| Giờ | Mọi giờ trong hình là giờ Việt Nam. "Giờ Mỹ" là 9:30–16:00 New York, tức 21:30–04:00 giờ VN mùa đông (20:30–03:00 mùa hè) |
| Ô, gộp giá | Một hàng giá trên footprint hoặc TPO, có thể gộp nhiều tick thành một ô |
| SL, TP, E | Dừng lỗ (stop loss), chốt lời (take profit), điểm vào lệnh (entry) |

#### CẢNH BÁO RỦI RO

Đây là tài liệu giáo dục, không phải lời khuyên đầu tư. Giao dịch hợp đồng tương lai, vàng, tiền mã hoá có đòn bẩy có thể mất nhiều hơn số vốn ký quỹ. Các setup trong tài liệu là mô tả khái niệm để luyện tập trên dữ liệu quá khứ và tài khoản thử, không phải hệ thống có lãi được đảm bảo. Mọi con số "tỷ lệ thắng" bạn đọc ở bất kỳ đâu, kể cả trong tài liệu này, đều cần tự kiểm chứng.
