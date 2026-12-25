//+------------------------------------------------------------------+
//|  NqDipSwing.mq5 — swing Nasdaq-100 (USTEC) khung ngày, CHỈ BUY:   |
//|  mua khi giảm sâu; dưới SMA xu hướng thì khối lượng nhỏ hơn        |
//|  (nq-swing/SPEC.md mục 6–8)                                       |
//+------------------------------------------------------------------+
//  LUỒNG (mỗi ngày một lần, lúc 16:00 New York):
//    nến M30 của chart → nến ngày PHIÊN CHÍNH New York 09:30–16:00 → chỉ báo → đóng / buy / mua thêm / không làm gì
//
//  MUA THÊM (chỉ cách thoát A, chỉ tài khoản hedging): lệnh gốc đang lỗ ≥ InpAddOnAtr x ATR tính ở giá đóng → buy thêm
//  MỘT lần, thoát cùng lúc với lệnh gốc.
//
//  DƯỚI SMA XU HƯỚNG (1.20, chỉ cách thoát A): vẫn buy khi giảm sâu, nhưng lệnh gốc và lệnh mua thêm của nó chỉ dùng
//  InpBelowTrendSizePct % khối lượng thường. InpBelowTrend = false → chỉ buy trên SMA xu hướng như bản 1.10.
//
//  KHÔNG dùng nến D1 của sàn: nến đó cắt theo giờ máy chủ, khác định nghĩa đã kiểm định.
//  Khối giữa PURE-BEGIN và PURE-END là hàm thuần, trùng tên + thuật toán với ea_ref.py. Sửa một bên
//  thì phải sửa bên kia rồi chạy lại nq-swing/ea/tests.
//
//  AN TOÀN: InpEnableTrading = false (mặc định) → chỉ ghi log + CSV, không gửi bất kỳ lệnh nào. Khi đó EA giữ một
//  vị thế ẢO để log đọc được như sổ giao dịch giấy: SE MUA → (SE MUA THEM) → SE DONG kèm % lãi lỗ.
//+------------------------------------------------------------------+
#property copyright "footprint-tpo"
#property version   "1.20"
#property description "Buy USTEC khi giam sau (RSI2 / 3 ngay giam), duoi SMA200 thi mot nua khoi luong, mua them mot lan khi lo 1 ATR. Mac dinh chi ghi log."

#include <Trade\Trade.mqh>

enum ENUM_EXIT_MODE
  {
   EXIT_A = 0,   // A: thoat khi hoi (C > SMA thoat)
   EXIT_B = 1    // B: stop + dich theo ATR
  };

input group "=== CONG TAC CHINH ==="
input bool            InpEnableTrading       = false;     // BẬT vào lệnh thật (false = chỉ ghi log)
input long            InpMagic               = 20261225;  // Magic number
input ENUM_EXIT_MODE  InpExitMode            = EXIT_A;    // Cách thoát A / B

input group "=== TIN HIEU VAO ==="
input bool            InpUseIbs              = false;     // Bản rộng: thêm điều kiện IBS < 0.2
input double          InpRsiBuy              = 10.0;      // RSI(2) dưới ngưỡng này là giảm sâu
input int             InpDownDays            = 3;         // Số ngày giảm liên tiếp (0 = tắt)
input int             InpTrendSma            = 200;       // SMA lọc xu hướng (ngày)
input bool            InpBelowTrend          = true;      // Vào cả khi giá đóng DƯỚI SMA xu hướng (khối lượng giảm theo ô dưới)
input double          InpBelowTrendSizePct   = 50.0;      // Lệnh vào dưới SMA xu hướng: khối lượng = % của khối lượng thường
input int             InpAtrLen              = 14;        // Số ngày tính ATR
input bool            InpSkipUsHolidays      = true;      // Bỏ ngày lễ Mỹ (CFD vẫn có nến nhưng không có phiên chính)

input group "=== THOAT A ==="
input int             InpExitSma             = 5;         // Thoát khi C > SMA này
input double          InpProtectAtr          = 0.0;       // Stop bảo vệ = giá lệnh gốc − số này x ATR, chung cho cả lệnh mua thêm (0 = không stop)
input int             InpMaxHoldDaysA        = 20;        // Số ngày phiên chính giữ tối đa

input group "=== MUA THEM (chi che do thoat A) ==="
input double          InpAddOnAtr            = 1.0;       // Mua thêm khi giá đóng ≤ giá vào − số này x ATR lúc vào (0 = tắt)
input double          InpAddOnNotionalPct    = 50.0;      // Danh nghĩa lệnh mua thêm = % equity

input group "=== THOAT B ==="
input double          InpStopAtr             = 2.0;       // Stop = số này x ATR
input double          InpRR                  = 3.0;       // Đích = số này x khoảng cách stop
input int             InpMaxHoldDaysB        = 250;       // Số ngày phiên chính giữ tối đa

input group "=== KHOI LUONG ==="
input double          InpRiskPct             = 1.0;       // Cách thoát B: % equity rủi ro tới stop
input double          InpNotionalPct         = 50.0;      // Cách thoát A: danh nghĩa lệnh gốc = % equity (kể cả khi có stop bảo vệ)
input double          InpMaxLot              = 1.0;       // Trần lot của MỖI lệnh

input group "=== GIO / KHOP LENH ==="
input bool            InpServerUtcOffsetAuto = true;      // Tự đo độ lệch giờ máy chủ (khi chạy thật)
input int             InpServerUtcOffset     = 0;         // Độ lệch máy chủ so với UTC, giờ (Tester luôn dùng số này)
input double          InpMaxSpreadPoints     = 600;       // Spread tối đa, POINTS của MT5 (0 = bỏ qua)
input int             InpDeviationPts        = 500;       // Trượt giá cho phép (POINTS)

//==PURE-BEGIN==  (không gọi API giao dịch, không đọc biến toàn cục)
#define NA               (-1.0)
#define RTH_OPEN_MIN     570      // 09:30
#define RTH_CLOSE_MIN    960      // 16:00
#define MIN_BARS_PER_DAY 6
#define ACT_NONE         0
#define ACT_BUY          1
#define ACT_CLOSE        2
#define ACT_ADD          3

struct DayBar
  {
   int               day;         // số ngày kể từ 1970-01-01, theo lịch New York
   double            o;
   double            h;
   double            l;
   double            c;
   int               n;           // số nến M30 trong phiên
   int               lastMin;     // phút mở (New York) của nến M30 cuối
  };

struct RuleParams
  {
   double            rsiBuy;
   int               downDays;
   int               trendSma;
   int               exitSma;
   int               atrLen;
   bool              useIbs;
   double            ibsMax;
   int               exitMode;
   int               maxHoldA;
   int               maxHoldB;
   int               minDays;
   double            addOnAtr;    // mua thêm khi lỗ >= số này x ATR lúc vào; <= 0 là tắt
   bool              belowTrend;  // vào cả khi C <= SMA xu hướng (chỉ cách thoát A)
  };

struct Indic
  {
   double            smaTrend;
   double            smaExit;
   double            rsi2;
   double            atr;
   double            ibs;
   bool              down;
  };

int DaysFromCivil(const int y, const int m, const int d)
  {
   int yy  = (m <= 2) ? y - 1 : y;
   int era = yy/400;
   int yoe = yy - era*400;
   int mp  = (m > 2) ? m - 3 : m + 9;
   int doy = (153*mp + 2)/5 + d - 1;
   int doe = yoe*365 + yoe/4 - yoe/100 + doy;
   return(era*146097 + doe - 719468);
  }

void CivilFromDays(const int day, int &y, int &m, int &d)
  {
   int z   = day + 719468;
   int era = z/146097;
   int doe = z - era*146097;
   int yoe = (doe - doe/1460 + doe/36524 - doe/146096)/365;
   int doy = doe - (365*yoe + yoe/4 - yoe/100);
   int mp  = (5*doy + 2)/153;
   d = doy - (153*mp + 2)/5 + 1;
   m = (mp < 10) ? mp + 3 : mp - 9;
   y = yoe + era*400 + ((m <= 2) ? 1 : 0);
  }

// 0 = Chủ nhật ... 6 = thứ bảy
int DayOfWeek(const int day)
  {
   return((day + 4)%7);
  }

int NthWeekday(const int y, const int m, const int dow, const int n)
  {
   int first = DaysFromCivil(y, m, 1);
   return(first + (dow - DayOfWeek(first) + 7)%7 + 7*(n - 1));
  }

int EasterSunday(const int y)
  {
   int a = y%19;
   int b = y/100;
   int c = y%100;
   int d = b/4;
   int e = b%4;
   int f = (b + 8)/25;
   int g = (b - f + 1)/3;
   int h = (19*a + b - d - g + 15)%30;
   int i = c/4;
   int k = c%4;
   int l = (32 + 2*e + 2*i - h - k)%7;
   int m = (a + 11*h + 22*l)/451;
   int mon = (h + l - 7*m + 114)/31;
   int dd  = (h + l - 7*m + 114)%31 + 1;
   return(DaysFromCivil(y, mon, dd));
  }

// Ngày thường mà sàn chứng khoán Mỹ nghỉ cả ngày (không gồm nghỉ đột xuất như quốc tang)
bool IsUsHoliday(const int day)
  {
   int y = 0, m = 0, d = 0;
   CivilFromDays(day, y, m, d);
   int w = DayOfWeek(day);
   if(m == 1 && (d == 1 || (d == 2 && w == 1))) return(true);
   if(day == NthWeekday(y, 1, 1, 3) || day == NthWeekday(y, 2, 1, 3)) return(true);
   if(day == EasterSunday(y) - 2) return(true);
   if(m == 5 && w == 1 && d >= 25) return(true);
   if(y >= 2022 && m == 6 && (d == 19 || (d == 18 && w == 5) || (d == 20 && w == 1))) return(true);
   if(m == 7 && (d == 4 || (d == 3 && w == 5) || (d == 5 && w == 1))) return(true);
   if(day == NthWeekday(y, 9, 1, 1) || day == NthWeekday(y, 11, 4, 4)) return(true);
   if(m == 12 && (d == 25 || (d == 24 && w == 5) || (d == 26 && w == 1))) return(true);
   return(false);
  }

// Ngày đóng cửa sớm 13:00: 03/07, hôm sau lễ Tạ ơn, 24/12
bool IsUsEarlyClose(const int day)
  {
   int w = DayOfWeek(day);
   if(w == 0 || w == 6 || IsUsHoliday(day)) return(false);
   int y = 0, m = 0, d = 0;
   CivilFromDays(day, y, m, d);
   return((m == 7 && d == 3) || (m == 12 && d == 24) || day == NthWeekday(y, 11, 4, 4) + 1);
  }

// Giờ mùa hè Mỹ, xét theo UTC: 07:00 UTC CN thứ hai tháng 3 → 06:00 UTC CN đầu tiên tháng 11
bool IsUsDst(const long utc)
  {
   int y = 0, m = 0, d = 0;
   CivilFromDays((int)(utc/86400), y, m, d);
   long start = (long)NthWeekday(y, 3, 0, 2)*86400 + 7*3600;
   long end   = (long)NthWeekday(y, 11, 0, 1)*86400 + 6*3600;
   return(utc >= start && utc < end);
  }

long ServerToNewYork(const long serverTime, const int offsetSec)
  {
   long utc = serverTime - offsetSec;
   return(utc - (IsUsDst(utc) ? 4 : 5)*3600);
  }

int BuildSessionBars(const MqlRates &r[], const int offsetSec, const bool skipHolidays, DayBar &out[])
  {
   int k = 0;                                   // số nến ngày đang có
   int total = ArraySize(r);
   ArrayResize(out, total/MIN_BARS_PER_DAY + 2);
   for(int i = 0; i < total; i++)
     {
      long ny  = ServerToNewYork((long)r[i].time, offsetSec);
      int  day = (int)(ny/86400);
      int  mn  = (int)((ny%86400)/60);
      if(mn < RTH_OPEN_MIN || mn >= RTH_CLOSE_MIN) continue;
      int w = DayOfWeek(day);
      if(w == 0 || w == 6 || (skipHolidays && IsUsHoliday(day))) continue;
      if(k == 0 || out[k-1].day != day)
        {
         if(k > 0 && out[k-1].n < MIN_BARS_PER_DAY) k--;
         out[k].day = day;
         out[k].o = r[i].open;
         out[k].h = r[i].high;
         out[k].l = r[i].low;
         out[k].c = r[i].close;
         out[k].n = 1;
         out[k].lastMin = mn;
         k++;
        }
      else
        {
         out[k-1].h = MathMax(out[k-1].h, r[i].high);
         out[k-1].l = MathMin(out[k-1].l, r[i].low);
         out[k-1].c = r[i].close;
         out[k-1].n++;
         out[k-1].lastMin = mn;
        }
     }
   if(k > 0 && out[k-1].n < MIN_BARS_PER_DAY) k--;
   ArrayResize(out, k);
   return(k);
  }

// Bỏ nến của hôm nay khi phiên chính chưa đóng
void DropUnfinishedDay(DayBar &bars[], const long nyNow)
  {
   int n = ArraySize(bars);
   if(n > 0 && nyNow < (long)bars[n-1].day*86400 + RTH_CLOSE_MIN*60)
      ArrayResize(bars, n - 1);
  }

// Số ngày giao dịch bị thiếu giữa `lookback` nến ngày cuối
int CountMissingDays(const DayBar &bars[], const int lookback)
  {
   int miss = 0;
   int n = ArraySize(bars);
   for(int i = MathMax(1, n - lookback + 1); i < n; i++)
      for(int day = bars[i-1].day + 1; day < bars[i].day; day++)
        {
         int w = DayOfWeek(day);
         if(w != 0 && w != 6 && !IsUsHoliday(day)) miss++;
        }
   return(miss);
  }

double CalcSma(const DayBar &b[], const int i, const int n)
  {
   if(n <= 0 || i + 1 < n) return(NA);
   double s = 0.0;
   for(int k = i - n + 1; k <= i; k++) s += b[k].c;
   return(s/n);
  }

// RSI kiểu Wilder: EMA hệ số 1/n, khởi tạo bằng giá trị đầu
double CalcRsi(const DayBar &b[], const int i, const int n)
  {
   if(n <= 0 || i < 1) return(NA);
   double up = 0.0, dn = 0.0;
   for(int k = 1; k <= i; k++)
     {
      double d = b[k].c - b[k-1].c;
      double u = (d > 0.0) ? d : 0.0;
      double v = (d < 0.0) ? -d : 0.0;
      if(k == 1) { up = u; dn = v; }
      else       { up += (u - up)/n; dn += (v - dn)/n; }
     }
   if(dn <= 0.0) return((up > 0.0) ? 100.0 : 50.0);
   return(100.0 - 100.0/(1.0 + up/dn));
  }

double CalcAtr(const DayBar &b[], const int i, const int n)
  {
   if(n <= 0 || i < n) return(NA);
   double s = 0.0;
   for(int k = i - n + 1; k <= i; k++)
     {
      double pc = b[k-1].c;
      s += MathMax(b[k].h - b[k].l, MathMax(MathAbs(b[k].h - pc), MathAbs(b[k].l - pc)));
     }
   return(s/n);
  }

double CalcIbs(const DayBar &x)
  {
   return((x.h > x.l) ? (x.c - x.l)/(x.h - x.l) : NA);
  }

bool IsDownStreak(const DayBar &b[], const int i, const int n)
  {
   if(n <= 0 || i < n) return(false);
   for(int k = 0; k < n; k++)
      if(!(b[i-k].c < b[i-k-1].c)) return(false);
   return(true);
  }

void CalcIndicators(const DayBar &b[], const int i, const RuleParams &p, Indic &x)
  {
   x.smaTrend = CalcSma(b, i, p.trendSma);
   x.smaExit  = CalcSma(b, i, p.exitSma);
   x.rsi2     = CalcRsi(b, i, 2);
   x.atr      = CalcAtr(b, i, p.atrLen);
   x.ibs      = CalcIbs(b[i]);
   x.down     = IsDownStreak(b, i, p.downDays);
  }

bool IsDeepDip(const Indic &x, const RuleParams &p)
  {
   return((x.rsi2 >= 0.0 && x.rsi2 < p.rsiBuy) || x.down);
  }

// Có được vào khi C <= SMA xu hướng không. Cách thoát B chưa đo trường hợp đó nên luôn là không.
bool BelowTrendAllowed(const RuleParams &p)
  {
   return(p.belowTrend && p.exitMode == 0);
  }

// Vị trí nến của ngày `day`, -1 = không có
int FindDay(const DayBar &b[], const int day)
  {
   for(int k = ArraySize(b) - 1; k >= 0 && b[k].day >= day; k--)
      if(b[k].day == day) return(k);
   return(-1);
  }

// Nến idx đóng dưới (hoặc bằng) SMA xu hướng. Không có nến / chưa đủ dữ liệu: coi là "dưới" (khối lượng nhỏ = an toàn).
bool BelowTrendAt(const DayBar &b[], const int idx, const RuleParams &p)
  {
   if(idx < 0 || idx >= ArraySize(b)) return(true);
   double sma = CalcSma(b, idx, p.trendSma);
   return(sma < 0.0 || !(b[idx].c > sma));
  }

bool EntrySignal(const DayBar &b[], const int i, const Indic &x, const RuleParams &p)
  {
   if(i + 1 < p.minDays || x.smaTrend < 0.0 || x.atr <= 0.0) return(false);
   if(!(b[i].c > x.smaTrend) && !BelowTrendAllowed(p)) return(false);
   return(IsDeepDip(x, p) || (p.useIbs && x.ibs >= 0.0 && x.ibs < p.ibsMax));
  }

// Số nến ngày phiên chính sau ngày vào, tính tới nến i
int HeldDays(const DayBar &b[], const int i, const int entryDay)
  {
   int n = 0;
   for(int k = i; k >= 0 && b[k].day > entryDay; k--) n++;
   return(n);
  }

bool ExitSignal(const DayBar &b[], const int i, const Indic &x, const int entryDay, const RuleParams &p)
  {
   int held = HeldDays(b, i, entryDay);
   if(held < 1) return(false);
   if(p.exitMode == 1) return(held >= p.maxHoldB);
   return((x.smaExit > 0.0 && b[i].c > x.smaExit) || held >= p.maxHoldA);
  }

// Mua thêm: một ngày SAU ngày vào, giá đóng <= P0 − addOnAtr x ATR0, mỗi lệnh gốc một lần, chỉ cách thoát A.
// refPrice = P0 (giá đóng phiên chính ngày vào), refAtr = ATR0 (ATR của ngày đó).
bool AddOnSignal(const DayBar &b[], const int i, const int entryDay, const double refPrice, const double refAtr,
                 const bool added, const RuleParams &p)
  {
   if(p.exitMode != 0 || p.addOnAtr <= 0.0 || added || refPrice <= 0.0 || refAtr <= 0.0) return(false);
   if(HeldDays(b, i, entryDay) < 1) return(false);
   return(b[i].c <= refPrice - p.addOnAtr*refAtr);
  }

int Decide(const DayBar &b[], const int i, const Indic &x, const bool hasPos, const int entryDay, const double refPrice,
           const double refAtr, const bool added, const RuleParams &p)
  {
   if(!hasPos) return(EntrySignal(b, i, x, p) ? ACT_BUY : ACT_NONE);
   if(ExitSignal(b, i, x, entryDay, p)) return(ACT_CLOSE);      // thoát luôn được ưu tiên
   return(AddOnSignal(b, i, entryDay, refPrice, refAtr, added, p) ? ACT_ADD : ACT_NONE);
  }

// Sổ lệnh ảo: nến ngày này có chạm stop (1) / đích (2) không, 0 = không. Mức <= 0 là không đặt.
// XẤP XỈ theo nến ngày: chạm cả hai thì tính stop; giá mở đã vượt mức thì khớp ở giá mở.
int DayHit(const DayBar &x, const double stop, const double target, double &price)
  {
   price = 0.0;
   if(stop > 0.0 && x.l <= stop)     { price = MathMin(x.o, stop);   return(1); }
   if(target > 0.0 && x.h >= target) { price = MathMax(x.o, target); return(2); }
   return(0);
  }
//==PURE-END==

#define WINDOW_END_MIN   1015     // 16:55 New York: hết cửa sổ vào lệnh
#define LOG_FILE         "NqDipSwing_log.csv"
#define MAX_SEND_TRIES   10
#define STALE_QUOTE_SEC  300

// Lệnh đang giữ: vị thế thật (InpEnableTrading) hoặc vị thế ảo (chỉ ghi log)
struct Holding
  {
   bool              open;
   bool              added;       // đã mua thêm cho lệnh gốc này
   int               entryDay;    // ngày vào lệnh GỐC
   double            ref;         // P0
   double            atr;         // ATR0
   double            addPx;       // giá mua thêm (chỉ sổ ảo)
   ulong             base;        // ticket lệnh gốc, 0 = không còn
   ulong             add;         // ticket lệnh mua thêm
  };

CTrade     trade;
RuleParams g_p;
string     g_prefix    = "";       // tiền tố biến toàn cục của terminal
bool       g_first     = true;     // chưa in 10 nến ngày đầu tiên
bool       g_pending   = false;    // đang chờ thử lại (spread, chợ đóng...)
int        g_waitDay   = 0;
string     g_waitWhy   = "";
int        g_sendTries = 0;
bool       g_needFix   = false;    // cần tính lại stop / đích theo giá khớp thật
datetime   g_lastBuild = 0;
double     g_closedLot = 0.0;      // đã đóng được trong ngày đang đánh giá (đóng nhiều vị thế, có thể qua vài lần thử)
double     g_closedVal = 0.0;      // tổng giá x lot của phần đó
string     g_lastLog[4];              // dòng log gần nhất của từng loại (0 chung, 1 thiếu lịch sử, 2 thiếu ngày, 3 netting)
string     g_status    = "chua danh gia ngay nao";

//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpTrendSma < 2 || InpExitSma < 1 || InpAtrLen < 1 || InpDownDays < 0 || InpMaxHoldDaysA < 1 || InpMaxHoldDaysB < 1
      || InpProtectAtr < 0.0 || InpAddOnAtr < 0.0 || (InpAddOnAtr > 0.0 && InpAddOnNotionalPct <= 0.0) || InpBelowTrendSizePct <= 0.0 || InpBelowTrendSizePct > 100.0
      || InpRiskPct <= 0.0 || InpNotionalPct <= 0.0 || InpMaxLot <= 0.0
      || (InpExitMode == EXIT_B && (InpStopAtr <= 0.0 || InpRR <= 0.0)))
     {
      Print("NqDipSwing: LOI - input khong hop le");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_p.rsiBuy   = InpRsiBuy;
   g_p.downDays = InpDownDays;
   g_p.trendSma = InpTrendSma;
   g_p.exitSma  = InpExitSma;
   g_p.atrLen   = InpAtrLen;
   g_p.useIbs   = InpUseIbs;
   g_p.ibsMax   = 0.2;
   g_p.exitMode = (int)InpExitMode;
   g_p.maxHoldA = InpMaxHoldDaysA;
   g_p.maxHoldB = InpMaxHoldDaysB;
   g_p.minDays  = MathMax(215, InpTrendSma + 15);
   g_p.addOnAtr = InpAddOnAtr;
   g_p.belowTrend = InpBelowTrend;

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviationPts);
   trade.SetTypeFillingBySymbol(_Symbol);

   g_prefix = StringFormat("NDS_%I64d_%s_", InpMagic, _Symbol);
   if(MQLInfoInteger(MQL_TESTER)) GlobalVariablesDeleteAll(g_prefix);   // biến riêng của Tester, không phải của terminal
   if(InpEnableTrading && StateGet("v_entryDay") > 0.0)
     {
      Print("NqDipSwing: chuyen sang vao lenh that -> bo vi the ao dang giu do cua so lenh giay");
      VirtualClear();
     }

   PrintSpec();
   if(!EventSetTimer(15))
     {
      Print("NqDipSwing: LOI - khong dat duoc timer");
      return(INIT_FAILED);
     }
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   Comment("");
  }

void OnTimer()
  {
   EnsureStops();
   Process();
   ShowPanel();
  }

//+------------------------------------------------------------------+
//| Độ lệch giờ máy chủ so với UTC (giây)                             |
//+------------------------------------------------------------------+
bool ServerOffsetSec(int &off)
  {
   if(MQLInfoInteger(MQL_TESTER) || !InpServerUtcOffsetAuto)
     { off = InpServerUtcOffset*3600; return(true); }
   if(!TerminalInfoInteger(TERMINAL_CONNECTED)) return(false);
   long diff = (long)TimeTradeServer() - (long)TimeGMT();
   off = (int)MathRound(diff/1800.0)*1800;
   return(MathAbs(diff) <= 14*3600 && MathAbs(diff - off) <= 120);
  }

//+------------------------------------------------------------------+
//| Vòng chính: có ngày phiên chính nào vừa xong mà chưa đánh giá?    |
//+------------------------------------------------------------------+
void Process()
  {
   int off = 0;
   if(!ServerOffsetSec(off)) { LogOnce("chua ket noi hoac khong do duoc do lech gio may chu -> cho"); return; }

   datetime now   = TimeTradeServer();
   long     ny    = ServerToNewYork((long)now, off);
   int      today = (int)(ny/86400);
   int      mn    = (int)((ny%86400)/60);
   int      wd    = DayOfWeek(today);
   int      last  = (int)StateGet(EvalKey());
   if(last >= today && !g_first) return;

   bool inWin = (wd != 0 && wd != 6 && mn >= RTH_CLOSE_MIN && mn < WINDOW_END_MIN);
   // Đợi nến 16:00 mở ra để chắc nến 15:30 đã đóng; ngày đóng cửa sớm không có nến đó nên chỉ đợi tới 16:02.
   if(inWin && mn < RTH_CLOSE_MIN + 2)
     {
      long bar0 = ServerToNewYork((long)iTime(_Symbol, PERIOD_M30, 0), off);
      if(bar0 < (long)today*86400 + RTH_CLOSE_MIN*60) return;
     }
   if(!inWin && !g_first && !g_pending && now - g_lastBuild < 600) return;
   g_lastBuild = now;

   DayBar bars[];
   if(!LoadBars(off, ny, bars)) return;
   int n = ArraySize(bars);
   if(g_first) { PrintLastBars(bars); g_first = false; }

   int D = bars[n-1].day;
   if(D <= last)
     {
      if(inWin)
         LogOnce(DayStr(today) + ": chua co nen phien chinh cua hom nay (nghi le hoac thieu du lieu)");
      return;
     }
   Evaluate(bars, D == today && inWin, off);
  }

//+------------------------------------------------------------------+
//| Nạp M30 và dựng nến ngày phiên chính đã xong                      |
//+------------------------------------------------------------------+
bool LoadBars(const int off, const long nyNow, DayBar &bars[])
  {
   int days = MathMax(g_p.minDays + 100, ((InpExitMode == EXIT_B) ? InpMaxHoldDaysB : InpMaxHoldDaysA) + 50);
   MqlRates r[];
   ArraySetAsSeries(r, false);
   ResetLastError();
   int got = CopyRates(_Symbol, PERIOD_M30, 0, days*48, r);
   if(got <= 0)
     { LogOnce(StringFormat("chua du lich su: CopyRates M30 loi %d -> thu lai", GetLastError())); return(false); }
   BuildSessionBars(r, off, InpSkipUsHolidays, bars);
   DropUnfinishedDay(bars, nyNow);
   int n = ArraySize(bars);
   if(n < g_p.minDays)
      LogOnce(StringFormat("chua du lich su: co %d/%d ngay phien chinh (%d nen M30) -> KHONG vao lenh", n, g_p.minDays, got), 1);
   int miss = CountMissingDays(bars, 15);
   if(miss > 0)
      LogOnce(StringFormat("CANH BAO: thieu %d ngay giao dich trong 15 nen ngay gan nhat -> chi bao co the sai", miss), 2);
   return(n > 0);
  }

//+------------------------------------------------------------------+
//| Đánh giá nến ngày cuối. inWindow = đang trong 16:00–16:55 của     |
//| chính ngày đó. Ngoài cửa sổ: vẫn đóng lệnh nếu cần, KHÔNG vào mới.|
//+------------------------------------------------------------------+
void Evaluate(const DayBar &bars[], const bool inWindow, const int off)
  {
   int i = ArraySize(bars) - 1;
   DayBar b = bars[i];
   if(g_waitDay != b.day) { g_waitDay = b.day; g_waitWhy = ""; g_sendTries = 0; g_closedLot = 0.0; g_closedVal = 0.0; }

   if(inWindow && b.lastMin != RTH_CLOSE_MIN - 30 && !IsUsEarlyClose(b.day))
     { Wait(StringFormat("nen 15:30 chua co (moi co %d nen M30)", b.n)); return; }

   Indic x;
   CalcIndicators(bars, i, g_p, x);
   bool    sig = EntrySignal(bars, i, x, g_p);
   Holding h;
   ReadHolding(off, h);
   // Lệnh gốc (đang giữ, hoặc sắp vào hôm nay) vào dưới SMA xu hướng? Tính lại từ nến ngày vào, không cần nhớ thêm trạng thái.
   bool below = (g_p.exitMode == 0 && BelowTrendAt(bars, FindDay(bars, h.open ? h.entryDay : b.day), g_p));
   // Vừa gắn EA ngay trong cửa sổ mà lịch sử M30 chưa tải xong: chờ tải tiếp, đừng chốt ngày là "KHONG".
   // Đang giữ lệnh thì không chờ (việc đóng lệnh không được trễ). Tester không tải thêm được lịch sử nên cũng không chờ.
   if(inWindow && !h.open && i + 1 < g_p.minDays && !MQLInfoInteger(MQL_TESTER))
     { Wait(StringFormat("chua du lich su %d/%d ngay phien chinh", i + 1, g_p.minDays)); return; }

   if(InpEnableTrading)
     {
      if(!h.open && (int)StateGet("exitDay") == b.day)          // đang đóng dở thì vị thế biến mất: không vào lại trong ngày
        {
         Finish(b, x, sig, "DONG", "khong con vi the nao (da dong o lan thu truoc)", ClosedPrice(), g_closedLot, 0.0, 0.0);
         return;
        }
      // lệnh đã khớp ở lần thử trước mà chưa kịp ghi nhận
      if(h.open && h.entryDay >= b.day && SelectTicket((h.base > 0) ? h.base : h.add))
        {
         g_needFix = true;
         Finish(b, x, sig, "MUA", "lenh cua ngay nay da co san" + BelowNote(below), PositionGetDouble(POSITION_PRICE_OPEN),
                PositionGetDouble(POSITION_VOLUME), PositionGetDouble(POSITION_SL), PositionGetDouble(POSITION_TP));
         return;
        }
      if(h.add > 0 && SelectTicket(h.add) && OpenDay(off) >= b.day)
        {
         g_needFix = true;
         Finish(b, x, sig, "MUA THEM", "lenh mua them cua ngay nay da co san" + BelowNote(below), PositionGetDouble(POSITION_PRICE_OPEN),
                PositionGetDouble(POSITION_VOLUME), PositionGetDouble(POSITION_SL), PositionGetDouble(POSITION_TP));
         return;
        }
     }
   bool stopped = (!InpEnableTrading && h.open && VirtualStop(bars, i, x, sig, h));   // chạm stop / đích ảo: đã ghi SE DONG
   if(stopped)
     {
      ReadHolding(off, h);
      below = (g_p.exitMode == 0 && BelowTrendAt(bars, i, g_p));      // lệnh cũ đã đóng: từ đây xét lệnh có thể vào hôm nay
     }

   RuleParams p = g_p;
   if(p.exitMode == 0 && p.addOnAtr > 0.0 && !IsHedging())
     {
      p.addOnAtr = 0.0;
      LogOnce("tai khoan netting (moi ma chi mot vi the) -> KHONG mua them", 3);
     }
   int act = Decide(bars, i, x, h.open, h.entryDay, h.ref, h.atr, h.added, p);
   bool orphan = (InpEnableTrading && h.open && h.base == 0);    // lệnh gốc đã bị đóng: lệnh mua thêm đóng theo
   if(orphan) act = ACT_CLOSE;

   if(act == ACT_CLOSE)      DoClose(bars, i, x, sig, h, orphan);
   else if(act == ACT_BUY)   DoBuy(b, x, sig, inWindow, h, false, below);
   else if(act == ACT_ADD)   DoBuy(b, x, sig, inWindow, h, true, below);
   else if(!stopped)
     {
      string why;
      if(h.open)                                why = StringFormat("dang giu lenh%s %d ngay%s; chua toi dieu kien thoat", InpEnableTrading ? "" : " ao",
                                                                   HeldDays(bars, i, h.entryDay), h.added ? " (da mua them)" : "");
      else if(i + 1 < g_p.minDays)              why = StringFormat("chua du lich su %d/%d ngay", i + 1, g_p.minDays);
      else if(!(b.c > x.smaTrend) && !BelowTrendAllowed(g_p)) why = "duoi SMA xu huong";
      else                                      why = "khong giam sau";
      Finish(b, x, sig, h.open ? "GIU" : "KHONG", why, 0.0, 0.0, 0.0, 0.0);
     }
  }

// Đóng TẤT CẢ vị thế của EA (lệnh gốc + lệnh mua thêm), hoặc đóng vị thế ảo
void DoClose(const DayBar &bars[], const int i, const Indic &x, const bool sig, const Holding &h, const bool orphan)
  {
   DayBar b = bars[i];
   int    held = HeldDays(bars, i, h.entryDay);
   bool   rebound = (InpExitMode == EXIT_A && x.smaExit > 0.0 && b.c > x.smaExit);
   string why  = (orphan ? "lenh goc khong con -> dong lenh mua them" : rebound ? "C > SMA thoat" : "qua so ngay giu")
                 + StringFormat("; giu %d ngay", held);
   if(!InpEnableTrading) { VirtualClose(b, x, sig, h, b.c, why); return; }

   string blk = MarketBlock();
   if(blk != "") { Wait("cho dong lenh: " + blk); return; }
   StateSet("exitDay", b.day);
   string err = CloseAll();
   if(err != "") { Wait("dong lenh loi " + err); return; }
   Finish(b, x, sig, "DONG", why + (h.added ? "; gom ca lenh mua them" : ""), ClosedPrice(), g_closedLot, 0.0, 0.0);
  }

// Đóng mọi vị thế của EA. "" = không còn vị thế nào; ngược lại là lỗi, gọi lại lần sau sẽ đóng nốt phần còn.
string CloseAll()
  {
   string err = "";
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!IsMine(t)) continue;
      double lot = PositionGetDouble(POSITION_VOLUME);
      if(!trade.PositionClose(t) || trade.ResultRetcode() != TRADE_RETCODE_DONE)
        { err = StringFormat("%u: %s", trade.ResultRetcode(), trade.ResultRetcodeDescription()); continue; }
      g_closedLot += lot;
      g_closedVal += lot*trade.ResultPrice();
     }
   if(err != "") return(err);
   for(int k = 0; k < 20 && MyPosition() > 0; k++) Sleep(100);   // danh sách vị thế của terminal có thể cập nhật trễ
   return((MyPosition() > 0) ? "0: van con vi the sau khi dong" : "");
  }

double ClosedPrice()
  {
   return((g_closedLot > 0.0) ? g_closedVal/g_closedLot : 0.0);
  }

// Phần lý do ghi thêm cho lệnh vào dưới SMA xu hướng
string BelowNote(const bool below)
  {
   return(below ? StringFormat("; duoi SMA xu huong, khoi luong %g %%", InpBelowTrendSizePct) : "");
  }

// Buy lệnh gốc (isAdd = false) hoặc lệnh mua thêm (isAdd = true). below = lệnh GỐC vào dưới SMA xu hướng: giảm khối lượng.
void DoBuy(const DayBar &b, const Indic &x, const bool sig, const bool inWindow, const Holding &h, const bool isAdd, const bool below)
  {
   string tag = isAdd ? "mua them: " : "";
   if(!inWindow)
     {
      Finish(b, x, sig, "BO LO", tag + ((g_waitWhy == "") ? "ngoai cua so 16:00-16:55 New York" : "het cua so: " + g_waitWhy) + BelowNote(below), 0.0, 0.0, 0.0, 0.0);
      return;
     }
   if(InpEnableTrading)
     {
      string blk = MarketBlock();
      if(blk == "" && InpMaxSpreadPoints > 0.0 && SpreadPoints() > InpMaxSpreadPoints)
         blk = StringFormat("spread vuot tran %.0f points", InpMaxSpreadPoints);
      if(blk == "" && SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE) != SYMBOL_TRADE_MODE_FULL
         && SymbolInfoInteger(_Symbol, SYMBOL_TRADE_MODE) != SYMBOL_TRADE_MODE_LONGONLY)
         blk = "san khong cho mo buy luc nay";
      if(blk == "" && !IsHedging() && PositionSelect(_Symbol))
         blk = "tai khoan netting dang co vi the khac cung ma";
      if(blk != "") { Wait(tag + blk); return; }
     }

   // Lệnh mua thêm dùng chung mức stop với lệnh gốc: tính từ giá lệnh GỐC và ATR0. Sổ ảo tính theo giá đóng phiên chính.
   double ask  = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double atr0 = isAdd ? h.atr : x.atr;
   double dist = StopAtr()*atr0;                 // 0 = không stop
   double from = InpEnableTrading ? ask : b.c;
   if(isAdd) from = (InpEnableTrading && SelectTicket(h.base)) ? PositionGetDouble(POSITION_PRICE_OPEN) : h.ref;
   double sl   = (dist > 0.0) ? RoundTick(from - dist) : 0.0;
   double tp   = (InpExitMode == EXIT_B) ? RoundTick(from + InpRR*dist) : 0.0;
   double room = InpEnableTrading ? SymbolInfoDouble(_Symbol, SYMBOL_BID) - sl : b.c - sl;
   double minGap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL)*_Point;

   double lot = 0.0;
   string err = "";
   if(dist > 0.0 && dist < minGap)                       err = "stop gan hon muc toi thieu cua san";
   if(isAdd && dist > 0.0 && (room <= 0.0 || room < minGap)) err = "gia da sat hoac duoi stop chung";
   string lotNote = "";
   double notional = (isAdd ? InpAddOnNotionalPct : InpNotionalPct)*(below ? InpBelowTrendSizePct/100.0 : 1.0);
   if(err == "" && !((InpExitMode == EXIT_B) ? CalcLot(dist, InpRiskPct, lot, err)
                                             : CalcLot(0.0, notional, lot, err)))
     {
      // Sổ ảo vẫn ghi lệnh giấy khi tài khoản quá nhỏ / thiếu ký quỹ; chỉ báo rằng chạy thật thì lệnh này bị bỏ.
      if(!InpEnableTrading) { lotNote = "; chay that se BO vi " + err; err = ""; lot = 0.0; }
     }
   if(err != "")
     { Finish(b, x, sig, "BO", tag + err + BelowNote(below), 0.0, lot, 0.0, 0.0); return; }

   if(!InpEnableTrading)
     {
      if(isAdd) StateSet("v_addPx", b.c);
      else
        {
         StateSet("v_entryRef", b.c);
         StateSet("v_entryAtr", x.atr);
         StateSet("v_addPx", 0.0);
         StateSet("v_entryDay", b.day);
        }
      Finish(b, x, sig, isAdd ? "SE MUA THEM" : "SE MUA",
             (isAdd ? StringFormat("chi ghi log; lo %.2f ATR so voi gia vao %.2f ngay %s", (h.ref - b.c)/h.atr, h.ref, DayStr(h.entryDay)) : "chi ghi log")
             + BelowNote(below) + lotNote, b.c, lot, sl, tp);
      return;
     }

   if(g_sendTries >= MAX_SEND_TRIES)
     { Finish(b, x, sig, "BO", tag + "gui lenh loi qua nhieu lan: " + g_waitWhy + BelowNote(below), 0.0, lot, 0.0, 0.0); return; }
   ulong base = 0, add = 0;
   int   have = FindMine(base, add);
   if(have != (isAdd ? 1 : 0)) return;           // chốt cuối: một lệnh gốc, thêm tối đa một lệnh mua thêm
   g_sendTries++;

   int day0 = isAdd ? h.entryDay : b.day;
   if(!isAdd)
     {
      // Ghi trạng thái TRƯỚC khi gửi: terminal tắt ngay sau khi khớp vẫn biết ngày vào, giá tham chiếu và ATR.
      StateSet("entryDay", b.day);
      StateSet("entryAtr", x.atr);
      StateSet("entryRef", b.c);
     }
   string day = DayStr(day0);
   StringReplace(day, "-", "");
   string cmt = StringFormat("NDS %s %s ATR%.2f", (InpExitMode == EXIT_B) ? "B" : isAdd ? "A+" : "A", day, atr0);   // <= 31 ký tự
   bool ok = trade.Buy(lot, _Symbol, 0.0, sl, tp, cmt);
   uint rc = trade.ResultRetcode();
   if(!ok || (rc != TRADE_RETCODE_DONE && rc != TRADE_RETCODE_DONE_PARTIAL))
     { Wait(tag + StringFormat("gui lenh loi %u: %s", rc, trade.ResultRetcodeDescription())); return; }

   double fill = trade.ResultPrice();
   double vol  = trade.ResultVolume();
   if(isAdd) StateSet("addFor", day0);           // nhớ cả khi lệnh mua thêm bị đóng tay
   g_needFix = true;
   EnsureStops();                                // tính lại stop / đích theo giá khớp thật
   FindMine(base, add);
   if(SelectTicket(isAdd ? add : base))
     {
      fill = PositionGetDouble(POSITION_PRICE_OPEN);
      sl   = PositionGetDouble(POSITION_SL);
      tp   = PositionGetDouble(POSITION_TP);
     }
   Finish(b, x, sig, isAdd ? "MUA THEM" : "MUA", "ok" + BelowNote(below), fill, vol, sl, tp);
  }

//+------------------------------------------------------------------+
//| Sổ lệnh ảo (InpEnableTrading = false): biến toàn cục khoá "v_"    |
//+------------------------------------------------------------------+
void VirtualClear()
  {
   GlobalVariablesDeleteAll(g_prefix + "v_");
   GlobalVariablesFlush();
  }

// Ghi SE DONG kèm % lãi lỗ tính từ giá đóng phiên chính lúc vào tới px (chưa trừ spread, phí qua đêm)
void VirtualClose(const DayBar &b, const Indic &x, const bool sig, const Holding &h, const double px, const string why)
  {
   string pl = (h.ref > 0.0) ? StringFormat("; lenh goc %+.2f%%", 100.0*(px/h.ref - 1.0)) : "";
   if(h.addPx > 0.0) pl += StringFormat("; mua them %+.2f%%", 100.0*(px/h.addPx - 1.0));
   VirtualClear();
   Finish(b, x, sig, "SE DONG", why + pl + "; chi ghi log", px, 0.0, 0.0, 0.0);
  }

// Stop / đích ảo. CHỈ LÀ XẤP XỈ theo nến ngày phiên chính: không thấy giá ngoài phiên, không biết trong ngày chạm
// mức nào trước (tính stop trước). Soi mọi nến kể từ lần đánh giá trước, vì lệnh thật có stop nằm sẵn ở máy chủ.
bool VirtualStop(const DayBar &bars[], const int i, const Indic &x, const bool sig, const Holding &h)
  {
   double dist = StopAtr()*h.atr;
   if(dist <= 0.0 || h.ref <= 0.0) return(false);
   double stop   = h.ref - dist;
   double target = (InpExitMode == EXIT_B) ? h.ref + InpRR*dist : 0.0;
   int    from   = MathMax(h.entryDay, (int)StateGet(EvalKey()));
   for(int k = 0; k <= i; k++)
     {
      if(bars[k].day <= from) continue;
      double px  = 0.0;
      int    hit = DayHit(bars[k], stop, target, px);
      if(hit == 0) continue;
      VirtualClose(bars[i], x, sig, h, px, StringFormat("cham %s ngay %s (xap xi theo nen ngay); giu %d ngay", (hit == 1) ? "stop" : "dich",
                                                        DayStr(bars[k].day), HeldDays(bars, k, h.entryDay)));
      return(true);
     }
   return(false);
  }

//+------------------------------------------------------------------+
//| Đặt / sửa stop và đích theo giá khớp thật. Chạy mỗi nhịp timer:    |
//| lệnh thiếu stop (sửa lỗi lần trước, khởi động lại) sẽ được đặt bù.|
//+------------------------------------------------------------------+
void EnsureStops()
  {
   if(!InpEnableTrading || StopAtr() <= 0.0) return;
   ulong tk[2];
   FindMine(tk[0], tk[1]);
   if(tk[0] == 0) return;                       // sàn có thể báo vị thế trễ: giữ g_needFix cho nhịp sau
   bool missing = false;
   for(int k = 0; k < 2; k++)
      if(SelectTicket(tk[k]) && PositionGetDouble(POSITION_SL) <= 0.0) missing = true;
   if(!g_needFix && !missing) return;
   if(MarketBlock() != "") return;

   double atr = EntryAtrOf(tk[0]);
   if(atr <= 0.0) { LogOnce("CANH BAO: khong doc lai duoc ATR luc vao -> khong dat duoc stop, hay dat tay"); return; }
   if(!SelectTicket(tk[0])) return;
   double open = PositionGetDouble(POSITION_PRICE_OPEN);     // giá khớp lệnh GỐC: một mức stop chung cho cả hai vị thế
   double dist = StopAtr()*atr;
   double sl   = RoundTick(open - dist);
   double tp   = (InpExitMode == EXIT_B) ? RoundTick(open + InpRR*dist) : 0.0;
   double bid  = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   bool   done = true;
   for(int k = 0; k < 2; k++)
     {
      if(!SelectTicket(tk[k])) continue;
      double curSl = PositionGetDouble(POSITION_SL);
      double curTp = PositionGetDouble(POSITION_TP);
      if(!g_needFix && curSl > 0.0) continue;
      if(MathAbs(sl - curSl) < _Point/2.0 && MathAbs(tp - curTp) < _Point/2.0) continue;
      if(bid <= sl || (tp > 0.0 && bid >= tp))
        {
         string err = CloseAll();
         if(err == "") Print("NqDipSwing: gia da vuot stop / dich truoc khi dat duoc -> dong lenh ngay");
         else LogOnce("gia da vuot stop / dich nhung dong lenh loi " + err);
         return;
        }
      if(!trade.PositionModify(tk[k], sl, tp) || trade.ResultRetcode() != TRADE_RETCODE_DONE)
        {
         done = false;
         LogOnce(StringFormat("dat stop / dich loi %u: %s -> thu lai", trade.ResultRetcode(), trade.ResultRetcodeDescription()));
        }
     }
   if(done) g_needFix = false;
  }

double StopAtr()
  {
   return((InpExitMode == EXIT_B) ? InpStopAtr : InpProtectAtr);
  }

//+------------------------------------------------------------------+
//| Khối lượng                                                        |
//+------------------------------------------------------------------+
double RiskPerLot(const double dist)
  {
   double px = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double prof = 0.0;
   if(px > dist && OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, px, px - dist, prof) && prof < 0.0)
      return(-prof);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickVal  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(tickSize > 0.0 && tickVal > 0.0) return((dist/tickSize)*tickVal);
   return(0.0);
  }

// riskDist > 0 (cách thoát B): pct = % equity rủi ro tới stop. riskDist = 0 (cách thoát A): pct = % equity danh nghĩa
// (danh nghĩa 1 lot = tiền mất khi giá giảm 1 % × 100, nên tự đúng với mọi loại tiền tài khoản).
// Làm tròn XUỐNG; dưới lot tối thiểu thì không vào.
bool CalcLot(const double riskDist, const double pct, double &lot, string &err)
  {
   lot = 0.0;
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double ask    = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(minLot <= 0.0 || step <= 0.0 || ask <= 0.0) { err = "khong doc duoc dac ta ma"; return(false); }

   double perLot = (riskDist > 0.0) ? RiskPerLot(riskDist) : RiskPerLot(ask*0.01)*100.0;
   if(perLot <= 0.0) { err = "khong tinh duoc gia tri 1 lot"; return(false); }
   double want = equity*pct/100.0/perLot;
   want = MathMin(want, MathMin(InpMaxLot, maxLot));

   int vd = 0;
   while(vd < 8 && MathAbs(NormalizeDouble(step, vd) - step) > 1e-9) vd++;
   lot = NormalizeDouble(MathFloor(want/step + 1e-8)*step, vd);
   if(lot < minLot)
     { err = StringFormat("lot tinh ra %.4f < lot toi thieu %.4f", want, minLot); return(false); }

   double margin = 0.0;
   if(!OrderCalcMargin(ORDER_TYPE_BUY, _Symbol, lot, ask, margin)) { err = "khong tinh duoc ky quy"; return(false); }
   if(margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     { err = StringFormat("khong du ky quy (can %.2f; con %.2f)", margin, AccountInfoDouble(ACCOUNT_MARGIN_FREE)); return(false); }
   return(true);
  }

double RoundTick(const double price)
  {
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick <= 0.0) return(NormalizeDouble(price, _Digits));
   return(NormalizeDouble(MathRound(price/tick)*tick, _Digits));
  }

double SpreadPoints()
  {
   return((SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID))/_Point);
  }

// "" = gửi lệnh được. Ngược lại trả về đúng cái đang chặn.
string MarketBlock()
  {
   if(TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) == 0) return("nut 'Algo Trading' tren toolbar MT5 dang TAT");
   if(MQLInfoInteger(MQL_TRADE_ALLOWED) == 0)           return("o 'Allow Algo Trading' cua EA chua tick");
   if(AccountInfoInteger(ACCOUNT_TRADE_EXPERT) == 0)    return("san khong cho EA giao dich tren tai khoan nay");
   if(AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) == 0)   return("tai khoan khong duoc phep giao dich");
   if((long)TimeTradeServer() - SymbolInfoInteger(_Symbol, SYMBOL_TIME) > STALE_QUOTE_SEC)
      return("khong co gia moi (cho dang dong)");
   return("");
  }

//+------------------------------------------------------------------+
//| Vị thế của EA (cùng magic + mã): tối đa hai — lệnh gốc và lệnh mua |
//| thêm (nhận ra bằng comment "NDS A+ ...").                         |
//+------------------------------------------------------------------+
bool IsHedging()
  {
   return(AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
  }

bool SelectTicket(const ulong tk)
  {
   return(tk > 0 && PositionSelectByTicket(tk));
  }

// Vị thế t có phải của EA không; đúng thì vị thế đó đang ở trạng thái "đã chọn" cho PositionGet*
bool IsMine(const ulong t)
  {
   return(SelectTicket(t) && PositionGetInteger(POSITION_MAGIC) == InpMagic && PositionGetString(POSITION_SYMBOL) == _Symbol);
  }

// Một vị thế bất kỳ của EA, 0 = không có
ulong MyPosition()
  {
   ulong base = 0, add = 0;
   FindMine(base, add);
   return((base > 0) ? base : add);
  }

// Đếm vị thế và tách lệnh gốc / lệnh mua thêm. Sàn làm mất comment thì vị thế mở sớm nhất là lệnh gốc.
int FindMine(ulong &base, ulong &add)
  {
   base = 0;
   add  = 0;
   int  n = 0;
   long tBase = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(!IsMine(t)) continue;
      n++;
      long tm = PositionGetInteger(POSITION_TIME_MSC);
      if(StringFind(PositionGetString(POSITION_COMMENT), "NDS A+ ") == 0) add = t;
      else if(base == 0 || tm < tBase)
        {
         if(base > 0) add = base;
         base  = t;
         tBase = tm;
        }
      else add = t;
     }
   return(n);
  }

// Đọc lệnh đang giữ: vị thế thật + biến toàn cục, hoặc vị thế ảo khi chỉ ghi log
void ReadHolding(const int off, Holding &h)
  {
   ZeroMemory(h);
   if(!InpEnableTrading)
     {
      h.entryDay = (int)StateGet("v_entryDay");
      h.ref      = StateGet("v_entryRef");
      h.atr      = StateGet("v_entryAtr");
      h.addPx    = StateGet("v_addPx");
      h.open     = (h.entryDay > 0);
      h.added    = (h.addPx > 0.0);
      return;
     }
   if(FindMine(h.base, h.add) == 0) return;
   ulong tk   = (h.base > 0) ? h.base : h.add;
   h.open     = true;
   h.entryDay = EntryDayOf(tk, off);
   h.atr      = EntryAtrOf(tk);
   h.ref      = StateGet("entryRef");
   if(h.ref <= 0.0 && SelectTicket(h.base)) h.ref = PositionGetDouble(POSITION_PRICE_OPEN);   // mất biến: lùi về giá khớp
   h.added    = ((int)StateGet("addFor") == h.entryDay);
   if(h.add > 0 && !h.added) { h.added = true; StateSet("addFor", h.entryDay); }
  }

// Ngày New York lúc mở của vị thế đang được chọn
int OpenDay(const int off)
  {
   return((int)(ServerToNewYork(PositionGetInteger(POSITION_TIME), off)/86400));
  }

// Ngày vào lệnh GỐC: biến toàn cục → comment lệnh ("NDS A yyyymmdd", "NDS A+ yyyymmdd") → giờ mở vị thế
int EntryDayOf(const ulong tk, const int off)
  {
   int d = (int)StateGet("entryDay");
   if(d > 0) return(d);
   if(!PositionSelectByTicket(tk)) return(0);
   string s = PositionGetString(POSITION_COMMENT);
   if(StringFind(s, "NDS ") == 0 && StringLen(s) >= 14)
     {
      int at = (StringFind(s, "NDS A+ ") == 0) ? 7 : 6;
      int y = (int)StringToInteger(StringSubstr(s, at, 4));
      int m = (int)StringToInteger(StringSubstr(s, at + 4, 2));
      int dd = (int)StringToInteger(StringSubstr(s, at + 6, 2));
      if(y > 2000 && m >= 1 && m <= 12 && dd >= 1 && dd <= 31) return(DaysFromCivil(y, m, dd));
     }
   return(OpenDay(off));
  }

double EntryAtrOf(const ulong tk)
  {
   double a = StateGet("entryAtr");
   if(a > 0.0) return(a);
   if(!PositionSelectByTicket(tk)) return(0.0);
   string s = PositionGetString(POSITION_COMMENT);
   int p = StringFind(s, "ATR");
   return((p < 0) ? 0.0 : StringToDouble(StringSubstr(s, p + 3)));
  }

//+------------------------------------------------------------------+
//| Trạng thái bền qua khởi động lại                                  |
//+------------------------------------------------------------------+
double StateGet(const string key)
  {
   double v = 0.0;
   return(GlobalVariableGet(g_prefix + key, v) ? v : 0.0);
  }

void StateSet(const string key, const double v)
  {
   if(GlobalVariableSet(g_prefix + key, v) == 0)
      Print("NqDipSwing: LOI ghi bien toan cuc ", key, " loi ", GetLastError());
   GlobalVariablesFlush();
  }

// Chế độ log và chế độ thật nhớ ngày riêng: bật giao dịch giữa cửa sổ thì vẫn được đánh giá lại.
string EvalKey()
  {
   return(InpEnableTrading ? "evalLive" : "evalLog");
  }

//+------------------------------------------------------------------+
//| Ghi nhận                                                          |
//+------------------------------------------------------------------+
void Wait(const string why)
  {
   g_pending = true;
   g_waitWhy = why;
   LogOnce(DayStr(g_waitDay) + ": cho thu lai - " + why);
  }

// Chốt ngày: nhớ đã đánh giá, ghi CSV, in log
void Finish(const DayBar &b, const Indic &x, const bool sig, const string action, const string reason,
            const double price, const double lot, const double sl, const double tp)
  {
   g_pending = false;
   StateSet(EvalKey(), b.day);
   g_status = StringFormat("%s C %.2f RSI2 %.1f SMA%d %.2f SMA%d %.2f ATR %.2f | tin hieu %s -> %s (%s)", DayStr(b.day), b.c, x.rsi2,
                           InpExitSma, x.smaExit, InpTrendSma, x.smaTrend, x.atr, sig ? "CO" : "khong", action, reason);
   if(price > 0.0) g_status += StringFormat(" gia %.2f lot %.2f SL %.2f TP %.2f", price, lot, sl, tp);
   Print("NqDipSwing: ", g_status);

   int h = FileOpen(LOG_FILE, FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ|FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE) { Print("NqDipSwing: khong ghi duoc ", LOG_FILE, " loi ", GetLastError()); return; }
   bool isNew = (FileSize(h) == 0);
   FileSeek(h, 0, SEEK_END);
   if(isNew)
      FileWriteString(h, "ngay,O,H,L,C,RSI2,SMA_thoat,SMA_xu_huong,ATR,tin_hieu,hanh_dong,ly_do,IBS,che_do,gia,lot,SL,TP,spread_points,ma,magic,gio_may_chu\r\n");
   string why = reason;
   StringReplace(why, ",", ";");
   string row = StringFormat("%s,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%d,%s,%s,",
                             DayStr(b.day), b.o, b.h, b.l, b.c, x.rsi2, x.smaExit, x.smaTrend, x.atr, sig ? 1 : 0, action, why);
   row += StringFormat("%.3f,%s,%.2f,%.4f,%.2f,%.2f,%.0f,%s,%I64d,%s\r\n", x.ibs, InpEnableTrading ? "THAT" : "LOG", price, lot, sl, tp,
                       SpreadPoints(), _Symbol, InpMagic, TimeToString(TimeTradeServer(), TIME_DATE|TIME_SECONDS));
   FileWriteString(h, row);
   FileClose(h);
  }

// Không lặp lại cùng một dòng mỗi 15 giây
void LogOnce(const string msg, const int kind = 0)
  {
   if(msg == g_lastLog[kind]) return;
   g_lastLog[kind] = msg;
   Print("NqDipSwing: ", msg);
  }

string DayStr(const int day)
  {
   int y = 0, m = 0, d = 0;
   CivilFromDays(day, y, m, d);
   return(StringFormat("%04d-%02d-%02d", y, m, d));
  }

void PrintLastBars(const DayBar &bars[])
  {
   int n = ArraySize(bars);
   PrintFormat("NqDipSwing: dung duoc %d nen ngay phien chinh, tu %s toi %s. 10 nen gan nhat (chi bao -1 = chua du du lieu):",
               n, DayStr(bars[0].day), DayStr(bars[n-1].day));
   for(int i = MathMax(0, n - 10); i < n; i++)
     {
      Indic x;
      CalcIndicators(bars, i, g_p, x);
      PrintFormat("  %s O %.2f H %.2f L %.2f C %.2f (%d nen) | RSI2 %.1f SMA%d %.2f SMA%d %.2f ATR%d %.2f IBS %.2f | tin hieu %s",
                  DayStr(bars[i].day), bars[i].o, bars[i].h, bars[i].l, bars[i].c, bars[i].n, x.rsi2, InpExitSma, x.smaExit,
                  InpTrendSma, x.smaTrend, InpAtrLen, x.atr, x.ibs, EntrySignal(bars, i, x, g_p) ? "CO" : "khong");
     }
  }

void PrintSpec()
  {
   PrintFormat("NqDipSwing %s | %s | thoat %s | magic %I64d | contract %.2f | tick %.5f | lot min %.4f buoc %.4f | digits %d",
               _Symbol, InpEnableTrading ? "VAO LENH THAT" : "CHI GHI LOG", (InpExitMode == EXIT_B) ? "B" : "A", InpMagic,
               SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE),
               SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), _Digits);
   PrintFormat("NqDipSwing spread hien tai %.0f points = %.2f diem gia | tran %.0f points = %.2f diem gia",
               SpreadPoints(), SpreadPoints()*_Point, InpMaxSpreadPoints, InpMaxSpreadPoints*_Point);
   int off = 0;
   if(ServerOffsetSec(off))
     {
      long ny = ServerToNewYork((long)TimeTradeServer(), off);
      PrintFormat("NqDipSwing do lech may chu %+.1f gio so voi UTC -> bay gio la %s %02d:%02d New York",
                  off/3600.0, DayStr((int)(ny/86400)), (int)((ny%86400)/3600), (int)((ny%3600)/60));
      if(off != 0)
         Print("NqDipSwing CANH BAO: do lech khac 0. Neu san doi gio theo mua thi nen cu bi lech 1 gio -> soi lai 10 nen ngay in ben duoi.");
     }
   if(StringFind(_Symbol, "USTEC") < 0 && StringFind(_Symbol, "NAS") < 0)
      Print("NqDipSwing CANH BAO: ma cua chart khong phai USTEC / NAS100 - EA giao dich DUNG ma cua chart nay.");
   if(InpExitMode == EXIT_A)
      Print("NqDipSwing danh nghia lenh goc ", DoubleToString(InpNotionalPct, 1), "% equity | ",
            (InpAddOnAtr > 0.0) ? StringFormat("mua them %.1f%% equity khi lo >= %.2f x ATR", InpAddOnNotionalPct, InpAddOnAtr) : "mua them TAT");
   PrintFormat("NqDipSwing vao duoi SMA%d: %s", InpTrendSma, BelowTrendText());
   if(InpExitMode == EXIT_B && InpBelowTrend)
      Print("NqDipSwing: InpBelowTrend = true KHONG ap dung cho cach thoat B -> chi vao khi gia dong tren SMA xu huong.");
   if(InpExitMode == EXIT_A && InpAddOnAtr > 0.0 && InpProtectAtr > 0.0 && InpProtectAtr <= InpAddOnAtr)
      Print("NqDipSwing CANH BAO: stop bao ve gan hon nguong mua them -> se khong bao gio mua them.");
   if(!InpEnableTrading && MyPosition() > 0)
      Print("NqDipSwing CANH BAO: dang co lenh cua EA nhung che do CHI GHI LOG -> EA se KHONG dong lenh do.");
  }

string BelowTrendText()
  {
   if(!BelowTrendAllowed(g_p)) return("TAT");
   return(StringFormat("BAT (khoi luong %g %%)", InpBelowTrendSizePct));
  }

void ShowPanel()
  {
   if(MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_VISUAL_MODE)) return;
   Comment(StringFormat("NqDipSwing [%s] %s  thoat %s  spread %.0f points  vao duoi SMA%d: %s  lenh dang giu: %s\n%s%s",
                        InpEnableTrading ? "THAT" : "CHI LOG", _Symbol, (InpExitMode == EXIT_B) ? "B" : "A", SpreadPoints(),
                        InpTrendSma, BelowTrendText(),
                        HoldText(), g_status, g_pending ? "\ndang cho: " + g_waitWhy : ""));
  }

string HoldText()
  {
   if(!InpEnableTrading)
     {
      int d = (int)StateGet("v_entryDay");
      if(d <= 0) return("khong");
      return("lenh AO tu " + DayStr(d) + ((StateGet("v_addPx") > 0.0) ? " + mua them" : ""));
     }
   ulong base = 0, add = 0;
   if(FindMine(base, add) == 0) return("khong");
   return((base == 0) ? "chi con lenh mua them" : (add > 0) ? "lenh goc + mua them" : "lenh goc");
  }
//+------------------------------------------------------------------+
