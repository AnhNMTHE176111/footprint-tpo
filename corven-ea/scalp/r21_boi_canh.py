# -*- coding: utf-8 -*-
"""Vòng 21 — bối cảnh (bc.py: cấu trúc thị trường, range, zone) có tách được lệnh tốt khỏi lệnh xấu không. CHỈ giai đoạn học.
    python r21_boi_canh.py              # trên lệnh bản 5 → out/boi_canh_ban5.txt
    python r21_boi_canh.py --ban 6      # trên tín hiệu bản 6 (v6.signals6) → out/boi_canh_ban6.txt
    --out <file>                        # ghi chỗ khác

ĐỐI CHỨNG của một bối cảnh = "nến xác nhận bất kỳ" (đạt v2._cf phía s, tức thân + delta thuận, đóng trong 40 % biên độ phía thuận) rơi vào
đúng bối cảnh đó, không cần bằng chứng một bên thất bại hay thắng nào; stop-loss qua râu xa nhất của 2 nến cuối thêm 1 điểm, cùng đích, phí,
cách chấm. Bối cảnh của nó tính bằng bc.context với i_k0 = i_sig − 1 (hai nến phải cùng phiên). Mỗi bối cảnh có hai câu hỏi riêng: lệnh
thật trong bối cảnh có hơn đối chứng trong bối cảnh (setup có thêm gì), và đối chứng trong bối cảnh có hơn đối chứng chung (bối cảnh có
thêm gì). Khoảng 90 % của mức chênh: bốc lại theo phiên, hai bên cùng một lần bốc.

Không tham số nào được chọn theo kết quả ở đây; các mốc chia khoảng đặt trước khi chấm."""
import argparse, os, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import trap, v2, v5, rv, bc, vung
from r19_ban5 import base, L, ny_min
pd.set_option('display.width', 330); pd.set_option('display.max_rows', 600); pd.set_option('display.max_colwidth', 100)
HERE = os.path.dirname(os.path.abspath(__file__))
KB = ['bóng trap', 'bóng trap + phân kỳ CVD / kiệt sức', 'bóng trap + test lại chuỗi', 'test lại chuỗi', 'phân kỳ CVD', 'kiệt sức']
INF = np.inf


def nhom(T, ban):
    """(có bóng trap, mục kịch bản) của từng lệnh. Bản 6 dùng các cờ is_* với cùng thứ tự ưu tiên; mục 6 = chỉ có hấp thụ (bản 5 không có)."""
    if ban == 5:
        from ve_v5 import kich_ban
        return v5.has(T, 'TRAPB'), kich_ban(T), KB
    f = lambda *ks: np.any([T[k].to_numpy(bool) for k in ks], axis=0)
    t, z, d, e, a = f('is_trap'), f('is_stk'), f('is_div1', 'is_div2'), f('is_exh'), f('is_abs')
    return t, np.select([t & z, t & (d | e), t, z, d, e, a], [2, 1, 0, 3, 4, 5, 6], -1), KB + ['hấp thụ theo bóng']


def lay_lenh(B, ban):
    if ban == 5:
        return v5.trades(B.D, v5.signals(B.D, B.P, B.m))
    import v6
    return v6.trades6(B.D, v6.signals6(B.D, v6.prep(B.D), B.m))


def ghep(D, P, T, N, **kw):
    X = bc.context(D, P, T, N=N, **kw)
    return pd.concat([T.drop(columns=[k for k in X.columns if k in T.columns]), X], axis=1)


def doi_chung(B):
    """Mọi nến xác nhận bất kỳ của giai đoạn học, đã chấm."""
    P, D = B.P, B.D
    o, h, l, c, dl = (P[k] for k in ('o', 'h', 'l', 'c', 'dl'))
    ix = np.flatnonzero(B.m); ix = ix[ix > 0]; ix = ix[D.sess[ix - 1] == D.sess[ix]]
    out = []
    for s in (1, -1):
        j = np.array([i for i in ix if v2._cf(o, h, l, c, dl, i, s, v2.CLV, True)], np.int64)
        sl = np.minimum(l[j], l[j - 1]) - trap.BUF if s > 0 else np.maximum(h[j], h[j - 1]) + trap.BUF
        out.append(pd.DataFrame(dict(side=s, i_k0=j - 1, i_sig=j, sl=sl)))
    return trap.score(D, pd.concat(out), rr=v2.RR, max_bars=v2.MAX_BARS, one=False)


def boot2(D, A, C, k=2000, seed=7):
    """Khoảng 90 % của (tỉ lệ thắng A − tỉ lệ thắng C), bốc lại nguyên phiên, hai bên cùng một lần bốc."""
    if len(A) < 20 or len(C) < 20:
        return np.nan, np.nan
    sa, sc = D.sess[A.i_sig.values], D.sess[C.i_sig.values]
    u = np.union1d(sa, sc)
    f = lambda T, s: np.c_[np.bincount(np.searchsorted(u, s), T.res_p.values == 1, len(u)), np.bincount(np.searchsorted(u, s), minlength=len(u))]
    a, c = f(A, sa), f(C, sc)
    ix = np.random.default_rng(seed).integers(0, len(u), (k, len(u)))
    r = lambda g: g[ix, 0].sum(1) / np.maximum(g[ix, 1].sum(1), 1)
    return tuple(np.percentile(r(a) - r(c), [5, 95]))


def khoang(T, col, moc, ten=None):
    """[(tên, mặt nạ)] theo các khoảng (a, b] của một cột số."""
    x = T[col].to_numpy(float)
    return [(f'{ten or col} ≤ {b:g}' if a == -INF else f'{ten or col} > {a:g}' if b == INF else f'{ten or col} {a:g} – {b:g}', (x > a) & (x <= b))
            for a, b in zip(moc[:-1], moc[1:])]


def do(B, T, C, ban=5):
    """Mọi bảng, trên bảng lệnh T (đã ghép bối cảnh) và đối chứng C (đã ghép bối cảnh). -> (văn bản, mọi dòng đã đo)."""
    out, rows_all = [], []

    def bang(tieu_de, ds, ghi=''):
        """ds: [(tên, bảng lệnh)] → một bảng; thêm cột 'dat': vượt hoà vốn ở nửa đầu / nửa sau / cận dưới 90 % của R > 0."""
        rows = []
        for nm, t in ds:
            r = L(B, t, nm)
            if len(t):
                h1 = B.D.sess[t.i_sig.values] <= B.mid
                hv = ((1 + trap.COST / t.s) / (1 + v2.RR)).values
                w = t.res_p.values == 1
                ok = [bool(k.any() and w[k].mean() > hv[k].mean()) for k in (h1, ~h1)] + [bool(rv.boot(B.D, t)[0] > 0)]
                r['dat'] = ''.join('x' if k else '.' for k in ok)
                rows_all.append(dict(r, nhom=nm.strip(), bang=tieu_de.split('.')[0]))
            rows.append(r)
        out.append('\n' + tieu_de + (('\n' + ghi) if ghi else '')); out.append(rv.table(rows).replace('NaN', '   '))

    trap_, kb, KBS = nhom(T, ban)
    vao, ngoai = T.ctx.isin(bc.VAO).to_numpy(), ~T.in_rg.to_numpy()
    s = T.side.to_numpy()
    TEN = bc.TEN

    # ---------------- 1. theo bối cảnh chính
    ds = [(f'MỌI LỆNH bản {ban}', T), (f'bản {ban} lọc theo bối cảnh (bốn loại được vào)', T[vao]), ('    phần bị lọc bỏ (đang trong range + không có bối cảnh)', T[~vao])]
    ds += [(f'{TEN[k]}{"" if k in bc.VAO else "  [không vào]"}', T[T.ctx.values == k]) for k in bc.UU_TIEN]
    bang('1. THEO BỐI CẢNH CHÍNH (mỗi lệnh đúng một bối cảnh)', ds)

    # ---------------- 2. đối chứng
    rows = []
    cv = C.ctx.isin(bc.VAO).to_numpy()
    nh = [('mọi nến', np.ones(len(T), bool), np.ones(len(C), bool)), ('bốn loại được vào', vao, cv)]
    nh += [(TEN[k], T.ctx.values == k, C.ctx.values == k) for k in bc.UU_TIEN]
    pc = lambda a, b: '%+.1f..%+.1f' % (100 * a, 100 * b)
    wr = lambda t: (t.res_p.values == 1).mean() if len(t) else np.nan
    for nm, a, b in nh:
        A, K = T[a], C[b]
        rc = L(B, K, nm)
        rows.append(dict(boi_canh=nm, n_lenh=len(A), thang_lenh=wr(A), n_dc=len(K), sl_tv_dc=rc['sl_tv'], thang_dc=wr(K), hoa_von_dc=rc['hoa_von'],
                         R_dc=rc['R_lo'], nua_dau_dc=rc['nua_dau'], nua_sau_dc=rc['nua_sau'], R_90_dc=rc['R_90'],
                         lenh_tru_dc=100 * (wr(A) - wr(K)), kh90_1=pc(*boot2(B.D, A, K)), dc_tru_dc_ngoai=100 * (wr(K) - wr(C[~b])) if (~b).any() else np.nan,
                         kh90_2=pc(*boot2(B.D, K, C[~b])) if (~b).any() else '',
                         lenh_tru_lenh_ngoai=100 * (wr(A) - wr(T[~a])) if (~a).any() else np.nan, kh90_3=pc(*boot2(B.D, A, T[~a])) if (~a).any() else ''))
    out += ['\n2. ĐỐI CHỨNG: "nến xác nhận bất kỳ" trong cùng bối cảnh (đuôi _dc). lenh_tru_dc = thắng của lệnh thật trừ thắng của đối chứng, điểm phần '
            'trăm, kèm khoảng 90 %;\n   dc_tru_dc_ngoai = thắng của đối chứng trong bối cảnh trừ thắng của đối chứng NGOÀI bối cảnh đó; lenh_tru_lenh_ngoai = cùng phép trừ cho lệnh thật.', rv.table(rows).replace('NaN', '   ')]
    rows = []
    for k, t in (('brk_rt', 'phá range rồi retest'), ('brk_rt5', 'phá range M5 rồi retest'), ('brk_fail', 'phá thuận phía lệnh đã thất bại'), ('ctx_trend', 'xu hướng — nhịp hồi'),
                 ('ctx_rev', 'vừa đảo chiều — nhịp hồi đầu'), ('no_pb', 'thuận cấu trúc, chưa có nhịp hồi'), ('counter', 'ngược cấu trúc'), ('at_zone', 'tại zone'), ('in_rg', 'đang trong range'), ('in_rg5', 'đang trong range M5')):
        A, K, K0 = T[T[k].values], C[C[k].values], C[~C[k].values]
        rows.append(dict(co=f'{k}: {t}', n_lenh=len(A), thang_lenh=wr(A), n_dc=len(K), thang_dc=wr(K), lenh_tru_dc=100 * (wr(A) - wr(K)), kh90_1=pc(*boot2(B.D, A, K)),
                         dc_tru_dc_ngoai=100 * (wr(K) - wr(K0)), kh90_2=pc(*boot2(B.D, K, K0)),
                         lenh_tru_lenh_ngoai=100 * (wr(A) - wr(T[~T[k].values])), kh90_3=pc(*boot2(B.D, A, T[~T[k].values]))))
    out += ['Cùng phép so cho từng cờ không loại trừ:', rv.table(rows)]

    # ---------------- 3. bối cảnh × bóng trap × kịch bản
    ds = []
    for k in bc.UU_TIEN:
        q = T.ctx.values == k
        for tb in (True, False):
            ds.append((f'{TEN[k]} · {"CÓ" if tb else "KHÔNG"} bóng trap', T[q & (trap_ == tb)]))
            ds += [(f'        {TEN[k]} · {KBS[i]}', T[q & (trap_ == tb) & (kb == i)]) for i in range(len(KBS)) if (i < 3) == tb]
    bang('3. BỐI CẢNH CHÍNH × BÓNG TRAP × KỊCH BẢN', ds)
    ds = []
    for nm, q in (('được vào', vao), ('không vào', ~vao)):
        ds += [(f'{nm} · {t} bóng trap', T[q & (trap_ == b)]) for t, b in (('có', True), ('không', False))]
        ds += [(f'        {nm} · {KBS[i]}', T[q & (kb == i)]) for i in range(len(KBS))]
    bang('3b. GỘP BỐN BỐI CẢNH ĐƯỢC VÀO / HAI NHÓM KHÔNG VÀO × KỊCH BẢN', ds)

    # ---------------- 4. từng cờ
    b_ = lambda k: T[k].to_numpy(bool)
    ds = [('in_rg: đang trong range M1', T[b_('in_rg')]), ('    không trong range M1', T[~b_('in_rg')]), ('in_rg5: đang trong range M5', T[b_('in_rg5')]),
          ('    không trong range M5', T[~b_('in_rg5')]), ('    không trong range nào (M1 lẫn M5)', T[~b_('in_rg') & ~b_('in_rg5')]),
          ('brk_rt: phá range M1 rồi retest', T[b_('brk_rt')]), ('    cú chạm lại nằm sau nến xác nhận phá (brk_rt_sau)', T[b_('brk_rt_sau')]),
          ('    chỉ chạm trước / tại nến xác nhận phá', T[b_('brk_rt') & ~b_('brk_rt_sau')]), ('brk_fail: phá M1 thuận phía lệnh, đã đóng trở vào', T[b_('brk_fail')]),
          ('    phá M1 NGƯỢC phía lệnh, đã đóng trở vào', T[b_('brk_fail_ng')]), ('brk_rt5: phá range M5 rồi retest', T[b_('brk_rt5')]),
          ('brk_fail5: phá M5 thuận phía lệnh, đã đóng trở vào', T[b_('brk_fail5')]), ('tr thuận phía lệnh', T[T.tr.values == s]),
          ('ctx_trend: xu hướng — nhịp hồi', T[b_('ctx_trend')]), ('ctx_rev: vừa đảo chiều — nhịp hồi đầu', T[b_('ctx_rev')]),
          ('no_pb: thuận cấu trúc, chưa có nhịp hồi', T[b_('no_pb')]), ('pb_thung: nhịp hồi đã thò râu qua mốc bảo vệ', T[b_('pb_thung')]),
          ('counter: ngược cấu trúc', T[b_('counter')]), ('at_zone: tại zone', T[b_('at_zone')]), ('    tại zone, không trong range', T[b_('at_zone') & ngoai]),
          ('    tại zone trong lúc đang trong range  [không vào]', T[b_('at_zone') & ~ngoai]), ('    không tại zone', T[~b_('at_zone')]),
          ('big: cấu trúc lớn (K = 6) thuận', T[T.big.values == 1]), ('big: ngược', T[T.big.values == -1]), ('big: chưa rõ', T[T.big.values == 0]),
          ('hop_luu = 0', T[T.hop_luu.values == 0]), ('hop_luu = 1', T[T.hop_luu.values == 1]), ('hop_luu ≥ 2', T[T.hop_luu.values >= 2]),
          ('    hop_luu = 1, không trong range', T[(T.hop_luu.values == 1) & ngoai]), ('    hop_luu ≥ 2, không trong range', T[(T.hop_luu.values >= 2) & ngoai])]
    bang('4. THEO TỪNG CỜ (không loại trừ nhau; gồm cả lệnh đang trong range trừ khi ghi khác)', ds)

    # ---------------- 5. trong các nhóm
    def con(tieu_de, q, *cac):
        ds = [('cả nhóm', T[q])]
        for x in cac:
            ds += [(nm, T[q & np.asarray(m, bool)]) for nm, m in x]
        bang(tieu_de, ds)
    dep = khoang(T, 'pb_depth', [-INF, 0.25, 0.5, 0.75, INF])
    low = [('pb_low: cụm chứa đáy (đỉnh) của nhịp hồi', b_('pb_low')), ('không chứa', ~b_('pb_low'))]
    nb = [(f'n_brk = {k}', T.n_brk.values == k) for k in (1, 2, 3)] + [('n_brk ≥ 4', T.n_brk.values >= 4)]
    con('5a. NHỊP HỒI THUẬN CẤU TRÚC (pb), KHÔNG trong range', b_('pb') & ngoai, dep, low, nb)
    con('5b. NHỊP HỒI THUẬN CẤU TRÚC (pb), mọi lệnh kể cả đang trong range', b_('pb'), dep, low, nb)
    con('5c. ĐANG TRONG RANGE: vị trí theo hướng lệnh (0 = cạnh mà lệnh tựa vào: buy ở đáy range, sell ở đỉnh range)', b_('in_rg'),
        khoang(T, 'rg_pos', [-INF, 0.2, 0.4, 0.6, 0.8, INF]), [('range mới nhất đã phá, một range cũ còn sống', T.rg_pos.isna().values)])
    age = khoang(T, 'brk_age', [-INF, 2, 5, 10, 20, INF], 'brk_age (nến từ lúc xác nhận phá)')
    ext = khoang(T, 'brk_ext', [-INF, 0.5, 1, 2, INF], 'brk_ext (× chiều cao range)')
    con('5d. PHÁ RANGE RỒI RETEST (bối cảnh chính)', T.ctx.values == 'pha_range', age, ext)
    zz = [('z_pierce: đã xuyên zone rồi đóng trở lại', b_('z_pierce')), ('không xuyên', ~b_('z_pierce')), ('z_in: đóng cửa trong zone', b_('z_in')), ('đóng cửa ngoài zone', ~b_('z_in'))]
    dist = khoang(T, 'z_dist', [0, 5, 10, 20, INF], 'z_dist (điểm)')
    con('5e. TẠI ZONE, KHÔNG trong range', b_('at_zone') & ngoai, zz, dist)
    con('5f. TẠI ZONE, mọi lệnh kể cả đang trong range', b_('at_zone'), zz, dist)
    mn = ny_min(B, T) if 'mod_ny' in T else None
    ph = []
    if mn is not None:
        ph = [('phiên Á (18:00–03:00 New York)', (mn >= 1080) | (mn < 180)), ('phiên Âu (03:00–09:30)', (mn >= 180) & (mn < 570)), ('phiên Mỹ (09:30–17:00)', (mn >= 570) & (mn < 1020))]
    mo = pd.to_datetime(B.D.t[T.i_sig.values], unit='s').strftime('%m')
    th = [(f'tháng {k}', mo == k) for k in sorted(set(mo))]
    con('5g. LỆNH ĐƯỢC VÀO (lọc theo bối cảnh): phiên, phía, tháng', vao, ph, [('buy', s > 0), ('sell', s < 0)], th)
    con('5h. LỆNH KHÔNG VÀO: phiên, phía, tháng (để so)', ~vao, ph, [('buy', s > 0), ('sell', s < 0)], th)
    return out, rows_all, bang


def main(ban=5):
    B = base(); D, P = B.D, B.P
    vung.RANGE_M1 = 'cu'                                  # ảnh chụp cũ: range trước 29/12
    N = bc.Nguon(D, Z=vung.zones(vung.ZONE_CU))          # ảnh chụp cũ: zone trước 28/12
    T0, C0 = lay_lenh(B, ban), doi_chung(B)
    assert B.m[T0.i_sig.values].all() and B.m[C0.i_sig.values].all()          # chỉ giai đoạn học
    T, C = ghep(D, P, T0, N), ghep(D, P, C0, N)
    out = [f'BỐI CẢNH TRÊN LỆNH BẢN {ban}. NQ, giai đoạn học: {B.days} phiên. Cấu trúc giao dịch K = 3, chế độ mốc được bảo vệ; cấu trúc lớn K = 6; Range Box M1.',
           f'R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh. wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; '
           'thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           'Bản CHẶT: "phá range rồi retest" (bối cảnh chính, hợp lưu) chỉ tính khi giá chạm lại cạnh SAU nến xác nhận phá (cột brk_rt_sau); cột brk_rt = bản lỏng, chỉ để so.',
           'dat = ba dấu: thắng trên hoà vốn ở nửa đầu / ở nửa sau / cận dưới khoảng 90 % của R trên 0 (x = đạt).']
    o, rows, bang = do(B, T, C, ban)
    out += o
    n0 = len(o)
    # ---------------- 6. biến thể
    ds = []
    for nm, kw in (('K = 3, mốc bảo vệ (đang dùng)', {}), ('K = 2, mốc bảo vệ', dict(K_T=2)), ('K = 4, mốc bảo vệ', dict(K_T=4)), ('K = 3, mốc gần nhất (N)', dict(MODE_T='N'))):
        X = ghep(D, P, T0, N, **kw)
        ds += [(f'{t} · {nm}', X[X[k].values]) for k, t in (('ctx_trend', 'xu hướng — nhịp hồi'), ('ctx_rev', 'vừa đảo chiều — nhịp hồi đầu'), ('counter', 'ngược cấu trúc'))]
    for tf in (1, 5):
        X = ghep(D, P, T0, N, rg_tf=tf); q = X.ctx.isin(bc.VAO).values
        ds += [(f'lọc theo bối cảnh · Range Box M{tf}{" (đang dùng)" if tf == 1 else ""}', X[q]), (f'    phần bị lọc bỏ · Range Box M{tf}', X[~q])]
    bang('6. BIẾN THỂ — chỉ để xem, không chọn theo đây (ba cờ đầu gồm cả lệnh đang trong range)', ds)
    out += o[n0:]
    # ---------------- 7. tổng kết máy tính
    X = pd.DataFrame(rows)
    big = X[X.n >= 100]
    ok = X[X.dat == 'xxx']
    out += [f'\n7. TỔNG KẾT: đã đo {len(X)} dòng (nhiều dòng trùng / chồng lệnh nhau), {len(big)} dòng có ≥ 100 lệnh. Vượt hoà vốn ở CẢ HAI nửa: {(X.dat.str[:2] == "xx").sum()} dòng '
            f'(≥ 100 lệnh: {(big.dat.str[:2] == "xx").sum()}); cận dưới 90 % của R trên 0: {(X.dat.str[2] == "x").sum()}; đạt cả ba: {len(ok)}.',
            'Đo nhiều dòng như vậy thì chỉ do may rủi cũng có vài dòng đạt; không dòng nào ở đây là phát hiện đã kiểm.']
    q = X[X.dat.str[:2] == 'xx'].drop(columns=['per_day', 'thang_10000'])
    out.append(rv.table(q[['bang'] + [k for k in q.columns if k != 'bang']].to_dict('records')) if len(q) else '(không có)')
    return '\n'.join(out)


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--ban', type=int, default=5, choices=(5, 6)); a.add_argument('--out')
    a = a.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    txt = main(a.ban)
    print(txt)
    open(a.out or os.path.join(HERE, 'out', f'boi_canh_ban{a.ban}.txt'), 'w', encoding='utf-8').write(txt + '\n')
