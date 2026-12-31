# shadowcanon_mv.py — 影のカノンの動画。絵のきまりは shadowcanon.py と同じ
#   明かりは2小節（8拍）ごとに1つ灯る。灯った時に、その明かりの影の列の先頭（曲の1音め）がちょうど線に来る＝カノンの声部の入り。明かりが消えれば影も音も無い
#   python3 tools/shadowcanon_mv.py wav a.wav ／ still out.jpg t,t ／ part a b out.mp4 ／ info
import os, sys, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import shadowcanon as C, trendkit as T
# 12/31 持ち主「ライト消して行った方がいんじゃね右から」→ 物（旋律）は40拍で終わる。弾き終えた影の明かりから順に、右→真ん中→左と2小節おきに消える。声も3→2→1と減る＝カノンの終わり方
# 12/31 持ち主「もう2小節くらい伸ばせない？」→ 旋律を40拍→48拍に（全体 50.8 秒）
C.NS = [n for n in C.NS if n[0] <= 48.01]
from PIL import Image, ImageDraw
# 12/31 持ち主「手前の模型は粒がダブらないようにしたい」→ 玉の大きさ＝音の長さ（短い音ほど小さい）。となりの玉と重ならない大きさまでにする
# 12/31 持ち主「あと五線譜つけるとどうだろう」→ 模型に針金を5本張る。明かり3つは同じ高さなので、針金の影は横にずれても重なり、部屋が何色でも黒い5本の線になる。玉の高さも五線譜の読み方（ニ長調のト音記号）に合わせる
_ST = {0: 0, 1: 0, 2: 1, 3: 1, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4, 9: 5, 10: 6, 11: 6}; STEP = lambda m: (m // 12) * 7 + _ST[m % 12]; GAP = 14.6; C.YP = lambda m: 314 + GAP * (STEP(m) - STEP(71)); LINES = [314 + GAP * k for k in (-4, -2, 0, 2, 4)]
# 12/31 持ち主「粒の大きさは統一して欲しい」→ 全部同じ大きさ。となりと重ならないいちばん大きい半径を計算して使う
_q = [(n[0] * C.V, C.YP(n[3])) for n in C.NS]; DMIN = min(math.hypot(_q[i][0] - _q[j][0], _q[i][1] - _q[j][1]) for i in range(len(_q)) for j in range(i + 1, min(i + 9, len(_q)))); RU = min(8.8, DMIN / 2 - .35); OVER = 2 * RU - DMIN; RNG = round(RU, 2); rad = lambda n: RU
# 12/31 持ち主「球が繋がるところはカノンコードが当たったところだけにしたい」→ つなぐのは、和音が替わる拍の上で、3声とも和音の音で、長短を決める3度の音もある時だけ
# 12/31 持ち主「コードになったとき(重なった時)アピールしたい」→ 2つ以上の影が同時に線に着いた時、その音どうしが1本の光の棒でつながる（楽譜の和音と同じ形）。3つ同時で3音とも和音の音の時だけ、玉の形に光り、和音の名前が出て、低音が鳴る
CHN = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; BAS = [50, 45, 47, 42, 43, 38, 43, 45]; TRI = [{2, 6, 9}, {9, 1, 4}, {11, 2, 6}, {6, 9, 1}, {7, 11, 2}, {2, 6, 9}, {7, 11, 2}, {9, 1, 4}]
W, H, FPS = C.W, C.H, 60; Q = float(os.environ.get("SQ", ".75")); T0 = 1.1; TEND = 48; DUR = T0 + (TEND + 16) * Q + 1.7; NF = round(DUR * FPS)
ON = [.1, T0 + 7.5 * Q, T0 + 15.5 * Q]; OFF = [T0 + (TEND + 8 * i + .55) * Q for i in range(3)]; sm = lambda x: float(np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)))
amp = lambda i, t: sm((t - ON[i]) / .28) * (1 - sm((t - OFF[i]) / .40))
EV = sorted((T0 + (n[0] + 8 * i) * Q, i, n) for i in range(3) for n in C.NS)
_h = {}
for te, i, n in EV: _h.setdefault(round(te, 4), []).append((i, n))
CHD = [(te, v, int((te - T0) / Q + 1e-6) % 8) for te, v in sorted(_h.items()) if len({n[3] for _, n in v}) > 1]; ISC = lambda v, c: len(v) == 3 and all(n[3] % 12 in TRI[c] for _, n in v) and (BAS[c] + (3 if CHN[c].endswith('m') else 4)) % 12 in {n[3] % 12 for _, n in v}; TRP = [(te, v, c) for te, v, c in CHD if ISC(v, c) and abs((te - T0) / Q - round((te - T0) / Q)) < .01]; CHD = TRP; FCH = __import__("PIL.ImageFont", fromlist=["x"]).truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bigface", "fonts", "ZenOldMincho-SemiBold.ttf"), 56); NY = 345; NY0 = NY - 80; NX = lambda j: W / 2 + (j - 3.5) * 122
SYW = lambda n: C.BASE - (C.M * C.YP(n[3]) - (C.M - 1) * C.LY)
xs = (np.arange(W) + .5 - W / 2).astype(np.float32); ys = (np.arange(H) + .5).astype(np.float32); dx, dy = np.meshgrid(xs, (C.BASE - C.CAMY) - ys); dy = dy.astype(np.float32); wy = C.CAMY + dy; fl = wy < 0
# 12/31 持ち主「コードが繰り返されてるみたいな視覚化も欲しい」→ 模型の上の段に、低音の8音（D A B F# G D G A）を針金と玉で作り、2小節ごとにくり返す。
#   影のずれもちょうど2小節なので、3つの明かりの影が全部重なる。旋律は3色に分かれても、低音は黒い1本のまま＝なぜずらしても合うのか、がそのまま見える。くり返しの頭には縦の針金（これも重なる）。低音は線に着くたびに鳴る
BST = [STEP(m) for m in BAS]; # 12/31 持ち主「上に影を出したせいで明快さが失われた。狙いは悪くないと思う」→ 上の線はやめて足元の土台にする。模型の台そのものを低音8音の高さの段にし、影は壁の下で黒い段々になる（3つの影が重なるので、いつも黒い1つの形）
BY = lambda k: 62 + 6.8 * (BST[k % 8] - min(BST)); BB = range(-24, 90)
SCM = 2.0; HM = 560; SO = C.CAMZ / (C.CAMZ - C.DOBJ); SL = C.CAMZ / (C.CAMZ - C.LZ)
def P(x, y, z): k = C.CAMZ / (C.CAMZ - z); return W / 2 + x * k, C.BASE - C.CAMY - (y - C.CAMY) * k
AIM = (0.0, 640.0)
# 12/31 持ち主「五線譜って準拠してんの」「せっかくなら」→ 左端の壁にト音記号とシャープ2つ（ファ・ド）を墨で描き、五線の外の音には加線（短い針金）を付ける。記号は止まっているので影でなく壁の絵。形は自作の曲線
def sheet_ink():
    U = 2 * GAP * C.M; Yw = lambda st: C.BASE - (C.M * (314 + GAP * st) - (C.M - 1) * C.LY); K_ = 3; m = np.zeros((H * K_ // 2, 420 * K_), np.uint8); Y0 = 500
    dot = lambda x, y, r_: cv2.circle(m, (int(x * K_ * 16), int((y - Y0) * K_ * 16)), int(r_ * K_ * 16), 255, -1, cv2.LINE_AA, 4)
    pt = np.array([(.10, -.52, .10), (-.36, -.20, .15), (-.30, .42, .20), (.28, .74, .26), (.95, .36, .32), (1.02, -.42, .30), (.36, -1.02, .20), (-.52, -.92, .22), (-1.16, -.22, .32), (-1.08, .82, .40), (-.42, 1.76, .42), (.34, 2.62, .38), (.70, 3.48, .30), (.52, 4.22, .16), (.16, 4.10, .13), (-.08, 3.30, .15), (.02, 2.10, .15), (.26, .40, .14), (.50, -1.20, .14), (.52, -1.92, .15), (.18, -2.44, .15), (-.34, -2.40, .14), (-.52, -2.06, .20)], np.float64); cx, gy = 112, Yw(-2)
    for i in range(len(pt) - 1):
        a, b, c, d = pt[max(0, i - 1)], pt[i], pt[i + 1], pt[min(len(pt) - 1, i + 2)]
        for u in np.linspace(0, 1, 90): q = .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3); dot(cx + q[0] * U, gy - q[1] * U, max(.05, q[2]) * U / 2)
    dot(cx - .36 * U, gy + 2.02 * U, .27 * U)
    for x, st in ((236, 4), (300, 1)):
        y = Yw(st)
        for sx in (-.17, .17): [dot(x + sx * U, y + v * U - sx * .25 * U, .045 * U) for v in np.linspace(-1.32, 1.32, 200)]
        for sy in (-.5, .5): [dot(x + v * U, y + sy * U - v * .34 * U, .115 * U) for v in np.linspace(-.40, .40, 90)]
    z = cv2.resize(m, (420, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; o = np.zeros((H, W), np.float32); o[Y0:Y0 + H // 2, :420] = z; return cv2.GaussianBlur(o, (0, 0), .7)
# 12/31 持ち主「ト音記号いらない。下の街みたいなのがなんか違う。今あるギミックにエフェクトを足す形でコードが繰り返されてる感じ」→ 記号と台の段をやめ、和音の名前8つを同じ場所に並べて光を走らせる
NG = None
def names():
    o = []
    for j in range(8): m = Image.new("L", (W, 160), 0); ImageDraw.Draw(m).text((NX(j), 80), CHN[j], font=FCH, fill=255, anchor="mm"); a = np.asarray(m).astype(np.float32) / 255; z = np.zeros((H, W), np.float32); z[NY0:NY0 + 160] = a; g = cv2.resize(cv2.GaussianBlur(cv2.resize(z, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 6), (W, H)); o.append(((g[..., None] * np.array([1.0, .80, .48], np.float32) * 1.6).astype(np.float32), a[..., None]))
    return o
def prep():
    tf = np.where(fl, C.CAMY / np.maximum(-dy, 1e-3), 1.0); px, py, pz = dx * tf, np.where(fl, 0, wy), np.where(fl, C.CAMZ * (1 - tf), 0); alb = np.where(fl[..., None], np.array([.50, .47, .44], np.float32), np.array([.86, .84, .80], np.float32)); rng = np.random.default_rng(2)
    g = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 3), (W, H)) * .10 + cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8) * .025; alb = alb * (1 + g)[..., None]; ao = np.exp(-np.abs(np.where(fl, pz, wy)) / 40) * .35; L = []
    for i in range(3):
        ex, ey, ez = C.LX[i] - px, C.LY - py, C.LZ - pz; d = np.sqrt(ex * ex + ey * ey + ez * ez); nl = np.where(fl, ey, ez) / d; s = (C.DOBJ - pz) / np.where(np.abs(ez) < 1e-3, 1e-3, ez); hit = (s > 0) & (s < 1); I = np.maximum(nl, 0) * 1.18 * (620 / (d + 170)) ** 1.35; I = np.where(fl & (pz > C.LZ - 26), 0, I) * (1 - ao)
        # 12/31 持ち主「左右のライトは角度つけた方がいい」→ 左右の明かりは壁のまん中（AIM）を向く。向いた方が明るい（影のずれ方は位置だけで決まるので変わらない）
        a_ = np.array([AIM[0] - C.LX[i], AIM[1] - C.LY, -C.LZ]); a_ /= np.linalg.norm(a_); cs = (-ex * a_[0] - ey * a_[1] - ez * a_[2]) / d; I = I * (.42 + .72 * np.clip(cs, 0, 1) ** 2.6)
        mx = np.where(hit, (px + ex * s + 800) * SCM, -9).astype(np.float32); my = np.where(hit, (HM - py - ey * s) * SCM, -9).astype(np.float32); L.append(((alb * C.LC[i] * I[..., None]).astype(np.float32), mx, my))
    vg = 1 - .35 * np.clip(np.hypot((np.arange(W)[None] - 540) / 760, (np.arange(H)[:, None] - 1000) / 1180) - .45, 0, 1); gl, bk, rim, face = [], np.zeros((H, W), np.float32), [], np.zeros((H, W), np.float32)
    for i in range(3):
        # 灯体：手前から見た筒。左右はまん中へ向けて回してあるので、背中がだ円になり、筒の横が見える
        cx, cy = P(C.LX[i], C.LY, C.LZ); f = lambda a: int(round(a * 16)); yaw = math.atan2(AIM[0] - C.LX[i], C.LZ); LEN = 30 * SL; R0, R1 = 17 * SL, 21 * SL; ddx = math.sin(yaw) * LEN; bx, fx = cx - ddx * .5, cx + ddx * .5; cw = math.cos(yaw); up = 5 * SL
        E = lambda m, x, y, r_, v: cv2.ellipse(m, (f(x), f(y)), (max(16, f(r_ * cw)), f(r_)), 0, 0, 360, v, -1, cv2.LINE_AA, 4)
        g = np.zeros((H // 4, W // 4), np.float32); cv2.circle(g, (int((fx + ddx * .2) / 4), int((cy - up) / 4)), int(20 * SL / 4), 1, -1, cv2.LINE_AA); gl.append(cv2.resize(cv2.GaussianBlur(g, (0, 0), 14), (W, H))); rm = np.zeros((H, W), np.uint8); E(rm, fx + np.sign(ddx) * 2.0, cy - up, R1 + 1.6, 255); rim.append(rm.astype(np.float32) / 255)
        m_ = np.zeros((H, W), np.uint8); E(m_, fx, cy - up * .6, R1, 255); cv2.fillPoly(m_, [np.array([[f(bx), f(cy - R0)], [f(fx), f(cy - up * .6 - R1)], [f(fx), f(cy - up * .6 + R1)], [f(bx), f(cy + R0)]], np.int32)], 255, cv2.LINE_AA, 4); E(m_, bx, cy, R0, 255); cv2.rectangle(m_, (int(cx - 4 * SL), int(cy)), (int(cx + 4 * SL), int(cy + 40 * SL)), 255, -1); cv2.rectangle(m_, (int(cx - 17 * SL), int(cy + 36 * SL)), (int(cx + 17 * SL), int(cy + 41 * SL)), 255, -1); bk = np.maximum(bk, m_.astype(np.float32) / 255)
        t_ = np.zeros((H, W), np.uint8); E(t_, bx, cy, R0, 255); E(t_, bx, cy, R0 - 2.2, 0); face = np.maximum(face, t_.astype(np.float32) / 255)
    return L, (alb * .010).astype(np.float32), vg.astype(np.float32)[..., None], gl, rim, np.stack([bk, face], -1)
PR = None
def mask(q, b):
    w, h = int(1600 * SCM), int(HM * SCM); m = np.zeros((h, w), np.uint8); f = lambda x, y: (int((x + 800) * SCM * 16), int((HM - y) * SCM * 16))
    for x, y, n in q: cv2.line(m, f(x, 0), f(x, y), 80, 1, cv2.LINE_AA, 4)
    for y in LINES: cv2.line(m, f(-800, y), f(800, y), 235, 2, cv2.LINE_AA, 4)
    cv2.rectangle(m, (0, int((HM - 60) * SCM)), (w, int((HM - 55) * SCM)), 255, -1)
    for x, y, n in q:      # 加線
        st = round((y - 314) / GAP)
        if abs(st) >= 6: ly_ = 314 + GAP * (6 if st > 0 else -6); cv2.line(m, f(x - 11.5, ly_), f(x + 11.5, ly_), 240, 2, cv2.LINE_AA, 4)
    for x, y, n in q: cv2.circle(m, f(x, y), int(rad(n) * SCM * 16), 255, -1, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .9 * SCM)
# 12/31 持ち主「シャドウとして割り切ってもいいのでは」→ 明かり3つを同じ電球色にして、影は色なし。MONO=影の濃さ（1で計算どおり、0で前の3色）
MONO = float(__import__('os').environ.get('MONO', '3.2'))
if MONO: C.LC[:] = np.array([.66, .43, .215], np.float32)
SEP = [float(q) for q in __import__('os').environ.get('SEP', '1.28,.90,.50,.22').split(',') if q]
def frame(fi):
    global PR, NG
    if PR is None: PR = prep(); NG = names()
    L, amb, vg, gl, rim, bk = PR; t = fi / FPS; b = (t - T0) / Q - 8; A = [amp(i, t) for i in range(3)]; q = C.notes_at(b); mk = mask(q, b); out = amb.copy()
    F_ = np.zeros_like(out); S_ = np.zeros_like(out)
    for i in range(3):
        if A[i] > .002: F_ += L[i][0] * A[i]; S_ += L[i][0] * (A[i] * (1 - cv2.remap(mk, L[i][1], L[i][2], cv2.INTER_LINEAR, borderValue=0)))[..., None]
    out += F_ * np.clip(S_ / np.maximum(F_, 1e-6), 0, 1) ** MONO if MONO > 1 else S_
    v = np.array([0, 0, 1.0])
    def lit(n, p, base, spec):
        c = np.zeros(n.shape, np.float32)
        for i in range(3):
            if A[i] < .002: continue
            l = np.array([C.LX[i] - p[0], C.LY - p[1], C.LZ - p[2]]); d = np.linalg.norm(l); l /= d; hv = (l + v) / np.linalg.norm(l + v); c += A[i] * (base * C.LC[i] * (np.clip(n @ l, 0, 1) * 2.0 * (620 / (d + 170)) ** 1.35)[..., None] + C.LC[i] * (np.clip(n @ hv, 0, 1) ** 60 * spec)[..., None])
        return c + base * .012
    y0, y1 = int(P(0, 60, C.DOBJ)[1]), int(P(0, 55, C.DOBJ)[1]) + 1; wx = xs / SO; r = np.zeros((W, 3), np.float32)
    for i in range(3): r += A[i] * C.LC[i] * (1.6 * (190 / np.sqrt((C.LX[i] - wx) ** 2 + 190 ** 2 + 45 ** 2)) ** 2.2)[:, None]
    out[y0:y1] = (r * np.array([.42, .27, .15]))[None] + .003
    for y in LINES:
        yc = P(0, y, C.DOBJ)[1] - .5; j = int(math.floor(yc)); fr = yc - j; wr = np.zeros((W, 3), np.float32)
        for i in range(3): wr += A[i] * C.LC[i] * (3.4 * (330 / np.sqrt((C.LX[i] - wx) ** 2 + 190 ** 2 + (y - 40) ** 2)) ** 1.6)[:, None]
        for jj, w_ in ((j, 1 - fr), (j + 1, fr)): out[jj] = out[jj] * (1 - .8 * w_) + (wr * np.array([.70, .60, .46]) + .003) * .8 * w_
    for x, y, n, r_ in [(x, y, n, RU) for x, y, n in q]:
        cx, cy = P(x, y, C.DOBJ)
        if not 14 < cx < W - 15: continue
        xi = int(math.floor(cx - .5)); fr = cx - .5 - xi; col = lit(np.array([[.1, 0, .99]], np.float32), (x, y / 2, C.DOBJ), np.array([.55, .40, .20], np.float32), .6)[0]
        for j, w_ in ((xi, 1 - fr), (xi + 1, fr)) if n else (): out[int(cy):y0, j] = out[int(cy):y0, j] * (1 - w_ * .24) + col * w_ * .24
        R = r_ * SO; k = int(R) + 2; g = np.arange(-k, k + 1, dtype=np.float32); X0, Y0 = int(cx) - k, int(cy) - k; xx, yy = np.meshgrid(g + int(cx) + .5 - cx, g + int(cy) + .5 - cy); u, w2 = xx / R, -yy / R; rr = u * u + w2 * w2; nn = np.stack([u, w2, np.sqrt(np.clip(1 - rr, 0, 1))], -1); al = np.clip((1 - np.sqrt(rr)) * R + .5, 0, 1)[..., None]; c = lit(nn, (x, y, C.DOBJ), np.array([.80, .77, .72], np.float32), .5); s = out[Y0:Y0 + 2 * k + 1, X0:X0 + 2 * k + 1]; s[:] = s * (1 - al) + c * al
    for i in range(3):
        if A[i] > .002: out += gl[i][..., None] * C.LC[i] * (.75 * A[i]); out = out * (1 - rim[i][..., None]) + C.LC[i] * (rim[i][..., None] * 1.4 * A[i])
    out = out * (1 - bk[..., :1]) + (.011 + .045 * bk[..., 1:]) * bk[..., :1]
    # 壁の線：影の玉が通った高さが、その瞬間だけ明るくなる
    ya, yb = 430, 1290; yy = np.arange(ya, yb) + .5; fade = np.clip(np.minimum(yy - ya, yb - yy) / 70, 0, 1); base = .10 + .55 * min(1, sum(A)); gw = np.zeros(yb - ya)
    a = (fade * np.clip(.42 * base + gw, 0, 1))[:, None]; col = np.array([1.5, 1.40, 1.2])[None] * (.35 + gw[:, None])
    for j, w_ in ((W // 2 - 1, 1), (W // 2, 1)): out[ya:yb, j] = out[ya:yb, j] * (1 - a * w_) + col * a * w_
    LIT = {}; g3 = np.zeros((H // 4, W // 4, 3), np.float32); kb = math.floor((t - T0) / Q + 1e-6)
    # 和音の名前8つの列：鳴った名前が光り、少しずつ消える。光が左から右へ走り、また頭に戻る＝くり返し
    if sum(A) > .02:
        on = min(1, sum(A))
        for j in range(max(0, kb - 7), min(kb, TEND + 16) + 1):
            e = t - T0 - j * Q
            if e < 0: continue
            big = any(abs(te - T0 - j * Q) < 1e-3 for te, _, _ in TRP); LIT[j % 8] = on * (.95 * math.exp(-e / .55) + (.75 if big else .15) * math.exp(-e / .22))
        for j in range(8):
            if j in LIT and (kb < 8 and j > kb) : LIT.pop(j)
        for j, k in LIT.items(): out += NG[j][0] * (k * .85); out[NY0:NY0 + 160] = out[NY0:NY0 + 160] * (1 - NG[j][1] * min(1, k)) + np.array([1.9, 1.65, 1.15]) * NG[j][1] * min(1, k)
    # 12/31 持ち主「陰の上に丸を付け足すというより影の丸そのものが発光し繋がるイメージ」→ 線に着いた影の玉が、その影の色のまま内側から光り、流れながら消える。和音がそろった時は長く光り、光る3つの影が同じ色の移り変わりでつながる
    al_ = np.array([C.LC[i] * A[i] for i in range(3)]); GC = []
    for i in range(3): q_ = al_.sum(0) - al_[i]; q_ = q_ if q_.max() > .15 else C.LC[i] * max(A[i], .001); q_ = q_ / q_.max(); GC.append(np.array([3.1, 2.35, 1.35]) if MONO else (.90 * q_ ** 1.15 + .10) * 1.75)
    mv = lambda e: W / 2 - e / Q * C.SPAN / 8; R_ = RU * C.M + .8
    for te, v, c in TRP:
        e = t - te
        if not 0 <= e < .55: continue
        # 持ち主「瞬間的な感じかな」→ 当たった瞬間だけ光って、次の和音の前に影へ戻る
        k = math.exp(-max(0, e - .05) / .10) * min(1, sum(A)); x = mv(e); vs = sorted((SYW(n), i) for i, n in v); ya_, yb_ = vs[0][0], vs[-1][0]; Y0, Y1 = int(ya_), int(yb_) + 1; yy_ = np.arange(Y0, Y1) + .5; cl_ = np.stack([np.interp(yy_, [q[0] for q in vs], [GC[q[1]][j] for q in vs]) for j in range(3)], -1)[:, None]; X0 = max(0, int(x) - 9); xx_ = np.arange(X0, min(W, int(x) + 10)) + .5; mm = (np.clip((3.0 - np.abs(xx_ - x)) / 4 + .5, 0, 1) * k)[None, :, None]; z = out[Y0:Y1, X0:X0 + len(xx_)]; z[:] = z * (1 - mm) + cl_ * mm
        for (a1, i1), (a2, i2) in zip(vs, vs[1:]): cv2.line(g3, (int(x / 4), int(a1 / 4)), (int(x / 4), int(a2 / 4)), tuple(float(q) for q in (GC[i1] + GC[i2]) / 2 * k * .42), 2)
    ks = {(round(te, 4), i) for te, v, _ in TRP for i, _ in v}
    for te, i, n in EV:
        e = t - te; big = (round(te, 4), i) in ks
        if not 0 <= e < (.55 if big else .4): continue
        k = (math.exp(-max(0, e - .05) / .10) if big else .62 * math.exp(-e / .08)) * min(1, sum(A)); x, y = mv(e), SYW(n)
        if not 30 < x < W - 30: continue
        Y0, X0 = int(y) - 26, int(x) - 26; yy_, xx_ = np.mgrid[Y0:Y0 + 52, X0:X0 + 52] + .5; d_ = np.hypot(xx_ - x, yy_ - y); mm = (np.clip((R_ - d_) / 6.5 + .5, 0, 1) * k)[..., None]; hot = (.92 + .6 * np.clip(1 - d_ / R_, 0, 1))[..., None]; z = out[Y0:Y0 + 52, X0:X0 + 52]; z[:] = z * (1 - mm) + GC[i] * hot * mm; cv2.circle(g3, (int(x / 4), int(y / 4)), 4, tuple(float(q) for q in GC[i] * k * (1.0 if big else .45)), -1, cv2.LINE_AA)
    if g3.any(): out += cv2.resize(cv2.GaussianBlur(g3, (0, 0), 6), (W, H)) * .55
    # 12/31 持ち主「セピア調が綺麗」→ 壁をセピア色の紙にする（光の色はそのまま、紙の色を掛けるだけ）
    if SEP and not MONO: g_ = out @ np.array([.30, .55, .15], np.float32); out = (out * (1 - SEP[3]) + g_[..., None] * SEP[3]) * np.array(SEP[:3], np.float32)
    o = np.clip(1 - np.exp(-out * 1.15), 0, 1) ** (1 / 2.2) * vg; o += np.random.default_rng(fi % 7).normal(0, .005, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1); p = Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8)); ov = Image.new("RGBA", p.size, (255, 243, 218, 0)); d = ImageDraw.Draw(ov)
    nx = [x for x in ON[1:] if t < x]
    if nx and t > .5: al = int(235 * min(1, (t - .5) / .3)); k_ = math.ceil(nx[0] - t); d.text((W / 2, 190), f"Next light in {k_}", font=T.fnt(58), fill=(250, 244, 232, al), anchor="mm"); d.text((W / 2, 246), f"Nächstes Licht in {k_}", font=T.fnt(28, False), fill=(250, 244, 232, int(al * .72)), anchor="mm")
    for j in range(8): d.text((NX(j), NY), CHN[j], font=FCH, fill=(255, 243, 218, int(74 * min(1, sum(A)))), anchor="mm")
    n = sum(x <= t < y for x, y in zip(ON, OFF)); tx = '' if not n else f"ONE MELODY   ·   {['NO LIGHT', 'ONE LIGHT', 'TWO LIGHTS', 'THREE LIGHTS'][n]}"; f = T.fnt(25, False); wd = sum(d.textlength(c, font=f) + 5 for c in tx) - 5; x = W / 2 - wd / 2
    for c in tx: d.text((x, 1800), c, font=f, fill=(196, 190, 178, 210), anchor="lm"); x += d.textlength(c, font=f) + 5
    tg = '' if not n else f"EINE MELODIE   ·   {['', 'EIN LICHT', 'ZWEI LICHTER', 'DREI LICHTER'][n]}"; fg = T.fnt(18, False); wd = sum(d.textlength(c, font=fg) + 4 for c in tg) - 4; x = W / 2 - wd / 2
    for c in tg: d.text((x, 1840), c, font=fg, fill=(196, 190, 178, 160), anchor="lm"); x += d.textlength(c, font=fg) + 4
    return np.asarray(Image.alpha_composite(p.convert("RGBA"), ov).convert("RGB"))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print("長さ", round(DUR, 2), "コマ", NF, "音", len(EV), "明かり", [round(x, 2) for x in ON], "玉の重なり（負なら重ならない）", round(OVER, 2), "玉の半径", RNG, "3つ同時", len(TRP), "うち3音とも和音の音", sum(all(n[3] % 12 in TRI[c] for _, n in v) for _, v, c in TRP), "2つ以上", len(CHD))
    if c == "wav":
        import soundfile as sf; K, SR = T.K, T.SR; N = int(SR * (DUR + 1)); st = np.zeros((N, 2), np.float32)
        for k_, (te, i, n) in enumerate(EV):
            vel = .70 if n[1] >= .5 else .58; x = K.knock(int(n[3]), vel, "ironlong" if n[1] >= .99 or n[0] >= TEND - .01 else "iron", k_ % 7); a0 = int(te * SR); k = min(len(x), N - a0); pan = [.68, .5, .32][i]
            if k > 0: st[a0:a0 + k, 0] += x[:k] * math.cos(pan * math.pi / 2) * vel; st[a0:a0 + k, 1] += x[:k] * math.sin(pan * math.pi / 2) * vel
        big = {round((te - T0) / Q, 3) for te, _, _ in TRP}
        for kb in range(TEND + 17): x = K.knock(BAS[kb % 8], .75, "ironlong", kb % 7); a0 = int((T0 + kb * Q) * SR); k = min(len(x), N - a0); st[a0:a0 + k] += x[:k, None] * (.56 if float(kb) in big else .36)
        for te, v, c in TRP:
            if abs((te - T0) / Q - round((te - T0) / Q)) > .01: x = K.knock(BAS[c], .75, "ironlong", c); a0 = int(te * SR); k = min(len(x), N - a0); st[a0:a0 + k] += x[:k, None] * .30
        x = K.room(st, .09, .9)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .6)[:, None]; sf.write(sys.argv[2], x * (.89 / np.abs(x).max()), SR, subtype="PCM_24")
    if c == "still":
        for n, tt in enumerate(sys.argv[3].split(",")): Image.fromarray(frame(round(float(tt) * FPS))).save(sys.argv[2].replace(".jpg", f"_{n}.jpg"), quality=93)
    if c == "part":
        a, b = int(sys.argv[2]), min(NF, int(sys.argv[3])); pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, b): pr.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
        pr.stdin.close(); pr.wait(); print("done", a, b)
