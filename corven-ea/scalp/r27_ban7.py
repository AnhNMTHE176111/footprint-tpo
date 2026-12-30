# -*- coding: utf-8 -*-
"""Vòng 27 — đo BẢN 7: tín hiệu (v7.py) + bối cảnh (bc7.py), dựng theo nhận xét của người học trên 23 lệnh (nhan-xet-lenh-v6-vong4.csv). SPEC-BAN7.md.
CHỈ NQ, CHỈ giai đoạn học. Chỉ đo: không dòng nào ở đây là luật đã kiểm định.
    python r27_ban7.py            # ghi out/ban7_do.txt (khoảng 1 phút)

Bảng lệnh = v7.bang_review(D, P, m): MỌI tín hiệu kèm bối cảnh, mỗi tín hiệu một lệnh; "bản 7" = các lệnh có nhom thuộc bc7.VAO7.
Số thứ tự lệnh = số dòng của bảng đó + 1 (trùng với trang out/xem_lenh_v7.html).

CA KIỂM (tham số của bản 7 được chọn để tái hiện các ca này, không chọn theo tỉ lệ thắng):
  BO_LO    8 lệnh người học chỉ ra là bỏ lỡ: nến xác nhận (giờ VN), phía, bối cảnh phải ra.
  HUONG    21 lệnh bản 6 (vòng 6) người học đã chấm hướng tại zone: số lệnh bản 6 → bối cảnh bản 7 phải ra ('zone' = đảo chiều, được vào;
           'zone_tiep' = đi tiếp qua zone, không vào).
  NGOAI_LE lệnh 561: người học chấm "vào lệnh chính xác" nhưng theo luật ghé zone là lệnh đi tiếp. Ghi nhận, không sửa luật theo một ca.
  DA_CHAM  25 lệnh của trang bản 6 được nhắc trong nhận xét vòng 4 (23 lệnh có nhận xét + lệnh 563, 564): phải còn trong bảng của bản 7, hoặc được
           thay bằng lệnh xác nhận sớm hơn của CÙNG nến trap (hàm kiem_cu).

BỐN GIẢ THUYẾT (H1 – H3 viết ở đây TRƯỚC lần chạy đầu tiên, chép lại ở SPEC-BAN7.md mục 5; H4 ghi sau khi đã đo thử nên không tính là giả thuyết viết trước):
  H1  Tại zone, lệnh đảo chiều thắng nhiều hơn lệnh đi tiếp.
  H2  Các lệnh bóng trap có thêm nhờ luật nới không kém các lệnh bóng trap sẵn có.
  H3  Bản 7 (các bối cảnh được vào) có R mỗi lệnh cao hơn bản 6 vòng 6.
  H4  Retest zone đã phá (không cần bóng) thắng trên mức hoà vốn.
Mục 2d (đối chiếu với cách gọi "đảo chiều" của r25) thêm vào SAU khi thấy H1 trái với KET-QUA.md mục 4m: chỉ để hiểu vì sao hai lần đo ngược dấu."""
import os, sys, types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import bc, bc7, gio, rv, trap, v2, v5, v6, v7
import r21_boi_canh as rb
from r1_mo_sl import dedup
from trap import data
pd.set_option('display.width', 360); pd.set_option('display.max_rows', 600); pd.set_option('display.max_colwidth', 130)
HERE = os.path.dirname(os.path.abspath(__file__))
CU = dict(wick=v6.WICK_CF, kill=1, res=v5.N_RES, tu=False, hai=False)        # luật bóng trap của bản 6, viết bằng công tắc của v7.trap_c7
BO_LO = (('2026-06-18 14:06', -1, 'khac', 'lệnh 1: "entry từ nến 14h06"'),
         ('2026-07-02 06:00', -1, 'zone', 'lệnh 557: CVD phân kỳ ở hai đỉnh 05:36 và 05:58'),
         ('2026-07-02 07:46', 1, 'zone', 'lệnh 561: trap 07:44, entry được ở cây 07:46'),
         ('2026-07-02 09:16', -1, 'zone', 'lệnh 566: trap 09:15, entry được ở 09:16'),
         ('2026-07-02 11:50', 1, 'zone', 'lệnh 573: trap 11:49, entry ngay sau 11:50 hoặc 11:51'),
         ('2026-07-02 12:01', 1, 'zone', 'lệnh 576: nến 12:01 có trap sell + đóng mạnh'),
         ('2026-07-02 16:00', -1, 'zone', 'lệnh 588: trap 15:58, entry tại 16:00'),
         ('2026-07-02 19:02', 1, 'zone', 'lệnh 600: phá zone khá xa rồi quay lại test 19:02'))
HUONG = ((496, 'zone_tiep'), (497, 'zone'), (556, 'zone'), (557, 'zone_tiep'), (558, 'zone'), (563, 'zone_tiep'), (564, 'zone_tiep'), (566, 'zone'),
         (567, 'zone'), (573, 'zone_tiep'), (574, 'zone_tiep'), (576, 'zone_tiep'), (588, 'zone'), (592, 'zone'), (598, 'zone'), (600, 'zone'),
         (601, 'zone'), (608, 'zone'), (611, 'zone_tiep'), (620, 'zone'), (1027, 'zone_tiep'))
NGOAI_LE = ((561, 'zone'),)
DA_CHAM = (1, 5, 6, 496, 497, 556, 557, 558, 561, 563, 564, 566, 567, 573, 574, 576, 588, 592, 598, 600, 601, 608, 611, 620, 1027)
PK_CU = (('2026-06-18 21:49', 1, '2026-06-18 21:48', '2026-06-18 21:24', 1), ('2026-06-18 20:58', 0, '2026-06-18 20:58', '2026-06-18 20:44', 2),
         ('2026-06-19 05:44', 0, None, None, 0)) + tuple((f'2026-06-19 02:{mm}', 1, None, None, 0) for mm in range(26, 33))      # ca kiểm phân kỳ của SPEC-BAN6 mục 3.5
PK_MOI = ('2026-07-02 06:00', 1, '2026-07-02 05:58', '2026-07-02 05:36', 1)
VT = (('giá đóng trong zone', 'trong'), ('giá đóng đã xuyên qua zone', 'qua'), ('giá đóng còn ở phía giá tới', 'truoc'))


def nen(D, s):
    """'2026-07-02 06:00' (giờ VN) -> chỉ số nến M1."""
    t = int(pd.Timestamp(s).timestamp()) - 7 * 3600
    i = int(np.searchsorted(D.t, t))
    assert D.t[i] == t, s
    return i


def dong(B, T, nm):
    """Một dòng số đo + cột dat: thắng trên hoà vốn ở nửa đầu / nửa sau / cận dưới khoảng 90 % của R trên 0."""
    r = rv.line(B, T, nm)
    for k in ('wr_sure', 'wr_hi', 'R_hi', 'het_gio'):
        r.pop(k, None)
    if len(T):
        h1 = B.D.sess[T.i_sig.values] <= B.mid
        hv, w = ((1 + trap.COST / T.s) / (1 + v2.RR)).values, T.res_p.values == 1
        r['dat'] = ''.join('x' if k else '.' for k in [k.any() and w[k].mean() > hv[k].mean() for k in (h1, ~h1)] + [rv.boot(B.D, T)[0] > 0])
    return r


def bang(B, ds):
    """Bảng số đo; nhóm không có lệnh nào thì bỏ dòng."""
    return pd.DataFrame([dong(B, T, nm) for nm, T in ds if len(T)]).round(3).to_string(index=False).replace('NaN', '   ')


def hieu(D, A, C, k=2000, seed=7):
    """A trừ C: chênh tỉ lệ thắng và chênh R mỗi lệnh, kèm khoảng 90 % (bốc lại nguyên phiên, hai bên cùng một lần bốc)."""
    if len(A) < 20 or len(C) < 20:
        return 'mẫu dưới 20 lệnh, không so'
    u = np.union1d(D.sess[A.i_sig.values], D.sess[C.i_sig.values])
    ix = np.random.default_rng(seed).integers(0, len(u), (k, len(u)))

    def tb(T, x):
        q = np.searchsorted(u, D.sess[T.i_sig.values])
        s, n = np.bincount(q, x, len(u)), np.bincount(q, minlength=len(u))
        return s[ix].sum(1) / np.maximum(n[ix].sum(1), 1)
    out = []
    for ten, f, don in (('thắng', lambda T: (T.res_p.values == 1).astype(float), 100), ('R', lambda T: T.R_p.values.astype(float), 1)):
        d = tb(A, f(A)) - tb(C, f(C)); lo, hi = np.percentile(d, [5, 95]) * don
        x = (f(A).mean() - f(C).mean()) * don
        out.append(f'{ten} {x:+.1f} điểm phần trăm (90 %: {lo:+.1f}..{hi:+.1f})' if don == 100 else f'{ten} {x:+.3f} (90 %: {lo:+.2f}..{hi:+.2f})')
    return '; '.join(out)


def chay(D, P, m, N, base, cv=v7.CV_BACK, rtz=True, **trap_kw):
    """Bảng lệnh đã chấm của một biến thể tín hiệu, bối cảnh bản 7, luật giờ cấm như bản 7."""
    S = v7.boi_canh(D, P, v7.signals7(D, P, m, base=base, cv_back=cv, trap_kw=trap_kw, rtz=rtz, Z=N.Z), N)
    S['moc_cam'] = v6._moc_cam(D, S, True)
    return v7.trades7(D, S).reset_index(drop=True)


def khoa(T):
    return set(zip(T.i_sig.values.tolist(), T.side.values.tolist()))


def co_lenh(D, T, ca=BO_LO):
    """Chuỗi '14:06✓ 06:00✗ …': từng lệnh bỏ lỡ có trong bảng T (đúng nến xác nhận, đúng phía) hay không."""
    k = khoa(T)
    return ' '.join(s[11:] + ('✓' if (nen(D, s), sd) in k else '✗') for s, sd, *_ in ca)


def kiem_huong(D, P, T6, T7, N, kx=bc7.KX):
    """-> danh sách (tên, mong đợi, thực tế) của 22 lệnh bản 6 đã chấm hướng (kể cả ngoại lệ) + 7 lệnh bỏ lỡ tại zone, xếp bối cảnh với kx."""
    q = [n - 1 for n, _ in HUONG + NGOAI_LE]
    X = bc7.context7(D, P, T6.iloc[q][['side', 'i_k0', 'i_sig', 's0']].reset_index(drop=True), N=N, kx=kx)
    out = [(f'lệnh {n} bản 6', w, g) for (n, w), g in zip(HUONG + NGOAI_LE, X.nhom.values)]
    for s, sd, w, _ in BO_LO:
        if w != 'zone':
            continue
        x = T7[(T7.i_sig == nen(D, s)) & (T7.side == sd)]
        g = bc7.context7(D, P, x[['side', 'i_k0', 'i_sig', 's0']].reset_index(drop=True), N=N, kx=kx).nhom.values[0] if len(x) else 'không có lệnh'
        out.append((f'bỏ lỡ {s[5:]}', w, g))
    return out


def kiem_cu(T6, T7, ds=DA_CHAM):
    """Từng lệnh bản 6 đã được nhận xét nằm ở đâu trong bảng bản 7 -> danh sách (số lệnh bản 6, dòng của T7 hoặc −1, số nến xác nhận sớm hơn).
    Cùng nến xác nhận + cùng phía → sớm hơn 0 nến. Không còn: tìm lệnh bóng trap cùng phía, cùng nến trap gần nhất, xác nhận sớm hơn."""
    k7 = {k: x for x, k in enumerate(zip(T7.i_sig.values.tolist(), T7.side.values.tolist()))}
    out = []
    for n in ds:
        w = T6.iloc[n - 1]
        x = k7.get((int(w.i_sig), int(w.side)), -1)
        if x < 0 and w.is_trap:
            c = np.flatnonzero(T7.is_trap.values & (T7.side.values == w.side) & (T7.k_TRAPB.values == w.k_TRAPB) & (T7.i_sig.values < w.i_sig))
            x = int(c[-1]) if len(c) else -1
        out.append((n, x, int(w.i_sig - T7.i_sig.values[x]) if x >= 0 else 0))
    return out


def kiem_phan_ky(D, P, cb):
    """Ca kiểm phân kỳ với cv_back = cb -> (số ca cũ đúng, tổng số ca cũ, ca mới 06:00 đúng không)."""
    E, R, T, _ = v6.div_state(P, cv_back=cb)

    def dung(s, u, e, p, t):
        j = nen(D, s)
        return T[j, u] == t and (t == 0 or (E[j, u], R[j, u]) == (nen(D, e), nen(D, p)))
    return sum(dung(*c) for c in PK_CU), len(PK_CU), bool(dung(*PK_MOI))


def doi_chung(B, N):
    """Mọi "nến xác nhận bất kỳ" của giai đoạn học (v2._cf; stop-loss qua râu xa nhất của 2 nến cuối thêm 1 điểm), cùng luật giờ cấm và cùng giới
    hạn stop-loss dưới 30 điểm, kèm cột ghé zone của bc7."""
    T = rb.doi_chung(B)
    T = gio.ap(B.D, T[T.s < v6.S_CAP].reset_index(drop=True), cost=trap.COST)
    V = bc7.zone7(N.Z, B.P, T[['side', 'i_k0', 'i_sig']], B.D.seg)
    return pd.concat([T, V], axis=1)


def muc_zone(B, T, ten):
    """Các dòng của mục 2 cho một bảng lệnh có cột zv_*."""
    tz = (T.zv_id.values >= 0); dc = T.zv_dc.values; vt = T.zv_vt.values; rt = T.zv_rt.values
    ds = [(f'{ten}: tại zone, ĐẢO CHIỀU', T[tz & dc])] + [('    ' + t, T[tz & dc & (vt == k)]) for t, k in VT]
    ds += [('    lần quay lại đầu tiên sau khi zone bị phá', T[tz & dc & rt]), ('    các lần ghé khác', T[tz & dc & ~rt])]
    if 'is_trap' in T:
        tr = T.is_trap.values; rz = T.is_rtz.values if 'is_rtz' in T else np.zeros(len(T), bool)
        ds += [('    có bóng trap', T[tz & dc & tr]), ('    không bóng trap (năm loại cũ)', T[tz & dc & ~tr & ~(rz & (T.sl_src.values == 'r'))]),
               ('    chỉ có retest zone đã phá', T[tz & dc & rz & (T.sl_src.values == 'r')])]
    ds += [(f'{ten}: tại zone, ĐI TIẾP', T[tz & ~dc])] + [('    ' + t, T[tz & ~dc & (vt == k)]) for t, k in VT]
    ds += [('    lần quay lại đầu tiên sau khi zone bị phá', T[tz & ~dc & rt]), ('    các lần ghé khác', T[tz & ~dc & ~rt]), (f'{ten}: không tại zone', T[~tz])]
    return bang(B, ds) + '\n  Đảo chiều trừ đi tiếp: ' + hieu(B.D, T[tz & dc], T[tz & ~dc])


def _a25(P, T):
    """Nhãn của từng lệnh theo cách của r25 (KET-QUA.md mục 4m): cụm nến chạm zone, zone không xa hơn stop-loss, phía giá tới = nến đóng ngoài
    zone gần nhất trong 20 nến trước cụm → 'đảo chiều' / 'đi tiếp' / 'ở trong zone' (20 nến trước đều đóng trong zone) / 'không tại zone'."""
    import r25_zone_dao_chieu as r25
    a = r25.nhan(P, T).dc.values
    return np.select([np.isin(a, ('chuẩn', 'rộng')), a == 'đi tiếp', a == 'trong zone'], ['đảo chiều', 'đi tiếp', 'ở trong zone'], 'không tại zone')


def nhan_r25(P, T):
    """Hai cách gọi "đảo chiều tại zone" trên cùng một bảng lệnh -> (A, G), mỗi lệnh một nhãn.
    A — cách 20 nến của r25 (_a25). G — luật ghé zone của bc7 (cột zv_id, zv_dc) → 'đảo chiều' / 'đi tiếp' / 'không tại zone'."""
    G = np.where(T.zv_id.values < 0, 'không tại zone', np.where(T.zv_dc.values.astype(bool), 'đảo chiều', 'đi tiếp'))
    return _a25(P, T), G


def kiem_huong_r25(D, P, T6, T7):
    """29 lần chấm hướng của người học, xếp theo cách 20 nến của r25 -> danh sách (tên, mong đợi, thực tế) như kiem_huong."""
    doi = {'đảo chiều': 'zone', 'đi tiếp': 'zone_tiep'}
    a6, a7 = _a25(P, T6), _a25(P, T7)
    out = [(f'lệnh {n} bản 6', w, doi.get(a6[n - 1], a6[n - 1])) for n, w in HUONG + NGOAI_LE]
    for s, sd, w, _ in BO_LO:
        if w == 'zone':
            x = np.flatnonzero((T7.i_sig.values == nen(D, s)) & (T7.side.values == sd))
            out.append((f'bỏ lỡ {s[5:]}', w, doi.get(a7[x[0]], a7[x[0]]) if len(x) else 'không có lệnh'))
    return out


def doi_chieu_r25(B, T):
    """Bảng chéo của nhan_r25: hàng = cách của r25, cột = luật ghé zone; mỗi ô = số lệnh (tỉ lệ thắng). Dòng cuối: đảo chiều trừ đi tiếp theo r25."""
    A, G = nhan_r25(B.P, T)
    w = T.res_p.values == 1
    o = lambda k: f'{k.sum()} ({100 * w[k].mean():.1f} %)' if k.any() else '0'
    cot = ('đảo chiều', 'đi tiếp', 'không tại zone')
    L = [f'  {"cách 20 nến ↓ · luật ghé zone →":34s}' + ''.join(f'{c:>18s}' for c in cot + ('cộng',))]
    for r in ('đảo chiều', 'đi tiếp', 'ở trong zone', 'không tại zone'):
        L.append(f'  {r:34s}' + ''.join(f'{o((A == r) & (G == c)):>18s}' for c in cot) + f'{o(A == r):>18s}')
    L.append(f'  {"cộng":34s}' + ''.join(f'{o(G == c):>18s}' for c in cot) + f'{o(np.ones(len(T), bool)):>18s}')
    L.append('  Cách 20 nến, đảo chiều trừ đi tiếp: ' + hieu(B.D, T[A == 'đảo chiều'], T[A == 'đi tiếp']))
    return '\n'.join(L)


def bao_cao():
    """Toàn bộ nội dung của out/ban7_do.txt (một chuỗi, chưa có dấu xuống dòng cuối)."""
    D = data.load('NQ'); m = data.split_mask(D, 'DEV'); ses = np.unique(D.sess[m])
    P6, P7 = v6.prep(D), v7.prep(D)
    B = types.SimpleNamespace(D=D, P=P7, m=m, days=len(ses), mid=np.median(ses))
    N = bc.Nguon(D); base = v6.base6(D, P6)
    T6 = v6.bang_review(D, P6, m, N)[1].reset_index(drop=True)
    S7, T7 = v7.bang_review(D, P7, m, N); T7 = T7.reset_index(drop=True)
    run = lambda P=P7, **kw: chay(D, P, m, N, base, **kw)
    T0 = run(P6, cv=1, rtz=False, **CU)                                        # tín hiệu bản 6, bối cảnh bản 7
    assert khoa(T0) == khoa(T6) and len(T0) == len(T6), 'công tắc CU không ra đúng tín hiệu bản 6'
    vao6, vao7, vao0 = T6[T6.nhom.isin(bc.VAO3)], T7[T7.nhom.isin(bc7.VAO7)], T0[T0.nhom.isin(bc7.VAO7)]
    chi_rt = T7.is_rtz.values & (T7.sl_src.values == 'r')
    out = [f'BẢN 7 = BẢN 6 SỬA THEO NHẬN XÉT VÒNG 4 (23 lệnh có nhận xét). NQ, giai đoạn học: {B.days} phiên. R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh (trừ dòng ghi khác).',
           'wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 % (bốc lại theo phiên); thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           'dat = ba dấu: thắng trên hoà vốn ở nửa đầu / ở nửa sau / cận dưới khoảng 90 % của R trên 0 (x = đạt). "Có dấu hiệu" cần cả ba.',
           'Tham số của bản 7 chọn theo ca kiểm (mục 5), không theo các bảng dưới đây.',
           f'\n0. BẢN 6 → BẢN 7 ({len(S7)} tín hiệu, {len(T7)} lệnh chấm được; {len(vao7)} lệnh thuộc bản 7)',
           bang(B, [('BẢN 6 vòng 6 (ba bối cảnh được vào của bc.py)', vao6), ('    có bóng trap', vao6[vao6.is_trap]), ('    không bóng trap', vao6[~vao6.is_trap]),
                    ('tín hiệu bản 6, bối cảnh bản 7 (chỉ đổi bối cảnh)', vao0),
                    ('BẢN 7 (tín hiệu mới + bối cảnh mới)', vao7), ('    có bóng trap', vao7[vao7.is_trap]),
                    ('    không bóng trap (năm loại cũ)', vao7[~vao7.is_trap & ~chi_rt[vao7.index]]), ('    chỉ có retest zone đã phá', vao7[chi_rt[vao7.index]]),
                    ('BẢN 7, một vị thế một lúc', vao7[dedup(vao7)]),
                    ('mọi tín hiệu bản 6 (chưa lọc bối cảnh)', T6), ('mọi tín hiệu bản 7 (chưa lọc bối cảnh)', T7),
                    ('    có ở cả hai bản', T7[[k in khoa(T6) for k in zip(T7.i_sig, T7.side)]]), ('    chỉ bản 7 có', T7[[k not in khoa(T6) for k in zip(T7.i_sig, T7.side)]]),
                    ('    chỉ bản 6 có (bản 7 đã bỏ hoặc xác nhận sớm hơn)', T6[[k not in khoa(T7) for k in zip(T6.i_sig, T6.side)]])]),
           '  Bản 7 trừ bản 6 (các lệnh được vào): ' + hieu(D, vao7, vao6)]

    # ------------------------------------------------ 1. theo bối cảnh
    ds = []
    for k in bc7.NHOM7:
        x = T7[T7.nhom == k]; r = chi_rt[x.index]
        ds += [(bc7.TEN7[k] + ('' if k in bc7.VAO7 else '  [không vào]'), x), ('    có bóng trap', x[x.is_trap]), ('    không bóng trap (năm loại cũ)', x[~x.is_trap & ~r]),
               ('    chỉ có retest zone đã phá', x[r])]
    out += ['\n1. BẢN 7 THEO BỐI CẢNH × BẰNG CHỨNG', bang(B, [d for d in ds if len(d[1])])]

    # ------------------------------------------------ 2. tại zone
    C = doi_chung(B, N)
    out += ['\n2. TẠI ZONE: ĐẢO CHIỀU HAY ĐI TIẾP (luật ghé zone của bc7; "đảo chiều" = lệnh ngược hướng giá đã đi tới zone)',
            '2a. Tín hiệu bản 7', muc_zone(B, T7, 'bản 7'), '\n2b. Tín hiệu bản 6 (cùng luật ghé zone)', muc_zone(B, T0, 'bản 6'),
            '\n2c. Đối chứng: MỌI nến xác nhận bất kỳ (thân + delta thuận, đóng trong 40 % biên độ phía thuận; không cần bằng chứng nào)', muc_zone(B, C, 'đối chứng'),
            '\n2d. Cùng các lệnh bản 6, hai cách gọi "đảo chiều tại zone": cách của r25 (KET-QUA.md mục 4m, hướng giá trong 20 nến trước cụm) và luật ghé zone '
            'của bản 7. Ô = số lệnh (tỉ lệ thắng)', doi_chieu_r25(B, T0)]

    # ------------------------------------------------ 3. tách từng thay đổi (cộng dồn)
    V = [('0 tín hiệu bản 6', T0), ('1 + CVD của đỉnh lấy từ 3 nến trước', run(P6, rtz=False, **CU)),
         ('2 + bỏ cửa râu 1/3 của nến xác nhận trap', run(P6, rtz=False, **dict(CU, wick=1.0))),
         ('3 + bóng trap rộng (tâm hàng trong râu)', run(rtz=False, **dict(CU, wick=1.0))),
         ('4 + thò râu qua: đóng vượt mọi nến từ nến trap', run(rtz=False, **dict(CU, wick=1.0, res=v7.RES_TU_TRAP))),
         ('5 + nến trap tự xác nhận', run(rtz=False, **dict(CU, wick=1.0, res=v7.RES_TU_TRAP, tu=True))),
         ('6 + bóng trap ở râu ngắn của nến hai râu', run(rtz=False)), ('7 + retest zone đã phá (= bản 7)', T7)]
    ds, cu = [], None
    for ten, T in V:
        ds += [(ten + ' | mọi tín hiệu', T), ('    được vào', T[T.nhom.isin(bc7.VAO7)]), ('    tại zone (đảo chiều)', T[T.nhom == 'zone'])]
        if cu is not None:
            ds.append(('    lệnh mới so với dòng trên (mọi tín hiệu)', T[[k not in cu for k in zip(T.i_sig, T.side)]]))
        cu = khoa(T)
    out += ['\n3. TÁCH TỪNG THAY ĐỔI CỦA TÍN HIỆU (cộng dồn; bối cảnh luôn là của bản 7)', bang(B, ds),
            '  Lệnh bỏ lỡ có mặt ở từng bước:'] + [f'    {ten:52s} {co_lenh(D, T)}' for ten, T in V]

    # ------------------------------------------------ 4. bỏ từng thay đổi
    L = [('bản 7', T7), ('bỏ 1 (bóng trap như bản 5)', run(P6)), ('bỏ 2 (trả cửa râu 1/3 cho trap)', run(wick=v6.WICK_CF)),
         ('bỏ 3 (luật 10 nến của bản 5)', run(res=v5.N_RES)), ('bỏ 4 (không tự xác nhận)', run(tu=False)), ('bỏ 5 (nến hai râu chỉ tính râu dài)', run(hai=False)),
         ('bỏ 6 (CVD 1 nến)', run(cv=1)), ('bỏ 7 (không retest zone)', run(rtz=False)),
         ('THỬ THÊM: không huỷ nến trap (kill = 0)', run(kill=0)), ('THỬ THÊM: kill = 0, không retest zone', run(kill=0, rtz=False))]
    ds = []
    for ten, T in L:
        ds += [(ten + ' | được vào', T[T.nhom.isin(bc7.VAO7)]), ('    tại zone (đảo chiều)', T[T.nhom == 'zone'])]
    them = L[8][1]; them = them[them.nhom.isin(bc7.VAO7).values & np.array([k not in khoa(T7) for k in zip(them.i_sig, them.side)])]
    out += ['\n4. BỎ TỪNG THAY ĐỔI RA KHỎI BẢN 7, VÀ THỬ BỎ LUẬT HUỶ NẾN TRAP', bang(B, ds + [('các lệnh được vào mà chỉ kill = 0 mới có', them)]),
            '  Lệnh bỏ lỡ còn lại:'] + [f'    {ten:42s} {co_lenh(D, T)}' for ten, T in L]

    # ------------------------------------------------ 5. ca kiểm
    out.append('\n5. CA KIỂM\n5a. Tám lệnh người học chỉ ra là bỏ lỡ (nến xác nhận, giờ VN; giá của dữ liệu đã nối hợp đồng — trước 15/09 cao hơn giá trên trang 294 điểm)')
    for s, sd, w, ghi in BO_LO:
        x = T7[(T7.i_sig == nen(D, s)) & (T7.side == sd)]
        if len(x):
            r = x.iloc[0]
            out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} lệnh số {x.index[0] + 1:4d} · {bc7.TEN7[r.nhom]:24s} · {r.ten[:58]:58s} · vào {r.fill:.2f}, stop-loss {r.sl:.2f} ({r.s:.2f} điểm) · '
                       f'{"thắng" if r.res_p == 1 else "thua" if r.res_p == 2 else "hết giờ"} {r.R_p:+.2f}R · {"ĐÚNG" if r.nhom == w else "SAI bối cảnh (cần " + w + ")"}   ← {ghi}')
        else:
            out.append(f'  {s[5:]} {"buy " if sd > 0 else "sell"} KHÔNG CÓ LỆNH   ← {ghi}')
    K = kiem_huong(D, P7, T6, T7, N)
    out.append(f'5b. Hướng tại zone: {sum(w == g for _, w, g in K)} / {len(K)} phán đoán của người học được tái hiện (22 lệnh bản 6 đã chấm + 7 lệnh bỏ lỡ tại zone). Lệch:')
    out += [f'  {ten}: người học → {bc7.TEN7[w]}; bản 7 → {bc7.TEN7.get(g, g)}' for ten, w, g in K if w != g]
    K25 = kiem_huong_r25(D, P7, T6, T7)
    out.append(f'  Cùng {len(K25)} lần chấm, xếp theo cách 20 nến của r25 (KET-QUA.md mục 4m): tái hiện {sum(w == g for _, w, g in K25)} / {len(K25)}. Lệch: '
               + '; '.join(f'{ten} → {bc7.TEN7.get(g, g)}' for ten, w, g in K25 if w != g))
    KC = kiem_cu(T6, T7)
    out.append(f'5c. 25 lệnh của trang bản 6 được nhắc trong nhận xét: {sum(x >= 0 and d == 0 for _, x, d in KC)} lệnh còn nguyên (cùng nến xác nhận), '
               f'{sum(x >= 0 and d > 0 for _, x, d in KC)} lệnh nay xác nhận sớm hơn trên cùng nến trap, {sum(x < 0 for _, x, _ in KC)} lệnh mất')
    for n, x, d in KC:
        w = T6.iloc[n - 1]
        if x < 0:
            out.append(f'  lệnh {n} bản 6: KHÔNG CÒN trong bản 7')
            continue
        r = T7.iloc[x]
        kq = lambda t: f'{"thắng" if t.res_p == 1 else "thua" if t.res_p == 2 else "hết giờ"} {t.R_p:+.2f}R'
        out.append(f'  lệnh {n:4d} bản 6 ({bc.TEN3[w.nhom]}, {kq(w)}) → lệnh {x + 1:4d} bản 7 · {bc7.TEN7[r.nhom]}' + ('' if r.nhom in bc7.VAO7 else '  [không vào]')
                   + (f' · xác nhận sớm hơn {d} nến: vào {r.fill:.2f} thay vì {w.fill:.2f}, cùng stop-loss, {kq(r)}' if d and r.sl == w.sl else
                      f' · xác nhận sớm hơn {d} nến: vào {r.fill:.2f} thay vì {w.fill:.2f}, stop-loss {r.sl:.2f} thay vì {w.sl:.2f}, {kq(r)}' if d else ''))

    # ------------------------------------------------ 6. lưới tham số
    out.append('\n6. LƯỚI THAM SỐ\n6a. KX (giá đóng xa mép zone hơn KX lần chiều cao zone = đã ra xa). Tín hiệu giữ nguyên của bản 7, chỉ xếp lại bối cảnh')
    ds = []
    for kx in (0.5, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0):
        K = kiem_huong(D, P7, T6, T7, N, kx)
        X = bc7.context7(D, P7, T7[['side', 'i_k0', 'i_sig', 's0']], N=N, kx=kx)
        ds += [(f'KX = {kx:g}: khớp {sum(w == g for _, w, g in K)} / {len(K)} | tại zone, đảo chiều', T7[(X.nhom == 'zone').values]), ('    tại zone, đi tiếp', T7[(X.nhom == 'zone_tiep').values])]
    out.append(bang(B, ds))
    out.append('6b. CV_BACK (CVD của một đỉnh lấy từ CV_BACK nến trước đỉnh)')
    cf = v6.cf6(P7)
    for cb in (1, 2, 3, 5):
        a, n, moi = kiem_phan_ky(D, P7, cb)
        E = v6.div_c(P7, cf, cv_back=cb); E = E[m[E.i_sig.values]]
        out.append(f'  CV_BACK = {cb}: ca kiểm cũ của SPEC-BAN6 mục 3.5 đúng {a} / {n}; ca mới sell 06:00 ngày 02/07 {"ĐÚNG" if moi else "sai"}; '
                   f'{len(E)} ứng viên phân kỳ (kiểu một {(E.d_type == 1).sum()}, kiểu hai {(E.d_type == 2).sum()})')
    ds = []
    for buf in (0.25, 1.0, 2.0):
        T = T7 if buf == trap.BUF else run(buf=buf)
        ds += [(f'đệm {buf:g} điểm | bản 7 có bóng trap, được vào', T[T.nhom.isin(bc7.VAO7) & T.is_trap]), ('    tại zone (đảo chiều), có bóng trap', T[(T.nhom == 'zone') & T.is_trap])]
    out += ['6c. Đệm của stop-loss sau bóng trap (lệnh 556: "bóng ở 30093 thì SL ở 30094 hoặc 30095"; đệm 0,25 = ngay sau mép hàng của bóng)', bang(B, ds)]

    # ------------------------------------------------ 7. giả thuyết
    z = T7[T7.zv_id.values >= 0]
    them = T7[T7.is_trap.values & np.array([k not in khoa(T6) for k in zip(T7.i_sig, T7.side)])]
    cu = T7[T7.is_trap.values & np.array([k in khoa(T6) for k in zip(T7.i_sig, T7.side)])]
    rt = T7[chi_rt]
    out += ['\n7. BỐN GIẢ THUYẾT',
            '  H1 (tại zone, đảo chiều thắng nhiều hơn đi tiếp) — đảo chiều trừ đi tiếp, tín hiệu bản 7: ' + hieu(D, z[z.zv_dc], z[~z.zv_dc]),
            '     cùng phép so trên tín hiệu bản 6: ' + hieu(D, T0[(T0.zv_id >= 0) & T0.zv_dc], T0[(T0.zv_id >= 0) & ~T0.zv_dc]),
            '     cùng phép so trên mọi nến xác nhận bất kỳ: ' + hieu(D, C[(C.zv_id >= 0) & C.zv_dc], C[(C.zv_id >= 0) & ~C.zv_dc]),
            f'  H2 (lệnh bóng trap có thêm không kém lệnh bóng trap sẵn có) — {len(them)} lệnh có thêm trừ {len(cu)} lệnh có ở cả hai bản: ' + hieu(D, them, cu),
            '  H3 (bản 7 có R cao hơn bản 6 vòng 6) — bản 7 trừ bản 6: ' + hieu(D, vao7, vao6),
            '  H4 (retest zone đã phá thắng trên hoà vốn):', bang(B, [('chỉ có retest zone đã phá', rt), ('    được vào', rt[rt.nhom.isin(bc7.VAO7)])])]
    return '\n'.join(out)


def main():
    s = bao_cao()
    with open(os.path.join(HERE, 'out', 'ban7_do.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
