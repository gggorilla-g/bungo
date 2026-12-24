# kineticcanon.py — KINETIC CANON：運動が音楽に変わる立体装置（12/24 持ち主の制作指示書）。1080x1920・60コマ・30秒ループ
#   運動の計算は kinetic_phys.py、描画は kinetic.c。音は全部、部品がふれた・着地した・端に着いた時刻から作る（伴奏は無し）
#     円A＝低音／X・Yの往復の端＝アルペジオ（1つの円の cos と sin なので、4分の1周期ずつずれて等間隔に並ぶ）／振り子の両端＝主旋律／はねる玉＝高い音
#     和音は玉1が羽根車を押すたびに1つ進む（3.75秒ごと、8つで30秒）
#   python3 tools/kineticcanon.py stills t,t|audio|part a b out
import os, sys, math, ctypes, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import kinetic_phys as P
from kinetic_phys import *
W, H, FPS, SR = 1080, 1920, 60, 48000; BD = "build_kinetic"; os.makedirs(BD, exist_ok=True); PN = 22
WAL, BRS, COP, IVO, BLK, ROSE = (.20, .105, .055, .35, 0), (.80, .55, .25, .72, 1), (.80, .40, .24, .7, 1), (.60, .54, .43, .4, 0), (.05, .045, .04, .5, 0), (.34, .15, .085, .5, 0)
CA, CX_, CY_, CB, CZ, CP1, CP2, C1, C2 = [(*c, .8, 0) for c in ((.72, .15, .07), (.80, .42, .08), (.78, .60, .22), (.05, .30, .36), (.18, .48, .50), (.46, .43, .38), (.10, .17, .40), (.90, .50, .06), (.30, .50, .20))]
CHC = [(.72, .15, .07), (.80, .42, .08), (.78, .62, .20), (.30, .50, .20), (.05, .38, .40), (.10, .20, .48), (.30, .16, .42), (.60, .18, .32)]
class B:   # 部品を組ごとにためる
    def __init__(s): s.p, s.g, s.m, s.mi = [], [0], [], {}; s.mat((.17, .135, .108, .12, 0))
    def mat(s, c, em=0):
        k = (*c, round(em, 3))
        if k not in s.mi: s.mi[k] = len(s.m); s.m.append([c[0], c[1], c[2], c[3], c[4], em, 0, 0])
        return s.mi[k]
    def add(s, t, c, em, *v): q = [t, s.mat(c, em), 0]; [q.extend(np.ravel(a)) for a in v]; s.p.append(q + [0] * (PN - len(q)))
    def ball(s, p, r, c, em=0): s.add(0, c, em, p, r)
    def rod(s, a, b, r, c, em=0): s.add(1, c, em, a, b, r)
    def box(s, p, h, c, em=0, u=(1, 0, 0), v=(0, 1, 0), r=.004): s.add(2, c, em, p, h, u, v, min(r, min(h) * .9))
    def cyl(s, a, b, r, c, em=0, rr=.004): s.add(3, c, em, a, b, r, rr)
    def ring(s, p, n, R, r, c, em=0): s.add(4, c, em, p, n, R, r)
    def cone(s, p, n, u, L, r0, r1, z, dep, c): s.add(5, c, 0, p, n, u, L, r0, r1, z, dep)
    def end(s): 
        if len(s.p) > s.g[-1]: s.g.append(len(s.p))
per = lambda t, T, o=0: (t - o + 1e-7) % T
em_ = lambda e, k=.16, a=.55: a * math.exp(-e / k) if e < 1.2 else 0
BY = .022   # おもりは玉より少し高い（台の上をこすらない）
def rails(b, path, col=BRS, n=9, w=.029, c0=0, c1=0):
    ss = np.unique(np.concatenate([np.linspace(c0, path.S - c1, n), path.s[(path.s > c0 + .001) & (path.s < path.S - c1 - .001)]])); Q = [path.at(s) for s in ss]
    for i in range(len(Q) - 1):
        a, c = Q[i], Q[i + 1]; 
        def side(j): d = Q[min(j + 1, len(Q) - 1)] - Q[max(j - 1, 0)]; d = np.array([-d[2], 0, d[0]]); return d / np.linalg.norm(d) * w
        for s in (1, -1): b.rod(a + s * side(i) - (0, .045, 0), c + s * side(i + 1) - (0, .045, 0), .0055, col)
    return Q
@functools.lru_cache(None)
def static():
    b = B(); f = lambda *a: np.array(a, float)
    # 台座と柱
    for q, c0, c1 in ((R1, .085, .065), (R2, .085, .065), (RB1, 0, .075), (CH2, 0, .06)): rails(b, q, c0=c0, c1=c1); b.end()
    for j in range(3): b.box((XC, Y0 + UP * j - r - .009, ZF - .016), (.018, .008, .016), BRS); b.rod((XC, Y0 + UP * j - r - .012, ZF - .03), (XC + .02, Y0 + UP * j - r - .012, .255), .006, BLK)
    b.rod((XC + .02, 0, .25), (XC + .02, Y0 + 2 * UP, .25), .010, WAL); b.end()
    b.rod((XL1 + .004, YL1 - r - .014, ZF - .03), (XL1 + .004, YL1 - r - .014, .13), .006, BLK); b.rod((XL1 + .004, 0, .13), (XL1 + .004, YL1 - r - .01, .13), .009, WAL)
    b.rod((XB - .03, YL2 - r - .014, ZL2), (XB - .2, YL2 - r - .014, ZL2), .006, BLK); b.rod((XB - .2, 0, ZL2), (XB - .2, YL2 - r - .01, ZL2), .009, WAL); b.end()
    b.box((XW + .010, RB1.y0 + .28, ZF), (.009, .31, .085), WAL); b.rod((XW + .012, 0, ZF - .07), (XW + .012, RB1.y0, ZF - .07), .008, WAL); b.end()
    for x in (XW - .18, .15, -.45): y = RB1.y1 + (x - XC) * RB1.tan - .05; b.rod((x, 0, ZF - .06), (x, y, ZF - .028), .006, WAL)
    b.end(); b.rod((.9, 0, .62), (.4, 0, .62), .001, WAL); b.end()
    # 円A の軸・モーター・軸受け
    zb = ZBw; b.cyl((XA, YA, .10), (XA, YA, zb + .13), .014, BRS); b.cyl((XA, YA, -.34), (XA, YA, -.60), .085, WAL, rr=.02); b.cyl((XA, YA, -.335), (XA, YA, -.325), .06, BRS); b.box((XA, YA / 2 - .03, -.47), (.030, YA / 2 - .04, .055), WAL); b.box((XA, .012, -.47), (.16, .012, .18), WAL); b.end()
    b.cyl((XA - .09, YA, zb), (-1.13, YA, zb), .014, BRS); b.box((-.80, YA, zb), (.022, .035, .030), WAL); b.rod((-.80, 0, zb), (-.80, YA, zb), .013, WAL); b.box((XA, YA, zb + .20), (.030, .035, .022), WAL); b.rod((XA, 0, zb + .20), (XA, YA, zb + .20), .013, WAL); b.end()
    # 往復の案内棒
    for s in (1, -1): b.rod((XA - .43, YA + s * .42, .24), (XA + .43, YA + s * .42, .24), .008, BLK); b.rod((XA + .43 * s, YA - .42, .20), (XA + .43 * s, YA + .42, .20), .008, BLK); [b.rod((XA + .43 * s, YA + e * .42, .24), (XA + .43 * s, YA + e * .42, .20), .008, BLK) for e in (1, -1)]
    b.rod((XA + .43, YA + .42, .24), (XA + .47, YA + .42, .02), .007, BLK); b.rod((XA + .43, YA - .42, .24), (XA + .47, YA - .42, .02), .007, BLK); b.rod((XA + .47, YA - .42, .02), (XA + .47, YA + .42, .02), .008, BLK)
    for s in (1, -1): b.rod((XA + .43 * s, YA - .42, .24), (XA + .43 * s, YA - .42, .05), .007, BLK); b.rod((XA + .43 * s, 0, .05), (XA + .43 * s, YA - .42, .05), .010, WAL)
    b.end()
    for s in (1, -1): b.rod((XB, YA + s * .50, zb - .50), (XB, YA + s * .50, zb + .50), .008, BLK); b.rod((XB + .042, YA - .50, zb + .50 * s), (XB + .042, YA + .50, zb + .50 * s), .008, BLK); [b.rod((XB, YA + e * .50, zb + .50 * s), (XB + .042, YA + e * .50, zb + .50 * s), .008, BLK) for e in (1, -1)]; b.rod((XB, 0, zb + .50 * s), (XB, YA - .5, zb + .50 * s), .010, WAL)
    b.end()
    # 振り子の支柱
    y1 = PV1[1] + BY; b.rod((XP, 0, -.12), (XP, y1, -.12), .013, WAL); b.rod((XP, y1, -.12), (XP, y1, ZF + .03), .010, BRS); b.end()
    y2 = PV2[1] + BY; b.rod((XB - .3, 0, ZP2), (XB - .3, y2, ZP2), .013, WAL); b.rod((XB - .3, y2, ZP2), (XB + .03, y2, ZP2), .010, BRS); b.end()
    b.rod((XWH, 0, .22), (XWH, YWH, .22), .011, WAL); b.rod((XWH, YWH, .22), (XWH, YWH, ZF + .03), .010, BRS); b.end()
    for k, (_, x, y, _) in enumerate(S1): X = XL1 + x; b.rod((X, 0, ZF - .20), (X, YL1 + y - r - .03, ZF - .20), .007, WAL); b.rod((X, YL1 + y - r - .03, ZF - .20), (X, YL1 + y - r - .024, ZF), .006, BLK)
    b.end()
    for k, (_, z, y, _) in enumerate(S2): b.rod((XB - .17, 0, ZL2 + z), (XB - .17, YL2 + y - r - .03, ZL2 + z), .006, WAL); b.rod((XB - .17, YL2 + y - r - .03, ZL2 + z), (XB, YL2 + y - r - .022, ZL2 + z), .005, BLK)
    b.end(); return b
def scene(t):
    s0 = static(); b = B(); b.p, b.g, b.m, b.mi = list(s0.p), list(s0.g), [list(m) for m in s0.m], dict(s0.mi)
    a = WA * t; px, py = XA + RA * math.cos(a), YA + RA * math.sin(a)
    b.ring((XA, YA, .12), (0, 0, 1), .355, .013, BRS); b.cyl((XA, YA, .09), (XA, YA, .155), .045, BRS)
    for k in range(3): q = a + k * math.pi / 3; b.rod((XA - .35 * math.cos(q), YA - .35 * math.sin(q), .12), (XA + .35 * math.cos(q), YA + .35 * math.sin(q), .12), .008, BRS)
    b.cyl((px, py, -.01), (px, py, .30), .012, COP); b.ball((px, py, .325), .055, CA, .10 + em_(per(t, TA), a=.6)); b.end()
    # X往復
    for s in (1, -1): b.box((px + s * .030, YA, .24), (.008, .43, .010), IVO); b.box((px, YA + s * .42, .24), (.040, .018, .018), IVO)
    tip = XP + c1 + RA * math.cos(a) - .029; b.rod((px + .035, YA, .24), (tip, YA, .24), .010, IVO); b.rod((tip, YA, .24), (tip, YA, ZF), .010, IVO); b.ball((tip, YA, ZF), .020, IVO); b.ball((px, YA - .47, .24), .032, CX_); b.rod((px, YA - .43, .24), (px, YA - .47, .24), .008, BLK); b.end()
    for s, o in ((1, 0), (-1, TA / 2)): b.box((XA + s * (RA + .042), YA - .47, .24), (.009, .055, .045), BRS, em_(per(t, TA, o)))
    b.end()
    # Y往復と昇降機
    for s in (1, -1): b.box((XA, py + s * .030, .02), (.42, .008, .010), IVO)
    b.box((XA + .42, py, .02), (.012, .038, .012), IVO); b.box((XA - .42, py, .02), (.012, .038, .012), IVO); b.rod((XA + .42, py, .02), (XA + .47, py, .02), .010, IVO); b.ball((XA + .47, py, .02), .032, CY_)
    b.rod((XA - .43, py, .02), (-1.04, py, .02), .012, IVO); b.rod((-1.04, py, .02), (-1.04, py, .48), .012, IVO); ms = Y0 + RA * (1 + math.sin(a)); b.rod((-1.04, py, .48), (-1.04, ms - .07, .48), .011, IVO); b.end()
    for j in range(3): b.box((XC, ms + UP * j - r - .009, ZM + .010), (.032, .008, .030), IVO); b.rod((XC, ms + UP * j - r - .013, ZM + .03), (-1.04, ms + UP * j - r - .013, .48), .008, IVO)
    b.end()
    for s, o in ((1, TA / 4), (-1, TA * .75)): b.box((XA + .47, YA + s * (RA + .042), .02), (.055, .009, .045), BRS, em_(per(t, TA, o)))
    b.end()
    # 傘歯車（18:24＝回転 16:12）
    b.cone((XA, YA, ZBw + .12), (0, 0, -1), (-math.cos(a), -math.sin(a), 0), .05, .09, .0525, 18, .013, BRS); q = WB * t + math.pi / 24; b.cone((XA - .09, YA, ZBw), (1, 0, 0), (0, -math.sin(q), math.cos(q)), .0375, .12, .07, 24, .013, COP); b.end()
    # 円B（x に垂直な面）と Z往復
    a2 = WB * t; pz, qy = ZBw + RBw * math.cos(a2), YA - RBw * math.sin(a2); xb = -1.13; b.ring((xb, YA, ZBw), (1, 0, 0), .435, .013, COP); b.cyl((xb + .03, YA, ZBw), (xb - .035, YA, ZBw), .045, COP)
    for k in range(3): q = a2 + k * math.pi / 3; b.rod((xb, YA + .43 * math.sin(q), ZBw - .43 * math.cos(q)), (xb, YA - .43 * math.sin(q), ZBw + .43 * math.cos(q)), .008, COP)
    b.cyl((xb, qy, pz), (-1.31, qy, pz), .012, BRS); b.ball((-1.335, qy, pz), .055, CB, .10 + em_(per(t, TB), a=.6)); b.end()
    for s in (1, -1): b.box((XB, YA, pz + s * .030), (.010, .51, .008), IVO); b.box((XB, YA + s * .50, pz), (.018, .018, .040), IVO)
    tz = ZP2 + c2 + RBw * math.cos(a2) - .029; b.rod((XB, YA, pz + .035), (XB, YA, tz), .010, IVO); b.ball((XB, YA, tz), .020, IVO); b.ball((XB, YA - .55, pz), .032, CZ); b.rod((XB, YA - .5, pz), (XB, YA - .55, pz), .008, BLK); b.end()
    for s, o in ((1, 0), (-1, TB / 2)): b.box((XB, YA - .55, ZBw + s * (RBw + .042)), (.045, .055, .009), COP, em_(per(t, TB, o)))
    b.end()
    # 振り子
    f1 = psi1(t); v1 = np.array([XP, PV1[1] + BY, ZF]); b1 = v1 + L1 * np.array([math.sin(f1), -math.cos(f1), 0]); b.rod(v1, b1, .009, BLK); b.ball(b1, rb, CP1, em_(per(t, TA / 2, TA / 4), a=.25)); b.cyl(v1 - (0, 0, .02), v1 + (0, 0, .02), .024, BRS)
    for s, o in ((1, TA / 4), (-1, TA * .75)): b.box(v1 + (s * (.30 * math.sin(A1) + .020), -.30 * math.cos(A1), 0), (.008, .050, .040), BRS, em_(per(t, TA, o)))
    b.end(); f2 = psi2(t); v2 = np.array([XB, PV2[1] + BY, ZP2]); b2 = v2 + L2 * np.array([0, -math.cos(f2), math.sin(f2)]); b.rod(v2, b2, .009, BLK); b.ball(b2, rb, CP2, em_(per(t, TB / 2, TB / 4), a=.25)); b.cyl(v2 - (.02, 0, 0), v2 + (.02, 0, 0), .024, COP)
    for s, o in ((1, TB / 4), (-1, TB * .75)): b.box(v2 + (0, -.35 * math.cos(A2), s * (.35 * math.sin(A2) + .020)), (.040, .050, .008), COP, em_(per(t, TB, o)))
    b.end()
    q1, q2 = latch(per(t, CHL)), latch(per(t, CYC2)); b.box((XL1 - .004, YL1 - r - .008 - q1, ZF), (.024, .007, .024), BRS); b.rod((XL1 - .004, YL1 - r - .014 - q1, ZF), (XL1 + .004, YL1 - r - .016, .13), .006, BLK); b.end(); b.box((XB, YL2 - r - .008 - q2, ZL2 - .004), (.024, .007, .024), BRS); b.rod((XB, YL2 - r - .014 - q2, ZL2 - .004), (XB - .2, YL2 - r - .016, ZL2), .006, BLK); b.end()
    # 音板（着地した板だけ少しへこんで光る）
    for k, (tk, x, y, _) in enumerate(S1): e = per(t, CHL, tk); b.box((XL1 + x, YL1 + y - r - .011 - .012 * math.exp(-e / .05) * math.sin(min(e, .3) * 60), ZF), (.054, .011, .165 - .015 * k), ROSE, em_(e, a=1.3))
    b.end()
    for k, (tk, z, y, _) in enumerate(S2): e = per(t, CYC2, tk); b.box((XB, YL2 + y - r - .010 - .008 * math.exp(-e / .05) * math.sin(min(e, .3) * 60), ZL2 + z), (.140 - .008 * k, .010, .044), BRS, em_(e, a=.8))
    b.end()
    # 羽根車（和音）
    w = wheel(t); c = np.array([XWH, YWH, ZF]); b.cyl(c - (0, 0, .025), c + (0, 0, .025), .030, BRS); b.ring(c, (0, 0, 1), .145, .006, BRS); cur = int(math.floor((t + 1e-6) / CHL)) % 8; e = per(t, CHL)
    for i in range(8): f = -math.pi / 4 * (w - i); d = np.array([math.sin(f), -math.cos(f), 0]); b.rod(c, c + d * RW, .008, BRS); on = i == cur; b.ball(c + d * .145, .030, (*CHC[i], .7, 0), (.45 + .8 * math.exp(-e / .3)) if on else 0)
    b.end()
    for i in range(3): b.ball(ball1(t + CHL * i), r, C1, .12)
    b.ball(ball2(t), r, C2, .12); b.end(); return b
# カメラ（時刻, 位置, 見る点, 画角の係数）。周期つきのなめらかな補間
KEY = [(0, (-.26, 2.34, .2), 6, 5, 2.45), (2.6, (-.24, 2.32, .2), 9, 5, 2.45), (5.8, (.10, 2.02, .3), 19, 6, 2.6), (9.4, (.80, 1.20, .32), 14, 9, 3.2), (13.4, (.52, 1.12, .25), 6, 10, 3.9), (18.4, (-.88, 1.62, -.75), -58, 11, 6.0), (21.2, (-.82, 1.60, -.70), -66, 13, 6.0), (24.4, (-.16, 1.72, -.25), -24, 15, 7.6), (28.1, (-.06, 1.76, -.15), -14, 13, 7.2)]   # 時刻, 見る点, 横の角°, 上の角°, 距離
FL = 2.2; OFF = 2.4   # 動画の頭は装置の時刻 2.4秒。全部が同時にそろう 30秒は、動画の 27.6秒（全体が見えているとき）
@functools.lru_cache(None)
def camtab():
    T = np.array([k[0] for k in KEY] + [30.0]); V = np.array([np.array([*k[1], k[2], k[3], math.log(k[4])]) for k in KEY]); V = np.vstack([V, V[:1]]); n = len(KEY); S = [(V[i] - V[i - 1]) / (T[i] - T[i - 1]) for i in range(1, n + 1)]; M = []
    for i in range(n + 1): a, c = S[(i - 1) % n], S[i % n]; M.append(np.where(a * c > 0, 2 * a * c / np.where(a + c == 0, 1, a + c), 0))   # 行きすぎない傾き
    out = []
    for f in range(1800): t = f / 60; i = min(n - 1, int(np.searchsorted(T, t, "right") - 1)); h = T[i + 1] - T[i]; u = (t - T[i]) / h; out.append((2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M[i + 1])
    o = np.array(out); k = np.exp(-(np.arange(-90, 91) / 20.) ** 2 / 2); k /= k.sum(); return np.stack([np.convolve(np.concatenate([o[-90:, j], o[:, j], o[:90, j]]), k, "valid") for j in range(6)], 1)
def camera(fi): q = camtab()[fi % 1800]; X = q[:3]; az, el, D = math.radians(q[3]), math.radians(q[4]), math.exp(q[5]); E = X + D * np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); F = X - E; F /= np.linalg.norm(F); R_ = np.cross(F, (0, 1, 0)); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); return E, R_, U, F, FL * W
@functools.lru_cache(None)
def lib():
    so = f"{BD}/k.so"; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kinetic.c")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", src, "-o", f"{so}.{os.getpid()}", "-lm"], check=True); os.replace(f"{so}.{os.getpid()}", so)
    return ctypes.CDLL(os.path.abspath(so))
fp = ctypes.POINTER(ctypes.c_float); ptr = lambda a: a.ctypes.data_as(fp); BG = np.array([.062, .050, .042], np.float32)
def frame(fi, W_=W, H_=H):
    t = (fi / FPS + OFF) % TT; b = scene(t); pr = np.array(b.p, np.float32); g = np.array(b.g, np.int32); mt = np.array(b.m, np.float32); E, X, Y, F, f = camera(fi); f *= W_ / W; cam = np.concatenate([E, X, Y, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); acc = np.zeros((H_, W_), np.float32)
    lib().render(ptr(col), ptr(dep), W_, H_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(mt), ptr(cam), ptr(BG))
    def line(Q, al, rgb, w=2.2):
        Q = np.asarray(Q, float) - E; z = Q @ F; q = np.stack([W_ / 2 + Q @ X / np.maximum(z, .1) * f, H_ / 2 - Q @ Y / np.maximum(z, .1) * f, np.where(z < .1, 0, np.linalg.norm(Q, axis=1)), np.broadcast_to(al, len(Q))], 1).astype(np.float32); c = np.array(rgb, np.float32); lib().strip(ptr(col), ptr(dep), ptr(acc), W_, H_, ptr(q), len(q), ctypes.c_float(w * W_ / W), ptr(c))
    # 投影線と波形（円の位置 → cos・sin → 時間をのばすと波）
    a, a2 = WA * t, WB * t; px, py = XA + RA * math.cos(a), YA + RA * math.sin(a); pz, qy = ZBw + RBw * math.cos(a2), YA - RBw * math.sin(a2); s = np.linspace(0, 3.4, 130); fd = np.clip(1 - s / 3.4, 0, 1) ** 1.3 * .75; ca, cb = (1.0, .62, .30), (.42, .80, .84)
    th = np.linspace(0, 2 * math.pi, 73); line(np.stack([XA + RA * np.cos(th), YA + RA * np.sin(th), 0 * th + .325], 1), .22, ca, 1.6); line(np.stack([0 * th - 1.335, YA + RBw * np.sin(th), ZBw + RBw * np.cos(th)], 1), .22, cb, 1.6)
    line([(px, py, .325), (px, YA + .52, .325)], .55, ca, 1.8); line(np.stack([XA + RA * np.cos(WA * (t - s)), YA + .52 + .24 * s, 0 * s + .325], 1), fd, ca, 3.0); line([(XA, YA + .52, .325), (XA, YA + .52 + .24 * 3.4, .325)], .16, ca, 1.4)
    line([(px, py, .325), (XA + .47, py, .325), (XA + .47, py, .05)], .45, (1.0, .84, .50), 1.8)
    line([(-1.335, qy, pz), (-1.335, YA + .60, pz)], .55, cb, 1.8); line(np.stack([0 * s - 1.335, YA + .60 + .24 * s, ZBw + RBw * np.cos(WB * (t - s))], 1), fd, cb, 3.0); line([(-1.335, YA + .60, ZBw), (-1.335, YA + .60 + .24 * 3.4, ZBw)], .16, cb, 1.4)
    for q in (b_ for b_ in [(lambda u, i=i: ball1(u + CHL * i), (1.0, .72, .28)) for i in range(3)] + [(ball2, (.62, .84, .46))]):   # 玉の軌跡（飛んでいるあいだ .8秒）
        uu = np.linspace(0, .8, 60); line([q[0](t - u + 30) for u in uu], (1 - uu / .8) ** 1.4 * .7, q[1], 3.0)
    v1 = np.array([XP, PV1[1] + BY, ZF + .001]); v2 = np.array([XB, PV2[1] + BY, ZP2]); an = np.linspace(-1, 1, 25); line([v1 + L1 * np.array([math.sin(A1 * k), -math.cos(A1 * k), 0]) for k in an], .3, (.9, .88, .82), 1.6); line([v2 + L2 * np.array([0, -math.cos(A2 * k), math.sin(A2 * k)]) for k in an], .3, (.6, .7, .95), 1.6)
    c = np.maximum(col, 0); c = c * (1 + c * .10) / (1 + c * .52) * 1.28; c = np.clip(c, 0, 1) ** (1 / 1.75); im = (c * 255).astype(np.uint8); m = np.clip((im.max(2).astype(np.float32) - 190) / 65, 0, 1); sm_ = cv2.resize((im * m[..., None]).astype(np.uint8), (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA); im = cv2.add(im, cv2.convertScaleAbs(cv2.resize(cv2.GaussianBlur(sm_, (0, 0), 6 * W_ / W), (W_, H_)), alpha=.22))
    if W_ == W: import enaccent as EA; from PIL import Image, ImageDraw; p = Image.fromarray(im); EA.draw(ImageDraw.Draw(p, "RGBA"), W, top="KINETIC CANON", bottom=None, jolt=None, ytop=150, ybot=1640); im = np.asarray(p)
    return im
# 音：部品がふれた・端に着いた・着地した時刻だけから作る
BASS = [38, 45, 47, 42, 43, 38, 43, 45]; FIF = [45, 52, 54, 49, 50, 45, 50, 52]
ARP = [(62, 66, 69, 74), (61, 64, 69, 73), (62, 66, 71, 74), (61, 66, 69, 73), (62, 67, 71, 74), (62, 66, 69, 74), (62, 67, 71, 74), (61, 64, 69, 73)]
MELO = [(78, 81, 78, 74), (76, 81, 76, 73), (74, 78, 74, 71), (73, 78, 73, 69), (71, 74, 79, 74), (69, 74, 78, 74), (71, 74, 79, 83), (73, 76, 81, 76)]
HI = [(86, 90, 93, 98), (85, 88, 93, 97), (86, 90, 95, 98), (85, 90, 93, 97), (86, 91, 95, 98), (86, 90, 93, 98), (86, 91, 95, 98), (85, 88, 93, 97)]
def events():
    e = []; c = lambda t: int((t + 1e-6) % TT // CHL)   # (時刻, 音の高さ, 音色 0ピアノ〜1ベル, 大きさ, 左右, 名前)
    for k in range(16): t = k * TA; e.append((t, (BASS if k % 2 == 0 else FIF)[c(t)], 0, .95 if k % 2 == 0 else .62, .46, "円A"))
    for k in range(12): t = k * TB; e.append((t, FIF[c(t)] + 12, .15, .26, .30, "円B"))
    for k in range(64): t = k * BT; e.append((t, ARP[c(t)][k % 4], .5, .34 if k % 2 == 0 else .28, .40 + .05 * (k % 4), "X" if k % 2 == 0 else "Y"))
    for k in range(24): t = k * TB / 2; e.append((t, ARP[c(t)][2], .35, .16, .24, "Z"))
    for k in range(32): t = TA / 4 + k * TA / 2; e.append((t, MELO[c(t)][k % 4], .28, .74, .58, "振り子1"))
    for k in range(24): t = TB / 4 + k * TB / 2; e.append((t, ARP[c(t)][1] + 12, .8, .17, .28, "振り子2"))
    for j in range(8):
        for i, q in enumerate(S1): t = (j * CHL + q[0]) % TT; e.append((t, HI[c(t)][(3, 2, 1, 2, 0)[i]], .9, .25, .72, "玉1"))
    for j in range(4):
        for i, q in enumerate(S2): t = (j * CYC2 + q[0]) % TT; e.append((t, HI[c(t)][3 - i % 4] - (12 if i > 3 else 0), 1.0, .15, .22, "玉2"))
    return sorted(e)
def audio(path):
    import gearcanon as G_
    n = int(TT * SR); y = np.zeros((n, 2)); dec = {"円A": 1.6, "円B": 1.2, "X": .5, "Y": .5, "Z": .6, "振り子1": 1.1, "振り子2": .8, "玉1": .45, "玉2": .35}; vc = functools.lru_cache(None)(lambda m, q, nm: (lambda x: x / np.abs(x).max() * np.exp(-np.arange(len(x)) / SR / dec[nm]))(G_.voice(m, q)))
    for t, m, q, g, pan, nm in events(): x = vc(m, q, nm) * g; i = (np.arange(len(x)) + int(round((t - OFF) * SR))) % n; np.add.at(y[:, 0], i, x * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * math.sin(pan * math.pi / 2))
    rg = np.random.default_rng(5); L = int(2.2 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .5)[:, None]; F = np.fft.rfft(y, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F * (1 / (1 + (fr / 3200) ** 2) * (fr > 180))[:, None], n, axis=0); y += wet * (.16 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    print(" ".join(s.split()), "音", len(events()), "つなぎ目", np.abs(y[0] - y[-1]).max())
def part(a, b, out):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".5")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2))
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif c == "check":   # 音の時刻に、その部品が本当に端・板・線にいるか
        w = {}
        for t, *_, nm in events():
            d = {"円A": abs(math.cos(WA * t) - 1), "円B": abs(math.cos(WB * t) - 1), "X": 1 - abs(math.cos(WA * t)), "Y": 1 - abs(math.sin(WA * t)), "Z": 1 - abs(math.cos(WB * t)), "振り子1": 1 - abs(psi1(t)) / A1, "振り子2": 1 - abs(psi2(t)) / A2}.get(nm)
            if nm == "玉1": d = min(abs(ball1(t + CHL * i)[1] - (YL1 + q[2])) + abs(ball1(t + CHL * i)[0] - XL1 - q[1]) for i in range(3) for q in S1)
            if nm == "玉2": d = min(abs(ball2(t)[1] - (YL2 + q[2])) + abs(ball2(t)[2] - ZL2 - q[1]) for q in S2)
            w[nm] = max(w.get(nm, 0), d)
        print("音の時刻での位置のずれ（最大）", {k: f"{v:.1e}" for k, v in w.items()}); a, b = np.array(scene(0.0).p, float), np.array(scene(30.0).p, float); print("0秒と30秒の部品の位置の差", np.abs(np.sort(a, 0) - np.sort(b, 0)).max())
