# ahen_audio.py — アヘン戦争の音。低いピアノと弓の持続で緊張を保つ。効果音は判子・木・紙・銀貨・太鼓だけ。python3 ahen_audio.py 合図.json 時刻.json 出力フォルダ
import sys, json, os, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); CU, SM, O = sys.argv[1:4]; NN = sys.argv[4] if len(sys.argv) > 4 else "ahen"; os.makedirs(O, exist_ok=True); src = open(f"{H}/audio.py").read(); a = src.index("# ---- 曲：32小節"); b = src.index("# ---- 効果音"); c = src.index("G = dict("); d = src.index("\n", c)
sys.argv = ["audio.py", NN, CU, O]; exec(src[:a] + src[b:d].replace("; X = np.zeros((2, N))", "")); Z = json.load(open(SM)); A = Z["A"]; J = np.zeros((2, N)); D = np.zeros((2, N)); _fx = fx
# ---- 曲：4小節の進行を軽く刻む。止まる所で切れ、くり返しの頭につながる
MN = [(38, 57, 62, 65), (34, 53, 58, 62), (43, 55, 58, 62), (45, 57, 61, 64)]; AG = [(38, 62, 65, 69), (41, 60, 65, 69), (34, 62, 65, 70), (45, 61, 64, 69)]
def pulse(t0, t1_, C, g=1, B=1.92, hat=1):  # 8分の低い刻み。拍の頭に低いピアノ
    q = B / 8; n = int((t1_ - t0) / q)
    for i in range(n):
        c4 = C[i // 8 % 4]; k = (0, 1, 2, 1, 3, 1, 2, 1)[i % 8]; put(J, pizz(c4[k], .30 * g * (1.3 if i % 4 == 0 else .75)), t0 + i * q, 1, (i % 4 - 1.5) * .3)
        if i % 8 == 0: put(D, piano(c4[0] - 12 if c4[0] > 40 else c4[0], B * .8, .50 * g), t0 + i * q); put(D, bow(c4[0] + 12, B, .10 * g, .4, 1000), t0 + i * q, 1, -.3)
        if i % 8 == 4: put(D, piano(c4[2], B * .4, .20 * g), t0 + i * q, 1, .2)
def drone(t0, t1_, C, g=1, B=2.3):
    t = t0; k = 0
    while t < t1_ - .3: c4 = C[k % 4]; put(D, piano(c4[0], B * .9, .5 * g), t); put(D, bow(c4[0] + 12, B, .13 * g, .8, 800), t, 1, -.3); put(D, bow(c4[1], B, .08 * g, .9, 1200), t, 1, .3); t += B; k += 1
drone(.0, A[1], MN, 1.0); pulse(A[1] + .1, A[5], AG, .85); drone(A[5] + .1, A[6], MN, .9); pulse(A[6] + .1, A[7], MN, .95); pulse(A[7] + .1, A[9], MN, 1.15, 1.68); drone(A[9] + .1, A[10], MN, .9); pulse(A[10] + .1, A[11], AG, .95); drone(A[11] + .1, DUR - .3, MN, 1.0, 2.35)
# ---- 効果音
def env(n, *p): t = np.linspace(0, 1, n); return np.interp(t, [x[0] for x in p], [x[1] for x in p])
def nz(s, lo, hi): return flt(R.standard_normal(int(s * SR)), lo, hi)
def fx(n):
    if n == "stamp": t = T(.6); return 1.1 * np.sin(2 * np.pi * (70 * t + 1.3 * (1 - np.exp(-t * 40)))) * np.exp(-t * 13) + .7 * np.pad(_fx("knock"), (0, len(t)))[:len(t)]
    if n == "low": return _fx("drum")
    if n == "coin": j = 1 + .04 * R.standard_normal(); return modal([2650 * j, 4180 * j, 5730 * j], [16, 22, 30], [.4, .28, .16], .4, .10, (3000, 9000), 200)
    if n == "cup": j = 1 + .03 * R.standard_normal(); return modal([1750 * j, 2900 * j, 4300], [20, 28, 40], [.4, .25, .12], .35, .12, (1800, 7000), 160)
    if n == "book": return _fx("woodbig")
    if n == "crack": x = np.zeros(int(.7 * SR)); [x.__setitem__(slice(i, i + len(k)), x[i:i + len(k)] + k * g) for i, k, g in ((int(q * SR), _fx("clack"), v) for q, v in ((0, 1), (.05, .7), (.13, .6), (.21, .4)))]; return x
    return _fx(n)
X = np.zeros((2, N)); Q = json.load(open(CU)); KP = dict(stamp=.34, low=.34, knock=.20, clack=.14, paper=.13, coin=.075, cup=.10, book=.30, crack=.26, drum=.34)  # 注ぐ音と水の音は使わない
for n, t, g, p in Q:
    if n in KP: put(X, fx(n), t, g * KP[n], p)
M = hall(J, 1.1, .12) + hall(D, 1.9, .18); X = hall(X, .7, .07); V = np.zeros(N)
for l in TL["lines"]:
    r, w = wavfile.read(f"{H}/../../build_dio/{NN}/{l['id']}.wav"); w = w.astype(float) / 32768; w = w.mean(1) if w.ndim > 1 else w; y = np.interp(np.arange(int(len(w) * SR / r)) * r / SR, np.arange(len(w)), w); i = int(l["t0"] * SR); V[i:i + len(y)] += y[:N - i]
V = flt(V, 70); V *= .105 / np.sqrt((V[np.abs(V) > .01] ** 2).mean()); k = np.clip(np.sqrt(np.maximum(flt(V ** 2, hi=2.2, o=1), 0)) / .07, 0, 1); act = np.abs(M).max(0) > 1e-3; M *= .040 / np.sqrt((M[:, act] ** 2).mean()); BG = M * (1 - .5 * k); XD = X * .68 * (1 - .38 * k); Y = np.vstack([V, V]) + BG + XD
def save(n, x): x = np.atleast_2d(x); x = np.vstack([x, x]) if len(x) == 1 else x; wavfile.write(f"{O}/{n}.wav", SR, (np.clip(x.T, -1, 1) * 32767).astype(np.int16))
save("tmp", Y * .7); I = float(subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{O}/tmp.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("I:")[-1].split("LUFS")[0]); g = .7 * 10 ** ((-14 - I) / 20); Y *= g; Y = np.where(np.abs(Y) > .7, np.sign(Y) * (.7 + .19 * np.tanh((np.abs(Y) - .7) / .19)), Y); save("mix", Y); save("narration", V * g); save("bgm", BG * g); save("sfx", XD * g); os.remove(f"{O}/tmp.wav"); db = lambda x: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), 1)
print("元の大きさ", I, "山", round(np.abs(Y).max(), 3)); vo = lambda l: slice(int(l["t0"] * SR), int((l["t0"] + l["voice"]) * SR))
for l in TL["lines"]: z = vo(l); print(l["id"], db(V[z] * g), db(BG[:, z] * g), db(XD[:, z] * g))
