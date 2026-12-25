# -*- coding: utf-8 -*-
"""Nạp dữ liệu thật cho test: NQ M1 (corven-ea) gộp M30, và nến ngày QQQ."""
import os, sys
import numpy as np
import pandas as pd
import ea_ref as R

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def nq_m30():
    """(t, o, h, l, c) M30 theo mốc :00 / :30 UTC."""
    p = os.path.join(ROOT, 'corven-ea', 'engine')
    if p not in sys.path:
        sys.path.insert(0, p)
    from data import load
    D = load('NQ')
    key = D.t // 1800
    a = np.flatnonzero(np.r_[True, np.diff(key) != 0])
    z = np.r_[a[1:] - 1, D.n - 1]
    return key[a] * 1800, D.o[a], np.maximum.reduceat(D.h, a), np.minimum.reduceat(D.l, a), D.c[z]


def qqq_bars(adjusted=True):
    d = pd.read_csv(os.path.join(ROOT, 'nq-swing', 'data', 'QQQ_1d.csv'))
    d = d[d.h > d.l].copy()
    d['day'] = [R.ServerToNewYork(int(t), 0) // 86400 for t in d.t]
    d = d.drop_duplicates('day')
    k = d.adj / d.c if adjusted else 1.0
    return [R.DayBar(int(q[0]), *map(float, q[1:]), 13, 930)
            for q in zip(d.day, d.o * k, d.h * k, d.l * k, d.c * k)]


def research():
    """(vong_mua_them, bộ máy đo, Market QQQ) của phần nghiên cứu — định nghĩa chuẩn của lệnh mua thêm."""
    p = os.path.join(ROOT, 'nq-swing', 'research')
    if p not in sys.path:
        sys.path.append(p)
    import vong_mua_them as V
    return V, V.sw, V.mo.Market('QQQ')


def signal_both(m):
    """Tín hiệu "gốc, cả hai xu hướng" đúng như phần nghiên cứu đã đo (research/tang_so_lenh.py)."""
    research()                                                # để thư mục research nằm trong sys.path
    import tang_so_lenh as T
    return T.variants(m.df, m.ind)[T.BOTH].to_numpy(bool)


def engine_like_ea(sw, m, minDays, signal=None):
    """Lệnh của bộ máy đo theo ngữ nghĩa EA: chưa đủ minDays thì không vào, và không vào lại ngay ngày vừa thoát.
    Lặp: cấm tín hiệu ở ngày vào trùng ngày thoát của lệnh trước, chạy lại tới khi không còn. Trả (lệnh đã đóng, số ngày cấm).
    signal = mảng tín hiệu khác tín hiệu gốc của Market."""
    sig = (m.sig if signal is None else signal).copy()
    sig[:minDays - 1] = False
    banned = 0
    while True:
        t = sw.run(m.df, sw.Rule(), sw.exit_a(), signal=sig, ind=m.ind)
        again = np.flatnonzero(t.i_entry.to_numpy()[1:] == t.i_exit.to_numpy()[:-1])
        if len(again) == 0:
            return t[t.closed].reset_index(drop=True), banned
        sig[t.i_entry.to_numpy()[again[0] + 1]] = False       # từng ngày một: cấm xong thì chuỗi lệnh phía sau đổi
        banned += 1


def compare_nq_qqq(skipHolidays=True):
    """So từng ngày NQ (dựng từ M30) với QQQ. Mọi so sánh chỉ dùng chuỗi ngày liên tục ở cả hai nguồn."""
    nq = R.BuildSessionBars(*nq_m30(), 0, skipHolidays)
    lastNy = R.ServerToNewYork(int(nq_m30()[0][-1]) + 1800, 0)
    R.DropUnfinishedDay(nq, lastNy)
    qq = qqq_bars()
    qi = {b.day: k for k, b in enumerate(qq)}
    p = R.RuleParams()
    rows, seg = [], 0                         # seg = số ngày liên tục đã có tính tới ngày này
    segStart = 0
    for i, b in enumerate(nq):
        k = qi.get(b.day)
        if i == 0 or k is None or k == 0 or qq[k - 1].day != nq[i - 1].day:
            segStart = i
        if k is None:
            rows.append(dict(day=b.day, phantom=True, n=b.n))
            continue
        seg = i - segStart
        r = dict(day=b.day, phantom=False, n=b.n, seg=seg, ibs_nq=R.CalcIbs(b), ibs_q=R.CalcIbs(qq[k]))
        if seg >= 1:
            r['ret_nq'] = b.c / nq[i - 1].c - 1
            r['ret_q'] = qq[k].c / qq[k - 1].c - 1
        if seg >= 10:                         # RSI2 quên 1/2 mỗi ngày: 10 ngày là đủ để hết ảnh hưởng khởi tạo
            s, e = nq[segStart:i + 1], qq[k - seg:k + 1]
            x, y = R.CalcIndicators(s, seg, p), R.CalcIndicators(e, seg, p)
            r.update(rsi_nq=x.rsi2, rsi_q=y.rsi2, down_nq=x.down, down_q=y.down,
                     dip_nq=R.IsDeepDip(x, p), dip_q=R.IsDeepDip(y, p))
        rows.append(r)
    return pd.DataFrame(rows)
