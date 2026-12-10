# Vòng 0 — TRAIN (2026-09-16 → 2026-11-06, 38 ngày)

Luật thêm của vòng: không (bản gốc SPEC-V2)

Ứng viên trước quản lý vị thế: 75 (1.97/ngày).

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| **Cả TRAIN** | 50 | 40 % | +0.125 | +0.173 | +6.2 | 6 | 8.7 | 1.32 | 25.2 | TP 19 / SL 30 / TIME 1 |

Đối chứng vào ngẫu nhiên: trung vị -0.029 · phân vị 95 +0.271 · vị trí lệnh thật **81 %**

Bỏ 2 ngày lời nhất (2026-10-09, 2026-10-16): 43 lệnh, R/lệnh -0.003

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| Đối chứng: zone, không xác nhận | 222 | 33 % | -0.056 | +0.000 | -12.4 | 13 | 23.2 | 5.84 | 22.1 | TP 74 / SL 148 / TIME 0 |
| Đối chứng: xác nhận, không zone | 573 | 34 % | -0.040 | +0.016 | -23.0 | 12 | 69.0 | 15.08 | 19.8 | TP 193 / SL 378 / TIME 2 |

### Hai nửa TRAIN

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| nửa sau | 26 | 38 % | +0.113 | +0.154 | +2.9 | 4 | 8.7 | 0.68 | 26.5 | TP 10 / SL 16 / TIME 0 |
| nửa đầu (< 2026-10-13) | 24 | 42 % | +0.138 | +0.195 | +3.3 | 6 | 6.8 | 0.63 | 24.8 | TP 9 / SL 14 / TIME 1 |

### Hướng

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| buy | 28 | 32 % | -0.125 | -0.083 | -3.5 | 4 | 5.3 | 0.74 | 25.2 | TP 8 / SL 19 / TIME 1 |
| sell | 22 | 50 % | +0.443 | +0.500 | +9.7 | 4 | 4.3 | 0.58 | 22.0 | TP 11 / SL 11 / TIME 0 |

### Loại mốc

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| POC | 17 | 53 % | +0.465 | +0.510 | +7.9 | 3 | 3.1 | 0.45 | 26.5 | TP 8 / SL 8 / TIME 1 |
| VAH | 11 | 45 % | +0.300 | +0.364 | +3.3 | 3 | 3.2 | 0.29 | 23.5 | TP 5 / SL 6 / TIME 0 |
| VAL | 22 | 27 % | -0.226 | -0.182 | -5.0 | 7 | 7.3 | 0.58 | 24.9 | TP 6 / SL 16 / TIME 0 |

### Nhóm mốc

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 | 23 | 48 % | +0.382 | +0.435 | +8.8 | 3 | 3.3 | 0.61 | 25.2 | TP 11 / SL 12 / TIME 0 |
| D2–5 | 26 | 35 % | -0.056 | -0.013 | -1.5 | 4 | 6.4 | 0.68 | 25.2 | TP 8 / SL 17 / TIME 1 |
| DEV | 1 | 0 % | -1.091 | -1.000 | -1.1 | 1 | 1.1 | 0.03 | 11.0 | TP 0 / SL 1 / TIME 0 |

### Thuận / đánh ngược

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| thuận | 31 | 52 % | +0.463 | +0.506 | +14.4 | 4 | 4.2 | 0.82 | 26.0 | TP 15 / SL 15 / TIME 1 |
| đánh ngược | 19 | 21 % | -0.428 | -0.368 | -8.1 | 8 | 13.8 | 0.50 | 21.5 | TP 4 / SL 15 / TIME 0 |

### Tín hiệu thứ hai

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| hap_thu | 33 | 42 % | +0.226 | +0.273 | +7.5 | 4 | 6.3 | 0.87 | 24.2 | TP 14 / SL 19 / TIME 0 |
| kiet_suc | 16 | 56 % | +0.551 | +0.605 | +8.8 | 2 | 2.1 | 0.42 | 26.6 | TP 8 / SL 7 / TIME 1 |
| stacked_moi | 11 | 27 % | -0.341 | -0.303 | -3.8 | 4 | 4.2 | 0.29 | 29.2 | TP 2 / SL 8 / TIME 1 |
| stop_hunt | 2 | 100 % | +1.966 | +2.000 | +3.9 | 0 | 0.0 | 0.05 | 29.0 | TP 2 / SL 0 / TIME 0 |

### Phiên

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| Mỹ | 14 | 36 % | -0.066 | -0.023 | -0.9 | 5 | 5.3 | 0.37 | 28.9 | TP 4 / SL 9 / TIME 1 |
| Âu (03:00–09:30) | 36 | 42 % | +0.199 | +0.250 | +7.2 | 7 | 8.5 | 0.95 | 24.8 | TP 15 / SL 21 / TIME 0 |

### Hướng ưu tiên

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| CanBang | 7 | 14 % | -0.631 | -0.571 | -4.4 | 6 | 6.2 | 0.18 | 24.0 | TP 1 / SL 6 / TIME 0 |
| Giam | 27 | 41 % | +0.176 | +0.222 | +4.8 | 5 | 6.5 | 0.71 | 25.5 | TP 11 / SL 16 / TIME 0 |
| Tang | 16 | 50 % | +0.369 | +0.417 | +5.9 | 3 | 3.3 | 0.42 | 25.2 | TP 7 / SL 8 / TIME 1 |
