# -*- coding: utf-8 -*-
"""Bản 8 (2026-12-31) = bản 7 sửa theo nhận xét của người học trên 14 lệnh của trang xem_lenh_v7.html (file nhan-xet-lenh-v7-vong1.csv ở gốc repo).
Đặc tả và phần mổ từng nhận xét: SPEC-BAN8.md. Số đo: r28_ban8.py → out/ban8_do.txt. Chỉ NQ, nến M1. Bản 7 (v7.py, bc7.py) giữ nguyên hành vi.

    P = v8.prep(D)
    S = v8.signals8(D, P, mask);  T = v8.trades8(D, S)        # mọi tín hiệu, chưa có bối cảnh
    S, T = v8.bang_review(D, P, mask)                         # MỌI tín hiệu + cột bối cảnh của bc8 (dùng chung với trang review)
    S = v8.ban8(D, P, mask)                                   # lệnh của bản 8: bối cảnh được vào (bc8.VAO8), ngoài giờ cấm

NHỮNG GÌ ĐỔI Ở TÍN HIỆU (mỗi điều kèm nhận xét sinh ra nó; bối cảnh đổi ở bc8.py). Tham số chọn theo ca kiểm, KHÔNG theo tỉ lệ thắng:
  1. NẾN XÁC NHẬN CÓ DELTA GẦN BẰNG 0 THÌ KHÔNG PHẢI NẾN XÁC NHẬN (lệnh 740: "nến cf có delta chỉ là −3 gần bằng 0 trong khi xung quanh delta
     rất lớn"): |delta| của nến xác nhận phải ≥ K_DL = 5 % của |delta| trung bình 20 nến trước nó (madl). Nến 20:56 ngày 01/07: 3 / 121 = 2,5 %.
     Mốc 5 % nằm giữa ca bị chê (2,5 %) và nến xác nhận yếu nhất từng được chấm đúng (lệnh 496 bản 6: 2 / 27 = 7 %). Áp cho mọi loại bằng chứng.
  2. BIÊN ĐỘ QUÁ LỚN THÌ ĐỨNG NGOÀI (cùng lệnh 740: "tại đây biên độ đang rất mạnh"): biên độ trung bình 20 nến (ar20) tại nến xác nhận từ
     AR_CAP = 30 điểm trở lên thì không vào — một nến trung bình đã dài bằng mức stop-loss tối đa (v6.S_CAP). Lệnh 740: ar20 = 40,9 điểm.
  3. NẾN XÁC NHẬN MẠNH KHÔNG CẦN ĐÓNG VƯỢT THÂN NẾN TRAP (lệnh 742: "entry ngay nến 21h36 vừa xong bóng trap thì nến cf có nổ bóng trong thân
     nến + đóng mạnh + delta đẹp"): nến xác nhận chưa đóng vượt mép xa của thân nến trap vẫn được nhận khi nó có bóng phe thắng chạm thân, râu
     phía đóng cửa ≤ 1/3 biên độ và đã đóng vượt mép gần của thân nến trap. Nến 21:36 đóng 30.228,50, thân nến trap 21:35 từ 30.214,25 tới 30.236,50.
  4. STOP-LOSS LUÔN SAU BÓNG TRAP (cùng lệnh 742: "Sl đặt dưới bóng trap"; trước đó lệnh 12 bản 4, lệnh 556 bản 6): bỏ ngoại lệ của bản 5 – 7
     (nến xác nhận lập cực trị mới, hoặc nến trap đã bị thò râu qua, thì stop-loss dời ra sau râu nến xác nhận). Stop-loss = sau bóng trap xa
     nhất của các nến từ nến trap tới nến xác nhận, cách BUF = 1 điểm.
  5. NẾN TRAP TỰ XÁC NHẬN KHI CÓ BÓNG PHE THẮNG CHẠM THÂN (lệnh 762: "entry tại nến trap luôn nhé" — nến 06:09 thân 46 % biên độ, có bóng sell
     trong thân, delta −69): điều kiện "thân ≥ nửa biên độ" của bản 7 nay là "thân ≥ nửa biên độ HOẶC có bóng phe thắng chạm thân". Giữ: thân +
     delta thuận lệnh, râu phía đóng cửa ≤ 1/3 biên độ, không phải phía râu ngắn của nến hai râu.
  6. CHỜ NẾN XÁC NHẬN TỚI 8 NẾN, VÀ BỎ QUA NẾN CHƯA ĐỦ ĐIỀU KIỆN "BÊN THẮNG" (lệnh bỏ lỡ "trap 5h36 và entry tại 5h44", 02/07): G_TRAP 5 → 8.
     Trước đây nến đầu tiên đạt điều kiện nến xác nhận là nến chốt, không đạt "bên thắng" (v2.conds.win) thì mất cả nến trap — nến 05:38 làm mất
     lệnh 05:44. Nay điều kiện "bên thắng" xét ngay lúc tìm: nến không đạt thì tìm tiếp nến sau.
  7. LUẬT HUỶ NẾN TRAP NỚI 1 ĐIỂM (lệnh 768: "tín hiệu là trap sell ở 7h44 nhé" — nến 07:45 đóng thấp hơn đáy nến trap đúng 1 điểm rồi nến
     07:46 đóng mạnh lên): nến trap chỉ hết hiệu lực khi có nến ĐÓNG CỬA vượt râu nến trap QUÁ KILL_TOL = 1 điểm (trước: vượt là huỷ). 1 điểm
     = khoảng đệm của stop-loss (BUF) và là mức nới nhỏ nhất tái hiện được ca này; nới rộng hơn không cần cho ca nào. Nến trap đã bị thò râu
     qua thì nến xác nhận vẫn phải đóng vượt mọi nến từ nến trap (luật của bản 7).
  8. RETEST ZONE ĐÃ PHÁ PHẢI CÓ BÊN THẤT BẠI (lệnh 766: "nến chạm zone thì sao, làm gì có tín hiệu phe nào thất bại đâu"): bằng chứng thứ sáu
     của bản 7 nay đòi thêm ít nhất một bóng của phe thua nổ trong G_RT = 3 nến trước nến xác nhận hoặc ở chính nó, cả hàng 8 tick của bóng nằm
     sau giá đóng của nến xác nhận (bóng bị kẹt). Bốn lần retest người học đã chấm đúng (19:55 và 22:56 ngày 01/07; 07:46 và 19:02 ngày 02/07)
     đều có bóng như vậy; lệnh 766 không có bóng nào.
Không đổi: năm loại bằng chứng còn lại, bóng trap rộng, nến hai râu, phân kỳ CV_BACK = 3, stop-loss ≤ 3 lần biên độ trung bình và dưới 30 điểm,
đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm, bằng chứng đi kèm.

Các công tắc của trap_c8 / signals8 chỉ để ĐO từng thay đổi; mặc định = luật đang dùng; CU7 = bộ công tắc ra đúng tín hiệu bản 7.
Mọi thứ tại nến xác nhận j chỉ dùng nến ≤ j. Chưa có dòng nào ở đây là luật đã kiểm định (out/ban8_do.txt).
"""
import numpy as np
import pandas as pd
from numba import njit
import bc
import bc7
import bc8
import trap
import v2
import v5
import v6
import v7
import vung
from trap import data, BUF, HALF

G_TRAP = 8                    # số nến M1 chờ nến xác nhận sau nến trap (bản 5 – 7: 5)
K_DL = 0.05                   # |delta| nến xác nhận ≥ K_DL × trung bình |delta| 20 nến trước
AR_CAP = v6.S_CAP             # biên độ trung bình 20 nến tại nến xác nhận phải dưới AR_CAP điểm
KILL_TOL = BUF                # nến trap hết hiệu lực khi có nến đóng cửa vượt râu nó quá KILL_TOL điểm (1 điểm)
M_WICK = v6.WICK_CF           # nến xác nhận mạnh (chưa đóng vượt thân nến trap): râu phía đóng cửa ≤ 1/3 biên độ + bóng phe thắng chạm thân
TU_WICK, TU_BODY = v7.TU_WICK, v7.TU_BODY
G_RT, TEN_RT = v7.G_RT, v7.TEN_RT
CV_BACK, S_CAP, S_MAX = v7.CV_BACK, v7.S_CAP, v7.S_MAX
iK, has = v6.iK, v6.has
prep = v7.prep
# bộ công tắc đưa trap_c8 / signals8 về đúng bản 7 (để đo từng thay đổi và để test)
CU7_TRAP = dict(G=v5.G_TRAP, kdl=0.0, kill=1, slb=False, tu_dot=False, manh=False, win_in=False)
CU7 = dict(trap_kw=CU7_TRAP, kdl=0.0, ar_cap=0.0, win_sau=True, rtz_kw=dict(bong=False, kdl=0.0))


# ---------------------------------------------------------------- nến trap và nến xác nhận
def win_nen(P):
    """-> (buy, sell): phần của điều kiện "bên thắng" (v2.conds) chỉ phụ thuộc chính nến j — bóng phe thắng nổ trong thân, chuỗi mất cân bằng,
    râu phía đóng cửa ≤ 1/4 biên độ, thân ≥ nửa biên độ. Phần còn lại ("đóng vượt cụm nến setup") xét trong _xn8."""
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    rng = np.maximum(h - l, 1e-9)
    body = np.abs(c - o) / rng >= v2.BODY_MIN - 1e-9
    b = (P['bb'] > 0) | np.asarray(P['zB'], bool) | ((h - c) / rng <= v2.WICK_MAX + 1e-9) | body
    s = (P['bs'] > 0) | np.asarray(P['zS'], bool) | ((c - l) / rng <= v2.WICK_MAX + 1e-9) | body
    return b, s


@njit(cache=True)
def _dl_ok(dl, madl, j, kdl):
    """|delta| của nến j đủ lớn so với trung bình |delta| 20 nến trước (kdl = 0: tắt; madl chưa có thì coi như không đạt)."""
    return kdl <= 0 or abs(dl[j]) >= kdl * madl[j]


@njit(cache=True)
def _xn8(o, h, l, c, dl, madl, sess, tbx, tsx, wb, ws, winb, wins, ik, sd, lv, ext, edge, edge2, yeu, G, clvmin, wick, kdl, kill, kill_tol, buf,
         slb, tu, tu_wick, tu_body, tu_dot, manh, manh_wick, win_in):
    """Với mỗi nến trap i (phía s): nến xác nhận ĐẦU TIÊN trong i .. i + G (tu = 0: từ i + 1), cùng phiên, đạt ĐỦ mọi điều kiện.
    Nến j > i là nến xác nhận khi:
      · thân + delta thuận lệnh, giá đóng trong phần thuận lệnh (clvmin), |delta| ≥ kdl × madl, râu phía đóng cửa ≤ wick × biên độ;
      · đóng vượt mép xa của thân nến trap (edge) — HOẶC, khi manh = 1: có bóng phe thắng chạm thân (wb / ws), râu phía đóng cửa ≤ manh_wick ×
        biên độ và đã đóng vượt mép gần của thân nến trap (edge2);
      · yeu = 1 (phía râu ngắn của nến hai râu): đóng vượt hẳn nến trap;
      · nến trap đã bị thò râu qua (und = 1): đóng vượt mọi nến i .. j − 1 (buy: trên high cao nhất);
      · win_in = 1: đạt "bên thắng" — winb / wins của nến j, hoặc đóng vượt cực trị phía thuận lệnh của nến trap. Không đạt thì TÌM TIẾP.
    Nến trap tự xác nhận (j = i, cần tu = 1, yeu = 0): thân + delta thuận lệnh, |delta| ≥ kdl × madl, râu phía đóng cửa ≤ tu_wick × biên độ, và
      thân ≥ tu_body × biên độ hoặc (tu_dot = 1) có bóng phe thắng chạm thân.
    kill: 0 = không huỷ; 1 = huỷ khi có nến đóng cửa vượt râu nến trap; 2 = huỷ khi có nến thò râu vượt râu nến trap; 3 = huỷ khi có nến đóng
      cửa vượt râu nến trap quá kill_tol điểm.
    Stop-loss: sau bóng trap xa nhất của các nến i .. j, cách buf. slb = 0 (bản 5 – 7): nến xác nhận lập cực trị mới vượt râu nến trap và vượt
      bóng, hoặc nến trap đã bị thò râu qua, thì sau râu nến xác nhận. slb = 1: luôn sau bóng.
    Ra: (vị trí nến trap, nến xác nhận, und), stop-loss, stop-loss qua râu cả cụm.
    G = 5, kdl = 0, kill = 1, slb = 0, tu_dot = 0, manh = 0, win_in = 0 ra đúng v7._xn7 với res = −1, usl = 1."""
    K, n = len(ik), len(o)
    out, sl, slw = np.empty((K, 3), np.int64), np.empty(K), np.empty(K)
    m = 0
    for q in range(K):
        i, s = ik[q], sd[q]
        e = -ext[q] if s > 0 else ext[q]                  # râu nến trap; dấu sao cho càng lớn càng xa giá vào
        far, b, und = e, (-lv[q] if s > 0 else lv[q]), 0
        top = h[i] if s > 0 else -l[i]                    # cực trị phía thuận lệnh của nến trap
        opp = top                                         # … của các nến i .. j − 1
        rg = h[i] - l[i]
        if tu > 0 and yeu[q] == 0 and rg > 0 and s * (c[i] - o[i]) > 0 and s * dl[i] > 0 and _dl_ok(dl, madl, i, kdl) \
                and (h[i] - c[i] if s > 0 else c[i] - l[i]) <= tu_wick * rg + 1e-9 \
                and (abs(c[i] - o[i]) >= tu_body * rg - 1e-9 or (tu_dot > 0 and (wb[i] if s > 0 else ws[i]))):
            out[m, 0], out[m, 1], out[m, 2] = q, i, 0
            sl[m], slw[m] = -s * b - s * buf, -s * e - s * BUF
            m += 1
            continue
        for j in range(i + 1, min(i + G, n - 1) + 1):
            if sess[j] != sess[i]:
                break
            aj = -l[j] if s > 0 else h[j]
            x = -tsx[j] if s > 0 else tbx[j]              # NaN nếu nến j không có bóng trap phía này
            if x > b:
                b = x
            rj = h[j] - l[j]
            wk = h[j] - c[j] if s > 0 else c[j] - l[j]
            ok = v2._cf(o, h, l, c, dl, j, s, clvmin, True) and _dl_ok(dl, madl, j, kdl)
            if ok and wk > wick * rj + 1e-9:
                ok = False
            if ok and not s * (c[j] - edge[q]) > 0:       # chưa đóng vượt thân nến trap: chỉ nhận nến xác nhận mạnh
                if not (manh > 0 and (wb[j] if s > 0 else ws[j]) and wk <= manh_wick * rj + 1e-9 and s * (c[j] - edge2[q]) > 0):
                    ok = False
            if ok and yeu[q] == 1 and not (c[j] > h[i] if s > 0 else c[j] < l[i]):
                ok = False
            if ok and und == 1 and not s * c[j] > opp:
                ok = False
            if ok and win_in > 0 and not ((winb[j] if s > 0 else wins[j]) or s * c[j] > top):
                ok = False
            if ok:
                if slb == 0 and (und == 1 or (aj > e and aj > b)):
                    b = aj
                out[m, 0], out[m, 1], out[m, 2] = q, j, und
                sl[m], slw[m] = -s * b - s * buf, -s * max(far, aj) - s * BUF
                m += 1
                break
            if aj > e:
                if kill == 2:
                    break
                und = 1
            cj = -c[j] if s > 0 else c[j]
            if (kill == 1 and cj > e) or (kill == 3 and cj > e + kill_tol):
                break
            far = max(far, aj)
            opp = max(opp, h[j] if s > 0 else -l[j])
    return out[:m].copy(), sl[:m].copy(), slw[:m].copy()


def trap_c8(P, G=G_TRAP, clv=v2.CLV, wick=1.0, kdl=K_DL, kill=3, kill_tol=KILL_TOL, buf=BUF, slb=True, tu=True, hai=True, tu_wick=TU_WICK,
            tu_body=TU_BODY, tu_dot=True, manh=True, manh_wick=M_WICK, win_in=True):
    """Bảng ứng viên bóng trap của bản 8 (cột như v6.trap_c). Nến trap tự xác nhận: i_ev = i_k0 = i_sig. Mặc định = luật bản 8; CU7_TRAP = bản 7."""
    K = v7.k_trap7(P, hai)
    f = lambda k, t=np.int64: K[k].values.astype(t)
    o, c = P['o'], P['c']
    ik, sd = f('i_key'), f('side')
    edge2 = np.where(sd > 0, np.minimum(o, c)[ik], np.maximum(o, c)[ik]).astype(float)          # mép gần của thân nến trap
    winb, wins = win_nen(P)
    R, sl, _ = _xn8(o, P['h'], P['l'], c, P['dl'], np.asarray(P['madl'], float), P['sess'], P['tbx'], P['tsx'], np.asarray(P['wb'], bool),
                    np.asarray(P['ws'], bool), winb, wins, ik, sd, f('lv', float), f('ext', float), f('edge', float), edge2, f('yeu'), int(G), float(clv),
                    float(wick), float(kdl), int(kill), float(kill_tol), float(buf), int(slb), int(tu), float(tu_wick), float(tu_body), int(tu_dot),
                    int(manh), float(manh_wick), int(win_in))
    k = ik[R[:, 0]]
    return v6._tab('TRAPB', sd[R[:, 0]], 't', i_ev=k, i_k0=k, i_sig=R[:, 1], sl=sl, und=R[:, 2])


# ---------------------------------------------------------------- nến xác nhận của bốn loại còn lại
def cf8(P, wick=v6.WICK_CF, dot=True, stk=None, kdl=K_DL):
    """v6.cf6 thêm cửa delta: |delta| ≥ kdl × trung bình |delta| 20 nến trước (kdl = 0: đúng v6.cf6)."""
    b, s = v6.cf6(P, wick, dot, stk)
    if kdl <= 0:
        return b, s
    with np.errstate(invalid='ignore'):
        ok = np.abs(P['dl']) >= kdl * np.asarray(P['madl'], float)
    return b & ok, s & ok


def cands8(D, P, base=None, wick=v6.WICK_CF, dot=True, stk=None, G=v6.G_O, trap_kw=None, cv_back=CV_BACK, kdl=K_DL, **div):
    """Mọi ứng viên của năm loại bằng chứng. Bóng trap: trap_c8 (trap_kw → trap_c8); bốn loại còn lại như v6.cands với nến xác nhận cf8."""
    B = v6.base6(D, P) if base is None else base
    cf = cf8(P, wick, dot, stk, kdl)
    return pd.concat([trap_c8(P, **(trap_kw or {})), v6.div_c(P, cf, G=G, cv_back=cv_back, **div), v6.exh_c(P, B['exh'], cf, G), v6.abs_c(P, cf),
                      v6.stk_c(P, B['stk'], cf)], ignore_index=True)


# ---------------------------------------------------------------- retest zone đã phá, nay phải có bóng phe thua bị kẹt
@njit(cache=True)
def _rtz8(o, h, l, c, dl, madl, sess, dptr, dp, dside, a, b, k0, lo, hi, den, act, rt, G, clvmin, wick, kdl, bong):
    """v7._rtz thêm hai cửa cho nến xác nhận j (phía s):
      · |delta| ≥ kdl × madl;
      · bong = 1: trong các nến j − G .. j cùng phiên có ít nhất một chấm của phe thua (phía −s) mà cả hàng 8 tick nằm sau giá đóng của j
        (buy: mép trên của hàng ≤ giá đóng) — bóng bị kẹt. Cửa sổ bóng tính cả nến trước lúc giá chạm zone.
    Nến không đạt thì tìm tiếp trong cùng lần ghé. Stop-loss và cửa sổ chạm zone như v7._rtz. kdl = 0, bong = 0 ra đúng v7._rtz."""
    n = b - a + 1
    out, sl, m = np.empty((n, 3), np.int64), np.empty(n), 0
    start, used = -1, False
    for i in range(a, b + 1):
        q = i - a
        if not act[q]:
            start = -1
            continue
        if start < 0:
            start, used = i, False
        s = den[q]
        if used or i < k0 or not rt[q] or s == 0:
            continue
        if not v2._cf(o, h, l, c, dl, i, s, clvmin, True) or not _dl_ok(dl, madl, i, kdl):
            continue
        if (h[i] - c[i] if s > 0 else c[i] - l[i]) > wick * (h[i] - l[i]) + 1e-9:
            continue
        if not (c[i] > hi if s > 0 else c[i] < lo):
            continue
        w0, cham, ext = -1, False, -np.inf
        for t in range(max(i - G, start), i + 1):
            if sess[t] != sess[i]:
                continue
            if w0 < 0:
                w0 = t
            if h[t] >= lo and l[t] <= hi:
                cham = True
            ext = max(ext, -l[t] if s > 0 else h[t])
        if not cham:
            continue
        if bong > 0:
            ket = False
            for t in range(max(i - G, 0), i + 1):
                if sess[t] != sess[i]:
                    continue
                for k in range(dptr[t], dptr[t + 1]):
                    if dside[k] == -s and s * (c[i] - dp[k]) - HALF >= -1e-9:
                        ket = True
            if not ket:
                continue
        out[m, 0], out[m, 1], out[m, 2] = i, s, w0
        sl[m] = -s * ext - s * BUF
        m += 1
        used = True
    return out[:m].copy(), sl[:m].copy()


def rtz_c8(P, Z, seg, G=G_RT, clv=v2.CLV, wick=v6.WICK_CF, kx=bc7.KX, lb=bc7.LB, kdl=K_DL, bong=True):
    """Ứng viên "retest zone đã phá" của bản 8 (cột và cách gộp như v7.rtz_c). kdl = 0, bong = False ra đúng v7.rtz_c."""
    f = lambda k: np.ascontiguousarray(P[k], float)
    o, h, l, c, dl, madl, sess = f('o'), f('h'), f('l'), f('c'), f('dl'), f('madl'), np.asarray(P['sess'], np.int64)
    dptr, dp, dside = np.asarray(P['dot_ptr'], np.int64), f('dot_p'), np.asarray(P['dot_side'], np.int64)
    za, zp, den, act, rt = bc7.trang_thai(Z, P, seg, kx, lb)
    zb = np.minimum(Z.i_exp.to_numpy(np.int64), len(c) - 1)
    lo, hi, kn, nhan = Z.lo.to_numpy(float), Z.hi.to_numpy(float), Z.i_known.to_numpy(np.int64), Z.index.to_numpy()
    parts = []
    for z in range(len(Z)):
        if zb[z] < za[z]:
            continue
        q, k = zp[z], zb[z] - za[z] + 1
        R, sl = _rtz8(o, h, l, c, dl, madl, sess, dptr, dp, dside, za[z], zb[z], kn[z], lo[z], hi[z], den[q:q + k], act[q:q + k], rt[q:q + k],
                      int(G), float(clv), float(wick), float(kdl), int(bong))
        if len(R):
            j, s = R[:, 0], R[:, 1]
            parts.append(pd.DataFrame(dict(i_sig=j, side=s, sl=sl, i_k0=R[:, 2], zone=nhan[z], _d=np.where(s > 0, c[j] - hi[z], lo[z] - c[j]), _w=hi[z] - lo[z])))
    if not parts:
        return pd.DataFrame(dict(i_sig=np.zeros(0, np.int64), side=np.zeros(0, np.int64), sl=np.zeros(0), i_k0=np.zeros(0, np.int64), zone=np.zeros(0, np.int64)))
    X = pd.concat(parts, ignore_index=True).sort_values(['i_sig', 'side', '_d', '_w'], kind='stable').drop_duplicates(['i_sig', 'side'])
    return X.drop(columns=['_d', '_w']).reset_index(drop=True)


# ---------------------------------------------------------------- gộp, lọc, chấm
def signals8(D, P, mask, C=None, base=None, cap=None, s_max=S_MAX, di_kem=True, cv_back=CV_BACK, trap_kw=None, kdl=K_DL, ar_cap=AR_CAP, win_sau=False,
             rtz=True, rtz_kw=None, Z=None):
    """Lệnh của bản 8 (chưa lọc bối cảnh) có nến xác nhận thuộc `mask`. Gộp, bằng chứng đi kèm, cột và các cửa stop-loss như v6.signals6; khác:
      · ứng viên từ cands8 (trap_kw → trap_c8; kdl = cửa delta của nến xác nhận);
      · win_sau = False: điều kiện "bên thắng" của lệnh có bóng trap đã xét lúc tìm nến xác nhận (trap_c8 win_in), không lọc lại sau khi gộp.
        win_sau = True + trap_kw win_in = False: như bản 6 / 7 (lọc sau khi gộp);
      · rtz = True: thêm bằng chứng "retest zone đã phá" của rtz_c8 (rtz_kw → rtz_c8; Z = bảng zone, None thì vung.zones());
      · ar_cap > 0: bỏ tín hiệu có biên độ trung bình 20 nến tại nến xác nhận từ ar_cap điểm trở lên.
    Cột thêm so với v6.signals6: tu_xn (nến trap tự xác nhận), is_rtz, rtz_zone. CU7 = bộ tham số ra đúng v7.signals7."""
    base = v6.base6(D, P) if base is None else base
    C = cands8(D, P, base, cv_back=cv_back, trap_kw=trap_kw, kdl=kdl) if C is None else C
    S = v6.merge(C[mask[C.i_sig.values.astype(np.int64)]])
    S = v6.kem(P, S, v6.kem_src(P, base['exh'], cv_back=cv_back) if di_kem else None)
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
    ok = ((S.nf.values >= 1) | S.is_stk.values) & (S.s0.values > 0)
    if win_sau:
        ok &= ~S.is_trap.values | S.win.values
    if s_max:
        ok &= S.s0.values <= s_max * S.ar20.values
    if S_CAP if cap is None else cap:
        ok &= S.s0.values < (S_CAP if cap is None else cap)
    S = S[ok].reset_index(drop=True)
    S['ten'] = [v6._ten(r) for r in S.itertuples()]
    S['tu_xn'] = S.is_trap.values & (S.k_TRAPB.values == S.i_sig.values)          # nến trap tự xác nhận
    if rtz:
        R = rtz_c8(P, vung.zones() if Z is None else Z, D.seg, **(rtz_kw or {}))
        S = v7.them_rtz(D, P, S, R[np.asarray(mask, bool)[R.i_sig.values]].reset_index(drop=True), cap=cap, s_max=s_max)
    else:
        S['is_rtz'], S['rtz_zone'] = False, -1
    if ar_cap:
        S = S[S.ar20.values < ar_cap].reset_index(drop=True)
    return S


trades8 = v6.trades6


def boi_canh(D, P, S, N=None, **kw):
    """S + mọi cột của bc8.context8 (bối cảnh bản 6 và 7 + nhom của bản 8), giữ nguyên thứ tự và số dòng."""
    X = bc8.context8(D, P, S, N=N, **kw)
    assert X.index.equals(S.index) and not set(X.columns) & set(S.columns)
    return pd.concat([S, X], axis=1)


def ban8(D, P, mask, N=None, gio=True, **kw):
    """Tín hiệu của bản 8 = trong bối cảnh được vào (nhom thuộc bc8.VAO8) và ngoài giờ cấm. kw → signals8. Chấm bằng trades8(D, S) với cùng gio."""
    N = bc.Nguon(D) if N is None else N
    S = boi_canh(D, P, signals8(D, P, mask, **dict(dict(Z=N.Z), **kw)), N)
    return S[S.nhom.isin(bc8.VAO8).values & (v6._moc_cam(D, S, gio) == '')].reset_index(drop=True)


def bang_review(D, P, m, N=None, gio=True, **kw):
    """-> (S, T) như v7.bang_review: MỌI tín hiệu bản 8 kèm bối cảnh và moc_cam; T = bảng đã chấm, sắp theo i_sig, không có lệnh bị giờ cấm.
    Lệnh số x trên trang xem_lenh_v8.html là dòng x − 1 của T."""
    N = bc.Nguon(D) if N is None else N
    S = boi_canh(D, P, signals8(D, P, m, **dict(dict(Z=N.Z), **kw)), N)
    S['moc_cam'] = v6._moc_cam(D, S, gio)
    return S, trades8(D, S, gio=gio)
