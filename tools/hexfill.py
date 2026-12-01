# hexfill.py — 中心の玉に当たるたび、光は2本になる。六角形は、すき間なく埋まる？（縦のショート・ループ）
#   持ち主 12/1 の録画から（候補の一覧「六角形を光で埋める（中心に戻った光が2つに分かれる。埋まった割合 %）」）
#   まねたのは仕組みと見せ方（六角形の鏡の中を光が跳ね返る、中心にもどった光が2つに分かれる、通った所が光って残る、埋まった割合 %）。色・質感・音・文字・数字は自前
#   決まり（1つだけ）：光はまっすぐ進み、壁で鏡のように跳ね返る。中心のガラス玉に当たった光は、その場で左右 30 度に分かれて2本になる（玉を出るまでは、もう分かれない）
#     速さはどの光も同じ。向きは最初の1本の向きだけで決まる（乱数は使っていない）。埋まった割合は、光の太さ（WPX）で塗れた画素を数えたもの
#   ドラマ：2.2 秒で最初の分かれ → 本数が倍々に → 99% から先が長い（すき間が最後まで残る）→ 100%
#   ループ：100% のあと、光が中心の玉へ吸いこまれて消え、最初の1本が中心から出る絵＝最初のフレーム
#   音：光が壁か玉に当たった瞬間だけ。高さは、そのときの和音（カノン進行。全体でちょうど2周）の音。たくさん分かれる瞬間ほど高く強く、下から上へ流す。1秒に5音まで
#   python3 tools/hexfill.py nums ／ scan ／ stills ／ strip ／ all（LANG_OUT=en で英語）→ output/hexfill1_<ja|en>.mp4
import heapq, math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "bamboo")
CX, CY, R = 540.0, 1010.0, 485.0          # 六角形（とがった頂点が上下。幅 840＝見切れない幅）
V = float(os.environ.get("HV", 1.3))      # 光の速さ（1秒に、六角形の半径いくつぶん）
RC = float(os.environ.get("HRC", .14))    # 中心の玉の半径（六角形の半径を1として）
TH0 = math.radians(float(os.environ.get("HTH", 28.4)))   # 最初の1本の向き（nums・scan で選んだ）
PHI = math.radians(30)                    # 分かれる角度（左右に 30 度ずつ）
WPX = int(os.environ.get("HW", 7))        # 光の太さ（画素）
REST = 2.9                                # 100% になってから、頭にもどるまで
APO = math.sqrt(3) / 2
NORM = [(math.cos(math.radians(60 * k)), math.sin(math.radians(60 * k))) for k in range(6)]

# ---------- 決まり（数だけ。絵は使わない） ----------
def simulate(tmax=75.0, nmax=6000, th0=None):
    """光の道すじを、出来事ごとに正確に求める。segs＝(はじめの時刻, 終わりの時刻, x0, y0, x1, y1)、splits＝(時刻, x, y, 分かれたあとの本数)、walls＝(時刻, x, y)"""
    th0 = TH0 if th0 is None else th0; pq = [(0.0, 0, 0.0, 0.0, th0, True)]; cnt = 1; segs = []; splits = []; walls = []
    while pq:
        t, i, x, y, th, inside = heapq.heappop(pq)
        if t >= tmax: continue
        dx, dy = math.cos(th), math.sin(th); tw = 1e9; kw = -1
        for k, (nx, ny) in enumerate(NORM):
            dn = nx * dx + ny * dy
            if dn > 1e-12:
                s = (APO - (nx * x + ny * y)) / dn
                if s < tw: tw, kw = s, k
        tc = 1e9
        if not inside:
            b = x * dx + y * dy; disc = b * b - (x * x + y * y - RC * RC)
            if disc > 0 and b < 0:
                s = -b - math.sqrt(disc)
                if s > 1e-9: tc = s
        s = min(tc, tw); t1 = t + s / V; x1, y1 = x + dx * s, y + dy * s; segs.append((t, t1, x, y, x1, y1))
        if t1 >= tmax: continue
        if tc < tw:
            if cnt < nmax:
                cnt += 1; splits.append((t1, x1, y1, cnt))
                heapq.heappush(pq, (t1, i, x1, y1, th + PHI, True)); heapq.heappush(pq, (t1, cnt - 1, x1, y1, th - PHI, True))
            else: heapq.heappush(pq, (t1, i, x1, y1, th, True))
        else:
            nx, ny = NORM[kw]; dn = nx * dx + ny * dy; walls.append((t1, x1, y1))
            heapq.heappush(pq, (t1, i, x1, y1, math.atan2(dy - 2 * dn * ny, dx - 2 * dn * nx), False))
    segs.sort(); splits.sort(); walls.sort(); splits = [(t, x, y, k + 2) for k, (t, x, y, _) in enumerate(splits)]; return segs, splits, walls

# ---------- 塗る場所 ----------
X0, Y0 = int(CX - APO * R) - 12, int(CY - R) - 12; RW, RH = int(2 * APO * R) + 24, int(2 * R) + 24      # 六角形のまわりだけを扱う
def px(x, y): return (CX + R * x - X0, CY - R * y - Y0)
def _fx(p): return (int(round(p[0] * 16)), int(round(p[1] * 16)))
HEXP = np.array([px(math.cos(math.radians(90 + 60 * k)), math.sin(math.radians(90 + 60 * k))) for k in range(6)])
_m = np.zeros((RH, RW), np.float32); cv2.fillPoly(_m, [np.round(HEXP * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4); HEXA = _m      # ふちのなめらかな六角形
yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
_in = np.ones((RH, RW), bool)
for nx, ny in NORM: _in &= (nx * (xx + X0 - CX) - ny * (yy + Y0 - CY)) <= APO * R - 2.5      # 枠の内側（枠が 2.5 画素かぶる）で数える
INS = _in; TOT = int(INS.sum()); DIST = np.hypot(xx + X0 - CX, yy + Y0 - CY); DSORT = np.sort(DIST[INS])

PAL = np.array([(238, 214, 168), (228, 160, 92), (198, 98, 88), (150, 88, 128), (92, 92, 150), (132, 158, 176)], np.float32) / 255   # 夕焼け → 夜：生成り・橙・紅・紫・藍・うすい空（つや消し）
def colour(x0, y0, x1, y1):
    """向きで色を決める（同じ向きの光は同じ色 → 重なると織物のようになる）"""
    u = (math.atan2(y1 - y0, x1 - x0) % math.pi) / math.pi * 6; i = int(u) % 6; f = u - int(u); f = f * f * (3 - 2 * f); return PAL[i] * (1 - f) + PAL[(i + 1) % 6] * f

class Painter:
    """1コマずつ進めて、光の通った所を塗る"""
    def __init__(self, segs):
        self.segs = segs; self.si = 0; self.act = []; self.f = 0
        self.paint = np.zeros((RH, RW, 3), np.float32); self.cov = np.zeros((RH, RW), np.uint8); self.fresh = np.zeros((RH, RW), np.float32); self.age = np.zeros((RH, RW), np.float32); self.core = np.zeros((RH, RW), np.float32)
    def step(self, draw=True):
        self.f += 1; t = self.f / FPS; t_ = t - 1 / FPS; heads = []
        while self.si < len(self.segs) and self.segs[self.si][0] < t: self.act.append(self.segs[self.si]); self.si += 1
        if draw: self.fresh *= .86; self.age *= .991
        keep = []
        for s in self.act:
            t0, t1, x0, y0, x1, y1 = s; a, b = max(t0, t_), min(t1, t)
            if b > a:
                d = math.hypot(x1 - x0, y1 - y0)
                if d > 1e-12:
                    ux, uy = (x1 - x0) / d, (y1 - y0) / d; pa = px(x0 + ux * V * (a - t0), y0 + uy * V * (a - t0)); pb = px(x0 + ux * V * (b - t0), y0 + uy * V * (b - t0)); A_, B_ = _fx(pa), _fx(pb)
                    cv2.line(self.cov, A_, B_, 255, WPX, cv2.LINE_AA, 4)
                    if draw:
                        c = colour(x0, y0, x1, y1); cv2.line(self.paint, A_, B_, tuple(float(v) for v in c), WPX + 2, cv2.LINE_8, 4)
                        bk = min(8.0 / R, V * (a - t0)); pc = px(x0 + ux * (V * (a - t0) - bk), y0 + uy * (V * (a - t0) - bk))                       # しんは少し手前から引き直す（コマのつぎ目で切れない）
                        cv2.line(self.core, A_, B_, 0.0, WPX + 2, cv2.LINE_8, 4); cv2.line(self.core, _fx(pc), B_, 1.0, 3, cv2.LINE_AA, 4)   # 光のしん（まん中が明るく、ふちは暗い）
                        cv2.line(self.fresh, A_, B_, 1.0, max(2, WPX - 3), cv2.LINE_AA, 4); cv2.line(self.age, A_, B_, 1.0, WPX, cv2.LINE_AA, 4)
                        if t1 > t: heads.append((pa, pb, c))
            if t1 > t: keep.append(s)
        self.act = keep; return heads
    def filled(self): return int(np.count_nonzero((self.cov >= 128) & INS))

def fill_table(segs, tmax):
    """埋まった割合の進み方：[(秒, 塗れた画素)]。100% になった時刻も返す"""
    P = Painter(segs); out = []; te = None
    for f in range(1, int(tmax * FPS) + 1):
        P.step(draw=False)
        if f % 6 == 0 or TOT - (out[-1][1] if out else 0) < 200:
            n = P.filled(); out.append((f / FPS, n))
            if n >= TOT: te = f / FPS; break
    return out, te

_cache = os.path.join("build_hexfill", f"te_{V}_{RC}_{math.degrees(TH0):.4f}_{WPX}.txt")
SEGS, SPLITS, WALLS = simulate()
if len(sys.argv) > 1 and sys.argv[1] == "scan": TE = 50.0
elif os.path.exists(_cache): TE = float(open(_cache).read())
else:
    os.makedirs("build_hexfill", exist_ok=True); _tab, TE = fill_table(SEGS, 74.0); assert TE is not None, "74 秒までに 100% にならない"; open(_cache, "w").write(repr(TE))
DR0 = 1.5                                                   # 100% から、吸いこみが始まるまで
TOFF = TE + .9                                              # 光が消えきる時刻
NF = int(round((TE + REST) * FPS)); DUR = NF / FPS
def count_at(t): return 1 + int(np.searchsorted([s[0] for s in SPLITS], t, "right"))
_ST = np.array([s[0] for s in SPLITS])

# ---------- 絵 ----------
_rng = np.random.default_rng(11)
def _tex(h, w):
    nz = lambda: _rng.normal(0, 1, (h, w)).astype(np.float32)
    return (1 + cv2.GaussianBlur(nz(), (0, 0), 1.1) * .035 + cv2.GaussianBlur(nz(), (0, 0), 9) * .32 + cv2.GaussianBlur(nz(), (0, 0), sigmaX=14, sigmaY=.8) * .05).astype(np.float32)
TEX = _tex(RH, RW)
def _static():
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = (np.array([.058, .050, .054], np.float32) + (np.exp(-((X - CX) ** 2 + (Y - CY) ** 2) / (2 * 720 ** 2)) * .034)[..., None] * np.array([1.0, .92, .9], np.float32)).astype(np.float32)
    # 六角形の影（下の板に落ちる）
    big = np.array([(CX + (R + 20) * math.cos(math.radians(90 + 60 * k)) + 8, CY - (R + 20) * math.sin(math.radians(90 + 60 * k)) + 14) for k in range(6)])
    sh = np.zeros((H, W), np.float32); cv2.fillPoly(sh, [np.round(big * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4); sh = cv2.GaussianBlur(sh, (0, 0), 16); bg *= (1 - .5 * sh)[..., None]
    # まだ光っていない板（つや消しの濃い板）
    plate = (np.array([.105, .094, .100], np.float32)[None, None] * TEX[..., None]).astype(np.float32)
    # 枠：真鍮色のふち。光の側（左上）は明るく、反対側は暗く
    rim = np.zeros((H, W, 4), np.float32); cen = np.array([CX, CY]); LD = np.array([-.6, -.8]); P_ = HEXP + (X0, Y0); bw = 15.0
    Pm = cen + (P_ - cen) * (1 + (bw / 2 - 2.0) / (APO * R))                        # 枠の線の中心（内側のふちが、壁より 2 画素ぶん中に入る）
    for p, q in zip(Pm, np.roll(Pm, -1, 0)):
        e = q - p; n = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        if (p + q) @ n / 2 - cen @ n < 0: n = -n
        lit = float(n @ LD); c = np.array([.56, .43, .27], np.float32) * (1 + (.34 if lit > 0 else .46) * lit)
        cv2.line(rim, _fx(p), _fx(q), (float(c[0]), float(c[1]), float(c[2]), 1.0), int(bw), cv2.LINE_AA, 4)
        pi_, qi_ = p - n * (bw / 2 - 1.5), q - n * (bw / 2 - 1.5); ci = np.clip(c * (1 - .5 * lit) * .78, 0, 1)   # 内側の面（光と反対の側が明るい）
        cv2.line(rim, _fx(pi_), _fx(qi_), (float(ci[0]), float(ci[1]), float(ci[2]), 1.0), 3, cv2.LINE_AA, 4)
    for p in Pm: cv2.circle(rim, _fx(p), int(bw / 2 * 16), (.60, .47, .30, 1.0), -1, cv2.LINE_AA, 4)
    rim[..., :3] *= _tex(H, W)[..., None] ** .6
    return bg, plate, rim
BG, PLATE, RIM = _static()
RCP = RC * R
def _bead():
    """中心のガラス玉：中は透けて、ふちだけ光る。左上にハイライト"""
    n = int(RCP + 10); y, x = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32); d = np.hypot(x, y) / RCP
    edge = np.clip(1 - np.abs(d - .965) / .05, 0, 1) ** 1.5; inner = np.clip(d, 0, 1) ** 5 * (d <= 1)
    side = .55 + .45 * (-(x * -.6 + y * -.8) / (np.hypot(x, y) + 1e-6))               # 光の反対側（右下）の内側が明るい
    a = np.clip(edge * .75 + inner * .22 * side, 0, 1) * np.clip((1.02 - d) / .03, 0, 1)
    hl = np.exp(-(((x + RCP * .42) / (RCP * .2)) ** 2 + ((y + RCP * .48) / (RCP * .12)) ** 2)); a = np.clip(a + hl * .5, 0, 1)
    col = np.ones((2 * n + 1, 2 * n + 1, 3), np.float32) * np.array([.95, .93, .88], np.float32)
    dark = np.clip(1 - d, 0, 1) ** .5 * .16 * (d <= 1)                               # 玉の中は少し暗い
    return np.dstack([col, a]).astype(np.float32), dark.astype(np.float32), n
BEAD, BEAD_DK, BN = _bead()
G3, G5, G9, G14, G40 = T.glow(3), T.glow(5), T.glow(9), T.glow(14), T.glow(40)
_WT = np.array([w[0] for w in WALLS])
CREAM = (246, 240, 228, 255); AMB = (236, 196, 110, 255)

def drain(t):
    """100% のあと：光が外側から中心の玉へ吸いこまれる。半径（画素）を返す。None＝まだ"""
    u = (t - (TE + DR0)) / 1.0
    if u <= 0: return None
    u = min(1.0, u); return (R + 30) * (1 - u * u * (3 - 2 * u)) - 26 * u
def compose(P, heads, fi):
    t = fi / FPS; buf = BG.copy(); roi = buf[Y0:Y0 + RH, X0:X0 + RW]
    a = P.cov.astype(np.float32) / 255; rho = drain(t)
    if rho is not None: a = a * np.clip((rho - DIST) / 26 + .5, 0, 1)
    core = cv2.GaussianBlur(P.core, (0, 0), 1.25)
    lit = P.paint * ((.50 + .46 * core + .26 * P.age) * (.9 + .1 * TEX))[..., None]
    body = PLATE * (1 - a[..., None]) + lit * a[..., None]
    n = count_at(min(t, TE)); fr = P.fresh * a; gl = cv2.GaussianBlur(fr, (0, 0), 5)
    body = 1 - (1 - body) * (1 - np.clip(fr[..., None] * (P.paint * .35 + .5) * .5 + gl[..., None] * (P.paint * .7 + .3) * .22 / (1 + n / 90), 0, .8))
    body[BN_Y - BN:BN_Y + BN + 1, BN_X - BN:BN_X + BN + 1] *= (1 - BEAD_DK)[..., None]
    roi[:] = roi * (1 - HEXA[..., None]) + body * HEXA[..., None]
    n = count_at(min(t, TE)); hs = 1.0 if n < 24 else .82 if n < 96 else .62; ha = 1 - T.sstep(TE + .3, TOFF, t)
    # 壁に当たった所・玉に当たった所が、ほんのり光る
    if ha > 0:
        for i in range(int(np.searchsorted(_WT, t - .14)), int(np.searchsorted(_WT, t))):
            tw, x, y = WALLS[i]; p = px(x, y); T.add_glow(buf, G9 if n < 96 else G5, p[0] + X0, p[1] + Y0, (255, 226, 176), .42 * math.exp(-(t - tw) / .05) * ha)
        for i in range(int(np.searchsorted(_ST, t - .5)), int(np.searchsorted(_ST, t))):
            ts, x, y, _ = SPLITS[i]; p = px(x, y); T.add_glow(buf, G14, p[0] + X0, p[1] + Y0, (255, 236, 200), .55 * math.exp(-(t - ts) / .12) * ha)
    k = int(np.searchsorted(_ST, t)); since = t - _ST[k - 1] if k else 9.0
    bg_ = .30 * math.exp(-since / .22) * ha
    if rho is not None: bg_ = max(bg_, .5 * math.sin(math.pi * min(1.0, (t - (TE + DR0)) / 1.15)) ** .8)
    if bg_ > .01: T.add_glow(buf, G40, CX, CY, (255, 232, 190), bg_)
    T.paste(buf, BEAD, int(CX) - BN, int(CY) - BN)
    buf[RY0:RY1, RX0:RX1] = buf[RY0:RY1, RX0:RX1] * (1 - RIMA) + RIMC
    # 光の頭（中心が白く、まわりに色のにじみ。1コマの中の動きを3つに分けて置く）
    if ha > 0:
        gc, gw = (G14, G5) if hs > .9 else (G9, G3) if hs > .7 else (G9, G3)
        for pa, pb, c in heads:
            col = tuple(float(v) for v in (c * .75 + .25) * 255)
            for q in (.2, .6, 1.0):
                x = pa[0] + (pb[0] - pa[0]) * q + X0; y = pa[1] + (pb[1] - pa[1]) * q + Y0
                T.add_glow(buf, gc, x, y, col, .30 * hs * ha); T.add_glow(buf, gw, x, y, (255, 250, 238), .46 * hs * hs * ha)
    if t <= 1e-9 or t > DUR - .5:                                                    # 最初の1本は、中心の玉の中から出る
        g = 1.0 if t <= 1e-9 else T.sstep(DUR - .5, DUR - .1, t)
        T.add_glow(buf, G14, CX, CY, tuple(float(v) for v in (colour(0, 0, math.cos(TH0), math.sin(TH0)) * .75 + .25) * 255), .9 * g); T.add_glow(buf, G5, CX, CY, (255, 250, 238), 1.0 * g)
    if rho is None: pc = P.filled() / TOT
    else: pc = float(np.searchsorted(DSORT, rho)) / TOT
    full = rho is None and t >= TE
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("中心の玉に当たるたび、光は2本になる", "Each hit on the center bead splits the beam in two"), 38, 840, (232, 226, 214, 255), bold=False)
        T.fit_text(d, (W / 2, 232), T.tr("六角形は、すき間なく埋まる？", "Will it fill every last gap?"), 60, 840, CREAM)
        s = "100" if full else f"{math.floor(pc * 1000) / 10:.1f}"; f = T.fnt(92); fu = T.fnt(48, False); w1 = d.textlength(s, font=f); w2 = d.textlength("%", font=fu); x = W / 2 - (w1 + 10 + w2) / 2
        d.text((x, 392), s, font=f, fill=AMB, anchor="lm"); d.text((x + w1 + 10, 406), "%", font=fu, fill=AMB, anchor="lm")
        nn = n if t < TOFF else 1; al = int(255 * (min(1, max(0, (TOFF + .2 - t) / .2)) if t < TOFF + .2 else T.sstep(DUR - .6, DUR - .2, t)))
        if al > 0:
            s2 = T.tr(f"光　{nn} 本", f"{nn} beam" + ("" if nn == 1 else "s")); T.fit_text(d, (W / 2, 1596), s2, 50, 840, (232, 226, 214, al), bold=False)
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
BN_X, BN_Y = int(CX) - X0, int(CY) - Y0
RY0, RY1, RX0, RX1 = Y0 - 20, Y0 + RH + 20, X0 - 20, X0 + RW + 20
RIMA = RIM[RY0:RY1, RX0:RX1, 3:4].copy(); RIMC = (RIM[RY0:RY1, RX0:RX1, :3] * RIMA).copy()

def frames(want=None):
    """コマを順に作る（塗りは前のコマからの積み重ね）。want＝作るコマ番号の集まり（None なら全部）。NF 番め（最後）＝0 番め（最初）"""
    P = Painter(SEGS); f0 = None; last = max(want) if want else NF
    for fi in range(0, min(last, NF) + 1):
        heads = []
        if fi > 0:
            if fi / FPS <= TOFF: heads = P.step()
            else: P.fresh *= .86; P.age *= .991
        if fi == NF: P = Painter(SEGS); heads = []
        if want is None or fi in want:
            im = compose(P, heads, 0 if fi == NF else fi)
            yield fi, im

# ---------- 音 ----------
def audio(path):
    a = T.Audio(DUR + .1, lo=62, hi=88, mat=MAT, chord_len=DUR / 16, max_same=3, window=.012)   # 和音は全体でカノン進行ちょうど2周
    SL = .2; slots = {}
    for t, x, y in WALLS:
        if t < TOFF: slots.setdefault(int(t / SL), [[], []])[0].append((t, x, y))
    for t, x, y, n in SPLITS:
        if t < TOFF: slots.setdefault(int(t / SL), [[], []])[1].append((t, x, y))
    k = 0
    for s in sorted(slots):
        wl, sp = slots[s]; fade = 1 - T.sstep(TE + .3, TOFF, (s + .5) * SL)
        if fade <= .05: continue
        if sp:
            m = len(sp); t0 = sp[0][0]; u = .34 + .13 * min(5.0, math.log2(1 + m)); vel = min(.92, .58 + .08 * math.log2(1 + m)); nn = 1 if m < 6 else 2 if m < 20 else 3
            for j in range(nn): a.hit(t0 + .036 * j, min(.99, u + .12 * j - .1 * (nn - 1) / 2), vel * fade * (1 - .1 * (nn - 1 - j))); k += 1   # たくさん分かれる瞬間は、下から上へ流す
        elif wl:
            t0, x, y = wl[0]; a.hit(t0, .08 + .3 * (y + 1) / 2, (.34 + .04 * min(4, len(wl))) * fade); k += 1                                # 壁：低く弱く（高い所ほど少し高い）
    kept = a.write(path, room=(.06, .5)); return k, kept

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_hexfill", exist_ok=True); os.makedirs("output", exist_ok=True)
    if cmd == "scan":   # 最初の1本の向きを変えて、最初の分かれ・100% の時刻・本数をくらべる
        for th in [float(x) for x in sys.argv[2].split(",")]:
            segs, sp, wl = simulate(th0=math.radians(th)); ts = [round(s[0], 1) for s in sp[:8]]; tab, te = fill_table(segs, 62.0)
            def tat(p): return next((round(t, 1) for t, n in tab if n >= p * TOT), None)
            print(th, "分かれ", ts, "50%", tat(.5), "90%", tat(.9), "99%", tat(.99), "99.9%", tat(.999), "100%", te and round(te, 2), "本数", 1 + sum(1 for s in sp if s[0] <= (te or 62)), flush=True)
        sys.exit()
    print("長さ", round(DUR, 2), "秒 ／ 100% の時刻", round(TE, 2), "／ コマ", NF, "／ そのときの本数", count_at(TE), "／ 玉の半径(px)", round(RCP, 1), "／ 速さ(px/秒)", round(V * R))
    if cmd == "nums":
        tab, te = fill_table(SEGS, 74.0)
        def tat(p): return next((round(t, 1) for t, n in tab if n >= p * TOT), None)
        print("最初の分かれ（秒）", [round(s[0], 2) for s in SPLITS[:12]])
        print("埋まった割合 → 秒", {p: tat(p) for p in (.1, .25, .5, .75, .9, .95, .99, .995, .999, 1.0)}, "／ 数える画素", TOT)
        print("5秒ごとの本数", {s: count_at(s) for s in range(0, int(TE) + 1, 5)})
        print("最後の 300 画素が埋まる様子（秒, 残り）", [(round(t, 2), TOT - n) for t, n in tab if TOT - n < 300][::12][:14])
        wt = np.array([w[0] for w in WALLS if w[0] < TE]); print("壁に当たる回数（5秒ごとの1秒あたり）", [round(((wt >= s) & (wt < s + 5)).sum() / 5, 1) for s in range(0, int(TE), 5)])
        n, kept = audio("build_hexfill/a_nums.wav"); print("音の数", n, "残した音", kept, "／ 1秒あたり", round(kept / TE, 2))
        sys.exit()
    if cmd == "stills":
        ats = [0, int(.05 * NF), int(.16 * NF), int(.33 * NF), int(.55 * NF), int(.8 * NF), int(TE * FPS) + 20, int((TE + 1.7) * FPS), NF - 12, NF]
        want = set(ats); ims = {}
        for fi, im in frames(want): ims[fi] = im; cv2.imwrite(f"build_hexfill/s_{ats.index(fi)}.jpg", cv2.cvtColor(im, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        sheet = np.hstack([cv2.resize(ims[f], (W // 3, H // 3), interpolation=cv2.INTER_AREA) for f in ats[:5]]); sheet2 = np.hstack([cv2.resize(ims[f], (W // 3, H // 3), interpolation=cv2.INTER_AREA) for f in ats[5:]])
        cv2.imwrite(f"build_hexfill/sheet_{T.LANG}.jpg", cv2.cvtColor(np.vstack([sheet, sheet2]), cv2.COLOR_RGB2BGR)); print("最初と最後のコマが同じ：", bool(np.array_equal(ims[0], ims[NF])), f"build_hexfill/sheet_{T.LANG}.jpg"); sys.exit()
    if cmd == "strip":   # 最初に玉に当たる前後を 10 コマ並べる
        f0 = int(SPLITS[0][0] * FPS) - 3; want = set(range(f0, f0 + 20, 2)); ims = [im[int(CY) - 260:int(CY) + 260, int(CX) - 260:int(CX) + 260] for fi, im in frames(want)]
        cv2.imwrite("build_hexfill/strip.jpg", cv2.cvtColor(np.vstack([np.hstack(ims[:5]), np.hstack(ims[5:])]), cv2.COLOR_RGB2BGR)); print("build_hexfill/strip.jpg"); sys.exit()
    out = f"output/hexfill1_{T.LANG}.mp4"; wav = f"build_hexfill/a_{T.LANG}.wav"; print("音", audio(wav))
    gen = frames(); T.encode(NF + 1, lambda i: next(gen)[1], wav, out); print(out)
