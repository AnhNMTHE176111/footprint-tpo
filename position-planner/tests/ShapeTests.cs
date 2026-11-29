// Test vẽ Arrow (đường nối nhiều điểm + mũi tên) và Range box (nét đứt, 2 góc).
using System;
using PositionPlannerNs;

static class ShapeTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Hình] " + name, detail);
    static void Click(VlEditor ed, string key, IVlMap m) { var b = ed.Btn(key).Box; ed.Down(b.X + 2, b.Y + 2, true, m, out _); }

    public static void Run()
    {
        Console.WriteLine("\n--- Arrow / Range ---");
        var m = new LinMap();
        bool cap;
        var ed = new VlEditor { Tick = 0.25 };
        ed.LayoutButtons(8, 8);

        // ---------- Arrow
        Click(ed, "arrow", m);
        Check(ed.Mode == VlMode.PlaceArrow && ed.ButtonOn("arrow"), "bấm nút Arrow: vào chế độ vẽ Arrow");
        Click(ed, "arrow", m);
        Check(ed.Mode == VlMode.Idle, "bấm Arrow lần nữa: tắt");
        Click(ed, "arrow", m);
        Check(ed.Down(100, m.Y(28200), true, m, out cap) && ed.DraftShape != null && ed.DraftShape.Pts.Count == 2, "bấm điểm 1: có điểm chốt + điểm nổi");
        var (h, rd) = ed.Move(200, m.Y(28210), m);
        Check(h && rd && ed.DraftShape.Pts[1].P == 28210 && ed.DraftShape.Pts[1].T == LinMap.T0.AddMinutes(20), "rê chuột: đoạn nối bám theo chuột");
        ed.Down(200, m.Y(28210), true, m, out cap);
        ed.Down(201, m.Y(28210) + 1, true, m, out cap);
        Check(ed.DraftShape.Pts.Count == 3, "bấm trùng điểm vừa chốt (bấm đúp): không tạo khớp trùng", ed.DraftShape.Pts.Count.ToString());
        ed.Down(300, m.Y(28205), true, m, out cap);
        ed.Down(400, m.Y(28230), true, m, out cap);
        Check(ed.Key(VlKey.Undo) && ed.DraftShape.Pts.Count == 4, "Ctrl+Z khi đang vẽ: bỏ khớp vừa chốt");
        ed.Down(400, m.Y(28230), true, m, out cap);
        int u0 = ed.UndoCount; ed.Dirty = false;
        Check(ed.Down(500, 300, false, m, out cap), "chuột phải được nhận");
        Check(ed.Mode == VlMode.Idle && ed.Shapes.Count == 1 && ed.Shapes[0].Pts.Count == 4, "chuột phải: kết thúc, giữ 4 điểm đã bấm (không lấy điểm nổi)", ed.Shapes.Count > 0 ? ed.Shapes[0].Pts.Count.ToString() : "0");
        var a = ed.Shapes[0];
        Check(a.Kind == VlShapeKind.Arrow && ed.SelectedId == a.Id && ed.Dirty && ed.UndoCount == u0 + 1, "Arrow mới được chọn, cần lưu, có 1 bước hoàn tác");

        Click(ed, "arrow", m); ed.Down(100, 100, true, m, out cap); ed.Down(500, 300, false, m, out cap);
        Check(ed.Shapes.Count == 1 && ed.Mode == VlMode.Idle, "chuột phải khi mới có 1 điểm: huỷ, không tạo hình");
        Click(ed, "arrow", m); ed.Down(100, 100, true, m, out cap); ed.Down(150, 120, true, m, out cap);
        Check(ed.Key(VlKey.Esc) && ed.Shapes.Count == 2, "Esc khi đang vẽ: kết thúc như chuột phải");
        Check(ed.Key(VlKey.Delete) && ed.Shapes.Count == 1, "Delete xoá hình đang chọn");

        // hover: rê lên đường → hiện khớp; rê lên khớp → điểm kéo
        ed.SelectedId = -1;
        var p0 = VlEditor.Px(a.Pts[0], m); var p1 = VlEditor.Px(a.Pts[1], m);
        float mx = (p0.X + p1.X) / 2, my = (p0.Y + p1.Y) / 2;
        ed.Move(mx, my + 3, m);
        Check(ed.HoverId == a.Id && ed.HoverPart == VlPart.Body && ed.ShowHandles(a), "rê lên đường: hiện các khớp");
        ed.Move(mx, my + 30, m);
        Check(ed.HoverId == -1 && !ed.ShowHandles(a), "rê ra xa: ẩn khớp");
        ed.Move(p1.X + 2, p1.Y - 2, m);
        Check(ed.HoverPart == VlPart.Point && ed.HoverPt == 1, "rê lên khớp 2: bắt đúng điểm kéo");

        // kéo khớp 2: chỉ khớp đó đổi
        var before = a.Clone();
        Check(ed.Down(p1.X + 2, p1.Y - 2, true, m, out cap) && cap && ed.Mode == VlMode.Drag, "bấm giữ khớp: vào chế độ kéo");
        ed.Move(p1.X + 2, p1.Y - 2, m);
        Check(a.SameAs(before), "bấm lệch không kéo: khớp không nhảy");
        ed.Move(p1.X + 52, p1.Y - 42, m);
        Check(a.Pts[1].T == before.Pts[1].T.AddMinutes(5) && a.Pts[1].P == before.Pts[1].P + 10.0 && a.Pts[0].P == before.Pts[0].P && a.Pts[2].P == before.Pts[2].P,
            "kéo khớp 2: khớp 2 dời 5 nến / +10 giá, khớp khác đứng yên", $"{a.Pts[1].T:HH:mm} {a.Pts[1].P}");
        int u1 = ed.UndoCount; ed.Up();
        Check(ed.UndoCount == u1 + 1 && ed.Mode == VlMode.Idle, "thả chuột: thêm 1 bước hoàn tác");
        Check(ed.Key(VlKey.Undo) && ed.Shapes[0].SameAs(before), "Ctrl+Z: khớp về chỗ cũ");
        a = ed.Shapes[0];

        // kéo thân đường: dời cả hình
        p0 = VlEditor.Px(a.Pts[0], m); p1 = VlEditor.Px(a.Pts[1], m);
        mx = (p0.X + p1.X) / 2; my = (p0.Y + p1.Y) / 2;
        before = a.Clone();
        ed.Down(mx, my, true, m, out cap); ed.Move(mx + 30, my + 20, m); ed.Up();
        bool allShift = true;
        for (int i = 0; i < a.Pts.Count; i++) allShift &= a.Pts[i].T == before.Pts[i].T.AddMinutes(3) && a.Pts[i].P == before.Pts[i].P - 5.0;
        Check(allShift, "kéo thân đường: mọi khớp dời 3 nến / -5 giá");
        ed.Down(500, 300, false, m, out cap);
        Check(ed.Down(mx + 30, my + 20, false, m, out cap) == false, "chuột phải khi rảnh: để chart xử lý");
        // chuột phải giữa lúc kéo = huỷ
        before = a.Clone();
        p0 = VlEditor.Px(a.Pts[0], m);
        ed.Down(p0.X, p0.Y, true, m, out cap); ed.Move(p0.X + 80, p0.Y + 80, m); ed.Down(p0.X + 80, p0.Y + 80, false, m, out cap);
        Check(a.SameAs(before) && ed.Mode == VlMode.Idle, "chuột phải khi đang kéo khớp: về chỗ cũ");

        // ---------- Range
        int n0 = ed.Shapes.Count;
        Click(ed, "range", m);
        Check(ed.Mode == VlMode.PlaceRange && !ed.ButtonOn("arrow") && ed.ButtonOn("range"), "bấm nút Range");
        ed.Down(600, m.Y(28250), true, m, out cap);
        ed.Move(800, m.Y(28240), m);
        Check(ed.DraftShape.Pts[1].T == LinMap.T0.AddMinutes(80) && ed.DraftShape.Pts[1].P == 28240, "rê chuột: góc 2 bám theo");
        ed.Down(600, m.Y(28250), true, m, out cap);
        Check(ed.Mode == VlMode.PlaceRange && ed.Shapes.Count == n0, "góc 2 trùng góc 1: chưa tạo, chờ bấm lại");
        ed.Down(800, m.Y(28240), true, m, out cap);
        Check(ed.Mode == VlMode.Idle && ed.Shapes.Count == n0 + 1, "click 2 lần: tạo range box");
        var r = ed.Shapes[ed.Shapes.Count - 1];
        Check(r.Kind == VlShapeKind.Range && r.HandleCount == 4 && ed.SelectedId == r.Id, "range có 4 góc kéo, đang được chọn");
        ed.SelectedId = -1;
        float rx0 = m.X(r.Pts[0].T), rx1 = m.X(r.Pts[1].T), ry0 = m.Y(28250), ry1 = m.Y(28240);
        Check(VlEditor.HitShape(r, m, (rx0 + rx1) / 2, (ry0 + ry1) / 2, false, out _) == VlPart.None, "bấm bên trong range (không nền): không bắt, chart kéo bình thường");
        Check(VlEditor.HitShape(r, m, (rx0 + rx1) / 2, ry1 + 2, false, out _) == VlPart.Body, "bấm sát viền dưới: bắt được range");
        Check(VlEditor.HitShape(r, m, rx0, ry1, false, out int c2) == VlPart.Point && c2 == 2, "góc dưới-trái là điểm kéo số 2");
        // kéo góc dưới-trái: đổi mép trái + mép dưới, mép phải + mép trên giữ nguyên
        ed.Down(rx0, ry1, true, m, out cap); ed.Move(rx0 - 50, ry1 + 40, m); ed.Up();
        Check(r.Pts[0].T == LinMap.T0.AddMinutes(55) && r.Pts[1].P == 28230 && r.Pts[1].T == LinMap.T0.AddMinutes(80) && r.Pts[0].P == 28250,
            "kéo góc dưới-trái: mép trái + mép dưới đổi, 2 mép kia giữ nguyên", $"{r.Pts[0].T:HH:mm} {r.Pts[1].P}");
        Click(ed, "range", m); ed.Down(100, 100, true, m, out cap); ed.Down(1, 1, false, m, out cap);
        Check(ed.Mode == VlMode.Idle && ed.DraftShape == null && ed.Shapes.Count == n0 + 1, "chuột phải khi đang vẽ range: huỷ");

        // ✕ xoá, Xoá hết, hoàn tác
        ed.Down(rx0 + 100, ry0, true, m, out cap); ed.Up();
        Check(ed.SelectedId == r.Id, "bấm viền trên: chọn range");
        var cx = VlEditor.ShapeClose(r, m);
        ed.Down(cx.X + 3, cx.Y + 3, true, m, out cap);
        Check(ed.Shapes.Count == n0 && ed.SelectedId == -1, "bấm ✕: xoá range");
        Check(ed.Key(VlKey.Undo) && ed.Shapes.Count == n0 + 1, "Ctrl+Z: range quay lại");
        ed.Down(90, 20, true, m, out cap); ed.Down(100, m.Y(28200), true, m, out cap); ed.Down(100, m.Y(28210), true, m, out cap);
        int items = ed.Items.Count, shapes = ed.Shapes.Count;
        Click(ed, "clear", m);
        Check(ed.Items.Count == 0 && ed.Shapes.Count == 0, "Xoá hết: xoá cả lệnh lẫn hình vẽ");
        Check(ed.Key(VlKey.Undo) && ed.Items.Count == items && ed.Shapes.Count == shapes, "Ctrl+Z sau Xoá hết: lệnh + hình vẽ quay lại");
        Click(ed, "arrow", m); ed.Down(100, 100, true, m, out cap); ed.Down(150, 100, true, m, out cap);
        Click(ed, "range", m);
        Check(ed.Shapes.Count == shapes + 1 && ed.Mode == VlMode.PlaceRange, "đang vẽ Arrow (≥ 2 điểm) mà bấm nút khác: giữ Arrow, chuyển chế độ");
        ed.Key(VlKey.Esc);

        // ---------- lưu / nạp
        var txt = VlFmt.Save(ed.Items, ed.Shapes);
        var back = VlFmt.LoadShapes(txt);
        bool same = back.Count == ed.Shapes.Count;
        for (int i = 0; same && i < back.Count; i++) same = back[i].Id == ed.Shapes[i].Id && back[i].Kind == ed.Shapes[i].Kind && back[i].SameAs(ed.Shapes[i]);
        Check(same, "lưu rồi nạp lại hình vẽ: y nguyên");
        Check(VlFmt.Load(txt).Count == ed.Items.Count, "dòng hình vẽ không làm hỏng việc nạp lệnh");
        var ed2 = new VlEditor(); ed2.SetItems(VlFmt.Load(txt), back);
        long maxId = 0; foreach (var s in back) maxId = Math.Max(maxId, s.Id);
        ed2.LayoutButtons(8, 8); Click(ed2, "range", m); ed2.Down(10, 100, true, m, out cap);
        Check(ed2.DraftShape.Id > maxId, "id mới không trùng hình đã nạp");
        Check(VlFmt.LoadShapes("S;1;2;5;1\nS;x;1;1;1;2;2\nS;3;9;1;1;2;2\n").Count == 0, "dòng hỏng / sai loại: bỏ qua");
    }
}
