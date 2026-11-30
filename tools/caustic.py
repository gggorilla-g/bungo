# caustic.py — 光を増やしていくと、鏡の中に曲線が浮かぶ（縦のショート）
#   持ち主 12/1：NeuralGlitch「How Light Creates Hidden Math Patterns」（平行な光の束を曲がった鏡に落とし、RAYS 10 → 100 → 500 と増やすと
#     反射した光の重なりが模様になる）の録画 →「こういう反射した造形自体がおもろい系もあるかも」
#   まねたのは仕組みだけ（上からまっすぐ落ちる光、鏡で反射、本数を増やすと重なりが曲線＝集光模様（コースティック）になる）。鏡の形・色・音・話は自前
#   話（事実）：
#     1) 丸い鏡に光 12 本 → 2) 120 本 → 3) 1200 本：重なりが曲線になる＝ネフロイド。コーヒーカップの底に見える光の曲線と同じ形
#     4) 鏡を放物線にすると、どの光も同じ道のりで焦点に着く → 全部が同時に1点に集まる
#   音：鏡に当たる順に、和音の音（中央が低く、はしほど高い）。幕ごとに D → Bm → G → A、焦点に集まる瞬間に D の和音
#   python3 tools/caustic.py stills ／ all（LANG_OUT=en で英語）→ output/caustic1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CX, R = W / 2, 400.0; YC = 980.0                     # 丸い鏡の中心と半径（下半分が鏡）
YTOP = 420.0; V = 820.0                              # 光が出る高さ、進む速さ（px／秒）
PB = YC + R; PF = R * R / (4 * (PB - YC))          # 放物線：いちばん下の高さと焦点距離
STAGES = [   # (形, 本数, 始まり, 長さ, 和音の番号)
    ("circle", 12, .6, 5.6, 0), ("circle", 120, 6.2, 5.4, 2), ("circle", 1200, 11.6, 6.8, 4), ("parab", 1200, 18.4, 6.4, 7)]
DUR = STAGES[-1][2] + STAGES[-1][3] + 1.4; NF = int(DUR * FPS)

A_P = (PB - YC) / (R * R)   # 放物線の鏡：いちばん下が PB、はし（u=±R）で丸い鏡と同じ高さ YC。y = PB − A_P·u²（焦点距離 PF = 1/(4·A_P)）
def mirror_y(kind, x):
    u = x - CX
    if kind == "circle": return YC + np.sqrt(np.maximum(R * R - u * u, 0))
    return PB - A_P * u * u
def slope(kind, x):
    u = x - CX
    if kind == "circle": return -u / np.sqrt(np.maximum(R * R - u * u, 1e-6))
    return -2 * A_P * u
def trace(kind, x0):
    """上から落ちる光の道（折れ線）。鏡で最大3回反射。外に出たら終わり"""
    pts = [(x0, YTOP)]; x, y, dx, dy = x0, YTOP, 0.0, 1.0; L = 0.0; hits = []
    for _ in range(4):
        # 次に鏡に当たる所を、少しずつ進めてさがす
        step = 1.0; px, py = x, y; found = False
        for k in range(4000):
            nx, ny = px + dx * step, py + dy * step
            if abs(nx - CX) >= R - .5 or ny < YTOP - 60: px, py = nx, ny; break
            if ny >= mirror_y(kind, nx) and k > 2:
                lo, hi = 0.0, step   # 二分法で当たる点
                for _ in range(20):
                    m = (lo + hi) / 2
                    if py + dy * m >= mirror_y(kind, px + dx * m): hi = m
                    else: lo = m
                px, py = px + dx * lo, py + dy * lo; found = True; break
            px, py = nx, ny
        L += math.hypot(px - x, py - y); pts.append((px, py)); x, y = px, py
        if not found: break
        hits.append((L, x))
        if kind == "parab" and len(hits) >= 2: break   # 放物線：焦点を通って向かいの鏡に当たったら終わり（また真上に戻って入る光と重なるので）
        s_ = float(slope(kind, x)); n = np.array([-s_, 1.0]); n /= np.linalg.norm(n); d = np.array([dx, dy]); r = d - 2 * (d @ n) * n; dx, dy = r
        if L > 2600: break
    return np.array(pts), hits

def ray_color(f):   # 左 → 右：くすんだ青 → ばら色 → こはく
    a, b, c = np.array([.36, .52, .82]), np.array([.86, .42, .56]), np.array([.94, .66, .36])
    return a + (b - a) * min(1, f * 2) if f < .5 else b + (c - b) * (f * 2 - 1)
def build(kind, n):
    xs = CX + (np.arange(n) + .5) / n * 2 * (R - 8) - (R - 8)
    X, Y, S, C, HIT = [], [], [], [], []
    for i, x0 in enumerate(xs):
        pl, hits = trace(kind, x0); seg = np.diff(pl, axis=0); ln = np.linalg.norm(seg, axis=1); cum = np.concatenate([[0], np.cumsum(ln)])
        ss = np.arange(0, cum[-1], 1.0); X.append(np.interp(ss, cum, pl[:, 0])); Y.append(np.interp(ss, cum, pl[:, 1])); S.append(ss)
        C.append(np.repeat(ray_color(i / max(1, n - 1))[None], len(ss), 0)); HIT += [(L / V, hx) for L, hx in hits[:1]]
    return np.concatenate(X), np.concatenate(Y), np.concatenate(S), np.concatenate(C).astype(np.float32), HIT, xs
DATA = [build(k, n) for k, n, *_ in STAGES]
WGT = {12: .9, 120: .42, 1200: .1}

BG = np.zeros((H, W, 3), np.float32) + np.array([.04, .038, .05], np.float32)
def mirror_layer(kind):
    lay = np.zeros((H, W, 3), np.float32); xs = np.linspace(CX - R + 1, CX + R - 1, 400)
    pts = np.stack([xs, mirror_y(kind, xs)], 1); cv2.polylines(lay, [(pts * 16).round().astype(np.int32)], False, (.86, .84, .80), 5, cv2.LINE_AA, 4); return lay
MIR = {k: mirror_layer(k) for k in ("circle", "parab")}

def stage_at(t):
    for i, (k, n, t0, ln, _) in enumerate(STAGES):
        if t < t0 + ln or i == len(STAGES) - 1: return i
def make_frame(fi):
    t = fi / FPS; i = stage_at(t); kind, n, t0, ln, _ = STAGES[i]; X, Y, S, C, HIT, xs = DATA[i]
    buf = BG.copy(); s = max(0.0, (t - t0) * V)
    fade = 1 - T.sstep(t0 + ln - .45, t0 + ln, t) if i < len(STAGES) - 1 else 1 - T.sstep(DUR - 1.0, DUR, t)
    m = S <= s; xi = np.clip(X[m].astype(np.int32), 0, W - 1); yi = np.clip(Y[m].astype(np.int32), 0, H - 1); idx = yi * W + xi
    # 光の粒が道を流れ続ける（描き終わったあとも止まって見えないように）：先頭からうしろへ、900px ごとに明るい帯
    ph_ = (s - S[m]) % 900; wt = 1 + .5 * np.exp(-((ph_ - 130) / 75) ** 2) * (S[m] < s - 60)
    acc = np.stack([np.bincount(idx, weights=C[m, c] * wt, minlength=W * H) for c in range(3)], 1).reshape(H, W, 3).astype(np.float32) * WGT[n]
    acc = cv2.GaussianBlur(acc, (0, 0), .7) * 1.6; lit = 1 - np.exp(-acc)
    buf = 1 - (1 - buf) * (1 - lit * fade); buf = 1 - (1 - buf) * (1 - MIR[kind] * min(1, (t - t0 + .3) / .3))
    if kind == "parab":   # 焦点に集まる瞬間の光
        tf = t0 + FOCT / V; e = t - tf
        if e > -0.05: T.add_glow(buf, T.glow(30), CX, PB - PF, (255, 236, 200), .9 * math.exp(-max(0, e) / .6) * fade)
    tc = t - t0
    def draw(d):
        T.fit_text(d, (W / 2, 160), T.tr("光をふやしていくと、鏡の中に…", "Add more light rays, and inside the mirror..."), 60, 960, (240, 236, 230, 255))
        T.fit_text(d, (W / 2, 250), T.tr(f"光の数：{n}", f"Rays: {n}"), 70, 960, (255, 214, 150, 255))
        cap = None
        if i == 0: cap = T.tr("まっすぐ落ちる光を、丸い鏡で反射させる", "Straight rays bounce off a round mirror")
        elif i == 1: cap = T.tr("10倍にすると", "Ten times more")
        elif i == 2: cap = T.tr("重なった光が、曲線になる（ネフロイド）", "The overlaps draw a curve: a nephroid") if tc > 1.6 else T.tr("さらに10倍", "Ten times more again")
        else: cap = T.tr("鏡を放物線にすると、全部が1点に集まる", "Make it a parabola: every ray meets at one point") if tc > 1.0 else T.tr("鏡の形を変えると？", "Change the mirror's shape?")
        if cap: T.fit_text(d, (W / 2, 1560), cap, 54, 900, (246, 244, 238, int(255 * fade)))
        if i == 2 and tc > 3.4: T.fit_text(d, (W / 2, 1640), T.tr("コーヒーカップの底に見える光の形と同じ", "The same shape you see in a coffee cup"), 40, 900, (200, 196, 190, int(255 * fade)), bold=False)
        if i == 3 and tc > 2.4: T.fit_text(d, (W / 2, 1640), T.tr("どの光も、焦点までの道のりが同じだから", "Every ray travels the same distance to the focus"), 40, 900, (200, 196, 190, int(255 * fade)), bold=False)
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)
FOCT = (PB - PF - YTOP) + 2 * PF   # 放物線：出てから焦点に着くまでの道のり（どの光も同じ）＝ 焦点の高さまで落ちる分 ＋ 2×焦点距離

def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    for si, (kind, n, t0, ln, ci) in enumerate(STAGES):
        HIT = DATA[si][4]; tones = K.canon_tones(ci, 62, 88); BIN = .085
        hb = {}
        for th, hx in HIT: hb.setdefault(int(th / BIN), []).append(hx)
        for b, hx in sorted(hb.items()):
            u = np.mean([abs(x - CX) for x in hx]) / R; m = tones[int(min(.999, u) * len(tones))]
            pan = .5 + .4 * (np.mean(hx) - CX) / R
            put(K.bell(m, .8), t0 + b * BIN, min(.7, .25 + .05 * len(hx) ** .5), pan)
        put(K.note(K.CANON[ci][0] + 12, .8), t0 + .05, .7, .5)
        if kind == "parab":
            tf = t0 + FOCT / V
            for k, mm in enumerate((50, 62, 66, 69, 74, 78)): put(K.bell(mm, 1.0), tf + .03 * k, .55, .2 + .12 * k)
            put(K.note(38 + 12, 1.0), tf, .9, .5)
    st = K.room(st, send=.2, rt=1.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_caustic", exist_ok=True)
    print("長さ", round(DUR, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_caustic/s", at=(.12, .38, .55, .7, .8, .9))); sys.exit()
    out = f"output/caustic1_{T.LANG}.mp4"; audio("build_caustic/a.wav"); T.encode(NF, make_frame, "build_caustic/a.wav", out); print(out)
