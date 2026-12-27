# pop_audio.py — 絵本の場面の音。audio.py の楽器と効果音をそのまま使う。python3 pop_audio.py 名前 合図.json 出力.wav
import sys, json, os, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); NM5, CU, O = sys.argv[1:4]; src = open(f"{H}/audio.py").read(); a = src.index("# ---- 曲：32小節"); b = src.index("# ---- 効果音"); c = src.index("G = dict("); d = src.index("\n", c)
sys.argv = ["audio.py", NM5, CU, os.path.dirname(O) or "."]; exec(src[:a] + src[b:d].replace("; X = np.zeros((2, N))", ""))
from scipy.io import wavfile
P = np.zeros((2, N)); NB = max(3, round(DUR / 2.4)); q = DUR / NB / 8; CC = [(38, 57, 62, 65), (43, 58, 62, 67), (34, 58, 62, 65), (45, 57, 61, 64)]
for bar, ch in enumerate([CC[b % 4] for b in range(NB)]):
    for i, k in enumerate((1, 2, 3, 2, 1, 3, 2, 3)): put(P, pizz(ch[k], .3), (bar * 8 + i) * q, 1, (i % 4 - 1.5) * .3)
    put(P, piano(ch[0], q * 6, .4), bar * 8 * q); put(P, bow(ch[0] + 12, q * 8, .14, .2, 900), bar * 8 * q, 1, -.3); [put(P, bow(ch[k], q * 8, .08, .3, 1600), bar * 8 * q, 1, .3) for k in (1, 2, 3)]
G["pageturn"] = .55; F0 = fx
def fx(n): return 1.1 * noise(.62, 500, 6000, lambda u: np.clip(u, 0, 1) ** .7 * (1 - np.clip(u, 0, 1)) ** 1.1 * 2.4 * (1 + .5 * np.sin(u * 46))) if n == "pageturn" else F0(n)
X = np.zeros((2, N))
for n, t, g, p in json.load(open(CU)): put(X, fx(n), t, g * G[n], p)
B = hall(P, 1.6, .16); X = hall(X, .7, .10); V = np.zeros(N)
for l in TL["lines"]:
    r, w = wavfile.read(f"{H}/../../build_dio/{NM5}/{l['id']}.wav"); w = w.astype(float) / 32768; w = w.mean(1) if w.ndim > 1 else w; y = np.interp(np.arange(int(len(w) * SR / r)) * r / SR, np.arange(len(w)), w); i = int(l["t0"] * SR); V[i:i + len(y)] += y[:N - i]
V = flt(V, 70); V *= .105 / np.sqrt((V[np.abs(V) > .01] ** 2).mean()); k = np.clip(np.sqrt(np.maximum(flt(V ** 2, hi=2.2, o=1), 0)) / .07, 0, 1); B *= .040 / np.sqrt((B ** 2).mean())
M = np.vstack([V, V]) + B * (1 - .62 * k) + X * .45 * (1 - .3 * k); wavfile.write(O, SR, (np.clip(M.T * .7, -1, 1) * 32767).astype(np.int16)); I = float(subprocess.run(["ffmpeg", "-hide_banner", "-i", O, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("I:")[-1].split("LUFS")[0]); M *= .7 * 10 ** ((-14 - I) / 20); M = np.where(np.abs(M) > .7, np.sign(M) * (.7 + .19 * np.tanh((np.abs(M) - .7) / .19)), M); wavfile.write(O, SR, (M.T * 32767).astype(np.int16)); db = lambda x: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), 1); print("声 曲 効果音", db(V), db(B * (1 - .62 * k)), db(X * .45), "合図", len(json.load(open(CU))))
