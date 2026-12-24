# Position Planner — công cụ vẽ lệnh cho Optimus Flow

1. Mở lại Optimus Flow → Add indicator **"Position Planner"** vào chart (mọi mã, mọi khung). Không có ô Settings.
2. Góc trên-phải có 7 nút nhỏ + 1 ô: **▲ Long · ▼ Short · ↗ Arrow · Range · Zone · ↕ Đo · Xoá hết · ☐ Cả khoá** (Xoá hết xoá lệnh lẫn hình vẽ **chưa khoá**; tick ô "Cả khoá" thì xoá luôn cái đã khoá — ô tự tắt sau mỗi lần Xoá hết).
3. Bấm Long/Short rồi bấm 2 lần trên chart: **giá vào → SL**, TP tự đặt 2R (muốn khác thì kéo point TP). Chuột phải để huỷ khi đang đặt.
4. Nhãn `TP 35,25 điểm`, `SL 15 điểm`, `R:R 1 : 2,35` (1 điểm = 1,0 giá; NQ 1 điểm = 4 tick) chỉ hiện khi lệnh **đang chọn** hoặc rê chuột lên hộp.
   Bấm vào hộp để chọn; bấm giữ thân hộp rồi kéo để dời cả lệnh; bấm ra ngoài thì nhãn, điểm kéo, ✕ ẩn đi.
5. **Nét đứt + vùng tô đậm** = giá chạy theo lệnh (tô đậm từ giá vào tới giá cuối, phía TP nếu đang lãi/chạm TP, phía SL nếu đang lỗ/chạm SL): như TradingView, bắt đầu từ nến đầu tiên chạm giá vào (hoặc giá nhảy cóc qua giá vào), tới nến chạm SL/TP; chưa chạm thì tới giá đóng nến cuối trong hộp. Giá chưa chạm giá vào thì chưa vẽ. Cùng nến chạm cả SL và TP tính SL.
6a. **↗ Arrow**: bấm chuột trái từng điểm để nối các điểm, mũi tên ở điểm cuối; **chuột phải** (hoặc Esc) để kết thúc (cần ≥ 2 điểm). Rê chuột hoặc bấm vào đường để hiện các khớp, kéo khớp để chỉnh, kéo đường để dời cả hình. Đang vẽ mà Ctrl+Z thì bỏ khớp vừa bấm.
6a2. **Range**: bấm 2 góc chéo → hộp nét đứt, không nền. Bấm sát viền để chọn (bên trong hộp vẫn kéo chart bình thường), kéo 4 góc để chỉnh, kéo viền để dời. Hình đang chọn có ✕, Delete cũng xoá được.
6a3. **Zone**: bấm 2 góc chéo → hộp có nền tím, tự kéo dài sang phải tới hết chart (extend right). 8 điểm kéo: 4 góc + 4 giữa cạnh (giữa cạnh chỉ đổi cạnh đó). Bấm trong phần hộp đã vẽ để chọn/dời; phần kéo dài chỉ bắt ở cạnh trên/dưới để vẫn kéo chart được.
6a3b. **Zone để canh vào lệnh:**
   - **Ghi chú:** bấm đúp vào bất kỳ chỗ nào trong zone, kể cả phần kéo dài sang phải (hoặc chọn zone rồi Enter) → hộp nhập chữ (gõ tiếng Việt được), Enter = lưu, Esc = huỷ. Ctrl+Z hoàn tác.
   - **Nhãn trên chart:** `Canh mua · HVN tuần + VWAP` (giá đang trên zone = canh mua, dưới zone = canh bán) nằm ở mép trái phần zone đang thấy, cuộn chart thì chữ đi theo, zone ra khỏi màn hình thì chữ mất.
   - **Telegram khi giá chạm zone:** `🔔 NQZ26: giá chạm zone 21450–21480 từ trên xuống → canh mua` + dòng `📝 ghi chú`. Chỉ khi giá live; mỗi lần chạm 1 tin, báo lại khi giá đã ra khỏi zone và qua 15 phút; lúc vừa vẽ mà giá đang nằm trong zone thì chờ giá ra rồi quay lại. Nhiều chart cùng mã chỉ 1 tin.
     Token + chat id lấy tự động từ ô "Token bot" / "Chat ID" đã điền ở indicator khác (file workspace Optimus); muốn dùng bot khác thì tạo `%LOCALAPPDATA%\PositionPlanner\telegram.txt` (dòng 1 token, dòng 2 chat id). Log: `telegram_log.txt` cùng thư mục.
   - **Gọi điện khi giá chạm zone (CallMeBot):** tạo `%LOCALAPPDATA%\PositionPlanner\call.txt`, dòng 1 = `@username` Telegram ⇒ vừa nhắn tin vừa gọi, giọng máy đọc "NQ chạm zone 28180 đến 28200, canh mua" + ghi chú. Xoá file = tắt gọi. Cần cấp quyền ở `https://api2.callmebot.com/txt/auth.php` và cho phép cuộc gọi trong Quyền riêng tư của Telegram. Hai cuộc cách nhau ít nhất 70 giây; các lần chạm trong lúc chờ được gộp. Nội dung báo đi qua máy chủ CallMeBot. SessionZones dùng chung file này và chung giờ gọi (`call_last.txt`); code ở `shared/ZoneCall.cs`.
6a4. **↕ Đo** (thước đo khoảng giá): bấm điểm đầu rồi điểm cuối → hộp nền xanh (đi lên) / đỏ (đi xuống), mũi tên dọc + ngang, nhãn ngay cạnh: `+35,25 điểm · 1 giờ 30 phút`. Giá bám tick. Thước đo được giữ lại như hình vẽ khác: bấm trong hộp để chọn/dời, kéo 4 góc, ✕ / Delete để xoá, Ctrl+Z hoàn tác.
6b. Phím tắt như TradingView (khi chuột ở trên chart): **Esc** huỷ lệnh đang đặt / huỷ đang kéo / bỏ chọn · **Delete** xoá lệnh đang chọn · **L** khoá / mở khoá cái đang chọn · **Ctrl+Z** hoàn tác (đặt, kéo, dời, ✕, Xoá hết, Delete; tối đa 100 bước). Phím chỉ bị giữ lại khi công cụ có việc để làm, còn lại vẫn tới Optimus. Đang kéo mà bấm chuột phải = huỷ, lệnh về chỗ cũ. Mở 2 chart cùng mã thì lệnh vẽ bên này hiện bên kia sau cú bấm kế tiếp.
6. 4 điểm kéo (khi đang chọn):
   - giữa-trái (giá vào): co giãn giá vào + mép trái; TP, SL, mép phải đứng yên, chỉ bị đẩy theo khi kéo vượt qua;
   - trên-trái, dưới-trái (TP / SL): chỉ kéo cao thấp;
   - giữa-phải: chỉ kéo ngang.
7a. **Khoá chống kéo nhầm:** chọn lệnh / hình vẽ → bấm **ổ khoá** ngay dưới ✕ hoặc nhấn phím **L** (nền vàng cam = đã khoá). Đã khoá: không kéo, không có điểm kéo, không có ✕, Delete không xoá, Xoá hết bỏ qua; bấm vào chỉ chọn (chart vẫn kéo/cuộn bình thường); zone đã khoá vẫn ghi chú + báo Telegram. Bấm ổ khoá / nhấn L lần nữa để mở. Ctrl+Z hoàn tác được. Lưu trong file theo mã (dòng `L;id`).
7. ✕ cạnh góc trên-phải hộp để xoá. Lệnh tự lưu theo mã ở `%LOCALAPPDATA%\PositionPlanner\<mã>.txt`.
8. **Giờ né trade (chỉ chart NQ / MNQ, tự bật):** nền xám phủ hết chiều cao chart ở
   - 15 phút trước tới 15 phút sau giờ mở cửa phiên Mỹ 9:30 New York (21:15–21:45 giờ VN mùa đông, 20:15–20:45 mùa hè, tự đổi), thứ Hai–thứ Sáu;
   - ±15 phút quanh tin USD mức cao (đỏ) của lịch Forex Factory. Hai dải chạm nhau thì gộp một. Có cả phần sắp tới bên phải nến cuối.
   Nhãn nhỏ ở đáy dải ("Mở cửa Mỹ", "Tin CPI m/m") chỉ hiện khi dải đủ rộng (khung M1/M5). Lịch tải nền mỗi giờ, tích luỹ ở
   `%LOCALAPPDATA%\PositionPlanner\news_history.txt` (giữ 120 ngày) — Forex Factory chỉ cho lịch tuần hiện tại, nên tuần cũ chỉ có tin từ lúc bắt đầu tích luỹ.

Code: `PlannerCore.cs` (lõi, test `dotnet run --project position-planner/tests`), `PositionPlanner.cs` (lớp dán Quantower), `bash position-planner/build.sh` (test → build → deploy; build bật WinForms qua `QW_EXTRA_PROPS` của `~/quantower-libs/qw-build.sh` để mở hộp nhập ghi chú).
