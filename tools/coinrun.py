# coinrun.py — コインの仕分け「決まった通り道を、シャーッと流れて分かれる」（持ち主 12/16「通路が決まっててしゃしゃしゃしゃー！っていくイメージ」「アリの巣みたいな別れ方」）
#   これまで：coinsort2（1枚ずつ・おそい）→ coinsort3（広い板でじゃらじゃら）→ coinnest（棒の分かれ道、まばら）。どれもイメージとちがった
#   今回：ほりこんだ細い通り道が、アリの巣のように下へ枝分かれする。コインは1列で、ほぼくっついたまま速く流れる
#     ・分かれ道では、細い方の道に入れる大きさのコインだけがそちらへ落ちる（道の幅＝ふるい）。分かれ道は3つ、行き先は4つ
#     ・行き先で立てかけた山になり、30枚ずつで同じ高さ → とめ板をぬくと、そろって下の口へ
#   速さ：道の向きの重力成分で加速、速さに比例する抵抗（v' = G・下向き成分 − c・v）。コインどうしが重ならない間かくで流す（計算で確かめる）
#   python3 tools/coinrun.py stills ／ all → output/coinrun1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C
import coinsort as S1

W, H, FPS = T.W, T.H, T.FPS
NK, PER_K = 4, 30; NC = NK * PER_K; D = [62, 76, 90, 106]; METAL = S1.METAL; G, CD = 4000.0, 2.0; DT = 1 / 480
LX = [150, 400, 650, 900]; YL = 1130; YB, PITCH, YS, SQ = 1490, 9, 1548, .46
def chaikin(p, n=4):
    p = np.asarray(p, np.float64)
    for _ in range(n):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): q += [a * .75 + b * .25, a * .25 + b * .75]
        p = np.array(q + [p[-1]])
    return p
MAIN = [(540, 330), (540, 470), (420, 560), (530, 650), (520, 720)]                       # 入口から分かれ道1まで
BR = {"S": [(520, 720), (370, 800), (310, 880), (300, 960)], "B": [(520, 720), (700, 800), (770, 880), (760, 960)],   # 小さい2種類／大きい2種類
      0: [(300, 960), (180, 1040), (150, 1090), (150, YL)], 1: [(300, 960), (380, 1040), (400, 1090), (400, YL)],
      2: [(760, 960), (670, 1040), (650, 1090), (650, YL)], 3: [(760, 960), (880, 1040), (900, 1090), (900, YL)]}
WID = {"M": D[3] + 14, "S": D[1] + 12, "B": D[3] + 14, 0: D[0] + 12, 1: D[1] + 12, 2: D[2] + 12, 3: D[3] + 14}   # 道の幅：細い道には小さいコインしか入れない
def route(k): return np.vstack([chaikin(MAIN), chaikin(BR["S" if k < 2 else "B"])[1:], chaikin(BR[k])[1:]])
def table(k):
    P = route(k); seg = np.diff(P, axis=0); L = np.hypot(seg[:, 0], seg[:, 1]); cum = np.concatenate([[0], np.cumsum(L)]); pts = []; s = 0.0; v = 900.0; marks = []
    f1 = cum[len(chaikin(MAIN)) - 1]; f2 = cum[len(chaikin(MAIN)) + len(chaikin(BR["S"])) - 2]
    while s < cum[-1]:
        i = min(len(L) - 1, int(np.searchsorted(cum, s, "right") - 1)); p = P[i] + seg[i] * ((s - cum[i]) / L[i]); pts.append((p[0], p[1], v))
        v += (G * seg[i][1] / L[i] - CD * v) * DT; s2 = s + v * DT
        for fm in (f1, f2):
            if s < fm <= s2: marks.append(len(pts) * DT)
        s = s2
    return np.array(pts, np.float32), marks
TAB = [table(k) for k in range(NK)]
VMIN = min(float(TAB[k][0][:, 2].min()) for k in range(NK))
rng = np.random.default_rng(5); ORDER = []
for blk in range(PER_K): b = list(range(NK)); rng.shuffle(b); ORDER += b
def yc(n): return YB - n * PITCH
def plan():
    cs = []; cnt = [0] * NK; ev = []; t0 = 0.0
    for n, k in enumerate(ORDER):
        if n: t0 += (D[ORDER[n - 1]] / 2 + D[k] / 2 + 8) / VMIN                            # 前のコインと重ならない間かく（いちばんおそい所でも）
        pts, marks = TAB[k]; td = t0 + len(pts) * DT; R = D[k] / 2
        for m in marks: ev.append((t0 + m, "fork", k))
        y = float(pts[-1][1]); vy = float(pts[-1][2]); u = 0.0; ys = [y]; tgt = yc(cnt[k]) - R * .55
        while y < tgt: vy += (G - CD * vy) * DT; y += vy * DT; u += DT; ys.append(y)
        cs.append(dict(k=k, t0=t0, td=td, tl=td + u, ys=np.array(ys, np.float32), n=cnt[k], ph=float(rng.uniform(0, 6.28)), jit=float(rng.uniform(-1.5, 1.5))))
        ev.append((td + u, "land", k)); cnt[k] += 1
    return cs, sorted(ev)
CS, EV = plan(); TDONE = max(c["tl"] for c in CS); TOPEN = TDONE + 1.2
def t_slot(n): return TOPEN + math.sqrt(2 * (YS - yc(n)) / G)
DUR = t_slot(PER_K - 1) + 1.5; NF = int(round(DUR * FPS)); CHL = 2.4
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8
def pos(c, t):
    k = c["k"]
    if t < c["t0"]: return None
    if t < c["td"]: p = TAB[k][0][min(len(TAB[k][0]) - 1, int((t - c["t0"]) / DT))]; return float(p[0]), float(p[1])
    if t < c["tl"]: return float(LX[k]), float(c["ys"][min(len(c["ys"]) - 1, int((t - c["td"]) / DT))])
    return None
def check():
    """となりどうしのコインが重ならないことを、全部の時刻で確かめる"""
    worst = 1e9
    for a, b in zip(CS[:-1], CS[1:]):
        for t in np.arange(b["t0"], min(a["tl"], b["tl"]), 1 / 120):
            pa, pb = pos(a, t), pos(b, t)
            if pa and pb: worst = min(worst, math.hypot(pa[0] - pb[0], pa[1] - pb[1]) - D[a["k"]] / 2 - D[b["k"]] / 2)
    return worst

# ---------- 絵 ----------
FACE = [S1.face(D[k], METAL[k]) for k in range(NK)]
def stacked(k):
    f = FACE[k]; w = f.shape[1]; h = int(f.shape[0] * SQ); fe = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); out = np.zeros((h + 5, w, 4), np.float32)
    ed = fe.copy(); ed[..., :3] *= .60; out[5:5 + h] = ed; a = fe[..., 3:4]; out[:h] = out[:h] * (1 - a) + fe * a; return out
STK = [stacked(k) for k in range(NK)]
WOODL = (np.array([.84, .70, .50], np.float32), np.array([.74, .58, .38], np.float32)); WOODD = (np.array([.70, .54, .36], np.float32), np.array([.58, .42, .26], np.float32))
BX0, BX1, BY0, BY1 = 46, 1034, 392, 1600
def static():
    b = C.BG.copy(); T.paste(b, C.board(BX1 - BX0, BY1 - BY0, 31, WOODL, vertical=True), BX0, BY0); m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [chaikin(MAIN).round().astype(np.int32)], False, 255, WID["M"], cv2.LINE_AA)
    for key, pts in BR.items(): cv2.polylines(m, [chaikin(pts).round().astype(np.int32)], False, 255, WID[key], cv2.LINE_AA)
    for k in range(NK): cv2.rectangle(m, (int(LX[k] - WID[k] / 2), YL - 4), (int(LX[k] + WID[k] / 2), YB + 66), 255, -1)
    cv2.rectangle(m, (90, YS + 8), (990, YS + 30), 255, -1); m[:402] = 0
    mf = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2); sh = cv2.GaussianBlur(np.roll(m, 7, 0).astype(np.float32) / 255, (0, 0), 5)
    dark = b * np.array([.48, .43, .39], np.float32) * (.72 + .28 * sh)[..., None]; b = b * (1 - mf[..., None]) + dark * mf[..., None]
    for k in range(NK):
        x1 = int(LX[k] - WID[k] / 2) - 8
        for n in range(5, PER_K + 1, 5):
            y = int(yc(n - 1) - 10); cv2.line(b, (x1 - (18 if n % 10 == 0 else 10), y), (x1, y), (.36, .27, .18), 2, cv2.LINE_AA)
    return b
ST = static(); LIP = C.board(BX1 - BX0, 74, 55, WOODD); GATE = C.board(900, 12, 57, WOODD)
def frame_raw(t):
    buf = ST.copy(); go = T.sstep(TOPEN - .12, TOPEN, t)
    if go < 1: T.paste(buf, GATE, 90 + int(960 * go), YB + 30)
    for c in CS:                                                                             # 山（下から順に）
        if c["tl"] > t: continue
        k = c["k"]; R = D[k] / 2; w = t - c["tl"]; y = yc(c["n"]); x = LX[k] + c["jit"]
        if t >= TOPEN:
            y += .5 * G * (t - TOPEN) ** 2
            if y > YS + 4: continue
        if w < .08:
            q = T.sstep(0, .08, w); f = FACE[k]; hh = max(4, int(f.shape[0] * (1 - (1 - SQ) * q))); T.blit(buf, cv2.resize(f, (f.shape[1], hh), interpolation=cv2.INTER_AREA), x, (y - R * .55) * (1 - q) + y * q); continue
        ang = math.radians(5) * math.exp(-w / .12) * math.cos(c["ph"] + 2 * math.pi * (7 * w + 10 * w * w)) if w < .4 else 0.0
        if ang: T.paste_rot(buf, STK[k], x, y, ang)
        else: T.blit(buf, STK[k], x, y)
    for c in CS:                                                                             # 流れているコイン（速いので、動いた分だけ流して描く）
        p = pos(c, t)
        if p is None: continue
        q = [pos(c, t - s / FPS) for s in (.45, .3, .15)]; pts = [x for x in q if x] + [p]
        if len(pts) > 1: T.blit_mb(buf, FACE[c["k"]], pts)
        else: T.blit(buf, FACE[c["k"]], p[0], p[1])
    T.paste(buf, LIP, BX0, 345); buf[:345] = ST[:345]
    if t >= TOPEN: buf[YS + 30:BY1] = ST[YS + 30:BY1]
    done = sum(1 for c in CS if c["tl"] <= t)
    if TDONE + .15 < t < TOPEN + .25:
        al = min(1, (t - TDONE - .15) / .35) * (1 - T.sstep(TOPEN, TOPEN + .25, t)); yl = int(yc(PER_K - 1) - 14); lay = np.zeros((H, W), np.float32)
        cv2.line(lay, (LX[0] - 70, yl), (LX[-1] + 80, yl), 1.0, 2, cv2.LINE_AA); buf[:] = buf * (1 - lay[..., None] * .85 * al) + np.array([1.0, .84, .5], np.float32) * lay[..., None] * .85 * al
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 140), T.tr(f"まざった{NC}枚のコインが", f"{NC} mixed coins,"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 222), T.tr("分かれ道で、分かれていく", "splitting at every fork"), 64, 980, INK)
        d.text((W / 2, 300), T.tr(f"仕分けた枚数 {done}／{NC}", f"Sorted {done} / {NC}"), font=T.fnt(42), fill=(232, 224, 210, 255), anchor="mm")
        if t < 2.2: cap = T.tr("大きさは4つ。1列で流れこむ", "Four sizes, in a single stream")
        elif t < 5.5: cap = T.tr("細い道には、小さいコインしか入れない", "Only small coins fit the narrow paths")
        elif t < TDONE: cap = T.tr("分かれ道は3つ、行き先は4つ", "Three forks, four lanes")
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
    for (t, kind, k) in EV:
        if kind == "land": a.note(t, tone(chord_at(t), k), vel=.5, pan=.15 + .7 * LX[k] / W, mat="coin")
        else: a.note(t, tone(chord_at(t), k) - 12, vel=.16, pan=.5, mat="wood")            # 分かれ道で壁に当たる
    a.note(TOPEN - .06, K.CANON[0][0], vel=.6, pan=.5, mat="wood")
    for n in range(PER_K):
        for k in range(NK): a.note(t_slot(n), tone(0, k), vel=.34, pan=.15 + .7 * LX[k] / W, mat="coin")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .03)
    a.write(path, room=(.12, .9), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_coinsort", exist_ok=True)
    print("いちばんおそい速さ", round(VMIN), "流し終わり", round(CS[-1]["t0"], 2), "そろう", round(TDONE, 2), "長さ", round(DUR, 2), "となりとのすき間の最小", round(check(), 1))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_coinsort/r", at=(.6 / DUR, 2.0 / DUR, 5.0 / DUR, 9.0 / DUR, (TDONE + .6) / DUR, (TOPEN + .15) / DUR))); sys.exit()
    out = f"output/coinrun1_{T.LANG}.mp4"; audio("build_coinsort/ar.wav"); T.encode(NF, make_frame, "build_coinsort/ar.wav", out); print(out)
