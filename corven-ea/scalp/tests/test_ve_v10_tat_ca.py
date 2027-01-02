# -*- coding: utf-8 -*-
"""Trang toàn bộ dữ liệu (ve_v10_tat_ca.py): chuỗi thua, thứ tự, và trang đã dựng khớp bảng lệnh. Chạy ở tiến trình riêng vì module đổi thư mục tạm."""
import json, os, subprocess, sys
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRANG = os.path.join(HERE, 'out', 'xem_lenh_v10_tat_ca.html')


def test_chuoi():
    ma = ("import ve_v10_tat_ca as v; L=-1.;W=2.;"
          "assert v.chuoi([L]*4+[W]+[L]*3+[W]+[L]*5)==[(0,3),(9,13)]; assert v.chuoi([L]*3)==[] and v.chuoi([])==[]; assert v.chuoi([W,L,L,L,L])==[(1,4)]")
    subprocess.run([sys.executable, '-c', ma], cwd=HERE, check=True)


@pytest.fixture(scope='module')
def R():
    s = open(TRANG, encoding='utf-8').read(); a = s.index('const R=') + 8
    return json.JSONDecoder().raw_decode(s, a)[0]


def test_thu_tu_va_chuoi_tren_trang(R):
    tr, cm, tu = R['tr'], R['cm'], R['tu']
    n = len(tr); assert sorted(tu) == list(range(1, n + 1)) and len(cm) == n
    m = [r[20] for r in tr]; assert m == sorted(m) and set(m) == {0, 2}                       # đã nhận xét nằm cuối
    ses = [max(i for i, s in enumerate(R['ses']) if s[0] <= r[1]) for r in tr]
    dao = [i for i in range(1, n) if ses[i] > ses[i - 1]]; assert len(dao) <= 2              # phiên giảm dần trong từng nhóm
    assert all(tr[i][1] >= tr[i - 1][1] for i in range(1, n) if ses[i] == ses[i - 1] and m[i] == m[i - 1])
    theo_gio = sorted(range(n), key=lambda i: tu[i])
    assert all(len(tr[i][21]) == (6 if m[i] == 2 else 5) for i in range(n))
    thua = lambda r: r[16] == 2 or (r[16] == 4 and '−' in r[12])
    dai, k = [], []
    for i in theo_gio + [None]:
        if i is not None and thua(tr[i]):
            k.append(i)
        else:
            dai += [k] if len(k) >= 4 else []; k = []
    assert sorted(len(x) for x in dai) == sorted(c['n'] for c in R['chuoi'])
    for x in dai:
        q = {cm[i] for i in x}; assert len(q) == 1
        c = R['chuoi'][q.pop()]; assert c['n'] == len(x) and c['a'] == min(tr[i][1] for i in x) and c['b'] == max(tr[i][2] for i in x)
    assert sum(c['n'] for c in R['chuoi']) == sum(x >= 0 for x in cm)
