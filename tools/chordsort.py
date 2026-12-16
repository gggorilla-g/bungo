# chordsort.py — カノンボールの新作「並べかえ」（持ち主 12/16「カノンボール新作」「飽きが来ないように」）。ゲーム「カノンの玉ならべ」と同じ題材
#   chordwood1 の決まり（10個、18秒に 12〜21回、同じ重力、木・竹・空洞の木の音）はそのまま。変えるのは「並び順」だけ
#   きまりは1つ：となりより高くはねる玉が右にいたら、入れかえる（左から順にくり返す＝バブルソート）。入れかえは高さの比較だけで決まる
#   並び終えたら：左から順に柱のてっぺんへ上がって1音ずつ → 高い玉から放して全部が同じ瞬間に着地 → いつもの波 → 18秒後にまたそろう
#   はじめも終わりも「全部が板の上」。終わりの0.3秒ではじめの絵に溶かしてループ
#   python3 tools/chordsort.py stills ／ all → output/chordsort1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, PER, HT, G, XL, DX, PADY, RB = C.NB, C.CYC, C.PER, C.HT, C.G, C.XL, C.DX, C.PADY, C.RB
CHL = CYC / 8; CMP = .42; SW = .52; T1 = 1.2                             # 比べる間かく、入れかえの時間、比べはじめ

def plan(seed):
    """はじめの並びと、比べる・入れかえるの予定。order[s]＝場所 s にいる玉（0＝いちばん高い）"""
    rng = np.random.default_rng(seed); o = list(rng.permutation(NB)); start = o[:]; ev = []; t = T1; n = NB
    while True:
        sw = False
        for a in range(n - 1):
            do = o[a] > o[a + 1]; ev.append((t, a, do)); t += CMP
            if do: o[a], o[a + 1] = o[a + 1], o[a]; sw = True
        n -= 1
        if not sw or n < 2: break
    return start, ev
best = None
for sd in range(400):                                                   # 入れかえが 14〜18回、比べる回数が少なめの並びをさがす（長すぎず、短すぎず）
    st, ev = plan(sd); ns = sum(e[2] for e in ev)
    if 14 <= ns <= 18 and st[0] != 0 and (best is None or len(ev) < len(best[1])): best = (st, ev, sd)
START, EV, SEED = best; NSW = sum(e[2] for e in EV); TS = EV[-1][0] + SW
TURN0 = TS + .5; LAND = TURN0 + NB * .11 + .35 + PER[0] / 2; DUR = LAND + CYC; NF = int(round(DUR * FPS))
def ease(a): a = min(1, max(0, a)); return 4 * a ** 3 if a < .5 else 1 - (-2 * a + 2) ** 3 / 2
def slots(t):
    """玉ごとの場所（小数）と、いまの order"""
    o = START[:]; pos = {k: float(s) for s, k in enumerate(o)}
    for (te, a, do) in EV:
        if te > t: break
        if do:
            e = ease((t - te) / SW); ka, kb = o[a], o[a + 1]; pos[ka] += e; pos[kb] -= e; o[a], o[a + 1] = kb, ka
    return pos, o
def state(k, t):
    """玉 k の高さ・着地からの時間・演出の輪"""
    P = PER[k]
    if t >= LAND: ph = (t - LAND) % P; return .5 * G * ph * (P - ph), ph, 0.0
    turn = TURN0 + k * .11; ph = t % P; y = .5 * G * ph * (P - ph)
    if t < turn: return y, ph, 0.0
    ph0 = turn % P; y0 = .5 * G * ph0 * (P - ph0); a = min(1, (t - turn) / .16); y = y0 + (HT[k] - y0) * (1 - (1 - a) ** 2); rel = LAND - P / 2
    if t > rel: y = max(0.0, HT[k] - .5 * G * (t - rel) ** 2)
    return y, 9.0, max(0.0, 1 - (t - turn) / .45)
def chord_at(t): return int(math.floor(((t - LAND) if t >= LAND else t) / CHL + 1e-6)) % 8
def landings():
    ev = []                                                              # (時刻, 玉, 種類)。種類 0＝着地、1＝演出で上がった音、2＝同時の着地
    for k in range(NB):
        P = PER[k]; turn = TURN0 + k * .11; m = 0
        while m * P < turn - 1e-6: ev.append((m * P, k, 0)); m += 1
        ev.append((turn, k, 1)); ev.append((LAND, k, 2)); m = 1
        while LAND + m * P < DUR - .05: ev.append((LAND + m * P, k, 0)); m += 1
    return sorted(ev)
LEV = landings()
RING = T.glow(60)
def frame_raw(t):
    buf = C.BG.copy(); pos, o = slots(t); X = {k: XL + (pos[k] + .5) * DX for k in range(NB)}; ST = {k: state(k, t) for k in range(NB)}
    for k in range(NB):
        pl = C.PILLAR[k]; T.paste(buf, pl, int(X[k] - pl.shape[1] / 2), int(PADY - pl.shape[0]), .26)
    order = sorted(range(NB), key=lambda k: X[k]); y0 = int(PADY - C.HMAX - 90); lm = np.zeros((PADY + 30 - y0, W), np.uint8)
    pts = np.array([[X[k] * 16, (PADY - ST[k][0] - RB - y0) * 16] for k in order], np.float64).round().astype(np.int32)
    done = t >= TS; glow = 1.0 if TS <= t < LAND + 2.5 else 0.0
    cv2.polylines(lm, [pts], False, 255, 3 if not done else 4, cv2.LINE_AA, 4); lf = lm.astype(np.float32) / 255; lg = cv2.GaussianBlur(lf, (0, 0), 7 + 2 * glow)
    LC = C.LCOL if not glow else np.array([1.0, .86, .55], np.float32)
    reg = buf[y0:PADY + 30]; reg[:] = 1 - (1 - reg) * (1 - (lg * (.34 + .12 * glow))[..., None] * LC); reg[:] = reg * (1 - (lf * .82)[..., None]) + LC * (lf * .82)[..., None]
    cmp_ = [e for e in EV if e[0] <= t < e[0] + CMP]                     # いま比べている2つ（板の下に細い線）
    if cmp_ and t < TS:
        a = cmp_[-1][1]; xa, xb = XL + (a + .5) * DX, XL + (a + 1.5) * DX; col = (1.0, .84, .5) if cmp_[-1][2] else (.75, .68, .58)
        cv2.line(buf, (int(xa - 30), PADY + 58), (int(xb + 30), PADY + 58), col, 4, cv2.LINE_AA)
        for xx in (xa - 30, xb + 30): cv2.line(buf, (int(xx), PADY + 46), (int(xx), PADY + 58), col, 4, cv2.LINE_AA)
    for k in order:
        y, e_, ring = ST[k]; x = X[k]; dip = 6 * math.exp(-e_ / .07) * math.sin(math.pi * min(1, e_ / .14)) if e_ < .4 else 0.0
        if e_ < .6: T.add_glow(buf, C.GL, x, PADY + 6 + dip, C.col(k), .2 * math.exp(-e_ / .16))
        T.paste(buf, C.PAD[k], int(x - C.PAD[k].shape[1] / 2), int(PADY + dip))
        kq = 1 - .16 * math.exp(-e_ / .045) if e_ < .25 else 1.0; sp = C.SPR[k] if kq > .995 else C.squash(C.SPR[k], kq)
        if ring > 0: T.add_glow(buf, RING, x, PADY - y - RB, (255, 214, 128), .5 * ring)
        T.add_glow(buf, C.GLS, x, PADY + dip - y - RB, C.col(k), .10); T.blit(buf, sp, x, PADY + dip - y - sp.shape[0] / 2 + 4)
    nsw = sum(1 for e in EV if e[2] and e[0] <= t)
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("カノン進行のボールを", "Pachelbel's Canon balls,"), 66, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("高い順に並べかえると？", "sorted from tallest to shortest?"), 66, 980, INK)
        sub = T.tr(f"入れかえ {nsw}回", f"Swaps {nsw}") if t < LAND else T.tr(f"入れかえ {NSW}回で、ならんだ", f"Sorted in {NSW} swaps")
        d.text((W / 2, 344), sub, font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        if t < T1 + .2: cap = T.tr("ばらばらの順で、はねている", "Bouncing in a random order")
        elif t < TS: cap = T.tr("となりより高ければ、入れかえる", "Taller than its neighbor? Swap.")
        elif t < TURN0 + NB * .11 + .2: cap = T.tr("ならんだ", "Sorted")
        elif t < LAND + 3.5: cap = T.tr("全部、同時に着地", "All land at the same instant")
        elif LAND + 8.7 <= t < LAND + 10.6: cap = T.tr("1つおきに、そろった", "Every other ball lines up")
        elif t >= DUR - 2.2: cap = T.tr("18秒後、またそろう", "18 seconds later, together again")
        else: cap = T.tr("左から 12回、13回 … 21回はねる", "From left: 12, 13 … 21 bounces")
        T.fit_text(d, (W / 2, 1640), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1790), T.tr("きまりは1つ。高さをくらべて、高い方を左へ", "One rule: compare heights, taller goes left"), 32, 980, (190, 178, 160, 255), bold=False)
    return T.to_frame(buf, draw, grain=int(t * FPS))
F0 = None
def make_frame(fi):
    global F0
    t = fi / FPS; f = frame_raw(t)
    if t > DUR - .3:                                                     # 終わりを、はじめの絵に溶かす（ループ）
        if F0 is None: F0 = frame_raw(0.0)
        a = (t - (DUR - .3)) / .3; f = (f.astype(np.float32) * (1 - a) + F0.astype(np.float32) * a).astype(np.uint8)
    return f
def audio(path):
    a = T.Audio(DUR + 3, mat="wood", max_same=6, window=.012)
    for (t, k, kind) in LEV:
        pos, _ = slots(t); pan = .15 + .7 * pos[k] / (NB - 1); ci = 0 if kind else chord_at(t)
        a.note(t, C.tones(ci)[k], vel=(.62 + .25 * (1 - k / NB)) * (1.1 if kind == 1 else 1), pan=pan, mat=C.MATS3[k % 3])
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; n1 = int(T.SR * LAND)
    u1 = K.pad(ch, CHL, LAND + .5, .035)[:n1]; u1[-int(.4 * T.SR):] *= np.linspace(1, 0, int(.4 * T.SR), dtype=np.float32)
    under = np.concatenate([u1, K.pad(ch, CHL, CYC + 3.5, .035)])[: int(T.SR * (DUR + 3))]
    a.write(path, room=(.14, 1.1), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]   # 終わりの響きを頭に重ねる
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    return path
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_chordsort", exist_ok=True)
    print("並び", START, "比べる", len(EV), "入れかえ", NSW, "ならぶ", round(TS, 2), "同時着地", round(LAND, 2), "長さ", round(DUR, 2))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_chordsort/s", at=(.001, 4 / DUR, (TS - .5) / DUR, (TURN0 + .8) / DUR, (LAND + .05) / DUR, (LAND + 9.2) / DUR))); sys.exit()
    out = f"output/chordsort1_{T.LANG}.mp4"; audio("build_chordsort/a.wav"); T.encode(NF, make_frame, "build_chordsort/a.wav", out); print(out)
