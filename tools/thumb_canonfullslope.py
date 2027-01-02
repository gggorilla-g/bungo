# thumb_canonfullslope.py — カノン全曲の横長版のサムネ（日本語・英語・ドイツ語）。絵は canonlongmove.py の205.3秒を、字なし・寄りで描いた1枚（shot.jpg）
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); D = 'nazo/manual/canonfullslope'; W, H = 1280, 720
MIN, GAR, GN, GR = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc', 'assets/fonts/credits/title.ttf', 'assets/fonts/credits/name.ttf', 'assets/fonts/credits/role.ttf'; CR, DIM = (244, 233, 214), (222, 196, 150)
s = Image.open(f'{D}/shot.jpg').convert('RGB'); b = Image.new('RGB', (W, H), (2, 1, 1)); b.paste(s, (165, 0)); a = np.asarray(b).astype(float); x, y = np.meshgrid(np.arange(W), np.arange(H)); k = np.clip((x - 250 - .22 * y) / 330, 0, 1); k = k * k * (3 - 2 * k); a *= (.03 + .97 * k)[..., None] * 1.06; BG = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
def line(d, x, y, t, font, size, col, tr):   # tr：字ごとの送り（px）。1つなら全部同じ
    f = ImageFont.truetype(font, size)
    for i, c in enumerate(t): d.text((x, y), c, font=f, fill=col, anchor='ls'); x += f.getlength(t[i:i + 2]) - f.getlength(t[i + 1:i + 2]) + (tr[i] if isinstance(tr, list) and i < len(tr) else 0 if isinstance(tr, list) else tr)
def make(name, rows):
    im = BG.copy(); L = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); [line(d, *r) for r in rows]; sh = Image.new('RGB', im.size, 0); im.paste(sh, (0, 0), L.split()[3].filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .8))); im.paste(L, (0, 0), L); im.save(f'{D}/thumb_{name}.jpg', quality=93); return im
A = [make('ja', [(52, 268, 'カノン', MIN, 168, CR, [-34, -30]), (56, 448, '全曲', MIN, 168, CR, [-8]), (62, 540, '27列の木の坂', MIN, 50, DIM, 0), (62, 640, 'Canon in D, the whole piece', GR, 40, CR, 0)]),
     make('en', [(50, 282, 'Canon', GAR, 206, CR, -4), (54, 462, 'in D', GAR, 206, CR, -4), (62, 556, 'THE WHOLE PIECE', GN, 46, DIM, 4), (62, 618, '3 BALLS  ·  27 LANES', GN, 40, CR, 3)]),
     make('de', [(50, 282, 'Kanon', GAR, 200, CR, -4), (54, 440, 'in D-Dur', GAR, 140, CR, -3), (62, 540, 'DAS GANZE STÜCK', GN, 46, DIM, 4), (62, 602, '3 KUGELN  ·  27 BAHNEN', GN, 38, CR, 2)])]
m = Image.new('RGB', (1680, 1440 + 720), 'white'); [(m.paste(i, (0, 720 * n)), m.paste(i.resize((360, 202), Image.LANCZOS), (1300, 720 * n + 20))) for n, i in enumerate(A)]; m.save('/dev/shm/tm.jpg')
