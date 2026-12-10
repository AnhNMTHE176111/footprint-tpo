# -*- coding: utf-8 -*-
"""SPEC-V2 mục 10, ý 12–14 trên dữ liệu thật (CHỈ TRAIN):
  12. ứng viên + lệnh TRAIN khớp từng dòng với tham chiếu vòng 0 của Fable;
  13. không nhìn trước: cắt dữ liệu tại một nến, ứng viên trước nến đó không đổi;
  14. build() chặn đọc TEST khi không có cờ.
Chạy: python check_v2.py <thư mục cache>"""
import os, sys
import numpy as np
import pandas as pd
import corven_bot as CB

CACHE = sys.argv[1]
ok = True


def fail(m):
    global ok
    ok = False
    print('  LỆCH:', m)


# 14
try:
    CB.build(CACHE, until='2026-12-31 00:00:00')
    fail('build đọc được TEST khi không có cờ')
except AssertionError:
    print('[14] build chặn đọc TEST: đúng')

c = CB.build(CACHE)
days = CB.trading_days(c, CB.TRAIN)
print('ngày TRAIN:', len(days), days[0].date, '→', days[-1].date, '| nến M1 cuối', c.t[-1])
cands = CB.scan(c, days)
trades = CB.run(c, days, cands)

REF = os.path.join(CB.HERE, 'fable_v0')
rc = pd.read_csv(os.path.join(REF, 'ref_candidates_train.csv'))
rt = pd.read_csv(os.path.join(REF, 'ref_trades_train.csv'))
print('[12] ứng viên: ref %d, bản cài đặt %d · lệnh: ref %d, bản cài đặt %d' % (len(rc), len(cands), len(rt), len(trades)))


def same(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return str(a) == str(b)
    if (a is None or (isinstance(a, float) and np.isnan(a))) and (b is None or (isinstance(b, float) and np.isnan(b))):
        return True
    return abs(float(a) - float(b)) < 0.006


if len(rc) != len(cands):
    a = set(zip(rc.t, rc.side)); b = {(x['t'], x['side']) for x in cands}
    fail('ứng viên chỉ ở ref %s | chỉ ở bản cài đặt %s' % (sorted(a - b)[:8], sorted(b - a)[:8]))
else:
    for k, (_, r) in enumerate(rc.iterrows()):
        x = cands[k]
        for col in ['date', 't', 'side', 'nhom', 'moc', 'gia_moc', 'sl', 'R_plan', 'danh_nguoc', 'huong', 'sec', 'n_moc']:
            if not same(r[col], x[col]):
                fail('ứng viên %d %s cột %s: ref %r vs %r' % (k, r.t, col, r[col], x[col]))
if len(rt) != len(trades):
    a = set(rt.t_sig); b = {x['t_sig'] for x in trades}
    fail('lệnh chỉ ở ref %s | chỉ ở bản cài đặt %s' % (sorted(a - b)[:8], sorted(b - a)[:8]))
else:
    for k, (_, r) in enumerate(rt.iterrows()):
        x = trades[k]
        for col in ['t_sig', 't_entry', 'side', 'nhom', 'moc', 'sec', 'entry', 'sl', 'R', 'outcome', 'exit_px', 't_exit', 'r']:
            if not same(r[col], x[col]):
                fail('lệnh %d %s cột %s: ref %r vs %r' % (k, r.t_sig, col, r[col], x[col]))

# 13. cắt dữ liệu tại 3 nến ngẫu nhiên, dựng lại toàn bộ, so ứng viên trước nến cắt
rng = np.random.default_rng(5)
for _ in range(4):
    d = days[int(rng.integers(5, len(days)))]
    rth = np.nonzero((d.s_hm >= 600) & (d.s_hm < 950))[0]   # cắt trong RTH: phiên Âu + RTH trước đó đều được so
    j = int(rng.choice(rth))
    cut = d.s_t[j + 1]                       # giữ tới hết nến j
    old = CB.FB.MIN_FULL
    CB.FB.MIN_FULL = 1 if d.s_hm[j] >= 570 else old   # cắt giữa RTH thì phiên hôm đó chưa đủ 385 nến
    cc = CB.build(CACHE, until=cut)
    CB.FB.MIN_FULL = old
    keep = {x.date for x in c.days if x.date < d.date} | {d.date}
    cc.days = [x for x in cc.days if x.date in keep]
    CB.FB.assign_context(cc.days)
    CB.attach_sessions(cc)
    dc = [x for x in cc.days if x.date == d.date]
    if not dc:      # cắt trước 09:30: phiên RTH chưa có → hôm đó chưa phải "phiên đầy đủ"; bỏ qua ca này
        print('[13] cắt %s trước RTH: phiên chưa có, bỏ qua' % cut)
        continue
    a = [(x['t'], x['side'], x['nhom'], x['moc'], x['sl'], x['sec']) for x in cands if x['date'] == d.date and x['j'] <= j - 1]
    b = [(x['t'], x['side'], x['nhom'], x['moc'], x['sl'], x['sec']) for x in CB.scan(cc, dc) if x['j'] <= j - 1]
    if a != b:
        fail('nhìn trước khi cắt tại %s: %s vs %s' % (cut, a, b))
    print('[13] cắt tại %s: %d ứng viên trước nến cắt, so xong' % (cut, len(a)))

print('KẾT QUẢ:', 'KHỚP HẾT' if ok else 'CÓ LỆCH')
sys.exit(0 if ok else 1)
