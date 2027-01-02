# thumb_canonfullslope.py — カノン全曲の横長版のサムネ（日本語・英語・ドイツ語）。絵は canonlongmove.py の205.3秒を、字なし・寄りで描いた1枚（shot.jpg）
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); D = 'nazo/manual/canonfullslope'; W, H = 1280, 720
MIN, GAR, GN, GR = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc', 'assets/fonts/credits/title.ttf', 'assets/fonts/credits/name.ttf', 'assets/fonts/credits/role.ttf'; CR, DIM = (244, 233, 214), (222, 196, 150)
s = Image.open(f'{D}/shot.jpg').convert('RGB'); b = Image.new('RGB', (W, H), (2, 1, 1)); b.paste(s, (165, 0)); a = np.asarray(b).astype(float); x, y = np.meshgrid(np.arange(W), np.arange(H)); k = np.clip((x - 250 - .22 * y) / 330, 0, 1); k = k * k * (3 - 2 * k); a *= (.03 + .97 * k)[..., None] * 1.06; BG = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
def line(d, x, y, t, font, size, col, tr):   # tr：字ごとの送り（px）。1つなら全部同じ
    f = ImageFont.truetype(font, size)
    for i, c in enumerate(t): d.text((x, y), c, font=f, fill=col, anchor='ls'); x += f.getlength(t[i:i + 2]) - f.getlength(t[i + 1:i + 2]) + (tr[i] if isinstance(tr, list) and i < len(tr) else 0 if isinstance(tr, list) else tr)
BIL = 'assets/fonts/credits/billing.ttf'
def make(name, rows, rules=()):
    im = BG.copy(); L = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L); [line(d, *r) for r in rows]; [d.line((x0, y, x1, y), fill=(*DIM, 170), width=2) for x0, y, x1 in rules]; sh = Image.new('RGB', im.size, 0); im.paste(sh, (0, 0), L.split()[3].filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .8))); im.paste(L, (0, 0), L); im.save(f'{D}/thumb_{name}.jpg', quality=93); return im
# 1/2 持ち主「この動画の特徴を一言で突き刺したい」→「転がるカノンにします」
A = [make('ja', [(50, 300, '転がる', MIN, 168, CR, [2, -14]), (48, 490, 'カノン', MIN, 168, CR, [-34, -30]), (60, 604, 'Pachelbel’s Canon in D', GR, 46, DIM, 0)]),
     # 1/2 持ち主「英語版だけあしらい増やして」→ 坂のショートの縦サムネと同じ、映画ポスターの組み方（上の一文・細い線・クレジット3行）
     make('en', [(60, 92, 'THREE BALLS · ONE MELODY', GN, 27, CR, 2.2), (50, 268, 'Rolling', GAR, 186, CR, -4), (48, 440, 'Canon', GAR, 196, CR, -4)] + [r for k, (a, b) in enumerate((('music by', 'JOHANN PACHELBEL'), ('played on', '27 WOODEN LANES'), ('starting', 'TWO BARS APART'))) for r in ((60, 548 + 52 * k, a, GR, 31, DIM, .3), (192, 548 + 52 * k, b, BIL, 46, CR, 3.6))], [(60, 486, 480)]),
     make('de', [(50, 300, 'Rollender', GAR, 146, CR, -4), (48, 486, 'Kanon', GAR, 200, CR, -4), (60, 598, 'Pachelbels Kanon in D-Dur', GR, 44, DIM, 0)])]
m = Image.new('RGB', (1680, 1440 + 720), 'white'); [(m.paste(i, (0, 720 * n)), m.paste(i.resize((360, 202), Image.LANCZOS), (1300, 720 * n + 20))) for n, i in enumerate(A)]; m.save('/dev/shm/tm.jpg')
