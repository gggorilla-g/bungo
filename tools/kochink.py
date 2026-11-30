# kochink.py — 玉が辺を通るたびに角が生え、その角をビンのインクで塗る。周りは無限にのびる。インクは足りる？（縦のショート 1080×1920・60コマ）
#   kochgrow1 の作り直し（持ち主 11/30「もっとギミック増やして最後が予想つきそうでつかないくらいの」）
#   参考（2026-11-29 持ち主が録画を送付）：玉が多角形の辺を走り、通った辺から新しい角が育ってコッホ雪片になる型。まねたのは しくみ だけ
#   決まり（1つ）：玉 A が段 k の線を1周するあいだに、すぐ後ろの玉 B が、辺ごとに外向きの角（正三角形）を描く。角はできた順にビンのインクで塗る
#     ビンのインクは、はじめの三角形の広さの 0.6 倍（画面の上でも、ビンの中の液の面積がちょうどその広さ）。三角形はもう塗ってある
#     ビンの中は、1周ぶんずつ色の層に分かれている（1周め 1/3、2周め 4/27、3周め 16/243 … 層は 4/9 倍ずつうすくなる）
#   段：1〜5周め（辺 3 → 3072、拍がだんだん細かくなる） → 転：玉が速くなり 6〜10周め（辺 312万本）、ビンの底の髪の毛ほどの層が次々に消える → 結：どこまで行っても少しだけ残る。ぴったり0になるのは「無限周め」
#   6周めからの角は1画素より小さいので、線は 6段め（12288本）の形のまま描く。数（辺・インク）は決まりどおりに進める
#   音：B が新しい角の角（かど）を曲がった瞬間だけ（とがった先ほど高い）。同じ瞬間の音は1つに間引く。材質は竹（kochgrow1 と同じ音で、絵と決まりを作り直した）
#   python3 tools/kochink.py stats ／ stills ／ frame <秒> <png> ／ all（LANG_OUT=en で英語）→ output/kochink1_<ja|en>.mp4
import math, os, sys, bisect
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
B = "build_kochink"; os.makedirs(B, exist_ok=True)
MAT = os.environ.get("MAT", "bamboo")
CX, CY, R = 540.0, 870.0, 392.0
SLOW = [2.8, 3.6, 4.6, 5.4, 5.8]                       # 1〜5周め（秒）。それぞれのあとに息つぎ
FAST = [1.9, 1.25, .85, .6, .45]                        # 6〜10周め：だんだん速く（息つぎなし）
LAPS = SLOW + FAST; NL = len(LAPS); GMAX = 6
PAUSE, CODA, REW = .70, 3.6, 1.0
COL = [(120, 170, 226), (170, 130, 214), (226, 120, 150), (240, 150, 120), (242, 200, 110), (226, 238, 248)]
def lapcol(k): return COL[min(k + 1, 5)] if k < 5 else [(214, 228, 244), (196, 214, 238), (178, 200, 232), (160, 186, 226), (146, 172, 220)][k - 5]

# ---------- 形 ----------
def koch_gens(n):
    a = [np.array([CX + R * math.cos(math.radians(-90 + 120 * i)), CY + R * math.sin(math.radians(-90 + 120 * i))]) for i in range(3)]
    g = [np.array(a + [a[0]])]
    for _ in range(n):
        P = g[-1]; d = (P[1:] - P[:-1]) / 3; p1 = P[:-1] + d; p3 = P[:-1] + 2 * d
        c, s = math.cos(-math.pi / 3), math.sin(-math.pi / 3); ap = p1 + np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c], 1)
        out = np.empty((len(P) - 1) * 4 + 1, dtype=object); arr = np.zeros(((len(P) - 1) * 4 + 1, 2)); arr[0] = P[0]
        arr[1::4] = p1; arr[2::4] = ap; arr[3::4] = p3; arr[4::4] = P[1:]; g.append(arr)
    return g
G = koch_gens(GMAX)
assert np.hypot(G[1][2, 0] - CX, G[1][2, 1] - CY) > np.hypot(G[0][0, 0] - CX, G[0][0, 1] - CY) * .9   # 角が外向き
def nseg(k): return 3 * 4 ** k
def geo(k): return min(k, GMAX)                         # 描く段（6段めより先は形が変わって見えない）
def pos(k, p):
    g = G[geo(k)]; n = len(g) - 1; x = min(max(p, 0.0), .999999) * n; i = int(x); f = x - i; return g[i] * (1 - f) + g[i + 1] * f

# ---------- 時間 ----------
T0 = []; t = 0.0
for k, d in enumerate(LAPS):
    T0.append(t); t += d + (PAUSE if k < len(SLOW) else 0)
T_END = T0[-1] + LAPS[-1]; DUR = T_END + CODA + REW
def state(t):
    for k in range(NL):
        if t < T0[k] + LAPS[k]: return ("lap", k, (t - T0[k]) / LAPS[k]) if t >= T0[k] else ("pause", k)
    if t < T_END + CODA: return ("coda",)
    return ("rew", min(1.0, (t - T_END - CODA) / REW))

# ---------- インク ----------
INK0 = .6                                               # ビンの量（三角形の広さを1として）
def tip_area(k): return 1 / 9 ** (k + 1)                # 周 k で生える角1つの広さ
LAYER = [nseg(k) * tip_area(k) for k in range(60)]      # 周 k で使う量（1/3, 4/27, …）
def used(t):
    """t までに使ったインク（角を描いている途中の分も、描けた割合だけ）"""
    s = state(t); u = 0.0
    if s[0] == "lap":
        k, p = s[1], s[2]; u = sum(LAYER[:k]); x = p * nseg(k + 1)                     # B の位置（新しい段の頂点の番号）
        full = int(max(0, x - 3) // 4 + (1 if x >= 3 else 0)) if x >= 3 else 0
        part = min(1.0, max(0.0, (x - 4 * full - 1) / 2)) if full < nseg(k) else 0.0
        return u + (full + part) * tip_area(k)
    if s[0] == "pause": return sum(LAYER[:s[1]])
    if s[0] == "coda": return sum(LAYER[:NL])
    return sum(LAYER[:NL]) * (1 - T.sstep(0, 1, s[1]))
def edges(t):
    s = state(t)
    if s[0] == "lap": k, p = s[1], s[2]; m = int(p * nseg(k + 1)) // 4; return nseg(k) + 3 * m
    if s[0] == "pause": return nseg(s[1])
    if s[0] == "coda": return nseg(NL)
    return nseg(int(round(NL * (1 - T.sstep(0, 1, s[1])))))

# ---------- 当たり ----------
def hits():
    out = []
    for k, d in enumerate(LAPS):
        g = G[geo(k + 1)]; n = len(g) - 1; r = np.hypot(g[:, 0] - CX, g[:, 1] - CY); r0, r1 = r.min(), r.max()
        step = max(1, int(math.ceil(n / (d * 60))))                                     # 速い周は、角を間引いて拾う（どのみち同じ瞬間の音は1つ）
        for i in range(step, n + 1, step): out.append((T0[k] + d * i / n, (r[i] - r0) / (r1 - r0 + 1e-9), k, i))
    return out
HITS = hits(); HT = [h[0] for h in HITS]

def stats():
    print("長さ", round(DUR, 1), "秒")
    left = INK0
    for k, d in enumerate(LAPS):
        left -= LAYER[k]; print(f"{k+1}周め {d}s 辺 {nseg(k):,}→{nseg(k+1):,}  角1つ {tip_area(k):.2e}  この周で使う {LAYER[k]:.5f}  残り {left:.6f}（ビンの {100*left/INK0:.4f}%）")
    print("ビンの層の高さ（px, ビン 214px）", [round(214 * LAYER[k] / INK0, 2) for k in range(10)])

# ---------- 絵 ----------
YA, YB = 440, 1300
JX0, JX1, JY0, JY1 = 270, 830, 1400, 1614              # ビンの内側（幅 560 × 高さ 214 → 面積が三角形の 0.6 倍）
JAR_PX = (JX1 - JX0) * (JY1 - JY0)
TRI_PX = 3 * math.sqrt(3) / 4 * R * R
BG = None; SPR = {}; SHADE = None; FILLC = {}
def spr(c):
    if c not in SPR: SPR[c] = T.sprite(c, 11)
    return SPR[c]
def c01(c, a=1.0): return np.asarray(c, np.float32) / 255 * a
def poly(L, P, c, th):
    if len(P) < 2: return
    pts = np.round((np.asarray(P) - (0, YA)) * 16).astype(np.int32).reshape(-1, 1, 2); cv2.polylines(L, [pts], False, tuple(float(v) for v in c), th, cv2.LINE_AA, 4)
def tips(k, j0, j1):
    g = G[k + 1]; idx = np.arange(j0, j1) * 4; return np.stack([g[idx + 1], g[idx + 2], g[idx + 3]], 1)
def fill_poly(F, tri, c):
    if len(tri) == 0: return
    pts = np.round((tri - (0, YA)) * 16).astype(np.int32); cv2.fillPoly(F, list(pts), tuple(float(v) for v in c), cv2.LINE_AA, 4)
def base_fill(k):
    """三角形と、k 周めまでに塗りおえた角"""
    if k not in FILLC:
        F = np.zeros((YB - YA, W, 3), np.float32); fill_poly(F, G[0][:3][None], c01(COL[0], .30))
        for q in range(min(k, 5)): fill_poly(F, tips(q, 0, nseg(q)), c01(lapcol(q), .40))
        FILLC[k] = F
    return FILLC[k].copy()
def paint(buf, F):
    global SHADE
    if SHADE is None:                                     # 塗りに、光の向き（左上）と、ごくうすいむら（インクらしさ）
        yy, xx = np.mgrid[YA:YB, 0:W].astype(np.float32); sh = 1 + .16 * (-(xx - CX) * .5 - (yy - CY) * .8) / R
        nz = cv2.resize(np.random.default_rng(5).normal(0, 1, ((YB - YA) // 40, W // 40)).astype(np.float32), (W, YB - YA), interpolation=cv2.INTER_CUBIC)
        SHADE = (sh + .05 * nz)[..., None].astype(np.float32)
    reg = buf[YA:YB]; reg[:] = 1 - (1 - reg) * (1 - np.clip(F * SHADE, 0, .9))
def glow_lines(buf, L, halo=.5):
    small = cv2.resize(L, (W // 4, (YB - YA) // 4), interpolation=cv2.INTER_AREA); h = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.6), (W, YB - YA), interpolation=cv2.INTER_LINEAR)
    g = cv2.GaussianBlur(L, (0, 0), .7) + h * halo; reg = buf[YA:YB]; reg[:] = 1 - (1 - reg) * (1 - np.clip(g, 0, .95))

JAR = None
def jar_assets():
    """ビンのガラス（RGBA）と、液のつや"""
    global JAR
    if JAR is None:
        pad = 14; w, h = JX1 - JX0 + 2 * pad, JY1 - JY0 + 2 * pad + 30; S = 3
        yy, xx = np.mgrid[0:h * S, 0:w * S].astype(np.float32) / S
        rad = 26; qx = np.abs(xx - w / 2) - (w / 2 - pad + 6 - rad); qy = np.abs(yy - (h + 30) / 2 - 0) - ((h - 30) / 2 - pad + 6 - rad)
        sd = np.sqrt(np.clip(qx, 0, None) ** 2 + np.clip(qy, 0, None) ** 2) + np.minimum(np.maximum(qx, qy), 0) - rad
        wall = np.clip(1 - np.abs(sd + 3) / 3.2, 0, 1)                                        # ガラスの厚み
        hl = np.exp(-((xx - pad - 22) / 7) ** 2) * (sd < -4) * np.clip((yy - 40) / 60, 0, 1) * .35   # 左の映りこみ
        a = np.clip(wall * .55 + hl, 0, 1); rgb = np.ones((h * S, w * S, 3), np.float32) * np.array([.80, .86, .94], np.float32)
        rgba = np.dstack([rgb, a]); rgba = cv2.resize(rgba, (w, h), interpolation=cv2.INTER_AREA)
        JAR = (rgba, JX0 - pad, JY0 - pad - 30)
    return JAR
# ビンの拡大：液の高さがビンの 1割を切るたびに、縦を10倍に拡大する（0.45秒でなめらかに）
_ZT = None
def zoom(t):
    global _ZT
    if _ZT is None:
        ts = np.arange(0, DUR + 1, 1 / FPS); ex = np.zeros(len(ts)); cur = 0
        for n, tt in enumerate(ts):
            fr = (INK0 - used(tt)) / INK0
            while fr * 10 ** cur < .095 and cur < 4: cur += 1
            if state(tt)[0] == "rew": cur = 0
            ex[n] = cur
        sm = ex.copy(); last = 0.0; t_ch = -9; prev = 0
        for n in range(len(ts)):
            if ex[n] != prev: t_ch, last, prev = ts[n], sm[n - 1], ex[n]
            sm[n] = last + (ex[n] - last) * T.sstep(t_ch, t_ch + .45, ts[n])
        _ZT = sm
    return 10 ** float(_ZT[min(len(_ZT) - 1, int(t * FPS))])
def draw_jar(buf, ink_left, Z=1.0):
    rgba, x0, y0 = jar_assets(); hj = JY1 - JY0
    reg = buf[JY0:JY1, JX0:JX1]; reg *= .82; reg += np.array([.03, .035, .05], np.float32)          # ビンの中は少し暗いガラス色
    level = hj * ink_left / INK0 * Z                                                                # 液の高さ（面積がそのままインクの量）
    y = float(hj); yy = np.arange(hj, dtype=np.float32)[:, None]; xx = np.arange(JX1 - JX0, dtype=np.float32)[None, :]
    tail = INK0 - sum(LAYER[:NL])                                                                 # 10周めより先の分（いちばん下）
    layers = [(tail, (130, 150, 200))] + [(LAYER[k], lapcol(k)) for k in range(NL - 1, -1, -1)]   # 下から：無限の先 → 10周め → … → 1周め
    used_ = INK0 - ink_left; top_left = used_                                                     # 上から使う
    acc = 0.0
    for (amt, col) in layers:
        lo_y = hj - hj * acc / INK0 * Z; acc += amt; hi_y = hj - hj * acc / INK0 * Z                       # この層の下と上（画面の y）
        top = max(hi_y, hj - level)
        if top >= lo_y: continue
        m = np.clip(lo_y - yy, 0, 1) * np.clip(yy - top + 1, 0, 1)                               # 層の範囲（ふちは半画素でなめらか）
        c = c01(col, .78) * (1.06 - .10 * xx / (JX1 - JX0)) [..., None]                         # 左が少し明るい
        line = np.exp(-((yy - hi_y) / .7) ** 2) * (.35 if hi_y > hj - level + 1 else 0.0)        # 層のさかい目のうすい線
        reg[:] = reg * (1 - m[..., None]) + c * (1 - line)[..., None] * m[..., None]
    if level > .3:                                                                              # 液の面：明るい線と、やわらかい光
        sy = hj - level; g = np.exp(-((yy - sy) / 1.2) ** 2) * .45 + np.exp(-((yy - sy) / 7) ** 2) * .10
        reg[:] = 1 - (1 - reg) * (1 - np.clip(g[..., None] * np.array([.95, .97, 1.0], np.float32), 0, .9))
    T.paste(buf, rgba, x0, y0)

def make_frame(i):
    global BG
    if BG is None: BG = T.background((CX, CY))
    t = i / FPS; buf = BG.copy(); s = state(t)
    L = np.zeros((YB - YA, W, 3), np.float32); balls = []
    if s[0] == "lap":
        k, p = s[1], s[2]; gk, gk1 = geo(k), geo(k + 1)
        if k < 5:                                                                                 # 塗り：三角形＋終わった周の角＋この周で描けた角
            F = base_fill(k); x = p * nseg(k + 1); full = int((x - 3) // 4) + 1 if x >= 3 else 0
            fill_poly(F, tips(k, 0, min(full, nseg(k))), c01(lapcol(k), .40))
            if full < nseg(k):
                part = min(1.0, max(0.0, (x - 4 * full - 1) / 2))
                if part > 0: fill_poly(F, tips(k, full, full + 1), c01(lapcol(k), .40 * part + .25 * part * (1 - part)))
        else: F = base_fill(5)
        paint(buf, F)
        for j in range(min(k, 5)): poly(L, G[j], c01(lapcol(j - 1) if j else COL[0], .22 * .6 ** (min(k, 5) - 1 - j)), 2)   # 前の段の線（うすく）
        ga = G[gk]; na = len(ga) - 1; ia = int(min(p, .999999) * na)
        if gk != gk1:
            poly(L, np.vstack([pos(k, p)[None], ga[ia + 1:]]), c01(lapcol(k - 1) if k else COL[0], .95), 3)                   # まだの辺
            gb = G[gk1]; ib = int(min(p, .999999) * (len(gb) - 1)); poly(L, np.vstack([gb[:ib + 1], pos(k + 1, p)[None]]), c01(lapcol(k), .95), 3)   # 描けた所
            Wl = np.zeros_like(L); back = max(1, int(round((len(gb) - 1) / LAPS[k] * .30 / 4)))
            for q in range(4):
                j0 = max(0, ib - back * (q + 1)); j1 = ib - back * q
                if j1 < 0: continue
                seg = gb[j0:j1 + 1]
                if q == 0: seg = np.vstack([seg, pos(k + 1, p)[None]])
                poly(Wl, seg, (.55 * (1 - q / 4),) * 3, 3)
            L += Wl
        else:                                                                                     # 6周めから：形は 6段めのまま、光の帯が速く回る
            poly(L, G[GMAX], c01(lapcol(k), .85), 3); gb = G[GMAX]; ib = int(min(p, .999999) * (len(gb) - 1)); back = max(4, int(len(gb) * .05))
            for q in range(4):
                if ib - back * q >= 0: poly(L, gb[max(0, ib - back * (q + 1)):ib - back * q + 1], (.45 * (1 - q / 4),) * 3, 3)
        balls = [(k, p, lapcol(k - 1) if k else COL[0]), (k + 1, p, lapcol(k))]
    elif s[0] in ("pause", "coda"):
        k = s[1] if s[0] == "pause" else NL; F = base_fill(k); paint(buf, F)
        for j in range(min(k, GMAX)): poly(L, G[j], c01(lapcol(j - 1) if j else COL[0], .22 * .6 ** (min(k, GMAX) - 1 - j)), 2)
        e = 1 - (T0[k] - t) / PAUSE if s[0] == "pause" else 1.0
        poly(L, G[geo(k)], c01(lapcol(k - 1) if k else COL[0], .95), 3)
        balls = [(k, 0.0, lapcol(k - 1) if k else COL[0])]
    else:
        e = T.sstep(0, 1, s[1]); kf = min(GMAX, 6) * (1 - e); k = int(math.floor(kf)); fr = kf - k
        paint(buf, base_fill(min(5, k + (1 if fr > .5 else 0))))
        poly(L, G[k], c01(lapcol(k - 1) if k else COL[0], .95 * (1 - fr)), 3)
        if fr > 0 and k + 1 <= GMAX: poly(L, G[k + 1], c01(lapcol(k), .95 * fr), 3)
        balls = [(0, 0.0, COL[0])]
    glow_lines(buf, L)
    a0, a1 = bisect.bisect_left(HT, t - .3), bisect.bisect_right(HT, t)                     # 曲がった角が光る
    if a1 > a0:
        gg = T.glow(9); st = max(1, (a1 - a0) // 16)
        for (th, u, k, j) in HITS[a0:a1:st]:
            x, y = G[geo(k + 1)][j]; T.add_glow(buf, gg, x, y, lapcol(k), .40 * (1 - (t - th) / .3) ** 2)
    for (k, p, c) in balls:
        if s[0] == "lap": dp = 1 / FPS / LAPS[s[1]]; pts = [tuple(pos(k, max(0.0, p - dp * q / 4))) for q in range(4, -1, -1)]
        else: pts = [tuple(pos(k, p))]
        T.blit_mb(buf, spr(tuple(c)), pts)
    left = INK0 - used(t); Z = zoom(t); draw_jar(buf, left, Z); n_e = edges(t); pct = 100 * left / INK0
    def draw(d):
        INK = (236, 238, 230, 255); SUB = (178, 184, 196, 255)
        if s[0] not in ("coda", "rew"):
            T.fit_text(d, (W / 2, 150), T.tr("角が生えるたびに、ビンのインクで塗る", "Each new spike gets painted with ink from the jar"), 46, 840, (196, 202, 212, 255), bold=False)
            T.fit_text(d, (W / 2, 226), T.tr("周りは無限にのびる。インクは足りる？", "The edge grows forever. Is there enough ink?"), 58, 840, INK)
        else:
            e = T.sstep(T_END + .4, T_END + 1.2, t) if s[0] == "coda" else 1 - T.sstep(0, .5, s[1]); al = int(255 * e)
            T.fit_text(d, (W / 2, 160), T.tr("足りる。ただし、ぴったり", "Enough. Exactly enough."), 66, 840, (242, 214, 140, al))
            T.fit_text(d, (W / 2, 238), T.tr("インクが0になるのは、無限周めのとき", "The ink only hits zero on lap infinity"), 42, 840, (196, 202, 212, al), bold=False)
        if Z > 1.5: T.fit_text(d, (JX1 - 14, JY0 + 22), T.tr(f"縦 ×{Z:,.0f}", f"×{Z:,.0f} tall"), 30, 220, (230, 232, 236, 220), anchor="rm", bold=False)
        ps = f"{pct:.0f}%" if pct >= 10 else (f"{pct:.1f}%" if pct >= 1 else (f"{pct:.2f}%" if pct >= .1 else f"{pct:.3f}%"))
        T.fit_text(d, (330, 1700), T.tr("辺", "Edges"), 32, 240, SUB, bold=False); T.fit_text(d, (330, 1756), f"{n_e:,}", 58, 330, INK)
        T.fit_text(d, (750, 1700), T.tr("インクの残り", "Ink left"), 32, 300, SUB, bold=False); T.fit_text(d, (750, 1756), ps, 58, 300, (242, 214, 140, 255) if s[0] == "coda" else INK)
    return T.to_frame(buf, draw, grain=i)

def audio(path):
    a = T.Audio(DUR, lo=62, hi=88, mat=MAT, max_same=1, window=.085)
    for (t, u, k, j) in HITS:
        vel = (.82 - .09 * k) if k < 5 else .48 + .04 * (k - 5)
        a.hit(t, .05 + .9 * u, vel=vel)
    return a.write(path)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; n = int(DUR * FPS)
    if cmd == "stats": stats()
    elif cmd == "stills": print(T.stills(n, make_frame, f"{B}/s_{T.LANG}", at=(.01, .15, .4, .62, .8, .93)))
    elif cmd == "frame": im = make_frame(int(float(sys.argv[2]) * FPS)); cv2.imwrite(sys.argv[3], im[..., ::-1])
    else:
        stats(); out = f"output/kochink1_{T.LANG}.mp4"; os.makedirs("output", exist_ok=True); wav = f"{B}/a_{T.LANG}.wav"; nn = audio(wav)
        T.encode(n, make_frame, wav, out); print(out, "音", nn, "個")
