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
NX, NY = 32, 48; SX = 380.0; KY = .80; X0, Y0, HZ = 160.0, 540.0, 52.0     # 板の上の位置（左上）と、ゼリーの厚み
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
    ev = []; t = .8; xs = [0.0, 1.0]; ys = [0.0, 1.0]; dts = [.50, .50, .44, .44, .36, .36, .25, .25, .135, .135]   # 12/16 持ち主「序盤からリズム良く」：はじめから一定に近い速さで切る
    for p in range(10):
        ax = "y" if p % 2 == 0 else "x"; b = ys if ax == "y" else xs
        if p == 0: new = [1 / 3, 2 / 3]
        else: new = [(b[i] + b[i + 1]) / 2 for i in range(len(b) - 1)]
        for q in new: ev.append((t, ax, q, dts[p])); t += dts[p]
        b.extend(new); b.sort(); t += .18
    return ev, t
EV, TEND = plan(); HOLD = 2.6; BTIME = {(ax, round(q, 6)): te for (te, ax, q, dt) in EV}; DUR = TEND + HOLD; NF = int(DUR * FPS)
def grid(t):
    xs = [0.0, 1.0] + [q for (te, ax, q, dt) in EV if ax == "x" and te <= t]; ys = [0.0, 1.0] + [q for (te, ax, q, dt) in EV if ax == "y" and te <= t]; return sorted(xs), sorted(ys)
# ---- 立体の絵（持ち主 12/16：参考の「厚みのある、角の丸い、つやのあるかたまりを、ななめ上から見た絵」に「こんくらいのゼリーね」）----
#   世界：x 右（-1..1）、y 奥（-1.5..1.5）、z 上。カメラは手前の上から見下ろす（透視投影）。かたまりは上・手前・横の3面を、奥から順にぬる
CAM = np.array([0.0, -5.4, 6.2]); TGT = np.array([0.0, .05, 0.0]); FWD = (TGT - CAM) / np.linalg.norm(TGT - CAM); RGT = np.array([1.0, 0, 0]); UPV = np.cross(RGT, FWD); FOC = 2950.0; SCY = 1000.0
BT = {}
def proj(p):
    v = np.asarray(p, np.float64) - CAM; d = v @ FWD; return np.stack([W / 2 + FOC * (v @ RGT) / d, SCY - FOC * (v @ UPV) / d], -1)
THK = .42
def make_board():
    wl = (np.array([.86, .73, .54], np.float32), np.array([.78, .63, .43], np.float32)); tex = C.board(1400, 1800, 41, wl, vertical=True)[..., :3]
    src = np.float32([[0, 0], [1400, 0], [1400, 1800], [0, 1800]]); dst = np.float32(proj([[-2.6, 4.2, 0], [2.6, 4.2, 0], [2.6, -3.4, 0], [-2.6, -3.4, 0]]))
    b = cv2.warpPerspective(np.ascontiguousarray(tex), cv2.getPerspectiveTransform(src, dst), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; b = b * (.80 + .20 * yy); b[:400] *= np.linspace(.35, 1, 400, dtype=np.float32)[:, None, None]; b[1500:] *= np.linspace(1, .45, H - 1500, dtype=np.float32)[:, None, None]
    return b.astype(np.float32)
BOARD = make_board()
def wobble(cx, cy, t, size):
    """上の面のずれ（世界の長さ）。最近の切りこみからの、減衰する振動の足し合わせ。大きいかたまりほど大きく、ゆっくりゆれる"""
    dx = np.zeros_like(cx); dy = np.zeros_like(cy); amp = .035 + .075 * min(1.0, size / .7); frq = 3.4 + 2.6 * (1 - min(1.0, size / .7)); dec = .24 + .26 * min(1.0, size / .7)
    for (te, ax, q, dt) in EV:
        if te > t or t - te > 2.2: continue
        c = (cx if ax == "x" else cy); qq = (q * 2 - 1) if ax == "x" else (1.5 - q * 3); dist = np.abs(c - qq); sgn = np.sign(c - qq); tau = t - te - dist * .10
        a = amp * np.exp(-dist / .5) * np.where(tau > 0, np.exp(-tau / dec) * np.sin(2 * np.pi * frq * tau), 0) * sgn
        if ax == "x": dx += a
        else: dy += a
    return dx, dy
def rr3(x0, y0, x1, y1, z, r):
    r = max(0.0, min(r, (x1 - x0) / 2 * .98, (y1 - y0) / 2 * .98)); q = np.linspace(0, math.pi / 2, 5); pts = []
    for (cx_, cy_, a0) in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi), (x1 - r, y0 + r, 1.5 * math.pi)):
        pts += [(cx_ + r * math.cos(a0 + v), cy_ + r * math.sin(a0 + v), z) for v in q]
    return proj(pts)
def make_frame(fi):
    t = fi / FPS; xs, ys = grid(t); nx, ny = len(xs) - 1, len(ys) - 1
    XB = [u * 2 - 1 for u in xs]; YB = [1.5 - v * 3 for v in ys]                                  # 世界の境目（y は上の段が奥）
    size = min(2 / nx, 3 / ny); gap = 0.0 if nx * ny == 1 else min(.075, size * .13); rad = min(.07, size * .2); bev = min(.035, size * .12)
    col = np.zeros((H, W, 3), np.uint8); mk_ = np.zeros((H, W), np.uint8); spc = np.zeros((H, W), np.uint8); msh = np.zeros((H, W), np.uint8)
    F = lambda pts: [(np.asarray(pts) * 16).astype(np.int32)]
    gxb = [gap * T.sstep(0, .16, t - BTIME.get(("x", round(u, 6)), -9)) for u in xs]; gyb = [gap * T.sstep(0, .16, t - BTIME.get(("y", round(v, 6)), -9)) for v in ys]   # 境目ごとのすき間（切った瞬間から開く）
    cur = [e for e in EV if e[0] - max(.16, e[3] * .5) <= t < e[0] + max(.16, e[3] * .5)]
    def zscale(cxa, cy_):
        zs = np.ones_like(cxa)
        for (te, ax, q, dt) in EV:
            if te > t + .2 or t - te > 1.2: continue
            c = cxa if ax == "x" else np.full_like(cxa, cy_); qq = (q * 2 - 1) if ax == "x" else (1.5 - q * 3); dist = np.abs(c - qq); tau = t - te
            if tau < 0: zs -= .22 * T.sstep(-.12, 0, tau) * np.exp(-dist / max(.08, size * .6))                       # 刃が入る直前：切る線の近くが少し沈む
            else: zs += .13 * math.exp(-tau / .22) * math.sin(2 * math.pi * 5.2 * tau + math.pi) * np.exp(-dist / max(.12, size)) * 1.0   # 切れたあと：上下にぷるん
        return zs
    order = sorted(range(nx), key=lambda i: -abs((XB[i] + XB[i + 1]) / 2))                        # 外側の列から先に（内側が上に重なる）
    for j in range(ny):
        y1, y0 = YB[j] - gyb[j], YB[j + 1] + gyb[j + 1]; cxv = np.array([(XB[i] + XB[i + 1]) / 2 for i in range(nx)]); dxa, dya = wobble(cxv, np.full(nx, (y0 + y1) / 2), t, size); zsa = zscale(cxv, (y0 + y1) / 2)
        for i in order:
            x0, x1 = XB[i] + gxb[i], XB[i + 1] - gxb[i + 1]; c = np.clip(mean_col(xs[i], xs[i + 1], ys[j], ys[j + 1]), 0, 1); g = c.mean(); c = np.clip((c - g) * 1.22 + g, 0, 1) * 255
            ox, oy = float(dxa[i]), float(dya[i]); z = THK * float(zsa[i]); cc = lambda k, add=0: tuple(float(min(255, v * k + add)) for v in c)
            cv2.fillPoly(msh, F(proj([[x0 + .05, y0 - .10, 0], [x1 + .09, y0 - .10, 0], [x1 + .09, y1 - .03, 0], [x0 + .05, y1 - .03, 0]])), 255, cv2.LINE_AA, 4)
            if x0 > .02: cv2.fillPoly(col, F(proj([[x0, y0, 0], [x0, y1, 0], [x0 + ox, y1 + oy, z], [x0 + ox, y0 + oy, z]])), cc(.50), cv2.LINE_AA, 4)      # 左の横の面
            if x1 < -.02: cv2.fillPoly(col, F(proj([[x1, y0, 0], [x1, y1, 0], [x1 + ox, y1 + oy, z], [x1 + ox, y0 + oy, z]])), cc(.58), cv2.LINE_AA, 4)    # 右の横の面
            fr = proj([[x0, y0, 0], [x1, y0, 0], [x1 + ox, y0 + oy, z], [x0 + ox, y0 + oy, z]]); cv2.fillPoly(col, F(fr), cc(.70), cv2.LINE_AA, 4)          # 手前の面
            hi = proj([[x0 + ox, y0 + oy, z], [x1 + ox, y0 + oy, z], [x1 + ox * .8, y0 + oy * .8, z * .80], [x0 + ox * .8, y0 + oy * .8, z * .80]]); cv2.fillPoly(col, F(hi), cc(.86, 8), cv2.LINE_AA, 4)   # 手前の面の上のふち（明るい帯）
            cv2.fillPoly(col, F(rr3(x0 + ox, y0 + oy, x1 + ox, y1 + oy, z, rad)), cc(1.06, 16), cv2.LINE_AA, 4)                                          # 上の面のふち（面取り）
            cv2.fillPoly(col, F(rr3(x0 + ox + bev, y0 + oy + bev, x1 + ox - bev, y1 + oy - bev, z, rad * .7)), cc(.97), cv2.LINE_AA, 4)                  # 上の面
            w_, h_ = x1 - x0, y1 - y0
            if size > .05:                                                                         # つや（奥の左に、ななめの光）
                e = [(x0 + ox + w_ * (.30 + .20 * math.cos(a)), y1 + oy - h_ * (.20 + .055 * math.sin(a)) + .25 * w_ * .2 * math.cos(a), z) for a in np.linspace(0, 2 * math.pi, 14)]
                cv2.fillPoly(spc, F(proj(e)), 255, cv2.LINE_AA, 4)
    f = lambda m: m.astype(np.float32) / 255
    base = BOARD * (1 - .55 * cv2.GaussianBlur(f(msh), (0, 0), 10))[..., None]; cf = col.astype(np.float32) / 255; M = (col.sum(2) > 0).astype(np.float32); M = cv2.GaussianBlur(M, (0, 0), .6)
    sp = cv2.GaussianBlur(f(spc), (0, 0), float(np.clip(size * 9, 1.0, 5.0))); out = base * (1 - M[..., None]) + cf * M[..., None] + (sp * .42)[..., None]
    buf = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    if cur:                                                                                         # 包丁：ふり下ろして、引きながら切り、持ち上げる
        te, ax, q, dt = min(cur, key=lambda e: abs(t - e[0])); win = max(.16, dt * .5); ph = (t - te) / win
        zb = (1.0 * (-ph) ** 1.7) if ph < 0 else (0.0 if ph < .22 else .9 * ((ph - .22) / .78) ** 1.4); zb -= .02; sl = .30 * (1 - min(1, abs(ph)))   # sl：刃を手前（柄の方）へ引く量
        steel, bevel, edge, wood, wood2 = (188, 192, 198), (226, 229, 234), (250, 251, 253), (98, 68, 44), (66, 44, 28)
        if ax == "x":
            xq = q * 2 - 1; y_h = -2.05 - sl; pts = [[xq, y_h, zb], [xq, 1.95 - sl, zb], [xq, 1.55 - sl, zb + .40], [xq, y_h, zb + .40]]
            bl = proj(pts); cv2.fillPoly(buf, F(bl), steel, cv2.LINE_AA, 4); bv = proj([pts[0], pts[1], [xq, 1.87 - sl, zb + .09], [xq, y_h, zb + .09]]); cv2.fillPoly(buf, F(bv), bevel, cv2.LINE_AA, 4)
            cv2.line(buf, tuple(int(v) for v in bl[0]), tuple(int(v) for v in bl[1]), edge, 2, cv2.LINE_AA)
            hd = proj([[xq - .06, y_h - 1.0, zb + .10], [xq + .06, y_h - 1.0, zb + .10], [xq + .06, y_h, zb + .12], [xq - .06, y_h, zb + .12]]); hs = proj([[xq, y_h - 1.0, zb + .10], [xq, y_h, zb + .12], [xq, y_h, zb + .34], [xq, y_h - 1.0, zb + .30]])
            cv2.fillPoly(buf, F(hs), wood2, cv2.LINE_AA, 4); cv2.fillPoly(buf, F(hd), wood, cv2.LINE_AA, 4)
        else:
            yq = 1.5 - q * 3; x_h = 1.08 + sl; pts = [[-1.42 + sl, yq, zb], [x_h, yq, zb], [x_h, yq, zb + .40], [-1.02 + sl, yq, zb + .40]]
            bl = proj(pts); cv2.fillPoly(buf, F(bl), steel, cv2.LINE_AA, 4); bv = proj([pts[0], pts[1], [x_h, yq, zb + .09], [-1.33 + sl, yq, zb + .09]]); cv2.fillPoly(buf, F(bv), bevel, cv2.LINE_AA, 4)
            cv2.line(buf, tuple(int(v) for v in bl[0]), tuple(int(v) for v in bl[1]), edge, 2, cv2.LINE_AA)
            hd = proj([[x_h, yq, zb + .10], [x_h + .6, yq, zb + .08], [x_h + .6, yq, zb + .30], [x_h, yq, zb + .34]]); cv2.fillPoly(buf, F(hd), wood, cv2.LINE_AA, 4)
            ht = proj([[x_h, yq, zb + .34], [x_h + .6, yq, zb + .30], [x_h + .6, yq + .10, zb + .30], [x_h, yq + .10, zb + .34]]); cv2.fillPoly(buf, F(ht), wood2, cv2.LINE_AA, 4)
    cuts = sum(1 for e in EV if e[0] <= t); px = nx * ny; fb = buf.astype(np.float32) / 255
    def draw(d):
        INK = (255, 255, 255, 255); SH = (20, 14, 8, 230)
        def tx(y, s, size_, colr):
            for ox_, oy_ in ((-3, 0), (3, 0), (0, -3), (0, 3), (2, 2), (-2, -2), (2, -2), (-2, 2)): T.fit_text(d, (W / 2 + ox_, y + oy_), s, size_, 840, SH)
            T.fit_text(d, (W / 2, y), s, size_, 840, colr)
        tx(170, "WHAT'S HIDING IN THE JELLY?", 62, (255, 226, 150, 255))
        if t < TEND + .3: tx(256, "Every cut adds pixels", 50, INK)
        else: tx(256, "It's a cat.", 60, INK)
        tx(1590, f"{cuts} CUT" + ("" if cuts == 1 else "S"), 50, INK); tx(1682, f"{px} PIXEL" + ("" if px == 1 else "S"), 80, (255, 226, 150, 255))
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
    if cmd == "stills": print(T.stills(NF, mk, "build_jellycut/s", at=(.5 / DUR, 1.25 / DUR, 1.82 / DUR, 2.72 / DUR, 4.2 / DUR, 7.3 / DUR, (TEND + 1) / DUR))); sys.exit()
    out = "output/jellycut1_en.mp4"; audio("build_jellycut/a.wav"); T.encode(NF, mk, "build_jellycut/a.wav", out); print(out)
