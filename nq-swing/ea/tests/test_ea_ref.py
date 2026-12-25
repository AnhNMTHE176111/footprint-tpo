# -*- coding: utf-8 -*-
import datetime as dt
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import pytest
import ea_ref as R
from common import nq_m30, qqq_bars, compare_nq_qqq, research, engine_like_ea, signal_both

NY = ZoneInfo('America/New_York')
EPOCH = dt.date(1970, 1, 1)


def dayno(y, m, d):
    return (dt.date(y, m, d) - EPOCH).days


def utc(y, m, d, hh=0, mm=0, ss=0):
    return int(dt.datetime(y, m, d, hh, mm, ss, tzinfo=dt.timezone.utc).timestamp())


# ---------------------------------------------------------------- lịch và giờ
def test_calendar_roundtrip():
    for k in range(dayno(1999, 1, 1), dayno(2040, 1, 1)):
        d = EPOCH + dt.timedelta(days=k)
        assert R.CivilFromDays(k) == (d.year, d.month, d.day)
        assert R.DaysFromCivil(d.year, d.month, d.day) == k
        assert R.DayOfWeek(k) == d.isoweekday() % 7


@pytest.mark.parametrize('off', [0, 2, 3])
@pytest.mark.parametrize('spring,fall', [((2025, 3, 9), (2025, 11, 2)), ((2026, 3, 8), (2026, 11, 1)),
                                         ((2027, 3, 14), (2027, 11, 7))])
def test_dst_switch(off, spring, fall):
    s, f = utc(*spring, 7) + off * 3600, utc(*fall, 6) + off * 3600
    ny = lambda t: R.ServerToNewYork(t, off * 3600)
    assert ny(s - 1) == utc(*spring, 1, 59, 59) and ny(s) == utc(*spring, 3)       # 01:59:59 -> 03:00
    assert ny(f - 1) == utc(*fall, 1, 59, 59) and ny(f) == utc(*fall, 1)           # 01:59:59 -> 01:00
    for t0 in (s, f):                                                              # so với cơ sở dữ liệu múi giờ
        for t in range(t0 - 3 * 86400, t0 + 3 * 86400, 1800):
            loc = dt.datetime.fromtimestamp(t - off * 3600, NY).replace(tzinfo=dt.timezone.utc)
            assert ny(t) == int(loc.timestamp())


def test_holidays_match_qqq_history():
    """Ngày thường không có trong QQQ_1d.csv phải đúng bằng ngày lễ tính ra, trừ các lần nghỉ đột xuất."""
    have = {b.day for b in qqq_bars()}
    special = {dayno(2001, 9, x) for x in (11, 12, 13, 14)} | {dayno(2004, 6, 11), dayno(2007, 1, 2), dayno(2012, 10, 29),
               dayno(2012, 10, 30), dayno(2018, 12, 5), dayno(2025, 1, 9)}
    wrong = []
    for k in range(min(have), max(have) + 1):
        if R.DayOfWeek(k) in (0, 6):
            continue
        if ((k not in have) != R.IsUsHoliday(k)) and k not in special:
            wrong.append(str(EPOCH + dt.timedelta(days=k)))
    assert wrong == []


def test_early_close_days():
    for d in ((2025, 7, 3), (2024, 11, 29), (2025, 12, 24), (2026, 11, 27), (2026, 12, 24)):
        assert R.IsUsEarlyClose(dayno(*d)), d
    for d in ((2026, 7, 3), (2027, 12, 24), (2026, 11, 26), (2026, 12, 23), (2022, 7, 3)):
        assert not R.IsUsEarlyClose(dayno(*d)), d


# ---------------------------------------------------------------- nến phiên chính
def m30(day, times, off=0, base=100.0):
    """Nến M30 dựng tay theo giờ New York; nến thứ k: O=base+k, H=O+2, L=O-3, C=O+1."""
    rows = []
    for k, hm in enumerate(times):
        t = int(dt.datetime(*day, int(hm[:2]), int(hm[3:]), tzinfo=NY).timestamp()) + off * 3600
        rows.append((t, base + k, base + k + 2, base + k - 3, base + k + 1))
    return rows


def build(rows, off=0, **kw):
    return R.BuildSessionBars(*(list(zip(*rows))), off * 3600, **kw)


RTH = ['%02d:%02d' % (m // 60, m % 60) for m in range(570, 960, 30)]


@pytest.mark.parametrize('off', [0, 2, 3])
@pytest.mark.parametrize('day', [(2026, 3, 6), (2026, 3, 9), (2026, 10, 30), (2026, 11, 2)])
def test_build_full_day(day, off):
    b, = build(m30(day, RTH, off), off)
    assert (b.day, b.o, b.h, b.l, b.c, b.n, b.lastMin) == (dayno(*day), 100, 114, 97, 113, 13, 930)


def test_build_ignores_outside_bars():
    d = (2026, 10, 14)
    out = [(t, 1, 9999, 0.1, 5) for t, *_ in m30(d, ['00:00', '08:30', '09:00', '16:00', '18:00', '23:30'])]
    b, = build(sorted(out + m30(d, RTH)))
    assert (b.o, b.h, b.l, b.c, b.n) == (100, 114, 97, 113, 13)


def test_build_short_day_dropped():
    rows = m30((2026, 10, 13), RTH[:5]) + m30((2026, 10, 14), RTH[:6]) + m30((2026, 10, 15), RTH) + m30((2026, 10, 16), RTH[:5])
    assert [(b.day, b.n) for b in build(rows)] == [(dayno(2026, 10, 14), 6), (dayno(2026, 10, 15), 13)]


def test_build_holiday_and_weekend():
    rows = m30((2026, 11, 26), RTH[:7]) + m30((2026, 11, 27), RTH[:7]) + m30((2026, 11, 28), RTH)
    assert [b.day for b in build(rows)] == [dayno(2026, 11, 27)]
    assert [b.day for b in build(rows, skipHolidays=False)] == [dayno(2026, 11, 26), dayno(2026, 11, 27)]


def test_drop_unfinished_and_missing_days():
    rows = m30((2026, 10, 14), RTH) + m30((2026, 10, 15), RTH)
    for hm, n in (((15, 59, 59), 1), ((16, 0, 0), 2)):
        b = build(rows)
        R.DropUnfinishedDay(b, utc(2026, 10, 15, *hm))
        assert len(b) == n
    mk = lambda *ds: [R.DayBar(dayno(2026, *d), 1, 2, 0, 1, 13, 930) for d in ds]
    assert R.CountMissingDays(mk((11, 25), (11, 27), (11, 30)), 15) == 0        # lễ + cuối tuần không tính là thiếu
    assert R.CountMissingDays(mk((10, 12), (10, 15), (10, 16)), 15) == 2
    assert R.CountMissingDays(mk((10, 12), (10, 15), (10, 16)), 2) == 0


# ---------------------------------------------------------------- chỉ báo
def bars_of(c, hi=1.0, lo=1.0):
    return [R.DayBar(1000 + i, x, x + hi, x - lo, x, 13, 930) for i, x in enumerate(c)]


def test_indicators_by_hand():
    b = bars_of([10, 12, 11, 11, 14])
    # up: 2, 1, .5, 1.75 ; dn: 0, .5, .25, .125
    assert R.CalcRsi(b, 0, 2) == R.NA and R.CalcRsi(b, 1, 2) == 100
    assert R.CalcRsi(b, 2, 2) == pytest.approx(100 - 100 / (1 + 1 / .5))
    assert R.CalcRsi(b, 4, 2) == pytest.approx(100 - 100 / (1 + 1.75 / .125))
    assert R.CalcRsi(bars_of([5, 5, 5]), 2, 2) == 50
    assert R.CalcSma(b, 4, 5) == pytest.approx(11.6) and R.CalcSma(b, 3, 5) == R.NA
    # TR: 3 (11..13 so với đóng 10), 2, 2, 4
    assert R.CalcAtr(b, 4, 4) == pytest.approx((3 + 2 + 2 + 4) / 4) and R.CalcAtr(b, 3, 4) == R.NA
    assert R.CalcIbs(R.DayBar(1, 5, 10, 0, 2.5, 13, 930)) == .25
    assert R.CalcIbs(R.DayBar(1, 5, 5, 5, 5, 13, 930)) == R.NA


def test_indicators_vs_pandas():
    q = qqq_bars()[-400:]
    d = pd.DataFrame([vars(x) for x in q])
    dc = d.c.diff().iloc[1:]
    up = dc.clip(lower=0).ewm(alpha=.5, adjust=False).mean()
    dn = (-dc.clip(upper=0)).ewm(alpha=.5, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn)
    tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1)
    p = R.RuleParams()
    for i in range(215, 400):
        x = R.CalcIndicators(q, i, p)
        assert x.rsi2 == pytest.approx(rsi[i])
        assert x.smaTrend == pytest.approx(d.c.rolling(200).mean()[i])
        assert x.smaExit == pytest.approx(d.c.rolling(5).mean()[i])
        assert x.atr == pytest.approx(tr.rolling(14).mean()[i])
        assert x.down == bool((d.c.diff()[i - 2:i + 1] < 0).all())


# ---------------------------------------------------------------- quyết định
def trend(tail, n=230):
    c = list(np.linspace(100, 200, n)) + list(tail)
    return bars_of(c)


def dec(b, p=None, hasPos=False, entryDay=0, ref=0.0, atr=0.0, added=False):
    p = p or R.RuleParams()
    i = len(b) - 1
    return R.Decide(b, i, R.CalcIndicators(b, i, p), hasPos, entryDay, ref, atr, added, p)


def test_entry_rules():
    assert dec(trend([199, 198, 197])) == R.ACT_BUY                      # 3 ngày giảm, trên SMA200
    assert dec(trend([])) == R.ACT_NONE                                  # không giảm
    assert dec(trend([120, 119, 118]), R.RuleParams(belowTrend=False)) == R.ACT_NONE         # dưới SMA200
    assert dec(trend([199, 198, 197])[-214:]) == R.ACT_NONE              # chưa đủ 215 ngày
    assert dec(trend([199, 198, 197])[-215:]) == R.ACT_BUY
    b = trend([201, 200.9])                                              # giảm nhẹ một ngày
    assert dec(b) == R.ACT_NONE
    b[-1].h, b[-1].l = 210, 200
    assert dec(b) == R.ACT_NONE and dec(b, R.RuleParams(useIbs=True)) == R.ACT_BUY
    assert dec(trend([199, 198, 197]), R.RuleParams(downDays=0, rsiBuy=0)) == R.ACT_NONE


def test_entry_below_trend():
    on, off = R.RuleParams(), R.RuleParams(belowTrend=False)
    assert on.belowTrend                                                 # mặc định của EA 1.20
    up, dn = trend([199, 198, 197]), trend([120, 119, 118])
    assert dec(up, on) == dec(up, off) == R.ACT_BUY                      # trên SMA: cờ không đổi gì
    assert dec(dn, on) == R.ACT_BUY and dec(dn, off) == R.ACT_NONE
    assert dec(dn, R.RuleParams(exitMode=R.EXIT_B)) == R.ACT_NONE        # cách thoát B: chỉ trên SMA
    assert dec(up, R.RuleParams(exitMode=R.EXIT_B)) == R.ACT_BUY
    assert dec(trend([120, 124, 128, 132]), on) == R.ACT_NONE                 # dưới SMA nhưng không giảm sâu
    assert dec(dn[-214:], on) == R.ACT_NONE and dec(dn[-215:], on) == R.ACT_BUY       # vẫn cần đủ 215 ngày
    b = trend([120, 124, 128, 132, 131.9])                               # bản rộng: IBS thấp cũng tính ở dưới SMA
    b[-1].h, b[-1].l = 150, 131
    assert dec(b, on) == R.ACT_NONE and dec(b, R.RuleParams(useIbs=True)) == R.ACT_BUY
    assert dec(b, R.RuleParams(useIbs=True, belowTrend=False)) == R.ACT_NONE


def test_below_trend_at():
    p = R.RuleParams(trendSma=3)
    b = bars_of([10, 11, 12, 10, 11, 11, 11])
    assert [R.BelowTrendAt(b, k, p) for k in range(7)] == [True, True, False, True, True, False, True]
    #                      2 ngày đầu thiếu dữ liệu; ngày thứ 5 và ngày cuối đóng đúng bằng SMA
    assert R.BelowTrendAt(b, -1, p) and R.BelowTrendAt(b, 7, p)          # không có nến: coi là dưới
    assert [R.FindDay(b, d) for d in (999, 1000, 1004, 1006, 1007)] == [-1, 0, 4, 6, -1]
    gap = [b[0], b[2], b[5]]
    assert R.FindDay(gap, 1003) == -1 and R.FindDay(gap, 1002) == 1 and R.FindDay([], 5) == -1


def test_exit_rules():
    b = trend([199, 198, 197, 196, 205])
    d = b[-1].day
    assert dec(b, hasPos=True, entryDay=d - 1) == R.ACT_CLOSE            # C > SMA5
    assert dec(b, hasPos=True, entryDay=d) == R.ACT_NONE                 # ngày vào không thoát
    b = trend([199, 198, 197, 196, 195])
    assert dec(b, hasPos=True, entryDay=d - 1) == R.ACT_NONE             # đang có lệnh: bỏ tín hiệu mới
    assert dec(b, R.RuleParams(maxHoldA=3), True, d - 3) == R.ACT_CLOSE
    assert dec(b, R.RuleParams(maxHoldA=3), True, d - 2) == R.ACT_NONE
    up = trend([199, 198, 197, 196, 205])
    assert dec(up, R.RuleParams(exitMode=R.EXIT_B), True, d - 1) == R.ACT_NONE      # B không thoát theo SMA5
    assert dec(up, R.RuleParams(exitMode=R.EXIT_B, maxHoldB=10), True, d - 10) == R.ACT_CLOSE


# ---------------------------------------------------------------- mua thêm
def test_add_on_rule():
    b = trend([199, 198, 197, 196, 195])                                 # C = 195, dưới SMA5
    d = b[-1].day
    hold = dict(hasPos=True, entryDay=d - 2, ref=200.0, atr=5.0)
    assert dec(b, **hold) == R.ACT_ADD                                   # lỗ đúng 1×ATR
    assert dec(b, **{**hold, 'atr': 5.001}) == R.ACT_NONE                # hụt một chút
    assert dec(b, **{**hold, 'ref': 199.99}) == R.ACT_NONE
    assert dec(b, **{**hold, 'entryDay': d - 1}) == R.ACT_ADD            # sớm nhất là ngày ngay sau ngày vào
    assert dec(b, **{**hold, 'entryDay': d}) == R.ACT_NONE               # không mua thêm ở ngày vào
    assert dec(b, **hold, added=True) == R.ACT_NONE                      # không có lần thứ hai
    assert dec(b, R.RuleParams(addOnAtr=0), **hold) == R.ACT_NONE
    assert dec(b, R.RuleParams(exitMode=R.EXIT_B), **hold) == R.ACT_NONE
    assert dec(b, R.RuleParams(addOnAtr=1.5), **hold) == R.ACT_NONE
    assert dec(b, R.RuleParams(addOnAtr=0.5), **hold) == R.ACT_ADD
    assert dec(b, **{**hold, 'hasPos': False}) == R.ACT_BUY              # không có lệnh gốc: chỉ là tín hiệu vào
    assert dec(b, **{**hold, 'ref': 0.0}) == dec(b, **{**hold, 'atr': 0.0}) == R.ACT_NONE


def test_exit_beats_add_on():
    b = trend([199, 190, 180, 181, 190])                                 # C > SMA5 nhưng vẫn lỗ sâu so với giá vào
    hold = dict(hasPos=True, entryDay=b[-1].day - 3, ref=200.0, atr=5.0)
    assert dec(b, **hold) == R.ACT_CLOSE
    b = trend([199, 198, 197, 196, 195])
    assert dec(b, R.RuleParams(maxHoldA=3), **{**hold, 'entryDay': b[-1].day - 3}) == R.ACT_CLOSE      # hết số ngày giữ


def test_replay_adds_once_and_resets():
    dip = [199, 198, 197, 194, 190, 185]                                 # vào ở 197 rồi rơi tiếp, ATR khoảng 2
    b = trend(dip + [230] + list(np.linspace(231, 260, 20)) + [259, 258, 257, 250, 240, 290])
    acts = [(b[k].c, a) for k, (_, a, _) in enumerate(R.Replay(b, R.RuleParams())) if a != R.ACT_NONE]
    assert acts == [(197, R.ACT_BUY), (194, R.ACT_ADD), (230, R.ACT_CLOSE),
                    (257, R.ACT_BUY), (250, R.ACT_ADD), (290, R.ACT_CLOSE)]


def test_day_hit():
    x = R.DayBar(1, 100, 110, 90, 105, 13, 930)
    assert R.DayHit(x, 89, 111) == (0, 0.0) and R.DayHit(x, 0, 0) == (0, 0.0)
    assert R.DayHit(x, 90, 0) == (1, 90) and R.DayHit(x, 0, 110) == (2, 110)
    assert R.DayHit(x, 95, 105) == (1, 95)                               # chạm cả hai: tính stop
    assert R.DayHit(x, 102, 0) == (1, 100) and R.DayHit(x, 80, 98) == (2, 100)       # giá mở đã vượt mức


@pytest.mark.parametrize('below', [False, True])
def test_replay_matches_research(below):
    """Toàn bộ QQQ: ngày vào gốc / ngày mua thêm / ngày thoát của EA trùng 100 % với nghiên cứu (theo ngữ nghĩa EA).
    below = True: tín hiệu "gốc, cả hai xu hướng" của research/tang_so_lenh.py."""
    p = R.RuleParams(belowTrend=below)
    ea, cur = [], None
    for d, a, _ in R.Replay(qqq_bars(), p):
        if a == R.ACT_BUY:
            cur = [d, None]
        elif a == R.ACT_ADD:
            assert cur[1] is None
            cur[1] = d
        elif a == R.ACT_CLOSE:
            ea.append((*cur, d))
    V, sw, m = research()
    day = [(x.date() - EPOCH).days for x in m.df.index]
    sig = signal_both(m) if below else m.sig
    t, banned = engine_like_ea(sw, m, p.minDays, sig)
    adds = V.add_on(m, t, 1.0)
    by = {x.base_date: day[x.i_entry] for x in adds.itertuples()}
    want = [(day[x.i_entry], by.get(x.date_in), day[x.i_exit]) for x in t.itertuples()]
    raw = sw.run(m.df, sw.Rule(), sw.exit_a(), signal=sig, ind=m.ind)
    raw = raw[raw.closed]
    same = int((raw.i_entry.to_numpy()[1:] == raw.i_exit.to_numpy()[:-1]).sum())
    rawAdd = V.add_on(m, raw, 1.0)
    diff = set(ea) ^ set(want)
    print(f'\nbelowTrend = {below}: EA {len(ea)} lenh goc, {sum(a is not None for _, a, _ in ea)} mua them | nghien cuu (ngu nghia EA) {len(t)}, {len(adds)} | '
          f'lech {len(diff)}\nengine goc {len(raw)} lenh ({same} vao lai cung ngay, {int((raw.i_signal < p.minDays - 1).sum())} truoc ngay {p.minDays}), '
          f'cam {banned} ngay | ky vong lenh goc {100 * raw.ret.mean():+.4f} % -> {100 * t.ret.mean():+.4f} % | '
          f'mua them {len(rawAdd)}: {100 * rawAdd.ret.mean():+.4f} % -> {100 * adds.ret.mean():+.4f} %')
    assert ea == want
    assert len(ea) > 200 and len(adds) > 30


def test_held_days_counts_sessions_not_calendar():
    b = [R.DayBar(k, 1, 2, 0, 1, 13, 930) for k in (10, 11, 14, 15, 16)]
    assert R.HeldDays(b, 4, 11) == 3 and R.HeldDays(b, 4, 12) == 3 and R.HeldDays(b, 0, 10) == 0


def test_replay_window_does_not_matter():
    """EA chỉ nạp khoảng 300 ngày; quyết định phải trùng với khi nạp nhiều hơn."""
    q = qqq_bars()[-1500:]
    p = R.RuleParams()
    a = [(d, s) for d, s, _ in R.Replay(q, p, 300)]
    b = [(d, s) for d, s, _ in R.Replay(q, p, 700)]
    assert a == b and sum(s == R.ACT_BUY for _, s in a) > 20


# ---------------------------------------------------------------- NQ M1 thật so với QQQ
@pytest.fixture(scope='module')
def cmp():
    try:
        nq_m30()
    except (ImportError, OSError) as e:
        pytest.skip('khong co bo dem NQ M1: %s' % e)
    return compare_nq_qqq()


def test_nq_matches_qqq(cmp):
    assert not cmp.phantom.any()
    r = cmp.dropna(subset=['ret_nq'])
    assert len(r) > 80
    assert np.corrcoef(r.ret_nq, r.ret_q)[0, 1] > 0.97
    assert (cmp.ibs_nq - cmp.ibs_q).abs().median() < 0.05
    d = cmp.dropna(subset=['dip_nq'])
    assert len(d) > 60 and (d.dip_nq == d.dip_q).mean() > 0.9


def test_holiday_filter_is_needed(cmp):
    """Không lọc lễ thì phiên CFD / futures ngày lễ lọt vào thành ngày giao dịch giả."""
    assert compare_nq_qqq(skipHolidays=False).phantom.any()
