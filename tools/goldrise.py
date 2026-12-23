# goldrise.py — 黄金比の床が外へ大きくせり上がる（18秒ループ）
#   持ち主 12/23：goldfloor（内へ寄る版）は「思ったより面白くないな」→ 逆向き（外へ・引く）を提案 →「黄金比の床を作ってくれそっちをみたい！」
#   きまり：黄金比の長方形の長い辺に、その辺と同じ大きさの正方形を足すと、φ 倍の同じ形になる。これを続ける
#     ・ボールは溝を外へ転がり、床の外へ跳ぶ。その着地の瞬間に次の床（前の φ 倍）がせり上がってはまる
#     ・1枚＝1和音、8枚で1周。はまるたびに床も音も大きくなり、7枚めで主和音に着いて全体が見える。その全体が次の小さい1枚になって頭にもどる
#     ・ガラス玉は1枚おくれで追う。見た目は goldfloor と同じ（石膏・真ちゅう・金の玉・あめ色のガラス玉、文字は英語だけ）
#   python3 tools/goldrise.py stills|all → output/goldrise_ja.mp4
import os, sys, math, subprocess, ctypes, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
import trendkit as T, kalimba as K, enaccent as EA
W, H, FPS, SR = T.W, T.H, T.FPS, T.SR; ST = 2.25; NS = 8; DUR = ST * NS; NF = int(DUR * FPS); PH = (1 + 5 ** .5) / 2; BD = "build_goldrise"; os.makedirs(BD, exist_ok=True); SS = 4; SERIF = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"; RB, GW, HF = .125, .098, .34; NBL = 2; HOP = .74
P0 = (1 + 1j) / (1 + 1j / PH)
def lib():
    so = f"{BD}/gf.so"; src = "tools/goldrise.c"
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", src, "-o", so, "-lm"], check=True)
    return ctypes.CDLL("./" + so)
def tex():
    """石膏の面 8枚（むらと細かいざらつき）。縮小版つき"""
    out = []
    for s in range(8):
        r = np.random.default_rng(70 + s); n = np.zeros((1024, 1024), np.float32)
        for q, a in ((5, .017), (11, .013), (37, .009), (130, .007)): n += a * cv2.resize(r.normal(0, 1, (q, q)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC)
        n += .010 * cv2.GaussianBlur(r.normal(0, 1, (1024, 1024)).astype(np.float32), (0, 0), 1.1) * 2; t = cv2.resize(r.normal(0, 1, (6, 6)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC) * .012
        a = np.array([233, 208, 180], np.float32) * r.uniform(.965, 1.02) * (1 + n)[..., None]; a[..., 0] *= 1 + t; a[..., 2] *= 1 - t; m = [np.clip(a, 0, 255).astype(np.uint8)]
        while m[-1].shape[0] > 1: m.append(cv2.resize(m[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        out.append(np.concatenate([q.reshape(-1) for q in m]))
    return np.concatenate(out).astype(np.uint8)
LIB = lib(); TEX = tex(); PIT, YAW, DIST = math.radians(56), math.radians(90), 7
F_ = np.array([math.cos(PIT) * math.cos(YAW), math.cos(PIT) * math.sin(YAW), -math.sin(PIT)]); R_ = np.array([math.sin(YAW), -math.cos(YAW), 0]); U_ = np.cross(R_, F_); LGT = R_ * -.85 + np.array([F_[0], F_[1], 0]) * .55 + np.array([0, 0, 1.15])
CAM = np.array([*(-F_ * DIST), *F_, *R_, *U_, 1640, 1075, *LGT], np.float32)
def pos(u, tau):
    """u 枚進んだ所のらせんの場所（いまの床の大きさ=1 の座標）。速さは φ^u でなめらかに増える"""
    k = math.floor(u + 1e-9); f = u - k; th = (1 - (PH ** f - 1) / (PH - 1)) * math.pi / 2; z = (1 - math.cos(th) + 1j * math.sin(th) - P0) * PH ** (k - tau) * (-1j) ** ((-k) % 4); return np.array([z.real, z.imag])
sst = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a))))
FAR, NEAR = 5.3, 2.15
def closeness(tau):
    """0＝全体が見える　1＝ボールのそば。6.85枚めまで少しずつ寄り、7枚めがはまる瞬間から一気に引く"""
    t = tau % 8; t = t + 8 if t < .35 else t; return (.45 * min(1, (t - .35) / 6.3) + .55 * sst(.35, 6.65, t)) * (1 - sst(6.45, 7.5, t))
def center(tau):
    """いまの床全体のまん中。次の床がせり上がるあいだに、次の全体のまん中へなめらかに移る"""
    k = math.floor(tau + 1e-9); f = tau - k; c = lambda m: (PH / 2 + .5j - P0) * PH ** (m - tau) * (-1j) ** ((-m) % 4); w = sst(.62 if k % 8 == 7 else .35, 1.0, f); z = c(k) * (1 - w) + c(k + 1) * w; return z.real, z.imag
def rise(f, last=False):
    """次の床の上の面の高さ。床の下から上がり、少し行きすぎてから、着地と同時にはまる"""
    a = .56 if last else .30                                               # 最後の1枚のあとは、全体を見せる間をおく
    if f < a: return -9.0
    if f < .92: return -HF - .04 + (HF + .13) * sst(a, .92, f)
    return .09 * (1 - ((f - .92) / .08) ** 2)
def camera(tau):
    u = closeness(tau); D = FAR ** (1 - u) * NEAR ** u; lk = .80 * u ** 1.3; b = pos(tau, tau) * .75 + pos(tau + .22, tau) * .25; c0 = center(tau); tg = np.array([b[0] * lk + c0[0] * (1 - lk), b[1] * lk + c0[1] * (1 - lk), -.10]); f = tau % 1 * ST; k = math.floor(tau + 1e-6); A = .010 * D * (.25 + .75 * u) * (1.6 if k == 7 else 1); tg[2] += A * math.exp(-f / .10) * math.sin(2 * math.pi * 8.5 * f)
    pt = PIT + .10 * (1 - u); F = np.array([math.cos(pt) * math.cos(YAW), math.cos(pt) * math.sin(YAW), -math.sin(pt)]); U = np.cross(R_, F); return np.array([*(tg - F * D), *F, *R_, *U, 1640, 1030, *LGT], np.float32)
def rot(ax, a): x, y, z = ax; c, s = math.cos(a), math.sin(a); Q = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * Q + (1 - c) * Q @ Q
def rolls():
    """ボールの向き（溝を転がった分だけ回る）。18秒でもとの向きにもどるよう、残りをうすく全体に配る"""
    M = [np.eye(3)]
    for i in range(NF):
        t0, t1 = i / FPS / ST, (i + 1) / FPS / ST; d = pos(t1, t0) - pos(t0, t0); n = np.linalg.norm(d); M.append(rot(np.array([-d[1], d[0], 0]) / n, n / RB) @ M[-1])
    E = M[NF]; a = math.acos(max(-1, min(1, (np.trace(E) - 1) / 2))); ax = np.array([E[2, 1] - E[1, 2], E[0, 2] - E[2, 0], E[1, 0] - E[0, 1]]) / (2 * math.sin(a) + 1e-12); return [M[i] @ rot(ax, -a * i / NF) for i in range(NF)]
ROT = rolls()
def ball(fi):
    o = []; tau = fi / FPS / ST; f = tau % 1; w = (f - HOP) / (1 - HOP); z = 1.5 * w * (1 - w) if w > 0 else 0
    for j in range(NBL): k = PH ** -j; o += [*pos(tau - j, tau), (RB * .74 + z * (1 if j == 0 else .6)) * k, RB * k, *ROT[int(fi - j * ST * FPS) % NF].reshape(-1).tolist()]
    return np.array(o, np.float32)
TX = None
def text():
    from PIL import ImageFilter, ImageFont
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).rectangle((-200, -200, W + 200, 235), fill=120); sh = sh.filter(ImageFilter.GaussianBlur(85)); im.paste((34, 22, 14, 255), (0, 0), sh); d = ImageDraw.Draw(im); f = ImageFont.truetype(SERIF, 74)
    def trk(y, s, f, tr, c):
        w = sum(d.textlength(q, font=f) for q in s) + tr * (len(s) - 1); x = W / 2 - w / 2
        for q in s: d.text((x, y), q, font=f, fill=c, anchor="ls"); x += d.textlength(q, font=f) + tr
    trk(190, "GOLDEN RATIO", f, 9, (250, 234, 206, 255)); trk(244, "1.6180339887498948482…", ImageFont.truetype(SERIF, 38), 5, (246, 222, 178, 255))
    q = np.asarray(im)[0:600]; a = q[..., 3:].astype(np.uint16); return (q[..., :3] * a // 255).astype(np.uint8), 255 - a
def frame(fi):
    global TX
    if TX is None: TX = text()
    fi %= NF; tau = fi / FPS / ST; im = np.zeros((H, W, 3), np.uint8); p = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t)); b = ball(fi); pr = np.array([ST, GW, HF, rise(tau % 1, tau >= 7)], np.float32); cam = camera(tau)
    LIB.render(p(im, ctypes.c_uint8), W, H, 0, H, p(TEX, ctypes.c_uint8), ctypes.c_double(tau), -math.floor(tau + 1e-6), p(cam, ctypes.c_float), p(b, ctypes.c_float), NBL, p(pr, ctypes.c_float), SS)
    im[:600] = cv2.add((im[:600] * TX[1] // 255).astype(np.uint8), TX[0]); return im
def audio(path):
    from scipy.signal import butter, sosfilt, oaconvolve
    from onjikken3 import saw_ens, hz
    MEL = [78, 76, 74, 73, 71, 69, 71, 73]; n = int((DUR * 2 + 5) * SR); y = np.zeros((n, 2), np.float32); ST_ = np.zeros((n, 2), np.float32); rng = np.random.default_rng(3); tt = np.arange(n) / SR
    def add(x, t, g, pan=.5, b=None):
        b = y if b is None else b; x = np.asarray(x, np.float32); i = int(t * SR); m = min(len(x), n - i)
        if m <= 0: return
        if x.ndim > 1 and b is ST_: b[i:i + m] += x[:m] * g; return
        x = x.mean(1) if x.ndim > 1 else x; b[i:i + m, 0] += x[:m] * g * math.cos(pan * math.pi / 2) * 1.41; b[i:i + m, 1] += x[:m] * g * math.sin(pan * math.pi / 2) * 1.41
    rn = lambda x: x / (np.abs(x).max() + 1e-9)
    for k in range(2 * NS + 1):
        s = k % 8; c = (s + 1) % 8; t = k * ST; r, t3, f5 = K.CANON[c]; tn = K.canon_tones(c, 38, 100); near = lambda m: min(tn, key=lambda v: abs(v - m)); G = .46 + .54 * (s / 7) ** 1.5; m0 = MEL[c]          # G：床が大きくなるほど音も大きい。7枚めは主和音
        for q, m in enumerate([m0, near(m0 - 9), near(m0 - 5), near(m0 - 9), near(m0 - 2), near(m0 - 5), near(m0 + 4), near(m0 - 5)]): add(rn(K.knock(m, .8, "wood" if q % 2 == 0 else "bamboo", q % 3)), t + q * ST / 8, (.52, .28, .34, .28, .38, .28, .36, .30)[q] * (.55 + .45 * G), .5 + .25 * math.sin((k + q / 8) * math.pi / 2))
        g0 = MEL[(c - 1) % 8] - 12
        for q, m in enumerate((g0, g0 - 5, g0 - 2, g0 + 4)): add(rn(K.knock(near(m), .8, "hollow", q % 3)), t + q * ST / 4, (.26, .15, .18, .15)[q], .5 - .25 * math.sin((k + q / 4) * math.pi / 2))
        add(rn(K.note(m0, .9)), t, .30 * G)
        L = int(2.4 * SR); to = np.arange(L) / SR; fr = 40 + 14 * (1 - G) + 62 * np.exp(-to / .025); th = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-to / (.12 + .42 * G ** 2)) + .5 * sosfilt(butter(2, [120, 500 + 1500 * G], "band", fs=SR, output="sos"), rng.normal(0, 1, L)) * np.exp(-to / (.018 + .05 * G)); add(rn(th), t, 1.0 * G)          # はまる音：大きい床ほど低く長い
        rr = r
        while rr > 45: rr -= 12
        while rr < 34: rr += 12
        add(rn(K.knock(rr + 12, .9, "hollow", 0)), t, .42 * G)
        Ls = int((.62 if s < 7 else .36) * ST * SR); u = np.arange(Ls) / Ls; ru = sosfilt(butter(2, [70, 420], "band", fs=SR, output="sos"), rng.normal(0, 1, Ls)) * u ** 2 * np.minimum(1, (1 - u) / .03); add(rn(ru), t + (.30 if s < 7 else .56) * ST, .16 * (.34 + .66 * (((s + 1) % 8) / 7) ** 1.5))      # せり上がる音
        Lc = int((ST + .7) * SR); e = np.concatenate([np.sin(np.linspace(0, np.pi / 2, int(.18 * SR))) ** 2, np.ones(Lc - int(.18 * SR) - int(.7 * SR)), np.cos(np.linspace(0, np.pi / 2, int(.7 * SR))) ** 2])[:, None].astype(np.float32)
        v = [(rr, .9), (rr + 12, .8), (rr + 12 + (f5 - r) % 12, .55), (rr + 24 + (t3 - r) % 12, .42), (m0 - 12, .55)] + ([(m0, .5), (rr + 24 + (f5 - r) % 12, .35)] if s >= 4 else []) + ([(m0 + 12, .35)] if s >= 6 else [])
        for m, a in v: add(saw_ens(int(m), Lc, np.random.default_rng(int(m) * 7 + s), 5, 9) * e, t, a * .5, .5, ST_)
        if s == 7:
            for m in (74, 78, 81, 86): add(rn(K.note(m, .9)), t, .22, .5 + (m - 80) * .03)
    tau = (tt / ST) % 8; up = np.interp(tau, [0, 1, 3, 5, 6, 6.95, 7.0, 7.35, 7.9, 8], [.10, .12, .20, .38, .56, .86, 1.0, .85, .20, .10]); fc = 300 * 2 ** (4.4 * up); F = [220, 480, 1050, 2300, 5000, 9000]; ps = np.clip(np.interp(np.log(fc), np.log(F), np.arange(6)), 0, 5); o = np.zeros_like(ST_)
    for j, f in enumerate(F): o += sosfilt(butter(2, f, fs=SR, output="sos").astype(np.float32), ST_, axis=0).astype(np.float32) * np.clip(1 - np.abs(ps - j), 0, 1)[:, None].astype(np.float32)
    o *= up[:, None].astype(np.float32); o /= np.percentile(np.abs(o[::7]), 99.9); y += o * .85
    ir = rng.normal(0, 1, (int(3.2 * SR), 2)) * np.exp(-np.arange(int(3.2 * SR)) / SR / .62)[:, None]; ir = sosfilt(butter(1, [200, 4500], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); y += np.stack([oaconvolve(y[:, q], ir[:, q])[:n] for q in range(2)], -1) * .22
    y = y[int(DUR * SR):int(2 * DUR * SR)]
    def w(z):
        z.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; return float(s.split("I:")[1].split("LUFS")[0]), s
    y /= np.abs(y).max()
    for _ in range(3): I, s = w(y); y = y * 10 ** ((-15 - I) / 20); y = np.where(np.abs(y) > .55, np.sign(y) * (.55 + .29 * np.tanh((np.abs(y) - .55) / .29)), y)
    I, s = w(y); print(" ".join(s.split()), "つなぎ目", np.abs(y[-1] - y[0]).max())
def part(q):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", f"{BD}/v{q}.mp4"], stdin=subprocess.PIPE)
    for fi in range(NF * q // 2, NF * (q + 1) // 2): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        import time
        z = time.time()
        for n, u in enumerate((.02, .8, 2.5, 4.85, 6.4, 7.02, 7.45, 7.85)): Image.fromarray(frame(int(round(u * ST * FPS)))).save(f"{BD}/s{n}.jpg", quality=92)
        print("秒/コマ", (time.time() - z) / 8); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=500:-1,tile=4x2", "-frames:v", "1", f"{BD}/m.jpg"])
    if sys.argv[1] in ("audio", "all"): audio(f"{BD}/a.wav")
    if sys.argv[1] == "all":
        import multiprocessing as mp
        ps = [mp.Process(target=part, args=(q,)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "output/goldrise_ja.mp4"], check=True); print("書き出し")
