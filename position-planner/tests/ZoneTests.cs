// Test Zone: hộp có nền kéo dài sang phải tới hết chart + thanh nút nhỏ góc trên-phải.
using System;
using PositionPlannerNs;

static class ZoneTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Zone] " + name, detail);
    static void Click(VlEditor ed, string key, IVlMap m) { var b = ed.Btn(key).Box; ed.Down(b.X + 2, b.Y + 2, true, m, out _); }

    public static void Run()
    {
        Console.WriteLine("\n--- Zone ---");
        var m = new LinMap();
        bool cap;
        var ed = new VlEditor { Tick = 0.25, RightEdge = 1200 };
        float bw = VlEditor.ButtonsWidth;
        ed.LayoutButtons(1300 - 8 - bw, 8);
        Check(ed.Buttons.Count == 8 && Math.Abs(ed.Buttons[7].Box.Right - (1300 - 8)) < 0.01f && ed.Buttons[0].Box.Height == VlEditor.BtnH && VlEditor.BtnH < 24,
            "8 nút (thêm ô Cả khoá), căn sát mép phải, cao nhỏ hơn bản cũ (24 px)");
        Check(ed.Btn("zone") != null, "có nút Zone");

        Click(ed, "zone", m);
        Check(ed.Mode == VlMode.PlaceZone && ed.ButtonOn("zone") && ed.Hint != null, "bấm Zone: vào chế độ vẽ zone");
        ed.Down(100, m.Y(28220), true, m, out cap);
        ed.Move(400, m.Y(28200), m);
        Check(ed.DraftShape != null && ed.DraftShape.Kind == VlShapeKind.Zone && ed.DraftShape.Pts[1].P == 28200, "rê chuột: góc 2 bám theo");
        ed.Down(400, m.Y(28200), true, m, out cap);
        Check(ed.Mode == VlMode.Idle && ed.Shapes.Count == 1 && ed.Shapes[0].Kind == VlShapeKind.Zone, "click 2 lần: tạo zone");
        var z = ed.Shapes[0];
        Check(z.HandleCount == 8 && ed.SelectedId == z.Id, "zone có 8 điểm kéo (4 góc + 4 giữa cạnh), đang chọn");

        float yT = m.Y(28220), yB = m.Y(28200);
        Check(VlEditor.HitShape(z, m, 250, (yT + yB) / 2, false, out _, 1200) == VlPart.Body, "bấm trong hộp đã vẽ (có nền): bắt được");
        Check(VlEditor.HitShape(z, m, 800, (yT + yB) / 2, false, out _, 1200) == VlPart.None, "bấm giữa phần kéo dài: không bắt (chart kéo bình thường)");
        Check(VlEditor.HitShape(z, m, 800, yT + 2, false, out _, 1200) == VlPart.Body, "bấm cạnh trên phần kéo dài: bắt được");
        Check(VlEditor.HitShape(z, m, 1250, yT, false, out _, 1200) == VlPart.None, "ngoài mép phải chart: không bắt");
        Check(VlEditor.HitShape(z, m, 50, (yT + yB) / 2, false, out _, 1200) == VlPart.None, "bên trái zone: không bắt");

        // kéo điểm giữa cạnh trên: chỉ đổi giá cạnh trên
        Check(VlEditor.HitShape(z, m, 250, yT, true, out int hp, 1200) == VlPart.Point && hp == 4, "giữa cạnh trên là điểm kéo số 4");
        ed.Down(250, yT, true, m, out cap); ed.Move(300, yT - 20, m); ed.Up();
        Check(z.Pts[0].P == 28225 && z.Pts[0].T == LinMap.T0.AddMinutes(10) && z.Pts[1].P == 28200 && z.Pts[1].T == LinMap.T0.AddMinutes(40),
            "kéo giữa cạnh trên: cạnh trên +5 giá, thời gian + cạnh dưới giữ nguyên", $"{z.Pts[0].P} {z.Pts[0].T:HH:mm}");
        // kéo giữa cạnh phải: chỉ đổi mép phải
        float ym = m.Y((28225 + 28200) / 2.0);
        Check(VlEditor.HitShape(z, m, 400, ym, true, out hp, 1200) == VlPart.Point && hp == 7, "giữa cạnh phải là điểm kéo số 7");
        ed.Down(400, ym, true, m, out cap); ed.Move(500, ym + 30, m); ed.Up();
        Check(z.Pts[1].T == LinMap.T0.AddMinutes(50) && z.Pts[1].P == 28200 && z.Pts[0].P == 28225, "kéo giữa cạnh phải: chỉ mép phải dời 10 nến");
        Check(ed.Key(VlKey.Undo) && z.Pts.Count == 2 && ed.Shapes[0].Pts[1].T == LinMap.T0.AddMinutes(40), "Ctrl+Z: mép phải về chỗ cũ");
        z = ed.Shapes[0];
        // dời cả zone bằng thân
        var before = z.Clone();
        ed.Down(250, (yT + yB) / 2, true, m, out cap); ed.Move(270, (yT + yB) / 2 + 8, m); ed.Up();
        Check(z.Pts[0].T == before.Pts[0].T.AddMinutes(2) && z.Pts[0].P == before.Pts[0].P - 2 && z.Pts[1].P == before.Pts[1].P - 2, "kéo thân: dời cả zone");

        // lưu / nạp
        var txt = VlFmt.Save(ed.Items, ed.Shapes);
        var back = VlFmt.LoadShapes(txt);
        Check(back.Count == 1 && back[0].Kind == VlShapeKind.Zone && back[0].SameAs(z), "lưu rồi nạp: zone y nguyên");
        Check(ed.Key(VlKey.Delete) && ed.Shapes.Count == 0, "Delete xoá zone đang chọn");
    }
}
