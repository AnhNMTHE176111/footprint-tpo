// Test UX / ca biên (tester độc lập). Test FAIL = hành vi khác mong muốn, giữ lại để báo.
using System;
using PositionPlannerNs;

/// <summary>Map tuyến tính chỉnh được tỉ lệ (px/nến, px/điểm) để mô phỏng chart thu nhỏ.</summary>
sealed class ScaleMap : IVlMap
{
    public static readonly DateTime T0 = LinMap.T0;
    readonly float _pxBar, _pxPt;
    public ScaleMap(float pxBar, float pxPt) { _pxBar = pxBar; _pxPt = pxPt; }
    public float X(DateTime t) => (float)((t - T0).TotalMinutes * _pxBar);
    public float Y(double p) => (float)(500 - (p - 28200) * _pxPt);
    public double Price(float y) => 28200 + (500 - y) / (double)_pxPt;
    public DateTime Time(float x) => T0.AddMinutes(Math.Round(x / _pxBar));
    public TimeSpan Bar => TimeSpan.FromMinutes(1);
}

static class UxTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[UX] " + name, detail);

    static VlPos Long(long id, int t0Min, double e = 28200, double sl = 28190, double tp = 28230, int width = 30) =>
        new VlPos { Id = id, Side = 1, Entry = e, Sl = sl, Tp = tp, T0 = LinMap.T0.AddMinutes(t0Min), T1 = LinMap.T0.AddMinutes(t0Min + width) };

    static VlEditor Ed(params VlPos[] items)
    {
        var ed = new VlEditor { Tick = 0.25 };
        ed.LayoutButtons(8, 8);
        ed.SetItems(items);
        return ed;
    }

    public static void Run()
    {
        Console.WriteLine("\n--- UX / ca biên ---");
        var m = new LinMap();
        bool cap;

        // 1) kéo point TP/SL vượt giá vào: bị kẹp cách giá vào 1 tick, không lật phía
        {
            var p = Long(1, 10); var ed = Ed(p); ed.SelectedId = 1;
            var g = VlEditor.Geo(p, m);
            ed.Down(g.X0, g.YTp, true, m, out cap); ed.Move(g.X0, m.Y(28150), m); ed.Up();
            Check(p.Tp == 28200.25 && p.Sl == 28190 && p.Entry == 28200, "kéo TP long xuống dưới giá vào: TP kẹp ở giá vào + 1 tick", $"{p.Tp}");
            g = VlEditor.Geo(p, m);
            ed.Down(g.X0, g.YSl, true, m, out cap); ed.Move(g.X0, m.Y(28260), m); ed.Up();
            Check(p.Sl == 28199.75 && p.Tp == 28200.25, "kéo SL long lên trên giá vào: SL kẹp ở giá vào - 1 tick", $"{p.Sl}");
        }

        // 2) hai lệnh chồng nhau
        {
            var a = Long(1, 0); var b = Long(2, 10);
            var ed = Ed(a, b);
            float x = m.X(LinMap.T0.AddMinutes(20)), y = m.Y(28210);
            ed.Down(x, y, true, m, out cap); ed.Up();
            Check(ed.SelectedId == 2, "2 lệnh chồng, chưa chọn: bấm vùng chồng chọn lệnh vẽ sau (nằm trên)", $"{ed.SelectedId}");
            ed.SelectedId = 1;
            ed.Down(x, y, true, m, out cap); ed.Up();
            Check(ed.SelectedId == 1, "lệnh đang chọn được ưu tiên khi bấm vùng chồng", $"{ed.SelectedId}");
            // ✕ của lệnh đang chọn chỉ xoá đúng lệnh đó
            var gc = VlEditor.Geo(a, m).Close;
            ed.Down(gc.X + 3, gc.Y + 3, true, m, out cap);
            Check(ed.Items.Count == 1 && ed.Items[0].Id == 2, "bấm ✕ khi có 2 lệnh: xoá đúng lệnh đang chọn");
        }

        // 3) chuột phải khi đang kéo: huỷ kéo, trả lệnh về chỗ cũ (như Esc trên TradingView)
        {
            var p = Long(1, 10); var ed = Ed(p); ed.SelectedId = 1;
            var g = VlEditor.Geo(p, m);
            float bx = (g.X0 + g.X1) / 2, by = (g.YE + g.YTp) / 2;
            ed.Down(bx, by, true, m, out cap); ed.Move(bx + 100, by - 40, m);
            ed.Down(bx + 100, by - 40, false, m, out cap);
            Check(ed.Mode == VlMode.Idle && p.Entry == 28200 && p.T0 == LinMap.T0.AddMinutes(10), "chuột phải khi đang dời lệnh: huỷ kéo, lệnh về chỗ cũ", $"mode={ed.Mode} entry={p.Entry}");
            ed.Up();
        }

        // 4) bấm Xoá hết khi đang kéo (MouseUp bị mất): không còn kẹt ở chế độ kéo lệnh đã xoá
        {
            var p = Long(1, 10); var ed = Ed(p); ed.SelectedId = 1;
            var g = VlEditor.Geo(p, m);
            ed.Down((g.X0 + g.X1) / 2, (g.YE + g.YTp) / 2, true, m, out cap);
            ed.Down(ed.Buttons[2].Box.X + 2, ed.Buttons[2].Box.Y + 2, true, m, out cap);
            ed.Dirty = false; ed.Move(500, 300, m);
            Check(ed.Items.Count == 0 && ed.Mode != VlMode.Drag && !ed.Dirty, "Xoá hết giữa lúc kéo: thoát chế độ kéo, rê chuột không còn sửa lệnh đã xoá", $"mode={ed.Mode} dirty={ed.Dirty}");
        }

        // 5) điểm kéo trùng nhau khi hộp nhỏ: phải lấy điểm GẦN NHẤT
        {
            var p = Long(1, 10, 28200, 28199.75, 28230); // SL cách giá vào 1 tick = 4 px
            var g = VlEditor.Geo(p, m);
            var part = VlEditor.HitTest(p, m, g.X0, g.YSl + 4, true);
            Check(part == VlPart.Sl, "SL sát giá vào: bấm dưới điểm SL phải lấy SL (điểm gần nhất), không lấy giá vào", $"{part}");
            var zm = new ScaleMap(2f, 4f); // chart thu nhỏ: 2 px / nến
            var q = Long(2, 10, width: 3); var gq = VlEditor.Geo(q, zm);
            var pr = VlEditor.HitTest(q, zm, gq.X1, gq.YE, true);
            Check(pr == VlPart.Right, "hộp hẹp (6 px): bấm đúng điểm giữa-phải phải lấy được point 4", $"{pr}");
        }

        // 6) bấm điểm kéo hơi lệch (trong bán kính bắt) rồi chưa di: giá trị không được nhảy
        {
            var p = Long(1, 10); var ed = Ed(p); ed.SelectedId = 1;
            var g = VlEditor.Geo(p, m);
            ed.Down(g.X0, g.YSl + 6, true, m, out cap); ed.Move(g.X0, g.YSl + 6, m); ed.Up();
            Check(p.Sl == 28190, "bấm point SL lệch 6 px, chưa kéo: SL không nhảy", $"{p.Sl}");
            p.Sl = 28190; g = VlEditor.Geo(p, m);
            ed.Down(g.X0 + 6, g.YE - 6, true, m, out cap); ed.Move(g.X0 + 6, g.YE - 6, m); ed.Up();
            Check(p.Entry == 28200 && p.T0 == LinMap.T0.AddMinutes(10), "bấm point giá vào lệch 6 px, chưa kéo: giá vào không nhảy", $"{p.Entry}");
            p.Entry = 28200; g = VlEditor.Geo(p, m); var t1 = p.T1;
            ed.Down(g.X1 - 8, g.YE, true, m, out cap); ed.Move(g.X1 - 8, g.YE, m); ed.Up();
            Check(p.T1 == t1, "bấm point 4 lệch 8 px, chưa kéo: mép phải không nhảy", $"{p.T1:HH:mm} vs {t1:HH:mm}");
        }

        // 7) bấm chọn không kéo / rung chuột tại chỗ: không đổi lệnh, không ghi file
        {
            var p = Long(1, 10); var ed = Ed(p);
            var g = VlEditor.Geo(p, m);
            float bx = (g.X0 + g.X1) / 2, by = (g.YE + g.YTp) / 2;
            ed.Down(bx, by, true, m, out cap); ed.Up();
            Check(!ed.Dirty, "bấm chọn rồi thả: không Dirty (không ghi file thừa)");
            ed.Down(bx, by, true, m, out cap); ed.Move(bx, by, m); ed.Up();
            Check(!ed.Dirty && p.Entry == 28200, "bấm thân hộp + MouseMove tại chỗ (0 px): không Dirty", $"dirty={ed.Dirty}");
            ed.Down(bx, by, true, m, out cap); ed.Move(bx + 20, by, m); ed.Up();
            Check(ed.Dirty && ed.Mode == VlMode.Idle && p.T0 == LinMap.T0.AddMinutes(12), "dời thật: Dirty bật, thả chuột về Idle");
        }

        // 8) dời lệnh với tick khác 0.25: giá vẫn nằm trên lưới tick
        {
            var p = new VlPos { Id = 1, Side = -1, Entry = 2650.3, Sl = 2651.8, Tp = 2647.1, T0 = LinMap.T0, T1 = LinMap.T0.AddMinutes(30) };
            var ed = new VlEditor { Tick = 0.1 }; ed.LayoutButtons(8, 8); ed.SetItems(new[] { p });
            var g = VlEditor.Geo(p, m);
            float bx = (g.X0 + g.X1) / 2, by = (g.YE + g.YTp) / 2;
            ed.Down(bx, by, true, m, out cap); ed.Move(bx + 7, by - 3, m); ed.Up();
            bool onGrid(double v) => Math.Abs(v * 10 - Math.Round(v * 10)) < 1e-9;
            Check(onGrid(p.Entry) && onGrid(p.Sl) && onGrid(p.Tp) && Math.Abs(p.SlPts - 1.5) < 1e-9 && Math.Abs(p.TpPts - 3.2) < 1e-9,
                  "tick 0,1: dời lệnh giữ đúng lưới tick + giữ khoảng SL/TP", $"{p.Entry} {p.Sl} {p.Tp}");
            Check(VlFmt.SlText(p) == "SL 1,5 điểm", "tick 0,1: nhãn SL 1,5 điểm", VlFmt.SlText(p));
            var fx = new VlPos { Side = 1, Entry = 1.0850, Sl = 1.0835, Tp = 1.0880 };
            Check(VlFmt.SlText(fx) != "SL 0 điểm" && VlFmt.TpText(fx) != "TP 0 điểm", "tick 0,0001 (mã giá nhỏ): nhãn không làm tròn về 0 điểm", VlFmt.SlText(fx) + " / " + VlFmt.TpText(fx));
        }

        // 9) hover / redraw
        {
            var a = Long(1, 0); var b = Long(2, 60);
            var ed = Ed(a, b);
            var r1 = ed.Move(m.X(a.T0) + 50, m.Y(28210), m);
            Check(ed.HoverId == 1 && r1.redraw && !r1.handled, "rê lên lệnh 1: hover + vẽ lại, không nuốt chuột của chart");
            var r2 = ed.Move(m.X(b.T0) + 50, m.Y(28210), m);
            Check(ed.HoverId == 2 && r2.redraw && ed.ShowLabels(b) && !ed.ShowLabels(a), "rê sang lệnh 2: nhãn chuyển sang lệnh 2");
            var r3 = ed.Move(m.X(b.T0) + 51, m.Y(28210), m);
            Check(!r3.redraw, "rê trong cùng lệnh: không vẽ lại thừa");
        }

        // 10) đặt lệnh: bấm nút khi đang đặt, đặt chồng lên lệnh cũ
        {
            var a = Long(1, 0); var ed = Ed(a);
            ed.Down(ed.Buttons[0].Box.X + 2, ed.Buttons[0].Box.Y + 2, true, m, out cap);
            ed.Down(m.X(a.T0) + 50, m.Y(28210), true, m, out cap);
            Check(ed.Mode == VlMode.PlaceSl && ed.Draft != null && ed.SelectedId != 1, "đang đặt: bấm trúng thân lệnh cũ vẫn là đặt giá vào, không chọn lệnh cũ");
            ed.Down(ed.Buttons[1].Box.X + 2, ed.Buttons[1].Box.Y + 2, true, m, out cap);
            Check(ed.Mode == VlMode.PlaceEntry && ed.PendingSide == -1 && ed.Draft == null, "đang đặt SL bấm nút Short: bỏ nháp, chuyển sang đặt short");
            ed.Down(ed.Buttons[1].Box.X + 2, ed.Buttons[1].Box.Y + 2, true, m, out cap);
            Check(ed.Mode == VlMode.Idle, "bấm lại Short: thoát chế độ đặt");
            ed.Down(m.X(a.T0) + 50, m.Y(28210), true, m, out cap); ed.Down(ed.Buttons[0].Box.X + 2, ed.Buttons[0].Box.Y + 2, true, m, out cap);
            ed.Down(100, m.Y(28100), true, m, out cap); ed.Down(100, m.Y(28090), true, m, out cap); ed.Down(100, m.Y(28150), true, m, out cap);
            Check(ed.Items.Count == 2 && ed.Items[1].Id != 1, "lệnh mới không trùng Id với lệnh nạp từ file", $"{ed.Items[1].Id}");
        }

        // 11) đường giá: T1 ở tương lai, gap qua giá vào
        {
            var L = Long(1, 0);
            var t = L.T0;
            var bars = new[] { new VlBar(t, 28205, 28195, 28202), new VlBar(t.AddMinutes(1), 28212, 28201, 28210) }; // T1 = t+30, mới có 2 nến
            var r = VlTrack.Run(L, bars);
            Check(r.Ok && r.Hit == 0 && r.EndT == t.AddMinutes(1) && r.EndPrice == 28210, "T1 ở tương lai: nét đứt dừng ở nến cuối hiện có");
            var gap = new[] { new VlBar(t, 28196, 28192, 28195), new VlBar(t.AddMinutes(1), 28212, 28205, 28210) }; // nhảy cóc 28196 -> 28205 qua giá vào 28200
            var rg = VlTrack.Run(L, gap);
            Check(rg.Ok && rg.StartT == t.AddMinutes(1), "giá nhảy cóc qua giá vào giữa 2 nến: vẫn tính đã khớp (giá đã đi qua giá vào)", $"ok={rg.Ok}");
        }
    }
}
