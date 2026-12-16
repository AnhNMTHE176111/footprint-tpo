// ============================================================================
//  ZoneCall — gọi điện khi giá chạm vùng, dùng chung cho Position Planner và SessionZones
// ============================================================================
//  Cấu hình: %LOCALAPPDATA%\PositionPlanner\call.txt, dòng 1 = @username Telegram; xoá file = tắt gọi cả hai indicator.
//  Mỗi indicator là một DLL riêng ⇒ giờ gọi gần nhất nằm ở file call_last.txt (VlCallGate) để hai bên không gọi đè nhau.
//  ĐƯỢC CONCAT vào đầu mỗi indicator khi build → mọi `using` nằm BÊN TRONG namespace.
// ============================================================================
namespace ZoneCallNs
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.IO;
    using System.Net.Http;
    using System.Threading.Tasks;

    // ========================================================================
    //  GỌI ĐIỆN QUA TELEGRAM (CallMeBot, dịch vụ ngoài Telegram): giá chạm zone ⇒ vừa nhắn tin vừa gọi, giọng máy đọc nội dung.
    //  CallMeBot từ chối 2 cuộc cho cùng một người trong 65 giây ⇒ xếp hàng: các lần chạm trong lúc chờ gộp vào cuộc sau,
    //  lần chạm đã quá MaxAgeSec thì bỏ (tin nhắn vẫn có).
    // ========================================================================
    public enum VlCallResult { Ok, TooSoon, NotAuthorized, Blocked, Error }

    public static class VlCall
    {
        public const int GapSec = 70, MaxAgeSec = 180, MaxJoin = 3;

        /// <summary>Dòng đầu của call.txt: @username hoặc số điện thoại (+84…). Rỗng / sai dạng ⇒ "" = không gọi.</summary>
        public static string ParseUser(string fileText)
        {
            string u = (fileText ?? "").TrimStart('\uFEFF').Split('\n')[0].Trim();
            if (System.Text.RegularExpressions.Regex.IsMatch(u, @"^\+\d{8,15}$")) return u;
            if (System.Text.RegularExpressions.Regex.IsMatch(u, @"^@?[A-Za-z][A-Za-z0-9_]{3,31}$")) return u[0] == '@' ? u : "@" + u;
            return "";
        }

        /// <summary>"/NQZ26:XCME" → "NQ": bỏ sàn và mã tháng để máy đọc gọn.</summary>
        public static string SpeakSym(string sym)
        {
            string x = (sym ?? "").TrimStart('/').Split(':')[0].Trim();
            var m = System.Text.RegularExpressions.Regex.Match(x, @"^([A-Z0-9]{1,4}?)[FGHJKMNQUVXZ]\d{1,2}$");
            return m.Success ? m.Groups[1].Value : x;
        }

        public static string Url(string user, string text) =>
            "https://api.callmebot.com/start.php?user=" + Uri.EscapeDataString(user) + "&text=" + Uri.EscapeDataString(text) + "&lang=vi-VN-Standard-A&rpt=2";

        /// <summary>CallMeBot luôn trả HTTP 200, lỗi nằm trong nội dung trang.</summary>
        public static VlCallResult Classify(string body)
        {
            bool Has(string k) => (body ?? "").IndexOf(k, StringComparison.OrdinalIgnoreCase) >= 0;
            if (Has("within 65 seconds") || Has("Two calls to the same user")) return VlCallResult.TooSoon;
            if (Has("not authorized") || Has("is not received")) return VlCallResult.NotAuthorized;
            if (Has("Calls are not allowed")) return VlCallResult.Blocked;
            if (Has("error") || Has("went wrong")) return VlCallResult.Error;
            return Has("call queued") || Has("has been queued") || Has("Starting Telegram Audio Call") ? VlCallResult.Ok : VlCallResult.Error;
        }
    }

    /// <summary>Hàng chờ cuộc gọi (logic thuần, giờ truyền từ ngoài). Không tự khoá luồng — nơi gọi phải lock.</summary>
    public sealed class VlCallQueue
    {
        private readonly List<(DateTime at, string text)> _q = new();
        private DateTime _last = DateTime.MinValue;
        public int Count => _q.Count;
        /// <summary>Bỏ các lần chạm đã quá MaxAgeSec.</summary>
        public void Purge(DateTime nowUtc) => _q.RemoveAll(x => (nowUtc - x.at).TotalSeconds > VlCall.MaxAgeSec);
        public void Add(string text, DateTime nowUtc) => _q.Add((nowUtc, text));

        /// <summary>Số giây còn phải chờ trước cuộc kế tiếp (0 = gọi được ngay).</summary>
        public double WaitSec(DateTime nowUtc) => _last == DateTime.MinValue ? 0 : Math.Max(0, VlCall.GapSec - (nowUtc - _last).TotalSeconds);

        /// <summary>Lấy nội dung cuộc gọi kế tiếp (gộp, mới nhất trước) và ghi nhận giờ gọi; null = chưa tới lượt hoặc không còn gì.</summary>
        public string Take(DateTime nowUtc)
        {
            Purge(nowUtc);
            if (_q.Count == 0 || WaitSec(nowUtc) > 0) return null;
            var parts = new List<string>();
            for (int i = _q.Count - 1; i >= 0 && parts.Count < VlCall.MaxJoin; i--) if (!parts.Contains(_q[i].text)) parts.Add(_q[i].text);
            _q.Clear(); _last = nowUtc;
            return string.Join(". ", parts);
        }
    }

    /// <summary>Giữ chỗ gọi giữa nhiều DLL / tiến trình: giờ gọi gần nhất (ticks UTC) trong một file mở độc quyền.</summary>
    public static class VlCallGate
    {
        /// <summary>0 = được gọi ngay (đã ghi giờ gọi); &gt; 0 = số giây phải chờ.</summary>
        public static double Reserve(string file, DateTime nowUtc)
        {
            try
            {
                using var fs = new FileStream(file, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
                string old = new StreamReader(fs).ReadToEnd();
                if (long.TryParse(old.Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out long t))
                {
                    double ago = (nowUtc.Ticks - t) / (double)TimeSpan.TicksPerSecond;
                    if (ago >= 0 && ago < VlCall.GapSec) return VlCall.GapSec - ago;    // ago < 0: đồng hồ bị chỉnh lùi ⇒ bỏ qua
                }
                fs.SetLength(0); fs.Position = 0;
                var b = System.Text.Encoding.ASCII.GetBytes(nowUtc.Ticks.ToString(CultureInfo.InvariantCulture));
                fs.Write(b, 0, b.Length);
                return 0;
            }
            catch (IOException) { return 1; }       // indicator kia đang giữ file ⇒ thử lại sau 1 giây (lần chạm tự hết hạn sau MaxAgeSec)
        }
    }

    /// <summary>Gọi CallMeBot chạy nền. Không có call.txt ⇒ không làm gì.</summary>
    public static class ZoneCaller
    {
        private static readonly HttpClient Http = new HttpClient { Timeout = TimeSpan.FromSeconds(90) };
        private static readonly VlCallQueue Calls = new();
        private static bool _calling;
        private static string Dir => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PositionPlanner");

        public static bool On => User().Length > 0;

        private static string User()
        {
            try { var f = Path.Combine(Dir, "call.txt"); return File.Exists(f) ? VlCall.ParseUser(File.ReadAllText(f)) : ""; } catch { return ""; }
        }

        private static void Log(string msg)
        {
            try { File.AppendAllText(Path.Combine(Dir, "telegram_log.txt"), DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "  " + msg + "\n"); } catch { }
        }

        public static void Call(string speech)
        {
            if (string.IsNullOrEmpty(speech) || !On) return;
            lock (Calls)
            {
                Calls.Add(speech, DateTime.UtcNow);
                if (_calling) return;
                _calling = true;
            }
            Task.Run(Loop);
        }

        private static async Task Loop()
        {
            while (true)
            {
                string text = null; double wait;
                lock (Calls)
                {
                    var now = DateTime.UtcNow;
                    Calls.Purge(now);
                    if (Calls.Count == 0) { _calling = false; return; }
                    wait = Calls.WaitSec(now);
                    if (wait <= 0)
                    {
                        try { wait = VlCallGate.Reserve(Path.Combine(Dir, "call_last.txt"), now); }
                        catch (Exception ex) { Log("GỌI: không ghi được giờ gọi: " + ex.Message); wait = 0; }
                        if (wait <= 0) text = Calls.Take(now);
                    }
                }
                if (text == null) { await Task.Delay(TimeSpan.FromSeconds(Math.Max(1, wait))).ConfigureAwait(false); continue; }
                try
                {
                    string user = User();
                    if (user.Length == 0) continue;
                    var asked = DateTime.UtcNow;
                    var r = VlCall.Classify(await Http.GetStringAsync(VlCall.Url(user, text)).ConfigureAwait(false));
                    Log("GỌI " + (r == VlCallResult.Ok ? "đã nhận lệnh" : r == VlCallResult.TooSoon ? "bị từ chối (chưa đủ 65 giây), thử lại"
                        : r == VlCallResult.NotAuthorized ? "LỖI: chưa cấp quyền CallMeBot" : r == VlCallResult.Blocked ? "LỖI: Telegram đang chặn cuộc gọi từ bot" : "LỖI CallMeBot") + ": " + text);
                    if (r == VlCallResult.TooSoon) lock (Calls) Calls.Add(text, asked);
                }
                catch (Exception ex) { Log("GỌI LỖI: " + ex.Message); }
            }
        }
    }
}
