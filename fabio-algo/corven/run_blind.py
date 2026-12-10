# -*- coding: utf-8 -*-
"""Kiểm tra MÙ trên dữ liệu mới của người học (SPEC-V2 mục 14.6), cấu hình đóng băng ở rounds/DONG-BANG-4.md.
Chạy: python run_blind.py <thư mục blind> <tên đợt> <ngày đầu> <ngày cuối>
  <thư mục blind> chứa signals/ (lõi C# chạy trên file ghép của merge_abc.py) và là nơi đặt cache dữ liệu ghép A+B+C.
- Kiểm hash đóng băng; đợt đã chạy (rounds/<tên đợt>/ket-qua.md) thì dừng.
- Lệnh trên toàn bộ dữ liệu học (CB.FULL) từ dữ liệu + tín hiệu mới phải trùng rounds/vong<r>_full/trades.csv.
Ra: rounds/<tên đợt>/ket-qua.md, trades.csv, sl/, tp/."""
import hashlib, os, pickle, re, sys

import pandas as pd

import chart_m1 as CM
import corven_bot as CB
import rounds_cfg as RC

FB = CB.FB
BL, NAME, D0, D1 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
ROOT = os.path.join(CB.HERE, 'rounds')
OUT = os.path.join(ROOT, NAME)
FREEZE = os.path.join(ROOT, 'DONG-BANG-4.md')
DD = os.path.abspath(os.path.join(CB.HERE, '..', '..', 'data-export', 'data-footprint'))
F_C = os.path.join(DD, 'fp_NQZ26_XCME_Time_20261109-20261210_30d14h')
BC_SPLIT = '2026-12-03 00:00:00'

if os.path.exists(os.path.join(OUT, 'ket-qua.md')):
    sys.exit('Đợt %s đã chạy rồi. Không chạy lại.' % NAME)
txt = open(FREEZE, encoding='utf-8').read()
for f, h in re.findall(r'`([\w./-]+)`\s*\|\s*`([0-9a-f]{64})`', txt):
    if hashlib.sha256(open(os.path.join(CB.HERE, f), 'rb').read()).hexdigest() != h:
        sys.exit('Hash lệch: %s — bản đóng băng đã bị sửa.' % f)
R = int(re.search(r'Vòng cuối:\s*(\d+)', txt).group(1))
cfg = RC.cfg_of(R)

# dữ liệu ghép A + B + C (cùng cột, cùng cách đọc như FB.load_raw), cache riêng
cache = os.path.join(BL, 'cache')
os.makedirs(cache, exist_ok=True)
raw = os.path.join(cache, 'nq_ab_raw.pkl')
if not os.path.exists(raw):
    bars = pd.concat([FB._read(FB.F_A + '_bars.csv', FB.T0, FB.AB_SPLIT, FB.BAR_COLS),
                      FB._read(FB.F_B + '_bars.csv', FB.AB_SPLIT, BC_SPLIT, FB.BAR_COLS),
                      FB._read(F_C + '_bars.csv', BC_SPLIT, '2099', FB.BAR_COLS)], ignore_index=True)
    lv = pd.concat([FB._read(FB.F_A + '.csv', FB.T0, FB.AB_SPLIT, FB.LV_COLS),
                    FB._read(FB.F_B + '.csv', FB.AB_SPLIT, BC_SPLIT, FB.LV_COLS),
                    FB._read(F_C + '.csv', BC_SPLIT, '2099', FB.LV_COLS)], ignore_index=True)
    pickle.dump((bars, lv), open(raw, 'wb'), protocol=4)

CB.SIG = os.path.join(BL, 'signals')
until = (pd.Timestamp(D1) + pd.Timedelta(days=1)).strftime('%Y-%m-%d 00:00:00')
c = CB.build(cache, until=until, allow_test=True)

# 1) dữ liệu học dựng lại từ nguồn mới phải cho đúng các lệnh của bản đóng băng
dfull = CB.trading_days(c, CB.FULL)
tfull = CB.run(c, dfull, CB.scan(c, dfull, cfg), cfg)
ref = pd.read_csv(os.path.join(ROOT, 'vong%d_full' % R, 'trades.csv'))
assert [(t['date'], int(t['hm']), int(t['side']), t['outcome']) for t in tfull] == \
    list(zip(ref.date, ref.hm.astype(int), ref.side.astype(int), ref.outcome)), 'dữ liệu học dựng lại KHÁC bản đóng băng — dừng'

# 2) kiểm tra mù
days = CB.trading_days(c, (D0, D1))
ND = len(days)
cands = CB.scan(c, days, cfg)
tr = CB.run(c, days, cands, cfg)
s = CB.stats(tr, ND)
rc = CB.random_control(days, tr, cfg, c=c) if tr else None
c0 = RC.cfg_of(0)
t0 = CB.run(c, days, CB.scan(c, days, c0), c0)
s0 = CB.stats(t0, ND)

if s['n'] < 30:
    verdict = 'không đủ mẫu để kết luận'
elif s['avg'] > 0 and rc and s['avg'] > rc['p95']:
    verdict = 'có bằng chứng lợi thế'
else:
    verdict = 'không có bằng chứng lợi thế'

os.makedirs(os.path.join(OUT, 'sl'), exist_ok=True); os.makedirs(os.path.join(OUT, 'tp'), exist_ok=True)
L = ['# Kiểm tra mù %s: %s → %s (%d ngày giao dịch) — bản vòng %d đóng băng' % (NAME, days[0].date if days else D0, days[-1].date if days else D1, ND, R), '',
     'Dữ liệu chưa ai xem khi sửa luật. Dữ liệu học dựng lại từ nguồn mới khớp 100 % lệnh của bản đóng băng; tín hiệu C# trước 2026-12-03 trùng khít bản cũ.', '',
     'Ứng viên trước quản lý vị thế: %d.' % len(cands), '',
     '| Cấu hình | Lệnh | WR | R/lệnh sau phí | Tổng R | Kết cục |', '|---|---|---|---|---|---|']
for name, x in (('**Vòng %d (bản đóng băng)**' % R, s), ('Vòng 0 (bản gốc, để so)', s0)):
    L.append('| %s | %d | %s | %s | %s | %s |' % (name, x.get('n', 0), '%.0f %%' % (100 * x['wr']) if x.get('n') else '',
                                                 '%+.3f' % x['avg'] if x.get('n') else '', '%+.1f' % x['tot'] if x.get('n') else '', x.get('oc', '')))
if rc:
    L += ['', 'Đối chứng vào ngẫu nhiên: trung vị %+.3f · phân vị 95 %+.3f · vị trí lệnh thật %.0f %%' % (rc['med'], rc['p95'], 100 * rc['pos'])]
L += ['', '**Kết luận theo luật SPEC-V2 mục 9: %s.**' % verdict, '', '## Từng lệnh', '',
      '| Ngày | Giờ NY | Lệnh | Mốc | Thuận/ngược | Tín hiệu 2 | Stop (điểm) | Kết cục | R | Chart |', '|---|---|---|---|---|---|---|---|---|---|']
rows = []
for t in tr:
    img = CM.plot(c, t, OUT, 'sl' if t['outcome'] == 'SL' else 'tp')
    L.append('| %s | %02d:%02d | %s | %s %s | %s | %s | %.2f | %s | %+.2f | [ảnh](%s) |' % (
        t['date'], t['hm'] // 60, t['hm'] % 60, 'buy' if t['side'] == 1 else 'sell', t['nhom'], t['moc'],
        'ngược' if t['danh_nguoc'] else 'thuận', t['sec'], t['R'], t['outcome'], t['r'], img))
    rows.append(dict({k: t[k] for k in ['date', 't_sig', 'hm', 'side', 'nhom', 'moc', 'gia_moc', 'Z', 'sec', 'danh_nguoc', 'huong',
                                        'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']}, img=img))
open(os.path.join(OUT, 'ket-qua.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'trades.csv'), index=False)
print('\n'.join(L))
