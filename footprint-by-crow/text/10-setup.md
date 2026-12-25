# Chương 10 — Các thế vào lệnh: điểm vào, dừng lỗ, chốt lời

[← Mục lục tra cứu](../README.md)

---

**Trang 34** · ảnh gốc: [p034.png](../images/p034.png)

Dưới đây là 7 thế vào lệnh (setup): 6 thế được cộng đồng order flow quốc tế dùng nhiều nhất, và Setup 7 là cách vào lệnh theo Base H1 của Footprint by Crow. Tất cả viết theo cùng một khuôn: bối cảnh, điều kiện, **điểm vào**, **dừng lỗ**, **chốt lời**, khi nào huỷ, và phản biện. Mỗi setup có phiên bản đối xứng (đổi mua thành bán, đỉnh thành đáy).

**Hình 10.1.** Sơ đồ 4 setup đầu. **E**: điểm vào, **SL**: dừng lỗ, **T1, T2**: chốt lời.

## 10.1 Quy tắc chung cho mọi setup

**Rủi ro mỗi lệnh** cố định, ví dụ 0,5–1% tài khoản. Khối lượng vào lệnh tính ngược từ khoảng cách dừng lỗ, không phải ngược lại.

**Dừng lỗ đặt sau cấu trúc**: phía bên kia cực trị vừa tạo hoặc vùng hấp thụ, cộng thêm một khoảng đệm 1– 2 ô gộp giá để tránh bị quét. Gợi ý khoảng đệm ở khung 5 phút: NQ 2–4 điểm, GC 0,5–1 USD, BTC 30–80 USD (tăng lên khi thị trường biến động mạnh).

**Chốt lời theo mốc** (POC, VWAP, VAH/VAL, đỉnh đáy xấu, POC trần), không theo một số R cố định. Chỉ vào lệnh khi mốc chốt lời đầu tiên cách điểm vào ít nhất khoảng 1,5 lần khoảng dừng lỗ.

**Quản lý lệnh**: chốt một nửa ở T1 và dời dừng lỗ về điểm vào; phần còn lại nhắm T2 hoặc dời dừng lỗ theo đáy (đỉnh) của từng khối 30 phút. Trong lúc giữ lệnh, nhịp hồi lành mạnh có khối lượng và biên độ nhỏ hơn nhịp đẩy; nhịp hồi lớn dần kèm lực ngược chiều tăng là cảnh báo.

**Không vào lệnh** quanh giờ tin lớn, trong 15 phút đầu phiên Mỹ nếu chưa có kế hoạch, và hạn chế BTC cuối tuần (thanh khoản mỏng).

### Hiểu đúng và hiểu sai: dừng lỗ và chốt lời

**Đúng:** dừng lỗ đặt ở chỗ mà nếu giá tới đó thì lý do vào lệnh đã sai: cấu trúc bị phá, vùng hấp thụ bị xuyên qua.

> *Chữ trong hình (xem ảnh trang):* 1. Đấu giá thất bại trên VAH · VAH · POC · VAL · E · SL · T1 · T2 · Giá chọc lên trên VAH, footprint thấy hấp thụ / kiệt sức, · nến 5–15 phút đóng lại trong VA thì bán. SL trên đỉnh vừa tạo. · 2. Hấp thụ tại mốc rồi đảo chiều · VAL / đáy cũ · VWAP / POC · VAH · E · SL · T1 · T2 · Bán chủ động rất lớn ở đáy nhưng giá không xuống thêm, · test lại đáy với lực bán cạn → mua khi nến xác nhận. · 3. Kiệt sức + phân kỳ CVD ở dải +2σ · +2σ · +1σ · VWAP · E · SL · T1 · T2 · Đỉnh mới ở +2σ nhưng CVD đỉnh thấp hơn, đỉnh nến mỏng (Bid≈0). · Bán khi gãy đáy gần nhất. Không dùng trong ngày xu hướng. · 4. Chấp nhận ngoài VA, mua khi hồi · VAH cũ · POC cũ · nPOC / HVN · E · SL · T1 · Giá phá VAH bằng chuỗi mất cân bằng mua và đứng được ≥ 2 khối · 30 phút. Mua khi hồi về VAH cũ có lực mua đỡ. SL dưới vùng đó.

---

**Trang 35** · ảnh gốc: [p035.png](../images/p035.png)

**Sai:** dừng lỗ theo số tiền hay số giá cố định (ví dụ lúc nào cũng 10 giá). Khoảng dừng lỗ do cấu trúc quyết định; số tiền rủi ro được điều chỉnh bằng khối lượng vào lệnh.

**Sai:** đặt dừng lỗ ngay tại đỉnh, đáy hay VAH. Đó là chỗ đông lệnh nhất và rất dễ bị quét; luôn cộng khoảng đệm.

**Đúng:** chốt lời ở mốc mà giá có lý do dừng lại: POC, VWAP, biên vùng giá trị đối diện, đỉnh đáy xấu.

**Sai:** lúc nào cũng nhắm tỷ lệ 1:3. Nếu mốc gần nhất chỉ cho 1:1, đó là lệnh không nên vào, không phải lý do đẩy chốt lời ra xa.

**Sai:** dời dừng lỗ ra xa khi giá đi ngược vì "footprint vẫn đẹp". Dừng lỗ chỉ được dời theo hướng có lợi.

## 10.2 Bảy setup trong một bảng

| Setup | Thị trường | Dấu hiệu chính | SL | TP |
|---|---|---|---|---|
| 1. Thất bại ở biên VA | Cân bằng | Ra ngoài VA không được chấp nhận + hấp thụ / kiệt sức | Ngoài cực trị | POC, biên đối diện |
| 2. Hấp thụ tại mốc | Mọi loại, tại mốc | Khối lượng lớn ở cực trị, giá đứng, test lại cạn | Ngoài vùng hấp thụ | VWAP/POC, biên đối diện |
| 3. Kiệt sức + phân kỳ | Cân bằng, ±2σ | Khối lượng mỏng ở đỉnh, Bid≈0, CVD phân kỳ | Ngoài đỉnh | ±1σ, VWAP |
| 4. Chấp nhận, mua hồi | Bứt khỏi cân bằng | Chuỗi mất cân bằng, ≥2 khối ngoài VA, POC dịch | Dưới vùng phá | Mốc kế tiếp, dời SL |
| 5. Quay lại VA | Mở ngoài VA | 2 khối đóng trong VA | Ngoài biên VA | POC |
| 6. Phá vỡ thất bại | Tại đỉnh đáy cũ | Delta mạnh ở cực trị rồi đóng ngược | Ngoài cực trị | VWAP/POC |
| 7. Base H1 + CVD bất thường M15 | Có xu hướng H1 | Hồi về Base thuận hướng H1, Div ở M15, nến đóng qua thân nến trước | Ngoài râu cực trị | ≥ 1,5 lần SL: VWAP, POC |

## 10.3 Chi tiết từng setup

### Setup 1. Đấu giá thất bại ở biên vùng giá trị (look above / below and fail)

**Bối cảnh** Thị trường **cân bằng**: vùng giá trị 2–3 ngày gần nhất chồng lấn, hoặc giá đang ở trong vùng cân bằng nhiều ngày trên TPO Tuần.

**Điều kiện** Giá vượt lên trên VAH (hoặc đỉnh vùng cân bằng) nhưng không thu hút thêm giao dịch: footprint thấy hấp thụ (mua lớn mà giá đứng) hoặc kiệt sức (khối lượng mỏng, Bid ≈ 0 ở đỉnh), CVD không xác nhận, và giá **không** ở lại được 2 khối 30 phút ngoài VA.

**Điểm vào** Bán khi nến 5–15 phút đóng lại dưới VAH. Cách an toàn hơn (có thể lỡ): chờ giá hồi lên test VAH từ dưới và thất bại.

**Dừng lỗ** Trên đỉnh vừa tạo, cộng khoảng đệm.

**Chốt lời** T1: POC của vùng giá trị. T2: VAL. Phần nhỏ còn lại: biên dưới của vùng cân bằng nhiều ngày.

**Huỷ** Giá quay lại trên VAH và đứng được 2 khối 30 phút: đó là chấp nhận. Thoát lệnh, có thể chuyển sang Setup 4.

**Phản biện** Chỉ đúng khi thị trường cân bằng. Trong ngày xu hướng (VA dịch mạnh, phá IB sớm, profile mỏng) đây là bán ngược xu hướng, cách mất tiền phổ biến nhất của người học Market Profile.

---

**Trang 36** · ảnh gốc: [p036.png](../images/p036.png)

### Setup 2. Hấp thụ tại mốc rồi đảo chiều

**Bối cảnh** Giá về một mốc đã đánh dấu: VAL hôm qua, POC tuần, đáy hôm trước, dải −2σ. Tốt nhất khi mốc nằm theo hướng của bối cảnh lớn (ví dụ giá hồi về VAL trong một tuần đang tăng).

**Điều kiện** Ở đáy, bán chủ động rất lớn (thường gấp đôi các hàng khác, POC nến nằm sát đáy) nhưng không có đáy mới đáng kể. Nến sau test lại đáy với lực bán nhỏ hẳn. Delta lật dương hoặc xuất hiện mất cân bằng mua (Hình 3.5 là ví dụ thật).

**Điểm vào** Mua khi nến xác nhận đóng trên đỉnh của nến hấp thụ.

**Dừng lỗ** Dưới đáy vùng hấp thụ, cộng khoảng đệm. Giá xuống dưới nghĩa là người mua chờ đã thua.

**Chốt lời** T1: VWAP hoặc POC. T2: VAH hoặc biên đối diện.

**Huỷ** Một nến đóng dưới vùng hấp thụ với delta âm mạnh: lệnh chờ lớn đã bị ăn hết hoặc rút đi.

**Phản biện** Footprint chỉ thấy lệnh đã khớp. Lệnh chờ lớn có thể rút bất cứ lúc nào, nên không bao giờ vào trước khi có nến xác nhận, và dừng lỗ là bắt buộc.

### Setup 3. Kiệt sức và phân kỳ CVD ở cực trị

**Bối cảnh** Ngày cân bằng, hoặc giá đã đi xa VWAP (chạm ±2σ), tại một mốc như đỉnh hôm trước, VAH tuần. **Không** dùng trong ngày xu hướng.

**Điều kiện** Đỉnh mới được tạo với khối lượng mua mỏng dần, hàng cao nhất Bid ≈ 0; CVD đỉnh thấp hơn đỉnh trước; nến sau không vượt được đỉnh.

**Điểm vào** Bán khi giá gãy đáy gần nhất của khung vào lệnh (1–5 phút), hoặc nến 5 phút đóng dưới đáy nến kiệt sức.

**Dừng lỗ** Trên đỉnh, cộng khoảng đệm.

**Chốt lời** T1: dải +1σ. T2: VWAP. Ví dụ GC ngày 15/12 (Hình 3.6, 4.2): đỉnh khoảng 3.734 lúc 20:15, VWAP khi đó khoảng 3.715; giá về tới VWAP khoảng 25 phút sau.

**Huỷ** Giá tạo đỉnh mới với delta dương mạnh và chuỗi mất cân bằng mua: người mua chưa hết hơi.

**Phản biện** Kiệt sức thường xoay chậm vì không có ai bị kẹt. Đừng kỳ vọng giá sập ngay; nếu vùng giá trị đang dịch mạnh lên, bỏ qua tín hiệu.

### Setup 4. Chấp nhận ngoài vùng giá trị, vào lệnh khi giá hồi

**Bối cảnh** Vùng giá trị đang co hẹp (bên trong), hoặc vùng cân bằng nhiều ngày sắp bị phá; hoặc phiên mở cửa ngoài VA hôm trước.

**Điều kiện** Giá phá VAH (hoặc đỉnh vùng cân bằng) bằng nến có chuỗi mất cân bằng mua, delta và CVD đồng thuận; giá ở ngoài ít nhất 2 khối 30 phút; POC đang hình thành dịch lên theo.

**Điểm vào** Mua khi giá hồi về VAH cũ hoặc về vùng chuỗi mất cân bằng, và footprint cho thấy bán chủ động bị đỡ hoặc cạn (nhịp hồi có delta và khối lượng nhỏ hơn nhịp đẩy).

**Dừng lỗ** Dưới vùng chuỗi mất cân bằng hoặc dưới VAH cũ, cộng khoảng đệm. Giá quay sâu vào VA nghĩa là cú phá đã thất bại.

**Chốt lời** T1: mốc kế tiếp phía trên (POC trần, vùng khối lượng dày của profile tuần, đỉnh xấu, đỉnh tuần). Phần còn lại: dời dừng lỗ theo đáy của từng khối 30 phút.

**Huỷ** Hai khối 30 phút quay lại trong VA cũ: chuyển sang tư duy Setup 1.

**Phản biện** Phá vỡ giả rất phổ biến. Nếu giá rơi lại vào vùng cũ, đừng đuổi theo; chờ giá trị mới hình thành rồi tính tiếp.

---

**Trang 37** · ảnh gốc: [p037.png](../images/p037.png)

### Setup 5. Quay lại vùng giá trị (biến thể quy tắc 80%)

**Bối cảnh** NQ, GC mở phiên Mỹ ngoài vùng giá trị hôm trước (hoặc BTC đầu ngày UTC nằm ngoài VA hôm trước).

**Điều kiện** Giá quay vào trong VA và 2 khối 30 phút liền đóng trong VA; footprint ở biên VA cho thấy lực phía mở cửa bị hấp thụ hoặc cạn.

**Điểm vào** Theo hướng vào VA, khi khối 30 phút thứ hai đóng.

**Dừng lỗ** Ngoài biên VA vừa vào lại, cộng khoảng đệm (hoặc ngoài cực trị phía ngoài nếu không quá xa).

**Chốt lời** T1: POC, mục tiêu thực tế nhất. T2: biên đối diện, chỉ cho phần nhỏ.

**Huỷ** Giá ra lại ngoài VA và đứng được 2 khối.

**Phản biện** Các lần kiểm chứng công khai cho khoảng 45–60%, không phải 80% (mục 7.9). Chỉ đáng làm khi T1 ở POC cách ít nhất 1,5 lần khoảng dừng lỗ.

### Setup 6. Phá vỡ thất bại, người phá bị kẹt

**Bối cảnh** Đỉnh/đáy hôm trước, đỉnh/đáy tuần, biên vùng cân bằng: nơi có nhiều lệnh dừng và lệnh đuổi theo phá vỡ.

**Điều kiện** Nến phá mức với delta mạnh, khối lượng chủ động lớn dồn ở cực trị (người phá đang mua đỉnh), nhưng 1–3 nến sau đóng ngược vào trong mức và CVD gãy theo.

**Điểm vào** Khi nến đóng ngược vào trong mức. Không vào trước.

**Dừng lỗ** Ngoài cực trị thất bại, cộng khoảng đệm; không đặt ngay tại mức bị phá.

**Chốt lời** T1: VWAP hoặc POC. T2: biên đối diện của vùng.

**Huỷ** Giá quay lại phá mức lần hai với khối lượng lớn hơn và được chấp nhận.

**Phản biện** Dễ nhầm với nhịp hồi của một cú phá thật. Nếu vùng giá trị đang dịch theo hướng phá, ưu tiên Setup 4.

---

**Trang 38** · ảnh gốc: [p038.png](../images/p038.png)

### Setup 7. Base H1 + CVD bất thường ở M15 (cách của Footprint by Crow)

**Hình 10.2.** Sơ đồ phía bán. Phía mua đối xứng: Base ở dưới, giá xuống đáy thấp hơn mà CVD cao hơn.

**Bối cảnh** Xu hướng H1 rõ (có BOS gần nhất). Giá hồi về **Base hoặc Order Block của H1** nằm **thuận hướng H1**, tốt nhất là lần chạm lại đầu tiên (mục 8.2).

**Điều kiện** Ở M15, trong vùng Base: giá tạo đỉnh cao hơn nhưng CVD đỉnh thấp hơn (Bear Div). Giá tăng mà CVD cũng tăng là bình thường, đứng ngoài.

**Điểm vào** Bán khi có nến M15 **đóng cửa dưới chân thân của nến tăng đã tạo đỉnh**. Chưa đóng nến thì chưa vào.

**Dừng lỗ** Trên râu cao nhất, cộng khoảng đệm (GC 0,5–1 USD, NQ 2–4 điểm, BTC 30–80 USD).

**Chốt lời** T1: mốc gần nhất cách ít nhất 1,5 lần khoảng dừng lỗ (VWAP, POC, đáy M15 gần nhất). T2: Order Block phía đối diện. Tới T1 thì chốt một nửa và dời dừng lỗ về điểm vào.

**Huỷ** Nến M15 đóng cửa trên Base, hoặc giá vượt đỉnh vừa tạo trước khi có nến xác nhận.

**Hình 10.3.** Ví dụ thật, GC 15 phút ngày 24/12, giá đang ở Base H1 3.673–3.686 của Hình 8.2. **1** 13:15: chạm Base, đỉnh 3.676,6, CVD tăng theo. **2** 16:00: đỉnh cao hơn (3.677,6) nhưng CVD thấp hơn hẳn (khoảng 240 so với 640). **3** Nến 16:30 đóng ở 3.668,1, dưới chân thân nến tăng 16:00 (3.671,0), cũng là lúc chữ Bear Div được xác nhận: **E** 3.668,1, **SL** 3.678,2 (10,1 USD). Giá chạm **T1** 3.653,0 lúc 19:15, sát VWAP phiên khi đó (khoảng 3.655), rồi xuống thấp nhất 3.640,2 lúc 00:45.

> *Chữ trong hình (xem ảnh trang):* Setup 7. Base H1 + CVD bất thường ở M15 (phía bán) · BASE / OB của H1 · (vùng cung) · giá: đỉnh cao hơn · chân thân nến tăng tạo đỉnh · E: nến M15 đóng dưới chân thân đó · SL: trên râu cao nhất + khoảng đệm · T1: ≥ 1,5 lần khoảng SL, VWAP hoặc POC · 1 · 2 · 3 · CVD · CVD: đỉnh thấp hơn · 1 Chạm Base, CVD tăng theo giá: bình thường, đứng ngoài. · 2 Đỉnh cao hơn mà CVD thấp hơn: bất thường, bắt đầu canh. · 3 Nến M15 đóng qua chân thân nến tăng trước: vào lệnh. · 1 · 2 · 3 · SL 3.678,2 · E 3.668,1 · T1 3.653,0 = 1,5 lần SL

---

**Trang 39** · ảnh gốc: [p039.png](../images/p039.png)

Cùng luật vào lệnh trên (nến M15 đóng qua chân thân nến trước, SL ngoài râu, TP cố định 1,5 lần SL), đo trên BTC 15 phút trong 1 năm. Để hoà vốn ở tỷ lệ 1 : 1,5 cần thắng **40%**.

| Điều kiện | Số lệnh | Thắng |
|---|---|---|
| Mọi Bull / Bear Div, vào ở bất cứ đâu | 258 | 40%: hoà vốn, chưa trừ phí |
| Div nằm trong Order Block H1 | 81 | 44% |
| Div trong Order Block H1 và thuận xu hướng H1 | 38 | 55% (21/38) |
| Cùng vùng, cùng hướng, nhưng không có Div | 302 | 36% |

#### PHẢN BIỆN SETUP 7

Điều đáng tin nhất trong bảng là **thứ tự**: bắt Div ở khắp nơi thì chỉ hoà vốn, thêm vùng H1 và thêm xu hướng thì khá dần. Đúng tinh thần "chỉ giao dịch theo xu hướng".

Con số 55% chỉ dựa trên **38 lệnh**. Với số mẫu này, tỷ lệ thật có thể ở bất cứ đâu từ khoảng 40% tới 70%. Đừng xem nó là lời hứa.

Cùng luật đó trên BTC 5 phút chỉ còn 40% (38/94). Lợi thế, nếu có, nằm ở M15 trở lên. Với GC và NQ, dữ liệu mới có khoảng một tháng, chưa đủ để kết luận.

Số đo dùng Order Block do máy vẽ. Base kẻ bằng tay có thể tốt hơn hoặc kém hơn: chỉ nhật ký của chính bạn trả lời được.
