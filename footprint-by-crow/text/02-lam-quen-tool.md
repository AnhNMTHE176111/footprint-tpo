# Chương 2 — Làm quen Footprint by Crow

[← Mục lục tra cứu](../README.md)

---

**Trang 6** · ảnh gốc: [p006.png](../images/p006.png)

## 2.1 Màn hình chính

**Hình 2.1.** NQ khung 5 phút, phiên 16/12/2026 trên máy tính (dữ liệu thật). Số trong vòng tròn vàng là chú thích, ghi trong bảng dưới.

| # | Thành phần | Dùng để làm gì |
|---|---|---|
| 1 | Chọn mã | NQ (Nasdaq 100), GC (vàng), BTC (Bitcoin) |
| 2 | Footprint / TPO | Đổi giữa chart nến footprint và chart TPO (market profile) |
| 3 | Khung | 1, 2, 3, 5, 10, 15, 30 phút, 1 giờ, H4, H8, D (ngày) |
| 4 | Gộp giá | Số tick gộp thành một ô. "Tự chọn" để tool chọn theo độ rộng màn hình (mục 3.4) |
| 5 | VWAP, VP | Bật tắt đường VWAP kèm dải ±1σ, ±2σ và volume profile của vùng đang nhìn |
| 6 | CVD | Chọn CVD bắt đầu lại từ 0 mỗi phiên, hay cộng dồn liên tục (mục 12.1) |
| 7 | Divergence | Tự tìm chỗ giá và CVD đi ngược nhau (mục 4.5) |
| 8 | SMC ▾ | Tự vẽ cấu trúc giá: BOS, CHoCH, Order Block… Bấm ▾ để chọn từng phần (chương 8) |
| 9 | Chuông ▾ | Kêu khi có Divergence hoặc khi ô POC của nến lệch hẳn một bên (mục 12.4) |
| 10 | Trạng thái | ● LIVE là đang nhận dữ liệu trực tiếp; kèm hợp đồng đang xem và giờ của lệnh khớp cuối |
| 11 | Bản MT5 | Tải file cho MetaTrader 5 và xác nhận máy (chương 13) |
| 12 | Dòng thông tin | OHLC, khối lượng V, delta Δ, CVD, VWAP của nến đang trỏ chuột (hoặc nến cuối) |
| 13 | VWAP (vàng, nét liền) | Giá trung bình theo khối lượng của phiên; khung H4/H8 là VWAP tuần, khung D là VWAP tháng |

> *Chữ trong hình (xem ảnh trang):* 1 · 2 · 3 · 4 · 5 · 6 · 7 · 8 · 9 · 10 · 11 · 12 · 13 · 14 · 15 · 16 · 17 · 18 · 19

---

**Trang 7** · ảnh gốc: [p007.png](../images/p007.png)

| 14 | Dải độ lệch chuẩn | Nét gạch: ±1σ; nét chấm: ±2σ (chương 5) |
|---|---|---|
| 15 | Volume profile vùng nhìn thấy | Khối lượng theo giá của các nến đang hiện trên màn hình; xanh là phần mua chủ động, đỏ là phần bán chủ động, vạch vàng là POC |
| 16 | Thanh Delta | Delta từng nến: lên trên màu xanh là mua chủ động thắng, xuống dưới màu đỏ là bán chủ động thắng |
| 17 | Nến CVD | Delta cộng dồn, vẽ thành nến: xanh là trong nến đó mua chủ động nhiều hơn, đỏ là bán nhiều hơn (chương 4) |
| 18 | Bull Div, Bear Div | Dấu của tính năng Divergence: nối hai đáy (hai đỉnh) trên giá và trên CVD |
| 19 | Trục giá | Nhãn xanh là giá hiện tại; nếu giá nằm ngoài màn hình, nhãn nằm ở mép kèm mũi tên |

Các hình TPO ở chương 7 chụp trước khi thanh công cụ có thêm nút, nên hàng nút trên cùng hơi khác; cách đọc chart không đổi.

## 2.2 Ba mã và nguồn dữ liệu

| Mã | Dữ liệu | Khối lượng tính bằng | Một "ngày" (phiên) trên tool |
|---|---|---|---|
| NQ | Hợp đồng tương lai Nasdaq 100 (E-mini) của CME, hợp đồng chính hiện tại | Hợp đồng | Phiên CME: 18:00 New York hôm trước đến 17:00 hôm sau, tức khoảng 06:00 sáng VN (mùa đông) |
| GC | Hợp đồng tương lai vàng COMEX (CME) | Hợp đồng | Như NQ |
| BTC | Hợp đồng BTCUSDT vĩnh cửu của Binance Futures | BTC, có số lẻ (0,001) | Ngày UTC: 07:00 sáng VN đến 07:00 hôm sau, chạy cả thứ Bảy, Chủ nhật |

Với NQ và GC, mỗi lệnh khớp được ghi kèm phía chủ động từ dữ liệu của sàn, và CME là một sổ lệnh tập trung: footprint phản ánh toàn bộ khối lượng của hợp đồng đó. Với BTC, dữ liệu là của **một sàn** (Binance, sàn có khối lượng hợp đồng BTC lớn nhất), nên chỉ là một phần của thị trường. Hai sàn khác nhau có thể cho delta khác nhau trong cùng một nến. Điều này không làm footprint BTC vô dụng, nhưng đừng coi từng con số là "toàn thị trường".

---

**Trang 8** · ảnh gốc: [p008.png](../images/p008.png)

## 2.3 Thao tác

**Hình 2.2.** Trên điện thoại, chế độ đọc số Bid × Ask. Thanh dưới chọn khung, Footprint, TPO, Tuỳ chỉnh.

**Thao tác Máy tính / điện thoại**

Phóng to ngang (nến to ra để thấy số)

Lăn chuột trên chart / chụm hai ngón

Phóng to dọc Lăn chuột trên trục giá hoặc giữ Ctrl / kéo trục giá

Kéo chart Giữ chuột kéo / vuốt

Về nến mới nhất Nhấp đúp, phím Home hoặc End / nút mũi tên

Đọc số Bid × Ask Phóng to tới khi số hiện ra / nút **Bid × Ask** (bấm lần nữa là **Nến**)

TPO: cao thấp và độ rộng ô Lăn chuột: phóng dọc; Shift + lăn: độ rộng ô chữ

Xem chi tiết một mức giá TPO Rê chuột: dòng trên cùng hiện số TPO, V, bid, ask, Δ của mức đó và chữ thuộc khung giờ nào

Số chỉ hiện khi mỗi nến đủ rộng và mỗi ô giá đủ cao. Nếu chỉ thấy nến thường, hãy phóng to hoặc tăng gộp giá. Trên điện thoại, nhấn "Thêm vào màn hình chính" để mở như một ứng dụng (mục 13.4).

## 2.4 Khung lớn và lịch sử dài

**Hình 2.3.** BTC khung H4. Ở H4 và H8, VWAP và CVD tính theo tuần; ở khung D tính theo tháng. BTC có lịch sử khoảng một năm, NQ và GC có vài tuần gần nhất. Trên NQ, GC, vạch tím đứt đoạn kèm tên hợp đồng mới là chỗ chuyển hợp đồng (roll): giá hai bên vạch thuộc hai hợp đồng khác nhau, nên khoảng chênh ở đó không phải là "gap" thật.

---

**Trang 9** · ảnh gốc: [p009.png](../images/p009.png)

#### MẸO TRÊN TOOL

Bắt đầu mỗi phiên ở khung lớn (D, H4) để biết xu hướng và các mức quan trọng, xuống 15–30 phút để xem cấu trúc, và chỉ phóng vào footprint 1–5 phút khi giá đã tới mức bạn đánh dấu.
