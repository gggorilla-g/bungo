# jiten_audio.py — 自転の回の音。曲は小さめのピチカートと低いピアノ、効果音は物の動きに合わせる。python3 jiten_audio.py 合図.json 時刻.json 出力フォルダ
import sys, json, os, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); CU, SM, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True); src = open(f"{H}/audio.py").read(); a = src.index("# ---- 曲：32小節"); b = src.index("# ---- 効果音"); c = src.index("G = dict("); d = src.index("\n", c)
sys.argv = ["audio.py", "jiten", CU, O]; exec(src[:a] + src[b:d].replace("; X = np.zeros((2, N))", "")); Z = json.load(open(SM)); A = Z["A"]; tS = Z["tS"]; t1 = Z["t1"]; J = np.zeros((2, N)); D = np.zeros((2, N)); _fx = fx
# ---- 曲：4小節の進行を軽く刻む。止まる所で切れ、くり返しの頭につながる
CH = [(41, 60, 65, 69), (38, 57, 62, 65), (46, 58, 62, 65), (48, 60, 64, 67)]; MN = [(38, 57, 62, 65), (34, 58, 62, 65), (43, 58, 62, 67), (45, 57, 61, 64)]
def mach(t0, t1_, C, g=1, B=1.86, bass=1):  # 歯車のような8分の刻み
    q = B / 8; n = int(np.ceil((t1_ - t0) / q))
    for i in range(n):
        c4 = C[i // 8 % 4]; k = (1, 3, 2, 3, 1, 2, 3, 2)[i % 8]; put(J, pizz(c4[k] + (12 if i % 8 == 5 else 0), .24 * g * (1.2 if i % 4 == 0 else .8)), t0 + i * q, 1, (i % 4 - 1.5) * .35)
        if bass and i % 8 in (0, 5): put(J, pizz(c4[0], .5 * g), t0 + i * q)
def low(t0, t1_, C, g=1, B=1.86):
    t = t0; k = 0
    while t < t1_ - .4: c4 = C[k % 4]; put(D, piano(c4[0], B * .8, .46 * g), t); [put(D, piano(c4[1 + i], B * .5, .20 * g), t + (1 + i) * B / 4, 1, .2) for i in range(3)]; put(D, bow(c4[0] + 12, B, .09 * g, .6, 800), t, 1, -.3); t += B; k += 1
mach(.0, t1, CH); mach(A[1] + .35, tS, CH); low(tS + .5, A[8], MN); mach(A[8] + .2, A[10], CH, .9); low(A[10] + .1, A[13], MN, .85); mach(A[13] + .1, DUR - .02, CH)
# ---- 効果音
def env(n, *p): t = np.linspace(0, 1, n); return np.interp(t, [x[0] for x in p], [x[1] for x in p])
def nz(s, lo, hi): return flt(R.standard_normal(int(s * SR)), lo, hi)
def fx(n):
    if n == "stop": t = T(1.1); return 1.2 * np.sin(2 * np.pi * (48 * t + 1.9 * (1 - np.exp(-t * 22)))) * np.exp(-t * 6) + .9 * np.pad(_fx("woodbig"), (0, len(t)))[:len(t)] + .35 * nz(1.1, 300, 2400) * np.exp(-t * 30)
    if n in ("whoosh", "windrise"): s = .75 if n == "whoosh" else 1.2; x = nz(s, 260, 1500) + .35 * nz(s, 1500, 4200); return .75 * x * env(len(x), (0, 0), (.45, 1), (1, 0)) ** 1.6
    if n == "spin": s = 2.2; t = T(s); x = .5 * nz(s, 120, 420) * (1 + .3 * np.sin(2 * np.pi * 5.3 * t)); return x * env(len(x), (0, 0), (.15, 1), (.55, 1), (.62, 0), (1, 0)) if 0 else x * np.minimum(1, np.minimum(t / .3, (s - t) / .3)) * .5
    if n == "skid": s = .85; t = T(s); x = nz(s, 700, 1700) * (1 + .5 * np.sin(2 * np.pi * 47 * t)) + .5 * nz(s, 200, 600); return .55 * x * np.exp(-t * 3.2) * np.minimum(1, t / .015)
    if n == "bump": return modal([130, 290, 520], [22, 34, 50], [1, .5, .3], .4, .7, (200, 2600), 60)
    if n == "clang": return modal([410, 1090, 1730, 2650], [7, 10, 14, 20], [.5, .35, .22, .12], .9, .35, (600, 5000), 130)
    if n == "crash": x = np.zeros(int(1.0 * SR)); [x.__setitem__(slice(i, i + len(k)), x[i:i + len(k)] + k * g) for i, k, g in ((int(q * SR), _fx("wood"), v) for q, v in ((0, 1), (.09, .7), (.2, .5), (.27, .45), (.38, .3)))]; return x
    if n == "flap": s = 1.1; t = T(s); return .7 * nz(s, 500, 3600) * (.35 + .65 * np.abs(np.sin(2 * np.pi * (6 * t + 2 * t * t)))) ** 2 * env(len(t), (0, .3), (.4, 1), (1, 0))
    if n == "galeloop":
        s = A[8] - tS + .3; t = T(s); m = .55 + .25 * np.sin(2 * np.pi * .43 * t + 1) + .2 * np.sin(2 * np.pi * .91 * t); k = A[6] - tS; g = np.interp(t, [0, .35, k - .3, k + .5, A[7] - tS, A[7] - tS + .6, s - .35, s], [0, .8, .7, 1.25, 1.1, .6, .5, 0]); return g * m * (.8 * nz(s, 180, 700) + .35 * nz(s, 700, 2100) + .5 * flt(R.standard_normal(len(t)), 420, 560) * (1 + np.sin(2 * np.pi * .7 * t)) / 2)
    if n == "sealoop": s = A[8] - A[7] + .5; t = T(s); return (.6 * nz(s, 70, 380) + .35 * nz(s, 380, 2600) * (.4 + .6 * np.sin(2 * np.pi * .5 * t) ** 2)) * np.minimum(1, np.minimum(t / .5, (s - t) / .4))
    if n == "surge": s = 1.3; t = T(s); return (.8 * nz(s, 90, 700) + .7 * nz(s, 900, 5200) * np.minimum(1, t / .12)) * np.minimum(1, t / .1) * np.exp(-t * 3.1)
    if n == "street":
        s = 4.3 if 0 else min(6.9, 7.0); return np.zeros(10)
    if n == "rollloop": s = A[10] - A[9] - .5; t = T(s); x = .6 * nz(s, 170, 620) * (1 + .35 * np.sin(2 * np.pi * 9 * t)); return x * np.minimum(1, np.minimum(t / .3, (s - t) / .3))
    if n == "page": s = .16; t = T(s); return .8 * nz(s, 1000, 5200) * np.exp(-t * 26) * np.minimum(1, t / .008)
    if n == "ice": return modal([1480, 2230, 3170, 4300], [26, 34, 46, 60], [.35, .28, .2, .12], .35, .22, (2500, 8000), 160)
    if n == "step": return modal([170 * (1 + .2 * R.random()), 390], [75, 95], [.6, .25], .09, .3, (250, 1800), 90)
    if n == "chain": return modal([2300, 3600], [150, 190], [.2, .12], .05, .22, (2500, 7500), 280)
    if n == "wheel": s = 1.0; return nz(s, 90, 420) * np.hanning(int(s * SR)) * .6
    return _fx(n)
G.update(stop=.48, whoosh=.40, windrise=.45, spin=.26, skid=.42, bump=.55, clang=.30, crash=.62, flap=.42, galeloop=.40, sealoop=.42, surge=.60, street=0, rollloop=.34, page=.42, ice=.20, step=.16, chain=.12, wheel=.22, tick=.30, clack=.42, knock=.45, paper=.34)
X = np.zeros((2, N)); Q = json.load(open(CU))
def street(a0, a1, g):  # 歩く足音、鎖、車輪。それぞれの周期は絵と同じ
    t = a0 + .1
    while t < a1: put(X, fx("step"), t, g * G["step"], -.3); t += np.pi / 6.4
    t = a0 + .25
    while t < a1: put(X, fx("step"), t, .8 * g * G["step"], .4); t += np.pi / 6.4 * 1.0 + .031
    t = a0
    while t < a1: put(X, fx("chain"), t, g * G["chain"], .1); t += .118
    t = a0
    while t < a1 - .6: put(X, fx("wheel"), t, g * G["wheel"], np.sin(t * 2) * .6); t += .7
KP = dict(stop=.30, knock=.22, clack=.20, crash=.30, page=.16, tick=.10, paper=.14)  # 残す音だけ。ノイズ系と足音などは使わない
for n, t, g, p in Q:
    if n in KP: put(X, fx(n), t, g * KP[n], p)
M = hall(J, 1.1, .12) + hall(D, 1.9, .18); X = hall(X, .7, .07); V = np.zeros(N)
for l in TL["lines"]:
    r, w = wavfile.read(f"{H}/../../build_dio/jiten/{l['id']}.wav"); w = w.astype(float) / 32768; w = w.mean(1) if w.ndim > 1 else w; y = np.interp(np.arange(int(len(w) * SR / r)) * r / SR, np.arange(len(w)), w); i = int(l["t0"] * SR); V[i:i + len(y)] += y[:N - i]
V = flt(V, 70); V *= .105 / np.sqrt((V[np.abs(V) > .01] ** 2).mean()); k = np.clip(np.sqrt(np.maximum(flt(V ** 2, hi=2.2, o=1), 0)) / .07, 0, 1); act = np.abs(M).max(0) > 1e-3; M *= .036 / np.sqrt((M[:, act] ** 2).mean()); BG = M * (1 - .5 * k); XD = X * .68 * (1 - .38 * k); Y = np.vstack([V, V]) + BG + XD
def save(n, x): x = np.atleast_2d(x); x = np.vstack([x, x]) if len(x) == 1 else x; wavfile.write(f"{O}/{n}.wav", SR, (np.clip(x.T, -1, 1) * 32767).astype(np.int16))
save("tmp", Y * .7); I = float(subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{O}/tmp.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("I:")[-1].split("LUFS")[0]); g = .7 * 10 ** ((-14 - I) / 20); Y *= g; Y = np.where(np.abs(Y) > .7, np.sign(Y) * (.7 + .19 * np.tanh((np.abs(Y) - .7) / .19)), Y); save("mix", Y); save("narration", V * g); save("bgm", BG * g); save("sfx", XD * g); os.remove(f"{O}/tmp.wav"); db = lambda x: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), 1)
print("元の大きさ", I, "山", round(np.abs(Y).max(), 3)); vo = lambda l: slice(int(l["t0"] * SR), int((l["t0"] + l["voice"]) * SR))
for l in TL["lines"]: z = vo(l); print(l["id"], db(V[z] * g), db(BG[:, z] * g), db(XD[:, z] * g))
