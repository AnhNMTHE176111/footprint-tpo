# Biên vùng hợp lưu: giá phá qua thì vùng dời chỗ — sửa theo hướng nào? (2026-12-28)

Người dùng thấy vùng "HVN tuần 14/12 + VWAP hôm qua" đang là kháng cự 28.040–28.058, giá vừa vượt lên thì thành hỗ trợ
28.053–28.068. Ba hướng được đưa ra để đo: (1) phủ cả hai vị trí, (2) nới rộng vùng thêm cho hợp M5 NQ, (3) khoá một vị trí.

## 0. Kết luận

1. **Kết quả lệnh không tách được ba hướng.** Lệnh máy "limit ở mép gần, dừng lỗ ngoài mép xa 1 điểm, chốt 1:2" thắng
   32,5–35,5 % ở mọi cách đặt biên, trung bình −0,05 … +0,04 R mỗi lệnh; khoảng tin cậy của hướng nào cũng chứa 0 và chồng
   lên nhau. Tài khoản 10.000 $, 25 $ mỗi lệnh, sau 1 tháng: 9.840–10.170 $, sai số mỗi hướng khoảng ± 430 $.
2. **Lỗi "vùng nhảy" là có thật và xảy ra hằng ngày.** Luật hiện tại đổi bên 40,7 lần mỗi phiên (tính mọi vùng đang vẽ, theo
   giá đóng M1), 76 % đổi lại trong 30 phút. Phần lớn chỉ dời 2–3 điểm; dời ≥ 5 điểm: 8,7 lần/phiên; ≥ 10 điểm: 3,3 lần/phiên
   (tối đa 19,5 điểm). Ca người dùng gặp (dời 10–13 điểm) thuộc nhóm hiếm: chỉ 3 % vùng đang vẽ có hai vị trí lệch nhau
   ≥ 10 điểm, tất cả là vùng lớp gần (cụm 2–3 điểm quay đầu, lõi hẹp).
3. **Phủ cả hai vị trí rẻ hơn tôi nói trước khi đo.** Bề rộng trung vị 23,0 → 24,5 điểm; 82 % vùng rộng thêm dưới 5 điểm,
   4 % rộng thêm ≥ 10 điểm (thêm trung vị 2,0 · p90 6,8 · tối đa 33 điểm); vùng rộng nhất 45,8 → 56,0 điểm (0,47 U). Số vùng vẽ 8,6 → 8,1 (vùng rộng hơn thì luật "hai vùng
   cách nhau ≥ 0,30 U" loại thêm). Vùng không còn dời.
4. **Nới trần bề rộng 0,30 → 0,50 U không mua được gì.** Tỉ lệ thắng 1:2 vẫn 33 %; dừng lỗ trung vị 23 → 27–33 điểm; 45–68 %
   vùng rộng hơn 28 điểm. Thứ duy nhất cải thiện là râu nến M5 xuyên mép xa ngay trong nến chạm (27 % → 15–22 %), đổi bằng
   đúng phần dừng lỗ dài thêm. Giữ luật hiện tại mà nới trần thì vùng nhảy nặng hơn: dời ≥ 5 điểm 26,9 lần/phiên.
5. **Không có bề rộng "đúng" cho M5.** Tỉ lệ "chạm mép gần rồi bật 1 U mà lấn chưa tới x U" là 24 % (x = 0,3), 35 % (0,5),
   50 % (1,0) — trùng với x / (1 + x) của bước ngẫu nhiên (23 / 33 / 50 %). Nới rộng bao nhiêu thì tỉ lệ thắng tăng đúng
   bấy nhiêu, kỳ vọng không đổi. Bề rộng chỉ là chọn mức dừng lỗ chịu được.
6. **Khoá một vị trí** giữ nguyên bề rộng hiện tại, hết nhảy, kết quả lệnh không kém. Nhược: 19 % cụm có số đỉnh = số đáy
   nên phải thêm luật phụ để chọn phía; giá tới từ phía không được nới thì chạm thẳng lõi.

**Đề xuất: hướng 1 (phủ cả hai vị trí), giữ trần 0,30 U cho mỗi phía.** Mép gần lúc giá tới vẫn là mép hiện tại (báo cùng
lúc hoặc sớm hơn), mép xa lùi thêm trung vị 2 điểm, không cần luật chọn phía. Người dùng chốt hướng 1
ngày 28/12, đã sửa `Confluence.BoundsBoth` + `hl_ref.bounds_both`; vai chỉ đổi khi giá ra hẳn phía kia của vùng.

## 1. Số chính

Giai đoạn đo: 11/09 → 11/12/2026, 66 phiên, /NQ M1 đã bù chỗ nối 14/09. U trung vị 80 điểm. Nến M5 giờ chính: trung vị
40,8 điểm = 0,50 U; ngoài giờ chính 25,0 điểm = 0,30 U.

| Cách đặt biên (mã trong code) | Vùng vẽ | Rộng trung vị (p25–p75) | Rộng > 28 điểm | Lệnh / phiên | Dừng lỗ trung vị | Thắng 1:2 | TB R / lệnh | 10.000 $ sau 1 tháng | Râu M5 xuyên mép xa |
|---|---|---|---|---|---|---|---|---|---|
| Hiện tại: nới về phía giá, giá qua lõi thì đổi bên (F30) | 8,6 | 23,0 (16,8–30,0) | 31 % | 7,4 | 23,1 | 33,7 % | −0,013 | 9.949 | 27,3 % |
| **1. Phủ cả hai vị trí (U30)** | 8,1 | 24,5 (18,5–33,8) | 38 % | 7,3 | 25,5 | 33,4 % | −0,018 | 9.930 | 23,9 % |
| 2. Nới trần 0,50 U, phủ cả hai (U50) | 7,3 | 35,0 (27,2–49,2) | 68 % | 6,6 | 33,2 | 33,3 % | −0,018 | 9.937 | 15,4 % |
| 2. Nới trần 0,50 U, giữ luật hiện tại (F50) | 7,7 | 27,2 (20,2–39,0) | 45 % | 6,8 | 26,5 | 33,9 % | −0,005 | 9.983 | 21,6 % |
| 2. Nới trần 0,50 U, khoá một vị trí (L50) | 7,5 | 28,8 (23,2–39,5) | 50 % | 7,0 | 28,5 | 32,5 % | −0,045 | 9.836 | 20,3 % |
| 3. Khoá theo loại điểm quay đầu (L30) | 8,4 | 23,2 (16,8–30,5) | 33 % | 7,5 | 23,8 | 35,5 % | +0,042 | 10.165 | 26,2 % |
| 3. Khoá theo phía thành phần VP vươn xa hơn (V30) | 8,4 | 23,2 (16,8–30,5) | 34 % | 7,2 | 24,2 | 34,5 % | +0,013 | 10.051 | 26,4 % |

- Khoảng 5–95 % của R mỗi phiên (lấy mẫu lại theo phiên): hiện tại [−0,93; +0,71], hướng 1 [−0,95; +0,66], khoá (L30)
  [−0,50; +1,10]. Hiệu L30 − hiện tại: +0,41 R/phiên [0,00; +0,85] — sát 0, và bản khoá kia (V30) lẫn bản khoá trần 0,50 U
  không lặp lại ⇒ coi là nhiễu.
- Hai nửa giai đoạn (TB R / lệnh 1:2): hiện tại −0,009 / −0,017; hướng 1 −0,042 / +0,006; L30 +0,049 / +0,035; U50 −0,029 / −0,007.
- 1:1 thắng 45–48 % (TB −0,06 … −0,12 R); 1:3 thắng 25–27 % (TB −0,01 … +0,05 R).
- Lệnh kiểu chờ nến M5 đóng lại ra ngoài mép gần (dừng lỗ ngoài mép xa hoặc ngoài râu): 4,9–5,3 lệnh/phiên, dừng lỗ
  trung vị 38–49 điểm, thắng 1:2 30,6–33,2 %, TB −0,01 … −0,10 R, mọi khoảng đều chứa 0.

Đổi bên của luật hiện tại:

| | Trần 0,30 U | Trần 0,50 U |
|---|---|---|
| Đổi bên / phiên (mọi vùng đang vẽ) | 40,7 | 40,7 |
| Đổi lại trong 30 phút | 76 % | 76 % |
| Biên dời: trung vị / p90 / tối đa (điểm) | 2,5 / 6,8 / 19,5 | 6,9 / 13,8 / 31,1 |
| Dời ≥ 5 điểm / phiên | 8,7 | 26,9 |
| Dời ≥ 10 điểm / phiên | 3,3 | 13,1 |
| Vùng đang vẽ có hai vị trí lệch ≥ 5 điểm / ≥ 10 điểm | 16 % / 3 % | 65 % / 25 % |

## 2. Cách đo

- Cấu trúc vùng (cụm điểm quay đầu M30 + thành phần volume profile) lấy nguyên từ `hl_ref.py`, tính lại ở mỗi nến M30 trên
  cửa sổ 30 ngày như indicator; chỉ thay cách đặt biên. Luật "hai vùng cách nhau ≥ 0,30 U" áp riêng cho từng cách.
- Đi từng nến M1: giá đóng nến trước nằm ngoài vùng, nến này chạm vùng ⇒ một lần chạm; mỗi vùng, mỗi phía, mỗi phiên một
  lần (như luật báo Telegram).
- Lệnh máy: limit ở mép gần, dừng lỗ ngoài mép xa 1 điểm, chốt 1:1 / 1:2 / 1:3, phí + trượt 0,5 điểm, theo tối đa 2 phiên.
  Một nến M1 chạm cả đích lẫn dừng lỗ ⇒ tính thua. 25 $ = 1 R.
- Đây là so sánh hình học giữa các cách đặt biên trên cùng dữ liệu, không phải kiểm định mù, và không phải cách vào lệnh
  bằng order flow của người dùng.
- Kiểm: `python test_bien.py` — luật cũ trong bộ đo khớp `hl_ref.display` cũ ở 658 / 658 thời điểm (5.641 vùng); sau khi sửa, hướng 1 trong bộ đo khớp `display` mới; biên
  U / L / V và bộ chấm lệnh qua 17 ca dựng tay.

## 3. Chạy lại

`python ../vung_manh_m5_2026-12-15/prep.py` (dựng bộ đệm M1 nếu chưa có) → `python do_bien.py` (≈ 10 giây, ghi `ket_qua.json`).
