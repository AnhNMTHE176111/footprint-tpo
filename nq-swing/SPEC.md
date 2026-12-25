# nq-swing — SPEC (Fable viết, Opus cài đặt)

Hướng mới sau khi scalping không có lợi thế (xem `corven-ea/KET-QUA.md`): **swing trên Nasdaq-100 (NQ), khung ngày,
chỉ buy, mua khi giảm sâu trong xu hướng tăng**. Luật lấy nguyên từ sách vở (RSI 2 ngày của Connors, 3 ngày giảm liên tiếp,
lọc SMA200) — **không dò tham số**. Việc của bộ máy: đo lại độc lập, trung thực, rồi đóng thành EA cho MT5 (Exness, mã USTEC).

## 0. Dữ liệu — `data/*.csv` (đã tải sẵn từ Yahoo Finance, công khai)

Cột: `t` (giây UTC lúc mở nến), `o,h,l,c`, `adj` (giá đóng đã điều chỉnh cổ tức), `v`.

| File | Là gì | Khoảng |
|---|---|---|
| `QQQ_1d.csv` | quỹ ETF Nasdaq-100, nến phiên chính 09:30–16:00 New York | 1999-03 → 2026-12 |
| `NDX_1d.csv` | chỉ số Nasdaq-100 | 1985-10 → 2026-12 |
| `NQ_1d.csv` | hợp đồng tương lai NQ nối liên tục **không bù giá** (có bước nhảy mỗi lần đổi hợp đồng) | 2000-09 → 2026-12 |
| `IRX_1d.csv` | lãi suất tín phiếu 13 tuần, % một năm (cột `c`) — dùng làm phí giữ lệnh qua đêm | 1970 → |
| `QQQ_1h.csv`, `NQ_1h.csv` | nến 1 giờ | 2024 → 2026-12 |

- Ngày của nến = ngày theo lịch New York của `t`. Bỏ ngày có `h == l`. Trùng ngày thì giữ dòng đầu.
- Giá dùng để tính = giá đã điều chỉnh: `o,h,l,c × adj / c`.
- Nguồn chính: **QQQ**. NDX và NQ để đối chiếu (ba nguồn phải cho cùng bức tranh).

## 1. Chỉ báo (giá trị của ngày `d` chỉ dùng nến ≤ `d`)

- `SMA(n)` = trung bình cộng `n` giá đóng gần nhất (NaN khi chưa đủ).
- `RSI(2)` kiểu Wilder: `up = EMA(max(ΔC,0), α = 1/2)`, `dn = EMA(max(−ΔC,0), α = 1/2)`, khởi tạo bằng giá trị đầu,
  `RSI = 100 − 100 / (1 + up/dn)`.
- `ATR14` = trung bình cộng 14 true range gần nhất; `TR = max(H−L, |H−C₋₁|, |L−C₋₁|)`.
- `IBS = (C − L) / (H − L)`.

## 2. Luật vào lệnh (chỉ buy) — xét lúc đóng nến ngày `d`

```
xu_hướng = C[d] > SMA200[d]
giảm_sâu = RSI2[d] < 10   HOẶC   C[d] < C[d−1] < C[d−2] < C[d−3]
tín_hiệu = xu_hướng VÀ giảm_sâu          (bản "rộng": thêm HOẶC IBS[d] < 0,2)
```
Vào ở **giá đóng** ngày `d`. Mỗi lúc chỉ một lệnh; đang có lệnh thì bỏ tín hiệu mới.

## 3. Hai cách thoát

**A — thoát khi hồi** (mặc định của nghiên cứu): thoát ở giá đóng ngày đầu tiên `j > d` có `C[j] > SMA5[j]`; quá 20 ngày thì thoát
ở giá đóng. Stop bảo vệ tuỳ chọn: `entry − kA × ATR14[d]` (hoặc `entry × (1 − p)`).

**B — stop + đích**: stop `= entry − kB × ATR14[d]` (mặc định `kB = 2`), đích `= entry + RR × kB × ATR14[d]` (`RR = 3` hoặc `4`);
quá 250 ngày thì thoát ở giá đóng.

Quy tắc khớp chung cho stop / đích (từ ngày `d+1`): giá mở vượt stop ⇒ thoát ở giá mở; giá mở vượt đích ⇒ chốt ở giá mở;
nến ngày chạm cả hai ⇒ tính **stop**; chạm stop trong ngày ⇒ thoát đúng giá stop.

## 4. Chi phí
- Khứ hồi: 0,02 % giá vào (≈ 5–6 điểm NQ; rộng tay so với thực tế).
- Giữ qua đêm (buy): `(IRX/100 + phụ_phí) / 252` mỗi ngày giao dịch giữ lệnh; `phụ_phí` mặc định 0, đo thêm ở 3 %/năm.

## 5. Phải đo (agent C) — `engine/swing.py`, `research/run_all.py`, `engine/tests/`

1. Bảng chính cho QQQ / NDX / NQ: số lệnh, lệnh/năm, tỉ lệ thắng, lãi TB, lỗ TB, tỉ lệ lãi/lỗ, kỳ vọng mỗi lệnh (%), hệ số lợi nhuận
   (tổng lãi / tổng lỗ), số ngày giữ, lệnh lỗ nặng nhất, mức đi ngược xấu nhất trong lúc giữ — cho A (không stop; stop 3×ATR; stop 3 %; stop 5 %)
   và B (`kB` ∈ {1, 2, 3} × `RR` ∈ {2, 3, 4}). Với B thêm: tỉ lệ chạm đích, R trung bình, R mỗi năm.
2. Theo giai đoạn (1985–98, 1999–2009, 2010–19, 2020–23, 2024–26) và **theo từng năm** (số lệnh, thắng, tổng %).
3. Đường vốn đánh giá theo từng ngày (không chỉ lúc đóng lệnh), khối lượng danh nghĩa = 1 × vốn lúc vào: lãi kép/năm, sụt giảm lớn nhất,
   tỉ lệ thời gian có lệnh, Sharpe theo ngày. So với mua-giữ.
4. Đối chứng: 1 000 lần vào ngày ngẫu nhiên có `xu_hướng`, giữ đúng phân bố số ngày của luật ⇒ phân bố tỉ lệ thắng và kỳ vọng; luật thật
   nằm ở phân vị nào. Với B: vào ngày ngẫu nhiên có `xu_hướng`, cùng stop / đích.
5. Vùng lân cận tham số (để xem **có phẳng không**, không phải để chọn cái tốt nhất): RSI ngưỡng {5, 10, 15, 20}; số ngày giảm {2, 3, 4};
   SMA xu hướng {100, 150, 200, 250}; SMA thoát {3, 5, 8, 10}; mỗi lần đổi một thứ.
6. Biến thể thực thi: vào ở giá **mở hôm sau**; tín hiệu lệch +1 ngày (vào trễ một ngày); bản "rộng" có IBS.
7. Phía sell đối xứng (RSI2 > 90 hoặc 3 ngày tăng, dưới SMA200) — để biết có nên làm hai chiều không.
8. Khoảng tin cậy 5–95 % của kỳ vọng mỗi lệnh (lấy mẫu lại theo năm).

Test (pytest): chỉ báo so với tính tay; mỗi quy tắc khớp ở mục 3 một ca dựng tay; phí giữ lệnh; không nhìn trước (cắt dữ liệu tại `m` ⇒ lệnh đã
đóng trước `m` không đổi); không chồng lệnh.

## 6. EA cho MT5 (agent D) — `ea/NqDipSwing.mq5`, `ea/ea_ref.py`, `ea/tests/`

- Gắn lên chart USTEC (khung bất kỳ). EA **tự dựng nến ngày phiên chính New York** (09:30–16:00) từ nến M30 của mã đang gắn:
  `O` = giá mở nến 09:30, `H/L` = cao/thấp nhất các nến có giờ mở New York trong [09:30, 16:00), `C` = giá đóng nến 15:30. Ngày có < 6 nến thì bỏ.
- Giờ New York = giờ máy chủ − độ lệch máy chủ so với UTC − 5 giờ (−4 giờ khi giờ mùa hè Mỹ: từ 02:00 Chủ nhật thứ hai của tháng 3
  tới 02:00 Chủ nhật đầu tiên của tháng 11). Độ lệch máy chủ: tự đo `TimeTradeServer() − TimeGMT()` khi chạy thật; trong Strategy Tester dùng input.
- Lúc giờ New York ≥ 16:00 (nến 15:30 đã đóng), mỗi ngày một lần: dựng nến hôm nay, tính chỉ báo mục 1, rồi
  (a) đang có lệnh và cách thoát A: `C > SMA5` hoặc quá số ngày giữ ⇒ đóng lệnh; (b) không có lệnh và có tín hiệu mục 2 ⇒ buy market.
  Cửa sổ vào lệnh 16:00–16:55 New York; spread vượt ngưỡng thì chờ và thử lại trong cửa sổ.
- Stop / đích đặt ngay trên lệnh (phía máy chủ), tính từ **giá khớp thật**.
- Khối lượng: có stop ⇒ theo % vốn rủi ro tới stop; không stop ⇒ theo % vốn danh nghĩa. Làm tròn **xuống** theo bước lot; dưới lot tối thiểu thì không vào và ghi log.
- Input (tên tiếng Anh, chú thích tiếng Việt): `InpEnableTrading` (**mặc định false = chỉ ghi log**), `InpMagic`, `InpExitMode` (A / B), `InpUseIbs`,
  `InpRsiBuy=10`, `InpDownDays=3`, `InpTrendSma=200`, `InpExitSma=5`, `InpAtrLen=14`, `InpProtectAtr` (A; 0 = không stop), `InpMaxHoldDaysA=20`,
  `InpStopAtr=2`, `InpRR=3`, `InpMaxHoldDaysB=250`, `InpRiskPct`, `InpNotionalPct`, `InpMaxLot`, `InpServerUtcOffsetAuto`, `InpServerUtcOffset`,
  `InpMaxSpreadPoints`.
- Khởi động lại không mất trạng thái: nhận lệnh của mình qua magic; ngày vào và ATR lúc vào đọc lại được (comment lệnh hoặc biến toàn cục của terminal).
- Mỗi lần đánh giá ghi một dòng CSV vào `MQL5/Files/NqDipSwing_log.csv` (ngày, O, H, L, C, RSI2, SMA5, SMA200, ATR14, tín hiệu, hành động, lý do).
  Khi khởi động in 10 nến ngày gần nhất kèm chỉ báo để người dùng soi với chart.
- `ea_ref.py`: bản Python của **đúng** chuỗi xử lý đó (đổi giờ, dựng nến phiên chính, chỉ báo, quyết định), từng hàm trùng tên với hàm trong `.mq5`.
  Test: đổi giờ quanh hai ngày chuyển giờ mùa hè; dựng nến trên dữ liệu M30 dựng tay; và trên dữ liệu NQ M1 thật của repo
  (`corven-ea/engine/data.py`, `load('NQ')`, giờ UTC) so với `QQQ_1d.csv` cùng ngày: tương quan lợi suất ngày, tỉ lệ ngày trùng tín hiệu.
- Biên dịch bằng `MetaEditor64.exe /compile` ⇒ 0 lỗi, 0 cảnh báo. **Không được mở `terminal64.exe`** (terminal của người dùng có EA khác đang gắn sẵn).

## 7. Bổ sung sau các vòng mổ lệnh thua (2026-12-25) — EA v1.10

Kết quả đo ở `KET-QUA.md` mục 4–6. Chỉ một thay đổi được giữ; mọi tham số ở mục 1–3 giữ nguyên.

- **Lệnh mua thêm** (chỉ cách thoát A). Gọi `P0` = giá đóng phiên chính của ngày vào lệnh gốc, `ATR0` = ATR14 của ngày đó.
  Ở lần đánh giá của một ngày sau ngày vào: nếu hôm đó không có tín hiệu thoát, chưa mua thêm lần nào, và `C ≤ P0 − 1 × ATR0`
  ⇒ buy thêm một lệnh ở giá đóng. Tối đa một lần cho mỗi lệnh gốc; thoát cùng lúc với lệnh gốc; số ngày giữ tối đa đếm từ lệnh gốc.
  Định nghĩa chuẩn: hàm `add_on` trong `research/vong_mua_them.py`.
- **Khối lượng ở cách thoát A luôn theo % vốn danh nghĩa** (kể cả khi bật stop bảo vệ): `InpNotionalPct = 50` cho lệnh gốc,
  `InpAddOnNotionalPct = 50` cho lệnh mua thêm ⇒ mặc định tối đa 1× vốn, không đòn bẩy. Cách thoát B vẫn theo % rủi ro tới stop.
- Input mới: `InpAddOnAtr = 1.0` (0 = tắt), `InpAddOnNotionalPct = 50`.
- **Không đưa vào EA** (đã đo và loại): mọi bộ lọc tín hiệu, mọi kiểu cắt lỗ sớm, lần mua thêm thứ hai, dời stop về hoà vốn.
- Chế độ chỉ ghi log giữ một **vị thế ảo** để log là sổ giao dịch giấy: `SE MUA` → (`SE MUA THEM`) → `SE DONG`.
- EA không vào lại ở chính ngày vừa thoát (bộ đo ở mục 5 thì cho phép); test đối chiếu `ea_ref.py` với bộ đo phải tính tới khác biệt này.
- Chỉ ghi log mà tài khoản quá nhỏ / thiếu ký quỹ để vào lot tối thiểu: sổ ảo vẫn ghi lệnh giấy (lot 0) kèm lời báo
  "chay that se BO vi …"; chạy thật thì vẫn bỏ lệnh như mục 6.
- Gắn EA ngay trong cửa sổ 16:00–16:55 khi lịch sử M30 chưa tải đủ 215 ngày và chưa giữ lệnh: chờ tải tiếp, hết cửa sổ mới
  chốt ngày là `KHONG`. Đang giữ lệnh hoặc chạy trong Tester thì không chờ.

## 8. Đợt 2 (2026-12-25): tăng số lệnh — mục tiêu mới thắng 50 % ở R:R 1:2

Người dùng: "quá ít lệnh", "winrate 50 % và R:R 1:2 cũng được", "tìm mọi cách để tăng số lệnh". Ở 1:2, không có lợi thế thì
chạm đích 33,3 % (chưa trừ phí). Thước đo chung để so các cách: **tổng R mỗi năm = số lệnh × R trung bình mỗi lệnh**.

### 8.1 Khung ngày — các cách tăng số lệnh (viết trước khi xem giai đoạn kiểm)
- Nới ngưỡng giảm sâu: RSI(2) < 15 / 20 / 25 / 30, 2 ngày giảm, IBS < 0,2 / 0,3, hợp của chúng.
- Bỏ lọc xu hướng: cho luật gốc vào cả khi giá dưới SMA200.
- Thêm thị trường cùng luật (S&P 500, Dow, Russell, các chỉ số ngoài Mỹ).
- Chỉ giữ qua đêm (buy lúc đóng cửa, thoát lúc mở cửa hôm sau).
- Stop k×ATR + đích 2R, k = 1 / 1,5 / 2.
- Phía sell đối xứng: RSI(2) > 90 hoặc 3 ngày tăng liên tiếp, thoát khi đóng dưới SMA5; đo cả bản chỉ sell dưới SMA200 lẫn bản
  bỏ lọc xu hướng.
- Hiệu ứng đầu tháng (một cấu hình duy nhất, viết trước khi đo): buy ở giá đóng của ngày giao dịch áp chót trong tháng, thoát ở
  giá đóng của ngày giao dịch thứ 3 tháng sau (giữ 4 phiên). So với lợi suất 4 phiên trung bình của cùng giai đoạn.
- **Chọn** trên QQQ 1999–2012: bản có tổng % mỗi năm cao nhất mà kỳ vọng mỗi lệnh ≥ 0,30 %. **Giữ** khi: phần lệnh THÊM (không
  có trong luật gốc) có kỳ vọng > 0 trên QQQ 2013–2026 với xác suất ngẫu nhiên < 5 % (lấy mẫu lại theo năm), cùng dấu trên
  NDX 1985–1998 và NQ, và đường vốn không sụt sâu hơn luật gốc quá 1,5 lần.

### 8.2 Trong ngày — dữ liệu và kỷ luật
- Dữ liệu: nến 1 phút BID của Dukascopy, mã `USATECHIDXUSD` (CFD Nasdaq-100), 2012 → 12/2026, tải bằng
  `data/fetch_dukascopy.py` vào bộ đệm ngoài repo. Giá lúc 16:00 New York lệch chỉ số NDX trung vị 0,02 %.
- **Tìm**: 2012–2018. **Kiểm**: 2019–2026 (không nhìn khi chọn tham số). Mỗi họ chỉ mang MỘT cấu hình sang giai đoạn kiểm.
- Chi phí khứ hồi 0,01 % giá vào (≈ 2,5 điểm ở 25.000); đo thêm ở 0,02 %.
- Mô phỏng theo nến 1 phút; một nến chạm cả stop lẫn đích thì tính là stop.
- Các họ (mọi lệnh thoát muộn nhất 15:55 New York, trừ họ qua đêm):
  1. Phá vùng mở cửa 5 / 15 / 30 / 60 phút đầu, stop ở mép kia của vùng, đích 2R.
  2. Đi theo đà trong ngày: tới giờ T giá đã đi xa hơn biên độ thường lệ của giờ đó thì đi theo, stop 1 biên độ, đích 2R.
  3. Đánh ngược: giá rơi xa hơn biên độ thường lệ trong xu hướng ngày tăng thì buy, đích 2R.
  4. Lấp khoảng trống mở cửa: đích = giá đóng hôm trước, stop = nửa khoảng trống.
  5. Giờ cuối: đi theo hướng của phần phiên trước đó, thoát lúc đóng cửa.
  6. Phá đỉnh / đáy hôm trước: đi theo, hoặc đánh ngược khi phá hỏng.
  7. Qua đêm sau ngày giảm sâu (đo trên nến ngày QQQ, bảng 4 của `research/tang_so_lenh.py`).
  8. Sau ngày giảm sâu (tín hiệu của luật gốc hôm trước): buy lúc 09:31 hoặc 10:00, stop 0,25 / 0,5 ATR ngày, đích 2R.
  9. Luật giảm sâu trên nến 30 / 60 phút: RSI(2) < 10 / 5 khi ngày đang trong xu hướng tăng, thoát khi nến đóng trên trung bình
     5 nến, giữ qua đêm hoặc thoát trong ngày, không có đích.
- Cấu hình được mang sang giai đoạn kiểm = R trung bình cao nhất trong các cấu hình có ≥ 150 lệnh ở giai đoạn tìm.
- **Giữ** một cấu hình khi trên giai đoạn kiểm: R trung bình sau phí > 0 với xác suất ngẫu nhiên < 5 % (lấy mẫu lại theo tháng)
  và R trung bình ở giai đoạn tìm cũng > 0. **Đạt mục tiêu** khi chạm đích ≥ 50 % ở cả hai giai đoạn.

### 8.3 Thay đổi được giữ — EA v1.20 (kết quả ở `KET-QUA.md` mục 8)
- **Lệnh dưới SMA xu hướng** (chỉ cách thoát A): tín hiệu giảm sâu được vào cả khi `C ≤ SMA200`. Lệnh gốc đó và lệnh mua thêm
  của nó dùng `InpBelowTrendSizePct` % khối lượng thường. Đóng đúng bằng SMA tính là "dưới". Trên hay dưới được tính lại từ nến
  của ngày vào lệnh gốc, không lưu thêm trạng thái.
- Input mới: `InpBelowTrend = true`, `InpBelowTrendSizePct = 50` (0 < giá trị ≤ 100). `InpBelowTrend = false` ⇒ đúng bản 1.10.
- Định nghĩa chuẩn: `half_size_table` trong `research/tang_so_lenh.py`.
- **Không đưa vào EA** (đã đo và loại): mọi họ luật trong ngày, phía sell, hiệu ứng đầu tháng, các bản nới ngưỡng. `InpUseIbs`
  (có từ bản 1.00) vẫn mặc định tắt vì không qua luật giữ ở NDX 1985–1998.
