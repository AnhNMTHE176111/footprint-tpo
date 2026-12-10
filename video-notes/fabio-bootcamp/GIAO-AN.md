# Giáo án: Bootcamp Fabio Valentini — đọc thị trường bằng Volume Profile + Order Flow

> **Nguồn:** 8 video ngắn (tổng ~69 phút) trên YouTube. Người làm video là **một học viên** kể lại những gì Fabio
> Valentini dạy trong bootcamp, nên đây là **bản tóm tắt qua tay người thứ hai**. Chỗ nào học viên tự đoán, hoặc video
> không nói rõ, giáo án ghi rõ. Thị trường trong video là **NQ (Nasdaq futures)**, nến 1 phút và 5 phút.
> Danh sách video và cách trích: [README.md](README.md).
>
> **Cách học:** Bài 0 (cài đặt) rồi 7 bài, đi theo xương sống của cả khoá: **Bias → Zone → Timing**
> (hướng ưu tiên → vùng vào lệnh → thời điểm bấm lệnh). Mỗi bài: đọc kiến thức → xem ảnh → làm bài săn bằng chứng
> trên Optimus Flow với **vàng (GC/MGC)**. Chưa có bằng chứng trên chart của mình thì coi như chưa học xong.

---

## Từ cần biết (đọc trước)

| Từ | Nghĩa |
|---|---|
| **AMT** (Auction Market Theory) | Lý thuyết đấu giá: thị trường chỉ có 2 trạng thái — **cân bằng** (balance, đi ngang quanh giá trị) và **mất cân bằng** (imbalance, đi tìm giá trị mới) |
| **Auction** (phiên đấu giá) | Ở đây hiểu là **chiều đi của giá trị**. "Auction dài hạn tăng" = nhiều ngày liền vùng giá trị đi lên |
| **Bias** | Hướng ưu tiên: chỉ tìm buy hay chỉ tìm sell. **Bias ngày** lấy từ 1–2 ngày gần nhất; **bias dài hạn** lấy từ ≥ 5 phiên và composition |
| **Big trade** | Lệnh market khối lượng lớn khớp một lần, hiện thành bong bóng trên chart. Đây là dấu vết của "thằng to" |
| **Battle of orders** (trận đấu lệnh) | Đọc xem phe mua hay phe bán đang **được giá thưởng** cho cú đánh market của mình |
| **Delta profile** | Cột bên trái volume profile, cho biết ở mỗi mức giá phe mua chủ động hay phe bán chủ động áp đảo |
| **Delta level / sniper level** | Mức giá có delta lớn bất thường (một phe đánh market dồn dập). Fabio gọi là "sniper level" (mức bắn tỉa) |
| **Composition profile** | Volume profile gộp ~3 tháng → cho bức tranh dài hạn |
| **Stacked profiles** | Nhiều ngày liền có value area chồng lên nhau (giá chấp nhận một vùng nhiều phiên) |
| **Swing** | Một nhịp giá trọn vẹn từ một đáy rõ tới một đỉnh rõ (hoặc ngược lại) |
| **RTH / cash session** | Phiên giao dịch chính của Mỹ. Profile ngày trong video chỉ tính phiên này |
| **Được chấp nhận** (acceptance) | Giá ra ngoài một mức và **ở lại đó**, không bị kéo ngược vào ngay. Video không cho con số, xem Bài 0 |
| **Trapped** (bị kẹt) | Một phe đánh market mạnh nhưng giá không đi, rồi giá chạy ngược → họ đang lỗ |
| **Reload** (nạp lại) | Phe đã từng ra tay ở một mức giá quay lại vào thêm lệnh khi giá về mức đó. Cùng một ý này xuất hiện ở 3 chỗ: nhịp hồi trong ngày xu hướng (Bài 3), mức phe bị kẹt sau khi bị phá thủng (Bài 5), mô hình vào lệnh khi lỡ cú đảo chiều (Bài 6) |
| **Retreat zone** (vùng rút lui) | Nơi một phe **gần nhất** còn kiểm soát → chỗ giá hay quay về khi phe đó thua trận mới |
| **Failed auction** (đấu giá thất bại) | Giá vượt một mức nhưng không đóng nến được bên ngoài, bị kéo ngược vào |
| **R** | Khoảng cách từ giá vào tới stop. Mục tiêu 1:2 = lời gấp 2 lần R |
| **Stop limit** | Lệnh chờ: giá chạm mức kích hoạt thì một lệnh limit được đặt vào |

Đã học trước đây, dùng bình thường: POC, VA, VAH, VAL, HVN, LVN, delta, absorption (hấp thụ), VWAP.

---

## Bài 0 — Cài đặt trước khi săn bằng chứng (làm một lần)

1. **Giờ phiên chính của vàng:** sàn COMEX mở lúc **8:20 giờ New York** = **19:20 giờ VN mùa hè** (giữa tháng 3 → đầu
   tháng 11), **20:20 giờ VN mùa đông**. Đặt profile ngày trên Optimus Flow theo mốc này
   (xem thêm [tpo/EVIDENCE-DRILLS.md](../../tpo/EVIDENCE-DRILLS.md), Bài số 0).
2. **Ngưỡng big trade cho GC:** ngưỡng 60–75 hợp đồng trong video là của **NQ M5**, không dùng cho vàng. Bật bong
   bóng big trade (OrderFlowBubbles), chỉnh ngưỡng riêng cho **M1** và **M5** tới khi mỗi nến thường có **không quá
   ~3 bong bóng**. Ghi lại hai ngưỡng này.
3. **Composition:** một profile gộp 3 tháng gần nhất, đặt cạnh các profile ngày.
4. **Chốt các con số đo trước khi đếm**, để không tự điều chỉnh theo kết quả:
   - Stop chuẩn trên GC (ví dụ 2 USD). Đây là **1R** cho mọi bài đếm.
   - "Bật lại" = giá đi ngược ≥ 1R trước khi xuyên qua mức. "Xuyên qua" = vượt mức ≥ 1R.
   - "Được chấp nhận" = ví dụ 2 nến M30 đóng bên ngoài mức. Chọn một định nghĩa rồi giữ nguyên.
5. Cần dữ liệu **≥ 3 tháng** (khoảng 60 phiên) thì các bài "Mức 2 — đếm" mới đủ mẫu.

---

## Bài 1 — Nền móng: ai đẩy giá, và giá vận động thế nào

**Mục tiêu:** hiểu vì sao cả khoá chỉ nhìn **lệnh lớn + volume profile**.

**Kiến thức**
1. **Ba thứ đẩy giá:** áp lực order flow, lý do cơ bản (tin tức), áp lực quyền chọn. Cả ba đều là việc của tổ chức lớn.
   Dấu vết nhìn thấy ngay được trên chart là **big trade**. Người chơi nhỏ chỉ chiếm vài phần trăm khối lượng,
   nên ý nghĩ "nó săn stop của mình" là sai. Giá đi vì thằng to có lý do để đi.
2. **Cân bằng ↔ mất cân bằng.** Đang cân bằng thì giá dao động trong value area. Cần tin tức hoặc áp lực order flow
   một chiều thì giá mới thoát ra để tìm vùng cân bằng mới.
3. **POC đổi vai.** Khi còn cân bằng, POC là **nam châm**: chạm rìa thì giá hay quay về giữa. Khi giá đã thoát lên và
   cân bằng ở vùng cao hơn, POC cũ thành **vùng đẩy lùi**: phe mua chủ động đã đẩy giá đi sẽ bảo vệ nó, giá về đó
   hay bật lên lại.
4. **HVN chặn giá, LVN để giá đi qua.** HVN là nơi thị trường kịp khớp rất nhiều lệnh, nên giá hay dừng lại.
   LVN là nơi giá từng lướt qua nhanh, nên lần sau giá cũng hay đi nhanh qua đó và dừng ở HVN kế tiếp.
   LVN cũng hay bị quay lại "lấp" cho đủ.

**Ảnh**
- [day01_0240_poc-nam-cham-thanh-day.jpg](images/day01_0240_poc-nam-cham-thanh-day.jpg): xanh lá là vùng cân bằng,
  đường cam là POC. Cam là đoạn bứt lên và cân bằng mới ở trên. Nét xanh dương có hai đoạn: đoạn đầu đi ngang quanh
  POC cũ, đoạn sau rơi từ vùng trên về đúng POC cũ (vòng tròn) rồi bật lên.
- [day01_0420_hvn-lvn.jpg](images/day01_0420_hvn-lvn.jpg): profile 2 bướu (hai khung xanh là HVN, chữ L ở giữa là LVN).
  Giá đi ngang ở HVN trên rồi rơi thẳng xuống. Chỗ dễ dừng tiếp theo là HVN dưới.

**Săn bằng chứng (GC, Optimus Flow)**
- Mức 1: tìm 1 ngày GC thoát khỏi vùng cân bằng, rồi giá quay về **POC cũ** và bật đi tiếp. Chụp ảnh, ghi giá POC.
- Mức 2: trên 20 lần giá chạm POC cũ sau khi đã thoát vùng, đếm số lần bật lại và số lần xuyên qua (theo định nghĩa ở Bài 0).
- Mức 3: tìm 1 ca giá xuyên thẳng qua POC cũ. Lúc đó có tin tức hay một cụm big trade ngược chiều không?

---

## Bài 2 — Bias: hôm nay tìm buy hay tìm sell

**Mục tiêu:** tự xác định bias trước giờ mở cửa, có lý do rõ ràng.

**Kiến thức**
1. **Theo dõi value area ngày (RTH).** VA hôm nay **cao hơn hẳn** hôm qua → nghiêng tăng. **Thấp hơn hẳn** → nghiêng
   giảm. Hai ngày VA **chồng phần lớn lên nhau** → trung tính: gộp hai profile làm một rồi so tiếp với ngày sau.
   Video không cho ngưỡng chồng bao nhiêu là "phần lớn".
2. **Một ngày dịch ngược chưa đổi bias dài hạn.** Trong chuỗi tăng dài, một ngày VA thấp hơn thường chỉ là nhịp
   hồi. Chờ thêm một ngày xác nhận nữa rồi mới đổi.
3. **Composition profile (~3 tháng)** cho biết giá đang ở chỗ đắt hay rẻ trong bức tranh lớn. Giá ở **VAH của
   composition** là chỗ đắt cho bên mua, dễ có bên bán ra mặt. Giá đã **quay lại vào trong VA của composition**
   thì mục tiêu cả tuần thường là **POC của composition**.
4. **Profit release (chốt lời):** khi giá chạm POC composition, tổ chức hay chốt lời → giá đi ngang hoặc bị đẩy lại.
   Theo học viên, chốt lời hay dồn vào thứ Sáu.
5. **Đối xứng và không đối xứng.** Dài hạn tăng, ngắn hạn cũng tăng → ngày đối xứng, dễ. Dài hạn tăng mà hôm qua
   dịch xuống → ngày **không đối xứng**: nhịp xuống có thể chỉ là hồi, vẫn có thể tìm buy ở vùng tốt.
   Fabio nhắn: **xem ít nhất 5 phiên**, đừng chỉ nhìn hôm qua.
6. **Stacked profiles là trạm kiểm soát.** Nhiều ngày chồng VA nghĩa là có rất nhiều lệnh nằm ở đó.
   - **Gợi ý từ POC:** các ngày giữ gần cùng một VAL, nhưng **POC (và VAH) hạ dần** → phe bán đang đè nhiều hơn,
     khả năng thoát xuống cao hơn.
   - **Luật:** càng nhiều ngày chồng nhau thì lúc phá ra càng mạnh, vì phe thua phải cắt lệnh hàng loạt.
7. **Khi nào chiều dài hạn thật sự đổi:** giá **được chấp nhận** bên kia vùng stacked, và đồng thời quay vào trong VA
   của composition. Mốc để canh: điểm swing nơi nhịp đi hiện tại bắt đầu (nhịp đang xuống thì là đỉnh swing đó).
   Giá vượt lại mốc này thì chiều đi coi như đã đổi.
8. **LVN trên composition:** bias đang tăng mà có một ngày dịch xuống về phía một LVN của composition thì có thể
   giá chỉ đi lấp LVN đó rồi đi lên tiếp.

**Ảnh**
- [day03_0050_bias-theo-value-area.jpg](images/day03_0050_bias-theo-value-area.jpg): mỗi cột là profile 1 ngày, các ngày
  bậc thang đi lên.
- [day03_0240_composition-profile.jpg](images/day03_0240_composition-profile.jpg): bên phải là composition 3 tháng,
  vạch tím là POC của nó. Các ngày bên trái đang bậc thang đi xuống về phía POC đó.
- [day03_0300_vung-bi-tu-choi.jpg](images/day03_0300_vung-bi-tu-choi.jpg): vùng vàng bị từ chối 3 lần. Ảnh này không có
  composition. Theo học viên, khi bật composition lên thì vùng này trùng VAH dài hạn.
- [day04_0130_stacked-profiles.jpg](images/day04_0130_stacked-profiles.jpg): khung vàng là vùng các ngày chồng VA.
- [day04_0200_poc-hint.jpg](images/day04_0200_poc-hint.jpg): 3 ngày có VAL gần như cùng một mức (đường vàng ngang),
  nhưng vạch POC tím ngày sau thấp hơn ngày trước. Ngày thứ tư thì giá thoát xuống.
- [day07_0150_asymmetric-bias.jpg](images/day07_0150_asymmetric-bias.jpg): các profile bậc thang đi lên, vùng stacked
  là chỗ phe mua bảo vệ. Giá thủng xuống dưới vùng đó mới là đổi chiều.

**Săn bằng chứng (GC)**
- Mức 1: dựng profile RTH cho 10 ngày GC gần nhất, ghi 1 chữ cho từng ngày: **Tăng / Giảm / Chồng**.
- Mức 2: ngày có bias Tăng thì hôm sau giá có chạm VAH hoặc POC hôm trước rồi bật lên không? Đếm trên ≥ 20 ngày bias
  Tăng (cần khoảng 40–60 phiên dữ liệu).
- Mức 3: tìm 1 ngày bias Tăng mà giá xuyên thẳng xuống VAL hôm trước. Lúc đó composition đang nói gì?

---

## Bài 3 — Trước giờ mở cửa: dựng kịch bản cho ngày

**Mục tiêu:** trước phiên Mỹ đã biết dùng mô hình nào: **cân bằng** hay **xu hướng**.

**Kiến thức**
1. **Hai nguồn dữ liệu:** profile hôm qua và profile **phiên đêm trước giờ mở cửa** (video gọi là phiên London).
   Khoanh theo **cả vùng đi ngang** chứ không cắt cứng ở giờ mở London (xem Bài 4, mục 1).
   Mở cửa ở trên vùng giá trị hôm qua → giá trị đã dịch lên → nghiêng về tăng.
2. **Hình dạng profile trước giờ mở cửa:**
   - **D (cân bằng):** đánh ngược ở hai rìa (VAH, VAL), nhắm về giữa.
   - **P:** áp lực lên → mở cửa có thể bứt lên và đi tiếp.
   - **b:** áp lực xuống → ngược lại.
3. **Tuyến phòng thủ cuối (last line of defense):** là các delta level lớn nhất ở hai đầu profile trước giờ mở cửa.
   - Giá chạm đó mà bị từ chối → tìm lệnh ngược về POC (vẫn dùng **mô hình cân bằng**).
   - Giá **được chấp nhận** bên ngoài, kèm phe chủ động mạnh → chuyển sang **mô hình xu hướng**, và mức cũ đổi vai
     (hỗ trợ thành kháng cự, kháng cự thành hỗ trợ).
   - Hình dạng profile và vị trí mở cửa chỉ là **gợi ý trước**. Video không nói cái nào thắng khi chúng trái nhau.
     Thứ quyết định là phản ứng thật của giá ở tuyến phòng thủ cuối.
4. **Mở cửa ngay bên ngoài vùng stacked** → dễ thành ngày xu hướng, và mỗi nhịp hồi là một lần **reload**.
   Cơ hội 1: delta level lớn nhất. Cơ hội 2: VAH (hoặc VAL) của profile đang hình thành trong ngày.

**Ảnh**
- [day01_0550_profile-truoc-gio-mo-cua.jpg](images/day01_0550_profile-truoc-gio-mo-cua.jpg): ba dạng D, P, b.
- [day01_0710_last-line-of-defense.jpg](images/day01_0710_last-line-of-defense.jpg): đường đỏ (trên) và xanh (dưới) là
  tuyến phòng thủ cuối. Giá trong vùng thì dao động, thủng đường xanh thì trượt dài xuống.
- [day04_0340_luat-stacked.jpg](images/day04_0340_luat-stacked.jpg): 4 ngày chồng nhau, càng nhiều ngày thì phá ra càng mạnh.

**Săn bằng chứng (GC)**
- Mức 1: **trước giờ mở cửa phiên chính** (19:20 giờ VN mùa hè, 20:20 mùa đông), vẽ profile phiên đêm của GC, gọi tên
  hình dạng D / P / b và ghi ra **trước** khi phiên mở.
- Mức 2: ghi đủ 20 phiên. "Đi ngang" = trong 2 giờ đầu giá không được chấp nhận ngoài VA phiên đêm. Đếm số phiên D mà
  giá đi ngang, số phiên P/b mà giá chạy theo đúng hướng đó.
- Mức 3: chụp 1 ca D mà giá chạy xu hướng ngay từ lúc mở cửa. Có tin tức lúc đó không?

---

## Bài 4 — Zone: khoanh vùng vào lệnh cho đúng chỗ

**Mục tiêu:** từ một vùng rộng (VAH, POC…), thu hẹp lại thành **một mức giá cụ thể** để đặt lệnh.

**Kiến thức**
1. **Vẽ profile theo vùng, không theo giờ.** Đừng cắt profile đúng giờ mở London hay New York. Vùng đi ngang kéo dài
   tới đâu thì khoanh hết tới đó, kể cả phần nằm ngoài khung giờ.
2. **Hai cách theo dõi trong ngày:**
   - **Dễ:** profile cả ngày đang hình thành. Dưới VAL là vùng rẻ → chờ giá quay vào lại trong VA, có phe mua chủ
     động ra tay thì vào, nhắm POC.
   - **Khó hơn:** vẽ profile cho **từng vùng đi ngang / từng swing** (kéo từ đáy tới đỉnh của nhịp). Phá lên khỏi vùng
     thì POC của vùng đó thành chỗ đẩy giá lên.
3. **Delta level = "sniper level":** kéo profile qua đúng đoạn có phe chủ động ra tay, nhìn cột delta bên trái.
   Mức nổi bật nhất là nơi họ sẽ bảo vệ. Giá quay lại test thì đó là điểm vào.
4. **Khoanh level khác nhau tuỳ bối cảnh:**
   - **Vùng cân bằng** (muốn đánh ở hai rìa): chỉ lấy delta level **nằm ngoài VA**.
   - **Swing** (muốn đi theo nhịp): lấy mức có delta lớn nhất, **kể cả khi nó nằm trong VA**.
5. **Cùng một setup nhưng tỉ lệ thắng khác nhau tuỳ vị trí:** ở **rìa profile** (VAH, VAL) dễ thắng hơn ở **POC**,
   vì quanh POC giá hay giật hai đầu, quét stop. **Không đánh ở giữa vùng.**
6. **VWAP** là giá trị động. Giá trên VWAP là phe mua đang cầm trịch, dưới là phe bán. Tổ chức hay vào thêm lệnh
   quanh VWAP. Chỉ dùng khi khớp với mô hình của mình.

**Ảnh**
- [day01_0900_profile-theo-vung.jpg](images/day01_0900_profile-theo-vung.jpg): mỗi vùng đi ngang một profile. Giá phá lên
  khỏi vùng dưới, đường cam là POC của vùng đó, ô cam là chỗ chờ giá hồi về.
- [day02_0340_ve-profile-theo-vung.jpg](images/day02_0340_ve-profile-theo-vung.jpg): profile khoanh theo **cả vùng đi
  ngang**, không cắt ở vạch giờ đỏ.
- [day04_0500_loc-delta-level.jpg](images/day04_0500_loc-delta-level.jpg): VAH là một vùng rộng (khung vàng lớn).
  Các vạch đỏ là delta level đã lọc, hẹp hơn nhiều.
- [day03_0600_balance-vs-swing.jpg](images/day03_0600_balance-vs-swing.jpg): vùng cân bằng và level hai rìa.
- [day03_0520_vwap.jpg](images/day03_0520_vwap.jpg): đường vàng là VWAP. Giá gãy xuống dưới VWAP thì đi một mạch.

**Săn bằng chứng (GC)**
- Mức 1: chọn 1 swing GC trên M5, kéo profile từ đáy tới đỉnh của swing, đánh dấu delta level lớn nhất. Ghi giá.
- Mức 2: với 20 swing, đếm số lần giá quay lại test mức đó mà bật lại ≥ 1R (Bài 0).
- Mức 3: tìm 1 ca giá cắt qua delta level như không có gì. Ở chiều ngược lại có big trade đối nghịch không?

---

## Bài 5 — Battle of orders: ai đang thắng, ai đang thua

**Mục tiêu:** đọc được **phe nào được trả tiền**. Đây là phần Fabio coi là quan trọng nhất.

**Kiến thức**
1. **Câu hỏi duy nhất:** phe vừa đánh market mạnh có được **giá thưởng** không?
   - Đánh mạnh mà giá không đi → **hấp thụ** (absorption): phe đó đang thua. **Không vào theo họ.**
   - Đánh mạnh và giá đi → phe đó đang thắng.
   Đi theo phe thắng, nhưng **không vào lệnh liên tục** mỗi lần thấy big trade: luôn đặt trong bias dài hạn.
2. **Phản ứng, đừng dự đoán.** Trước khi tới vùng, xem **giá đi tới đó thế nào**:
   - Đi lên **vất vả**, phải giằng co từng đoạn → phe bán vẫn còn → short ở vùng trên dễ thắng hơn.
   - Lao lên **dễ dàng** → không còn ai muốn bán → short ở đó rủi ro.
3. **Bị kẹt = vùng từ chối.** Phe mua đánh market cố phá đỉnh mà nến đóng lại bên dưới → họ bị kẹt. Giá quay lại
   đó thì hay bị đẩy xuống. Để **khoanh vùng** này, không cần thấy big trade: một cục delta mua lớn trên delta profile
   là đủ. Còn để **vào lệnh** thì vẫn cần điểm kích hoạt ở Bài 6.
4. **Vùng từ chối hay reload?** Giá quay lại chỗ phe bán từng bị kẹt:
   - **Lần chạm đầu:** thường là **vùng từ chối** (phe mua bảo vệ).
   - **Lần sau mà giá xuyên qua** chỗ đó: thành **reload**, phe bán vào thêm, giá tăng tốc.
5. **Vùng rút lui và vùng vượt qua.**
   - Phe mua thua trận ở trên → giá hay về **vùng rút lui**, tức chỗ phe mua thắng gần nhất.
   - Nếu sau đó phe mua đẩy lại và **được chấp nhận bên trên** chỗ vừa thua → **vùng vượt qua**: phe bán phải cắt lệnh
     → giá bùng nổ lên.
6. **Vùng nén (band squeeze):** hai phe giữ hai đầu, biên độ hẹp dần. Hoặc đánh ở hai rìa khi thấy rõ trận đấu,
   hoặc chờ một phe thắng hẳn rồi đi theo: lệnh tích tụ nhiều nên phá ra hay mạnh.
7. **Phản ứng mạnh hay yếu:** chạm vùng xong bị đẩy đi xa và nhanh → vùng mạnh. Chạm xong giá cứ lì, đi ngang ngay
   dưới vùng và nhích dần lên → vùng yếu. Đang short thì thoát sớm.
8. **Delta xác nhận chiều đi:** delta bán lớn xuất hiện **và** giá đi xuống được → phe bán đang cầm trịch,
   chừng nào giá còn ở dưới mức đó.

**Ảnh**
- [day02_0440_battle-of-orders.jpg](images/day02_0440_battle-of-orders.jpg) (NQ, 1 phút), đọc từ trái sang phải:
  1. Các big trade bán **177 → 69 → 54 → 51** đẩy giá xuống.
  2. Ở đáy (khung vàng, ~25.325) có cú bán **~83** nhưng giá không xuống thêm: bị hấp thụ.
  3. Phe mua **40–47** ra tay, giá bật lên. Rồi một cú bán **75** kéo giá **về test lại đáy ~25.330**.
     Ai vào theo cụm 40–47 phải chịu giá đi ngược khoảng 40 điểm.
  4. Đáy giữ được, giá chạy lên ~25.430.
- [day02_0200_du-doan-vs-phan-ung.jpg](images/day02_0200_du-doan-vs-phan-ung.jpg): giá đi lên vùng đỏ **vất vả**,
  phải giằng co nhiều lần (các vòng tròn) mới tới. Kiểu đi này làm cú short ở vùng đỏ dễ thắng hơn.
- [day06_0040_trapped.jpg](images/day06_0040_trapped.jpg): phe mua phá đỉnh thất bại, khoanh tròn là chỗ bị kẹt.
- [day02_0250_reload-level.jpg](images/day02_0250_reload-level.jpg): phe bán đánh mạnh ở đáy vùng nhưng không có kết quả,
  giá lên lại. Sau đó giá quay xuống và phá thủng mức đó (đường đỏ) → reload, giá tăng tốc.
- [day06_0930_reload-vs-rejection.jpg](images/day06_0930_reload-vs-rejection.jpg) (vẽ tay): vùng xám là chỗ phe bán từng
  bị kẹt. Lần chạm đầu giá bật lên (từ chối). Lần chạm hai (khung xanh) giá xuyên qua và rơi thẳng → reload.
- [day03_0950_retreat-passover.jpg](images/day03_0950_retreat-passover.jpg): ô xanh là vùng rút lui của phe mua.
  Ô cam bên phải là vùng vượt qua: phá lên đó thì giá bùng nổ.
- [day03_0800_band-squeeze.jpg](images/day03_0800_band-squeeze.jpg): hai phe giữ hai đầu, biên độ hẹp dần.
- [day07_0420_strong-vs-weak.jpg](images/day07_0420_strong-vs-weak.jpg): phản ứng yếu, giá chạm kháng cự rồi đi ngang
  ngay bên dưới, nhích dần lên.
- Ví dụ trọn vẹn trên NQ: [day02_0750_setup-short-co-entry.jpg](images/day02_0750_setup-short-co-entry.jpg) (vào short ở
  vùng vàng, stop trên vùng, mục tiêu là chỗ phe mua thắng lần trước) và
  [day02_0810_profile-ca-swing.jpg](images/day02_0810_profile-ca-swing.jpg) (kéo profile cả swing để tìm delta level của phe mua).

**Săn bằng chứng (GC)** — cần làm Bài 0, mục 2 (ngưỡng big trade) trước.
- Mức 1: trên GC M1, tìm 1 ca **phe bán ra tay ở đáy mà giá không xuống**, sau đó phe mua thắng. Ghi giá, khối lượng
  và thứ tự các bong bóng như cách đọc ảnh NQ ở trên, kể cả nhịp test lại nếu có.
- Mức 2: lấy 20 ca "phe bị kẹt ở đỉnh hoặc đáy". Lần đầu giá quay lại, bao nhiêu ca bật lại ≥ 1R?
- Mức 3: tìm 1 ca giá xuyên thẳng qua vùng phe bị kẹt ngay lần đầu. Bias dài hạn lúc đó nghiêng về phía nào?

> Liên hệ CORVEN: ý "một phe thua, một phe thắng" ở đây cùng tinh thần với setup **hấp thụ (thằng to thất bại)**
> mà CORVEN dạy. Bài này cho thêm hai thứ: **vị trí** (bias + zone) và **cách giá đi tới vùng**.

---

## Bài 6 — Timing: các mô hình bấm lệnh

**Mục tiêu:** có bias, có zone rồi thì chọn **một** mô hình để bấm lệnh.

**Điểm kích hoạt (trigger point), dùng chung cho mọi mô hình.** Ở trong zone rồi vẫn chưa vào. Cần thấy cả hai vế:
1. **Một phe thua:** bị kẹt hoặc bị hấp thụ.
2. **Phe kia thắng:** big trade của họ nằm **trong thân nến**, và nến đóng theo hướng của họ.

Hai vế có thể nằm trong **cùng một nến**, hoặc **hai nến liền nhau** (nến thua trước, nến thắng sau).
Thiếu vế 2 thì không vào.

| Mô hình | Khi nào | Vào lệnh | Ghi chú |
|---|---|---|---|
| **Locked value** (đánh ở mốc profile cố định) | Ở VAH, POC, VAL của các ngày trước | Đủ điểm kích hoạt trên M5 → vào lúc đóng nến, stop ngoài vùng | Lọc big trade theo ngưỡng M5 đã chốt ở Bài 0 |
| **Sniper level** | Giá vừa vào zone, một phe vừa ra tay | Kéo profile, thấy delta level mới nổi lên → vào **theo phe vừa ra tay** khi giá test lại mức đó | Delta lớn mà giá không đi → họ bị hấp thụ: không vào theo họ, chờ phe kia có điểm kích hoạt |
| **Reload** | Đã lỡ cú đảo chiều | Vào lúc giá test lại cụm big trade hoặc delta level của nhịp đó | An toàn hơn, nhưng có lúc giá không quay lại test |
| **Momentum** (bản có điều kiện, học ở video 6) | Đang có đà mạnh | Nến có big trade mua ở đỉnh và big trade bán trong thân, đóng **dưới** cụm bán → vào ngay hoặc khi giá hồi vào thân nến | Mục tiêu **1:1**, chạm 1:1 thì dời stop về hoà vốn rồi để chạy. Theo lời Fabio thắng ~75%, **chưa kiểm chứng** |
| **Bậc thang (stair)** | Xu hướng đi theo nấc | Mỗi lần giá quay về chạm big trade của nấc trước rồi bật đi | Stop đặt dưới nấc nào là tuỳ mức rủi ro |
| **Khoảng trống (gap)** | Đà nhanh, giá nhảy để lại khoảng trống | Đặt **stop limit** ở giá mở của nến tạo khoảng trống: giá lấp khoảng trống xong đi tiếp là khớp | Học viên nói "theo thống kê" lấp xong hay đi tiếp, nhưng **không đưa con số** |
| **Phá vùng cân bằng** | Giá ép vào VAL/VAH | Dấu hiệu 1: nhịp giá nhanh hẳn lên. Dấu hiệu 2: **đóng nến ngoài** VA. Thêm: phe kia cố kéo vượt nến phá vỡ nhưng đóng lại bên trong → failed auction, stop ngoài râu | |

**Mô hình thuật toán "best effort" của Fabio:** chạy trên **biểu đồ range 40 tick** (mỗi nến đi đúng 40 tick, nên nến
hình thành nhanh hay chậm cho thấy nỗ lực của thị trường). Nó tự vẽ vùng vào lệnh. Cách nó tính thế nào thì **học viên
chỉ đoán**: vùng bắt đầu của một chuỗi nến range hình thành rất nhanh. Trên Optimus Flow hiện chưa có công cụ này.

**Kết hợp giá với volume:** cùng một tín hiệu bán ở VAH, nhưng setup tốt hơn hẳn khi giá **đã phá xuống dưới vùng cầu
gần nhất** rồi mới hồi lên. Nếu chưa phá thì mình đang short ngược xu hướng tăng. Giá là kết quả của volume:
có tín hiệu volume mà giá không xác nhận thì chưa đủ mạnh.

**Ảnh**
- [day08_0230_trigger-point.jpg](images/day08_0230_trigger-point.jpg): nến 1 có phe mua bị kẹt trên râu,
  nến 2 có phe bán (giọt đỏ) trong thân → vào, stop trên vùng. Khung lệnh trong ảnh có R:R ≈ 2,3.
- [day04_0640_locked-value-model.jpg](images/day04_0640_locked-value-model.jpg): ba bước **bias → zone → xác nhận**.
- [day04_0750_locked-value-vidu.jpg](images/day04_0750_locked-value-vidu.jpg) (NQ M5), đọc 3 nến tại vùng vàng:
  1. Nến xanh lớn: chấm mua (xanh) trong thân, chấm bán (đỏ) ở đầu trên.
  2. Nến xanh nhỏ: chấm mua **nhô lên trên** vùng vàng, nhưng **trong** vùng là chấm bán. Phe mua cố vượt vùng và thất bại.
  3. Nến tím: có chấm bán **trong thân**. Đây là vế "phe bán thắng".
  Sau đó giá hồi 2–3 nến rồi đi xuống.
- [day05_0310_sniper-level.jpg](images/day05_0310_sniper-level.jpg): vùng vàng là delta level của **phe bán**, kéo từ
  profile bên trái. Bong bóng xanh to ở đó là phe mua bị chặn. Lần hai giá vượt nhẹ lên trên vùng rồi rơi mạnh.
- [day06_0640_momentum-model.jpg](images/day06_0640_momentum-model.jpg): vòng trắng (mua) trong thân, sát đỉnh nến.
  Giọt đỏ (bán) ở giữa thân. Nến đóng dưới cụm bán.
- [day06_0550_failed-auction-breakout.jpg](images/day06_0550_failed-auction-breakout.jpg): giá vượt râu nến phá vỡ
  nhưng đóng lại bên trong → failed auction.
- [day05_0450_reload-trend-model.jpg](images/day05_0450_reload-trend-model.jpg), [day03_1020_stair-model.jpg](images/day03_1020_stair-model.jpg),
  [day03_1110_gap-model.jpg](images/day03_1110_gap-model.jpg), [day06_0200_best-effort-algo.jpg](images/day06_0200_best-effort-algo.jpg),
  [day08_0100_volume-vs-price-volume.jpg](images/day08_0100_volume-vs-price-volume.jpg).

**Săn bằng chứng (GC)**
- Mức 1: tìm 1 ca **locked value** trên GC M5 ở VAH hoặc VAL hôm trước. Ghi bias, zone, nến(s) kích hoạt, R thật.
- Mức 2: trên 20 ca locked value, đếm bao nhiêu ca chạm +1R trước khi chạm stop.
- Mức 3: tìm 1 ca có đủ điểm kích hoạt mà vẫn dính stop. Lỗi nằm ở bias, ở zone, hay ở chính điểm kích hoạt?

---

## Bài 7 — Kỷ luật + ráp thành quy trình

**Kiến thức**
1. **Chờ tới khi rõ ai thắng.** Hai phe giằng co, chưa ai được trả tiền → đứng ngoài. Ngoại lệ: ở hai rìa range thấy rõ
   phe bị kẹt thì có thể đánh ngược, nhắm về POC.
2. **Đừng làm anh hùng:** mục tiêu mặc định **1:2**, đừng ôm lệnh mong giá đi thật xa. Ngoại lệ trong khoá là momentum
   (1:1 rồi dời hoà vốn). Nếu đích tự nhiên (POC, vùng rút lui) gần hơn 2R thì lệnh đó chưa đáng vào.
3. **Đừng cố đúng:** không treo limit ở vùng rồi tin chắc giá phải quay đầu. Ở đó, quan sát, phản ứng theo cái thị
   trường cho thấy.
4. **Hai cách giao dịch:** theo mô hình khách quan (thuật toán vẽ vùng sẵn), hoặc đọc trận đấu lệnh theo cảm nhận như
   Fabio. Chưa có thuật toán đó thì **locked value** (Bài 6) là mô hình gần khách quan nhất để bắt đầu.

**Quy trình của học viên cho 2026 (tham khảo, khung M5):**
1. **Bias:** VA ngày dịch lên hay xuống, vị trí giá trên composition, chiều đi dài hạn.
2. **Zone:** bias tăng thì dùng **POC và VAL hôm trước**. Học viên tự backtest thấy hai mức này cho kết quả cao, còn
   VAH "chỉ ~30%" (không nói rõ 30% của cái gì), nên VAH dùng để đánh ngược về POC/VAL.
   Lưu ý: chọn POC ở đây **trái** với nhận định chung ở Bài 4, mục 5. Đây đúng là chỗ phải tự đo trên vàng.
   Thu hẹp zone bằng delta level.
3. **Timing:** điểm kích hoạt của Bài 6 → vào lúc đóng nến, stop dưới đáy, nhắm lên.

**Ảnh**
- [day08_0500_model-2026.jpg](images/day08_0500_model-2026.jpg): toàn bộ quy trình 3 bước trên một hình.
- [day07_0640_important-points.jpg](images/day07_0640_important-points.jpg): 4 điểm kỷ luật.

**Săn bằng chứng (GC)**
- Mức 1: nhật ký 5 phiên liền. Trước phiên ghi bias + 2 zone. Trong phiên chỉ vào khi có điểm kích hoạt.
- Mức 2: gom đủ **30 lệnh** (không tính theo số phiên). Tách hai nhóm: bias đối xứng và không đối xứng. So **R trung bình
  mỗi lệnh** của từng nhóm.
- Mức 3: tìm 1 phiên bỏ quy trình mà kết quả lại tốt hơn. Ghi lý do, rồi kiểm tra lý do đó có lặp lại ở ≥ 5 phiên khác không.

---

## Ghi nhớ khi dùng giáo án này
- Mọi con số (75%, 30%, 60–75 hợp đồng, range 40) đều là **lời người dạy trên NQ**, chưa đo trên vàng. Chưa qua Mức 2
  thì không dùng làm luật vào lệnh.
- Ảnh trong thư mục [images/](images/) là khung hình cắt từ video. Tên file cho biết **video số mấy và phút nào**,
  muốn xem lại đoạn nào thì mở đúng mốc đó.
