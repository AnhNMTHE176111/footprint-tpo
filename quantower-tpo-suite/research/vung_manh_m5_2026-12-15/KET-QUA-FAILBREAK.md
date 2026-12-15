# Kết quả — Fail Break tại vùng (2026-12-15)

Thiết kế: [KE-HOACH-FAILBREAK.md](KE-HOACH-FAILBREAK.md). Số đầy đủ: [FB-SO-LIEU-NQ.md](FB-SO-LIEU-NQ.md), [FB-SO-LIEU-GC.md](FB-SO-LIEU-GC.md). Kết luận trước đó: [KET-QUA.md](KET-QUA.md).

## 0. Kết luận

1. **0 / 16 phép thử chính đạt.** Tính cả Fail Break vào "vùng có phản ứng", vùng thật vẫn **không hơn** vùng dời ngẫu nhiên cùng bề rộng. Kết luận 1 của KET-QUA.md đứng vững.
2. **Fail Break là hành vi chung của giá, không phải của vùng.** Sau khi giá phá qua một dải bất kỳ, khoảng **2/3 số lần** có nến M5 đóng lại vào trong trong 12 nến (NQ 0,66–0,69; GC 0,70–0,71) — ở vùng thật và ở chỗ dời ngẫu nhiên như nhau. Khoảng **24 %** số lần phá (vùng ±0,25 U) quay về đủ 1 U phía cũ, cũng như nhau.
3. **Lệnh Fail Break kiểu CORVEN chấm thuần bằng giá có kỳ vọng ≈ 0 R** ở cả vùng thật lẫn đối chứng (GC: −0,03 … +0,02 R mỗi lệnh ở mọi mốc 1R / 2R / 3R). Vị trí vùng không tạo ra lợi thế cho lệnh này.
4. Biến thể mép gần, lát cắt "có nến đóng ngoài" (đúng hình ảnh 2, 3) và đối chứng dời xa ≥ 1,5 U cho vùng rộng 1 U đều cho cùng một bức tranh.

Phép đo này **chỉ dùng giá**. Nó không nói gì về Fail Break có lọc bằng order flow (absorption, delta tại nến phá).

## 1. Áp tiêu chí §4

Tiêu chí 1: Δ cùng dấu ở NQ học, NQ kiểm, GC **và** cả ba khoảng 5–95 % không chứa 0. Tiêu chí 2: |Δ| ≥ 2 điểm %.

Δ = thật − đối chứng, đơn vị điểm %. Dấu * = khoảng không chứa 0.

| Họ | Vùng | Thước | NQ học | NQ kiểm | GC | Đạt? | Vì sao rớt |
|---|---|---|---|---|---|---|---|
| Đỉnh/đáy quay đầu (S) | ±0,25 U | react_10 | +0,3 | +0,1 | 0,0 | Không | cả ba khoảng chứa 0, \|Δ\| < 2 |
| | | home_10 | +0,2 | +0,3 | +0,1 | Không | như trên |
| | ±0,5 U | react_10 | −0,1 | +0,3 | 0,0 | Không | đổi dấu, chứa 0 |
| | | home_10 | +0,2 | +0,1 | +0,2 | Không | cùng dấu nhưng cả ba chứa 0, \|Δ\| < 2 |
| Volume profile (V) | ±0,25 U | react_10 | +0,1 | −2,0 | +0,2 | Không | đổi dấu |
| | | home_10 | +0,3 | −1,8 | +0,3 | Không | đổi dấu |
| | ±0,5 U | react_10 | 0,0 | −0,5 | +0,5 | Không | đổi dấu |
| | | home_10 | +0,7 | +0,4 | +0,5 | Không | cùng dấu nhưng cả ba chứa 0, \|Δ\| < 2 |
| Mốc giá (R) | ±0,25 U | react_10 | −1,6 | 0,0 | −0,4 | Không | chứa 0 |
| | | home_10 | −2,7 * | −0,1 | −0,3 | Không | chỉ NQ học khác 0; kiểm và GC ≈ 0 |
| | ±0,5 U | react_10 | −2,9 | +1,5 | −0,3 | Không | đổi dấu |
| | | home_10 | −3,3 * | +0,9 | −0,5 | Không | đổi dấu |
| Thuật toán hiện tại (C) | ±0,25 U | react_10 | +0,1 | +1,2 | chưa có | Không | chứa 0; chưa kiểm lặp trên GC |
| | | home_10 | −1,8 | +0,5 | chưa có | Không | đổi dấu |
| | ±0,5 U | react_10 | −4,4 | +3,9 | chưa có | Không | đổi dấu |
| | | home_10 | −1,5 | +3,9 | chưa có | Không | đổi dấu |

Không ô nào qua tiêu chí 1 ⇒ không xét tiêu chí 2–4 (không cần chạy hồi quy hiệu ứng cố định).

Hai ô cùng dấu ở cả ba mẫu (S ±0,5 U home_10; V ±0,5 U home_10) có Δ từ +0,1 đến +0,7 điểm %, tức dưới ngưỡng 2 điểm và dưới mức nhiễu ±3 đã biết. V ±0,5 U trên GC theo nửa năm: dương 4 nửa đầu, **âm có ý nghĩa ở 2026H2** (react_10 −1,4 [−2,5; −0,1]).

## 2. Số chính

Mọi lần chạm, vùng ±0,25 U, thật / đối chứng / Δ [5–95 %]:

| Mẫu | Họ | n thật | react_10 (bật hoặc Fail Break tới đích 1 U) | home_10 (về 1 U phía cũ trước khi đi tiếp 1 U) |
|---|---|---|---|---|
| GC 2,3 năm | S | 143 653 | 0,525 / 0,525 / 0,000 [−0,002; +0,003] | 0,601 / 0,600 / +0,001 [−0,002; +0,004] |
| GC 2,3 năm | V | 78 255 | 0,523 / 0,521 / +0,002 [−0,004; +0,007] | 0,599 / 0,596 / +0,003 [−0,002; +0,009] |
| GC 2,3 năm | R | 13 615 | 0,518 / 0,522 / −0,004 [−0,013; +0,005] | 0,594 / 0,598 / −0,003 [−0,011; +0,005] |
| NQ kiểm | S | 11 381 | 0,526 / 0,525 / +0,001 [−0,008; +0,009] | 0,609 / 0,606 / +0,003 [−0,007; +0,012] |
| NQ kiểm | C | 185 | 0,546 / 0,534 / +0,012 [−0,040; +0,066] | 0,611 / 0,606 / +0,005 [−0,051; +0,059] |

Trong số lần phá (chỉ mô tả, GC, vùng ±0,25 U, thật / đối chứng):

| Họ | Có nến quay lại | Quay lại sau ≥ 1 nến đóng ngoài | Fail Break tới đích 1 U | Lệnh 2R, trung bình R |
|---|---|---|---|---|
| S | 0,710 / 0,704 | 0,362 / 0,354 | 0,241 / 0,241 | −0,001 / +0,002 |
| V | 0,716 / 0,709 | 0,369 / 0,364 | 0,235 / 0,236 | −0,026 / −0,013 |
| R | 0,697 / 0,710 | 0,352 / 0,366 | 0,239 / 0,238 | +0,022 / −0,014 |

## 3. Phần mô tả — điều đáng nói

- **Tỉ lệ phá bằng nhau:** vùng ±0,25 U bị phá 62–65 % số lần chạm, vùng ±0,5 U 47–51 %, thật và đối chứng lệch dưới 1 điểm % ở S, V (GC và NQ). Tỉ lệ NaN dưới 0,6 %, thật và đối chứng lệch dưới 0,3 điểm ⇒ không méo mẫu.
- **GC: đỉnh/đáy quay đầu và VP có nhiều nến quay lại hơn một chút** (+0,5 đến +0,9 điểm %, khoảng không chứa 0) nhưng **tỉ lệ tới đích không tăng** (Δ = 0,0 đến −0,3). Mốc giá (R) thì ngược dấu (−1,3). NQ không lặp lại (S học −0,6, kiểm +0,3). Cỡ dưới 1 điểm, một trong hàng chục ô mô tả ⇒ không dùng được.
- **Lệnh Fail Break:** vài ô NQ có khoảng không chứa 0 (R ±0,5 U mốc 2R: học −0,147, kiểm +0,140; C ±0,25 U mốc 3R kiểm −0,445; V ±0,25 U mốc 1R kiểm −0,060) nhưng đổi dấu giữa học và kiểm hoặc không có ở GC. Đó là 4 trên 48 ô lệnh của NQ; với khoảng 5–95 %, ngẫu nhiên thuần đã cho khoảng 5 ô.
- **Đối chứng dời xa ≥ 1,5 U cho vùng ±0,5 U:** mọi Δ đổi không quá 0,5 điểm (C: 1,4 điểm), không ô nào đổi kết luận ⇒ việc bản dời 0,75 U còn chồng lên vùng thật **không** che mất hiệu ứng.
- **VP cuối 2026:** NQ kiểm (19/10 → 11/12) V ±0,25 U react_10 −2,0; GC 2026H2 −2,0 *. Hai mã cùng yếu trong cùng giai đoạn. Ghi lại làm giả thuyết, chưa phải quy luật (4 nửa năm trước của GC dương nhẹ).

## 4. Giới hạn

- **Chỉ giá, không order flow.** Không xét delta, absorption, khối lượng tại nến phá. Kết luận là "vị trí vùng + hình nến quay lại không đủ", không phải "Fail Break vô dụng".
- **Hiệu đo được là cận dưới:** bản dời vẫn có thể rơi trúng một mốc thật khác.
- **Họ C (thuật toán hiện tại) chỉ có NQ**, n = 185–327 mỗi nửa, khoảng rộng ±5 điểm ⇒ chưa kiểm lặp; không loại trừ được hiệu ứng nhỏ hơn 5 điểm.
- **Tham số cố định, không quét:** chờ 12 nến M5, dừng lỗ sau cực trị 0,05 U, Break đủ 1 U, đích 1 U.
- **Lỗ hổng trong thiết kế (lỗi của bản kế hoạch, không phải của code):** §2.5 ghi `react_10 ≤ home_10` luôn đúng. Sai ở một góc: khi nhịp phá sâu 0,95–1,0 U, dừng lỗ (cực trị − 0,05 U) nằm **ngoài** vạch Break đủ 1 U, nên giá có thể chạm vạch đó (home_10 = 0) mà chưa dính dừng lỗ rồi mới tới đích (react_10 = 1). GC có 42 dòng như vậy trên 3 082 999 (36 đối chứng, 6 thật); NQ 0 dòng. Không ảnh hưởng số nào ở trên.
- Đa kiểm định: 16 phép thử chính + hơn 150 ô mô tả; mọi ô lẻ "có ý nghĩa" trong phần mô tả phải coi là nhiễu cho tới khi lặp lại.

## 5. File

| File | Việc |
|---|---|
| `engine.py` (`_fb_one`, `_failbreak`) | chấm Fail Break, 16 cột mới cuối `COLS` |
| `test_failbreak.py` | 28 ca dựng tay + so bit-exact với bản Python thuần |
| `fb.py` | sinh bảng: `python fb.py --stage all --out FB-SO-LIEU-NQ.md`; GC: đặt `VM5_CACHE=%TEMP%\vm5_gc`, `--stage gc` |
