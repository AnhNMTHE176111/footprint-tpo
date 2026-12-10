# Nguồn: playlist "Fabio Valentini Bootcamp" (kênh Pavlovic, 12/2025)

Playlist: https://youtube.com/playlist?list=PLIFh3YBSbU-jqWoBpBEnrUDcNob6RnJ7J
Người làm video là học viên kể lại bootcamp của Fabio Valentini. Thị trường: NQ, nến 1 phút và 5 phút.

| Bài | Video | Dài | Chủ đề chính |
|---|---|---|---|
| Day 1 | [2Ok-3N_4kIQ](https://www.youtube.com/watch?v=2Ok-3N_4kIQ) | 9:28 | Cái gì đẩy giá, AMT, POC nam châm → đẩy lùi, HVN/LVN, profile trước giờ mở cửa, tuyến phòng thủ cuối |
| Day 2 | [gz6jAD1nBKM](https://www.youtube.com/watch?v=gz6jAD1nBKM) | 9:41 | Dự đoán vs phản ứng, reload level, vẽ profile theo vùng, battle of orders |
| Day 3 | [Im-DXc7nIGU](https://www.youtube.com/watch?v=Im-DXc7nIGU) | 11:55 | Bias theo VA ngày, composition, VWAP, level vùng cân bằng vs swing, band squeeze, retreat/passover, stair, gap |
| Day 4 | [Qx680vjf9P4](https://www.youtube.com/watch?v=Qx680vjf9P4) | 7:59 | Stacked profiles, gợi ý từ POC, mở cửa → trend day, LVN trên composition, lọc delta level, profit release, locked value |
| Day 5 | [_xsw7lqqvB0](https://www.youtube.com/watch?v=_xsw7lqqvB0) | 5:25 | Canh thời điểm (sniper level), momentum, reload, ngưỡng lọc big trade, delta xác nhận auction |
| Day 6 | [9xkYHixQbm0](https://www.youtube.com/watch?v=9xkYHixQbm0) | 9:42 | Bị kẹt = vùng từ chối, algo "best effort", cùng setup khác tỉ lệ thắng, momentum bản sửa, phá vùng cân bằng, reload vs rejection |
| Day 7 | [DRIivo9cehc](https://www.youtube.com/watch?v=DRIivo9cehc) | 8:23 | Bias không đối xứng, phản ứng mạnh/yếu, công cụ big volume, 4 điểm kỷ luật |
| Day 8 | [nsCrsRsW1XI](https://www.youtube.com/watch?v=nsCrsRsW1XI) | 6:36 | Volume vs giá + volume, trigger point, quy trình 2026 của học viên |

## Trong repo
- [GIAO-AN.md](GIAO-AN.md): giáo án 7 bài.
- `images/dayNN_mmss_ten.jpg`: khung hình đã chọn. `NN` = số video, `mmss` = phút:giây trong video đó.

## Chỉ có trên laptop (không commit: nội dung của người khác, repo public)
Thư mục `D:\Learning\yt-daytrading-1200\`:
- `0N_<id>.mp4`: video 1080p (AV1) + `.info.json`, `.description`, phụ đề `.vtt`.
- `h264/`: bản H.264 không tiếng, chỉ dùng để cắt ảnh nhanh.
- `frames/dayNN/s_XXXX.jpg`: ảnh cắt 5 giây một khung. Khung `s_XXXX` ứng với giây `(XXXX − 1) × 5`.
- `transcripts/dayNN.txt`: lời thoại tiếng Anh (phụ đề YouTube), gộp đoạn 30 giây, có mốc `[mm:ss]`.

## Cách trích lại
```bash
yt-dlp -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]" --write-auto-subs --sub-langs "en.*" <playlist>
yt-dlp -f "bv*[vcodec^=avc1][height<=1080]" -o "h264/%(playlist_index)02d_%(id)s.%(ext)s" <playlist>
ffmpeg -i h264/<file>.mp4 -vf "fps=1/5,scale=1280:-2" -q:v 4 frames/dayNN/s_%04d.jpg
```
- Phụ đề YouTube tiếng Anh đã có dấu câu và đủ chuẩn, nên không cần chạy faster-whisper.
- Không cắt ảnh từ bản AV1 bằng `-skip_frame nokey`: rất chậm và mất đoạn cuối video (đã thử 2026-12-10).
