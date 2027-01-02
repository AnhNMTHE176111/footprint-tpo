# -*- coding: utf-8 -*-
"""Vòng 32 — chạy BẢN 10 (v10.py + bc10.py, KHÔNG sửa luật nào) trên file NQ M1 liền mạch 06/08 → 31/12/2026.

    python r32_du_lieu_moi.py dung     # dựng bộ đệm riêng (một lần, vài phút)
    python r32_du_lieu_moi.py          # chấm, ghi out/ban10_du_lieu_moi.txt

Bộ đệm nằm ở thư mục tạm RIÊNG (%TEMP%/nq_moi) nên không đụng bộ đệm cũ mà các vòng trước và sổ M5 đang dùng.
Thang giá trong bộ đệm = giá NQZ26 như bộ đệm cũ: trước 15/09 cộng 294 (chia hết cho hàng 8 tick), từ 14/12 trừ 274 (273,5 đo được, làm tròn
lên bội của 8 tick để hàng 8 tick của chấm bóng trùng với hàng trên chart gốc).
Đoạn từ 19/10/2026 trước đây để dành; người học cho phép chấm ngày 2027-01-02 ⇒ từ nay KHÔNG còn là dữ liệu mù của bản 10."""
import os, sys, tempfile
GOC_TAM = os.environ.get('NQ_MOI_GOC') or tempfile.gettempdir()
BO = os.environ.get('NQ_BO', 'nq_moi')                     # 'nq_full' = thêm đoạn 18/06 → 05/08 của file cũ (trang ve_v10_tat_ca.py)
TAM = os.path.join(GOC_TAM, BO); os.makedirs(TAM, exist_ok=True)
os.environ.update(NQ_MOI_GOC=GOC_TAM, TEMP=TAM, TMP=TAM, TMPDIR=TAM, VM5_CACHE=os.path.join(TAM, 'vm5_nq')); tempfile.tempdir = TAM
import types, warnings
import numpy as np, pandas as pd
warnings.simplefilter('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FP = os.path.join(ROOT, 'data-export', 'data-footprint')
NGUON = os.path.join(FP, 'fp_NQ_M1_bu_gia_20260806-20261231')
CU = os.path.join(FP, 'fp_NQ_XCME_Time_20260618-20261215_180d')
THO = os.path.join(TAM, 'nq_tho')
NOI1, NOI2 = '2026-09-14 22:00:00', '2026-12-13 23:00:00'
MOC = (('06/08 → 17/08 (đã nhận xét)', '2026-08-06', '2026-08-18'), ('18/08 → 16/10 (đã dùng để đo khi viết luật)', '2026-08-18', '2026-10-19'),
       ('19/10 → 31/12 (chưa từng chấm)', '2026-10-19', '2027-01-01'))


def tho():
    """File nguồn cho prep.py: đưa giá đã bù về giá gốc, riêng đoạn NQH27 trừ 274."""
    for duoi, cot in (('_bars.csv', ['open', 'high', 'low', 'close', 'poc_price']), ('.csv', ['price'])):
        x = pd.read_csv(NGUON + duoi)
        t = x.datetime.values.astype(str)
        tru = np.where(t < NOI1, 567.5, np.where(t < NOI2, 273.5, 274.0))
        for c in cot:
            x[c] = x[c].values - tru
        if BO == 'nq_full':                                  # giá file cũ vốn là giá gốc
            y = pd.concat([k[k.datetime < '2026-08-05 22:00:00'] for k in pd.read_csv(CU + duoi, chunksize=2_000_000)])
            x = pd.concat([y, x.assign(bar_idx=x.bar_idx + y.bar_idx.max() + 1)], ignore_index=True)
        x.to_csv(THO + duoi, index=False)


def dung():
    tho()
    import trap, bong, feat, ve_sl, vung, dung_zone, ctx
    from trap import data
    import prep
    prep.SRC_LV, prep.SRC_BARS, prep.CUT_T = THO + '.csv', THO + '_bars.csv', '2100-01-01 00:00:00'
    prep.build()
    D = data.load('NQ')
    assert D.meta['ROLL_OFFSET'] == 294.0 and data.CACHE_IN['NQ'].startswith(TAM) and vung.ZONE.startswith(TAM)
    ctx.save('NQ', ctx.build(D)); print('xong ctx')
    ve_sl.RAW = THO + '.csv'
    bong.load(D, True); feat.load(D, True); print('xong bong, feat')
    dung_zone.main()


def nap():
    import bc, v10
    from trap import data
    D = data.load('NQ'); P = v10.prep(D); m = np.ones(D.n, bool)
    assert D.meta['cut_from_utc'].startswith('2100')
    return D, P, m, bc.Nguon(D)


def do():
    import v6, v10, trap
    from r1_mo_sl import dedup
    from r27_ban7 import bang
    from r31_ban10 import chuoi_thua
    D, P, m, N = nap()
    T = v10.bang_review(D, P, m, N)[1]
    T.to_pickle(os.path.join(TAM, 'T10.pkl'))
    ng = D.s_date[D.sess[T.i_sig.values]]; sd = D.s_date
    B = lambda a, b: types.SimpleNamespace(D=D, days=int(((sd >= a) & (sd < b)).sum()), mid=np.median(np.flatnonzero((sd >= a) & (sd < b))))
    doan = lambda a, b: T[(ng >= a) & (ng < b)]
    al = ('2026-01-01', '2100-01-01')
    out = [f'BẢN 10 trên NQ M1 {sd[0]} → {sd[-1]}, {D.S} phiên. R:R 1:2, phí {trap.COST} điểm, chỉ lệnh đảo chiều tại zone. Luật giữ nguyên.',
           'TOÀN BỘ:', bang(B(*al), [('bản 10', T), ('một vị thế một lúc', T[dedup(T)]), ('buy', T[T.side > 0]), ('sell', T[T.side < 0])])]
    for ten, a, b in MOC:
        X = doan(a, b)
        if not len(X):
            out.append(f'{ten}: không có lệnh (chưa đủ phiên trước để có zone)'); continue
        out += [f'{ten}:', bang(B(a, b), [('bản 10', X), ('một vị thế một lúc', X[dedup(X)])]), '  chuỗi thua dài nhất %d, lùi sâu nhất %.1fR' % chuoi_thua(X)]
    for th in sorted({x[:7] for x in sd}):
        a, b = th + '-01', th + '-99'; out.append(bang(B(a, b), [(th, doan(a, b))]).split('\n')[-1 if th > min(sd)[:7] else 0:][0] if th > min(sd)[:7] else 'THEO THÁNG:\n' + bang(B(a, b), [(th, doan(a, b))]))
    v = T.R_p.values * 25
    out += ['  toàn bộ: chuỗi thua dài nhất %d, lùi sâu nhất %.1fR' % chuoi_thua(T), f'  10.000 $ với 25 $/lệnh, hết {D.S} phiên: {10000 + v.sum():.0f} $; stop-loss trung vị {T.s.median()} điểm; tổng {T.R_p.sum():+.1f}R']
    s = '\n'.join(out); print(s)
    open(os.path.join(HERE, 'out', 'ban10_du_lieu_moi.txt'), 'w', encoding='utf-8').write(s + '\n')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    dung() if 'dung' in sys.argv else do()
