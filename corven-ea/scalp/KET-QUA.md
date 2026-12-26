# Scalping NQ với stop-loss dưới 4 điểm — kết quả (2026-12-26)

**Yêu cầu:** R:R 1:2, stop-loss dưới 4 điểm (thường 1–3 điểm), giữ số lệnh, tăng tỉ lệ thắng bằng cách mổ từng lệnh thua.
**Dữ liệu:** chỉ NQ trong `data-export/`, nến 1 phút có footprint, 18/06 → 11/12/2026 (đã bù giá chỗ nối hợp đồng tháng 9).
Tìm luật trên 18/06 → 16/10 (65 phiên); 19/10 → 11/12 (40 phiên) để kiểm mù, **đã mở hai lần**: một lần cho các luật ở mục 4,
một lần cho các luật trap ở mục 4d. Giai đoạn này không còn "mù" nữa — luật mới phải kiểm trên dữ liệu NQ sau 11/12.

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

## 5. Thiếu gì để đi tiếp

Dữ liệu NQ mịn hơn 1 phút. Mở chart NQ khung **5 giây** (hoặc 10 giây) trên Quantower, nạp càng nhiều ngày càng tốt (ít nhất
30 ngày), chạy indicator Footprint Export như mọi lần, để file vào `data-export/data-footprint/`. Có dữ liệu này mới chấm được
lệnh limit đặt đúng một giá và lệnh vào lúc phá mức với stop-loss 1–3 điểm, và mới mổ được từng lệnh thua ở mức giây.

Cho luật trap (mục 4d): dữ liệu NQ M1 có footprint **sau 11/12/2026** (càng nhiều tuần càng tốt, ít nhất 6 tuần) để kiểm mù giả
thuyết "trap + phân kỳ CVD trong giờ Âu" — khoảng 1,1–1,4 lệnh / ngày nên cần ≥ 30 phiên mới có ~40 lệnh.

## 6. Chạy lại

```
cd corven-ea/scalp
python -m pytest tests -q        # 237 test của bộ chấm sim.py + 210 test của trap.py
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
```

`sim.py` chấm lệnh market / limit / stop hai kịch bản · `feat.py` bối cảnh lúc vào lệnh · `pha.py`, `luat.py` luật phá cực trị ·
`bong.py` bóng · `trap.py`, `luat_trap.py` luật trap.
Cần bộ đệm của `corven-ea/engine` (`ctx.py NQ`, `trig.py NQ`) và bộ đệm M1 của `quantower-tpo-suite/research/vung_manh_m5_2026-12-15`.
