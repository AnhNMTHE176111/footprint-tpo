# Bot tự động theo giáo án Bootcamp Fabio (NQ, M5)

Biến giáo án [GIAO-AN.md](../video-notes/fabio-bootcamp/GIAO-AN.md) thành luật máy chạy được, rồi backtest trên dữ liệu
footprint NQZ26. Fable brainstorm, đo tần suất trên phần TRAIN và chốt [SPEC.md](SPEC.md) trước. Opus cài đặt
[fabio_bot.py](fabio_bot.py), viết test, rồi chạy phần TEST đúng một lần.

## Thuật toán (tóm tắt, chi tiết ở SPEC)

**Trước phiên Mỹ (Bias)**
1. Dựng profile RTH từng ngày (hàng 5 điểm, VA 70%).
2. So VA hôm nay với VA tham chiếu:
   - chồng ≥ 50% → **Chồng**, rồi gộp các ngày chồng thành một khối;
   - không chồng thì VA cao hơn → **Tăng**, thấp hơn → **Giảm**.
3. Bias dài hạn = cộng 5 nhãn gần nhất (Tăng +1, Giảm −1), ngưỡng ±2.
4. Hướng ưu tiên lấy theo bias dài hạn. Dài hạn trung tính thì lấy theo nhãn hôm trước. Hôm trước Chồng thì là **Cân bằng**.

**Vùng vào lệnh (Zone)**
- Mốc: VAH / POC / VAL của 5 phiên trước, cùng VAH / VAL của profile đang hình thành trong ngày.
- Bề dày vùng: ±0,25 × biên độ nến M5 trung vị của phiên trước.
- VAH chỉ sell, VAL chỉ buy. POC chỉ đánh theo hướng ưu tiên.
- Lệnh đánh ngược (ngược hướng ưu tiên) phải có POC đích cách ít nhất 2R.

**Bấm lệnh (Timing), cần đủ hai vế của điểm kích hoạt**
- **Bong bóng big trade** (dữ liệu không có lệnh đơn nên dùng cách gần đúng): một ô 1 tick × 1 phút có Ask ≥ 60
  là bong bóng buy, Bid ≥ 60 là bong bóng sell.
- **Phe thua:** có bong bóng của phe kia nằm sai phía giá đóng, tức họ đang lỗ. Xét ở nến kích hoạt hoặc nến liền trước.
- **Phe thắng:** bong bóng của mình nằm trong thân nến, và nến đóng theo hướng của mình.
- Vào lệnh ở giá mở nến M1 kế tiếp. Stop đặt ngoài mẫu nến hoặc ngoài vùng, cộng thêm 2 điểm. TP 2R.
  Đóng hết lệnh lúc 15:55 NY. Chi phí tính 1 điểm/lệnh.

**Ba sổ lệnh chạy song song**
| Sổ | Gồm gì |
|---|---|
| Sổ 1 — Locked value | Bias, zone và điểm kích hoạt như trên |
| Sổ 2 — Momentum | Phe mua ở đầu nến, phe bán trong thân, nến đóng dưới cụm bán (buy thì ngược lại), đang có đà. Chạm 1R thì dời stop về hoà vốn, giữ tới cuối phiên |
| Sổ 3 — Điểm kích hoạt trần | Chỉ có điểm kích hoạt, không xét zone và bias. Dùng để kiểm riêng phần Timing |

**Mô hình bị loại và lý do** (SPEC mục 10):
- **Sniper level, Reload, Bậc thang:** phải khoanh vùng bằng mắt.
- **Gap:** NQ gần như không có khoảng trống giữa hai nến M5.
- **Phá vùng cân bằng:** "nhịp nhanh hẳn" không có con số.
- **Mốc phiên đêm:** đo được 0/14 tín hiệu qua luật đích ≥ 2R.
- **Composition:** dữ liệu dày chưa đủ 3 tháng.

## Kết quả ([KET-QUA.md](KET-QUA.md), từng lệnh ở [trades.csv](trades.csv))

NQZ26 có 56 phiên RTH đầy đủ, từ 14/09 đến 02/12/2026. TRAIN gồm 38 ngày giao dịch (16/09 → 06/11), TEST gồm 16 ngày
(09/11 → 02/12).

| Sổ | Lệnh (TRAIN + TEST) | WR | R/lệnh sau phí | Đối chứng vào ngẫu nhiên | Kết luận theo luật chốt trước |
|---|---|---|---|---|---|
| Locked value | 13 + 4 | 24 % | −0,32 | thua 84 % số bộ ngẫu nhiên | không đủ mẫu (17 < 30) |
| Momentum | 43 + 11 | 9 % | −0,13 | thua 65 % | không đủ mẫu trên TEST (11 < 30) |
| Điểm kích hoạt trần | 131 + 50 | 29 % | −0,16 | TEST thua 85 % | **không có bằng chứng lợi thế** |

- Cả ba sổ đều **âm ở cả TRAIN lẫn TEST**.
- Sổ 3 có đủ mẫu. Trên TEST, R/lệnh là −0,20, trong khi vào lệnh ngẫu nhiên cùng giờ, cùng hướng, cùng stop cho
  trung vị −0,03. Nghĩa là riêng điểm kích hoạt, theo định nghĩa này, chưa cho thấy giá trị gì.
- Video nói momentum "thắng ~75% ở 1:1". Đo được: chạm +1R trước stop **39%** (54 lệnh). Chốt hẳn ở 1R thì WR 45%,
  R/lệnh −0,11.
- Locked value: VAL 0/7, VAH thắng 3/5, POC thắng 1/5. Các nhóm chỉ có vài lệnh, **không được đọc thành luật**.

Ảnh từng lệnh Locked value: [images/](images/), tên file theo giờ vào lệnh NY. Ví dụ:
- Thua: [s1_2026-10-01_1335_NY.png](images/s1_2026-10-01_1335_NY.png). Buy ở VAL sau khi giá đã chạy một mạch
  240 điểm từ dưới lên xuyên qua vùng. Luật hiện tại không phân biệt giá đi tới vùng theo hướng nào.
- Thắng: [s1_2026-11-23_1035_NY.png](images/s1_2026-11-23_1035_NY.png). Sell ở VAH của 4 phiên trước, hướng ưu tiên
  Giảm, TP +2R.

## Giới hạn
- Bong bóng ở đây là cách gần đúng, có thể khác bong bóng big trade trên Optimus Flow. Chưa so bằng mắt với chart thật.
- 54 ngày giao dịch là quá ít với Locked value (khoảng 0,3 lệnh/ngày). Muốn kết luận cần thêm dữ liệu NQ dày
  (NQH27 khi có).
- Có 13 lựa chọn của agent mà giáo án không nói rõ (SPEC mục 11). Đổi các lựa chọn này rồi chạy lại trên cùng dữ liệu
  thì **không còn là kiểm tra mù**.

## Chạy lại
```
python -m pytest -q test_fabio_bot.py          # 47 unit test trên ca dựng tay
python check_ref.py <thư mục cache>            # khớp ứng viên TRAIN với tham chiếu Fable, kiểm tra ghép file A/B, kiểm tra không nhìn trước
python backtest.py <thư mục cache>             # ra KET-QUA.md + trades.csv
python plot_trades.py <thư mục cache>          # ảnh từng lệnh sổ 1
```
