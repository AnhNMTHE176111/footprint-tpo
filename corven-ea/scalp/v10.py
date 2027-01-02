# -*- coding: utf-8 -*-
"""Bản 10 (2027-01-02) = bản 9 sửa theo nhận xét của người học trên trang xem_lenh_v9.html (file nhan-xet-lenh-v9-vong1.csv ở gốc repo, 39 lệnh).
Đặc tả và phần mổ từng nhận xét: SPEC-BAN10.md. Số đo: r31_ban10.py → out/ban10_do.txt. Chỉ NQ, nến M1, chỉ lệnh tại zone. Bản 8 / 9 giữ nguyên.

    P = v10.prep(D)
    S, A = v10.bang_tin_hieu(D, P, m, N)     # mọi tín hiệu + bối cảnh bc10; A = bảng đã chấm (mọi nhóm, chỉ dùng để đối chiếu)
    T, loai = v10.loc10(A)                   # lệnh của bản 10: tại zone, đã bỏ zone có ba lệnh thua liên tiếp
    S, T = v10.bang_review(D, P, m, N)       # lệnh số x trên trang xem_lenh_v10.html là dòng x − 1 của T

NHỮNG GÌ ĐỔI Ở TÍN HIỆU (số lệnh = số trên trang bản 9). Mốc chọn theo ca người học đã chấm, KHÔNG theo tỉ lệ thắng:
  1. STOP-LOSS NGAY TRÊN BÓNG TRAP (lệnh 40, 43, 44: "SL đặt trên bóng trap", "ngay trên nơi bóng trap xuất hiện", "đặt dài quá khó TP"). Trước:
     mép ngoài của hàng 8 tick chứa bóng + 1 điểm — xa chỗ chấm bóng được vẽ tới 2,75 điểm. Nay: đúng giá chấm bóng trên chart (mức giá nhiều
     khối lượng bên nổ nhất trong hàng) + D_SL = 0,25 điểm (1 tick). Nhiều nến có bóng trap thì vẫn lấy bóng xa nhất.
  2. NẾN XÁC NHẬN BẰNG DELTA MẠNH (lệnh 25: "Vào từ cây 17h40 chứ"): nến chưa đóng vượt thân nến trap vẫn là nến xác nhận khi đã đóng vượt mép gần
     của thân nến trap, |delta| ≥ K_DM = 1 lần trung bình 20 nến trước và râu phía đóng cửa ≤ 1/4 biên độ. Nến 17:40: delta −35 so với trung bình
     23, râu dưới 0,25 điểm trên biên độ 11,5 điểm. (Bản 8 đã nhận nến có bóng phe thắng trong thân; nay thêm nến không có bóng mà delta mạnh.)
  3. TEST XONG CHUỖI MẤT CÂN BẰNG RỒI ĐÓNG MẠNH HẲN (lệnh 20: "vào từ cây 12h03… sau khi test thì kết quả là giá phi mạnh lên mà"): nến sau
     nến test không cần bóng, không cần delta đủ lớn, khi thân ≥ nửa biên độ, râu phía đóng cửa ≤ 1/3 biên độ, đóng vượt mọi nến từ nến test và
     vượt mép gần của chuỗi; delta không được ngược lệnh quá 5 % trung bình 20 nến. Nến 12:03: thân 65 %, delta 0, đóng trên cả nến test.
  4. RETEST ZONE ĐÃ PHÁ PHẢI THẤY RÕ BÊN THUA (lệnh 41: "nến chạm zone có tín hiệu gì cho bên thua"). "Nến chạm zone" tự nó không nói bên nào
     thua. Bóng phe thua bị kẹt nay chỉ được tính khi thuộc một trong ba dạng: nằm trong râu (bóng trap) · nổ trên nến đang đẩy giá ngược lệnh rồi
     giá quay lại vượt qua nó (phe đẩy giá vào zone thất bại) · nổ ngay trên nến xác nhận mà giá vẫn đóng mạnh ngược lại (bị hấp thụ). Lệnh 41 chỉ
     có bóng buy trên nến đang GIẢM, lúc giá đã rời zone đi xuống: không phải phe buy vừa đẩy lên rồi thua.
  5. TRẦN STOP-LOSS THEO BIÊN ĐỘ (nhận xét lệnh 3: "trap 22h09 và entry tại 22h12. Cải thiện thuật toán để bắt được entry này"): trần 30 điểm, riêng
     lúc biên độ lớn thì K_CAP = 1,6 lần biên độ trung bình 20 nến. Nến 22:12: trung bình 26,5 điểm → trần 42,4; stop-loss sau bóng 41,0 điểm.
BỐI CẢNH (bc10.py): zone giá đã ở quá lâu thì bỏ (lệnh 47 – 52); momentum mạnh thì không đánh ngược bằng một tín hiệu nhỏ (lệnh 12).
THEO THỨ TỰ THỜI GIAN (loc10):
  6. BA LỆNH THUA LIÊN TIẾP Ở MỘT ZONE THÌ BỎ ZONE ĐÓ (lệnh 39: "nếu ở 1 zone mà có 3 lệnh thua liên tiếp thì dừng, bỏ zone đó và đợi zone khác").
     Chỉ đếm lệnh đã đóng trước khi nến xác nhận mới đóng; thua = lệnh âm tiền.
  7. MỘT LẦN THẤT BẠI CHỈ VÀO MỘT LỆNH (suy ra từ các nhận xét "vào ở nến xác nhận đầu tiên", "vào muộn": lệnh 742, 762 bản 7, 588 bản 6, 25): cùng
     zone, cùng phía, mà bằng chứng mới nhất của tín hiệu (nến trap, nến test chuỗi, nến phân kỳ…) không mới hơn nến xác nhận của lệnh đã vào thì
     đó vẫn là thất bại cũ được xác nhận lần nữa → không vào thêm. Lệnh 12:03 vẫn có dù đã vào lúc 12:01, vì nến test 12:02 là bằng chứng mới.

Các công tắc chỉ để ĐO từng thay đổi; mặc định = luật đang dùng. Mọi thứ tại nến xác nhận j chỉ dùng nến ≤ j. Chưa có dòng nào là luật đã kiểm định."""
import numpy as np
import pandas as pd
from numba import njit
import bc
import bc10
import bong
import gio as giocam
import trap
import v2
import v6
import v7
import v8
import vung
from trap import data, BUF, HALF

D_SL = 0.25                   # stop-loss cách giá chấm bóng trap D_SL điểm (1 tick)
K_DM, W_DM = 1.0, v2.WICK_MAX     # nến xác nhận bằng delta: |delta| ≥ K_DM × trung bình 20 nến trước, râu phía đóng cửa ≤ W_DM × biên độ
K_CAP = 1.6                   # trần stop-loss = max(S_CAP, K_CAP × biên độ trung bình 20 nến)
N_THUA = 3                    # số lệnh thua liên tiếp ở một zone thì bỏ zone đó
G_TRAP, K_DL, AR_CAP, KILL_TOL, M_WICK = v8.G_TRAP, v8.K_DL, v8.AR_CAP, v8.KILL_TOL, v8.M_WICK
S_CAP, S_MAX, CV_BACK, G_RT, TEN_RT = v8.S_CAP, v8.S_MAX, v8.CV_BACK, v8.G_RT, v8.TEN_RT
# bộ công tắc ra đúng tín hiệu bản 8 / 9 (để đo và để test)
CU9 = dict(trap_kw=dict(slv='mep', buf=BUF, kdm=0.0), manh_stk=False, k_cap=0.0, rtz_kw=dict(ro=False))


# ---------------------------------------------------------------- 1. giá chấm bóng trap
@njit(cache=True)
def _nang(lptr, ltick, lask, lbid, dptr, dp, dside):
    """Giá chấm của từng bóng (như ve_v7.gia_nang_nhat): mức giá có khối lượng bên nổ lớn nhất trong hàng 8 tick; bằng nhau thì giá thấp hơn."""
    out = np.empty(len(dp))
    for i in range(len(dptr) - 1):
        for k in range(dptr[i], dptr[i + 1]):
            r = int(np.rint((dp[k] * 4 - 7.5) / 8))
            best, at = -1.0, np.nan
            for q in range(lptr[i], lptr[i + 1]):
                t = ltick[q]
                if (t - 4) // 8 == r:
                    v = lask[q] if dside[k] > 0 else lbid[q]
                    if v > best:
                        best, at = v, t / 4.0
            out[k] = at
    return out


@njit(cache=True)
def _dot_gia(o, h, l, c, dptr, dp, dside, dg, bptr, bp, bside):
    """Giá chấm của bóng trap xa nhất trên từng nến (NaN = không có). Bóng nào là bóng trap: đúng luật của v7._dot_lv7 (rong = True); vòng lệnh lớn:
    giá của nó. -> (tbg, tsg)."""
    n = len(o)
    tb, ts = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        top, bot = max(o[i], c[i]), min(o[i], c[i])
        for k in range(dptr[i], dptr[i + 1]):
            p, g = dp[k], dg[k]
            if dside[k] > 0 and (p - HALF >= top - 1e-9 or top + 1e-9 < p <= h[i] + 1e-9) and not tb[i] >= g:
                tb[i] = g
            if dside[k] < 0 and (p + HALF <= bot + 1e-9 or l[i] - 1e-9 <= p < bot - 1e-9) and not ts[i] <= g:
                ts[i] = g
        for k in range(bptr[i], bptr[i + 1]):
            p = bp[k]
            if bside[k] > 0 and p > top + 1e-9 and not tb[i] >= p:
                tb[i] = p
            if bside[k] < 0 and p < bot - 1e-9 and not ts[i] <= p:
                ts[i] = p
    return tb, ts


def prep(D):
    """v8.prep thêm dot_g (giá chấm của từng bóng) và tbg / tsg (giá chấm của bóng trap buy / sell xa nhất trên từng nến)."""
    P = dict(v8.prep(D)); Bg = bong.load(D)
    dptr, dp, dside = np.asarray(P['dot_ptr'], np.int64), np.ascontiguousarray(P['dot_p'], float), np.asarray(P['dot_side'], np.int64)
    P['dot_g'] = _nang(np.asarray(D.lv_ptr, np.int64), np.asarray(D.lv_tick, np.int64), np.asarray(D.lv_ask, float), np.asarray(D.lv_bid, float), dptr, dp, dside)
    P['tbg'], P['tsg'] = _dot_gia(P['o'], P['h'], P['l'], P['c'], dptr, dp, dside, P['dot_g'], Bg['big_ptr'].astype(np.int64), Bg['big_tick'] / 4.0,
                                  Bg['big_side'].astype(np.int64))
    assert (np.isfinite(P['tbg']) == np.isfinite(P['tbx'])).all() and (np.isfinite(P['tsg']) == np.isfinite(P['tsx'])).all()
    return P


# ---------------------------------------------------------------- 1, 2. nến trap và nến xác nhận
@njit(cache=True)
def _xn10(o, h, l, c, dl, madl, sess, tbx, tsx, wb, ws, winb, wins, ik, sd, lv, ext, edge, edge2, yeu, G, clvmin, kdl, kill_tol, buf, tu_wick, tu_body,
          manh_wick, kdm, wdm):
    """Lõi của v8._xn8 ở bộ tham số mặc định của bản 8 (kill = 3, slb, tu, tu_dot, manh, win_in đều bật, wick = 1) và thêm một đường xác nhận:
    nến chưa đóng vượt thân nến trap (edge) được nhận khi đã vượt mép gần (edge2) VÀ (có bóng phe thắng chạm thân + râu phía đóng cửa ≤ manh_wick)
    HOẶC (kdm > 0: |delta| ≥ kdm × madl + râu phía đóng cửa ≤ wdm). tbx / tsx, lv: mức để đặt stop-loss (mép hàng hay giá chấm — người gọi chọn).
    Ra: (vị trí nến trap, nến xác nhận, und), stop-loss."""
    K, n = len(ik), len(o)
    out, sl = np.empty((K, 3), np.int64), np.empty(K)
    m = 0
    for q in range(K):
        i, s = ik[q], sd[q]
        e = -ext[q] if s > 0 else ext[q]
        b, und = (-lv[q] if s > 0 else lv[q]), 0
        top = h[i] if s > 0 else -l[i]
        opp = top
        rg = h[i] - l[i]
        if yeu[q] == 0 and rg > 0 and s * (c[i] - o[i]) > 0 and s * dl[i] > 0 and v8._dl_ok(dl, madl, i, kdl) \
                and (h[i] - c[i] if s > 0 else c[i] - l[i]) <= tu_wick * rg + 1e-9 \
                and (abs(c[i] - o[i]) >= tu_body * rg - 1e-9 or (wb[i] if s > 0 else ws[i])):
            out[m, 0], out[m, 1], out[m, 2] = q, i, 0
            sl[m] = -s * b - s * buf
            m += 1
            continue
        for j in range(i + 1, min(i + G, n - 1) + 1):
            if sess[j] != sess[i]:
                break
            aj = -l[j] if s > 0 else h[j]
            x = -tsx[j] if s > 0 else tbx[j]
            if x > b:
                b = x
            rj = h[j] - l[j]
            wk = h[j] - c[j] if s > 0 else c[j] - l[j]
            ok = v2._cf(o, h, l, c, dl, j, s, clvmin, True) and v8._dl_ok(dl, madl, j, kdl)
            if ok and not s * (c[j] - edge[q]) > 0:
                dot = (wb[j] if s > 0 else ws[j]) and wk <= manh_wick * rj + 1e-9
                dm = kdm > 0 and abs(dl[j]) >= kdm * madl[j] and wk <= wdm * rj + 1e-9          # madl NaN → không đạt
                if not ((dot or dm) and s * (c[j] - edge2[q]) > 0):
                    ok = False
            if ok and yeu[q] == 1 and not (c[j] > h[i] if s > 0 else c[j] < l[i]):
                ok = False
            if ok and und == 1 and not s * c[j] > opp:
                ok = False
            if ok and not ((winb[j] if s > 0 else wins[j]) or s * c[j] > top):
                ok = False
            if ok:
                out[m, 0], out[m, 1], out[m, 2] = q, j, und
                sl[m] = -s * b - s * buf
                m += 1
                break
            if aj > e:
                und = 1
            if (-c[j] if s > 0 else c[j]) > e + kill_tol:
                break
            opp = max(opp, h[j] if s > 0 else -l[j])
    return out[:m].copy(), sl[:m].copy()


def trap_c10(P, G=G_TRAP, clv=v2.CLV, kdl=K_DL, kill_tol=KILL_TOL, slv='cham', buf=D_SL, kdm=K_DM, wdm=W_DM):
    """Bảng ứng viên bóng trap của bản 10 (cột như v6.trap_c). slv: 'cham' = stop-loss tính từ giá chấm bóng; 'mep' = từ mép ngoài của hàng (bản 8, 9).
    slv = 'mep', buf = 1, kdm = 0 ra đúng v8.trap_c8."""
    K = v7.k_trap7(P, True)
    f = lambda k, t=np.int64: K[k].values.astype(t)
    o, c = P['o'], P['c']
    ik, sd = f('i_key'), f('side')
    tb, ts = (P['tbg'], P['tsg']) if slv == 'cham' else (P['tbx'], P['tsx'])
    lv = np.where(sd > 0, ts[ik], tb[ik]).astype(float)
    edge2 = np.where(sd > 0, np.minimum(o, c)[ik], np.maximum(o, c)[ik]).astype(float)
    winb, wins = v8.win_nen(P)
    R, sl = _xn10(o, P['h'], P['l'], c, P['dl'], np.asarray(P['madl'], float), P['sess'], tb, ts, np.asarray(P['wb'], bool), np.asarray(P['ws'], bool),
                  winb, wins, ik, sd, lv, f('ext', float), f('edge', float), edge2, f('yeu'), int(G), float(clv), float(kdl), float(kill_tol), float(buf),
                  float(v8.TU_WICK), float(v8.TU_BODY), float(M_WICK), float(kdm), float(wdm))
    k = ik[R[:, 0]]
    return v6._tab('TRAPB', sd[R[:, 0]], 't', i_ev=k, i_k0=k, i_sig=R[:, 1], sl=sl, und=R[:, 2])


# ---------------------------------------------------------------- 3. test xong chuỗi mất cân bằng rồi đóng mạnh hẳn
@njit(cache=True)
def _stk10(o, h, l, c, dl, madl, sess, z, zlo, zhi, sd, look, Gb, body, wick, kdl):
    """Mọi chuỗi mất cân bằng của phía sd (z[i] = nến i tạo chuỗi, hộp zlo[i] .. zhi[i]): nến test đầu tiên t như trap._b (trong look nến, chạm mép
    gần), rồi nến j đầu tiên trong t + 1 .. t + Gb "đóng mạnh hẳn":
      · thân thuận lệnh ≥ body × biên độ, râu phía đóng cửa ≤ wick × biên độ;
      · đóng vượt cực trị phía thuận lệnh của mọi nến t .. j − 1 và vượt mép gần của chuỗi;
      · delta không ngược lệnh quá kdl × madl (delta bằng 0 vẫn được).
    Nến tạo chuỗi, nến test hay nến sau đó đóng xuyên mép xa của chuỗi thì chuỗi chết. -> dòng (j, t, nến tạo chuỗi)."""
    n, out = len(o), []
    for i in range(n):
        if not z[i]:
            continue
        lo, hi = (zlo[i], zhi[i]) if sd > 0 else (-zhi[i], -zlo[i])
        if sd * c[i] < lo - 1e-9:
            continue
        t = -1
        for k in range(i + 1, min(i + look, n - 1) + 1):
            if sess[k] != sess[i]:
                break
            if (l[k] if sd > 0 else -h[k]) <= hi + 1e-9:
                t = k
                break
        if t < 0:
            continue
        opp = -np.inf
        for j in range(t, min(t + Gb, n - 1) + 1):
            if sess[j] != sess[i] or sd * c[j] < lo - 1e-9:
                break
            rg = h[j] - l[j]
            wk = h[j] - c[j] if sd > 0 else c[j] - l[j]
            if j > t and rg > 0 and sd * (c[j] - o[j]) >= body * rg - 1e-9 and wk <= wick * rg + 1e-9 and sd * c[j] > max(opp, hi) + 1e-9 \
                    and sd * dl[j] >= -kdl * madl[j]:
                out.append((j, t, i))
                break
            opp = max(opp, h[j] if sd > 0 else -l[j])
    return out


def chuoi(D, P, frames=None):
    """Các chuỗi mất cân bằng của nến M1 và nến M5 (nến M5 biết khi nó đóng), cùng nguồn với v2.stkr. -> [(tf, phía, z, zlo, zhi)]."""
    out = [(1, sd, np.asarray(P['z' + k], bool), P[f'z{k}_lo'], P[f'z{k}_hi']) for k, sd in (('B', 1), ('S', -1))]
    for tf in v2.TFS['STKR']:
        if tf == 1:
            continue
        X = (frames or {}).get(tf) or v2.trig.Frame(D, tf)
        for k, sd in (('B', 1), ('S', -1)):
            q = np.flatnonzero((X.F['stk' + k] >= 3) & (X.isig >= 0))
            z, lo, hi = np.zeros(D.n, bool), np.zeros(D.n), np.zeros(D.n)
            z[X.isig[q]], lo[X.isig[q]], hi[X.isig[q]] = True, X.F[f'stk{k}_lo'][q], X.F[f'stk{k}_hi'][q]
            out.append((tf, sd, z, lo, hi))
    return out


def stk_manh(D, P, CH=None, look=20, Gb=2, body=v2.BODY_MIN, wick=v6.WICK_CF, kdl=K_DL):
    """Ứng viên "test xong chuỗi rồi đóng mạnh hẳn" (cột như v6.stk_c). Stop-loss như v5.stk_c: sau mép xa của chuỗi 1 điểm; nến xác nhận vừa lập cực
    trị mới so với các nến từ nến test và vượt mép xa của chuỗi thì sau râu nến xác nhận 1 điểm."""
    f = lambda k: np.ascontiguousarray(P[k], float)
    o, h, l, c, dl, madl = (f(k) for k in ('o', 'h', 'l', 'c', 'dl', 'madl'))
    parts = []
    for tf, sd, z, lo, hi in (chuoi(D, P) if CH is None else CH):
        lo, hi = np.ascontiguousarray(lo, float), np.ascontiguousarray(hi, float)
        R = np.array(_stk10(o, h, l, c, dl, madl, np.asarray(P['sess'], np.int64), z, lo, hi, sd, look * tf, int(Gb), float(body), float(wick), float(kdl)),
                     np.int64).reshape(-1, 3)
        j, t, i = R.T
        xa = np.array([(min(l[b], lo[k]) if l[b] < l[a:b].min() else lo[k]) if sd > 0 else (max(h[b], hi[k]) if h[b] > h[a:b].max() else hi[k])
                       for b, a, k in R], float)
        parts.append(v6._tab('STKR', np.full(len(R), sd), 'z', tf=np.full(len(R), tf), i_ev=t, i_k0=t, i_sig=j, sl=xa - sd * BUF, zlo=lo[i], zhi=hi[i], i_ref=i))
    return pd.concat(parts, ignore_index=True)


def gop_stk(A, B):
    """A = ứng viên test lại chuỗi của bản 9, B = ứng viên đóng mạnh hẳn. Mỗi chuỗi (khung, phía, nến tạo chuỗi) giữ nến xác nhận SỚM NHẤT; cùng nến
    thì giữ dòng của A."""
    X = pd.concat([A, B], ignore_index=True)
    return X.sort_values('i_sig', kind='stable').drop_duplicates(['tf', 'side', 'i_ref']).sort_index().reset_index(drop=True)


def cands10(D, P, base=None, trap_kw=None, manh_stk=True, CH=None, cv_back=CV_BACK, kdl=K_DL):
    """Mọi ứng viên của năm loại bằng chứng: bóng trap từ trap_c10, test lại chuỗi thêm stk_manh, ba loại còn lại như v8.cands8."""
    B = v6.base6(D, P) if base is None else base
    cf = v8.cf8(P, kdl=kdl)
    k = v6.stk_c(P, B['stk'], cf)
    return pd.concat([trap_c10(P, **(trap_kw or {})), v6.div_c(P, cf, G=v6.G_O, cv_back=cv_back), v6.exh_c(P, B['exh'], cf, v6.G_O), v6.abs_c(P, cf),
                      gop_stk(k, stk_manh(D, P, CH)) if manh_stk else k], ignore_index=True)


# ---------------------------------------------------------------- 4. retest zone đã phá: phải thấy rõ bên thua
def ben_thua(P, j, s, G=G_RT, ro=True):
    """Bóng phe thua bị kẹt của lệnh phía s có nến xác nhận j -> (nến có bóng, giá chấm) của bóng GẦN nhất, hoặc (−1, nan).
    Xét các nến j − G .. j cùng phiên, bóng phe −s mà cả hàng 8 tick nằm sau giá đóng của nến j. ro = True: bóng ở nến t chỉ được tính khi
      · là bóng trap (nằm trong râu phía thua), hoặc
      · nến t đóng ngược lệnh (phe −s đang đẩy giá, rồi giá quay lại vượt qua bóng), hoặc
      · t = j (nổ ngay trên nến xác nhận mà giá vẫn đóng theo lệnh: bị hấp thụ).
    ro = False: mọi bóng bị kẹt (đúng điều kiện của bản 8)."""
    o, c, pt, p, sd, g = P['o'], P['c'], P['dot_ptr'], P['dot_p'], P['dot_side'], P['dot_g']
    tr = P['tbx'] if s < 0 else P['tsx']
    for t in range(j, max(j - G, 0) - 1, -1):
        if P['sess'][t] != P['sess'][j]:
            break
        if ro and not (t == j or s * (c[t] - o[t]) < 0 or np.isfinite(tr[t])):
            continue
        top, bot = max(o[t], c[t]), min(o[t], c[t])
        for k in range(pt[t], pt[t + 1]):
            if sd[k] != -s or s * (c[j] - p[k]) - HALF < -1e-9:
                continue
            rau = (p[k] - HALF >= top - 1e-9 or p[k] > top + 1e-9) if s < 0 else (p[k] + HALF <= bot + 1e-9 or p[k] < bot - 1e-9)
            if not ro or t == j or s * (c[t] - o[t]) < 0 or rau:
                return t, float(g[k])
    return -1, np.nan


# ---------------------------------------------------------------- gộp, lọc
def tran(ar20, k_cap=K_CAP):
    """Trần stop-loss (điểm) theo biên độ trung bình 20 nến."""
    return np.maximum(S_CAP, k_cap * np.asarray(ar20, float))


def signals10(D, P, mask, base=None, trap_kw=None, manh_stk=True, CH=None, k_cap=K_CAP, rtz_kw=None, ar_cap=AR_CAP, Z=None):
    """Mọi tín hiệu của bản 10 (chưa lọc bối cảnh) có nến xác nhận thuộc mask. Gộp, bằng chứng đi kèm, cột: như v8.signals8 (gọi thẳng với trần
    stop-loss mở, rồi lọc bằng tran()). Cột thêm: tran, k_thua / g_thua (nến và giá chấm của bóng phe thua bị kẹt, chỉ cho lệnh có retest; −1 / NaN).
    CU9 = bộ tham số ra đúng v8.signals8."""
    base = v6.base6(D, P) if base is None else base
    C = cands10(D, P, base, trap_kw, manh_stk, CH)
    loc = lambda X: X[X.s0.values < tran(X.ar20.values, k_cap)].reset_index(drop=True)
    S = loc(v8.signals8(D, P, mask, C=C, base=base, cap=1e9, ar_cap=0, rtz=False))
    R = v8.rtz_c8(P, vung.zones() if Z is None else Z, D.seg)
    S = loc(v7.them_rtz(D, P, S, R[np.asarray(mask, bool)[R.i_sig.values]].reset_index(drop=True), cap=1e9))      # lọc trần trước khi ghép: như bản 8
    if ar_cap:
        S = S[S.ar20.values < ar_cap].reset_index(drop=True)
    S['tran'] = tran(S.ar20.values, k_cap)
    ro = (rtz_kw or {}).get('ro', True)
    bt = [ben_thua(P, int(j), int(s), ro=ro) if r else (-1, np.nan) for j, s, r in zip(S.i_sig.values, S.side.values, S.is_rtz.values)]
    S['k_thua'], S['g_thua'] = np.array([b[0] for b in bt], np.int64), np.array([b[1] for b in bt], float)
    mat = S.is_rtz.values & (S.k_thua.values < 0)                       # retest mà không thấy bên thua: bỏ bằng chứng này, không còn bằng chứng nào thì bỏ lệnh
    S = S[~(mat & (S.sl_src.values == 'r'))].reset_index(drop=True)
    mat = S.is_rtz.values & (S.k_thua.values < 0)
    S.loc[mat, 'ten'] = S.ten[mat].str.replace(' + ' + TEN_RT, '', regex=False)
    S.loc[mat, 'rtz_zone'], S.loc[mat, 'is_rtz'] = -1, False
    return S


def trades10(D, S, gio=True):
    """Chấm như v6.trades6 (mỗi tín hiệu một lệnh, đích 2 lần stop-loss, phí 0,5 điểm, giờ cấm); khoảng stop-loss tính từ giá vào cũng phải dưới
    trần tran() của chính lệnh đó."""
    T = trap.score(D, S, rr=v2.RR, max_bars=v2.MAX_BARS, one=False)
    T = T[T.s.values < T.tran.values].reset_index(drop=True)
    return T if gio is False else giocam.ap(D, T, cost=trap.COST, **({} if gio is True else gio))


def boi_canh(D, P, S, N=None, **kw):
    """S + mọi cột của bc10.context10, giữ nguyên thứ tự và số dòng."""
    X = bc10.context10(D, P, S, N=N, **kw)
    assert X.index.equals(S.index) and not set(X.columns) & set(S.columns)
    return pd.concat([S, X], axis=1)


# ---------------------------------------------------------------- 6, 7. hai luật theo thứ tự thời gian
def moi_nhat(A):
    """Nến của bằng chứng mới nhất tự ra lệnh: i_k1 của v6.merge (nến trap, nến test chuỗi, nến phân kỳ, kiệt sức, bóng bị hấp thụ); lệnh chỉ có
    retest: nến có bóng phe thua bị kẹt."""
    return np.where(A.sl_src.values == 'r', A.k_thua.values, A.i_k1.values).astype(np.int64)


def loc10(A, n_thua=N_THUA, mot=True):
    """A = bảng đã chấm có cột nhom. -> (T, loai): T = các lệnh của bản 10 theo thứ tự nến xác nhận, đánh số lại từ 0; loai = các tín hiệu đạt bối
    cảnh nhưng bị bỏ, thêm cột vi_sao: 'thua' (zone đã có n_thua lệnh thua liên tiếp) hoặc 'cu' (bằng chứng đã dùng cho lệnh trước).
    Đi lần lượt từng tín hiệu, chỉ lệnh ĐÃ VÀO mới được đếm. Tại nến xác nhận j, các lệnh của cùng zone đã đóng (i_exit_p ≤ j) xếp theo lúc đóng (cùng
    lúc thì theo lúc vào); có lúc nào đủ n_thua lệnh âm tiền (R_p < 0) liền nhau thì zone bị bỏ tới hết hạn. n_thua = 0, mot = False: tắt từng luật.
    Cột thêm zv_thua: zone đang có mấy lệnh thua liền nhau ở cuối chuỗi, tính tới nến xác nhận (để ghi trên trang)."""
    X = A[A.nhom.isin(bc10.VAO10).values].sort_values(['i_sig', 'side'], kind='stable').reset_index(drop=True)
    vi, so, lt = np.full(len(X), '', object), {}, np.zeros(len(X), np.int64)
    for x, (z, s, j, k1, e, r) in enumerate(zip(X.zv_id.values, X.side.values, X.i_sig.values, moi_nhat(X), X.i_exit_p.values, X.R_p.values)):
        L = so.setdefault(int(z), [])
        k = mx = 0
        for _, _, r0, _, _ in sorted(t for t in L if t[0] <= j):
            k = k + 1 if r0 < 0 else 0
            mx = max(mx, k)
        lt[x] = k
        if n_thua and mx >= n_thua:
            vi[x] = 'thua'
        elif mot and any(s0 == s and k1 <= j0 for _, _, _, s0, j0 in L):
            vi[x] = 'cu'
        else:
            L.append((int(e), x, float(r), int(s), int(j)))
    X['zv_thua'] = lt
    return X[vi == ''].reset_index(drop=True), X[vi != ''].assign(vi_sao=vi[vi != '']).reset_index(drop=True)


def bang_tin_hieu(D, P, m, N=None, gio=True, ctx_kw=None, **kw):
    """-> (S, A): MỌI tín hiệu của signals10 kèm bối cảnh bc10 và moc_cam; A = bảng đã chấm, sắp theo i_sig, không có lệnh bị giờ cấm."""
    N = bc.Nguon(D) if N is None else N
    S = boi_canh(D, P, signals10(D, P, m, **dict(dict(Z=N.Z), **kw)), N, **(ctx_kw or {}))
    S['moc_cam'] = v6._moc_cam(D, S, gio)
    return S, trades10(D, S, gio=gio).reset_index(drop=True)


def bang_review(D, P, m, N=None, gio=True, ctx_kw=None, loc_kw=None, **kw):
    """-> (S, T). Lệnh số x trên trang xem_lenh_v10.html là dòng x − 1 của T."""
    S, A = bang_tin_hieu(D, P, m, N, gio, ctx_kw, **kw)
    return S, loc10(A, **(loc_kw or {}))[0]
