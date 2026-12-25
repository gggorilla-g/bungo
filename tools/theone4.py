# theone4.py — 四作目（12/25「ループが下手、恣意的。転がりを表現、ベルは接触で鳴る。普通の球にアップしたら中にも世界」）。元は theone3。ひとつながりの機械。16個の玉が同じ1本の道を回り、装置から装置へ手渡される
#   軸(3秒で1回転) → 太陽歯車 → 4つの歯車 → 外の輪(9秒で1回転、逆向き) → 輪の波が鍵盤を持ち上げ、玉を運ぶ
#   玉の1周48秒：鍵盤の波(8.25) → 渡し(4.5) → 軸のねじ(15) → すべり台(15) → 4枚の円盤の手渡し(3.75) → まっすぐ外へ(1.5) → 鍵盤
#   python3 tools/theone3.py check|audio|stills t,t|part a b out|prev
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import theone2 as O
from theone2 import B, Q, geneva9, chain, dirv, Y3, V3, TAU, psi, gen, WAL, BRS, GOLD, COP, BLK, VER, TEA, SAF, INK, IVO, sm, per, em_, DD, AD, RW, W, H, FPS, FL
GRN, RED, BALL = (.018, .17, .065, .80, 0), (.36, .022, .022, .84, 0), (.80, .045, .025, .88, 0)      # クリスマスの色
BD = O.BD = Q.BD = "build_one4"; os.makedirs(BD, exist_ok=True); TT, NF, NBALL = 48.0, 2880, 16; RBL = .155
P0, P1 = -math.pi / 4, 5 * math.pi / 4; RL = 5.9; YB = .26      # 受け渡しの向き、鍵盤の輪の半径、玉の高さ
D1, D2, D3, D4, D5, D6 = 8.25, 4.5, 15.0, 16.5, 2.25, 1.5; S1, S2, S3, S4, S5 = np.cumsum([D1, D2, D3, D4, D5]); 
# 玉0が円盤の受け渡しに入る時刻 S4 で、軸の角が P0 になるように、軸の角をずらす
O1 = P0 - TAU * S4 / 3; TS_ = O1 / TAU * 3; ang = lambda t: psi(t + TS_)      # 軸の角
wom = TAU / 9                                                # 外の輪の速さ（逆向き）
YL0, YL1 = 2.35, 13.6; PIT = (YL1 - YL0) / 5; RX = .78; A_END = P1 - wom * D1; AE = A_END - math.radians(210); CL = 2.95; AMP, MC = .34, 9
clim = lambda a: CL * sm(((P1 - a) / (wom * D1) - .10) / .86)      # 鍵盤はだんだん高くなる（a は P1 から減っていく向き）
wave = lambda a, t: -AMP * math.cos(MC * (a - (P1 - wom * t)))       # 谷が玉0の場所
plank = lambda a, t: YB - RBL - .03 + AMP + clim(a) + wave(a, t) 
def ring_pos(x): a = P1 - wom * x; e = sm(x / .5); return dirv(a) * RL + Y3 * (YB + clim(a) + 0 * e)
# 渡し：鍵盤の終わり → ねじの下
def ret_pos(u): a0, da = A_END, AE - A_END; s = u; r = RL + (RX - RL) * (s * s * (3 - 2 * s) * .55 + s * .45); return dirv(a0 + da * (s ** 1.15)) * r + Y3 * (YB + CL + (YL0 - YB - CL) * s)
TURN = (P0 - AE) / TAU % 1 + 2
def sl_pos(x):
    xa, ra, ya = .84, 4.65, 1.75; r = RX + (ra - RX) * (x / xa) ** .92 if x < xa else AD + (ra - AD) * (1 - sm((x - xa) / (1 - xa))); y = YL1 + (ya - YL1) * x / xa if x < xa else ya - .40 * (x - xa) / .06 if x < .90 else 1.35 + (YB - 1.35) * (lambda u: u * u * (3 - 2 * u) * .5 + u * .5)((x - .90) / .10)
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
C0 = 21.0      # 動画の0秒で、玉0は昇降機の途中
SPR = 240
def _rot(w):   # 回転ベクトル → 行列
    a = np.linalg.norm(w)
    if a < 1e-12: return np.eye(3)
    k = w / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
@functools.lru_cache(None)
def spin():   # 道の各時刻での玉の向き。すべらずに転がる：ω＝上向き×速さ÷半径（レールでは、のっている2本の線までの高さ .15）
    n = int(TT * SPR); Qs = np.zeros((n + 1, 3, 3)); q = np.eye(3); P = [bpos(min(i / SPR, TT - 1e-9)) for i in range(n + 1)]
    for i in range(n + 1):
        Qs[i] = q
        if i == n: break
        c = (i + .5) / SPR; v = P[i + 1] - P[i]; w = np.zeros(3)
        if c < S1: w = np.cross(Y3, v * V3(1, 0, 1)) / RBL
        elif c < S2 or S3 <= c < S4: w = np.cross(Y3, v) / .15
        elif S4 <= c < S5:
            f = lambda x: relay(x - S4) - dirv(min(2, int((x - S4) / .75)) * TAU / 4) * DD; a, b_ = f(c - .4 / SPR), f(c + .4 / SPR); w = Y3 * math.atan2(np.cross(a, b_)[1], a @ b_ - a[1] * b_[1]) / .8
        q = _rot(w) @ q
    # 1周で向きもそろうように、昇降機のねじにこすられて回る分（乗ってから4秒）で合わせる
    Z = Qs[-1]; ang_ = math.acos(max(-1, min(1, (np.trace(Z) - 1) / 2))); ax = np.array([Z[2, 1] - Z[1, 2], Z[0, 2] - Z[2, 0], Z[1, 0] - Z[0, 1]]) / (2 * math.sin(ang_)); i0, i1 = int((S2 + .2) * SPR), int((S2 + 4.2) * SPR); A = Qs[i0]; 
    # i0 より後ろは Qs = F(c)·A。途中に G を入れ、最後が恒等になるように：F_end·G·A = I
    Fe = Z @ A.T; G = Fe.T @ A.T; an = math.acos(max(-1, min(1, (np.trace(G) - 1) / 2))); ga = np.array([G[2, 1] - G[1, 2], G[0, 2] - G[2, 0], G[1, 0] - G[0, 1]]) / (2 * math.sin(an))
    for i in range(i0, n + 1): u = min(1, (i - i0) / (i1 - i0)); u = u * u * (3 - 2 * u); Qs[i] = (Qs[i] @ A.T) @ _rot(ga * an * u) @ A
    return Qs
WIN = math.radians(41)      # 丸窓の半角
@functools.lru_cache(None)
def wbody(): az, el = math.radians(CK[0][5]), math.radians(CK[0][4]); d = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); return spin()[int(C0 * SPR)].T @ d      # 玉の窓の場所：昇降機で上がる間、カメラの方を向く
def wdir(c): c = c % TT * SPR; i = int(c); u = c - i; Q_ = spin(); v = (Q_[i] * (1 - u) + Q_[min(i + 1, len(Q_) - 1)] * u) @ wbody(); return v / np.linalg.norm(v)
TGC = sorted([S3 + 1.5 + 1.125 * k for k in range(12)] + [S3 + 6.5625, S3 + 11.0625])      # すべり台の音板（玉がそこを通る時刻）
BR_, BYC, BLL = .150, .245, .43      # 鈴の半径、道の上の高さ（玉とぶつかる高さ）、つり下げの長さ
def _bell(tt): p = bpos(tt); d = (bpos(tt + .02) - bpos(tt - .02)) * V3(1, 0, 1); d /= np.linalg.norm(d); w = np.cross(d, Y3); return p, d, w / np.linalg.norm(w)
@functools.lru_cache(None)
def bell_at(k):   # 鈴の場所：玉が鈴に触れるのが、ちょうど TGC の時刻になる所
    tg = TGC[k]; lo, hi = tg, tg + .15
    for _ in range(40):
        m = (lo + hi) / 2; p, d, w = _bell(m); lo, hi = (m, hi) if np.linalg.norm(bpos(tg) - p - Y3 * BYC) < RBL + BR_ else (lo, m)
    return (*_bell(hi), k)
def swing(e, k):   # 触れてから e 秒の振れ角。玉に押されている間は球どうしの接触から、離れたあとは減衰する振り子
    p, d, w, _ = bell_at(k); tm, te = _rel(k); e = max(e, 0)
    if e < te: return _push(k, e)
    q = e - te; return tm * math.exp(-q / .55) * math.cos(9.5 * q) * (1 - sm((q - 2.0) / .7))
def _push(k, e):   # 玉にめりこまない、いちばん小さい振れ角
    p, d, w, _ = bell_at(k); r = bpos(TGC[k] + e) - p; g = np.linspace(0, .9, 361); C = np.sin(g)[:, None] * BLL * d + (BYC + BLL * (1 - np.cos(g)))[:, None] * Y3; ok = np.linalg.norm(C - r, axis=1) >= RBL + BR_ - 1e-4; fwd = C @ d > r @ d; a = np.where(ok & (fwd | (np.arange(361) == 0) & (e < 1e-3)))[0]; return float(g[a[0]]) if len(a) else .9
@functools.lru_cache(None)
def _rel(k):   # 玉の真上まで押し上げられて、離れる時（振れ角がいちばん大きい時）
    E_ = np.arange(0, .16, .002); T_ = []; best = 0
    for e in E_:
        a = _push(k, e); p, d, w, _ = bell_at(k); r = bpos(TGC[k] + e) - p; x, y = BLL * math.sin(a) - r @ d, BYC + BLL * (1 - math.cos(a)) - r @ Y3
        if x < .02 or a >= .89 or y > .9999 * (RBL + BR_): return best, float(e)
        best = a
    return best, float(E_[-1])
KEYS = [.375 + .75 * k for k in range(10)]              # 色のついた鍵
def machine(b, t, lod=2, odd=0):
    t = t + C0; ps = ang(t); full = lod == 2; seg = 1 if full else 3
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
            a = k * TAU / 4; d = dirv(a); b.rod(d * 5.05 - Y3 * 2.2, d * 5.05 + Y3 * 1.7, .045, WAL); b.rod(d * 5.05 + Y3 * 1.7, d * 1.06 + Y3 * (YL1 + .45), .028, GRN)
            for m_ in range(4):
                x = ((a - AE) / TAU % 1 + m_) / TURN
                if .02 < x < .84: q = sl_pos(x) - Y3 * .30; yy = q[1]; b.rod(q, d * (5.05 + (1.06 - 5.05) * (yy - 1.7) / (YL1 + .45 - 1.7)) + Y3 * yy, .022, GRN)
            b.end()
        for k, tg in enumerate(TGC):
            p, d, w, _ = bell_at(k); e = per(t, 3.0, tg % 3.0); th = swing(e, k); pv = p + Y3 * (BYC + BLL); dn = -Y3 * math.cos(th) + d * math.sin(th); c_ = pv + dn * BLL; L = .30
            for s_ in (1, -1): b.rod(p + w * s_ * L - Y3 * .16, pv + w * s_ * L, .016, BRS)
            b.rod(pv + w * L, pv - w * L, .016, BRS); b.rod(pv, c_ - dn * BR_, .012, BLK); b.ring(c_ - dn * (BR_ + .012), tuple(w), .028, .010, GOLD); b.ball(c_, BR_, GOLD, em_(e, .20, .30)); b.ring(c_, tuple(dn), BR_, .010, GOLD); b.box(c_ + dn * BR_ * .93, (.012, .016, BR_ * .62), BLK, u=tuple(d * math.cos(th) + Y3 * math.sin(th)), v=tuple(dn), r=.006); b.end()
            if k % 4 == 3: b.end()
        b.end()
    b.cyl(-Y3 * 2.62, -Y3 * 2.32, 6.75, (.86, .85, .84, .25, 0), rr=.12); b.end()      # 雪の床
    for k in range(NBALL):
        c = t + 3 * k; q = bpos(c); n = wdir(c); b.ball(q, RBL, BALL); b.ring(q + n * RBL * math.cos(WIN), tuple(n), RBL * math.sin(WIN) * 1.02, .0125, GOLD); b.ring(q - n * RBL * .12, tuple(n), RBL * .985, .0085, GOLD); (k % 3 == 2) and b.end()
    b.end()
rgo = lambda t: -wom * t                                      # 外の輪の角
@functools.lru_cache(None)
def ph0(): return (AE - ang(S2)) % TAU       # 玉がねじの下に来た時、ねじの面がそこにある
# 入れ子：この機械まるごとが、一回り大きい同じ機械の「玉0」（ガラス玉）の中にある
RG_, YG = 26.0, 6.5; SC = RG_ / RBL; CG = Y3 * YG
def world(t, D, X, Wpx):
    k = 4 / D; b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; machine(b, t); Q.FL = FL; p = Q.place(b, -X * k, k, D); u = p[:, 0] == 7; p[u, 17] /= k; u = p[:, 0] == 1; p[u, 9] = np.maximum(p[u, 9], (.8 if D < 150 else .3) * 4 / (FL * Wpx)); return p, np.array(b.g, np.int32), np.array(b.m, np.float32)
def ease(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)
# カメラ：時刻, 玉への寄り(1＝玉を追う), 中心の高さ, 距離, 上向き°, 横°（玉の向きから）
CK = [(0, 1, 0, 8.5, 9, 45), (2.4, 1, 0, 5.6, 11, 40), (5.6, .93, 12, 9.0, 13, 50), (8.5, .9, 11, 11.5, 15, 72), (13, .88, 8, 12.5, 19, 118), (18, .86, 5, 13, 27, 170), (22.0, .8, 1, 10.5, 40, 206), (24.4, .8, .3, 8.5, 44, 220), (26.0, .95, .3, 6.5, 28, 224), (27.2, 1, .3, 5.2, 16, 221), (29.2, 1, .6, 6.2, 20, 198), (31.2, 1, .6, 8.6, 27, 163), (33.4, .5, 4, 23, 27, 122), (35.2, .2, 6, 31, 22, 98), (37.6, .4, 5, 24, 19, 74), (39.8, .9, 3, 12, 13, 56), (42.0, 1, 0, 5.2, 10, 48), (48, 1, 0, 8.5 / SC, 9, 45)]
def camera(t):
    t = t % TT; K = np.array(CK, float); T_ = K[:, 0]; V = K[:, 1:].copy(); V[:, 2] = np.log(V[:, 2]); n = len(K); S = np.diff(V, axis=0) / np.diff(T_)[:, None]; dT = np.diff(T_); M_ = np.zeros_like(V)
    for i in range(n): a, c = S[(i - 1) % (n - 1)], S[i % (n - 1)]; ha, hc = dT[(i - 1) % (n - 1)], dT[i % (n - 1)]; w1, w2 = 2 * hc + ha, hc + 2 * ha; ok = a * c > 0; M_[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, c, 1)), 0)
    M_[[0, -1], :2] = 0; i = min(n - 2, max(0, int(np.searchsorted(T_, t, "right") - 1))); h = dT[i]; u = (t - T_[i]) / h; v = (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M_[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M_[i + 1]
    p = smooth()[int(round((t + C0) * FPS)) % NF]; X = p * v[0] + Y3 * v[1] * (1 - v[0]) + (p - CG) / SC * ease((t - 43.5) / 4.4); return math.radians(v[4]), math.radians(v[3]), math.exp(v[2]), X
@functools.lru_cache(None)
def smooth(): P = np.array([bpos(i / FPS) for i in range(NF)]); w = np.hanning(43); w /= w.sum(); E_ = np.concatenate([P[-21:], P, P[:21]]); return np.stack([np.convolve(E_[:, k], w, "valid") for k in range(3)], 1)
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS)); O.camt = camt
def setup(t, az, el, D, X, W_):
    p, g, mt = world(t, D, X, W_); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); F = -Fd; R_ = np.cross(F, Y3); R_ /= np.linalg.norm(R_); return 4 / D, mt, p, g, Fd * 4, F, R_, np.cross(R_, F)
def _lab(im, W_):
    if W_ != W: return im
    import enaccent as EA; from PIL import Image, ImageDraw; p = Image.fromarray(im); EA.draw(ImageDraw.Draw(p, "RGBA"), W, top="MERRY CHRISTMAS", bottom=None, jolt=None, ytop=150); return np.asarray(p)
def frame(fi, W_=W, H_=H):
    t = (fi % NF) / FPS; az, el, D, X = camt(fi % NF); return _lab(O.post(fi, *view(t, az, el, D, X, W_, H_), W_, H_), W_)
def view(t, az, el, D, X, W_, H_, depth=0):   # 外の世界を描き、玉0の丸窓から見える所だけ中の世界に置きかえる（中の世界も同じ機械。大きさは 1/SC）
    f = FL * W_; k = 4 / D; q0 = bpos(t + C0); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); inside = np.linalg.norm(X + Fd * D - q0) < RBL; inn = lambda: view(t, az, el, D * SC, CG + (X - q0) * SC, W_, H_, 1)
    if inside and depth == 0: return inn()
    col, dep, E, F, R_, U = base(t, az, el, D, X, W_, H_); yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); R = RBL * k
    for j in range(NBALL):
        c = (bpos(t + C0 + 3 * j) - X) * k; n = wdir(t + C0 + 3 * j); v = c - E; z = v @ F
        if z < R * .3 or n @ v > 0: continue
        if np.linalg.norm(v) <= R * 1.0: continue
        rp = R / max(z - R * .999, 1e-3) * f if j == 0 else R / z * f; cx, cy = W_ / 2 + v @ R_ / z * f, H_ / 2 - v @ U / z * f; m = rp * 1.6 + 3 if j else (rp + 3) * 3; x0, x1, y0, y1 = [int(a) for a in (max(0, cx - m), min(W_, cx + m), max(0, cy - m), min(H_, cy + m))]
        if x1 <= x0 or y1 <= y0: continue
        s_ = slice(y0, y1), slice(x0, x1); dr = F + ((xx[s_] + .5 - W_ / 2) / f)[..., None] * R_ - ((yy[s_] + .5 - H_ / 2) / f)[..., None] * U; dr /= np.linalg.norm(dr, axis=-1, keepdims=True)
        # 窓のふちの円板の面と交わる点が、円の中にあるか
        cc = c + n * R * math.cos(WIN); de = dr @ n; tt = ((cc - E) @ n) / np.where(np.abs(de) < 1e-6, -1e-6, de); rad = np.linalg.norm(E + dr * tt[..., None] - cc, axis=-1); rw = R * math.sin(WIN); px = np.maximum(tt, 1e-4) / f / np.maximum(-de, .05); cov = np.clip((rw - rad) / px + .5, 0, 1) * (tt > 0) * (de < 0) * (dep[s_] > (lambda q: q - np.sqrt(np.maximum(q * q - (v @ v - R * R), 0)))(dr @ v) - R * .035)
        if not (cov > 0).any(): continue
        rpx = R / z * f / (W_ / W); w_in = sm((rpx - 24) / 22) if j == 0 and depth == 0 else 0; bg = np.array(O.BG) * .97
        cw = np.broadcast_to(bg, (*cov.shape, 3)).astype(np.float32); dw = np.full(cov.shape, 30.0, np.float32)
        if w_in > 0: ci, di = inn(); cw = cw * (1 - w_in) + ci[s_] * w_in; dw = di[s_]
        o = col[s_]; o[:] = o * (1 - cov[..., None]) + cw * cov[..., None]; dd = dep[s_]; dd[:] = np.where(cov > .5, dw if w_in > .5 else tt, dd)
    return col, dep
@functools.lru_cache(None)
def flakes_(): r = np.random.default_rng(12); n = 900; a = r.random(n) * TAU; q = np.sqrt(r.random(n)) * 9.6; return q * np.sin(a), q * np.cos(a), r.random(n), r.integers(2, 5, n), r.random(n) * TAU, .020 + .026 * r.random(n)
def snow(col, dep, t, D, X, k, E, F, R_, U, f, W_, H_):   # 雪（48秒で元の位置へ）
    x, z, h, n, w, r = flakes_(); top = np.full(len(x), 17.0); bot = np.where(np.hypot(x, z) < 6.7, -2.3, -5.0); y = top - ((h + n * t / TT) % 1) * (top - bot); P = np.stack([x + .25 * np.sin(TAU * 6 * t / TT + w), y, z + .25 * np.cos(TAU * 5 * t / TT + w)], 1)
    for kk, off, al in [(k, -X * k, 1 - sm((D - 70) / 70))]:
        if al < .01: continue
        q = P * kk + off - E; zz = q @ F; ok = zz > .35; q, zz, rr = q[ok], zz[ok], r[ok] * kk; sx, sy = W_ / 2 + q @ R_ / zz * f, H_ / 2 - q @ U / zz * f; dl = np.linalg.norm(q, axis=1)
        for a, b_, d_, rp in zip(sx, sy, dl, rr / zz * f):
            rp = min(max(rp, .55 * W_ / W), 26 * W_ / W); m = int(rp * 1.6 + 2); i, j = int(a), int(b_)
            if not (m < i < W_ - m and m < j < H_ - m): continue
            yy, xx = np.mgrid[j - m:j + m + 1, i - m:i + m + 1]; g = np.clip(rp - np.hypot(xx + .5 - a, yy + .5 - b_) + .5, 0, 1) if rp < 6 * W_ / W else .7 * np.clip((rp * 1.15 - np.hypot(xx + .5 - a, yy + .5 - b_)) / (rp * .6), 0, 1); g = (g * (dep[j - m:j + m + 1, i - m:i + m + 1] > d_) * al * .92)[..., None]; o = col[j - m:j + m + 1, i - m:i + m + 1]; o[:] = o * (1 - g) + np.array([1.75, 1.75, 1.78]) * g
def base(t, az, el, D, X, W_, H_):
    k, mt, p, g, E, F, R_, U = setup(t, az, el, D, X, W_); f = FL * W_; pr = p.astype(np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); fp = O.ptr; lib.set_env(0, ctypes.c_float(6.0), ctypes.c_float(14.)); lib.render(fp(col), fp(dep), W_, H_, fp(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, fp(mt), fp(cam), fp(O.BG)); snow(col, dep, t, D, X, k, E, F, R_, U, f, W_, H_); return col, dep, E, F, R_, U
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
    az, el, D, X = camera(t); D = D if t % TT < 40 else 8; far = sm((D - 14) / 16); c = (t + C0) % TT; f = lambda a, b: sm((c - a + 1.2) / 1.2) * (1 - sm((c - b) / 1.6)); st = dict(A=max(f(0, S1), 1 - sm((TT - c) / 1.2)), S=f(S1, S3), E=f(S3, S4), D=f(S4, TT)); g = {k: .34 + .5 * v + .2 * far for k, v in st.items()}; g['E'] = .92 + .18 * st['E']; g.update(L=.8 + .3 * far, T=.85, P=.5 + .5 * far, X=.15 + .85 * far); return g
# 音：画面にある物だけが鳴る。出どころの位置で、カメラからの近さと左右が変わる（伴奏の和音や持続音は足さない）
def sound(path):
    SR = O.SR; n = int(TT * SR); y = np.zeros((n, 2)); rg = np.random.default_rng(3); la = O.ladder; tt = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    cams = []
    for i in range(int(TT * 20)):      # 玉の中に入ったあとは、中の世界のカメラで聞く（遠くから近づく）
        az, el, D, X = camera(i / 20); q0 = bpos(i / 20 + C0); E = X + V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)) * D; cams.append((az, el, min(D * SC, 90), CG + (X - q0) * SC) if np.linalg.norm(E - q0) < RBL else (az, el, D, X))
    def place(P, t):   # 距離で小さく、左右の位置で振る
        az, el, D, X = cams[int((t % TT) * 20) % len(cams)]; D = max(D, 3.0); E = X + V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)) * D; d = np.linalg.norm(P - E); R_ = V3(math.cos(az), 0, -math.sin(az)); return 1 / (1 + (d / 8.0) ** 1.6), .5 + .38 * max(-1, min(1, (P - X) @ R_ / (D * .3)))
    def put(t, x, g, pan): i = (np.arange(len(x)) + int(round((t % TT) * SR))) % n; np.add.at(y[:, 0], i, x * g * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * g * math.sin(pan * math.pi / 2))
    bp = lambda x, lo, hi: np.fft.irfft(np.fft.rfft(x) * (lambda f: 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4))(np.fft.rfftfreq(len(x), 1 / SR)), len(x))
    def tick(lo, hi, dc, dur=.06): t = tt(dur); x = bp(rg.normal(0, 1, len(t)), lo, hi) * np.exp(-t / dc); return x / np.abs(x).max()
    @functools.lru_cache(None)
    def bell(m):   # 金属の鈴：球の殻の響き ＋ ぶつかった音
        t = tt(2.0); f = hz(m); x = sum(a * np.sin(TAU * f * r * t + q) * np.exp(-t / d) for r, a, d, q in ((1, 1, .75, 0), (1.003, .35, .60, 1), (2.01, .42, .40, .5), (2.98, .20, .24, 2), (4.32, .16, .14, 1), (6.1, .10, .07, 0))); x *= 1 - np.exp(-t / .0008); return x / np.abs(x).max()
    def rattle():   # 鈴の中の粒：揺れるたびにシャンと鳴る
        t = tt(1.5); x = np.zeros(len(t))
        for h in range(5):
            for _ in range(5): t0 = .006 + h * .165 + rg.random() * .05; i = int(t0 * SR); u = t[:len(t) - i]; f = rg.uniform(5200, 9800); x[i:] += np.sin(TAU * f * u) * np.exp(-u / .022) * .8 ** h * math.exp(-t0 / .5) * rg.uniform(.4, 1)
        return x / np.abs(x).max()
    @functools.lru_cache(None)
    def wood(m, dc): t = tt(.9); f = hz(m); x = sum(a * np.sin(TAU * f * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, dc), (3.0, .32, dc * .32), (6.2, .14, dc * .12))); x *= 1 - np.exp(-t / .0012); return x / np.abs(x).max()
    def clunk(): t = tt(.25); x = sum(a * np.sin(TAU * f * t + q) * np.exp(-t / d) for f, a, d, q in ((310, 1, .035, 0), (742, .7, .028, 1), (1630, .5, .018, 2), (2870, .35, .012, 0))); x[:int(.06 * SR)] += tick(600, 5000, .006) * .7; return x / np.abs(x).max()
    mel = {}; b_ = 0
    for q, d in MEL: mel[round(b_ * 2)] = (NM[q], d); b_ += d
    pwk = (D1 - .22) / 84; nev = 0
    for n_ in range(16):
        T = n_ * 3.0
        for k, tg in enumerate(TGC):      # 鈴：玉が触れた瞬間
            t = T + tg % 3; g = round((t % 24) / .1875); P = bell_at(k)[0] + Y3 * BYC; a, pan = place(P, t); G = .42 + 1.5 * a; put(t, tick(2500, 9000, .004), .20 * G, pan); put(t, rattle(), .20 * G, pan); nev += 1
            if g in mel: m, d = mel[g]; put(t, bell(m), (.62 if d >= 2 else .52) * G, pan); put(t, bell(m + 12), .10 * G, pan)
            elif (g % 2) == 0: put(t, bell(la(ch_(t), 62, 5)[(g // 2) % 3 + 1]), .10 * G, pan)
        for k, x in enumerate(KEYS):      # 金の鍵：玉がのった瞬間
            t = T + x % 3; P = ring_pos(x); a, pan = place(P, t); G = .30 + 1.7 * a; put(t, wood(la(ch_(t), 57, 7)[(k * 2) % 7] + 0, .20), .30 * G, pan); put(t, tick(700, 3000, .006), .10 * G, pan); nev += 1
        for h in range(4):      # 円盤：ピンが溝に入って、玉をとなりへ渡す
            t = T + (S4 + .75 * h) % 3; P = dirv(P0 + h * TAU / 4) * AD + Y3 * YB; a, pan = place(P, t); G = .34 + 1.6 * a; put(t, clunk(), .20 * G, pan); c = ch_(t); put(t, wood(O.ROOT[c] + (0, 12, 7, 12)[int(round((t % 3) / .75)) % 4], .42), .52 * G, .5 + (pan - .5) * .4); nev += 1
        for c0, m, lo in ((S5, 0, 1), (0, 12, 1), (S1, 0, 0), (S2, 12, 0), (S3, 0, 0)):      # 腕が受け取る・鍵盤に置く、レールとねじへの乗り移り
            t = T + c0 % 3; a, pan = place(bpos(c0), t); G = .25 + 1.7 * a; put(t, tick(350, 1600, .012) if lo else tick(1200, 5200, .008), .16 * G, pan); put(t, wood(62 + m, .05), .12 * G, pan); nev += 1
        for i in range(84):      # 白い鍵：玉が1枚ずつ踏んでいく、小さい木の音
            x = .16 + pwk * (i + .5); t = T + x % 3; a, pan = place(ring_pos(x), t); put(t, tick(500 + 9 * i, 1500 + 16 * i, .007, .04), .085 * a ** 1.2 * 2.2, pan)
        for i in range(32): t = T + i * 3 / 32; a, pan = place(-Y3 * 1.4, t); put(t, tick(1800, 6000, .003, .02), .022 * (.3 + 1.5 * a), pan)      # 歯車
    # 転がる音：玉ごと。速さと、カメラからの近さで変わる
    step = 480; m_ = n // step
    for kind, lo, hi, g0 in (("rail", 500, 4200, .36), ("key", 160, 1100, .20)):
        for k in range(NBALL):
            env = np.zeros((m_ + 1, 2))
            for i in range(m_ + 1):
                t = i * step / SR; c = (t + C0 + 3 * k) % TT; on = (S1 < c < S2 or S3 < c < S4) if kind == "rail" else c < S1
                if on: v = np.linalg.norm(bpos((c + .01) % TT) - bpos(c)) / .01; a, pan = place(bpos(c), t); g = min(v, 8) / 5 * a ** 1.3 * (1 + .30 * math.sin(TAU * v / (.15 * TAU) * c)); env[i] = g * math.cos(pan * math.pi / 2), g * math.sin(pan * math.pi / 2)
            x = bp(rg.normal(0, 1, n), lo, hi); x /= x.std(); ti = np.arange(n) / step; y += np.stack([x * np.interp(ti, np.arange(m_ + 1), env[:, j]) for j in (0, 1)], 1) * g0 * .5
    L = int(1.6 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .32)[:, None]; F_ = np.fft.rfft(y, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F_ * (1 / (1 + (fr / 4500) ** 2) * (fr > 160))[:, None], n, axis=0); y += wet * (.16 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y /= np.abs(y).max()
    for k in range(4):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); r = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(r.split("I:")[1].split()[0])
        if k < 3: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .55, np.sign(y) * (.55 + .28 * np.tanh((np.abs(y) - .55) / .28)), y)
    os.remove(path + ".f32"); m = y.mean(1); print(" ".join(r.split()), "出来事", nev, "3秒ごとdB", [round(20 * math.log10(np.sqrt((m[i * 3 * SR:(i + 1) * 3 * SR] ** 2).mean())), 1) for i in range(16)], "つなぎ", round(float(np.abs(y[0] - y[-1]).max()), 4))
def check():
    print("手渡しの切れ目の飛び", [float(np.linalg.norm(bpos(x + 1e-6) - bpos(x - 1e-6)).round(5)) for x in (S1, S2, S3, S4, S5, TT)], "玉どうし", round(min(np.linalg.norm(bpos(t + 3 * i) - bpos(t + 3 * j)) for t in np.arange(0, 3, .1) for i in range(16) for j in range(i)), 2))
    seg = dict(鍵盤=(0, S1), 渡し=(S1, S2), ねじ=(S2, S3), すべり台=(S3, S4), 円盤=(S4, S5), 腕=(S5, TT)); Z = {k: np.array([bpos(c) for c in np.arange(a + .02, b_, .04)]) for k, (a, b_) in seg.items()}; ks = list(Z)
    for i in range(6):
        for j in range(i):
            d = np.linalg.norm(Z[ks[i]][:, None] - Z[ks[j]][None], axis=2); ca = np.arange(len(Z[ks[i]])) * .04 + seg[ks[i]][0]; cb = np.arange(len(Z[ks[j]])) * .04 + seg[ks[j]][0]; gap = np.abs(ca[:, None] - cb[None]); gap = np.minimum(gap, TT - gap); d = np.where(gap < .8, 9, d); a = np.unravel_index(d.argmin(), d.shape); d.min() < .9 and print("  道どうしが近い", ks[j], ks[i], d.min().round(2), Z[ks[i]][a[0]].round(1))
    print("玉の向き 1周の後のずれ", np.abs(spin()[-1] - spin()[0]).max(), "すべり台で転がる回数", round(float(tab(1)[1][-1] / .15 / TAU), 1)); print("鈴：触れた時の球の距離", [round(float(np.linalg.norm(bpos(TGC[k]) - (bell_at(k)[0] + Y3 * BYC))) - RBL - BR_, 3) for k in range(len(TGC))])
    mg = [min(np.linalg.norm(bpos(TGC[k] + e) - (bell_at(k)[0] + Y3 * (BYC + BLL) + (-Y3 * math.cos(swing(e, k)) + bell_at(k)[1] * math.sin(swing(e, k))) * BLL)) - RBL - BR_ for e in np.arange(0, .4, .004)) for k in range(len(TGC))]; print("鈴に玉がめりこむ量", round(float(min(mg)), 4), "押される角", [round(math.degrees(_rel(k)[0])) for k in range(len(TGC))], "触れている秒", [round(_rel(k)[1], 3) for k in range(len(TGC))])
    q, r = camera(0), camera(TT - 1e-7); print("入れ子のつなぎ目 向き", math.degrees(r[0] - q[0]), math.degrees(r[1] - q[1]), "距離の比", r[2] * SC / q[2], "見る点のずれ", np.abs(CG + (r[3] - bpos(TT - 1e-7 + C0)) * SC - q[3]).max(), "倍率", SC)
    a = O.post(0, *view(0, *camera(0), 216, 384), 216, 384).astype(int); b_ = O.post(0, *view(TT - 1e-7, *camera(TT - 1e-7), 216, 384), 216, 384).astype(int); print("最後の次のコマと最初のコマの絵の差（平均）", np.abs(a - b_).mean().round(3), "最大", np.abs(a - b_).max())
def _pv(i): cv2.imwrite(f"/tmp/pv4/{i:05d}.jpg", frame(i, *((216, 384) if len(sys.argv) > 3 else (360, 640)))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]; [os.remove(f"{BD}/{f}") for f in os.listdir(BD) if f.startswith("s") and f.endswith(".png")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2))
    elif c == "check": check()
    elif c == "audio": sound(f"{BD}/a.wav")
    elif c == "part": O.frame, O.NF = frame, NF; O.part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif c == "prev":
        from multiprocessing import Pool; os.makedirs("/tmp/pv4", exist_ok=True); st = int(sys.argv[2])
        with Pool(2) as p: p.map(_pv, [i for i in range(int(sys.argv[4]), NF, st) if not os.path.exists(f"/tmp/pv4/{i:05d}.jpg")], 1)
