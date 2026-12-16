# coinsort.py — コインの仕分け（持ち主 12/16「あれやろうよ。コインが振り分けられるやつ。小さい時の心地よさ」）
#   持ち主の5つ：振り子的な面白さ／揃う気持ち良さ／揃わないもどかしさ／音楽的な心地よさ／視覚的な心地よさ
#   しくみ（真横から見た図）：ゆるい坂のレールに、左から小さい順に4つのすき間。コインは4つの大きさ（無地の円盤。実在の硬貨に似せない）
#     ・坂は転がる円盤の加速度 a = 2/3・g・sinθ。すき間より小さいコインは落ち、大きいコインはすき間のふちに乗って沈み、こえていく（沈む深さは円とふちの幾何で決まる）
#     ・こえるとき、向こうのふちに乗りうつる瞬間にカタッと鳴る（木の音、小さく）＝もどかしさ
#     ・落ちたコインは筒の中で倒れながら落ち、山の上で数回ゆれて止まる（オイラーのディスク＝振り子的）。着地で1音（金属、穴ごとに和音の音）
#     ・8枚ずつ、全部の山が同じ高さになる → 4つの底板が同時に開き、4つの山が同じ高さから落ちて同時に着地（和音）
#   python3 tools/coinsort.py stills ／ all → output/coinsort1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NK, PER_K = 4, 8; NC = NK * PER_K
D = [62, 76, 90, 106]; TH = 22; GAP = [d + 12 for d in D]; GX = [300, 478, 668, 872]   # コインの直径・厚み、すき間の幅・中心
METAL = [(196, 198, 202), (200, 170, 104), (184, 122, 88), (150, 156, 162)]            # 銀・真ちゅう・銅・ニッケル（つや消し）
G = 2600.0; TANA = math.tan(math.radians(4)); A = 2 / 3 * G * math.sin(math.radians(4)); V0 = 250.0
RX0, RY0, RX1, RT = 40, 470, 1000, 22                                                  # レールの左はし、上面の高さ、右はし、厚み
BASE, TRAY = 960, 1250; EVERY = .5
def ry(x): return RY0 + (x - RX0) * TANA
rng = np.random.default_rng(12); ORDER = []
for blk in range(PER_K): b = list(range(NK)); rng.shuffle(b); ORDER += b                 # 8回、4つの大きさを1枚ずつ（どの山も同じ速さで育つ）

def support_y(x, R, k_fall=None):
    """コインの中心の高さ（坂のレールに乗っているとき）。すき間の上では、ふちの点に乗る"""
    best = None
    solid = x < RX1 and not any(abs(x - GX[j]) < GAP[j] / 2 for j in range(NK))
    if solid: best = ry(x) - R
    for j in range(NK):
        for xe in (GX[j] - GAP[j] / 2, GX[j] + GAP[j] / 2):
            dx = x - xe
            if abs(dx) < R: y = ry(xe) - math.sqrt(R * R - dx * dx); best = y if best is None else min(best, y)
    return best
def plan():
    """1枚ずつ、坂を転がる・落ちる・積もる時刻を、上の物理で決める"""
    cs = []; cnt = [0] * NK; ev = []
    for n, k in enumerate(ORDER):
        t0 = n * EVERY; R = D[k] / 2; x_start = -R - 4; xe = GX[k] - GAP[k] / 2; xd = xe + .35 * R
        s_d = (xd - x_start) / math.cos(math.atan(TANA)); td = (-V0 + math.sqrt(V0 * V0 + 2 * A * s_d)) / A   # 落ちはじめるまでの時間
        for j in range(k):                                                                   # こえていくすき間：向こうのふちに乗りうつる瞬間（真ん中）にカタッ
            sj = (GX[j] - x_start) / math.cos(math.atan(TANA)); tj = (-V0 + math.sqrt(V0 * V0 + 2 * A * sj)) / A
            dip = R - math.sqrt(R * R - (GAP[j] / 2) ** 2); ev.append((t0 + tj, "rim", k, dip))
        y_d = support_y(xd, R); vx = V0 + A * td; top = BASE - cnt[k] * TH; y_land = top - TH / 2; vy0 = vx * .5
        tf = (-vy0 + math.sqrt(vy0 * vy0 + 2 * G * (y_land - y_d))) / G
        cs.append(dict(k=k, t0=t0, td=t0 + td, xd=xd, yd=y_d, vx=vx, vy0=vy0, tf=tf, tl=t0 + td + tf, n=cnt[k], jit=float(rng.uniform(-1.6, 1.6)), ph=float(rng.uniform(0, 6.28))))
        ev.append((t0 + td + tf, "land", k, cnt[k])); cnt[k] += 1
    return cs, sorted(ev)
CS, EV = plan(); TDONE = max(c["tl"] for c in CS); TOPEN = TDONE + 1.3; TFALL = math.sqrt(2 * (TRAY - BASE) / G); TLAND = TOPEN + TFALL
DUR = TLAND + 2.4; NF = int(round(DUR * FPS)); CHL = TLAND / 8                         # 和音は8つで1周、最後の同時着地で D にもどる
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8

# ---------- 絵 ----------
def face(d, col, ss=4):
    """コインの面（無地）：ふちが少し盛り上がり、左上から光。つや消し"""
    R = d / 2 * ss; s = int(d * ss + 4 * ss); yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); c0 = (s - 1) / 2; r = np.hypot(xx - c0, yy - c0) / R
    a = np.clip((1 - r) * R / 1.2 + .5, 0, 1); base = np.asarray(col, np.float32) / 255
    sh = .86 + .20 * np.clip(-((xx - c0) * .55 + (yy - c0) * .8) / R, -1, 1)                          # 左上が明るい
    rim = np.exp(-((r - .90) / .045) ** 2); sh = sh + .16 * rim * np.clip(-((xx - c0) + (yy - c0)) / R, 0, 1) - .14 * rim * np.clip(((xx - c0) + (yy - c0)) / R, 0, 1)
    sh -= .08 * np.exp(-((r - .80) / .03) ** 2)                                                          # ふちの内側の段
    rgb = np.clip(base * sh[..., None], 0, 1); k = s // ss
    return np.dstack([cv2.resize(rgb, (k, k), interpolation=cv2.INTER_AREA), cv2.resize(a, (k, k), interpolation=cv2.INTER_AREA)]).astype(np.float32)
def slab(d, col, th=TH, ss=4):
    """横から見た、寝ているコイン（細い板）。上の面が明るく、側面にこまかい刻み"""
    w, h = int(d * ss), int(th * ss); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); base = np.asarray(col, np.float32) / 255
    rr = h * .45; ex = np.minimum(xx, w - 1 - xx); a = np.ones((h, w), np.float32)
    corner = ex < rr; cy = np.clip(yy, rr, h - 1 - rr); a[corner] = np.clip(rr - np.hypot(ex[corner] - rr, yy[corner] - cy[corner]) + .5, 0, 1)
    v = yy / (h - 1); sh = .72 + .30 * np.exp(-(v / .22) ** 2) - .22 * v + .05 * np.sin(xx / ss * 2.1)   # 上が明るい、下が暗い、側面の刻み
    sh *= 1.04 - .10 * xx / w
    rgb = np.clip(base * sh[..., None], 0, 1); k = (w // ss, h // ss)
    return np.dstack([cv2.resize(rgb, k, interpolation=cv2.INTER_AREA), cv2.resize(a, k, interpolation=cv2.INTER_AREA)]).astype(np.float32)
FACE = [face(D[k], METAL[k]) for k in range(NK)]; SLAB = [slab(D[k], METAL[k]) for k in range(NK)]
def squash_face(k, c):
    """倒れかけのコイン：面を縦につぶし、下に側面をのぞかせる。c＝1 で正面、0 で真横"""
    d = D[k]; h = max(2, int(round(TH * (1 - c) + d * c)))
    if c < .03: return SLAB[k]
    f = cv2.resize(FACE[k], (FACE[k].shape[1], max(2, int(FACE[k].shape[0] * c))), interpolation=cv2.INTER_AREA)
    out = np.zeros((h + 4, FACE[k].shape[1], 4), np.float32); s = cv2.resize(SLAB[k], (FACE[k].shape[1] - 4, TH), interpolation=cv2.INTER_AREA)
    oy = h + 4 - TH; out[oy:oy + TH, 2:2 + s.shape[1]] = s * (1 - c) ** .5 + out[oy:oy + TH, 2:2 + s.shape[1]] * (1 - (1 - c) ** .5)
    y0 = max(0, oy + TH // 2 - f.shape[0]); fa = f[..., 3:4]; reg = out[y0:y0 + f.shape[0]]; reg[:] = reg * (1 - fa) + f * fa
    return out
WOODL = (np.array([.80, .64, .44], np.float32), np.array([.66, .49, .31], np.float32))
def static():
    b = C.BG.copy()
    for j in range(NK):                                                                   # 筒（うしろの暗い面、まわりの細い真ちゅうの線）
        x0, x1 = int(GX[j] - GAP[j] / 2), int(GX[j] + GAP[j] / 2); y0 = int(ry(GX[j]) + RT)
        b[y0:BASE, x0:x1] *= .78
        for xx in (x0 - 2, x1 + 1): cv2.line(b, (xx, y0), (xx, BASE), (.62, .52, .36), 2, cv2.LINE_AA)
    segs = []; x = RX0                                                                     # レール（すき間のところで切れる）
    for j in range(NK): segs.append((x, GX[j] - GAP[j] / 2)); x = GX[j] + GAP[j] / 2
    segs.append((x, RX1))
    for (a_, c_) in segs:
        a_, c_ = int(a_), int(c_); pl = C.board(c_ - a_, RT, 90 + a_ % 7, WOODL)
        M = np.float32([[1, 0, 0], [TANA, 1, 0]]); hh = RT + int((c_ - a_) * TANA) + 2
        pl2 = cv2.warpAffine(pl, M, (c_ - a_, hh), flags=cv2.INTER_LINEAR, borderValue=0); T.paste(b, pl2, a_, int(ry(a_)))
    tray = C.board(940, 26, 99, WOODL); T.paste(b, tray, 70, TRAY)
    return b
ST = static(); PLANK = [C.board(GAP[j] + 10, 12, 120 + j, WOODL) for j in range(NK)]
def coin_state(c, t):
    """(x, y, 絵, 角度) を返す。まだ出ていない・画面外なら None"""
    k = c["k"]; R = D[k] / 2
    if t < c["t0"]: return None
    if t < c["td"]:
        s = V0 * (t - c["t0"]) + .5 * A * (t - c["t0"]) ** 2; x = -R - 4 + s * math.cos(math.atan(TANA)); y = support_y(x, R)
        return (x, y, FACE[k], 0.0) if y is not None else None
    if t < c["tl"]:
        u = t - c["td"]; x = c["xd"] + (GX[k] - c["xd"]) * T.sstep(0, .16, u); y = c["yd"] + c["vy0"] * u + .5 * G * u * u
        cc = math.cos(math.pi / 2 * min(1, (u / c["tf"]) ** .85)); sp = squash_face(k, cc); return (x, y, sp, 0.0)
    y = BASE - c["n"] * TH - TH / 2; x = GX[k] + c["jit"]
    if t >= TOPEN: u = t - TOPEN; y += min(.5 * G * u * u, TRAY - BASE)
    w = t - c["tl"]; ang = 0.0
    if w < .55: ang = math.radians(9) * math.exp(-w / .16) * math.cos(c["ph"] + 2 * math.pi * (5 * w + 9 * w * w))   # オイラーのディスク：ゆれが小さく速くなって止まる
    return (x, y, SLAB[k], ang)
def frame_raw(t):
    buf = ST.copy()
    for j in range(NK):                                                                   # 底板（開くときは左を軸に下へ回る）
        ang = 0.0 if t < TOPEN else min(math.pi / 2, (t - TOPEN) * 9)
        x0 = GX[j] - GAP[j] / 2 - 5; L = GAP[j] + 10; cx, cy = x0 + L / 2 * math.cos(ang), BASE + 6 + L / 2 * math.sin(ang)
        T.paste_rot(buf, PLANK[j], cx, cy, ang)
    for c in CS:
        s = coin_state(c, t)
        if s is None: continue
        x, y, sp, ang = s
        if ang: T.paste_rot(buf, sp, x, y, ang)
        else: T.blit(buf, sp, x, y)
    done = sum(1 for c in CS if c["tl"] <= t)
    if TDONE + .2 < t < TLAND + 1.6:                                                     # そろった高さに細い金の線
        al = min(1, (t - TDONE - .2) / .4) * (1 - max(0, t - TLAND - .9) / .7); yl = (BASE - PER_K * TH) if t < TOPEN else min(TRAY, BASE + .5 * G * (t - TOPEN) ** 2) - PER_K * TH
        lay = np.zeros_like(buf[..., 0]); cv2.line(lay, (int(GX[0] - 70), int(yl)), (int(GX[-1] + 70), int(yl)), 1.0, 2, cv2.LINE_AA)
        buf[:] = buf * (1 - lay[..., None] * .8 * al) + np.array([1.0, .84, .5], np.float32) * lay[..., None] * .8 * al
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("4つの大きさのコインを", "Four sizes of coins"), 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("坂に流すと？", "rolled down a slope"), 66, 980, INK)
        d.text((W / 2, 344), T.tr(f"仕分けた枚数 {done}／{NC}", f"Sorted {done} / {NC}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        if t < 2.2: cap = T.tr("すき間は、左から小さい順", "The gaps grow from left to right")
        elif t < 7: cap = T.tr("合うすき間に、ストンと落ちる", "Each coin drops into the gap it fits")
        elif t < TDONE: cap = T.tr("大きいコインは、ふちに乗ってこえていく", "Bigger coins ride over the edges")
        elif t < TOPEN: cap = T.tr("8枚ずつ、同じ高さ", "8 each, all the same height")
        else: cap = T.tr("底をあけると、同時に着地", "Open the floors: they land together")
        T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), T.tr("坂の傾きと重力だけで動いています", "Moved only by the slope and gravity"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=int(t * FPS))
F0 = None
def make_frame(fi):
    global F0
    t = fi / FPS; f = frame_raw(t)
    if t > DUR - .4:
        if F0 is None: F0 = frame_raw(0.0)
        a = (t - (DUR - .4)) / .4; f = (f.astype(np.float32) * (1 - a) + F0.astype(np.float32) * a).astype(np.uint8)
    return f
def tube_tone(ci, k): tt = K.canon_tones(ci, 60, 96); return tt[min(len(tt) - 1, [9, 7, 5, 3][k])]          # 小さいコインほど高い
def audio(path):
    a = T.Audio(DUR + 3, mat="coin", max_same=5, window=.012)
    for (t, kind, k, v) in EV:
        pan = .15 + .7 * GX[k] / W
        if kind == "land": a.note(t, tube_tone(chord_at(t), k), vel=.78, pan=pan, mat="coin")
        else: a.note(t, K.CANON[chord_at(t)][0] + 12, vel=.25 + .012 * v, pan=.15 + .7 * (GX[0] / W), mat="wood")
    for k in range(NK): a.note(TLAND, tube_tone(0, k), vel=.9, pan=.15 + .7 * GX[k] / W, mat="coin")
    a.note(TLAND, K.CANON[0][0], vel=.8, pan=.5, mat="wood")                              # 受け皿の木
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .03)
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_coinsort", exist_ok=True)
    print("並び", ORDER, "そろう", round(TDONE, 2), "開く", round(TOPEN, 2), "同時着地", round(TLAND, 2), "長さ", round(DUR, 2))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_coinsort/s", at=(2.0 / DUR, 5.0 / DUR, 9.3 / DUR, (TDONE + .8) / DUR, (TOPEN + .12) / DUR, (TLAND + .5) / DUR))); sys.exit()
    out = f"output/coinsort1_{T.LANG}.mp4"; audio("build_coinsort/a.wav"); T.encode(NF, make_frame, "build_coinsort/a.wav", out); print(out)
