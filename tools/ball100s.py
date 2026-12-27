# ball100s.py — 「100個のボールを同時に落とすと？ 40秒後に全部そろう」（縦・40秒の輪。12/27 持ち主「これらを元にあなたの案で相応しい動画作ってみて」）
#   決まり：100個が同時に跳ね始め、40秒に 25＋x＋5r 回はねる（x＝左から、r＝奥から）。途中の調整は無い。周期の差だけでばらけ、波や列になり、40秒でそろう
#   高く跳ねる玉＝ゆっくり＝低い音＝黒檀（奥）、低く跳ねる玉＝速い＝高い音＝象牙（手前）。重力9.81。板の音の高さは固定、和音にない板はフェルトが下りて鳴らない
#   python3 tools/ball100s.py check|audio|stills t,t|part a b out
import os, sys, math, subprocess, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
os.environ["NOLAB"] = "1"
import orch as M; from orch import O, WAL, BRS, GOLD, IVO, W, H, B, lit, glow, dip
from dome import PAD
TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); BD = "build_ball100s"; os.makedirs(BD, exist_ok=True)
FPS = 60; CYC = 40.0; NF = int(CYC * FPS); START = .72; G = 9.81; DX, RB = .365, .114
XR = [(x, r) for r in range(10) for x in range(10)]; KK = [x + 5 * r for x, r in XR]; N = [25 + k for k in KK]; PER = [CYC / n for n in N]; PB = [V3((x - 4.5) * DX, 0, (r - 4.5) * DX) for x, r in XR]
SC = (0, 2, 4, 5, 7, 9, 11); DEG = [3 + int(k * 24 / 54 + .5) for k in KK]; MID = [38 + 12 * (d // 7) + SC[d % 7] for d in DEG]
CH = dict(D=(0, 2, 4), A=(4, 6, 1), Bm=(5, 0, 2), Fm=(2, 4, 6), G=(3, 5, 0)); CAN = "D A Bm Fm G D G A".split(); ok = lambda i, t: DEG[i] % 7 in CH[CAN[int((t % CYC) / 2.5 + 1e-6) % 8]]
yb = lambda i, t: .5 * G * (t % PER[i]) * (PER[i] - t % PER[i])
sm = lambda x: max(0., min(1., x)) ** 2 * (3 - 2 * max(0., min(1., x)))
damp = lambda i, t: sm(sum(ok(i, t - .12 + .03 * k) for k in range(1, 6)) / 5)
TB = [(.020, .012, .009, .86, 0), (.045, .018, .012, .86, 0), (.085, .028, .018, .86, 0), (.16, .040, .024, .86, 0), (.46, .032, .018, .90, 0), (.76, .31, .16, .84, 1), (.79, .42, .20, .84, 1), (.82, .52, .27, .84, 1), (.87, .66, .42, .84, 1), (.72, .63, .50, .82, 0)]
COL = [TB[min(9, int(k / 5.5))] for k in KK]; LX = DX * 5 + .07; YF = -1.15
WD = [tuple(np.array((.060, .026, .014)) * (1 - k / 54) + np.array((.21, .112, .048)) * (k / 54)) + (.60, 0) for k in KK]; ZL = [.166 - .0011 * k for k in KK]
mix = lambda a, c: tuple(np.array(a) * .5 + np.array(c) * .5)
def machine(t, D):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; b.cyl(V3(0, YF - .25, 0), V3(0, YF, 0), 40, IVO, rr=.08); b.end()
    for s in (1, -1): b.box(V3(s * (LX + .10), -.34, 0), (.07, .15, LX + .17), WAL, r=.03); b.end(); b.box(V3(0, -.34, s * (LX + .10)), (LX + .17, .15, .07), WAL, r=.03); b.end()
    for a in (1, -1):
        for c in (1, -1): b.cyl(V3(a * (LX + .10), YF, c * (LX + .10)), V3(a * (LX + .10), -.16, c * (LX + .10)), .085, WAL, rr=.03); b.ball(V3(a * (LX + .10), -.12, c * (LX + .10)), .070, GOLD); b.end()
    for r in range(10):
        zc = (r - 4.5) * DX; b.rod(V3(-LX, -.52, zc), V3(LX, -.52, zc), .028, BRS); b.box(V3(0, -.262, zc + .06), (LX, .022, .014), WAL, r=.006); b.box(V3(0, -.262, zc - .06), (LX, .022, .014), WAL, r=.006); b.end()
        for x in range(10):
            i = r * 10 + x; e = t % PER[i]; au = ok(i, t - e + 1e-4); y = -RB - .033 - .6 * dip(e); q = PB[i]; w = DX * .40
            b.box(q + V3(0, y, 0), (w, .025, ZL[i]), mix(WD[i], lit(WD[i], e)) if au else WD[i], .22 * glow(e) if au else 0, r=.012); b.rod(q + V3(0, -.52, 0), q + V3(0, y - .03, 0), .020, BRS)
            b.box(q + V3(w * .74, -RB + .004 + .05 * damp(i, t), -ZL[i] * .72), (.028, .012, .026), PAD, r=.008); (x % 5 == 4) and b.end()
    for i in range(100): e = t % PER[i]; b.ball(PB[i] + V3(0, yb(i, t) - .5 * dip(e) * (e < .05), 0), RB, COL[i]); (i % 5 == 4) and b.end()
    b.end(); return b
def camera(t):      # ゆっくり1往復：ななめ前 → 上からのぞく → 戻る
    if os.environ.get('VIEW') == 'en': s = .5 - .5 * math.cos(TAU * t / CYC); return math.radians(32 - 50 * s), math.radians(36 - 20 * s), 19.8 - .9 * s, V3(0, .78 + .28 * s, 0)      # 英語版：右の斜め上から始めて左の低い所へ
    s = .5 - .5 * math.cos(TAU * t / CYC); return math.radians(-14 + 26 * s), math.radians(22 + 18 * s), 19.0 + 1.0 * s, V3(0, 1.02 - .30 * s, 0)
M.TT, M.SLOW, M.NF = CYC, 1, NF; M.machine, M.camera = machine, camera; frame = M.frame
def audio(path):
    import kalimba as K, trendkit as T, pleasant as P; from scipy.signal import butter, sosfilt; SR = T.SR; n = int(CYC * SR); st = np.zeros((n * 2, 2))
    for nm, tm, L_ in (("cA", .24, 1.4), ("cF", .60, 2.8)): K.MATERIALS[nm] = dict(r=(1, 2.76, 5.40), w=(1, .20, .05), q=2600, qs=.75, bar=True, tor=None, cav=(0.0, 9), body=0.0, tc=.55, taumax=tm, L=L_)
    for i in range(100):
        m = MID[i]; pan = .5 + .30 * (XR[i][0] - 4.5) / 4.5
        for k in range(N[i]):
            t = k * PER[i]
            if not ok(i, t + 1e-4): continue
            v = (PER[i] / PER[0]) ** .8 * (.62 if m < 48 else .78 if m < 54 else 1) * (.33 if k == 0 else .34); x = K.knock(m, round(max(.15, v) * 12) / 12, "cF" if k == 0 else "cA", k % 3) * v      # 低い所から落ちる玉ほど弱く当たる。そろう瞬間は43音が同時
            for a in (int(t * SR), int(t * SR) + n):
                b = min(len(x), 2 * n - a); st[a:a + b, 0] += x[:b] * math.cos(pan * math.pi / 2); st[a:a + b, 1] += x[:b] * math.sin(pan * math.pi / 2)
    st = K.room(st.astype(np.float32), .06, .6).astype(float); lo = sosfilt(butter(1, 190 / (SR / 2), output="sos"), st, axis=0); st = sosfilt(butter(1, 6500 / (SR / 2), output="sos"), st - .4 * lo, axis=0)[n:]; st = np.roll(st, -int(START * SR), 0); st = P.loud(st, -16.0); st = np.clip(st, -.89, .89)
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    m = st.mean(1); f = lambda t: round(float(np.sqrt((m[int(t * SR):int((t + .15) * SR)] ** 2).mean())), 3); print("そろう", f(CYC - START), "直前", f(CYC - START - .3), "平均", round(float(np.sqrt((m ** 2).mean())), 3), "つなぎ目の段差", abs(m[0] - m[-1]).round(4), "10秒ごと", [f(q) for q in range(0, 40, 4)])
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "check": print("鳴る音/秒", round(sum(ok(i, k * PER[i] + 1e-4) for i in range(100) for k in range(N[i])) / CYC, 1), "着地/秒", sum(N) / CYC, "高さ", round(G * PER[0] ** 2 / 8, 2), round(G * PER[-1] ** 2 / 8, 2), "音域", MID[0], MID[-1], "0秒の和音", sorted({MID[i] for i in range(100) if ok(i, 1e-4)}))
    elif c == "audio": audio(f"{BD}/b.wav")
    elif c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; t0 = time.time()
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2))
    elif c == "part":
        z, st = (float(os.environ.get("Z", "1")), int(os.environ.get("ST", "1"))); w_, h_ = int(W * z), int(H * z); a, e = int(sys.argv[2]), int(sys.argv[3]); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w_}x{h_}", "-r", str(FPS // st), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, e, st): ff.stdin.write(frame((fi + round(START * FPS)) % NF, w_, h_).tobytes())
        ff.stdin.close(); ff.wait()
