// ============================================================================
//  PositionPlanner — indicator "Position Planner" cho Optimus Flow (lớp dán Quantower)
// ============================================================================
//  Thanh nút góc trên-phải: ▲ Long · ▼ Short · ↗ Arrow · Range · Zone · ↕ Đo · Xoá hết · ☐ Cả khoá. Chọn hình / lệnh rồi bấm ổ khoá (dưới ✕) để khoá: không kéo, không xoá được; Xoá hết bỏ qua cái đã khoá trừ khi tick "Cả khoá". ↕ Đo: bấm điểm đầu → điểm cuối, nhãn khoảng giá + thời gian. Bấm Long/Short rồi bấm 2 lần trên chart: giá vào → SL, TP tự đặt 2R (kéo để chỉnh).
//  Bấm vào hộp để chọn, giữ + kéo thân hộp để dời lệnh, chuột phải khi đang kéo = huỷ. Nét đứt = giá chạy từ nến chạm giá vào tới khi chạm SL/TP.
//  Arrow: bấm trái thêm điểm, chuột phải kết thúc; rê/bấm vào đường để hiện khớp và kéo. Range: bấm 2 góc, hộp nét đứt không nền.
//  Zone: bấm 2 góc, hộp có nền tự kéo dài sang phải tới hết chart (extend right), 8 điểm kéo.
//  Lệnh + hình vẽ được lưu theo mã ở %LOCALAPPDATA%\PositionPlanner\<mã>.txt (tự chép từ thư mục VeLenh cũ nếu có).
//  Phím tắt (khi chuột ở trên chart): Esc huỷ/bỏ chọn (Arrow: kết thúc) · Delete xoá cái đang chọn · Ctrl+Z hoàn tác.
//  Chart NQ / MNQ: nền xám từ 15' trước tới 15' sau giờ mở cửa phiên Mỹ (9:30 New York) và ±15' quanh tin USD mức cao
//  (lịch Forex Factory, tích luỹ ở %LOCALAPPDATA%\PositionPlanner\news_history.txt) = khung giờ né trade.
//  Zone: bấm đúp (hoặc Enter khi đang chọn) để ghi chú (vd "HVN tuần + VWAP"); nhãn "Canh mua / Canh bán · ghi chú" nằm ở mép trái
//  phần zone đang thấy trên màn hình. Giá chạm zone ⇒ Telegram (từ trên xuống = canh mua, từ dưới lên = canh bán), dùng token + chat id
//  đã điền ở indicator khác (đọc từ file workspace Optimus) hoặc file %LOCALAPPDATA%\PositionPlanner\telegram.txt (dòng 1 token, dòng 2 chat id).
//  Gọi điện khi chạm zone (CallMeBot): %LOCALAPPDATA%\PositionPlanner\call.txt, dòng 1 = @username Telegram; xoá file = tắt gọi.
//  Không có ô Settings nào.
// ============================================================================
namespace PositionPlannerNs
{
    using System;
    using System.Collections.Generic;
    using System.Drawing;
    using System.Drawing.Drawing2D;
    using System.IO;
    using System.Net.Http;
    using System.Threading.Tasks;
    using System.Runtime.InteropServices;
    using System.Threading;
    using TradingPlatform.BusinessLayer;
    using TradingPlatform.BusinessLayer.Chart;
    using TradingPlatform.BusinessLayer.Native;

    /// <summary>Ánh xạ toạ độ theo cửa sổ chính của chart; thời gian sau nến cuối thì tự ngoại suy theo bề rộng nến.
    /// X(t) = TÂM nến (trục râu) như TradingView: GetChartX trả mép trái nến, cộng nửa BarsWidth.</summary>
    internal sealed class QwMap : IVlMap
    {
        private readonly IChartWindowCoordinatesConverter _c;
        private readonly DateTime _last; private readonly float _xLast, _px, _half;
        private readonly double _p0; private readonly float _y0, _y1;
        public TimeSpan Bar { get; }
        public float Slot => _px;          // bề ngang một ô nến (px)

        public QwMap(IChartWindowCoordinatesConverter c, DateTime lastBar, TimeSpan bar, float pxPerBar, double priceRef, float barsWidth)
        {
            _c = c; _last = lastBar; Bar = bar.Ticks > 0 ? bar : TimeSpan.FromMinutes(1);
            _xLast = (float)c.GetChartX(lastBar);
            _px = pxPerBar > 0.5f ? pxPerBar : 1f;
            _half = barsWidth > 0 ? (float)Math.Floor(barsWidth) / 2f : 0f;
            _p0 = Math.Max(1, Math.Abs(priceRef));
            _y0 = (float)c.GetChartY(_p0); _y1 = (float)c.GetChartY(_p0 + 1);
        }

        public float X(DateTime t)
        {
            if (t <= _last) return (float)_c.GetChartX(t) + _half;
            return _xLast + _half + (float)((t - _last).Ticks / (double)Bar.Ticks) * _px;
        }
        public float Y(double price) => (float)_c.GetChartY(price);
        public double Price(float y) => Math.Abs(_y1 - _y0) < 1e-6 ? _p0 : _p0 + (y - _y0) / (_y1 - _y0);
        public DateTime Time(float x)
        {
            // ô nến cuối là [mép trái, mép trái + px); sau đó ngoại suy theo tâm nến
            if (x >= _xLast + _px) return _last + TimeSpan.FromTicks((long)Math.Round((x - _xLast - _half) / _px) * Bar.Ticks);
            var t = _c.GetTime(x);
            return new DateTime(t.Ticks - t.Ticks % Bar.Ticks, DateTimeKind.Utc);
        }
    }

    /// <summary>Bắt phím toàn cục (WH_KEYBOARD_LL) trên luồng riêng có vòng message. SDK chart không có sự kiện phím.
    /// onKey(vk, ctrl) chạy lúc nhấn phím; trả true = nuốt phím (cả lúc nhấn và lúc thả), Optimus không nhận.</summary>
    internal sealed class KeyHook : IDisposable
    {
        private const int WH_KEYBOARD_LL = 13, WM_KEYDOWN = 0x100, WM_KEYUP = 0x101, WM_SYSKEYDOWN = 0x104, WM_SYSKEYUP = 0x105, WM_QUIT = 0x12;
        private delegate IntPtr LowLevelProc(int nCode, IntPtr wParam, IntPtr lParam);
        [StructLayout(LayoutKind.Sequential)] private struct KBDLLHOOKSTRUCT { public uint vkCode, scanCode, flags, time; public IntPtr dwExtraInfo; }
        [StructLayout(LayoutKind.Sequential)] private struct MSG { public IntPtr hwnd; public uint message; public IntPtr wParam, lParam; public uint time; public int x, y; }
        [DllImport("user32.dll", SetLastError = true)] private static extern IntPtr SetWindowsHookExW(int idHook, LowLevelProc fn, IntPtr hMod, uint threadId);
        [DllImport("user32.dll")] private static extern bool UnhookWindowsHookEx(IntPtr hhk);
        [DllImport("user32.dll")] private static extern IntPtr CallNextHookEx(IntPtr hhk, int nCode, IntPtr wParam, IntPtr lParam);
        [DllImport("user32.dll")] private static extern int GetMessageW(out MSG msg, IntPtr hwnd, uint min, uint max);
        [DllImport("user32.dll")] private static extern bool PostThreadMessageW(uint threadId, uint msg, IntPtr w, IntPtr l);
        [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
        [DllImport("user32.dll")] private static extern short GetAsyncKeyState(int vk);
        [DllImport("kernel32.dll")] private static extern uint GetCurrentThreadId();
        [DllImport("kernel32.dll")] private static extern IntPtr GetModuleHandleW(IntPtr name);

        private readonly Func<int, bool, bool> _onKey;
        private readonly HashSet<uint> _swallowed = new();
        private readonly uint _pid = (uint)Environment.ProcessId;
        private LowLevelProc _proc;      // giữ tham chiếu để GC không thu
        private volatile uint _tid;

        public KeyHook(Func<int, bool, bool> onKey)
        {
            _onKey = onKey;
            var t = new Thread(Loop) { IsBackground = true, Name = "PositionPlanner keys" };
            t.Start();
        }

        private void Loop()
        {
            _tid = GetCurrentThreadId();
            _proc = Proc;
            var hook = SetWindowsHookExW(WH_KEYBOARD_LL, _proc, GetModuleHandleW(IntPtr.Zero), 0);
            if (hook == IntPtr.Zero) return;
            try { while (GetMessageW(out _, IntPtr.Zero, 0, 0) > 0) { } }
            finally { UnhookWindowsHookEx(hook); }
        }

        private IntPtr Proc(int nCode, IntPtr wParam, IntPtr lParam)
        {
            try
            {
                if (nCode >= 0)
                {
                    int msg = (int)wParam;
                    var k = Marshal.PtrToStructure<KBDLLHOOKSTRUCT>(lParam);
                    if (msg == WM_KEYDOWN || msg == WM_SYSKEYDOWN)
                    {
                        if (_swallowed.Contains(k.vkCode)) return (IntPtr)1;          // giữ phím (lặp)
                        GetWindowThreadProcessId(GetForegroundWindow(), out uint pid);
                        if (pid == _pid)
                        {
                            bool ctrl = (GetAsyncKeyState(0x11) & 0x8000) != 0;
                            if (_onKey((int)k.vkCode, ctrl)) { _swallowed.Add(k.vkCode); return (IntPtr)1; }
                        }
                    }
                    else if ((msg == WM_KEYUP || msg == WM_SYSKEYUP) && _swallowed.Remove(k.vkCode)) return (IntPtr)1;
                }
            }
            catch { }
            return CallNextHookEx(IntPtr.Zero, nCode, wParam, lParam);
        }

        public void Dispose() { var id = _tid; if (id != 0) PostThreadMessageW(id, WM_QUIT, IntPtr.Zero, IntPtr.Zero); }
    }

    /// <summary>Lịch tin Forex Factory cho nền xám né trade: tải nền mỗi 60' (lỗi thì 10'), gộp vào file tích luỹ để tuần cũ vẫn có tin.
    /// Dùng chung mọi chart (static). Luồng vẽ chỉ đọc Snapshot, không bao giờ chờ mạng.</summary>
    internal static class PlannerNews
    {
        private const string Url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json";
        private static readonly HttpClient Http = new HttpClient { Timeout = TimeSpan.FromSeconds(20) };
        private static readonly object Gate = new();
        private static List<VlNews> _news;
        private static DateTime _next = DateTime.MinValue;
        private static bool _loading;
        private static string Dir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PositionPlanner");
        private static string HistFile => Path.Combine(Dir, "news_history.txt");

        public static List<VlNews> Snapshot() { lock (Gate) return _news; }

        public static void Refresh()
        {
            lock (Gate)
            {
                if (_news == null) _news = LoadDisk();
                if (_loading || DateTime.UtcNow < _next) return;
                _loading = true; _next = DateTime.UtcNow.AddMinutes(60);
            }
            Task.Run(async () =>
            {
                try
                {
                    var req = new HttpRequestMessage(HttpMethod.Get, Url);
                    req.Headers.TryAddWithoutValidation("User-Agent", "Mozilla/5.0");
                    var resp = await Http.SendAsync(req).ConfigureAwait(false);
                    string body = await resp.Content.ReadAsStringAsync().ConfigureAwait(false);
                    var fresh = resp.IsSuccessStatusCode ? VlAvoid.ParseFf(body) : null;
                    if (fresh == null || fresh.Count == 0) { lock (Gate) _next = DateTime.UtcNow.AddMinutes(10); return; }
                    List<VlNews> merged;
                    lock (Gate) { merged = VlAvoid.Merge(_news, fresh, DateTime.UtcNow); _news = merged; }
                    try { Directory.CreateDirectory(Dir); File.WriteAllText(HistFile, VlAvoid.Save(merged)); } catch { }
                }
                catch { lock (Gate) _next = DateTime.UtcNow.AddMinutes(10); }
                finally { lock (Gate) _loading = false; }
            });
        }

        // Khởi động: file tích luỹ + lịch tuần mà TPO Suite / Benzo Trader đã tải sẵn (nếu có).
        private static List<VlNews> LoadDisk()
        {
            var res = new List<VlNews>();
            try { if (File.Exists(HistFile)) res = VlAvoid.Load(File.ReadAllText(HistFile)); } catch { }
            foreach (var other in new[] { "TpoSuite", "BenzoTrader" })
                try
                {
                    var f = Path.Combine(Path.GetDirectoryName(Dir), other, "news_cache.json");
                    if (File.Exists(f)) res = VlAvoid.Merge(res, VlAvoid.ParseFf(File.ReadAllText(f)), DateTime.UtcNow);
                }
                catch { }
            return res;
        }
    }

    /// <summary>Gửi Telegram cho báo chạm zone. Token + chat id: file telegram.txt (nếu có) hoặc lấy từ workspace Optimus
    /// (ô "Token bot" / "Chat ID" đã điền ở SessionZones / OrderFlow Bubbles…). Đọc lại mỗi 10 phút. Khoá file chống gửi trùng nhiều chart.</summary>
    internal static class PlannerTele
    {
        private static readonly HttpClient Http = new HttpClient { Timeout = TimeSpan.FromSeconds(15) };
        private static readonly object Gate = new();
        private static (string token, string chat) _cred = ("", "");
        private static DateTime _credAt = DateTime.MinValue;
        private static string Dir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PositionPlanner");

        private static void Log(string msg)
        {
            try { Directory.CreateDirectory(Dir); File.AppendAllText(Path.Combine(Dir, "telegram_log.txt"), DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + msg + "\n"); } catch { }
        }

        private static (string token, string chat) Cred()
        {
            lock (Gate)
            {
                if ((DateTime.UtcNow - _credAt).TotalMinutes < 10) return _cred;
                _credAt = DateTime.UtcNow;
                try
                {
                    var f = Path.Combine(Dir, "telegram.txt");
                    if (File.Exists(f))
                    {
                        var ln = File.ReadAllLines(f);
                        if (ln.Length >= 2 && ln[0].Trim().Length > 0 && ln[1].Trim().Length > 0) return _cred = (ln[0].Trim(), ln[1].Trim());
                    }
                }
                catch { }
                try
                {
                    var xmls = new List<string>();
                    foreach (var ws in WorkspaceDirs())
                        if (Directory.Exists(ws)) foreach (var x in Directory.GetFiles(ws, "*.xml")) try { xmls.Add(File.ReadAllText(x)); } catch { }
                    _cred = VlTele.Extract(xmls);
                }
                catch { }
                return _cred;
            }
        }

        // ...\Settings\Scripts\Indicators\PositionPlanner\PositionPlanner.dll ⇒ ...\Settings\Workspaces; dự phòng C:\OptimusFLOW\Settings\Workspaces
        private static IEnumerable<string> WorkspaceDirs()
        {
            string loc = null;
            try { loc = typeof(PlannerTele).Assembly.Location; } catch { }
            if (!string.IsNullOrEmpty(loc))
            {
                var d = Path.GetDirectoryName(loc);
                for (int i = 0; i < 4 && d != null; i++)
                {
                    var w = Path.Combine(d, "Workspaces");
                    if (Directory.Exists(w)) { yield return w; break; }
                    d = Path.GetDirectoryName(d);
                }
            }
            yield return @"C:\OptimusFLOW\Settings\Workspaces";
        }

        // ---- gọi điện (CallMeBot): call.txt dòng 1 = @username; không có file ⇒ không gọi
        private static readonly HttpClient CallHttp = new HttpClient { Timeout = TimeSpan.FromSeconds(90) };
        private static readonly VlCallQueue Calls = new();
        private static bool _calling;

        private static string CallUser()
        {
            try { var f = Path.Combine(Dir, "call.txt"); return File.Exists(f) ? VlCall.ParseUser(File.ReadAllText(f)) : ""; } catch { return ""; }
        }

        private static void Call(string speech)
        {
            if (CallUser().Length == 0) return;
            lock (Calls)
            {
                Calls.Add(speech, DateTime.UtcNow);
                if (_calling) return;
                _calling = true;
            }
            Task.Run(CallLoop);
        }

        private static async Task CallLoop()
        {
            while (true)
            {
                string text; double wait;
                lock (Calls)
                {
                    text = Calls.Take(DateTime.UtcNow);
                    if (text == null && Calls.Count == 0) { _calling = false; return; }
                    wait = Calls.WaitSec(DateTime.UtcNow);
                }
                if (text == null) { await Task.Delay(TimeSpan.FromSeconds(Math.Max(1, wait))).ConfigureAwait(false); continue; }
                try
                {
                    string user = CallUser();
                    if (user.Length == 0) continue;
                    var asked = DateTime.UtcNow;
                    var r = VlCall.Classify(await CallHttp.GetStringAsync(VlCall.Url(user, text)).ConfigureAwait(false));
                    Log("GỌI " + (r == VlCallResult.Ok ? "đã nhận lệnh" : r == VlCallResult.TooSoon ? "bị từ chối (chưa đủ 65 giây), thử lại"
                        : r == VlCallResult.NotAuthorized ? "LỖI: chưa cấp quyền CallMeBot" : r == VlCallResult.Blocked ? "LỖI: Telegram đang chặn cuộc gọi từ bot" : "LỖI CallMeBot") + ": " + text);
                    if (r == VlCallResult.TooSoon) lock (Calls) Calls.Add(text, asked);
                }
                catch (Exception ex) { Log("GỌI LỖI: " + ex.Message); }
            }
        }

        public static void SendOnce(string key, string text, string speech)
        {
            var (token, chat) = Cred();
            bool noTele = token.Length == 0 || chat.Length == 0;
            if (noTele) Log("BỎ QUA tin nhắn (chưa có token / chat id): " + text.Replace("\n", " | "));
            if (noTele && CallUser().Length == 0) return;
            string lk;
            try
            {
                var d = Path.Combine(Dir, "telegram"); Directory.CreateDirectory(d);
                lk = Path.Combine(d, key + ".lock");
                using (new FileStream(lk, FileMode.CreateNew, FileAccess.Write)) { }
            }
            catch (IOException) { return; }                 // chart khác đã gửi
            catch (Exception ex) { Log("LỖI khoá: " + ex.Message); return; }
            Call(speech);
            if (noTele) return;
            var form = new FormUrlEncodedContent(new Dictionary<string, string> { ["chat_id"] = chat, ["text"] = text, ["disable_web_page_preview"] = "true" });
            string url = $"https://api.telegram.org/bot{token}/sendMessage";
            Task.Run(async () =>
            {
                try
                {
                    var resp = await Http.PostAsync(url, form).ConfigureAwait(false);
                    Log($"HTTP {(int)resp.StatusCode}: " + text.Replace("\n", " | "));
                    if (!resp.IsSuccessStatusCode) try { File.Delete(lk); } catch { }
                }
                catch (Exception ex) { Log("HTTP LỖI: " + ex.Message); try { File.Delete(lk); } catch { } }
            });
        }
    }

    public class PositionPlanner : Indicator
    {
        private readonly object _lk = new();
        private readonly VlEditor _ed = new();
        private IChart _chart;
        private KeyHook _keys;
        private volatile bool _hover;                 // chuột đang ở trên chart này → phím tắt thuộc về chart này
        private SynchronizationContext _ui;
        private string _file;
        private DateTime _fileStamp;      // lần ghi file đã biết (chart khác cùng mã ghi thì nạp lại)
        private bool _isNq;               // NQ / MNQ ⇒ tô nền xám giờ né trade
        private readonly VlZoneAlert _alert = new();   // báo chạm zone (Telegram)
        private volatile bool _editing;               // đang mở hộp nhập ghi chú ⇒ phím tắt không bắt phím
        private long _clickId = -1, _pendingEdit = -1;
        private int _clickX, _clickY;
        private DateTime _clickAt;
        private DateTime _reloadAt;
        private Rectangle _clip;
        private static readonly TimeZoneInfo NyTz = VlAvoid.NewYork();
        private static readonly StringFormat AvoidFmt = new StringFormat(StringFormatFlags.NoWrap) { Trimming = StringTrimming.EllipsisCharacter };
        private static readonly Color CAvoid = Color.FromArgb(42, 128, 128, 128), CAvoidText = Color.FromArgb(170, 110, 110, 110);

        private static readonly Color CTp = Color.FromArgb(0, 150, 120), CSl = Color.FromArgb(225, 40, 40), CHandle = Color.FromArgb(100, 100, 255), CShape = Color.FromArgb(110, 100, 255);

        public PositionPlanner() : base()
        {
            Name = "Position Planner";
            Description = "Công cụ vẽ lệnh Long/Short: SL, TP tính bằng điểm (1 điểm = 1,0 giá) và R:R. Bấm nút góc dưới-trái để vẽ, kéo 4 điểm để chỉnh, ✕ để xoá.";
            SeparateWindow = false;
        }

        protected override void OnInit()
        {
            lock (_lk)
            {
                _ed.Tick = Symbol?.TickSize > 0 ? Symbol.TickSize : 0.25;
                _isNq = VlAvoid.IsNq(Symbol?.Name);
                string sym = Symbol?.Name ?? "chart";
                foreach (var ch in Path.GetInvalidFileNameChars()) sym = sym.Replace(ch, '_');
                var dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PositionPlanner");
                _file = Path.Combine(dir, sym + ".txt");
                var old = Path.Combine(Path.GetDirectoryName(dir), "VeLenh", sym + ".txt");
                try { if (!File.Exists(_file) && File.Exists(old)) { Directory.CreateDirectory(dir); File.Copy(old, _file); } } catch { }
                ReloadIfChanged(true);
            }
        }

        // Giá live (từng tick): báo chạm zone. Nạp lại file (chart khác cùng mã vừa vẽ / sửa zone) tối đa 5 giây một lần.
        protected override void OnUpdate(UpdateArgs args)
        {
            try
            {
                if (args.Reason != UpdateReason.NewTick && args.Reason != UpdateReason.NewBar) return;
                if (Count < 1) return;
                double px = Close(0);
                List<VlZoneHit> hits;
                lock (_lk)
                {
                    if ((DateTime.UtcNow - _reloadAt).TotalSeconds >= 5) { _reloadAt = DateTime.UtcNow; ReloadIfChanged(); }
                    hits = _alert.Step(_ed.Shapes, px, DateTime.UtcNow);
                }
                if (hits.Count == 0) return;
                string sym = Symbol?.Name ?? "";
                foreach (var h in hits) PlannerTele.SendOnce(VlZoneAlert.Key(sym, h), VlZoneAlert.AlertText(sym, h.Zone, h.Side, VlFmt.Pts), VlCall.SpeechText(sym, h.Zone, h.Side, VlFmt.Pts));
                RequestRedraw();
            }
            catch { }
        }

        /// <summary>Hộp nhập ghi chú cho zone: chạy trên LUỒNG STA RIÊNG (không phụ thuộc luồng giao diện của Optimus), luôn nổi trên cùng.
        /// Enter = lưu, Esc = huỷ. Lỗi ghi vào planner_log.txt.</summary>
        private void EditZone(long id)
        {
            if (_editing) return;
            string cur;
            lock (_lk) { var z = _ed.Shapes.Find(q => q.Id == id && q.Kind == VlShapeKind.Zone); if (z == null) return; cur = z.Text ?? ""; }
            _editing = true;
            var th = new Thread(() =>
            {
                try
                {
                    string res = AskText(cur);
                    if (res != null) { lock (_lk) { if (_ed.SetText(id, res)) { _ed.Dirty = true; SaveIfDirty(); } } RequestRedraw(); }
                }
                catch (Exception ex) { PlannerLog("LỖI hộp ghi chú: " + ex); }
                finally { _editing = false; }
            }) { IsBackground = true, Name = "PositionPlanner note" };
            th.SetApartmentState(ApartmentState.STA);
            th.Start();
        }

        private static string AskText(string cur)
        {
            using var f = new System.Windows.Forms.Form
            {
                Text = "Ghi chú zone (vd HVN tuần + VWAP)", FormBorderStyle = System.Windows.Forms.FormBorderStyle.FixedToolWindow,
                StartPosition = System.Windows.Forms.FormStartPosition.Manual, TopMost = true, ShowInTaskbar = false,
                ClientSize = new Size(360, 64), MinimizeBox = false, MaximizeBox = false
            };
            var tb = new System.Windows.Forms.TextBox { Left = 8, Top = 8, Width = 344, Text = cur, Font = new Font("Segoe UI", 10f) };
            var ok = new System.Windows.Forms.Button { Text = "Lưu", Left = 196, Top = 36, Width = 76, DialogResult = System.Windows.Forms.DialogResult.OK };
            var no = new System.Windows.Forms.Button { Text = "Huỷ", Left = 276, Top = 36, Width = 76, DialogResult = System.Windows.Forms.DialogResult.Cancel };
            f.Controls.Add(tb); f.Controls.Add(ok); f.Controls.Add(no);
            f.AcceptButton = ok; f.CancelButton = no;
            var c = System.Windows.Forms.Cursor.Position;
            f.Location = new Point(Math.Max(0, c.X - 180), Math.Max(0, c.Y - 90));
            f.Shown += (_, _) => { f.Activate(); tb.Focus(); tb.SelectAll(); };
            return f.ShowDialog() == System.Windows.Forms.DialogResult.OK ? tb.Text : null;
        }

        private static void PlannerLog(string msg)
        {
            try
            {
                var d = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PositionPlanner");
                Directory.CreateDirectory(d);
                File.AppendAllText(Path.Combine(d, "planner_log.txt"), DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + msg + "\n");
            }
            catch { }
        }

        protected override void OnClear() => Detach();
        public override void Dispose() { Detach(); base.Dispose(); }

        private void Attach()
        {
            var ch = CurrentChart;
            if (ch == null || ReferenceEquals(ch, _chart)) return;
            Detach();
            _chart = ch;
            _ui = SynchronizationContext.Current;
            ch.MouseDown += OnDown; ch.MouseMove += OnMove; ch.MouseUp += OnUp;
            ch.MouseEnter += OnEnter; ch.MouseLeave += OnLeave;
            try { _keys = new KeyHook(OnKey); } catch { _keys = null; }
        }
        private void Detach()
        {
            var ch = _chart; _chart = null; _hover = false;
            try { _keys?.Dispose(); } catch { }
            _keys = null;
            if (ch != null) try { ch.MouseDown -= OnDown; ch.MouseMove -= OnMove; ch.MouseUp -= OnUp; ch.MouseEnter -= OnEnter; ch.MouseLeave -= OnLeave; } catch { }
        }

        private void OnEnter(object sender, ChartMouseNativeEventArgs e) => _hover = true;
        private void OnLeave(object sender, ChartMouseNativeEventArgs e) => _hover = false;

        /// <summary>Esc / Delete / Ctrl+Z như TradingView. Chỉ khi chuột đang ở trên chart này và công cụ có việc để làm,
        /// nếu không thì để phím đi tiếp cho Optimus.</summary>
        private bool OnKey(int vk, bool ctrl)
        {
            if (!_hover || _editing) return false;
            if (vk == 0x0D)                                     // Enter khi đang chọn zone: mở hộp ghi chú
            {
                long zid = -1;
                if (Monitor.TryEnter(_lk, 50)) try { zid = _ed.SelectedZone?.Id ?? -1; } finally { Monitor.Exit(_lk); }
                if (zid < 0) return false;
                EditZone(zid);
                return true;
            }
            VlKey k;
            if (vk == 0x1B) k = VlKey.Esc;
            else if (vk == 0x2E) k = VlKey.Delete;
            else if (vk == 0x5A && ctrl) k = VlKey.Undo;
            else return false;
            bool used;
            if (!Monitor.TryEnter(_lk, 50)) return false;      // không giữ phím lâu (hook toàn cục)
            try { used = _ed.Key(k); if (used) SaveIfDirty(); }
            finally { Monitor.Exit(_lk); }
            if (used) RequestRedraw();
            return used;
        }

        private void RequestRedraw()
        {
            var ch = _chart; if (ch == null) return;
            void Do(object _) { try { ch.RedrawBuffer(); } catch { } }
            if (_ui != null) _ui.Post(Do, null); else Do(null);
        }

        private void SaveIfDirty()
        {
            if (!_ed.Dirty || _file == null || _ed.Mode == VlMode.Drag) return;
            _ed.Dirty = false;
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(_file));
                File.WriteAllText(_file, VlFmt.Save(_ed.Items, _ed.Shapes));
                _fileStamp = File.GetLastWriteTimeUtc(_file);
            }
            catch { }
        }

        /// <summary>Nạp lại file khi chart khác cùng mã đã ghi (tránh ghi đè mất lệnh). Chỉ khi đang rảnh, không có thay đổi chưa lưu.</summary>
        private void ReloadIfChanged(bool force = false)
        {
            if (_file == null || (!force && (_ed.Mode != VlMode.Idle || _ed.Dirty))) return;
            try
            {
                if (!File.Exists(_file)) return;
                var st = File.GetLastWriteTimeUtc(_file);
                if (!force && st == _fileStamp) return;
                var txt = File.ReadAllText(_file);
                _ed.SetItems(VlFmt.Load(txt), VlFmt.LoadShapes(txt));
                _fileStamp = st;
            }
            catch { }
        }

        private QwMap MakeMap()
        {
            var ch = CurrentChart;
            if (ch?.MainWindow == null || HistoricalData == null || Count < 2) return null;
            DateTime t0 = Time(0), t1 = Time(1);
            var bar = t0 - t1;
            for (int k = 1; k < Math.Min(Count - 1, 6); k++) { var d = Time(k) - Time(k + 1); if (d.Ticks > 0 && d < bar) bar = d; }
            var conv = ch.MainWindow.CoordinatesConverter;
            float px = (float)(conv.GetChartX(t0) - conv.GetChartX(t1));
            if (px <= 0.5f) px = Math.Max(1, ch.BarsWidth);
            return new QwMap(conv, t0, bar, px, Close(0), ch.BarsWidth);
        }

        private void OnDown(object sender, ChartMouseNativeEventArgs e)
        {
            try
            {
                if (e.Window == null || !e.Window.IsMainWindow) return;
                var m = MakeMap(); if (m == null) return;
                bool used, cap;
                lock (_lk)
                {
                    ReloadIfChanged(); used = _ed.Down(e.X, e.Y, e.Button == NativeMouseButtons.Left, m, out cap); SaveIfDirty();
                    // bấm đúp vào zone (2 lần bấm trái trong cùng zone — kể cả phần kéo dài — trong 500 ms, lệch ≤ 6 px) ⇒ mở hộp ghi chú
                    long zid = e.Button == NativeMouseButtons.Left && _ed.Mode != VlMode.PlaceEntry && _ed.Mode != VlMode.PlaceSl ? _ed.ZoneAt(e.X, e.Y, m) : -1;
                    var now = DateTime.UtcNow;
                    if (zid >= 0 && zid == _clickId && (now - _clickAt).TotalMilliseconds <= 500 && Math.Abs(e.X - _clickX) <= 6 && Math.Abs(e.Y - _clickY) <= 6)
                    {
                        _pendingEdit = zid; _clickId = -1; _ed.SelectedId = zid;
                        if (!used) { used = true; cap = false; }
                    }
                    else { _clickId = zid; _clickAt = now; _clickX = e.X; _clickY = e.Y; }
                }
                long pe; lock (_lk) { pe = _pendingEdit; _pendingEdit = -1; }
                if (pe >= 0) { lock (_lk) { if (_ed.Mode == VlMode.Drag) _ed.Up(); } EditZone(pe); e.Handled = true; e.NeedRedraw = true; return; }
                bool rd; lock (_lk) { rd = _ed.Redraw; _ed.Redraw = false; }
                if (rd) e.NeedRedraw = true;
                if (!used) return;
                e.Handled = true; e.NeedRedraw = true;
                if (cap) e.NeedMouseCapture = true;
            }
            catch { }
        }

        private void OnMove(object sender, ChartMouseNativeEventArgs e)
        {
            try
            {
                var m = MakeMap(); if (m == null) return;
                (bool handled, bool redraw) r;
                lock (_lk)
                {
                    // ngoài cửa sổ chính chỉ xử lý khi đang kéo/đặt lệnh (hover thì bỏ qua)
                    _hover = true;
                    if ((e.Window == null || !e.Window.IsMainWindow) && _ed.Mode == VlMode.Idle) return;
                    r = _ed.Move(e.X, e.Y, m);
                }
                if (r.handled) e.Handled = true;
                if (r.redraw) e.NeedRedraw = true;
            }
            catch { }
        }

        private void OnUp(object sender, ChartMouseNativeEventArgs e)
        {
            try
            {
                bool used;
                lock (_lk) { used = _ed.Up(); SaveIfDirty(); }
                if (used) { e.Handled = true; e.NeedRedraw = true; }
            }
            catch { }
        }

        // ------------------------------------------------------------------ vẽ
        public override void OnPaintChart(PaintChartEventArgs args)
        {
            base.OnPaintChart(args);
            try
            {
                if (CurrentChart == null) return;
                var win = CurrentChart.Windows[args.WindowIndex];
                if (!win.IsMainWindow) return;
                Attach();
                var m = MakeMap(); if (m == null) return;
                var gr = args.Graphics; var clip = win.ClientRectangle; _clip = clip;
                using var prev = gr.Clip;
                gr.SetClip(clip);
                try
                {
                    if (_isNq) DrawAvoid(gr, m, clip);
                    gr.SmoothingMode = SmoothingMode.AntiAlias;
                    using var fLbl = new Font("Segoe UI", 11f, FontStyle.Bold);
                    using var fBtn = new Font("Segoe UI", 8f, FontStyle.Bold);
                    lock (_lk)
                    {
                        _ed.RightEdge = clip.Right;
                        // lệnh đang chọn vẽ sau cùng (nằm trên) — khớp thứ tự bắt chuột
                        VlPos selP = null; VlShape selS = null;
                        foreach (var p in _ed.Items) { if (p.Id == _ed.SelectedId) { selP = p; continue; } DrawPos(gr, m, p, fLbl, false, BarsFor(p)); }
                        foreach (var sh in _ed.Shapes) { if (sh.Id == _ed.SelectedId) { selS = sh; continue; } DrawShape(gr, m, sh, false); }
                        if (selP != null) DrawPos(gr, m, selP, fLbl, false, BarsFor(selP));
                        if (selS != null) DrawShape(gr, m, selS, false);
                        if (_ed.Draft != null) DrawPos(gr, m, _ed.Draft, fLbl, true, null);
                        if (_ed.DraftShape != null) DrawShape(gr, m, _ed.DraftShape, true);
                        _ed.LayoutButtons(clip.Right - 8 - VlEditor.ButtonsWidth, clip.Top + 8);
                        DrawButtons(gr, fBtn);
                    }
                }
                finally { gr.Clip = prev; }
            }
            catch { }
        }

        /// <summary>Nền xám giờ né trade: phủ hết chiều cao cửa sổ chính, từ mép trái nến đầu tới mép phải nến cuối giao khoảng né
        /// (gồm cả phần tương lai bên phải nến cuối). Nhãn nhỏ ở đáy, chỉ khi đủ chỗ.</summary>
        private void DrawAvoid(Graphics gr, QwMap m, Rectangle clip)
        {
            PlannerNews.Refresh();
            var bar = m.Bar;
            DateTime tL = m.Time(clip.Left) - bar, tR = m.Time(clip.Right) + bar;
            var opens = new List<DateTime>();
            for (int i = 0; i < Count && i < 40000; i++) { var t = Time(i); if (t < tL) break; opens.Add(t); }
            opens.Reverse();
            if (Count > 0) { var t = Time(0); for (int k = 0; k < 5000 && (t = t + bar) <= tR; k++) opens.Add(t); }
            var spans = VlAvoid.Spans(opens, bar, VlAvoid.Windows(tL, tR, PlannerNews.Snapshot(), NyTz));
            if (spans.Count == 0) return;
            float half = m.Slot / 2f;
            using var b = new SolidBrush(CAvoid);
            using var tb = new SolidBrush(CAvoidText);
            using var f = new Font("Segoe UI", 8f);
            foreach (var sp in spans)
            {
                float x0 = m.X(sp.First) - half, x1 = m.X(sp.Last) + half;
                if (x1 < clip.Left || x0 > clip.Right) continue;
                gr.FillRectangle(b, x0, clip.Top, Math.Max(1, x1 - x0), clip.Height);
                // mỗi thành phần một dòng, xếp từ đáy lên; dòng dài hơn dải thì cắt "…" (dải quá hẹp cho chữ "Tin" thì thôi nhãn)
                float w = x1 - x0 - 4;
                if (w < gr.MeasureString("Tin…", f).Width) continue;
                var lines = VlAvoid.LabelLines(sp.Label);
                float lh = f.GetHeight(gr) + 1, y = clip.Bottom - 4 - lh * lines.Count;
                foreach (var ln in lines) { gr.DrawString(ln, f, tb, new RectangleF(x0 + 2, y, w, lh), AvoidFmt); y += lh; }
            }
        }

        private void DrawPos(Graphics gr, IVlMap m, VlPos p, Font f, bool draft, List<VlBar> bars)
        {
            var g = VlEditor.Geo(p, m);
            float w = Math.Max(2, g.X1 - g.X0);
            using (var b = new SolidBrush(Color.FromArgb(55, CTp))) gr.FillRectangle(b, g.X0, Math.Min(g.YE, g.YTp), w, Math.Abs(g.YTp - g.YE));
            using (var b = new SolidBrush(Color.FromArgb(55, CSl))) gr.FillRectangle(b, g.X0, Math.Min(g.YE, g.YSl), w, Math.Abs(g.YSl - g.YE));
            using (var pe = new Pen(Color.FromArgb(200, CTp), 1.5f)) gr.DrawLine(pe, g.X0, g.YTp, g.X1, g.YTp);
            using (var pe = new Pen(Color.FromArgb(200, CSl), 1.5f)) gr.DrawLine(pe, g.X0, g.YSl, g.X1, g.YSl);
            using (var pe = new Pen(Color.FromArgb(220, 120, 120, 120), 1.5f)) gr.DrawLine(pe, g.X0, g.YE, g.X1, g.YE);

            if (bars != null)
            {
                var path = VlTrack.Run(p, bars);
                if (path.Ok)
                {
                    // như TradingView: bắt đầu từ nến đầu tiên chạm giá vào, tới nến chạm SL/TP hoặc nến cuối
                    float xs = Math.Max(g.X0, Math.Min(m.X(path.StartT), g.X1));
                    float xe = Math.Max(xs, Math.Min(m.X(path.EndT), g.X1)), ye = m.Y(path.EndPrice);
                    int ps = path.Side(p);
                    if (ps != 0)
                    {
                        using var bf = new SolidBrush(Color.FromArgb(90, ps > 0 ? CTp : CSl));
                        gr.FillRectangle(bf, xs, Math.Min(g.YE, ye), Math.Max(1, xe - xs), Math.Abs(ye - g.YE));
                    }
                    using var pe = new Pen(Color.FromArgb(200, 110, 110, 120), 1.5f) { DashStyle = DashStyle.Dash };
                    gr.DrawLine(pe, xs, g.YE, xe, ye);
                }
            }

            bool sel = !draft && _ed.SelectedId == p.Id;
            if (!draft && !_ed.ShowLabels(p)) return;
            float cx = g.X0 + w / 2f;
            bool tpUp = g.YTp < g.YE;
            Label(gr, f, VlFmt.TpText(p), CTp, cx, tpUp ? g.YTp - 4 : g.YTp + 4, tpUp);
            Label(gr, f, VlFmt.SlText(p), CSl, cx, tpUp ? g.YSl + 4 : g.YSl - 4, !tpUp);
            // R:R giữa đường giá vào; khoảng TP/SL quá hẹp (đè nhãn) thì dời ra bên phải hộp
            var rr = VlFmt.RrText(p);
            float rrX = cx;
            if (Math.Min(Math.Abs(g.YTp - g.YE), Math.Abs(g.YSl - g.YE)) < 14) rrX = g.X1 + 24 + gr.MeasureString(rr, f).Width / 2f + 5;
            Label(gr, f, rr, Color.FromArgb(235, 45, 45, 55), rrX, g.YE, null);

            if (!sel) return;
            bool hov = _ed.HoverId == p.Id;
            DrawLock(gr, g.Lock, p.Locked, hov && _ed.HoverPart == VlPart.Lock);
            if (p.Locked) return;
            Handle(gr, g.HTp, hov && _ed.HoverPart == VlPart.Tp);
            Handle(gr, g.HSl, hov && _ed.HoverPart == VlPart.Sl);
            Handle(gr, g.HEntry, hov && _ed.HoverPart == VlPart.Entry);
            Handle(gr, g.HRight, hov && _ed.HoverPart == VlPart.Right);
            var c = g.Close;
            using (var b = new SolidBrush(Color.FromArgb(hov && _ed.HoverPart == VlPart.Close ? 230 : 150, 60, 60, 70))) gr.FillRectangle(b, c);
            using (var pe = new Pen(Color.White, 1.6f))
            {
                gr.DrawLine(pe, c.X + 4, c.Y + 4, c.Right - 4, c.Bottom - 4);
                gr.DrawLine(pe, c.Right - 4, c.Y + 4, c.X + 4, c.Bottom - 4);
            }
        }

        /// <summary>Arrow: đường nối các khớp, mũi tên đặc ở điểm cuối. Range: hộp nét đứt, không nền.
        /// Khớp/góc hiện khi đang vẽ, đang chọn hoặc rê chuột lên; ✕ khi đang chọn.</summary>
        private void DrawShape(Graphics gr, IVlMap m, VlShape s, bool draft)
        {
            if (s.Pts.Count < 2) return;
            var pts = new PointF[s.Pts.Count];
            for (int i = 0; i < pts.Length; i++) pts[i] = VlEditor.Px(s.Pts[i], m);
            bool sel = !draft && _ed.SelectedId == s.Id, hov = !draft && _ed.HoverId == s.Id;
            float wdt = sel || hov ? 2f : 1.6f;
            if (s.Kind == VlShapeKind.Arrow)
            {
                using (var pe = new Pen(Color.FromArgb(235, CShape), wdt) { LineJoin = LineJoin.Round }) gr.DrawLines(pe, pts);
                // mũi tên theo hướng đoạn cuối (bỏ qua đoạn dài 0 px)
                var tip = pts[pts.Length - 1];
                int k = pts.Length - 2;
                while (k >= 0 && Math.Abs(pts[k].X - tip.X) + Math.Abs(pts[k].Y - tip.Y) < 1f) k--;
                if (k >= 0)
                {
                    float dx = tip.X - pts[k].X, dy = tip.Y - pts[k].Y, len = (float)Math.Sqrt(dx * dx + dy * dy);
                    float ux = dx / len, uy = dy / len, L = 13f, W = 5.5f;
                    var head = new[] { tip, new PointF(tip.X - ux * L - uy * W, tip.Y - uy * L + ux * W), new PointF(tip.X - ux * L + uy * W, tip.Y - uy * L - ux * W) };
                    using var b = new SolidBrush(Color.FromArgb(235, CShape));
                    gr.FillPolygon(b, head);
                }
            }
            else
            {
                float x0 = Math.Min(pts[0].X, pts[1].X), x1 = Math.Max(pts[0].X, pts[1].X), y0 = Math.Min(pts[0].Y, pts[1].Y), y1 = Math.Max(pts[0].Y, pts[1].Y);
                if (s.Kind == VlShapeKind.Measure) DrawMeasure(gr, m, s, pts[0], pts[1], wdt);
                else if (s.Kind == VlShapeKind.Zone)
                {
                    // zone: nền + viền từ mép trái tới hết chart (extend right); cạnh trái đóng, không có cạnh phải
                    float xr = Math.Max(x1, _ed.RightEdge < float.MaxValue ? _ed.RightEdge : x1);
                    using (var b = new SolidBrush(Color.FromArgb(55, CShape))) gr.FillRectangle(b, x0, y0, Math.Max(1, xr - x0), Math.Max(1, y1 - y0));
                    using var pe = new Pen(Color.FromArgb(235, CShape), wdt);
                    gr.DrawLine(pe, x0, y0, xr, y0); gr.DrawLine(pe, x0, y1, xr, y1); gr.DrawLine(pe, x0, y0, x0, y1);
                }
                else
                {
                    using var pe = new Pen(Color.FromArgb(235, CShape), wdt) { DashStyle = DashStyle.Dash };
                    gr.DrawRectangle(pe, x0, y0, Math.Max(1, x1 - x0), Math.Max(1, y1 - y0));
                }
            }
            if (s.Kind == VlShapeKind.Zone && !draft) DrawZoneLabel(gr, s, pts[0], pts[1]);
            if (sel) DrawLock(gr, VlEditor.ShapeLock(s, m), s.Locked, hov && _ed.HoverPart == VlPart.Lock);
            if (!draft && !_ed.ShowHandles(s)) return;
            for (int i = 0; i < s.HandleCount; i++)
                Handle(gr, VlEditor.Px(s.Handle(i), m), hov && _ed.HoverPart == VlPart.Point && _ed.HoverPt == i);
            if (!sel) return;
            var c = VlEditor.ShapeClose(s, m);
            using (var b = new SolidBrush(Color.FromArgb(hov && _ed.HoverPart == VlPart.Close ? 230 : 150, 60, 60, 70))) gr.FillRectangle(b, c);
            using (var pe = new Pen(Color.White, 1.6f))
            {
                gr.DrawLine(pe, c.X + 4, c.Y + 4, c.Right - 4, c.Bottom - 4);
                gr.DrawLine(pe, c.Right - 4, c.Y + 4, c.X + 4, c.Bottom - 4);
            }
        }

        /// <summary>Nhãn zone "Canh mua / Canh bán · ghi chú": ở mép trái PHẦN ZONE ĐANG THẤY (cuộn chart thì chữ đi theo),
        /// giữa chiều cao phần thấy được; zone ra khỏi màn hình thì không vẽ.</summary>
        private void DrawZoneLabel(Graphics gr, VlShape s, PointF a, PointF b)
        {
            var clip = _clip;
            float x0 = Math.Min(a.X, b.X), y0 = Math.Min(a.Y, b.Y), y1 = Math.Max(a.Y, b.Y);
            float vt = Math.Max(y0, clip.Top), vb = Math.Min(y1, clip.Bottom);
            if (vb < vt || x0 > clip.Right - 20) return;
            int side = _alert.SideOf(s);
            if (side == 0 && Count > 0) side = VlZoneAlert.SideNow(s.Lo, s.Hi, Close(0));
            string pre = VlZoneAlert.SideText(side), txt = (s.Text ?? "").Replace("\n", " · ").Trim();
            if (pre.Length == 0 && txt.Length == 0) return;
            using var f = new Font("Segoe UI", 9f, FontStyle.Bold);
            float h = f.GetHeight(gr), x = Math.Max(x0, clip.Left) + 6, y = (vt + vb) / 2 - h / 2;
            if (pre.Length > 0)
            {
                using var bp = new SolidBrush(side > 0 ? CTp : CSl);
                string p2 = txt.Length > 0 ? pre + " · " : pre;
                gr.DrawString(p2, f, bp, x, y);
                x += gr.MeasureString(p2, f).Width - 4;
            }
            if (txt.Length > 0) { using var bt = new SolidBrush(Color.FromArgb(240, CShape)); gr.DrawString(txt, f, bt, x, y); }
        }

        /// <summary>Thước đo: hộp nền xanh (đi lên) / đỏ (đi xuống) từ điểm đầu tới điểm cuối, mũi tên dọc + ngang ở giữa hộp,
        /// nhãn khoảng giá đặt ngay cạnh điểm cuối (trên hộp nếu đi lên, dưới hộp nếu đi xuống).</summary>
        private void DrawMeasure(Graphics gr, IVlMap m, VlShape s, PointF a, PointF b, float wdt)
        {
            bool up = s.Pts[1].P >= s.Pts[0].P;
            var col = up ? Color.FromArgb(41, 98, 255) : Color.FromArgb(225, 40, 40);
            float x0 = Math.Min(a.X, b.X), x1 = Math.Max(a.X, b.X), y0 = Math.Min(a.Y, b.Y), y1 = Math.Max(a.Y, b.Y);
            using (var br = new SolidBrush(Color.FromArgb(45, col))) gr.FillRectangle(br, x0, y0, Math.Max(1, x1 - x0), Math.Max(1, y1 - y0));
            using (var pe = new Pen(Color.FromArgb(235, col), wdt) { CustomEndCap = new AdjustableArrowCap(4, 5) })
            {
                float mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
                if (Math.Abs(b.Y - a.Y) > 8) gr.DrawLine(pe, mx, a.Y, mx, b.Y);
                if (Math.Abs(b.X - a.X) > 8) gr.DrawLine(pe, a.X, my, b.X, my);
            }
            string l1 = VlFmt.MeasureText(s);
            using var f = new Font("Segoe UI", 9f, FontStyle.Bold);
            var s1 = gr.MeasureString(l1, f);
            float w = s1.Width + 10, h = s1.Height + 4;
            float lx = (x0 + x1) / 2 - w / 2, ly = up ? y0 - h - 6 : y1 + 6;
            using (var br = new SolidBrush(Color.FromArgb(230, col))) gr.FillRectangle(br, lx, ly, w, h);
            using var tb = new SolidBrush(Color.White);
            gr.DrawString(l1, f, tb, lx + 5, ly + 2);
        }

        /// <summary>Nến (tăng dần) trong khoảng T0..T1 của lệnh. Tìm nhị phân theo thời gian (Time(k) giảm dần theo k) nên không duyệt cả lịch sử.</summary>
        private List<VlBar> BarsFor(VlPos p)
        {
            var list = new List<VlBar>();
            int n = Count; if (n < 1) return list;
            int kNew = FirstAtOrBefore(p.T1, n);           // nến mới nhất có T ≤ T1
            if (kNew >= n) return list;
            for (int k = kNew; k < n; k++)
            {
                var t = Time(k);
                if (t < p.T0) break;
                list.Add(new VlBar(t, High(k), Low(k), Close(k)));
            }
            list.Reverse();
            return list;
        }

        private int FirstAtOrBefore(DateTime t, int n)
        {
            int lo = 0, hi = n;                            // tìm k nhỏ nhất có Time(k) ≤ t
            while (lo < hi) { int mid = (lo + hi) / 2; if (Time(mid) <= t) hi = mid; else lo = mid + 1; }
            return lo;
        }

        /// <summary>Nhãn nền đặc, chữ trắng, căn giữa theo cx. above: true = nằm trên y, false = dưới y, null = giữa y.</summary>
        private static void Label(Graphics gr, Font f, string text, Color bg, float cx, float y, bool? above)
        {
            var sz = gr.MeasureString(text, f);
            float w = sz.Width + 10, h = sz.Height + 4;
            float top = above == true ? y - h : above == false ? y : y - h / 2f;
            var r = new RectangleF(cx - w / 2f, top, w, h);
            using (var b = new SolidBrush(bg)) gr.FillRectangle(b, r);
            using (var tb = new SolidBrush(Color.White)) gr.DrawString(text, f, tb, r.X + 5, r.Y + 2);
        }

        /// <summary>Nút ổ khoá 14×14: đã khoá = nền vàng cam, quai đóng; chưa khoá = nền xám, quai mở.</summary>
        private static void DrawLock(Graphics gr, RectangleF c, bool locked, bool hover)
        {
            var bg = locked ? Color.FromArgb(hover ? 255 : 230, 215, 140, 20) : Color.FromArgb(hover ? 230 : 150, 60, 60, 70);
            using (var b = new SolidBrush(bg)) gr.FillRectangle(b, c);
            using var w = new SolidBrush(Color.White);
            gr.FillRectangle(w, c.X + 3.5f, c.Y + 6.5f, 7f, 5f);                      // thân khoá
            using var pe = new Pen(Color.White, 1.4f);
            if (locked) gr.DrawArc(pe, c.X + 4.5f, c.Y + 2.5f, 5f, 7f, 180, 180);      // quai đóng
            else { gr.DrawArc(pe, c.X + 6.5f, c.Y + 1.5f, 5f, 7f, 180, 180); }          // quai mở (lệch phải)
        }

        private static void Handle(Graphics gr, PointF h, bool hover)
        {
            float r = hover ? VlEditor.HandleR + 2 : VlEditor.HandleR;
            using var b = new SolidBrush(CHandle);
            gr.FillEllipse(b, h.X - r, h.Y - r, 2 * r, 2 * r);
            if (hover) using (var pe = new Pen(Color.White, 1.5f)) gr.DrawEllipse(pe, h.X - r, h.Y - r, 2 * r, 2 * r);
        }

        private void DrawButtons(Graphics gr, Font f)
        {
            foreach (var bt in _ed.Buttons)
            {
                bool on = _ed.ButtonOn(bt.Key);
                if (bt.Key == "clearlk")
                {
                    // ô đánh dấu "Cả khoá" (cạnh Xoá hết): bật = Xoá hết xoá luôn cái đã khoá
                    using (var b = new SolidBrush(Color.FromArgb(on ? 235 : 150, on ? Color.FromArgb(190, 60, 60) : Color.FromArgb(70, 70, 80)))) gr.FillRectangle(b, bt.Box);
                    var cb = new RectangleF(bt.Box.X + 5, bt.Box.Y + (bt.Box.Height - 10) / 2f, 10, 10);
                    using (var pw = new Pen(Color.White, 1.2f))
                    {
                        gr.DrawRectangle(pw, cb.X, cb.Y, cb.Width, cb.Height);
                        if (on) { gr.DrawLine(pw, cb.X + 2, cb.Y + 5, cb.X + 4.5f, cb.Y + 8); gr.DrawLine(pw, cb.X + 4.5f, cb.Y + 8, cb.X + 8.5f, cb.Y + 2); }
                    }
                    var ts = gr.MeasureString(bt.Text, f);
                    using (var tb2 = new SolidBrush(Color.White)) gr.DrawString(bt.Text, f, tb2, cb.Right + 3, bt.Box.Y + (bt.Box.Height - ts.Height) / 2f);
                    continue;
                }
                Color bg = bt.Key == "long" ? CTp : bt.Key == "short" ? CSl : bt.Key == "arrow" || bt.Key == "range" || bt.Key == "zone" ? CShape : Color.FromArgb(70, 70, 80);
                using (var b = new SolidBrush(Color.FromArgb(on ? 255 : 190, bg))) gr.FillRectangle(b, bt.Box);
                if (on) using (var pe = new Pen(Color.White, 1.5f)) gr.DrawRectangle(pe, bt.Box.X, bt.Box.Y, bt.Box.Width, bt.Box.Height);
                var sz = gr.MeasureString(bt.Text, f);
                using var tb = new SolidBrush(Color.White);
                gr.DrawString(bt.Text, f, tb, bt.Box.X + (bt.Box.Width - sz.Width) / 2f, bt.Box.Y + (bt.Box.Height - sz.Height) / 2f);
            }
            var hint = _ed.Hint;
            if (hint == null || _ed.Buttons.Count == 0) return;
            // gợi ý nằm ngay dưới thanh nút, căn sát mép phải
            var last = _ed.Buttons[_ed.Buttons.Count - 1].Box;
            var hs = gr.MeasureString(hint, f);
            var r = new RectangleF(last.Right - hs.Width - 10, last.Bottom + 4, hs.Width + 10, last.Height);
            using (var b = new SolidBrush(Color.FromArgb(220, 30, 30, 38))) gr.FillRectangle(b, r);
            using (var tb = new SolidBrush(Color.FromArgb(255, 230, 200)))
                gr.DrawString(hint, f, tb, r.X + 5, r.Y + (r.Height - hs.Height) / 2f);
        }
    }
}
