// Test LỚP GẦN + bộ chặn chỗ nối theo lịch — research/hop_luu_sr_vp_2026-12-07/SPEC.md §0c (2026-12-24).
//   [8e] delta level dựng tay   [8f] cụm lớp gần: điều kiện thành vùng, không lọt vào lớp 30 ngày / hộp chờ, thứ tự giữ vùng, chỗ nối
//   [8g] chỗ nối hợp đồng: C# = splice_ref.py trên /NQ thô 18/06 → 24/12/2026 + ca dựng tay root_of / third_friday / in_roll_window
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using TpoSuite;

static partial class Tests
{
    // Một nến M30 duy nhất, mỗi hàng 8 tick (2 điểm NQ) đúng một mức giá; deltas[k] = delta của hàng r0 + k (null ⇒ không có delta).
    static SzSeries DeltaBar(double[] deltas, int r0 = 100, bool withDelta = true)
    {
        const double tick = 0.25;
        var lv = new List<KeyValuePair<double, double>>(); var dl = new List<KeyValuePair<double, double>>();
        for (int k = 0; k < deltas.Length; k++)
        {
            double px = (r0 + k) * 8 * tick;
            lv.Add(new KeyValuePair<double, double>(px, 10)); dl.Add(new KeyValuePair<double, double>(px, deltas[k]));
        }
        double lo = r0 * 2.0, hi = (r0 + deltas.Length) * 2.0;
        var t = new List<DateTime> { new DateTime(2026, 12, 1, 0, 0, 0) };
        return new SzSeries(t, new List<double> { lo }, new List<double> { hi }, new List<double> { lo }, new List<double> { hi }, new List<double> { 10 },
                            i => lv, tick, 2 * tick, new StrongZoneParams(), withDelta ? i => dl : null);
    }

    static string DlText(List<(double lo, double hi, int sign, double x)> r) => string.Join(" ; ", r.Select(q => $"{q.lo}-{q.hi} {(q.sign < 0 ? "sell" : "buy")} x{q.x:R}"));

    static void DeltaLevelHandCases()
    {
        Console.WriteLine("\n[8e] Delta level - ca dung tay (hang 8 tick, hang r phu gia 2r .. 2r + 1,75)");
        var p = new StrongZoneParams();
        // 12 hàng r = 100..111. VAH = 214 (hàng 107 lo = 214 không > VAH ⇒ trong vùng), VAL = 208 (hàng 103 hi = 207,75 < 208 ⇒ đầu dưới).
        // |delta| sắp: 1 1 1 1 1 2 | 4 4 4 8 9 100 ⇒ 12 hàng (chẵn) ⇒ trung vị = (2 + 4) / 2 = 3 ⇒ ngưỡng 9.
        var dA = new double[] { -1, 1, -1, 1, 1, -2, 100, -4, -9, 4, 8, 4 };
        var r = StrongZones.DeltaLevels(DeltaBar(dA), 0, 0, 214, 208, p);
        Check(r.Count == 1 && r[0].lo == 216 && r[0].hi == 217.75 && r[0].sign == -1 && r[0].x == 3.0,
              "so hang chan -> trung vi = TB hai gia tri giua (3); |delta| = dung 3,0 x trung vi -> la delta level; buy 8 < 9 -> khong", DlText(r));
        Check(!r.Any(q => q.lo == 212), "hang delta +100 nam trong vung gia tri -> bi bo (du rat lon)");
        // Hoà: hai hàng sell −20 ở đầu dưới (r = 100 và 102) ⇒ lấy hàng giá thấp hơn (200). Trung vị: 1 1 1 2 4 4 4 8 9 20 20 100 ⇒ 4, ngưỡng 12.
        var dB = new double[] { -20, 1, -20, 1, 1, -2, 100, -4, -9, 4, 8, 4 };
        r = StrongZones.DeltaLevels(DeltaBar(dB), 0, 0, 214, 208, p);
        Check(r.Count == 1 && r[0].lo == 200 && r[0].hi == 201.75 && r[0].sign == -1 && r[0].x == 5.0, "hoa |delta| -> hang gia thap hon", DlText(r));
        // Thứ tự trả: trên sell, trên buy, dưới sell, dưới buy
        var dC = new double[] { -30, 30, 1, 1, 1, 1, 1, 1, 1, 1, -30, 30 };
        r = StrongZones.DeltaLevels(DeltaBar(dC), 0, 0, 214, 208, p);
        Check(r.Count == 4 && r[0].lo == 220 && r[0].sign == -1 && r[1].lo == 222 && r[1].sign == 1 && r[2].lo == 200 && r[2].sign == -1 && r[3].lo == 202 && r[3].sign == 1,
              "moi dau moi phe toi da mot hang, thu tu: tren sell, tren buy, duoi sell, duoi buy", DlText(r));
        // VAH / VAL bao trọn profile ⇒ mọi hàng trong vùng giá trị ⇒ rỗng
        Check(StrongZones.DeltaLevels(DeltaBar(dA), 0, 0, 300, 100, p).Count == 0, "moi hang trong vung gia tri -> rong");
        // dưới 10 hàng ⇒ rỗng (dù có hàng delta rất lớn ngoài vùng giá trị)
        var d9 = new double[] { -500, 1, 1, 1, 1, 1, 1, 1, 500 };
        Check(StrongZones.DeltaLevels(DeltaBar(d9), 0, 0, 214, 202, p).Count == 0, "duoi 10 hang -> rong");
        var d10 = new double[] { -500, 1, 1, 1, 1, 1, 1, 1, 1, 500 };
        Check(StrongZones.DeltaLevels(DeltaBar(d10), 0, 0, 214, 202, p).Count == 2, "du 10 hang -> co delta level (doi chung cho ca 'duoi 10 hang')");
        // hàng delta = 0 vẫn "có mặt" và vào trung vị: 10 hàng, 6 hàng 0 ⇒ trung vị 0 ⇒ rỗng
        var dZ = new double[] { -50, 0, 0, 0, 0, 0, 0, 1, 1, 50 };
        Check(StrongZones.DeltaLevels(DeltaBar(dZ), 0, 0, 214, 202, p).Count == 0, "hang delta 0 van tinh vao trung vi (trung vi 0 -> rong)");
        // không có delta theo giá ⇒ rỗng
        Check(StrongZones.DeltaLevels(DeltaBar(dA, withDelta: false), 0, 0, 214, 208, p).Count == 0, "khong co delta theo gia -> rong");
        // chia sàn với tick âm (hàm chung): tick −1 thuộc hàng −1, không phải hàng 0
        var s0 = new SzSeries(new List<DateTime> { new DateTime(2026, 1, 1) }, new List<double> { 0 }, new List<double> { 0 }, new List<double> { 0 }, new List<double> { 0 },
                              null, null, 0.25, 0.5, p, i => new[] { new KeyValuePair<double, double>(-0.25, 3), new KeyValuePair<double, double>(0, 5) });
        var (rows, dd) = s0.DeltaRowsOver(0, 0, 8);
        Check(rows.SequenceEqual(new long[] { -1, 0 }) && dd.SequenceEqual(new double[] { 3, 5 }), "gom hang bang chia SAN (tick -1 -> hang -1)");
    }

    // Compute với danh sách mức tự đặt (nạp sẵn vào bộ đệm mức theo đúng khoá của Confluence.Compute).
    static HlResult ComputeWithLevels(Fx f, int start, int last, StrongZoneParams p, List<SzLevel> lv)
    {
        var s = Series(f, start, last, p);
        int a0 = s.Days[s.DayOf[s.N - 1]].a;
        string key = "hl3:" + s.T[0].Ticks + ":" + a0 + ":" + s.T[a0].Ticks + ":" + p.Fingerprint();
        var ten = new Dictionary<string, string> { ["w0"] = "tuần này", ["w1"] = "tuần trước", ["w2"] = "tuần 16/11", ["w3"] = "tuần 09/11", ["d1"] = "hôm qua", ["d2"] = "ngày 25/11" };
        var cache = new Dictionary<string, (List<SzLevel> lv, bool apx, Dictionary<string, string> ten)> { [key] = (lv, false, ten) };
        return Confluence.Compute(s, p, cache);
    }

    static SzLevel CopyLv(SzLevel x) => new SzLevel
    {
        Name = x.Name, Lo = x.Lo, Hi = x.Hi, IsHvn = x.IsHvn, Peak = x.Peak, Mass = x.Mass, End = x.End, Src = x.Src,
        BufLo = x.BufLo, BufHi = x.BufHi, Lon = x.Lon, Noi = x.Noi, NearOnly = x.NearOnly, FreshOnly = x.FreshOnly, X = x.X,
    };

    static void ConfluenceNearHandCases(Fx f)
    {
        Console.WriteLine("\n[8f] Lop gan - ca dung tay");
        var p = new StrongZoneParams { SpliceJump = 0 };
        var cases = f.Exp.RootElement.GetProperty("cases").EnumerateArray().ToList();
        // ca có hộp chờ + cụm lớp gần: 25/11 03:00
        var cs = cases.First(c => c.GetProperty("when_utc").GetString() == "2026-11-25 03:00");
        int last = cs.GetProperty("last").GetInt32(), start = cs.GetProperty("start").GetInt32();
        var r = Confluence.Compute(Series(f, start, last, p), p);
        Check(r.Fresh.Count > 0 && r.Clusters.Count > 0 && r.NearClusters.Count > 0, "ca 25/11 03:00 co cum 30 ngay, hop cho va cum lop gan",
              $"{r.Clusters.Count} / {r.Fresh.Count} / {r.NearClusters.Count}");

        // (1) mọi mức đánh dấu NearOnly ⇒ không còn cụm 30 ngày, không còn hộp chờ (lớp gần vẫn chạy)
        var allNear = r.Levels.Select(CopyLv).ToList(); foreach (var x in allNear) x.NearOnly = true;
        var rA = ComputeWithLevels(f, start, last, p, allNear);
        Check(ReferenceEquals(rA.Levels, allNear) && rA.Clusters.Count == 0 && rA.Fresh.Count == 0 && rA.NearClusters.Count == r.NearClusters.Count,
              "muc lop gan (NearOnly) khong tao vung 30 ngay, khong thanh hop cho; cum lop gan khong doi", $"{rA.Clusters.Count} / {rA.Fresh.Count} / {rA.NearClusters.Count}");
        // (1b) chỉ hộp chờ bị đánh dấu NearOnly ⇒ đúng hộp đó mất, cụm 30 ngày giữ nguyên
        var fz = r.Fresh[0];
        var oneNear = r.Levels.Select(CopyLv).ToList();
        foreach (var x in oneNear) if (x.Name == fz.Name && x.Lo == fz.Lo && x.Hi == fz.Hi) x.NearOnly = true;
        var rB = ComputeWithLevels(f, start, last, p, oneNear);
        Check(rB.Fresh.Count == r.Fresh.Count - 1 && rB.Clusters.Count == r.Clusters.Count, "hop HVN danh dau lop gan -> khong xet hop cho");

        // (2) cụm lớp gần chỉ chạm POC / VWAP mọi kỳ + VAH / VAL tuần đã đóng ⇒ không thành vùng
        var nc = r.NearClusters[0];
        double mid = Math.Round((nc.Pmin + nc.Pmax) / 2 * 4) / 4;
        SzLevel Ln(string nm, bool near = false, bool hvn = false) => new SzLevel { Name = nm, Lo = mid, Hi = hvn ? mid + 5 : mid, IsHvn = hvn, NearOnly = near, End = 0, Lon = hvn, Noi = hvn };
        bool HasNc(HlResult x) => x.NearClusters.Any(c => c.Pmin == nc.Pmin && c.Pmax == nc.Pmax);
        var weak = new List<SzLevel> { Ln("poc_w1"), Ln("vwap_w1"), Ln("vah_w1"), Ln("val_w2"), Ln("poc_d1"), Ln("vwap_d1"), Ln("vah_w3") };
        Check(!HasNc(ComputeWithLevels(f, start, last, p, weak)), "cum lop gan chi cham POC / VWAP / VAH-VAL tuan da dong -> khong thanh vung");
        foreach (var (extra, what) in new[] { (Ln("vah_w0", true), "VAH tuan nay"), (Ln("val_d2", true), "VAL ngay ky gan"), (Ln("vah_d1"), "VAH hom qua (muc cu)"),
                                              (Ln("dbuy_d1", true), "delta level"), (Ln("hvn_w2", false, true), "HVN tuan da dong") })
        {
            var lv = weak.Select(CopyLv).ToList(); lv.Add(extra);
            var rx = ComputeWithLevels(f, start, last, p, lv);
            var c = rx.NearClusters.FirstOrDefault(q => q.Pmin == nc.Pmin && q.Pmax == nc.Pmax);
            Check(c != null && c.NearLayer && c.Names.Contains("poc_w1") && c.Names.Contains(extra.Name),
                  $"them {what} -> thanh cum lop gan, ten gom ca muc di kem (POC tuan truoc...)", c == null ? "khong co" : string.Join("+", c.Names));
        }
        // (2b) HVN ngày của tuần cũ (FreshOnly): không biến cụm yếu thành vùng, nhưng giá đã rời đi và chưa quay lại thì thành hộp chờ
        {
            var fo = r.Levels.Where(x => x.FreshOnly).ToList();
            Check(fo.Count > 0 && fo.All(x => x.IsHvn && !x.NearOnly && x.Name.StartsWith("hvn_d")), "co HVN ngay cua phien tuan cu, chi danh cho hop cho", $"{fo.Count}");
            var e = Ln("hvn_d9", false, true); e.FreshOnly = true;
            var lv = weak.Select(CopyLv).ToList(); lv.Add(e);
            Check(!HasNc(ComputeWithLevels(f, start, last, p, lv)), "HVN ngay tuan cu khong bien cum yeu thanh vung hop luu");
            var pOff = p.Clone(); pOff.HlFreshDays = 0; int more = 0, bad = 0;
            foreach (var c1 in cases)
            {
                int la = c1.GetProperty("last").GetInt32(), sa = c1.GetProperty("start").GetInt32(); double nw = c1.GetProperty("now").GetDouble();
                var on = Confluence.Compute(Series(f, sa, la, p), p); var off = Confluence.Compute(Series(f, sa, la, pOff), pOff);
                string Hl(HlResult q, StrongZoneParams pp) => string.Join(";", Confluence.Display(q, nw, f.Tick, pp).Where(z => z.Kind == "hl").Select(z => $"{z.Lo:R}-{z.Hi:R} {z.Label}"));
                if (Hl(on, p) != Hl(off, pOff)) bad++;
                more += on.Fresh.Count - off.Fresh.Count;
                foreach (var q in on.Fresh)        // hộp "chưa quay lại": từ lúc rời đi tới nến đã đóng cuối không nến nào chạm hộp
                    if (q.State == "moi") for (int i = q.Away + 1; i <= on.J; i++) if (f.H[sa + i] >= q.Lo && f.L[sa + i] <= q.Hi) { bad++; break; }
            }
            Check(bad == 0 && more > 0, "28 ca: them hop cho cua tuan cu, vung hop luu khong doi, hop 'chua quay lai' that su chua bi cham", $"them {more} hop, {bad} loi");
        }
        // HlNearMin = 0 ⇒ không có cụm lớp gần
        var p0 = p.Clone(); p0.HlNearMin = 0;
        Check(Confluence.Compute(Series(f, start, last, p0), p0).NearClusters.Count == 0, "HlNearMin = 0 -> tat lop gan");

        // (3) Display: vùng lớp gần THẮNG hộp chờ chồng nó; vùng 30 ngày THẮNG vùng lớp gần sát nó (dù lớp gần nhiều lần, nhiều tên hơn)
        var ncl = new HlCluster { Pmin = 205, Pmax = 220, VpLo = 200, VpHi = 200, N = 2, Names = new List<string> { "val_d1" }, NearLayer = true };
        var rr = new HlResult { U = 100, J = 2, Closes = new[] { 40.0, 40.0, 40.0 }, KyTen = KyMau, NearClusters = { ncl },
                                Fresh = { new HlFresh { Name = "hvn_w1", Lo = 195, Hi = 240, State = "moi", Dir = -1 } } };
        var sh = Confluence.Display(rr, 20, 0.25, p);
        Check(sh.Count == 1 && sh[0].Kind == "hl" && sh[0].NearLayer && sh[0].Label == "Kháng cự · 2 lần · VAL hôm qua",
              "vung lop gan thang hop HVN cho chong no", string.Join(" | ", sh.Select(z => z.Label)));
        var c30 = Cl(55, 80, 50, 100, "hvn_w1");
        var nbig = new HlCluster { Pmin = 85, Pmax = 100, VpLo = 85, VpHi = 100, N = 9, Band = true, Names = new List<string> { "hvn_w0", "vah_w0", "dsell_d1" }, NearLayer = true };
        rr = new HlResult { U = 100, J = 2, Closes = new[] { 40.0, 40.0, 40.0 }, KyTen = KyMau, Clusters = { c30 }, NearClusters = { nbig } };
        sh = Confluence.Display(rr, 20, 0.25, p);
        Check(sh.Count == 1 && !sh[0].NearLayer && sh[0].Lo == 50 && sh[0].Hi == 85, "vung 30 ngay thang vung lop gan sat no (lop gan 9 lan, 3 ten van thua)",
              string.Join(" | ", sh.Select(z => $"{z.Lo}-{z.Hi} {z.Label}")));
        rr.Clusters.Clear();
        sh = Confluence.Display(rr, 20, 0.25, p);
        Check(sh.Count == 1 && sh[0].NearLayer && sh[0].Label == "Kháng cự · 9 lần · HVN/VAH tuần này + delta sell hôm qua", "khong co vung 30 ngay -> vung lop gan duoc ve, nhan co 'delta sell'",
              sh.Count > 0 ? sh[0].Label : "rong");

        // (4) kỳ ngày nằm trước chỗ nối hợp đồng không phát mức lớp gần. Thứ Hai 07/12 → thứ Sáu 11/12/2026 (cửa sổ đổi hợp đồng NQ 09/12 → 18/12),
        //     giá nhảy 100 → 101 (1 %) lúc mở phiên thứ Tư 09/12 ⇒ chỗ nối với root NQ. Phiên đang chạy = thứ Sáu ⇒ d1 = thứ Năm, d2 = thứ Tư, d3 = thứ Ba.
        var t = new List<DateTime>(); var o = new List<double>(); var h = new List<double>(); var l = new List<double>(); var cl = new List<double>();
        var lvOf = new List<List<KeyValuePair<double, double>>>(); var dlOf = new List<List<KeyValuePair<double, double>>>();
        var t0 = new DateTime(2026, 12, 7, 0, 0, 0);
        for (int dd = 0; dd < 5; dd++)
            for (int k = 0; k < 20; k++)
            {
                double px = dd >= 2 ? 101 : 100;
                t.Add(t0.AddDays(dd).AddMinutes(30 * k)); o.Add(px); h.Add(px + 0.5); l.Add(px - 0.5); cl.Add(px);
                var a = new List<KeyValuePair<double, double>>(); var b = new List<KeyValuePair<double, double>>();
                for (int q = -5; q <= 5; q++) { double pr = Math.Round(px + q * 0.1, 1); a.Add(new(pr, 10 - Math.Abs(q))); b.Add(new(pr, q == 5 ? -40 : q)); }
                lvOf.Add(a); dlOf.Add(b);
            }
        List<string> NearNames(StrongZoneParams pp)
        {
            var s = new SzSeries(t, o, h, l, cl, null, i => lvOf[i], 0.1, 0.2, pp, i => dlOf[i]);
            var lv = Confluence.Levels(s, s.DayOf[s.N - 1], pp, out _, out _);
            return lv.Where(x => x.NearOnly).Select(x => x.Name).ToList();
        }
        var pSp = new StrongZoneParams { SpliceRoot = "NQ", SpliceJump = 0.5, DltRowTicks = 1 };
        var pNo = pSp.Clone(); pNo.SpliceJump = 0;
        var withSp = NearNames(pSp); var noSp = NearNames(pNo);
        Check(noSp.Contains("vah_d3") && noSp.Contains("val_d3") && noSp.Contains("vah_d2"), "khong co cho noi -> ky ngay d2, d3 deu phat VAH / VAL lop gan", string.Join(",", noSp));
        Check(withSp.Contains("vah_d2") && !withSp.Any(x => x.EndsWith("_d3")), "cho noi 09/12 (NQ, theo lich) -> ky ngay truoc cho noi (thu Ba) khong phat muc lop gan",
              string.Join(",", withSp));
        Check(withSp.Any(x => x.StartsWith("dsell_") || x.StartsWith("dbuy_")), "delta level cua ky gan co mat (hang 1 tick, 11 hang)", string.Join(",", withSp));
    }

    static void SpliceFixture()
    {
        Console.WriteLine("\n[8g] Cho noi hop dong - C# = splice_ref.py tren /NQ tho 18/06 -> 24/12/2026");
        string dir = HlDir();
        string csv = Path.Combine(dir, "splice_nq_m30.csv"), js = Path.Combine(dir, "splice_expected.json");
        if (!File.Exists(csv) || !File.Exists(js)) { Check(false, "doc fixture cho noi", dir); return; }
        var t = new List<DateTime>(); var o = new List<double>(); var c = new List<double>();
        foreach (var line in File.ReadLines(csv).Skip(1))
        {
            var x = line.Split(',');
            t.Add(DateTime.ParseExact(x[1], "yyyy-MM-dd HH:mm:ss", IC)); o.Add(double.Parse(x[2], IC)); c.Add(double.Parse(x[3], IC));
        }
        using var doc = JsonDocument.Parse(File.ReadAllText(js));
        var root = doc.RootElement;
        double jump = root.GetProperty("jump").GetDouble();
        var pp = root.GetProperty("params");
        var p = new StrongZoneParams();
        Check(Near(pp.GetProperty("SpliceMinGapMin").GetDouble(), p.SpliceMinGapMin, 0) && Near(pp.GetProperty("SpliceMaxGapMin").GetDouble(), p.SpliceMaxGapMin, 0)
              && Near(pp.GetProperty("SpliceRollPct").GetDouble(), p.SpliceRollPct, 1e-15) && pp.GetProperty("SpliceRollDays").GetInt32() == p.SpliceRollDays
              && root.GetProperty("quarterly").EnumerateArray().Select(x => x.GetString()).SequenceEqual(ZonePolicy.QuarterlyRoots),
              "hang so cho noi + danh sach goc quy C# = Python");
        Check(jump == 20.0 * 10 * 0.25 && root.GetProperty("root").GetString() == "NQ", "fixture: root NQ, jump 50 (= nguong cu 20 x 10 x tick)");

        List<int> Exp(string k) => root.GetProperty(k).EnumerateArray().Select(x => x.GetProperty("i").GetInt32()).ToList();
        List<int> BySeries(string rt) { var ps = new StrongZoneParams { SpliceRoot = rt, SpliceJump = jump }; return new SzSeries(t, o, o, c, c, null, null, 0.25, 0.5, ps).Splices.ToList(); }
        List<int> ByLast(string rt) { var res = new List<int>(); for (int i = 1; i < t.Count; i++) if (ProfileEngine.LastSpliceIndex(t, o, c, i, i, jump, root: rt) == i) res.Add(i); return res; }
        var eNew = Exp("splices"); var eOld = Exp("splices_old");
        var sNew = BySeries("NQ"); var sOld = BySeries(""); var lNew = ByLast("NQ"); var lOld = ByLast(""); var lNull = ByLast(null);
        Check(sNew.SequenceEqual(eNew) && lNew.SequenceEqual(eNew), $"luat moi (root NQ): SzSeries + LastSpliceIndex = Python ({eNew.Count} cho noi)",
              $"C# {string.Join(",", sNew)} / {string.Join(",", lNew)} PY {string.Join(",", eNew)}");
        Check(sOld.SequenceEqual(eOld) && lOld.SequenceEqual(eOld) && lNull.SequenceEqual(eOld), $"luat cu (root rong / khong truyen): = Python ({eOld.Count} lan)",
              $"C# {string.Join(",", sOld)} PY {string.Join(",", eOld)}");
        var rolls = root.GetProperty("rolls_true").EnumerateArray().Select(x => DateTime.ParseExact(x.GetString(), "yyyy-MM-dd HH:mm:ss", IC)).ToList();
        Check(rolls.Count == 2 && rolls.All(rt => sNew.Any(i => t[i] == rt)), "hai cho noi that (14/09 22:00, 13/12 23:00) co trong ket qua luat moi");
        Check(!rolls.All(rt => sOld.Any(i => t[i] == rt)), "luat cu bo sot cho noi that cuoi tuan 13/12 (doi chung)");
        var sNo = new SzSeries(t, o, o, c, c, null, null, 0.25, 0.5, new StrongZoneParams { SpliceRoot = "NQ", SpliceJump = 0 }).Splices;
        Check(sNo.Count == 0 && ProfileEngine.LastSpliceIndex(t, o, c, 0, t.Count - 1, 0, root: "NQ") == -1, "SpliceJump = 0 (mot hop dong) -> khong co cho noi ke ca root NQ");

        int bad = 0; var why = new List<string>();
        foreach (var x in root.GetProperty("root_of").EnumerateArray())
        {
            string inp = x[0].GetString(), exp = x[1].GetString(), got = ZonePolicy.RootOf(inp);
            if (got != exp) { bad++; why.Add($"'{inp}' -> '{got}' (PY '{exp}')"); }
        }
        if (ZonePolicy.RootOf(null) != "") { bad++; why.Add("null"); }
        Check(bad == 0, "RootOf = root_of (Python) tren cac ca dung tay + null", string.Join("; ", why));
        bad = 0; why.Clear();
        foreach (var x in root.GetProperty("third_friday").EnumerateArray())
        {
            var got = ZonePolicy.ThirdFriday(x[0].GetInt32(), x[1].GetInt32()).ToString("yyyy-MM-dd", IC);
            if (got != x[2].GetString()) { bad++; why.Add($"{x[0]}/{x[1]} -> {got}"); }
        }
        Check(bad == 0, "ThirdFriday = third_friday (Python) 2026-2028", string.Join("; ", why));
        bad = 0; why.Clear();
        foreach (var x in root.GetProperty("in_roll_window").EnumerateArray())
        {
            var tt = DateTime.ParseExact(x[0].GetString(), "yyyy-MM-dd HH:mm", IC);
            bool got = ZonePolicy.InRollWindow(tt, p.SpliceRollDays);
            if (got != x[1].GetBoolean()) { bad++; why.Add($"{x[0]} -> {got}"); }
        }
        Check(bad == 0, "InRollWindow = in_roll_window (Python), hai dau deu tinh, sang nam ke", string.Join("; ", why));
        // IsSplice dựng tay
        var a = new DateTime(2026, 12, 11, 21, 0, 0);
        Check(ZonePolicy.IsSplice(a, new DateTime(2026, 12, 13, 23, 0, 0), 25600, 25500, "NQ", 50), "NQ: nghi cuoi tuan 50h trong cua so + nhay 0,39 % -> cho noi (khong tran khoang nghi)");
        Check(!ZonePolicy.IsSplice(a, new DateTime(2026, 12, 13, 23, 0, 0), 25570, 25500, "NQ", 50), "NQ: nhay 0,27 % < 0,3 % -> khong");
        Check(!ZonePolicy.IsSplice(new DateTime(2026, 11, 17, 21, 0, 0), new DateTime(2026, 11, 17, 22, 0, 0), 25756, 25500, "NQ", 50), "NQ: ngoai cua so doi hop dong -> khong (du nhay 1 %)");
        Check(ZonePolicy.IsSplice(new DateTime(2026, 11, 17, 21, 0, 0), new DateTime(2026, 11, 17, 22, 0, 0), 25756, 25500, "GC", 50), "goc khac (GC): luat cu, nghi 60' + nhay >= jump -> co");
        Check(!ZonePolicy.IsSplice(a, new DateTime(2026, 12, 13, 23, 0, 0), 25600, 25500, "GC", 50), "goc khac (GC): nghi cuoi tuan > 150' -> khong");
        Check(!ZonePolicy.IsSplice(a, a.AddMinutes(20), 30000, 25500, "NQ", 50), "nghi < 30' -> khong");
    }
}
