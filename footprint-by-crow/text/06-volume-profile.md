# Chương 6 — Volume Profile

[← Mục lục tra cứu](../README.md)

---

**Trang 22** · ảnh gốc: [p022.png](../images/p022.png)

**Volume Profile** (VP) cộng tất cả khối lượng đã khớp theo từng mức giá trong một khoảng, rồi vẽ thành các thanh ngang. Nó trả lời câu hỏi "ở đâu": thị trường đã giao dịch nhiều ở mức nào, và bỏ qua mức nào.

**POC** (point of control): mức giá có khối lượng lớn nhất, "giá công bằng nhất" của khoảng đó.

**Vùng giá trị** (value area): vùng quanh POC chứa khoảng 70% khối lượng; VAH, VAL là biên trên, biên dưới.

**HVN** (high volume node): vùng khối lượng dày. Giá đi vào HVN thường chậm lại, xoay quanh đó.

**LVN** (low volume node): vùng khối lượng mỏng, thị trường từng đi qua rất nhanh. Cộng đồng chia hai ý: một bên coi LVN là nơi giá dễ tăng tốc khi đi qua, bên kia coi là nơi giá dễ bật lại ở lần chạm đầu. Cả hai cùng đồng ý: LVN là ranh giới giữa hai vùng chấp nhận.

## 6.1 Volume profile trên tool

**Ở chế độ Footprint**: profile bên phải chart là profile **của các nến đang nhìn thấy**. Kéo hoặc phóng chart thì profile và POC đổi theo. Mỗi thanh chia hai phần: xanh là khối lượng mua chủ động, đỏ là bán chủ động; thanh POC tô vàng.

**Ở chế độ TPO**: mỗi profile TPO có một volume profile riêng bên phải. Độ dài thanh là khối lượng; **màu là bên thắng ở mức giá đó**: xanh khi mua chủ động nhiều hơn, đỏ khi bán chủ động nhiều hơn, càng lệch càng đậm, gần cân bằng thì xám. Ô viền vàng là POC theo khối lượng (vPOC). Đây là chỗ nhìn hấp thụ rất nhanh (mục 7.8).

### Hiểu đúng và hiểu sai: volume profile

**Đúng:** POC và vùng khối lượng dày (HVN) là nơi thị trường chấp nhận giá; giá đi vào đó thường chậm lại.

**Sai:** POC của volume profile vùng nhìn thấy là một mốc cố định. Trên tool nó đổi mỗi khi bạn kéo hay phóng chart. Mốc để giao dịch nên lấy từ profile có khoảng cố định: ngày, tuần (chế độ TPO).

**Đúng:** LVN là ranh giới giữa hai vùng chấp nhận. Khi giá xuyên qua LVN và được chấp nhận ở phía bên kia, nó thường đi nhanh tới vùng dày kế tiếp.

**Sai:** HVN là tường chắn, giá chạm là bật. HVN là chỗ giá "dính" và xoay quanh; chờ phản ứng ở rìa vùng dày chứ đừng đặt lệnh chờ ngay giữa.

## 6.2 TPO hay Volume Profile?

| | TPO (Market Profile) | Volume Profile |
|---|---|---|
| Đo cái gì | Thời gian giá ở lại mỗi mức | Khối lượng khớp ở mỗi mức |
| Giữ trình tự thời gian | Có (chữ cái cho biết khi nào), nên đọc được IB, kiểu mở cửa, chữ đơn, đuôi | Không |
| Phụ thuộc chất lượng volume | Không | Có (BTC: volume chỉ của một sàn) |
| POC | tPOC: mức giá được "ghé" nhiều nhất | vPOC: mức giá có nhiều tiền nhất |

Hai POC có thể nằm ở hai nơi rất khác nhau (xem ví dụ NQ 18/12 ở mục 7.5). Khi giá phá một vùng mà vPOC chạy theo hướng phá còn tPOC nằm lại phía sau, nhiều trader đọc đó là cú phá có tiền thật đứng sau. Cách chia việc hay gặp: **volume profile để lấy mức giá, TPO để đọc bối cảnh và cấu trúc**.
