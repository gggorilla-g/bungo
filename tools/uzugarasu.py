# uzugarasu.py — 虹色のガラスの円盤を、うずまきの道を回る玉がけずる（元の動画にそろえる。12/15 持ち主「アレンジしすぎなんじゃね」）
#   元：zd47-e6rqho「Oddly Satisfying Glass Breaking Simulation」（12/15 に 17.8万回、登録1,130人、33秒）。12/15 にコマを見た。
#   元の見せ方：黒い地に、角度で色が変わる虹色のガラスの円盤。上に白いうずまきの線（4周ほど、外のはしは円盤の外へ出て開いている）。
#              銀の玉がうずまきの道を進み、ふれたガラスを割って、かけらが下へこぼれる。道の上の黒い玉（印つき）は、ガラスがけずれて出てくると銀の玉になる（玉がふえる）。
#              円盤は外から内へけずれていき、最後にまん中の残りが割れて、赤い粒がいっせいに飛び散る。文字なし。
#   ここで決めた所（元から読めなかった所）：玉は道を行き来する。ガラスに当たると、道にそって一定の長さだけ割って、はね返る。道の外のはしでもはね返る。
#   音：玉がガラスを割った瞬間・黒い玉が銀の玉になった瞬間・最後に割れた瞬間だけ。和音はカノン進行（材質は MAT）
#   python3 tools/uzugarasu.py [info|stills|all]
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "bamboo")
CX, CY = W / 2, 900.0; RDISK = 400.0; B = 84.0; RB = 20.0                    # 円盤の中心と半径、道の幅（うずまきの間かく）、玉の半径
ROUT = RDISK + B * .75                                                        # 道の外のはしの外がわの線
PHI0 = -math.pi / 2 + .6                                                      # 道の外のはしの向き
UEND = 2 * math.pi * (ROUT - B * 1.2) / B                                     # 道のおわり（まん中の近く）
def rc(u): return ROUT - B / 2 - B * u / (2 * math.pi)                         # 道のまん中の半径（u＝外のはしから回った角度）
def pos(u):
    r = rc(u); a = PHI0 - u; return CX + r * math.cos(a), CY + r * math.sin(a)
VB = float(os.environ.get("VB", "620")); DS = float(os.environ.get("DS", "30"))   # 玉の速さ（px/秒）、1回で割る長さ（道にそって px）
UGL = 2 * math.pi * (ROUT - B / 2 - RDISK) / B                                # ガラスが始まる所（道の上で）
TOK = [UGL + k * (UEND - UGL) / 7 for k in range(1, 7)]                       # 黒い玉（6つ）

VF = float(os.environ.get("VF", "190"))                                       # 先頭の玉が、ガラスをけずって進む速さ（道にそって px/秒）
def simulate():
    """先頭の玉は、ガラスをけずりながら道を内へ進む。黒い玉が出てくると銀の玉になり、けずった道を行き来して、先頭のガラスに当たるたび DS だけ割る"""
    dt = 1 / 480; t = 0.0; front = 0.0; lead = 0.0; balls = []; tok = list(TOK); hits = []; rel = []; rec = []; nxt = 0.0; tend = None; lastc = -1
    while True:
        r = max(rc(lead), 30.0)
        if tend is None:
            lead += (VB if lead < UGL else VF) / r * dt; front = max(front, lead)
            if lead >= UGL and t - lastc > .42: hits.append((t, front, front, 0)); lastc = t      # 先頭の玉がガラスを割る音（0.42 秒ごと）
        for b_ in balls:
            rr = max(rc(b_[0]), 30.0); b_[0] += b_[1] * VB / rr * dt
            if b_[1] > 0 and b_[0] >= front - 2 * RB / max(rc(front), 30.0):
                if tend is None:
                    u0 = front; front = min(UEND, front + DS / max(rc(front), 30.0)); lead = front; hits.append((t, u0, front, len(balls)))
                b_[1] = -1
            if b_[1] < 0 and b_[0] <= 0: b_[0] = 0.0; b_[1] = 1
        while tok and front >= tok[0]:
            balls.append([tok[0] - .05, -1]); rel.append((t, tok[0])); tok.pop(0)
        if tend is None and front >= UEND: tend = t
        if t >= nxt - 1e-9: rec.append((t, front, [lead] + [b_[0] for b_ in balls], len(tok))); nxt += 1 / FPS
        t += dt
        if tend is not None and t > tend + 3.4: break
        if t > 90: break
    return rec, hits, rel, tend
REC, HITS, REL, TEND = simulate()
NF = len(REC) - 1; DUR = NF / FPS

# ---------- ガラスの絵と、けずれる順 ----------
S0 = int(CX - RDISK) - 4; T0 = int(CY - RDISK) - 4; SZ = int(2 * RDISK) + 8
def glass_maps():
    yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32); X = xx + S0 - CX; Y = yy + T0 - CY; r = np.hypot(X, Y); a = np.arctan2(Y, X)
    k = np.mod(PHI0 - a, 2 * np.pi); n = np.round((ROUT - B / 2 - r) / B - k / (2 * np.pi)); U = k + 2 * np.pi * n   # その場所が、道の何周め（u）か
    U = np.where(U < UGL, UGL, U); U = np.where(r < rc(UEND) + B / 2, UEND + 1e-3, U)
    hue = (np.degrees(a) % 360) / 2; hsv = np.dstack([hue, np.full_like(hue, 150), np.full_like(hue, 235)]).astype(np.uint8)
    rgb = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB).astype(np.float32) / 255
    rng = np.random.default_rng(8); gr = cv2.GaussianBlur(rng.normal(0, 1, (SZ, SZ)).astype(np.float32), (0, 0), 1.2)   # ガラスのざらつき
    rgb = rgb * (.88 + .10 * gr[..., None]) + .05 * np.clip(gr, 1.4, 3)[..., None]
    inside = (r <= RDISK).astype(np.float32)
    return U.astype(np.float32), np.clip(rgb, 0, 1).astype(np.float32), inside, r
UMAP, GRGB, GIN, RMAP = glass_maps()
def build_static():
    buf = np.zeros((H, W, 3), np.float32) + np.array([.012, .012, .016], np.float32)
    return buf
BG = build_static()
def spiral_lines():
    """道の両がわの白い線（外のはしから、まん中まで）"""
    out = []
    for side in (-1, 1):
        us = np.linspace(0, UEND + (0 if side < 0 else 0), 1600); pts = [(CX + (rc(u) + side * B / 2) * math.cos(PHI0 - u), CY + (rc(u) + side * B / 2) * math.sin(PHI0 - u)) for u in us]
        out.append(np.array(pts))
    return out
LINES = spiral_lines()
SILVER = T.sprite((206, 214, 222), RB); DARK = T.sprite((70, 44, 52), RB * .9)
# かけら：割れた所から、色のついた粒がこぼれる（下へ）
PARTS = []
rng = np.random.default_rng(11)
for (t, u0, _, _), (_, u1, _, _) in zip(REC, REC[1:]):                    # 削れて進んだ所から、コマごとに粒を出す
    if u1 <= u0: continue
    m = (UMAP > u0) & (UMAP <= u1) & (GIN > 0); ys, xs = np.nonzero(m)
    if len(xs) == 0: continue
    pick = rng.choice(len(xs), min(len(xs), 22), replace=False)
    for q in pick:
        PARTS.append((t, xs[q] + S0, ys[q] + T0, rng.normal(0, 60), rng.uniform(-80, 40), tuple(GRGB[ys[q], xs[q]]), rng.uniform(1.2, 2.6)))
PT = np.array([p[0] for p in PARTS]); PX0 = np.array([p[1] for p in PARTS]); PY0 = np.array([p[2] for p in PARTS]); PVX = np.array([p[3] for p in PARTS]); PVY = np.array([p[4] for p in PARTS])
PC = np.array([p[5] for p in PARTS]); PS = np.array([p[6] for p in PARTS])
# 最後：まん中が割れて、赤い粒が飛び散る
NR = 900; RA = rng.uniform(0, 2 * np.pi, NR); RV = rng.uniform(120, 900, NR) * rng.uniform(.4, 1, NR); RR0 = rng.uniform(0, B * 1.0, NR); RSZ = rng.uniform(3, 7, NR)
RED = T.sprite((214, 52, 70), 6)

# ---------- 音 ----------
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4, max_same=2)
    last = -1
    for t, u0, u1, nb in HITS:
        if t - last < .17: continue
        A.hit(t, .12 + .82 * (u0 - UGL) / (UEND - UGL), vel=.62); last = t
    for t, u in REL: A.hit(t + .02, .9, vel=.55)
    if TEND: A.hit(TEND, .1, vel=.9); A.hit(TEND + .06, .5, vel=.8); A.hit(TEND + .12, .95, vel=.75)
    return A.write(path)

def make_frame(fi):
    fi = min(fi, NF); t, front, bus, ntok = REC[fi]; buf = BG.copy()
    if TEND is None or t < TEND:
        a = (GIN * (UMAP > front)).astype(np.float32)[..., None]; reg = buf[T0:T0 + SZ, S0:S0 + SZ]; reg[:] = reg * (1 - a) + GRGB * a
    for u in TOK[len(TOK) - ntok:] if ntok else []:
        x, y = pos(u); T.blit(buf, DARK, x, y)
    e = t - PT; m = (e >= 0) & (e < PS)                                        # かけら
    if m.any():
        xs = PX0[m] + PVX[m] * e[m]; ys = PY0[m] + PVY[m] * e[m] + .5 * 1400 * e[m] ** 2; al = (1 - e[m] / PS[m])[:, None]
        ok = (xs >= 1) & (xs < W - 2) & (ys >= 1) & (ys < H - 2); xi = xs[ok].astype(int); yi = ys[ok].astype(int); c = PC[m][ok] * al[ok]
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (2, 1), (1, 2), (2, 2)): buf[yi + dy, xi + dx] = np.maximum(buf[yi + dy, xi + dx], c)
    for L in LINES: cv2.polylines(buf, [(L * 16).round().astype(np.int32)], False, (.92, .92, .92), 3, cv2.LINE_AA, 4)
    cv2.circle(buf, (int(CX * 16), int(CY * 16)), int(B * .3 * 16), (.92, .92, .92), 3, cv2.LINE_AA, 4)
    for u in bus:
        x, y = pos(u); T.blit(buf, SILVER, x, y)
    if TEND is not None and t >= TEND:                                         # 赤い粒
        e = t - TEND; x = CX + (RR0 + RV * e) * np.cos(RA); y = CY + (RR0 + RV * e) * np.sin(RA) + .5 * 900 * e * e
        for k in range(NR):
            if -10 < x[k] < W + 10 and -10 < y[k] < H + 10: T.blit(buf, RED, x[k], y[k])
    return T.to_frame(buf, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_uzugarasu", exist_ok=True)
    if cmd == "info":
        ts = np.array([h[0] for h in HITS]); print("長さ", round(DUR, 2), "/ 割り切った", TEND and round(TEND, 2), "/ 当たり", len(HITS), "/ 玉がふえた", [round(r[0], 1) for r in REL])
        print("1秒ごとの当たり", [int(x) for x in np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.5, 5, 12, 20, (TEND or 30) - .5, (TEND or 30) + .6, DUR - .3]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_uzugarasu/s_{x:05.2f}.jpg", quality=90); print(f"build_uzugarasu/s_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = "output/uzugarasu1_ja.mp4"; wav = "build_uzugarasu/a.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
