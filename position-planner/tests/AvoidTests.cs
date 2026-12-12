// Test giờ né trade (nền xám NQ): mở cửa phiên Mỹ ±15' theo giờ New York, tin USD mức cao ±15', gộp khoảng, ánh xạ sang nến.
using System;
using System.Collections.Generic;
using System.Linq;
using PositionPlannerNs;

static class AvoidTests
{
    static void Check(bool ok, string name, string detail = "") => Tests.Check(ok, "[Né trade] " + name, detail);
    static DateTime U(int y, int mo, int d, int h, int mi) => new DateTime(y, mo, d, h, mi, 0, DateTimeKind.Utc);

    public static void Run()
    {
        Console.WriteLine("\n--- Giờ né trade ---");
        Check(VlAvoid.IsNq("/NQZ26:XCME") && VlAvoid.IsNq("NQZ26") && VlAvoid.IsNq("MNQH27") && VlAvoid.IsNq("/MNQZ26:XCME"), "nhận NQ / MNQ");
        Check(!VlAvoid.IsNq("GCZ26") && !VlAvoid.IsNq("/MBTZ26:XCME") && !VlAvoid.IsNq("") && !VlAvoid.IsNq(null), "mã khác không tô");

        var ny = VlAvoid.NewYork();
        Check(ny != null, "máy có múi giờ New York");
        // mùa đông: thứ Sáu 11/12/2026, 9:30 NY = 14:30 UTC = 21:30 VN
        var w = VlAvoid.Windows(U(2026, 12, 11, 0, 0), U(2026, 12, 12, 0, 0), null, ny);
        Check(w.Count == 1 && w[0].A == U(2026, 12, 11, 14, 15) && w[0].B == U(2026, 12, 11, 14, 45) && w[0].Label == "Mở cửa Mỹ",
            "mùa đông: 14:15–14:45 UTC (21:15–21:45 VN)", w.Count > 0 ? $"{w[0].A:HH:mm}-{w[0].B:HH:mm}" : "rỗng");
        // mùa hè: 15/07/2026, 9:30 NY = 13:30 UTC
        w = VlAvoid.Windows(U(2026, 7, 15, 0, 0), U(2026, 7, 16, 0, 0), null, ny);
        Check(w.Count == 1 && w[0].A == U(2026, 7, 15, 13, 15) && w[0].B == U(2026, 7, 15, 13, 45), "mùa hè: 13:15–13:45 UTC (20:15–20:45 VN)");
        // ngày đổi giờ: thứ Hai 09/03/2026 (Mỹ vừa sang giờ mùa hè hôm 08/03) ⇒ 13:30 UTC
        w = VlAvoid.Windows(U(2026, 3, 9, 0, 0), U(2026, 3, 10, 0, 0), null, ny);
        Check(w.Count == 1 && w[0].A == U(2026, 3, 9, 13, 15), "ngày sau khi Mỹ đổi giờ mùa hè dùng giờ mới");
        Check(VlAvoid.Windows(U(2026, 12, 12, 0, 0), U(2026, 12, 14, 0, 0), null, ny).Count == 0, "thứ Bảy, Chủ nhật: không tô");
        Check(VlAvoid.Windows(U(2026, 12, 7, 0, 0), U(2026, 12, 12, 0, 0), null, ny).Count == 5, "một tuần: 5 lần mở cửa");

        // tin
        var json = "[{\"title\":\"CPI m\\/m\",\"country\":\"USD\",\"date\":\"2026-12-10T08:30:00-05:00\",\"impact\":\"High\",\"forecast\":\"0.3%\",\"previous\":\"0.2%\"}," +
                   "{\"title\":\"Core CPI m\\/m\",\"country\":\"USD\",\"date\":\"2026-12-10T08:30:00-05:00\",\"impact\":\"High\",\"forecast\":\"\",\"previous\":\"\"}," +
                   "{\"title\":\"ISM Services PMI\",\"country\":\"USD\",\"date\":\"2026-12-11T10:00:00-05:00\",\"impact\":\"High\",\"forecast\":\"\",\"previous\":\"\"}," +
                   "{\"title\":\"Crude Oil Inventories\",\"country\":\"USD\",\"date\":\"2026-12-10T10:30:00-05:00\",\"impact\":\"Medium\",\"forecast\":\"\",\"previous\":\"\"}," +
                   "{\"title\":\"ECB Press Conference\",\"country\":\"EUR\",\"date\":\"2026-12-10T08:45:00-05:00\",\"impact\":\"High\",\"forecast\":\"\",\"previous\":\"\"}," +
                   "{\"title\":\"Bank Holiday\",\"country\":\"USD\",\"date\":\"2026-12-25T00:00:00-05:00\",\"impact\":\"Holiday\",\"forecast\":\"\",\"previous\":\"\"}]";
        var news = VlAvoid.ParseFf(json);
        Check(news.Count == 3 && news[0].Title == "CPI m/m" && news[0].Utc == U(2026, 12, 10, 13, 30), "lọc feed: chỉ tin USD mức cao (bỏ Medium, EUR, ngày nghỉ)",
            string.Join(" | ", news.Select(n => n.Title)));
        w = VlAvoid.Windows(U(2026, 12, 10, 0, 0), U(2026, 12, 11, 0, 0), news, ny);
        Check(w.Count == 2 && w[0].A == U(2026, 12, 10, 13, 15) && w[0].B == U(2026, 12, 10, 13, 45) && w[0].Label == "Tin CPI m/m · Tin Core CPI m/m",
            "hai tin cùng giờ: một dải ±15', nhãn gộp", w.Count > 0 ? w[0].Label : "");
        Check(w[1].A == U(2026, 12, 10, 14, 15) && w[1].Label == "Mở cửa Mỹ", "dải mở cửa cùng ngày tách riêng");
        // tin 10:00 NY (15:00 UTC) chạm dải mở cửa (14:45) ⇒ gộp thành 14:15–15:15
        w = VlAvoid.Windows(U(2026, 12, 11, 0, 0), U(2026, 12, 12, 0, 0), news, ny);
        Check(w.Count == 1 && w[0].A == U(2026, 12, 11, 14, 15) && w[0].B == U(2026, 12, 11, 15, 15) && w[0].Label == "Mở cửa Mỹ · Tin ISM Services PMI",
            "tin 10:00 NY chạm dải mở cửa: gộp một dải 14:15–15:15", w.Count > 0 ? $"{w[0].A:HH:mm}-{w[0].B:HH:mm} {w[0].Label}" : "");
        Check(VlAvoid.Windows(U(2026, 12, 11, 14, 40), U(2026, 12, 11, 14, 50), null, ny).Count == 1, "khoảng nhìn cắt ngang dải vẫn lấy dải");

        var ll = VlAvoid.LabelLines("Tin CPI m/m · Tin Core CPI m/m");
        Check(ll.Count == 2 && ll[0] == "Tin CPI m/m" && ll[1] == "Tin Core CPI m/m", "nhãn tin: mỗi tin một dòng");
        ll = VlAvoid.LabelLines("Tin A · Tin B · Tin C · Tin D · Tin E");
        Check(ll.Count == 3 && ll[1] == "Tin B" && ll[2] == "+3 tin", "nhãn nhiều tin: tối đa 3 dòng, dư ghi \"+n tin\"", string.Join("|", ll));
        Check(VlAvoid.LabelLines("Mở cửa Mỹ").Count == 1 && VlAvoid.LabelLines("").Count == 0, "nhãn mở cửa một dòng; rỗng thì không vẽ");

        // lịch tích luỹ (để tuần cũ vẫn có tin)
        var now = U(2026, 12, 12, 0, 0);
        var old = new List<VlNews> { new VlNews { Utc = U(2026, 12, 3, 13, 30), Title = "Non-Farm Employment Change" }, new VlNews { Utc = U(2026, 6, 1, 13, 30), Title = "rất cũ" } };
        var mg = VlAvoid.Merge(old, news.Concat(news).ToList(), now);
        Check(mg.Count == 4 && mg[0].Title == "Non-Farm Employment Change", "gộp lịch cũ + mới: bỏ trùng, bỏ tin cũ hơn 120 ngày", mg.Count.ToString());
        var back = VlAvoid.Load(VlAvoid.Save(mg));
        Check(back.Count == 4 && back.Zip(mg, (a, b) => a.Utc == b.Utc && a.Title == b.Title).All(x => x) && back[0].Utc.Kind == DateTimeKind.Utc, "ghi / đọc file lịch giữ nguyên");
        Check(VlAvoid.Load("rác\nabc|def\n").Count == 0, "file hỏng: bỏ qua dòng lỗi");

        // ánh xạ sang nến
        var win = VlAvoid.Windows(U(2026, 12, 11, 0, 0), U(2026, 12, 12, 0, 0), null, ny);
        List<DateTime> Opens(int min, DateTime a, DateTime b) { var l = new List<DateTime>(); for (var t = a; t < b; t = t.AddMinutes(min)) l.Add(t); return l; }
        var sp = VlAvoid.Spans(Opens(30, U(2026, 12, 11, 10, 0), U(2026, 12, 11, 20, 0)), TimeSpan.FromMinutes(30), win);
        Check(sp.Count == 1 && sp[0].First == U(2026, 12, 11, 14, 0) && sp[0].Last == U(2026, 12, 11, 14, 30), "M30: tô 2 nến 14:00 và 14:30 (chứa 14:15–14:45)");
        sp = VlAvoid.Spans(Opens(5, U(2026, 12, 11, 10, 0), U(2026, 12, 11, 20, 0)), TimeSpan.FromMinutes(5), win);
        Check(sp.Count == 1 && sp[0].First == U(2026, 12, 11, 14, 15) && sp[0].Last == U(2026, 12, 11, 14, 40), "M5: nến 14:15 → 14:40");
        sp = VlAvoid.Spans(Opens(1, U(2026, 12, 11, 14, 0), U(2026, 12, 11, 15, 0)), TimeSpan.FromMinutes(1), win);
        Check(sp.Count == 1 && sp[0].First == U(2026, 12, 11, 14, 15) && sp[0].Last == U(2026, 12, 11, 14, 44), "M1: nến 14:15 → 14:44");
        sp = VlAvoid.Spans(Opens(30, U(2026, 12, 11, 16, 0), U(2026, 12, 11, 20, 0)), TimeSpan.FromMinutes(30), win);
        Check(sp.Count == 0, "không có nến trong dải: không tô");
        var gap = new List<DateTime> { U(2026, 12, 11, 14, 0), U(2026, 12, 11, 15, 0) };
        Check(VlAvoid.Spans(gap, TimeSpan.FromMinutes(30), win).Count == 1, "nến thưa vẫn bắt đúng nến giao dải");
    }
}
