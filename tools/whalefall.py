# whalefall.py — 鯨骨生物群集（ホエールフォール）の長尺の見本（持ち主 12/17「鯨の泡のやつの5時間とかで生態系が循環するアクアリウム」「クジラ死んだ方がいいな」「ぐろくなりすぎない範囲で」）
#   横 1920×1080。海を横から見た断面。生々しい絵は入れず、影と光だけで描く（肉や傷は描かない。クジラは影、骨は淡い白、生き物は小さな光の点）
#   段階（実際に知られている流れ・おおよそ）：0 生きて泳ぐ／1 沈む／2 食べに来る（数か月〜2年）／3 骨のまわりに増える（数年）／4 骨を分解する（数十年）／5 骨が住みかになる
#   いまは stills だけ（段階ごとの絵を1枚ずつ）
import math, os, sys
import numpy as np, cv2
W, H = 1920, 1080
RNG = np.random.default_rng(7)
def mix(a, b, u): return np.array(a, np.float32) * (1 - u) + np.array(b, np.float32) * u
def sea(depth):                                                    # depth 0=水面近く … 1=深海。上下のグラデーション
    y = np.linspace(0, 1, H)[:, None, None]
    top = mix((.16, .42, .62), (.012, .03, .06), depth); bot = mix((.04, .16, .30), (.004, .01, .02), depth ** .7)
    return np.broadcast_to(top * (1 - y) + bot * y, (H, W, 3)).astype(np.float32).copy()
def rays(buf, k=1.0, t=0.0):
    m = np.zeros((H, W), np.float32)
    for i in range(9):
        x0 = 200 + i * 190 + 60 * math.sin(t * .3 + i); w = 40 + 30 * (i % 3)
        cv2.fillPoly(m, [np.array([[x0 - w, 0], [x0 + w, 0], [x0 + w * 3 + 300, H], [x0 - w * 2 + 300, H]], np.int32)], .5 + .5 * ((i * 7) % 5) / 4)
    m = cv2.GaussianBlur(m, (0, 0), 30) * np.linspace(1, 0, H)[:, None] ** 1.5
    buf += (m * .16 * k)[..., None] * np.array([.7, .9, 1.0], np.float32)
def snow(buf, n, a, seed=1):                                       # マリンスノー（沈んでいく小さな粒）
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.float32)
    for x, y, s in zip(r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(.6, 1.8, n)): cv2.circle(m, (int(x * 4), int(y * 4)), int(s * 4), 1.0, -1, cv2.LINE_AA, 2)
    buf += (cv2.GaussianBlur(m, (0, 0), .8) * a)[..., None] * np.array([.8, .85, .9], np.float32)
def whale_pts(cx, cy, L, ang=0.0, tail=0.0):                       # ザトウクジラの横からの影（頭が左）
    xs = np.linspace(0, 1, 60); th = .085 * np.sin(np.pi * np.clip(xs, 0, 1) ** .55) * (1 - .6 * xs ** 2.5) + .004
    top = np.stack([xs, -th * .85 - .02 * np.sin(np.pi * xs)], 1); bot = np.stack([xs[::-1], th[::-1] * 1.0], 1)
    fl = np.array([[1.0, 0], [1.08, -.10 + tail], [1.13, -.12 + tail], [1.06, 0], [1.13, .12 + tail], [1.08, .10 + tail]])
    P = np.concatenate([top, fl, bot]) - [.5, 0]
    fin = np.array([[.16, .05], [.26, .16], [.40, .30], [.44, .32], [.40, .27], [.24, .06]]) - [.5, 0]   # ザトウクジラの長い胸びれ
    c, s = math.cos(ang), math.sin(ang); R = np.array([[c, -s], [s, c]])
    return (P * L) @ R.T + [cx, cy], (fin * L) @ R.T + [cx, cy]
def soft_poly(buf, polys, col, a, blur=2.0):
    m = np.zeros((H, W), np.float32)
    for p in polys: cv2.fillPoly(m, [(p * 8).round().astype(np.int32)], 1.0, cv2.LINE_AA, 3)
    m = cv2.GaussianBlur(m, (0, 0), blur) * a; buf[:] = buf * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]
def glow_dots(buf, pts, col, size, a):
    m = np.zeros((H, W), np.float32)
    for x, y in pts: cv2.circle(m, (int(x * 4), int(y * 4)), int(size * 4), 1.0, -1, cv2.LINE_AA, 2)
    g = cv2.GaussianBlur(m, (0, 0), size * 2.5) * 2.2 + cv2.GaussianBlur(m, (0, 0), .7)
    buf += (g * a)[..., None] * np.array(col, np.float32)
def floor(buf, y0=900):
    xs = np.arange(W); ys = y0 + 18 * np.sin(xs / 260) + 9 * np.sin(xs / 83 + 1)
    poly = np.concatenate([np.stack([xs, ys], 1), [[W, H], [0, H]]]); soft_poly(buf, [poly], (.035, .045, .05), .95, 3)
def skeleton(buf, cx, cy, L, a, col=(.78, .76, .70)):               # 骨：背骨の点・肋骨の弧・頭の骨。淡い白
    m = np.zeros((H, W), np.float32)
    for i in range(34):
        u = i / 33; x = cx - L * .5 + L * (.18 + .8 * u); y = cy - L * .02 * math.sin(math.pi * u)
        cv2.ellipse(m, (int(x * 4), int(y * 4)), (int(L * .0075 * 4 * (1.2 - .6 * u)), int(L * .0050 * 4 * (1.2 - .5 * u))), 0, 0, 360, .9, -1, cv2.LINE_AA, 2)
        if .05 < u < .45 and i % 2 == 0: cv2.ellipse(m, (int(x * 4), int((y + L * .045) * 4)), (int(L * .02 * 4), int(L * .05 * 4)), 10, 200, 340, .7, 3, cv2.LINE_AA, 2)
    hx = cx - L * .5                                                  # 頭の骨：先が細い長い形（上あご）と、下あごの細い弧
    sk = np.array([[hx + L * .17, cy - L * .018], [hx + L * .10, cy - L * .016], [hx + L * .02, cy - L * .004], [hx + L * .0, cy + L * .002], [hx + L * .03, cy + L * .008], [hx + L * .12, cy + L * .010], [hx + L * .18, cy + L * .012]])
    cv2.fillPoly(m, [(sk * 4).astype(np.int32)], .85, cv2.LINE_AA, 2)
    cv2.ellipse(m, (int((hx + L * .09) * 4), int((cy + L * .006) * 4)), (int(L * .09 * 4), int(L * .03 * 4)), 0, 15, 165, .8, 6, cv2.LINE_AA, 2)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA) if m.shape != (H, W) else m
    m = cv2.GaussianBlur(m, (0, 0), 1.2) * a; buf[:] = buf * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]
def fish(buf, cx, cy, n, spread, col, a, seed=3, size=7):
    r = np.random.default_rng(seed); polys = []
    for _ in range(n):
        x, y = cx + r.normal(0, spread), cy + r.normal(0, spread * .4); d = 1 if r.random() < .5 else -1; s = size * r.uniform(.7, 1.3)
        polys.append(np.array([[x - d * s, y], [x, y - s * .35], [x + d * s * .7, y], [x + d * s * 1.1, y - s * .3], [x + d * s * 1.1, y + s * .3], [x + d * s * .7, y], [x, y + s * .35]]))
    soft_poly(buf, polys, col, a, 1.0)
def lamp(buf, cx, cy, rx, ry, a):                                  # 深海のぼんやりした明るさ（生き物の光がつくる、ということにせず、見やすさのための淡い光）
    yy, xx = np.mgrid[0:H, 0:W]; m = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)); buf += (m * a)[..., None].astype(np.float32) * np.array([.25, .35, .45], np.float32)
def frame(stage):
    if stage == 0:
        b = sea(.05); rays(b, 1.0); snow(b, 260, .05)
        p, f = whale_pts(1000, 480, 760, .03, .02); soft_poly(b, [p, f], (.03, .10, .16), .85, 4)
        glow_dots(b, [(560 + 40 * math.sin(i), 380 - i * 38) for i in range(9)], (.6, .8, .9), 3, .25)
        txt = "泳ぐ"
    elif stage == 1:
        b = sea(.45); rays(b, .35); snow(b, 500, .07)
        p, f = whale_pts(960, 560, 700, .35, .0); soft_poly(b, [p, f], (.02, .05, .08), .75, 7)
        txt = "沈む"
    elif stage == 2:
        b = sea(1.0); lamp(b, 960, 760, 900, 380, .10); snow(b, 900, .09); floor(b, 820)
        p, f = whale_pts(960, 770, 1300, .0, .0); soft_poly(b, [p, f], (.05, .06, .07), .85, 5)
        fish(b, 960, 700, 90, 330, (.16, .19, .21), .8, 3, 12)
        txt = "食べに来る（数か月〜2年）"
    elif stage == 3:
        b = sea(1.0); lamp(b, 960, 760, 900, 380, .10); snow(b, 900, .09); floor(b, 820)
        p, f = whale_pts(960, 780, 1300, .0, .0); soft_poly(b, [p, f], (.05, .06, .07), .35, 6); skeleton(b, 960, 772, 1300, .55)
        glow_dots(b, RNG.uniform([300, 700], [1650, 830], (420, 2)), (.9, .6, .5), 1.4, .35)
        txt = "骨のまわりに増える（数年）"
    elif stage == 4:
        b = sea(1.0); lamp(b, 960, 760, 900, 380, .10); snow(b, 900, .08); floor(b, 820); skeleton(b, 960, 772, 1300, .85)
        glow_dots(b, RNG.uniform([300, 720], [1650, 820], (800, 2)), (.95, .45, .45), 1.1, .4)
        m = np.zeros((H, W), np.float32); cv2.ellipse(m, (960, 825), (900, 40), 0, 0, 360, 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 14)
        b += (m * .10)[..., None] * np.array([.9, .95, .8], np.float32)        # 細菌のマット（白くぼんやり）
        txt = "骨を分解する（数十年）"
    else:
        b = sea(1.0); lamp(b, 960, 760, 900, 380, .12); snow(b, 900, .08); floor(b, 820); skeleton(b, 960, 772, 1300, .6, (.55, .55, .5))
        glow_dots(b, RNG.uniform([300, 620], [1650, 820], (300, 2)), (.6, .9, .8), 2.2, .35)
        glow_dots(b, RNG.uniform([300, 680], [1650, 820], (90, 2)), (.95, .7, .9), 3.4, .3)
        fish(b, 900, 560, 30, 260, (.3, .4, .45), .5, 9, 11)
        txt = "骨が住みかになる"
    return np.clip(b, 0, 1), txt
if __name__ == "__main__":
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs("build_whalefall", exist_ok=True); ims = []
    for s in range(6):
        b, txt = frame(s); im = Image.fromarray((b * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.text((60, 1000), f"{s}  {txt}", font=ImageFont.truetype("bigface/fonts/ZenOldMincho-Medium.ttf", 36), fill=(200, 200, 200)); im.save(f"build_whalefall/st_{s}.jpg", quality=88); ims.append(im.resize((640, 360)))
    sh = Image.new("RGB", (1920, 720)); [sh.paste(im, ((k % 3) * 640, (k // 3) * 360)) for k, im in enumerate(ims)]; sh.save("build_whalefall/sheet.jpg", quality=88); print("build_whalefall/sheet.jpg")
