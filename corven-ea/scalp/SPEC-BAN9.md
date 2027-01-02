# SPEC bản 9 — chỉ lệnh tại zone, tại zone chỉ vào lệnh đảo chiều

Ngày 2027-01-02. Nguồn yêu cầu: ảnh lệnh 699 của trang `out/xem_lenh_v8.html` (lệnh sell tại zone hỗ trợ 30.012 – 30.047 ngày 30/06, nến xác
nhận 20:26, liền sau lệnh buy 698 đã được chấm "Vào đúng") kèm lời dặn:

> tại sao ở zone mà vẫn có những entry ngược hướng thế này nhỉ? Tôi đã comment vào trong các note rồi cơ mà. Bạn hãy đọc lại toàn bộ các nhận
> xét của tôi, sau đó ghi nhớ, rà soát, đối chiếu lại từng entry cụ thể tại zone để sửa theo feedback những sai lầm cụ thể và rõ ràng. Tắt hết
> các lệnh ko ở zone, ko báo cáo thông tin gì những lệnh đó nữa, hiện tại chưa cần thiết, tập trung cải thiện ở zone trước.

Một câu: bản 9 giữ nguyên tín hiệu của bản 8, chỉ còn lệnh tại zone và chỉ lệnh ngược hướng giá đã đi tới zone; khớp 38 / 41 nhận xét tại zone
của ba vòng (trang bản 8 chấm theo cùng bảng chỉ đạt 28 / 41); 479 lệnh, 7,4 lệnh/ngày, thắng 37,0 % (hoà vốn 35,0 %), R mỗi lệnh +0,073 với
khoảng 90 % còn chứa số 0 — CHƯA có gì được kiểm định (mục 6).

## 0. Quy ước

- Như SPEC-BAN8.md mục 0: chỉ NQ, chỉ giai đoạn học (65 phiên, 18/06 → 16/10/2026), không nhìn tương lai, vào market ở giá mở nến kế nến xác
  nhận, đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm như bản 6. Giai đoạn 2 chưa mở.
- Bản 8 đóng băng: `v8.py`, `bc8.py`, `r28_ban8.py` không đổi; `ve_v8.py` chỉ tách hàm `chu_lenh` ra khỏi `lenh_8` để trang bản 9 dùng lại (trang
  `out/xem_lenh_v8.html` dựng lại ra y hệt, có test). Code mới: `bc9.py` (bối cảnh), `v9.py` (bảng lệnh), `r29_ban9.py` (đo), `ve_v9.py` (trang).
- Giờ là giờ VN, là giờ NẾN XÁC NHẬN (cột giờ của file nhận xét là nến vào lệnh, muộn hơn 1 phút). Giá là giá trên trang.
- "Lệnh 748 bản 7" = số trên trang bản 7; số trên trang bản 9 ghi "#5".
- Lệnh không ở zone: không có trên trang, không có trong file số đo, không nhắc trong báo cáo — cho tới khi người học yêu cầu lại.

## 1. Bản 8 sai ở đâu

Lời dặn kèm file nhận xét vòng trước: "đừng phân tách lệnh tại zone thành tại zone quay đầu và zone đi tiếp nữa, gom chung lại tại zone để tôi
phân tích". Bản 8 hiểu thành "lệnh đi tiếp qua zone cũng là lệnh được vào" và đưa cả hai hướng vào mục Tại zone. Đó là hiểu sai: người học chỉ
muốn gộp MỤC trên trang; luật hướng đã được viết nhiều lần trong note và không hề bị rút lại. Hệ quả: 11 lệnh người học đã chấm sai hướng /
không khuyến khích lại xuất hiện ở mục Tại zone của trang bản 8 (496, 557, 563, 564, 573, 574, 576, 611, 1027 của bản 6; 743 của bản 7; và 699).

## 2. Sổ luật rút từ toàn bộ nhận xét

Đọc lại cả năm file ở gốc repo: `nhan-xet-lenh-thua.csv`, `nhan-xet-lenh-v4.csv`, `nhan-xet-lenh-v5.csv` (18 – 19/06, chưa có zone),
`nhan-xet-lenh-v6-vong4.csv` (trang bản 6), `nhan-xet-lenh-v7-vong1.csv` (trang bản 7). Số trong ngoặc = lệnh có nhận xét đó.

| # | Luật (lời người học, gom lại) | Nằm ở đâu trong code |
|---|---|---|
| 1 | Tới zone thì chỉ canh lệnh đảo chiều: giá tới từ trên → buy, từ dưới → sell (496, 557, 558, 563, 564, 566, 573, 574, 576, 611, 1027, 699) | `bc9.nhom9`: chỉ `nhom = 'zone'` được vào |
| 2 | Giá phá quá zone nhưng "chưa tạo thành move đi quá hẳn zone", còn "loanh quanh zone" thì vẫn là ở zone, hướng không đổi (573, 743) | `bc9.ghe9`: nến ra xa phải đủ 3 nến liên tiếp — **mới ở bản 9** |
| 3 | "Phá mạnh qua zone khá xa, sau đó quay lại test" là setup phá – hồi – retest, vào theo hướng phá (600, 736, 746) | `bc9.ghe9` (rt), `v8.rtz_c8` |
| 4 | Lệnh tại zone là lệnh của zone, không phải của range hay cấu trúc (497, 556) | zone xét trước mọi thứ khác |
| 5 | Zone bị quét qua quét lại, tạo nhiều range, giá ở lâu = vùng giá trị → bỏ mọi entry, cả hai hướng; zone mới chạm lại thì có hiệu lực ngay (748, 758) | `bc8.het_hieu_luc` (luật tạm) |
| 6 | Phải có một bên thất bại: trap (bóng ở đầu râu, râu đủ dài), hấp thụ, phân kỳ CVD ở hai đỉnh / đáy, kiệt sức. "Nến chạm zone" không phải tín hiệu (766); không có bóng thì không vào | `v8.signals8` |
| 7 | Nến xác nhận đóng mạnh, delta thuận hướng, đẹp nhất có bóng phe thắng trong thân; delta gần 0 hoặc rút râu dài → không vào (740) | `v8` (cửa delta 5 %, râu ≤ 1/3) |
| 8 | Biên độ đang rất mạnh → đứng ngoài (740) | `v8.AR_CAP` = 30 điểm |
| 9 | Vào ở nến xác nhận hợp lệ đầu tiên; nến trap tự đóng mạnh thì vào ngay tại nến trap (742, 762); vào muộn là lỗi (588) | `v8.trap_c8` |
| 10 | Stop-loss ngay sau bóng trap (bóng xa hơn nếu có hai); không có bên thất bại thì không quá 40 giá (556, 742) | `v8` (mép ngoài của bóng + 1 điểm; trần 30 điểm) |
| 11 | Đang tăng thì chờ nhịp hồi rõ mới tính trap sell; chuỗi mất cân bằng chỉ tính lần test đầu; phá tính theo giá đóng cửa | `v5` – `v8` (luật "chờ nhịp hồi" chưa có định nghĩa đo được) |

Luật 1 – 5 là bối cảnh; bản 9 sửa luật 1 (trả lại) và luật 2 (viết mới). Luật 6 – 11 là tín hiệu, giữ nguyên của bản 8.

## 3. Luật của bản 9 — `bc9.py`

**Tại zone** như bản 7, 8 (`bc7._pick`): zone còn hạn, sau lần ra xa gần nhất đã có nến chạm zone, cụm nến của tín hiệu chạm zone hoặc nằm quá
zone về phía bên kia. Khác duy nhất là thế nào là **đã ra xa**:

- Bản 7, 8: MỘT nến đóng cửa cao hơn mép trên + H (H = chiều cao zone) hoặc thấp hơn mép dưới − H là giá đã ra xa về phía đó.
- Bản 9: phải có **3 nến liên tiếp** (`N_XA = 3`) cùng đóng cửa như vậy; nến thứ ba trở đi mới là nến ra xa. Một, hai nến đóng lệch xa rồi giá
  quay lại thì giá vẫn đang quanh zone, "phía giá tới" không đổi, lần ghé không kết thúc.

Ca sinh ra luật — zone "VAL hôm qua" 30.197 – 30.239 ngày 01/07 (H = 42, ngưỡng dưới 30.155): nến 21:45 đóng 30.154,00 và nến 21:58 đóng
30.147,25, mỗi nến chỉ thấp hơn ngưỡng một chút rồi giá bật lên ngay. Bản 7, 8 đổi phía giá tới thành "từ dưới" → lệnh sell 22:06 (743) thành
"đảo chiều", lệnh buy sau nến trap 22:09 (744) thành "đi tiếp". Người học nói ngược lại: "giá phá quá zone nhưng chưa tạo thành move đi quá hẳn
zone. Giá vẫn đang loanh quanh zone thôi… entry này đang bị sai bias". Bản 9: giá vẫn tới từ trên suốt 21:40 – 23:12 → buy là đảo chiều.

**Cột `nhom`**, xét theo thứ tự: không tại zone nào → `ngoai` (tắt) · zone đã thành vùng giá trị (luật tạm của bản 8, không đổi) → `zone_gt`
(tắt, cả hai hướng) · lệnh ngược hướng giá đã đi tới → **`zone` (được vào, mục duy nhất của trang)** · còn lại → `zone_sai` (tắt).

**Chọn `N_XA`** theo 37 lần người học chấm hướng tại zone (`r29_ban9.HUONG`), không theo tỉ lệ thắng (`out/ban9_do.txt` mục 3):

| Cách tính (KX, số nến liên tiếp) | Tái hiện | Trượt |
|---|---|---|
| 1, 1 nến (bản 7, 8) | 34 / 37 | 561, 743, 744 |
| 1,25 hoặc 1,5 với 1 nến | 36 / 37 | 561 (ca 743 chỉ lọt nhờ 2,75 điểm) |
| 2 với 1 nến | 32 / 37 | thêm lệnh 742, retest 19:02 |
| **1, 3 nến (bản 9)**; 1 với 2, 5, 10 nến; 0,75 với 3 nến; 0,5 với 5 nến | 36 / 37 | 561 |
| 0,5 với 3 nến | 31 / 37 | thêm đợt 11:50 – 12:01 ngày 02/07 |
| 1,5 với 3 nến | 35 / 37 | thêm retest 19:02 |

Lấy 3 nến: giữa khoảng đạt (2 – 10). Đây là luật viết lại từ nhận xét trên ba ngày 30/06 – 02/07, chưa được kiểm trên số liệu nào khác.

## 4. Đối chiếu từng lệnh tại zone đã nhận xét — `r29_ban9.DOI_CHIEU`

42 dòng = mọi lệnh tại zone người học đã nhận xét ở ba vòng có zone (30 dòng từ trang bản 6, 11 từ trang bản 7, 1 từ ảnh trang bản 8), mỗi dòng
ghi nến xác nhận, phía, trang bản 9 phải có hay phải KHÔNG có lệnh đó, và lời nhận xét. 41 dòng được chấm (dòng còn lại — lệnh 588 "vào muộn quá"
— chỉ ghi lại: lệnh 16:00 người học chỉ ra đã có, lệnh 16:05 của bản 8, 9 đi từ nến trap khác). Bảng đầy đủ: `out/ban9_do.txt` mục 2.

| | Trang bản 8 (mục Tại zone) | Trang bản 9 |
|---|---|---|
| Đạt | 28 / 41 | **38 / 41** |
| 11 lệnh đã chấm sai hướng / không khuyến khích (496, 557, 563, 564, 573, 574, 576, 611, 1027, 743, 699) | cả 11 còn trên trang | không còn lệnh nào |
| 25 lệnh phải có (đã chấm đúng + lệnh bỏ lỡ) | 24 (thiếu 744) | 23 (thiếu 744, 561) |
| 5 lệnh phải không có vì lý do khác (740, 766, hai lệnh xác nhận muộn, 748) | 4 (còn 748) | 4 (còn 748) |

## 5. Ba dòng chưa đạt — cần người học nói rõ

1. **Lệnh 561 bản 6** (buy, 02/07 07:59, người học ghi "Vào lệnh chính xác"): giá tới zone kháng cự 30.087,75 – 30.118 từ dưới nên đây là lệnh
   cùng hướng giá đã đi tới → bản 9 tắt. Không cách tính nào ở mục 3 biến nó thành lệnh đảo chiều. Giữ luật chung (mười một nhận xét khác nói
   tại zone chỉ canh đảo chiều) thay vì sửa luật theo một ca.
2. **Lệnh 744 bản 7** (buy sau nến trap 22:09 ngày 01/07; người học: "khi đó có 1 entry #744, hướng buy", chấm "Vào sớm / muộn"): hướng buy nay
   đã đúng luật, nhưng không có tín hiệu nào đủ điều kiện — nến 22:10 delta +2 và nến 22:11 delta +4 (dưới cửa 5 % sinh ra từ nhận xét lệnh
   740); nến 22:12 đóng mạnh (delta +119) nhưng stop-loss sau bóng trap 30.206 cách giá đóng 42,75 điểm, quá trần 30 điểm.
3. **Lệnh 748 bản 7** (buy 23:12 ngày 01/07, zone đã thành vùng giá trị): vẫn còn (#5). Luật tạm cho zone hết hiệu lực từ 23:17; chưa tìm được
   điều kiện đo được nào tách lệnh này khỏi lệnh 746 (22:56, cùng zone, "Vào đúng") — SPEC-BAN8.md mục 8.1. Hai lệnh sell 23:04 và 23:09 cùng
   zone của trang bản 8 thì đã mất vì sai hướng.

## 6. Kết quả đo (giai đoạn học; bảng đầy đủ: `out/ban9_do.txt` mục 1)

| Nhóm | Lệnh | Mỗi ngày | SL giữa | Thắng | R mỗi lệnh | 90 % của R | 10.000 $ sau 1 tháng |
|---|---|---|---|---|---|---|---|
| **Bản 9: tại zone, lệnh đảo chiều** | 479 | 7,4 | 12,5 | 37,0 % | +0,073 | −0,03..+0,18 | 10.281 |
| – một vị thế một lúc | 417 | 6,4 | 12,0 | 36,9 % | +0,074 | −0,03..+0,17 | 10.248 |
| Đã tắt: tại zone, lệnh cùng hướng giá đã đi tới | 348 | 5,4 | 13,0 | 34,5 % | +0,027 | −0,13..+0,19 | 10.076 |
| Đã tắt: zone đã thành vùng giá trị | 323 | 5,0 | 13,0 | 29,4 % | −0,126 | −0,23..−0,02 | 9.671 |
| Để đối chiếu: mục Tại zone của trang bản 8 | 754 | 11,6 | 12,5 | 35,8 % | +0,048 | −0,04..+0,14 | 10.294 |

Hoà vốn 35,0 %. "10.000 $ sau 1 tháng" = 21 phiên, 25 $ mỗi lệnh.

- Lệnh đảo chiều trừ lệnh cùng hướng: thắng +2,5 điểm phần trăm (90 %: −4,2..+9,0), R +0,046 (−0,16..+0,24). **Không tách được khỏi nhiễu**:
  số liệu này không chứng minh luật "chỉ đảo chiều"; bản 9 làm theo cách đọc của người học, không phải theo kết quả đo.
- Bản 9 thắng trên hoà vốn ở cả hai nửa (38,4 % và 36,1 %) nhưng cận dưới khoảng 90 % của R còn dưới 0: chưa đạt "có dấu hiệu".
- Trong 479 lệnh (để người học soi, bản 9 không lọc theo): nến xác nhận đóng đã xuyên qua zone 63 lệnh, thắng 22,2 %, R −0,39 (−0,65..−0,12);
  không có bóng trap 52 lệnh, 25,0 %, −0,26; zone đã bị xuyên từ 4 lần 111 lệnh, 31,5 %, −0,10. Ngược lại: nến xác nhận đóng còn ở phía giá tới
  230 lệnh, 40,9 %, +0,20 (+0,04..+0,37); zone chưa bị xuyên lần nào 134 lệnh, 42,5 %, +0,24 (+0,04..+0,44). Đây là các lát cắt soi sau trên dữ
  liệu đã dùng để viết luật — gợi ý chỗ cần review, không phải kết quả kiểm định.

## 7. Hạn chế

1. Mọi nhận xét nằm trong bốn ngày (30/06 – 03/07, một lệnh 17/08) và được chấm sau khi đã thấy giá chạy. Mọi con số đo trên chính giai đoạn
   dùng để viết luật. Cần NQ sau 11/12/2026 để kiểm mù; giai đoạn 2 chưa chấm với bản 4 – 9.
2. Bằng chứng "retest zone đã phá" nằm trong `v8.signals8` vẫn tính zone bị phá theo luật một nến của bản 7; hướng được vào thì theo luật ba nến
   của bản 9. Đổi cho thống nhất sẽ làm mất lệnh 746 bản 7 (22:56, "Vào đúng": lệnh này chỉ có bằng chứng retest, và zone chỉ "bị phá" theo luật
   một nến). Chưa sửa; 61 trong 479 lệnh có bằng chứng này.
3. Luật ba nến làm giá "ở lại zone" lâu hơn: 40 lệnh của trang bản 9 là lệnh trang bản 8 không xếp ở mục Tại zone (có bộ lọc trên trang).
4. Số thứ tự lệnh đổi hẳn so với trang bản 8. Trang mới lưu nhận xét dưới khoá riêng, xuất file `nhan-xet-lenh-v9-vong1.csv`.

## 8. File, test, chạy lại

```
cd corven-ea/scalp
python r29_ban9.py      # đo -> out/ban9_do.txt (khoảng 10 giây)
python ve_v9.py         # trang -> out/xem_lenh_v9.html (479 lệnh, một mục)
python -m pytest tests/test_bc9.py tests/test_v9.py tests/test_r29.py tests/test_ve_v9.py -q
```

- `tests/test_bc9.py`: nến ra xa dựng tay từng nhánh (mỗi ca có bản lật gương), bản Python thuần viết theo lời so trên số ngẫu nhiên, cắt cụt,
  `nlt = 1` trùng `bc7.ghe` / `bc7.zone7` / cột zone của `bc8.context8`; thứ tự của cột `nhom`; mốc tương lai không lộ ra; zone của lệnh 743, 744, 699.
- `tests/test_v9.py`: tín hiệu và kết quả chấm y như bản 8; bảng của trang chỉ còn lệnh tại zone + đảo chiều; lệnh 699 đã mất.
- `tests/test_r29.py`: bảng đối chiếu không trùng, đủ, chỉ giai đoạn học; phép xét từng dòng; 36 / 37 lần chấm hướng; `out/ban9_do.txt` đúng từng
  chữ với kết quả chạy lại và không có dòng số đo nào của lệnh ngoài zone.
- `tests/test_ve_v9.py`: một mục; từng lệnh khớp bảng; không lệnh nào khác trên trang; bộ lọc; trang trong `out/` đúng là trang của mã hiện tại.
- Thử đột biến: cố ý sửa sai 35 chỗ trong `bc9.py`, `v9.py`, `r29_ban9.py`, `ve_v9.py` (mỗi lần một chỗ) rồi chạy test. Lần đầu test bắt được 30; 1 chỗ không áp được (mẫu thay thế trùng hai nơi); 4 chỗ lọt, trong đó 1 chỗ là sửa tương đương (không đổi kết quả) nên thay bằng chỗ sửa khác. Đã thêm test cho 3 chỗ lọt thật (`context9` phải truyền đủ tham số xuống, `bang_review` phải truyền đúng cờ giờ cấm) và chạy lại riêng 5 chỗ này: bắt đủ cả 5.
