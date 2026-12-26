# -*- coding: utf-8 -*-
"""Hai luật ĐÃ ĐÓNG BĂNG ngày 2026-12-26 (tìm trên giai đoạn học NQ 18/06 → 16/10/2026), trước khi mở giai đoạn niêm phong.

Chung: chỉ NQ, nến M1. "Yên" = biên độ trung bình 20 nến M1 gần nhất ≤ 8 điểm. "Cực trị lớn" = đỉnh cao nhất / đáy thấp nhất
của 480 nến M1 gần nhất (khoảng 8 giờ). Stop-loss 3,75 điểm, đích 7,5 điểm (R:R 1:2), phí 0,5 điểm mỗi lệnh,
một vị thế một lúc, thoát ở giá đóng nếu sau 120 nến chưa chạm gì hoặc hết phiên.

  A — lệnh stop: lúc đóng nến, nếu thị trường yên và giá đóng còn cách cực trị lớn không quá 2 điểm (chưa phá) thì đặt
      buy stop ở đỉnh + 1 tick (sell stop ở đáy − 1 tick), chỉ sống trong nến kế. Stop-loss / đích tính từ giá đặt.
  B — lệnh market: nến vừa đóng VƯỢT cực trị lớn của 480 nến trước nó, lúc thị trường yên ⇒ vào market ở giá mở nến kế,
      theo hướng phá. Stop-loss / đích tính từ giá khớp.

  B2 — B + bài học rút từ 242 lệnh thua của B: bỏ lệnh khi nến phá có râu rút lại từ 2 điểm trở lên
      (buy: râu trên; sell: râu dưới) — giá vừa vượt mức đã bị đẩy ngược lại. LUẬT CHÍNH.
  B3 — B2 + bỏ lệnh khi biên độ đã nở (trung bình 5 nến > 1,2 lần trung bình 20 nến). Thăm dò.

Tiêu chí đặt trước cho giai đoạn niêm phong (ghi trước khi nhìn):
  B2 "giữ được" nếu tỉ lệ thắng kịch bản xấu ≥ 37,8 % (mức hoà vốn với phí 0,5 điểm).
  B "giữ được" nếu tỉ lệ thắng kịch bản xấu ≥ 36 % và trong phần chắc chắn ≥ 37,8 % (mức hoà vốn).
  A "giữ được" nếu kịch bản xấu ≥ 34 % và kịch bản tốt ≥ 45 %.
  Kèm theo: cùng luật với cực trị 60 nến phải KÉM hơn cực trị 480 nến (nếu không, "độ lớn của cực trị" không phải nguyên nhân).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import data, sim, pha   # noqa: E402

S, RR, COST, AR_MAX, K, NEAR = 3.75, 2.0, 0.5, 8.0, 480, 2.0


def rule_a(D, B, mask, k=K, ar_max=AR_MAX):
    return pha.trades(D, B, k=k, near=NEAR, ar_max=ar_max, s=S, rr=RR, cost=COST, mask=mask)


WICK_MAX, EXP_MAX = 2.0, 1.2


def rule_b(D, B, mask, k=K, ar_max=AR_MAX, wick=None, exp_max=None):
    hi, lo, _, _ = pha.roll_ext(D, k)
    ph, pl = np.r_[np.nan, hi[:-1]], np.r_[np.nan, lo[:-1]]
    q = mask & (B['ar20'] <= ar_max)
    if exp_max is not None:
        q = q & (B['ar5'] <= exp_max * B['ar20'])
    up, dn = q & (D.c > ph), q & (D.c < pl)
    if wick is not None:
        up, dn = up & (B['uw'] < wick), dn & (B['lw'] < wick)
    up, dn = np.flatnonzero(up), np.flatnonzero(dn)
    i = np.r_[up, dn]; sd = np.r_[np.ones(len(up), np.int64), -np.ones(len(dn), np.int64)]
    o = np.argsort(i, kind='stable'); i, sd = i[o], sd[o]
    T = sim.run2(D, i, sd, S, rr=RR, cost=COST)
    T = T[pha.one_at_a_time(T)].reset_index(drop=True)
    T['sess'] = D.sess[T.i_sig.values]
    return T


def rule_b2(D, B, mask, k=K, ar_max=AR_MAX):
    return rule_b(D, B, mask, k=k, ar_max=ar_max, wick=WICK_MAX)


def rule_b3(D, B, mask, k=K, ar_max=AR_MAX):
    return rule_b(D, B, mask, k=k, ar_max=ar_max, wick=WICK_MAX, exp_max=EXP_MAX)
