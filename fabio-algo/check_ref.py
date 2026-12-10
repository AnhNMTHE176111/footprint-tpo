# -*- coding: utf-8 -*-
"""Test trên dữ liệu thật (SPEC 12, ý 11–13), CHỈ in số TRAIN — không in gì về TEST.
  11. Ứng viên TRAIN (trước quản lý vị thế) trùng từng dòng với tham chiếu của Fable.
  12. Phần chồng A/B trùng 100%.
  13. Không nhìn trước: cắt dữ liệu tại một nến bất kỳ, tín hiệu trước nến đó không đổi.
Chạy: python check_ref.py <thư mục cache>"""
import os, sys
import numpy as np
import pandas as pd
import fabio_bot as fb

CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get('TEMP', '.'), 'fabio_cache')
REF = os.path.join(fb.HERE, 'fable_measure')
ok = True


def fail(msg):
    global ok
    ok = False
    print('  LỆCH:', msg)


# ---- 12. ghép file
ov = fb.check_overlap(CACHE)
print('[12] phần chồng A/B:', ov)
if ov['bad_bars'] or ov['bad_cells']:
    fail('A/B không trùng'); sys.exit(1)

bars, lv = fb.load_raw(CACHE)
days = fb.build_days(bars, lv)
tr = fb.trading_days(days, fb.TRAIN)
print('phiên đầy đủ:', len(days), days[0].date, '→', days[-1].date, '| ngày giao dịch TRAIN:', len(tr))

# ---- 11a. bảng ngày
rd = pd.read_csv(os.path.join(REF, 'ref_days_train.csv'))
mine = pd.DataFrame([dict(day=d.date, hom_qua=d.prev.label, dai_han=d.dai_han, huong=d.H, Z=d.Z, medr_prev=d.medr_prev,
                          poc1=d.prev.prof.poc, vah1=d.prev.prof.vah, val1=d.prev.prof.val) for d in tr])
dai_map = {'ChuaDu': 'TrungTinh'}
if len(rd) != len(mine):
    fail('số ngày %d vs %d' % (len(rd), len(mine)))
for (_, a), (_, b) in zip(rd.iterrows(), mine.iterrows()):
    for c in ['day', 'hom_qua', 'huong', 'Z', 'medr_prev', 'poc1', 'vah1', 'val1']:
        if (a[c] != b[c]) if isinstance(a[c], str) else abs(a[c] - b[c]) > 1e-9:
            fail('%s %s: ref %s vs %s' % (a.day, c, a[c], b[c]))
    if dai_map.get(a.dai_han, a.dai_han) != b.dai_han:
        fail('%s dai_han %s vs %s' % (a.day, a.dai_han, b.dai_han))
print('[11] bảng ngày: %d dòng so xong' % len(rd))

# ---- 11b. ứng viên
S1, S2, S3 = [], [], []
for d in tr:
    s1, s2, s3 = fb.scan_day(d)
    for x in s1: S1.append(dict(t_close=d.m5[x['k']].t_close, **{k: v for k, v in x.items() if k != 'cands'}))
    for x in s2: S2.append(dict(t_close=d.m5[x['k']].t_close, **x))
    for x in s3: S3.append(dict(t_close=d.m5[x['k']].t_close, **x))


def cmp(name, ref_file, mine, cols):
    r = pd.read_csv(os.path.join(REF, ref_file))
    m = pd.DataFrame(mine)
    print('[11] %s: ref %d dòng, bản cài đặt %d dòng' % (name, len(r), len(m)))
    if len(r) != len(m):
        rk = set(zip(r.t_close, r.side)); mk = set(zip(m.t_close, m.side))
        fail('%s chỉ có ở ref: %s | chỉ có ở bản cài đặt: %s' % (name, sorted(rk - mk)[:10], sorted(mk - rk)[:10]))
        return
    for i in range(len(r)):
        for c in cols:
            a, b = r.iloc[i][c], m.iloc[i][c]
            if isinstance(a, str) or isinstance(b, str):
                same = str(a) == str(b)
            elif (a is None or (isinstance(a, float) and np.isnan(a))) and (b is None or (isinstance(b, float) and np.isnan(b))):
                same = True
            else:
                same = abs(float(a) - float(b)) < 1e-9
            if not same:
                fail('%s dòng %d %s cột %s: ref %r vs %r' % (name, i, r.iloc[i].t_close, c, a, b))


cmp('sổ 1', 'ref_signals_train.csv', S1, ['t_close', 'side', 'nhom', 'moc', 'gia_moc', 'sl', 'R_plan', 'danh_nguoc', 'dich',
                                           'huong', 'cung_nen', 'delta_level', 'dl_trong_mau'])
cmp('sổ 2', 'ref_momentum_train.csv', S2, ['t_close', 'side', 'sl', 'R_plan', 'huong'])
cmp('sổ 3', 'ref_trigger_tran_train.csv', S3, ['t_close', 'side', 'sl', 'R_plan', 'huong', 'cung_nen'])

# ---- 13. không nhìn trước: cắt dữ liệu thô tại một nến giữa phiên TRAIN, dựng lại, so tín hiệu trước nến cắt
rng = np.random.default_rng(11)
for cut_day in rng.choice([d.date for d in tr[5:]], 3, replace=False):
    d0 = next(d for d in days if d.date == cut_day)
    kc = int(rng.integers(20, 70))
    cut_t = d0.m5[kc].t_close           # bỏ mọi dòng từ giờ đóng nến kc trở đi (nến kc còn đủ)
    # dựng lại từ dữ liệu bị cắt; phiên bị cắt chưa đủ 385 nến nên tạm hạ ngưỡng phiên đầy đủ,
    # rồi giữ đúng các phiên đầy đủ gốc đứng trước + phiên bị cắt
    old = fb.MIN_FULL; fb.MIN_FULL = 1
    days_c = fb.build_days(bars[bars.datetime < cut_t], lv[lv.datetime < cut_t], extra_thresholds=())
    fb.MIN_FULL = old
    keep = {d.date for d in days if d.date < cut_day} | {cut_day}
    ctx = [d for d in days_c if d.date in keep]
    fb.assign_context(ctx)
    dc = ctx[-1]
    assert dc.date == cut_day and len(dc.m5) == kc + 1
    a = fb.scan_day(d0); b = fb.scan_day(dc)
    for s, (xa, xb) in enumerate(zip(a, b), 1):
        ka = [(x['k'], x['side'], x['sl'], x['R_plan']) for x in xa if x['k'] <= kc]
        kb = [(x['k'], x['side'], x['sl'], x['R_plan']) for x in xb if x['k'] <= kc]
        if ka != kb:
            fail('nhìn trước sổ %d ngày %s cắt sau nến %d: %s vs %s' % (s, cut_day, kc, ka, kb))
    print('[13] cắt %s sau nến %d: so xong' % (cut_day, kc))

print('KẾT QUẢ:', 'KHỚP HẾT' if ok else 'CÓ LỆCH')
sys.exit(0 if ok else 1)
