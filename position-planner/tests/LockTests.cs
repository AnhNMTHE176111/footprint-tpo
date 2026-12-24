// Test khoá hình / lệnh: bấm ổ khoá để khoá, đã khoá thì không kéo / không xoá, lưu / nạp giữ khoá,
// Xoá hết bỏ qua cái đã khoá trừ khi tick ô "Cả khoá" (ô tự tắt sau mỗi lần Xoá hết).
using System;
using System.Collections.Generic;
using PositionPlannerNs;

static class LockTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Khoá] " + name, detail);
    static void Click(VlEditor ed, string key, IVlMap m) { var b = ed.Btn(key).Box; ed.Down(b.X + 2, b.Y + 2, true, m, out _); }
    static void At(VlEditor ed, RectangleFx r, IVlMap m) => ed.Down(r.X + r.W / 2, r.Y + r.H / 2, true, m, out _);
    struct RectangleFx { public float X, Y, W, H; public RectangleFx(System.Drawing.RectangleF r) { X = r.X; Y = r.Y; W = r.Width; H = r.Height; } }

    static VlShape Zone(long id, double lo, double hi, DateTime t0)
    {
        var z = new VlShape { Id = id, Kind = VlShapeKind.Zone };
        z.Pts.Add(new VlPt(t0.AddMinutes(10), hi)); z.Pts.Add(new VlPt(t0.AddMinutes(40), lo));
        return z;
    }
    static VlPos Long(long id, int t0Min) =>
        new VlPos { Id = id, Side = 1, Entry = 28200, Sl = 28190, Tp = 28230, T0 = LinMap.T0.AddMinutes(t0Min), T1 = LinMap.T0.AddMinutes(t0Min + 30) };

    public static void Run()
    {
        Console.WriteLine("\n--- Khoá ---");
        var m = new LinMap(); var t0 = LinMap.T0;
        bool cap;

        // 1) zone: chọn → bấm ổ khoá → khoá; kéo không dời; Delete không xoá; mở khoá lại kéo được
        var ed = new VlEditor { Tick = 0.25, RightEdge = 1200 };
        ed.LayoutButtons(1300 - 8 - VlEditor.ButtonsWidth, 8);
        var z = Zone(1, 28180, 28200, t0);
        ed.SetItems(new List<VlPos>(), new List<VlShape> { z });
        float yMid = m.Y(28190);
        ed.Down(250, yMid, true, m, out cap); ed.Up();
        Check(ed.SelectedId == 1 && !z.Locked && ed.Hint != null && ed.Hint.Contains("ổ khoá"), "chọn zone: gợi ý có ổ khoá");
        var lk = VlEditor.ShapeLock(z, m);
        Check(VlEditor.HitShape(z, m, lk.X + 7, lk.Y + 7, true, out _, 1200) == VlPart.Lock, "ổ khoá nằm dưới ✕ và bắt chuột được");
        Check(VlEditor.HitShape(z, m, lk.X + 7, lk.Y + 7, false, out _, 1200) != VlPart.Lock, "chưa chọn thì không có ổ khoá");
        At(ed, new RectangleFx(lk), m);
        Check(z.Locked && ed.Dirty && ed.SelectedLocked && ed.Hint.Contains("Đã khoá"), "bấm ổ khoá: zone đã khoá, gợi ý Đã khoá");
        var before = z.Clone();
        bool used = ed.Down(250, yMid, true, m, out cap);
        ed.Move(400, m.Y(28150), m); ed.Up();
        Check(!used && !cap && z.SameAs(before) && ed.SelectedId == 1, "đã khoá: bấm vào chỉ chọn, kéo không dời (chart tự kéo)");
        var c0 = VlEditor.Px(z.Handle(0), m);
        Check(VlEditor.HitShape(z, m, c0.X, c0.Y, true, out _, 1200) != VlPart.Point, "đã khoá: không có điểm kéo góc");
        var cl = VlEditor.ShapeClose(z, m);
        Check(VlEditor.HitShape(z, m, cl.X + 7, cl.Y + 7, true, out _, 1200) != VlPart.Close, "đã khoá: không có ✕");
        Check(ed.Key(VlKey.Delete) && ed.Shapes.Count == 1, "đã khoá: Delete không xoá (phím bị nuốt)");
        Check(!ed.ShowHandles(z), "đã khoá: không hiện điểm kéo khi rê chuột");
        Check(ed.SetText(1, "HVN"), "đã khoá vẫn ghi chú được");
        Check(ed.Key(VlKey.Undo) && ed.Shapes[0].Locked && ed.Shapes[0].Text == "", "hoàn tác ghi chú: vẫn giữ khoá");
        Check(ed.Key(VlKey.Undo) && !ed.Shapes[0].Locked, "hoàn tác lần nữa: bỏ khoá");
        z = ed.Shapes[0]; ed.SelectedId = 1;
        ed.ToggleLock(1);
        At(ed, new RectangleFx(VlEditor.ShapeLock(z, m)), m);
        Check(!z.Locked, "bấm ổ khoá lần nữa: mở khoá");
        used = ed.Down(250, yMid, true, m, out cap); ed.Move(260, yMid - 40, m); ed.Up();
        Check(used && !z.SameAs(before), "mở khoá: kéo dời được");

        // 2) lệnh Long: khoá ở nút dưới ✕, không kéo SL được, Delete không xoá
        var ep = new VlEditor { Tick = 0.25 };
        ep.LayoutButtons(1300 - 8 - VlEditor.ButtonsWidth, 8);
        var p = Long(5, 10);
        ep.SetItems(new[] { p });
        ep.SelectedId = 5;
        var g = VlEditor.Geo(p, m);
        Check(VlEditor.HitTest(p, m, g.Lock.X + 7, g.Lock.Y + 7, true) == VlPart.Lock, "lệnh: ổ khoá dưới ✕");
        At(ep, new RectangleFx(g.Lock), m);
        Check(p.Locked, "lệnh: bấm ổ khoá → khoá");
        Check(VlEditor.HitTest(p, m, g.HSl.X, g.HSl.Y, true) == VlPart.Body || VlEditor.HitTest(p, m, g.HSl.X, g.HSl.Y, true) == VlPart.None, "lệnh đã khoá: không bắt điểm kéo SL");
        double sl = p.Sl;
        used = ep.Down(g.HSl.X, g.HSl.Y, true, m, out cap); ep.Move(g.HSl.X, g.HSl.Y + 40, m); ep.Up();
        Check(!used && p.Sl == sl, "lệnh đã khoá: kéo SL không đổi");
        Check(ep.Key(VlKey.Delete) && ep.Items.Count == 1, "lệnh đã khoá: Delete không xoá");

        // 3) lưu / nạp giữ khoá; bản cũ (không có dòng L) = chưa khoá; dòng L không bị đọc nhầm
        var zs = new List<VlShape> { Zone(7, 1, 2, t0), Zone(8, 3, 4, t0) }; zs[0].Locked = true;
        var ps = new List<VlPos> { Long(9, 0), Long(10, 5) }; ps[1].Locked = true;
        var txt = VlFmt.Save(ps, zs);
        var bs = VlFmt.LoadShapes(txt); var bp = VlFmt.Load(txt);
        Check(bs.Count == 2 && bs[0].Locked && !bs[1].Locked && bp.Count == 2 && !bp[0].Locked && bp[1].Locked, "lưu / nạp giữ đúng khoá của hình và lệnh", txt);
        Check(!VlFmt.LoadShapes(txt.Replace("L;7\n", ""))[0].Locked, "file cũ không có dòng khoá: chưa khoá");

        // 4) Xoá hết: bỏ qua cái đã khoá; tick "Cả khoá" thì xoá hết; ô tự tắt sau khi xoá
        var ec = new VlEditor { Tick = 0.25, RightEdge = 1200 };
        ec.LayoutButtons(1300 - 8 - VlEditor.ButtonsWidth, 8);
        ec.SetItems(VlFmt.Load(txt), VlFmt.LoadShapes(txt));
        Check(ec.Btn("clearlk") != null && ec.Buttons[ec.Buttons.Count - 1].Key == "clearlk" && ec.Buttons[ec.Buttons.Count - 2].Key == "clear", "ô Cả khoá nằm ngay sau nút Xoá hết");
        Click(ec, "clear", m);
        Check(ec.Shapes.Count == 1 && ec.Shapes[0].Id == 7 && ec.Items.Count == 1 && ec.Items[0].Id == 10, "Xoá hết (không tick): chỉ còn cái đã khoá");
        Click(ec, "clear", m);
        Check(ec.Shapes.Count == 1 && ec.Items.Count == 1, "Xoá hết lần nữa: cái đã khoá vẫn còn");
        Click(ec, "zone", m);
        Click(ec, "clearlk", m);
        Check(ec.ClearLocked && ec.ButtonOn("clearlk") && ec.Mode == VlMode.PlaceZone, "tick Cả khoá: ô bật, không làm mất chế độ đang vẽ");
        Click(ec, "clearlk", m);
        Check(!ec.ClearLocked, "bấm lần nữa: bỏ tick");
        Click(ec, "clearlk", m);
        Check(ec.Hint != null, "tick Cả khoá: có gợi ý cảnh báo");
        Click(ec, "clear", m);
        Check(ec.Shapes.Count == 0 && ec.Items.Count == 0 && !ec.ClearLocked, "tick Cả khoá + Xoá hết: xoá sạch, ô tự tắt");
        Check(ec.Key(VlKey.Undo) && ec.Shapes.Count == 1 && ec.Items.Count == 1 && ec.Shapes[0].Locked, "Ctrl+Z: khôi phục, vẫn khoá");

        // 5) phím L: khoá / mở khoá cái đang chọn, như bấm ổ khoá
        var el = new VlEditor { Tick = 0.25, RightEdge = 1200 };
        el.LayoutButtons(1300 - 8 - VlEditor.ButtonsWidth, 8);
        var zl = Zone(7, 28180, 28200, t0);
        el.SetItems(new List<VlPos>(), new List<VlShape> { zl });
        Check(!el.Key(VlKey.Lock) && !zl.Locked, "L khi chưa chọn gì: không khoá, không nuốt phím");
        el.Down(250, m.Y(28190), true, m, out cap); el.Up();
        el.Dirty = false;
        Check(el.Key(VlKey.Lock) && zl.Locked && el.Dirty && el.Hint.Contains("L"), "L khi đang chọn zone: khoá, cần lưu");
        Check(el.Key(VlKey.Delete) && el.Shapes.Count == 1, "đã khoá bằng L: Delete không xoá");
        Check(el.Key(VlKey.Lock) && !zl.Locked, "L lần nữa: mở khoá");
        Check(el.Key(VlKey.Undo) && el.Shapes[0].Locked, "Ctrl+Z sau L: về trạng thái khoá");
        var pl = Long(8, 100);
        el.SetItems(new List<VlPos> { pl }, new List<VlShape>());
        el.SelectedId = 8;
        Check(el.Key(VlKey.Lock) && pl.Locked, "L với lệnh đang chọn: khoá luôn");
        Click(el, "zone", m);
        Check(!el.Key(VlKey.Lock), "đang vẽ: L không làm gì");
    }
}
