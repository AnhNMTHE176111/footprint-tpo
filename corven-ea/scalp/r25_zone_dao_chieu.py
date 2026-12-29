# -*- coding: utf-8 -*-
"""Vòng 25 — chỉ đánh ĐẢO CHIỀU tại zone, R:R 1:3 (câu hỏi của người học 2026-12-29). CHỈ NQ, CHỈ giai đoạn học. Chỉ đo, không thành luật.
    python r25_zone_dao_chieu.py      # ghi out/zone_dao_chieu.txt

Lệnh = tín hiệu bản 6 (một bên thất bại + nến xác nhận; stop-loss qua bóng trap / râu cụm nến) có at_zone và z_gan: cụm nến chạm zone của SessionZones và
giá đóng nến xác nhận cách mép zone không xa hơn khoảng stop-loss. Vào market ở giá mở nến kế nến xác nhận, phí 0,5 điểm, thoát sau 240 nến hoặc hết phiên,
áp giờ cấm (mở cửa phiên Mỹ). Một nến chạm cả stop-loss lẫn đích tính là thua.

ĐẢO CHIỀU (định nghĩa viết trước khi xem số):
  rộng   giá đi TỚI zone từ phía ngược lệnh: buy khi nến đóng ngoài zone gần nhất trong 20 nến trước cụm nằm TRÊN zone (z_den = 'tren'), sell thì DƯỚI.
  chuẩn  rộng + cụm nến tín hiệu tạo đáy (buy) / đỉnh (sell) mới so với N_CUC nến ngay trước cụm, cùng phiên — giá lao vào zone rồi mới bật, không phải
         lình xình trong zone. ĐÂY LÀ DÒNG CHÍNH.
Phần còn lại tại zone: 'đi tiếp' (giá tới từ phía thuận lệnh, tức đã phá qua zone) và 'ở trong zone' (20 nến trước không có nến nào đóng ngoài)."""
import os, sys, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
import trap, v2, v6, rv, bc
import r21_tin_hieu as rt
pd.set_option('display.width', 320); pd.set_option('display.max_rows', 300)
HERE = os.path.dirname(os.path.abspath(__file__))
N_CUC = 20
BO = ['wr_sure', 'wr_hi', 'R_hi']


def cuc_tri_moi(P, S, n=N_CUC):
    """Cụm i_k0 .. i_sig có low thấp hơn (buy) / high cao hơn (sell) mọi nến trong n nến ngay trước cụm, cùng phiên; không có nến nào trước → False."""
    out = np.zeros(len(S), bool)
    for q, (sd, a, j) in enumerate(zip(S.side.values, np.minimum(S.i_k0.values, S.i_sig.values).astype(int), S.i_sig.values.astype(int))):
        w = np.arange(max(a - n, 0), a)
        w = w[P['sess'][w] == P['sess'][a]]
        if len(w):
            out[q] = P['l'][a:j + 1].min() < P['l'][w].min() if sd > 0 else P['h'][a:j + 1].max() > P['h'][w].max()
    return out


def nhan(P, S):
    """Thêm cột dc ('chuẩn' / 'rộng' = đảo chiều nhưng không tạo cực trị mới / 'đi tiếp' / 'trong zone' / '' = không tại zone)."""
    z = (S.at_zone & S.z_gan).values
    nguoc = np.where(S.side.values > 0, S.z_den.values == 'tren', S.z_den.values == 'duoi')
    thuan = np.where(S.side.values > 0, S.z_den.values == 'duoi', S.z_den.values == 'tren')
    moi = cuc_tri_moi(P, S)
    return S.assign(dc=np.select([z & nguoc & moi, z & nguoc, z & thuan, z], ['chuẩn', 'rộng', 'đi tiếp', 'trong zone'], ''), cuc_moi=moi)


def cham(D, S, rr):
    smax = v6.S_CAP - 1e-9 if v6.S_CAP else np.inf
    return v6.giocam.ap(D, trap.score(D, S, rr=rr, max_bars=v2.MAX_BARS, one=False, smax=smax), cost=trap.COST)


def bang(B, T, rr, ds):
    return pd.DataFrame([rv.line(B, T[k], nm, rr=rr) for nm, k in ds]).drop(columns=BO, errors='ignore').round(3).to_string(index=False)


def main():
    B = rt.base(); D, P, m = B.D, B.P, B.m
    S, _ = v6.bang_review(D, P, m, bc.Nguon(D))
    S = nhan(P, S)
    out = [f'CHỈ ĐÁNH ĐẢO CHIỀU TẠI ZONE. NQ, giai đoạn học: {B.days} phiên. Tín hiệu bản 6, vào market ở giá mở nến kế nến xác nhận, phí {trap.COST} điểm, giờ cấm như bản 6.',
           'wr_lo = tỉ lệ thắng (kịch bản xấu); hoa_von = mức cần để hoà vốn; R_lo = R mỗi lệnh sau phí; het_gio = phần lệnh thoát vì hết 240 nến / hết phiên / trước mốc giờ;',
           'R_90 = khoảng 90 %; thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.']
    for rr in (3.0, 2.0):
        T = cham(D, S, rr)
        dc, tp = T.dc.values, T.is_trap.values
        dao = np.isin(dc, ('chuẩn', 'rộng'))
        ds = [('ĐẢO CHIỀU CHUẨN tại zone (dòng chính)', dc == 'chuẩn'), ('    có bóng trap', (dc == 'chuẩn') & tp), ('    không bóng trap', (dc == 'chuẩn') & ~tp),
              ('    buy', (dc == 'chuẩn') & (T.side.values > 0)), ('    sell', (dc == 'chuẩn') & (T.side.values < 0)),
              ('    râu xuyên qua zone rồi đóng lại', (dc == 'chuẩn') & T.z_pierce.values), ('    không xuyên', (dc == 'chuẩn') & ~T.z_pierce.values),
              ('    ngược cấu trúc (K = 3)', (dc == 'chuẩn') & T.counter.values), ('    thuận cấu trúc', (dc == 'chuẩn') & (T.tr.values == T.side.values)),
              ('đảo chiều rộng (kể cả không tạo cực trị mới)', dao), ('    có bóng trap', dao & tp),
              ('    phần KHÔNG tạo cực trị mới', dc == 'rộng'), ('        có bóng trap', (dc == 'rộng') & tp),
              ('tại zone nhưng đi tiếp (đã phá qua zone)', dc == 'đi tiếp'), ('tại zone, 20 nến trước đều đóng trong zone', dc == 'trong zone'),
              ('mọi lệnh tại zone', dc != ''), ('[so sánh] không tại zone', dc == ''), ('[so sánh] không tại zone, cụm tạo cực trị mới', (dc == '') & T.cuc_moi.values),
              ('[so sánh] không tại zone, có bóng trap', (dc == '') & tp)]
        out += [f'\nR:R 1:{rr:g}', bang(B, T, rr, ds)]
        if rr == 3.0:
            t = T[dc == 'chuẩn']
            out.append(f'  Lệnh đảo chiều chuẩn: {len(t)}; đi được ≥ 1R trước khi thoát: {100 * (t.mfe.values >= t.s.values).mean():.1f} %, ≥ 2R: '
                       f'{100 * (t.mfe.values >= 2 * t.s.values).mean():.1f} %, chạm đích 3R: {100 * (t.res_p.values == 1).mean():.1f} %')
            T[dc == 'chuẩn'][['i_sig', 'side', 'res_p', 'R_p', 's', 'is_trap', 'z_pierce']].to_csv(os.path.join(HERE, 'out', 'zone_dao_chieu_lenh.csv'), index=False)
    s = '\n'.join(out)
    with open(os.path.join(HERE, 'out', 'zone_dao_chieu.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
