# caustic.py — 光を増やしていくと、鏡の中に曲線が浮かぶ（縦のショート）
#   持ち主 12/1：NeuralGlitch「How Light Creates Hidden Math Patterns」（平行な光の束を曲がった鏡に落とし、RAYS 10 → 100 → 500 と増やすと
#     反射した光の重なりが模様になる）の録画 →「こういう反射した造形自体がおもろい系もあるかも」
#   まねたのは仕組みだけ（上からまっすぐ落ちる光、鏡で反射、本数を増やすと重なりが曲線＝集光模様（コースティック）になる）。鏡の形・色・音・話は自前
#   話（事実）：
#     1) 丸い鏡に光 12 本 → 2) 120 本 → 3) 1200 本：重なりが曲線になる＝ネフロイド。コーヒーカップの底に見える光の曲線と同じ形
#     4) 光源を丸い鏡の縁に置くと、重なりはハート形＝カージオイド
#     5) 鏡を放物線にすると、どの光も同じ道のりで焦点に着く → 全部が同時に1点に集まる
#     6) 逆に、焦点から光を出すと、反射した光は全部まっすぐ平行になる（懐中電灯の鏡と同じ）
#     7) なだらかな谷の形（はしは平ら、まん中がくぼむ）の鏡に 500 本 → とがった模様が重なる（持ち主 12/1、engineerknow の画面を見せて「たす」）
#   持ち主 12/1「それぞれ50秒くらいあっていいのでは、なんかもっと見たいタイミングで終わる」→ 幕を 4 → 7 に、光をゆっくり
#   音：鏡に当たる順に、和音の音（中央が低く、はしほど高い）。幕ごとに D → Bm → G → A、焦点に集まる瞬間に D の和音
#   python3 tools/caustic.py stills ／ all（LANG_OUT=en で英語）→ output/caustic1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CX, R = W / 2, 400.0; YC = 980.0                     # 丸い鏡の中心と半径（下半分が鏡）
YTOP = 420.0; V = 600.0                              # 光が出る高さ、進む速さ（px／秒）
PB = YC + R; PF = R * R / (4 * (PB - YC))          # 放物線：いちばん下の高さと焦点距離
_ST = [("circle", 12, "down", 7.0, 0), ("circle", 120, "down", 7.0, 2), ("circle", 1200, "down", 9.0, 4), ("full", 1200, "rim", 9.0, 5),
       ("parab", 1200, "down", 9.0, 7), ("parab", 1200, "focus", 8.6, 0), ("valley", 500, "down", 9.0, 3)]   # (鏡の形, 本数, 光の出かた, 長さ, 和音の番号)
STAGES = []; _t = .6
for k_, n_, src_, ln_, ci_ in _ST: STAGES.append((k_, n_, _t, ln_, ci_, src_)); _t += ln_
DUR = STAGES[-1][2] + STAGES[-1][3] + 1.4; NF = int(DUR * FPS)

A_P = (PB - YC) / (R * R)   # 放物線の鏡：いちばん下が PB、はし（u=±R）で丸い鏡と同じ高さ YC。y = PB − A_P·u²（焦点距離 PF = 1/(4·A_P)）
VD = 520.0   # 谷の深さ：はし（u=±R）が YC+R−VD、まん中が YC+R
def mirror_y(kind, x):
    u = x - CX
    if kind in ("circle", "full"): return YC + np.sqrt(np.maximum(R * R - u * u, 0))
    if kind == "valley": return YC + R - VD * (1 - np.cos(np.pi * np.clip(u / R, -1, 1))) / 2
    return PB - A_P * u * u
def slope(kind, x):
    u = x - CX
    if kind == "circle": return -u / np.sqrt(np.maximum(R * R - u * u, 1e-6))
    if kind == "valley": return -VD * np.pi / (2 * R) * np.sin(np.pi * np.clip(u / R, -1, 1))
    return -2 * A_P * u
def is_hit(kind, x, y):
    if kind == "full": return (x - CX) ** 2 + (y - YC) ** 2 >= R * R
    return y >= mirror_y(kind, x)
def normal(kind, x, y):
    if kind == "full": n = np.array([x - CX, y - YC])
    else: n = np.array([-float(slope(kind, x)), 1.0])
    return n / np.linalg.norm(n)
def trace(kind, p0, d0, maxhit=3):
    """光の道（折れ線）。鏡で最大 maxhit 回反射。外に出たら終わり"""
    pts = [tuple(p0)]; x, y = p0; dx, dy = d0; L = 0.0; hits = []
    for _ in range(maxhit + 1):
        step = 1.0; px, py = x, y; found = False
        for k in range(4000):
            nx, ny = px + dx * step, py + dy * step
            if kind != "full" and (abs(nx - CX) >= R - .5 or ny < YTOP - 60): px, py = nx, ny; break
            if is_hit(kind, nx, ny) and k > 2:
                lo, hi = 0.0, step   # 二分法で当たる点
                for _ in range(20):
                    m = (lo + hi) / 2
                    if is_hit(kind, px + dx * m, py + dy * m): hi = m
                    else: lo = m
                px, py = px + dx * lo, py + dy * lo; found = True; break
            px, py = nx, ny
        L += math.hypot(px - x, py - y); pts.append((px, py)); x, y = px, py
        if not found or len(hits) >= maxhit: break
        hits.append((L, x))
        n = normal(kind, x, y); d = np.array([dx, dy]); r = d - 2 * (d @ n) * n; dx, dy = r
        if len(hits) >= maxhit: break
        if L > 2600: break
    if kind == "parab" and len(hits) == 1 and maxhit == 1:   # 焦点から：反射したあと上へ、光が出る高さまで
        pts.append((x + dx * (y - YTOP) / max(.2, -dy), YTOP))
    return np.array(pts), hits

def ray_color(f):   # 左 → 右：くすんだ青 → ばら色 → こはく
    a, b, c = np.array([.36, .52, .82]), np.array([.86, .42, .56]), np.array([.94, .66, .36])
    return a + (b - a) * min(1, f * 2) if f < .5 else b + (c - b) * (f * 2 - 1)
def build(kind, n, src):
    X, Y, S, C, HIT = [], [], [], [], []
    if src == "down":
        xs = CX + (np.arange(n) + .5) / n * 2 * (R - 8) - (R - 8); rays = [((x0, YTOP), (0.0, 1.0), 2 if kind == "parab" else 3) for x0 in xs]
    elif src == "rim":   # 丸い鏡のいちばん下の縁から、上の半分の向きへ
        p0 = (CX, YC + R - 1.5); an = np.linspace(math.radians(4), math.radians(176), n); rays = [(p0, (math.cos(a), -math.sin(a)), 2) for a in an]
    else:                # 放物線の焦点から、下の向き（鏡に当たる範囲）へ
        p0 = (CX, PB - PF); amax = math.pi - math.atan2(R, (PB - PF) - YC) - .02   # 放物線のはし（±R, YC）の向きまで
        an = np.linspace(-amax, amax, n); rays = [(p0, (math.sin(a), math.cos(a)), 1) for a in an]
    for i, (p0, d0, mh) in enumerate(rays):
        pl, hits = trace(kind, p0, d0, mh); seg = np.diff(pl, axis=0); ln = np.linalg.norm(seg, axis=1); cum = np.concatenate([[0], np.cumsum(ln)])
        ss = np.arange(0, cum[-1], 1.0); X.append(np.interp(ss, cum, pl[:, 0]).astype(np.float32)); Y.append(np.interp(ss, cum, pl[:, 1]).astype(np.float32)); S.append(ss.astype(np.float32))
        C.append(np.full(len(ss), i, np.uint16)); HIT += [(L / V, hx) for L, hx in hits[:1]]
    pal = np.array([ray_color(i / max(1, n - 1)) for i in range(n)], np.float32)   # 光ごとの色（点ごとには持たない：メモリ節約）
    return np.concatenate(X), np.concatenate(Y), np.concatenate(S), np.concatenate(C), HIT, pal
DATA = [build(k, n, src) for k, n, t0, ln, ci, src in STAGES]
WGT = {12: .9, 120: .42, 500: .2, 1200: .1}

BG = np.zeros((H, W, 3), np.float32) + np.array([.04, .038, .05], np.float32)
def mirror_layer(kind):
    lay = np.zeros((H, W, 3), np.float32)
    if kind == "full": cv2.circle(lay, (int(CX * 16), int(YC * 16)), int(R * 16), (.86, .84, .80), 5, cv2.LINE_AA, 4); return lay
    xs = np.linspace(CX - R + 1, CX + R - 1, 400)
    pts = np.stack([xs, mirror_y(kind, xs)], 1); cv2.polylines(lay, [(pts * 16).round().astype(np.int32)], False, (.86, .84, .80), 5, cv2.LINE_AA, 4); return lay
MIR = {k: mirror_layer(k) for k in ("circle", "parab", "full", "valley")}

def stage_at(t):
    for i, (k, n, t0, ln, _, _s) in enumerate(STAGES):
        if t < t0 + ln or i == len(STAGES) - 1: return i
def make_frame(fi):
    t = fi / FPS; i = stage_at(t); kind, n, t0, ln, _, src = STAGES[i]; X, Y, S, C, HIT, PAL = DATA[i]
    buf = BG.copy(); s = max(0.0, (t - t0) * V)
    fade = 1 - T.sstep(t0 + ln - .45, t0 + ln, t) if i < len(STAGES) - 1 else 1 - T.sstep(DUR - 1.0, DUR, t)
    m = S <= s; xi = np.clip(X[m].astype(np.int32), 0, W - 1); yi = np.clip(Y[m].astype(np.int32), 0, H - 1); idx = yi * W + xi
    # 光の粒が道を流れ続ける（描き終わったあとも止まって見えないように）：先頭からうしろへ、900px ごとに明るい帯
    ph_ = (s - S[m]) % 900; wt = 1 + .5 * np.exp(-((ph_ - 130) / 75) ** 2) * (S[m] < s - 60)
    cm = PAL[C[m]]; acc = np.stack([np.bincount(idx, weights=cm[:, c] * wt, minlength=W * H) for c in range(3)], 1).reshape(H, W, 3).astype(np.float32) * WGT[n]
    acc = cv2.GaussianBlur(acc, (0, 0), .7) * 1.6; lit = 1 - np.exp(-acc)
    buf = 1 - (1 - buf) * (1 - lit * fade); buf = 1 - (1 - buf) * (1 - MIR[kind] * min(1, (t - t0 + .3) / .3))
    if src == "rim" or src == "focus":   # 光源
        T.add_glow(buf, T.glow(20), CX, (YC + R - 2) if src == "rim" else PB - PF, (255, 236, 200), .7 * fade)
    if kind == "parab" and src == "down":   # 焦点に集まる瞬間の光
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
        elif i == 3: cap = T.tr("光を、鏡の縁から出すと", "Shine from the edge of the mirror") if tc < 2.6 else T.tr("ハート形が浮かぶ（カージオイド）", "A heart appears: a cardioid")
        elif i == 4: cap = T.tr("鏡を放物線にすると、全部が1点に集まる", "Make it a parabola: every ray meets at one point") if tc > 1.0 else T.tr("鏡の形を変えると？", "Change the mirror's shape?")
        elif i == 5: cap = T.tr("逆に、その1点から光を出すと", "Now shine from that point instead") if tc < 2.4 else T.tr("全部が、まっすぐ平行に", "Every ray comes out parallel")
        else: cap = T.tr("最後は、なだらかな谷の形", "Last: a gentle valley") if tc < 2.6 else T.tr("くぼみとふくらみで、光が何度も折れ重なる", "Hollows and bumps fold the light again and again")
        if cap: T.fit_text(d, (W / 2, 1560), cap, 54, 900, (246, 244, 238, int(255 * fade)))
        if i == 2 and tc > 3.4: T.fit_text(d, (W / 2, 1640), T.tr("コーヒーカップの底に見える光の形と同じ", "The same shape you see in a coffee cup"), 40, 900, (200, 196, 190, int(255 * fade)), bold=False)
        if i == 5 and tc > 3.6: T.fit_text(d, (W / 2, 1640), T.tr("懐中電灯の鏡と同じ形", "The same shape as a flashlight reflector"), 40, 900, (200, 196, 190, int(255 * fade)), bold=False)
        if i == 4 and tc > 2.4: T.fit_text(d, (W / 2, 1640), T.tr("どの光も、焦点までの道のりが同じだから", "Every ray travels the same distance to the focus"), 40, 900, (200, 196, 190, int(255 * fade)), bold=False)
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)
FOCT = (PB - PF - YTOP) + 2 * PF   # 放物線：出てから焦点に着くまでの道のり（どの光も同じ）＝ 焦点の高さまで落ちる分 ＋ 2×焦点距離

def audio(path):
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    def put(x, t, vel, pan):
        i = int(t * SR); k = min(len(x), N_ - i)
        if k > 0: st[i:i + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[i:i + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    for si, (kind, n, t0, ln, ci, src) in enumerate(STAGES):
        HIT = DATA[si][4]; tones = K.canon_tones(ci, 62, 88); BIN = .085
        hb = {}
        for th, hx in HIT: hb.setdefault(int(th / BIN), []).append(hx)
        for b, hx in sorted(hb.items()):
            u = np.mean([abs(x - CX) for x in hx]) / R; m = tones[int(min(.999, u) * len(tones))]
            pan = .5 + .4 * (np.mean(hx) - CX) / R
            put(K.bell(m, .8), t0 + b * BIN, min(.7, .25 + .05 * len(hx) ** .5), pan)
        put(K.note(K.CANON[ci][0] + 12, .8), t0 + .05, .7, .5)
        if kind == "parab" and src == "down":
            tf = t0 + FOCT / V
            for k, mm in enumerate((50, 62, 66, 69, 74, 78)): put(K.bell(mm, 1.0), tf + .03 * k, .55, .2 + .12 * k)
            put(K.note(38 + 12, 1.0), tf, .9, .5)
    # うしろに温かい持続音（幕ごとの和音）。光が鏡に当たらない間も音が途切れないように
    for si, (kind, n, t0, ln, ci, src) in enumerate(STAGES):
        pd = K.pad([tuple(m + 12 for m in K.CANON[ci])], ln, ln + .6, gain=.045); i0 = int(t0 * SR); kk = min(len(pd), N_ - i0)
        env = np.minimum(1, np.arange(kk) / (SR * .5)) * np.minimum(1, (kk - np.arange(kk)) / (SR * .6))
        st[i0:i0 + kk, 0] += pd[:kk] * env; st[i0:i0 + kk, 1] += pd[:kk] * env
    st = K.room(st, send=.2, rt=1.6)
    tt = np.arange(N_) / SR; st *= np.minimum(1, (DUR - tt) / .8).clip(0, 1)[:, None]
    st = st / (np.sqrt((st ** 2).mean()) + 1e-9) * .15; st = np.tanh(st * 1.1) / 1.1
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_caustic", exist_ok=True)
    print("長さ", round(DUR, 1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_caustic/s", at=(.1, .32, .45, .6, .78, .93))); sys.exit()
    out = f"output/caustic1_{T.LANG}.mp4"; audio("build_caustic/a.wav"); T.encode(NF, make_frame, "build_caustic/a.wav", out); print(out)
