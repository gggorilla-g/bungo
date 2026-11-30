# gaps.py — 穴が増えていく床。どの色が最後まで残る？（縦のショート）
#   持ち主 11/30：BouncyPhysics「THE GAPS KEEP GROWING / Choose your color. Who lasts?」の画面を見せて「これいいんじゃね」
#   まねたのは仕組みだけ（流れてくるタイルの床の上で玉がはね、穴に落ちたら脱落、最後の1色が勝ち）。絵・色・音・決まりの細部は自前
#   決まり：
#     ・8色の玉がそれぞれの列ではねる。はねる回数は列ごとに少しずつちがう（12秒で 12, 13, …, 19 回）→ 着地が波のようにずれる（カノンの板と同じ）
#     ・タイルは手前に流れてくる。穴になる確率は時間とともに上がる（どの列も同じ確率。決まった乱数）。着地した所が穴なら落ちて脱落
#     ・勝ち負けは乱数まかせ。こちらで選ぶのは「長さが 25〜35 秒に収まり、最後が1色に決まる」乱数の種だけ
#   音：着地するたびに、カノン進行の和音の音（列の順に低い→高い）。落ちたら空洞の木を低く1打。勝ったら和音
#   python3 tools/gaps.py stills ／ all（LANG_OUT=en で英語）→ output/gaps1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
NL = 8
COLS = [(232, 92, 92), (240, 150, 70), (238, 206, 80), (96, 186, 110), (70, 186, 196), (80, 128, 220), (150, 110, 210), (226, 110, 170)]
JA = ["赤", "オレンジ", "黄", "緑", "水色", "青", "紫", "ピンク"]; EN = ["Red", "Orange", "Yellow", "Green", "Cyan", "Blue", "Purple", "Pink"]
CYC = 12.0; PER = [CYC / (12 + i) for i in range(NL)]
ROWV = 2.2            # 床が流れる速さ（タイル何列ぶん／秒）
INTRO = 1.0           # 最初の着地まで（全員が上から落ちてくる）
HB = 1.25             # はねる高さ（タイル1枚＝1）

def p_hole(t): return 0.0 if t < 3.0 else min(.45, .006 + .0042 * (t - 3.0))   # 穴になる確率（時間とともに上がる）

def simulate(seed):
    rng = np.random.default_rng(seed); holes = {}
    def is_hole(lane, row):
        if (lane, row) not in holes:
            t_app = row / ROWV                                   # その列が手前（玉の位置）に来る時刻
            holes[(lane, row)] = rng.random() < p_hole(t_app)
        return holes[(lane, row)]
    alive = set(range(NL)); out = {}; land = []
    ev = sorted((INTRO + k * PER[i], i) for i in range(NL) for k in range(int(60 / PER[i])))
    for t, i in ev:
        if i not in alive: continue
        row = int(math.floor(t * ROWV + .5))
        if is_hole(i, row):
            out[i] = t; alive.discard(i)
            if len(alive) == 1: return holes, out, land, t, next(iter(alive))
            if not alive: return None
        else: land.append((t, i))
    return None

def pick():
    for seed in range(1, 4000):
        r = simulate(seed)
        if r is None: continue
        holes, out, land, tend, win = r
        ts = sorted(out.values())
        if 24 <= tend <= 32 and min(np.diff(ts)) > .6 and ts[0] > 5: return seed, r
    raise SystemExit("種が見つからない")
SEED, (HOLES, OUT, LAND, TEND, WIN) = pick()
DUR = TEND + 4.2; NF = int(DUR * FPS)

# ---------- カメラ ----------
CAMH, CAMD, FOC, CY0 = 5.2, 8.4, 1150.0, 1000.0
TH = math.atan2(CAMH, CAMD + 4) * .95; ZF = -.75   # 床の手前のはし（この手前は落ちた玉の箱）
ZB = 0.0              # 玉がはねる位置（床の上の z）
def proj(x, y, z):
    py, pz = y - CAMH, z + CAMD
    yc = py * math.cos(TH) + pz * math.sin(TH); zc = -py * math.sin(TH) + pz * math.cos(TH)
    return W / 2 + FOC * x / zc, CY0 - FOC * yc / zc, zc
LX = [(i - (NL - 1) / 2) * 1.0 for i in range(NL)]

BG = T.background((W / 2, 900))
SPR = [T.sprite(c, 34) for c in COLS]; SPRS = [T.sprite(c, 26) for c in COLS]
GL = T.glow(40)
TILE = np.array([.90, .86, .76], np.float32); TILE2 = np.array([.84, .80, .70], np.float32); LINE = np.array([.30, .28, .26], np.float32)

def ball_y(i, t):
    if t < INTRO: tau = INTRO - t; return 3.2 * min(1, (tau / INTRO)) ** 2 + 0.0
    if i in OUT and t >= OUT[i]: return -2.2 * ((t - OUT[i]) / .45) ** 2   # 穴に落ちる
    ph = (t - INTRO) % PER[i]; return 4 * HB * ph * (PER[i] - ph) / PER[i] ** 2 * (PER[i] / PER[0]) ** 1.2

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); s = t * ROWV
    # 床：玉の位置（z=0）に、時刻 t に来ている列 = s。手前（z<0）から奥まで
    r0 = int(math.floor(s)) - 3; quads = []
    for row in range(r0 + 26, r0 - 1, -1):
        z0 = (row - .5) - s; z1 = z0 + 1
        if z1 < ZF: continue
        z0 = max(z0, ZF)
        for i in range(NL):
            hole = HOLES.get((i, row), False) if row / ROWV <= t + 30 else False
            if (i, row) not in HOLES:   # まだ乱数を引いていない列（ずっと奥）は、確率どおりに見た目だけ決める
                hole = (hash((SEED, i, row)) % 1000) / 1000 < p_hole(row / ROWV)
            x0, x1 = LX[i] - .5, LX[i] + .5
            q = np.array([proj(x0, 0, z0)[:2], proj(x1, 0, z0)[:2], proj(x1, 0, z1)[:2], proj(x0, 0, z1)[:2]], np.float32)
            dim = max(.25, min(1, 1.15 - .03 * (row - s)))
            if hole: cv2.fillConvexPoly(buf, q.round().astype(np.int32), (.02, .02, .04), cv2.LINE_AA)
            else:
                c = (TILE if (i + row) % 2 else TILE2) * dim
                cv2.fillConvexPoly(buf, q.round().astype(np.int32), tuple(float(v) for v in c), cv2.LINE_AA)
                cv2.polylines(buf, [q.round().astype(np.int32)], True, tuple(float(v) for v in LINE * dim), 2, cv2.LINE_AA)
    # 下の箱（落ちた玉が入る）
    for i in range(NL):   # 床の手前のはしの厚み
        a_, b_ = proj(LX[i] - .5, 0, ZF)[:2], proj(LX[i] + .5, 0, ZF)[:2]
        cv2.rectangle(buf, (int(a_[0]), int(a_[1])), (int(b_[0]), int(a_[1] + 22)), (.55, .52, .46), -1)
    def binpos(i): x_, y_ = proj(LX[i], 0, ZF)[:2]; return x_, y_ + 190
    for i in range(NL):
        bx, by = binpos(i); w_ = 104
        cv2.rectangle(buf, (int(bx - w_ / 2), int(by)), (int(bx + w_ / 2), int(by + 90)), (.16, .17, .22) if i not in OUT or t < OUT[i] + .5 else tuple(v / 255 * .8 for v in COLS[i]), -1)
        cv2.rectangle(buf, (int(bx - w_ / 2), int(by)), (int(bx + w_ / 2), int(by + 90)), (.35, .36, .42), 2)
    # 影と玉（奥から）
    for i in range(NL):
        y = ball_y(i, t)
        if y >= 0:
            sx, sy, zc = proj(LX[i], 0, ZB); r = FOC * .30 / zc * (1 - .2 * min(1, y / 3)); cv2.ellipse(buf, (int(sx), int(sy)), (int(r), int(r * .35)), 0, 0, 360, (.05, .05, .06), -1, cv2.LINE_AA)
    for i in range(NL):
        y = ball_y(i, t)
        if i in OUT and t >= OUT[i]:
            e = t - OUT[i]
            bx, by = binpos(i); hx, hy = proj(LX[i], .3, ZB)[:2]; u = min(1, e / .9); T.blit(buf, SPR[i] if u < 1 else SPRS[i], hx + (bx - hx) * u, hy + (by + 45 - hy) * u * u); continue
        sx, sy, zc = proj(LX[i], y + .3, ZB); T.blit(buf, SPR[i], sx, sy)
        e = min((t - tt for tt, j in LAND if j == i and tt <= t), default=9)
        if e < .3: gx, gy = proj(LX[i], 0, ZB)[:2]; T.add_glow(buf, GL, gx, gy, COLS[i], .35 * math.exp(-e / .1))
    alive = [i for i in range(NL) if not (i in OUT and t >= OUT[i])]
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("穴がどんどん増えていく", "The gaps keep growing"), 64, 960, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 232), T.tr("最後まで残るのは何色？", "Pick a color. Who lasts?"), 64, 960, (240, 240, 236, 255))
        d.text((W / 2, 318), T.tr(f"のこり {len(alive)}", f"{len(alive)} left"), font=T.fnt(46), fill=(220, 222, 214, 255), anchor="mm")
        if t >= TEND:
            a = int(255 * min(1, (t - TEND) / .3)); name = (JA if T.LANG == "ja" else EN)[WIN]
            T.fit_text(d, (W / 2, 1720), T.tr(f"{name}の勝ち", f"{name} wins"), 72, 960, COLS[WIN] + (a,))
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, lo=60, hi=88, mat="wood", max_same=3, window=.03)
    for t, i in LAND: a.hit(t, .05 + .9 * i / (NL - 1), vel=.62)
    for i, t in OUT.items(): a.note(t + .08, 45, vel=.9, mat="hollow")
    for q, m in enumerate((62, 66, 69, 74, 78)): a.note(TEND + .25 + q * .07, m, vel=.7, mat="bamboo")
    return a.write(path)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_gaps", exist_ok=True)
    print("種", SEED, "長さ", round(DUR, 1), "勝ち", JA[WIN], "脱落", {JA[i]: round(v, 1) for i, v in sorted(OUT.items(), key=lambda kv: kv[1])})
    if cmd == "stills": print(T.stills(NF, make_frame, "build_gaps/s", at=(.03, .2, .45, .7, .9, .98))); sys.exit()
    out = f"output/gaps1_{T.LANG}.mp4"; audio("build_gaps/a.wav"); T.encode(NF, make_frame, "build_gaps/a.wav", out); print(out)
