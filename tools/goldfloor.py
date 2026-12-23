# goldfloor.py — 黄金らせんの溝をボールが転がり、進む先の床がせり上がる（18秒ループ）
#   持ち主 12/23：床の穴を台がふさぐ動画（@SatisfyingShortly）を見せて「これを黄金比で」「おともくみあわせて跳ねるボールも」→「跳ねるボールが案内人みたいな感じで」
#     →「黄金螺旋の溝をボールが転がってどんどん黄金比が競り上がってきてループというのはどうだろう」「カノン進行が入るくらいの尺で」
#   きまり：
#     ・黄金比の長方形から正方形を1枚とると、1/φ の同じ形が90°回って残る。その正方形が1段ずつ低い階段になっていて、全部がいつもせり上がっている
#     ・ボールは正方形1枚を 2.25秒で通る。次の正方形はボールが着く瞬間にちょうど床の高さになる（はまる音）。ボールは境目だけ小さく跳ねて次へうつる
#   見た目：持ち主 12/23 の見本「こういうしつかんどうっすか」＝クリーム色の石膏に彫った溝・真ちゅうの縁と側面・金の玉・あめ色のガラス玉。文字は英語だけ（「キャプションは英語でいい。見ればわかるから」）
#     ・ガラス玉は1枚おくれで同じ道を追う（カノン。1オクターブ下）
#     ・溝は正方形の中の4分の1円。つながると黄金らせん。ふちの鋲（1枚に8つ）をボールが通ると音が鳴る
#     ・カメラは1枚ごとに φ 倍ずつ寄る＝画面の中のボールの大きさはいつも同じ。1枚＝1和音、8枚でカノン進行が1周して絵ももとにもどる
#   python3 tools/goldfloor.py stills|all → output/goldfloor_ja.mp4
import os, sys, math, subprocess, ctypes, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
import trendkit as T, kalimba as K, enaccent as EA
W, H, FPS, SR = T.W, T.H, T.FPS, T.SR; ST = 2.25; NS = 8; DUR = ST * NS; NF = int(DUR * FPS); PH = (1 + 5 ** .5) / 2; BD = "build_goldfloor"; os.makedirs(BD, exist_ok=True); SS = 4; SERIF = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"; RB, GW, DEP = .135, .098, .85; NBL = 2; HOP = .80
P0 = (1 + 1j) / (1 + 1j / PH)
def lib():
    so = f"{BD}/gf.so"; src = "tools/goldfloor.c"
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
LIB = lib(); TEX = tex(); PIT, YAW, DIST = math.radians(58), math.radians(90), 7.25
F_ = np.array([math.cos(PIT) * math.cos(YAW), math.cos(PIT) * math.sin(YAW), -math.sin(PIT)]); R_ = np.array([math.sin(YAW), -math.cos(YAW), 0]); U_ = np.cross(R_, F_); LGT = R_ * -.85 + np.array([F_[0], F_[1], 0]) * .55 + np.array([0, 0, 1.15])
CAM = np.array([*(-F_ * DIST), *F_, *R_, *U_, 1640, 1075, *LGT], np.float32)
def at(u):
    """らせんの上の場所（画面の大きさに直した座標）。u＝進んだ枚数"""
    L = math.floor(u + 1e-9); a = (u - L) * math.pi / 2; z = (1 - math.cos(a) + 1j * math.sin(a) - P0) * PH ** 0; return L, z
def pos(u, tau): L, z = at(u); z = z * PH ** (tau - L) * (-1j) ** (L % 4); return np.array([z.real, z.imag])
def rot(ax, a): x, y, z = ax; c, s = math.cos(a), math.sin(a); Q = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * Q + (1 - c) * Q @ Q
def rolls():
    """ボールの向き（溝を転がった分だけ回る）。18秒でもとの向きにもどるよう、残りをうすく全体に配る"""
    M = [np.eye(3)]
    for i in range(NF):
        t0, t1 = i / FPS / ST, (i + 1) / FPS / ST; d = pos(t1, t1 * 0 + t0) - pos(t0, t0); n = np.linalg.norm(d); M.append(rot(np.array([-d[1], d[0], 0]) / n, n / RB) @ M[-1])
    E = M[NF]; a = math.acos(max(-1, min(1, (np.trace(E) - 1) / 2))); ax = np.array([E[2, 1] - E[1, 2], E[0, 2] - E[2, 0], E[1, 0] - E[0, 1]]) / (2 * math.sin(a) + 1e-12); return [M[i] @ rot(ax, -a * i / NF) for i in range(NF)]
ROT = rolls()
def ball(fi):
    o = []
    for j in range(NBL):
        tau = fi / FPS / ST; f = tau % 1; k = PH ** j; x = pos(tau - j + (8 if tau < j else 0), tau + (8 if tau < j else 0)); w = (f - HOP) / (1 - HOP); z = .62 * w * (1 - w) if w > 0 else 0; o += [*x, (RB * .74 + z) * k, RB * k, *ROT[int(fi - j * ST * FPS) % NF].reshape(-1).tolist()]
    return np.array(o, np.float32)
TX = None
def text():
    from PIL import ImageFilter, ImageFont
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).rectangle((-200, -200, W + 200, 235), fill=190); sh = sh.filter(ImageFilter.GaussianBlur(85)); im.paste((34, 22, 14, 255), (0, 0), sh); d = ImageDraw.Draw(im); f = ImageFont.truetype(SERIF, 74)
    def trk(y, s, f, tr, c):
        w = sum(d.textlength(q, font=f) for q in s) + tr * (len(s) - 1); x = W / 2 - w / 2
        for q in s: d.text((x, y), q, font=f, fill=c, anchor="ls"); x += d.textlength(q, font=f) + tr
    trk(190, "GOLDEN RATIO", f, 9, (250, 234, 206, 255)); trk(244, "1.6180339887498948482…", ImageFont.truetype(SERIF, 38), 5, (246, 222, 178, 255))
    q = np.asarray(im)[0:600]; a = q[..., 3:].astype(np.uint16); return (q[..., :3] * a // 255).astype(np.uint8), 255 - a
def frame(fi):
    global TX
    if TX is None: TX = text()
    fi %= NF; tau = fi / FPS / ST; im = np.zeros((H, W, 3), np.uint8); p = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t)); b = ball(fi); pr = np.array([ST, GW, DEP], np.float32)
    LIB.render(p(im, ctypes.c_uint8), W, H, 0, H, p(TEX, ctypes.c_uint8), ctypes.c_double(tau), math.floor(tau + 1e-6) + 1, p(CAM, ctypes.c_float), p(b, ctypes.c_float), NBL, p(pr, ctypes.c_float), SS)
    im[:600] = cv2.add((im[:600] * TX[1] // 255).astype(np.uint8), TX[0]); return im
def audio(path):
    MEL = [78, 76, 74, 73, 71, 69, 71, 73]; n = int((DUR * 2 + 4) * SR); y = np.zeros((n, 2), np.float32); rng = np.random.default_rng(3)
    def add(x, t, g, pan=.5):
        x = np.asarray(x, np.float32); x = x.mean(1) if x.ndim > 1 else x; i = int(t * SR); m = min(len(x), n - i)
        if m > 0: y[i:i + m, 0] += x[:m] * g * math.cos(pan * math.pi / 2) * 1.41; y[i:i + m, 1] += x[:m] * g * math.sin(pan * math.pi / 2) * 1.41
    rn = lambda x: x / (np.abs(x).max() + 1e-9)
    from scipy.signal import butter, sosfilt
    for k in range(2 * NS):
        c = k % 8; t = k * ST; r, t3, f5 = K.CANON[c]; tn = K.canon_tones(c, 50, 100)
        near = lambda m: min(tn, key=lambda v: abs(v - m)); m0 = MEL[c]; seq = [m0, near(m0 - 9), near(m0 - 5), near(m0 - 9), near(m0 - 2), near(m0 - 5), near(m0 + 4), near(m0 - 5)]
        for q, m in enumerate(seq): add(rn(K.knock(m, .8, "wood" if q % 2 == 0 else "bamboo", q % 3)), t + q * ST / 8, (.62, .30, .38, .30, .44, .30, .40, .32)[q], .5 + .28 * math.sin((k + q / 8) * math.pi / 2))
        add(rn(K.note(m0, .9)), t, .34); m2 = MEL[(c - 2) % 8] - 12; add(rn(K.knock(near(m2), .8, "hollow", 0)), t + ST / 2, .26, .4)
        g0 = MEL[(c - 1) % 8]
        for q, m in enumerate([near(v - 12) for v in (g0, g0 - 9, g0 - 5, g0 - 9, g0 - 2, g0 - 5, g0 + 4, g0 - 5)]): add(rn(K.knock(m, .8, 'hollow', q % 3)), t + q * ST / 8, (.34, .10, .16, .10, .20, .10, .16, .12)[q], .5 - .28 * math.sin((k + q / 8) * math.pi / 2))      # ガラス玉（1枚おくれ・1オクターブ下）
        L = int(.9 * SR); to = np.arange(L) / SR; fr = 56 + 60 * np.exp(-to / .02); th = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-to / .15) + .45 * sosfilt(butter(2, [160, 1100], "band", fs=SR, output="sos"), rng.normal(0, 1, L)) * np.exp(-to / .022); add(rn(th), t, .62)      # 床がはまる音
        rr = r
        while rr > 47: rr -= 12
        add(rn(K.knock(rr + 12, .9, "hollow", 0)), t, .45)
        Ls = int(HOP * ST * SR); u = np.arange(Ls) / Ls; ro = sosfilt(butter(2, [180, 900], "band", fs=SR, output="sos"), rng.normal(0, 1, Ls)) * np.minimum(1, u / .05) * np.minimum(1, (1 - u) / .03); add(ro / 3, t, .018)      # 転がる音（跳ねている間は止まる）
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON] * 2; pd = np.asarray(K.pad(ch, ST, n / SR, .05), np.float32); pd = pd if pd.ndim == 2 else np.stack([pd] * 2, -1); m = min(n, len(pd)); y[:m] += pd[:m] * 1.2
    from scipy.signal import oaconvolve
    ir = rng.normal(0, 1, (int(1.4 * SR), 2)) * np.exp(-np.arange(int(1.4 * SR)) / SR / .28)[:, None]; ir = sosfilt(butter(1, [300, 5000], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); y += np.stack([oaconvolve(y[:, q], ir[:, q])[:n] for q in range(2)], -1) * .16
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
        for n, u in enumerate((0, .25, .5, .75, .9, 1.4, 2.6, 3.5)): Image.fromarray(frame(int(round(u * ST * FPS)))).save(f"{BD}/s{n}.jpg", quality=92)
        print("秒/コマ", (time.time() - z) / 8); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=500:-1,tile=4x2", "-frames:v", "1", f"{BD}/m.jpg"])
    if sys.argv[1] in ("audio", "all"): audio(f"{BD}/a.wav")
    if sys.argv[1] == "all":
        import multiprocessing as mp
        ps = [mp.Process(target=part, args=(q,)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "output/goldfloor_ja.mp4"], check=True); print("書き出し")
