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
T_DRAW = T_LINK + LINK_D + .35; DSEG = .78; T_DRAW_END = T_DRAW + DSEG * 5
HOLD = 1.1; T_UNF = T_DRAW_END + HOLD; UNF = 2.6; DUR = T_UNF + UNF
NF = int(round(DUR * FPS)); DUR = NF / FPS; CL = DUR / 8
def fold_at(t):
    if t >= T_UNF: v = 1 - sm5((t - T_UNF) / UNF); return [v] * (NP_ - 1)
    return [min(1.0, max(0.0, (t - TF[m]) / SW)) ** 2.0 for m in range(NP_ - 1)]
def spin(t): return 2 * math.pi * t / DUR                                         # 1周でちょうど1回転（ループ）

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
        def proj(p):
            p = np.atleast_2d(p); dx, dy = p[:, 0] - cen[0], p[:, 1] - cen[1]; u = dx * cp - dy * sp; v = dx * sp + dy * cp
            return np.stack([SX + s * u, SY - s * v], 1)
        fx = FB.fx; img = self.pap.copy(); gm = np.zeros((H, W), np.uint8)
        polys = [proj(ap(M[i], PIECE[i])) for i in range(NP_)]
        sh = np.zeros((H // 2, W // 2), np.uint8)                                   # 影
        for q in polys: cv2.fillPoly(sh, [fx((q + np.array([7, 9])) / 2)], 255, cv2.LINE_AA, 4)
        sh = cv2.GaussianBlur(sh, (0, 0), 8).astype(np.float32) / 255 * .45; img = (img * (1 - sh[..., None].repeat(2, 0).repeat(2, 1))).astype(np.uint8)
        fade = 1 - sm((t - T_UNF) / (UNF * .6)) if t >= T_UNF else 1.0
        link = sm((t - T_LINK) / LINK_D) * fade                                    # 線がつながって光る度合い
        lw = float(np.clip(s * .022, 3, 7)); edge_lit = self.edges_lit(t) * fade
        for i in range(NP_):
            col = COLS[i]; q = polys[i]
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
                p = proj(ap(M[i], seg_pts(k, u0, u1))); on = link
                lc2 = np.array([120, 110, 100], np.float32) * (1 - on) + np.array([250, 232, 190], np.float32) * on
                cv2.polylines(img, [fx(p)], False, tuple(float(x) for x in lc2), max(2, int(round(lw * .7))), cv2.LINE_AA, 4)
                if on > 0: cv2.polylines(gm, [fx(p)], False, float(150 * on), int(round(lw * .7 + 2)), cv2.LINE_AA, 4)
        # 留め具の鋲
        for m in range(NP_ - 1):
            q = proj(ap(M[m + 1], PIN[m][None]))[0]; r = float(np.clip(.045 * s, 3, 8))
            cv2.circle(img, (int(q[0] * 16), int(q[1] * 16)), int(r * 16), (58, 46, 40), -1, cv2.LINE_AA, 4)
            cv2.circle(img, (int((q[0] - r * .25) * 16), int((q[1] - r * .25) * 16)), int(r * .5 * 16), (214, 180, 120), -1, cv2.LINE_AA, 4)
        # 一筆書き：玉が通った線は金色のまま
        ball = None
        if T_DRAW <= t < T_UNF + .6:
            gc = np.array([255, 196, 96], np.float32); bf = 1 - sm((t - T_UNF) / .6) if t >= T_UNF else 1.0; Mf = M[NP_ - 1]
            for j, (a, b) in enumerate(STROKE):
                u = min(1.0, max(0.0, (t - T_DRAW - j * DSEG) / DSEG))
                if u <= 0: break
                u = sm(u) if u < 1 else 1.0; A, B = TIP[a], TIP[b]
                # 星がそろっている間は、どの矢じりで描いても同じ位置（ほどける間は、いちばん大きく動かない矢じりに乗せる）
                p = proj(ap(Mf, np.stack([A + (B - A) * x for x in np.linspace(0, u, 30)])))
                cv2.polylines(img, [fx(p)], False, tuple(float(x) for x in gc * (.55 + .45 * bf)), int(round(lw)), cv2.LINE_AA, 4)
                cv2.polylines(gm, [fx(p)], False, float(190 * bf), int(round(lw + 2)), cv2.LINE_AA, 4)
                if u < 1: ball = (p[-1], bf)
            if ball is None and t < T_DRAW_END + .35: ball = (proj(ap(Mf, TIP[0][None]))[0], 1.0)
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
        at = [float(x) for x in sys.argv[2:]] or [0, 2.5, 4.5, 6.5, 8.0, 9.5, 11, 13.5, DUR - .8]
        for a in at: Image.fromarray(sc.frame(int(a * FPS))).save(f"build_starfold/s_{a:05.1f}_{T.LANG}.jpg", quality=92); print(a, flush=True)
        sys.exit()
    out = f"output/starfold1_{T.LANG}.mp4"; wav = f"build_starfold/a_{T.LANG}.wav"; audio(wav); os.makedirs("output", exist_ok=True)
    T.encode(NF, sc.frame, wav, out); print(out)
