# goldcanon_stone.py — goldcanon の音を石の効果音だけで鳴らす版（持ち主 12/23「効果音っぽいカノンにして石が擦れるような」）
#   12/23「bgmはいらない」：一続きの響きは入れない。鳴るのは物が動いた時だけ。楽器は使わない。引っかかって滑る粒（スティックスリップ）と、ざらついた雑音を、和音・旋律の高さで響く石の共鳴に通す
#     ・ブロックが上がる：止まらない擦れる音。次の和音で響き、近づくほど大きくなる
#     ・上がりきった瞬間：石が止まる低い音　・玉が鋲を通る：石を打つ音　・玉が転がる：溝をこする細い音が旋律の高さで続く
#   python3 tools/goldcanon_stone.py → output/goldcanon_stone.mp4（絵は output/goldcanon.mp4 のまま）
import os, sys, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.signal import butter, sosfilt, oaconvolve, iirpeak, lfilter
import kalimba as K
SRC = sys.argv[1] if len(sys.argv) > 1 else "output/goldcanon.mp4"; SR, ST, NS = 48000, 3.0, 8; DUR = ST * NS; BD = "build_goldcanon"; n = int((DUR * 2 + 5) * SR); hz = lambda m: 440 * 2 ** ((m - 69) / 12); rn = lambda x: x / (np.abs(x).max() + 1e-9); bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
B = {k: np.zeros((n, 2), np.float32) for k in ("rub", "roll", "hit", "lock", "catch")}
def add(b, x, t, g, pan=.5):
    i = int(t * SR); m = min(len(x), n - i)
    if i >= 0 and m > 0: B[b][i:i + m, 0] += x[:m] * g * math.cos(pan * math.pi / 2) * 1.41; B[b][i:i + m, 1] += x[:m] * g * math.sin(pan * math.pi / 2) * 1.41
def ring(e, notes, q=38):
    """石の共鳴：notes＝[(高さ, 強さ)]。板の倍音（1, 2.76, 5.4 倍）も少し"""
    o = 0
    for m, g in notes:
        for r, a, k in ((1, 1, 1), (2.76, .30, 1.3), (5.40, .10, 1.5)):
            f = hz(m) * r
            if f < 9000: b_, a_ = iirpeak(f, q * k, fs=SR); y = lfilter(b_, a_, e); o = o + g * a * y / (np.sqrt((y ** 2).mean()) + 1e-9)
    return o
def rub(L, notes, rng, rough=1.0):
    """石と石の擦れ：速さ v（なめらかに動き出して止まる）に合わせて、引っかかりの粒が細かく強くなる"""
    N = int(L * SR); u = np.arange(N) / N; v = np.minimum(1, u / .10) * np.minimum(1, (1 - u) / .012) * (.42 + .58 * u ** 1.6) * (1 + .10 * np.sin(2 * np.pi * 3.1 * u + rng.uniform(0, 6))); tail = int(.35 * SR); wob = np.interp(u, np.linspace(0, 1, 40), rng.uniform(.6, 1.15, 40)); rate = (22 + 190 * v) * wob; ph = np.cumsum(rate / SR + rng.normal(0, .0016, N)); hit = np.flatnonzero(np.diff(np.floor(np.maximum.accumulate(ph))) > 0); e = np.zeros(N + tail); e[hit] = rng.lognormal(0, .7, len(hit)) * (.15 + v[hit]) * rng.choice([-1, 1], len(hit)); vv = np.concatenate([v * wob, np.zeros(tail)]); nz = rng.normal(0, 1, N + tail)
    e = lfilter([1], [1, -.55], e); dust = bp(nz, 1500, 7500) * vv * (.45 + .55 * np.clip(lfilter([.02], [1, -.98], np.abs(e)) * 9, 0, 1)); ex = e + nz * vv * .10; low = bp(ex, 55, 210); grit = bp(ex, 450, 3800)
    return rn(rn(ring(ex, notes)) * 1.0 + rn(grit) * 1.3 * rough + rn(dust) * 1.1 * rough + rn(low) * .35)
def stone(m, rng, L=1.4, d=.26):
    """石を打つ音：にごった倍音がすぐ消える＋こつんという粒"""
    t = np.arange(int(L * SR)) / SR; f = hz(m); x = sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t / (d * k)) for r, a, k in ((1, 1, 1.5), (1.006, .5, 1.3), (2.32, .42, .55), (3.91, .24, .30), (6.1, .12, .16)) if f * r < 15000); c = bp(rng.normal(0, 1, len(t)), 1400, 8000) * np.exp(-t / .006); return rn(rn(x) * np.minimum(1, t / .0008) + rn(c) * .30)
CATCH = .078 * ST      # 落ちかけた玉をブロックが受け止める瞬間（goldcanon.py の drop と height が交わる所）
MEL = [78, 76, 74, 73, 71, 69, 71, 73]
for k in range(2 * NS + 1):
    c = k % 8; rng = np.random.default_rng(100 + c); t = k * ST; r, t3, f5 = K.CANON[c]; tn = K.canon_tones(c, 28, 104); near = lambda m, tn=tn: min(tn, key=lambda v: (abs(v - m), v)); r2, q3, q5 = K.CANON[(c + 1) % 8]; t2 = K.canon_tones((c + 1) % 8, 28, 104); near2 = lambda m: min(t2, key=lambda v: (abs(v - m), v)); lowr = lambda x: x - 12 * math.ceil((x - 48) / 12) if x > 48 else x
    a, b = lowr(r), lowr(r2); m0, m1 = MEL[c], MEL[(c + 1) % 8]
    add("rub", rub(1.0 * ST, [(b, 1), (near2(b + 7), .7), (near2(b + 16), .7), (m1 - 12, .95), (m1, .45)], rng), t + .25 * ST, .95, .48)          # 次のブロックがずっと押し上がってくる（次の和音で響き、近づくほど大きい）。止まる瞬間に切れる
    pat = lambda m: [m, near(m - 9), near(m - 5), near(m - 9), near(m - 2), near(m - 5), near(m + 4), near(m - 5)]; low = pat(near(MEL[(c - 1) % 8] - 12))
    for q, m in enumerate(pat(m0)):
        v = (1, .50, .62, .48, .74, .50, .68, .54)[q]; u = t + (q * ST / 8 if q else CATCH); add("hit", stone(m, rng), u, .60 * v, .42)
        if q % 2 == 0: add("hit", stone(low[q], rng, 1.8, .36), u, .55 * v, .60)
        N = int((ST / 8 + .10) * SR); e = rng.normal(0, 1, N) * (.6 + .4 * np.abs(lfilter([.004], [1, -.996], rng.normal(0, 1, N))) * 14); w = np.minimum(1, np.arange(N) / (.03 * SR)) * np.minimum(1, (N - np.arange(N)) / (.09 * SR)); add("roll", rn(bp(e, 500, 4200)) * w, u, .10 * v, .46)      # 転がる音
    add("catch", stone(m0, rng, .9, .14), t + CATCH, 1.0, .56)
    N = int(1.6 * SR); to = np.arange(N) / SR; th = np.sin(2 * np.pi * np.cumsum(52 + 70 * np.exp(-to / .016)) / SR) * np.exp(-to / .17); cr = np.zeros(N); h = (rng.exponential(.035, 26) * SR).astype(int); cr[h[h < N]] = rng.normal(0, 1, (h < N).sum()); cr = bp(cr, 500, 6500)
    md = [near(v) for v in (62, 66, 69)]; add("lock", rn(rn(sum(g * stone(m, rng, 1.6, .26) for m, g in zip(sorted(set(md)), (1, .8, .7)))) + .22 * rn(cr)), t + .25 * ST, .95)      # 上がりきって止まる。12/23 持ち主「低いバスっぽい音もいらない」：低い音（th と低い根音）は使わず、中くらいの高さの和音だけ
y = B["catch"] * .60      # 12/23「ドーンみたいな音いらない」：床が止まる音（lock）も混ぜない。玉が受け止められる「コツ」だけ（高さはカノンの旋律）
#     # 12/23 持ち主「石が擦れる音がいらない」「bgmもうるさい」：擦れる音・転がる音・鋲ごとの連打（hit）は混ぜない。1枚に2つだけ：玉が受け止められる小さな音と、床が止まる音（和音はここに残る）
rng = np.random.default_rng(5); Q = int(3.0 * SR); ir = rng.normal(0, 1, (Q, 2)) * np.exp(-np.arange(Q) / SR / .60)[:, None]; ir = sosfilt(butter(1, [160, 3600], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); y = y + np.stack([oaconvolve(y[:, q], ir[:, q])[:n] for q in range(2)], -1) * .07       # 石の部屋の響き
y = sosfilt(butter(4, 190, "high", fs=SR, output="sos"), y, axis=0)[int(DUR * SR):int(2 * DUR * SR)]; P = f"{BD}/stone.wav"
def w(z):
    z.astype(np.float32).tofile(P + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", P + ".f32", P], check=True); s = subprocess.run(["ffmpeg", "-i", P, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; return float(s.split("I:")[1].split("LUFS")[0]), s
y = y / np.abs(y).max()
for _ in range(3): I, s = w(y); y = y * 10 ** ((-24 - I) / 20); y = np.where(np.abs(y) > .55, np.sign(y) * (.55 + .29 * np.tanh((np.abs(y) - .55) / .29)), y)
I, s = w(y); print(" ".join(s.split()), "つなぎ目", np.abs(y[-1] - y[0]).max())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", P, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-movflags", "+faststart", SRC.replace(".mp4", "_tap.mp4")], check=True)
