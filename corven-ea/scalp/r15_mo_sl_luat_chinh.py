# -*- coding: utf-8 -*-
"""Vòng 15 — mổ từng stop-loss của LUẬT CHÍNH (trap + nến xác nhận + phân kỳ CVD).      python r15_mo_sl_luat_chinh.py [DEV|LOCK]

In giải phẫu lệnh thua, bảng bài học theo từng nửa giai đoạn (chỉ để đọc — luật đã đóng băng, không chỉnh theo bảng này), và ghi sổ
từng lệnh ra out/so_trap_luat_chinh_<giai đoạn>.csv. LOCK (giai đoạn kiểm mù) chỉ chạy được sau khi đã chấm bằng r14_kiem_trap.py;
bảng của LOCK chỉ để hiểu vì sao luật không giữ được — mọi ý rút ra từ đó phải kiểm lại trên dữ liệu mới."""
import os, sys
import numpy as np, pandas as pd
import trap, luat_trap
from trap import data
from r1_mo_sl import post_mortem
from r11_mo_sl_trap import lessons, wr
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 80)
HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    split = sys.argv[1] if len(sys.argv) > 1 else 'DEV'
    if split == 'LOCK' and not os.path.exists(os.path.join(HERE, 'out', 'kiem_trap_LOCK.txt')):
        sys.exit('Chưa chấm giai đoạn niêm phong (r14_kiem_trap.py LOCK) thì không mổ lệnh của giai đoạn đó.')
    D = data.load('NQ'); P = trap.prep(D)
    dev = data.split_mask(D, split); ses = np.unique(D.sess[dev]); mid = np.median(ses)
    T = luat_trap.trades(D, luat_trap.signals(D, P, dev), 1)
    h1 = D.sess[T.i_sig.values] <= mid
    res = T.res_p.values; loss = res == 2; win = res == 1
    print(f'===== Luật chính, {split}: {len(T)} lệnh — {win.sum()} thắng, {loss.sum()} thua, {(res == 4).sum()} hết giờ; '
          f'stop-loss trung vị {T.s.median():.1f} điểm (25 % / 75 %: {T.s.quantile(.25):.1f} / {T.s.quantile(.75):.1f})')
    Pm = post_mortem(D, T); held = Pm.held.values; mfeR = (T.mfe / T.s).values
    print('Số nến giữ tới khi chạm stop-loss (0 = ngay nến vào):', pd.Series(np.minimum(held[loss], 10)).value_counts(normalize=True).sort_index().round(3).to_dict())
    print(f'Lệnh thua từng lời ≥ 0,5R: {(mfeR[loss] >= .5).mean():.1%} · ≥ 1R: {(mfeR[loss] >= 1).mean():.1%} · ≥ 1,5R: {(mfeR[loss] >= 1.5).mean():.1%}')
    print('Sau khi chạm stop-loss, trong 15 phút:', Pm.nhan[loss].value_counts(normalize=True).round(3).to_dict())
    over = Pm.adv_after.values[loss]
    print(f'Giá đi quá stop-loss thêm (điểm; trung vị / 25 % / 75 %): {np.percentile(over, [50, 25, 75]).round(1)}; quá chưa tới 3 điểm rồi thôi: {(over < 3).mean():.1%}')
    print('Theo phía:', {k: f'{len(t)} lệnh, thắng {(t.res_p.values == 1).mean():.1%}' for k, t in T.groupby(np.where(T.side.values > 0, 'buy', 'sell'))})
    L = lessons(T, T, h1)
    print(f'\n### Bài học (tỉ lệ thắng kịch bản xấu; nền {wr(T)[0]:.1%}, nửa đầu {wr(T[h1])[0]:.1%}, nửa sau {wr(T[~h1])[0]:.1%}; hoà vốn ~{((1 + .5 / T.s) / 3).mean():.1%})')
    print(L[L.n >= 15].round(3).to_string(index=False))
    t = pd.to_datetime(D.t[T.i_fill.values] + 25200, unit='s')
    off = np.where(D.t[T.i_fill.values] < pd.Timestamp(D.meta['roll_time_utc'], tz='UTC').timestamp(), float(D.meta['ROLL_OFFSET']), 0.0)
    O = pd.DataFrame(dict(gio_vao_vn=t.strftime('%Y-%m-%d %H:%M'), phia=np.where(T.side.values > 0, 'buy', 'sell'), gia_vao=T.fill.values - off,
                          stop_loss=T.fill.values - T.side.values * T.s.values - off, dich=T.fill.values + 2 * T.side.values * T.s.values - off,
                          khoang_sl=T.s.round(2).values, ket_qua=np.where(win, 'thắng', np.where(loss, 'thua', 'hết giờ')),
                          so_nen_giu=held, tung_loi_R=mfeR.round(2), sau_stop=np.where(loss, Pm.nhan.values, ''),
                          rau_trap=T.wick.round(2).values, rau_so_voi_nen_tb=T.wick_rel.round(2).values, thuan_H1=T.tr_60.values > 0,
                          nen_tb_20=T.ar20.round(2).values, sl_so_voi_nen_tb=T.s_rel.round(2).values))
    p = os.path.join(HERE, 'out', f'so_trap_luat_chinh_{split}.csv'); O.to_csv(p, index=False, encoding='utf-8-sig')
    print(f'\nsổ {len(O)} lệnh -> {p}')
