# rensawari.py — 色のマスの面を、まん中の穴から連鎖で割る。最後は粒がうずまきになる（backlog の AT。元の動画にそろえる）
#   元：lV_cPmxo-R8「In this video, I made the spiral version」（Virtual Lab、12/16 に 38.4万回、登録6,450人、15秒）。12/15・12/16 にコマを全部見た。
#   元の見せ方：画面いっぱいに小さな六角のマス。色は縦に波うつ帯（赤むらさき・むらさき・赤・だいだい・黄）。まん中に黒い六角の穴。
#              穴の中の粒がマスに当たるとマスが割れて粒になり、粒が増えるほど穴が速く広がる（約9秒で画面ぜんぶ）。粒は水色・緑・白。
#              そのあと粒が黒い地の上でまん中に集まり、2本の腕のうずまき（緑・水色・むらさき）になって回る。文字なし。15秒。
#   ここで決めた所：粒は一定の速さでまっすぐ進み、マスに当たると（確率 PB で）マスを割って、はね返る。割れたマスは粒1つになる
#   音：マスが割れた瞬間（0.2 秒ごとにまとめて1打。割れた数が多いほど強い）、粒が集まりはじめた瞬間、うずまきがそろった瞬間。和音はカノン進行。材質は MAT
#   python3 tools/rensawari.py [info|stills|all]
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "bamboo")
PX = 16.0; DY = PX * math.sqrt(3) / 2; CX, CY = 540.0, 930.0
VP = float(os.environ.get("VP", "650")); PB = float(os.environ.get("PB", "1"))   # 粒の速さ（px/秒）、当たったマスが割れる確率
TMAX = 30.0
NR = int(H / DY) + 2; NCL = int(W / PX) + 2
def centers():
    r, c = np.mgrid[0:NR, 0:NCL]; return (c * PX + (r % 2) * PX / 2).astype(np.float32), (r * DY).astype(np.float32)
CXS, CYS = centers()
def cell_map():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r0 = np.round(yy / DY).astype(int); best = None
    for dr in (-1, 0, 1):
        r = np.clip(r0 + dr, 0, NR - 1); c = np.clip(np.round((xx - (r % 2) * PX / 2) / PX).astype(int), 0, NCL - 1); d = (xx - CXS[r, c]) ** 2 + (yy - CYS[r, c]) ** 2
        if best is None: best = (d, r * NCL + c)
        else: m = d < best[0]; best = (np.where(m, d, best[0]), np.where(m, r * NCL + c, best[1]))
    return best[1].astype(np.int32), np.sqrt(best[0])
CMAP, CDIST = cell_map()
# 持ち主 12/16：「強度の違う模様自体が通路のような役割をしていて行った先で増殖するとか」→ 弱いマスが通路と部屋の模様になっている。壁は強い
RSTEP = 190.0; CW = 23.0; RCH = 60.0; WHP = int(os.environ.get("WHP", "30"))    # 輪の間かく、通路の半分の幅、部屋の半径、壁の強さ
WALLC = np.array([(.17, .14, .42), (.26, .14, .48), (.36, .15, .50), (.16, .24, .52), (.11, .33, .50), (.10, .40, .46), (.16, .30, .52)], np.float32)   # 壁：輪ごとに深い青〜むらさき
def pattern():
    """マスごとの種類（0 壁・1 通路・2 部屋）と色。通路＝輪と、輪どうしをつなぐ放射の道（輪ごとに 30 度ずらす）。部屋＝道が次の輪に着く所"""
    x = CXS - CX; y = CYS - CY; r = np.hypot(x, y); th = np.arctan2(y, x); k = np.floor(r / RSTEP).astype(int); typ = np.zeros(r.shape, int)
    for n in range(1, 8): typ[np.abs(r - n * RSTEP) < CW] = 1
    for n in range(0, 7):
        for j in range(6):
            a = math.radians(60 * j + 30 * (n % 2) + 90); d = np.abs(-x * math.sin(a) + y * math.cos(a)); along = x * math.cos(a) + y * math.sin(a)
            typ[(d < CW) & (along > n * RSTEP - 2) & (along < (n + 1) * RSTEP + 2)] = 1
            typ[np.hypot(x - (n + 1) * RSTEP * math.cos(a), y - (n + 1) * RSTEP * math.sin(a)) < RCH] = 2
    col = WALLC[np.clip(k, 0, len(WALLC) - 1)] * (1.0 + .10 * np.cos(th * 6)[..., None])
    col = np.where((typ == 1)[..., None], np.array([.96, .78, .38], np.float32), col); col = np.where((typ == 2)[..., None], np.array([.98, .52, .60], np.float32), col)
    return typ.reshape(-1), col.reshape(-1, 3).astype(np.float32)
CTYP, _CC = pattern()
BHP = np.array([WHP, 1, 1]); CBAND = CTYP
def cell_colors(): return _CC
CCOL = cell_colors(); SHADE = (1 - .16 * np.clip((CDIST - PX * .36) / (PX * .2), 0, 1)).astype(np.float32)   # マスのふちを少し暗く
PCOLS = np.array([(.45, .92, .80), (.40, .85, .55), (.92, .96, .98), (.45, .65, .95), (.60, .90, .95), (.55, .50, .90)], np.float32)

def simulate():
    rng = np.random.default_rng(4); alive = np.ones(NR * NCL, bool); cx, cy = CXS.reshape(-1), CYS.reshape(-1)
    alive[np.hypot(cx - CX, cy - CY) < 36] = False
    P = np.array([[CX, CY + 10]], np.float32); a = rng.uniform(0, 6.28, 1); V = np.stack([np.cos(a), np.sin(a)], 1).astype(np.float32) * VP
    hp = BHP[CBAND].astype(np.int32); hp0 = hp.copy(); dmg_n = []
    frames = []; breaks = []; alive_n = []; sub = 3; dt = 1 / (FPS * sub)
    vis = (cx > 4) & (cx < W - 4) & (cy > 4) & (cy < H - 4); tclr = None
    for fi in range(int(TMAX * FPS) + 1):
        for _ in range(sub):
            Q = P + V * dt
            for ax, lim in ((0, W - 1), (1, H - 1)):
                m = (Q[:, ax] < 0) | (Q[:, ax] > lim); V[m, ax] *= -1; Q[m, ax] = np.clip(Q[m, ax], 0, lim)
            cid = CMAP[Q[:, 1].astype(int), Q[:, 0].astype(int)]; hit = alive[cid]
            if hit.any():
                idx = np.nonzero(hit)[0]; hc = cid[idx[rng.random(len(idx)) < PB]]; np.subtract.at(hp, hc, 1); bc = np.unique(hc); bc = bc[hp[bc] <= 0]   # 当たるたび強さが1へる。0 で割れる
                ang = np.arctan2(-V[idx, 1], -V[idx, 0]) + rng.uniform(-1.1, 1.1, len(idx)); V[idx, 0] = np.cos(ang) * VP; V[idx, 1] = np.sin(ang) * VP; Q[idx] = P[idx]
                if len(bc):
                    alive[bc] = False; a2 = rng.uniform(0, 6.28, len(bc)); P = np.concatenate([P, np.stack([cx[bc], cy[bc]], 1)]); Q = np.concatenate([Q, np.stack([cx[bc], cy[bc]], 1)])
                    V = np.concatenate([V, np.stack([np.cos(a2), np.sin(a2)], 1).astype(np.float32) * VP]); breaks += [fi / FPS] * len(bc)
            P = Q.astype(np.float32)
        if tclr is None and not (alive & vis).any(): tclr = fi
        if tclr is not None and fi > tclr + int(.7 * FPS): break                                      # 見えるマスがぜんぶ割れて 0.7 秒たったら、集まりはじめる
        frames.append(P.copy()); alive_n.append(alive.copy()); dmg_n.append((np.clip(1 - hp / hp0, 0, 1) * 255).astype(np.uint8))
    return frames, alive_n, np.array(breaks), rng, dmg_n
FR, AL, BREAKS, RNG, DMG = simulate(); NP_ = len(FR[-1]); TCLR = float(BREAKS.max())
TG = (len(FR) - 1) / FPS; TS = TG + 2.4; DUR = TG + 4.8; NF = int(DUR * FPS)   # 集まりはじめ、うずまきがそろう、長さ
# うずまき：粒ごとの行き先（2本の腕）。腕にそった位置 s で色が変わる
S = RNG.random(NP_) ** .8; ARM = RNG.integers(0, 2, NP_); GR = 46 + 430 * S + RNG.normal(0, 1, NP_) * (10 + 38 * S); GA = ARM * math.pi + S * 3.6 + RNG.normal(0, .10, NP_)
GCOL = np.zeros((NP_, 3), np.float32)
for k in range(NP_):
    u = S[k]; c0 = (np.array([.55, .95, .40]) if ARM[k] == 0 else np.array([.35, .85, .85])); c1 = (np.array([.80, .76, .62]) if ARM[k] == 0 else np.array([.62, .50, .95]))
    GCOL[k] = c0 * (1 - u) + c1 * u if u > .25 else np.array([.85, .92, .95]) * (1 - u * 4) + c0 * (u * 4)
PC0 = PCOLS[RNG.integers(0, len(PCOLS), NP_)]
def particles(t):
    """時刻 t の粒の位置と色"""
    fi = int(round(t * FPS))
    if t <= TG: P = FR[min(fi, len(FR) - 1)]; return P, PC0[:len(P)]
    P0 = FR[-1]; e = T.sstep(TG, TS, t); om = .9 * (t - TG); tx = CX + GR * np.cos(GA + om) * .78; ty = CY + GR * np.sin(GA + om) * 1.0
    u = (P0[:, 0] - CX) / 540; v = (P0[:, 1] - CY) / 990; k = np.maximum(np.abs(u), np.abs(v)) / np.maximum(np.hypot(u, v), 1e-6)   # 四角 → だ円
    mid = np.stack([CX + u * k * 300, CY + v * k * 400], 1)                                          # いちど、だ円のかたまりに集まる
    a = min(1, e * 2); b = max(0, e * 2 - 1); a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b)
    X = (P0 * (1 - a) + mid * a) * (1 - b) + np.stack([tx, ty], 1) * b
    return X.astype(np.float32), PC0 * (1 - b) + GCOL * b

# ---------- 音 ----------
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4, max_same=3); n = 0
    for b in np.arange(0, TG, .2):
        m = (BREAKS >= b) & (BREAKS < b + .2); c = int(m.sum())
        if c: A.hit(float(BREAKS[m][0]), .15 + .75 * ((n * 3) % 8) / 8, vel=min(.95, .40 + .15 * math.log10(c + 1))); n += 1
    for k, u in enumerate((.1, .45, .8)): A.hit(TG + .07 * k, u, vel=.6)
    for k, u in enumerate((.2, .55, .95)): A.hit(TS + .07 * k, u, vel=.8)
    return A.write(path, target_rms=.18)

OFFS = [(dx, dy) for dx in range(-3, 4) for dy in range(-3, 4) if abs(dx) + abs(dy) < 6]
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS; al = AL[min(fi, len(AL) - 1)]
    dm = DMG[min(fi, len(DMG) - 1)].astype(np.float32) / 255; cc = CCOL * (1 - .55 * dm[:, None]) + .10 * dm[:, None]      # 当たったマスは、だんだん暗く・白っぽく（ひびの代わり）
    buf = (cc[CMAP] * SHADE[..., None]) * al[CMAP][..., None] + .006
    P, col = particles(t); xi = np.clip(P[:, 0].round().astype(int), 3, W - 4); yi = np.clip(P[:, 1].round().astype(int), 3, H - 4)
    for dx, dy in OFFS: buf[yi + dy, xi + dx] = col
    return T.to_frame(buf.astype(np.float32), grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_rensawari", exist_ok=True)
    if cmd == "info":
        print("マス", NR * NCL, "/ 粒", NP_, "/ ぜんぶ割れた", round(TCLR, 2), "/ 残ったマス", int(AL[-1].sum()), "/ 割れた数（1秒ごと）", [int(((BREAKS >= s) & (BREAKS < s + 1)).sum()) for s in range(int(TG) + 1)], "/ 長さ", round(DUR, 1)); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2, 4, 6, 8, TG - 1.5, TG + 1.2, DUR - .3]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_rensawari/s_{x:05.2f}.jpg", quality=90)
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = "output/rensawari1_ja.mp4"; wav = "build_rensawari/a.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
