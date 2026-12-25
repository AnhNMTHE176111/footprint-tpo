# Chương 3 — Footprint: nhìn vào bên trong cây nến

[← Mục lục tra cứu](../README.md)

---

**Trang 10** · ảnh gốc: [p010.png](../images/p010.png)

Nến thường chỉ cho 4 con số: mở, cao, thấp, đóng. Footprint (còn gọi là cluster chart, numbers bars) tách cây nến ra theo từng mức giá và ghi ở mỗi mức bao nhiêu khối lượng đã khớp do người bán chủ động (Bid) và bao nhiêu do người mua chủ động (Ask). Nó trả lời câu hỏi số 2: **ai đang tấn công, ở mức giá nào**.

## 3.1 Giải phẫu một nến footprint

**Hình 3.1.** Hai nến GC 5 phút, 15/12 lúc 20:25 và 20:30, mỗi ô 1 USD.

1. **Nến mảnh** bên trái: thân và râu như nến thường, xanh là tăng, đỏ là giảm. Viền khung ô số cũng mang màu này.

2. **Cột Bid** (nửa trái): khối lượng bán chủ động ở mỗi mức giá. Nền đỏ càng đậm, số càng lớn.

3. **Cột Ask** (nửa phải): khối lượng mua chủ động. Nền xanh càng đậm, số càng lớn.

4. **Số xanh in đậm**: mất cân bằng mua. Ở đây 18 hợp đồng mua chủ động so với chỉ 4 hợp đồng bán chủ động ở ô ngay dưới (gấp hơn 4 lần).

5. **Số đỏ in đậm**: mất cân bằng bán. 33 hợp đồng bán chủ động so với 8 hợp đồng mua ở ô ngay trên.

6. **Khung vàng**: POC của nến, mức giá có tổng khối lượng lớn nhất trong nến (193 + 119).

7. **Δ và V** dưới nến: delta của cả nến (Ask − Bid = −220, bán chủ động áp đảo) và tổng khối lượng 1.554 hợp đồng.

Đọc nến 20:30: một cây nến giảm dài, khối lượng gấp 4 lần nến trước, phần lớn khối lượng và POC nằm ở nửa dưới, delta âm mạnh. Người bán chủ động đã đẩy giá xuống và được thị trường "chấp nhận" ở vùng thấp hơn (giao dịch nhiều ở đó). Đây là nến chủ động (initiative) của phe bán.

## 3.2 Delta: hiểu đúng và hiểu sai

**Delta** = khối lượng mua chủ động − khối lượng bán chủ động. Có delta của từng mức giá, của cả nến (số Δ dưới nến, thanh Delta phía dưới chart) và delta cộng dồn (CVD, chương 4).

**Đúng:** delta cho biết bên nào sốt ruột hơn trong khoảng thời gian đó.

**Sai:** delta dương nghĩa là giá sẽ lên. Người bán bị động bằng lệnh chờ có thể hấp thụ toàn bộ lực mua. Delta dương lớn mà giá không lên thường là tín hiệu ngược: người mua đang bị nuốt.

**Đúng:** delta có ý nghĩa nhất khi so với chuyển động giá. Delta và giá cùng chiều là bình thường. Delta lớn, giá đứng là hấp thụ. Delta nhỏ, giá vẫn trôi là thiếu người phía bên kia (thị trường "mỏng").

**Sai:** một con số delta đơn lẻ là tín hiệu vào lệnh. Cộng đồng gần như đồng thuận rằng một con số đơn lẻ là nhiễu. Cần ghép với mức giá, cấu trúc và nến sau.

Một lệnh mua chủ động lớn cũng có thể là người đang bán khống mua lại để **đóng lệnh** (short covering), không phải người mua mới. Delta đo hành động, không đo ý định.

> *Chữ trong hình (xem ảnh trang):* 1 · 2 · 3 · 4 · 5 · 6 · 7

---

**Trang 11** · ảnh gốc: [p011.png](../images/p011.png)

## 3.3 Mất cân bằng chéo và chuỗi mất cân bằng

6 **35**

10 **44**

12 **38**

8 25

20 14

**Hình 3.2.** Cách so mất cân bằng (imbalance). Người mua chủ động ăn giá ask ở P cùng lúc với người bán chủ động đập giá bid ở P − 1 ô, nên phải so **theo đường chéo**, không so ngang trên cùng một hàng.

Trên Footprint by Crow, một ô được tô đậm khi:

**Mua (số xanh đậm):** Ask ở giá P ≥ 3 lần Bid ở giá P − 1 ô, và Ask ≥ 5.

**Bán (số đỏ đậm):** Bid ở giá P ≥ 3 lần Ask ở giá P + 1 ô, và Bid ≥ 5.

Ngưỡng 300% là mức phổ biến trong cộng đồng (có nơi dùng 250% hoặc 400%). Ngưỡng tối thiểu để tránh những ô kiểu "6 so với 2" vẫn đạt 300% nhưng chẳng nói lên gì.

**Chuỗi mất cân bằng** (stacked imbalance) là từ 3 ô liền nhau trở lên cùng phía. Cách hiểu phổ biến: bên chủ động phải "quét" qua nhiều tầng giá liên tiếp vì không khớp hết khối lượng ở một mức, và họ thường bảo vệ vùng đó khi giá quay lại. Vì vậy chuỗi mất cân bằng mua hay thành **hỗ trợ**, chuỗi bán hay thành **kháng cự**.

### Hiểu đúng và hiểu sai: mất cân bằng

**Đúng:** một ô mất cân bằng cho thấy ở tầng giá đó, một bên tấn công áp đảo bên kia từ 3 lần trở lên.

**Sai:** thấy số xanh đậm là vào lệnh mua. Gần như nến nào cũng có vài ô đậm của cả hai màu; một ô đơn lẻ không nói gì về hướng giá tiếp theo.

**Đúng:** chuỗi mất cân bằng nằm gần mốc đã đánh dấu và cùng chiều khung lớn là vùng bên chủ động có thể bảo vệ. Lần giá quay lại test đầu tiên là lần đáng tin nhất; test nhiều lần thì vùng yếu dần.

**Sai:** chuỗi mất cân bằng là hỗ trợ (kháng cự) vĩnh viễn. Khi giá đóng xuyên qua chuỗi mua với delta âm, những người mua trong chuỗi đó bị kẹt và vùng đó dễ đổi vai thành kháng cự.

**Sai:** chuỗi mất cân bằng ở cuối một nhịp chạy dài luôn báo tiếp diễn. Đó có thể là đợt mua đuổi cuối cùng (climax). Nếu nến sau không đi tiếp, người vừa mua đuổi sắp bị kẹt.

#### PHẢN BIỆN: MẤT CÂN BẰNG ĐÁNG TIN ĐẾN ĐÂU

Nến tin tức (CPI, việc làm, FOMC) in ra chuỗi mất cân bằng cả hai chiều chỉ trong vài giây. Bỏ qua chúng.

Không có nghiên cứu công khai đáng tin nào cho "tỷ lệ thắng" của chuỗi mất cân bằng. Nhiều trader lâu năm nói thẳng họ chưa bao giờ vào lệnh chỉ vì thấy imbalance.

> *Chữ trong hình (xem ảnh trang):* Giá · Bid · Ask · 100.75 · 100.50 · 100.25 · 100.00 · 99.75 · So CHÉO: Ask ở giá P với Bid ở giá thấp hơn 1 ô (P − 1) · 100.75: 35 so với 10 → 3,5 lần ✔ · 100.50: 44 so với 12 → 3,7 lần ✔ · 100.25: 38 so với 8 → 4,8 lần ✔ · 100.00: 25 so với 20 → 1,3 lần ✘ · 3 mức liền nhau ≥ 300% = chuỗi mất cân bằng mua · (stacked imbalance): vùng 100.25–100.75 hay thành hỗ trợ. · Mất cân bằng bán: Bid ở giá P ≥ 3 × Ask ở giá P + 1 ô. · Sai lầm hay gặp: so ngang 20 × 14 trên cùng một hàng.

---

**Trang 12** · ảnh gốc: [p012.png](../images/p012.png)

## 3.4 Gộp giá thay đổi những gì bạn thấy

**Hình 3.3a.** BTC 5 phút, 19/12 lúc 04:50, mỗi ô 10 USD. Cây nến tăng mạnh để lại chuỗi 11 ô mất cân bằng mua (khung vàng).

**Hình 3.3b.** Cùng thời điểm, cùng khung giá, nhưng mỗi ô 50 USD. Chuỗi mất cân bằng gần như biến mất vì các ô bị gộp lại; POC của nến cũng đổi chỗ.

Gộp giá (số tick mỗi ô) không đổi dữ liệu gốc, nhưng đổi toàn bộ những gì bạn nhìn thấy: số ô mất cân bằng, POC nến, chỗ "đấu giá dang dở". Hai footprint chỉ so được với nhau khi cùng khung thời gian và cùng gộp giá. Hãy chọn một bộ cài đặt cố định cho mỗi mã và luyện mắt trên bộ đó. Gợi ý khởi đầu (tự điều chỉnh theo biến động):

| Mã | Khung 1–2 phút | Khung 5 phút | Khung 15–30 phút |
|---|---|---|---|
| NQ (tick 0,25) | 4–8 tick (1–2 điểm) | 8–20 tick (2–5 điểm) | 20–40 tick (5–10 điểm) |
| GC (tick 0,1) | 1–2 tick (0,1–0,2 USD) | 2–5 tick (0,2–0,5 USD) | 5–10 tick (0,5–1 USD) |
| BTC (tick 1 USD trên tool) | 5–10 USD | 10–25 USD | 25–50 USD |

#### TRÊN TOOL

"Tự chọn" chọn gộp giá theo độ cao màn hình, nên phóng to thu nhỏ sẽ làm số đổi theo. Khi phân tích nghiêm túc, chọn một mức cố định trong ô Gộp giá.

### Hiểu đúng và hiểu sai: gộp giá

**Sai:** gộp giá càng nhỏ càng chính xác. Ô quá nhỏ thì mỗi ô có ít hợp đồng, số 0 và mất cân bằng xuất hiện khắp nơi; ô quá to thì giấu mất cực trị và chuỗi mất cân bằng.

**Đúng:** chọn mức gộp để một nến bình thường có khoảng 10–20 hàng, rồi giữ cố định cho mã và khung đó. Mắt bạn chỉ quen được với một "thước đo" không đổi.

## 3.5 POC nến, đấu giá hoàn tất và dang dở

**POC nến** (khung vàng) cho biết trong nến đó thị trường chấp nhận giao dịch nhiều nhất ở đâu.

Nến tăng mà POC nằm gần đỉnh: giá cao được chấp nhận, tốt cho phe mua.

> *Chữ trong hình (xem ảnh trang):* 11 ô mua đậm liên tiếp

---

**Trang 13** · ảnh gốc: [p013.png](../images/p013.png)

Nến tăng mà POC nằm ở đáy: phần tăng phía trên chạy trên khối lượng mỏng, dễ bị lấp lại.

Nến giảm mà POC nằm sát đỉnh, kèm nhiều mua chủ động ở trên: dấu hiệu người mua bị kẹt.

**Đấu giá hoàn tất** (finished auction): ở hàng cao nhất của nến, cột Bid = 0 (không ai bán chủ động ở đỉnh, người mua đã hết hơi); ở hàng thấp nhất, cột Ask = 0. **Đấu giá dang dở** (unfinished auction): ở cực trị, cả hai cột đều khác 0, tức thị trường vẫn giao dịch hai chiều ở giá đó khi nến đóng. Cộng đồng coi mức dang dở là mức **dễ được quay lại**, nên dùng làm mục tiêu chốt lời hoặc cảnh báo, không dùng làm điểm vào lệnh.

### Hiểu đúng và hiểu sai: POC nến và đấu giá

**Đúng:** vị trí POC trong nến cho biết phần nào của cây nến được thị trường chấp nhận, phần nào chỉ là giá chạy qua.

**Sai:** POC của một nến 5 phút là hỗ trợ (kháng cự) mạnh. Nó chỉ là nơi giao dịch nhiều nhất trong 5 phút; chỉ đáng chú ý khi trùng mốc lớn hoặc khi nến đó có khối lượng bất thường.

**Đúng:** đỉnh có Bid = 0 cho biết trong nến đó không còn ai bán chủ động ở đỉnh: phiên đấu giá ở mức đó đã xong.

**Sai:** "đấu giá hoàn tất ở đỉnh" nghĩa là đỉnh đã được xác nhận, bán ngay. Đó chỉ là trạng thái lúc nến đóng; nến sau vẫn có thể vượt lên. Ngược lại, "dang dở" cũng không bảo đảm giá sẽ quay lại.

#### PHẢN BIỆN

Tín hiệu này phụ thuộc rất nhiều vào gộp giá (ô to thì gần như cực trị nào cũng "dang dở") và vào chỗ cắt nến theo thời gian (nến 5 phút có thể đóng giữa chừng một nhịp đấu giá). Không nguồn nào công bố tỷ lệ quay lại đáng tin. Hãy coi đây là gợi ý mục tiêu, không phải "nam châm".

## 3.6 Hấp thụ (absorption)

**HẤP THỤ (absorption) ở đỉnh KIỆT SỨC (exhaustion) ở đỉnh**

**Hình 3.4.** Hai kiểu đỉnh trông giống nhau trên nến thường nhưng khác hẳn trên footprint. Trái: hấp thụ. Phải: kiệt sức.

**Hấp thụ** là khi bên chủ động tấn công rất mạnh ở một cực trị nhưng giá **không đi tiếp** được, vì phía bên kia có lệnh chờ lớn (đôi khi là lệnh tảng băng, iceberg, liên tục nạp lại) "nuốt" hết. Dấu hiệu trên footprint:

Khối lượng ở cực trị lớn bất thường so với các hàng khác trong nến (thường từ gấp đôi trở lên).

Delta mạnh theo hướng tấn công nhưng giá không tạo cực trị mới, hoặc nến có râu từ chối.

Nến kế tiếp test lại cực trị với lực tấn công nhỏ hơn hẳn, rồi giá quay đầu.

> *Chữ trong hình (xem ảnh trang):* 38 · 182 · 35 · 166 · 41 · 120 · 30 · 64 · 22 · 40 · 18 · 25 · 10 · 14 · 60 · 12 · 72 · 20 · 85 · 26 · 90 · 30 · 70 · 22 · 40 · 18 · 25 · 10 · Δ +345 · Δ −314 · • Mua chủ động rất lớn ngay ở đỉnh (182, 166) · • Giá KHÔNG lên thêm: có người bán chờ "nuốt" hết · • Nến sau đảo chiều, người mua đỉnh bị kẹt · 0 · 3 · 2 · 6 · 5 · 11 · 14 · 22 · 26 · 38 · 35 · 47 · 40 · 52 · 18 · 6 · 30 · 12 · 36 · 15 · 41 · 20 · 30 · 18 · 22 · 10 · 15 · 9 · Δ +42 · Δ −86 · • Khối lượng mỏng dần khi lên đỉnh: 3, 6, 11 · • Đỉnh có Bid = 0: đấu giá hoàn tất, hết người mua · • Không cần người bán mạnh, giá tự rơi vì thiếu lực đẩy

---

**Trang 14** · ảnh gốc: [p014.png](../images/p014.png)

**Hình 3.5.** Hấp thụ ở đáy, GC 5 phút ngày 17/12, mỗi ô 0,5 USD. **A** (10:35): hàng thấp nhất có 33 hợp đồng bán chủ động, 0 mua, và đây cũng là POC của nến; delta nến −38. Người bán dồn lực ở đáy nhưng giá không xuống thêm được: có người mua chờ đã nhận hết. **B** (10:40): giá quay lại đúng đáy đó nhưng chỉ còn 0–6 hợp đồng bán mỗi hàng. Bán chủ động đã cạn. Trong nửa giờ sau đó giá đi lên khoảng 10 USD.

### Hiểu đúng và hiểu sai: hấp thụ

**Đúng:** hấp thụ là lực chủ động lớn mà giá không đi. Nó chỉ được xác nhận khi nến sau test lại cực trị với lực yếu hẳn và giá quay đầu.

**Sai:** thấy khối lượng lớn ở đáy là có người gom, mua ngay. Nếu nến sau thủng đáy đó với delta âm, lệnh chờ đã bị ăn hết: đó là phá vỡ, và giá thường chạy nhanh vì những người mua chờ ở đó giờ bị kẹt.

**Đúng:** vào lệnh sau hấp thụ cho rủi ro nhỏ và rõ: dừng lỗ ngay ngoài vùng hấp thụ, vì giá qua đó nghĩa là bên nhận lệnh đã thua.

**Sai:** hấp thụ cho thấy "cá mập" đứng sau. Footprint chỉ thấy lệnh đã khớp, không thấy ai đặt lệnh chờ và họ còn ở đó bao lâu. Lệnh chờ lớn có thể rút bất cứ lúc nào.

## 3.7 Kiệt sức (exhaustion)

**Kiệt sức** ngược với hấp thụ: không có bức tường nào chặn, chỉ là **hết người muốn đẩy tiếp**. Khối lượng mỏng dần khi giá tiến về cực trị, cực trị mới được tạo bằng những con số rất nhỏ, có khi bằng 0 ở phía đối diện (đấu giá hoàn tất). Giá thường xoay chậm hơn sau kiệt sức, vì không có ai bị kẹt để tạo lực đẩy ngược.

> *Chữ trong hình (xem ảnh trang):* A: 33 bán × 0 mua · B: test lại, bán cạn

---

**Trang 15** · ảnh gốc: [p015.png](../images/p015.png)

**Hình 3.6.** Kiệt sức ở đỉnh, GC 5 phút ngày 15/12 lúc 20:15, mỗi ô 0,2 USD. Đi lên đỉnh, khối lượng mua chủ động mỏng dần (31, 10, 17, 21, 6, 3) và hàng cao nhất chỉ có 0 bán × 3 mua: đấu giá hoàn tất. Nến 20:20 không vượt được đỉnh, sau đó giá giảm khoảng 18 USD trong 25 phút. Chương 4 cho thấy cùng đỉnh này CVD còn phân kỳ.

### Hiểu đúng và hiểu sai: kiệt sức

**Đúng:** kiệt sức là khối lượng chủ động mỏng dần khi giá tiến tới cực trị, hàng cực trị có phía đối diện gần bằng 0.

**Sai:** kiệt sức thì giá sẽ đảo chiều mạnh ngay. Không ai bị kẹt nên giá thường chỉ dừng lại, đi ngang rồi mới xoay; đừng đặt mục tiêu quá xa.

**Đúng:** kiệt sức đáng tin nhất khi xảy ra tại mốc đã đánh dấu và có thêm phân kỳ CVD, như đỉnh GC ngày 15/12 ở chương 4.

**Sai:** khối lượng thấp ở đỉnh luôn là kiệt sức. Vào giờ thanh khoản thấp (giờ Á với NQ, GC; giờ trưa New York; cuối tuần với BTC) nến nào cũng mỏng. Phải so với các nến xung quanh cùng giờ.

| Tiêu chí | Hấp thụ | Kiệt sức |
|---|---|---|
| Khối lượng ở cực trị | Lớn bất thường | Nhỏ dần, có thể bằng 0 |
| Delta, CVD | Vẫn mạnh theo hướng tấn công, nhưng giá đứng | Yếu dần về 0, đi ngang cùng giá |
| Nguyên nhân | Có người chờ sẵn nhận hết lệnh | Không còn ai muốn đẩy tiếp |
| Sau đó | Thường đảo nhanh, vì bên tấn công bị kẹt phải cắt lỗ | Thường xoay chậm, dễ thành vùng đi ngang |
| Trên TPO (chương 7) | Nhiều TPO và volume dày ở rìa profile nhưng không mở rộng được biên độ | Đỉnh/đáy "xấu", khối mở rộng sau ngắn dần, vùng giá trị dịch chậm lại |

#### PHẢN BIỆN: HẤP THỤ LÀ ĐẢO CHIỀU HAY TIẾP DIỄN?

Có giáo trình coi hấp thụ ở hỗ trợ là tín hiệu **tiếp diễn** (người mua lớn đang gom), nơi khác coi là **đảo chiều**. Cả hai đều đúng tuỳ bối cảnh: hấp thụ người bán ở đáy của một xu hướng tăng (giá hồi về vùng giá trị) là tiếp diễn; hấp thụ người mua ở đỉnh sau một nhịp tăng dài, ngay tại VAH tuần, là đảo chiều. Hấp thụ chỉ "đúng" khi giá thực sự không đi tiếp: luôn chờ nến sau xác nhận. Hấp thụ cũng có thể bị phá: lệnh chờ lớn rút đi (hoặc bị ăn hết) và giá chạy mạnh theo hướng tấn công.

> *Chữ trong hình (xem ảnh trang):* Đỉnh: 0 × 3, 2 × 6 · Nến sau đỉnh thấp hơn

---

**Trang 16** · ảnh gốc: [p016.png](../images/p016.png)

## 3.8 Người bị kẹt và phá vỡ thất bại

**Người bị kẹt** (trapped traders): khối lượng chủ động lớn dồn ở gần đỉnh nến (người mua bị kẹt) hoặc gần đáy (người bán bị kẹt), rồi nến sau đóng ngược hướng họ. Lệnh cắt lỗ của họ trở thành nhiên liệu cho cú đảo chiều. Kiểu phổ biến nhất là **phá vỡ thất bại**: giá phá đỉnh hôm trước hoặc biên vùng giá trị với delta mạnh, delta yếu ngay sau mức, rồi trong 1–3 nến giá đóng ngược vào trong. Chỉ xác nhận được khi nến kế tiếp đóng; setup chi tiết ở chương 10.

### Hiểu đúng và hiểu sai: người bị kẹt

**Đúng:** người bị kẹt là bên chủ động lớn ở cực trị mà giá đi ngược họ ngay sau đó. Khi họ cắt lỗ, giá bị đẩy nhanh hơn theo hướng ngược lại.

**Sai:** khối lượng lớn ở đỉnh nến nào cũng là người mua bị kẹt. Họ chỉ kẹt khi giá đóng ngược lại và không lấy lại được vùng đó; giá quay lên nhanh thì họ đang lãi.

**Đúng:** vùng người bị kẹt vào lệnh hay thành kháng cự (hỗ trợ) khi giá quay lại, vì nhiều người trong số đó muốn thoát hoà vốn.

**Sai:** vào lệnh ngay khi thấy cú phá có delta yếu. Phải chờ nến đóng ngược vào trong mức bị phá; trước đó, nó vẫn có thể là một cú phá thật đang nghỉ.

#### BÀI TẬP CHƯƠNG 3

Mở GC hoặc NQ khung 5 phút, gộp giá cố định. Tìm 5 đỉnh hoặc đáy rõ trong tuần qua và ghi lại cho mỗi cái: hàng cực trị có Bid hay Ask bằng 0 không, khối lượng ở cực trị lớn hay nhỏ so với nến, delta nến, nến sau làm gì. Bạn sẽ tự thấy đâu là hấp thụ, đâu là kiệt sức.
