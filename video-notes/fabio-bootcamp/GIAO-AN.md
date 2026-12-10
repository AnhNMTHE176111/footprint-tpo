# Giáo án: Bootcamp Fabio Valentini — đọc thị trường bằng Volume Profile + Order Flow

> **Nguồn:** 8 video ngắn (tổng ~69 phút) trên YouTube. Người làm video là **một học viên** kể lại những gì Fabio
> Valentini dạy trong bootcamp, nên đây là **bản tóm tắt qua tay người thứ hai**. Chỗ nào học viên tự đoán, hoặc video
> không nói rõ, giáo án ghi rõ. Thị trường trong video là **NQ (Nasdaq futures)**, nến 1 phút và 5 phút.
> Danh sách video và cách trích: [README.md](README.md).
>
> **Nguồn bổ sung:** 7 video hướng dẫn ngắn (~19 phút, 4–9/2026) của **chính người làm video bootcamp** (kênh Pavlovic).
> Đây là **cách làm riêng của anh ấy**, không phải lời Fabio. Ý nào lấy từ đây ghi nhãn **(Pavlovic, gNN)**; ảnh tên `gNN_…`.
> Ý trùng với bootcamp thì chỉ ghi thêm chỗ mới; ý trái nhau thì nêu cả hai phía để tự đo.
>
> **Cách học:** Bài 0 (cài đặt) rồi 7 bài, đi theo xương sống của cả khoá: **Bias → Zone → Timing**
> (hướng ưu tiên → vùng vào lệnh → thời điểm bấm lệnh). Mỗi bài: đọc kiến thức → xem ảnh → làm bài săn bằng chứng
> trên Optimus Flow với **NQ**, đúng thị trường trong video. Chưa có bằng chứng trên chart của mình thì coi như chưa học xong.
> **Phần 2** (Bài 8 CVD, Bài 9 IVB) là công cụ thêm của Pavlovic, học sau khi xong Bài 1–7.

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
| **Premium / discount** (vùng đắt / vùng rẻ) | Pavlovic gọi **vùng từ VAH trở ra ngoài** là premium (tìm sell), **vùng từ VAL trở ra ngoài** là discount (tìm buy) |
| **PB framework** | Cách neo profile của Pavlovic: kéo từ điểm nhịp giá bắt đầu tới đỉnh/đáy của nhịp, rồi **kéo dài sang phải**. Nhịp lên cho hình P, nhịp xuống cho hình b |
| **CVD** (Cumulative Volume Delta, delta cộng dồn) | Cộng dồn (khối lượng buy market − sell market) qua từng nến. Tính cho **mọi người** đánh market, không riêng tổ chức |
| **Phân kỳ CVD** (CVD divergence) | CVD vượt đỉnh cũ nhưng giá không vượt (hoặc ngược lại ở đáy): phe chủ động bỏ nhiều tiền mà giá không đi |
| **IVB / opening range** (vùng giá mở cửa) | Đỉnh–đáy của **30 phút đầu** phiên Mỹ, theo cách gọi của Pavlovic. Video không nói IVB viết tắt của gì. Lưu ý: sách vở thường gọi "Initial Balance" là **60 phút** đầu |
| **Protection level** (mức bảo vệ) | Mục tiêu của mô hình IVB: mức 62% đo từ đỉnh–đáy của opening range, ra phía bị phá (Bài 9) |

Đã học trước đây, dùng bình thường: POC, VA, VAH, VAL, HVN, LVN, delta, absorption (hấp thụ), VWAP.

---

## Bài 0 — Cài đặt trước khi săn bằng chứng (làm một lần)

1. **Giờ phiên chính (RTH) của NQ:** 9:30–16:00 giờ New York = **20:30–03:00 giờ VN mùa hè** (giữa tháng 3 → đầu
   tháng 11), **21:30–04:00 giờ VN mùa đông**. Đặt profile ngày trên Optimus Flow theo phiên này.
2. **Ngưỡng big trade:** bật bong bóng big trade (OrderFlowBubbles).
   - **M5:** dùng đúng ngưỡng của video, **60–75 hợp đồng**. Luật của video: một nến có hơn ~3 bong bóng thì tăng ngưỡng.
   - **M1:** video không cho số. Tự chỉnh theo cùng luật ~3 bong bóng mỗi nến, rồi ghi lại ngưỡng đã chọn.
3. **Composition:** một profile gộp 3 tháng gần nhất, đặt cạnh các profile ngày. Trên Optimus Flow:
   - Bấm **RIGHT PROFILE** (góc dưới chart), mở **Volume Analysis settings → Right profile**. **Data type** chọn Volume,
     bật **POC** và **VALUE AREA**.
   - Trong **PERIODS** chỉ tick **một** ô. Tick nhiều ô thì các profile chồng lên nhau, mỗi profile một màu.
   - **Custom range**: From = ngày cách đây 3 tháng, To = hôm nay. Mỗi tuần dời From lên để giữ đúng 3 tháng.
   - Chart phải **tải đủ dữ liệu** của khoảng đó (kéo chart về quá khứ hoặc tăng lịch sử tải), nếu không profile chỉ
     gộp phần đã tải.
4. **Chốt các con số đo trước khi đếm**, để không tự điều chỉnh theo kết quả:
   - Stop chuẩn trên NQ (chọn một số điểm cố định). Đây là **1R** cho mọi bài đếm.
   - "Bật lại" = giá đi ngược ≥ 1R trước khi xuyên qua mức. "Xuyên qua" = vượt mức ≥ 1R.
   - "Được chấp nhận" = ví dụ 2 nến M30 đóng bên ngoài mức. Chọn một định nghĩa rồi giữ nguyên.
5. Cần dữ liệu **≥ 3 tháng** (khoảng 60 phiên) thì các bài "Mức 2 — đếm" mới đủ mẫu.
6. **Cho Bài 4 và Phần 2 (Pavlovic):**
   - **Đỉnh/đáy "nổi bật"** để neo profile swing: chọn một định nghĩa rồi giữ, ví dụ đỉnh M5 không bị vượt trong 6 nến
     sau đó. Swing **lớn** lấy theo M30, swing **trung gian** theo M5. Video không cho số, đây là đề xuất khởi điểm.
   - **Delta level "nổi bật nhất":** chốt cỡ hàng profile (ví dụ 8 tick = 2 điểm NQ), rồi lấy hàng có |delta| lớn nhất và
     **≥ 3 lần** trung vị |delta| các hàng. Không hàng nào đạt thì profile đó không có delta level.
   - **CVD:** bật indicator delta cộng dồn. Ghi lại nó **reset đầu phiên** hay chạy liên tục, vì hai cách cho đỉnh CVD khác nhau.
   - **Giờ opening range của NQ:** 9:30–10:00 New York = **20:30–21:00 giờ VN mùa hè, 21:30–22:00 mùa đông**.
   - **Mức 62%:** Optimus Flow không có công cụ "price projection" như Deepchart trong video. Dùng Fibonacci tự đặt mức
     0,62 (chưa thử, tự xác nhận và ghi lại cách làm).
   - **Profile kéo sang phải tự cập nhật** có trên Optimus Flow không: chưa kiểm tra. Nếu không có, kéo lại mép phải bằng tay.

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

**Săn bằng chứng (NQ, Optimus Flow)**
- Mức 1: tìm 1 ngày NQ thoát khỏi vùng cân bằng, rồi giá quay về **POC cũ** và bật đi tiếp. Chụp ảnh, ghi giá POC.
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
9. **Cửa sổ 2 ngày (Pavlovic, g05).** Bias của thứ Tư = so profile **thứ Ba với thứ Hai**, chỉ tính phiên New York.
   Profile ngày cho **ngắn hạn**, composition cho **dài hạn**.
10. **Ngày dịch ngược ở đâu mới đáng tin (Pavlovic, g05).** Đang tăng mà một ngày VA dịch xuống:
    - Xảy ra **ở giữa** composition → nhiều khả năng chỉ là nhịp hồi, giữ bias tăng.
    - Xảy ra **ở VAH** của composition → đáng tin hơn hẳn: phe bán dài hạn có lý do ra tay ở chỗ đắt. Lúc này mới đổi
      bias dài hạn sang giảm.
    - **Trái với mục 2 và 7:** bootcamp đòi chờ thêm một ngày xác nhận, hoặc giá được chấp nhận ngoài vùng stacked.
      Pavlovic đổi ngay khi một ngày dịch ngược ở VAH composition. Bài đếm bên dưới dùng để chọn.
    - Ngày chồng nhau (cân bằng) mà dài hạn vẫn tăng → gộp profile, **vẫn tìm buy ở VAL**.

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
- [g05_0030_value-dich-len.jpg](images/g05_0030_value-dich-len.jpg) (NQ M5): phần xanh dương mỗi cột là VA của một ngày.
  Bốn ngày nối nhau, POC và VAH ngày sau cao hơn ngày trước → bias tăng. VA các ngày liền kề vẫn chồng một phần lên
  nhau (ngày cuối còn có VAL thấp hơn ngày thứ ba), nghĩa là "dịch lên" không đòi VA phải tách hẳn.

**Săn bằng chứng (NQ)**
- Mức 1: dựng profile RTH cho 10 ngày NQ gần nhất, ghi 1 chữ cho từng ngày: **Tăng / Giảm / Chồng**.
- Mức 2: ngày có bias Tăng thì hôm sau giá có chạm VAH hoặc POC hôm trước rồi bật lên không? Đếm trên ≥ 20 ngày bias
  Tăng (cần khoảng 40–60 phiên dữ liệu).
- Mức 3: tìm 1 ngày bias Tăng mà giá xuyên thẳng xuống VAL hôm trước. Lúc đó composition đang nói gì?
- Thêm cho mục 10 (Mức 2): cần **≥ 6 tháng** dữ liệu, vì ngày dịch ngược ở VAH composition không nhiều.
  - "Dịch ngược" = POC ngày đó thấp hơn POC hôm trước **và** VAH thấp hơn VAH hôm trước (ngược lại với chiều tăng).
  - "Ở VAH composition" = POC ngày đó nằm từ VAH composition trở lên. Composition chốt **tại ngày đó** (3 tháng tính lùi).
  - Chia hai nhóm: ở VAH composition, và ở giữa VA composition. Đếm ngày kế tiếp có dịch tiếp cùng hướng không.
  Nhóm VAH phải cao hơn rõ thì luật của g05 mới đứng. Mỗi nhóm dưới 10 ngày thì chưa kết luận.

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

**Săn bằng chứng (NQ)**
- Mức 1: **trước giờ mở cửa phiên chính** (20:30 giờ VN mùa hè, 21:30 mùa đông), vẽ profile phiên đêm của NQ, gọi tên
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
7. **Cách neo profile swing: PB framework (Pavlovic, g01, g07).** Đây là cách làm cụ thể cho mục 2, cách "khó hơn":
   - Neo ở **điểm nhịp giá bắt đầu** (đáy swing nếu nhịp lên), kéo tới **đỉnh nổi bật đầu tiên**, rồi **kéo dài profile
     sang phải**. Một profile phủ cả nhịp đi lẫn vùng đi ngang sau nó: nhịp lên cho hình P, nhịp xuống cho hình b.
   - **Swing lớn** = cách thận trọng. **Swing trung gian** (nhịp nhỏ bên trong swing lớn) = cách "aggressive" (vào
     sớm, chấp nhận rủi ro hơn). Pavlovic là scalper (người lướt sóng rất ngắn) nên dùng swing trung gian.
     Suy luận của giáo án, video không nói: swing trung gian cho nhiều tín hiệu hơn nhưng mức có thể yếu hơn. Bài đếm
     bên dưới so hai loại.
   - **"Bỏ giờ" chỉ áp dụng cho việc tìm zone.** Bias (Bài 2) vẫn dùng profile theo **phiên RTH**, chính Pavlovic cũng
     làm vậy ở g05. Hai việc, hai loại profile.
   - **Hai bẫy:** (1) chỉ biết đỉnh "nổi bật" khi giá đã quay đầu, nên ví dụ trên chart đã chạy xong luôn trông đẹp hơn
     thực tế. (2) Profile kéo sang phải thì VAH, POC, VAL và delta level **trôi** theo dữ liệu mới. Khi đếm phải chốt
     giá trị **tại lúc swing kết thúc**.
8. **Bản vào lệnh của Pavlovic ở rìa profile (g02, g07).** Hai video neo profile khác nhau:
   - **g07:** profile swing (đỉnh → đáy nhịp xuống, kéo sang phải). Giá hồi lên vùng VAH, chạm sell delta level → sell.
     Stop trên đỉnh swing, mục tiêu đáy swing.
   - **g02:** profile neo **từ vạch mở cửa** rồi kéo sang phải. Tức là ở video này anh ấy vẫn neo theo giờ, ngược với
     "bỏ giờ" ở mục 7. Giá lên vùng VAH, chạm sell delta level → sell. Mục tiêu VAL. Chạm POC thì có thể dời stop
     về hoà vốn. Video chỉ nói "tìm absorption": dùng điểm kích hoạt hai vế ở Bài 6
   làm chuẩn, đừng vào chỉ vì giá đã tới mức.
9. **Delta level nằm đâu so với VA?** Mục 4 (bootcamp) nói ở vùng cân bằng chỉ lấy delta level **ngoài VA**. Lời
   thoại g02 chỉ nói "trong vùng VAH", nhưng trên ảnh g02 cả hình vẽ lẫn chart đều đặt sell delta level **trên** đường
   VAH, tức ngoài VA: **khớp với mục 4**. Riêng ở g07 mức đó nằm sát mép VAH. Khi đếm, vẫn ghi riêng hai nhóm
   (trên VAH / dưới VAH).
10. **POC nào là nam châm, POC nào là vùng đẩy lùi?** Hai ý hay bị trộn:
    - POC của profile **đang hình thành / đang cân bằng** = **nam châm**: giá giằng co quanh đó → không đánh ở đó
      (g02, mục 5 ở trên). Có thể dùng nó làm **mục tiêu**.
    - POC của **vùng cũ mà giá đã thoát ra** = **vùng đẩy lùi** (Bài 1, mục 3). Quy trình của học viên ở Bài 7 chọn
      POC hôm trước là đang dùng ý này.

**Ảnh**
- [day01_0900_profile-theo-vung.jpg](images/day01_0900_profile-theo-vung.jpg): mỗi vùng đi ngang một profile. Giá phá lên
  khỏi vùng dưới, đường cam là POC của vùng đó, ô cam là chỗ chờ giá hồi về.
- [day02_0340_ve-profile-theo-vung.jpg](images/day02_0340_ve-profile-theo-vung.jpg): profile khoanh theo **cả vùng đi
  ngang**, không cắt ở vạch giờ đỏ.
- [day04_0500_loc-delta-level.jpg](images/day04_0500_loc-delta-level.jpg): VAH là một vùng rộng (khung vàng lớn).
  Các vạch đỏ là delta level đã lọc, hẹp hơn nhiều.
- [day03_0600_balance-vs-swing.jpg](images/day03_0600_balance-vs-swing.jpg): vùng cân bằng và level hai rìa.
- [day03_0520_vwap.jpg](images/day03_0520_vwap.jpg): đường vàng là VWAP. Giá gãy xuống dưới VWAP thì đi một mạch.
- [g01_0205_pb-framework-ve.jpg](images/g01_0205_pb-framework-ve.jpg) (vẽ tay): ô vuông nhỏ dưới trái là điểm neo nhịp
  lên, mũi tên kéo lên rồi kéo ngang sang phải phủ cả vùng đi ngang. Bên phải là nhịp xuống, neo ở đỉnh (ô vuông trên).
- [g01_0300_p-shape-tren-chart.jpg](images/g01_0300_p-shape-tren-chart.jpg): profile kéo từ đáy nhịp (khung dưới) lên
  đỉnh (khung trên) rồi kéo sang phải. Khối lượng dồn ở trên thành hình P, phần thân nhịp đi lên mỏng.
- [g02_0115_vah-delta-level-ve.jpg](images/g02_0115_vah-delta-level-ve.jpg) (vẽ tay): VA 68% quanh POC ("fair value",
  giá hợp lý). Giá giằng co quanh POC, lên vùng VAH (khung đỏ trên) chạm **sell delta level** (vạch đỏ ngang) rồi quay về.
- [g02_0230_vah-delta-level-lenh.jpg](images/g02_0230_vah-delta-level-lenh.jpg) (NQ): vạch đỏ ~24.140 là sell delta level.
  Tại đó bong bóng mua **117** bị chặn. Lệnh sell: stop 113 tick (~28 điểm), mục tiêu 342 tick (~85 điểm), R:R ≈ 3.
  Đây là một ví dụ chọn sẵn, không phải thống kê.
- [g07_0055_swing-profile-delta-level.jpg](images/g07_0055_swing-profile-delta-level.jpg) (NQ): profile kéo từ đỉnh tới
  đáy nhịp xuống, kéo sang phải. Khung đỏ là sell delta level ở vùng VAH. Giá chạm khung **hai lần**: lần đầu vọt xuyên
  lên trên khung rồi mới rơi, lần hai (bên phải) là chỗ vào lệnh. Lần đầu mà đặt limit ngay mức thì đã bị quét stop
  sát. Đây là lý do cần điểm kích hoạt, không treo lệnh chờ ở mức.

**Săn bằng chứng (NQ)**
- Mức 1: chọn 1 swing NQ trên M5, kéo profile từ đáy tới đỉnh của swing, đánh dấu delta level lớn nhất. Ghi giá.
- Mức 2: với 20 swing, đếm số lần giá quay lại test mức đó mà bật lại ≥ 1R (Bài 0).
- Mức 3: tìm 1 ca giá cắt qua delta level như không có gì. Ở chiều ngược lại có big trade đối nghịch không?

**Săn bằng chứng thêm cho mục 7–10 (NQ)**
- Mức 1: một nhịp lên M5, neo đáy → đỉnh nổi bật (định nghĩa ở Bài 0, mục 6), kéo sang phải. Chụp lúc swing vừa xong
  và sau 2 giờ, ghi VAH/POC/VAL ở hai thời điểm để thấy mức trôi bao nhiêu.
- Mức 2:
  - 20 swing xuống: chốt sell delta level lớn nhất ở nửa trên profile **lúc swing kết thúc**, ghi nó nằm **trên hay
    dưới** đường VAH. Đếm số lần giá hồi lên chạm và đi ≥ 1R trước khi vượt mức ≥ 1R. Làm cho cả swing lớn và swing
    trung gian, so tỉ lệ theo từng nhóm.
  - POC đang hình thành của profile RTH (sau 1 giờ đầu phiên): một "lần chạm" chỉ tính khi giá đã **rời POC ≥ 1R**
    rồi quay lại. Chốt giá POC tại lúc chạm. Lấy 20 lần như vậy, và 20 lần chạm VAH/VAL theo cùng cách. Đếm bao nhiêu
    lần giá đi tiếp ≥ 1R, bao nhiêu lần quay ngược ≥ 1R. Đây là bài kiểm tra câu "không đánh ở POC".
- Mức 3: một ca sau khi kéo sang phải, delta level lớn nhất nhảy sang mức khác. Giá tôn trọng mức cũ hay mức mới?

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

**Săn bằng chứng (NQ)** — cần làm Bài 0, mục 2 (ngưỡng big trade) trước.
- Mức 1: trên NQ M1, tìm 1 ca **phe bán ra tay ở đáy mà giá không xuống**, sau đó phe mua thắng. Ghi giá, khối lượng
  và thứ tự các bong bóng như cách đọc ảnh ở trên, kể cả nhịp test lại nếu có.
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
| **Đánh ngược ở rìa range** (Pavlovic, g06) | Vùng cân bằng rõ, giá chạm VAH (hoặc VAL) | Phe mua đánh market mạnh cố đẩy ra ngoài VAH → giá **giao dịch xuống dưới cụm big trade mua đó** → sell. Theo điểm kích hoạt chung thì vẫn cần vế 2: big trade bán trong thân nến. Pavlovic coi vế này chỉ là "điểm cộng" | Mục tiêu VAL hoặc đáy range, xa hơn bootcamp (Bài 7 mục 1 nhắm POC). Stop: trên ảnh g06 đặt ngay trên bong bóng bán, sát đỉnh. "80% thời gian thị trường đi ngang" là lời người làm video, không có nguồn. Suy luận, chưa đo: ngày phá vùng stacked (Bài 2, mục 6) dễ là ngày mô hình này thua |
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
- [g06_0015_range-fade-ve.jpg](images/g06_0015_range-fade-ve.jpg) (vẽ tay): khung đỏ trên là "từ chối VAH", khung xanh
  dưới là "từ chối VAL", giá đánh qua lại giữa hai rìa.
- [g06_0145_range-fade-lenh.jpg](images/g06_0145_range-fade-lenh.jpg) (NQ, nến 15 giây): trên VAH có bong bóng mua **132**
  cố đẩy giá ra, ngay sau đó bán **111** và **63**. Lệnh sell khớp dưới cụm mua, stop ngay trên bong bóng bán 111
  (sát đỉnh): stop 325 $, chốt lời 1.170 $ (R:R ≈ 3,6).
- [day05_0450_reload-trend-model.jpg](images/day05_0450_reload-trend-model.jpg), [day03_1020_stair-model.jpg](images/day03_1020_stair-model.jpg),
  [day03_1110_gap-model.jpg](images/day03_1110_gap-model.jpg), [day06_0200_best-effort-algo.jpg](images/day06_0200_best-effort-algo.jpg),
  [day08_0100_volume-vs-price-volume.jpg](images/day08_0100_volume-vs-price-volume.jpg).

**Săn bằng chứng (NQ)**
- Mức 1: tìm 1 ca **locked value** trên NQ M5 ở VAH hoặc VAL hôm trước. Ghi bias, zone, nến(s) kích hoạt, R thật.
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
4. **Phần 2 (Bài 8, 9) chưa nằm trong quy trình dưới đây.** Chỉ thêm vào sau khi Mức 2 của bài đó cho kết quả tốt.
5. **Hai cách giao dịch:** theo mô hình khách quan (thuật toán vẽ vùng sẵn), hoặc đọc trận đấu lệnh theo cảm nhận như
   Fabio. Chưa có thuật toán đó thì **locked value** (Bài 6) là mô hình gần khách quan nhất để bắt đầu.

**Quy trình của học viên cho 2026 (tham khảo, khung M5):**
1. **Bias:** VA ngày dịch lên hay xuống, vị trí giá trên composition, chiều đi dài hạn.
2. **Zone:** bias tăng thì dùng **POC và VAL hôm trước**. Học viên tự backtest thấy hai mức này cho kết quả cao, còn
   VAH "chỉ ~30%" (không nói rõ 30% của cái gì), nên VAH dùng để đánh ngược về POC/VAL.
   Lưu ý: nghe thì **trái** với Bài 4, mục 5, nhưng đây là POC **hôm trước** (vùng cũ), không phải POC đang hình thành.
   Xem Bài 4, mục 10. Vẫn phải tự đo.
   Thu hẹp zone bằng delta level.
3. **Timing:** điểm kích hoạt của Bài 6 → vào lúc đóng nến, stop dưới đáy, nhắm lên.

**Ảnh**
- [day08_0500_model-2026.jpg](images/day08_0500_model-2026.jpg): toàn bộ quy trình 3 bước trên một hình.
- [day07_0640_important-points.jpg](images/day07_0640_important-points.jpg): 4 điểm kỷ luật.

**Săn bằng chứng (NQ)**
- Mức 1: nhật ký 5 phiên liền. Trước phiên ghi bias + 2 zone. Trong phiên chỉ vào khi có điểm kích hoạt.
- Mức 2: gom đủ **30 lệnh** (không tính theo số phiên). Tách hai nhóm: bias đối xứng và không đối xứng. So **R trung bình
  mỗi lệnh** của từng nhóm.
- Mức 3: tìm 1 phiên bỏ quy trình mà kết quả lại tốt hơn. Ghi lý do, rồi kiểm tra lý do đó có lặp lại ở ≥ 5 phiên khác không.

---

# Phần 2 — Công cụ thêm từ video hướng dẫn của Pavlovic

Hai bài dưới đây **không có trong bootcamp**. Học sau Bài 1–7, và chỉ đưa vào quy trình khi Mức 2 cho kết quả tốt.

## Bài 8 — CVD divergence: thêm một lớp xác nhận tại zone

**Mục tiêu:** dùng phân kỳ CVD như **một bằng chứng phụ** cho thấy phe chủ động đang bị hấp thụ, ở một zone đã có sẵn.

**Kiến thức**
1. **CVD là gì.** Cộng dồn delta (buy market − sell market) qua từng nến. Video gọi là "thằng to đạp ga bao nhiêu",
   nhưng CVD tính **mọi người** đánh market, không riêng tổ chức. Muốn thấy riêng thằng to thì vẫn là big trade.
2. **Phân kỳ ở đỉnh:** CVD lên **cao hơn** đỉnh cũ, giá **không vượt** đỉnh cũ → phe mua bỏ nhiều tiền mà không được
   giá thưởng → bị hấp thụ, phe bán vẫn cầm trịch. Ở đáy thì ngược lại. Đây chính là câu hỏi của Bài 5, chỉ là nhìn trên
   đường cộng dồn thay vì từng bong bóng.
3. **Chỉ dùng ở zone đã chọn sẵn:** VWAP, VAH/VAL hôm qua (g03 chỉ nêu hai loại này). Pavlovic nói: "đừng xả súng
   khắp thị trường, luôn ghép với thứ khác". Đứng một mình, phân kỳ là **bắt ngược xu hướng**. Suy luận, chưa đo: ngày
   xu hướng mạnh có thể có nhiều phân kỳ liên tiếp mà giá vẫn đi tiếp (Mức 3 kiểm tra điều này).
4. **Luật của video (g03):** giá hồi lên VWAP + có phân kỳ → chờ absorption → sell. Stop trên chỗ absorption.
   Mục tiêu: nơi phe mua từng kiểm soát. Vế "vào lệnh" vẫn theo điểm kích hoạt hai vế ở Bài 6.
5. **Cần chốt trước khi đếm** (video không nói): khung nến; CVD reset theo phiên hay không (Bài 0, mục 6); "đỉnh cũ"
   cách tối đa bao nhiêu nến; giá "không vượt" tính theo râu hay giá đóng.

**Ảnh**
- [g03_0040_cvd-divergence-ve.jpg](images/g03_0040_cvd-divergence-ve.jpg) (vẽ tay): trên là giá, dưới là CVD. Vòng tròn là
  đỉnh cũ. Đỉnh sau của giá **thấp hơn** (nét cam dốc xuống), đỉnh sau của CVD **cao hơn** (nét cam dốc lên) → giá rơi.
- [g03_0145_cvd-divergence-chart.jpg](images/g03_0145_cvd-divergence-chart.jpg) (NQ): đường vàng là VWAP. Nét chéo trên
  giá dốc xuống, nét chéo trên CVD (panel dưới) dốc lên: giá hồi về VWAP thấp hơn đỉnh trước, CVD lại cao hơn.

**Săn bằng chứng (NQ)**
- Mức 1: một ca tại VWAP hoặc VAH/VAL hôm trước có phân kỳ. Ghi giá hai đỉnh và CVD hai đỉnh.
- Mức 2: **mỗi nhóm 30 phân kỳ** theo định nghĩa đã chốt. Hai nhóm: **tại zone** (cách VWAP hoặc VAH/VAL hôm trước ≤ 1R)
  và **không tại zone**. Đếm số ca giá đi ≥ 1R theo hướng phân kỳ trước khi vượt đỉnh ≥ 1R. Nhóm tại zone phải tốt hơn
  rõ thì câu "luôn ghép với thứ khác" mới có số đỡ.
- Mức 3: một ngày xu hướng có ≥ 3 phân kỳ liên tiếp đều thua. Bias hôm đó (Bài 2) nói gì?

---

## Bài 9 — IVB: phá vùng 30 phút đầu, nhắm protection level

**Mục tiêu:** có một mô hình cho **giờ mở cửa**, lúc chưa đủ dữ liệu trong ngày để vẽ profile.

**Kiến thức**
1. **Opening range:** đỉnh và đáy của 30 phút đầu phiên Mỹ. Với NQ: **21:30–22:00 giờ VN mùa đông**, 20:30–21:00 mùa hè.
2. **Chờ phá thật, không phá hỏng.** Phá thật = có **momentum** (đà): một phe vào market dồn dập, nến phá đi dứt khoát.
   Video không cho số. Đề xuất để đo: nến M5 **đóng ngoài** mép range, có ≥ 1 big trade cùng hướng trong thân.
   Cú phá thiếu điều kiện này rồi bị kéo vào lại là failed auction (Bài 6).
3. **Chờ retest (giá quay lại test mép vừa phá).** Phe ngược chiều cố kéo giá vào lại range và **bị hấp thụ**: big
   trade của họ xuất hiện nhưng nến đóng ở phía bên kia cụm đó. Pavlovic chờ giá test lại cụm đó và "lật" rồi mới vào.
   Chữ "lật" không được định nghĩa: dùng vế hai của điểm kích hoạt Bài 6.
4. **Stop** phía bên kia cụm bị hấp thụ. **Mục tiêu = protection level**: lấy chiều cao opening range, đo 62% từ mép
   bị phá ra phía ngoài. Video chỉ nói "kéo công cụ price projection từ high tới low rồi lấy 62%", không nói rõ cách
   neo. Cách trên là cách hiểu hợp lý nhất, **chưa chắc**: kiểm tra trên vài ngày rồi chốt.
5. **Về các lời "đã kiểm định" trong video:**
   - Backtest thuật toán 5 năm là của **bản đơn giản** (long khi phá trên M5), không phải bản retest + absorption được dạy.
   - Anh ấy còn nói tự backtest tay 3 năm và 1 năm công khai trên mô hình này, đều có lãi.
   - Không có số lệnh, phí, mức sụt vốn, không nêu tên "research papers", và phần này đi kèm lời mời tải tài liệu. Coi là **lời người làm video, chưa kiểm chứng**. "Mức được chạm với xác suất rất cao"
   cũng chưa nói lên lợi thế nếu stop xa hơn mục tiêu.

**Ảnh**
- [g04_0025_ivb-ve.jpg](images/g04_0025_ivb-ve.jpg) (vẽ tay): vạch xanh là 9:30. Hai đường cam giữa là đỉnh/đáy 30 phút
  đầu. Hai ca: phá lên, quay về test mép trên (vòng tròn) rồi đi tiếp tới đường cam trên cùng; phá xuống thì ngược lại.
- [g04_0130_ivb-protection-lenh.jpg](images/g04_0130_ivb-protection-lenh.jpg) (NQ): đường "IVB" là đáy range, đường
  "Protection" ở dưới. Giá phá xuống, hồi lên gần đáy range (khung trắng quanh big trade mua) rồi bị đẩy lại. Lệnh sell:
  stop 300 $, chốt lời 2.685 $ đặt ở protection level.

**Săn bằng chứng (NQ)**
- Mức 1: đánh dấu đỉnh/đáy 30 phút đầu và mức 62% cho 5 phiên liền.
- Mức 2: 40–60 phiên, đếm riêng ba thứ:
  1. Bao nhiêu phiên có phá thật (định nghĩa mục 2).
  2. Trong đó bao nhiêu phiên có retest.
  3. Từ điểm vào sau retest, giá chạm mức 62% trước hay chạm **stop** (đặt như mục 4) trước. Ghi R thật mỗi lệnh.
  Con số thứ 3 là bài kiểm tra câu "xác suất rất cao".
- Mức 3: một phiên phá một đầu, hỏng, rồi phá đầu kia. Cú phá đầu có đủ tiêu chí momentum không?

---

## Ghi nhớ khi dùng giáo án này
- Mọi con số (75%, 30%, 60–75 hợp đồng, range 40; của Pavlovic: 80% đi ngang, 62%, backtest 5 năm và backtest tay 3 + 1 năm) đều là **lời
  người dạy**, chưa được kiểm chứng. Chưa qua Mức 2 thì không dùng làm luật vào lệnh.
- Ví dụ lệnh trong video (R:R 3, 3,6…) là ca **chọn sẵn** để minh hoạ, không phải thống kê.
- Ảnh trong thư mục [images/](images/) là khung hình cắt từ video. Tên file cho biết **video nào và phút nào** (`dayNN` = bootcamp, `gNN` = video hướng dẫn),
  muốn xem lại đoạn nào thì mở đúng mốc đó.
