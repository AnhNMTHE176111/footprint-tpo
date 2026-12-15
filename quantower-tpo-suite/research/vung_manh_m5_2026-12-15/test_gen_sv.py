#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiểm gen_sv.py: zigzag dựng tay, không nhìn trước (cắt dữ liệu), profile dựng tay, bất biến."""
import os, sys, time
from types import SimpleNamespace
import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib                                   # noqa: E402
import gen_sv as G                           # noqa: E402

RES = []


def rep(name, ok, info=''):
    RES.append((name, ok))
    print(f'[{"PASS" if ok else "FAIL"}] {name}' + (f' — {info}' if info else ''))


# ------------------------------------------------------------ 1. zigzag dựng tay
def test_zigzag():
    U = 10.0
    # đường đi giá (điểm then chốt), nội suy từng bước 1 điểm/nến; nến = [min, max] của 2 điểm liền nhau
    keys = [100, 130, 118, 123, 105, 140, 129.5, 135, 120]
    #        lên 3U, xuống 1,2U (đỉnh 130), lên 0,5U (không đủ), xuống tiếp tới 105 (đáy), lên 140,
    #        xuống 1,05U (đỉnh 140), lên 0,55U, xuống 1,5U (không có đáy mới đủ điều kiện xác nhận)
    path = [keys[0]]
    for a, b in zip(keys[:-1], keys[1:]):
        st = 1.0 if b > a else -1.0
        x = a
        while abs(b - x) > 1e-9:
            x = x + st if abs(b - x) >= 1 else b
            path.append(x)
    path = np.array(path)
    n = len(path) - 1
    h = np.maximum(path[:-1], path[1:]); l = np.minimum(path[:-1], path[1:])
    d = SimpleNamespace(h=h, l=l, seg=np.zeros(n, np.int16), sess=np.zeros(n, np.int32),
                        s_U=np.array([U]), s_seg=np.array([0], np.int16), s_a=np.array([0]))
    P = G.zigzag(d)
    # kỳ vọng tính tay: chỉ số nến của từng điểm then chốt trong path; nến i nối path[i]..path[i+1]
    kidx = np.cumsum([0] + [int(np.ceil(abs(b - a))) for a, b in zip(keys[:-1], keys[1:])])
    # đỉnh 130 tại path[kidx[1]] — nến có High 130 đầu tiên là nến kidx[1]-1 (nối 129→130)
    exp_ext = []; exp_conf = []; exp_typ = []
    def first_bar(cond, start):
        for i in range(start, n):
            if cond(i): return i
        return None
    # đáy khởi động 100 tại nến 0 — xác nhận khi High − 100 ≥ 10: nến có h ≥ 110
    e0 = 0; c0 = first_bar(lambda i: h[i] >= 110, 1)
    exp_ext.append(e0); exp_conf.append(c0); exp_typ.append(-1)
    e1 = kidx[1] - 1; c1 = first_bar(lambda i: 130 - l[i] >= 10, e1 + 1)
    exp_ext.append(e1); exp_conf.append(c1); exp_typ.append(1)
    e2 = kidx[4] - 1; c2 = first_bar(lambda i: h[i] - 105 >= 10, e2 + 1)
    exp_ext.append(e2); exp_conf.append(c2); exp_typ.append(-1)
    e3 = kidx[5] - 1; c3 = first_bar(lambda i: 140 - l[i] >= 10, e3 + 1)
    exp_ext.append(e3); exp_conf.append(c3); exp_typ.append(1)
    ok = (list(P['ext']) == exp_ext and list(P['conf']) == exp_conf and list(P['typ']) == exp_typ
          and np.allclose(P['ref'], [100, 130, 105, 140]))
    rep('1a zigzag dựng tay: đúng điểm / nến xác nhận / loại', ok,
        f'ext={list(P["ext"])} conf={list(P["conf"])} ref={list(P["ref"])} (kỳ vọng ext={exp_ext} conf={exp_conf})')
    # đỉnh 140 xác nhận ở mức 129.5 → nhịp 135 chỉ 0,55U, xuống 120 không xác nhận đáy nào thêm
    # i_known = conf + 1 trên dữ liệu thật
    D = lib.load()
    S = pd.read_pickle(os.path.join(lib.CACHE, 'levels_S.pkl'))
    rep('1b i_known = conf + 1 (src_b + 1) mọi mốc S', bool((S.i_known == S.src_b + 1).all()))
    # kiểm zigzag thật: mỗi đỉnh có mức rơi ≥ 1U ở nến conf, chưa đạt trước đó
    P = G.zigzag(D); bad = 0
    for e, c, t, r, u in zip(P['ext'], P['conf'], P['typ'], P['ref'], P['u']):
        uu = D.s_U[D.sess[e + 1:c + 1]]
        mv = (r - D.l[e + 1:c + 1]) if t == 1 else (D.h[e + 1:c + 1] - r)
        if not (mv[-1] >= uu[-1] - 1e-9 and np.all(mv[:-1] < uu[:-1])): bad += 1
        if (t == 1 and D.h[e:c + 1].max() > r) or (t == -1 and D.l[e:c + 1].min() < r): bad += 1
    rep('1c zigzag thật: nến xác nhận là nến đầu tiên đảo ≥ 1U, không có cực trị mới trong [ext, conf]',
        bad == 0, f'{len(P["ext"])} pivot, lỗi {bad}; xen kẽ loại: {bool(np.all(np.diff(P["typ"].astype(int))[np.diff(D.seg[P["ext"]]) == 0] != 0))}')
    return D, S


# ------------------------------------------------------------ 2. không nhìn trước
def test_no_lookahead(D, S, nsamp=220):
    rng = np.random.default_rng(7)
    idx = rng.choice(len(S), size=min(nsamp, len(S)), replace=False)
    nbad = 0; worst = ''
    for r in S.iloc[idx].itertuples():
        x = G.truncate(D, int(r.i_known))           # chỉ còn nến 0..i_known-1
        P = G.zigzag(x)
        j = np.flatnonzero((P['ext'] == r.src_a) & (P['conf'] == r.src_b))
        if len(j) != 1:
            nbad += 1; worst = f'pivot {r.src_a}/{r.src_b} không tái tạo'; continue
        f = G.s_features(x, P, int(j[0]))
        for k, v in f.items():
            a = getattr(r, k)
            if not ((np.isnan(a) and np.isnan(v)) or abs(a - v) <= 1e-9 * max(1, abs(a))):
                nbad += 1; worst = f'{k}: {a} vs {v} (pivot {r.src_a})'; break
        else:
            if not np.isclose(P['ref'][j[0]], r.ref): nbad += 1; worst = 'ref'
    rep(f'2a không nhìn trước — {len(idx)} mốc S tính lại trên dữ liệu cắt tại i_known−1 trùng khớp', nbad == 0,
        f'lỗi {nbad} {worst}')
    V = pd.read_pickle(os.path.join(lib.CACHE, 'levels_V.pkl'))
    rep('2b mọi mốc V: src_b < i_known', bool((V.src_b < V.i_known).all()), f'{len(V)} mốc')
    # thêm: dựng lại kỳ V trên dữ liệu cắt tại i_known
    per = G.v_periods(D)
    sel = rng.choice(len(per), size=min(80, len(per)), replace=False)
    bad = 0
    for s in sel:
        p, a, b, ik, ie, up = per[s]
        full = pd.DataFrame(G.period_levels(D, p, a, b, ik, ie, up))
        cut = pd.DataFrame(G.period_levels(G.truncate(D, ik), p, a, b, ik, ie, up))
        if not (len(full) == len(cut) and np.allclose(full.select_dtypes('number').values.astype(float),
                                                      cut.select_dtypes('number').values.astype(float), equal_nan=True)):
            bad += 1
    rep(f'2c {len(sel)} kỳ V dựng lại trên dữ liệu cắt tại i_known−1 trùng khớp', bad == 0, f'lỗi {bad}')
    return V


# ------------------------------------------------------------ 3. profile dựng tay
def test_profile():
    up = 40.0                                   # 160 tick
    x = np.arange(600)
    g = lambda m, s, a: a * np.exp(-0.5 * ((x - m) / s) ** 2)
    w = g(200, 25, 1000) + g(400, 25, 800)
    lv = G.hvn_lvn(10000, w, up)
    hv = [z for z in lv if z['kind'] == 'hvn']; lw = [z for z in lv if z['kind'] == 'lvn']
    # độ sâu tính độc lập: làm mượt bằng np.convolve hai lần
    hs = max(1, int(round(0.04 * up / 0.25)))
    k = np.ones(2 * hs + 1)
    S = np.convolve(np.convolve(w, k, 'same'), k, 'same')
    pL, pR = 200, 400
    pL = 150 + int(np.argmax(S[150:250])); pR = 350 + int(np.argmax(S[350:450]))
    v = pL + int(np.argmin(S[pL:pR + 1]))
    dep = 1 - S[v] / min(S[pL], S[pR])
    ok = (len(hv) == 2 and len(lw) == 1
          and abs(hv[0]['ref'] - (10000 + 200) * 0.25) <= 0.5 and abs(hv[1]['ref'] - (10000 + 400) * 0.25) <= 0.5
          and abs(lw[0]['f_depth'] - dep) < 1e-6 and abs(lw[0]['ref'] - (10000 + v) * 0.25) < 1e-9
          and hv[0]['lo'] <= hv[0]['ref'] <= hv[0]['hi'] and lw[0]['lo'] <= lw[0]['ref'] <= lw[0]['hi'])
    # độ sâu lý thuyết trên profile gốc (chưa mượt) ≈ để đối chiếu thô
    dep_raw = 1 - w[pL:pR + 1].min() / min(w[200], w[400])
    rep('3a hai bướu ⇒ 2 HVN + 1 LVN, depth đúng', ok,
        f'HVN {[z["ref"] for z in hv]}, LVN {[z["ref"] for z in lw]} depth={lw[0]["f_depth"] if lw else None:.4f} '
        f'(độc lập {dep:.4f}, thô ≈ {dep_raw:.4f}); dải HVN1 [{hv[0]["lo"]}, {hv[0]["hi"]}] rộng {hv[0]["f_width_u"]:.3f}U' if hv and lw else str(lv))
    lv1 = G.hvn_lvn(10000, g(300, 30, 1000), up)
    rep('3b một bướu ⇒ 1 HVN, 0 LVN', sum(z['kind'] == 'hvn' for z in lv1) == 1 and sum(z['kind'] == 'lvn' for z in lv1) == 0,
        f'{[(z["kind"], z["ref"]) for z in lv1]}')
    # POC / VAH / VAL / VWAP ví dụ nhỏ: 5 hàng 8 tick bắt đầu ở tick 1000 (hàng 125), mỗi hàng dồn vào 1 tick
    rows = [10, 30, 50, 20, 5]                  # tổng 115, mục tiêu 80,5
    w = np.zeros(40); tks = []
    for i, r in enumerate(rows):
        w[i * 8 + 2] = r; tks.append(1000 + i * 8 + 2)
    poc, vah, val, vwap = G.va_rows(1000, w)
    # tay: POC hàng 2 (50). Trên = 20+5 = 25, dưới = 30+10 = 40 ⇒ lấy dưới: 90 ≥ 80,5 ⇒ VA = hàng 0..2
    # giá hàng id: (id·8+3,5)·0,25 → id·2 + 0,875 → làm tròn 0,25 ⇒ id·2 + 1
    e_poc = (125 + 2) * 2 + 1.0; e_vah = e_poc; e_val = 125 * 2 + 1.0
    e_vwap = round(sum(t * 0.25 * r for t, r in zip(tks, rows)) / 115 / 0.25) * 0.25
    rep('3c POC / VAH / VAL / VWAP đúng phép tính tay', (poc, vah, val, vwap) == (e_poc, e_vah, e_val, e_vwap),
        f'được {(poc, vah, val, vwap)}, tay {(e_poc, e_vah, e_val, e_vwap)}')


# ------------------------------------------------------------ 4. bất biến
def test_invariants(D, S, V):
    for nm, df in (('S', S), ('V', V)):
        bad = G.check_invariants(df, D)
        rep(f'4 bất biến {nm} (lo≤ref≤hi, ref·4 nguyên, i_known≤i_exp, cùng seg, i_exp≤cuối seg, src_b<i_known)',
            not bad, str(bad) if bad else f'{len(df)} mốc')
    u_ok = np.isfinite(D.s_U[D.sess[S.i_known.values]]).all() and np.isfinite(D.s_U[D.sess[V.i_known.values]]).all()
    rep('4 phiên chứa i_known luôn có U', bool(u_ok))


if __name__ == '__main__':
    t0 = time.time()
    D, S = test_zigzag()
    V = test_no_lookahead(D, S)
    test_profile()
    test_invariants(D, S, V)
    nf = sum(not ok for _, ok in RES)
    print(f'\n{"TẤT CẢ PASS" if nf == 0 else f"{nf} FAIL"} — {len(RES)} kiểm, {time.time() - t0:.1f}s')
    sys.exit(1 if nf else 0)
