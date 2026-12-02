"""Dùng chung: bảng phía nến (tái dùng sides/labels của exh_value), đặc trưng footprint theo lưới M, luật kiệt sức tổng quát, so với nền + bootstrap theo ngày."""
import os, sys, numpy as np, pandas as pd
import rs_feat                                   # đã thêm đường dẫn exh_value + vap_multiplier
import lib as old, sides, labels

# (M, cách quy đổi, số hàng soi K, râu >= W hàng, neo theo cực trị?)
# a = giữ SỐ HÀNG (3 / 2); b = giữ ĐỘ DÀI THEO TICK (~24 / ~16 tick); neo = 3 dải 8 tick đếm từ chính đỉnh/đáy (không theo lưới tuyệt đối)
VARIANTS = [(8, 'a', 3, 2, False)] + [(M, 'a', 3, 2, False) for M in (6, 4, 3, 2, 1)] + \
           [(6, 'b', 4, 3, False), (4, 'b', 6, 4, False), (3, 'b', 8, 5, False), (2, 'b', 12, 8, False), (1, 'b', 24, 16, False), (8, 'neo', 3, 2, True)]
def vname(v): return f'M{v[0]}{v[1]}'

_d = {}
def load(mins):
    if mins in _d: return _d[mins]
    d = old.get('NQ', mins).reset_index(drop=True)
    d['day'] = (d.t + pd.Timedelta(hours=2)).dt.floor('D')          # ngày giao dịch (phiên mở 22–23h UTC tính sang hôm sau)
    d['wtick'] = np.round(d.wick * d.atr)                           # râu theo tick
    d['hold'] = (d.t >= old.split(d)).values                        # 40% cuối (cùng mốc cắt với nghiên cứu exh_value)
    _d[mins] = d; return d

def fp(d, mins, M, **kw):
    """Đặc trưng footprint lưới M, xếp đúng thứ tự dòng của d (nửa đầu đỉnh s=+1, nửa sau đáy s=-1). S = Ask (đỉnh) / Bid (đáy) của hàng thứ j tính từ cực trị, đã chia rowBase(M)."""
    D = rs_feat.build(mins, M, **kw); n = len(d) // 2
    assert len(D['has']) == n
    two = lambda x: np.r_[x, x]
    rb = two(D['rowBase'])
    S = np.vstack([D['aT'], D['bB']]); OP = np.vstack([D['bT'], D['aB']])
    return dict(M=M, S=S / rb[:, None], OP=OP / rb[:, None], Sraw=S, rb=rb, w=np.r_[D['wT'], D['wB']], nrows=two(D['nrows']),
                vrel=two(D['tot'] / D['volBase']), own=two(D['tot'] / np.maximum(1, D['nrows'])))

def eligible(d, f, W, vol=0.8):
    return d.has.values & np.isfinite(f['rb']) & (f['vrel'] >= vol) & (f['w'] >= W)
def score(f, K): return f['S'][:, :K].max(1)
def topn(el, sc, sc2, n):
    """n phía nến 'sạch' nhất (score nhỏ nhất, hoà thì tổng nhỏ hơn) trong tập đủ điều kiện -> (mark, ngưỡng tương đương)."""
    idx = np.flatnonzero(el); o = np.lexsort((sc2[idx], sc[idx]))[:n]
    m = np.zeros(len(el), bool); m[idx[o]] = True
    return m, (sc[idx[o]].max() if len(o) else np.nan)

DS_EDGES = old.EDGES; WT_EDGES = np.array([1, 4, 8, 12, 16, 24, 32, 48])
def keys(d, ctx):
    kd = np.digitize(d.dstop.values, DS_EDGES); kw = np.digitize(d.wtick.values, WT_EDGES)
    return ctx * 100 + kd, (ctx * 100 + kd) * 10 + kw              # (bối cảnh + dstop), (bối cảnh + dstop + râu theo tick)

def compare(Y, mark, base, key, day, B=1000, seed=0):
    """Y [N, q]. Trả dict: dau (TB trên dấu có nền đối ứng), nen (nền cân theo key), diff, lo, hi (95%, bootstrap lấy lại NGÀY), cover (tỉ lệ dấu có nền)."""
    u = np.flatnonzero(mark | base); ck, ci = np.unique(key[u], return_inverse=True); dk, di = np.unique(day[u], return_inverse=True)
    nd, nc, q = len(dk), len(ck), Y.shape[1]
    mk = mark[u]; y = np.nan_to_num(Y[u].astype(float))
    mc = np.zeros((nd, nc)); bc = np.zeros((nd, nc)); ms = np.zeros((nd, nc, q)); bs = np.zeros((nd, nc, q))
    np.add.at(mc, (di[mk], ci[mk]), 1); np.add.at(bc, (di[~mk], ci[~mk]), 1)
    np.add.at(ms, (di[mk], ci[mk]), y[mk]); np.add.at(bs, (di[~mk], ci[~mk]), y[~mk])
    def calc(MC, BC, MS, BS):
        cov = (BC > 0); w = MC * cov; tot = w.sum(-1)
        dau = (MS * cov[..., None]).sum(-2) / tot[..., None]
        nen = (w[..., None] * BS / np.where(BC > 0, BC, 1)[..., None]).sum(-2) / tot[..., None]
        return dau, nen, tot
    dau, nen, tot = calc(mc.sum(0), bc.sum(0), ms.sum(0), bs.sum(0))
    r = np.random.default_rng(seed); w = r.multinomial(nd, np.ones(nd) / nd, size=B).astype(float)
    with np.errstate(all='ignore'):
        dB, nB, _ = calc(w @ mc, w @ bc, np.einsum('bd,dcq->bcq', w, ms), np.einsum('bd,dcq->bcq', w, bs))
    df = dB - nB; lo, hi = np.nanpercentile(df, [2.5, 97.5], axis=0)
    return dict(dau=dau, nen=nen, diff=dau - nen, lo=lo, hi=hi, cover=tot / max(1, mark.sum()), ndays=nd)

GEO = ['dstop', 'wick', 'rng', 'body']
CTX = ['isHi5', 'isHi10', 'isHi20', 'isHi50', 'gap5', 'gap10', 'gap20', 'gap50', 'run5', 'run10', 'run20', 'run50', 'tr5', 'tr10', 'tr20', 'hour']
def fpfeat(d, f):
    """Bảng đặc trưng footprint theo lưới M (cùng họ với nhóm FP của e2_model, thêm phần soi sâu 24 tick cho lưới mịn). Tên cột có hậu tố _M."""
    M = f['M']; S = f['S']; OP = f['OP']; J = max(6, 24 // M); sfx = f'_{M}'
    X = {}
    for j in range(J): X[f's{j}{sfx}'] = S[:, j]
    Ks = sorted(set([2, 3, 4] + [k for k in (8 // M, 16 // M, 24 // M) if k >= 1 and k * M in (8, 16, 24)]))
    for k in Ks:
        if k <= S.shape[1] and k > 1: X[f'max{k}{sfx}'] = S[:, :k].max(1)
    X[f'sum3{sfx}'] = S[:, :3].sum(1); X[f'op3{sfx}'] = OP[:, :3].sum(1)
    kt = max(3, 24 // M)
    X[f'sum24t{sfx}'] = S[:, :kt].sum(1); X[f'op24t{sfx}'] = OP[:, :kt].sum(1)
    X[f'own3{sfx}'] = f['Sraw'][:, :3].max(1) / f['own']
    X[f'wrows{sfx}'] = f['w']; X[f'nrows{sfx}'] = f['nrows']
    thin = (S[:, :J] <= 0.35); X[f'thin{sfx}'] = np.where(thin.all(1), J, (~thin).argmax(1)) * M          # vùng mỏng liền từ cực trị, tính bằng tick (cắt ở 24+)
    z = (f['Sraw'][:, :J] <= 0); X[f'zero{sfx}'] = np.where(z.all(1), J, (~z).argmax(1)) * M               # số tick liền từ cực trị không có lệnh chủ động của phe đó
    X = pd.DataFrame(X)
    for c in ('vrel', 'dlt', 'dlt3p'): X[c] = d[c].values                                                 # không phụ thuộc lưới
    return X
