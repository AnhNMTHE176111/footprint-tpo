from common import *
D = pd.read_pickle(os.path.join(CACHE, 'D20.pkl')); L = pickle.load(open(os.path.join(CACHE, 'L20.pkl'), 'rb'))
from prof import value_area
G = 20; days = list(D.index)
def va_of(block):
    lo = min(L[d]['rows'][0] for d in block); hi = max(L[d]['rows'][-1] for d in block)
    v = np.zeros(hi - lo + 1)
    for d in block: v[L[d]['rows'][0] - lo: L[d]['rows'][-1] - lo + 1] += L[d]['v']
    p, a, b = value_area(v); return (lo + a) * G * TICK, (lo + b + 1) * G * TICK
lab = {}; block = [days[0]]; ref = (D.val[days[0]], D.vah[days[0]])
for d in days[1:]:
    val, vah = D.val[d], D.vah[d]; ov = max(0, min(vah, ref[1]) - max(val, ref[0])) / min(vah - val, ref[1] - ref[0])
    if ov >= 0.5: lab[d] = 'Chong'; block.append(d); ref = va_of(block)
    else: lab[d] = 'Tang' if (vah + val) > (ref[0] + ref[1]) else 'Giam'; block = [d]; ref = (val, vah)
s = pd.Series(lab); print('nhan ngay (co gop khoi chong):', s.value_counts().to_dict())
sc = s.map({'Tang': 1, 'Giam': -1, 'Chong': 0})
net = sc.rolling(5, min_periods=5).sum()
lt = np.where(net >= 2, 'Tang', np.where(net <= -2, 'Giam', 'TrungTinh')); lt = pd.Series(lt, index=s.index); lt[net.isna()] = 'ChuaDu'
# bias cho ngay giao dich ke tiep: dung nhan cua ngay d (so voi truoc do) va lt tinh den d
T = pd.DataFrame(dict(ngay=s, net=net, dai=lt))
T['trade_day'] = list(T.index[1:]) + [pd.NaT]
def huong(r):
    if r.dai in ('Tang', 'Giam'): return r.dai
    return r.ngay if r.ngay in ('Tang', 'Giam') else 'CanBang'
T['huong'] = T.apply(huong, axis=1)
T['doi_xung'] = np.where(T.huong == 'CanBang', 'can bang', np.where(T.dai.isin(['Tang', 'Giam']), np.where(T.ngay == T.dai, 'doi xung', np.where(T.ngay == 'Chong', 'dai han + hom qua chong', 'khong doi xung')), 'chi bias ngay'))
print(T.to_string())
print(T.huong.value_counts().to_dict()); print(T.doi_xung.value_counts().to_dict())
T.to_pickle(os.path.join(CACHE, 'bias.pkl'))
