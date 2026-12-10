# Vòng 3 — đề xuất sửa đổi (Fable, 2026-12-10)

> Theo SPEC-V2 mục 13. Chỉ dùng dữ liệu, tín hiệu, chart **< 2026-11-07**.
> Fable **không gọi `run()`, không gọi `simulate()`**. Mọi số dưới đây là đếm trên 20 lệnh vòng 2 ([trades.csv](../vong2/trades.csv)), 29 ứng viên `scan()` của cấu hình vòng 2, và ứng viên `scan()` của ba cấu hình nới. Đó là **ước lượng**, và đếm cũng là một lần nhìn kết quả (mục 5 liệt kê đủ những gì đã đếm).
> Ảnh đã tự xem: cả 6 lệnh SL; 5 lệnh TP liên quan (3 lệnh đánh ngược thắng 09-17 03:45, 09-29 05:41, 10-21 03:01 và 2 lệnh thuận chỉ có hấp thụ 10-01 06:10, 10-05 07:19).

## Kết luận

Hai đề xuất, cài theo thứ tự, xét nhận riêng:

1. **Nới — mốc đổi vai** (biến thể 5): ngày Giảm, VAL của D1…D5 được **sell** khi giá tới từ dưới; ngày Tăng, VAH của D1…D5 được **buy** khi giá tới từ trên. Lệnh thuận hướng. Ước lượng thêm khoảng 8 lệnh. Lời lỗ **chưa biết**.
2. **Lọc — lệnh đánh ngược phải có kiệt sức** (biến thể 6): chỉ xét nếu đề xuất 1 được nhận **và** sau đó còn ≥ 24 lệnh. Ước lượng loại 4 SL / 0 TP.

Nếu đề xuất 1 không nhận thì **dừng** (mục 13.6): đề xuất 2 đứng một mình còn 16 lệnh, không thể nhận.

## 1. Kiểm lại bảng mổ SL của Opus

Sáu dòng mô tả đúng với ảnh. Sửa và bổ sung:

| Chỗ | Sửa / bổ sung |
|---|---|
| Nhận xét "Đánh ngược: 8 lệnh, 3 TP / 5 SL, Tổng **−1,3R**" | Sai số. Cộng cột `r`: +5,70 − 5,19 = **+0,5R** (khớp [bang.md](../vong2/bang.md): +0,064R/lệnh × 8). Nhóm này hoà, không âm. |
| "Chỉ có hấp thụ 0 TP / 4 SL" | Lệnh 10-23 12:37 là `stacked_moi+hap_thu`, không phải chỉ hấp thụ. Gọi đúng: **đánh ngược mà không có kiệt sức** 0 TP / 4 SL. |
| [10-23 09:21 buy](../vong2/sl/2026-10-23_0921_buy.png) | Ngoài "sát 09:30": lúc 09:14 một nến delta khoảng −550 đã **đóng dưới vùng** (29020, mép dưới 29043,75). Lệnh buy vào khi VAL vừa bị bán thủng 7 phút trước. Sau 09:30 giá quay lại vùng, **bị đẩy xuống lần nữa** tới 28990 rồi mới tăng. |
| [10-08 05:09 buy](../vong2/sl/2026-10-08_0509_buy.png) | Cùng hình: 04:53–05:00 giá đóng dưới vùng tới 31216 (nến delta khoảng −210), rồi mới bật lên. |
| [11-03 10:48 buy](../vong2/sl/2026-11-03_1048_buy.png) | Từ 09:50 giá cắt qua VAL ít nhất 5 lần, có lúc đóng dưới vùng 60 điểm. Giá vào cao hơn mép trên vùng 15 điểm. |
| [10-23 12:37 buy](../vong2/sl/2026-10-23_1237_buy.png) | Đồng ý: vùng đang là kháng cự. Nến ngay sau nến tín hiệu là nến đỏ delta khoảng −150 có chấm Bid lớn ngay trong vùng: phe sell đang giữ VAL từ dưới. |

Điểm chung Fable thấy ở 4 lệnh 10-08, 10-23 09:21, 10-23 12:37, 11-03: **VAL đã bị nến đóng xuyên xuống trước khi có tín hiệu buy**. Đây là quan sát để dẫn tới giả thuyết 4, không phải luật lọc (luật "vùng đã bị đóng xuyên" đã hỏng ở vòng 1).

## 2. Bảng giả thuyết (viết trước khi đếm)

Cột "Dự đoán" viết trước (bản ghi: `scratchpad/fable_v3/gia-thuyet-truoc-khi-dem.txt`); cột "Đếm" làm sau. Giờ New York.

| # | Giả thuyết · cơ chế | Nguồn | Luật một cách viết | Loại | Dự đoán | Đếm | Số phận |
|---|---|---|---|---|---|---|---|
| 1 | **Đánh ngược phải có kiệt sức.** Hấp thụ chỉ cho thấy một nhóm sell bị kẹt trong 3 nến; ngược hướng ưu tiên thì phe sell còn đông. Kiệt sức mới nói "đáy không còn người bán". | CORVEN [transcript.md](../../../../corven-meet/2026-11-07/transcript.md) [0:36:21]: "đảo chiều thì [cần] kiệt sức buy, với lại quan trọng phải phá được cấu trúc"; [1:00:09]: "nó trap đáy một lần nữa và bị kiệt sức đáy → vào được"; [0:56:05]: "đang giảm mạnh thì không buy được, không đánh đảo chiều được" | Lệnh `danh_nguoc = 1` phải có `kiet_suc` trong danh sách tín hiệu thứ hai | lọc | loại 4 SL / 0 TP, còn 16 | Đúng 4 SL / 0 TP. 4 ứng viên đang bị che (09-29 05:43, 10-08 05:28, 10-21 03:03, 10-23 09:25) cũng bị loại, **không mở ra lệnh mới** | **Đề xuất 2**, chỉ khi đi sau đề xuất 1 |
| 2 | **Đích lệnh đánh ngược là POC**, không phải 2R cố định. | Fabio [GIAO-AN.md](../../../../video-notes/fabio-bootcamp/GIAO-AN.md) Bài 7 mục 1: "ở hai rìa range thấy rõ phe bị kẹt thì có thể đánh ngược, nhắm về POC" | TP lệnh đánh ngược = POC đích của mốc | quản lý | POC ≥ 2R (luật 2.7) nên TP xa hơn; không cứu SL nào | POC đích cách giá vào **2,7R → 15R**. Cả 3 TP (MFE 2,3–3,0R) không tới | **Bỏ** |
| 3 | **Hoà vốn tại +1R, chỉ cho lệnh đánh ngược.** Lý do mới so với vòng 2: hai TP bị mất khi đó đều là lệnh thuận. | Fabio Bài 6 (Momentum): "chạm 1:1 thì dời stop về hoà vốn"; CORVEN không nói (E11) | `be_at = 1.0` khi `danh_nguoc = 1` | quản lý | cứu 11-03; chỉ 1 lệnh | Cứu đúng **1** lệnh (11-03), không mất TP nào | **Bỏ**: không đạt 2a (≥ 3 lệnh); và là cắt lại giả thuyết đã hỏng sau khi biết lệnh nào bị mất |
| 4 | **Mốc đổi vai.** VAL đã bị bán thủng trong ngày Giảm thì thành kháng cự: phe sell bảo vệ nó khi giá hồi lên. Bot đang chỉ cho buy ở đó, tức đứng sai phía của đúng cái mốc này. | Fabio Bài 3 mục 3: "Giá được chấp nhận bên ngoài… chuyển sang mô hình xu hướng, và mức cũ đổi vai (hỗ trợ thành kháng cự)"; Bài 5 mục 4 (reload). CORVEN [THU-THAP-2](../../../../benzo-trader/research/nq_setup_2026-11-26/THU-THAP-2-meet-chart.md) D9 [0:20:31]: "retest lên range… → sell xuống. Chỗ này đỉnh kiệt sức nữa"; B7 [1:16:56]: "bị break qua, rồi test lại vùng đấy" | VAL (D1…D5) cho sell khi hướng ưu tiên Giảm; VAH (D1…D5) cho buy khi Tăng; vị trí, stop dùng nguyên luật 2.5, 2.6 của phía đó | nới | thêm 5–12 lệnh thuận | Ứng viên 29 → **42** (+13: 6 nửa đầu, 7 nửa sau), ước lượng khoảng **8 lệnh** | **Đề xuất 1** |
| 5 | **POC ngày Cân bằng**, đánh hai hướng. POC là mốc tốt nhất của vòng 2 (5 TP / 1 TIME). | CORVEN B4: "POC cũng là HVN". **Nguồn chống:** Fabio Bài 4 mục 5 "Không đánh ở giữa vùng", mục 10: POC vùng đang cân bằng là nam châm | POC cho cả buy và sell khi `H = CanBang` | nới | thêm 3–6 | +4 ứng viên | **Bỏ**: Fabio nói ngược lại; lý do duy nhất là dòng "POC" đẹp trong bảng tách (mục 8.6 cấm) |
| 6 | **Luật đích 1,7R thay 2R.** | CORVEN [0:58:35]: "1,7R — nó sấp sỉ 2R rồi thì có thể [chơi]" | Luật 2.7: ngưỡng `1,7 × R_dự kiến` | nới | thêm 2–5 lệnh đánh ngược, nhóm yếu | +**1** ứng viên (11-06 13:40, stop 68 điểm) | **Bỏ** |
| 7 | **Ngày Giảm không buy đánh ngược ở VAL.** Đánh ngược ở rìa là mô hình của ngày cân bằng. | Fabio Bài 3 mục 2: "D (cân bằng): đánh ngược ở hai rìa"; CORVEN A2: "đi range thì đánh theo range, trend mới đánh theo trend" | Bỏ lệnh đánh ngược khi `H ≠ CanBang` | lọc | loại 2 TP / 4 SL | Loại 2 TP (09-29 05:41, 10-21 03:01) / 4 SL, nhóm bị loại −0,3R | **Bỏ**: mất 2 trong 3 lệnh đánh ngược thắng; giả thuyết 1 tách tốt hơn |
| 8 | **Đang giảm mạnh thì không buy đảo chiều.** | CORVEN [0:56:05] | Nguồn không cho số đo "mạnh" | lọc | — | Cột `di_toi_vung_30nen`: SL −50…+17, TP −32…+1, không tách | **Bỏ**: không có con số |
| 9 | **Đóng lệnh phiên Âu trước 09:30.** | Không có nguồn | — | quản lý | 1 lệnh | 1 lệnh (10-23 09:21) | **Bỏ**: không đạt 2a |

Bảy giả thuyết vòng 2 không lặp lại, trừ giả thuyết 3 (hoà vốn) với lý do đã ghi, và vẫn bỏ.

## 3. Đề xuất 1 — mốc đổi vai (nới)

### Luật

Thêm vào SPEC-V2 mục 2.3:

> **2.3b (vòng 3).** Với mốc thuộc `D1…D5`: **VAL cũng cho sell khi `day.H = Giam`; VAH cũng cho buy khi `day.H = Tang`.** Lệnh loại này là **lệnh thuận** (không xét luật đích 2.7). Vị trí và stop dùng nguyên 2.5, 2.6 của hướng lệnh: sell tại VAL cần `wh ≥ L − Z`, `Close[i] ≤ L + Z`, `min(Close[i−32 … i−3]) < L − Z` (giá tới từ dưới, tức đã có nến đóng dưới vùng), `SL = max(wh, L + Z) + 2,0`. Buy tại VAH đối xứng. Mốc `DEV` và ngày Cân bằng: không đổi.

Không có con số mới. Xác nhận X1–X5, khung giờ, khoá mốc, TP 2R giữ nguyên. Hấp thụ (X5a) tự áp theo hướng lệnh.

### Chỗ sửa code

```python
# corven_bot.py — Cfg
doi_vai: bool = False          # vòng 3: VAL sell ngày Giảm / VAH buy ngày Tăng (D1…D5)

# corven_bot.py — zone_cands, thay 3 khối `if z.moc == ...` đầu vòng lặp
withbias = (H == 'Tang' and s == 1) or (H == 'Giam' and s == -1)
flip = cfg.doi_vai and withbias and z.nhom != 'DEV'
if z.moc == 'VAH' and s != -1 and not flip:
    continue
if z.moc == 'VAL' and s != 1 and not flip:
    continue
if z.moc == 'POC' and not withbias:
    continue
# phần còn lại giữ nguyên; `fade` tự ra False vì withbias = True.
# thêm doi_vai=int(z.moc in ('VAH','VAL') and ((z.moc == 'VAH') == (s == 1))) vào dict để báo cáo tách dòng.

# rounds_cfg.py — cho phép vòng đổi tham số Cfg
ROUND_CFG = {3: dict(doi_vai=True)}
# cfg_of(r): replace(Cfg(), extra=..., **{k: v for q in sorted(ROUND_CFG) if q <= r for k, v in ROUND_CFG[q].items()})
```

Test cần viết: cờ tắt → 29 ứng viên / 20 lệnh vòng 2 không đổi; cờ bật → **42 ứng viên** (số Fable đếm, để đối chiếu); sell VAL ngày Giảm nhận, ngày Tăng / Cân bằng loại; thiếu nến đóng dưới vùng trong 30 nến → loại; DEV loại; lệnh đổi vai có `danh_nguoc = 0`.

### Vì sao (2a, 2b)

- **Trên chart (≥ 3 lệnh):** [10-23 12:37](../vong2/sl/2026-10-23_1237_buy.png) giá hồi lên VAL từ dưới, nến kế tiếp là nến đỏ delta −150 đóng dưới vùng, giá rơi tiếp 60 điểm. [10-23 09:21](../vong2/sl/2026-10-23_0921_buy.png) VAL thủng lúc 09:14, giá hồi lên vùng hai lần (09:20–09:27 và 09:32) đều bị đẩy xuống. [10-08 05:09](../vong2/sl/2026-10-08_0509_buy.png) VAL thủng 04:53, giá hồi lên trên vùng rồi 05:15–05:17 ba nến đỏ đóng lại dưới vùng. Cả ba là ngày Giảm, và cả ba lần bot đứng phía buy.
- **Cơ chế:** Fabio Bài 3 mục 3 và CORVEN D9 nói cùng một điều: mốc đã bị phá và được chấp nhận bên kia thì đổi vai, lần retest là chỗ vào **theo** hướng phá. SPEC-V2 mục 0 đã chủ động không lấy lệnh này ở vòng 0 ("không thêm Break rồi retest"); đề xuất này lật lại quyết định đó, với lý do là chính các SL ở trên.

### Lệnh dự kiến bị ảnh hưởng (đếm ứng viên, chưa biết lời lỗ)

| Nửa | Ứng viên mới | Ước lượng lệnh mới |
|---|---|---|
| Đầu (< 2026-10-13) | 09-29 07:42 sell D4 VAL · 10-01 buy D1 VAH: 05:21, 05:23, 05:24, 07:40, 08:10 | 3–4 |
| Sau | 10-16 07:37 sell D2 VAL · 10-20 13:01 sell D1 VAL · 10-21 13:25, 13:26 sell D5 VAL · 10-23 09:28 sell D1 VAL (bị lệnh buy 09:21 che) · 11-05 05:37 sell D4 VAL · 11-05 08:00 sell D3 VAL | 5 |

Sau đề xuất 1: khoảng **28 lệnh** (nửa đầu 12–13, nửa sau 16).

Rủi ro thấy trước:
- **Lệnh mới có thể che lệnh thắng cũ** (một lệnh mở): lệnh 10-01 05:21 nếu còn mở lúc 06:09 thì mất lệnh TP 10-01 06:10; lệnh 10-20 13:01 nếu còn mở lúc 13:56 thì mất lệnh TP 10-20 13:57.
- 10-01 có 5 ứng viên quanh một mốc trong 3 giờ: giá nằm lì quanh VAH, đúng kiểu "giá đang nằm trong vùng thì vùng chưa có giá trị" (CORVEN B2). Khoá mốc sau SL chỉ chặn được một phần.
- Ước lượng hai nửa: **không có**. Fable không đo lời lỗ của ứng viên mới. Mốc hoà: TP +1,96R, SL −1,04R ⇒ mỗi nửa cần khoảng ≥ 35 % lệnh mới thắng, sau khi trừ lệnh cũ bị che. Nửa đầu có 3–4 lệnh nên 1 TP / 3 SL là đủ làm nửa đó giảm.

### Điều kiện nhận (mục 13.5, dòng "nới")

Tổng R TRAIN > +19,7R **và** nửa đầu ≥ +10,1R **và** nửa sau ≥ +9,6R; còn ≥ 20 lệnh. Trượt một điều kiện thì bỏ hẳn, không chỉnh (vd không thêm "chỉ sell", "chỉ D1").

## 4. Đề xuất 2 — lệnh đánh ngược phải có kiệt sức (lọc)

### Luật

```python
# round_rules.py
def nguoc_can_kiet_suc(c, day, cand, zone):
    """Vòng 3: lệnh đánh ngược (danh_nguoc = 1) phải có kiệt sức cùng phía trong W. Xét theo từng mốc."""
    return not zone['danh_nguoc'] or 'kiet_suc' in zone['sec'].split('+')

# rounds_cfg.py — đặt SAU đề xuất 1, thành một bước xét riêng (vd ROUND_RULES[3.5] hoặc 4)
```

Không có con số. Test: đánh ngược `hap_thu` loại; `stacked_moi+hap_thu` loại; `kiet_suc`, `kiet_suc+stop_hunt+hap_thu` giữ; lệnh thuận `hap_thu` giữ; mốc D1 đánh ngược không kiệt sức + mốc D2 thuận có hấp thụ → lệnh thuộc D2.

### Vì sao

- **Nguồn nói thẳng:** CORVEN [0:36:21] "đảo chiều thì [cần] kiệt sức buy, với lại quan trọng phải phá được cấu trúc — đừng nhìn mỗi cái đấy". Phá cấu trúc đã có từ vòng 1; vế kiệt sức chưa được mã hoá cho lệnh đánh ngược. Thêm [1:00:09] (ngoại lệ vào sớm ở cạnh range cũng là "trap đáy + kiệt sức đáy") và C32 [0:55:06] "kiệt sức, xuống đây không có người bán nữa, đẩy ngược lên". Fabio không tách kiệt sức với hấp thụ (Bài 6: "bị kẹt hoặc bị hấp thụ"), nên đây là luật của CORVEN, không phải của Fabio.
- **Trên chart (4 SL):** [10-08](../vong2/sl/2026-10-08_0509_buy.png), [10-23 09:21](../vong2/sl/2026-10-23_0921_buy.png), [10-23 12:37](../vong2/sl/2026-10-23_1237_buy.png), [11-03](../vong2/sl/2026-11-03_1048_buy.png): trong 3 nến tín hiệu không có tam giác kiệt sức đáy; chỉ có một chấm Bid lớn bị đóng vượt. Ba lệnh đánh ngược thắng ([09-17](../vong2/tp/2026-09-17_0345_sell.png), [09-29 05:41](../vong2/tp/2026-09-29_0541_buy.png), [10-21](../vong2/tp/2026-10-21_0301_buy.png)) đều có tam giác kiệt sức ngay tại cực trị của nhịp.
- **Tham khảo trên lệnh vòng 0** (cùng dữ liệu, gồm cả 4 lệnh trên): đánh ngược không kiệt sức 12 lệnh, **1 TP / 11 SL**, nửa đầu −3,4R, nửa sau −6,2R; đánh ngược có kiệt sức 7 lệnh, 3 TP / 4 SL, +1,5R.

### Lệnh dự kiến bị ảnh hưởng

| Nửa | Lệnh bị loại | R nhóm bị loại |
|---|---|---|
| Đầu | 10-08 05:09 SL | −1,05 (1 lệnh, **không tính** theo 13.5) |
| Sau | 10-23 09:21 SL · 10-23 12:37 SL · 11-03 10:48 SL | −1,03R/lệnh |

0 TP < 4 SL. Sau cả hai đề xuất: khoảng **24 lệnh** (nửa đầu 11–12, nửa sau 13). Lưu ý: bỏ lệnh buy 10-23 09:21 thì ứng viên sell đổi vai 10-23 09:28 hết bị che và thành lệnh; Fable đã thấy trên ảnh đoạn giá sau đó (rơi 60 điểm rồi bật mạnh), kết cục chưa tính.

### Điều kiện nhận (mục 13.5, dòng "lọc"), xét trên cấu hình **sau** đề xuất 1

Nhóm bị loại R/lệnh < 0 ở nửa sau (nửa đầu < 2 lệnh, không tính); TP bị loại < SL bị loại; còn ≥ 20 lệnh. **Nếu sau đề xuất 1 còn < 24 lệnh thì đừng mô phỏng**, ghi "không đủ chỗ" và giữ lại biến thể.

Giới hạn, nói thẳng: con số 0 TP / 4 SL là thứ Opus đã chỉ ra trước khi Fable viết giả thuyết. Lý do đề xuất là câu [0:36:21] của CORVEN; số chỉ không phản bác nó. Bốn lệnh là quá ít để gọi là kiểm chứng.

## 5. Những gì Fable đã đếm (để ghi nhật ký mục 11, dạng "chỉ đếm")

1. `scan()` với ba cấu hình nới: mốc đổi vai (42 ứng viên), POC ngày Cân bằng (33), luật đích 1,7R (30). Chỉ danh sách ứng viên, không kết cục.
2. Giả thuyết 1 trên 29 ứng viên vòng 2 (ứng viên nào bị loại, có mở lệnh mới không) và trên lệnh vòng 0, vòng 1 **có kết cục**.
3. Giả thuyết 2: khoảng cách tới POC đích của 8 lệnh đánh ngược, so với MFE.
4. Giả thuyết 3: đường đi sau +1R của 8 lệnh đánh ngược (High/Low từng nến). Rất gần mô phỏng; kết quả là bỏ.
5. Giả thuyết 7, 8, 9: đếm trên trades.csv.
6. Vô tình thấy trên ảnh SL 10-23 09:21 đoạn giá sau ứng viên sell 09:28.

Script: `scratchpad/fable_v3/cnt3.py`, `cnt4.py`.

## 6. Việc Opus làm

1. Cài `Cfg.doi_vai` + sửa `zone_cands` + `ROUND_CFG`, viết test, chạy TRAIN. **Biến thể 5.** Nhận / bỏ theo mục 3.
2. Nếu nhận và còn ≥ 24 lệnh: cài `nguoc_can_kiet_suc`, chạy TRAIN. **Biến thể 6.** Nhận / bỏ theo mục 4.
3. Nếu biến thể 5 không nhận: hoàn lại cấu hình vòng 2, **dừng** giai đoạn 2 (không còn đề xuất nào đạt mục 13), chuyển sang mục 13.7.
4. Sửa số "−1,3R" trong [VONG-3-MO-SL.md](VONG-3-MO-SL.md) thành +0,5R.

## 7. Bài học cho người học

- **Đánh ngược hướng chính thì đòi bằng chứng nặng hơn.** Cùng là buy ở VAL trong ngày giảm: ba lệnh thắng đều có **kiệt sức** ở đáy (đáy nến gần như không còn ai bán), xem [09-29 05:41](../vong2/tp/2026-09-29_0541_buy.png) và [10-21 03:01](../vong2/tp/2026-10-21_0301_buy.png). Bốn lệnh thua chỉ có **hấp thụ** (một cụm sell lớn bị giá đóng vượt), xem [10-08 05:09](../vong2/sl/2026-10-08_0509_buy.png). CORVEN: "đảo chiều thì cần kiệt sức, với lại quan trọng phải phá được cấu trúc".
- **Mốc đã bị đóng nến xuyên qua thì đổi vai.** VAL bị bán thủng trong ngày giảm không còn là hỗ trợ; giá hồi lên đó là chỗ phe sell vào thêm. Ở [10-23 12:37](../vong2/sl/2026-10-23_1237_buy.png) giá đi **từ dưới lên** VAL, lệnh buy dính SL ngay nến vào. Trước khi buy ở VAL, hỏi: 30 phút qua giá đã đóng dưới vùng này chưa?
- **Vừa thủng xong mà bật lại chưa phải là giữ được.** [10-23 09:21](../vong2/sl/2026-10-23_0921_buy.png): 7 phút trước có một nến bán rất mạnh đóng dưới VAL. Nhịp bật lên sau đó chỉ là hồi; giá bị đẩy xuống thêm hai lần nữa rồi mới tăng thật.
- **Đừng mở lệnh mới vài phút trước 09:30 New York.** Cũng lệnh 10-23 09:21: ý tưởng buy cuối cùng đúng (giá lên 29175), nhưng nhịp giật lúc mở cửa quét stop trước. Mới thấy một lần nên chưa thành luật máy; trade tay thì chờ qua giờ mở cửa.
- **Giá đã giằng co qua lại một mốc nhiều lần thì mốc đó hết sắc.** [11-03 10:48](../vong2/sl/2026-11-03_1048_buy.png): giá cắt VAL 5 lần trong một giờ, lệnh vào cao hơn vùng 15 điểm, đi được 1,94R (thiếu chưa tới 3 điểm là chạm TP) rồi quay về SL. Vào xa vùng thì stop dài, TP 2R nằm quá xa.
- **Đích "về POC" không tự động tốt hơn 2R.** Ở 8 lệnh đánh ngược này POC cách giá vào từ 2,7R tới 15R; không lệnh thắng nào đi tới POC. Chốt 2R như CORVEN là thực tế hơn.
