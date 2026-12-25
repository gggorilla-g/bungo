# dome_snd.py — カノンの丘の音。events() の接触だけから鳴らす。高さは物が持つ値、音色は周ごとの材質、大きさは画面での近さ
import sys, os, math, functools, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dome as D_
from dome import *
def sound(path):
    SR = O.SR; n = int(TT * SR); bus = {k: np.zeros((n, 2)) for k in ("mel", "acc", "low", "mech")}; rg = np.random.default_rng(3); tt = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); cams = [camera(i / 20) for i in range(1280)]
    def place(q, t): az, el, D, X = cams[int((t % TT) * 20) % 1280]; E = X + V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)) * D; R_ = V3(math.cos(az), 0, -math.sin(az)); return np.linalg.norm(q - E) / D, D, .5 + .36 * max(-1, min(1, (q - X) @ R_ / (max(D, 5) * .30)))
    def put(bs, t, x, g, pan):
        x = x if x.ndim == 2 else np.stack([x, x], 1); i = (np.arange(len(x)) + int(round((t % TT) * SR))) % n
        for c_, a in ((0, math.cos(pan * math.pi / 2)), (1, math.sin(pan * math.pi / 2))): np.add.at(bus[bs][:, c_], i, x[:, c_] * g * a * 1.414)
    def bp(x, lo, hi): f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), len(x))
    def thud(lo, hi, dc, dur=.10, at=.0015): t = tt(dur); x = bp(rg.normal(0, 1, len(t)), lo, hi) * np.exp(-t / dc) * (1 - np.exp(-t / at)); return x / np.abs(x).max()
    def bar_(m, parts, soft, dur, at, spread=.35, beat=.0009):   # parts＝(倍率, 強さ, 440Hzでの減衰秒)。soft＝槌のやわらかさ（Hz、これより上が弱まる）
        t = tt(dur); f0 = hz(m); out = np.zeros((len(t), 2)); q = f0 / 440
        for r, a, d in parts:
            f = f0 * r
            if f > 15000: continue
            a = a / (1 + (f / soft) ** 2); d = d * q ** -.45
            for c_ in (0, 1):      # 左右でわずかに高さの違う2つの振動 → ゆっくりしたうなりと広がり
                w = 1 + beat * (c_ * 2 - 1) * (1 if r < 5 else .5); ph = rg.random() * .6; out[:, c_] += a * (np.sin(TAU * f * w * t + ph) + spread * np.sin(TAU * f * (1 + beat * 1.7) * t + ph + 1)) * (.35 * np.exp(-t / (d * .22)) + .65 * np.exp(-t / d))
        out *= ((1 - np.exp(-t / at)) * (1 - sm_(t, dur)))[:, None]; return out / np.abs(out).max()
    sm_ = lambda t, d: np.clip((t - d * .8) / (d * .2), 0, 1) ** 2
    @functools.lru_cache(None)
    def snd(k, m, v):   # k＝周（0＝低音、"j"＝鈴の中の玉）
        b_ = (.7, 1, 1.35)[v]
        if k == "j":
            t = tt(1.6); out = np.zeros((len(t), 2)); r_ = np.random.default_rng(m * 7 + v); fs = np.array([2650, 3380, 4120, 5230, 6480, 7900]) * (1 + .018 * (m - 88)) * (1 + .02 * r_.normal(0, 1, 6)); hits = [(0, 1), (.021, .55), (.052, .62), (.088, .34), (.131, .28), (.19, .15)]
            for d_, a_ in hits:
                q = np.maximum(t - d_ - .006 * r_.random(), 0); on_ = (q > 0)
                for f_, g_, dc_ in zip(fs, (1, .9, .7, .5, .3, .18), (.30, .24, .20, .15, .11, .08)):
                    for c_ in (0, 1): out[:, c_] += on_ * a_ * g_ * (.7 + .6 * r_.random()) * np.sin(TAU * f_ * (1 + .0015 * c_) * q + r_.random() * 6) * np.exp(-q / dc_) * (1 - np.exp(-q / .0012))
            out /= np.abs(out).max()
            return out / np.abs(out).max()
        if k == 0: return bar_(m, ((.5, .20, 3.4), (1, 1, 2.6), (2, .62, 2.0), (3.0, .30, 1.3), (4.18, .20, .8), (5.43, .10, .5)), 2000 * b_, 7.0, .004, beat=.0008)      # 低い大きな鈴
        if k == 1: z = bar_(m, ((1, 1, 3.0), (2, .34, 1.7), (3.0, .52, 1.25), (4.18, .30, .60), (5.43, .26, .38), (6.79, .18, .22), (8.21, .13, .14)), 6500 * b_, 7.0, .0010, beat=.0016); w_ = snd("j", 90, v); z[:len(w_)] += w_ * .14; return z / np.abs(z).max()      # 吊り鈴
        if k == 2: return bar_(m, ((1, 1, 2.2), (2, .06, 1.4), (4, .44, .75), (10, .22, .18)), 5000 * b_, 5.5, .0018)      # 金の板：鉄琴
        if k == 3: return bar_(m, ((1, 1, .75), (3.93, .28, .18), (9.2, .10, .05), (.5, .05, .3)), 2600 * b_, 2.6, .0020, beat=.0004)      # 楓：木琴
        if k == 4: return bar_(m, ((1, 1, 1.5), (2, .26, .9), (3.0, .50, .7), (4.18, .30, .4), (5.43, .24, .25), (6.79, .16, .16)), 6500 * b_, 4.0, .0010, beat=.0016)      # 据えた鈴
        if k == 5: return bar_(m, ((1, 1, .50), (3.93, .22, .13), (9.2, .05, .04)), 1900 * b_, 1.8, .0026, beat=.0004)      # 紫檀
        if k == 6: return bar_(m, ((1, 1, .55), (2.7, .10, .16), (4.0, .20, .20), (9.0, .06, .05)), 3600 * b_, 2.0, .0012, beat=.0008)      # 磁器
        return bar_(m, ((1, 1, .95), (3.0, .34, .45), (4.18, .24, .26), (6.79, .12, .12)), 7500 * b_, 2.6, .0009, beat=.0016)      # 小さい鈴
    AM = {0: .52, 1: .74, 2: .60, 3: .62, 4: .50, 5: .50, 6: .38, 7: .36}; OTH = {0: .74, 1: .32, 2: .25, 3: .30, 4: .17, 5: .21, 6: .15, 7: .12}; BUS = {0: "low", 1: "mel", 2: "mel", 3: "acc", 4: "mel", 5: "acc", 6: "acc", 7: "acc"}      # カメラの玉の強さ、ほかの玉の割合
    TK = {0: (90, 700, .03, .10), 1: (600, 2600, .008, .04), 2: (500, 2400, .010, .06), 3: (400, 2000, .010, .07), 4: (700, 2800, .006, .03), 5: (350, 1700, .010, .06), 6: (900, 3500, .006, .035), 7: (900, 3500, .005, .02)}; MIX = {}
    for t, k, j, m, c in events():
        hero = abs(t - c) < 1e-6; q = bpos(c); rel, D, pan = place(q, t); beat = (j % k == 0) if k else True; ac = (1.0 if beat else .80) * (1 + .05 * rg.normal()); full = sm((D - 14) / 14); G = ac if hero else ac * OTH[k] * (min(1.5, 1.15 / max(.55, rel)) ** 1.6) * (1 + .5 * full)      # 引きの画では、ほかの玉も同じくらい聞こえる
        MIX.setdefault((int(t // 8), hero), []).append((AM[k] * G) ** 2); put(BUS[k], t, snd(k, m, 2 if hero and beat else 1 if hero or full > .5 else 0), AM[k] * G, pan); lo, hi, dc, g = TK[k]; put("mech", t, thud(lo, hi, dc), g * G, pan)
    print("8秒ごとの、カメラの玉の割合%", [round(100 * sum(MIX.get((b, True), [0])) / (sum(MIX.get((b, True), [0])) + sum(MIX[(b, False)]))) for b in range(8)])
    step = 480; m_ = n // step; y = bus["mech"]      # 転がる音
    for k in range(NB):
        env = np.zeros((m_ + 1, 2))
        for i in range(0, m_ + 1):
            t = i * step / SR; c = (t + 8 * k) % TT; v = 0 if C_L <= c < C_T else np.linalg.norm(bpos(c + .01) - bpos(c)) / .01; rel, D, pan = place(bpos(c), t); g = min(v, 6) / 5 * (1 if k == 0 else .4) / max(.6, rel) * min(1, 12 / D); env[i] = g * math.cos(pan * math.pi / 2), g * math.sin(pan * math.pi / 2)
        env = np.stack([np.convolve(np.r_[env[-9:, j], env[:, j], env[:9, j]], np.hanning(19) / 9, "valid") for j in (0, 1)], 1); x = bp(rg.normal(0, 1, n), 160, 900); x /= x.std(); ti = np.arange(n) / step; y += np.stack([x * (1 + .25 * np.sin(TAU * ti / 23 + k)) * np.interp(ti, np.arange(m_ + 1), env[:, j]) for j in (0, 1)], 1) * .022
    # 部屋の響き：初めの反射 ＋ 高さごとに長さの違う残響（低い音2.8秒、高い音ほど早く消える）
    L = int(4.0 * SR); tl = np.arange(L) / SR; ir = np.zeros((L, 2))
    for lo, hi, rt in ((120, 350, 2.8), (350, 1000, 2.6), (1000, 2800, 2.0), (2800, 7000, 1.2)):
        for c_ in (0, 1): z = bp(rg.normal(0, 1, L), lo, hi); ir[:, c_] += z / z.std() * np.exp(-6.9 * tl / rt)
    ir *= (np.clip((tl - .022) / .05, 0, 1) ** .7)[:, None]; ir *= .16 / np.sqrt((ir ** 2).sum(0))
    for d_, g in ((.013, .10), (.019, .08), (.027, .07), (.036, .055), (.047, .045)):
        for c_ in (0, 1): ir[int((d_ + .0021 * c_) * SR), c_] += g
    send = bus["mel"] * .62 + bus["acc"] * .55 + bus["low"] * .28 + bus["mech"] * .22; F_ = np.fft.rfft(send, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); wet = np.fft.irfft(F_, n, axis=0); dry = sum(bus.values()); print("響き/直接 dB", round(20 * math.log10(np.sqrt((wet ** 2).mean() / (dry ** 2).mean())), 1), {k: round(20 * math.log10(np.sqrt((v ** 2).mean()) + 1e-9), 1) for k, v in bus.items()})
    y = dry + wet; f = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(y, axis=0) * ((f > 30) * (1 + .18 / (1 + (f / 220) ** 2)) / (1 + (f / 9500) ** 4) ** .5)[:, None], n, axis=0)
    # 密な所と薄い所の差を半分に縮める（つなぎ目でも途切れない、ゆっくりした音量の調整）
    e = np.sqrt((y ** 2).mean(1)); w = int(4 * SR); cs = np.cumsum(np.r_[e[-w:] ** 2, e ** 2, e[:w] ** 2]); r = np.sqrt((cs[2 * w:] - cs[:-2 * w])[:n] / (2 * w)); y *= ((r / r.mean()) ** -.5)[:, None]; y /= np.abs(y).max(); wr = lambda z, q: (z.astype(np.float32).tofile(q + ".f32"), subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", q + ".f32", q], check=True), os.remove(q + ".f32"))
    for k in range(4):
        wr(y, path); r = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(r.split("I:")[1].split()[0])
        if k < 3: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .55, np.sign(y) * (.55 + .28 * np.tanh((np.abs(y) - .55) / .28)), y)
    wr(np.roll(y, -int(START * SR), 0), path.replace("a.wav", "b.wav")); m = y.mean(1); print(" ".join(r.split()), "4秒ごとdB", [round(20 * math.log10(np.sqrt((m[i * 4 * SR:(i + 1) * 4 * SR] ** 2).mean())), 1) for i in range(16)])
    N = 8192; res = []      # カメラの玉の音が、その高さの範囲で一番強いか
    for c, k, j, mm in items():
        w = np.abs(np.fft.rfft(np.take(m, range(int((c + .015) * SR), int((c + .015) * SR) + N), mode="wrap") * np.hanning(N))) ** 2; f = np.fft.rfftfreq(N, 1 / SR); e = lambda k_: w[(f > hz(k_) * .98) & (f < hz(k_) * 1.02)].sum(); res.append((k, e(mm) >= .8 * max(e(k_) for k_ in range(mm - 7, mm + 8))))
    print("カメラの玉の音が一番強い（周ごと）", {k: f"{sum(r for q, r in res if q == k)}/{sum(q == k for q, _ in res)}" for k in range(8)})
