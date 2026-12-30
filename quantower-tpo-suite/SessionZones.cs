// ============================================================================
//  SessionZones  —  Phiên Á/Âu/Mỹ + Vùng cần quan tâm cho QUANTOWER
// ============================================================================
//  Add vào chart bất kỳ (M1, M5, M30...) — TỰ LẤY dữ liệu M30 của cùng symbol
//  qua Symbol.GetHistory() nếu chart hiện tại không phải M30 (xem OnInit()).
//  Gộp nến 30' thành khối phiên Á/Âu/Mỹ (theo giờ-trong-ngày + gap tách cuối
//  tuần/bảo trì), gợi ý "Mỹ ưu tiên gì" cho Telegram, và vẽ:
//    VÙNG HỢP LƯU (2026-12-07, research/hop_luu_sr_vp_2026-12-07/SPEC.md — lớp chính, bật mặc định):
//      kháng cự / hỗ trợ từ NẾN (cụm ≥ 3 điểm quay đầu M30 bật lại ≥ 1 U) CHỈ khi trùng ≥ 1 thành phần volume
//      profile của phiên / tuần đã đóng (HVN ngày/tuần, POC / VAH / VAL / VWAP hôm qua và tuần trước). S/R hay VP
//      đứng một mình không vẽ. Biên = các điểm quay đầu + phần VP vươn ra hai bên (mỗi phía kẹp 0,20–0,30 U),
//      đứng yên khi giá phá qua (2026-12-28). Xanh hỗ trợ / đỏ kháng cự, ▲▼ = từng lần quay đầu. Báo Telegram 1 tin + gọi điện (shared/ZoneCall.cs) khi giá vào vùng, CHỈ trên chart M5.
//    Hộp HVN đứng riêng và vùng mạnh / vùng cụm vol cũ đã BỎ khỏi chart (2026-12-07): HVN chỉ hiện qua vùng hợp lưu.
//    Lớp phụ (tắt mặc định): LVN ngày, VAH/VAL hôm nay, đường VWAP tuần/ngày.
//  Logic thuần ở ProfileEngine.cs (Confluence / StrongZones / ZonePolicy) — test C# = Python ở tests/.
//  Mọi con số là HẰNG (người dùng không chỉnh); settings chỉ còn bật/tắt lớp, màu, Telegram, lệch giờ.
//
//  Giờ phiên = phút-trong-ngày, giờ local = bar.TimeLeft + TzOffset (giả định
//  TimeLeft là UTC; nếu feed trả local, đặt TzOffset=0). Mặc định VN (+7):
//  Á 05:00–12:30, Âu 12:30–19:00, Mỹ 19:00–04:00. Cần Volume Analysis.
//  Build: concat shared/ZoneCall.cs + ProfileEngine.cs + file này. Chi tiết: PLAN.md.
// ============================================================================
namespace SessionZonesNs
{
    using System;
    using System.Collections.Generic;
    using System.Drawing;
    using System.Drawing.Drawing2D;
    using System.Linq;
    using TradingPlatform.BusinessLayer;
    using TpoSuite;
    using ZoneCallNs;

    public class SessionZones : Indicator, IVolumeAnalysisIndicator
    {
        // ======================= SETTINGS (PLAN-VUNG-MANH.md §12.1) =======================
        //  Quantower bỏ qua giá trị đã lưu của ô không còn tồn tại ⇒ workspace cũ mở được.
        //  2026-12-07: bỏ hẳn lớp hộp HVN đứng riêng — HVN chỉ còn xuất hiện khi hợp lưu với kháng cự / hỗ trợ (vùng hợp lưu).
        // ---------- Hiển thị ----------
        // 2026-12-07: lớp vùng hợp lưu thay vùng cụm vol + vùng mạnh (tên thuộc tính mới ⇒ giá trị cũ không dính sang).
        [InputParameter("Hiện vùng hợp lưu (kháng cự / hỗ trợ trùng volume profile)", 9)]
        public bool ShowConfluence { get; set; } = true;
        [InputParameter("Số vùng hiển thị", 10, variants: new object[] { "4 vùng trên giá + 4 vùng dưới giá", 0, "Toàn bộ", 1 })]
        public int ZoneShowMode { get; set; } = 0;
        [InputParameter("Hiện LVN (chỗ khối lượng mỏng, giá hay xuyên nhanh)", 12)]
        public bool ShowLvn { get; set; } = false;
        [InputParameter("Hiện VAH/VAL hôm nay", 13)]
        public bool ShowTodayVa { get; set; } = false;
        [InputParameter("Vẽ đường VWAP tuần và ngày", 14)]
        public bool DrawVwapLines { get; set; } = false;
        // Công tắc chung của 3 lớp phụ ở trên (LVN, VAH/VAL hôm nay, đường VWAP): tắt ô này thì cả ba
        // không vẽ dù đã bật. Không ảnh hưởng vùng hợp lưu và tin Telegram.
        [InputParameter("Hiện các lớp phụ đã bật ở trên (LVN, VAH/VAL, VWAP)", 15)]
        public bool ShowZones { get; set; } = true;
        // ---------- Màu ----------
        [InputParameter("Màu hỗ trợ", 20)]
        public Color SupColor { get; set; } = Color.FromArgb(0x26, 0xA6, 0x9A);
        [InputParameter("Màu kháng cự", 21)]
        public Color ResColor { get; set; } = Color.FromArgb(0xEF, 0x53, 0x50);
        [InputParameter("Màu VWAP tuần", 24)]
        public Color VwapWeekColor { get; set; } = Color.FromArgb(0x1E, 0x88, 0xE5);
        [InputParameter("Màu VWAP ngày", 25)]
        public Color VwapDayColor { get; set; } = Color.FromArgb(0xFD, 0xD8, 0x35);
        // ---------- Giờ ----------
        [InputParameter("Lệch giờ so với UTC (Việt Nam = 7)", 30, -12, 14, 1, 0)]
        public int TzOffset { get; set; } = 7;
        // ---------- Telegram (2026-11-26: tin buổi sáng = lịch tin hôm nay + báo khi giá chạm vùng cụm vol) ----------
        // 2026-12-28: chỉ chart khung M5 được gửi tin và gọi điện (TeleOn); khung khác không gửi gì, kể cả tin sáng và gửi thử.
        // Nhiều chart M5 cùng mở: file khoá trong TeleReport giữ mỗi tin chỉ gửi một lần.
        // ⚠️ Quantower lưu giá trị ô theo TÊN HIỂN THỊ: đổi tên ô là mất giá trị đã lưu. Chiều 28/12 đổi tên ô này (mặc định khi đó là tắt)
        // ⇒ mọi chart bị tắt báo mà không ai biết. Nay mặc định BẬT (khung khác M5 vốn không gửi) và đặt tên mới để bỏ giá trị "tắt" đã lưu nhầm.
        [InputParameter("Báo Telegram + gọi điện (chỉ khung M5)", 40)]
        public bool TeleEnabled { get; set; } = true;
        [InputParameter("Bot token", 41)]
        public string TeleBotToken { get; set; } = "";
        [InputParameter("Chat ID", 42)]
        public string TeleChatId { get; set; } = "";
        [InputParameter("Gửi thử ngay (bật rồi tắt)", 44)]
        public bool TeleTestNow { get; set; } = false;
        [InputParameter("Báo lịch tin buổi sáng (Forex Factory, giờ VN)", 45)]
        public bool TeleShowNews { get; set; } = true;
        // Tên ô giữ nguyên để không mất giá trị đã lưu; luật thật từ 2026-12-30: báo lại khi giá đã chạm vùng khác hoặc vùng đổi vai (HlAlertLog).
        [InputParameter("Báo Telegram khi giá chạm vùng hợp lưu (1 tin mỗi vùng mỗi phiên)", 46)]
        public bool TeleTouchAlert { get; set; } = true;

        // ======================= HẰNG SỐ (bằng đúng mặc định cũ của các ô đã gỡ — §12.2) =======================
        private const int AsiaStart = 300;            // 05:00 giờ VN
        private const int EuropeStart = 750;          // 12:30
        private const int UsStart = 1140;             // 19:00
        private const int RowTicks = 2;               // hàng profile = 2 bước giá
        private const int GapMinutes = 75;            // nghỉ > 75 phút ⇒ phiên mới
        private const bool UseVolume = true;          // volume theo giá (thiếu thì tự rơi về TPO)
        private const int ZoneLookbackSessions = 10;
        private const int MaxLvn = 2;
        private const int ZonesPerSide = 4;           // chế độ mặc định: số vùng hợp lưu vẽ mỗi phía giá
        private const double ZoneRangeAtr = 3.0;      // bán kính lớp phụ ×ATR20 (chỉ dùng khi ZoneRadiusPrices = 0)
        private const double ZoneRadiusPrices = 12.0; // bán kính lớp phụ (VAH/VAL hôm nay, LVN) — "giá" của vàng ≈ 1 U GC
        private const int MaxZones = 5;
        private const int WeekGapHours = 30;          // nghỉ > 30 giờ ⇒ tuần mới
        private const double MinSpliceJumpPrices = 20.0;   // chỗ nối hợp đồng: nhảy ≥ 20 "giá" (× 10 × tick)
        private const string TeleShareDir = "";       // thư mục mặc định
        private static readonly Color LvnColor = Color.FromArgb(0x90, 0x90, 0x90);

        private bool _daySpliced;                     // profile 24h của LVN vừa bị cắt vì chỗ nối
        private bool _singleContract;                 // symbol là một hợp đồng ⇒ không có chỗ nối ⇒ bộ chặn tắt (§12.3)
        private bool _vaLoaded;
        private readonly object _sync = new();
        private readonly object _calc = new();
        private ZoneRenderState _render;
        private int _digits = 1;
        private readonly TeleReport _tele = new();  // gửi tổng hợp lên Telegram
        private readonly HlEngine _hl = new();           // vùng hợp lưu: bộ đệm theo nến M30
        private readonly HlTouchTracker _hlTouch = new(); // vùng hợp lưu: phát hiện giá vừa vào vùng (Telegram)

        // ---- Tự nhận diện timeframe chart: nếu KHÔNG phải M30, tự lấy history
        // M30 phụ của cùng symbol qua Symbol.GetHistory() thay vì bắt người dùng
        // add đúng chart M30 (dễ nhầm khi muốn xem vùng trên chart M1 để vào lệnh).
        private HistoricalData _hd30;         // history M30 dùng để tính — của chart chính hoặc phụ
        private bool _ownHd30;                // true nếu _hd30 là history PHỤ (tự lấy, phải tự Dispose)
        private static readonly Period Period30 = new Period(BasePeriod.Minute, 30);

        public SessionZones() : base()
        {
            Name = "Session Zones";
            Description = "Vùng hợp lưu = kháng cự / hỗ trợ nơi nến M30 đã quay đầu (đỉnh/đáy bật lại ≥ 1 biên độ nến) VÀ trùng thành phần volume profile của phiên / tuần đã đóng. Lớp 30 ngày: ≥ 4 lần quay đầu trong 30 ngày, bắt buộc chạm HVN (ngày / tuần), có thể kèm POC, VAH, VAL, VWAP của tuần đã đóng / hôm qua. Lớp gần: ≥ 2 lần quay đầu trong 5 phiên gần nhất, chạm HVN, VAH / VAL của tuần này hoặc các phiên đã đóng trong tuần, hoặc delta level (hàng delta ≥ 3 lần mức thường, ngoài vùng giá trị). Kháng cự / hỗ trợ đứng một mình hay HVN / VAH… đứng một mình đều không vẽ. Vùng phủ các lần quay đầu cộng phần volume profile vươn ra hai bên và đứng yên khi giá phá qua, chỉ đổi vai sau khi giá ra hẳn phía bên kia. Mép nét liền = đúng đỉnh / đáy đã quay đầu; nét đứt = mép đã nới theo volume profile. Xanh = hỗ trợ, đỏ = kháng cự, ▲▼ = từng lần quay đầu, nền đậm khi giá đang trong vùng. Báo Telegram một tin và gọi điện khi giá vào vùng, chỉ khi chart ở khung M5. Add vào chart bất kỳ — tự lấy dữ liệu M30, vùng không đổi khi đổi khung. Cần Volume Analysis.";
            SeparateWindow = false;
        }

        // Bộ chặn chỗ nối: chỉ bật với mã liên tục (/GC:XCEC…). Một hợp đồng (GCZ26, NQZ26…) ⇒ 0 = tắt.
        private double SpliceJump(double tick) => _singleContract ? 0 : MinSpliceJumpPrices * 10.0 * tick;

        private static bool? IsContinuousSymbol(Symbol s)
        {
            try
            {
                var t = s?.FutureContractType;
                if (!t.HasValue) return null;
                return t.Value == FutureContractType.Continuous;
            }
            catch { return null; }
        }

        public bool IsRequirePriceLevelsCalculation => true;

        protected override void OnInit()
        {
            base.OnInit();
            bool isM30 = HistoricalData?.Aggregation is HistoryAggregationTime t && t.Period.Equals(Period30);
            // Vùng hợp lưu cắt history về cùng cửa sổ (StrongZoneParams.HlHistoryDays = 30 ngày trước nến cuối) để
            // chart M30 và chart khung khác ra CÙNG vùng. Chart M30 tải ít hơn ~31 ngày thì không đủ cửa sổ đó
            // ⇒ dùng history M30 phụ 45 ngày như các khung khác.
            if (isM30 && HistoricalData.Count > 0)
            {
                var first = HistoricalData[0, SeekOriginHistory.Begin]?.TimeLeft;
                var lastB = HistoricalData[0, SeekOriginHistory.End]?.TimeLeft;
                if (first.HasValue && lastB.HasValue && (lastB.Value - first.Value).TotalDays < new StrongZoneParams().HlHistoryDays + 1)
                    isM30 = false;
            }
            if (isM30)
            {
                _hd30 = HistoricalData;
                _ownHd30 = false;
            }
            else
            {
                var srcAgg = HistoricalData?.Aggregation as HistoryAggregationTime;
                var histType = srcAgg?.HistoryType ?? HistoryType.Last;
                // Neo theo nến mới nhất của CHART (Market Replay ở quá khứ) — ZonePolicy.AuxHistoryFrom.
                DateTime? lastBar = HistoricalData != null && HistoricalData.Count > 0
                    ? HistoricalData[0, SeekOriginHistory.End]?.TimeLeft : null;
                var fromT = ZonePolicy.AuxHistoryFrom(lastBar, DateTime.UtcNow, 45);
                // Chart tải theo khoảng ngày cố định ở quá khứ ⇒ cắt M30 phụ tại nến cuối của chart (ZonePolicy.AuxHistoryTo).
                var toT = HistoricalData != null ? ZonePolicy.AuxHistoryTo(lastBar, HistoricalData.FromTime, HistoricalData.ToTime, DateTime.UtcNow) : null;
                _hd30 = toT.HasValue ? Symbol.GetHistory(Period30, histType, fromT, toT.Value)
                                     : Symbol.GetHistory(Period30, histType, fromT);
                _ownHd30 = true;
                _hd30.NewHistoryItem += OnHd30NewBar;
                var prog = _hd30.CalculateVolumeProfile(new VolumeAnalysisCalculationParameters { CalculatePriceLevels = true });
                if (prog != null)
                {
                    _auxVaDone = () => prog.State == VolumeAnalysisCalculationState.Finished;
                    _auxVaUnsub = () => prog.StateChanged -= OnVaStateChanged;
                    prog.StateChanged += OnVaStateChanged;
                    // VA của history này đã có sẵn (cache) ⇒ StateChanged không bắn nữa ⇒ tự tính luôn.
                    if (prog.State == VolumeAnalysisCalculationState.Finished) { lock (_calc) _vaLoaded = true; ScheduleProcess(); }
                }
                else { lock (_calc) _vaLoaded = true; }
            }
        }

        private void OnVaStateChanged(object sender, VolumeAnalysisTaskEventArgs e)
        {
            if (e?.CalculationState != VolumeAnalysisCalculationState.Finished) return;
            lock (_calc) _vaLoaded = true;
            Process();
        }

        private void OnHd30NewBar(object sender, HistoryEventArgs e) => Process();

        // ⚠️ FIX 2026-12-24 (bật/tắt một ô trong Settings là MẤT HẾT vùng): đổi Settings ⇒ Quantower chạy
        //  Clear() (→ OnClear: _vaLoaded = false) → Init() → Update(HistoricalBar) × N, nhưng KHÔNG gọi lại
        //  VolumeAnalysisData_Loaded() (chỉ gọi khi VA tính xong lần đầu); history M30 phụ lấy lại thì VA thường
        //  đã có sẵn nên StateChanged cũng không bắn. Bản cũ vì thế kẹt _vaLoaded = false ⇒ chart trắng.
        //  Giờ VaReady() tự "mở lại" khi VA đã Finished (cùng cách OrderFlowBubbles sửa 2026-11-08), và lượt
        //  nạp lại N nến lịch sử chỉ hẹn MỘT lần tính sau khi dừng (ScheduleProcess) — không tính N lần,
        //  và vẫn vẽ được khi thị trường đóng (không có tick mới).
        private Func<bool> _auxVaDone;      // VA của history M30 phụ đã tính xong chưa
        private Action _auxVaUnsub;         // gỡ handler StateChanged của history phụ cũ
        private System.Threading.Timer _debounce;

        private bool VaReady()
        {
            bool done = _ownHd30
                ? (_auxVaDone == null || _auxVaDone())
                : HistoricalData?.VolumeAnalysisCalculationProgress?.State == VolumeAnalysisCalculationState.Finished;
            if (!done) return false;
            if (!_vaLoaded) lock (_calc) _vaLoaded = true;
            return true;
        }

        private void ScheduleProcess()
        {
            _debounce ??= new System.Threading.Timer(_ =>
            {
                try { if (VaReady()) Process(); } catch { }
            }, null, System.Threading.Timeout.Infinite, System.Threading.Timeout.Infinite);
            _debounce.Change(300, System.Threading.Timeout.Infinite);
        }

        public void VolumeAnalysisData_Loaded() { if (!_ownHd30) { lock (_calc) { _vaLoaded = true; } Process(); } }
        protected override void OnClear()
        {
            _debounce?.Change(System.Threading.Timeout.Infinite, System.Threading.Timeout.Infinite);
            _auxVaUnsub?.Invoke(); _auxVaUnsub = null; _auxVaDone = null;
            if (_ownHd30 && _hd30 != null) { _hd30.NewHistoryItem -= OnHd30NewBar; _hd30.Dispose(); }
            lock (_calc) { _hd30 = null; _vaLoaded = false; _hl.Reset(); _hlTouch.Reset(); lock (_sync) _render = null; }
        }
        protected override void OnUpdate(UpdateArgs args)
        {
            ConfigTele();
            LogTeleState();
            _tele.PollTest(Symbol?.Name);        // nút gửi thử: xử lý ngay, không đợi VA
            if (args?.Reason == UpdateReason.HistoricalBar) { ScheduleProcess(); return; }
            if (!VaReady()) return;
            Process();
        }

        private string Fmt(double p) => double.IsNaN(p) ? "—" : Math.Round(p, _digits).ToString("0.0##");

        private string LabelOf(DateTime timeLeft)
        {
            int m = (int)((timeLeft.AddHours(TzOffset).TimeOfDay).TotalMinutes);
            if (m >= AsiaStart && m < EuropeStart) return "A";
            if (m >= EuropeStart && m < UsStart) return "AU";
            return "MY";
        }

        private void Process()
        {
            lock (_calc)
            {
                double tick = Symbol?.TickSize ?? 0;
                if (tick <= 0) return;
                _digits = Math.Max(0, (int)Math.Round(-Math.Log10(tick)));
                _singleContract = ZonePolicy.IsSingleContract(Symbol?.Name, IsContinuousSymbol(Symbol));
                var hd = _hd30;
                if (hd == null) return;
                int n = hd.Count;
                if (n == 0)
                {
                    // Không im lặng: báo thẳng trên chart thay vì để trống (sự cố replay 2026-10-17).
                    lock (_sync) _render = new ZoneRenderState { Zones = new List<Zone>(), NowPrice = 0, Tick = tick,
                        Note = "⚠ Chưa có nến M30 nào cho symbol này (Market Replay chưa có dữ liệu trong khoảng 45 ngày trước nến cuối?)." };
                    return;
                }
                double rowStep = tick * Math.Max(1, RowTicks);

                // gộp block phiên: đổi label HOẶC gap > GapMinutes → block mới
                var blocks = new List<(string lab, int from, int to)>();
                string curLab = null; int start = 0; DateTime prev = DateTime.MinValue; bool have = false;
                for (int i = 0; i < n; i++)
                {
                    if (hd[i, SeekOriginHistory.Begin] is not HistoryItemBar b) continue;
                    string lab = LabelOf(b.TimeLeft);
                    bool split = !have || lab != curLab || (b.TimeLeft - prev).TotalMinutes > GapMinutes;
                    if (split) { if (have) blocks.Add((curLab, start, i - 1)); curLab = lab; start = i; }
                    prev = b.TimeLeft; have = true;
                }
                if (have) blocks.Add((curLab, start, n - 1));
                if (blocks.Count == 0) return;

                SessionProfile P(int idx) => ProfileEngine.BuildProfile(hd, blocks[idx].from, blocks[idx].to, tick, rowStep, UseVolume, 0, blocks[idx].lab);

                var last = P(blocks.Count - 1);
                // tìm phiên Á/Âu/Mỹ gần nhất
                SessionProfile asia = null, europe = null, us = null;
                for (int i = blocks.Count - 1; i >= 0 && (asia == null || europe == null || us == null); i--)
                {
                    var lab = blocks[i].lab;
                    if (lab == "A" && asia == null) asia = P(i);
                    else if (lab == "AU" && europe == null) europe = P(i);
                    else if (lab == "MY" && us == null) us = P(i);
                }

                double nowPrice = last.Close;

                // VWAP neo NGÀY/TUẦN (cộng dồn từ đầu kỳ tới nến hiện tại) — CORVEN dùng
                // "Vwap ngày scalp" (CAU_HOI_CAN_THONG_NHAT.md, ghi chú §W5/§C1), tuần dùng
                // cho KB-A hold dài. Tự tính lại (không đọc indicator VWAP có sẵn của
                // Quantower — API không cho 1 indicator đọc giá trị của indicator khác trên
                // chart) bằng đúng công thức đã kiểm chứng offline (zones_corven.py §2).
                var daySpansV = ProfileEngine.GroupByGap(hd, GapMinutes);
                var weekSpansV = ProfileEngine.WeekSpans(hd, WeekGapHours);
                int dayFrV = daySpansV.Count > 0 ? daySpansV[daySpansV.Count - 1].from : 0;
                int weekFrV = weekSpansV.Count > 0 ? weekSpansV[weekSpansV.Count - 1].fr : 0;
                double vwapDay = ProfileEngine.VwapAt(hd, dayFrV, n - 1);
                double vwapWeek = ProfileEngine.VwapAt(hd, weekFrV, n - 1);

                // gợi ý bias Mỹ
                var (decision, lean, conf, reasons) = UsBias(hd, asia, europe, us, last, tick, rowStep);

                var zones = FindZones(hd, blocks, tick, rowStep, nowPrice, vwapDay, vwapWeek);
                // B10: báo khi vừa cắt profile vì mã liên tục đổi hợp đồng (chỉ xảy ra khi bộ chặn đang bật).
                string note = _daySpliced
                    ? "⚠ Mã liên tục vừa đổi hợp đồng — LVN 24h đã cắt bỏ phần trước chỗ nối."
                    : null;
                // M30 phụ chạy quá nến cuối của chart (chart ở quá khứ) ⇒ báo thẳng, không để chart trống im lặng.
                if (_ownHd30 && HistoricalData != null && HistoricalData.Count > 0
                    && HistoricalData[0, SeekOriginHistory.End] is HistoryItemBar cb && hd[n - 1, SeekOriginHistory.Begin] is HistoryItemBar hb
                    && hb.TimeLeft > cb.TimeLeft.AddHours(1))
                    note = (note == null ? "" : note + "\n") + $"⚠ Vùng đang tính tới nến M30 {hb.TimeLeft.AddHours(7):dd/MM HH:mm} (giờ VN), sau nến cuối của chart {cb.TimeLeft.AddHours(7):dd/MM HH:mm} ⇒ vùng không khớp khoảng chart đang xem.";
                // v3 (2026-10-17): phân nhóm theo VAI TRÒ đo được (ZonePolicy.Role).
                string RoleOf(Zone z) => ZonePolicy.Role(z.Type);
                var canhLenh = zones.Where(z => RoleOf(z) == "canh").ToList();
                var canhRange = zones.Where(z => RoleOf(z) == "canh_range").ToList();

                // ---- VÙNG HỢP LƯU: cấu trúc chỉ tính lại khi có nến M30 mới,
                //  mỗi tick chỉ lọc hiển thị theo giá. Cả hai dựng từ cùng chuỗi M30 đã cắt 30 ngày ⇒ không đổi khi đổi khung.
                var szp = SzParams(tick);
                List<HlZone> hl = null;
                HlResult hlr = null;
                if (ShowConfluence || (TeleOn && TeleTouchAlert))
                {
                    hlr = HlStructure(hd, tick, rowStep, szp);
                    MarkPoints(hlr);
                    hl = Confluence.Display(hlr, nowPrice, tick, szp);
                    if (hlr.Approx)
                        note = (note == null ? "" : note + "\n") + "⚠ Thiếu khối lượng theo giá — thành phần volume profile tính gần đúng";
                }
                lock (_sync) _render = new ZoneRenderState { Zones = zones, Confluence = ShowConfluence ? Confluence.NearestPerSide(hl, nowPrice, ZoneShowMode == 1 ? 0 : ZonesPerSide) : null, Note = note,
                                                             NowPrice = nowPrice, Tick = tick };

                // ---- tổng hợp GỌN cho Telegram ----
                var tele = new List<string>();
                tele.Add($"🇺🇸 Phiên Mỹ: {decision} — {(lean > 0 ? "MUA" : lean < 0 ? "BÁN" : "TRUNG TÍNH")} ({conf}/100)");
                if (reasons.Count > 0) tele.Add($"Lý do: {reasons[0]}");
                tele.Add($"Giá hiện tại: {Fmt(nowPrice)} · VWAP ngày {Fmt(vwapDay)} ({(nowPrice >= vwapDay ? "trên" : "dưới")}) · VWAP tuần {Fmt(vwapWeek)} ({(nowPrice >= vwapWeek ? "trên" : "dưới")})");
                if (canhLenh.Count > 0)
                {
                    tele.Add("Vùng canh (VWAP):");
                    foreach (var z in canhLenh.Take(4))
                    {
                        string sd = z.Side > 0 ? "S" : z.Side < 0 ? "R" : "·";
                        string pr = Math.Abs(z.Hi - z.Lo) < tick ? Fmt(z.Center) : $"{Fmt(z.Lo)}–{Fmt(z.Hi)}";
                        tele.Add($"• {sd} {pr} · {z.Label} [{z.Strength:0}]");
                    }
                }
                if (canhRange.Count > 0)
                    tele.Add($"Cạnh range Âu: {string.Join(" · ", canhRange.Select(z => $"{z.Label} {Fmt(z.Center)}"))}");
                var hlLine = Confluence.SummaryLine(hl, Fmt);
                if (hlLine != null) tele.Add(hlLine);
                ConfigTele();
                _tele.Run(hd, Symbol?.Name, "zone", tele);
                // Báo chạm vùng hợp lưu: vùng đang vẽ vừa chuyển từ ngoài vào trong ⇒ 1 tin. Vùng vừa báo thì im tới khi giá chạm vùng khác
                //  hoặc vùng đổi vai (HlAlertLog); sổ file chung ⇒ nhiều tab không gửi trùng. Chỉ gửi khi dữ liệu live.
                if (hl != null)
                {
                    var touched = _hlTouch.Step(hl);
                    var lastBar = hd[n - 1, SeekOriginHistory.Begin] as HistoryItemBar;
                    if (TeleOn && TeleTouchAlert && lastBar != null && Confluence.IsLive(lastBar.TimeLeft, DateTime.UtcNow))
                        foreach (var z in touched)
                            if (_tele.SendTouch(Symbol?.Name, z, hlr.DayStart, nth => Confluence.AlertText(Symbol?.Name, z, Fmt, nth)) > 0)
                                ZoneCaller.Call(Confluence.SpeechText(VlCall.SpeakSym(Symbol?.Name), z, Fmt));   // kèm cuộc gọi (call.txt)
                }
            }
        }

        // Mọi thông số vùng hợp lưu / hộp HVN chờ = mặc định của StrongZoneParams (research/hop_luu_sr_vp_2026-12-07/SPEC.md §0, §0c;
        // tính theo U nên dùng chung GC và NQ): bật lại 1 U, gom điểm quay đầu 0,35 U, dung sai 0,10 U, bề rộng vùng 0,20–0,30 U;
        // lớp 30 ngày ≥ 4 lần + bắt buộc HVN; lớp gần 5 phiên ≥ 2 lần + HVN / VAH-VAL kỳ gần / delta level; hộp HVN chờ rời xa 2 U.
        // Chỉ bộ chặn chỗ nối phụ thuộc symbol: SpliceJump (0 với mã một hợp đồng) và gốc mã (NQ, ES… ⇒ luật theo lịch đáo hạn quý).
        private StrongZoneParams SzParams(double tick) => new StrongZoneParams
        {
            GapMinutes = GapMinutes, WeekGapHours = WeekGapHours, SpliceJump = SpliceJump(tick),
            SpliceRoot = ZonePolicy.RootOf(Symbol?.Name),
        };

        // Chuỗi M30 cắt về cửa sổ chuẩn 30 ngày (StrongZones.CanonicalStart) ⇒ chart M30 chính và M30 phụ ra cùng kết quả.
        private static SzSeries BuildSeries(HistoricalData hd, double tick, double rowStep, StrongZoneParams p)
        {
            int n = hd.Count;
            var bars = new List<HistoryItemBar>(n);
            for (int i = 0; i < n; i++) if (hd[i, SeekOriginHistory.Begin] is HistoryItemBar b) bars.Add(b);
            int st = StrongZones.CanonicalStart(bars.Select(b => b.TimeLeft).ToList(), p.HlHistoryDays);
            var win = bars.GetRange(st, bars.Count - st);
            return new SzSeries(win.Select(b => b.TimeLeft).ToList(), win.Select(b => b.Open).ToList(),
                win.Select(b => b.High).ToList(), win.Select(b => b.Low).ToList(), win.Select(b => b.Close).ToList(),
                win.Select(b => b.VolumeAnalysisData?.Total?.Volume ?? b.Volume).ToList(),
                i => win[i].VolumeAnalysisData?.PriceLevels?.Select(kv => new KeyValuePair<double, double>(kv.Key, kv.Value.Volume)).ToList(),
                tick, rowStep, p,
                i => win[i].VolumeAnalysisData?.PriceLevels?.Select(kv => new KeyValuePair<double, double>(kv.Key, kv.Value.Delta)).ToList());   // delta level (lớp gần)
        }

        // Vùng hợp lưu: khoá = số nến + giờ nến đầu / nến j / nến cuối + thông số; chuỗi M30 cắt 30 ngày (HlHistoryDays).
        private HlResult HlStructure(HistoricalData hd, double tick, double rowStep, StrongZoneParams p)
        {
            int n = hd.Count;
            if (n < 3) return new HlResult();
            var first = hd[0, SeekOriginHistory.Begin] as HistoryItemBar;
            var barJ = hd[n - 2, SeekOriginHistory.Begin] as HistoryItemBar;
            var lastB = hd[n - 1, SeekOriginHistory.Begin] as HistoryItemBar;
            if (first == null || barJ == null || lastB == null) return new HlResult();
            string key = StrongZoneEngine.KeyOf(n, first.TimeLeft, barJ.TimeLeft, lastB.TimeLeft, p) + "|" + tick + "|" + rowStep;
            return _hl.Structure(key, () => BuildSeries(hd, tick, rowStep, p), p);
        }

        // Chấm ▲▼: đặt tại nến CHART trong [giờ nến M30, +30') có High (đỉnh) / Low (đáy) đúng giá điểm quay đầu.
        // Chạy một lần cho mỗi cấu trúc mới (tìm nhị phân theo giờ trên history của chart).
        private void MarkPoints(HlResult r)
        {
            if (r == null || r.MarksDone) return;
            r.MarksDone = true;
            var hc = HistoricalData;
            if (hc == null || ReferenceEquals(hc, _hd30)) return;     // chart M30: chấm đúng nến M30
            int cnt = hc.Count;
            if (cnt == 0) return;
            DateTime TimeAt(int i) => (hc[i, SeekOriginHistory.Begin] as HistoryItemBar)?.TimeLeft ?? DateTime.MinValue;
            foreach (var q in r.Clusters.Concat(r.NearClusters).SelectMany(c => c.Pts))   // cả cụm 30 ngày lẫn cụm lớp gần
            {
                int lo = 0, hi = cnt;                   // nến đầu tiên có TimeLeft ≥ q.T
                while (lo < hi) { int mid = (lo + hi) / 2; if (TimeAt(mid) < q.T) lo = mid + 1; else hi = mid; }
                var end = q.T.AddMinutes(30);
                for (int i = lo; i < cnt; i++)
                {
                    if (hc[i, SeekOriginHistory.Begin] is not HistoryItemBar b || b.TimeLeft >= end) break;
                    if (q.Kind > 0 ? b.High == q.Price : b.Low == q.Price) { q.MarkT = b.TimeLeft; break; }
                }
            }
        }

        private bool TeleOn => TeleEnabled && ZonePolicy.IsAlertChart((HistoricalData?.Aggregation as HistoryAggregationTime)?.Period.Duration);

        private string _teleState;
        // Ghi một dòng vào tele_log.txt mỗi khi trạng thái báo của chart đổi — để biết ngay vì sao không có tin.
        private void LogTeleState()
        {
            var per = (HistoricalData?.Aggregation as HistoryAggregationTime)?.Period.Duration;
            string st = !TeleEnabled ? "TẮT (ô báo Telegram đang tắt)"
                      : !TeleOn ? "không gửi (không phải khung M5)"
                      : !TeleTouchAlert ? "chỉ gửi lịch tin (ô báo chạm vùng đang tắt)"
                      : string.IsNullOrWhiteSpace(TeleBotToken) || string.IsNullOrWhiteSpace(TeleChatId) ? "KHÔNG GỬI ĐƯỢC (thiếu token hoặc chat ID)"
                      : "BẬT báo chạm vùng";
            string key = $"{Symbol?.Name} khung {(per.HasValue ? per.Value.TotalMinutes.ToString("0.##") + " phút" : "không theo thời gian")}: {st}";
            if (key == _teleState) return;
            _teleState = key;
            _tele.Log("Session Zones " + key);
        }

        private void ConfigTele()
        {
            _tele.Enabled = TeleOn;
            _tele.TestNow = TeleTestNow;
            _tele.ShowNews = TeleShowNews;
            _tele.BotToken = TeleBotToken?.Trim() ?? "";
            _tele.ChatId = TeleChatId?.Trim() ?? "";
            _tele.ShareDir = TeleShareDir ?? "";
            _tele.TzOffset = TzOffset;          // dùng lệch giờ sẵn có của M30
        }

        // quan hệ B vs A: 1=EXTEND_UP, -1=EXTEND_DN, 0=INSIDE/overlap
        private int Relationship(SessionProfile b, SessionProfile a)
        {
            if (b == null || a == null || !b.Valid || !a.Valid) return 0;
            if (b.Vah <= a.Vah && b.Val >= a.Val) return 0;               // inside
            if (b.Vah > a.Vah && b.Val >= a.Val) return 1;                // extend up
            if (b.Val < a.Val && b.Vah <= a.Vah) return -1;               // extend down
            return b.Poc > a.Poc ? 1 : -1;
        }

        private (string decision, int lean, int conf, List<string> reasons) UsBias(
            HistoricalData hd, SessionProfile asia, SessionProfile europe, SessionProfile us,
            SessionProfile last, double tick, double rowStep)
        {
            var reasons = new List<string>();
            if (europe == null || !europe.Valid)
                return ("chờ dữ liệu phiên Âu", 0, 20, reasons);

            // AE VA gộp Á+Âu (nếu liền mạch)
            double aeVah = europe.Vah, aeVal = europe.Val, aePoc = europe.Poc;
            if (asia != null && asia.Valid && asia.FromIdx <= europe.ToIdx)
            {
                var ae = ProfileEngine.BuildProfile(hd, Math.Min(asia.FromIdx, europe.FromIdx), europe.ToIdx, tick, rowStep, UseVolume, 0, "AE");
                if (ae.Valid) { aeVah = ae.Vah; aeVal = ae.Val; aePoc = ae.Poc; }
            }
            double usOpen = us != null && us.Valid ? us.Open : last.Close;
            double usDelta = us != null ? us.Delta : 0;
            int rel = Relationship(europe, asia);

            // Rule 1 — tiếp diễn trend Âu
            if (europe.Balance == "TREND" && europe.Direction != 0 &&
                ((europe.Direction > 0 && rel >= 0) || (europe.Direction < 0 && rel <= 0)) &&
                !(usOpen < aeVal && europe.Direction > 0) && !(usOpen > aeVah && europe.Direction < 0))
            {
                int lean = europe.Direction;
                bool conf = Math.Sign(usDelta) == lean || usDelta == 0;
                reasons.Add($"Âu có xu hướng {(lean > 0 ? "tăng" : "giảm")}, mở rộng cùng chiều");
                if (conf) reasons.Add("Delta phiên Mỹ xác nhận");
                reasons.Add($"AE value {Fmt(aeVal)}-{Fmt(aeVah)}");
                return ("TIẾP DIỄN TREND ÂU", lean, conf ? 60 : 45, reasons);
            }
            // Rule 2 — phá cân bằng Á-Âu
            if (rel == 0)
            {
                if (usOpen > aeVah) { reasons.Add("Á-Âu cân bằng, Mỹ mở phá LÊN trên AE VAH"); if (usDelta > 0) reasons.Add("Delta đẩy lên"); return ("PHÁ CÂN BẰNG LÊN", 1, usDelta > 0 ? 60 : 45, reasons); }
                if (usOpen < aeVal) { reasons.Add("Á-Âu cân bằng, Mỹ mở phá XUỐNG dưới AE VAL"); if (usDelta < 0) reasons.Add("Delta đẩy xuống"); return ("PHÁ CÂN BẰNG XUỐNG", -1, usDelta < 0 ? 60 : 45, reasons); }
                reasons.Add("Á-Âu cân bằng, Mỹ mở trong value — chờ break");
                return ("CHỜ MỸ ĐỊNH HƯỚNG", 0, 35, reasons);
            }
            // Rule 3 — đảo về giá trị (Âu reject/quá đà, Mỹ quay vào lại AE VA)
            bool insideAE = usOpen <= aeVah && usOpen >= aeVal;
            if (insideAE && europe.Balance != "TREND")
            {
                int lean = usOpen < aePoc ? 1 : -1;   // về phía POC
                reasons.Add("Mỹ mở lại trong vùng giá trị Á-Âu → nghiêng đảo về POC");
                reasons.Add($"AE POC {Fmt(aePoc)}");
                return ("ĐẢO VỀ VÙNG GIÁ TRỊ", lean, 50, reasons);
            }
            // mặc định: theo hướng mở rộng Âu
            reasons.Add($"Theo hướng mở rộng phiên Âu ({(rel > 0 ? "lên" : "xuống")})");
            return ("THEO ĐÀ ÂU", rel, 40, reasons);
        }

        // Lớp PHỤ (không phải vùng mạnh / hộp HVN): LVN ngày, VAH/VAL hôm nay, VWAP tuần/ngày.
        // HVN kiểu cũ (đỉnh nhọn + nền 90 %), mục tiêu chốt lời sinh từ nó, đỉnh/đáy phiên, naked POC, cụm POC,
        // băng giá trị, LVN tuần đã BỎ (PLAN-VUNG-MANH.md §11–12).
        private List<Zone> FindZones(HistoricalData hd, List<(string lab, int from, int to)> blocks,
                                     double tick, double rowStep, double nowPrice,
                                     double vwapDay = double.NaN, double vwapWeek = double.NaN)
        {
            var zones = new List<Zone>();
            var lvnZones = new List<Zone>();
            int last = hd.Count - 1;
            double atr = ProfileEngine.Atr(hd, last);
            int startBlk = Math.Max(0, blocks.Count - 1 - ZoneLookbackSessions);
            int SideOf(double p) => p > nowPrice ? -1 : p < nowPrice ? 1 : 0;
            double spliceJump = SpliceJump(tick);
            string spliceRoot = ZonePolicy.RootOf(Symbol?.Name);   // NQ, ES… ⇒ luật chỗ nối theo lịch (SPEC §0c.8)

            // ---- LVN NGÀY: profile 24h cuối của các khối phiên đã đóng. Không phải vùng canh lệnh — nơi giá
            //  xuyên nhanh, dùng để đặt SL / biết chỗ không nên kỳ vọng phản ứng. Xét riêng khỏi trần MaxZones.
            _daySpliced = false;
            if (ShowLvn && blocks.Count >= 2)
            {
                SessionProfile lastDone = null;
                for (int i = blocks.Count - 2; i >= startBlk && lastDone == null; i--)
                {
                    var sp = ProfileEngine.BuildProfile(hd, blocks[i].from, blocks[i].to, tick, rowStep, UseVolume, 0, blocks[i].lab);
                    if (sp.Valid) lastDone = sp;
                }
                if (lastDone != null)
                {
                    var dayStart = lastDone.End.AddHours(-24);
                    int dFrom = -1;
                    for (int i = startBlk; i < blocks.Count - 1; i++)
                        if (hd[blocks[i].from, SeekOriginHistory.Begin] is HistoryItemBar bb
                            && bb.TimeLeft >= dayStart) { dFrom = blocks[i].from; break; }
                    if (dFrom >= 0)
                    {
                        int dTo = blocks[blocks.Count - 2].to;
                        int spD = ProfileEngine.LastSpliceIndex(hd, dFrom, dTo, spliceJump, root: spliceRoot);
                        if (spD > dFrom) { dFrom = spD; _daySpliced = true; }
                        var dyRows = ProfileEngine.RowsOver(hd, dFrom, dTo, rowStep, UseVolume);
                        foreach (var (p, ratio) in ProfileEngine.FindLvn(dyRows, tick).Take(MaxLvn))
                        {
                            var (lo, hi) = ProfileEngine.TroughBand(dyRows, tick, p);
                            lvnZones.Add(new Zone { Center = p, Lo = lo, Hi = hi, Type = "lvn", IsMarker = false,
                                Side = SideOf(p), Strength = 30, Label = $"LVN ngày ×{ratio:0.0} (xuyên nhanh)" });
                        }
                    }
                }
            }

            //  v4 (2026-10-23, người học chốt): VAH/VAL = của NGÀY HÔM NAY đang hình thành —
            //  profile từ đầu phiên Á gần nhất tới nến mới nhất (gồm khối đang chạy), KHÔNG
            //  lấy riêng phiên Á/Âu/Mỹ. Chưa đủ TodayVaMinBars nến M30 thì không vẽ. Cắt ở chỗ nối hợp đồng.
            int todayBlk = ZonePolicy.TodayStartBlock(blocks.Select(x => x.lab).ToList());
            if (ShowTodayVa && todayBlk >= 0)
            {
                int tFrom = blocks[todayBlk].from, tTo = blocks[blocks.Count - 1].to;
                int spT = ProfileEngine.LastSpliceIndex(hd, tFrom, tTo, spliceJump, root: spliceRoot);
                if (spT > tFrom) tFrom = spT;
                if (tTo - tFrom + 1 >= ZonePolicy.TodayVaMinBars)
                {
                    var sp = ProfileEngine.BuildProfile(hd, tFrom, tTo, tick, rowStep, UseVolume, 0, "A");
                    if (sp.Valid)
                    {
                        double vs = ZonePolicy.BaseStrength("va_edge");
                        zones.Add(new Zone { Center = sp.Vah, Lo = sp.Vah, Hi = sp.Vah, Type = "va_edge", Side = SideOf(sp.Vah), Strength = vs, Label = "VAH hôm nay" });
                        zones.Add(new Zone { Center = sp.Val, Lo = sp.Val, Hi = sp.Val, Type = "va_edge", Side = SideOf(sp.Val), Strength = vs, Label = "VAL hôm nay" });
                    }
                }
            }
            //  v3: VWAP tuần/ngày = VÙNG CANH duy nhất có bằng chứng. Không gộp với vùng
            //  khác (giữ nguyên giá trị đường VWAP), không chịu trần MaxZones.
            var vwapZones = new List<Zone>();
            if (!double.IsNaN(vwapWeek) && vwapWeek > 0)
                vwapZones.Add(new Zone { Center = vwapWeek, Lo = vwapWeek, Hi = vwapWeek, Type = "vwap_week", Side = SideOf(vwapWeek),
                    Strength = ZonePolicy.BaseStrength("vwap_week"), Label = "VWAP tuần · hạng 1" });
            if (!double.IsNaN(vwapDay) && vwapDay > 0)
                vwapZones.Add(new Zone { Center = vwapDay, Lo = vwapDay, Hi = vwapDay, Type = "vwap_day", Side = SideOf(vwapDay),
                    Strength = ZonePolicy.BaseStrength("vwap_day"), Label = "VWAP ngày · hạng 2" });

            // ---- D2: gộp hợp lưu — dung sai co giãn theo ATR (chỉ còn VAH/VAL hôm nay đi qua đây)
            double mergeTol = Math.Clamp(atr * 0.15, 0.7, 3.0);
            zones = MergeZones(zones, mergeTol);

            // ---- D1/B1: lọc theo TẦM VỚI — bán kính CỐ ĐỊNH theo "giá" (ZoneRadiusPrices = 12 giá vàng ≈ 1 U GC;
            //  trên NQ hẹp — đổi sang U là thay đổi hành vi, làm riêng, §12.2).
            double radius = ZoneRadiusPrices > 0
                ? ZoneRadiusPrices * 10.0 * tick
                : ZoneRangeAtr * Math.Max(atr, tick);
            zones = zones.Where(z => Math.Abs(z.Center - nowPrice) <= radius).ToList();

            // ---- D5: trần số vùng + cân đối 2 phía
            zones = LimitAndBalance(zones, MaxZones);

            zones.AddRange(lvnZones.Where(z => Math.Abs(z.Center - nowPrice) <= radius));
            zones.AddRange(vwapZones);    // v3: VWAP luôn có mặt, không lọc bán kính
            return zones.OrderByDescending(z => z.Strength).ToList();
        }

        // Xếp theo điểm, đảm bảo tối thiểu 2 vùng mỗi phía (nếu có đủ), rồi cắt còn cap.
        private static List<Zone> LimitAndBalance(List<Zone> zones, int cap)
        {
            if (zones.Count <= cap) return zones;
            var above = zones.Where(z => z.Side < 0).OrderByDescending(z => z.Strength).ToList();
            var below = zones.Where(z => z.Side > 0).OrderByDescending(z => z.Strength).ToList();
            var res = new List<Zone>();
            res.AddRange(above.Take(Math.Min(2, above.Count)));
            res.AddRange(below.Take(Math.Min(2, below.Count)));
            var rest = zones.Except(res).OrderByDescending(z => z.Strength);
            foreach (var z in rest)
            {
                if (res.Count >= cap) break;
                res.Add(z);
            }
            return res;
        }

        private List<Zone> MergeZones(List<Zone> zones, double tolDollars)
        {
            var sorted = zones.OrderBy(z => z.Center).ToList();
            var res = new List<Zone>();
            foreach (var z in sorted)
            {
                var near = res.FirstOrDefault(r => Math.Abs(r.Center - z.Center) <= tolDollars && ZonePolicy.CanMerge(r.Type, z.Type));
                if (near != null)
                {
                    near.Lo = Math.Min(near.Lo, z.Lo); near.Hi = Math.Max(near.Hi, z.Hi);
                    near.Center = (near.Lo + near.Hi) / 2;
                    near.Strength = Math.Min(100, Math.Max(near.Strength, z.Strength) + 0.5 * Math.Min(near.Strength, z.Strength) + 8);
                    near.Frames += z.Frames;
                    near.IsMarker = near.IsMarker || z.IsMarker;   // hợp lưu với 1 mốc thật -> vẫn là mốc
                    if (!near.Label.Contains(z.Label.Split(' ')[0])) near.Label += " + " + z.Label;
                }
                else res.Add(z);
            }
            foreach (var z in res)
                if (z.Frames > 1) z.Label += $" (×{z.Frames} khung)";
            return res;
        }

        // ================================================================
        //  RENDER
        // ================================================================
        public override void OnPaintChart(PaintChartEventArgs args)
        {
            base.OnPaintChart(args);
            if (CurrentChart == null || !_vaLoaded) return;
            var win = CurrentChart.Windows[args.WindowIndex];
            if (!win.IsMainWindow) return;

            ZoneRenderState rs; lock (_sync) rs = _render;
            if (rs == null) return;
            var gr = args.Graphics;
            var conv = win.CoordinatesConverter;
            var clip = win.ClientRectangle;

            bool oldLayers = ShowZones && rs.Zones != null;
            if (oldLayers)
            {
                // LVN (lớp nền phụ): dải xám mờ + hai viền chấm, nhãn nhạt — bối cảnh, không phải mốc vào lệnh.
                foreach (var z in rs.Zones.Where(z => z.Type == "lvn").OrderBy(z => z.Strength))
                {
                    Color col = LvnColor;
                    float yLo = (float)conv.GetChartY(z.Lo), yHi = (float)conv.GetChartY(z.Hi);
                    float yTop = Math.Min(yLo, yHi), yBot = Math.Max(yLo, yHi);
                    float ym = (yTop + yBot) / 2;
                    if (yBot < clip.Top || yTop > clip.Bottom) continue;
                    if (yBot - yTop >= 3)
                    {
                        using var fill = new SolidBrush(Color.FromArgb(40, col));
                        gr.FillRectangle(fill, clip.Left, yTop, clip.Width, yBot - yTop);
                        using var edge = new Pen(Color.FromArgb(150, col), 1f) { DashStyle = DashStyle.Dot };
                        gr.DrawLine(edge, clip.Left, yTop, clip.Right, yTop);
                        gr.DrawLine(edge, clip.Left, yBot, clip.Right, yBot);
                    }
                    else
                    {
                        using var pen = new Pen(Color.FromArgb(140, col), 1f) { DashStyle = DashStyle.Dash };
                        gr.DrawLine(pen, clip.Left, ym, clip.Right, ym);
                    }
                    using var f = new Font("Arial", 7, FontStyle.Italic);
                    using var br = new SolidBrush(Color.FromArgb(170, col));
                    gr.DrawString(z.Label, f, br, clip.Right - 190, yTop - 10);
                }
            }
            // VÙNG HỢP LƯU: dải từ lần quay đầu cũ nhất tới mép phải.
            using (var fs = new Font("Arial", 8, FontStyle.Bold))
            {
                if (ShowConfluence && rs.Confluence != null && rs.Confluence.Count > 0)
                {
                    float bw2 = 0;
                    try { bw2 = (float)(CurrentChart.BarsWidth / 2.0); } catch { }
                    ConfluencePainter.Paint(gr, clip, pr => (float)conv.GetChartY(pr), t => (float)conv.GetChartX(t), rs.Confluence,
                                            SupColor, ResColor, fs, bw2);
                }
            }
            if (oldLayers)
            {
                // Lớp MỐC phụ: VAH/VAL hôm nay (đường mảnh), VWAP tuần/ngày (chỉ khi bật "Vẽ đường VWAP").
                foreach (var z in rs.Zones.Where(z => z.IsMarker && z.Type != "strong").OrderBy(z => z.Strength))   // yếu vẽ trước
                {
                    bool isVwap = z.Type == "vwap_week" || z.Type == "vwap_day";
                    if (isVwap && !DrawVwapLines) continue;   // dùng đường VWAP của nền tảng
                    Color col = z.Type == "vwap_week" ? VwapWeekColor
                              : z.Type == "vwap_day" ? VwapDayColor
                              : z.Side > 0 ? SupColor : z.Side < 0 ? ResColor : Color.Gray;
                    float ym = (float)conv.GetChartY(z.Center);
                    if (ym < clip.Top || ym > clip.Bottom) continue;
                    using var pen = new Pen(col, 1.2f);
                    gr.DrawLine(pen, clip.Left, ym, clip.Right, ym);
                    using var f = new Font("Arial", 8, FontStyle.Bold);
                    using var br = new SolidBrush(col);
                    gr.DrawString(z.Label, f, br, clip.Right - 190, ym - 12);
                }
            }
            if (!string.IsNullOrEmpty(rs.Note))
            {
                using var fNote = new Font("Consolas", 7, FontStyle.Regular);
                var sz = gr.MeasureString(rs.Note, fNote);
                using var brNote = new SolidBrush(Color.FromArgb(255, 170, 120));
                gr.DrawString(rs.Note, fNote, brNote, clip.Right - sz.Width - 8, clip.Bottom - sz.Height - 4);   // góc dưới-phải
            }
        }
    }

    internal sealed class Zone
    {
        public double Lo, Hi, Center;
        public string Type = "";
        public int Side;
        public double Strength;
        public string Label = "";
        public int Frames = 1;   // số khung thời gian đồng ý (hợp lưu đa khung) — xem D2
        // true = lớp MỐC (đường mảnh: VWAP, VAH/VAL hôm nay); false = lớp NỀN (dải mờ: LVN, vùng mạnh vẽ riêng).
        public bool IsMarker = true;
    }

    internal sealed class ZoneRenderState
    {
        public List<Zone> Zones;
        public List<HlZone> Confluence;      // vùng hợp lưu đã lọc hiển thị (Confluence.Display) — vẽ bằng ConfluencePainter
        public string Note;  // cảnh báo 1 dòng nhỏ góc dưới-phải (thay cho bảng cũ)
        public double NowPrice;
        public double Tick;
    }
}
