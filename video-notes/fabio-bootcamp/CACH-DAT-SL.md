# Cách Fabio và Pavlovic đặt SL

**Một câu:** SL không đặt sát nến vào lệnh. SL đặt **ngay sau cụm lệnh lớn mà mình đang cược sẽ giữ giá**.
Giá vượt qua cụm đó nghĩa là phe đó đã thắng, ý tưởng sai, ra.

Câu hỏi khi đặt SL: *"Giá về tới đâu thì ý tưởng của mình sai?"*

## 6 mẫu đặt SL (sơ đồ, giá giả định)

| # | Tình huống | SL đặt ở đâu | Ảnh |
|---|---|---|---|
| 1 | Long ở đáy, phe bán bị hấp thụ | Dưới bong bóng bán lớn nhất, không phải dưới nến vào lệnh | [sl01](images/sl/sl01_sat-nen-vs-sau-cum-lenh.png) |
| 2 | Short ở vùng bán, phe mua bị chặn | Trên vùng, **thấp hơn đỉnh 1–2 tick** (vượt đỉnh hay bị trượt giá) | [sl02](images/sl/sl02_short-dinh-sl-duoi-dinh-1-2-tick.png) |
| 3 | Vào sớm hay chờ xác nhận | Cùng một chỗ; vào muộn thì SL dài hơn, phải giảm số hợp đồng | [sl03](images/sl/sl03_vao-som-vs-cho-xac-nhan.png) |
| 4 | Phá vùng thất bại (failed auction) | Ngoài râu của nến phá vỡ | [sl04](images/sl/sl04_failed-auction-sl-ngoai-rau.png) |
| 5 | Theo đà sau phá vỡ (bậc thang / reload) | Dưới bong bóng big trade mua của nhịp phá | [sl05](images/sl/sl05_breakout-sl-duoi-big-trade-mua.png) |
| 6 | Fabio vào từng phần | Một SL cho cả vị thế, tổng rủi ro ~2.000 $, rồi dời về hoà vốn và kéo theo | [sl06](images/sl/sl06_fabio-vao-tung-phan-doi-sl.png) |

![sl01](images/sl/sl01_sat-nen-vs-sau-cum-lenh.png)
![sl02](images/sl/sl02_short-dinh-sl-duoi-dinh-1-2-tick.png)
![sl03](images/sl/sl03_vao-som-vs-cho-xac-nhan.png)
![sl04](images/sl/sl04_failed-auction-sl-ngoai-rau.png)
![sl05](images/sl/sl05_breakout-sl-duoi-big-trade-mua.png)
![sl06](images/sl/sl06_fabio-vao-tung-phan-doi-sl.png)

## 3 lệnh thật chụp từ video

| Ảnh | Ai | Lệnh | SL | Khoảng cách |
|---|---|---|---|---|
| [A](images/sl/sl_thuc_A_fabio-short-20R.png) | Fabio | short 10 NQ, giá TB 25.652,75 | 25.668,5: trên vùng vào lại và cụm mua bị chặn, dưới đỉnh nhọn ~1 điểm | 15,75 điểm (3.150 $) |
| [B](images/sl/sl_thuc_B_fabio-long-chartfanatics.png) | Fabio | long 1 NQ @21.975 | 21.949: ngay dưới bong bóng bán lớn nhất ở đáy | 26 điểm (520 $) |
| [C](images/sl/sl_thuc_C_pavlovic-short-ivb.png) | Pavlovic | short 1 MNQ @25.128,25 ở đáy IVB đang hình thành (~10 phút sau giờ mở cửa New York) | 25.156,25: trên bong bóng mua 61 | 28 điểm (56 $) |

![A](images/sl/sl_thuc_A_fabio-short-20R.png)
![B](images/sl/sl_thuc_B_fabio-long-chartfanatics.png)
![C](images/sl/sl_thuc_C_pavlovic-short-ivb.png)

## Con số đo được (51 lệnh, 16 video)

- **Fabio (NQ, 20 lệnh):** SL ban đầu 7,4–32,75 điểm, trung vị ~15 điểm, nửa giữa 10,6–19,8.
  Rủi ro cả vị thế 800–3.150 $.
- **Pavlovic (chủ yếu MNQ, 31 lệnh):** 7,3–50,25 điểm, trung vị ~22,5 điểm, nửa giữa 16,7–30,4.
  Rủi ro 22–200 $ mỗi lệnh.

Đây là mẫu nhỏ, lấy từ video họ chọn đăng, không phải thống kê tài khoản.

## Săn bằng chứng trên Optimus Flow

- **Mức 1 — nhìn:** tìm 5 lệnh vào sau absorption trên MGC/GC M1. Mỗi lệnh đánh dấu hai mức:
  (a) SL sát nến vào lệnh, (b) SL sau bong bóng lớn bị hấp thụ. Ghi khoảng cách hai mức bằng tick.
- **Mức 2 — đếm:** trên 20 ca, đếm bao nhiêu ca giá chạm (a) nhưng không chạm (b) rồi đi đúng hướng.
- **Mức 3 — phản biện:** tìm 1 ca chạm (b) rồi mới đi đúng hướng. Bong bóng đó có thật là bị hấp thụ không,
  hay mình đọc nhầm?

Sơ đồ vẽ bằng [images/sl/draw_sl.py](images/sl/draw_sl.py).
