#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
splice_ref.py — BẢN THAM CHIẾU của bộ chặn chỗ nối hợp đồng cho mã liên tục (SPEC.md §0c.8). Fable 2026-12-24.

Vì sao đổi: bộ chặn cũ (nghỉ 30–150 phút + |nhảy| ≥ 20 "giá" × 10 × tick) trên /NQ:XCME
  - ngưỡng = 50 điểm ≈ 0,18 % giá ⇒ bắt NHẦM khoảng trống thật qua giờ nghỉ: 7 lần trong 7 tuần (11/11 → 14/12/2026),
    mỗi lần vứt hết dữ liệu trước đó ⇒ lớp 30 ngày thực tế chỉ còn ~1 tuần;
  - bỏ SÓT chỗ nối thật NQZ26 → NQH27 lúc mở cửa Chủ nhật 13/12/2026 23:00 UTC (nghỉ 49 giờ > 150 phút).
Độ lớn cú nhảy KHÔNG tách được chỗ nối khỏi khoảng trống thật (khoảng trống thật: giờ nghỉ tới +0,93 %, cuối tuần −1,36 % … +1,06 %;
chỗ nối: +1,0 % ± khoảng trống). Thứ tách được là LỊCH: hợp đồng chỉ số chứng khoán CME đáo hạn thứ Sáu tuần thứ ba của tháng 3 / 6 / 9 / 12,
mã liên tục đổi hợp đồng ở một ranh phiên trong ~1 tuần trước đó (đo: 14/09/2026 22:00 UTC = E − 4 ngày, 13/12/2026 23:00 UTC = E − 5 ngày).

LUẬT
  root thuộc QUARTERLY (chỉ số chứng khoán CME, đáo hạn quý):
      nến i là chỗ nối ⇔  t[i] − t[i−1] ≥ SpliceMinGapMin phút (KHÔNG có trần ⇒ tính cả nghỉ cuối tuần)
                          và NGÀY UTC của t[i] nằm trong [E − SpliceRollDays ; E] với E = một ngày đáo hạn quý
                          và |o[i] − c[i−1]| ≥ SpliceRollPct × c[i−1].
      Ngoài cửa sổ đó KHÔNG BAO GIỜ bắt (khoảng trống thật). Trong cửa sổ bắt rộng tay: bắt nhầm ở đây chỉ mất thêm vài phiên
      sát lúc đổi hợp đồng, còn bỏ sót thì vùng lệch ~1 % suốt 3 tuần.
  root khác / không biết (vàng /GC…): GIỮ luật cũ — nghỉ trong [SpliceMinGapMin ; SpliceMaxGapMin] và |nhảy| ≥ SpliceJump (đơn vị giá).
  SpliceJump ≤ 0 (mã một hợp đồng) ⇒ không có chỗ nối, kể cả với root QUARTERLY.

Chỉ nhận mảng thuần:  splices(t, o, c, root, jump, p=P) -> list chỉ số nến ĐẦU TIÊN sau chỗ nối.
"""
import datetime as _dt
import numpy as np

P = dict(SpliceMinGapMin=30.0, SpliceMaxGapMin=150.0, SpliceRollPct=0.003, SpliceRollDays=9)
QUARTERLY = ('NQ', 'MNQ', 'ES', 'MES', 'YM', 'MYM', 'RTY', 'M2K')
QUARTER_MONTHS = (3, 6, 9, 12)


def root_of(symbol_name):
    """'/NQ:XCME' → 'NQ'; 'NQ' → 'NQ'; 'MNQH27' → 'MNQ' (bỏ mã tháng + năm); '' / None → ''."""
    if not symbol_name: return ''
    s = symbol_name.strip().upper()
    if s.startswith('/'): s = s[1:]
    for ch in (':', '.', '@', ' '):
        k = s.find(ch)
        if k >= 0: s = s[:k]
    import re
    m = re.match(r'^([A-Z0-9]{1,4}?)[FGHJKMNQUVXZ][0-9]{1,2}$', s)
    return m.group(1) if (m and s not in QUARTERLY) else s


def third_friday(year, month):
    d = _dt.date(year, month, 1)
    return d + _dt.timedelta(days=(4 - d.weekday()) % 7 + 14)      # weekday(): thứ Hai = 0 … thứ Sáu = 4


def in_roll_window(t_sec, days_before):
    """NGÀY UTC của t nằm trong [E − days_before ; E] với E = thứ Sáu tuần thứ ba của tháng 3 / 6 / 9 / 12 (xét năm của t và năm kế)."""
    day = _dt.datetime.utcfromtimestamp(int(t_sec)).date()
    for y in (day.year, day.year + 1):
        for m in QUARTER_MONTHS:
            e = third_friday(y, m)
            if e - _dt.timedelta(days=days_before) <= day <= e: return True
    return False


def splices(t, o, c, root, jump, p=P):
    t = np.asarray(t, np.int64); o = np.asarray(o, float); c = np.asarray(c, float)
    out = []
    if jump <= 0: return out
    quarterly = root in QUARTERLY
    for i in range(1, len(t)):
        gm = (t[i] - t[i - 1]) / 60.0
        if gm < p['SpliceMinGapMin']: continue
        d = abs(o[i] - c[i - 1])
        if quarterly:
            if in_roll_window(t[i], p['SpliceRollDays']) and d >= p['SpliceRollPct'] * c[i - 1]: out.append(i)
        else:
            if gm <= p['SpliceMaxGapMin'] and d >= jump: out.append(i)
    return out
