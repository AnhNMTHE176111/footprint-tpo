# -*- coding: utf-8 -*-
"""Trang xem lệnh của sổ M5 ngoài zone (ve_m5.py): đổi chỉ số M1 → M5, các chỗ vá khuôn, chữ và cờ của từng lệnh khớp bảng m5.bang_review5, không có gì
sau 16/10/2026, và trang đã dựng trong out/ đúng là trang của mã hiện tại."""
import json
import os
import types

import numpy as np
import pandas as pd
import pytest

import bc
import bong
import gio
import m5
import m5d
import structure
import ve_m5
import ve_sl
import ve_v6
import ve_v7
import ve_v8
import vung
from trap import data
from test_trap import need_cache as _nc

need_cache = pytest.mark.skipif(_nc.args[0] or not os.path.exists(vung.ZONE), reason='không có bộ đệm NQ hoặc chưa chạy dung_zone.py')
TRANG = os.path.join(ve_m5.HERE, 'out', 'xem_lenh_m5_vong2.html')
NS = types.SimpleNamespace
F = ve_m5.FILTERS


def doc_khuon():
    with open(ve_m5.KHUON, encoding='utf-8') as f:
        return f.read()


# ================================================================ hàm lẻ, không cần dữ liệu thật
def test_muc_va_bo_loc():
    assert ve_m5.CTX == list(m5.MUC5) and [t for _, t, _ in ve_m5.MUC] == [m5.TEN5[k] for k in m5.MUC5] and set(ve_m5.MO_TA) == set(m5.MUC5)
    assert [k for k, t, _ in ve_m5.MUC if not t.startswith('Không vào')] == list(m5.VAO5)            # khuôn nhận ra mục không vào bằng chữ này
    assert len(F) == len(set(F)) == 19 <= 30 and F[:5] == ve_v8.FILTERS[:5]
    mo = ve_m5.MO_TA
    assert 'nhịp hồi rõ' in mo['thuan_ct'] and 'phải đợi nhịp hồi rõ ràng' in mo['chua_hoi'] and 'chuỗi mất cân bằng phe thắng' in mo['thieu_ung'] and '60 nến M5' in mo['pha_range']
    assert not any('M1' in x for x in mo.values()) and 'trên 40 điểm' in ve_m5.SL_INFO and 'từ 64 điểm' in ve_m5.SL_INFO
    assert (vung.W_BRK, m5.K_T) == (60, 3.0)                                                          # hai con số viết trong mô tả


def test_chu_zone5():
    D = NS(t=np.array([0, int(pd.Timestamp('2026-08-17 14:04', tz='UTC').timestamp())]))
    assert ve_m5.chu_zone5(D, NS(zv_id=-1), '') == 'không ghé zone nào'
    assert ve_m5.chu_zone5(D, NS(zv_id=7, zv_qua=14, zv_gt_tu=1), 'Z') == (
        'Z (giá đóng cửa đã xuyên qua zone 14 lần; thành vùng giá trị từ 21:04 ngày 17/08): không vào')


def gia_lap():
    """12 nến M1 → 4 nến M5 (5, 5, 1, 1 nến M1: hai nến cuối thiếu phút)."""
    D = NS(n=12)
    D5 = NS(n=4, m1_of=np.array([0] * 5 + [1] * 5 + [2, 3]))
    T = pd.DataFrame(dict(i_sig=[4, 9], i_k0=[0, 0], j5=[0, 1], k0_5=[0, 0], i_fill=[5, 10], i_exit_p=[9, 11], i_exit_o=[5, 11], k_TRAPB=[0, 1], zv_gt_tu=[-1, 3]))
    return D, D5, T


def test_bang_trang():
    D, D5, T = gia_lap(); goc = T.copy()
    X = ve_m5.bang_trang(D, D5, T)
    pd.testing.assert_frame_equal(T, goc)                                                             # không đụng bảng gốc
    assert X.columns.is_unique
    assert {k: X[k].tolist() for k in ('i_sig', 'i_k0', 'i_fill', 'i_exit_p', 'i_exit_o')} == dict(i_sig=[0, 1], i_k0=[0, 0], i_fill=[1, 2], i_exit_p=[1, 3], i_exit_o=[1, 3])
    for k in ('i_sig', 'i_k0', 'i_fill', 'i_exit_p', 'i_exit_o'):
        assert X[k + '_m1'].tolist() == goc[k].tolist()
    assert X.k_TRAPB.tolist() == [0, 1] and X.zv_gt_tu.tolist() == [-1, 3]                            # cột đã là M5, và cột cố ý giữ M1: không đổi


@pytest.mark.parametrize('cot, v', [('i_fill', 11), ('i_fill', 4), ('i_exit_p', 12), ('i_exit_o', -1), ('i_exit_p', 4)])
def test_bang_trang_bao_loi(cot, v):
    """Nến vào không liền sau nến xác nhận, nến ngoài dữ liệu, nến thoát trước nến vào: báo lỗi."""
    D, D5, T = gia_lap()
    T.loc[0, cot] = v
    with pytest.raises(AssertionError):
        ve_m5.bang_trang(D, D5, T)


def test_sang_5_va_zone_5():
    D, D5, _ = gia_lap()
    assert ve_m5.sang_5(D5, [0, 4, 5, 11, 12]).tolist() == [0, 0, 1, 3, 4]                            # 12 = số nến M1 = chưa bao giờ → 4 = số nến M5
    Z = pd.DataFrame(dict(i_known=[0, 7], i_exp=[6, 12], lo=[1., 2.]), index=[3, 9])
    X = ve_m5.zone_5(D5, Z)
    assert X.index.tolist() == [3, 9] and X.i_known.tolist() == [0, 1] and X.i_exp.tolist() == [1, 4] and Z.i_exp.tolist() == [6, 12]


def test_va_khuon_moi_cho_dung_mot_lan():
    s = doc_khuon(); x = ve_m5.va_khuon(s)
    assert len(ve_m5.VA) == 6
    for cu, moi in ve_m5.VA:
        assert s.count(cu) == 1 and (not moi or x.count(moi) == 1)
    assert len(x) - len(s) == sum(len(b) - len(a) for a, b in ve_m5.VA)
    assert 'const held=R.hm?R.hm[i]:r[2]-r[1],' in x and '<button id="tf" hidden ' in x
    assert "$('tf').click()" not in x and "e.key==='m'" not in x and "else if(e.key==='ArrowLeft')go(-1);else if(e.key==='d'" in x      # chuỗi else if vẫn liền
    assert x.count('r[6]*(R.tfm||1)') == 3 and "M'+r[6]:" not in x and 'M${r[6]}' not in x


@pytest.mark.parametrize('i', range(6))
def test_khuon_thieu_mot_chuoi_thi_bao_loi(i):
    s = doc_khuon(); cu = ve_m5.VA[i][0]
    with pytest.raises(AssertionError, match='khuôn đã đổi'):
        ve_m5.va_khuon(s.replace(cu, ''))
    with pytest.raises(AssertionError, match='khuôn đã đổi'):
        ve_m5.va_khuon(s + cu)


def test_ghi5(tmp_path):
    truoc = open(ve_m5.KHUON, 'rb').read(); p = tmp_path / 'a.html'
    ve_m5.ghi5(dict(tfm=5, chu='é'), str(p))
    x = p.read_text(encoding='utf-8')
    assert x == ve_m5.va_khuon(doc_khuon()).replace('/*DATA*/null', '{"tfm":5,"chu":"é"}')
    assert open(ve_m5.KHUON, 'rb').read() == truoc                                                    # file khuôn dùng chung không đổi


# ================================================================ dữ liệu thật, CHỈ giai đoạn học
@pytest.fixture(scope='module')
def tr():
    D = data.load('NQ'); D5 = m5d.load(D)
    out, T = ve_m5.build(D)
    im = np.flatnonzero(data.split_mask(D5, 'DEV')); A, N = int(im[0]), int(im[-1]) + 1
    return dict(D=D, D5=D5, R=out, T=T, A=A, N=N, Z=bc.Nguon(D).Z, P5=m5.prep(D5), t=D5.t[A:N])


@need_cache
def test_so_lenh_tung_muc(tr):
    R, T = tr['R'], tr['T']
    assert len(R['tr']) == len(T) == len(R['hm']) == 509 and [t['t'] for t in R['tabs']] == [m5.TEN5[k] for k in m5.MUC5]
    assert [r[20] for r in R['tr']] == [m5.MUC5.index(k) for k in T.nhom5]
    assert np.bincount([r[20] for r in R['tr']]).tolist() == [6, 89, 38, 105, 47, 51, 173]
    assert not (T.nhom5 == 'zone').any()


@need_cache
def test_chi_so_nen_va_gia(tr):
    """Nến: chỉ số M5 trong trang, nến vào = nến tín hiệu + 1, đúng giờ với nến M1. Giá: khớp T, đích = 2 lần stop-loss, stop-loss tới 40 điểm."""
    R, D, t = tr['R'], tr['D'], tr['t']
    assert R['n'] == len(t) == tr['N'] - tr['A']
    for r, hm, w in zip(R['tr'], R['hm'], tr['T'].itertuples()):
        assert 0 <= r[0] and r[1] == r[0] + 1 and r[1] <= r[2] < R['n'] and r[3] == w.side and r[6] == 1
        assert t[r[0]] <= D.t[w.i_sig] < t[r[0]] + 300                                                # nến M1 nằm đúng trong nến M5 của nó
        assert t[r[1]] == D.t[w.i_fill] and t[r[2]] <= D.t[w.i_exit_p] < t[r[2]] + 300
        assert hm == (D.t[w.i_exit_p] - D.t[w.i_fill]) / 60 and 5 * (r[2] - r[1]) <= hm + 4 and isinstance(hm, int)
        assert r[4] == round(w.fill * 4) and D.o[w.i_fill] == w.fill
        d = (r[4] - r[14]) * w.side
        assert 0 < d <= 160 and d == round(w.s * 4) and (r[15] - r[4]) * w.side == 2 * d
        assert r[16] == w.res_p and (len(r) == 24) == bool(w.dong_som) == r[12].startswith('Đóng trước')
    assert max(R['hm']) > 60


@need_cache
def test_thang_thua_dung_tren_nen_m5(tr):
    """Nến M5 chứa lúc thoát phải chạm đích (thắng) hoặc stop-loss (thua) — bắt lỗi lệch một nến khi đổi chỉ số."""
    D5, A = tr['D5'], tr['A']
    n = 0
    for r in tr['R']['tr']:
        i = r[2] + A; cao, thap = round(D5.h[i] * 4), round(D5.l[i] * 4)
        if r[16] == 1:
            assert (cao >= r[15]) if r[3] > 0 else (thap <= r[15]); n += 1
        elif r[16] == 2:
            assert (thap <= r[14]) if r[3] > 0 else (cao >= r[14]); n += 1
    assert n > 400


@need_cache
def test_co_loc_khop_bang(tr):
    R, T, P = tr['R'], tr['T'], tr['P5']
    ben = lambda a, b: pd.Series(np.where(T.side > 0, P[a][T.j5], P[b][T.j5]))
    assert R['fo'] == [[1 << i, t] for i, t in enumerate(F)]
    dung = [T.is_trap, T.is_div1 | T.is_div2 | T.kem_div, T.is_exh | T.kem_exh, T.is_abs | T.kem_abs, T.is_stk, T.is_trap & (T.j5 - T.k_TRAPB == 1),
            T.is_trap & (T.j5 - T.k_TRAPB >= 3), T.tu_xn, ben('wb', 'ws'), ben('zB', 'zS'), None, T.big > 0, T.big < 0, T.brk_fail, T.ct_pha == 'CHoCH', T.ct_pha == 'BOS', T.s < 15, T.s >= 15, T.s >= 30]
    fl = np.array([r[17] for r in R['tr']])
    for i, d in enumerate(dung):
        if d is not None:
            assert (((fl >> i) & 1) == d.to_numpy(bool)).all(), F[i]
    P5 = tr['P5']                                                                                     # cờ "SL đã bị chạm qua": tính lại từng lệnh trên nến M5
    for r, w in zip(R['tr'], T.itertuples()):
        cham = False
        if w.is_trap and w.sl_src == 't':
            for i in range(w.k0_TRAPB + 1, w.j5 + 1):
                cham |= P5['l'][i] <= w.sl if w.side > 0 else P5['h'][i] >= w.sl
        assert bool(r[17] >> F.index('SL đã bị chạm qua trước khi vào lệnh') & 1) == cham == ('đã chạm qua mức này' in r[19][2])
    assert fl.max() < 1 << len(F)


@need_cache
def test_nen_danh_dau(tr):
    R, T, A = tr['R'], tr['T'], tr['A']
    Bg = bong.load(tr['D5']); co_trap = 0
    for r, w in zip(R['tr'], T.itertuples()):
        e = r[13]
        nen = [e[1], e[2]] + [x for x, _ in e[7]] + [x for x in (e[0], e[6]) if x is not None]
        assert all(0 <= x <= r[0] for x in nen), 'nến đánh dấu phải nằm trong trang và không sau nến xác nhận'
        if w.is_trap:
            co_trap += 1
            assert w.k0_TRAPB - A in nen                                                              # nến trap xa nhất luôn có trên chart
            phia = [Bg[k + '_side'][Bg[k + '_ptr'][w.k0_TRAPB]:Bg[k + '_ptr'][w.k0_TRAPB + 1]] for k in ('dot', 'big')]
            assert (np.concatenate(phia) == -w.side).any()                                            # và đúng là nến M5 có bóng (chấm đặc hoặc vòng lệnh lớn) của bên thua
        if e[0] is not None:
            assert [e[0], e[1]] == [w.d_ref - A, w.k_DIV - A] and e[0] < e[1]
        assert (e[4] is not None) == bool(w.is_stk) and (not w.is_stk or e[6] == w.z_ref - A)
    assert co_trap == tr['T'].is_trap.sum() == 410


@need_cache
def test_chu_tung_lenh(tr):
    R, T, D, Z = tr['R'], tr['T'], tr['D'], tr['Z']
    for r, w in zip(R['tr'], T.itertuples()):
        s = [R['w'][k] for k in r[21]]
        assert len(s) == len(R['wl']) == 5 and s[0].startswith(m5.TEN5[w.nhom5]) and r[18] == w.ten and ' M1' not in r[18]
        assert s[1].startswith({1: 'uptrend', -1: 'downtrend', 0: 'chưa rõ'}[w.tr]) and ('đang trong range' in s[2]) == w.in_rg and ' nến trước' not in s[2]
        assert s[4] == {1: 'thuận', -1: 'ngược', 0: 'chưa rõ'}[w.big]
        if w.nhom5 in ('thuan_ct', 'chua_hoi'):
            assert s[0].endswith(f'(sau {w.ct_pha})') and w.ct_pha in ('BOS', 'CHoCH') and (('đã hồi' in s[1]) == (w.nhom5 == 'thuan_ct'))
        if w.nhom5 == 'thieu_ung':
            assert '(bối cảnh: ' in s[0] and any(m5.TEN5[k] in s[0] for k in m5.VAO5)
        if w.tu_xn:
            assert r[13][2] == r[0]
        if w.nhom5 != 'zone_gt':
            assert r[22] == -1 and s[3] == 'không ghé zone nào'
            continue
        z, g = R['z'][r[22]], Z.loc[w.zv_id]                                                          # đúng zone: giá, giờ hiện ra, còn hiệu lực lúc vào
        assert z[2:4] == [round(w.zv_lo * 4), round(w.zv_hi * 4)] == [round(g.lo * 4), round(g.hi * 4)] and z[0] <= r[0] <= z[1]
        assert s[3].startswith(z[4] + ' (') and f'xuyên qua zone {w.zv_qua} lần' in s[3] and s[3].endswith('): không vào')
        assert pd.Timestamp(int(D.t[w.zv_gt_tu]) + 7 * 3600, unit='s').strftime('%H:%M ngày %d/%m') in s[3] and w.zv_gt_tu <= w.i_sig


@need_cache
def test_zone_va_order_block_doi_sang_m5(tr):
    """Đối chiếu bằng giờ: nến M5 của zone / Order Block trên trang chứa đúng nến M1 gốc."""
    R, D, D5, Z, A, N, t = (tr[k] for k in ('R', 'D', 'D5', 'Z', 'A', 'N', 't'))
    a1, n1 = int(D5.a[A]), int(D5.b[N - 1]) + 1
    X = Z[(Z.i_known < n1) & (ve_m5.sang_5(D5, Z.i_exp) > A)]
    assert len(X) == len(R['z']) == 303
    for z, g in zip(R['z'], X.itertuples()):
        if g.i_known >= a1:
            assert t[z[0]] <= D.t[g.i_known] < t[z[0]] + 300
        assert z[2:4] == [round(g.lo * 4), round(g.hi * 4)]
    Q = [(m, q) for m in (15, 60) for q in structure.build(D, m, 5)['obs'].itertuples() if q.i_avail < n1 and ve_m5.sang_5(D5, q.i_dead) > A]
    assert len(Q) == len(R['ob']) > 300
    for (m, q), z in zip(Q, R['ob']):
        assert z[0] == m and z[3:] == [round(q.lo * 4), round(q.hi * 4), q.side] and t[z[1]] <= D.t[q.i_avail] < t[z[1]] + 300 and z[1] <= z[2] <= R['n']
        if q.i_dead < n1:
            assert t[z[2]] <= D.t[q.i_dead] < t[z[2]] + 300
    sai = ve_sl.base(D5, m5d.ctx5(D, D5), N, [], [], A, ve_m5.zone_5(D5, Z))['ob']                    # cách để ve_sl.base tự tính: cùng vùng, hiện trễ một nến M5
    assert sai != R['ob'] and {y[1] - x[1] for x, y in zip(R['ob'], sai) if x[3:] == y[3:] and y[1] < R['n']} == {1}


@need_cache
def test_nen_bong_gio_trong_trang(tr):
    """Dựng lại nến như khuôn: đúng giờ, đúng giá; không có nến nào sau 16/10/2026; mốc mở cửa phiên Mỹ đúng 09:30 New York."""
    R, D5, A, t = tr['R'], tr['D5'], tr['A'], tr['t']
    st = dict(R['gap']); tm = R['t0'] + 60 * np.cumsum([0] + [st.get(i, 1) for i in range(1, R['n'])])
    assert (tm == t).all() and (np.cumsum(R['c']) == np.rint(D5.c[A:tr['N']] * 4)).all()
    cuoi = pd.Timestamp(int(t[-1]) + 300, unit='s', tz='UTC').tz_convert('America/New_York')
    assert str(cuoi.date()) == '2026-10-16' and max(r[2] for r in R['tr']) < R['n'] and max(x[0] for k in ('dots', 'big', 're') for x in R[k]) < R['n']
    assert len(R['moc']) == 65 and R['mn'] == ['Mở cửa phiên Mỹ']
    for a, b, _ in R['moc']:
        assert gio.phut_ny([t[a]])[0] == 570 and b - a == 2                                           # 15 phút cấm = ba nến M5
    assert pd.Timestamp(int(t[R['moc'][0][0]]) + 25200, unit='s').strftime('%H:%M') == '20:30'
    assert len(R['dots']) > 5000 and len(R['big']) > 100 and all(len(z) == 5 for z in R['dots'])


@need_cache
def test_luu_y_va_khoa(tr):
    R = tr['R']
    assert (R['tfm'], R['mode'], R['hide0'], R['ot'], R['tabcol']) == (5, 'trap', 1, 1, 'boi_canh') and R['K'] == ve_v7.K7 and R['KL'] == ve_v7.KL7 and R['wl'] == ve_v6.WL
    assert (R['key'], R['exp'], R['png']) == ('nq-m5-vong2-review', 'nhan-xet-lenh-m5-vong2.csv', 'lenh-m5-vong2')
    assert R['title'] == 'Sổ M5 ngoài zone, vòng 2: setup trên nến M5 — NQ, giai đoạn học'
    a = dict(R['all'])
    assert '95 lệnh' in a['Lưu ý'] and 'thắng 33,7 %' in a['Lưu ý'] and '119 lệnh' in a['Lưu ý'] and 'thắng 38,7 %' in a['Lưu ý'] and 'CHƯA có lợi thế nào được kiểm định' in a['Lưu ý']
    assert a['Không có trên trang'].startswith('79 tín hiệu M5') and a['Số đo hai mục được vào'].startswith('95 lệnh') and a['Số đo mọi tín hiệu'].startswith('509 lệnh')
    for (k, _, mo), t in zip(ve_m5.MUC, R['tabs']):
        assert [x[0] for x in t['a']] == ['Bối cảnh', 'SL', 'Giờ tin', 'Số đo'] and t['a'][0][1] == mo and t['a'][3][1].startswith(f'{(tr["T"].nhom5 == k).sum()} lệnh')


@need_cache
def test_trang_da_dung_la_trang_cua_ma_hien_tai(tr):
    """out/xem_lenh_m5_vong2.html = khuôn đã vá + đúng dữ liệu mà ve_m5.build() vừa dựng."""
    if not os.path.exists(TRANG):
        pytest.skip('chưa dựng out/xem_lenh_m5_vong2.html')
    with open(TRANG, encoding='utf-8') as f:
        s = f.read()
    i = s.index('const R=') + 8
    cu, dai = json.JSONDecoder().raw_decode(s[i:])
    moi = json.loads(json.dumps(tr['R'], ensure_ascii=False))
    assert set(cu) == set(moi)
    for k in moi:
        assert cu[k] == moi[k], k
    assert s[:i] + '/*DATA*/null' + s[i + dai:] == ve_m5.va_khuon(doc_khuon())
    assert '"tfm":5' in s and '<button id="tf" hidden' in s and "$('tf').click()" not in s
