// Test phím tắt Ctrl+Z / Delete / Esc (như TradingView).
using System;
using PositionPlannerNs;

static class KeyTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Phím] " + name, detail);

    public static void Run()
    {
        Console.WriteLine("\n--- Phím tắt ---");
        var m = new LinMap();
        bool cap;
        var ed = new VlEditor { Tick = 0.25 };
        ed.LayoutButtons(8, 8);

        // đặt 1 lệnh long
        ed.Down(10, 20, true, m, out cap); ed.Down(100, m.Y(28200), true, m, out cap);
        ed.Down(100, m.Y(28190), true, m, out cap); ed.Down(100, m.Y(28230), true, m, out cap);
        var p = ed.Items[0];
        Check(ed.UndoCount == 1, "đặt lệnh: có 1 bước hoàn tác");

        // Esc
        Check(ed.Key(VlKey.Esc) && ed.SelectedId == -1, "Esc khi đang chọn: bỏ chọn");
        Check(!ed.Key(VlKey.Esc), "Esc khi không có gì: không nuốt phím (để Optimus xử lý)");
        ed.Down(10, 20, true, m, out cap); ed.Down(300, m.Y(28300), true, m, out cap);
        Check(ed.Key(VlKey.Esc) && ed.Mode == VlMode.Idle && ed.Draft == null && ed.Items.Count == 1, "Esc khi đang đặt lệnh: huỷ lệnh đang đặt");
        var g = VlEditor.Geo(p, m);
        float bx = (g.X0 + g.X1) / 2, by = (g.YE + g.YTp) / 2;
        ed.Down(bx, by, true, m, out cap); ed.Move(bx + 100, by - 40, m);
        Check(ed.Key(VlKey.Esc) && ed.Mode == VlMode.Idle && p.Entry == 28200 && p.T0 == LinMap.T0.AddMinutes(10), "Esc khi đang kéo: huỷ kéo, lệnh về chỗ cũ", $"{p.Entry}");
        ed.Up();
        Check(ed.UndoCount == 1, "kéo bị Esc huỷ: không thêm bước hoàn tác");

        // Delete
        ed.SelectedId = -1;
        Check(!ed.Key(VlKey.Delete) && ed.Items.Count == 1, "Delete khi không chọn lệnh: không xoá, không nuốt phím");
        ed.Down(bx, by, true, m, out cap); ed.Up();
        ed.Dirty = false;
        Check(ed.Key(VlKey.Delete) && ed.Items.Count == 0 && ed.SelectedId == -1 && ed.Dirty, "Delete khi đang chọn: xoá lệnh, cần lưu");

        // Ctrl+Z
        Check(ed.Key(VlKey.Undo) && ed.Items.Count == 1 && ed.Items[0].Entry == 28200, "Ctrl+Z sau Delete: lệnh quay lại");
        p = ed.Items[0]; g = VlEditor.Geo(p, m); bx = (g.X0 + g.X1) / 2; by = (g.YE + g.YTp) / 2;
        ed.Down(bx, by, true, m, out cap); ed.Move(bx + 100, by - 40, m); ed.Up();
        Check(p.Entry == 28210, "dời lệnh lên 10 điểm");
        ed.Down(bx + 100, by - 40, true, m, out cap); ed.Up();
        int before = ed.UndoCount;
        ed.Down(bx + 100, by - 40, true, m, out cap); ed.Move(bx + 100, by - 40, m); ed.Up();
        Check(ed.UndoCount == before, "bấm chọn không kéo: không thêm bước hoàn tác");
        Check(ed.Key(VlKey.Undo) && ed.Items[0].Entry == 28200 && ed.Items[0].T0 == LinMap.T0.AddMinutes(10), "Ctrl+Z sau khi dời: lệnh về chỗ cũ");
        g = VlEditor.Geo(ed.Items[0], m);
        ed.Down(g.X0, g.YE, true, m, out cap);
        ed.Move(g.X0, m.Y(28205), m); ed.Up();
        Check(ed.Items[0].Entry == 28205 && ed.Key(VlKey.Undo) && ed.Items[0].Entry == 28200, "Ctrl+Z sau khi kéo point 2: giá vào về chỗ cũ");
        Check(ed.Key(VlKey.Undo) && ed.Items.Count == 0, "Ctrl+Z tiếp: bỏ cả lệnh vừa đặt");
        Check(!ed.Key(VlKey.Undo), "hết lịch sử: Ctrl+Z không nuốt phím");

        // Xoá hết + ✕ cũng hoàn tác được
        ed.Down(10, 20, true, m, out cap); ed.Down(100, m.Y(28200), true, m, out cap);
        ed.Down(100, m.Y(28190), true, m, out cap); ed.Down(100, m.Y(28230), true, m, out cap);
        ed.Down(10, 20, true, m, out cap); ed.Down(500, m.Y(28300), true, m, out cap);
        ed.Down(500, m.Y(28310), true, m, out cap); ed.Down(500, m.Y(28280), true, m, out cap);
        ed.Down(ed.Buttons[2].Box.X + 2, ed.Buttons[2].Box.Y + 2, true, m, out cap);
        Check(ed.Items.Count == 0 && ed.Key(VlKey.Undo) && ed.Items.Count == 2, "Ctrl+Z sau Xoá hết: cả 2 lệnh quay lại");
        var q = ed.Items[1]; ed.SelectedId = q.Id; g = VlEditor.Geo(q, m);
        ed.Down(g.Close.X + 3, g.Close.Y + 3, true, m, out cap);
        Check(ed.Items.Count == 1 && ed.Key(VlKey.Undo) && ed.Items.Count == 2, "Ctrl+Z sau ✕: lệnh quay lại");

        // đang đặt dở: Ctrl+Z bỏ lệnh đang đặt, không đụng lệnh cũ
        ed.Down(10, 20, true, m, out cap); ed.Down(700, m.Y(28250), true, m, out cap);
        Check(ed.Key(VlKey.Undo) && ed.Mode == VlMode.Idle && ed.Draft == null && ed.Items.Count == 2, "đang đặt dở: Ctrl+Z bỏ lệnh đang đặt");

        // nạp lại từ file (chart khác ghi): xoá lịch sử để Ctrl+Z không ghi đè lệnh của chart kia
        ed.SetItems(VlFmt.Load(VlFmt.Save(ed.Items)));
        Check(ed.UndoCount == 0, "nạp lại từ file: xoá lịch sử hoàn tác");
    }
}
