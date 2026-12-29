# -*- coding: utf-8 -*-
"""Range và zone cho bản 6 (SPEC-BAN6.md mục 2). Chỉ NQ. Không chấm lệnh.

RANGE M1 HIỆN HÀNH là range_m1(D): range đẹp của range_dep.py, cùng dạng kết quả với range_ctx. range_ctx giữ cho khung M5 và các ảnh chụp cũ.

A. RANGE — range_ctx(D, tf=1 | 5): chạy NGUYÊN máy trạng thái quantower-range/research/range_proto.py (RangeEngine, Params() mặc định,
   tick 0,25) trên nến khung tf, mỗi đoạn D.seg một engine mới, rồi trải kết quả ra nến M1. Trả dict:

   Mảng theo nến M1 — giá trị tại j chỉ dùng nến M1 ≤ j (trạng thái SAU khi engine xử lý nến j; khung M5: nến M5 mới nhất đã biết xong,
   theo data.tfbars 'avail'):
     rg_id     range có id lớn nhất (sinh muộn nhất) đang Active / Pending / Broken; −1 nếu không có. Chỉ khác −1 từ nến Birth.
     rg_state  0 Active, 1 Pending (đã đóng ngoài, chờ), 2 Broken; −1 nếu không có range
     rg_top, rg_bot, rg_tol   cạnh trên / dưới / dung sai, điểm (NaN nếu không có)
     rg_start, rg_birth       nến M1 bắt đầu range / nến M1 biết range
     rg_pos    (c[j] − bot) / (top − bot), dùng giá đóng M1
     rg_busy   có BẤT KỲ range nào đang Active / Pending. Cần cột riêng vì range cũ có thể ReEntry thành Active trong khi range mới
               nhất đang Broken: khi đó rg_state = 2 nhưng giá vẫn đang nằm trong range cũ.
   Lần phá gần nhất, có giá trị ở các nến lb_conf .. lb_conf + W_BRK (60 nến M1 sau nến xác nhận, cả hai khung), không vượt đoạn:
     lb_id, lb_side (+1 phá cạnh trên), lb_edge (cạnh bị phá), lb_other (cạnh kia) — cạnh chốt tại lúc xác nhận
     lb_j      nến M1 đóng ngoài đầu tiên (khung M5: nến M1 cuối của nến M5 đó)
     lb_conf   nến M1 phát BreakConfirmed
     lb_back   True từ nến M1 đầu tiên SAU lb_conf đóng cửa trong [bot, top], giữ True tới hết cửa sổ
   Bảng events: j (nến M1 biết sự kiện), kind, side, top, bot, start, ref, rid, seg, bar (chỉ số nến khung tf).
   Bảng ranges: MỘT DÒNG MỘT RANGE, trạng thái CUỐI CÙNG — chỉ để đo, có nhìn tương lai trừ rid, seg, start, birth, top0, bot0, tol, mbr.

   Chỗ SPEC để ngỏ, đã chọn:
     · "range mới sinh hoặc lần phá mới thì thay": Birth của range khác XOÁ lần phá cũ (lb_* về rỗng); Merge không phải sinh mới nên giữ.
       SPEC không nói phá xong nhảy hẳn qua cạnh kia thì sao: không tính là lb_back (không đóng trong [bot, top]).
     · Khung M5: start → nến M1 đầu của nến M5; ref / lb_j → nến M1 cuối của nến M5; j, birth, lb_conf → avail.
     · Nến M5 cuối đoạn chưa đủ phút cuối (avail nằm ngoài đoạn / ngoài dữ liệu) không bao giờ biết được trong đoạn ⇒ không đưa vào engine.
     · Engine gốc (không sửa) lệch nhẹ giữa hai phía: nến vừa là đỉnh vừa là đáy luôn được xếp đáy trước khi đếm số lần đan xen, nên lật
       gương giá có thể ra vài range khác. Lớp trải ra nến M1 thì đối xứng (test lật gương).
     · id range đánh liên tục qua các đoạn (cộng dồn), nên khác id trong từng engine một hằng số.

B. ZONE — zones() đọc levels_C.pkl; zone_at(Z, P, S) gắn zone vào tín hiệu.
   KẾT LUẬN VỀ i_known / i_exp (đọc quantower-tpo-suite/research/vung_manh_m5_2026-12-15/gen_rc.py, hàm snapshot và gen_C):
     · mỗi nến M30 k chụp một ảnh zone, chỉ dùng nến M30 < k và giá MỞ của nến k (snapshot đặt o = h = l = c = Open, không lấy khối
       lượng của nến k). i_known = nến M1 ĐẦU của nến M30 k đầu tiên có zone ⇒ lúc nến M1 đó đóng thì zone đã biết: KHÔNG nhìn tương lai.
     · i_exp = nến M1 CUỐI của nến M30 cuối cùng còn zone. KE-HOACH-DO.md ghi "nến M1 cuối còn xét chạm (BAO GỒM)". Tại i ≤ i_exp, zone
       thuộc ảnh chụp đầu nến M30 đang chạy nên dùng được; nhưng bản thân SỐ i_exp là chuyện tương lai: không dùng (i_exp − i) làm biến.
     · Vì vậy "còn hạn" ở đây là i_known ≤ i_sig ≤ i_exp, KHÁC SPEC (i_sig < i_exp). Dấu "<" bỏ oan nến cuối, và biết "nến này là nến
       cuối" đòi hỏi ảnh chụp của nến M30 kế. exp_incl=False cho đúng dấu của SPEC.
     · f_life_m30, src_b cũng biết sau. label, f_side0, f_n, f_ncomp chốt ở ảnh ĐẦU TIÊN: không nhìn tương lai nhưng có thể đã cũ (chữ
       Hỗ trợ / Kháng cự trong label không đổi khi giá sang phía kia).
     · levels_C.pkl sinh không kèm delta theo giá, nên thiếu các zone lớp gần chỉ dựa vào delta level mà SessionZones có vẽ.
"""
import hashlib
import inspect
import os
import pickle
import sys

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, '..', 'engine'), os.path.join(HERE, '..', '..', 'quantower-range', 'research')):
    _p = os.path.abspath(_p)
    if _p not in sys.path:
        sys.path.append(_p)
import data              # noqa: E402
import range_proto as rp  # noqa: E402
import gio               # noqa: E402
import range_dep         # noqa: E402

W_BRK = 60               # số nến M1 giữ lần phá gần nhất sau nến xác nhận
TICK = 0.25
VER = 1                  # tăng khi đổi cách dựng, để bỏ bộ đệm cũ
RG_F, RG_I = ('top', 'bot', 'tol'), ('id', 'state', 'start', 'birth')
EV_COLS = ['j', 'kind', 'side', 'top', 'bot', 'start', 'ref', 'rid', 'seg', 'bar']


# ================================================================ A. range
def _bars(D, tf):
    if tf == 1:
        i = np.arange(D.n, dtype=np.int64)
        return dict(o=D.o, h=D.h, l=D.l, c=D.c, a=i, b=i, avail=i)
    return data.tfbars(D, tf)


def _build(D, tf, p):
    n, seg = D.n, np.asarray(D.seg)
    M = _bars(D, tf)
    a, b, av = M['a'], M['b'], M['avail']
    if (seg[a] != seg[b]).any():
        raise ValueError('nến khung lớn vắt qua hai đoạn dữ liệu')
    known = np.zeros(len(a), bool)
    k = av < n
    known[k] = seg[av[k]] == seg[a[k]]

    R = {'rg_' + q: np.full(n, np.nan) for q in RG_F}
    R.update({'rg_' + q: np.full(n, -1, np.int64) for q in RG_I})
    R['rg_busy'] = np.zeros(n, bool)
    evs, rgs, base = [], [], 0
    for g in np.unique(seg):
        m1 = np.flatnonzero(seg == g)
        if m1[-1] - m1[0] + 1 != len(m1):
            raise ValueError('đoạn dữ liệu không liền mạch')
        tb = np.flatnonzero(known & (seg[a] == g))               # các nến khung tf đưa vào engine
        e = rp.RangeEngine(p, TICK)
        m = len(tb)
        F, I, busy = np.full((m, 3), np.nan), np.full((m, 4), -1, np.int64), np.zeros(m, bool)
        dead, prev = {}, {}
        for x, y in enumerate(tb):
            e.feed(M['o'][y], M['h'][y], M['l'][y], M['c'][y])
            live = {r.id: r for r in e.live}
            for q in prev:
                if q not in live:
                    dead[q] = x
            for r in e.live:
                dead.pop(r.id, None)                              # Merge làm range đã Dead sống lại
            prev = live
            if live:
                r = live[max(live)]
                F[x] = r.top * TICK, r.bottom * TICK, r.tol * TICK
                I[x] = r.id + base, r.state, a[tb[r.start]], av[tb[r.birth]]
                busy[x] = any(z.state in (rp.ACTIVE, rp.PENDING) for z in e.live)
        q = np.searchsorted(av[tb], m1, side='right') - 1          # nến khung tf mới nhất đã biết tại từng nến M1
        ok = q >= 0
        for u, nm in enumerate(RG_F):
            R['rg_' + nm][m1[ok]] = F[q[ok], u]
        for u, nm in enumerate(RG_I):
            R['rg_' + nm][m1[ok]] = I[q[ok], u]
        R['rg_busy'][m1[ok]] = busy[q[ok]]
        for v in e.events:
            evs.append((av[tb[v.bar]], v.kind, v.side, v.top * TICK, v.bottom * TICK, a[tb[v.start]],
                        av[tb[v.bar]] if v.ref == v.bar else b[tb[v.ref]], v.rid + base, g, tb[v.bar]))
        for r in e.ranges:
            rgs.append(dict(rid=r.id + base, seg=int(g), start=a[tb[r.start]], birth=av[tb[r.birth]], top0=r.top0 * TICK,
                            bot0=r.bottom0 * TICK, tol=r.tol * TICK, mbr=r.mbr * TICK, top=r.top * TICK, bot=r.bottom * TICK,
                            state=r.state, last=b[tb[r.last_idx]], n_bar=r.last_idx - r.start + 1,
                            i_dead=av[tb[dead[r.id]]] if r.id in dead else -1, n_hunt=r.n_hunt, n_fail=r.n_fail, n_break=r.n_break,
                            exhausted=r.exhausted))
        base += len(e.ranges)
    ev = pd.DataFrame(evs, columns=EV_COLS)
    ev = ev.astype({q: np.int64 for q in ('j', 'side', 'start', 'ref', 'rid', 'seg', 'bar')})
    with np.errstate(invalid='ignore', divide='ignore'):
        R['rg_pos'] = (D.c - R['rg_bot']) / (R['rg_top'] - R['rg_bot'])
    R.update(_last_break(D.c, seg, ev))
    R['events'] = ev
    R['ranges'] = pd.DataFrame(rgs)
    return R


def _last_break(c, seg, ev, W=W_BRK):
    """Trải các lần BreakConfirmed ra nến M1. Birth và BreakConfirmed kế tiếp (theo thứ tự sự kiện) kết thúc lần phá đang giữ."""
    n = len(c)
    L = {k: np.full(n, -1, np.int64) for k in ('lb_id', 'lb_j', 'lb_conf')}
    L['lb_side'] = np.zeros(n, np.int64)
    L.update({k: np.full(n, np.nan) for k in ('lb_edge', 'lb_other')})
    L['lb_back'] = np.zeros(n, bool)
    E = ev[ev.kind.isin(('Birth', 'BreakConfirmed'))]
    E = list(E.itertuples(index=False))
    for x, v in enumerate(E):
        if v.kind == 'Birth':
            continue
        end = min(v.j + W + 1, n)
        if x + 1 < len(E):
            end = min(end, E[x + 1].j)
        s = slice(v.j, end)
        if end <= v.j:
            continue
        same = seg[s] == seg[v.j]
        if not same.all():
            end = v.j + int(np.argmin(same)); s = slice(v.j, end)
        L['lb_id'][s], L['lb_side'][s], L['lb_j'][s], L['lb_conf'][s] = v.rid, v.side, v.ref, v.j
        L['lb_edge'][s], L['lb_other'][s] = (v.top, v.bot) if v.side > 0 else (v.bot, v.top)
        ins = (c[s] >= v.bot) & (c[s] <= v.top)
        ins[0] = False                                             # chỉ xét các nến SAU nến xác nhận
        L['lb_back'][s] = np.maximum.accumulate(ins)
    return L


def _key(D, tf, p):
    h = hashlib.blake2b(digest_size=6)
    for x in (D.t, D.o, D.h, D.l, D.c, D.seg, D.sess):
        h.update(np.ascontiguousarray(x).tobytes())
    h.update(inspect.getsource(rp).encode('utf-8'))
    h.update(repr((VER, W_BRK, TICK, p.MbrLen, p.MaxLook, p.MinTolTicks)).encode())
    return 'scalp_vung_tf%d_%s_%s.pkl' % (tf, '-'.join(str(x) for x in p.key()), h.hexdigest())


def range_ctx(D, tf=1, p=None, cache=True):
    """Range trên khung tf phút (1 hoặc 5) trải ra nến M1 — xem docstring đầu file. Bộ đệm ở data.out_dir('NQ'); tên file mang khung,
    tham số và dấu vân tay của dữ liệu + mã nguồn engine, nên đổi một trong các thứ đó thì tự dựng lại."""
    p = p or rp.Params()
    return _dem(_key(D, tf, p), lambda: _build(D, tf, p), cache)


def _dem(ten, dung, cache):
    if not cache:
        return dung()
    f = os.path.join(data.out_dir('NQ'), ten)
    if os.path.exists(f):
        with open(f, 'rb') as fh:
            return pickle.load(fh)
    R = dung()
    tmp = '%s.%d.tmp' % (f, os.getpid())
    with open(tmp, 'wb') as fh:
        pickle.dump(R, fh, protocol=4)
    os.replace(tmp, f)
    return R


RANGE_M1 = 'dep'         # range M1 hiện hành: 'dep' = range_dep.py (từ 2026-12-29); 'cu' = Range Box gốc (các ảnh chụp r21, r23)


def range_m1(D, cache=True, p=None):
    """Range M1 dùng cho bối cảnh và trang review, cùng dạng kết quả với range_ctx(D, 1) (bảng ranges có abr thay mbr)."""
    if RANGE_M1 == 'cu':
        return range_ctx(D, 1, cache=cache)
    p = p or range_dep.Params()
    M = gio.moc_nen(D, tin=False)
    moc = M.bar.to_numpy(np.int64)
    h = hashlib.blake2b(digest_size=8)
    for x in (D.t, D.o, D.h, D.l, D.c, D.seg, D.sess, moc):
        h.update(np.ascontiguousarray(x).tobytes())
    h.update((inspect.getsource(range_dep) + inspect.getsource(_dep) + inspect.getsource(_last_break) + repr((W_BRK, p))).encode('utf-8'))
    return _dem('scalp_range_dep_%s.pkl' % h.hexdigest(), lambda: _dep(D, p, moc), cache)


def _dep(D, p, moc):
    F, I, evs, rgs = range_dep.run(D, p, moc)
    R = {'rg_' + q: F[:, u] for u, q in enumerate(RG_F)}
    R.update({'rg_' + q: I[:, u] for u, q in enumerate(RG_I)})
    R['rg_busy'] = np.isin(R['rg_state'], (range_dep.ACTIVE, range_dep.PENDING))
    ev = pd.DataFrame(evs, columns=EV_COLS).astype({q: np.int64 for q in ('j', 'side', 'start', 'ref', 'rid', 'seg', 'bar')})
    R['rg_pos'] = (D.c - R['rg_bot']) / (R['rg_top'] - R['rg_bot'])
    R.update(_last_break(D.c, np.asarray(D.seg), ev))
    return dict(R, events=ev, ranges=rgs)


# ================================================================ B. zone
ZONE_CU = os.path.join(data.CACHE_IN['NQ'], 'levels_C.pkl')                 # zone trước khi SessionZones đổi biên vùng (bản 5, bản 6 vòng 1 – 4)
ZONE = os.path.join(data.out_dir('NQ'), 'zone_2026-12-28.pkl')             # zone theo SessionZones hiện hành, dựng bằng dung_zone.py


def zones(path=None):
    """Bảng zone của SessionZones (mặc định: file ZONE), chỉ số dòng 0, 1, 2… = z_id."""
    path = ZONE if path is None else path
    if not os.path.exists(path):
        raise FileNotFoundError(f'chưa có {path}: chạy python dung_zone.py')
    Z = pd.read_pickle(path).reset_index(drop=True)
    if not ((Z.lo <= Z.hi) & (Z.i_known <= Z.i_exp)).all():
        raise ValueError('bảng zone hỏng: lo > hi hoặc i_known > i_exp')
    return Z


@njit(cache=True)
def _zone_at(h, l, c, zlo, zhi, zk, ze, side, k0, sig):
    n = len(side)
    pick, dist, pierce = np.full(n, -1, np.int64), np.full(n, np.nan), np.zeros(n, np.bool_)
    for x in range(n):
        i, s = sig[x], side[x]
        lo = l[k0[x]:i + 1].min(); hi = h[k0[x]:i + 1].max(); p = c[i]
        b0 = b1 = b2 = np.inf
        for z in range(len(zlo)):
            if not (zk[z] <= i <= ze[z]):
                continue
            if s > 0:
                if not (lo <= zhi[z] and p >= zlo[z]):
                    continue
                d = max(0.0, p - zhi[z])
            else:
                if not (hi >= zlo[z] and p <= zhi[z]):
                    continue
                d = max(0.0, zlo[z] - p)
            e = min(abs(p - zlo[z]), abs(p - zhi[z])); w = zhi[z] - zlo[z]
            if d < b0 or (d == b0 and (e < b1 or (e == b1 and w < b2))):
                b0, b1, b2 = d, e, w
                pick[x], dist[x] = z, d
                pierce[x] = lo < zlo[z] if s > 0 else hi > zhi[z]
    return pick, dist, pierce


def zone_at(Z, P, S, exp_incl=True):
    """Zone của từng tín hiệu. Z = zones() (hoặc bảng có lo, hi, i_known, i_exp, label, kind); P có 'h', 'l', 'c' theo nến M1;
    S có side (+1 buy, −1 sell), i_k0, i_sig (i_k0 ≤ i_sig). Trả DataFrame cùng index với S:
      z_id (chỉ số dòng của Z, −1 nếu không tại zone nào), z_lo, z_hi, z_label, z_kind, z_pierce, z_in, z_dist.

    Buy tại zone: low thấp nhất của cụm i_k0 .. i_sig ≤ hi VÀ c[i_sig] ≥ lo; sell đối xứng. Điều kiện này KHÔNG chặn giá đóng đã đi xa
    khỏi zone — nơi gọi tự lọc bằng z_dist. Zone chỉ cần đã biết tại i_sig, không đòi đã biết từ i_k0.
    Nhiều zone đạt: nhỏ nhất theo z_dist (zone đang chứa giá đóng được 0 nên luôn thắng zone nằm ngoài) → mép bất kỳ gần giá đóng nhất →
    zone hẹp hơn → dòng đứng trước. z_pierce: râu cụm vượt hẳn mép xa (chạm đúng mép không tính), rồi đóng trở lại."""
    side, k0, sig = (S[k].to_numpy(np.int64) for k in ('side', 'i_k0', 'i_sig'))
    h, l, c = (np.asarray(P[k], float) for k in ('h', 'l', 'c'))
    if len(S) and (not np.isin(side, (1, -1)).all() or (k0 > sig).any() or k0.min() < 0 or sig.max() >= len(c)):
        raise ValueError('tín hiệu hỏng: side phải là ±1 và 0 ≤ i_k0 ≤ i_sig < số nến')
    lo, hi = Z.lo.to_numpy(float), Z.hi.to_numpy(float)
    ze = Z.i_exp.to_numpy(np.int64) - (0 if exp_incl else 1)
    pick, dist, pierce = _zone_at(h, l, c, lo, hi, Z.i_known.to_numpy(np.int64), ze, side, k0, sig)
    ok = pick >= 0
    out = pd.DataFrame(dict(z_id=np.full(len(S), -1, np.int64), z_lo=np.nan, z_hi=np.nan, z_label='', z_kind='',
                            z_pierce=pierce, z_in=False, z_dist=dist), index=S.index)
    if ok.any():
        q = pick[ok]
        for k, v in (('z_id', Z.index.to_numpy()), ('z_lo', lo), ('z_hi', hi), ('z_label', Z.label.to_numpy(object)),
                     ('z_kind', Z.kind.to_numpy(object))):
            a = out[k].to_numpy(copy=True)
            a[ok] = v[q]
            out[k] = a
    out['z_in'] = ok & (dist == 0)
    return out
