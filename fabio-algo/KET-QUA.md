# Kết quả backtest — bot theo giáo án Bootcamp Fabio (NQ M5, RTH)

- Spec: [SPEC.md](SPEC.md) (Fable chốt trước). Bản cài đặt: [fabio_bot.py](fabio_bot.py). Chạy TEST **một lần**, không chỉnh số sau khi xem.
- Dữ liệu NQZ26: 56 phiên RTH đầy đủ (2026-09-14 → 2026-12-02). Ngày giao dịch: TRAIN 38 (2026-09-16 → 2026-11-06), TEST 16 (2026-11-09 → 2026-12-02).
- Chi phí 1,0 điểm/lệnh. Cùng nến M1 chạm SL và TP (hoặc mốc +1R) → tính SL. Đóng lệnh 15:55 NY. WR = tỉ lệ lệnh có R sau phí > 0.
- Kết cục: TP = chạm đích · SL = chạm stop · BE = thoát ở hoà vốn (sổ 2) · TIME = đóng cuối phiên.
- Đối chứng: mỗi lệnh thật 200 lệnh vào ngẫu nhiên (cùng sổ, hướng, khoảng stop, luật thoát, giờ NY ±30 phút, cùng giai đoạn), 1.000 bộ, hạt giống 20261210.

## 1. Tổng từng sổ

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| Sổ 1 — Locked value · TRAIN | 13 | 23 % | -0.329 | -0.308 | -4.3 | 9 | 9.2 | 0.34 | 44.8 | TP 3 / SL 10 |
| Sổ 1 — Locked value · TEST | 4 | 25 % | -0.269 | -0.250 | -1.1 | 2 | 2.0 | 0.25 | 70.0 | TP 1 / SL 3 |
| Sổ 1 — Locked value · GỘP | 17 | 24 % | -0.315 | -0.294 | -5.4 | 9 | 9.2 | 0.31 | 44.8 | TP 4 / SL 13 |
| Sổ 2 — Momentum · TRAIN | 43 | 9 % | -0.144 | -0.118 | -6.2 | 21 | 20.2 | 1.13 | 44.0 | SL 25 / BE 14 / TIME 4 |
| Sổ 2 — Momentum · TEST | 11 | 9 % | -0.077 | -0.064 | -0.8 | 6 | 4.1 | 0.69 | 77.2 | SL 7 / BE 2 / TIME 2 |
| Sổ 2 — Momentum · GỘP | 54 | 9 % | -0.130 | -0.107 | -7.0 | 21 | 20.2 | 1.00 | 47.2 | SL 32 / BE 16 / TIME 6 |
| Sổ 3 — Điểm kích hoạt trần · TRAIN | 131 | 30 % | -0.137 | -0.112 | -17.9 | 9 | 29.3 | 3.45 | 47.8 | TP 35 / SL 88 / TIME 8 |
| Sổ 3 — Điểm kích hoạt trần · TEST | 50 | 28 % | -0.202 | -0.188 | -10.1 | 10 | 18.7 | 3.12 | 82.9 | TP 12 / SL 34 / TIME 4 |
| Sổ 3 — Điểm kích hoạt trần · GỘP | 181 | 29 % | -0.155 | -0.133 | -28.0 | 10 | 39.5 | 3.35 | 55.0 | TP 47 / SL 122 / TIME 12 |

### Đối chứng vào ngẫu nhiên

| Sổ · giai đoạn | Lệnh | R/lệnh thật | Ngẫu nhiên trung vị | Ngẫu nhiên phân vị 95 | Vị trí lệnh thật |
|---|---|---|---|---|---|
| Sổ 1 — Locked value · TRAIN | 13 | -0.329 | -0.007 | +0.650 | 21 % |
| Sổ 1 — Locked value · TEST | 4 | -0.269 | -0.269 | +1.231 | 43 % |
| Sổ 1 — Locked value · GỘP | 17 | -0.315 | -0.007 | +0.550 | 16 % |
| Sổ 2 — Momentum · TRAIN | 43 | -0.144 | -0.039 | +0.475 | 35 % |
| Sổ 2 — Momentum · TEST | 11 | -0.077 | -0.239 | +0.696 | 63 % |
| Sổ 2 — Momentum · GỘP | 54 | -0.130 | -0.044 | +0.413 | 35 % |
| Sổ 3 — Điểm kích hoạt trần · TRAIN | 131 | -0.137 | -0.008 | +0.178 | 12 % |
| Sổ 3 — Điểm kích hoạt trần · TEST | 50 | -0.202 | -0.026 | +0.310 | 15 % |
| Sổ 3 — Điểm kích hoạt trần · GỘP | 181 | -0.155 | -0.007 | +0.147 | 6 % |

## 2. Kết luận theo luật chốt trước (SPEC 8.5)

- Sổ 1 — Locked value, đọc trên GỘP: không đủ mẫu để kết luận (n = 17 < 30, gộp TRAIN + TEST).
- Sổ 2 — Momentum, đọc trên TEST: không đủ mẫu (n = 11 < 30).
- Sổ 3 — Điểm kích hoạt trần, đọc trên TEST: **không có bằng chứng lợi thế** (n = 50; R/lệnh sau phí -0.202 ≤ 0; không vượt phân vị 95 ngẫu nhiên (+0.310, vị trí 15 %)).
- Sổ 1 đọc trên gộp TRAIN + TEST là bằng chứng yếu hơn: định nghĩa được chọn sau khi đếm tần suất trên TRAIN.

## 3. Tách nhóm — Sổ 1 — Locked value

### Nhóm mốc

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| mốc hôm trước · TRAIN | 7 | 29 % | -0.162 | -0.143 | -1.1 | 4 | 4.1 | 0.18 | 62.8 | TP 2 / SL 5 |
| mốc 2–5 phiên trước · TRAIN | 4 | 25 % | -0.273 | -0.250 | -1.1 | 3 | 3.1 | 0.11 | 42.0 | TP 1 / SL 3 |
| rìa profile đang hình thành · TRAIN | 2 | 0 % | -1.024 | -1.000 | -2.0 | 2 | 2.0 | 0.05 | 42.0 | SL 2 |
| mốc hôm trước · TEST | 1 | 0 % | -1.010 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 104.8 | SL 1 |
| mốc 2–5 phiên trước · TEST | 1 | 100 % | +1.993 | +2.000 | +2.0 | 0 | 0.0 | 0.06 | 141.2 | TP 1 |
| rìa profile đang hình thành · TEST | 2 | 0 % | -1.030 | -1.000 | -2.1 | 2 | 2.1 | 0.12 | 33.6 | SL 2 |
| mốc hôm trước · GỘP | 8 | 25 % | -0.268 | -0.250 | -2.1 | 4 | 4.1 | 0.15 | 63.8 | TP 2 / SL 6 |
| mốc 2–5 phiên trước · GỘP | 5 | 40 % | +0.180 | +0.200 | +0.9 | 3 | 3.1 | 0.09 | 43.8 | TP 2 / SL 3 |
| rìa profile đang hình thành · GỘP | 4 | 0 % | -1.027 | -1.000 | -4.1 | 4 | 4.1 | 0.07 | 37.2 | SL 4 |

### Loại mốc

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| POC · TRAIN | 4 | 25 % | -0.274 | -0.250 | -1.1 | 3 | 3.1 | 0.11 | 43.9 | TP 1 / SL 3 |
| VAH · TRAIN | 3 | 67 % | +0.979 | +1.000 | +2.9 | 1 | 1.0 | 0.08 | 44.8 | TP 2 / SL 1 |
| VAL · TRAIN | 6 | 0 % | -1.019 | -1.000 | -6.1 | 6 | 6.1 | 0.16 | 53.2 | SL 6 |
| POC · TEST | 1 | 0 % | -1.010 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 104.8 | SL 1 |
| VAH · TEST | 2 | 50 % | +0.482 | +0.500 | +1.0 | 1 | 1.0 | 0.12 | 88.2 | TP 1 / SL 1 |
| VAL · TEST | 1 | 0 % | -1.031 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 32.0 | SL 1 |
| POC · GỘP | 5 | 20 % | -0.421 | -0.400 | -2.1 | 3 | 3.1 | 0.09 | 49.5 | TP 1 / SL 4 |
| VAH · GỘP | 5 | 60 % | +0.780 | +0.800 | +3.9 | 1 | 1.0 | 0.09 | 44.8 | TP 3 / SL 2 |
| VAL · GỘP | 7 | 0 % | -1.021 | -1.000 | -7.1 | 7 | 7.1 | 0.13 | 43.8 | SL 7 |

### Thuận / đánh ngược

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| thuận · TRAIN | 8 | 25 % | -0.269 | -0.250 | -2.2 | 6 | 6.1 | 0.21 | 57.1 | TP 2 / SL 6 |
| đánh ngược · TRAIN | 5 | 20 % | -0.424 | -0.400 | -2.1 | 3 | 3.1 | 0.13 | 40.2 | TP 1 / SL 4 |
| thuận · TEST | 2 | 50 % | +0.492 | +0.500 | +1.0 | 1 | 1.0 | 0.12 | 123.0 | TP 1 / SL 1 |
| đánh ngược · TEST | 2 | 0 % | -1.030 | -1.000 | -2.1 | 2 | 2.1 | 0.12 | 33.6 | SL 2 |
| thuận · GỘP | 10 | 30 % | -0.117 | -0.100 | -1.2 | 6 | 6.1 | 0.19 | 68.8 | TP 3 / SL 7 |
| đánh ngược · GỘP | 7 | 14 % | -0.597 | -0.571 | -4.2 | 3 | 4.2 | 0.13 | 39.2 | TP 1 / SL 6 |

### Nhóm bias

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| can bang · TRAIN | 2 | 0 % | -1.019 | -1.000 | -2.0 | 2 | 2.0 | 0.05 | 53.8 | SL 2 |
| chi bias ngay · TRAIN | 8 | 25 % | -0.273 | -0.250 | -2.2 | 6 | 6.1 | 0.21 | 39.8 | TP 2 / SL 6 |
| dai han + hom truoc chong · TRAIN | 1 | 0 % | -1.023 | -1.000 | -1.0 | 1 | 1.0 | 0.03 | 43.8 | SL 1 |
| doi xung · TRAIN | 2 | 50 % | +0.486 | +0.500 | +1.0 | 1 | 1.0 | 0.05 | 85.2 | TP 1 / SL 1 |
| chi bias ngay · TEST | 1 | 0 % | -1.031 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 32.0 | SL 1 |
| doi xung · TEST | 2 | 50 % | +0.482 | +0.500 | +1.0 | 1 | 1.0 | 0.12 | 88.2 | TP 1 / SL 1 |
| khong doi xung · TEST | 1 | 0 % | -1.010 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 104.8 | SL 1 |
| can bang · GỘP | 2 | 0 % | -1.019 | -1.000 | -2.0 | 2 | 2.0 | 0.04 | 53.8 | SL 2 |
| chi bias ngay · GỘP | 9 | 22 % | -0.357 | -0.333 | -3.2 | 6 | 6.1 | 0.17 | 39.2 | TP 2 / SL 7 |
| dai han + hom truoc chong · GỘP | 1 | 0 % | -1.023 | -1.000 | -1.0 | 1 | 1.0 | 0.02 | 43.8 | SL 1 |
| doi xung · GỘP | 4 | 50 % | +0.484 | +0.500 | +1.9 | 1 | 1.0 | 0.07 | 85.2 | TP 2 / SL 2 |
| khong doi xung · GỘP | 1 | 0 % | -1.010 | -1.000 | -1.0 | 1 | 1.0 | 0.02 | 104.8 | SL 1 |

### Hướng lệnh

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| buy · TRAIN | 7 | 14 % | -0.590 | -0.571 | -4.1 | 5 | 5.1 | 0.18 | 62.8 | TP 1 / SL 6 |
| sell · TRAIN | 6 | 33 % | -0.024 | +0.000 | -0.1 | 4 | 4.1 | 0.16 | 41.5 | TP 2 / SL 4 |
| buy · TEST | 1 | 0 % | -1.031 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 32.0 | SL 1 |
| sell · TEST | 3 | 33 % | -0.015 | +0.000 | -0.0 | 1 | 1.0 | 0.19 | 104.8 | TP 1 / SL 2 |
| buy · GỘP | 8 | 12 % | -0.645 | -0.625 | -5.2 | 5 | 5.2 | 0.15 | 53.2 | TP 1 / SL 7 |
| sell · GỘP | 9 | 33 % | -0.021 | +0.000 | -0.2 | 4 | 4.1 | 0.17 | 44.8 | TP 3 / SL 6 |

### Cùng nến / hai nến

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| cùng nến · TRAIN | 5 | 0 % | -1.027 | -1.000 | -5.1 | 5 | 5.1 | 0.13 | 39.2 | SL 5 |
| hai nến · TRAIN | 8 | 38 % | +0.107 | +0.125 | +0.9 | 4 | 4.1 | 0.21 | 63.8 | TP 3 / SL 5 |
| cùng nến · TEST | 1 | 0 % | -1.031 | -1.000 | -1.0 | 1 | 1.0 | 0.06 | 32.0 | SL 1 |
| hai nến · TEST | 3 | 33 % | -0.015 | +0.000 | -0.0 | 1 | 1.0 | 0.19 | 104.8 | TP 1 / SL 2 |
| cùng nến · GỘP | 6 | 0 % | -1.028 | -1.000 | -6.2 | 6 | 6.2 | 0.11 | 38.8 | SL 6 |
| hai nến · GỘP | 11 | 36 % | +0.074 | +0.091 | +0.8 | 4 | 4.1 | 0.20 | 64.8 | TP 4 / SL 7 |

### Delta level trong mẫu

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| có · TRAIN | 1 | 0 % | -1.013 | -1.000 | -1.0 | 1 | 1.0 | 0.03 | 74.5 | SL 1 |
| không · TRAIN | 12 | 25 % | -0.272 | -0.250 | -3.3 | 8 | 8.2 | 0.32 | 44.2 | TP 3 / SL 9 |
| có · TEST | 0 | – | – | – | – | – | – | – | – | – |
| không · TEST | 4 | 25 % | -0.269 | -0.250 | -1.1 | 2 | 2.0 | 0.25 | 70.0 | TP 1 / SL 3 |
| có · GỘP | 1 | 0 % | -1.013 | -1.000 | -1.0 | 1 | 1.0 | 0.02 | 74.5 | SL 1 |
| không · GỘP | 16 | 25 % | -0.271 | -0.250 | -4.3 | 8 | 8.2 | 0.30 | 44.2 | TP 4 / SL 12 |

## 4. Tách nhóm — Sổ 2 — Momentum

### Theo hướng ưu tiên

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| thuan · TRAIN | 17 | 18 % | -0.117 | -0.089 | -2.0 | 9 | 6.8 | 0.45 | 40.5 | SL 10 / BE 4 / TIME 3 |
| nguoc · TRAIN | 17 | 0 % | -0.553 | -0.529 | -9.4 | 17 | 9.4 | 0.45 | 44.0 | SL 9 / BE 8 |
| can bang · TRAIN | 9 | 11 % | +0.579 | +0.602 | +5.2 | 8 | 6.2 | 0.24 | 44.2 | SL 6 / BE 2 / TIME 1 |
| thuan · TEST | 7 | 14 % | +0.218 | +0.231 | +1.5 | 4 | 3.1 | 0.44 | 77.2 | SL 5 / BE 1 / TIME 1 |
| nguoc · TEST | 3 | 0 % | -0.682 | -0.667 | -2.0 | 3 | 2.0 | 0.19 | 63.0 | SL 2 / BE 1 |
| can bang · TEST | 1 | 0 % | -0.327 | -0.319 | -0.3 | 1 | 0.3 | 0.06 | 128.5 | TIME 1 |
| thuan · GỘP | 24 | 17 % | -0.019 | +0.005 | -0.5 | 9 | 6.8 | 0.44 | 58.0 | SL 15 / BE 5 / TIME 4 |
| nguoc · GỘP | 20 | 0 % | -0.573 | -0.550 | -11.5 | 20 | 11.5 | 0.37 | 46.8 | SL 11 / BE 9 |
| can bang · GỘP | 10 | 10 % | +0.488 | +0.510 | +4.9 | 9 | 6.5 | 0.19 | 45.9 | SL 6 / BE 2 / TIME 2 |

### Hướng lệnh

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| buy · TRAIN | 24 | 12 % | -0.017 | +0.011 | -0.4 | 12 | 11.8 | 0.63 | 41.9 | SL 15 / BE 6 / TIME 3 |
| sell · TRAIN | 19 | 5 % | -0.303 | -0.282 | -5.8 | 17 | 9.4 | 0.50 | 51.5 | SL 10 / BE 8 / TIME 1 |
| buy · TEST | 4 | 0 % | -0.594 | -0.580 | -2.4 | 4 | 2.4 | 0.25 | 79.2 | SL 2 / BE 1 / TIME 1 |
| sell · TEST | 7 | 14 % | +0.218 | +0.231 | +1.5 | 3 | 3.0 | 0.44 | 77.2 | SL 5 / BE 1 / TIME 1 |
| buy · GỘP | 28 | 11 % | -0.100 | -0.073 | -2.8 | 12 | 14.2 | 0.52 | 44.1 | SL 17 / BE 7 / TIME 4 |
| sell · GỘP | 26 | 8 % | -0.163 | -0.144 | -4.2 | 17 | 9.4 | 0.48 | 58.0 | SL 15 / BE 9 / TIME 2 |

### Tỉ lệ chạm +1R trước stop (video nói "~75 %")

| Giai đoạn | Lệnh | Chạm +1R trước stop |
|---|---|---|
| TRAIN | 43 | 42 % |
| TEST | 11 | 27 % |
| GỘP | 54 | 39 % |

## 5. Tách nhóm — Sổ 3 — Điểm kích hoạt trần

### Theo hướng ưu tiên

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| thuan · TRAIN | 61 | 36 % | +0.051 | +0.076 | +3.1 | 8 | 10.6 | 1.61 | 49.8 | TP 20 / SL 38 / TIME 3 |
| nguoc · TRAIN | 40 | 28 % | -0.232 | -0.208 | -9.3 | 9 | 12.6 | 1.05 | 49.5 | TP 9 / SL 28 / TIME 3 |
| can bang · TRAIN | 30 | 20 % | -0.392 | -0.367 | -11.8 | 12 | 16.5 | 0.79 | 45.6 | TP 6 / SL 22 / TIME 2 |
| thuan · TEST | 26 | 31 % | -0.164 | -0.147 | -4.3 | 6 | 9.2 | 1.62 | 79.6 | TP 7 / SL 18 / TIME 1 |
| nguoc · TEST | 18 | 22 % | -0.359 | -0.346 | -6.5 | 6 | 10.4 | 1.12 | 81.0 | TP 3 / SL 13 / TIME 2 |
| can bang · TEST | 6 | 33 % | +0.103 | +0.113 | +0.6 | 4 | 3.4 | 0.38 | 103.2 | TP 2 / SL 3 / TIME 1 |
| thuan · GỘP | 87 | 34 % | -0.013 | +0.009 | -1.2 | 8 | 10.6 | 1.61 | 56.0 | TP 27 / SL 56 / TIME 4 |
| nguoc · GỘP | 58 | 26 % | -0.271 | -0.251 | -15.7 | 9 | 18.5 | 1.07 | 56.4 | TP 12 / SL 41 / TIME 5 |
| can bang · GỘP | 36 | 22 % | -0.310 | -0.287 | -11.1 | 12 | 16.5 | 0.67 | 51.2 | TP 8 / SL 25 / TIME 3 |

### Hướng lệnh

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| buy · TRAIN | 68 | 34 % | +0.002 | +0.028 | +0.1 | 9 | 13.5 | 1.79 | 47.0 | TP 21 / SL 42 / TIME 5 |
| sell · TRAIN | 63 | 25 % | -0.287 | -0.264 | -18.1 | 10 | 20.9 | 1.66 | 51.5 | TP 14 / SL 46 / TIME 3 |
| buy · TEST | 26 | 35 % | -0.028 | -0.015 | -0.7 | 6 | 10.3 | 1.62 | 90.5 | TP 7 / SL 15 / TIME 4 |
| sell · TEST | 24 | 21 % | -0.390 | -0.375 | -9.4 | 6 | 9.4 | 1.50 | 79.6 | TP 5 / SL 19 |
| buy · GỘP | 94 | 34 % | -0.006 | +0.016 | -0.6 | 9 | 17.2 | 1.74 | 51.4 | TP 28 / SL 57 / TIME 9 |
| sell · GỘP | 87 | 24 % | -0.315 | -0.294 | -27.4 | 10 | 27.4 | 1.61 | 59.8 | TP 19 / SL 65 / TIME 3 |

### Cùng nến / hai nến

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| cùng nến · TRAIN | 78 | 31 % | -0.103 | -0.076 | -8.0 | 14 | 15.8 | 2.05 | 45.2 | TP 22 / SL 52 / TIME 4 |
| hai nến · TRAIN | 53 | 28 % | -0.187 | -0.165 | -9.9 | 10 | 18.6 | 1.39 | 53.8 | TP 13 / SL 36 / TIME 4 |
| cùng nến · TEST | 28 | 25 % | -0.242 | -0.226 | -6.8 | 5 | 11.3 | 1.75 | 69.8 | TP 7 / SL 20 / TIME 1 |
| hai nến · TEST | 22 | 32 % | -0.151 | -0.139 | -3.3 | 7 | 8.3 | 1.38 | 115.2 | TP 5 / SL 14 / TIME 3 |
| cùng nến · GỘP | 106 | 29 % | -0.139 | -0.116 | -14.8 | 14 | 24.5 | 1.96 | 51.6 | TP 29 / SL 72 / TIME 5 |
| hai nến · GỘP | 75 | 29 % | -0.177 | -0.158 | -13.2 | 10 | 18.9 | 1.39 | 62.2 | TP 18 / SL 50 / TIME 7 |

### Giờ kích hoạt

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| nửa giờ đầu · TRAIN | 16 | 31 % | -0.081 | -0.062 | -1.3 | 5 | 7.2 | 0.42 | 52.5 | TP 5 / SL 11 |
| phần còn lại · TRAIN | 115 | 30 % | -0.145 | -0.119 | -16.6 | 7 | 22.2 | 3.03 | 47.5 | TP 30 / SL 77 / TIME 8 |
| nửa giờ đầu · TEST | 9 | 33 % | -0.011 | +0.000 | -0.1 | 6 | 6.1 | 0.56 | 94.5 | TP 3 / SL 6 |
| phần còn lại · TEST | 41 | 27 % | -0.244 | -0.229 | -10.0 | 8 | 14.6 | 2.56 | 77.2 | TP 9 / SL 28 / TIME 4 |
| nửa giờ đầu · GỘP | 25 | 32 % | -0.056 | -0.040 | -1.4 | 6 | 7.3 | 0.46 | 62.0 | TP 8 / SL 17 |
| phần còn lại · GỘP | 156 | 29 % | -0.171 | -0.148 | -26.6 | 8 | 32.2 | 2.89 | 54.1 | TP 39 / SL 105 / TIME 12 |

## 6. Cột phụ (chốt trước, chỉ tham khảo, không dùng để chọn tham số)

| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| Sổ 1 · Ngưỡng bong bóng 75 · TRAIN | 5 | 20 % | -0.421 | -0.400 | -2.1 | 4 | 4.1 | 0.13 | 49.5 | TP 1 / SL 4 |
| Sổ 1 · Ngưỡng bong bóng 75 · TEST | 2 | 0 % | -1.019 | -1.000 | -2.0 | 2 | 2.0 | 0.12 | 70.0 | SL 2 |
| Sổ 1 · Ngưỡng bong bóng 75 · GỘP | 7 | 14 % | -0.592 | -0.571 | -4.1 | 4 | 4.1 | 0.13 | 49.5 | TP 1 / SL 6 |
| Sổ 1 · Chi phí 1,5 điểm · TRAIN | 13 | 23 % | -0.340 | -0.308 | -4.4 | 9 | 9.3 | 0.34 | 44.8 | TP 3 / SL 10 |
| Sổ 1 · Chi phí 1,5 điểm · TEST | 4 | 25 % | -0.279 | -0.250 | -1.1 | 2 | 2.1 | 0.25 | 70.0 | TP 1 / SL 3 |
| Sổ 1 · Chi phí 1,5 điểm · GỘP | 17 | 24 % | -0.325 | -0.294 | -5.5 | 9 | 9.3 | 0.31 | 44.8 | TP 4 / SL 13 |
| Sổ 2 · Ngưỡng bong bóng 75 · TRAIN | 16 | 19 % | +0.344 | +0.364 | +5.5 | 8 | 5.6 | 0.42 | 57.2 | SL 8 / BE 5 / TIME 3 |
| Sổ 2 · Ngưỡng bong bóng 75 · TEST | 6 | 17 % | +0.482 | +0.498 | +2.9 | 3 | 2.4 | 0.38 | 58.8 | SL 4 / TIME 2 |
| Sổ 2 · Ngưỡng bong bóng 75 · GỘP | 22 | 18 % | +0.382 | +0.400 | +8.4 | 8 | 5.6 | 0.41 | 57.2 | SL 12 / BE 5 / TIME 5 |
| Sổ 2 · Chi phí 1,5 điểm · TRAIN | 43 | 9 % | -0.156 | -0.118 | -6.7 | 21 | 20.7 | 1.13 | 44.0 | SL 25 / BE 14 / TIME 4 |
| Sổ 2 · Chi phí 1,5 điểm · TEST | 11 | 9 % | -0.084 | -0.064 | -0.9 | 6 | 4.1 | 0.69 | 77.2 | SL 7 / BE 2 / TIME 2 |
| Sổ 2 · Chi phí 1,5 điểm · GỘP | 54 | 9 % | -0.142 | -0.107 | -7.6 | 21 | 20.7 | 1.00 | 47.2 | SL 32 / BE 16 / TIME 6 |
| Sổ 3 · Ngưỡng bong bóng 75 · TRAIN | 60 | 33 % | -0.030 | -0.008 | -1.8 | 8 | 9.1 | 1.58 | 55.6 | TP 18 / SL 38 / TIME 4 |
| Sổ 3 · Ngưỡng bong bóng 75 · TEST | 29 | 21 % | -0.403 | -0.389 | -11.7 | 16 | 16.7 | 1.81 | 75.2 | TP 5 / SL 21 / TIME 3 |
| Sổ 3 · Ngưỡng bong bóng 75 · GỘP | 89 | 29 % | -0.151 | -0.132 | -13.5 | 16 | 19.9 | 1.65 | 62.8 | TP 23 / SL 59 / TIME 7 |
| Sổ 3 · Chi phí 1,5 điểm · TRAIN | 131 | 30 % | -0.149 | -0.112 | -19.5 | 9 | 30.6 | 3.45 | 47.8 | TP 35 / SL 88 / TIME 8 |
| Sổ 3 · Chi phí 1,5 điểm · TEST | 50 | 28 % | -0.209 | -0.188 | -10.5 | 10 | 19.0 | 3.12 | 82.9 | TP 12 / SL 34 / TIME 4 |
| Sổ 3 · Chi phí 1,5 điểm · GỘP | 181 | 29 % | -0.166 | -0.133 | -30.0 | 10 | 41.2 | 3.35 | 55.0 | TP 47 / SL 122 / TIME 12 |
| Sổ 1 · Bỏ luật đích tự nhiên · TRAIN | 22 | 27 % | -0.294 | -0.274 | -6.5 | 5 | 9.4 | 0.58 | 56.1 | TP 4 / SL 15 / TIME 3 |
| Sổ 1 · Bỏ luật đích tự nhiên · TEST | 9 | 56 % | +0.254 | +0.266 | +2.3 | 2 | 2.0 | 0.56 | 104.8 | TP 2 / SL 4 / TIME 3 |
| Sổ 1 · Bỏ luật đích tự nhiên · GỘP | 31 | 35 % | -0.135 | -0.117 | -4.2 | 5 | 9.4 | 0.57 | 63.0 | TP 6 / SL 19 / TIME 6 |
| Sổ 1 · Bỏ trần cỡ stop · TRAIN | 19 | 21 % | -0.333 | -0.316 | -6.3 | 6 | 9.2 | 0.50 | 64.8 | TP 4 / SL 14 / TIME 1 |
| Sổ 1 · Bỏ trần cỡ stop · TEST | 6 | 0 % | -0.908 | -0.894 | -5.4 | 6 | 5.4 | 0.38 | 156.2 | SL 5 / TIME 1 |
| Sổ 1 · Bỏ trần cỡ stop · GỘP | 25 | 16 % | -0.471 | -0.455 | -11.8 | 6 | 11.8 | 0.46 | 72.8 | TP 4 / SL 19 / TIME 2 |
| Sổ 1 · TP 1R · TRAIN | 13 | 31 % | -0.406 | -0.385 | -5.3 | 5 | 7.2 | 0.34 | 44.8 | TP 4 / SL 9 |
| Sổ 1 · TP 1R · TEST | 4 | 50 % | -0.019 | +0.000 | -0.1 | 1 | 1.0 | 0.25 | 70.0 | TP 2 / SL 2 |
| Sổ 1 · TP 1R · GỘP | 17 | 35 % | -0.315 | -0.294 | -5.4 | 5 | 7.2 | 0.31 | 44.8 | TP 6 / SL 11 |
| Sổ 3 · TP 1R · TRAIN | 151 | 40 % | -0.204 | -0.180 | -30.8 | 8 | 30.8 | 3.97 | 47.8 | TP 60 / SL 87 / TIME 4 |
| Sổ 3 · TP 1R · TEST | 66 | 45 % | -0.107 | -0.093 | -7.1 | 5 | 10.0 | 4.12 | 89.8 | TP 29 / SL 35 / TIME 2 |
| Sổ 3 · TP 1R · GỘP | 217 | 42 % | -0.175 | -0.153 | -37.9 | 8 | 38.9 | 4.02 | 56.0 | TP 89 / SL 122 / TIME 6 |
| Sổ 2 · Chốt hẳn ở 1R · TRAIN | 49 | 47 % | -0.087 | -0.061 | -4.3 | 5 | 6.5 | 1.29 | 40.5 | TP 23 / SL 26 |
| Sổ 2 · Chốt hẳn ở 1R · TEST | 13 | 38 % | -0.191 | -0.178 | -2.5 | 4 | 3.4 | 0.81 | 77.2 | TP 5 / SL 7 / TIME 1 |
| Sổ 2 · Chốt hẳn ở 1R · GỘP | 62 | 45 % | -0.109 | -0.086 | -6.8 | 5 | 9.5 | 1.15 | 46.8 | TP 28 / SL 33 / TIME 1 |

