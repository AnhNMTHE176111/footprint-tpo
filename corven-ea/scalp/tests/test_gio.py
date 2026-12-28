# -*- coding: utf-8 -*-
"""Test gio.py (luật giờ cấm, SPEC-BAN6 mục 7.1 A) và phần đo H8 của r23_vong1.py. Phiên giả dựng theo giờ New York thật (cả hai tuần đổi giờ);
dữ liệu thật chỉ xét giai đoạn học."""
import types

import numpy as np
import pandas as pd
import pytest

import gio
import lay_lich_tin
import r23_vong1 as r23
import sim
import trap
import v6
from trap import data
from test_trap import need_cache, side, random_bars, SEEDS

UTC0 = pd.Timestamp(0, tz='UTC')


def giay(s):
    return int((pd.Timestamp(s, tz='America/New_York').tz_convert('UTC') - UTC0) // pd.Timedelta(seconds=1))


def phien(*ngay, bo=(), tu='18:00', den='17:00', gia=100.):
    """Các phiên M1 đủ nến: mỗi phần tử = ngày bắt đầu (18:00 hôm đó → 17:00 hôm sau), giờ New York. bo = các khoảng ('…', '…') thiếu nến. Giá phẳng."""
    t, s = [], []
    for k, d in enumerate(ngay):
        a = giay(f'{d} {tu}'); b = giay(f'{(pd.Timestamp(d) + pd.Timedelta(days=1)).date()} {den}')
        x = np.arange(a, b, 60); t.append(x); s.append(np.full(len(x), k))
    t, s = np.concatenate(t), np.concatenate(s)
    ok = np.ones(len(t), bool)
    for a, b in bo:
        ok &= (t < giay(a)) | (t >= giay(b))
    t, s = t[ok], s[ok]; n = len(t)
    f = lambda v: np.full(n, float(v))
    return types.SimpleNamespace(t=t, sess=s, n=n, o=f(gia), h=f(gia + 1), l=f(gia - 1), c=f(gia), tick=.25)


def nen(D, s):
    j = int(np.searchsorted(D.t, giay(s))); assert D.t[j] == giay(s)
    return j


TIN_GOC = gio.TIN


def gio_ny(D, i):
    return pd.to_datetime(D.t[i], unit='s', utc=True).tz_convert('America/New_York').strftime('%H:%M')


@pytest.fixture(autouse=True)
def khong_lich(monkeypatch, tmp_path):
    """Test không phụ thuộc việc người dùng có đặt lich_tin.csv cạnh gio.py hay không."""
    monkeypatch.setattr(gio, 'LICH', str(tmp_path / 'khong_co.csv'))
    monkeypatch.setattr(gio, 'TIN', gio.TIN_CU)                              # máy móc của mốc được test bằng giờ cố định; mặc định: test_mac_dinh_tin


def test_mac_dinh_tin(monkeypatch, tmp_path):
    """Mặc định không có giờ tin cố định: không lịch thì chỉ còn mở cửa phiên Mỹ; có lịch thì thêm đúng tin trong lịch."""
    monkeypatch.setattr(gio, 'TIN', TIN_GOC)
    D = phien('2026-07-01', '2026-07-02')
    assert TIN_GOC == () and [gio_ny(D, i) for i in gio.moc_nen(D).bar] == ['09:30'] * 2
    p = tmp_path / 'l.csv'
    p.write_text('ngay,gio_ny,ten\n2026-07-02,08:30,"Non-Farm, Unemployment"\n', encoding='utf-8')
    assert [gio_ny(D, i) for i in gio.moc_nen(D, lich=str(p)).bar] == ['08:30', '09:30', '09:30']


def test_lay_lich_tin():
    e = lambda d, t, c='USD', i='High': dict(date=d, title=t, country=c, impact=i)
    x = [e('2026-07-02T08:30:00-04:00', 'B'), e('2026-07-02T08:30:00-04:00', 'A'), e('2026-07-02T09:00:00-04:00', 'C', 'EUR'), e('2026-07-02T10:00:00-04:00', 'D', i='Medium'),
         e('2026-07-03T10:16:00-04:00', 'Không giờ'), e('2026-07-05T18:00:00+00:00', 'E')]
    cu = pd.DataFrame([['2026-07-01', '08:30', 'cũ'], ['2026-07-03', '08:30', 'đã huỷ']], columns=['ngay', 'gio_ny', 'ten'])
    assert lay_lich_tin.gop(cu, x).values.tolist() == [['2026-07-01', '08:30', 'cũ'], ['2026-07-02', '08:30', 'A, B'], ['2026-07-05', '14:00', 'E']]
    assert lay_lich_tin.gop(cu, {'events': []}).equals(cu)


# ================================================================ mốc
def test_moc_dung_nen():
    D = phien('2026-07-01', '2026-07-02')
    M = gio.moc_nen(D)
    assert [gio_ny(D, i) for i in M.bar] == ['08:30', '09:30', '10:00'] * 2
    assert M.sess.tolist() == [0] * 3 + [1] * 3 and (D.t[M.bar] == M.t).all()
    assert M.loai.tolist() == ['tin', 'mo_cua', 'tin'] * 2 and M.ten.iloc[1] == 'mở cửa phiên Mỹ 09:30'
    assert [gio_ny(D, i) for i in gio.moc_nen(D, tin=False).bar] == ['09:30'] * 2


def test_ba_moc_cu():
    """Truyền mo_cua = BA_MOC thì có lại ba mốc mở cửa của các vòng 1 – 3."""
    D = phien('2026-07-01', '2026-07-02')
    M = gio.moc_nen(D, mo_cua=gio.BA_MOC)
    assert [gio_ny(D, i) for i in M.bar] == ['18:00', '03:00', '08:30', '09:30', '10:00'] * 2
    assert M.loai.tolist() == ['mo_cua', 'mo_cua', 'tin', 'mo_cua', 'tin'] * 2
    j = [nen(D, '2026-07-02 ' + x) for x in ('03:05', '18:05')]
    assert gio.cam(D, j, mo_cua=gio.BA_MOC).tolist() == ['mở cửa phiên Âu 03:00', 'mở cửa phiên Á 18:00'] and gio.cam(D, j).tolist() == ['', '']
    X = cham_lenh(D, '02:50', 1, 10, mo_cua=gio.BA_MOC)[1]
    assert (gio_ny(D, X.i_exit_p[0]), X.moc_ten[0]) == ('02:59', 'mở cửa phiên Âu 03:00')


@side
def test_phien_a_au_khong_khoa(sd):
    """Vào 03:05 và 18:05 được; lệnh vắt qua 03:00 giữ tới đích như chấm không luật giờ."""
    D = phien('2026-07-01', '2026-07-02')
    for s in ('03:05', '18:05'):
        assert len(cham_lenh(D, s, sd, 10)[1]) == 1
    k = nen(D, '2026-07-02 03:20')
    D.h[k], D.l[k] = (121, 99) if sd > 0 else (101, 79)
    T, X = cham_lenh(D, '02:50', sd, 10)
    assert (X.res_p[0], X.i_exit_p[0], X.dong_som[0], X.moc_ten[0]) == (1, k, False, '')
    pd.testing.assert_frame_equal(X[T.columns], T, check_dtype=False)


@pytest.mark.parametrize('truoc, sau', [('2026-03-05', '2026-03-08'), ('2026-10-29', '2026-11-01')], ids=['sang giờ mùa hè', 'về giờ mùa đông'])
def test_doi_gio_mua_he(truoc, sau):
    """Giờ UTC của mốc lệch một tiếng giữa hai phiên, giờ New York thì không."""
    D = phien(truoc, sau)
    M = gio.moc_nen(D, mo_cua=gio.BA_MOC)
    assert [gio_ny(D, i) for i in M.bar] == ['18:00', '03:00', '08:30', '09:30', '10:00'] * 2
    u = (M.t.values % 86400) // 3600
    assert abs(u[3] - u[8]) == 1


def test_phien_thieu_nen():
    D = phien('2026-07-01', bo=[('2026-07-02 09:28', '2026-07-02 09:34')])
    M = gio.moc_nen(D).set_index('ten')
    b = M.bar['mở cửa phiên Mỹ 09:30']
    assert gio_ny(D, b) == '09:34' and gio_ny(D, b - 1) == '09:27'
    assert gio.cam(D, [b, b + 10, b + 11]).tolist() == ['mở cửa phiên Mỹ 09:30'] * 2 + ['']      # đếm theo đồng hồ: 09:34, 09:44, 09:45
    # phiên bắt đầu trễ: mốc đã qua từ 15 phút trở lên thì không có; mới qua 5 phút thì nến đầu phiên là nến của mốc
    D = phien('2026-07-01', tu='20:21')
    B = dict(mo_cua=gio.BA_MOC)
    assert gio.moc_nen(D, **B).ten.iloc[0] == 'mở cửa phiên Âu 03:00'
    D = phien('2026-07-01', tu='18:05')
    assert gio.moc_nen(D, **B).bar.iloc[0] == 0 and gio.cam(D, [0, 9, 10], **B).tolist() == ['mở cửa phiên Á 18:00'] * 2 + ['']
    # phiên nghỉ sớm lúc 09:00: không có mốc 09:30, 10:00
    D = phien('2026-07-02', den='09:00')
    assert gio.moc_nen(D).ten.tolist() == ['giờ tin 08:30']


def test_lich_tin(tmp_path):
    D = phien('2026-07-01', '2026-07-02')
    p = tmp_path / 'lich.csv'
    p.write_text('ngay,gio_ny,ten\n2026-07-02,08:30,Nonfarm\n2026-07-02,14:00,FOMC\n2026-07-02,09:30,Tin trùng giờ\n2026-07-02,17:30,Lúc nghỉ\n2025-01-01,08:30,Ngoài dữ liệu\n', encoding='utf-8')
    M = gio.moc_nen(D, lich=str(p))
    assert [(k, gio_ny(D, i)) for k, i in zip(M.sess, M.bar)] == [(0, '08:30'), (0, '09:30'), (0, '14:00'), (1, '09:30')]
    assert M.ten[0] == 'tin: Nonfarm' and M.ten[1] == 'mở cửa phiên Mỹ 09:30 + tin: Tin trùng giờ'
    assert 'tin: Nonfarm' not in set(gio.moc_nen(D, tin=False, lich=str(p)).ten)
    p.write_text('ngay,gio_ny,ten\n', encoding='utf-8')                      # file rỗng → quay về giờ cố định
    assert gio.moc_nen(D, lich=str(p)).equals(gio.moc_nen(D))
    p.write_text('ngay,ten\n2026-07-02,x\n', encoding='utf-8')
    with pytest.raises(ValueError):
        gio.moc_nen(D, lich=str(p))


# ================================================================ cấm vào, đóng sớm
def test_cam_15_phut():
    D = phien('2026-07-01', '2026-07-02')
    f = lambda s, **k: gio.cam(D, [nen(D, '2026-07-02 ' + s)], **k)[0]
    for s, t in (('09:29', ''), ('09:30', 'mở cửa phiên Mỹ 09:30'), ('09:44', 'mở cửa phiên Mỹ 09:30'), ('09:45', ''), ('09:59', ''), ('10:00', 'giờ tin 10:00'), ('10:14', 'giờ tin 10:00'),
                 ('10:15', ''), ('16:59', ''), ('18:00', ''), ('18:05', ''), ('03:00', ''), ('03:05', '')):
        assert f(s) == t, s
    assert f('09:29', truoc=5) == f('09:25', truoc=5) == 'mở cửa phiên Mỹ 09:30' and f('09:24', truoc=5) == ''
    assert f('09:49', sau=20) == 'mở cửa phiên Mỹ 09:30' and f('10:00', tin=False) == ''
    assert gio.cam(D, np.zeros(0, int)).tolist() == []


def cham_lenh(D, s, sd, sl, **kw):
    """Lệnh market có nến VÀO mở lúc s (02/07), stop-loss sl điểm → (chấm cũ, chấm có luật giờ)."""
    j = nen(D, '2026-07-02 ' + s) - 1
    T = trap.score(D, pd.DataFrame(dict(i_sig=[j], side=[sd], sl=[D.o[j + 1] - sd * sl])), one=False)
    return T, gio.ap(D, T, **kw)


@side
def test_dong_som(sd):
    D = phien('2026-07-01')
    k = nen(D, '2026-07-02 09:29')
    D.c[k] = 100 + sd * 3; D.h[k], D.l[k] = (104, 99) if sd > 0 else (101, 96)
    D.o[k + 1] = 100 + sd * 30                                               # giá mở cửa phiên Mỹ nhảy tới: không được dùng
    T, X = cham_lenh(D, '09:15', sd, 10)
    r = X.iloc[0]
    assert T.res_p[0] == 1 and T.i_exit_p[0] == k + 1                        # chấm cũ: thắng nhờ cú nhảy lúc 09:30
    assert (r.res_p, r.i_exit_p, r.pnl_p, r.R_p, r.dong_som, r.moc_ten, r.mfe, r.mae, r.sure) == (4, k, 3, .25, True, 'mở cửa phiên Mỹ 09:30', 4, 1, True)
    assert (r.res_o, r.i_exit_o, r.R_o) == (4, k, .25)
    _, X = cham_lenh(D, '09:29', sd, 10)                                     # vào ngay nến trước mốc: giữ đúng một nến
    assert (X.i_exit_p[0], X.i_fill[0], X.dong_som[0]) == (k, k, True)
    assert len(cham_lenh(D, '09:30', sd, 10)[1]) == len(cham_lenh(D, '09:44', sd, 10)[1]) == 0 and len(cham_lenh(D, '09:45', sd, 10)[1]) == 1
    assert len(cham_lenh(D, '09:28', sd, 10, truoc=5)[1]) == 0
    r = cham_lenh(D, '09:45', sd, 10)[1].iloc[0]                             # mốc kế tiếp là giờ tin 10:00; tắt giờ tin thì giữ tiếp
    assert (gio_ny(D, r.i_exit_p), r.moc_ten) == ('09:59', 'giờ tin 10:00')
    r = cham_lenh(D, '09:45', sd, 10, tin=False)[1].iloc[0]
    assert not r.dong_som and r.moc_ten == ''


@side
def test_cham_truoc_moc_khong_doi(sd):
    for hm in ('09:20', '09:29'):                                            # chạm đích / stop-loss trước mốc, kể cả ngay trong nến cuối cùng
        for thang in (True, False):
            D = phien('2026-07-01')
            k = nen(D, '2026-07-02 ' + hm); g = sd if thang else -sd
            D.h[k], D.l[k] = (121, 99) if g > 0 else (101, 79)
            T, X = cham_lenh(D, '09:16', sd, 10)
            assert T.res_p[0] == (1 if thang else 2) and T.i_exit_p[0] == k and not X.dong_som[0]
            pd.testing.assert_frame_equal(X[T.columns], T, check_dtype=False)


def test_het_phien_va_het_gio_khong_phai_dong_som():
    D = phien('2026-07-01', '2026-07-02')
    T, X = cham_lenh(D, '16:30', 1, 10)
    assert T.res_p[0] == 4 and gio_ny(D, X.i_exit_p[0]) == '16:59' and not X.dong_som[0]


def test_thieu_nen_quanh_moc():
    D = phien('2026-07-01', bo=[('2026-07-02 09:25', '2026-07-02 09:33')])
    X = cham_lenh(D, '09:16', 1, 10)[1]
    assert gio_ny(D, X.i_exit_p[0]) == '09:24' and X.dong_som[0]


# ================================================================ H8: vào bằng limit
def rong():
    return gio.moc_nen(phien('2026-07-01')).iloc[:0]


def b_(rows, sess=None):
    b = types.SimpleNamespace(**dict(zip('ohlc', np.array(rows, float).T)))
    b.n = len(b.o); b.t = np.arange(b.n) * 60; b.sess = np.zeros(b.n, np.int64) if sess is None else np.array(sess); b.tick = .25
    return b


@side
def test_limit_ca_tay(sd):
    XN = (92, 100, 90, 99)                                                   # nến xác nhận: giữa nến = 95; stop-loss 89 → 6 điểm, đích 107
    P = (99, 101, 97, 99)

    def run(*rows, sl=89., M=None):
        b = b_([XN] + list(rows))
        if sd < 0:
            b.o, b.c, b.h, b.l = 200 - b.o, 200 - b.c, 200 - b.l, 200 - b.h; sl = 200 - sl
        r = r23.vao_limit(b, pd.DataFrame(dict(side=[sd], i_sig=[0], sl=[sl])), rong() if M is None else M).iloc[0]
        return (r.tt, r.i_fill, r.i_exit_p, r.res_p) + ((round(r.R_p * 6, 6),) if r.tt == 'khop' else ())
    assert run(P, P, P, (99, 99, 94, 95)) == ('khong_khop', -1, -1, 0)       # chỉ chờ 3 nến
    assert run(P, (99, 100, 95, 98), P, P) == ('khong_khop', -1, -1, 0)      # chạm đúng giá, chưa đi qua
    assert run(P, P, (99, 100, 94.75, 98), (98, 107, 97, 106)) == ('khop', 3, 4, 1, 11.5)
    assert run((99, 107, 94, 100), (100, 101, 96, 97)) == ('khop', 1, 2, 4, 1.5)      # nến khớp chạm đích: không tính; hết dữ liệu → giá đóng
    assert run((99, 108, 89, 100), P) == ('khop', 1, 1, 2, -6.5)             # nến khớp chạm stop-loss → thua
    assert run((94, 96, 93, 95), (95, 95, 88, 90)) == ('khop', 1, 2, 2, -5.5)         # mở cửa đã ở giá tốt hơn: khớp 94
    assert run((99, 100, 94, 98), (88, 90, 87, 89)) == ('khop', 1, 2, 2, -7.5)        # nhảy qua stop-loss
    assert run((99, 100, 94, 98), (98, 110, 88, 99)) == ('khop', 1, 2, 2, -6.5)       # chạm cả hai → thua
    assert run(P, sl=93.25)[0] == 'bo'                                       # stop-loss cách limit 1,75 điểm


def test_limit_giua_nen_lam_tron():
    b = b_([(90, 100.25, 90, 95)])                                           # giữa = 95,125
    assert r23.gia_limit(b, np.array([0, 0]), np.array([1, -1])).tolist() == [95., 95.25]


@pytest.mark.parametrize('seed', SEEDS)
def test_limit_doi_chieu_sim(seed):
    """Không mốc giờ: khớp sim.run (kịch bản xấu) ở mọi lệnh, trừ luật 'nến khớp không được tính chạm đích' của SPEC."""
    b, r = random_bars(seed); b.tick = .25
    j = np.arange(5, b.n - 1); sd = r.choice([1, -1], len(j))
    lim = r23.gia_limit(b, j, sd); s = r.integers(8, 25, len(j)) / 4
    X = r23.vao_limit(b, pd.DataFrame(dict(side=sd, i_sig=j, sl=lim - sd * s)), rong(), max_bars=40)
    Y = sim.run(b, j, sd, s, entry_px=lim, wait=3, max_bars=40)
    khac = 0
    for x, res, pnl, a, z in zip(X.itertuples(), Y['res'], Y['pnl'], Y['i_fill'], Y['i_exit']):
        if x.tt == 'bo':
            assert b.sess[x.i_sig + 1] != b.sess[x.i_sig]; continue
        assert (x.tt == 'khop') == (res > 0)
        if res > 0:
            assert x.i_fill == a
            if res == 1 and z == a:
                khac += 1; continue
            assert (x.res_p, x.i_exit_p) == (res, z) and x.R_p == pytest.approx((pnl - .5) / x.s)
    assert (X.tt == 'khop').sum() > 100 and khac < 40


def test_limit_huy_o_moc():
    D = phien('2026-07-01')
    k = nen(D, '2026-07-02 09:28')
    D.h[k - 1], D.l[k - 1] = 110, 90                                         # nến xác nhận 09:27 → giữa 100; sau đó giá đứng trên limit
    for a in 'ohlc':
        getattr(D, a)[k:] += 5
    S = pd.DataFrame(dict(side=[1], i_sig=[k - 1], sl=[90.]))
    D.l[k + 2] = 95                                                          # 09:30 mới quay về: lệnh đã huỷ
    assert r23.vao_limit(D, S).tt[0] == 'khong_khop'
    D.l[k + 1] = 95                                                          # 09:29 khớp → đóng ngay ở giá đóng nến đó
    r = r23.vao_limit(D, S).iloc[0]
    assert (r.tt, r.i_fill, r.i_exit_p, r.res_p, r.dong_som) == ('khop', k + 1, k + 1, 4, True) and r.R_p == pytest.approx(4.5 / 10)
    assert r23.vao_limit(D, S.assign(i_sig=k + 1)).tt[0] == 'bo'             # nến kế là 09:30: không đặt lệnh


# ================================================================ dữ liệu thật, giai đoạn học
@pytest.fixture(scope='module')
def real():
    D = data.load('NQ'); P = v6.prep(D); m = data.split_mask(D, 'DEV')
    S, T = v6.bang_review(D, P, m)
    return types.SimpleNamespace(D=D, P=P, m=m, S=S, T=T)


@need_cache
def test_that_mod_ny(real):
    """mod_ny đúng là phút MỞ nến theo giờ New York có giờ mùa hè, và khối lượng bung đúng ở nến 09:30."""
    D, mod = real.D, trap.feat.load(real.D)['mod_ny']
    np.testing.assert_array_equal(mod, gio.phut_ny(D.t))
    v = pd.Series(D.v[real.m]).groupby(mod[real.m]).median()
    assert v[570] > 4 * v[569] and v[1080] > 1.5 * v[1081]


@need_cache
def test_that_luat_gio(real):
    """Viết lại luật bằng đồng hồ New York, từng lệnh một."""
    D, T = real.D, real.T
    T0 = v6.trades6(D, real.S, gio=False)
    mod = gio.phut_ny(D.t); MOC = [m for m, _ in gio.MO_CUA]                      # lịch tin chưa phủ giai đoạn học
    assert (D.s_nbar[np.unique(D.sess[real.m])] > 800).all()
    cam = np.array([any(0 <= (x - m) % 1440 < 15 for m in MOC) for x in mod[T0.i_fill]])
    k = T0[~cam].reset_index(drop=True)
    assert (k.i_sig.values == T.i_sig.values).all() and cam.sum() > 30
    # nến giữ của lệnh không bao giờ chạm mốc nào; lệnh không đóng sớm y hệt chấm cũ
    for w in T.itertuples():
        x = mod[w.i_fill:w.i_exit_p + 1]
        assert not np.isin(x[1:], MOC).any()
        if w.dong_som:
            assert mod[w.i_exit_p + 1] in MOC and w.pnl_p == w.side * (D.c[w.i_exit_p] - w.fill) and w.res_p == 4
    f = ~T.dong_som.values
    c = list(T0.columns)
    pd.testing.assert_frame_equal(T.loc[f, c], k.loc[f, c], check_dtype=False)
    assert (k.i_exit_p.values[~f] > T.i_exit_p.values[~f]).all() and (~f).sum() > 5
