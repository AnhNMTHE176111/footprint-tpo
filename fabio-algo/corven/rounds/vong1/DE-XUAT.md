# Vòng 1 — đề xuất sửa đổi (Fable, 2026-12-10)

> Theo SPEC-V2 mục 8. Chỉ dùng dữ liệu, tín hiệu, chart **< 2026-11-07**. Fable **không chạy mô phỏng lời lỗ**; mọi con số dưới đây là **đếm trên 50 lệnh vòng 0** ([trades.csv](../vong0/trades.csv)) và 75 ứng viên vòng 0, tức là **ước lượng**. Mô phỏng thật của Opus có thể khác vì luật một lệnh một lúc và khoá mốc.

## Kết luận

- **Một đề xuất đạt đủ 2a–2c:** "Không vào khi cấu trúc M1 còn ngược hướng lệnh" (không cản tàu).
- **Không có đề xuất thứ hai.** Luật "vùng đã bị nến đóng xuyên" đã viết ra, đếm thử thì hỏng, bỏ hẳn (mục 3).
- **Không bỏ lệnh đánh ngược theo nhãn** (mục 4): trái nguồn Fabio.
- **Rủi ro lớn nhất:** sau sửa đổi, TRAIN ước lượng còn **23–37 lệnh**. Nếu mô phỏng ra < 30 lệnh thì theo mục 8.3 **không nhận**, giữ vòng 0, và theo mục 8.5 **dừng**.

## 1. Đề xuất duy nhất — Không vào khi cấu trúc M1 còn ngược hướng lệnh

### Luật (đủ để cài)

Hướng cấu trúc M1 lấy nguyên SPEC-SETUP-NQ luật 2–4 (`nq_setup.Machine._structure`), tính một lần trên cả dãy `G`, từ nến đầu file, không ngắt theo phiên:

```
d = 0; ph = []; pl = []                      # ph/pl: đỉnh/đáy cấu trúc (giá)
với mỗi nến i của G (i tăng dần):
    nếu i >= 2:
        j = i - 1; moi = False
        nếu High[j] > High[j-1] và High[j] >= High[i]:  ph.append(High[j]); moi = True
        nếu Low[j]  < Low[j-1]  và Low[j]  <= Low[i]:   pl.append(Low[j]);  moi = True
        nếu moi và len(ph) >= 2 và len(pl) >= 2:
            nếu ph[-1] > ph[-2] và pl[-1] > pl[-2]:   d = +1
            ngược lại nếu ph[-1] < ph[-2] và pl[-1] < pl[-2]: d = -1
        nếu ph và Close[i] > ph[-1]:        d = +1     # nến ĐÓNG trên đỉnh gần nhất
        ngược lại nếu pl và Close[i] < pl[-1]: d = -1  # nến ĐÓNG dưới đáy gần nhất
    dir[i] = d

extra("cau_truc_m1", fn):  fn(c, day, cand, zone) = (dir[cand['i']] != -cand['side'])
```

- Giữ lệnh khi `dir[i]` cùng hướng lệnh hoặc bằng 0; **loại khi `dir[i] == −s`**. Áp cho **mọi lệnh** (thuận lẫn đánh ngược, mọi loại mốc), không phụ thuộc mốc.
- Không nhìn tương lai: `dir[i]` chỉ dùng nến ≤ i (đỉnh/đáy tại `i−1` được xác nhận bằng chính nến i đã đóng). Opus thêm test cắt dãy tại một nến bất kỳ, `dir` trước đó không đổi.
- Gợi ý cài: tính `dir` một lần, lưu vào `c` (vd `c.dir_m1`); test so với `nq_setup.Machine._structure` trên cùng dãy nến.

### Con số và nguồn của con số

Không có số mới. Đỉnh/đáy "một nến mỗi bên" và "tính bằng nến đóng cửa" là số đã chốt trong SPEC-SETUP-NQ luật 2–3 từ lời CORVEN: "Chỉ cần một cái nến thôi", "Chỉ cần nhỏ thôi, gần nhất thôi" (THU-THAP-2 A11), "phải nến đóng cửa chứ… Không dùng râu nến" (A14). Không có ngưỡng nào để quét.

### Nguồn cơ chế (2b)

- CORVEN, [CORVEN_TONG_HOP.md](../../../../data-export/messages-with-pro-trader/CORVEN_TONG_HOP.md): "2.2 Follow theo Orderflow (**không cản tàu**) - khi follow phải để ý momentum".
- CORVEN, [THU-THAP-2-meet-chart.md](../../../../benzo-trader/research/nq_setup_2026-11-26/THU-THAP-2-meet-chart.md): A19 "cấu trúc đang còn giảm — ít nhất phải phá qua cái đỉnh này thì cấu trúc mới gãy"; A20 "Cấu trúc bị gãy rồi thì không theo được". SPEC-SETUP-NQ mục F-8 đã mã hoá "không cản tàu" = cùng hướng cấu trúc (luật 12, 13).
- Fabio, [GIAO-AN.md](../../../../video-notes/fabio-bootcamp/GIAO-AN.md) Bài 6, đoạn "Kết hợp giá với volume": "cùng một tín hiệu bán ở VAH, nhưng setup tốt hơn hẳn khi giá **đã phá xuống dưới vùng cầu gần nhất** rồi mới hồi lên. Nếu chưa phá thì mình đang short ngược xu hướng tăng. […] có tín hiệu volume mà giá không xác nhận thì chưa đủ mạnh."
- Đây cũng là **lỗi mã hoá của vòng 0**: SPEC-V2 lấy Tầng D, E của SPEC-SETUP-NQ nhưng bỏ Tầng A (cấu trúc), nên không còn luật nào thực thi "không cản tàu".

Điểm chưa chắc, ghi thẳng: trong SPEC-SETUP-NQ, lệnh Fail Break ở cạnh range M1 **không** bị đòi cùng hướng cấu trúc (CORVEN đánh cả hai cạnh range). Mốc ở đây là VAH/POC/VAL nhiều ngày, không phải cạnh range M1, nên đề xuất áp cho mọi lệnh; người học nên hỏi lại CORVEN nếu có dịp.

### Nhóm lỗi trên chart (2a)

Nhóm "cản tàu" của Opus, 8 lệnh SL. Fable tự xem 6 ảnh, cả 6 cùng một hình: giá đang chạy một chiều vào vùng, nến tín hiệu chỉ là một nến nhỏ ngược chiều, **không đóng vượt đỉnh/đáy gần nhất** của nhịp đang chạy.

- [09-24 13:47 buy](../vong0/sl/2026-09-24_1347_buy.png): nến đỏ dài 13:43 rơi từ 30708 xuống 30680; nến tín hiệu xanh đóng ~30688, chưa lấy lại nửa nến đỏ.
- [10-08 12:45 buy](../vong0/sl/2026-10-08_1245_buy.png): nến đỏ 12:42 rơi 31235 → 31200; nến tín hiệu là nến xanh rất nhỏ ngay dưới mốc 31195.
- [10-29 07:42 buy](../vong0/sl/2026-10-29_0742_buy.png): chuỗi đỉnh thấp dần từ 29712; nến tín hiệu đóng ~29658, dưới đỉnh gần nhất ~29675.
- [11-05 04:04 buy](../vong0/sl/2026-11-05_0404_buy.png): nến đỏ 04:01 rơi 28372 → 28336; nến tín hiệu nằm lọt trong thân nến đỏ đó.
- [10-01 05:15 sell](../vong0/sl/2026-10-01_0515_sell.png): tăng liền 30800 → 30885; nến tín hiệu đỏ nhỏ, chưa đóng dưới đáy nào.
- [10-21 07:08 sell](../vong0/sl/2026-10-21_0708_sell.png): tăng liền 29730 → 29872; nến tín hiệu đỏ đóng ~29850, trên đáy gần nhất.

Đếm bằng công thức: cả **8/8** lệnh nhóm "cản tàu" và **5/5** lệnh nhóm "lao tới vùng dễ" đều có cấu trúc ngược hướng lệnh tại nến tín hiệu.

### Lệnh dự kiến bị loại (ước lượng trên 50 lệnh vòng 0, giờ New York lúc vào)

**SL bị loại: 21**

| Nhóm lỗi của Opus | Lệnh |
|---|---|
| Cản tàu (8/8) | 09-24 13:47 buy · 10-01 05:15 sell · 10-05 14:59 sell · 10-08 12:45 buy · 10-21 07:08 sell · 10-21 15:19 sell · 10-29 07:42 buy · 11-05 04:04 buy |
| Lao tới vùng dễ (5/5) | 09-28 03:46 buy · 10-01 14:03 buy · 10-16 06:01 buy · 11-04 14:11 sell · 11-05 04:46 sell |
| Giữa biên giằng co (3/8) | 09-30 04:12 buy · 10-08 04:43 buy · 10-26 03:50 buy |
| Vùng đã gãy (2/4) | 09-30 07:13 buy · 10-21 06:22 sell |
| Khác (3) | 10-08 09:13 sell · 11-02 03:03 sell · 10-26 04:04 buy |

**TP bị loại: 6** (Fable đã xem cả 6 ảnh)

- [09-22 06:45 sell](../vong0/tp/2026-09-22_0645_sell.png) · [09-29 04:24 sell](../vong0/tp/2026-09-29_0424_sell.png) · [10-01 07:28 buy](../vong0/tp/2026-10-01_0728_buy.png) · [10-21 05:37 sell](../vong0/tp/2026-10-21_0537_sell.png) · [10-23 06:38 sell](../vong0/tp/2026-10-23_0638_sell.png) · [11-02 10:31 sell](../vong0/tp/2026-11-02_1031_sell.png)
- Ca đáng chú ý: 11-02 10:31 có nến đỏ rất dài nuốt cả đỉnh nhưng **chưa đóng dưới đáy cấu trúc gần nhất**, nên vẫn bị loại. Đây là cái giá của luật, không sửa số để cứu.

**Đối chiếu điều kiện nhận (mục 8.3), ước lượng:**

| | Lệnh bị loại | TP / SL | R/lệnh |
|---|---|---|---|
| Nửa đầu (< 10-13) | 13 | 3 / 10 | −0,364 |
| Nửa sau | 14 | 3 / 11 | −0,401 |
| Cả TRAIN | 27 | 6 / 21 | −0,383 |

- Âm cả hai nửa: đạt. TP bị loại (6) < SL bị loại (21): đạt.
- **Còn ≥ 30 lệnh: chưa chắc.** Trong 50 lệnh vòng 0 còn 23 (13 TP / 9 SL / 1 TIME). Trong 75 ứng viên vòng 0 còn 37 qua luật (15 ngày có ứng viên), nên số lệnh thật nằm trong khoảng 23–37. Chỉ mô phỏng mới biết.
- Trong 19 lệnh đánh ngược, luật này loại 11 SL và 1 TP; còn lại 3 TP / 4 SL.

## 2. Việc Opus làm

1. Cài `cau_truc_m1` như trên, thêm vào `ROUND_RULES[1]`, viết test (khớp `_structure`, không nhìn trước), chạy TRAIN vòng 1. Tính **1 biến thể** (tổng đã dùng 3/8).
2. Nhận hay bỏ theo đúng mục 8.3; R/lệnh TRAIN thấp hơn vòng 0 thì hoàn lại (mục 8.5). Ghi nhật ký mục 11 dù giữ hay bỏ.
3. Nếu còn < 30 lệnh: **không nhận, không chỉnh luật để cứu số lệnh**, giữ vòng 0 và dừng tối ưu.

## 3. Đã viết ra rồi bỏ — "vùng đã bị nến đóng xuyên trong 33 nến trước"

- Luật đã viết trước khi đếm: buy bị loại nếu `min(Close[i−32 … i]) < L − Z` (sell: `max(Close) > L + Z`). Cửa sổ lấy từ 2.5c + `W`. Nguồn: CORVEN "giá không được phép test quá sâu"; SPEC-SETUP-NQ luật 7d-1, 7e.
- Đếm trên 50 lệnh: loại 27 lệnh, **13 TP / 14 SL, R/lệnh +0,39**. Luật không tách được lệnh thua; nhiều lệnh thắng cũng có giá vừa đi xuyên vùng rồi quay lại.
- Theo 2c: **bỏ hẳn**, không chỉnh cửa sổ thử lại. Nhóm "vùng đã gãy" chỉ có 4 SL nên cũng không đạt 2a. Chưa mô phỏng nên không tính vào 8 biến thể; Opus ghi một dòng "chỉ đếm" vào nhật ký.

## 4. Vì sao không bỏ lệnh đánh ngược theo nhãn

- Fabio dạy đánh ngược ở rìa như một mô hình chính: Bài 3 mục 2 "D (cân bằng): đánh ngược ở hai rìa (VAH, VAL), nhắm về giữa"; Bài 7 mục 1 "ở hai rìa range thấy rõ phe bị kẹt thì có thể đánh ngược, nhắm về POC"; quy trình 2026 mục 2 "VAH dùng để đánh ngược về POC/VAL" ngay cả khi bias tăng. Bỏ cả nhóm là trái nguồn.
- Chỉ giữ ngày Cân bằng, bỏ ngày Tăng/Giảm thì có một phần lý do nguồn (Bài 2), nhưng lại trái câu quy trình 2026 ở trên, và trên chart lỗi không nằm ở nhãn ngày: ngày Cân bằng thua 6/7 lệnh cũng vì đỡ một nhịp đang chạy (09-30, 10-26, 10-29).
- Cơ chế thấy trên chart là "cấu trúc M1 chưa gãy", đã nằm trong đề xuất ở mục 1. Không thêm luật theo nhãn thuận/ngược.

## 5. Giới hạn cần đọc kèm

- Các số ở mục 1 tính trên chính 50 lệnh đã dùng để mổ, nên **chắc chắn đẹp hơn thật**. Không phải bằng chứng lợi thế.
- TRAIN sau sửa đổi còn khoảng 0,6–1,0 lệnh/ngày ⇒ TEST 16 ngày dự kiến 10–16 lệnh, gần như chắc rơi vào "không đủ mẫu để kết luận" (mục 9).
- Script đếm của Fable (không mô phỏng, chỉ gọi `scan`): `cnt.py`, `cnt2.py` trong thư mục tạm của phiên; nếu cần Opus tự đếm lại bằng giả mã trên.
