// ============================================================================
//  Cumulative Delta Candles — nến delta CỘNG DỒN cho QUANTOWER / Optimus Flow
// ============================================================================
//  Mỗi nến của chart gốc → một nến trên trục DELTA CỘNG DỒN (ask − bid):
//     Open  = Close nến trước (đóng cửa nến này = mở cửa nến kế tiếp)
//     Close = Open + delta của nến
//     High/Low = đỉnh/đáy delta CHẠY trong nến (cộng vào Open)
//  Mặc định ĐẶT LẠI VỀ 0 mỗi khi sang ngày giao dịch mới (mốc 05:00 giờ VN, khớp
//  SessionZones; mùa đông CME mở lại 06:00 nên nến đầu phiên vẫn là nến đầu tiên sau
//  mốc). Tắt ô "Về 0 khi sang ngày giao dịch mới" thì nối tiếp qua các ngày. Màu: Close ≥ Open → xanh (buy thắng); ngược lại → đen (sell thắng).
//  Cần Volume Analysis. Râu nến lịch sử dựng từ tick — xem DeltaCore.cs.
// ============================================================================
namespace CumDeltaCandlesNs
{
    using System;
    using TradingPlatform.BusinessLayer;
    using AskBidDeltaIndicators;

    public class CumDeltaCandles : DeltaIndicatorBase
    {
        // Tên ô CỐ Ý khác bản trước 2026-12-29 ("Đặt lại delta cộng dồn mỗi ngày…"): Quantower lưu giá trị
        // theo tên hiển thị, nên giá trị "tắt" đã lưu trong workspace/template bị bỏ và mặc định "bật" có hiệu lực.
        [InputParameter("Về 0 khi sang ngày giao dịch mới (tắt = nối tiếp qua các ngày)", 20)]
        public bool ResetDaily { get; set; } = true;

        [InputParameter("Mốc đặt lại (phút trong ngày, giờ local: 300 = 05:00)", 21, 0, 1439, 5, 0)]
        public int ResetMinutes { get; set; } = 300;

        protected override bool PerBar => false;
        protected override bool ResetDailyDefault => ResetDaily;
        protected override int ResetMinutesValue => ResetMinutes;

        public CumDeltaCandles() : base()
        {
            Name = "Cumulative Delta Candles";
            Description = "Nến delta cộng dồn: Open = Close nến trước, Close = Open + delta nến, râu = đỉnh/đáy delta chạy. Xanh = buy thắng, đen = sell thắng. Về 0 mỗi khi sang ngày giao dịch mới (có ô tắt để nối tiếp). Cần Volume Analysis.";
        }
    }
}
