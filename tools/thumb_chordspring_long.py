# thumb_chordspring_long.py — 回るカノン1時間（fGqFnRMm4Pw）のサムネ。持ち主の指示：明朝 Bold、「1時間耐久／回るカノン」、カタカナとるカを詰める、副題は大きく太く、絵は真上の五芒星
#   python3 tools/thumb_chordspring_long.py <出力> [回るカノンのy]
import sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
out = sys.argv[1]; Y2 = int(sys.argv[2]) if len(sys.argv) > 2 else 196
src = Image.open('build_chordspring_long/th_src3.png').convert('RGB')
W, H = 1280, 720; sc = 0.76
bg = src.resize((int(1920 * sc), int(1080 * sc)), Image.LANCZOS); px = int(975 - 960 * sc); py = int(360 - 560 * sc)
im = Image.new('RGB', (W, H)); im.paste(bg, (px, py))
col = bg.crop((0, max(0, -py), 40, max(0, -py) + H)).resize((max(px, 0) + 2, H)); im.paste(col, (0, 0))
a = np.asarray(im).astype(np.float32); x = np.linspace(0, 1, W)[None, :, None]; g = np.clip((0.58 - x) / 0.42, 0, 1)
a = a * (1 - 0.66 * g) + np.array([24, 18, 14]) * 0.66 * g; im = Image.fromarray(a.astype(np.uint8))
d = ImageDraw.Draw(im); FB = 'bigface/fonts/ZenOldMincho-Bold.ttf'; F = 'bigface/fonts/ZenOldMincho-SemiBold.ttf'; cream = (244, 232, 212); gold = (224, 196, 150)
def line(x, y, s, size, tr, font=FB, draw=True):
    f = ImageFont.truetype(font, size); x0 = x
    for ch, t in zip(s, tr):
        if draw: d.text((x, y), ch, font=f, fill=cream)
        x += f.getlength(ch) + t
    return x - x0 - tr[-1]
w2 = line(52, Y2, "回るカノン", 140, [-14, -30, -36, -38, 0])
w1 = line(0, 0, "1時間耐久", 104, [0] * 5, draw=False); sp = (w2 - w1) / 4
line(56, 78, "1時間耐久", 104, [sp] * 4 + [0])
d.text((62, 372), "睡眠用・作業用", font=ImageFont.truetype(FB, 46), fill=cream)
fl = ImageFont.truetype(F, 26); fv = ImageFont.truetype(FB, 40); lab, val = "音量", "-16 LUFS"; gap = 14
wl = fl.getlength(lab); wv = fv.getlength(val); bw, bh = 300, 70; bx, by = 60, 446
d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=6, outline=gold, width=3)
gx = bx + (bw - (wl + gap + wv)) / 2; cy = by + bh / 2
d.text((gx, cy + 3), lab, font=fl, fill=cream, anchor='lm'); d.text((gx + wl + gap, cy), val, font=fv, fill=cream, anchor='lm')
line(60, 566, "回るカノンを上から見るか、", 44, [-2, -2, -10, -10, -2, 0, 0, 0, 0, 0, 0, 0, 0])
line(60, 622, "横から見るか", 44, [0] * 6)
im.save(out, quality=92)
