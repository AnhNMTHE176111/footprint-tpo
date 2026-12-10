# Kiểm tra mù BLIND1: 2026-12-03 → 2026-12-09 (5 ngày giao dịch) — bản vòng 5 đóng băng

Dữ liệu chưa ai xem khi sửa luật. Dữ liệu học dựng lại từ nguồn mới khớp 100 % lệnh của bản đóng băng; tín hiệu C# trước 2026-12-03 trùng khít bản cũ.

Ứng viên trước quản lý vị thế: 0.

| Cấu hình | Lệnh | WR | R/lệnh sau phí | Tổng R | Kết cục |
|---|---|---|---|---|---|
| **Vòng 5 (bản đóng băng)** | 0 |  |  |  |  |
| Vòng 0 (bản gốc, để so) | 9 | 33 % | -0.043 | -0.4 | TP 3 / SL 6 / TIME 0 |

**Kết luận theo luật SPEC-V2 mục 9: không đủ mẫu để kết luận.**

## Từng lệnh

| Ngày | Giờ NY | Lệnh | Mốc | Thuận/ngược | Tín hiệu 2 | Stop (điểm) | Kết cục | R | Chart |
|---|---|---|---|---|---|---|---|---|---|

## Vì sao bản vòng 5 không vào lệnh nào (đối chiếu 9 lệnh của bản gốc trên cùng 5 ngày)

| Ngày | Giờ NY | Lệnh bản gốc | Kết cục bản gốc | Luật chặn |
|---|---|---|---|---|
| 12-03 | 11:00 | sell D2 VAH, đánh ngược | SL | cấu trúc M1, đánh ngược không kiệt sức |
| 12-04 | 03:58 | buy D4 POC, thuận, chỉ stacked | TP | stacked một mình |
| 12-04 | 05:26 | sell D4 VAH, đánh ngược | SL | cấu trúc M1 |
| 12-04 | 14:53 | buy D4 POC, thuận | SL | cấu trúc M1 |
| 12-04 | 14:58 | buy D4 VAL, thuận | SL | cấu trúc M1 |
| 12-04 | 15:05 | buy DEV VAL, đánh ngược | SL | cấu trúc M1, đánh ngược không kiệt sức |
| 12-08 | 15:15 | sell DEV VAH, đánh ngược | SL | cấu trúc M1, đánh ngược không kiệt sức |
| 12-09 | 05:22 | buy D2 VAL, thuận, chỉ stacked | TP | stacked một mình |
| 12-09 | 13:01 | buy D1 POC, thuận | TP | cấu trúc M1 |

Các luật lọc chặn 6 SL và 3 TP của bản gốc. Với 9 lệnh, chưa nói được gì về lợi thế.

## Cách gộp các đợt kiểm tra mù (chốt 2026-12-10, trước đợt 2)

Mọi đợt sau dùng đúng bản đóng băng DONG-BANG-4, chạy trên dữ liệu NQ có ngày chưa chạy ở đợt trước, nối tiếp thời gian. Kết luận theo SPEC-V2 mục 9 trên **tổng các lệnh của mọi đợt từ 2026-12-03**, chỉ khi tổng ≥ 30 lệnh; trước đó chỉ báo số. Không sửa luật giữa các đợt.
