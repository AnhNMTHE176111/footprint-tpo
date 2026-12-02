"""Ghép SPEC.md từ spec_tpl.md + các bảng lấy thẳng từ out_*.csv (không chép tay). Chạy sau t1…t6."""
import numpy as np, pandas as pd
def vn(x, d=1, sign=False):
    if x is None or (isinstance(x, float) and np.isnan(x)): return '–'
    s = f'{x:+.{d}f}' if sign else f'{x:.{d}f}'
    return s.replace('.', ',').replace('-', '−')
def it(x): return f'{int(x):,}'.replace(',', '.')
def md(head, rows): return '\n'.join(['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows])
TF = (1, 5, 15, 30); PRI = {1: 'min', 5: 'min', 15: 'tho', 30: 'tho'}      # khoá cân chính: mịn ở M1/M5, thô ở M15/M30 (ít mẫu)
D1 = pd.read_csv('out_t1_density.csv'); R2 = pd.read_csv('out_t2_main.csv'); M3 = pd.read_csv('out_t3_model.csv'); I3 = pd.read_csv('out_t3_importance.csv')
F4 = pd.read_csv('out_t4_feats.csv'); C5 = pd.read_csv('out_t5_checks.csv'); N6 = pd.read_csv('out_t6_nbase.csv')
RN = {'N20': pd.read_csv('out_t2_main_N20.csv'), 'Nalt': pd.read_csv('out_t2_main_Nalt.csv')}
def q(R, **kw):
    m = np.ones(len(R), bool)
    for k, v in kw.items(): m &= (R[k] == v).values
    g = R[m]; return g.iloc[0] if len(g) else None
def cell(r, tag, star=True):
    if r is None: return '–'
    lo, hi = r['lo_' + tag], r['hi_' + tag]; s = '*' if star and (lo > 0 or hi < 0) else ''
    return f"{vn(r['lech_' + tag], sign=True)}{s} ({vn(lo, sign=True)}; {vn(hi, sign=True)})"
def dn(r, tag): return '–' if r is None else f"{vn(r['dau'])} / {vn(r['nen_' + tag])}"
T = {}
# --- cỡ mẫu ---
rows = []
for m in TF:
    a = q(D1, phut=m, phan='tat ca', phien='ca ngay'); tr = q(R2, phut=m, luat='chuan', phan='train', boi_canh='moi boi canh', nhan='R_X2K20'); ho = q(R2, phut=m, luat='chuan', phan='holdout', boi_canh='moi boi canh', nhan='R_X2K20')
    rows.append([f'M{m}', a.N_nen, it(a.so_nen), a.so_ngay, vn(a.hang_moi_nen), vn(a.atr_tick_tv, 0), it(a.chuan_dau), it(a.v2_dau), f'{it(tr.n)} / {it(ho.n)}', f'{tr.so_ngay} / {ho.so_ngay}', f"{vn(tr.dstop_tick_tv, 0)} / {vn(ho.dstop_tick_tv, 0)}"])
T['SIZE'] = md(['Khung', 'Số nến nền N', 'Số nến', 'Số ngày', 'Hàng / nến', 'atr (tick, trung vị)', 'Dấu chuẩn', 'Dấu v2', 'Dấu chuẩn chấm được: train / holdout', 'Số ngày: train / holdout', 'Khoảng dừng trung vị (tick): train / holdout'], rows)
# --- mật độ ---
rows = []
for m in TF:
    for ses, sn in (('ca ngay', 'cả ngày'), ('gio My', 'giờ Mỹ'), ('ngoai gio My', 'ngoài giờ Mỹ')):
        a = q(D1, phut=m, phan='tat ca', phien=ses); tr = q(D1, phut=m, phan='train', phien=ses); ho = q(D1, phut=m, phan='holdout', phien=ses)
        rows.append([f'M{m}', sn, vn(a.chuan_dau_moi_nen, 3), vn(a.v2_dau_moi_nen, 3), vn(a.chuan_dau_moi_ngay), vn(a.v2_dau_moi_ngay), f'{vn(a.chuan_ti_le_nen_co_dau * 100, 0)}%', f'{vn(tr.chuan_dau_moi_nen, 3)} → {vn(ho.chuan_dau_moi_nen, 3)}', f'{vn(tr.v2_dau_moi_nen, 3)} → {vn(ho.v2_dau_moi_nen, 3)}'])
T['DENS'] = md(['Khung', 'Phiên', 'Chuẩn: dấu / nến', 'v2: dấu / nến', 'Chuẩn: dấu / ngày', 'v2: dấu / ngày', 'Nến có dấu chuẩn', 'Chuẩn: train → holdout', 'v2: train → holdout'], rows)
rows = []
for m in TF:
    a = q(D1, phut=m, phan='tat ca', phien='ca ngay')
    rows.append([f'M{m}', f'{vn(a.rau_du_2_hang * 100, 0)}%', f'{vn(a["3_hang_nho"] * 100, 0)}%', vn(a.chuan_khong_boi_canh, 3), vn(a.chuan_cuoi_da, 3), vn(a.chuan_ung_ho_da, 3), vn(a.v2_khong_boi_canh, 3), vn(a.v2_cuoi_da, 3), vn(a.v2_ung_ho_da, 3)])
T['DENS2'] = md(['Khung', 'Phía nến có râu ≥ 2 hàng', 'Phía nến có 3 hàng sát cực trị đều nhỏ', 'Chuẩn: không bối cảnh', 'cuối đà', 'ủng hộ đà', 'v2: không bối cảnh', 'cuối đà', 'ủng hộ đà'], rows)
# --- bảng chính ---
LAB = [('R_X2K20', 'R (a)'), ('giu20', 'Giữ mức 20 nến'), ('ABC', 'A+B+C'), ('Rt_X2T600', 'R (b) 600 phút'), ('RR2', 'Đi 2 lần khoảng dừng')]
for rule in ('chuan', 'v2'):
    rows = []
    for m in TF:
        for part, pn in (('train', 'train'), ('holdout', 'holdout')):
            r0 = q(R2, phut=m, luat=rule, phan=part, boi_canh='moi boi canh', nhan='R_X2K20'); row = [f'M{m}', pn, it(r0.n)]
            for nm, _ in LAB:
                r = q(R2, phut=m, luat=rule, phan=part, boi_canh='moi boi canh', nhan=nm); row.append(f'{dn(r, PRI[m])} · {cell(r, PRI[m])}')
            rows.append(row)
    T['MAIN_' + rule] = md(['Khung', 'Phần', 'Số dấu'] + [b for _, b in LAB], rows)
rows = []
for m in TF:
    for part in ('train', 'holdout'):
        row = [f'M{m}', part]
        for nm in ('R_X2K20', 'RR2'):
            r = q(R2, phut=m, luat='chuan', phan=part, boi_canh='moi boi canh', nhan=nm); row += [cell(r, 'min'), cell(r, 'tho'), f"{vn(r.lech_mh, sign=True)}{'*' if r.lo_mh > 0 or r.hi_mh < 0 else ''} ({vn(r.lo_mh, sign=True)}; {vn(r.hi_mh, sign=True)})"]
        rows.append(row + [f"{vn(r.co_nen_min * 100, 0)}% / {vn(r.co_nen_tho * 100, 0)}%"])
T['EST'] = md(['Khung', 'Phần', 'R: khoá mịn', 'R: khoá thô', 'R: mô hình', 'RR2: khoá mịn', 'RR2: khoá thô', 'RR2: mô hình', 'Dấu có nền (mịn / thô)'], rows)
# --- theo bối cảnh ---
rows = []
for rule, rn in (('chuan', 'chuẩn'), ('v2', 'v2')):
    for cn, cv in (('khong boi canh', 'không bối cảnh'), ('cuoi da', 'cuối đà'), ('ung ho da', 'ủng hộ đà')):
        for nm, ln in (('R_X2K20', 'R (a)'), ('RR2', 'đi 2 lần khoảng dừng')):
            row = [rn, cv, ln]
            for m in TF:
                a = q(R2, phut=m, luat=rule, phan='train', boi_canh=cn, nhan=nm); b = q(R2, phut=m, luat=rule, phan='holdout', boi_canh=cn, nhan=nm)
                st = lambda r: '–' if r is None else f"{vn(r['lech_tho'], sign=True)}{'*' if r['lo_tho'] > 0 or r['hi_tho'] < 0 else ''} (n {it(r['n'])})"
                row.append(f'{st(a)} / {st(b)}')
            rows.append(row)
T['CTX'] = md(['Luật', 'Bối cảnh', 'Nhãn'] + [f'M{m}: train / holdout' for m in TF], rows)
rows = []
for cn, cv in (('khong boi canh', 'không bối cảnh'), ('cuoi da', 'cuối đà'), ('ung ho da', 'ủng hộ đà')):
    for part in ('train', 'holdout'):
        row = [cv, part]
        for m in TF:
            r = q(R2, phut=m, luat='chuan', phan=part, boi_canh=cn, nhan='R_X2K20'); row.append('–' if r is None else f"{it(r.n)} · {cell(r, 'tho')}")
        rows.append(row)
T['CTXCI'] = md(['Bối cảnh', 'Phần'] + [f'M{m}: số dấu · lệch R (KTC 95%)' for m in TF], rows)
# --- A/B/C/D ---
rows = []
for m in TF:
    for rule, rn in (('chuan', 'chuẩn'), ('v2', 'v2')):
        for part in ('train', 'holdout'):
            g = {nm: q(R2, phut=m, luat=rule, phan=part, boi_canh='moi boi canh', nhan=nm) for nm in ('A', 'B', 'C', 'ABC')}
            rows.append([f'M{m}', rn, part, it(g['A'].n)] + [f"{vn(g[k].dau)}%" for k in ('A', 'B', 'C')] + [f"{vn(100 - g['ABC'].dau)}%", f"{vn(g['ABC'].dau)}%", f"{vn(g['ABC']['nen_' + PRI[m]])}%"])
T['ABCD'] = md(['Khung', 'Luật', 'Phần', 'Số dấu', 'A', 'B', 'C', 'D', 'A+B+C', 'Nền A+B+C'], rows)
# --- so khung bằng thước chung ---
rows = []
for m in TF:
    row = [f'M{m}']
    for nm in ('RR1', 'RR2', 'RR4'):
        r = q(R2, phut=m, luat='chuan', phan='tat ca', boi_canh='moi boi canh', nhan=nm); row.append(f'{dn(r, PRI[m])} · {cell(r, PRI[m])}')
    r2 = q(R2, phut=m, luat='chuan', phan='tat ca', boi_canh='moi boi canh', nhan='RR2'); r4 = q(R2, phut=m, luat='chuan', phan='tat ca', boi_canh='moi boi canh', nhan='RR4'); ru = q(R2, phut=m, luat='chuan', phan='tat ca', boi_canh='moi boi canh', nhan='RR_chua_xong')
    row += [f"{vn(3 * r2.dau / 100 - 1, 2, True)} / {vn(3 * r2['nen_' + PRI[m]] / 100 - 1, 2, True)}", f"{vn(5 * r4.dau / 100 - 1, 2, True)} / {vn(5 * r4['nen_' + PRI[m]] / 100 - 1, 2, True)}", f'{vn(ru.dau)}%', it(r2.n)]
    rows.append(row)
T['RR'] = md(['Khung', 'Đi 1 lần khoảng dừng: dấu / nền · lệch', 'Đi 2 lần', 'Đi 4 lần', 'Kỳ vọng 1:2 (dấu / nền, đơn vị khoảng dừng)', 'Kỳ vọng 1:4', 'Chưa ngã ngũ sau 600 phút', 'Số dấu'], rows)
# --- độ nhạy nhãn ---
rows = []
SL = [('R_X1K20', 'X 1, K 20 nến'), ('R_X2K10', 'X 2, K 10'), ('R_X2K20', 'X 2, K 20 (mặc định)'), ('R_X2K60', 'X 2, K 60'), ('R_X3K20', 'X 3, K 20'), ('Rt_X2T20nen', 'X 2, 20 nến, chấm trên M1'), ('Rt_X2T100', 'X 2, 100 phút'), ('Rt_X2T600', 'X 2, 600 phút'), ('Rt_X1T600', 'X 1, 600 phút'), ('Rt_X3T600', 'X 3, 600 phút'),
      ('DX2', 'đối xứng 2 atr (nền 50%)'), ('giu5', 'giữ mức 5 nến'), ('giu20', 'giữ mức 20 nến'), ('giu60', 'giữ mức 60 nến'), ('giu_T100', 'giữ mức 100 phút'), ('giu_T600', 'giữ mức 600 phút')]
for nm, ln in SL:
    row = [ln]
    for m in TF:
        a = q(R2, phut=m, luat='chuan', phan='train', boi_canh='moi boi canh', nhan=nm); b = q(R2, phut=m, luat='chuan', phan='holdout', boi_canh='moi boi canh', nhan=nm); t = PRI[m]
        st = lambda r: f"{vn(r['lech_' + t], sign=True)}{'*' if r['lo_' + t] > 0 or r['hi_' + t] < 0 else ''}"
        row.append(f"{vn(a.dau, 0)} → {st(a)} / {vn(b.dau, 0)} → {st(b)}")
    rows.append(row)
T['SENS'] = md(['Nhãn'] + [f'M{m}: train / holdout' for m in TF], rows)
# --- kiểm nền theo volume ---
rows = []
for nm, ln in (('giu5', 'Giữ mức 5 nến'), ('giu20', 'Giữ mức 20 nến'), ('giu_T100', 'Giữ mức 100 phút'), ('R_X2K20', 'R (a)'), ('Rt_X2T100', 'R, 100 phút'), ('RR2', 'Đi 2 lần khoảng dừng'), ('DX2', 'Đối xứng 2 atr')):
    for vnm, vl in (('goc', 'nền gốc'), ('+vol', 'nền cùng điều kiện volume'), ('+vol+bd+gio', '+ cùng biên độ nến, cùng phiên')):
        row = [ln, vl]
        for m in TF:
            a = q(C5, phut=m, nhan=nm, phan='train', nen=vnm); b = q(C5, phut=m, nhan=nm, phan='holdout', nen=vnm)
            st = lambda r: f"{vn(r.lech, sign=True)}{'*' if r.lo > 0 or r.hi < 0 else ''}"
            row.append(f'{st(a)} / {st(b)}')
        rows.append(row)
T['VOL'] = md(['Nhãn', 'Nền'] + [f'M{m}: train / holdout' for m in TF], rows)
# --- mô hình ---
SN = [('chi hinh dang', 'Chỉ hình dạng nến'), ('hinh dang + boi canh', '+ bối cảnh'), ('hinh dang + footprint', '+ footprint'), ('tat ca', 'Hình dạng + bối cảnh + footprint'), ('chi footprint', 'Chỉ footprint'),
      ('hinh dang + footprint giau', 'Hình dạng + footprint mở rộng'), ('tat ca + footprint giau', 'Tất cả + footprint mở rộng'), ('chi footprint giau', 'Chỉ footprint mở rộng'), ('chi footprint thuan', 'Chỉ footprint thuần')]
for tgt in ('R2', 'DX2', 'RR2'):
    rows = []
    for k, ln in SN:
        row = [ln]
        for m in TF:
            r = q(M3, phut=m, muc_tieu=tgt, chieu='thuan', nhom=k)
            row.append(vn(r.AUC, 3) + (f' ({vn(r.AUC_lo, 3)}; {vn(r.AUC_hi, 3)})' if k == 'chi hinh dang' or tgt != 'R2' else f' ({vn(r.chenh_lo, 3, True)}; {vn(r.chenh_hi, 3, True)})'))
        rows.append(row)
    T['MODEL_' + tgt] = md(['Đặc trưng đưa vào'] + [f'M{m}' for m in TF], rows)
rows = []
for tgt in ('R2', 'DX2', 'RR2'):
    for k, ln in SN:
        if k not in ('chi hinh dang', 'hinh dang + footprint giau', 'tat ca + footprint giau', 'chi footprint thuan'): continue
        row = [tgt.replace('R2', 'R').replace('RR', 'RR2').replace('DX2', 'đối xứng') if tgt != 'RR2' else 'RR2', ln]
        for m in TF:
            r = q(M3, phut=m, muc_tieu=tgt, chieu='nguoc', nhom=k); row.append(f'{vn(r.AUC, 3)} ({vn(r.AUC_lo, 3)}; {vn(r.AUC_hi, 3)})')
        rows.append(row)
T['MODEL_REV'] = md(['Mục tiêu', 'Đặc trưng'] + [f'M{m}' for m in TF], rows)
rows = []
for m in TF:
    r = q(M3, phut=m, muc_tieu='R2', chieu='thuan', nhom='chi hinh dang'); rows.append([f'M{m}', it(r.n_hoc), it(r.n_cham), r.so_ngay_cham, f'{vn(r.ti_le * 100)}%'])
T['MODEL_N'] = md(['Khung', 'Phía nến để học', 'Phía nến để chấm', 'Số ngày chấm', 'Tỉ lệ R'], rows)
rows = []
for m in TF:
    row = [f'M{m}']
    for tgt, k in (('R2', 'tat ca + footprint giau'), ('R2', 'chi footprint giau'), ('RR2', 'tat ca + footprint giau')):
        g = I3[(I3.phut == m) & (I3.muc_tieu == tgt) & (I3.nhom == k)].sort_values('AUC_giam', ascending=False).head(5)
        row.append(', '.join(f'{a} {vn(b, 3)}' for a, b in g[['dac_trung', 'AUC_giam']].values))
    rows.append(row)
T['IMP'] = md(['Khung', 'R, mô hình tất cả', 'R, mô hình chỉ footprint mở rộng', 'RR2, mô hình tất cả'], rows)
# --- AUC một biến trong dấu ---
FS = ['dstop', 'body', 'rng', 'wick', 'vrel', 'dlt', 'tr5', 'run20', 's0', 'max3', 'sum12', 'op12', 'thin', 'pocpos', 'vq', 'dq', 'vw', 'dw']
for tn in ('ABC', 'RR2'):
    rows = []
    for f in FS:
        row = [f]
        for m in TF:
            a = q(F4, phut=m, luat='chuan', chia=tn, phan='train', dac_trung=f); b = q(F4, phut=m, luat='chuan', chia=tn, phan='holdout', dac_trung=f); row.append(f'{vn(a.AUC, 2)} / {vn(b.AUC, 2)}')
        rows.append(row)
    T['FEAT_' + tn] = md(['Đặc trưng'] + [f'M{m}: train / holdout' for m in TF], rows)
# --- độ nhạy nền N ---
rows = []
for m, Ns in ((15, ((5, 'Nalt'), (8, None), (20, 'N20'))), (30, ((5, None), (10, 'Nalt'), (20, 'N20')))):
    for N, src in Ns:
        R = R2 if src is None else RN[src]; d = q(N6, phut=m, N_nen=N, phien='ca ngay'); us = q(N6, phut=m, N_nen=N, phien='gio My'); ng = q(N6, phut=m, N_nen=N, phien='ngoai gio My')
        row = [f'M{m}', f'{N}' + (' (đang dùng)' if src is None else ''), f'{vn(d.chuan_dau_moi_nen, 3)} ({vn(us.chuan_dau_moi_nen, 2)} / {vn(ng.chuan_dau_moi_nen, 2)})', f'{vn(d.trung_voi_N_dang_dung * 100, 0)}%']
        for nm in ('R_X2K20', 'giu20', 'RR2'):
            a = q(R, phut=m, luat='chuan', phan='train', boi_canh='moi boi canh', nhan=nm); b = q(R, phut=m, luat='chuan', phan='holdout', boi_canh='moi boi canh', nhan=nm)
            st = lambda r: f"{vn(r['lech_tho'], sign=True)}{'*' if r['lo_tho'] > 0 or r['hi_tho'] < 0 else ''}"
            row.append(f'{st(a)} / {st(b)}')
        rows.append(row)
T['NBASE'] = md(['Khung', 'Số nến nền N', 'Dấu chuẩn / nến (giờ Mỹ / ngoài giờ)', 'Trùng với dấu đang dùng', 'Lệch R: train / holdout', 'Lệch giữ mức 20 nến', 'Lệch RR2'], rows)
# --- đếm phép thử ---
def pairs(R, t):
    R = R[R.phan != 'tat ca']; P = R.pivot_table(index=['phut', 'luat', 'boi_canh', 'nhan'], columns='phan', values=['lech_' + t, 'lo_' + t, 'hi_' + t], aggfunc='first').dropna()
    sg = lambda p: (P[('lo_' + t, p)] > 0) | (P[('hi_' + t, p)] < 0); same = np.sign(P[('lech_' + t, 'train')]) == np.sign(P[('lech_' + t, 'holdout')])
    return len(P), int(sg('train').sum()), int(sg('holdout').sum()), int((sg('train') & sg('holdout') & same).sum()), int((sg('train') & sg('holdout') & ~same).sum())
rows = []
for nm, R in (('Bảng chính (nền như indicator)', R2), ('Nền N = 20 (M15, M30)', RN['N20']), ('Nền N = 5 (M15), 10 (M30)', RN['Nalt'])):
    for t, tn in (('tho', 'khoá thô'), ('min', 'khoá mịn')):
        p = pairs(R, t); rows.append([nm, tn, len(R), p[0], p[1], p[2], p[3], p[4]])
T['COUNT'] = md(['Lượt đo', 'Khoá cân', 'Số phép so dấu − nền', 'Số cặp train / holdout', 'KTC loại 0 ở train', 'ở holdout', 'Ở cả hai, cùng chiều', 'Ở cả hai, ngược chiều'], rows)
G8 = pd.read_csv('out_t8_gradient.csv'); rows = []
GV = [('chuan: 3 hang <= 0,35', 'chuẩn: 3 hàng ≤ 0,35'), ('6 hang <= 0,35', '6 hàng ≤ 0,35'), ('9 hang <= 0,35', '9 hàng ≤ 0,35'), ('12 hang <= 0,35', '12 hàng ≤ 0,35'), ('3 hang <= 0,10', '3 hàng ≤ 0,10'),
      ('chuan + rau >= 1/3 nen', 'chuẩn + râu ≥ 1/3 nến'), ('chuan + delta rau nguoc phe', 'chuẩn + delta trong râu ngược phe'), ('chuan + la dinh 20 nen', 'chuẩn + là đỉnh / đáy 20 nến')]
for k, ln in GV:
    row = [ln]
    for m in TF:
        a = q(G8, phut=m, bien_the=k, nhan='R', phan='train'); b = q(G8, phut=m, bien_the=k, nhan='R', phan='holdout')
        st = lambda r: '–' if r is None else f"{vn(r.lech, sign=True)}{'*' if r.lo > 0 or r.hi < 0 else ''} (n {it(r.n)})"
        row.append(f'{st(a)} / {st(b)}')
    rows.append(row)
T['GRAD'] = md(['Biến thể'] + [f'M{m}: train / holdout' for m in TF], rows)
NT = dict(t2=len(R2), n20=len(RN['N20']), nalt=len(RN['Nalt']), t5=len(C5), t3=len(M3), t4=len(F4)); NT['t8'] = len(G8); NT['sosanh'] = NT['t2'] + NT['n20'] + NT['nalt'] + NT['t5'] + NT['t8']; NT['tong'] = NT['sosanh'] + NT['t3'] + NT['t4']
for k, v in NT.items(): T['N_' + k] = it(v)
s = open('spec_tpl.md', encoding='utf-8').read()
for k, v in T.items(): s = s.replace('{{' + k + '}}', v)
import re
left = re.findall(r'\{\{\w+\}\}', s); assert not left, left
open('SPEC.md', 'w', encoding='utf-8').write(s); print('SPEC.md', len(s), 'ky tu;', NT)
if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        for k in sys.argv[1:]: print(k); print(T[k])
