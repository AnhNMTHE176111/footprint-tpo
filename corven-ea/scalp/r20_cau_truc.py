# -*- coding: utf-8 -*-
"""Vòng 20 — số MÔ TẢ của cấu trúc thị trường (cau_truc.py) trên giai đoạn học: K ∈ {2, 3, 4, 6} × chế độ {N, P}. Không chấm lệnh nào.
→ out/cau_truc_do.txt

Cách đếm:
  swing thuộc phiên của nến xác nhận; cỡ = |giá − giá swing liền trước cùng đoạn|, chia mbr tại nến xác nhận.
  xu hướng = từ lần phá mở đầu (CHoCH, hoặc BOS đầu đoạn) tới ngay trước CHoCH kế tiếp; chỉ tính xu hướng đã kết thúc trong giai đoạn học.
  BOS thứ k: đếm số BOS trong cùng xu hướng, không tính CHoCH mở đầu. Lần phá kế tiếp phải nằm trong cùng đoạn và trong giai đoạn học.
  phiên theo giờ New York: Á 18:00–03:00, Âu 03:00–09:30, Mỹ 09:30–17:00; lần phá / xu hướng thuộc phiên của nến phá (nến mở đầu)."""
import os

import numpy as np
import pandas as pd

import cau_truc as ct
from cau_truc import data

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'cau_truc_do.txt')
ZONES = (('cả ngày', None), ('Á', (1080, 180)), ('Âu', (180, 570)), ('Mỹ', (570, 1020)))


def pct(x):
    return f'{100 * np.mean(x):5.1f} % ({len(x)})' if len(x) else '    – (0)'


def measure(D, m, mn, K, mode):
    """-> {tên phiên: dict số đo}."""
    R = ct.build(D, K, mode)
    S, B = R['swings'], R['breaks'].copy()
    seg = np.asarray(D.seg)
    same = np.r_[False, np.diff(seg[S.i_conf]) == 0]
    S = S.assign(size=np.where(same, S.price.diff().abs(), np.nan), gap=np.where(same, S.bar.diff(), np.nan), lag=S.i_conf - S.bar)
    S['sz_m'] = S['size'] / R['mbr'][S.i_conf]
    S = S[m[S.i_conf.values]]
    B = B[m[B.j.values]].reset_index(drop=True)
    sg = seg[B.j]
    B['tid'] = np.cumsum((B.kind == ct.CHOCH) | (np.r_[-1, sg[:-1]] != sg))
    B['nb'] = (B.kind == ct.BOS).groupby(B.tid).cumsum()
    B['has'] = np.r_[sg[1:] == sg[:-1], False]
    B['next_bos'] = np.r_[B.kind.values[1:] == ct.BOS, False]
    T = B.groupby('tid').agg(j=('j', 'first'), n=('j', 'size'), last=('has', 'last'))
    T['len'] = T.j.shift(-1) - T.j
    T = T[T['last']]                                    # lần phá cuối có lần phá kế (= CHoCH) ⇒ xu hướng đã kết thúc
    ns = len(np.unique(D.sess[m]))
    out = {}
    for nm, z in ZONES:
        inz = np.ones(D.n, bool) if z is None else ((mn >= z[0]) & (mn < z[1]) if z[0] < z[1] else (mn >= z[0]) | (mn < z[1]))
        s, b, t = S[inz[S.i_conf.values]], B[inz[B.j.values]], T[inz[T.j.values]]
        tr = R['trend'][m & inz]
        q = b[b.has]
        after = lambda k: q[(q.kind == ct.BOS) & (q.nb == k if k < 3 else q.nb >= 3)].next_bos.values
        out[nm] = dict(sw=len(s) / ns, size=s['size'].median(), size_m=s.sz_m.median(), gap=s.gap.median(), lag=s.lag.median(),
                       bos=(b.kind == ct.BOS).sum() / ns, choch=(b.kind == ct.CHOCH).sum() / ns,
                       up=100 * np.mean(tr == 1), dn=100 * np.mean(tr == -1), flat=100 * np.mean(tr == 0),
                       tlen=t['len'].median(), tn=t.n.median(), tn_avg=t.n.mean(), nt=len(t),
                       c=pct(q[q.kind == ct.CHOCH].next_bos.values), b1=pct(after(1)), b2=pct(after(2)), b3=pct(after(3)))
    return out


def main():
    D = data.load('NQ')
    m = data.split_mask(D, 'DEV')
    ny = pd.DatetimeIndex(pd.to_datetime(D.t, unit='s', utc=True)).tz_convert('America/New_York')
    mn = np.asarray(ny.hour * 60 + ny.minute)
    L = [f'CẤU TRÚC THỊ TRƯỜNG NQ M1 — giai đoạn học, {len(np.unique(D.sess[m]))} phiên, {int(m.sum())} nến. Số mô tả, không có lệnh nào.',
         __doc__.split('Cách đếm:')[1].rstrip().replace('\n  ', '\n- ').strip('\n'), '']
    A = {(K, md): measure(D, m, mn, K, md) for K in (2, 3, 4, 6) for md in 'NP'}
    for nm, _ in ZONES:
        L += [f'===== {nm} =====', 'Đỉnh / đáy (không phụ thuộc chế độ)',
              '  K | swing/phiên | cỡ (điểm) | cỡ (× mbr) | nến giữa hai swing | trễ xác nhận (nến)']
        for K in (2, 3, 4, 6):
            x = A[K, 'P'][nm]
            L.append(f"  {K} | {x['sw']:11.1f} | {x['size']:9.2f} | {x['size_m']:10.2f} | {x['gap']:18.0f} | {x['lag']:18.0f}")
        L += ['Phá cấu trúc',
              '  K chế độ | BOS/phiên | CHoCH/phiên | % nến lên / xuống / chưa rõ | xu hướng: nến trung vị, số lần phá trung vị (trung bình), số xu hướng']
        for (K, md), a in A.items():
            x = a[nm]
            L.append(f"  {K} {md}      | {x['bos']:9.1f} | {x['choch']:11.1f} | {x['up']:7.1f} / {x['dn']:4.1f} / {x['flat']:4.1f}      | "
                     f"{x['tlen']:5.0f}, {x['tn']:3.0f} ({x['tn_avg']:.2f}), {x['nt']}")
        L += ['Lần phá kế tiếp là BOS cùng hướng (phần còn lại là CHoCH ngược lại); trong ngoặc là số ca',
              '  K chế độ | sau CHoCH        | sau BOS thứ 1    | sau BOS thứ 2    | sau BOS thứ 3 trở đi']
        for (K, md), a in A.items():
            x = a[nm]
            L.append(f"  {K} {md}      | {x['c']:16s} | {x['b1']:16s} | {x['b2']:16s} | {x['b3']}")
        L.append('')
    s = '\n'.join(L)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s + '\n')
    print(s)


if __name__ == '__main__':
    main()
