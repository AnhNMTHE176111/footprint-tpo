# -*- coding: utf-8 -*-
"""Thuật toán tổng thể, bản 3 (2026-12-28) = bản 2 (2026-12-26) sau 10 vòng review trên giai đoạn học (r18_review.py,
out/review_10_vong.txt). MỌI lệnh vào theo một khuôn, với hai điều bắt buộc người học đặt ra:
    1. CHỜ NẾN XÁC NHẬN rồi mới vào (market ở giá mở nến kế nến xác nhận).
    2. STOP-LOSS QUA RÂU xa nhất của cụm (nến setup .. nến xác nhận), thêm 1 điểm.

Nến setup = nến M1 hoặc nến khung lớn cho thấy một phe thất bại / một vị trí đáng vào, biết ngay khi nến đó đóng:
  TRAPB  Bóng trap             nến M1 có bóng (chấm hoặc vòng lệnh lớn) nằm trọn trong râu.
  DIV    Phân kỳ CVD           nến lập đỉnh mới (cao hơn 10 nến trước) cao hơn pivot đỉnh gần nhất (cách 3–60 nến) mà CVD thấp hơn.
                               Khung M1, M3, M5, M15. (Bản gốc chờ thêm 2 nến để pivot thành hình rồi mới chờ nến đóng dưới thân;
                               từ bản 2 để nến xác nhận làm việc đó nên vào sớm hơn.)
  EXH    Kiệt sức              đỉnh cao nhất 20 nến, 3 hàng giá trên cùng mỏng (≤ 35 % trung bình hàng). M1, M5.
  FB     Fail Break            nến khung M5 / M15 ĐÓNG CỬA vượt pivot đỉnh gần nhất hoặc đỉnh phiên trước (phá vỡ tính theo giá
                               đóng cửa, không tính râu); nến xác nhận M1 phải đóng trở lại dưới mức đó.
  STKR   Test lại chuỗi        lần chạm ĐẦU TIÊN (tính từ ngay nến kế) vào vùng ≥ 3 hàng mất cân bằng liên tiếp; nến test là nến setup,
                               nến xác nhận phải đến trong 2 nến M1 sau nến test; vùng chết nếu có nến đóng xuyên mép xa. Vùng M1, M5.
  ABS    Hấp thụ               nến delta âm, 2 hàng giá đáy có khối lượng Bid ≥ 2 lần trung bình hàng (buy; sell ngược lại). M1, M5.
  POCL   Ô POC lệch            ô POC lệch hẳn một bên (≥ 6 lần), vào theo bên áp đảo. M1, M5.
Nến xác nhận (chung): nến M1 ĐẦU TIÊN sau nến setup, trong 3 nến của khung chứa nến setup (3 × khung nến M1), có thân và delta
thuận lệnh, giá đóng nằm trong 40 % biên độ phía thuận lệnh, đóng vượt thân nến setup (FB: vượt lại mức bị phá). Trước đó nếu có
nến vượt râu nến setup mà không phải nến xác nhận thì setup huỷ (FB: không huỷ, stop-loss dời theo cực trị mới).
Mỗi nến setup dùng một lần. Nhiều setup chung một nến xác nhận → một lệnh, stop-loss lấy cái xa nhất, ghi đủ tên các setup.

THAY ĐỔI CỦA BẢN 3 (chỉ hai điều qua được 10 vòng review — đúng ý "lệnh không rõ ràng thì bỏ"):
  a. Bỏ hẳn Hấp thụ và Ô POC lệch (DROP): giai đoạn học thắng 26,9 % và 27,5 %, thấp hơn cả "nến xác nhận bất kỳ" (32,6 %).
  b. Phân kỳ CVD, Fail Break, Kiệt sức KHÔNG tự mình ra lệnh nữa: chỉ là "lý do đi kèm" của một lệnh đã có bóng trap hoặc test lại
     chuỗi (CLEAR). Đứng một mình chúng thắng 29,4 % / 28,8 % / 27,5 % — không cho thấy phe nào thất bại.
  Lệnh còn lại xếp hai hạng (grade): A = có bóng trap VÀ có ít nhất một lý do đi kèm (phân kỳ CVD / Fail Break / kiệt sức / test lại
  chuỗi); B = bóng trap đứng một mình hoặc test lại chuỗi không có bóng trap.
  Những thứ đã đo mà KHÔNG đổi (số ở out/review_10_vong.txt): cửa chặn của nến xác nhận, độ mạnh nến xác nhận, xu hướng / nhịp hồi,
  CVD đồng thuận, đệm stop-loss, dời stop-loss qua đỉnh đáy 15 nến, độ sâu nến test, vào bằng limit, thoát khi có tín hiệu ngược.

Hai phép lọc chung (giữ từ vòng mổ stop-loss trước): bỏ lệnh có khoảng stop-loss (tính từ giá đóng nến xác nhận) lớn hơn 3 lần
biên độ trung bình 20 nến M1; không vào lệnh nếu nến vào lệnh mở trong 09:30–09:44 New York. Đích = 2 lần khoảng stop-loss;
một vị thế một lúc; thoát ở giá đóng sau 240 nến hoặc hết phiên; phí 0,5 điểm mỗi lệnh.

Mọi thứ chỉ dùng nến đã đóng tại lúc ra tín hiệu (không nhìn tương lai) — xem tests/test_v2.py.

ĐÓNG BĂNG ngày 2026-12-28 sau 10 vòng review. Giai đoạn học (out/tong_the_DEV.txt, một vị thế một lúc, R:R 1:2):
  tổng thể bản 3   37,4 lệnh/ngày, thắng 32,5 % (hoà vốn 34,6 %), R −0,04 mỗi lệnh — chưa có lợi thế, ngang "nến xác nhận bất kỳ" (33,1 %);
  hạng A (sổ riêng) 5,8 lệnh/ngày, thắng 37,9 %, R +0,14 (khoảng 90 %: +0,01 .. +0,27), hai nửa 37,6 / 38,3 %;
  hạng B (sổ riêng) 35,5 lệnh/ngày, thắng 31,3 %, R −0,08.
Ghi TRƯỚC khi chấm giai đoạn 2 (19/10 → 11/12 — đã mở hai lần cho các họ luật trước nên không còn mù, nhưng chưa từng chấm bằng
bản 2 hay bản 3; cả 10 vòng review không đụng tới nó):
  • Tổng thể dự kiến quanh 32–33 %, không có lợi thế.
  • Nhóm theo dõi duy nhất: HẠNG A. "Giữ được" nếu ở giai đoạn 2 thắng (kịch bản xấu) ≥ mức hoà vốn của chính nó, cao hơn tổng thể,
    và R > 0. Cảnh báo ghi trước: gần 2/3 hạng A là "phân kỳ CVD + bóng trap", mà họ luật gần giống (luat_trap.py) đã rớt từ 40 %
    xuống 31 % ở chính giai đoạn 2 → nhiều khả năng hạng A cũng tụt về 32–35 %. Các dòng khác trong bảng chỉ để xem.
  • Chấm một lần (r16_tong_the.py LOCK), không chỉnh rồi chấm lại."""
import numpy as np
import pandas as pd
from numba import njit
import trap
from trap import data, feat, fp, BUF, _conf
import trig

KINDS = ('TRAPB', 'DIV', 'ABS', 'EXH', 'FB', 'POCL', 'STKR')
NAMES = ('Bóng trap', 'Phân kỳ CVD', 'Hấp thụ', 'Kiệt sức', 'Fail Break (phá vỡ thất bại)', 'Ô POC lệch hẳn một bên', 'Test lại chuỗi mất cân bằng')
KEY_LABEL = ('Nến trap', 'Nến phân kỳ', 'Nến hấp thụ', 'Nến kiệt sức', 'Nến phá mức', 'Nến POC lệch', 'Nến test')
SHOW = (1, 2, 3, 4, 6, 5, 0)                      # thứ tự chọn tên hiển thị khi một lệnh có nhiều setup: setup bản gốc trước, bóng trap sau
TFS = dict(DIV=(1, 3, 5, 15), ABS=(1, 5), EXH=(1, 5), FB=(5, 15), POCL=(1, 5), STKR=(1, 5))
COMBOS = [(0, 1)] + [(KINDS.index(k), tf) for k in KINDS[1:] for tf in TFS[k]]     # mọi cặp (loại setup, khung) — bit trong cột `kt`
G, CLV, RR, MAX_BARS = 3, 0.6, 2.0, 240
S_MAX, OPEN_NY, OPEN_SKIP = 3.0, 570, 15          # bỏ lệnh stop-loss > 3 nến trung bình; bỏ lệnh vào trong 15 phút đầu phiên Mỹ
DROP = ('ABS', 'POCL')                            # bản 3: bỏ hẳn hai setup này
TRIG = ('TRAPB', 'STKR')                          # bản 3: chỉ hai loại này tự ra lệnh; các loại khác là lý do đi kèm
REASON = ('DIV', 'EXH', 'FB', 'STKR')             # lý do đi kèm bóng trap → hạng A
# Bản 4 (ban=4, 2026-12-28, luật người học đặt): mỗi lệnh phải đủ HAI điều kiện, riêng test lại chuỗi được miễn điều kiện cần.
#   điều kiện cần (một bên thất bại): bóng trap / phân kỳ CVD / hấp thụ / kiệt sức — có một là đạt;
#   điều kiện đủ (một bên thắng), xét trên nến xác nhận: bóng nổ trong thân / chuỗi mất cân bằng thuận lệnh / thân đủ lớn, trong đó
#   "thân đủ lớn" = râu phía đóng cửa ngắn, hoặc đóng vượt cực trị cụm nến setup, hoặc thân dài so với cả nến. WICK_MAX, BODY_MIN là mốc tạm đặt.
DROP4 = ('POCL',)
FAIL = ('TRAPB', 'DIV', 'ABS', 'EXH')
WICK_MAX, BODY_MIN = 0.25, 0.5
WIN_NAMES = dict(w_dot='bóng nổ trong thân', w_stk='chuỗi mất cân bằng', w_wick='râu phía đóng cửa ngắn', w_beyond='đóng vượt cụm nến setup', w_body='thân dài')
COLS = ['kind', 'tf', 'side', 'i_key', 'i_k0', 'ext', 'edge', 'G', 'free', 'lvl', 'i_ref']


def _keys(kind, X, side, k, ext, edge, free=False, lvl=None, ref=None):
    """Bảng nến setup. k = chỉ số nến khung; ext = cực trị setup (giá), edge = giá mà nến xác nhận phải đóng vượt qua."""
    k = np.asarray(k, np.int64); n = len(k); tpp = X.D.tpp
    d = pd.DataFrame(dict(kind=np.repeat(KINDS.index(kind), n), tf=np.full(n, X.tf), side=np.broadcast_to(np.int64(side), n).copy(),
                          i_key=X.isig[k], i_k0=X.T['a'][k], ext=np.asarray(ext, float) / tpp, edge=np.asarray(edge, float) / tpp,
                          G=np.full(n, G * X.tf), free=np.full(n, bool(free)),
                          lvl=np.full(n, np.nan) if lvl is None else np.asarray(lvl, float) / tpp,
                          i_ref=np.full(n, -1, np.int64) if ref is None else np.asarray(ref, np.int64)))
    return d[d.i_key >= 0]


# ---------------------------------------------------------------- nến setup của từng loại
def k_trapb(D, P):
    """Bóng trap: bóng buy trong râu trên → sell; bóng sell trong râu dưới → buy. Khung M1."""
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    out = []
    for side, f, ext, edge in ((-1, (P['tb'] > 0) | (P['gb'] > 0), h, np.minimum(o, c)), (1, (P['ts'] > 0) | (P['gs'] > 0), l, np.maximum(o, c))):
        k = np.flatnonzero(f); n = len(k)
        out.append(pd.DataFrame(dict(kind=np.repeat(0, n), tf=np.ones(n, np.int64), side=np.full(n, side), i_key=k, i_k0=k, ext=ext[k], edge=edge[k],
                                     G=np.full(n, G), free=np.zeros(n, bool), lvl=np.full(n, np.nan), i_ref=np.full(n, -1, np.int64))))
    return pd.concat(out, ignore_index=True)


@njit(cache=True)
def _div_cand(h, cvd, s0, piv, L, R):
    """Phân kỳ ở đỉnh, biết ngay khi nến p đóng: p cao hơn hẳn L nến trước (cùng phiên); a = pivot đỉnh gần nhất ĐÃ thành hình
    (a ≤ p − R − 1), cùng phiên, cách p không quá 60 nến; h[p] > h[a] và cvd[p] < cvd[a]. Cột ra: a, p."""
    m = len(h)
    out = np.empty((m, 2), np.int64)
    n, last = 0, -1
    for p in range(m):
        q = p - R - 1
        if q >= 0 and piv[q]:
            last = q
        if last < s0[p] or p - L < s0[p] or p - last > 60:
            continue
        ok = True
        for t in range(p - L, p):
            if h[t] >= h[p]:
                ok = False
                break
        if ok and h[p] > h[last] and cvd[p] < cvd[last]:
            out[n, 0], out[n, 1] = last, p
            n += 1
    return out[:n].copy()


def k_div(D, X):
    T, parts = X.T, []
    for side in (-1, 1):
        up = side == -1
        sg = 1 if up else -1
        o, h, l, c = trig._ohlc(X, up)
        E = _div_cand(h, sg * X.cvd, X.s0, trig._pivots(h, X.s0, X.s1, trig.PIV_L, trig.PIV_R), trig.PIV_L, trig.PIV_R)
        a, p = E[:, 0], E[:, 1]
        parts.append(_keys('DIV', X, side, p, sg * h[p], sg * np.minimum(o[p], c[p]), ref=T['b'][a]))
    return pd.concat(parts, ignore_index=True)


def k_abs(D, X):
    F, parts = X.F, []
    med = trig._trail_med(F['vol'], 20, X.s0)
    for side in (1, -1):
        up = side == 1
        o, h, l, c = trig._ohlc(X, up)
        two, mean = (F['bidBot2'], F['mean_bid_row']) if up else (F['askTop2'], F['mean_ask_row'])
        A = np.flatnonzero((F['nrows'] >= 4) & (F['vol'] >= med) & (side * F['delta'] < 0) & (two / 2 >= 2 * mean))
        parts.append(_keys('ABS', X, side, A, side * l[A], side * np.maximum(o[A], c[A])))
    return pd.concat(parts, ignore_index=True)


@njit(cache=True)
def _hi20(h, s0, cand):
    """Nến ứng viên là đỉnh cao hơn hẳn 19 nến trước cùng phiên."""
    out = np.zeros(len(h), np.bool_)
    for e in range(len(h)):
        if not cand[e] or e - 19 < s0[e]:
            continue
        ok = True
        for q in range(e - 19, e):
            if h[q] >= h[e]:
                ok = False
                break
        out[e] = ok
    return out


def k_exh(D, X):
    F, parts = X.F, []
    for side in (-1, 1):
        up = side == -1
        sg = 1 if up else -1
        o, h, l, c = trig._ohlc(X, up)
        t3, mean, tip = ((F['askTop3mean'], F['mean_ask_row'], F['top_bid']) if up else (F['bidBot3mean'], F['mean_bid_row'], F['bot_ask']))
        e = np.flatnonzero(_hi20(h, X.s0, (F['nrows'] >= 5) & (mean > 0) & (t3 <= 0.35 * mean) & (tip <= 1)))
        parts.append(_keys('EXH', X, side, e, sg * h[e], sg * np.minimum(o[e], c[e])))
    return pd.concat(parts, ignore_index=True)


@njit(cache=True)
def _fb(h, c, s0, piv, has_prev, p_hi):
    """Phá đỉnh TÍNH THEO GIÁ ĐÓNG CỬA. Ngăn xếp pivot đỉnh còn nguyên y như bản gốc (râu chạm tới là mức đó coi như đã dùng);
    chỉ ghi nến x khi nó ĐÓNG trên mức R. Cột ra: loại mốc (0 pivot, 1 đỉnh phiên trước), x, R."""
    m = len(h)
    out = np.empty((2 * m, 3), np.int64)
    stack = np.empty(m, np.int64)
    n = top = 0
    prev_open = False
    for x in range(m):
        if x == s0[x]:
            top = 0
            prev_open = has_prev[x]
        p = x - trig.PIV_R - 1
        if p >= s0[x] and piv[p]:
            stack[top] = h[p]
            top += 1
        if top > 0 and h[x] > stack[top - 1]:
            R = stack[top - 1]
            while top > 0 and stack[top - 1] < h[x]:
                top -= 1
            if c[x] > R:
                out[n, 0], out[n, 1], out[n, 2] = 0, x, R
                n += 1
        if prev_open and h[x] > p_hi[x]:
            prev_open = False
            if c[x] > p_hi[x]:
                out[n, 0], out[n, 1], out[n, 2] = 1, x, p_hi[x]
                n += 1
    return out[:n].copy()


def k_fb(D, X):
    parts = []
    for side in (-1, 1):
        up = side == -1
        sg = 1 if up else -1
        o, h, l, c = trig._ohlc(X, up)
        E = _fb(h, c, X.s0, trig._pivots(h, X.s0, X.s1, trig.PIV_L, trig.PIV_R), X.has_prev, X.p_hi if up else -X.p_lo)
        x = E[:, 1]
        parts.append(_keys('FB', X, side, x, sg * h[x], sg * E[:, 2], free=True, lvl=sg * E[:, 2]))
    return pd.concat(parts, ignore_index=True)


def k_pocl(D, X):
    F = X.F
    dom, oth = np.maximum(F['poc_bid'], F['poc_ask']), np.minimum(F['poc_bid'], F['poc_ask'])
    med = trig._trail_med(dom, 100, X.s0)
    vprev = np.r_[np.nan, F['vol'][:-1]]
    vprev[np.arange(len(dom)) == X.s0] = np.nan
    k = np.flatnonzero((dom >= 6 * oth) & (F['vol'] >= 1.5 * vprev) & (dom >= 3 * med))
    buy = F['poc_ask'][k] > F['poc_bid'][k]
    return pd.concat([_keys('POCL', X, sd, k[m], (X.l if sd > 0 else X.h)[k[m]], (np.maximum if sd > 0 else np.minimum)(X.o, X.c)[k[m]])
                      for sd, m in ((1, buy), (-1, ~buy))], ignore_index=True)


def keys(D, P, frames=None, drop=DROP):
    """Mọi nến setup (trừ STKR, có lõi riêng). -> DataFrame COLS. drop = các loại setup không dùng (bản 2: drop=())."""
    frames = {} if frames is None else frames
    X = lambda tf: frames.setdefault(tf, trig.Frame(D, tf))
    parts = [k_trapb(D, P)]
    for f, kind in ((k_div, 'DIV'), (k_abs, 'ABS'), (k_exh, 'EXH'), (k_fb, 'FB'), (k_pocl, 'POCL')):
        if kind not in drop:
            parts += [f(D, X(tf)) for tf in TFS[kind]]
    return pd.concat(parts, ignore_index=True)[COLS].sort_values(['i_key', 'kind', 'tf', 'side'], kind='stable', ignore_index=True)


# ---------------------------------------------------------------- nến xác nhận + stop-loss qua râu
@njit(cache=True)
def _cf(o, h, l, c, dl, j, sd, clvmin, need_delta):
    """Như trap._conf; need_delta = False thì không đòi delta thuận lệnh (chỉ để đo trong các vòng review)."""
    rng = h[j] - l[j]
    if rng <= 0 or sd * (c[j] - o[j]) <= 0 or (need_delta and sd * dl[j] <= 0):
        return False
    cl = (c[j] - l[j]) / rng if sd > 0 else (h[j] - c[j]) / rng
    return cl >= clvmin - 1e-9


@njit(cache=True)
def _xn(o, h, l, c, dl, sess, ik, sd, ext, edge, gg, free, clvmin, kill=True, need_delta=True, need_edge=True, j0=1):
    """Với mỗi nến setup: nến xác nhận đầu tiên trong gg nến M1 kế tiếp. Cột ra: vị trí nến setup, nến xác nhận; mảng thực: stop-loss.
    Bốn tham số cuối chỉ để ĐO từng cửa chặn trong các vòng review (mặc định = luật đang dùng): kill = nến vượt râu nến setup mà
    không phải nến xác nhận thì huỷ setup; need_delta / need_edge = nến xác nhận phải có delta thuận lệnh / đóng vượt thân nến setup;
    j0 = 0 cho phép chính nến setup làm nến xác nhận."""
    K, n = len(ik), len(o)
    out, sl = np.empty((K, 2), np.int64), np.empty(K)
    m = 0
    for q in range(K):
        i, s = ik[q], sd[q]
        e = -ext[q] if s > 0 else ext[q]                  # dấu sao cho càng lớn càng xa giá vào
        for j in range(i + j0, min(i + gg[q], n - 1) + 1):
            if sess[j] != sess[i]:
                break
            aj = -l[j] if s > 0 else h[j]
            if _cf(o, h, l, c, dl, j, s, clvmin, need_delta) and (not need_edge or s * (c[j] - edge[q]) > 0):
                out[m, 0], out[m, 1], sl[m] = q, j, -s * max(e, aj) - s * BUF
                m += 1
                break
            if aj > e:                                    # nến vượt râu nến setup mà không phải nến xác nhận
                if kill and not free[q]:
                    break
                e = aj
    return out[:m].copy(), sl[:m].copy()


def confirm(P, K, clv=CLV, gmul=1, **kw):
    """Bảng nến setup K -> bảng lệnh ứng viên (mỗi nến setup nhiều nhất một dòng): thêm i_sig (nến xác nhận), sl.
    gmul và kw (kill, need_delta, need_edge, j0) chỉ để đo từng cửa chặn — xem _xn."""
    R, sl = _xn(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], K.i_key.values.astype(np.int64), K.side.values.astype(np.int64),
                K.ext.values.astype(float), K.edge.values.astype(float), K.G.values.astype(np.int64) * int(gmul), K.free.values.astype(np.bool_),
                float(clv), **kw)
    E = K.iloc[R[:, 0]].reset_index(drop=True)
    E['i_sig'], E['sl'] = R[:, 1], sl
    E['zlo'] = np.nan; E['zhi'] = np.nan
    return E


def stkr(D, P, frames=None, clv=CLV, Gb=2, j0=1):
    """Test lại chuỗi mất cân bằng (lõi trap._b): vùng M1 và vùng M5 (vùng M5 biết khi nến M5 đóng). -> bảng lệnh ứng viên."""
    frames = {} if frames is None else frames
    parts = []
    for tf in TFS['STKR']:
        if tf == 1:
            z = {k: P[k] for k in ('zB', 'zB_lo', 'zB_hi', 'zS', 'zS_lo', 'zS_hi')}
        else:
            X = frames.setdefault(tf, trig.Frame(D, tf)); F = X.F
            z = {}
            for s in 'BS':
                k = np.flatnonzero((F['stk' + s] >= 3) & (X.isig >= 0))
                f, lo, hi = np.zeros(D.n, np.bool_), np.zeros(D.n), np.zeros(D.n)
                f[X.isig[k]], lo[X.isig[k]], hi[X.isig[k]] = True, F['stk%s_lo' % s][k], F['stk%s_hi' % s][k]
                z.update({'z' + s: f, 'z%s_lo' % s: lo, 'z%s_hi' % s: hi})
        R = trap._b(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], z['zB'], z['zB_lo'], z['zB_hi'], z['zS'], z['zS_lo'], z['zS_hi'],
                    20 * tf, int(Gb), float(clv), int(j0))          # nến test không tự xác nhận: chờ nến sau, trong 2 nến
        A = np.array(R, float).reshape(-1, 6)
        sd, iz = A[:, 1].astype(np.int64), A[:, 4].astype(np.int64)
        n = len(A)
        parts.append(pd.DataFrame(dict(kind=np.repeat(KINDS.index('STKR'), n), tf=np.full(n, tf), side=sd, i_key=A[:, 5].astype(np.int64),
                                       i_k0=A[:, 5].astype(np.int64), ext=np.nan, edge=np.nan, G=2, free=False, lvl=np.nan, i_ref=iz,
                                       i_sig=A[:, 0].astype(np.int64), sl=A[:, 2],
                                       zlo=np.where(sd > 0, z['zB_lo'][iz], z['zS_lo'][iz]), zhi=np.where(sd > 0, z['zB_hi'][iz], z['zS_hi'][iz]))))
    return pd.concat(parts, ignore_index=True)


def merge(E):
    """Nhiều setup chung một nến xác nhận và một phía -> một lệnh: mặt nạ các loại setup, stop-loss xa nhất, tên hiển thị theo SHOW."""
    E = E.copy()
    E['bit'] = 1 << E.kind.values
    E['bkt'] = np.array([1 << COMBOS.index((int(k), int(t))) for k, t in zip(E.kind.values, E.tf.values)], np.int64)
    E['far'] = E.sl * E.side
    E['rank'] = np.array([SHOW.index(k) for k in E.kind.values]) * 100 + E.tf.values
    E = E.sort_values(['i_sig', 'side', 'rank'], kind='stable')
    g = E.groupby(['i_sig', 'side'], sort=True)
    S = g.first().reset_index()                           # dòng của setup đứng tên: kind, tf, i_key, i_k0, lvl, i_ref, zlo, zhi
    S['kinds'] = g.bit.agg(lambda x: int(np.bitwise_or.reduce(x.values))).values
    S['kt'] = g.bkt.agg(lambda x: int(np.bitwise_or.reduce(x.values))).values       # mặt nạ theo cặp (loại, khung) trong COMBOS
    S['sl'] = g.far.min().values * S.side.values
    S['i_k0'] = g.i_k0.min().values                       # nến M1 sớm nhất của cụm (để vẽ và tìm cực trị)
    return S.drop(columns=['bit', 'bkt', 'far', 'rank', 'ext', 'edge', 'G', 'free'])


def entries(D, P, frames=None, drop=DROP):
    """Mọi lệnh ứng viên trên toàn bộ dữ liệu (chưa lọc giai đoạn, chưa lọc stop-loss / giờ, chưa áp luật "rõ ràng")."""
    frames = {} if frames is None else frames
    return merge(pd.concat([confirm(P, keys(D, P, frames, drop)), stkr(D, P, frames)], ignore_index=True))


def clear(S):
    """Mặt nạ "rõ ràng" của bản 3: lệnh phải có bóng trap hoặc test lại chuỗi; phân kỳ / Fail Break / kiệt sức đứng một mình thì bỏ."""
    f = np.zeros(len(S), bool)
    for k in TRIG:
        f |= (S.kinds.values >> KINDS.index(k)) & 1 == 1
    return f


def grade(S):
    """Hạng của từng lệnh: 'A' = bóng trap + ít nhất một lý do đi kèm (REASON); 'B' = còn lại."""
    k = S.kinds.values
    r = np.zeros(len(S), bool)
    for x in REASON:
        r |= (k >> KINDS.index(x)) & 1 == 1
    return np.where((k & 1 == 1) & r, 'A', 'B')


def conds(P, S):
    """Hai điều kiện của bản 4 cho từng lệnh ứng viên. -> DataFrame cùng thứ tự S: fail (điều kiện cần), w_* (từng bằng chứng một bên
    thắng), win (điều kiện đủ), ok4 (được vào lệnh). Chỉ dùng nến ≤ nến xác nhận."""
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    j, buy, kd = S.i_sig.values.astype(np.int64), S.side.values > 0, S.kinds.values
    rng = np.maximum(h[j] - l[j], 1e-9)
    far = np.array([h[a:b + 1].max() if u else l[a:b + 1].min() for a, b, u in zip(S.i_k0.values, S.i_key.values, buy)], float)
    X = pd.DataFrame(index=S.index)
    X['fail'] = np.any([(kd >> KINDS.index(k)) & 1 == 1 for k in FAIL], axis=0)
    X['w_dot'] = np.where(buy, P['bb'][j], P['bs'][j]) > 0
    X['w_stk'] = np.where(buy, P['zB'][j], P['zS'][j]).astype(bool)
    X['w_wick'] = np.where(buy, h[j] - c[j], c[j] - l[j]) / rng <= WICK_MAX + 1e-9
    X['w_beyond'] = np.where(buy, c[j] > far, c[j] < far)
    X['w_body'] = np.abs(c[j] - o[j]) / rng >= BODY_MIN - 1e-9
    X['win'] = X[list(WIN_NAMES)].any(axis=1)
    X['ok4'] = X.win & (X.fail | ((kd >> KINDS.index('STKR')) & 1 == 1))
    return X


def signals(D, P, mask, S=None, s_max=S_MAX, open_skip=OPEN_SKIP, ban=3):
    """Lệnh ứng viên trong các nến thuộc `mask`, kèm bối cảnh và hai phép lọc chung (stop-loss ≤ 3 nến trung bình; không vào trong
    15 phút đầu phiên Mỹ). ban = 3: thêm luật "rõ ràng" + cột hạng; ban = 2: như bản 2 (mọi setup, để đối chiếu);
    ban = 4: luật hai điều kiện (conds), kèm các cột của conds. -> DataFrame."""
    S = entries(D, P, drop={3: DROP, 4: DROP4}.get(ban, ())) if S is None else S
    S = S[mask[S.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    j, sd = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64)
    X = feat.signed(feat.load(D), j, sd)[['tr_15', 'tr_60', 'tr_240', 'mod_ny']]
    for k in X.columns:
        S[k] = X[k].values
    S['ar20'] = P['ar20'][j]
    S['s0_rel'] = sd * (P['c'][j] - S.sl.values) / S.ar20.values
    m = (S.mod_ny.values + 1) % 1440                      # phút (giờ New York) của nến vào lệnh
    ok = (S.s0_rel.values <= s_max) & ~((m >= OPEN_NY) & (m < OPEN_NY + open_skip))
    if ban == 3:
        ok &= clear(S)
    if ban == 4:
        S = pd.concat([S, conds(P, S)], axis=1)
        ok &= S.ok4.values
    S = S[ok].reset_index(drop=True)
    S['grade'] = grade(S)
    return S


def has(S, kind, tf=None):
    """Mặt nạ: lệnh có setup `kind` (và đúng khung `tf` nếu cho)."""
    if tf is None:
        return (S.kinds.values >> KINDS.index(kind)) & 1 == 1
    return (S.kt.values >> COMBOS.index((KINDS.index(kind), tf))) & 1 == 1


def tags(kt):
    """Tên mọi setup của một lệnh, ví dụ 'Phân kỳ CVD M1 + Bóng trap M1'."""
    kt = int(kt)
    q = sorted((b for b in range(len(COMBOS)) if kt >> b & 1), key=lambda b: (SHOW.index(COMBOS[b][0]), COMBOS[b][1]))
    return ' + '.join(f'{NAMES[COMBOS[b][0]]} M{COMBOS[b][1]}' for b in q)


def trades(D, S, f=None):
    """Chấm lệnh (một vị thế một lúc trong nhóm được chấm). f = mặt nạ trên S hoặc None (mọi lệnh)."""
    return trap.score(D, S if f is None else S[f], rr=RR, max_bars=MAX_BARS)
