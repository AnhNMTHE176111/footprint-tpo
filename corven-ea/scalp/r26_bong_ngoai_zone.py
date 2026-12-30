# -*- coding: utf-8 -*-
"""Vòng 26 — luật người học 2026-12-30: "nếu không ở zone thì bên thắng, ngoài delta thuận chiều và nến đóng mạnh, bắt buộc phải có bóng nổ hoặc
chuỗi mất cân bằng thì mới entry". CHỈ NQ, CHỈ giai đoạn học. Chỉ đo, chưa thành luật.
    python r26_bong_ngoai_zone.py      # ghi out/bong_ngoai_zone.txt

LUẬT ĐO: lệnh bản 6 KHÔNG tại zone thì nến xác nhận phải có bóng phe thắng chạm thân hoặc chuỗi ≥ 3 hàng mất cân bằng của phe thắng (đúng cửa của
v6.cf6); không có thì bỏ lệnh. Lệnh tại zone giữ nguyên. Lệnh không có bóng trap vốn đã phải qua cửa này, nên luật chỉ bỏ bớt lệnh BÓNG TRAP ngoài zone.
"Tại zone" có hai cách hiểu, đo cả hai:
  cờ   (dòng chính) cụm nến chạm zone và zone không xa hơn stop-loss (at_zone & z_gan), kể cả khi lệnh được xếp vào mục khác;
  mục  chỉ các lệnh thuộc mục "Tại zone" của trang review.

NGUỒN: máy chạy phép đo này không có file footprint NQ nên KHÔNG chạy lại v6. Script đọc bảng lệnh đã chấm nằm trong out/xem_lenh_v6.html (ve_v6.py dựng
từ v6.bang_review: mọi tín hiệu của giai đoạn học kèm nến M1, bóng, lệnh lớn, mục bối cảnh, kết quả). Hệ quả:
  · luật được áp như một PHÉP LỌC trên lệnh sẵn có. CHƯA đo biến thể "nến xác nhận của trap thiếu bóng thì chờ tiếp nến kế có bóng" (phải chạy lại v6._xn6);
  · bóng chạm thân tính lại từ bóng và lệnh lớn trong trang, đúng cách của v6._body_dots; chuỗi mất cân bằng đọc từ dòng "Bên thắng" (v2.conds.w_stk);
  · R tính lại: thắng = +2 lần stop-loss, thua = −1 lần, hết giờ / đóng trước mốc giờ = theo giá đóng nến thoát; đều trừ phí 0,5 điểm.
Kiểm chứng cách đọc (tests/test_r26.py): số lệnh, tỉ lệ thắng, R của từng mục khớp out/ban6_do.txt; mọi lệnh không bóng trap đều có bóng hoặc chuỗi."""
import json, os, sys
import numpy as np, pandas as pd
pd.set_option('display.width', 320); pd.set_option('display.max_rows', 300)
HERE = os.path.dirname(os.path.abspath(__file__))
TRANG = os.path.join(HERE, 'out', 'xem_lenh_v6.html')
HALF = 3.5                                    # nửa chiều cao một hàng 8 tick, tính bằng tick (= trap.HALF × 4)
COST, RR = 0.5, 2.0                           # phí khứ hồi (điểm) và đích / stop-loss, như trap.COST và v2.RR
RISK, START, DAYS_MONTH = 25.0, 10000.0, 21   # như rv.py
NBOOT, SEED = 2000, 11
MUC = ('Phá range rồi retest', 'Thuận cấu trúc', 'Tại zone')      # ba mục được vào = r[20] 0, 1, 2 của trang
W_DOT, W_STK = 'bóng nổ trong thân', 'chuỗi mất cân bằng'           # chữ của v2.WIN_NAMES trong dòng "Bên thắng"
ZONE_XA = 'zone xa hơn stop-loss'                                  # ve_v6.chu_boi_canh ghi chữ này khi at_zone mà không z_gan
B_TRAP, B_KHAC, B_ZONE = 1, 2 | 4 | 8 | 16, 128                     # bit của r[17]: bóng trap; phân kỳ, kiệt sức, hấp thụ, test lại chuỗi; at_zone


# ---------------------------------------------------------------- đọc trang
def doc_trang(path=TRANG):
    """Dữ liệu JSON mà ve_v6.py nhúng vào trang (khuôn ve_sl.template.html: `const R=<json>;`)."""
    s = open(path, encoding='utf-8').read()
    return json.JSONDecoder().raw_decode(s, s.index('\nconst R=') + len('\nconst R='))[0]


def nen(R):
    """-> o, h, l, c theo tick, giải mã cách ve_sl.base nén: c = hiệu với giá đóng nến trước, o = mở − đóng trước, h = high − max(o, c), l = min(o, c) − low."""
    c = np.cumsum(np.asarray(R['c'], np.int64)); pc = np.r_[0, c[:-1]]
    o = np.asarray(R['o'], np.int64) + pc
    return o, np.asarray(R['h'], np.int64) + np.maximum(o, c), np.minimum(o, c) - np.asarray(R['l'], np.int64), c


def bong_cham_than(o, c, dots, big):
    """wb / ws: nến có bóng buy / sell chạm thân, như v6._body_dots. dots = [[nến, hàng, phía, cỡ]] — tâm hàng ở tick hàng × 8 + 7,5, hàng cao 8 tick, chạm
    mép thân cũng tính; big = [[nến, tick, phía, cỡ, ngưỡng]] — lệnh lớn có giá nằm trong thân (tính cả mép). Phía > 0 là buy, còn lại là sell."""
    n = len(o); top, bot = np.maximum(o, c), np.minimum(o, c)
    w = np.zeros((2, n), bool)
    d, b = np.asarray(dots, np.int64).reshape(-1, 4), np.asarray(big, np.int64).reshape(-1, 5)
    for i, p, sd, half in ((d[:, 0], d[:, 1] * 8 + 7.5, d[:, 2], HALF), (b[:, 0], b[:, 1].astype(float), b[:, 2], 0.0)):
        ok = (p - half <= top[i] + 1e-9) & (p + half >= bot[i] - 1e-9)
        w[0, i[ok & (sd > 0)]] = True
        w[1, i[ok & (sd <= 0)]] = True
    return w[0], w[1]


def bang_lenh(R):
    """Mỗi dòng một lệnh đã chấm của trang (dòng x = lệnh số x + 1). Cột: i_sig, side, res (1 thắng, 2 thua, 4 hết giờ / đóng trước mốc), muc (0 – 4),
    trap, khac (có bằng chứng khác ngoài bóng trap), bong (bóng phe thắng chạm thân nến xác nhận), chuoi, bong_rv (chữ "bóng nổ trong thân" của trang),
    cf = bong | chuoi, zone (at_zone & z_gan), s (stop-loss, điểm), R (sau phí), w (thắng), sess, nua_dau."""
    o, h, l, c = nen(R)
    wb, ws = bong_cham_than(o, c, R['dots'], R['big'])
    rows = []
    for r in R['tr']:
        j, sd, res, f = r[0], r[3], r[16], r[17]
        thang = [t.strip() for t in r[19][1].split(',')]
        s = abs(r[4] - r[14]) / 4
        pnl = RR * s if res == 1 else -s if res == 2 else sd * (c[r[2]] - r[4]) / 4
        rows.append(dict(i_sig=j, side=sd, res=res, muc=r[20], trap=bool(f & B_TRAP), khac=bool(f & B_KHAC), bong=bool((wb if sd > 0 else ws)[j]),
                         chuoi=W_STK in thang, bong_rv=W_DOT in thang, zone=bool(f & B_ZONE) and ZONE_XA not in R['w'][r[21][3]], s=s, R=(pnl - COST) / s))
    T = pd.DataFrame(rows)
    T['cf'], T['w'] = T.bong | T.chuoi, T.res == 1
    T['sess'] = np.searchsorted(np.array([x[0] for x in R['ses']]), T.i_sig.values, 'right') - 1
    T['nua_dau'] = T.sess <= np.median(np.arange(len(R['ses'])))
    return T


# ---------------------------------------------------------------- luật và số đo
def giu(T, zone='co', cf='cf'):
    """Mặt nạ lệnh còn lại sau luật: tại zone thì giữ (zone = 'co': theo cờ at_zone & z_gan; 'muc': chỉ mục "Tại zone"); ngoài zone phải có cột cf."""
    if zone not in ('co', 'muc'):
        raise ValueError("zone phải là 'co' hoặc 'muc'")
    return (T.zone.values if zone == 'co' else T.muc.values == 2) | T[cf].values.astype(bool)


def _tong(T, col, ses):
    return T.groupby('sess')[col].agg(['sum', 'size']).reindex(ses, fill_value=0)


def boot(T, col='R'):
    """Khoảng 5 – 95 % của trung bình cột col khi lấy lại theo PHIÊN."""
    if not len(T):
        return np.nan, np.nan
    g = _tong(T, col, np.unique(T.sess))
    k = np.random.default_rng(SEED).integers(0, len(g), (NBOOT, len(g)))
    return tuple(np.percentile(g['sum'].values[k].sum(1) / g['size'].values[k].sum(1), [5, 95]))


def boot_hieu(A, B, col):
    """Khoảng 5 – 95 % của (trung bình col của A − của B), cùng một lần lấy lại phiên cho cả hai."""
    ses = np.union1d(A.sess.unique(), B.sess.unique())
    a, b = _tong(A, col, ses), _tong(B, col, ses)
    k = np.random.default_rng(SEED).integers(0, len(ses), (NBOOT, len(ses)))
    m = lambda g: g['sum'].values[k].sum(1) / np.maximum(g['size'].values[k].sum(1), 1)
    return tuple(np.percentile(m(a) - m(b), [5, 95]))


def dong(T, ten, days):
    """Một dòng số đo, cùng nghĩa cột với rv.line."""
    if not len(T):
        return dict(nhom=ten, n=0)
    f = lambda X: f'{len(X)}: {X.w.mean():.3f} R{X.R.mean():+.2f}' if len(X) else ''
    return dict(nhom=ten, n=len(T), per_day=len(T) / days, sl_tv=T.s.median(), wr_lo=T.w.mean(), hoa_von=((1 + COST / T.s) / (1 + RR)).mean(), R_lo=T.R.mean(),
                nua_dau=f(T[T.nua_dau]), nua_sau=f(T[~T.nua_dau]), R_90='%+.2f..%+.2f' % boot(T), thang_10000=round(START + DAYS_MONTH * len(T) / days * T.R.mean() * RISK))


def bang(ds, days):
    return pd.DataFrame([dong(t, nm, days) for nm, t in ds]).round(3).to_string(index=False).replace('NaN', '   ')


def hieu(A, B):
    w, r = boot_hieu(A, B, 'w'), boot_hieu(A, B, 'R')
    return (f'thắng {100 * (A.w.mean() - B.w.mean()):+.1f} điểm phần trăm (90 %: {100 * w[0]:+.1f}..{100 * w[1]:+.1f}); '
            f'R {A.R.mean() - B.R.mean():+.3f} (90 %: {r[0]:+.2f}..{r[1]:+.2f})')


def tac_dung(B6, zone, days):
    k = giu(B6, zone)
    ds = []
    for nm, q in [('CẢ BA BỐI CẢNH', np.ones(len(B6), bool))] + [(t, B6.muc.values == i) for i, t in enumerate(MUC)]:
        ds += [(nm + ' — cũ', B6[q]), ('    mới (sau luật)', B6[q & k]), ('    phần bị loại', B6[q & ~k])]
    return bang(ds, days) + '\n  Phần giữ lại trừ phần bị loại: ' + hieu(B6[k], B6[~k])


def main():
    R = doc_trang(); T = bang_lenh(R); days = len(R['ses'])
    B6 = T[T.muc < 3]
    assert T[~T.trap].cf.all(), 'đọc sai bóng / chuỗi: có lệnh không bóng trap mà nến xác nhận thiếu cả bóng lẫn chuỗi'
    N, Z, tp = B6[~B6.zone], B6[B6.zone], T[T.trap]
    out = [f'BÓNG HOẶC CHUỖI MẤT CÂN BẰNG BẮT BUỘC KHI KHÔNG Ở ZONE (luật người học 2026-12-30). NQ, giai đoạn học: {days} phiên. R:R 1:2, phí {COST} điểm.',
           f'Phép LỌC trên {len(B6)} lệnh bản 6 (vòng 6) đọc từ out/xem_lenh_v6.html, không chạy lại v6: ngoài zone, nến xác nhận thiếu cả bóng phe thắng chạm thân lẫn chuỗi',
           'mất cân bằng thì bỏ lệnh. Chỉ lệnh bóng trap bị ảnh hưởng (lệnh khác vốn đã cần bóng hoặc chuỗi). Chưa đo biến thể chờ nến xác nhận kế tiếp có bóng.',
           'wr_lo = tỉ lệ thắng; hoa_von = mức cần để hoà vốn; R_lo = R mỗi lệnh sau phí; R_90 = khoảng 90 % (lấy lại theo phiên); thang_10000 = tài khoản 10.000 $ sau 21 phiên, 25 $ mỗi lệnh.',
           '\n0. TÁC DỤNG CỦA LUẬT — "tại zone" theo cờ: cụm nến chạm zone, zone không xa hơn stop-loss, kể cả lệnh xếp ở mục khác (DÒNG CHÍNH)', tac_dung(B6, 'co', days),
           '\n0b. TÁC DỤNG CỦA LUẬT — "tại zone" chỉ tính mục "Tại zone"', tac_dung(B6, 'muc', days),
           '\n1. LỆNH BẢN 6 NGOÀI ZONE (theo cờ), tách theo nến xác nhận',
           bang([('bóng trap, nến xác nhận CÓ bóng hoặc chuỗi', N[N.trap & N.cf]), ('    có bóng chạm thân', N[N.trap & N.bong]), ('    có chuỗi mất cân bằng', N[N.trap & N.chuoi]),
                 ('    chỉ có bóng trap, không bằng chứng khác', N[N.trap & N.cf & ~N.khac]),
                 ('bóng trap, nến xác nhận KHÔNG bóng không chuỗi  [bị loại]', N[N.trap & ~N.cf]), ('    chỉ có bóng trap, không bằng chứng khác', N[N.trap & ~N.cf & ~N.khac]),
                 ('    buy', N[N.trap & ~N.cf & (N.side > 0)]), ('    sell', N[N.trap & ~N.cf & (N.side < 0)]),
                 ('không bóng trap (vốn đã cần bóng hoặc chuỗi)', N[~N.trap])], days),
           '  Bóng trap ngoài zone, có trừ không: ' + hieu(N[N.trap & N.cf], N[N.trap & ~N.cf]),
           '\n2. ĐỐI CHỨNG — cùng phép tách ở nơi luật KHÔNG áp',
           bang([('tại zone (cờ), lệnh bản 6: CÓ bóng hoặc chuỗi', Z[Z.cf]), ('tại zone (cờ), lệnh bản 6: KHÔNG', Z[~Z.cf]),
                 (f'mọi tín hiệu bóng trap ({len(T)} tín hiệu, cả hai mục không vào): CÓ', tp[tp.cf]), ('mọi tín hiệu bóng trap: KHÔNG', tp[~tp.cf])], days),
           '  Tại zone, có trừ không: ' + hieu(Z[Z.cf], Z[~Z.cf]), '  Mọi tín hiệu bóng trap, có trừ không: ' + hieu(tp[tp.cf], tp[~tp.cf]),
           '\n3. ĐỘ VỮNG — đổi định nghĩa "bóng nổ" của nến xác nhận (zone theo cờ): lệnh bản 6 còn lại sau luật']
    ds = []
    for nm, cf in (('bóng chạm thân hoặc chuỗi (v6.cf6, dòng chính)', B6.cf), ('"bóng nổ trong thân" của trang review hoặc chuỗi', B6.bong_rv | B6.chuoi),
                   ('chỉ nhận bóng chạm thân', B6.bong), ('chỉ nhận chuỗi mất cân bằng', B6.chuoi)):
        ds.append((nm, B6[giu(B6.assign(x=cf | ~B6.trap), 'co', 'x')]))      # lệnh không bóng trap không bị xét lại
    out.append(bang(ds, days))
    s = '\n'.join(out)
    with open(os.path.join(HERE, 'out', 'bong_ngoai_zone.txt'), 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
