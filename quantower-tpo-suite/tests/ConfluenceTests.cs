// Test lớp "Vùng hợp lưu" (Confluence) — research/hop_luu_sr_vp_2026-12-07/SPEC.md.
//   [8a] ca dựng tay: biên (ví dụ 50–100 × 55–80 ⇒ 50–80 + bản đối xứng), nhãn +n, U = NaN, SideOf = 0, Telegram
//   [8b] C# = Python (hl_ref.py) trên 24 ca NQZ26 thật   [8c] bất biến khung chart + bộ đệm   [8d] render PNG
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

    static void ConfluenceHandCases()
    {
        Console.WriteLine("\n[8a] Vung hop luu - ca dung tay");
        var p = new StrongZoneParams();
        // Ví dụ của người dùng: HVN tuần 50–100, 5 đỉnh 55–80, giá ở dưới. U = 100 ⇒ wmin 20, wmax 45.
        var c = Cl(55, 80, 50, 100, "hvn_w");
        var (lo, hi) = Confluence.Bounds(c, -1, 100, 0.25, p);
        Check(lo == 50 && hi == 80, "khang cu: HVN 50-100 x dinh 55-80 -> 50-80", $"{lo}-{hi}");
        // Đối xứng: hỗ trợ, đáy 20–45, HVN 0–50, giá ở trên ⇒ 20–50
        (lo, hi) = Confluence.Bounds(Cl(20, 45, 0, 50, "hvn_w"), 1, 100, 0.25, p);
        Check(lo == 20 && hi == 50, "ho tro doi xung: HVN 0-50 x day 20-45 -> 20-50", $"{lo}-{hi}");
        // Kẹp wmax tính từ mép xa: HVN rất rộng 0–100, đỉnh 70–80 ⇒ 35–80 (0,45 U)
        (lo, hi) = Confluence.Bounds(Cl(70, 80, 0, 100, "hvn_w"), -1, 100, 0.25, p);
        Check(lo == 35 && hi == 80, "kep be rong toi da 0,45U tu mep xa", $"{lo}-{hi}");
        // Cụm hẹp + VP là đường trong lõi ⇒ nới về phía giá đủ wmin, mép xa giữ nguyên
        (lo, hi) = Confluence.Bounds(Cl(75, 80, 78, 78, "vah_d"), -1, 100, 0.25, p);
        Check(lo == 60 && hi == 80, "cum hep -> noi ve phia gia du 0,20U, mep xa giu", $"{lo}-{hi}");
        (lo, hi) = Confluence.Bounds(Cl(75, 80, 78, 78, "vah_d"), 1, 100, 0.25, p);
        Check(lo == 75 && hi == 95, "cum hep, ho tro -> mep duoi = day, noi len 0,20U", $"{lo}-{hi}");
        // VP ngoài mép xa (chỉ chạm) ⇒ không nới
        (lo, hi) = Confluence.Bounds(Cl(55, 80, 85, 120, "hvn_d"), -1, 100, 0.25, p);
        Check(lo == 55 && hi == 80, "HVN nam ngoai mep xa -> vung = loi cum", $"{lo}-{hi}");
        // VWAP không nằm trên tick ⇒ mép gần làm tròn RA ngoài
        (lo, hi) = Confluence.Bounds(Cl(60, 80, 52.33, 52.33, "vwap_d"), -1, 100, 0.25, p);
        Check(lo == 52.25 && hi == 80, "VWAP 52,33 -> mep duoi lam tron xuong 52,25", $"{lo}-{hi}");

        // Nhãn: gộp HVN ngày + tuần, cắt +n
        Check(Confluence.CompText(new[] { "hvn_w", "hvn_d", "vah_d" }, p) == "HVN ngày + tuần + VAH hôm qua", "nhan: gop HVN ngay + tuan");
        string t = Confluence.CompText(new[] { "hvn_w", "hvn_d", "poc_w", "vah_w", "val_d", "vwap_d" }, p);
        Check(t == "HVN ngày + tuần + POC tuần trước + VAH tuần trước +2", "nhan: 5 cum tu -> 3 + '+2'", t);
        Check(Confluence.CompText(new[] { "hvn_d" }, p) == "HVN ngày" && Confluence.CompText(new[] { "hvn_w" }, p) == "HVN tuần", "nhan: mot HVN giu ten rieng");
        Check(Confluence.LabelOf(-1, 4, "HVN ngày + VAH hôm qua") == "Kháng cự · 4 lần · HVN ngày + VAH hôm qua", "nhan day du");

        // U = NaN ⇒ không có vùng; SideOf = 0 ⇒ bỏ cụm
        var rNaN = new HlResult { U = double.NaN, Clusters = { Cl(55, 80, 50, 100, "hvn_w") } };
        Check(Confluence.Display(rNaN, 30, 0.25, p).Count == 0, "U = NaN -> khong co vung");
        var r0 = new HlResult { U = 100, J = 2, Closes = new[] { 60.0, 70.0, 65.0 }, Clusters = { Cl(55, 80, 50, 100, "hvn_w") } };
        Check(Confluence.Display(r0, 66, 0.25, p).Count == 0, "gia trong loi, chua nen nao dong ngoai (SideOf = 0) -> bo");
        r0.Closes = new[] { 40.0, 70.0, 65.0 };
        var sh = Confluence.Display(r0, 66, 0.25, p);
        Check(sh.Count == 1 && sh[0].Side == -1 && sh[0].Inside && sh[0].Lo == 50 && sh[0].Hi == 80, "gia trong loi, vao tu duoi -> khang cu 50-80, inside");
        // giá vượt lên ⇒ đổi vai thành hỗ trợ, biên đổi theo: lo = 55 (đáy... ở đây pmin), hi = min(100, 55+45) = 100
        sh = Confluence.Display(r0, 130, 0.25, p);
        Check(sh.Count == 1 && sh[0].Side == 1 && sh[0].Lo == 55 && sh[0].Hi == 100 && !sh[0].Inside && sh[0].Dist == 30,
              "gia vuot len -> doi vai ho tro 55-100", sh.Count > 0 ? $"{sh[0].Lo}-{sh[0].Hi} side {sh[0].Side}" : "rong");
        Check(sh[0].NearWidened, "ho tro da noi theo HVN -> mep gan net dut");
        // bán kính 4 U
        Check(Confluence.Display(r0, 500, 0.25, p).Count == 1 && Confluence.Display(r0, 500.25, 0.25, p).Count == 0, "mep gan cach 4,0U -> ve, 4,0025U -> khong");

        // Telegram: chỉ khi vùng đã thấy ở ngoài rồi vào trong; lần đầu chỉ ghi trạng thái
        var tr = new HlTouchTracker();
        var zOut = new HlZone { Lo = 50, Hi = 80, Pmin = 55, Pmax = 80, Side = -1, N = 5, Inside = false, Comp = "HVN tuần" };
        var zIn = new HlZone { Lo = 50, Hi = 80, Pmin = 55, Pmax = 80, Side = -1, N = 5, Inside = true, Comp = "HVN tuần" };
        Check(tr.Step(new[] { zIn }, "NQZ26", 0.25).Count == 0, "Telegram: lan tinh dau (gia da trong vung) -> khong gui");
        Check(tr.Step(new[] { zOut }, "NQZ26", 0.25).Count == 0 && tr.Step(new[] { zIn }, "NQZ26", 0.25).Count == 1, "Telegram: ngoai -> trong -> 1 tin");
        Check(tr.Step(new[] { zIn }, "NQZ26", 0.25).Count == 0, "Telegram: van trong -> khong gui them");
        var zIn2 = new HlZone { Lo = 45, Hi = 80, Pmin = 55, Pmax = 80, Side = -1, N = 5, Inside = true };
        tr.Step(new[] { zOut }, "NQZ26", 0.25);
        Check(Confluence.StateKey("NQZ26", zIn2, 0.25) == Confluence.StateKey("NQZ26", zOut, 0.25), "khoa theo mep xa + phia (mep gan doi van cung vung)");
        var tr2 = new HlTouchTracker(); tr2.Step(new HlZone[0], "NQZ26", 0.25);
        Check(tr2.Step(new[] { zIn }, "NQZ26", 0.25).Count == 0, "vung moi xuat hien ma gia da trong -> khong gui");
        var day = new DateTime(2026, 12, 3, 22, 0, 0);
        Check(Confluence.AlertKey("NQZ26", zIn, 0.25, day) != Confluence.AlertKey("NQZ26", zIn, 0.25, day.AddDays(1)), "khoa file khac nhau giua hai phien");
        string msg = Confluence.AlertText("NQZ26", new HlZone { Lo = 27532, Hi = 27560, Side = -1, N = 4, Comp = "VAH hôm qua" }, x => x.ToString("0.##", IC));
        Check(msg == "NQZ26: giá chạm vùng kháng cự 27532–27560 – 4 lần + VAH hôm qua, canh sell", "mau tin Telegram", msg);
        var now = new DateTime(2026, 12, 3, 10, 0, 0);
        Check(Confluence.IsLive(now.AddMinutes(-20), now) && !Confluence.IsLive(now.AddMinutes(-40), now), "chi gui khi du lieu live (nen M30 cuoi <= 35')");
        var line = Confluence.SummaryLine(new List<HlZone> { new HlZone { Lo = 1, Hi = 2, Side = 1, Dist = 5 }, new HlZone { Lo = 9, Hi = 10, Side = -1, Dist = 2 } }, x => x.ToString("0", IC));
        Check(line == "Vùng hợp lưu: R 9–10 · S 1–2", "dong tom tat Telegram: gan gia truoc", line);
    }

    static bool SameNames(JsonElement e, IList<string> names) => e.EnumerateArray().Select(x => x.GetString()).SequenceEqual(names);

    static void ConfluenceFixture(Fx f)
    {
        Console.WriteLine("\n[8b] Vung hop luu - C# = Python tren 24 ca NQZ26");
        var p = new StrongZoneParams { SpliceJump = 0 };
        int ok = 0, n = 0;
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray())
        {
            n++;
            int last = cs.GetProperty("last").GetInt32(), start = cs.GetProperty("start").GetInt32();
            double now = cs.GetProperty("now").GetDouble();
            var errs = new List<string>();
            int st = StrongZones.CanonicalStart(f.T.GetRange(0, last + 1), p.HistoryDays);
            if (st != start) errs.Add($"start {st}≠{start}");
            var r = Confluence.Compute(Series(f, start, last, p), p);
            if (r.J + start != cs.GetProperty("j").GetInt32()) errs.Add("j");
            if (!Near(r.U, cs.GetProperty("u").GetDouble(), 1e-9)) errs.Add($"u {r.U}");
            // mức: so theo tập (tên, lo, hi)
            var le = cs.GetProperty("levels").EnumerateArray().Select(x => $"{x.GetProperty("name").GetString()}|{x.GetProperty("lo").GetDouble():0.000000}|{x.GetProperty("hi").GetDouble():0.000000}|{x.GetProperty("band").GetBoolean()}").OrderBy(x => x, StringComparer.Ordinal).ToList();
            var lc = r.Levels.Select(x => $"{x.Name}|{x.Lo:0.000000}|{x.Hi:0.000000}|{x.IsHvn}").OrderBy(x => x, StringComparer.Ordinal).ToList();
            if (!le.SequenceEqual(lc)) errs.Add($"levels C#={string.Join(";", lc)} PY={string.Join(";", le)}");
            var ce = cs.GetProperty("clusters").EnumerateArray().ToList();
            if (ce.Count != r.Clusters.Count) errs.Add($"so cum {r.Clusters.Count}≠{ce.Count}");
            else
                for (int k = 0; k < ce.Count; k++)
                {
                    var e = ce[k]; var c = r.Clusters[k];
                    bool good = Near(c.Pmin, e.GetProperty("pmin").GetDouble(), 1e-9) && Near(c.Pmax, e.GetProperty("pmax").GetDouble(), 1e-9)
                        && c.N == e.GetProperty("n").GetInt32() && c.NHigh == e.GetProperty("nhigh").GetInt32()
                        && c.Newest + start == e.GetProperty("newest").GetInt32() && c.Oldest + start == e.GetProperty("oldest").GetInt32()
                        && SameNames(e.GetProperty("names"), c.Names)
                        && Near(c.VpLo, e.GetProperty("vp_lo").GetDouble(), 1e-6) && Near(c.VpHi, e.GetProperty("vp_hi").GetDouble(), 1e-6);
                    if (!good) errs.Add($"cum {k}: {c.Pmin}-{c.Pmax} n{c.N} {string.Join("+", c.Names)} vp {c.VpLo}-{c.VpHi}");
                }
            var ze = cs.GetProperty("zones").EnumerateArray().ToList();
            var zs = Confluence.Display(r, now, f.Tick, p);
            if (ze.Count != zs.Count) errs.Add($"so vung {zs.Count}≠{ze.Count}");
            else
                for (int k = 0; k < ze.Count; k++)
                {
                    var e = ze[k]; var z = zs[k];
                    var pe = e.GetProperty("pts").EnumerateArray().Select(q => $"{q[0].GetInt32()}|{q[1].GetDouble():0.00}|{q[2].GetInt32()}").ToList();
                    var pc = z.Pts.Select(q => $"{q.I + start}|{q.Price:0.00}|{q.Kind}").ToList();
                    bool good = Near(z.Lo, e.GetProperty("lo").GetDouble(), 1e-9) && Near(z.Hi, e.GetProperty("hi").GetDouble(), 1e-9)
                        && z.Side == e.GetProperty("side").GetInt32() && z.Inside == e.GetProperty("inside").GetBoolean()
                        && Near(z.Dist, e.GetProperty("dist").GetDouble(), 1e-6) && z.N == e.GetProperty("n").GetInt32()
                        && SameNames(e.GetProperty("names"), z.Names) && z.Label == e.GetProperty("label").GetString()
                        && z.Oldest + start == e.GetProperty("oldest").GetInt32() && pe.SequenceEqual(pc);
                    if (!good) errs.Add($"vung {k}: C# {z.Lo}-{z.Hi} {z.Side} '{z.Label}' / PY {e.GetProperty("lo").GetDouble()}-{e.GetProperty("hi").GetDouble()} '{e.GetProperty("label").GetString()}'");
                }
            if (errs.Count == 0) ok++;
            else Console.WriteLine($"    {cs.GetProperty("when_utc").GetString()} now {now}: " + string.Join(" | ", errs));
        }
        Check(n == 24 && ok == n, "C# = Python: muc + cum + vung + nhan + diem quay dau", $"{ok}/{n}");
    }

    static void ConfluenceInvariance(Fx f)
    {
        Console.WriteLine("\n[8c] Vung hop luu - bat bien khung chart + bo dem");
        var p = new StrongZoneParams { SpliceJump = 0 };
        string Sig(HlResult r, List<HlZone> sh) => $"U={r.U:R}|" + string.Join(";", r.Clusters.Select(c => $"{c.Pmin:R},{c.Pmax:R},{c.N},{string.Join("+", c.Names)}"))
            + "||" + string.Join(";", sh.Select(z => $"{z.Lo:R},{z.Hi:R},{z.Side},{z.Label}"));
        int same = 0, total = 0;
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray().Where((x, i) => i % 4 == 0))
        {
            int last = cs.GetProperty("last").GetInt32(); total++;
            string a = null;
            foreach (int from in new[] { 0, 40, 100 })
            {
                if (from >= last - 50) continue;
                var t = f.T.GetRange(from, last + 1 - from);
                int st = from + StrongZones.CanonicalStart(t, p.HistoryDays);
                var r = Confluence.Compute(Series(f, st, last, p), p);
                var sig = Sig(r, Confluence.Display(r, f.C[last], f.Tick, p));
                if (a == null) a = sig; else if (a != sig) { a = "KHAC"; break; }
            }
            if (a != "KHAC") same++;
        }
        Check(total > 0 && same == total, "history bat dau khac nhau -> cat 35 ngay -> vung y het", $"{same}/{total}");
        // bộ đệm: cùng khoá ⇒ không tính lại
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
        int made = 0;
        foreach (var cs in f.Exp.RootElement.GetProperty("cases").EnumerateArray())
        {
            string when = cs.GetProperty("when_utc").GetString();
            if (!new[] { "2026-11-24 06:30", "2026-11-27 16:30", "2026-12-03 09:00" }.Contains(when) || cs.GetProperty("now").GetDouble() != f.C[cs.GetProperty("last").GetInt32()]) continue;
            int last = cs.GetProperty("last").GetInt32(), start = cs.GetProperty("start").GetInt32();
            var r = Confluence.Compute(Series(f, start, last, p), p);
            var zs = Confluence.Display(r, f.C[last], f.Tick, p);
            string path = Path.Combine(outDir, "nq_" + when.Replace(" ", "_").Replace(":", "") + ".png");
            RenderHl(f, last, zs, path, when + " UTC");
            made++;
            Check(File.Exists(path) && new FileInfo(path).Length > 5000, "render " + Path.GetFileName(path) + $" ({zs.Count} vung)");
        }
        Check(made == 3, "ve du 3 anh", $"{made}");
    }

    static void RenderHl(Fx f, int last, List<HlZone> zones, string path, string title)
    {
        const int W = 1400, H = 720, padR = 70;
        int from = Math.Max(0, last - 130), to = last;
        double top = double.MinValue, bot = double.MaxValue;
        for (int i = from; i <= to; i++) { top = Math.Max(top, f.H[i]); bot = Math.Min(bot, f.L[i]); }
        foreach (var z in zones) { top = Math.Max(top, z.Hi); bot = Math.Min(bot, z.Lo); }
        double m = (top - bot) * 0.06; top += m; bot -= m;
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
        double rng = top - bot, step = rng > 600 ? 100 : rng > 250 ? 50 : 25;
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
            g.FillRectangle(br, x - cw * 0.35f, y1, cw * 0.7f, Math.Max(1, y2 - y1));
        }
        using (var fnt = new Font("Arial", 8, FontStyle.Bold))
            ConfluencePainter.Paint(g, clip, Y, X, zones, Color.FromArgb(0x26, 0xA6, 0x9A), Color.FromArgb(0xEF, 0x53, 0x50), fnt, cw / 2);
        using (var pn = new Pen(Color.FromArgb(200, 255, 255, 255), 1f) { DashStyle = DashStyle.Dot })
            g.DrawLine(pn, clip.Left, Y(f.C[last]), clip.Right, Y(f.C[last]));
        using (var ft = new Font("Arial", 9, FontStyle.Bold))
        using (var bt = new SolidBrush(Color.White))
            g.DrawString("NQZ26 · M30 · Session Zones — vùng hợp lưu · " + title, ft, bt, 6, 4);
        bmp.Save(path, ImageFormat.Png);
    }

    static void ConfluenceTests()
    {
        ConfluenceHandCases();
        var f = LoadFixture("hl_", "hl_expected.json", 0.25, HlDir());
        if (f == null) { Check(false, "doc fixture vung hop luu", HlDir()); return; }
        ConfluenceFixture(f);
        ConfluenceInvariance(f);
        ConfluenceRender(f);
    }
}
