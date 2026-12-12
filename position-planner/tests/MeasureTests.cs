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
        Check(ed.DraftShape.Pts[1].P == 28235 && VlFmt.MeasureText(ed.DraftShape, 0.25).StartsWith("+35 điểm"), "rê chuột: điểm cuối bám tick, nhãn chạy theo",
            VlFmt.MeasureText(ed.DraftShape, 0.25));
        ed.Down(220, m.Y(28235.25), true, m, out cap);
        Check(ed.Mode == VlMode.Idle && ed.Shapes.Count == 1 && ed.Shapes[0].Kind == VlShapeKind.Measure && ed.Dirty, "bấm điểm cuối: tạo thước đo");
        var s = ed.Shapes[0];
        string t = VlFmt.MeasureText(s, 0.25);
        Check(t == "+35,25 điểm (141 tick) · +0,13%", "nhãn đi lên: điểm, tick, %", t);
        Check(VlFmt.MeasureBars(s, m.Bar) == "12 nến", "số nến giữa 2 điểm", VlFmt.MeasureBars(s, m.Bar));
        var dn = new VlShape { Kind = VlShapeKind.Measure };
        dn.Pts.Add(new VlPt(LinMap.T0, 28200)); dn.Pts.Add(new VlPt(LinMap.T0.AddMinutes(3), 28187.5));
        Check(VlFmt.MeasureText(dn, 0.25) == "−12,5 điểm (50 tick) · −0,04%", "nhãn đi xuống có dấu trừ", VlFmt.MeasureText(dn, 0.25));
        var big = new VlShape { Kind = VlShapeKind.Measure };
        big.Pts.Add(new VlPt(LinMap.T0, 28000)); big.Pts.Add(new VlPt(LinMap.T0, 28500));
        Check(VlFmt.MeasureText(big, 0.25) == "+500 điểm (2.000 tick) · +1,79%" && VlFmt.MeasureBars(big, m.Bar) == "0 nến", "số tick có dấu chấm ngăn nghìn", VlFmt.MeasureText(big, 0.25));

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
