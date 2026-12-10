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

> Lệnh thua nào nhìn riêng cũng có vẻ "biết trước được". Chỉ khi đặt cạnh lệnh thắng mới biết đó là lỗi thật hay chỉ là xui. Qua 3 vòng, Fable nêu hơn 20 ý tưởng nhưng chỉ **2 ý** sống sót qua bước 5.

## 2. Hai lỗi thật đã sửa được (đã nhận vào bot)

| Lỗi | Thấy ở | Luật sửa | Kết quả trên TRAIN |
|---|---|---|---|
| **Cản tàu:** buy khi giá đang rơi một mạch (hoặc sell khi đang tăng), nến tín hiệu chỉ là một nến nghỉ nhỏ | 8/30 SL vòng 0, ví dụ [11-05 04:04](rounds/vong0/sl/2026-11-05_0404_buy.png), [09-24 13:47](rounds/vong0/sl/2026-09-24_1347_buy.png) | Chưa có **nến đóng cửa** vượt đỉnh/đáy gần nhất (cấu trúc M1 chưa gãy) thì không vào ngược đà | Loại 21 SL, loại nhầm 6 TP. 50 lệnh +0,125R → 26 lệnh +0,633R |
| **Chỉ thấy phe thắng, không thấy phe thua:** tín hiệu thứ hai chỉ là một dải stacked mới cùng phía (chuỗi mức giá lệch hẳn về một bên), không có hấp thụ, kiệt sức hay stop hunt | 5/11 SL vòng 1, ví dụ [10-05 07:57](rounds/vong1/sl/2026-10-05_0757_buy.png), [10-09 04:36](rounds/vong1/sl/2026-10-09_0436_buy.png) | Stacked mới phải đi kèm dấu hiệu một phe bị kẹt hoặc bị hấp thụ | Loại 5 SL, loại nhầm 1 TP. 26 lệnh → 20 lệnh +0,984R |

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

## 5. Giới hạn cần nhớ

- Mọi con số ở trên đo trên **chính dữ liệu đã dùng để mổ và sửa**, nên đẹp hơn thật. Bản cuối chỉ còn 20 lệnh trong 38 ngày, mẫu rất mỏng.
- Bộ dữ liệu TEST (09/11 → 02/12) đã được nhìn một lần trước giai đoạn này. Muốn kiểm tra mù thật phải dùng dữ liệu NQ mới, từ 03/12 trở đi, chưa ai xem.
