# jinglecanon.py — カノン進行の上でジングルベルを鳴らす（jinglegear と同じ仕掛け。ニ長調、1小節に1和音で D A Bm F#m G D G A を2周。2周目の終わりだけ G と A を半小節ずつにして D に帰る）
#   内側の輪＝和音の残りの音（2〜4拍め）、その外＝和音の根音（カノンの低音の並び）。もとの説明：ジングルベルを歯車の円盤オルゴールで鳴らす（12/24。描画は gearcanon.c）。縦 1080x1920・60コマ・25.6秒ループ
#   円盤（140枚歯）が1回転＝サビ16小節（150BPM・64拍）。輪＝音の高さ（内から 鈴・低音・ド・レ・ミ・ファ・ソ）、星＝ピン。角度＝鳴る時刻、星の大きさ＝音の長さ
#   星が真上の線を通ると必ず1回鳴る。鳴らない通過は無い（前の jingleorgel2 は輪ごとに速さがちがい、鳴らずに通る星があった＝持ち主「恣意的すぎない？」）
#   下の歯車 28・35・20・28 枚は円盤と噛み合い、1周で 5・4・7・5 回転＝25.6秒でぴったり元に戻る
#   曲：ジングルベル（J.ピアポント 1857、パブリックドメイン）。音は自作の合成
#   python3 tools/jinglegear.py check|stills t,t|audio|part a b out
import os, sys, math, ctypes, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import gearcanon as G, trendkit as T, enaccent as EA
from PIL import Image, ImageDraw
BD = "build_jcanon"; os.makedirs(BD, exist_ok=True); G.BD = BD; G.TILT = math.radians(31); W, H, FPS, SR = G.W, G.H, 60, G.SR
BT = .4; TT = 64 * BT; LEAD = .25; NF = round(TT * FPS)
Z = [140, 28, 35, 20, 28]; NG = 5; R = [G.MOD * z / 2 for z in Z]; CX, CY = [540.0], [-96.0]
def put(i, deg): a = math.radians(deg); d = R[i] + R[i + 1]; CX.append(CX[i] + d * math.cos(a)); CY.append(CY[i] + d * math.sin(a))
put(0, 116); put(1, 42); put(2, -14); put(3, 14)
DIR = [1, -1, 1, -1, 1]; G.Z, G.R, G.CX, G.CY, G.DIR, G.NG, G.TT = Z, R, CX, CY, DIR, NG, TT; G.NN = [140 / z for z in Z]; G.A0 = [0.0] * NG; G.RHO = [1e4] * NG; G.RB = [1.0] * NG; G.MAT = ["wood", "brass", "copper", "brass", "wood"]
ang = lambda i, t: DIR[i] * 2 * math.pi * G.NN[i] * t / TT
TAU = [0.0]; G.TAU = TAU
for i in range(NG - 1): th = math.atan2(CY[i + 1] - CY[i], CX[i + 1] - CX[i]); u = Z[i] * (th - TAU[i]) / (2 * math.pi); TAU.append((th + math.pi) - (.5 - u) * 2 * math.pi / Z[i + 1])
MEL = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4), ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("E", 1), ("D", 1), ("D", 1), ("E", 1), ("D", 2), ("G", 2),
       ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4), ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("G", 1), ("G", 1), ("F", 1), ("D", 1), ("C", 4)]
PROG = ["C", "C", "C", "C", "F", "C", "D", "G", "C", "C", "C", "C", "F", "C", "G", "C"]; ROOT = {"C": 48, "F": 53, "D": 50, "G": 55}
RR = [142, 204, 272, 315, 358, 401, 444]; NM = {"C": 2, "D": 3, "E": 4, "F": 5, "G": 6}; MIDI = {2: 74, 3: 76, 4: 78, 5: 79, 6: 81}; SZ = {.5: 9.5, 1: 14, 1.5: 16, 2: 19, 4: 25}
PINS = []; _b = 0.0
for n, d in MEL: PINS.append((_b * BT, NM[n], MIDI[NM[n]], SZ[d])); _b += d
assert _b == 64
CB = [k for k in range(8) for _ in range(4)] + [k for k in range(6) for _ in range(4)] + [6, 6, 7, 7, 0, 0, 0, 0]   # 拍ごとの和音
CH = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; LOW = [62, 57, 59, 54, 55, 50, 55, 57]; TRI = [(66, 69, 74), (61, 64, 69), (62, 66, 71), (61, 66, 69), (62, 67, 71), (62, 66, 69), (62, 67, 71), (61, 64, 69)]
for k in list(range(0, 57, 4)) + [58]: PINS.append((k * BT, 1, LOW[CB[k]], 19 if k in (56, 58) else 23))
PINS.append((60 * BT, 1, 50, 23))
for k in range(64):
    if k % 4 and k != 58: PINS.append((k * BT, 0, TRI[CB[k]][(k % 4) - 1], 5.8))
PINS += [(60 * BT, 4, 78, 25), (60 * BT, 6, 81, 25)]; PINS.sort()
star = lambda cx, cy, r, rot: [(cx + (r if k % 2 == 0 else r * .47) * math.cos(rot + k * math.pi / 5), cy + (r if k % 2 == 0 else r * .47) * math.sin(rot + k * math.pi / 5)) for k in range(10)]
BP = [(-100, -101), (103, -176)] + [(x, math.sqrt(RR[k + 2] ** 2 - x * x)) for k, x in enumerate((-256, -140, 0, 146, 296))]; PH = [math.atan2(v, u) for u, v in BP]   # 玉の場所（輪ごとに1つ。手前に左から ド・レ・ミ・ファ・ソ）
def loc(tp, r): a = PH[r] - 2 * math.pi * tp / TT; return RR[r] * math.cos(a), RR[r] * math.sin(a), a   # 円盤に固定した位置
_g = G.gmap
def disc():
    r = R[0]; n = int(2 * (r + G.MOD + 6)) * 2; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x, y = (xx + .5 - n / 2) / 2, (yy + .5 - n / 2) / 2; rr = np.hypot(x, y); sd = G.tooth_sd(0, rr, np.arctan2(y, x)); h = np.clip(sd / .5 + .5, 0, 1) * (32 - np.clip(2.2 - sd, 0, 2.2) * .9)
    rim = 470; h -= 5 * np.clip(np.minimum(rim - rr, rr - 96) / 2, 0, 1)
    for q in RR: h -= 1.8 * np.clip(1.6 - np.abs(rr - q) / 1.0, 0, 1) * (np.abs(rr - q) < 3)
    m = np.zeros((n, n), np.uint8)
    for tp, q, _, s in PINS:
        a, b, rot = loc(tp, q)
        if q: cv2.fillPoly(m, [np.round((np.array(star(a, b, s, rot)) * 2 + n / 2) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        else: cv2.circle(m, (int((a * 2 + n / 2) * 16), int((b * 2 + n / 2) * 16)), int(s * 32), 255, -1, cv2.LINE_AA, 4)
    dt = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5) / 2; mf = m.astype(np.float32) / 255; h = np.where(mf > .02, np.maximum(h, 27 + mf * (4 + np.clip(dt, 0, 5) * 1.3)), h); h = np.maximum(h, np.clip((60 - rr) / .5 + .5, 0, 1) * (37 - np.clip(2.2 - (60 - rr), 0, 2.2))); h = np.maximum(h, np.where(rr < 20, 37 + np.sqrt(np.maximum(400 - rr ** 2, 0)) * .4, 0))
    rng = np.random.default_rng(3); q = cv2.GaussianBlur(rng.normal(0, 1, 1700).astype(np.float32)[None], (0, 0), .8)[0]; ring = 1 + .07 * q[np.clip((rr * 3).astype(int), 0, 1699)]; met = lambda c: np.stack([ring * v for v in c] + [np.ones_like(rr)], -1); w = np.concatenate([G.wood(n, n, 20) * .80, np.zeros((n, n, 1), np.float32)], -1); br = met((.50, .345, .155)); c = np.where(((rr > rim) | (rr < 60.5))[..., None], br, w); c = c * (1 - mf[..., None]) + np.concatenate([np.full((n, n, 3), 1, np.float32) * np.array([.74, .53, .25], np.float32), np.full((n, n, 1), .55, np.float32)], -1) * mf[..., None]; c = np.where((rr < 20.5)[..., None], met((.50, .245, .140)), c)
    c[..., :3] *= np.clip(.55 + h / 60, 0, 1)[..., None]; return h, c
def gmap(i): 
    if i: return _g(i)
    h, c = disc(); s = _g(1); return (np.ascontiguousarray(h.astype(s[0].dtype)), np.ascontiguousarray(c.astype(s[1].dtype)))
G.gmap = gmap; G.ang = ang
fp, P, f_ = G.fp, G.P, G.f_
def base(t):
    lib, M, bg, Hm, Cm = G.setup(); g = np.array([[CX[i], CY[i] + G.PADY, ang(i, t) % (2 * math.pi), 0] for i in range(NG)], np.float32); hp, cp = (fp * NG)(*[P(m[0]) for m in M]), (fp * NG)(*[P(m[1]) for m in M]); sz = np.array([m[0].shape[0] for m in M], np.int32); g = np.vstack([g, np.zeros((2, 4), np.float32)]); lib.compose(P(Hm), P(Cm), G.MW, G.MH, P(bg), P(g), NG, hp, cp, sz.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
    ao = np.ascontiguousarray(cv2.GaussianBlur(cv2.resize(Hm, (G.MW // 8, G.MH // 8), interpolation=cv2.INTER_AREA), (0, 0), 2.4)); b = balls(t); lib.set_bsh(1); out = np.zeros((H, W, 3), np.uint8); lib.render(out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), W, H, G.SS, P(Hm), P(Cm), P(ao), G.MW, G.MH, P(g), P(b), 7, f_(G.TILT), f_(G.DIST), f_(G.PADY), f_(G.VC), f_(0), 0, H); return out
# 玉：線の上の決まった場所にいて、下を星が通る瞬間にはね上がる（その瞬間に鳴る）。重力は一定で、飛んでいる時間は音の長さの .84 倍＝長い音（大きい星）ほど高い
DUR_ = {9.5: .5, 14: 1, 16: 1.5, 19: 2, 25: 4, 23: 4, 5.8: .9}; HK = 38.0; BR = [12, 25, 25, 25, 25, 25, 25]
def balls(t):
    o = []
    for q in range(7):
        es = [((t - tp + 1e-7) % TT, s) for tp, k, _, s in PINS if k == q]; e, s = min(es); T_ = .84 * DUR_[s] * BT; u = e / T_; z = 4 * HK * DUR_[s] ** 2 * u * (1 - u) if u < 1 else 0; v = 2 * math.pi / TT * RR[q]; lift = max(8 * math.exp(-(min(x, TT - x) * v / c) ** 2) for x, c in es); o.append([CX[0] + RR[q] * math.cos(PH[q]), CY[0] + G.PADY + RR[q] * math.sin(PH[q]), 26 + BR[q] + max(z, lift), BR[q], .80 + .46 * math.exp(-e / .16), 9e3, 1, 0])
    return np.array(o, np.float32)
GLD, INK = G.GLD, G.INK; DO = ["ド", "レ", "ミ", "ファ", "ソ"]
def frame(fi):
    t = fi / FPS - LEAD; im = base(t); a0 = ang(0, t); ca, sa = math.cos(a0), math.sin(a0); lm = np.zeros((H, W), np.uint8); gl = np.zeros((H // 4, W // 4), np.float32); hit = 0; nt = [0.0] * 7
    for tp, q, _, s in PINS:
        e = (t - tp + 1e-7) % TT
        if e > 1.8: continue
        k = math.exp(-e / .42); hit = max(hit, math.exp(-e / .10)); nt[q] = max(nt[q], math.exp(-e / .30)); x, y, rot = loc(tp, q); pts = star(x, y, s, rot) if q else [(x + s * math.cos(v), y + s * math.sin(v)) for v in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
        p = np.array([G.proj(CX[0] + u * ca - v * sa, CY[0] + G.PADY + u * sa + v * ca, 35) for u, v in pts]); tmp = np.zeros((H, W), np.uint8) if k > .02 else None
        if tmp is None: continue
        x0, y0 = p.min(0).astype(int) - 3; x1, y1 = p.max(0).astype(int) + 4; loc_ = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(loc_, [np.round((p - (x0, y0)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); lm[y0:y1, x0:x1] = np.maximum(lm[y0:y1, x0:x1], (loc_ * k).astype(np.uint8)); c = p.mean(0) / 4; cv2.circle(gl, (int(c[0] * 16), int(c[1] * 16)), int(max(2.5, s / 4) * 16), float(max(k, gl[int(c[1]), int(c[0])])), -1, cv2.LINE_AA, 4)
    f = im.astype(np.float32); g2 = cv2.resize(cv2.GaussianBlur(gl, (0, 0), 6), (W, H)) + .6 * cv2.resize(cv2.GaussianBlur(gl, (0, 0), 14), (W, H)); f += g2[..., None] * np.array([255, 176, 84], np.float32) * .62; bm = np.zeros((H, W), np.uint8); [cv2.circle(bm, tuple(int(v * 16) for v in G.proj(*w[:3])), int((w[3] * (1 + w[2] / 5200)) * 16), 255, -1, cv2.LINE_AA, 4) for w in balls(t)]; m = np.minimum(lm, 255 - bm)[..., None].astype(np.float32) / 255; f = f * (1 - m * .92) + np.array([255, 232, 170], np.float32) * m * .98; bl = balls(t); ly = np.zeros((H, W), np.float32)
    for w in bl:   # 玉を通した針金（盤に垂直。上にいくほど薄い）
        x0, y0 = G.proj(w[0], w[1], 30); x1, y1 = G.proj(w[0], w[1], 30 + (690 if w[3] > 20 else 130)); one = np.zeros((H, W), np.uint8); cv2.line(one, (int(x0 * 16), int(y0 * 16)), (int(x1 * 16), int(y1 * 16)), 255, 2, cv2.LINE_AA, 4); ya, yb = int(y1), int(y0) + 2; ly[ya:yb] = np.maximum(ly[ya:yb], one[ya:yb] * (np.linspace(0, 1, yb - ya) ** .7 * .55)[:, None])
    ly *= 1 - bm.astype(np.float32) / 255; a = ly[..., None] / 255; f = f * (1 - a) + np.array([255, 222, 160]) * a; im = np.clip(f, 0, 255).astype(np.uint8)
    p = Image.fromarray(im); d = ImageDraw.Draw(p, "RGBA"); T.fit_text(d, (W / 2, 164), "カノン進行でジングルベルを鳴らすと？", 60, 980, INK + (255,)); T.fit_text(d, (W / 2, 248), "玉が星に当たるたびに1音鳴る", 64, 960, GLD + (255,))
    c = CB[int((t % TT + 1e-6) / BT) % 64]
    for k, nm in enumerate(CH): d.text((540 + (k - 3.5) * 104, 1752), nm, font=T.fnt(50 if k == c else 36, k == c), fill=(GLD if k == c else (140, 122, 102)) + (255,), anchor="mm")
    EA.draw(d, W, top="CANON CHORDS MEET JINGLE BELLS", bottom=None, jolt=None, ytop=92, ybot=1640); return np.asarray(p)
def bell(seed):   # 鈴（そり）：高い部分音を何個かと細かい粒
    r = np.random.default_rng(seed); n = int(.5 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for j in range(7): o = r.uniform(0, .022); f = r.uniform(3800, 7600); x += np.where(t > o, np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-np.maximum(t - o, 0) / r.uniform(.05, .12)), 0)
    return x / 7 * np.minimum(1, t / .002)
def audio(path):
    import pleasant as Q
    n = round(TT * SR); y = np.zeros((n, 2)); b = np.zeros(n)   # 余韻は短く（櫛の歯に止め具がある形）。長いとミとファが濁って重なる
    for tp, q, m, s in PINS:
        x = Q.orgel(m, .7); tt = np.arange(len(x)) / SR; x = x / np.abs(x).max() * np.exp(-tt / (.55 if q > 1 else .9 if q else .45)) * (.80 if q > 1 else .56 if q else .27); i = (np.arange(len(x)) + round(tp * SR)) % n; pan = .32 + .06 * q; np.add.at(y[:, 0], i, x * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * math.sin(pan * math.pi / 2))
    rg = np.random.default_rng(5); L = int(1.2 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .28)[:, None]; F = np.fft.rfft(y, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F * (1 / (1 + (fr / 3000) ** 2) * (fr > 160))[:, None], n, axis=0); y += wet * (.09 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y /= np.abs(y).max()
    for k, (tp, q, _, _) in enumerate(PINS):
        if q == 0 and round(tp / BT) % 2: x = bell(k); i = (np.arange(len(x)) + round(tp * SR)) % n; b[i] += x * (.17 if round(tp / BT) % 4 == 1 else .13)
    y += b[:, None]; y = np.roll(y, round(LEAD * SR), 0); y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    print(" ".join(s.split()), "つなぎ目", np.abs(y[0] - y[-1]).max())
def check():
    worst = -9
    for i in range(NG - 1):
        a = math.atan2(CY[i + 1] - CY[i], CX[i + 1] - CX[i]); yy, xx = np.mgrid[-60:60:241j, -60:60:241j]; px, py = CX[i] + R[i] * math.cos(a) + xx, CY[i] + R[i] * math.sin(a) + yy
        for t in np.linspace(0, TT / 140, 8, endpoint=False): s = [G.tooth_sd(j, np.hypot(px - CX[j], py - CY[j]), np.arctan2(py - CY[j], px - CX[j]) - ang(j, t)) for j in (i, i + 1)]; worst = max(worst, float(np.minimum(*s).max()))
    print("食いこみ（正ならぶつかる）", round(worst, 3), "となり以外のすき間", round(min(math.hypot(CX[i] - CX[j], CY[i] - CY[j]) - R[i] - R[j] - 14 for i in range(NG) for j in range(i + 2, NG)), 1), "1周の回転", G.NN, "ピン", len(PINS))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "check": check()
    elif c == "stills":
        for n, t in enumerate(float(q) for q in sys.argv[2].split(",")): Image.fromarray(frame(round((t + LEAD) * FPS))).save(f"{BD}/s{n}.png")
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "part":
        G.frame = frame; G.part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
