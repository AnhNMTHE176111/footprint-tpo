# -*- coding: utf-8 -*-
"""Vòng 2 — săn luật có hệ thống trên DEV, rồi đóng băng danh sách và chấm trên VALID.

    python an4_search.py GC search     # quét mọi (tín hiệu × 1 hoặc 2 điều kiện bối cảnh) trên DEV, ghi rules_<SYM>.json
    python an4_search.py GC valid      # chấm đúng danh sách đã đóng băng trên VALID (không sửa gì sau khi nhìn)

Mục đích: cho việc "cải thiện" cơ hội công bằng nhất — và thấy rõ luật đẹp trên DEV còn lại gì ngoài mẫu.
"""
import sys, json, itertools
from an_lib import *

PAIRS = [(5, 5), (15, 5), (15, 20), (60, 5), (60, 20), (240, 5)]


def conditions(E):
    """dict tên -> mặt nạ bool. Mọi điều kiện biết được lúc vào lệnh."""
    c = {}
    for m, s in PAIRS:
        k = f'{m}_{s}'
        c[f'xu hướng M{m}/{s} thuận'] = E[f'tr_{k}'] == 1
        c[f'xu hướng M{m}/{s} ngược'] = E[f'tr_{k}'] == -1
        c[f'vừa CHoCH M{m}/{s} thuận'] = E[f'brk_{k}'] == 2
        c[f'vừa BOS M{m}/{s} thuận'] = E[f'brk_{k}'] == 1
        c[f'chạm OB M{m}/{s}'] = E[f'ob_{k}'] == 1
        c[f'chạm OB M{m}/{s} lần đầu'] = (E[f'ob_{k}'] == 1) & (E[f'obtouch_{k}'] <= 1)
    for lv in build_ev.LEVELS:
        if 'sw_' + lv in E:
            c[f'quét rồi lấy lại {lv}'] = E['sw_' + lv] == 1
            c[f'cực trị sát {lv}'] = E['nr_' + lv] == 1
    c['vwz < −1 (ngược về VWAP)'] = E.vwz < -1
    c['vwz < −2'] = E.vwz < -2
    c['vwz > 1 (thuận xa VWAP)'] = E.vwz > 1
    c['|vwz| < 0,5'] = E.vwz.abs() < 0.5
    c['trong VA phiên trước'] = E.pva_pos.abs() < 1
    c['ngoài VA phía thuận'] = E.pva_pos > 1
    c['ngoài VA phía ngược'] = E.pva_pos < -1
    m = E.mod_ny
    c['giờ Á (18–02 NY)'] = (m >= 1080) | (m < 120)
    c['giờ London (02–08 NY)'] = (m >= 120) & (m < 480)
    c['New York sáng (08–12)'] = (m >= 480) & (m < 720)
    c['New York chiều (12–17)'] = (m >= 720) & (m < 1020)
    c['stop < 0,3U'] = E.slU < 0.3
    c['stop 0,3–0,6U'] = (E.slU >= 0.3) & (E.slU < 0.6)
    c['stop > 0,6U'] = E.slU >= 0.6
    c['VA dịch thuận > 0,5U'] = E.vashift > 0.5
    c['VA dịch ngược > 0,5U'] = E.vashift < -0.5
    c['đà 60 phút thuận > 1U'] = E.ret60 > 1
    c['đà 60 phút ngược > 1U'] = E.ret60 < -1
    return {k: np.asarray(v, bool) for k, v in c.items()}


def groups(E):
    g = {f'{k} M{tf}': ((E.kind == k) & (E.tf == tf)).values for (k, tf) in E.groupby(['kind', 'tf']).groups}
    g['mọi tín hiệu'] = np.ones(len(E), bool)
    return g


def quick(E, mask):
    r = E.R2.values[mask]; x = E.x2.values[mask]
    return len(r), (x == 1).mean() if len(r) else np.nan, r.mean() if len(r) else np.nan


def search(sym, min_n):
    E = build_ev.load(sym, 'DEV'); E = E[E.R2.notna() & E.U.notna()].reset_index(drop=True)
    C = conditions(E); G = groups(E)
    rows = []
    for gn, gm in G.items():
        if gm.sum() < min_n:
            continue
        for cn, cm in C.items():
            n, hit, R = quick(E, gm & cm)
            if n >= min_n:
                rows.append(dict(g=gn, c1=cn, c2='', n=n, hit=hit, R=R))
    S1 = pd.DataFrame(rows)
    print(f'{sym} DEV: {len(S1)} luật 1 điều kiện (n ≥ {min_n}); hit trung vị {S1.hit.median():.3f}, cao nhất {S1.hit.max():.3f}; '
          f'R trung vị {S1.R.median():+.3f}, cao nhất {S1.R.max():+.3f}')
    # 2 điều kiện: mở rộng từ 60 luật 1 điều kiện tốt nhất theo R
    rows = []
    for _, r in S1.sort_values('R', ascending=False).head(60).iterrows():
        gm = G[r.g] & C[r.c1]
        for cn, cm in C.items():
            if cn == r.c1:
                continue
            n, hit, R = quick(E, gm & cm)
            if n >= min_n:
                rows.append(dict(g=r.g, c1=r.c1, c2=cn, n=n, hit=hit, R=R))
    S2 = pd.DataFrame(rows)
    S2['key'] = [' | '.join(sorted([a, b])) + ' @ ' + g for a, b, g in zip(S2.c1, S2.c2, S2.g)]
    S2 = S2.drop_duplicates('key').drop(columns='key')
    print(f'{len(S2)} luật 2 điều kiện; hit cao nhất {S2.hit.max():.3f}; R cao nhất {S2.R.max():+.3f}')
    A = pd.concat([S1, S2], ignore_index=True)
    top = pd.concat([A.sort_values('hit', ascending=False).head(10), A.sort_values('R', ascending=False).head(10)]).drop_duplicates()
    show(top, 'Luật đẹp nhất trên DEV (10 theo tỉ lệ chạm đích + 10 theo R trung bình)')
    json.dump(dict(n_tested=int(len(A)), min_n=min_n, rules=top[['g', 'c1', 'c2']].to_dict('records')),
              open(os.path.join(HERE, f'rules_{sym}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return A


def evaluate(sym, split):
    spec = json.load(open(os.path.join(HERE, f'rules_{sym}.json'), encoding='utf-8'))
    out = []
    for sp in ('DEV', split):
        E = build_ev.load(sym, sp); E = E[E.R2.notna() & E.U.notna()].reset_index(drop=True)
        C = conditions(E); G = groups(E)
        for k, r in enumerate(spec['rules']):
            m = G.get(r['g'], np.zeros(len(E), bool)) & C[r['c1']]
            if r['c2']:
                m = m & C[r['c2']]
            d = row(E[m], k)
            out.append(dict(k=k, split=sp, luật=f"{r['g']} + {r['c1']}" + (f" + {r['c2']}" if r['c2'] else ''), n=d['n'],
                            hit=d.get('hit'), R=d.get('R'), lo5=d.get('lo5'), hi95=d.get('hi95'), cHit=d.get('cHit')))
    O = pd.DataFrame(out)
    W = O.pivot(index=['k', 'luật'], columns='split', values=['n', 'hit', 'R']).reset_index()
    W.columns = [a if not b else f'{a}_{b}' for a, b in W.columns]
    show(W[['luật', 'n_DEV', 'hit_DEV', 'R_DEV', f'n_{split}', f'hit_{split}', f'R_{split}']],
         f'{sym}: {len(spec["rules"])} luật đẹp nhất trong {spec["n_tested"]} luật đã thử trên DEV → chấm trên {split}')
    v = O[O.split == split]
    print(f'\nTrung bình có trọng số trên {split}: hit = {np.average(v.hit.fillna(0), weights=v.n):.3f}, R = {np.average(v.R.fillna(0), weights=v.n):+.3f}')
    return O


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sym, mode = sys.argv[1], sys.argv[2]
    if mode == 'search':
        search(sym, 200 if sym == 'GC' else 60)
    else:
        evaluate(sym, mode.upper())
