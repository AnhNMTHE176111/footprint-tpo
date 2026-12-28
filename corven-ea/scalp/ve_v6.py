# -*- coding: utf-8 -*-
"""Dựng trang xem từng lệnh của bản 6 kèm cấu trúc thị trường, Range Box và zone — CHỈ NQ, CHỈ giai đoạn học (tới 16/10/2026).

    python ve_v6.py              # bảng v6.bang_review (tín hiệu + bối cảnh)  -> out/xem_lenh_v6.html
    python ve_v6.py --ban 5      # tín hiệu bản 5 (v5.py) + bối cảnh          -> out/xem_lenh_v6_ban5.html
    --out <file>                 # ghi ra chỗ khác

Dùng chung khuôn ve_sl.template.html. Các khoá của dữ liệu trang mà chỉ trang này có (khuôn thấy khoá thì mới bật tính năng):
  before, after   số nến trước / sau lệnh ở khung hình mặc định
  st   cấu trúc K = 3, chế độ P: sw [[nến đỉnh / đáy, nến xác nhận, +1 đỉnh / −1 đáy, chỉ số nhãn]], lb [nhãn], br [[nến phá, hướng, 1 BOS / 2 CHoCH,
       nến của mốc bị phá]], tr / so / wk [[nến đầu, nến cuối, giá trị]] = xu hướng / mốc bảo vệ / mốc sẽ bị phá tiếp
  rg   Range Box M1: [[bắt đầu, nến biết là range, nến cuối của hộp, phía phá cuối cùng (0 nếu chưa phá), nến cuối còn giữ cạnh bị phá,
       [[từ nến, cạnh trên, cạnh dưới], …]]]
  re   sự kiện range [[nến, 0 phá range / 1 phá thất bại / 2 quay lại range, phía, giá cạnh]]
  ot   1 = vẽ các lệnh khác trong khung hình
  wl, w   nhãn các dòng thông tin thêm và bảng chữ; r[21] = chỉ số trong w của từng dòng; r[22] = zone của lệnh (chỉ số trong z, −1 không có)
  tabcol  tên cột "mục" trong file CSV
Giá tính bằng tick (điểm × 4), nến tính từ nến đầu trang.

Mỗi bản có một hàm lenh_5 / lenh_6 lo phần: lấy lệnh, tên tín hiệu, ba dòng chữ (bên thất bại, bên thắng, stop-loss), các nến cần đánh dấu."""
import argparse, json, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import trap, v2, v5, bong, ve_sl, bc, cau_truc
from trap import data, BUF
import ctx   # noqa: E402
import rv
from r1_mo_sl import post_mortem

# bối cảnh chính theo thứ tự mục; hai mục cuối là tín hiệu bị loại
MUC = [('pha_range', 'Phá range rồi retest', 'range đã được xác nhận phá đúng phía lệnh (trong 60 nến M1), sau nến xác nhận phá giá quay về chạm lại cạnh đó rồi đóng cửa vẫn ở ngoài range'),
       ('xu_huong', 'Xu hướng — nhịp hồi', 'đã có ít nhất hai lần phá cấu trúc liên tiếp cùng phía lệnh, giá đang hồi mà chưa chạm mốc bảo vệ'),
       ('dao_chieu', 'Vừa đảo chiều — nhịp hồi đầu', 'vừa có CHoCH về phía lệnh, đây là nhịp hồi đầu tiên sau đó, giá chưa chạm mốc bảo vệ'),
       ('zone', 'Tại zone', 'cụm nến setup chạm zone hợp lưu hoặc xuyên qua rồi quay lại; không thuộc ba mục trên'),
       ('range', 'Không vào: đang trong range', 'có tín hiệu nhưng giá còn trong một range chưa bị phá, nên đứng ngoài'),
       ('khac', 'Không vào: không có bối cảnh', 'có tín hiệu nhưng không phá range, không có nhịp hồi thuận cấu trúc, không ở zone, nên đứng ngoài')]
CTX = [m[0] for m in MUC]
SL_INFO = 'có bóng trap thì sau bóng trap xa nhất, test lại chuỗi thì sau mép xa của chuỗi, còn lại thì sau râu xa nhất của cụm nến; đều cách 1 điểm'
FILTERS = ['Có bóng trap', 'Có phân kỳ CVD', 'Có kiệt sức', 'Có hấp thụ', 'Có test lại chuỗi', 'Thuận cấu trúc lớn', 'Ngược cấu trúc lớn',
           'Tại zone (kể cả khi bối cảnh chính khác)', 'Phá range thất bại', 'Từ hai bối cảnh trở lên']
WL = ['Bối cảnh', 'Cấu trúc', 'Range', 'Zone', 'Cấu trúc lớn']
EV = dict(BreakConfirmed=0, FailBreak=1, ReEntry=2)
q = lambda x: np.rint(np.asarray(x, float) * 4)
q1 = lambda x: round(float(x) * 4, 1)                    # cạnh range có thể lẻ hơn một tick
vn = lambda x, k=1: f'{x:,.{k}f}'.translate(str.maketrans(',.', '.,'))
gon = lambda x: f'{x:g}'.replace('.', ',')


_NGUON = {}


def nguon(D):
    """bc.Nguon(D) dựng một lần (giữ kèm D để id không bị dùng lại)."""
    if id(D) not in _NGUON:
        _NGUON[id(D)] = bc.Nguon(D)
    return _NGUON[id(D)]


# ---------------------------------------------------------------- lệnh của từng bản
class Nen:
    """Tìm nến M1 có cực trị trong một nến khung lớn."""

    def __init__(self, D, A):
        self.D, self.A = D, A

    def ext(self, a, b, sd):
        return a + int(np.argmax(self.D.h[a:b + 1] if sd < 0 else -self.D.l[a:b + 1]))

    def trong(self, i, tf, sd):
        a = max(i - tf + 1, self.A)
        while self.D.sess[a] != self.D.sess[i]:
            a += 1
        return self.ext(a, i, sd)


def lenh_5(D, m, A):
    """-> P, T (có mọi cột bối cảnh của bc.context), danh sách theo từng lệnh dict(kind, tf, tag, chu = [bên thất bại, bên thắng, stop-loss], e), ma trận bằng chứng (n × 5)."""
    P = v5.prep(D); T = v5.trades(D, v5.signals(D, P, m)).reset_index(drop=True); F = Nen(D, A)
    h = {k: v5.has(T, k) for k in v2.KINDS}
    out = []
    for x, w in enumerate(T.itertuples()):
        sd, j, kd, tf, ik = int(w.side), int(w.i_sig), int(w.kind), int(w.tf), int(w.i_key)
        key = int(w.k_TRAPB) if h['TRAPB'][x] else ik if tf == 1 or h['STKR'][x] and kd == v5.iK('STKR') else F.trong(ik, tf, sd)
        d1 = bool(h['DIV'][x]); d2 = bool(w.div2) and not d1
        p0 = F.trong(int(w.div_ref), int(w.div_tf), sd) if d1 and w.div_ref >= A else int(w.d2_ref) if d2 and w.d2_ref >= A else None
        mark = []
        if h['STKR'][x] and int(w.k_STKR) != key:
            mark.append([int(w.k_STKR), 'Nến test'])
        if h['TRAPB'][x] and int(w.k0_TRAPB) != key:
            mark.append([int(w.k0_TRAPB), 'Nến trap'])
        if d1 and h['TRAPB'][x]:
            mark.append([F.trong(int(w.k_DIV), int(w.div_tf), sd), 'Nến phân kỳ'])
        why = [v5.NAME[k].lower().replace('cvd', 'CVD') for k in v5.FAIL if h[k][x]]
        t2 = f'phân kỳ CVD (lực {"sell" if sd > 0 else "buy"} mạnh hơn mà giá không phá {"đáy" if sd > 0 else "đỉnh"} cũ)'
        out.append(dict(kind=kd, tf=tf, key=key, mark=mark, div=None if p0 is None else (p0, F.ext(max(min(int(w.i_k0), j), A), j, sd), None),
                        tag=v5.tags(w.kt) + (' + Phân kỳ CVD (lực mạnh hơn, giá không qua)' if d2 else ''),
                        chu=[', '.join(why + [t2] * d2), ben_thang(w), sl_text(P, w)]))
    ev = np.c_[h['TRAPB'], h['DIV'] | T.div2.values.astype(bool), h['EXH'], h['ABS'], h['STKR']]
    return P, pd.concat([T, bc.context(D, P, T, N=nguon(D))], axis=1), out, ev


def lenh_6(D, m, A):
    """Như lenh_5, nhưng tín hiệu + bối cảnh lấy NGUYÊN từ v6.bang_review(D, P, m) → (S, T): số thứ tự lệnh trên trang = số dòng của T + 1."""
    import v6
    if not hasattr(v6, 'bang_review'):
        sys.exit('v6.py chưa có hàm bang_review(D, P, m) nên chưa dựng được trang bản 6. Tạm xem bằng: python ve_v6.py --ban 5')
    P = v6.prep(D); T = v6.bang_review(D, P, m)[1].reset_index(drop=True)
    thieu = [k for k in ('ctx', 'hop_luu', 'z_id', 'brk_rt_sau', 'pb_depth') if k not in T]
    if thieu:
        sys.exit(f'Bảng lệnh của v6.bang_review thiếu cột bối cảnh: {thieu}')
    assert (np.diff(T.i_sig.values) >= 0).all(), 'bảng của v6.bang_review phải sắp theo i_sig'
    iK, out, ev = v6.iK, [], []
    for w in T.itertuples():
        sd, j = int(w.side), int(w.i_sig)
        kem = {k: bool(getattr(w, 'kem_' + c, False)) for k, c in (('DIV', 'div'), ('EXH', 'exh'), ('ABS', 'abs'))}
        d1, d2 = bool(w.is_div1), bool(w.is_div2)
        co = [(k, bool(ok) or kem.get(k, False), int(i), int(tf)) for k, ok, i, tf in
              (('TRAPB', w.is_trap, w.k_TRAPB, 1), ('DIV', d1 or d2, w.k_DIV, 1), ('EXH', w.is_exh, w.k_EXH, w.exh_tf), ('STKR', w.is_stk, w.k_STKR, w.stk_tf),
               ('ABS', w.is_abs, w.k_ABS, 1))]
        ev.append([ok for _, ok, _, _ in (co[0], co[1], co[2], co[4], co[3])])
        co = sorted([c for c in co if c[1]], key=lambda c: kem.get(c[0], False))      # bằng chứng tự ra lệnh đứng tên trước bằng chứng đi kèm
        kd, _, key, tf = co[0]
        mark = [[i, v2.KEY_LABEL[iK(k)]] for k, _, i, _ in co[1:] if i >= A]
        if w.is_trap:
            mark.insert(0, [int(w.k0_TRAPB), 'Nến trap'])
        chu = dict(TRAPB='bóng trap', DIV='phân kỳ CVD', EXH='kiệt sức', ABS=f'hấp thụ ({int(w.n_dot)} bóng {"sell" if sd > 0 else "buy"} bị vượt qua)')      # kiểu phân kỳ đã ghi ở tên tín hiệu
        why = [chu[k] + (' (đi kèm)' if kem.get(k) else '') for k, *_ in co if k != 'STKR']
        div = None
        if (d1 or d2 or kem['DIV']) and w.k_DIV >= A and w.d_ref >= A:
            div = (int(w.d_ref), int(w.k_DIV), [int(round(w.d_ref_cvd)), int(round(w.d_cvd))] if np.isfinite(w.d_cvd + w.d_ref_cvd) else None)
        out.append(dict(kind=iK(kd), tf=max(tf, 1), key=key if key >= A else j, mark=mark, div=div, tag=w.ten, chu=[', '.join(why), ben_thang(w), sl_text(P, w)]))
    return P, T, out, np.array(ev, bool)


def ben_thang(w):
    return ', '.join(t for c, t in v2.WIN_NAMES.items() if getattr(w, c))


def sl_text(P, w):
    """Stop-loss nằm sau cái gì (đọc lại từ kết quả); đặt khác râu cụm nến thì ghi thêm khoảng cách nếu đặt qua râu."""
    sd, j = int(w.side), int(w.i_sig)
    wick = (P['l'][j] if sd > 0 else P['h'][j]) - sd * BUF
    if w.sl_src == 'w':
        t = 'qua râu xa nhất của cụm nến setup'
    elif abs(w.sl - wick) < 1e-9:
        t = 'ngay sau râu nến xác nhận' + (' (nến trap đã bị thò râu qua)' if w.sl_src == 't' and w.und == 1 else '')
    else:
        t = 'ngay sau bóng trap xa nhất' if w.sl_src == 't' else 'ngay sau mép chuỗi mất cân bằng'
    return t + (f' — đặt qua râu thì cách {gon(abs(w.fill - w.slw))} điểm' if abs(w.slw - w.sl) > 1e-9 else '')


# ---------------------------------------------------------------- chữ bối cảnh
def bos_thu(B, n):
    """Tại từng nến: lần phá gần nhất là BOS thứ mấy kể từ CHoCH gần nhất (0 = chính CHoCH, −1 = chưa có lần phá).
    Khác n_brk của cau_truc: n_brk đếm cả CHoCH là 1."""
    k, y = 0, np.full(n, -1, np.int64)
    j = B.j.values
    for a, b, kind in zip(j, np.r_[j[1:], n], B.kind.values):
        k = 0 if kind == cau_truc.CHOCH else k + 1
        y[a:b] = k
    return y


def chu_boi_canh(w, thu, zten):
    """Năm chuỗi ứng với WL cho một lệnh (w: dòng của bc.context kèm side)."""
    c = bc.TEN[w.ctx] + ('' if w.ctx in bc.VAO else ' (không vào)')
    if w.tr == 0:
        s = 'chưa rõ hướng'
    else:
        s = ('uptrend' if w.tr > 0 else 'downtrend') + ', ' + ('vừa CHoCH' if thu == 0 else f'BOS thứ {thu}' + (' sau CHoCH' if w.n_brk > thu else '')) + ', '
        s += ('ngược phía lệnh' if w.counter else f'nhịp hồi sâu {round(100 * w.pb_depth)} %' if w.pb else
              'nhịp hồi đã chạm mốc bảo vệ' if w.pb_thung else 'chưa có nhịp hồi')
    r = []
    if w.in_rg:
        p = w.rg_pos if w.side > 0 else 1 - w.rg_pos      # về vị trí gốc: 0 % = cạnh dưới
        r.append('đang trong range' + ('' if not np.isfinite(p) else f' (vị trí {round(100 * p)} % tính từ cạnh dưới)' if 0 <= p <= 1 else
                                       f' (vừa đóng cửa {"trên cạnh trên" if p > 1 else "dưới cạnh dưới"}, chưa xác nhận phá)'))
    if w.brk_age >= 0:
        canh = 'cạnh trên' if w.lb_side > 0 else 'cạnh dưới'
        r.append(f'đã phá {canh} rồi quay lại trong range' if w.brk_fail or w.brk_fail_ng else
                 (f'vừa phá {canh} {w.brk_age} nến trước' if w.brk_age else f'phá {canh} ngay ở nến xác nhận') + (', đã chạm lại cạnh' if w.brk_rt_sau else ', cụm nến chỉ chạm cạnh trước lúc phá được xác nhận' if w.brk_rt else ', chưa chạm lại cạnh'))
    z = 'không ở zone nào'
    if w.at_zone:
        z = zten + ' (' + ('xuyên rồi quay lại' if w.z_pierce else 'trong zone' if w.z_in else f'cách {gon(w.z_dist)} điểm') + ')'
    return [c, s, '; '.join(r) or 'không có range', z, 'thuận' if w.big > 0 else 'ngược' if w.big < 0 else 'chưa rõ']


# ---------------------------------------------------------------- lớp vẽ
def doan(y, A):
    """Các đoạn [nến đầu, nến cuối, giá trị] mà y không đổi (bỏ NaN); nến tính từ đầu mảng y."""
    y = np.asarray(y, float)
    b = np.flatnonzero(np.r_[True, ~((y[1:] == y[:-1]) | (np.isnan(y[1:]) & np.isnan(y[:-1])))])
    return [[int(a), int(z), int(y[a])] for a, z in zip(b, np.r_[b[1:], len(y)] - 1) if np.isfinite(y[a])]


def lop_cau_truc(G, A, N):
    S, B = G['swings'], G['breaks']
    S, B = S[(S.bar >= A) & (S.i_conf < N)], B[(B.sw_bar >= A) & (B.j < N)]
    lb = ['', 'HH', 'HL', 'LH', 'LL', 'EQH', 'EQL']
    return dict(lb=lb, sw=np.c_[S.bar - A, S.i_conf - A, S.kind, [lb.index(x) for x in S.label]].astype(int).tolist(),
                br=np.c_[B.j - A, B.dir, B.kind, B.sw_bar - A].astype(int).tolist(),
                tr=doan(G['trend'][A:N], A), so=doan(q(G['strong'][A:N]), A), wk=doan(q(G['weak'][A:N]), A))


def lop_range(R, A, N):
    """Chỉ dùng mảng và sự kiện trước nến N. Bảng ranges chỉ lấy các cột chốt lúc sinh + nến cuối của hộp (cắt ở N − 1)."""
    E = R['events']; E = E[E.j < N]
    Q = R['ranges']; Q = Q[(Q.birth < N) & (Q['last'] >= A)]
    by_ev = dict(tuple(E.groupby('rid'))); idx = pd.Series(np.arange(A, N)).groupby(R['rg_id'][A:N]).agg(['min', 'max'])
    giu = pd.Series(np.arange(A, N)).groupby(R['lb_id'][A:N]).max()
    rg = []
    for w in Q.itertuples():
        end = min(int(w.last), N - 1); e = by_ev[w.rid]
        pt = {int(v.j): (v.top, v.bot) for v in e.itertuples()}
        if w.rid in idx.index:                                    # các nến mà range này là range mới nhất: cạnh chính xác từng nến
            a, z = idx.loc[w.rid]
            for j in range(a, min(z, end) + 1):
                if R['rg_id'][j] == w.rid:
                    pt[j] = (R['rg_top'][j], R['rg_bot'][j])
        seg = [[int(max(w.start - A, 0)), q1(w.top0), q1(w.bot0)]]
        for j in sorted(pt):
            t, b = q1(pt[j][0]), q1(pt[j][1])
            if j <= end and [t, b] != seg[-1][1:]:
                seg.append([j - A, t, b])
        b = e[e.kind.isin(('BreakConfirmed', 'ReEntry'))]
        d = int(b.side.iloc[-1]) if len(b) and b.kind.iloc[-1] == 'BreakConfirmed' else 0
        rg.append([seg[0][0], int(w.birth) - A, max(end, int(w.birth)) - A, d, int(giu.get(w.rid, end)) - A if d else 0, seg])
    X = E[E.kind.isin(EV) & (E.j >= A)]
    return rg, [[int(j) - A, EV[k], int(s), q1(t if s > 0 else b)] for j, k, s, t, b in zip(X.j, X.kind, X.side, X.top, X.bot)]


def muc_info(D, T, kb, ses):
    B, out = types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses)), []
    for j, (_, t, mo_ta) in enumerate(MUC):
        a = [['Bối cảnh', mo_ta], ['SL', SL_INFO]]
        if (kb == j).any():
            r = rv.line(B, T[kb == j], t)
            a.append(['Số đo', f'{vn(r["n"], 0)} lệnh · {vn(r["per_day"])} lệnh/ngày · SL trung vị {gon(r["sl_tv"])} điểm · '
                               f'thắng {vn(100 * r["wr_lo"])} % (hoà vốn {vn(100 * r["hoa_von"])} %)'])
        out.append(dict(t=t, a=a))
    return out


# ---------------------------------------------------------------- dựng trang
def build(ban=6, D=None):
    """-> (dữ liệu trang, T)."""
    D = data.load('NQ') if D is None else D
    C, Bg = ctx.load('NQ'), bong.load(D)
    m = data.split_mask(D, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến A .. N − 1
    P, T, L, ev = (lenh_5 if ban == 5 else lenh_6)(D, m, A)
    G = nguon(D); st = G.st(3.0, 'P'); assert T.columns.is_unique
    Pm = post_mortem(D, T)
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64).tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    out = ve_sl.base(D, C, N, dd, bt, A)
    Z = G.Z; zi = Z.index[(Z.i_known < N) & (Z.i_exp > A)]; zt = {int(z): x for x, z in enumerate(zi)}      # cùng phép lọc với ve_sl.base
    assert len(zi) == len(out['z'])
    thu = bos_thu(st['breaks'], D.n)
    kb = np.array([CTX.index(x) for x in T.ctx])
    co = np.c_[ev, T.big > 0, T.big < 0, T.at_zone, T.brk_fail, T.hop_luu >= 2].astype(np.int64)
    flag = co @ (1 << np.arange(co.shape[1]))
    n0 = lambda v: 0 if pd.isna(v) else int(v)
    bang, tr = {}, []
    for x, (w, p, b) in enumerate(zip(T.itertuples(), Pm.itertuples(), L)):
        sd, j, res = int(w.side), int(w.i_sig), int(w.res_p)
        lab = ('M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        dv = b['div']
        e = [None if dv is None else dv[0] - A, (j if dv is None else dv[1]) - A, b['key'] - A, None]
        e += [int(q(w.zlo)), int(q(w.zhi)), max(int(w.z_ref) - A, 0)] if ev[x, 4] else [None] * 3
        mark, da = [], {b['key'], j}                             # mỗi nến chỉ đánh dấu một lần
        for i, t in b['mark']:
            if i not in da:
                da.add(i); mark.append([i - A, t])
        e += [mark] + ([dv[2]] if dv and dv[2] else [])
        z = zt.get(int(w.z_id), -1)
        chu = chu_boi_canh(w, int(thu[j]), out['z'][z][4] if z >= 0 else '')
        tr.append([j - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), b['kind'], b['tf'], n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, int(flag[x]), b['tag'], b['chu'], int(kb[x]),
                   [bang.setdefault(t, len(bang)) for t in chu], z])
    rg, re = lop_range(G.rg(1), A, N)
    out.update(tr=tr, mode='trap', K=list(v2.NAMES), KL=list(v2.KEY_LABEL), hide0=1, before=90, after=40, st=lop_cau_truc(st, A, N), rg=rg, re=re, ot=1,
               wl=WL, w=list(bang), tabcol='boi_canh', fo=[[1 << i, t] for i, t in enumerate(FILTERS)], tabs=muc_info(D, T, kb, np.unique(D.sess[m])),
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               title='Bản 6: vào lệnh theo cấu trúc, range và zone — NQ, giai đoạn học', key='nq-v6-review', exp='nhan-xet-lenh-v6.csv', png='lenh-v6')
    if ban == 5:                                                 # số thứ tự lệnh khác bản 6 nên không dùng chung chỗ lưu nhận xét
        out.update(title='Tín hiệu bản 5 kèm bối cảnh — NQ, giai đoạn học', key='nq-v6-ban5-review', exp='nhan-xet-lenh-v6-ban5.csv', png='lenh-v6-ban5')
    return out, T


def main():
    a = argparse.ArgumentParser(description='Trang xem lệnh kèm cấu trúc, range, zone (NQ, giai đoạn học)')
    a.add_argument('--ban', type=int, choices=(5, 6), default=6); a.add_argument('--out')
    a = a.parse_args()
    out, T = build(a.ban)
    path = a.out or os.path.join(HERE, 'out', 'xem_lenh_v6.html' if a.ban == 6 else 'xem_lenh_v6_ban5.html')
    html = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))
    print(f'{len(out["tr"])} lệnh, {out["n"]} nến -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    kb, fl = np.array([r[20] for r in out['tr']]), np.array([r[17] for r in out['tr']])
    for j, t in enumerate(out['tabs']):
        print(f'  {j + 1}. {t["t"]}: {(kb == j).sum()} lệnh')
    for b, t in out['fo']:
        print(f'  lọc "{t}": {((fl & b) > 0).sum()} lệnh')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
