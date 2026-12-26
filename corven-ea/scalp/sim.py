# -*- coding: utf-8 -*-
"""Chấm lệnh stop hẹp (dưới 4 điểm NQ) trên nến M1.

Stop 1–3 điểm nhỏ hơn biên độ một nến M1 (trung vị 10,75 điểm), nên nhiều lệnh có cả stop lẫn đích nằm trong
CÙNG một nến và nến M1 không cho biết cái nào tới trước. Vì vậy mỗi lệnh được chấm HAI lần:

    optimistic=False  chỗ nào M1 không phân xử được thì tính là bất lợi cho lệnh  (kịch bản xấu)
    optimistic=True   chỗ đó tính là có lợi cho lệnh                             (kịch bản tốt)

Lệnh "chắc chắn" = hai kịch bản cho cùng kết quả ở cùng một nến. Tỉ lệ thắng thật nằm giữa hai kịch bản.

Luật chấm (side = +1 buy, −1 sell; s = khoảng stop tính bằng điểm; đích = rr × s):
- Tín hiệu biết lúc ĐÓNG nến M1 `i_sig`. Nến kế `e = i_sig + 1` phải cùng phiên và cách không quá 5 phút.
- Lệnh market (`entry_px` = NaN): khớp ở `o[e]`; stop và đích đo từ giá khớp.
- Lệnh limit (`entry_px` = giá): chờ từ nến `e` tới hết nến `i_sig + wait` (cùng phiên).
    · nến mở cửa đã ở phía tốt hơn hoặc bằng giá limit  ⇒ khớp ở giá mở (giá tốt hơn);
    · không thì cần giá đi XUYÊN giá limit ít nhất `through` (mặc định 1 tick) mới tính khớp, khớp ở giá limit;
    · stop và đích là mức tuyệt đối tính từ GIÁ LIMIT (đặt sẵn từ trước), không dời theo giá khớp.
- Nến khớp limit giữa chừng: phần chạy thuận của nến có thể xảy ra TRƯỚC lúc khớp, nên
    · chạm stop ⇒ thua (kịch bản tốt: thắng nếu nến cũng chạm đích);
    · không chạm stop: đóng cửa ≥ đích ⇒ thắng chắc; chỉ có đỉnh ≥ đích ⇒ kịch bản tốt thắng, kịch bản xấu giữ lệnh.
- Lệnh stop vào theo hướng phá vỡ (`order='stop'`: buy stop đặt TRÊN giá, sell stop đặt DƯỚI giá) tại `entry_px`:
    · nến mở cửa đã ở ngoài hoặc bằng giá đặt ⇒ khớp ở giá mở (giá xấu hơn); mở cửa vượt luôn cả đích ⇒ bỏ lệnh;
    · không thì giá chạm giá đặt là khớp, khớp ở giá đặt; stop-loss và đích tính từ GIÁ ĐẶT.
- Nến khớp lệnh stop giữa chừng: mọi giá phía ngoài giá đặt đều xảy ra SAU lúc khớp, còn cực trị phía ngược lại
  có thể xảy ra TRƯỚC lúc khớp, nên
    · đóng cửa ở sau stop-loss ⇒ thua (kịch bản tốt: thắng nếu nến cũng chạm đích);
    · chỉ có râu chạm stop-loss: kịch bản xấu thua; kịch bản tốt thắng nếu chạm đích, không thì giữ lệnh;
    · không chạm stop-loss: chạm đích ⇒ thắng chắc.
- Các nến khác (kể cả nến vào lệnh market / khớp ở giá mở): chạm cả hai ⇒ xấu = thua, tốt = thắng.
- Nến sau mở cửa vượt stop ⇒ thoát ở giá mở (lỗ hơn 1R); mở cửa vượt đích ⇒ chốt ở giá mở.
- Hết `max_bars` nến hoặc hết phiên ⇒ thoát ở giá đóng (mã 4).

Kết quả: `res` 0 không vào được / không khớp · 1 chốt đích · 2 chạm stop · 4 hết giờ.
`pnl` tính bằng điểm, CHƯA trừ phí. `mfe` / `mae` (điểm, số dương) chỉ cộng các nến đã qua TRƯỚC nến thoát
(lệnh thoát vì hết giờ thì cộng cả nến thoát, vì thoát ở giá đóng).

Ghi chú (từ đợt test): (1) hai kịch bản không phải cận chặt của pnl — hiếm khi kịch bản xấu giữ lệnh rồi gặp khe hở
có lợi nên pnl lớn hơn kịch bản tốt, hoặc kịch bản tốt giữ lệnh rồi gặp khe hở bất lợi; kết quả THẮNG / THUA thật thì
luôn nằm giữa hai kịch bản (đã đối chiếu với đường giá từng tick); (2) lệnh limit mở cửa đúng bằng giá limit thì khớp ngay, không cần xuyên `through`;
(3) limit khớp ở giá mở đã nằm sau stop-loss ⇒ mã 2, pnl 0; (4) `wait` và `max_bars` đếm theo số nến, khe hở thời gian
trên 5 phút chỉ kiểm ở nến kế tín hiệu; (5) lệnh stop: giá đặt cách giá mở nến khớp từ s điểm trở lên thì kịch bản xấu
luôn thua (râu nến chắc chắn chạm stop-loss) — vì vậy chỉ đặt lệnh stop khi giá đã ở sát mức; `mae` của nến khớp giữa chừng
chỉ tính tới giá đóng; lệnh stop khớp đúng giá đặt, trượt giá phải cộng vào `cost`.
"""
import numpy as np
import pandas as pd
from numba import njit

EPS = 1e-9
NONE, WIN, LOSS, TIME = 0, 1, 2, 4
KEYS = ('res', 'pnl', 'i_fill', 'i_exit', 'mfe', 'mae', 'fill')


def _one(t, o, h, l, c, sess, i, sd, epx, s, rr, wait, max_bars, through, opt):
    """Chấm một lệnh -> (res, pnl, i_fill, i_exit, mfe, mae, fill)."""
    n, e = len(o), i + 1
    nan = np.nan
    if i < 0 or e >= n or sess[e] != sess[i] or t[e] - t[i] > 300 or not s > EPS:
        return 0, nan, -1, -1, nan, nan, nan
    at_open = True
    if np.isnan(epx):
        jf, fill, ref = e, o[e], o[e]
    else:
        ref, jf, fill = epx, -1, nan
        j = e
        while j < n and sess[j] == sess[i] and j - i <= wait:
            if sd * (o[j] - epx) <= EPS:
                jf, fill = j, o[j]
                break
            adv = l[j] if sd > 0 else h[j]
            if sd * (adv - epx) <= -through + EPS:
                jf, fill, at_open = j, epx, False
                break
            j += 1
        if jf < 0:
            return 0, nan, -1, -1, nan, nan, nan
    S = ref - sd * s
    T = ref + sd * rr * s
    if sd * (fill - S) <= EPS:                       # khớp ở giá mở đã nằm sau stop: thoát ngay, hoà trước phí
        return 2, 0.0, jf, jf, 0.0, 0.0, fill
    mfe = mae = 0.0
    j = jf
    while True:
        if j > jf:
            if sd * (o[j] - S) <= EPS:
                return 2, sd * (o[j] - fill), jf, j, mfe, mae, fill
            if sd * (o[j] - T) >= -EPS:
                return 1, sd * (o[j] - fill), jf, j, mfe, mae, fill
        fav, adv = (h[j], l[j]) if sd > 0 else (l[j], h[j])
        hs = sd * (adv - S) <= EPS
        ht = sd * (fav - T) >= -EPS
        if j == jf and not at_open:
            if hs:
                if ht and opt:
                    return 1, sd * (T - fill), jf, j, mfe, mae, fill
                return 2, sd * (S - fill), jf, j, mfe, mae, fill
            if sd * (c[j] - T) >= -EPS or (ht and opt):
                return 1, sd * (T - fill), jf, j, mfe, mae, fill
            mfe = max(mfe, sd * (c[j] - fill))
        else:
            if hs and ht:
                if opt:
                    return 1, sd * (T - fill), jf, j, mfe, mae, fill
                return 2, sd * (S - fill), jf, j, mfe, mae, fill
            if hs:
                return 2, sd * (S - fill), jf, j, mfe, mae, fill
            if ht:
                return 1, sd * (T - fill), jf, j, mfe, mae, fill
            mfe = max(mfe, sd * (fav - fill))
        mae = max(mae, -sd * (adv - fill))
        if j == n - 1 or sess[j + 1] != sess[j] or j - jf + 1 >= max_bars:
            return 4, sd * (c[j] - fill), jf, j, mfe, mae, fill
        j += 1


def _one_stop(t, o, h, l, c, sess, i, sd, epx, s, rr, wait, max_bars, opt):
    """Chấm một lệnh stop vào theo hướng phá vỡ -> (res, pnl, i_fill, i_exit, mfe, mae, fill)."""
    n, e = len(o), i + 1
    nan = np.nan
    if i < 0 or e >= n or sess[e] != sess[i] or t[e] - t[i] > 300 or not s > EPS or np.isnan(epx):
        return 0, nan, -1, -1, nan, nan, nan
    S = epx - sd * s
    T = epx + sd * rr * s
    jf, fill, at_open = -1, nan, True
    j = e
    while j < n and sess[j] == sess[i] and j - i <= wait:
        if sd * (o[j] - epx) >= -EPS:
            jf, fill = j, o[j]
            break
        fav = h[j] if sd > 0 else l[j]
        if sd * (fav - epx) >= -EPS:
            jf, fill, at_open = j, epx, False
            break
        j += 1
    if jf < 0 or sd * (fill - T) >= -EPS:
        return 0, nan, -1, -1, nan, nan, nan
    mfe = mae = 0.0
    j = jf
    while True:
        if j > jf:
            if sd * (o[j] - S) <= EPS:
                return 2, sd * (o[j] - fill), jf, j, mfe, mae, fill
            if sd * (o[j] - T) >= -EPS:
                return 1, sd * (o[j] - fill), jf, j, mfe, mae, fill
        fav, adv = (h[j], l[j]) if sd > 0 else (l[j], h[j])
        hs = sd * (adv - S) <= EPS
        ht = sd * (fav - T) >= -EPS
        if j == jf and not at_open:
            if sd * (c[j] - S) <= EPS:
                if ht and opt:
                    return 1, sd * (T - fill), jf, j, mfe, mae, fill
                return 2, sd * (S - fill), jf, j, mfe, mae, fill
            if hs:
                if ht and opt:
                    return 1, sd * (T - fill), jf, j, mfe, mae, fill
                if not opt:
                    return 2, sd * (S - fill), jf, j, mfe, mae, fill
            elif ht:
                return 1, sd * (T - fill), jf, j, mfe, mae, fill
            mfe = max(mfe, sd * (fav - fill))
            mae = max(mae, -sd * (c[j] - fill))
        else:
            if hs and ht:
                if opt:
                    return 1, sd * (T - fill), jf, j, mfe, mae, fill
                return 2, sd * (S - fill), jf, j, mfe, mae, fill
            if hs:
                return 2, sd * (S - fill), jf, j, mfe, mae, fill
            if ht:
                return 1, sd * (T - fill), jf, j, mfe, mae, fill
            mfe = max(mfe, sd * (fav - fill))
            mae = max(mae, -sd * (adv - fill))
        if j == n - 1 or sess[j + 1] != sess[j] or j - jf + 1 >= max_bars:
            return 4, sd * (c[j] - fill), jf, j, mfe, mae, fill
        j += 1


_one_nb = njit(cache=True)(_one)
_one_stop_nb = njit(cache=True)(_one_stop)


@njit(cache=True)
def _run(t, o, h, l, c, sess, i_sig, side, epx, s, rr, wait, max_bars, through, opt, stop):
    m = len(i_sig)
    F = np.empty((4, m))
    I = np.empty((3, m), np.int64)
    for q in range(m):
        if stop:
            r = _one_stop_nb(t, o, h, l, c, sess, i_sig[q], side[q], epx[q], s[q], rr, wait, max_bars, opt)
        else:
            r = _one_nb(t, o, h, l, c, sess, i_sig[q], side[q], epx[q], s[q], rr, wait, max_bars, through, opt)
        I[0, q], I[1, q], I[2, q] = r[0], r[2], r[3]
        F[0, q], F[1, q], F[2, q], F[3, q] = r[1], r[4], r[5], r[6]
    return F, I


def _prep(i_sig, side, sl_dist, entry_px):
    i_sig = np.asarray(i_sig, np.int64)
    m = len(i_sig)
    side = np.broadcast_to(np.asarray(side, np.int64), m).astype(np.int64)
    s = np.broadcast_to(np.asarray(sl_dist, float), m).astype(float)
    if entry_px is None:
        epx = np.full(m, np.nan)
    else:
        epx = np.broadcast_to(np.asarray(entry_px, float), m).astype(float)
    return i_sig, side, s, epx


def run(D, i_sig, side, sl_dist, rr=2.0, entry_px=None, wait=10, max_bars=120, through=0.25, optimistic=False,
        order='limit'):
    """Chấm một kịch bản -> dict mảng theo lệnh (KEYS). `order`: 'limit' (mặc định; entry_px NaN = market) hoặc 'stop'."""
    if order not in ('limit', 'stop'):
        raise ValueError(order)
    i_sig, side, s, epx = _prep(i_sig, side, sl_dist, entry_px)
    F, I = _run(D.t, D.o, D.h, D.l, D.c, D.sess, i_sig, side, epx, s, float(rr), int(wait), int(max_bars),
                float(through), bool(optimistic), order == 'stop')
    return dict(res=I[0], pnl=F[0], i_fill=I[1], i_exit=I[2], mfe=F[1], mae=F[2], fill=F[3])


def run_py(D, i_sig, side, sl_dist, rr=2.0, entry_px=None, wait=10, max_bars=120, through=0.25, optimistic=False,
           order='limit'):
    """Như run() nhưng Python thuần (chậm, để test đối chiếu)."""
    if order not in ('limit', 'stop'):
        raise ValueError(order)
    i_sig, side, s, epx = _prep(i_sig, side, sl_dist, entry_px)
    if order == 'stop':
        rows = [_one_stop(D.t, D.o, D.h, D.l, D.c, D.sess, int(i), int(sd), float(p), float(x), float(rr), int(wait),
                          int(max_bars), bool(optimistic)) for i, sd, p, x in zip(i_sig, side, epx, s)]
    else:
        rows = [_one(D.t, D.o, D.h, D.l, D.c, D.sess, int(i), int(sd), float(p), float(x), float(rr), int(wait),
                     int(max_bars), float(through), bool(optimistic)) for i, sd, p, x in zip(i_sig, side, epx, s)]
    return {k: np.array([r[j] for r in rows]) for j, k in enumerate(KEYS)}


def run2(D, i_sig, side, sl_dist, rr=2.0, entry_px=None, wait=10, max_bars=120, through=0.25, cost=0.5, order='limit'):
    """Chấm cả hai kịch bản -> DataFrame theo lệnh.

    Cột: i_sig, side, s, i_fill, fill, res_p / pnl_p / i_exit_p / R_p (xấu), res_o / pnl_o / i_exit_o / R_o (tốt),
    sure (hai kịch bản trùng nhau), mfe, mae (của kịch bản xấu). R = (pnl − cost) / s; lệnh không khớp có res = 0, R = NaN."""
    i_sig, side, s, epx = _prep(i_sig, side, sl_dist, entry_px)
    kw = dict(rr=rr, entry_px=epx, wait=wait, max_bars=max_bars, through=through, order=order)
    p = run(D, i_sig, side, s, optimistic=False, **kw)
    q = run(D, i_sig, side, s, optimistic=True, **kw)
    T = pd.DataFrame(dict(i_sig=i_sig, side=side, s=s, i_fill=p['i_fill'], fill=p['fill'],
                          res_p=p['res'], pnl_p=p['pnl'], i_exit_p=p['i_exit'],
                          res_o=q['res'], pnl_o=q['pnl'], i_exit_o=q['i_exit'], mfe=p['mfe'], mae=p['mae']))
    T['R_p'] = (T.pnl_p - cost) / T.s
    T['R_o'] = (T.pnl_o - cost) / T.s
    T['sure'] = (T.res_p == T.res_o) & (T.i_exit_p == T.i_exit_o)
    return T


def summary(T, label=None, days=None):
    """Một dòng thống kê của bảng run2 (chỉ lệnh đã khớp).

    win / loss = phần chắc chắn; amb = phần M1 không phân xử được; wr_sure = thắng / (thắng + thua) trong phần chắc chắn;
    wr_lo .. wr_hi = tỉ lệ thắng của kịch bản xấu .. kịch bản tốt (tỉ lệ thắng thật nằm giữa);
    R_lo / R_hi = R trung bình hai kịch bản."""
    T = T[T.res_p > 0]
    n = len(T)
    d = dict(label=label, n=n)
    if n == 0:
        return d
    sure = T.sure.values
    w = sure & (T.res_p.values == WIN)
    ls = sure & (T.res_p.values == LOSS)
    d.update(win=w.mean(), loss=ls.mean(), amb=(~sure).mean(),
             wr_sure=w.sum() / max(w.sum() + ls.sum(), 1),
             wr_lo=(T.res_p.values == WIN).mean(), wr_hi=(T.res_o.values == WIN).mean(),
             R_lo=T.R_p.mean(), R_hi=T.R_o.mean())
    if days:
        d['per_day'] = n / days
    return d
