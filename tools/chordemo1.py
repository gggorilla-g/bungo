# chordemo1.py — 長尺「なぜ、たった3つの音で人間の感情は変わるのか？」CHAPTER 01（冒頭の見本）
#   指示書：docs/long/chord_kanjou_shijisho.txt（持ち主 12/23）。チープにしない（動きは物のきまりから）。全文字幕は出さず、台本のテロップだけを大きく置く
#   きまり：柱の高さ＝音の高さ（半音1つ＝UNIT）。球は柱に乗る。ミの柱が半音ぶん沈むと、短三和音になる。色＝ド橙・ミ金・ソ緑青（ミ♭は青紫）
#   和音が鳴る間は声もBGMも出さない。python3 tools/chordemo1.py info|stills|audio|all → output/chordemo1.mp4
import os, sys, math, subprocess, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import chordemo_script as CS
W, H, FPS, SR = 1920, 1080, 60, 48000; BD = "build_chordemo"; os.makedirs(BD, exist_ok=True); SS = 4
def lib():
    so = f"{BD}/ce.so"; c = "tools/chordemo.c"
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", c, "-o", so, "-lm"], check=True)
    return ctypes.CDLL("./" + so)
LIB = lib(); LN = [c for c in CS.cells() if c["a"] < 30]; VO = [CS.say(c["line"], c["who"])[0] for c in LN]; D = [len(x) / SR for x in VO]
# 区間の長さは声の実測に合わせる。V0＝声の始まり（区間の頭から）
V0 = [2.35, 2.35, .15, .15, .15, .15]; LEN = [max(5.0, V0[0] + D[0] + .45), max(5.0, V0[1] + D[1] + .45), D[2] + 4.6, max(5.0, D[3] + 2.5), max(5.6, D[4] + 3.6), D[5] + 5.0]
T0 = np.concatenate([[0], np.cumsum(LEN)]); DUR = float(T0[-1]); NF = int(round(DUR * FPS))
def ss(a, b, x): u = min(1, max(0, (x - a) / (b - a))); return u * u * u * (u * (6 * u - 15) + 10)
def lp(a, b, u): return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u
hx = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0
DARK, YEL, PUR, CRE, CHA = hx("1b1a1f"), hx("f3c763"), hx("5d58a6"), hx("ece6da"), hx("2a2b30"); WHT = hx("f6f2ea"); CC, CE, CG, CF = hx("ef8a5b"), hx("f3c04a"), hx("4fae9f"), hx("7d78d6")
UNIT = .235; R0 = .46; BASE = .30; XP = (-1.75, 0.0, 1.75)
# ---------- 時刻（音と絵で共有） ----------
LAND = .85; T2 = T0[1]; SINK = (T2 + .25, T2 + .80); CH2 = T2 + .80; T3 = T0[2]; ALT = [T3 + V0[2] + D[2] + .35 + k * 1.0 for k in range(4)]; T4 = T0[3]; GLI = (T4 + V0[3] + D[3] + .35, T4 + V0[3] + D[3] + 1.05); T5 = T0[4]; ARP = [T5 + V0[4] + D[4] + .25 + k * .42 for k in range(3)]; ARC = ARP[2] + .62; T6 = T0[5]; ZOOM = (T6 + .9, T6 + V0[5] + D[5] + .35); TITLE = ZOOM[1] + .25
hits = {"C": [LAND, CH2], "E": [LAND], "Eb": [CH2], "G": [LAND, CH2]}
def pulse(t, L, d=.55): return sum(math.exp(-(t - a) / d) for a in L if t >= a)
def fall(t, i):
    """落ちてくる球の高さ（床の上の面から）。3つ同時に着地して、小さく2回はねる"""
    if t < LAND: return .5 * 11 * (LAND - t) ** 2
    u = t - LAND; o = 0
    for T, h in ((.30, .16), (.18, .05)):
        if u < T: return h * 4 * (u / T) * (1 - u / T)
        u -= T
    return 0
WK = [k - 3 for k in range(7)]; KX = lambda k: (k - 3) * .74                     # 白鍵 ドレミファソラシ
BKS = [(0, "D♭"), (1, "E♭"), (3, "G♭"), (4, "A♭"), (5, "B♭")]
def scene(t):
    """→ カメラ, 環境, 球[(x,y,z,r,色,光)], 箱[(小さい角, 大きい角, 色, 光)]"""
    sph, box = [], []
    if t < T3:                                                                 # 1・2：3つの球と柱
        lit = ss(LAND - .02, LAND + .55, t); sk = ss(*SINK, t); bg = lp(lp(DARK, YEL, lit), PUR, ss(SINK[0], SINK[1] + .35, t)); ez = 4 - sk
        for i, (st, col) in enumerate(((0, CC), (ez, lp(CE, CF, sk)), (7, CG))):
            hgt = BASE + st * UNIT; box.append(((XP[i] - .56, -.56, 0), (XP[i] + .56, .56, hgt), lp(lp(DARK * 1.6, WHT, lit), lp(PUR, WHT, .55), sk), 0)); e = pulse(t, hits[("C", "Eb" if t >= CH2 else "E", "G")[i]] if i != 1 else (hits["E"] if t < SINK[0] else hits["Eb"]), .7)
            sph.append((XP[i], 0, hgt + R0 + fall(t, i), R0, lp(WHT, col, .82 * ss(LAND, LAND + .4, t)), .55 * (1 - lit) + .06 * lit + .45 * e))
        drift = ss(0, T3, t); cam = ((-.9 + 1.5 * drift, -8.6 + .5 * drift, 3.05 - .25 * drift), (-.75, 0, 1.28)); env = (bg, lp(bg, DARK if t < LAND else bg * .80, .6), .34 + .34 * lit, .20 + .28 * lit)
    elif t < T4:                                                               # 3：長三和音と短三和音をならべる
        u = t - T3; a = ss(0, .9, u); on = [pulse(t, ALT[0::2], .5), pulse(t, ALT[1::2], .5)]; bg = lp(PUR, CRE, a)
        for s in (0, 1):
            cx = (-2.75 if s == 0 else 2.75) * a + (0 if s else 0)
            for i in range(3):
                st = (0, 4 - s, 7)[i]; col = (CC, CF if s else CE, CG)[i]; x = cx + (i - 1) * lp(1.75, 1.42, a); hgt = BASE + st * UNIT
                if s == 0: rs = ss(.05, .9, u); hgt = -1.2 + (hgt + 1.2) * rs            # 左（長三和音）は床の下から上がってくる
                r = R0 * lp(1, .93, a); mid = i == 1; e = on[s] * (.9 if mid else .35); box.append(((x - .5, -.5, min(0, hgt - .1) if s == 0 else 0), (x + .5, .5, hgt), WHT, 0)); sph.append((x, 0, hgt + r + (.0), r, lp(WHT, col, .86 if mid else .30 + .5 * min(1, on[s])), .06 + .6 * e))
        cam = (lp((.6, -8.1, 2.8), (.0, -10.4, 3.5), a), lp((-.75, 0, 1.28), (0, 0, 1.25), a)); env = (bg, bg * .93, .60, .46)
    elif t < T5:                                                               # 4：柱が鍵盤になる。ミからミ♭へ
        u = t - T4; a = ss(.05, 1.5, u); g = ss(*GLI, t); bg = lp(CRE, CRE, 1); cu = ss(.0, 1.7, u)
        dn = ss(0, .75, u)                                                      # 左の3つが鍵盤へ移り、柱と右の3つは床の下へ沈む
        if dn < 1:
            for s in (0, 1):
                for i in range(3):
                    x = (-2.75, 2.75)[s] + (i - 1) * 1.42; hgt = BASE + (0, 4 - s, 7)[i] * UNIT; box.append(((x - .5, -.5, -4), (x + .5, .5, hgt - 3.4 * dn), WHT, 0))
                    if s: sph.append((x, 0, hgt + R0 * .93 - 3.4 * dn, R0 * .93, lp(WHT, (CC, CF, CG)[i], .86 if i == 1 else .3), .06))
        for k in range(7): x = KX(k); h = -.35 + .75 * ss(.25 + .06 * abs(k - 3), 1.1 + .06 * abs(k - 3), u); box.append(((x - .35, -1.7, -.4), (x + .35, 1.7, h), WHT, .10 * g * 0))
        for k, _ in BKS: x = KX(k) + .37; h = -.35 + 1.05 * ss(.55, 1.35, u); box.append(((x - .21, -.35, -.4), (x + .21, 1.7, h), hx("2b2a2e"), 0))
        for i, (k, col) in enumerate(((0, CC), (2, CE), (4, CG))):
            x0 = -2.75 + (i - 1) * 1.42; x = lp(x0, KX(k), a); z = lp(BASE + (0, 4, 7)[i] * UNIT + R0 * .93, .40 + .30, a) + .9 * math.sin(math.pi * a); y = lp(0, -1.05, a); r = lp(R0 * .93, .30, a)
            if i == 1: x = lp(x, KX(1) + .37, g); y = lp(y, .15, g); z = z + .30 * g + .42 * math.sin(math.pi * g); col = lp(CE, CF, g)
            sph.append((x, y, z, r, lp(WHT, col, .86 if i == 1 else lp(.3, .86, a)), .08 + (.8 * pulse(t, [GLI[0], GLI[1]], .45) if i == 1 else 0)))
        cam = (lp((0, -10.4, 3.5), (.55, -3.9, 7.6), cu), lp((0, 0, 1.25), (.55, .05, .2), cu)); env = (bg, bg * .93, .60, .46)
    else:                                                                      # 5・6の前半：床と光だけ（球は粒で描く）
        u = t - T5; a = ss(0, 1.0, u); bg = lp(CRE, CHA, a); q = ss(0, .8, u)
        if q < 1:
            for k in range(7): x = KX(k); h = .40 - .39 * q; box.append(((x - .35, -1.7, -2), (x + .35, 1.7, h), lp(WHT, bg * 1.02, ss(0, .8, q)), 0))
            for k, _ in BKS: x = KX(k) + .37; h = .70 - .69 * q; box.append(((x - .21, -.35, -2), (x + .21, 1.7, h), lp(hx("2b2a2e"), bg * 1.02, ss(0, .8, q)), 0))
        m = ss(.25, 1.15, u)
        if t < T5 + 1.15:
            for i, (x0, y0, z0, col) in enumerate(((KX(0), -1.05, .70, CC), (KX(1) + .37, .15, 1.0, CF), (KX(4), -1.05, .70, CG))): an = math.pi * (.5 + 2 * i / 3); sph.append((lp(x0, .42 * math.cos(an), m), lp(y0, 0, m), lp(z0, 1.9 + .42 * math.sin(an), m), lp(.30, .34, m), lp(WHT, col, .86), .10 + .25 * m))
        if t > T6 + .55:                                                       # 粒が集まって1つの球になり、カメラがその中へ入る
            gr = ss(T6 + .55, T6 + 1.15, t); sph.append((0, 0, 1.9, .02 + .50 * gr, lp(WHT, CF, .30), .10 + .5 * ss(*ZOOM, t)))
        cam = (lp((.55, -3.9, 7.6), (0, -8.8, 2.1), ss(0, 1.15, u)), lp((.55, .05, .2), (0, 0, 1.75), ss(0, 1.15, u))); env = (bg, lp(bg, DARK, .35 * a), .60 - .10 * a, .46 - .06 * a)
        zz = ss(*ZOOM, t)
        if zz > 0: dd = 8.7 * math.exp(math.log(.56 / 8.7) * zz); cam = ((0, -dd, lp(2.1, 1.9, zz)), (0, 0, lp(1.75, 1.9, min(1, zz * 2))))
    return cam, env, sph, box
F0 = 1750.0
def camv(cam): p, q = np.array(cam[0], float), np.array(cam[1], float); f = q - p; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); return p, f, r, np.cross(r, f)
def project(c, P): p, f, r, u = c; d = P - p; z = d @ f; return W / 2 + F0 * (d @ r) / z, H / 2 - F0 * (d @ u) / z, F0 / z
def base(t):
    cam, env, sph, box = scene(t); c = camv(cam); C = np.concatenate([*c, [F0]]).astype(np.float32); s = np.array([[x, y, z, r, *col, e] for x, y, z, r, col, e in sph], np.float32).reshape(-1, 8); b = np.array([[*a, *q, *col, e] for a, q, col, e in box], np.float32).reshape(-1, 10); en = np.array([*env[0], *env[1], env[2], env[3]], np.float32); im = np.zeros((H, W, 3), np.uint8); p = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    LIB.render(im.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), W, H, 0, H, p(C), p(s), len(s), p(b), len(b), p(en), SS); return im, c, env
# ---------- 文字 ----------
FB, FJ = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"; _t = {}
def words(im, s, cx, cy, size, col, a, track=0, jp=False, dy=0):
    if a <= .004: return
    k = (s, size, track, jp)
    if k not in _t:
        f = ImageFont.truetype(FJ if jp else FB, size); d0 = ImageDraw.Draw(Image.new("L", (8, 8))); w = sum(d0.textlength(c, font=f) for c in s) + track * (len(s) - 1); m = Image.new("L", (int(w) + 40, int(size * 1.6)), 0); d = ImageDraw.Draw(m); x = 20
        for c in s: d.text((x, size * .8), c, font=f, fill=255, anchor="lm"); x += d0.textlength(c, font=f) + track
        _t[k] = np.asarray(m).astype(np.float32) / 255
    m = _t[k] * a; h, w = m.shape; M = np.float32([[1, 0, 0], [0, 1, (cy + dy) - math.floor(cy + dy)]]); m = cv2.warpAffine(m, M, (w, h))[..., None]; x0, y0 = int(cx - w / 2), int(math.floor(cy + dy) - h / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    m = m[ya - y0:yb - y0, xa - x0:xb - x0]; r = im[ya:yb, xa:xb]; r[:] = (r * (1 - m) + np.array(col) * 255 * m).astype(np.uint8)
def io(t, a, b, d=.28): return ss(a, a + d, t) * (1 - ss(b - d, b, t))
# ---------- CHORD の文字を作る小さい球 ----------
def letters():
    f = ImageFont.truetype(FB, 330); im = Image.new("L", (1500, 420), 0); d = ImageDraw.Draw(im); x = 40; owner = np.zeros((420, 1500), int)
    for i, c in enumerate("CHORD"): d.text((x, 210), c, font=f, fill=255, anchor="lm"); w = d.textlength(c, font=f); owner[:, int(x):int(x + w + 26)] = i; x += w + 26
    a = np.asarray(im) > 127; W_ = x; P = []; st = 17
    for r, yy in enumerate(range(20, 400, 15)):
        for xx in range(20 + (st // 2 if r % 2 else 0), 1480, st):
            if a[yy, xx] and a[max(0, yy - 5):yy + 6, max(0, xx - 5):xx + 6].mean() > .8: P.append((xx - W_ / 2, 210 - yy, owner[yy, xx]))
    P = np.array(P, float); rg = np.random.default_rng(4); n = len(P); s = rg.integers(0, 3, n); src = np.array([[.42 * math.cos(math.pi * (.5 + 2 * i / 3)), .42 * math.sin(math.pi * (.5 + 2 * i / 3))] for i in range(3)])[s] ; v_ = rg.normal(0, 1, (n, 3)); v_ /= np.linalg.norm(v_, axis=1)[:, None]; v_ *= .30 * rg.random(n)[:, None] ** (1 / 3)
    A = np.stack([src[:, 0], np.zeros(n), 1.9 + src[:, 1]], -1) + v_; B = np.stack([P[:, 0] / 1500 * 7.2, rg.normal(0, .03, n), 2.02 + P[:, 1] / 1500 * 7.2], -1); return A, B, s, rg.random(n), v_ * 1.25
PA, PB, PS, PR, PV = letters(); SPR = {}
def ballspr(ci, r):
    k = (ci, r)
    if k not in SPR:
        n = 2 * r + 5; y, x = np.mgrid[0:n, 0:n] - (n - 1) / 2; q = np.hypot(x, y); a = np.clip(r - q + .5, 0, 1); z = np.sqrt(np.clip(1 - (q / r) ** 2, 0, 1)); l = np.clip((-.42 * x - .62 * y) / r * .62 + z * .68, 0, 1); c = lp(WHT, (CC, CF, CG)[ci], .82); h = np.clip(l - .90, 0, 1) * 4.0; SPR[k] = ((c[None, None] * (.26 + .86 * l[..., None]) + h[..., None] * .5).clip(0, 1) * 255 * a[..., None], a[..., None])
    return SPR[k]
def grains(im, t, c):
    u = t - (T5 + 1.05); n = len(PA); T_a = PR * .35 + (PB[:, 0] + 3.6) / 7.2 * .45; k = np.array([ss(a, a + .95, u) for a in T_a]); back = ss(T6 + .02, T6 + 1.0, t); Q = PA * (1 - k[:, None]) + PB * k[:, None]; Q[:, 1] -= np.sin(np.pi * k) * (.5 + PR) * .9; bump = np.zeros(n)
    for i, a in enumerate(ARP):
        if t >= a: bump += (PS == i) * math.exp(-(t - a) / .16) * math.sin(min(math.pi, (t - a) * 13)) * .16
    if t >= ARC: bump += math.exp(-(t - ARC) / .22) * math.sin(min(math.pi, (t - ARC) * 11)) * .16
    Q[:, 2] += bump * k * (1 - back); cen = np.array([0, 0, 1.9]); th = back * 2.2 * (1 + .4 * PR); D_ = Q - cen; Q = cen + D_ * (1 - back) + PV * back
    x, y, s = project(c, Q); R = np.maximum(2, np.round(.052 * s * (1 + .0 * th) * (1 - .4 * back))).astype(int); od = np.argsort(s); 
    for i in od:
        c_, a_ = ballspr(int(PS[i]), int(R[i])); m = a_.shape[0]; xa, ya = int(round(x[i] - m / 2)), int(round(y[i] - m / 2))
        if xa < 0 or ya < 0 or xa + m > W or ya + m > H: continue
        r = im[ya:ya + m, xa:xa + m]; r[:] = (r * (1 - a_) + c_).astype(np.uint8)
def world(t):
    """球の内側：3つの音の波（周波数の比 4:4.76:5.99＝12平均律のド・ミ♭・ソ）"""
    y = np.linspace(0, 1, H)[:, None]; g = (1 - np.abs(y - .5) * 1.5).clip(0, 1); im = np.repeat(((lp(DARK * .75, CHA, .6)[None, None] * (.55 + .6 * g[..., None])) * 255), W, 1).astype(np.uint8).copy(); x = np.arange(-20, W + 21, 4.0); v = t - T6
    for d in range(6, -1, -1):
        dep = 1 + d * .42; al = .9 / dep ** 1.6 * ss(ZOOM[1] - .5 + .05 * d, ZOOM[1] + .5 + .05 * d, t)
        for i, (st, col) in enumerate(((0, CC), (3, CF), (7, CG))):
            f = 2 ** (st / 12); amp = (190 + 60 * math.sin(v * .7 + d + i)) / dep * (1 - .45 * ss(TITLE - .1, TITLE + .7, t)); yy = H / 2 + 330 * ss(TITLE - .3, TITLE + .7, t) + (i - 1) * 46 / dep + amp * np.sin(x * .0052 * f * dep ** .5 - v * 2.6 * f + d * .9) * np.exp(-((x - W / 2) / 1150) ** 2); l = np.zeros_like(im); 
            cv2.polylines(im, [np.stack([x * 16, yy * 16], -1).round().astype(np.int32)], False, tuple(int(c) for c in lp(DARK, col, al) * 255), max(1, int(round(7 / dep))), cv2.LINE_AA, 4)
    return im
def frame(fi):
    t = fi / FPS; z = ss(*ZOOM, t)
    if t < ZOOM[1] + .05:
        im, c, env = base(t)
        if t >= T5 + 1.15 and t < T6 + 1.12: grains(im, t, c)
    if t >= ZOOM[1] - .30: k = ss(ZOOM[1] - .30, ZOOM[1], t); w = world(t); im = w if k >= 1 else cv2.addWeighted(im, 1 - k, w, k, 0)
    INK, PAP = DARK, WHT
    words(im, "HAPPY？", 480, 330, 168, INK, io(t, LAND + .35, SINK[0] + .15), 6, jp=True); words(im, "SAD？", 430, 330, 168, PAP, io(t, CH2 + .35, T3 + .15), 6, jp=True)
    words(im, "たった半音。", W / 2, 130, 112, INK, io(t, T3 + 1.0, T4 + .1), 4, jp=True); words(im, "なぜ？", 1690, 400, 128, INK, io(t, T4 + 1.7, T5 + .15), 4, jp=True); words(im, "和音", W / 2, 900, 84, PAP, io(t, ARC - .1, T6 + .35), 26, jp=True)
    if t >= TITLE: a = ss(TITLE, TITLE + .7, t); words(im, "なぜ、たった3つの音で", W / 2, 400, 92, PAP, a, 2, jp=True, dy=14 * (1 - a)); a2 = ss(TITLE + .18, TITLE + .9, t); words(im, "人間の感情は変わるのか？", W / 2, 545, 118, PAP, a2, 2, jp=True, dy=14 * (1 - a2))
    return im
# ---------- 音 ----------
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def felt(m, L=4.0):
    """フェルトピアノ：倍音を少なく、打つ音をやわらかく"""
    t = np.arange(int(L * SR)) / SR; f = hz(m); x = 0
    for h in range(1, 11):
        fh = f * h * math.sqrt(1 + .00035 * h * h); x = x + .62 ** (h - 1) * abs(math.sin(math.pi * h / 7.7)) / .4 * (np.sin(2 * np.pi * fh * t) + .7 * np.sin(2 * np.pi * fh * 1.0009 * t + h)) * np.exp(-t * (.55 + .30 * h) * (f / 262) ** .4)
    rg = np.random.default_rng(m); th = np.convolve(rg.normal(0, 1, len(t)), np.ones(60) / 60, "same") * np.exp(-t / .02) * 2.2; return ((x + th) * (1 - np.exp(-t / .006)) * np.minimum(1, (L - t) / .3)).astype(np.float32) / 3
def marimba(m, L=1.4): t = np.arange(int(L * SR)) / SR; f = hz(m); return ((np.sin(2 * np.pi * f * t) * np.exp(-t / .32) + .28 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / .07) + .07 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / .02)) * (1 - np.exp(-t / .0015))).astype(np.float32)
def audio(path):
    from scipy.signal import butter, sosfilt, oaconvolve
    n = int((DUR + 1) * SR); mu, vo = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32); rg = np.random.default_rng(1)
    def add(b, x, t, g, pan=.5): i = int(round(t * SR)); m = min(len(x), n - i); b[i:i + m, 0] += x[:m] * g * math.cos(pan * math.pi / 2) * 1.41; b[i:i + m, 1] += x[:m] * g * math.sin(pan * math.pi / 2) * 1.41
    def chord(ms, t, g=.30, L=4.0): [add(mu, felt(m, L), t, g, .5 + (k - 1) * .10) for k, m in enumerate(ms)]
    MAJ, MIN = (60, 64, 67), (60, 63, 67); chord(MAJ, LAND); chord(MIN, CH2); [chord(MIN if k % 2 else MAJ, a, .30, 1.5) for k, a in enumerate(ALT)]
    L = int((GLI[1] - GLI[0] + .5) * SR); tt = np.arange(L) / SR; g = np.array([ss(0, GLI[1] - GLI[0], x) for x in tt[::64]]); p = np.interp(tt, tt[::64], 64 - g); ph = 2 * np.pi * np.cumsum(hz(p)) / SR; add(mu, ((np.sin(ph) + .25 * np.sin(2 * ph)) * np.minimum(1, tt / .03) * np.minimum(1, (tt[-1] - tt) / .4)).astype(np.float32), GLI[0], .16); add(mu, felt(64, 1.2), GLI[0], .30); add(mu, felt(63, 2.5), GLI[1], .34)
    [add(mu, felt(m, 2.0), a, .32, .5 + (k - 1) * .15) for k, (a, m) in enumerate(zip(ARP, MIN))]; chord(MIN, ARC, .28, 3.0)
    for k, m in enumerate((60, 63, 67, 72, 75, 79, 84)): add(mu, marimba(m), ZOOM[0] + (ZOOM[1] - ZOOM[0]) * (k / 7) ** .75, .10 + .02 * k, .35 + .05 * k)     # 上がっていく音
    chord((48, 60, 64, 67, 72), TITLE, .26, 4.5); [add(mu, marimba(m), TITLE + .16 * k, .13, .4 + .06 * k) for k, m in enumerate((72, 76, 79, 84))]
    for c, x, t0, v0 in zip(LN, VO, T0, V0): add(vo, x, t0 + v0, 1.0, .5)
    ir = rg.normal(0, 1, (int(1.6 * SR), 2)) * np.exp(-np.arange(int(1.6 * SR)) / SR / .32)[:, None]; ir = sosfilt(butter(1, [220, 5200], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); mu += np.stack([oaconvolve(mu[:, q], ir[:, q])[:n] for q in range(2)], -1) * .22
    tk = np.zeros(n, np.float32)
    for x, t0, v0 in zip(VO, T0, V0): tk[int((t0 + v0 - .12) * SR):int((t0 + v0) * SR) + len(x)] = 1
    k = int(.12 * SR); tk = np.convolve(tk[::48], np.hanning(k // 24) / np.hanning(k // 24).sum(), "same"); tk = np.interp(np.arange(n), np.arange(len(tk)) * 48, tk); y = mu * (1 - .62 * tk)[:, None] + vo * 1.05; y = y[:int(DUR * SR)]; y[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))[:, None]
    def w(z): z.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; return float(s.split("I:")[1].split("LUFS")[0]), s
    for _ in range(3): I, s = w(y); y = y * 10 ** ((-14 - I) / 20); y = np.where(np.abs(y) > .6, np.sign(y) * (.6 + .24 * np.tanh((np.abs(y) - .6) / .24)), y)
    I, s = w(y); print(" ".join(s.split()))
def part(q):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", f"{BD}/v{q}.mp4"], stdin=subprocess.PIPE); cv2.setNumThreads(1)
    for fi in range(q, NF, 2) if False else range(NF * q // 2, NF * (q + 1) // 2): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    cmd = sys.argv[1]; print("長さ", round(DUR, 2), [round(x, 1) for x in T0], "声", [round(d, 1) for d in D])
    if cmd == "stills":
        import time
        z = time.time(); L = [.55, 2.0, SINK[0] + .25, CH2 + 1.0, ALT[1] + .15, T4 + .7, GLI[0] + .35, GLI[1] + .3, T5 + .7, T5 + 1.9, ARC + .3, T6 + .8, ZOOM[0] + (ZOOM[1] - ZOOM[0]) * .6, ZOOM[1] + .1, TITLE + 1.4]
        for n, t in enumerate(L): Image.fromarray(frame(int(t * FPS))).save(f"{BD}/s{n:02d}.jpg", quality=92)
        print("秒/コマ", (time.time() - z) / len(L)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%02d.jpg", "-vf", "scale=720:-1,tile=3x5:padding=6", "-frames:v", "1", f"{BD}/m.jpg"])
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav")
    if cmd == "all":
        import multiprocessing as mp
        ps = [mp.Process(target=part, args=(q,)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", "output/chordemo1.mp4"], check=True); print("書き出し")
