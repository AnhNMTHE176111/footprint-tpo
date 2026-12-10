# Vòng 0 — TOÀN BỘ DỮ LIỆU (2026-09-16 → 2026-12-02, 54 ngày)

Luật thêm của vòng: không (bản gốc SPEC-V2)

Ứng viên trước quản lý vị thế: 119 (2.20/ngày).

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| **Cả TRAIN** | 77 | 38 % | +0.069 | +0.113 | +5.3 | 6 | 13.1 | 1.43 | 27.0 | TP 28 / SL 48 / TIME 1 |

Đối chứng vào ngẫu nhiên: trung vị -0.070 · phân vị 95 +0.200 · vị trí lệnh thật **80 %**

Bỏ 2 ngày lời nhất (2026-10-09, 2026-11-09): 70 lệnh, R/lệnh -0.015

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| Đối chứng: zone, không xác nhận | 305 | 33 % | -0.067 | -0.017 | -20.3 | 13 | 23.2 | 5.65 | 24.5 | TP 99 / SL 205 / TIME 1 |
| Đối chứng: xác nhận, không zone | 884 | 35 % | -0.014 | +0.035 | -12.8 | 12 | 69.0 | 16.37 | 23.2 | TP 303 / SL 577 / TIME 4 |

### Hai nửa TRAIN

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| nửa sau | 40 | 30 % | -0.136 | -0.100 | -5.5 | 5 | 10.8 | 0.74 | 31.8 | TP 12 / SL 28 / TIME 0 |
| nửa đầu (< 2026-10-23) | 37 | 46 % | +0.291 | +0.342 | +10.8 | 6 | 6.8 | 0.69 | 25.0 | TP 16 / SL 20 / TIME 1 |

### Hướng

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| buy | 39 | 28 % | -0.228 | -0.188 | -8.9 | 9 | 11.5 | 0.72 | 26.5 | TP 10 / SL 28 / TIME 1 |
| sell | 38 | 47 % | +0.373 | +0.421 | +14.2 | 4 | 4.3 | 0.70 | 28.1 | TP 18 / SL 20 / TIME 0 |

### Loại mốc

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| POC | 25 | 48 % | +0.345 | +0.387 | +8.6 | 5 | 5.2 | 0.46 | 29.2 | TP 11 / SL 13 / TIME 1 |
| VAH | 21 | 43 % | +0.235 | +0.286 | +4.9 | 4 | 4.1 | 0.39 | 26.0 | TP 9 / SL 12 / TIME 0 |
| VAL | 31 | 26 % | -0.267 | -0.226 | -8.3 | 12 | 12.4 | 0.57 | 26.2 | TP 8 / SL 23 / TIME 0 |

### Nhóm mốc

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 | 30 | 43 % | +0.252 | +0.300 | +7.6 | 4 | 5.4 | 0.56 | 26.2 | TP 13 / SL 17 / TIME 0 |
| D2–5 | 40 | 32 % | -0.097 | -0.058 | -3.9 | 6 | 10.6 | 0.74 | 28.5 | TP 12 / SL 27 / TIME 1 |
| DEV | 7 | 43 % | +0.233 | +0.286 | +1.6 | 2 | 2.1 | 0.13 | 17.8 | TP 3 / SL 4 / TIME 0 |

### Thuận / đánh ngược

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| thuận | 42 | 48 % | +0.357 | +0.397 | +15.0 | 5 | 5.2 | 0.78 | 27.8 | TP 19 / SL 22 / TIME 1 |
| đánh ngược | 35 | 26 % | -0.277 | -0.229 | -9.7 | 8 | 17.3 | 0.65 | 26.2 | TP 9 / SL 26 / TIME 0 |

### Tín hiệu thứ hai

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| hap_thu | 51 | 41 % | +0.192 | +0.235 | +9.8 | 5 | 9.7 | 0.94 | 25.2 | TP 21 / SL 30 / TIME 0 |
| kiet_suc | 25 | 44 % | +0.220 | +0.267 | +5.5 | 7 | 7.3 | 0.46 | 28.8 | TP 10 / SL 14 / TIME 1 |
| stacked_moi | 18 | 33 % | -0.110 | -0.074 | -2.0 | 4 | 4.4 | 0.33 | 30.1 | TP 5 / SL 12 / TIME 1 |
| stop_hunt | 2 | 100 % | +1.966 | +2.000 | +3.9 | 0 | 0.0 | 0.04 | 29.0 | TP 2 / SL 0 / TIME 0 |

### Phiên

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| Mỹ | 26 | 38 % | +0.064 | +0.103 | +1.7 | 5 | 5.3 | 0.48 | 29.9 | TP 9 / SL 16 / TIME 1 |
| Âu (03:00–09:30) | 51 | 37 % | +0.071 | +0.118 | +3.6 | 7 | 12.7 | 0.94 | 25.5 | TP 19 / SL 32 / TIME 0 |

### Hướng ưu tiên

| Nhóm | Lệnh | WR | R/lệnh sau phí | trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | Stop trung vị | Kết cục |
|---|---|---|---|---|---|---|---|---|---|---|
| CanBang | 11 | 27 % | -0.231 | -0.182 | -2.5 | 6 | 6.2 | 0.20 | 24.2 | TP 3 / SL 8 / TIME 0 |
| Giam | 40 | 38 % | +0.083 | +0.125 | +3.3 | 8 | 11.7 | 0.74 | 27.6 | TP 15 / SL 25 / TIME 0 |
| Tang | 26 | 42 % | +0.173 | +0.218 | +4.5 | 4 | 4.1 | 0.48 | 25.9 | TP 10 / SL 15 / TIME 1 |
