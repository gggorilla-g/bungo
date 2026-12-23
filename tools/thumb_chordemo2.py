# 「たった3つの音」のサムネ 作り直し3案。A＝明／暗、B＝大きい3つの球、C＝半音だけ下がる
import sys; sys.argv = ["x", "i"]; sys.path.insert(0, "tools")
import numpy as np, cv2, chordemo2 as C
from PIL import Image, ImageDraw, ImageFont
W, H = 1280, 720; B = "bigface/fonts/ZenOldMincho-Bold.ttf"; IV = (255, 250, 238); DK = (34, 24, 38); hx = C.hx; O, Y, G, V = C.NC[0], C.NC[4], C.NC[7], C.NC[3]
def ren(sph, box, bg, cam=((0, -9, 3.0), (0, 0, 1.2)), w=W): im, c = C.ren(cam, C.envof(bg), sph, box); im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); return im
def mask(s, sz, cx, cy, tr=.92, st=0, kana=None):
    f = ImageFont.truetype(B, sz); xs = [0.]
    for i, c in enumerate(s[:-1]): xs.append(xs[-1] + sz * (tr if not kana else kana[i]))
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); x0 = cx - xs[-1] / 2; [d.text((x0 + p, cy), c, font=f, fill=255, anchor="mm", stroke_width=st, stroke_fill=255) for p, c in zip(xs, s)]; return np.asarray(m)
def put(im, s, sz, cx, cy, col=IV, edge=DK, e=8, **k):
    m = mask(s, sz, cx, cy, **k)
    if e: q = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(2, (2 * e + 1,) * 2)), (0, 0), 1)[..., None] / 255.; im = im * (1 - q) + np.array(edge) * q
    m = m[..., None] / 255.; return (im * (1 - m) + np.array(col) * m).astype(np.uint8)
def lp(c, a=.9): return C.lp(C.WHT, c, a)
def A():
    o = []
    for k, (bg, mid, z) in enumerate(((C.YEL, Y, 4), (C.PUR, V, 3))):
        sph, box = [], []
        for x, n, c in ((-1.45, 0, O), (0, z, mid), (1.45, 7, G)): h = .22 + .15 * n; box.append(((x - .5, -.5, -.1), (x + .5, .5, h), C.lp(C.WHT, bg, .35), 0)); sph.append((x, 0, h + .56, .56, lp(c), .12))
        o.append(ren(sph, box, bg, ((0, -10.5, 2.6), (0, 0, 2.05)))[:, 320:960])
    im = np.hstack(o); im = put(im, "明", 330, 320, 185, IV, DK, 10, st=3); im = put(im, "暗", 330, 960, 185, IV, DK, 10, st=3); return im
def B_():
    sph = [(x, 0, 1.12, 1.12, lp(c), .14) for x, c in ((-2.45, O), (0, Y), (2.45, G))]; im = ren(sph, [], C.CHA, ((0, -10.2, 2.2), (0, 0, 1.75)))
    im = put(im, "3つの音で", 150, 640, 105, IV, DK, 8, st=2); im = put(im, "感情が変わる", 178, 640, 268, (255, 214, 84), DK, 9, st=2)
    for x, s in ((352, "ド"), (640, "ミ"), (928, "ソ")): im = put(im, s, 150, x, 512, IV, DK, 5, st=2)
    return im
def D():
    sph, box = [], []
    for x, n, c in ((-2.5, 0, O), (0, 3, V), (2.5, 7, G)): h = .2 + .13 * n; box.append(((x - .85, -.7, -.1), (x + .85, .7, h), C.lp(C.WHT, C.PUR, .35), 0)); sph.append((x, 0, h + .9, .9, lp(c), .12))
    im = ren(sph, box, C.PUR, ((0, -10.8, 2.6), (0, 0, 2.1))); im = put(im, "半音だけ下げると", 104, 640, 80, IV, DK, 7, st=2); im = put(im, "暗くなる", 210, 640, 232, (255, 214, 84), DK, 10, st=3); return im
R = []
for n, f in (("a", A), ("b", B_), ("c", D)):
    im = Image.fromarray(f()); im.save(f"build_thumb/ce/{n}.jpg", quality=93); S = Image.new("RGB", (1660, 720), "white"); S.paste(im, (0, 0)); S.paste(im.resize((360, 203), Image.LANCZOS), (1290, 0)); S.paste(im.resize((168, 94), Image.LANCZOS), (1290, 230)); R.append(np.asarray(S))
Image.fromarray(np.vstack(R)).save("build_thumb/ce/sheet2.jpg", quality=88)
