# thumb_whalefall.py — ホエールフォール 約6時間（wQTqyFUPqbw）のサムネ。持ち主の指示：英語で大きく。文字は明朝（Zen Old Mincho）
#   python3 tools/thumb_whalefall.py <a|b> <出力>   a：上に生きたクジラ、下に骨（沈む）／b：骨だけ
import sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
mode, out = sys.argv[1], sys.argv[2]; W, H = 1280, 720
life = Image.open('build_thumb/wf_life.png').convert('RGB'); deep = Image.open('build_thumb/wf_deep3.png').convert('RGB')
if mode == "a":
    up = np.asarray(life.resize((1280, 720)).crop((0, 225, 1280, 585))).astype(np.float32)          # 上：生きたクジラ
    dn = np.asarray(deep.resize((1280, 720)).crop((0, 250, 1280, 610))).astype(np.float32)         # 下：骨
    a = np.concatenate([up, dn], 0); y = np.linspace(0, 1, H)[:, None, None]; k = np.clip((y - .44) / .14, 0, 1)
    blend = np.concatenate([up, up[-1:].repeat(360, 0)], 0) * (1 - k) + np.concatenate([dn[:1].repeat(360, 0), dn], 0) * k
    a = blend
else:
    a = np.asarray(deep.resize((1500, 844)).crop((110, 60, 1390, 780))).astype(np.float32)
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
FB = 'bigface/fonts/ZenOldMincho-Bold.ttf'; F = 'bigface/fonts/ZenOldMincho-SemiBold.ttf'; cream = (244, 238, 226); gold = (226, 204, 160)
KERN = {("F", "A"): -16}                                              # 持ち主：F と A の間だけ少し詰める
def spaced(cx, y, s, size, tr, font=FB, fill=cream, shadow=True):
    f = ImageFont.truetype(font, size); g = [tr + KERN.get((s[i], s[i + 1]), 0) for i in range(len(s) - 1)] + [0]
    w = sum(f.getlength(c) for c in s) + sum(g[:-1]); x = cx - w / 2
    for c, t in zip(s, g):
        if shadow: d.text((x + 3, y + 4), c, font=f, fill=(10, 16, 24))
        d.text((x, y), c, font=f, fill=fill); x += f.getlength(c) + t
    return w
TY = 196 if mode == "a" else 50
VS = 1.6                                                              # 英字だけ長体：横幅と字間はそのまま、上へ VS 倍に伸ばす（下の線は動かさない）
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d0 = d; d = ImageDraw.Draw(lay); spaced(640, TY, "WHALE FALL", 150, 8); d = d0
bb = lay.getbbox(); piece = lay.crop(bb); ph = int(piece.height * VS); piece = piece.resize((piece.width, ph), Image.LANCZOS)
im.paste(piece, (bb[0], bb[3] - ph), piece)
spaced(640, TY + 176, "THE LIFE OF A WHALE  ·  6 HOURS", 44, 4, FB)      # 英語圏向けに日本語を外す
if mode == "b": pass
fl = ImageFont.truetype(F, 26); fv = ImageFont.truetype(FB, 38); lab, val = "SLEEP / WORK", "-18 LUFS"; gap = 18
wl = fl.getlength(lab); wv = fv.getlength(val); bw, bh = int(wl + gap + wv + 56), 64; bx, by = int(640 - bw / 2), TY + 246
d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=6, outline=gold, width=3, fill=None)
gx = bx + (bw - (wl + gap + wv)) / 2; cy = by + bh / 2
d.text((gx, cy + 2), lab, font=fl, fill=cream, anchor='lm'); d.text((gx + wl + gap, cy), val, font=fv, fill=cream, anchor='lm')
im.save(out, quality=92)
