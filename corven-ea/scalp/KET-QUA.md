# Scalping NQ với stop-loss dưới 4 điểm — kết quả (2026-12-26)

**Yêu cầu:** R:R 1:2, stop-loss dưới 4 điểm (thường 1–3 điểm), giữ số lệnh, tăng tỉ lệ thắng bằng cách mổ từng lệnh thua.
**Dữ liệu:** chỉ NQ trong `data-export/`, nến 1 phút có footprint, 18/06 → 11/12/2026 (đã bù giá chỗ nối hợp đồng tháng 9).
Tìm luật trên 18/06 → 16/10 (65 phiên); 19/10 → 11/12 (40 phiên) để kiểm mù, **đã mở ba lần**: một lần cho các luật ở mục 4,
một lần cho các luật trap ở mục 4d, một lần cho thuật toán tổng thể bản 3 ở mục 4e. Giai đoạn này không còn "mù" nữa — luật mới
phải kiểm trên dữ liệu NQ sau 11/12.

**Kết luận:** chưa có luật nào tăng được tỉ lệ thắng một cách kiểm chứng được. Lý do gốc nằm ở mục 1.

## 1. Stop-loss 1–3 điểm nhỏ hơn nhiễu của một phút

| Tháng | Biên độ một nến 1 phút (trung vị) | Stop-loss 3 điểm bằng |
|---|---|---|
| 08–09/2026 | 8 điểm | 0,37 nến |
| 10/2026 | 10 điểm | 0,30 nến |
| 11–12/2026 | 14,5–16 điểm | 0,19–0,21 nến |

- Phí + spread tính 0,5 điểm mỗi lệnh. Vì stop-loss nhỏ, phí ăn 13–50 % của R, nên mức thắng cần để hoà vốn ở 1:2 không còn
  là 33 %: stop-loss 3,75 điểm → 37,8 %; 3 điểm → 38,9 %; 2 điểm → 41,7 %; 1 điểm → 50 %.
- Nến 1 phút không cho biết trong một nến thì stop-loss hay đích tới trước. Mỗi lệnh được chấm hai lần (kịch bản xấu và kịch bản
  tốt); tỉ lệ thắng thật nằm giữa. Phần không phân xử được: stop-loss 3 điểm 19 %, 2 điểm 34 %, 1 điểm 60 % số lệnh.
- Vào bằng limit tại một giá chính xác, hoặc vào lúc giá đang phá mức: không phân xử được 50–70 % số lệnh, trừ lúc thị trường yên.

## 2. Bản gốc: 6 loại tín hiệu, vào market ở giá mở nến kế (giai đoạn học)

| Stop-loss / đích | Lệnh/ngày | Thắng (phần chắc chắn) | Kịch bản xấu .. tốt | Cần để hoà vốn |
|---|---|---|---|---|
| 3 / 6 điểm | 86 | 34,0 % | 27,5 .. 46,5 % | 38,9 % |
| 2 / 4 điểm | 87 | 34,7 % | 23,1 .. 56,6 % | 41,7 % |
| 1 / 2 điểm | 87 | 35,2 % | 14,0 .. 74,2 % | 50,0 % |

Ở stop-loss 3 điểm mỗi lệnh lỗ trung bình khoảng 0,15R.

## 3. Mổ 2.995 lệnh thua của bản gốc (stop-loss 3 điểm)

Sổ từng lệnh: [out/so_sl_v0_s3.csv](out/so_sl_v0_s3.csv) — giờ vào, tín hiệu, giá vào, stop-loss, đích, bối cảnh, chuyện xảy ra sau đó.

| | Lệnh thua của bản gốc | Lệnh thua khi vào ngẫu nhiên |
|---|---|---|
| Chạm stop-loss ngay trong phút vào lệnh | 83 % | 79 % |
| Từng lời được 1R trước khi thua | 10 % | 12 % |
| Sau đó 15 phút: bị quét rồi giá tới đích cũ | 23 % | 24 % |
| Sau đó 15 phút: đi ngược sâu rồi mới quay lại đích cũ | 41 % | 40 % |
| Sau đó 15 phút: sai hướng hẳn | 35 % | 34 % |

- 30 bài học thường rút ra khi xem lại lệnh thua (ngược xu hướng M15 / H1, đuổi giá, bắt dao rơi, sát cản, nến tín hiệu yếu,
  delta ngược, volume thấp, xa VWAP, từng khung giờ…): lệnh "dính lỗi" và lệnh không dính chênh nhau nhiều nhất 4 điểm phần trăm.
  Hai bài học đạt hoà vốn ở nửa đầu giai đoạn học rơi về 31–33 % ở nửa sau.
- Mô hình cây dùng 59 biến bối cảnh, 176 nghìn lệnh market, kiểm tiến dần theo thời gian: nhóm 2 % lệnh nó chấm cao nhất thắng
  36 % (toàn bộ: 34 %). Tức lúc vào lệnh, lệnh sắp thua và lệnh sắp thắng trông giống nhau.
- Vào bằng limit chờ giá hồi (lúc yên, đo được): thắng 28–29 %, kém hơn vào market. Vào theo hướng giá đang đi: 34–38 %.
  Bài học đo được duy nhất: với stop-loss hẹp, đi theo hướng giá đang chạy, đừng đón ngược.

## 4. Hướng duy nhất có tín hiệu: phá cực trị lớn lúc thị trường yên

Luật B2 (đóng băng trong [luat.py](luat.py) trước khi kiểm mù): thị trường yên (trung bình 20 nến 1 phút ≤ 8 điểm), nến vừa
đóng vượt đỉnh / đáy của 8 giờ gần nhất, nến đó không có râu rút lại từ 2 điểm trở lên ⇒ vào market theo hướng phá ở nến kế,
stop-loss 3,75 điểm, đích 7,5 điểm. Điều kiện "không có râu rút lại" là bài học rút từ 242 lệnh thua của bản chưa lọc
([out/so_luat_B.csv](out/so_luat_B.csv)): nến phá có râu rút lại thắng 32–36 %, nến phá đóng sạch thắng 41–46 %.

| | Giai đoạn học (65 phiên) | Kiểm mù (40 phiên) |
|---|---|---|
| Số lệnh | 248 (3,8 lệnh/ngày) | **11** (0,3 lệnh/ngày) |
| Thắng, kịch bản xấu .. tốt | 40,7 .. 44,4 % | 3 trên 11 lệnh (27 %) |
| R trung bình mỗi lệnh | +0,09 .. +0,19 | −0,32 |

- Kiểm mù **không xác nhận** được: 11 lệnh là quá ít để kết luận, và con số ra thấp hơn mức hoà vốn.
- Vì sao chỉ có 11 lệnh: từ tháng 11 thị trường gần như không còn lúc "yên" (tháng 8–9: 40–47 % số nến; tháng 11–12: 2–3 %).
- Bản lệnh stop đặt sẵn ở đỉnh + 1 tick (luật A): giai đoạn học thắng 36 .. 48 %, kiểm mù 15 lệnh, 33 .. 53 %. Khoảng quá rộng.
- Giai đoạn niêm phong của NQ nay đã dùng cho họ luật này; không được chỉnh luật theo nó nữa.

## 4b. Đặt stop-loss sau một "khu vực an toàn" (giai đoạn học, R:R 1:2, `r7_sl_vung.py`)

Stop-loss = mép xa của khu vực + 1 điểm, đích = 2 lần khoảng stop-loss, vào market theo 6 loại tín hiệu, một vị thế một lúc.

| Stop-loss đặt sau | Lệnh/ngày | Stop-loss trung vị | Thắng (tín hiệu) | Thắng (vào ngẫu nhiên, cùng cách đặt) | R mỗi lệnh |
|---|---|---|---|---|---|
| Cực trị của tín hiệu | 31,5 | 15 điểm | 33,2 % | — | −0,06 .. 0,00 |
| Đáy / đỉnh 15 nến | 24,7 | 20 điểm | 33,1 % | 33,3 % | −0,05 .. +0,01 |
| Mức VA / POC / VWAP / đỉnh đáy phiên gần nhất | 35,7 | 14 điểm | 32,0 % | 33,1 % | −0,09 .. −0,04 |
| Đáy / đỉnh 60 nến | 13,7 | 31 điểm | 31,1 % | 32,8 % | −0,08 .. −0,04 |
| Đáy / đỉnh cấu trúc M5 | 8,2 | 47 điểm | 31,3 % | 32,2 % | −0,06 .. −0,01 |
| Order Block M5 | 6,2 | 69 điểm | 27,4 % | 32,1 % | −0,13 .. −0,08 |

- Không khu vực nào "an toàn" hơn ngẫu nhiên: giá vẫn chạm stop-loss khoảng 2 trên 3 lần. Stop-loss rộng ra thì phí nhẹ đi nên
  mỗi lệnh lỗ ít hơn (−0,06R so với −0,15R ở stop-loss 3 điểm), nhưng tỉ lệ thắng không tăng.
- Khu vực khung lớn (M15, H1, Order Block M15 / H1): stop-loss 90–275 điểm, 31–68 % số lệnh hết phiên mà chưa chạm gì.
- Chỉ lấy lệnh mà stop-loss sau khu vực vẫn dưới 4 điểm: 0,5–3,6 lệnh/ngày, M1 không phân xử được 16–33 % số lệnh.
  Đáng kiểm lại bằng dữ liệu giây: vào sát đáy / đỉnh cấu trúc M5 (221 lệnh, thắng 33 .. 53 %); các kiểu khác 22 .. 55 %.

## 4c. Chỉ lấy lệnh "một bên thua, một bên thắng" và thuận bias / xu hướng (giai đoạn học, `r8_dieu_kien.py`)

"Một bên thua" = hấp thụ rồi test lại, phá vỡ thất bại, kiệt sức. Bias = cấu trúc H1 (và H4); xu hướng = cấu trúc M15.
Trong 2.995 lệnh thua của bản gốc: 25 % có "một bên thua"; 43 % thuận M15, 45 % thuận H1; chỉ **5,5 %** đủ cả hai điều kiện.

| Chỉ lấy lệnh | Stop-loss 3 điểm: lệnh/ngày, thắng (xấu .. tốt) | Stop-loss sau cực trị tín hiệu: lệnh/ngày, thắng |
|---|---|---|
| Mọi tín hiệu | 86 — 34,0 % (27,5 .. 46,5) | 31,5 — 33,2 % |
| Có một bên thua | 25 — 35,8 % (27,6 .. 50,5) | 16,3 — 32,9 % |
| + thuận M15 + H1 | 5,6 — 35,7 % (28,0 .. 49,6) | 5,0 — 31,2 % |
| + thuận M15 + H1 + H4 | 2,9 — 36,8 % (30,1 .. 48,4) | 2,6 — 33,5 % |
| Có một bên thua nhưng NGƯỢC M15 + H1 | 10 — 34,3 % (26,1 .. 50,0) | 7,7 — 33,0 % |

Lọc đủ điều kiện chỉ thêm 1–3 điểm phần trăm ở stop-loss 3 điểm (vẫn dưới mức hoà vốn 38,9 %) và không thêm gì ở stop-loss rộng.
Giới hạn: "một bên thua" ở đây là bản code từ khối lượng Bid / Ask theo mức giá của nến M1 / M5, ngưỡng do agent chọn; không có
bóng (lệnh lớn) vì dữ liệu không ghi từng lệnh. Nó kiểm bản code, không kiểm cách đọc bằng mắt.

## 4d. Trap + nến xác nhận, stop-loss qua râu — dựng từ 11 nhận xét của người học (`trap.py`, `luat_trap.py`)

Nguồn: `nhan-xet-lenh-thua.csv` (gốc repo). Cách đọc của người học, viết thành luật:

- **Trap:** nến M1 có bóng (chấm hoặc vòng lệnh lớn, đúng như trang xem lệnh) nằm trọn trong râu — bóng buy ở râu trên là trap buy,
  bóng sell ở râu dưới là trap sell.
- **Nến xác nhận:** nến đầu tiên trong 3 nến sau nến trap (hoặc chính nến trap) có thân và delta ngược phía bị trap, đóng trong 40 %
  biên độ phía thuận lệnh, đóng vượt thân nến trap; các nến ở giữa không vượt râu trap. Vào market ở giá mở nến kế.
- **Stop-loss:** qua râu xa nhất của cụm (nến trap .. nến xác nhận) 1 điểm — trung vị 15 điểm ở giai đoạn học, 20–22 điểm ở giai
  đoạn kiểm mù. Đích gấp đôi. Bỏ lệnh có stop-loss lớn hơn 3 lần nến trung bình và lệnh vào trong 15 phút đầu phiên Mỹ.
- **Phân kỳ CVD (luật chính):** cụm trap lập đỉnh mới cao hơn đỉnh cao nhất của 60 nến trước mà đỉnh CVD thấp hơn (sell; buy ngược lại).
- **Test lại chuỗi mất cân bằng:** chỉ lần chạm đầu trong 20 nến, rồi nến xác nhận trong 3 nến, stop-loss qua râu nhịp test.

Bắt lại 10 nến người học chỉ ra ngày 18/06: 8 nến trap (5 nến vào đúng nến đó; 18:12, 19:59, 21:26 vào sớm hơn 1–2 nến vì chính
nến trap đã đủ điều kiện xác nhận) và 2 nến test chuỗi (17:31, 22:43).

Giai đoạn học, R:R 1:2, phí 0,5 điểm, một vị thế một lúc (`r10_trap.py`, `r11_mo_sl_trap.py`, `r12_bien_the.py`, `r13_vung_chac.py`):

| Nhóm | Lệnh / ngày | Thắng (xấu .. tốt) | R mỗi lệnh |
|---|---|---|---|
| Mọi trap có nến xác nhận | 31 | 32,6 .. 33,2 % | −0,04 .. −0,02 |
| Test lại chuỗi mất cân bằng + nến xác nhận | 25 | 32,4 .. 32,7 % | −0,07 .. −0,06 |
| Đối chứng: râu dài không có bóng + nến xác nhận | 64 | 31,6 .. 31,7 % | −0,07 |
| Đối chứng: mọi nến xác nhận | 69 | 33,1 .. 33,2 % | −0,01 |
| Đối chứng: vào ngẫu nhiên, cùng khoảng stop-loss | — | 30,7 .. 31,4 % | −0,05 .. −0,03 |

Mức hoà vốn 34,5 %. Trap có bóng không hơn nến xác nhận bất kỳ; chuỗi mất cân bằng không thêm gì. Mổ lệnh thua của nhóm trap:
24 % từng lời ≥ 1R; sau khi chạm stop-loss 58 % đi ngang, 26 % sai hướng hẳn, 12 % quét stop rồi tới đích cũ. Trong ~57 bài học
chỉ có **phân kỳ CVD** nhất quán ở cả hai nửa giai đoạn học (+5 điểm phần trăm) → thành luật chính.

Sáu luật đóng băng trong `luat_trap.py` (commit `845f8d1`) rồi mới chấm giai đoạn kiểm mù, một lần (`r14_kiem_trap.py`):

| Luật | Học: lệnh / ngày — thắng — R | Kiểm mù: lệnh / ngày — thắng — R (khoảng tin cậy 90 %) |
|---|---|---|
| Nền: mọi trap có xác nhận | 30,5 — 33,9 % — −0,00 | 39,7 — 32,7 % — −0,03 (−0,09 .. +0,03) |
| **Luật chính: trap + phân kỳ CVD** | 3,3 — 40,1 % — +0,19 | **4,0 — 31,1 % — −0,07 (−0,24 .. +0,11)** |
| + râu trap dài ≥ 0,5 nến trung bình | 2,0 — 42,9 % — +0,29 | 2,6 — 33,3 % — +0,00 (−0,21 .. +0,20) |
| + thuận cấu trúc H1 | 1,5 — 43,8 % — +0,30 | 1,8 — 32,9 % — +0,00 (−0,24 .. +0,26) |
| + râu dài + thuận H1 | 0,9 — 45,0 % — +0,35 | 1,3 — 33,3 % — +0,03 (−0,27 .. +0,36) |
| Luật chính, ngoài giờ Á | 2,0 — 46,5 % — +0,41 | 2,1 — 34,9 % — +0,07 (−0,14 .. +0,28) |

**Kết luận: luật chính không giữ được** (tiêu chí đặt trước: thắng ≥ mức hoà vốn 34,2 % và cao hơn nền — cả hai đều không đạt).
Con số 40 % ở giai đoạn học là do chọn lọc từ ~57 bài học và nhiều lần dò tham số. Tài khoản 10.000 $, rủi ro 25 $ mỗi lệnh,
sau 1 tháng (21 ngày): giai đoạn học ≈ 10.330 $, giai đoạn kiểm mù ≈ 9.850 $.

Mổ 109 lệnh thua của luật chính ở giai đoạn kiểm mù (`r15_mo_sl_luat_chinh.py LOCK`, chỉ mô tả): 26 % từng lời ≥ 1R; sau khi chạm
stop-loss 48 % đi ngang, 31 % sai hướng, 17 % quét stop rồi tới đích cũ. Phần lớn "bài học" của giai đoạn học đảo chiều ở đây
(ví dụ vào ngược về VWAP: +10 → −17 điểm phần trăm). Một điểm lặp lại ở cả hai giai đoạn — **chưa phải luật đã kiểm định, vì
được chọn sau khi đã nhìn giai đoạn kiểm mù**: luật chính trong giờ Âu (03:00–09:30 New York) thắng 52 % (69 lệnh) rồi 44 % (54 lệnh,
R +0,30, khoảng 90 % +0,02 .. +0,58); ngoài giờ Âu 34 % rồi 24 %. Riêng nền (mọi trap) trong giờ Âu thì 38 % rồi 31 % — không lặp lại.

Trang xem từng lệnh của luật chính: `out/xem_lenh_trap.html` (212 lệnh giai đoạn học), `out/xem_lenh_trap_kiem_mu.html` (161 lệnh
giai đoạn kiểm mù). Sổ lệnh: `out/so_trap_luat_chinh_DEV.csv`, `out/so_trap_luat_chinh_LOCK.csv`.

## 4e. Thuật toán tổng thể bản 3: MỌI setup + chờ nến xác nhận + stop-loss qua râu, sau 10 vòng review (`v2.py`, 2026-12-28)

Người học yêu cầu áp nhận xét của mình cho **toàn bộ lệnh cũ**, không chỉ thêm lệnh trap, với hai điều bắt buộc:
**(1) chờ nến xác nhận rồi mới vào; (2) dời stop-loss qua râu nến.** Bóng trap chỉ là một cách cho thấy một phe thất bại.

**Khuôn chung.** Nến setup (biết ngay khi nến đó đóng) → nến xác nhận là nến M1 đầu tiên đến SAU nến setup trong 3 nến của khung
(thân và delta thuận lệnh, đóng trong 40 % biên độ phía thuận lệnh, đóng vượt thân nến setup) → vào market ở giá mở nến kế →
stop-loss qua râu xa nhất của cụm (nến setup .. nến xác nhận) + 1 điểm → đích gấp đôi. Nếu trước đó có nến vượt râu nến setup mà
không phải nến xác nhận thì setup huỷ. Nhiều setup chung một nến xác nhận = một lệnh, stop-loss lấy cái xa nhất.
Nến setup: bóng trap (bóng nằm trọn trong râu); phân kỳ CVD (M1/M3/M5/M15); kiệt sức; Fail Break (phá mức tính theo **giá đóng cửa**,
nến xác nhận đóng trở lại trong mức); test lại chuỗi mất cân bằng (lần chạm đầu tiên tính từ nến kế, nến test không tự xác nhận);
hấp thụ; ô POC lệch. Cả 10 nến người học chỉ ra ngày 18/06 đều được vào đúng nến, đúng stop-loss (có test).

**10 vòng review trên giai đoạn học** (`r18_review.py` → `out/review_10_vong.txt`; mỗi vòng một câu hỏi rút từ nhận xét):

| Vòng | Câu hỏi | Số đo (giai đoạn học) | Quyết định |
|---|---|---|---|
| 1 | Lệnh thua thế nào; cửa chặn có chặn mất lệnh tốt? | 62 % lệnh thua đi ngang quanh stop, 23 % sai hướng, 11 % quét stop rồi tới đích; lệnh bị từng cửa chặn loại thắng 25–34 %; 46.344 nến xác nhận bất kỳ thắng 32,6 % | không đổi |
| 2 | Nến xác nhận mạnh hơn có tốt hơn? | thân lớn, delta lớn, đóng sát đỉnh, có bóng nổ trong thân: 31–34 % ở mọi mức | không đổi |
| 3 | Bằng chứng một phe thất bại | có bóng trap 32,9 % so với 30,6 %; phân kỳ / hấp thụ / kiệt sức / Fail Break **không** bóng trap: 29,4 / 26,9 / 27,5 / 28,8 %; phân kỳ + bóng trap 41 % | **đổi** (xem dưới) |
| 4 | Xu hướng, nhịp hồi, đà cuối sóng | thuận hay ngược M15 / H1 / H4: 31–32 %; đánh ngược nhịp chạy mạnh 28–29 %, vào thuận đà 35,9 % nhưng trên mọi nến xác nhận thì mất (32–34 %) | không đổi |
| 5 | CVD đồng thuận, bằng chứng ngược phía | 30,7–32,3 % | không đổi |
| 6 | Stop-loss | chỉ qua nến xác nhận: R −0,10; qua râu cả cụm: R −0,04; đệm rộng hơn, dời qua đỉnh đáy 15 nến: trong nhiễu | giữ luật qua râu cụm |
| 7 | Test lại chuỗi | nến test ăn nông 34,9 %, ăn sâu ~30 % — nhưng hai lệnh người học khen đều là test xuyên vùng | không đổi |
| 8 | Vào ở nến nào, market hay limit | vào ngay nến trap 33,5 %; limit ở giữa nến xác nhận 30 % (lệnh giá hồi về được là lệnh xấu: 22 %; lệnh chạy luôn: 50 %) | giữ market sau nến xác nhận |
| 9 | Tín hiệu ngược khi đang giữ, vào lại, chuỗi thua | thoát theo tín hiệu ngược: R −0,063 so với −0,042 | không đổi |
| 10 | Tổng hợp + kiểm tra trần | mô hình học nửa này chọn lệnh nửa kia từ 94 biến: 30 % lệnh "đẹp nhất" thắng 32–35 % | đóng băng bản 3 |

**Bản 3 = bản 2 + hai thay đổi:** bỏ hẳn hấp thụ và ô POC lệch; phân kỳ CVD / Fail Break / kiệt sức không tự ra lệnh nữa, chỉ là lý
do đi kèm một lệnh đã có bóng trap hoặc test lại chuỗi. **Hạng A** = bóng trap + ít nhất một lý do đi kèm; **hạng B** = bóng trap
đứng một mình, hoặc test lại chuỗi không có bóng trap. Đóng băng ở commit `07e01e3`, ghi dự kiến trong docstring, rồi chấm giai
đoạn 2 đúng một lần (`out/tong_the_LOCK.txt`).

**Kết quả** (R:R 1:2, phí 0,5 điểm, mỗi dòng một sổ riêng, một vị thế một lúc; thắng theo kịch bản xấu; mức hoà vốn 34,6 % / 34,1 %):

| Nhóm | Giai đoạn học: lệnh/ngày · thắng · R | Giai đoạn 2: lệnh/ngày · thắng · R |
|---|---|---|
| **Tổng thể bản 3 (A + B)** | 37,4 · 32,5 % · −0,04 | 45,3 · **32,3 %** · −0,04 |
| **Hạng A** (bóng trap + lý do đi kèm) | 5,8 · 37,9 % · +0,14 | 8,2 · **31,9 %** · −0,05 |
| · phân kỳ CVD + bóng trap | 3,7 · 42,1 % · +0,26 | 4,3 · 31,8 % · −0,06 |
| · Fail Break + bóng trap | 0,8 · 37,0 % · +0,13 | 0,7 · 34,5 % · +0,06 |
| · test lại chuỗi + bóng trap | 1,6 · 32,7 % · −0,03 | 3,2 · 31,8 % · −0,06 |
| Hạng B | 35,5 · 31,3 % · −0,08 | 42,7 · 31,6 % · −0,06 |
| · bóng trap đứng một mình | 22,4 · 31,3 % · −0,07 | 28,4 · 33,4 % · −0,00 |
| · test lại chuỗi, không bóng trap | 19,8 · 30,5 % · −0,12 | 22,6 · 30,9 % · −0,09 |
| Mọi lệnh có bóng trap | 25,5 · 33,0 % · −0,02 | 32,5 · 34,1 % · +0,02 |
| Bản 2 (mọi setup, chưa bỏ gì) | 46,5 · 32,5 % · −0,04 | 53,8 · 31,7 % · −0,05 |
| Đã bỏ: setup không có bóng trap | 22,5 · 30,6 % · −0,10 | 26,8 · 34,4 % · +0,04 |
| Đối chứng: mọi nến xác nhận, không cần setup | 69,1 · 33,1 % · −0,01 | 76,8 · 32,9 % · −0,02 |
| Đối chứng: vào ngẫu nhiên, cùng khoảng stop-loss | 30,0–32,6 % | 32,7–34,6 % |

Tài khoản 10.000 $, 25 $ mỗi lệnh, sau 1 tháng: tổng thể ≈ 9.175 $ (học) / ≈ 9.110 $ (giai đoạn 2); hạng A ≈ 10.430 $ / ≈ 9.780 $.

**Kết luận.** Hạng A **không giữ được** (37,9 % → 31,9 %, dưới hoà vốn và dưới cả tổng thể) — đúng như cảnh báo ghi trước. Nhóm
"đã bỏ vì không rõ ràng" ở giai đoạn 2 lại thắng 34,4 %, cao hơn nhóm giữ lại (32,3 %), ngược với giai đoạn học (30,6 % so với
32,5 %): khác biệt đó là nhiễu. Ở cả hai giai đoạn mọi nhóm lệnh nằm trong 30–34 %, bằng việc vào ngẫu nhiên với R:R 1:2. Tức là trên nến M1, **"setup +
nến xác nhận + stop-loss qua râu" như đã mã hoá chưa có lợi thế**; hai điều bắt buộc của người học làm lệnh hợp lý hơn (stop-loss
qua râu cụm tốt hơn hẳn stop-loss sát nến) nhưng không tạo ra lợi thế.

Đối chiếu với 5.601 lệnh của bản gốc (`r17_doi_chieu_cu.py`, giai đoạn học): bản 3 còn giữ 2.344 lệnh (41,8 %), bỏ 3.257. Trong
2.995 lệnh thua chắc của bản gốc: bỏ 1.814, 320 lệnh thành thắng, 861 vẫn thua. Trong lệnh thắng cũ: bỏ 856, 427 thành thua.

Trang xem từng lệnh (lọc được hạng A, có ô nhận xét + xuất CSV): `out/xem_lenh_v3.html` (2.432 lệnh giai đoạn học),
`out/xem_lenh_v3_giai_doan_2.html` (1.810 lệnh giai đoạn 2).

## 4f. Bản 4: mỗi lệnh đủ hai điều kiện — đang chờ người học review (`v2.conds`, `ban=4`, 2026-12-28)

Luật người học đặt: **điều kiện cần** (một bên thất bại) = bóng trap / phân kỳ CVD / hấp thụ / kiệt sức; **điều kiện đủ** (một bên thắng,
xét trên nến xác nhận) = bóng nổ trong thân / chuỗi mất cân bằng / thân đủ lớn (râu phía đóng cửa ≤ 1/4 nến, hoặc đóng vượt cụm nến setup,
hoặc thân ≥ 1/2 nến — hai mốc này tạm đặt). Test lại chuỗi được miễn điều kiện cần để review. Fail Break chỉ đi kèm. Ô POC lệch bỏ.

Chỉ giai đoạn học, R:R 1:2, hoà vốn khoảng 34,6 %. Giai đoạn 2 chưa chấm với bản này. Các dòng con đếm trùng khi lệnh có nhiều bằng chứng.

| Nhóm | Số lệnh | Lệnh/ngày | Thắng | R mỗi lệnh |
|---|---|---|---|---|
| Tổng thể | 2.890 | 44,5 | 32,5 % | −0,04 |
| Đủ cả hai điều kiện | 2.151 | 33,1 | 32,4 % | −0,04 |
| – có bóng trap | 1.282 | 19,7 | 34,5 % | +0,03 |
| – có phân kỳ CVD | 962 | 14,8 | 31,9 % | −0,05 |
| – có hấp thụ | 121 | 1,9 | 21,5 % | −0,39 |
| – có kiệt sức | 21 | 0,3 | 33,3 % | +0,11 |
| Test lại chuỗi, chưa thấy bên thất bại | 739 | 11,4 | 32,6 % | −0,06 |

Trang review: `out/xem_lenh_v4.html` (`python ve_v2.py DEV 4`).

## 4g. Bản 5: sửa theo 15 nhận xét của người học trên trang bản 4 (`v5.py`, 2026-12-28)

Nguồn: `nhan-xet-lenh-v4.csv` ở gốc repo (15 lệnh ngày 18/06). Số đo từng thay đổi: `python r19_ban5.py` → `out/ban5_do.txt`.
Chỉ giai đoạn học (65 phiên), R:R 1:2, hoà vốn khoảng 34,6 %. **Giai đoạn 2 chưa chấm với bản 4 lẫn bản 5** — để nguyên tới khi
người học chốt luật; khi đó đóng băng `v5.py` bằng một commit rồi mới chấm, một lần.

| Nhận xét của người học | Thay đổi trong bản 5 | Số đo trên giai đoạn học |
|---|---|---|
| Lệnh 12, 15, 16: stop-loss ngay sau bóng trap, không cần qua râu; hai bóng trap thì sau bóng xa hơn | Lệnh có bóng trap: stop-loss cách bóng trap xa nhất của cụm 1 điểm (có thể nằm trong râu). Nến xác nhận lập cực trị mới vượt râu nến trap thì sau râu nến xác nhận. Lệnh chỉ có phân kỳ CVD / kiệt sức: vẫn qua râu cụm | Cùng 2.647 lệnh bóng trap: sau bóng thắng 34,0 %, R −0,003 (stop-loss trung vị 15 điểm); qua râu 32,1 %, R −0,028 (18,25 điểm); hơn ở cả hai nửa (33,7 / 34,3 so với 31,7 / 32,6). Cách bóng 0,25 / 1 / 2 điểm: R −0,023 / −0,003 / −0,007 |
| Lệnh 4: thử stop-loss ở cạnh dưới chuỗi mất cân bằng | Lệnh chỉ có test lại chuỗi: stop-loss cách mép xa của chuỗi 1 điểm, không bao giờ nằm trong chuỗi | 1.303 lệnh: 31,5 %, R −0,078; qua râu như bản 4: 31,3 %, R −0,097 — gần như không khác. Lệnh 4 vẫn thua (stop-loss 12,75 thay vì 14,5 điểm, giá hụt đích 1 tick) |
| Lệnh bỏ lỡ 15:05 (nến 15:03 thò râu qua râu nến trap 15:02), "SL ngay dưới nến cf luôn" | Nến trap chỉ bị huỷ khi có nến ĐÓNG CỬA vượt râu nó. Đã bị thò râu qua thì nến xác nhận phải đóng vượt đỉnh / đáy của 10 nến trước nó, và stop-loss đặt ngay sau râu nến xác nhận | Cả nhóm "bị thò râu qua rồi mới xác nhận", nhận mọi nến xác nhận: 497 lệnh, 29,2 % (29,5 / 28,7). Phần được nhận: 125 lệnh, 36,8 % (39,1 / 33,9; mẫu nhỏ). Phần không nhận: 305 lệnh, 26,9 %. Nếu đặt stop-loss sau bóng trap thay vì sau nến xác nhận: 100 lệnh, 32,0 % |
| Lệnh bỏ lỡ 15:57 → 16:02 | Chờ nến xác nhận tới 5 nến M1 (trước là 3) | Thêm 225 lệnh, 32,4 % |
| Lệnh bỏ lỡ 15:13 (bị lệnh buy 15:08 che) | Mỗi tín hiệu là một lệnh, bỏ "một vị thế một lúc" | 5.475 lệnh thay vì 3.052; tỉ lệ thắng 32,1 % và 32,2 % |
| Lệnh 13: nến trap có bóng trap ở cả hai râu; bóng buy nổ nhiều mà giá không lên (hấp thụ); đang tăng phải đợi nhịp hồi | Nến có bóng trap hai phía chỉ tính phía râu dài hơn. Hấp thụ định nghĩa lại theo bóng: 5 nến trước nến xác nhận có ≥ 3 bóng cùng phía thuộc ≥ 3 nến mà nến xác nhận đã đóng vượt qua; chỉ là lý do đi kèm. "Đợi nhịp hồi" CHƯA code | Phía râu ngắn bị bỏ: 51 lệnh, 27,5 %. Hấp thụ đứng một mình: 588 lệnh, 30,3 % (định nghĩa cũ theo hàng giá: 210 lệnh, 26,2 %). Lệnh bóng trap vào ngay sau nến lập đỉnh / đáy 20 nến theo hướng lệnh: 239 lệnh, 39,7 % (37,6 / 41,8) — số liệu không ủng hộ luật "đợi nhịp hồi" ở dạng này |
| Lệnh 14: không có bên thất bại thì stop-loss không quá 40 điểm. Lệnh 15: trên 40 điểm nhưng lý do rất mạnh | Stop-loss trên 40 điểm chỉ giữ khi có từ hai bằng chứng thất bại | Bị bỏ, không có bên thất bại: 34 lệnh, 44,1 % (quá ít để kết luận). Bị bỏ, một bằng chứng: 209 lệnh, 29,7 %. Giữ lại: 133 lệnh, 27,1 % |
| Lệnh 15: phân kỳ CVD ở hai đáy 20:44 và 20:58 (đáy sau cao hơn, CVD thấp hơn) | Thêm phân kỳ CVD kiểu "lực mạnh hơn mà giá không qua": cụm nến setup không phá đáy / đỉnh của 60 nến trước mà CVD phá. Chỉ là bằng chứng đi kèm | 550 lệnh có kiểu này: 28,4 % (28,3 / 28,5) so với 32,5 % ở lệnh không có. Bóng trap + kiểu này: 348 lệnh, 28,7 %; bóng trap không phân kỳ: 2.008 lệnh, 34,5 %. Trên số liệu đây là dấu hiệu xấu chứ không tốt |
| Lệnh bỏ lỡ 20:33 | Bỏ phép lọc "không vào trong 15 phút đầu phiên Mỹ". Giữ phép lọc "stop-loss ≤ 3 lần biên độ trung bình 20 nến" | 15 phút đầu phiên Mỹ: 135 lệnh, 30,4 %. Nhóm bị phép lọc biên độ bỏ: 485 lệnh, 27,0 % (26,5 / 27,5) |

Kết quả cả bản (các dòng con đếm trùng khi lệnh có nhiều bằng chứng):

| Nhóm | Số lệnh | Lệnh/ngày | Thắng | R mỗi lệnh |
|---|---|---|---|---|
| **Bản 5, mỗi tín hiệu một lệnh** | 5.475 | 84,2 | 32,1 % | −0,057 |
| Bản 5, một vị thế một lúc | 3.052 | 47,0 | 32,2 % | −0,055 |
| Bản 4, một vị thế một lúc (mục 4f) | 2.890 | 44,5 | 32,5 % | −0,042 |
| Có bóng trap | 2.647 | 40,7 | 34,0 % | −0,003 |
| – chỉ bóng trap | 1.497 | 23,0 | 34,9 % | +0,011 |
| – bóng trap + phân kỳ CVD (giá phá đáy / đỉnh, CVD không phá) | 291 | 4,5 | 36,8 % | +0,099 |
| – bóng trap + hấp thụ | 556 | 8,6 | 32,6 % | −0,005 |
| Có phân kỳ CVD (kiểu cũ) | 1.859 | 28,6 | 30,2 % | −0,099 |
| Từ hai bằng chứng thất bại | 1.157 | 17,8 | 32,5 % | −0,024 |
| Test lại chuỗi, chưa thấy bên thất bại | 1.090 | 16,8 | 32,1 % | −0,066 |
| Phiên Á / Âu / Mỹ | 2.203 / 1.670 / 1.602 | | 33,9 % / 32,9 % / 28,7 % | −0,026 / −0,050 / −0,105 |

Tài khoản 10.000 $, 25 $ mỗi lệnh, 21 phiên: bản 5 ≈ 7.500 $ (một vị thế một lúc ≈ 8.600 $).

**Đọc kết quả.** Bản 5 ra đúng các lệnh người học chỉ (15:05, 15:13, 16:02, 20:33; bỏ lệnh 13 và 14; stop-loss đúng chỗ họ nói — có
test trên chính các nến đó trong `tests/test_v5.py`), nhưng tổng thể vẫn 32 %, dưới mức hoà vốn 34,6 %: **chưa có lợi thế**. Điều
duy nhất trong 15 nhận xét đo được là có ích: stop-loss ngay sau bóng trap (cùng tín hiệu, thắng nhiều hơn 1,9 điểm phần trăm, cả hai
nửa) — nhờ nó nhóm bóng trap lên sát hoà vốn (34,0 %). Nhóm "bóng trap + phân kỳ CVD" 36,8 % là nhóm đã rớt từ 42 % xuống 32 % ở
giai đoạn 2 hai lần trước, không dùng làm bằng chứng.

**Đã đo thêm khi brainstorm, không đưa vào luật** (mục 6 của `out/ban5_do.txt`):
- Lấy MỌI bóng phe thua của cụm (không chỉ bóng ở râu) làm mốc stop-loss: lệnh phân kỳ CVD / kiệt sức 473 lệnh 32,6 % so với 30,0 %;
  lệnh test lại chuỗi thì ngược lại, 30,2 % so với 31,9 % → không nhất quán.
- Lệnh bóng trap mà 10 nến gần nhất còn bóng trap NGƯỢC phía chưa bị giá đóng vượt qua (ý của lệnh 13: phe mình cũng đang kẹt):
  647 lệnh 31,5 %; không có: 2.000 lệnh 34,8 % (34,8 / 34,8). Chênh 3,3 điểm, chưa đủ chắc (cỡ 1,5 độ lệch chuẩn) — ứng viên để
  kiểm trên dữ liệu mới, chưa code.
- Số bằng chứng bên thắng trên nến xác nhận (1 → 5): 33,9 / 30,9 / 32,2 / 31,7 / 33,6 % — không tách được.
- Cho nến trap tự làm nến xác nhận (vào ngay sau nến trap): 810 lệnh, 33,3 % — không khác.

**Những chỗ tôi tự diễn giải, cần người học xác nhận:** (1) hấp thụ = ≥ 3 bóng cùng phía thuộc ≥ 3 nến trong 5 nến, nến xác nhận đã
đóng vượt qua; (2) nến trap hai phía → chỉ phía râu dài hơn; (3) nến trap bị thò râu qua → nến xác nhận phải đóng vượt đỉnh / đáy
10 nến; (4) stop-loss trên 40 điểm cần từ hai bằng chứng (lời người học chỉ nói "không có bên thất bại thì không quá 40"); (5) giữ
phép lọc 3 lần biên độ; (6) "đợi nhịp hồi rõ ràng" chưa có định nghĩa đo được nên chưa code.

Trang review: `out/xem_lenh_v5.html` (`python ve_v5.py`) — 5.475 lệnh, bộ lọc riêng cho từng kiểu lệnh mới (bị thò râu qua, xác nhận
sau 4–5 nến, 15 phút đầu phiên Mỹ, stop-loss trên 40 điểm, lệnh chưa có trên trang bản 4, lệnh cũ có stop-loss đặt lại).

## 4h. Bản 6: vào lệnh theo cấu trúc thị trường, range và zone, có giờ cấm (`v6.py`, `bc.py`, 2026-12-28)

Nguồn: năm luật mới của người học + luật giờ (mục 9 và 7.1 của `SPEC-BAN6.md`) và `nhan-xet-lenh-v5.csv` (10 nhận xét). Chỉ giai
đoạn học (65 phiên), R:R 1:2, hoà vốn khoảng 34,6 %. **Giai đoạn 2 chưa chấm với bản 6.**

**Thuật toán nền (không nhìn tương lai, có test):**

- Cấu trúc thị trường `cau_truc.py`: đỉnh / đáy được xác nhận khi giá đảo chiều ≥ 3 lần biên độ trung vị 100 nến M1; gắn nhãn HH /
  HL / LH / LL; BOS và CHoCH tính bằng giá đóng cửa vượt mốc; mốc bảo vệ = đáy (đỉnh) đã sinh ra cú phá gần nhất. Khoảng 99 đỉnh
  đáy, 11,8 BOS và 6,8 CHoCH mỗi phiên. Đối chứng: tỉ lệ giá "đi tiếp" sau BOS / CHoCH không khác chuỗi nến đảo dấu ngẫu nhiên.
- Range `vung.py`: chạy nguyên Range Box trên NQ M1: 24,8 range mỗi phiên, 48 % số nến nằm trong range, sau khi "phá đã xác nhận"
  73,7 % đóng cửa trở lại trong range trong 60 nến.
- Zone: vùng hợp lưu của SessionZones (`levels_C.pkl`), đã kiểm không nhìn tương lai.
- Tín hiệu `v6.py`: trap không cần nến xác nhận nổ bóng; mọi bằng chứng thất bại khác cần bóng phe thắng nổ trong thân nến xác
  nhận; phân kỳ CVD tính trên đỉnh đáy nhỏ (đúng 4 ca người học chỉ); hấp thụ theo bóng; bằng chứng đi kèm.
- Bối cảnh `bc.py`: đang trong range (không vào) → phá range rồi retest → xu hướng, nhịp hồi → vừa đảo chiều, nhịp hồi đầu → vừa phá
  cấu trúc, chưa hồi (bối cảnh thứ năm, thêm ở vòng 2) → tại zone (zone phải nằm sau lưng lệnh) → không có bối cảnh (không vào).
- Giờ cấm `gio.py`: không vào trong 15 phút từ mốc mở cửa phiên Mỹ (09:30 New York) và mốc tin; lệnh đang mở thì đóng trước mốc.
  Người học chốt chỉ khoá mở cửa phiên Mỹ, không khoá phiên Âu / Á (bản đầu khoá cả ba mốc, số đo đó ở `out/ban6_vong1.txt`). Repo không có lịch tin của giai đoạn học nên mốc tin tạm là giờ cố định 08:30 và 10:00 mỗi ngày; có `lich_tin.csv`
  (cột `ngay`, `gio_ny`, `ten`) thì dùng file.

| Nhóm (sau ba vòng cải tiến, chỉ khoá mở cửa phiên Mỹ + giờ tin) | Số lệnh | Lệnh/ngày | SL trung vị | Thắng | R mỗi lệnh | Khoảng 90 % của R |
|---|---|---|---|---|---|---|
| Bản 5 | 5.475 | 84,2 | 15,5 | 32,1 % | −0,057 | −0,09..−0,03 |
| Tín hiệu bản 6, chưa lọc bối cảnh | 3.073 | 47,3 | 14,75 | 32,3 % | −0,020 | −0,06..+0,02 |
| **Bản 6, bốn bối cảnh của người học** | 728 | 11,2 | 14,5 | 28,6 % | −0,136 | −0,22..−0,05 |
| – phá range rồi retest | 112 | 1,7 | 15,75 | 25,0 % | −0,250 | −0,46..−0,01 |
| – xu hướng, nhịp hồi | 251 | 3,9 | 14,0 | 30,3 % | −0,110 | −0,25..+0,03 |
| – vừa đảo chiều, nhịp hồi đầu | 268 | 4,1 | 13,5 | 24,3 % | −0,231 | −0,38..−0,10 |
| – tại zone | 97 | 1,5 | 16,0 | 40,2 % | +0,195 | −0,04..+0,39 |
| Bối cảnh thứ năm: vừa phá cấu trúc, chưa hồi | 199 | 3,1 | 17,5 | 36,2 % | +0,154 | −0,02..+0,33 |
| Bản 6 + bối cảnh thứ năm | 927 | 14,3 | 15,0 | 30,2 % | −0,073 | −0,15..+0,01 |
| Bị loại: đang trong range | 1.380 | 21,2 | 15,0 | 33,1 % | +0,007 | −0,05..+0,07 |
| Bị loại: không có bối cảnh | 766 | 11,8 | 14,5 | 33,4 % | −0,004 | −0,08..+0,07 |

Tỉ lệ thắng tính lệnh bị đóng sớm trước mốc giờ là không thắng (dù phần lớn đang lãi) nên đọc cột R. Tài khoản 10.000 $, 25 $ mỗi
lệnh, 21 phiên: bản 6 bốn bối cảnh ≈ 9.200 $; thêm bối cảnh thứ năm ≈ 9.450 $; riêng bối cảnh thứ năm ≈ 10.250 $.

**Đọc kết quả.**

- Lọc theo cấu trúc và range làm kết quả XẤU đi: bốn bối cảnh thắng kém phần bị loại khoảng 5 điểm phần trăm (khoảng 90 %:
  1,8..8,6). "Phá range rồi retest" và "vừa đảo chiều, nhịp hồi đầu" âm rõ; đối chứng "nến xác nhận mạnh bất kỳ" trong cùng bối cảnh
  cũng âm như vậy, tức là chính bối cảnh xấu chứ không phải tín hiệu. Trên M1, phần lớn cú phá range và cú đảo chiều cấu trúc quay đầu.
- Đổi thang đo không cứu được: Range Box M5 cho cùng kết quả; cấu trúc thang gấp đôi (6 lần biên độ) đỡ xấu hơn (31,3 %, R −0,05)
  nhưng lệnh trong bối cảnh vẫn không hơn lệnh ngoài.
- Luật giờ cấm bỏ đúng lệnh xấu ở mốc mở cửa: 15 phút đầu phiên Mỹ 138 lệnh thắng 26,1 %; phiên Âu 66 lệnh 27,3 % (người học chọn
  không khoá mốc này: 72 lệnh vào lại thắng 30,6 %, R −0,12). Mốc tin 08:30 thì ngược lại (64 lệnh, 40,6 %, mẫu nhỏ). Tổng thể R
  không đổi (−0,022 → −0,020).
- Đã đo và loại: vào bằng buy limit / sell limit ở giữa nến xác nhận (khớp 70,7 %, R −0,092, bỏ lỡ đúng các lệnh chạy ngay); SL nhỏ
  hơn một lần biên độ không xấu hơn; nhịp hồi kéo dài không xấu hơn; "đích nằm trước đỉnh / đáy cũ" không tốt hơn.
- Hai nhóm còn dương: "tại zone" khi zone nằm sau lưng lệnh, và bối cảnh thứ năm. Bối cảnh thứ năm trùng với điều đã thấy ở bản 5
  (lệnh bóng trap vào ngay sau nến lập đỉnh / đáy 20 nến theo hướng lệnh: 39,7 %) — nhưng nó được chọn ra sau khi đã in khoảng 500
  dòng số đo trên cùng 65 phiên, chưa tách được khỏi đối chứng, và chỉ cần thêm 8 lệnh (khi bỏ khoá phiên Âu / Á) là khoảng 90 % của
  R đã chứa 0. **Chưa phải lợi thế.**
  Cách kiểm duy nhất còn lại: đóng băng bản 6 rồi chấm một lần trên giai đoạn 2 (nếu người học cho phép) hoặc trên dữ liệu NQ mới.

**Nhận xét bản 5 đã xử lý:** ba lệnh người học ghi "bỏ lỡ" thật ra đã có ở bản 5 (lệnh 31, 34, 28); cặp đỉnh 02:22 – 02:26 không còn
là phân kỳ; lệnh sell 14:33 (râu dài) không còn; lệnh sell 21:49 và buy 20:59 đã có. Luật 2 (bóng nổ trong thân) làm mất ba lệnh
người học chấm "Vào đúng" ở bản 5 (53, 57, 68) và không giúp nhóm không phải trap (đo trước vòng 1: có cửa bóng 766 lệnh thắng 28,9 %, bỏ cửa bóng 4.049 lệnh thắng 31,3 %).

**Những chỗ tôi tự diễn giải, cần người học xác nhận:** (1) đỉnh đáy cấu trúc = đảo chiều ≥ 3 lần biên độ trung vị; (2) range = Range
Box chạy trên M1; (3) "nhịp hồi" = giá đã hồi ≥ 3 lần biên độ mà chưa chạm mốc bảo vệ; (4) mốc mở cửa phiên Mỹ = 09:30 New York (đã được người học
chốt); (5) mốc tin = 08:30 và 10:00 mỗi ngày vì chưa có lịch tin; (6) zone phải nằm sau lưng lệnh và không xa hơn stop-loss.

Số đo: `python r22_ban6.py` → `out/ban6_do.txt`; vòng 1: `python r23_vong1.py` → `out/ban6_vong1.txt`. Trang review:
`python ve_v6.py` → `out/xem_lenh_v6.html`, chia mục theo bối cảnh, có vẽ đỉnh đáy, BOS / CHoCH, Range Box, zone và mốc giờ.

## 4i. Bản 6, vòng 4: bốn thay đổi theo review của người học (2026-12-28)

1. **Tại zone:** bỏ điều kiện đóng cửa từ giữa zone; cụm tín hiệu xuất hiện tại zone là đủ. Vẫn giữ: zone không xa hơn stop-loss.
2. **Nến xác nhận của bốn loại không phải trap:** thân, delta thuận và râu ≤ 1/3 luôn bắt buộc; thêm bóng phe thắng chạm thân HOẶC chuỗi mất cân bằng của phe thắng.
3. **Stop-loss dưới 30 điểm** (từ 30 trở lên thì bỏ lệnh), thay luật 40 điểm.
4. **Giờ tin** = mở cửa phiên Mỹ 09:30 New York + tin đỏ USD của Forex Factory (`lich_tin.csv`, cập nhật bằng `lay_lich_tin.py`). Bỏ giờ cố định 08:30 và 10:00. Lịch có từ 18/10/2026
   nên giai đoạn học mới chỉ áp mốc mở cửa phiên Mỹ. Mục 4h mô tả luật trước vòng này.

Giai đoạn học, R:R 1:2, hoà vốn khoảng 34,7 % (`out/ban6_do.txt`):

| Nhóm | Lệnh | Lệnh/ngày | SL trung vị | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Bốn bối cảnh được vào | 767 | 11,8 | 14,0 | 29,1 % | −0,134 | −0,22..−0,04 | 9.170 |
| Phá range rồi retest | 110 | 1,7 | 14,9 | 24,5 % | −0,276 | −0,49..−0,04 | 9.755 |
| Xu hướng, nhịp hồi | 250 | 3,8 | 13,75 | 30,8 % | −0,104 | −0,25..+0,05 | 9.790 |
| Vừa đảo chiều, nhịp hồi đầu | 268 | 4,1 | 13,25 | 26,5 % | −0,187 | −0,34..−0,03 | 9.595 |
| Tại zone | 139 | 2,1 | 14,75 | 34,5 % | +0,026 | −0,13..+0,18 | 10.030 |
| Vừa phá cấu trúc, chưa hồi (theo dõi) | 179 | 2,8 | 16,25 | 36,9 % | +0,114 | −0,09..+0,31 | 10.164 |

Chưa có lợi thế. "Tại zone" thêm lệnh nhưng giảm từ +0,195R xuống +0,026R.

Lưu ý: `test_vung.py::test_that_zone_khong_nhin_tuong_lai` không qua ở vòng 4 (đã sửa ở 4j) vì SessionZones vừa đổi cách đặt biên vùng, còn bộ đệm zone `levels_C.pkl` vẫn theo cách cũ. Zone trong bảng trên là zone cũ.

## 4j. Bản 6, vòng 5: gộp còn ba bối cảnh (2026-12-28)

Người học: "nhịp hồi", "vừa đảo chiều" và "vừa phá cấu trúc, chưa hồi" chỉ là biến thể của nhau → gộp thành **Thuận cấu trúc**; nhóm chưa hồi thành lệnh
chính thức. Mỗi lệnh ghi kèm hồi nông / hồi sâu (mốc: 3 lần biên độ nến thường) và sau CHoCH / sau BOS. Zone dựng lại theo SessionZones hiện tại
(`dung_zone.py`, 610 vùng; chưa có vùng lớp gần chỉ dựa vào delta level), nên bảng này không so thẳng từng lệnh với 4i. Giai đoạn học, R:R 1:2, hoà vốn 34,7 %:

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Cả ba bối cảnh | 955 | 14,7 | 14,25 | 30,7 % | −0,084 | −0,16..+0,00 | 9.355 |
| Phá range rồi retest | 110 | 1,7 | 14,9 | 24,5 % | −0,276 | −0,49..−0,04 | 9.755 |
| Thuận cấu trúc | 698 | 10,7 | 14,1 | 30,7 % | −0,081 | −0,18..+0,02 | 9.541 |
| – hồi nông | 179 | 2,8 | 16,25 | 36,9 % | +0,114 | −0,09..+0,31 | 10.164 |
| – hồi sâu | 519 | 8,0 | 13,5 | 28,5 % | −0,149 | −0,26..−0,04 | 9.377 |
| – sau CHoCH | 331 | 5,1 | 13,5 | 27,8 % | −0,156 | −0,30..−0,02 | 9.583 |
| – sau BOS | 367 | 5,6 | 14,5 | 33,2 % | −0,014 | −0,15..+0,13 | 9.958 |
| Tại zone | 147 | 2,3 | 14,75 | 35,4 % | +0,050 | −0,12..+0,22 | 10.059 |

Chưa có lợi thế. Hồi nông hơn hồi sâu 8,4 điểm phần trăm (90 %: +1,0..+15,8), nhưng nhóm này được chú ý sau khi đã xem nhiều dòng số trên cùng 65 phiên.
Chi tiết: `out/ban6_do.txt`. Trang review: `out/xem_lenh_v6.html`; số thứ tự lệnh giữ như vòng 4. Giai đoạn 2 vẫn chưa mở.

## 4k. Bản 6, vòng 6: chỉ giữ range đẹp (2026-12-29)

Luật ở SPEC-BAN6.md mục 8.5. Giai đoạn học, 65 phiên:

| | Range cũ | Range đẹp |
|---|---|---|
| Range mỗi phiên | 24,8 | 6,1 |
| Thời gian ở trong range | 48 % | 12 % |
| Bị đóng ngoài trong ≤ 3 nến sau khi vẽ | 51 % | 29 % |

18/06 18:41 → 20:27 không còn range; lệnh 12 chuyển từ "Phá range rồi retest" sang "Thuận cấu trúc". Soi mắt 12 cửa sổ 4 giờ chưa từng xem (trước khi thêm luật không vắt qua
mở cửa Mỹ): 19 hộp gồm 8 đẹp, 5 hình đẹp nhưng vẽ ≤ 5 nến trước khi phá, 5 tạm, 1 xấu (hộp 26/06 vắt qua mở cửa Mỹ, nay đã hết). Hạn chế: hộp được biết muộn (trung vị 36 nến),
và range ngang ≥ 30 nến giữa trend vẫn được vẽ.

Bối cảnh, R:R 1:2, hoà vốn 34,7 % (tín hiệu và số thứ tự lệnh không đổi; zone dựng lại theo SessionZones 29/12, riêng việc này thêm 9 lệnh "Tại zone"):

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Cả ba bối cảnh | 1.489 | 22,9 | 14,25 | 32,7 % | −0,036 | −0,10..+0,03 | 9.568 |
| Phá range rồi retest | 38 | 0,6 | 13,0 | 23,7 % | −0,258 | −0,59..+0,05 | 9.921 |
| Thuận cấu trúc | 1.198 | 18,4 | 14,25 | 32,4 % | −0,049 | −0,13..+0,03 | 9.526 |
| Tại zone | 253 | 3,9 | 14,75 | 35,6 % | +0,059 | −0,08..+0,21 | 10.121 |

Chưa có lợi thế. Range ít đi nên 499 lệnh trước đây bị chặn vì "đang trong range" nay thành "Thuận cấu trúc". Giai đoạn 2 vẫn chưa mở.

## 4l. Phân kỳ CVD: so đỉnh đáy bằng râu hay bằng thân nến (2026-12-29)

`r24_phan_ky_rau.py` → `out/phan_ky_rau.txt`. Giai đoạn học, 65 phiên. Phân kỳ theo cách tool của tài liệu chọn đỉnh đáy (vượt 10 nến bên trái, chờ 2 nến,
hai đỉnh cách 3 – 60 nến, cùng phiên); "đúng" = đi đúng 1 lần biên độ nến trung bình trước khi đi sai 1 lần (ngẫu nhiên ≈ 50 %), chưa tính phí:

| Khung | Giá râu, CVD râu | Giá thân, CVD thân | Thân trừ râu (khoảng 90 %) | Mọi đỉnh đáy, không cần phân kỳ |
|---|---|---|---|---|
| M1 (không có râu CVD) | 49,7 % (2.012 tín hiệu) | 50,1 % (1.983) | +0,4 (−1,3..+2,3) | 49,5 % |
| M5 | 50,7 % (393) | 50,0 % (378) | −0,7 (−4,9..+3,2) | 50,7 % |
| M15 | 46,5 % (116) | 38,0 % (116) | −8,5 (−17,6..−0,1) | 46,3 % |

Ở M15 bản thân kém hơn theo đích 1:1 nhưng lại hơn theo đích 1:2 (+5,2; −3,5..+13,6) với 116 tín hiệu: nhiễu. Phân kỳ của bản 6 trên M1 (đứng riêng, R:R 1:2, có phí,
stop-loss qua râu): so giá bằng râu 470 lệnh, 7,2 lệnh / ngày, thắng 31,3 %, R −0,089, 9.661 $; so bằng thân 508 lệnh, 7,8 lệnh / ngày, thắng 32,1 %, R −0,068, 9.723 $
(hoà vốn 34,8 %). Không cách đo nào hơn cách nào, và không cách nào hơn mức ngẫu nhiên. Nến CVD của M5 / M15 dựng từ CVD cuối từng nến M1 nên râu CVD thật có thể dài hơn.

## 4m. Chỉ đánh đảo chiều tại zone, R:R 1:3 (2026-12-29)

`r25_zone_dao_chieu.py` → `out/zone_dao_chieu.txt`. Giai đoạn học, 65 phiên. Lệnh = tín hiệu bản 6 tại zone (cụm nến chạm zone, giá đóng cách mép zone không xa hơn stop-loss),
vào market ở giá mở nến kế nến xác nhận, phí 0,5 điểm, giờ cấm như bản 6. "Đảo chiều" = lệnh ngược hướng giá đi tới zone (20 nến trước cụm); "chuẩn" = thêm điều kiện cụm nến
tạo đáy / đỉnh mới của 20 nến (dòng chính, định nghĩa viết trước khi xem số). Hoà vốn: 26,0 % ở 1:3, 34,7 % ở 1:2.

| Nhóm | Lệnh | Mỗi ngày | Thắng 1:3 | R mỗi lệnh 1:3 (90 %) | 10.000 $ sau 1 tháng, 1:3 | Thắng 1:2 | 10.000 $, 1:2 |
|---|---|---|---|---|---|---|---|
| Đảo chiều chuẩn (dòng chính) | 169 | 2,6 | 24,3 % | −0,02 (−0,21..+0,19) | 9.973 | 34,3 % | 9.998 |
| Đảo chiều rộng | 287 | 4,4 | 27,5 % | +0,10 (−0,04..+0,27) | 10.240 | 35,5 % | 10.103 |
| – có bóng trap | 209 | 3,2 | 29,7 % | +0,20 (+0,02..+0,37) | 10.332 | 37,3 % | 10.177 |
| – phần không tạo cực trị mới | 118 | 1,8 | 32,2 % | +0,28 (−0,04..+0,62) | 10.267 | 37,3 % | 10.105 |
| Tại zone nhưng đi tiếp (đã phá qua zone) | 240 | 3,7 | 23,8 % | −0,04 (−0,22..+0,15) | 9.928 | 31,7 % | 9.919 |
| Không tại zone | 2.498 | 38,4 | 24,1 % | −0,03 (−0,08..+0,03) | 9.465 | 33,1 % | 9.483 |

Dòng chính không có lợi thế. Đảo chiều rộng có bóng trap là dòng khá nhất nhưng nửa sau dữ liệu chỉ thắng 26,0 % (bằng hoà vốn; nửa đầu 35,4 %), và là một trong khoảng 20 dòng đã xem.
Trái với dự đoán, phần "không tạo cực trị mới" lại hơn phần "chuẩn": mới là giả thuyết. Lệnh đảo chiều chuẩn: 50,9 % đi được ≥ 1R, 32,5 % ≥ 2R, 24,3 % chạm 3R.

## 4n. Ngoài zone, nến xác nhận bắt buộc có bóng hoặc chuỗi mất cân bằng (2026-12-30)

`r26_bong_ngoai_zone.py` → `out/bong_ngoai_zone.txt`. Giai đoạn học, 65 phiên, R:R 1:2, hoà vốn 34,7 %. Luật người học: lệnh không tại zone thì bên thắng, ngoài delta thuận và
nến đóng mạnh, phải có bóng phe thắng chạm thân hoặc chuỗi mất cân bằng; tại zone giữ nguyên. Lệnh không bóng trap vốn đã cần điều này nên luật chỉ bỏ lệnh bóng trap ngoài zone.
Máy đo không có file footprint NQ ⇒ đo bằng cách LỌC 1.489 lệnh bản 6 đọc lại từ `out/xem_lenh_v6.html` (số đọc lại khớp mục 4k); chưa đo biến thể "nến xác nhận thiếu bóng thì
chờ nến kế tiếp có bóng". "Tại zone" = cụm nến chạm zone và zone không xa hơn stop-loss, kể cả lệnh đang xếp ở mục khác:

| Nhóm | Lệnh cũ | Thắng cũ | Lệnh mới | Thắng mới | R mỗi lệnh cũ → mới | Phần bị loại |
|---|---|---|---|---|---|---|
| Cả ba bối cảnh | 1.489 | 32,7 % | 969 | 33,2 % | −0,036 → −0,015 | 520 lệnh, thắng 31,7 %, R −0,075 |
| Phá range rồi retest | 38 | 23,7 % | 18 | 22,2 % | −0,258 → −0,222 | 20 lệnh, thắng 25,0 % |
| Thuận cấu trúc | 1.198 | 32,4 % | 698 | 32,7 % | −0,049 → −0,036 | 500 lệnh, thắng 32,0 % |
| Tại zone | 253 | 35,6 % | 253 | 35,6 % | +0,059 | không lệnh nào |

Chưa cải thiện: phần giữ lại chỉ hơn phần bị loại 1,5 điểm phần trăm (90 %: −2,7..+5,6) và bản mới vẫn dưới hoà vốn (34,6 %). Nếu chỉ miễn cho mục "Tại zone" thì còn 866 lệnh,
thắng 32,4 %. Riêng lệnh bóng trap ngoài zone: nến xác nhận có bóng / chuỗi 237 lệnh, thắng 35,9 %, R +0,064 (90 %: −0,11..+0,24; hai nửa 33,1 / 40,0 %); không có 520 lệnh, thắng
31,7 %; hiệu +4,1 (−2,2..+10,5). Đối chứng ở nơi luật không áp: tại zone thì lệnh CÓ bóng / chuỗi lại kém hơn (30,3 % so với 38,0 %; hiệu −7,7; −15,0..−0,4); trên mọi tín hiệu bóng
trap là 34,8 % so với 34,0 %. Bóng / chuỗi ở nến xác nhận chưa tách được lệnh thắng với lệnh thua; mức +4,1 ngoài zone nằm trong nhiễu.

## 4o. Bản 7: sửa theo nhận xét vòng 4 — zone đứng trước, tại zone chỉ đánh đảo chiều (2026-12-30)

`r27_ban7.py` → `out/ban7_do.txt`; luật, phần mổ từng nhận xét và các phương án đã cân nhắc: SPEC-BAN7.md. Giai đoạn học, 65 phiên, R:R 1:2, hoà vốn 34,8 %.
Nguồn: nhận xét của người học trên 23 lệnh của trang bản 6 và 8 lệnh bỏ lỡ họ chỉ ra (`nhan-xet-lenh-v6-vong4.csv`). Tham số chọn để tái hiện nhận xét, không chọn theo tỉ lệ thắng.

Khớp nhận xét: đủ 8 / 8 lệnh bỏ lỡ (bản 6 không có lệnh nào); 28 / 29 lần chấm hướng tại zone được tái hiện (cách 20 nến của mục 4m: 20 / 29; lệch duy nhất của bản 7 là lệnh 561);
25 lệnh bản 6 được nhắc đều còn, trong đó lệnh 1 và lệnh 558 nay xác nhận sớm hơn 1 và 2 nến.

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Bản 6 vòng 6 | 1.489 | 22,9 | 14,25 | 32,7 % | −0,036 | −0,10..+0,03 | 9.568 |
| Tín hiệu bản 6, bối cảnh bản 7 | 1.331 | 20,5 | 14,0 | 31,8 % | −0,066 | −0,13..−0,00 | 9.293 |
| **Bản 7** | 2.162 | 33,3 | 12,75 | 32,2 % | −0,059 | −0,11..−0,01 | 8.964 |
| – có bóng trap | 1.667 | 25,6 | 12,25 | 32,9 % | −0,041 | −0,10..+0,02 | 9.443 |
| – không bóng trap (năm loại cũ) | 313 | 4,8 | 15,75 | 26,5 % | −0,214 | −0,35..−0,08 | 9.458 |
| – chỉ có retest zone đã phá | 182 | 2,8 | 14,75 | 35,7 % | +0,043 | −0,15..+0,26 | 10.063 |

Bản 7 trừ bản 6: thắng −0,5 điểm phần trăm (90 %: −2,2..+1,2), R −0,023 (−0,08..+0,03). Không cải thiện; cả hai dưới hoà vốn.

| Bối cảnh của bản 7 | Lệnh | Thắng | R mỗi lệnh | 90 % của R | Thắng nửa đầu / nửa sau |
|---|---|---|---|---|---|
| Tại zone (đảo chiều) | 667 | 32,4 % | −0,052 | −0,14..+0,03 | 34,3 / 31,4 % |
| Phá range rồi retest | 36 | 22,2 % | −0,349 | −0,73..+0,04 | 35,0 / 6,2 % |
| Thuận cấu trúc | 1.459 | 32,4 % | −0,056 | −0,12..+0,01 | 33,1 / 31,3 % |
| Không vào: tại zone nhưng đi tiếp | 375 | 34,9 % | +0,027 | −0,12..+0,19 | 38,8 / 32,8 % |
| Không vào: đang trong range | 470 | 31,9 % | −0,050 | −0,13..+0,04 | 32,1 / 31,6 % |
| Không vào: không có bối cảnh | 1.579 | 33,2 % | −0,032 | −0,09..+0,03 | 31,0 / 36,2 % |

**Đảo chiều hay đi tiếp tại zone.** Theo luật ghé zone của bản 7, đảo chiều trừ đi tiếp: −2,4 điểm phần trăm (−9,0..+3,4) trên tín hiệu bản 7; −7,7 (−13,9..−2,2) trên tín hiệu
bản 6; −3,5 (−7,3..+0,2) trên khoảng 8.000 nến xác nhận bất kỳ. Mục 4m (cách 20 nến) từng cho chiều ngược lại. Cùng 3.029 tín hiệu bản 6, mỗi ô = số lệnh (tỉ lệ thắng):

| Cách 20 nến của mục 4m ↓ · luật ghé zone → | Đảo chiều | Đi tiếp | Không tại zone | Cộng |
|---|---|---|---|---|
| Đảo chiều | 222 (33,8 %) | 53 (43,4 %) | 12 (33,3 %) | 287 (35,5 %) |
| Đi tiếp | 69 (27,5 %) | 171 (33,3 %) | 0 | 240 (31,7 %) |
| Ở trong zone suốt 20 nến | 2 | 2 | 0 | 4 |
| Không tại zone | 51 (19,6 %) | 28 (57,1 %) | 2.419 (33,1 %) | 2.498 (33,1 %) |
| Cộng | 344 (30,5 %) | 254 (38,2 %) | 2.431 (33,1 %) | 3.029 (33,2 %) |

Ở các lệnh mà hai cách gọi giống nhau, đảo chiều thắng 33,8 % và đi tiếp thắng 33,3 %: không chênh. Mọi chênh lệch — theo chiều nào cũng vậy — nằm ở khoảng 200 lệnh giáp ranh mà
hai cách xếp khác nhau. Chưa có bằng chứng rằng hướng lệnh tại zone đổi được tỉ lệ thắng. Riêng lệnh đảo chiều khi giá đóng đã xuyên qua zone (kiểu lệnh bỏ lỡ 11:50): 58 lệnh, thắng 10
(17,2 %), R −0,522 (−0,77..−0,26).

Từng thay đổi của tín hiệu, cộng dồn (lệnh mới thêm tính trên mọi bối cảnh):

| Thay đổi | Lệnh bỏ lỡ nhờ nó mà có | Lệnh mới | Thắng | R mỗi lệnh | 90 % của R |
|---|---|---|---|---|---|
| CVD của đỉnh lấy từ 3 nến trước | 06:00 | 38 | 36,8 % | +0,127 | −0,26..+0,54 |
| Nến xác nhận của bóng trap bỏ cửa râu 1/3 | 14:06, 11:50 | 181 | 30,4 % | −0,105 | −0,28..+0,08 |
| Bóng trap rộng (tâm hàng trong râu) | 09:16, 16:00 | 779 | 31,3 % | −0,106 | −0,18..−0,02 |
| Trap bị thò râu qua: đóng vượt mọi nến từ nến trap | 16:00 | 278 | 29,5 % | −0,157 | −0,28..−0,04 |
| Nến trap tự xác nhận | 12:01 | 291 | 34,7 % | +0,018 | −0,12..+0,16 |
| Bóng trap ở râu ngắn của nến hai râu | 16:00 | 78 | 41,0 % | +0,223 | −0,04..+0,48 |
| Retest zone đã phá, không cần bóng | 07:46, 19:02 | 183 | 35,5 % | +0,037 | −0,15..+0,25 |

Không dòng nào đạt "có dấu hiệu"; hai dòng (bóng trap rộng, trap bị thò râu qua) có cả khoảng 90 % nằm dưới 0. Trong các bối cảnh được vào, tắt riêng từng thay đổi cho R mỗi lệnh từ
−0,051 tới −0,070 (bản 7: −0,059). Đã thử và không lấy: bỏ luật huỷ nến trap (124 lệnh có thêm thắng 21,0 %, R −0,405); đệm stop-loss 0,25 / 1 / 2 điểm (R −0,044 / −0,041 / −0,038);
mỗi hướng một vị thế (1.784 lệnh, thắng 31,2 %, R −0,090).

Hạn chế: tám lệnh bỏ lỡ được chỉ ra sau khi đã thấy kết quả (cả tám đều thắng) và bảy lệnh nằm trong một ngày (02/07); zone chỉ có từ 30/06 nên 8 phiên đầu không có lệnh tại zone.
Bản 7 là bản khớp cách đọc của người học, chưa phải bản có lợi thế. Giai đoạn 2 vẫn chưa mở.

## 4p. Bản 8: sửa theo nhận xét trên trang bản 7 — một mục "Tại zone", tám thay đổi ở tín hiệu (2026-12-31)

`r28_ban8.py` → `out/ban8_do.txt`; luật, phần mổ từng nhận xét, phương án đã cân nhắc: SPEC-BAN8.md. Giai đoạn học, 65 phiên, R:R 1:2, hoà vốn 34,9 %.
Nguồn: nhận xét của người học trên 14 lệnh của trang bản 7 (`nhan-xet-lenh-v7-vong1.csv`), một lệnh bỏ lỡ, và lời dặn gộp mọi lệnh tại zone vào một mục.
Tham số chọn để tái hiện nhận xét, không chọn theo tỉ lệ thắng.

Khớp nhận xét: 14 / 15 ca kiểm (ca chưa đạt: lệnh 748 — zone chỉ hết hiệu lực từ 23:17, năm phút sau nến xác nhận của lệnh); 8 / 8 lệnh bỏ lỡ của vòng 4 còn nguyên;
25 / 25 lệnh tại zone đã được chấm đúng ở hai vòng nằm ở mục Tại zone.

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| Bản 7 | 2.162 | 33,3 | 12,75 | 32,2 % | −0,059 | −0,11..−0,01 | 8.964 |
| Bản 7, tại zone cả hai hướng | 1.061 | 16,3 | 13,0 | 33,4 % | −0,022 | −0,10..+0,05 | 9.812 |
| **Bản 8** | 2.374 | 36,5 | 12,5 | 33,4 % | −0,028 | −0,08..+0,03 | 9.461 |
| – Tại zone (một mục) | 754 | 11,6 | 12,5 | 35,8 % | +0,048 | −0,04..+0,14 | 10.294 |
| – Phá range rồi retest | 42 | 0,6 | 12,6 | 26,2 % | −0,232 | −0,59..+0,11 | 9.921 |
| – Thuận cấu trúc | 1.578 | 24,3 | 12,5 | 32,4 % | −0,059 | −0,12..+0,01 | 9.246 |
| Không vào: zone đã thành vùng giá trị | 283 | 4,4 | 12,75 | 30,0 % | −0,113 | −0,23..+0,01 | 9.741 |
| Không vào: đang trong range | 518 | 8,0 | 12,5 | 33,2 % | −0,024 | −0,12..+0,08 | 9.900 |
| Không vào: không có bối cảnh | 1.707 | 26,3 | 12,5 | 32,5 % | −0,059 | −0,12..−0,00 | 9.189 |
| Bản 8, một vị thế một lúc | 1.811 | 27,9 | 12,75 | 33,0 % | −0,038 | −0,09..+0,02 | 9.449 |

Bản 8 trừ bản 7: thắng +1,2 điểm phần trăm (90 %: −0,1..+2,4), R +0,031 (−0,01..+0,07). Tại zone bản 8 trừ tại zone bản 7 (cả hai hướng): +2,4 điểm phần trăm (+0,7..+4,2),
R +0,070 (+0,02..+0,12). Mục Tại zone thắng trên hoà vốn ở cả hai nửa (36,6 % và 35,3 %) nhưng cận dưới khoảng 90 % của R còn dưới 0: chưa đạt "có dấu hiệu".

**Tám thay đổi ở tín hiệu** (số trong ngoặc = lệnh sinh ra thay đổi): 1 cửa delta của nến xác nhận, |delta| ≥ 5 % trung bình 20 nến (740) · 2 biên độ trung bình 20 nến từ 30 điểm thì
đứng ngoài (740) · 3 nến xác nhận mạnh không cần đóng vượt thân nến trap (742) · 4 stop-loss luôn sau bóng trap (742) · 5 nến trap tự xác nhận khi có bóng phe thắng chạm thân (762) ·
6 chờ nến xác nhận tới 8 nến, nến chưa đạt "bên thắng" thì tìm tiếp (lệnh bỏ lỡ 05:44) · 7 luật huỷ nến trap nới 1 điểm (768) · 8 retest zone đã phá phải có bóng phe thua bị kẹt (766).
Bỏ riêng từng thay đổi khỏi bản 8: R các lệnh được vào từ −0,024 tới −0,044 — không thay đổi nào tách được khỏi nhiễu. Lệnh có thêm nhờ thay đổi 5 (199 lệnh, thắng 32,2 %, R −0,116),
6b (189 lệnh, 31,2 %, −0,083) và 7 (84 lệnh, 27,4 %, −0,202) nằm dưới hoà vốn.

**Trong mục Tại zone** (để phân tích, bản 8 không lọc theo): ngược hướng giá tới 443 lệnh, thắng 36,8 %, R +0,068; cùng hướng 311 lệnh, 34,4 %, +0,020; chênh +2,4 điểm phần trăm
(−4,9..+9,1) — không tách được. Ba dòng có cận dưới khoảng 90 % trên 0: nến xác nhận đóng còn ở phía giá tới (249 lệnh, 41,0 %, +0,209, +0,07..+0,35); zone chưa bị giá đóng cửa
xuyên qua lần nào (204 lệnh, 39,2 %, +0,151, +0,00..+0,30); chỉ có retest zone đã phá kèm bóng phe thua bị kẹt (47 lệnh, 48,9 %, +0,460, +0,11..+0,79). Ba dòng trong hơn chục dòng
soi cùng lúc trên dữ liệu đã dùng để viết luật — ghi lại để theo dõi, không phải kết quả kiểm định.

**Zone đã thành vùng giá trị** (luật tạm từ lệnh 748: giá đóng cửa đổi bên qua zone ≥ 4 lần VÀ đã có range đẹp M1 được xác nhận đè lên zone): 81 / 627 zone hết hiệu lực trước hạn;
283 lệnh bị loại ở 37 zone, 26 phiên. Zone còn hiệu lực trừ zone đã hết hiệu lực: thắng +5,8 điểm phần trăm (+1,0..+10,5), R +0,162 (+0,02..+0,29). Bỏ điều kiện range thì lệnh 748 bị
loại nhưng 9 / 25 lệnh đã chấm đúng bị loại theo.

**Stop-loss ngay tại bóng trap** (câu hỏi ở nhận xét lệnh 759). Giữ nguyên từng lệnh, chỉ dời stop-loss, đích = 2 lần stop-loss; 562 lệnh tại zone có bóng trap chấm được ở mọi cách đặt:

| Stop-loss | SL giữa | Thắng | R mỗi lệnh | 10.000 $ sau 1 tháng | R so với đang dùng (90 %) |
|---|---|---|---|---|---|
| qua râu xa nhất + 1 điểm | 14,0 | 35,1 % | +0,048 | 10.219 | −0,005 (−0,05..+0,05) |
| mép ngoài của bóng + 2 điểm | 12,75 | 35,1 % | +0,030 | 10.137 | −0,023 (−0,05..+0,01) |
| **mép ngoài của bóng + 1 điểm (đang dùng)** | 11,75 | 35,9 % | +0,053 | 10.240 | |
| mép ngoài + 0,5 điểm | 11,25 | 35,9 % | +0,047 | 10.215 | −0,005 (−0,04..+0,02) |
| mép ngoài + 1 tick | 11,0 | 35,1 % | +0,019 | 10.087 | −0,034 (−0,08..+0,01) |
| ngay mép ngoài của bóng | 10,75 | 35,4 % | +0,028 | 10.129 | −0,024 (−0,08..+0,02) |
| giữa hàng của bóng | 10,0 | 35,6 % | +0,020 | 10.092 | −0,033 (−0,09..+0,02) |
| mép trong của bóng | 9,0 | 35,2 % | −0,005 | 9.976 | −0,058 (−0,13..+0,01) |

Tại zone: kéo stop-loss sát bóng không tốt lên, hơi xấu đi trong vùng nhiễu. Nhóm rộng xấu đi rõ: mọi lệnh bóng trap được vào (1.831 lệnh) + 1 tick R −0,023 (−0,04..−0,00), mép trong
−0,050 (−0,09..−0,02); mọi tín hiệu bóng trap (3.701 lệnh) + 1 tick −0,022 (−0,03..−0,01), ngay mép ngoài −0,017 (−0,03..−0,00), mép trong −0,035 (−0,06..−0,01). Riêng lệnh 759 thì
đệm từ 0,5 điểm trở xuống sẽ thắng. Kết luận: giữ mép ngoài của bóng + 1 điểm.

Hạn chế: mọi ca kiểm nằm trong ba ngày (30/06 – 02/07) và được chấm sau khi đã thấy giá chạy; lệnh 748, 744, 743 còn chờ người học nói rõ (SPEC-BAN8.md mục 8); lệnh 496 và 561 của
bản 6 (đã chấm đúng, từng thắng) nay thua vì stop-loss luôn sau bóng. Bản 8 là bản khớp cách đọc của người học, chưa phải bản có lợi thế. Giai đoạn 2 vẫn chưa mở.

## 4q. Bản 9: chỉ lệnh tại zone, tại zone chỉ vào lệnh đảo chiều (2027-01-02)

`r29_ban9.py` → `out/ban9_do.txt`; luật, sổ luật gom từ toàn bộ nhận xét, bảng đối chiếu: SPEC-BAN9.md. Giai đoạn học, 65 phiên, R:R 1:2, hoà vốn 35,0 %.
Nguồn: ảnh lệnh 699 của trang bản 8 (sell tại zone hỗ trợ, liền sau lệnh buy đã được chấm đúng) và lời dặn: đọc lại toàn bộ nhận xét, đối chiếu từng lệnh tại zone,
tắt hết lệnh không ở zone và không báo cáo gì về chúng. Từ mục này trở đi KET-QUA.md chỉ ghi số đo của lệnh tại zone.

**Bản 8 sai ở đâu:** lời dặn "gom chung lại tại zone" chỉ nói về cách chia mục trên trang; bản 8 hiểu thành lệnh đi tiếp qua zone cũng được vào, nên 11 lệnh người học đã chấm
sai hướng / không khuyến khích lại nằm ở mục Tại zone. Bản 9: tín hiệu giữ nguyên của bản 8; được vào = tại zone còn hiệu lực + lệnh ngược hướng giá đã đi tới zone (từ trên → buy,
từ dưới → sell).

**Sửa cách tính "giá tới từ phía nào":** giá chỉ được coi là đã rời zone khi có 3 nến liên tiếp đóng cửa xa zone hơn một lần chiều cao zone (bản 7, 8: một nến). Sinh ra từ lệnh 743
("giá phá quá zone nhưng chưa tạo thành move đi quá hẳn zone"): hai nến 21:45 và 21:58 ngày 01/07 mỗi nến đóng dưới ngưỡng vài điểm rồi giá bật lên, làm bản 7, 8 đảo nhầm hướng.
Chọn 3 nến theo 37 lần người học chấm hướng tại zone: 2 – 10 nến đều tái hiện 36 / 37 (một nến: 34 / 37), không chọn theo tỉ lệ thắng.

**Đối chiếu mọi lệnh tại zone đã nhận xét** (42 dòng của ba vòng, 41 dòng được chấm): trang bản 8 đạt 28 / 41, trang bản 9 đạt 38 / 41. Ba dòng chưa đạt: lệnh 561 bản 6
(buy 07:59 ngày 02/07, "vào lệnh chính xác" nhưng là lệnh đi tiếp → đã tắt); lệnh 744 bản 7 (hướng buy nay đúng luật, nhưng nến 22:10 delta +2 và nến 22:12 thì stop-loss 42,75 điểm);
lệnh 748 bản 7 (zone chỉ hết hiệu lực từ 23:17, lệnh ở 23:12).

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| **Bản 9: tại zone, lệnh đảo chiều** | 479 | 7,4 | 12,5 | 37,0 % | +0,073 | −0,03..+0,18 | 10.281 |
| – một vị thế một lúc | 417 | 6,4 | 12,0 | 36,9 % | +0,074 | −0,03..+0,17 | 10.248 |
| Đã tắt: tại zone, lệnh cùng hướng giá đã đi tới | 348 | 5,4 | 13,0 | 34,5 % | +0,027 | −0,13..+0,19 | 10.076 |
| Đã tắt: zone đã thành vùng giá trị | 323 | 5,0 | 13,0 | 29,4 % | −0,126 | −0,23..−0,02 | 9.671 |
| Để đối chiếu: mục Tại zone của trang bản 8 | 754 | 11,6 | 12,5 | 35,8 % | +0,048 | −0,04..+0,14 | 10.294 |

Lệnh đảo chiều trừ lệnh cùng hướng: thắng +2,5 điểm phần trăm (90 %: −4,2..+9,0), R +0,046 (−0,16..+0,24) — không tách được khỏi nhiễu; bản 9 làm theo cách đọc của người học,
số đo không chứng minh luật này. Bản 9 thắng trên hoà vốn ở cả hai nửa (38,4 % và 36,1 %) nhưng cận dưới khoảng 90 % của R còn dưới 0: chưa đạt "có dấu hiệu".

Lát cắt trong 479 lệnh (soi sau, để biết chỗ cần review, không phải kết quả kiểm định): nến xác nhận đóng đã xuyên qua zone 63 lệnh, 22,2 %, R −0,39 (−0,65..−0,12); không bóng trap
52 lệnh, 25,0 %, −0,26; zone đã bị xuyên từ 4 lần 111 lệnh, 31,5 %, −0,10; nến xác nhận đóng còn ở phía giá tới 230 lệnh, 40,9 %, +0,20 (+0,04..+0,37); zone chưa bị xuyên lần nào
134 lệnh, 42,5 %, +0,24 (+0,04..+0,44).

Hạn chế: mọi nhận xét nằm trong bốn ngày và được chấm sau khi đã thấy giá chạy; bằng chứng "retest zone đã phá" trong tín hiệu bản 8 vẫn tính zone bị phá theo luật một nến
(sửa thì mất lệnh 746 đã chấm "Vào đúng"); giai đoạn 2 vẫn chưa mở.

## 4r. Bản 10: sửa theo 39 lệnh nhận xét trên trang bản 9 (2027-01-02)

`r31_ban10.py` → `out/ban10_do.txt`; luật, bảng mổ từng lệnh, hệ quả: SPEC-BAN10.md. Giai đoạn học, 65 phiên, R:R 1:2 (người học chốt), hoà vốn 35,1 %, chỉ lệnh đảo chiều tại zone.

**Chín luật mới:** stop-loss ngay trên giá chấm bóng trap (+1 tick) · nến xác nhận nhận thêm nhờ delta mạnh · test xong chuỗi mất cân bằng rồi đóng mạnh hẳn thì vào · retest zone đã phá
phải chỉ ra bóng của bên thua ("nến chạm zone" tự nó không phải tín hiệu) · trần stop-loss 1,6 lần biên độ trung bình khi biên độ lớn · ba lệnh thua liên tiếp thì bỏ zone · một lần thất bại
một lệnh · zone bị chạm quá 120 nến M1 thì bỏ · momentum đi tới zone đang mạnh thì không đánh ngược. Mốc chọn theo ca đã chấm: khớp 63 / 64 nhận xét của bốn vòng (bản 9: 43 / 64).

| | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| **Bản 10** | 381 | 5,9 | 11,5 | 40,4 % | +0,168 | +0,03..+0,32 | 10.517 |
| Bản 9 | 479 | 7,4 | 12,5 | 37,0 % | +0,073 | −0,03..+0,18 | 10.281 |
| **Ngày chưa nhận xét** (44 phiên): bản 10 | 329 | 7,5 | 11,0 | 37,4 % | +0,071 | −0,05..+0,19 | 10.280 |
| – bản 9 | 426 | 9,7 | 12,25 | 36,6 % | +0,059 | −0,03..+0,16 | 10.302 |
| Ngày đã nhận xét (21 phiên): bản 10 | 52 | 2,5 | 16,6 | 59,6 % | +0,781 | +0,35..+1,04 | 11.015 |
| – bản 9 | 53 | 2,5 | 14,75 | 39,6 % | +0,179 | −0,45..+0,73 | 10.237 |

**Mức tăng nằm gần hết ở những ngày đã nhận xét**, tức là những ngày dùng để viết luật. Ở ngày chưa nhận xét: bản 10 trừ bản 9 +0,8 điểm phần trăm (90 %: −2,0..+3,5), không tách được khỏi 0.
Ba lệnh thua thì bỏ zone: 69 lệnh bị bỏ thắng 36,2 %, không tệ hơn lệnh được giữ — luật giữ vốn, không phải luật tăng lãi. Stop-loss sát bóng: cùng 359 tín hiệu, 39,6 % ở cả hai cách đặt.
Chưa có gì được kiểm định; giai đoạn 2 chưa mở.

## 4s. Bản 10 trên dữ liệu mới 06/08 → 31/12/2026 (2027-01-02)

Luật giữ nguyên; `r32_du_lieu_moi.py` → `out/ban10_du_lieu_moi.txt`. R:R 1:2, 25 $ mỗi lệnh, tài khoản 10.000 $, tháng = 21 phiên.

| Đoạn | Phiên | Lệnh | Lệnh/ngày | Thắng | Hoà vốn | R mỗi lệnh | 90 % của R | Sau 1 tháng |
|---|---|---|---|---|---|---|---|---|
| Toàn bộ | 105 | 775 | 7,4 | 35,4 % | 34,9 % | +0,024 | −0,05..+0,10 | 10.093 |
| 06/08 → 17/08 | 8 | 0 | – | – | – | – | – | chưa đủ phiên trước để có zone |
| 18/08 → 16/10 (đã dùng để đo khi viết luật) | 44 | 326 | 7,4 | 37,1 % | 35,2 % | +0,063 | −0,06..+0,19 | 10.245 |
| **19/10 → 31/12 (chưa từng chấm)** | 53 | 449 | 8,5 | **34,1 %** | 34,6 % | −0,004 | −0,10..+0,08 | 9.980 |

Trên đoạn chưa từng chấm, bản 10 chỉ hoà vốn: **không thấy lợi thế**. Cả giai đoạn: chuỗi thua dài nhất 13 lệnh, lùi sâu nhất 35,9R.
Đối chiếu bộ đệm cũ ở đoạn trùng: 323 lệnh trùng (cũ 329, mới 326), cả 323 cùng stop-loss và cùng kết quả. Lịch tin đỏ chỉ có từ 18/10.
Giai đoạn từ 19/10 đã mở với bản 10, không còn là dữ liệu mù; kiểm mù tiếp theo cần NQ từ 2027-01-03.

**Trang review toàn bộ** (`ve_v10_tat_ca.py`, 18/06 → 31/12/2026, 830 lệnh; 381 lệnh giai đoạn học trùng khít trang bản 10 cũ): ngày chưa nhận xét lên đầu, mới nhất trước; thêm mục "Chuỗi thua".
Có 48 chuỗi từ 4 lệnh thua, gồm 290 lệnh, dài nhất 13. Xáo ngẫu nhiên thứ tự 830 lệnh cho 41 – 54 chuỗi (trung vị 47), dài nhất 10 – 18: số chuỗi và độ dài không khác may rủi.
47 / 48 chuỗi trải qua nhiều zone; 39 / 48 có một zone thua từ 3 lệnh. Luật bỏ zone đếm lệnh đã đóng nên lệnh đang mở cùng lúc vẫn lọt (chuỗi 22: 5 lệnh một zone).

## 5. Thiếu gì để đi tiếp

Dữ liệu NQ mịn hơn 1 phút. Mở chart NQ khung **5 giây** (hoặc 10 giây) trên Quantower, nạp càng nhiều ngày càng tốt (ít nhất
30 ngày), chạy indicator Footprint Export như mọi lần, để file vào `data-export/data-footprint/`. Có dữ liệu này mới chấm được
lệnh limit đặt đúng một giá và lệnh vào lúc phá mức với stop-loss 1–3 điểm, và mới mổ được từng lệnh thua ở mức giây.

Cho luật trap (mục 4d): dữ liệu NQ M1 có footprint **sau 11/12/2026** (càng nhiều tuần càng tốt, ít nhất 6 tuần) để kiểm mù giả
thuyết "trap + phân kỳ CVD trong giờ Âu" — khoảng 1,1–1,4 lệnh / ngày nên cần ≥ 30 phiên mới có ~40 lệnh.

Cho thuật toán tổng thể (mục 4e): thêm dữ liệu M1 cùng loại sẽ không đổi được kết luận — 94 biến bối cảnh đã đo đều không tách
được lệnh thắng thua. Muốn đi tiếp cần **thông tin khác loại**: nhận xét của người học trên các lệnh ở `out/xem_lenh_v3.html`
(đặc biệt lệnh hạng A thua và lệnh thắng họ cho là "đẹp") để tìm thứ họ nhìn thấy mà bản mã hoá chưa có, hoặc dữ liệu mịn hơn 1 phút.

## 6. Chạy lại

```
cd corven-ea/scalp
python -m pytest tests -q        # 2.923 test (chưa kể sổ M5): bộ chấm sim.py, trap.py, v2.py, v5.py, cau_truc.py, vung.py, v6.py, bc.py, gio.py, v7.py, bc7.py, v8.py, bc8.py, v9.py, bc9.py, v10.py, bc10.py, phần đo r24 – r29 và r31, trang review
python r0_ceiling.py 3.0         # trần của vào market         python r1_mo_sl.py 3.0   # mổ lệnh thua bản gốc
python r2_pha.py                 # họ luật phá cực trị          python r3_mo_sl_pha.py   # mổ lệnh thua luật lệnh stop
python r6_mo_sl_b.py             # mổ lệnh thua luật B          python r5_kiem.py DEV    # hai giai đoạn: DEV | LOCK
python r7_sl_vung.py             # stop-loss sau khu vực an toàn
python ve_sl.py                  # vẽ 2.995 lệnh thua bản gốc -> out/xem_lenh_thua.html (mở bằng trình duyệt)
python r10_trap.py               # trap + nến xác nhận, test chuỗi, đối chứng      python r11_mo_sl_trap.py A   # mổ lệnh thua (A | B)
python r12_bien_the.py           # biến thể          python r13_vung_chac.py      # độ vững của trap + phân kỳ CVD
python r14_kiem_trap.py DEV      # 6 luật đóng băng (LOCK đã chấm một lần, script không cho chấm lại)
python r15_mo_sl_luat_chinh.py DEV   # mổ từng stop-loss của luật chính (DEV | LOCK)
python ve_trap.py                # trang xem lệnh luật chính -> out/xem_lenh_trap.html; thêm LOCK -> out/xem_lenh_trap_kiem_mu.html
python r18_review.py             # 10 vòng review bản 2 trên giai đoạn học -> out/review_10_vong.txt
python r16_tong_the.py DEV       # bảng tổng thể bản 3 theo hạng / setup (LOCK đã chấm một lần, script không cho chấm lại)
python r17_doi_chieu_cu.py       # đối chiếu với lệnh bản gốc
python ve_v2.py                  # trang xem lệnh bản 3 -> out/xem_lenh_v3.html; thêm LOCK -> out/xem_lenh_v3_giai_doan_2.html
python ve_v2.py DEV 4            # trang xem lệnh bản 4 -> out/xem_lenh_v4.html
python r19_ban5.py               # đo từng thay đổi của bản 5 trên giai đoạn học -> out/ban5_do.txt
python ve_v5.py                  # trang xem lệnh bản 5 -> out/xem_lenh_v5.html
python r20_cau_truc.py           # số mô tả cấu trúc thị trường -> out/cau_truc_do.txt      python r20_vung.py   # range, zone -> out/vung_do.txt
python r22_ban6.py               # bản 6: tín hiệu + bối cảnh + giờ cấm, giai đoạn học -> out/ban6_do.txt
python r23_vong1.py              # vòng cải tiến 1 của bản 6 -> out/ban6_vong1.txt
python ve_v6.py                  # trang xem lệnh bản 6 -> out/xem_lenh_v6.html
python r24_phan_ky_rau.py        # phân kỳ CVD: so đỉnh đáy bằng râu hay thân nến -> out/phan_ky_rau.txt
python r25_zone_dao_chieu.py     # chỉ đánh đảo chiều tại zone, R:R 1:3 và 1:2 -> out/zone_dao_chieu.txt
python r26_bong_ngoai_zone.py     # ngoài zone bắt buộc bóng / chuỗi ở nến xác nhận -> out/bong_ngoai_zone.txt (đọc out/xem_lenh_v6.html, không cần bộ đệm)
python r27_ban7.py               # bản 7: sửa theo nhận xét vòng 4 (zone đứng trước, bóng trap nới), giai đoạn học -> out/ban7_do.txt
python ve_v7.py                  # trang xem lệnh bản 7 -> out/xem_lenh_v7.html
python r28_ban8.py               # bản 8: sửa theo nhận xét trên trang bản 7 (một mục Tại zone, tám thay đổi tín hiệu, stop-loss tại bóng trap), giai đoạn học -> out/ban8_do.txt
python ve_v8.py                  # trang xem lệnh bản 8 -> out/xem_lenh_v8.html
python r29_ban9.py               # bản 9: chỉ lệnh tại zone, chỉ đảo chiều; đối chiếu mọi lệnh tại zone đã nhận xét, giai đoạn học -> out/ban9_do.txt
python ve_v9.py                  # trang xem lệnh bản 9 (một mục Tại zone) -> out/xem_lenh_v9.html
python r31_ban10.py              # bản 10: sửa theo nhận xét trên trang bản 9; mổ từng lệnh, tách ngày đã / chưa nhận xét, giai đoạn học -> out/ban10_do.txt
python r32_du_lieu_moi.py dung   # bộ đệm riêng cho dữ liệu 06/08 → 31/12/2026; chạy lại không có "dung" để chấm bản 10
python ve_v10_tat_ca.py --dung  # bộ đệm 18/06 → 31/12/2026; chạy lại không có "--dung" để ra out/xem_lenh_v10_tat_ca.html
python ve_v10.py                 # trang xem lệnh bản 10 -> out/xem_lenh_v10.html
```

`sim.py` chấm lệnh market / limit / stop hai kịch bản · `feat.py` bối cảnh lúc vào lệnh · `pha.py`, `luat.py` luật phá cực trị ·
`bong.py` bóng · `trap.py`, `luat_trap.py` luật trap · `v2.py` thuật toán tổng thể bản 3 và bản 4 · `v5.py` bản 5 · `rv.py` khung đo của các vòng review ·
`cau_truc.py` cấu trúc thị trường · `range_dep.py` range đẹp · `vung.py` range và zone · `v6.py` tín hiệu bản 6 · `bc.py` bối cảnh · `gio.py` giờ cấm ·
`v7.py` tín hiệu bản 7 · `bc7.py` bối cảnh bản 7 (ghé zone) · `v8.py` tín hiệu bản 8 · `bc8.py` bối cảnh bản 8 (một mục Tại zone, zone đã thành vùng giá trị) ·
`bc9.py` bối cảnh bản 9 (chỉ tại zone, chỉ đảo chiều, ghé zone với 3 nến liên tiếp) · `v9.py` bảng lệnh bản 9 ·
`v10.py` tín hiệu bản 10 và hai luật theo thứ tự thời gian · `bc10.py` bối cảnh bản 10 (thêm: giá ở zone quá lâu, momentum mạnh).
Cần bộ đệm của `corven-ea/engine` (`ctx.py NQ`, `trig.py NQ`) và bộ đệm M1 của `quantower-tpo-suite/research/vung_manh_m5_2026-12-15`.
