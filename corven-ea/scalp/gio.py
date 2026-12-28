# -*- coding: utf-8 -*-
"""Giờ cấm — luật của người học (2026-12-28), mục 7.1 A của SPEC-BAN6.md: không vào lệnh trong 15 phút đầu sau mở cửa phiên Mỹ / giờ ra tin;
lệnh đang mở thì đóng trước mốc đó. Chỉ NQ, nến M1.

    M = gio.moc_nen(D)          # DataFrame các mốc: bar (nến đầu tiên từ mốc trở đi), ten, loai ('mo_cua' / 'tin'), t (giây UTC của mốc), sess
    T = gio.ap(D, T)            # T: bảng lệnh đã chấm (trap.score) → bỏ lệnh bị cấm, đóng sớm lệnh vắt qua mốc, thêm dong_som, moc_ten
    ten = gio.cam(D, i_vao)     # tên mốc đang cấm nến vào i_vao ('' = được vào)

MỐC (giờ New York; đã tính giờ mùa hè — cột mod_ny của feat.py khớp múi giờ America/New_York ở mọi nến):
  mở cửa: chỉ phiên Mỹ 09:30 (MO_CUA) — người học chốt lại sau vòng 3: phiên Á 18:00 và phiên Âu 03:00 không khoá;
  tham số mo_cua nhận danh sách mốc khác, ví dụ BA_MOC = ba mốc mở cửa của các vòng 1 – 3 (r23_vong1.py dùng để ra đúng số cũ);
  tin: CHỈ tin đỏ USD của Forex Factory, đọc từ `lich_tin.csv` cạnh file này (cập nhật bằng lay_lich_tin.py). Từ vòng 4 không còn giờ cố định
  (TIN rỗng; TIN_CU = 08:30 và 10:00 mỗi ngày của các vòng 1 – 3). File bắt đầu từ 18/10/2026 ⇒ giai đoạn học KHÔNG có mốc tin nào. Định dạng (UTF-8, có dòng tiêu đề):
      ngay,gio_ny,ten                 ngay = YYYY-MM-DD theo lịch New York; gio_ny = HH:MM giờ New York; ten = tên tin
      2026-07-02,08:30,Nonfarm

LUẬT
  Nến VÀO (nến kế nến xác nhận) mở trong [mốc − truoc, mốc + sau) phút → không vào.
  Nến giữ cuối cùng = nến ngay trước nến của mốc kế tiếp sau nến vào. Hết nến đó mà chưa chạm stop-loss / đích thì thoát ở giá ĐÓNG của nó:
  res = 4 (hết giờ), R dở dang đã trừ phí, dong_som = True, moc_ten = tên mốc. Lệnh chạm stop-loss / đích trước mốc không đổi gì.

CHỖ SPEC CHƯA RÕ, ĐÃ QUYẾT
  1. Phiên có dữ liệu bắt đầu trễ hơn mốc từ `sau` phút trở lên thì mốc đó coi như không có trong phiên (không vẽ, không cấm).
  2. Mốc rơi vào chỗ thiếu nến: nến của mốc = nến kế tiếp có dữ liệu trong phiên; không còn nến nào thì phiên tự hết, không phải đóng sớm.
  3. Hai mốc trùng đúng một giờ: gộp tên bằng ' + '.
  4. mfe / mae của lệnh đóng sớm tính cả nến thoát (thoát ở giá đóng), như lệnh hết giờ của sim.py."""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LICH = os.path.join(HERE, 'lich_tin.csv')
NY = 'America/New_York'
SAU, TRUOC = 15, 0
MO_CUA = ((570, 'mở cửa phiên Mỹ 09:30'),)
BA_MOC = ((1080, 'mở cửa phiên Á 18:00'), (180, 'mở cửa phiên Âu 03:00')) + MO_CUA          # mặc định của các vòng 1 – 3
TIN = ()                                      # giờ tin cố định mỗi ngày khi không có lịch
TIN_CU = ((510, 'giờ tin 08:30'), (600, 'giờ tin 10:00'))


def phut_ny(t):
    """Phút trong ngày theo giờ New York của các mốc giây UTC."""
    x = pd.to_datetime(np.asarray(t), unit='s', utc=True).tz_convert(NY)
    return np.asarray(x.hour * 60 + x.minute, np.int64)


def doc_lich(path=None):
    """Lịch tin → DataFrame (t, ten); None nếu không có file hoặc file không có dòng nào."""
    path = LICH if path is None else path
    if not os.path.exists(path):
        return None
    X = pd.read_csv(path, dtype=str, encoding='utf-8-sig').dropna(how='all')
    if not {'ngay', 'gio_ny', 'ten'} <= set(X.columns):
        raise ValueError('lich_tin.csv phải có các cột ngay, gio_ny, ten')
    if not len(X):
        return None
    t = pd.to_datetime(X.ngay.str.strip() + ' ' + X.gio_ny.str.strip(), format='%Y-%m-%d %H:%M').dt.tz_localize(NY).dt.tz_convert('UTC')
    return pd.DataFrame(dict(t=((t - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(seconds=1)).to_numpy(np.int64), ten=('tin: ' + X.ten.fillna('').str.strip()).to_numpy(object)))


def moc_nen(D, tin=True, sau=SAU, lich=None, mo_cua=MO_CUA):
    """Mọi mốc có trong dữ liệu, sắp theo thời gian (xem đầu file). tin = False: chỉ mốc mở cửa. mo_cua: ((phút trong ngày theo giờ New York, tên), …). lich: đường dẫn lịch tin khác mặc định."""
    t, s = np.asarray(D.t), np.asarray(D.sess)
    a = np.flatnonzero(np.r_[True, s[1:] != s[:-1]]); b = np.r_[a[1:], len(t)]          # phiên = [a, b)
    ua = (phut_ny(t[a]) - 1080) % 1440                                                 # phút kể từ 18:00 của nến đầu phiên
    L = doc_lich(lich) if tin else None
    rows = []
    for loai, ds in (('mo_cua', mo_cua), ('tin', TIN if tin and L is None else ())):
        for m, ten in ds:
            T = t[a] + ((m - 1080) % 1440 - ua) * 60
            rows += [(int(x), ten, loai, k) for k, x in enumerate(T) if t[a[k]] < x + sau * 60]
    if L is not None:
        k = np.searchsorted(t[a], L.t.values, side='right') - 1
        rows += [(int(x), n, 'tin', int(q)) for x, n, q in zip(L.t, L.ten, k) if q >= 0]
    out = []
    for x, ten, loai, k in sorted(rows, key=lambda r: (r[0], r[2])):
        i = a[k] + int(np.searchsorted(t[a[k]:b[k]], x))
        if i == b[k]:
            continue
        if out and out[-1]['t'] == x:
            out[-1]['ten'] += ' + ' + ten
        else:
            out.append(dict(bar=int(i), ten=ten, loai=loai, t=x, sess=int(s[i])))
    return pd.DataFrame(out, columns=['bar', 'ten', 'loai', 't', 'sess'])


def cam(D, i_vao, M=None, sau=SAU, truoc=TRUOC, **kw):
    """Tên mốc cấm từng nến vào ('' nếu được vào). M = moc_nen(D) dựng sẵn; kw → moc_nen."""
    M = moc_nen(D, sau=sau, **kw) if M is None else M
    i = np.asarray(i_vao, np.int64)
    out = np.full(len(i), '', object)
    if not len(M) or not len(i):
        return out
    x, m = np.asarray(D.t)[i], M.t.values
    q = np.searchsorted(m, x, side='right') - 1                                       # mốc gần nhất đã tới
    ok = (q >= 0) & (x - m[np.maximum(q, 0)] < sau * 60)
    out[ok] = M.ten.values[q[ok]]
    if truoc:
        p = np.minimum(q + 1, len(m) - 1)
        ok = (out == '') & (m[p] > x) & (m[p] - x <= truoc * 60)
        out[ok] = M.ten.values[p[ok]]
    return out


def nen_cuoi(D, i_vao, M):
    """(nến giữ cuối cùng, tên mốc kế tiếp) của lệnh vào ở nến i_vao; không có mốc nào tới hết phiên thì (n, '')."""
    i = np.asarray(i_vao, np.int64)
    last, ten = np.full(len(i), len(D.t), np.int64), np.full(len(i), '', object)
    if len(M):
        q = np.searchsorted(M.t.values, np.asarray(D.t)[i], side='right')
        ok = q < len(M)
        ok[ok] = M.sess.values[q[ok]] == np.asarray(D.sess)[i[ok]]
        last[ok], ten[ok] = M.bar.values[q[ok]] - 1, M.ten.values[q[ok]]
    return last, ten


def ap(D, T, tin=True, sau=SAU, truoc=TRUOC, cost=.5, lich=None, mo_cua=MO_CUA):
    """Áp luật lên bảng lệnh đã chấm bằng trap.score. Trả bảng mới, đánh lại chỉ số từ 0, có thêm dong_som, moc_ten."""
    M = moc_nen(D, tin=tin, sau=sau, lich=lich, mo_cua=mo_cua)
    T = T[cam(D, T.i_fill.values, M, sau, truoc) == ''].reset_index(drop=True)
    i, sd, f = T.i_fill.values.astype(np.int64), T.side.values, T.fill.values
    last, ten = nen_cuoi(D, i, M)
    X = {}
    for k in 'po':
        e = T[f'i_exit_{k}'].values
        cut = e > last
        z = np.where(cut, last, e)
        pnl = np.where(cut, sd * (D.c[z] - f), T[f'pnl_{k}'].values)
        X.update({f'res_{k}': np.where(cut, 4, T[f'res_{k}'].values), f'pnl_{k}': pnl, f'i_exit_{k}': z,
                  f'R_{k}': np.where(cut, (pnl - cost) / T.s.values, T[f'R_{k}'].values)})
        if k == 'p':
            som, mfe, mae = cut, T.mfe.values.copy(), T.mae.values.copy()
            for q in np.flatnonzero(cut):
                hi, lo = D.h[i[q]:z[q] + 1].max(), D.l[i[q]:z[q] + 1].min()
                up, dn = (hi - f[q], f[q] - lo) if sd[q] > 0 else (f[q] - lo, hi - f[q])
                mfe[q], mae[q] = max(up, 0.), max(dn, 0.)
    X['sure'] = (X['res_p'] == X['res_o']) & (X['i_exit_p'] == X['i_exit_o'])
    return T.assign(mfe=mfe, mae=mae, **X, dong_som=som, moc_ten=np.where(som, ten, ''))
