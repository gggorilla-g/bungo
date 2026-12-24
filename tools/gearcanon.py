# gearcanon.py — 8つの歯車でカノン進行を鳴らす（12/24 持ち主の指示書）。縦 1080x1920・60コマ・30秒ループ
#   歯数 24,42,60,56,40,35,30,28（モジュール7・圧力角20度のインボリュート歯形）。30秒で 35,20,14,15,21,24,28,30 回転。歯数×回転数＝840 で全部同じ＝鎖のように噛み合ったまま回る。となりは必ず逆回り
#   中心は縦の線の左右に c×半径。だから噛み合う点（ピッチ点）が7つとも線の上、球（軌道の半径 c×半径）は1回転に1度だけ線にちょうど触れる。触れた瞬間に1音
#   回転数の最大公約数は1＝全部が同時に触れるのは30秒に1度だけ。動画の頭は、そろってから0.7秒後（そろうのは 29.3秒）
#   音：ニ長調のカノン進行 D A Bm F#m G D G A（3.75秒ずつ）。大きい歯車ほど低い。伴奏は無し
#   python3 tools/gearcanon.py check|stills|audio|part a b out|all
import os, sys, math, subprocess, ctypes, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
import trendkit as T, kalimba as K, enaccent as EA
W, H, FPS, SR = T.W, T.H, 60, T.SR; BD = "build_gear"; os.makedirs(BD, exist_ok=True); SS = int(os.environ.get("SS", "2"))
Z = [24, 42, 60, 56, 40, 35, 30, 28]; MM = 840; NN = [MM // z for z in Z]; TT, OFF = 30.0, .7; NF = int(TT * FPS); MOD, CC = 7.0, .83; KK = math.sqrt(1 - CC * CC); NG = 8; CHL = TT / 8
R = [MOD * z / 2 for z in Z]; SIDE = [-1 if i % 2 else 1 for i in range(NG)]; SIDE = [-s for s in SIDE]                                      # 0番＝左
_y = [0.0]; [_y.append(_y[-1] + KK * (R[i] + R[i + 1])) for i in range(NG - 1)]; TILT, DIST = math.radians(20), 5200.0; YC, VC = 0.0, 962.0; _m = ((min(y - r for y, r in zip(_y, R)) + max(y + r for y, r in zip(_y, R))) / 2); CY = [y - _m for y in _y]; CX = [540 + s * CC * r for s, r in zip(SIDE, R)]
RHO = [CC * r for r in R]; RB = [min(23, 11 + r * .062) for r in R]; DIR = [1 if i % 2 == 0 else -1 for i in range(NG)]; A0 = [0.0 if s < 0 else math.pi for s in SIDE]; PADY = 1050; MW, MH = 1080 * 2, 2100 * 2
ang = lambda i, t: A0[i] + DIR[i] * 2 * math.pi * NN[i] * t / TT
# 歯の位相：接点で片方の歯が相手の谷に入る（u_i + u_j = 1/2）
TAU = [0.0]
for i in range(NG - 1):
    th = math.atan2(CY[i + 1] - CY[i], CX[i + 1] - CX[i]); u = Z[i] * (th - ang(i, 0) - TAU[i]) / (2 * math.pi); uj = .5 - u; TAU.append((th + math.pi - ang(i + 1, 0)) - uj * 2 * math.pi / Z[i + 1])
PA = math.radians(20); inv = lambda a: np.tan(a) - a
def tooth_sd(i, rr, th):   # インボリュート歯車の輪かくまでの距離（中が正）
    z, r = Z[i], R[i]; ra, rf, rb = r + MOD * .95, r - MOD * 1.22, r * math.cos(PA); d = (th - TAU[i]) * z / (2 * math.pi); d = np.abs(d - np.round(d)) * 2 * math.pi / z; a = np.arccos(np.clip(rb / np.maximum(rr, 1), 0, 1)); half = math.pi / (2 * z) + inv(PA) - np.where(rr > rb, inv(a), 0) - .10 * MOD / r / 2
    return np.maximum(np.minimum((half - d) * rr, ra - rr), rf - rr)
MAT = ["brass", "copper", "wood", "brass", "copper", "wood", "brass", "copper"]
def gmap(i):
    r = R[i]; n = int(2 * (r + MOD + 6)) * 2; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x, y = (xx + .5 - n / 2) / 2, (yy + .5 - n / 2) / 2; rr = np.hypot(x, y); th = np.arctan2(y, x); sd = tooth_sd(i, rr, th); up = lambda s, h, bv=2.2: np.clip(s / .5 + .5, 0, 1) * (h - np.clip(bv - s, 0, bv) * .9)
    h = up(sd, 34); ri, ro = .26 * r, .66 * r; web = np.minimum(rr - ri, ro - rr); h = h - np.clip(web / 1.6, 0, 1) * 11
    ns = 5 if r < 130 else 6 if r < 180 else 8; g = (th / (2 * math.pi) * ns + .5) % 1 - .5; hole = np.minimum(np.minimum(rr - ri - .07 * r, ro - .055 * r - rr), (.5 - np.abs(g)) * 2 * math.pi / ns * rr - .05 * r) if r > 90 else None
    if hole is not None: hole = hole - 2; h = np.where(hole > -2.5, np.minimum(h, 23 * np.clip(.5 - hole / .8, 0, 1) - np.clip(hole + 2.5, 0, 2.5) * .5), h)
    h = np.maximum(h, 0); gr = np.abs(rr - RHO[i]); h -= 4.5 * np.clip(1.6 - gr / 3.6, 0, 1); hub = .15 * r + 4; h = np.maximum(h, up(hub - rr, 39)); pin = .055 * r + 2.5; h = np.maximum(h, np.where(rr < pin, 39 + np.sqrt(np.maximum(pin ** 2 - rr ** 2, 0)) * .45, 0)); cup = np.hypot(x - RHO[i], y); h = np.maximum(h, up(RB[i] + 5 - cup, 37)); h = np.where(cup < RB[i] * .9, 33, h)
    rng = np.random.default_rng(i + 3); br = {"brass": (.50, .345, .155), "copper": (.50, .245, .140)}; q = rng.normal(0, 1, 900).astype(np.float32); q = cv2.GaussianBlur(q[None], (0, 0), .8)[0]; ring = 1 + .07 * q[np.clip((rr * 3).astype(int), 0, 899)]; metal = lambda c: np.stack([ring * v for v in c] + [np.ones_like(rr)], -1)
    if MAT[i] == "wood":
        w = wood(n, n, 20 + i); c = np.concatenate([w, np.zeros((n, n, 1), np.float32)], -1); b = metal(br["brass"]); q = ((rr < hub + .5) | (cup < RB[i] + 5.5))[..., None]; c = np.where(q, b, c)
    else: c = metal(br[MAT[i]]); o = metal(br["copper" if MAT[i] == "brass" else "brass"]); c = np.where((rr < hub + .5)[..., None], o, c)
    gv = np.clip(1.5 - np.abs(gr - 0) / 4.2, 0, 1)[..., None] * (cup > RB[i] + 5)[..., None]; c[..., :3] = c[..., :3] * (1 - gv * .86) + np.array([.02, .013, .008]) * gv; c[..., 3:] *= 1 - gv
    c[..., :3] *= np.clip(.55 + h / 60, 0, 1)[..., None]; return np.ascontiguousarray(h.astype(np.float32)), np.ascontiguousarray(c.astype(np.float32))
def wood(h, w, seed, base=(.40, .235, .135)):   # ウォールナット
    r = np.random.default_rng(seed); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = xx / 420 + .05 * np.sin(yy / 520 + seed) + .012 * np.sin(yy / 131 + seed * 2); g = np.zeros((h, w), np.float32)
    for f, a in ((3, .5), (8, .35), (21, .22), (55, .14)): g += a * np.sin(2 * np.pi * (f * u + r.random()) + 1.2 * np.sin(yy / r.uniform(150, 420) + r.random() * 6))
    p = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=.9, sigmaY=26) * 3.0; k = np.clip(1 + .20 * g + .13 * p, .4, 1.6)[..., None]; return (np.array(base, np.float32) * k).astype(np.float32)
@functools.lru_cache(None)
def setup():
    so = f"{BD}/g.so"; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gearcanon.c")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", src, "-o", f"{so}.{os.getpid()}", "-lm"], check=True); os.replace(f"{so}.{os.getpid()}", so)
    lib = ctypes.CDLL(os.path.abspath(so)); M = [gmap(i) for i in range(NG)]; bg = np.zeros((MH, MW, 5), np.float32); bg[..., :3] = wood(MH, MW, 9, (.085, .054, .037)); yy, xx = np.mgrid[0:MH, 0:MW].astype(np.float32); bg[..., :3] *= (1.12 - .75 * np.clip(np.hypot((xx - MW / 2) / MW * 1.15, (yy - PADY * 2) / MH * 1.35) - .16, 0, 1))[..., None]
    return lib, M, bg, np.zeros((MH, MW), np.float32), np.zeros((MH, MW, 5), np.float32)
fp = ctypes.POINTER(ctypes.c_float); P = lambda a: a.ctypes.data_as(fp); f_ = ctypes.c_float
sm = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, (x - a) / (b - a))))
def proj(x, y, z=0):   # 盤の上の点 → 画面
    st, ct = math.sin(TILT), math.cos(TILT); q = (x - 540, y - PADY - DIST * st, z - DIST * ct); dep = -(q[1] * st + q[2] * ct); return 540 + q[0] * DIST / dep, VC + (q[1] * ct - q[2] * st) * DIST / dep
def scene(t):
    lib, M, bg, Hm, Cm = setup(); g = np.array([[CX[i], CY[i] + PADY, ang(i, t) % (2 * math.pi), 0] for i in range(NG)], np.float32); hp, cp = (fp * NG)(*[P(m[0]) for m in M]), (fp * NG)(*[P(m[1]) for m in M]); sz = np.array([m[0].shape[0] for m in M], np.int32); lib.compose(P(Hm), P(Cm), MW, MH, P(bg), P(g), NG, hp, cp, sz.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
    sml = cv2.resize(Hm, (MW // 8, MH // 8), interpolation=cv2.INTER_AREA); ao = np.ascontiguousarray(cv2.GaussianBlur(sml, (0, 0), 2.4)); b = []
    for i in range(NG): a = ang(i, t); e = t % (TT / NN[i]); b.append([CX[i] + RHO[i] * math.cos(a), CY[i] + PADY + RHO[i] * math.sin(a), 34 + RB[i] * .62, RB[i], .84 + .50 * math.exp(-e / .16), RHO[i], DIR[i], a % (2 * math.pi)])
    b = np.array(b, np.float32); vt = (t - OFF) % TT; tr = .50 + 1.0 * sm(6, 12, vt) * (1 - sm(28.6, 30, vt)); out = np.zeros((H, W, 3), np.uint8); lib.render(out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), W, H, SS, P(Hm), P(Cm), P(ao), MW, MH, P(g), P(b), NG, f_(TILT), f_(DIST), f_(PADY), f_(VC), f_(tr), 0, H); return out, b, vt
def names(c): return K.canon_tones(c, 45, 110)[:NG]
ORD = sorted(range(NG), key=lambda i: -Z[i]); VO = {i: q for q, i in enumerate(ORD)}; NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]; CH = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; INK, GLD = (240, 230, 214), (255, 212, 128)
def frame(fi):
    vt = fi / FPS; t = (vt + OFF) % TT; im, b, vt = scene(t); q = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); m = np.clip((q.astype(np.float32).max(2, keepdims=True) - 175) / 80, 0, 1); gl = cv2.GaussianBlur((q * m).astype(np.uint8), (0, 0), 5); im = cv2.add(im, cv2.resize(cv2.convertScaleAbs(gl, alpha=.32), (W, H)))
    hit = max(math.exp(-(t % (TT / n)) / .10) for n in NN); al = .26 + .50 * sm(16, 24, vt) * (1 - sm(29.4, 30, vt)) ; allhit = math.exp(-t / .35); al = min(1, al + .25 * hit + .5 * allhit); x0, y0 = proj(540, CY[0] + PADY - R[0] - 44, 52); x1, y1 = proj(540, CY[-1] + PADY + R[-1] + 44, 52); ly = np.zeros((H, W), np.uint8); cv2.line(ly, (540 * 16, int(y0 * 16)), (540 * 16, int(y1 * 16)), 255, 2, cv2.LINE_AA, 4)
    for i in range(NG): px, py = proj(*b[i][:3]); cv2.circle(ly, (int(px * 16), int(py * 16)), int((RB[i] + .5) * 16), 0, -1, cv2.LINE_AA, 4)
    a = (ly[:, 536:545].astype(np.float32) / 255 * al)[..., None]; im[:, 536:545] = (im[:, 536:545] * (1 - a) + np.array([255, 226, 168]) * a).astype(np.uint8)
    for y in (y0, y1): cv2.circle(im, (540 * 16, int(y * 16)), 7 * 16, (196, 146, 74), -1, cv2.LINE_AA, 4); cv2.circle(im, (538 * 16, int((y - 2) * 16)), 2 * 16, (255, 232, 180), -1, cv2.LINE_AA, 4)
    p = Image.fromarray(im); d = ImageDraw.Draw(p, "RGBA"); c = int((t + 1e-6) // CHL) % 8; tn = names(c); T.fit_text(d, (W / 2, 164), "8つの歯車でカノン進行を鳴らすと？", 60, 960, INK + (255,)); T.fit_text(d, (W / 2, 252), "すべてが揃った。" if vt >= TT - OFF - 1e-6 else "30秒後、すべてが揃う。", 72, 960, GLD + (255,))
    for i in range(NG):
        px, py = proj(CX[i] + SIDE[i] * (R[i] + MOD + 16), CY[i] + PADY, 20); e = t % (TT / NN[i]); k = math.exp(-e / .22); col = tuple(int(u + (v - u) * k) for u, v in zip((206, 190, 166), GLD)); an = "rm" if SIDE[i] < 0 else "lm"; d.text((px, py - 14), NOTE[tn[VO[i]] % 12], font=T.fnt(42), fill=col + (255,), anchor=an); d.text((px, py + 24), f"{NN[i]}回転", font=T.fnt(26, False), fill=(168, 150, 128, 255), anchor=an)
    for k, nm in enumerate(CH): d.text((540 + (k - 3.5) * 104, 1690), nm, font=T.fnt(50 if k == c else 36, k == c), fill=(GLD if k == c else (140, 122, 102)) + (255,), anchor="mm")
    lf = math.ceil(TT - t); d.text((540, 1760), "" if vt >= TT - OFF - 1e-6 else f"あと{lf}秒", font=T.fnt(34), fill=(200, 184, 160, 255), anchor="mm"); EA.draw(d, W, top="EIGHT GEARS PLAY THE CANON", bottom=None, jolt=None, ytop=92, ybot=1640) if True else 0; return np.asarray(p)
def events(): return sorted((k * TT / NN[i], i) for i in range(NG) for k in range(NN[i]))
def voice(m, q):   # 大きい歯車＝ピアノ寄り、中＝マリンバ、小さい歯車＝ベル。全部その場で合成
    f = 440 * 2 ** ((m - 69) / 12); L = 3.2 - 1.2 * q; t = np.arange(int(L * SR)) / SR; at = np.minimum(1, t / .002) * np.minimum(1, (L - t) / .25); s = lambda k: np.sin(2 * np.pi * f * k * t)
    pn = sum(a * np.sin(2 * np.pi * f * n * math.sqrt(1 + .0004 * n * n) * t) * np.exp(-t * (.9 + .55 * n)) for n, a in ((1, 1), (2, .55), (3, .28), (4, .16), (5, .09), (6, .05))); mr = s(1) * np.exp(-t / .55) + .20 * s(3.93) * np.exp(-t / .09) + .06 * s(9.2) * np.exp(-t / .025); be = s(1) * np.exp(-t / .75) + .16 * s(2.76) * np.exp(-t / .30) + .07 * s(5.4) * np.exp(-t / .12)
    w = (max(0, 1 - q * 2.2), max(0, 1 - abs(q - .5) * 2.0), max(0, (q - .45) / .55)); w = np.array(w) / sum(w); r = np.random.default_rng(int(m)); kn = cv2.GaussianBlur(r.normal(0, 1, (1, len(t))).astype(np.float32), (0, 0), 6)[0] * np.exp(-t / .012) * .25; return (w[0] * pn * .62 + w[1] * mr + w[2] * be * .8 + kn) * at
def audio(path):
    n = int(TT * SR); y = np.zeros((n, 2)); lv = [1.0, .82, .72, .64, .56, .50, .44, .38]
    def add(x, t, g, pan): i = np.arange(int(round(t * SR)), int(round(t * SR)) + len(x)) % n; np.add.at(y[:, 0], i, x * g * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * g * math.sin(pan * math.pi / 2))
    for t, i in events(): m = names(int((t + 1e-6) // CHL) % 8)[VO[i]]; add(voice(m, VO[i] / 7), t, lv[VO[i]], .5 + .14 * SIDE[i])
    r = np.random.default_rng(5); L = int(1.5 * SR); ir = r.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .36)[:, None]; ir = cv2.GaussianBlur(ir.astype(np.float32), (1, 0), sigmaX=.01, sigmaY=5) if False else ir; F = np.fft.rfft(y, axis=0); I = np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F * I * (1 / (1 + (fr / 2600) ** 2) * (fr > 140))[:, None], n, axis=0); y = y + wet * (.13 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y = np.roll(y, -int(OFF * SR), 0); y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    print(" ".join(s.split()))
def check():
    print("回転", NN, "合計", sum(NN), "gcd", math.gcd(*NN)); print("中心間−ピッチ円の和", max(abs(math.hypot(CX[i] - CX[i + 1], CY[i] - CY[i + 1]) - R[i] - R[i + 1]) for i in range(7))); print("接点のx", [round(CX[i] + (CX[i + 1] - CX[i]) * R[i] / (R[i] + R[i + 1]), 6) for i in range(7)]); print("周速", {round(2 * math.pi * R[i] * NN[i] / TT, 6) for i in range(NG)}); print("となり以外のすき間", round(min(math.hypot(CX[i] - CX[j], CY[i] - CY[j]) - R[i] - R[j] - 2 * MOD for i in range(NG) for j in range(i + 2, NG)), 1))
    worst = -9
    for i in range(7):
        a = math.atan2(CY[i + 1] - CY[i], CX[i + 1] - CX[i]); ox, oy = CX[i] + R[i] * math.cos(a), CY[i] + R[i] * math.sin(a); yy, xx = np.mgrid[-60:60:241j, -60:60:241j]; px, py = ox + xx, oy + yy
        for t in np.linspace(0, TT / 840 * 1, 12, endpoint=False): s = [tooth_sd(j, np.hypot(px - CX[j], py - CY[j]), np.arctan2(py - CY[j], px - CX[j]) - ang(j, t)) for j in (i, i + 1)]; worst = max(worst, float(np.minimum(*s).max()))
    print("歯の食いこみ（正ならぶつかる）", round(worst, 3)); ev = events()
    for c in range(8):
        e = [(t, names(c)[VO[i]]) for t, i in ev if int((t + 1e-6) // CHL) == c]; pc = {m % 12 for _, m in e}; print(CH[c], "音", len(e), "根音まで", round(min(t for t, m in e if m % 12 == K.CANON[c][0] % 12) - c * CHL, 2), "3度まで", round(min(t for t, m in e if m % 12 == K.CANON[c][1] % 12) - c * CHL, 2), "そろった音の種類", len(pc))
    from collections import Counter; k = Counter(round(t, 4) for t, _ in ev); print("同時に触れる数の多い瞬間", sorted(((v, t) for t, v in k.items()), reverse=True)[:6])
def part(a, b, out):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "check": check()
    elif c == "stills":
        import time; z = time.time(); v = [float(q) for q in sys.argv[2].split(",")]
        for n, t in enumerate(v): Image.fromarray(frame(int(t * FPS))).save(f"{BD}/s{n}.png")
        print("秒/コマ", round((time.time() - z) / len(v), 2))
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
