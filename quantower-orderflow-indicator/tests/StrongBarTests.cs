// Test cho StrongBarAlert (StackedImbalance.cs): nến mạnh = stacked imbalance + chấm cùng phía, CẢ HAI ở râu dưới + 4/6 thân dưới (buy) / râu trên + 4/6 thân trên (sell)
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
    // vùng mặc định nằm trong vùng hợp lệ: buy 101–105 (điểm giữa 103 <= 108 của nến xanh 100→112), sell 107–111 (điểm giữa 109 >= 104 của nến đỏ 112→100)
    static List<(double, double, int)> Z(params int[] z) { var l = new List<(double, double, int)>(); foreach (int s in z) l.Add(s > 0 ? (101, 105, s) : (107, 111, s)); return l; }
    static List<(double, double, int)> ZP(params (double, double, int)[] z) => new List<(double, double, int)>(z);

    public static int Run()
    {
        // Nến xanh mở 100 đóng 112 (high 116, low 96): thân 12 chia 6 phần (2 giá/phần), bỏ 2 phần trên (108–112)
        // -> vùng hợp lệ buy = giá <= 108 (râu dưới + 4 phần dưới của thân).
        Console.WriteLine("[Strong-1] Nen manh tang: vung hop le <= mo + 4/6 than = 108");
        Check(Math.Abs(StrongBarAlert.Limit(100, 112) - 108) < 1e-9 && Math.Abs(StrongBarAlert.Limit(112, 100) - 104) < 1e-9, "mep: xanh 100->112 = 108, do 112->100 = 104");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), Z(1)) == 1, "cham buy o 4 phan duoi cua than + SI buy + delta duong -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((97, 1)), Z(1)) == 1, "cham buy o rau duoi -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((108, 1)), Z(1)) == 1, "cham buy dung mep 108 -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((110, 1)), Z(1)) == 0, "cham buy o 2 phan tren cua than -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((112, 1)), Z(1)) == 0, "cham buy dung gia dong -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((114, 1)), Z(1)) == 0, "cham buy o rau tren -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((114, 1), (103, 1)), Z(1)) == 1, "mot cham rau tren + mot cham than duoi -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, -1)), Z(1)) == 0, "chi co cham sell -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((101, 105, -1))) == 0, "chi co SI sell -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), Z()) == 0, "khong co SI -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots(), Z(1)) == 0, "khong co cham -> khong");
        Check(StrongBarAlert.Detect(100, 112, -5, Dots((105, 1)), Z(1)) == 0, "delta am -> khong");
        Check(StrongBarAlert.Detect(100, 112, 0, Dots((105, 1)), Z(1)) == 0, "delta 0 -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((101, 105, -1), (101, 105, 1))) == 1, "SI ca hai phia, co buy -> +1");

        // Nến đỏ mở 112 đóng 100: bỏ râu dưới + 2 phần dưới của thân (100–104) -> vùng hợp lệ sell = giá >= 104.
        Console.WriteLine("[Strong-2] Nen manh giam: vung hop le >= mo - 4/6 than = 104");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((107, -1)), Z(-1)) == -1, "cham sell o 4 phan tren cua than -> -1");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((115, -1)), Z(-1)) == -1, "cham sell o rau tren -> -1");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((104, -1)), Z(-1)) == -1, "cham sell dung mep 104 -> -1");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((102, -1)), Z(-1)) == 0, "cham sell o 2 phan duoi cua than -> khong");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((97, -1)), Z(-1)) == 0, "cham sell o rau duoi -> khong");
        Check(StrongBarAlert.Detect(112, 100, 30, Dots((107, -1)), Z(-1)) == 0, "delta duong -> khong");

        Console.WriteLine("[Strong-3] Nen khong cung mau");
        Check(StrongBarAlert.Detect(100, 100, 50, Dots((100, 1)), Z(1)) == 0, "doji (mo = dong) -> khong");
        Check(StrongBarAlert.Detect(112, 100, 50, Dots((105, 1)), Z(1)) == 0, "nen do nhung delta duong + buy -> khong");

        Console.WriteLine("[Strong-5] Vi tri vung stacked imbalance (diem giua vung so voi mep)");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((96, 99, 1))) == 1, "buy: SI o rau duoi -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((106, 110, 1))) == 1, "buy: SI diem giua 108 = mep -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((107, 111, 1))) == 0, "buy: SI diem giua 109 (2 phan tren) -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((113, 116, 1))) == 0, "buy: SI o rau tren -> khong");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((105, 1)), ZP((113, 116, 1), (96, 99, 1))) == 1, "buy: mot SI rau tren + mot SI rau duoi -> +1");
        Check(StrongBarAlert.Detect(100, 112, 50, Dots((97, 1)), ZP((103, 107, 1))) == 1, "buy: cham o rau duoi, SI o than (khong can cung cho) -> +1");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((107, -1)), ZP((113, 116, -1))) == -1, "sell: SI o rau tren -> -1");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((107, -1)), ZP((102, 106, -1))) == -1, "sell: SI diem giua 104 = mep -> -1");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((107, -1)), ZP((101, 105, -1))) == 0, "sell: SI diem giua 103 (2 phan duoi) -> khong");
        Check(StrongBarAlert.Detect(112, 100, -50, Dots((107, -1)), ZP((96, 99, -1))) == 0, "sell: SI o rau duoi -> khong");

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
