# thumb_solar_mincho.py — 長尺「太陽系の7惑星に移住してみた結果」(MRwGyGfLtNs) のサムネ moso_long_solar_thumb_A.png の「全滅。」を、
#   カノン進行のサムネ（a10）と同じくらい大きい、黄色い太い明朝（Noto Serif CJK Black）に替える（持ち主 12/6）
#   元の字の所（左上）を背景の色でうめて星を打ち直し、上から字を書く。惑星とずんだもんはそのまま
#   12/6「もっと大きく太く」：336 にして、同じ黄色のふちで線を太らせる（Black より太い明朝がないため）
#   python3 tools/thumb_solar_mincho.py → build_thumb/solar_mincho.jpg と見本
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thumb_canontalk2_shibui as S

SRC = "nazo/manual/moso_science/moso_long_solar_thumb_A.png"
BG = (6, 8, 26); YEL = (255, 222, 0)


def make(size=330, base=(28, 388), gaps=(-4, -60), stroke=3):
    img = Image.open(SRC).convert("RGB"); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 748, 440], fill=BG)
    rng = np.random.default_rng(5)
    for _ in range(95):
        x, y = rng.uniform(0, 748), rng.uniform(0, 436); r = rng.choice([1, 1, 1.5, 2]); c = int(rng.uniform(190, 255))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, min(255, c + 10)))
    f = S.F(S.SERIF_K, size, S.SKI); s = "全滅。"
    # 影：黒い字を右下に少しずらして置く（元のサムネの影と同じ考え。太らせると明朝の細い線の間が黒くつぶれるので太らせない）
    sh = Image.new("L", img.size, 0); sd = ImageDraw.Draw(sh)

    def put(dd, ox, oy, fill):
        x = base[0] + ox
        for i, c in enumerate(s):
            dd.text((x, base[1] + oy), c, font=f, fill=fill, anchor="ls", stroke_width=stroke, stroke_fill=fill); x += dd.textlength(c, font=f) + (gaps[i] if i < len(gaps) else 0)
    put(sd, 9, 9, 255)
    img.paste((0, 0, 0), (0, 0), sh); d = ImageDraw.Draw(img)
    put(d, 0, 0, YEL)
    return img


if __name__ == "__main__":
    os.makedirs("build_thumb", exist_ok=True)
    a = Image.open(SRC).convert("RGB"); b = make(); b.save("build_thumb/solar_mincho.jpg", quality=92)
    sheet = Image.new("RGB", (1280 + 380, 720 * 2 + 20), (20, 20, 20))
    for i, im in enumerate([a, b]): sheet.paste(im, (0, i * 740)); sheet.paste(im.resize((360, 203), Image.LANCZOS), (1290, i * 740))
    sheet.save("build_thumb/solar_mincho_sheet.jpg", quality=88); print("ok")
