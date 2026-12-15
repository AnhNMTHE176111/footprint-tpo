# Kết quả — chắt lọc vùng mạnh cho SessionZones khi trade M5 (2026-12-15)

Thiết kế: [KE-HOACH-DO.md](KE-HOACH-DO.md). Dữ liệu: [DATA-CHECK.md](DATA-CHECK.md) (NQ), [DATA-CHECK-GC.md](DATA-CHECK-GC.md) (GC).

## 0. Kết luận

1. **Không có loại vùng nào giữ giá tốt hơn chỗ bất kỳ.** Đã đo đỉnh/đáy quay đầu, POC, VAH, VAL, VWAP, HVN, LVN (ngày, giờ chính, qua đêm, tuần, gộp 5–10 phiên), đỉnh/đáy hôm qua, tuần, qua đêm, IB, giá mở cửa, settle, và chính vùng của thuật toán hiện tại. Tỉ lệ bật 1 U trước khi thủng luôn quanh 37 %, bằng vùng dời ngẫu nhiên cùng bề rộng.
   - NQ (101 phiên, 46 000 lần chạm thật): mọi hiệu so với đối chứng nằm trong ±3 điểm %, đổi dấu giữa nửa học và nửa kiểm.
   - GC 2,3 năm (585 phiên, 235 000 lần chạm thật): mọi hiệu nằm trong ±3 điểm %.
2. **Hợp lưu nhiều thành phần không làm vùng mạnh hơn.** Đếm số mốc nằm quanh vùng (đỉnh/đáy cũ, VP, HVN, LVN, mốc giá) không tách được vùng bật tốt khỏi vùng thủng, ở cả NQ lẫn GC.
3. **Một quy luật lặp lại ở cả hai mã:** vùng có đỉnh/đáy **cùng vai hình thành ngay trong phiên hôm nay** bật **kém hơn**:
   - NQ nửa học −9 điểm % mỗi bậc log, NQ nửa kiểm −4 (cùng dấu, khoảng chạm 0);
   - GC −5,6 điểm % tổng, âm ở **cả 5 nửa năm** (−2,5 … −8,4).
   Nghĩa là: giá đã quay đầu ở đó hôm nay rồi, lần quay lại thứ hai trong ngày dễ thủng hơn. Cỡ hiệu ứng nhỏ.
4. Đáy/đỉnh cùng vai **cũ ≥ 6 phiên**: GC +1,4 điểm %, NQ không rõ. Quá nhỏ để lọc.
5. "Gần HVN bật kém" trên NQ **không lặp lại** trên GC (−0,3 điểm %, không khác 0) ⇒ không dùng.
6. **Bề rộng cho M5:** nến M5 giờ chính NQ có biên độ trung vị **0,49 U** (p75 0,75 U); ngoài giờ chính 0,30 U. Vùng hiện tại tối đa 0,30 U hẹp hơn một cây nến M5. Vì vị trí vùng không tạo lợi thế, bề rộng chỉ nên chọn theo dừng lỗ chịu được: **≈ 0,5 U** khớp M5.

7. **Đã đo thêm Fail Break (giá phá vùng rồi quay lại) — kết luận 1 vẫn đứng.** Tính cả "bật" lẫn "Fail Break tới đích 1 U", vùng thật vẫn bằng vùng dời ngẫu nhiên (GC: 0,525 / 0,525); 0 / 16 phép thử đạt. Khoảng 2/3 số lần phá có nến M5 đóng lại vào trong ở **bất kỳ** chỗ nào. Chi tiết: [KET-QUA-FAILBREAK.md](KET-QUA-FAILBREAK.md).

## 1. Cách đo (tóm tắt)

- Đứng ở mỗi thời điểm, mốc chỉ dùng dữ liệu trước đó. Giá phải rời mốc ≥ 1 U rồi mới tính một lần chạm.
- Kết quả: bật 0,5 / 1 / 2 U trước khi thủng (quá mép xa 0,1 U); lệnh chờ ở mép gần với R 1:1–1:3; lệnh vào khi nến M5 đóng lại ra ngoài vùng.
- Đối chứng: mỗi mốc 6 bản dời 0,75–4 U, cùng bề rộng, cùng bộ máy. Khoảng tin cậy lấy mẫu lại theo phiên.
- Hồi quy có hiệu ứng cố định theo (ngày, giờ chính) để so các vùng **trong cùng một ngày** (bỏ ảnh hưởng ngày trend / ngày range).
- NQ: học 18/06 → 16/10, kiểm 19/10 → 11/12 (nhìn một lần). GC: kiểm chứng độc lập trên toàn bộ 2,3 năm, chia 5 nửa năm.
- Test: `test_engine.py` 34/34, `test_gen_sv.py` 12/12, bản numba = bản Python thuần (bit-exact), không nhìn trước.

## 2. Số chính

Tỉ lệ bật 1 U, thật / đối chứng (nửa học NQ, vùng ± 0,25 U):

| Họ | Thật | Đối chứng |
|---|---|---|
| Đỉnh/đáy quay đầu | 0,371 | 0,369 |
| Volume profile | 0,369 | 0,371 |
| Mốc giá (hôm qua, tuần, IB…) | 0,344 | 0,374 |
| Thuật toán hiện tại | 0,356 | 0,373 |

Thuật toán hiện tại ở nửa kiểm NQ: 0,434 / 0,360 (hơn) — trái dấu với nửa học ⇒ nhiễu.

Đỉnh/đáy cùng vai hình thành hôm nay (hệ số hồi quy trên `log1p(số điểm)`, bnc_10):

| Mẫu | Hệ số | Khoảng 5–95 % |
|---|---|---|
| NQ học | −0,090 | [−0,131; −0,058] |
| NQ kiểm | −0,040 | [−0,093; +0,023] |
| GC toàn bộ | −0,056 | [−0,069; −0,045] |
| GC 2024H2 / 25H1 / 25H2 / 26H1 / 26H2 | −0,047 / −0,078 / −0,025 / −0,055 / −0,084 | đều không chứa 0 |

## 3. Đề xuất cho SessionZones (chưa sửa code — chờ người dùng chốt)

- Nới `HlWMax` 0,30 → **0,50 U** cho chart M5.
- Hạ hạng (hoặc làm mờ) vùng có điểm quay đầu cùng vai **hình thành trong phiên hôm nay**.
- Không thêm điều kiện "hợp lưu nhiều thành phần", không ưu tiên HVN: số đo không ủng hộ.
- Vùng chỉ là chỗ **canh**; quyết định vào lệnh phải đến từ order flow tại vùng (phép đo này chưa xét).

## 4. File

| File | Việc |
|---|---|
| `prep.py`, `prep_gc.py`, `lib.py` | bộ đệm NQ (bù nối 14/09 +294) và GC (10 chỗ nối xác nhận bằng open interest) |
| `gen_sv.py`, `gen_rc.py` | sinh mốc S, V, R, C |
| `engine.py`, `tab.py` | chấm chạm + đối chứng, bảng so |
| `field.py`, `hyp.py` | đếm mốc quanh vùng, các giả thuyết P1–P6 |
| `test_engine.py`, `test_gen_sv.py` | kiểm |

Chạy lại NQ: `python prep.py` → `python gen_sv.py` → `python gen_rc.py` → `python engine.py run` → `python -c "import field; field.build()"` → `python hyp.py`. GC: đặt `VM5_CACHE=%TEMP%\vm5_gc`, chạy `prep_gc.py` rồi như trên (`gen_rc.py --no-c`, `engine.py run --fam S,V,R --modes s25 --near-tol 0.25`).
