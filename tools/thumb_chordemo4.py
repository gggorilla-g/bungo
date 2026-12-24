# thumb_chordemo4.py — 「そもそもコードって何？」サムネ5案（持ち主の指示書 12/24）。左＝Cメジャー（暖色）、右＝Cマイナー（寒色）、下に鍵盤、ゴシック極太
import sys; sys.argv = ["x", "i"]; sys.path.insert(0, "tools")
import numpy as np, cv2, math, chordemo2 as C
from PIL import Image, ImageDraw, ImageFont
Q = C.Q; W, H = 1280, 720; K = W / Q.W; FB = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"; hx = C.hx
NAVY, NAVY2 = hx("0d1230"), hx("05071a"); GOLD, AMB, ORG = hx("ffc93c"), hx("ffa62b"), hx("ff7a3c"); BLU, VIO, CYA = hx("5b7cff"), hx("9a6bff"), hx("4fc3ff"); YEL = (255, 214, 40); WH = (255, 255, 255)
ZUN = "/mnt/user-data/outputs/thumb_solar/assets/zunda_驚き_2_0.png"; MET = "/mnt/user-data/outputs/thumb_canon2/metan.png"
KW = .62; WI = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}
def kx(n, x0):
    o, p = divmod(n, 12); return x0 + ((WI[p] if p in WI else WI[p - 1] + .5) + 7 * o + .5) * KW, p not in WI
def keys(x0, noct, lit, y0=-2.3, y1=-.3):
    b = []
    for o in range(noct):
        for p in range(12):
            n = o * 12 + p; x, bl = kx(n, x0); c = lit.get(n)
            if not bl: b.append(((x - KW / 2 + .02, y0, -.2), (x + KW / 2 - .02, y1, .26), c if c is not None else hx("f4f1ea"), .55 if c is not None else .12))
            else: b.append(((x - KW * .28, y0 + .85, -.2), (x + KW * .28, y1, .50), c if c is not None else hx("2a2a33"), .6 if c is not None else 0))
    return b
def render(sph, box, cam, bg=NAVY):
    im, c = C.ren(cam, (bg, NAVY2, .50, .30), sph, box); g = cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA); m = np.clip(g.astype(np.float32).max(2, keepdims=True) - 150, 0, 105) / 105; gl = cv2.GaussianBlur((g * m).astype(np.uint8), (0, 0), 9); im = cv2.add(im, cv2.resize(cv2.convertScaleAbs(gl, alpha=.42), (Q.W, Q.H))); return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA), c
def P(c, p): x, y, s = Q.project(c, np.array([p], float)); return float(x[0]) * K, float(y[0]) * K, float(s[0]) * K
def text(im, s, sz, cx, cy, cols, st=10, tr=-.02, anchor="m"):
    f = ImageFont.truetype(FB, sz, index=0); ws = [f.getlength(ch) + sz * tr for ch in s]; x = cx - sum(ws) / 2 if anchor == "m" else cx; m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); L = []
    for ch, w in zip(s, ws): d.text((x, cy), ch, font=f, fill=255, anchor="lm"); L.append((x, w)); x += w
    a = np.asarray(m); e = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(2, (2 * st + 1,) * 2)), (0, 0), 1.2)[..., None] / 255.; sh = cv2.GaussianBlur(np.roll(np.asarray(m), (8, 0), (0, 1)), (0, 0), 10)[..., None] / 255.; im = im * (1 - .55 * sh); im = im * (1 - e) + np.array((6, 8, 24)) * e
    for (x0, w), col in zip(L, cols if isinstance(cols, list) else [cols] * len(s)): q = np.zeros((H, W, 1), np.float32); a0, a1 = int(max(0, x0 - 2)), int(min(W, x0 + w + 2)); q[:, a0:a1, 0] = a[:, a0:a1] / 255.; im = im * (1 - q) + np.array(col) * q
    return im.astype(np.uint8)
def arrow(im, a, b, col=WH, w=26):
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); u = d / L; n = np.array([-u[1], u[0]]); hd = w * 1.55; pts = np.array([a + n * w / 2, b - u * hd + n * w / 2, b - u * hd + n * w * 1.25, b, b - u * hd - n * w * 1.25, b - u * hd - n * w / 2, a - n * w / 2])
    for cc, k in (((6, 8, 24), 9), (col, 0)):
        q = pts.copy()
        if k: cv2.polylines(im, [np.round(q * 16).astype(np.int32)], True, cc, k * 2, cv2.LINE_AA, 4)
        cv2.fillPoly(im, [np.round(q * 16).astype(np.int32)], cc, cv2.LINE_AA, 4)
def chara(im, path, h, x, y, flip=False):
    p = Image.open(path).convert("RGBA"); p = p.resize((int(p.width * h / p.height), h), Image.LANCZOS); p = p.transpose(Image.FLIP_LEFT_RIGHT) if flip else p; a = np.asarray(p).astype(np.float32); al = a[..., 3]; ed = cv2.GaussianBlur(cv2.dilate(al, cv2.getStructuringElement(2, (9, 9))), (0, 0), 1); x, y = int(x), int(y); x = min(x, W - p.width); cut = max(0, -x); a = a[:, cut:]; al = al[:, cut:]; ed = ed[:, cut:]; x = max(0, x); p = p.crop((cut, 0, p.width, p.height)); y1 = min(H, y + h); hh = y1 - y; r = im[y:y1, x:x + p.width].astype(np.float32); e = ed[:hh, :, None] / 255; r = r * (1 - e) + 255 * e; q = al[:hh, :, None] / 255; r = r * (1 - q) + a[:hh, :, :3] * q; im[y:y1, x:x + p.width] = r.astype(np.uint8)
def chord(x0, mid, cols, zb=1.55, r=.46, dz=.17, e=.55, y=-.15): return [(kx(n, x0)[0], y, zb + dz * n, r, c, e) for n, c in zip((0, mid, 7), cols)]
WARM, COOL = [ORG, GOLD, AMB], [BLU, VIO, CYA]
def base(cam=((0, -11.6, 4.3), (0, 0, 1.9)), xl=-4.55, xr=.21, arrow_=True, r=.46, zb=1.55, dz=.17):
    box = keys(xl, 1, {0: ORG, 4: GOLD, 7: AMB}) + keys(xr, 1, {0: BLU, 3: VIO, 7: CYA}); sph = chord(xl, 4, WARM, zb, r, dz) + chord(xr, 3, COOL, zb, r, dz); im, c = render(sph, box, cam)
    if arrow_: xe = kx(4, xr)[0]; x3 = kx(3, xr)[0]; a = P(c, (xe + .05, -.15, zb + dz * 4 + .1)); cv2.circle(im, (int(a[0]), int(a[1])), int(r * a[2] * .98), (150, 160, 215), 3, cv2.LINE_AA); b = P(c, (x3, -.15, zb + dz * 3)); arrow(im, (b[0] + 2, b[1] - r * b[2] - 70), (b[0] + 2, b[1] - r * b[2] - 5), YEL, 26)
    return im, c
def v1():   # 指示書どおり
    im, c = base(); im = text(im, "コードの正体", 150, 640, 96, [WH] * 4 + [YEL] * 2); chara(im, ZUN, 205, -42, 520); chara(im, MET, 290, 1150, 436); return im
def v2():   # 1つの和音に寄る。まん中の玉が半音だけ下がる
    x0 = -2.17; zb, dz, r = 1.15, .2, .55; box = keys(x0, 1, {0: ORG, 3: VIO, 7: AMB}); xm = (kx(3, x0)[0] + kx(4, x0)[0]) / 2; sph = [(kx(0, x0)[0] - .5, -.15, zb, r, ORG, .5), (xm, -.15, zb + dz * 4 - .75, r, VIO, .6), (kx(7, x0)[0] + .5, -.15, zb + dz * 7, r, AMB, .5), (xm, .5, zb + dz * 4 + .62, r, C.lp(NAVY, GOLD, .5), .1)]
    im, c = render(sph, box, ((0, -9.6, 3.9), (0, 0, 2.5))); a = P(c, sph[3][:3]); b = P(c, sph[1][:3]); cv2.circle(im, (int(a[0]), int(a[1])), int(r * a[2]), (200, 190, 150), 3, cv2.LINE_AA); arrow(im, (a[0], a[1] - 14), (b[0], b[1] - r * b[2] * .2), YEL, 34)
    im = text(im, "半音だけで", 104, 640, 72, WH, 8); im = text(im, "暗くなる", 150, 640, 196, YEL, 10); return im
def v3():   # 問いかけ。左右対比＋ずんだもん
    im, c = base(); im = text(im, "コードって何？", 150, 640, 96, [WH] * 5 + [YEL] * 2); chara(im, ZUN, 205, -42, 520); return im
def v4():   # 明るい／切ない を玉の上に置く。鍵盤なしで玉を大きく
    r = .78; sph = [(x, 0, z, r, c, .55) for x, z, c in ((-4.7, 1.0, ORG), (-3.0, 1.75, GOLD), (-1.3, 2.45, AMB), (1.3, 1.0, BLU), (3.0, 1.45, VIO), (4.7, 2.45, CYA))]; im, c = render(sph, [], ((0, -11.4, 2.3), (0, 0, 2.15)))
    a = P(c, (3.0, 0, 1.75)); cv2.circle(im, (int(a[0]), int(a[1])), int(r * a[2]), (150, 160, 215), 3, cv2.LINE_AA); b = P(c, (3.0, 0, 1.45)); arrow(im, (a[0], a[1] - r * a[2] - 70), (b[0], b[1] - r * b[2] - 4), YEL, 26)
    im = text(im, "明るい", 150, 320, 100, [(255, 214, 40)] * 3, 10); im = text(im, "切ない", 150, 960, 100, [(150, 170, 255)] * 3, 10); im = text(im, "ちがいは1音だけ", 76, 640, 660, WH, 7); return im
def v5():   # 鍵盤に寄った低い目線。3つの鍵盤から玉が立ち上がる
    xl, xr = -4.55, .21; box = keys(xl, 1, {0: ORG, 4: GOLD, 7: AMB}, -2.6, -.2) + keys(xr, 1, {0: BLU, 3: VIO, 7: CYA}, -2.6, -.2); sph = chord(xl, 4, WARM, 1.5, .5, .2, .6, -.6) + chord(xr, 3, COOL, 1.5, .5, .2, .6, -.6)
    for (x, y, z, r, col, e) in list(sph): box.append(((x - .05, y - .05, .26), (x + .05, y + .05, z - r), C.lp(NAVY, col, .7), .5))
    im, c = render(sph, box, ((0, -10.2, 2.0), (0, 0, 1.9))); im = text(im, "3つの音の正体", 132, 640, 90, [YEL] + [WH] * 4 + [YEL] * 2); return im
if __name__ == "__main__":
    R = []
    for k, f in enumerate((v1, v2, v3, v4, v5)):
        im = f(); Image.fromarray(im).save(f"build_thumb/ce2/v{k + 1}.jpg", quality=93); S = np.full((H, 1660, 3), 255, np.uint8); S[:, :W] = im; S[:203, 1290:1650] = cv2.resize(im, (360, 203), interpolation=cv2.INTER_AREA); S[230:324, 1290:1458] = cv2.resize(im, (168, 94), interpolation=cv2.INTER_AREA); cv2.putText(S, str(k + 1), (1300, 480), 0, 5, (0, 0, 0), 8); R.append(S)
    Image.fromarray(np.vstack(R[:3])).save("build_thumb/ce2/s1.jpg", quality=86); Image.fromarray(np.vstack(R[3:])).save("build_thumb/ce2/s2.jpg", quality=86)
def v6(cam=((0, -12.6, 4.4), (0, 0, 2.95))):   # 持ち主のコピー「で、コードって結局／何なの？」
    im, c = base(cam, arrow_=False, r=.5); im = text(im, "で、コードって結局", 112, 640, 74, WH, 9); im = text(im, "何なの？", 196, 640, 212, YEL, 12); return im
if __name__ == "__main__":
    im = v6(); Image.fromarray(im).save("build_thumb/ce2/v6.jpg", quality=93); S = np.full((H, 1660, 3), 255, np.uint8); S[:, :W] = im; S[:203, 1290:1650] = cv2.resize(im, (360, 203), interpolation=cv2.INTER_AREA); S[230:324, 1290:1458] = cv2.resize(im, (168, 94), interpolation=cv2.INTER_AREA); Image.fromarray(S).save("build_thumb/ce2/s6.jpg", quality=88)
def v7(cam=((3.0, -8.6, 4.3), (2.6, 0, 1.6)), x0=3.2, R=.74, zs=(1.15, 1.7, 2.25), bach=(948, 158, 1.7)):   # 12/24 持ち主の修正指示：文字は左上、玉は3個で大きく（C・E・G）、鍵盤は下から見切れ、立体物のまわりだけ光
    box = keys(x0, 2, {0: GOLD, 4: GOLD, 7: GOLD}, -3.4, -.3); sph = [(kx(n, x0)[0], -.9, z, R, C.lp(GOLD, AMB, .45), .55) for n, z in zip((0, 4, 7), zs)]; im, c = C.ren(cam, (hx("141a40"), NAVY2, .60, .30), sph, box); im0 = im
    yy, xx = np.mgrid[0:Q.H, 0:Q.W].astype(np.float32); g = np.exp(-(((xx - Q.W * .66) / (Q.W * .34)) ** 2 + ((yy - Q.H * .42) / (Q.H * .46)) ** 2)); dark = np.clip(1 - im.max(2).astype(np.float32) / 90, 0, 1) * np.clip((Q.H * .66 - yy) / (Q.H * .08), 0, 1); im = np.clip(im + (g * dark)[..., None] * np.array([40, 54, 112], np.float32), 0, 255).astype(np.uint8)
    if bach:                                                                # バッハの肖像（ハウスマン 1748、権利切れ）を右上の奥に置く。玉と鍵盤は手前
        cx, cy, sc = bach; b = cv2.cvtColor(cv2.imread("assets_pd/bach_haussmann_1748.jpg"), cv2.COLOR_BGR2RGB); k = sc * Q.W / W; b = cv2.resize(b, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4); b = cv2.detailEnhance(b, sigma_s=6, sigma_r=.12) if False else b; bf = b.astype(np.float32) * np.array([.86, .90, 1.06], np.float32) * 1.05
        ox, oy = int(cx / K - 262 * k), int(cy / K - 172 * k); lay = np.zeros((Q.H, Q.W, 3), np.float32); mk = np.zeros((Q.H, Q.W), np.float32); x0_, y0_ = max(0, ox), max(0, oy); x1_, y1_ = min(Q.W, ox + b.shape[1]), min(Q.H, oy + b.shape[0]); lay[y0_:y1_, x0_:x1_] = bf[y0_ - oy:y1_ - oy, x0_ - ox:x1_ - ox]; mk[y0_:y1_, x0_:x1_] = 1
        mk *= np.clip((xx - (ox + 30 * k)) / (150 * k), 0, 1) * np.clip((Q.H * .70 - yy) / (Q.H * .16), 0, 1); obj = np.clip((im.max(2).astype(np.float32) - 70) / 40, 0, 1) * np.clip((yy - Q.H * .60) / (Q.H * .06), 0, 1); mk *= 1 - obj; im = np.clip(im * (1 - mk[..., None]) + lay * mk[..., None], 0, 255).astype(np.uint8); keep0 = im
    pr = [Q.project(c, np.array([q[:3]], float)) for q in sph]; pr = [(float(a[0]), float(b[0]), float(k[0])) for a, b, k in pr]; keep = im0.copy(); ln = im.copy()    # 3つを1本の線でつなぐ（線は玉のうしろ）
    for w, col in ((26, (120, 84, 20)), (12, (255, 214, 90))): cv2.polylines(ln, [np.round(np.array([q[:2] for q in pr]) * 16).astype(np.int32)], False, col, w, cv2.LINE_AA, 4)
    m = np.zeros(im.shape[:2], np.uint8); [cv2.circle(m, (int(round(x)), int(round(y))), int(R * k) + 1, 255, -1, cv2.LINE_AA) for x, y, k in pr]; m = (m[..., None] / 255.); im = (ln * (1 - m) + keep * m).astype(np.uint8)
    q = cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA); mm = np.clip(q.astype(np.float32).max(2, keepdims=True) - 150, 0, 105) / 105; gl = cv2.GaussianBlur((q * mm).astype(np.uint8), (0, 0), 10); im = cv2.add(im, cv2.resize(cv2.convertScaleAbs(gl, alpha=.5), (Q.W, Q.H))); im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    P_ = Image.fromarray(im); d = ImageDraw.Draw(P_)
    for (x, y, z, r, col, e), l in zip(sph, "CEG"): px, py, sc = P(c, (x, y, z)); d.text((px, py), l, font=ImageFont.truetype(FB, int(r * sc * 1.05)), fill=(74, 40, 6), anchor="mm")
    im = np.asarray(P_).copy(); im = text(im, "コードって", 104, 56, 86, WH, 8, anchor="l"); im = text(im, "何なの？", 176, 44, 244, YEL, 11, anchor="l"); return im
def flat(im, s, sz, x, cy, col, st=3, tr=-.02):   # 縁と影は最小限
    f = ImageFont.truetype(FB, sz); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for ch in s: d.text((x, cy), ch, font=f, fill=255, anchor="lm"); x += f.getlength(ch) + sz * tr
    a = np.asarray(m); e = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(2, (2 * st + 1,) * 2)), (0, 0), 1.5)[..., None] / 255. * .75; im = im * (1 - e) + np.array((6, 8, 26)) * e; q = a[..., None] / 255.; print(s, "右端", round(x)); return (im * (1 - q) + np.array(col) * q).astype(np.uint8)
def v8(xc=-3.3, kw=1.3, cam=((0, -17.2, 6.6), (0, 0, 1.98)), zs=(1.16, 1.72, 2.30), R=.72, face=(1112, 206, 1.56), F=3500.0):
    """12/24 組み直し：鍵盤は下いっぱい。玉はそれぞれ自分の鍵盤（C・E・G）の真上。左下→右中央の対角線の先にバッハ"""
    y0, y1 = -2.9, .5; box = []; wx = lambda n: xc + ((WI[n % 12] if n % 12 in WI else WI[n % 12 - 1] + .5) + 7 * (n // 12)) * kw; lit = {0, 4, 7}
    for n in range(-12, 24):
        x = wx(n); on = n in lit
        if n % 12 in WI: box.append(((x - kw / 2 + .025, y0, -.2), (x + kw / 2 - .025, y1, .30), GOLD if on else hx("fbfaf7"), .5 if on else .06))
        else: box.append(((x - kw * .29, y0 + 1.25, -.2), (x + kw * .29, y1, .62), hx("1b1b24"), 0))
    F_, Q.F0 = Q.F0, F; sph = [(wx(n), -2.05, z, R, C.lp(GOLD, AMB, .45), .5) for n, z in zip((0, 4, 7), zs)]; im, c = C.ren(cam, (hx("141a40"), NAVY2, .80, .34), sph, box); pr = [P(c, q[:3]) for q in sph]; yb = P(c, (0, y1, .62))[1]; Q.F0 = F_; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); keep = im.copy(); print("玉", [(round(x), round(y), round(R * k)) for x, y, k in pr], "鍵盤の奥", round(yb))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); above = np.clip((yb - yy) / 6, 0, 1); base_ = np.zeros((H, W, 3), np.float32) + np.array([9, 12, 36]); g = np.exp(-(((xx - 800) / 520) ** 2 + ((yy - 400) / 300) ** 2)); base_ += g[..., None] * np.array([24, 32, 78]); im = im * (1 - above[..., None]) + base_ * above[..., None]
    cx, cy, k = face; b = cv2.cvtColor(cv2.imread("assets_pd/bach_haussmann_1748.jpg"), cv2.COLOR_BGR2RGB); M = np.float32([[k, 0, cx - 262 * k], [0, k, cy - 172 * k]]); lay = cv2.warpAffine(b, M, (W, H), flags=cv2.INTER_CUBIC).astype(np.float32) * np.array([.84, .87, 1.0]); mk = cv2.warpAffine(np.ones(b.shape[:2], np.float32), M, (W, H))
    d = np.sqrt(((xx - cx) / (175 * k)) ** 2 + ((yy - cy - 30 * k) / (190 * k)) ** 2); lum = np.clip((lay.max(2) - 40) / 50, 0, 1); mk *= np.clip((1.25 - d) / .55, 0, 1) * np.clip((yb + 2 - yy) / 90, 0, 1); im = im * (1 - mk[..., None]) + lay * mk[..., None]
    m = np.zeros((H, W), np.uint8); [cv2.circle(m, (int(x * 16), int(y * 16)), int((R * s - .4) * 16), 255, -1, cv2.LINE_AA, 4) for x, y, s in pr]; m = m[..., None] / 255.
    hal = sum(np.exp(-np.maximum(0, np.hypot(xx - x, yy - y) - R * s) / 26) for x, y, s in pr)[..., None] * .22; im = im + hal * np.array([255, 176, 60]) * (1 - m); im = np.clip(im * (1 - m) + keep * m, 0, 255).astype(np.uint8); P_ = Image.fromarray(im); dr = ImageDraw.Draw(P_)
    for (x, y, s), l in zip(pr, "CEG"): dr.text((x, y), l, font=ImageFont.truetype(FB, int(R * s * 1.05)), fill=(74, 40, 6), anchor="mm")
    im = np.asarray(P_).copy(); im = flat(im, "コードって", 120, 52, 98, WH); return flat(im, "何なの？", 202, 40, 262, YEL)
FM = "bigface/fonts/ZenOldMincho-Bold.ttf"
def mincho(im, s, sz, x, cy, col, w=None, st=2, wt=0, tr=.95):   # 明朝。カタカナどうしは詰める。w を渡すと右端がそろうように字間を割りふる
    f = ImageFont.truetype(FM, sz); kata = lambda c: "ァ" <= c <= "ー"; adv = []
    for a, b in zip(s, s[1:] + " "): adv.append(sz * (.52 if a == "、" else .84 if kata(a) and kata(b) else tr))
    bb = lambda c: f.getbbox(c, anchor="lm", stroke_width=wt); l0 = bb(s[0])[0]; r1 = bb(s[-1])[2]; tot = sum(adv[:-1]) + r1 - l0; ex = 0 if w is None else (w - tot) / (len(s) - 1); m = Image.new("L", (W * 2, H * 2), 0); d = ImageDraw.Draw(m); F2 = ImageFont.truetype(FM, sz * 2); px = x - l0
    for ch, a in zip(s, adv): d.text((px * 2, cy * 2), ch, font=F2, fill=255, anchor="lm", stroke_width=wt * 2, stroke_fill=255); px += a + ex
    a = np.asarray(m.resize((W, H), Image.LANCZOS)); e = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(2, (2 * st + 1,) * 2)), (0, 0), 3)[..., None] / 255. * .6; im = im * (1 - e) + np.array((4, 5, 16)) * e; q = a[..., None] / 255.; yy = np.nonzero(a.max(1) > 99)[0]; xx = np.nonzero(a.max(0) > 99)[0]; print(s, "x", xx[0], xx[-1], "y", yy[0], yy[-1], "字間の足し", round(ex, 1)); return (im * (1 - q) + np.array(col) * q).astype(np.uint8)
def gold(x, y, r):   # 磨いた金の球（左上の窓明かり＋下の鍵盤の映りこみ）
    yy, xx = np.mgrid[0:H * 2, 0:W * 2].astype(np.float32); u = (xx / 2 + .25 - x) / r; v = -(yy / 2 + .25 - y) / r; q = u * u + v * v; z = np.sqrt(np.clip(1 - q, 0, 1)); S = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0, 1))
    rx, ry, rz = 2 * z * u, 2 * z * v, 2 * z * z - 1; li = np.array([-.52, .62, .59]); li /= np.linalg.norm(li); dif = np.clip(u * li[0] + v * li[1] + z * li[2], 0, 1); s1 = np.clip(rx * li[0] + ry * li[1] + rz * li[2], 0, 1); k = .20 + .78 * dif ** 1.1 + .26 * S(.72, .97, s1) + .55 * S(.965, .995, s1); k += .20 * S(-.25, -.62, ry) * S(-1, -.75, ry) * (.6 + .4 * np.sin(rx * 9)); k *= 1 - .45 * S(.80, 1.0, np.sqrt(q)); k += .16 * S(.90, .99, np.sqrt(q)) * np.clip(u * .8 - v * .2, 0, 1)
    c = np.clip(k, 0, 1.4)[..., None]; col = np.array([255, 190, 82], np.float32) * c ** np.array([.86, 1.06, 1.42], np.float32); col = np.where(c > 1, col + (c - 1) * 160, col); a = np.clip((1 - np.sqrt(q)) * r + .5, 0, 1).astype(np.float32); return cv2.resize(np.clip(col, 0, 255).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA), cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)[..., None]
NAVB = ((6, 8, 24), (11, 14, 34))
def v9(xc=-3.3, kw=1.3, cam=((0, -17.2, 6.6), (0, 0, 1.98)), zs=(1.16, 1.72, 2.30), R=.72, face=(1106, 214, 1.60), F=3500.0):
    """12/24 格：明朝・沈めた紺・磨いた金・象牙と黒檀。構図は v8 のまま"""
    y0, y1 = -2.9, .5; box = []; wx = lambda n: xc + ((WI[n % 12] if n % 12 in WI else WI[n % 12 - 1] + .5) + 7 * (n // 12)) * kw; lit = {0, 4, 7}
    for n in range(-12, 24):
        x = wx(n); on = n in lit
        if n % 12 in WI: box.append(((x - kw / 2 + .02, y0, -.2), (x + kw / 2 - .02, y1, .30), hx("e2a83c") if on else hx("efe6d2"), .30 if on else 0))
        else: box.append(((x - kw * .29, y0 + 1.25, -.2), (x + kw * .29, y1, .62), hx("16141a"), 0))
    F_, Q.F0 = Q.F0, F; sph = [(wx(n), -2.05, z, R, C.lp(GOLD, AMB, .6), 0) for n, z in zip((0, 4, 7), zs)]; im, c = C.ren(cam, (hx("0e1330"), hx("05071a"), .98, .30), sph, box); pr = [P(c, q[:3]) for q in sph]; yb = P(c, (0, y1, .62))[1]; Q.F0 = F_; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); kb = np.clip((yy - yb) / 6, 0, 1)[..., None]; im = im * (1.08 - .30 * np.clip((yy - 600) / 120, 0, 1) - .22 * np.clip(np.abs(xx - 700) / 640 - .45, 0, 1))[..., None] * np.array([1.04, 1.0, .92]); base_ = np.zeros((H, W, 3), np.float32) + np.array(NAVB[0]); g = np.exp(-(((xx - 780) / 470) ** 2 + ((yy - 330) / 270) ** 2)); base_ += g[..., None] * np.array(NAVB[1]); blue = np.clip((im[..., 2] - im[..., 0] - 8) / 10, 0, 1)[..., None]; im = im * (1 - blue) + np.array([7, 6, 9]) * blue; im = im * kb + base_ * (1 - kb)
    cx, cy, k = face; b = cv2.cvtColor(cv2.imread("assets_pd/bach_haussmann_1748.jpg"), cv2.COLOR_BGR2RGB); M = np.float32([[k, 0, cx - 262 * k], [0, k, cy - 172 * k]]); lay = cv2.warpAffine(b, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); sm = cv2.GaussianBlur(lay, (0, 0), 2.2); lay = np.clip(lay + .45 * (lay - sm), 0, 255); lay = 255 * np.clip(lay / 255, 0, 1) ** 1.10 * np.array([1.02, .97, .90])
    mk = np.clip((xx - (cx - 262 * k + 15 * k)) / (105 * k), 0, 1); mk = mk * mk * (3 - 2 * mk) * np.clip((yb + 2 - yy) / 10, 0, 1); im = im * (1 - mk[..., None]) + lay * mk[..., None]
    for (x, y, s), l in zip(pr, "CEG"):
        sh = np.exp(-(np.maximum(0, np.hypot(xx - x - 10, yy - y - 12) - R * s) / 16) ** 1.2)[..., None] * .42; im *= 1 - sh * (1 - .5 * kb); co, a = gold(x, y, R * s); im = im * (1 - a) + co * a
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((x, y), l, font=ImageFont.truetype(FM, int(R * s * 1.12)), fill=255, anchor="mm", stroke_width=2, stroke_fill=255); m = np.asarray(m).astype(np.float32) / 255; lo = np.roll(m, (2, 2), (0, 1)); im = im + (np.clip(lo - m, 0, 1) * 70)[..., None] * np.array([1, .85, .5]); im = im * (1 - m[..., None] * .94) + m[..., None] * .94 * np.array([38, 20, 6])
    return kumi(np.clip(im, 0, 255).astype(np.uint8))
IVO, GLD = (248, 243, 230), (248, 204, 82)
# 1文字ずつ、墨の外形で置く：(字, 書体 M明朝/G極太ゴシック, 大きさ, 左端x, 下端y, 色, 太らせ)。x が None なら前の字の右端＋詰め
KUMI = [("で", "G", 46, 52, 70, IVO, 0), ("、", "G", 46, 1, 72, IVO, 0), ("結", "G", 62, 50, 138, IVO, 0), ("局", "G", 62, 1, 138, IVO, 0),
        ("コ", "M", 204, 180, 146, IVO, 4), ("ー", "M", 204, -4, None, IVO, 4), ("ド", "M", 204, -6, 178, IVO, 4), ("っ", "G", 60, 546, 164, IVO, 0), ("て", "G", 60, 0, 164, IVO, 0),
        ("何", "M", 318, 44, 446, GLD, 5), ("な", "G", 100, 5, 352, GLD, 0), ("の", "G", 100, 0, 350, GLD, 0), ("？", "M", 246, 2, 364, GLD, 4)]
def kumi(im, K=None):
    m0 = {}; x = 0; box = []
    for ch, ft, sz, dx, yb, col, wt in (K or KUMI):
        f = ImageFont.truetype(FM if ft == "M" else FB, sz * 2); tate = ch == "|"; t_ = Image.new("L", (sz * 4, sz * 4), 0); ImageDraw.Draw(t_).text((sz, sz), "ー" if tate else ch, font=f, fill=255, stroke_width=wt * 2, stroke_fill=255); t_ = t_.crop(t_.getbbox()); t_ = t_.transpose(Image.TRANSPOSE) if tate else t_; l, t, (r_, b) = 0, 0, t_.size; absx = dx > 30; x = dx if absx else x + dx; h = (b - t) / 2
        if yb is None: y_ = box[-1][3] - (box[-1][3] - box[-1][1]) / 2 + h / 2
        else: y_ = yb
        m = m0.setdefault(col, Image.new("L", (W * 2, H * 2), 0)); z_ = Image.new("L", m.size, 0); z_.paste(t_, (int(round(x * 2)), int(round(y_ * 2 - b)))); m.paste(255, (0, 0), z_); box.append((x, y_ - h, x + (r_ - l) / 2, y_)); print(ch, [round(v) for v in box[-1]], end=" "); x = box[-1][2]
    print(); A_ = {c: np.asarray(m.resize((W, H), Image.LANCZOS)) for c, m in m0.items()}; al = np.maximum.reduce(list(A_.values())); e = cv2.GaussianBlur(cv2.dilate(al, cv2.getStructuringElement(2, (5, 5))), (0, 0), 4)[..., None] / 255. * .55; im = im * (1 - e) + np.array((4, 5, 16)) * e
    for c, a in A_.items(): q = a[..., None] / 255.; im = im * (1 - q) + np.array(c) * q
    return im.astype(np.uint8)

KS = {   # 組み方ちがい（12/24 持ち主「この感じでもう何案か」）
 "a": [("で", "G", 42, 50, 62, IVO, 0), ("、", "G", 42, 1, 64, IVO, 0), ("結", "G", 42, 2, 62, IVO, 0), ("局", "G", 42, 0, 62, IVO, 0), ("コ", "M", 104, 190, 90, IVO, 2), ("ー", "M", 104, -2, None, IVO, 2), ("ド", "M", 104, -3, 98, IVO, 2), ("っ", "G", 42, 396, 96, IVO, 0), ("て", "G", 42, 0, 96, IVO, 0),
       ("何", "M", 372, 40, 446, GLD, 6), ("な", "G", 72, 2, 350, GLD, 0), ("の", "G", 72, -1, 349, GLD, 0), ("？", "M", 324, 0, 364, GLD, 5)],
 "b": [("コ", "M", 312, 40, 246, GLD, 5), ("ー", "M", 312, -4, None, GLD, 5), ("ド", "M", 312, -8, 290, GLD, 5), ("で", "G", 58, 262, 78, IVO, 0), ("、", "G", 58, 1, 80, IVO, 0), ("結", "G", 78, 340, 84, IVO, 0), ("局", "G", 78, 0, 84, IVO, 0), ("っ", "G", 86, 608, 290, IVO, 0), ("て", "G", 86, 0, 290, IVO, 0),
       ("何", "M", 172, 46, 436, IVO, 3), ("な", "G", 62, 2, 428, IVO, 0), ("の", "G", 62, -1, 427, IVO, 0), ("？", "M", 160, 2, 430, IVO, 3)],
 "c": [("で", "G", 34, 806, 66, IVO, 0), ("、", "G", 34, 830, 82, IVO, 0), ("結", "G", 40, 804, 128, IVO, 0), ("局", "G", 40, 804, 168, IVO, 0), ("コ", "M", 196, 650, 142, IVO, 3), ("|", "M", 176, 706, 306, IVO, 3), ("ド", "M", 196, 672, 466, IVO, 3), ("っ", "G", 50, 594, 298, IVO, 0), ("て", "G", 50, 584, 344, IVO, 0),
       ("何", "M", 352, 240, 356, GLD, 6), ("な", "G", 86, 128, 112, GLD, 0), ("の", "G", 86, 130, 192, GLD, 0), ("？", "M", 290, 104, 432, GLD, 5)],
 "d": [("で", "G", 46, 52, 70, IVO, 0), ("、", "G", 46, 1, 72, IVO, 0), ("結", "G", 62, 50, 138, IVO, 0), ("局", "G", 62, 1, 138, IVO, 0), ("コ", "M", 204, 180, 146, IVO, 4), ("ー", "M", 204, -4, None, IVO, 4), ("ド", "M", 204, -6, 178, IVO, 4), ("っ", "G", 60, 546, 164, IVO, 0), ("て", "G", 60, 0, 164, IVO, 0),
       ("何", "M", 318, 44, 446, IVO, 5), ("な", "G", 100, 5, 352, IVO, 0), ("の", "G", 100, 0, 350, IVO, 0), ("？", "M", 246, 2, 364, (214, 52, 40), 4)]}
def an(k):
    global KUMI, NAVB
    KUMI = KS[k]; NAVB = ((13, 10, 9), (22, 17, 13)) if k == "d" else ((6, 8, 24), (11, 14, 34)); return v9(face=(1090, 236, 1.86)) if k == "d" else v9()
