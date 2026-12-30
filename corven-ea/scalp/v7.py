# -*- coding: utf-8 -*-
"""Bản 7 (2026-12-30) = bản 6 sửa theo nhận xét của người học trên 23 lệnh của trang xem_lenh_v6.html (file nhan-xet-lenh-v6-vong4.csv ở gốc repo).
Đặc tả và phần mổ từng nhận xét: SPEC-BAN7.md. Số đo: r27_ban7.py → out/ban7_do.txt. Chỉ NQ, nến M1. Bản 6 (v6.py, bc.py) giữ nguyên hành vi.

    P = v7.prep(D)
    S = v7.signals7(D, P, mask);  T = v7.trades7(D, S)        # mọi tín hiệu, chưa có bối cảnh
    S, T = v7.bang_review(D, P, mask)                         # MỌI tín hiệu + cột bối cảnh của bc7 (dùng chung với trang review)
    S = v7.ban7(D, P, mask)                                   # lệnh của bản 7: bối cảnh được vào (bc7.VAO7), ngoài giờ cấm

NHỮNG GÌ ĐỔI Ở TÍN HIỆU (mỗi điều kèm nhận xét sinh ra nó; bối cảnh đổi ở bc7.py). Tham số chọn theo ca kiểm, KHÔNG theo tỉ lệ thắng:
  1. BÓNG TRAP RỘNG HƠN (lệnh bỏ lỡ 09:15 → 09:16 và 15:58 → 16:00 ngày 02/07): ngoài luật cũ (cả hàng 8 tick nằm trọn trong râu), bóng còn là
     bóng trap khi TÂM hàng nằm trong râu. Hai bóng người học gọi là trap đều có hàng chứa giá đóng cửa của nến, lấn vào thân 0,25 – 0,5 điểm.
  2. NẾN XÁC NHẬN CỦA TRAP BỎ CỬA RÂU 1/3 (lệnh 1: "entry từ nến 14h06" — râu 38 %; lệnh bỏ lỡ 11:50 — râu 35 %). Còn cửa của bản 5: giá đóng
     nằm trong 40 % biên độ phía thuận lệnh. Cửa 1/3 chỉ còn cho bằng chứng không phải trap (nguồn gốc của nó: lệnh 4 bản 5, test lại chuỗi).
  3. NẾN TRAP ĐÃ BỊ THÒ RÂU QUA (lệnh bỏ lỡ 15:58 → 16:00: nến 15:59 thò râu lên trên nến trap, nến 16:00 đóng dưới cả hai nến nhưng chưa
     dưới đáy 10 nến): thay luật "đóng vượt đỉnh / đáy 10 nến" của bản 5 bằng: nến xác nhận phải ĐÓNG VƯỢT MỌI NẾN TỪ NẾN TRAP tới trước nó
     (buy: đóng trên high cao nhất của các nến đó) — đúng chữ người học dùng từ bản 4: "nến đóng cao hơn nến trap".
     Luật HUỶ của bản 5 (có nến đóng cửa vượt râu nến trap thì nến trap hết hiệu lực) GIỮ NGUYÊN. Đã thử bỏ nó (kill = 0) vì lệnh bỏ lỡ
     07:44 → 07:46 (nến 07:45 đóng thấp hơn đáy nến trap 1 điểm): lệnh 07:46 hiện ra dưới tên bóng trap, nhưng lệnh ấy vẫn có nhờ thay đổi 7
     (retest zone đã phá) nên không cần — và 124 lệnh mà kill = 0 đưa thêm vào các bối cảnh được vào chỉ thắng 21 % (out/ban7_do.txt mục 4).
  4. NẾN TRAP TỰ XÁC NHẬN (lệnh 576: "tại nến 12h01 có trap sell + nến đóng mạnh ⇒ có thể entry buy"): nến có bóng trap mà chính nó ĐÓNG MẠNH
     về phía lệnh — thân + delta thuận lệnh, thân dài ít nhất nửa biên độ (v2.BODY_MIN), râu phía đóng cửa ≤ 1/3 biên độ (v6.WICK_CF) — thì vào
     ở giá mở nến kế. Hai mốc này lấy từ các hằng số đã có, không chọn theo kết quả.
  5. NẾN CÓ BÓNG TRAP Ở CẢ HAI RÂU (nến 15:58: bóng buy ở râu trên ngắn, bóng sell ở râu dưới dài, người học đọc là trap buy vì nến 16:00 đóng
     dưới cả nến): phía râu dài hơn như cũ; phía râu NGẮN hơn (hoặc bằng) nay cũng tính, nhưng nến xác nhận phải đóng vượt hẳn nến trap
     (buy: trên high nến trap; sell: dưới low) và nến trap không được tự xác nhận.
  6. PHÂN KỲ CVD: CVD tại một đỉnh lấy từ 3 nến trước đỉnh tới 1 nến sau đỉnh (trước: 1 nến trước). Lệnh bỏ lỡ sell 06:00 ngày 02/07: hai đỉnh
     giá 05:36 và 05:58, CVD đạt đỉnh 393 ở nến 05:33 — sớm hơn đỉnh giá 3 nến. Các ca kiểm cũ của SPEC-BAN6 mục 3.5 vẫn đúng với 2 – 5 nến.
  7. BẰNG CHỨNG THỨ SÁU — RETEST ZONE ĐÃ PHÁ, không cần bóng (lệnh bỏ lỡ 19:02 ngày 02/07: "phá mạnh qua zone khá xa, sau đó quay lại test thì
     có thể entry, nhóm phá hồi retest"): ở lần quay lại ĐẦU TIÊN sau khi zone bị phá (bc7.ghe: rt), nến đầu tiên đóng mạnh rời zone về phía
     giá tới (thân + delta thuận, râu ≤ 1/3, giá đóng ngoài mép zone) mà trong 3 nến trước nó (hoặc chính nó) có nến chạm zone. Stop-loss sau
     cực trị của mấy nến đó, cách 1 điểm. Mỗi lần ghé một tín hiệu. Hàm rtz_c, them_rtz.
Không đổi: stop-loss (sau bóng trap xa nhất, cách 1 điểm; bị thò râu qua thì sau râu nến xác nhận), điều kiện "bên thắng" của lệnh có bóng trap,
stop-loss ≤ 3 lần biên độ trung bình 20 nến và dưới 30 điểm, đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm, bằng chứng đi kèm.

Các công tắc (rong, wick, kill, res, tu, hai, rtz) chỉ để ĐO từng thay đổi; mặc định = luật đang dùng. Mọi thứ tại nến xác nhận j chỉ dùng nến ≤ j.
ĐÃ ĐO (out/ban7_do.txt): cả bảy thay đổi làm trang khớp nhận xét hơn nhưng KHÔNG làm kết quả tốt hơn — chưa có lợi thế nào được kiểm định.
"""
import numpy as np
import pandas as pd
from numba import njit
import bc
import bc7
import bong
import trap
import v2
import v5
import v6
import vung
from trap import data, BUF, HALF

CV_BACK = 3                   # phân kỳ: CVD của đỉnh lấy từ CV_BACK nến trước đỉnh (lưới {1, 2, 3, 5}; chọn theo ca kiểm)
TU_WICK, TU_BODY = v6.WICK_CF, v2.BODY_MIN       # nến trap tự xác nhận: râu phía đóng cửa ≤ 1/3 biên độ, thân ≥ nửa biên độ
RES_TU_TRAP = -1              # res của _xn7: −1 = đóng vượt mọi nến từ nến trap; > 0 = luật N nến của bản 5; 0 = tắt
G_TRAP, S_CAP, S_MAX = v5.G_TRAP, v6.S_CAP, v6.S_MAX
G_RT = v6.G_O                 # retest zone đã phá: zone phải được chạm trong G_RT nến trước nến xác nhận (hoặc ở chính nó)
TEN_RT = 'Retest zone đã phá'
iK, has = v6.iK, v6.has


# ---------------------------------------------------------------- 1. mức của bóng trap (tâm hàng nằm trong râu)
@njit(cache=True)
def _dot_lv7(o, h, l, c, dptr, dp, dside, bptr, bp, bside, rong):
    """Như v5._dot_lv (chấm là bóng trap khi cả hàng 8 tick nằm trọn trong râu), và khi rong = True thì thêm: TÂM hàng (dp) nằm trong râu —
    buy: mép trên thân < tâm ≤ high; sell: low ≤ tâm < mép dưới thân. Mọi bóng trap của bản 5 vẫn là bóng trap. rong = False ra đúng v5._dot_lv.
    Mức của bóng không đổi: mép ngoài của hàng, không vượt râu nến. Vòng lệnh lớn: giá nằm trong râu, như cũ."""
    n = len(o)
    tbx, tsx = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        top, bot = max(o[i], c[i]), min(o[i], c[i])
        for j in range(dptr[i], dptr[i + 1]):
            p = dp[j]
            if dside[j] > 0 and (p - HALF >= top - 1e-9 or (rong and top + 1e-9 < p <= h[i] + 1e-9)):
                v = min(p + HALF, h[i])
                if not tbx[i] >= v:
                    tbx[i] = v
            if dside[j] < 0 and (p + HALF <= bot + 1e-9 or (rong and l[i] - 1e-9 <= p < bot - 1e-9)):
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


def prep(D, rong=True):
    """v6.prep, với tbx / tsx tính theo bóng trap rộng. Mức theo định nghĩa của bản 5 / 6 giữ ở tbx6 / tsx6 (để đối chiếu và để vẽ)."""
    P = dict(v6.prep(D)); Bg = bong.load(D)
    P['tbx6'], P['tsx6'] = P['tbx'], P['tsx']
    P['tbx'], P['tsx'] = _dot_lv7(P['o'], P['h'], P['l'], P['c'], P['dot_ptr'], P['dot_p'], P['dot_side'],
                                  Bg['big_ptr'].astype(np.int64), Bg['big_tick'] / 4.0, Bg['big_side'].astype(np.int64), bool(rong))
    return P


# ---------------------------------------------------------------- 2 – 5. nến trap và nến xác nhận
def k_trap7(P, hai=True):
    """Nến trap M1 như v5.k_trap, thêm cột yeu. Nến có bóng trap ở cả hai râu: phía râu dài hơn yeu = 0; phía râu ngắn hơn hoặc bằng yeu = 1
    (nến xác nhận phải đóng vượt hẳn nến trap). hai = False: bỏ hẳn phía yeu = 1 — đúng v5.k_trap(P, 'long')."""
    o, h, l, c = P['o'], P['h'], P['l'], P['c']
    fb, fs = np.isfinite(P['tbx']), np.isfinite(P['tsx'])
    two = fb & fs
    out = []
    for side, f, y, lv, ext, edge in ((-1, fb, two & (P['uw'] <= P['lw']), P['tbx'], h, np.minimum(o, c)),
                                      (1, fs, two & (P['lw'] <= P['uw']), P['tsx'], l, np.maximum(o, c))):
        k = np.flatnonzero(f if hai else f & ~y)
        out.append(pd.DataFrame(dict(side=side, i_key=k, lv=lv[k], ext=ext[k], edge=edge[k], yeu=y[k].astype(np.int64))))
    return pd.concat(out, ignore_index=True).sort_values(['i_key', 'side'], kind='stable', ignore_index=True)


@njit(cache=True)
def _xn7(o, h, l, c, dl, sess, tbx, tsx, ik, sd, lv, ext, edge, yeu, G, clvmin, wick, kill, buf, res, usl, tu, tu_wick, tu_body):
    """Với mỗi nến trap: nến xác nhận ĐẦU TIÊN trong các nến i .. i + G (tu = 0: từ i + 1), cùng phiên.
    Nến j > i là nến xác nhận khi: thân + delta thuận lệnh, đóng trong phần thuận lệnh (clvmin), đóng vượt thân nến trap (edge), râu phía đóng
    cửa ≤ wick × biên độ; yeu = 1: còn phải đóng vượt hẳn nến trap (buy: trên high nến i; sell: dưới low nến i).
    Nến trap đã bị thò râu qua (und = 1): res < 0 → nến xác nhận phải đóng vượt mọi nến i .. j − 1 (buy: trên high cao nhất; sell: dưới low thấp
    nhất); res > 0 → đóng vượt đỉnh / đáy của res nến trước nó (luật bản 5); res = 0 → không đòi gì.
    Nến trap tự xác nhận (j = i, cần tu = 1, yeu = 0): chính nó có thân + delta thuận lệnh, thân ≥ tu_body × biên độ, râu phía đóng cửa
    ≤ tu_wick × biên độ.
    kill: 0 = không huỷ; 1 = huỷ khi có nến đóng cửa vượt râu nến trap; 2 = huỷ khi có nến thò râu vượt râu nến trap.
    Stop-loss như v5._xn5: sau bóng trap xa nhất của các nến i .. j, cách buf; nến xác nhận lập cực trị mới vượt râu nến trap, hoặc nến trap đã
    bị thò râu qua (usl > 0), thì sau râu nến xác nhận.
    Ra: (vị trí nến trap, nến xác nhận, und), stop-loss, stop-loss qua râu cả cụm.
    wick = 1, kill = 1, res = 10, tu = 0, yeu toàn 0 ra đúng v5._xn5."""
    K, n = len(ik), len(o)
    out, sl, slw = np.empty((K, 3), np.int64), np.empty(K), np.empty(K)
    m = 0
    for q in range(K):
        i, s = ik[q], sd[q]
        e = -ext[q] if s > 0 else ext[q]                  # râu nến trap; dấu sao cho càng lớn càng xa giá vào
        far, b, und = e, (-lv[q] if s > 0 else lv[q]), 0
        opp = h[i] if s > 0 else -l[i]                    # cực trị phía thuận lệnh của các nến i .. j − 1 (buy: high cao nhất)
        rg = h[i] - l[i]
        if tu > 0 and yeu[q] == 0 and rg > 0 and s * (c[i] - o[i]) > 0 and s * dl[i] > 0 and abs(c[i] - o[i]) >= tu_body * rg - 1e-9 \
                and (h[i] - c[i] if s > 0 else c[i] - l[i]) <= tu_wick * rg + 1e-9:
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
            ok = v2._cf(o, h, l, c, dl, j, s, clvmin, True) and s * (c[j] - edge[q]) > 0
            if ok and (h[j] - c[j] if s > 0 else c[j] - l[j]) > wick * (h[j] - l[j]) + 1e-9:
                ok = False
            if ok and yeu[q] == 1 and not (c[j] > h[i] if s > 0 else c[j] < l[i]):
                ok = False
            if ok and und == 1:
                if res > 0:
                    for t in range(max(j - res, 0), j):
                        if sess[t] == sess[j] and (h[t] >= c[j] if s > 0 else l[t] <= c[j]):
                            ok = False
                            break
                elif res < 0 and not (s * c[j] > opp):
                    ok = False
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
            opp = max(opp, h[j] if s > 0 else -l[j])
    return out[:m].copy(), sl[:m].copy(), slw[:m].copy()


def trap_c7(P, wick=1.0, G=G_TRAP, clv=v2.CLV, kill=1, buf=BUF, res=RES_TU_TRAP, und_sl=True, tu=True, hai=True, tu_wick=TU_WICK, tu_body=TU_BODY):
    """Bảng ứng viên bóng trap của bản 7 (cột như v6.trap_c). Nến trap tự xác nhận: i_ev = i_k0 = i_sig.
    Khác v6.trap_c ở mặc định: wick = 1 (bỏ cửa râu 1/3), res = −1 (đóng vượt mọi nến từ nến trap), tu, hai; kill = 1 như bản 5 / 6."""
    K = k_trap7(P, hai)
    f = lambda k, t=np.int64: K[k].values.astype(t)
    R, sl, _ = _xn7(P['o'], P['h'], P['l'], P['c'], P['dl'], P['sess'], P['tbx'], P['tsx'], f('i_key'), f('side'), f('lv', float), f('ext', float),
                    f('edge', float), f('yeu'), int(G), float(clv), float(wick), int(kill), float(buf), int(res), int(und_sl), int(tu), float(tu_wick), float(tu_body))
    k = K.i_key.values[R[:, 0]]
    return v6._tab('TRAPB', K.side.values[R[:, 0]], 't', i_ev=k, i_k0=k, i_sig=R[:, 1], sl=sl, und=R[:, 2])


# ---------------------------------------------------------------- gộp, lọc, chấm
def cands7(D, P, base=None, wick=v6.WICK_CF, dot=True, stk=None, G=v6.G_O, trap_kw=None, cv_back=CV_BACK, **div):
    """Mọi ứng viên của năm loại bằng chứng. Bóng trap: trap_c7 (trap_kw → trap_c7); bốn loại còn lại: như v6.cands (wick, dot, stk áp cho cf6),
    phân kỳ dùng cv_back."""
    B = v6.base6(D, P) if base is None else base
    cf = v6.cf6(P, wick, dot, stk)
    return pd.concat([trap_c7(P, **(trap_kw or {})), v6.div_c(P, cf, G=G, cv_back=cv_back, **div), v6.exh_c(P, B['exh'], cf, G), v6.abs_c(P, cf),
                      v6.stk_c(P, B['stk'], cf)], ignore_index=True)


# ---------------------------------------------------------------- 7. retest zone đã phá (bằng chứng thứ sáu, không cần bóng)
@njit(cache=True)
def _rtz(o, h, l, c, dl, sess, a, b, k0, lo, hi, den, act, rt, G, clvmin, wick):
    """Một zone [lo, hi] cùng trạng thái ghé den / act / rt của các nến a .. b (bc7.ghe). Chỉ ra tín hiệu ở nến ≥ k0 (lúc zone được biết).
    Mỗi lần ghé "phá rồi retest" (rt) cho nhiều nhất MỘT tín hiệu, ở nến j ĐẦU TIÊN của lần ghé đạt đủ:
      · thân + delta thuận lệnh, đóng trong phần thuận lệnh (clvmin), râu phía đóng cửa ≤ wick × biên độ — KHÔNG đòi bóng hay chuỗi;
      · giá đóng cửa đã rời zone về phía giá tới (buy: trên hi; sell: dưới lo);
      · trong cửa sổ = các nến max(j − G, nến đầu của lần ghé) .. j cùng phiên với j, có nến chạm zone.
    Phía lệnh = phía giá tới (den): zone bị phá lên, giá ra xa rồi quay xuống test → buy.
    Stop-loss: sau cực trị của cửa sổ (buy: low thấp nhất), cách BUF.
    -> mảng (j, phía, nến đầu của cửa sổ), stop-loss."""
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
        if not v2._cf(o, h, l, c, dl, i, s, clvmin, True):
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
        out[m, 0], out[m, 1], out[m, 2] = i, s, w0
        sl[m] = -s * ext - s * BUF
        m += 1
        used = True
    return out[:m].copy(), sl[:m].copy()


def rtz_c(P, Z, seg, G=G_RT, clv=v2.CLV, wick=v6.WICK_CF, kx=bc7.KX, lb=bc7.LB):
    """Ứng viên "retest zone đã phá" của mọi zone trong Z (vung.zones()) -> DataFrame i_sig, side, sl, i_k0, zone (nhãn dòng của Z), sắp theo
    (i_sig, side). Hai zone cùng ra tín hiệu ở một nến và một phía: giữ zone có mép gần giá đóng nhất (hoà thì zone hẹp hơn)."""
    f = lambda k: np.ascontiguousarray(P[k], float)
    o, h, l, c, dl, sess = f('o'), f('h'), f('l'), f('c'), f('dl'), np.asarray(P['sess'], np.int64)
    za, zp, den, act, rt = bc7.trang_thai(Z, P, seg, kx, lb)
    zb = np.minimum(Z.i_exp.to_numpy(np.int64), len(c) - 1)
    lo, hi, kn, nhan = Z.lo.to_numpy(float), Z.hi.to_numpy(float), Z.i_known.to_numpy(np.int64), Z.index.to_numpy()
    parts = []
    for z in range(len(Z)):
        if zb[z] < za[z]:
            continue
        q, k = zp[z], zb[z] - za[z] + 1
        R, sl = _rtz(o, h, l, c, dl, sess, za[z], zb[z], kn[z], lo[z], hi[z], den[q:q + k], act[q:q + k], rt[q:q + k], int(G), float(clv), float(wick))
        if len(R):
            j, s = R[:, 0], R[:, 1]
            parts.append(pd.DataFrame(dict(i_sig=j, side=s, sl=sl, i_k0=R[:, 2], zone=nhan[z], _d=np.where(s > 0, c[j] - hi[z], lo[z] - c[j]), _w=hi[z] - lo[z])))
    if not parts:
        return pd.DataFrame(dict(i_sig=np.zeros(0, np.int64), side=np.zeros(0, np.int64), sl=np.zeros(0), i_k0=np.zeros(0, np.int64), zone=np.zeros(0, np.int64)))
    X = pd.concat(parts, ignore_index=True).sort_values(['i_sig', 'side', '_d', '_w'], kind='stable').drop_duplicates(['i_sig', 'side'])
    return X.drop(columns=['_d', '_w']).reset_index(drop=True)


def them_rtz(D, P, S, R, cap=None, s_max=S_MAX):
    """Ghép ứng viên retest (bảng R của rtz_c, đã lọc theo mask) vào bảng tín hiệu S của v6.signals6. Thêm cột is_rtz và rtz_zone (nhãn dòng
    trong bảng zone của zone đã bị phá; −1 = không có).
      · (i_sig, side) đã có trong S: chỉ bật is_rtz, ghi rtz_zone và nối tên; stop-loss, cụm nến, bằng chứng cũ giữ nguyên.
      · chưa có: thêm dòng mới — sl_src = 'r', cụm nến = cửa sổ i_k0 .. i_sig, năm loại bằng chứng cũ đều không có (kinds = 0, nf = 0, các cột vị
        trí −1). Dòng mới qua đúng các cửa stop-loss của signals6: đúng phía, ≤ s_max × ar20, < cap điểm (None = S_CAP; 0 = tắt)."""
    S = S.copy()
    key = pd.MultiIndex.from_arrays([S.i_sig.values, S.side.values])
    rk = pd.MultiIndex.from_arrays([R.i_sig.values, R.side.values])
    S['is_rtz'] = key.isin(rk)
    S['rtz_zone'] = pd.Series(R.zone.values.astype(np.int64), index=rk).reindex(key, fill_value=-1).values
    S.loc[S.is_rtz.values, 'ten'] = S.ten[S.is_rtz.values] + ' + ' + TEN_RT
    R = R[~rk.isin(key)].reset_index(drop=True)
    j, sd = R.i_sig.values.astype(np.int64), R.side.values.astype(np.int64)
    s0, ar = sd * (P['c'][j] - R.sl.values), P['ar20'][j]
    cap = S_CAP if cap is None else cap
    ok = s0 > 0
    if s_max:
        ok &= s0 <= s_max * ar
    if cap:
        ok &= s0 < cap
    R, j, sd, s0, ar = R[ok].reset_index(drop=True), j[ok], sd[ok], s0[ok], ar[ok]
    if not len(R):
        return S
    X = {}
    for k, t in S.dtypes.items():                         # giá trị "không có" theo kiểu cột, như v6.merge
        if t == bool:
            X[k] = np.zeros(len(R), bool)
        elif np.issubdtype(t, np.integer):
            X[k] = np.full(len(R), -1 if k.startswith(('k_', 'k0_')) or k in ('d_ref', 'z_ref') else 0, np.int64)
        elif np.issubdtype(t, np.floating):
            X[k] = np.full(len(R), np.nan)
        else:
            X[k] = np.full(len(R), '', object)
    X = pd.DataFrame(X)
    X['i_sig'], X['side'], X['sl'], X['i_k0'], X['i_k1'], X['sl_src'] = j, sd, R.sl.values, R.i_k0.values, j, 'r'
    W = v2.conds(P, X.assign(i_key=np.maximum(X.i_k0.values, j - 1)))
    for k in list(v2.WIN_NAMES) + ['win']:
        X[k] = W[k].values
    X['s0'], X['ar20'], X['slw'], X['is_rtz'], X['rtz_zone'], X['ten'] = s0, ar, R.sl.values, True, R.zone.values.astype(np.int64), TEN_RT
    F = trap.feat.signed(trap.feat.load(D), j, sd)
    for k in ('tr_15', 'tr_60', 'tr_240', 'mod_ny'):
        X[k] = F[k].values
    return pd.concat([S, X[S.columns]], ignore_index=True).sort_values(['i_sig', 'side'], kind='stable', ignore_index=True)


def signals7(D, P, mask, C=None, base=None, cv_back=CV_BACK, trap_kw=None, rtz=True, Z=None, **kw):
    """Lệnh của bản 7 (chưa lọc bối cảnh) có nến xác nhận thuộc `mask`. Năm loại bằng chứng cũ: lọc và cột như v6.signals6 (kw → v6.signals6:
    cap, s_max, di_kem). rtz = True: thêm bằng chứng thứ sáu "retest zone đã phá" (Z = bảng zone, None thì vung.zones()). Cột thêm: tu_xn (nến
    trap tự xác nhận), is_rtz, rtz_zone."""
    base = v6.base6(D, P) if base is None else base
    C = cands7(D, P, base, cv_back=cv_back, trap_kw=trap_kw) if C is None else C
    S = v6.signals6(D, P, mask, C=C, base=base, cv_back=cv_back, **kw)
    S['tu_xn'] = S.is_trap.values & (S.k_TRAPB.values == S.i_sig.values)          # nến trap tự xác nhận
    if not rtz:
        S['is_rtz'], S['rtz_zone'] = False, -1
        return S
    R = rtz_c(P, vung.zones() if Z is None else Z, D.seg)
    return them_rtz(D, P, S, R[np.asarray(mask, bool)[R.i_sig.values]].reset_index(drop=True), cap=kw.get('cap'), s_max=kw.get('s_max', S_MAX))


trades7 = v6.trades6


def boi_canh(D, P, S, N=None, **kw):
    """S + mọi cột của bc7.context7 (bối cảnh bản 6 + ghé zone + nhom của bản 7), giữ nguyên thứ tự và số dòng."""
    X = bc7.context7(D, P, S, N=N, **kw)
    assert X.index.equals(S.index) and not set(X.columns) & set(S.columns)
    return pd.concat([S, X], axis=1)


def ban7(D, P, mask, N=None, gio=True, **kw):
    """Tín hiệu của bản 7 = trong bối cảnh được vào (nhom thuộc bc7.VAO7) và ngoài giờ cấm. kw → signals7. Chấm bằng trades7(D, S) với cùng gio."""
    N = bc.Nguon(D) if N is None else N
    S = boi_canh(D, P, signals7(D, P, mask, **dict(dict(Z=N.Z), **kw)), N)
    return S[S.nhom.isin(bc7.VAO7).values & (v6._moc_cam(D, S, gio) == '')].reset_index(drop=True)


def bang_review(D, P, m, N=None, gio=True, **kw):
    """-> (S, T) như v6.bang_review: MỌI tín hiệu bản 7 kèm bối cảnh và moc_cam; T = bảng đã chấm, sắp theo i_sig, không có lệnh bị giờ cấm.
    Lệnh số x trên trang xem_lenh_v7.html là dòng x − 1 của T."""
    N = bc.Nguon(D) if N is None else N
    S = boi_canh(D, P, signals7(D, P, m, **dict(dict(Z=N.Z), **kw)), N)
    S['moc_cam'] = v6._moc_cam(D, S, gio)
    return S, trades7(D, S, gio=gio)
