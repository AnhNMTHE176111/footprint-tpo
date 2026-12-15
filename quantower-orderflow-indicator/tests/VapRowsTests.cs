// Test cho RowGrid (hàng giá footprint kiểu Sierra) và VapAutoMultiplier (tự chọn số tick mỗi hàng như tool CORVEN
// corven-original-tool/VAP_Multiplier_Recommendation.cpp). Chạy chung trong tests/Program.cs.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using OrderFlowBubbles;

static class VapRowsTests
{
    static int _fail;
    static void Check(bool ok, string name, string detail = "")
    {
        Console.WriteLine((ok ? "  OK   " : "  FAIL ") + name + (detail.Length > 0 ? "  -> " + detail : ""));
        if (!ok) _fail++;
    }

    static void GridTests()
    {
        Console.WriteLine("[Vap-1] Luoi hang Sierra: Off = lam tron len(m/2) mod m");
        Check(RowGrid.Sierra(1).Off == 0 && RowGrid.Sierra(2).Off == 1 && RowGrid.Sierra(8).Off == 4 && RowGrid.Sierra(3).Off == 2 && RowGrid.Sierra(5).Off == 3,
              "m 1/2/8/3/5 -> off 0/1/4/2/3");
        var g8 = RowGrid.Sierra(8);
        for (long t = -40; t <= 40; t++)
            if (g8.RowOf(t) != NqRows.RowOf(t)) { Check(false, "m 8 trung NqRows", t.ToString()); break; }
        Check(true, "m 8 = luoi NqRows cu (8/4) tren -40..40");
        var g2 = RowGrid.Sierra(2);
        // GC tick 0,1: 4000,1 = tick 40001 -> hang [4000,1; 4000,2]
        Check(g2.RowOf(40001) == g2.RowOf(40002) && g2.RowOf(40000) == g2.RowOf(40001) - 1 && g2.RowLowTick(g2.RowOf(40002)) == 40001, "GC m 2: x,1-x,2 cung hang");
        var g1 = RowGrid.Sierra(1);
        Check(g1.RowOf(-7) == -7 && g1.RowOf(12) == 12 && g1.RowLowTick(5) == 5 && g1.RowHighTick(5) == 5, "m 1 = tung tick");
        var g5 = RowGrid.Sierra(5);
        // bội số gần nhất của 5: tick 8..12 -> 10
        Check(g5.RowOf(8) == g5.RowOf(12) && g5.RowOf(7) == g5.RowOf(8) - 1 && g5.RowOf(13) == g5.RowOf(8) + 1 && g5.RowLowTick(g5.RowOf(10)) == 8, "m 5: 8..12 cung hang (quanh 10)");
        Check(g5.RowOf(-2) == g5.RowOf(2) && g5.RowOf(-3) == g5.RowOf(-2) - 1 && g5.RowOf(-7) == g5.RowOf(-3), "so am: -2..2 cung hang (quanh 0), -7..-3 hang duoi");
        var grp = g2.Group(new[] { new CellLevel(40001, 3, 1, 4, 2), new CellLevel(40002, 2, 4, 6, 3), new CellLevel(40003, 5, 0, 5, 1) });
        Check(grp.Count == 2 && grp[0].Buy == 5 && grp[0].Sell == 5 && grp[0].Vol == 10 && grp[0].Trades == 5 && grp[1].Vol == 5, "gop theo hang cong Ask/Bid/Vol/so lenh");
        Check(Math.Abs(g2.DotPrice(g2.RowOf(40001), 0.1, 3990, 4010) - 4000.15) < 1e-9, "tam hang GC m 2 = 4000,15");
        Check(g1.DotPrice(40001, 0.1, 3990, 4010) == 40001 * 0.1, "m 1: ve dung gia");
    }

    static void RecommendTests()
    {
        Console.WriteLine("[Vap-2] De xuat giong tool CORVEN");
        // ảnh chụp tool CORVEN: Current 20, Avg 19,6, Target 20-35 -> Suggested 14, Decrease
        var r = VapAutoMultiplier.Recommend(19.6, 20, 20, 35);
        Check(r.status == -1 && r.suggested == 14, "anh CORVEN: 20 / 19,6 / 20-35 -> 14 giam", $"{r.status}/{r.suggested}");
        Check(VapAutoMultiplier.Recommend(27, 20, 20, 35) == (0, 20), "trong khoang -> giu");
        Check(VapAutoMultiplier.Recommend(20, 20, 20, 35) == (0, 20) && VapAutoMultiplier.Recommend(35, 20, 20, 35) == (0, 20), "bien khoang tinh la trong");
        Check(VapAutoMultiplier.Recommend(36, 20, 20, 35) == (1, 26), "36 -> lam tron(20 x 36 / 27,5) = 26 tang");
        Check(VapAutoMultiplier.Recommend(35.5, 1, 20, 35) == (1, 2), "m 1, 35,5 -> lam tron 1,29 = 1 -> nan len 2");
        Check(VapAutoMultiplier.Recommend(19.9, 1, 20, 35) == (0, 1), "m 1 thieu hang -> khong giam duoc, giu");
        Check(VapAutoMultiplier.Recommend(19.0, 2, 20, 35) == (-1, 1), "m 2, 19 -> lam tron 1,38 = 1 giam");
        Check(VapAutoMultiplier.Recommend(19.9, 3, 20, 35) == (-1, 2), "m 3, 19,9 -> lam tron 2,17 = 2 giam");
        Check(VapAutoMultiplier.Recommend(7.5, 8, 8, 16) == (-1, 5), "8-16: m 8, 7,5 -> lam tron 5");
        Check(VapAutoMultiplier.Recommend(16.5, 4, 8, 16) == (1, 6), "8-16: m 4, 16,5 -> lam tron 5,5 = 6");
        Check(VapAutoMultiplier.Recommend(12.5, 4, 8, 16) == (0, 4), "8-16: 12,5 giu");

        Console.WriteLine("[Vap-3] Dem so hang (Round Up)");
        Check(VapAutoMultiplier.Levels(102, 101, 2) == 1, "tai lieu SC: tick 1, m 2 -> 101 va 102 cung hang");
        Check(VapAutoMultiplier.Levels(103, 101, 2) == 2 && VapAutoMultiplier.Levels(100, 100, 2) == 1 && VapAutoMultiplier.Levels(10, 0, 1) == 11, "dem hang dung");
        // hàng k = (8(k-1), 8k]: hàng 0 = -7..0, hàng -1 = -15..-8
        Check(VapAutoMultiplier.Levels(0, -7, 8) == 1 && VapAutoMultiplier.Levels(-1, -8, 8) == 2 && VapAutoMultiplier.Levels(-8, -15, 8) == 1, "so am: lam tron len dung");
    }

    static void StateTests()
    {
        Console.WriteLine("[Vap-4] Trang thai theo tung nen (ForBar khi mo, CloseBar khi dong)");
        var v = new VapAutoMultiplier(20, 35, 2, 1);
        int k = 0; double t = 0;
        int Open() => v.ForBar(k, t);
        void Close(long hi, long lo) { v.CloseBar(hi, lo); k++; t += 1; }
        Check(Open() == 2 && v.AvgLevels == 0, "chua co nen dong -> m hat giong 2");
        bool seedOk = true;
        for (int i = 0; i < 4; i++) { Close(1100, 1000); if (Open() != 2) seedOk = false; }
        Check(seedOk, "1-4 nen dong (< 5) -> van hat giong");
        Close(1100, 1000);
        int m5 = Open();
        Check(m5 == 4 && v.AvgLevels >= 20 && v.AvgLevels <= 35, "du 5 nen: 51 hang (m 2) -> 4 (26 hang)", $"m {m5} avg {v.AvgLevels}");
        Check(v.ForBar(k, t) == 4, "goi lai cung nen -> tra so cu");
        for (int i = 0; i < 60; i++) { Close(1100, 1000); Open(); }
        Check(v.M == 4, "bien do khong doi -> khong doi m");
        for (int i = 0; i < 60; i++) { Close(1300, 1000); Open(); }
        Check(v.M > 4 && v.AvgLevels >= 20 && v.AvgLevels <= 35, "bien do x3 -> m tang, TB vao khoang", $"m {v.M} avg {v.AvgLevels:0.0}");

        Console.WriteLine("[Vap-5] Lap vong + moc neo");
        // band 20-35, biên độ 35 tick: m 1 -> 36 hàng (tăng -> 2), m 2 -> 19 hàng (giảm -> 1) -> lặp vòng, giữ m đang dùng
        var w = new VapAutoMultiplier(20, 35, 1, 1);
        int kk = 0; for (int i = 0; i < 50; i++) { w.ForBar(kk, kk); w.CloseBar(35, 0); kk++; }
        Check(w.ForBar(kk, kk) == 1, "lap vong 1 <-> 2, dang o 1 -> giu 1", w.M.ToString());
        var w2 = new VapAutoMultiplier(20, 35, 2, 1);
        kk = 0; for (int i = 0; i < 50; i++) { w2.ForBar(kk, kk); w2.CloseBar(35, 0); kk++; }
        Check(w2.ForBar(kk, kk) == 2, "lap vong, dang o 2 -> giu 2", w2.M.ToString());
        // mốc neo: nghỉ >= 1 + 30 phút -> tính lại từ m 1 (band 8-16, biên độ 20 tick: m 1 = 21 hàng -> 2 = 11 hàng)
        var a = new VapAutoMultiplier(8, 16, 1, 1);
        for (int i = 0; i < 50; i++) { a.ForBar(i, i); a.CloseBar(20, 0); }
        int before = a.ForBar(50, 50);
        a.CloseBar(20, 0);
        int after = a.ForBar(51, 51 + 31);
        Check(before == 2 && after == 2, "sau moc neo tinh lai tu 1 van ra 2", $"{before}/{after}");
        // mốc neo bỏ được m "kẹt" do lặp vòng: w (đang giữ 1) sau nghỉ phiên tính lại từ 1 -> vẫn 1; w2 (giữ 2) sau nghỉ -> về 1
        w2.CloseBar(35, 0);
        Check(w2.ForBar(kk + 1, kk + 100) == 1, "w2 sau moc neo -> tinh lai tu 1 -> 1 (khong phu thuoc diem bat dau)");
        Check(new VapAutoMultiplier(8, 16, 1, 5).GapMinutes == 35 && new VapAutoMultiplier(8, 16, 1, 0).GapMinutes == 30, "khoang trong moc neo = phut 1 nen + 30");
        // nến không hợp lệ (high < low) không tính: 4 nến hợp lệ + 10 nến hỏng -> chưa đủ 5 nến hợp lệ -> giữ hạt giống
        var bad = new VapAutoMultiplier(8, 16, 3, 1);
        for (int i = 0; i < 4; i++) { bad.ForBar(i, i); bad.CloseBar(100, 0); }
        for (int i = 4; i < 14; i++) { bad.ForBar(i, i); bad.CloseBar(0, 10); }
        Check(bad.ForBar(14, 14) == 3 && bad.AvgLevels == 0, "nen khong hop le khong tinh -> chua du nen, giu hat giong");

        Console.WriteLine("[Vap-6] Band + hat giong theo ma");
        Check(VapRows.BandFor(1) == (8, 16) && VapRows.BandFor(4.99) == (8, 16) && VapRows.BandFor(5) == (20, 35) && VapRows.BandFor(60) == (20, 35) && VapRows.BandFor(0) == (8, 16),
              "M1 8-16, tu M5 20-35, nen khong theo thoi gian 8-16");
        Check(VapRows.SeedFor("NQZ26") == 8 && VapRows.SeedFor("/MNQ:XCME") == 8 && VapRows.SeedFor("GCZ26") == 2 && VapRows.SeedFor("MGCG27") == 2 && VapRows.SeedFor("ESZ26") == 1 && VapRows.SeedFor(null) == 1,
              "hat giong NQ 8, GC 2, khac 1");

        Console.WriteLine("[Vap-8] NQ co dinh 8 tick, ma khac tu dong");
        Check(VapRows.FixedFor("NQZ26") == 8 && VapRows.FixedFor("/MNQ:XCME") == 8 && VapRows.FixedFor("GCZ26") == 0 && VapRows.FixedFor("ESZ26") == 0 && VapRows.FixedFor(null) == 0,
              "FixedFor: NQ/MNQ 8, ma khac 0");
        var nq = VapRows.NewAuto("NQZ26", 1);
        bool allEight = nq.IsFixed && nq.Grid.M == 8 && nq.Grid.Off == 4;
        for (int i = 0; i < 300; i++)
        {
            long amp = i < 150 ? 4 : 400;          // bien do nho roi rat lon: tu dong se doi m, co dinh thi khong
            allEight &= nq.ForBar(i, i) == 8;
            nq.CloseBar(10000 + amp, 10000);
        }
        Check(allEight && nq.AvgLevels > 16, "NQ: m luon 8 du bien do doi (luoi 8, lech 4), van dem so hang TB", $"avg {nq.AvgLevels:0.0}");
        var es = VapRows.NewAuto("ESZ26", 1);
        for (int i = 0; i < 60; i++) { es.ForBar(i, i); es.CloseBar(10400, 10000); }
        Check(!es.IsFixed && es.ForBar(60, 60) > 8, "ma khac van tu dong (bien do 400 tick -> m tang)", $"m {es.M}");
        Check(VapRows.Key(1, "NQZ26") == "vaprows-v1:fixed8/1.8/1/-1/3" && VapRows.Key(5, "NQZ26") == "vaprows-v1:fixed8/1.8/1/-1/3"
              && VapRows.Key(1, "GCZ26") == VapRows.Key(1) && VapRows.Key(1).StartsWith("vaprows-v1:8-16/"),
              "dau van tay: NQ fixed8, ma khac giu band", VapRows.Key(1, "NQZ26"));

        Console.WriteLine("[Vap-9] MBT/BTC: hang VAP tu dong + bo cham rieng (2026-12-15)");
        foreach (var n in new[] { "MBTZ26", "/MBT:XCME", "/MBTZ26:XCME", "BTCF27", "/BTC:XCME", "mbtz6" })
            Check(SymbolPreset.IsBitcoin(n) && VapRows.FixedFor(n) == 0, "la Bitcoin CME, hang tu dong: " + n);
        foreach (var n in new[] { "BTCUSD", "BTCUSDT", "MBTX", "NQZ26", "GCZ26", null, "" })
            Check(!SymbolPreset.IsBitcoin(n), "khong phai Bitcoin CME: " + (n ?? "null"));
        var mbt = VapRows.NewAuto("MBTZ26", 1);
        for (int i = 0; i < 60; i++) { mbt.ForBar(i, i); mbt.CloseBar(10400, 10000); }
        Check(!mbt.IsFixed && mbt.ForBar(60, 60) > 8, "MBT: bien do 400 tick -> m tu tang", $"m {mbt.M}");
        var bs = VapRows.DotSettings(true, 9, "/MBTZ26:XCME");
        Check(bs.DotMedianRatio == 3.0 && bs.DotLocalTicks == 2 && bs.DotHideBuyNearSellTicks == 2 && bs.MinSide == 9, "MBT: bo cham 3,0 / +-2 hang / che 2, san nguoi dung");
        var gs = VapRows.DotSettings(true, 9, "GCZ26");
        Check(gs.DotMedianRatio == 1.8 && gs.DotLocalTicks == 1 && gs.DotHideBuyNearSellTicks == -1, "GC: bo cham chung giu nguyen");
        // hang 0..4: bid 10, 0, 12 -> MBT (+-2) chi giu hang 2; bo chung (+-1) giu ca hang 0 va 2
        var lv = new List<CellLevel> { new CellLevel(0, 0, 10, 10, 1), new CellLevel(1, 0, 1, 1, 1), new CellLevel(2, 0, 12, 12, 1), new CellLevel(3, 0, 1, 1, 1) };
        var mm = CellBigLogic.Evaluate(lv, true, 3, VapRows.DotSettings(true, 0, "MBTZ26"));
        var mg = CellBigLogic.Evaluate(lv, true, 3, VapRows.DotSettings(true, 0, "GCZ26"));
        Check(mm.Count == 1 && mm[0].Tick == 2 && mg.Count == 2, "MBT cua so +-2 hang bo cham phu", $"MBT {mm.Count} GC {mg.Count}");
        // che: xanh hang 5 cach do hang 3 la 2 hang -> MBT bo xanh
        var lv2 = new List<CellLevel> { new CellLevel(3, 0, 20, 20, 1), new CellLevel(5, 20, 0, 20, 1) };
        var m2 = CellBigLogic.Evaluate(lv2, true, 3, VapRows.DotSettings(true, 0, "MBTZ26"));
        Check(m2.Count == 1 && m2[0].Side < 0, "MBT che cham xanh cach cham do <= 2 hang");
        Check(VapRows.Key(1, "MBTZ26") != VapRows.Key(1, "GCZ26") && VapRows.Key(1, "MBTZ26").Contains("btc-tf:3/") && VapRows.Key(5, "MBTZ26").Contains("btc-tf:5/")
              && VapRows.Key(1, "GCZ26") == VapRows.Key(1), "dau van tay MBT theo khung, ma khac giu", VapRows.Key(5, "MBTZ26"));
        // co dan theo khung: M1 k 3, M5 k 5; w = max(2, lam tron(bien do hang / 4)); che = w; toi da 1 cham moi phia
        var b1 = VapRows.DotSettings(true, 9, "MBTZ26", 1, 30); var b5 = VapRows.DotSettings(true, 9, "MBTZ26", 5, 30);
        Check(b1.DotMedianRatio == 3.0 && b5.DotMedianRatio == 5.0 && b5.DotLocalTicks == 8 && b5.DotHideBuyNearSellTicks == 8 && b5.MaxPerSide == 1
              && VapRows.DotSettings(true, 9, "MBTZ26", 5, 6).DotLocalTicks == 2 && VapRows.DotSettings(true, 9, "MBTZ26", 5, 10).DotLocalTicks == 3,
              "MBT: k 3/5 theo khung, w theo bien do (30 -> 8, 6 -> 2, 10 -> 3)");
        // toi da 1 cham moi phia: 3 dinh bid tach xa -> giu dinh lon nhat
        var lv3 = new List<CellLevel> { new CellLevel(0, 0, 20, 20, 1), new CellLevel(10, 0, 30, 30, 1), new CellLevel(20, 0, 25, 25, 1), new CellLevel(30, 15, 0, 15, 1) };
        var m3 = CellBigLogic.Evaluate(lv3, true, 2, VapRows.DotSettings(true, 0, "MBTZ26", 5, 8));
        var g3 = CellBigLogic.Evaluate(lv3, true, 2, VapRows.DotSettings(true, 0, "GCZ26"));
        Check(m3.Count == 2 && m3.Exists(x => x.Side < 0 && x.Tick == 10) && m3.Exists(x => x.Side > 0 && x.Tick == 30) && g3.Count == 4,
              "MBT toi da 1 cham moi phia (giu lon nhat)", $"MBT {m3.Count} GC {g3.Count}");
        var mv = VapRows.NewAuto("MBTZ26", 5);
        for (int i = 0; i < 10; i++) { mv.ForBar(i, i * 5); mv.CloseBar(10000 + 10 * (i + 1), 10000); }
        mv.ForBar(10, 50);
        Check(Math.Abs(mv.AvgRangeRows() - 55.0 / mv.M) < 1e-9 && VapRows.NewAuto("MBTZ26", 5).AvgRangeRows() == 0, "AvgRangeRows: TB (cao-thap)/m, chua du 5 nen = 0", $"{mv.AvgRangeRows()} m {mv.M}");
    }

    static string RepoRoot()
    {
        var d = new DirectoryInfo(AppContext.BaseDirectory);
        while (d != null && !Directory.Exists(Path.Combine(d.FullName, "data-export"))) d = d.Parent;
        return d?.FullName;
    }

    // Parity với Python ref_vap.py: chuỗi m (và số hàng TB) từng nến trên file golden của research/vap_multiplier_2026-11-29.
    static void GoldenParity()
    {
        Console.WriteLine("[Vap-7] Parity C# = Python (chuoi m tung nen)");
        string root = RepoRoot();
        if (root == null) { Console.WriteLine("  (bo qua: khong thay data-export)"); return; }
        string fp = Path.Combine(root, "data-export", "data-footprint"), gd = Path.Combine(root, "quantower-orderflow-indicator", "research", "vap_multiplier_2026-11-29", "golden");
        var cases = new (string gold, string bars, double tick, string sym, double minutes, double tmin, double tmax, string from, string to)[]
        {
            ("m_NQ_M1_1104-1106.csv", "fp_NQZ26_XCME_Time_20260826-20261124_90d_bars.csv", 0.25, "NQZ26", 1.0, 8, 16, "2026-11-04 00:00", "2026-11-06 23:59"),
            ("m_NQ_M1_1104-1106_band20-35.csv", "fp_NQZ26_XCME_Time_20260826-20261124_90d_bars.csv", 0.25, "NQZ26", 1.0, 20, 35, "2026-11-04 00:00", "2026-11-06 23:59"),
            ("m_GC_M1_1104-1106.csv", "fp_GCZ26_XCEC_Time_20260811-20261109_90d_bars.csv", 0.1, "GCZ26", 1.0, 0, 0, "2026-11-04 00:00", "2026-11-06 23:59"),
            ("m_GC_M5_1108-1118.csv", "fp_GCZ26_XCEC_Time_20261108-20261118_9d16h_bars.csv", 0.1, "GCZ26", 5.0, 0, 0, null, null),
            ("m_MBT_M1_1209-1211.csv", "fp_MBTZ26_XCME_Time_20261115-20261215_30d11h_bars.csv", 5.0, "MBTZ26", 1.0, 0, 0, "2026-12-09 00:00", "2026-12-11 23:59"),
            ("m_MBT_M1as5_1209-1211.csv", "fp_MBTZ26_XCME_Time_20261115-20261215_30d11h_bars.csv", 5.0, "MBTZ26", 5.0, 0, 0, "2026-12-09 00:00", "2026-12-11 23:59"),
        };
        foreach (var cs in cases)
        {
            string gp = Path.Combine(gd, cs.gold), bp = Path.Combine(fp, cs.bars);
            if (!File.Exists(gp) || !File.Exists(bp)) { Console.WriteLine("  (bo qua " + cs.gold + ": thieu file)"); continue; }
            var v = cs.tmin > 0 ? new VapAutoMultiplier(cs.tmin, cs.tmax, VapRows.SeedFor(cs.sym), cs.minutes) : VapRows.NewAuto(cs.sym, cs.minutes);
            var want = File.ReadAllLines(gp).Skip(1).Where(l => l.Length > 0).Select(l => l.Split(',')).ToList();
            var lines = File.ReadLines(bp).ToList();
            var head = lines[0].Split(',');
            int it = Array.IndexOf(head, "datetime"), ih = Array.IndexOf(head, "high"), il = Array.IndexOf(head, "low");
            var bars = new List<(string t, double tm, long hi, long lo)>();
            foreach (var l in lines.Skip(1))
            {
                var c = l.Split(',');
                string tt = c[it];
                if ((cs.from != null && string.CompareOrdinal(tt, cs.from) < 0) || (cs.to != null && string.CompareOrdinal(tt, cs.to) > 0)) continue;
                var dt = DateTime.ParseExact(tt.Substring(0, 19), "yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture);
                bars.Add((tt, (dt - new DateTime(1970, 1, 1)).TotalMinutes,
                          (long)Math.Round(double.Parse(c[ih], CultureInfo.InvariantCulture) / cs.tick), (long)Math.Round(double.Parse(c[il], CultureInfo.InvariantCulture) / cs.tick)));
            }
            bars.Sort((x, y) => x.tm.CompareTo(y.tm));
            int diffM = 0, diffAvg = 0, changes = 0, prev = -1; string first = "";
            for (int i = 0; i < bars.Count && i < want.Count; i++)
            {
                int m = v.ForBar(i, bars[i].tm);
                if (prev >= 0 && m != prev) changes++;
                prev = m;
                int wm = int.Parse(want[i][1], CultureInfo.InvariantCulture);
                if (m != wm || want[i][0] != bars[i].t.Substring(0, 16)) { diffM++; if (first.Length == 0) first = $"{bars[i].t}: C# {m} Python {wm} ({want[i][0]})"; }
                double wa = want[i].Length > 2 && want[i][2].Length > 0 ? double.Parse(want[i][2], CultureInfo.InvariantCulture) : 0;
                if (Math.Abs(wa - v.AvgLevels) > 1e-8) { diffAvg++; if (first.Length == 0) first = $"{bars[i].t}: TB C# {v.AvgLevels} Python {wa}"; }
                v.CloseBar(bars[i].hi, bars[i].lo);
            }
            Check(diffM == 0 && diffAvg == 0 && bars.Count == want.Count, $"{cs.gold}: {bars.Count} nen, {changes} lan doi m, lech m {diffM}, lech TB {diffAvg}", first);
        }
    }

    public static int Run()
    {
        GridTests();
        RecommendTests();
        StateTests();
        GoldenParity();
        Console.WriteLine(_fail == 0 ? "[Vap] TAT CA PASS" : $"[Vap] {_fail} FAIL");
        return _fail;
    }
}
