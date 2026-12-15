"""Parity C# (lõi THẬT của OrderFlowBubbles qua perf/Golden, chế độ stophunt --marks) = Python ref_vap.py trên 3 file golden.
Cắt file footprint theo giờ (giữ bar_idx) ra thư mục tạm, chạy Golden, so từng dấu: chấm (thời gian, màu, giá vẽ), vùng stacked imbalance
(thời gian, phía, hai mép), kiệt sức (thời gian, đỉnh/đáy). Bỏ nến CUỐI của mỗi đoạn (C# coi là nến đang chạy).
Chạy (từ thư mục quantower-orderflow-indicator, sau khi dotnet build -c Release perf/Golden):
    python research/vap_multiplier_2026-11-29/cs_parity.py
"""
import csv, os, subprocess, sys, tempfile, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FP = os.path.join(ROOT, 'data-export', 'data-footprint')
GOLD = os.path.join(HERE, 'golden')
DLL = os.path.join(ROOT, 'quantower-orderflow-indicator', 'perf', 'Golden', 'bin', 'Release', 'net10.0-windows', 'Golden.dll')
TMP = os.path.join(tempfile.gettempdir(), 'vap_parity')
os.makedirs(TMP, exist_ok=True)

# Từ 2026-11-30 NQ dùng hàng CỐ ĐỊNH 8 tick -> so với golden Python --fixed-m 8 (marks_NQ_M1_1104-1106_fixed8.csv).
CASES = [
    ('NQ_M1_1104-1106_fixed8', 'fp_NQZ26_XCME_Time_20260826-20261124_90d.csv', '0.25', 'NQZ26', '1', '2026-11-04 00:00', '2026-11-06 23:59'),
    ('GC_M1_1104-1106', 'fp_GCZ26_XCEC_Time_20260811-20261109_90d.csv', '0.1', 'GCZ26', '1', '2026-11-04 00:00', '2026-11-06 23:59'),
    ('GC_M5_1108-1118', 'fp_GCZ26_XCEC_Time_20261108-20261118_9d16h.csv', '0.1', 'GCZ26', '5', None, None),
    # 2026-12-15: MBT/BTC hàng VAP tự động + bộ chấm riêng (3,0 / ±2 hàng / che 2). File M1; bản 'as5' chạy cùng file với --minutes 5 (band 20–35).
    ('MBT_M1_1209-1211', 'fp_MBTZ26_XCME_Time_20261115-20261215_30d11h.csv', '5', 'MBTZ26', '1', '2026-12-09 00:00', '2026-12-11 23:59'),
    ('MBT_M1as5_1209-1211', 'fp_MBTZ26_XCME_Time_20261115-20261215_30d11h.csv', '5', 'MBTZ26', '5', '2026-12-09 00:00', '2026-12-11 23:59'),
    # khung M5 THẬT: gộp từ file M1 bằng research/mbt_dots_2026-12-15/make_m5.py (tự tạo trong thư mục tạm nếu chưa có)
    ('MBT_M5_1208-1215', os.path.join(TMP, 'MBT_M5_1208-1215_src.csv'), '5', 'MBTZ26', '5', None, None),
]

_m5 = os.path.join(TMP, 'MBT_M5_1208-1215_src.csv')
if not os.path.exists(_m5):
    subprocess.run([sys.executable, os.path.join(HERE, '..', 'mbt_dots_2026-12-15', 'make_m5.py'),
                    os.path.join(FP, 'fp_MBTZ26_XCME_Time_20261115-20261215_30d11h.csv'), _m5, '2026-12-08 00:00'], check=True)

def slice_csv(src, dst, t_from, t_to):
    if os.path.exists(dst): return
    with open(src, newline='') as f, open(dst, 'w', newline='') as g:
        r = csv.reader(f); w = csv.writer(g); head = next(r); w.writerow(head); it = head.index('datetime')
        for row in r:
            t = row[it]
            if (t_from and t < t_from) or (t_to and t > t_to): continue
            w.writerow(row)

def key_cs(path, last_t):
    out = collections.Counter()
    for r in csv.DictReader(open(path, newline='', encoding='utf-8')):
        t, k, p = r['t'], r['kind'], r['price']
        if t >= last_t: continue
        if k in ('dotB', 'dotS'): out[(t, k, round(float(p), 6))] += 1
        elif k in ('zoneB', 'zoneS'):
            lo, hi = p.split('-') if p.count('-') == 1 else (p, p)
            out[(t, 'siB' if k == 'zoneB' else 'siS', round(float(lo), 6), round(float(hi), 6))] += 1
        elif k in ('exhT', 'exhB'): out[(t, k)] += 1
    return out

def key_py(path, last_t):
    out = collections.Counter()
    for r in csv.DictReader(open(path, newline='')):
        t, k = r['t'], r['kind']
        if t >= last_t: continue
        if k in ('dotB', 'dotS'): out[(t, k, round(float(r['price']), 6))] += 1
        elif k in ('siB', 'siS'): out[(t, k, round(float(r['price']), 6), round(float(r['price_hi']), 6))] += 1
        else: out[(t, k)] += 1
    return out

bad = 0
for name, src, tick, sym, minutes, t_from, t_to in CASES:
    lv = os.path.join(TMP, name + '.csv'); br = os.path.join(TMP, name + '_bars.csv')
    slice_csv(os.path.join(FP, src), lv, t_from, t_to)
    slice_csv(os.path.join(FP, src.replace('.csv', '_bars.csv')), br, t_from, t_to)
    marks = os.path.join(TMP, name + '_cs_marks.csv')
    work = os.path.join(TMP, 'work_' + name); os.makedirs(work, exist_ok=True)
    cmd = ['dotnet', DLL, 'stophunt', '--levels', lv, '--tick', tick, '--symbol', sym, '--minutes', minutes, '--marks', marks, '--work', work,
           '--out', os.path.join(work, 'sh.csv')]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if res.returncode != 0: print(res.stdout[-2000:], res.stderr[-2000:]); sys.exit(1)
    last_t = max(r['datetime'][:16] for r in csv.DictReader(open(br, newline='')))
    cs = key_cs(marks, last_t); py = key_py(os.path.join(GOLD, 'marks_' + name + '.csv'), last_t)
    only_cs = cs - py; only_py = py - cs
    by = lambda c, pre: sum(v for k, v in c.items() if k[1].startswith(pre))
    print(f'{name}: C# chấm {by(cs, "dot")} vùng {by(cs, "si")} kiệt sức {by(cs, "exh")} | Python chấm {by(py, "dot")} vùng {by(py, "si")} kiệt sức {by(py, "exh")} | chỉ C# {sum(only_cs.values())}, chỉ Python {sum(only_py.values())}')
    for k in sorted(only_cs)[:8]: print('   chỉ C#    ', k)
    for k in sorted(only_py)[:8]: print('   chỉ Python', k)
    bad += sum(only_cs.values()) + sum(only_py.values())
print('PARITY: KHOP HET' if bad == 0 else f'PARITY: LECH {bad}')
sys.exit(1 if bad else 0)
