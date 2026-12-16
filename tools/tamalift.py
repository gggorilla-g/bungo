# tamalift.py — 玉のリフトが、びんを線までいっぱいにする（backlog の AV。元の動画にそろえる）
#   元：5W2dXWz42Sg「Ball Lift Fills the Jar to the Line」（Simulation Kaka、12/16 に 2.9万回／3日、登録181人、46秒）。12/16 にコマを全部見た。
#   元の見せ方：青みがかった灰色の地。左に縦のリフト（黄色い板が玉を上へ運ぶ）。上からジグザグの黒い管が右下へ下り、右下の空のびんへ玉が落ちる。
#              左下の黒い箱に色の玉の山。山が減り、リフトと管が玉で埋まり、びんがたまる。びんに白い点線と「FILL LINE」。最後は線ぴったりで止まる。見出しの字は無い。
#   ここで決めた所：箱とびんの中の玉は物理の計算（pymunk）。リフトと管の中は、決まった速さで道にそって進む。線の高さは、ぜんぶ入ったあとの山の高さ（計算してから線を引く）
#   音：リフトの板が玉をすくった瞬間（小さく）と、玉がびんに落ちた瞬間（0.2 秒ごとにまとめて1打）。和音はカノン進行。材質は MAT
#   python3 tools/tamalift.py [sim|info|stills|all]     LANG_OUT=en で英語（線の字だけ変わる）
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "wood")
RB = 6.5; N = int(os.environ.get("NB", "1150"))
SX0, SX1 = 58.0, 122.0; LTOP, LBOT = 150.0, 1700.0                            # リフトの筒（左右）、上と下
HX1 = 640.0; HY0 = 1200.0                                                     # 箱の右はし、上
JX0, JX1, JY0, JY1 = 668.0, 972.0, 1040.0, 1756.0                             # びんの内のり
PATH = np.array([(90, 150), (960, 290), (986, 322), (960, 354), (190, 520), (164, 552), (190, 584), (960, 760), (986, 796), (960, 832), (850, 850), (820, 884), (820, 1050)], float)
SEG = np.hypot(*np.diff(PATH, axis=0).T); CUM = np.concatenate([[0], np.cumsum(SEG)]); PLEN = CUM[-1]
VL, VT = 400.0, 350.0; PP = .25; CAP = int(os.environ.get("CAP", "9"))        # リフトの速さ、管の中の速さ、板が来る間かく（秒）、板1枚に乗る数
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build_tamalift", "sim.npz")
def path_at(s, off):
    i = int(min(len(SEG) - 1, np.searchsorted(CUM, s, "right") - 1)); f = (s - CUM[i]) / SEG[i]; a, b = PATH[i], PATH[i + 1]; d = (b - a) / SEG[i]
    return a[0] + (b[0] - a[0]) * f - d[1] * off, a[1] + (b[1] - a[1]) * f + d[0] * off

def simulate():
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, 1600); sp.iterations = 10; rng = np.random.default_rng(5)
    def seg(a, b, r=4):
        s = pymunk.Segment(sp.static_body, a, b, r); s.elasticity = .15; s.friction = .08; sp.add(s); return s
    seg((HX1, 1690), (SX0, 1756)); seg((HX1, HY0 - 200), (HX1, 1690)); seg((SX0, 1640), (SX0, 1760)); seg((SX0, 1650), (SX1, 1650)); seg((SX1 + 3, HY0 - 200), (SX1 + 3, 1688))   # 箱の床・右の壁・筒の底
    gate = seg((SX1 + 3, 1680), (SX1 + 3, 1760))
    seg((JX0 - 8, JY0 - 300), (JX0 - 8, JY1), 8); seg((JX1 + 8, JY0 - 300), (JX1 + 8, JY1), 8); seg((JX0 - 8, JY1 + 14), (JX1 + 8, JY1 + 14), 14)
    bodies = []
    rad = rng.uniform(5.4, 7.4, N)                                            # 玉の大きさを少しずつ変える（きれいに並びすぎない）
    def add(x, y, i, vy=0.0, vx=25.0):
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, rad[i])); b.position = (x, y); b.velocity = (rng.normal(0, vx), vy); s = pymunk.Circle(b, rad[i]); s.elasticity = .1; s.friction = .03; sp.add(b, s); return b, s
    k = 0; y = 1670.0
    while k < N:
        for x in np.arange(SX1 + 22, HX1 - 12, 13.6):
            if k < N: bodies.append(add(x + rng.uniform(-1, 1), y, k)); k += 1
        y -= 13.2
    for _ in range(360): sp.step(1 / 120)                                     # 山を落ち着かせる
    sp.remove(gate)
    mode = np.zeros(N, int)       # 0 箱の中／1 リフト／2 管／3 びん
    t1 = np.zeros(N); slot = np.zeros((N, 2)); t2 = np.zeros(N); off = np.zeros(N); col = rng.integers(0, 6, N)
    frames = []; scoop = []; land = []; fi = 0; nextp = PP; tdone = None
    while True:
        t = fi / FPS
        for _ in range(2): sp.step(1 / (FPS * 2))
        while t >= nextp:                                                      # 板が底に来た：筒の底の玉をすくう
            cand = [i for i in range(N) if mode[i] == 0 and bodies[i][0].position.x < SX1 + 1]
            cand.sort(key=lambda i: bodies[i][0].position.y); took = cand[:CAP]
            for q, i in enumerate(took):
                sp.remove(*bodies[i]); mode[i] = 1; t1[i] = nextp; slot[i] = (SX0 + 9 + (q % 5) * 11.5 + rng.uniform(-1, 1), -RB - 2 - (q // 5) * 12.5)
            if took: scoop.append((nextp, len(took)))
            nextp += PP
        pos = np.zeros((N, 2), np.float32)
        for i in range(N):
            if mode[i] == 1:
                y = LBOT - VL * (t - t1[i])
                if y <= LTOP: mode[i] = 2; t2[i] = t + rng.uniform(0, PP); off[i] = rng.uniform(-13, 13)
                else: pos[i] = (slot[i][0], y + slot[i][1])
            if mode[i] == 2:
                s = VT * (t - t2[i])
                if s < 0: pos[i] = (slot[i][0], LTOP + slot[i][1] * 0 - 2)
                elif s >= PLEN:
                    x, y = path_at(PLEN - .01, off[i]); bodies[i] = add(x, y + (s - PLEN), i, 420.0, 110.0); mode[i] = 3; land.append(t)
                else: pos[i] = path_at(s, off[i])
            if mode[i] in (0, 3): p = bodies[i][0].position; pos[i] = (p.x, p.y)
        frames.append(pos); fi += 1
        if tdone is None and (mode == 3).all(): tdone = t
        if tdone is not None and t > tdone + 2.6: break
        if t > 80: break
        if fi % 300 == 0: print(round(t, 1), np.bincount(mode, minlength=4), flush=True)
    F = np.array(frames); last = F[-1]; inj = last[:, 0] > JX0
    tops = [last[inj & (np.abs(last[:, 0] - x) < 12)][:, 1].min() for x in np.arange(JX0 + 14, JX1 - 13, 12)]; line = float(np.median(tops)) - RB
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, F=np.clip(F, -100, 2500).astype(np.float16), rad=rad, col=col, scoop=np.array(scoop), land=np.array(land), line=line, tdone=tdone or -1, spread=float(np.max(tops) - np.min(tops)))
if not os.path.exists(CACHE) or (len(sys.argv) > 1 and sys.argv[1] == "sim"): simulate()
Z = np.load(CACHE); F = Z["F"].astype(np.float32); COLI = Z["col"]; RAD = Z["rad"]; SCOOP, LAND, LINE, TDONE = Z["scoop"], Z["land"], float(Z["line"]), float(Z["tdone"])
NF = len(F) - 1; DUR = NF / FPS

# ---------- 音 ----------
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4, max_same=2); n = 0
    for k, (t, c) in enumerate(SCOOP):
        if k % 2 == 0: A.hit(float(t), .08 + .1 * (k // 2 % 3), vel=.26)
    for b in np.arange(0, DUR, .2):
        m = (LAND >= b) & (LAND < b + .2); c = int(m.sum())
        if c: A.hit(float(LAND[m][0]), .35 + .6 * ((n * 3) % 8) / 8, vel=min(.9, .42 + .2 * math.log10(c + 1))); n += 1
    return A.write(path, target_rms=.18)

# ---------- 絵 ----------
BCOL = [(.96, .45, .62), (.98, .66, .30), (.95, .86, .40), (.45, .85, .55), (.42, .70, .96), (.74, .52, .94)]
def build_static():
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; xx = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    buf = (np.array([.27, .30, .37], np.float32) * (1 - .45 * yy) * (1.05 - .25 * np.abs(xx - .45))).astype(np.float32) + np.zeros((H, W, 3), np.float32)
    def rect(x0, y0, x1, y1, c): buf[int(y0):int(y1), int(x0):int(x1)] = c
    dark = (.045, .05, .065)
    cv2.polylines(buf, [(PATH * 16).round().astype(np.int32)], False, dark, 46, cv2.LINE_AA, 4)                 # 管
    cv2.fillPoly(buf, [np.array([(SX1, HY0), (HX1, HY0), (HX1, 1696), (SX1, 1756)], np.int32)], dark)           # 箱
    rect(SX0 - 4, LTOP - 24, SX1 + 4, 1762, dark)                                                               # リフトの筒
    cv2.rectangle(buf, (int(JX0 - 8), int(JY0 - 14)), (int(JX1 + 8), int(JY1 + 8)), dark, -1)
    return buf
BG = build_static()
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS; buf = BG.copy(); P = F[fi]
    for k in range(6):
        for (x, y), r in zip((P[COLI == k] * 16).round().astype(np.int32), RAD[COLI == k]): cv2.circle(buf, (int(x), int(y)), int(r * 16), BCOL[k], -1, cv2.LINE_AA, 4)
    ph = (t / PP) % 1                                                                                           # リフトの板（黄色）
    for k in range(-1, 17):
        y = LBOT - (k + ph) * VL * PP
        if LTOP - 10 < y < LBOT + 4: cv2.line(buf, (int(SX0 - 6), int(y)), (int(SX1 + 6), int(y)), (.86, .72, .22), 5, cv2.LINE_AA)
    cv2.rectangle(buf, (int(JX0 - 8), int(JY0 - 14)), (int(JX1 + 8), int(JY1 + 8)), (.78, .80, .84), 3, cv2.LINE_AA)   # びんのふち
    for x in range(int(JX0 - 40), int(JX1 + 8), 22): cv2.line(buf, (x, int(LINE)), (x + 12, int(LINE)), (.95, .95, .90), 2, cv2.LINE_AA)
    full = TDONE > 0 and t >= TDONE + .6
    def draw(d): d.text((JX0 - 52, LINE), T.tr("この線まで", "FILL LINE"), font=T.fnt(26), fill=(255, 226, 122, 255) if full else (236, 236, 226, 255), anchor="rm")
    return T.to_frame(buf, draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("info", "sim"):
        print("長さ", round(DUR, 2), "/ ぜんぶ入った", round(TDONE, 2), "/ 最初にびんへ", round(float(LAND.min()), 2), "/ 線", round(LINE), "/ 山の高低差", round(float(Z["spread"])), "/ すくった回数", len(SCOOP)); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 4, 12, 24, 34, TDONE - 3, DUR - .2]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_tamalift/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/tamalift1_{T.LANG}.mp4"; wav = f"build_tamalift/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
