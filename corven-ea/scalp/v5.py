# -*- coding: utf-8 -*-
"""Thuật toán bản 5 (2026-12-28) = bản 4 (v2.py, ban=4: mỗi lệnh đủ hai điều kiện) sửa theo 15 nhận xét của người học trên trang
xem_lenh_v4.html (file nhan-xet-lenh-v4.csv ở gốc repo). Chỉ NQ, nến M1. Số đo từng thay đổi: r19_ban5.py → out/ban5_do.txt.

MỘT LỆNH = nến setup → nến xác nhận → market ở giá mở nến kế → stop-loss theo cấu trúc → đích gấp đôi.
  Tự ra lệnh (4):     Bóng trap · Phân kỳ CVD · Kiệt sức · Test lại chuỗi mất cân bằng.
  Chỉ là lý do đi kèm: Hấp thụ (theo bóng) · Phân kỳ CVD kiểu "lực mạnh hơn mà giá không qua" · Fail Break.
  Điều kiện cần (một bên thất bại): bóng trap / phân kỳ CVD (cả hai kiểu) / kiệt sức / hấp thụ — test lại chuỗi được miễn (người học
  đang review).
  Điều kiện đủ (một bên thắng, xét trên nến xác nhận): như bản 4 (v2.conds).

NHỮNG GÌ ĐỔI SO VỚI BẢN 4 (mỗi điều kèm nhận xét sinh ra nó):
  1. STOP-LOSS THEO CẤU TRÚC, KHÔNG THEO RÂU (lệnh 12, 15, 16, 4 và lệnh bỏ lỡ 15:05):
       lệnh có bóng trap      → ngay sau bóng trap xa nhất của cụm ("trap buy có 2 bóng thì stop-loss cao hơn bóng cao hơn"), không cần qua râu;
       chỉ có test lại chuỗi  → ngay sau mép xa của chuỗi mất cân bằng;
       còn lại (phân kỳ CVD / kiệt sức, không có bóng trap, không có chuỗi) → qua râu xa nhất của cụm như cũ.
     Riêng khi NẾN XÁC NHẬN lập cực trị mới vượt râu của nến trap (xét từng nến trap của cụm) thì stop-loss nằm sau râu nến xác nhận
     (nhận xét cũ, lệnh 22:47); với test lại chuỗi: nến xác nhận lập cực trị mới VÀ vượt mép xa của chuỗi thì sau râu nến xác nhận —
     stop-loss không bao giờ nằm bên trong chuỗi.
     "Ngay sau" = cách 1 điểm (BUF). Mức của bóng (chấm) = mép ngoài của hàng 8 tick chứa bóng, nhưng không vượt râu nến chứa nó; mức
     của vòng lệnh lớn = đúng giá của lệnh đó.
  2. Nến trap không còn bị huỷ ngay khi nến sau thò RÂU qua râu nó (lệnh bỏ lỡ 15:05: nến 15:03 thò râu 2,75 điểm). Chỉ huỷ khi có
     nến ĐÓNG CỬA vượt râu nến trap. Nhưng đã bị thò râu qua thì nến xác nhận phải ĐÓNG CỬA VƯỢT ĐỈNH / ĐÁY CỦA 10 NẾN TRƯỚC NÓ (15:05
     đóng 30468,5 trên đỉnh 30465 của 15:00) — vì cả nhóm "bị thò râu qua rồi mới xác nhận" chỉ thắng 28,4 % (489 lệnh, giai đoạn học).
     Lệnh loại này đặt stop-loss ngay sau râu NẾN XÁC NHẬN ("SL ngay dưới nến cf luôn"): vùng bóng trap đã bị thò qua, không còn nguyên.
     Chờ nến xác nhận tới 5 nến M1 (lệnh bỏ lỡ 15:57 → 16:02), trước là 3.
  3. Nến có bóng trap ở CẢ HAI râu → chỉ tính phía râu dài hơn (lệnh 13: nến 20:26 vừa trap sell vừa trap buy, râu trên dài gấp 5).
  4. HẤP THỤ định nghĩa lại theo bóng (lệnh 13: "bóng buy nổ rất nhiều nhưng giá không lên nổi"): trong 5 nến trước nến xác nhận có
     ≥ 3 bóng cùng phía thuộc ≥ 3 nến mà nến xác nhận đã đóng cửa vượt qua (số bóng đó đang lỗ; bóng chưa bị vượt thì không đếm). Bỏ
     định nghĩa cũ theo hàng giá. Đứng một mình nó thắng 30 % ở giai đoạn học (định nghĩa cũ 26 %) nên KHÔNG tự ra lệnh, chỉ là lý do
     đi kèm.
  5. Stop-loss trên 40 điểm (lệnh 14, 15): lệnh không có bên thất bại (chỉ test lại chuỗi) thì bỏ; lệnh có bên thất bại thì chỉ giữ
     khi có từ HAI bằng chứng thất bại trở lên (bóng trap + phân kỳ CVD, bóng trap + hấp thụ…).
  5b. PHÂN KỲ CVD KIỂU HAI (lệnh 15: "2 đáy 20h44 và 20h58 có phân kì CVD" — đáy 20:58 CAO hơn đáy 20:44 nhưng CVD thấp hơn hẳn; nhận
     xét cũ 22:46: "lực sell mạnh nhưng không có kết quả"): cụm nến setup .. nến xác nhận KHÔNG phá đáy thấp nhất của 60 nến trước
     (bỏ 2 nến sát cụm) mà CVD của cụm thấp hơn CVD ở đáy đó (sell: ngược lại). Kiểu một (bản 4) là giá phá đáy mà CVD không phá.
     Kiểu hai chỉ là lý do đi kèm, có tính vào số bằng chứng thất bại.
  6. Bỏ phép lọc "không vào trong 15 phút đầu phiên Mỹ" tôi tự thêm ở vòng trước (nó chặn mất lệnh bỏ lỡ 20:33). GIỮ phép lọc
     "stop-loss ≤ 3 lần biên độ trung bình 20 nến" (cùng ý với lệnh 14 "biên độ rộng thế này không entry được"; nhóm bị lọc thắng
     26,6 % ở cả hai nửa giai đoạn học; không chặn lệnh nào người học đã khen). Bỏ hẳn Ô POC lệch.
  7. MỖI TÍN HIỆU LÀ MỘT LỆNH: không còn luật "một vị thế một lúc" (nó che mất lệnh sell 15:13 vì lệnh buy 15:08 chưa đóng).
Giữ nguyên: nến xác nhận (thân + delta thuận lệnh, đóng trong 40 % biên độ phía thuận lệnh, đóng vượt thân nến setup), mỗi nến setup
dùng một lần, nến xác nhận đầu tiên, đích = 2 lần stop-loss, phí 0,5 điểm, thoát sau 240 nến hoặc hết phiên.

Các công tắc trong hàm (kill, res, und_sl, G, both, buf, ht, cap, s_max, alone, div2) chỉ để ĐO từng thay đổi; mặc định = luật đang dùng.
Mọi thứ tại nến xác nhận chỉ dùng nến đã đóng (không nhìn tương lai) — xem tests/test_v5.py.
"""
import numpy as np
import pandas as pd
from numba import njit
import bong
import trap
import trig
import v2
from trap import data, BUF, HALF

G_TRAP = 5                    # số nến M1 chờ nến xác nhận sau nến trap
N_RES = 10                    # nến trap đã bị thò râu qua: nến xác nhận phải đóng vượt đỉnh / đáy của N_RES nến trước nó
W_HT, K_HT, B_HT = 5, 3, 3    # hấp thụ: trong W nến trước nến xác nhận có ≥ K bóng thua thuộc ≥ B nến
S_CAP = 40.0                  # điểm
S_MAX = v2.S_MAX              # stop-loss (từ giá đóng nến xác nhận) không quá 3 lần biên độ trung bình 20 nến M1
KINDS = v2.KINDS
iK = KINDS.index
TRIG = ('TRAPB', 'DIV', 'EXH', 'STKR')            # tự ra lệnh
FAIL = ('TRAPB', 'DIV', 'ABS', 'EXH')             # bằng chứng một bên thất bại (cộng thêm phân kỳ CVD kiểu hai — cột div2)
W_D2, SKIP_D2 = 60, 3
ORDER = ('TRAPB', 'DIV', 'EXH', 'STKR', 'ABS', 'FB')      # thứ tự đặt tên lệnh
NAME = dict(TRAPB='Bóng trap', DIV='Phân kỳ CVD', EXH='Kiệt sức', STKR='Test lại chuỗi mất cân bằng', ABS='Hấp thụ', FB='Fail Break')
COLS = ['side', 'i_key', 'kind', 'tf', 'i_k0', 'i_sig', 'sl', 'slw', 'grp', 'und', 'zlo', 'zhi', 'i_ref', 'lvl']


# ---------------------------------------------------------------- mức của bóng
@njit(cache=True)
def _dot_lv(o, h, l, c, dptr, dp, dside, bptr, bp, bside):
    """Mỗi nến: tbx = mép trên của bóng trap buy cao nhất (không vượt đỉnh nến); tsx = mép dưới của bóng trap sell thấp nhất
    (không thấp hơn đáy nến); NaN nếu nến không có bóng trap phía đó. Bóng trap = như trap._bar_dots: chấm nằm trọn trong râu
    (dp = giá tâm hàng 8 tick), vòng lệnh lớn nằm trong râu (bp = giá)."""
    n = len(o)
    tbx, tsx = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        top, bot = max(o[i], c[i]), min(o[i], c[i])
        for j in range(dptr[i], dptr[i + 1]):
            p = dp[j]
            if dside[j] > 0 and p - HALF >= top - 1e-9:
                v = min(p + HALF, h[i])
                if not tbx[i] >= v:
                    tbx[i] = v
            if dside[j] < 0 and p + HALF <= bot + 1e-9:
                v = max(p - HALF, l[i])
                if not tsx[i] <= v:
                    tsx[i] = v
        for j in range(bptr[i], bptr[i + 1]):
            p = bp[j]
            if bside[j] > 0 and p > top + 1e-9 and not tbx[i] >= p:
                tbx[i] = p
            if bside[j] < 0 and p < bot - 1e-9 and not tsx[i] <= p:
                tsx[i] = p
    return tbx, tsx


def prep(D):
    """trap.prep + mức bóng trap (tbx, tsx) + danh sách chấm (để tính hấp thụ)."""
    P = trap.prep(D); Bg = bong.load(D)
    P['dot_ptr'], P['dot_p'], P['dot_side'] = Bg['dot_ptr'].astype(np.int64), Bg['dot_tick'] / 4.0, Bg['dot_side'].astype(np.int64)
    P['tbx'], P['tsx'] = _dot_lv(P['o'], P['h'], P['l'], P['c'], P['dot_ptr'], P['dot_p'], P['dot_side'],
                                 Bg['big_ptr'].astype(np.int64), Bg['big_tick'] / 4.0, Bg['big_side'].astype(np.int64))
    return P


# ---------------------------------------------------------------- bóng trap + nến xác nhận
def k_trap(P, both='long'):
    """Nến trap M1. Cột: side, i_key, lv (mức bóng trap xa nhất của nến), ext (râu nến trap), edge (mép thân mà nến xác nhận phải đóng vượt).
    both = 'long': nến có bóng trap cả hai râu chỉ tính phía râu dài hơn (bằng nhau thì bỏ cả hai); 'all': tính cả hai (bản 4)."""
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    fb, fs = np.isfinite(P['tbx']), np.isfinite(P['tsx'])
    if both == 'long':
        two = fb & fs
        fb, fs = fb & ~(two & (P['uw'] <= P['lw'])), fs & ~(two & (P['lw'] <= P['uw']))
    out = []
    for side, f, lv, ext, edge in ((-1, fb, P['tbx'], h, np.minimum(o, c)), (1, fs, P['tsx'], l, np.maximum(o, c))):
        k = np.flatnonzero(f)
        out.append(pd.DataFrame(dict(side=side, i_key=k, lv=lv[k], ext=ext[k], edge=edge[k])))
    return pd.concat(out, ignore_index=True).sort_values(['i_key', 'side'], kind='stable', ignore_index=True)


@njit(cache=True)
def _xn5(o, h, l, c, dl, sess, tbx, tsx, ik, sd, lv, ext, edge, G, clvmin, kill, buf, res, usl):
    """Với mỗi nến trap: nến xác nhận ĐẦU TIÊN trong G nến M1 kế tiếp (thân + delta thuận, đóng trong phần thuận lệnh, đóng vượt thân
    nến trap). kill: 0 = không huỷ; 1 = huỷ khi có nến ĐÓNG CỬA vượt râu nến trap; 2 = huỷ khi có nến thò râu vượt râu nến trap (bản 4).
    res > 0: nếu trước đó có nến thò râu qua râu nến trap thì nến xác nhận còn phải đóng vượt đỉnh (buy) / đáy (sell) của res nến
    cùng phiên ngay trước nó; không đạt thì nến đó không tính là nến xác nhận, chờ tiếp.
    Stop-loss theo bóng = sau bóng trap xa nhất (cùng phía thua) của các nến từ nến trap tới nến xác nhận, cách buf; nến xác nhận lập
    cực trị mới vượt râu nến trap thì sau râu nến xác nhận. usl > 0: nến trap đã bị thò râu qua thì stop-loss luôn sau râu nến xác nhận.
    Ra: (vị trí nến trap, nến xác nhận, có nến giữa thò râu qua râu nến trap không), stop-loss theo bóng, stop-loss qua râu cả cụm."""
    K, n = len(ik), len(o)
    out, sl, slw = np.empty((K, 3), np.int64), np.empty(K), np.empty(K)
    m = 0
    for q in range(K):
        i, s = ik[q], sd[q]
        e = -ext[q] if s > 0 else ext[q]                  # râu nến trap; dấu sao cho càng lớn càng xa giá vào
        far = e                                           # râu xa nhất của cả cụm
        b = -lv[q] if s > 0 else lv[q]                    # bóng trap xa nhất của cụm
        und = 0
        for j in range(i + 1, min(i + G, n - 1) + 1):
            if sess[j] != sess[i]:
                break
            aj = -l[j] if s > 0 else h[j]
            x = -tsx[j] if s > 0 else tbx[j]              # NaN nếu nến j không có bóng trap phía này
            if x > b:
                b = x
            ok = v2._cf(o, h, l, c, dl, j, s, clvmin, True) and s * (c[j] - edge[q]) > 0
            if ok and und == 1 and res > 0:
                for t in range(max(j - res, 0), j):
                    if sess[t] == sess[j] and (h[t] >= c[j] if s > 0 else l[t] <= c[j]):
                        ok = False
                        break
            if ok:
                if und == 1 and usl > 0:                  # nến trap đã bị thò râu qua: stop-loss ngay sau râu nến xác nhận
                    b = aj
                elif aj > e and aj > b:                   # nến xác nhận lập cực trị mới vượt râu nến trap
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


def trap_c(P, G=G_TRAP, clv=v2.CLV, kill=1, both='long', buf=BUF, res=N_RES, und_sl=True):
    """Bảng lệnh ứng viên của bóng trap: sl = stop-loss theo bóng, slw = qua râu cả cụm (cách bản 4, để đối chiếu), und = có nến giữa
    thò râu qua râu nến trap."""
    K = k_trap(P, both)
    R, sl, slw = _xn5(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], P['tbx'], P['tsx'], K.i_key.values.astype(np.int64),
                      K.side.values.astype(np.int64), K.lv.values.astype(float), K.ext.values.astype(float), K.edge.values.astype(float),
                      int(G), float(clv), int(kill), float(buf), int(res), int(und_sl))
    E = K.iloc[R[:, 0]][['side', 'i_key']].reset_index(drop=True)
    E['kind'], E['tf'], E['i_k0'], E['i_sig'], E['sl'], E['slw'], E['grp'], E['und'] = iK('TRAPB'), 1, E.i_key.values, R[:, 1], sl, slw, 't', R[:, 2]
    return E


# ---------------------------------------------------------------- hấp thụ theo bóng (lý do đi kèm)
@njit(cache=True)
def _ht(o, h, l, c, dl, sess, dptr, dp, dside, W, K, B, clvmin):
    """Nến xác nhận j phía s (sell: s = −1): trong W nến TRƯỚC j (cùng phiên) có ≥ K chấm phía thua (sell → chấm buy) mà cả hàng
    8 tick của chấm nằm sau giá đóng của j, thuộc ≥ B nến khác nhau. Ra: (j, s, nến đầu có bóng thua, nến cuối có bóng thua, số bóng)."""
    n = len(o)
    out = np.empty((2 * n, 5), np.int64)
    m = 0
    for j in range(n):
        for u in range(2):
            s = 1 if u == 0 else -1
            if not v2._cf(o, h, l, c, dl, j, s, clvmin, True):
                continue
            cnt, nb, first, lastb = 0, 0, -1, -1
            for i in range(max(j - W, 0), j):
                if sess[i] != sess[j]:
                    continue
                got = False
                for q in range(dptr[i], dptr[i + 1]):
                    if dside[q] != -s:
                        continue
                    p = dp[q]
                    if (s < 0 and p - HALF >= c[j] - 1e-9) or (s > 0 and p + HALF <= c[j] + 1e-9):
                        cnt += 1
                        got = True
                if got:
                    nb += 1
                    if first < 0:
                        first = i
                    lastb = i
            if cnt >= K and nb >= B:
                out[m, 0], out[m, 1], out[m, 2], out[m, 3], out[m, 4] = j, s, first, lastb, cnt
                m += 1
    return out[:m].copy()


def ht_c(P, W=W_HT, K=K_HT, B=B_HT, clv=v2.CLV):
    """Bảng "hấp thụ theo bóng" (kind = 'ABS'); stop-loss chỉ để đo khi cho nó tự ra lệnh: qua râu xa nhất từ nến đầu có bóng thua."""
    R = _ht(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], P['dot_ptr'], P['dot_p'], P['dot_side'], int(W), int(K), int(B), float(clv))
    E = pd.DataFrame(dict(side=R[:, 1], i_key=R[:, 3], kind=iK('ABS'), tf=1, i_k0=R[:, 2], i_sig=R[:, 0], grp='a', n_dot=R[:, 4]))
    l, h = P['l'], P['h']
    E['sl'] = [(l[a:j + 1].min() - BUF) if s > 0 else (h[a:j + 1].max() + BUF) for a, j, s in zip(E.i_k0.values, E.i_sig.values, E.side.values)]
    E['slw'] = E.sl.values
    return E


# ---------------------------------------------------------------- test lại chuỗi, phân kỳ, kiệt sức, Fail Break
def stk_c(D, P, frames):
    """Test lại chuỗi mất cân bằng (lõi của bản 4) + stop-loss sau mép xa của chuỗi; nến xác nhận lập cực trị mới (vượt mọi nến từ
    nến test) và vượt cả mép xa của chuỗi thì sau râu nến xác nhận. slw = stop-loss cũ (qua râu xa nhất nến test .. nến xác nhận)."""
    E = v2.stkr(D, P, frames)
    l, h = P['l'], P['h']
    lv = np.empty(len(E))
    for q, (t, j, s, zlo, zhi) in enumerate(zip(E.i_key.values, E.i_sig.values, E.side.values, E.zlo.values, E.zhi.values)):
        if s > 0:
            lv[q] = min(l[j], zlo) if l[j] < l[t:j].min() else zlo
        else:
            lv[q] = max(h[j], zhi) if h[j] > h[t:j].max() else zhi
    E['slw'] = E.sl.values
    E['sl'] = lv - E.side.values * BUF
    E['grp'] = 'z'
    return E


def old_c(D, P, frames):
    """Phân kỳ CVD, kiệt sức, Fail Break: nến setup + nến xác nhận + stop-loss qua râu cả cụm, y như bản 4."""
    X = lambda tf: frames.setdefault(tf, trig.Frame(D, tf))
    K = pd.concat([f(D, X(tf)) for f, kd in ((v2.k_div, 'DIV'), (v2.k_exh, 'EXH'), (v2.k_fb, 'FB')) for tf in v2.TFS[kd]], ignore_index=True)
    K = K[v2.COLS].sort_values(['i_key', 'kind', 'tf', 'side'], kind='stable', ignore_index=True)
    E = v2.confirm(P, K)
    E['slw'], E['grp'] = E.sl.values, 'w'
    return E


def cands(D, P, frames=None, ht=None, **kw):
    """Mọi ứng viên theo từng setup (chưa gộp). kw → trap_c (G, kill, both, buf, res, und_sl); ht → ht_c (W, K, B)."""
    frames = {} if frames is None else frames
    E = pd.concat([trap_c(P, **kw), ht_c(P, **(ht or {})), stk_c(D, P, frames), old_c(D, P, frames)], ignore_index=True)
    E['und'] = E.und.fillna(0).astype(np.int64)
    return E[COLS]


def merge(E, ht_sl=False):
    """Nhiều setup chung một nến xác nhận và một phía → một lệnh. Stop-loss theo thứ tự ưu tiên: bóng trap (xa nhất) → mép chuỗi mất
    cân bằng → râu cả cụm (phân kỳ / kiệt sức / Fail Break). Hấp thụ không quyết định stop-loss (ht_sl = True chỉ để đo khi cho hấp thụ
    tự ra lệnh). slw = stop-loss qua râu xa nhất của mọi setup (cách bản 4) để đối chiếu.
    i_k0 / i_k1 = nến setup đầu / cuối của cụm (không tính các nến của hấp thụ).
    Cột riêng từng loại: k_TRAPB / k0_TRAPB (nến trap gần / xa nhất), k_STKR (nến test), z_ref (nến tạo chuỗi), k_DIV, div_ref, div_tf."""
    E = E.copy()
    kd = E.kind.values
    E['bit'] = 1 << kd
    E['bkt'] = np.array([1 << v2.COMBOS.index((int(k), int(t))) for k, t in zip(kd, E.tf.values)], np.int64)
    E['rank'] = np.array([ORDER.index(KINDS[k]) for k in kd]) * 100 + E.tf.values
    far = E.sl.values * E.side.values                     # càng nhỏ càng xa giá vào
    for g in 'tzwa':
        E['f' + g] = np.where(E.grp.values == g, far, np.nan)
    E['fall'] = E.slw.values * E.side.values
    E['k0x'] = np.where(kd == iK('ABS'), np.iinfo(np.int64).max, E.i_k0.values)      # cụm nến setup không tính các nến của hấp thụ
    E['k1x'] = np.where(kd == iK('ABS'), -1, E.i_key.values)
    E = E.sort_values(['i_sig', 'side', 'rank'], kind='stable')
    kd = E.kind.values                                    # theo thứ tự mới
    g = E.groupby(['i_sig', 'side'], sort=True)
    S = g[['kind', 'tf', 'i_key']].first().reset_index()
    S['kinds'] = g.bit.agg(lambda x: int(np.bitwise_or.reduce(x.values))).values
    S['kt'] = g.bkt.agg(lambda x: int(np.bitwise_or.reduce(x.values))).values
    F = np.array([g['f' + x].min().values for x in ('tzwa' if not ht_sl else 'tazw')])
    pick = np.argmax(np.isfinite(F), axis=0)              # nhóm đầu tiên có mặt theo thứ tự ưu tiên
    S['sl'] = F[pick, np.arange(len(S))] * S.side.values
    S['sl_src'] = np.array(list('tzwa' if not ht_sl else 'tazw'))[pick]
    S['slw'] = g.fall.min().values * S.side.values
    k0 = g.k0x.min().values
    S['i_k0'] = np.where(k0 == np.iinfo(np.int64).max, S.i_key.values, k0)
    k1 = g.k1x.max().values
    S['i_k1'] = np.where(k1 < 0, S.i_key.values, k1)
    S['und'] = g.und.max().values
    S['zlo'], S['zhi'], S['lvl'] = g.zlo.first().values, g.zhi.first().values, g.lvl.first().values
    key = ['i_sig', 'side']
    def add(S, f, col, out, how):
        x = getattr(E[f].groupby(key)[col], how)().rename(out).reset_index()
        S = S.merge(x, on=key, how='left')
        S[out] = S[out].fillna(-1).astype(np.int64)
        return S
    S = add(S, kd == iK('TRAPB'), 'i_key', 'k_TRAPB', 'max'); S = add(S, kd == iK('TRAPB'), 'i_key', 'k0_TRAPB', 'min')
    S = add(S, kd == iK('STKR'), 'i_key', 'k_STKR', 'first'); S = add(S, kd == iK('STKR'), 'i_ref', 'z_ref', 'first')
    S = add(S, kd == iK('DIV'), 'i_key', 'k_DIV', 'first'); S = add(S, kd == iK('DIV'), 'i_ref', 'div_ref', 'first')
    S = add(S, kd == iK('DIV'), 'tf', 'div_tf', 'first')
    return S


def entries(D, P, frames=None, **kw):
    return merge(cands(D, P, frames, **kw))


def has(S, kind):
    return (S.kinds.values >> iK(kind)) & 1 == 1


def tags(kt):
    """Tên mọi setup của một lệnh theo thứ tự ORDER, ví dụ 'Bóng trap M1 + Phân kỳ CVD M5 + Hấp thụ M1'."""
    kt = int(kt)
    q = sorted((b for b in range(len(v2.COMBOS)) if kt >> b & 1), key=lambda b: (ORDER.index(KINDS[v2.COMBOS[b][0]]), v2.COMBOS[b][1]))
    return ' + '.join(f'{NAME[KINDS[v2.COMBOS[b][0]]]} M{v2.COMBOS[b][1]}' for b in q)


@njit(cache=True)
def _div2(h, l, cvd, sess, a, b, sd, W, skip):
    """Phân kỳ CVD kiểu hai cho từng lệnh (cụm nến a .. b, phía sd). Buy: p = nến có đáy thấp nhất trong các nến a − W .. a − skip
    (cùng phiên); đáy của cụm KHÔNG thấp hơn đáy p, mà CVD thấp nhất của cụm lại thấp hơn CVD thấp nhất quanh p (nến p − 1 .. p + 1).
    CVD thấp nhất của một nến = min(CVD lúc mở, CVD lúc đóng). Sell: đối xứng. Ra: mảng bool, mảng p (−1 nếu không có)."""
    n, m = len(h), len(a)
    out, ref = np.zeros(m, np.bool_), np.full(m, -1, np.int64)
    for q in range(m):
        x, y, s = a[q], b[q], sd[q]
        lo = max(x - W, 0)
        while lo <= x - skip and sess[lo] != sess[x]:
            lo += 1
        if lo > x - skip:
            continue
        p, pe = -1, -1e18
        for i in range(lo, x - skip + 1):
            v = -l[i] if s > 0 else h[i]
            if v > pe:
                pe, p = v, i
        ext, ce = -1e18, -1e18
        for i in range(x, y + 1):
            ext = max(ext, -l[i] if s > 0 else h[i])
            pv = cvd[i - 1] if i > 0 and sess[i - 1] == sess[i] else 0.0
            ce = max(ce, -min(cvd[i], pv) if s > 0 else max(cvd[i], pv))
        cp = -1e18
        for i in range(p - 1 if p > 0 and sess[p - 1] == sess[p] else p, p + 2):
            pv = cvd[i - 1] if i > 0 and sess[i - 1] == sess[i] else 0.0
            cp = max(cp, -min(cvd[i], pv) if s > 0 else max(cvd[i], pv))
        if ext <= pe and ce > cp:
            out[q], ref[q] = True, p
    return out, ref


def signals(D, P, mask, S=None, cap=S_CAP, s_max=S_MAX, sl='sl', alone=TRIG, div2=True, **kw):
    """Lệnh của bản 5 trong các nến thuộc `mask`. Lọc: có setup tự ra lệnh (alone); điều kiện đủ (một bên thắng trên nến xác nhận);
    stop-loss nằm đúng phía; stop-loss ≤ s_max lần biên độ trung bình 20 nến; luật 40 điểm. Thêm cột: div2 (phân kỳ CVD kiểu hai), nf (số bằng chứng thất bại; hai kiểu phân kỳ tính là một), s0 (khoảng stop-loss tính từ giá đóng nến xác nhận),
    gap (số nến từ nến trap gần nhất tới nến xác nhận), các cột w_* của v2.conds, bối cảnh tr_15 / tr_60 / tr_240 / mod_ny.
    sl = 'slw' để chấm cùng tín hiệu với stop-loss qua râu (đối chiếu); cap = 0 / s_max = 0 để tắt từng luật."""
    S = entries(D, P, **kw) if S is None else S
    S = S[mask[S.i_sig.values]].sort_values('i_sig', kind='stable').reset_index(drop=True)
    if sl != 'sl':
        S = S.assign(sl=S[sl].values)
    S = pd.concat([S, v2.conds(P, S.assign(i_key=S.i_k1.values))[list(v2.WIN_NAMES) + ['win']]], axis=1)     # "đóng vượt cụm nến setup" xét hết cụm i_k0 .. i_k1
    j, sd = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64)
    S['div2'], S['d2_ref'] = _div2(P['h'], P['l'], P['cvd'], P['sess'], np.minimum(S.i_k0.values, j).astype(np.int64), j, sd, W_D2, SKIP_D2)
    S['div2'] &= ~has(S, 'DIV') if div2 == 'only' else (div2 is not False)
    S['nf'] = sum(has(S, k).astype(int) for k in ('TRAPB', 'ABS', 'EXH')) + (has(S, 'DIV') | S.div2.values).astype(int)
    S['s0'] = sd * (P['c'][j] - S.sl.values)
    S['ar20'] = P['ar20'][j]
    S['gap'] = np.where(S.k_TRAPB.values >= 0, j - S.k_TRAPB.values, 0)
    X = trap.feat.signed(trap.feat.load(D), j, sd)[['tr_15', 'tr_60', 'tr_240', 'mod_ny']]
    for k in X.columns:
        S[k] = X[k].values
    ok = S.win.values & (S.s0.values > 0) & np.any([has(S, k) for k in alone], axis=0)
    if s_max:
        ok &= S.s0.values <= s_max * S.ar20.values
    if cap:
        ok &= (S.s0.values <= cap) | (S.nf.values >= 2)
    return S[ok].reset_index(drop=True)


def trades(D, S, f=None, one=False):
    """Chấm lệnh. one = False: mỗi tín hiệu một lệnh (bản 5); True: một vị thế một lúc (cách của các bản trước, để đối chiếu)."""
    return trap.score(D, S if f is None else S[f], rr=v2.RR, max_bars=v2.MAX_BARS, one=one)
