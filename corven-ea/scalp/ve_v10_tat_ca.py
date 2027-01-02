# -*- coding: utf-8 -*-
"""Trang xem lệnh bản 10 trên TOÀN BỘ dữ liệu 18/06 → 31/12/2026, xếp NGƯỢC: ngày chưa nhận xét (mới nhất trước) lên đầu, lệnh đã nhận xét xuống cuối,
thêm mục "Chuỗi thua" (từ TOI lệnh thua liên tiếp). Luật của bản 10 giữ nguyên.

    python ve_v10_tat_ca.py --dung     # lần đầu: dựng bộ đệm riêng %TEMP%/nq_full (khoảng một phút)
    python ve_v10_tat_ca.py            # -> out/xem_lenh_v10_tat_ca.html

Lệnh lấy thẳng từ ve_v10.build; file này chỉ xếp lại, thêm chuỗi thua và chèn phần giao diện của mục đó vào khuôn lúc ghi (không sửa
ve_sl.template.html vì các trang cũ dùng chung). Chuỗi thua = các lệnh liền nhau theo giờ vào, đều có R sau phí âm.
Giá in trên trang là giá gốc của chart /NQ: trước 15/09 trừ 294, từ 14/12 cộng 274 (xem r32_du_lieu_moi.py)."""
import glob, json, os, sys
os.environ['NQ_BO'] = 'nq_full'
import r32_du_lieu_moi as r32
import numpy as np, pandas as pd
import ve_v7, ve_v8, ve_v10
import r31_ban10 as r31
from trap import data
HERE = r32.HERE
TOI = 4                                                 # chuỗi ngắn nhất được liệt kê
ROLL2 = int(pd.Timestamp(r32.NOI2, tz='UTC').timestamp())
MUC = ('Chưa nhận xét', 'Chuỗi thua', 'Đã nhận xét')
CT = 1


def va():
    """Đưa các hàm dùng chung sang dữ liệu đầy đủ (chỉ trong tiến trình này)."""
    data.split_mask = lambda D, ten: np.ones(D.n, bool)
    goc = ve_v7.gia_trang
    moi = lambda D, j, p: goc(D, j, p + 274.0 if D.t[j] >= ROLL2 else p)
    for M in (ve_v8, ve_v10):
        M.gia_trang = moi


def chuoi(R_p, toi=TOI):
    """[(dòng đầu, dòng cuối), …] của mọi đoạn ≥ toi lệnh liền nhau đều âm."""
    out, a = [], None
    for i, r in enumerate(list(R_p) + [1.0]):
        if r < 0:
            a = i if a is None else a
        elif a is not None:
            if i - a >= toi:
                out.append((a, i - 1))
            a = None
    return out


def nhan_xet_cu(D, T):
    """{dòng của T: nhận xét cũ}, tập phiên đã có nhận xét — đọc mọi file nhan-xet-lenh-*.csv ở gốc repo và bảng đối chiếu của r31."""
    gio = pd.to_datetime(D.t, unit='s') + pd.Timedelta(hours=7)
    k = {(str(gio[i])[:16], 'buy' if s > 0 else 'sell'): x for x, (i, s) in enumerate(zip(T.i_fill.values, T.side.values))}
    cu, ses = {}, set()
    for f in sorted(glob.glob(os.path.join(HERE, '..', '..', 'nhan-xet-lenh-*.csv')), key=lambda f: (('-v' in f), f)):
        X = pd.read_csv(f, encoding='utf-8-sig')
        for w in X.itertuples():
            j = int(np.searchsorted(D.t, int((pd.Timestamp(w.gio_vn) - pd.Timedelta(hours=7)).timestamp())))
            ses.add(int(D.sess[min(j, D.n - 1)]))
            x = k.get((str(w.gio_vn)[:16], w.phia))
            if x is not None:
                cu[x] = ' — '.join(str(v) for v in (w.danh_gia, w.nhan_xet) if isinstance(v, str) and v.strip()) or '(không ghi chữ)'
    for c, (_, x) in zip(r31.DOI_CHIEU, r31.xet(D, T, r31.DOI_CHIEU)):
        ses.add(int(D.sess[r31.nen(D, c[0])]))
        if x >= 0 and x not in cu:
            cu[x] = f'{c[5]}: {c[6]}'
    return {x: s.replace('<', '&lt;') for x, s in cu.items()}, ses


def thu_tu(D, T, cu, ses):
    """Thứ tự hiện trên trang: phiên chưa nhận xét (mới → cũ), lệnh chưa nhận xét ở phiên đã nhận xét (mới → cũ), lệnh đã nhận xét (mới → cũ);
    trong một phiên thì theo giờ vào."""
    s = D.sess[T.i_fill.values]
    return sorted(range(len(T)), key=lambda x: (2 if x in cu else 1 if int(s[x]) in ses else 0, -int(s[x]), x))


def mo_ta(D, T, tr, a, b):
    """Số liệu của khu vực một chuỗi thua: chỉ mô tả, không phải kết luận nguyên nhân."""
    X = T.iloc[a:b + 1]; n = len(X); i0, i1 = int(X.i_fill.min()), int(X.i_exit_p.max())
    nb = int((X.side > 0).sum()); di = D.c[i1] - D.o[i0]; bien = D.h[i0:i1 + 1].max() - D.l[i0:i1 + 1].min()
    nguoc = int((X.big.values < 0).sum()); quet = sum(1 for r in tr[a:b + 1] if r[10]); z = X.zv_id.value_counts()
    nghich = int((X.side.values * di < 0).sum())
    c = [f'{nb} buy, {n - nb} sell', f'{len(z)} zone khác nhau' + (f' (một zone dính {int(z.iloc[0])} lệnh)' if z.iloc[0] > 1 and len(z) > 1 else '') if len(z) > 1 else 'cùng một zone',
         f'giá cả khu vực {"tăng" if di > 0 else "giảm"} {abs(di):.0f} điểm, biên độ {bien:.0f} điểm', f'{nghich}/{n} lệnh ngược hướng giá đi của khu vực',
         f'{nguoc}/{n} lệnh ngược cấu trúc lớn', f'{quet}/{n} lệnh bị quét SL rồi giá mới chạy tới TP', f'SL trung vị {X.s.median():.1f} điểm'.replace('.', ',')]
    return dict(n=n, a=i0, b=i1, ses=len(np.unique(D.sess[X.i_fill.values])), t=' · '.join(c), R=round(float(X.R_p.sum()), 1), nghich=nghich, nguoc=nguoc, quet=quet, zone=len(z))


def xep(D, out, T):
    """Xếp lại dữ liệu trang của ve_v10.build. -> (dữ liệu trang, bảng chuỗi)."""
    assert (np.diff(T.i_fill.values) >= 0).all()
    cu, ses = nhan_xet_cu(D, T); tt = thu_tu(D, T, cu, ses); tr = out['tr']
    ch = chuoi(T.R_p.values)
    C = sorted([dict(mo_ta(D, T, tr, a, b), d0=a, d1=b) for a, b in ch], key=lambda c: (-c['n'], -c['a']))
    thuoc = {x: q for q, c in enumerate(C) for x in range(c['d0'], c['d1'] + 1)}
    for x, r in enumerate(tr):
        r[20] = 2 if x in cu else 0
        if x in cu:
            out['w'].append(cu[x]); r[21] = r[21] + [len(out['w']) - 1]
    gt = dict(out['tabs'][0]['a'])
    chung = [['SL', gt['SL']], ['Giờ tin', gt['Giờ tin']]]
    nc = sum(x not in cu for x in range(len(T)))
    out.update(tr=[tr[x] for x in tt], wl=list(out['wl']) + ['Nhận xét cũ'],
               tabs=[dict(t=MUC[0], a=[['Thứ tự', 'phiên mới nhất trước, trong một phiên thì theo giờ vào; cuối mục là các lệnh chưa nhận xét nằm trong những ngày đã nhận xét']] + chung),
                     dict(t=MUC[1], a=[['Cách tính', f'từ {TOI} lệnh thua liên tiếp trở lên theo giờ vào; các con số chỉ mô tả khu vực, chưa phải nguyên nhân. Lệnh ở đây cũng nằm trong mục 1 hoặc 3']] + chung),
                     dict(t=MUC[2], a=[['Gồm', 'lệnh đã có nhận xét ở các trang trước, chữ cũ nằm ở dòng "Nhận xét cũ"']] + chung)],
               all=chung, chuoi=[{k: c[k] for k in ('n', 'a', 'b', 'ses', 't', 'R')} for c in C], cm=[thuoc.get(x, -1) for x in tt], tu=[x + 1 for x in tt],
               roll2=int(np.searchsorted(D.t, ROLL2)), off2=-274 * 4, title='Bản 10: toàn bộ 18/06 → 31/12/2026, ngày chưa nhận xét trước — NQ',
               key='nq-v10-tat-ca-review', exp='nhan-xet-lenh-v10-tat-ca.csv', png='lenh-v10-tat-ca')
    return out, C, nc


# ---------------------------------------------------------------- giao diện mục chuỗi thua: (chữ gốc trong khuôn, chữ thay)
JS = r'''
// ---- mục chuỗi thua
const CT=1,CH=R.chuoi;let cs=-1,kv=false,rc={};const KC=KEY+'-chuoi';try{rc=JSON.parse(localStorage.getItem(KC)||'{}')}catch(e){}
const gioC=i=>`${dm(TM[i])} ${hm(TM[i])}`,khoaC=c=>String(TM[c.a]);
const trongCh=i=>cs<0?R.cm[i]>=0:R.cm[i]===cs;
CH.forEach((c,q)=>$('cS').add(new Option(`${q+1}. ${c.n} lệnh thua · ${gioC(c.a)} → ${gioC(c.b)}${rc[khoaC(c)]?' ✓':''}`,q)));
function chonC(q){cs=q;$('cS').value=q;apply(-1)}
function veC(){$('ch').hidden=tab!==CT;if(tab!==CT||!list.length)return;const q=R.cm[list[pos]],c=CH[q],k=list.filter(i=>R.cm[i]===q).indexOf(list[pos])+1;
 $('cT').innerHTML=`<b>Chuỗi ${q+1}: ${c.n} lệnh thua</b> (${c.R.toLocaleString('vi-VN')}R) · đang xem lệnh thứ ${k}/${c.n} · ${c.t}`;if(document.activeElement!==$('cN'))$('cN').value=rc[khoaC(c)]||'';$('cN').dataset.q=q}
function datKhung(){if(!kv||tab!==CT||!list.length)return;const c=CH[R.cm[list[pos]]],[,fi,ex]=R.tr[list[pos]];const dai=c.b-c.a>700;if(dai!==tf5)$('tf').click();stDai(dai);const m=tf5?5:1;before=Math.round((fi-c.a)/m)+15;after=Math.max(1,Math.round((c.b-ex)/m)+12);sh=vp=cp=0;vz=cz=1;while(khung()[1]<Math.min(N-1,c.b+12*m)&&after<1500)after++}
let ST0=null;function stDai(v){if(v){if(ST0===null)ST0=showST;if(showST)$('lST').click()}else if(ST0!==null){if(showST!==ST0)$('lST').click();ST0=null}} // khu vực dài: tạm tắt lớp Cấu trúc cho đỡ rối
function batKV(v){if(v===kv)return;kv=v;$('cK').setAttribute('aria-pressed',kv);if(!kv){before=BF0;after=AF0;sh=vp=cp=0;if(tf5)$('tf').click();stDai(false)}}
'''
JS2 = r'''
$('cS').onchange=e=>{chonC(+e.target.value);e.target.blur()};const nhay=d=>{const q=R.cm[list[pos]]??0;chonC((q+d+CH.length)%CH.length)};$('cP').onclick=()=>nhay(-1);$('cX').onclick=()=>nhay(1);
$('cK').onclick=()=>{batKV(!kv);show();$('cK').blur()};$('cN').oninput=()=>{const c=CH[+$('cN').dataset.q],v=$('cN').value.trim();if(v)rc[khoaC(c)]=v;else delete rc[khoaC(c)];try{localStorage.setItem(KC,JSON.stringify(rc))}catch(e){}const o=$('cS').options[+$('cN').dataset.q+1];o.text=o.text.replace(/ ✓$/,'')+(v?' ✓':'')};
addEventListener('keydown',e=>{if(/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)||e.ctrlKey||e.metaKey||e.altKey||tab!==CT)return;const k=e.key.toLowerCase();if(k==='k')$('cK').click();else if(k==='[')nhay(-1);else if(k===']')nhay(1)});
'''
HTML = '''<div class="row" id="ch" hidden><select id="cS" aria-label="Chuỗi thua"><option value="-1">Mọi chuỗi (dài nhất trước)</option></select><button id="cP" title="Phím [">← Chuỗi trước</button><button id="cX" title="Phím ]">Chuỗi sau →</button><button id="cK" aria-pressed="false" title="Phím K">Xem cả khu vực</button><span id="cT" style="flex:1 1 420px;font-size:13px"></span><textarea id="cN" placeholder="Nhận xét cả khu vực này (tự lưu)…" style="flex:1 1 260px;height:34px;resize:vertical"></textarea></div>
'''
THAY = (
    ('</div><div class="row" id="info"></div>', HTML + '</div><div class="row" id="info"></div>'),
    ("// các mục (kịch bản)", JS + "// các mục (kịch bản)"),
    ("n[r[20]]++;if(rev[i+1])d[r[20]]++}", "n[r[20]]++;if(rev[i+1])d[r[20]]++;if(R.cm[i]>=0){n[CT]++;if(rev[i+1])d[CT]++}}"),
    ("sum=a=>a.reduce((x,y)=>x+y,0)", "sum=a=>a.reduce((x,y,q)=>q===CT?x:x+y,0)"),
    ("function setTab(j){tab=j;", "function setTab(j){if(j!==CT)batKV(false);tab=j;"),
    ("drawTabs();apply(last[j])}", "drawTabs();apply(last[j]??(j===CT?-1:undefined))}"),
    ("if(tab>=0&&r[20]!==tab)return;", "if(tab===CT?!trongCh(i):tab>=0&&r[20]!==tab)return;"),
    ("list.push(i)});\n", "list.push(i)});if(tab===CT)list.sort((x,y)=>R.cm[x]-R.cm[y]||R.tu[x]-R.tu[y]);\n"),
    ("if(list[pos]!==truoc){truoc=list[pos];vp=sh=cp=0;", "veC();datKhung();if(list[pos]!==truoc){truoc=list[pos];vp=sh=cp=0;"),
    ("off=r[1]<R.roll?R.off:0,s=r[3]", "off=offN(r[1]),s=r[3]"),
    ("off=fi<R.roll?R.off:0,m=", "off=offN(fi),m="),
    ("const fp=(p,off)", "const offN=i=>i<R.roll?R.off:i>=R.roll2?R.off2:0;\nconst fp=(p,off)"),
    ("before=Math.round(kep(b,12,240));after=Math.round(kep(a,8,130))", "before=Math.round(kep(b,12,1500));after=Math.round(kep(a,8,1500))"),
    ("const go=d=>", JS2 + "const go=d=>"),
    ("'tin_hieu,danh_gia,nhan_xet\\n'", "'tin_hieu,danh_gia,nhan_xet,chuoi_thua\\n'"),
    ("q(rev[i].n||'')].join(',')+'\\n'}dl(", "q(rev[i].n||''),R.cm[i-1]<0?'':R.cm[i-1]+1].join(',')+'\\n'}CH.forEach((c,x)=>{const t=rc[khoaC(c)];if(t)s+=['C'+(x+1),vn(TM[c.a]).slice(0,16).replace('T',' '),'',q('Cả khu vực chuỗi thua'),q(c.n+' lệnh thua'),'',q(t),x+1].join(',')+'\\n'});dl("),
)


def ghi(out, path):
    s = open(os.path.join(HERE, 've_sl.template.html'), encoding='utf-8').read()
    for a, b in THAY:
        assert s.count(a) == 1, f'khuôn đã đổi, không tìm thấy đúng một chỗ: {a}'
        s = s.replace(a, b)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s.replace('/*DATA*/null', json.dumps(out, separators=(',', ':'), ensure_ascii=False)))


def main():
    va(); D = data.load('NQ')
    assert D.meta['cut_from_utc'].startswith('2100') and D.s_date[0] == '2026-06-18' and D.s_date[-1] == '2026-12-31'
    out, T = ve_v10.build(D)
    T.to_pickle(os.path.join(r32.TAM, 'T10.pkl'))
    out, C, nc = xep(D, out, T)
    p = os.path.join(HERE, 'out', 'xem_lenh_v10_tat_ca.html'); ghi(out, p)
    print(f'{len(T)} lệnh ({nc} chưa nhận xét), {len(C)} chuỗi từ {TOI} lệnh thua -> {p} ({os.path.getsize(p) / 1e6:.1f} MB)')
    ng = pd.to_datetime(D.t, unit='s') + pd.Timedelta(hours=7)
    for q, c in enumerate(C):
        print(f'{q + 1:3d}. {c["n"]} lệnh {ng[c["a"]]:%d/%m %H:%M} → {ng[c["b"]]:%d/%m %H:%M} ({c["ses"]} phiên): {c["t"]}')
    return D, out, T, C


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    r32.dung() if '--dung' in sys.argv else main()
