// Test thước đo khoảng giá: nút "↕ Đo", bấm điểm đầu → điểm cuối, nhãn điểm / tick / % / số nến, chọn / dời / xoá / lưu.
using System;
using PositionPlannerNs;

static class MeasureTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Đo] " + name, detail);
    static void Click(VlEditor ed, string key, IVlMap m) { var b = ed.Btn(key).Box; ed.Down(b.X + 2, b.Y + 2, true, m, out _); }

    public static void Run()
    {
        Console.WriteLine("\n--- Thước đo ---");
        var m = new LinMap();
        bool cap;
        var ed = new VlEditor { Tick = 0.25, RightEdge = 1200 };
        ed.LayoutButtons(1300 - 8 - VlEditor.ButtonsWidth, 8);
        Check(ed.Btn("measure") != null && ed.Btn("measure").Text == "↕ Đo", "có nút ↕ Đo");
        Click(ed, "measure", m);
        Check(ed.Mode == VlMode.PlaceMeasure && ed.ButtonOn("measure") && ed.Hint.StartsWith("Bấm điểm đầu"), "bấm nút: vào chế độ đo");
        ed.Down(100, m.Y(28200), true, m, out cap);
        Check(ed.DraftShape != null && ed.DraftShape.Kind == VlShapeKind.Measure && ed.Hint.StartsWith("Bấm điểm cuối"), "bấm điểm đầu");
        ed.Move(220, m.Y(28235.1), m);
        Check(ed.DraftShape.Pts[1].P == 28235 && VlFmt.MeasureText(ed.DraftShape).StartsWith("+35 điểm"), "rê chuột: điểm cuối bám tick, nhãn chạy theo",
            VlFmt.MeasureText(ed.DraftShape));
        ed.Down(220, m.Y(28235.25), true, m, out cap);
        Check(ed.Mode == VlMode.Idle && ed.Shapes.Count == 1 && ed.Shapes[0].Kind == VlShapeKind.Measure && ed.Dirty, "bấm điểm cuối: tạo thước đo");
        var s = ed.Shapes[0];
        string t = VlFmt.MeasureText(s);
        Check(t == "+35,25 điểm · 12 phút", "nhãn đi lên: khoảng giá + thời gian, một dòng", t);
        var dn = new VlShape { Kind = VlShapeKind.Measure };
        dn.Pts.Add(new VlPt(LinMap.T0, 28200)); dn.Pts.Add(new VlPt(LinMap.T0.AddMinutes(90), 28187.5));
        Check(VlFmt.MeasureText(dn) == "−12,5 điểm · 1 giờ 30 phút", "nhãn đi xuống có dấu trừ", VlFmt.MeasureText(dn));
        Check(VlFmt.Dur(TimeSpan.FromHours(2)) == "2 giờ" && VlFmt.Dur(TimeSpan.FromHours(27.5)) == "1 ngày 3 giờ" && VlFmt.Dur(TimeSpan.FromHours(-1)) == "1 giờ"
              && VlFmt.Dur(TimeSpan.Zero) == "0 phút", "định dạng thời gian (vẽ ngược chiều vẫn dương)");

        // chọn / dời bằng thân hộp (có nền nên bấm trong hộp là chọn)
        ed.SelectedId = -1;
        Check(VlEditor.HitShape(s, m, 160, m.Y(28220), false, out _) == VlPart.Body, "bấm trong hộp đo: trúng thân");
        Check(VlEditor.HitShape(s, m, 400, m.Y(28220), false, out _) == VlPart.None, "bấm ngoài hộp: không trúng (chart kéo bình thường)");
        Check(s.HandleCount == 4, "4 điểm kéo như Range");

        // chuột phải khi đang đo = huỷ
        Click(ed, "measure", m);
        ed.Down(100, m.Y(28200), true, m, out cap);
        ed.Down(100, 300, false, m, out cap);
        Check(ed.Mode == VlMode.Idle && ed.Shapes.Count == 1, "chuột phải khi đang đo: huỷ");

        // lưu / nạp
        var back = VlFmt.LoadShapes(VlFmt.Save(ed.Items, ed.Shapes));
        Check(back.Count == 1 && back[0].Kind == VlShapeKind.Measure && back[0].SameAs(s), "lưu rồi nạp: thước đo y nguyên");
        // Delete xoá
        ed.SelectedId = s.Id;
        Check(ed.Key(VlKey.Delete) && ed.Shapes.Count == 0, "Delete xoá thước đo đang chọn");
        Check(ed.Key(VlKey.Undo) && ed.Shapes.Count == 1, "Ctrl+Z lấy lại");
    }
}
