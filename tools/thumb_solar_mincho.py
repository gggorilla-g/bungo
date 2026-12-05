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
import thumb_moso_shibui as M

SRC = "nazo/manual/moso_science/moso_long_solar_thumb_A.png"
BG = (6, 8, 26); YEL = (255, 222, 0)


def make(size=318, base=(18, 384), gaps=(-14, -26), stroke=3):
    img = Image.open(SRC).convert("RGB"); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 748, 440], fill=BG)
    rng = np.random.default_rng(5)
    for _ in range(95):
        x, y = rng.uniform(0, 748), rng.uniform(0, 436); r = rng.choice([1, 1, 1.5, 2]); c = int(rng.uniform(190, 255))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c, min(255, c + 10)))
    planets(img); d = ImageDraw.Draw(img)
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


def planets(img):
    """12/6「惑星がバツで見えないのでもっと大きくして詰めて」：惑星の列を描き直す。大きく、2段の互い違いに詰め、バツは細く小さく右上に"""
    a = np.asarray(img).astype(np.int32).copy()
    reg = a[440:575, 735:810]; r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    blue = (b > g + 25) & (b > r + 45); white = (r > 190) & (g > 190) & (b > 190) & (abs(r - b) < 25)
    reg[blue | white] = BG                                    # ずんだもんの髪の向こうにあった海王星とバツを消す
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    d = ImageDraw.Draw(img); d.rectangle([0, 432, 742, 720], fill=BG)
    rng = np.random.default_rng(9)
    for _ in range(60):
        x, y = rng.uniform(0, 742), rng.uniform(432, 720); rr = rng.choice([1, 1, 1.5, 2]); c = int(rng.uniform(190, 255))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(c, c, min(255, c + 10)))
    items = [("mercury", 112), ("venus_hi", 128), ("mars", 118), ("jupiter_hi", 158), ("saturn", 150), ("uranus", 128), ("neptune", 124)]
    xs = [70, 168, 268, 380, 498, 600, 690]; ys = [512, 636, 512, 636, 510, 636, 512]
    for (n, dd), cx, cy in zip(items, xs, ys):
        if n == "saturn":
            sat = Image.open("assets/planets/saturn.jpg").convert("RGB"); w = int(dd * 1.9); h = int(w * sat.height / sat.width); sat = sat.resize((w, h), Image.LANCZOS)
            m = Image.fromarray(np.clip((np.asarray(sat).astype(np.float32).mean(2) - 14) * 6, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))
            img.paste(sat, (int(cx - w / 2), int(cy - h / 2)), m)
        else:
            im_, m = M.disc(n, dd); img.paste(im_, (int(cx - dd / 2), int(cy - dd / 2)), m)
        d = ImageDraw.Draw(img); k = dd * .2; bx, by = cx + dd * .3, cy - dd * .3   # バツ：右上に小さく、黒いふちつきの白
        for col, wd in (((0, 0, 0), 11), ((255, 255, 255), 5)):
            d.line([(bx - k, by - k), (bx + k, by + k)], fill=col, width=wd); d.line([(bx - k, by + k), (bx + k, by - k)], fill=col, width=wd)


if __name__ == "__main__":
    os.makedirs("build_thumb", exist_ok=True)
    a = Image.open(SRC).convert("RGB"); b = make(); b.save("build_thumb/solar_mincho.jpg", quality=92)
    sheet = Image.new("RGB", (1280 + 380, 720 * 2 + 20), (20, 20, 20))
    for i, im in enumerate([a, b]): sheet.paste(im, (0, i * 740)); sheet.paste(im.resize((360, 203), Image.LANCZOS), (1290, i * 740))
    sheet.save("build_thumb/solar_mincho_sheet.jpg", quality=88); print("ok")
