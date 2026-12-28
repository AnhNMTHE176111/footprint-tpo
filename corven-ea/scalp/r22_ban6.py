# -*- coding: utf-8 -*-
"""Vòng 22 — đo BẢN 6 đã ghép: tín hiệu (v6.py) + bối cảnh (bc.py). CHỈ giai đoạn học. SPEC-BAN6.md mục 6.
    python r22_ban6.py            # ghi out/ban6_do.txt
Bảng lệnh = v6.bang_review(D, P, m): MỌI tín hiệu kèm bối cảnh, mỗi tín hiệu một lệnh; "bản 6" = các lệnh có ctx thuộc bc.VAO.
Số thứ tự lệnh = số dòng của bảng đó + 1 (trùng với trang review của ve_v6.py --ban 6).

HAI ĐỐI CHỨNG trong cùng bối cảnh, đều không cần bằng chứng một bên thất bại, stop-loss qua râu xa nhất của 2 nến cuối thêm 1 điểm:
  "nến xác nhận bất kỳ" = v2._cf (thân + delta thuận, đóng trong 40 % biên độ phía thuận);
  "nến cf6 bất kỳ"      = v6.cf6 (thân + delta thuận, râu ≤ 1/3, có bóng phe thắng chạm thân).
Từ vòng cải tiến 1 (mục 7 của SPEC): luật giờ cấm (gio.py) áp cho lệnh bản 6 VÀ hai đối chứng; lệnh bản 5 giữ nguyên cách chấm cũ (không luật giờ).
Năm giả thuyết H1 – H5 được ghi trong SPEC trước khi chạy file này; chỉ đo, không biến thành luật."""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import cau_truc, gio, trap, v2, v5, v6, rv, bc
import r21_boi_canh as rb
import r21_tin_hieu as rt
from r19_ban5 import L, ny_min
from r1_mo_sl import post_mortem, dedup
pd.set_option('display.width', 360); pd.set_option('display.max_rows', 600); pd.set_option('display.max_colwidth', 130)
HERE = os.path.dirname(os.path.abspath(__file__))
TEN, VAO, INF = bc.TEN, bc.VAO, np.inf
NHO = {k: '' for k in VAO} | dict(pha_ct='  [bối cảnh thứ năm]', range='  [không vào]', khac='  [không vào]')
TOI = (('ngay nến vào', 0, 0), ('nến kế', 1, 1), ('2 – 3 nến', 2, 3), ('4 – 10 nến', 4, 10), ('> 10 nến', 11, 10 ** 9))
NHAN = ('quét stop rồi đi tới đích cũ', 'đi ngược sâu rồi mới quay lại đích cũ', 'sai hướng', 'đi ngang quanh stop')
MFE = (('MFE < 0,5R', -INF, .5), ('0,5 – 1R', .5, 1), ('1 – 1,5R', 1, 1.5), ('≥ 1,5R', 1.5, INF))


def dong(B, T, nm):
    """Một dòng số đo + cột dat: thắng trên hoà vốn ở nửa đầu / nửa sau / cận dưới khoảng 90 % của R trên 0."""
    r = L(B, T, nm)
    if len(T):
        h1 = B.D.sess[T.i_sig.values] <= B.mid
        hv, w = ((1 + trap.COST / T.s) / (1 + v2.RR)).values, T.res_p.values == 1
        r['dat'] = ''.join('x' if k else '.' for k in [k.any() and w[k].mean() > hv[k].mean() for k in (h1, ~h1)] + [rv.boot(B.D, T)[0] > 0])
    return r


def doi_chung_cf6(B):
    """Mọi nến cf6 của giai đoạn học, đã chấm (cùng cách với rb.doi_chung)."""
    P, D = B.P, B.D
    out = []
    for s, ok in zip((1, -1), v6.cf6(P)):
        j = np.flatnonzero(ok & B.m); j = j[j > 0]; j = j[D.sess[j - 1] == D.sess[j]]
        sl = np.minimum(P['l'][j], P['l'][j - 1]) - trap.BUF if s > 0 else np.maximum(P['h'][j], P['h'][j - 1]) + trap.BUF
        out.append(pd.DataFrame(dict(side=s, i_k0=j - 1, i_sig=j, sl=sl)))
    return trap.score(D, pd.concat(out), rr=v2.RR, max_bars=v2.MAX_BARS, one=False)


def truoc_weak(T):
    """Đích (2 × stop-loss từ giá vào) chưa vượt weak — đỉnh / đáy cũ phía trước lệnh; NaN thì False."""
    dich = T.fill.values + T.side.values * v2.RR * T.s.values
    return np.where(np.isfinite(T.weak.values), T.side.values * (T.weak.values - dich) >= 0, False)


def mo_sl(T, M):
    """Phân loại lệnh thua của T (M = post_mortem(T)) → dict phần trăm theo số lệnh thua."""
    k = T.res_p.values == 2
    x, r, n = M.nhan.values[k], (T.mfe / T.s).values[k], max(int(k.sum()), 1)
    q = dict(lenh=len(T), thua=int(k.sum()), M1_khong_phan_xu=100 * (~T.sure.values[k].astype(bool)).sum() / n)
    q.update({t: 100 * (x == t).sum() / n for t in NHAN})
    q.update({t: 100 * ((r >= a) & (r < b)).sum() / n for t, a, b in MFE})
    return q


def toi_sl(T):
    """% lệnh thua theo số nến từ nến vào tới lúc chạm stop-loss."""
    k = T.res_p.values == 2
    d = (T.i_exit_p - T.i_fill).values[k]
    return dict(lenh=len(T), thua=int(k.sum()), **{nm: round(100 * ((d >= a) & (d <= b)).sum() / max(len(d), 1), 1) for nm, a, b in TOI})


def lan_pha(N, n):
    """Nến của lần BOS / CHoCH gần nhất tính tới từng nến (−1 = chưa có), cấu trúc giao dịch K = 3."""
    j = np.sort(N.st(3)['breaks'].j.values.astype(np.int64))
    q = np.searchsorted(j, np.arange(n), side='right') - 1
    return np.where(q >= 0, j[np.maximum(q, 0)], -1) if len(j) else np.full(n, -1)


def chon_40(B, T, M, seed=22):
    """Mỗi bối cảnh được vào: 5 lệnh thua 'quét stop rồi đi tới đích cũ' + 5 lệnh thua 'sai hướng', bốc ngẫu nhiên (seed cố định) trong các lệnh
    M1 phân xử được. -> bảng, chỉ số dòng của T là cột lenh_so − 1."""
    r, out = np.random.default_rng(seed), []
    for k in VAO:
        for t in (NHAN[0], NHAN[2]):
            ix = np.flatnonzero((T.ctx.values == k) & (T.res_p.values == 2) & T.sure.values.astype(bool) & (M.nhan.values == t))
            for i in np.sort(r.choice(ix, min(5, len(ix)), replace=False)):
                w = T.iloc[i]
                off = B.OFF if B.D.t[int(w.i_sig)] < B.ROLL else 0.
                out.append(dict(lenh_so=i + 1, boi_canh=TEN[k], loai_thua=t, nen_xac_nhan_gio_VN=pd.to_datetime(B.D.t[int(w.i_sig)] + 7 * 3600, unit='s').strftime('%d/%m %H:%M'),
                                lenh='buy' if w.side > 0 else 'sell', gia_vao=w.fill - off, stop_loss=w.sl - off, sl_diem=w.s, MFE_R=round(w.mfe / w.s, 2), bang_chung=w.ten))
    return pd.DataFrame(out)


def ca_kiem(B, B6):
    """Bảng ca kiểm 3.5: mbr_n × K_MICRO, chỉ đúng / sai hoặc có / không."""
    D, P = B.D, B.P
    B.day = B.m & (D.t >= rt.T0) & (D.t < rt.T0 + 31 * 3600)
    C, cf, q = v6.cands(D, P, B6), v6.cf6(P), []
    C0 = C[B.day[C.i_sig.values] & (C.kind.values != v6.iK('DIV'))]
    for n in (20, 30, 100):
        for k in (1.5, 2, 3):
            kw = dict(mbr_n=n, k_micro=k)
            r = rt.ca_kiem(B, C0, v6.div_state(P, **kw), v6.div_c(P, cf, **kw), base=B6, **kw)
            q.append({'mbr_n / K_MICRO': f'{n} / {k:g}' + (' ◄' if (n, k) == (v6.MBR_N, v6.K_MICRO) else ''), **r})
    return pd.DataFrame(q).set_index('mbr_n / K_MICRO').T


def main():
    B = rt.base(); D, P, m = B.D, B.P, B.m
    B.OFF, B.ROLL = float(D.meta['ROLL_OFFSET']), int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    N = bc.Nguon(D)
    S, T = v6.bang_review(D, P, m, N)
    T5 = rb.ghep(D, P, v5.trades(D, v5.signals(D, P, m)), N)
    C1, C2 = (rb.ghep(D, P, gio.ap(D, X, cost=trap.COST), N) for X in (rb.doi_chung(B), doi_chung_cf6(B)))
    for X in (T, T5, C1, C2):
        assert m[X.i_sig.values].all()                                    # chỉ giai đoạn học
    vao, tb = T.ctx.isin(VAO).to_numpy(), T.is_trap.to_numpy(bool)
    vao5 = T.ctx.isin(bc.VAO5).to_numpy(); ct = T.ctx.values == 'pha_ct'
    b_ = lambda k: T[k].to_numpy(bool)
    ALL = []

    def bang(td, ds, ghi=None):
        rows = [dong(B, t, nm) for nm, t in ds]
        ALL.extend(r for r in rows if r['n'])
        out.extend(['\n' + td] + ([ghi] if ghi else []) + [rv.table(rows).replace('NaN', '   ')])

    out = [f'BẢN 6 ĐÃ GHÉP BỐI CẢNH. NQ, giai đoạn học: {B.days} phiên. R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh (trừ dòng ghi khác).',
           'wr_lo = tỉ lệ thắng kịch bản xấu; hoa_von = mức thắng cần để hoà vốn; R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 % (bốc lại theo phiên); '
           'thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           f'Mặc định sau vòng 1: giờ cấm (15 phút sau mở cửa phiên 18:00 / 03:00 / 09:30 và giờ tin 08:30 / 10:00 New York; đóng lệnh trước mốc), đỉnh đáy nhỏ trung vị {v6.MBR_N} nến, zone phải '
           f'nằm sau lưng lệnh và không xa hơn stop-loss (vòng 3). {int((S.moc_cam != "").sum())} tín hiệu bị giờ cấm; {int(T.dong_som.sum())} lệnh bị đóng sớm (tính là không thắng, R dở dang).',
           'dat = ba dấu: thắng trên hoà vốn ở nửa đầu / ở nửa sau / cận dưới khoảng 90 % của R trên 0 (x = đạt).']

    # ------------------------------------------------ 0
    ds = [('BẢN 5 (không có luật giờ cấm)', T5), ('TÍN HIỆU BẢN 6, chưa lọc bối cảnh', T), ('    có bóng trap', T[tb]), ('    không bóng trap', T[~tb]),
          ('BẢN 6 (bốn bối cảnh được vào)', T[vao]), ('    có bóng trap', T[vao & tb]), ('    không bóng trap', T[vao & ~tb]),
          ('BẢN 6, một vị thế một lúc', T[vao][dedup(T[vao])]), ('BẢN 6 + bối cảnh thứ năm (vừa phá cấu trúc — chưa hồi)', T[vao5]), ('    có bóng trap', T[vao5 & tb]), ('    không bóng trap', T[vao5 & ~tb]),
          ('BẢN 6 + bối cảnh thứ năm, một vị thế một lúc', T[vao5][dedup(T[vao5])]), ('chỉ bối cảnh thứ năm', T[ct]),
          ('phần bị loại khỏi cả năm bối cảnh (đang trong range + không có bối cảnh)', T[~vao5]),
          ('    bản 6 nếu cho vào thêm lệnh trong range', T[vao | (T.ctx.values == 'range')]), ('    bản 6 nếu cho vào thêm lệnh không có bối cảnh', T[vao | (T.ctx.values == 'khac')]),
          ('    bốn bối cảnh như trước vòng 2 (tính cả lệnh tại zone nay sang bối cảnh thứ năm hoặc bị loại vì zone xa hơn stop-loss)', T[vao | (T.ctx.isin(['pha_ct', 'khac']).to_numpy() & b_('z_mid_ok'))])]
    ds += [(f'    bản 6 nếu bỏ "{TEN[k]}"', T[vao & (T.ctx.values != k)]) for k in VAO]
    bang(f'0. BẢN 5 → TÍN HIỆU BẢN 6 → BẢN 6 ({len(S)} tín hiệu, {len(T)} lệnh chấm được; {int(vao.sum())} lệnh thuộc bản 6)', ds)

    # ------------------------------------------------ 1
    ds = []
    for k in bc.UU_TIEN:
        q = T.ctx.values == k
        nm = TEN[k] + NHO[k]
        ds += [(nm, T[q]), ('    có bóng trap', T[q & tb]), ('    không bóng trap', T[q & ~tb]), ('    [đối chứng] nến cf6 bất kỳ', C2[C2.ctx.values == k]),
               ('    [đối chứng] nến xác nhận bất kỳ', C1[C1.ctx.values == k])]
    ds += [('CẢ BỐN BỐI CẢNH ĐƯỢC VÀO', T[vao]), ('    [đối chứng] nến cf6 bất kỳ', C2[C2.ctx.isin(VAO)]), ('    [đối chứng] nến xác nhận bất kỳ', C1[C1.ctx.isin(VAO)]),
           ('CẢ NĂM BỐI CẢNH', T[vao5]), ('    [đối chứng] nến cf6 bất kỳ', C2[C2.ctx.isin(bc.VAO5)]), ('    [đối chứng] nến xác nhận bất kỳ', C1[C1.ctx.isin(bc.VAO5)]),
           ('MỌI BỐI CẢNH', T), ('    [đối chứng] nến cf6 bất kỳ', C2), ('    [đối chứng] nến xác nhận bất kỳ', C1)]
    bang('1. THEO BỐI CẢNH CHÍNH × BÓNG TRAP, KÈM ĐỐI CHỨNG TRONG CÙNG BỐI CẢNH', ds)
    wr, pc = lambda t: (t.res_p.values == 1).mean() if len(t) else np.nan, lambda a, b: '%+.1f..%+.1f' % (100 * a, 100 * b)
    rows = []
    for nm, f in [(TEN[k], lambda X, k=k: X.ctx.values == k) for k in bc.UU_TIEN] + [('cả bốn bối cảnh được vào', lambda X: X.ctx.isin(VAO).values), ('cả năm bối cảnh', lambda X: X.ctx.isin(bc.VAO5).values), ('mọi bối cảnh', lambda X: np.ones(len(X), bool))]:
        A, E, F = T[f(T)], C2[f(C2)], C1[f(C1)]
        rows.append(dict(boi_canh=nm, n=len(A), tru_cf6=100 * (wr(A) - wr(E)), kh90_a=pc(*rb.boot2(D, A, E)), tru_xac_nhan=100 * (wr(A) - wr(F)), kh90_b=pc(*rb.boot2(D, A, F)),
                         tru_lenh_ngoai=100 * (wr(A) - wr(T[~f(T)])) if (~f(T)).any() else np.nan, kh90_c=pc(*rb.boot2(D, A, T[~f(T)])) if (~f(T)).any() else ''))
    out += ['\n1b. MỨC CHÊNH tỉ lệ thắng (điểm phần trăm, kèm khoảng 90 %): lệnh thật trừ nến cf6 bất kỳ / trừ nến xác nhận bất kỳ / trừ lệnh thật ngoài bối cảnh đó', rv.table(rows).replace('NaN', '   ')]

    # ------------------------------------------------ 2
    s, ngoai = T.side.to_numpy(), ~b_('in_rg')
    F2 = [('in_rg: đang trong range M1', b_('in_rg')), ('    không trong range M1', ngoai), ('in_rg5: đang trong range M5', b_('in_rg5')), ('brk_rt_sau: phá range M1 rồi chạm lại (bản chặt)', b_('brk_rt_sau')),
          ('    brk_rt: bản lỏng', b_('brk_rt')), ('brk_fail: phá thuận phía lệnh, đã đóng trở vào', b_('brk_fail')), ('    phá NGƯỢC phía lệnh, đã đóng trở vào', b_('brk_fail_ng')),
          ('ctx_trend: xu hướng — nhịp hồi', b_('ctx_trend')), ('ctx_rev: vừa đảo chiều — nhịp hồi đầu', b_('ctx_rev')), ('no_pb: thuận cấu trúc, chưa có nhịp hồi', b_('no_pb')),
          ('pb_thung: nhịp hồi đã thò râu qua mốc bảo vệ', b_('pb_thung')), ('counter: ngược cấu trúc', b_('counter')), ('at_zone: tại zone', b_('at_zone')),
          ('big: cấu trúc lớn (K = 6) thuận', T.big.values == 1), ('big: ngược', T.big.values == -1), ('hop_luu = 0', T.hop_luu.values == 0), ('hop_luu = 1', T.hop_luu.values == 1), ('hop_luu ≥ 2', T.hop_luu.values >= 2),
          ('nf = 1', T.nf.values == 1), ('nf ≥ 2 (gồm bằng chứng đi kèm)', T.nf.values >= 2), ('    nhờ có bằng chứng đi kèm mới ≥ 2', (T.nf.values >= 2) & (T.nf.values - T.nf_kem.values < 2)),
          ('kem_div: phân kỳ đi kèm', b_('kem_div')), ('kem_exh: kiệt sức đi kèm', b_('kem_exh')), ('kem_abs: hấp thụ đi kèm', b_('kem_abs'))]
    bang('2a. THEO TỪNG CỜ, trên MỌI TÍN HIỆU bản 6 (không loại trừ nhau)', [(nm, T[f]) for nm, f in F2])
    bang('2b. THEO TỪNG CỜ, trên LỆNH BẢN 6 (bốn bối cảnh được vào)', [(nm, T[f & vao]) for nm, f in F2[2:] if (f & vao).any()])

    # ------------------------------------------------ 3
    pb = b_('pb') & np.isin(T.ctx.values, ('xu_huong', 'dao_chieu'))
    dep = rb.khoang(T, 'pb_depth', [-INF, .25, .5, .75, INF])
    bang('3a. NHỊP HỒI (bối cảnh xu hướng + vừa đảo chiều)', [('cả nhóm', T[pb])] + [(nm, T[pb & f]) for nm, f in dep]
         + [('pb_low: cụm chứa đáy (đỉnh) của nhịp hồi', T[pb & b_('pb_low')]), ('không chứa', T[pb & ~b_('pb_low')])]
         + [(f'n_brk {t} (xu hướng)', T[f & (T.ctx.values == 'xu_huong')]) for t, f in (('= 2', T.n_brk.values == 2), ('= 3', T.n_brk.values == 3), ('≥ 4', T.n_brk.values >= 4))])
    rg = T.ctx.values == 'range'
    bang('3b. ĐANG TRONG RANGE [không vào]: vị trí theo hướng lệnh (0 = cạnh mà lệnh tựa vào: buy ở đáy range, sell ở đỉnh range)', [('cả nhóm', T[rg])]
         + [(nm, T[rg & f]) for nm, f in rb.khoang(T, 'rg_pos', [-INF, .2, .4, .6, .8, INF])] + [('range mới nhất đã phá, một range cũ còn sống', T[rg & T.rg_pos.isna().values])])
    z = b_('at_zone') & vao
    zz = [('z_pierce: đã xuyên zone rồi đóng trở lại', b_('z_pierce')), ('không xuyên', ~b_('z_pierce')), ('z_in: đóng cửa trong zone', b_('z_in')), ('đóng cửa ngoài zone', ~b_('z_in'))]
    bang('3c. TẠI ZONE, trong lệnh bản 6 (kể cả lệnh có bối cảnh chính khác)', [('cả nhóm', T[z])] + [(nm, T[z & f]) for nm, f in zz])
    mn = ny_min(B, T)
    ph = [(nm, ((mn >= a) & (mn < b)) if a < b else ((mn >= a) | (mn < b))) for nm, a, b in rt.SES]
    mo = pd.to_datetime(D.t[T.i_sig.values], unit='s').strftime('%m')
    bang('3d. LỆNH BẢN 6: phiên, phía, tháng', [(nm, T[vao & f]) for nm, f in ph + [('buy', s > 0), ('sell', s < 0)] + [(f'tháng {k}', mo == k) for k in sorted(set(mo))]])

    # ------------------------------------------------ 4
    n_do = len(ALL)
    GT = '4. GIẢ THUYẾT GHI TRƯỚC — chỉ đo, không phải luật'
    xd = np.isin(T.ctx.values, ('xu_huong', 'dao_chieu')); tw = truoc_weak(T); ov = T.ctx.values
    ds = [('đích TRƯỚC đỉnh / đáy cũ (weak)', T[xd & tw]), ('đích VƯỢT QUA đỉnh / đáy cũ', T[xd & ~tw])]
    for k in ('xu_huong', 'dao_chieu'):
        ds += [(f'    {TEN[k]}: đích trước', T[(ov == k) & tw]), (f'    {TEN[k]}: đích vượt qua', T[(ov == k) & ~tw])]
    C2x = C2[C2.ctx.isin(('xu_huong', 'dao_chieu'))]; cw = truoc_weak(C2x)
    ds += [('    [đối chứng] nến cf6 bất kỳ, đích trước', C2x[cw]), ('    [đối chứng] nến cf6 bất kỳ, đích vượt qua', C2x[~cw])]
    out.append('\n' + '=' * 60 + '\n' + GT)
    bang('H1 "đủ chỗ tới đích" (bối cảnh xu hướng + vừa đảo chiều)', ds)
    k5 = set(zip(T5.i_sig.values.tolist(), T5.side.values.tolist()))
    npb = b_('no_pb'); cu = np.array([k in k5 for k in zip(T.i_sig.values.tolist(), T.side.values.tolist())])
    bang('H2 "thuận cấu trúc, chưa có nhịp hồi" (no_pb), trên mọi tín hiệu bản 6', [('no_pb, bản 5 (nơi đã thấy)', T5[T5.no_pb.values]), ('no_pb, bản 6', T[npb]), ('    không trong range', T[npb & ngoai]),
         ('    đang trong range', T[npb & ~ngoai]), ('    có bóng trap', T[npb & tb]), ('    không bóng trap', T[npb & ~tb]), ('    lệnh KHÔNG có ở bản 5', T[npb & ~cu]), ('không no_pb', T[~npb]),
         ('    [đối chứng] nến cf6 bất kỳ, no_pb', C2[C2.no_pb.values]), ('    [đối chứng] nến xác nhận bất kỳ, no_pb', C1[C1.no_pb.values])],
         f'Trùng mẫu: {100 * cu[npb].mean():.0f} % số lệnh no_pb của bản 6 đã có ở bản 5 (cùng nến xác nhận, cùng phía) nên đây KHÔNG phải kiểm độc lập.')
    ria = lambda X: X.at_zone.values & (X.z_dist.values > 0) & (X.z_dist.values <= 5)      # đóng cửa NGOÀI zone, cách mép không quá 5 điểm
    az = b_('at_zone'); gan = az & (T.z_dist.values <= 5)
    bang('H3 "sát zone" (at_zone và z_dist ≤ 5 điểm), trên mọi tín hiệu bản 6', [('sát zone, bản 5 (nơi đã thấy, không trong range)', T5[T5.at_zone.values & (T5.z_dist.values <= 5) & ~T5.in_rg.values]), ('sát zone, bản 6', T[gan]),
         ('    không trong range (tức thuộc bản 6)', T[gan & ngoai]), ('    đang trong range', T[gan & ~ngoai]), ('tại zone nhưng z_dist > 5', T[az & ~gan]), ('    không trong range', T[az & ~gan & ngoai]),
         ('    [đối chứng] nến cf6 bất kỳ, sát zone', C2[C2.at_zone.values & (C2.z_dist.values <= 5)]),
         ('chỉ 0 < z_dist ≤ 5 (đóng cửa NGOÀI zone), cả lệnh trong range, bản 5', T5[ria(T5)]), ('    như trên, bản 6', T[ria(T)]), ('        không trong range', T[ria(T) & ngoai]),
         ('        đang trong range', T[ria(T) & ~ngoai]), ('    [đối chứng] như trên, nến cf6 bất kỳ', C2[ria(C2)])],
         'z_dist = 0 nghĩa là đóng cửa NẰM TRONG zone. Con số "38,6 %, 132 lệnh" trong SPEC là khoảng 0 < z_dist ≤ 5 (không tính lệnh đóng cửa trong zone) và GỒM CẢ lệnh đang trong range: xem năm dòng cuối. '
         f'Trùng mẫu với bản 5: {100 * cu[gan & ngoai].mean():.0f} % (nhóm không trong range).')
    bang('H4 phiên', [(f'{nm} · mọi tín hiệu', T[f]) for nm, f in ph] + [(f'{nm} · lệnh bản 6', T[f & vao]) for nm, f in ph])
    bang('H5 lệnh có bóng trap: từng bối cảnh so với ngoài bối cảnh', [('có bóng trap · bốn bối cảnh được vào', T[tb & vao]), ('có bóng trap · ngoài (trong range + vừa phá cấu trúc + không có bối cảnh)', T[tb & ~vao])]
         + [(f'    có bóng trap · {TEN[k]}', T[tb & (ov == k)]) for k in bc.UU_TIEN])
    a, c = T[tb & vao], T[tb & ~vao]
    out.append(f'Chênh trong trừ ngoài: {100 * (wr(a) - wr(c)):+.1f} điểm phần trăm, khoảng 90 % {pc(*rb.boot2(D, a, c))}.')

    # ------------------------------------------------ 5
    M, MC = post_mortem(D, T), post_mortem(D, C2)
    rows = []
    for nm, f in [(TEN[k], lambda X, k=k: X.ctx.values == k) for k in bc.UU_TIEN] + [('CẢ BỐN BỐI CẢNH ĐƯỢC VÀO', lambda X: X.ctx.isin(VAO).values)]:
        rows.append(dict(nhom=nm, **mo_sl(T[f(T)], M[f(T)]))); rows.append(dict(nhom='    [đối chứng] nến cf6 bất kỳ', **mo_sl(C2[f(C2)], MC[f(C2)])))
    for nm, f in (('bản 6 · có bóng trap', vao & tb), ('bản 6 · không bóng trap', vao & ~tb)):
        rows.append(dict(nhom=nm, **mo_sl(T[f], M[f])))
    out += ['\n' + '=' * 60 + '\n5. MỔ STOP-LOSS: lệnh thua của từng bối cảnh, % trên số lệnh thua. Xét 15 nến sau nến chạm stop-loss; MFE = khoảng đi thuận lớn nhất trước nến thoát.',
            'quét stop = đi quá stop-loss không quá 1 lần khoảng stop-loss rồi tới đích cũ; sai hướng = đi tiếp quá stop-loss ≥ 2 lần khoảng stop-loss; '
            'M1_khong_phan_xu = nến M1 chạm cả stop-loss lẫn đích, tính là thua.', pd.DataFrame(rows).round(1).to_string(index=False)]

    # ------------------------------------------------ 6
    X = chon_40(B, T, M)
    out += [f'\n6. {len(X)} LỆNH THUA ĐỂ SOI CHART (bốc ngẫu nhiên, seed cố định; lenh_so = số thứ tự trên trang review, bảng v6.bang_review; giá hiển thị trên chart)', X.to_string(index=False)]

    # ------------------------------------------------ 7
    G = ca_kiem(B, v6.base6(D, P, B.frames))
    out += ['\n7. TÁI HIỆN CA KIỂM 3.5 theo số nến lấy trung vị (mbr_n) × K_MICRO; ◄ = mặc định. Không kèm tỉ lệ thắng, không nhìn tỉ lệ thắng khi chọn.',
            'đúng* = cặp đỉnh này không phải phân kỳ với nhau, nhưng đỉnh đó lại phân kỳ với một đỉnh khác. pk = trạng thái phân kỳ "kiểu / đỉnh (đáy) trước", chưa xét bóng. '
            'có / không = có thành tín hiệu bản 6 không (đã đếm bằng chứng đi kèm).', G.to_string()]

    # ------------------------------------------------ 8
    lp = lan_pha(N, D.n); tuoi = T.i_sig.values - lp[T.i_sig.values]
    ds = [('cả nhóm', T[ct]), ('sau CHoCH', T[ct & (T.brk_kind.values == cau_truc.CHOCH)]), ('sau BOS', T[ct & (T.brk_kind.values == cau_truc.BOS)])]
    ds += [(f'{nm} nến từ lần phá tới nến xác nhận', T[ct & f]) for nm, f in (('≤ 10', tuoi <= 10), ('10 – 30', (tuoi > 10) & (tuoi <= 30)), ('> 30', tuoi > 30))]
    ds += [('có bóng trap', T[ct & tb]), ('không bóng trap', T[ct & ~tb]), ('đồng thời tại zone (trước vòng 2 thuộc "Tại zone")', T[ct & b_('z_mid_ok')]), ('không tại zone (trước vòng 2: không có bối cảnh)', T[ct & ~b_('z_mid_ok')])]
    ds += [(nm, T[ct & f]) for nm, f in ph + [('buy', s > 0), ('sell', s < 0)] + [(f'tháng {k}', mo == k) for k in sorted(set(mo))]]
    out.append('\n' + '=' * 60)
    bang('8. VỪA PHÁ CẤU TRÚC — CHƯA HỒI (pha_ct)', ds, 'Chỉ mô tả, KHÔNG chọn lát nào làm luật. Nhóm này được chọn ra sau khi đã in khoảng 500 dòng số đo trên cùng 65 phiên nên kết quả có thể do may; '
         'chỉ là giả thuyết tới khi chấm một lần trên dữ liệu chưa xem.')
    out.append(f'pha_ct trừ mọi lệnh còn lại: {100 * (wr(T[ct]) - wr(T[~ct])):+.1f} điểm phần trăm (90 % {pc(*rb.boot2(D, T[ct], T[~ct]))}). Bị đóng sớm vì giờ cấm: {int(T.dong_som.values[ct].sum())} lệnh.')
    K2 = C2.ctx.values == 'pha_ct'
    rows = [dict(nhom=nm, **mo_sl(t, x)) for nm, t, x in (('pha_ct', T[ct], M[ct]), ('    có bóng trap', T[ct & tb], M[ct & tb]), ('    không bóng trap', T[ct & ~tb], M[ct & ~tb]), ('    [đối chứng] nến cf6 bất kỳ', C2[K2], MC[K2]))]
    out += ['Mổ stop-loss (% trên số lệnh thua, định nghĩa như mục 5):', pd.DataFrame(rows).round(1).to_string(index=False)]
    rows = [dict(nhom=nm, **toi_sl(t)) for nm, t in (('pha_ct', T[ct]), ('    [đối chứng] nến cf6 bất kỳ', C2[K2]), ('bốn bối cảnh gốc', T[vao]))]
    out += ['Bao lâu thì chạm stop-loss (% trên số lệnh thua, đếm từ nến vào):', pd.DataFrame(rows).to_string(index=False)]
    out += ['\nSỐ LỆNH THEO ctx (bảng T của v6.bang_review): ' + ', '.join(f'{k} {int((T.ctx.values == k).sum())}' for k in bc.UU_TIEN)]

    A = pd.DataFrame(ALL); big = A[A.n >= 100]
    out += [f'\nTỔNG KẾT MÁY TÍNH: {len(A)} dòng có lệnh ở các mục 0 – 4 và 8 (nhiều dòng trùng / chồng nhau, gồm cả đối chứng; {len(A) - n_do} dòng ở mục 4 và 8). Vượt hoà vốn cả hai nửa: '
            f'{(A.dat.str[:2] == "xx").sum()} (≥ 100 lệnh: {(big.dat.str[:2] == "xx").sum()}); đạt cả ba dấu: {(A.dat == "xxx").sum()} (≥ 100 lệnh: {(big.dat == "xxx").sum()}).']
    q = A[A.dat.str[:2] == 'xx'].drop_duplicates(['n', 'wr_lo', 'R_lo'])
    out.append(rv.table(q.to_dict('records')) if len(q) else '(không có)')
    return '\n'.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    txt = main()
    print(txt)
    open(os.path.join(HERE, 'out', 'ban6_do.txt'), 'w', encoding='utf-8').write(txt + '\n')
