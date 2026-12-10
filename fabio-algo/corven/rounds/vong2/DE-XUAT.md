# Vòng 2 — đề xuất sửa đổi (Fable, 2026-12-10)

> Theo SPEC-V2 mục 13. Chỉ dùng dữ liệu, tín hiệu, chart **< 2026-11-07**.
> Fable **không gọi `run()`, không mô phỏng lời lỗ**. Số dưới đây là đếm trên 26 lệnh vòng 1 ([trades.csv](../vong1/trades.csv)) và 37 ứng viên `scan()` của cấu hình vòng 1, tức là **ước lượng**.
> Ảnh đã tự xem: cả 11 lệnh SL, và 7 lệnh TP/TIME liên quan tới giả thuyết (10-01 08:00, 10-09 06:53, 10-09 09:02, 10-09 13:22, 10-14 06:32, 10-16 04:58, 10-20 13:57).

## Kết luận

- **Một đề xuất đạt mục 13:** tín hiệu thứ hai chỉ có "vùng stacked mới" thì **không đủ** để vào lệnh (loại: lọc).
- **Không có đề xuất thứ hai.** Hoà vốn tại +1R, chờ gãy cấu trúc thêm 1–2 nến, lọc đuổi giá, lọc chạm lại mốc: đã viết luật trước, đếm xong đều hỏng (mục 3).
- Sau đề xuất, TRAIN ước lượng còn **đúng 20 lệnh**, sát sàn của mục 13.5. Ra 19 lệnh thì không nhận. Từ vòng 3 không còn chỗ cho bộ lọc nào nữa.

## 0. Ý kiến về luật mục 13 (vẫn làm theo)

1. **Ngưỡng nhận bộ lọc quá dễ.** "≥ 3 SL" cộng "nửa có ≥ 2 lệnh bị loại, R < 0": gần như nhóm SL nào gom được 3 lệnh cũng qua. Với 11 SL, chia kiểu gì cũng ra vài nhóm 3 lệnh. Luật này không chặn được việc khớp nhiễu; chỉ có nguồn cơ chế (2b) chặn.
2. **Sàn 20 lệnh.** Sai số chuẩn của R/lệnh ở 20 lệnh vào khoảng ±0,3R. TEST 16 ngày sẽ còn khoảng 10 lệnh, chắc chắn rơi vào "không đủ mẫu". Nên chốt trước: lần chạy TEST thứ hai chỉ báo số, không diễn giải.
3. **Quản lý / nới: "Tổng R tăng" không có mức tối thiểu.** Tăng 0,1R cũng được nhận. Nên đòi tăng ít nhất bằng một lệnh thắng (≥ 2R).
4. **Đếm trên trades.csv cũng là một lần nhìn kết quả.** Vòng này Fable đếm 7 giả thuyết; ngân sách "6 biến thể có mô phỏng" không tính chúng. Opus nên ghi cả 7 vào nhật ký mục 11 dạng "chỉ đếm".
5. **Khai báo:** để kiểm giả thuyết hoà vốn, Fable đọc đường đi của giá sau khi lệnh đạt +1R (trên ảnh, rồi đối chiếu bằng High/Low từng nến). Việc này rất gần mô phỏng. Kết quả là bỏ giả thuyết, nên không tốn biến thể nào.
6. Cấu hình vòng 1 chưa từng chạy trên TEST. Lần chạy TEST cuối nên in thêm dòng "vòng 1" bên cạnh cấu hình cuối, để tách được phần của vòng 1 với phần của vòng 2–4.

## 1. Kiểm lại bảng mổ SL của Opus

Bảng [VONG-2-MO-SL.md](VONG-2-MO-SL.md) đúng ở 10/11 dòng. Sửa và bổ sung:

| Lệnh | Sửa / bổ sung |
|---|---|
| [10-21 08:01 sell](../vong1/sl/2026-10-21_0801_sell.png) | Đúng là lần thứ ba giá về VAH (07:05, 07:27–07:35, 07:50–08:00). Nhưng ở cấu hình vòng 1 **chưa có lệnh nào** tại D2 VAH hôm đó. Nhóm "chạm lại mốc đã có lệnh" vì vậy chỉ có **2 SL** (09-29, 10-05), không phải 3. |
| [09-29 05:48 buy](../vong1/sl/2026-09-29_0548_buy.png) | Nến tín hiệu 05:47 chính là nến lệnh trước chạm TP. Giá vào 30585,75, cao hơn mép trên vùng 7 điểm và chỉ dưới TP của lệnh trước (30589,5) chưa đầy 4 điểm. Tức là mua đúng chỗ người mua trước vừa chốt. |
| [10-14 03:01 sell](../vong1/sl/2026-10-14_0301_sell.png) | Ngoài "phút đầu phiên": nến tín hiệu đóng ở 30779, thấp hơn mép dưới vùng (30789) 10 điểm. Sell sau khi giá đã rời vùng. |
| [11-03 10:48 buy](../vong1/sl/2026-11-03_1048_buy.png) | Giá vào 28362,5, cao hơn mép trên vùng 15 điểm, stop 41,75 điểm (lớn nhất bảng). TP 2R vì thế cách 83 điểm; giá đi được 81 điểm rồi quay đầu. |
| [10-23 12:37 buy](../vong1/sl/2026-10-23_1237_buy.png) | Đồng ý với Opus. Luật 2.5c vẫn cho qua vì 25 phút trước giá còn ở trên vùng. |

Nhóm "tín hiệu thứ hai chỉ có stacked mới" 5 SL / 1 TP: đếm lại bằng `scan()`, **đúng**. Lệnh TIME 10-09 13:22 có stacked nhưng kèm kiệt sức, không thuộc nhóm.

## 2. Bảng giả thuyết (viết trước khi đếm)

"Dự đoán" viết trước; "Đếm" làm sau. Giờ New York lúc vào lệnh.

| # | Giả thuyết · cơ chế | Nguồn | Luật một cách viết | Loại | Dự đoán | Đếm | Số phận |
|---|---|---|---|---|---|---|---|
| 1 | **Stacked mới một mình không phải bằng chứng phe kia thua.** Vùng stacked nằm ngay trong nến tín hiệu, cùng phe với delta và chấm của nến đó: ba thứ nói cùng một điều "phe này vừa đánh mạnh". Không có gì cho thấy phe kia bị kẹt. | Fabio Bài 6: cần "cả hai vế: một phe thua, bị kẹt hoặc bị hấp thụ; phe kia thắng". CORVEN C6: "trap buy, xong đẩy xuống, tạo ra stacked imbalance sell → dấu hiệu đảo chiều"; C17: "chứ không dùng mỗi stacked imbalance"; C7: vùng stacked là "mốc tham chiếu — để giá về đấy xem phản ứng trước" | Loại ứng viên có danh sách tín hiệu thứ hai **đúng bằng** `stacked_moi` | lọc | 5 SL, 1 TP | 5 SL / 1 TP; nhóm bị loại −0,29R (nửa đầu, 4 lệnh) và −1,03R (nửa sau, 2 lệnh); còn 20 lệnh | **Đề xuất** |
| 2 | **Hoà vốn tại +1R.** 3 lệnh đi ≥ 0,85R rồi quay về SL. | Fabio Bài 6 (mô hình Momentum): "chạm 1:1 thì dời stop về hoà vốn rồi để chạy"; Bài 4: "chạm POC thì có thể dời stop về hoà vốn". CORVEN: không nói (E11) | `simulate(be_at=1.0)` | quản lý | cứu 2 SL (10-09 04:36, 11-03); 10-08 chỉ 0,87R nên không cứu | Cứu 2 SL (+1R mỗi lệnh) nhưng **mất 2 TP** lùi về giá vào sau khi đạt 1R: [10-09 09:02](../vong1/tp/2026-10-09_0902_buy.png) (đạt 09:07, về 09:10) và [10-14 06:32](../vong1/tp/2026-10-14_0632_sell.png) (đạt 06:42, về 06:45), −2R mỗi lệnh. Mỗi nửa giảm khoảng 1R | **Bỏ** |
| 3 | **Chờ gãy cấu trúc thay vì bỏ hẳn.** 6 TP vòng 1 đã loại là cú đảo chiều mạnh nhưng chưa đóng qua đỉnh/đáy gần nhất. Chờ thêm 1–2 nến, cấu trúc đổi thì vào. | CORVEN D17: "kiệt sức + nhịp ngược mạnh lên + phá được cấu trúc"; D4: "chờ 1–2 cây sau xem nó có giữ được không" | Ứng viên bị `cau_truc_m1` loại tại nến m: vào ở nến đầu tiên trong m+1, m+2 có hướng cấu trúc bằng hướng lệnh | nới | thêm 5–10 lệnh, gồm phần lớn 6 TP | Trong 38 ứng viên bị loại chỉ **2** đổi cấu trúc trong 2 nến (1 TP cũ, 1 SL cũ) | **Bỏ**, dự đoán sai |
| 4 | **Đuổi giá: nến tín hiệu đóng ngoài vùng.** 09-29, 10-05, 10-08, 10-14, 11-03 đều vào khi giá đã rời vùng 5–15 điểm. | CORVEN D18: "vào lệnh sâu quá thì nó sẽ thành 1,5R hay 1R thôi" | Buy: `Close[i] ≤ L + Z` (sell đối xứng) | lọc | 5–7 SL, vài TP | Loại 7 SL nhưng cũng loại **9 TP + 1 TIME** | **Bỏ** |
| 5 | **Giá chưa rời vùng thì vùng chưa có giá trị.** 10-01 12:44, 10-09 04:36 giá nằm trong vùng POC cả chục nến. | CORVEN B2: "Nếu giá đang nằm trong 1 vùng này thì vùng này vẫn chưa có giá trị. Khi giá đi ra rồi… mới chơi được"; B4: "POC cũng là HVN" | Nến `i−3` chưa chạm vùng (lần chạm đầu nằm trong W, như SPEC-SETUP-NQ luật 13) | lọc | 3–4 SL | Không lệnh nào qua, **cả 26**. Số nến đóng trong vùng 30 nến trước: SL 2–23, TP 4–23, không tách được | **Bỏ**, cách viết sai và không có cách viết nào tách được |
| 6 | **Mỗi mốc một lệnh mỗi ngày** (khoá mốc cả sau TP). | Fabio Bài 5: "lần chạm đầu: thường là vùng từ chối; lần sau mà giá xuyên qua: thành reload"; CORVEN F4: "không dùng vùng stacked đã bị chạm nhiều lần" | Khoá (nhóm, mốc) sau mọi lệnh | lọc | 3 SL, 1 TP | Chỉ **2 SL** (09-29 05:48, 10-05 07:57) và 1 TP (10-09 09:02). Lệnh 10-05 đã bị giả thuyết 1 loại | **Bỏ**: không đạt 2a (≥ 3 SL) |
| 7 | **Thoát sớm khi phản ứng yếu.** 10-05, 10-09 04:36, 10-21 giằng co 23–70 nến rồi mới thủng. | Fabio Bài 5: "chạm xong giá cứ lì, đi ngang… → vùng yếu. Đang short thì thoát sớm" | Thoát sau N nến chưa đạt +1R (nguồn không cho N) | quản lý | cứu 3 SL | Không đếm. Trên ảnh, lệnh thắng cũng giằng co lâu trước khi chạy: [10-09 06:53](../vong1/tp/2026-10-09_0653_buy.png) (34 nến mới đạt 1R), [10-16 04:58](../vong1/tp/2026-10-16_0458_sell.png) (55 nến, quay lại vùng rồi mới rơi), [10-09 13:22](../vong1/tp/2026-10-09_1322_buy.png) | **Bỏ**: không có con số từ nguồn, ảnh TP phản bác |
| 8 | **Không vào sát giờ mở cửa 09:30 / phút đầu 03:00.** | Lý do kỹ thuật trong SPEC-V2 (TB delta mỏng); Fabio, CORVEN không cho số | Không vào trong 10 phút trước 09:30 | lọc | 1–2 SL | 1 SL + 1 SL, mỗi loại một lệnh | **Bỏ**: không đạt 2a |
| 9 | **Kiệt sức ủng hộ lệnh còn hiệu lực 5 nến** (bằng cửa sổ của luật chặn X4), thay vì 3. | CORVEN F16: kiệt sức còn giá trị chừng nào "chưa bị quét qua" | Cửa sổ `kiet_suc` = 5 nến | nới | thêm vài lệnh | Thêm đúng **1** ứng viên | **Bỏ** |
| 10 | **Tới vùng từ phía sai ngay trước tín hiệu** (10-23 12:37). | — | — | lọc | 1 SL | Là biến thể của luật "vùng đã bị đóng xuyên" đã bỏ ở vòng 1 (13 TP / 14 SL) | **Bỏ** theo 2c: không viết lại luật đã hỏng |

## 3. Đề xuất duy nhất — "stacked mới" phải đi kèm bằng chứng phe kia thua

**Loại: lọc.** Điều kiện nhận: mục 13.5 dòng "lọc".

### Luật (đủ để cài)

```python
# round_rules.py
def stacked_can_kem(c, day, cand, zone):
    """Vòng 2: tín hiệu thứ hai chỉ có stacked_moi thì không đủ.
    Giữ khi danh sách có ít nhất một trong hap_thu / kiet_suc / stop_hunt."""
    return zone['sec'] != 'stacked_moi'

# rounds_cfg.py
ROUND_RULES[2] = [('stacked_can_kem', RR.stacked_can_kem)]
```

- Xét theo **từng mốc** (`zone['sec']` đã gồm `hap_thu` riêng của mốc đó). Mốc D1 chỉ có stacked, mốc D2 có thêm hấp thụ thì lệnh chuyển sang D2. Đây là hành vi sẵn có của `scan()`.
- `stacked_moi` vẫn được ghi trong `sec` khi đi kèm tín hiệu khác; không đổi `second_generic`.
- Không có con số nào. Không nhìn tương lai (chỉ dùng `sec` tính tại nến i).
- Test cần viết: `sec='stacked_moi'` loại; `'stacked_moi+hap_thu'`, `'kiet_suc+stacked_moi'`, `'hap_thu'` giữ; ca hai mốc ở trên.

### Nguồn cơ chế (2b)

- Fabio, [GIAO-AN.md](../../../../video-notes/fabio-bootcamp/GIAO-AN.md) Bài 6, điểm kích hoạt: "Cần thấy cả hai vế: 1. **Một phe thua:** bị kẹt hoặc bị hấp thụ. 2. **Phe kia thắng:** big trade của họ nằm trong thân nến, và nến đóng theo hướng của họ."
  Nến tín hiệu (X1–X3: đóng đẹp, delta, chấm cùng phe) đã là vế 2. Tín hiệu thứ hai phải là **vế 1**. Hấp thụ, kiệt sức, stop hunt đều là dấu phe kia thua. Vùng stacked cùng phe với lệnh thì lại là vế 2 thêm lần nữa.
- CORVEN, [THU-THAP-2-meet-chart.md](../../../../benzo-trader/research/nq_setup_2026-11-26/THU-THAP-2-meet-chart.md):
  - C6 [0:07:38]: "**trap buy, xong** đẩy xuống, tạo ra stacked imbalance sell → dấu hiệu đảo chiều." Stacked mới là dấu đảo chiều khi đứng **sau một cú trap**.
  - C17 [0:07:01]: "Phải kết hợp thêm cả bóng… chứ không dùng mỗi stacked imbalance."
  - C7 [0:17:58]: "dùng làm mốc tham chiếu — để giá về đấy xem phản ứng trước rồi mới buy lên." Vùng stacked là chỗ chờ giá quay lại, không phải nút bấm lúc nó vừa sinh.
- Đây là **lỗi mã hoá** của SPEC-V2 mục 3 dòng X5d: SPEC-SETUP-NQ luật 16c dẫn nguồn C6 ("stacked mới sau cú quét") nhưng khi chép sang đã bỏ vế "sau cú trap/quét".

Điểm chưa chắc, ghi thẳng: đọc sát chữ C17 thì "stacked + bóng + vùng" đã là "có kết hợp", và 6 lệnh này đều có bóng cùng phe tại vùng Fabio. Đề xuất dựa vào C6 và hai vế của Fabio, không dựa vào C17 một mình. Người học nên hỏi CORVEN: "stacked mới + bóng cùng phe tại vùng, không có trap, có vào không?".

### Nhóm lỗi trên chart (2a: ≥ 3 SL)

Fable xem cả 5 ảnh SL. Điểm chung: dải stacked nằm trong chính thân nến tín hiệu hoặc nến liền trước; trong 3 nến đó không có chấm lớn nào của phe kia bị đóng vượt, không có tam giác kiệt sức, không có dấu quét.

- [10-01 12:44 buy D3 POC](../vong1/sl/2026-10-01_1244_buy.png): giá cắt qua POC 30632 nhiều lần từ 11:57; nến tín hiệu delta +170 có dải stacked buy 30640–30645. Không có người bán nào bị kẹt.
- [10-05 07:57 buy D1 VAL](../vong1/sl/2026-10-05_0757_buy.png): nến tín hiệu bật từ 31008 lên 31025, dải stacked buy 31020–31025; vào ở 31026, trên mép vùng 13 điểm.
- [10-09 04:36 buy D4 POC](../vong1/sl/2026-10-09_0436_buy.png): giá nằm trong vùng POC 23/30 nến trước; nến tín hiệu đẩy lên 31241 kèm dải stacked buy.
- [10-21 08:01 sell D2 VAH](../vong1/sl/2026-10-21_0801_sell.png): nến đỏ dài 29887 → 29855, dải stacked sell 29872–29876 trong thân nến. Hai tam giác kiệt sức đỉnh ở 07:54–07:55 nằm ngoài cửa sổ 3 nến.
- [11-05 05:06 sell D2 VAH](../vong1/sl/2026-11-05_0506_sell.png): sau cú tăng 150 điểm, hai dải stacked sell 28400–28413 trong nhịp hồi đầu tiên; người mua chưa hề bị kẹt.

Lệnh thắng duy nhất của nhóm, [10-01 08:00 sell D1 VAH](../vong1/tp/2026-10-01_0800_sell.png): giá vượt lên trên VAH tới 30905 rồi một nến đỏ delta −110 đóng ngược vào vùng. Hình này giống hệt lệnh thua 10-21 08:01. Bằng mắt không tách được hai lệnh, nên không thêm ngoại lệ để cứu lệnh thắng.

Tham khảo ngoài 26 lệnh: hai lệnh SL vòng 0 mà vòng 1 đã loại (10-21 06:22, 10-21 15:19) cũng chỉ có `stacked_moi`.

### Lệnh dự kiến bị ảnh hưởng

Ứng viên: 37 → 29 (8 ứng viên chỉ có stacked, trong đó 6 là lệnh). Fable dò tay từng ngày: 2 ứng viên còn lại của 10-09 (04:36, 05:56) cũng chỉ có stacked; ứng viên 08:00 D4 POC `hap_thu` vẫn bị lệnh 06:53 che (lệnh đó thoát 08:01). **Không thấy lệnh mới nào được mở ra.** Opus kiểm lại bằng mô phỏng.

| | Lệnh bị loại | TP / SL | R/lệnh nhóm bị loại | Còn lại (ước lượng) |
|---|---|---|---|---|
| Nửa đầu (< 2026-10-13) | 4: 10-01 08:00 TP · 10-01 12:44 SL · 10-05 07:57 SL · 10-09 04:36 SL | 1 / 3 | **−0,29** | 9 lệnh: TP 6 / SL 2 / TIME 1, khoảng +10,0R |
| Nửa sau | 2: 10-21 08:01 SL · 11-05 05:06 SL | 0 / 2 | **−1,03** | 11 lệnh: TP 7 / SL 4, khoảng +9,6R |
| Cả TRAIN | 6 | 1 / 5 | −0,54 | **20 lệnh**, khoảng +19,7R (+0,98R/lệnh) |

Đối chiếu mục 13.5 (lọc): nhóm bị loại âm ở cả hai nửa, mỗi nửa ≥ 2 lệnh bị loại: đạt. TP bị loại (1) < SL bị loại (5): đạt. Còn ≥ 20 lệnh: **đạt sát nút**; mô phỏng ra 19 thì không nhận, không chỉnh luật để cứu.

### Giới hạn

- Nửa đầu âm chỉ nhờ 4 lệnh, trong đó 1 TP. Thêm một lệnh thắng nữa là nhóm này dương. Bằng chứng thống kê rất mỏng; lý do nhận chủ yếu là cơ chế hai vế.
- Nhóm stacked đã được nhắc như "chỗ nhìn trước" từ vòng 0 (8 SL / 11 lệnh). Đây là lần nhìn thứ hai trên cùng dữ liệu.
- Số +0,98R/lệnh đo trên chính các lệnh đã mổ. Không phải bằng chứng lợi thế.
- Còn 20 lệnh thì vòng 3, 4 chỉ còn làm được quản lý lệnh hoặc nới vào lệnh.

## 4. Việc Opus làm

1. Cài `stacked_can_kem`, thêm `ROUND_RULES[2]`, viết test, chạy TRAIN vòng 2. Tính **1 biến thể** (biến thể 4).
2. Nhận hay bỏ theo đúng mục 13.5 dòng "lọc". Ghi nhật ký mục 11, kèm 7 dòng "chỉ đếm" (giả thuyết 2–6, 8, 9).
3. Không mô phỏng hoà vốn `be_at=1.0`: phép đếm đã cho thấy mỗi nửa giảm khoảng 1R.

Script đếm của Fable (chỉ `scan()` và đọc trades.csv): `cnt.py`, `cnt2.py` trong thư mục tạm của phiên (`scratchpad/fable_v2/`).

## 5. Bài học cho người học

Rút từ chính 11 lệnh thua này, cho người trade bằng tay:

- **Hỏi "ai đang bị kẹt?" trước khi hỏi "ai đang đánh mạnh?".** Nến xanh, delta dương, bóng xanh, dải stacked buy (chuỗi mức giá lệch hẳn về bên mua) đều chỉ nói một điều: phe buy vừa đánh mạnh. Thiếu dấu hiệu phe sell thua (sell nhiều mà giá không giảm, đáy kiệt sức, cú quét đáy rồi rút lên) thì mới có một nửa điểm vào. 5 trong 11 lệnh thua thuộc loại này, xem [10-05 07:57](../vong1/sl/2026-10-05_0757_buy.png) và [10-09 04:36](../vong1/sl/2026-10-09_0436_buy.png).
- **Vào lệnh ở vùng, đừng vào sau khi giá đã rời vùng.** Lệnh [11-03 10:48](../vong1/sl/2026-11-03_1048_buy.png) vào cao hơn mép vùng 15 điểm nên stop phải dài 42 điểm, TP 2R cách 83 điểm; giá đi được 81 điểm rồi quay về SL. Cùng ý tưởng, vào sát vùng thì đã chốt được. Chưa có luật máy cho việc này (lệnh thắng cũng hay vào hơi xa), nhưng bằng tay thì luôn tính: stop bao nhiêu điểm, TP có nằm trước cản gần nhất không.
- **Đừng mua lại đúng chỗ lệnh trước vừa chốt lời.** [09-29 05:48](../vong1/sl/2026-09-29_0548_buy.png): lệnh buy đầu ăn trọn nhịp bật từ VAL; 1 phút sau có tín hiệu buy mới, giá vào chỉ thấp hơn TP cũ 4 điểm. Nhịp bật đã tiêu hết, người mua trước đang chốt.
- **POC mà giá cứ nằm lì quanh nó thì chưa phải mốc để đánh.** CORVEN: "Nếu giá đang nằm trong một vùng thì vùng này vẫn chưa có giá trị; khi giá đi ra rồi quay lại test mới chơi được." Xem [10-01 12:44](../vong1/sl/2026-10-01_1244_buy.png): giá cắt qua POC cả chục lần trước tín hiệu.
- **Dời stop về hoà vốn khi đạt 1R không phải bữa trưa miễn phí.** Trên 26 lệnh này nó cứu được 2 lệnh thua nhưng làm mất 2 lệnh thắng 2R ([10-09 09:02](../vong1/tp/2026-10-09_0902_buy.png), [10-14 06:32](../vong1/tp/2026-10-14_0632_sell.png)), vì giá hay lùi về giá vào rồi mới chạy tiếp. Tính ra lỗ thêm khoảng 2R.
- **Cách sửa sai sau mỗi SL:** viết ra cơ chế vì sao thua, viết luật sửa **trước khi đếm**, rồi mở cả lệnh thắng ra xem luật đó có giết lệnh thắng không. Vòng này 10 ý tưởng, 9 ý hỏng ở bước cuối. Lệnh thua nào nhìn riêng cũng có vẻ "biết trước được"; chỉ khi đặt cạnh lệnh thắng mới biết đó là lỗi thật hay chỉ là xui.
