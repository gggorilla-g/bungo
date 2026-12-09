# thumb_voicelead.py — 睡眠用「1つの音から、11の声へ」のサムネ（1280×720）
#   これまでの睡眠用・作業用のサムネ（暗い地に明朝の太い字、小さく「睡眠用・作業用」）にそろえる。字間はしっかり詰める（持ち主 12/5 の記憶）
import os, sys
os.environ["VL_MODE"] = "sleep"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import voicelead as V
SERIF_K = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc"
def kern(d, xy, s, font, fill, gaps):
    w = sum(d.textlength(c, font=font) for c in s) + sum(gaps); x, y = xy[0] - w / 2, xy[1]
    for i, c in enumerate(s):
        d.text((x, y), c, font=font, fill=fill, anchor="ls"); x += d.textlength(c, font=font) + (gaps[i] if i < len(gaps) else 0)
def make(out):
    t = [e["t"] for e in V.EV if len(e["v"]) == 11][3] + 1.4                 # 11声がそろったところ
    im = Image.fromarray(V.frame(int(t * V.FPS))).crop((160, 150, 1760, 1050)).resize((1280, 720), Image.LANCZOS)
    g = Image.new("L", (1280, 720), 0); dg = ImageDraw.Draw(g); dg.rectangle((0, 0, 1280, 300), fill=235); g = g.filter(ImageFilter.GaussianBlur(70))
    im = Image.composite(Image.new("RGB", im.size, (10, 11, 16)), im, g)
    d = ImageDraw.Draw(im)
    kern(d, (640, 92), "睡眠用・作業用", ImageFont.truetype(SERIF_K, 46), (214, 204, 186), [-2] * 6)
    # 12/9 持ち主「サムネとタイトル変えて。声とか意味わからん」→「声（声部）」をやめて「1音からはじまるカノン」に。カタカナどうしは大きく詰める
    kern(d, (640, 222), "1音からはじまるカノン", ImageFont.truetype(SERIF_K, 108), (240, 228, 204), [-6, -8, -8, -6, -6, -6, -6, -6, -30, -28])
    im.save(out, quality=92); print(out)
if __name__ == "__main__":
    make("nazo/manual/long/voicelead_sleep_thumb.jpg")
