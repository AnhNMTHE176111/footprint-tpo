# -*- coding: utf-8 -*-
"""Range ĐẸP trên NQ M1 (người học, 2026-12-29): chỉ vẽ khi range rõ ràng, không nhiễu, không chồng nhau. SPEC-BAN6.md mục 8.5. Không chấm lệnh.

    X = range_dep.run(D, Params(), moc)       # moc: chỉ số các nến mở cửa phiên Mỹ; dùng qua vung.range_m1(D)

Nhân quả: mọi quyết định tại nến i chỉ dùng nến ≤ i (pivot 1 nến tại j chỉ biết ở nến j + 1).

SINH — tại nến i, khi không có range Active / Pending, lấy cửa sổ DÀI NHẤT [s .. i] đạt đủ (abr = trung bình high − low của cửa sổ, tol = TolK × abr):
  1. MinBars ≤ số nến N ≤ MaxLook; s không trước nến phá của range trước, không trước nến mở cửa phiên Mỹ gần nhất (range không vắt qua mở cửa)
  2. cạnh trên = trung vị cụm đỉnh pivot CAO NHẤT có ≥ MinTouch đỉnh trong dải rộng 2 × tol (đỉnh lẻ cao hơn cụm là râu quét, bỏ); cạnh dưới đối xứng
  3. mọi giá đóng trong [bot − tol, top + tol] và ≥ InsideRatio số nến đóng trong [bot, top]
  4. cao h ≥ HminA × abr
  5. N ≥ LenK × h / abr — hộp càng cao càng phải đi ngang lâu
  6. nến i đóng cách mỗi cạnh ≥ BirthMid × h
  7. chạm luân phiên trên – dưới – trên…: ≥ MinRuns lượt, mỗi cạnh ≥ MinTouch lượt (chạm liền nhau cùng cạnh là một lượt)
  8. lượt chạm gần nhất của mỗi cạnh không vượt cực trị các lượt trước quá EdgeEps × abr (không nới biên)
SỐNG — đóng ngoài → Pending; đóng lại trong hộp → FailBreak; đủ K nến → BreakConfirmed (nến phá = nến đóng ngoài đầu tiên) → Broken; trong G nến
  đóng lại trong hộp → ReEntry (tối đa MaxReEntry lần); chạy xa ≥ DeadRun × h, hết G nến hoặc có range mới → Dead. Mỗi lúc chỉ MỘT range."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from numba import njit

ACTIVE, PENDING, BROKEN, DEAD = 0, 1, 2, 3


@dataclass(frozen=True)
class Params:
    MinBars: int = 30
    MaxLook: int = 90
    TolK: float = 0.5
    MinTol: float = 0.5        # điểm
    MinTouch: int = 2
    MinRuns: int = 5
    HminA: float = 2.0
    LenK: float = 12.0
    InsideRatio: float = 0.9
    BirthMid: float = 0.25
    EdgeEps: float = 0.5
    K: int = 3
    G: int = 20
    MaxReEntry: int = 1
    DeadRun: float = 1.0


@njit(cache=True)
def _cum(a, w, k):
    """a sắp giảm dần. Cụm đứng đầu có ≥ k giá trị trong dải rộng w → (trung vị, mép xa của dải); (nan, 0) nếu không có."""
    n = len(a)
    for q in range(n):
        m = q
        while m < n and a[m] >= a[q] - w:
            m += 1
        if m - q >= k:
            c = m - q
            return (a[q + c // 2] if c % 2 else (a[q + c // 2 - 1] + a[q + c // 2]) / 2.0), a[q] - w
    return np.nan, 0.0


@njit(cache=True)
def _tim(i, s_min, H, L, C, cumR, ph_, pl_, MinBars, TolK, MinTol, MinTouch, MinRuns, HminA, LenK, InsideRatio, BirthMid, EdgeEps):
    """Cửa sổ dài nhất [s .. i], s ≥ s_min, là range đẹp → (s, top, bot, tol, abr); s = −1 nếu không có."""
    for s in range(s_min, i - MinBars + 2):
        N = i - s + 1
        abr = (cumR[i + 1] - cumR[s]) / N
        tol = max(MinTol, TolK * abr)
        a = H[s:i][ph_[s:i]]; b = L[s:i][pl_[s:i]]
        if len(a) < MinTouch or len(b) < MinTouch:
            continue
        top, tlo = _cum(np.sort(a)[::-1], 2 * tol, MinTouch)
        bot, bhi = _cum(np.sort(-b)[::-1], 2 * tol, MinTouch)
        bot, bhi = -bot, -bhi
        if not (top > bot):
            continue
        h = top - bot
        if h < HminA * abr or N * abr < LenK * h or C[i] < bot + BirthMid * h or C[i] > top - BirthMid * h:
            continue
        x = C[s:i + 1]
        if x.max() > top + tol or x.min() < bot - tol or ((x >= bot) & (x <= top)).sum() < InsideRatio * N:
            continue
        last = 0; nT = 0; nB = 0
        curT = -np.inf; preT = -np.inf; curB = np.inf; preB = np.inf
        for j in range(s, i):
            t = ph_[j] and H[j] >= tlo
            d = pl_[j] and L[j] <= bhi
            if t == d:                                              # không chạm, hoặc một nến chạm cả hai cạnh
                continue
            if t:
                if last != 1:
                    last = 1; nT += 1; preT = max(preT, curT); curT = H[j]
                else:
                    curT = max(curT, H[j])
            elif last != -1:
                last = -1; nB += 1; preB = min(preB, curB); curB = L[j]
            else:
                curB = min(curB, L[j])
        if nT + nB < MinRuns or nT < MinTouch or nB < MinTouch or curT > preT + EdgeEps * abr or curB < preB - EdgeEps * abr:
            continue
        return s, top, bot, tol, abr
    return -1, 0.0, 0.0, 0.0, 0.0


def _doan(H, L, C, moc, p):
    """Một đoạn liền mạch; moc: mặt nạ nến mở cửa phiên Mỹ → (các range, sự kiện, F [top, bot, tol], I [id, state, start, birth])."""
    n = len(C)
    ph, pl = np.zeros(n, bool), np.zeros(n, bool)
    ph[1:-1] = (H[1:-1] > H[:-2]) & (H[1:-1] >= H[2:])
    pl[1:-1] = (L[1:-1] < L[:-2]) & (L[1:-1] <= L[2:])
    cumR = np.r_[0.0, np.cumsum(H - L)]
    F, I = np.full((n, 3), np.nan), np.full((n, 4), -1, np.int64)
    rs, ev, r, tu = [], [], None, 1                                 # tu: nến sớm nhất mà range mới được bắt đầu
    ghi = lambda i, kind, sd, ref=None: ev.append((i, kind, sd, r['top'], r['bot'], r['start'], i if ref is None else ref, r['id']))

    def xa(i):
        k = r['brk']
        return (H[k:i + 1].max() - r['top'] if r['side'] > 0 else r['bot'] - L[k:i + 1].min()) >= p.DeadRun * (r['top'] - r['bot'])

    for i in range(n):
        if moc[i]:
            tu = max(tu, i)
        if r is not None:
            c, st = C[i], r['state']
            if st == ACTIVE:
                j = i - 1                                           # pivot vừa biết ở nến này
                for ok, x, m, q in ((ph[j], H[j], r['tm'], 'top'), (pl[j], L[j], r['bm'], 'bot')):
                    if ok and abs(x - r[q]) <= r['tol']:
                        m.append(x)
                        r[q] = min(max(float(np.median(m)), r[q + '0'] - r['tol']), r[q + '0'] + r['tol'])
                if r['bot'] <= c <= r['top']:
                    r['last'] = i
                    for sd, x in ((1, H[i] > r['top']), (-1, L[i] < r['bot'])):
                        if x:
                            r['n_hunt'] += 1; ghi(i, 'StopHunt', sd)
                else:
                    r['state'], r['side'], r['out'] = PENDING, 1 if c > r['top'] else -1, i
                    ghi(i, 'CloseOutside', r['side'])
            elif st == PENDING:
                sd = r['side']
                if r['bot'] <= c <= r['top']:
                    r['n_fail'] += 1; ghi(i, 'FailBreak', sd, r['out'])
                    r['state'], r['last'] = ACTIVE, i
                elif (c < r['bot']) if sd > 0 else (c > r['top']):
                    r['n_fail'] += 1; ghi(i, 'FailBreak', sd, r['out'])
                    r['side'], r['out'] = -sd, i
                    ghi(i, 'CloseOutside', -sd)
                elif i - r['out'] >= p.K:
                    r['n_break'] += 1; r['state'], r['brk'] = BROKEN, r['out']
                    ghi(i, 'BreakConfirmed', sd, r['brk'])
                    tu = max(tu, r['brk'])
                    if r['n_re'] >= p.MaxReEntry or xa(i):
                        r['state'] = DEAD
            elif xa(i):
                r['state'] = DEAD
            elif r['bot'] <= c <= r['top']:
                r['n_re'] += 1; ghi(i, 'ReEntry', r['side'], r['brk'])
                r['state'], r['last'] = ACTIVE, i
            elif i - r['brk'] >= p.G:
                r['state'] = DEAD
            if r['state'] == DEAD:
                r['i_dead'] = i; r = None
        if r is None or r['state'] == BROKEN:
            s, top, bot, tol, abr = _tim(i, max(tu, i - p.MaxLook + 1), H, L, C, cumR, ph, pl, p.MinBars, p.TolK, p.MinTol, p.MinTouch, p.MinRuns,
                                         p.HminA, p.LenK, p.InsideRatio, p.BirthMid, p.EdgeEps)
            if s >= 0:
                if r is not None:
                    r['state'], r['i_dead'] = DEAD, i
                r = dict(id=len(rs), start=s, birth=i, top0=top, bot0=bot, top=top, bot=bot, tol=tol, abr=abr, state=ACTIVE, last=i, i_dead=-1,
                         side=0, out=-1, brk=-1, n_hunt=0, n_fail=0, n_break=0, n_re=0, tm=[top], bm=[bot])
                rs.append(r); ghi(i, 'Birth', 0)
        if r is not None:
            F[i] = r['top'], r['bot'], r['tol']
            I[i] = r['id'], r['state'], r['start'], r['birth']
    return rs, ev, F, I


def run(D, p=None, moc=()):
    """→ (F, I, sự kiện, range) của cả bộ dữ liệu, chỉ số nến M1; mỗi đoạn D.seg chạy riêng, id đánh liên tục."""
    p, seg = p or Params(), np.asarray(D.seg)
    mm = np.zeros(D.n, bool); mm[np.asarray(moc, np.int64)] = True
    F, I, evs, rgs, base = np.full((D.n, 3), np.nan), np.full((D.n, 4), -1, np.int64), [], [], 0
    for g in np.unique(seg):
        ix = np.flatnonzero(seg == g); a = ix[0]; s = slice(a, ix[-1] + 1)
        if ix[-1] - a + 1 != len(ix):
            raise ValueError('đoạn dữ liệu không liền mạch')
        rs, ev, f, k = _doan(*(np.ascontiguousarray(x[s], np.float64) for x in (D.h, D.l, D.c)), mm[s], p)
        on = k[:, 0] >= 0
        F[s] = f; I[s] = np.where(on[:, None], k + np.array([base, 0, a, a]), -1)
        evs += [(j + a, kind, sd, t, b, st + a, ref + a, rid + base, int(g), j) for j, kind, sd, t, b, st, ref, rid in ev]
        for r in rs:
            w = {q: r[q] for q in ('top0', 'bot0', 'tol', 'abr', 'top', 'bot', 'state', 'n_hunt', 'n_fail', 'n_break')}
            rgs.append(dict(rid=r['id'] + base, seg=int(g), start=r['start'] + a, birth=r['birth'] + a, last=r['last'] + a,
                            i_dead=r['i_dead'] + a if r['i_dead'] >= 0 else -1, n_bar=r['last'] - r['start'] + 1, **w))
        base += len(rs)
    return F, I, evs, pd.DataFrame(rgs, columns=['rid', 'seg', 'start', 'birth', 'last', 'i_dead', 'n_bar', 'top0', 'bot0', 'tol', 'abr', 'top', 'bot',
                                                 'state', 'n_hunt', 'n_fail', 'n_break'])
