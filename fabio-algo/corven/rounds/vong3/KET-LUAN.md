# Vòng 3 — kết luận

- Đề xuất 1 (Fable, [DE-XUAT.md](DE-XUAT.md)) "mốc đổi vai": VAL cho sell ngày Giảm, VAH cho buy ngày Tăng. Mô phỏng (biến thể 5): thêm 7 lệnh mới, **1 TP / 6 SL**; Tổng R TRAIN 19,7 → **15,4**, cả hai nửa đều giảm → **không nhận**, hoàn về vòng 2. Số đầy đủ: [bang.md](bang.md), [trades.csv](trades.csv) (đây là cấu hình đã bỏ).
- Vì sao hỏng (xem chart [10-16 07:38](sl/2026-10-16_0738_sell.png), [10-20 13:02](sl/2026-10-20_1302_sell.png), [11-05 05:38](sl/2026-11-05_0538_sell.png), [10-01 05:22](sl/2026-10-01_0522_buy.png)): luật chỉ đòi "đã có nến đóng bên kia vùng trong 30 nến". Ở cả bốn ca, giá chỉ **chọc thủng rồi quay lại** — mốc chưa bị **chấp nhận** bên kia (Fabio: "giá được chấp nhận bên ngoài"), nên vùng vẫn giữ vai cũ và lệnh đổi vai thua.
- Đề xuất 2 "đánh ngược phải có kiệt sức" chỉ được chạy nếu đề xuất 1 nhận; đứng một mình còn 16 < 20 lệnh nên không chạy.
- Theo SPEC-V2 mục 13.6: **dừng giai đoạn 2**, cấu hình cuối = **vòng 2**. Vòng 4 không chạy: còn đúng 20 lệnh nên mọi luật lọc đều không nhận được, và hướng nới duy nhất có nguồn vừa thất bại.
