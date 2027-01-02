# thumb_english.py — 長尺サムネの英語版（1/2 持ち主「全部英語版作ろう」）。日本語のサムネはそのまま残し、Studio の「言語」で英語の人にだけ見せる
#   絵は日本語版と同じ物・同じ書体。字だけ英語。「1 HOUR」「SLEEP & STUDY」をいちばん読ませる。python3 tools/thumb_english.py [名前...] → nazo/manual/thumb_en/<動画ID>.jpg
import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(os.path.join(HERE, '..'))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = 'nazo/manual/thumb_en'; os.makedirs(OUT, exist_ok=True); W, H = 1280, 720
BLK = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'; ZB, ZS = 'bigface/fonts/ZenOldMincho-Bold.ttf', 'bigface/fonts/ZenOldMincho-SemiBold.ttf'
CREAM, GOLD = (244, 232, 212), (225, 196, 140)
def ft(p, s): return ImageFont.truetype(p, s)
def width(s, f, tr): return sum(f.getlength(c) for c in s) + tr * (len(s) - 1)
def put(im, s, x, y, size, col, font=BLK, tr=0, anchor='m', maxw=None, shadow=True):   # 1行。maxw を超えたら字を小さくする
    f = ft(font, size)
    while maxw and width(s, f, tr) > maxw: size -= 2; f = ft(font, size)
    w = width(s, f, tr); x0 = x - w / 2 if anchor == 'm' else x
    def go(d, oy, c):
        xx = x0
        for ch in s: d.text((xx, y + oy), ch, font=f, fill=c, anchor='ls'); xx += f.getlength(ch) + tr
    if shadow:
        L = Image.new('RGBA', im.size, (0, 0, 0, 0)); go(ImageDraw.Draw(L), 3, (0, 0, 0, 200)); L = L.filter(ImageFilter.GaussianBlur(9)); im = Image.alpha_composite(im.convert('RGBA'), L).convert('RGB')
    go(ImageDraw.Draw(im), 0, col); return im
def patched(path, reps):
    s = open(path).read()
    for a, b in reps: assert a in s, a[:50]; s = s.replace(a, b)
    g = {'__name__': 'th', '__file__': os.path.abspath(path)}; exec(compile(s, path, 'exec'), g); return g
def slope(z):
    sys.argv = ['x']
    reps = [('"ずらしカノン", fk(124), CREAM, [-12, -16, -8, -30, -22, 0]', '"Shifted Canon", fk(122), CREAM, [-3] * 13'), ('"カノンの坂", fk(136), CREAM, [-30, -22, -14, -8, -10]', '"Canon in D", fk(140), CREAM, [-3] * 10'),
            ('"睡眠用・作業用  12小節ずらし  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 0, 0, 0, -2, -2, -2, 0, 0, 0, 3, 3]', '"FOR SLEEP & STUDY", fk(40), M + 2, [3] * 17'), ('"睡眠用・作業用  全曲フル  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 3, 0, -7, 0, 0, 0, 3, 3]', '"FOR SLEEP & STUDY", fk(40), M + 2, [3] * 17'),
            ('"SHIFTED CANON" if zura', '"PACHELBEL  ·  1 HOUR" if zura'), ('else "PACHELBEL\'S CANON", S.F', 'else "PACHELBEL  ·  1 HOUR", S.F'), ('"PACHELBEL\'S CANON  ·  1 HOUR  ·  A NEW BALL EVERY 12 BARS"', '"THE SAME TUNE  ·  A NEW BALL EVERY 12 BARS"'), ('"FULL VERSION  ·  1 HOUR  ·  18 LOOPS"', '"THE WHOLE PIECE  ·  18 LOOPS"')]
    return patched('tools/thumb_moso_shibui.py', reps)['canonslope60'](zura=z)
def balls(hour):
    g = patched('tools/thumb_moso_shibui.py', []); L = (lambda fk: [((W / 2, 96), 'SLEEP & STUDY', fk(72), GOLD, [2] * 13), ((W / 2, 236), 'Canon Balls 1 Hour', fk(122), CREAM, [-3] * 18)]) if hour else (lambda fk: [((W / 2, 96), 'STUDY & WORK 30 MIN', fk(68), GOLD, [1] * 19), ((W / 2, 232), 'Bouncing Ball Canon', fk(108), CREAM, [-3] * 19)])
    return g['ball30_big']('assets/chordwood_long4_shot.png' if hour else 'assets/chordwood_long2_shot.png', L)
def spin():
    s = open('tools/thumb_chordspring_long.py').read().split("w2 = line(")[0]; sys.argv = ['x', '/tmp/x.jpg']; g = {}; exec(s, g); im = g['im']
    im = put(im, 'Spinning', 54, 172, 132, CREAM, ZB, -2, 'l', shadow=False); im = put(im, 'Canon', 54, 306, 132, CREAM, ZB, -2, 'l', shadow=False); im = put(im, '1 HOUR', 60, 420, 76, GOLD, ZB, 2, 'l', shadow=False); im = put(im, 'For sleep & study', 60, 494, 46, CREAM, ZB, 0, 'l', shadow=False)
    return tag(im, 60, 540, '-16 LUFS')
def tag(im, x, y, v, dark=False):
    d = ImageDraw.Draw(im); a, b = ft(ZS, 26), ft(ZB, 38); c = (60, 44, 32) if dark else CREAM; w = a.getlength('VOLUME') + 14 + b.getlength(v); d.rounded_rectangle((x, y, x + w + 44, y + 68), 6, outline=(150, 104, 52) if dark else (224, 196, 150), width=3); d.text((x + 22, y + 36), 'VOLUME', font=a, fill=c, anchor='lm'); d.text((x + 36 + a.getlength('VOLUME'), y + 34), v, font=b, fill=c, anchor='lm'); return im
def clean(path, box, dark):   # 日本語版の絵から字だけを消す
    a = cv2.imread(path); x0, y0, x1, y1 = box; r = a[y0:y1, x0:x1]; g = r.mean(2); bg = cv2.medianBlur(r, 5); big = cv2.GaussianBlur(g, (0, 0), 60); m = ((g < big - 14) if dark else (g > big + 14)).astype(np.uint8) * 255; M = np.zeros(a.shape[:2], np.uint8); M[y0:y1, x0:x1] = cv2.dilate(m, np.ones((11, 11), np.uint8)); return a, M
def swap():
    a, _ = clean('nazo/manual/canonswap/canonswap_long_thumb4.jpg', (0, 0, 10, 10), True); a = a.astype(np.float32); col = a[:, 4:24].mean(1, keepdims=True); col = cv2.GaussianBlur(col, (1, 0), sigmaX=1, sigmaY=20) if False else col; xx = np.arange(1280)[None, :, None]; fade = np.clip((900 - xx) / 130, 0, 1); ins = np.zeros((720, 1280, 1), np.float32); ins[120:720, 0:1280] = 1; ins = cv2.GaussianBlur(ins, (0, 0), 30)[..., None]; k = ins * fade; n = np.random.default_rng(1).normal(0, 1.2, a.shape[:2] + (1,))
    a = a * (1 - k) + (col + n) * k; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)[..., ::-1]); ink = (48, 32, 22)
    im = put(im, 'Canon', 72, 262, 150, ink, ZB, -3, 'l', shadow=False); im = put(im, '1 HOUR', 76, 372, 92, ink, ZB, 2, 'l', shadow=False); im = put(im, 'For sleep & study', 76, 450, 50, ink, ZB, 0, 'l', shadow=False); return tag(im, 76, 500, '-15 LUFS', True)
def bowl():
    a = cv2.imread('nazo/manual/suribachi/shapes_long_thumb3.jpg'); g = a.max(2); M = np.zeros(a.shape[:2], np.uint8); m = (g > 74).astype(np.uint8) * 255; M[120:330, 40:545] = m[120:330, 40:545]; M[330:440, 40:545] = m[330:440, 40:545]; M[440:670, 40:470] = m[440:670, 40:470]; M = cv2.dilate(M, np.ones((15, 15), np.uint8)); a = cv2.inpaint(a, M, 9, cv2.INPAINT_TELEA); im = Image.fromarray(a[..., ::-1])
    im = put(im, 'Canon', 56, 232, 134, CREAM, ZB, -3, 'l', shadow=True); im = put(im, '1 HOUR', 60, 340, 88, GOLD, ZB, 2, 'l'); im = put(im, 'For sleep & study', 60, 424, 48, CREAM, ZB, 0, 'l', maxw=340); return tag(im, 60, 478, '-16 LUFS')
def merge():
    im = Image.open('assets/merge_bg_shot.png').convert('RGB').crop((436, 262, 1484, 852)).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2)); a = np.asarray(im).astype(np.float32); y = np.linspace(0, 1, H)[:, None, None]; a *= (.26 + .74 * np.clip((y - .42) / .40, 0, 1)) * .92; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im = put(im, 'Sleep & Study', W / 2, 204, 168, CREAM, tr=-4, maxw=1160); return put(im, 'Planets merge into a sun  30 min', W / 2, 322, 66, GOLD, maxw=1100)
def one():
    import thumb_voicelead as T; T_k = T.kern
    def k(d, xy, s, font, fill, gaps): s2, sz = ('FOR SLEEP & STUDY  1 HOUR', 46) if '睡眠' in s else ('Canon from One Note', 104); T_k(d, xy, s2, ft(BLK, sz), fill, [-1] * (len(s2) - 1))
    T.kern = k; T.make('/tmp/one.jpg'); return Image.open('/tmp/one.jpg').convert('RGB')
def scales():
    import thumb_canonscale3 as T; G, I = T.G, T.I
    def row(s, f, sz, x, y, c, e, tr): return [(ch, f, sz, x if i == 0 else tr, y, c, e) for i, ch in enumerate(s)]
    T.KUMI = row('20', 'M', 176, 70, 142, I, 3, -4) + row('SCALES', 'G', 84, 290, 140, I, 0, 4) + row('STILL', 'G', 84, 690, 140, I, 0, 4) + row('CANON?', 'M', 290, 52, 384, G, 6, -6); return Image.fromarray(T.make())
def picks():
    src = open('tools/thumb_compile14.py').read(); i = src.index('# ---- 宇宙版'); g = {'__name__': 'c'}; sys.argv = ['x']; exec(src[:src.index('if __name__')] + src[i:].split('if __name__')[0], g); im = g['cosmic_base']('build_thumb/c14/orb100_33.5.png'); X = 672
    big = [('Satisfying', 112, (255, 244, 222, 255), X + 4, 344, -3), ('Canon', 176, (255, 214, 140, 255), X - 8, 492, -5)]; im = g['reverb'](im, g['italic'](g['text_layer'](big))); L = g['italic'](g['text_layer']([('Every ball lines up', 54, (255, 236, 200, 255), X, 580, 0), ('PHYSICS / MATH / HARMONY', 30, (240, 214, 160, 255), X, 634, 0)])); im.paste(L, (0, 0), L)
    d = ImageDraw.Draw(im); d.rectangle((1064, 64, 1214, 138), outline=(232, 200, 140), width=3); d.text((1139, 101), '14 WAYS', font=ft(ZB, 33), fill=(240, 214, 160), anchor='mm'); g['tags'](im, ('SLEEP', 'STUDY'), y=154); g['seal'](im); return im
# 国別（1/2 持ち主「必要なら主要視聴国籍ごとのサムネも作っていい」）：坂の1時間版。英語版の字だけを入れかえる
LANG = {'ko': (1, '수면 · 공부용', '캐논 변주곡', 128, '파헬벨  ·  1시간', '전곡  ·  18회 반복'), 'zh-TW': (3, '助眠 · 讀書', '卡農', 150, '帕海貝爾  ·  1小時', '完整版  ·  重複18次'),
        'id': (0, 'UNTUK TIDUR & BELAJAR', 'Canon in D', 140, 'PACHELBEL  ·  1 JAM', 'VERSI LENGKAP  ·  18 KALI'), 'pt': (0, 'PARA DORMIR E ESTUDAR', 'Cânone em Ré', 126, 'PACHELBEL  ·  1 HORA', 'VERSÃO COMPLETA  ·  18 VEZES'),
        'es': (0, 'PARA DORMIR Y ESTUDIAR', 'Canon en Re', 132, 'PACHELBEL  ·  1 HORA', 'VERSIÓN COMPLETA  ·  18 VECES'), 'de': (0, 'ZUM SCHLAFEN & LERNEN', 'Kanon in D', 140, 'PACHELBEL  ·  1 STUNDE', 'GANZES STÜCK  ·  18-MAL')}
def slope_lang(k):
    i, top, big, sz, sub, small = LANG[k]; sys.argv = ['x']
    return patched('tools/thumb_moso_shibui.py', [('"カノンの坂", fk(136), CREAM, [-30, -22, -14, -8, -10]', f'"{big}", S.F(S.SERIF_K, {sz}, {i}), CREAM, [-3] * {len(big)}'), ('"睡眠用・作業用  全曲フル  1時間", fk(40), M + 2, [3, 3, -8, -8, 3, 3, 0, 0, 0, 3, 0, -7, 0, 0, 0, 3, 3]', f'"{top}", S.F(S.SERIF_K, 40, {i}), M + 2, [3] * {len(top)}'),
        ('else "PACHELBEL\'S CANON", S.F(S.SERIF_K, 50, S.SKI)', f'else "{sub}", S.F(S.SERIF_K, 50, {i})'), ('"FULL VERSION  ·  1 HOUR  ·  18 LOOPS", S.F(S.SERIF_K, 19, S.SKI)', f'"{small}", S.F(S.SERIF_K, 21, {i})')])['canonslope60']()
JOB = {'EjKJWQjXWPE': picks, 'E5_Zg6tvz1c': lambda: slope(False), 'oIzuj5KA6Xs': lambda: slope(True), 'GSjFNzeI0Vk': lambda: balls(True), 'LrN-gf_43WI': lambda: balls(False), 'fGqFnRMm4Pw': spin, 'nzVuZ8x5eFA': swap, '5TWnPrumFRw': bowl, 'qWqqaGloyHc': merge, '5H2ceSjpIJ8': one, 'mPHWyM1Urds': scales}
if __name__ == '__main__':
    import traceback
    for k in LANG: JOB['E5_Zg6tvz1c_' + k] = (lambda k=k: slope_lang(k))
    for k in sys.argv[1:] or list(JOB):
        try: JOB[k]().convert('RGB').save(f'{OUT}/{k}.jpg', quality=93); print('ok', k, flush=True)
        except Exception: print('NG', k); traceback.print_exc(limit=3)
