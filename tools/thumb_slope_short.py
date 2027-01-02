# thumb_slope_short.py — 坂のショート（vYlAoIke4G4）の縦サムネ、どの国の人にも通じる版。動画と同じ絵から日本語の字だけ外す
import os, re, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, '..'))
import numpy as np; from PIL import Image, ImageDraw, ImageFont
s = open('tools/canonbowl.py').read(); i = s.index('    def draw(dr):'); j = s.index('SECONDS APART'); k = s.index('\n', j); s = s[:i] + '    def draw(dr):\n        pass' + s[k:]
g = {'__name__': 'b', '__file__': os.path.abspath('tools/canonbowl.py')}; sys.argv = ['x']; exec(compile(s, 'canonbowl', 'exec'), g)
def shot(t, z=1.14, v=.5):
    a = Image.fromarray(np.ascontiguousarray(g['frame'](round(t * g['FPS']))[..., :3])); w, h = a.size; cw, ch = int(w / z), int(h / z); return a.crop(((w - cw) // 2, int((h - ch) * v), (w - cw) // 2 + cw, int((h - ch) * v) + ch)).resize((1080, 1920), Image.LANCZOS)
def word(im):
    im = im.copy(); d = ImageDraw.Draw(im); B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'; d.text((540, 330), 'Canon in D', font=ImageFont.truetype(B, 176), fill=(244, 232, 212), anchor='ms'); return im
# 1/2 持ち主「セリフ体でよくて映画のスタッフロールっぽいシックな感じで段わけしたキャプション」（スイス式は「そんなスイスじゃなくていい」で取りやめ）
#   項目ごとに段を分けて、あいだを空ける
FD = 'assets/fonts/credits'; CR, DIM = (240, 230, 212), (176, 158, 130)
def run(d, x, y, t, size, face, tr=0., col=CR, al='l'):
    f = ImageFont.truetype(f'{FD}/{face}.ttf', size); w = sum(f.getlength(c) for c in t) + tr * size * (len(t) - 1); xx = x - w / 2 if al == 'm' else x - w if al == 'r' else x
    for c in t: d.text((xx, y), c, font=f, fill=col, anchor='ls'); xx += f.getlength(c) + tr * size
    return w
ROLL = [('Music by', ['JOHANN PACHELBEL']), ('Played on', ['EIGHTY WOODEN BARS']), ('Played with', ['THREE BALLS', '4.8 SECONDS APART'])]
def title(d, x, y, t, size, tr):   # 1/2 持ち主「タイトルだけもっと詰めて太いセリフ体でいい」→ 字の組ごとの詰め（カーニング）も効かせる
    f = ImageFont.truetype(os.environ.get('TF', f'{FD}/title.ttf'), size); L = f.getlength; p = [0.]
    for a, b in zip(t, t[1:]): p.append(p[-1] + L(a + b) - L(b) + tr * size + (.05 * size if ' ' in (a, b) else 0))
    bb = [f.getbbox(c, anchor='ls') for c in t]; l = bb[0][0]; r = p[-1] + bb[-1][2]; x0 = x - (l + r) / 2
    for c, q in zip(t, p): d.text((x0 + q, y), c, font=f, fill=CR, anchor='ls')
    return r - l
def credits(t, zoom=1.14):   # 1/2 持ち主「中央揃えとかでいい」→ 役割（斜体・小）の下に名前（大文字）、全部まん中
    im = shot(t, zoom, .86); d = ImageDraw.Draw(im); print('幅', title(d, 540, 240, 'CANON in D', int(os.environ.get('TS', '158')), float(os.environ.get('TT', '-.022')))); y = 1372
    for role, names in ROLL:
        run(d, 540, y, role, 38, 'role', .01, DIM, 'm'); y += 56
        for n in names: run(d, 540, y, n, 46, 'name', .10, CR, 'm'); y += 58
        y += 34
    return im
if __name__ == '__main__':
    a = credits(float(os.environ.get('T', '11'))); a.save('nazo/manual/thumb_en/vYlAoIke4G4_credits.jpg', quality=93); m = Image.new('RGB', (1000, 1280), 'white'); m.paste(a.resize((720, 1280), Image.LANCZOS), (0, 0)); m.paste(a.resize((202, 360), Image.LANCZOS), (760, 40)); m.save('/tmp/m.jpg', quality=92)
