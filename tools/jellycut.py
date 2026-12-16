# jellycut.py — 切るたびに絵のピクセルが増えて、はっきりしていくゼリー（英語チャンネル用。持ち主 12/16、@Chopmemes の動画を見せて
#   「英語版だけ作って、適当な画像で。切るごとにピクセル数が増えて絵が鮮明になるギミック。切ってぷるんとする感じも気持ちいい」）
#   参考はアニメのキャラ当て。うちは著作物・著名人を使わない → 絵は scikit-image 付属の猫の写真（chelsea、パブリックドメイン）
#   きまり：1かたまりのゼリー（色は絵ぜんたいの平均）から始める。包丁が1回切るたびに、かたまりが2つに分かれる。分かれたかたまりの色は、その場所の絵の平均の色
#     横切り・縦切りを交互に、はしから順に全部のかたまりを半分にしていく → 3×2, 6×4, 12×8, 24×16, 48×32。最後は 78回で 1536ピクセル
#   ぷるん：切った線の近くのかたまりほど大きく、上の面が切った向きにゆれて、すぐおさまる（減衰する振動。遠いほど小さく、少し遅れる）
#   音：切るたびに木のまな板の音が1つ（かたまりが小さくなるほど高い）。python3 tools/jellycut.py stills ／ all → output/jellycut1_en.mp4
import math, os, sys, wave
os.environ.setdefault("LANG_OUT", "en")
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NX, NY = 32, 48; SX = 380.0; KY = .80; X0, Y0, HZ = 160.0, 520.0, 34.0     # 板の上の位置（左上）と、ゼリーの厚み
def load():
    from skimage import data
    im = data.chelsea()[:, 130:330].astype(np.float32) / 255; im = cv2.resize(im, (NX * 8, NY * 8), interpolation=cv2.INTER_AREA)
    im = np.clip((im - .5) * 1.12 + .52, 0, 1); return im
IMG = load(); II = cv2.integral(IMG)                                           # 場所ごとの平均の色を速く出すための積分画像
def mean_col(u0, u1, v0, v1):
    a, b, c, d = int(round(u0 * NX * 8)), int(round(u1 * NX * 8)), int(round(v0 * NY * 8)), int(round(v1 * NY * 8)); n = max(1, (b - a) * (d - c))
    return (II[d, b] - II[c, b] - II[d, a] + II[c, a]) / n
def plan():
    """切る順番：（時刻, 向き, 位置）。向き 'y'＝横に切る（段がふえる）、'x'＝縦に切る（列がふえる）"""
    ev = []; t = 1.2; xs = [0.0, 1.0]; ys = [0.0, 1.0]; dts = [.95, .95, .72, .72, .46, .46, .26, .26, .135, .135]
    for p in range(10):
        ax = "y" if p % 2 == 0 else "x"; b = ys if ax == "y" else xs
        if p == 0: new = [1 / 3, 2 / 3]
        else: new = [(b[i] + b[i + 1]) / 2 for i in range(len(b) - 1)]
        for q in new: ev.append((t, ax, q, dts[p])); t += dts[p]
        b.extend(new); b.sort(); t += .25
    return ev, t
EV, TEND = plan(); HOLD = 2.6; DUR = TEND + HOLD; NF = int(DUR * FPS)
def grid(t):
    xs = [0.0, 1.0] + [q for (te, ax, q, dt) in EV if ax == "x" and te <= t]; ys = [0.0, 1.0] + [q for (te, ax, q, dt) in EV if ax == "y" and te <= t]; return sorted(xs), sorted(ys)
def P(u, v, z=0.0): return X0 + u * 2 * SX, Y0 + v * 3 * SX * KY - z
def make_board():
    b = C.BG.copy() * .8; wl = (np.array([.86, .73, .54], np.float32), np.array([.78, .63, .43], np.float32))
    bx0, by0 = 70, 430; bw, bh = 940, 1080; sh = np.zeros((H, W), np.float32); cv2.rectangle(sh, (bx0 + 8, by0 + 16), (bx0 + bw + 8, by0 + bh + 16), 1.0, -1); b *= (1 - .55 * cv2.GaussianBlur(sh, (0, 0), 20))[..., None]
    T.paste(b, C.board(bw, bh, 41, wl, vertical=True), bx0, by0); return b
BOARD = make_board()
def wobble(cx, cy, t):
    """かたまりの上の面のずれ（ピクセル）。最近の切りこみからの、減衰する振動の足し合わせ"""
    dx = np.zeros_like(cx); dy = np.zeros_like(cy)
    for (te, ax, q, dt) in EV:
        if te > t or t - te > 1.4: continue
        dist = np.abs((cx if ax == "x" else cy) - q) * (2 if ax == "x" else 3); sgn = np.sign((cx if ax == "x" else cy) - q); tau = t - te - dist * .10
        a = 13 * np.exp(-dist / .22) * np.where(tau > 0, np.exp(-tau / .28) * np.sin(2 * np.pi * 5.5 * tau), 0) * sgn
        if ax == "x": dx += a
        else: dy += a * KY
    return dx, dy
def make_frame(fi):
    t = fi / FPS; xs, ys = grid(t); buf = (BOARD * 255).astype(np.uint8)
    nx, ny = len(xs) - 1, len(ys) - 1; U0, U1 = np.array(xs[:-1]), np.array(xs[1:]); V0, V1 = np.array(ys[:-1]), np.array(ys[1:])
    gx = 0.0 if nx == 1 else min(2.2, 8 / nx + .9); gy = 0.0 if ny == 1 else min(2.2, 8 / ny + .9)                      # 切れめのすき間
    sh = np.zeros((H, W), np.uint8); a_, b_ = P(0, 0); c_, d_ = P(1, 1); cv2.rectangle(sh, (int(a_) + 6, int(b_) + 10), (int(c_) + 10, int(d_) + 12), 255, -1)
    shf = cv2.GaussianBlur(sh, (0, 0), 9).astype(np.float32) / 255; buf = (buf * (1 - .45 * shf[..., None])).astype(np.uint8)
    for j in range(ny):
        cyv = (V0[j] + V1[j]) / 2; cxv = (U0 + U1) / 2; dx, dy = wobble(cxv, np.full(nx, cyv), t)
        for i in range(nx):
            col = mean_col(U0[i], U1[i], V0[j], V1[j]); x0, y0 = P(U0[i], V0[j]); x1, y1 = P(U1[i], V1[j]); x0 += gx; x1 -= gx; y0 += gy; y1 -= gy
            top = np.array([[x0 + dx[i], y0 - HZ + dy[i]], [x1 + dx[i], y0 - HZ + dy[i]], [x1 + dx[i], y1 - HZ + dy[i]], [x0 + dx[i], y1 - HZ + dy[i]]])
            front = np.array([top[3], top[2], [x1, y1], [x0, y1]]); c8 = (np.clip(col, 0, 1) * 255)
            cv2.fillPoly(buf, [(front * 16).astype(np.int32)], tuple(float(v) for v in c8 * .58), cv2.LINE_AA, 4)
            cv2.fillPoly(buf, [(top * 16).astype(np.int32)], tuple(float(v) for v in c8), cv2.LINE_AA, 4)
            if x1 - x0 > 9 and y1 - y0 > 9:                                                                               # つや（上の面の左上に細い明るい線）
                hl = tuple(float(min(255, v * 1.0 + 46)) for v in c8); cv2.line(buf, (int((x0 + 4 + dx[i]) * 16), int((y0 - HZ + 4 + dy[i]) * 16)), (int((x0 + (x1 - x0) * .55 + dx[i]) * 16), int((y0 - HZ + 4 + dy[i]) * 16)), hl, 2, cv2.LINE_AA, 4)
    cur = [e for e in EV if e[0] - e[3] * .45 <= t < e[0] + e[3] * .45]                                                    # 包丁
    if cur:
        te, ax, q, dt = cur[-1]; ph = (t - te) / (dt * .45); z = 90 * min(1, abs(ph)) ** 1.5 + (0 if ph < 0 else 0)
        steel, edge, wood = (214, 216, 220), (246, 247, 250), (104, 72, 46)
        if ax == "x":
            xa, ya = P(q, -.06, HZ + z); xb, yb = P(q, 1.07, HZ + z); cv2.line(buf, (int(xa), int(ya)), (int(xb), int(yb)), steel, 7, cv2.LINE_AA); cv2.line(buf, (int(xa) - 2, int(ya)), (int(xb) - 2, int(yb)), edge, 2, cv2.LINE_AA)
            cv2.line(buf, (int(xb), int(yb)), (int(xb), int(yb) + 150), wood, 22, cv2.LINE_AA)
        else:
            xa, ya = P(-.05, q, HZ + z); xb, yb = P(1.05, q, HZ + z); bl = np.array([[xa, ya - 78], [xb, ya - 78], [xb, yb], [xa, ya]])
            cv2.fillPoly(buf, [(bl * 16).astype(np.int32)], steel, cv2.LINE_AA, 4); cv2.line(buf, (int(xa), int(ya)), (int(xb), int(yb)), edge, 3, cv2.LINE_AA)
            cv2.rectangle(buf, (int(xb), int(yb) - 62), (int(xb) + 110, int(yb) - 34), wood, -1, cv2.LINE_AA)
    cuts = sum(1 for e in EV if e[0] <= t); px = nx * ny; fb = buf.astype(np.float32) / 255
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 170), "WHAT'S HIDING IN THE JELLY?", 62, 840, (255, 214, 128, 255))
        if t < TEND + .3: T.fit_text(d, (W / 2, 254), "Every cut adds pixels", 50, 840, INK)
        else: T.fit_text(d, (W / 2, 254), "It's a cat.", 58, 840, (int(255), 226, 150, int(255 * min(1, (t - TEND - .3) / .3))))
        T.fit_text(d, (W / 2, 1590), f"{cuts} CUTS", 50, 840, (232, 224, 210, 255))
        T.fit_text(d, (W / 2, 1680), f"{px} PIXEL" + ("" if px == 1 else "S"), 78, 840, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1800), "Each piece shows the average color of its spot", 30, 840, (190, 178, 160, 255), bold=False)
    return T.to_frame(fb, draw, grain=fi)
F0 = None
def mk(fi):
    global F0
    t = fi / FPS; f = make_frame(fi)
    if t > DUR - .4:
        if F0 is None: F0 = make_frame(0)
        a = (t - (DUR - .4)) / .4; f = (f.astype(np.float32) * (1 - a) + F0.astype(np.float32) * a).astype(np.uint8)
    return f
def audio(path):
    a = T.Audio(DUR + 2, mat="wood", max_same=4, window=.012); scale = [50, 53, 55, 57, 60, 62, 65, 67, 69, 72]; n = {"x": 0, "y": 0}; p = -1; last = None
    for k, (te, ax, q, dt) in enumerate(EV):
        if (ax, dt) != last: p += 1; last = (ax, dt)
        a.note(te, scale[p], vel=.72 - .03 * p, pan=.5 if ax == "y" else .2 + .6 * q, mat="wood" if ax == "x" else "hollow")
    for m in (62, 69, 74): a.note(TEND + .3, m, vel=.6, pan=.5, mat="wood")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, DUR / 8, DUR + 2, .025)
    a.write(path, room=(.12, .9), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]; x *= .8 / max(.8, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_jellycut", exist_ok=True)
    print("切る回数", len(EV), "長さ", round(DUR, 2))
    if cmd == "stills": print(T.stills(NF, mk, "build_jellycut/s", at=(.5 / DUR, 3.25 / DUR, 7.5 / DUR, 12.3 / DUR, 17 / DUR, 20.5 / DUR, (TEND + 1) / DUR))); sys.exit()
    out = "output/jellycut1_en.mp4"; audio("build_jellycut/a.wav"); T.encode(NF, mk, "build_jellycut/a.wav", out); print(out)
