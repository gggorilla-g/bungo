"""中の人コントの音：効果音（場面の動きに合わせる。低い衝撃音は使わない）とBGM（自作のピチカート）。声の間はBGMを下げる"""
import numpy as np, wave
from scipy.signal import butter, sosfilt, resample_poly
SR = 48000
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def T(d): return np.arange(int(SR * d)) / SR
rng = np.random.default_rng(5)
def noise(d, lo, hi, a=.05, r=.1): t = T(d); return bp(rng.standard_normal(len(t)), lo, hi) * np.minimum(1, t / a) * np.minimum(1, (d - t) / r)
def blip(f, d=.12, k=30, bend=0): t = T(d); return np.sin(2 * np.pi * np.cumsum(f * (1 + bend * t / d)) / SR) * np.exp(-t * k) * np.minimum(1, t / .003)
def wood(f): return blip(f, .1, 55) + .4 * blip(f * 2.7, .1, 90)
def bell(f, d=1.2): t = T(d); return (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)) * np.exp(-t * 4) * np.minimum(1, t / .003)
def sq(f0, f1, d): t = T(d); f = f0 * (f1 / f0) ** (t / d); return np.sin(2 * np.pi * np.cumsum(f) / SR + 1.2 * np.sin(2 * np.pi * 7 * t)) * np.sin(np.pi * t / d) ** .6
def pluck(m, d=.7): f = 440 * 2 ** ((m - 69) / 12); t = T(d); return sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 * np.exp(-t * (6 + 3 * k)) for k in range(1, 6)) * np.minimum(1, t / .002)
def make(sp, tl, B):
    N = int(SR * tl["total"]); vo = np.zeros(N); fx = np.zeros(N); bg = np.zeros(N)
    def add(b, t, s, g):
        i = int(t * SR); 
        if i < 0: s = s[-i:]; i = 0
        n = min(len(s), N - i)
        if n > 0: b[i:i + n] += s[:n] * g
    L = {l["fx"]: dict(l, **b) for l, b in zip(sp["lines"], tl["beats"])}; A = lambda f, k: L[f]["t0"] + k * L[f]["voice"]
    for l in L.values():
        with wave.open(f"{B}/{l['id']}.wav") as w: a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768; r = w.getframerate()
        a = resample_poly(a[:int((l["voice"] + .06) * r)], SR // 1000, r // 1000); a /= np.sqrt((a[np.abs(a) > .02] ** 2).mean()) / .14; add(vo, l["t0"], a, 1)
    end = tl["total"]
    # 吸う音（冒頭と最後。右は細く、左は太く）
    if 'face' in L: add(fx, 0, noise(1.3, 700, 2600, .25, .5), .22)
    add(fx, end - .95, noise(.95, 700, 2600, .4, .03), .2)
    for k in (0, .7, 1.4): add(fx, A("push", 0) + .1 + k, sq(300, 360, .16), .09)
    add(fx, A("light", .1), blip(2300, .05, 90) + .5 * blip(3400, .05, 120), .22)
    add(fx, A("wall", .15), sq(180, 330, 1.0), .11)
    p = 2 * np.pi / 7.5; t = L["poke"]["t0"] - .08 + p / 4
    while t < L["blood"]["t0"] - .1: add(fx, t, sq(420, 300, .13), .13); t += p
    for i in range(14): add(fx, A("blood", .42) + i * .1, blip(420 + 34 * i, .09, 40, .25), .10)
    add(fx, A("narrow", 0), noise(L["narrow"]["voice"], 1400, 3800, .2, .4) * np.linspace(1, .45, int(SR * L["narrow"]["voice"])), .12)
    add(fx, A("both", 0), noise(L["both"]["voice"], 500, 1900, .2, .4), .10)
    for i in range(12): add(fx, A("drain", .15) + i * .12, blip(860 - 38 * i, .09, 40, -.2), .08)
    for i in range(int((L["swapped"]["t0"] - A("swap", .05)) / .125)): add(fx, A("swap", .05) + i * .125, wood(1500 if i % 2 else 1150), .10)
    for k, m in enumerate((79, 76)): add(fx, A("swap", .62) + k * .3, bell(440 * 2 ** ((m - 69) / 12)), .13)
    for k, m in enumerate((72, 76, 79)): add(fx, A("swapped", 0) + k * .09, bell(440 * 2 ** ((m - 69) / 12), .8), .08)
    sc = [60, 62, 64, 67, 69, 72, 74, 76]
    for i in range(8): add(fx, A("people", .3) + i * .1 if i < 7 else A("people", .62), wood(440 * 2 ** ((sc[i] + 7 - 69) / 12)), .17)
    add(fx, A("why", .35), sq(330, 520, .3), .09)
    # BGM：104BPM、ハ長調。拍の頭に低い音、裏に和音
    q = 60 / 104; C = [(48, 64, 67), (45, 60, 64), (41, 57, 60), (43, 59, 62)]; t = 0; b = 0
    while t < end - .15:
        r, x, y = C[(b // 4) % 4]; add(bg, t, pluck(r if b % 2 == 0 else r + 7), .5); add(bg, t + q / 2, pluck(x) + pluck(y), .2)
        if b % 8 in (2, 5): add(bg, t, pluck(y + 12), .16)
        t += q; b += 1
    env = np.convolve(np.abs(vo), np.ones(4800) / 4800, "same"); duck = 1 - .5 * np.minimum(1, env / .05)
    m = vo + fx * 1.2 + bg * .24 * duck; m = np.tanh(m * 1.5) / 1.5
    n = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); print("声 %.1f 効果音 %.1f BGM %.1f dB" % (n(vo), n(fx * 1.2), n(bg * .24 * duck)))
    with wave.open(f"{B}/mix.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 32767).astype(np.int16).tobytes())
