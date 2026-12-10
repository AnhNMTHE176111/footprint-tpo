# -*- coding: utf-8 -*-
"""Backtest SPEC mục 8: chạy 3 sổ trên TRAIN và TEST MỘT lần, ra KET-QUA.md + trades.csv.
Chạy: python backtest.py <thư mục cache>
Không chỉnh tham số sau khi xem TEST (SPEC 8.5)."""
import os, sys, random
from collections import defaultdict
import numpy as np
import pandas as pd
import fabio_bot as fb

CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get('TEMP', '.'), 'fabio_cache')
SEED = 20261210
POOL, SETS = 200, 1000
BOOK_NAME = {1: 'Sổ 1 — Locked value', 2: 'Sổ 2 — Momentum', 3: 'Sổ 3 — Điểm kích hoạt trần'}

bars, lv = fb.load_raw(CACHE)
DAYS = fb.build_days(bars, lv, extra_thresholds=(75,))
PER = {'TRAIN': fb.trading_days(DAYS, fb.TRAIN), 'TEST': fb.trading_days(DAYS, fb.TEST)}
ND = {k: len(v) for k, v in PER.items()}
ND['GỘP'] = ND['TRAIN'] + ND['TEST']


def run_kw(book, period, thr=None, **kw):
    out = []
    for d in PER[period]:
        bub = d.bub_alt[thr] if thr else None
        out += fb.run_book(d, book, bub=bub, **kw)
    for t in out:
        t['giai_doan'] = period
    return out


def stats(ts, nd):
    n = len(ts)
    if n == 0:
        return dict(n=0)
    ts = sorted(ts, key=lambda t: (t['day'], t['t_entry']))
    rs = [t['r'] for t in ts]
    cum = pk = dd = 0.0; st = mx = 0
    for r in rs:
        cum += r; pk = max(pk, cum); dd = max(dd, pk - cum)
        st = st + 1 if r <= 0 else 0; mx = max(mx, st)
    oc = defaultdict(int)
    for t in ts:
        oc[t['outcome']] += 1
    return dict(n=n, wr=sum(r > 0 for r in rs) / n, avg=float(np.mean(rs)), avg_g=float(np.mean([t['r_gross'] for t in ts])),
                tot=float(sum(rs)), streak=mx, dd=dd, perday=n / nd, medR=float(np.median([t['R'] for t in ts])),
                oc=' / '.join('%s %d' % (k, oc[k]) for k in ['TP', 'SL', 'BE', 'TIME'] if oc[k]),
                hit1=sum(t['hit1R'] for t in ts) / n)


HDR = '| Nhóm | Lệnh | WR | R/lệnh sau phí | R/lệnh trước phí | Tổng R | Chuỗi thua | Sụt giảm (R) | Lệnh/ngày | R trung vị (điểm) | Kết cục |'
SEP = '|---|---|---|---|---|---|---|---|---|---|---|'


def row(name, s):
    if s['n'] == 0:
        return '| %s | 0 | – | – | – | – | – | – | – | – | – |' % name
    return '| %s | %d | %.0f %% | %+.3f | %+.3f | %+.1f | %d | %.1f | %.2f | %.1f | %s |' % (
        name, s['n'], 100 * s['wr'], s['avg'], s['avg_g'], s['tot'], s['streak'], s['dd'], s['perday'], s['medR'], s['oc'])


# ---------------------------------------------------------------- đối chứng ngẫu nhiên
rnd = random.Random(SEED)
BAR_BY_MIN = {}
for p, dl in PER.items():
    m = defaultdict(list)
    for di, d in enumerate(dl):
        for i, hm in enumerate(d.m1_hm):
            if 570 <= hm <= 930:
                m[int(hm)].append((di, i))
    BAR_BY_MIN[p] = m


def pool_for(t):
    p = t['giai_doan']; dl = PER[p]; mm = BAR_BY_MIN[p]
    ks = [x for dm in range(-30, 31) for x in mm.get(t['entry_hm'] + dm, [])]
    side, dist = t['side'], t['R']
    rs = []
    for _ in range(POOL):
        di, i = rnd.choice(ks); d = dl[di]
        e = d.m1_o[i]; sl = e - side * dist
        if t['sotay'] == 2:
            res = fb.simulate(d.m1_o, d.m1_h, d.m1_l, d.m1_hm, i, side, sl, tp_mult=None, be_at=1.0)
        else:
            res = fb.simulate(d.m1_o, d.m1_h, d.m1_l, d.m1_hm, i, side, sl, tp_mult=2.0)
        rs.append(res['r'])
    return rs


def control(ts):
    if not ts:
        return None
    pools = [t['_pool'] for t in ts]
    means = sorted(sum(rnd.choice(p) for p in pools) / len(pools) for _ in range(SETS))
    real = float(np.mean([t['r'] for t in ts]))
    return dict(med=float(np.median(means)), p95=means[int(0.95 * SETS) - 1], pos=sum(m < real for m in means) / SETS, real=real)


# ---------------------------------------------------------------- chạy chính
MAIN = {}
for b in (1, 2, 3):
    for p in ('TRAIN', 'TEST'):
        MAIN[(b, p)] = run_kw(b, p)
for ts in MAIN.values():
    for t in ts:
        t['_pool'] = pool_for(t)
ALL = [t for ts in MAIN.values() for t in ts]


def sel(b, p):
    if p == 'GỘP':
        return MAIN[(b, 'TRAIN')] + MAIN[(b, 'TEST')]
    return MAIN[(b, p)]


# ---------------------------------------------------------------- cột phụ (chốt trước)
SUB = {}
for p in ('TRAIN', 'TEST'):
    for b in (1, 2, 3):
        SUB[('Ngưỡng bong bóng 75', b, p)] = run_kw(b, p, thr=75)
        SUB[('Chi phí 1,5 điểm', b, p)] = run_kw(b, p, cost=1.5)
    SUB[('Bỏ luật đích tự nhiên', 1, p)] = run_kw(1, p, s1_rule_target=False)
    SUB[('Bỏ trần cỡ stop', 1, p)] = run_kw(1, p, s1_cap=False)
    SUB[('TP 1R', 1, p)] = run_kw(1, p, tp_mult=1.0)
    SUB[('TP 1R', 3, p)] = run_kw(3, p, tp_mult=1.0)
    SUB[('Chốt hẳn ở 1R', 2, p)] = run_kw(2, p, momentum_tp1=True)

# ---------------------------------------------------------------- báo cáo
L = []
w = L.append
w('# Kết quả backtest — bot theo giáo án Bootcamp Fabio (NQ M5, RTH)')
w('')
w('- Spec: [SPEC.md](SPEC.md) (Fable chốt trước). Bản cài đặt: [fabio_bot.py](fabio_bot.py). Chạy TEST **một lần**, không chỉnh số sau khi xem.')
w('- Dữ liệu NQZ26: %d phiên RTH đầy đủ (%s → %s). Ngày giao dịch: TRAIN %d (%s → %s), TEST %d (%s → %s).' % (
    len(DAYS), DAYS[0].date, DAYS[-1].date, ND['TRAIN'], PER['TRAIN'][0].date, PER['TRAIN'][-1].date,
    ND['TEST'], PER['TEST'][0].date, PER['TEST'][-1].date))
w('- Chi phí 1,0 điểm/lệnh. Cùng nến M1 chạm SL và TP (hoặc mốc +1R) → tính SL. Đóng lệnh 15:55 NY. WR = tỉ lệ lệnh có R sau phí > 0.')
w('- Kết cục: TP = chạm đích · SL = chạm stop · BE = thoát ở hoà vốn (sổ 2) · TIME = đóng cuối phiên.')
w('- Đối chứng: mỗi lệnh thật 200 lệnh vào ngẫu nhiên (cùng sổ, hướng, khoảng stop, luật thoát, giờ NY ±30 phút, cùng giai đoạn), 1.000 bộ, hạt giống %d.' % SEED)
w('')

# Tổng 3 sổ
w('## 1. Tổng từng sổ')
w('')
w(HDR); w(SEP)
for b in (1, 2, 3):
    for p in ('TRAIN', 'TEST', 'GỘP'):
        w(row('%s · %s' % (BOOK_NAME[b], p), stats(sel(b, p), ND[p])))
w('')
w('### Đối chứng vào ngẫu nhiên')
w('')
w('| Sổ · giai đoạn | Lệnh | R/lệnh thật | Ngẫu nhiên trung vị | Ngẫu nhiên phân vị 95 | Vị trí lệnh thật |')
w('|---|---|---|---|---|---|')
CTRL = {}
for b in (1, 2, 3):
    for p in ('TRAIN', 'TEST', 'GỘP'):
        c = control(sel(b, p)); CTRL[(b, p)] = c
        if c:
            w('| %s · %s | %d | %+.3f | %+.3f | %+.3f | %.0f %% |' % (BOOK_NAME[b], p, len(sel(b, p)), c['real'], c['med'], c['p95'], 100 * c['pos']))
        else:
            w('| %s · %s | 0 | – | – | – | – |' % (BOOK_NAME[b], p))
w('')

# Kết luận theo luật 8.5
w('## 2. Kết luận theo luật chốt trước (SPEC 8.5)')
w('')
CONC = {}
for b in (1, 2, 3):
    p = 'GỘP' if b == 1 else 'TEST'
    ts = sel(b, p); c = CTRL[(b, p)]; n = len(ts)
    if b == 1 and n < 30:
        v = 'không đủ mẫu để kết luận (n = %d < 30, gộp TRAIN + TEST)' % n
    elif n < 30:
        v = 'không đủ mẫu (n = %d < 30)' % n
    elif c['real'] > 0 and c['real'] > c['p95']:
        v = '**có bằng chứng lợi thế** (n = %d, R/lệnh %+.3f > phân vị 95 ngẫu nhiên %+.3f)' % (n, c['real'], c['p95'])
    else:
        why = []
        if c['real'] <= 0: why.append('R/lệnh sau phí %+.3f ≤ 0' % c['real'])
        if c['real'] <= c['p95']: why.append('không vượt phân vị 95 ngẫu nhiên (%+.3f, vị trí %.0f %%)' % (c['p95'], 100 * c['pos']))
        v = '**không có bằng chứng lợi thế** (n = %d; %s)' % (n, '; '.join(why))
    CONC[b] = v
    w('- %s, đọc trên %s: %s.' % (BOOK_NAME[b], p, v))
if CONC:
    w('- Sổ 1 đọc trên gộp TRAIN + TEST là bằng chứng yếu hơn: định nghĩa được chọn sau khi đếm tần suất trên TRAIN.')
w('')


def group_table(title, b, keyf, order=None):
    w('### ' + title)
    w('')
    w(HDR); w(SEP)
    for p in ('TRAIN', 'TEST', 'GỘP'):
        g = defaultdict(list)
        for t in sel(b, p):
            g[keyf(t)].append(t)
        keys = order or sorted(g)
        for k in keys:
            w(row('%s · %s' % (k, p), stats(g.get(k, []), ND[p])))
    w('')


w('## 3. Tách nhóm — %s' % BOOK_NAME[1])
w('')
group_table('Nhóm mốc', 1, lambda t: 'mốc hôm trước' if t['nhom'] == 'D1' else ('rìa profile đang hình thành' if t['nhom'] == 'DEV' else 'mốc 2–5 phiên trước'),
            ['mốc hôm trước', 'mốc 2–5 phiên trước', 'rìa profile đang hình thành'])
group_table('Loại mốc', 1, lambda t: t['moc'], ['POC', 'VAH', 'VAL'])
group_table('Thuận / đánh ngược', 1, lambda t: 'đánh ngược' if t['danh_nguoc'] else 'thuận', ['thuận', 'đánh ngược'])
group_table('Nhóm bias', 1, lambda t: t['nhom_bias'])
group_table('Hướng lệnh', 1, lambda t: 'buy' if t['side'] == 1 else 'sell', ['buy', 'sell'])
group_table('Cùng nến / hai nến', 1, lambda t: 'cùng nến' if t['cung_nen'] else 'hai nến', ['cùng nến', 'hai nến'])
group_table('Delta level trong mẫu', 1, lambda t: 'có' if t['dl_trong_mau'] else 'không', ['có', 'không'])

w('## 4. Tách nhóm — %s' % BOOK_NAME[2])
w('')
group_table('Theo hướng ưu tiên', 2, lambda t: t['theo_huong'], ['thuan', 'nguoc', 'can bang'])
group_table('Hướng lệnh', 2, lambda t: 'buy' if t['side'] == 1 else 'sell', ['buy', 'sell'])
w('### Tỉ lệ chạm +1R trước stop (video nói "~75 %")')
w('')
w('| Giai đoạn | Lệnh | Chạm +1R trước stop |')
w('|---|---|---|')
for p in ('TRAIN', 'TEST', 'GỘP'):
    s = stats(sel(2, p), ND[p])
    w('| %s | %d | %s |' % (p, s['n'], '–' if s['n'] == 0 else '%.0f %%' % (100 * s['hit1'])))
w('')

w('## 5. Tách nhóm — %s' % BOOK_NAME[3])
w('')
group_table('Theo hướng ưu tiên', 3, lambda t: t['theo_huong'], ['thuan', 'nguoc', 'can bang'])
group_table('Hướng lệnh', 3, lambda t: 'buy' if t['side'] == 1 else 'sell', ['buy', 'sell'])
group_table('Cùng nến / hai nến', 3, lambda t: 'cùng nến' if t['cung_nen'] else 'hai nến', ['cùng nến', 'hai nến'])
group_table('Giờ kích hoạt', 3, lambda t: 'nửa giờ đầu' if t['k'] < 6 else 'phần còn lại', ['nửa giờ đầu', 'phần còn lại'])

w('## 6. Cột phụ (chốt trước, chỉ tham khảo, không dùng để chọn tham số)')
w('')
w(HDR); w(SEP)
names = []
for (name, b, p) in SUB:
    if (name, b) not in names:
        names.append((name, b))
for name, b in names:
    for p in ('TRAIN', 'TEST', 'GỘP'):
        ts = SUB[(name, b, 'TRAIN')] + SUB[(name, b, 'TEST')] if p == 'GỘP' else SUB[(name, b, p)]
        w(row('%s · %s · %s' % (BOOK_NAME[b].split(' — ')[0], name, p), stats(ts, ND[p])))
w('')

open(os.path.join(fb.HERE, 'KET-QUA.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
cols = ['giai_doan', 'sotay', 'day', 't_close', 't_entry', 't_exit', 'side', 'entry', 'sl', 'R', 'exit_px', 'outcome', 'r', 'r_gross',
        'hit1R', 'huong', 'theo_huong', 'nhom_bias', 'nhom', 'moc', 'gia_moc', 'danh_nguoc', 'dich', 'cung_nen', 'dl_trong_mau']
pd.DataFrame([{c: t.get(c) for c in cols} for t in ALL]).sort_values(['sotay', 'day', 't_entry']).to_csv(
    os.path.join(fb.HERE, 'trades.csv'), index=False)
print('\n'.join(L[:60]))
