# kyoko_audio.py — 第2話の音。好景気は軽いジャズ、暴落で止まって時計だけ、不況は低いピアノ、最後は冒頭の曲へ戻る。python3 kyoko_audio.py 合図.json 出力フォルダ
import sys, json, os, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); CU, O = sys.argv[1:3]; os.makedirs(O, exist_ok=True); src = open(f"{H}/audio.py").read(); a = src.index("# ---- 曲：32小節"); b = src.index("# ---- 効果音"); c = src.index("G = dict("); d = src.index("\n", c)
sys.argv = ["audio.py", "kyoko", CU, O]; exec(src[:a] + src[b:d].replace("; X = np.zeros((2, N))", ""))
A = [l["t0"] - .18 for l in TL["lines"]] + [DUR]; A[0] = 0; tm = A[14] + 3.45 * (DUR - A[14]) / 6; J = np.zeros((2, N)); D = np.zeros((2, N))
CH = [(41, (57, 62, 64)), (38, (54, 60, 64)), (43, (58, 62, 65)), (36, (52, 58, 62)), (41, (57, 60, 64)), (46, (58, 62, 65)), (43, (58, 62, 65)), (36, (55, 58, 64))]  # F D7 Gm7 C7 | F B♭ Gm7 C7
def jazz(t0, t1, fade=0, B=1.96):  # 歩くベースと、裏で軽く鳴るピアノ。3連のはね
    q = B / 4; n = 0
    while t0 + n * B < t1:
        r0, v = CH[n % 8]; r1 = CH[(n + 1) % 8][0]; t = t0 + n * B; w = [r0, r0 + 4 if n % 8 not in (2, 6) else r0 + 3, r0 + 7, r1 + (1 if r1 <= r0 else -1)]
        for i, m in enumerate(w):
            x = t + i * q
            if x < t1: put(J, pizz(m, .62), x, 1 if not fade else max(0, 1 - max(0, x - (t1 - fade)) / fade), 0)
        for i in ((1 + 2 / 3, 3) if n % 2 else (0, 2 + 2 / 3)):
            x = t + i * q
            if x < t1: [put(J, piano(m, q * .55, .19), x, 1 if not fade else max(0, 1 - max(0, x - (t1 - fade)) / fade), .2) for m in v]
        n += 1
jazz(A[1] + .3, A[7] + .95); jazz(tm + .35, DUR + 3.2, 2.4)
MN = [(38, 57, 62, 65), (34, 53, 58, 62), (43, 58, 62, 67), (45, 57, 61, 64)]; t = A[8] + .2; k = 0; B = 2.92
while t < A[13]:  # 不況：間をあけた低いピアノ
    c4 = MN[k % 4]; put(D, piano(c4[0], B * .9, .5), t); [put(D, piano(c4[1 + i], B * .5, .24), t + i * B / 4 + B / 4, 1, .2) for i in range(3)]; put(D, bow(c4[0] + 12, B, .10, .8, 700), t, 1, -.3); t += B; k += 1
MJ = [(41, 57, 60, 65), (46, 58, 62, 65), (43, 58, 62, 67), (36, 55, 60, 64)]; t = A[13] + .3; k = 0
while t < tm - .3:
    c4 = MJ[k % 4]; put(D, piano(c4[0], B * .9, .42), t); [put(D, piano(c4[1 + i % 3], B * .4, .24), t + i * B / 6 + B / 6, 1, .2) for i in range(5)]; put(D, bow(c4[1], B, .08, .8, 1200), t, 1, .3); t += B; k += 1
M = hall(J, 1.2, .12) + hall(D, 2.0, .18); X = np.zeros((2, N)); G["tick"] = .9; G["pop"] = .3
for n, t, g, p in json.load(open(CU)): put(X, fx(n), t, g * G[n], p)
X = hall(X, .7, .08); V = np.zeros(N); from scipy.io import wavfile
for l in TL["lines"]:
    r, w = wavfile.read(f"{H}/../../build_dio/kyoko/{l['id']}.wav"); w = w.astype(float) / 32768; w = w.mean(1) if w.ndim > 1 else w; y = np.interp(np.arange(int(len(w) * SR / r)) * r / SR, np.arange(len(w)), w); i = int(l["t0"] * SR); V[i:i + len(y)] += y[:N - i]
V = flt(V, 70); V *= .105 / np.sqrt((V[np.abs(V) > .01] ** 2).mean()); k = np.clip(np.sqrt(np.maximum(flt(V ** 2, hi=2.2, o=1), 0)) / .07, 0, 1); act = np.abs(M).max(0) > 1e-3; M *= .042 / np.sqrt((M[:, act] ** 2).mean()); BG = M * (1 - .5 * k); XD = X * .45 * (1 - .2 * k); Y = np.vstack([V, V]) + BG + XD
def save(n, x): x = np.atleast_2d(x); x = np.vstack([x, x]) if len(x) == 1 else x; wavfile.write(f"{O}/{n}.wav", SR, (np.clip(x.T, -1, 1) * 32767).astype(np.int16))
save("tmp", Y * .7); I = float(subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{O}/tmp.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("I:")[-1].split("LUFS")[0]); g = .7 * 10 ** ((-14 - I) / 20); Y *= g; Y = np.where(np.abs(Y) > .7, np.sign(Y) * (.7 + .19 * np.tanh((np.abs(Y) - .7) / .19)), Y); save("mix", Y); save("narration", V * g); save("bgm", BG * g); save("sfx", XD * g); os.remove(f"{O}/tmp.wav"); db = lambda x: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), 1)
for i, l in enumerate(TL["lines"]): z = slice(int(A[i] * SR), int(A[i + 1] * SR)); print(l["id"], db(V[z] * g), db(BG[:, z] * g), db(XD[:, z] * g))
