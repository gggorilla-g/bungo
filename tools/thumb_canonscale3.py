# thumb_canonscale3.py — 20の音階の長尺（mPHWyM1Urds）のサムネ作り直し。chordemo の v9（明朝とゴシック同居・極端なジャンプ率・磨いた金の球）と同じ質感
# 板は本編と同じ決まり：D和声的短音階。もとの長音階から下がった音（F・B♭）の板だけ藍。球はニ短調の和音 D・F・A で、それぞれ自分の板の真上
import sys, os; sys.path.insert(0, "tools"); _a = sys.argv; sys.argv = ["x"]
import thumb_chordemo4 as T, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
C, Q, W, H, P, hx = T.C, T.Q, T.W, T.H, T.P, T.hx; G, I = T.GLD, T.IVO
KUMI = [("ど", "G", 76, 56, 122, I, 0), ("こ", "G", 76, 0, 119, I, 0), ("ま", "G", 76, 0, 122, I, 0), ("で", "G", 76, 0, 121, I, 0), ("音", "M", 126, 306, 130, I, 2), ("階", "M", 126, -1, 130, I, 2), ("を", "G", 76, 4, 122, I, 0), ("変", "G", 76, 0, 122, I, 0), ("え", "G", 76, 0, 122, I, 0), ("て", "G", 76, 0, 121, I, 0), ("も", "G", 76, 0, 122, I, 0),
        ("カ", "M", 430, 40, 486, G, 7), ("ノ", "M", 430, -22, 474, G, 7), ("ン", "M", 430, -14, 470, G, 7), ("？", "M", 400, 2, 436, G, 6),
        ("全", "G", 50, 1094, 228, I, 0), ("2", "M", 162, 1090, 362, I, 3), ("0", "M", 162, -4, 362, I, 3), ("音", "G", 78, 1092, 442, I, 0), ("階", "G", 78, 0, 442, I, 0)]
def grain(n, h, w):   # 紫檀の木目
    r = np.random.default_rng(n); y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None]; wv = x + .012 * np.sin(y * 5 + n) + .006 * np.sin(y * 17 + n * 2); g = np.zeros((h, w), np.float32)
    for f, a in ((9, .5), (23, .35), (61, .25), (140, .16)): g += a * np.sin(2 * np.pi * (f * wv + r.random()) + 1.5 * np.sin(y * r.uniform(1, 4) + r.random() * 6))
    g += cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=.8, sigmaY=40) * 2.2; return np.clip(1 + .17 * g, .45, 1.45)
def make(xc=-3.3, bw=1.3, cam=((0, -17.2, 6.6), (0, 0, 2.42)), zs=(1.10, 1.36, 1.66), R=.66, F=3500.0):
    y0, y1 = -3.2, .9; X = lambda k: xc + (k - 1) * bw; low = {3, 6}; F_, Q.F0 = Q.F0, F; zt = lambda k: .22 if k in low else .34     # 板 k：C# D E F G A Bb C#
    box = [((X(k) - bw * .455, y0, .02), (X(k) + bw * .455, y1, zt(k)), hx("4a6fb0") if k in low else hx("a4552c"), 0) for k in range(-1, 10)]; sph = [(X(k), -2.05, z, R, T.C.lp(T.GOLD, T.AMB, .6), 0) for k, z in zip((1, 3, 5), zs)]
    im, c = C.ren(cam, (hx("100c0c"), hx("050404"), 1.02, .30), sph, box); pr = [P(c, q[:3]) for q in sph]; yb = P(c, (0, y1, .34))[1]
    quad = [np.float32([P(c, (X(k) + sx * bw * .455, y, zt(k)))[:2] for sx, y in ((-1, y1), (1, y1), (1, y0), (-1, y0))]) for k in range(-1, 10)]; pin = [[P(c, (X(k), y, zt(k))) for y in (y0 + .55, y1 - .45)] for k in range(-1, 10)]; Q.F0 = F_
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for n, q in enumerate(quad):
        g = grain(n + 5, 700, 220); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [220, 0], [220, 700], [0, 700]]), q); t = cv2.warpPerspective(g, M, (W, H), flags=cv2.INTER_AREA); m = cv2.warpPerspective(np.ones((700, 220), np.float32), M, (W, H)); im *= (1 - m + m * np.where(m > .01, t / np.maximum(m, .01), 1))[..., None]
        sh = cv2.warpPerspective(np.tile(np.exp(-((np.linspace(-1, 1, 220) + .35) / .33) ** 2)[None], (700, 1)).astype(np.float32), M, (W, H)); im += sh[..., None] * np.array([26, 20, 14])
    for a in pin:
        for x, y, s in a: cv2.ellipse(im, (int(x), int(y)), (int(s * .075), int(s * .04)), 0, 0, 360, (196, 150, 70), -1, cv2.LINE_AA)
    kb = np.clip((yy - yb) / 5, 0, 1)[..., None]; base = np.zeros((H, W, 3), np.float32) + np.array([6, 8, 24]); base += np.exp(-(((xx - 760) / 560) ** 2 + ((yy - 300) / 270) ** 2))[..., None] * np.array([12, 15, 38]); im = im * (1.05 - .25 * np.clip((yy - 620) / 100, 0, 1) - .22 * np.clip(np.abs(xx - 640) / 640 - .5, 0, 1))[..., None]; im = im * kb + base * (1 - kb)
    for (x, y, s), l in zip(pr, "DFA"):
        im *= 1 - np.exp(-(np.maximum(0, np.hypot(xx - x - 10, yy - y - 12) - R * s) / 16) ** 1.2)[..., None] * .40; co, a = T.gold(x, y, R * s); im = im * (1 - a) + co * a; m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((x, y), l, font=ImageFont.truetype(T.FM, int(R * s * 1.12)), fill=255, anchor="mm", stroke_width=2, stroke_fill=255); m = np.asarray(m).astype(np.float32) / 255; im = im + (np.clip(np.roll(m, (2, 2), (0, 1)) - m, 0, 1) * 70)[..., None] * np.array([1, .85, .5]); im = im * (1 - m[..., None] * .94) + m[..., None] * .94 * np.array([38, 20, 6])
    print("球", [(round(a), round(b), round(R * k)) for a, b, k in pr], "板の奥", round(yb)); return T.kumi(np.clip(im, 0, 255).astype(np.uint8), KUMI)
if __name__ == "__main__":
    im = make(); os.makedirs("build_thumb/cs", exist_ok=True); Image.fromarray(im).save("build_thumb/cs/e.jpg", quality=94); S = np.full((H, 1660, 3), 255, np.uint8); S[:, :W] = im; sm = cv2.resize(im, (160, 90), interpolation=cv2.INTER_AREA); S[:90, 1290:1450] = sm; S[110:313, 1290:1650] = cv2.resize(im, (360, 203), interpolation=cv2.INTER_AREA); Image.fromarray(S).save("build_thumb/cs/sheet_e.jpg", quality=90)
