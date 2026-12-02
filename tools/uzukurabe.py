# uzukurabe.py — どの形が、渦のまん中まで届く？（backlog の X「どの形が渦の奥まで届くか」）
#   参考にした文脈（探す係 12/2 のメモ）：sE_u__E2uv8（6,715回／2日、登録1,630人、65秒）。板が詰まった渦巻きの通路に、形を1つずつ入れて、止まった所をくらべる。
#           まねたのは「渦の通路・板・形を1つずつ・上に形の並び」まで。参考のコマは見ていない（Chrome なし。メモの記述から）
#   決まり（1つ）：板を割るのに使う勢い（速さの2乗）は、当たった幅に比例する（幅＝進む向きの先から 5px 入った所の、形の幅）。とがった先は少しの勢いで割れ、平たい面は多く使う。
#           足りなければ板は割れず、はね返る。押し返しは当たった点にかかるので、形は回る。壁とは、まさつ・はね返りのある当たり（pymunk）。床のまさつは一定の減速
#   同じにした所：6つとも、重さ・外接円の半径（25px）・打ちこむ速さ・向き。板は毎回51枚にもどす
#   調整した所：打ちこむ速さ（1120 px/秒）と、幅あたりの勢い（650）。約100通りを試し、「最後の1つがまん中に届き、その前が1枚だけ足りない」組を選んだ（説明欄に書く）。乱数は使っていない
#   順番：玉 → 八角 → 六角 → 四角 → 棒 → 三角。結果：36・32・35・31・50・51枚（三角だけが51枚ぜんぶ割って、まん中へ）
#   ループ：最後に板と数がもどり、玉が入口の道を上がってきて、頭のコマにつながる（中身でループ。loopify は使わない）
#   音：板が割れた瞬間・壁に強く当たった瞬間・割れずにはね返った瞬間だけ（材質は MAT）。高さは、その時の和音（カノン進行）の音で、奥の板ほど高い
#   python3 tools/uzukurabe.py [try|info|stills|all]     LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import pymunk

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "bamboo")
CX, CY = 540.0, 1010.0
RW = float(os.environ.get("RW", "404")); PW = float(os.environ.get("PW", "88"))      # 外の壁の半径、通路の幅（1周で内へ寄る量）
TURNS = float(os.environ.get("TURNS", "3.25")); TH_MAX = 2 * math.pi * TURNS       # 壁の巻き数
RC = float(os.environ.get("RC", "25"))                                            # 形の大きさ（外接円の半径）
V0 = float(os.environ.get("V0", "1120")); CB = float(os.environ.get("CB", "100"))  # 打ちこむ速さ、板1枚を割るのに要る速さ（勢いのうち、この分を失う）
GAP = float(os.environ.get("GAP", "74"))                                          # 板の間かく（通路のまん中で測る）
FRIC = float(os.environ.get("FRIC", ".15")); EL = float(os.environ.get("EL", ".45")); FLOOR = float(os.environ.get("FLOOR", "30"))   # 壁のまさつ・はね返り、床のまさつ（減速 px/秒²）
LANE = 900.0                                                                      # 入口の道の長さ
START = 430.0                                                                     # 打ち出す位置（入口から手前へ）
KINDS = ["rod", "tri", "sq", "hex", "oct", "ball"]; SIDES = {"tri": 3, "sq": 4, "hex": 6, "oct": 8}
SUB = 10; DT = 1 / (FPS * SUB)

def wall_r(th): return RW - PW * th / (2 * math.pi)
def pol(r, a): return (CX + r * math.cos(a), CY - r * math.sin(a))
def mid_r(ph): return wall_r(ph) + PW / 2                                         # 通路のまん中（ph は 2π から）
PH0 = 2 * math.pi; PH1 = TH_MAX                                                  # 通路のはじまりと終わり
def plate_angles():
    out = []; ph = PH0 + 8 / mid_r(PH0)
    while ph < PH1 - .05:
        out.append(ph); ph += GAP / mid_r(ph)
    return out
PL = plate_angles(); NP = len(PL)
WALL_TH = np.linspace(0, TH_MAX, int(TH_MAX * 40))
WALL_PTS = [pol(wall_r(t), t) for t in WALL_TH]
LANE_R = [(CX + RW, CY), (CX + RW, CY + LANE)]; LANE_L = [(CX + RW - PW, CY), (CX + RW - PW, CY + LANE)]

def verts(kind):
    if kind == "rod": a, b = RC, 4.5; return [(-a, -b), (a, -b), (a, b), (-a, b)]
    n = SIDES[kind]; return [(RC * math.cos(2 * math.pi * k / n), RC * math.sin(2 * math.pi * k / n)) for k in range(n)]

DELTA = float(os.environ.get("DELTA", "5")); KAPPA = float(os.environ.get("KAPPA", "650"))    # 幅を測る深さ（先から何 px 入った所か）、幅1px あたりの押し返し
def front_width(kind, x, y, ang, tx, ty):
    """進む向き (tx, ty) の先から DELTA だけ入った所の、形の幅と、そのまん中の点"""
    nx, ny = -ty, tx
    if kind == "ball":
        return 2 * math.sqrt(2 * RC * DELTA - DELTA * DELTA), (x + tx * RC, y + ty * RC)
    c, s_ = math.cos(ang), math.sin(ang); vs = [(x + vx * c - vy * s_, y + vx * s_ + vy * c) for vx, vy in verts(kind)]
    pr = [vx * tx + vy * ty for vx, vy in vs]; f = max(pr); cut = f - DELTA; lat = []
    m = len(vs)
    for i in range(m):
        a, b = vs[i], vs[(i + 1) % m]; pa, pb = pr[i], pr[(i + 1) % m]
        if pa >= cut: lat.append(a[0] * nx + a[1] * ny)
        if (pa - cut) * (pb - cut) < 0:
            q = (cut - pa) / (pb - pa); lat.append((a[0] + (b[0] - a[0]) * q) * nx + (a[1] + (b[1] - a[1]) * q) * ny)
    lo, hi = min(lat), max(lat); mid = (lo + hi) / 2
    return hi - lo, (mid * nx + f * tx, mid * ny + f * ty)

def simulate(kind, v0=None, maxt=14.0):
    """1つの形を打ちこむ。返すもの：位置と向き（1/600 秒ごと）、板が割れた出来事 [(t, 板, 速さ)]、壁に当たった出来事 [(t, 強さ, x, y)]、止まった時刻"""
    v0 = V0 if v0 is None else v0
    sp = pymunk.Space(); sp.gravity = (0, 0); sb = sp.static_body
    def seg(a, b, ct, el=EL):
        s = pymunk.Segment(sb, a, b, 3.0); s.friction = FRIC; s.elasticity = el; s.collision_type = ct; sp.add(s); return s
    for a, b in zip(WALL_PTS, WALL_PTS[1:]): seg(a, b, 2)
    seg(*LANE_R, 2); seg(*LANE_L, 2)
    plates = {}
    for k, ph in enumerate(PL):
        s = seg(pol(wall_r(ph) + 3, ph), pol(wall_r(ph - 2 * math.pi) - 3, ph), 3, el=.15); s.k = k; plates[k] = s
    body = pymunk.Body(1.0, 1.0)
    if kind == "ball": shp = pymunk.Circle(body, RC); body.moment = pymunk.moment_for_circle(1.0, 0, RC)
    else: vs = verts(kind); shp = pymunk.Poly(body, vs, radius=.5); body.moment = pymunk.moment_for_poly(1.0, vs)
    shp.friction = FRIC; shp.elasticity = EL; shp.collision_type = 1
    body.position = (CX + RW - PW / 2, CY + START); body.velocity = (0, -v0); body.angle = math.pi / 2 if kind == "rod" else (math.pi / 2 if kind == "tri" else 0.0)
    sp.add(body, shp); breaks = []; hits = []; holds = []; now = [0.0]
    def on_plate(arb, space, data):
        pl = arb.shapes[1]; k = pl.k; ph = PL[k]; tx, ty = -math.sin(ph), -math.cos(ph)       # 通路の進む向き（画面の座標）
        wd, (px, py) = front_width(kind, body.position.x, body.position.y, body.angle, tx, ty)
        vn = body.velocity.x * tx + body.velocity.y * ty; e2 = KAPPA * wd                      # 板を割るのに使う勢い（速さの2乗）は、当たった幅に比例
        if vn > 0 and vn * vn > e2:
            J = vn - math.sqrt(vn * vn - e2)
            body.apply_impulse_at_world_point((-J * tx, -J * ty), (px, py))
            breaks.append((now[0], k, vn, wd)); space.add_post_step_callback(lambda s_, key: s_.remove(pl) if pl in s_.shapes else None, ("rm", k)); arb.process_collision = False
        elif arb.is_first_contact: holds.append((now[0], k))
    def on_wall(arb, space, data):
        if arb.is_first_contact:
            j = arb.total_impulse.length
            if j > 25: p = arb.contact_point_set.points[0].point_a; hits.append((now[0], j, p.x, p.y, arb.shapes[1].collision_type))
    sp.on_collision(1, 3, begin=on_plate, post_solve=on_wall); sp.on_collision(1, 2, post_solve=on_wall)
    pos = []; still = 0; n = int(maxt / DT)
    for i in range(n):
        now[0] = i * DT; pos.append((body.position.x, body.position.y, body.angle))
        v = body.velocity; s = v.length                                                      # 床のまさつ：一定の減速（回転にも）
        if s > 1e-6: body.velocity = v * max(0.0, 1 - FLOOR * DT / s)
        w_ = body.angular_velocity
        if abs(w_) > 1e-6: body.angular_velocity = w_ * max(0.0, 1 - (FLOOR / RC) * 1.2 * DT / abs(w_))
        sp.step(DT)
        still = still + 1 if body.velocity.length < 6 and abs(body.angular_velocity) < .3 else 0
        if still > .25 / DT: break
    return dict(kind=kind, pos=np.array(pos, np.float32), breaks=breaks, hits=hits, tend=len(pos) * DT, n=len(breaks), holds=holds)


# ---------- 6つの形の結果（計算は1回だけ。結果はファイルに残し、作り直しても同じ絵になる） ----------
ORDER = ["ball", "oct", "hex", "sq", "rod", "tri"]
CACHE = os.path.join(T.ROOT, "nazo", "manual", "uzukurabe", f"sim_v{int(V0)}_k{int(KAPPA)}.npz")
def load():
    if os.path.exists(CACHE):
        z = np.load(CACHE, allow_pickle=True); return [z[kd].item() for kd in ORDER]
    rs = [simulate(kd) for kd in ORDER]; os.makedirs(os.path.dirname(CACHE), exist_ok=True); np.savez_compressed(CACHE, **{r["kind"]: np.array(r, dtype=object) for r in rs}); return rs
RS = load()
def cut_of(r):
    lb = r["breaks"][-1][0]; h = [x[0] for x in r["holds"] if x[0] > lb]
    return min(r["tend"], h[0] + .8) if h else lb + 1.0
CUT = [round(cut_of(r) * FPS) / FPS for r in RS]; S0 = [float(sum(CUT[:i])) for i in range(6)]; TEND = float(sum(CUT)); TR = 1.1   # 1つあたりの長さ、始まる時刻、最後の「もどる」時間
NF = round((TEND + TR) * FPS); DUR = NF / FPS
BT = [np.array([b[0] for b in r["breaks"]]) for r in RS]; BK = [[b[1] for b in r["breaks"]] for r in RS]; NB = [r["n"] for r in RS]
YO = 150.0
def mx(x): return W - x                                                             # 絵は左右を逆にする（入口の道を左下に。右下はボタンが重なる）
def pose(i, tau):
    """形 i の、打ちこんでから tau 秒後の位置と向き（画面の座標）"""
    P = RS[i]["pos"]; q = max(0.0, tau) / DT; a = min(len(P) - 1, int(q)); b = min(len(P) - 1, a + 1); f = q - a
    x, y, ang = P[a] * (1 - f) + P[b] * f; return mx(float(x)), float(y) + YO, math.pi - float(ang)
def phase(t):
    """時刻 t に動いている形の番号と、その形の時間。もどる間は (6, 経った時間)"""
    if t >= TEND: return 6, t - TEND
    i = max(k for k in range(6) if S0[k] <= t + 1e-9); return i, t - S0[i]

# ---------- 音 ----------
def notes():
    out = []
    for i, r in enumerate(RS):
        for t, k, vn, wd in r["breaks"]:
            if t < CUT[i] + .5: out.append((S0[i] + t, .06 + .86 * k / (NP - 1), .42 + .40 * min(1, vn / V0)))
        if NB[i] == NP: t = r["breaks"][-1][0]; out += [(S0[i] + t + .08, .97, .8), (S0[i] + t + .16, .999, .85)]        # まん中に届いた：和音を上へ
        lb = r["breaks"][-1][0]
        for t, k in r["holds"]:
            if lb < t < CUT[i]: out.append((S0[i] + t, max(0, .06 + .86 * k / (NP - 1) - .30), .34)); break                 # 割れずにはね返った1打
        last = -1
        for t, j, x, y, ct in r["hits"]:
            if ct == 2 and j > 140 and t < CUT[i] and t - last > .12 and np.abs(BT[i] - t).min() > .05: out.append((S0[i] + t, .02, .22 + min(.25, j / 2400))); last = t
    return sorted(out)
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    return A.write(path)

# ---------- 絵 ----------
COLS = {"ball": (255, 232, 190), "oct": (104, 176, 226), "hex": (124, 204, 150), "sq": (184, 124, 214), "rod": (240, 228, 104), "tri": (238, 116, 112)}
STOPS = [(240, 220, 172), (236, 172, 112), (216, 118, 112), (168, 112, 184), (106, 118, 200), (100, 166, 208)]      # 板の色：入口のクリーム → 橙 → 紅 → すみれ → 藍 → 空（奥へ）
def pal(k):
    x = k / (NP - 1) * (len(STOPS) - 1); i = min(len(STOPS) - 2, int(x)); f = x - i; return np.array([STOPS[i][c] * (1 - f) + STOPS[i + 1][c] * f for c in range(3)], np.float32) / 255
def shape_sprite(kind, col, scale=1.0, ss=4):
    """形の絵（RGBA）。まん中が明るく、ふちへ色が深くなる（どの向きでも同じ見え方。回しても光の向きがおかしくならない）"""
    R = RC * scale; n = int((R + 6) * 2 * ss); c0 = n / 2; m = np.zeros((n, n), np.uint8)
    if kind == "ball": cv2.circle(m, (int(c0 * 16), int(c0 * 16)), int(R * ss * 16), 255, -1, cv2.LINE_AA, 4)
    else: cv2.fillPoly(m, [np.array([[(c0 + vx * scale * ss) * 16, (c0 + vy * scale * ss) * 16] for vx, vy in verts(kind)]).round().astype(np.int32)], 255, cv2.LINE_AA, 4)
    a = m.astype(np.float32) / 255; core = cv2.GaussianBlur(a, (0, 0), R * ss * (.20 if kind == "rod" else .34)); core = np.clip((core - .5) * 2, 0, 1)
    c = np.asarray(col, np.float32) / 255; rgb = c * (.62 + .38 * core[..., None]) + (1 - c) * (.55 * core[..., None] ** 2.2)
    edge = a - cv2.erode(a, np.ones((3, 3), np.uint8), iterations=ss); rgb = rgb + .10 * edge[..., None]
    k = n // ss; rgb = cv2.resize(np.clip(rgb, 0, 1) * a[..., None], (k, k), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (k, k), interpolation=cv2.INTER_AREA)
    return np.dstack([rgb / np.maximum(a, 1e-4)[..., None], a]).astype(np.float32)
SPR = [shape_sprite(kd, COLS[kd]) for kd in ORDER]; ICON = [shape_sprite(kd, COLS[kd], scale=.92) for kd in ORDER]
GL_S, GL_M, GL_B = T.glow(9), T.glow(20), T.glow(44)
def bar(a, b, col, th=9.0, ss=3):
    """板1枚（a から b への太い棒。上の面取りが明るい）→ (RGBA, 左上 x, 左上 y)"""
    x0 = int(min(a[0], b[0]) - th - 2); y0 = int(min(a[1], b[1]) - th - 2); w = int(abs(a[0] - b[0]) + 2 * th + 5); h = int(abs(a[1] - b[1]) + 2 * th + 5)
    A = np.zeros((h * ss, w * ss), np.uint8); Hh = np.zeros((h * ss, w * ss), np.uint8); f = lambda p, o=(0, 0): (int(round((p[0] - x0 + o[0]) * ss * 16)), int(round((p[1] - y0 + o[1]) * ss * 16)))
    cv2.line(A, f(a), f(b), 255, int(th * ss), cv2.LINE_AA, 4); cv2.line(Hh, f(a, (-1.3, -1.8)), f(b, (-1.3, -1.8)), 255, int(th * ss * .45), cv2.LINE_AA, 4)
    al = cv2.resize(A.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA); hi = cv2.resize(np.minimum(A, Hh).astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)
    rng = np.random.default_rng(int(abs(a[0] * 7 + a[1] * 13))); g = 1 + .05 * cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.2)
    rgb = np.clip((col * .80)[None, None] * g[..., None] + hi[..., None] * (.22 * col + .06), 0, 1); return np.dstack([rgb, al]).astype(np.float32), x0, y0
def mpol(r, a): x, y = pol(r, a); return (mx(x), y + YO)
PLATE = []                                                                          # 板ごと：全体、内がわ半分、外がわ半分、まん中の点、進む向き
for k, ph in enumerate(PL):
    a = mpol(wall_r(ph) + 7, ph); b = mpol(wall_r(ph - 2 * math.pi) - 7, ph); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); c = pal(k)
    PLATE.append(dict(full=bar(a, b, c), h1=bar(a, m, c)[0], h2=bar(m, b, c)[0], m=m, a=a, b=b, t=(math.sin(ph), -math.cos(ph)), col=tuple(int(v * 255) for v in c)))
GOAL = (mx(CX), CY + YO); RING = T.ring((255, 226, 122), 22, w=3.0)
def build_static():
    bg = T.background(center=(CX, CY + YO)); im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    T.fit_text(d, (W / 2, 236), T.tr("どの形が、渦のまん中まで届く？", "Which shape can reach the center?"), 56, 840, (255, 226, 122, 255))
    T.fit_text(d, (W / 2, 312), T.tr("板は51枚。重さも速さも、みんな同じ", "51 plates. Same weight, same speed"), 40, 840, (226, 230, 244, 255), bold=False)
    buf = np.asarray(im.convert("RGB"), np.float32) / 255; ss = 2
    pts = np.array([(mx(x), y + YO) for x, y in WALL_PTS], np.float32); lines = [pts, np.array([(mx(x), y + YO) for x, y in LANE_R], np.float32), np.array([(mx(x), y + YO) for x, y in LANE_L], np.float32)]
    def lay(off, th):
        m = np.zeros((H * ss, W * ss), np.uint8)
        for ln in lines: cv2.polylines(m, [((ln + off) * ss * 16).round().astype(np.int32)], False, 255, int(th * ss), cv2.LINE_AA, 4)
        return cv2.resize(m.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)
    body = lay((0, 0), 12); hi = np.minimum(body, lay((-1.8, -2.4), 5)); sh = cv2.GaussianBlur(lay((3, 4.5), 12), (0, 0), 3.5)
    floor = np.zeros((H, W), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dd = np.sqrt((xx - mx(CX)) ** 2 + (yy - CY - YO) ** 2); floor = np.clip((RW - dd) / 6, 0, 1) * .016
    buf += floor[..., None] * np.array([.8, .9, 1.3], np.float32)                                  # 渦の中の床は、ほんの少し明るい
    buf *= (1 - .42 * sh)[..., None]
    rng = np.random.default_rng(5); g = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 1.4) * .9; g2 = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 9) * 4
    wood = np.array([.40, .31, .24], np.float32)[None, None] * (1 + .07 * g + .06 * g2)[..., None] + hi[..., None] * np.array([.20, .17, .12], np.float32)
    buf = buf * (1 - body[..., None]) + np.clip(wood, 0, 1) * body[..., None]
    T.add_glow(buf, GL_B, GOAL[0], GOAL[1], (255, 214, 130), .20); T.blit(buf, RING, GOAL[0], GOAL[1], .9); T.add_glow(buf, GL_S, GOAL[0], GOAL[1], (255, 236, 180), .8)   # まん中のしるし
    return np.clip(buf, 0, 1).astype(np.float32)
BG = build_static()
SLOT_X = [165 + 150 * i for i in range(6)]; SLOT_Y = 446
def regrow_n(i, tau):
    """形 i が打ちこまれた直後：前の形が割った板が、入口から順にもどる。もどり終えた枚数（小数）"""
    return NB[i - 1] * T.sstep(0, 1, tau / .33) if (i > 0 and tau < .33) else 1e9

def make_frame(fi):
    fi = fi % NF; t = fi / FPS; buf = BG.copy(); i, tau = phase(t)
    if i == 6:                                                                      # もどる：板と数がもどり、玉が道を上がってくる
        u = tau; cur = 5; ctau = CUT[5] + u; fade = 1 - T.sstep(0, .6, u); prevn = NP; broken = set(k for k in range(NP) if k >= NP * T.sstep(.1, .85, u)); gro = NP * T.sstep(.1, .85, u)
    else:
        prevn = NB[i - 1] if i > 0 else 0; cur = i; ctau = tau; fade = 1.0; nb = int(np.searchsorted(BT[i], tau, "right")); broken = set(BK[i][:nb]); gro = regrow_n(i, tau)
        if gro < 1e8: broken |= set(k for k in range(prevn) if k >= gro)
    for k in range(NP):                                                             # 板
        P = PLATE[k]; img, x0, y0 = P["full"]; a = 1.0
        if k in broken:
            T.paste(buf, img, x0, y0, al=.10 * (fade if i == 6 else 1)); continue                # 割れた板のあとは、うすく残る
        if gro < 1e8 and k < prevn and gro - k < 1: a = max(0.0, gro - k)
        T.paste(buf, img, x0, y0, al=a)
        if gro < 1e8 and k < prevn and 0 < gro - k < 3: T.add_glow(buf, GL_M, P["m"][0], P["m"][1], P["col"], .30 * (1 - (gro - k) / 3))
    if i < 6:                                                                       # 割れた板：2つに折れて、進む向きへとぶ
        for t0, k in zip(BT[i][max(0, nb - 12):nb], BK[i][max(0, nb - 12):nb]):
            e = tau - t0
            if e > .42: continue
            P = PLATE[k]; al = 1 - T.sstep(.10, .42, e); d = 150 * e - 150 * e * e; tx, ty = P["t"]
            for q, (hp, end) in enumerate(((P["h1"], P["a"]), (P["h2"], P["b"]))):
                cxp = (P["m"][0] + end[0]) / 2 + tx * d * (1.0 + .25 * q); cyp = (P["m"][1] + end[1]) / 2 + ty * d * (1.0 + .25 * q); h, w = hp.shape[:2]
                x0 = min(P["m"][0], end[0]) - 11; y0 = min(P["m"][1], end[1]) - 11
                T.paste_rot(buf, hp, x0 + w / 2 + tx * d * (1 + .25 * q), y0 + h / 2 + ty * d * (1 + .25 * q), (2.6 if q else -2.6) * e, al=al)
            T.add_glow(buf, GL_M, P["m"][0], P["m"][1], P["col"], .50 * (1 - e / .42) ** 2)
    for j in range(cur):                                                            # 前の形は、止まった所にうすく残る
        x, y, ang = pose(j, CUT[j]); T.paste_rot(buf, SPR[j], x, y, ang, al=.34 * fade)
    x, y, ang = pose(cur, ctau); col = COLS[ORDER[cur]]; al = fade if i == 6 else 1.0
    for q in range(9, 0, -1):                                                       # 通ったあとの短い光
        xq, yq, _ = pose(cur, ctau - q / FPS)
        if ctau - q / FPS >= 0 and math.hypot(xq - x, yq - y) > 3: T.add_glow(buf, GL_S, xq, yq, col, .30 * al * (1 - q / 10))
    T.add_glow(buf, GL_B, x, y, col, .22 * al); T.add_glow(buf, GL_M, x, y, col, .34 * al); T.paste_rot(buf, SPR[cur], x, y, ang, al=al)
    if cur == 5 and NB[5] == NP and ctau > BT[5][-1]: e = ctau - BT[5][-1]; T.add_glow(buf, GL_B, GOAL[0], GOAL[1], (255, 220, 140), .75 * math.exp(-e / .5) * al)   # まん中に届いた
    if i == 6:                                                                      # つぎの回の玉が、道を上がってくる
        yb = CY + YO + START + V0 * (TR - tau)
        if yb < H + 60: xb = mx(CX + RW - PW / 2); T.add_glow(buf, GL_B, xb, yb, COLS["ball"], .22); T.add_glow(buf, GL_M, xb, yb, COLS["ball"], .34); T.paste_rot(buf, SPR[0], xb, yb, math.pi)
    def draw(d): pass
    for j in range(6):                                                              # 上の並び：形と、割った枚数
        if i == 6: on = (j == 0) * T.sstep(.5, 1.0, tau / TR); a = max(.30 + .70 * fade * (1 if j <= 5 else 0), on) if False else .30 + .70 * max(fade * 1.0, on)
        else: on = float(j == cur); a = 1.0 if j <= cur else .30
        if on > 0: T.add_glow(buf, GL_B, SLOT_X[j], SLOT_Y, COLS[ORDER[j]], .30 * on)
        T.paste_rot(buf, ICON[j], SLOT_X[j], SLOT_Y, math.pi / 2 if ORDER[j] == "tri" else (math.pi / 8 if ORDER[j] == "oct" else 0.0), al=a)
    def draw(d):
        for j in range(6):
            if i == 6: n = NB[j]; a = int(255 * fade)
            elif j > cur: continue
            else: n = NB[j] if j < cur else int(np.searchsorted(BT[j], tau, "right")); a = 255
            if i == 6 and tau / TR > .5 and j == 0: n = 0; a = int(255 * T.sstep(.5, 1.0, tau / TR))
            if a <= 0: continue
            best = (n == NP); d.text((SLOT_X[j], SLOT_Y + 74), str(n), font=T.fnt(46), fill=((255, 226, 122, a) if best else (240, 242, 250, a) if (j == cur or i == 6) else (176, 182, 204, a)), anchor="mm")
    return T.to_frame(buf, draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_uzu", exist_ok=True)
    if cmd == "info":
        print("長さ", round((NF + 1) / FPS, 2), "秒 / 板", NP, "枚 / 割った枚数", dict(zip(ORDER, NB)), "/ 1つあたり", CUT, "/ 始まり", [round(x, 2) for x in S0])
        nt = notes(); ts = np.array([n[0] for n in nt]); print("音", len(nt), "個 / 間かく 最大", round(float(np.diff(ts).max()), 2), "/ 1秒ごと", [int(x) for x in np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]])
        for i, r in enumerate(RS):
            q = min(len(r["pos"]) - 1, int(CUT[i] / DT)); v = float(np.hypot(*(r["pos"][q][:2] - r["pos"][q - 60][:2]))) / (60 * DT)
            print(ORDER[i], "止まった時刻", round(r["tend"], 2), "切った時刻", CUT[i], "その時の速さ px/秒", round(v, 1))
        print("頭と終わり", pose(0, 0), (mx(CX + RW - PW / 2), CY + YO + START)); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 1.2, S0[1] + .2, S0[2] + 3, S0[4] + 6, TEND - 1.9, TEND - .6, TEND + .5, DUR - 1 / FPS]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_uzu/s_{T.LANG}_{x:05.2f}.jpg", quality=92); print(f"build_uzu/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    if cmd == "try":
        for kd in KINDS:
            r = simulate(kd); bt = [b[0] for b in r["breaks"]]; print(kd, "割った", r["n"], "/ 止まるまで", round(r["tend"], 2), "秒 / 壁", len(r["hits"]), "回 / 1秒ごとの板", np.histogram(bt, bins=np.arange(0, 15))[0].tolist())
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/uzukurabe1_{T.LANG}.mp4"; wav = f"build_uzu/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
