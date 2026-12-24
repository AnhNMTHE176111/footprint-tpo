# Vẽ sơ đồ minh hoạ cách Fabio / Pavlovic đặt SL (giá NQ giả định, chỉ để minh hoạ cơ chế)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import sys, os
OUT = sys.argv[1]
plt.rcParams['font.family'] = 'Arial'
plt.rcParams['text.parse_math'] = False
BG = '#16181d'; GRID = '#2a2d35'; TXT = '#e8e8e8'
UP = '#26a69a'; DN = '#ef5350'
BUY = '#7CFC00'; SELL = '#ff2a2a'
ENTRY = '#4fc3f7'; SLC = '#ff5252'; TPC = '#66bb6a'

def fig(title, sub, ylim, n):
    f, ax = plt.subplots(figsize=(13, 7.2), dpi=110)
    f.patch.set_facecolor(BG); ax.set_facecolor(BG)
    ax.set_xlim(-0.8, n + 5.5); ax.set_ylim(*ylim)
    ax.yaxis.tick_right(); ax.tick_params(colors='#9aa0a6', labelsize=10)
    for s in ax.spines.values(): s.set_color(GRID)
    ax.set_xticks([]); ax.grid(axis='y', color=GRID, lw=0.6)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f'{v:,.0f}'.replace(',', '.')))
    f.suptitle(title, color=TXT, fontsize=17, fontweight='bold', x=0.04, ha='left', y=0.975)
    ax.set_title(sub, color='#b0b6be', fontsize=11.5, loc='left', pad=8)
    return f, ax

def candles(ax, cs, x0=0, w=0.6):
    for i, (o, h, l, c) in enumerate(cs):
        x = x0 + i; col = UP if c >= o else DN
        ax.plot([x, x], [l, h], color=col, lw=1.4, zorder=2)
        ax.add_patch(Rectangle((x - w/2, min(o, c)), w, max(abs(c - o), 0.4), color=col, zorder=3))

def bubble(ax, x, y, s, col, lab=None):
    ax.scatter([x], [y], s=s, color=col, alpha=0.55, edgecolors=col, linewidths=1.5, zorder=4)
    if lab: ax.text(x, y, lab, color='white', fontsize=9, ha='center', va='center', fontweight='bold', zorder=5)

def hline(ax, y, x0, x1, col, lab, ls='-', lw=2, side='right', fs=11):
    ax.plot([x0, x1], [y, y], color=col, lw=lw, ls=ls, zorder=6)
    ax.text(x1 + 0.15, y, lab, color=col, fontsize=fs, va='center', ha='left', fontweight='bold', zorder=7,
            bbox=dict(boxstyle='round,pad=0.25', fc=BG, ec=col, lw=1))

def zone(ax, y0, y1, x0, x1, col, lab, lx=None):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color=col, alpha=0.16, zorder=1))
    ax.text((lx if lx is not None else x0 + 0.1), y1 - (y1 - y0) * 0.1, lab, color=col, fontsize=10, va='top', fontweight='bold', zorder=2)

def dist(ax, x, y0, y1, lab, col='#ffd54f'):
    ax.annotate('', xy=(x, y1), xytext=(x, y0), arrowprops=dict(arrowstyle='<->', color=col, lw=1.6), zorder=8)
    ax.text(x + 0.15, (y0 + y1) / 2, lab, color=col, fontsize=10.5, va='center', fontweight='bold', zorder=8)

def note(ax, x, y, s, col=TXT, fs=10.5, ha='left'):
    ax.text(x, y, s, color=col, fontsize=fs, ha=ha, va='center', zorder=9,
            bbox=dict(boxstyle='round,pad=0.35', fc='#22252c', ec='#3a3f48', lw=1))

def arrow(ax, x0, y0, x1, y1, col='#cfd8dc'):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle='-|>', mutation_scale=14, color=col, lw=1.3, zorder=9))

def save(f, name):
    f.text(0.04, 0.015, 'Sơ đồ minh hoạ, giá giả định — số đo thật xem các ảnh chụp video', color='#6b7280', fontsize=9)
    f.savefig(os.path.join(OUT, name), facecolor=BG, bbox_inches='tight'); plt.close(f)

# ---------- 1. SL sát nến entry vs SL sau cụm lệnh lớn ----------
f, ax = fig('1. SL không đặt sát nến vào lệnh, mà đặt sau cụm lệnh lớn',
            'Long ở đáy: phe bán đánh mạnh (bong bóng đỏ) nhưng giá không xuống thêm = bị hấp thụ', (25600, 25690), 14)
cs = [(25670,25674,25660,25662),(25662,25664,25648,25650),(25650,25653,25636,25640),(25640,25643,25622,25628),
      (25628,25634,25614,25630),(25630,25640,25626,25638),(25638,25647,25633,25645),(25645,25651,25629,25634),
      (25634,25658,25632,25655),(25655,25666,25651,25663),(25663,25676,25660,25673)]
candles(ax, cs)
bubble(ax, 4, 25618, 2600, SELL, '320'); bubble(ax, 3, 25624, 900, SELL, '140')
bubble(ax, 7, 25631, 700, SELL, '110')
hline(ax, 25645, 6, 14, ENTRY, 'Vào lệnh 25.645')
hline(ax, 25631, 6, 14, '#9e9e9e', 'SL sát nến vào lệnh 25.631 — bị quét', ls='--', lw=1.6)
hline(ax, 25611, 4, 14, SLC, 'SL thật: dưới cụm bán 320 — 25.611')
dist(ax, 13.2, 25645, 25611, '34 điểm')
arrow(ax, 8.5, 25606, 7.15, 25629.5); note(ax, 7.9, 25603.5, 'Nến ngay sau khi vào lệnh thò râu xuống 25.629, quét SL sát (25.631),\nrồi giá đi lên đúng hướng. SL dưới cụm 320 thì vẫn sống.', fs=10)
note(ax, -0.5, 25684, 'Câu hỏi khi đặt SL: "Nếu giá về tới đâu thì ý tưởng sai?"\n→ Ý tưởng là phe bán 320 hợp đồng bị hấp thụ. Giá thủng chỗ đó = họ thắng = mình sai.', fs=11)
save(f, 'sl01_sat-nen-vs-sau-cum-lenh.png')

# ---------- 2. Short ở đỉnh: phe mua bị chặn, SL dưới đỉnh 1-2 tick ----------
f, ax = fig('2. Short khi phe mua bị chặn ở vùng bán — SL trên vùng, dưới đỉnh 1–2 tick',
            'Cách Fabio: không đặt SL trên đỉnh, vì vượt đỉnh là chỗ đông lệnh chờ → giá vọt, trượt thêm vài tick', (25600, 25690), 13)
cs = [(25615,25624,25612,25622),(25622,25632,25620,25630),(25630,25641,25628,25639),(25639,25650,25636,25648),
      (25648,25667,25646,25653),(25653,25664,25645,25647),(25647,25650,25636,25638),(25638,25641,25626,25629),
      (25629,25632,25616,25619),(25619,25622,25608,25611)]
candles(ax, cs)
zone(ax, 25655, 25663, 2.5, 13, '#ffb74d', 'Vùng bán (VAH / delta level phe bán)', lx=6.2)
bubble(ax, 4, 25664, 2300, BUY, '410'); bubble(ax, 5, 25661, 900, BUY, '150')
bubble(ax, 5, 25649, 1100, SELL, '190')
hline(ax, 25647, 5.4, 13, ENTRY, 'Vào short 25.647 (nến 6 đóng dưới cụm bán)')
hline(ax, 25666.5, 4.2, 13, SLC, 'SL 25.666,5 — dưới đỉnh 25.667 hai tick')
hline(ax, 25668, 4.2, 9.5, '#9e9e9e', 'SL trên đỉnh: dễ trượt', ls='--', lw=1.4, fs=9.5)
dist(ax, 12.3, 25647, 25666.5, '19,5 điểm')
hline(ax, 25611, 8, 13, TPC, 'Mục tiêu: chỗ phe mua từng kiểm soát', lw=1.6)
note(ax, -0.5, 25682, 'Nến 5: bong bóng mua 410 đâm vào vùng bán nhưng nến đóng lại thấp → phe mua bị chặn.\nNến 6: phe bán ra tay trong thân nến, đóng dưới cụm bán → vào lệnh.', fs=11)
save(f, 'sl02_short-dinh-sl-duoi-dinh-1-2-tick.png')

# ---------- 3. Vào sớm vs chờ xác nhận: SL cùng chỗ ----------
f, ax = fig('3. Vào sớm hay chờ xác nhận: SL vẫn ở cùng một chỗ, chỉ khác độ dài',
            'Bootcamp ngày 2 (09:12): "muốn rủi ro nhiều hơn thì vào đây, SL ở đây; muốn mạnh tay thì vào ngay absorption"', (25600, 25690), 13)
cs = [(25680,25683,25670,25672),(25672,25674,25660,25662),(25662,25664,25648,25650),(25650,25652,25634,25638),
      (25638,25642,25624,25640),(25640,25652,25638,25650),(25650,25662,25647,25660),(25660,25671,25657,25669),
      (25669,25680,25666,25678)]
candles(ax, cs)
bubble(ax, 4, 25627, 2200, SELL, '280')
bubble(ax, 5, 25645, 1000, BUY, '170')
hline(ax, 25640, 4.3, 13, ENTRY, 'Vào sớm 25.640 (nến absorption đóng)')
hline(ax, 25650, 5.3, 13, '#ba68c8', 'Vào muộn 25.650 (nến sau có phe mua thắng)')
hline(ax, 25620, 3.6, 13, SLC, 'SL chung 25.620 — dưới cụm bán 280')
dist(ax, 10.2, 25640, 25620, '20 điểm'); dist(ax, 11.6, 25650, 25620, '30 điểm', col='#ba68c8')
note(ax, -0.5, 25607, 'Vào muộn chắc hơn (đã thấy phe mua thắng) nhưng SL dài hơn 10 điểm → cùng số tiền rủi ro thì phải giảm số hợp đồng.', fs=10.5)
save(f, 'sl03_vao-som-vs-cho-xac-nhan.png')

# ---------- 4. Failed auction khi phá vùng cân bằng: SL ngoài râu ----------
f, ax = fig('4. Phá vùng thất bại (failed auction) — SL ngoài râu nến',
            'Bootcamp ngày 6: phe mua cố kéo vượt rồi đóng lại vào trong → phe bán thụ động đã hấp thụ → short, SL trên râu', (25600, 25690), 14)
cs = [(25640,25648,25636,25645),(25645,25652,25640,25643),(25643,25650,25632,25636),(25636,25646,25633,25644),
      (25644,25653,25640,25651),(25651,25668,25649,25652),(25652,25655,25641,25643),(25643,25645,25630,25633),
      (25633,25636,25620,25623),(25623,25626,25612,25615)]
candles(ax, cs)
zone(ax, 25630, 25656, -0.5, 14, '#90a4ae', 'Vùng giá trị (VA)')
ax.plot([-0.5, 14], [25656, 25656], color='#ffb74d', lw=1.2, ls=':'); ax.text(-0.4, 25657.5, 'VAH 25.656', color='#ffb74d', fontsize=10)
bubble(ax, 5, 25664, 1800, BUY, '260')
hline(ax, 25643, 6.4, 14, ENTRY, 'Vào short 25.643')
hline(ax, 25670, 5, 14, SLC, 'SL 25.670 — ngoài râu (đỉnh 25.668)')
dist(ax, 12.8, 25643, 25670, '27 điểm')
hline(ax, 25631, 8, 14, TPC, 'Mục tiêu VAL / đáy vùng', lw=1.6)
note(ax, -0.5, 25682, 'Nến 6: vọt lên 25.668 có mua 260 nhưng đóng lại 25.652, dưới VAH → mua đuổi bị kẹt.\nSL để ngoài râu vì giá quay lên vượt râu nghĩa là phá vỡ thật.', fs=11)
save(f, 'sl04_failed-auction-sl-ngoai-rau.png')

# ---------- 5. Breakout / bậc thang: SL dưới bong bóng big trade mua ----------
f, ax = fig('5. Theo đà sau phá vỡ (bậc thang / reload) — SL dưới cụm big trade mua',
            'Pavlovic: "SL có thể đặt dưới đám big trade mua này, nếu họ thất bại thì cho tôi ra" (live 25/11, 0:33:00)', (25600, 25700), 14)
cs = [(25615,25622,25610,25619),(25619,25626,25614,25617),(25617,25624,25612,25622),(25622,25645,25620,25643),
      (25643,25652,25640,25649),(25649,25651,25638,25641),(25641,25644,25634,25642),(25642,25655,25640,25653),
      (25653,25668,25651,25666),(25666,25682,25664,25680)]
candles(ax, cs)
bubble(ax, 3, 25635, 2100, BUY, '300')
ax.plot([3, 14], [25635, 25635], color=BUY, lw=1, ls=':'); ax.text(9.5, 25632, 'mức big trade mua 25.635', color=BUY, fontsize=9.5)
bubble(ax, 6, 25637, 700, SELL, '90')
hline(ax, 25642, 6.4, 14, ENTRY, 'Vào long 25.642 (giá quay về chạm mức mua rồi bật)')
hline(ax, 25630, 3, 14, SLC, 'SL 25.630 — dưới bong bóng mua 300')
dist(ax, 12.8, 25642, 25630, '12 điểm')
note(ax, -0.5, 25690, 'Nến 4 phá lên có big trade mua 300. Giá quay về test lại mức đó, phe bán 90 không đẩy xuống được.\nPhe mua 300 còn giữ thì long đúng; thủng dưới họ = họ thua = ra.', fs=11)
save(f, 'sl05_breakout-sl-duoi-big-trade-mua.png')

# ---------- 6. Fabio vào từng phần + dời SL ----------
f, ax = fig('6. Cách Fabio quản lý SL: vào từng phần, giữ tổng rủi ro ~2.000 $, rồi dời SL',
            'Words of Rizdom live: "tôi chia nhỏ để luôn biết mình rủi ro bao nhiêu… để rủi ro luôn là 2.000"', (25590, 25700), 16)
cs = [(25640,25643,25626,25630),(25630,25633,25618,25628),(25628,25638,25626,25636),(25636,25640,25629,25638),
      (25638,25648,25636,25646),(25646,25650,25639,25648),(25648,25660,25646,25658),(25658,25668,25654,25666),
      (25666,25674,25660,25662),(25662,25676,25660,25674),(25674,25686,25671,25684)]
candles(ax, cs)
bubble(ax, 1, 25621, 1800, SELL, '250')
for x, y, lab in ((2, 25634, '+4 @25.634'), (3.6, 25637, '+4 @25.637'), (5, 25644, '+2 @25.644')):
    ax.scatter([x+0.45], [y], marker='<', s=140, color=ENTRY, zorder=8); ax.text(x+0.62, y, lab, color=ENTRY, fontsize=9.5, ha='left', va='center', fontweight='bold', bbox=dict(boxstyle='round,pad=0.15', fc=BG, ec='none'))
ax.plot([1.6, 6.3], [25625, 25625], color=SLC, lw=2.2); ax.text(1.6, 25621.5, 'SL ban đầu 25.625 (dưới cụm bán 250) · 10 hợp đồng · TB 25.637,2 → 12,2 điểm × 10 × 20 $ ≈ 2.440 $', color=SLC, fontsize=10, fontweight='bold')
ax.plot([6.3, 8.2], [25637, 25637], color='#ffd54f', lw=2.2); ax.text(6.4, 25633.5, '(2) về hoà vốn', color='#ffd54f', fontsize=10, fontweight='bold')
ax.plot([8.2, 10.4], [25659, 25659], color=TPC, lw=2.2); ax.text(7.7, 25655.5, '(3) kéo theo chỗ phe mua ra tay lần cuối', color=TPC, fontsize=10, fontweight='bold')
ax.plot([10.4, 12], [25669, 25669], color=TPC, lw=2.2)
note(ax, 9.3, 25603, '(1) SL đặt một lần cho cả vị thế.\nMỗi lần thêm hợp đồng phải tính lại\nđể tổng lỗ nếu chạm SL vẫn ~2.000 $.', fs=10)
note(ax, -0.5, 25693, 'Số trong video: rủi ro cả vị thế 800–3.150 $; sau khi dồn đủ 8–10 hợp đồng, SL còn cách giá TB 10–13 điểm.', fs=10.5)
save(f, 'sl06_fabio-vao-tung-phan-doi-sl.png')
print('ok')
