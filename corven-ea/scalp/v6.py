# -*- coding: utf-8 -*-
"""Bản 6 (2026-12-28) — tín hiệu (mục 3 của SPEC-BAN6.md) và phần ghép với bối cảnh của bc.py (mục 6). Chỉ NQ, nến M1.
Số đo: r21_tin_hieu.py → out/ban6_tin_hieu.txt (vòng 1, tham số cũ, chưa có bối cảnh); r22_ban6.py → out/ban6_do.txt (bản ghép).

MỘT LỆNH = bằng chứng một bên thất bại → nến xác nhận → market ở giá mở nến kế → stop-loss theo cấu trúc → đích gấp đôi.
  a. Bóng trap (trap_c)             như bản 5, thêm cửa râu cho nến xác nhận; không cần nến xác nhận nổ bóng.
  b. Phân kỳ CVD (div_c)            trên hai đỉnh (đáy) nhỏ liền nhau của cau_truc.swings; kiểu một / kiểu hai.
  c. Kiệt sức (exh_c)               nến setup như v2.k_exh, khung M1 và M5.
  d. Hấp thụ theo bóng (abs_c)      như v5._ht, nay TỰ ra lệnh.
  e. Test lại chuỗi (stk_c)         các dòng của v5.stk_c; được miễn "một bên thất bại".
Nến xác nhận của b – e phải đạt cf6: thân + delta thuận, râu phía đóng cửa ≤ 1/3 biên độ, VÀ có bóng phe thắng CHẠM THÂN hoặc chuỗi ≥ 3 hàng
mất cân bằng của phe thắng (vòng 4). Stop-loss phải DƯỚI 30 điểm, tính cả từ giá đóng nến xác nhận lẫn từ giá vào (vòng 4).

    P = v6.prep(D);  S = v6.signals6(D, P, mask);  T = v6.trades6(D, S)      # mọi tín hiệu, chưa có bối cảnh
    S, T = v6.bang_review(D, P, mask)                                        # MỌI tín hiệu + cột bối cảnh (dùng chung với trang review)
    S = v6.ban6(D, P, mask)                                                  # lệnh của bản 6: chỉ các bối cảnh được vào (bc.VAO3)

ĐỈNH ĐÁY NHỎ CỦA PHÂN KỲ: K_MICRO = 2, đơn vị biên độ = trung vị 30 nến (MBR_N). Chọn theo ca kiểm 3.5, KHÔNG nhìn tỉ lệ thắng: 20 và 30 cùng
đúng ca 1 – 4 (100 sai ca 4); 30 không sinh thêm "phân kỳ kiểu hai so với đỉnh 02:00" tại cụm 02:22 – 02:29 như 20. Bảng: out/ban6_do.txt.

GIỜ CẤM (gio.py): trades6, ban6, bang_review mặc định áp luật mở cửa phiên Mỹ / giờ tin; gio = False để tắt, gio = dict(tin=…, truoc=…, sau=…, mo_cua=…) để đổi.

BẰNG CHỨNG ĐI KÈM (hàm kem): lệnh đã ra nhờ bằng chứng khác được đếm thêm phân kỳ / kiệt sức / hấp thụ đang đúng tại nến xác nhận dù nến đó
không có bóng chạm thân. is_div1, is_div2, is_exh, is_abs, nf và các cột vị trí (k_DIV, d_*, k_EXH, k_ABS, n_dot…) tính CẢ bằng chứng đi kèm;
kem_div, kem_exh, kem_abs, nf_kem chỉ ra phần nào chỉ là đi kèm; kinds chỉ chứa bằng chứng tự ra lệnh. Đi kèm KHÔNG đổi stop-loss, KHÔNG đổi
cụm i_k0 .. i_sig.

Mọi thứ tại nến xác nhận j chỉ dùng nến ≤ j. Phân kỳ dùng TRẠNG THÁI của máy đỉnh đáy tại j (ứng viên đang giữ + các đỉnh đã xác nhận
tính tới j), không dùng bảng swing đã biết về sau.

CHỖ SPEC CHƯA RÕ, ĐÃ QUYẾT:
  1. Hàng 8 tick chạm ĐÚNG mép thân: vừa là "chạm thân" (mục 3.0) vừa là bóng trap (định nghĩa cũ của trap.py). Giữ cả hai.
  2. Bỏ cửa râu (wick = 1) thì cf6 không còn cửa nào về vị trí đóng (SPEC không nhắc 40 %); trap và chuỗi vẫn còn cửa 40 % của bản 5.
  3. "Trước j có nến đóng vượt cực trị thì huỷ": chỉ xét các nến e + 1 .. j − 1, đúng chữ; đóng ĐÚNG BẰNG cực trị thì chưa huỷ.
  4. madl[j], mbr[j] lấy tại nến xác nhận j. madl không tách phiên (như rv.py), 20 nến đầu dữ liệu là NaN → không có phân kỳ.
  5. Máy đỉnh đáy chưa rõ hướng (đầu đoạn dữ liệu) thì chưa có "đỉnh hiện tại". REF_BACK = 2: thử đỉnh liền trước (cả hai kiểu), không
     được mới thử đỉnh trước nữa; đỉnh nào cũng phải cùng phiên và cách ≤ 60 nến.
  6. Kiệt sức: nhiều nến M1 cùng chạm cực trị của nến khung thì e = nến muộn nhất. i_known = nến M1 mà nến khung chắc chắn đã đóng.
  7. Hấp thụ xét riêng từng nến j như v5._ht, nên một cụm bóng thua có thể cho hai lệnh ở hai nến xác nhận liền nhau.
  8. Cụm i_k0 .. j: hấp thụ chỉ được kéo dài cụm khi stop-loss là râu cụm (sl_src = 'w'); lệnh có bóng trap / chuỗi thì không, như bản 5.
     Nhờ vậy với sl_src = 'w', stop-loss luôn = râu xa nhất của i_k0 .. i_sig thêm 1 điểm. Bối cảnh (bc.context) đọc đúng cụm này.
  9. Điều kiện "bên thắng" (v2.conds.win) chỉ là cửa của lệnh có bóng trap; cụm nến setup để xét "đóng vượt cụm" không tính chính nến j.
  10. Bằng chứng đi kèm đã bị huỷ (nến sau cực trị, trước nến xác nhận, đóng vượt cực trị) thì không đếm, như khi tự ra lệnh. Kiệt sức đi kèm
     phải có nến cực trị trong cụm i_k0 .. i_sig và đã biết (nến khung đã đóng) tại nến xác nhận.
"""
import numpy as np
import pandas as pd
from numba import njit
import bc
import bong
import cau_truc
import gio as giocam
import trap
import trig
import v2
import v5
import vung
from trap import data, BUF, HALF

WICK_CF = 1 / 3               # râu phía đóng cửa của nến xác nhận, so với biên độ
G_O = 3                       # số nến M1 chờ nến xác nhận (loại không phải trap); lưới {2, 3, 5}
K_MICRO = 2.0                 # đỉnh đáy nhỏ; lưới {1, 1.5, 2, 3}
MBR_N = 30                    # số nến lấy trung vị (high − low) làm đơn vị biên độ của phân kỳ; lưới {20, 30, 100}
REF_BACK = 1                  # lưới {1, 2}
M_DIV = 1.0                   # lưới {0.5, 1, 2}
D2 = 2.0                      # lưới {1, 2, 4}
W_DIV = 60                    # hai đỉnh cách nhau không quá W_DIV nến
CV_BACK = 1                   # CVD tại một đỉnh: lấy từ CV_BACK nến trước đỉnh tới 1 nến sau đỉnh (tham số để bản 7 nới; bản 6 giữ 1)
S_CAP, S_MAX = 30.0, v5.S_MAX  # stop-loss phải nhỏ hơn S_CAP điểm (0 = không giới hạn)
CAP_CU = 0.0                  # luật các vòng 1 – 3: stop-loss trên CAP_CU điểm cần nf ≥ 2 (0 = tắt)
STK_CF = True                 # chuỗi mất cân bằng thay được bóng ở nến xác nhận
KINDS, iK, has = v5.KINDS, v5.iK, v5.has          # cùng mã bit với bản 5 → v5.has(S, 'TRAPB') dùng được
FAIL = ('TRAPB', 'DIV', 'EXH', 'ABS')
FLAG = dict(TRAPB='is_trap', EXH='is_exh', ABS='is_abs', STKR='is_stk')
NUM = ['tf', 'i_ev', 'i_k0', 'i_sig', 'sl', 'und', 'zlo', 'zhi', 'i_ref', 'n_dot', 'd_type', 'd_px', 'd_ref_px', 'd_cvd', 'd_ref_cvd']
COLS = ['kind', 'side', 'grp'] + NUM


def luat_cu():
    """Trở về luật các vòng 1 – 3. CHỈ để các script ảnh chụp (r21_tin_hieu, r23_vong1) ra lại đúng số cũ; đổi cả tiến trình."""
    global S_CAP, CAP_CU, STK_CF
    S_CAP, CAP_CU, STK_CF = 0.0, 40.0, False
    giocam.TIN, giocam.LICH = giocam.TIN_CU, ''
    vung.ZONE, vung.RANGE_M1 = vung.ZONE_CU, 'cu'


# ---------------------------------------------------------------- 3.0 bóng chạm thân, mảng dùng chung
@njit(cache=True)
def _body_dots(o, c, dptr, dp, dside, bptr, bp, bside):
    """wb / ws: nến có bóng buy / sell chạm thân — hàng 8 tick của chấm giao [min(o, c), max(o, c)] (chạm mép cũng tính), hoặc vòng lệnh
    lớn có giá trong thân (tính cả mép). dp = giá tâm hàng, bp = giá lệnh."""
    n = len(o)
    wb, ws = np.zeros(n, np.bool_), np.zeros(n, np.bool_)
    for i in range(n):
        top, bot = max(o[i], c[i]) + 1e-9, min(o[i], c[i]) - 1e-9
        for ptr, p, sd, half in ((dptr, dp, dside, HALF), (bptr, bp, bside, 0.0)):
            for q in range(ptr[i], ptr[i + 1]):
                if p[q] - half <= top and p[q] + half >= bot:
                    if sd[q] > 0:
                        wb[i] = True
                    else:
                        ws[i] = True
    return wb, ws


def prep(D):
    """v5.prep + wb, ws (bóng chạm thân), seg, mbr (cau_truc), madl (trung bình |delta| 20 nến TRƯỚC j)."""
    P = v5.prep(D); Bg = bong.load(D)
    P['wb'], P['ws'] = _body_dots(P['o'], P['c'], P['dot_ptr'], P['dot_p'], P['dot_side'],
                                  Bg['big_ptr'].astype(np.int64), Bg['big_tick'] / 4.0, Bg['big_side'].astype(np.int64))
    P['seg'] = np.asarray(D.seg, np.int64)
    P['mbr'] = cau_truc.mbr_of(P['h'], P['l'], P['seg'])
    P['madl'] = madl_of(P['dl'])
    return P


def madl_of(dl):
    return pd.Series(np.abs(dl)).rolling(20, min_periods=20).mean().shift(1).values


# ---------------------------------------------------------------- 3.1 nến xác nhận
def cf6(P, wick=WICK_CF, dot=True, stk=None):
    """-> (mặt nạ buy, mặt nạ sell): nến j là nến xác nhận có bóng chạm thân hoặc chuỗi mất cân bằng của phe thắng. stk: None = STK_CF, False = chỉ bóng.
    dot = False: bỏ cả hai cửa đó (chỉ để đo)."""
    o, h, l, c, dl = P['o'], P['h'], P['l'], P['c'], P['dl']
    w = wick * (h - l) + 1e-9
    b = (c > o) & (dl > 0) & (h - c <= w)
    s = (c < o) & (dl < 0) & (c - l <= w)
    if not dot:
        return b, s
    if STK_CF if stk is None else stk:
        return b & (P['wb'] | P['zB']), s & (P['ws'] | P['zS'])
    return b & P['wb'], s & P['ws']


@njit(cache=True)
def _xn6(o, h, l, c, dl, sess, tbx, tsx, ik, sd, lv, ext, edge, G, clvmin, wick, kill, buf, res, usl):
    """v5._xn5 thêm một cửa: râu phía đóng cửa của nến xác nhận ≤ wick × biên độ; không đạt thì nến đó không phải nến xác nhận, tìm tiếp.
    wick = 1 ra đúng v5._xn5. Các tham số khác và kết quả: xem v5._xn5."""
    K, n = len(ik), len(o)
    out, sl, slw = np.empty((K, 3), np.int64), np.empty(K), np.empty(K)
    m = 0
    for q in range(K):
        i, s = ik[q], sd[q]
        e = -ext[q] if s > 0 else ext[q]                  # dấu sao cho càng lớn càng xa giá vào
        far, b, und = e, (-lv[q] if s > 0 else lv[q]), 0
        for j in range(i + 1, min(i + G, n - 1) + 1):
            if sess[j] != sess[i]:
                break
            aj = -l[j] if s > 0 else h[j]
            x = -tsx[j] if s > 0 else tbx[j]              # NaN nếu nến j không có bóng trap phía này
            if x > b:
                b = x
            ok = v2._cf(o, h, l, c, dl, j, s, clvmin, True) and s * (c[j] - edge[q]) > 0
            if ok and (h[j] - c[j] if s > 0 else c[j] - l[j]) > wick * (h[j] - l[j]) + 1e-9:
                ok = False
            if ok and und == 1 and res > 0:
                for t in range(max(j - res, 0), j):
                    if sess[t] == sess[j] and (h[t] >= c[j] if s > 0 else l[t] <= c[j]):
                        ok = False
                        break
            if ok:
                if (und == 1 and usl > 0) or (aj > e and aj > b):
                    b = aj
                out[m, 0], out[m, 1], out[m, 2] = q, j, und
                sl[m], slw[m] = -s * b - s * buf, -s * max(far, aj) - s * BUF
                m += 1
                break
            if aj > e:
                if kill == 2:
                    break
                und = 1
            if kill == 1 and (-c[j] if s > 0 else c[j]) > e:
                break
            far = max(far, aj)
    return out[:m].copy(), sl[:m].copy(), slw[:m].copy()


def _tab(kind, side, grp, **kw):
    """Bảng ứng viên đủ cột COLS."""
    d = pd.DataFrame(dict(side=np.asarray(side, np.int64)))
    d['kind'], d['grp'] = iK(kind), grp
    for k, v in dict(dict(tf=1, und=0, zlo=np.nan, zhi=np.nan, i_ref=-1, n_dot=0, d_type=0, d_px=np.nan, d_ref_px=np.nan, d_cvd=np.nan,
                          d_ref_cvd=np.nan), **kw).items():
        d[k] = v
    return d[COLS]


# ---------------------------------------------------------------- 3.2a bóng trap
def trap_c(P, wick=WICK_CF, G=v5.G_TRAP, clv=v2.CLV, kill=1, both='long', buf=BUF, res=v5.N_RES, und_sl=True):
    K = v5.k_trap(P, both)
    R, sl, _ = _xn6(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], P['tbx'], P['tsx'], K.i_key.values.astype(np.int64),
                    K.side.values.astype(np.int64), K.lv.values.astype(float), K.ext.values.astype(float), K.edge.values.astype(float),
                    int(G), float(clv), float(wick), int(kill), float(buf), int(res), int(und_sl))
    k = K.i_key.values[R[:, 0]]
    return _tab('TRAPB', K.side.values[R[:, 0]], 't', i_ev=k, i_k0=k, i_sig=R[:, 1], sl=sl, und=R[:, 2])


# ---------------------------------------------------------------- 3.2b phân kỳ CVD trên đỉnh đáy nhỏ
@njit(cache=True)
def _cv(cvd, sess, p, j, g, back):
    """g · CVD lớn nhất (theo dấu g) lúc mở và lúc đóng của các nến p − back .. p + 1, không vượt quá j, cùng phiên với p (bản 6: back = 1)."""
    v = -1e18
    for i in range(max(p - back, 0), min(p + 1, j) + 1):
        if sess[i] != sess[p]:
            continue
        op = cvd[i - 1] if i > 0 and sess[i - 1] == sess[i] else 0.0
        v = max(v, g * cvd[i], g * op)
    return v


@njit(cache=True)
def _div_state(h, l, cvd, sess, seg, kind, bar, ck, cb, mbr, madl, G, back, m_div, d2, W, cvb):
    """Với mỗi nến j và phía (cột 0 = buy, nhìn đáy; cột 1 = sell, nhìn đỉnh): đỉnh hiện tại E, đỉnh trước R, kiểu phân kỳ T (0 = không),
    CVD tại hai đỉnh V. T = 0 mà R ≥ 0: R, V là của đỉnh liền trước (để soi vì sao không phải phân kỳ). cvb: CVD tại một đỉnh lấy từ cvb nến
    trước đỉnh tới 1 nến sau đỉnh (bản 6: 1; bản 7: 3 — xem v7.CV_BACK)."""
    n = len(h)
    E, R, T = np.full((n, 2), -1, np.int64), np.full((n, 2), -1, np.int64), np.zeros((n, 2), np.int64)
    V = np.full((n, 2, 2), np.nan)
    last = np.full((2, 3), -1, np.int64)                  # ba đáy / ba đỉnh xác nhận gần nhất, mới nhất đứng đầu
    for j in range(n):
        if j == 0 or seg[j] != seg[j - 1]:
            last[:] = -1
        if kind[j] != 0:
            u = 1 if kind[j] > 0 else 0
            last[u, 2], last[u, 1], last[u, 0] = last[u, 1], last[u, 0], bar[j]
        for u in range(2):
            g = 1 if u == 1 else -1                       # +1 nhìn đỉnh (sell), −1 nhìn đáy (buy)
            x = h if g > 0 else l
            if ck[j] == g:
                e, f = cb[j], 0                           # đỉnh ứng viên; đỉnh trước = đỉnh xác nhận gần nhất
            elif ck[j] == -g:
                e, f = last[u, 0], 1                      # đỉnh vừa xác nhận; đỉnh trước = đỉnh xác nhận trước nó
            else:
                continue
            E[j, u] = e
            if e < 0:
                continue
            for b in range(back):
                p = last[u, f + b]
                if p < 0 or sess[p] != sess[e] or e - p > W:
                    break
                ce, cp = _cv(cvd, sess, e, j, g, cvb), _cv(cvd, sess, p, j, g, cvb)
                up, need, t = g * (x[e] - x[p]), m_div * madl[j], 0
                if j - e <= G and sess[e] == sess[j]:
                    if up > 0 and ce <= cp - need:
                        t = 1
                    elif up <= 0 and -up <= d2 * mbr[j] and ce >= cp + need:
                        t = 2
                if b == 0 or t > 0:
                    R[j, u], T[j, u], V[j, u, 0], V[j, u, 1] = p, t, g * ce, g * cp
                if t > 0:
                    break
    return E, R, T, V


def mbr_micro(P, n=MBR_N):
    """Đơn vị biên độ của đỉnh đáy nhỏ: trung vị (high − low) của n nến gần nhất tính cả nến j, riêng từng đoạn, sàn 1 điểm. Đầu đoạn chưa đủ n
    nến thì dùng số nến đang có nếu ≥ 10, ít hơn thì NaN."""
    r = pd.Series(P['h'] - P['l'])
    x = r.groupby(np.asarray(P['seg'])).rolling(int(n), min_periods=10).median().droplevel(0).sort_index().to_numpy(copy=True)
    x[x < cau_truc.MBR_FLOOR] = cau_truc.MBR_FLOOR
    return x


def div_state(P, k_micro=K_MICRO, ref_back=REF_BACK, m_div=M_DIV, d2=D2, G=G_O, W=W_DIV, mbr_n=MBR_N, mb=None, cv_back=CV_BACK):
    """Trạng thái phân kỳ tại mọi nến (xem _div_state). mb: mảng đơn vị biên độ cho sẵn (để test); None thì mbr_micro(P, mbr_n).
    cv_back: số nến trước đỉnh được tính vào CVD của đỉnh (mặc định 1 = bản 6)."""
    mb = mbr_micro(P, mbr_n) if mb is None else mb
    if ref_back not in (1, 2):
        raise ValueError('ref_back phải là 1 hoặc 2')
    S = cau_truc._swings(P['o'], P['h'], P['l'], P['c'], mb, P['seg'], float(k_micro))
    return _div_state(P['h'], P['l'], P['cvd'], P['sess'], P['seg'], *S, mb, P['madl'], int(G), int(ref_back), float(m_div), float(d2), int(W), int(cv_back))


@njit(cache=True)
def _div_pick(h, l, c, E, T, okb, oks):
    """Nến xác nhận đầu tiên của mỗi đỉnh hiện tại e: nến đạt cf6 mà tại đó phân kỳ đang đúng, chưa nến nào sau e đóng vượt cực trị e."""
    n = len(h)
    used = np.zeros((n, 2), np.bool_)
    out, sl, m = np.empty((2 * n, 2), np.int64), np.empty(2 * n), 0
    for j in range(n):
        for u in range(2):
            e = E[j, u]
            if T[j, u] == 0 or used[e, u] or not (oks[j] if u else okb[j]):
                continue
            g = 1 if u else -1
            x = h if u else l
            far, dead = g * x[e], False
            for t in range(e + 1, j + 1):
                far = max(far, g * x[t])
                if t < j and g * (c[t] - x[e]) > 0:
                    dead = True
            if dead:
                continue
            used[e, u] = True
            out[m, 0], out[m, 1], sl[m] = j, u, g * (far + BUF)
            m += 1
    return out[:m].copy(), sl[:m].copy()


def div_c(P, cf=None, **kw):
    """kw → div_state (k_micro, ref_back, m_div, d2, G, W). i_ev = nến đỉnh hiện tại, i_ref = nến đỉnh trước."""
    okb, oks = cf6(P) if cf is None else cf
    E, R, T, V = div_state(P, **kw)
    q, sl = _div_pick(P['h'], P['l'], P['c'], E, T, okb, oks)
    j, u = q[:, 0], q[:, 1]
    e, p = E[j, u], R[j, u]
    px = lambda i: np.where(u == 1, P['h'][i], P['l'][i])
    return _tab('DIV', np.where(u == 1, -1, 1), 'w', i_ev=e, i_k0=e, i_sig=j, sl=sl, i_ref=p, d_type=T[j, u], d_px=px(e), d_ref_px=px(p),
                d_cvd=V[j, u, 0], d_ref_cvd=V[j, u, 1])


# ---------------------------------------------------------------- 3.2c kiệt sức
@njit(cache=True)
def _first(h, l, c, sess, ev, known, sd, okb, oks, G):
    """Bằng chứng có nến cực trị ev, biết tại nến known → nến ĐẦU TIÊN trong known .. known + G (cùng phiên) đạt cf6; nến trước đó đóng cửa
    vượt cực trị thì huỷ. Ra: (vị trí bằng chứng, nến xác nhận), stop-loss qua râu xa nhất ev .. j."""
    out, sl, m, n = np.empty((len(ev), 2), np.int64), np.empty(len(ev)), 0, len(h)
    for q in range(len(ev)):
        e, g = ev[q], -sd[q]                              # g = +1: cực trị là đỉnh (sell)
        x, ok = (h, oks) if g > 0 else (l, okb)
        far = g * x[e]
        for j in range(e, min(known[q] + G, n - 1) + 1):
            if sess[j] != sess[known[q]]:
                break
            far = max(far, g * x[j])
            if j >= known[q] and ok[j]:
                out[m, 0], out[m, 1], sl[m] = q, j, g * (far + BUF)
                m += 1
                break
            if g * (c[j] - x[e]) > 0:
                break
    return out[:m].copy(), sl[:m].copy()


def k_exh(D, P, frames):
    """Nến setup kiệt sức M1, M5: side, tf, e (nến M1 có cực trị trong nến khung, bằng nhau lấy muộn nhất), known."""
    out = []
    for tf in v2.TFS['EXH']:
        X = frames.setdefault(tf, trig.Frame(D, tf))
        K = v2.k_exh(D, X)
        a, sd = K.i_k0.values.astype(np.int64), K.side.values.astype(np.int64)
        b = X.T['b'][np.searchsorted(X.T['a'], a)]
        e = [y - int(np.argmax(-s * (P['h'] if s < 0 else P['l'])[x:y + 1][::-1])) for x, y, s in zip(a, b, sd)]
        out.append(pd.DataFrame(dict(side=sd, tf=tf, e=np.array(e, np.int64), known=K.i_key.values.astype(np.int64))))
    return pd.concat(out, ignore_index=True)


def exh_c(P, K, cf=None, G=G_O):
    okb, oks = cf6(P) if cf is None else cf
    f = lambda k: K[k].values.astype(np.int64)
    R, sl = _first(P['h'], P['l'], P['c'], P['sess'], f('e'), f('known'), f('side'), okb, oks, int(G))
    q = R[:, 0]
    return _tab('EXH', f('side')[q], 'w', tf=f('tf')[q], i_ev=f('e')[q], i_k0=f('e')[q], i_sig=R[:, 1], sl=sl)


# ---------------------------------------------------------------- 3.2d hấp thụ theo bóng
@njit(cache=True)
def _abs6(h, l, c, sess, dptr, dp, dside, okb, oks, W, K, B):
    """v5._ht với nến xác nhận cho sẵn (okb / oks). Ra: (j, phía, nến đầu / cuối có bóng thua, số bóng thua), stop-loss qua râu từ nến đầu."""
    n = len(h)
    out, sl, m = np.empty((2 * n, 5), np.int64), np.empty(2 * n), 0
    for j in range(n):
        for s in (1, -1):
            if not (okb[j] if s > 0 else oks[j]):
                continue
            cnt, nb, a, z = 0, 0, -1, -1
            for i in range(max(j - W, 0), j):
                if sess[i] != sess[j]:
                    continue
                k = 0
                for q in range(dptr[i], dptr[i + 1]):
                    if dside[q] == -s and s * (c[j] - dp[q]) - HALF >= -1e-9:      # cả hàng 8 tick nằm sau giá đóng của j
                        k += 1
                if k:
                    cnt += k; nb += 1; z = i
                    if a < 0:
                        a = i
            if cnt >= K and nb >= B:
                out[m, 0], out[m, 1], out[m, 2], out[m, 3], out[m, 4] = j, s, a, z, cnt
                sl[m] = l[a:j + 1].min() - BUF if s > 0 else h[a:j + 1].max() + BUF
                m += 1
    return out[:m].copy(), sl[:m].copy()


def abs_c(P, cf=None, W=v5.W_HT, K=v5.K_HT, B=v5.B_HT):
    okb, oks = cf6(P) if cf is None else cf
    R, sl = _abs6(P['h'], P['l'], P['c'], P['sess'], P['dot_ptr'], P['dot_p'], P['dot_side'], okb, oks, int(W), int(K), int(B))
    return _tab('ABS', R[:, 1], 'w', i_ev=R[:, 3], i_k0=R[:, 2], i_sig=R[:, 0], sl=sl, n_dot=R[:, 4])


# ---------------------------------------------------------------- 3.2e test lại chuỗi
def stk_c(P, Z, cf=None):
    """Z = v5.stk_c(D, P, frames); giữ các dòng có nến xác nhận đạt cf6."""
    okb, oks = cf6(P) if cf is None else cf
    j = Z.i_sig.values
    Z = Z[np.where(Z.side.values > 0, okb[j], oks[j])]
    return _tab('STKR', Z.side.values, 'z', tf=Z.tf.values, i_ev=Z.i_key.values, i_k0=Z.i_key.values, i_sig=Z.i_sig.values, sl=Z.sl.values,
                zlo=Z.zlo.values, zhi=Z.zhi.values, i_ref=Z.i_ref.values)


# ---------------------------------------------------------------- 3.3 gộp và lọc
def base6(D, P, frames=None):
    """Phần không phụ thuộc tham số (nến setup kiệt sức, các dòng test lại chuỗi của bản 5) — tính một lần, đưa vào cands khi quét lưới."""
    frames = {} if frames is None else frames
    return dict(exh=k_exh(D, P, frames), stk=v5.stk_c(D, P, frames))


def cands(D, P, base=None, wick=WICK_CF, dot=True, stk=None, G=G_O, trap_kw=None, **div):
    """Mọi ứng viên của năm loại bằng chứng, chưa gộp. div → div_state (k_micro, ref_back, m_div, d2). wick áp cho mọi nến xác nhận."""
    B = base6(D, P) if base is None else base
    cf = cf6(P, wick, dot, stk)
    return pd.concat([trap_c(P, wick, **(trap_kw or {})), div_c(P, cf, G=G, **div), exh_c(P, B['exh'], cf, G), abs_c(P, cf), stk_c(P, B['stk'], cf)],
                     ignore_index=True)


def merge(E):
    """Các ứng viên chung nến xác nhận + phía → một lệnh. Stop-loss: bóng trap (xa nhất) → mép chuỗi (xa nhất) → râu cụm (xa nhất).
    Nến bằng chứng: k_TRAPB / k0_TRAPB (nến trap gần / xa nhất); k_DIV, d_ref + giá và CVD hai đỉnh; k_EXH, exh_tf; k0_ABS / k_ABS (nến đầu /
    cuối có bóng thua), n_dot; k_STKR (nến test), z_ref (nến tạo chuỗi), stk_tf, zlo, zhi. Không có thì −1 / 0 / NaN.
    Nhiều kiệt sức: lấy nến muộn nhất. Nhiều chuỗi: khung nhỏ nhất đứng tên, trong cùng khung lấy nến test muộn nhất."""
    E = E.assign(far=E.sl * E.side, bit=1 << E.kind.values.astype(np.int64))
    key = ['i_sig', 'side']
    g = E.groupby(key, sort=True)
    S = g.bit.agg(lambda x: int(np.bitwise_or.reduce(x.values))).rename('kinds').to_frame()
    F = pd.DataFrame({q: E[E.grp == q].groupby(key).far.min() for q in 'tzw'}).reindex(S.index)
    f = F.values.astype(float).reshape(-1, 3)
    pick = np.argmax(np.isfinite(f), axis=1)
    S['sl_src'] = np.array(list('tzw'), object)[pick]
    S['sl'] = f[np.arange(len(f)), pick] * S.index.get_level_values('side')
    ab = E.kind == iK('ABS')
    keep = E[~ab | (S.sl_src.reindex(pd.MultiIndex.from_frame(E[key])).values == 'w')].groupby(key)       # hấp thụ không kéo dài cụm của bóng trap / chuỗi
    S['i_k0'], S['i_k1'] = keep.i_k0.min(), keep.i_ev.max()
    S['und'] = g.und.max()

    def put(kind, cols, how='first', sort=('tf', 'i_ev', 'i_ref')):
        X = E[E.kind == iK(kind)].sort_values(list(sort), ascending=[True, False, False][:len(sort)], kind='stable').groupby(key)
        for c, n in cols.items():
            S[n] = getattr(X[c], how)()
    put('TRAPB', dict(i_ev='k_TRAPB'), 'max'); put('TRAPB', dict(i_ev='k0_TRAPB'), 'min')
    put('DIV', dict(i_ev='k_DIV', i_ref='d_ref', d_type='d_type', d_px='d_px', d_ref_px='d_ref_px', d_cvd='d_cvd', d_ref_cvd='d_ref_cvd'))
    X = E[E.kind == iK('EXH')].sort_values(['i_ev', 'tf'], ascending=[False, True], kind='stable').groupby(key)
    S['k_EXH'], S['exh_tf'] = X.i_ev.first(), X.tf.first()
    put('ABS', dict(i_k0='k0_ABS', i_ev='k_ABS', n_dot='n_dot'))
    put('STKR', dict(i_ev='k_STKR', i_ref='z_ref', tf='stk_tf', zlo='zlo', zhi='zhi'))
    for c in ('k_TRAPB', 'k0_TRAPB', 'k_DIV', 'd_ref', 'k_EXH', 'k0_ABS', 'k_ABS', 'k_STKR', 'z_ref'):
        S[c] = S[c].fillna(-1).astype(np.int64)
    for c in ('d_type', 'exh_tf', 'n_dot', 'stk_tf', 'und', 'i_k0', 'i_k1'):
        S[c] = S[c].fillna(0).astype(np.int64)
    S = S.reset_index()
    for k, c in FLAG.items():
        S[c] = has(S, k)
    S['is_div1'], S['is_div2'] = S.d_type.values == 1, S.d_type.values == 2
    S['nf'] = sum(has(S, k).astype(np.int64) for k in FAIL)
    return S


# ---------------------------------------------------------------- bằng chứng đi kèm (không cần bóng)
@njit(cache=True)
def _con_song(h, l, c, e, j, s):
    """Chưa nến nào trong e + 1 .. j − 1 đóng vượt cực trị của nến e (đáy nếu s > 0, đỉnh nếu s < 0)."""
    out = np.ones(len(e), np.bool_)
    for q in range(len(e)):
        for t in range(e[q] + 1, j[q]):
            if (c[t] < l[e[q]]) if s[q] > 0 else (c[t] > h[e[q]]):
                out[q] = False
                break
    return out


def kem_src(P, K_exh, G=G_O, **div):
    """Nguồn để dò bằng chứng đi kèm: trạng thái phân kỳ mọi nến, bảng nến kiệt sức (base6()['exh']), hấp thụ xét ở MỌI nến."""
    t = np.ones(len(P['c']), bool)
    return dict(div=div_state(P, G=G, **div), exh=K_exh, abs=abs_c(P, (t, t)))


def kem(P, S, src):
    """Bổ sung bằng chứng đi kèm vào bảng của merge() (xem đầu file). src = None: không dò, chỉ thêm cột rỗng."""
    S = S.copy()
    n, j, s = len(S), S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64)
    co = {k: np.zeros(n, bool) for k in ('div', 'exh', 'abs')}

    def dat(ok, **cot):
        for k, v in cot.items():
            S[k] = np.where(ok, v, S[k].values)
    if src is not None and n:
        E, R, T, V = src['div']
        u = np.where(s > 0, 0, 1)
        e, p = E[j, u], R[j, u]
        ok = co['div'] = (T[j, u] > 0) & ~has(S, 'DIV') & _con_song(P['h'], P['l'], P['c'], np.maximum(e, 0), j, s)
        px = lambda i: np.where(s > 0, P['l'][i], P['h'][i])
        dat(ok, k_DIV=e, d_ref=p, d_type=T[j, u], d_px=px(e), d_ref_px=px(p), d_cvd=V[j, u, 0], d_ref_cvd=V[j, u, 1])

        X = src['exh']
        x = pd.DataFrame(dict(r=np.arange(n), side=s, j=j, k0=S.i_k0.values, d=j - S.i_k0.values))
        x = x.loc[x.index.repeat(x.d + 1)]
        x['e'] = x.k0 + x.groupby('r').cumcount()
        x = x.merge(X, on=['side', 'e'])
        x = x[x.known <= x.j]
        x = x[_con_song(P['h'], P['l'], P['c'], x.e.values.astype(np.int64), x.j.values.astype(np.int64), x.side.values.astype(np.int64))]
        x = x.sort_values(['r', 'e', 'tf'], ascending=[True, False, True]).drop_duplicates('r').set_index('r')
        ok = co['exh'] = np.isin(np.arange(n), x.index) & ~has(S, 'EXH')
        dat(ok, k_EXH=x.e.reindex(range(n)).fillna(-1).values.astype(np.int64), exh_tf=x.tf.reindex(range(n)).fillna(0).values.astype(np.int64))

        A = src['abs'].set_index(['i_sig', 'side']).reindex(pd.MultiIndex.from_arrays([j, s]))
        ok = co['abs'] = A.n_dot.notna().values & ~has(S, 'ABS')
        dat(ok, **{c: A[k].fillna(-1).values.astype(np.int64) for c, k in (('k0_ABS', 'i_k0'), ('k_ABS', 'i_ev'), ('n_dot', 'n_dot'))})
    S['is_div1'], S['is_div2'] = S.d_type.values == 1, S.d_type.values == 2
    S['is_exh'], S['is_abs'] = S.is_exh.values | co['exh'], S.is_abs.values | co['abs']
    for k, v in co.items():
        S['kem_' + k] = v
    S['nf_kem'] = sum(v.astype(np.int64) for v in co.values())
    S['nf'] = S.nf.values + S.nf_kem.values
    return S


def _ten(r):
    up = r.side < 0
    x = 'đỉnh' if up else 'đáy'
    q = ['Bóng trap'] if r.is_trap else []
    dk = lambda k, a=' (đi kèm)': a if getattr(r, 'kem_' + k, False) else ''
    if r.is_div1:
        q.append(f'Phân kỳ CVD ({dk("div", "đi kèm; ")}giá phá {x} cũ, CVD không phá)')
    if r.is_div2:
        q.append(f'Phân kỳ CVD ({dk("div", "đi kèm; ")}lực {"buy" if up else "sell"} mạnh hơn mà giá không qua {x} cũ)')
    if r.is_exh:
        q.append(f'Kiệt sức M{r.exh_tf}{dk("exh")}')
    if r.is_abs:
        q.append('Hấp thụ' + dk('abs'))
    if r.is_stk:
        q.append(f'Test lại chuỗi mất cân bằng M{r.stk_tf}')
    return ' + '.join(q)


def signals6(D, P, mask, C=None, cap=None, s_max=S_MAX, base=None, di_kem=True, **kw):
    """Lệnh của bản 6 (chưa lọc bối cảnh) có nến xác nhận thuộc `mask`. C = bảng ứng viên cho sẵn; kw → cands. cap: None = S_CAP; cap = 0 / s_max = 0: tắt luật.
    di_kem = False: nf chỉ đếm bằng chứng tự ra lệnh; True: thêm bằng chứng đi kèm (cùng tham số kw).
    Lọc: nf ≥ 1 trừ khi có test lại chuỗi; lệnh có bóng trap phải đạt v2.conds.win; stop-loss đúng phía; ≤ s_max × ar20; < cap điểm.
    Cột ngoài merge(): s0 (khoảng stop-loss từ giá đóng nến xác nhận), ar20, slw (stop-loss qua râu cả cụm, để đối chiếu), gap (số nến từ nến
    trap gần nhất), w_* và win của v2.conds, tr_15 / tr_60 / tr_240 / mod_ny như bản 5, ten (tên tiếng Việt)."""
    if base is None and (C is None or di_kem):
        base = base6(D, P)
    C = cands(D, P, base, **kw) if C is None else C
    S = merge(C[mask[C.i_sig.values.astype(np.int64)]])
    S = kem(P, S, kem_src(P, base['exh'], **{k: v for k, v in kw.items() if k not in ('wick', 'dot', 'stk', 'trap_kw')}) if di_kem else None)
    j, sd = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64)
    k1 = np.maximum(S.i_k0.values, np.minimum(S.i_k1.values, j - 1))
    S = pd.concat([S, v2.conds(P, S.assign(i_key=k1))[list(v2.WIN_NAMES) + ['win']]], axis=1)
    S['s0'] = sd * (P['c'][j] - S.sl.values)
    S['ar20'] = P['ar20'][j]
    S['slw'] = np.array([P['l'][a:b + 1].min() - BUF if s > 0 else P['h'][a:b + 1].max() + BUF for a, b, s in zip(S.i_k0.values, j, sd)], float)
    S['gap'] = np.where(S.is_trap, j - S.k_TRAPB.values, 0)
    X = trap.feat.signed(trap.feat.load(D), j, sd)
    for k in ('tr_15', 'tr_60', 'tr_240', 'mod_ny'):
        S[k] = X[k].values
    ok = ((S.nf.values >= 1) | S.is_stk.values) & (~S.is_trap.values | S.win.values) & (S.s0.values > 0)
    if s_max:
        ok &= S.s0.values <= s_max * S.ar20.values
    if S_CAP if cap is None else cap:
        ok &= S.s0.values < (S_CAP if cap is None else cap)
    if CAP_CU and cap is None:
        ok &= (S.s0.values <= CAP_CU) | (S.nf.values >= 2)
    S = S[ok].reset_index(drop=True)
    S['ten'] = [_ten(r) for r in S.itertuples()]
    return S


def trades6(D, S, f=None, gio=True):
    """Chấm lệnh như v5.trades: mỗi tín hiệu một lệnh, đích 2 lần stop-loss, phí 0,5 điểm, thoát sau 240 nến hoặc hết phiên. gio (xem đầu file):
    bỏ lệnh vào trong giờ cấm, đóng sớm lệnh vắt qua mốc; thêm cột dong_som, moc_ten."""
    smax = S_CAP - 1e-9 if S_CAP else np.inf              # khoảng stop-loss tính từ giá vào cũng phải dưới S_CAP
    T = trap.score(D, S if f is None else S[f], rr=v2.RR, max_bars=v2.MAX_BARS, one=False, smax=smax)
    return T if gio is False else giocam.ap(D, T, cost=trap.COST, **({} if gio is True else gio))


# ---------------------------------------------------------------- 6. ghép bối cảnh
def boi_canh(D, P, S, N=None, **kw):
    """S + mọi cột của bc.context, giữ nguyên thứ tự và số dòng. Cụm nến để đọc bối cảnh = i_k0 .. i_sig của bảng tín hiệu: nến bằng chứng tự ra
    lệnh xa nhất tới nến xác nhận; bóng của hấp thụ chỉ kéo dài cụm khi stop-loss là râu cụm; bằng chứng đi kèm không kéo dài cụm.
    N = bc.Nguon(D) dựng sẵn; kw → bc.context."""
    X = bc.context(D, P, S, N=N, **kw)
    assert X.index.equals(S.index) and not set(X.columns) & set(S.columns)
    return pd.concat([S, X], axis=1)


def _moc_cam(D, S, gio):
    kw = {} if gio in (True, False) else gio
    return np.full(len(S), '', object) if gio is False else giocam.cam(D, np.minimum(S.i_sig.values + 1, D.n - 1), **kw)


def ban6(D, P, mask, N=None, gio=True, **kw):
    """Tín hiệu của bản 6 = trong bối cảnh được vào (nhom thuộc bc.VAO3) và ngoài giờ cấm. kw → signals6. Chấm bằng trades6(D, S) với cùng gio."""
    S = boi_canh(D, P, signals6(D, P, mask, **kw), N)
    return S[S.nhom.isin(bc.VAO3).values & (_moc_cam(D, S, gio) == '')].reset_index(drop=True)


def bang_review(D, P, m, N=None, gio=True):
    """-> (S, T): MỌI tín hiệu bản 6 kèm cột bối cảnh (cả 'range', 'khac') và moc_cam (tên mốc giờ cấm, '' = được vào); T = bảng đã chấm, sắp
    theo i_sig, KHÔNG có các lệnh bị giờ cấm, có thêm dong_som (bị đóng trước mốc) và moc_ten (tên mốc đó). Lệnh số x trên trang review là dòng
    x − 1 của T. Stop-loss tính từ giá vào dưới 2 điểm hoặc từ S_CAP điểm trở lên cũng không vào. Danh sách mốc để vẽ vạch dọc: gio.moc_nen(D)."""
    S = boi_canh(D, P, signals6(D, P, m), N)
    S['moc_cam'] = _moc_cam(D, S, gio)
    return S, trades6(D, S, gio=gio)
