# -*- coding: utf-8 -*-
"""Vòng 23 — đo vòng cải tiến 1 của bản 6 (SPEC-BAN6.md mục 7.2). CHỈ giai đoạn học.
    python r23_vong1.py            # ghi out/ban6_vong1.txt
Ghim theo mặc định của vòng 1 (chưa có bối cảnh 'pha_ct' của mục 8, chưa đòi zone gần hơn stop-loss của mục 8.1; giờ cấm có đủ ba mốc mở cửa: gio.BA_MOC).
G0 tác dụng từng thay đổi · G1 thang đo bối cảnh · H2' no_pb · H6 tuổi nhịp hồi · H7 stop-loss so với biên độ · H8 vào bằng limit ·
G2 thời gian tới lúc chạm stop-loss · G3 danh sách soi chart. Tất cả chỉ ĐO, không tự thành luật; các mốc chia khoảng đặt trước khi chấm.

H8, chỗ SPEC chưa ghi, đã quyết: giá limit làm tròn về tick khó khớp hơn (buy xuống, sell lên); khớp khi giá đi QUA limit ít nhất 1 tick như
sim.py; nến mở cửa đã ở phía tốt hơn thì khớp ở giá mở; stop-loss và đích đo từ giá limit. Huỷ khi tới mốc giờ cấm."""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import bc, cau_truc, gio, rv, trap, v2, v6
import r21_boi_canh as rb
import r21_tin_hieu as rt
import r22_ban6 as r22
from r1_mo_sl import post_mortem
from r22_ban6 import lan_pha, toi_sl
pd.set_option('display.width', 360); pd.set_option('display.max_rows', 600); pd.set_option('display.max_colwidth', 130)
HERE = os.path.dirname(os.path.abspath(__file__))
TEN, VAO, INF = bc.TEN, bc.VAO, np.inf
UU_TIEN = tuple(k for k in bc.UU_TIEN if k != 'pha_ct')          # ảnh chụp vòng 1: chưa có bối cảnh thứ năm
LUI = 3                                     # số nến chờ khớp limit



def dong(B, T, nm):
    """Dòng của r22 + som (% lệnh bị đóng trước mốc) + dat_R: R trung bình > 0 ở nửa đầu / nửa sau / cận dưới 90 % — công bằng hơn `dat` khi có
    nhiều lệnh hết giờ, vì tỉ lệ thắng coi lệnh đóng sớm là không thắng."""
    r = r22.dong(B, T, nm)
    if len(T):
        h1 = B.D.sess[T.i_sig.values] <= B.mid
        som = T.dong_som.fillna(False).astype(bool).mean() if 'dong_som' in T else 0.
        r['som'] = round(100 * som, 1)
        r['dat_R'] = ''.join('x' if k else '.' for k in [k.any() and T.R_p.values[k].mean() > 0 for k in (h1, ~h1)] + [rv.boot(B.D, T)[0] > 0])
    return r


# ---------------------------------------------------------------- H8
def gia_limit(D, j, sd):
    """Giữa nến xác nhận, làm tròn về tick khó khớp hơn."""
    x = (D.h[j] + D.l[j]) / 2 / D.tick
    return np.where(sd > 0, np.floor(x + 1e-9), np.ceil(x - 1e-9)) * D.tick


def vao_limit(D, S, M=None, cho=LUI, rr=v2.RR, max_bars=v2.MAX_BARS, cost=trap.COST, sau=gio.SAU, qua=.25):
    """Chấm mỗi tín hiệu của S (side, i_sig, sl) như một lệnh limit, kịch bản xấu. M = gio.moc_nen(D, mo_cua=gio.BA_MOC). -> DataFrame cùng thứ tự với S:
    tt = 'khop' / 'khong_khop' / 'bo' (stop-loss cách limit dưới 2 điểm, bị giờ cấm, hoặc nến kế khác phiên / cách trên 5 phút), rồi i_sig,
    side, s, fill, i_fill, i_exit_p, res_p, R_p, mfe, dong_som. Nến khớp không được tính chạm đích."""
    M = gio.moc_nen(D, sau=sau, mo_cua=gio.BA_MOC) if M is None else M
    j, sd, sl = S.i_sig.values.astype(np.int64), S.side.values.astype(np.int64), S.sl.values.astype(float)
    n = len(D.t); e = np.minimum(j + 1, n - 1)
    lim = gia_limit(D, j, sd); s = sd * (lim - sl)
    ok = (j + 1 < n) & (D.sess[e] == D.sess[j]) & (D.t[e] - D.t[j] <= 300) & (s >= 2) & (gio.cam(D, e, M, sau) == '')
    last, _ = gio.nen_cuoi(D, e, M)
    out = []
    for q in range(len(j)):
        r = dict(tt='bo', i_sig=j[q], side=sd[q], s=s[q], fill=np.nan, i_fill=-1, i_exit_p=-1, res_p=0, R_p=np.nan, mfe=np.nan, dong_som=False)
        out.append(r)
        if not ok[q]:
            continue
        g, L, X = sd[q], lim[q], sl[q]
        Tp, r['tt'] = L + g * rr * s[q], 'khong_khop'
        for i in range(e[q], min(j[q] + cho, last[q], n - 1) + 1):
            if D.sess[i] != D.sess[j[q]]:
                break
            mo = g * (D.o[i] - L) <= 0
            if mo or g * ((D.l if g > 0 else D.h)[i] - L) <= -qua:
                r.update(tt='khop', i_fill=i, fill=D.o[i] if mo else L)
                break
        if r['tt'] != 'khop':
            continue
        a, f, mfe, i = r['i_fill'], r['fill'], 0., r['i_fill']
        while True:
            fav, adv = (D.h[i], D.l[i]) if g > 0 else (D.l[i], D.h[i])
            res = px = None
            if g * (D.o[i] - X) <= 0:
                res, px = 2, D.o[i]
            elif i > a and g * (D.o[i] - Tp) >= 0:
                res, px = 1, D.o[i]
            elif g * (adv - X) <= 0:
                res, px = 2, X
            elif i > a and g * (fav - Tp) >= 0:
                res, px = 1, Tp
            else:
                mfe = max(mfe, g * ((fav if i > a else D.c[i]) - f))
                if i == n - 1 or D.sess[i + 1] != D.sess[i] or i - a + 1 >= max_bars or i >= last[q]:
                    res, px = 4, D.c[i]
                    r['dong_som'] = bool(i >= last[q] and i < n - 1 and D.sess[i + 1] == D.sess[i] and i - a + 1 < max_bars)
            if res:
                r.update(i_exit_p=i, res_p=res, R_p=(g * (px - f) - cost) / s[q], mfe=mfe)
                break
            i += 1
    X = pd.DataFrame(out)
    return X.assign(res_o=X.res_p, R_o=X.R_p, sure=True)


def bo_pha_ct(X):
    """ctx, hop_luu như ở vòng 1: lệnh 'pha_ct' và lệnh bị loại vì zone xa trở về 'zone' (nếu z_mid_ok) hoặc 'khac'."""
    c = np.where(X.ctx.isin(['pha_ct', 'zone', 'khac']), np.where(X.z_mid_ok, 'zone', 'khac'), X.ctx).astype(object)
    return X.assign(hop_luu=X.hop_luu.astype(int) - X.z_gan.astype(int) + X.z_mid_ok.astype(int), ctx=c, ctx_ten=[TEN[k] for k in c])


def main():
    v6.luat_cu()
    B = rt.base(); D, P, m = B.D, B.P, B.m
    B.OFF, B.ROLL = float(D.meta['ROLL_OFFSET']), int(pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp())
    N, B6 = bc.Nguon(D), v6.base6(D, P, B.frames)
    ALL = []
    out = [f'VÒNG CẢI TIẾN 1 CỦA BẢN 6. NQ, giai đoạn học: {B.days} phiên. R:R 1:2, phí {trap.COST} điểm, mỗi tín hiệu một lệnh, kịch bản xấu. Chỉ đo, không tự thành luật.',
           'dat = tỉ lệ thắng trên hoà vốn ở nửa đầu / nửa sau / cận dưới 90 % của R trên 0; dat_R = R trên 0 ở nửa đầu / nửa sau / cận dưới 90 % trên 0; som = % lệnh bị đóng trước mốc.']

    def bang(td, ds, ghi=None):
        rows = [dong(B, t, nm) for nm, t in ds]
        ALL.extend(dict(r, bang=td.split()[0]) for r in rows if r['n'])
        out.extend(['\n' + td] + ([ghi] if ghi else []) + [rv.table(rows).replace('NaN', '   ')])
    vao = lambda T: T.ctx.isin(VAO).values
    pc = lambda a, b: '%+.1f..%+.1f' % (100 * a, 100 * b)
    wr = lambda t: 100 * (t.res_p.values == 1).mean() if len(t) else np.nan

    # ------------------------------------------------ G0
    S20, S30 = (v6.signals6(D, P, m, base=B6, mbr_n=k) for k in (20, 30))
    f = lambda S, mid: pd.concat([S, bc.context(D, P, S, N=N, zone_mid=mid, pha_ct=False, zone_gan=False)], axis=1)
    A0, A1, A2 = f(S20, False), f(S30, False), f(S30, True)
    CU = [v6.trades6(D, X, gio=False) for X in (A0, A1, A2)]
    S, T = v6.bang_review(D, P, m, N, gio=dict(mo_cua=gio.BA_MOC))
    S, T = (bo_pha_ct(X) for X in (S, T))
    cot = ['i_sig', 'side', 'sl', 'ctx', 'nf']
    assert S[cot].equals(A2[cot]) and m[T.i_sig.values].all()
    TT = CU + [T]
    nms = ['bản 7a081c3', '+ B (trung vị 30 nến)', '+ B + C (zone sau lưng)', '+ B + C + A (giờ cấm) = MẶC ĐỊNH MỚI']
    bang('G0a. TÁC DỤNG TỪNG THAY ĐỔI', [('MỌI TÍN HIỆU: ' + a, X) for a, X in zip(nms, TT)] + [('LỆNH BẢN 6: ' + a, X[vao(X)]) for a, X in zip(nms, TT)])
    K, rows = CU[2], []
    BT = [('không luật giờ', False), ('chỉ ba mốc mở cửa', dict(tin=False)), ('mở cửa + giờ tin cố định (mặc định)', True), ('mặc định + cấm 5 phút trước mốc', dict(truoc=5))]
    ds, ds2 = [], []
    for nm, g in BT:
        X = v6.trades6(D, A2, gio=g and dict({} if g is True else g, mo_cua=gio.BA_MOC))
        for t, h in (('mọi tín hiệu', lambda Z: np.ones(len(Z), bool)), ('lệnh bản 6', vao)):
            ds.append((f'{t} · {nm}', X[h(X)]))
            if g is False:
                continue
            key = lambda Z: list(zip(Z.i_sig.tolist(), Z.side.tolist()))
            con, som = set(key(X)), set(key(X[X.dong_som]))
            k = key(K); bi = np.array([q not in con for q in k]) & h(K); so = np.array([q in som for q in k]) & h(K)
            rows.append(dict(tap=t, bien_the=nm, lenh_goc=int(h(K).sum()), bi_cam=int(bi.sum()), dong_som=int(so.sum()), con_lai=int(h(X).sum())))
            ds2 += [(f'{t} · {nm}: lệnh BỊ CẤM', K[bi]), (f'{t} · {nm}: lệnh BỊ ĐÓNG SỚM (nếu để chạy)', K[so]), (f'{t} · {nm}: chính các lệnh đó khi đóng sớm', X[h(X) & X.dong_som.values])]
    out += ['\nG0b. LUẬT GIỜ CẤM: số lệnh bị ảnh hưởng (gốc = + B + C, không luật giờ)', pd.DataFrame(rows).to_string(index=False)]
    bang('G0c. CÁC BIẾN THỂ GIỜ CẤM', ds)
    bang('G0d. LỆNH BỊ LUẬT BỎ ĐI / ĐÓNG SỚM, chấm kiểu cũ (không luật giờ): bỏ đi lệnh tốt hay xấu', ds2)
    q = gio.cam(D, K.i_fill.values, mo_cua=gio.BA_MOC)
    bang('G0e. LỆNH BỊ CẤM theo từng mốc (mọi tín hiệu, chấm kiểu cũ)', [(t, K[q == t]) for t in sorted(set(q) - {''})] + [('không bị cấm', K[q == ''])])
    a, b = K[q != ''], K[q == '']
    out.append(f'Lệnh bị cấm trừ lệnh không bị cấm: {wr(a) - wr(b):+.1f} điểm phần trăm, khoảng 90 % {pc(*rb.boot2(D, a, b))}.')

    # ------------------------------------------------ G1
    C0 = gio.ap(D, r22.doi_chung_cf6(B), cost=trap.COST, mo_cua=gio.BA_MOC)
    rows = []
    for tf, k in ((1, 3), (5, 3), (1, 6), (5, 6)):
        X, C = rb.ghep(D, P, T, N, rg_tf=tf, K_T=k, pha_ct=False, zone_gan=False, zone_mid=True), rb.ghep(D, P, C0, N, rg_tf=tf, K_T=k, pha_ct=False, zone_gan=False, zone_mid=True)
        ds = []
        for nm, h in [(TEN[c] + ('' if c in VAO else '  [không vào]'), lambda Z, c=c: Z.ctx.values == c) for c in UU_TIEN] + [('CẢ BỐN ĐƯỢC VÀO', vao)]:
            ds += [(nm, X[h(X)]), ('    [đối chứng] nến cf6 bất kỳ', C[h(C)])]
        bang(f'G1. THANG ĐO BỐI CẢNH: Range Box M{tf}, cấu trúc K = {k}' + (' (hiện hành)' if (tf, k) == (1, 3) else ''), ds)
        a, b, c = X[vao(X)], X[~vao(X)], C[vao(C)]
        rows.append(dict(range_box=f'M{tf}', K=k, n_vao=len(a), thang=wr(a), R=a.R_p.mean(), R_ngoai=b.R_p.mean(), tru_doi_chung=wr(a) - wr(c), kh90_a=pc(*rb.boot2(D, a, c)), tru_ngoai=wr(a) - wr(b), kh90_b=pc(*rb.boot2(D, a, b))))
    out += ['\nG1. TÓM TẮT — cả bốn bối cảnh được vào, trừ đối chứng cf6 cùng bối cảnh / trừ lệnh ngoài bối cảnh (điểm phần trăm)', rv.table(rows)]

    # ------------------------------------------------ H2'
    tb, rg, o = T.is_trap.values, T.in_rg.values, T.no_pb.values
    C = rb.ghep(D, P, C0, N, pha_ct=False, zone_gan=False, zone_mid=True)
    bang("H2'. THUẬN CẤU TRÚC, CHƯA CÓ NHỊP HỒI (no_pb) dưới mặc định mới", [('no_pb, mọi tín hiệu', T[o]), ('    có bóng trap', T[o & tb]), ('    không bóng trap', T[o & ~tb]), ('    đang trong range', T[o & rg]),
         ('    ngoài range', T[o & ~rg]), ('không no_pb', T[~o]), ('    [đối chứng] nến cf6 bất kỳ, no_pb', C[C.no_pb.values])], 'Cùng 65 phiên đã dùng để thấy nhóm này → KHÔNG phải kiểm độc lập.')
    out.append(f'no_pb trừ phần còn lại: {wr(T[o]) - wr(T[~o]):+.1f} (90 % {pc(*rb.boot2(D, T[o], T[~o]))}); trừ đối chứng no_pb: {wr(T[o]) - wr(C[C.no_pb.values]):+.1f} (90 % {pc(*rb.boot2(D, T[o], C[C.no_pb.values]))}).')

    # ------------------------------------------------ H6
    hoi = np.isin(T.ctx.values, ('xu_huong', 'dao_chieu')); lp = lan_pha(N, D.n)
    Y = T.assign(pb_bars=T.i_sig - T.weak_bar, brk_tuoi=T.i_sig - lp[T.i_sig.values])
    H = Y[hoi]
    bang('H6. TUỔI NHỊP HỒI (bối cảnh xu hướng + vừa đảo chiều)', [('cả nhóm', H)] + [(nm, H[g]) for nm, g in rb.khoang(H, 'pb_bars', [-INF, 15, 30, 60, INF], 'pb_bars (nến từ đỉnh / đáy cũ)')]
         + [(nm, H[g]) for nm, g in rb.khoang(H, 'brk_tuoi', [-INF, 30, 60, 120, INF], 'brk_tuoi (nến từ BOS / CHoCH)')], 'Giả thuyết ghi trước: nhịp hồi kéo dài > 60 nến xấu hơn.')
    a, b = H[H.pb_bars > 60], H[H.pb_bars <= 60]
    out.append(f'> 60 trừ ≤ 60 nến: {wr(a) - wr(b):+.1f} điểm phần trăm (90 % {pc(*rb.boot2(D, a, b))}).')

    # ------------------------------------------------ H7
    T7, C7 = (X.assign(s_mbr=X.s.values / P['mbr'][X.i_sig.values]) for X in (T, C))
    bk = [-INF, 1, 1.5, 2.5, INF]; v = vao(T7)
    bang('H7. STOP-LOSS SO VỚI BIÊN ĐỘ (s / trung vị high − low 100 nến)', [('mọi tín hiệu · ' + nm, T7[g]) for nm, g in rb.khoang(T7, 's_mbr', bk, 's / mbr')] + [('lệnh bản 6 · ' + nm, T7[v & g]) for nm, g in rb.khoang(T7, 's_mbr', bk, 's / mbr')]
         + [('[đối chứng] nến cf6 bất kỳ · ' + nm, C7[g]) for nm, g in rb.khoang(C7, 's_mbr', bk, 's / mbr')], 'Giả thuyết ghi trước: stop-loss dưới 1 lần biên độ nằm trong nhiễu.')
    a, b = T7[T7.s_mbr < 1], T7[T7.s_mbr >= 1]
    out.append(f'< 1 trừ ≥ 1 lần biên độ, mọi tín hiệu: {wr(a) - wr(b):+.1f} điểm phần trăm (90 % {pc(*rb.boot2(D, a, b))}).')

    # ------------------------------------------------ H8
    M = gio.moc_nen(D, mo_cua=gio.BA_MOC)
    X = vao_limit(D, T, M).assign(ctx=T.ctx.values)
    ds, rows = [], []
    for t, h in (('mọi tín hiệu', np.ones(len(T), bool)), ('lệnh bản 6', vao(T))):
        k, kk, bo = (h & (X.tt.values == z) for z in ('khop', 'khong_khop', 'bo'))
        rows.append(dict(tap=t, lenh_market=int(h.sum()), khop=int(k.sum()), khong_khop=int(kk.sum()), bo_vi_sl_duoi_2=int(bo.sum()), ti_le_khop=round(100 * k.sum() / max((k | kk).sum(), 1), 1),
                         SL_limit=X.s[k].median(), SL_market=T.s[k].median()))
        ds += [(f'{t} · LIMIT giữa nến xác nhận (lệnh khớp)', X[k]), ('    market, đúng tập khớp', T[k]), ('    market, tập KHÔNG khớp', T[kk]), ('    market, tập bị bỏ', T[bo]), ('    market, tất cả', T[h])]
    out += ['\nH8a. TỈ LỆ KHỚP LIMIT (trên bảng lệnh mặc định mới)', pd.DataFrame(rows).to_string(index=False)]
    bang('H8b. LIMIT SO VỚI MARKET', ds, 'R tính theo khoảng stop-loss của từng cách vào; cùng rủi ro 25 $ mỗi lệnh.')

    # ------------------------------------------------ G2
    rows = []
    for nm, h in [(TEN[c], lambda Z, c=c: Z.ctx.values == c) for c in UU_TIEN] + [('CẢ BỐN ĐƯỢC VÀO', vao), ('MỌI TÍN HIỆU', lambda Z: np.ones(len(Z), bool))]:
        rows += [dict(nhom=nm, **toi_sl(T[h(T)])), dict(nhom='    [đối chứng] nến cf6 bất kỳ', **toi_sl(C[h(C)]))]
    out += ['\nG2. BAO LÂU THÌ CHẠM STOP-LOSS: % trên số lệnh thua, đếm từ nến vào', pd.DataFrame(rows).to_string(index=False)]

    # ------------------------------------------------ G3
    r, rows = np.random.default_rng(23), []
    pm = post_mortem(D, T); d = (T.i_exit_p - T.i_fill).values
    for c in VAO:
        g = (T.ctx.values == c) & T.sure.values.astype(bool); th = g & (T.res_p.values == 2)
        for t, z in (('thua, chạm SL ≤ 1 nến', th & (d <= 1)), ('thua khác', th & (d > 1)), ('thắng', g & (T.res_p.values == 1))):
            ix = np.flatnonzero(z)
            for i in np.sort(r.choice(ix, min(4, len(ix)), replace=False)):
                w = T.iloc[i]; off = B.OFF if D.t[int(w.i_sig)] < B.ROLL else 0.
                rows.append(dict(lenh_so=i + 1, boi_canh=TEN[c], loai=t, nen_xac_nhan_gio_VN=pd.to_datetime(D.t[int(w.i_sig)] + 7 * 3600, unit='s').strftime('%d/%m %H:%M'), lenh='buy' if w.side > 0 else 'sell',
                                 gia_vao=w.fill - off, stop_loss=w.sl - off, sl_diem=w.s, so_nen_giu=int(d[i]) + 1, sau_do=pm.nhan.iloc[i] if w.res_p == 2 else '', bang_chung=w.ten))
    out += [f'\nG3. {len(rows)} LỆNH ĐỂ SOI CHART (bốc ngẫu nhiên, seed cố định; lenh_so = chỉ số dòng + 1 của T = v6.bang_review(...)[1]; giá hiển thị trên chart)', pd.DataFrame(rows).to_string(index=False)]

    A = pd.DataFrame(ALL); k = lambda c, z: int((A[c] == z).sum())
    out.append(f"\nTỔNG KẾT MÁY TÍNH: {len(A)} dòng số đo (nhiều dòng trùng / chồng nhau, gồm cả đối chứng). Đủ ba dấu theo tỉ lệ thắng (dat): {k('dat', 'xxx')}; theo R (dat_R): {k('dat_R', 'xxx')}. "
               f"Hai nửa đều đạt: {int((A.dat.str[:2] == 'xx').sum())} / {int((A.dat_R.str[:2] == 'xx').sum())}.")
    z = A[(A.dat.str[:2] == 'xx') | (A.dat_R.str[:2] == 'xx')]
    out.append(rv.table(z[['bang'] + [c for c in z.columns if c != 'bang']].to_dict('records')) if len(z) else '(không có)')
    return '\n'.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    txt = main()
    print(txt)
    open(os.path.join(HERE, 'out', 'ban6_vong1.txt'), 'w', encoding='utf-8').write(txt + '\n')
