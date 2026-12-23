# thumb_canonscale.py — 長尺 canonscale のサムネ2案（明朝・字を詰める・絵は動画と同じコードから描く）
import sys; sys.argv = ["x", "none"]; sys.path.insert(0, "tools")
import numpy as np, cv2, os
from PIL import Image, ImageFilter
import canonscale as C, thumb_compile14 as TC
os.makedirs("build_thumb/cs", exist_ok=True); W, H = 1280, 720; C.setup()
C.text_layer = lambda k, s, c: Image.new("RGBA", (C.W, C.H), (0, 0, 0, 0)); C.layer.cache_clear()
def KA(x, y, sz, c, t, adv):
    out = []
    for q, g in enumerate(t): out.append((g, sz, c, x, y, 0)); x += sz * adv[q] if q < len(adv) else 0
    return out
def fr(r, tr): return C.frame(int((C.INTRO + C.CYC * r + tr) * C.FPS))
WARM, GOLD, SUB = (255, 236, 200, 255), (255, 214, 128, 255), (222, 206, 180, 255)
def fin(img, lines):
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); L = TC.text_layer(lines); a = np.asarray(L.filter(ImageFilter.GaussianBlur(8)))[..., 3] * .8
    im = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), im, Image.fromarray(a.astype(np.uint8))); im.paste(L, (0, 0), L); return im
def lift(a, k=1.35): return np.clip(a.astype(np.float32) * k, 0, 255)
def A():
    f = fr(20, 7.3)[232:882, 60:1160]; f = cv2.resize(f, (1218, 720), interpolation=cv2.INTER_AREA); b = np.zeros((H, W, 3), np.float32) + np.array([24, 16, 11]); x = lift(f)[:, :720]
    g = np.clip((720 - np.arange(720)) / 90, 0, 1)[None, :, None]; b[:, :720] = b[:, :720] * (1 - g) + x * g
    for q, s in enumerate((0, 6, 15, 19)):                                   # 形が変わっていくようす
        cx, cy = 800 + 124 * q, 560; b = b.astype(np.uint8).copy(); cv2.circle(b, (cx, cy), 54, (92, 62, 38), -1, cv2.LINE_AA); C.ghost(b, C.KN[s], (255, 236, 200) if q == 0 else (150, 196, 236), 3, r=43, cx=cx, cy=cy, sh=False)
    return fin(b, [("どこまで", 136, WARM, 736, 236, -24), *KA(728, 412, 184, GOLD, "カノン？", (.68, .66, .74)), ("20の音階で鳴らす", 42, SUB, 746, 474, -2)])
def B():
    f = fr(16, 9.4)[262:764, 1289:1791]; f = cv2.resize(f, (860, 860), interpolation=cv2.INTER_CUBIC); b = np.zeros((H, W, 3), np.float32) + np.array([24, 16, 11]); yy, xx = np.mgrid[0:860, 0:860]; m = np.clip((424 - np.hypot(xx - 430, yy - 430)) / 2, 0, 1)[..., None]
    y0 = 70; r = b[:, 0:790]; r[:] = r * (1 - m[y0:y0 + 720, 70:860]) + lift(f, 1.25)[y0:y0 + 720, 70:860] * m[y0:y0 + 720, 70:860]
    return fin(b, [*KA(738, 250, 136, WARM, "カノンの", (.68, .66, .84)), ("音階を変える", 100, GOLD, 738, 388, -14), ("どこまでカノンに聞こえる？", 38, SUB, 742, 470, -2)])
S = Image.new("RGB", (1660, 1460), "white")
for i, (n, fn) in enumerate((("a", A), ("b", B))):
    im = fn(); im.save(f"build_thumb/cs/{n}.jpg", quality=93); S.paste(im, (0, i * 740)); S.paste(im.resize((360, 203), Image.LANCZOS), (1290, i * 740))
S.save("build_thumb/cs/sheet.jpg", quality=88)
