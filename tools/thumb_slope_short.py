# thumb_slope_short.py — 坂のショート（vYlAoIke4G4）の縦サムネ、どの国の人にも通じる版。動画と同じ絵から日本語の字だけ外す
import os, re, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, '..'))
import numpy as np; from PIL import Image, ImageDraw, ImageFont
s = open('tools/canonbowl.py').read(); i = s.index('    def draw(dr):'); j = s.index('SECONDS APART'); k = s.index('\n', j); s = s[:i] + '    def draw(dr):\n        pass' + s[k:]
g = {'__name__': 'b', '__file__': os.path.abspath('tools/canonbowl.py')}; sys.argv = ['x']; exec(compile(s, 'canonbowl', 'exec'), g)
def shot(t, z=1.14):
    a = Image.fromarray(np.ascontiguousarray(g['frame'](round(t * g['FPS']))[..., :3])); w, h = a.size; cw, ch = int(w / z), int(h / z); return a.crop(((w - cw) // 2, int((h - ch) * .5), (w - cw) // 2 + cw, int((h - ch) * .5) + ch)).resize((1080, 1920), Image.LANCZOS)
def word(im):
    im = im.copy(); d = ImageDraw.Draw(im); B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'; d.text((540, 330), 'Canon in D', font=ImageFont.truetype(B, 176), fill=(244, 232, 212), anchor='ms'); return im
if __name__ == '__main__':
    ts = [float(v) for v in os.environ.get('T', '13,15,17,19').split(',')]; ims = [shot(t) for t in ts]
    if len(ims) > 1: m = Image.new('RGB', (360 * len(ims) + 10 * (len(ims) - 1), 640), 'white'); [m.paste(a.resize((360, 640), Image.LANCZOS), (370 * n, 0)) for n, a in enumerate(ims)]; m.save('/tmp/m.jpg', quality=90)
    else: ims[0].save('nazo/manual/thumb_en/vYlAoIke4G4_plain.jpg', quality=93); word(ims[0]).save('nazo/manual/thumb_en/vYlAoIke4G4_word.jpg', quality=93)
