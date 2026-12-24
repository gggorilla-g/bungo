# theone2.py — THE ONE 作り直し（12/25「もっと視点変換、もっといろんなもの、動力は一つ」）。1080x1920・60コマ・48秒ループ
#   1本の軸（3秒で1回転）に、違うしくみが縦へ並ぶ。段の並びは PY ごとにくり返す、終わりのない塔
#   A 横から＝線の往復／上から＝星・三角・四角（内歯車の比 2,3,4）  F ばらばらの玉／一点から＝輪  D 1つの円⇄4つの円（ゼネバ）
#   S 波うつ空中ブランコ  E ねじの昇降機とうずのすべり台  C 1本ずつの上下／上から＝回るうず（正面カム）  B 波⇄円のらせん
#   python3 tools/theone2.py check|clear|stills t,t|audio|part a b out
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import microcosm as Q
from kineticcanon import B, COP, BLK, ptr
W, H, FPS, SR = 1080, 1920, 60, 48000; BD = "build_one2"; os.makedirs(BD, exist_ok=True); Q.BD = BD; FL = 3.2; BG = Q.BG; TT = 48.0; NF = int(TT * FPS); PR = 3.0
Q.IDX.update({7: ([(3, 0)], [12, 13, 14, 16]), 8: ([(3, 0)], [12, 13, 14, 15, 16, 17]), 9: ([(3, 0)], [12, 13, 14, 17])})
WAL = (.215, .112, .058, .45, 0); BRS = (.82, .54, .30, .74, 1); GOLD = (.87, .57, .34, .85, 1); VER, TEA, INK, SAF = [(*c, .82, 0) for c in ((.74, .11, .05), (.03, .31, .37), (.05, .07, .16), (.86, .33, .03))]; IVO = (.80, .73, .62, .55, 0)
per, em_, sm = Q.per, Q.em_, Q.sm; Y3 = np.array([0, 1., 0]); dirv = lambda a: np.array([math.sin(a), 0, math.cos(a)]); V3 = lambda *a: np.array(a, float); TAU = 2 * math.pi
psi = lambda t: TAU * t / PR          # 軸の角。ほかの動きは全部これから決まる
PY = 91.0; YA, YB0, YF, YD, YS, YE, YC = 0.0, 11.0, -12.0, -23.0, -33.0, -48.5, -60.0; RF_ = 13.0; SPN = math.pi      # 段の高さ、固定の輪の半径、背柱の向き（カメラの反対側）
def geneva9(b, t, p, n, u, L, r0, r1, z, dep, c, k=0): b.p.append(([t, b.mat(c, 0), 0, *p, *n, *u, L, r0, r1, z, dep, k] + [0] * 22)[:22])
def frame_ring(b, y, arms=()):   # 動かない骨組み：背柱からの梁1本と、軸受けから出る腕
    b.ring((0, y, 0), (0, 1, 0), .42, .13, WAL); b.end(); b.rod(dirv(SPN) * .5 + Y3 * y, dirv(SPN) * RF_ + Y3 * y, .085, WAL); b.end()
    for a, r in arms: b.rod(dirv(a) * .5 + Y3 * y, dirv(a) * r + Y3 * y, .075, WAL)
    b.end()
def chain(b, P_, r, c, em=0, ch=12): Q.tube(b, [np.asarray(q, float) for q in P_], r, c, em, ch)
# ---- A：内歯車の比 2,3,4。まわる玉が、線・三角・四角をなぞる
RA, DA_, RG = 1.8, 3.9, 1.95; AZS = [0, TAU / 3, 2 * TAU / 3]; AC_ = [VER, TEA, SAF]; ARM = [1, 3, 4]
def apt(n, j, i, th, rho=None):   # 比 n、腕 j、玉 i の位置（段の中心から。th＝腕の角）
    r = RA / n; R1 = RA - r; q = {2: r, 3: .5 * r, 4: .333 * r}[n] if rho is None else rho; h = th + (TAU * j / n if n > 2 else 0); f = -(n - 1) * th + (TAU * j / n if n > 2 else TAU * i / 6); 
    if n > 2: f = -(n - 1) * h
    return R1 * dirv(h) + q * dirv(f), h, f
def tierA(b, t, y0, lod):
    o = Y3 * y0; th0 = -psi(t); frame_ring(b, y0 - 1.5, [(a, DA_) for a in AZS]); b.cone(o - Y3 * 1.12, Y3, dirv(psi(t)), .24, RG, RG, 40, .20, GOLD); b.end()
    for s, n in enumerate((2, 3, 4)):
        C = o + dirv(AZS[s]) * DA_; th = th0 + AZS[s] * 1; K = AC_[s]; b.cone(C - Y3 * 1.12, Y3, dirv(-psi(t) + 2 * AZS[s] + math.pi + math.pi / 40), .24, RG, RG, 40, .20, BRS); b.cyl(C - Y3 * 1.55, C - Y3 * 1.3, .30, WAL); b.rod(C - Y3 * 1.3, C - Y3 * .32, .10, BLK); b.end()
        b.ring(C - Y3 * .02, (0, 1, 0), RA + .26, .13, WAL); b.end()
        for k in range(48): d = dirv(TAU * k / 48 + math.pi / 48); b.box(C + d * (RA + .055), (.042, .09, .075), BRS, u=tuple(dirv(TAU * k / 48 + math.pi / 48 + math.pi / 2)), v=(0, 1, 0), r=.012); (k % 8 == 7) and b.end()
        for k in range(3): d = dirv(AZS[s] + TAU * k / 3 + .5); b.rod(C + d * (RA + .28) - Y3 * 1.5, C + d * (RA + .28), .05, WAL)
        b.rod(C - Y3 * 1.5 - dirv(AZS[s] + math.pi / 2) * (RA + .3), C - Y3 * 1.5 + dirv(AZS[s] + math.pi / 2) * (RA + .3), .05, WAL); b.end()
        r = RA / n; ZP = 48 // n
        for j in range(ARM[s]):
            _, h, f = apt(n, j, 0, th); hh = th + TAU * j / n * (n > 2); c = C + (RA - r) * dirv(hh); b.rod(C - Y3 * .32, c - Y3 * .32, .07, BLK); b.rod(c - Y3 * .36, c + Y3 * .10, .05, BLK); b.cone(c - Y3 * .09, Y3, dirv(-(n - 1) * hh + math.pi / ZP * 0 + 0), .18, r - .015, r - .015, ZP, .10, GOLD)
            for i in range(6 if n == 2 else 1):
                q, _, _ = apt(n, j, i, th); P = C + q; e = per(t, {2: 1.5, 3: 1.0, 4: .75}[n], hitA(n, i)); b.rod(P + Y3 * .05, P + Y3 * .42, .035, BLK); b.ball(P + Y3 * .56, .17, K, em_(e, .10, .16))
            b.end()
        # 玉がなぞる道（動かない針金）
        if n == 2:
            for i in range(6): a = lineA(i); d = dirv(a); b.rod(C - d * RA + Y3 * .30, C + d * RA + Y3 * .30, .016, BRS)
            b.end(); chain(b, [C + dirv(TAU * k / 48) * RA + Y3 * .30 for k in range(49)], .022, WAL)
        else: chain(b, [C + apt(n, 0, 0, TAU * k / 72 + th - (th % TAU))[0] + Y3 * .30 for k in range(73)], .035, K)
def lineA(i):   # 比2：玉 i が往復する線の向き（端に来る腕の角も同じ）
    return TAU * i / 12
def hitA(n, i):   # 端（かど）に来る時刻
    s = {2: 0, 3: 1, 4: 2}[n]; f = lambda t: np.linalg.norm(apt(n, 0, i, -psi(t) + AZS[s])[0]); T_ = {2: 1.5, 3: 1.0, 4: .75}[n]; return _hit(n, i, T_)
@functools.lru_cache(None)
def _hit(n, i, T_): s = {2: 0, 3: 1, 4: 2}[n]; g = np.arange(0, T_, T_ / 3000); return float(g[np.argmax([np.linalg.norm(apt(n, 0, i, -psi(x) + AZS[s])[0]) for x in g])])
# ---- B：軸にじかに付いた棒のらせん
NB, HB_, RB, TW = 48, 9.0, 2.6, 24
def tierB(b, t, y0, lod):
    sphere(b, t, y0 + HB_ / 2); d0 = dirv(SPN); b.rod(d0 * (RB + .42) + Y3 * (y0 - .3), d0 * (RB + .42) + Y3 * (y0 + HB_ + .3), .05, WAL)
    for y, z in ((-.3, HB_ / 2 - 12.4), (HB_ + .3, HB_ / 2 + 12.4)):      # 天球儀の軸受けの筒（背柱で支える）が中まで通り、響き板の柱を持つ
        b.rod(d0 * (RB + .42) + Y3 * (y0 + y), d0 * .3 + Y3 * (y0 + y), .06, WAL); b.cyl(Y3 * (y0 + min(y, z)), Y3 * (y0 + max(y, z)), .28, WAL); b.end(); frame_ring(b, y0 + z); g_ = -.75 if z < 0 else .30; b.cyl(Y3 * (y0 + z + g_), Y3 * (y0 + z + g_ + .45), .62, GOLD, rr=.05); b.end()
    b.end()
    for i in range(NB):
        a = psi(t) - TAU * i / TW; y = y0 + HB_ * i / (NB - 1); u = dirv(a); e = per(t, PR / 2, tB(i)); b.rod(-u * RB + Y3 * y, u * RB + Y3 * y, .028, BRS); b.ball(u * RB + Y3 * y, .15, VER, em_(e, .10, .22)); b.ball(-u * RB + Y3 * y, .15, TEA, em_(e, .10, .22)); b.rod(d0 * (RB + .42) + Y3 * y, d0 * (RB + .20) + Y3 * y, .02, GOLD)
        if i % 6 == 5: b.end()
RO3 = [9.0, 10.1, 11.2]      # 天球儀：軸から減速された3つの大きな輪（48秒で 3, 2, 1 回転）
def sphere(b, t, yc):
    o = Y3 * yc
    for q, (R, n, K) in enumerate(zip(RO3, (3, 2, 1), (VER, TEA, SAF))):
        a = TAU * n * t / TT * (-1) ** q + q * TAU / 6; u = dirv(a); L_ = [o + u * R * math.sin(x) + Y3 * R * math.cos(x) for x in np.linspace(0, TAU, 97)]; chain(b, L_, .085, (GOLD, BRS, COP)[q], 0, 6)
        for x, rb in ((1.15 + .35 * q, .62 - .08 * q), (1.15 + .35 * q + math.pi + .5, .40)): b.ball(o + u * R * math.sin(x) + Y3 * R * math.cos(x), rb, K); b.end()
        for s in (1, -1): y = o + Y3 * R * s; b.cone(y - Y3 * .13, Y3, dirv(a), .26, .62 + .16 * q, .62 + .16 * q, 20 + 4 * q, .12, (GOLD, BRS, COP)[q])
        b.end()
tB = lambda i: ((SPN + TAU * i / TW) / TAU * PR) % (PR / 2)
# ---- F：ばらばらの玉。カメラが決まった一点に来た時だけ、輪にならぶ
TF = 9.0; NFI = 64
@functools.lru_cache(None)
def cloud():
    az, el, D, X = camera(TF); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); E = X + Fd * D; R_ = np.cross(-Fd, Y3); R_ /= np.linalg.norm(R_); U = np.cross(R_, -Fd); out = []
    for i in range(NFI):
        big = i < 40; n = 40 if big else 24; a = TAU * (i % 40 if big else i - 40) / n + .04; R = 2.75 if big else 1.70; q = X + (R_ * math.cos(a) + U * math.sin(a)) * R; lam = 1 + .24 * (2 * ((i * .6180339887 + .37) % 1) - 1); p = E + (q - E) * lam; an = math.atan2(p[0], p[2]) - psi(TF); out.append((an, math.hypot(p[0], p[2]), p[1], .135 * lam * (1 if big else .95), VER if big else TEA))
    return out
def tierF(b, t, dy, lod):
    e = per(t, PR)
    for i, (an, r, y, rb, c) in enumerate(cloud()):
        u = dirv(psi(t) + an); p = u * r + Y3 * (y + dy); b.rod(Y3 * (y + dy), p, .020, BRS); b.ball(p, rb, c, em_(e, .35, .22))
        if i % 8 == 7: b.end()
    b.cyl(Y3 * (YF + dy - 3.7), Y3 * (YF + dy + 3.7), .30, WAL); b.end()
# ---- D：ゼネバ。4つの円盤が順に90度ずつ。線は止まるたびに必ずつながる
DD = 3.0; AD = DD / math.sqrt(2); RW = AD - .06
def gen(t, k):   # 円盤 k の角（止まっている時は90度の倍数）
    x = (psi(t) - k * TAU / 4 + math.pi) / TAU; n = math.floor(x); be = (x - n) * TAU - math.pi; q = math.pi / 4; g = math.atan2(AD * math.sin(be), DD - AD * math.cos(be)) if abs(be) < q else math.copysign(q, be); return -(n * TAU / 4 + g + q)
def tierD(b, t, y0, lod):
    o = Y3 * y0; frame_ring(b, y0 - 1.0, [(k * TAU / 4, DD) for k in range(4)]); ps = psi(t); geneva9(b, 9, o + Y3 * .02, Y3, dirv(ps), .16, DD - 1.86, 2.02, 0, 0, GOLD, DD); b.rod(o - Y3 * .14, o - Y3 * .14 + dirv(ps) * AD, .085, BLK); b.rod(o - Y3 * .14 + dirv(ps) * AD, o + Y3 * .15 + dirv(ps) * AD, .075, SAF); b.cyl(o - Y3 * .3, o + Y3 * .02, .42, BLK); b.end()
    for k in range(4):
        a0 = k * TAU / 4; C = o + dirv(a0) * DD; g = gen(t, k); U = dirv(a0 + math.pi + g); e = per(t, PR, ((k * .25 + .125) * PR)); geneva9(b, 8, C, Y3, U, .14, RW, DD - AD - .02, 1.88, .095, WAL if k % 2 else WAL, DD); b.rod(C - Y3 * 1.0, C + Y3 * .1, .13, BLK); b.cyl(C + Y3 * .14, C + Y3 * .24, .20, GOLD); b.end()
        for s, K in ((0, VER), (math.pi, VER)):   # 円盤の上の弧（中心が円盤の外、半径 AD）
            cc = C + dirv(a0 + math.pi + g + s) * DD; bs = a0 + g + s; chain(b, [cc + dirv(bs + x) * AD + Y3 * .30 for x in np.linspace(-math.pi / 4, math.pi / 4, 13)], .085, K, em_(e, .16, .25)); 
            for x in (-.42, .42): q = cc + dirv(bs + x) * AD; b.rod(q + Y3 * .1, q + Y3 * .3, .03, BLK)
            b.end()
        # 外の弧（動かない）
        a1 = a0 + TAU / 8; cc = o + dirv(a1) * DD * math.sqrt(2); chain(b, [cc + dirv(a1 + x) * AD + Y3 * .30 for x in np.linspace(-3 * math.pi / 4, 3 * math.pi / 4, 37)], .085, VER); b.rod(cc + dirv(a1) * AD + Y3 * .30, cc + dirv(a1) * AD - Y3 * 1.0, .05, WAL); b.rod(cc + dirv(a1) * AD - Y3 * 1.0, o + dirv(a1) * .5 - Y3 * 1.0, .05, WAL); b.end()
# ---- S：かたむいた天井の空中ブランコ
NS, RS = 20, 3.0; TS = math.radians(13)
def tierS(b, t, y0, lod):
    n = V3(math.sin(TS) * .6, math.cos(TS), math.sin(TS) * .8); n /= np.linalg.norm(n); ax = np.cross(Y3, n); ax /= np.linalg.norm(ax); ay = np.cross(n, ax); o = Y3 * y0; b.cyl(o + n * .30, o + n * .62, .55, VER, rr=.10); b.ring(o + n * .1, n, RS * .55, .07, VER); b.end(); b.ring(o, n, RS + .25, .10, GOLD); b.end(); b.cyl(o - Y3 * .55, o + n * .2, .34, WAL); sw = math.radians(33)
    for i in range(NS):
        a = psi(t) + TAU * i / NS; h = ax * math.cos(-a) + ay * math.sin(-a); 
        u = dirv(a); h = u - n * (u @ n) ; h /= np.linalg.norm(h); p = o + h * RS - n * .1; dn = u * math.sin(sw) - Y3 * math.cos(sw); q = p + dn * 2.9; b.rod(o + n * .46 + h * .5, o + h * (RS + .2), .035, BRS); b.ball(o + h * (RS + .25) + n * .17, .085, IVO); b.rod(p, q, .014, BLK); b.ball(q, .20, (VER, TEA, IVO, SAF)[i % 4])
        if i % 5 == 4: b.end()
# ---- E：軸のねじが玉を持ち上げ、うずのすべり台を下りて、ねじの下へもどる
EH, RX, PIT, TUP, TDN = 9.0, .78, 1.5, 18.0, 15.0; NT_ = 3.0; AE = SPN; TG = [1.875 * k + .55 for k in range(8)]      # 高さ、ねじの半径、1回転で上がる高さ、上り下りの時間、下りの巻き数、ねじの出口の向き、音板の時刻
RAIL_ = np.linspace(0, 1, 1601)
def rpos(x):   # すべり台の道（x＝0上〜1下）：軸のそばから外へ広がり、下へ行くほど細いうず
    r = RX + (4.15 - RX) * sm(x / .10) * (1 - .0) if x < .10 else RX + .55 + (4.15 - RX - .55) * (1 - (x - .10) / .90) ** .85; r = r if x < .96 else RX + (r - RX) * (1 - sm((x - .96) / .04)); return r * dirv(AE + TAU * NT_ * x + 0) + Y3 * EH * (1 - x * 1.0)
@functools.lru_cache(None)
def rtab(): P = np.array([rpos(x) for x in RAIL_]); return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
def rail(tau): P, S = rtab(); f = lambda x: x - .5 * (1 - math.exp(-x / .5)); s = f(tau) / f(TDN) * S[-1]; return np.array([np.interp(s, S, P[:, k]) for k in range(3)])      # はじめ少し加速し、あとは一定（転がりの抵抗とつり合う）
AE2 = AE + TAU * NT_
def eball(k, t):   # 玉 k（11個、33秒で一周 → 3秒ごとに同じ並び）
    c = (t + k * PR) % (TUP + TDN + 0)
    if c < TDN: return rail(c)
    z = (c - TDN) / TUP; return RX * dirv(AE2) * 1 + Y3 * (EH * z) if 0 else (RX * dirv(AE2 + (AE + TAU * math.ceil(NT_) - AE2) * z) + Y3 * EH * z)
def tierE(b, t, y0, lod):
    o = Y3 * y0; b.cyl(o - Y3 * .45, o + Y3 * (EH + .3), .34, WAL); n = 36; m = int((EH + .9) / PIT * n); L_ = []
    sl = (AE + TAU * math.ceil(NT_) - AE2) / EH      # 案内のかたむき（1段上がる間に少し回る）
    for i in range(m + 1): y = -.35 + i * PIT / n; a = psi(t) + AE2 + sl * y - TAU * y / PIT * 1.0 - 0; L_.append(o + dirv(a + .0) * (RX - .10) + Y3 * (y - .22))
    chain(b, L_, .085, GOLD, 0, 8)
    for s in (.22, -.22): chain(b, [o + dirv(AE2 + sl * y + s) * (RX + .14) + Y3 * y for y in np.linspace(-.1, EH + .1, 13)], .030, BRS)
    P, S = rtab(); ii = np.linspace(0, 1600, 150).astype(int)
    for s in (1, -1):
        L_ = []
        for i in ii: d = P[min(i + 6, 1600)] - P[max(i - 6, 0)]; w = V3(d[2], 0, -d[0]); w /= np.linalg.norm(w); L_.append(o + P[i] + w * .12 * s - Y3 * .15)
        chain(b, L_, .036, BRS if s > 0 else COP, 0, 10)
    for k, tg in enumerate(TG):      # 音板
        p = rail(tg); d = rail(tg + .02) - rail(tg - .02); d /= np.linalg.norm(d); w = np.cross(d, Y3); w /= np.linalg.norm(w); e = per(t, PR, tg % PR); L = .62 - .035 * k; q = o + p + Y3 * (.18 + .05 * math.exp(-e / .3) * abs(math.sin(e * 24))); b.box(q, (L, .022, .085), SAF, em_(e, .22, .5), u=tuple(w), v=tuple(np.cross(w, d)), r=.012); b.rod(q + w * L * .9, q + w * L * .9 - Y3 * .42, .016, BLK); b.rod(q - w * L * .9, q - w * L * .9 - Y3 * .42, .016, BLK)
    b.end()
    for k in range(11): b.ball(o + eball(k, t), .155, VER if k % 2 == 0 else VER)
    b.end(); frame_ring(b, y0 + EH + .75); frame_ring(b, y0 - .9)
    for a in (SPN + .62, SPN - .62):      # すべり台を外から支える縦の柱
        d = dirv(a) * 4.75; b.rod(d + Y3 * (y0 - .9), d + Y3 * (y0 + EH + .75), .05, WAL); b.rod(d + Y3 * (y0 - .9), dirv(SPN) * 4.0 + Y3 * (y0 - .9), .05, WAL); b.rod(d + Y3 * (y0 + EH + .75), dirv(SPN) * 4.0 + Y3 * (y0 + EH + .75), .05, WAL)
        for m_ in range(5):
            x = ((a - AE) / TAU % 1 + m_) / NT_
            if .08 < x < .95: q = rpos(x) - Y3 * .16; b.rod(o + q, d + Y3 * (y0 + q[1]), .030, WAL)
        b.end()
# ---- C：正面カム（らせん3本のうね）が、立てた棒を1本ずつ持ち上げる
MC, KC, AC2, RC = 3, 1.15, .36, 4.9; RI = [1.05 + .53 * i for i in range(8)]; NI = [10, 16, 21, 27, 33, 39, 44, 50]
hC = lambda r, a, t: AC2 * math.cos(MC * (a - psi(t)) + KC * r)
def tierC(b, t, y0, lod):
    o = Y3 * y0; frame_ring(b, y0 + 1.75); b.cyl(o + Y3 * 2.02, o + Y3 * 2.10, RC + .35, IVO, rr=.03); b.end(); b.ring(o + Y3 * 2.06, (0, 1, 0), RC + .37, .07, GOLD); b.end(); geneva9(b, 7, o - Y3 * .5, Y3, dirv(psi(t)), .5, RC + .25, .45, MC, AC2, GOLD, KC); b.end(); b.cyl(o - Y3 * .75, o - Y3 * .5, RC + .1, WAL, rr=.05); b.end()
    for k in range(6): d = dirv(TAU * k / 6 + .3) * (RC + .37); b.rod(o + d + Y3 * 2.0, o + d - Y3 * 1.0, .05, WAL); b.rod(o + d - Y3 * 1.0, o + d * .08 - Y3 * 1.0, .05, WAL); b.end()
    for i, r in enumerate(RI):
        for j in range(NI[i]):
            a = TAU * j / NI[i] + i * .37; u = dirv(a) * r; h = hC(r, a, t); sl = math.hypot(MC * AC2 / r, KC * AC2); k = .5 + .5 * h / AC2; b.ball(o + u + Y3 * (h + .10), .070, BLK); b.rod(o + u + Y3 * (h + .1), o + u + Y3 * (h + 1.87), .024, BRS); b.ring(o + u + Y3 * 2.105, (0, 1, 0), .178, .012, (.50, .41, .30, .4, 0)); e = per(t, 1.0, (KC * r / MC + a) / TAU * PR); b.ball(o + u + Y3 * (h + 2.02), .162, VER, em_(e, .14, .14))
            if j % 8 == 7: b.end()
        b.end()
TIERS = [(YA, -1.6, .9, tierA), (YB0, -9., 18., tierB), (YF, -3.8, 3.8, None), (YD, -1.1, .6, tierD), (YS, -3.6, .8, tierS), (YE, -.5, 9.8, tierE), (YC, -.8, 2.8, tierC)]
def scene(t, yc=0., hh=40., cut=None):
    b = B(); b.m[0] = [*BG, 0, 0, 0, 0, 0]; lo, hi = yc - hh, yc + hh
    b.rod((0, lo - 30, 0), (0, hi + 30, 0), .17, BRS); b.end(); d = dirv(SPN) * RF_; b.rod(d + Y3 * (lo - 30), d + Y3 * (hi + 30), .13, WAL); b.end()
    for m in range(math.floor((lo + 0) / PY) - 1, math.ceil(hi / PY) + 2):
        for y, a, c, f in TIERS:
            Y = y + m * PY
            if Y + c < lo or Y + a > hi: continue
            if cut is not None and Y + a > cut: continue      # 上から見る時に手前をふさぐ、上の段
            if f is None: tierF(b, t, m * PY, 1)
            else: f(b, t, Y, 1)
            b.end()
    return b
# ---- カメラ：切れ目なし。時刻, 見る高さ, 距離, 上向き°, 横°, 中心からのずれ（カメラ側へ）
CK = [(0, .45, 9.0, 4, 0, 3.9), (1.5, .45, 9.4, 7, 5, 3.9), (3.4, .4, 21, 42, 16, 2.4), (5.0, .3, 32, 62, 22, .3), (6.0, -.3, 30, 52, 16, 0), (6.6, -2.7, 25, 24, 4, 0), (7.4, -9.0, 19, 16, -14, 0), (TF, YF, 17.5, 6, -30, 0), (10.4, YF - 1.2, 17, 11, -36, 0), (12.6, YD + .6, 24, 42, -28, 0), (15.6, YD + .2, 31, 62, -12, 0), (18.2, YD - .2, 27, 40, 8, 0), (19.3, YD - 3.2, 21, 13, 17, 0), (20.6, YS - 1.4, 16.5, 4, 26, 0), (22.6, YS - 3.2, 16, 9, 34, 0), (25.0, YE + 5.4, 21, 19, 40, 0), (28.0, YE + 4.0, 19, 13, 24, 0), (30.4, YC + 3.6, 13, 6, 6, .8), (32.2, YC + 2.2, 10.0, 9, -8, 2.8), (34.4, YC + 1.8, 24, 46, -20, .3), (36.8, YC + 1.6, 31, 63, -26, 0), (38.3, YC - .3, 46, 36, -22, 0), (39.6, YC - 7, 88, 13, -14, 0), (41.6, YB0 - PY + 6, 132, 7, 0, 0), (43.6, YB0 - PY + 5, 36, 7, 8, 0), (45.4, YB0 - PY + 1.5, 15.5, 3, 6, 0), (46.9, YA - PY + 1.6, 11.5, 4, 2, 2.8), (48, YA - PY + .45, 9.0, 4, 0, 3.9)]
def camera(t):
    t = t % TT; K = np.array(CK, float); T_ = K[:, 0]; V = K[:, 1:].copy(); V[:, 1] = np.log(V[:, 1]); n = len(K); per_ = np.array([-PY, 0, 0, 0, 0.]); S = np.diff(V, axis=0) / np.diff(T_)[:, None]; M_ = np.zeros_like(V)
    for i in range(n):      # なめらかな補間（行き過ぎない傾き、周期の端もつなぐ）
        a, c = S[(i - 1) % (n - 1)], S[i % (n - 1)]; ha, hc = np.diff(T_)[(i - 1) % (n - 1)], np.diff(T_)[i % (n - 1)]; w1, w2 = 2 * hc + ha, hc + 2 * ha; ok = a * c > 0; M_[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, c, 1)), 0)
    i = min(n - 2, max(0, int(np.searchsorted(T_, t, "right") - 1))); h = T_[i + 1] - T_[i]; u = (t - T_[i]) / h; v = (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M_[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M_[i + 1]
    az = math.radians(v[3]); return az, math.radians(v[2]), math.exp(v[1]), dirv(0) * v[4] + Y3 * v[0]
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS))
def setup(fi, W_, H_, cut=0):
    vt = (fi % NF) / FPS; az, el, D, X = camt(fi % NF); k = 4 / D; b = scene(vt, X[1], .30 * D / max(.5, math.cos(el)) + D * math.sin(el) * .35 + 5, X[1] + 1.5 if cut else None); Q.FL = FL; p = Q.place(b, -X * k, k, D); q = p[:, 0] == 7; p[q, 17] /= k; q = (p[:, 0] == 1); p[q, 9] = np.maximum(p[q, 9], .8 * 4 / (FL * W_)); g = np.array(b.g, np.int32)
    Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); E = Fd * 4; F = -Fd; R_ = np.cross(F, Y3); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); return vt, D, X, k, b, p, g, E, F, R_, U
def frame(fi, W_=W, H_=H):
    el = camt(fi % NF)[1]; wt = sm((el - math.radians(20)) / math.radians(24)); r = [(1 - wt if q == 0 else wt, *base(fi, W_, H_, q)) for q in (0, 1) if (1 - wt if q == 0 else wt) > .002]      # 上の段は、上から見る間だけ透ける
    col = sum(q[0] * q[1] for q in r).astype(np.float32); dep = max(r, key=lambda q: q[0])[2]; return post(fi, col, dep, W_, H_)
def base(fi, W_, H_, cut):
    vt, D, X, k, b, p, g, E, F, R_, U = setup(fi, W_, H_, cut); f = FL * W_; pr = p.astype(np.float32); mt = np.array(b.m, np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); lib.set_env(0, ctypes.c_float(8.), ctypes.c_float(26.)); lib.render(ptr(col), ptr(dep), W_, H_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(mt), ptr(cam), ptr(BG))
    yw = np.mgrid[0:H_, 0:W_].astype(np.float32); dl = F[None, None] + ((yw[1] + .5 - W_ / 2) / f)[..., None] * R_ - ((yw[0] + .5 - H_ / 2) / f)[..., None] * U; dl /= np.linalg.norm(dl, axis=-1, keepdims=True); hy = (E[1] + dl[..., 1] * np.minimum(dep, 60)) / k; wt = sm((math.asin(E[1] / 4) - math.radians(20)) / math.radians(25)); on, sc = 6 + .06 * D, 9 + .42 * D; fg = np.maximum(1 - np.exp(-np.maximum(np.abs(hy) - on, 0) / sc), wt * (1 - np.exp(-np.maximum(-hy - 3.0, 0) / 4.5)))[..., None]; col[:] = (col * (1 - fg) + np.array(BG) * fg).astype(np.float32); return col, dep
def post(fi, col, dep, W_, H_):
    lib = Q.lib_(); out = np.zeros_like(col); lib.dof(ptr(col), ptr(np.minimum(dep, 30).astype(np.float32)), ptr(out), W_, H_, ctypes.c_float(4.0), ctypes.c_float(9.0 * W_ / W), ctypes.c_float(20.0 * W_ / W)); c = np.maximum(out, 0)
    q = cv2.resize(np.minimum(c, 8), (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA); hi = np.maximum(q - 1.9, 0); bl = cv2.GaussianBlur(hi, (0, 0), 3 * W_ / W) * .5 + cv2.GaussianBlur(hi, (0, 0), 14 * W_ / W) * .35; c = c + cv2.resize(bl, (W_, H_)) * .30; xx = np.linspace(-1, 1, W_)[None, :, None]; yy = np.linspace(-1, 1, H_)[:, None, None]
    c = c * (1 - .20 * np.clip(xx ** 2 * .45 + yy ** 2 * .55, 0, 1)) * .82; c = np.clip(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0, 1) ** (1 / 2.2); gr = np.random.default_rng(fi % NF).normal(0, 1, (H_, W_, 1)).astype(np.float32); c = c + gr * .010 * (1 - .6 * c); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)

# 音：動きの時刻だけから鳴る。D A Bm F#m G D G A（3秒＝軸の1回転ごと）を2回
import gearcanon as G_
ROOT = [38, 45, 47, 42, 43, 38, 43, 45]; MIN = [0, 0, 1, 1, 0, 0, 0, 0]; TH1 = [78, 76, 74, 73, 71, 69, 71, 73]; TH2 = [74, 73, 71, 69, 67, 66, 67, 69]
tones = lambda c: [ROOT[c] % 12, (ROOT[c] + (3 if MIN[c] else 4)) % 12, (ROOT[c] + 7) % 12]; ladder = lambda c, lo, n: [m for m in range(lo, lo + 40) if m % 12 in tones(c)][:n]
def events():   # 時刻, 高さ, 声, 強さ, 左右, 段
    ev = []; c_ = lambda t: int(((t + 1e-4) % TT) // PR) % 8; ad = lambda t, *a: ev.append((t % TT, *a))
    for n in range(16):
        T = n * PR; c = n % 8
        ad(T, ROOT[c], 0, 1, .5, "L"); ad(T + 1.5, ROOT[c] + 7, 0, .6, .5, "L"); ad(T, (TH1 if n < 8 else TH2)[c], 0, .9, .42, "T"); ad(T + 1.5, sorted(ladder(c, 62, 8), key=lambda m: abs(m - (TH1 if n < 8 else TH2)[c] + 3))[0], 0, .6, .58, "T")
        for i in range(6):
            for h in range(2): t = T + hitA(2, i) + h * 1.5; q = round((t % PR) / .25); ad(t, ladder(c_(t), 69, 6)[(0, 2, 1, 3, 2, 4, 3, 5, 4, 3, 2, 1)[q % 12]], 1, .8 if q % 3 == 0 else .5, .3 + .4 * (q % 2), "A")
        for h in range(3): t = T + hitA(3, 0) + h; ad(t, ladder(c_(t), 81, 4)[h], 2, .55, .8, "A")
        for h in range(4): t = T + hitA(4, 0) + h * .75; ad(t, ladder(c_(t), 57, 5)[(0, 2, 1, 3)[h]], 0, .6, .2, "A")
        for i in range(NB // 2):
            for h in range(2): t = T + tB(i) + h * PR / 2; q = round((t % 1.5) / .125) % 12; m = ladder(c_(t), 66, 9)[(q % 6) + (q // 6)]; i < 12 and ad(t, m, 2 if q % 2 else 1, .62 if q % 3 == 0 else .36, .2 + .6 * q / 11, "B")
        for j, m in enumerate(ladder(c, 62, 6)): ad(T, m, 2, .75, .15 + .14 * j, "F"); ad(T + .75 * (j % 4), m + 12, 2, .25, .85 - .14 * j, "F")
        for h in range(4): t = T + h * .75; ad(t + .0, ladder(c_(t), 57, 7)[(0, 3, 2, 5)[h]], 1, 1, (.25, .4, .6, .75)[h], "D"); ad(t + .0, ladder(c_(t), 69, 5)[(4, 2, 3, 1)[h]], 0, .5, .5, "D")
        for h in range(6): t = T + h * .5; ad(t, ladder(c_(t), 62, 8)[(1, 3, 5, 6, 4, 2)[h]], 0, .55, .25 + .1 * h, "S")
        for k, tg in enumerate(TG): t = T + tg % PR; ad(t, ladder(c_(t), 71, 8)[7 - k], 1, .85, .2 + .6 * k / 7, "E"); ad(t, ladder(c_(t), 71, 8)[7 - k] + 12, 2, .22, .5, "E")
        for h in range(3):
            for i in range(0, 8, 2): t = T + h + ((KC * RI[i] / MC) / TAU * PR) % 1.0; ad(t, ladder(c_(t), 57, 9)[i + h % 2], 0 if i < 4 else 1, .6, .3 + .06 * i, "C")
    return ev
CEN = {"A": YA, "B": YB0 + 4.5, "F": YF, "D": YD, "S": YS - 1.5, "E": YE + 4.5, "C": YC + 1.5}
def gains(t):
    _, _, D, X = camera(t); far = sm(math.log(D / 45) / math.log(130 / 45)); g = {}
    for k, y in CEN.items(): d = min(abs(X[1] - y - m * PY) for m in (-1, 0, 1)); g[k] = max(math.exp(-(d / (5.2 + .02 * D)) ** 2), .42 * far * math.exp(-d / 60), .035)
    g.update(L=.75 + .35 * far, T=.62 + .3 * far, P=.45 + .55 * sm((D - 12) / 30), X=.12 + .88 * far); return g
def audio(path):
    n = int(TT * SR); y = np.zeros((n, 2)); dec = dict(A=.50, B=.55, F=1.8, D=.55, S=.9, E=.6, C=.6, L=2.4, T=1.6); am = dict(A=.36, B=.30, F=.26, D=.46, S=.36, E=.42, C=.40, L=.62, T=.42)
    vc = functools.lru_cache(None)(lambda m, q, nm: (lambda x: x / np.abs(x).max() * np.exp(-np.arange(len(x)) / SR / dec[nm]))(G_.voice(m, q))); gg = functools.lru_cache(None)(lambda k: gains(k / 20))
    for t, m, q, g, pan, nm in events(): x = vc(m, q, nm) * g * am[nm] * gg(int(t * 20) % 960)[nm]; i = (np.arange(len(x)) + int(round(t * SR))) % n; np.add.at(y[:, 0], i, x * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * math.sin(pan * math.pi / 2))
    tt = np.arange(n) / SR; ci = (tt // PR).astype(int) % 8; edge = np.minimum(tt % PR, PR - tt % PR); ew = np.minimum(1, edge / .18); ew = ew * ew * (3 - 2 * ew); kt = np.arange(0, TT + .01, .1); gP, gX = [np.interp(tt, kt, [gains(x)[a] for x in kt]) for a in "PX"]
    for i in range(4): f = np.array([440 * 2 ** ((ladder(c, 57, 5)[i + (i == 3)] - 69) / 12) for c in range(8)])[ci]; ph = TAU * np.cumsum(f) / SR; x = (np.sin(ph) + .22 * np.sin(2 * ph) + .07 * np.sin(3 * ph)) * ew * (.55 + .45 * np.sin(TAU * tt / PR + i * 1.57)) * gP * .040; pn = (.25, .75, .4, .6)[i]; y[:, 0] += x * math.cos(pn * math.pi / 2); y[:, 1] += x * math.sin(pn * math.pi / 2)
    for i, (o, g) in enumerate(((0, .10), (7, .05), (12, .05))): f = np.array([440 * 2 ** ((r + o - 69) / 12) for r in ROOT])[ci]; ph = TAU * np.cumsum(f) / SR; y += ((np.sin(ph) + .35 * np.sin(2 * ph) + .15 * np.sin(3 * ph)) * ew * gX * g * .7)[:, None]
    rg = np.random.default_rng(5); L = int(3.4 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .8)[:, None]; F_ = np.fft.rfft(y, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F_ * (1 / (1 + (fr / 3200) ** 2) * (fr > 180))[:, None], n, axis=0); y += wet * (.24 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    m = y.mean(1); print(" ".join(s.split()), "音", len(events()), "3秒ごとdB", [round(20 * math.log10(np.sqrt((m[i * 3 * SR:(i + 1) * 3 * SR] ** 2).mean())), 1) for i in range(16)])
def part(a, b, out):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
def check():
    P_ = lambda t, dy: np.array(sorted(np.round(np.array([q for q in scene(t, YD + dy, 70).p if abs(q[4] - YD - dy) < 45 and q[0] != 1 and q[0] != 3], float)[:, 3:6] - [0, dy, 0], 5).tolist())); a, b = P_(0, 0), P_(TT, -PY); print("48秒後に1段ぶん下が同じ並びか", a.shape, b.shape, np.abs(a - b).max() if a.shape == b.shape else "数が違う")
    q, r = camera(0), camera(TT - 1e-9); print("カメラのつなぎ目", [float(np.round(np.abs(x - y).max(), 6)) for x, y in zip(q[:3], r[:3])], r[3] - q[3])
    for n, T_ in ((2, 1.5), (3, 1.), (4, .75)): g = [np.linalg.norm(apt(n, 0, 0, -psi(x) + AZS[n - 2])[0]) for x in np.linspace(0, 3, 6001)]; print("比", n, "端の時刻", round(hitA(n, 0), 4), "線からのずれ" if n == 2 else "", max(np.linalg.norm(np.cross(apt(2, 0, i, -psi(x))[0], dirv(lineA(i)))) for i in range(6) for x in np.linspace(0, 3, 50)) if n == 2 else "")
    print("ゼネバ：線のつながりのずれ（止まっている円盤の間）", max(abs((gen(t, k) / (TAU / 4)) - round(gen(t, k) / (TAU / 4))) for t in np.arange(0, 6, .05) for k in range(4) if abs(((psi(t) - k * TAU / 4 + math.pi) % TAU) - math.pi) >= math.pi / 4), "1回転で", (gen(3, 0) - gen(0, 0)) / TAU * 360)
    Pb = [np.array([eball(k, t) for k in range(11)]) for t in np.arange(0, 3, .1)]; print("玉どうしの最小の間", min(np.linalg.norm(p[i] - p[j]) for p in Pb for i in range(11) for j in range(i)), "つなぎ目", np.linalg.norm(rail(TDN) - eball(0, TDN + 1e-9)), np.linalg.norm(rail(0) - eball(0, TUP + TDN - 1e-9)))
def clear():
    bad = []; w_, h_ = 45, 80; lib = Q.lib_()
    for fi in range(0, NF, 8):
        vt, D, X, k, b, p, g, E, F, R_, U = setup(fi, w_, h_); cam = np.concatenate([E, R_, U, F, [FL * w_]]).astype(np.float32); pr = p.astype(np.float32); col, dep = np.zeros((h_, w_, 3), np.float32), np.zeros((h_, w_), np.float32); lib.set_env(0, ctypes.c_float(8.), ctypes.c_float(26.)); lib.render(ptr(col), ptr(dep), w_, h_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(np.array(b.m, np.float32)), ptr(cam), ptr(BG)); bad.append((float((dep < 2.2).mean()), vt, float(dep.min()), len(pr)))
    print("近い部品の割合 多い順", [(f"{q:.2f}", round(t, 1), round(d, 2)) for q, t, d, _ in sorted(bad)[::-1][:14]], "部品 最大", max(x[3] for x in bad))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".4")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]; [os.remove(f"{BD}/{f}") for f in os.listdir(BD) if f.startswith("s") and f.endswith(".png")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2))
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif c == "check": check()
    elif c == "clear": clear()
