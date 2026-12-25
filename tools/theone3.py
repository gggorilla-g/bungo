# theone3.py — THE ONE 三作目（12/25「独立しすぎ」）。ひとつながりの機械。16個の玉が同じ1本の道を回り、装置から装置へ手渡される
#   軸(3秒で1回転) → 太陽歯車 → 4つの歯車 → 外の輪(9秒で1回転、逆向き) → 輪の波が鍵盤を持ち上げ、玉を運ぶ
#   玉の1周48秒：鍵盤の波(8.25) → 渡し(4.5) → 軸のねじ(15) → すべり台(15) → 4枚の円盤の手渡し(3.75) → まっすぐ外へ(1.5) → 鍵盤
#   python3 tools/theone3.py check|audio|stills t,t|part a b out|prev
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import theone2 as O
from theone2 import B, Q, geneva9, chain, dirv, Y3, V3, TAU, psi, gen, WAL, BRS, GOLD, COP, BLK, VER, TEA, SAF, INK, IVO, sm, per, em_, DD, AD, RW, W, H, FPS, FL
GRN, RED, BALL = (.018, .17, .065, .80, 0), (.36, .022, .022, .84, 0), (.80, .045, .025, .88, 0)      # クリスマスの色
BD = O.BD = Q.BD = "build_one3"; os.makedirs(BD, exist_ok=True); TT, NF, NBALL = 48.0, 2880, 16; RBL = .155
P0, P1 = -math.pi / 4, 5 * math.pi / 4; RL = 5.9; YB = .26      # 受け渡しの向き、鍵盤の輪の半径、玉の高さ
D1, D2, D3, D4, D5, D6 = 8.25, 4.5, 15.0, 16.5, 2.25, 1.5; S1, S2, S3, S4, S5 = np.cumsum([D1, D2, D3, D4, D5]); 
# 玉0が円盤の受け渡しに入る時刻 S4 で、軸の角が P0 になるように、軸の角をずらす
O1 = P0 - TAU * S4 / 3; TS_ = O1 / TAU * 3; ang = lambda t: psi(t + TS_)      # 軸の角
wom = TAU / 9                                                # 外の輪の速さ（逆向き）
YL0, YL1 = 1.25, 12.5; PIT = (YL1 - YL0) / 5; RX = .78; A_END = P1 - wom * D1; AE = A_END - math.radians(210); CL = 1.75; AMP, MC = .34, 9
clim = lambda a: CL * sm(((P1 - a) / (wom * D1) - .10) / .86)      # 鍵盤はだんだん高くなる（a は P1 から減っていく向き）
wave = lambda a, t: -AMP * math.cos(MC * (a - (P1 - wom * t)))       # 谷が玉0の場所
plank = lambda a, t: YB - RBL - .03 + AMP + clim(a) + wave(a, t) 
def ring_pos(x): a = P1 - wom * x; e = sm(x / .5); return dirv(a) * RL + Y3 * (YB + clim(a) + 0 * e)
# 渡し：鍵盤の終わり → ねじの下
def ret_pos(u): a0, da = A_END, AE - A_END; s = u; r = RL + (RX - RL) * (s * s * (3 - 2 * s) * .55 + s * .45); return dirv(a0 + da * (s ** 1.15)) * r + Y3 * (YB + CL + (YL0 - YB - CL) * s)
TURN = (P0 - AE) / TAU % 1 + 2
def sl_pos(x):
    xa, ra, ya = .84, 4.65, .95; r = RX + (ra - RX) * (x / xa) ** .92 if x < xa else AD + (ra - AD) * (1 - sm((x - xa) / (1 - xa))); y = YL1 + (ya - YL1) * x / xa if x < xa else ya + (YB - ya) * (1 - (1 - (x - xa) / (1 - xa)) ** 2)
    return r * dirv(AE + TAU * TURN * x) + Y3 * y
@functools.lru_cache(None)
def tab(k): f = (ret_pos, sl_pos)[k]; P = np.array([f(x) for x in np.linspace(0, 1, 1601)]); return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
def along(k, tau, T): P, S = tab(k); f = (lambda x: x - .45 * (1 - math.exp(-x / .45))) if k else (lambda x: x); s = f(tau) / f(T) * S[-1]; return np.array([np.interp(s, S, P[:, i]) for i in range(3)])
def relay(u):    # u：入ってからの時間。円盤が .75 秒に90度ずつ、となりへ手渡す
    n = min(2, int(u / .75)); be = (u - n * .75) / 3 * TAU - math.pi / 4; c = n * TAU / 4; g = math.atan2(AD * math.sin(be), DD - AD * math.cos(be)); return dirv(c) * DD + dirv(c + math.pi - g) * AD + Y3 * YB
line_r = lambda t: 4.0 - (RL - AD) / 2 * math.cos(TAU * (t - S5) / 3) - (4.0 - (RL + AD) / 2)      # 半分の大きさの歯車が作る、まっすぐの往復
def bpos(c):    # 玉の1周（c＝0〜48）
    c %= TT
    if c < S1: return ring_pos(c)
    if c < S2: return along(0, c - S1, D2)
    if c < S3: return dirv(AE) * RX + Y3 * (YL0 + (YL1 - YL0) * (c - S2) / D3)
    if c < S4: return along(1, c - S3, D4)
    if c < S5: return relay(c - S4)
    return dirv(P1) * line_r(c) + Y3 * YB
TGC = sorted([S3 + 1.5 + 1.125 * k for k in range(12)] + [S3 + 6.5625, S3 + 11.0625])      # すべり台の音板（玉がそこを通る時刻）
KEYS = [.375 + .75 * k for k in range(10)]              # 色のついた鍵
def machine(b, t, lod=2, odd=0):
    ps = ang(t); full = lod == 2; seg = 1 if full else 3
    b.rod(-Y3 * 2.3, Y3 * (YL1 + 1.6), .17, BRS); b.end(); sc = Y3 * (YL1 + 1.75); fr_ = dirv(ps + 1.571)
    for k in range(5): q = TAU * k / 5; n_ = Y3 * math.cos(q) + fr_ * math.sin(q); b.cone(sc, n_, dirv(ps), .82, .30, .015, 4, .0, GOLD)
    b.ball(sc, .27, GOLD); b.end()
    # 歯車の列：太陽 → 4つ → 外の輪（内歯・外歯）
    yg = -1.55; b.cone(Y3 * (yg - .14), Y3, dirv(ps), .28, 2.0, 2.0, 32, .22, GOLD); b.end()
    for k in range(4):
        a = P1 + k * TAU / 4; C = dirv(a) * 4.0; b.cone(C + Y3 * (yg - .12), Y3, dirv(2 * a - ps + math.pi + math.pi / 32), .24, 2.0, 2.0, 32, .22, (BRS, COP, BRS, COP)[k]); b.rod(C - Y3 * 2.2, C - Y3 * (1.0 if k else .62), .11, BLK); b.end()
    rg = -(t - 0) * wom + P1; b.ring(Y3 * yg, (0, 1, 0), 6.36, .17, WAL); b.end()
    if full:
        for k in range(96): d = dirv(rgo(t) + TAU * (k + .5) / 96); b.box(d * 6.08 + Y3 * yg, (.095, .14, .13), BRS, u=tuple(dirv(rgo(t) + TAU * (k + .5) / 96 + math.pi / 2)), v=(0, 1, 0), r=.02); (k % 6 == 5) and b.end()
    b.end(); b.cone(Y3 * (yg - .13), Y3, dirv(rgo(t) + (math.pi / 104 if odd else 0)), .26, 6.75, 6.75, 104, .24, BRS); b.end()
    # 波うつ輪（外の輪に固定）
    geneva9(b, 7, Y3 * (yg + .10), Y3, dirv(rg + math.pi / MC), .42, RL + .42, RL - .42, MC, AMP, RED); b.end()
    # 鍵盤
    n = 84 if full else 42; pw = wom * (D1 - .22) / n
    for i in range(n):
        a = P1 - wom * .16 - pw * (i + .5); y = plank(a, t); x = (P1 - a) / wom; kc = min(range(10), key=lambda q: abs(KEYS[q] - x)); hot = abs(KEYS[kc] - x) < pw / wom / 2 + 1e-9; e = per(t, 3.0, KEYS[kc] % 3.0) if hot else 9; u = dirv(a); b.box(u * RL + Y3 * (y + .0), (.36, .03, RL * pw * .43), GOLD if hot else IVO, em_(e, .30, .45), u=tuple(u), v=(0, 1, 0), r=.015)
        if full: b.rod(u * RL + Y3 * (yg + .10 + .42 + wave(a, t) + .05), u * RL + Y3 * (y - .03), .026, BRS); b.ball(u * RL + Y3 * (yg + .52 + wave(a, t) + .06), .06, BLK)
        if i % 6 == 5: b.end()
    b.end()
    if full:
        for r in (RL - .16, RL + .16): b.ring(-Y3 * .42, (0, 1, 0), r, .035, WAL); b.end()
        for k in range(8): d = dirv(k * TAU / 8 + TAU / 16); b.rod(d * (RL - .16) - Y3 * .42, d * 5.0 - Y3 * .42, .035, WAL)
        b.end()
        # まっすぐ外へ運ぶ台：外の輪の半分の大きさの歯車が、内側を転がる
        C = dirv(P1) * ((RL + AD) / 2); R = (RL - AD) / 2; th = P1 + math.pi - TAU * (t - S5) / 3; c = C + dirv(th) * R / 2; b.ring(C - Y3 * .52, (0, 1, 0), R + .15, .07, WAL); b.end()
        for k in range(40): d = dirv(TAU * k / 40); b.box(C + d * (R + .035) - Y3 * .52, (.045, .06, .055), BRS, u=tuple(dirv(TAU * k / 40 + math.pi / 2)), v=(0, 1, 0), r=.01); (k % 8 == 7) and b.end()
        b.rod(C - Y3 * .68, c - Y3 * .68, .06, BLK); b.cyl(C - Y3 * .74, C - Y3 * .62, .16, BLK); b.cone(c - Y3 * .57, Y3, dirv(2 * P1 - th + math.pi / 20), .10, R / 2, R / 2, 20, .07, GOLD); p = dirv(P1) * line_r(t); b.rod(p - Y3 * .5, p + Y3 * .08, .035, BLK); b.ring(p + Y3 * .10, (0, 1, 0), .085, .018, SAF); b.end()
    # 4枚の円盤（ゼネバ）
    geneva9(b, 9, Y3 * .0, Y3, dirv(ps), .14, DD - 1.86, 2.02, 0, 0, GOLD, DD); b.rod(-Y3 * .14, -Y3 * .14 + dirv(ps) * AD, .085, BLK); b.rod(-Y3 * .14 + dirv(ps) * AD, Y3 * .12 + dirv(ps) * AD, .072, SAF); b.end()
    for k in range(4):
        a0 = k * TAU / 4; C = dirv(a0) * DD; g = gen(t + TS_, k); geneva9(b, 8, C, Y3, dirv(a0 + math.pi + g), .14, RW, DD - AD - .02, 1.88, .095, GRN if k % 2 else IVO, DD); b.rod(C - Y3 * .95, C + Y3 * .1, .10, BLK); b.cyl(C + Y3 * .14, C + Y3 * .20, .22, GOLD); b.end()
    if full:
        for k in range(4): b.rod(dirv(k * TAU / 4) * 5.0 - Y3 * .95, dirv(k * TAU / 4) * .45 - Y3 * .95, .06, WAL)
        b.ring(-Y3 * .95, (0, 1, 0), .42, .10, WAL); b.end()
    # 軸のねじ
    n = 32 if full else 10; m = int((YL1 - YL0 + .7) / PIT * n); LS_ = [dirv(ps + ph0() - TAU * (y - YL0) / PIT) * (RX - .10) + Y3 * (y - .22) for y in np.linspace(YL0 - .25, YL1 + .25, m)]; st_ = 4 if full else 5
    for q in range(0, m - 1, st_): chain(b, LS_[q:q + st_ + 1], .085, RED if (q // st_) % 2 else IVO, 0, 8)
    b.end(); b.cyl(Y3 * (YL0 - .55), Y3 * (YL1 + .3), .34, IVO); b.end()
    for s in ((.24, -.24) if full else (.24,)): b.rod(dirv(AE + s) * (RX + .14) + Y3 * (YL0 - .1), dirv(AE + s) * (RX + .14) + Y3 * (YL1 + .5), .028, BRS)
    b.end()
    # 道（渡し と すべり台）
    for k, nn in ((0, 30), (1, 150)):
        P, S = tab(k); ii = np.linspace(0, 1600, nn // seg).astype(int)
        for s in ((1, -1) if full else (0,)):
            L_ = []
            for i in ii: d = P[min(i + 6, 1600)] - P[max(i - 6, 0)]; w = V3(d[2], 0, -d[0]); w /= np.linalg.norm(w); L_.append(P[i] + w * .12 * s - Y3 * .15)
            chain(b, L_, .034 if full else .13 if k else .07, (GRN if k and not full else BRS) if s >= 0 else COP, 0, 10)
    if full:
        P, S = tab(1); chain(b, [P[i] - Y3 * .30 for i in np.linspace(0, 1500, 140).astype(int)], .105, GRN, 0, 8); nl = 64
        for q in range(nl):      # 明かり：玉が上を通ると灯る
            tq = D4 * (q + .5) / nl * .94; p = along(1, tq, D4); w = p * V3(1, 0, 1); w /= np.linalg.norm(w); e = per(t, 3.0, (S3 + tq) % 3.0); b.ball(p + w * .10 - Y3 * .36, .062, (.95, .40, .08, .5, 0), .10 + em_(e, .45, 1.5)); (q % 8 == 7) and b.end()
        b.end()
        for k in range(4):      # 木の骨：すその輪から、てっぺんへ
            a = k * TAU / 4; d = dirv(a); b.rod(d * 5.05 - Y3 * 2.2, d * 5.05 + Y3 * .9, .045, WAL); b.rod(d * 5.05 + Y3 * .9, d * 1.06 + Y3 * (YL1 + .45), .028, GRN)
            for m_ in range(4):
                x = ((a - AE) / TAU % 1 + m_) / TURN
                if .02 < x < .84: q = sl_pos(x) - Y3 * .30; yy = q[1]; b.rod(q, d * (5.05 + (1.06 - 5.05) * (yy - .9) / (YL1 - .45)) + Y3 * yy, .022, GRN)
            b.end()
        for k, tg in enumerate(TGC):
            p = bpos(tg); d = bpos(tg + .02) - bpos(tg - .02); d /= np.linalg.norm(d); w = np.cross(d, Y3); w /= np.linalg.norm(w); e = per(t, 3.0, tg % 3.0); L = .34; sw = d * .16 * math.exp(-e / .7) * math.sin(e * 11); tp = p + Y3 * .66; b.rod(p + w * L - Y3 * .15, p + w * L + Y3 * .66, .018, BRS); b.rod(p - w * L - Y3 * .15, p - w * L + Y3 * .66, .018, BRS); b.rod(p + w * L + Y3 * .66, p - w * L + Y3 * .66, .018, BRS); ax_ = -Y3 + sw * 1.6; ax_ /= np.linalg.norm(ax_); b.cone(tp + ax_ * .10, ax_, w, .27, .085, .215, 4, .0, GOLD); b.ball(tp + ax_ * .13, .10, GOLD); b.ball(tp + ax_ * .385, .045, BLK); b.ball(tp + ax_ * .02, .035, BALL, em_(e, .25, .8))
            if k % 4 == 3: b.end()
        b.end()
    b.cyl(-Y3 * 2.62, -Y3 * 2.32, 6.75, (.86, .85, .84, .25, 0), rr=.12); b.end()      # 雪の床
    for k in range(1, NBALL): b.ball(bpos(t + 3 * k), RBL if full else .24, BALL); (k % 4 == 3) and b.end()
    b.end()
rgo = lambda t: -wom * t                                      # 外の輪の角
@functools.lru_cache(None)
def ph0(): return (AE - ang(S2)) % TAU       # 玉がねじの下に来た時、ねじの面がそこにある
# 入れ子：この機械まるごとが、一回り大きい同じ機械の「玉0」（ガラス玉）の中にある
RG_, YG = 10.25, 5.15; SC = RG_ / RBL; CG = Y3 * YG
def world(t, D, X, nb, Wpx):   # 今の段（D で見ている機械）、その玉0の中の段、（nb なら）外の段 を、同じ座標に並べる
    k = 4 / D; ms = [[*O.BG, 0, 0, 0, 0, 0]]; P_, G_ = [], [0]
    L_ = [(k, -X * k, D)]
    if D < 100: L_.append((k / SC, (bpos(t) - CG / SC - X) * k, D * SC))
    if nb: L_.append((k * SC, (CG - bpos(t) * SC - X) * k, D / SC))
    for kk, off, Dl in L_:
        b = B(); b.m[0] = ms[0]; machine(b, t, 2, 0); Q.FL = FL; q = Q.place(b, off, kk, D); u = q[:, 0] == 7; q[u, 17] /= kk; n0, m0 = sum(len(x) for x in P_), len(ms); q[:, 1] = np.where(q[:, 1] > 0, q[:, 1] + m0 - 1, 0); ms += b.m[1:]; P_.append(q); G_ += [n0 + g for g in b.g[1:]]
        if G_[-1] != n0 + len(q): G_.append(n0 + len(q))
    p = np.concatenate(P_); u = p[:, 0] == 1; p[u, 9] = np.maximum(p[u, 9], .8 * 4 / (FL * Wpx)); return p, np.array(G_, np.int32), np.array(ms, np.float32)
def ease(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)
# カメラ：時刻, 玉への寄り(1＝玉を追う), 中心の高さ, 距離, 上向き°, 横°（玉の向きから）
CK = [(0, 1, 0, 4.7, 15, 222), (2.0, 1, .6, 6.6, 19, 198), (3.9, 1, .6, 9.4, 24, 165), (6.0, .75, 1, 14, 30, 115), (8.25, .65, 1.2, 15, 30, 78), (11.4, .85, 1.2, 12, 19, 55), (14.0, .93, 3, 8.5, 9, 46), (17.5, .85, 5, 11.5, 13, 30), (21.0, .7, 6, 19, 24, 12), (24.5, .85, 9, 13, 17, 22), (27.75, .92, 11, 10.5, 12, 40), (30.5, .88, 10, 12, 17, 62), (35, .82, 6, 14, 24, 112), (38.5, .7, 4, 17, 30, 156), (41.0, .3, 4.6, 31, 27, 185), (43.4, 0, YG, 62, 22, 205), (45.2, 0, YG, 112, 18, 214), (46.6, 0, YG, 205, 16, 219), (48, 0, YG, 4.7 * SC, 15, 222)]
def camera(t):
    t = t % TT; K = np.array(CK, float); T_ = K[:, 0]; V = K[:, 1:].copy(); V[:, 2] = np.log(V[:, 2]); n = len(K); S = np.diff(V, axis=0) / np.diff(T_)[:, None]; dT = np.diff(T_); M_ = np.zeros_like(V)
    for i in range(n): a, c = S[(i - 1) % (n - 1)], S[i % (n - 1)]; ha, hc = dT[(i - 1) % (n - 1)], dT[i % (n - 1)]; w1, w2 = 2 * hc + ha, hc + 2 * ha; ok = a * c > 0; M_[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, c, 1)), 0)
    M_[[0, -1], :2] = 0; i = min(n - 2, max(0, int(np.searchsorted(T_, t, "right") - 1))); h = dT[i]; u = (t - T_[i]) / h; v = (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M_[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M_[i + 1]
    p = smooth()[int(round(t * FPS)) % NF]; X = p * v[0] + Y3 * v[1] * (1 - v[0]) + (p - bpos(t)) * SC * ease((t - 46.4) / 1.5); return math.radians(v[4]), math.radians(v[3]), math.exp(v[2]), X
@functools.lru_cache(None)
def smooth(): P = np.array([bpos(i / FPS) for i in range(NF)]); w = np.hanning(43); w /= w.sum(); E_ = np.concatenate([P[-21:], P, P[:21]]); return np.stack([np.convolve(E_[:, k], w, "valid") for k in range(3)], 1)
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS)); O.camt = camt
reveal = lambda t: sm((t - 46.65) / 1.25)      # 外の段は、最後に霧の中から現れる
def setup(fi, W_, H_, nb=0):
    vt = (fi % NF) / FPS; az, el, D, X = camt(fi % NF); k = 4 / D; p, g, mt = world(vt, D, X, nb, W_); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); E = Fd * 4; F = -Fd; R_ = np.cross(F, Y3); R_ /= np.linalg.norm(R_); return vt, D, X, k, mt, p, g, E, F, R_, np.cross(R_, F)
def _lab(im, W_):
    if W_ != W: return im
    import enaccent as EA; from PIL import Image, ImageDraw; p = Image.fromarray(im); EA.draw(ImageDraw.Draw(p, "RGBA"), W, top="MERRY CHRISTMAS", bottom=None, jolt=None, ytop=150); return np.asarray(p)
def frame(fi, W_=W, H_=H):
    wt = reveal((fi % NF) / FPS); r = [(w, *base(fi, W_, H_, q)) for q, w in ((0, 1 - wt), (1, wt)) if w > .002]; col = sum(q[0] * q[1] for q in r).astype(np.float32); return _lab(O.post(fi, col, max(r, key=lambda q: q[0])[2], W_, H_), W_)
def glass(col, dep, t, D, X, k, E, F, R_, U, f, W_, H_):
    for c, R, a in ((( CG - X) * k, RG_ * k, sm((D - 24) / 20)), ((bpos(t) - X) * k, RBL * k, 1 if D < 100 else 0)):
        v = c - E; z = v @ F
        if a < .003 or np.linalg.norm(v) < R * 1.1 or z < R * .5: continue
        cx, cy, rp = W_ / 2 + v @ R_ / z * f, H_ / 2 - v @ U / z * f, R / math.sqrt(max(z * z - R * R, 1e-3)) * f; x0, x1, y0, y1 = [int(q) for q in (max(0, cx - rp - 2), min(W_, cx + rp + 3), max(0, cy - rp - 2), min(H_, cy + rp + 3))]
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; dr = F + ((xx + .5 - W_ / 2) / f)[..., None] * R_ - ((yy + .5 - H_ / 2) / f)[..., None] * U; dr /= np.linalg.norm(dr, axis=-1, keepdims=True); bq = dr @ v; ds = bq * bq - (v @ v - R * R); hit = np.clip(ds / (R * R) * rp * .5, 0, 1); sq = np.sqrt(np.maximum(ds, 0)); o = col[y0:y1, x0:x1]; dd = dep[y0:y1, x0:x1]
        for sg, st in ((1, .5), (-1, 1.)):
            tt = bq + sg * sq; n_ = (E + dr * tt[..., None] - c) / R; ok = (dd > tt) * hit * a * st; cv = np.clip(-(dr * n_).sum(-1) * (-sg), 0, 1); al = ((.03 + .80 * (1 - cv) ** 4.5) * ok)[..., None]; rd = dr - 2 * (dr * n_).sum(-1, keepdims=True) * n_; ti = 1 - ((.03 + .85 * (1 - cv) ** 2.6) * ok)[..., None] * np.array([.62, .50, .44]); o[:] = o * ti * (1 - al) + Q.env_(rd, .08) * al * np.array([.90, .96, 1.0])
        # 窓の照り返し
        n_ = (E + dr * (bq - sq)[..., None] - c) / R; hx, hy = n_ @ R_, n_ @ U; m = np.exp(-(((hx + .48) / .10) ** 4 + ((hy - .52) / .17) ** 4)) * hit * (dd > bq - sq) * a; o += (m * .9)[..., None]
@functools.lru_cache(None)
def flakes_(): r = np.random.default_rng(12); n = 900; a = r.random(n) * TAU; q = np.sqrt(r.random(n)) * 9.6; return q * np.sin(a), q * np.cos(a), r.random(n), r.integers(2, 5, n), r.random(n) * TAU, .020 + .026 * r.random(n)
def snow(col, dep, t, D, X, k, nb, E, F, R_, U, f, W_, H_):   # ガラス玉の中に降る雪（48秒で元の位置へ）
    x, z, h, n, w, r = flakes_(); top = YG + np.sqrt(RG_ ** 2 - x * x - z * z) - .1; bot = np.maximum(-2.3, YG - np.sqrt(RG_ ** 2 - x * x - z * z)); y = top - ((h + n * t / TT) % 1) * (top - bot); P = np.stack([x + .25 * np.sin(TAU * 6 * t / TT + w), y, z + .25 * np.cos(TAU * 5 * t / TT + w)], 1)
    for kk, off, al in [(k, -X * k, 1 - sm((D - 110) / 110))] + ([(k * SC, (CG - bpos(t) * SC - X) * k, 1)] if nb else []):
        if al < .01: continue
        q = P * kk + off - E; zz = q @ F; ok = zz > .35; q, zz, rr = q[ok], zz[ok], r[ok] * kk; sx, sy = W_ / 2 + q @ R_ / zz * f, H_ / 2 - q @ U / zz * f; dl = np.linalg.norm(q, axis=1)
        for a, b_, d_, rp in zip(sx, sy, dl, rr / zz * f):
            rp = min(max(rp, .55 * W_ / W), 26 * W_ / W); m = int(rp * 1.6 + 2); i, j = int(a), int(b_)
            if not (m < i < W_ - m and m < j < H_ - m): continue
            yy, xx = np.mgrid[j - m:j + m + 1, i - m:i + m + 1]; g = np.clip(rp - np.hypot(xx + .5 - a, yy + .5 - b_) + .5, 0, 1) if rp < 6 * W_ / W else .7 * np.clip((rp * 1.15 - np.hypot(xx + .5 - a, yy + .5 - b_)) / (rp * .6), 0, 1); g = (g * (dep[j - m:j + m + 1, i - m:i + m + 1] > d_) * al * .92)[..., None]; o = col[j - m:j + m + 1, i - m:i + m + 1]; o[:] = o * (1 - g) + np.array([1.75, 1.75, 1.78]) * g
def base(fi, W_, H_, nb):
    vt, D, X, k, mt, p, g, E, F, R_, U = setup(fi, W_, H_, nb); f = FL * W_; pr = p.astype(np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); fp = O.ptr; lib.set_env(0, ctypes.c_float(6.0), ctypes.c_float(14.)); lib.render(fp(col), fp(dep), W_, H_, fp(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, fp(mt), fp(cam), fp(O.BG)); glass(col, dep, vt, D, X, k, E, F, R_, U, f, W_, H_); snow(col, dep, vt, D, X, k, nb, E, F, R_, U, f, W_, H_); return col, dep
MEL = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4), ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("E", 1), ("D", 1), ("D", 1), ("E", 1), ("D", 2), ("G", 2),
       ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", .5), ("E", 4), ("F", 1), ("F", 1), ("F", 1.5), ("F", .5), ("F", 1), ("E", 1), ("E", 1), ("E", .5), ("E", .5), ("G", 1), ("G", 1), ("F", 1), ("D", 1), ("C", 4)]      # ジングルベルのサビ（パブリックドメイン）
NM = dict(C=74, D=76, E=78, F=79, G=81)
def ch_(t):   # 1小節(1.5秒)に1和音。D A Bm F#m G D G A を2周、終わりは G A D で帰る
    b_ = int((t % 24 + 1e-4) / .75); m = b_ // 2; return 6 if b_ == 28 else 7 if b_ == 29 else 0 if m == 15 else m % 8
def events():   # 全部、玉が何かに触れた時刻
    ev = []; ad = lambda t, *a: ev.append((t % TT, *a)); la = O.ladder; mel = {}; b_ = 0
    for n, d in MEL: mel[round(b_ * 2)] = (NM[n], d); b_ += d
    assert abs(b_ * .375 - 24) < 1e-9
    slot = {round((x % 3) / .1875) % 16 for x in TGC}; assert all(q % 16 in slot for q in mel), "鈴の無い時刻"
    for n in range(16):
        T = n * 3.0
        for h in (0, 1): c = ch_(T + 1.5 * h); ad(T + 1.5 * h, O.ROOT[c] - (12 if O.ROOT[c] > 45 else 0) * 0, 0, 1 if h == 0 else .8, .5, "L"); ad(T + 1.5 * h, (O.TH1)[c] - 12, 0, .55, .5, "T")
        if ch_(T + 2.25) != ch_(T + 1.5): ad(T + 2.25, O.ROOT[ch_(T + 2.25)], 0, .7, .5, "L")
        for q in sorted(slot):      # 木の鈴：ジングルベル。旋律の無い所は和音の音を小さく
            t = T + q * .1875; g = round((t % 24) / .1875)
            if g in mel: m, d = mel[g]; ad(t, m, 2, 1.25 if d >= 2 else 1.05, .5, "E"); ad(t, m - 12, 1, .75, .45, "E")
            elif q % 2 == 0: ad(t, la(ch_(t), 62, 5)[(q // 2) % 3 + 1], 2, .16, .6, "E")
        for k, x in enumerate(KEYS): t = T + x % 3; ad(t, la(ch_(t), 57, 7)[(k * 2) % 7], 1, .34, .15 + .07 * k, "A")
        for h in range(4): t = T + h * .75; ad(t, la(ch_(t), 50, 6)[(0, 2, 1, 3)[h]], 0, .62, .5, "D")
    return ev
def gains(t):
    az, el, D, X = camera(t); far = sm((D - 30) / 40) * (1 - sm((t % TT - 46.2) / 1.8)); c = t % TT; f = lambda a, b: sm((c - a + 1.2) / 1.2) * (1 - sm((c - b) / 1.6)); st = dict(A=max(f(0, S1), 1 - sm((TT - c) / 1.2)), S=f(S1, S3), E=f(S3, S4), D=f(S4, TT)); g = {k: .34 + .5 * v + .2 * far for k, v in st.items()}; g['E'] = .92 + .18 * st['E']; g.update(L=.8 + .3 * far, T=.85, P=.5 + .5 * far, X=.15 + .85 * far); return g
def check():
    c = np.arange(0, TT, .01); P = np.array([bpos(x) for x in c]); d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1) / .01; print("玉の速さ 最大", d.max().round(2), "手渡しの切れ目での飛び", [float(np.linalg.norm(bpos(s + 1e-6) - bpos(s - 1e-6)).round(5)) for s in (S1, S2, S3, S4, S5, TT)]); G = np.array([[bpos(t + 3 * k) for k in range(16)] for t in np.arange(0, 3, .05)]); print("玉どうしの最小の間", min(np.linalg.norm(q[i] - q[j]) for q in G for i in range(16) for j in range(i)))
    A, Bp = tab(0)[0][::20], tab(1)[0][::10]; print("渡しとすべり台の間", np.linalg.norm(A[:, None] - Bp[None], axis=2).min().round(2)); A_ = np.stack([ring_pos(x) for x in np.arange(0, D1, .1)]); print("鍵盤の玉とすべり台の間", np.linalg.norm(A_[:, None] - Bp[None], axis=2).min().round(2))
    q, r = camera(0), camera(TT - 1e-7); print("入れ子のつなぎ目 向き", (math.degrees(r[0] - q[0]) + 180) % 360 - 180, "上", r[1] - q[1], "距離の比", r[2] / q[2] / SC, "見る点のずれ", np.abs(bpos(TT - 1e-7) + (r[3] - CG) / SC - q[3]).max(), "倍率", SC)
    global camt; a = frame(0, 216, 384).astype(int); c0 = camt; camt = lambda fi: camera(TT - 1e-7); O.camt = camt; pt = globals()["reveal"]; globals()["reveal"] = lambda t: 1.0; b_ = frame(0, 216, 384).astype(int); globals()["reveal"] = pt; camt = c0; O.camt = c0; print("最後のコマの次と最初のコマの絵の差（平均）", np.abs(a - b_).mean().round(3))
def _pv(i): cv2.imwrite(f"/tmp/pv4/{i:05d}.jpg", frame(i, *((216, 384) if len(sys.argv) > 3 else (360, 640)))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]; [os.remove(f"{BD}/{f}") for f in os.listdir(BD) if f.startswith("s") and f.endswith(".png")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2))
    elif c == "check": check()
    elif c == "audio": O.events, O.gains, O.camera = events, gains, camera; O.audio(f"{BD}/a.wav")
    elif c == "part": O.frame, O.NF = frame, NF; O.part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif c == "prev":
        from multiprocessing import Pool; os.makedirs("/tmp/pv4", exist_ok=True); st = int(sys.argv[2])
        with Pool(2) as p: p.map(_pv, [i for i in range(0, NF, st) if not os.path.exists(f"/tmp/pv4/{i:05d}.jpg")], 1)
