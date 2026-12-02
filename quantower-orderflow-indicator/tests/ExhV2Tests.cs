// Test cho kiệt sức v2 (CHỈ NQ/MNQ, 2026-12-02, research/exh_value_2026-12-02/ref_rule_v2.py):
// dấu chuẩn = ExhRowGrid.Detect; dấu nới soi k hàng, râu >= 1 hàng, chỉ vẽ khi "ủng hộ đà" hoặc "cuối đà" (ExhContextTracker).
using System;
using System.Collections.Generic;
using OrderFlowBubbles;

static class ExhV2Tests
{
    static int _fail;
    static void Check(bool ok, string name, string detail = "")
    {
        Console.WriteLine((ok ? "  OK   " : "  FAIL ") + name + (detail.Length > 0 ? "  -> " + detail : ""));
        if (!ok) _fail++;
    }

    static List<ExhLevel> Bar(long lo, long hi, Func<long, (double bid, double ask)> f)
    {
        var l = new List<ExhLevel>();
        for (long t = lo; t <= hi; t++) { var (b, a) = f(t); l.Add(new ExhLevel(t, b, a, b + a)); }
        return l;
    }

    public static int Run()
    {
        Console.WriteLine("\n[ExhV2] Kiet suc v2 (NQ): cham + noi + boi canh");

        // ---- áp dụng cho mã nào
        Check(ExhV2.AppliesTo("NQZ26") && ExhV2.AppliesTo("/MNQ:XCME") && !ExhV2.AppliesTo("GCZ26") && !ExhV2.AppliesTo("MGCZ6") && !ExhV2.AppliesTo(null),
              "chi NQ/MNQ (GC/MGC/rong giu luat cu)");

        // ---- dấu chuẩn của v2 trùng từng bit ExhRowGrid.Detect (ngẫu nhiên 3000 nến, G 8 off 4 và G 1 off 0)
        var rnd = new Random(7); int diff = 0;
        for (int n = 0; n < 3000; n++)
        {
            int g = n % 2 == 0 ? 8 : 1, off = g == 8 ? 4 : 0;
            long lo = rnd.Next(0, 40), hi = lo + rnd.Next(0, 60);
            long o = lo + rnd.Next(0, (int)(hi - lo + 1)), c = lo + rnd.Next(0, (int)(hi - lo + 1));
            var lv = Bar(lo, hi, t => (rnd.Next(0, 4) == 0 ? 0 : rnd.Next(0, 30), rnd.Next(0, 4) == 0 ? 0 : rnd.Next(0, 30)));
            double rb = rnd.Next(1, 120), vb = rnd.Next(1, 1500);
            var a = ExhRowGrid.Detect(o, hi, lo, c, lv, g, off, true, rb, vb);
            var v = ExhV2.Detect(o, hi, lo, c, lv, g, off, true, rb, vb, rnd.Next(0, 4));
            if (a.top != v.sT || a.bot != v.sB) diff++;
        }
        Check(diff == 0, "dau chuan v2 == ExhRowGrid.Detect (3000 nen ngau nhien)", $"lech {diff}");

        // ---- dấu nới: nến tick 0..19, G 1 off 0, thân 5..18 -> râu trên 1 hàng, râu dưới 5 hàng
        // Ask: tick 19 = 1 (nhỏ), tick 18 = 20 (lớn). Bid: tick 0 = 1, tick 1 = 1, tick 2 = 20.
        var bar = Bar(0, 19, t => (t <= 1 ? 1 : 20, t == 19 ? 1 : 20));
        double rowBase = 10, volBase = 100;   // ngưỡng nhỏ 3,5
        var k1 = ExhV2.Detect(5, 19, 0, 18, bar, 1, 0, true, rowBase, volBase, 1);
        var k2 = ExhV2.Detect(5, 19, 0, 18, bar, 1, 0, true, rowBase, volBase, 2);
        var k0 = ExhV2.Detect(5, 19, 0, 18, bar, 1, 0, true, rowBase, volBase, 0);
        Check(!k1.sT && k1.lT, "k 1: dinh chi soi 1 hang (Ask 1), rau 1 hang -> co noi, khong co chuan (rau < 2)");
        Check(!k2.lT, "k 2: hang thu hai Ask 20 > 3,5 -> khong co noi");
        Check(!k0.lT && !k0.lB, "k 0 (chua du 20 nen) -> khong co dau noi");
        Check(k2.lB && !k2.sB, "day k 2: Bid 1, 1 -> co noi; chuan soi 3 hang (Bid 20) -> khong");
        Check(!ExhV2.Detect(5, 19, 0, 18, bar, 1, 0, true, rowBase, 1e9, 1).lT, "volume nen < 0,8 x nen -> khong co noi");
        Check(!ExhV2.Detect(5, 19, 0, 19, bar, 1, 0, true, rowBase, volBase, 1).lT, "rau tren 0 hang -> khong co noi");

        // ---- atr + số hàng TB (G 8 off 4): hàng = floor((tick - 4) / 8)
        var tr = new ExhContextTracker(8, 4);
        for (int i = 0; i < 19; i++) tr.CloseBar(12, 4);   // mỗi nến: hàng 1 và 0 -> 2 hàng, biên độ 8
        Check(!tr.TryAtr(out _, out _, out int k19) && k19 == 0, "19 nen -> chua co atr, k 0");
        tr.CloseBar(12, 4);
        Check(tr.TryAtr(out double atr, out bool hasAtr, out int kk) && hasAtr && atr == 8 && kk == 1, "20 nen bien do 8, 2 hang -> atr 8, k 1", $"{atr} {kk}");
        var trH = new ExhContextTracker(8, 4);
        for (int i = 0; i < 20; i++) trH.CloseBar(4 + 8 * 8, 4);   // 9 hàng
        Check(trH.TryAtr(out _, out _, out int k9) && k9 == 3, "TB 9 hang -> k 3");
        var trM = new ExhContextTracker(8, 4);
        for (int i = 0; i < 20; i++) trM.CloseBar(i < 10 ? 4 + 8 * 5 : 4 + 8 * 6, 4);   // 6 và 7 hàng -> TB 6,5
        Check(trM.TryAtr(out _, out _, out int k6) && k6 == 2, "TB 6,5 hang -> k 2");
        var trZ = new ExhContextTracker(8, 4);
        for (int i = 0; i < 20; i++) trZ.CloseBar(10, 10);
        Check(trZ.TryAtr(out _, out bool hz, out _) && !hz && trZ.Context(true, 20, 99, 10) == ExhCtx.Plain, "atr 0 -> khong co boi canh");

        // ---- cuối đà: 20 nến [4, 12], atr 8 -> cần quãng >= 32 tick tới cực trị
        Check(tr.Context(true, 20, 36, 20) == ExhCtx.End, "dinh 36 >= dinh 20 nen (12), 36 - 4 = 32 >= 4 atr -> cuoi da tang");
        Check(tr.Context(true, 20, 35, 20) == ExhCtx.Plain, "dinh 35: 31 < 32 -> khong");
        Check(tr.Context(false, 20, 12, -20) == ExhCtx.End && tr.Context(false, 20, 12, -19) == ExhCtx.Plain, "day doi xung: -20 (32) co, -19 (31) khong");
        Check(tr.Context(true, 20, 11, -40) == ExhCtx.Plain, "dinh 11 < dinh 20 nen 12 -> khong phai cuoi da tang");

        // ---- ủng hộ đà: dấu đỉnh ở nến 20 (mức 36, đóng 30, atr 8) -> cần giá xuống <= 30 - 16 = 14
        tr.AddMark(20, true, 36, 30); tr.CloseBar(36, 20);
        Check(tr.AnchorCount == 1, "dau da ve lam moc");
        Check(tr.Context(true, 21, 30, 15) == ExhCtx.Plain, "nen 21 low 15 > 14 -> chua ung ho da");
        Check(tr.Context(true, 21, 30, 14) == ExhCtx.Wave, "nen 21 dang chay low 14 -> ung ho da (khong doi trang thai)");
        Check(tr.Context(false, 21, 30, 14) != ExhCtx.Wave, "moc dinh khong lam ung ho da cho phia day");
        tr.BeginBar(21, 30, 14);
        Check(tr.Context(true, 21, 30, 14) == ExhCtx.Wave, "sau BeginBar cung nen: van ung ho da (giong ban tinh tam)");
        tr.CloseBar(30, 14);
        tr.BeginBar(22, 36, 20);
        Check(tr.Context(true, 22, 36, 20) == ExhCtx.Wave, "nen 22 cham dung muc 36 (chua qua 1 tick) -> moc con, da bat co");
        tr.CloseBar(36, 20);
        Check(tr.Context(true, 23, 37, 20) != ExhCtx.Wave, "nen 23 dang chay high 37 quet muc -> het ung ho da");
        tr.BeginBar(23, 37, 20);
        Check(tr.AnchorCount == 0, "nen dong quet muc -> bo moc");
        tr.CloseBar(37, 20);

        // ---- mốc quá 30 nến bị bỏ; nến vừa quét vừa chạm đích -> bỏ
        var tw = new ExhContextTracker(8, 4);
        for (int i = 0; i < 20; i++) tw.CloseBar(12, 4);
        tw.AddMark(20, false, 4, 10);   // đáy mức 4, đóng 10, atr 8 -> đích >= 26
        for (int i = 21; i <= 50; i++) { tw.BeginBar(i, 12, 5); tw.CloseBar(12, 5); }
        Check(tw.AnchorCount == 1, "30 nen sau (i - idx = 30) moc van con");
        tw.BeginBar(51, 12, 5);
        Check(tw.AnchorCount == 0, "nen thu 31 -> bo moc");
        var tq = new ExhContextTracker(8, 4);
        for (int i = 0; i < 20; i++) tq.CloseBar(12, 4);
        tq.AddMark(20, false, 4, 10);
        Check(tq.Context(false, 21, 26, 3) == ExhCtx.Plain, "cung nen: cham dich 26 nhung quet muc 4 (low 3) -> khong ung ho da");
        tq.BeginBar(21, 26, 3);
        Check(tq.AnchorCount == 0, "cung nen quet + cham dich -> bo moc");
        var tn = new ExhContextTracker(8, 4);
        tn.AddMark(0, true, 10, 5);
        Check(tn.AnchorCount == 0, "chua co atr -> dau khong lam moc");

        // ---- chữ rê chuột
        Check(ExhV2.Tip(true, ExhCtx.End) == "Kiệt sức buy · cuối đà tăng" && ExhV2.Tip(false, ExhCtx.End) == "Kiệt sức sell · cuối đà giảm", "chu cuoi da");
        Check(ExhV2.Tip(true, ExhCtx.Wave) == "Kiệt sức buy · đỉnh hồi, ủng hộ đà giảm" && ExhV2.Tip(false, ExhCtx.Wave) == "Kiệt sức sell · đáy hồi, ủng hộ đà tăng", "chu ung ho da");
        Check(ExhV2.Tip(true, ExhCtx.Plain) == "Kiệt sức buy" && ExhV2.Tip(false, ExhCtx.Plain) == "Kiệt sức sell", "khong boi canh -> chu nhu cu");
        Check(ExhV2.CtxSuffix(ExhV2.Tip(false, ExhCtx.Wave) + " · hết hiệu lực") == " · đáy hồi, ủng hộ đà tăng" && ExhV2.CtxSuffix("Kiệt sức buy") == "" && ExhV2.CtxSuffix(null) == "",
              "CtxSuffix lay lai boi canh (ke ca da het hieu luc)");

        Console.WriteLine(_fail == 0 ? "  -> ExhV2 PASS" : $"  -> ExhV2 {_fail} FAIL");
        return _fail;
    }
}
