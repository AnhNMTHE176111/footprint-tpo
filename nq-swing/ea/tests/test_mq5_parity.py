# -*- coding: utf-8 -*-
"""Biên dịch khối PURE-BEGIN..PURE-END của NqDipSwing.mq5 bằng C++ (cú pháp gần trùng MQL5) rồi so với ea_ref.py.
Cần một trình biên dịch C++: biến môi trường NQ_CXX (vd "python -m ziglang c++"), g++ / clang++, hoặc gói pip `ziglang`.
Không có thì bỏ qua. Đây là kiểm thuật toán, KHÔNG thay cho chạy EA thật trong MT5."""
import importlib.util, os, re, shlex, shutil, subprocess, sys
from dataclasses import replace
import numpy as np
import pytest
import ea_ref as R
from common import nq_m30

MQ5 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'NqDipSwing.mq5')

SHIM = '''
#include <vector>
#include <cstdio>
#include <cmath>
struct MqlRates { long long time; double open, high, low, close; };
#define long long long
template<class T> int ArraySize(const std::vector<T>& v) { return (int)v.size(); }
template<class T> int ArrayResize(std::vector<T>& v, int n) { v.resize(n); return n; }
template<class T> T MathMax(T a, T b) { return a > b ? a : b; }
template<class T> T MathMin(T a, T b) { return a < b ? a : b; }
static double MathAbs(double a) { return std::fabs(a); }
'''
MAIN = '''
int main() {
  int off, skip, N; RuleParams p; int ibs, below; long nyNow;
  if (scanf("%d %d %d %lld", &off, &skip, &N, &nyNow) != 4) return 1;
  if (scanf("%lf %d %d %d %d %d %lf %d %d %d %d %lf %d", &p.rsiBuy, &p.downDays, &p.trendSma, &p.exitSma, &p.atrLen, &ibs, &p.ibsMax,
            &p.exitMode, &p.maxHoldA, &p.maxHoldB, &p.minDays, &p.addOnAtr, &below) != 13) return 1;
  p.useIbs = ibs != 0; p.belowTrend = below != 0;
  std::vector<MqlRates> r(N);
  for (int i = 0; i < N; i++)
    if (scanf("%lld %lf %lf %lf %lf", &r[i].time, &r[i].open, &r[i].high, &r[i].low, &r[i].close) != 5) return 1;
  std::vector<DayBar> b;
  BuildSessionBars(r, off, skip != 0, b);
  DropUnfinishedDay(b, nyNow);
  printf("M %d\\n", CountMissingDays(b, 15));
  bool pos = false, added = false; int entry = 0; double ref = 0, atr0 = 0;
  for (int i = 0; i < ArraySize(b); i++) {
    Indic x; CalcIndicators(b, i, p, x);
    int a = Decide(b, i, x, pos, entry, ref, atr0, added, p);
    if (a == ACT_BUY) { pos = true; added = false; entry = b[i].day; ref = b[i].c; atr0 = x.atr; }
    else if (a == ACT_ADD) added = true; else if (a == ACT_CLOSE) pos = false;
    if (i > 0) {
      double w = (b[i].h - b[i].l)/2, px = 0; int hit = DayHit(b[i], b[i-1].c - w, b[i-1].c + w, px);
      printf("H %d %.17g\\n", hit, px);
    }
    printf("T %d %d %d\\n", (int)BelowTrendAt(b, i, p), FindDay(b, b[i].day + 1), (int)BelowTrendAt(b, FindDay(b, b[i].day - 1), p));
    printf("B %d %.17g %.17g %.17g %.17g %d %d %.17g %.17g %.17g %.17g %.17g %d %d\\n", b[i].day, b[i].o, b[i].h, b[i].l, b[i].c,
           b[i].n, b[i].lastMin, x.smaTrend, x.smaExit, x.rsi2, x.atr, x.ibs, (int)x.down, a);
  }
  for (int d = 10592; d < 25567; d++) {
    int y, m, dd; CivilFromDays(d, y, m, dd);
    printf("C %d %d %d %d %d %d %lld\\n", d, y, m, dd, (int)IsUsHoliday(d), (int)IsUsEarlyClose(d), ServerToNewYork((long)d*86400 + 23400, 0));
  }
  return 0;
}
'''


def compiler():
    if os.environ.get('NQ_CXX'):
        return shlex.split(os.environ['NQ_CXX'])
    for x in ('g++', 'clang++'):
        if shutil.which(x):
            return [x]
    if importlib.util.find_spec('ziglang'):
        return [sys.executable, '-m', 'ziglang', 'c++']
    return None


@pytest.fixture(scope='module')
def exe(tmp_path_factory):
    cc = compiler()
    if not cc:
        pytest.skip('khong co trinh bien dich C++')
    src = open(MQ5, encoding='utf-8').read()
    pure = src.split('//==PURE-BEGIN==')[1].split('\n', 1)[1].split('//==PURE-END==')[0]
    pure = re.sub(r'(const\s+)?(\w+) &(\w+)\[\]', lambda m: '%sstd::vector<%s>& %s' % (m[1] or '', m[2], m[3]), pure)
    d = tmp_path_factory.mktemp('mq5')
    (d / 'a.cpp').write_text(SHIM + pure + MAIN, encoding='utf-8')
    out = str(d / 'a.exe')
    subprocess.run(cc + ['-O1', '-o', out, str(d / 'a.cpp')], check=True)
    return out


def synth(seed, days=420):
    """M30 giả gần 24 giờ, có nến thiếu ngẫu nhiên, qua cả hai lần đổi giờ mùa hè."""
    g = np.random.default_rng(seed)
    t = 1735689600 + 1800 * np.arange(days * 48)
    t = t[(((t // 86400 + 4) % 7) != 6) & (g.random(len(t)) > 0.03)]
    c = 20000 * np.exp(np.cumsum(g.normal(2e-5, 0.0016, len(t))))
    o = np.r_[c[0], c[:-1]]
    return t, o, np.maximum(o, c) * (1 + g.random(len(t)) * 1e-3), np.minimum(o, c) * (1 - g.random(len(t)) * 1e-3), c


def check(exe, rates, off, skip, p):
    t = np.asarray(rates[0]) + off
    nyNow = R.ServerToNewYork(int(t[-1]) + 1800, off)
    head = [off, int(skip), len(t), nyNow, p.rsiBuy, p.downDays, p.trendSma, p.exitSma, p.atrLen, int(p.useIbs), p.ibsMax,
            p.exitMode, p.maxHoldA, p.maxHoldB, p.minDays, p.addOnAtr, int(p.belowTrend)]
    body = '\n'.join('%d %r %r %r %r' % (a, float(b), float(c), float(d), float(e)) for a, b, c, d, e in zip(t, *rates[1:]))
    out = subprocess.run([exe], input=' '.join(map(str, head)) + '\n' + body, capture_output=True, text=True, check=True).stdout
    rows = [x.split() for x in out.splitlines()]
    bars = R.BuildSessionBars(t, *rates[1:], off, skip)
    R.DropUnfinishedDay(bars, nyNow)
    assert int(rows[0][1]) == R.CountMissingDays(bars, 15)
    rep = R.Replay(bars, p, window=10 ** 6)
    got = [r[1:] for r in rows if r[0] == 'B']
    assert len(got) == len(bars) > 0
    for g, b, (_, a, x) in zip(got, bars, rep):
        want = [b.day, b.o, b.h, b.l, b.c, b.n, b.lastMin, x.smaTrend, x.smaExit, x.rsi2, x.atr, x.ibs, int(x.down), a]
        assert [float(v) for v in g] == pytest.approx(want, rel=1e-12, abs=1e-9)
    hits = [(int(r[1]), float(r[2])) for r in rows if r[0] == 'H']
    want = [R.DayHit(b, a.c - (b.h - b.l) / 2, a.c + (b.h - b.l) / 2) for a, b in zip(bars, bars[1:])]
    assert [h for h, _ in hits] == [h for h, _ in want] and [x for _, x in hits] == pytest.approx([x for _, x in want], rel=1e-12)
    assert [[int(v) for v in r[1:]] for r in rows if r[0] == 'T'] == [
        [int(R.BelowTrendAt(bars, i, p)), R.FindDay(bars, b.day + 1), int(R.BelowTrendAt(bars, R.FindDay(bars, b.day - 1), p))]
        for i, b in enumerate(bars)]
    for r in rows:
        if r[0] == 'C':
            d = int(r[1])
            assert [int(v) for v in r[2:]] == [*R.CivilFromDays(d), int(R.IsUsHoliday(d)), int(R.IsUsEarlyClose(d)),
                                               R.ServerToNewYork(d * 86400 + 23400, 0)]
    acts = [a for _, a, _ in rep]
    check.below = sum(a == R.ACT_BUY and R.BelowTrendAt(bars, i, p) for i, a in enumerate(acts))      # số lệnh gốc vào dưới SMA
    return acts


@pytest.mark.parametrize('below', [False, True])
@pytest.mark.parametrize('seed,off,p', [
    (1, 0, R.RuleParams()), (2, 7200, R.RuleParams(useIbs=True)), (3, 10800, R.RuleParams(exitMode=R.EXIT_B, maxHoldB=30)),
    (4, 0, R.RuleParams(trendSma=50, minDays=60, maxHoldA=2, rsiBuy=20, downDays=2))])
def test_parity_synthetic(exe, seed, off, p, below):
    p = replace(p, belowTrend=below)
    acts = check(exe, synth(seed), off, seed % 2 == 0, p)
    assert R.ACT_BUY in acts and R.ACT_CLOSE in acts
    assert R.ACT_ADD not in acts if p.exitMode == R.EXIT_B else True
    if not below or p.exitMode == R.EXIT_B:
        assert check.below == 0


@pytest.mark.parametrize('below', [False, True])
@pytest.mark.parametrize('seed,p', [(5, R.RuleParams(trendSma=20, minDays=25, addOnAtr=0.3, rsiBuy=30)),
                                    (6, R.RuleParams(trendSma=30, minDays=35, addOnAtr=0.5, rsiBuy=30, exitSma=10))])
def test_parity_add_on(exe, seed, p, below):
    p = replace(p, belowTrend=below)
    acts = check(exe, synth(seed), 0, True, p)
    assert (check.below > 3) == below
    assert acts.count(R.ACT_ADD) >= 3
    off = check(exe, synth(seed), 0, True, R.RuleParams(**{**vars(p), 'addOnAtr': 0.0}))
    assert R.ACT_ADD not in off


@pytest.mark.parametrize('below', [False, True])
def test_parity_real_nq(exe, below):
    try:
        r = nq_m30()
    except (ImportError, OSError) as e:
        pytest.skip('khong co bo dem NQ M1: %s' % e)
    check(exe, r, 0, True, R.RuleParams(trendSma=20, minDays=25, belowTrend=below))
    assert (check.below > 0) == below
