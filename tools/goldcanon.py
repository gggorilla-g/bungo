# goldcanon.py — Golden Spiral Canon（18秒ループ・文字なし）
#   持ち主 12/23 の制作指示：「途切れた軌道が玉の進行に合わせて完成していく快感と、黄金比によって永遠に同じ現象が続く不思議さを中心に」
#   きまり（θ＝90°ぶんの進み。1枚＝3秒。12/23 持ち主「もう少し窪んでて、さらにもう少しゆっくりでもいいかも」で溝を深く・遅く）：
#     ・溝は正確な対数らせん r = r0·φ^(-θ/90°)。黄金長方形から切りとった正方形のブロックを順に通る
#     ・ブロック n は、玉より少し遅れて上がる（12/23 持ち主「落ちちゃうくらいの感じ」）。玉は縁から外れて落ちかけ、上がってくるブロックに受け止められる。上がった床はそのまま平らに残る
#     ・玉は2つが1枚おくれで続く（カノン）。小さい真ちゅう＝旋律、大きい銀＝1和音おくれの下の声
#     ・カメラは回らず、1枚ごとに φ 倍に寄る。玉はらせんに沿って画面の中を回る（2周でループ）
#     ・ブロックがつながる瞬間と、玉が鋲を通る瞬間に音が鳴る。8枚＝カノン進行1周＝ループ
#   python3 tools/goldcanon.py stills|audio|all → output/goldcanon.mp4
import os, sys, math, subprocess, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import trendkit as T, kalimba as K
DR = bool(os.environ.get("DRAFT")); W, H, FPS, SR = T.W // (1 + DR), T.H // (1 + DR), T.FPS, T.SR; ST = 3.0; NS = 8; DUR = ST * NS; NF = int(DUR * FPS); PH = (1 + 5 ** .5) / 2; BD = "build_goldcanon"; os.makedirs(BD, exist_ok=True); SS = 2 if DR else 4
P0 = (1 + 1j) / (1 + 1j / PH); XC = .24; E0 = XC - P0; R0, A0 = abs(E0), math.atan2(E0.imag, E0.real); GW = .108; NBL = 2; SPIN = 17; RB = R0 * math.hypot(math.log(PH), math.pi / 2) * NS / (2 * math.pi * SPIN); DOWN = .62
def lib():
    so = f"{BD}/gc.so"; src = "tools/goldcanon.c"
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", src, "-o", so, "-lm"], check=True)
    return ctypes.CDLL("./" + so)
def tex():
    """上の面 8枚：偶数＝アイボリー、奇数＝大理石（うすい筋）。縮小版つき"""
    out = []
    for s in range(8):
        r = np.random.default_rng(70 + s); n = np.zeros((1024, 1024), np.float32)
        for q, a in ((5, .017), (11, .013), (37, .009), (130, .007)): n += a * cv2.resize(r.normal(0, 1, (q, q)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC)
        n += .010 * cv2.GaussianBlur(r.normal(0, 1, (1024, 1024)).astype(np.float32), (0, 0), 1.1) * 2; t = cv2.resize(r.normal(0, 1, (6, 6)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC) * .012
        a = np.array([233, 208, 180], np.float32) * r.uniform(.965, 1.02) * (1 + n)[..., None]; a[..., 0] *= 1 + t; a[..., 2] *= 1 - t; m = [np.clip(a, 0, 255).astype(np.uint8)]
        if s % 2:
            yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32) / 1024; wp = lambda q, a: a * cv2.resize(r.normal(0, 1, (q, q)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC); v = np.zeros((1024, 1024), np.float32)
            for fr, wd, am in ((2.1, .030, .20), (3.7, .016, .13), (6.3, .012, .08)): ag = r.uniform(.3, 1.2); p = (xx * math.cos(ag) + yy * math.sin(ag)) * fr + wp(5, .22) + wp(13, .07) + wp(40, .02); d = np.abs(p - np.round(p)); v += am * np.exp(-d / wd) * np.clip(.55 + wp(6, .45), 0, 1.3)
            b = np.array([238, 230, 219], np.float32) * (1 + n * .7 + wp(4, .012))[..., None]; b = b * (1 - v[..., None] * np.array([.62, .72, .86], np.float32)); m = [np.clip(b, 0, 255).astype(np.uint8)]
        while m[-1].shape[0] > 1: m.append(cv2.resize(m[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        out.append(np.concatenate([q.reshape(-1) for q in m]))
    return np.concatenate(out).astype(np.uint8)
LIB = lib(); TEX = tex(); PIT, YAW, DIST, LOOK = math.radians(52), A0 + math.radians(-6), 5.6, .10
F_ = np.array([math.cos(PIT) * math.cos(YAW), math.cos(PIT) * math.sin(YAW), -math.sin(PIT)]); R_ = np.array([math.sin(YAW), -math.cos(YAW), 0]); U_ = np.cross(R_, F_); LGT = R_ * -.80 + np.array([F_[0], F_[1], 0]) * .60 + np.array([0, 0, 1.15])
_d = -E0 / R0; CAM = np.array([*(np.array([_d.real * LOOK, _d.imag * LOOK, 0]) - R_ * .10 - F_ * DIST), *F_, *R_, *U_, 1640, 985, *LGT], np.float32)
def camera(tau):
    """12/23 持ち主「なんか酔う」：カメラは床に対して回さない（まっすぐ寄るだけ）。計算の座標は1枚ごとに90°回るので、そのぶんカメラを戻す。8枚＝2周でもとの向き"""
    a = math.pi / 2 * tau; c, s = math.cos(a), math.sin(a); o = CAM.copy()
    for k in (0, 3, 6, 9, 14): x, y = CAM[k], CAM[k + 1]; o[k], o[k + 1] = x * c - y * s, x * s + y * c
    o[12] *= W / 1080; o[13] *= W / 1080; return o
sst = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a))))
UP1, SPD, DEEP, GR = .25, .52, 1.15, 14.0
def drop(x):
    """玉が縁から外れて落ちかけた深さ（x＝境目を通ってからの進み）。上がってくるブロックに受け止められ、そのまま床の高さまで持ち上がる"""
    return max(-GR * x * x, height(x)) if 0 < x < UP1 else 0.0
def height(x):
    """ブロックの上の面（自分の大きさ=1）。x＝先頭の玉が入る時刻からの進み（枚）
    12/23 持ち主「競り上がってくる感じ。なんかポコポコしてる感じではなくて」：短く上下させない。2枚半かけて同じ速さで押し上がり、最後だけ止まる。2つめの玉（2枚おくれ）が渡りきるまで沈まない"""
    if x < UP1:
        d = UP1 - x; e = .05; q = d - e / 2 if d > e else d * d / (2 * e); return -min(DEEP, SPD * q) * PH ** -x          # 深さは画面の大きさで測る＝奥ほど深く下りる階段
    return 0.0                                                               # 12/23 持ち主「周りの石と段差のある感じがいや」：上がった床はもう沈まない。まわりは全部平ら
def spin(j, tau):
    """玉の回転：溝の向きに対して横の軸。8枚でちょうど SPIN 回転"""
    t = (-math.log(PH) - 1j * math.pi / 2) * E0 * 1j ** j; t /= abs(t); a = 2 * math.pi * SPIN * tau / NS + j; ax = np.array([-t.imag, t.real, 0]); x, y, z = ax; c, s = math.cos(a), math.sin(a); Q = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); Rm = np.eye(3) + s * Q + (1 - c) * Q @ Q; tv = np.array([t.real, t.imag, 0]); b = np.array([ax * .25 + np.array([0, 0, 1]) * .97, tv, np.cross(ax * .25 + np.array([0, 0, 1]) * .97, tv)]); b = np.array([b[1], b[2], b[0]]); return b @ Rm.T
def frame(fi):
    fi %= NF; tau = fi / FPS / ST; im = np.zeros((H, W, 3), np.uint8); p = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t)); o = []
    for j in range(NBL): k = PH ** j; e = E0 * k * 1j ** j; o += [e.real, e.imag, RB * .47 * k + (drop(tau % 1) * PH ** (tau % 1) if j == 0 else 0), RB * k, *spin(j, tau).reshape(-1).tolist()]
    b = np.array(o, np.float32); cam = camera(tau); pr = np.array([ST, GW, math.log(R0), A0], np.float32); hh = np.array([height(tau - (k - 24)) for k in range(64)], np.float32)
    LIB.render(p(im, ctypes.c_uint8), W, H, 0, H, p(TEX, ctypes.c_uint8), ctypes.c_double(tau), 0, p(cam, ctypes.c_float), p(b, ctypes.c_float), NBL, p(pr, ctypes.c_float), p(hh, ctypes.c_float), SS); return im
def glock(m, L=2.2): t = np.arange(int(L * SR)) / SR; f = 440 * 2 ** ((m - 69) / 12); return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, .75), (2.76, .30, .28), (5.40, .10, .10), (8.93, .04, .04)) if f * r < 18000) * np.minimum(1, t / .0012)
def piano(m, L=3.0, br=1.0):
    t = np.arange(int(L * SR)) / SR; f = 440 * 2 ** ((m - 69) / 12); x = 0
    for h in range(1, 13):
        fh = f * h * math.sqrt(1 + .0004 * h * h)
        if fh < 9000: x = x + (br ** h) * h ** -1.25 * abs(math.sin(math.pi * h / 7.3)) * (np.sin(2 * np.pi * fh * t) + .6 * np.sin(2 * np.pi * fh * 1.0007 * t + h)) * np.exp(-t * (.75 + .28 * h) * (f / 220) ** .45)
    return x * np.minimum(1, t / .004) * np.minimum(1, (L - t) / .2)
def audio(path):
    from scipy.signal import butter, sosfilt, oaconvolve
    MEL = [78, 76, 74, 73, 71, 69, 71, 73]; n = int((DUR * 2 + 5) * SR); y = np.zeros((n, 2), np.float32); rng = np.random.default_rng(3); rn = lambda x: x / (np.abs(x).max() + 1e-9)
    def add(x, t, g, pan=.5):
        x = np.asarray(x, np.float32); x = x.mean(1) if x.ndim > 1 else x; i = int(t * SR); m = min(len(x), n - i)
        if i >= 0 and m > 0: y[i:i + m, 0] += x[:m] * g * math.cos(pan * math.pi / 2) * 1.41; y[i:i + m, 1] += x[:m] * g * math.sin(pan * math.pi / 2) * 1.41
    pat = lambda m0, near: [m0, near(m0 - 9), near(m0 - 5), near(m0 - 9), near(m0 - 2), near(m0 - 5), near(m0 + 4), near(m0 - 5)]
    for k in range(2 * NS + 1):
        c = k % 8; t = k * ST; r, t3, f5 = K.CANON[c]; tn = K.canon_tones(c, 28, 104); near = lambda m: min(tn, key=lambda v: (abs(v - m), v)); rr = r
        while rr > 43: rr -= 12
        while rr < 32: rr += 12
        for q, m in enumerate(pat(MEL[c], near)):                                   # 小さい玉：旋律（グロッケンと木琴）
            v = (1, .50, .62, .48, .72, .50, .66, .54)[q]; add(rn(glock(m + 12)), t + q * ST / 8, .23 * v, .40); add(rn(K.knock(m, .7, "wood", q % 3)), t + q * ST / 8, .40 * v, .42)
        for q, m in enumerate(pat(near(MEL[(c - 2) % 8] - 12), near)):              # 大きい玉：1和音おくれの下の声（やわらかいピアノと低い木琴）
            v = (1, 0, .55, 0, .70, 0, .60, 0)[q]
            if v: add(rn(piano(m, 2.4, .86)), t + q * ST / 8, .36 * v, .60); add(rn(K.knock(m, .7, "hollow", q % 3)), t + q * ST / 8, .20 * v, .62)
        for m, g in ((rr, .40), (rr + 12, .26), (near(rr + 19), .15), (near(rr + 24), .12)): add(rn(piano(m, 3.4, .74)), t, g, .5)     # 画面の外の玉：低音
        tl = t - .03 * ST; L = int(.7 * SR); to = np.arange(L) / SR; lk = np.sin(2 * np.pi * np.cumsum(62 + 50 * np.exp(-to / .02)) / SR) * np.exp(-to / .11); add(rn(lk), tl, .42); add(rn(sosfilt(butter(2, [1400, 5200], "band", fs=SR, output="sos"), rng.normal(0, 1, L)) * np.exp(-to / .007)), tl, .07, .45); add(rn(glock(near(86), .8)), tl, .05, .45)      # つながる音
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON] * 2; pd = np.asarray(K.pad(ch, ST, n / SR, .05), np.float32); pd = pd if pd.ndim == 2 else np.stack([pd] * 2, -1); m = min(n, len(pd)); y[:m] += pd[:m] * .9
    ir = rng.normal(0, 1, (int(2.8 * SR), 2)) * np.exp(-np.arange(int(2.8 * SR)) / SR / .55)[:, None]; ir = sosfilt(butter(1, [250, 6000], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); y += np.stack([oaconvolve(y[:, q], ir[:, q])[:n] for q in range(2)], -1) * .24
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
        for n, u in enumerate((0, .3, .6, .75, .88, .96, 1.2, 1.5)): Image.fromarray(frame(int(round(u * ST * FPS)))).save(f"{BD}/s{n}.jpg", quality=92)
        print("秒/コマ", (time.time() - z) / 8); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%d.jpg", "-vf", "scale=500:-1,tile=4x2", "-frames:v", "1", f"{BD}/m.jpg"])
    if sys.argv[1] in ("audio", "all"): audio(f"{BD}/a.wav")
    if sys.argv[1] == "all":
        import multiprocessing as mp
        ps = [mp.Process(target=part, args=(q,)) for q in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]; open(f"{BD}/l.txt", "w").write("file 'v0.mp4'\nfile 'v1.mp4'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{BD}/l.txt", "-i", f"{BD}/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "output/goldcanon" + ("_draft" if DR else "") + ".mp4"], check=True); print("書き出し")
