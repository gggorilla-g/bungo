# bowl.py — お椀をどんどん深くしても、全部同じ点を通る？（縦のショート）。sims.py の deepen3 を、podfill1 の音と見た目で作り直したもの
#   持ち主 11/29：deepen3 の流れ（上から同時に落とす → 斜面で当たる時刻がズレる → 焦点で全部そろう → 反対側の鏡で跳ね返る → 上の壁）はそのまま。
#     「球の数減らして間隔開けて」「もうちょいゆっくり」「podfill1 の音が人気だった（竹の板を硬い玉でたたいた音、カノン進行の和音の音だけ、1つの当たりに1音）」
#     「球の質感もこれがいい（飴玉・ガラス玉、パステル6色）」
#   決まり：放物線 y = x²/4f。上の線から同時にまっすぐ落とすと、どの玉も焦点に同時に着く（道の長さ Y+f）。落とす帯 [4f²/X, X] は焦点をはさんで自分に移るので、
#     帰りの当たる点も必ず鏡の上。回ごとに f を小さく（お椀を深く）。形は、前の玉が帰りの鏡に当たり終わってから、次の玉が当たる前に変える
#   音：podfill1 と同じ（T.Audio、竹、MIDI 62〜88、カノン進行の和音の音だけ、当たった場所が上ほど高い、0.04秒に2音まで、乾いた響き）
#   python3 tools/bowl.py stills ／ all（LANG_OUT=en で英語）→ output/bowl1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "bamboo")
X, YT = .8, 2.30                                    # 鏡の半幅、上の線の高さ（世界の単位）
FS = [.30, .2, .15, .115, .092, .076]          # 回ごとの焦点距離（だんだん深く）
MS = [12, 16, 20, 20, 24, 24]                         # 回ごとの玉の数（少なく、間をあける）
V = float(os.environ.get("V", ".5"))                # 玉の速さ（世界の単位/秒）
GAP, MO, TAIL = .9, .7, 2.8
SC = 420 / X; BX, BY = W / 2, 1735                  # 世界 → 画面
def px(p): return BX + p[0] * SC, BY - p[1] * SC
PAL = [(242, 200, 110), (240, 150, 120), (226, 120, 150), (170, 130, 214), (120, 170, 226), (150, 206, 150)]
RB = 13.0

def build():
    rounds = []; tfree = None
    for r, (f, m) in enumerate(zip(FS, MS)):
        depth = X * X / (4 * f); air = (YT - depth) / V; xa_ = 4 * f * f / X; ya = xa_ * xa_ / (4 * f)
        th0 = 1.0 if r == 0 else tfree + GAP; t0 = th0 - air; ms0 = tfree if r else -1
        balls = []
        for i in range(m // 2):
            y1 = ya + (depth - ya) * (.03 + .94 * (i + .5) / (m // 2)); x1 = math.sqrt(4 * f * y1)
            for side in (1, -1):
                xa = side * x1; xb = -4 * f * f / xa; yb = xb * xb / (4 * f)
                pts = [(xa, YT), (xa, y1), (0, f), (xb, yb), (xb, YT)]
                if r == len(FS) - 1: pts = pts[:3] + [(0, f), (0, f)]   # 最後の回は、焦点に集まって止まる（帰りの長い上りで音が切れないように）
                cum = [0.0]
                for j in range(1, 5): cum.append(cum[-1] + max(1e-6, math.dist(pts[j - 1], pts[j])))
                balls.append(dict(pts=pts, cum=cum))
        tf = t0 + (YT + f) / V; tfree = t0 + max(b["cum"][3] for b in balls) / V + .05
        rounds.append(dict(t0=t0, tf=tf, f=f, f0=FS[r - 1] if r else f, ms0=ms0, col=PAL[r % len(PAL)], balls=balls, tend=t0 + balls[0]["cum"][-1] / V))
    return rounds
R = build(); DUR = R[-1]["tf"] + TAIL; NF = int(DUR * FPS)
HITS = []   # (時刻, 画面x, 画面y, 色, 高さ0..1)
for Rq in R:
    for b in Rq["balls"]:
        for k in ((1,) if Rq is R[-1] else (1, 3, 4)):
            p = b["pts"][k]; HITS.append((Rq["t0"] + b["cum"][k] / V, *px(p), Rq["col"], p[1] / YT))
HITS.sort(); HT = [h[0] for h in HITS]

def f_at(t):
    rm = 0
    for q, Rq in enumerate(R):
        if q and t >= Rq["ms0"]: rm = q
    Rq = R[rm]; u = 1 if rm == 0 else min(1, max(0, (t - Rq["ms0"]) / MO)); u = .5 - .5 * math.cos(math.pi * u)
    return math.exp((1 - u) * math.log(Rq["f0"]) + u * math.log(Rq["f"]))

BG = T.background((W / 2, 1300))
_wall = {}
def wall(f):
    """鏡と上の線：細い芯＋うすいにじみ（podfill のさやの壁と同じ作り）。黄緑がかった白"""
    key = round(math.log(f), 3)
    if key not in _wall:
        m = np.zeros((H, W), np.float32)
        P = np.array([px((x, x * x / (4 * f))) for x in np.linspace(-X, X, 300)]) * 16
        cv2.polylines(m, [P.round().astype(np.int32)], False, 1.0, 3, cv2.LINE_AA, 4)
        a, b = px((-X, YT)), px((X, YT)); cv2.line(m, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)), .7, 2, cv2.LINE_AA, 4)
        halo = cv2.GaussianBlur(m, (0, 0), 7) * .55; e = m * .9 + halo
        _wall[key] = (np.dstack([e, e * .95, e * .80]) * np.array([.86, 1.0, .74], np.float32) * 1.15).astype(np.float32)
        if len(_wall) > 400: _wall.pop(next(iter(_wall)))
    return _wall[key]
SPR = {c: T.sprite(c, RB) for c in PAL}
TR = None

def pos(b, s):
    cum, pts = b["cum"], b["pts"]; s = min(max(0, s), cum[-1]); k = min(3, max(0, np.searchsorted(cum, s, "right") - 1))
    u = (s - cum[k]) / (cum[k + 1] - cum[k]); p = (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * u, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * u); return px(p)

def make_frame(i):
    global TR
    t = i / FPS; buf = BG.copy()
    if TR is None: TR = T.Trail(0, H, half=1.0, gain=2.6)
    segs = []
    for Rq in R:
        if Rq["t0"] - 1 / FPS <= t <= Rq["tend"] + 1 / FPS:
            for b in Rq["balls"]:
                (xa, ya), (xb, yb) = pos(b, (t - 1 / FPS - Rq["t0"]) * V), pos(b, (t - Rq["t0"]) * V)
                if (t - Rq["t0"]) * V > 0: segs.append((xa, ya, xb, yb, Rq["col"], V * SC))
    TR.step(segs); TR.render(buf)
    wl = wall(f_at(t)); buf = 1 - (1 - buf) * (1 - wl * .8)
    f = f_at(t); fx, fy = px((0, f)); cv2.circle(buf, (int(fx * 16), int(fy * 16)), 9 * 16, (.75, .72, .55), 2, cv2.LINE_AA, 4)   # 焦点の小さな輪
    import bisect
    a0, a1 = bisect.bisect_left(HT, t - .35), bisect.bisect_right(HT, t); gg = T.glow(14)
    for (th, hx, hy, c, u) in HITS[a0:a1]:
        e = (t - th) / .35; T.add_glow(buf, gg, hx, hy, c, .55 * (1 - e) ** 2)
    for Rq in R:
        e = t - Rq["tf"]
        if 0 <= e < .6: T.add_glow(buf, T.glow(22), *px((0, Rq["f"])), Rq["col"], .7 * (1 - e / .6) ** 2)   # 焦点に全部そろった
        if Rq is R[-1] and e >= 0: T.add_glow(buf, T.glow(30), *px((0, Rq["f"])), Rq["col"], .45)
    nshow = len(R[0]["balls"])
    for Rq in R:
        if Rq["t0"] <= t <= (Rq["tend"] + .25 if Rq is not R[-1] else DUR):   # 最後の回は、焦点に集まったまま最後まで見せる
            nshow = len(Rq["balls"])
            for b in Rq["balls"]: x_, y_ = pos(b, (t - Rq["t0"]) * V); T.blit(buf, SPR[Rq["col"]], x_, y_)
    def draw(d):
        INK = (236, 238, 230, 255)
        T.fit_text(d, (W / 2, 140), T.tr("お椀をどんどん深くしても", "Deeper and deeper bowl..."), 60, 980, (200, 206, 196, 255), bold=False)
        T.fit_text(d, (W / 2, 222), T.tr("全部、同じ点を通る？", "Do they ALL cross one point?"), 64, 1000, INK)
        d.text((W / 2, 320), T.tr(f"ボール {nshow}", f"Balls {nshow}"), font=T.fnt(46), fill=(220, 222, 214, 255), anchor="mm")
    out = T.to_frame(buf, draw, grain=i); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, lo=62, hi=88, mat=MAT, max_same=2, window=.04)
    # カノンの旋律（持ち主 11/29「カノンは継続」）：前の旋律の音から 0.24 秒以上あいた当たりで、旋律が1音進む（D の調。和音も旋律に合わせて進む）。
    #   あいだの当たりは、今の和音の音（当たった場所が上ほど高い）を小さめに
    P1 = [76, 74, 72, 71, 69, 67, 69, 71]; P2 = [72, 76, 79, 77, 76, 72, 76, 74, 72, 69, 72, 79, 77, 81, 79, 77]
    MEL = [(m + 2, i) for i, m in enumerate(P1)] + [(m + 2, i // 2) for i, m in enumerate(P2)]
    k = -1; last = -9
    for (t, x, y, c, u) in HITS:
        if t - last >= .24:
            k += 1; last = t; m, ci = MEL[k % len(MEL)]; a.note(t, m, vel=.80, pan=.5)
        else:
            ci = MEL[max(k, 0) % len(MEL)][1]; a.hit(t, .04 + .92 * min(1, u), vel=.50, chord=ci)
    return a.write(path)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_bowl", exist_ok=True)
    print("長さ", round(DUR, 1), "当たり", len(HITS), "回の始まり", [round(r_["t0"], 1) for r_ in R])
    if cmd == "stills": print(T.stills(NF, make_frame, "build_bowl/s", at=(.04, .12, .3, .5, .7, .9))); sys.exit()
    out = f"output/bowl1_{T.LANG}.mp4"; audio("build_bowl/a.wav"); T.encode(NF, make_frame, "build_bowl/a.wav", out); print(out)
