// ============================================================================
//  PlannerCore — lõi thuần của công cụ "Position Planner" (không phụ thuộc Quantower, test được bằng tests/)
// ============================================================================
//  Một lệnh = giá vào, SL, TP, thời gian bắt đầu T0 và kết thúc T1 (bề ngang hộp).
//  4 điểm kéo:
//    • giữa-trái  (giá vào): kéo CAO THẤP (đổi giá vào) và NGANG (dời T0, giữ bề ngang)
//    • trên-trái / dưới-trái (TP hoặc SL): chỉ kéo CAO THẤP
//    • giữa-phải: chỉ kéo NGANG (đổi T1 = bề ngang)
//  Nhãn: "SL 15 điểm", "TP 35,25 điểm", "R:R 1 : 2,35". 1 điểm = 1,0 giá.
//  ĐƯỢC CONCAT với PositionPlanner.cs khi build → mọi `using` nằm BÊN TRONG namespace.
// ============================================================================
namespace PositionPlannerNs
{
    using System;
    using System.Collections.Generic;
    using System.Drawing;
    using System.Globalization;
    using System.Text;

    public sealed class VlPos
    {
        public long Id;
        public int Side;            // +1 long, -1 short
        public double Entry, Sl, Tp;
        public DateTime T0, T1;
        /// <summary>Đã khoá: không kéo / không xoá được (chỉ chọn để mở khoá). "Xoá hết" bỏ qua trừ khi bật ô "Cả khoá".</summary>
        public bool Locked;
        public double SlPts => Math.Abs(Entry - Sl);
        public double TpPts => Math.Abs(Tp - Entry);
        public double RR => SlPts > 0 ? TpPts / SlPts : 0;
        public VlPos Clone() => (VlPos)MemberwiseClone();
    }

    /// <summary>Ánh xạ toạ độ của chart (lớp dán cài bằng CoordinatesConverter; test cài tuyến tính).</summary>
    public interface IVlMap
    {
        float X(DateTime t);
        float Y(double price);
        double Price(float y);
        DateTime Time(float x);
        TimeSpan Bar { get; }
    }

    public struct VlBar
    {
        public DateTime T; public double H, L, C;
        public VlBar(DateTime t, double h, double l, double c) { T = t; H = h; L = l; C = c; }
    }

    /// <summary>Đường giá chạy theo lệnh: từ (T0, giá vào) tới nến chạm SL/TP, hoặc nến cuối trong hộp (giá đóng).</summary>
    public struct VlPath
    {
        public bool Ok;              // đã khớp lệnh (có nến chạm giá vào trong hộp)
        public DateTime StartT;      // nến đầu tiên chạm giá vào = điểm bắt đầu nét đứt + vùng tô đậm
        public DateTime EndT; public double EndPrice;
        public int Hit;              // +1 chạm TP, -1 chạm SL, 0 chưa chạm
        /// <summary>+1 giá cuối đang ở phía lãi (tô đậm vùng TP), -1 phía lỗ (tô đậm vùng SL), 0 đúng giá vào.</summary>
        public int Side(VlPos p) => Math.Sign((EndPrice - p.Entry) * p.Side);
    }

    public static class VlTrack
    {
        /// <summary>bars tăng dần theo thời gian. Xét các nến có T0 ≤ T ≤ T1. Như TradingView: lệnh chỉ bắt đầu từ nến đầu tiên
        /// chạm giá vào (L ≤ giá vào ≤ H); chưa có nến chạm thì chưa vẽ. Từ nến đó xét SL/TP; cùng nến chạm cả SL và TP → tính SL.</summary>
        public static VlPath Run(VlPos p, IReadOnlyList<VlBar> bars)
        {
            var r = new VlPath();
            bool filled = false; double prevC = double.NaN;
            foreach (var b in bars)
            {
                if (b.T < p.T0) continue;
                if (b.T > p.T1) break;
                if (!filled)
                {
                    // nến chạm giá vào, hoặc giá nhảy cóc qua giá vào so với giá đóng nến trước
                    bool touch = b.L <= p.Entry && b.H >= p.Entry;
                    bool gap = !double.IsNaN(prevC) && ((prevC < p.Entry && b.L > p.Entry) || (prevC > p.Entry && b.H < p.Entry));
                    prevC = b.C;
                    if (!touch && !gap) continue;
                    filled = true; r.StartT = b.T;
                }
                bool sl = p.Side > 0 ? b.L <= p.Sl : b.H >= p.Sl;
                bool tp = p.Side > 0 ? b.H >= p.Tp : b.L <= p.Tp;
                r.Ok = true; r.EndT = b.T;
                if (sl) { r.Hit = -1; r.EndPrice = p.Sl; return r; }
                if (tp) { r.Hit = 1; r.EndPrice = p.Tp; return r; }
                r.EndPrice = b.C;
            }
            return r;
        }
    }

    public struct VlPt
    {
        public DateTime T; public double P;
        public VlPt(DateTime t, double p) { T = t; P = p; }
    }

    public enum VlShapeKind { Arrow = 1, Range = 2, Zone = 3, Measure = 4 }

    /// <summary>Hình vẽ: Arrow = đường gấp khúc nối các điểm, mũi tên ở điểm cuối; Range = hộp nét đứt từ 2 góc chéo (Pts[0], Pts[1]);
    /// Zone = hộp có nền từ 2 góc chéo, tự kéo dài sang phải tới hết chart (extend right);
    /// Measure = thước đo: Pts[0] = điểm đầu, Pts[1] = điểm cuối, hộp có nền + nhãn khoảng giá (điểm, tick, %, số nến).</summary>
    public sealed class VlShape
    {
        public long Id; public VlShapeKind Kind;
        public List<VlPt> Pts = new();
        /// <summary>Ghi chú người dùng gõ (chỉ Zone): vd "HVN tuần + VWAP".</summary>
        public string Text = "";
        /// <summary>Đã khoá: không kéo / không xoá được (chỉ chọn để mở khoá). "Xoá hết" bỏ qua trừ khi bật ô "Cả khoá".</summary>
        public bool Locked;
        public VlShape Clone() => new VlShape { Id = Id, Kind = Kind, Pts = new List<VlPt>(Pts), Text = Text, Locked = Locked };
        public double Lo => Pts.Count < 2 ? double.NaN : Math.Min(Pts[0].P, Pts[1].P);
        public double Hi => Pts.Count < 2 ? double.NaN : Math.Max(Pts[0].P, Pts[1].P);

        public bool IsBox => Kind == VlShapeKind.Range || Kind == VlShapeKind.Zone || Kind == VlShapeKind.Measure;
        /// <summary>Điểm kéo: Arrow = từng khớp; Range = 4 góc (0 = Pts[0], 1 = Pts[1], 2 = (T0, P1), 3 = (T1, P0));
        /// Zone thêm 4 điểm giữa cạnh (4 = cạnh giá P0, 5 = cạnh giá P1, 6 = cạnh thời gian T0, 7 = cạnh thời gian T1) như TradingView.</summary>
        public int HandleCount => !IsBox ? Pts.Count : Pts.Count < 2 ? 0 : Kind == VlShapeKind.Zone ? 8 : 4;
        public VlPt Handle(int i)
        {
            if (!IsBox) return Pts[i];
            var a = Pts[0]; var b = Pts[1];
            var mt = new DateTime((a.T.Ticks + b.T.Ticks) / 2, DateTimeKind.Utc); double mp = (a.P + b.P) / 2;
            return i switch
            {
                0 => a, 1 => b, 2 => new VlPt(a.T, b.P), 3 => new VlPt(b.T, a.P),
                4 => new VlPt(mt, a.P), 5 => new VlPt(mt, b.P), 6 => new VlPt(a.T, mp), _ => new VlPt(b.T, mp)
            };
        }
        public void SetHandle(int i, VlPt v)
        {
            if (!IsBox) { Pts[i] = v; return; }
            var a = Pts[0]; var b = Pts[1];
            switch (i)
            {
                case 0: Pts[0] = v; break;
                case 1: Pts[1] = v; break;
                case 2: Pts[0] = new VlPt(v.T, a.P); Pts[1] = new VlPt(b.T, v.P); break;
                case 3: Pts[1] = new VlPt(v.T, b.P); Pts[0] = new VlPt(a.T, v.P); break;
                case 4: Pts[0] = new VlPt(a.T, v.P); break;     // giữa cạnh: chỉ đổi cạnh đó
                case 5: Pts[1] = new VlPt(b.T, v.P); break;
                case 6: Pts[0] = new VlPt(v.T, a.P); break;
                default: Pts[1] = new VlPt(v.T, b.P); break;
            }
        }
        public bool SameAs(VlShape o)
        {
            if (o == null || o.Pts.Count != Pts.Count) return false;
            for (int i = 0; i < Pts.Count; i++) if (Pts[i].T != o.Pts[i].T || Pts[i].P != o.Pts[i].P) return false;
            return true;
        }
    }

    public enum VlPart { None, Entry, Sl, Tp, Right, Close, Body, Point, Lock }
    public enum VlMode { Idle, PlaceEntry, PlaceSl, Drag, PlaceArrow, PlaceRange, PlaceZone, PlaceMeasure }
    public enum VlKey { Esc, Delete, Undo }

    public static class VlFmt
    {
        private static readonly CultureInfo Vi = CultureInfo.GetCultureInfo("vi-VN");
        public static string Pts(double v) => Math.Round(v, 6).ToString(Math.Abs(v) >= 1 ? "0.##" : "0.######", Vi);
        public static string SlText(VlPos p) => "SL " + Pts(p.SlPts) + " điểm";
        public static string TpText(VlPos p) => "TP " + Pts(p.TpPts) + " điểm";
        /// <summary>Nhãn thước đo, một dòng: khoảng giá + thời gian, vd "+35,25 điểm · 1 giờ 30 phút". Dấu theo hướng điểm đầu → điểm cuối.</summary>
        public static string MeasureText(VlShape s)
        {
            if (s == null || s.Pts.Count < 2) return "";
            double d = s.Pts[1].P - s.Pts[0].P;
            string sg = d > 0 ? "+" : d < 0 ? "−" : "";
            return sg + Pts(Math.Abs(d)) + " điểm · " + Dur(s.Pts[1].T - s.Pts[0].T);
        }
        public static string Dur(TimeSpan t)
        {
            long min = (long)Math.Round(Math.Abs(t.TotalMinutes));
            long dd = min / 1440, hh = min % 1440 / 60, mm = min % 60;
            if (dd > 0) return dd + " ngày" + (hh > 0 ? " " + hh + " giờ" : "");
            if (hh > 0) return hh + " giờ" + (mm > 0 ? " " + mm + " phút" : "");
            return mm + " phút";
        }
        public static string RrText(VlPos p) => "R:R 1 : " + Math.Round(p.RR, 2).ToString("0.00", Vi);

        public static string Save(IEnumerable<VlPos> items)
        {
            var sb = new StringBuilder();
            var inv = CultureInfo.InvariantCulture;
            foreach (var p in items)
                sb.Append(p.Id).Append(';').Append(p.Side).Append(';')
                  .Append(p.Entry.ToString("R", inv)).Append(';').Append(p.Sl.ToString("R", inv)).Append(';').Append(p.Tp.ToString("R", inv)).Append(';')
                  .Append(p.T0.Ticks).Append(';').Append(p.T1.Ticks).Append('\n');
            return sb.ToString();
        }

        /// <summary>Lệnh + hình vẽ. Dòng hình vẽ: "S;id;kind;t;p;t;p;…" (bản cũ không đọc được dòng này nên bỏ qua).</summary>
        public static string Save(IEnumerable<VlPos> items, IEnumerable<VlShape> shapes)
        {
            var sb = new StringBuilder(Save(items));
            var inv = CultureInfo.InvariantCulture;
            if (shapes != null)
                foreach (var s in shapes)
                {
                    sb.Append("S;").Append(s.Id).Append(';').Append((int)s.Kind);
                    foreach (var q in s.Pts) sb.Append(';').Append(q.T.Ticks).Append(';').Append(q.P.ToString("R", inv));
                    sb.Append('\n');
                    if (!string.IsNullOrEmpty(s.Text))
                        sb.Append("N;").Append(s.Id).Append(';').Append(s.Text.Replace("\\", "\\\\").Replace("\r", "").Replace("\n", "\\n")).Append('\n');
                }
            // khoá: "L;id" (bản cũ bỏ qua dòng này)
            foreach (var p in items) if (p.Locked) sb.Append("L;").Append(p.Id).Append('\n');
            if (shapes != null) foreach (var s in shapes) if (s.Locked) sb.Append("L;").Append(s.Id).Append('\n');
            return sb.ToString();
        }

        public static List<VlShape> LoadShapes(string text)
        {
            var list = new List<VlShape>();
            if (string.IsNullOrEmpty(text)) return list;
            var inv = CultureInfo.InvariantCulture;
            foreach (var line in text.Split('\n'))
            {
                var a = line.Trim().Split(';');
                if (a.Length < 7 || a[0] != "S" || (a.Length - 3) % 2 != 0) continue;
                try
                {
                    int k = int.Parse(a[2], inv);
                    if (k < 1 || k > 4) continue;
                    var s = new VlShape { Id = long.Parse(a[1], inv), Kind = (VlShapeKind)k };
                    for (int i = 3; i < a.Length; i += 2)
                        s.Pts.Add(new VlPt(new DateTime(long.Parse(a[i], inv), DateTimeKind.Utc), double.Parse(a[i + 1], inv)));
                    if (s.IsBox && s.Pts.Count != 2) continue;
                    list.Add(s);
                }
                catch { }
            }
            // ghi chú: "N;id;chữ" (\n = xuống dòng, \\ = gạch chéo)
            foreach (var raw in text.Split('\n'))
            {
                var line = raw.TrimEnd('\r');
                if (!line.StartsWith("N;")) continue;
                int k = line.IndexOf(';', 2); if (k < 0) continue;
                if (!long.TryParse(line.Substring(2, k - 2), NumberStyles.Integer, inv, out long id)) continue;
                var sh = list.Find(q => q.Id == id); if (sh == null) continue;
                var t = line.Substring(k + 1); var sb = new StringBuilder();
                for (int i = 0; i < t.Length; i++)
                {
                    if (t[i] == '\\' && i + 1 < t.Length) { i++; sb.Append(t[i] == 'n' ? '\n' : t[i]); }
                    else sb.Append(t[i]);
                }
                sh.Text = sb.ToString();
            }
            var lk = LockedIds(text);
            foreach (var s in list) s.Locked = lk.Contains(s.Id);
            return list;
        }

        public static List<VlPos> Load(string text)
        {
            var list = new List<VlPos>();
            if (string.IsNullOrEmpty(text)) return list;
            var inv = CultureInfo.InvariantCulture;
            foreach (var line in text.Split('\n'))
            {
                var a = line.Trim().Split(';');
                if (a.Length != 7) continue;
                try
                {
                    var p = new VlPos
                    {
                        Id = long.Parse(a[0], inv), Side = int.Parse(a[1], inv) >= 0 ? 1 : -1,
                        Entry = double.Parse(a[2], inv), Sl = double.Parse(a[3], inv), Tp = double.Parse(a[4], inv),
                        T0 = new DateTime(long.Parse(a[5], inv), DateTimeKind.Utc), T1 = new DateTime(long.Parse(a[6], inv), DateTimeKind.Utc)
                    };
                    if (p.T1 > p.T0) list.Add(p);
                }
                catch { }
            }
            var lk = LockedIds(text);
            foreach (var p in list) p.Locked = lk.Contains(p.Id);
            return list;
        }

        /// <summary>Các id có dòng "L;id".</summary>
        public static HashSet<long> LockedIds(string text)
        {
            var r = new HashSet<long>();
            if (string.IsNullOrEmpty(text)) return r;
            foreach (var raw in text.Split('\n'))
            {
                var a = raw.Trim().Split(';');
                if (a.Length == 2 && a[0] == "L" && long.TryParse(a[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out long id)) r.Add(id);
            }
            return r;
        }
    }

    /// <summary>Hình học một lệnh trên màn hình (px). Dùng chung cho vẽ và bắt chuột.</summary>
    public struct VlGeo
    {
        public float X0, X1, YE, YSl, YTp;
        public float Top => Math.Min(YSl, YTp);
        public float Bot => Math.Max(YSl, YTp);
        public PointF HEntry => new PointF(X0, YE);
        public PointF HSl => new PointF(X0, YSl);
        public PointF HTp => new PointF(X0, YTp);
        public PointF HRight => new PointF(X1, YE);
        public RectangleF Close => new RectangleF(X1 + 4, Top - 2, 14, 14);
        /// <summary>Nút ổ khoá (ngay dưới ✕).</summary>
        public RectangleF Lock => new RectangleF(X1 + 4, Top + 14, 14, 14);
    }

    public sealed class VlButton
    {
        public string Key, Text;
        public RectangleF Box;
    }

    /// <summary>Máy trạng thái: thanh nút (Long / Short / Arrow / Range / Zone / Xoá hết), đặt lệnh 2 lần bấm (giá vào → SL, TP tự 2R),
    /// vẽ Arrow (bấm trái thêm điểm, chuột phải kết thúc), vẽ Range (bấm 2 góc), kéo điểm, dời, xoá.</summary>
    public sealed class VlEditor
    {
        public const float HandleR = 5f, HitR = 9f, LineHitR = 6f;
        public readonly List<VlPos> Items = new();
        public readonly List<VlShape> Shapes = new();
        public double Tick = 0.25;
        public VlMode Mode { get; private set; } = VlMode.Idle;
        public int PendingSide { get; private set; }
        public VlPos Draft { get; private set; }
        /// <summary>Hình đang vẽ dở. Arrow: điểm cuối là điểm nổi bám theo chuột (chưa chốt).</summary>
        public VlShape DraftShape { get; private set; }
        public long HoverId = -1; public VlPart HoverPart = VlPart.None; public int HoverPt = -1;
        public bool Dirty;                       // có thay đổi cần lưu
        public readonly List<VlButton> Buttons = new();

        private long _nextId = 1;
        private VlPos _drag; private VlPart _dragPart;
        private VlPos _orig; private float _grabX, _grabY, _grabDx, _grabDx1, _grabDy; private double _grabPr;
        private VlShape _dragShape, _origShape; private int _dragPt = -1;

        public void SetItems(IEnumerable<VlPos> items, IEnumerable<VlShape> shapes = null)
        {
            Items.Clear(); Items.AddRange(items); Shapes.Clear(); if (shapes != null) Shapes.AddRange(shapes); _undo.Clear();
            foreach (var p in Items) if (p.Id >= _nextId) _nextId = p.Id + 1;
            foreach (var s in Shapes) if (s.Id >= _nextId) _nextId = s.Id + 1;
        }

        public const float BtnH = 20f, BtnGap = 4f;
        private static readonly (string k, string t, float w)[] BtnDefs =
            { ("long", "▲ Long", 56f), ("short", "▼ Short", 60f), ("arrow", "↗ Arrow", 60f), ("range", "Range", 50f), ("zone", "Zone", 46f), ("measure", "↕ Đo", 44f), ("clear", "Xoá hết", 56f), ("clearlk", "Cả khoá", 66f) };
        /// <summary>Tổng bề ngang thanh nút (để lớp dán căn sát mép phải).</summary>
        public static float ButtonsWidth { get { float w = 0; foreach (var d in BtnDefs) w += d.w + BtnGap; return w - BtnGap; } }

        public void LayoutButtons(float left, float top)
        {
            Buttons.Clear();
            float x = left;
            foreach (var (k, t, w) in BtnDefs)
            {
                Buttons.Add(new VlButton { Key = k, Text = t, Box = new RectangleF(x, top, w, BtnH) });
                x += w + BtnGap;
            }
        }
        public VlButton Btn(string key) => Buttons.Find(b => b.Key == key);

        /// <summary>Ô "Cả khoá" cạnh nút Xoá hết: bật thì Xoá hết xoá luôn cái đã khoá. Tự tắt lại sau mỗi lần Xoá hết.</summary>
        public bool ClearLocked;

        /// <summary>Nút đang bật (tô viền trắng).</summary>
        public bool ButtonOn(string key) => key switch
        {
            "long" => PendingSide == 1, "short" => PendingSide == -1,
            "arrow" => Mode == VlMode.PlaceArrow, "range" => Mode == VlMode.PlaceRange, "zone" => Mode == VlMode.PlaceZone, "measure" => Mode == VlMode.PlaceMeasure, "clearlk" => ClearLocked, _ => false
        };

        public string Hint => Mode switch
        {
            VlMode.PlaceEntry => "Bấm vào chart để đặt giá vào lệnh · chuột phải để huỷ",
            VlMode.PlaceSl => "Bấm để đặt SL (TP tự đặt 2R, kéo để chỉnh sau) · chuột phải để huỷ",
            VlMode.PlaceArrow => "Bấm chuột trái để thêm điểm · chuột phải để kết thúc",
            VlMode.PlaceRange => DraftShape == null ? "Bấm góc thứ nhất của range box · chuột phải để huỷ" : "Bấm góc thứ hai · chuột phải để huỷ",
            VlMode.PlaceZone => DraftShape == null ? "Bấm góc thứ nhất của zone (tự kéo dài sang phải) · chuột phải để huỷ" : "Bấm góc thứ hai · chuột phải để huỷ",
            VlMode.PlaceMeasure => DraftShape == null ? "Bấm điểm đầu để đo khoảng giá · chuột phải để huỷ" : "Bấm điểm cuối · chuột phải để huỷ",
            _ => SelectedLocked ? (SelectedZone != null ? "Đã khoá (không kéo / xoá được) · bấm ổ khoá để mở · bấm đúp để ghi chú" : "Đã khoá (không kéo / xoá được) · bấm ổ khoá để mở")
               : SelectedZone != null ? "Bấm đúp vào zone (hoặc Enter) để ghi chú · ổ khoá để khoá · Delete để xoá"
               : SelectedId != -1 ? "Bấm ổ khoá dưới ✕ để khoá (chống kéo nhầm) · Delete để xoá"
               : ClearLocked ? "Xoá hết sẽ xoá CẢ hình / lệnh đã khoá" : null
        };

        /// <summary>Cái đang chọn đã khoá.</summary>
        public bool SelectedLocked => Shapes.Find(q => q.Id == SelectedId)?.Locked ?? Items.Find(q => q.Id == SelectedId)?.Locked ?? false;

        /// <summary>Khoá / mở khoá (có hoàn tác). Trả true nếu tìm thấy.</summary>
        public bool ToggleLock(long id)
        {
            var sh = Shapes.Find(q => q.Id == id); var p = sh == null ? Items.Find(q => q.Id == id) : null;
            if (sh == null && p == null) return false;
            PushUndo();
            if (sh != null) sh.Locked = !sh.Locked; else p.Locked = !p.Locked;
            Dirty = true;
            return true;
        }

        /// <summary>Zone đang chọn (null nếu không có).</summary>
        public VlShape SelectedZone => Mode == VlMode.Idle ? Shapes.Find(q => q.Id == SelectedId && q.Kind == VlShapeKind.Zone) : null;

        /// <summary>Zone chứa điểm (x, y), tính CẢ phần kéo dài sang phải tới RightEdge (để bấm đúp chỗ nào trong zone cũng được).
        /// Nhiều zone chồng nhau: lấy zone vẽ sau (nằm trên). Không có: −1.</summary>
        public long ZoneAt(float x, float y, IVlMap m)
        {
            for (int i = Shapes.Count - 1; i >= 0; i--)
            {
                var s = Shapes[i];
                if (s.Kind != VlShapeKind.Zone || s.Pts.Count < 2) continue;
                var a = Px(s.Pts[0], m); var b = Px(s.Pts[1], m);
                float l = Math.Min(a.X, b.X), r = Math.Max(Math.Max(a.X, b.X), RightEdge < float.MaxValue ? RightEdge : Math.Max(a.X, b.X));
                float t = Math.Min(a.Y, b.Y) - LineHitR, btm = Math.Max(a.Y, b.Y) + LineHitR;
                if (x >= l - LineHitR && x <= r && y >= t && y <= btm) return s.Id;
            }
            return -1;
        }

        /// <summary>Đặt ghi chú cho zone (có hoàn tác). Trả true nếu đổi.</summary>
        public bool SetText(long id, string text)
        {
            var sh = Shapes.Find(q => q.Id == id && q.Kind == VlShapeKind.Zone);
            text = (text ?? "").Replace("\r", "").Trim();
            if (sh == null || sh.Text == text) return false;
            PushUndo(); sh.Text = text; Dirty = true;
            return true;
        }

        public double Snap(double price) => Tick > 0 ? Math.Round(Math.Round(price / Tick) * Tick, 8) : price;
        private VlPt PtAt(float x, float y, IVlMap m) => new VlPt(m.Time(x), Snap(m.Price(y)));

        public static VlGeo Geo(VlPos p, IVlMap m) => new VlGeo
        {
            X0 = m.X(p.T0), X1 = m.X(p.T1), YE = m.Y(p.Entry), YSl = m.Y(p.Sl), YTp = m.Y(p.Tp)
        };

        /// <summary>selected = lệnh đang chọn (mới có điểm kéo + ✕); lệnh khác chỉ bấm/rê được vào thân hộp.</summary>
        public static VlPart HitTest(VlPos p, IVlMap m, float x, float y, bool selected)
        {
            var g = Geo(p, m);
            if (selected && g.Lock.Contains(x, y)) return VlPart.Lock;
            if (selected && !p.Locked)
            {
                if (g.Close.Contains(x, y)) return VlPart.Close;
                // điểm kéo gần chuột nhất (khi hộp nhỏ các điểm nằm sát nhau)
                var best = VlPart.None; float bd = HitR * HitR;
                foreach (var (h, part) in new[] { (g.HEntry, VlPart.Entry), (g.HSl, VlPart.Sl), (g.HTp, VlPart.Tp), (g.HRight, VlPart.Right) })
                {
                    float d = (h.X - x) * (h.X - x) + (h.Y - y) * (h.Y - y);
                    if (d <= bd) { bd = d; best = part; }
                }
                if (best != VlPart.None) return best;
            }
            if (x >= Math.Min(g.X0, g.X1) && x <= Math.Max(g.X0, g.X1) && y >= g.Top && y <= g.Bot) return VlPart.Body;
            return VlPart.None;
        }

        // ------------------------------------------------------------ hình vẽ: hình học + bắt chuột
        public static PointF Px(VlPt q, IVlMap m) => new PointF(m.X(q.T), m.Y(q.P));

        /// <summary>Nút ✕ của hình đang chọn: bên phải, ngang mép trên các điểm.</summary>
        public static RectangleF ShapeClose(VlShape s, IVlMap m)
        {
            float maxX = float.MinValue, minY = float.MaxValue;
            for (int i = 0; i < s.HandleCount; i++) { var h = Px(s.Handle(i), m); maxX = Math.Max(maxX, h.X); minY = Math.Min(minY, h.Y); }
            return new RectangleF(maxX + 8, minY - 7, 14, 14);
        }
        /// <summary>Nút ổ khoá của hình đang chọn: ngay dưới ✕.</summary>
        public static RectangleF ShapeLock(VlShape s, IVlMap m) { var c = ShapeClose(s, m); return new RectangleF(c.X, c.Bottom + 2, 14, 14); }

        public static float SegDist(PointF a, PointF b, float x, float y)
        {
            float dx = b.X - a.X, dy = b.Y - a.Y, l2 = dx * dx + dy * dy;
            float t = l2 < 1e-6f ? 0 : Math.Max(0, Math.Min(1, ((x - a.X) * dx + (y - a.Y) * dy) / l2));
            float px = a.X + t * dx - x, py = a.Y + t * dy - y;
            return (float)Math.Sqrt(px * px + py * py);
        }

        /// <summary>Điểm kéo (khớp / góc) gần chuột nhất → Point; sát đường (Arrow) hoặc sát viền nét đứt (Range) → Body.
        /// Range không có nền nên bấm bên trong hộp không tính (để chart kéo/cuộn bình thường).</summary>
        /// Zone có nền: bấm trong phần hộp đã vẽ = Body; phần kéo dài sang phải (tới rightEdge) chỉ bắt ở 2 cạnh trên/dưới.
        public static VlPart HitShape(VlShape s, IVlMap m, float x, float y, bool selected, out int pt, float rightEdge = float.MaxValue)
        {
            pt = -1;
            if (selected && ShapeLock(s, m).Contains(x, y)) return VlPart.Lock;
            if (selected && !s.Locked && ShapeClose(s, m).Contains(x, y)) return VlPart.Close;
            float bd = HitR * HitR;
            for (int i = 0; i < (s.Locked ? 0 : s.HandleCount); i++)
            {
                var h = Px(s.Handle(i), m);
                float d = (h.X - x) * (h.X - x) + (h.Y - y) * (h.Y - y);
                if (d <= bd) { bd = d; pt = i; }
            }
            if (pt >= 0) return VlPart.Point;
            if (s.Kind == VlShapeKind.Arrow)
            {
                for (int i = 0; i + 1 < s.Pts.Count; i++)
                    if (SegDist(Px(s.Pts[i], m), Px(s.Pts[i + 1], m), x, y) <= LineHitR) return VlPart.Body;
            }
            else if (s.Pts.Count >= 2)
            {
                var c = new PointF[4]; for (int i = 0; i < 4; i++) c[i] = Px(s.Handle(i), m);
                if (s.Kind == VlShapeKind.Measure)
                {
                    float l = Math.Min(c[0].X, c[1].X), r = Math.Max(c[0].X, c[1].X), t = Math.Min(c[0].Y, c[1].Y), btm = Math.Max(c[0].Y, c[1].Y);
                    return x >= l - LineHitR && x <= r + LineHitR && y >= t - LineHitR && y <= btm + LineHitR ? VlPart.Body : VlPart.None;
                }
                if (s.Kind == VlShapeKind.Zone)
                {
                    float l = Math.Min(c[0].X, c[1].X), r = Math.Max(c[0].X, c[1].X), t = Math.Min(c[0].Y, c[1].Y), btm = Math.Max(c[0].Y, c[1].Y);
                    if (x >= l - LineHitR && x <= r && y >= t - LineHitR && y <= btm + LineHitR) return VlPart.Body;
                    float re = Math.Max(r, rightEdge);
                    if (x >= r && x <= re && (Math.Abs(y - t) <= LineHitR || Math.Abs(y - btm) <= LineHitR)) return VlPart.Body;
                    return VlPart.None;
                }
                // viền: 0 → 2 → 1 → 3 → 0
                if (SegDist(c[0], c[2], x, y) <= LineHitR || SegDist(c[2], c[1], x, y) <= LineHitR
                    || SegDist(c[1], c[3], x, y) <= LineHitR || SegDist(c[3], c[0], x, y) <= LineHitR) return VlPart.Body;
            }
            return VlPart.None;
        }

        public long SelectedId = -1;
        /// <summary>Mép phải vùng vẽ của chart (px) — Zone kéo dài tới đây. Lớp dán cập nhật mỗi lần vẽ.</summary>
        public float RightEdge = float.MaxValue;
        /// <summary>Hiện nhãn khi lệnh đang chọn hoặc chuột đang rê lên nó.</summary>
        public bool ShowLabels(VlPos p) => p.Id == SelectedId || p.Id == HoverId;
        /// <summary>Hình đang chọn hoặc đang rê chuột lên thì hiện các điểm kéo.</summary>
        public bool ShowHandles(VlShape s) => !s.Locked && (s.Id == SelectedId || s.Id == HoverId);

        // giá đặt SL/TP phải nằm đúng phía so với giá vào (cách ít nhất 1 tick)
        private double ClampSl(int side, double entry, double v) => side > 0 ? Math.Min(v, entry - Tick) : Math.Max(v, entry + Tick);
        private double ClampTp(int side, double entry, double v) => side > 0 ? Math.Max(v, entry + Tick) : Math.Min(v, entry - Tick);

        private bool Placing => Mode == VlMode.PlaceEntry || Mode == VlMode.PlaceSl || Mode == VlMode.PlaceArrow || Mode == VlMode.PlaceRange || Mode == VlMode.PlaceZone || Mode == VlMode.PlaceMeasure;

        /// <summary>Kết thúc chế độ đang vẽ: Arrow đã chốt ≥ 2 điểm thì giữ lại thành hình, còn lại huỷ.</summary>
        private void EndPlacing()
        {
            if (Mode == VlMode.PlaceArrow && DraftShape != null && DraftShape.Pts.Count - 1 >= 2)
            {
                var s = DraftShape; s.Pts.RemoveAt(s.Pts.Count - 1);      // bỏ điểm nổi
                PushUndo(); Shapes.Add(s); SelectedId = s.Id; Dirty = true;
            }
            Cancel();
        }

        /// <summary>Bấm chuột. Trả true = công cụ đã dùng cú bấm (không cho chart kéo/cuộn).</summary>
        public bool Down(float x, float y, bool left, IVlMap m, out bool capture)
        {
            capture = false;
            if (!left)
            {
                if (Mode == VlMode.Drag) { RestoreDrag(); EndDrag(); Redraw = true; return true; }   // chuột phải khi đang kéo = huỷ, về chỗ cũ
                if (Placing) { EndPlacing(); return true; }          // Arrow: chuột phải = kết thúc; lệnh/Range: huỷ
                return false;
            }
            foreach (var b in Buttons)
            {
                if (!b.Box.Contains(x, y)) continue;
                if (b.Key == "clearlk") { ClearLocked = !ClearLocked; Redraw = true; return true; }   // chỉ bật/tắt ô, không đụng chế độ đang vẽ
                if (Mode == VlMode.Drag) CommitDrag();
                bool wasOn = ButtonOn(b.Key) && Mode != VlMode.PlaceSl;   // đang đặt SL mà bấm Long/Short: bắt đầu lại
                if (b.Key == "clear") Cancel(); else EndPlacing();
                if (b.Key == "clear")
                {
                    bool all = ClearLocked; ClearLocked = false;
                    if (Items.Exists(q => all || !q.Locked) || Shapes.Exists(q => all || !q.Locked))
                    {
                        PushUndo(); Items.RemoveAll(q => all || !q.Locked); Shapes.RemoveAll(q => all || !q.Locked); Dirty = true;
                    }
                    if (Items.FindIndex(q => q.Id == SelectedId) < 0 && Shapes.FindIndex(q => q.Id == SelectedId) < 0) SelectedId = -1;
                }
                else if (!wasOn)
                {
                    if (b.Key == "long" || b.Key == "short") { PendingSide = b.Key == "long" ? 1 : -1; Mode = VlMode.PlaceEntry; }
                    else Mode = b.Key == "arrow" ? VlMode.PlaceArrow : b.Key == "zone" ? VlMode.PlaceZone : b.Key == "measure" ? VlMode.PlaceMeasure : VlMode.PlaceRange;
                }
                return true;
            }
            switch (Mode)
            {
                case VlMode.PlaceEntry:
                {
                    double e = Snap(m.Price(y));
                    var t0 = m.Time(x);
                    Draft = new VlPos { Id = _nextId++, Side = PendingSide, Entry = e, T0 = t0, T1 = t0 + TimeSpan.FromTicks(m.Bar.Ticks * 30) };
                    Draft.Sl = Snap(ClampSl(PendingSide, e, e - PendingSide * 10 * Tick));
                    Draft.Tp = Snap(ClampTp(PendingSide, e, e + PendingSide * 20 * Tick));
                    Mode = VlMode.PlaceSl;
                    return true;
                }
                case VlMode.PlaceSl:
                    Draft.Sl = Snap(ClampSl(Draft.Side, Draft.Entry, m.Price(y)));
                    Draft.Tp = Snap(ClampTp(Draft.Side, Draft.Entry, Draft.Entry + Draft.Side * 2 * Draft.SlPts));   // TP tự đặt 2R
                    PushUndo(); Items.Add(Draft); SelectedId = Draft.Id; Draft = null; Mode = VlMode.Idle; PendingSide = 0; Dirty = true;
                    return true;
                case VlMode.PlaceArrow:
                {
                    var q = PtAt(x, y, m);
                    if (DraftShape == null) { DraftShape = new VlShape { Id = _nextId++, Kind = VlShapeKind.Arrow }; DraftShape.Pts.Add(q); DraftShape.Pts.Add(q); return true; }
                    var pts = DraftShape.Pts;
                    // bấm trùng điểm vừa chốt (vd bấm đúp) thì bỏ qua, không tạo khớp trùng
                    var prev = Px(pts[pts.Count - 2], m);
                    if (Math.Abs(prev.X - x) <= 3 && Math.Abs(prev.Y - y) <= 3) return true;
                    pts[pts.Count - 1] = q; pts.Add(q);                   // chốt điểm nổi, thêm điểm nổi mới
                    return true;
                }
                case VlMode.PlaceRange:
                case VlMode.PlaceZone:
                case VlMode.PlaceMeasure:
                {
                    var q = PtAt(x, y, m);
                    if (DraftShape == null) { DraftShape = new VlShape { Id = _nextId++, Kind = Mode == VlMode.PlaceZone ? VlShapeKind.Zone : Mode == VlMode.PlaceMeasure ? VlShapeKind.Measure : VlShapeKind.Range }; DraftShape.Pts.Add(q); DraftShape.Pts.Add(q); return true; }
                    var a = DraftShape.Pts[0];
                    if (a.T == q.T && a.P == q.P) return true;              // góc 2 trùng góc 1: chờ bấm lại
                    DraftShape.Pts[1] = q;
                    var s = DraftShape;
                    PushUndo(); Shapes.Add(s); SelectedId = s.Id; Dirty = true; Cancel();
                    return true;
                }
            }
            // Idle: cái đang chọn xét trước (điểm kéo, ✕), rồi hình vẽ, rồi thân hộp các lệnh (vẽ sau = trên cùng)
            foreach (var (isShape, i) in HitOrder())
            {
                if (isShape)
                {
                    var s = Shapes[i];
                    var sp = HitShape(s, m, x, y, s.Id == SelectedId, out int pt, RightEdge);
                    if (sp == VlPart.None) continue;
                    if (sp == VlPart.Close) { PushUndo(); Shapes.RemoveAt(i); Dirty = true; ClearSelHover(); Redraw = true; return true; }
                    if (sp == VlPart.Lock) { ToggleLock(s.Id); Redraw = true; return true; }
                    if (SelectedId != s.Id) { SelectedId = s.Id; Redraw = true; }
                    if (s.Locked) return false;          // đã khoá: chỉ chọn, cú bấm để chart kéo/cuộn bình thường
                    _dragShape = s; _origShape = s.Clone(); _dragPart = sp; _dragPt = pt; _dragSnap = Snapshot(); _grabX = x; _grabY = y;
                    if (sp == VlPart.Point) { var h = Px(s.Handle(pt), m); _grabDx = x - h.X; _grabDy = y - h.Y; }
                    Mode = VlMode.Drag; capture = true;
                    return true;
                }
                var p = Items[i];
                var part = HitTest(p, m, x, y, p.Id == SelectedId);
                if (part == VlPart.None) continue;
                if (part == VlPart.Close) { PushUndo(); Items.RemoveAt(i); Dirty = true; ClearSelHover(); Redraw = true; return true; }
                if (part == VlPart.Lock) { ToggleLock(p.Id); Redraw = true; return true; }
                if (SelectedId != p.Id) { SelectedId = p.Id; Redraw = true; }
                if (p.Locked) return false;              // đã khoá: chỉ chọn
                // thân hộp: bấm = chọn, giữ + kéo = dời cả lệnh
                _drag = p; _dragPart = part; _orig = p.Clone(); _dragSnap = Snapshot(); _grabX = x; _grabDx = x - m.X(p.T0); _grabDx1 = x - m.X(p.T1); _grabPr = m.Price(y);
                _grabDy = part switch { VlPart.Entry => y - m.Y(p.Entry), VlPart.Sl => y - m.Y(p.Sl), VlPart.Tp => y - m.Y(p.Tp), _ => 0f };
                Mode = VlMode.Drag; capture = true;
                return true;
            }
            // bấm ra ngoài: bỏ chọn (nhãn ẩn đi) nhưng vẫn để chart xử lý cú bấm
            if (SelectedId != -1) { SelectedId = -1; Redraw = true; }
            return false;
        }

        private void ClearSelHover() { SelectedId = -1; HoverId = -1; HoverPart = VlPart.None; HoverPt = -1; }

        /// <summary>true khi chọn/bỏ chọn đổi mà Down trả false — lớp dán cần vẽ lại.</summary>
        public bool Redraw;

        /// <summary>Thứ tự bắt chuột (= ngược thứ tự vẽ): cái đang chọn, hình vẽ (mới trước), lệnh (mới trước).</summary>
        private IEnumerable<(bool shape, int i)> HitOrder()
        {
            int selS = Shapes.FindIndex(q => q.Id == SelectedId);
            int selP = selS >= 0 ? -1 : Items.FindIndex(q => q.Id == SelectedId);
            if (selS >= 0) yield return (true, selS);
            if (selP >= 0) yield return (false, selP);
            for (int i = Shapes.Count - 1; i >= 0; i--) if (i != selS) yield return (true, i);
            for (int i = Items.Count - 1; i >= 0; i--) if (i != selP) yield return (false, i);
        }

        /// <summary>Di chuột. Trả (handled, redraw).</summary>
        public (bool handled, bool redraw) Move(float x, float y, IVlMap m)
        {
            switch (Mode)
            {
                case VlMode.PlaceEntry: return (false, false);
                case VlMode.PlaceSl:
                    Draft.Sl = Snap(ClampSl(Draft.Side, Draft.Entry, m.Price(y)));
                    Draft.Tp = Snap(ClampTp(Draft.Side, Draft.Entry, Draft.Entry + Draft.Side * 2 * Draft.SlPts));
                    return (true, true);
                case VlMode.PlaceArrow:
                case VlMode.PlaceRange:
                case VlMode.PlaceZone:
                case VlMode.PlaceMeasure:
                {
                    if (DraftShape == null) return (false, false);
                    var q = PtAt(x, y, m); var pts = DraftShape.Pts; var last = pts[pts.Count - 1];
                    if (last.T == q.T && last.P == q.P) return (true, false);
                    pts[pts.Count - 1] = q;
                    return (true, true);
                }
                case VlMode.Drag:
                    if (_dragShape != null) return MoveShape(x, y, m);
                    return MovePos(x, y, m);
            }
            // Idle: hover để tô to điểm kéo / hiện khớp của hình vẽ
            long hid = -1; var hp = VlPart.None; int hpt = -1;
            foreach (var (isShape, i) in HitOrder())
            {
                if (isShape)
                {
                    var part = HitShape(Shapes[i], m, x, y, Shapes[i].Id == SelectedId, out int pt, RightEdge);
                    if (part != VlPart.None) { hid = Shapes[i].Id; hp = part; hpt = pt; break; }
                }
                else
                {
                    var part = HitTest(Items[i], m, x, y, Items[i].Id == SelectedId);
                    if (part != VlPart.None) { hid = Items[i].Id; hp = part; break; }
                }
            }
            bool ch = hid != HoverId || hp != HoverPart || hpt != HoverPt;
            HoverId = hid; HoverPart = hp; HoverPt = hpt;
            return (false, ch);
        }

        private (bool, bool) MoveShape(float x, float y, IVlMap m)
        {
            var s = _dragShape; var o = _origShape; var before = s.Clone();
            if (_dragPart == VlPart.Point) s.SetHandle(_dragPt, PtAt(x - _grabDx, y - _grabDy, m));
            else
            {
                // dời cả hình: mọi điểm dịch cùng số px ngang và cùng số giá dọc
                float dx = x - _grabX; double dp = Snap(m.Price(y) - m.Price(_grabY));
                for (int i = 0; i < o.Pts.Count; i++) s.Pts[i] = new VlPt(m.Time(m.X(o.Pts[i].T) + dx), Snap(o.Pts[i].P + dp));
            }
            bool changed = !s.SameAs(before);
            if (changed) Dirty = true;
            return (true, changed);
        }

        private (bool, bool) MovePos(float x, float y, IVlMap m)
        {
            var p = _drag;
            double pr = m.Price(y - _grabDy);   // trừ khoảng lệch lúc bấm: bấm không kéo thì không nhảy
            var o = _orig; var before = p.Clone();
            switch (_dragPart)
            {
                case VlPart.Sl: p.Sl = Snap(ClampSl(p.Side, p.Entry, pr)); break;
                case VlPart.Tp: p.Tp = Snap(ClampTp(p.Side, p.Entry, pr)); break;
                case VlPart.Entry:
                {
                    // co giãn: đổi giá vào + mép trái; SL/TP/mép phải đứng yên, chỉ bị đẩy theo khi giá vào/mép trái vượt qua
                    p.Entry = Snap(pr);
                    p.Sl = Snap(ClampSl(p.Side, p.Entry, o.Sl));
                    p.Tp = Snap(ClampTp(p.Side, p.Entry, o.Tp));
                    p.T0 = m.Time(x - _grabDx);
                    var minT1 = p.T0 + m.Bar;
                    p.T1 = o.T1 < minT1 ? minT1 : o.T1;
                    break;
                }
                case VlPart.Body:
                {
                    // dời cả lệnh, giữ nguyên khoảng SL/TP và bề ngang
                    double d = Snap(pr - _grabPr);
                    p.Entry = Snap(o.Entry + d); p.Sl = Snap(o.Sl + d); p.Tp = Snap(o.Tp + d);
                    p.T0 = m.Time(m.X(o.T0) + (x - _grabX)); p.T1 = p.T0 + (o.T1 - o.T0);
                    break;
                }
                case VlPart.Right:
                {
                    var t1 = m.Time(x - _grabDx1);
                    var min = p.T0 + m.Bar;
                    p.T1 = t1 < min ? min : t1;
                    break;
                }
            }
            bool changed = !Same(p, before);
            if (changed) Dirty = true;
            return (true, changed);
        }

        public bool Up()
        {
            if (Mode != VlMode.Drag) return false;
            CommitDrag();
            return true;
        }

        /// <summary>Kết thúc kéo; có đổi thì ghi trạng thái trước khi kéo vào lịch sử hoàn tác.</summary>
        private void CommitDrag()
        {
            bool changed = (_drag != null && _orig != null && !Same(_drag, _orig)) || (_dragShape != null && !_dragShape.SameAs(_origShape));
            if (changed && _dragSnap != null) PushSnap(_dragSnap);
            EndDrag();
        }
        private void EndDrag() { Mode = VlMode.Idle; _drag = null; _orig = null; _dragShape = null; _origShape = null; _dragPt = -1; _dragSnap = null; _dragPart = VlPart.None; }
        private void RestoreDrag()
        {
            Restore(_drag, _orig);
            if (_dragShape != null && _origShape != null) { _dragShape.Pts.Clear(); _dragShape.Pts.AddRange(_origShape.Pts); }
        }

        // ------------------------------------------------------------ hoàn tác + phím tắt (như TradingView)
        public const int UndoMax = 100;
        private sealed class Snap2 { public List<VlPos> P; public List<VlShape> S; }
        private readonly List<Snap2> _undo = new();
        private Snap2 _dragSnap;
        public int UndoCount => _undo.Count;
        private Snap2 Snapshot()
        {
            var r = new Snap2 { P = new List<VlPos>(Items.Count), S = new List<VlShape>(Shapes.Count) };
            foreach (var p in Items) r.P.Add(p.Clone());
            foreach (var s in Shapes) r.S.Add(s.Clone());
            return r;
        }
        private void PushUndo() => PushSnap(Snapshot());
        private void PushSnap(Snap2 snap) { _undo.Add(snap); if (_undo.Count > UndoMax) _undo.RemoveAt(0); }

        /// <summary>Phím tắt. Trả true = công cụ đã dùng phím (lớp dán nuốt phím, không cho Optimus xử lý).
        /// Esc: huỷ đang đặt (Arrow: kết thúc) / huỷ đang kéo (về chỗ cũ) / bỏ chọn. Delete: xoá cái đang chọn. Ctrl+Z: hoàn tác thao tác cuối.</summary>
        public bool Key(VlKey k)
        {
            switch (k)
            {
                case VlKey.Esc:
                    if (Placing) { EndPlacing(); return true; }
                    if (Mode == VlMode.Drag) { RestoreDrag(); EndDrag(); return true; }
                    if (SelectedId != -1) { SelectedId = -1; return true; }
                    return false;
                case VlKey.Delete:
                {
                    if (Mode != VlMode.Idle) return false;
                    int i = Items.FindIndex(q => q.Id == SelectedId);
                    int j = Shapes.FindIndex(q => q.Id == SelectedId);
                    if (i < 0 && j < 0) return false;
                    if (i >= 0 ? Items[i].Locked : Shapes[j].Locked) return true;   // đã khoá: nuốt phím, không xoá
                    PushUndo();
                    if (i >= 0) Items.RemoveAt(i); else Shapes.RemoveAt(j);
                    ClearSelHover(); Dirty = true;
                    return true;
                }
                case VlKey.Undo:
                {
                    if (Mode == VlMode.Drag) { RestoreDrag(); EndDrag(); return true; }
                    // đang vẽ Arrow: Ctrl+Z bỏ khớp vừa chốt; hết khớp thì huỷ
                    if (Mode == VlMode.PlaceArrow && DraftShape != null && DraftShape.Pts.Count > 2) { DraftShape.Pts.RemoveAt(DraftShape.Pts.Count - 2); return true; }
                    if (Mode != VlMode.Idle) { Cancel(); return true; }      // đang đặt dở: Ctrl+Z bỏ cái đang đặt
                    if (_undo.Count == 0) return false;
                    var snap = _undo[_undo.Count - 1]; _undo.RemoveAt(_undo.Count - 1);
                    Items.Clear(); Items.AddRange(snap.P); Shapes.Clear(); Shapes.AddRange(snap.S);
                    if (Items.FindIndex(q => q.Id == SelectedId) < 0 && Shapes.FindIndex(q => q.Id == SelectedId) < 0) SelectedId = -1;
                    HoverId = -1; HoverPart = VlPart.None; HoverPt = -1; Dirty = true;
                    return true;
                }
            }
            return false;
        }
        private static void Restore(VlPos p, VlPos o) { if (p == null || o == null) return; p.Entry = o.Entry; p.Sl = o.Sl; p.Tp = o.Tp; p.T0 = o.T0; p.T1 = o.T1; }
        private static bool Same(VlPos a, VlPos b) => a.Entry == b.Entry && a.Sl == b.Sl && a.Tp == b.Tp && a.T0 == b.T0 && a.T1 == b.T1;

        public void Cancel()
        {
            if (Mode == VlMode.Drag) return;
            Mode = VlMode.Idle; PendingSide = 0; Draft = null; DraftShape = null;
        }
    }
    // ========================================================================
    //  GIỜ NÉ TRADE (chỉ NQ / MNQ): nền xám từ 15' trước tới 15' sau giờ mở cửa phiên Mỹ (9:30 New York, tự theo
    //  giờ mùa hè / mùa đông) và ±15' quanh tin USD mức cao của lịch Forex Factory. Lõi thuần — lớp Quantower chỉ tải lịch + vẽ.
    // ========================================================================
    public sealed class VlNews { public DateTime Utc; public string Title = ""; }
    public sealed class VlAvoidWin { public DateTime A, B; public string Label = ""; }
    public sealed class VlAvoidSpan { public DateTime First, Last; public string Label = ""; }

    public static class VlAvoid
    {
        public const int OpenPadMin = 15, NewsPadMin = 15, KeepDays = 120;
        public static readonly TimeSpan CashOpen = new TimeSpan(9, 30, 0);
        public const string OpenLabel = "Mở cửa Mỹ";

        /// <summary>NQ / MNQ (vd "/NQZ26:XCME", "MNQZ26").</summary>
        public static bool IsNq(string sym)
        {
            if (string.IsNullOrEmpty(sym)) return false;
            var s = sym.Trim().TrimStart('/').ToUpperInvariant();
            return s.StartsWith("NQ") || s.StartsWith("MNQ");
        }

        public static TimeZoneInfo NewYork()
        {
            foreach (var id in new[] { "Eastern Standard Time", "America/New_York" })
                try { return TimeZoneInfo.FindSystemTimeZoneById(id); } catch { }
            return null;
        }

        /// <summary>Các khoảng né trade giao với [fromUtc, toUtc], đã gộp khoảng chồng / chạm nhau, tăng dần.</summary>
        public static List<VlAvoidWin> Windows(DateTime fromUtc, DateTime toUtc, IList<VlNews> news, TimeZoneInfo ny)
        {
            var raw = new List<VlAvoidWin>();
            if (ny != null)
            {
                var d = TimeZoneInfo.ConvertTimeFromUtc(DateTime.SpecifyKind(fromUtc.AddDays(-1), DateTimeKind.Utc), ny).Date;
                var dEnd = TimeZoneInfo.ConvertTimeFromUtc(DateTime.SpecifyKind(toUtc.AddDays(1), DateTimeKind.Utc), ny).Date;
                for (; d <= dEnd; d = d.AddDays(1))
                {
                    if (d.DayOfWeek == DayOfWeek.Saturday || d.DayOfWeek == DayOfWeek.Sunday) continue;
                    var o = TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(d + CashOpen, DateTimeKind.Unspecified), ny);
                    raw.Add(new VlAvoidWin { A = o.AddMinutes(-OpenPadMin), B = o.AddMinutes(OpenPadMin), Label = OpenLabel });
                }
            }
            if (news != null)
                foreach (var e in news)
                    raw.Add(new VlAvoidWin { A = e.Utc.AddMinutes(-NewsPadMin), B = e.Utc.AddMinutes(NewsPadMin), Label = "Tin " + e.Title });
            raw.RemoveAll(w => w.B <= fromUtc || w.A >= toUtc);
            raw.Sort((x, y) => x.A != y.A ? x.A.CompareTo(y.A) : x.B.CompareTo(y.B));
            var outp = new List<VlAvoidWin>();
            foreach (var w in raw)
            {
                var c = outp.Count > 0 ? outp[outp.Count - 1] : null;
                if (c != null && w.A <= c.B)
                {
                    if (w.B > c.B) c.B = w.B;
                    if (!(" · " + c.Label + " · ").Contains(" · " + w.Label + " · ")) c.Label += " · " + w.Label;
                }
                else outp.Add(new VlAvoidWin { A = w.A, B = w.B, Label = w.Label });
            }
            return outp;
        }

        /// <summary>Nhãn dải ⇒ các dòng vẽ (mỗi thành phần một dòng, tối đa max dòng, dư thì dòng cuối "+n tin").</summary>
        public static List<string> LabelLines(string label, int max = 3)
        {
            var parts = new List<string>();
            if (string.IsNullOrEmpty(label)) return parts;
            foreach (var x in label.Split(new[] { " · " }, StringSplitOptions.RemoveEmptyEntries)) parts.Add(x);
            if (parts.Count <= max) return parts;
            int rest = parts.Count - (max - 1);
            parts.RemoveRange(max - 1, rest);
            parts.Add("+" + rest + " tin");
            return parts;
        }

        /// <summary>Nến [open, open + bar) giao với từng khoảng né ⇒ (nến đầu, nến cuối). opens tăng dần. Khoảng không có nến nào thì bỏ.</summary>
        public static List<VlAvoidSpan> Spans(IList<DateTime> opens, TimeSpan bar, IList<VlAvoidWin> wins)
        {
            var outp = new List<VlAvoidSpan>();
            if (opens == null || opens.Count == 0 || wins == null || bar.Ticks <= 0) return outp;
            foreach (var w in wins)
            {
                int lo = 0, hi = opens.Count;               // nến đầu có open + bar > A
                while (lo < hi) { int mid = (lo + hi) / 2; if (opens[mid] + bar > w.A) hi = mid; else lo = mid + 1; }
                if (lo >= opens.Count || opens[lo] >= w.B) continue;
                int k = lo;
                while (k + 1 < opens.Count && opens[k + 1] < w.B) k++;
                outp.Add(new VlAvoidSpan { First = opens[lo], Last = opens[k], Label = w.Label });
            }
            return outp;
        }

        /// <summary>Feed JSON Forex Factory (mảng object, giá trị là chuỗi) ⇒ chỉ tin USD mức "High" có giờ cụ thể.</summary>
        public static List<VlNews> ParseFf(string json)
        {
            var res = new List<VlNews>();
            if (string.IsNullOrEmpty(json)) return res;
            int i = 0;
            while (true)
            {
                int s = json.IndexOf('{', i); if (s < 0) break;
                int e = json.IndexOf('}', s); if (e < 0) break;
                var f = Fields(json.Substring(s + 1, e - s - 1));
                i = e + 1;
                if (Get(f, "country") != "USD" || Get(f, "impact") != "High") continue;
                if (!DateTimeOffset.TryParse(Get(f, "date"), CultureInfo.InvariantCulture, DateTimeStyles.None, out var dto)) continue;
                res.Add(new VlNews { Utc = DateTime.SpecifyKind(dto.UtcDateTime, DateTimeKind.Utc), Title = Get(f, "title").Trim() });
            }
            res.Sort((a, b) => a.Utc.CompareTo(b.Utc));
            return res;
        }

        /// <summary>Gộp lịch cũ + lịch mới (trùng giờ + tên thì bỏ), bỏ tin cũ hơn KeepDays ngày so với nowUtc.</summary>
        public static List<VlNews> Merge(IList<VlNews> a, IList<VlNews> b, DateTime nowUtc)
        {
            var seen = new HashSet<string>(); var res = new List<VlNews>();
            foreach (var src in new[] { a, b })
                if (src != null)
                    foreach (var e in src)
                        if (e.Utc >= nowUtc.AddDays(-KeepDays) && seen.Add(e.Utc.Ticks + "|" + e.Title)) res.Add(e);
            res.Sort((x, y) => x.Utc.CompareTo(y.Utc));
            return res;
        }

        /// <summary>File lịch tích luỹ: mỗi dòng "yyyy-MM-ddTHH:mm:ssZ|tên tin".</summary>
        public static string Save(IList<VlNews> news)
        {
            var sb = new StringBuilder();
            foreach (var e in news) sb.Append(e.Utc.ToString("yyyy-MM-ddTHH:mm:ss", CultureInfo.InvariantCulture)).Append("Z|").Append(e.Title.Replace('|', '/').Replace('\n', ' ')).Append('\n');
            return sb.ToString();
        }

        public static List<VlNews> Load(string txt)
        {
            var res = new List<VlNews>();
            if (string.IsNullOrEmpty(txt)) return res;
            foreach (var line in txt.Split('\n'))
            {
                int k = line.IndexOf('|'); if (k < 20) continue;
                if (!DateTime.TryParseExact(line.Substring(0, 20), "yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture,
                        DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out var t)) continue;
                res.Add(new VlNews { Utc = DateTime.SpecifyKind(t, DateTimeKind.Utc), Title = line.Substring(k + 1).TrimEnd('\r') });
            }
            return res;
        }

        private static string Get(Dictionary<string, string> d, string k) => d.TryGetValue(k, out var v) ? v : "";

        private static Dictionary<string, string> Fields(string obj)
        {
            var d = new Dictionary<string, string>(); int i = 0;
            while (i < obj.Length)
            {
                string k = Str(obj, ref i); if (k == null) break;
                int c = obj.IndexOf(':', i); if (c < 0) break;
                i = c + 1;
                string v = Str(obj, ref i);
                d[k] = v ?? "";
                if (v == null) break;
            }
            return d;
        }

        private static string Str(string s, ref int i)
        {
            while (i < s.Length && s[i] != '"') i++;
            if (i >= s.Length) return null;
            i++;
            var sb = new StringBuilder();
            while (i < s.Length && s[i] != '"')
            {
                if (s[i] == '\\' && i + 1 < s.Length) { char n = s[++i]; sb.Append(n == 'n' ? ' ' : n); }
                else sb.Append(s[i]);
                i++;
            }
            i++;
            return sb.ToString();
        }
    }
    // ========================================================================
    //  BÁO CHẠM ZONE QUA TELEGRAM: zone (hộp kéo dài sang phải) = vùng canh vào lệnh.
    //  Giá đi từ TRÊN xuống chạm zone ⇒ canh MUA (hỗ trợ); từ DƯỚI lên ⇒ canh BÁN (kháng cự).
    //  Mỗi lần chạm 1 tin; báo lại chỉ khi giá đã ra khỏi zone và đã qua ReArmMin phút kể từ tin trước.
    //  Lúc mới thấy zone mà giá đang nằm trong zone ⇒ chưa báo (chờ giá ra rồi quay lại).
    // ========================================================================
    public sealed class VlZoneHit { public VlShape Zone; public int Side; public DateTime Utc; }

    public sealed class VlZoneAlert
    {
        public const int ReArmMin = 15;
        private sealed class St { public double Lo, Hi; public bool Armed; public int Side; public DateTime Last = DateTime.MinValue; }
        private readonly Dictionary<long, St> _st = new();
        private double _prev = double.NaN;

        /// <summary>Phía hiện tại của zone với giá: +1 canh mua (giá trên zone), −1 canh bán (giá dưới), 0 chưa biết.</summary>
        public int SideOf(VlShape z) => z != null && _st.TryGetValue(z.Id, out var st) ? st.Side : 0;

        public static int SideNow(double lo, double hi, double price) => price > hi ? 1 : price < lo ? -1 : 0;

        /// <summary>Một nhịp giá mới (live). Đoạn [giá trước, giá này] giao zone đang canh ⇒ báo.</summary>
        public List<VlZoneHit> Step(IEnumerable<VlShape> shapes, double price, DateTime nowUtc)
        {
            var hits = new List<VlZoneHit>();
            if (double.IsNaN(price) || double.IsInfinity(price)) return hits;
            double prev = double.IsNaN(_prev) ? price : _prev;
            double a = Math.Min(prev, price), b = Math.Max(prev, price);
            var seen = new HashSet<long>();
            foreach (var z in shapes)
            {
                if (z.Kind != VlShapeKind.Zone || z.Pts.Count < 2) continue;
                if (Math.Min(z.Pts[0].T.Ticks, z.Pts[1].T.Ticks) > nowUtc.Ticks) continue;     // zone vẽ ở tương lai: chưa canh
                double lo = z.Lo, hi = z.Hi;
                seen.Add(z.Id);
                if (!_st.TryGetValue(z.Id, out var st) || st.Lo != lo || st.Hi != hi)
                {
                    // zone mới / vừa kéo đổi biên: canh lại theo giá hiện tại
                    int sd = SideNow(lo, hi, price);
                    _st[z.Id] = new St { Lo = lo, Hi = hi, Armed = sd != 0, Side = sd != 0 ? sd : (st?.Side ?? 0), Last = st?.Last ?? DateTime.MinValue };
                    continue;
                }
                if (st.Armed && a <= hi && b >= lo)
                {
                    int side = prev > hi ? 1 : prev < lo ? -1 : st.Side;
                    st.Armed = false; st.Last = nowUtc; st.Side = side;
                    hits.Add(new VlZoneHit { Zone = z, Side = side, Utc = nowUtc });
                    continue;
                }
                int s2 = SideNow(lo, hi, price);
                if (s2 != 0)
                {
                    st.Side = s2;
                    if (!st.Armed && (nowUtc - st.Last).TotalMinutes >= ReArmMin) st.Armed = true;
                }
            }
            foreach (var id in new List<long>(_st.Keys)) if (!seen.Contains(id)) _st.Remove(id);
            _prev = price;
            return hits;
        }

        public static string SideText(int side) => side > 0 ? "Canh mua" : side < 0 ? "Canh bán" : "";

        /// <summary>Nhãn trên chart: "Canh mua · HVN + VWAP" (phía chưa rõ thì chỉ ghi chú).</summary>
        public static string Label(int side, string text)
        {
            string a = SideText(side), b = (text ?? "").Replace("\n", " · ").Trim();
            return a.Length == 0 ? b : b.Length == 0 ? a : a + " · " + b;
        }

        public static string AlertText(string sym, VlShape z, int side, Func<double, string> fmt)
        {
            string dir = side > 0 ? "từ trên xuống → canh mua" : side < 0 ? "từ dưới lên → canh bán" : "";
            string t = "🔔 " + (sym ?? "") + ": giá chạm zone " + fmt(z.Lo) + "–" + fmt(z.Hi) + (dir.Length > 0 ? " " + dir : "");
            if (!string.IsNullOrWhiteSpace(z.Text)) t += "\n📝 " + z.Text.Trim();
            return t;
        }

        /// <summary>Khoá chống gửi trùng (nhiều chart cùng mã): mã + zone + phút chạm.</summary>
        public static string Key(string sym, VlZoneHit h)
        {
            var sb = new StringBuilder();
            foreach (char c in (sym ?? "") + "_" + h.Zone.Id + "_" + h.Utc.ToString("yyyyMMddHHmm", CultureInfo.InvariantCulture))
                sb.Append(char.IsLetterOrDigit(c) || c == '_' ? c : '_');
            return sb.ToString();
        }
    }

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

        public static string SpeechText(string sym, VlShape z, int side, Func<double, string> fmt)
        {
            string t = SpeakSym(sym) + " chạm zone " + fmt(z.Lo) + " đến " + fmt(z.Hi);
            string d = VlZoneAlert.SideText(side).ToLowerInvariant();
            if (d.Length > 0) t += ", " + d;
            string note = (z.Text ?? "").Replace("\r", "").Replace("\n", ", ").Trim();
            if (note.Length > 60) note = note.Substring(0, 60);
            return note.Length > 0 ? t + ". " + note : t;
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
        public void Add(string text, DateTime nowUtc) => _q.Add((nowUtc, text));

        /// <summary>Số giây còn phải chờ trước cuộc kế tiếp (0 = gọi được ngay).</summary>
        public double WaitSec(DateTime nowUtc) => _last == DateTime.MinValue ? 0 : Math.Max(0, VlCall.GapSec - (nowUtc - _last).TotalSeconds);

        /// <summary>Lấy nội dung cuộc gọi kế tiếp (gộp, mới nhất trước) và ghi nhận giờ gọi; null = chưa tới lượt hoặc không còn gì.</summary>
        public string Take(DateTime nowUtc)
        {
            _q.RemoveAll(x => (nowUtc - x.at).TotalSeconds > VlCall.MaxAgeSec);
            if (_q.Count == 0 || WaitSec(nowUtc) > 0) return null;
            var parts = new List<string>();
            for (int i = _q.Count - 1; i >= 0 && parts.Count < VlCall.MaxJoin; i--) if (!parts.Contains(_q[i].text)) parts.Add(_q[i].text);
            _q.Clear(); _last = nowUtc;
            return string.Join(". ", parts);
        }
    }

    /// <summary>Lấy token bot + chat id Telegram mà người dùng đã điền ở indicator khác (lưu trong file workspace Optimus):
    /// cặp (giá trị dạng token, rồi ô "Chat ID" ngay sau) xuất hiện nhiều nhất.</summary>
    public static class VlTele
    {
        private static readonly System.Text.RegularExpressions.Regex Rx = new System.Text.RegularExpressions.Regex(
            @"<Value>(\d{6,12}:[A-Za-z0-9_-]{30,})</Value>\s*</Item>\s*<Item>\s*<Name>Chat ID</Name>\s*<Type>[^<]*</Type>\s*<Value>(-?\d{3,20})</Value>",
            System.Text.RegularExpressions.RegexOptions.CultureInvariant);

        public static (string token, string chat) Extract(IEnumerable<string> xmls)
        {
            var cnt = new Dictionary<string, int>();
            foreach (var x in xmls)
                if (!string.IsNullOrEmpty(x))
                    foreach (System.Text.RegularExpressions.Match m in Rx.Matches(x))
                    {
                        string k = m.Groups[1].Value + "\n" + m.Groups[2].Value;
                        cnt[k] = cnt.TryGetValue(k, out var c) ? c + 1 : 1;
                    }
            string best = null; int bc = 0;
            foreach (var kv in cnt) if (kv.Value > bc || (kv.Value == bc && string.CompareOrdinal(kv.Key, best) < 0)) { best = kv.Key; bc = kv.Value; }
            if (best == null) return ("", "");
            int i = best.IndexOf('\n');
            return (best.Substring(0, i), best.Substring(i + 1));
        }
    }
}
