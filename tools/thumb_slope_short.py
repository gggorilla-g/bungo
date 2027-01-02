# thumb_slope_short.py — 坂のショート（vYlAoIke4G4）の縦サムネ、どの国の人にも通じる版。動画と同じ絵から日本語の字だけ外す
import os, re, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, '..'))
import numpy as np; from PIL import Image, ImageDraw, ImageFont, ImageFilter
s = open('tools/canonbowl.py').read(); i = s.index('    def draw(dr):'); j = s.index('SECONDS APART'); k = s.index('\n', j); s = s[:i] + '    def draw(dr):\n        pass' + s[k:]
g = {'__name__': 'b', '__file__': os.path.abspath('tools/canonbowl.py')}; sys.argv = ['x']; exec(compile(s, 'canonbowl', 'exec'), g)
def shot(t, z=1.14, v=.5):
    a = Image.fromarray(np.ascontiguousarray(g['frame'](round(t * g['FPS']))[..., :3])); w, h = a.size; cw, ch = int(w / z), int(h / z); return a.crop(((w - cw) // 2, int((h - ch) * v), (w - cw) // 2 + cw, int((h - ch) * v) + ch)).resize((1080, 1920), Image.LANCZOS)
# 1/2 持ち主「もうちょい筆記体っぽい書体」「おしゃれな映画ポスターみたいな雰囲気」「中央揃えはそのまま」
#   上に短い一文、絵、筆記体の題名、いちばん下に細い縦長の字のクレジット（役割は小さい斜体）
FD = 'assets/fonts/credits'; CR, DIM = (240, 230, 212), (188, 170, 142)
def seg(d, y, parts, gap=16):   # 書体の違う字を1行に並べて、行ごと中央にそろえる
    fs = [ImageFont.truetype(f'{FD}/{f}.ttf', s) for _, f, s, _, _ in parts]; ws = [sum(ft.getlength(k) for k in t) + tr * s * (len(t) - 1) for (t, _, s, tr, _), ft in zip(parts, fs)]; x = 540 - (sum(ws) + gap * (len(parts) - 1)) / 2
    for (t, _, s, tr, c), ft, w in zip(parts, fs, ws):
        xx = x
        for k in t: d.text((xx, y), k, font=ft, fill=c, anchor='ls'); xx += ft.getlength(k) + tr * s
        x += w + gap
# 1/2 持ち主「トラジャンとかでいいかも」「ギャラモンとか」→ 3つ並べて「bで」= ギャラモンの大文字・小文字
def poster(t, title='Canon in D', width=900, up=116, ty=1372, tr=float(os.environ.get('TT', '-.02')), P=os.environ.get('TF', f'{FD}/title.ttf')):
    b0 = shot(t, 1.14, .86); im = Image.new('RGB', b0.size, b0.getpixel((540, 1910))); im.paste(b0, (0, -up)); a = np.asarray(im).astype(float); a *= 1 - .55 * np.clip((np.arange(1920) - 1130) / 260, 0, 1)[:, None, None]; im = Image.fromarray(a.astype('uint8'))
    def lay(s):   # 字の組ごとの詰め（カーニング）を効かせて1字ずつ置く
        f = ImageFont.truetype(P, s); L = f.getlength; p = [0.]
        for m, n in zip(title, title[1:]): p.append(p[-1] + L(m + n) - L(n) + tr * s)
        return f, p, f.getbbox(title[0], anchor='ls')[0], p[-1] + f.getbbox(title[-1], anchor='ls')[2]
    f, p, l, r = lay(300); f, p, l, r = lay(int(300 * width / (r - l))); d = ImageDraw.Draw(im)
    for c, q in zip(title, p): d.text((540 - (l + r) / 2 + q, ty), c, font=f, fill=CR, anchor='ls')
    for y, l in ((146, 'THREE BALLS'), (202, 'ONE MELODY')): seg(d, y, [(l, 'name', 36, .34, CR)])
    for k, (r, n) in enumerate((('music by', 'JOHANN PACHELBEL'), ('played on', 'EIGHTY WOODEN BARS'), ('starting', '4.8 SECONDS APART'))): seg(d, ty + 188 + 76 * k, [(r, 'role', 38, .01, DIM), (n, 'billing', 58, .08, CR)])
    return im
if __name__ == '__main__':
    a = poster(float(os.environ.get('T', '11'))); a.save('nazo/manual/thumb_en/vYlAoIke4G4_credits.jpg', quality=93); m = Image.new('RGB', (1000, 1280), 'white'); m.paste(a.resize((720, 1280), Image.LANCZOS), (0, 0)); m.paste(a.resize((202, 360), Image.LANCZOS), (760, 40)); m.save('/tmp/m.jpg', quality=92)
