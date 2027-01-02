# -*- coding: utf-8 -*-
"""Dựng trang xem từng lệnh của SỔ M5 NGOÀI ZONE (m5.py + m5d.py) — CHỈ NQ, CHỈ giai đoạn học (tới 16/10/2026).

    python ve_m5.py              # bảng m5.bang_review5  -> out/xem_lenh_m5_vong2.html (trang vòng 1, out/xem_lenh_m5.html, giữ nguyên)
    --out <file>                 # ghi ra chỗ khác

Dùng chung khuôn ve_sl.template.html, các lớp vẽ của ve_v6.py, hàm phụ của ve_v7.py và phần chữ từng lệnh của ve_v8.py (chu_lenh).
Lệnh số x trên trang = dòng x − 1 của bảng T mà m5.bang_review5 trả về.

TRANG ĐÁNH CHỈ SỐ THEO NẾN M5: nến, delta, bóng, cấu trúc, range đều của khung M5, người học thấy đúng cái thuật toán thấy. Khác các trang M1:
  · bang_trang đổi mọi chỉ số nến của T sang nến M5 (bản M1 giữ ở cột *_m1). Kết quả vẫn chấm trên nến M1, nên nhãn "M1 không phân xử được" là đúng.
  · Zone (bảng của sổ zone, chỉ số M1) đổi sang nến M5 chứa nến đó (zone_5).
  · Order Block M15 / H1 tính trên nến M1 rồi đổi sang nến M5 (ob_5), ghi đè phần ve_sl.base tự tính. Lý do: data.tfbars nhận ra "nến khung lớn đã
    đóng" nhờ nến M1 ở phút cuối của xô; đưa nến M5 vào thì không bao giờ thấy phút đó nên mọi Order Block hiện ra trễ một nến M5 (đã đo: 603 / 603
    Order Block hiện trễ, 530 / 603 hết hiệu lực trễ; giá và số lượng giống hệt nhau).
  · Khuôn ngầm coi 1 nến = 1 phút ở vài chỗ: ghi5 vá CHỮ của khuôn lúc ghi trang (VA), không sửa file khuôn vì các trang khác dùng chung.
    Khoá dữ liệu thêm: hm = số phút giữ lệnh thật của từng lệnh, tfm = số phút của một nến.
Trang chỉ để người học soi từng lệnh: chưa có lợi thế nào được kiểm định, ghi ngay ở dòng "Lưu ý" của trang."""
import argparse, json, os, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
import bc, bc8, bong, m5, m5d, v2, ve_sl, ve_v6, ve_v8
from trap import data
import structure   # noqa: E402  (corven-ea/engine, đường dẫn do trap thêm vào)
import rv
from r1_mo_sl import post_mortem
from ve_v6 import q, vn, GIO_INFO, DONG_SOM, WL
from ve_v7 import gia_nang_nhat, K7, KL7
from ve_v8 import gio_vn

KHUON = os.path.join(HERE, 've_sl.template.html')
HET = int(pd.Timestamp('2026-10-17', tz='America/New_York').timestamp())      # hết ngày 16/10/2026 giờ New York: trang không có nến nào từ đây trở đi
MO_TA = dict(
    pha_range='không ở zone nào; range đẹp trên nến M5 đã được xác nhận phá đúng phía lệnh (trong 60 nến M5), sau đó giá quay về chạm lại cạnh vừa phá rồi đóng cửa vẫn ở ngoài range',
    thuan_ct='không ở zone nào; cấu trúc M5 vừa có BOS hoặc CHoCH về phía lệnh <b>và đã có nhịp hồi rõ</b> (giá lùi ít nhất 3 lần biên độ nến M5 thường), chưa chạm mốc bảo vệ',
    chua_hoi='thuận cấu trúc M5 nhưng giá chưa lùi đủ 3 lần biên độ nến M5 thường nên đứng ngoài. Viết từ nhận xét "giá đang tăng như này thì phải đợi nhịp hồi rõ ràng thì mới entry đẹp được"',
    thieu_ung='bối cảnh thuộc hai mục đầu, nến xác nhận đóng mạnh và delta thuận hướng <b>nhưng không có bóng phe thắng chạm thân, cũng không có chuỗi mất cân bằng phe thắng</b>. '
              'Nếu một nến sau (tối đa 8 nến) có đủ thì lệnh đó nằm ở hai mục đầu',
    zone_gt=f'giá đang ghé một zone mà giá đóng cửa đã đổi bên qua zone ít nhất {bc8.N_QUA} lần và đã có range đè lên: zone không còn là mốc để canh lệnh nên đứng ngoài. Luật tạm',
    range='không ở zone nào; có tín hiệu nhưng giá còn trong một range M5 chưa bị phá nên đứng ngoài',
    khac='không ở zone nào; có tín hiệu nhưng không có range vừa phá để retest, cấu trúc M5 cũng không thuận lệnh (hoặc nhịp hồi đã chạm mốc bảo vệ) nên đứng ngoài')
MUC = [(k, m5.TEN5[k], MO_TA[k]) for k in m5.MUC5]
CTX = list(m5.MUC5)
SL_INFO = (f'lệnh có bóng trap: sau bóng trap xa nhất của nến M5 (mép ngoài của hàng 8 tick chứa bóng, không vượt râu nến), cách 1 điểm; không có bóng trap thì sau mép xa của chuỗi, '
           f'còn lại sau râu xa nhất của cụm nến, cách 1 điểm; bỏ lệnh có stop-loss trên {m5.S_CAP5:g} điểm; biên độ trung bình 20 nến M5 từ {m5.AR_CAP5:g} điểm thì đứng ngoài')
FILTERS = ['Có bóng trap', 'Có phân kỳ CVD', 'Có kiệt sức', 'Có hấp thụ', 'Có test lại chuỗi', 'Nến xác nhận liền sau nến trap', 'Nến xác nhận cách nến trap từ 3 nến',
           'Nến trap tự xác nhận', 'Nến xác nhận có bóng chạm thân', 'Nến xác nhận có chuỗi mất cân bằng', 'SL đã bị chạm qua trước khi vào lệnh',
           'Thuận cấu trúc lớn', 'Ngược cấu trúc lớn', 'Phá range thất bại', 'Sau CHoCH', 'Sau BOS', 'Stop-loss dưới 15 điểm', 'Stop-loss từ 15 điểm', 'Stop-loss từ 30 điểm']

# ---------------------------------------------------------------- khuôn: các chỗ ngầm coi 1 nến = 1 phút (chuỗi cũ, chuỗi mới)
VA = [('const held=r[2]-r[1],', 'const held=R.hm?R.hm[i]:r[2]-r[1],'),                                          # thời gian giữ lệnh
      ('<button id="tf" aria-pressed="false" title="Phím M">', '<button id="tf" hidden aria-pressed="false">'),   # nút gộp 5 nến thành 1
      ("else if(e.key==='m'||e.key==='M')$('tf').click();", ''),                                                # phím tắt của nút đó
      ("K[r[5]]+', M'+r[6]", "K[r[5]]+', M'+r[6]*(R.tfm||1)"),                                                  # khung của tín hiệu: dòng thông tin
      ('${K[r[5]]}, M${r[6]}`', '${K[r[5]]}, M${r[6]*(R.tfm||1)}`'),                                            # … tiêu đề trên chart
      ("K[r[5]]+' M'+r[6]", "K[r[5]]+' M'+r[6]*(R.tfm||1)")]                                                    # … file CSV


def va_khuon(html):
    """Áp VA lên chữ của khuôn. Khuôn đã đổi (chuỗi cũ không có đúng một lần) thì báo lỗi, không lặng lẽ dựng trang sai."""
    for cu, moi in VA:
        assert html.count(cu) == 1, f'khuôn đã đổi, chỗ cần vá xuất hiện {html.count(cu)} lần: {cu}'
        html = html.replace(cu, moi)
    return html


def ghi5(out, path, khuon=KHUON):
    """Như ve_v7.ghi nhưng vá khuôn trước khi chèn dữ liệu. File khuôn trên đĩa không đổi."""
    with open(khuon, encoding='utf-8') as f:
        html = va_khuon(f.read())
    assert html.count('/*DATA*/null') == 1
    html = html.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)


# ---------------------------------------------------------------- đổi chỉ số M1 → M5
def bang_trang(D, D5, T):
    """Bản sao của T (m5.bang_review5) với MỌI chỉ số nến là nến M5: i_sig = j5, i_k0 = k0_5, i_fill / i_exit_p / i_exit_o = nến M5 chứa nến M1 đó.
    Chỉ số M1 cũ giữ ở cột *_m1. zv_gt_tu vẫn là chỉ số M1 (chỉ dùng để ra giờ)."""
    moi = dict(i_sig=T.j5.to_numpy(np.int64), i_k0=T.k0_5.to_numpy(np.int64))
    for k in ('i_fill', 'i_exit_p', 'i_exit_o'):
        i = T[k].to_numpy(np.int64)
        assert not len(i) or (i.min() >= 0 and i.max() < D.n), k
        moi[k] = D5.m1_of[i]
    X = pd.concat([T, T[list(moi)].add_suffix('_m1')], axis=1)
    for k, v in moi.items():
        X[k] = v
    assert (X.i_fill.values == X.i_sig.values + 1).all(), 'nến vào phải là nến M5 ngay sau nến xác nhận'
    assert (X.i_exit_p.values >= X.i_fill.values).all()
    return X


def sang_5(D5, i):
    """Chỉ số nến M1 → nến M5 chứa nó; số nến M1 (= chưa bao giờ) → số nến M5."""
    return np.r_[D5.m1_of, D5.n][np.asarray(i, np.int64)]


def zone_5(D5, Z):
    """Bảng zone với i_known, i_exp đổi sang chỉ số nến M5 (index = z_id giữ nguyên)."""
    return Z.assign(i_known=sang_5(D5, Z.i_known), i_exp=sang_5(D5, Z.i_exp))


def ob_5(D, D5, A, N):
    """Order Block M15, H1 tính trên nến M1, đổi sang chỉ số nến M5; định dạng như out['ob'] của ve_sl.base."""
    ob = []
    for mins in (15, 60):
        Q = structure.build(D, mins, 5)['obs']
        Q = Q.assign(i_avail=sang_5(D5, Q.i_avail), i_dead=sang_5(D5, Q.i_dead))
        Q = Q[(Q.i_avail < N) & (Q.i_dead > A)]
        ob += [[mins, int(max(a - A, 0)), int(min(b, N) - A), int(q(x)), int(q(y)), int(sd)] for a, b, x, y, sd in zip(Q.i_avail, Q.i_dead, Q.lo, Q.hi, Q.side)]
    return ob


# ---------------------------------------------------------------- chữ
def chu_zone5(D, w, zten):
    """Dòng "Zone". Tín hiệu trên trang hoặc không ghé zone nào, hoặc đang ghé một zone đã thành vùng giá trị. D: dữ liệu M1 (zv_gt_tu là chỉ số M1)."""
    if w.zv_id < 0:
        return 'không ghé zone nào'
    return f'{zten} (giá đóng cửa đã xuyên qua zone {int(w.zv_qua)} lần; thành vùng giá trị từ {gio_vn(D, w.zv_gt_tu)}): không vào'


def chu_boi_canh5(D, w, thu, zten):
    """Năm chuỗi ứng với WL. Dòng cấu trúc, range, cấu trúc lớn theo cách viết của trang bản 6, đọc trên nến M5."""
    _, s, r, _, big = ve_v6.chu_boi_canh(w, thu, '')
    c = m5.TEN5[w.nhom5]
    if w.nhom5 == 'thieu_ung':
        goc = str(m5.nhom_cua({k: [getattr(w, k)] for k in ('tai_zone', 'zv_gt', 'in_rg', 'brk_rt_sau', 'pb', 'no_pb')})[0])
        c += f' (bối cảnh: {m5.TEN5[goc]}' + (f', sau {w.ct_pha}' if goc == 'thuan_ct' else '') + ')'
    elif w.nhom5 in ('thuan_ct', 'chua_hoi'):
        c += f' (sau {w.ct_pha})'
    return [c, s, r.replace(' nến trước', ' nến M5 trước'), chu_zone5(D, w, zten), big]


def so_gon(B, X):
    r = rv.line(B, X, '')
    return (f'{vn(r["n"], 0)} lệnh ({vn(r["per_day"])} lệnh/ngày), thắng {vn(100 * r["wr_lo"])} % (hoà vốn {vn(100 * r["hoa_von"])} %), '
            + f'{r["R_lo"]:+.2f}'.replace('.', ',').replace('-', '−') + 'R mỗi lệnh')


def luu_y(B, T, T1):
    """Dòng "Lưu ý", tính từ chính bảng lệnh. T1 = bảng theo luật vòng 1."""
    return (f'đây là sổ lệnh NGOÀI ZONE, tìm setup trên nến M5. Hai mục được vào: {so_gon(B, m5.ban_m5(T))}. Luật vòng 1 ra {so_gon(B, m5.ban_m5(T1))}. '
            'Vòng 2 sửa theo ba lời dặn: nến xác nhận phải có bóng hoặc chuỗi mất cân bằng ủng hộ; nến trap được tự xác nhận; stop-loss tới 40 điểm. CHƯA có lợi thế nào được kiểm định: '
            'trang này để soi từng lệnh, chưa phải luật để vào tiền thật')


def muc_info(B, T, ghi_chu, n_zone):
    """-> (các mục, các dòng của mục "Tất cả"). n_zone = số tín hiệu M5 đang ở một zone còn hiệu lực (không có trên trang)."""
    chung = [['SL', SL_INFO], ['Giờ tin', GIO_INFO]]
    tabs = []
    for k, t, mo_ta in MUC:
        X = T[T.nhom5.values == k]
        tabs.append(dict(t=t, a=[['Bối cảnh', mo_ta]] + chung + ([ve_v6.so_do(B, X, t)] if len(X) else [])))
    vang = f'{vn(n_zone, 0)} tín hiệu M5 đang ở một zone còn hiệu lực: lệnh tại zone do sổ zone trên nến M1 lo'
    return tabs, [['Lưu ý', ghi_chu], ['Không có trên trang', vang]] + chung + [['Số đo hai mục được vào', ve_v6.so_do(B, m5.ban_m5(T), '')[1]], ['Số đo mọi tín hiệu', ve_v6.so_do(B, T, '')[1]]]


# ---------------------------------------------------------------- dựng trang
def co_loc(T5, ev, cham, P5):
    """Ma trận cờ (số lệnh × số bộ lọc) theo thứ tự FILTERS. ev, cham: của ve_v8.chu_lenh."""
    trap, cach = T5.is_trap.values.astype(bool), T5.i_sig.values - T5.k_TRAPB.values              # số nến M5 từ nến trap gần nhất tới nến xác nhận
    j, mua = T5.i_sig.to_numpy(np.int64), T5.side.values > 0
    bong_, chuoi = np.where(mua, P5['wb'][j], P5['ws'][j]), np.where(mua, P5['zB'][j], P5['zS'][j])
    co = [ev[:, :5], trap & (cach == 1), trap & (cach >= 3), trap & (cach == 0), bong_, chuoi, cham, T5.big.values > 0, T5.big.values < 0, T5.brk_fail.values,
          T5.ct_pha.values == 'CHoCH', T5.ct_pha.values == 'BOS', T5.s.values < 15, T5.s.values >= 15, T5.s.values >= 30]
    co = np.column_stack(co).astype(np.int64)
    assert co.shape[1] == len(FILTERS) <= 30
    return co


def build(D=None):
    """-> (dữ liệu trang, T). T = m5.bang_review5(...)[1], chỉ số nến như m5.py ghi (chưa đổi)."""
    D = data.load('NQ') if D is None else D
    D5 = m5d.load(D); Bg = bong.load(D5)
    m = data.split_mask(D5, 'DEV'); im = np.flatnonzero(m); A, N = int(im[0]), int(im[-1]) + 1      # trang chứa các nến M5 A .. N − 1
    assert m[A:N].all() and D5.t[N - 1] < HET, 'trang chỉ được chứa giai đoạn học'
    P5, N5, N1 = m5.prep(D5), bc.Nguon(D5), ve_v6.nguon(D)
    base = m5.base5(D5, P5)
    S, T = m5.bang_review5(D, D5, P5, N5=N5, N1=N1, base=base)
    T1 = m5.bang_review5(D, D5, P5, N5=N5, N1=N1, tu=False, ung=False, cap=29.75, base=base)[1]
    T5 = bang_trang(D, D5, T)
    assert T5.columns.is_unique and set(T.nhom5) <= set(CTX) and ((T.zv_id.values >= 0) == (T.nhom5.values == 'zone_gt')).all()
    assert A <= T5.i_sig.min() and T5.i_exit_p.max() < N
    L, ev, cham = ve_v8.chu_lenh(D5, P5, T5, A, N5)
    Pm = post_mortem(D, T)
    # bóng
    k0, k = Bg['dot_ptr'][A], Bg['dot_ptr'][N]; di = np.repeat(np.arange(D5.n), np.diff(Bg['dot_ptr']))[k0:k] - A
    dd = np.c_[di, np.rint((Bg['dot_tick'][k0:k] - 7.5) / 8), Bg['dot_side'][k0:k], Bg['dot_val'][k0:k]].astype(np.int64)
    dd = np.c_[dd, gia_nang_nhat(D5, A, dd.tolist())].tolist()
    k0, k = Bg['big_ptr'][A], Bg['big_ptr'][N]; bi = np.repeat(np.arange(D5.n), np.diff(Bg['big_ptr']))[k0:k] - A
    bt = np.c_[bi, Bg['big_tick'][k0:k], Bg['big_side'][k0:k], Bg['big_val'][k0:k], Bg['big_thr'][k0:k]].astype(np.int64).tolist()
    # nến, zone, Order Block
    Z = zone_5(D5, N1.Z); out = ve_sl.base(D5, m5d.ctx5(D, D5), N, dd, bt, A, Z)
    zi = Z.index[(Z.i_known < N) & (Z.i_exp > A)]; zt = {int(z): x for x, z in enumerate(zi)}      # cùng phép lọc với ve_sl.base
    assert len(zi) == len(out['z'])
    out['ob'] = ob_5(D, D5, A, N)
    # lệnh
    st = N5.st(m5.K_T, 'P'); thu = ve_v6.bos_thu(st['breaks'], D5.n)
    kb = np.array([CTX.index(x) for x in T.nhom5], np.int64)
    co = co_loc(T5, ev, cham, P5); flag = co @ (1 << np.arange(co.shape[1]))
    n0 = lambda v: 0 if pd.isna(v) else int(v)
    bang, tr = {}, []
    for x, (w, p, b) in enumerate(zip(T5.itertuples(), Pm.itertuples(), L)):
        sd, j, res = int(w.side), int(w.i_sig), int(w.res_p)
        lab = (f'Đóng trước {w.moc_ten}: ' + f'{w.R_p:+.2f}R'.replace('.', ',').replace('-', '−') if w.dong_som else 'M1 không phân xử được (tính như thua)' if not w.sure else 'Thắng' if res == 1 else 'Hết giờ' if res == 4 else 'Thua: ' + p.nhan)
        dv = b['div']
        e = [None if dv is None else dv[0] - A, (j if dv is None else dv[1]) - A, b['key'] - A, None]
        e += [int(q(w.zlo)), int(q(w.zhi)), max(int(w.z_ref) - A, 0)] if ev[x, 4] else [None] * 3
        mark, da = [], {b['key'], j}                             # mỗi nến chỉ đánh dấu một lần
        for i, t in b['mark']:
            if i not in da:
                da.add(i); mark.append([i - A, t])
        e += [mark] + ([dv[2]] if dv and dv[2] else [])
        z = zt[int(w.zv_id)] if w.zv_id >= 0 else -1
        chu = chu_boi_canh5(D, w, int(thu[j]), out['z'][z][4] if z >= 0 else '')
        tr.append([j - A, int(w.i_fill) - A, int(w.i_exit_p) - A, sd, int(q(w.fill)), b['kind'], b['tf'], n0(w.tr_15), n0(w.tr_60), n0(w.tr_240),
                   int(p.t_tp) if (res == 2 and p.tp_after) else 0, round(float(w.mfe), 2), lab, e,
                   int(q(w.fill - sd * w.s)), int(q(w.fill + sd * v2.RR * w.s)), res, int(flag[x]), b['tag'], b['chu'], int(kb[x]),
                   [bang.setdefault(t, len(bang)) for t in chu], z] + ([DONG_SOM] if w.dong_som else []))
    hm = ((D.t[T.i_exit_p.to_numpy(np.int64)] - D.t[T.i_fill.to_numpy(np.int64)]) // 60).astype(int).tolist()
    rg, sk = ve_v6.lop_range(N5.rg(1), A, N); moc, mn = ve_v6.lop_gio(D5, A, N)
    ses = np.unique(D5.sess[m])
    B = types.SimpleNamespace(D=D, days=len(ses), mid=np.median(ses))
    tabs, tat_ca = muc_info(B, T, luu_y(B, T, T1), int((S.nhom5 == 'zone').sum()))
    out.update(tr=tr, hm=hm, tfm=m5d.PHUT, mode='trap', K=K7, KL=KL7, hide0=1, before=70, after=30, st=ve_v6.lop_cau_truc(st, A, N), rg=rg, re=sk, ot=1, moc=moc, mn=mn,
               all=tat_ca, wl=WL, w=list(bang), tabcol='boi_canh', fo=[[1 << i, t] for i, t in enumerate(FILTERS)], tabs=tabs,
               verd=['Không nên vào', 'Vào đúng', 'Sai hướng', 'Vào sớm / muộn', 'SL đặt sai chỗ'],
               title='Sổ M5 ngoài zone, vòng 2: setup trên nến M5 — NQ, giai đoạn học', key='nq-m5-vong2-review', exp='nhan-xet-lenh-m5-vong2.csv',
               png='lenh-m5-vong2')      # số thứ tự lệnh đổi thì đổi khoá
    return out, T


def main():
    a = argparse.ArgumentParser(description='Trang xem lệnh của sổ M5 ngoài zone (NQ, giai đoạn học)')
    a.add_argument('--out')
    a = a.parse_args()
    out, _ = build()
    path = a.out or os.path.join(HERE, 'out', 'xem_lenh_m5_vong2.html')
    ghi5(out, path)
    print(f'{len(out["tr"])} lệnh, {out["n"]} nến M5 -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)')
    kb, fl = np.array([r[20] for r in out['tr']]), np.array([r[17] for r in out['tr']])
    for j, t in enumerate(out['tabs']):
        print(f'  {j + 1}. {t["t"]}: {(kb == j).sum()} lệnh')
    for b, t in out['fo']:
        print(f'  lọc "{t}": {((fl & b) > 0).sum()} lệnh')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
