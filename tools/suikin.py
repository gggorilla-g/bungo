# suikin.py — 水琴窟を、水滴で弾く（縦のショート 1080×1920）
#   持ち主 12/12「こんしんのいやしショート企画して」→ 案「水琴窟を、水滴で弾く」に「いんじゃね」
#   docs/kokochiyosa.md の決まりで組む：冒頭1秒で問い／途中はばらばらで予想しにくく、最後にそろって納得／落ちる瞬間と音を合わせる／
#     絵の複雑さは中くらい・地は暗く彩度低め・波紋は髪の毛ほどの細い線／ループ
#   しくみ：
#     ・水面の上に12の水滴の口。口 i は 18秒の間に 1+i 回落ちる（周期 18/(1+i) 秒。12/12「やかましい」→ 6〜17回から 1〜12回に減らした）。どれも 18秒でちょうど整数回なので、18秒で全部そろう
#     ・落ちたところから、細い波紋が広がる（速さ一定・だんだん薄く）
#     ・音：落ちた瞬間に「ぽつ」という水の音と、かめの中で響く澄んだ音（いまの和音＝カノン進行の音）
#   流れ：最初に1滴（問い）→ 12滴がいっしょに落ちて始まる → ばらばら → 9秒で偶数回の口だけそろう → 18秒で全部そろう（答え）→ 静まって最初の1滴へ（ループ）
#   python3 tools/suikin.py stills ／ all → output/suikin1_ja.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import pleasant as P

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
NS, CYC, INTRO, OUTRO = 4, 12.0, 1.6, 3.6
# 12/12「落ちるタイミングに規則性もクソもないのに、一緒に落ちるのは何秒後って意味わからん」→ 12口（見分けられない周期）をやめ、
#   2・3・4・6秒ごとの4口に。口の上に「◯秒ごと」と書き、次に落ちるまでを細い輪で見せる。答えは最小公倍数の12秒
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PERI = [2.0, 3.0, 4.0, 6.0]; CNT = [CYC / p for p in PERI]
CHL = CYC / 8
# ---- 形（上から少しななめに見た丸い手水鉢）
CX, CY, RR, SQ = 540.0, 1000.0, 468.0, .72                      # 水面のまん中・半径・つぶれ
def proj(x, y): return CX + x, CY + y * SQ
SPOUT = []                                                       # 口の位置（水面の上の点）：まん中を囲む2重の輪
for i in range(NS): SPOUT.append((RR * (-.6 + .4 * i), RR * (.10 if i % 2 else -.10)))   # 横に4つ並べる（少しだけ前後にずらす）
VW = 210.0                                                       # 波紋の広がる速さ（px/秒、水面の座標）
LIFE = 2.6                                                       # 波紋が消えるまでの秒

def events():
    ev = [(.25, -1)]                                             # 最初の1滴（まん中）
    for i in range(NS):
        n = 0
        while True:
            t = INTRO + n * PERI[i]
            if t > INTRO + CYC + 1e-6: break
            ev.append((round(t, 5), i)); n += 1
    return sorted(ev)
EV = events()
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tone(i, t):
    tt = K.canon_tones(chord_at(t), 60, 100)
    return tt[0] if i < 0 else tt[[0, 2, 4, 1][i] % len(tt)]

COL = [(206, 224, 236), (220, 214, 238), (232, 216, 214), (214, 232, 222), (236, 228, 206), (210, 222, 240)]
def col(i): return COL[0] if i < 0 else COL[i % len(COL)]

def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b = np.zeros((H, W, 3), np.float32) + np.array([.055, .050, .048], np.float32)     # まわりは暗い石
    rng = np.random.default_rng(3); n = cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 2.2); b += cv2.resize(n, (W, H))[..., None] * .010
    ex, ey = (xx - CX) / RR, (yy - CY) / (RR * SQ); re = np.hypot(ex, ey)
    stone = (re >= 1.0) & (re < 1.16)                            # 石のふち
    tex = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.2) * .5 + cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32), (0, 0), 2), (W, H)) * .8   # 石のざらつき
    lit = np.clip(.62 - .38 * ey - .18 * ex, .25, 1.1)                              # 左上から光
    b[stone] = (np.array([.24, .23, .21], np.float32) * (lit[stone] * (1 + .10 * tex[stone]))[..., None])
    inner_edge = (re >= .985) & (re < 1.0); b[inner_edge] = np.array([.05, .06, .07], np.float32)
    water = re < .985                                            # 水面：暗い藍。奥が少し明るい（空の映りこみ）
    v = np.clip(-ey * .5 + .5, 0, 1); w_ = np.array([.030, .055, .080], np.float32) + np.array([.030, .045, .060], np.float32) * v[..., None] ** 1.6
    b[water] = w_[water]
    hl = np.exp(-(((xx - CX + 140) / 260) ** 2 + ((yy - CY + 150) / 60) ** 2)) * .05      # 水面の上の、ぼんやりした光の映りこみ
    b += (hl * water)[..., None] * np.array([.8, .9, 1.0], np.float32)
    sh = ((re >= 1.16) & (re < 1.32) & (ey > 0)).astype(np.float32); sh = cv2.GaussianBlur(sh, (0, 0), 18); b *= (1 - .45 * sh)[..., None]
    return np.clip(b, 0, 1)
BG = make_bg(); GL = T.glow(16)

def drop_xy(i):
    return proj(0, 0) if i < 0 else proj(*SPOUT[i])

def make_frame(fi):
    t = fi / FPS; buf = BG.copy()
    lay = np.zeros((H, W), np.float32); colay = np.zeros((H, W, 3), np.float32)
    for (te, i) in EV:
        e = t - te
        if e < -.45 or e > LIFE: continue
        x, y = drop_xy(i); c = np.asarray(col(i), np.float32) / 255
        if e < 0:                                                # 落ちてくる水滴：上から近づく（小さな光の点が、着く点に向かって明るくなる）
            u = 1 + e / .45; T.add_glow(buf, GL, x, y - 70 * (1 - u), col(i), .35 * u * u)
            cv2.circle(buf, (int(x), int(y - 70 * (1 - u))), 3, tuple(float(v) * (.6 + .4 * u) for v in c), -1, cv2.LINE_AA)
            continue
        if e < .18: T.add_glow(buf, GL, x, y, col(i), .55 * (1 - e / .18))   # 着いた瞬間に一瞬光る（音と合わせる）
        for k, lag in enumerate((0.0, .16, .32)):               # 波紋は3重。うしろの輪ほど薄い
            ek = e - lag
            if ek <= 0: continue
            r = VW * ek; amp = math.exp(-ek / 1.1) * (1 - ek / LIFE) * (.9, .55, .3)[k]
            if amp <= .01: continue
            cv2.ellipse(colay, (int(x * 8), int(y * 8)), (int(r * 8), int(r * SQ * 8)), 0, 0, 360, tuple(float(v) * amp for v in c), 1, cv2.LINE_AA, 3)
    water = BGW
    buf += (colay * .75 + cv2.GaussianBlur(colay, (0, 0), 1.4) * .5) * water[..., None]
    # 口（水面の上の小さな竹の先）：小さく、目立たない点
    for i in range(NS):
        x, y = drop_xy(i); cv2.circle(buf, (int(x), int(y - 70)), 5, (.30, .32, .30), -1, cv2.LINE_AA)
        if 0 <= t - INTRO <= CYC:                                  # 次に落ちるまで：口のまわりの細い輪が一周する
            u = ((t - INTRO) % PERI[i]) / PERI[i]; c = tuple(float(v) / 255 * .85 for v in col(i))
            cv2.ellipse(buf, (int(x * 8), int((y - 70) * 8)), (26 * 8, 26 * 8), -90, 0, 360 * u, c, 2, cv2.LINE_AA, 3)
    tl = t - INTRO
    def draw(d):
        INK = (240, 234, 224, 255); AC = (232, 214, 170, 255)
        T.fit_text(d, (W / 2, 190), "2・3・4・6秒ごとに落ちる水滴", 52, 940, INK)
        T.fit_text(d, (W / 2, 266), "全部同時に落ちるのは", 52, 940, INK)
        T.fit_text(d, (W / 2, 346), "何秒後？", 70, 940, AC)
        for i in range(NS):
            x, y = drop_xy(i); d.text((x, y - 128), f"{PERI[i]:.0f}秒ごと", font=T.fnt(36), fill=(214, 208, 196, 255), anchor="mm")
        sec = max(0.0, min(tl, CYC)); d.text((W / 2, 450), f"{sec:4.1f} 秒", font=T.fnt(46), fill=(214, 208, 196, 255), anchor="mm")
        cap, sub = None, None
        if CYC - .2 <= tl < CYC + OUTRO - .8: cap, sub = "答え：12秒", "2・3・4・6のどれでも割り切れる、いちばん小さい数（最小公倍数）"
        elif 5.9 <= tl < 7.6: cap = "6秒：3つそろう。4秒ごとの口だけ、ずれる"
        if cap:
            T.fit_text(d, (W / 2, 1530), cap, 56, 940, AC)
            if sub: T.fit_text(d, (W / 2, 1604), sub, 30, 940, (214, 206, 192, 255), bold=False)
        T.fit_text(d, (W / 2, 1772), "水琴窟（すいきんくつ）：地面に埋めたかめに、水滴が落ちて響く", 28, 940, (170, 164, 152, 255), bold=False)
    return T.to_frame(buf, draw, grain=fi)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
BGW = (np.hypot((_xx - CX) / RR, (_yy - CY) / (RR * SQ)) < .985).astype(np.float32)
BGW = cv2.GaussianBlur(BGW, (0, 0), 2)

def kin(m, sr=SR):
    """12/12「ぽちゃんが終わってる。インベーダーのビームみたい」→ 下がる音程の電子音をやめた。
    かめの中で鳴る「きん…」：基音＋少しずれた倍音（鐘のような比）が、ゆっくり消える。立ち上がりは 4ms でやわらかく"""
    f0 = 440 * 2 ** ((m - 69) / 12)
    n = int(3.2 * sr); tt = np.arange(n) / sr; y = np.zeros(n, np.float32)
    for r, a, tau in ((1, 1, .8), (2.01, .22, .45), (2.76, .16, .5), (5.40, .05, .25)):
        if f0 * r < 7000: y += (a * np.sin(2 * np.pi * f0 * r * tt + r) * np.exp(-tt / tau)).astype(np.float32)
    y *= np.minimum(1, tt / .004).astype(np.float32); return y
def jar(x, sr=SR):
    """かめの中の響き：短い反射（3〜7ms）を重ねたあと、長めの残響。高い所は少し丸める"""
    from scipy.signal import lfilter, butter, fftconvolve
    y = x.copy()
    for d, g in ((.0031, .42), (.0047, .36), (.0063, .30)):
        k = int(d * sr); a = np.zeros(k + 1); a[0], a[k] = 1, -g; y = y + .5 * lfilter([1], a, x, axis=0)
    rng = np.random.default_rng(3); L = int(2.6 * sr); ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / sr / .55)
    bl, al = butter(2, 3200 / (sr / 2)); ir = lfilter(bl, al, ir); ir /= np.sqrt((ir ** 2).sum())
    wet = np.stack([fftconvolve(y[:, c], ir if c == 0 else np.roll(ir, 97))[:len(y)] for c in range(2)], 1)
    out = y * .8 + wet * .35; bl, al = butter(2, 5200 / (sr / 2)); return lfilter(bl, al, out, axis=0).astype(np.float32)
def audio(path):
    import wave
    x = np.zeros((int((DUR + 3.5) * SR), 2), np.float32)
    for (t, i) in EV:
        m = tone(i, t)
        while m > 86: m -= 12                                    # 高すぎる音はきつくなるので、1オクターブ下げる
        same = sum(1 for (t2, _) in EV if abs(t2 - t) < 1e-3)
        y = kin(m) * (.5 / math.sqrt(same) / (1 if i < 0 else CNT[i] ** .35)); pan = .5 + (.0 if i < 0 else .36 * SPOUT[i][0] / RR)
        j = int(t * SR); k = min(len(x), j + len(y)); x[j:k, 0] += y[:k - j] * math.sqrt(1 - pan); x[j:k, 1] += y[:k - j] * math.sqrt(pan)   # よく落ちる口ほど小さく
    x = jar(x)
    # ループ：最後の響きを頭に重ねる（つなぎ目で音が切れないように）
    n = int(DUR * SR); tail = x[n:]; x = x[:n].copy(); x[:len(tail)] += tail
    x *= .34 / max(1e-6, np.abs(x).max())                      # 12/12「やかましい」→ さらに小さく（約 -20 LUFS）
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_suikin", exist_ok=True)
    print("長さ", round(DUR, 2), "滴", len(EV))
    if cmd == "audio": print(audio("build_suikin/a.wav")); sys.exit()
    if cmd == "stills": print(T.stills(NF, make_frame, "build_suikin/s", at=(.02, (INTRO + .6) / DUR, (INTRO + 5.3) / DUR, (INTRO + 9.2) / DUR, (INTRO + CYC + .5) / DUR, .98))); sys.exit()
    out = f"output/suikin1_{T.LANG}.mp4"; audio("build_suikin/a.wav"); T.encode(NF, make_frame, "build_suikin/a.wav", out); print(out)
