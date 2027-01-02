# thumb_slope_short.py — 坂のショート（vYlAoIke4G4）の縦サムネ、どの国の人にも通じる版。動画と同じ絵から日本語の字だけ外す
import os, re, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, '..'))
import numpy as np; from PIL import Image, ImageDraw, ImageFont
s = open('tools/canonbowl.py').read(); i = s.index('    def draw(dr):'); j = s.index('SECONDS APART'); k = s.index('\n', j); s = s[:i] + '    def draw(dr):\n        pass' + s[k:]
g = {'__name__': 'b', '__file__': os.path.abspath('tools/canonbowl.py')}; sys.argv = ['x']; exec(compile(s, 'canonbowl', 'exec'), g)
def shot(t, z=1.14):
    a = Image.fromarray(np.ascontiguousarray(g['frame'](round(t * g['FPS']))[..., :3])); w, h = a.size; cw, ch = int(w / z), int(h / z); return a.crop(((w - cw) // 2, int((h - ch) * .5), (w - cw) // 2 + cw, int((h - ch) * .5) + ch)).resize((1080, 1920), Image.LANCZOS)
def word(im):
    im = im.copy(); d = ImageDraw.Draw(im); B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'; d.text((540, 330), 'Canon in D', font=ImageFont.truetype(B, 176), fill=(244, 232, 212), anchor='ms'); return im
# 1/2 持ち主「もっとキャプションスイスデザインっぽい文字組でばちばちに」→ 太いゴシック、左ぞろえ、大小の差を極端に、細かい情報は4列の格子。大きい字は木の後ろに置く（絵と字が同じ空間にある）
FD = os.environ.get('FD', 'assets/fonts/inter-tight'); CR, RED = (244, 236, 222), (222, 44, 28)
def line(d, x, y, t, size, wt, tr=0., col=CR, right=False):   # 左（右）ぞろえの1行。tr＝字間（字の大きさに対する割合）。返り値＝幅
    f = ImageFont.truetype(f'{FD}/{wt}.ttf', size); w = sum(f.getlength(c) for c in t) + tr * size * (len(t) - 1); xx = x - w if right else x
    for c in t: d.text((xx, y), c, font=f, fill=col, anchor='ls'); xx += f.getlength(c) + tr * size
    return w
def fit(t, wt, tr, w): return int(w / line(ImageDraw.Draw(Image.new('RGB', (4, 4))), 0, 0, t, 1000, wt, tr) * 1000)
BG0 = g['BG'].copy()
def behind(draw):   # 背景に字を描いてから木を描く
    M_ = Image.new('RGB', (1080, 1920)); draw(ImageDraw.Draw(M_)); al = np.asarray(M_).max(2).astype(np.float32); al /= al.max(); cl = np.asarray(M_)[al > .99].mean(0); L = Image.fromarray(np.dstack([np.broadcast_to(cl, (1920, 1080, 3)), al * 255]).astype(np.uint8), 'RGBA'); cw, ch = int(1080 / 1.14), int(1920 / 1.14); l = np.asarray(L.resize((cw, ch), Image.LANCZOS)).astype(np.float32) / 255; b = BG0.copy(); y, x = int((1920 - ch) * .5), (1080 - cw) // 2; a = l[..., 3:]; b[y:y + ch, x:x + cw] = b[y:y + ch, x:x + cw] * (1 - a) + l[..., :3] * a; g['BG'][:] = b
def info(d, y, rows, M=56):   # 4列の格子
    for c, r in enumerate(rows):
        x = M + c * (1080 - 2 * M + 24) / 4
        for n, t in enumerate(r): line(d, x, y + n * 36, t, 29, 700 if n == 0 else 500, -.01)
M = 56
def swiss_a(t):
    sz = fit('Canon', 900, -.042, 1080 - 2 * M + 10); behind(lambda d: line(d, M - 12, 398, 'Canon', sz, 900, -.042)); im = shot(t); g['BG'][:] = BG0; d = ImageDraw.Draw(im)
    line(d, M - 12, 1748, 'in D', sz, 900, -.042); d.rectangle((M, 1786, 1080 - M, 1789), fill=CR); line(d, M, 1834, 'Johann Pachelbel', 34, 700, -.015); line(d, 1080 - M, 1834, '3 balls, 1 slope', 34, 700, -.015, right=True); return im
def swiss_b(t):
    behind(lambda d: line(d, 236, 1190, '3', 1560, 900, 0, RED)); im = shot(t); g['BG'][:] = BG0; d = ImageDraw.Draw(im)
    sz = fit('Canon in D', 900, -.042, 1080 - 2 * M + 6); line(d, M - 6, 1640, 'Canon in D', sz, 900, -.042); d.rectangle((M, 1680, 1080 - M, 1683), fill=CR); info(d, 1728, [('Johann', 'Pachelbel'), ('3 balls', '1 slope'), ('80 bars', 'of wood'), ('4.8 sec', 'apart')]); return im
if __name__ == '__main__':
    t = float(os.environ.get('T', '11')); a, b = swiss_a(t), swiss_b(t); a.save('nazo/manual/thumb_en/vYlAoIke4G4_swiss_a.jpg', quality=93); b.save('nazo/manual/thumb_en/vYlAoIke4G4_swiss_b.jpg', quality=93); m = Image.new('RGB', (1460, 1280), 'white'); m.paste(a.resize((720, 1280), Image.LANCZOS), (0, 0)); m.paste(b.resize((720, 1280), Image.LANCZOS), (740, 0)); m.save('output/坂のショート_サムネ2案.jpg', quality=92)
