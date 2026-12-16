# hagurumasodatsu.py — 玉をつぶすたび、歯車が大きくなる。ぴったりはまるまで（backlog の AU。元の動画にそろえる）
#   元：zIeJ5ohwrtw「Every crushed ball grows the gear until it locks in」（Kairo CodeCraft、12/16 に 7.7万回／3日、登録681人、42秒）。12/16 にコマを全部見た。
#   元の見せ方：黒地。内がわに歯のついた灰色の輪。その中を、白っぽい歯車（まん中に濃い円と6つの穴）が輪とかみ合って回る。
#              色の小さな玉が輪の中に降ってきて底にたまり、歯車と輪にはさまれるとつぶれる。つぶれた数だけ歯車が大きくなる。
#              上に2行の見出し、下に「つぶした数」と、数の増え方の緑の線。玉は終わりほど大量に降る。約38秒で歯車が輪いっぱいになり、そのあと小さくもどって頭につながる。
#   ここで決めた所：玉が降る数（倍々に近い増え方で、ぜんぶで NT 個）。歯車の半径は、つぶした数に比例。はさまれた＝歯車と輪の両方にふれた玉
#   音：玉がつぶれた瞬間（0.2 秒ごとにまとめて1打。多いほど強い）。和音はカノン進行。材質は MAT
#   python3 tools/hagurumasodatsu.py [sim|info|stills|all]   LANG_OUT=en で英語（絵は同じ、字だけ英語）
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "hollow")
CX, CY = 540.0, 880.0; RI = 440.0; NRT = 66; TH = 17.0                        # 輪の中心、歯のまん中の半径、輪の歯の数、歯の高さ
N0 = 8; R0 = RI * N0 / NRT; RB = 6.5                                          # 歯車のはじめの歯の数と半径、玉の半径
PER = 2.4; NORB = 17; DUR = PER * NORB; NF = int(round(DUR * FPS))            # 歯車が輪を1周する秒、周の数（最後は頭と同じ位置）
TSP = 33.5; TAU = 4.0; NT = int(os.environ.get("NT", "3000"))                 # 玉が降りおわる時刻、増え方、玉の数
KR = float(os.environ.get("KR", "2.2"))
TLOCK = 38.0; THOLD = 38.5; TBACK = 40.5                                      # ぴったりはまる（おそくとも）、小さくもどり始める、もどり終わる
TH0 = -math.pi / 2 + 2.2                                                      # 歯車のはじめの位置（角度）
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build_haguruma", "sim.npz")
def spawned(t): return min(NT, int(NT * (math.exp(min(t, TSP) / TAU) - 1) / (math.exp(TSP / TAU) - 1) + (1 if t > .25 else 0)))

def simulate():
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, 1500); sp.iterations = 12; rng = np.random.default_rng(3)
    RC = RI - TH / 2                                                          # 玉が当たる輪の半径
    for k in range(180):
        a0, a1 = 2 * math.pi * k / 180, 2 * math.pi * (k + 1) / 180
        s = pymunk.Segment(sp.static_body, (CX + (RC + 6) * math.cos(a0), CY + (RC + 6) * math.sin(a0)), (CX + (RC + 6) * math.cos(a1), CY + (RC + 6) * math.sin(a1)), 6); s.elasticity = .3; s.friction = .4; sp.add(s)
    gb = pymunk.Body(body_type=pymunk.Body.KINEMATIC); sp.add(gb); gs = None; gsr = 0
    balls = []; cols = []; C = 0; r = R0; frames = []; crush = []; nsp = 0; sub = 2; dt = 1 / (FPS * sub)
    for fi in range(NF + 1):
        t = fi / FPS
        # 歯車の大きさ
        if t < THOLD:
            tgt = math.sqrt(R0 * R0 + (RI * RI - R0 * R0) * min(1.0, C / NT))   # 歯車の広さが、つぶした数に比例
            if t > TLOCK - 1.2: tgt = max(tgt, R0 + (RI - R0) * T.sstep(TLOCK - 1.2, TLOCK, t) ** 2 * 1.0 if C > NT * .7 else tgt)
            r += min(tgt - r, 140 / FPS) if tgt > r else 0
        else: r = RI + (R0 - RI) * T.sstep(THOLD, TBACK, t)
        r = min(r, RI)
        # 玉が降る
        want = spawned(t) if t < THOLD else nsp
        while nsp < want:
            for _ in range(30):
                a = rng.uniform(0, 2 * math.pi); d = (RI - 60) * math.sqrt(rng.uniform(0, 1)) * .8; x = CX + d * math.cos(a); y = CY - 60 + d * math.sin(a) * .7
                th = TH0 + 2 * math.pi * t / PER; gx = CX + (RI - r) * math.cos(th); gy = CY + (RI - r) * math.sin(th)
                if math.hypot(x - gx, y - gy) > r + 14 and math.hypot(x - CX, y - CY) < RC - 14: break
            b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, RB)); b.position = (x, y); s = pymunk.Circle(b, RB); s.elasticity = .3; s.friction = .3; sp.add(b, s)
            balls.append((b, s)); cols.append(rng.integers(0, 6)); nsp += 1
        for k in range(sub):
            tt = t + k * dt; th = TH0 + 2 * math.pi * tt / PER; gx = CX + (RI - r) * math.cos(th); gy = CY + (RI - r) * math.sin(th)
            om = 2 * math.pi / PER; gb.position = (gx, gy); gb.velocity = (-(RI - r) * om * math.sin(th), (RI - r) * om * math.cos(th)); gb.angular_velocity = om * (1 - RI / r)
            if gs is None or abs(gsr - r) > .5:
                if gs is not None: sp.remove(gs)
                gs = pymunk.Circle(gb, max(4.0, r - 2)); gs.elasticity = .2; gs.friction = .6; sp.add(gs); gsr = r
            sp.step(dt)
        # つぶれる：歯車と輪の両方にふれた玉
        if balls:
            P = np.array([(b.position.x, b.position.y) for b, s in balls]); dg = np.hypot(P[:, 0] - gx, P[:, 1] - gy) - r; dr = RC - np.hypot(P[:, 0] - CX, P[:, 1] - CY)
            kill = (dg < RB * KR) & (dr < RB * KR)
            if t >= TLOCK: kill |= True
            kill |= dr < -RB * 2
            if kill.any():
                for i in np.nonzero(kill)[0][::-1]:
                    b, s = balls.pop(int(i)); cols.pop(int(i)); sp.remove(b, s); C += 1; crush.append(t)
                P = P[~kill]
        else: P = np.zeros((0, 2))
        cshow = C if t < THOLD else int(round(C * (1 - T.sstep(THOLD, TBACK, t))))
        frames.append((r, th, cshow, P.astype(np.float32), np.array(cols, np.int8)))
        if fi % 300 == 0: print(fi, round(t, 1), "玉", len(balls), "つぶした", C, "半径", round(r), flush=True)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, r=np.array([f[0] for f in frames]), th=np.array([f[1] for f in frames]), c=np.array([f[2] for f in frames]),
                        n=np.array([len(f[3]) for f in frames]), P=np.concatenate([f[3] for f in frames]), col=np.concatenate([f[4] for f in frames]), crush=np.array(crush))
if not os.path.exists(CACHE) or (len(sys.argv) > 1 and sys.argv[1] == "sim"): simulate()
Z = np.load(CACHE); RR, THS, CS, NS = Z["r"], Z["th"], Z["c"], Z["n"]; OFF = np.concatenate([[0], np.cumsum(NS)]); PP, PCOL, CRUSH = Z["P"], Z["col"], Z["crush"]
CMAX = int(CS.max()); TFULL = float(np.argmax(RR >= RI - .5)) / FPS

# ---------- 音 ----------
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4, max_same=2); n = 0
    for b in np.arange(0, DUR, .2):
        c = int(((CRUSH >= b) & (CRUSH < b + .2)).sum())
        if c == 0: continue
        t = float(CRUSH[(CRUSH >= b) & (CRUSH < b + .2)][0]); A.hit(t, .15 + .75 * ((n * 3) % 8) / 8, vel=min(.95, .45 + .25 * math.log10(c + 1))); n += 1
    for k in range(int(TFULL / (PER / 2))): A.hit(k * PER / 2 + .3, .1 + .12 * (k % 4), vel=.30)   # 歯車が輪の歯をかむ音（半周ごと、小さく）
    A.hit(TFULL, .05, vel=.95); A.hit(TFULL + .07, .5, vel=.8); A.hit(TFULL + .14, .95, vel=.75)
    return A.write(path, target_rms=.18)

# ---------- 絵 ----------
BCOL = [(.93, .30, .36), (.98, .62, .20), (.96, .86, .25), (.36, .82, .42), (.30, .66, .95), (.72, .42, .92)]
def tooth(a, n): return np.clip(1.6 * np.cos(n * a), -1, 1) * TH / 2          # 歯の形（台形に近い）
AA = np.linspace(0, 2 * np.pi, 1320, endpoint=False)
def ring_img():
    buf = np.zeros((H, W, 3), np.float32) + np.array([.008, .008, .010], np.float32)
    cv2.circle(buf, (int(CX * 16), int(CY * 16)), int((RI + TH / 2 + 22) * 16), (.62, .64, .66), -1, cv2.LINE_AA, 4)
    cv2.circle(buf, (int(CX * 16), int(CY * 16)), int((RI + TH / 2 + 22) * 16), (.78, .80, .82), 3, cv2.LINE_AA, 4)
    rad = RI - tooth(AA, NRT); pts = np.stack([CX + rad * np.cos(AA), CY + rad * np.sin(AA)], 1)
    cv2.fillPoly(buf, [(pts * 16).round().astype(np.int32)], (.008, .008, .010), cv2.LINE_AA, 4); return buf
RING = ring_img()
def draw_gear(buf, r, th, hub):
    n = max(N0, int(round(NRT * r / RI))); gx = CX + (RI - r) * math.cos(th); gy = CY + (RI - r) * math.sin(th)
    phi = th - (NRT * th + math.pi) / n                                       # 輪の歯とかみ合う向き
    rad = r + tooth(AA - phi, n); pts = np.stack([gx + rad * np.cos(AA), gy + rad * np.sin(AA)], 1)
    cv2.fillPoly(buf, [(pts * 16).round().astype(np.int32)], (.84, .86, .88), cv2.LINE_AA, 4)
    def circ(x, y, rr, c): cv2.circle(buf, (int(round(x * 16)), int(round(y * 16))), int(round(rr * 16)), c, -1, cv2.LINE_AA, 4)
    circ(gx, gy, r * .62, (.66, .67, .70))
    for k in range(6): circ(gx + r * .36 * math.cos(hub + k * math.pi / 3), gy + r * .36 * math.sin(hub + k * math.pi / 3), r * .105, (.45, .46, .49))
    circ(gx, gy, r * .11, (.36, .37, .40))
HUB = np.concatenate([[0], np.cumsum(np.diff(THS) * (1 - RI / RR[1:]))])        # まん中の穴の回り方（すべらずに転がる）
GX0, GX1, GY0, GY1 = 150, 930, 1500, 1640                                     # 下のグラフのわく
def make_frame(fi):
    fi = min(fi, NF); f = fi if fi < NF else 0; t = fi / FPS; buf = RING.copy(); r, th, c = float(RR[f]), float(THS[f]), int(CS[f])
    P = PP[OFF[f]:OFF[f + 1]]; col = PCOL[OFF[f]:OFF[f + 1]]
    for k in range(6):
        m = col == k
        for x, y in (P[m] * 16).round().astype(np.int32): cv2.circle(buf, (int(x), int(y)), int(RB * 16), BCOL[k], -1, cv2.LINE_AA, 4)
    draw_gear(buf, r, th, float(HUB[f]))
    # グラフ：つぶした数の増え方（緑の線）
    cv2.line(buf, (GX0, GY0), (GX0, GY1), (.35, .36, .38), 2); cv2.line(buf, (GX0, GY1), (GX1, GY1), (.35, .36, .38), 2)
    k1 = min(f, int(TFULL * FPS) + 1)
    if k1 > 1 and t < TBACK:
        xs = GX0 + (GX1 - GX0) * np.arange(0, k1 + 1, 4) / (TFULL * FPS); ys = GY1 - (GY1 - GY0 - 6) * CS[0:k1 + 1:4] / max(1, CMAX)
        al = 1 - T.sstep(THOLD, TBACK, t); cv2.polylines(buf, [(np.stack([xs, ys], 1) * 16).round().astype(np.int32)], False, (.25 * al, .85 * al, .35 * al), 4, cv2.LINE_AA, 4)
    full = TFULL <= t < THOLD
    def draw(d):
        T.fit_text(d, (W / 2, 210), T.tr("玉をつぶすたび、歯車が大きくなる…", "Every broken ball makes the cog bigger…"), 48, 940, (244, 244, 250, 255))
        T.fit_text(d, (W / 2, 280), T.tr("ぴったりはまるまで", "until it fits perfectly"), 48, 940, (244, 244, 250, 255))
        d.text((W / 2, 1420), T.tr(f"つぶした玉: {c:,}", f"Balls Crushed: {c:,}"), font=T.fnt(40, False), fill=(255, 226, 122, 255) if full else (220, 222, 230, 255), anchor="mm")
        d.text((GX0, GY0 - 22), T.tr("つぶした数", "Balls crushed"), font=T.fnt(24, False), fill=(170, 174, 186, 255), anchor="lm")
    return T.to_frame(buf, draw, grain=f)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("info", "sim"):
        print("長さ", DUR, "/ つぶした", CMAX, "/ いっぱいになった", round(TFULL, 2), "/ 玉がいちばん多い時", int(NS.max()))
        print("つぶした数（4秒ごと）", [int(CS[min(NF, s * FPS)]) for s in range(0, 44, 4)], "/ 半径", [int(RR[min(NF, s * FPS)]) for s in range(0, 44, 4)]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 6, 20, 28, 33, 36.5, TFULL + .4, 41.5, DUR]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_haguruma/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/haguruma1_{T.LANG}.mp4"; wav = f"build_haguruma/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
