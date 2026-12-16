// Test zone canh lệnh: ghi chú (lưu / nạp / hoàn tác), nhãn "Canh mua / Canh bán", báo chạm Telegram, lấy token từ workspace.
using System;
using System.Collections.Generic;
using System.Linq;
using PositionPlannerNs;
using ZoneCallNs;

static class ZoneAlertTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Zone báo] " + name, detail);
    static VlShape Z(long id, double lo, double hi, DateTime t0)
    {
        var z = new VlShape { Id = id, Kind = VlShapeKind.Zone };
        z.Pts.Add(new VlPt(t0, hi)); z.Pts.Add(new VlPt(t0.AddMinutes(30), lo));
        return z;
    }

    public static void Run()
    {
        Console.WriteLine("\n--- Zone: ghi chú + báo chạm ---");
        var t0 = LinMap.T0;
        // ghi chú
        var ed = new VlEditor { Tick = 0.25 };
        var z = Z(7, 28180, 28200, t0);
        ed.SetItems(new List<VlPos>(), new List<VlShape> { z });
        ed.SelectedId = 7;
        Check(ed.SelectedZone == z && ed.Hint != null && ed.Hint.Contains("Bấm đúp"), "chọn zone: có gợi ý bấm đúp để ghi chú");
        Check(ed.SetText(7, "  HVN tuần + VWAP\r\n") && z.Text == "HVN tuần + VWAP" && ed.Dirty, "đặt ghi chú (cắt khoảng trắng)");
        Check(!ed.SetText(7, "HVN tuần + VWAP"), "ghi chú y cũ: không đổi");
        Check(ed.Key(VlKey.Undo) && ed.Shapes[0].Text == "", "Ctrl+Z bỏ ghi chú");
        ed.SetText(7, "POC; VAH \\ dòng 1\ndòng 2");
        var txt = VlFmt.Save(ed.Items, ed.Shapes);
        var back = VlFmt.LoadShapes(txt);
        Check(back.Count == 1 && back[0].Text == "POC; VAH \\ dòng 1\ndòng 2" && back[0].SameAs(ed.Shapes[0]), "lưu / nạp giữ nguyên ghi chú (có ; \\ và xuống dòng)", back.Count > 0 ? back[0].Text : "");
        Check(VlFmt.Load(txt).Count == 0, "dòng ghi chú không bị đọc nhầm thành lệnh");
        var r = new VlShape { Id = 8, Kind = VlShapeKind.Range }; r.Pts.Add(new VlPt(t0, 1)); r.Pts.Add(new VlPt(t0, 2));
        ed.SetItems(new List<VlPos>(), new List<VlShape> { r });
        Check(!ed.SetText(8, "x"), "chỉ zone mới có ghi chú");

        // bấm đúp: tìm zone dưới chuột, cả phần kéo dài sang phải
        var m = new LinMap();
        var ez = new VlEditor { Tick = 0.25, RightEdge = 1200 };
        var za = Z(11, 28180, 28200, t0); var zb = Z(12, 28190, 28210, t0.AddMinutes(5));
        ez.SetItems(new List<VlPos>(), new List<VlShape> { za, zb });
        Check(ez.ZoneAt(100, m.Y(28185), m) == 11, "bấm trong phần zone đã vẽ");
        Check(ez.ZoneAt(1100, m.Y(28185), m) == 11, "bấm trong phần kéo dài sang phải vẫn nhận zone");
        Check(ez.ZoneAt(150, m.Y(28195), m) == 12, "hai zone chồng nhau: lấy zone nằm trên");
        Check(ez.ZoneAt(1100, m.Y(28300), m) == -1 && ez.ZoneAt(-50, m.Y(28185), m) == -1, "ngoài zone / trước mép trái: không nhận");

        // nhãn
        Check(VlZoneAlert.Label(1, "HVN + VWAP") == "Canh mua · HVN + VWAP" && VlZoneAlert.Label(-1, "") == "Canh bán" && VlZoneAlert.Label(0, "a\nb") == "a · b",
            "nhãn chart: phía + ghi chú");

        // báo chạm
        var al = new VlZoneAlert();
        var zs = new List<VlShape> { Z(1, 28180, 28200, t0) };
        zs[0].Text = "HVN";
        var now = t0.AddHours(1);
        Check(al.Step(zs, 28230, now).Count == 0 && al.SideOf(zs[0]) == 1, "giá trên zone: chưa chạm, phía = canh mua");
        Check(al.Step(zs, 28210, now.AddSeconds(5)).Count == 0, "tới gần chưa chạm: không báo");
        var h = al.Step(zs, 28199.75, now.AddSeconds(10));
        Check(h.Count == 1 && h[0].Side == 1, "chạm từ trên xuống: 1 tin, canh mua");
        Check(al.Step(zs, 28190, now.AddSeconds(20)).Count == 0 && al.Step(zs, 28230, now.AddMinutes(1)).Count == 0 && al.Step(zs, 28195, now.AddMinutes(2)).Count == 0,
            "ra rồi vào lại trong 15 phút: không báo lại");
        al.Step(zs, 28240, now.AddMinutes(20));
        Check(al.Step(zs, 28199, now.AddMinutes(21)).Count == 1, "ra khỏi zone + qua 15 phút: chạm lại thì báo");
        al.Step(zs, 28150, now.AddMinutes(40));
        h = al.Step(zs, 28181, now.AddMinutes(41));
        Check(h.Count == 1 && h[0].Side == -1, "chạm từ dưới lên: canh bán");
        // nhảy qua zone giữa 2 nhịp
        var al2 = new VlZoneAlert();
        al2.Step(zs, 28250, now);
        h = al2.Step(zs, 28150, now.AddSeconds(1));
        Check(h.Count == 1 && h[0].Side == 1, "giá nhảy xuyên qua zone giữa 2 nhịp: vẫn báo (từ trên)");
        // mới thấy zone khi giá đang trong zone: chưa báo
        var al3 = new VlZoneAlert();
        Check(al3.Step(zs, 28190, now).Count == 0 && al3.Step(zs, 28191, now.AddSeconds(1)).Count == 0, "giá đang trong zone lúc mới vẽ: không báo");
        Check(al3.Step(zs, 28170, now.AddSeconds(2)).Count == 0 && al3.Step(zs, 28185, now.AddSeconds(3)).Count == 1, "ra khỏi zone rồi quay lại: báo");
        // kéo đổi biên: canh lại
        var al4 = new VlZoneAlert();
        al4.Step(zs, 28230, now);
        zs[0].Pts[0] = new VlPt(t0, 28215);
        Check(al4.Step(zs, 28214, now.AddSeconds(1)).Count == 0, "vừa kéo zone tới chỗ giá: canh lại, không báo ngay");
        zs[0].Pts[0] = new VlPt(t0, 28200);
        // zone ở tương lai
        var zf = new List<VlShape> { Z(2, 28180, 28200, now.AddHours(1)) };
        var al5 = new VlZoneAlert(); al5.Step(zf, 28230, now);
        Check(al5.Step(zf, 28190, now.AddSeconds(1)).Count == 0, "zone vẽ ở tương lai: chưa canh");

        string msg = VlZoneAlert.AlertText("NQZ26", zs[0], 1, x => VlFmt.Pts(x));
        Check(msg == "🔔 NQZ26: giá chạm zone 28180–28200 từ trên xuống → canh mua\n📝 HVN", "mẫu tin Telegram", msg);
        Check(VlZoneAlert.AlertText("NQZ26", Z(3, 28180.25, 28200.5, t0), -1, x => VlFmt.Pts(x)) == "🔔 NQZ26: giá chạm zone 28180,25–28200,5 từ dưới lên → canh bán", "mẫu tin không ghi chú");
        var k1 = VlZoneAlert.Key("/NQZ26:XCME", new VlZoneHit { Zone = zs[0], Utc = now });
        Check(k1 == "_NQZ26_XCME_1_202611271500" && k1 == VlZoneAlert.Key("/NQZ26:XCME", new VlZoneHit { Zone = zs[0], Utc = now.AddSeconds(30) }),
            "khoá chống trùng: cùng zone cùng phút = 1 tin (nhiều chart)", k1);

        // gọi điện (CallMeBot)
        Check(VlCall.ParseUser("@abc_123\r\n") == "@abc_123" && VlCall.ParseUser("\uFEFFabc_123") == "@abc_123" && VlCall.ParseUser("+84912345678") == "+84912345678", "call.txt: username / số điện thoại");
        Check(VlCall.ParseUser("") == "" && VlCall.ParseUser(null) == "" && VlCall.ParseUser("a b&x=1") == "", "call.txt rỗng / sai dạng: không gọi");
        Check(VlCall.SpeakSym("/NQZ26:XCME") == "NQ" && VlCall.SpeakSym("/MBTZ26:XCME") == "MBT" && VlCall.SpeakSym("GCG7") == "GC" && VlCall.SpeakSym("/NQ:XCME") == "NQ", "đọc mã gọn");
        string sp = VlZoneAlert.SpeechText("/NQZ26:XCME", zs[0], 1, x => VlFmt.Pts(x));
        Check(sp == "NQ chạm zone 28180 đến 28200, canh mua. HVN", "lời đọc", sp);
        Check(VlCall.Url("@ab_c", "chạm & x").Contains("user=%40ab_c&text=ch%E1%BA%A1m%20%26%20x&lang=vi-VN"), "link gọi mã hoá UTF-8", VlCall.Url("@ab_c", "chạm & x"));
        Check(VlCall.Classify("Autorization OK ... Result: Line is busy (call queued).") == VlCallResult.Ok
            && VlCall.Classify("ERROR: Two calls to the same user (@x) within 65 seconds is not allowed.") == VlCallResult.TooSoon
            && VlCall.Classify("Authorization for user @x is not received. Warning! User not authorized.") == VlCallResult.NotAuthorized
            && VlCall.Classify("Starting Telegram Audio Call. Error: Calls are not allowed in your Telegram Settings.") == VlCallResult.Blocked
            && VlCall.Classify("Text to speech: Something went wrong: -Error hidden-") == VlCallResult.Error && VlCall.Classify("") == VlCallResult.Error, "đọc kết quả CallMeBot");
        var cq = new VlCallQueue();
        cq.Add("A", now);
        Check(cq.Take(now) == "A" && cq.Count == 0, "hàng chờ: cuộc đầu gọi ngay");
        cq.Add("B", now.AddSeconds(5)); cq.Add("C", now.AddSeconds(20)); cq.Add("C", now.AddSeconds(21));
        Check(cq.Take(now.AddSeconds(30)) == null && cq.Count == 3 && Math.Abs(cq.WaitSec(now.AddSeconds(30)) - 40) < 1e-6, "hàng chờ: chưa đủ 70 giây thì đợi");
        Check(cq.Take(now.AddSeconds(70)) == "C. B" && cq.Count == 0, "hàng chờ: gộp các lần chạm, mới nhất trước, bỏ trùng");
        cq.Add("D", now.AddSeconds(80));
        Check(cq.Take(now.AddSeconds(80 + 181)) == null && cq.Count == 0, "hàng chờ: quá 3 phút thì bỏ");

        // hai indicator (hai DLL) chung một giờ gọi
        string gf = System.IO.Path.GetTempFileName();
        Check(VlCallGate.Reserve(gf, now) == 0, "giờ gọi chung: cuộc đầu được gọi");
        Check(Math.Abs(VlCallGate.Reserve(gf, now.AddSeconds(30)) - 40) < 1e-6, "giờ gọi chung: indicator kia gọi sau 30 giây thì chờ thêm 40 giây");
        Check(VlCallGate.Reserve(gf, now.AddSeconds(70)) == 0 && VlCallGate.Reserve(gf, now.AddSeconds(71)) > 0, "giờ gọi chung: đủ 70 giây thì gọi và ghi giờ mới");
        Check(VlCallGate.Reserve(gf, now.AddHours(-1)) == 0, "giờ gọi chung: đồng hồ bị chỉnh lùi thì không kẹt");
        using (new System.IO.FileStream(gf, System.IO.FileMode.Open, System.IO.FileAccess.ReadWrite, System.IO.FileShare.None))
            Check(VlCallGate.Reserve(gf, now.AddHours(1)) == 1, "giờ gọi chung: file đang bị giữ thì thử lại sau 1 giây");
        System.IO.File.Delete(gf);

        // token từ workspace
        string item(string n, string v) => $"<Item>\n  <Name>{n}</Name>\n  <Type>SettingItemString</Type>\n  <Value>{v}</Value>\n</Item>\n";
        string tok = "123456789:AAH" + new string('x', 32);
        string xml = item("Token bot", tok) + item("Chat ID", "-1001234567") + item("Token bot", "") + item("Chat ID", "");
        var (t, c) = VlTele.Extract(new[] { xml, xml, item("Token bot", "999999999:BBH" + new string('y', 32)) + item("Chat ID", "42424242") });
        Check(t == tok && c == "-1001234567", "lấy token + chat id hay dùng nhất trong workspace");
        Check(VlTele.Extract(new[] { item("Chat ID", "1") }).token == "", "không có token: rỗng");
    }
}
