# Scalping NQ với stop-loss dưới 4 điểm — kết quả (2026-12-26)

**Yêu cầu:** R:R 1:2, stop-loss dưới 4 điểm (thường 1–3 điểm), giữ số lệnh, tăng tỉ lệ thắng bằng cách mổ từng lệnh thua.
**Dữ liệu:** chỉ NQ trong `data-export/`, nến 1 phút có footprint, 18/06 → 11/12/2026 (đã bù giá chỗ nối hợp đồng tháng 9).
Tìm luật trên 18/06 → 16/10 (65 phiên); 19/10 → 11/12 (40 phiên) để kiểm mù, **đã mở đúng một lần** cho các luật ở mục 4.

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

## 5. Thiếu gì để đi tiếp

Dữ liệu NQ mịn hơn 1 phút. Mở chart NQ khung **5 giây** (hoặc 10 giây) trên Quantower, nạp càng nhiều ngày càng tốt (ít nhất
30 ngày), chạy indicator Footprint Export như mọi lần, để file vào `data-export/data-footprint/`. Có dữ liệu này mới chấm được
lệnh limit đặt đúng một giá và lệnh vào lúc phá mức với stop-loss 1–3 điểm, và mới mổ được từng lệnh thua ở mức giây.

## 6. Chạy lại

```
cd corven-ea/scalp
python -m pytest tests -q        # 237 test của bộ chấm sim.py
python r0_ceiling.py 3.0         # trần của vào market         python r1_mo_sl.py 3.0   # mổ lệnh thua bản gốc
python r2_pha.py                 # họ luật phá cực trị          python r3_mo_sl_pha.py   # mổ lệnh thua luật lệnh stop
python r6_mo_sl_b.py             # mổ lệnh thua luật B          python r5_kiem.py DEV    # hai giai đoạn: DEV | LOCK
python r7_sl_vung.py             # stop-loss sau khu vực an toàn
python ve_sl.py                  # vẽ 2.995 lệnh thua bản gốc -> out/xem_lenh_thua.html (mở bằng trình duyệt)
```

`sim.py` chấm lệnh market / limit / stop hai kịch bản · `feat.py` bối cảnh lúc vào lệnh · `pha.py`, `luat.py` luật phá cực trị.
Cần bộ đệm của `corven-ea/engine` (`ctx.py NQ`, `trig.py NQ`) và bộ đệm M1 của `quantower-tpo-suite/research/vung_manh_m5_2026-12-15`.
