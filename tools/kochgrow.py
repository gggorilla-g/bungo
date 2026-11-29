# kochgrow.py — 玉が辺を1本通るたびに、その辺のまん中から新しい角が生える。周りはどこまでも長くなる。では広さは？（縦のショート 1080×1920・60コマ）
#   参考（2026-11-29 持ち主が録画を送付）：玉が多角形の辺を走り、通った辺から新しい角が育ってコッホ雪片になる型（「How many sides does the Koch snowflake have?」）
#   まねたのは しくみ（玉が1周するたびに、辺ごとに角が生えて次の段になる）だけ。問い（辺の数ではなく「広さはどこまで？」）・色・文字・器（円の枠なし）・数の見せ方は自前
#   決まり：段 k の線の上を玉 A が一定の速さで1周する。A が辺を1本通るあいだに、すぐ後ろの玉 B が、その辺の外側に正三角形の角を描く（辺 → 4本）
#           1周で段が1つ進む（辺 3 → 12 → 48 → 192 → 768 → 3072）。周りの長さは1周ごとに 4/3 倍、広さは 1 → 1.33 → 1.48 → 1.55 → 1.58 → 1.59（→ 1.6 で止まる）
#   拍：B が新しい角の角（かど）を曲がるたびに1音。1周めは毎秒4音、2周めは毎秒13音、3周めからは細かい連打（同じ瞬間の音は1つに間引く）→ 段が上がるほど拍が細かくなる
#   音の高さ：曲がった角の、まん中からの遠さ（とがった先ほど高く、くぼみほど低い）。和音はカノン進行。材質は1本ごとに回す（この動画は竹）
#   最後：3072本の雪片が光り、広さの数だけを大きく見せる → 早回しで三角形に巻きもどって頭につなぐ
#   python3 tools/kochgrow.py stats ／ stills ／ all（LANG_OUT=en で英語、MAT=…）→ output/kochgrow1_<ja|en>.mp4
import math, os, sys, bisect
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
B = "build_kochgrow"; os.makedirs(B, exist_ok=True)
MAT = os.environ.get("MAT", "bamboo")
CX, CY, R = 540.0, 930.0, 405.0
LAPS = [2.8, 3.6, 4.8, 5.8, 6.6]                       # 段 k → k+1 の1周の秒数
PAUSE = .70                                             # 1周ごとの息つぎ（玉がてっぺんで一瞬止まり、新しい段の色が落ち着く）
CODA, REW = 3.0, 1.0                                    # 最後に見せる・巻きもどし
# 色（配色としてつながる5段＋雪）：空 → すみれ → 薔薇 → 珊瑚 → 金 → 雪
COL = [(120, 170, 226), (170, 130, 214), (226, 120, 150), (240, 150, 120), (242, 200, 110), (226, 238, 248)]

# ---------- 形 ----------
def koch_gens(n):
    a = [np.array([CX + R * math.cos(math.radians(-90 + 120 * i)), CY + R * math.sin(math.radians(-90 + 120 * i))]) for i in range(3)]   # てっぺん → 右下 → 左下（時計まわり）
    g = [np.array(a + [a[0]])]
    for _ in range(n):
        P = g[-1]; out = [P[0]]
        for i in range(len(P) - 1):
            p, q = P[i], P[i + 1]; d = (q - p) / 3; p1, p3 = p + d, p + 2 * d
            c, s = math.cos(-math.pi / 3), math.sin(-math.pi / 3); ap = p1 + np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c])
            if np.hypot(*(ap - (CX, CY))) < np.hypot(*((p1 + p3) / 2 - (CX, CY))): ap = p1 + np.array([d[0] * c + d[1] * s, -d[0] * s + d[1] * c])   # 外向きにする
            out += [p1, ap, p3, q]
        g.append(np.array(out))
    return g
G = koch_gens(len(LAPS))
NSEG = [len(g) - 1 for g in G]
def pos(k, p):
    """段 k の線の上で、1周のうち p（0..1）の位置"""
    n = NSEG[k]; x = min(p, .999999) * n; i = int(x); f = x - i; return G[k][i] * (1 - f) + G[k][i + 1] * f

# ---------- 時間の割りつけ ----------
T0 = []; t = 0.0
for k, d in enumerate(LAPS): T0.append(t); t += d + PAUSE
T_END_LAPS = T0[-1] + LAPS[-1]; DUR = T_END_LAPS + CODA + REW
def state(t):
    """('lap', k, p) ／ ('pause', k) ＝段 k ができたところ ／ ('coda',) ／ ('rew', e)"""
    for k in range(len(LAPS)):
        if t < T0[k] + LAPS[k]: return ("lap", k, max(0.0, (t - T0[k]) / LAPS[k])) if t >= T0[k] else ("pause", k)
    if t < T_END_LAPS + CODA: return ("coda",)
    return ("rew", min(1.0, (t - T_END_LAPS - CODA) / REW))

AREA = [1.0]
for k in range(len(LAPS)): AREA.append(AREA[-1] + NSEG[k] / 9 ** (k + 1))
def counts(t):
    s = state(t)
    if s[0] == "lap":
        k, p = s[1], s[2]; m = int(p * NSEG[k]); return NSEG[k] + 3 * m, (4 / 3) ** k * (1 + m / NSEG[k] / 3), AREA[k] + m / 9 ** (k + 1)
    k = s[1] if s[0] == "pause" else len(LAPS)
    if s[0] == "rew": k = max(0, int(round(len(LAPS) * (1 - s[1]))))
    return NSEG[k], (4 / 3) ** k, AREA[k]

# ---------- 当たり（B が新しい段の角を曲がる瞬間） ----------
def hits():
    out = []
    for k, d in enumerate(LAPS):
        g = G[k + 1]; n = NSEG[k + 1]; r = np.hypot(g[:, 0] - CX, g[:, 1] - CY); r0, r1 = r.min(), r.max()
        for i in range(1, n + 1):
            out.append((T0[k] + d * i / n, (r[i] - r0) / (r1 - r0 + 1e-9), k, i))
    return out
HITS = hits(); HT = [h[0] for h in HITS]

def stats():
    print("長さ", round(DUR, 1), "秒")
    for k, d in enumerate(LAPS): print(f"段{k}→{k+1}: 辺 {NSEG[k]}→{NSEG[k+1]}  1周 {d}s  角を曲がる {NSEG[k+1]} 回 = 毎秒 {NSEG[k+1]/d:.1f}  広さ {AREA[k+1]:.4f}  周り x{(4/3)**(k+1):.3f}")
    print("最初の音", round(HITS[0][0], 2), "秒")

# ---------- 絵 ----------
BG = None; SPR = {}
def spr(c):
    if c not in SPR: SPR[c] = T.sprite(c, 12)
    return SPR[c]
YA, YB = 470, 1400                                        # 線を描く帯（重い処理はこの中だけ）
def lines_layer(items):
    """items：[(段, 点の数（先頭からいくつ）, 色 0..1, 太さ)]。芯＋にじみの光の線"""
    L = np.zeros((YB - YA, W, 3), np.float32)
    for (k, upto, c, th) in items:
        P = G[k][:upto] if upto is not None else G[k]
        if len(P) < 2: continue
        pts = np.round((P - (0, YA)) * 16).astype(np.int32).reshape(-1, 1, 2); cv2.polylines(L, [pts], False, tuple(float(v) for v in c), th, cv2.LINE_AA, 4)
    return L
def glow_lines(buf, L, core=1.0, halo=.55):
    small = cv2.resize(L, (W // 4, (YB - YA) // 4), interpolation=cv2.INTER_AREA); h = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.6), (W, YB - YA), interpolation=cv2.INTER_LINEAR)
    g = cv2.GaussianBlur(L, (0, 0), .7) * core + h * halo; reg = buf[YA:YB]; reg[:] = 1 - (1 - reg) * (1 - np.clip(g, 0, .95))

def c01(c, a=1.0): return np.asarray(c, np.float32) / 255 * a
def whiten(c, w): c = np.asarray(c, np.float32); return tuple(c * (1 - w) + 255 * w)

def make_frame(i):
    global BG
    if BG is None: BG = T.background((CX, CY))
    t = i / FPS; buf = BG.copy(); s = state(t); items = []; balls = []
    def ghosts(upto_k, a0=.26):
        for j in range(upto_k):
            a = a0 * .55 ** (upto_k - 1 - j); items.append((j, None, c01(COL[j], a), 2))
    if s[0] == "lap":
        k, p = s[1], s[2]; m = p * NSEG[k]; ia = int(m); ib = int(p * NSEG[k + 1])
        ghosts(k)
        items.append((k, None, c01(COL[k], .30), 2))                                              # 通りおえた辺は、うすく残す（角がどこから生えたか見える）
        rest = G[k][ia:]; items_rest = (rest, c01(COL[k], .95))
        items.append((k + 1, ib + 1, c01(COL[k + 1], .95), 3))
        L = lines_layer(items)
        if len(rest) >= 2:
            pts = np.round((np.vstack([pos(k, p), rest[1:]]) - (0, YA)) * 16).astype(np.int32).reshape(-1, 1, 2); cv2.polylines(L, [pts], False, tuple(float(v) for v in items_rest[1]), 3, cv2.LINE_AA, 4)
        tip = np.round((np.vstack([G[k + 1][ib], pos(k + 1, p)]) - (0, YA)) * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(L, [tip], False, tuple(float(v) for v in c01(COL[k + 1], .95)), 3, cv2.LINE_AA, 4)   # 最後の頂点から玉まで
        # 描いたばかりの所は白く光ってから色に落ち着く（別の層に描いて足す）
        Wl = np.zeros_like(L); nb = NSEG[k + 1]; back = max(1, int(round(nb / LAPS[k] * .30 / 4)))
        for q in range(4):
            j0 = max(0, ib - back * (q + 1)); j1 = ib - back * q
            if j1 < 0 or j1 - j0 < 0: continue
            seg = G[k + 1][j0:j1 + 1]
            if q == 0: seg = np.vstack([seg, [pos(k + 1, p)]])
            if len(seg) < 2: continue
            pts = np.round((seg - (0, YA)) * 16).astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(Wl, [pts], False, (.55 * (1 - q / 4),) * 3, 3, cv2.LINE_AA, 4)
        L = L + Wl
        glow_lines(buf, L)
        balls = [(k, p, COL[k]), (k + 1, p, COL[k + 1])]
    elif s[0] == "pause":
        k = s[1]; e = 1 - (T0[k] - t) / PAUSE; ghosts(k)
        L = lines_layer(items + [(k, None, c01(whiten(COL[k], .5 * (1 - e)), .95), 3)]); glow_lines(buf, L)
        balls = [(k, 0.0, COL[k])]
    elif s[0] == "coda":
        k = len(LAPS); e = (t - T_END_LAPS) / CODA; ghosts(k, .18)
        fl = math.exp(-((t - T_END_LAPS) / .5) ** 2)                                               # できた瞬間だけ少し明るい
        L = lines_layer(items + [(k, None, c01(whiten(COL[k], .3 * fl), .95), 3)]); glow_lines(buf, L, halo=.55 + .25 * fl)
        balls = [(k, 0.0, COL[k])]
    else:
        e = s[1]; kf = len(LAPS) * (1 - T.sstep(0, 1, e)); k = int(math.floor(kf)); fr = kf - k
        L = lines_layer([(k, None, c01(COL[k], .95 * (1 - fr) if k + 1 <= len(LAPS) and fr > 0 else .95), 3)] + ([(k + 1, None, c01(COL[k + 1], .95 * fr), 3)] if fr > 0 and k + 1 <= len(LAPS) else []))
        glow_lines(buf, L); balls = [(0, 0.0, COL[0])] if e > .85 else [(min(k + (1 if fr > .5 else 0), len(LAPS)), 0.0, COL[min(k + (1 if fr > .5 else 0), len(LAPS))])]
    # 曲がった角が光る（最近 0.3 秒、新しい段の色）
    a0, a1 = bisect.bisect_left(HT, t - .3), bisect.bisect_right(HT, t)
    if a1 > a0:
        gg = T.glow(9); step = max(1, (a1 - a0) // 20)
        for (th, u, k, j) in HITS[a0:a1:step]:
            x, y = G[k + 1][j]; T.add_glow(buf, gg, x, y, COL[k + 1], .45 * (1 - (t - th) / .3) ** 2)
    # 玉（1コマの中の動きを平均）
    for (k, p, c) in balls:
        if s[0] == "lap":
            dp = 1 / FPS / LAPS[s[1]]; pts = [tuple(pos(k, max(0.0, p - dp * q / 4))) for q in range(4, -1, -1)]
        else: pts = [tuple(pos(k, p))]
        T.blit_mb(buf, spr(c), pts)
    sides, per, area = counts(t)
    def draw(d):
        INK = (236, 238, 230, 255); SUB = (178, 184, 196, 255)
        if s[0] != "coda" and s[0] != "rew":
            T.fit_text(d, (W / 2, 150), T.tr("玉が辺を通るたびに、角が1つ生える", "Each edge the ball passes grows a new spike"), 48, 840, (196, 202, 212, 255), bold=False)
            T.fit_text(d, (W / 2, 228), T.tr("周りはのびつづける。広さはどこまで？", "The edge grows forever. And the area?"), 58, 840, INK)
        y = 1560; xs = (250, 540, 830)
        lab = (T.tr("辺", "Edges"), T.tr("周りの長さ", "Perimeter"), T.tr("広さ", "Area"))
        val = (f"{sides:,}", f"×{per:.2f}", f"×{area:.3f}")
        hi = s[0] in ("coda",)
        for q in range(3):
            if hi and q < 2: fill = (150, 156, 168, 255)
            else: fill = INK
            T.fit_text(d, (xs[q], y), lab[q], 34, 260, SUB, bold=False)
            T.fit_text(d, (xs[q], y + 66), val[q], 64 if not (hi and q == 2) else 76, 270, fill if not (hi and q == 2) else (242, 214, 140, 255))
        if hi:
            e = T.sstep(T_END_LAPS + .3, T_END_LAPS + 1.0, t); al = int(255 * e)
            T.fit_text(d, (W / 2, 190), T.tr("広さは 1.6倍 で止まる", "The area stops at 1.6×"), 66, 840, (242, 214, 140, al))
            T.fit_text(d, (W / 2, 268), T.tr("周りは、どこまでも長くなるのに", "even though the edge grows forever"), 44, 840, (196, 202, 212, al), bold=False)
    return T.to_frame(buf, draw, grain=i)

def audio(path):
    a = T.Audio(DUR, lo=62, hi=88, mat=MAT, max_same=1, window=.055)
    for (t, u, k, j) in HITS:
        g = G[k + 1]; tip = 1.0 if j < NSEG[k + 1] and _turn(g, j) < 0 else .8                       # 外へとがった角は少し強い
        a.hit(t, .05 + .9 * u, vel=(.82 - .09 * k) * tip)
    return a.write(path)
def _turn(g, j):
    a, b, c = g[j - 1], g[j], g[j + 1]; return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; n = int(DUR * FPS)
    if cmd == "stats": stats()
    elif cmd == "stills": print(T.stills(n, make_frame, f"{B}/s_{T.LANG}", at=(.01, .2, .45, .75, .88, .97)))
    elif cmd == "frame": im = make_frame(int(float(sys.argv[2]) * FPS)); cv2.imwrite(sys.argv[3], im[..., ::-1])
    else:
        stats(); out = f"output/kochgrow1_{T.LANG}.mp4"; os.makedirs("output", exist_ok=True); wav = f"{B}/a_{T.LANG}.wav"; nn = audio(wav)
        T.encode(n, make_frame, wav, out); print(out, "音", nn, "個")
