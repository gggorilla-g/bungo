# coinnest.py — コインの仕分け「アリの巣のような分かれ方」の絵と音。物理は tools/coinnest_sim.py（python3 tools/coinnest_sim.py 19 20 .11 → build_coinsort/nest.npz）
#   80枚（4つの大きさ×20枚）がまざったまま流れこむ → くし（棒の列）の分かれ道が3つ → 4つの部屋にたまる → 底をぬくと、いっせいに落ちる（頭の絵にもどる）
#   音は、当たった瞬間に鳴る（コインどうし＝金属、板や棒＝木）。強さは当たりの強さ。高さはカノンの和音から、コインの大きさで決まる
#   種（seed）は、4つの部屋に1枚もまちがいなく入ったものを選んでいる（16通りのうち1通り。ほかは1〜9枚まざる）
#   python3 tools/coinnest.py stills ／ all → output/coinnest1_<ja|en>.mp4
import math, os, sys, wave
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import chordwood as C
import coinsort as S1
sys.argv, _argv = [sys.argv[0]], sys.argv
import coinnest_sim as N
sys.argv = _argv

W, H, FPS = T.W, T.H, T.FPS
Z = np.load("build_coinsort/nest.npz"); ORDER = Z["order"]; FR = Z["frames"]; HITS = Z["hits"]; TSET, TOPEN = float(Z["t_settle"]), float(Z["t_open"]); D = N.D; NK = 4; NC = len(ORDER)
DUR = len(FR) / 60 + .5; NF = int(round(DUR * FPS)); CHL = 2.4
def chord_at(t): return int(math.floor(t / CHL + 1e-6)) % 8
FACE = [S1.face(D[k], S1.METAL[k]) for k in range(NK)]
WOODL = (np.array([.84, .70, .50], np.float32), np.array([.74, .58, .38], np.float32)); WOODD = (np.array([.70, .54, .36], np.float32), np.array([.58, .42, .26], np.float32))
BX0, BX1, BY0, BY1 = 46, 1034, 392, 1600
def plank(b, a, c, th=14, seed=0):
    L = int(math.hypot(c[0] - a[0], c[1] - a[1])) + 4; pl = C.board(L, th, 60 + seed, WOODL); T.paste_rot(b, pl, (a[0] + c[0]) / 2, (a[1] + c[1]) / 2 + th / 2 - 1, math.atan2(c[1] - a[1], c[0] - a[0]))
def static():
    b = C.BG.copy(); T.paste(b, C.board(BX1 - BX0, BY1 - BY0, 31, WOODL, vertical=True), BX0, BY0)
    m = np.zeros((H, W), np.uint8); cv2.rectangle(m, (70, 415), (1010, 1556), 255, -1)
    mf = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2); sh = cv2.GaussianBlur(np.roll(m, 9, 0).astype(np.float32) / 255, (0, 0), 6)
    dark = b * np.array([.50, .45, .40], np.float32) * (.72 + .28 * sh)[..., None]; b = b * (1 - mf[..., None]) + dark * mf[..., None]
    for i, (a, c) in enumerate(N.SOLID[:10]):
        if abs(a[0] - c[0]) < 1: x = int(a[0]); pl = C.board(14, int(abs(c[1] - a[1])) + 6, 80 + i, WOODL, vertical=True); T.paste(b, pl, x - 7, int(min(a[1], c[1])))
        else: plank(b, a, c, seed=i)
    for c in N.COMB:                                                                 # くしの棒（真ちゅう）
        for x in c["xs"]:
            y = c["y"](x); cv2.circle(b, (int(x), int(y) + 2), 7, (.16, .12, .08), -1, cv2.LINE_AA); cv2.circle(b, (int(x), int(y)), 6, (.80, .66, .38), -1, cv2.LINE_AA); cv2.circle(b, (int(x) - 2, int(y) - 2), 2, (.95, .86, .62), -1, cv2.LINE_AA)
    return b
ST = static(); LIP = C.board(BX1 - BX0, 74, 55, WOODD); GATE = C.board(944, 16, 57, WOODD); FOOT = ST[1556:BY1].copy()
def in_room(i, p): return (not np.isnan(p[0])) and N.ROOM[ORDER[i]][0] < p[0] < N.ROOM[ORDER[i]][1] and p[1] > 1000
def frame_raw(t):
    buf = ST.copy(); fi = min(len(FR) - 1, int(t * 60)); P = FR[fi]; P0 = FR[max(0, fi - 1)]
    for i in range(NC):
        if np.isnan(P[i, 0]): continue
        f = FACE[ORDER[i]]
        if not np.isnan(P0[i, 0]) and abs(P[i] - P0[i]).max() > 5: T.blit_mb(buf, f, [(P0[i, 0] * (1 - s) + P[i, 0] * s, P0[i, 1] * (1 - s) + P[i, 1] * s) for s in (.55, .7, .85, 1.0)])
        else: T.blit(buf, f, float(P[i, 0]), float(P[i, 1]))
    go = T.sstep(TOPEN - .1, TOPEN + .05, t) if TOPEN else 0
    if go < 1: T.paste(buf, GATE, 68 + int(980 * go), 1540)
    T.paste(buf, LIP, BX0, 345); buf[:345] = ST[:345]; buf[1556:BY1] = FOOT; buf[BY1:] = ST[BY1:]
    done = sum(1 for i in range(NC) if in_room(i, P[i])) if t < TOPEN else NC
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 140), T.tr(f"まざった{NC}枚のコインが", f"{NC} mixed coins,"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 222), T.tr("分かれ道で、分かれていく", "splitting at every fork"), 64, 980, INK)
        d.text((W / 2, 300), T.tr(f"部屋に入った枚数 {done}／{NC}", f"In their rooms {done} / {NC}"), font=T.fnt(42), fill=(232, 224, 210, 255), anchor="mm")
        if t < 2.4: cap = T.tr("大きさは4つ。まざったまま流す", "Four sizes, all mixed together")
        elif t < 6: cap = T.tr("棒の間を通れるコインだけ、下へ落ちる", "Only coins that fit between the pins drop")
        elif t < TSET - 1: cap = T.tr("分かれ道は3つ、行き先は4つ", "Three forks, four rooms")
        elif t < TOPEN: cap = T.tr("大きさごとに、分かれた", "Sorted by size")
        else: cap = T.tr("底をぬくと、いっせいに落ちる", "Pull the floor: they all drop")
        T.fit_text(d, (W / 2, 1700), cap, 54, 980, (255, 226, 150, 255))
        T.fit_text(d, (W / 2, 1812), T.tr("重力と、ぶつかり合いだけで動いています", "Moved only by gravity and collisions"), 32, 980, (190, 178, 160, 255), bold=False)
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
    for (t, kind, imp, x, cc) in HITS:
        if t >= DUR - .1: continue
        v = round(min(.36, .06 + imp / 3000) / .03) * .03; k = int(kind) if kind >= 0 else 1
        if cc > .5: a.note(float(t), tone(chord_at(t), k) + 12, vel=v * .8, pan=.15 + .7 * x / W, mat="coin")
        else: a.note(float(t), tone(chord_at(t), k) - 12, vel=v, pan=.15 + .7 * x / W, mat="wood")
    a.note(TOPEN - .05, K.CANON[chord_at(TOPEN)][0], vel=.6, pan=.5, mat="wood")
    ch = [(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON]; under = K.pad(ch, CHL, DUR + 3, .03)
    a.write(path, room=(.12, .9), under=under)
    w = wave.open(path); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, c) / 32768; w.close()
    N0 = int(DUR * T.SR); tail = x[N0:].copy(); x = x[:N0].copy(); k = min(len(tail), N0); x[:k] += tail[:k]
    x *= .92 / max(.92, float(np.abs(x).max()))
    w = wave.open(path, "wb"); w.setnchannels(c); w.setsampwidth(2); w.setframerate(T.SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    print("コイン", NC, "おさまる", round(TSET, 2), "開く", round(TOPEN, 2), "長さ", round(DUR, 2), "当たり", len(HITS))
    if cmd == "stills": print(T.stills(NF, make_frame, "build_coinsort/n", at=(1.5 / DUR, 4.0 / DUR, 7.0 / DUR, 10.0 / DUR, (TSET + .6) / DUR, (TOPEN + .2) / DUR))); sys.exit()
    out = f"output/coinnest1_{T.LANG}.mp4"; audio("build_coinsort/an.wav"); T.encode(NF, make_frame, "build_coinsort/an.wav", out); print(out)
