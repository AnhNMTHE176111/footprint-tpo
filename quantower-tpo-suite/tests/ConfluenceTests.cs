// Test lớp "Vùng hợp lưu" (Confluence) lần 3 — research/hop_luu_sr_vp_2026-12-07/SPEC.md §0.
//   [8a] ca dựng tay: biên (50–100 × 55–80 ⇒ 50–80), nhãn theo kỳ + "+n", hộp HVN chờ (rời đi / quay lại / nhảy khoảng trống),
//        U = NaN, SideOf = 0, vẽ hết (không bán kính), Telegram
//   [8b] C# = Python (hl_ref.py) trên 28 ca NQZ26 thật (cả lớp gần §0c + hồi quy HlNearMin = 0)   [8c] bất biến khung chart + bộ đệm   [8d] render PNG
//   [8e–8g] lớp gần + chỗ nối hợp đồng: tests/ConfluenceNearTests.cs
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Text.Json;
using TpoSuite;

static partial class Tests
{
    static string HlDir() => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,
        "../../../../research/hop_luu_sr_vp_2026-12-07/fixture"));

    static HlCluster Cl(double pmin, double pmax, double vpLo, double vpHi, params string[] names)
        => new HlCluster { Pmin = pmin, Pmax = pmax, VpLo = vpLo, VpHi = vpHi, N = 5, Names = names.ToList(), Band = names.Any(x => x.StartsWith("hvn")) };

    static readonly Dictionary<string, string> KyMau = new()
    { ["w0"] = "tuần này", ["w1"] = "tuần trước", ["w2"] = "tuần 16/11", ["w3"] = "tuần 09/11", ["d1"] = "hôm qua" };

    static void ConfluenceHandCases()
    {
        Console.WriteLine("\n[8a] Vung hop luu - ca dung tay");
        var p = new StrongZoneParams();
        Check(p.HlHistoryDays == 30 && p.HlNMin == 4 && Math.Abs(p.HlWMax - 0.30) < 1e-12, "hang so lan 3: cua so 30 ngay, cum >= 4 lan, rong toi da 0,30U");
        // Ví dụ của người dùng: HVN tuần 50–100, 5 đỉnh 55–80, giá ở dưới. U = 100 ⇒ wmin 20, wmax 30.
        var (lo, hi) = Confluence.Bounds(Cl(55, 80, 50, 100, "hvn_w1"), -1, 100, 0.25, p);
        Check(lo == 50 && hi == 80, "khang cu: HVN 50-100 x dinh 55-80 -> 50-80", $"{lo}-{hi}");
        (lo, hi) = Confluence.Bounds(Cl(20, 45, 0, 50, "hvn_w1"), 1, 100, 0.25, p);
        Check(lo == 20 && hi == 50, "ho tro doi xung: HVN 0-50 x day 20-45 -> 20-50", $"{lo}-{hi}");
        (lo, hi) = Confluence.Bounds(Cl(70, 80, 0, 100, "hvn_w1"), -1, 100, 0.25, p);
        Check(lo == 50 && hi == 80, "kep be rong toi da 0,30U tu mep xa", $"{lo}-{hi}");
        (lo, hi) = Confluence.Bounds(Cl(75, 80, 78, 78, "vah_d1"), -1, 100, 0.25, p);
        Check(lo == 60 && hi == 80, "cum hep -> noi ve phia gia du 0,20U, mep xa giu", $"{lo}-{hi}");
        (lo, hi) = Confluence.Bounds(Cl(55, 80, 85, 120, "hvn_d1"), -1, 100, 0.25, p);
        Check(lo == 55 && hi == 80, "HVN nam ngoai mep xa -> vung = loi cum", $"{lo}-{hi}");
        (lo, hi) = Confluence.Bounds(Cl(60, 80, 52.33, 52.33, "vwap_d1"), -1, 100, 0.25, p);
        Check(lo == 52.25 && hi == 80, "VWAP 52,33 -> mep duoi lam tron xuong 52,25", $"{lo}-{hi}");

        (lo, hi) = Confluence.BoundsBoth(Cl(55, 80, 50, 100, "hvn_w1"), 100, 0.25, p);
        Check(lo == 50 && hi == 85, "bien ve = phu ca hai vi tri (khang cu 50-80, ho tro 55-85) -> 50-85", $"{lo}-{hi}");
        (lo, hi) = Confluence.BoundsBoth(Cl(100, 140, 100, 140, "hvn_w1"), 100, 0.25, p);
        Check(lo == 100 && hi == 140, "loi rong hon tran 0,30U -> phu ca loi", $"{lo}-{hi}");

        // Nhãn theo kỳ
        var nm = Confluence.SortNames(new[] { "val_w3", "poc_w1", "hvn_w1" });
        Check(nm.SequenceEqual(new[] { "hvn_w1", "poc_w1", "val_w3" }), "sap ten: theo ky roi theo loai");
        Check(Confluence.SortNames(new[] { "vah_d1", "hvn_w10", "hvn_w2" }).SequenceEqual(new[] { "hvn_w2", "hvn_w10", "vah_d1" }), "sap ten: so ky so bang SO (w2 truoc w10), tuan truoc ngay");
        string t = Confluence.CompText(nm, KyMau, p);
        Check(t == "HVN/POC tuần trước + VAL tuần 09/11", "nhan: moi ky mot cum tu, loai noi '/'", t);
        t = Confluence.CompText(Confluence.SortNames(new[] { "hvn_w0", "vah_w1", "poc_w2", "vwap_w3", "val_d1" }), KyMau, p);
        Check(t == "HVN tuần này + VAH tuần trước + POC tuần 16/11 +2", "nhan: 5 ky -> 3 cum tu + '+2'", t);
        Check(Confluence.FreshLabel("hvn_w1", "moi", KyMau) == "HVN tuần trước · chưa quay lại"
              && Confluence.FreshLabel("hvn_d1", "lan1", KyMau) == "HVN hôm qua · quay lại lần đầu", "nhan hop HVN cho");

        // Display: U = NaN; SideOf = 0; đổi vai; KHÔNG còn bán kính
        var rNaN = new HlResult { U = double.NaN, Clusters = { Cl(55, 80, 50, 100, "hvn_w1") } };
        Check(Confluence.Display(rNaN, 30, 0.25, p).Count == 0, "U = NaN -> khong co vung");
        var r0 = new HlResult { U = 100, J = 2, Closes = new[] { 60.0, 70.0, 65.0 }, KyTen = KyMau, Clusters = { Cl(55, 80, 50, 100, "hvn_w1") } };
        Check(Confluence.Display(r0, 66, 0.25, p).Count == 0, "gia trong loi, chua nen nao dong ngoai (SideOf = 0) -> bo");
        r0.Closes = new[] { 40.0, 70.0, 65.0 };
        var sh = Confluence.Display(r0, 66, 0.25, p);
        Check(sh.Count == 1 && sh[0].Side == -1 && sh[0].Inside && sh[0].Lo == 50 && sh[0].Hi == 85 && sh[0].Label == "Kháng cự · 5 lần · HVN tuần trước",
              "gia trong loi, vao tu duoi -> khang cu 50-85", sh.Count > 0 ? sh[0].Label : "rong");
        sh = Confluence.Display(r0, 130, 0.25, p);
        Check(sh.Count == 1 && sh[0].Side == 1 && sh[0].Lo == 50 && sh[0].Hi == 85 && sh[0].NearWidened && sh[0].FarWidened, "gia vuot len -> doi vai ho tro, vung DUNG YEN 50-85, hai mep da noi net dut");
        sh = Confluence.Display(r0, 80.25, 0.25, p);
        Check(sh.Count == 1 && sh[0].Side == -1 && sh[0].Inside && sh[0].Lo == 50 && sh[0].Hi == 85, "gia vua vuot dinh loi 1 tick, con trong vung -> van khang cu, khong doi mau");
        Check(Confluence.Display(r0, 5000, 0.25, p).Count == 1, "vung cach gia 49U van ve (bo ban kinh)");
        // HlSep: vùng hợp lưu luôn thắng hộp chờ nằm sát
        var r1 = new HlResult { U = 100, J = 2, Closes = new[] { 40.0, 40.0, 40.0 }, KyTen = KyMau, Clusters = { Cl(55, 80, 50, 100, "hvn_w1") },
            Fresh = { new HlFresh { Name = "hvn_d1", Lo = 85, Hi = 120, State = "moi", Dir = -1 }, new HlFresh { Name = "hvn_w2", Lo = 300, Hi = 340, State = "moi", Dir = -1 } } };
        sh = Confluence.Display(r1, 20, 0.25, p);
        Check(sh.Count == 2 && sh[0].Kind == "hl" && sh[1].Kind == "hvn" && sh[1].Lo == 300 && sh[1].Label == "HVN tuần 16/11 · chưa quay lại",
              "hop cho sat vung hop luu (< 0,30U) bi bo, hop xa giu nguyen be rong", string.Join(" | ", sh.Select(z => z.Label)));
        sh = Confluence.Display(r1, 320, 0.25, p);
        var hb = sh.First(z => z.Kind == "hvn");
        Check(hb.Inside && hb.State == "lan1" && hb.Side == -1 && hb.Label.EndsWith("quay lại lần đầu"), "gia dang trong hop cho -> 'quay lai lan dau', phia theo huong da roi");

        // FreshState trên chuỗi dựng tay: 3 phiên phẳng (U = 1), hộp 100–101 kết thúc ở nến 45
        var b = FlatDays(3, 20);
        for (int i = 0; i < b.h.Count; i++) { b.h[i] = 100.5; b.l[i] = 100.0; }
        SzSeries Mk() => new SzSeries(b.t, b.o, b.h, b.l, b.c, null, null, 0.1, 0.2, p);
        var L = new SzLevel { Name = "hvn_d1", Lo = 100, Hi = 101, IsHvn = true, End = 45, Lon = true, Noi = true };
        var fs = Confluence.FreshState(Mk(), L, 58, 1, 40, p);
        Check(fs == null, "gia chua roi hop >= 2U -> khong phai hop cho");
        for (int i = 47; i <= 58; i++) { b.h[i] = 103.5; b.l[i] = 102.5; }
        fs = Confluence.FreshState(Mk(), L, 58, 1, 40, p);
        Check(fs != null && fs.State == "moi" && fs.Dir == 1 && fs.Away == 47, "roi len >= 2U, chua quay lai -> 'moi'", fs == null ? "null" : $"{fs.State} {fs.Away}");
        b.h[52] = 98.5; b.l[52] = 97.5;      // nhảy khoảng trống qua hộp (không nến nào phủ 100–101)
        fs = Confluence.FreshState(Mk(), L, 58, 1, 40, p);
        Check(fs != null && fs.State == "moi", "gia nhay khoang trong qua hop, khong nen nao cham -> van 'moi'");
        b.h[55] = 100.4; b.l[55] = 99.0;
        fs = Confluence.FreshState(Mk(), L, 58, 1, 40, p);
        Check(fs != null && fs.State == "lan1" && fs.Touch == 55, "cham hop trong phien dang chay -> 'lan1'");
        fs = Confluence.FreshState(Mk(), L, 58, 1, 56, p);
        Check(fs == null, "da cham tu phien truoc -> het hieu luc");
        b.h[47] = 103.5; b.l[47] = 97.0;      // nến rời đi thoả cả hai phía ⇒ High xét trước ⇒ dir = +1
        fs = Confluence.FreshState(Mk(), L, 58, 1, 40, p);
        Check(fs != null && fs.Dir == 1, "mot nen thoa ca hai phia -> lay +1 (High truoc)");

        // Telegram
        var tr = new HlTouchTracker();
        var zOut = new HlZone { Lo = 50, Hi = 80, Pmin = 55, Pmax = 80, Side = -1, N = 5, Inside = false, Comp = "HVN tuần trước" };
        var zIn = new HlZone { Lo = 50, Hi = 80, Pmin = 55, Pmax = 80, Side = -1, N = 5, Inside = true, Comp = "HVN tuần trước" };
        Check(tr.Step(new[] { zIn }).Count == 0, "Telegram: lan tinh dau (gia da trong vung) -> khong gui");
        Check(tr.Step(new[] { zOut }).Count == 0 && tr.Step(new[] { zIn }).Count == 1, "Telegram: ngoai -> trong -> 1 lan cham");
        Check(tr.Step(new[] { zIn }).Count == 0, "Telegram: van trong -> khong tinh them");
        tr.Step(new[] { zOut.WithSide(1) });
        var hit = tr.Step(new[] { zIn });
        Check(hit.Count == 1 && hit[0].Side == 1 && zIn.Side == -1, "Telegram: pha qua roi quay lai trong cung nen M30 -> vai theo phia gia di vao");
        tr.Step(new HlZone[0]);
        Check(tr.Step(new[] { zIn }).Count == 0, "Telegram: vung moi hien ma gia da o trong -> khong tinh");
        // luat bao lai: A, B, C la ba vung roi nhau
        var day = new DateTime(2026, 12, 3, 22, 0, 0);
        string lf = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "touchlog_test_" + Guid.NewGuid().ToString("N") + ".txt");
        HlZone Z(double lo, int side) => new HlZone { Lo = lo, Hi = lo + 10.25, Side = side };
        int Rg(double lo, int side, int addDay = 0) => HlAlertLog.Register(lf, Z(lo, side), day.AddDays(addDay));
        Check(Rg(100, 1) == 1 && Rg(100, 1) == 0 && Rg(100, 1) == 0, "cham A lien tiep cung vai -> chi bao 1 lan");
        Check(Rg(200, -1) == 1 && Rg(100, 1) == 2 && Rg(200, -1) == 2 && Rg(100, 1) == 3, "di ngang A-B-A-B-A -> lan nao cung bao");
        Check(Rg(100, 1) == 0, "sau do cham lai A ngay -> im");
        Check(Rg(100, -1) == 4 && Rg(100, 1) == 0 && Rg(100, -1) == 0, "doi vai -> bao 1 lan, lac qua lac lai cung vung -> im");
        Check(Rg(102, 1) == 0, "bien vung nhich theo nen M30 moi -> van la vung cu");
        Check(Rg(300, -1) == 1 && Rg(100, -1) == 5 && Rg(100, 1) == 6, "cham C -> A reset ca hai vai");
        Check(Rg(100, 1, 1) == 1 && Rg(100, 1, 1) == 0, "phien moi -> bao lai tu dau");
        Check(Rg(100, 1, 0) == 0, "tab cham chua sang phien moi -> khong xoa so moi");
        System.IO.File.WriteAllText(lf, "hong|x\n1|2\n");
        Check(Rg(100, 1) == 1, "so hong -> coi nhu trong");
        System.IO.File.Delete(lf);
        int sent = 0;
        System.Threading.Tasks.Parallel.For(0, 8, _ => { if (HlAlertLog.Register(lf, Z(100, 1), day) > 0) System.Threading.Interlocked.Increment(ref sent); });
        Check(sent == 1, "8 tab cung cham mot luc -> 1 tin", sent.ToString());
        System.IO.File.Delete(lf);
        var hz = new HlZone { Kind = "hvn", Lo = 26252.75, Hi = 26317.75, Side = -1, EndT = day, Label = "HVN tuần trước · quay lại lần đầu" };
        string msg = Confluence.AlertText("NQZ26", new HlZone { Lo = 27532, Hi = 27560, Side = -1, N = 4, Comp = "VAH hôm qua" }, x => x.ToString("0.##", IC));
        Check(msg == "NQZ26: giá chạm vùng kháng cự 27532–27560 – 4 lần + VAH hôm qua, canh sell", "mau tin vung hop luu", msg);
        msg = Confluence.AlertText("NQZ26", hz, x => x.ToString("0.00", IC));
        Check(msg == "NQZ26: giá quay lại lần đầu hộp HVN tuần trước 26252.75–26317.75", "mau tin hop HVN cho", msg);
        Check(Confluence.AlertText("NQZ26", hz, x => x.ToString("0.00", IC), 2) == "NQZ26: giá chạm lại hộp HVN tuần trước 26252.75–26317.75", "mau tin hop HVN cho, lan 2");
        msg = Confluence.SpeechText(ZoneCallNs.VlCall.SpeakSym("/NQZ26:XCME"), new HlZone { Lo = 27532, Hi = 27560, Side = -1, N = 4, Comp = "VAH hôm qua" }, x => x.ToString("0.##", IC));
        Check(msg == "NQ chạm vùng kháng cự 27532 đến 27560, canh bán", "loi doc khi goi dien: vung hop luu", msg);
        msg = Confluence.SpeechText("NQ", hz, x => x.ToString("0.##", IC));
        Check(msg == "NQ quay lại hộp HVN tuần trước 26252.75 đến 26317.75", "loi doc khi goi dien: hop HVN cho", msg);
        var now = new DateTime(2026, 12, 3, 10, 0, 0);
        Check(Confluence.IsLive(now.AddMinutes(-20), now) && !Confluence.IsLive(now.AddMinutes(-40), now), "chi gui khi du lieu live (nen M30 cuoi <= 35')");
        var line = Confluence.SummaryLine(new List<HlZone> { new HlZone { Lo = 1, Hi = 2, Side = 1, Dist = 5 }, new HlZone { Lo = 9, Hi = 10, Side = -1, Dist = 2 },
                                                            new HlZone { Kind = "hvn", Lo = 20, Hi = 25, Side = -1, Dist = 3 } }, x => x.ToString("0", IC));
        Check(line == "Vùng hợp lưu: R 9–10 · HVN 20–25 · S 1–2", "dong tom tat Telegram: gan gia truoc", line);
    }

    static bool SameNames(JsonElement e, IList<string> names) => e.EnumerateArray().Select(x => x.GetString()).SequenceEqual(names);

    static void ConfluenceFixture(Fx f)
    {
        Console.WriteLine("\n[8b] Vung hop luu - C# = Python tren 28 ca NQZ26");
        var p = new StrongZoneParams { SpliceJump = 0 };
        int ok = 0, n = 0, nz = 0, nf = 0, nzNear = 0, nzHvn = 0, nNearCl = 0, nNearLv = 0, nX = 0, n0 = 0;
        var errs0 = new List<string>();
        var pj = f.Exp.RootElement.GetProperty("params");
        Check(pj.GetProperty("HlNearDays").GetInt32() == p.HlNearDays && pj.GetProperty("HlFreshDays").GetInt32() == p.HlFreshDays && pj.GetProperty("HlNearMin").GetInt32() == p.HlNearMin
              && pj.GetProperty("DltRowTicks").GetInt32() == p.DltRowTicks && Near(pj.GetProperty("DltMult").GetDouble(), p.DltMult, 1e-12)
              && pj.GetProperty("DltMinRows").GetInt32() == p.DltMinRows && Near(pj.GetProperty("HlWC").GetDouble(), p.HlWC, 1e-12)
              && pj.GetProperty("NMin").GetInt32() == p.HlNMin,
              "hang so lop gan C# = fixture Python (HlNearDays 5, HlNearMin 2, DltRowTicks 8, DltMult 3,0, DltMinRows 10)");
        var loaiE = f.Exp.RootElement.GetProperty("loai").EnumerateArray().Select(x => x.GetString()).ToList();
        Check(loaiE.SequenceEqual(Confluence.Loai) && f.Exp.RootElement.GetProperty("chu").EnumerateObject().All(x => Confluence.Chu.TryGetValue(x.Name, out var v) && v == x.Value.GetString()),
              "Loai / Chu C# = Python (co dsell, dbuy)");
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray())
        {
            n++;
            int last = cs.GetProperty("last").GetInt32(), start = cs.GetProperty("start").GetInt32();
            double now = cs.GetProperty("now").GetDouble();
            var errs = new List<string>();
            int st = StrongZones.CanonicalStart(f.T.GetRange(0, last + 1), p.HlHistoryDays);
            if (st != start) errs.Add($"start {st}≠{start}");
            var r = Confluence.Compute(Series(f, start, last, p), p);
            if (r.J + start != cs.GetProperty("j").GetInt32()) errs.Add("j");
            if (!Near(r.U, cs.GetProperty("u").GetDouble(), 1e-9)) errs.Add($"u {r.U}");
            var kt = cs.GetProperty("ky_ten").EnumerateObject().Select(x => x.Name + "=" + x.Value.GetString()).OrderBy(x => x, StringComparer.Ordinal);
            var kc = r.KyTen.Select(x => x.Key + "=" + x.Value).OrderBy(x => x, StringComparer.Ordinal);
            if (!kt.SequenceEqual(kc)) errs.Add($"ky_ten C#={string.Join(",", kc)} PY={string.Join(",", kt)}");
            // levels: so theo tập (khoá chuỗi gồm cả cờ near); x của delta level so riêng với sai số 1e-9
            string LvE(JsonElement x) => $"{x.GetProperty("name").GetString()}|{x.GetProperty("lo").GetDouble():0.000000}|{x.GetProperty("hi").GetDouble():0.000000}|{x.GetProperty("band").GetBoolean()}|near={x.GetProperty("near").GetBoolean()}|cho={x.GetProperty("fresh_only").GetBoolean()}|x={x.TryGetProperty("x", out _)}"
                + (x.GetProperty("band").GetBoolean() ? $"|{x.GetProperty("end").GetInt32()}|{x.GetProperty("lon").GetBoolean()}|{x.GetProperty("noi").GetBoolean()}|{x.GetProperty("mass").GetDouble():0.000000000}" : "");
            string LvC(SzLevel x) => $"{x.Name}|{x.Lo:0.000000}|{x.Hi:0.000000}|{x.IsHvn}|near={x.NearOnly}|cho={x.FreshOnly}|x={!double.IsNaN(x.X)}" + (x.IsHvn ? $"|{x.End + start}|{x.Lon}|{x.Noi}|{x.Mass:0.000000000}" : "");
            var lvE = cs.GetProperty("levels").EnumerateArray().Select(x => (k: LvE(x), x: x.TryGetProperty("x", out var xv) ? xv.GetDouble() : double.NaN))
                        .OrderBy(q => q.k, StringComparer.Ordinal).ToList();
            var lvC = r.Levels.Select(x => (k: LvC(x), x: x.X)).OrderBy(q => q.k, StringComparer.Ordinal).ToList();
            var le = lvE.Select(q => q.k).ToList(); var lc = lvC.Select(q => q.k).ToList();
            if (!le.SequenceEqual(lc)) errs.Add($"levels C#={lc.Count} PY={le.Count}: thieu {string.Join(";", le.Except(lc))} / thua {string.Join(";", lc.Except(le))}");
            else
                for (int k = 0; k < lvE.Count; k++)
                    if (double.IsNaN(lvE[k].x) != double.IsNaN(lvC[k].x) || (!double.IsNaN(lvE[k].x) && !Near(lvE[k].x, lvC[k].x, 1e-9)))
                        errs.Add($"x {lvE[k].k}: C# {lvC[k].x:R} PY {lvE[k].x:R}");
            nNearLv += r.Levels.Count(x => x.NearOnly); nX += r.Levels.Count(x => !double.IsNaN(x.X));
            var fe = cs.GetProperty("fresh").EnumerateArray().Select(x => $"{x.GetProperty("name").GetString()}|{x.GetProperty("lo").GetDouble():0.00}|{x.GetProperty("hi").GetDouble():0.00}|{x.GetProperty("end").GetInt32()}|{x.GetProperty("state").GetString()}|{x.GetProperty("dir").GetInt32()}|{x.GetProperty("away").GetInt32()}|{x.GetProperty("touch").GetInt32()}").ToList();
            var fc = r.Fresh.Select(x => $"{x.Name}|{x.Lo:0.00}|{x.Hi:0.00}|{x.End + start}|{x.State}|{x.Dir}|{x.Away + start}|{(x.Touch >= 0 ? x.Touch + start : -1)}").ToList();
            if (!fe.SequenceEqual(fc)) errs.Add($"fresh C#={string.Join(";", fc)} PY={string.Join(";", fe)}");
            nf += fc.Count;
            void CmpClusters(string what, List<JsonElement> ce, List<HlCluster> cc, bool nearLayer)
            {
                if (ce.Count != cc.Count) { errs.Add($"so {what} {cc.Count}≠{ce.Count}"); return; }
                for (int k = 0; k < ce.Count; k++)
                {
                    var e = ce[k]; var c = cc[k];
                    bool good = Near(c.Pmin, e.GetProperty("pmin").GetDouble(), 1e-9) && Near(c.Pmax, e.GetProperty("pmax").GetDouble(), 1e-9)
                        && c.N == e.GetProperty("n").GetInt32() && c.NHigh == e.GetProperty("nhigh").GetInt32()
                        && c.Newest + start == e.GetProperty("newest").GetInt32() && c.Oldest + start == e.GetProperty("oldest").GetInt32()
                        && SameNames(e.GetProperty("names"), c.Names) && c.Band == e.GetProperty("band").GetBoolean()
                        && Near(c.VpLo, e.GetProperty("vp_lo").GetDouble(), 1e-6) && Near(c.VpHi, e.GetProperty("vp_hi").GetDouble(), 1e-6)
                        && c.NearLayer == nearLayer;
                    if (!good) errs.Add($"{what} {k}: {c.Pmin}-{c.Pmax} n{c.N} {string.Join("+", c.Names)} vp {c.VpLo}-{c.VpHi}"
                                        + $" / PY {e.GetProperty("pmin").GetDouble()}-{e.GetProperty("pmax").GetDouble()} n{e.GetProperty("n").GetInt32()} {string.Join("+", e.GetProperty("names").EnumerateArray().Select(q => q.GetString()))}");
                }
            }
            CmpClusters("cum", cs.GetProperty("clusters").EnumerateArray().ToList(), r.Clusters, false);
            CmpClusters("cum lop gan", cs.GetProperty("near").EnumerateArray().ToList(), r.NearClusters, true);
            nNearCl += r.NearClusters.Count;
            var ze = cs.GetProperty("zones").EnumerateArray().ToList();
            var zs = Confluence.Display(r, now, f.Tick, p);
            nz += zs.Count;
            if (ze.Count != zs.Count) errs.Add($"so vung {zs.Count}≠{ze.Count}: C# {string.Join(" | ", zs.Select(z => z.Label))}");
            else
                for (int k = 0; k < ze.Count; k++)
                {
                    var e = ze[k]; var z = zs[k];
                    var pe = e.GetProperty("pts").EnumerateArray().Select(q => $"{q[0].GetInt32()}|{q[1].GetDouble():0.00}|{q[2].GetInt32()}").ToList();
                    var pc = z.Pts.Select(q => $"{q.I + start}|{q.Price:0.00}|{q.Kind}").ToList();
                    bool good = z.Kind == e.GetProperty("kind").GetString() && z.State == e.GetProperty("state").GetString()
                        && Near(z.Lo, e.GetProperty("lo").GetDouble(), 1e-9) && Near(z.Hi, e.GetProperty("hi").GetDouble(), 1e-9)
                        && z.Side == e.GetProperty("side").GetInt32() && z.Inside == e.GetProperty("inside").GetBoolean()
                        && Near(z.Dist, e.GetProperty("dist").GetDouble(), 1e-6) && z.N == e.GetProperty("n").GetInt32()
                        && SameNames(e.GetProperty("names"), z.Names) && z.Label == e.GetProperty("label").GetString()
                        && z.Oldest + start == e.GetProperty("oldest").GetInt32() && pe.SequenceEqual(pc)
                        && z.NearLayer == e.GetProperty("near").GetBoolean();
                    if (!good) errs.Add($"vung {k}: C# {z.Kind}{(z.NearLayer ? "(gan)" : "")} {z.Lo}-{z.Hi} {z.Side} '{z.Label}' / PY {e.GetProperty("kind").GetString()}{(e.GetProperty("near").GetBoolean() ? "(gan)" : "")} {e.GetProperty("lo").GetDouble()}-{e.GetProperty("hi").GetDouble()} '{e.GetProperty("label").GetString()}'");
                }
            nzNear += zs.Count(z => z.NearLayer); nzHvn += zs.Count(z => z.Kind == "hvn");
            // hồi quy: tắt lớp gần (HlNearMin = 0) ⇒ đúng zones_no_near (= bản 15/12)
            {
                var p0 = p.Clone(); p0.HlNearMin = 0;
                var r0 = Confluence.Compute(Series(f, start, last, p0), p0);
                var z0 = Confluence.Display(r0, now, f.Tick, p0);
                string ZE(JsonElement e) => $"{e.GetProperty("kind").GetString()}|{e.GetProperty("state").GetString()}|{e.GetProperty("lo").GetDouble():0.000000}|{e.GetProperty("hi").GetDouble():0.000000}|{e.GetProperty("side").GetInt32()}|{e.GetProperty("label").GetString()}";
                string ZC(HlZone z) => $"{z.Kind}|{z.State}|{z.Lo:0.000000}|{z.Hi:0.000000}|{z.Side}|{z.Label}";
                var ee = cs.GetProperty("zones_no_near").EnumerateArray().Select(ZE).ToList();
                var cc = z0.Select(ZC).ToList();
                if (!ee.SequenceEqual(cc)) errs0.Add($"{cs.GetProperty("when_utc").GetString()} now {now}: C# {string.Join(" ; ", cc)} / PY {string.Join(" ; ", ee)}");
                if (r0.NearClusters.Count != 0 || z0.Any(z => z.NearLayer)) errs0.Add($"{cs.GetProperty("when_utc").GetString()}: HlNearMin = 0 van co cum / vung lop gan");
                // lớp 30 ngày + hộp chờ không đổi một số nào khi bật / tắt lớp gần
                string Cl30(HlResult x) => string.Join(";", x.Clusters.Select(c => $"{c.Pmin:R},{c.Pmax:R},{c.N},{string.Join("+", c.Names)},{c.VpLo:R},{c.VpHi:R}"))
                    + "||" + string.Join(";", x.Fresh.Select(q => $"{q.Name},{q.Lo:R},{q.Hi:R},{q.State},{q.Away}"));
                if (Cl30(r0) != Cl30(r)) errs0.Add($"{cs.GetProperty("when_utc").GetString()}: cum 30 ngay / hop cho doi khi bat lop gan");
                n0 += ee.Count;
            }
            // giá chạy từ dưới lên trên mọi vùng: mỗi cụm chỉ có MỘT vị trí, danh sách vùng hợp lưu không đổi
            {
                string Pos(double at) => string.Join(";", Confluence.Display(r, at, f.Tick, p).Where(z => z.Kind == "hl").Select(z => $"{z.Lo:R}-{z.Hi:R}"));
                double a = zs.Count > 0 ? zs.Min(z => z.Lo) - 50 : now, b = zs.Count > 0 ? zs.Max(z => z.Hi) + 50 : now;
                string p0s = Pos(a);
                for (double at = a; at <= b; at += Math.Max(f.Tick, (b - a) / 400)) if (Pos(at) != p0s) { errs.Add($"vung doi cho khi gia = {at}"); break; }
            }
            if (errs.Count == 0) ok++;
            else Console.WriteLine($"    {cs.GetProperty("when_utc").GetString()} now {now}: " + string.Join(" | ", errs));
        }
        Check(n == 28 && ok == n, $"C# = Python: muc (ca co near, x) + ten ky + hop cho + cum 30 ngay + cum lop gan + vung (co near) + nhan + diem quay dau"
              + $" ({nz} vung: {nzNear} lop gan, {nzHvn} hop cho; {nf} hop cho truoc loc; {nNearCl} cum lop gan; {nNearLv} muc lop gan, {nX} delta level)", $"{ok}/{n}");
        foreach (var e in errs0) Console.WriteLine("    " + e);
        Check(errs0.Count == 0, $"hoi quy HlNearMin = 0 -> dung zones_no_near ({n0} vung), cum 30 ngay + hop cho khong doi", $"{errs0.Count} loi");
    }

    static void ConfluenceInvariance(Fx f)
    {
        Console.WriteLine("\n[8c] Vung hop luu - bat bien khung chart + bo dem");
        var p = new StrongZoneParams { SpliceJump = 0 };
        string Sig(HlResult r, List<HlZone> sh) => $"U={r.U:R}|" + string.Join(";", r.Clusters.Select(c => $"{c.Pmin:R},{c.Pmax:R},{c.N},{string.Join("+", c.Names)}"))
            + "|gan|" + string.Join(";", r.NearClusters.Select(c => $"{c.Pmin:R},{c.Pmax:R},{c.N},{string.Join("+", c.Names)}"))
            + "||" + string.Join(";", sh.Select(z => $"{z.Kind},{z.NearLayer},{z.Lo:R},{z.Hi:R},{z.Side},{z.Label}"));
        int same = 0, total = 0;
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray().Where((x, i) => i % 4 == 0))
        {
            int last = cs.GetProperty("last").GetInt32(); total++;
            string a = null;
            foreach (int from in new[] { 0, 3, 8 })
            {
                var t = f.T.GetRange(from, last + 1 - from);
                int st = from + StrongZones.CanonicalStart(t, p.HlHistoryDays);
                var r = Confluence.Compute(Series(f, st, last, p), p);
                var sig = Sig(r, Confluence.Display(r, f.C[last], f.Tick, p));
                if (a == null) a = sig; else if (a != sig) { a = "KHAC"; break; }
            }
            if (a != "KHAC") same++;
        }
        Check(total > 0 && same == total, "history bat dau khac nhau -> cat 30 ngay -> vung y het (ca cum + vung lop gan)", $"{same}/{total}");
        var eng = new HlEngine();
        var c0 = f.Exp.RootElement.GetProperty("cases")[0];
        int l0 = c0.GetProperty("last").GetInt32(), s0 = c0.GetProperty("start").GetInt32();
        var r1 = eng.Structure("k1", () => Series(f, s0, l0, p), p);
        var r2 = eng.Structure("k1", () => Series(f, s0, l0, p), p);
        var r3 = eng.Structure("k2", () => Series(f, s0, l0, p), p);
        Check(ReferenceEquals(r1, r2) && eng.Recomputes == 2 && r3.Clusters.Count == r1.Clusters.Count, "bo dem: cung khoa khong tinh lai, khoa moi tinh lai", $"{eng.Recomputes}");
    }

    static void ConfluenceRender(Fx f)
    {
        Console.WriteLine("\n[8d] Vung hop luu - render PNG");
        var p = new StrongZoneParams { SpliceJump = 0 };
        string outDir = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../research/hop_luu_sr_vp_2026-12-07/ui_csharp"));
        Directory.CreateDirectory(outDir);
        foreach (var old in Directory.GetFiles(outDir, "*.png")) File.Delete(old);
        int made = 0;
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray())
        {
            string when = cs.GetProperty("when_utc").GetString();
            int last = cs.GetProperty("last").GetInt32(), start = cs.GetProperty("start").GetInt32();
            if (!new[] { "2026-11-27 14:30", "2026-11-30 13:30", "2026-12-03 09:00" }.Contains(when) || cs.GetProperty("now").GetDouble() != f.C[last]) continue;
            var r = Confluence.Compute(Series(f, start, last, p), p);
            var zs = Confluence.Display(r, f.C[last], f.Tick, p);
            string path = Path.Combine(outDir, "nq_" + when.Replace(" ", "_").Replace(":", "") + ".png");
            RenderHl(f, start, last, zs, path, when + " UTC");
            made++;
            Check(File.Exists(path) && new FileInfo(path).Length > 5000, "render " + Path.GetFileName(path) + $" ({zs.Count} vung, {zs.Count(z => z.Kind == "hvn")} hop cho)");
        }
        Check(made == 3, "ve du 3 anh", $"{made}");
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray())
        {
            double now = cs.GetProperty("now").GetDouble(); int l = cs.GetProperty("last").GetInt32(), s = cs.GetProperty("start").GetInt32();
            var full = Confluence.Display(Confluence.Compute(Series(f, s, l, p), p), now, f.Tick, p);
            var r4 = Confluence.NearestPerSide(full, now, 4);
            int up = full.Count(z => !z.Inside && z.Lo > now), dn = full.Count(z => !z.Inside && z.Hi < now), ins = full.Count(z => z.Inside);
            bool ok = r4.Count == Math.Min(4, up) + Math.Min(4, dn) + ins && up + dn + ins == full.Count
                      && Confluence.NearestPerSide(full, now, 0).SequenceEqual(full);
            foreach (var z in full.Except(r4)) ok &= r4.Where(k => !k.Inside && (k.Lo > now) == (z.Lo > now)).All(k => k.Dist <= z.Dist);
            if (!ok) Check(false, "4 vung gan nhat moi phia tren ca that", cs.GetProperty("when_utc").GetString());
        }
        Check(true, "4 vung gan nhat moi phia: da duyet moi ca NQZ26");
    }

    static void NearestPerSideCases()
    {
        Console.WriteLine("\n[8a2] So vung hien thi: 4 tren + 4 duoi / toan bo");
        HlZone Z(double lo, double now) { double hi = lo + 5; bool ins = lo <= now && now <= hi;
            return new HlZone { Lo = lo, Hi = hi, Inside = ins, Dist = ins ? 0 : now > hi ? now - hi : lo - now, Side = now > hi ? 1 : -1, Label = "x" }; }
        var zs = Enumerable.Range(1, 6).SelectMany(i => new[] { Z(100 + 10 * i, 102), Z(100 - 10 * i, 102) }).Append(Z(100, 102)).ToList();
        var r = Confluence.NearestPerSide(zs, 102, 4);
        Check(string.Join(",", r.Select(z => z.Lo)) == "60,70,80,90,100,110,120,130,140", "6 vung moi phia -> 4 gan nhat moi phia + vung dang dung trong", string.Join(",", r.Select(z => z.Lo)));
        Check(Confluence.NearestPerSide(zs, 102, 0).Count == 13, "che do toan bo -> du 13 vung");
        Check(Confluence.NearestPerSide(zs.Where(z => z.Lo > 100).ToList(), 102, 4).Count == 4, "phia duoi khong co vung -> van chi 4 vung tren");
        Check(Confluence.NearestPerSide(null, 102, 4).Count == 0, "danh sach null -> rong");
    }

    static void RenderHl(Fx f, int start, int last, List<HlZone> zones, string path, string title)
    {
        const int W = 1500, H = 820, padR = 70;
        int from = start, to = last;
        double top = double.MinValue, bot = double.MaxValue;
        for (int i = from; i <= to; i++) { top = Math.Max(top, f.H[i]); bot = Math.Min(bot, f.L[i]); }
        double m = (top - bot) * 0.04; top += m; bot -= m;
        var clip = new Rectangle(0, 24, W - padR, H - 24);
        float Y(double pr) => (float)(clip.Top + (top - pr) / (top - bot) * clip.Height);
        float cw = (float)clip.Width / (to - from + 4);
        float X(DateTime t)
        {
            int i = f.T.FindIndex(from, to - from + 1, x => x >= t);
            if (i < 0) return float.NaN;
            return clip.Left + (i - from + 1) * cw - cw / 2;
        }
        using var bmp = new Bitmap(W, H);
        using var g = Graphics.FromImage(bmp);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.Clear(Color.FromArgb(19, 23, 34));
        double rng = top - bot, step = rng > 1500 ? 250 : rng > 600 ? 100 : 50;
        using (var grid = new Pen(Color.FromArgb(40, 255, 255, 255)))
        using (var fa = new Font("Arial", 8))
        using (var ba = new SolidBrush(Color.FromArgb(170, 255, 255, 255)))
            for (double pr = Math.Ceiling(bot / step) * step; pr <= top; pr += step)
            { float y = Y(pr); g.DrawLine(grid, clip.Left, y, clip.Right, y); g.DrawString(pr.ToString("0", IC), fa, ba, clip.Right + 6, y - 7); }
        for (int i = from; i <= to; i++)
        {
            float x = clip.Left + (i - from + 1) * cw;
            var col = f.C[i] >= f.O[i] ? Color.FromArgb(0x26, 0xA6, 0x9A) : Color.FromArgb(0xEF, 0x53, 0x50);
            using var pen = new Pen(col, 1f);
            g.DrawLine(pen, x, Y(f.H[i]), x, Y(f.L[i]));
            float y1 = Y(Math.Max(f.O[i], f.C[i])), y2 = Y(Math.Min(f.O[i], f.C[i]));
            using var br = new SolidBrush(col);
            g.FillRectangle(br, x - cw * 0.35f, y1, Math.Max(1, cw * 0.7f), Math.Max(1, y2 - y1));
        }
        using (var fnt = new Font("Arial", 8, FontStyle.Bold))
            ConfluencePainter.Paint(g, clip, Y, X, zones, Color.FromArgb(0x26, 0xA6, 0x9A), Color.FromArgb(0xEF, 0x53, 0x50), fnt, cw / 2);
        using (var pn = new Pen(Color.FromArgb(200, 255, 255, 255), 1f) { DashStyle = DashStyle.Dot })
            g.DrawLine(pn, clip.Left, Y(f.C[last]), clip.Right, Y(f.C[last]));
        using (var ft = new Font("Arial", 9, FontStyle.Bold))
        using (var bt = new SolidBrush(Color.White))
            g.DrawString("NQZ26 · M30 cả cửa sổ 30 ngày · Session Zones — vùng hợp lưu + hộp HVN chờ · " + title, ft, bt, 6, 4);
        bmp.Save(path, ImageFormat.Png);
    }

    static void ConfluenceTests()
    {
        ConfluenceHandCases();
        NearestPerSideCases();
        var f = LoadFixture("hl_", "hl_expected.json", 0.25, HlDir());
        if (f == null) { Check(false, "doc fixture vung hop luu", HlDir()); return; }
        ConfluenceFixture(f);
        DeltaLevelHandCases();
        ConfluenceNearHandCases(f);
        SpliceFixture();
        ConfluenceInvariance(f);
        ConfluenceRender(f);
    }
}
