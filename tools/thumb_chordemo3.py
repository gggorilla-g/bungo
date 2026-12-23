# thumb_chordemo3.py — 「たった3つの音」のサムネ。持ち主が通した canonscale のサムネC（色板をびっしり＋まん中に大きな問い）と同じ型。python3 tools/thumb_chordemo3.py <小さい字> <大きい字> <出力名>
import sys; sys.argv_ = sys.argv; sys.argv = ["x", "none"]; sys.path.insert(0, "tools")
import numpy as np, colorsys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import canonscale as C
NM = "メジャー マイナー ディミニッシュ オーギュメント sus4 sus2 メジャーセブンス 半音 セブンス トライトーン カノン進行 王道進行 ツーファイブワン トニック ドミナント サブドミナント 完全5度 オクターブ マイナーセブンス 周波数比".split(); A1, A2, OUT = sys.argv_[1:4]
T = C.T; W, H = 1280, 720; B = "bigface/fonts/ZenOldMincho-Bold.ttf"; F = lambda s: ImageFont.truetype(B, s); kata = lambda c: "ァ" <= c <= "ー"
def word(s, sz, tr=.93, kt=.80):
    """1語の濃さの絵（カタカナどうしは強く詰める）"""
    f = F(sz); x = sz * .1; ps = []
    for j, c in enumerate(s):
        ps.append(x); n = s[j + 1] if j + 1 < len(s) else ""; x += sz * (f.getlength(c) / sz + .05 if c.isascii() and c.isalnum() and len(s) > 3 else kt if kata(c) and (kata(n) or n == "？") else tr)
    m = Image.new("L", (int(x + sz * .15), int(sz * 1.3)), 0); d = ImageDraw.Draw(m); [d.text((p, sz * .65), c, font=f, fill=255, anchor="lm", stroke_width=max(1, sz // 55), stroke_fill=255) for c, p in zip(s, ps)]; return m
def hue(u): return tuple(int(v * 255) for v in colorsys.hsv_to_rgb((.135 - .60 * u) % 1, .80 - .12 * u, .98))   # ずれが大きいほど 黄→橙→赤→紫→青
def plank(i, sz=54, h=74):
    m = word(NM[i], sz); w = m.width + 22; p = T.wood_stack(w, h, 1, seed=300 + i, gap=0); g = p[..., :3].mean(2, keepdims=True); g = g / g.mean(); c = np.array(hue(i / 19), np.float32) / 255
    rgb = np.clip(c * (.62 + .38 * g ** 1.6), 0, 1); im = Image.fromarray((np.dstack([rgb, p[..., 3]]) * 255).astype(np.uint8), "RGBA"); dark = i < 9 or i >= 18
    im.paste((34, 16, 8) if dark else (255, 250, 238), (11, (h - m.height) // 2), m); return im
def drop(img, im, x, y, a=0, sh=9):
    im = im.rotate(a, Image.BICUBIC, expand=True); s = Image.new("RGBA", im.size, (0, 0, 0, 0)); s.putalpha(im.getchannel("A").point(lambda v: int(v * .65))); q = Image.new("RGBA", img.size, (0, 0, 0, 0)); q.paste(s, (int(x + 5), int(y + sh))); img.alpha_composite(q.filter(ImageFilter.GaussianBlur(5))); q = Image.new("RGBA", img.size, (0, 0, 0, 0)); q.paste(im, (int(x), int(y))); img.alpha_composite(q)
def make():
    bg = T.wood_stack(W, 120, 6, seed=77, gap=3, tones=(np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))); img = Image.fromarray((np.dstack([bg[..., :3] * bg[..., 3:4] * .55, np.ones((H, W))]) * 255).astype(np.uint8), "RGBA")
    P = [plank(i) for i in range(20)]; rows = [[0, 7, 1, 10], [8, 4, 3, 9, 11], [5, 6, 12], [13, 14, 15, 17], [16, 18, 2, 19]]
    ys = [4, 84, 0, 560, 640]; rows = [[0, 1, 2, 3, 8], [4, 5, 11, 9], [], [6, 13, 12, 17], [14, 15, 16, 18, 19]]; left = [7, 10]
    ys = [6, 88, 0, 552, 636]; rng = np.random.default_rng(4)
    for r, (row, y) in enumerate(zip(rows, ys)):
        if not row: continue
        lim = W - 20 - (120 if r == 4 else 0); ws = sum(P[i].width for i in row); k = min(1.12, (lim - 8 * (len(row) - 1)) / ws); x = 10; gap = (lim - ws * k) / max(1, len(row) - 1)
        for i in row: q = P[i].resize((int(P[i].width * k), int(P[i].height * min(k * 1.06, 1.08))), Image.LANCZOS); drop(img, q, x, y + (78 - q.height) / 2, rng.uniform(-1.6, 1.6)); x += q.width + gap
    for j, i in enumerate(left): drop(img, P[i], (14, W - P[i].width - 14)[j], (178, 178)[j], (2, -2)[j])
    # まん中の問い
    def big(s, sz, x, y, c, st):
        m = word(s, sz, .86, .80); pad = st + 6; M = Image.new("L", (m.width + 2 * pad, m.height + 2 * pad), 0); M.paste(m, (pad, pad)); o = Image.fromarray(np.asarray(__import__("cv2").dilate(np.asarray(M), __import__("cv2").getStructuringElement(2, (2 * st + 1, 2 * st + 1))))).filter(ImageFilter.GaussianBlur(1)); im = Image.new("RGBA", M.size, (0, 0, 0, 0)); im.paste((20, 9, 5, 255), (0, 0), o); im.paste(c, (0, 0), M); drop(img, im, x - im.width / 2, y - im.height / 2, 0, 10); return im.width
    import cv2                                                             # 落ちるボールと糸（題のうしろ）
    yb = [300, 505, 330, 520, 300, 500, 320, 515, 305, 480]; pt = [(36 + 134 * i, yb[i]) for i in range(10)]; a_ = np.array(img); cv2.polylines(a_, [np.array(pt, np.int32)], False, (240, 226, 200, 255), 5, cv2.LINE_AA); img = Image.fromarray(a_)
    for i, (x, y) in enumerate(pt): q = Image.fromarray((np.clip(T.sprite(C.col(i), 34) * [1.12, 1.12, 1.12, 1], 0, 1) * 255).astype(np.uint8), "RGBA"); drop(img, q, x - q.width / 2, y - q.height / 2, 0, 6)
    big(A1, 128, 640, 232, (255, 246, 226, 255), 12); big(A2, 268, 690, 412, (255, 216, 60, 255), 18)
    R = 100; t = Image.new("RGBA", (4 * R, 4 * R), (0, 0, 0, 0)); d = ImageDraw.Draw(t); d.ellipse([4, 4, 4 * R - 4, 4 * R - 4], fill=(218, 40, 34, 255), outline=(255, 236, 200, 255), width=12)
    d.text((2 * R, 1.50 * R), "9", font=F(190), fill=(255, 250, 238), anchor="mm", stroke_width=3, stroke_fill=(255, 250, 238)); d.text((2 * R, 3.0 * R), "和音", font=F(98), fill=(255, 250, 238), anchor="mm", stroke_width=2, stroke_fill=(255, 250, 238)); t = t.resize((2 * R - 8, 2 * R - 8), Image.LANCZOS); drop(img, t, 16, 318, 6, 9)
    return img.convert("RGB")
im = make(); im.save(f"build_thumb/ce/{OUT}.jpg", quality=93); S = Image.new("RGB", (1660, 720), "white"); S.paste(im, (0, 0)); S.paste(im.resize((360, 203), Image.LANCZOS), (1290, 0)); S.paste(im.resize((168, 94), Image.LANCZOS), (1290, 230)); S.save(f"build_thumb/ce/sheet_{OUT}.jpg", quality=90)
