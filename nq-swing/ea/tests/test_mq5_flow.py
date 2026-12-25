# -*- coding: utf-8 -*-
"""Chạy NGUYÊN file NqDipSwing.mq5 trên một "MT5 giả" viết bằng C++ (giá, vị thế, biến toàn cục, file CSV đều là giả) để thử
phần máy trạng thái: sổ lệnh ảo, lệnh gốc + mua thêm, đóng dở rồi thử lại, khởi động lại, stop chung, tài khoản netting.
MT5 giả chỉ mô phỏng phần API mà EA dùng, theo cách hiểu của người viết test — KHÔNG thay cho chạy thật trong MT5."""
import re, subprocess
import numpy as np
import pytest
import ea_ref as R
from test_mq5_parity import MQ5, compiler

SHIM = r'''
#include <vector>
#include <string>
#include <map>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <iostream>
#include <functional>
typedef std::string string;
typedef long long datetime; typedef unsigned long long ulong; typedef unsigned int uint;
struct MqlRates { long long time; double open, high, low, close; };
#define long long long
template<class T> int ArraySize(const std::vector<T>& v) { return (int)v.size(); }
template<class T> int ArrayResize(std::vector<T>& v, int n) { v.resize(n); return n; }
template<class T> void ArraySetAsSeries(std::vector<T>&, bool) {}
template<class T> void ZeroMemory(T& x) { x = T(); }
template<class T> T MathMax(T a, T b) { return a > b ? a : b; }
template<class T> T MathMin(T a, T b) { return a < b ? a : b; }
static double MathAbs(double a) { return std::fabs(a); }
static double MathFloor(double a) { return std::floor(a); }
static double MathRound(double a) { return std::round(a); }
static double NormalizeDouble(double a, int d) { double k = std::pow(10.0, d); return std::round(a*k)/k; }
static const char* cv(const string& s) { return s.c_str(); }
template<class T> T cv(T x) { return x; }
template<class... A> string StringFormat(string f, const A&... a) {
  for (size_t p; (p = f.find("I64")) != string::npos;) f.replace(p, 3, "ll");
  char z[4096]; snprintf(z, sizeof z, f.c_str(), cv(a)...); return z; }
template<class... A> void PrintFormat(const string& f, const A&... a) { printf("LOG %s\n", StringFormat(f, a...).c_str()); }
template<class... A> void Print(const A&... a) { printf("LOG "); ((std::cout << a), ...); std::cout.flush(); printf("\n"); }
static void Comment(const string& s) { string t = s; for (char& c : t) if (c == '\n') c = '|'; printf("PANEL %s\n", t.c_str()); }
static string DoubleToString(double v, int d) { return StringFormat("%.*f", d, v); }
static int StringLen(const string& s) { return (int)s.size(); }
static int StringFind(const string& s, const string& k) { size_t p = s.find(k); return p == string::npos ? -1 : (int)p; }
static string StringSubstr(const string& s, int p, int n = -1) { return p >= (int)s.size() ? "" : s.substr(p, n < 0 ? string::npos : n); }
static long StringToInteger(const string& s) { return atoll(s.c_str()); }
static double StringToDouble(const string& s) { return atof(s.c_str()); }
static void StringReplace(string& s, const string& a, const string& b) { for (size_t p = 0; (p = s.find(a, p)) != string::npos; p += b.size()) s.replace(p, a.size(), b); }

enum { INIT_SUCCEEDED, INIT_FAILED, INIT_PARAMETERS_INCORRECT, MQL_TESTER, MQL_VISUAL_MODE, MQL_TRADE_ALLOWED, TERMINAL_CONNECTED, TERMINAL_TRADE_ALLOWED,
  ACCOUNT_MARGIN_MODE, ACCOUNT_TRADE_EXPERT, ACCOUNT_TRADE_ALLOWED, ACCOUNT_EQUITY, ACCOUNT_MARGIN_FREE, SYMBOL_TRADE_MODE, SYMBOL_TRADE_STOPS_LEVEL,
  SYMBOL_TIME, SYMBOL_ASK, SYMBOL_BID, SYMBOL_TRADE_TICK_SIZE, SYMBOL_TRADE_TICK_VALUE, SYMBOL_VOLUME_MIN, SYMBOL_VOLUME_MAX, SYMBOL_VOLUME_STEP,
  SYMBOL_TRADE_CONTRACT_SIZE, POSITION_MAGIC, POSITION_SYMBOL, POSITION_COMMENT, POSITION_TIME, POSITION_TIME_MSC, POSITION_PRICE_OPEN, POSITION_VOLUME,
  POSITION_SL, POSITION_TP, PERIOD_M30, ORDER_TYPE_BUY, FILE_READ = 1, FILE_WRITE = 2, FILE_TXT = 4, FILE_ANSI = 8, FILE_SHARE_READ = 16,
  FILE_SHARE_WRITE = 32, TIME_DATE = 1, TIME_SECONDS = 2 };
enum { SYMBOL_TRADE_MODE_LONGONLY = 1, SYMBOL_TRADE_MODE_FULL = 4, ACCOUNT_MARGIN_MODE_RETAIL_NETTING = 0, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2,
  TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_DONE_PARTIAL = 10010, INVALID_HANDLE = -1 };
static const string _Symbol = "USTECm"; static const double _Point = 0.01; static const int _Digits = 2;

struct Pos { ulong tk; long magic; string sym, cmt; double lot, open, sl, tp; long t; };
static std::vector<Pos> POS; static Pos SEL; static ulong NEXT = 1;
static std::map<string, double> GV; static std::vector<MqlRates> RATES; static string CSV;
static long NOW = 0; static double BID = 0, SPREAD = 1, EQUITY = 10000; static int MARGIN = 2, FAILBUY = 0, FAILCLOSE = 0, LOSTREPLY = 0, TESTER = 0;
static string FAILWHO;

static int MQLInfoInteger(int k) { return k == MQL_TRADE_ALLOWED || (k == MQL_TESTER && TESTER); }
static int TerminalInfoInteger(int) { return 1; }
static long AccountInfoInteger(int k) { return k == ACCOUNT_MARGIN_MODE ? MARGIN : 1; }
static double AccountInfoDouble(int) { return EQUITY; }
static long SymbolInfoInteger(const string&, int k) { return k == SYMBOL_TRADE_MODE ? 4 : k == SYMBOL_TIME ? NOW : 0; }
static double SymbolInfoDouble(const string&, int k) { return k == SYMBOL_BID ? BID : k == SYMBOL_ASK ? BID + SPREAD : k == SYMBOL_VOLUME_MAX ? 100 : k == SYMBOL_TRADE_CONTRACT_SIZE ? 1 : 0.01; }
static bool OrderCalcProfit(int, const string&, double v, double a, double b, double& r) { r = v*(b - a); return true; }
static bool OrderCalcMargin(int, const string&, double v, double a, double& r) { r = v*a/100; return true; }
static datetime TimeTradeServer() { return NOW; }
static datetime TimeGMT() { return NOW; }
static datetime iTime(const string&, int, int) { return NOW/1800*1800; }
static int CopyRates(const string&, int, int, int n, std::vector<MqlRates>& r) { r.clear(); for (auto& x : RATES) if (x.time <= NOW) r.push_back(x);
  if ((int)r.size() > n) r.erase(r.begin(), r.end() - n); return (int)r.size(); }
static int GetLastError() { return 0; }
static void ResetLastError() {}
static bool EventSetTimer(int) { return true; }
static void EventKillTimer() {}
static void Sleep(int) {}
static int PositionsTotal() { return (int)POS.size(); }
static ulong PositionGetTicket(int i) { SEL = POS[i]; return SEL.tk; }
static bool PositionSelectByTicket(ulong t) { for (auto& p : POS) if (p.tk == t) { SEL = p; return true; } return false; }
static bool PositionSelect(const string& s) { for (auto& p : POS) if (p.sym == s) { SEL = p; return true; } return false; }
static long PositionGetInteger(int k) { return k == POSITION_MAGIC ? SEL.magic : k == POSITION_TIME ? SEL.t : SEL.t*1000; }
static string PositionGetString(int k) { return k == POSITION_SYMBOL ? SEL.sym : SEL.cmt; }
static double PositionGetDouble(int k) { return k == POSITION_PRICE_OPEN ? SEL.open : k == POSITION_VOLUME ? SEL.lot : k == POSITION_SL ? SEL.sl : SEL.tp; }
static bool GlobalVariableGet(const string& k, double& v) { auto i = GV.find(k); if (i == GV.end()) return false; v = i->second; return true; }
static datetime GlobalVariableSet(const string& k, double v) { GV[k] = v; return NOW; }
static void GlobalVariablesFlush() {}
static int GlobalVariablesDeleteAll(const string& p) { for (auto i = GV.begin(); i != GV.end();) if (i->first.compare(0, p.size(), p) == 0) i = GV.erase(i); else ++i; return 0; }
static int FileOpen(const string&, int) { return 1; }
static ulong FileSize(int) { return CSV.size(); }
static void FileSeek(int, long, int) {}
static void FileWriteString(int, const string& s) { CSV += s; printf("CSV %s", s.c_str()); }
static void FileClose(int) {}
static string TimeToString(datetime t, int) { return StringFormat("%lld", t); }

struct CTrade {
  long magic = 0; uint rc = 0; double px = 0, vol = 0;
  void SetExpertMagicNumber(long m) { magic = m; } void SetDeviationInPoints(int) {} void SetTypeFillingBySymbol(const string&) {}
  uint ResultRetcode() { return rc; } string ResultRetcodeDescription() { return "gia lap"; } double ResultPrice() { return px; } double ResultVolume() { return vol; }
  bool Buy(double lot, const string& s, double, double sl, double tp, const string& c) {
    if (c.size() > 31) { printf("LOI comment dai\n"); exit(3); }
    if (FAILBUY > 0) { FAILBUY--; rc = 10006; return false; }
    px = BID + SPREAD; vol = lot; rc = 10009;
    if (MARGIN != 2 && !POS.empty()) { printf("LOI netting\n"); exit(3); }
    POS.push_back({NEXT++, magic, s, c, lot, px, sl, tp, NOW});
    if (LOSTREPLY > 0) { LOSTREPLY--; rc = 10012; return false; }          // đã khớp nhưng mất hồi âm
    return true; }
  bool PositionClose(ulong t) {
    for (size_t i = 0; i < POS.size(); i++) if (POS[i].tk == t) {
      if (FAILCLOSE > 0 && (POS[i].cmt.find("A+") != string::npos) == (FAILWHO == "add")) { FAILCLOSE--; rc = 10006; return false; }
      px = BID; vol = POS[i].lot; rc = 10009; POS.erase(POS.begin() + i); return true; }
    rc = 10013; return false; }
  bool PositionModify(ulong t, double sl, double tp) { for (auto& p : POS) if (p.tk == t) { p.sl = sl; p.tp = tp; rc = 10009; return true; } rc = 10013; return false; }
};
'''
MAIN = r'''
int main() {
  string c;
  while (std::cin >> c) {
    if (c == "cfg") { string k; double v; std::cin >> k >> v;
      if (k == "live") InpEnableTrading = v != 0; else if (k == "mode") InpExitMode = (ENUM_EXIT_MODE)(int)v; else if (k == "protect") InpProtectAtr = v;
      else if (k == "addatr") InpAddOnAtr = v; else if (k == "margin") MARGIN = (int)v; else if (k == "spread") SPREAD = v;
      else if (k == "equity") EQUITY = v; else if (k == "tester") TESTER = (int)v;
      else if (k == "below") InpBelowTrend = v != 0; else if (k == "belowpct") InpBelowTrendSizePct = v; else return 4; }
    else if (c == "bars") { int n; std::cin >> n; RATES.resize(n); for (auto& r : RATES) std::cin >> r.time >> r.open >> r.high >> r.low >> r.close; }
    else if (c == "init") { g_first = true; g_pending = g_needFix = false; g_waitDay = 0; g_waitWhy = ""; g_sendTries = 0; g_lastBuild = 0;
      for (auto& s : g_lastLog) s = ""; if (OnInit() != INIT_SUCCEEDED) return 5; }
    else if (c == "tick") { std::cin >> NOW >> BID;
      for (size_t i = POS.size(); i-- > 0;) if ((POS[i].sl > 0 && BID <= POS[i].sl) || (POS[i].tp > 0 && BID >= POS[i].tp)) POS.erase(POS.begin() + i);
      OnTimer(); }
    else if (c == "failbuy") std::cin >> FAILBUY;
    else if (c == "lostreply") std::cin >> LOSTREPLY;
    else if (c == "failclose") std::cin >> FAILWHO >> FAILCLOSE;
    else if (c == "drop") { string w; std::cin >> w; for (size_t i = POS.size(); i-- > 0;) if ((POS[i].cmt.find("A+") != string::npos) == (w == "add")) POS.erase(POS.begin() + i); }
    else if (c == "wipecomment") { for (auto& p : POS) p.cmt = ""; }
    else if (c == "wipegv") { string k; std::cin >> k; GV.erase(g_prefix + k); }
    else if (c == "pos") { for (auto& p : POS) printf("POS %s;%.2f;%.2f;%.2f;%.2f\n", p.cmt.c_str(), p.lot, p.open, p.sl, p.tp); printf("END\n"); }
    fflush(stdout);
  }
}
'''


def translate(src):
    """MQL5 → C++: bỏ #property / #include / input group, input → static, mảng động → vector, khai báo trước mọi hàm."""
    s = re.sub(r'^#(property|include).*$|^input group.*$', '', src, flags=re.M)
    s = re.sub(r'^input ', 'static ', s, flags=re.M)
    s = re.sub(r'(const\s+)?(\w+) &(\w+)\[\]', lambda m: '%sstd::vector<%s>& %s' % (m[1] or '', m[2], m[3]), s)
    s = re.sub(r'^(\s+)(\w+) (\w+)\[\];', r'\1std::vector<\2> \3;', s, flags=re.M)
    heads = re.findall(r'^((?:int|bool|void|double|string|ulong|long) \w+\([^{;]*?\))\n  \{', s, flags=re.M)
    s = s.replace('const int kind = 0)\n', 'const int kind)\n')
    cut = s.index('CTrade     trade;')
    return s[:cut] + ';\n'.join(heads) + ';\n' + s[cut:]


@pytest.fixture(scope='module')
def ea(tmp_path_factory):
    cc = compiler()
    if not cc:
        pytest.skip('khong co trinh bien dich C++')
    d = tmp_path_factory.mktemp('flow')
    (d / 'a.cpp').write_text(SHIM + translate(open(MQ5, encoding='utf-8').read()) + MAIN, encoding='utf-8')
    subprocess.run(cc + ['-std=c++17', '-w', '-O1', '-o', str(d / 'a.exe'), str(d / 'a.cpp')], check=True)
    return str(d / 'a.exe')


# ---------------------------------------------------------------- kịch bản
DIP = [19900, 19800, 19750, 19300, 19250, 19900, 19950]      # RSI2 < 10 ở 19800; 19750 chưa đủ 1×ATR; 19300 đủ; 19900 > SMA5
BUY, WAIT, ADD, AFTER, OUT, NEXT = 1, 2, 3, 4, 5, 6


class Sim:
    """Chuỗi ngày: 230 ngày đi đều từ base[0] tới base[1] (mặc định là tăng) rồi tới `tail`; mỗi ngày 13 nến M30. low = {ngày của tail: giá thấp nhất}."""

    def __init__(self, ea, tail=DIP, low={}, base=(15000, 20000), **cfg):
        self.ea, self.tail, self.cmd = ea, tail, []
        c = list(np.linspace(*base, 230)) + tail
        day, rows, self.days = R.DaysFromCivil(2025, 9, 2), [], []
        while len(self.days) < len(c):
            if R.DayOfWeek(day) not in (0, 6) and not R.IsUsHoliday(day) and not R.IsUsEarlyClose(day):
                self.days.append(day)
            day += 1
        self.t0 = [d * 86400 + (4 if R.IsUsDst(d * 86400 + 43200) else 5) * 3600 for d in self.days]     # nửa đêm New York
        for i in range(1, len(c)):
            path = np.linspace(c[i - 1], c[i], 14)
            for k in range(13):
                o, z = path[k], path[k + 1]
                lo = min(o, z) - 40
                if k == 6 and i - 230 in low:
                    lo = low[i - 230]
                rows.append((self.t0[i] + (570 + 30 * k) * 60, o, max(o, z) + 40, lo, z))
        self.bars = {}
        for r in R.BuildSessionBars(*zip(*rows), 0):
            self.bars[r.day] = r
        for k, v in cfg.items():
            self.do('cfg', k, v)
        self.rows = rows
        self.feed()
        self.tick(BUY - 1, bid=c[230])                                   # vốn chưa có vị thế; EA khởi động trước ngày tín hiệu
        self.cmd.insert(-1, 'init')

    def feed(self, last_days=None):
        """Nạp lịch sử M30 cho MT5 giả; last_days = chỉ còn ngần ấy ngày gần nhất (lịch sử chưa tải xong)."""
        rows = self.rows if last_days is None else self.rows[-13 * last_days:]
        return self.do('bars', len(rows), *('%r' % float(v) if j else v for r in rows for j, v in enumerate(r)))

    def do(self, *a):
        self.cmd.append(' '.join(map(str, a)))
        return self

    def tick(self, k, mn=961.0, bid=None):
        """Một nhịp timer ở ngày thứ k của tail, phút mn giờ New York."""
        return self.do('tick', int(self.t0[230 + k] + mn * 60), self.tail[k] if bid is None else bid)

    def run(self):
        out = subprocess.run([self.ea], input='\n'.join(self.cmd), capture_output=True, text=True, encoding='utf-8', check=True).stdout
        self.log = [x[4:] for x in out.splitlines() if x.startswith('LOG ')]
        self.panel = [x[6:] for x in out.splitlines() if x.startswith('PANEL ')]
        self.csv = [x[4:].split(',') for x in out.splitlines() if x.startswith('CSV ')]
        assert self.csv[0][:12] == 'ngay,O,H,L,C,RSI2,SMA_thoat,SMA_xu_huong,ATR,tin_hieu,hanh_dong,ly_do'.split(',')
        assert all(len(r) == 22 for r in self.csv)
        self.pos, cur = [], []
        for x in out.splitlines():
            if x.startswith('POS '):
                cur.append(x[4:].split(';'))
            elif x == 'END':
                self.pos.append(cur)
                cur = []
        return [(r[0], r[10]) for r in self.csv[1:]]

    def date(self, k):
        return '%04d-%02d-%02d' % R.CivilFromDays(self.days[230 + k])

    def atr(self, k):
        b = [self.bars[d] for d in self.days[1:230 + k + 1]]
        return R.CalcAtr(b, len(b) - 1, 14)

    def acts(self, *pairs):
        return [(self.date(k), a) for k, a in pairs]


def walk(s, a, b):
    for k in range(a, b + 1):
        s.tick(k, 962)
    return s


def test_scenario_is_what_it_says(ea):
    s = Sim(ea)
    assert 60 < s.atr(BUY) < 400 and s.tail[WAIT] > s.tail[BUY] - s.atr(BUY) >= s.tail[ADD]


# ---------- chỉ ghi log
def test_paper_ledger_mode_a(ea):
    s = walk(Sim(ea), BUY, NEXT)
    assert s.run() == s.acts((0, 'KHONG'), (BUY, 'SE MUA'), (WAIT, 'GIU'), (ADD, 'SE MUA THEM'), (AFTER, 'GIU'), (OUT, 'SE DONG'), (NEXT, 'KHONG'))
    why = s.csv[6][11]
    assert 'lenh goc %+.2f%%' % (100 * (19900 / 19800 - 1)) in why and 'mua them %+.2f%%' % (100 * (19900 / 19300 - 1)) in why
    assert float(s.csv[2][15]) == pytest.approx(int(10000 * .5 / 19801 * 100) / 100)                 # 50 % danh nghĩa, tròn xuống
    assert any('lenh AO' in p and 'mua them' in p for p in s.panel)


def test_paper_ledger_survives_restart(ea):
    a, b = walk(Sim(ea), BUY, NEXT), Sim(ea)
    for k in range(BUY, NEXT + 1):
        b.tick(k, 962).do('init')
    assert a.run() == b.run()


def test_paper_mode_b_stop_and_target(ea):
    s = walk(Sim(ea, mode=1, low={ADD: 19000}), BUY, OUT)
    assert s.run()[:4] == s.acts((0, 'KHONG'), (BUY, 'SE MUA'), (WAIT, 'GIU'), (ADD, 'SE DONG'))
    assert 'stop' in s.csv[4][11] and float(s.csv[4][14]) == pytest.approx(19800 - 2 * s.atr(BUY), abs=.02)
    assert s.csv[5][10] != 'SE DONG'
    up = DIP[:3] + [20000, 20600, 20700, 20800]
    s = walk(Sim(ea, tail=up, mode=1), BUY, 6)
    acts = [a for _, a in s.run()]
    assert acts.count('SE DONG') == 1 and 'dich' in s.csv[1 + acts.index('SE DONG')][11]


def test_paper_stop_seen_after_missed_days(ea):
    """Tắt máy đúng ngày chạm stop: mở lại vẫn phải thấy."""
    s = Sim(ea, mode=1, low={WAIT: 19000}).tick(BUY).tick(AFTER)
    s.run()
    assert s.csv[3][10] == 'SE DONG' and s.date(WAIT) in s.csv[3][11]


def test_paper_ledger_records_when_account_too_small(ea):
    """Chỉ ghi log mà tài khoản quá nhỏ để vào lot tối thiểu: sổ ảo vẫn ghi lệnh giấy, lot 0, kèm lời báo chạy thật sẽ bỏ."""
    s = walk(Sim(ea, equity=50), BUY, OUT)
    assert s.run() == s.acts((0, 'KHONG'), (BUY, 'SE MUA'), (WAIT, 'GIU'), (ADD, 'SE MUA THEM'), (AFTER, 'GIU'), (OUT, 'SE DONG'))
    for row in (s.csv[2], s.csv[4]):
        assert 'chay that se BO vi lot tinh ra' in row[11] and float(row[15]) == 0
    s = live(ea, equity=50).tick(BUY).do('pos')                                                     # chạy thật: vẫn bỏ như cũ
    assert s.run()[1:] == s.acts((BUY, 'BO')) and 'lot tinh ra' in s.csv[2][11] and s.pos == [[]]


SHORT = 100 - (NEXT - BUY)          # nạp 100 ngày cuối của chuỗi; tới ngày tín hiệu thì 5 ngày sau đó chưa xảy ra


def test_waits_for_history_inside_window(ea):
    """Gắn EA ngay trong cửa sổ khi lịch sử M30 mới tải được một phần: chờ, không chốt ngày là KHONG; tải xong thì vào lệnh."""
    s = Sim(ea)
    s.cmd = s.cmd[:-2]                                                    # bỏ nhịp khởi động có sẵn (lịch sử đủ)
    s.feed(100).do('init').tick(BUY, 961).tick(BUY, 961.5).feed().tick(BUY, 962)
    assert s.run() == s.acts((BUY, 'SE MUA'))
    assert sum('chua du lich su %d/215' % SHORT in x and 'cho thu lai' in x for x in s.log) == 1


def test_short_history_outside_window_and_in_tester(ea):
    """Hết cửa sổ mà lịch sử vẫn thiếu: chốt KHONG. Trong Tester (không tải thêm được) thì không chờ."""
    s = Sim(ea)
    s.cmd = s.cmd[:-2]
    s.feed(100).do('init').tick(BUY, 961).tick(BUY, 1100)
    assert s.run() == s.acts((BUY, 'KHONG')) and 'chua du lich su %d/215' % SHORT in s.csv[1][11]
    s = Sim(ea, tester=1)
    s.cmd = s.cmd[:-2]
    s.feed(100).do('init').tick(BUY, 961)
    assert s.run() == s.acts((BUY, 'KHONG'))


def test_paper_add_missed_outside_window(ea):
    s = Sim(ea).tick(BUY).tick(WAIT).tick(ADD, 1100).tick(AFTER).tick(OUT)
    assert s.run()[1:] == s.acts((BUY, 'SE MUA'), (WAIT, 'GIU'), (ADD, 'BO LO'), (AFTER, 'SE MUA THEM'), (OUT, 'SE DONG'))


# ---------- vào dưới SMA xu hướng
LOW = [15050, 14750, 14700, 14250, 14200, 14900, 14950]      # cùng nhịp với DIP nhưng sau 230 ngày giảm đều: mọi ngày dưới SMA200
NOTE = 'duoi SMA xu huong; khoi luong 50 %'                  # CSV đổi dấu phẩy thành chấm phẩy


def under(ea, **kw):
    return Sim(ea, **{**dict(tail=LOW, base=(20000, 15000)), **kw})


def lot_of(pct, price, equity=10000):
    return int(equity * pct / 100 / (price + 1) * 100 + 1e-6) / 100


def test_below_scenario_is_what_it_says(ea):
    s = under(ea)
    b = [s.bars[d] for d in s.days[1:]]
    for k in range(len(LOW)):
        assert b[229 + k].c == pytest.approx(LOW[k]) and b[229 + k].c < R.CalcSma(b, 229 + k, 200)
    assert s.tail[WAIT] > s.tail[BUY] - s.atr(BUY) >= s.tail[ADD]


def test_below_paper_half_size(ea):
    s = walk(under(ea), BUY, NEXT)
    assert s.run() == s.acts((0, 'KHONG'), (BUY, 'SE MUA'), (WAIT, 'GIU'), (ADD, 'SE MUA THEM'), (AFTER, 'GIU'), (OUT, 'SE DONG'), (NEXT, 'KHONG'))
    full = walk(under(ea, belowpct=100), BUY, NEXT)
    assert full.run() == s.run()
    for row, price in ((2, 14750), (4, 14250)):
        assert NOTE in s.csv[row][11] and 'khoi luong 100 %' in full.csv[row][11]
        assert float(s.csv[row][15]) == lot_of(25, price) and float(full.csv[row][15]) == lot_of(50, price)
    assert 'khong giam sau' in s.csv[1][11] and 'khong giam sau' in s.csv[7][11]                       # không còn đổ cho SMA
    assert any('duoi SMA xu huong, khoi luong 50 %' in x for x in s.log)
    assert any('vao duoi SMA200: BAT (khoi luong 50 %)' in x for x in s.log) and 'BAT (khoi luong 50 %)' in s.panel[-1]


def test_below_live_half_size(ea):
    s = walk(under(ea, live=1), BUY, ADD).do('pos').tick(AFTER).tick(OUT).do('pos')
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'MUA THEM', 'GIU', 'DONG']
    assert [float(p[1]) for p in s.pos[0]] == [lot_of(25, 14750), lot_of(25, 14250)] and s.pos[1] == []
    assert NOTE in s.csv[2][11] and NOTE in s.csv[4][11]


def test_below_live_survives_restart_and_lost_reply(ea):
    s = under(ea, live=1).do('lostreply', 1).tick(BUY).tick(BUY, 962).do('init').tick(WAIT)
    for v in ('entryDay', 'entryAtr', 'entryRef'):
        s.do('wipegv', v)
    s.do('init').do('lostreply', 1).tick(ADD).tick(ADD, 962).do('pos')
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'MUA THEM']
    assert [float(p[1]) for p in s.pos[0]] == [lot_of(25, 14750), lot_of(25, 14250)]
    assert NOTE in s.csv[2][11] and NOTE in s.csv[4][11]


def test_below_off(ea):
    for kw in (dict(below=0), dict(below=0, live=1)):
        s = walk(under(ea, **kw), BUY, NEXT).do('pos')
        assert {a for _, a in s.run()} == {'KHONG'} and s.pos == [[]]
        assert all(r[11] == 'duoi SMA xu huong' for r in s.csv[1:])
        assert any('vao duoi SMA200: TAT' in x for x in s.log)


def test_below_not_used_by_exit_b(ea):
    for lv in (0, 1):
        s = walk(under(ea, mode=1, live=lv), BUY, NEXT).do('pos')
        assert {a for _, a in s.run()} == {'KHONG'} and s.pos == [[]]
        assert all(r[11] == 'duoi SMA xu huong' for r in s.csv[1:])
        assert sum('KHONG ap dung cho cach thoat B' in x for x in s.log) == 1
    s = walk(under(ea, mode=1, below=0), BUY, BUY)
    s.run()
    assert not any('KHONG ap dung' in x for x in s.log)


def test_above_trend_unchanged_by_flag(ea):
    a, b = walk(live(ea), BUY, AFTER).do('pos'), walk(live(ea, below=0), BUY, AFTER).do('pos')
    assert a.run() == b.run() and a.pos == b.pos and a.csv == b.csv
    assert [float(p[1]) for p in a.pos[0]] == [lot_of(50, 19800), lot_of(50, 19300)]
    assert not any('duoi SMA' in r[11] for r in a.csv)


def test_add_size_follows_entry_day_not_flag(ea):
    """Tắt cờ khi đang giữ lệnh vào dưới SMA: lệnh mua thêm vẫn theo khối lượng nhỏ của lệnh gốc."""
    s = under(ea).tick(BUY).tick(WAIT).do('cfg below 0').do('init').tick(ADD)
    assert [a for _, a in s.run()][-1] == 'SE MUA THEM' and float(s.csv[-1][15]) == lot_of(25, 14250)


def test_add_is_small_when_entry_day_cannot_be_checked(ea):
    """Lịch sử đang nạp quá ngắn để biết ngày vào ở trên hay dưới SMA: coi là dưới."""
    s = Sim(ea).tick(BUY).tick(WAIT).feed(100).tick(ADD)
    assert [a for _, a in s.run()][-1] == 'SE MUA THEM'
    assert float(s.csv[2][15]) == lot_of(50, 19800) and float(s.csv[-1][15]) == lot_of(25, 19300) and NOTE in s.csv[-1][11]


@pytest.mark.parametrize('pct,ok', [(0, False), (-5, False), (100.1, False), (100, True), (0.5, True)])
def test_below_size_input_is_checked(ea, pct, ok):
    s = under(ea, belowpct=pct)
    r = subprocess.run([ea], input='\n'.join(s.cmd), capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == (0 if ok else 5) and ('input khong hop le' in r.stdout) == (not ok)


# ---------- vào lệnh thật
def live(ea, **kw):
    return Sim(ea, **{**dict(live=1), **kw})


def test_live_full_cycle(ea):
    s = walk(live(ea), BUY, AFTER).do('pos').tick(OUT).do('pos').tick(NEXT)
    assert s.run() == s.acts((0, 'KHONG'), (BUY, 'MUA'), (WAIT, 'GIU'), (ADD, 'MUA THEM'), (AFTER, 'GIU'), (OUT, 'DONG'), (NEXT, 'KHONG'))
    (base, add), closed = s.pos
    ymd = s.date(BUY).replace('-', '')
    assert base[0] == 'NDS A %s ATR%.2f' % (ymd, s.atr(BUY)) and add[0] == 'NDS A+ %s ATR%.2f' % (ymd, s.atr(BUY))
    assert [float(p[2]) for p in (base, add)] == [19801, 19301] and closed == []
    assert float(s.csv[6][15]) == pytest.approx(float(base[1]) + float(add[1]))                     # lot đóng = cả hai


def test_live_add_off_and_mode_b(ea):
    s = walk(live(ea, addatr=0), BUY, OUT)
    assert 'MUA THEM' not in [a for _, a in s.run()]
    s = walk(live(ea, mode=1), BUY, AFTER).do('pos')
    assert 'MUA THEM' not in [a for _, a in s.run()] and len(s.pos[0]) == 1


@pytest.mark.parametrize('who', ['add', 'base'])
def test_live_partial_close_retries_and_logs_once(ea, who):
    s = walk(live(ea), BUY, AFTER).do('failclose', who, 2).tick(OUT, 961).do('pos').tick(OUT, 961.25).tick(OUT, 961.5).tick(OUT, 962).do('pos')
    assert s.run()[-1] == (s.date(OUT), 'DONG') and [a for _, a in s.run()].count('DONG') == 1
    assert len(s.pos[0]) == 1 and s.pos[1] == []
    assert float(s.csv[-1][15]) == pytest.approx(.25 + .25)                                          # gộp cả phần đóng ở lần trước


def test_live_position_vanishes_while_closing(ea):
    """Đóng báo lỗi nhưng vị thế đã mất (sàn đóng rồi mà mất hồi âm): ghi DONG, không coi là ngày trống để vào lại."""
    s = walk(live(ea), BUY, AFTER).do('failclose', 'base', 1).tick(OUT, 961).do('drop', 'base').tick(OUT, 962)
    assert s.run()[-1] == (s.date(OUT), 'DONG')


def test_live_base_gone_closes_add(ea):
    s = walk(live(ea), BUY, ADD).do('drop', 'base').tick(AFTER).do('pos')
    assert s.run()[-1] == (s.date(AFTER), 'DONG') and s.pos[0] == []


def test_live_add_closed_by_hand_is_not_rebought(ea):
    for wipe in (False, True):
        s = walk(live(ea), BUY, ADD).do('drop', 'add')
        if wipe:
            s.do('init')
        s.tick(AFTER).do('pos').tick(OUT)
        assert s.run()[-2:] == s.acts((AFTER, 'GIU'), (OUT, 'DONG')) and len(s.pos[0]) == 1


@pytest.mark.parametrize('lost', [['entryDay', 'entryAtr', 'entryRef'], ['entryDay', 'entryAtr', 'entryRef', 'addFor']])
def test_live_recovers_from_comment(ea, lost):
    s = live(ea).tick(BUY)
    for k in (WAIT, ADD, AFTER, OUT):
        for v in lost:
            s.do('wipegv', v)
        s.do('init').tick(k)
        if k == ADD:
            s.do('pos')
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'MUA THEM', 'GIU', 'DONG']
    assert s.pos[0][1][0].startswith('NDS A+ ' + s.date(BUY).replace('-', ''))


def test_live_broker_strips_comments(ea):
    s = live(ea).tick(BUY).do('wipecomment').tick(WAIT).tick(ADD).do('wipecomment').tick(AFTER).do('pos').tick(OUT).do('pos')
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'MUA THEM', 'GIU', 'DONG'] and [len(p) for p in s.pos] == [2, 0]


def test_live_send_errors(ea):
    s = live(ea).do('failbuy', 1).tick(BUY).tick(BUY, 962).tick(WAIT).do('failbuy', 2).tick(ADD).tick(ADD, 962).tick(ADD, 963).do('pos')
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'MUA THEM'] and len(s.pos[0]) == 2


def test_live_lost_reply_does_not_double(ea):
    """Lệnh đã khớp nhưng sàn không hồi âm: nhịp sau phải nhận ra, không gửi lại."""
    s = live(ea).do('lostreply', 1).tick(BUY).tick(BUY, 962).do('pos').tick(WAIT).do('lostreply', 1).tick(ADD).tick(ADD, 962).do('pos')
    s.tick(AFTER).do('pos').tick(OUT)
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'MUA THEM', 'GIU', 'DONG'] and [len(p) for p in s.pos] == [1, 2, 2]


def test_live_wide_spread_waits(ea):
    s = live(ea).tick(BUY).tick(WAIT).do('cfg spread 50').tick(ADD).do('cfg spread 1').tick(ADD, 970)
    assert [a for _, a in s.run()][-1] == 'MUA THEM' and any('mua them: spread vuot tran' in x for x in s.log)


def test_live_common_protective_stop(ea):
    s = walk(live(ea, protect=8), BUY, ADD).do('pos')
    s.tick(AFTER, 700, bid=18800).do('pos')
    assert s.run()[-1] == (s.date(ADD), 'MUA THEM')
    base, add = s.pos[0]
    assert float(base[3]) == float(add[3]) == pytest.approx(19801 - 8 * s.atr(BUY), abs=.011) and float(add[4]) == 0 and s.pos[1] == []
    lots = [float(base[1]), float(add[1])]
    assert lots == [.25, .25]                                                                        # vẫn theo danh nghĩa, không theo rủi ro


def test_live_netting_never_adds(ea):
    s = walk(live(ea, margin=0), BUY, OUT)
    assert [a for _, a in s.run()] == ['KHONG', 'MUA', 'GIU', 'GIU', 'GIU', 'DONG']
    assert sum('netting' in x for x in s.log) == 1


def test_going_live_drops_paper_position(ea):
    s = Sim(ea).tick(BUY).tick(WAIT).do('cfg live 1').do('init').tick(ADD).do('pos').do('cfg live 0').do('init').tick(AFTER)
    assert s.run()[-2:] == s.acts((ADD, 'MUA'), (AFTER, 'SE MUA'))
    assert any('bo vi the ao' in x for x in s.log)
