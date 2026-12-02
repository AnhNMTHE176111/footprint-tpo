"""Quét tham số luật v2 trên NQ (M1, M5): mật độ, tỉ lệ nhãn A/B/C/D, so nền cùng bối cảnh + cùng dstop; train = 60% đầu, holdout = 40% cuối.
Nhãn (X = 2 atr, K = 20 nến): R = đi ngược >= X atr từ giá đóng trước khi mức bị quét; H = mức không bị quét K nến.
  B = dấu bối cảnh 'wave' và R;  C = dấu bối cảnh 'end' và (R hoặc H);  A = R (còn lại);  D = còn lại."""
import sys, os, numpy as np, pandas as pd, lib, sides, ref_rule_v2 as r2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../vap_multiplier_2026-11-29')); import common
_B = {}


def bars_of(mins):
    if mins not in _B:
        bars, _ = common.load('NQ', mins=mins)
        _B[mins] = [(b['o'], b['h'], b['l'], b['c'], list(zip(b['tk'].tolist(), b['bid'].tolist(), b['ask'].tolist(), b['vol'].tolist()))) for b in bars]
    return _B[mins]


def run_flags(mins, **kw):
    old = {k: getattr(r2, k) for k in kw}
    for k, v in kw.items(): setattr(r2, k, v)
    try: marks, flags = r2.run(bars_of(mins))
    finally:
        for k, v in old.items(): setattr(r2, k, v)
    F = {}
    for name in ('strict', 'loose', 'end', 'wave', 'shown'):
        F[name] = np.r_[[f[True][name] for f in flags], [f[False][name] for f in flags]].astype(bool)   # nửa đầu = đỉnh, nửa sau = đáy (như bảng sides)
    return F


def evaluate(mins, F, X=2, K=20, tag=''):
    d = lib.get('NQ', mins); v = sides.valid(d, K); cut = lib.split(d); te = (d.t >= cut).values
    R = sides.outcome(d, X, K); H = sides.hold(d, K)
    ctx = np.where(F['wave'], 'wave', np.where(F['end'], 'end', 'plain'))
    lab = np.full(len(d), 'D', dtype='<U1'); lab[R] = 'A'; lab[(ctx == 'end') & (R | H)] = 'C'; lab[(ctx == 'wave') & R] = 'B'
    x = d[['dstop']].copy(); x['R'] = R; x['H'] = H
    for l in 'ABCD': x[l] = lab == l
    x['ABC'] = lab != 'D'
    x['k'] = (ctx == 'wave') * 1 + (ctx == 'end') * 2
    geo = (d.has & (d.wrows >= 1)).values
    rows = []
    for part, pm in (('train', ~te), ('holdout', te)):
        nbar = (d.has.values & pm).sum() / 2
        for sname, mk in (('v2', F['shown']), ('hien tai', F['strict'])):
            for cname, cm in (('tat ca', np.ones(len(d), bool)), ('wave', ctx == 'wave'), ('end', ctx == 'end'), ('plain', ctx == 'plain')):
                m = mk & v & pm & cm
                if m.sum() < 20: continue
                r = [tag, mins, part, sname, cname, int(m.sum()), round((mk & pm & cm & d.has.values).sum() / nbar, 4)]
                # nền: phía nến KHÔNG có dấu v2, có râu >= 1 hàng, CÙNG bối cảnh với từng dấu, cân theo dstop
                b = ~F['shown'] & geo & v & pm
                for col in ('A', 'B', 'C', 'D', 'ABC', 'R', 'H'):
                    r += [round(x[col][m].mean(), 3), round(lib.matched(x, m, b, col, cols=('dstop', 'k')), 3)]
                rows.append(r)
    cols = ['bien_the', 'phut', 'phan', 'luat', 'boi_canh', 'n', 'dau_moi_nen']
    for c in ('A', 'B', 'C', 'D', 'ABC', 'R', 'giu'): cols += [c, c + '_nen']
    return pd.DataFrame(rows, columns=cols)


if __name__ == '__main__':
    out = []
    V = {'mac dinh': {}}
    V['khong co dau noi (chi gan boi canh)'] = dict(LOOSE_SMALL=-1.0)
    V['noi luon 3 hang'] = dict(LOOSE_ROWS_HI=0.0, LOOSE_ROWS_MID=0.0)
    for ls, lv, lw in ((0.5, 0.8, 1), (0.35, 0.5, 1), (0.5, 0.5, 1), (0.35, 0.8, 2), (0.25, 0.8, 1)):
        V[f'noi {ls}/{lv}/rau{lw}'] = dict(LOOSE_SMALL=ls, LOOSE_VOL=lv, LOOSE_WICK=lw)
    V['k nguong 12/8'] = dict(LOOSE_ROWS_HI=12.0, LOOSE_ROWS_MID=8.0)
    V['k nguong 8/5'] = dict(LOOSE_ROWS_HI=8.0, LOOSE_ROWS_MID=5.0)
    for ea in (3.0, 6.0): V[f'END_ATR {ea}'] = dict(END_ATR=ea)
    for wb in (15, 60): V[f'WAVE_BARS {wb}'] = dict(WAVE_BARS=wb)
    for ma in (1.0, 3.0): V[f'MOVE_ATR {ma}'] = dict(MOVE_ATR=ma)
    for name, kw in V.items():
        for mins in (1, 5):
            F = run_flags(mins, **kw); e = evaluate(mins, F, tag=name); out.append(e)
            s = e[(e.boi_canh == 'tat ca')]
            print(name, mins, s[['phan', 'luat', 'n', 'dau_moi_nen', 'ABC', 'ABC_nen', 'R', 'R_nen']].to_string(index=False, header=False).replace(chr(10), ' | '), flush=True)
    pd.concat(out).to_csv('out_e5_variants.csv', index=False)
