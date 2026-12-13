# starfold.py — 矢じり形（ペンローズのダーツ）5枚を先端の留め具でつないだ鎖を、回しながら折ると星（五芒星）になる（縦のショート・ループ）
#   12/14 持ち主「こういうギミック系でおそう。ボールよりこっち系」（fibfold が英語で伸びたので、その続き）
#   形：正しい五芒星を、中心と10個の頂点で10枚の三角に切り、2枚ずつ合わせた矢じり5枚。となりとは星の先端1点でつながる
#   折り方：先端の留め具を 90度 ずつ。ぶつからない順を計算で調べた（端→端→内→内）。全体はずっとゆっくり回る（1周で360度、ループのため）
#   各矢じりには五芒星の線の切れはしが描いてある。そろうと、切れはしがつながって五芒星（中に五角形）になる → 光る玉が一筆書きでなぞる → ほどけて最初へ
#   python3 tools/starfold.py sim ／ stills [秒…] ／ all（LANG_OUT=en で英語）→ output/starfold1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pleasant as P
import fibfold as FB

W, H, FPS = T.W, T.H, T.FPS
R = 1.0; RI = math.sin(math.radians(18)) / math.sin(math.radians(126))      # 内側の頂点までの距離（0.382 = 1/φ²）
V = [np.array([(R if j % 2 == 0 else RI) * math.cos(math.pi / 2 + j * math.pi / 5), (R if j % 2 == 0 else RI) * math.sin(math.pi / 2 + j * math.pi / 5)]) for j in range(10)]
O = np.zeros(2); NP_ = 5
PIECE = [np.array([O, V[2 * i], V[2 * i + 1], V[(2 * i + 2) % 10]]) for i in range(NP_)]      # 矢じり i（中心・先端・くぼみ・次の先端）
PIN = [V[2 * i + 2] for i in range(NP_ - 1)]                                                  # 矢じり i と i+1 の留め具
BETA = math.radians(90); ORDER = [0, 3, 1, 2]                                                 # 留め具ごとの開き。折る順（ぶつからない順）
COLS = [np.array(c, np.float32) for c in [(236, 190, 124), (234, 142, 96), (204, 96, 104), (144, 80, 132), (84, 78, 140)]]

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def sm5(x): x = min(1.0, max(0.0, x)); return x * x * x * (x * (6 * x - 15) + 10)
def poses(fold):
    M = [None] * NP_; cur = np.eye(3); M[NP_ - 1] = cur.copy()
    for m in range(NP_ - 2, -1, -1):
        a = BETA * (1 - fold[m]); c, s = math.cos(a), math.sin(a); p = PIN[m]
        cur = cur @ np.array([[c, -s, p[0] - c * p[0] + s * p[1]], [s, c, p[1] - s * p[0] - c * p[1]], [0, 0, 1]]); M[m] = cur.copy()
    return M
def ap(M, pts): pts = np.asarray(pts, np.float64); return pts @ M[:2, :2].T + M[:2, 2]

# 五芒星の線（先端 k → 先端 k+2）を、矢じりごとに切り分ける（細かく点を取り、矢じりの中にある所だけ残す）
TIP = [V[2 * k] for k in range(5)]
def inside(poly, p, eps=1e-6): return cv2.pointPolygonTest(poly.astype(np.float32) * 1000, (float(p[0] * 1000), float(p[1] * 1000)), True) >= -eps * 1000 - .5
LINES = [[] for _ in range(NP_)]                                   # 矢じりごとの線の切れはし（[点の並び, 線の番号, 線の上の位置 0..1 の始まりと終わり]）
for k in range(5):
    a, b = TIP[k], TIP[(k + 2) % 5]; us = np.linspace(0, 1, 401)
    for i in range(NP_):
        ins = [inside(PIECE[i], a + (b - a) * u) for u in us]; j = 0
        while j < len(us):
            if ins[j]:
                j0 = j
                while j < len(us) and ins[j]: j += 1
                if j - j0 > 3: LINES[i].append((us[j0], us[j - 1], k))
            else: j += 1
def seg_pts(k, u0, u1, n=24): a, b = TIP[k], TIP[(k + 2) % 5]; return np.stack([a + (b - a) * u for u in np.linspace(u0, u1, n)])

# ---------- 時刻 ----------
T0 = .9; SW = 1.15; GAP = 1.55
TF = {m: T0 + i * GAP for i, m in enumerate(ORDER)}; TL = {m: TF[m] + SW for m in ORDER}
T_FOLD_END = max(TL.values()); T_LINK = T_FOLD_END + .25; LINK_D = .9          # 線の切れはしがつながって光る
STROKE = [(0, 2), (2, 4), (4, 1), (1, 3), (3, 0)]                               # 一筆書き：先端 0→2→4→1→3→0
T_DRAW = T_LINK + LINK_D + .35; DSEG = .62; T_DRAW_END = T_DRAW + DSEG * 5
# 12/14「もっと2次元的3次元的な展開」→ 星の中心がせり上がって立体の星になり、カメラが斜めに倒れる。玉が頂点に落ちて、稜線を先端まで転がる
T_LIFT = T_DRAW_END + .3; LIFT_D = 1.7; HZ = .6; E3 = math.radians(42)
GRAV = 9.0; DROP0 = .9; REST = .5
T_BALL = T_LIFT + LIFT_D + .2                                  # 玉が落ち始める
T_HIT = T_BALL + math.sqrt(2 * DROP0 / GRAV)                    # 頂点に当たる
T_ROLL = T_HIT + 1.05; ROLL_D = 1.15; T_OFF = T_ROLL + ROLL_D  # 稜線を先端まで転がる → 先端から落ちて消える
T_FLAT = T_OFF + .9; FLAT_D = 1.3
T_UNF = T_FLAT + FLAT_D + .1; UNF = 2.6; DUR = T_UNF + UNF
NF = int(round(DUR * FPS)); DUR = NF / FPS; CL = DUR / 8
def fold_at(t):
    if t >= T_UNF: v = 1 - sm5((t - T_UNF) / UNF); return [v] * (NP_ - 1)
    return [min(1.0, max(0.0, (t - TF[m]) / SW)) ** 2.0 for m in range(NP_ - 1)]
def spin(t): return 2 * math.pi * t / DUR
def lift(t): return sm5((t - T_LIFT) / LIFT_D) * (1 - sm5((t - T_FLAT) / FLAT_D))
def elev(t): return math.pi / 2 + (E3 - math.pi / 2) * lift(t)
TRI10 = [(O, V[j], V[(j + 1) % 10]) for j in range(10)]
def _face_lines():
    out = [[] for _ in range(10)]
    for j in range(10):
        tri = np.array(TRI10[j])
        for k in range(5):
            a, b = TIP[k], TIP[(k + 2) % 5]; us = np.linspace(0, 1, 401); ins = [inside(tri, a + (b - a) * u) for u in us]; i = 0
            while i < len(us):
                if ins[i]:
                    i0 = i
                    while i < len(us) and ins[i]: i += 1
                    if i - i0 > 3: out[j].append(np.stack([a + (b - a) * u for u in np.linspace(us[i0], us[i - 1], 30)]))
                else: i += 1
    return out
FACE_LINES = _face_lines()                                     # 立体のとき、面ごとに描く五芒星の線（手前の面にかくれるように）
def height(p, hz):
    """立体の星の面の高さ（中心が hz、縁が 0）。p は星の座標"""
    p = np.atleast_2d(p); a = (np.arctan2(p[:, 1], p[:, 0]) - math.pi / 2) % (2 * math.pi); j = (a // (math.pi / 5)).astype(int) % 10; z = np.zeros(len(p))
    for i in range(len(p)):
        _, A, B = TRI10[j[i]]; m = np.array([[A[0], B[0]], [A[1], B[1]]]); la, lb = np.linalg.solve(m, p[i]); z[i] = hz * max(0.0, 1 - la - lb)
    return z
BOUNCE = []; _v = math.sqrt(2 * GRAV * DROP0); _t = T_HIT
for _n in range(3): _v *= REST; BOUNCE.append((_t, _v)); _t += 2 * _v / GRAV
def ball3(t):
    """玉の (平面の位置, 高さ, 明るさ)。いなければ None"""
    if t < T_BALL or t >= T_OFF + .5: return None
    if t < T_HIT: return np.zeros(2), HZ + DROP0 - .5 * GRAV * (t - T_BALL) ** 2, 1.0
    if t < T_ROLL:
        for (ta, va) in BOUNCE:
            if t < ta + 2 * va / GRAV: return np.zeros(2), HZ + va * (t - ta) - .5 * GRAV * (t - ta) ** 2, 1.0
        return np.zeros(2), HZ, 1.0
    if t < T_OFF: u = ((t - T_ROLL) / ROLL_D) ** 1.6; return TIP[0] * u, HZ * (1 - u), 1.0
    w = (t - T_OFF) / .5; return TIP[0] * (1 + .25 * w), -.6 * w * w, 1 - w                                         # 1周でちょうど1回転（ループ）

# ---------- カメラ（形の重心と、いちばん遠い点で合わせる。回しても縮尺が変わらない） ----------
def fit(fold):
    M = poses(fold); pts = np.concatenate([ap(M[i], PIECE[i]) for i in range(NP_)]); c = pts.mean(0)
    return c, float(np.max(np.linalg.norm(pts - c, axis=1)))
def _cam_tab():
    ts = np.arange(NF + 1) / FPS; C = np.zeros((NF + 1, 2)); S = np.zeros(NF + 1)
    for i, t in enumerate(ts): c, d = fit(fold_at(t)); C[i] = c; S[i] = 430.0 / d
    return C, S
CAMC, CAMS = _cam_tab()
SX, SY = W / 2, 1000.0

class Scene:
    def __init__(self):
        self.pap, self.tex = FB.paper(); self.g_ball = T.glow(26); self.g_core = T.glow(7); self.g_big = T.glow(60)
    def frame(self, fi):
        fi = fi % NF; t = fi / FPS
        fold = fold_at(t); M = poses(fold); cen = CAMC[fi]; s = float(CAMS[fi]); ph = spin(t); cp, sp = math.cos(ph), math.sin(ph)
        Lf = lift(t); e = elev(t); se, ce = math.sin(e), math.cos(e); hz = HZ * Lf
        def proj(p, z=None):
            p = np.atleast_2d(p); dx, dy = p[:, 0] - cen[0], p[:, 1] - cen[1]; u = dx * cp - dy * sp; v = dx * sp + dy * cp
            z = 0.0 if z is None else z
            return np.stack([SX + s * u, SY - s * (v * se + z * ce)], 1)
        def depth(p): p = np.atleast_2d(p); return (p[:, 0] - cen[0]) * sp + (p[:, 1] - cen[1]) * cp
        fx = FB.fx; img = self.pap.copy(); gm = np.zeros((H, W), np.uint8)
        polys = [proj(ap(M[i], PIECE[i])) for i in range(NP_)]
        sh = np.zeros((H // 2, W // 2), np.uint8)                                   # 影
        for q in polys: cv2.fillPoly(sh, [fx((q + np.array([7, 9])) / 2)], 255, cv2.LINE_AA, 4)
        sh = cv2.GaussianBlur(sh, (0, 0), 8).astype(np.float32) / 255 * .45; img = (img * (1 - sh[..., None].repeat(2, 0).repeat(2, 1))).astype(np.uint8)
        fade = 1 - sm((t - T_UNF) / (UNF * .6)) if t >= T_UNF else 1.0
        link = sm((t - T_LINK) / LINK_D) * fade                                    # 線がつながって光る度合い
        lw = float(np.clip(s * .022, 3, 7)); edge_lit = self.edges_lit(t) * fade
        if Lf > 1e-3:                                                     # 立体：10枚の三角の面を奥から描く（明るさは面の向きで）
            Lg = np.array([-.45, .55, .70]); Lg /= np.linalg.norm(Lg); faces = []
            for j in range(10):
                tri = np.array(TRI10[j]); z = np.array([hz, 0, 0]); n = np.cross(np.r_[tri[1] - tri[0], -hz], np.r_[tri[2] - tri[0], -hz]); n /= np.linalg.norm(n)
                if n[2] < 0: n = -n
                faces.append((float(depth(tri.mean(0)[None])[0]), j, tri, z, n))
            for dd, j, tri, z, n in sorted(faces, key=lambda f: -f[0]):
                col = COLS[j // 2]; sh_ = .72 + Lf * (.42 * float(n @ Lg) - .30); q = proj(tri, z)
                cv2.fillPoly(img, [fx(q)], tuple(float(x) for x in np.clip(col * sh_, 0, 255)), cv2.LINE_AA, 4); cv2.fillPoly(gm, [fx(q)], 0, cv2.LINE_AA, 4)
                gc = np.array([255, 196, 96], np.float32)
                for pw in FACE_LINES[j]:
                    p = proj(pw, height(pw, hz)); cv2.polylines(img, [fx(p)], False, tuple(float(x) for x in gc), int(round(lw)), cv2.LINE_AA, 4)
                    cv2.polylines(gm, [fx(p)], False, 190.0, int(round(lw + 2)), cv2.LINE_AA, 4)
        for i in range(NP_ if Lf <= 1e-3 else 0):
            col = COLS[i]; q = polys[i]
            if Lf <= 1e-3:
                cv2.fillPoly(img, [fx(q)], tuple(float(x) for x in col * .64), cv2.LINE_AA, 4)
                c = q.mean(0); qi = c + (q - c) * .93; cv2.fillPoly(img, [fx(qi)], tuple(float(x) for x in col * .80), cv2.LINE_AA, 4)
            # 外の縁（先端→くぼみ→先端）：折れてとなりとつながると明るくなる
            e = proj(ap(M[i], np.array([V[2 * i], V[2 * i + 1], V[(2 * i + 2) % 10]]))); b = float(edge_lit[i])
            lc = np.array([150, 140, 122], np.float32) * (1 - b) + np.array([250, 232, 190], np.float32) * b
            cv2.polylines(img, [fx(e)], False, tuple(float(x) for x in col * .34), int(round(lw + 4)), cv2.LINE_AA, 4)
            cv2.polylines(img, [fx(e)], False, tuple(float(x) for x in lc), int(round(lw)), cv2.LINE_AA, 4)
            if b > 0: cv2.polylines(gm, [fx(e)], False, float(150 * b), int(round(lw + 2)), cv2.LINE_AA, 4)
            # 五芒星の線の切れはし
            for (u0, u1, k) in LINES[i]:
                if abs(u0 - u1) < 1e-6: continue
                pw = ap(M[i], seg_pts(k, u0, u1, 40)); p = proj(pw, height(pw, hz) if Lf > 1e-3 else None); on = link
                lc2 = np.array([120, 110, 100], np.float32) * (1 - on) + np.array([250, 232, 190], np.float32) * on
                cv2.polylines(img, [fx(p)], False, tuple(float(x) for x in lc2), max(2, int(round(lw * .7))), cv2.LINE_AA, 4)
                if on > 0: cv2.polylines(gm, [fx(p)], False, float(150 * on), int(round(lw * .7 + 2)), cv2.LINE_AA, 4)
        # 留め具の鋲
        for m in range(NP_ - 1):
            if Lf > .02: break
            q = proj(ap(M[m + 1], PIN[m][None]))[0]; r = float(np.clip(.045 * s, 3, 8))
            cv2.circle(img, (int(q[0] * 16), int(q[1] * 16)), int(r * 16), (58, 46, 40), -1, cv2.LINE_AA, 4)
            cv2.circle(img, (int((q[0] - r * .25) * 16), int((q[1] - r * .25) * 16)), int(r * .5 * 16), (214, 180, 120), -1, cv2.LINE_AA, 4)
        # 一筆書き：玉が通った線は金色のまま
        ball = None
        if T_DRAW <= t < T_UNF + .6 and Lf <= 1e-3:
            gc = np.array([255, 196, 96], np.float32); bf = 1 - sm((t - T_UNF) / .6) if t >= T_UNF else 1.0; Mf = M[NP_ - 1]
            for j, (a, b) in enumerate(STROKE):
                u = min(1.0, max(0.0, (t - T_DRAW - j * DSEG) / DSEG))
                if u <= 0: break
                u = sm(u) if u < 1 else 1.0; A, B = TIP[a], TIP[b]
                # 星がそろっている間は、どの矢じりで描いても同じ位置（ほどける間は、いちばん大きく動かない矢じりに乗せる）
                pw = ap(Mf, np.stack([A + (B - A) * x for x in np.linspace(0, u, 60)])); p = proj(pw, height(pw, hz) if Lf > 1e-3 else None)
                cv2.polylines(img, [fx(p)], False, tuple(float(x) for x in gc * (.55 + .45 * bf)), int(round(lw)), cv2.LINE_AA, 4)
                cv2.polylines(gm, [fx(p)], False, float(190 * bf), int(round(lw + 2)), cv2.LINE_AA, 4)
                if u < 1: ball = (p[-1], bf)
            if ball is None and t < T_DRAW_END + .25: ball = (proj(ap(Mf, TIP[0][None]))[0], 1 - sm((t - T_DRAW_END) / .25))
        b3 = ball3(t)
        if b3 is not None: ball = (proj(b3[0][None], b3[1] + .03)[0], b3[2])
        buf = img.astype(np.float32) * (self.tex[..., None] / 255)
        gl = cv2.GaussianBlur(cv2.resize(gm, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), 6).astype(np.float32) / 255
        gl = cv2.resize(gl, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * np.array([1.0, .80, .50], np.float32) * .45; buf = 1 - (1 - buf) * (1 - np.clip(gl, 0, 1))
        if ball is not None:
            (bx, by), bf = ball
            T.add_glow(buf, self.g_big, bx, by, (255, 190, 110), .14 * bf); T.add_glow(buf, self.g_ball, bx, by, (255, 206, 130), .7 * bf); T.add_glow(buf, self.g_core, bx, by, (255, 250, 240), 1.0 * bf)
        def draw(d):
            s_ = T.tr("矢じり5枚の鎖を、先で折りたたむと？", "Fold this chain of 5 arrowheads. What appears?")
            for dx, dy in ((0, 3), (2, 2), (-2, 2), (0, -2)): T.fit_text(d, (W / 2 + dx, 190 + dy), s_, 46, 820, (14, 12, 12, 150), bold=False)
            T.fit_text(d, (W / 2, 190), s_, 46, 820, (236, 232, 222, 235), bold=False)
        return T.to_frame(buf, draw, grain=fi)
    def edges_lit(self, t):
        """矢じりの外の縁：となりと折れてつながったら 1"""
        b = np.zeros(NP_)
        for m in range(NP_ - 1):
            if t >= TL[m]: b[m] = 1; b[m + 1] = 1
        return b

# ---------- 音 ----------
def notes():
    out = []
    def ct(t, lo, hi): return P.chord_tones(int(t // CL) % 8, lo, hi)
    for i, m in enumerate(ORDER):
        tl = TL[m]; out.append((tl, ct(tl, 45, 60)[0], .78, .5)); tn = ct(tl, 57, 88)
        for j in range(2): out.append((tl + .09 * (j + 1), tn[min(len(tn) - 1, 2 * i + j)], .45, .35 + .3 * j))   # 当たって、縁がつながる
    tn = ct(T_LINK, 57, 90)
    for j in range(5): out.append((T_LINK + .14 * j, tn[min(len(tn) - 1, j + 1)], .5, .3 + .1 * j))                 # 星の線がつながる
    for j in range(6):
        te = T_DRAW + j * DSEG; tn = ct(te, 60, 93); out.append((te, tn[min(len(tn) - 1, j + 1)], .6, .5))                # 一筆書き：先端に着くたび
    tn = ct(T_LIFT, 50, 86)
    for j in range(5): out.append((T_LIFT + .25 * j, tn[min(len(tn) - 1, j)], .42, .5))                                   # せり上がる
    hv = math.sqrt(2 * GRAV * DROP0)
    for n, (ta, va) in enumerate([(T_HIT, hv)] + BOUNCE[:-1]):
        if n == 0 or va > .6: tn = ct(ta, 62, 93); out.append((ta, tn[-1 - n], float(.75 * (va / hv) ** .7), .5))    # 頂点ではねる
    tn = ct(T_OFF, 45, 60); out.append((T_OFF, tn[0], .7, .5)); tn = ct(T_OFF, 60, 90); out.append((T_OFF + .08, tn[-1], .45, .6))  # 先端に着く
    return sorted(out)
def audio(path):
    m = P.Mix(DUR + .5); tone0 = P.tone
    def dry(mi, inst="nylon", vel=.7, dur=None):
        x = tone0(mi, inst, vel, dur); return x * np.exp(-np.arange(len(x)) / (P.SR * .095)).astype(np.float32)
    P.tone = dry
    for t, mi, vel, pan in notes(): m.add(t, mi, "nylon", vel=vel, pan=pan)
    P.tone = tone0; return m.write(path, dur=DUR + .3)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_starfold", exist_ok=True)
    if cmd == "sim":
        print("長さ", round(DUR, 2), "折り終わり", round(T_FOLD_END, 2), "線", round(T_LINK, 2), "一筆", round(T_DRAW, 2), "ほどく", round(T_UNF, 2))
        print("切れはし", [len(L) for L in LINES]); worst = 0.0
        for t in np.arange(0, DUR, .04):
            Mm = poses(fold_at(t)); ps = [ap(Mm[i], PIECE[i]) for i in range(NP_)]
            tris = [(ps[i][[0, 1, 2]], ps[i][[0, 2, 3]]) for i in range(NP_)]
            for a in range(NP_):
                for b in range(a + 1, NP_):
                    for x in tris[a]:
                        for y in tris[b]:
                            cx, cy = x.mean(0), y.mean(0); r_, _ = cv2.intersectConvexConvex(((x - cx) * .97 + cx).astype(np.float32), ((y - cy) * .97 + cy).astype(np.float32)); worst = max(worst, r_)
        print("重なり（面積の最大）", round(worst, 5)); sys.exit()
    sc = Scene()
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2:]] or [6.5, 10, T_LIFT + .8, T_LIFT + LIFT_D, T_HIT, T_ROLL + .6, T_OFF + .2, T_FLAT + .6, DUR - .8]
        for a in at: Image.fromarray(sc.frame(int(a * FPS))).save(f"build_starfold/s_{a:05.1f}_{T.LANG}.jpg", quality=92); print(a, flush=True)
        sys.exit()
    out = f"output/starfold1_{T.LANG}.mp4"; wav = f"build_starfold/a_{T.LANG}.wav"; audio(wav); os.makedirs("output", exist_ok=True)
    T.encode(NF, sc.frame, wav, out); print(out)
