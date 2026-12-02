"""Ghép SPEC.md = spec_tpl.md + bảng của r8_tables.py. Dấu <<T:tiền tố>> được thay bằng bảng có tiêu đề bắt đầu bằng tiền tố đó."""
import re, subprocess, sys
out = subprocess.run([sys.executable, 'r8_tables.py'], capture_output=True, encoding='utf-8').stdout
tabs = {}; cur = None
for ln in out.splitlines():
    if ln.startswith('**'): cur = ln.strip('*').split('**')[0]; tabs[cur] = ['**' + cur + '**' + ln.split('**')[2] if ln.count('**') >= 2 else ln, '']
    elif ln.startswith('|') and cur: tabs[cur].append(ln)
def rep(m):
    hit = [k for k in tabs if k.startswith(m.group(1))]
    assert len(hit) == 1, (m.group(1), hit)
    return '\n'.join(tabs[hit[0]])
s = re.sub(r'<<T:(.+?)>>', rep, open('spec_tpl.md', encoding='utf-8').read())
s = s.replace('chi hinh dang', 'Chỉ hình dạng nến').replace('hinh dang + footprint', 'Hình dạng + footprint').replace('chi footprint', 'Chỉ footprint') \
     .replace('tat ca (hinh dang + boi canh + footprint)', 'Hình dạng + bối cảnh + footprint').replace('moi luoi', '8+4+2+1 gộp')
open('SPEC.md', 'w', encoding='utf-8', newline='\n').write(s); print(len(s), 'ky tu,', s.count('\n'), 'dong')
