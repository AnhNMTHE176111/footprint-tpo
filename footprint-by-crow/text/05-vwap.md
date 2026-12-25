# Chương 5 — VWAP và dải độ lệch chuẩn

[← Mục lục tra cứu](../README.md)

---

**Trang 21** · ảnh gốc: [p021.png](../images/p021.png)

**VWAP** (volume weighted average price) là giá trung bình của mọi lệnh khớp từ đầu phiên, có tính trọng số theo khối lượng. Nói đơn giản: **giá vốn trung bình của cả thị trường trong phiên**. Trên giá VWAP, người mua trong phiên đang lãi trung bình; dưới VWAP, người bán đang lãi. Các quỹ lớn dùng VWAP để chấm điểm việc khớp lệnh của mình, nên nó là một mốc thật, không chỉ là đường kỹ thuật.

Dải **±1σ, ±2σ** là VWAP cộng trừ 1 và 2 lần độ lệch chuẩn của giá quanh VWAP (cũng có trọng số khối lượng). Dải nở ra khi thị trường biến động mạnh và co lại khi thị trường yên. Trên tool (Hình 2.1): VWAP là đường vàng liền, ±1σ là nét gạch, ±2σ là nét chấm. Khung dưới H4 dùng VWAP phiên, khung H4/H8 dùng VWAP tuần, khung D dùng VWAP tháng.

## 5.1 Hai kiểu ngày, hai cách dùng

| | Ngày cân bằng | Ngày xu hướng |
|---|---|---|
| Hình dạng VWAP | Đi ngang, giá cắt qua lại nhiều lần | Dốc rõ, giá ở một phía gần như cả ngày |
| Dải ±σ | Giá chạm ±2σ rồi quay về: đó là vùng "quá xa" | Giá bám dọc +1σ đến +2σ (hoặc −1σ đến −2σ) |
| Cách dùng | Tìm hấp thụ / kiệt sức ở ±2σ để đánh về VWAP | Chờ giá hồi về VWAP hoặc ±1σ có lực đỡ để đi theo xu hướng |
| Sai lầm | Đuổi theo cú phá ±2σ không có khối lượng | Bán ở +2σ chỉ vì "giá đã quá xa" |

Ví dụ trong Hình 2.1 (NQ 16/12): buổi sáng giá chạy từ dưới VWAP lên trên và bám dải +1σ đến +2σ suốt nhiều giờ, VWAP dốc lên. Đó là ngày xu hướng tăng; bán ở +2σ trong ngày như vậy là đi ngược dòng.

### Hiểu đúng và hiểu sai: VWAP

**Đúng:** VWAP là giá vốn trung bình của phiên. Giá trên VWAP nghĩa là người mua trong phiên đang lãi trung bình, và ngược lại.

**Sai:** VWAP là hỗ trợ (kháng cự) cứng. Ngày cân bằng giá cắt qua lại nhiều lần. VWAP là chỗ để xem phản ứng trên footprint, không phải chỗ đặt lệnh chờ mù.

**Đúng:** độ dốc VWAP và vị trí giá so với dải cho biết kiểu ngày. Trong ngày xu hướng, nhịp hồi về VWAP hoặc ±1σ có lực đỡ là chỗ vào lệnh theo xu hướng.

**Sai:** chạm +2σ là quá mua, phải bán. Trong ngày xu hướng giá bám dải +1σ đến +2σ hàng giờ liền (Hình 2.1).

**Sai:** VWAP đầu phiên đáng tin như cuối phiên. Trong một, hai giờ đầu, VWAP và dải còn nhảy theo từng nến vì khối lượng tích luỹ còn ít; về sau mới ổn định.

#### PHẢN BIỆN

Giá trong ngày không tuân theo phân phối chuẩn, nên đừng hiểu "±2σ chứa 95% thời gian" là xác suất đảo chiều 95%.

VWAP neo theo tuần, tháng được dùng rộng rãi, nhưng chưa có nghiên cứu công khai nào chứng minh hiệu quả của nó khi đánh hồi về trung bình. Dùng nó như một mốc tham chiếu, không như một hệ thống.

Với BTC chạy 24/7, VWAP "phiên" là quy ước của tool (ngày UTC, 07:00 giờ VN). Một nền tảng khác chọn mốc khác sẽ cho VWAP khác.
