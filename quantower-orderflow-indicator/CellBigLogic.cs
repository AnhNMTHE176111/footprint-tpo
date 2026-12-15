// ============================================================================
//  Ô Bid/Ask lớn (CellBig) + Big Trade — logic THUẦN (không phụ thuộc Quantower) để unit test.
//  Luật MÔ PHỎNG HIỂN THỊ của CORVEN, fit trên chart M5 ngày 18/11/2026 (research/corven_m5_2026-11-18/, rules.py + final_eval.py là bản Python gốc).
//  KHÔNG phải lợi thế đã kiểm định. TẤT CẢ xét THEO TỪNG TICK (không gộp hàng), bóng đặt đúng giá khớp của ô.
//
//  1) CHẤM ĐẶC NHỎ (Dot), xét RIÊNG TỪNG BÊN (chốt 2026-11-19, research/corven_m5_2026-11-18/perside_dots.py): Bid và Ask được xét độc lập tại mọi tick.
//     Mức nền = trung bình, trên 20 nến ĐÃ ĐÓNG trước (cần >= 5 nến), của TRUNG VỊ volume mỗi ô có giao dịch của nến đó (ô volume > 0).
//     Chấm ĐỎ (sell) tại tick p nổ khi bid(p) >= CellDotMedianRatio (2,8) x mức nền VÀ bid(p) lớn hơn hẳn bid của mọi tick khác trong ±CellDotLocalTicks (4) tick
//     cùng nến (tick vắng = 0; bằng nhau không tính là lớn hơn) VÀ bid(p) >= sàn CellBigMinSide (9). Chấm XANH (buy) tương tự với ask. Một tick có thể có cả hai.
//     Luật che (CORVEN vẽ đỏ đè xanh): chấm xanh bị bỏ nếu cùng nến có chấm đỏ cách <= CellDotHideBuyNearSellTicks (6) tick. Danh sách trả về: xanh trước, đỏ sau (đỏ vẽ sau = nằm trên).
//     Chế độ ngưỡng cố định (UseFixedThreshold): giá trị của bên >= max(ngưỡng cố định, sàn), vẫn cần lớn hơn hẳn trong ±4 tick và áp luật che.
//  2) BIG TRADE (vòng tròn mờ) — KHÔNG suy từ volume của ô: đó là MỘT lệnh đơn chủ động rất lớn (MaxOneTradeVolume của mức giá,
//     chỉ feed SỐNG mới cấp; lịch sử lấy từ nhật ký lệnh đơn). "Lệnh cá mập" (2026-11-25): lớn hơn hẳn nhóm 8 lệnh lớn nhất mỗi ngày,
//     tính trên 5 ngày nến gần nhất. Xem BigTradeWhale.
//  Bóng TÍM chỉ còn nghĩa stop hunt, do OrderFlowBubbles.cs tô.
// ============================================================================
using System;
using System.Collections.Generic;

namespace OrderFlowBubbles
{
    /// <summary>Một ô giá có giao dịch của nến. Buy = ask (BuyVolume), Sell = bid (SellVolume).</summary>
    public readonly struct CellLevel
    {
        public readonly long Tick;
        public readonly double Buy, Sell, Vol;
        public readonly int Trades;
        public CellLevel(long tick, double buy, double sell, double vol, int trades) { Tick = tick; Buy = buy; Sell = sell; Vol = vol; Trades = trades; }
    }

    public sealed class CellBigSettings
    {
        public bool DotEnabled = true;
        public double DotMedianRatio = 2.8;   // Dot: bid (hoặc ask) >= số này x trung vị volume mỗi ô của 20 nến trước
        public int DotLocalTicks = 4;         // Dot: bên đang xét phải lớn hơn hẳn cùng bên của mọi tick khác trong ± số tick này
        public int DotHideBuyNearSellTicks = 6; // chấm xanh bị che (bỏ) nếu cùng nến có chấm đỏ cách <= số tick này (< 0 = tắt che)
        public double MinSide = 9;            // sàn tuyệt đối cho giá trị của bên đang xét (Dot)
        public bool FixedMode;                // true: dùng FixedThreshold thay cho các mức nền
        public double FixedThreshold = 10;
        public int MaxPerSide;                // > 0: mỗi phía giữ tối đa số chấm này (lớn nhất trước, bằng nhau lấy tick thấp), áp SAU luật che
    }

    public struct CellMark
    {
        public long Tick;
        public int Tier;        // CellBigLogic.TierDot
        public int Side;        // +1 = chấm xanh buy (xét Ask), -1 = chấm đỏ sell (xét Bid)
        public double Buy, Sell;// Ask và Bid của ô (bên đang xét = Buy nếu Side > 0, Sell nếu Side < 0)
        public double Mult;     // giá trị bên đang xét / trung vị mức nền (0 nếu chế độ cố định)
        public double SizeFrac; // DotSizeFrac
        public double Threshold;// ngưỡng thực đã vượt (2,8 x mức nền, ít nhất sàn; hoặc max(ngưỡng cố định, sàn)) — dùng cho tooltip
    }

    public static class CellBigLogic
    {
        public const int MinHistoryBars = 5;
        public const double DotSizeFrac = 0.45;   // cỡ chấm Dot (tỉ lệ bề ngang nến, kẹp [5,10] px khi vẽ)
        public const int TierNone = 0, TierDot = 2;

        // floor division đúng cho số âm (StopHuntLogic dùng)
        public static long FloorDiv(long a, long b)
        {
            long q = a / b;
            if ((a % b != 0) && ((a < 0) != (b < 0))) q--;
            return q;
        }

        /// <summary>Thống kê một nến cho mức nền: volume TB và TRUNG VỊ mỗi ô có giao dịch (ô volume > 0). false nếu nến rỗng.</summary>
        public static bool BarStats(IEnumerable<CellLevel> levels, out double meanLevelVol, out double medianLevelVol)
        {
            var vols = new List<double>();
            double tot = 0;
            if (levels != null)
                foreach (var l in levels)
                    if (l.Vol > 0) { tot += l.Vol; vols.Add(l.Vol); }
            int n = vols.Count;
            meanLevelVol = n > 0 ? tot / n : 0;
            medianLevelVol = 0;
            if (n > 0)
            {
                vols.Sort();
                medianLevelVol = (n % 2 == 1) ? vols[n / 2] : (vols[n / 2 - 1] + vols[n / 2]) / 2.0;
            }
            return n > 0 && tot > 0;
        }

        /// <summary>Biên độ nến theo tick: tick cao nhất - tick thấp nhất trong các ô có giao dịch (0 nếu rỗng).</summary>
        public static double BarRangeTicks(IEnumerable<CellLevel> levels)
        {
            long lo = long.MaxValue, hi = long.MinValue;
            if (levels != null)
                foreach (var l in levels)
                    if (l.Vol > 0) { if (l.Tick < lo) lo = l.Tick; if (l.Tick > hi) hi = l.Tick; }
            return hi >= lo ? hi - lo : 0;
        }

        /// <summary>
        /// Xét từng ô của một nến, chỉ ra các chấm Dot THEO TỪNG BÊN. medianBaseline = mức nền (trung vị) từ các nến đã đóng trước (hasBaseline false = chưa đủ 5 nến -> chỉ chế độ cố định chạy).
        /// Trả xanh (tick tăng dần) rồi tới đỏ (tick tăng dần): thứ tự vẽ, đỏ nằm trên.
        /// </summary>
        public static List<CellMark> Evaluate(IReadOnlyList<CellLevel> levels, bool hasBaseline, double medianBaseline, CellBigSettings s)
        {
            var res = new List<CellMark>();
            if (levels == null || levels.Count == 0 || s == null) return res;
            var askAt = new Dictionary<long, double>(levels.Count);
            var bidAt = new Dictionary<long, double>(levels.Count);
            var sorted = new List<CellLevel>(levels.Count);
            foreach (var l in levels) if (l.Vol > 0) { askAt[l.Tick] = l.Buy; bidAt[l.Tick] = l.Sell; sorted.Add(l); }
            sorted.Sort((a, b) => a.Tick.CompareTo(b.Tick));

            bool canDot = s.DotEnabled && (s.FixedMode || (hasBaseline && medianBaseline > 0));
            if (!canDot) return res;
            double thr = Math.Max(s.FixedMode ? s.FixedThreshold : s.DotMedianRatio * medianBaseline, s.MinSide);

            var reds = new List<CellMark>();
            var blues = new List<CellMark>();
            foreach (var l in sorted)
            {
                if (l.Sell > 0 && l.Sell >= thr && LocalMax(bidAt, l.Tick, l.Sell, s.DotLocalTicks))
                    reds.Add(Mark(l, -1, l.Sell, medianBaseline, thr, s));
                if (l.Buy > 0 && l.Buy >= thr && LocalMax(askAt, l.Tick, l.Buy, s.DotLocalTicks))
                    blues.Add(Mark(l, 1, l.Buy, medianBaseline, thr, s));   // luật che áp sau, khi đã biết hết chấm đỏ
            }
            if (s.DotHideBuyNearSellTicks >= 0)
                blues.RemoveAll(bm => reds.Exists(rm => Math.Abs(rm.Tick - bm.Tick) <= s.DotHideBuyNearSellTicks));
            if (s.MaxPerSide > 0) { blues = TopPerSide(blues, s.MaxPerSide, true); reds = TopPerSide(reds, s.MaxPerSide, false); }
            res.AddRange(blues);
            res.AddRange(reds);
            return res;
        }

        // giữ n chấm lớn nhất của một phía (bằng nhau: tick thấp trước), trả lại theo tick tăng dần
        static List<CellMark> TopPerSide(List<CellMark> xs, int n, bool buy)
        {
            if (xs.Count <= n) return xs;
            var o = new List<CellMark>(xs);
            o.Sort((a, b) => { int c = (buy ? b.Buy : b.Sell).CompareTo(buy ? a.Buy : a.Sell); return c != 0 ? c : a.Tick.CompareTo(b.Tick); });
            o = o.GetRange(0, n);
            o.Sort((a, b) => a.Tick.CompareTo(b.Tick));
            return o;
        }

        static CellMark Mark(CellLevel l, int dir, double sideVal, double medianBaseline, double thr, CellBigSettings s)
            => new CellMark { Tick = l.Tick, Tier = TierDot, Side = dir, Buy = l.Buy, Sell = l.Sell,
                              Mult = s.FixedMode || medianBaseline <= 0 ? 0 : sideVal / medianBaseline, SizeFrac = DotSizeFrac, Threshold = thr };

        // true khi sd LỚN HƠN HẲN giá trị cùng bên của mọi tick khác trong ±w tick (tick vắng = 0)
        public static bool LocalMax(Dictionary<long, double> side, long tick, double sd, int w)
        {
            for (int o = 1; o <= w; o++)
            {
                if (side.TryGetValue(tick - o, out double a) && a >= sd) return false;
                if (side.TryGetValue(tick + o, out double b) && b >= sd) return false;
            }
            return true;
        }

        // Gộp ô liền kề trong MỘT nến (non-maximum suppression). cells = (chỉ số tick, bên áp đảo).
        // Duyệt theo side giảm dần (hòa -> tick thấp hơn trước, tất định); giữ ô nếu không ô đã giữ nào
        // cách nó <= gapTicks. gapTicks <= 0 = tắt gộp (giữ hết). Trả về CHỈ SỐ trong cells của ô được giữ.
        public static List<int> MergeAdjacent(IList<(long tick, double side)> cells, int gapTicks)
        {
            var kept = new List<int>();
            if (cells == null || cells.Count == 0) return kept;
            if (gapTicks <= 0) { for (int i = 0; i < cells.Count; i++) kept.Add(i); return kept; }
            var order = new List<int>();
            for (int i = 0; i < cells.Count; i++) order.Add(i);
            order.Sort((a, b) =>
            {
                int c = cells[b].side.CompareTo(cells[a].side);
                if (c != 0) return c;
                c = cells[a].tick.CompareTo(cells[b].tick);
                return c != 0 ? c : a.CompareTo(b);
            });
            foreach (int i in order)
            {
                bool clash = false;
                foreach (int j in kept)
                    if (Math.Abs(cells[i].tick - cells[j].tick) <= gapTicks) { clash = true; break; }
                if (!clash) kept.Add(i);
            }
            return kept;
        }
    }

    // Mức nền: trung bình cuốn của N nến ĐÃ ĐÓNG. Người gọi chỉ Add mỗi nến đóng ĐÚNG 1 lần.
    // Ba chuỗi: volume TB mỗi ô có giao dịch (kiệt sức dùng, luôn nMean = 20 nến), TRUNG VỊ volume mỗi ô và BIÊN ĐỘ nến (chấm dùng,
    // nMedian nến — tự co theo khung từ 2026-11-24, xem BaselineWindow). Cần >= 5 nến.
    public sealed class CellBigBaseline
    {
        private readonly int _nMean, _nMed;
        private readonly Queue<double> _mean = new Queue<double>();
        private readonly Queue<double> _median = new Queue<double>();
        private readonly Queue<double> _range = new Queue<double>();
        public CellBigBaseline(int n) : this(n, n) { }
        public CellBigBaseline(int nMean, int nMedian)
        {
            _nMean = Math.Max(CellBigLogic.MinHistoryBars, nMean);
            _nMed = Math.Max(CellBigLogic.MinHistoryBars, nMedian);
        }
        public int Count => _mean.Count;
        public int MedianBars => _nMed;
        public void Add(double barMeanLevelVol, double barMedianLevelVol, double barRangeTicks = 0)
        {
            _mean.Enqueue(barMeanLevelVol); _median.Enqueue(barMedianLevelVol); _range.Enqueue(barRangeTicks);
            while (_mean.Count > _nMean) _mean.Dequeue();
            while (_median.Count > _nMed) { _median.Dequeue(); _range.Dequeue(); }
        }
        /// <summary>Biên độ nến tính theo tick (tick cao nhất - thấp nhất có giao dịch), trung bình nMedian nến trước.</summary>
        public bool TryGetRange(out double avgRangeTicks) => Avg(_range, out avgRangeTicks);
        /// <summary>Volume TB mỗi ô có giao dịch (trung bình nMean = 20 nến trước).</summary>
        public bool TryGet(out double avgLevelVol) => Avg(_mean, out avgLevelVol);
        /// <summary>Trung vị volume mỗi ô có giao dịch, lấy trung bình của nMedian nến trước.</summary>
        public bool TryGetMedian(out double avgMedianLevelVol) => Avg(_median, out avgMedianLevelVol);
        private static bool Avg(Queue<double> q, out double v)
        {
            v = 0;
            if (q.Count < CellBigLogic.MinHistoryBars) return false;
            double s = 0; foreach (var x in q) s += x;
            v = s / q.Count;
            return v > 0;
        }
    }

    // ========================================================================
    //  NGƯỠNG TỰ THÍCH NGHI THEO KHUNG + TÌNH TRẠNG (2026-11-24, research/adaptive_2026-11-24/, Fable đo + đề xuất)
    //  Mọi luật là KHỚP MẬT ĐỘ HIỂN THỊ với chart CORVEN, KHÔNG phải lợi thế đã kiểm định.
    //  Làm tròn: Floor(x + 0,5) (khớp Python), KHÔNG dùng Math.Round (làm tròn về số chẵn).
    // ========================================================================
    public static class BaselineWindow
    {
        public const double DefaultWindowMinutes = 120;
        public static int RoundHalfUp(double x) => (int)Math.Floor(x + 0.5);
        /// <summary>Số nến ĐÃ ĐÓNG làm nền = min(20, max(5, làm tròn(120 phút / phút một nến))): M1 20 · M5 20 · M15 8 · M30 5 · H1 5.
        /// Không phải nến thời gian (minutes &lt;= 0) -> 20. Lý do đo được: 20 nến M30 = 10 giờ nên nền lấy từ phiên trước
        /// (NQ M30 phiên Á 0,09 chấm/nến, phiên Mỹ 3,77).</summary>
        public static int BarsFor(double minutesPerBar, double windowMinutes = DefaultWindowMinutes)
            => minutesPerBar > 0 ? Math.Min(20, Math.Max(5, (int)Math.Floor(windowMinutes / minutesPerBar + 0.5))) : 20;
    }

    // CHẤM — một công thức cho mọi mã, mọi khung (thay bộ số theo mã khi bật):
    //   w = max(4, làm tròn(biên độ TB / 6)); ngưỡng = max(k x B, sàn); che h = max(che tối thiểu, làm tròn(tỉ lệ che x w)).
    //   B (trung vị mỗi ô) và biên độ TB lấy trên N nến trước (BaselineWindow).
    //   Bộ số (đo với sàn của bộ trong research/adaptive_2026-11-24): 0 = Không sót (k 2,0 · che 2) — recall chấm CORVEN GC M1 0,70 (precision 0,85, sàn 5);
    //          1 = Trung gian (k 2,4 · che 2) — recall 0,61 (0,92, sàn 5); 2 = Ít nhiễu (k 2,8 · che max(6; 0,75 x w)) — recall 0,46 (0,98, sàn 9).
    //   SÀN luôn lấy từ ô "Sàn tối thiểu" của người dùng (sửa 2026-11-24: bản trước để bộ số ghi đè sàn thành 5 dù người dùng đặt 9).
    public static class UnifiedDots
    {
        public const double RangePerWindow = 6.0;
        public const int WindowMin = 4;
        public const int PresetNoMiss = 0, PresetMiddle = 1, PresetQuiet = 2;

        public static (double k, double hideRatio, int hideMin) Preset(int preset) => preset switch
        {
            PresetMiddle => (2.4, 0.0, 2),
            PresetQuiet => (2.8, 0.75, 6),
            _ => (2.0, 0.0, 2),
        };

        public static int Window(double avgRangeTicks)
            => avgRangeTicks > 0 ? Math.Max(WindowMin, BaselineWindow.RoundHalfUp(avgRangeTicks / RangePerWindow)) : WindowMin;

        public static int Hide(int w, double hideRatio, int hideMin) => Math.Max(hideMin, BaselineWindow.RoundHalfUp(hideRatio * w));

        /// <summary>Đặt k / cửa sổ / che theo bộ số; sàn = sàn của người dùng (floorEnabled false = bỏ sàn). allLevels: giữ chế độ "nổ mọi mức giá" (w = 0).</summary>
        public static void Apply(CellBigSettings s, int preset, double avgRangeTicks, bool allLevels, bool floorEnabled, double userFloor)
        {
            if (s == null) return;
            var p = Preset(preset);
            int w = Window(avgRangeTicks);
            s.DotMedianRatio = p.k;
            s.MinSide = floorEnabled ? userFloor : 0;
            s.DotLocalTicks = allLevels ? 0 : w;
            s.DotHideBuyNearSellTicks = Hide(w, p.hideRatio, p.hideMin);
        }
    }

    // BIG TRADE "LỆNH CÁ MẬP" (2026-11-25, research/bigtrade_whale_2026-11-25/SPEC.md; bản Python chuẩn từng nến: bw2_ref.py).
    //   MỘT định nghĩa cho cả hai chế độ ngưỡng ("Theo CORVEN" và "Không theo CORVEN"). Tham số là HẰNG SỐ, không có ô chỉnh mật độ.
    //   Hàng đợi n = max(1, làm tròn(5 x 1380 / m)) nến ĐÃ ĐÓNG có số liệu lệnh đơn (m = phút một nến; m <= 0 -> 1), giữ MỌI lệnh đơn > 0.
    //   phút = số nến hàng đợi x m. phút < 1380 (chưa đủ một "ngày nến") -> chưa có ngưỡng, không vẽ vòng nào.
    //   K = max(1, làm tròn(8 x phút / 1380)) (8 lệnh mỗi ngày nến; đủ 5 ngày thì K = 40). Ngưỡng = giá trị lớn thứ K của hàng đợi.
    //   Vòng: lệnh đơn LỚN HƠN HẲN ngưỡng; gộp ô cách nhau <= g = max(2, làm tròn(biên độ TB / 8)) tick; không giới hạn số vòng mỗi nến.
    //   Đây là ĐỊNH NGHĨA HIỂN THỊ "lệnh thật sự lớn", KHÔNG phải lợi thế giao dịch đã kiểm định. Làm tròn Floor(x + 0,5) khớp Python.
    public sealed class BigTradeWhale
    {
        public const int Days = 5, PerDay = 8, DayMinutes = 1380, WarmMinutes = 1380, MergeMin = 2;
        public const double RangePerMerge = 8.0;

        private readonly double _m;
        private readonly int _n, _nRange;
        private readonly Queue<int[]> _bars = new Queue<int[]>();
        private readonly int[] _hist = new int[StatRank.Cap + 1];
        private long _count;
        private readonly Queue<double> _ranges = new Queue<double>();

        /// <summary>minutesPerBar &lt;= 0 (hoặc không phải số) -> 1.</summary>
        public BigTradeWhale(double minutesPerBar)
        {
            _m = minutesPerBar > 0 ? minutesPerBar : 1.0;
            _n = Math.Max(1, BaselineWindow.RoundHalfUp(Days * DayMinutes / _m));
            _nRange = BaselineWindow.BarsFor(_m);
        }

        /// <summary>Phút một nến sau khi quy (m &lt;= 0 -> 1). Dùng cho dấu vân tay / khóa dựng lại.</summary>
        public static double NormMinutes(double minutesPerBar) => minutesPerBar > 0 ? minutesPerBar : 1.0;

        public double MinutesPerBar => _m;
        public int WindowBars => _n;
        public int Count => _bars.Count;
        public long Samples => _count;
        public double Minutes => _bars.Count * _m;

        /// <summary>Hạng K hiện tại (0 khi chưa đủ WarmMinutes phút nến).</summary>
        public int K
        {
            get
            {
                double mn = Minutes;
                if (mn < WarmMinutes) return 0;
                return Math.Max(1, BaselineWindow.RoundHalfUp(PerDay * mn / DayMinutes));
            }
        }

        /// <summary>Ngưỡng cho nến đang xét (chỉ từ nến ĐÃ ĐÓNG trước) = chỉ số lớn thứ K. false = chưa có ngưỡng.</summary>
        public bool TryThreshold(out int thr)
        {
            thr = 0;
            int k = K;
            if (k <= 0 || _count < k) return false;
            long c = 0;
            for (int v = StatRank.Cap; v >= 1; v--)
            {
                c += _hist[v];
                if (c >= k) { thr = v; return true; }
            }
            return false;
        }

        /// <summary>g = max(2, làm tròn(biên độ TB / 8)) khi đã có >= 5 nến và TB > 0; ngược lại 2.</summary>
        public int MergeTicks()
        {
            if (_ranges.Count < 5) return MergeMin;
            double s = 0; foreach (var r in _ranges) s += r;
            double avg = s / _ranges.Count;
            return avg > 0 ? Math.Max(MergeMin, BaselineWindow.RoundHalfUp(avg / RangePerMerge)) : MergeMin;
        }

        /// <summary>Nộp nến vừa đóng (ĐÚNG 1 lần, SAU khi đã xét nến đó): mọi lệnh đơn &gt; 0 + biên độ các ô đó.
        /// Nến không có ô nào lệnh đơn &gt; 0 -> không nộp, không tính là một nến.</summary>
        public void AddClosedBar(IReadOnlyList<(long tick, double mot)> cells)
        {
            if (cells == null) return;
            var vals = new List<int>(); long lo = long.MaxValue, hi = long.MinValue;
            foreach (var c in cells)
                if (c.mot > 0) { vals.Add(StatRank.Index(c.mot)); if (c.tick < lo) lo = c.tick; if (c.tick > hi) hi = c.tick; }
            if (vals.Count == 0) return;
            var arr = vals.ToArray();
            _bars.Enqueue(arr);
            foreach (int v in arr) _hist[v]++;
            _count += arr.Length;
            while (_bars.Count > _n)
            {
                var old = _bars.Dequeue();
                foreach (int v in old) _hist[v]--;
                _count -= old.Length;
            }
            _ranges.Enqueue(hi - lo);
            while (_ranges.Count > _nRange) _ranges.Dequeue();
        }
    }

    // Chọn vòng Big Trade trong MỘT nến (hàm thuần, BigTradeWhale dùng với strict = true).
    public static class BigTradeAdaptive
    {
        /// <summary>Chọn vòng: ô đạt (mot &gt; 0 và &gt;= thr), duyệt mot giảm dần (bằng nhau: tick thấp trước), bỏ ô cách ô đã giữ &lt;= g tick
        /// (g &lt;= 0: không gộp), dừng khi đủ cap vòng (cap &lt;= 0: không giới hạn). Trả CHỈ SỐ trong cells, theo thứ tự giữ.</summary>
        public static List<int> Select(IReadOnlyList<(long tick, double mot)> cells, double thr, int g, int cap) => Select(cells, thr, g, cap, false);

        /// <summary>Như trên; strict = true: ô phải LỚN HƠN HẲN ngưỡng (mot &gt; thr) — Big Trade "lệnh cá mập" dùng cách này.</summary>
        public static List<int> Select(IReadOnlyList<(long tick, double mot)> cells, double thr, int g, int cap, bool strict)
        {
            var kept = new List<int>();
            if (cells == null) return kept;
            var order = new List<int>();
            for (int i = 0; i < cells.Count; i++) if (cells[i].mot > 0 && (strict ? cells[i].mot > thr : cells[i].mot >= thr)) order.Add(i);
            order.Sort((a, b) =>
            {
                int c = cells[b].mot.CompareTo(cells[a].mot);
                if (c != 0) return c;
                c = cells[a].tick.CompareTo(cells[b].tick);
                return c != 0 ? c : a.CompareTo(b);
            });
            foreach (int i in order)
            {
                if (cap > 0 && kept.Count >= cap) break;
                bool clash = false;
                if (g > 0) foreach (int j in kept) if (Math.Abs(cells[i].tick - cells[j].tick) <= g) { clash = true; break; }
                if (!clash) kept.Add(i);
            }
            return kept;
        }
    }

    // BỘ SỐ CHẤM THEO MÃ (2026-11-24, research/nq_calib_2026-11-24/). Bộ mặc định (2,8 / ±4 / che 6) fit trên vàng GC.
    // NQ: nến M5 rộng gấp ~2,7 lần GC tính theo tick (trung vị 104 so với 39 tick) còn volume mỗi ô gần bằng (trung vị 8 so với 7,5),
    // nên giữ bộ GC thì NQ ra 1,61 chấm/nến M5, gần gấp đôi GC (0,84). Bộ Nasdaq 3,5 / ±8 / che 12 cho 0,82 chấm/nến M5 (đỏ 0,51, xanh 0,31;
    // GC 0,53 / 0,31) và 0,47 chấm/nến M1 (GC 0,46). Sàn 9 giữ nguyên. Đây là khớp MẬT ĐỘ hiển thị với GC, không phải lợi thế đã kiểm định.
    // NQ / MNQ NHƯ CHART CORVEN (2026-11-26, research/nq_rows_2026-11-26/): footprint NQ của CORVEN gom 8 tick (2 điểm) một hàng,
    // hàng bắt đầu ở số điểm LẺ (… 26999, 27001, 27003 …). Soi chart Sierra NQ 06/11 14:39–16:00 giờ VN:
    //   · stacked imbalance gom 8 tick, mốc lẻ, 250%, sàn 1: ra 18 vùng, trùng 10/10 vùng CORVEN vẽ (theo từng tick sàn 5: 7 vùng, trùng 0;
    //     gom 4 tick: 61 vùng, trùng 9/10 nhưng thừa rất nhiều).
    //   · chấm: hàng 8 tick, k 1,8 x trung vị mỗi HÀNG (TB 20 nến trước), lớn hơn hẳn hàng kề trên/dưới, không che: trùng 59 / 95 chấm CORVEN,
    //     thừa 13 (bộ co dãn theo từng tick hiện tại: trùng 46, thừa 52). Đoạn nến ngắn 16:12–16:22: theo từng tick 19 chấm, hàng 8 tick 1 chấm.
    public static class NqRows
    {
        public const int RowTicks = 8, RowOffsetTicks = 4;
        public const double DotMedianRatio = 1.8;
        public const int DotLocalRows = 1, DotHide = -1;
        public const double ImbMinVolume = 1;

        /// <summary>Chỉ số hàng của một tick: hàng r gồm tick [r x 8 + 4, r x 8 + 11].</summary>
        public static readonly RowGrid Grid = new RowGrid(RowTicks, RowOffsetTicks);
        public static long RowOf(long tick) => Grid.RowOf(tick);
        public static long RowLowTick(long row) => Grid.RowLowTick(row);

        /// <summary>Gộp các ô theo hàng 8 tick (cộng Buy/Sell/Vol/Trades). Tick của kết quả = CHỈ SỐ HÀNG, tăng dần.</summary>
        public static List<CellLevel> Group(IEnumerable<CellLevel> levels) => Grid.Group(levels);

        public static CellBigSettings DotSettings(bool dotEnabled, double floor) => new CellBigSettings
        {
            DotEnabled = dotEnabled, DotMedianRatio = DotMedianRatio, DotLocalTicks = DotLocalRows, DotHideBuyNearSellTicks = DotHide, MinSide = floor
        };

        /// <summary>Giá vẽ chấm của hàng: tâm hàng, kẹp trong [low, high] của nến.</summary>
        public static double DotPrice(long row, double tick, double low, double high) => Grid.DotPrice(row, tick, low, high);

        /// <summary>Mảng Ask/Bid theo hàng từ hàng loRow tới hiRow (hàng trống = 0) cho stacked imbalance.</summary>
        public static (double[] ask, double[] bid) RowArrays(IReadOnlyList<CellLevel> rows, long loRow, long hiRow) => RowGrid.RowArrays(rows, loRow, hiRow);

        public const string Key = "nqrow-v1:8/4/1.8/1/-1/250/1";
    }

    // ========================================================================
    //  HÀNG GIÁ FOOTPRINT (VAP multiplier của Sierra): hàng r gồm M tick liên tiếp [r x M + Off, r x M + Off + M - 1].
    //  Off = căn hàng của Sierra (gom về bội số GẦN NHẤT của M): Off = làm tròn lên(M / 2) mod M -> M 8: Off 4 (NQ mốc điểm lẻ), M 2: Off 1
    //  (GC x,1–x,2), M 1: Off 0 (từng tick). Khớp hai lưới đã đo trên chart CORVEN (research/nq_rows_2026-11-26, research/exh_2026-11-26).
    // ========================================================================
    public readonly struct RowGrid
    {
        public readonly int M, Off;
        public RowGrid(int m, int off) { M = Math.Max(1, m); Off = ((off % M) + M) % M; }
        /// <summary>Lưới Sierra cho multiplier m: Off = làm tròn lên(m / 2) mod m.</summary>
        public static RowGrid Sierra(int m) { m = Math.Max(1, m); return new RowGrid(m, ((m + 1) / 2) % m); }
        public long RowOf(long tick) => CellBigLogic.FloorDiv(tick - Off, M);
        public long RowLowTick(long row) => row * M + Off;
        public long RowHighTick(long row) => row * M + Off + M - 1;

        /// <summary>Gộp các ô theo hàng (cộng Buy/Sell/Vol/Trades). Tick của kết quả = CHỈ SỐ HÀNG, tăng dần.</summary>
        public List<CellLevel> Group(IEnumerable<CellLevel> levels)
        {
            var acc = new SortedDictionary<long, (double b, double s, double v, int t)>();
            if (levels != null)
                foreach (var l in levels)
                {
                    long r = RowOf(l.Tick);
                    acc.TryGetValue(r, out var a);
                    acc[r] = (a.b + l.Buy, a.s + l.Sell, a.v + l.Vol, a.t + l.Trades);
                }
            var res = new List<CellLevel>(acc.Count);
            foreach (var kv in acc) res.Add(new CellLevel(kv.Key, kv.Value.b, kv.Value.s, kv.Value.v, kv.Value.t));
            return res;
        }

        /// <summary>Giá vẽ của hàng: tâm hàng, kẹp trong [low, high] của nến.</summary>
        public double DotPrice(long row, double tick, double low, double high)
            => Math.Min(high, Math.Max(low, (RowLowTick(row) + (M - 1) / 2.0) * tick));

        /// <summary>Mảng Ask/Bid theo hàng từ hàng loRow tới hiRow (hàng trống = 0) cho stacked imbalance.</summary>
        public static (double[] ask, double[] bid) RowArrays(IReadOnlyList<CellLevel> rows, long loRow, long hiRow)
        {
            int n = (int)(hiRow - loRow + 1);
            var ask = new double[Math.Max(0, n)]; var bid = new double[Math.Max(0, n)];
            foreach (var r in rows) if (r.Tick >= loRow && r.Tick <= hiRow) { ask[r.Tick - loRow] = r.Buy; bid[r.Tick - loRow] = r.Sell; }
            return (ask, bid);
        }
    }

    // ========================================================================
    //  BỘ SỐ CHẾ ĐỘ "THEO CORVEN" TRÊN HÀNG TỰ ĐỘNG (mọi mã, mọi khung). Hằng số — không có ô Settings (người dùng không muốn chỉnh tay).
    //  Số đo + lý do: research/vap_multiplier_2026-11-29/SPEC.md (bản tham chiếu ref_vap.py, parity C# = Python).
    //  · Khoảng số hàng mục tiêu mỗi nến: nến dưới 5 phút (và nến không theo thời gian) 8–16 = mặc định trong file tool của CORVEN;
    //    từ 5 phút trở lên 20–35 = số trên ảnh tool CORVEN đang chạy. Đây là giả thuyết duy nhất khớp cả 4 bằng chứng cũ
    //    (NQ M1 hàng 8 tick, GC M1 và GC M5 hàng 2 tick, ảnh tool 20 -> 14); mốc 5 phút là đoán — hỏi lại CORVEN.
    //  · Chấm: k 1,8 x trung vị volume mỗi HÀNG (TB 20 nến trước), lớn hơn hẳn hàng kề ±1, không che, sàn = ô "Sàn tối thiểu".
    //    Vàng M1 hàng 2 tick: F1 0,83 so với 0,72 của luật từng tick cũ.
    //  · Stacked imbalance: sàn bên áp đảo 3 hợp đồng (NQ ảnh 06/11: sàn 1–3 trùng 10/10 vùng CORVEN, sàn 4 còn 7/10).
    // ========================================================================
    public static class VapRows
    {
        public const double SmallTfMin = 8, SmallTfMax = 16, BigTfMin = 20, BigTfMax = 35, BigTfMinutes = 5;
        public const double DotMedianRatio = 1.8;
        public const int DotLocalRows = 1, DotHide = -1;
        public const double ImbMinVolume = 3;
        /// <summary>2026-11-30: NQ/MNQ quay lại hàng CỐ ĐỊNH 8 tick (chart CORVEN cũ đứng 8 tick cả ngày; tự động khớp kém hơn:
        /// kiệt sức 23/32 so với 28/32, stacked imbalance 8/10 so với 10/10). Mã khác vẫn tự động.</summary>
        public const int NasdaqFixedM = 8;
        /// <summary>2026-12-15: MBT/BTC (Bitcoin futures CME, tick 5 USD) bỏ cố định 1 tick (2026-12-08), quay lại hàng VAP TỰ ĐỘNG như mã khác,
        /// và dùng BỘ CHẤM RIÊNG CO DÃN THEO KHUNG (research/mbt_dots_2026-12-15/tf_scale2.py, MBTZ26 16/11–15/12, sàn 9):
        ///   k = 3,0 (nến dưới 5 phút) / 5,0 (từ 5 phút) x trung vị mỗi hàng; lớn hơn hẳn ±w hàng, w = max(2, làm tròn(biên độ TB 20 nến trước theo hàng / 4));
        ///   che chấm xanh cách chấm đỏ &lt;= w hàng; mỗi nến tối đa 1 chấm mỗi phía (lớn nhất).
        /// Chấm/nến cả tháng: M1 0,34 · M5 0,35 · M15 0,32 (bản 15/12 sáng: 0,43 · 1,08 · 1,00; bản cố định 1 tick: 1,03 · 3,26 · 5,95).
        /// Khớp MẬT ĐỘ hiển thị (M5 sạch như M1), không phải lợi thế đã kiểm định.</summary>
        public const double BitcoinDotK = 3.0, BitcoinDotKBigTf = 5.0, BitcoinRangeRowsPerWindow = 4.0;
        public const int BitcoinDotWindowMin = 2, BitcoinDotMaxPerSide = 1;

        /// <summary>Cửa sổ ±w hàng của MBT: max(2, làm tròn(biên độ TB theo hàng / 4)); chưa có biên độ (0) -> 2.</summary>
        public static int BitcoinWindow(double avgRangeRows)
            => avgRangeRows > 0 ? Math.Max(BitcoinDotWindowMin, BaselineWindow.RoundHalfUp(avgRangeRows / BitcoinRangeRowsPerWindow)) : BitcoinDotWindowMin;

        /// <summary>Số tick mỗi hàng cố định theo mã (0 = tự động): NQ/MNQ 8, mã khác (cả MBT/BTC từ 2026-12-15) tự động.</summary>
        public static int FixedFor(string symbolName)
            => SymbolPreset.IsNasdaq(symbolName) ? NasdaqFixedM : 0;

        /// <summary>Khoảng số hàng mục tiêu theo khung: (8, 16) cho nến dưới 5 phút / không theo thời gian, (20, 35) từ 5 phút.</summary>
        public static (double min, double max) BandFor(double barMinutes)
            => barMinutes >= BigTfMinutes ? (BigTfMin, BigTfMax) : (SmallTfMin, SmallTfMax);

        /// <summary>m hạt giống (chưa đủ 5 nến đóng): NQ/MNQ 8, GC/MGC 2 (như chart CORVEN cũ), mã khác 1.</summary>
        public static int SeedFor(string symbolName)
            => SymbolPreset.IsNasdaq(symbolName) ? 8 : ExhRowGrid.IsGold(symbolName) ? 2 : 1;

        public static VapAutoMultiplier NewAuto(string symbolName, double barMinutes)
        {
            var (tmin, tmax) = BandFor(barMinutes);
            return new VapAutoMultiplier(tmin, tmax, SeedFor(symbolName), barMinutes, FixedFor(symbolName));
        }

        /// <summary>Bộ chấm trên hàng. Mã khác: 1,8 / ±1 / không che. MBT/BTC: co dãn theo khung (xem BitcoinDotK) — barMinutes = phút một nến,
        /// avgRangeRows = biên độ TB 20 nến đóng trước tính theo HÀNG (VapAutoMultiplier.AvgRangeRows). Sàn = ô người dùng.</summary>
        public static CellBigSettings DotSettings(bool dotEnabled, double floor, string symbolName = null, double barMinutes = 0, double avgRangeRows = 0)
        {
            if (SymbolPreset.IsBitcoin(symbolName))
            {
                int w = BitcoinWindow(avgRangeRows);
                return new CellBigSettings
                {
                    DotEnabled = dotEnabled, MinSide = floor, DotMedianRatio = barMinutes >= BigTfMinutes ? BitcoinDotKBigTf : BitcoinDotK,
                    DotLocalTicks = w, DotHideBuyNearSellTicks = w, MaxPerSide = BitcoinDotMaxPerSide
                };
            }
            return new CellBigSettings
            {
                DotEnabled = dotEnabled, MinSide = floor, DotMedianRatio = DotMedianRatio, DotLocalTicks = DotLocalRows, DotHideBuyNearSellTicks = DotHide
            };
        }

        public static string Key(double barMinutes, string symbolName = null)
        {
            int fx = FixedFor(symbolName);
            if (fx > 0)
                return string.Format(System.Globalization.CultureInfo.InvariantCulture, "vaprows-v1:fixed{0}/{1}/{2}/{3}/{4}", fx, DotMedianRatio, DotLocalRows, DotHide, ImbMinVolume);
            var (tmin, tmax) = BandFor(barMinutes);
            if (SymbolPreset.IsBitcoin(symbolName))
                return string.Format(System.Globalization.CultureInfo.InvariantCulture, "vaprows-v1:{0}-{1}/{2}/{3}/{4}/btc-tf:{5}/{6}/{7}/{8}/{9}",
                    tmin, tmax, VapAutoMultiplier.Lookback, VapAutoMultiplier.MinValid, VapAutoMultiplier.AnchorGapMinutes,
                    barMinutes >= BigTfMinutes ? BitcoinDotKBigTf : BitcoinDotK, BitcoinRangeRowsPerWindow, BitcoinDotWindowMin, BitcoinDotMaxPerSide, ImbMinVolume);
            return string.Format(System.Globalization.CultureInfo.InvariantCulture, "vaprows-v1:{0}-{1}/{2}/{3}/{4}/{5}/{6}/{7}/{8}",
                tmin, tmax, VapAutoMultiplier.Lookback, VapAutoMultiplier.MinValid, VapAutoMultiplier.AnchorGapMinutes, DotMedianRatio, DotLocalRows, DotHide, ImbMinVolume);
        }
    }

    // ========================================================================
    //  TỰ CHỌN SỐ TICK MỖI HÀNG (m = VAP multiplier) — làm tự động việc CORVEN làm tay với tool của ông
    //  (corven-original-tool/VAP_Multiplier_Recommendation.cpp). Gọi ForBar KHI MỞ nến (m giữ nguyên suốt đời nến), CloseBar khi nến đóng.
    //  · Đếm hàng như tool (chế độ Round Up): Li = làm tròn lên(high / m) - làm tròn lên(low / m) + 1, TB trên tối đa 50 nến ĐÃ ĐÓNG gần nhất
    //    (mọi nến, kể cả nến chưa có footprint), cần 40 nến hợp lệ (5–39 nến đóng: cần 5; dưới 5 nến: m hạt giống theo mã).
    //  · Đề xuất như tool: TB trong [min, max] -> giữ; ngoài -> làm tròn(m x (TB / điểm giữa)), nắn ±1, chặn >= 1.
    //  · "Chỉnh rồi check lại": lặp đề xuất tới khi giữ (tối đa 16 lần). Đề xuất lặp vòng (vd band 20–35: m 1 -> 2 -> 1) -> giữ m đang dùng
    //    (bỏ giữ thì 23–28% lần đổi là nhấp nháy); không cái nào đang dùng thì lấy cái có TB gần điểm giữa hơn (bằng nhau lấy số lớn hơn).
    //  · Mốc neo: nến mở cách nến trước >= (phút một nến + 30) phút (nghỉ phiên) -> tính lại từ m = 1, để m không phụ thuộc chỗ bắt đầu nạp lịch sử.
    //  Làm tròn Floor(x + 0,5) như Python (không Math.Round). Thuần (không phụ thuộc Quantower) để unit test + parity.
    // ========================================================================
    public sealed class VapAutoMultiplier
    {
        public const int Lookback = 50, MinValid = 40, WarmMin = 5, MaxIter = 16, MCap = 1000000;
        public const double AnchorGapMinutes = 30;
        public readonly double TargetMin, TargetMax, Mid, GapMinutes;
        public readonly int Seed;
        /// <summary>> 0: số tick mỗi hàng cố định (không tự đổi), vẫn đếm số hàng TB để hiện nhãn.</summary>
        public readonly int FixedM;
        public bool IsFixed => FixedM > 0;
        private readonly Queue<(long hi, long lo)> _hl = new Queue<(long, long)>();
        private long _closed;
        private double _prevT = double.NaN;
        private long _lastKey = long.MinValue;

        /// <summary>Số tick mỗi hàng của nến vừa mở (>= 1).</summary>
        public int M { get; private set; }
        /// <summary>Số hàng TB mỗi nến với M trên cửa sổ (0 = chưa đủ nến).</summary>
        public double AvgLevels { get; private set; }
        public long ClosedBars => _closed;

        public VapAutoMultiplier(double targetMin, double targetMax, int seed = 1, double barMinutes = 0, int fixedM = 0)
        {
            TargetMin = targetMin; TargetMax = Math.Max(targetMin, targetMax);
            Mid = (TargetMin + TargetMax) * 0.5;
            FixedM = Math.Max(0, fixedM);
            Seed = FixedM > 0 ? FixedM : Math.Max(1, seed); M = Seed;
            GapMinutes = (barMinutes > 0 ? barMinutes : 0) + AnchorGapMinutes;
        }

        public RowGrid Grid => RowGrid.Sierra(M);

        public static long CeilDiv(long a, long b) => -CellBigLogic.FloorDiv(-a, b);

        /// <summary>Số hàng VAP của một nến (Round Up): làm tròn lên(hi / m) - làm tròn lên(lo / m) + 1.</summary>
        public static long Levels(long hiTick, long loTick, int m) => CeilDiv(hiTick, m) - CeilDiv(loTick, m) + 1;

        /// <summary>Một lần đọc bảng tool: (trạng thái -1 giảm / 0 giữ / +1 tăng, m đề xuất).</summary>
        public static (int status, int suggested) Recommend(double avg, int cur, double tmin, double tmax)
        {
            if (avg >= tmin && avg <= tmax) return (0, cur);
            double mid = (tmin + tmax) * 0.5;
            int est = (int)Math.Floor(cur * (avg / mid) + 0.5);
            if (est < 1) est = 1;
            if (avg > tmax)
            {
                if (est <= cur) est = cur + 1;
                if (est > MCap) est = MCap;
                return (1, est);
            }
            if (est >= cur) est = Math.Max(1, cur - 1);
            return est < cur ? (-1, est) : (0, cur);
        }

        /// <summary>(số hàng TB, số nến hợp lệ) trên cửa sổ, đếm như file .cpp.</summary>
        private (double avg, int n) Avg(int m)
        {
            long s = 0; int n = 0;
            foreach (var (h, l) in _hl)
            {
                if (h < l || (h == 0 && l == 0)) continue;
                long lv = Levels(h, l, m);
                if (lv < 1) continue;
                s += lv; n++;
            }
            return (n > 0 ? (double)s / n : 0.0, n);
        }

        /// <summary>m cho nến có khoá barKey (vd chỉ số nến), mở lúc openMinutes (phút, gốc bất kỳ). Gọi lại cùng khoá -> trả m cũ.</summary>
        public int ForBar(long barKey, double openMinutes)
        {
            if (barKey == _lastKey) return M;
            _lastKey = barKey;
            bool anchor = !double.IsNaN(_prevT) && (openMinutes - _prevT) >= GapMinutes;
            _prevT = openMinutes;
            if (FixedM > 0) { M = FixedM; var (fa, fn) = Avg(M); AvgLevels = fn > 0 ? fa : 0; return M; }
            if (_closed < WarmMin) { M = Seed; AvgLevels = 0; return M; }
            int need = _closed >= MinValid ? MinValid : WarmMin;
            if (Avg(1).n < Math.Min(need, Lookback)) { AvgLevels = 0; return M; }
            M = Settle(anchor ? 1 : M);
            AvgLevels = Avg(M).avg;
            return M;
        }

        /// <summary>Biên độ TB theo HÀNG của n nến đóng gần nhất: TB của (cao - thấp) / M, cộng từ cũ tới mới; dưới 5 nến -> 0.</summary>
        public double AvgRangeRows(int n = 20)
        {
            int cnt = _hl.Count, skip = Math.Max(0, cnt - n), k = 0, used = 0;
            if (cnt - skip < 5) return 0;
            double s = 0;
            foreach (var (h, l) in _hl) { if (k++ < skip) continue; s += (h - l) / (double)M; used++; }
            return s / used;
        }

        /// <summary>Nộp (tick cao, tick thấp) của nến vừa ĐÓNG.</summary>
        public void CloseBar(long hiTick, long loTick)
        {
            _hl.Enqueue((hiTick, loTick)); _closed++;
            while (_hl.Count > Lookback) _hl.Dequeue();
        }

        private int Settle(int m0)
        {
            int m = m0;
            var seen = new Dictionary<int, double>();
            for (int it = 0; it < MaxIter; it++)
            {
                double avg = Avg(m).avg;
                int est = Recommend(avg, m, TargetMin, TargetMax).suggested;
                if (est == m) return m;
                seen[m] = avg;
                if (seen.TryGetValue(est, out double avgEst))
                {
                    if (m0 == m || m0 == est) return m0;
                    double da = Math.Abs(avg - Mid), db = Math.Abs(avgEst - Mid);
                    if (da < db) return m;
                    if (db < da) return est;
                    return Math.Max(m, est);
                }
                m = est;
            }
            return m;
        }
    }

    public static class SymbolPreset
    {
        public const double NqDotMedianRatio = 2.8 * 1.25;   // 3,5
        public const int NqDotLocalTicks = 8;           // cửa sổ tối thiểu (M1, M5)
        public const int NqDotHideBuyNearSellTicks = 12;
        // TỰ NỚI THEO KHUNG (2026-11-24, tf_scale.py): cửa sổ ±w = max(8, làm tròn(biên độ TB 20 nến trước / 14)), che giữ 12.
        // Nến càng rộng (M15, M30, H1…) cửa sổ càng to, nên số chấm mỗi nến bám theo vàng GC cùng khung:
        // chấm/nến NQ (GC): M1 0,47 (0,46) · M5 0,78 (0,84) · M15 1,19 (1,11) · M30 1,67 (1,34) · H1 1,54 (1,54).
        // Cửa sổ cố định 8 thì M15 1,45 · M30 2,40 · H1 2,66 (dày gấp 1,3-1,8 lần GC). Khớp mật độ, không phải lợi thế đã kiểm định.
        public const double NqRangePerWindowTick = 14;
        public static int NqLocalTicksFor(double avgRangeTicks)
            => avgRangeTicks > 0 ? Math.Max(NqDotLocalTicks, (int)Math.Round(avgRangeTicks / NqRangePerWindowTick)) : NqDotLocalTicks;

        /// <summary>true nếu tên mã là NQ hoặc MNQ (vd "/NQZ26:XCME", "NQZ26", "/NQ:XCME", "MNQH27"). Không bắt NQLT, NQMLF…</summary>
        public static bool IsNasdaq(string symbolName)
        {
            if (string.IsNullOrWhiteSpace(symbolName)) return false;
            var s = symbolName.Trim().TrimStart('/').ToUpperInvariant();
            int colon = s.IndexOf(':'); if (colon >= 0) s = s.Substring(0, colon);
            string rest = s.StartsWith("MNQ") ? s.Substring(3) : s.StartsWith("NQ") ? s.Substring(2) : null;
            if (rest == null) return false;
            if (rest.Length == 0) return true;                                        // mã liên tục /NQ, /MNQ
            // phần còn lại phải là mã tháng + năm: 1 chữ tháng (F G H J K M N Q U V X Z) + 1-2 chữ số
            if ("FGHJKMNQUVXZ".IndexOf(rest[0]) < 0) return false;
            string y = rest.Substring(1);
            if (y.Length < 1 || y.Length > 2) return false;
            foreach (char c in y) if (c < '0' || c > '9') return false;
            return true;
        }

        /// <summary>true nếu tên mã là Bitcoin futures CME: MBT hoặc BTC (vd "MBTZ26", "/MBT:XCME", "BTCF27"). Không bắt BTCUSD.</summary>
        public static bool IsBitcoin(string symbolName)
        {
            if (string.IsNullOrWhiteSpace(symbolName)) return false;
            var s = symbolName.Trim().TrimStart('/').ToUpperInvariant();
            int colon = s.IndexOf(':'); if (colon >= 0) s = s.Substring(0, colon);
            string rest = s.StartsWith("MBT") ? s.Substring(3) : s.StartsWith("BTC") ? s.Substring(3) : null;
            if (rest == null) return false;
            if (rest.Length == 0) return true;
            if ("FGHJKMNQUVXZ".IndexOf(rest[0]) < 0) return false;
            string y = rest.Substring(1);
            if (y.Length < 1 || y.Length > 2) return false;
            foreach (char c in y) if (c < '0' || c > '9') return false;
            return true;
        }

        /// <summary>Đổi bộ số chấm sang bộ Nasdaq (giữ sàn, chế độ cố định, cờ bật/tắt). DotLocalTicks = 0 (chế độ nổ mọi mức giá) giữ 0.</summary>
        public static void ApplyNasdaq(CellBigSettings s, double avgRangeTicks = 0)
        {
            if (s == null) return;
            s.DotMedianRatio = NqDotMedianRatio;
            if (s.DotLocalTicks > 0) s.DotLocalTicks = NqLocalTicksFor(avgRangeTicks);
            if (s.DotHideBuyNearSellTicks >= 0) s.DotHideBuyNearSellTicks = NqDotHideBuyNearSellTicks;
        }
    }

    // BIG TRADE: cỡ vòng của một lệnh đơn chủ động lớn tại một mức giá (VolumeAnalysisItem.MaxOneTradeVolume). Ngưỡng: BigTradeWhale.
    public static class BigTradeLogic
    {
        public const double SizeMinFrac = 1.0;    // cỡ ở ngưỡng (x bề ngang nến)
        public const double SizeMaxFrac = 2.5;    // cỡ tối đa
        public const double SizeFullMult = 6.0;   // từ lệnh >= 6 x ngưỡng trở lên = cỡ tối đa

        /// <summary>Cỡ (x bề ngang nến): 1,0 ở ngưỡng, 2,5 từ 6 x ngưỡng trở lên, đường cong căn bậc hai.</summary>
        public static double SizeFrac(double maxOneTrade, double minContracts)
        {
            if (minContracts <= 0) return SizeMinFrac;
            double t = (Math.Sqrt(maxOneTrade / minContracts) - 1.0) / (Math.Sqrt(SizeFullMult) - 1.0);
            t = Math.Min(1.0, Math.Max(0.0, t));
            return SizeMinFrac + (SizeMaxFrac - SizeMinFrac) * t;
        }
    }
}
