# coinsort2.py — コインソーター（持ち主 12/16、1960年代の卓上コインソーターの動画を見せて「こういうの好きなんですよね、きもちよくて」）
#   coinsort1（真横から見たレール）は「全然イメージと違った」でボツ。参考に合わせて作り直し：傾いた板を上から見る。コインは寝たまま板をすべる
#     ・曲がった道をすべって1枚ずつにほぐれる → 斜めの壁にそってすべり、小さい順に口があく → 合う口からレーンへ落ち、下で立てかけた山になる
#     ・自分より小さい口の上では、ふちに乗って少し沈んでこえる（円とふちの幾何）。こえる瞬間に木の音が小さく1つ
#     ・8枚ずつ、4つの山が同じ高さ → 下のとめ板が開き、4つの山がそろって下の口へすべり落ちる（同じ段のコインが同時に入る）
#   速さ：道の向きの重力成分で加速、速さに比例する抵抗（v' = G・下向き成分 − c・v）。コインは無地の円盤（実在の硬貨に似せない）
#   python3 tools/coinsort2.py stills ／ all → output/coinsort2_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C
import coinsort as S1

W, H, FPS = T.W, T.H, T.FPS
NK, PER_K = 4, 8; NC = NK * PER_K; D = [62, 76, 90, 106]; GAP = [d + 12 for d in D]; GX = [360, 530, 705, 895]
METAL = S1.METAL; G, CD = 2000.0, 1.6; TANW = math.tan(math.radians(14)); COSW = math.cos(math.radians(14))
XW0, YW0, RX1 = 150, 880, 1000; CH = D[-1] + 18; YB, PITCH, YS = 1470, 22, 1540; EVERY = .55; SQ = .46
def ry(x): return YW0 + (x - XW0) * TANW
def chaikin(p, n=4):
    p = np.asarray(p, np.float64)
    for _ in range(n):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): q += [a * .75 + b * .25, a * .25 + b * .75]
        p = np.array(q + [p[-1]])
    return p
XS = 215.0
SC = chaikin([(300, 340), (300, 430), (560, 485), (870, 550), (890, 640), (620, 690), (300, 728), (175, 775), (XS, ry(XS) - CH / 2)])   # 曲がった道の中心線
SEG = np.diff(SC, axis=0); SL = np.hypot(SEG[:, 0], SEG[:, 1]); SCUM = np.concatenate([[0], np.cumsum(SL)])
def support_y(x, R):
    best = None
    if x < RX1 and not any(abs(x - GX[j]) < GAP[j] / 2 for j in range(NK)): best = ry(x) - R / COSW
    for j in range(NK):
        for xe in (GX[j] - GAP[j] / 2, GX[j] + GAP[j] / 2):
            dx = x - xe
            if abs(dx) < R: y = ry(xe) - math.sqrt(R * R - dx * dx); best = y if best is None else min(best, y)
    return best
DT = 1 / 240
def table(k):
    """大きさ k のコインが、出口から自分の口に落ちはじめるまでの道すじ（時刻ごとの位置）"""
    R = D[k] / 2; pts = []; s = 0.0; v = 160.0
    while s < SCUM[-1]:
        i = min(len(SL) - 1, int(np.searchsorted(SCUM, s, "right") - 1)); u = (s - SCUM[i]) / SL[i]; p = SC[i] + SEG[i] * u
        pts.append((p[0], p[1])); ty = SEG[i][1] / SL[i]; v += (G * ty - CD * v) * DT; v = max(120.0, v); s += v * DT
    x = XS; xd = GX[k] - GAP[k] / 2 + .35 * R; rim = []
    while x < xd:
        w = T.sstep(0, 90, x - XS); y = (ry(x) - CH / 2) * (1 - w) + support_y(x, R) * w; pts.append((x, y))
        v += (G * math.sin(math.radians(14)) - CD * v) * DT; x2 = x + v * COSW * DT
        for j in range(k):
            if x < GX[j] <= x2: rim.append((len(pts) * DT, R - math.sqrt(R * R - (GAP[j] / 2) ** 2)))
        x = x2
    return np.array(pts), v, rim
TAB = [table(k) for k in range(NK)]
rng = np.random.default_rng(12); ORDER = []
for blk in range(PER_K): b = list(range(NK)); rng.shuffle(b); ORDER += b
def yc(n): return YB - n * PITCH
def plan():
    cs = []; cnt = [0] * NK; ev = []
    for n, k in enumerate(ORDER):
        pts, v, rim = TAB[k]; t0 = n * EVERY; td = t0 + len(pts) * DT; R = D[k] / 2
        for (tr_, dip) in rim: ev.append((t0 + tr_, "rim", k, dip))
        y = pts[-1][1]; vy = v * .5; u = 0.0; ys = [y]; tgt = yc(cnt[k]) - R * .55
        while y < tgt: vy += (G - CD * vy) * DT; y += vy * DT; u += DT; ys.append(y)
        cs.append(dict(k=k, t0=t0, td=td, tl=td + u, ys=np.array(ys), n=cnt[k], ph=float(rng.uniform(0, 6.28)), jit=float(rng.uniform(-1.5, 1.5))))
        ev.append((td + u, "land", k, cnt[k])); cnt[k] += 1
    return cs, sorted(ev)
CS, EV = plan(); TDONE = max(c["tl"] for c in CS); TOPEN = TDONE + 1.4
def t_slot(n): return TOPEN + math.sqrt(2 * (YS - yc(n)) / G)
DUR = t_slot(PER_K - 1) + 1.8; NF = int(round(DUR * FPS)); CHL = 2.4
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8

# ---------- 絵 ----------
FACE = [S1.face(D[k], METAL[k]) for k in range(NK)]
def stacked(k):
    """立てかけた山の1枚：つぶれた円（面）と、下にのぞく側面"""
    f = FACE[k]; w = f.shape[1]; h = int(f.shape[0] * SQ); fe = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); out = np.zeros((h + 7, w, 4), np.float32)
    ed = fe.copy(); ed[..., :3] *= .62; out[7:7 + h] = ed; a = fe[..., 3:4]; out[:h] = out[:h] * (1 - a) + fe * a; return out
STK = [stacked(k) for k in range(NK)]
WOODL = (np.array([.84, .70, .50], np.float32), np.array([.74, .58, .38], np.float32))
BX0, BX1, BY0, BY1 = 60, 1020, 400, 1590
def static():
    b = C.BG.copy(); panel = C.board(BX1 - BX0, BY1 - BY0, 31, WOODL, vertical=True); T.paste(b, panel, BX0, BY0)
    m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [SC.round().astype(np.int32)], False, 255, CH, cv2.LINE_AA)                      # 曲がった道
    m[:402] = 0
    cv2.fillPoly(m, [np.array([(XW0, ry(XW0) - CH), (RX1, ry(RX1) - CH), (RX1, ry(RX1)), (XW0, ry(XW0))], np.int32)], 255)   # 斜めの道
    for j in range(NK): cv2.rectangle(m, (int(GX[j] - GAP[j] / 2), int(ry(GX[j] - GAP[j] / 2)) - 4), (int(GX[j] + GAP[j] / 2), YB + 70), 255, -1)   # レーン
    cv2.rectangle(m, (150, YS + 6), (960, YS + 30), 255, -1)                                          # 下の口
    mf = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2); sh = cv2.GaussianBlur(np.roll(m, 7, 0).astype(np.float32) / 255, (0, 0), 5)
    dark = b * np.array([.50, .46, .42], np.float32); dark *= (.72 + .28 * sh)[..., None]            # ほりこみ：上のふちの影
    b = b * (1 - mf[..., None]) + dark * mf[..., None]
    for j in range(NK):                                                                              # 目もり（1枚ごとの高さ）
        x1 = int(GX[j] - GAP[j] / 2) - 8
        for n in range(1, PER_K + 1):
            y = int(yc(n - 1) - 12); cv2.line(b, (x1 - (16 if n % 4 == 0 else 9), y), (x1, y), (.36, .27, .18), 2, cv2.LINE_AA)
    return b
ST = static(); CAP = C.board(210, 96, 55, (np.array([.70, .54, .36], np.float32), np.array([.58, .42, .26], np.float32)))
GATE = C.board(820, 12, 57, (np.array([.62, .46, .30], np.float32), np.array([.52, .38, .24], np.float32)))
def coin_draw(buf, c, t):
    k = c["k"]; R = D[k] / 2
    if t < c["t0"]: return
    if t < c["td"]:
        p = TAB[k][0][min(len(TAB[k][0]) - 1, int((t - c["t0"]) / DT))]; T.blit(buf, FACE[k], p[0], p[1]); return
    if t < c["tl"]:
        u = t - c["td"]; x0 = TAB[k][0][-1][0]; x = x0 + (GX[k] - x0) * T.sstep(0, .2, u); y = c["ys"][min(len(c["ys"]) - 1, int(u / DT))]; T.blit(buf, FACE[k], x, y); return
    w = t - c["tl"]; y = yc(c["n"]); x = GX[k] + c["jit"]
    if t >= TOPEN:
        y += .5 * G * (t - TOPEN) ** 2
        if y > YS + 4: return
    if w < .14:                                                                                     # 着いて、立てかかる
        q = T.sstep(0, .14, w); f = FACE[k]; hh = max(4, int(f.shape[0] * (1 - (1 - SQ) * q))); sp = cv2.resize(f, (f.shape[1], hh), interpolation=cv2.INTER_AREA)
        T.blit(buf, sp, x, (y - R * .55) * (1 - q) + y * q); return
    ang = math.radians(7) * math.exp(-w / .16) * math.cos(c["ph"] + 2 * math.pi * (5 * w + 9 * w * w)) if w < .6 else 0.0
    if ang: T.paste_rot(buf, STK[k], x, y, ang)
    else: T.blit(buf, STK[k], x, y)
def frame_raw(t):
    buf = ST.copy()
    go = T.sstep(TOPEN - .12, TOPEN, t)
    if go < 1: T.paste(buf, GATE, 130 + int(900 * go), YB + 34)                                      # とめ板（開くときは横へ抜ける）
    for c in CS:
        if c["tl"] <= t: coin_draw(buf, c, t)
    for c in CS:
        if c["tl"] > t: coin_draw(buf, c, t)
    T.paste(buf, CAP, 195, 352)                                                                      # 出口のふた
    if t >= TOPEN: buf[YS + 30:BY1] = ST[YS + 30:BY1]
    done = sum(1 for c in CS if c["tl"] <= t)
    if TDONE + .2 < t < TOPEN + .25:
        al = min(1, (t - TDONE - .2) / .4) * (1 - T.sstep(TOPEN, TOPEN + .25, t)); yl = int(yc(PER_K - 1) - 16); lay = np.zeros((H, W), np.float32)
        cv2.line(lay, (int(GX[0] - 80), yl), (int(GX[-1] + 80), yl), 1.0, 2, cv2.LINE_AA); buf[:] = buf * (1 - lay[..., None] * .85 * al) + np.array([1.0, .84, .5], np.float32) * lay[..., None] * .85 * al
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 150), T.tr("4つの大きさのコインを", "Four sizes of coins,"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 232), T.tr("かたむけた板にすべらせると？", "sliding down a tilted board?"), 64, 980, INK)
        d.text((W / 2, 312), T.tr(f"仕分けた枚数 {done}／{NC}", f"Sorted {done} / {NC}"), font=T.fnt(42), fill=(232, 224, 210, 255), anchor="mm")
        if t < 3.5: cap = T.tr("曲がった道で、1枚ずつにほぐれる", "The winding path spreads them out")
        elif t < 9: cap = T.tr("小さい順に、合う口へ落ちる", "Each drops through the opening it fits")
        elif t < TDONE: cap = T.tr("大きいコインは、口をこえていく", "Bigger coins ride past the openings")
        elif t < TOPEN: cap = T.tr("8枚ずつ、同じ高さ", "8 each, all the same height")
        else: cap = T.tr("とめ板をぬくと、そろって落ちる", "Pull the stop: they drop together")
        T.fit_text(d, (W / 2, 1690), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1810), T.tr("板のかたむきと重力だけで動いています", "Moved only by the tilt and gravity"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=int(t * FPS))
F0 = None
def make_frame(fi):
    global F0
    t = fi / FPS; f = frame_raw(t)
    if t > DUR - .4:
        if F0 is None: F0 = frame_raw(0.0)
        a = (t - (DUR - .4)) / .4; f = (f.astype(np.float32) * (1 - a) + F0.astype(np.float32) * a).astype(np.uint8)
    return f
def tone(ci, k): tt = K.canon_tones(ci, 60, 96); return tt[min(len(tt) - 1, [8, 6, 4, 2][k])]      # 小さいコインほど高い
def audio(path):
    a = T.Audio(DUR + 3, mat="coin", max_same=5, window=.012)
    for (t, kind, k, v) in EV:
        pan = .15 + .7 * GX[k] / W
        if kind == "land": a.note(t, tone(chord_at(t), k), vel=.75, pan=pan, mat="coin")
        else: a.note(t, K.CANON[chord_at(t)][0] + 12, vel=.22 + .012 * v, pan=.3, mat="wood")
    a.note(TOPEN - .06, K.CANON[0][0], vel=.6, pan=.5, mat="wood")                                   # とめ板がぬける
    for n in range(PER_K):
        for k in range(NK): a.note(t_slot(n), tone(0, k), vel=.6, pan=.15 + .7 * GX[k] / W, mat="coin")   # 同じ段の4枚が、同時に下の口へ
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .03)
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_coinsort", exist_ok=True)
    print("道の時間", [round(len(TAB[k][0]) * DT, 2) for k in range(NK)], "そろう", round(TDONE, 2), "開く", round(TOPEN, 2), "長さ", round(DUR, 2))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_coinsort/s2", at=(3.0 / DUR, 8.0 / DUR, 14.0 / DUR, (TDONE + .8) / DUR, (TOPEN + .13) / DUR))); sys.exit()
    out = f"output/coinsort2_{T.LANG}.mp4"; audio("build_coinsort/a2.wav"); T.encode(NF, make_frame, "build_coinsort/a2.wav", out); print(out)
