# thumb_compile14.py — 長尺「カノン進行で全部そろうしかけ 14選」(EjKJWQjXWPE) のサムネ案
#   持ち主 12/21：効能系で攻める／明朝で字を詰める・斜体／ボールは動画の実際の画面／情報多め／静けさと説得力
#   ボールの絵は chordwood.make_frame から文字なしで直に描いた（スマホのスクショの切り抜きはぼやけるため）
import sys; sys.path.insert(0, "tools")
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
MIN = "bigface/fonts/ZenOldMincho-Bold.ttf"; MINM = "bigface/fonts/ZenOldMincho-SemiBold.ttf"
W, H = 1280, 720
def kata(c): return "\u30a0" <= c <= "\u30ff"
def text_layer(lines):
    """lines: [(文字列, 大きさ, 色, x, y, 字間)]。カタカナどうしはさらに詰める。。の前は詰めない"""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for s, sz, col, x, y, tr in lines:
        f = ImageFont.truetype(MIN if sz >= 40 else MINM, sz)
        for i, c in enumerate(s):
            d.text((x, y), c, font=f, fill=col, anchor="ls")
            nx = s[i + 1] if i + 1 < len(s) else ""
            k = tr
            if kata(c) and kata(nx): k -= sz * .10
            if nx == "。": k = 0
            if c == "気" and nx == "持": k += sz * .07                      # 12/21 持ち主「気と持だけちょい離して」
            x += d.textlength(c, font=f) + k
    return L
def italic(L, sh=.16):
    return L.transform(L.size, Image.AFFINE, (1, sh, -sh * H * .5, 0, 1, 0), Image.BICUBIC)
def base(src="build_thumb/c14/cw_9.9.png"):
    fr = Image.open(src).convert("RGB").crop((0, 340, 1080, 1518)).resize((660, 720), Image.LANCZOS)
    img = Image.new("RGB", (W, H), (26, 18, 13)); img.paste(fr, (0, 0))
    g = np.linspace(0, 1, 70)[None, :, None]; a = np.asarray(img).astype(np.float32)
    a[:, 640:710] = a[:, 640:710] * (1 - g) + np.array([26, 18, 13]) * g; a[:, 710:] = [26, 18, 13]
    return Image.fromarray(a.astype(np.uint8))
def badge(img, txt="14選", x=1052, y=70):
    d = ImageDraw.Draw(img); f = ImageFont.truetype(MIN, 46)
    d.rectangle((x, y, x + 150, y + 74), outline=(232, 200, 140), width=3)
    d.text((x + 75, y + 38), txt, font=f, fill=(240, 214, 160), anchor="mm")
def make(kind):
    img = base(); X = 700
    if kind == "E2":
        lines = [("カノン進行で全部そろう", 34, (214, 196, 168, 255), X, 190, -1),
                 ("耳も目も", 104, (255, 236, 200, 255), X, 330, -12),
                 ("気持ちいい", 104, (255, 214, 140, 255), X, 450, -14),
                 ("見ていると頭が空っぽになる", 30, (200, 184, 160, 255), X, 540, -1)]
    else:
        lines = [("カノン進行で全部そろう", 34, (214, 196, 168, 255), X, 190, -1),
                 ("頭が", 112, (255, 236, 200, 255), X, 330, -12),
                 ("空っぽになる", 92, (255, 214, 140, 255), X, 450, -14),
                 ("耳も目も気持ちいい", 32, (200, 184, 160, 255), X, 540, -1)]
    L = italic(text_layer(lines)); sh = L.filter(ImageFilter.GaussianBlur(6)); sa = np.asarray(sh)[..., 3] * .6
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, Image.fromarray(sa.astype(np.uint8)))
    img.paste(L, (0, 0), L); badge(img); return img
if __name__ == "__main__":
    out = []
    for k in ("E2", "G"):
        im = make(k); p = f"build_thumb/c14/thumb_{k}.png"; im.save(p); out.append(im)
    S = Image.new("RGB", (1280 + 20 + 360, 720 * 2 + 20), "white")
    for i, im in enumerate(out):
        S.paste(im, (0, i * 740)); S.paste(im.resize((360, 203), Image.LANCZOS), (1300, i * 740))
    S.save("build_thumb/c14/sheet.jpg", quality=88); print("ok")

# ---- 宇宙版（12/21 持ち主「コズミック」「文字もブラーっぽく・リバーブ感」「スピギリギリ」「クリックしてもらえる強度と密度」） ----
def cosmic_base(src):
    """背景：中心が少し明るい深い紺→黒。玉の絵を大きくぼかした光を画面全体にうすく広げる（星雲のような色むら）。ごく小さい星をまばらに置く"""
    import cv2
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)[450:1530, 0:1080]
    lum = a.mean(2, keepdims=True); m = np.clip((lum - 40) / 60, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - 340) / 900, (yy - 360) / 700)
    sky = (np.array([22, 20, 52], np.float32) * np.clip(1 - r, 0, 1)[..., None] ** 1.3 + np.array([4, 5, 12], np.float32))
    S_ = 800; fig = cv2.resize(a * m, (S_, S_), interpolation=cv2.INTER_AREA); M_ = cv2.resize(m, (S_, S_))
    if M_.ndim == 2: M_ = M_[..., None]
    fx = np.clip((740 - xx[:, :740]) / 170, 0, 1)[..., None]                                                 # 絵の右はしをなじませる
    img = sky.copy(); reg = img[:, :740]; Mm = M_[40:40 + H, 60:800] * fx; reg[:] = reg * (1 - Mm) + fig[40:40 + H, 60:800] * fx
    small = cv2.resize(img, (W // 8, H // 8)); neb = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, H))   # 絵の光を大きくぼかして全体へ
    tint = np.array([1.0, .78, 1.15], np.float32)                                                             # 少し紫寄りに
    img = img + neb * .55 * tint
    rng = np.random.default_rng(7); n = 260
    for x, y, br in zip(rng.uniform(0, W, n), rng.uniform(0, H, n), rng.uniform(.15, .55, n)):
        cv2.circle(img, (int(x), int(y)), 1, (255 * br, 240 * br, 225 * br), -1, cv2.LINE_AA)
    g = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (270, 270)), (0, 0), 9), (S_, S_))[40:40 + H, 60:800]
    img[:, :740] += g * .55 * fx
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
def reverb(img, L, col=(255, 200, 120)):
    """文字のにじみ：ぼかした光と、左上へ薄く伸びる残響（同じ文字を少しずつずらして薄く重ねる）"""
    a = np.asarray(img).astype(np.float32); A = np.asarray(L).astype(np.float32)[..., 3] / 255
    for k, (dx, al, bl) in enumerate(((-8, .14, 2), (-18, .07, 4))):
        e = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(bl))).astype(np.float32) / 255
        e = np.roll(e, (dx // 3, dx), (0, 1)) * al; a = a + (255 - a) * e[..., None] * (np.array(col) / 255)
    for r, al in ((14, .32), (36, .18)):
        gl = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255 * al
        a = a + (255 - a) * gl[..., None] * (np.array(col) / 255)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); out.paste(L, (0, 0), L); return out
def tags(img, words=("睡眠用", "作業用"), x=724, y=76):
    """睡眠用・作業用の札（持ち主 12/21「睡眠作業用とかは入れて。初見でもクリックしたくなるような」）"""
    d = ImageDraw.Draw(img); f = ImageFont.truetype(MIN, 34)
    for w_ in words:
        tw = d.textlength(w_, font=f); d.rounded_rectangle((x, y, x + tw + 36, y + 56), 28, fill=(240, 214, 160))
        d.text((x + 18 + tw / 2, y + 29), w_, font=f, fill=(20, 16, 36), anchor="mm"); x += tw + 52
def _w(s_, sz, tr):
    f = ImageFont.truetype(MIN if sz >= 40 else MINM, sz); d = ImageDraw.Draw(Image.new("L", (1, 1))); w = 0
    for i, c in enumerate(s_):
        nx = s_[i + 1] if i + 1 < len(s_) else ""; k = tr - (sz * .10 if kata(c) and kata(nx) else 0)
        w += d.textlength(c, font=f) + (k if nx else 0)
    return w
def seal(img, x=1139, y=150):
    """音量の表示（持ち主 12/21「格というかモンドセレクション金賞効果を狙いたい」）。実測 -16.2 LUFS（ebur128）。14選の札の真下"""
    d = ImageDraw.Draw(img); f1 = ImageFont.truetype(MIN, 28); f2 = ImageFont.truetype(MINM, 13)
    d.line((x - 75, y, x + 75, y), fill=(232, 200, 140), width=1)
    d.text((x, y + 24), "−16 LUFS", font=f1, fill=(240, 214, 160), anchor="mm")
    d.text((x, y + 50), "LOUDNESS NORMALIZED", font=f2, fill=(200, 180, 140), anchor="mm")
    d.line((x - 75, y + 64, x + 75, y + 64), fill=(232, 200, 140), width=1)
def make_cosmic(kind):
    X = 716                                                                                   # 文字の左はし（絵とぶつからない位置）
    # ジャンプ率（持ち主 12/21「ジャンプ率意識して」）：効能のいちばん強い語だけをとても大きく、ほかは小さく
    # 12/21「やりすぎ」→ 語は割らずに2行。主役の行だけ大きく、上の行と下の小見出しは控えめ
    if kind == "L":                                                                          # 12/21 持ち主「頭が空っぽやめて」「見て気持ちいい／カノン進行」を大きいタイトルに
        img = cosmic_base("build_thumb/c14/orb100_33.5.png")
        top, hero = ("見て気持ちいい", 92), ("カノン進行", 142)
        subs = [("見るだけでストレス解消", 58, (255, 236, 200, 255))]   # 12/22 持ち主「見るだけでストレス解消みたいなのも印象的に。そう言うコメントも多い」
    elif kind == "J":
        img = cosmic_base("build_thumb/c14/orb100_33.5.png")
        top, hero = ("頭が", 80), ("空っぽになる", 102)
        subs = [("聴くだけで整う", 60, (255, 236, 200, 255)), ("耳も目も気持ちいい", 32, (206, 198, 222, 255))]
    else:
        img = cosmic_base("build_thumb/c14/orb100_28.png")
        top, hero = ("耳も目も", 80), ("気持ちいい", 118)
        subs = [("聴くだけで頭が空っぽになる", 38, (255, 236, 200, 255)), ("光の玉でカノン進行を鳴らす", 32, (206, 198, 222, 255))]
    Y0 = 336 if kind == "L" else 318
    if kind == "L": X = 686                                                          # 大きくしたぶん左へ（右はしに余白を残す）
    cap = [] if kind == "L" else [("カノン進行で全部そろう", 44, (232, 222, 242, 255), X + 4, 212, -3)]
    lines = cap + [
             (top[0], top[1], (255, 244, 222, 255), X, Y0, -top[1] * (.18 if kind == "L" else .1)),
             (hero[0], hero[1], (255, 214, 140, 255), X - 12, Y0 + hero[1] * (1.02 if kind == "L" else 1.12), -hero[1] * (.2 if kind == "L" else .14))]
    y = lines[-1][4] + 30 + subs[0][1]
    subs = subs + [("物理 ／ 数学 ／ 和音", 30, (240, 214, 160, 255))]                     # 12/21 持ち主「物理数学和音」
    for j, (t_, sz, col) in enumerate(subs):
        lines.append((t_, sz, col, X, y, -2 if sz >= 36 else -1)); y += (subs[j + 1][1] if j + 1 < len(subs) else 0) + 22
    big = [l for l in lines if l[1] >= 70]; small = [l for l in lines if l[1] < 70]
    Lb = italic(text_layer(big)); img = reverb(img, Lb)                                   # にじみは大見出しだけ
    Ls = italic(text_layer(small)); sh = np.asarray(Ls.filter(ImageFilter.GaussianBlur(3)))[..., 3] * .7
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, Image.fromarray(sh.astype(np.uint8))); img.paste(Ls, (0, 0), Ls)
    badge(img, x=1064, y=64); tags(img, y=(154 if kind == "L" else 76))   # L は札を印と同じ高さへ（12/21「睡眠用作業用だけ下げる」）
    if kind == "L": seal(img)
    return img
