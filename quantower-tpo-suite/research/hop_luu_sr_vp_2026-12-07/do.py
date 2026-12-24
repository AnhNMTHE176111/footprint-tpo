#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""do.py — đo HÌNH HỌC lớp "Vùng hợp lưu" trên NQZ26 (số vùng, bề rộng, chồng lấp, độ chọn lọc). Không đo phản ứng giá.
Chạy: python do.py [so|pa|nn|all] [bước]
  so : phương án chốt — số vùng hợp lưu / hộp HVN chờ mỗi thời điểm, bề rộng, khe giữa hai vùng kề, nhãn, độ ổn định
  pa : so các phương án nguồn VP / NMin / HlSep
  nn : số cụm điểm quay đầu thật so với khi rải ngẫu nhiên cùng số điểm trong cùng biên độ (độ chọn lọc của "n lần")
Mỗi thời điểm dựng lại đúng cửa sổ chuẩn (canonical_start) như indicator. Cần bộ đệm của prep.py (HL_CACHE)."""
import os, sys, pickle, tempfile
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import hl_ref as H

CACHE = os.environ.get('HL_CACHE', os.path.join(tempfile.gettempdir(), 'hl_nq_cache.pkl'))
TICK = 0.25
PA = [('CHỐT: 3 tuần đã đóng + hôm qua, NMin 4, hộp chờ = Lon và Noi + rời ≥ 2 U', {}),
      ('HVN ngày của 5 phiên', dict(HlDayHvn=5)),
      ('HVN ngày của mọi phiên trong cửa sổ', dict(HlDayHvn=99)),
      ('không lấy HVN ngày', dict(HlDayHvn=0)),
      ('chỉ 2 tuần đã đóng', dict(HlWeeks=2)),
      ('NMin 3', dict(NMin=3)), ('NMin 5', dict(NMin=5)), ('NMin 6', dict(NMin=6)),
      ('HlSep 0 (chỉ bỏ vùng chồng hẳn)', dict(HlSep=0.0)),
      ('hộp chờ: đạt Lon HOẶC Noi là đủ', dict(HlFreshBoth=0)), ('hộp chờ: rời đi ≥ 1 U', dict(HlAway=1.0)), ('hộp chờ: rời đi ≥ 3 U', dict(HlAway=3.0)),
      # 2026-12-24 — lớp gần (SPEC §0c)
      ('KHÔNG có lớp gần (bản 15/12)', dict(HlNearMin=0)), ('lớp gần ≥ 3 lần', dict(HlNearMin=3)), ('lớp gần không dùng delta level', dict(DltMult=1e9)),
      ('lớp gần lấy 3 phiên', dict(HlNearDays=3))]


class Ctx:
    def __init__(self, step=1):
        d = pickle.load(open(CACHE, 'rb'))
        self.m = d['m30']; self.T = self.m['t']; self.lv = d['lv']
        self.ptr = np.searchsorted(self.lv[0], np.arange(len(self.T) + 1))
        first = int(np.searchsorted(self.T, self.T[0] + (H.P['HistoryDays'] + 7) * 86400))   # đủ cửa sổ + 1 tuần
        self.lasts = list(range(first, len(self.T), step))
        self.ck = {}

    def series(self, last):
        st = H.canonical_start(self.T[:last + 1]); a, b = self.ptr[st], self.ptr[last + 1]
        m = self.m; li, lt, lw, ld = self.lv
        return H.Series(self.T[st:last + 1], m['o'][st:last + 1], m['h'][st:last + 1], m['l'][st:last + 1], m['c'][st:last + 1],
                        li[a:b] - st, lt[a:b], lw[a:b], TICK, 2, lv_dlt=ld[a:b])


def run(C, variants):
    R = {k: dict(nz=[], nnear=[], n4=[], ns=[], nr=[], w=[], wu=[], ncl=[], nhit=[], cov=[], ncomp=[], nph=[], nlan=[], gap=[], same=0, tot=0, prev=None, share=[], u=[], nf=[], f4=[], fl1=[], fw=[], fwu=[], fk=[], nall=[], nband=[], ndep=[0, 0])
         for k, _ in variants}
    for last in C.lasts:
        S = C.series(last); piv = H.pivots(S)
        j = S.n - 2; d = int(S.day_of[j + 1]); now = float(S.c[-1])
        for name, ov in variants:
            p = dict(H.P, **ov); r = R[name]
            lv = H.day_levels(S, d, p, C.ck.setdefault((p['HlDayHvn'], p['HlWeeks'], p['DltMult']), {}))
            st = H.structure(S, p, j, piv, lv, keep_all=True); u = st['u']
            if not np.isfinite(u): continue
            r['u'].append(u); r['ncl'].append(len(st['clusters'])); r['nhit'].append(sum(1 for c in st['clusters'] if c['names']))
            lo_w, hi_w = S.l.min(), S.h.max()
            cov, end = 0.0, -1e18                       # phần biên độ cửa sổ nằm trong (thành phần VP ± Tol × U)
            for x, y in sorted((max(lo_w, L['lo'] - p['Tol'] * u), min(hi_w, L['hi'] + p['Tol'] * u)) for L in lv[0] if not L.get('near')):
                if y <= x: continue
                if x > end: cov += y - x; end = y
                elif y > end: cov += y - end; end = y
            r['cov'].append(cov / (hi_w - lo_w))
            st['clusters'] = [c for c in st['clusters'] if c['band']]      # 2026-12-15: vùng 30 ngày bắt buộc có HVN (trước đây: có thành phần VP bất kỳ)
            za = H.display(S, st, now, p)
            zs = [z for z in za if z['kind'] == 'hl']; fz = [z for z in za if z['kind'] == 'hvn']
            r['nall'].append(len(za)); r['nf'].append(len(fz)); r['f4'].append(sum(1 for z in fz if z['dist'] <= 4 * u)); r['fl1'].append(sum(1 for z in fz if z['state'] == 'lan1'))
            for z in fz: r['fw'].append(z['hi'] - z['lo']); r['fwu'].append((z['hi'] - z['lo']) / u); r['fk'].append(z['names'][0][4])
            bands = [L for L in lv[0] if L['band']]
            r['nband'].append(len(bands)); r['ndep'][0] += sum(1 for L in bands if L['lon'] and L['noi']); r['ndep'][1] += len(bands)
            r['nz'].append(len(zs)); r['nnear'].append(sum(1 for z in zs if z['near'])); r['n4'].append(sum(1 for z in zs if z['dist'] <= 4 * u))
            r['ns'].append(sum(1 for z in zs if z['side'] > 0)); r['nr'].append(sum(1 for z in zs if z['side'] < 0))
            r['share'].append(sum(z['hi'] - z['lo'] for z in zs) / (hi_w - lo_w))
            for z in zs:
                r['w'].append(z['hi'] - z['lo']); r['wu'].append((z['hi'] - z['lo']) / u); r['ncomp'].append(z['ncomp']); r['nlan'].append(z['n'])
                r['nph'].append(len({H.ky_of(x)[1] for x in z['names']}))
            for x, y in zip(za, za[1:]): r['gap'].append((y['lo'] - x['hi']) / u)
            cur = {(z['lo'], z['hi'], z['side'], z['kind']) for z in za}
            if r['prev'] is not None and r['prev'][0] == last - 1: r['tot'] += len(r['prev'][1]); r['same'] += len(r['prev'][1] & cur)
            r['prev'] = (last, cur)
    return R


def show(name, r, full=False):
    nz, n4, w = np.array(r['nz']), np.array(r['n4']), np.array(r['w'])
    print('\n== %s (n = %d thời điểm)' % (name, len(nz)))
    print(' thành phần VP phủ %.0f %% biên độ cửa sổ | cụm S/R ≥ NMin TB %.1f · có VP %.0f %% · bị loại %.0f %%'
          % (np.mean(r['cov']) * 100, np.mean(r['ncl']), np.sum(r['nhit']) / max(1, np.sum(r['ncl'])) * 100, 100 - np.sum(r['nhit']) / max(1, np.sum(r['ncl'])) * 100))
    print(' vùng hợp lưu: TB %.2f · trung vị %d · p90 %d · tối đa %d · 0 vùng %.0f %% | trong 4 U quanh giá: TB %.2f · trung vị %d · tối đa %d · 0 vùng %.0f %%'
          % (nz.mean(), np.median(nz), np.percentile(nz, 90), nz.max(), (nz == 0).mean() * 100, n4.mean(), np.median(n4), n4.max(), (n4 == 0).mean() * 100))
    print(' bề rộng: trung vị %.2f điểm · p25 %.2f · p75 %.2f · tối đa %.2f | tổng bề rộng vùng = %.1f %% biên độ cửa sổ'
          % (np.median(w), np.percentile(w, 25), np.percentile(w, 75), w.max(), np.mean(r['share']) * 100))
    nn_ = np.array(r['nnear'])
    print(' trong đó vùng LỚP GẦN: TB %.2f · trung vị %d · tối đa %d' % (nn_.mean(), np.median(nn_), nn_.max()))
    nf, na = np.array(r['nf']), np.array(r['nall'])
    print(' hộp HVN chờ: TB %.2f · trung vị %d · tối đa %d · có ≥ 1 hộp ở %.0f %% thời điểm · trong 4 U quanh giá TB %.2f | TỔNG vùng vẽ: TB %.2f · trung vị %d · tối đa %d'
          % (nf.mean(), np.median(nf), nf.max(), (nf > 0).mean() * 100, np.mean(r['f4']), na.mean(), np.median(na), na.max()))
    if not full: return
    fk = np.array(r['fk'])
    print(' hộp HVN nguồn mỗi phiên TB %.1f · "đẹp" (Lon và Noi) %.0f %% | hộp chờ: từ profile tuần %.0f %% · từ hôm qua %.0f %% · đang "quay lại lần đầu" TB %.2f'
          % (np.mean(r['nband']), 100 * r['ndep'][0] / max(1, r['ndep'][1]), (fk == 'w').mean() * 100, (fk == 'd').mean() * 100, np.mean(r['fl1'])))
    print(' bề rộng hộp chờ: trung vị %.2f điểm (%.2f U) · p25 %.2f · p75 %.2f · tối đa %.2f'
          % (np.median(r['fw']), np.median(r['fwu']), np.percentile(r['fw'], 25), np.percentile(r['fw'], 75), max(r['fw'])))
    print(' U trung vị %.1f điểm · bề rộng trung vị %.2f U · hỗ trợ TB %.2f · kháng cự TB %.2f' % (np.median(r['u']), np.median(r['wu']), np.mean(r['ns']), np.mean(r['nr'])))
    print(' phân bố số vùng:', {int(k): int((nz == k).sum()) for k in np.unique(nz)})
    g = np.array(r['gap'])
    print(' khe giữa hai vùng kề (cả hai loại): nhỏ nhất %.2f U · p10 %.2f · trung vị %.2f U' % (g.min(), np.percentile(g, 10), np.median(g)))
    nph = np.array(r['nph'])
    print(' mỗi vùng: thành phần TB %.1f · số lần va đập trung vị %d (tối đa %d) · nhãn 1 cụm từ %.0f %% · 2: %.0f %% · 3: %.0f %% · có "+n": %.0f %%'
          % (np.mean(r['ncomp']), np.median(r['nlan']), max(r['nlan']), (nph == 1).mean() * 100, (nph == 2).mean() * 100, (nph == 3).mean() * 100, (nph > 3).mean() * 100))
    print(' ổn định: %.1f %% vùng giữ nguyên biên sang nến M30 kế tiếp (n = %d)' % (r['same'] / max(r['tot'], 1) * 100, r['tot']))


def nn(C, step=8, rep=8):
    rs = np.random.RandomState(7); NM = (3, 4, 5, 6)
    acc = {(t, k): [] for t in 'mo' for k in NM}; info = {'m': [], 'o': []}
    for last in C.lasts[::step]:
        S = C.series(last); j = S.n - 2; d = int(S.day_of[j + 1]); u = float(S.unit_day[d])
        pv = H.pivots(S)
        for tag in 'mo':
            a0 = 0 if tag == 'm' else S.days[max(0, d - 5)][0]
            pr = sorted(q[3] for q in pv if q[1] <= j and q[0] >= a0)
            lo, hi = S.l[a0:].min(), S.h[a0:].max()
            info[tag].append((len(pr), (hi - lo) / u))
            for nm in NM:
                real = sum(1 for g in H.cluster(pr, H.P['WC'] * u) if len(g) >= nm)
                rnd = np.mean([sum(1 for g in H.cluster(np.sort(np.round(rs.uniform(lo, hi, len(pr)) * 4) / 4).tolist(), H.P['WC'] * u) if len(g) >= nm)
                               for _ in range(rep)])
                acc[(tag, nm)].append((real, rnd))
    for tag, ten in (('o', '5 phiên gần nhất (bản cũ)'), ('m', 'cả cửa sổ 30 ngày')):
        print('\n%s: điểm quay đầu TB %.0f · biên độ TB %.1f U' % (ten, np.mean([x[0] for x in info[tag]]), np.mean([x[1] for x in info[tag]])))
        for nm in NM:
            r = np.array(acc[(tag, nm)])
            print('   ≥ %d lần: cụm thật TB %5.1f · rải ngẫu nhiên TB %5.1f · tỉ số %.2f' % (nm, r[:, 0].mean(), r[:, 1].mean(), r[:, 0].mean() / max(r[:, 1].mean(), 1e-9)))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    C = Ctx(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    if what in ('so', 'all'):
        R = run(C, PA[:1]); show(PA[0][0], R[PA[0][0]], True)
    if what in ('pa', 'all'):
        full = C.lasts
        if len(sys.argv) <= 2: C.lasts = full[::4]
        R = run(C, PA); C.lasts = full
        for k, _ in PA: show(k, R[k])
    if what in ('nn', 'all'): nn(C)
