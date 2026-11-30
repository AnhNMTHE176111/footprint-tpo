// Test cho StrongBarAlert (StackedImbalance.cs): nến mạnh = stacked imbalance + chấm cùng phía, CẢ HAI ở thân/đít (buy) hoặc thân/đầu (sell)
// + delta cùng chiều + nến cùng màu -> báo Telegram. Chạy chung trong tests/Program.cs.
using System;
using System.Collections.Generic;
using OrderFlowBubbles;

static class StrongBarTests
{
    static int _fail;
    static void Check(bool ok, string name, string detail = "")
    {
        Console.WriteLine((ok ? "  OK   " : "  FAIL ") + name + (detail.Length > 0 ? "  -> " + detail : ""));
        if (!ok) _fail++;
    }

    static List<(double, int)> Dots(params (double, int)[] d) => new List<(double, int)>(d);
    // vùng mặc định nằm ở THÂN nến (102–106) cho cả nến xanh 100→110 và nến đỏ 110→100
    static List<(double, double, int)> Z(params int[] z) { var l = new List<(double, double, int)>(); foreach (int s in z) l.Add((102, 106, s)); return l; }
    static List<(double, double, int)> ZP(params (double, double, int)[] z) => new List<(double, double, int)>(z);

    public static int Run()
    {
        Console.WriteLine("[Strong-1] Nen manh tang (nen xanh mo 100 dong 110, high 115, low 95)");
        // buy: chấm buy ở thân (105), đít (97), đúng giá đóng (110) -> có; ở râu trên (112) -> không
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), Z(1)) == 1, "cham buy o than + SI buy + delta duong -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((97, 1)), Z(1)) == 1, "cham buy o dit (rau duoi) -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((110, 1)), Z(1)) == 1, "cham buy dung gia dong -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((112, 1)), Z(1)) == 0, "cham buy o rau tren -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((112, 1), (103, 1)), Z(1)) == 1, "mot cham rau tren + mot cham than -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, -1)), Z(1)) == 0, "chi co cham sell -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), Z(-1)) == 0, "chi co SI sell -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), Z()) == 0, "khong co SI -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots(), Z(1)) == 0, "khong co cham -> khong");
        Check(StrongBarAlert.Detect(100, 110, -5, Dots((105, 1)), Z(1)) == 0, "delta am -> khong");
        Check(StrongBarAlert.Detect(100, 110, 0, Dots((105, 1)), Z(1)) == 0, "delta 0 -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), Z(-1, 1)) == 1, "SI ca hai phia, co buy -> +1");

        Console.WriteLine("[Strong-2] Nen manh giam (nen do mo 110 dong 100, high 115, low 95)");
        Check(StrongBarAlert.Detect(110, 100, -50, Dots((105, -1)), Z(-1)) == -1, "cham sell o than -> -1");
        Check(StrongBarAlert.Detect(110, 100, -50, Dots((113, -1)), Z(-1)) == -1, "cham sell o dau (rau tren) -> -1");
        Check(StrongBarAlert.Detect(110, 100, -50, Dots((97, -1)), Z(-1)) == 0, "cham sell o rau duoi -> khong");
        Check(StrongBarAlert.Detect(110, 100, 30, Dots((105, -1)), Z(-1)) == 0, "delta duong -> khong");

        Console.WriteLine("[Strong-3] Nen khong cung mau");
        Check(StrongBarAlert.Detect(100, 100, 50, Dots((100, 1)), Z(1)) == 0, "doji (mo = dong) -> khong");
        Check(StrongBarAlert.Detect(110, 100, 50, Dots((105, 1)), Z(1)) == 0, "nen do nhung delta duong + buy -> khong");

        Console.WriteLine("[Strong-5] Vi tri vung stacked imbalance (diem giua vung so voi gia dong)");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), ZP((96, 99, 1))) == 1, "buy: SI o dit (rau duoi) -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), ZP((111, 114, 1))) == 0, "buy: SI o rau tren -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), ZP((108, 112, 1))) == 1, "buy: SI vat qua gia dong, diem giua 110 = gia dong -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), ZP((109, 113, 1))) == 0, "buy: SI vat qua gia dong, diem giua 111 > dong -> khong");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((105, 1)), ZP((111, 114, 1), (96, 99, 1))) == 1, "buy: mot SI rau tren + mot SI dit -> +1");
        Check(StrongBarAlert.Detect(100, 110, 50, Dots((97, 1)), ZP((106, 109, 1))) == 1, "buy: cham o dit, SI o than (khong can cung cho) -> +1");
        Check(StrongBarAlert.Detect(110, 100, -50, Dots((105, -1)), ZP((111, 114, -1))) == -1, "sell: SI o dau (rau tren) -> -1");
        Check(StrongBarAlert.Detect(110, 100, -50, Dots((105, -1)), ZP((96, 99, -1))) == 0, "sell: SI o rau duoi -> khong");
        Check(StrongBarAlert.Detect(110, 100, -50, Dots((105, -1)), ZP((98, 102, -1))) == -1, "sell: SI diem giua 100 = gia dong -> -1");

        Console.WriteLine("[Strong-4] Moi + khoa + noi dung tin");
        var close = new DateTime(2026, 11, 30, 14, 35, 0, DateTimeKind.Utc);
        Check(StrongBarAlert.IsFresh(close, close.AddSeconds(5), 1), "vua dong 5 giay -> moi");
        Check(StrongBarAlert.IsFresh(close, close.AddMinutes(2), 1) && !StrongBarAlert.IsFresh(close, close.AddMinutes(2.5), 1), "M1: toi da 2 phut");
        Check(StrongBarAlert.IsFresh(close, close.AddMinutes(9), 5) && !StrongBarAlert.IsFresh(close, close.AddMinutes(11), 5), "M5: toi da 10 phut");
        Check(!StrongBarAlert.IsFresh(close, close.AddDays(1), 1), "nen hom qua (nap lich su) -> khong bao");
        string k = StrongBarAlert.Key("/NQZ26:XCME", 1, close, 1);
        Check(k == "strong__NQZ26_XCME_M1_202611301435_B", "khoa theo ma + khung + gio + phia", k);
        Check(StrongBarAlert.Key("NQZ26", 5, close, -1).EndsWith("_M5_202611301435_S") && StrongBarAlert.TfText(60) == "H1" && StrongBarAlert.TfText(0) == "khac",
              "khoa M5 / sell, H1, khung khong theo thoi gian");
        string msg = StrongBarAlert.Message("NQZ26", 1, new DateTime(2026, 11, 30, 21, 35, 0), 1);
        Check(msg == "🟢 NQZ26 M1 · Nến mạnh thuận xu hướng TĂNG · nến 21:35 30/11", "noi dung tin buy: mot dong", msg);
        string msgS = StrongBarAlert.Message("NQZ26", 5, new DateTime(2026, 11, 30, 9, 5, 0), -1);
        Check(msgS == "🔴 NQZ26 M5 · Nến mạnh thuận xu hướng GIẢM · nến 09:05 30/11", "noi dung tin sell: mot dong", msgS);

        Console.WriteLine(_fail == 0 ? "[Strong] TAT CA PASS" : $"[Strong] {_fail} FAIL");
        return _fail;
    }
}
