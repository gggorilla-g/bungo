# audio.py — 曲と効果音を計算で作り、ナレーションと混ぜる。python3 nazo/diorama/audio.py berlin 合図.json 出力フォルダ
# 曲は32小節で動画とちょうど同じ長さ。余韻は先頭へ回り込ませるので、くり返しても途切れない
import json, os, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
H = os.path.dirname(os.path.abspath(__file__)); NM, CUE, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
TL = json.load(open(f"{H}/data/{NM}_tl.json")); DUR = TL["total"]; SR = 48000; N = int(round(DUR * SR)); R = np.random.default_rng(4); L = {l["id"]: l["t0"] for l in TL["lines"]}
def flt(x, lo=None, hi=None, o=2): return sosfilt(butter(o, [lo, hi] if lo and hi else (lo or hi), "bandpass" if lo and hi else ("highpass" if lo else "lowpass"), fs=SR, output="sos"), x)
def put(b, x, t, g=1, p=0):  # p：左右 -1〜1
    i = (int(round(t * SR)) + np.arange(len(x))) % N; a = (np.clip(p, -1, 1) * .7 + 1) * np.pi / 4; np.add.at(b[0], i, x * g * np.cos(a) * 1.2); np.add.at(b[1], i, x * g * np.sin(a) * 1.2)
T = lambda s: np.arange(int(s * SR)) / SR
F = lambda m: 440 * 2 ** ((m - 69) / 12)
def hall(b, s=1.6, w=.2, lo=250, hi=5200):  # 残響（回り込みあり）
    o = b.copy()
    for c in (0, 1): e = R.standard_normal(int(s * SR)) * np.exp(-T(s) * 6.0 / s); e = flt(flt(e, lo), hi=hi); e /= np.sqrt((e ** 2).sum()); y = fftconvolve(b[c], e); y[:len(y) - N] += y[N:]; o[c] += w * y[:N]
    return o
# ---- 楽器
def piano(m, d, v):
    f = F(m); t = T(min(d + 1.6, 5)); x = sum((v ** (k * .35)) / k ** 1.5 * np.sin(2 * np.pi * f * k * np.sqrt(1 + .0004 * k * k) * t + k) * np.exp(-t * (.9 + .35 * k) * (f / 260) ** .35) for k in range(1, 9) if f * k < 9000)
    x += .10 * flt(R.standard_normal(len(t)), 200, 1400) * np.exp(-t * 70); e = np.minimum(1, t / .004) * np.where(t > d, np.exp(-(t - d) * 5), 1); return x * e * v
def pizz(m, v): f = F(m); t = T(1.1); return v * sum(np.sin(2 * np.pi * f * k * t + k * .7) / k ** 1.25 * np.exp(-t * (4.2 + 2.3 * k)) for k in range(1, 8)) * np.minimum(1, t / .003)
def bow(m, d, v, at=.35, bright=1800):
    f = F(m); t = T(d + .7); o = 0
    for q in (-1, 0, 1): vb = 1 + .0032 * np.sin(2 * np.pi * (5.1 + .3 * q) * t + q) * np.clip(t / .6 - .4, 0, 1); ph = np.cumsum(f * vb * 2 ** (q * 5 / 1200)) / SR + q * .31; o = o + sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 15) if f * k < 8000)
    o = flt(o + .05 * R.standard_normal(len(t)), hi=bright); return v * .34 * o * np.minimum(1, t / at) ** 1.5 * np.where(t > d, np.exp(-(t - d) * 7), 1)
# ---- 曲：32小節
B = DUR / 32; q = B / 8; CH = [(38, 57, 62, 65), (34, 58, 62, 65), (43, 58, 62, 67), (45, 57, 61, 64), (38, 57, 62, 65), (34, 58, 62, 65), (41, 57, 60, 65), (36, 55, 60, 64), (38, 57, 62, 65), (43, 58, 62, 67), (34, 58, 62, 65), (45, 57, 61, 64), (38, 57, 62, 65), (41, 57, 60, 65), (43, 58, 62, 67), (45, 57, 61, 64), (38, 50, 57, 62), (34, 53, 58, 62), (45, 52, 57, 62), (38, 57, 62, 65), (43, 58, 62, 67), (38, 57, 62, 65), (34, 58, 62, 65), (41, 57, 60, 65), (36, 55, 60, 64), (43, 58, 62, 67), (45, 57, 62, 64), (38, 57, 62, 66), (43, 59, 62, 67), (42, 57, 62, 66), (43, 58, 62, 67), (45, 57, 61, 64)]
P = np.zeros((2, N)); S = np.zeros((2, N)); PZ = np.zeros((2, N))
INT = [.55, .6, .65, .65, .7, .75, .8, .75, .8, .8, .85, .85, .9, 1, 1.05, 1.1, .75, .8, .8, .35, .4, .6, .7, .8, .95, .7, .75, 1.15, 1.15, 1.05, .8, .6]
MEL = {4: [(0, 69, 3), (3, 67, 1), (4, 65, 4)], 5: [(0, 65, 3), (3, 67, 1), (4, 70, 4)], 6: [(0, 69, 6), (6, 67, 2)], 7: [(0, 67, 8)], 8: [(0, 74, 3), (3, 72, 1), (4, 69, 4)], 9: [(0, 70, 4), (4, 67, 4)], 10: [(0, 65, 4), (4, 70, 4)], 11: [(0, 69, 4), (4, 73, 4)], 12: [(0, 74, 4), (4, 77, 4)], 13: [(0, 76, 2), (2, 77, 2), (4, 72, 4)], 14: [(0, 74, 4), (4, 79, 4)], 15: [(0, 76, 4), (4, 73, 4)], 19: [(0, 62, 4), (4, 65, 4)], 20: [(0, 67, 3), (3, 65, 1), (4, 62, 4)], 23: [(0, 65, 4), (4, 69, 4)], 24: [(0, 67, 4), (4, 72, 4)], 25: [(0, 70, 4), (4, 74, 4)], 26: [(0, 74, 4), (4, 76, 4)], 27: [(0, 78, 4), (4, 76, 2), (6, 74, 2)], 28: [(0, 71, 3), (3, 74, 1), (4, 79, 4)], 29: [(0, 78, 4), (4, 74, 4)], 30: [(0, 74, 4), (4, 70, 4)], 31: [(0, 69, 8)]}
for b, c in enumerate(CH):
    t = b * B; g = INT[b]
    if b not in (16, 17, 18, 19, 20):  # 分散和音
        for i, k in enumerate((1, 2, 3, 2, 1, 3, 2, 3)): put(PZ, pizz(c[k] - (12 if k == 1 else 0), .30 * g * (1.15 if i % 4 == 0 else .85)), t + i * q, 1, (i % 4 - 1.5) * .3)
    if b in (16, 17, 18):  # 閉鎖と壁：低い音だけ
        for i in (0, 3, 6): put(P, piano(c[0] - 12 if c[0] > 40 else c[0], q * 2.5, .55 * g), t + i * q)
        put(S, bow(c[2] + 12, B, .10, 1.2, 1300), t, 1, .4); put(S, bow(c[2] + 13 if b == 18 else c[3] + 12, B, .07, 1.4, 1300), t, 1, -.4)
    else: put(P, piano(c[0] + (12 if b in (19, 20) else 0), B * .9, .42 * g), t, 1, -.1); put(P, piano(c[2], B * .5, .20 * g), t + 4 * q, 1, .15)
    if b >= 4 and b not in (19, 20): put(S, bow(c[0] + 12, B, .20 * g, .35, 900), t, 1, -.35)
    if (6 <= b < 16) or b >= 22:
        for k in (1, 2): put(S, bow(c[k], B, .10 * g, .5, 1500 + 500 * (b >= 27)), t, 1, .3 * k - .1)
    if b >= 27: put(S, bow(c[3] + 12, B, .085 * g, .5, 2600), t, 1, .5)
    for i, m, d in MEL.get(b, []): put(S, bow(m - (12 if b in (19, 20) else 0), d * q, (.22 if b in (19, 20) else .15) * g, .12, 2300), t + i * q, 1, .12); (b < 16 or b >= 23) and put(P, piano(m, d * q, .16 * g), t + i * q, 1, .2)
BG = hall(.8 * P + 1.0 * PZ + .75 * S, 2.2, .20)
# ---- 効果音
def modal(fs, ds, amps, s, click=.3, bp=(300, 5000), cd=120): t = T(s); return sum(a * np.sin(2 * np.pi * f * t * (1 + .002 * R.standard_normal())) * np.exp(-t * d) for f, d, a in zip(fs, ds, amps)) + click * flt(R.standard_normal(len(t)), *bp) * np.exp(-t * cd)
def noise(s, lo, hi, env): t = T(s); return flt(R.standard_normal(len(t)), lo, hi) * env(t / s)
swell = lambda a, b: (lambda u: np.clip(u, 0, 1) ** a * (1 - np.clip(u, 0, 1)) ** b * ((a + b) ** (a + b) / (a ** a * b ** b)))
def fx(n):
    j = 1 + .05 * R.standard_normal()
    if n == "wood": return modal([210 * j, 480 * j, 890 * j], [28, 42, 60], [.8, .4, .2], .35, .5) + .5 * np.pad(modal([260 * j, 610 * j], [35, 50], [.6, .3], .25, .4), (int(.045 * SR), int(.055 * SR)))
    if n == "woodbig": return modal([82, 165, 330, 610], [9, 14, 25, 40], [1, .7, .4, .2], .8, .6, (150, 3000), 60)
    if n == "clack": return modal([520 * j, 1150 * j, 2100 * j], [55, 75, 100], [.6, .35, .15], .2, .4) + .25 * np.pad(modal([2900 * j, 4100 * j], [30, 40], [.3, .2], .2, 0), (0, 0))
    if n == "knock": return modal([340 * j, 720 * j, 1300], [38, 55, 80], [.8, .35, .12], .25, .35)
    if n == "paper": return .9 * noise(.22, 900, 6500, lambda u: np.exp(-u * 5) * (1 + .8 * np.sin(u * 70))) + np.pad(modal([420 * j, 900 * j], [60, 80], [.4, .2], .12, .2), (int(.05 * SR), int(.05 * SR)))[:int(.22 * SR)]
    if n == "pop": return modal([620 * j, 930 * j], [45, 60], [.6, .25], .18, .1)
    if n == "rise": return 1.3 * noise(1.1, 45, 220, swell(1.2, 1.4)) + .25 * noise(1.1, 300, 1500, swell(1, 2))
    if n == "swish": return .6 * noise(.55, 500, 3800, swell(1.4, 1.8))
    if n == "slide": return .55 * noise(.7, 250, 2200, swell(.6, .8)) * (1 + .3 * np.sin(2 * np.pi * 34 * T(.7)))
    if n == "thud": t = T(.9); return 1.5 * np.sin(2 * np.pi * (46 * t + 1.6 * (1 - np.exp(-t * 26)))) * np.exp(-t * 7) + .8 * noise(.9, 120, 1600, lambda u: np.exp(-u * 26)) + .22 * noise(.9, 900, 5000, lambda u: np.exp(-u * 9))
    if n == "steps":
        o = np.zeros(int(2.4 * SR))
        for i in range(26): k = modal([190 * (1 + .3 * R.random()), 420], [70, 90], [.5, .2], .09, .35, (250, 2200), 90); a = int((.05 + 2.1 * R.random()) * SR); o[a:a + len(k)] += k * (.25 + .3 * R.random())
        return o
    if n in ("car",): t = T(2.6); return (.5 * sum(np.sin(2 * np.pi * 43 * k * t + .6 * np.sin(2 * np.pi * 7 * t)) / k for k in (1, 2, 3, 5)) + .5 * noise(2.6, 60, 420, lambda u: 1 + 0 * u)) * np.minimum(1, np.minimum(t / .25, (2.6 - t) / .9))
    if n == "brake": return .18 * noise(.5, 1500, 3200, swell(.5, 1.5))
    if n == "tick": return modal([1900 * j, 3300], [120, 160], [.35, .15], .08, .25, (1500, 7000), 260)
    if n == "clockrun":
        o = np.zeros(int(3.2 * SR)); x = 0.
        for i in range(34): k = fx("tick"); a = int(x * SR); a + len(k) < len(o) and o.__setitem__(slice(a, a + len(k)), o[a:a + len(k)] + k); x += .20 - .13 * np.sin(np.pi * min(1, x / 3.0))
        return o
    if n == "wind": return .30 * noise(4.0, 200, 900, swell(.8, .8))
    if n == "drum": return modal([72, 118], [9, 14], [1, .4], .6, .3, (100, 900), 50)
    if n == "shutter": return .5 * noise(.10, 1800, 8000, lambda u: np.exp(-u * 9)) + .4 * np.pad(noise(.06, 1200, 6000, lambda u: np.exp(-u * 8)), (int(.04 * SR), 0))[:int(.10 * SR)]
    if n == "birds":
        o = np.zeros(int(3 * SR))
        for i in range(9): t = T(.09); k = np.sin(2 * np.pi * (3300 + 500 * R.random()) * t + 9 * np.sin(2 * np.pi * 22 * t)) * np.hanning(len(t)); a = int(R.random() * 2.7 * SR); o[a:a + len(k)] += .16 * k
        return o
G = dict(wood=.55, woodbig=.6, clack=.38, knock=.5, paper=.30, pop=.4, rise=.8, swish=.42, slide=.5, thud=.32, steps=.55, car=.20, brake=.5, tick=.42, clockrun=.40, wind=.6, drum=.75, shutter=.5, birds=.30); X = np.zeros((2, N))
for n, t, g, p in json.load(open(CUE)): put(X, fx(n), t, g * G[n], p)
X = hall(X, .9, .12)
# ---- ナレーション
V = np.zeros(N)
for l in TL["lines"]:
    r, w = wavfile.read(f"{H}/../../build_dio/{NM}/{l['id']}.wav"); w = w.astype(float) / 32768; w = w.mean(1) if w.ndim > 1 else w; y = np.interp(np.arange(int(len(w) * SR / r)) * r / SR, np.arange(len(w)), w); i = int(l["t0"] * SR); y = y[:N - i]; V[i:i + len(y)] += y
V = flt(V, 70); rm = lambda x: np.sqrt((x[np.abs(x) > .01] ** 2).mean()); V *= .105 / rm(V); env = np.sqrt(np.maximum(flt(V ** 2, hi=2.2, o=1), 0)); k = np.clip(env / .07, 0, 1); BG *= .080 / np.sqrt((BG ** 2).mean()); D = BG * (1 - .68 * k); XD = X * (1 - .30 * k) * .78
def save(n, x): x = np.atleast_2d(x); x = np.vstack([x, x]) if len(x) == 1 else x; wavfile.write(f"{OUT}/{n}.wav", SR, (np.clip(x.T, -1, 1) * 32767).astype(np.int16))
M = np.vstack([V, V]) + D + XD; M = np.tanh(M * 1.15) / 1.15; pre = 10 ** (0 / 20); save("tmp", M * .8)
j = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{OUT}/tmp.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(j.split("I:")[-1].split("LUFS")[0]); g = .8 * 10 ** ((-14 - I) / 20); pk = np.abs(M * g).max(); Y = np.where(np.abs(M * g) > .7, np.sign(M) * (.7 + .19 * np.tanh((np.abs(M * g) - .7) / .19)), M * g); save("mix", Y); save("narration", V * g); save("bgm", BG * g); save("sfx", X * .78 * g); os.remove(f"{OUT}/tmp.wav")
db = lambda x: 20 * np.log10(np.sqrt((np.asarray(x) ** 2).mean()) + 1e-9); sp = k > .8; print("長さ", N / SR, "元の大きさ", I, "山", pk); print("声の間の 声/曲/効果音 dB", [round(db(z[..., sp]), 1) for z in (V, D, XD)], "声なし 曲/効果音", [round(db(z[..., k < .1]), 1) for z in (D, XD)])
for l in TL["lines"]: a = int(l["t0"] * SR); s = slice(a, a + int(l["voice"] * SR)); print(l["id"], *[round(db(z[..., s]), 1) for z in (V, D, XD)])
