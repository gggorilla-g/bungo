# onjikken.py — 「音楽実験室」試作：円 → 直線 → 時間の線 → 波 → 円（16:9・60秒・ループ）
#   指示書 docs/long/ongaku_jikken_shijisho.txt、台本 docs/long/ongaku_jikken_01_daihon.txt
#   共通データ VO（周期・位相・半径・高さ・色）と EV（発音の時刻）を、絵も音も同じものから読む
#   決まり：
#     ・8個の玉は12秒で 4〜11周。半径は周期に比例させる → 全部の玉が同じ速さ V → 道のりがそのまま時間
#     ・円→直線：道の長さを変えずに曲がり具合（曲率）だけを 1/r から 0 にする
#     ・直線→時間の線：全部そろう24秒で、始点に戻さずに次の1周をつなぐ。速さが同じなので8個は横一列で進む
#     ・時間の線→波：円の横方向の成分 r·sin(2π·周回) を、同じ時間の線の上に立てる
#     ・鳴るのはいつも「1周を終えた瞬間」。形が変わっても時刻は変わらない
#   python3 tools/onjikken.py [stills|audio|all]
import math, os, sys, subprocess
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K
W, H, FPS, SR = 1920, 1080, 60, T.SR
CYC, NC = 12.0, 5; DUR = CYC * NC; CHL = CYC / 8; NV = 8; NF = int(DUR * FPS)
TURN = [4 + i for i in range(NV)]; PER = [CYC / n for n in TURN]; R = [PER[i] / PER[0] for i in range(NV)]; LAP = [2 * math.pi * r for r in R]; V = LAP[0] / PER[0]
TONE = [K.canon_tones(c, 50, 110)[:NV] for c in range(8)]
def hexc(i): u = i / (NV - 1); a = np.array([[236, 116, 142], [246, 168, 104], [238, 214, 118], [120, 204, 190]], float); x = u * 3; k = min(2, int(x)); return tuple(int(v) for v in a[k] + (a[k + 1] - a[k]) * (x - k))
VO = [dict(per=PER[i], phase=0.0, r=R[i], lap=LAP[i], col=hexc(i), pan=.2 + .6 * i / (NV - 1)) for i in range(NV)]
EV = sorted((round(k * PER[i], 6), i) for i in range(NV) for k in range(TURN[i] * NC))
S = T.sstep
K.MATERIALS["glassdry"] = dict(K.MATERIALS["glass"], taumax=.32, L=1.1, tc=.07)   # chordbreak と同じ、乾いたガラス
curl = lambda t: 1 - S(4.6, 11.4, t) + S(51.2, 57.2, t)                       # 1＝円 0＝直線
amp = lambda t: S(28.0, 32.5, t) - S(42.0, 46.6, t)                          # 波の高さ
free = lambda t: 24.0 <= t < 48.0                                            # 始点に戻さず先へ進む区間
MAT = lambda t: "glassdry" if (t < 8 or t >= 53) else "bamboo" if t < 24 else "wood" if t < 30 else "hollow" if t < 45 else "bamboo"

MG = {'glassdry': 0.15, 'bamboo': 1.0, 'wood': 0.81, 'hollow': 0.88}                 # 音色ごとの大きさをそろえる倍率
def audio(path):
    n0 = int(DUR * SR); a = T.Audio(2 * DUR + 4, max_same=6, window=.012)          # 2周ぶん作って後ろの1周を使う（残響ごと頭へつながる）
    for q in range(2):
        for t, i in EV + [(DUR, i) for i in range(NV) if q]: c = int((t % CYC + 1e-6) // CHL) % 8; m = MAT(t % DUR); a.note(q * DUR + t, TONE[c][i], vel=(.60 + .28 * (1 - i / NV)) * MG[m], pan=VO[i]["pan"], mat=m)
    pads = [(r, r + 12, f5 + 12) for r, _, f5 in (K.CANON[c] for c in range(8))]; under = K.pad([pads[q % 8] for q in range(16 * NC + 3)], CHL, 2 * DUR + 4, .042)
    a.write(path + ".w.wav", room=(.10, .9), under=under); x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path + ".w.wav", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2); y = x[n0:2 * n0]
    y.astype(np.float32).tofile(path + ".f32"); src = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32"]
    q = subprocess.run(["ffmpeg", *src, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(q.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0]); gain = 10 ** ((-15.5 - I) / 20); pk = float(np.abs(y).max()) * gain
    z = y * gain; z = np.where(np.abs(z) > .7, np.sign(z) * (.7 + .15 * np.tanh((np.abs(z) - .7) / .15)), z); print("もとの音量", I, "山", round(pk, 2)); z.astype(np.float32).tofile(path + ".f32")   # 倍率は全体で1つ（ループのため）
    subprocess.run(["ffmpeg", "-v", "error", "-y", *src, path], check=True)

# ---------- 道（すべての形を1つの式で） ----------
HY = lambda i, c: (i - (NV - 1) / 2) * (.235 * c + .47 * (1 - c))            # 積む高さ（円では詰めて角笛の形、線では広げる）
def path(i, s, c, a, t):
    """道のり s の点の位置。c＝曲がり具合、a＝波の高さ"""
    k = c / R[i]; s = np.asarray(s, float)
    x, z = (np.sin(k * s) / k, (1 - np.cos(k * s)) / k) if k > 1e-5 else (s, s * 0)
    gx = -math.pi * (1 - c); y = HY(i, c) + a * .42 * R[i] * np.sin(2 * math.pi * s / LAP[i])
    return np.stack([x + gx, y, z - R[i] * c], -1)
TC = 2 * (math.pi + .5) / V                                                  # 追いつく（止まる）のにかける時間
ISS = lambda u: (lambda q: TC * (q ** 3 - q ** 4 / 2))(min(1, max(0, u / TC))) + max(0, u - TC)      # なめらかな加速を時間で足したもの
def camera(t):
    c = curl(t); el = math.radians(6 + 27 * c); sc = 268 + 86 * c; cx = 0.0; w = S(24, 28, t) * (1 - S(47.5, 51.5, t)); sc -= 30 * w
    if free(t): u = t - 24; cx = V * ISS(u) + 1.7 * (S(4, 9, u) - S(17, 23, u))
    elif 48 <= t < 48 + TC: u = t - 48; cx = -math.pi - .5 + V * (u - ISS(u))
    return el, sc, cx
def project(P, cam):
    el, sc, cx = cam; x, y, z = P[..., 0] - cx, P[..., 1], P[..., 2]; ce, se = math.cos(el), math.sin(el); d = z * ce - y * se * 0; Y = y * ce + z * se; f = 9 / (9 + d); return np.stack([W / 2 + x * sc * f, H / 2 + 14 - 66 * (sc - 238) / 116 * min(1, max(0, (el - .105) / .47)) - Y * sc * f], -1), f
def mkbg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.hypot((xx - W / 2) / W, (yy - H * .52) / H * .8); c = np.array([30, 27, 34], np.float32)[None, None] * (1 - .72 * np.clip(d * 1.7, 0, 1) ** 1.3)[..., None]; c += np.random.default_rng(1).normal(0, .9, (H, W, 1)); return np.clip(c, 0, 255).astype(np.uint8)
def pre(p): return (p[..., :3] * p[..., 3:4] * 255).astype(np.float32), (1 - p[..., 3:4]).astype(np.float32)
SPB = [T.sprite(VO[i]["col"], 40) for i in range(NV)]
def ball(im, i, x, y, r):
    k = r / 40; s = SPB[i]; h, w = s.shape[:2]; M = np.float32([[k, 0, 0], [0, k, 0]]); hw = int(w * k) + 3; x0, y0 = math.floor(x - w * k / 2), math.floor(y - h * k / 2); M[0, 2], M[1, 2] = x - w * k / 2 - x0, y - h * k / 2 - y0
    q = cv2.warpAffine(np.dstack([s[..., :3] * s[..., 3:4], s[..., 3]]).astype(np.float32), M, (hw, hw), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + hw), min(H, y0 + hw)
    if X1 <= X0 or Y1 <= Y0: return
    q = q[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; g = im[Y0:Y1, X0:X1]; g[:] = np.clip(g * (1 - q[..., 3:4]) + q[..., :3] * 255, 0, 255).astype(np.uint8)
mix = lambda c, k, b=(26, 23, 30): tuple(int(b[q] + (c[q] - b[q]) * k) for q in range(3))
def poly(im, p, c, w): cv2.polylines(im, [np.round(np.clip(p, -4000, 6000) * 16).astype(np.int32)], False, c, w, cv2.LINE_AA, 4)
def ring(im, p, r, c, w=2): cv2.circle(im, tuple(int(v * 16) for v in np.clip(p, -4000, 6000)), int(r * 16), c, w, cv2.LINE_AA, 4)
BG = None
def frame(fi):
    global BG
    if BG is None: BG = mkbg()
    im = BG.copy(); t = (fi / FPS) % DUR; c, a = curl(t), amp(t); cam = camera(t); u = t - 24; fr = free(t); balls = []
    order = range(NV)
    for i in order:                                                          # 道
        col = VO[i]["col"]
        if fr:
            lo = max(0, V * u - 9); hi = min(V * 24 + LAP[i], V * u + 13); g = S(0, 2.2, u); g2 = 1.0
            base = 0.0 if u < 12 else V * 24                                 # 出発の1周ぶんは、いつも見えている線
            ss = np.linspace(lo, hi, 700); P, _ = project(path(i, ss, 0, a, t), cam); own = (ss <= LAP[i]) if u < 12 else (ss >= V * 24); k = g if u < 12 else g2
            if k > .02: poly(im, P, mix(col, .42 * k), 3)
            if own.sum() > 1: poly(im, P[own], mix(col, .42), 3)
            for q in range(int(math.ceil(lo / LAP[i])), int(hi / LAP[i]) + 1):   # 1周の区切り＝鳴る所
                p, _ = project(path(i, q * LAP[i], 0, a, t), cam); kk = 1 if (q <= 1 and u < 12) or q * LAP[i] >= V * 24 - 1e-6 else k; past = V * u >= q * LAP[i] - 1e-6; cv2.circle(im, tuple(int(v * 16) for v in p), 7 * 16, mix(col, (.95 if past else .30) * kk), -1, cv2.LINE_AA, 4) if kk > .03 else None
            s = V * u; al = 1
        else:
            P, _ = project(path(i, np.linspace(0, LAP[i], 200), c, 0, t), cam); poly(im, P, mix(col, .42), 3); s = (t % PER[i]) * V; al = 1
            if 48 <= t < 51:                                                 # 通りすぎた線は薄れていく
                k = 1 - S(48.2, 50.8, t); ss = np.linspace(-9, 0, 300); P, _ = project(path(i, ss, 0, 0, t), cam); poly(im, P, mix(col, .42 * k), 3)
                for q in range(1, int(9 / LAP[i]) + 1): cv2.circle(im, tuple(int(v * 16) for v in project(path(i, -q * LAP[i], 0, 0, t), cam)[0]), 7 * 16, mix(col, .95 * k), -1, cv2.LINE_AA, 4)
            for q in (0, 1): p, _ = project(path(i, q * LAP[i], c, 0, t), cam); ring(im, p, 7, mix(col, .75), 2)
        tl = np.linspace(max(0 if not fr else 0, s - 1.5), s, 26); P, _ = project(path(i, tl, 0 if fr else c, a if fr else 0, t), cam)   # 通ったあと
        for q in range(25): poly(im, P[q:q + 2], mix(col, .42 + .58 * (q / 25) ** 1.6), 3 + (q > 12) + (q > 19))
        e = t % PER[i]; hit = math.exp(-e / .16)                             # 鳴った所の輪
        if hit > .03: q0 = round((t - e - 24) / PER[i]) * LAP[i] if fr else 0; p, _ = project(path(i, q0, 0 if fr else c, a if fr else 0, t), cam); ring(im, p, 12 + 34 * (1 - hit), mix(col, hit), 3); (not fr) and ring(im, project(path(i, LAP[i], c, 0, t), cam)[0], 12 + 34 * (1 - hit), mix(col, hit), 3)
        p, f = project(path(i, s, 0 if fr else c, a if fr else 0, t), cam); balls.append((p, f, i))
    g = np.array([project(path(i, 0, c, 0, t), cam)[0] for i in range(NV)])
    if not fr: poly(im, g, (150, 142, 134), 2)                               # 基準線（全部の1周の始まり）
    poly(im, np.array([b[0] for b in balls]), (214, 204, 190), 2)            # 玉をつなぐ紐
    for p, f, i in sorted(balls, key=lambda b: b[1]): h = 1 + .16 * math.exp(-(t % PER[i]) / .08); ball(im, i, p[0], p[1], (17 + 6 * c) * f * h)
    return im

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_onjikken"; os.makedirs(BD, exist_ok=True); assert all(abs(LAP[i] / PER[i] - V) < 1e-9 for i in range(NV)); print("発音", len(EV), "速さ", round(V, 3))
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav")
    if cmd == "stills":
        import time
        for n, t in enumerate((1.3, 7.2, 14.3, 25.2, 27.0, 34.7, 40.3, 46.0, 47.9, 48.6, 50.5, 54.6)): Image.fromarray(frame(int(round(t * FPS)))).save(f"{BD}/s{n:02d}.jpg", quality=92)
        z = time.time(); [frame(2000 + q) for q in range(40)]; print("ms/コマ", (time.time() - z) / 40 * 1000); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%02d.jpg", "-vf", "scale=800:-1,tile=3x4:padding=6", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    if cmd == "all":
        out = "output/onjikken_proto.mp4"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("書き出し", out)
