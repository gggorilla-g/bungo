# thumb.py — サムネ3案。先に render.js berlin 16 thumb で文字なしの絵を出しておく。python3 thumb.py 絵の場所 出力先
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
A, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); FS = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"; FS = FS if os.path.exists(FS) else FS.replace("Black", "Bold")
def line(d, s, cx, y, size, fill, tr=-.06, kana=-.13):  # カタカナどうしは大きめに詰める
    f = ImageFont.truetype(FS, size, index=0); K = lambda c: "ァ" <= c <= "ヶ"; xs = []; x = 0
    for i, c in enumerate(s): xs.append(x); x += f.getlength(c) + size * (kana if i + 1 < len(s) and K(c) and K(s[i + 1]) else tr)
    w = xs[-1] + f.getlength(s[-1]); [d.text((cx - w / 2 + q, y), c, font=f, fill=fill) for q, c in zip(xs, s)]
def make(n, T, bg, fg, y0, h, en):
    im = Image.open(f"{A}/{n}.png").convert("RGB"); W, H = im.size; x0, x1 = 60, W - 60; sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 16, x1, y0 + h + 16), 10, fill=120); im.paste((40, 28, 18), mask=sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im); d.rounded_rectangle((x0, y0 + 8, x1, y0 + h + 8), 10, fill="#8E6A45"); d.rounded_rectangle((x0, y0, x1, y0 + h), 10, fill=bg); d.rectangle((x0 + 20, y0 + 20, x1 - 20, y0 + h - 20), outline=fg[-1], width=4)
    for (s, z, y), c in zip(T, fg): line(d, s, W / 2, y0 + y, z, c)
    f = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 30, index=0); w = sum(f.getlength(c) + 9 for c in en); x = W / 2 - w / 2
    for c in en: d.text((x, y0 + h - 84), c, font=f, fill="#9A7434" if bg != "#263D50" else "#C39A52"); x += f.getlength(c) + 9
    im.save(f"{O}/thumb_{n}.jpg", quality=94)
make("a", [("ベルリンの壁", 152, 60)], "#E8DCC5", ["#263D50", "#A84435"], 250, 400, "THE BERLIN WALL")
make("b", [("一夜で", 190, 20), ("街が割れた", 176, 246)], "#263D50", ["#E8DCC5", "#E8DCC5", "#C39A52"], 210, 610, "AUGUST 13 1961")
make("c", [("28年間", 250, 10), ("消えなかった線", 122, 326)], "#E8DCC5", ["#A84435", "#263D50", "#A84435"], 210, 610, "TWENTY-EIGHT YEARS")
