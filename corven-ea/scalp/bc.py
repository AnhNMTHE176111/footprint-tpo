# -*- coding: utf-8 -*-
"""Bối cảnh của từng tín hiệu: cấu trúc thị trường, range, zone — mục 4 của SPEC-BAN6.md. Chỉ NQ. Không chấm lệnh.

    N = bc.Nguon(D)                         # dựng cấu trúc / range / zone khi cần, mỗi thứ một lần, dùng lại cho mọi lần gọi
    X = bc.context(D, P, S, N=N)            # S: bảng bất kỳ có side (±1), i_k0, i_sig → DataFrame cùng thứ tự, cùng index với S
    bc.loi(h, l, c, side, i_k0, i_sig, T, G, R, R5, Zt)     # lõi thuần mảng (để test bằng mảng giả)

Mọi giá trị đọc tại nến xác nhận j = i_sig, hoặc từ nến ≤ j. Cụm = các nến i_k0 .. j; lo_c / hi_c = low thấp nhất / high cao nhất của cụm.
Lời dưới đây viết cho BUY; sell là ảnh gương (đổi dấu giá).

CỘT
  Range:     in_rg, rg_pos (0 = cạnh mà lệnh tựa vào, 1 = cạnh đối diện; sell = 1 − vị trí gốc), in_rg5
             brk_rt, brk_fail, brk_age, brk_ext · brk_rt5, brk_fail5 (Range Box M5)
             brk_rt_sau: như brk_rt nhưng cú chạm lại phải ở nến SAU nến xác nhận phá — bản CHẶT, dùng cho ctx và hop_luu (quyết định 2)
             brk_fail_ng: lần phá NGƯỢC phía lệnh đã thất bại (chỉ để đo, xem quyết định 3)
  Cấu trúc:  tr (dấu gốc: +1 lên, −1 xuống), n_brk, brk_kind (1 BOS, 2 CHoCH), pb, pb_depth, pb_low, ctx_trend, ctx_rev, no_pb,
             pb_thung (cụm đã thò râu tới / qua mốc bảo vệ, chỉ để đo), counter
             big: cấu trúc lớn so với phía lệnh: +1 thuận, −1 ngược, 0 chưa rõ
  Zone:      at_zone + z_id, z_lo, z_hi, z_label, z_kind, z_pierce, z_in, z_dist (vung.zone_at)
             z_mid_ok: zone nằm SAU LƯNG lệnh — buy đóng cửa từ giữa zone trở lên, sell từ giữa zone trở xuống. Từ vòng 4 chỉ để đo:
             ctx 'zone' và hop_luu cần at_zone & z_gan (người học: chỉ cần tại zone xuất hiện cụm tín hiệu); zone_mid = True: đòi thêm z_mid_ok như vòng 1 – 3
             z_gan: at_zone và z_dist ≤ s0 (mục 8.1) — từ giá đóng nến xác nhận tới mép gần của zone không xa hơn stop-loss, tức stop-loss nằm trong
             hoặc sau zone. s0 = khoảng stop-loss tính từ giá đóng nến xác nhận: cột s0 của S, không có thì tính từ sl; thiếu cả hai → ValueError.
             zone_gan = False: bỏ điều kiện này, ctx và hop_luu như trước vòng 3
             z_den: phía giá đi tới zone, theo giá đóng 20 nến trước cụm, cùng phiên: 'tren' / 'duoi' / 'trong' ('' nếu không tại zone); chỉ để đo
  Tổng hợp:  ctx, ctx_ten, hop_luu. ctx 'pha_ct' = no_pb khi không rơi vào bốn loại đứng trước, xếp TRƯỚC 'zone' (mục 8); hop_luu không đếm nó.
             pha_ct = False: bỏ loại này, ctx như trước vòng 2
  Gộp:       nhom, nhom_ten — BA BỐI CẢNH ĐƯỢC VÀO hiện hành (vòng 5, người học chốt): 'range' → 'pha_range' → 'thuan_ct' → 'zone' → 'khac'.
             'thuan_ct' = pb hoặc no_pb: sau BOS / CHoCH thuận lệnh, giá lùi nông hay sâu đều tính, miễn chưa chạm mốc bảo vệ. ctx (chia nhỏ) chỉ còn để đo.
             ct_hoi 'nông' (no_pb: lùi chưa tới K lần biên độ) / 'sâu' (pb); ct_pha 'CHoCH' / 'BOS' = lần phá gần nhất; '' nếu không thuận cấu trúc.
             hop3 = số bối cảnh cùng đạt trong ba loại
  Cột thô (giá gốc, không lật): strong, strong_bar, weak, weak_bar, leg_ext, rg_top, rg_bot, rg_state, lb_edge, lb_side, lb_conf

CHỖ SPEC CHƯA RÕ, ĐÃ QUYẾT
  1. Dung sai của brk_rt: SPEC ghi rg_tol, nhưng rg_tol[j] là của range MỚI NHẤT còn sống tại j — range vừa bị phá có thể đã Dead (rg_tol
     là NaN, hoặc của một range khác). Dùng dung sai của chính range bị phá (bảng ranges, cột tol: chốt lúc sinh, không nhìn tương lai).
  2. brk_rt theo đúng chữ của SPEC: cụm i_k0 .. j chạm cạnh. Cụm có thể bắt đầu TRƯỚC khi phá được xác nhận, khi đó "chạm" có thể chỉ là
     chính cú đi ra khỏi range chứ chưa phải quay lại. Cột brk_rt giữ đúng chữ đó để so; ctx và hop_luu dùng brk_rt_sau (Fable chốt ở
     mục 6 điểm 4). rt_chat = False: ctx và hop_luu dùng brk_rt như trước.
  3. brk_fail: lần phá CÙNG phía lệnh (lb_side = s) đã thất bại, vì cả mục viết cho buy = phá lên. Phía kia tách ra brk_fail_ng.
  4. pb_low: "kể từ nến của weak" = các nến SAU nến đỉnh (weak_bar, j] — nến đỉnh có thể có râu dưới dài thuộc về nhịp lên. Chỉ có nghĩa
     khi pb; ngoài ra False.
  5. tr thuận lệnh mà không pb có hai kiểu: chưa có weak → no_pb; đã có weak nhưng cụm chạm / thủng strong (chưa đóng cửa qua) → pb_thung.
     Ở chế độ 'N' còn kiểu thứ ba: không có strong (mốc đã bị phá) → không cờ nào.
  6. pb với n_brk = 1 mà lần phá là BOS (chỉ gặp ở đầu đoạn dữ liệu) → không phải ctx_trend, cũng không phải ctx_rev.
  7. rg_pos chỉ có khi range mới nhất đang Active / Pending. in_rg có thể đúng nhờ một range CŨ hơn (range mới nhất đang Broken) → NaN.
  8. brk_age / brk_ext tính cho mọi lần phá còn giữ, theo hướng của chính lần phá (cả khi ngược phía lệnh); không có → −1 / NaN.
  9. i_k0 > i_sig (bản 5 có thể có) thì coi như i_k0 = i_sig, giống v5.signals.
 10. rg_tf chỉ đổi range CHÍNH; các cột đuôi 5 luôn là Range Box M5.
"""
import numpy as np
import pandas as pd
from numba import njit

import cau_truc
import vung

UU_TIEN = ('range', 'pha_range', 'xu_huong', 'dao_chieu', 'pha_ct', 'zone', 'khac')
W_DEN = 20                                                    # số nến trước cụm để xét giá đi tới zone từ phía nào
VAO = ('pha_range', 'xu_huong', 'dao_chieu', 'zone')          # các bối cảnh được vào lệnh
VAO5 = VAO + ('pha_ct',)                                      # thêm bối cảnh thứ năm (mục 8): mới là giả thuyết, chưa kiểm trên dữ liệu chưa xem
TEN = dict(range='Đang trong range', pha_range='Phá range rồi retest', xu_huong='Xu hướng — nhịp hồi',
           dao_chieu='Vừa đảo chiều — nhịp hồi đầu', pha_ct='Vừa phá cấu trúc — chưa hồi', zone='Tại zone', khac='Không có bối cảnh')

NHOM = ('range', 'pha_range', 'thuan_ct', 'zone', 'khac')       # thứ tự ưu tiên của cột nhom
VAO3 = ('pha_range', 'thuan_ct', 'zone')                      # bối cảnh được vào lệnh hiện hành
TEN3 = dict({k: TEN[k] for k in NHOM if k in TEN}, thuan_ct='Thuận cấu trúc')


# ---------------------------------------------------------------- nguồn: cấu trúc, range, zone
def them_tol(R):
    """Bản sao của range_ctx(...) có thêm lb_tol = dung sai của range vừa bị phá, theo từng nến (NaN nếu không có lần phá)."""
    t = R['ranges'].set_index('rid').tol if len(R['ranges']) else pd.Series(dtype=float)
    return dict(R, lb_tol=t.reindex(R['lb_id']).to_numpy(float))


class Nguon:
    """Dựng một lần, dùng lại nhiều lần. cache = False: không đọc / ghi bộ đệm range (dùng khi chạy trên dữ liệu cắt cụt)."""

    def __init__(self, D, Z=None, cache=True):
        self.D, self.cache, self._z, self._st, self._rg = D, cache, Z, {}, {}

    def st(self, K, mode='P'):
        k = (float(K), mode)
        if k not in self._st:
            self._st[k] = cau_truc.build(self.D, *k)
        return self._st[k]

    def rg(self, tf):
        if tf not in self._rg:
            self._rg[tf] = them_tol(vung.range_m1(self.D, cache=self.cache) if tf == 1 else vung.range_ctx(self.D, tf, cache=self.cache))
        return self._rg[tf]

    @property
    def Z(self):
        if self._z is None:
            self._z = vung.zones()
        return self._z


# ---------------------------------------------------------------- lõi
@njit(cache=True)
def _rmin(x, a, b):
    """min x[a .. b] cho từng cặp (bao gồm hai đầu); khoảng rỗng hoặc a < 0 → +inf."""
    out = np.full(len(a), np.inf)
    for q in range(len(a)):
        if a[q] >= 0:
            for i in range(a[q], b[q] + 1):
                if x[i] < out[q]:
                    out[q] = x[i]
    return out


def _range(R, h, l, c, sd, k0, j, lo_of):
    buy = sd > 0
    live = np.isin(R['rg_state'][j], (0, 1))
    p = R['rg_pos'][j]
    lb = R['lb_id'][j] >= 0
    d, cf, lbj = R['lb_side'][j], np.where(lb, R['lb_conf'][j], -1), np.where(lb, R['lb_j'][j], -1)
    lb = lb & (j >= cf)
    e, tol, back = R['lb_edge'][j], R['lb_tol'][j], R['lb_back'][j]
    cung = lb & (d == sd)
    es = sd * e
    ok = cung & ~back & (sd * c[j] > es)
    far = np.where(d > 0, -_rmin(-h, lbj, j) - e, e - _rmin(l, lbj, j))       # giá đã đi xa cạnh bao nhiêu, theo hướng phá
    return dict(in_rg=R['rg_busy'][j].astype(bool), rg_pos=np.where(live, np.where(buy, p, 1 - p), np.nan),
                brk_rt=ok & (lo_of(k0) <= es + tol), brk_rt_sau=ok & (lo_of(np.maximum(k0, cf + 1)) <= es + tol),
                brk_fail=cung & back, brk_fail_ng=lb & (d == -sd) & back, brk_age=np.where(lb, j - cf, -1),
                brk_ext=np.where(lb, far / np.abs(e - R['lb_other'][j]), np.nan))


@njit(cache=True)
def _den(c, sess, k0, lo, hi, W):
    """+1 / −1 nếu nến gần cụm nhất (trong W nến trước k0, cùng phiên) có giá đóng nằm ngoài zone đóng trên hi / dưới lo; 0 nếu không có nến nào."""
    out = np.zeros(len(k0), np.int64)
    for q in range(len(k0)):
        for i in range(k0[q] - 1, max(k0[q] - W, 0) - 1, -1):
            if sess[i] != sess[k0[q]]:
                break
            if c[i] > hi[q]:
                out[q] = 1
                break
            if c[i] < lo[q]:
                out[q] = -1
                break
    return out


def loi(h, l, c, side, i_k0, i_sig, T, G, R, R5, Zt, rt_chat=True, zone_mid=False, sess=None, pha_ct=True, s0=None, zone_gan=True):
    """T: dict cấu trúc giao dịch (trend, n_brk, brk_kind, strong, strong_bar, weak, weak_bar, leg_ext); G: mảng trend của cấu trúc lớn;
    R / R5: dict range chính / M5 (đã qua them_tol); Zt: kết quả vung.zone_at; s0: khoảng stop-loss từ giá đóng nến xác nhận (None: coi như zone nào cũng đủ gần). -> dict cột, thứ tự như đầu vào."""
    h, l, c = (np.asarray(x, float) for x in (h, l, c))
    sd, j = np.asarray(side, np.int64), np.asarray(i_sig, np.int64)
    k0 = np.minimum(np.asarray(i_k0, np.int64), j)
    if len(sd) and (not np.isin(sd, (1, -1)).all() or k0.min() < 0 or j.max() >= len(c)):
        raise ValueError('tín hiệu hỏng: side phải là ±1 và 0 ≤ i_k0, i_sig < số nến')
    lo_of = lambda a: np.where(sd > 0, _rmin(l, a, j), _rmin(-h, a, j))       # low thấp nhất của a .. j, đã lật dấu nếu sell
    X = {}
    with np.errstate(invalid='ignore', divide='ignore'):
        X.update(_range(R, h, l, c, sd, k0, j, lo_of))
        Y = _range(R5, h, l, c, sd, k0, j, lo_of)
        X.update(in_rg5=Y['in_rg'], brk_rt5=Y['brk_rt'], brk_fail5=Y['brk_fail'])

        tr, nb, bk = T['trend'][j], T['n_brk'][j], T['brk_kind'][j]
        st, wk, wb = sd * T['strong'][j], sd * T['weak'][j], T['weak_bar'][j]
        lo_c, thuan, co = lo_of(k0), tr == sd, np.isfinite(wk)
        pb = thuan & co & (lo_c > st)
        X.update(tr=tr, n_brk=nb, brk_kind=bk, pb=pb, pb_depth=np.where(pb, (wk - lo_c) / (wk - st), np.nan),
                 pb_low=pb & (lo_of(np.maximum(k0, wb + 1)) <= lo_of(wb + 1)),
                 ctx_trend=pb & (nb >= 2), ctx_rev=pb & (nb == 1) & (bk == cau_truc.CHOCH),
                 no_pb=thuan & ~co, pb_thung=thuan & co & (lo_c <= st), counter=tr == -sd, big=sd * np.asarray(G)[j])
    X['at_zone'] = Zt.z_id.to_numpy() >= 0
    X.update({k: Zt[k].to_numpy() for k in ('z_id', 'z_lo', 'z_hi', 'z_label', 'z_kind', 'z_pierce', 'z_in', 'z_dist')})
    lo, hi = X['z_lo'].astype(float), X['z_hi'].astype(float)
    with np.errstate(invalid='ignore'):
        X['z_mid_ok'] = X['at_zone'] & (sd * c[j] >= sd * (lo + hi) / 2)
        X['z_gan'] = X['at_zone'] & (True if s0 is None else X['z_dist'].astype(float) <= np.asarray(s0, float))
    d = _den(c, np.zeros(len(c), np.int64) if sess is None else np.asarray(sess, np.int64), k0, lo, hi, W_DEN)
    X['z_den'] = np.where(X['at_zone'], np.array(['duoi', 'trong', 'tren'], object)[d + 1], '').astype(object)
    bon = [X['brk_rt_sau' if rt_chat else 'brk_rt'], X['ctx_trend'], X['ctx_rev'], X['z_mid_ok' if zone_mid else 'at_zone'] & (X['z_gan'] | (not zone_gan))]
    X['ctx'] = np.select([X['in_rg']] + bon[:3] + [X['no_pb'] & pha_ct, bon[3]], UU_TIEN[:-1], UU_TIEN[-1]).astype(object)
    X['ctx_ten'] = np.array([TEN[k] for k in X['ctx']], object)
    X['hop_luu'] = np.sum(bon, axis=0).astype(np.int64)
    ct = X['pb'] | X['no_pb']
    ba = [bon[0], ct, bon[3]]
    X['nhom'] = np.select([X['in_rg']] + ba, NHOM[:-1], NHOM[-1]).astype(object)
    X['nhom_ten'] = np.array([TEN3[k] for k in X['nhom']], object)
    X['ct_hoi'] = np.where(ct, np.where(X['pb'], 'sâu', 'nông'), '').astype(object)
    X['ct_pha'] = np.where(ct, np.where(bk == cau_truc.CHOCH, 'CHoCH', 'BOS'), '').astype(object)
    X['hop3'] = np.sum(ba, axis=0).astype(np.int64)
    X.update({k: T[k][j] for k in ('strong', 'strong_bar', 'weak', 'weak_bar', 'leg_ext')})
    X.update({k: R[k][j] for k in ('rg_top', 'rg_bot', 'rg_state', 'lb_edge', 'lb_side', 'lb_conf')})
    return X


def context(D, P, S, K_T=3.0, MODE_T='P', K_BIG=6.0, rg_tf=1, N=None, rt_chat=True, zone_mid=False, pha_ct=True, zone_gan=True):
    """Bối cảnh của từng dòng của S (xem đầu file). N: Nguon(D) dựng sẵn; None thì tự dựng."""
    N = Nguon(D) if N is None else N
    if N.D is not D:
        raise ValueError('Nguon dựng từ dữ liệu khác')
    k0 = np.minimum(S.i_k0.to_numpy(np.int64), S.i_sig.to_numpy(np.int64))
    if 's0' in S:
        s0 = S.s0.to_numpy(float)
    elif 'sl' in S:
        s0 = S.side.to_numpy() * (np.asarray(P['c'], float)[S.i_sig.to_numpy(np.int64)] - S.sl.to_numpy(float))
    elif zone_gan:
        raise ValueError('bảng tín hiệu phải có cột s0 hoặc sl để biết zone có gần hơn stop-loss không (hoặc zone_gan = False)')
    else:
        s0 = None
    Zt = vung.zone_at(N.Z, P, pd.DataFrame(dict(side=S.side.to_numpy(np.int64), i_k0=k0, i_sig=S.i_sig.to_numpy(np.int64))))
    X = loi(P['h'], P['l'], P['c'], S.side.to_numpy(), k0, S.i_sig.to_numpy(), N.st(K_T, MODE_T), N.st(K_BIG, 'P')['trend'],
            N.rg(rg_tf), N.rg(5), Zt, rt_chat, zone_mid, D.sess, pha_ct, s0, zone_gan)
    return pd.DataFrame(X, index=S.index)
