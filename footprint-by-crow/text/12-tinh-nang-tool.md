# Chương 12 — Hướng dẫn các tính năng

[← Mục lục tra cứu](../README.md)

---

**Trang 41** · ảnh gốc: [p041.png](../images/p041.png)

Chương này để tra khi cần. Web, điện thoại và bản MT5 dùng cùng một cách tính, nên cùng một nến thì cùng một kết quả. Tính năng nào chỉ có ở một nơi sẽ được ghi rõ.

| Tính năng | Web máy tính | Điện thoại | MT5 |
|---|---|---|---|
| Footprint, TPO, VWAP, volume profile | Có | Có | Có |
| Nến CVD, reset / không reset, kéo dãn | Có | Có | Có |
| Bull Div, Bear Div và chuông Divergence | Có | Có | Có |
| SMC | Có | Có | Có |
| Chuông theo ô POC (chữ B, S) | Có | Có | Chưa có |
| Gửi Bull / Bear Div về điện thoại | – | – | Có, qua app MT5 |
| Đổi cột giá sang giá Exness | – | – | Có |

## 12.1 Nến CVD: reset và không reset

**Hình 12.1.** Cùng một đoạn BTC khung H4. Trên: CVD bắt đầu lại từ 0 mỗi tuần, có chỗ đứt. Dưới: CVD cộng dồn liên tục, dễ thấy xu hướng dài.

**Đổi ở đâu:** ô **CVD** trên thanh công cụ (điện thoại: Tuỳ chỉnh > CVD cộng dồn; MT5: nút ▾ cạnh CVD).

**Reset theo phiên** (khung dưới H4), theo tuần (H4, H8), theo tháng (D): dùng để đọc trong ngày. Đây là mặc định.

**Không reset**: dùng khi xem khung lớn hoặc so hai đỉnh nằm ở hai phiên khác nhau. Số tuyệt đối tính từ đầu đoạn nến đang tải, nên chỉ nhìn hình dạng, đừng nhìn con số.

> *Chữ trong hình (xem ảnh trang):* Reset theo tuần: đầu tuần về 0 · Không reset: nối liền qua các tuần

---

**Trang 42** · ảnh gốc: [p042.png](../images/p042.png)

## 12.2 Kéo dãn nến CVD

**Hình 12.2.** Khung lớn có một tuần CVD chạy rất xa làm mọi nến khác dẹp lại. Kéo dãn để nhìn rõ các nến gần đây.

| Muốn | Máy tính và MT5 | Điện thoại |
|---|---|---|
| Nến CVD cao thấp hơn | Kéo hoặc lăn chuột ở cột số bên phải ô CVD | Kéo ở cột số bên phải |
| Ô CVD to nhỏ hơn | Kéo vạch ngang trên cùng của ô CVD | Kéo vạch trên của ô |
| Về như cũ | Nhấp đúp đúng chỗ vừa kéo (MT5: ▾ > Bỏ kéo dãn) | Chạm hai lần đúng chỗ đó |

Mức kéo dãn được nhớ riêng cho từng khung. Chữ ×3.2 cạnh tên CVD cho biết đang kéo dãn mấy lần.

## 12.3 Divergence và SMC

**Hình 12.3.** Bảng mở ra khi bấm ▾ cạnh SMC.

**Divergence**: tick ô **Divergence** là bật. Ý nghĩa và cách dùng ở mục 4.5.

**SMC**: tick ô **SMC** để bật tất cả, bấm ▾ để chọn từng phần. Ý nghĩa từng phần ở mục 8.3. Gợi ý bộ cài cho người mới:

**Bật:** Swing Structure, Internal Structure, Order Block.

**Thêm khi đã quen:** Equal High / Low, Strong / Weak.

**Chỉ bật khi cần:** FVG, Premium / Discount, Swing Points, Previous High / Low. Bật hết thì chart rất rối.

Làm theo hai bước: xem OB ở **1 giờ** trước, ghi lại mức giá, rồi chuyển xuống **15 phút** và bật Divergence. OB của H1 không tự hiện ở chart M15: tool vẽ OB của đúng khung đang mở.

> *Chữ trong hình (xem ảnh trang):* Trước: nến dẹp, khó nhìn · kéo lên xuống ở cột số · Sau khi kéo dãn ×3.2

---

**Trang 43** · ảnh gốc: [p043.png](../images/p043.png)

## 12.4 Chuông

**Hình 12.4.** Bảng mở ra khi bấm ▾ cạnh Chuông.

Bật ô **Chuông**, bấm ▾ để chọn nghe loại nào:

**CVD Divergence** (bật sẵn): kêu khi có Bull Div hoặc Bear Div mới. Phải đang bật ô Divergence.

**Ô POC lệch hẳn một bên** (tự bật nếu cần): kêu khi nến đóng mà ô khung vàng có một bên áp đảo, đủ cả ba điều kiện: Bên lớn hơn, từ **50** hợp đồng.

Gấp bên kia từ **6** lần.

Khối lượng nến gấp nến trước từ **1,5** lần.

Đặt số 0 là bỏ qua điều kiện đó. Mỗi mã, mỗi khung có bộ số riêng. Dòng chữ vàng cho biết với bộ số đang đặt thì bao nhiêu nến đã đạt: đạt quá nhiều là lọc lỏng, không nến nào đạt là lọc quá chặt.

Bấm **Nghe thử** một lần để trình duyệt cho phép phát tiếng.

**Hình 12.5.** NQ 5 phút ngày 18/12, chuông theo ô POC. Để ý chữ **S** lúc 20:40: delta nến −567, bán chủ động áp đảo ở POC, vậy mà giá chỉ nhích xuống thêm 7 điểm rồi lên hơn 200 điểm trong một giờ sau. Bán mạnh mà giá không xuống được là hấp thụ. Chữ B, S chỉ nói bên nào ra tay mạnh, không nói giá sẽ đi đâu.

#### GIỚI HẠN CỦA CHUÔNG TRÊN WEB

Chuông chỉ xét mã và khung đang mở, khi trang đang mở ở Footprint. Tắt màn hình điện thoại hoặc đóng trang thì không kêu. Muốn nhận tin khi không ngồi trước máy, dùng bản MT5 (mục 12.7).

> *Chữ trong hình (xem ảnh trang):* B: bên mua áp đảo ở POC · S: bên bán áp đảo ở POC

---

**Trang 44** · ảnh gốc: [p044.png](../images/p044.png)

## 12.5 Trên điện thoại

**Hình 12.6.** Màn hình chính. **Hình 12.7.** Bảng Tuỳ chỉnh.

**Trên cùng**: chọn NQ, GC, BTC; giá hiện tại; chấm xanh LIVE.

**Hàng dưới**: chọn khung từ 1 phút tới D.

**Bid × Ask**: chuyển giữa nến và ô số.

**Tuỳ chỉnh**: bật tắt VWAP, volume profile, CVD, Divergence, SMC, Chuông.

**Vuốt** để lùi về quá khứ, **chụm hai ngón** để phóng.

**Kéo trục giá** để phóng dọc.

## 12.6 Bản MT5

**Hình 12.8.** Footprint by Crow trong MT5. **1** Mã. **2** Footprint / TPO. **3** Khung. **4** Bật tắt số Bid × Ask. **5** CVD và nút ▾. **6** SMC và nút ▾. Nút **Giá Exness** nằm đầu hàng thứ hai.

> *Chữ trong hình (xem ảnh trang):* 1 · 2 · 3 · 4 · 5 · 6

---

**Trang 45** · ảnh gốc: [p045.png](../images/p045.png)

**Hình 12.9.** ▾ cạnh CVD: reset, bỏ kéo dãn, Divergence, chuông, gửi về điện thoại.

**Hình 12.10.** ▾ cạnh SMC: chọn từng phần như trên web.

#### NÚT GIÁ EXNESS

Giá hợp đồng tương lai CME (NQ, GC) và giá CFD của Exness (USTEC, XAUUSD) lệch nhau một khoảng nhỏ. Nút **Giá Exness** dời cột giá về giá của Exness để bạn đặt lệnh đúng mức. Volume, delta vẫn là của CME (NQ, GC) hoặc Binance (BTC). Mọi mức trong tài liệu này (Base, VAH, POC, SL, TP…) khi đặt lệnh trên Exness cần đọc theo cột giá đã dời.

Đổi màu nền, nến, footprint, VWAP, TPO: bấm **F7** trên chart, thẻ **Inputs**. Muốn về màu gốc bấm **Reset**.

## 12.7 Nhận Bull Div, Bear Div trên điện thoại qua app MT5

Máy tính (hoặc VPS) phải đang mở MT5 và chart đó. Tin chỉ báo mã, khung và Bull hay Bear Div: nhận tin xong hãy mở chart xem giá có đang ở vùng đã đánh dấu không, đừng vào lệnh từ màn hình khoá.

MetaTrader 5 (điện thoại)

**Settings > Messages** Cuối màn hình: MetaQuotes ID: **1A2B3C4D**

Options

Charts Expert Advisors

Enable Push notifications

MetaQuotes ID: 1A2B3C4D

Test OK

**Notifications**

Cài app **MetaTrader 5** trên điện thoại, mở **Settings > Messages** và ghi lại **MetaQuotes ID** (chữ và số). Cho phép app gửi thông báo.

**1**

Trên MT5 máy tính: **Ctrl + O**, thẻ **Notifications**, tick **Enable Push notifications** (bản tiếng Việt: "Bật Push notifications"), gõ ID đó vào ô MetaQuotes ID.

**2**

Bấm **Test**. Điện thoại nhận được tin thử thì bấm OK. **3**

Trên chart Footprint by Crow: bấm ▾ cạnh CVD, bật **CVD Divergence** và **Gửi về điện thoại (app MT5)**. Điện thoại nhận được tin "đã bật" là xong.

**4**

> *Chữ trong hình (xem ảnh trang):* hình vẽ lại · 1 · 1 · hình vẽ lại · ✓ · 2 · 2 · 3
