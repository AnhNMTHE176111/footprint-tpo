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
- Hash các file đóng băng trước TEST: [DONG-BANG.md](rounds/DONG-BANG.md). Muốn thử tiếp (kể cả luật cấu trúc M1) phải dùng dữ liệu mới, vd NQH27.
