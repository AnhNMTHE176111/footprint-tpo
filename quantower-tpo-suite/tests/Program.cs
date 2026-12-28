// Test CHAY THAT tren Linux cho ProfileEngine — bien dich chinh file nguon dang
// dung de build DLL (../ProfileEngine.cs), khong phai ban sao. Chay:
//   dotnet run --project quantower-tpo-suite/tests
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using TpoSuite;

static partial class Tests
{
    static int _fail;

    static void Check(bool ok, string name, string detail = "")
    {
        Console.WriteLine((ok ? "  OK   " : "  FAIL ") + name + (detail.Length > 0 ? "  -> " + detail : ""));
        if (!ok) _fail++;
    }

    // ---- 1. ca dung tay: kiem tung luat mot ------------------------------
    static void UnitCases()
    {
        Console.WriteLine("[1] Cac ca dung tay cho LastSpliceIndex");
        var t0 = new DateTime(2026, 1, 1, 0, 0, 0);

        // khong co khoang nghi nao -> khong co cho noi
        var times = new List<DateTime>(); var op = new List<double>(); var cl = new List<double>();
        for (int i = 0; i < 10; i++) { times.Add(t0.AddMinutes(30 * i)); op.Add(100); cl.Add(100); }
        Check(ProfileEngine.LastSpliceIndex(times, op, cl, 0, 9, 20) == -1,
              "day lien tuc, khong nghi -> -1");

        // nghi 90 phut (nen M30 qua gio nghi CME) + nhay 60 -> bat duoc
        times[5] = times[4].AddMinutes(90);
        for (int i = 5; i < 10; i++) { times[i] = times[4].AddMinutes(90 + 30 * (i - 5)); op[i] = 160; cl[i] = 160; }
        Check(ProfileEngine.LastSpliceIndex(times, op, cl, 0, 9, 20) == 5,
              "nghi 90 phut + nhay 60 gia -> tra chi so 5");

        // cung the nhung nhay chi 8 gia -> duoi nguong, bo qua
        var op2 = new List<double>(op); var cl2 = new List<double>(cl);
        for (int i = 5; i < 10; i++) { op2[i] = 108; cl2[i] = 108; }
        Check(ProfileEngine.LastSpliceIndex(times, op2, cl2, 0, 9, 20) == -1,
              "nhay 8 gia (duoi nguong 20) -> -1");

        // nghi CUOI TUAN 46h + nhay 60 -> PHAI bo qua (khong phai cho noi)
        var tw = new List<DateTime>(times);
        for (int i = 5; i < 10; i++) tw[i] = tw[4].AddMinutes(46 * 60 + 30 * (i - 5));
        Check(ProfileEngine.LastSpliceIndex(tw, op, cl, 0, 9, 20) == -1,
              "nghi cuoi tuan 46h + nhay 60 gia -> -1 (khong cat nham)");

        // hai cho noi -> tra cai GAN NHAT (chi so lon hon)
        var t3 = new List<DateTime>(); var o3 = new List<double>(); var c3 = new List<double>();
        double px = 100;
        for (int i = 0; i < 12; i++)
        {
            var tt = t0.AddMinutes(30 * i);
            if (i == 3 || i == 8) { tt = tt.AddMinutes(60); px += 50; }
            t3.Add(tt); o3.Add(px); c3.Add(px);
        }
        // dung lai moc thoi gian cho dung (cong don do tre)
        for (int i = 1; i < 12; i++)
            if (t3[i] <= t3[i - 1]) t3[i] = t3[i - 1].AddMinutes(30);
        Check(ProfileEngine.LastSpliceIndex(t3, o3, c3, 0, 11, 20) == 8,
              "hai cho noi -> tra cai gan nhat (8)");

        // gioi han [from..to] phai duoc ton trong
        Check(ProfileEngine.LastSpliceIndex(t3, o3, c3, 0, 6, 20) == 3,
              "gioi han to=6 -> chi thay cho noi o 3");
        Check(ProfileEngine.LastSpliceIndex(t3, o3, c3, 9, 11, 20) == -1,
              "gioi han from=9 -> khong con cho noi nao");

        // dau vao rong / nguong 0 (tat chuc nang) -> -1, khong duoc nem loi
        Check(ProfileEngine.LastSpliceIndex(t3, o3, c3, 0, 11, 0) == -1, "nguong 0 (tat) -> -1");
        Check(ProfileEngine.LastSpliceIndex(null, null, null, 0, 5, 20) == -1, "dau vao null -> -1");
        Check(ProfileEngine.LastSpliceIndex(new List<DateTime>(), new List<double>(),
              new List<double>(), 0, 5, 20) == -1, "danh sach rong -> -1");
    }

    // ---- 1b. ZonePolicy: loai vung nao duoc ve (v3, 2026-10-17) --------
    static void ZonePolicyCases()
    {
        var def = new ZoneFilter();
        Check(!ZonePolicy.KeepType("priorhl", def), "mac dinh BO dinh/day phien");
        Check(!ZonePolicy.KeepType("naked_poc", def), "mac dinh BO naked POC phien");
        Check(!ZonePolicy.KeepType("poc_cluster", def) && !ZonePolicy.KeepType("value_band", def), "mac dinh BO cum POC + bang gia tri");
        Check(!ZonePolicy.KeepType("lvn_week", def), "mac dinh BO LVN tuan");
        foreach (var t in new[] { "vwap_week", "vwap_day", "va_edge", "hvn_box", "lvn" })
            Check(ZonePolicy.KeepType(t, def), "mac dinh GIU " + t);
        var on = new ZoneFilter { SessionHighLow = true, NakedPoc = true, PocClusters = true, WeekLvn = true };
        Check(ZonePolicy.KeepType("priorhl", on) && ZonePolicy.KeepType("naked_poc", on)
              && ZonePolicy.KeepType("value_band", on) && ZonePolicy.KeepType("lvn_week", on), "bat lai duoc tung loai cu");
        Check(ZonePolicy.KeepType("priorhl", null) == false, "filter null -> dung mac dinh");

        Check(!ZonePolicy.IsMarkerType("hvn_box"), "hop HVN la lop NEN");
        Check(ZonePolicy.IsMarkerType("vwap_week") && ZonePolicy.IsMarkerType("va_edge"), "VWAP + canh range la lop MOC");
        Check(ZonePolicy.Role("vwap_week") == "canh" && ZonePolicy.Role("vwap_day") == "canh", "chi VWAP la VUNG CANH");
        Check(ZonePolicy.Role("hvn_box") == "nen" && ZonePolicy.Role("va_edge") == "canh_range", "vai tro hop HVN / VA");
        Check(ZonePolicy.BaseStrength("vwap_week") > ZonePolicy.BaseStrength("vwap_day")
              && ZonePolicy.BaseStrength("vwap_day") > ZonePolicy.BaseStrength("va_edge"), "thu hang VWAP tuan > ngay > canh");
        Check(!ZonePolicy.CanMerge("va_edge", "lvn"), "khong gop moc voi nen");
        Check(ZonePolicy.CanMerge("lvn", "lvn_week") && !ZonePolicy.CanMerge("hvn_box", "hvn_box"), "gop duoc hai nen LVN; hop HVN khong gop");

        // Một hợp đồng cụ thể ⇒ tắt bộ chặn chỗ nối (PLAN-VUNG-MANH.md §12.3)
        foreach (var nm in new[] { "GCZ26", "NQZ26", "MGCZ26", "GCZ6", "6EZ26", "NQZ26:XCME", "GCZ26.XCEC", "gcz26", " MNQH27 ", "GCZ26 dxFeed" })
            Check(ZonePolicy.IsSingleContract(nm), $"mot hop dong: '{nm}' -> true");
        foreach (var nm in new[] { "/GC:XCEC", "/NQ", "/GCQ26:XCEC", "GC", "NQ", "GC:XCEC", "XAUUSD", "NAS100USD", "USTEC", "", "   ", null })
            Check(!ZonePolicy.IsSingleContract(nm), $"ma lien tuc / khong phai hop dong: '{nm ?? "null"}' -> false");
        Check(ZonePolicy.IsAlertChart(TimeSpan.FromMinutes(5)), "bao Telegram / goi dien: chart M5 -> duoc gui");
        foreach (var sec in new[] { 5, 60, 180, 600, 900, 1800, 3600, 14400, 86400 })
            Check(!ZonePolicy.IsAlertChart(TimeSpan.FromSeconds(sec)), $"bao Telegram / goi dien: khung {sec}s -> khong gui");
        Check(!ZonePolicy.IsAlertChart(null), "bao Telegram / goi dien: chart khong theo thoi gian -> khong gui");
        Check(ZonePolicy.IsSingleContract("/GC:XCEC", false) && !ZonePolicy.IsSingleContract("GCZ26", true),
              "Quantower bao thang FutureContractType -> dung no thay vi doan theo ten");

        // LVN la VUNG: TroughBand noi tu day sang hai ben trong cho khoi luong con thap
        {
            var rows = new SortedDictionary<double, double>();
            for (int i = 0; i < 200; i++)   // tick 0.1, hang 0.1: day rong ~ hang 90..110
                rows[Math.Round(4000 + i * 0.1, 1)] = (i >= 90 && i <= 110) ? 1.0 : 10.0;
            double tp = Math.Round(4000 + 100 * 0.1, 1);
            var (lo, hi) = ProfileEngine.TroughBand(rows, 0.1, tp, 0, 0.5);
            Check(lo < tp && hi > tp, "LVN: dai co do rong that (lo < day < hi)");
            Check(Math.Abs((tp - lo) - (hi - tp)) < 0.31 && hi - lo >= 1.5, "LVN: dai doi xung quanh day, rong ~2 gia");
            var (lo2, hi2) = ProfileEngine.TroughBand(rows, 0.1, 4005.55, 0, 0.5);
            Check(lo2 == 4005.55 && hi2 == 4005.55, "LVN: gia khong co trong rows -> diem");
            var flat = new SortedDictionary<double, double>();
            for (int i = 0; i < 200; i++) flat[Math.Round(4000 + i * 0.1, 1)] = 1.0;
            var (lo3, hi3) = ProfileEngine.TroughBand(flat, 0.1, 4010.0, 0, 0.5);
            Check(hi3 - lo3 <= 0.1 * 120 + 1e-6, "LVN: dai bi chan <= 8% do rong profile (kep 20..120 tick)");
            Check(ProfileEngine.TroughBand(null, 0.1, 1.0).lo == 1.0, "LVN: rows null -> diem");
        }

        // VAH/VAL = ngay hom nay (tu dau phien A gan nhat)
        Check(ZonePolicy.TodayStartBlock(new List<string> { "A", "AU", "MY", "A" }) == 3, "ngay hom nay: bat dau o khoi A cuoi");
        Check(ZonePolicy.TodayStartBlock(new List<string> { "A", "AU", "MY" }) == 0, "dang phien My: ngay van bat dau tu A truoc do");
        Check(ZonePolicy.TodayStartBlock(new List<string> { "MY", "A", "A", "AU" }) == 1, "A bi tach doi -> lay dau cum A");
        Check(ZonePolicy.TodayStartBlock(new List<string> { "AU", "MY" }) == -1, "chua co khoi A -> -1");
        Check(ZonePolicy.TodayStartBlock(new List<string>()) == -1 && ZonePolicy.TodayStartBlock(null) == -1, "rong/null -> -1");

        var now = new DateTime(2026, 10, 17, 0, 0, 0, DateTimeKind.Utc);
        var replay = new DateTime(2026, 8, 5, 6, 0, 0, DateTimeKind.Utc);
        Check(ZonePolicy.AuxHistoryFrom(replay, now, 45) == replay.AddDays(-45), "replay: neo nen cuoi cua chart", ZonePolicy.AuxHistoryFrom(replay, now, 45).ToString("u"));
        Check(ZonePolicy.AuxHistoryFrom(null, now, 45) == now.AddDays(-45), "khong co nen chart -> dong ho that");
        Check(ZonePolicy.AuxHistoryFrom(now.AddDays(1), now, 45) == now.AddDays(-45), "nen chart o tuong lai -> dong ho that");
        // 2026-12-15: chart tai theo khoang ngay o qua khu (16/09 -> 21/10) ⇒ cat M30 phu tai nen cuoi cua chart
        var now2 = new DateTime(2026, 12, 15, 15, 0, 0, DateTimeKind.Utc);
        var cFrom = new DateTime(2026, 9, 16, 0, 0, 0, DateTimeKind.Utc);
        var cTo = new DateTime(2026, 10, 21, 13, 30, 0, DateTimeKind.Utc);
        var cLast = new DateTime(2026, 10, 21, 13, 25, 0, DateTimeKind.Utc);
        Check(ZonePolicy.AuxHistoryTo(cLast, cFrom, cTo, now2) == cLast.AddMinutes(30), "chart khoang ngay qua khu -> cat M30 tai nen cuoi chart + 30'");
        Check(ZonePolicy.AuxHistoryTo(cLast, cFrom, default, now2) == null, "ToTime chua dat (live / replay) -> khong chan");
        Check(ZonePolicy.AuxHistoryTo(now2.AddMinutes(-5), cFrom, now2.AddDays(1), now2) == null, "ToTime o tuong lai (live) -> khong chan");
        Check(ZonePolicy.AuxHistoryTo(now2.AddMinutes(-5), cFrom, now2.AddMinutes(-20), now2) == null, "ToTime vua qua < 1 gio -> khong chan");
        Check(ZonePolicy.AuxHistoryTo(null, cFrom, cTo, now2) == null, "khong co nen chart -> khong chan");
    }

    // ---- 2. chay tren DU LIEU THAT 2 nam ---------------------------------
    static void RealData()
    {
        Console.WriteLine("\n[2] Chay tren du lieu that /GC:XCEC 2024-08-01..2026-08-19");
        string path = Path.Combine(AppContext.BaseDirectory,
            "../../../../../data-export/data-footprint/fp_GC_XCEC_Time_20240801-20260819_748d9h_bars.csv");
        path = Path.GetFullPath(path);
        if (!File.Exists(path))
        {
            Console.WriteLine("  BO QUA — chua giai nen file bars (" + path + ")");
            return;
        }
        var times = new List<DateTime>(); var op = new List<double>(); var cl = new List<double>();
        using (var r = new StreamReader(path))
        {
            var hdr = r.ReadLine().Split(',');
            int iT = Array.IndexOf(hdr, "datetime"), iO = Array.IndexOf(hdr, "open"), iC = Array.IndexOf(hdr, "close");
            string line;
            while ((line = r.ReadLine()) != null)
            {
                var c = line.Split(',');
                times.Add(DateTime.ParseExact(c[iT], "yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture));
                op.Add(double.Parse(c[iO], CultureInfo.InvariantCulture));
                cl.Add(double.Parse(c[iC], CultureInfo.InvariantCulture));
            }
        }
        Console.WriteLine($"  doc {times.Count:N0} nen M1");

        // quet toan bo, gom tat ca cho noi (khong chi cai cuoi)
        var found = new List<string>();
        for (int i = 1; i < times.Count; i++)
        {
            int k = ProfileEngine.LastSpliceIndex(times, op, cl, i, i, 20);
            if (k == i) found.Add(times[i].ToString("yyyy-MM-dd"));
        }
        found = found.Distinct().ToList();
        Console.WriteLine("  cho noi tim duoc: " + string.Join(", ", found));

        // Danh sach nay do bang Python (dense_prep.py) tren cung file — hai ban
        // doc lap phai ra CUNG ket qua thi moi tin duoc ban C#.
        var expect = new[] { "2025-03-27", "2025-04-22", "2025-05-28", "2025-07-29",
                             "2025-11-25", "2026-01-28", "2026-05-27", "2026-07-29" };
        Check(found.Count == expect.Length && !expect.Except(found).Any(),
              "khop danh sach cho noi do bang Python", $"C#={found.Count} ky vong={expect.Length}");

        // khong duoc bat nham vao nghi cuoi tuan
        int weekendHits = 0;
        for (int i = 1; i < times.Count; i++)
        {
            double gap = (times[i] - times[i - 1]).TotalMinutes;
            if (gap > 150 && Math.Abs(op[i] - cl[i - 1]) >= 20
                && ProfileEngine.LastSpliceIndex(times, op, cl, i, i, 20) == i) weekendHits++;
        }
        Check(weekendHits == 0, "khong bat nham khoang trong cuoi tuan", $"{weekendHits} ca");

        // nguong cang cao thi so cho noi cang it (don dieu) — kiem tinh nhat quan
        int Count(double thr)
        {
            int k = 0;
            for (int i = 1; i < times.Count; i++)
                if (ProfileEngine.LastSpliceIndex(times, op, cl, i, i, thr) == i) k++;
            return k;
        }
        int c10 = Count(10), c20 = Count(20), c40 = Count(40);
        Check(c10 >= c20 && c20 >= c40, "nguong cao hon -> it cho noi hon",
              $"x10={c10} x20={c20} x40={c40}");
    }

    static int Main()
    {
        Console.WriteLine("=== Test ProfileEngine (chay that, khong phai ban sao) ===");
        UnitCases();
        ZonePolicyCases();
        RealData();
        StrongZoneTests();
        ClusterZoneTests();
        ConfluenceTests();
        Console.WriteLine(_fail == 0 ? "\n=> TAT CA PASS" : $"\n=> CO {_fail} TEST HONG");
        return _fail == 0 ? 0 : 1;
    }
}
