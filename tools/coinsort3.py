# coinsort3.py — コインソーター（じゃらじゃら版）の絵と音。物理は tools/coinsort3_sim.py（python3 tools/coinsort3_sim.py 2 30 .3 0 .08 → build_coinsort/sim3.npz）
#   持ち主 12/16：coinsort2（1枚ずつ等間かく）に「もっとじゃらじゃらしたものが勢いよく流れて仕分けられる感じ」
#   120枚（4つの大きさ×30枚）がまざったまま板に流れこむ。コインどうし・壁との衝突は pymunk の物理。当たった瞬間に小さく鳴る（コインどうし＝金属、壁＝木）
#   道の床には小さい順に穴。自分より広い穴の上に来たコインは下のレーンへ落ち、立てかけた山になる。30枚ずつで同じ高さ → とめ板をぬくと、そろって下の口へ
#   python3 tools/coinsort3.py stills ／ all → output/coinsort3_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C
import coinsort as S1

W, H, FPS = T.W, T.H, T.FPS
Z = np.load("build_coinsort/sim3.npz"); ORDER = Z["order"]; FR = Z["frames"]; ENT = Z["enter"]; HITS = Z["hits"]; SLOTS = Z["slots"]; LANE = Z["lane"]; D = [int(v) for v in Z["D"]]; GAP = [int(v) for v in Z["GAP"]]
NK = 4; NC = len(ORDER); PER_K = NC // NK; METAL = S1.METAL; G, CD = 3000.0, 1.2; TB = 240 / 900.0
def by(x): return 860 + (1010 - x) * TB
YB, PITCH, YS, SQ, DT = 1490, 9, 1548, .46, 1 / 240
def yc(n): return YB - n * PITCH
def plan():
    cs = [None] * NC; cnt = [0] * NK; ev = []
    for i in np.argsort(ENT[:, 0]):
        t0, k, x0, y0, vy = ENT[i]; k = int(k); R = D[k] / 2; y = float(y0); vy = float(max(vy, 100)); u = 0.0; ys = [y]; tgt = yc(cnt[k]) - R * .55
        while y < tgt: vy += (G - CD * vy) * DT; y += vy * DT; u += DT; ys.append(y)
        cs[i] = dict(k=k, te=float(t0), x0=float(x0), tl=float(t0) + u, ys=np.array(ys, np.float32), n=cnt[k], ph=float(i * 1.7 % 6.28), jit=float((i * 37 % 7) - 3) * .5)
        ev.append((float(t0) + u, k)); cnt[k] += 1
    return cs, sorted(ev)
CS, LANDS = plan(); TDONE = LANDS[-1][0]; TOPEN = TDONE + 1.3
def t_slot(n): return TOPEN + math.sqrt(2 * (YS - yc(n)) / G)
DUR = t_slot(PER_K - 1) + 1.6; NF = int(round(DUR * FPS)); CHL = 2.4
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8

# ---------- 絵 ----------
FACE = [S1.face(D[k], METAL[k]) for k in range(NK)]
def stacked(k):
    f = FACE[k]; w = f.shape[1]; h = int(f.shape[0] * SQ); fe = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); out = np.zeros((h + 5, w, 4), np.float32)
    ed = fe.copy(); ed[..., :3] *= .60; out[5:5 + h] = ed; a = fe[..., 3:4]; out[:h] = out[:h] * (1 - a) + fe * a; return out
STK = [stacked(k) for k in range(NK)]; LOW = [np.dstack([f[..., :3] * .86, f[..., 3]]) for f in FACE]
WOODL = (np.array([.84, .70, .50], np.float32), np.array([.74, .58, .38], np.float32))
BX0, BX1, BY0, BY1 = 46, 1034, 392, 1600
ARCQ = math.pi / 2 + math.atan(TB); ACX = 880.0; ACY = by(ACX + 130 * math.cos(ARCQ)) - 130 * math.sin(ARCQ)
def static():
    b = C.BG.copy(); T.paste(b, C.board(BX1 - BX0, BY1 - BY0, 31, WOODL, vertical=True), BX0, BY0)
    m = np.zeros((H, W), np.uint8); arc = [(ACX + 130 * math.cos(q), ACY + 130 * math.sin(q)) for q in np.linspace(0, ARCQ, 24)]
    cv2.fillPoly(m, [np.array([(70, 415), (1010, 415)] + arc + [(70, by(70))], np.int32)], 255)                 # 上の広い道（ほりこみ）
    m2 = np.zeros((H, W), np.uint8)                                                                               # 穴とレーン（1段深い）
    for (sx, k) in SLOTS:
        k = int(k); g = GAP[k]; x0, x1 = sx - g / 2, sx + g / 2; l0, l1 = LANE[k] - g / 2, LANE[k] + g / 2; yb = by(sx)
        cv2.fillPoly(m2, [np.array([(x0, by(x0) - 150), (x1, by(x1) - 150), (x1, by(x1) + 10), (l1, yb + 130), (l1, YB + 66), (l0, YB + 66), (l0, yb + 130), (x0, by(x0) + 10)], np.int32)], 255)
    cv2.rectangle(m2, (120, YS + 8), (960, YS + 30), 255, -1)
    for mm, tint in ((m, (.52, .47, .42)), (m2, (.62, .58, .55))):
        mf = cv2.GaussianBlur(mm.astype(np.float32) / 255, (0, 0), 1.2); sh = cv2.GaussianBlur(np.roll(mm, 7, 0).astype(np.float32) / 255, (0, 0), 5)
        dark = b * np.array(tint, np.float32) * (.74 + .26 * sh)[..., None]; b = b * (1 - mf[..., None]) + dark * mf[..., None]
    pl = C.board(int(math.hypot(650, 188)) + 6, 14, 71, WOODL); T.paste_rot(b, pl, (70 + 720) / 2, (500 + 688.3) / 2 + 7, math.atan2(188.3, 650))   # 上の棚
    for k in range(NK):                                                                                          # 目もり（5枚ごと）
        x1 = int(LANE[k] - GAP[k] / 2) - 8
        for n in range(5, PER_K + 1, 5):
            y = int(yc(n - 1) - 10); cv2.line(b, (x1 - (18 if n % 10 == 0 else 10), y), (x1, y), (.36, .27, .18), 2, cv2.LINE_AA)
    return b
ST = static(); LIP = C.board(BX1 - BX0, 74, 55, (np.array([.70, .54, .36], np.float32), np.array([.58, .42, .26], np.float32)))
GATE = C.board(860, 12, 57, (np.array([.62, .46, .30], np.float32), np.array([.52, .38, .24], np.float32)))
def lane_draw(buf, c, t):
    k = c["k"]; R = D[k] / 2
    if t < c["tl"]:
        u = t - c["te"]; x = c["x0"] + (LANE[k] - c["x0"]) * T.sstep(0, .3, u); y = c["ys"][min(len(c["ys"]) - 1, int(u / DT))]; T.blit(buf, LOW[k], x, y); return
    w = t - c["tl"]; y = yc(c["n"]); x = LANE[k] + c["jit"]
    if t >= TOPEN:
        y += .5 * G * (t - TOPEN) ** 2
        if y > YS + 4: return
    if w < .12:
        q = T.sstep(0, .12, w); f = FACE[k]; hh = max(4, int(f.shape[0] * (1 - (1 - SQ) * q))); T.blit(buf, cv2.resize(f, (f.shape[1], hh), interpolation=cv2.INTER_AREA), x, (y - R * .55) * (1 - q) + y * q); return
    ang = math.radians(6) * math.exp(-w / .14) * math.cos(c["ph"] + 2 * math.pi * (6 * w + 10 * w * w)) if w < .5 else 0.0
    if ang: T.paste_rot(buf, STK[k], x, y, ang)
    else: T.blit(buf, STK[k], x, y)
def frame_raw(t):
    buf = ST.copy(); go = T.sstep(TOPEN - .12, TOPEN, t)
    if go < 1: T.paste(buf, GATE, 110 + int(950 * go), YB + 30)
    landed = [c for c in CS if c["tl"] <= t]; falling = [c for c in CS if c["te"] <= t < c["tl"]]
    for c in sorted(landed, key=lambda c: c["n"]): lane_draw(buf, c, t)
    for c in falling: lane_draw(buf, c, t)
    fi = min(len(FR) - 1, int(t * FPS)); P = FR[fi]; P0 = FR[max(0, fi - 1)]
    for i in range(NC):                                                                                           # 道の上のコイン（物理）。速いものは少し流す
        if np.isnan(P[i, 0]) or CS[i]["te"] <= t: continue
        if not np.isnan(P0[i, 0]) and abs(P[i] - P0[i]).max() > 5: T.blit_mb(buf, FACE[ORDER[i]], [(P0[i, 0] * (1 - s) + P[i, 0] * s, P0[i, 1] * (1 - s) + P[i, 1] * s) for s in (.55, .7, .85, 1.0)])
        else: T.blit(buf, FACE[ORDER[i]], float(P[i, 0]), float(P[i, 1]))
    T.paste(buf, LIP, BX0, 345); buf[:345] = ST[:345]                                                            # 上のふち（その上にはみ出たコインは見せない）
    if t >= TOPEN: buf[YS + 30:BY1] = ST[YS + 30:BY1]
    done = len(landed)
    if TDONE + .2 < t < TOPEN + .25:
        al = min(1, (t - TDONE - .2) / .4) * (1 - T.sstep(TOPEN, TOPEN + .25, t)); yl = int(yc(PER_K - 1) - 14); lay = np.zeros((H, W), np.float32)
        cv2.line(lay, (int(LANE[-1] - 100), yl), (int(LANE[0] + 90), yl), 1.0, 2, cv2.LINE_AA); buf[:] = buf * (1 - lay[..., None] * .85 * al) + np.array([1.0, .84, .5], np.float32) * lay[..., None] * .85 * al
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 140), T.tr(f"{NC}枚のコインを", f"{NC} coins"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 222), T.tr("かたむけた板に流すと？", "poured down a tilted board?"), 64, 980, INK)
        d.text((W / 2, 300), T.tr(f"仕分けた枚数 {done}／{NC}", f"Sorted {done} / {NC}"), font=T.fnt(42), fill=(232, 224, 210, 255), anchor="mm")
        if t < 2.6: cap = T.tr("大きさは4つ。まざったまま流す", "Four sizes, all mixed together")
        elif t < 6.5: cap = T.tr("板の穴は、小さい順にあいている", "The holes grow from small to large")
        elif t < TDONE: cap = T.tr("小さいコインから、先に落ちる", "The smallest coins drop first")
        elif t < TOPEN: cap = T.tr(f"{PER_K}枚ずつ、同じ高さ", f"{PER_K} each, all the same height")
        else: cap = T.tr("とめ板をぬくと、そろって落ちる", "Pull the stop: they drop together")
        T.fit_text(d, (W / 2, 1700), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1812), T.tr("板のかたむきと重力だけで動いています", "Moved only by the tilt and gravity"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=int(t * FPS))
F0 = None
def make_frame(fi):
    global F0
    t = fi / FPS; f = frame_raw(t)
    if t > DUR - .4:
        if F0 is None: F0 = frame_raw(0.0)
        a = (t - (DUR - .4)) / .4; f = (f.astype(np.float32) * (1 - a) + F0.astype(np.float32) * a).astype(np.uint8)
    return f
def tone(ci, k): tt = K.canon_tones(ci, 60, 96); return tt[min(len(tt) - 1, [8, 6, 4, 2][k])]
def audio(path):
    a = T.Audio(DUR + 3, mat="coin", max_same=6, window=.012)
    for (t, kind, imp, x, cc) in HITS:                                                                           # 当たった瞬間：コインどうしは金属、壁は木。強さは当たりの強さ
        v = round(min(.34, .05 + imp / 3500) / .03) * .03; k = int(kind) if kind >= 0 else 0
        if cc > .5: a.note(float(t), tone(chord_at(t), k) + 12, vel=v * .8, pan=.15 + .7 * x / W, mat="coin")
        else: a.note(float(t), K.CANON[chord_at(t)][0] + 12 + (12 if k < 2 else 0), vel=v, pan=.15 + .7 * x / W, mat="wood")
    for (t, k) in LANDS: a.note(t, tone(chord_at(t), k), vel=.48, pan=.15 + .7 * LANE[k] / W, mat="coin")
    a.note(TOPEN - .06, K.CANON[0][0], vel=.6, pan=.5, mat="wood")
    for n in range(PER_K):
        for k in range(NK): a.note(t_slot(n), tone(0, k), vel=.36, pan=.15 + .7 * LANE[k] / W, mat="coin")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .03)
    a.write(path, room=(.12, .9), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    print("コイン", NC, "そろう", round(TDONE, 2), "開く", round(TOPEN, 2), "長さ", round(DUR, 2), "当たり", len(HITS))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_coinsort/s3", at=(1.5 / DUR, 4.0 / DUR, 8.0 / DUR, 12.0 / DUR, (TDONE + .8) / DUR, (TOPEN + .16) / DUR))); sys.exit()
    out = f"output/coinsort3_{T.LANG}.mp4"; audio("build_coinsort/a3.wav"); T.encode(NF, make_frame, "build_coinsort/a3.wav", out); print(out)
