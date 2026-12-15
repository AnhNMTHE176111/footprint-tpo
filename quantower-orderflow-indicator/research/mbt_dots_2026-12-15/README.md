# MBT/BTC: hàng VAP tự động + bộ chấm riêng (2026-12-15)

Vấn đề: trên MBT M5 chấm Bid/Ask nổ gần như mọi nến. Dữ liệu: `fp_MBTZ26_XCME_Time_20261115-20261215_30d11h` (M1, gộp M5/M15), chế độ "Theo CORVEN", sàn 9.

Chấm mỗi nến (`m1_density.py`, `grid.py`):

| | M1 | M5 | M15 |
|---|---|---|---|
| NQ hàng 8 tick (mốc so sánh) | 0,57 | 1,05 | 2,14 |
| MBT cũ: cố định 1 tick, bộ chung (1,8 / ±1 hàng) | 1,03 | 3,26 | 5,95 |
| MBT chỉ bật VAP tự động, bộ chung | 0,79 | 2,46 | 2,65 |
| **MBT mới: VAP tự động + bộ MBT (3,0 / ±2 hàng / che 2)** | **0,43** | **1,08** | **1,00** |

Theo phiên (M5, giờ VN Á 5–14h / Âu 14–20h / Mỹ 20–5h): bộ mới 1,02 / 1,03 / 1,16.
Chọn mốc NQ vì đó là mã CORVEN dùng nhiều nhất; đây là khớp MẬT ĐỘ hiển thị, không phải lợi thế đã kiểm định.

Kiểm: `ref_vap.py` thêm bộ chấm MBT; golden `marks_MBT_M1_1209-1211.csv` + `marks_MBT_M1as5_1209-1211.csv`;
`cs_parity.py` C# (lõi thật) = Python từng dấu trên cả hai (chấm 2.254 / 2.662, vùng 813 / 988, kiệt sức 292 / 341, lệch 0).

## Bản 2 (cùng ngày): co dãn theo khung

Người dùng: M5 vẫn dày và nhiễu (bản 1 ngày 15/12 ra 1,77 chấm/nến M5, 23% nến có ≥ 3 chấm). Không phải do sàn tối thiểu (`floor_check.py`: sàn 0–9 gần như không đổi, vì 3 × trung vị ≈ 15 > 9).
Nguyên nhân: VAP band 20–35 ở M5 vẫn để 1 tick/hàng, nến M5 dài 25–40 hàng nên một nến chứa nhiều đỉnh cục bộ.

Bộ chốt (`tf_scale2.py`): k 3,0 (dưới 5 phút) / 5,0 (từ 5 phút); ±w = max(2, làm tròn(biên độ TB 20 nến trước theo hàng / 4)); che = w; tối đa 1 chấm mỗi phía mỗi nến.

| chấm/nến | M1 | M5 | M15 |
|---|---|---|---|
| bản 1 | 0,43 | 1,08 | 1,00 |
| **bản 2, cả tháng** | **0,34** | **0,35** | **0,32** |
| bản 2, ngày 15/12 | 0,42 | 0,55 | 0,34 |

Parity C# = Python từng dấu, lệch 0: MBT M1, M1 chạy như M5, và **M5 thật** (gộp bằng `make_m5.py`, 08–15/12: 672 chấm, 1.269 vùng, 321 kiệt sức).
