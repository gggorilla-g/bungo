# chaoslaser.py — 二重振り子のレーザーに当たるたび、玉が2つに増える（縦のショート）
#   持ち主 12/1：Mellometry「A Chaos Pendulum Laser Splits Every Ball」（円の中で二重振り子がゆれ、腕のレーザーに当たった玉が2つに分かれる。
#     数が 30 → 244 … と増えていく）の録画 →「この感じも結構そのままいってほしい。音はガラス系の若干ほんのちょっとエコーしてる感じのやつ」
#   まねたのは仕組みと見せ方（円の器、中心から下がる二重振り子＝カオス、腕がレーザー、当たった玉が分かれる、数の表示、淡い色の玉）。色・音・数字は自前
#   決まり：振り子は重力だけで動く（玉に押されない）。玉は重力・玉どうし・器・腕にぶつかる。腕に当たった玉は2つに分かれる（同じ玉は 0.6 秒に1回まで。レーザーなので玉は押さない）
#   音：分かれるたびにガラスの音（和音の音。高い所ほど高い）＋ ほんの少しのやまびこ（0.19 秒・弱く）
#   python3 tools/chaoslaser.py stills ／ all（LANG_OUT=en で英語）→ output/chaoslaser1_<ja|en>.mp4
import math, os, sys, wave, colorsys
import numpy as np, cv2
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CX, CY, RC = W / 2, 1000.0, 440.0; RB = 10.0; G = 1500.0
L1, L2 = 212.0, 210.0; GP = 9.81 * 100       # 振り子の腕の長さ（px）と、振り子にかかる重力
DUR = 53.0; NF = int(DUR * FPS); SUB = 4; NMAX = 1024; COOL = 2.6

def pend_deriv(s):
    a1, a2, w1, w2 = s; m1 = m2 = 1.0; d = a1 - a2
    den = 2 * m1 + m2 - m2 * math.cos(2 * d)
    dw1 = (-GP * (2 * m1 + m2) * math.sin(a1) - m2 * GP * math.sin(a1 - 2 * a2) - 2 * math.sin(d) * m2 * (w2 * w2 * L2 + w1 * w1 * L1 * math.cos(d))) / (L1 * den)
    dw2 = (2 * math.sin(d) * (w1 * w1 * L1 * (m1 + m2) + GP * (m1 + m2) * math.cos(a1) + w2 * w2 * L2 * m2 * math.cos(d))) / (L2 * den)
    return np.array([w1, w2, dw1, dw2])
def rk4(s, h):
    k1 = pend_deriv(s); k2 = pend_deriv(s + h / 2 * k1); k3 = pend_deriv(s + h / 2 * k2); k4 = pend_deriv(s + h * k3); return s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
def arm(s):   # 角度は真下が 0
    p0 = np.array([CX, CY]); p1 = p0 + L1 * np.array([math.sin(s[0]), math.cos(s[0])]); p2 = p1 + L2 * np.array([math.sin(s[1]), math.cos(s[1])]); return p0, p1, p2

def seg_push(P, a, b, rad):   # レーザーなので玉を押さない。重なったかどうかだけ
    ab = b - a; L2_ = ab @ ab; u = np.clip(((P - a) @ ab) / L2_, 0, 1); Q = a + u[:, None] * ab; dist = np.linalg.norm(P - Q, axis=1)
    return dist < rad

def simulate():
    rng = np.random.default_rng(4)
    n0 = 3; X = np.zeros((NMAX, 2)); Xp = np.zeros((NMAX, 2)); HUE = np.zeros(NMAX); LAST = np.full(NMAX, -9.0); BORN = np.zeros(NMAX)
    for i in range(n0):
        a = rng.uniform(-1.2, 1.2); r_ = RC * rng.uniform(.6, .9); X[i] = (CX + r_ * math.sin(a), CY + r_ * math.cos(a)); HUE[i] = i / n0
    Xp[:n0] = X[:n0]; n = n0
    s = np.array([1.86, 1.5, 0.0, 0.0]); dt = 1 / (FPS * SUB)
    frames = []; events = []
    for fi in range(NF):
        t = fi / FPS
        for _ in range(SUB):
            s = rk4(s, dt); p0, p1, p2 = arm(s)
            V = (X[:n] - Xp[:n]) * .985; Xp[:n] = X[:n]; X[:n] += V; X[:n, 1] += G * dt * dt
            for it in range(2):
                tr = cKDTree(X[:n]); pr = tr.query_pairs(2 * RB, output_type="ndarray")
                if len(pr):
                    d = X[pr[:, 1]] - X[pr[:, 0]]; dist = np.linalg.norm(d, axis=1) + 1e-9; corr = (2 * RB - dist) / dist * .5
                    np.add.at(X, pr[:, 0], -d * corr[:, None] * .6); np.add.at(X, pr[:, 1], d * corr[:, None] * .6)
                c = X[:n] - (CX, CY); dc = np.linalg.norm(c, axis=1); out = dc > RC - RB
                X[:n][out] = (np.array([CX, CY]) + c[out] / dc[out, None] * (RC - RB))
                h1 = seg_push(X[:n], p0, p1, RB + 3); h2 = seg_push(X[:n], p1, p2, RB + 3)
            hit = np.flatnonzero((h1 | h2) & (t - LAST[:n] > COOL) & (t - BORN[:n] > .25))
            for i in hit:
                if n >= NMAX: break
                ab = (p2 - p1) if h2[i] else (p1 - p0); nrm = np.array([-ab[1], ab[0]]) / (np.linalg.norm(ab) + 1e-9)
                X[n] = X[i] + nrm * RB * 1.05; Xp[n] = Xp[i] + nrm * RB * .2; X[i] -= nrm * RB * .3
                HUE[n] = (HUE[i] + rng.uniform(.015, .05)) % 1; LAST[i] = LAST[n] = t; BORN[n] = t; n += 1
                events.append((t, X[i, 0], X[i, 1]))
        frames.append((X[:n].astype(np.float32).copy(), HUE[:n].copy(), BORN[:n].copy(), np.array(arm(s)), n))
    return frames, events
CACHE = "build_chaoslaser/sim.npz"

def huecol(h):
    r, g, b = colorsys.hsv_to_rgb(h, .38, 1.0); return (int(r * 255), int(g * 255), int(b * 255))
SPR = [T.sprite(huecol(k / 36), int(RB)) for k in range(36)]
GL_A = T.glow(10); GL_B = T.glow(30)
BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += np.array([.035, .022, .05], np.float32) + (np.exp(-((xx - CX) ** 2 + (yy - CY) ** 2) / (2 * 520 ** 2)) * .05)[..., None] * np.array([.6, .4, .9], np.float32)
RING = np.zeros((H, W, 3), np.float32); cv2.circle(RING, (int(CX * 16), int(CY * 16)), int((RC + 3) * 16), (.62, .56, .86), 4, cv2.LINE_AA, 4)
RING = RING + cv2.GaussianBlur(RING, (0, 0), 10) * .8

def make_frame(fi):
    global FR
    t = fi / FPS; X, HU, BO, A_, n = FR[fi]; buf = BG.copy()
    buf = 1 - (1 - buf) * (1 - np.clip(RING, 0, 1))
    for (x, y), h, b in zip(X, HU, BO):
        e = t - b
        if e < .35 and b > 0: T.add_glow(buf, GL_A, x, y, (255, 240, 250), .5 * (1 - e / .35))
        T.blit(buf, SPR[int(h * 36) % 36], x, y)
    lay = np.zeros_like(buf); p0, p1, p2 = A_
    for a, b in ((p0, p1), (p1, p2)): cv2.line(lay, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)), (1.0, .42, .62), 5, cv2.LINE_AA, 4)
    for p in (p1, p2): cv2.circle(lay, (int(p[0] * 16), int(p[1] * 16)), 7 * 16, (1, .8, .88), -1, cv2.LINE_AA, 4)
    cv2.circle(lay, (int(p0[0] * 16), int(p0[1] * 16)), 14 * 16, (.95, .9, .95), 3, cv2.LINE_AA, 4)
    buf = 1 - (1 - buf) * (1 - np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 8) * 1.1 + cv2.GaussianBlur(lay, (0, 0), 24) * .5, 0, 1))
    def draw(d):
        d.text((W / 2, 175), T.tr("カオスなレーザー", "Chaos laser"), font=T.fnt(40, False), fill=(214, 206, 232, 255), anchor="mm")
        d.text((W / 2, 228), T.tr("当たるたびに、玉が2つに", "Every hit splits a ball in two"), font=T.fnt(40, False), fill=(214, 206, 232, 255), anchor="mm")
        d.text((W / 2, 335), f"{n}", font=T.fnt(120), fill=(250, 248, 255, 255), anchor="mm")
        d.text((W / 2, 425), T.tr("個", "balls"), font=T.fnt(36, False), fill=(190, 182, 210, 255), anchor="mm")
        if t > DUR - 3.5: T.fit_text(d, (W / 2, 1640), T.tr("振り子の動きは、二度と同じにならない", "The pendulum never moves the same way twice"), 46, 900, (236, 232, 244, int(255 * min(1, (t - DUR + 3.5) / .4))))
        elif t < 3.5: T.fit_text(d, (W / 2, 1640), T.tr("二重振り子は、少しの差で動きが大きく変わる", "A double pendulum: tiny changes, wild results"), 46, 900, (236, 232, 244, 255))
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .6, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def glass(m, dur=1.6):
    """ガラスの音：ほぼ純音（基音）＋ わずかに高めの倍音（2.76 倍・5.4 倍、すぐ消える）。立ち上がり 3ms"""
    f = 440 * 2 ** ((m - 69) / 12); n = int(SR * dur); tt = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt / (dur * .45)) + .35 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt / .18) + .12 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt / .06)
    x *= np.minimum(1, tt / .003); return x.astype(np.float32)
def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    CH = 3.25   # 和音を 3.25 秒ごとに（カノン進行）
    hb = {}
    for t, x, y in EV: hb.setdefault(int(t / .07), []).append((x, y))
    for b, pts in sorted(hb.items()):
        t = b * .07; ci = int(t // CH) % 8; tones = K.canon_tones(ci, 72, 96)
        y = np.mean([p[1] for p in pts]); u = 1 - (y - (CY - RC)) / (2 * RC); m = tones[int(min(.999, max(0, u)) * len(tones))]
        put(glass(m), t, min(.6, .22 + .05 * len(pts) ** .5), .5 + .4 * (np.mean([p[0] for p in pts]) - CX) / RC)
    for k in range(int(DUR / CH) + 1):   # 低い所に、和音の根音をガラスで小さく
        put(glass(K.CANON[k % 8][0] + 12, 3.0), k * CH, .3, .5)
    # ほんの少しのやまびこ（0.19 秒、弱く2回）＋ 小さな部屋
    dl = int(.19 * SR); ec = st.copy(); ec[dl:] += st[:-dl] * .22; ec[2 * dl:] += st[:-2 * dl] * .07
    ec[dl:, 0] += st[:-dl, 1] * .05; ec[dl:, 1] += st[:-dl, 0] * .05
    st = K.room(ec, send=.12, rt=1.1)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

os.makedirs("build_chaoslaser", exist_ok=True)
import pickle
PK = "build_chaoslaser/sim.pkl"
if os.path.exists(PK): FR, EV = pickle.load(open(PK, "rb"))
else: FR, EV = simulate(); pickle.dump((FR, EV), open(PK, "wb"))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    print("長さ", DUR, "玉", FR[0][4], "→", FR[-1][4], "分かれた回数", len(EV))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chaoslaser/s", at=(.05, .2, .4, .6, .8, .97))); sys.exit()
    out = f"output/chaoslaser1_{T.LANG}.mp4"; audio("build_chaoslaser/a.wav"); T.encode(NF, make_frame, "build_chaoslaser/a.wav", out); print(out)
