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
    import cv2
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)[450:1530, 0:1080]
    lum = a.mean(2, keepdims=True); m = np.clip((lum - 40) / 60, 0, 1); sky = np.array([8, 10, 22], np.float32)
    a = a * m + sky * (1 - m); g = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (270, 270)), (0, 0), 9), (1080, 1080)); a = np.clip(a + g * 1.1, 0, 255)
    img = np.zeros((H, W, 3), np.float32) + sky; big = cv2.resize(a, (860, 860), interpolation=cv2.INTER_AREA); img[:, :800] = big[70:70 + H, 60:860]
    xx = np.mgrid[0:H, 0:W][1]; v = np.clip((xx - 600) / 240, 0, 1)[..., None]; img = img * (1 - v) + sky * v
    return Image.fromarray(img.astype(np.uint8))
def reverb(img, L, col=(255, 200, 120)):
    """文字のにじみ：ぼかした光と、左上へ薄く伸びる残響（同じ文字を少しずつずらして薄く重ねる）"""
    a = np.asarray(img).astype(np.float32); A = np.asarray(L).astype(np.float32)[..., 3] / 255
    for k, (dx, al, bl) in enumerate(((-10, .34, 2), (-22, .22, 4), (-38, .14, 7), (-58, .08, 11))):
        e = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(bl))).astype(np.float32) / 255
        e = np.roll(e, (dx // 3, dx), (0, 1)) * al; a = a + (255 - a) * e[..., None] * (np.array(col) / 255)
    for r, al in ((18, .55), (42, .35)):
        gl = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255 * al
        a = a + (255 - a) * gl[..., None] * (np.array(col) / 255)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); out.paste(L, (0, 0), L); return out
def make_cosmic(kind):
    X = 690
    if kind == "J":
        img = cosmic_base("build_thumb/c14/orb100_33.5.png")
        lines = [("カノン進行で全部そろう", 32, (226, 214, 236, 255), X + 10, 176, -1),
                 ("頭が", 128, (255, 244, 222, 255), X, 318, -10),
                 ("空っぽになる", 110, (255, 214, 140, 255), X - 20, 452, -16),
                 ("聴くだけで整う", 50, (255, 236, 200, 255), X, 548, -4),
                 ("耳も目も気持ちいい", 28, (196, 188, 214, 255), X + 4, 606, 0)]
    else:
        img = cosmic_base("build_thumb/c14/orb100_28.png")
        lines = [("カノン進行で全部そろう", 32, (226, 214, 236, 255), X + 10, 176, -1),
                 ("耳も目も", 120, (255, 244, 222, 255), X, 318, -12),
                 ("気持ちいい", 120, (255, 214, 140, 255), X - 20, 452, -16),
                 ("聴くだけで頭が空っぽになる", 40, (255, 236, 200, 255), X, 540, -3),
                 ("光の玉でカノン進行を鳴らす", 28, (196, 188, 214, 255), X + 4, 600, 0)]
    L = italic(text_layer(lines)); img = reverb(img, L); badge(img, x=1060, y=60); return img
