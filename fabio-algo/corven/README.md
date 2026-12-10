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
