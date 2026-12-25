# nq-swing — kết quả đo (2026-12-25)

**Câu hỏi:** bỏ scalping, chỉ làm Nasdaq. Có cách đánh khung lớn hơn nào có lợi thế thật, lý tưởng là R:R 1:3–1:4
với tỉ lệ thắng 40–50 %?

**Trả lời:**
1. **Có một lợi thế thật, nhưng hình dạng ngược với mục tiêu.** Mua lúc đóng cửa khi Nasdaq giảm sâu trong xu hướng tăng,
   thoát ở ngày đầu tiên giá hồi: thắng **71 %**, lãi trung bình +1,45 %, lỗ trung bình −1,63 %, kỳ vọng **+0,56 % mỗi lệnh**,
   khoảng 10 lệnh một năm, giữ 3,5 ngày. Vào ngày ngẫu nhiên cùng điều kiện chỉ thắng 57 %, kỳ vọng +0,12 %.
2. **Mục tiêu 1:3–1:4 thắng 40–50 % không đạt một cách bền vững.** Stop 2×ATR: đích 1:3 chạm 38 %, đích 1:4 chạm 33 %
   (cả 27 năm). Vào ngày ngẫu nhiên trong xu hướng tăng cũng chạm 35 % — phần lãi là đà tăng của Nasdaq, không phải điểm vào.
3. **Mổ từng lệnh thua, 20 giả thuyết sửa qua 12 vòng: giữ 1, loại 19** (trong đó 1 cái đạt luật về kỳ vọng nhưng loại vì
   rủi ro). Thứ được giữ: **mua thêm một lần** khi lệnh đang lỗ ≥ 1×ATR. Mọi kiểu cắt lỗ và mọi bộ lọc tín hiệu đều thua khi
   kiểm ở giai đoạn chưa nhìn.
4. **EA bản 1.10 đã viết, 73 test qua, biên dịch sạch — nhưng chưa chạy lần nào trong MT5.** Mặc định chỉ ghi log, không
   gửi lệnh; lệnh gốc 50 % vốn + mua thêm 50 % vốn, không đòn bẩy (mục 7).

---

## 1. Dữ liệu

| Nguồn | Khoảng | Dùng để |
|---|---|---|
| QQQ ngày (đã chỉnh cổ tức) | 03/1999 → 12/2026 | bộ đo chính |
| NDX ngày (chỉ số) | 10/1985 → 12/2026 | kiểm ở thời kỳ trước khi có QQQ |
| NQ ngày (hợp đồng nối, đã bù giá chỗ đổi hợp đồng) | 09/2000 → 12/2026 | xem có mang sang hợp đồng tương lai / CFD được không |
| Lãi suất tín phiếu 13 tuần, VIX | cùng kỳ | phí giữ lệnh, đặc điểm lúc vào |

Dữ liệu công khai của Yahoo, nằm trong [data/](data/), tải lại bằng [fetch_yahoo.py](data/fetch_yahoo.py).
Phí đã trừ trong mọi con số: 0,02 % khứ hồi + lãi suất mỗi đêm giữ lệnh.
Dữ liệu footprint NQ trong repo (06 → 12/2026) chỉ dùng để kiểm EA dựng nến ngày đúng; phần niêm phong của `corven-ea` không bị đụng.

## 2. Luật gốc (lấy nguyên từ sách, không dò tham số)

- **Xu hướng:** giá đóng trên SMA200.
- **Giảm sâu:** RSI(2) < 10, hoặc đóng cửa giảm 3 ngày liên tiếp.
- **Vào:** buy ở giá đóng của ngày có cả hai điều kiện. Chỉ buy, mỗi lúc một lệnh.
- **Hai cách thoát đem đo:**
  - *Thoát khi hồi:* thoát ở giá đóng của ngày đầu tiên đóng trên SMA5 (tối đa 20 ngày). Không stop.
  - *Stop + đích:* stop 2×ATR14, đích gấp 3 hoặc 4 lần stop.

Đặc tả đầy đủ: [SPEC.md](SPEC.md). Bộ đo: [engine/swing.py](engine/swing.py) (31 test). Mọi bảng: [research/run_all.py](research/run_all.py) → [research/out/](research/out/).

## 3. Luật gốc cho ra gì

### Thoát khi hồi

| Mã, khoảng | Lệnh | Thắng | Lãi TB / lỗ TB | Kỳ vọng | Hệ số lợi nhuận | Lỗ nặng nhất |
|---|---|---|---|---|---|---|
| QQQ 1999–2026 | 267 | 71,2 % | +1,45 / −1,63 % | +0,56 % | 2,19 | −8,0 % |
| NQ 2001–2026 | 244 | 67,2 % | — | +0,43 % | 1,90 | −8,5 % |
| NDX 1985–2026 | 440 | 69,8 % | +1,53 / −1,93 % | +0,48 % | 1,83 | −29,8 % (10/1987) |

- **So với vào ngẫu nhiên** (1 000 lần, cùng số ngày giữ, chỉ ngày trên SMA200): thắng 56,8 %, kỳ vọng +0,12 % (khoảng 5–95 %:
  −0,09 … +0,33 %). Luật thật nằm trên toàn bộ 1 000 lần.
- **Theo giai đoạn (QQQ):** 1999–2009 +0,70 %; 2010–2019 +0,40 %; 2020–2023 +0,61 %; 2024–2026 +0,72 %. Năm lỗ: 6 trên 27
  (2000–2026), nặng nhất −4,9 % (2016) tính trên đường vốn 1× vốn.
- **Chỗ yếu phải biết:**
  - **NDX 1985–1998 không có lợi thế** (+0,07 % mỗi lệnh, ngang vào ngẫu nhiên). Hiện tượng "giảm sâu thì bật lại" chỉ có từ
    cuối thập niên 1990; nó có thể mất đi như cách nó đã xuất hiện.
  - **Không stop nên đuôi rủi ro lớn:** lệnh vào 08/10/1987 lỗ −29,8 %; lệnh 08/2011 từng âm −13,5 % (trên NQ −16,4 %).
  - **Vào trễ là mất:** vào ở giá mở hôm sau thay vì giá đóng thì kỳ vọng còn +0,42 %.
  - **Đường vốn 1× vốn, không vay:** lãi kép 5,5 %/năm, sụt giảm lớn nhất −15,5 %, chỉ có lệnh 14 % thời gian. Mua-giữ QQQ:
    8,5 %/năm nhưng sụt giảm −83 %.

### Stop 2×ATR + đích 1:3 / 1:4

| Mã, khoảng | Đích 1:3: chạm đích · R mỗi lệnh | Đích 1:4: chạm đích · R mỗi lệnh |
|---|---|---|
| QQQ 1999–2012 | 31,5 % · +0,18 R | 28,9 % · +0,34 R |
| QQQ 2013–2026 | **42,5 %** · +0,63 R | 36,2 % · +0,71 R |
| NQ 2013–2026 | 37,3 % · +0,49 R | 30,0 % · +0,49 R |
| NDX 1985–1998 | 36,5 % · +0,30 R | 32,8 % · +0,43 R |
| QQQ cả 1999–2026 | 38,3 % · +0,46 R (141 lệnh) | 33,3 % · +0,57 R (114 lệnh) |

- **Vào ngẫu nhiên trong xu hướng tăng, cùng stop và đích 1:3:** chạm đích 35,3 % (khoảng 5–95 %: 31,9 … 38,7 %), +0,33 R.
  Luật thật 38,3 % chỉ ở phân vị 93; riêng từ 2010 kỳ vọng của luật ở phân vị 49 — tức **bằng vào bừa**.
- Mức không có lợi thế là 25 % (1:3) và 20 % (1:4). Phần vượt lên 35 % là do Nasdaq tăng, không do chọn điểm vào.
- Ô duy nhất chạm mục tiêu là QQQ 2013–2026 đích 1:3 (42,5 %). Cùng thời gian đó trên hợp đồng NQ chỉ 37,3 % — nến NQ chạy gần
  24 giờ nên stop bị quét cả ban đêm, và CFD USTEC giống NQ hơn là giống QQQ.
- Chỉ khoảng 5 lệnh một năm, giữ 26–34 ngày, đường vốn 1× vốn sụt giảm −45 %.
- **Kết luận: không dùng cách thoát này làm chính.** Muốn đúng hình "thắng ít, ăn dài" thì đây là thứ gần nhất dữ liệu cho,
  nhưng nó là cược vào xu hướng tăng của Nasdaq.

### Trong ngày, khung giờ (thăm dò nhanh, chưa dựng thành bộ đo có test)
QQQ nến 1 giờ, 722 phiên: đi theo giờ đầu, phá vùng dao động đầu phiên, đánh ngược khoảng trống mở cửa, đi theo giờ cuối —
không cái nào có ý nghĩa thống kê khi gắn stop và đích (|t| < 2).

## 4. Mổ lệnh thua (vòng 0)

Chỉ nhìn giai đoạn tìm giả thuyết: **QQQ 1999–2012** (112 lệnh thoát khi hồi, 33 lệnh thua; 54 lệnh stop + đích 1:3, 37 lệnh
chạm stop). Bản in đầy đủ: [research/out/vong0.txt](research/out/vong0.txt).

**Lệnh thua của cách thoát khi hồi:**
- Không lệnh thua nào giữ dưới 3 ngày. 24 trên 33 lệnh thua giữ từ 5 ngày; 12 lệnh đã đóng dưới SMA200 trong lúc giữ và
  riêng nhóm này gánh hơn nửa tổng lỗ.
- Lệnh thua đã âm ngay từ ngày đầu (trung bình −1,23 %, trong khi lệnh sẽ thắng +0,46 %).
- **Nhưng đo "nếu giữ tiếp thì sao":** lệnh còn mở sau 5 ngày → phần còn lại +1,43 % (thắng 85 %); ngày đầu tiên đóng dưới
  SMA200 → +1,05 %; ngày đầu tiên lỗ ≥ 1×ATR → +1,28 % (thắng 81 %); lỗ ≥ 2×ATR → +1,01 %.
- → **Lệnh thua là lệnh vào sớm, không phải vào sai.** Cắt nó là bán đúng trước nhịp hồi.

**Lệnh chạm stop của cách stop + đích:**
- Chỉ 9 trên 37 lệnh dính stop trong 5 ngày đầu; 14 lệnh dính sau hơn 20 ngày.
- 41 % lệnh dính stop đã từng lãi ≥ 1 R; 22 % đã lãi ≥ 1,5 R; 15 lệnh đã đóng dưới SMA200 trước khi dính stop.
- → Phần lớn là "xu hướng hết trước khi tới đích", không phải điểm vào tệ.

Bảng từng lệnh của toàn bộ 1999–2026 kèm phân loại (ghi sau khi các vòng đã chốt):
[mo_tung_lenh_A_QQQ.csv](research/out/mo_tung_lenh_A_QQQ.csv) (thoát khi hồi),
[mo_tung_lenh_B_13_QQQ.csv](research/out/mo_tung_lenh_B_13_QQQ.csv), [mo_tung_lenh_B_14_QQQ.csv](research/out/mo_tung_lenh_B_14_QQQ.csv).

## 5. Các vòng cải thiện

**Kỷ luật (viết trước khi nhìn số kiểm):** giả thuyết chỉ rút từ QQQ 1999–2012. Kiểm ở hai nơi chưa nhìn: QQQ 2013–2026 và
NDX 1985–1998. Bộ lọc được giữ khi nhóm bị bỏ kém nhóm được giữ ở QQQ 2013–2026 (xác suất hoán vị một phía < 0,10) và cùng
chiều ở NDX 1985–1998. Đổi cách thoát được giữ khi tổng lãi và hệ số lợi nhuận cùng tăng ở QQQ 2013–2026 và không giảm ở NDX
1985–1998. Bản in: [research/out/vong_cai_thien.txt](research/out/vong_cai_thien.txt).

### Cách thoát khi hồi (số là kỳ vọng mỗi lệnh: nhóm được giữ / nhóm bị bỏ)

| Vòng | Giả thuyết rút từ lệnh thua | Lúc tìm (1999–2012) | QQQ 2013–2026 | NDX 1985–1998 | Kết luận |
|---|---|---|---|---|---|
| 1 | Bỏ tín hiệu khi biên độ (ATR14/giá) cao hơn trung vị 1 năm của nó — 7 trên 10 lệnh lỗ nặng nhất nằm ở đây | +0,90 / +0,05 % | +0,60 / +0,41 % (p = 0,22) | −0,12 / +0,25 % (ngược chiều) | Bỏ |
| 2 | Bỏ tín hiệu khi giá đóng dưới SMA50 | +0,97 / +0,09 % | +0,39 / +0,73 % (ngược chiều) | +0,38 / −0,49 % | Bỏ |
| 3 | Chỉ vào khi giá đóng nằm trong 20 % đáy của nến ngày | +0,82 / +0,46 % | +0,59 / +0,42 % (p = 0,23) | +0,45 / −0,29 % (p = 0,08) | Bỏ — cùng chiều ở cả 4 nơi nhưng chưa đủ mạnh; ứng viên duy nhất đáng theo dõi |
| 4 | Bỏ tín hiệu khi VIX dưới 16,4 | +0,92 / +0,08 % | +0,57 / +0,42 % (p = 0,27) | −0,17 / +0,59 % (ngược chiều) | Bỏ |
| 5 | Thoát sau 5 ngày nếu chưa hồi | tổng +72 → +51 % | tổng +78 → +55 % | +12 → −22 % | Bỏ |
| 6 | Thoát khi đóng dưới SMA200 | +72 → +57 % | +78 → +70 % | +12 → +17 % | Bỏ |
| 7 | Stop 2×ATR / 4×ATR | +72 → +66 / +54 % | +78 → +69 / +64 % | +12 → +26 / +10 % | Bỏ |
| **8** | **Mua thêm một lần khi lệnh đang lỗ ≥ 1×ATR (ở giá đóng), thoát cùng lệnh gốc** | lệnh mua thêm +1,22 % (gốc +0,64 %) | **+1,07 %, thắng 89 %, 45 lệnh** (gốc +0,50 %) | +0,38 % (gốc +0,07 %) | **Giữ** |
| 9 | Mua thêm lần hai khi lỗ ≥ 2×ATR | +0,96 % | +1,93 %, thắng 100 %, 25 lệnh | +0,36 % | Đạt luật về kỳ vọng nhưng **không dùng**: ba phần cộng lại cháy tài khoản ở 10/1987 (−103 %) |

### Cách stop + đích 1:3 (số là R mỗi lệnh: nhóm được giữ / nhóm bị bỏ)

| Vòng | Giả thuyết | Lúc tìm | QQQ 2013–2026 | NDX 1985–1998 | Kết luận |
|---|---|---|---|---|---|
| 10a | Bỏ tín hiệu khi thị trường quá êm (ATR14 < 1,4 % giá) — nhóm này chỉ chạm đích 20 % | +0,56 / −0,37 R | +0,66 / +0,61 R (p = 0,48) | +0,55 / −0,28 R | Bỏ |
| 10b | Bỏ tín hiệu khi biên độ cao hơn trung vị 1 năm | +0,23 / +0,08 R | +0,67 / +0,59 R | +0,04 / +0,48 R (ngược chiều) | Bỏ |
| 10c | Chỉ vào khi giá đóng trong 20 % đáy nến ngày | +0,66 / −0,23 R | +0,65 / +0,61 R | +0,40 / +0,19 R | Bỏ |
| 10d | Bỏ tín hiệu khi giá còn cách đỉnh 1 năm chưa tới 4,4 % | +0,53 / −0,46 R | +0,65 / +0,61 R | +0,46 / −0,14 R | Bỏ |
| 11 | Dời stop về hoà vốn sau +1,5 R hoặc +2 R | tổng +9,8 → +9,0 / +12,1 R | +54,5 → +44,0 / +54,8 R | +22,3 → +19,5 / +16,5 R | Bỏ |
| 12 | Thoát khi đóng dưới SMA200; thoát nếu 10 ngày chưa lãi 0,5 R | +9,8 → +15,3 / +19,4 R | +54,5 → +56,6 / +44,4 R | +22,3 → +14,4 / +14,8 R | Bỏ |

**Đọc bảng:** lúc tìm, cả 8 bộ lọc đều cho nhóm bị bỏ kém hơn (6 cái rõ rệt, xác suất ngẫu nhiên 3–6 %), và không cái nào còn
đứng được ở nơi chưa nhìn. Đây chính là lý do phải có giai đoạn kiểm: nếu chỉ nhìn 1999–2012, tôi đã gắn 4–5 bộ lọc vào EA
và nó sẽ lọc nhầm.

## 6. Lệnh mua thêm — đo kỹ và tự phản biện

Bản in: [vong_mua_them.txt](research/out/vong_mua_them.txt), [vong_kiem_mua_them.txt](research/out/vong_kiem_mua_them.txt).

- **Ổn ở mọi giai đoạn:** QQQ 1999–2009 +1,44 %; 2010–2019 +0,85 %; 2020–2023 +0,88 %; 2024–2026 +1,70 %. Khoảng 3 lần một năm,
  thắng 86 %.
- **Ngưỡng không nhạy:** 0,5 / 1 / 1,5 / 2×ATR ở QQQ 2013–2026 cho +0,89 / +1,07 / +1,26 / +1,93 % — càng sâu càng tốt, không có
  ô nào gãy. Ngưỡng 1×ATR là số chốt từ giai đoạn tìm, không phải số đẹp nhất.
- **Lấy mẫu lại theo năm, lệnh mua thêm trừ lệnh gốc:** QQQ 2013–2026 +0,57 điểm % (khoảng 5–95 %: +0,28 … +0,92);
  1999–2012 +0,58 (−0,12 … +1,38); NDX 1985–1998 +0,31 (−0,34 … +0,85). Chắc ở giai đoạn gần đây, yếu ở hai giai đoạn cũ.
- **Lợi thế đến từ đâu:** phần lớn vì "lệnh chưa hồi" chứ không riêng vì độ sâu. Ở 2013–2026 cả hai cùng đẩy lên (giữ càng lâu
  chưa hồi và càng sâu thì phần còn lại càng lớn: ngày ≥ 5 và lỗ ≥ 2×ATR → +1,95 %); ở 1999–2012 không rõ thứ tự.
- **Cái giá:** mua thêm là tăng gấp đôi vị thế đúng lúc thị trường đang rơi.
  - 11 trên 76 lần mua thêm bị lỗ, nặng nhất 08/2011: gốc −8,0 % + thêm −5,7 % = −13,7 %; 02/2025: −7,1 %.
  - Kịch bản 10/1987 trên NDX: gốc −29,8 % + thêm −28,4 % = **−58 %** của một phần vốn.
- **Stop thảm hoạ 8×ATR** (chung cho cả hai lệnh) không phải bữa trưa miễn phí: 1999–2026 nó làm lãi kép giảm từ 8,7 xuống
  8,0 %/năm (QQQ) và biến lần vào 27/07/2011 trên NQ từ −14 % thành −27 %, vì giá chọc xuống rồi hồi; đổi lại ở 10/1987 nó cắt
  −58 % còn −25 %. Để tắt mặc định; đây là bảo hiểm, bật hay không là lựa chọn của bạn.

### Đường vốn theo ngày (thoát khi hồi + mua thêm, không stop)

| Kế hoạch (phần gốc + phần mua thêm, % vốn) | QQQ 1999–2026: lãi kép · sụt giảm lớn nhất | NQ 2001–2026: lãi kép · sụt giảm lớn nhất |
|---|---|---|
| chỉ gốc 100 % (chưa cải thiện) | 5,5 %/năm · −15,5 % | 4,1 %/năm · −14,1 % |
| 50 % + 50 % (tối đa 1× vốn) — **mặc định của EA** | 4,4 %/năm · −11,2 % | 3,6 %/năm · −12,4 % |
| 100 % + 100 % (tối đa 2× vốn) | 8,7 %/năm · −22,2 % | 7,1 %/năm · −24,6 % |
| 150 % + 150 % (tối đa 3× vốn) | 13,0 %/năm · −33,2 % | 10,6 %/năm · −36,5 % |
| 200 % + 200 % (tối đa 4× vốn) | 17,3 %/năm · −44,0 % | 14,0 %/năm · −48,3 % |

- Cùng mức sụt giảm, kế hoạch có mua thêm lãi hơn kế hoạch chỉ gốc (Sharpe QQQ 0,62 → 0,67; NQ 0,52 → 0,61). Cải thiện có thật
  nhưng vừa phải.
- Năm lỗ: 6 trên 27 (QQQ), 5 trên 25 (NQ). Năm tệ nhất ở mức 100 % + 100 %: −4,9 % (QQQ), −8,0 % (NQ).
- Ngày tệ nhất ở mức 100 % + 100 %: −12,6 % (QQQ), −14,3 % (NQ). **Đòn bẩy càng cao, một ngày kiểu 1987 càng gần mức cháy.**
- Các số này chưa gồm trượt giá lúc 16:00 và phí qua đêm riêng của sàn; phụ phí 3 %/năm chỉ làm kỳ vọng giảm từ 0,56 xuống
  0,52 % mỗi lệnh vì giữ ngắn.

<!--EA-->
## 7. EA — bản 1.10

**Trạng thái: biên dịch 0 lỗi 0 cảnh báo bằng MetaEditor; chưa chạy lần nào trong MT5, kể cả Strategy Tester.** Tôi không mở
terminal vì máy đang gắn EA khác trên tài khoản thật; bước chạy thử là của bạn (cuối mục này).

**EA làm gì**
- Gắn lên chart USTEC, khung nào cũng được. EA tự dựng nến ngày của phiên chính New York (09:30–16:00) từ nến M30, bỏ ngày
  lễ Mỹ, và mỗi ngày quyết định đúng một lần trong 16:00–16:55 giờ New York. Không dùng nến D1 của sàn.
- Mặc định là luật ở mục 2 + thứ duy nhất được giữ ở mục 5: thoát khi hồi (giá đóng > SMA5, tối đa 20 ngày, không stop),
  lệnh gốc 50 % vốn, mua thêm một lần 50 % vốn khi giá đóng ≤ giá vào − 1×ATR. Tổng tối đa 1× vốn, không đòn bẩy.
- `InpEnableTrading = false` (mặc định): không gửi lệnh nào. EA giữ một sổ lệnh giấy và ghi `SE MUA` → `SE MUA THEM` →
  `SE DONG` kèm % lãi lỗ vào Journal và file `MQL5\Files\NqDipSwing_log.csv`.
- Cách thoát stop + đích có sẵn (`InpExitMode = EXIT_B`, stop 2×ATR, đích 1:3) nhưng không phải mặc định, vì mục 3 cho thấy
  nó không đạt mục tiêu.
- Không đưa vào EA: mọi bộ lọc và mọi kiểu cắt lỗ đã bị loại ở mục 5, lệnh mua thêm lần hai. Stop thảm hoạ có ô
  `InpProtectAtr` nhưng mặc định tắt (mục 6).

**Đã kiểm bằng gì (không cần MT5)** — 73 test của EA, cả bộ 116 test đều qua
- Khối hàm tính toán của file .mq5 được biên dịch bằng C++ rồi so từng số với bản Python, trên dữ liệu giả và trên NQ thật.
- Nguyên file .mq5 chạy trên một MT5 giả, 25 kịch bản: sổ lệnh giấy, lệnh gốc + mua thêm, đóng dở rồi thử lại, sàn khớp
  nhưng mất hồi âm, khởi động lại giữa chừng, sàn xoá comment, tài khoản netting, lịch sử M30 chưa tải xong, tài khoản quá nhỏ.
- Chạy lại toàn bộ QQQ: 266 lệnh gốc và 76 lệnh mua thêm, ngày vào / ngày mua thêm / ngày thoát trùng 100 % với bộ đo.
  EA cần 215 ngày khởi động nên bỏ lệnh 06/01/2000.
- Nến ngày dựng từ NQ M1 thật so với QQQ: 81/81 ngày trùng điều kiện giảm sâu.

MT5 giả chỉ mô phỏng theo cách tôi hiểu MT5, nên nó không thay được việc chạy thật.

**Chưa kiểm được — chỉ MT5 thật mới trả lời**
- Sàn khớp lệnh ra sao: mã trả về, comment có bị cắt không, hai vị thế cùng mã trên tài khoản thật.
- Lot tối thiểu, ký quỹ, phí qua đêm của USTEC trên Exness; sàn có đủ khoảng 315 ngày nến M30 không.
- Biến toàn cục của terminal và file CSV có ghi đúng qua các lần tắt mở máy không.
- Giá: EA vào ở giá CFD trong 16:00–16:55, bộ đo dùng giá đóng 16:00. Vào trễ hẳn sang giá mở hôm sau thì kỳ vọng còn
  +0,42 % mỗi lệnh (mục 3), nên lệch vài phút không phải rủi ro chính; trượt giá và spread lúc đó thì chưa đo.

**Hạn chế đã biết, chưa sửa**
- Ngày Mỹ đóng cửa sớm (13:00): EA vẫn chờ tới 16:00; nếu CFD đã nghỉ thì lệnh vào bị bỏ lỡ, lệnh thoát trễ sang hôm sau.
- Stop / đích khớp ở phía sàn không sinh dòng CSV (chỉ thấy trong lịch sử tài khoản).
- Ngày thị trường nghỉ đột xuất (không có trong lịch lễ của EA) có thể tạo ra một nến ngày giả.
- Tài khoản netting không mua thêm được; EA tự tắt phần đó và báo một dòng trong Journal.

**Cách tự chạy thử**
1. Chép [NqDipSwing.mq5](ea/NqDipSwing.mq5) vào `MQL5\Experts` của terminal, mở bằng MetaEditor, bấm F7.
2. Strategy Tester: mã USTEC, khung M30, kiểu "1 minute OHLC", ít nhất 2 năm, `InpServerUtcOffset` = độ lệch giờ máy chủ so
   với UTC (Exness thường là 0 — kiểm bằng cách so giờ nến với giờ UTC). Chạy lần đầu với `InpEnableTrading = false`, đọc
   Journal và file CSV (trong Tester, file nằm ở thư mục `MQL5\Files` của agent chạy test, không phải của terminal); lần hai
   bật `true` (Tester không dùng tiền thật) để xem phần gửi lệnh.
3. Tài khoản demo vài tuần, vẫn để `false`, xem mỗi ngày có đúng một dòng lúc 16:00 New York.
4. Chỉ bật `true` trên tài khoản thật sau khi ba bước trên khớp với bảng lệnh ở `research/out/`.

## 8. Tôi đã sai ở đâu trong đợt này

- **Tin bảng chia nhóm lúc tìm.** Sáu trong tám bộ lọc có xác suất ngẫu nhiên 3–6 % lúc tìm, và cả tám đều trượt khi kiểm. Chia 20 đặc điểm × 3 nhóm
  trên 54–112 lệnh thì kiểu gì cũng ra vài ô đẹp. Bài học: ô đẹp lúc tìm chỉ là câu hỏi, không phải câu trả lời.
- **Luật giữ thiếu vế rủi ro.** Vòng 9 (mua thêm lần hai) qua được luật tôi viết sẵn vì luật chỉ hỏi kỳ vọng. Phải dựng đường
  vốn mới thấy nó cháy ở 1987. Từ đó mọi thay đổi làm tăng vị thế đều phải qua bảng đường vốn và kịch bản xấu nhất.
- **Đối chứng đầu tiên cho lệnh mua thêm sai cách.** Tôi so với "mua thêm ở một ngày ngẫu nhiên trong lúc lệnh còn mở" — phép
  chọn đó ngầm biết lệnh kéo dài bao lâu. Đã thay bằng bảng nhân quả (mua ở ngày thứ k nếu còn mở × độ sâu).
- **Đặc tả EA thiếu ngày lễ Mỹ** (CFD vẫn có nến tới 13:00 nên tạo ra ngày giả) — agent viết EA bắt được và thêm bộ lọc.
- **Kỳ vọng ban đầu về stop + đích.** Số thăm dò của tôi (36–38 % ở 1:3) đúng, nhưng tôi chưa tách đà tăng của thị trường; đối
  chứng 1 000 lần của agent đo mới cho thấy vào bừa cũng 35 %.

## 9. File

- Đặc tả: [SPEC.md](SPEC.md). Bộ đo + test: [engine/](engine/). Bảng luật gốc: [research/run_all.py](research/run_all.py).
- Mổ lệnh và các vòng: [mo_lib.py](research/mo_lib.py), [vong0_mo_lenh_thua.py](research/vong0_mo_lenh_thua.py),
  [vong_cai_thien.py](research/vong_cai_thien.py), [vong_mua_them.py](research/vong_mua_them.py),
  [vong_kiem_mua_them.py](research/vong_kiem_mua_them.py), [bang_lenh_thua.py](research/bang_lenh_thua.py);
  test ở [research/tests/](research/tests/).
- EA: [ea/NqDipSwing.mq5](ea/NqDipSwing.mq5), bản đối chiếu Python [ea/ea_ref.py](ea/ea_ref.py), test ở [ea/tests/](ea/tests/).
- Chạy lại mọi thứ từ thư mục `nq-swing`: `python -m pytest engine/tests research/tests ea/tests -q`, rồi
  `python research/run_all.py` và các file `research/vong*.py`.
