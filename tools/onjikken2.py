# onjikken2.py — 「音楽実験室」試作2：円・波・譜面を同時につなぐ（16:9・84秒・ループ）
#   持ち主 12/23「カクカクしすぎないように。あとこれは長尺で、もっとこういう発想だと思うよ」（左に円、右に波、下に譜面、縦線1本の図）
#   決まり：
#     ・円の玉の高さ＝波の縦線の所の高さ（いつも横線でつながる）。波は右が未来で、左へ流れて円に着く
#     ・玉が3時の位置を下から上へ通る瞬間＝波が軸を上へ横切る点＝譜面の音符。3つとも同じ時刻に縦線へ着き、そこで鳴る
#     ・音符は波の軸の上の点が、そのまま下の線へ降りたもの（横の位置は変えない）
#     ・後半は円を先につなぐ（前の玉の上で次の玉が回る）。先端の高さ＝全部の波の和。先端の道すじは12秒で閉じる
#   python3 tools/onjikken2.py [stills|audio|all]
import math, os, sys, subprocess
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onjikken as O
T, K, S, SR, W, H, FPS = O.T, O.K, O.S, O.SR, O.W, O.H, O.FPS; poly, ring, mix = O.poly, O.ring, O.mix
CYC, NC = 12.0, 7; DUR = CYC * NC; CHL = CYC / 8; NF = int(DUR * FPS); NV = 8; TURN = list(range(2, 10)); PER = [CYC / n for n in TURN]
R = np.array([276 - 30 * i for i in range(NV)], float); IN = {2: 0.0, 4: 12.0, 6: 18.0, 3: 24.0, 8: 30.0, 5: 36.0, 7: 36.0, 9: 36.0}; OUT = {2: 999, 4: 80, 6: 79, 3: 78, 8: 77, 5: 76, 7: 75.2, 9: 74.4}
t0 = [IN[n] for n in TURN]; t1 = [OUT[n] for n in TURN]; COL = [O.hexc(NV - 1 - i) for i in range(NV)]; TONE = [K.canon_tones(c, 50, 110)[:NV] for c in range(8)]
VO = [dict(per=PER[i], r=R[i], start=t0[i], stop=t1[i], col=COL[i], pan=.25 + .5 * i / (NV - 1)) for i in range(NV)]
EV = sorted((round(k * PER[i], 6), i) for i in range(NV) for k in range(TURN[i] * NC) if t0[i] - 1e-6 <= k * PER[i] <= t1[i])
chain = lambda t: S(49.0, 58.5, t) - S(71.0, 77.5, t)                        # 0＝中心が同じ円 1＝先につないだ円
side = lambda t: S(5.0, 11.0, t) - S(78.0, 83.6, t)                          # 0＝円だけがまん中 1＝左に円、右に波
drop = lambda t: S(25.0, 31.5, t) - S(71.5, 77.0, t)                         # 音符が軸から譜面の線へ降りる
AX, VX = 392, 158.0                                                          # 波の軸の高さ、流れる速さ（px/秒）
MAT = lambda t: "glassdry" if t < 12 or t >= 78 else "bamboo" if t < 36 else "wood" if t < 54 else "hollow" if t < 72 else "bamboo"
def audio(path):
    n0 = int(DUR * SR); a = T.Audio(2 * DUR + 4, max_same=6, window=.012)
    for q in range(2):
        for t, i in EV + ([(DUR, 0)] if q else []): c = int((t % CYC + 1e-6) // CHL) % 8; m = MAT(t % DUR); a.note(q * DUR + t, TONE[c][i], vel=(.70 + .22 * (1 - i / NV)) * O.MG[m], pan=VO[i]["pan"], mat=m)
    pads = [(r, r + 12, f5 + 12) for r, _, f5 in (K.CANON[c] for c in range(8))]; under = K.pad([pads[q % 8] for q in range(16 * NC + 3)], CHL, 2 * DUR + 4, .050)
    a.write(path + ".w.wav", room=(.12, 1.1), under=under); x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path + ".w.wav", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2); y = x[n0:2 * n0]
    y.astype(np.float32).tofile(path + ".f32"); src = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32"]
    q = subprocess.run(["ffmpeg", *src, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(q.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0]); z = y * 10 ** ((-15.5 - I) / 20)
    z = np.where(np.abs(z) > .7, np.sign(z) * (.7 + .15 * np.tanh((np.abs(z) - .7) / .15)), z); z.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", *src, path], check=True)
XS = np.arange(0, 1500, 4.0); UW = [np.exp(0j)] * 0
BG = None
def frame(fi):
    global BG
    if BG is None: BG = O.mkbg()
    im = BG.copy(); t = (fi / FPS) % DUR; e, sd, dr = chain(t), side(t), drop(t); cx = 960 - 566 * sd; z = 1.22 - .22 * sd; cy = 540 - (540 - AX) * sd; x0 = cx + 366
    k = z * (1 - .745 * e); r = R * k; V = [S(t0[i], t0[i] + 1.4, t) * (1 - S(t1[i] - 1.6, t1[i], t)) if i else 1.0 for i in range(NV)]   # 声の濃さ
    A = np.array([S(t0[i], t0[i] + 1.8, t) * (1 - S(t1[i] - 1.8, t1[i], t)) if i else 1.0 for i in range(NV)])                       # つないだ円では、腕の長さもこの分だけ伸びる
    th = [2 * math.pi * t / PER[i] for i in range(NV)]; C = []; Q = []; c = np.array([cx, cy], float)
    for i in range(NV): u = np.array([math.cos(th[i]), -math.sin(th[i])]); C.append(c.copy()); Q.append(c + u * r[i]); c = c + u * r[i] * e * A[i]
    # 先端の道すじ（12秒で閉じる）
    if e > .02:
        tt = np.linspace(t - CYC * .98, t, 720); P = np.zeros((720, 2)) + [cx, cy]
        for i in range(NV): f = (e if i < NV - 1 else 1) * r[i] * A[i]; P[:, 0] += f * np.cos(2 * math.pi * tt / PER[i]); P[:, 1] -= f * np.sin(2 * math.pi * tt / PER[i])
        for q in range(0, 720, 24): poly(im, P[q:q + 25], mix((238, 226, 204), e * (.10 + .55 * (q / 720) ** 1.5)), 2)
    # 円
    for i in range(NV):
        if V[i] < .01: continue
        g = np.linspace(0, 2 * math.pi, 160); lp = min(1, (t - t0[i]) / PER[i]) if i else 1; g = np.linspace(th[i] - 2 * math.pi * lp, th[i], 160); P = np.stack([C[i][0] + r[i] * np.cos(g), C[i][1] - r[i] * np.sin(g)], -1); poly(im, P, mix(COL[i], .34 * V[i]), 2)   # はじめの1周は、玉が自分の円を描く
        for q in range(8): poly(im, P[104 + q * 7:112 + q * 7], mix(COL[i], (.34 + .5 * (q / 7) ** 1.4) * V[i]), 3)
        if e > .02 and i: poly(im, np.array([C[i], Q[i]]), mix(COL[i], .45 * e * V[i]), 2)
    # 波：縦線の所の高さが、いまの玉の高さ
    if sd > .01:
        lim = 1920 - x0 + 40; xs = XS[XS < lim]; tt = t + xs / VX; base = np.zeros(len(xs)); hl = -math.sin(0)
        order = []
        for i in range(NV):
            y = base + r[i] * np.sin(2 * math.pi * tt / PER[i]); base = base + e * A[i] * r[i] * np.sin(2 * math.pi * tt / PER[i])
            if V[i] < .01: continue
            grow = (S(0, 5.5, t - max(t0[i], 5.5)) if i else S(5.5, 11.5, t)) * lim * (1 if i else (1 - S(77.5, 83.0, t)))      # 縦線から右へ伸びる
            n = max(2, int(grow / 4)); last = i == NV - 1; kk = V[i] * (.80 - .52 * e * (0 if last else 1)); q = np.stack([x0 + xs[:n], cy - y[:n]], -1); order.append((i, q, kk, last))
        for i, q, kk, last in order:
            if last and e > .3: c_ = tuple(int(COL[i][m] + (255 - COL[i][m]) * .55 * (e - .3) / .7) for m in range(3)); poly(im, q, mix(c_, min(1, kk + .2 * e)), 4)
            else: poly(im, q, mix(COL[i], kk), 3)
        pa = S(5.5, 9, t) * (1 - S(80, 83, t)); yb = AX + 300 + (300 * dr); poly(im, np.array([[x0, cy - 316], [x0, max(cy + 316, 1032 * dr)]]), mix((236, 228, 214), .62 * pa), 2)
        for i in range(NV):                                                  # 玉から縦線への横線
            if V[i] > .01 and pa > .01: poly(im, np.array([Q[i], [x0, Q[i][1]]]), mix(COL[i], .42 * V[i] * pa * (1 - .8 * e * (i < NV - 1))), 2)
    # 音符：軸の上の点 → 譜面の線
    na = S(20.5, 24.5, t) * (1 - S(76.0, 79.5, t))
    if na > .01:
        for i in range(NV):
            yl = 776 + 33 * (NV - 1 - i); y = AX + (yl - AX) * dr
            if V[i] > .01 and dr > .02: poly(im, np.array([[x0 - 90, yl], [1960, yl]]), mix((150, 142, 134), .34 * V[i] * dr), 1)
            for q in range(int(math.floor((t - .7) / PER[i])), int((t + 7.6) / PER[i]) + 1):
                te = q * PER[i]; x = x0 + (te - t) * VX
                if te < t0[i] - 1e-6 or te > t1[i] or x < x0 - 100: continue
                f = 1 if x >= x0 else max(0, 1 - (x0 - x) / 95); b = (.80 if x > x0 else 1) * f * na * min(1, V[i] if te - t < 2 else S(t0[i], t0[i] + 2, t)) * (1 - S(1700, 1960, x))
                if b < .02: continue
                h = math.exp(-(t - te) / .16) if te <= t else 0; cv2.circle(im, (int(x * 16), int(y * 16)), int((9 + 5 * h) * 16), mix(COL[i], b), -1, cv2.LINE_AA, 4)
                if dr > .05: poly(im, np.array([[x, y - 8], [x, y - 8 - 17 * dr]]), mix(COL[i], b), 3)
    # 鳴った瞬間の輪：玉・縦線・音符の3か所に同時に出る
    order = sorted(range(NV), key=lambda i: -i)
    for i in range(NV):
        if V[i] < .01: continue
        d = t % PER[i]; h = math.exp(-d / .20) * V[i]
        if h > .03 and (i == 0 or t >= t0[i]):
            g = C[i] + [r[i], 0]; ring(im, g, 16 + 30 * (1 - math.exp(-d / .20)), mix(COL[i], h), 3)
            if sd > .5: ring(im, (x0, cy - (0 if e < .5 else cy - Q[i][1])), 10 + 26 * (1 - math.exp(-d / .20)), mix(COL[i], .8 * h), 2)
    for i in range(NV):
        if V[i] > .02: h = 1 + .16 * math.exp(-(t % PER[i]) / .10); O.SPB[i] = SPB[i]; O.ball(im, i, Q[i][0], Q[i][1], (21 - 1.1 * i) * (1.12 - .12 * sd) * (1 - .30 * e) * h * S(0, 1, V[i]))
    return im
SPB = [T.sprite(COL[i], 40) for i in range(NV)]
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_onjikken2"; os.makedirs(BD, exist_ok=True); print("発音", len(EV))
    if cmd in ("audio", "all"): audio(f"{BD}/a.wav")
    if cmd == "stills":
        import time
        for n, t in enumerate((3.2, 8.3, 14.1, 21.6, 28.2, 33.3, 41.7, 53.6, 60.05, 66.4, 74.2, 80.6)): Image.fromarray(frame(int(round(t * FPS)))).save(f"{BD}/s{n:02d}.jpg", quality=92)
        z = time.time(); [frame(3700 + q) for q in range(40)]; print("ms/コマ", (time.time() - z) / 40 * 1000); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/s%02d.jpg", "-vf", "scale=800:-1,tile=3x4:padding=6", "-frames:v", "1", f"{BD}/m.jpg"]); sys.exit()
    if cmd == "all":
        out = "output/onjikken2_proto.mp4"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{BD}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        for fi in range(NF): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("書き出し", out)
