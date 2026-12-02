# fibfold.py — フィボナッチの正方形（1・1・2・3・5…89）を角でつないだ鎖を、小さい方から1枚ずつ 90度 折りたたむ（縦のショート・ループ）
#   候補 L（持ち主 11/29 が録画を送って「こういうの作って」：正方形の鎖 → 折りたたむと黄金らせん → 立方体）。参考のコマは見ていない（backlog の記述から）
#   決まり：正方形は11枚（辺 1,1,2,3,5,8,13,21,34,55,89）。どの正方形にも、角から角へ4分の1の円。となりとは、弧の端の角1点（ちょうつがい）でつながる
#     はじめは全部が同じ向きで、ななめ一列。小さい方から順に、ちょうつがいを 90度 ずつ折る（10回）。折るたびに弧がつながり、光が中心から外へ走る
#   展開：起＝ななめの鎖 → 承＝折るたびに長方形とらせんが育つ（カメラが引く） → 転＝ぜんぶ立方体にせり上がり、回る。光る玉が、いちばん高い箱から階段を落ちながら、らせんを中心へ
#         （段の高さも弧の長さもフィボナッチで縮むので、音の間かくが自然につまる） → 結＝中心に着く。真上からの絵にもどり、鎖がほどけて最初の絵へ（ループ）
#   音：折れて当たった瞬間に低い1音＋つながった弧の数だけ下から上へ／箱が上がりきった瞬間／玉が段に落ちた・はねた瞬間。ナイロン弦（余韻を短く切った乾いた音）。高さはカノン進行の和音の音
#   乱数は紙の質感だけ（動きには使わない）
#   python3 tools/fibfold.py sim ／ stills [秒…] ／ all（LANG_OUT=en で英語）→ output/fibfold1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P

W, H, FPS = T.W, T.H, T.FPS
N = 11; F = [1, 1]
while len(F) < N: F.append(F[-1] + F[-2])
SX, SY = 540.0, 1020.0; FITW, FITH = 800.0, 1250.0
SW = 1.0; RUN0 = .10; RDT = .085; PAUSE = .35; T_F0 = .35
E3 = math.radians(56); S3 = 6.0; S_END = 70.0; KZOOM = 70.0
CB = .62; PW = .3; GRAV = 425.0; REST = .55; DROP0 = 60.0
HOLD = .9; UNF = 2.5

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def sm5(x): x = min(1.0, max(0.0, x)); return x * x * x * (x * (6 * x - 15) + 10)

# ---------- 並び（折りたたんだあとの形。y は上向き） ----------
RECT = []; x0, x1, y0, y1 = 0.0, 1.0, 0.0, 1.0; RECT.append((x0, y0, x1, y1))
for k in range(2, N + 1):
    f = F[k - 1]; j = (k + 2) % 4
    if j == 0: r = (x1, y0, x1 + f, y0 + f); x1 += f
    elif j == 1: r = (x0, y1, x0 + f, y1 + f); y1 += f
    elif j == 2: r = (x0 - f, y0, x0, y0 + f); x0 -= f
    else: r = (x0, y0 - f, x0 + f, y0); y0 -= f
    RECT.append(r)
BB = (x0, y0, x1, y1); RC = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); EYE = np.array([1.0, .5])
def rot(v, j):
    for _ in range(j % 4): v = (-v[1], v[0])
    return v
ARC = []    # 正方形ごと：(弧の中心, 始まりの角, 終わりの角, 始まりの角度)
for k in range(1, N + 1):
    r = RECT[k - 1]; c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); h = F[k - 1] / 2; j = (k + 2) % 4
    cen = rot((-h, h), j); st = rot((-h, -h), j); en = rot((h, h), j)
    ARC.append((np.array([c[0] + cen[0], c[1] + cen[1]]), np.array([c[0] + st[0], c[1] + st[1]]), np.array([c[0] + en[0], c[1] + en[1]]), -90 + 90 * j))
PIN = [ARC[k][2] for k in range(N - 1)]       # ちょうつがい（弧 k の終わり＝弧 k+1 の始まり）
for k in range(N - 1): assert np.allclose(ARC[k][2], ARC[k + 1][1])
def arc_pt(k, u):
    """弧 k（0始まり）の u（0＝内の端、1＝外の端）の点"""
    c, _, _, a0 = ARC[k]; a = math.radians(a0 + 90 * u); return c + F[k] * np.array([math.cos(a), math.sin(a)])
ARCPTS = [np.stack([arc_pt(k, u) for u in np.linspace(0, 1, 49)]) for k in range(N)]
COLS = [(232, 206, 150), (236, 190, 124), (238, 168, 104), (234, 142, 96), (224, 116, 96), (204, 96, 104), (176, 84, 116), (144, 80, 132), (112, 78, 142), (84, 78, 140), (62, 74, 128)]
COLS = [np.array(c, np.float32) for c in COLS]

def poses(fold):
    """fold[m]（0＝ひらいた、1＝折った。m は 0..N-2）→ 正方形ごとの 2x3 の変換（いちばん大きい正方形は動かない）"""
    M = [None] * N; cur = np.eye(3); M[N - 1] = cur.copy()
    for m in range(N - 2, -1, -1):
        a = math.radians(90) * (1 - fold[m]); c, s = math.cos(a), math.sin(a); p = PIN[m]
        Tm = np.array([[c, -s, p[0] - c * p[0] + s * p[1]], [s, c, p[1] - s * p[0] - c * p[1]], [0, 0, 1]]); cur = cur @ Tm; M[m] = cur.copy()
    return M
def ap(M, pts): pts = np.asarray(pts, np.float64); return pts @ M[:2, :2].T + M[:2, 2]
def corners(k, inset=0.0): r = RECT[k]; g = inset; return np.array([[r[0] + g, r[1] + g], [r[2] - g, r[1] + g], [r[2] - g, r[3] - g], [r[0] + g, r[3] - g]])

# ---------- 時刻 ----------
TF, TL, PER = [], [], []; t = T_F0
for m in range(1, N):
    TF.append(t); TL.append(t + SW); per = SW + RUN0 + RDT * (m + 1) + PAUSE; PER.append(per); t += per
T_FOLD_END = t; T3 = T_FOLD_END + .15; TILT = 2.2; RISE_D = .8
def rise_t0(k): return T3 + .1 + .16 * k          # k は 0..N-1
T4 = T3 + 3.0                                     # 玉がいちばん高い箱に落ちる
ARC_T = [CB * F[k] ** PW for k in range(N)]       # 弧 k を転がる時間
TS = [0.0] * (N + 1); TS[N] = T4
for k in range(N - 1, -1, -1): TS[k] = TS[k + 1] + ARC_T[k]     # TS[k]＝弧 k を転がり終える（弧 k-1 に入る）時刻。TS[N]＝始まり
T5 = TS[0]; T6 = T5 + HOLD; DUR = T6 + UNF; NF = int(round(DUR * FPS)); DUR = NF / FPS; CL = DUR / 16
def fold_at(t):
    if t >= T6: v = 1 - sm5((t - T6) / UNF); return [v] * (N - 1)
    return [min(1.0, max(0.0, (t - TF[m]) / SW)) ** 2.2 for m in range(N - 1)]

def bounce(t0, zt, zb):
    """t0 に高さ zt から落ち、高さ zb の面ではねる。返すのは (当たる時刻と強さの並び, 高さの関数)"""
    d = zt - zb
    if d <= 1e-6: return [], (lambda t: zb)
    tf = math.sqrt(2 * d / GRAV); hits = [(t0 + tf, 1.0)]; segs = []; tt = t0 + tf; v = GRAV * tf
    for n in range(3):
        v *= REST; air = 2 * v / GRAV; segs.append((tt, v)); tt += air; hits.append((tt, REST ** (n + 1)))
    def z(t):
        if t < t0 + tf: return zt - .5 * GRAV * (t - t0) ** 2
        for (ta, va) in segs:
            if t < ta + 2 * va / GRAV: return zb + va * (t - ta) - .5 * GRAV * (t - ta) ** 2
        return zb
    return hits, z
BZ = {}; BHITS = []                              # 段ごとのはね方
h0, z0 = bounce(T4 - math.sqrt(2 * DROP0 / GRAV), F[N - 1] + DROP0, F[N - 1]); BZ[N - 1] = z0; BHITS += [(tt, vv, N - 1, DROP0) for tt, vv in h0]
for k in range(N - 2, -1, -1):
    hk, zk = bounce(TS[k + 1], F[k + 1], F[k]); BZ[k] = zk; BHITS += [(tt, vv, k, F[k + 1] - F[k]) for tt, vv in hk]
T_BALL_IN = T4 - math.sqrt(2 * DROP0 / GRAV)
def ball_at(t):
    """玉：(のっている正方形 k, 平面の位置, 高さ, 弧 k の残り u)。まだ出ていなければ None"""
    if t < T_BALL_IN: return None
    if t < T4: return N - 1, arc_pt(N - 1, 1.0), BZ[N - 1](t), 1.0
    if t >= T5: return 0, arc_pt(0, 0.0), float(F[0]), 0.0
    k = N - 1
    while t >= TS[k]: k -= 1
    u = 1 - (t - TS[k + 1]) / ARC_T[k]; return k, arc_pt(k, u), BZ[k](t), u

# ---------- カメラ ----------
def bbox_key(m):
    fold = [1.0] * m + [0.0] * (N - 1 - m); M = poses(fold); pts = np.concatenate([ap(M[k], corners(k)) for k in range(min(N, max(4, m + 2)))])
    lo, hi = pts.min(0), pts.max(0); return (lo + hi) / 2, min(FITW / (hi[0] - lo[0]), FITH / (hi[1] - lo[1]))
KEYS = [bbox_key(m) for m in range(N)]
for _m in range(1, N - 1): KEYS[_m] = (KEYS[_m][0], min(KEYS[_m][1], KEYS[_m - 1][1] * .86))   # 折るたびに、少しずつ引く
def _zoom_tab():
    ts = np.arange(NF + 1) / FPS; s = np.full(NF + 1, S3)
    for i, t in enumerate(ts):
        b = ball_at(t)
        if b is not None and t >= T4: s[i] = min(S_END, max(S3, KZOOM / max(1e-6, float(np.linalg.norm(b[1] - EYE)))))
        if t >= T5: s[i] = S_END
    s = np.maximum.accumulate(s); ls = np.log(s); n = int(.6 * FPS); ker = np.exp(-.5 * (np.arange(-3 * n, 3 * n + 1) / n) ** 2); ker /= ker.sum()
    ls = np.convolve(np.pad(ls, 3 * n, mode="edge"), ker, "valid"); return np.exp(ls)
ZT = _zoom_tab()
def cam3(t):
    i = min(NF, max(0, int(round(t * FPS)))); s = float(ZT[i]); b = ball_at(t); bp = b[1] if (b is not None and t >= T4) else arc_pt(N - 1, 1.0)
    w = math.log(s / S3) / math.log(S_END / S3); piv = bp + (RC - bp) * (S3 / s)
    return piv, s, w
CAM_END = cam3(T6)
def camera(t):
    """(中心, 縮尺 px/単位, 方位, 仰角)"""
    if t < T_FOLD_END:
        m = 0
        while m < N - 2 and t >= TF[m] + PER[m]: m += 1
        u = sm((t - TF[m]) / PER[m]) if t >= TF[m] else 0.0; (c0, s0), (c1, s1) = KEYS[m], KEYS[m + 1]
        return c0 + (c1 - c0) * u, math.exp(math.log(s0) + (math.log(s1) - math.log(s0)) * u), 0.0, math.pi / 2
    if t < T6:
        u = sm((t - T3) / TILT); c, s, w = cam3(t); (ck, sk) = KEYS[N - 1]
        s = math.exp(math.log(sk) + (math.log(s) - math.log(sk)) * u); c = ck + (c - ck) * u
        e = math.pi / 2 + (E3 - math.pi / 2) * u * (1 - sm((w - .42) / .5)); phi = 2 * math.pi * sm5((t - T3 - .3) / (T5 - .8 - T3 - .3))
        return c, s, phi, e
    # ほどく間は、辺2の正方形（3枚め）にカメラを固定する（この正方形は、ほどけきるまでにちょうど2回転するので、最後に向きがもとにもどる）
    u = sm5((t - T6) / UNF); fold = fold_at(t); phi = sum(math.radians(90) * (1 - fold[m]) for m in range(2, N - 1)); M = poses(fold)
    p3 = ap(M[2], C3[None])[0]; off = OFF_E + (OFF_0 - OFF_E) * u; c = p3 + np.array([off[0] * math.cos(phi) - off[1] * math.sin(phi), off[0] * math.sin(phi) + off[1] * math.cos(phi)])
    return c, math.exp(math.log(CAM_END[1]) + (math.log(KEYS[0][1]) - math.log(CAM_END[1])) * u), phi, math.pi / 2
C3 = np.array([(RECT[2][0] + RECT[2][2]) / 2, (RECT[2][1] + RECT[2][3]) / 2]); OFF_E = CAM_END[0] - C3; OFF_0 = KEYS[0][0] - ap(poses([0.0] * (N - 1))[2], C3[None])[0]

# ---------- 絵 ----------
def paper():
    rng = np.random.default_rng(7); n1 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 60); n1 = n1 / n1.std() * .006
    n3 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 5); n3 = n3 / n3.std() * .005; n2 = rng.normal(0, .006, (H, W)).astype(np.float32)
    fib = np.zeros((H, W), np.float32)
    for _ in range(9000):
        x, y = rng.uniform(0, W), rng.uniform(0, H); a = rng.uniform(0, np.pi); L = rng.uniform(5, 24)
        cv2.line(fib, (int(x), int(y)), (int(x + L * math.cos(a)), int(y + L * math.sin(a))), float(rng.uniform(-.016, .02)), 1, cv2.LINE_AA)
    fib = cv2.GaussianBlur(fib, (0, 0), .6); g = n1 + n2 + n3 + fib
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .45 * np.clip((np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2) - .45) / .6, 0, 1) ** 2
    base = np.array([.092, .086, .084], np.float32); pap = np.clip((base[None, None, :] + g[..., None]) * vig[..., None], 0, 1)
    t = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .9); t = t / t.std(); tex = np.clip(1.0 + .045 * t + 6 * fib, .8, 1.15).astype(np.float32)
    return (pap * 255 + .5).astype(np.uint8), tex
def title_draw(d):
    s_ = T.tr("正方形の鎖を、角で折りたたむと？", "Fold this chain of squares. What appears?")
    for dx, dy in ((0, 3), (2, 2), (-2, 2), (0, -2)): T.fit_text(d, (W / 2 + dx, 190 + dy), s_, 46, 820, (14, 12, 12, 150), bold=False)
    T.fit_text(d, (W / 2, 190), T.tr("正方形の鎖を、角で折りたたむと？", "Fold this chain of squares. What appears?"), 46, 820, (236, 232, 222, 235), bold=False)
def fx(p): return np.round(np.asarray(p) * 16).astype(np.int32)

class Scene:
    def __init__(self):
        self.pap, self.tex = paper(); self.g_ball = T.glow(26); self.g_core = T.glow(7); self.g_big = T.glow(60)
    def lit(self, t):
        """弧ごとの明るさ：(つながっているか 0..1, いま光が走った強さ)"""
        base = np.zeros(N); fl = np.zeros(N); fade = 1 - sm((t - T6) / (UNF * .7)) if t >= T6 else 1.0
        for m in range(N - 1):
            if t >= TL[m]:
                base[m + 1] = 1; base[m] = 1
                for i in range(m + 2):
                    te = TL[m] + RUN0 + RDT * i
                    if t >= te: fl[i] += math.exp(-(t - te) / .22)
        return base * fade, fl * fade
    def frame(self, fi):
        t = (fi % NF) / FPS if fi != NF else DUR
        if fi == NF: t = 0.0                                   # 最後のコマ＝最初のコマ
        fold = fold_at(t); M = poses(fold); cen, s, phi, e = camera(t); se, ce = math.sin(e), math.cos(e); cp, sp = math.cos(phi), math.sin(phi)
        top = e > math.radians(89.5); flat = sm((math.degrees(e) - 78) / 11)
        hs = [F[k] * sm((t - rise_t0(k)) / RISE_D) * (1 - sm((t - T5 - .1) / .5)) if t >= T3 else 0.0 for k in range(N)]
        def proj(p, z=0.0):
            p = np.atleast_2d(p); dx, dy = p[:, 0] - cen[0], p[:, 1] - cen[1]; u = dx * cp + dy * sp; v = -dx * sp + dy * cp
            return np.stack([SX + s * u, SY - s * (v * se + z * ce)], 1)
        img = self.pap.copy(); gm = np.zeros((H, W), np.uint8)
        # 影（真上から見ている間だけ）
        if flat > .02:
            sh = np.zeros((H // 2, W // 2), np.uint8)
            for k in range(N):
                q = proj(ap(M[k], corners(k))) + np.array([4 + .05 * F[k] * s, 5 + .06 * F[k] * s]).clip(0, 22); cv2.fillPoly(sh, [fx(q / 2)], 255, cv2.LINE_AA, 4)
            sh = cv2.GaussianBlur(sh, (0, 0), 7).astype(np.float32) / 255 * .5 * flat; img = (img * (1 - sh[..., None].repeat(2, 0).repeat(2, 1))).astype(np.uint8)
        # 描く順（奥から）
        order = list(range(N))
        if not top:
            c = (sp, -cp)
            def front(a, b):                                   # a が b の手前にあるか（b をカメラの方へずらすと a に当たる）
                lo, hi = 1e-9, 1e18; A, B = RECT[a], RECT[b]
                for i in (0, 1):
                    al, ah, bl, bh = A[i], A[i + 2], B[i], B[i + 2]
                    if abs(c[i]) < 1e-9:
                        if ah <= bl + 1e-9 or bh <= al + 1e-9: return False
                    else:
                        t0, t1 = (al - bh) / c[i], (ah - bl) / c[i]
                        if t0 > t1: t0, t1 = t1, t0
                        lo, hi = max(lo, t0), min(hi, t1)
                return hi - lo > 1e-9
            left = set(range(N)); order = []
            while left:
                for b in sorted(left):
                    if not any(front(b, o) for o in left if o != b): order.append(b); left.discard(b); break
                else: order.append(left.pop())
        base, fl = self.lit(t); ball = ball_at(t) if t < T6 + .6 else None; bfade = 1 - sm((t - T6) / .6) if t >= T6 else 1.0
        lw = float(np.clip(2.6 + s * .035, 3, 6.5)); Lg = np.array([-.5, .7]); Lg /= np.linalg.norm(Lg); ballpx = None
        for k in order:
            col = COLS[k]; g = max(.014 * F[k], 1.1 / s); cs = ap(M[k], corners(k, g)); z = hs[k]; tp = proj(cs, z)
            if z > 1e-3 and ce > 1e-3:
                bp = proj(cs, 0.0); nrm = [(0, -1), (1, 0), (0, 1), (-1, 0)]
                for i in range(4):
                    n = nrm[i]
                    if n[0] * sp - n[1] * cp > 1e-6:
                        j = (i + 1) % 4; shade = .40 + .30 * max(0.0, n[0] * Lg[0] + n[1] * Lg[1]); q = np.array([bp[i], bp[j], tp[j], tp[i]])
                        cv2.fillPoly(img, [fx(q)], tuple(float(x) for x in col * shade), cv2.LINE_AA, 4); cv2.fillPoly(gm, [fx(q)], 0, cv2.LINE_AA, 4)
            cv2.fillPoly(img, [fx(tp)], tuple(float(x) for x in col * .66), cv2.LINE_AA, 4); cv2.fillPoly(gm, [fx(tp)], 0, cv2.LINE_AA, 4)
            g2 = g + max(.035 * F[k], 2.2 / s)
            if F[k] * s > 9: cv2.fillPoly(img, [fx(proj(ap(M[k], corners(k, g2)), z))], tuple(float(x) for x in col * .93), cv2.LINE_AA, 4)
            ap_ = proj(ap(M[k], ARCPTS[k]), z); b = float(base[k]); f = float(min(1.0, fl[k]))
            cv2.polylines(img, [fx(ap_)], False, tuple(float(x) for x in col * .34), int(round(lw + 4)), cv2.LINE_AA, 4)
            lc = np.array([150, 140, 122], np.float32) * (1 - b) + np.array([250, 232, 190], np.float32) * b; lc = lc + (255 - lc) * f
            cv2.polylines(img, [fx(ap_)], False, tuple(float(x) for x in lc), int(round(lw)), cv2.LINE_AA, 4)
            if b > 0: cv2.polylines(gm, [fx(ap_)], False, float(min(255, 255 * (.30 * b + .7 * f))), int(round(lw + 2)), cv2.LINE_AA, 4)
            if ball is not None and t >= T4 and (k > ball[0] or (k == ball[0] and ball[3] < 1)):      # 玉が通った所は、金色に光ったまま
                u0 = ball[3] if k == ball[0] else 0.0; i0 = int(math.floor(u0 * 48)); seg = np.concatenate([proj(ap(M[k], arc_pt(k, u0)[None]), z), ap_[i0 + 1:]]) if i0 < 48 else None
                if seg is not None and len(seg) > 1:
                    gc = np.array([255, 196, 96], np.float32); cv2.polylines(img, [fx(seg)], False, tuple(float(x) for x in gc * (.55 + .45 * bfade) + lc * .0), int(round(lw)), cv2.LINE_AA, 4)
                    cv2.polylines(gm, [fx(seg)], False, float(200 * bfade), int(round(lw + 2)), cv2.LINE_AA, 4)
            if ball is not None and ball[0] == k:
                ballpx = proj(ball[1][None], ball[2] + .0)[0]; cv2.circle(gm, (int(ballpx[0]), int(ballpx[1])), 9, 0, -1)
                self._ball_now = (ballpx, len(order) - 1 - order.index(k))
        if flat > .5:                                         # ちょうつがいの鋲
            for m in range(N - 1):
                if F[m] * s < 7: continue
                q = proj(ap(M[m], PIN[m][None]))[0]; r = float(np.clip(.07 * F[m] * s, 2.5, 7)); cv2.circle(img, (int(q[0] * 16), int(q[1] * 16)), int(r * 16), (58, 46, 40), -1, cv2.LINE_AA, 4)
                cv2.circle(img, (int((q[0] - r * .25) * 16), int((q[1] - r * .25) * 16)), int(r * .5 * 16), (214, 180, 120), -1, cv2.LINE_AA, 4)
        buf = img.astype(np.float32) * (self.tex[..., None] / 255)
        gl = cv2.GaussianBlur(cv2.resize(gm, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), 6).astype(np.float32) / 255
        gl = cv2.resize(gl, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * np.array([1.0, .80, .50], np.float32) * .55; buf = 1 - (1 - buf) * (1 - np.clip(gl, 0, 1))
        if ball is not None and ballpx is not None and bfade > 0:
            # 手前の箱にかくれている玉は描かない（かくれ方は、玉のいる箱より後に描いた箱が玉の位置を塗ったかで決める）
            vis = self._visible(ball, order, M, hs, proj, ballpx)
            if vis:
                T.add_glow(buf, self.g_big, ballpx[0], ballpx[1], (255, 190, 110), .16 * bfade); T.add_glow(buf, self.g_ball, ballpx[0], ballpx[1], (255, 206, 130), .75 * bfade); T.add_glow(buf, self.g_core, ballpx[0], ballpx[1], (255, 250, 240), 1.0 * bfade)
        labels = []
        if flat > .3:
            for k in range(N):
                side = F[k] * s
                if side < 40: continue
                c = proj(ap(M[k], np.array([[(RECT[k][0] + RECT[k][2]) / 2, (RECT[k][1] + RECT[k][3]) / 2]])))[0]
                if -100 < c[0] < W + 100 and -100 < c[1] < H + 100: labels.append((c, str(F[k]), int(np.clip(side * .26, 20, 120)), tuple(int(x) for x in COLS[k] * .42)))
        def draw(d):
            for c, sx, sz, col in labels: d.text((float(c[0]), float(c[1])), sx, font=T.fnt(sz, True), fill=col + (int(215 * flat),), anchor="mm")
            title_draw(d)
        return T.to_frame(buf, draw, grain=fi % NF)
    def _visible(self, ball, order, M, hs, proj, ballpx):
        k = ball[0]; i = order.index(k)
        for o in order[i + 1:]:
            cs = ap(M[o], corners(o)); polys = [proj(cs, hs[o])]
            if hs[o] > 1e-3:
                bp = proj(cs, 0.0); tp = polys[0]; polys += [np.array([bp[a], bp[(a + 1) % 4], tp[(a + 1) % 4], tp[a]]) for a in range(4)]
            for q in polys:
                if cv2.pointPolygonTest(q.astype(np.float32), (float(ballpx[0]), float(ballpx[1])), False) > 0: return False
        return True

# ---------- 音 ----------
def notes():
    out = []
    def ct(t, lo, hi): return P.chord_tones(int(t // CL) % 8, lo, hi)
    for m in range(N - 1):
        tl = TL[m]; out.append((tl, ct(tl, 45, 60)[0], .78, .5))                                   # 折れて当たる
        tn = ct(tl + RUN0, 57, 93)
        for i in range(m + 2): te = tl + RUN0 + RDT * i; out.append((te, tn[min(i, len(tn) - 1)], .42 + .03 * i, .25 + .5 * i / (m + 1)))   # つながった弧を、光が中心から外へ
    for k in range(N): te = rise_t0(k) + RISE_D; tn = ct(te, 50, 86); out.append((te, tn[max(0, len(tn) - 1 - k)], .40, .5))                # 箱が上がりきる
    for (tt, vv, k, drop) in BHITS:
        e = vv * math.sqrt(drop)
        if e < .6: continue
        tn = ct(tt, 55, 90); out.append((tt, tn[min(len(tn) - 1, N - 1 - k)], float(np.clip(.25 + .09 * e, .25, .85)), .5))                   # 玉が段に落ちる・はねる
    tn = ct(T5, 57, 86)
    for i, mi in enumerate(tn[1:8:1][:6]): out.append((T5 + .075 * i, mi, .62, .3 + .08 * i))                                                 # 中心に着く（和音を下から上へ）
    return sorted(out)
def audio(path):
    m = P.Mix(DUR + .5); tone0 = P.tone
    def dry(mi, inst="nylon", vel=.7, dur=None):
        x = tone0(mi, inst, vel, dur); return x * np.exp(-np.arange(len(x)) / (P.SR * .095)).astype(np.float32)
    P.tone = dry
    for t, mi, vel, pan in notes(): m.add(t, mi, "nylon", vel=vel, pan=pan)
    P.tone = tone0; return m.write(path, dur=DUR + .3)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_fibfold", exist_ok=True)
    if cmd == "sim":
        print("長さ", round(DUR, 2), "コマ", NF, "和音1つ", round(CL, 2), "長方形", BB, "折り終わり", round(T_FOLD_END, 2), "立体", round(T3, 2), "玉が落ちる", round(T4, 2), "中心に着く", round(T5, 2), "ほどける", round(T6, 2))
        print("折れて当たる時刻", [round(x, 2) for x in TL]); print("弧を転がる時間", [round(x, 2) for x in ARC_T][::-1])
        print("カメラの縮尺（折るごと）", [round(k[1], 1) for k in KEYS], "終わり", round(CAM_END[1], 1), CAM_END[0])
        ns = notes(); ts = np.array([n[0] for n in ns]); print("音の数", len(ns))
        for a in range(0, int(DUR) + 1, 4): print(f"  {a:2d}〜{a + 4:2d}秒：1秒に {np.sum((ts >= a) & (ts < a + 4)) / 4:.2f} 音")
        d = np.diff(ts); i = int(d.argmax()); print("いちばん長い間", round(float(d[i]), 2), "秒（", round(float(ts[i]), 2), "から）／最後の音", round(float(ts[-1]), 2))
        # 折っている途中で、正方形どうしが重ならないこと
        worst = 0.0
        for t in np.arange(0, T_FOLD_END, .05):
            Mm = poses(fold_at(t)); polys = [ap(Mm[k], corners(k, .01 * F[k])).astype(np.float32) for k in range(N)]
            for a in range(N):
                for b in range(a + 1, N):
                    r, _ = cv2.intersectConvexConvex(polys[a], polys[b]); worst = max(worst, r)
        print("折っている途中の重なり（面積の最大）", round(worst, 4)); sys.exit()
    sc = Scene()
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2:]] or [0, .9, 4, 9, 15, 19, 21, 23.5, 27, 31, 35, 38, 40.5, DUR - .5]
        for a in at: Image.fromarray(sc.frame(int(a * FPS))).save(f"build_fibfold/s_{a:05.1f}_{T.LANG}.jpg", quality=92); print(a, flush=True)
        sys.exit()
    out = f"output/fibfold1_{T.LANG}.mp4"; wav = f"build_fibfold/a_{T.LANG}.wav"; audio(wav); os.makedirs("output", exist_ok=True)
    T.encode(NF + 1, sc.frame, wav, out); print(out)
