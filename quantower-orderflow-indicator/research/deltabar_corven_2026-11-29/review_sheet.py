"""Tờ ảnh soát bằng mắt cho các khe: mỗi ô = 1 nến phóng 10 lần (nến cần soát nằm giữa ô, có vạch tím trên đỉnh ô);
hai vạch tím bên trái = hai mép khe (giá mở thật và giá đóng nến trước).
Dùng: python review_sheet.py GC "red,red?,unknown" [tag]  -> dbg/review_GC[tag]_*.png"""
import sys, pandas as pd
from PIL import Image, ImageDraw
from green_scan import FR
def make(sym, labels, per=26, z=10, tag=''):
    R = pd.read_csv('gap_samples.csv', parse_dates=['t_utc']); R = R[(R.sym == sym) & R.label.isin(labels)]
    hw, hh = 13, 24; cw, ch = 2 * hw * z, 2 * hh * z
    for pg in range(0, len(R), per):
        S = R.iloc[pg:pg + per]; c = Image.new('RGB', (13 * (cw + 6), 2 * (ch + 34)), 'white'); d = ImageDraw.Draw(c)
        for k, (i, r) in enumerate(S.iterrows()):
            ym = int((r.y0 + r.y1) / 2); box = (r.x - hw, ym - hh, r.x + hw, ym + hh)
            im = Image.open(FR + r.frame + '.jpg').convert('RGB').crop(box).resize((cw, ch), Image.NEAREST); dd = ImageDraw.Draw(im)
            for y in (r.y0, r.y1): dd.line((0, (y - box[1]) * z, 60, (y - box[1]) * z), fill=(255, 0, 255), width=2)
            dd.line((hw * z + 5, 0, hw * z + 5, 14), fill=(255, 0, 255), width=3)
            ox, oy = (k % 13) * (cw + 6), (k // 13) * (ch + 34); c.paste(im, (ox, oy))
            d.text((ox + 2, oy + ch + 2), '#%d %s %s %s\n%s d%+d v%d' % (i, r.frame, r.t_utc.strftime('%d %H:%M'), r['dir'], r.label, r.delta, r.vol), fill=(0, 0, 0))
        c.save('dbg/review_%s%s_%d.png' % (sym, tag, pg // per))
if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2].split(','), tag=sys.argv[3] if len(sys.argv) > 3 else '')
