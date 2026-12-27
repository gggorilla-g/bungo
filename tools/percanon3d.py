# percanon3d.py — 設計の確認用の粗い3D（寸法は percanon.py のまま。1m=4単位）。python3 tools/percanon3d.py stills 出力先 | time
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["NOLAB"] = "1"
import numpy as np, cv2
import orch as M; from orch import O, B
import percanon as P
S = 4.0; TAU = 2 * math.pi; V3 = lambda *a: np.array(a, float); Y = V3(0, 1, 0)
ALU = (.50, .52, .55, .80, 1); STE = (.62, .64, .67, .92, 1); BRS = (.78, .53, .27, .82, 1); RUB = (.018, .018, .020, .35, 0); DRK = (.050, .054, .060, .55, 1); BALL = (.86, .88, .90, .985, 1); FELT = (.10, .11, .13, .15, 0)
O.BG = np.array((.030, .033, .038), np.float32); EPS = {}
C1, C2, C3 = V3(0, 0, 0), V3(2 * P.R1, 0, 0), V3(-.86, 0, 0); W = P.W1; U3 = (.52, 31.5)
def path(u):      # 主の球の中心（u＝第1打点からの秒、-4.5〜127.5 がレール）
    if u <= 63.5: a = W * (u - 63.5); c, y = C1, P.Y1T - P.PITCH * (u + .5) / 8
    else: a = math.pi - W * (u - 63.5); c, y = C2, P.Y1T - P.PITCH * (u + .5) / 8
    return c + V3(P.R1 * math.cos(a), y, P.R1 * math.sin(a)), V3(math.cos(a), 0, math.sin(a)), a
def path3(u): a = W * (u + .5) + math.pi; return C3 + V3(P.R3 * math.cos(a), .52 - P.PITCH * (u + .5) / 8, P.R3 * math.sin(a)), V3(math.cos(a), 0, math.sin(a)), a
CX, CZ = -.47, .43; HX = -1.20
def ret(s):      # 回収路：塔2の下 → 手前 → 左のコンベア（s＝0〜1）
    p = [V3(.30, .180, 0), V3(.30, .166, .34), V3(.16, .148, .465), V3(-.15, .124, .46), V3(CX, .100, CZ)]; q = min(3.999, s * 4); i = int(q); f = q - i; g = lambda k: p[max(0, min(4, k))]
    return .5 * (2 * g(i) + (g(i + 1) - g(i - 1)) * f + (2 * g(i - 1) - 5 * g(i) + 4 * g(i + 1) - g(i + 2)) * f * f + (3 * g(i) - g(i - 1) - 3 * g(i + 1) + g(i + 2)) * f ** 3)
def feed(s): a, b = V3(CX, P.YTOP, CZ), path(-4.5)[0] + V3(0, .012, .11); e = path(-4.5)[0]; return a + (b - a) * min(1, s * 1.5) if s < .667 else b + (e - b) * (s * 3 - 2)
def main_pos(u):      # 1周192秒のどこにいるか
    if u < 127.5: return path(u)[0]
    if u > P.TMAIN - 4.5: return path(u - P.TMAIN)[0]
    v = u - 127.5; t_up = P.TMAIN - 4.5 - P.RAMP - P.FEED - P.LIFT
    if v < P.RET: return ret((v / P.RET) ** 1.2)
    if u < t_up: return ret(1)
    if u < t_up + P.LIFT: return V3(CX, P.YBOT + P.VCH * (u - t_up), CZ + .0)
    return feed((u - t_up - P.LIFT) / (P.RAMP + P.FEED))
def harm_pos(u):
    if u < 31.5: return path3(u)[0]
    if u > P.THARM - .5: return path3(u - P.THARM)[0]
    top = .60; up = P.THARM - 2.5 - (top - .1) / P.VCH; q = path3(31.5)[0]
    if u < up: s = min(1, (u - 31.5) / 2.0); return q + (V3(HX, .1, .05) - q) * s
    if u < P.THARM - 2.5: return V3(HX, .1 + P.VCH * (u - up), .05)
    a = path3(-.5)[0]; return V3(HX, top, .05) + (a - V3(HX, top, .05)) * (u - P.THARM + 2.5) / 2.0
def static():      # 柱と輪（干渉の確認にも使う）
    o = []; rad = math.radians; pt = lambda c, r, a, y: c + V3(r * math.cos(a), y, r * math.sin(a))
    for a in (45, 90, 135, 180, 225, 270, 315): o.append(("rod", pt(C1, .415, rad(a), .70 if 60 < a < 300 else .800), pt(C1, .415, rad(a), 1.36), .005))
    o += [("arc", C1 + Y * 1.36, .415, rad(178), rad(485)), ("arc", C1 + Y * .70, .415, rad(60), rad(300))]
    for a in (65, 118, 180, 240, 295): o.append(("rod", pt(C1, .415, rad(a), 0), pt(C1, .415, rad(a), .70), .008))
    for a in (0, 45, 90, 225, 270, 315): o.append(("rod", pt(C2, .415, rad(a), 0), pt(C2, .415, rad(a), .76 if a < 120 or a > 240 else .66), .005))
    o += [("arc", C2 + Y * .76, .415, rad(-120), rad(120))]
    for a in (22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5): o.append(("rod", pt(C3, .315, rad(a), 0), pt(C3, .315, rad(a), .58), .005))
    o.append(("arc", C3 + Y * .58, .315, 0, TAU)); return o
def clear():      # すき間の確認：球の全経路・音板・柱・かごの間の最短距離（面から面、mm）
    seg = lambda a, c, n=60: [a + (c - a) * i / n for i in range(n + 1)]; ST = []; 
    for kind, *g in static(): ST += [(q, g[2] if kind == "rod" else .005) for q in (seg(g[0], g[1]) if kind == "rod" else [g[0] + V3(g[1] * math.cos(x), 0, g[1] * math.sin(x)) for x in np.linspace(g[2], g[3], 200)])]
    BA = [[], []]
    for ph in range(4):
        for k in range(32):
            p, n, a = path(ph * 32 + k - P.LAT); L = P.barlen(P.PH[ph][k], P.H12 if ph < 2 else P.H34); tg = V3(-math.sin(a), 0, math.cos(a)); c = p - n * P.R1 + n * .372 - Y * .012; BA[ph // 2] += [(c + tg * L * x + n * w, .0015) for x in np.linspace(-.5, .5, 13) for w in (-.0125, 0, .0125)]
    us = np.arange(-4.5, 127.5, .05); PA = [(path(u)[0], P.RB) for u in us]; RT = [(ret(x), P.RB) for x in np.linspace(.12, 1, 80)]; UP = [(V3(CX, y, CZ), P.RB) for y in np.linspace(.1, P.YTOP, 160)] + [(feed(x), P.RB) for x in np.linspace(0, .9, 60)]; T3 = [(path3(u)[0], P.RB) for u in np.arange(-.5, 31.5, .1)]
    def d(A, C): a, ra = np.array([q[0] for q in A]), np.array([q[1] for q in A]); c, rc = np.array([q[0] for q in C]), np.array([q[1] for q in C]); return round(1000 * min(float((np.linalg.norm(c - x, axis=1) - rc).min() - r) for x, r in zip(a, ra)), 1)
    return {"球（らせん）と柱・輪": d(PA, ST), "球（らせん）と音板": d(PA, BA[0] + BA[1]), "球（回収路）と柱・脚": d(RT, ST), "球（上昇・投入路）と柱・輪": d(UP, ST), "球（和声の塔）と柱": d(T3, ST), "音板と柱・輪": d(BA[0] + BA[1], ST), "塔1の音板と塔2の音板": d(BA[0], BA[1]), "2つのかご": round(1000 * (.6 - 2 * .293), 1)}
def machine(t, D):
    b = B(); b.m[0] = [.030, .033, .038, .25, 0, 0, 0, 0]; s = S; o = V3(.03, .70, 0)
    X = lambda p: (np.array(p, float) - o) * s
    rod = lambda a, c, r, m: b.rod(X(a), X(c), r * s, m); cyl = lambda a, c, r, m, rr=.002: b.cyl(X(a), X(c), r * s, m, rr=rr * s); ball = lambda p, r, m: b.ball(X(p), r * s, m); ring = lambda p, n, R, r, m: b.ring(X(p), n, R * s, r * s, m); box = lambda p, h, m, u=(1, 0, 0), v=(0, 1, 0), r=.002, em=0: b.box(X(p), tuple(q * s for q in h), m, em, u=tuple(u), v=tuple(v), r=r * s)
    cyl(V3(-.05, -.05, 0), V3(-.05, -.025, 0), 1.75, DRK, .01); b.end(); box(V3(-.05, -.012, 0), (1.32, .012, .52), ALU, r=.006); b.end()
    cam = percam(t); E = V3(math.sin(cam[0]) * math.cos(cam[1]), 0, math.cos(cam[0]) * math.cos(cam[1]))
    # レール
    def rail(f, u0, u1, n):
        q = [f(u0 + (u1 - u0) * i / n)[:2] for i in range(n + 1)]
        for dr, dy, r in ((-.0035, -.0165, .0025), (.0125, -.0105, .0025)):
            for i in range(n): rod(q[i][0] + q[i][1] * dr + Y * dy, q[i + 1][0] + q[i + 1][1] * dr + Y * dy, r, STE); (i % 9 == 8) and b.end()
            b.end()
    rail(path, -4.5, 63.5, 306); rail(path, 63.5, 127.5, 288); rail(path3, -.5, 31.5, 144)
    for i in range(20): p, q = ret(i / 20), ret((i + 1) / 20); d = np.cross(q - p, Y); d /= np.linalg.norm(d); rod(p + d * .009 - Y * .013, q + d * .009 - Y * .013, .0025, STE); rod(p - d * .009 - Y * .013, q - d * .009 - Y * .013, .0025, STE)
    b.end(); q = path3(31.5)[0]
    for z in (-.009, .009): rod(q + V3(0, -.013, z), V3(HX + .02, .087, .05 + z), .0025, STE); rod(V3(HX, .587, .05 + z), path3(-.5)[0] + V3(0, -.013, z), .0025, STE)
    p = [feed(i / 6) for i in range(7)]
    for i in range(6):
        for z in (-.009, .009): d = np.cross(p[i + 1] - p[i], Y); d /= np.linalg.norm(d); rod(p[i] + d * z - Y * .013, p[i + 1] + d * z - Y * .013, .0025, STE)
    b.end()
    # 打点：レバー、槌、音板、柱
    cyc = int(t // 32) % 4
    for ph in range(4):
        for k in range(32):
            u = ph * 32 + k; p, n, a = path(u - P.LAT); m = P.PH[ph][k]; L = P.barlen(m, P.H12 if ph < 2 else P.H34); c = C1 if ph < 2 else C2; tg = V3(-math.sin(a), 0, math.cos(a)); on = P.voice_on(ph, cyc, k); e = (t % 32 - k) % 32; g = math.exp(-e * 2.2) if on else 0
            box(c + V3(0, p[1] - .012 + .0016 * g * math.cos(40 * e), 0) + n * .372, (L / 2, (P.H12 if ph < 2 else P.H34) / 2, .0125), BRS if ph < 2 else ALU, u=tg, v=(0, 1, 0), r=.001, em=.35 * g)
            h = .016 * (1 - math.exp(-((e if e < 16 else e - 32) / .10) ** 2)) if on else .016; hb = c + V3(0, p[1] - .0195 - h, 0) + n * .372; rod(hb, c + V3(0, p[1] - .026, 0) + n * .328, .0018, STE); ball(hb, .0055, FELT)
            box(p + n * .017 - Y * .013, (.007, .0015, .006), BRS, u=n, r=.001)
            if k % 4 == 3: b.end()
        b.end()
    for i in range(16):
        u = 2 * i; p, n, a = path3(u - P.LAT); c = i // 2; tg = V3(-math.sin(a), 0, math.cos(a)); e = (t % 32 - u) % 32; g = math.exp(-e * 1.4)
        for q, m in enumerate(P.HARM[c][i % 2]): L = P.barlen(m, .003); box(C3 + V3(0, p[1] - .012 + .0016 * g * math.cos(36 * e), 0) + n * (.262 + .028 * q), (L / 2, .0015, .0120), ALU, u=tg, r=.001, em=.30 * g)
        h = .016 * (1 - math.exp(-(min(e, 32 - e) / .1) ** 2)); [rod(C3 + V3(0, p[1] - .026, 0) + n * .245, C3 + V3(0, p[1] - .0195 - h, 0) + n * q, .0018, STE) or ball(C3 + V3(0, p[1] - .0195 - h, 0) + n * q, .0055, FELT) for q in (.262, .290)]; (i % 4 == 3) and b.end()
    for kind, *g in static():
        if kind == "rod": rod(g[0], g[1], g[2], DRK if g[2] < .006 else ALU)
        else: q = [g[0] + V3(g[1] * math.cos(x), 0, g[1] * math.sin(x)) for x in np.linspace(g[2], g[3], 25)]; [rod(u, v, .005, ALU) for u, v in zip(q, q[1:])]
        b.end()
    # 案内棒のかご（1周8秒）
    for c, y0, y1, R, sg, a0 in ((C1, .70, 1.37, .288, 1, W * (t - 63.5)), (C2, .14, .755, .288, -1, math.pi - W * (t - 63.5)), (C3, .20, .56, .208, 1, W * (t + .5) + math.pi)):
        a0 = a0 + sg * 14.7 / (R * 1000 + 12)
        rod(c + Y * .05, c + Y * (y1 + .02), .009, STE)
        for y in (y0, y1):
            ring(c + Y * y, (0, 1, 0), R - .012, .004, BRS)
            for i in range(4): a = a0 + TAU * i / 4; rod(c + Y * y, c + V3((R - .012) * math.cos(a), y, (R - .012) * math.sin(a)), .004, BRS)
        for i in range(4): a = a0 + TAU * i / 4; q = c + V3(R * math.cos(a), 0, R * math.sin(a)); rod(q + Y * y0, q + Y * y1, .005, BRS)
        b.end()
        cyl(c + Y * .085, c + Y * .097, .050, BRS)      # かさ歯車（縦軸の側）
        for i in range(20): a = sg * W * t + TAU * i / 20; box(c + V3(.052 * math.cos(a), .091, .052 * math.sin(a)), (.006, .006, .004), BRS, u=(math.cos(a), 0, math.sin(a)), r=.001)
        b.end(); cyl(c + V3(.052 * sg, .038, 0), c + V3(.064 * sg, .038, 0), .048, BRS)
        for i in range(20): a = W * t + TAU * i / 20; box(c + V3(.058 * sg, .038 + .050 * math.sin(a), .050 * math.cos(a)), (.006, .006, .004), BRS, u=(0, math.sin(a), math.cos(a)), v=(1, 0, 0), r=.001)
        b.end()
    # 主軸とモーター
    rod(V3(-1.24, .038, 0), V3(1.12, .038, 0), .010, STE); cyl(V3(1.10, .055, 0), V3(1.25, .055, 0), .052, DRK, .006); box(V3(1.09, .050, 0), (.022, .046, .046), ALU, r=.004); b.end()
    # 低音：4対1で減速したカム軸（1周32秒）と長い板
    ax = V3(0, .30, -.16); rod(ax + V3(-.33, 0, 0), ax + V3(.33, 0, 0), .009, STE); cyl(V3(-.300, .038, 0), V3(-.288, .038, 0), .034, BRS); cyl(ax + V3(-.300, 0, 0), ax + V3(-.288, 0, 0), .136, BRS)
    for i in range(48): a = -W / 4 * t + TAU * i / 48; box(ax + V3(-.294, .138 * math.sin(a), .138 * math.cos(a)), (.0045, .005, .006), BRS, u=(0, math.sin(a), math.cos(a)), v=(1, 0, 0), r=.001)
    b.end(); rod(V3(-.294, .038, 0), ax + V3(-.294, 0, 0), .004, RUB)
    ms = [50, 47, 45, 43, 42, 38]; xs = [-.235, -.165, -.095, .095, .165, .235]
    for x, m in zip(xs, ms):
        L = P.barlen(m, P.HB); tt = [4 * i for i in range(8) if P.BASS[i] == m]; e = min((t - q) % 32 for q in tt); nx = min((q - t) % 32 for q in tt); g = math.exp(-e * .9)
        cyl(ax + V3(x - .008, 0, 0), ax + V3(x + .008, 0, 0), .055, ALU)
        for q in tt: a = TAU * (t - q) / 32; box(ax + V3(x, .058 * math.cos(a), -.058 * math.sin(a)), (.007, .012, .016), ALU, v=(0, math.cos(a), -math.sin(a)), r=.003)
        box(V3(x, .50, 0), (.026, .003, L / 2), BRS, r=.002, em=.30 * g)
        lift = .02 * max(0, 1 - nx / 3) if nx > .035 else 0; hp = V3(x, .487 - .05 + .05 * math.exp(-(min(e, 32 - e) / .08) ** 2) - lift * .5, -.05); rod(V3(x, .40, -.16), hp, .004, STE); ball(hp, .013, FELT); b.end()
    for z in (-.20, .20): box(V3(0, .478, z), (.28, .006, .006), DRK)
    for x in (-.31, .31):
        for z in (-.20, .20): rod(V3(x, 0, z), V3(x, .478, z), .006, ALU)
    b.end()
    # 切りかえ筒（1周128秒）
    pr = V3(0, .16, -.36); rod(pr + V3(-.33, 0, 0), pr + V3(.33, 0, 0), .008, STE); cyl(pr + V3(-.2, 0, 0), pr + V3(.2, 0, 0), .060, BRS)
    for i in range(8):
        for q in range(4):
            a = TAU * (q / 4 - t / 128); box(pr + V3(-.175 + .05 * i, .061 * math.cos(a), .061 * math.sin(a)), (.008, .004, .030 if (i * 7 + q * 3) % 4 else .012), STE, v=(0, math.cos(a), math.sin(a)), r=.001)
    cyl(pr + V3(-.300, 0, 0), pr + V3(-.288, 0, 0), .110, BRS); b.end()
    # コンベア
    def conv(x, z, top, sh):
        r = .15 * 2 / TAU
        for y in (.06, top + .01):
            cyl(V3(x, y, z - .012), V3(x, y, z + .012), r - .004, DRK); 
        for dx in (-r, r): box(V3(x + dx, (.06 + top + .01) / 2, z), (.0025, (top - .05) / 2, .013), RUB, r=.001)
        b.end(); n = int(round((top - .05) * 1 / .15)) + 1
        for i in range(n):
            y = .1 + ((t * P.VCH + sh) % .15) + .15 * i
            if y < top + .01: box(V3(x + r + .014, y - .018, z), (.016, .003, .014), BRS, r=.001); 
        b.end()
    conv(CX - .15 * 2 / TAU - .014, CZ, P.YTOP, (-(P.TMAIN - 4.5 - P.RAMP - P.FEED - P.LIFT) * P.VCH) % .15); conv(HX - .15 * 2 / TAU - .014, .05, .60, (-(P.THARM - 2.5 - .5 / P.VCH) * P.VCH) % .15)
    rod(V3(CX - .062, .06, 0), V3(CX - .062, .06, CZ), .006, STE)
    # 球
    for j in range(P.NMAIN): ball(main_pos((t - 32 * j) % P.TMAIN), P.RB, BALL)
    for j in range(P.NHARM): ball(harm_pos((t - 32 * j) % P.THARM), P.RB, BALL)
    b.end(); return b
VIEW = {"all": (-24, 13, 34, (.0, .0, 0)), "front": (0, 6, 34, (0, 0, 0)), "top": (0, 78, 34, (0, 0, 0)), "t1": (18, 10, 9.5, (-.1, 1.15, 0)), "hit": (8, 12, 4.2, (.35, 1.25, 1.2)), "bass": (-20, 14, 14, (0, -1.7, 0)), "gear": (24, 16, 12, (1.6, -2.2, 0))}; CUR = "all"
def percam(t): az, el, D, X = VIEW[CUR]; return math.radians(az), math.radians(el), D, V3(*X)
M.machine = machine; M.camera = percam; M.TT = 128.0; M.NF = 128 * 60; M.SLOW = 1
def shot(t, w, h, v="all"): global CUR; CUR = v; az, el, D, X = percam(t); col, dep = M.base(t, az, el, D, X, w, h, False)[:2]; O.camt = lambda fi: percam(0); im = O.post(0, col, np.full_like(dep, 4.0), w, h); return im
def proj(p, v, w, h):      # 図の引き出し線用：実寸の点 → 画面
    az, el, D, X = VIEW[v]; az, el = math.radians(az), math.radians(el); q = (np.array(p, float) - V3(.03, .70, 0)) * S - V3(*X); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); F = -Fd; R = np.cross(F, Y); R /= np.linalg.norm(R); U = np.cross(R, F); q = q - Fd * D; f = 3.2 * w; z = q @ F; return w / 2 + f * (q @ R) / z, h / 2 - f * (q @ U) / z
if __name__ == "__main__":
    if sys.argv[1] == 'clear': print(json.dumps(clear(), ensure_ascii=False)); sys.exit()
    import time; out = sys.argv[1]; os.makedirs(out, exist_ok=True); w = int(os.environ.get("PW", "960")); h = w * 9 // 16
    for a in sys.argv[2:]:
        v, t = a.split("@"); t0 = time.time(); im = shot(float(t), w, h, v); cv2.imwrite(f"{out}/{v}_{t}.png", im[..., ::-1]); print(v, t, round(time.time() - t0, 1), "秒 部品", len(machine(float(t), 10).p))
