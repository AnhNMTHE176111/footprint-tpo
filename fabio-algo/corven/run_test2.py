# -*- coding: utf-8 -*-
"""Giai đoạn 2 (SPEC-V2 mục 13.7): chạy lại TEST 11-09 → 12-02 MỘT LẦN với cấu hình cuối — LẦN NHÌN THỨ HAI, KHÔNG MÙ.
Chạy: python run_test2.py <thư mục cache> <vòng cuối>
- Kiểm hash trong rounds/DONG-BANG-2.md; đã có rounds/TEST2/ket-qua.md thì dừng.
- Lệnh TRAIN của vòng cuối từ build đầy đủ phải trùng rounds/vong<r>/trades.csv.
- In thêm dòng vòng 0 (đã chạy ở TEST lần 1) và vòng 1 để tách phần đóng góp từng giai đoạn.
Ra: rounds/TEST2/ket-qua.md, trades.csv, sl/, tp/ (chart M1 từng lệnh)."""
import hashlib, os, re, sys

import pandas as pd

import chart_m1 as CM
import corven_bot as CB
import rounds_cfg as RC

CACHE, R = sys.argv[1], int(sys.argv[2])
ROOT = os.path.join(CB.HERE, 'rounds')
OUT = os.path.join(ROOT, 'TEST2')
FREEZE = os.path.join(ROOT, 'DONG-BANG-2.md')

if os.path.exists(os.path.join(OUT, 'ket-qua.md')):
    sys.exit('TEST2 đã chạy rồi. Không chạy lại.')
txt = open(FREEZE, encoding='utf-8').read()
pairs = re.findall(r'`([\w./-]+)`\s*\|\s*`([0-9a-f]{64})`', txt)
assert pairs
for f, h in pairs:
    if hashlib.sha256(open(os.path.join(CB.HERE, f), 'rb').read()).hexdigest() != h:
        sys.exit('Hash lệch: %s' % f)
m = re.search(r'Vòng cuối:\s*(\d+)', txt)
assert m and int(m.group(1)) == R

c = CB.build(CACHE, until='2026-12-03 00:00:00', allow_test=True)
dtr = CB.trading_days(c, CB.TRAIN)
cfg = RC.cfg_of(R)
ttr = CB.run(c, dtr, CB.scan(c, dtr, cfg), cfg)
ref = pd.read_csv(os.path.join(ROOT, 'vong%d' % R, 'trades.csv'))
assert [(t['date'], int(t['hm']), int(t['side']), t['outcome']) for t in ttr] == \
    list(zip(ref.date, ref.hm.astype(int), ref.side.astype(int), ref.outcome)), 'TRAIN từ build đầy đủ khác vòng cuối'

days = CB.trading_days(c, CB.TEST)
ND = len(days)
rows = []
final = None
for r in sorted({0, 1, R}):
    cf = RC.cfg_of(r)
    tr = CB.run(c, days, CB.scan(c, days, cf), cf)
    s = CB.stats(tr, ND)
    rc = CB.random_control(days, tr, cf, c=c) if tr else None
    rows.append((r, s, rc))
    if r == R:
        final = tr


def verdict(s, rc):
    if s['n'] < 30:
        return 'không đủ mẫu để kết luận'
    return 'có bằng chứng lợi thế' if s['avg'] > 0 and rc and s['avg'] > rc['p95'] else 'không có bằng chứng lợi thế'


os.makedirs(OUT, exist_ok=True)
L = ['# TEST lần 2 (%s → %s, %d ngày) — LẦN NHÌN THỨ HAI, KHÔNG MÙ' % (days[0].date, days[-1].date, ND), '',
     'Quyết định tối ưu tiếp (giai đoạn 2) được đưa ra **sau khi** đã thấy TEST lần 1 âm. Số dưới đây không phải kiểm tra mù.', '',
     '| Cấu hình | Lệnh | WR | R/lệnh sau phí | Tổng R | Chuỗi thua | Kết cục | Ngẫu nhiên: trung vị / p95 / vị trí | Luật mục 9 |',
     '|---|---|---|---|---|---|---|---|---|']
for r, s, rc in rows:
    name = 'vòng %d%s' % (r, ' (cuối)' if r == R else ' (đã chạy ở TEST lần 1)' if r == 0 else '')
    if s['n'] == 0:
        L.append('| %s | 0 | | | | | | | không đủ mẫu |' % name); continue
    L.append('| %s | %d | %.0f %% | %+.3f | %+.1f | %d | %s | %s | %s |' % (
        name, s['n'], 100 * s['wr'], s['avg'], s['tot'], s['streak'], s['oc'],
        '%+.3f / %+.3f / %.0f %%' % (rc['med'], rc['p95'], 100 * rc['pos']) if rc else '', verdict(s, rc)))
open(os.path.join(OUT, 'ket-qua.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
os.makedirs(os.path.join(OUT, 'sl'), exist_ok=True); os.makedirs(os.path.join(OUT, 'tp'), exist_ok=True)
out = []
for t in final:
    img = CM.plot(c, t, OUT, 'sl' if t['outcome'] == 'SL' else 'tp')
    out.append(dict({k: t[k] for k in ['date', 't_sig', 'hm', 'side', 'nhom', 'moc', 'gia_moc', 'Z', 'sec', 'danh_nguoc', 'huong',
                                       'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']}, img=img))
pd.DataFrame(out).to_csv(os.path.join(OUT, 'trades.csv'), index=False)
print('\n'.join(L))
