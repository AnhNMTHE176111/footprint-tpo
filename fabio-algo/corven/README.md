# Bot zone Fabio + xác nhận footprint CORVEN (NQ M1)

- Luật: [SPEC-V2.md](SPEC-V2.md) (Fable). Cài đặt: `corven_bot.py`; test: `test_corven_bot.py`, `test_round_rules.py`, `check_v2.py`.
- Tín hiệu footprint lấy từ lõi C# OrderFlowBubbles thật (`signals/`), dữ liệu gộp A+B bằng `merge_ab.py`.
- Vòng tối ưu chỉ trên TRAIN 2026-09-16 → 11-06: `python round_train.py <cache> <vòng>`.

## Kết quả

| | Lệnh | WR | R/lệnh sau phí | So với vào ngẫu nhiên |
|---|---|---|---|---|
| TRAIN vòng 0 | 50 | 40 % | +0,125 | vị trí 81 %, chưa vượt phân vị 95 |
| TRAIN vòng 1 (không nhận) | 26 | 58 % | +0,633 | vị trí 99 % |
| **TEST** 11-09 → 12-02 (vòng 0, chạy một lần) | 27 | 33 % | **−0,035** | vị trí 51 % (bằng trung vị ngẫu nhiên) |

- Vòng 0: mổ 30 SL ([VONG-0-MO-SL.md](rounds/vong0/VONG-0-MO-SL.md)).
- Vòng 1: Fable đề xuất "không vào khi cấu trúc M1 còn ngược hướng lệnh" ([DE-XUAT.md](rounds/vong1/DE-XUAT.md)); còn 26 < 30 lệnh nên không nhận và dừng ([KET-LUAN.md](rounds/vong1/KET-LUAN.md)).
- TEST: [ket-qua.md](rounds/TEST/ket-qua.md). Kết luận theo luật đã chốt: **không đủ mẫu để kết luận**; số đo được ngang vào lệnh ngẫu nhiên, không có dấu hiệu lợi thế.
- Hash các file đóng băng trước TEST: [DONG-BANG.md](rounds/DONG-BANG.md).

## Giai đoạn 2 — thêm vòng mổ SL theo yêu cầu người học (SPEC-V2 mục 13)

| Cấu hình | TRAIN | TEST lần 2 (không mù) |
|---|---|---|
| Vòng 0 (bản gốc) | 50 lệnh, +0,125R, Tổng +6,2R | 27 lệnh, −0,035R |
| Vòng 1: + cấu trúc M1 (không cản tàu) | 26 lệnh, +0,633R, Tổng +16,5R | 12 lệnh, −0,034R |
| **Vòng 2: + stacked mới phải kèm hấp thụ/kiệt sức/stop hunt** (bản cuối) | **20 lệnh, WR 70 %, +0,984R, Tổng +19,7R** | **8 lệnh, 3 TP / 5 SL, +0,089R** |
| Vòng 3: + mốc đổi vai (không nhận) | 27 lệnh, Tổng +15,4R (giảm) | — |

- Mổ SL: [vòng 2](rounds/vong2/VONG-2-MO-SL.md), [vòng 3](rounds/vong3/VONG-3-MO-SL.md); đề xuất của Fable: [vòng 2](rounds/vong2/DE-XUAT.md), [vòng 3](rounds/vong3/DE-XUAT.md); [kết luận vòng 3](rounds/vong3/KET-LUAN.md).
- Dừng sau vòng 3 (mục 13.6): còn đúng 20 lệnh nên luật lọc nào cũng không nhận được, hướng nới duy nhất có nguồn đã thất bại.
- TEST lần 2: [ket-qua.md](rounds/TEST2/ket-qua.md), chart từng lệnh ở `rounds/TEST2/sl`, `rounds/TEST2/tp`. Cả ba cấu hình đều "không đủ mẫu"; R/lệnh của từng cấu hình bằng đúng trung vị vào lệnh ngẫu nhiên (vì cùng số lệnh thắng), tức **chưa có dấu hiệu lợi thế ngoài TRAIN**.
- Bài học cho người trade tay: [HOC-TU-SL.md](HOC-TU-SL.md).
- Kiểm tra mù thật: chỉ trên dữ liệu NQ mới (≥ 2026-12-03) chưa ai xem, chạy `run_test2.py`-kiểu với cấu hình vòng 2 đã đóng băng ([DONG-BANG-2.md](rounds/DONG-BANG-2.md)).

## Giai đoạn 3 — học trên toàn bộ dữ liệu 09-16 → 12-02 (SPEC-V2 mục 14)

| Cấu hình (54 ngày) | Lệnh | WR | R/lệnh | Tổng R | Nửa đầu / nửa sau (mốc 10-23) |
|---|---|---|---|---|---|
| Vòng 2 | 28 | 61 % | +0,728 | +20,4 | +20,8 / −0,4 |
| Vòng 4: + đánh ngược phải có kiệt sức | 22 | 73 % | +1,073 | +23,6 | +21,9 / +1,7 |
| **Vòng 5: + thoát lỗ khi nến M1 đóng qua SL** (bản hiện hành) | **23** | **83 %** | **+1,366** | **+31,4** | +23,7 / +7,7 |

- Mổ SL: [VONG-4-MO-SL.md](rounds/vong4_full/VONG-4-MO-SL.md); đề xuất Fable: [DE-XUAT.md](rounds/vong4_full/DE-XUAT.md); số: [bang.md](rounds/vong4_full/bang.md).
- Dừng sau vòng 4: còn 22 lệnh, không còn chỗ cho luật lọc; hơn 10 giả thuyết khác (cấu trúc M5, trần stop theo biên độ…) đếm ra đều không tách được lệnh thua.
- **Cảnh báo:** nửa sau (gần như toàn bộ tháng 11) chỉ quanh hoà vốn. Số đẹp chủ yếu đến từ dữ liệu đã dùng để sửa luật.
- Vòng 5 (vì sao nửa sau thua + mổ 18 SL tháng 11): [NUA-SAU-MO-SL.md](rounds/vong5_full/NUA-SAU-MO-SL.md), [DE-XUAT.md](rounds/vong5_full/DE-XUAT.md), [bang.md](rounds/vong5_full/bang.md). Lỗ một lệnh không còn trần cứng (tệ nhất −1,11R trên dữ liệu học, −3,3R nếu áp cho bản chưa lọc) — chạy thật cần stop cứng dự phòng.
- Đóng băng bản hiện hành: [DONG-BANG-4.md](rounds/DONG-BANG-4.md) (vòng 5). Bản cũ [DONG-BANG-3.md](rounds/DONG-BANG-3.md) (vòng 4). Kiểm tra mù: dữ liệu NQ mới ≥ 2026-12-03. Cần ghép file mới vào `merge_ab.py`/`fabio_bot.load_raw`, chạy lại lõi C# tạo `signals/`, rồi chạy cấu hình vòng 5 trên giai đoạn mới **một lần**.

## Kiểm tra mù trên dữ liệu mới

| Đợt | Ngày | Bản vòng 5 | Bản gốc (để so) |
|---|---|---|---|
| [BLIND1](rounds/BLIND1/ket-qua.md) | 03/12 → 09/12 (5 ngày) | **0 lệnh** | 9 lệnh, 3 TP / 6 SL, −0,4R |

- Quy trình: `merge_abc.py` ghép A+B+C → lõi C# `perf/Golden stophunt --marks` tạo tín hiệu → `run_blind.py <thư mục> <tên đợt> <ngày đầu> <ngày cuối>`. Tín hiệu trước 12-03 trùng khít bản cũ; dữ liệu học dựng lại cho đúng 23 lệnh của bản đóng băng.
- Cộng dồn các đợt tới ≥ 30 lệnh mới kết luận (cách gộp chốt trong ket-qua.md của BLIND1).
