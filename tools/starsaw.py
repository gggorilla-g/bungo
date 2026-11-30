# starsaw.py — 角が当たるたびに2つに割れる星。いつ「のこぎり」になる？（縦のショート）
#   持ち主 12/1：CL_Animationz「When does a star become a saw?」（金色の厚みのある星が白い坂を転がり、角が地面に当たるたびに1つの角が2つに割れる。
#     7 → 47 の角、1秒に当たる回数が増えると、音のつぶが1つの音に溶ける）の録画 →「こういうテクスチャのある3dもいいかも」
#   まねたのは仕組みと見せ方（厚みのある金色の星、坂、角の数と1秒あたりの回数の表示、最後に音がつながる）。色・音・数字は自前
#   事実：1秒に 20 回くらいをこえると、くり返す音のつぶは、ばらばらではなく1つの音（音の高さ）に聞こえ始める
#   python3 tools/starsaw.py stills ／ all（LANG_OUT=en で英語）→ output/starsaw1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
DUR = 48.0; NF = int(DUR * FPS); N0, NCAP = 7, 160   # 持ち主 12/1「それぞれ50秒くらい」
R = 235.0; ALPHA = math.radians(21); U = np.array([math.cos(ALPHA), math.sin(ALPHA)]); NRM = np.array([math.sin(ALPHA), -math.cos(ALPHA)])
CXS, CYS = W * .5, 1000.0            # 星の中心は画面のここに固定（坂が流れる）
DEPTH = np.array([16.0, 22.0])        # 厚み（右下へ）
def rin(n): return 1 - 2.5 / n ** .95
def omega(t): return 2 * math.pi * (.09 + .00005 * t * t + .006 * max(0.0, t - 31) ** 2)   # 回る速さ（だんだん速く。終わりの方でぐっと速く）
def star(n, th):
    k = np.arange(2 * n); r = np.where(k % 2 == 0, R, R * rin(n)); a = th + k * math.pi / n
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)
ADOWN = math.atan2(-NRM[1], -NRM[0])   # 坂に向かって真下の向き

def simulate():
    """角の1つが坂に着いている（φ＝真下からのずれ、−π/n → +π/n）。+π/n まで回ると次の角が着く＝当たる → 当たった角が2つに割れる（n+1）"""
    dt = 1 / (FPS * 8); n = N0; phi = -math.pi / n; s = 0.0; ev = []; fr = []
    for k in range(int(DUR / dt) + 1):
        t = k * dt; w = omega(t); phi += w * dt; s += w * R * dt
        if phi >= math.pi / n:
            ev.append((t, n))
            if n < NCAP: n += 1
            phi = -math.pi / n
        th = ADOWN + phi
        if k % 8 == 0: fr.append((th, n, s, -float(np.min(star(n, th)[::2] @ NRM))))
    return fr, ev
FR, EV = simulate()
def rate_at(t):
    ts = [e[0] for e in EV if t - 1.0 < e[0] <= t]; return len(ts) / 1.0

# ---------- 絵 ----------
BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += (np.array([.06, .07, .10], np.float32) + (np.exp(-((xx - W / 2) ** 2 + (yy - 820) ** 2) / (2 * 620 ** 2)) * .16)[..., None] * np.array([.55, .48, .62], np.float32))
TS = 640; _r = np.hypot(*np.mgrid[-TS / 2:TS / 2, -TS / 2:TS / 2]).astype(np.float32)
_rng = np.random.default_rng(2)
TEX = (.9 + .012 * np.sin(_r / 2.3) + .01 * np.sin(_r / 9.0 + 1) - .07 * (np.abs(_r - 96) < 2) - .06 * (np.abs(_r - 152) < 1.6) - .05 * (np.abs(_r - 42) < 1.6)
       + cv2.GaussianBlur(_rng.normal(0, .025, (TS, TS)).astype(np.float32), (0, 0), 1.2))
GOLD = np.array([.86, .68, .38], np.float32); GOLD_S = np.array([.55, .40, .18], np.float32)

def make_frame(fi):
    t = fi / FPS; th, n, s, h = FR[min(fi, len(FR) - 1)]; buf = BG.copy()
    # 坂：星の下の接線。坂の線は、星の中心から h 下（NRM の逆向き）
    base = np.array([CXS, CYS]) - NRM * h
    p0, p1 = base - U * 1600, base + U * 1600; dn = -NRM * 330
    top = np.array([p0, p1, p1 + dn, p0 + dn], np.float32)
    cv2.fillConvexPoly(buf, (top * 16).round().astype(np.int32), (.84, .87, .88), cv2.LINE_AA, 4)
    face = np.array([p0 + dn, p1 + dn, p1 + dn + np.array([0, 120]), p0 + dn + np.array([0, 120])], np.float32)
    cv2.fillConvexPoly(buf, (face * 16).round().astype(np.int32), (.62, .66, .68), cv2.LINE_AA, 4)
    for k in range(-30, 31):   # 坂の目地（流れて、転がっているのがわかるように）
        q = base + U * (k * 140 - (s % 140)); cv2.line(buf, (int(q[0] * 16), int(q[1] * 16)), (int((q + dn * .985)[0] * 16), int((q + dn * .985)[1] * 16)), (.76, .79, .80), 2, cv2.LINE_AA, 4)
    cv2.line(buf, (int(p0[0] * 16), int(p0[1] * 16)), (int(p1[0] * 16), int(p1[1] * 16)), (.97, .98, .98), 4, cv2.LINE_AA, 4)
    # 影
    sh = np.zeros((H, W), np.float32); cv2.ellipse(sh, (int(base[0] + 30), int(base[1] + 6)), (int(R * .8), 26), math.degrees(ALPHA), 0, 360, 1, -1, cv2.LINE_AA)
    buf *= (1 - .35 * cv2.GaussianBlur(sh, (0, 0), 18))[..., None]
    # 星：厚み（右下へずらして重ねる）→ 表の面（金の地に、細い同心の筋）
    v = star(n, th) + (CXS, CYS)
    for k in range(14, 0, -1):
        off = DEPTH * k / 14; q = (v + off) * 16
        c = GOLD_S * (.75 + .25 * (1 - k / 14))
        cv2.fillPoly(buf, [q.round().astype(np.int32)], tuple(float(x) for x in c), cv2.LINE_AA, 4)
    # 側面のふちの明かり（光は左上から）：辺の向きで明るさ
    for a, b in zip(v, np.roll(v, -1, 0)):
        e = b - a; nn = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-9)
        lit = max(0, nn @ np.array([.6, .8]))
        if lit > .05:
            poly = np.array([a, b, b + DEPTH, a + DEPTH], np.float32) * 16
            cv2.fillConvexPoly(buf, poly.round().astype(np.int32), tuple(float(x) for x in GOLD_S * (1 + .9 * lit)), cv2.LINE_AA, 4)
    M = cv2.getRotationMatrix2D((TS / 2, TS / 2), -math.degrees(th), 1.0); M[:, 2] += (CXS - TS / 2, CYS - TS / 2)
    tex = cv2.warpAffine(TEX, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    mk = np.zeros((H, W), np.float32); cv2.fillPoly(mk, [(v * 16).round().astype(np.int32)], 1.0, cv2.LINE_AA, 4)
    shade = .92 + .16 * np.clip(((CYS - yy) * .6 + (CXS - xx) * .4) / R, -1, 1)
    facec = GOLD[None, None, :] * (tex * shade)[..., None]
    buf = buf * (1 - mk[..., None]) + facec * mk[..., None]
    for a, b in zip(v, np.roll(v, -1, 0)):   # 表の面のふち（明るい線）
        e = b - a; nn = np.array([-e[1], e[0]]) / (np.linalg.norm(e) + 1e-9); lit = max(0, nn @ np.array([-.6, -.8]))
        if lit > .2: cv2.line(buf, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)), tuple(float(x) for x in np.minimum(1, GOLD * (1.05 + .3 * lit))), 3, cv2.LINE_AA, 4)
    rt = rate_at(t)
    def draw(d):
        T.fit_text(d, (W / 2, 120), T.tr("当たるたびに、1つの角が2つに割れる", "Every hit splits one point in two"), 38, 960, (214, 216, 222, 255), bold=False)
        T.fit_text(d, (W / 2, 200), T.tr("星はいつ、のこぎりになる？", "When does a star become a saw?"), 64, 960, (246, 244, 238, 255))
        d.text((W / 2 - 10, 300), f"{n}", font=T.fnt(84), fill=(236, 196, 110, 255), anchor="rm")
        d.text((W / 2 + 6, 312), T.tr("個の角", "points") if n < 40 else T.tr("個の歯", "teeth"), font=T.fnt(40), fill=(236, 196, 110, 255), anchor="lm")
        T.fit_text(d, (W / 2, 420), T.tr(f"1秒に {rt:.0f} 回当たる", f"{rt:.0f} hits per second"), 50, 960, (240, 240, 236, 255))
        if rt >= 20: T.fit_text(d, (W / 2, 496), T.tr("音のつぶが、1つの音に聞こえはじめる", "The hits start to blur into one tone"), 42, 960, (236, 196, 110, 255))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .6, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def click():
    n = int(SR * .05); tt = np.arange(n) / SR; rng = np.random.default_rng(1)
    x = (np.sin(2 * np.pi * 1500 * tt) * .5 + np.sin(2 * np.pi * 2350 * tt) * .25) * np.exp(-tt / .006) + np.convolve(rng.normal(0, .3, n), np.ones(6) / 6, 'same') * np.exp(-tt / .0015)   # 高い音を控えめに
    return (x * np.minimum(1, tt / .0004)).astype(np.float32)
def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32); ck = click()
    for t, n in EV:   # 角が当たる音（金属の小さな打音）
        i = int(t * SR); k = min(len(ck), N_ - i)
        if k > 0: st[i:i + k] += ck[:k, None] * .55 * min(1.0, (12 / max(1.0, rate_at(t))) ** .5)   # 回数が多いほど1打は小さく（重なって大きくなりすぎないように）
    st = K.room(st, send=.08, rt=.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_starsaw", exist_ok=True)
    rs = [(round(e[0], 1), e[1]) for e in EV[::8]]; print("長さ", DUR, "当たった回数", len(EV), "最後の角", FR[-1][1], rs[:12], "最後の1秒", rate_at(DUR - .1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_starsaw/s", at=(.03, .2, .4, .6, .8, .96))); sys.exit()
    out = f"output/starsaw1_{T.LANG}.mp4"; audio("build_starsaw/a.wav"); T.encode(NF, make_frame, "build_starsaw/a.wav", out); print(out)
