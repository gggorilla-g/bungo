# mirrorfx.py — 楕円の鏡。上の点から全方向に打つと、全部が下の点に集まる？（縦のショート・光の演出つき）
#   持ち主 11/30：@Kinetickle「Do they all meet at one point?」の録画（ネオンの楕円、虹色の玉、細い光の軌跡、焦点で光がはじける、下に金色の同心の弧）
#     →「エフェクトも再現したい」「音はカリンバっぽい音」「焦点通る時に和音が鳴る」
#   まねたのは仕組みと見せ方（楕円の2つの焦点、玉の数が2倍ずつ、光の演出）。絵・音・数字は自前
#   決まり：楕円の焦点 F1（上）から全方向に打つ → 壁で跳ね返って、全部が同時に F2（下）を通る → 反対の壁で跳ね返って、全部が同時に F1 に戻る（どの道も長さ 2a）
#     1周ごとに玉を2倍（2, 4, 8, 16, 32, 64）
#   音：壁に当たるたびにカリンバ1音（当たった高さで音の高さ、カノン進行の和音の音）。焦点を全部が通る瞬間に和音（1回ごとに和音が進む）
#   python3 tools/mirrorfx.py stills ／ all（LANG_OUT=en で英語）→ output/mirrorfx1_<ja|en>.mp4
import math, os, sys, colorsys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
CX, CY, A, B = W / 2, 1075.0, 560.0, 355.0          # 楕円（縦長）。px
C_ = math.sqrt(A * A - B * B); F1 = np.array([CX, CY - C_]); F2 = np.array([CX, CY + C_])
V = float(os.environ.get("V", "560"))               # 玉の速さ px/秒
HALF = 2 * A / V; CYCLE = 2 * HALF
COUNTS = [2, 4, 8, 16, 32, 64]; INTRO, TAIL = .8, 3.0
DUR = INTRO + CYCLE * len(COUNTS) + TAIL; NF = int(DUR * FPS)

def hit(p, d):
    """点 p から向き d に進んで、楕円に当たる点"""
    x, y = p[0] - CX, p[1] - CY; dx, dy = d
    a_ = dx * dx / B ** 2 + dy * dy / A ** 2; b_ = 2 * (x * dx / B ** 2 + y * dy / A ** 2); c_ = x * x / B ** 2 + y * y / A ** 2 - 1
    s = (-b_ + math.sqrt(max(0, b_ * b_ - 4 * a_ * c_))) / (2 * a_); return np.array([p[0] + dx * s, p[1] + dy * s])
def path(theta):
    d = np.array([math.sin(theta), math.cos(theta)])   # theta=0 で真下
    P1 = hit(F1, d); d2 = (F2 - P1) / np.linalg.norm(F2 - P1); P2 = hit(F2, d2)
    pts = [F1, P1, F2, P2, F1]; cum = [0.0]
    for j in range(1, 5): cum.append(cum[-1] + np.linalg.norm(pts[j] - pts[j - 1]))
    return pts, cum
ROUNDS = []
for r, n in enumerate(COUNTS):
    t0 = INTRO + r * CYCLE; balls = []
    for i in range(n):
        th = 2 * math.pi * (i + .5) / n + r * .17
        pts, cum = path(th); s_ = 2 * A / cum[2]                   # どの道も F1→F2 は 2a（数値のずれをならす）
        balls.append(dict(pts=pts, cum=[c * (2 * A / cum[2]) if j <= 2 else 2 * A + (c - cum[2]) * (2 * A / (cum[4] - cum[2])) for j, c in enumerate(cum)],
                          col=tuple(int(v * 255) for v in colorsys.hsv_to_rgb((i / n + .02 * r) % 1, .62, 1.0))))
    ROUNDS.append((t0, balls))
def ball_pos(b, s):
    cum, pts = b["cum"], b["pts"]; s = min(max(0, s), cum[-1]); k = min(3, int(np.searchsorted(cum, s, "right")) - 1)
    u = (s - cum[k]) / max(1e-9, cum[k + 1] - cum[k]); return pts[k] + (pts[k + 1] - pts[k]) * u, k

# ---------- 絵の部品 ----------
BG = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG += (np.exp(-((xx - CX) ** 2 + (yy - CY) ** 2) / (2 * 560 ** 2)) * .045)[..., None] * np.array([.7, .3, .8], np.float32)
MAG = np.array([1.0, .24, .86], np.float32); GOLD = np.array([1.0, .80, .38], np.float32)
def ellipse_layer(gain):
    m = np.zeros((H, W), np.float32); cv2.ellipse(m, (int(CX * 16), int(CY * 16)), (int(B * 16), int(A * 16)), 0, 0, 360, 1.0, 3, cv2.LINE_AA, 4)
    return m[..., None] * MAG * gain
ELL = ellipse_layer(1.0); ELLG = cv2.GaussianBlur(ELL, (0, 0), 10) * 1.6 + cv2.GaussianBlur(ELL, (0, 0), 30) * .8
def dish_layer():   # 下の焦点の下の、金色の同心の弧
    m = np.zeros((H, W), np.float32); cx, cy = CX, F2[1] + 150
    for k, r_ in enumerate(range(40, 200, 13)):
        cv2.ellipse(m, (int(cx * 16), int(cy * 16)), (int(r_ * 1.25 * 16), int(r_ * 16)), 0, 200, 340, .9 - .03 * k, 2, cv2.LINE_AA, 4)
    return m[..., None] * GOLD
DISH = dish_layer(); DISHG = cv2.GaussianBlur(DISH, (0, 0), 8)
TRAIL = np.zeros((H, W, 3), np.float32); LAST = {"fi": -1}

def make_frame(fi):
    global TRAIL
    t = fi / FPS
    if LAST["fi"] != fi - 1: TRAIL[:] = 0
    LAST["fi"] = fi; TRAIL *= .955
    lay = np.zeros((H, W, 3), np.float32); dots = []
    r_now = 0
    for r, (t0, balls) in enumerate(ROUNDS):
        if t < t0: continue
        r_now = r; s = (t - t0) * V; sp = (t - 1 / FPS - t0) * V
        if s > balls[0]["cum"][-1] + 1: continue
        for b in balls:
            p, k = ball_pos(b, s); q, _ = ball_pos(b, max(0, sp))
            c = tuple(float(v) / 255 * .55 for v in b["col"])
            cv2.line(TRAIL, (int(q[0] * 16), int(q[1] * 16)), (int(p[0] * 16), int(p[1] * 16)), c, 2, cv2.LINE_AA, 4)
            dots.append((p, b["col"]))
    # 焦点の光：全部が同時に通る瞬間（F2 は半周ごと、F1 は1周ごと）
    flash = []
    for r, (t0, balls) in enumerate(ROUNDS):
        for tt_, F in ((t0 + HALF, F2), (t0 + CYCLE, F1)):
            e = t - tt_
            if 0 <= e < .7: flash.append((F, e, len(balls)))
    buf = BG.copy()
    ring_gain = 1.0 + sum(.6 * math.exp(-e / .15) for F, e, n in flash)
    buf += ELL * .9 + ELLG * .55 * ring_gain
    dish_g = .45 + sum(1.2 * math.exp(-e / .25) for F, e, n in flash if F is F2)
    buf += DISH * .7 + DISHG * dish_g * .6
    buf += TRAIL + cv2.GaussianBlur(TRAIL, (0, 0), 4) * .8
    for p, col in dots:
        cv2.circle(lay, (int(p[0] * 16), int(p[1] * 16)), 6 * 16, tuple(v / 255 for v in col), -1, cv2.LINE_AA, 4)
    for F, e, n in flash:
        a = math.exp(-e / .18) * (.7 + .3 * min(1, n / 16)); rr = 20 + 260 * e
        cv2.circle(lay, (int(F[0] * 16), int(F[1] * 16)), int(rr * 16), (a, a * .95, a * .85), 3, cv2.LINE_AA, 4)
        T.add_glow(buf, GLF, F[0], F[1], (255, 246, 220), 1.4 * a)
    for F in (F1, F2): cv2.circle(lay, (int(F[0] * 16), int(F[1] * 16)), 6 * 16, (.9, .88, .8), 2, cv2.LINE_AA, 4)
    buf += lay + cv2.GaussianBlur(lay, (0, 0), 6) * 1.2 + cv2.GaussianBlur(lay, (0, 0), 18) * .6
    n_now = len(ROUNDS[r_now][1])
    def draw(d):
        T.fit_text(d, (W / 2, 160), T.tr("上の点から全方向に打つと", "Shoot in every direction from the top point"), 58, 960, (240, 236, 246, 255))
        T.fit_text(d, (W / 2, 240), T.tr("全部、下の点に集まる？", "Do they ALL meet at one point?"), 66, 960, (255, 214, 140, 255))
        d.text((W / 2, 330), T.tr(f"ボール {n_now}", f"{n_now} balls"), font=T.fnt(50), fill=(255, 226, 170, 255), anchor="mm")
        if t >= DUR - TAIL + .2:
            a = int(255 * min(1, (t - DUR + TAIL - .2) / .4)); T.fit_text(d, (W / 2, 1760), T.tr("楕円の鏡は、片方の焦点から出た光を、全部もう片方に集める", "An elliptical mirror sends every ray from one focus to the other"), 36, 960, (220, 216, 230, a), bold=False)
    out = T.to_frame(np.clip(buf, 0, 1), draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)
GLF = T.glow(70)

def audio(path):
    N = int(SR * DUR); st = np.zeros((N, 2), np.float32)
    def put(t, x, vel, pan):
        a = int(t * SR)
        if a < 0 or a >= N: return
        k = min(len(x), N - a); st[a:a + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[a:a + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    ci = 0; hits = []
    for r, (t0, balls) in enumerate(ROUNDS):
        for b in balls:
            for k in (1, 3):
                p = b["pts"][k]; hits.append((t0 + b["cum"][k] / V, p))
        for tt_ in (t0 + HALF, t0 + CYCLE):   # 焦点：和音（カリンバ）
            tn = K.canon_tones(ci % 8, 50, 86); ci += 1
            ch = [m for m in tn if m < 74][:4]
            for q, m in enumerate(ch): put(tt_ + q * .025, K.note(m, .9), .55, .3 + .13 * q)
    hits.sort(key=lambda h: h[0]); last = -9; cnt = 0
    for tt_, p in hits:   # 壁：1音（近すぎる音は間引く。高いところほど高い音）
        if tt_ - last < .055: continue
        last = tt_; u = 1 - (p[1] - (CY - A)) / (2 * A); tn = K.canon_tones(int((tt_ - INTRO) / HALF) % 8, 64, 96)
        m = tn[min(len(tn) - 1, int(u * len(tn)))]; put(tt_, K.note(m, .7), .30, float(np.clip(.5 + (p[0] - CX) / (2 * B) * .7, .1, .9)))
    st = K.room(st, .18, 1.6); tt = np.arange(N) / SR; st *= (np.minimum(1, tt / .05) * np.clip((DUR - tt) / 1.5, 0, 1))[:, None]
    act = np.abs(st).max(1) > 1e-4; rms = float(np.sqrt((st[act] ** 2).mean())); st = np.tanh(st / rms * .15 * 1.2) / 1.2
    import wave
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_mirrorfx", exist_ok=True)
    print("長さ", round(DUR, 1), "半周", round(HALF, 2))
    if cmd == "stills":
        from PIL import Image
        ts = [INTRO + .6, INTRO + CYCLE * 1 + HALF * .9, INTRO + CYCLE * 2 + HALF + .05, INTRO + CYCLE * 3 + HALF * .5, INTRO + CYCLE * 5 + HALF + .05, DUR - 1.5]
        ims = []
        for tt in ts:   # 軌跡は前のコマから積むので、少し手前から流して作る
            f0 = max(0, int((tt - 2.5) * FPS))
            for f in range(f0, int(tt * FPS)): make_frame(f)
            ims.append(Image.fromarray(make_frame(int(tt * FPS))).resize((360, 640)))
        sh = Image.new("RGB", (360 * len(ims), 640)); [sh.paste(im, (360 * i, 0)) for i, im in enumerate(ims)]; sh.save("build_mirrorfx/sheet.jpg"); print("build_mirrorfx/sheet.jpg"); sys.exit()
    out = f"output/mirrorfx1_{T.LANG}.mp4"; audio("build_mirrorfx/a.wav"); T.encode(NF, make_frame, "build_mirrorfx/a.wav", out); print(out)
