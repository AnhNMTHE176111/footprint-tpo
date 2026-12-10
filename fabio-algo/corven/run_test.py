# -*- coding: utf-8 -*-
"""Chạy TEST MỘT LẦN (SPEC-V2 mục 8.7, 9) với cấu hình vòng cuối đã đóng băng.
Chạy: python run_test.py <thư mục cache> <vòng cuối>
- Kiểm hash các file đóng băng trong rounds/DONG-BANG.md; lệch hash → dừng.
- Đã có rounds/TEST/ket-qua.md → dừng (không chạy lại TEST).
- Build trên toàn bộ dữ liệu tới 2026-12-03; kiểm lệnh TRAIN từ build này trùng rounds/vong<r>/trades.csv (không lookahead khi thêm dữ liệu).
Ra: rounds/TEST/ket-qua.md, rounds/TEST/trades.csv"""
import hashlib, os, re, sys

import numpy as np
import pandas as pd

import corven_bot as CB
import rounds_cfg as RC

CACHE, R = sys.argv[1], int(sys.argv[2])
ROOT = os.path.join(CB.HERE, 'rounds')
OUT = os.path.join(ROOT, 'TEST')
FREEZE = os.path.join(ROOT, 'DONG-BANG.md')


def sha(p):
    return hashlib.sha256(open(os.path.join(CB.HERE, p), 'rb').read()).hexdigest()


if os.path.exists(os.path.join(OUT, 'ket-qua.md')):
    sys.exit('TEST đã chạy rồi (rounds/TEST/ket-qua.md). Không chạy lại.')
txt = open(FREEZE, encoding='utf-8').read()
pairs = re.findall(r'`([\w./-]+)`\s*\|\s*`([0-9a-f]{64})`', txt)
assert pairs, 'DONG-BANG.md không có hash'
for f, h in pairs:
    if sha(f) != h:
        sys.exit('Hash lệch: %s — code/SPEC đã đổi sau khi đóng băng.' % f)
m = re.search(r'Vòng cuối:\s*(\d+)', txt)
assert m and int(m.group(1)) == R, 'vòng cuối không khớp DONG-BANG.md'

cfg = RC.cfg_of(R)
c = CB.build(CACHE, until='2026-12-03 00:00:00', allow_test=True)

# 1) TRAIN từ build đầy đủ phải trùng vòng cuối (bằng chứng không nhìn tương lai)
dtr = CB.trading_days(c, CB.TRAIN)
ttr = CB.run(c, dtr, CB.scan(c, dtr, cfg), cfg)
ref = pd.read_csv(os.path.join(ROOT, 'vong%d' % R, 'trades.csv'))
got = [(t['date'], int(t['hm']), int(t['side']), t['outcome']) for t in ttr]
exp = list(zip(ref.date, ref.hm.astype(int), ref.side.astype(int), ref.outcome))
assert got == exp, 'lệnh TRAIN từ build đầy đủ KHÁC vòng %d — dừng, không đọc TEST' % R

# 2) TEST
days = CB.trading_days(c, CB.TEST)
ND = len(days)
tr = CB.run(c, days, CB.scan(c, days, cfg), cfg)
s = CB.stats(tr, ND)
rc = CB.random_control(days, tr, cfg) if tr else None
s_tr = CB.stats(ttr, len(dtr))

if s['n'] < 30:
    verdict = 'không đủ mẫu để kết luận'
elif s['avg'] > 0 and rc and s['avg'] > rc['p95']:
    verdict = 'có bằng chứng lợi thế'
else:
    verdict = 'không có bằng chứng lợi thế'

os.makedirs(OUT, exist_ok=True)
L = ['# TEST (%s → %s, %d ngày) — cấu hình vòng %d, chạy một lần' % (days[0].date, days[-1].date, ND, R), '',
     'Luật thêm: %s' % (', '.join(n for n, _ in cfg.extra) or 'không'), '',
     '| | Lệnh | WR | R/lệnh sau phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Kết cục |', '|---|---|---|---|---|---|---|---|']
for name, x in (('**TEST**', s), ('TRAIN (đã tối ưu, chỉ để so)', s_tr)):
    if x['n']:
        L.append('| %s | %d | %.0f %% | %+.3f | %+.1f | %d | %.1f | %s |' % (name, x['n'], 100 * x['wr'], x['avg'], x['tot'], x['streak'], x['dd'], x['oc']))
    else:
        L.append('| %s | 0 | | | | | | |' % name)
if rc:
    L += ['', 'Đối chứng vào ngẫu nhiên TEST: trung vị %+.3f · phân vị 95 %+.3f · vị trí lệnh thật %.0f %%' % (rc['med'], rc['p95'], 100 * rc['pos'])]
L += ['', '**Kết luận theo luật mục 9: %s.**' % verdict, '',
      'Ghi chú độ sạch TEST: (i) vòng trước đã xem lệnh các sổ Fabio trên giai đoạn này (cùng mốc zone, khác cách vào); '
      '(ii) bản CORVEN thuần từng chạy trên 2026-10-26 → 11-25, trùng 11-09 → 11-25. Luật V2 chưa ai xem trên TEST trước lần chạy này.']
open(os.path.join(OUT, 'ket-qua.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
pd.DataFrame([{k: t[k] for k in ['date', 't_sig', 'hm', 'side', 'nhom', 'moc', 'gia_moc', 'Z', 'sec', 'danh_nguoc', 'huong',
                                 'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']} for t in tr]).to_csv(os.path.join(OUT, 'trades.csv'), index=False)
print('\n'.join(L))
