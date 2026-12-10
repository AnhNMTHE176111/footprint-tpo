# Học từ lệnh SL — cách sửa sai sau mỗi lần thua

Tổng hợp từ 4 vòng mổ SL của bot "zone Fabio + xác nhận footprint CORVEN" trên NQ M1. Dữ liệu TRAIN là 16/09 → 06/11/2026. Ảnh chart nằm trong `rounds/vong*/sl` và `rounds/vong*/tp`.

## 1. Quy trình 5 bước sau mỗi lệnh SL

1. **Mở chart, kể lại lệnh thua bằng một câu.** Ví dụ: "giá lao xuống VAL, mình buy ở nến nghỉ đầu tiên, giá rơi tiếp".
   - Ghi giá tới vùng thế nào: đi dốc, giằng co, hay đi từ phía sai.
   - Ghi phe nào bị kẹt, phe nào đang thắng.
   - Ghi lệnh đi được bao nhiêu R trước khi SL.
2. **Gom nhóm.** Một lệnh thua đứng riêng là chuyện xui. Phải thấy cùng một kiểu thua ở ít nhất 3–5 lệnh mới gọi là lỗi.
3. **Tìm lý do cơ chế trong lời thầy.** Lỗi phải giải thích được bằng lời CORVEN hoặc Fabio. Nếu chỉ thấy "nhóm này số xấu" thì chưa phải lý do.
4. **Viết luật sửa *trước khi* đếm.** Luật chỉ có một cách viết, một con số lấy từ nguồn. Không thử 5 con số rồi chọn con số đẹp nhất.
5. **Đặt luật lên cả lệnh thắng.** Luật tốt phải loại nhiều lệnh thua hơn hẳn số lệnh thắng nó loại nhầm. Luật đó cũng phải đúng ở cả nửa đầu lẫn nửa sau dữ liệu.

> Lệnh thua nào nhìn riêng cũng có vẻ "biết trước được". Chỉ khi đặt cạnh lệnh thắng mới biết đó là lỗi thật hay chỉ là xui. Qua 5 vòng, Fable nêu gần 40 ý tưởng nhưng chỉ **4 ý** sống sót qua bước 5.

## 2. Bốn lỗi thật đã sửa được (đã nhận vào bot)

| Lỗi | Thấy ở | Luật sửa | Kết quả trên TRAIN |
|---|---|---|---|
| **Cản tàu:** buy khi giá đang rơi một mạch (hoặc sell khi đang tăng), nến tín hiệu chỉ là một nến nghỉ nhỏ | 8/30 SL vòng 0, ví dụ [11-05 04:04](rounds/vong0/sl/2026-11-05_0404_buy.png), [09-24 13:47](rounds/vong0/sl/2026-09-24_1347_buy.png) | Chưa có **nến đóng cửa** vượt đỉnh/đáy gần nhất (cấu trúc M1 chưa gãy) thì không vào ngược đà | Loại 21 SL, loại nhầm 6 TP. 50 lệnh +0,125R → 26 lệnh +0,633R |
| **Chỉ thấy phe thắng, không thấy phe thua:** tín hiệu thứ hai chỉ là một dải stacked mới cùng phía (chuỗi mức giá lệch hẳn về một bên), không có hấp thụ, kiệt sức hay stop hunt | 5/11 SL vòng 1, ví dụ [10-05 07:57](rounds/vong1/sl/2026-10-05_0757_buy.png), [10-09 04:36](rounds/vong1/sl/2026-10-09_0436_buy.png) | Stacked mới phải đi kèm dấu hiệu một phe bị kẹt hoặc bị hấp thụ | Loại 5 SL, loại nhầm 1 TP. 26 lệnh → 20 lệnh +0,984R |
| **Đánh ngược mà không có kiệt sức** (chỉ có hấp thụ) | 5 SL ở vòng 4, ví dụ [10-23 12:37](rounds/vong2_full/sl/2026-10-23_1237_buy.png), [11-13 14:01](rounds/vong2_full/sl/2026-11-13_1401_sell.png) | Lệnh đánh ngược phải có kiệt sức | Trên toàn bộ 54 ngày: loại 5 SL, loại nhầm 1 TP. 28 lệnh +20,4R → 22 lệnh +23,6R |
| **Bị râu nến quét stop rồi giá chạy đúng hướng** (tháng 11 biên độ gấp đôi, đệm stop 2 điểm quá mỏng) | 3 lệnh, ví dụ [11-19 06:40](rounds/vong4_full/sl/2026-11-19_0640_sell.png), [11-19 14:15](rounds/vong0_full/sl/2026-11-19_1415_buy.png) | Chỉ thoát lỗ khi **nến M1 đóng** qua mức stop, râu thò qua rồi rút về thì giữ | 3 SL thành TP, thêm 1 lệnh thua. 22 lệnh +23,6R → 23 lệnh +31,4R; nửa sau +1,7R → +7,7R |

Hai câu để mang vào trade tay:
- CORVEN: "**Follow theo Orderflow, không cản tàu.** Ít nhất phải phá qua cái đỉnh này thì cấu trúc mới gãy."
- Fabio: setup cần **cả hai vế**, một phe thua (bị kẹt hoặc bị hấp thụ) và một phe thắng. Nến xanh, delta dương, stacked buy chỉ là vế "phe buy đánh mạnh". Câu cần hỏi trước là "**ai đang bị kẹt?**".

## 3. Ý tưởng nghe hay nhưng hỏng khi đặt lên lệnh thắng

| Ý tưởng | Vì sao hỏng |
|---|---|
| Bỏ hết lệnh đánh ngược | Fabio dạy đánh ngược ở rìa là mô hình chính. Bỏ cả nhóm cũng mất các lệnh thắng đẹp, ví dụ [09-29 05:41](rounds/vong2/tp/2026-09-29_0541_buy.png) |
| Không vào khi giá lao tới vùng quá dễ | Lệnh thắng cũng hay lao tới vùng, ví dụ [11-02 10:31](rounds/vong0/tp/2026-11-02_1031_sell.png). Khác biệt nằm ở nến đảo chiều mạnh trong vùng, và luật cấu trúc đã bắt được điều đó |
| Dời stop về hoà vốn khi đạt +1R | Cứu được 2 lệnh thua nhưng giết 2 lệnh thắng 2R, vì giá hay lùi về giá vào rồi mới chạy, ví dụ [10-09 09:02](rounds/vong1/tp/2026-10-09_0902_buy.png). Lỗ thêm khoảng 2R |
| Lấy đích là POC thay cho 2R | POC thường cách giá vào 2,7–15R, không lệnh thắng nào đi tới. Chốt 2R thực tế hơn |
| **Mốc đổi vai:** VAL bị thủng thì sell khi giá hồi lên | Đã chạy thật: thêm 7 lệnh nhưng chỉ 1 TP, 6 SL. Giá chỉ **chọc thủng rồi quay lại**, chưa được **chấp nhận** bên kia vùng, nên vùng vẫn giữ vai cũ. Xem [10-20 13:02](rounds/vong3/sl/2026-10-20_1302_sell.png), [11-05 05:38](rounds/vong3/sl/2026-11-05_0538_sell.png) |

Bài học của dòng cuối: **phá vùng khác với được chấp nhận bên ngoài vùng.** Một hai nến đóng xuyên qua chưa đủ để đổi vai.

## 4. Thói quen nên giữ khi trade tay (chưa thành luật máy vì mới thấy 1–2 lần)

- **Lệnh đánh ngược nên đòi kiệt sức.** Trong lệnh đánh ngược ở vòng 2, có kiệt sức ở đáy thì 3 TP / 1 SL; không có kiệt sức thì 0 TP / 4 SL. CORVEN: "đảo chiều thì cần kiệt sức, với lại quan trọng phải phá được cấu trúc."
- **Vào ở vùng, không đuổi giá đã rời vùng.** [11-03 10:48](rounds/vong2/sl/2026-11-03_1048_buy.png) vào cao hơn mép vùng 15 điểm, nên stop dài 42 điểm. Giá đi được 1,94R rồi quay về SL.
- **Đừng vào lại đúng chỗ lệnh trước vừa chốt lời.** [09-29 05:48](rounds/vong2/sl/2026-09-29_0548_buy.png) vào 7 phút sau lệnh TP ở cùng VAL, lúc nhịp bật đã hết.
- **Giá nằm lì quanh một mốc thì mốc đó chưa có giá trị.** CORVEN: "Khi giá đi ra rồi quay lại test mới chơi được." Ví dụ [10-01 12:44](rounds/vong1/sl/2026-10-01_1244_buy.png).
- **Không mở lệnh vài phút trước 09:30 New York.** [10-23 09:21](rounds/vong2/sl/2026-10-23_0921_buy.png): ý tưởng đúng nhưng nhịp giật lúc mở cửa quét stop trước.

## 5. Vòng 4 — học trên toàn bộ dữ liệu 16/09 → 02/12

- Bản vòng 2 chạy trên 54 ngày: nửa đầu +20,8R, **nửa sau −0,4R**. Luật chọn trên tháng 9–10 gần như hết tác dụng ở tháng 11. Đây là dấu hiệu điển hình của luật khớp quá mức với dữ liệu đã dùng để sửa.
- Luật thêm và giữ lại: **lệnh đánh ngược phải có kiệt sức.** Trong 13 lệnh đánh ngược, có kiệt sức được 4 thắng / 3 thua; chỉ có hấp thụ thì 1 thắng / 5 thua. So [10-21 03:01](rounds/vong2_full/tp/2026-10-21_0301_buy.png) (thắng) với [10-23 12:37](rounds/vong2_full/sl/2026-10-23_1237_buy.png) (thua). Sau luật: 22 lệnh, +23,6R, nửa sau +1,7R, vẫn chỉ quanh hoà vốn.
- **Stop dài bất thường thì bỏ lệnh.** Năm lệnh có stop từ 38 điểm trở lên đều thua, ví dụ [11-24 07:20](rounds/vong2_full/sl/2026-11-24_0720_sell.png) stop 58 điểm. CORVEN: "SL bị xa quá thì thôi." Con số 35–38 điểm là nhìn sau mới thấy, nên chỉ dùng làm thói quen khi trade tay.
- **Biên độ đổi thì mọi thứ đo bằng điểm đều đổi.** Tháng 11 nến M1 dài trung bình 22 điểm so với 12 điểm trước đó, và footprint ra dấu dày hơn khoảng 1,6 lần. Ngày biên độ lớn thì giảm khối lượng hoặc đứng ngoài.
- **Sell ở VAH thì giá phải đi từ dưới lên chạm VAH.** Giá rơi xuyên qua VAH mà vẫn sell bên dưới là đuổi giá, xem [11-24 07:20](rounds/vong2_full/sl/2026-11-24_0720_sell.png).
- **Đừng cố tìm lý do cho từng lệnh thua.** [11-12 12:56](rounds/vong2_full/tp/2026-11-12_1256_sell.png) thắng và [11-13 14:01](rounds/vong2_full/sl/2026-11-13_1401_sell.png) thua có cùng mốc, cùng tín hiệu, cùng kiểu giá chạy trước đó.

## 6. Vòng 5 — vì sao nửa sau (23/10 → 02/12) thua nhiều

- **Thị trường đổi tính:** nến M1 dài gấp đôi (12 → 22 điểm), vùng rộng hơn, footprint ra dấu kiệt sức dày hơn khoảng 1,6 lần. Tín hiệu dễ đạt hơn nên nhiều tín hiệu giả hơn.
- **Ở bản chưa lọc, phần thua gần như nằm hết ở lệnh đánh ngược** (23 lệnh, −8,8R). Các luật vòng 1, 2, 4 đã tránh được 14/18 SL mới của tháng 11, ví dụ [11-16 07:24](rounds/vong0_full/sl/2026-11-16_0724_buy.png): buy sau khi giá rơi 200 điểm một mạch.
- **Râu chọc qua stop khác với nến đóng qua stop.** Đây là luật vòng 5. Nhưng đừng tin tuyệt đối: trên 48 lệnh thua của bản chưa lọc, chờ nến đóng chỉ cứu được 5 lệnh, còn 43 lệnh lỗ nặng hơn, có lệnh mất 3,3R. Chờ nến đóng chỉ có lợi khi lệnh vốn đã đúng hướng. Khi trade thật vẫn phải có **stop cứng dự phòng**.
- **Nới stop thêm vài điểm không miễn phí:** stop dài hơn thì đích 2R cũng xa hơn.
- **Chạm vùng mà giá lì là vùng yếu.** [11-30 09:01](rounds/vong0_full/sl/2026-11-30_0901_sell.png): không stop nào cứu được, chỉ có thoát sớm bằng tay.

## 7. Giới hạn cần nhớ

- Mọi con số ở trên đo trên **chính dữ liệu đã dùng để mổ và sửa**, nên đẹp hơn thật. Bản cuối (vòng 5) chỉ có 23 lệnh trong 54 ngày, mẫu rất mỏng.
- Toàn bộ dữ liệu tới 02/12 đã dùng để học. Kiểm tra mù thật chỉ có trên dữ liệu NQ mới, từ 03/12 trở đi, chưa ai xem.
