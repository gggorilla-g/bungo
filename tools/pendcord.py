# pendcord.py — 振り子24個を1本の紐でつなぐ（12/24 持ち主「振り子を紐で繋ぐか」）。縦のショート・48秒でループ
#   きまり：48秒のあいだに、いちばん長い振り子が45往復、次が46往復 … いちばん短い振り子が68往復する長さ。だから48秒ごとに全部が一列にもどる。長さは (45/回数)^2 に比例
#   紐：となりの玉どうしを順に結ぶ1本（伸び縮みする紐）。24秒でジグザグ、16秒と32秒で3列を行き来する
#   音：金の玉（3つに1つ・8個）がまん中を右向きに通る瞬間に1音。長い振り子ほど低い。和音はカノン進行（3秒ごと）
#   python3 tools/pendcord.py stills|audio|all   DRAFT=1 で半分の大きさ
import os, sys, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw
import trendkit as T, kalimba as K, enaccent as EA
DR = 1 + bool(os.environ.get("DRAFT")); W, H, FPS, SR = T.W // DR, T.H // DR, T.FPS, T.SR; BD = "build_pendcord"; os.makedirs(BD, exist_ok=True)
N, P, K0, CL = 24, 48.0, 45, 3.0; NF = int(P * FPS); OFF = 2.0; AMP = 1.0; LMIN = 2.15; LEN = np.array([LMIN * ((K0 + N - 1) / (K0 + i)) ** 2 for i in range(N)])   # i=0 手前・長い … N-1 奥・短い。動画の頭はそろってから2秒後＝そろうのは終わりの2秒前
DY, D0, F0, CZ, YC = .15, 12.0, 4800 / DR, -3.62, 1000 / DR; GOLDS = set(range(0, N, 3)); RAD = .078
def state(t):
    a = 2 * math.pi * (K0 + np.arange(N)) * t / P; x = AMP * np.cos(a); return x, -np.sqrt(LEN ** 2 - x ** 2), DY * np.arange(N)
def proj(x, y, z): s = F0 / (D0 + y); return W / 2 + x * s, YC - (z - CZ) * s, s
def ball(r, base, pw, glint):
    """玉の絵（左上の窓明かり・縁の落ちこみ）。色×明るさ"""
    n = int(r * 2 + 6); q2 = 3; yy, xx = (np.mgrid[0:n * q2, 0:n * q2].astype(np.float32) + .5) / q2; u = (xx - n / 2) / r; v = -(yy - n / 2) / r; q = u * u + v * v; z = np.sqrt(np.clip(1 - q, 0, 1)); S = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0, 1))
    li = np.array([-.52, .62, .59]); li /= np.linalg.norm(li); dif = np.clip(u * li[0] + v * li[1] + z * li[2], 0, 1); s1 = np.clip(2 * z * (u * li[0] + v * li[1]) + (2 * z * z - 1) * li[2], 0, 1); k = .17 + .72 * dif ** 1.1 + .22 * S(.72, .97, s1) + .55 * S(.955, .995, s1); k *= 1 - .45 * S(.80, 1, np.sqrt(q)); k *= 1 + glint
    c = np.clip(k, 0, 1.5)[..., None]; col = np.array(base, np.float32) * c ** np.array(pw, np.float32); col = np.where(c > 1, col + (c - 1) * 150, col); a = np.clip((1 - np.sqrt(q)) * r + .5, 0, 1).astype(np.float32); return cv2.resize(np.clip(col, 0, 255).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA), cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
SC = [F0 / (D0 + DY * i) for i in range(N)]; RP = [RAD * (1.22 if i in GOLDS else .92) * SC[i] for i in range(N)]
SPR = [[ball(RP[i], *(((255, 188, 78), (.86, 1.06, 1.42)) if i in GOLDS else ((255, 240, 212), (.70, .76, .90))), g * .06) for g in range(8 if i in GOLDS else 1)] for i in range(N)]
def bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = np.exp(-(((xx - W * .5) / (W * .62)) ** 2 + ((yy - H * .53) / (H * .36)) ** 2))[..., None]; im = np.array([6, 7, 20], np.float32) + g * np.array([15, 19, 44]); im += np.random.default_rng(1).normal(0, .7, (H, W, 1)); return np.clip(im, 0, 255).astype(np.uint8)
BG = bg()
def put(im, spr, x, y):
    c, a = spr; n = a.shape[0]; fx, fy = x - n / 2, y - n / 2; ix, iy = math.floor(fx), math.floor(fy); M = np.float32([[1, 0, fx - ix], [0, 1, fy - iy]]); c = cv2.warpAffine(c, M, (n + 1, n + 1), borderMode=cv2.BORDER_REPLICATE); a = cv2.warpAffine(a, M, (n + 1, n + 1)); x0, y0, x1, y1 = max(0, ix), max(0, iy), min(W, ix + n + 1), min(H, iy + n + 1)
    if x1 <= x0 or y1 <= y0: return
    s = (slice(y0 - iy, y1 - iy), slice(x0 - ix, x1 - ix)); q = a[s][..., None]; im[y0:y1, x0:x1] = (im[y0:y1, x0:x1] * (1 - q) + c[s] * q).astype(np.uint8)
def seg(im, a, b, w, col): cv2.line(im, (round(a[0] * 16), round(a[1] * 16)), (round(b[0] * 16), round(b[1] * 16)), col, max(1, round(w)), cv2.LINE_AA, 4)
def thread(im, a, b):   # 吊る糸。文字の裏を通らないよう、上へ行くほど消える
    y0, y1 = 360 / DR, min(560 / DR, b[1]); f = lambda y: (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y); n = 8
    for k in range(n):
        q = (k + 1) / n; m = BG[0, 0]; seg(im, f(y0 + (y1 - y0) * k / n), f(y0 + (y1 - y0) * q), 1, tuple(int(v * q + (1 - q) * w) for v, w in zip((50, 52, 74), (12, 14, 34))))
    if b[1] > y1: seg(im, f(y1), b[:2], 1, (50, 52, 74))
TX = {}
def text(im, left):
    if DR > 1: return
    if left not in TX:
        q = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(q); T.fit_text(d, (W / 2, 190), "振り子24個を1本の紐でつなぐとこうなる", 56, 940, (246, 238, 226, 255)); T.fit_text(d, (W / 2, 278), "そろった" if left == 0 else f"あと{left}秒で一列にそろう", 66, 940, (248, 204, 82, 255)); EA.draw(d, W, top="24 PENDULUMS ON ONE CORD", bottom="THEY MEET AGAIN EVERY 48 SECONDS", jolt=None, ytop=112, ybot=1640); a = np.asarray(q); TX[left] = [(y0, y1, a[y0:y1, :, :3].astype(np.float32), a[y0:y1, :, 3:].astype(np.float32) / 255) for y0, y1 in ((80, 340), (1610, 1670))]
    for y0, y1, c, a in TX[left]: im[y0:y1] = (im[y0:y1] * (1 - a) + c * a).astype(np.uint8)
def frame(fi):
    t = (fi / FPS + OFF) % P; im = BG.copy(); x, z, y = state(t); p = [proj(x[i], y[i], z[i]) for i in range(N)]; top = [proj(0, y[i], 0) for i in range(N)]
    for i in range(N - 1, -1, -1): thread(im, top[i], p[i])
    for i in range(N - 1, -1, -1):
        if i < N - 1:
            a, b = p[i + 1], p[i]; w = SC[i] / 400 * DR; k = 1 - .35 * i / N; seg(im, (a[0], a[1] + 1.5 / DR), (b[0], b[1] + 1.5 / DR), 10 * w / DR, (int(74 * k), int(10 * k), int(12 * k))); seg(im, a, b, 7 * w / DR, (int(214 * k), int(44 * k), int(34 * k))); seg(im, (a[0], a[1] - 1.5 / DR), (b[0], b[1] - 1.5 / DR), 2 * w / DR, (int(250 * k), int(120 * k), int(92 * k)))
            put(im, SPR[i + 1][gl(i + 1, t)], a[0], a[1])
    put(im, SPR[0][gl(0, t)], p[0][0], p[0][1]); text(im, 0 if t < 1.6 else math.ceil(P - t)); return im
def gl(i, t):
    if i not in GOLDS: return 0
    per = P / (K0 + i); return int(round(7 * math.exp(-((t - .75 * per) % per) / .14)))
def notes():
    o = []; g = sorted(GOLDS)
    for q, i in enumerate(g):
        per = P / (K0 + i)
        for j in range(K0 + i): t = (j + .75) * per; tn = K.canon_tones(int((t + 1e-6) // CL) % 8, 45, 84); o.append((t, tn[round(q / (len(g) - 1) * (len(tn) - 1))], q / (len(g) - 1)))
    return sorted(o)
def audio(path):
    n = int(P * SR); y = np.zeros((n, 2), np.float64)
    def add(x, t, g, pan):
        x = np.asarray(x, np.float64); x = x.mean(1) if x.ndim > 1 else x; i = np.arange(int(t * SR), int(t * SR) + len(x)) % n; np.add.at(y[:, 0], i, x * g * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * g * math.sin(pan * math.pi / 2))
    rn = lambda x: x / (np.abs(x).max() + 1e-9)
    def bell(m, L=1.5): t = np.arange(int(L * SR)) / SR; f = 440 * 2 ** ((m - 69) / 12); return (np.sin(2 * np.pi * f * t) * np.exp(-t / .42) + .22 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t / .07) + .05 * np.sin(2 * np.pi * 9.2 * f * t) * np.exp(-t / .02)) * np.minimum(1, t / .0015) * np.minimum(1, (L - t) / .1)
    for t, m, q in notes(): add(bell(m), t, .30 * (1.1 - .45 * q), .3 + .4 * q); add(rn(K.knock(m, .6, "wood", int(t * 7) % 3)), t, .20, .3 + .4 * q)
    for c in range(16):
        r, t3, f5 = K.CANON[c % 8]
        while r > 50: r -= 12
        while r < 38: r += 12
        add(bell(r, 3.0), c * CL, .34, .5)
    y = np.roll(y, -int(OFF * SR), 0); y /= np.abs(y).max()
    for _ in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I = float(s.split("I:")[1].split()[0])
        if _ < 2: y *= 10 ** ((-15 - I) / 20); y = np.where(np.abs(y) > .6, np.sign(y) * (.6 + .24 * np.tanh((np.abs(y) - .6) / .24)), y)
    print("音", len(notes()), "1秒に", round(len(notes()) / P, 1), " ".join(s.split()))
def part(q):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", f"{BD}/v{q}.mp4"], stdin=subprocess.PIPE)
    for fi in range(NF * q // 2, NF * (q + 1) // 2): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        import time; z = time.time()
        for n, t in enumerate((0, 3, 8, 14, 16.2, 22, 30.1, 46)): Image.fromarray(frame(int(t * FPS))).save(f"{BD}/s{n}.jpg", quality=90)
        print("秒/コマ", round((time.time() - z) / 8, 3)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=500:-1,tile=4x2", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    audio(f"{BD}/a.wav")
    if sys.argv[1] == "all":
        import multiprocessing as mp
        ps = [mp.Process(target=part, args=(q,)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "output/pendcord_ja.mp4"], check=True); print("書き出し")
