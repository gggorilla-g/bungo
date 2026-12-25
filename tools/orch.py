# orch.py — KINETIC ORCHESTRA（12/25）。1080x1920・60コマ・48秒ループ。計算は orch_phys.py、描画は hyper.c、部品は theone4 の流用
#   python3 tools/orch.py check|audio|stills t,t|prev step|part a b out
import os, sys, math, subprocess, functools, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import theone2 as O
from theone2 import B, Q, geneva9, chain, WAL, BRS, GOLD, COP, BLK, IVO, SAF, em_, W, H, FPS, FL
from orch_phys import *
import orch_phys as P
BD = O.BD = Q.BD = "build_orch"; os.makedirs(BD, exist_ok=True); SLOW = 4 / 3; NF = int(FPS * 48 * SLOW)      # 機械の48秒を64秒かけて見せる（＝機械が1.78倍大きいのと同じ動き）
GRN, RED, BALL, SNOW = (.018, .17, .065, .80, 0), (.36, .022, .022, .84, 0), (.80, .045, .025, .88, 0), (.86, .85, .84, .25, 0)
gen = lambda t, k: O.gen(t + (P0 - 0) / TAU * 3 - 19.5 % 3, k)      # O.gen の軸の角は 2πt/3。こちらは P0 ＋ 2π(t−19.5)/3
vib = lambda e, a=.035, f=17, d=.09: a * math.exp(-e / d) * math.cos(TAU * f * e) if e < .7 else 0.0
# ---- 打ち出し口：外周の突起 → ころ → 腕 → 板
R0, YCAM, HL = 9.30, -1.74, .66; AF = AL + TAU / 32          # 外周、高さ、突起の高さ、ころの向き（板と板の中間）
def lobe(x):   # 突起の形（x＝当たる時刻からの秒。3秒で1つ）
    x = (x + 1.5) % 3 - 1.5
    if x < -1.15 or x > .62: return 0.0
    if x < 0: u = 1 + x / 1.15; return .86 * u * u
    if x < .10: return .86 + .14 * sm(x / .10)
    return 1 - sm((x - .10) / .52)
ROLL = lambda t: HL * lobe(t)
YPV, UPV, LR, LH = -.42, 10.12, 1.32, .80                     # 腕の支点（高さ、半径）、ころまで、槌まで
RR_ = .17; LIN = UPV - (R0 + RR_)      # ころの半径、ころが支点より内側にある長さ
def arm_a(t):   # ころが突起の面にちょうど触れる腕の角
    a = 0.0
    for _i in range(12): a += (ROLL(t) - LR * math.sin(a) - LIN * (1 - math.cos(a))) / (LR * math.cos(a) + LIN * math.sin(a))
    return a
def rock(t, n):   # 板 n の傾き：叩かれた瞬間に先が上がり、腕が下がるともどって、ふるえて止まる
    e = (t - 3 * n) % 48
    if e > 47.98: return 0.0
    a = .105 * (min(1, e / .035) if e < .10 else (1 - sm((e - .10) / .30))); return a + (.012 * math.exp(-e / .25) * math.cos(TAU * 13 * e) if e < 1.5 else 0)
# ---- 鈴の槌：玉が押す → 曲がった腕の先が外へ → 籠の鈴
BR_, L1, L2, OFF, RHO, THS = .235, .40, .34, .07, .149, rad(13)
@functools.lru_cache(None)
def _theta(k):   # 玉の通過に対する腕の角（0.002秒きざみ）。c は鈴の時刻からの差
    f = lambda tt: (lambda p, d: (p, d / np.linalg.norm(d)))(bpos(tt), (bpos(tt + .02) - bpos(tt - .02)) * V3(1, 0, 1)); g = np.linspace(0, .95, 381); E_ = np.arange(-.25, .30, .002)
    def run(sh):
        p, d = f(BC[k] + sh); u = np.cross(Y3, d) if np.cross(Y3, d) @ p * 1 > 0 else -np.cross(Y3, d); out = []; done = False
        for e in E_:
            r = bpos(BC[k] + e) - p; s, o = r @ d, r @ u; X, Yp = L1 * np.sin(g), OFF + L1 * (1 - np.cos(g)); ok = np.hypot(X - s, Yp - o) >= RHO; front = X > s
            i = np.where(ok & front)[0]
            if done or s - RHO > 0 and not len(i): done = True; out.append(None); continue
            a = float(g[i[0]]) if len(i) else None
            if a is None or (out and out[-1] is not None and a > .9): done = True; out.append(None); continue
            if math.hypot(L1 * math.sin(a) - s, OFF + L1 * (1 - math.cos(a)) - o) > RHO + .02 and s > .02: done = True; out.append(None); continue
            out.append(a)
        return p, d, u, out
    lo, hi = 0.0, .20
    for _q in range(9):
        m = (lo + hi) / 2; _p, _d, _u, th = run(m); v = th[int(round(.25 / .002))]; v = 9 if v is None else v; lo, hi = (m, hi) if v > THS else (lo, m)
    p, d, u, th = run((lo + hi) / 2); n = next((i for i, a in enumerate(th) if a is None), len(th)); return p, d, u, np.array([a for a in th[:n]]), E_[:n]
def theta(k, e):   # e＝鈴の時刻からの秒（−1〜2）
    p, d, u, th, E_ = _theta(k)
    if e <= E_[-1]: return float(np.interp(e, E_, th, left=0))
    q = e - E_[-1]; return th[-1] * math.exp(-q / .16) * max(-.12, math.cos(10 * q))
@functools.lru_cache(None)
def bellpos(k): p, d, u, th, E_ = _theta(k); return p + d * L2 * math.cos(THS) + u * (OFF + L1 + L2 * math.sin(THS) + .055 + BR_) + Y3 * .10
def bellsw(k, e):   # 鈴の外への振れ（長さ）
    if e < 0: return 0.0
    p, d, u, th, E_ = _theta(k); f = lambda x: max(0, L2 * (math.sin(theta(k, x)) - math.sin(THS))); i = int(np.argmax(th)); em = max(0.0, float(E_[i])); m = f(em)
    return f(e) if e < em else m * math.exp(-(e - em) / .55) * math.cos(9 * (e - em)) * (1 - sm((e - em - 2) / .8))
# ---- 転がりの向き
SPR = 240
from theone4 import _rot
@functools.lru_cache(None)
def spin():
    n = int(TT * SPR); Qs = np.zeros((n + 1, 3, 3)); q = np.eye(3); Z = [bpos(min(i / SPR, TT - 1e-9)) for i in range(n + 1)]
    for i in range(n + 1):
        Qs[i] = q
        if i == n: break
        c = (i + .5) / SPR; v = Z[i + 1] - Z[i]; w = np.zeros(3)
        if C_FLY < c < C_L0 or C_L1 <= c < C_S1 or c >= C_K2e + T_XF: w = np.cross(Y3, v) / .15
        elif C_K1 <= c < C_K2e: w = np.cross(Y3, v) / RBL
        elif C_A1 <= c < C_K1 or c < C_FLY or C_K2e <= c < C_K2e + T_XF: h = v * V3(1, 0, 1); w = np.cross(Y3, h) / .28      # 空中ではゆっくり回る
        elif C_S1 <= c < C_W1: w = -Y3 * 0
        q = _rot(w) @ q
    vee = lambda M: (lambda a: np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / (2 * math.sin(a)) * a)(math.acos(max(-1, min(1, (np.trace(M) - 1) / 2))))
    i0, i1 = int((C_L0 + .1) * SPR), int((C_L1 - .2) * SPR); A = Qs[i0].copy(); Fe = Qs[-1] @ A.T; G = vee(Fe.T @ A.T)
    for i in range(i0, n + 1): Qs[i] = (Qs[i] @ A.T) @ _rot(G * sm((i - i0) / (i1 - i0))) @ A
    return Qs
AX_ = V3(.3, .5, .81) / np.linalg.norm(V3(.3, .5, .81))
def bdir(c): c = c % TT * SPR; i = int(c); u = c - i; S = spin(); v = (S[i] * (1 - u) + S[min(i + 1, len(S) - 1)] * u) @ AX_; return v / np.linalg.norm(v)
def ball(b, q, n, full):
    b.ball(q, RBL, BALL)
    if not full: return
    for s in (1, -1): b.ball(q + n * s * .0157, RBL - .012, IVO); b.ring(q + n * s * RBL * .775, tuple(n), RBL * .64, .0085, GOLD)
    b.ring(q, tuple(n), RBL * .99, .0085, GOLD)
def last(p, t): return min((t - h) % TT for h in p["hits"])
POST = [rad(a) for a in (60, 125, 190)]; RPO = 4.95
@functools.lru_cache(None)
def arms():   # すべり台を外から支える柱と、道へのびる腕（道が柱の向きを通る所の全部）
    Pt, _s = sltab(); an = np.unwrap(np.arctan2(Pt[:, 0], Pt[:, 2])); out = []
    for a in POST: out.append([Pt[i] for i in range(120, 2000) if (an[i] - a) // TAU != (an[i - 1] - a) // TAU])
    return out
def machine(t, D):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; ps, tb = psi(t), tab(t); near = D < 17; mid = D < 34
    # 軸と星
    b.rod(-Y3 * 3.2, Y3 * 12.9, .17, BRS); b.end(); sc = Y3 * 13.3; fr = dirv(ps + 1.571)
    for k in range(5): q = TAU * k / 5; b.cone(sc, Y3 * math.cos(q) + fr * math.sin(q), dirv(ps), .95, .34, .015, 4, .0, GOLD)
    b.ball(sc, .31, GOLD); b.end()
    # 減速：20:80 を2段（3秒 → 12秒 → 48秒）
    I = dirv(rad(35)) * 2.5; b.cone(-Y3 * 2.35, Y3, dirv(ps), .22, .5, .5, 20, .10, GOLD); b.cone(I - Y3 * 2.35, Y3, dirv(-ps / 4 + rad(35) * 1.25 + math.pi + math.pi / 80), .22, 2.0, 2.0, 80, .10, BRS); b.end(); b.cone(I - Y3 * 2.75, Y3, dirv(-ps / 4), .26, .5, .5, 20, .10, GOLD); b.rod(I - Y3 * 3.1, I - Y3 * 2.18, .10, BLK); b.cone(-Y3 * 2.75, Y3, dirv(ps / 16), .22, 2.0, 2.0, 80, .10, COP); b.end()
    b.k0 = len(b.p)
    # 回る台（楽譜）：床の円板、突起のある縁、玉が跳ねる木の胴、鍵盤の受け。細い骨は使わない
    ann = lambda y, h, r1, r0, c: geneva9(b, 7, Y3 * y, Y3, dirv(tb), h, r1, r0, 8, 0, c)
    ann(-1.86, .09, 9.27, .55, IVO); b.end(); pt = 0; ns = 14 if mid else 10
    for k in range(16):
        L_ = [dirv(tb + AF - WT * (3.0 * (j / ns) + 3 * k)) * (R0 + HL * lobe(3.0 * j / ns) - .17) + Y3 * YCAM for j in range(ns + 1)]
        for a, c in zip(L_, L_[1:]): b.rod(a, c, .17, RED)
        b.end()
    ann(-1.77, 2.31, 7.17, 5.36, WAL); b.end(); ann(.98, .035, 8.84, 7.18, WAL); b.end()
    for r, y in ((7.17, .54), (5.36, .54), (8.84, .98)): b.ring(Y3 * y, (0, 1, 0), r, .035, GOLD); b.end()
    for k in range(24): b.ball(dirv(TAU * k / 24 + 1.5 * WT * t) * 8.1 - Y3 * 1.123, .635, GOLD); (k % 4 == 3) and b.end()      # 台と赤い波の間の玉軸受け（2つの速さのまん中で回る）
    b.end()
    n = 0
    for p in plates():
        a = p["ph"] + tb; d = dirv(a); w = dirv(a + math.pi / 2); k = p["kind"]; m = p["m"]; e = last(p, t); y = p["y"]; r = p["r"]
        if k in ("hopA", "hopB"):
            L = .19 - .0022 * (m - 60); dy = -.05 * math.exp(-e / .05) * (e < .5) + vib(e, .012); q = d * r + Y3 * (y - RBL - .022 + dy); hw = .075 if k == "hopB" else .115; b.box(q, (L, .022, hw), GOLD if k == "hopA" else COP, em_(e, .16, .45), u=tuple(d), v=(0, 1, 0), r=.012); rs = max(r, 5.48); mid and b.rod(d * rs + Y3 * .5, d * rs + Y3 * (q[1] - .02), .026, BRS)
        elif k in ("key1", "key2"):
            L = .33 - .0035 * (m - 57) if m else .22; yk = keyy(a, t); q = d * r + Y3 * (yk + vib(e, .010)); b.box(q, (max(.17, min(.36, L)), .026, .165), GOLD if m else SNOW, em_(e, .16, .40) if m else 0, u=tuple(d), v=(0, 1, 0), r=.014)
            if mid: f = d * r + Y3 * (yk - 1.02); b.rod(f, q - Y3 * .03, .022, BRS); near and b.ball(f, .055, BLK)
        elif k == "rocker":
            nn = p["i"]; th = rock(t, nn); wd = .10 + .0085 * (47 - m); inn = 9.72 - .035 * (47 - m) * 0; pv = d * 9.95 + Y3 * .33; ax = d * math.cos(th) + Y3 * math.sin(th); up = -d * math.sin(th) + Y3 * math.cos(th); ln = .62; b.box(pv + ax * (ln - .06), (ln, .030, wd), GOLD, em_(e, .25, .35), u=tuple(ax), v=tuple(up), r=.016); b.rod(pv - w * (wd + .06) - Y3 * .03, pv + w * (wd + .06) - Y3 * .03, .032, BLK); b.rod(pv - Y3 * .05, d * 9.10 - Y3 * 1.80, .075, WAL)
        n += 1
        if n % 7 == 0: b.end()
    b.end()
    b.k1 = len(b.p)
    # 波の輪（24秒で1回転）と、その下の受け
    geneva9(b, 7, Y3 * (YK - RBL - .026 - 1.02 - .055 - .42 - AMPK), Y3, dirv(AK0 + WW * (t - C_K1) + math.pi / 8), .42, 8.88, 7.32, 8, AMPK, RED); b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '中心')]
    # ---- 動かない側：中心の土台、円盤、腕
    b.cyl(-Y3 * 3.3, -Y3 * 3.05, 12.9, SNOW, rr=.10); b.end(); b.cyl(-Y3 * 1.50, -Y3 * 1.36, 5.12, IVO, rr=.04); b.end()
    b.cone(-Y3 * 1.08, Y3, dirv(ps), .20, 1.74, 1.74, 40, .11, GOLD); b.end(); CA = dirv(P1) * ((AD + RA) / 2); RR = (RA - AD) / 2; th = P1 + math.pi - TAU * (t - C_W1) / 3; b.cone(CA - Y3 * 1.08, Y3, dirv(2 * P1 - ps + math.pi + math.pi / 40), .20, 1.74, 1.74, 40, .11, BRS); b.rod(CA - Y3 * 1.3, CA - Y3 * .64, .10, BLK); b.end()
    b.ring(CA - Y3 * .52, (0, 1, 0), RR + .13, .06, WAL); b.end()
    for k in range(40): d = dirv(TAU * k / 40); b.box(CA + d * (RR + .03) - Y3 * .52, (.04, .055, .048), BRS, u=tuple(dirv(TAU * k / 40 + math.pi / 2)), v=(0, 1, 0), r=.01); (k % 8 == 7) and b.end()
    c = CA + dirv(th) * RR / 2; b.rod(CA - Y3 * .68, c - Y3 * .68, .055, BLK); b.cone(c - Y3 * .57, Y3, dirv(2 * P1 - th + math.pi / 20), .10, RR / 2, RR / 2, 20, .06, GOLD); q = dirv(P1) * arm_r(t); b.rod(q - Y3 * .5, q + Y3 * .08, .035, BLK); b.ring(q + Y3 * .10, (0, 1, 0), .085, .018, GOLD); b.end()
    geneva9(b, 9, Y3 * 0, Y3, dirv(ps), .14, DD - 1.86, 2.02, 0, 0, GOLD, DD); b.rod(-Y3 * .14, -Y3 * .14 + dirv(ps) * AD, .085, BLK); b.rod(-Y3 * .14 + dirv(ps) * AD, Y3 * .12 + dirv(ps) * AD, .072, GOLD); b.end()
    for k in range(4): a0 = k * TAU / 4; C = dirv(a0) * DD; geneva9(b, 8, C, Y3, dirv(a0 + math.pi + gen(t, k)), .14, AD - .06, DD - AD - .02, 1.88, .095, GRN if k % 2 else IVO, DD); b.rod(C - Y3 * 1.4, C + Y3 * .1, .10, BLK); b.cyl(C + Y3 * .14, C + Y3 * .20, .22, GOLD); b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '昇降機')]
    # 昇降機：紅白のねじ、案内、音叉
    n = 26 if mid else 14; pit = (YL1 - YL0) / 1.5; m_ = int((YL1 - YL0 + 1.0) / pit * n); f0 = AL - psi(C_L0); LS = [dirv(ps + f0 - TAU * (y - YL0) / pit) * (RX - .12) + Y3 * (y - .25) for y in np.linspace(YL0 - .5, YL1 + .3, m_)]
    for q in range(0, m_ - 1, 3): chain(b, LS[q:q + 4], .095, RED if (q // 3) % 2 else IVO, 0, 8)
    b.end(); b.cyl(Y3 * (YL0 - .9), Y3 * (YL1 + .45), .50, IVO); b.end()
    for s in (.20, -.20): b.rod(dirv(AL + s) * (RX + .15) + Y3 * (YL0 - .2), dirv(AL + s) * (RX + .15) + Y3 * (YL1 + .1), .028, BRS)
    for i, (c, m) in enumerate(FORK):
        q = bpos(c); u = dirv(AL); w = dirv(AL + math.pi / 2); e = per(t, 3.0, c % 3); L = .62 - .018 * (m - 57); bs = q + u * .62 + Y3 * .0 + w * 0; sh = .02 * math.exp(-e / .35) * math.cos(TAU * 14 * e) if e < 2 else 0
        for s in (1, -1): b.box(q + u * (.165 + L) + w * s * (.055 + sh) + Y3 * .12, (L, .030, .024), GOLD, em_(e, .3, .35), u=tuple(u), v=(0, 1, 0), r=.008)
        b.box(q + u * (.165 + 2 * L) + Y3 * .12, (.03, .03, .09), GOLD, 0, u=tuple(u), v=(0, 1, 0), r=.008); b.rod(q + u * (.165 + 2 * L) + Y3 * .12, dirv(AL + .20) * (RX + .15) + Y3 * (q[1] + .12), .022, BRS)
    b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '道')]
    # 道
    def rails(PP, k0, k1, nn, r=.034, c=(BRS, COP), g=False):
        ii = np.linspace(k0, k1, nn).astype(int)
        for s in (1, -1):
            L_ = []
            for i in ii: d = PP[min(i + 4, len(PP) - 1)] - PP[max(i - 4, 0)]; w = V3(d[2], 0, -d[0]); w /= np.linalg.norm(w); L_.append(PP[i] + w * .12 * s - Y3 * .15)
            chain(b, L_, r, c[s < 0], 0, 10)
        if g: chain(b, [PP[i] - Y3 * .32 for i in ii], .13, GRN, 0, 10)
        b.end()
    rails(np.array([entry(s) for s in np.linspace(0, 1, 101)]), 0, 97, 9, g=True); rails(sltab()[0], 0, 2400, 150 if mid else 90, g=True); Pe = extab()[0]; rails(Pe, 0, 1560, 46); chain(b, [Pe[i] - Y3 * .32 for i in np.linspace(0, 1490, 44).astype(int)], .13, GRN, 0, 10); b.end()
    nl = 60
    for q in range(nl):      # 明かり：玉が上を通ると灯る
        tq = (C_S1 - C_L1) * (q + .5) / nl; p = slide(tq); w = p * V3(1, 0, 1); w /= np.linalg.norm(w); e = per(t, 3.0, (C_L1 + tq) % 3); b.ball(p + w * .09 - Y3 * .35, .056, (.95, .40, .08, .5, 0), .10 + em_(e, .4, 1.3)); (q % 8 == 7) and b.end()
    b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '柱')]
    for a, L_ in zip(POST, arms()):
        o = dirv(a) * RPO; b.cyl(o - Y3 * 1.38, o + Y3 * (L_[0][1] - .1), .11, IVO, rr=.05); b.ball(o + Y3 * (L_[0][1] - .02), .17, GOLD)
        for q in L_: b.rod(o + Y3 * (q[1] - .34), q - Y3 * .34, .065, IVO)
        b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '鈴の槌')]
    for k in range(len(BC)):
        p, d, u, th, E_ = _theta(k); e = (t - BC[k] + 1) % 3 - 1; a = theta(k, e); pv = p + u * (OFF + L1) + Y3 * .10; tip = pv + (d * math.sin(a) - u * math.cos(a)) * L1; hm = pv + (d * math.cos(a) + u * math.sin(a)) * L2; b.rod(pv, tip, .024, BRS); b.ball(tip, .040, BLK); b.rod(pv, hm, .030, BRS); b.ball(hm, .060, WAL); b.rod(pv - Y3 * .34, pv + Y3 * .06, .034, BLK); b.rod(pv - Y3 * .34, p + u * .10 - Y3 * .34, .045, GRN)
        er = per(t, 3.0, BC[k] % 3); c0 = bellpos(k); n_ = u * bellsw(k, er) if er < 3 else 0 * u; c = c0 + n_; ft = c0 - Y3 * .62; dn = (c - ft) / np.linalg.norm(c - ft); size = BR_ * (1.12 - .018 * (BM[k] - 76)); b.ball(c, size, GOLD, em_(er, .3, .30)); b.ring(c, tuple(dn), size, .015, GOLD); b.box(c + dn * size * .93, (.014, .018, size * .62), BLK, u=tuple(np.cross(u, dn)), v=tuple(dn), r=.006); b.rod(ft, c - dn * size, .028, GRN); b.rod(ft, p + u * .10 - Y3 * .34, .045, GRN); b.end()
    for i, (c, m) in enumerate(RPL):      # 外周のレールの板
        q = bpos(c); er = per(t, 3.0, c % 3); f = bpos(c + .03) - bpos(c - .03); f[1] = 0; f /= np.linalg.norm(f); w = np.cross(Y3, f); L = .52 - .013 * (m - 66); b.box(q - Y3 * (RBL + .024 + .02 * math.exp(-er / .06)), (L, .024, .13), GOLD, em_(er, .25, .45), u=tuple(w), v=(0, 1, 0), r=.012)
    b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '打ち出し口')]
    # 打ち出し口：ころと腕、受け、待つ玉の道の柱
    u, v = dirv(AL), dirv(AL + math.pi / 2); a = arm_a(t); vf = R0 * math.sin(AF - AL); pv = u * UPV + Y3 * YPV; dn = -Y3 * math.cos(a) + u * math.sin(a) ; ou = u * math.cos(a) + Y3 * math.sin(a); ro = pv + v * vf + dn * LR - ou * LIN; b.rod(pv - v * .28, pv + v * (vf + .2), .055, BRS); b.rod(pv + v * vf, ro, .05, WAL); b.cyl(ro - Y3 * .20, ro + Y3 * .20, RR_, GOLD, rr=.03); b.rod(ro, ro + Y3 * .27, .035, BLK); b.end()
    b.rod(pv, pv + ou * LH, .048, WAL); hd = pv + ou * LH; b.rod(hd, hd + Y3 * HMR(t), .050, BRS); b.ball(hd + Y3 * HMR(t), .072, BLK); b.end()
    b.rod(pv + v * vf * .55, pv + v * vf * .55 + u * .40 - Y3 * 2.65, .085, WAL)
    b.end()
    for s in (1, -1): b.rod(PL + v * s * .098 - Y3 * .135 - u * .10, PL + v * s * .098 - Y3 * .135 + u * .55, .020, BRS); b.rod(PL + v * s * .098 - Y3 * .135 + u * .55, PL + u * .80 - Y3 * .20, .032, BRS)
    b.end()
    b.cyl(PL + u * .82 - Y3 * 3.68, PL + u * .82 - Y3 * .16, .10, IVO, rr=.04)
    for q in np.linspace(.03, .93, 9): p = exitp(q); w = p * V3(1, 0, 1); w /= np.linalg.norm(w); b.cyl(w * (np.linalg.norm(p * V3(1, 0, 1)) + .02) - Y3 * 3.06, w * (np.linalg.norm(p * V3(1, 0, 1)) + .02) + Y3 * (p[1] - .40), .10, IVO, rr=.04)
    b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '玉')]
    for k in range(NB): c = t + 3 * k; ball(b, bpos(c), bdir(c), D < 45); (k % 3 == 2) and b.end()
    for s in range(4): q = shut(s, t); b.ball(q, RBL, GOLD); b.ring(q, (.6, .5, .62), RBL, .009, RED); 
    b.end(); return b
AMPK = .26
keyy = lambda a, t: YK - RBL - .026 + AMPK * (1 - math.cos(8 * (a - AK0 - WW * (t - C_K1))))
@functools.lru_cache(None)
def _hm0(): a = arm_a(0.0); ou = math.cos(a), math.sin(a); return .33 - .030 - .072 + .0 - (YPV + LH * ou[1])
HMR = lambda t: _hm0()
# ---- カメラ：時刻, 玉を追う割合, 注視点（半径, 向き, 高さ）, 距離, 上向き, 横
Ad = 260
CK = [(0, .6, 10.9, Ad, .30, 4.8, 11, 300), (1.2, .85, 7, Ad, 2.4, 9, 13, 302), (3.2, .85, 2, Ad, 3.5, 11.5, 13, 305), (5.8, .9, 0, Ad, 9.5, 11.5, 13, 308), (9, .8, 0, Ad, 9, 14, 16, 310), (13, .75, 0, Ad, 7, 15.5, 22, 312), (16.8, .7, 0, Ad, 4, 16, 34, 314), (19.6, .75, 0, Ad, .6, 14.5, 52, 316), (22.6, .85, 4, 230, .3, 12.5, 48, 318), (25, .9, 5, 240, 1.2, 10.5, 33, 324), (28.6, .95, 5, 330, 1.2, 10.5, 29, 342), (31.5, .92, 7, 20, 1.4, 10.5, 27, 368), (34.6, .8, 6, 60, 1.6, 13, 26, 404), (37.6, .4, 3, 110, 3, 26, 22, 450), (40.6, .08, 0, Ad, 3.9, 55, 20, 505), (43, .25, 2, Ad, 3, 38, 16, 556), (45.2, .75, 8, Ad, 0, 16, 13, 604), (46.7, .85, 10.9, Ad, .2, 7.6, 11, 636), (48, .6, 10.9, Ad, .30, 4.8, 11, 660)]
def camera(t):
    t %= TT; K = np.array(CK, float); T_ = K[:, 0]; V = K[:, 1:].copy(); ca = np.radians(V[:, 2]); V = np.stack([V[:, 0], V[:, 1] * np.sin(ca), V[:, 3], V[:, 1] * np.cos(ca), np.log(V[:, 4]), V[:, 5], V[:, 6]], 1); n = len(K); S = np.diff(V, axis=0) / np.diff(T_)[:, None]; dT = np.diff(T_); M_ = np.zeros_like(V)
    for i in range(n): a, c = S[(i - 1) % (n - 1)], S[i % (n - 1)]; ha, hc = dT[(i - 1) % (n - 1)], dT[i % (n - 1)]; w1, w2 = 2 * hc + ha, hc + 2 * ha; ok = a * c > 0; M_[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, c, 1)), 0)
    i = min(n - 2, max(0, int(np.searchsorted(T_, t, "right") - 1))); h = dT[i]; u = (t - T_[i]) / h; v = (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M_[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M_[i + 1]
    p = smooth()[int(round(t * FPS * SLOW)) % NF]; return math.radians(v[6]), math.radians(v[5]), math.exp(v[4]), p * v[0] + v[1:4] * (1 - v[0])
@functools.lru_cache(None)
def smooth(): Z = np.array([bpos(i / FPS / SLOW) for i in range(NF)]); w = np.hanning(71); w /= w.sum(); E_ = np.concatenate([Z[-35:], Z, Z[:35]]); return np.stack([np.convolve(E_[:, k], w, "valid") for k in range(3)], 1)
@functools.lru_cache(None)
def flakes_(): r = np.random.default_rng(12); n = 900; a = r.random(n) * TAU; q = np.sqrt(r.random(n)) * 14; return q * np.sin(a), q * np.cos(a), r.random(n), r.integers(2, 5, n), r.random(n) * TAU, .022 + .028 * r.random(n)
def snow(col, dep, t, D, X, k, E, F, R_, U, f, W_, H_):
    x, z, h, n, w, r = flakes_(); y = 17 - ((h + n * t / TT) % 1) * 20; q = np.stack([x + .25 * np.sin(TAU * 6 * t / TT + w), y, z + .25 * np.cos(TAU * 5 * t / TT + w)], 1) * k - X * k - E; zz = q @ F; ok = zz > .5; q, zz, rr = q[ok], zz[ok], r[ok] * k; sx, sy = W_ / 2 + q @ R_ / zz * f, H_ / 2 - q @ U / zz * f; dl = np.linalg.norm(q, axis=1)
    for a, b_, d_, rp in zip(sx, sy, dl, rr / zz * f):
        rp = min(max(rp, .55 * W_ / W), 22 * W_ / W); m = int(rp * 1.6 + 2); i, j = int(a), int(b_)
        if not (m < i < W_ - m and m < j < H_ - m): continue
        yy, xx = np.mgrid[j - m:j + m + 1, i - m:i + m + 1]; di = np.hypot(xx + .5 - a, yy + .5 - b_); g = np.clip(rp - di + .5, 0, 1) if rp < 6 * W_ / W else .7 * np.clip((rp * 1.15 - di) / (rp * .6), 0, 1); g = (g * (dep[j - m:j + m + 1, i - m:i + m + 1] > d_) * .9)[..., None]; o = col[j - m:j + m + 1, i - m:i + m + 1]; o[:] = o * (1 - g) + np.array([1.75, 1.75, 1.78]) * g
def base(t, az, el, D, X, W_, H_, sn=True):
    k = 4 / D; b = machine(t, D); Q.FL = FL; p = Q.place(b, -X * k, k, D); u = p[:, 0] == 7; p[u, 17] /= k; u = p[:, 0] == 1; p[u, 9] = np.maximum(p[u, 9], .8 * 4 / (FL * W_)); g = np.array(b.g, np.int32); mt = np.array(b.m, np.float32); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); E = Fd * 4; F = -Fd; R_ = np.cross(F, Y3); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); f = FL * W_
    pr = p.astype(np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); fp = O.ptr; lib.set_env(0, ctypes.c_float(5.6), ctypes.c_float(13.)); lib.render(fp(col), fp(dep), W_, H_, fp(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, fp(mt), fp(cam), fp(O.BG)); sn and snow(col, dep, t, D, X, k, E, F, R_, U, f, W_, H_); return col, dep, E, F, R_, U
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS / SLOW))
def _lab(im, W_):
    if W_ != W: return im
    import enaccent as EA; from PIL import Image, ImageDraw; p = Image.fromarray(im); EA.draw(ImageDraw.Draw(p, "RGBA"), W, top="KINETIC ORCHESTRA", bottom=None, jolt=None, ytop=150); return np.asarray(p)
def frame(fi, W_=W, H_=H): t = (fi % NF) / FPS / SLOW; az, el, D, X = camt(fi % NF); col, dep = base(t, az, el, D, X, W_, H_, False)[:2]; O.camt = camt; return _lab(O.post(fi, col, dep, W_, H_), W_)
# ---- 音：events() の接触だけから鳴らす。高さは当たった板が持つ値。大きさは役割とカメラからの近さ、音色は材質
def sound(path):   # 12/25 作り直し：調律した板の倍音（1:4:10）、共鳴筒、2枚分のうなり、やわらかい槌、広い部屋の響き
    from scipy.signal import fftconvolve
    SR = O.SR; TL = TT * SLOW; n = int(TL * SR); bus = {k: np.zeros((n, 2)) for k in ("mel", "acc", "low", "mech")}; rg = np.random.default_rng(3); tt = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); cams = [camera(i / 20) for i in range(960)]
    def place(q, t, near=9.0): az, el, D, X = cams[int((t % TT) * 20) % 960]; E = X + V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)) * D; d = np.linalg.norm(q - E); R_ = V3(math.cos(az), 0, -math.sin(az)); return 1 / (1 + (d / near) ** 1.3), .5 + .30 * max(-1, min(1, (q - X) @ R_ / (max(D, 4) * .3)))
    def put(bs, t, x, g, pan):
        x = x if x.ndim == 2 else np.stack([x, x], 1); i = (np.arange(len(x)) + int(round((t % TT) * SLOW * SR))) % n
        for c_, a in ((0, math.cos(pan * math.pi / 2)), (1, math.sin(pan * math.pi / 2))): np.add.at(bus[bs][:, c_], i, x[:, c_] * g * a * 1.414)
    def bp(x, lo, hi): f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x) / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), len(x))
    def thud(lo, hi, dc, dur=.10, at=.0015): t = tt(dur); x = bp(rg.normal(0, 1, len(t)), lo, hi) * np.exp(-t / dc) * (1 - np.exp(-t / at)); return x / np.abs(x).max()
    def bar_(m, parts, soft, dur, at, spread=.35, beat=.0009):   # parts＝(倍率, 強さ, 440Hzでの減衰秒)。soft＝槌のやわらかさ（Hz、これより上が弱まる）
        t = tt(dur); f0 = hz(m); out = np.zeros((len(t), 2)); q = f0 / 440
        for r, a, d in parts:
            f = f0 * r
            if f > 15000: continue
            a = a / (1 + (f / soft) ** 2); d = d * q ** -.45
            for c_ in (0, 1):      # 左右でわずかに高さの違う2つの振動 → ゆっくりしたうなりと広がり
                w = 1 + beat * (c_ * 2 - 1) * (1 if r < 5 else .5); ph = rg.random() * .6; out[:, c_] += a * (np.sin(TAU * f * w * t + ph) + spread * np.sin(TAU * f * (1 + beat * 1.7) * t + ph + 1)) * (.35 * np.exp(-t / (d * .22)) + .65 * np.exp(-t / d))
        out *= ((1 - np.exp(-t / at)) * (1 - sm_(t, dur)))[:, None]; return out / np.abs(out).max()
    sm_ = lambda t, d: np.clip((t - d * .8) / (d * .2), 0, 1) ** 2
    @functools.lru_cache(None)
    def snd(k, m, v):   # v＝強さの段（0〜2）。強いほど明るい
        b_ = (.75, 1, 1.35)[v]
        if k == "key2": return bar_(m, ((1, 1, 2.6), (2, .10, 1.6), (4, .42, .75), (10, .16, .16), (.5, .05, 1.2)), 4200 * b_, 6.5, .0022)      # 旋律：チェレスタに近い鉄の鍵
        if k == "key1": return bar_(m, ((1, 1, 1.5), (4, .22, .35), (10, .05, .08)), 2200 * b_, 4.5, .004)
        if k == "hopA": return bar_(m, ((1, 1, .75), (4, .22, .16), (9.2, .05, .04)), 1900 * b_, 2.6, .0035)
        if k == "hopB": return bar_(m, ((1, 1, .85), (2, .12, .4), (4, .16, .15)), 1100 * b_, 3.2, .005)
        if k == "rocker": return bar_(m, ((1, 1, 2.2), (2, .55, 1.9), (3, .22, 1.2), (4, .20, 1.0), (6.8, .06, .4)), 900 * b_, 9.0, .009, beat=.0006)      # 低い大きな板
        if k == "bell": return bar_(m, ((1, 1, 2.4), (2, .30, 1.3), (3, .34, .9), (4.2, .10, .4), (5.4, .06, .2)), 3600 * b_, 6.0, .0025, beat=.0013)      # ハンドベル（12度の倍音が立つ）
        if k == "fork": return bar_(m, ((1, 1, 2.0), (6.27, .04, .10)), 2600, 5.0, .006)
        return bar_(m, ((1, 1, 1.5), (2, .16, .8), (4, .30, .4), (10, .08, .08)), 2800 * b_, 4.5, .003)      # 外周の板
    AM = dict(key2=.86, key1=.16, hopA=.105, hopB=.135, rocker=.30, bell=.11, fork=.09, rail=.17); BUS = dict(key2="mel", key1="acc", hopA="acc", hopB="low", rocker="low", bell="acc", fork="acc", rail="acc"); FLO = dict(key2=.80, key1=.42, hopA=.34, hopB=.45, rocker=.62, bell=.22, fork=.10, rail=.18)
    TK = dict(key2=(500, 2600, .010, .055), key1=(400, 1800, .010, .035), hopA=(300, 1500, .012, .040), hopB=(180, 900, .016, .06), rocker=(90, 700, .030, .16), bell=(800, 3500, .008, .03), fork=(600, 2500, .008, .02), rail=(300, 1600, .012, .05)); cnt = 0
    for k, t, q, m, i in events():
        a, pan = place(q, t); beat8 = int(round((t % 3) / .375)) % 8; ac = {0: 1.0, 4: .92, 2: .86, 6: .86}.get(beat8, .78) * (1 + .06 * rg.normal()); G = (FLO[k] + 1.15 * a) * ac * (1 + .30 * sm((cams[int(t * 20) % 960][2] - 22) / 22)); lo, hi, dc, g = TK[k]
        if m: put(BUS[k], t, snd(k, m, 2 if ac > .95 else 1 if ac > .8 else 0), AM[k] * G * (.86 if m > 83 else 1), pan); cnt += 1
        put("mech", t, thud(lo, hi, dc), g * G * (1 if m else .8), pan)      # 物が当たる音。休符の鍵はフェルトの音だけ
        if k == "rocker" and m: put("low", t, bar_(m if m > 40 else m, ((1, 1, 1.6),), 400, 5.0, .02, beat=0), .20 * G, .5)
    for n_ in range(16):      # 高さの無い機械の音：円盤のピン、玉の乗り移り
        T = 3.0 * n_
        for h in range(4): t = T + (C_S1 + .75 * h) % 3; a, pan = place(dirv(P0 + h * TAU / 4) * AD, t); put("mech", t, thud(250, 1600, .014), .10 * (.05 + 1.3 * a), pan)
        for c in (C_FLY, C_A1, C_K2e + T_XF, C_H1, TT - DWELL): a, pan = place(bpos(c), T + c % 3); put("mech", T + c % 3, thud(200, 1500, .014), .10 * (.05 + 1.4 * a), pan)
    step = 480; m_ = n // step; y = bus["mech"]      # 転がる音：木と真鍮の上を転がる低めの音。速さで明るさと大きさが変わる
    for k in range(NB):
        env = np.zeros((m_ + 1, 2))
        for i in range(m_ + 1):
            t = i * step / SR / SLOW; c = (t + 3 * k) % TT
            if C_FLY < c < C_L0 or C_L1 < c < C_S1 or C_K2e + T_XF < c < TT - DWELL: v = np.linalg.norm(bpos((c + .01) % TT) - bpos(c)) / .01; a, pan = place(bpos(c), t); g = min(v, 7) / 5 * a ** 1.3; env[i] = g * math.cos(pan * math.pi / 2), g * math.sin(pan * math.pi / 2)
        env = np.stack([np.convolve(np.r_[env[-9:, j], env[:, j], env[:9, j]], np.hanning(19) / 9, "valid") for j in (0, 1)], 1); x = bp(rg.normal(0, 1, n), 160, 900); x /= x.std(); ti = np.arange(n) / step; wob = 1 + .25 * np.sin(TAU * ti / 23 + k); y += np.stack([x * wob * np.interp(ti, np.arange(m_ + 1), env[:, j]) for j in (0, 1)], 1) * .030
    # 部屋の響き：初めの反射 ＋ 高さごとに長さの違う残響（低い音2.8秒、高い音ほど早く消える）
    L = int(4.0 * SR); tl = np.arange(L) / SR; ir = np.zeros((L, 2))
    for lo, hi, rt in ((120, 350, 2.8), (350, 1000, 2.6), (1000, 2800, 2.0), (2800, 7000, 1.2)):
        for c_ in (0, 1): z = bp(rg.normal(0, 1, L), lo, hi); ir[:, c_] += z / z.std() * np.exp(-6.9 * tl / rt)
    ir *= (np.clip((tl - .022) / .05, 0, 1) ** .7)[:, None]; ir *= .23 / np.sqrt((ir ** 2).sum(0))
    for d_, g in ((.013, .10), (.019, .08), (.027, .07), (.036, .055), (.047, .045)):
        for c_ in (0, 1): ir[int((d_ + .0021 * c_) * SR), c_] += g
    send = bus["mel"] * .62 + bus["acc"] * .62 + bus["low"] * .28 + bus["mech"] * .22; F_ = np.fft.rfft(send, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); wet = np.fft.irfft(F_, n, axis=0); dry = sum(bus.values()); print("響き/直接 dB", round(20 * math.log10(np.sqrt((wet ** 2).mean() / (dry ** 2).mean())), 1), {k: round(20 * math.log10(np.sqrt((v ** 2).mean()) + 1e-9), 1) for k, v in bus.items()})
    y = dry + wet; f = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(y, axis=0) * ((f > 30) * (1 + .18 / (1 + (f / 220) ** 2)) / (1 + (f / 9500) ** 4) ** .5)[:, None], n, axis=0); y /= np.abs(y).max()
    for k in range(4):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); r = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(r.split("I:")[1].split()[0])
        if k < 3: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .55, np.sign(y) * (.55 + .28 * np.tanh((np.abs(y) - .55) / .28)), y)
    os.remove(path + ".f32"); m = y.mean(1); print(" ".join(r.split()), "高さのある音", cnt, "3秒ごとdB", [round(20 * math.log10(np.sqrt((m[i * 4 * SR:(i + 1) * 4 * SR] ** 2).mean())), 1) for i in range(16)])
    N = 8192; hit = tot = 0
    for b_ in range(16):      # 旋律が一番強く聞こえるか（同じ高さの範囲で）
        for s_ in range(8):
            q = MEL[b_][s_]
            if not q: continue
            i = int(((b_ * 3 + s_ * .375) * SLOW + .02) * SR); w = np.abs(np.fft.rfft(np.take(m, range(i, i + N), mode="wrap") * np.hanning(N))) ** 2; f = np.fft.rfftfreq(N, 1 / SR); e = lambda k_: w[(f > hz(k_) * .98) & (f < hz(k_) * 1.02)].sum(); tot += 1; hit += e(q) >= .8 * max(e(k_) for k_ in range(69, 88))
    print("旋律の音がその高さの範囲で一番強い", hit, "/", tot)
def pts(ps):   # 部品 → 点（半径つき）
    out = []
    for i, q in ps:
        T = int(q[0]); c = np.array(q[3:6], float)
        if T == 0: out.append((c, q[6], i))
        elif T in (1, 3): e = np.array(q[6:9], float); n = max(2, int(np.linalg.norm(e - c) / .12)); out += [(c + (e - c) * k / n, q[9] if T == 1 else .02, i) for k in range(n + 1)]
        elif T == 2: h = q[6:9]; u, v = np.array(q[9:12], float), np.array(q[12:15], float); w = np.cross(u, v); out += [(c + u * h[0] * a + v * h[1] * b_ + w * h[2] * d, .005, i) for a in (-1, -.5, 0, .5, 1) for b_ in (-1, 0, 1) for d in (-1, 0, 1)]
    return out
def check():
    a, e = [np.array(sorted(np.round(np.array(machine(t, 10).p, float)[:, 3:6], 4).tolist())) for t in (0, 48)]; print("48秒で全部の部品が戻るずれ", np.abs(a - e).max(), len(a)); q, r = camera(0), camera(TT - 1e-9); print("カメラのつなぎ目", (math.degrees(r[0] - q[0]) + 180) % 360 - 180, r[1] - q[1], r[2] - q[2], np.abs(r[3] - q[3]).max())
    b = machine(1.0, 10); cage = pts([(i, b.p[i]) for i in range(b.k0, b.k1)]); C = np.array([(math.hypot(c[0], c[2]), c[1]) for c, _, _ in cage]); Rc = np.array([x[1] for x in cage]); bad = {}
    for t in np.arange(0, 3, .25):      # 籠は回るので、半径と高さだけで重なりを調べる（骨や板が、動かない物の場所を通らないか）
        b = machine(t, 10); fx = pts([(i, b.p[i]) for i in list(range(0, b.k0)) + list(range(b.k1 + 1, len(b.p)))])
        F_ = np.array([(math.hypot(c[0], c[2]), c[1]) for c, _, _ in fx]); Rf = np.array([x[1] for x in fx])
        for s_ in range(0, len(F_), 400): d = np.hypot(F_[s_:s_ + 400, 0][:, None] - C[:, 0], F_[s_:s_ + 400, 1][:, None] - C[:, 1]) - Rf[s_:s_ + 400][:, None] - Rc; j = d.argmin(1); m = d.min(1); [bad.setdefault(([n for a_, n in [(0, '軸')] + b.nm if a_ <= fx[s_ + i][2]][-1], round(F_[s_ + i][0] * 2) / 2, round(F_[s_ + i][1] * 2) / 2, int(cage[j[i]][2])), round(float(m[i]), 3)) for i in np.where(m < -.012)[0]]
    print("動かない物と籠の通り道の重なり", len(bad)); G = {}
    for (T, r_, y_, c_), v in bad.items(): G.setdefault(T, []).append((v, r_, y_, c_))
    for k in sorted(G): print("  ", k, len(G[k]), sorted(G[k])[:9])
def _pv(i): cv2.imwrite(f"/tmp/pv5/{i:05d}.jpg", frame(i, *((216, 384) if sys.argv[-1] == "s" else (360, 640)))[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".3")); T_ = [float(q) for q in sys.argv[2].split(",")]; [os.remove(f"{BD}/{f}") for f in os.listdir(BD) if f.startswith("s") and f.endswith(".png")]; t0 = time.time()
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n:02d}.png", frame(round(t * FPS * SLOW), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(machine(0, 10).p))
    elif c == "audio": sound(f"{BD}/a.wav")
    elif c == "prev":
        from multiprocessing import Pool; os.makedirs("/tmp/pv5", exist_ok=True)
        with Pool(2) as p: p.map(_pv, [i for i in range(0, NF, int(sys.argv[2])) if not os.path.exists(f"/tmp/pv5/{i:05d}.jpg")], 1)
    elif c == "part":
        z, st = (float(os.environ.get("Z", "1")), int(os.environ.get("ST", "1"))); w_, h_ = int(W * z), int(H * z); a, e = int(sys.argv[2]), int(sys.argv[3]); ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w_}x{h_}", "-r", str(FPS // st), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(a, e, st): ff.stdin.write(frame(fi, w_, h_).tobytes())
        ff.stdin.close(); ff.wait()
    elif c == "check": check()
