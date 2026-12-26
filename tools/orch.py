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
        if C_FLY < c < C_L0 or C_L1 <= c < C_S1 or C_A1 <= c < C_K1 or c >= C_K2e: w = np.cross(Y3, v) / .15
        elif C_K1 <= c < C_K2e: w = np.cross(Y3, v) / RBL
        elif c < C_FLY: h = v * V3(1, 0, 1); w = np.cross(Y3, h) / .28      # 空中ではゆっくり回る
        elif C_S1 <= c < C_W1: w = -Y3 * 0
        q = _rot(w) @ q
    vee = lambda M: (lambda a: np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / (2 * math.sin(a)) * a)(math.acos(max(-1, min(1, (np.trace(M) - 1) / 2))))
    i0, i1 = int((C_L0 + .1) * SPR), int((C_L1 - .2) * SPR); A = Qs[i0].copy(); Fe = Qs[-1] @ A.T; G = vee(Fe.T @ A.T)
    for i in range(i0, n + 1): Qs[i] = (Qs[i] @ A.T) @ _rot(G * sm((i - i0) / (i1 - i0))) @ A
    return Qs
AX_ = V3(.3, .5, .81) / np.linalg.norm(V3(.3, .5, .81))
def bdir(c): c = c % TT * SPR; i = int(c); u = c - i; S = spin(); v = (S[i] * (1 - u) + S[min(i + 1, len(S) - 1)] * u) @ AX_; return v / np.linalg.norm(v)
dip = lambda e: .055 * (e / .03 if e < .03 else math.exp(-(e - .03) / .10) * math.cos(16 * (e - .03)))      # 踏まれた板の沈み
glow = lambda e: .42 * math.exp(-e / .34) if e < 1.6 else 0.0      # 踏まれた板だけが灯る
def lit(c, e): g = .85 * math.exp(-e / .40) if e < 1.6 else 0.0; return tuple(a * (1 - g) + b_ * g for a, b_ in zip(c, (1.0, .33, .05, .70, 0.0)))      # 琥珀色
def tri(b, q, u, v, f, m, e, L0, dl, sc=1.0, c=COP):   # 3枚組みの板（長いほど低い）と、つなぐ棒
    for j, n in enumerate(chn(m)): L = L0 - dl * (n - 57); b.box(q + f * (j - 1) * .112 * sc, (L, .024, .044 * sc), lit(c, max(0, e - .012 * j)), glow(e), u=tuple(u), v=tuple(v), r=.010)
    for s_ in (.12, -.12): b.rod(q + u * s_ - f * .14 * sc - v * .04, q + u * s_ + f * .14 * sc - v * .04, .014, BRS)
def suzu(b, pv, dn, L, r, f, w, e):   # 吊った鈴（割れ目つき）
    c = pv + dn * L; b.rod(pv, c - dn * r, .012, BRS); b.ball(c, r, GOLD, .25 * glow(e)); b.ring(c, tuple(dn), r, .012, GOLD); b.box(c + dn * r * .94, (.012, .014, r * .62), BLK, u=tuple(np.cross(w, dn)), v=tuple(dn), r=.005)
MAP, ROS = (.27, .125, .050, .66, 0), (.085, .024, .014, .70, 0)      # 鍵盤の木：明るい楓（旋律）、紫檀（和音）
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
    ann(-1.77, 2.78, 5.44, 5.36, WAL); b.end(); ann(.98, .035, 9.02, 5.44, WAL); b.end()
    for r, y in ((5.40, 1.03), (9.02, .98)): b.ring(Y3 * y, (0, 1, 0), r, .035, GOLD); b.end()
    for k in range(24): b.ball(dirv(TAU * k / 24 + 1.5 * WT * t) * 8.1 - Y3 * 1.123, .635, GOLD); (k % 4 == 3) and b.end()      # 台と赤い波の間の玉軸受け（2つの速さのまん中で回る）
    b.end()
    n = 0
    for p in plates():
        a = p["ph"] + tb; d = dirv(a); w = dirv(a + math.pi / 2); k = p["kind"]; m = p["m"]; e = last(p, t); y = p["y"]; r = p["r"]
        if k == "key":
            yk = keyy(a, t); q = d * r + Y3 * (yk - dip(e) * (1 if m else .5)); hw = .0491 * r * .43; ln = min(1, (9.12 - r) / .40)
            if m >= 1000: tri(b, q, d, Y3, w, m, e, .335 - .054, .0045, hw * 1.45 / .335, ROS)
            else: b.box(q, ((.335 - .0045 * (m - 45) if m else .19) * ln, .026, hw), lit(MAP, e) if m else SNOW, glow(e) if m else 0, u=tuple(d), v=(0, 1, 0), r=.012)
            if mid: f = d * r + Y3 * (yk - 1.02); b.rod(f, q - Y3 * .04, .022, BRS); near and b.ball(f, .055, BLK)
        elif k == "rocker":
            nn = p["i"]; th = rock(t, nn); wd = max(.15, .10 + .0085 * (47 - m)); inn = 9.72 - .035 * (47 - m) * 0; pv = d * 9.95 + Y3 * .33; ax = d * math.cos(th) + Y3 * math.sin(th); up = -d * math.sin(th) + Y3 * math.cos(th); ln = .62; b.box(pv + ax * (ln - .06), (ln, .030, wd), lit(GOLD, e), glow(e), u=tuple(ax), v=tuple(up), r=.016); b.rod(pv - w * (wd + .06) - Y3 * .03, pv + w * (wd + .06) - Y3 * .03, .032, BLK); b.rod(pv - Y3 * .05, d * 9.10 - Y3 * 1.80, .075, WAL)
        n += 1
        if n % 7 == 0: b.end()
    b.end()
    b.k1 = len(b.p)
    # 波の輪（24秒で1回転）と、その下の受け
    geneva9(b, 7, Y3 * (YK - RBL - .026 - 1.02 - .055 - .42 - AMPK), Y3, dirv(AK0 + WW * (t - C_K1) + math.pi / 8), .42, 9.00, 5.52, 8, AMPK, RED); b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '中心')]
    # ---- 動かない側：中心の土台、円盤、腕
    b.cyl(-Y3 * 3.3, -Y3 * 3.05, 12.9, SNOW, rr=.10); b.end(); n0_ = len(b.p); b.cyl(-Y3 * 1.50, -Y3 * 1.36, 5.12, IVO, rr=.04); b.end()
    b.cone(-Y3 * 1.08, Y3, dirv(ps), .20, 1.74, 1.74, 40, .11, GOLD); b.end(); CA = dirv(P1) * ((AD + RA) / 2); RR = (RA - AD) / 2; th = P1 + math.pi - TAU * (t - C_W1) / 3; b.cone(CA - Y3 * 1.08, Y3, dirv(2 * P1 - ps + math.pi + math.pi / 40), .20, 1.74, 1.74, 40, .11, BRS); b.rod(CA - Y3 * 1.3, CA - Y3 * .64, .10, BLK); b.end()
    b.ring(CA - Y3 * .52, (0, 1, 0), RR + .13, .06, WAL); b.end()
    for k in range(40): d = dirv(TAU * k / 40); b.box(CA + d * (RR + .03) - Y3 * .52, (.04, .055, .048), BRS, u=tuple(dirv(TAU * k / 40 + math.pi / 2)), v=(0, 1, 0), r=.01); (k % 8 == 7) and b.end()
    c = CA + dirv(th) * RR / 2; b.rod(CA - Y3 * .68, c - Y3 * .68, .055, BLK); b.cone(c - Y3 * .57, Y3, dirv(2 * P1 - th + math.pi / 20), .10, RR / 2, RR / 2, 20, .06, GOLD); q = dirv(P1) * arm_r(t); b.rod(q - Y3 * .5, q + Y3 * .08, .035, BLK); b.ring(q + Y3 * .10, (0, 1, 0), .085, .018, GOLD); b.end()
    geneva9(b, 9, Y3 * 0, Y3, dirv(ps), .14, DD - 1.86, 2.02, 0, 0, GOLD, DD); b.rod(-Y3 * .14, -Y3 * .14 + dirv(ps) * AD, .085, BLK); b.rod(-Y3 * .14 + dirv(ps) * AD, Y3 * .12 + dirv(ps) * AD, .072, GOLD); b.end()
    for k in range(4): a0 = k * TAU / 4; C = dirv(a0) * DD; geneva9(b, 8, C, Y3, dirv(a0 + math.pi + gen(t, k)), .14, AD - .06, DD - AD - .02, 1.88, .095, GRN if k % 2 else IVO, DD); b.rod(C - Y3 * 1.4, C + Y3 * .1, .10, BLK); b.cyl(C + Y3 * .14, C + Y3 * .20, .22, GOLD); b.end()
    for k in range(4):      # 円盤の鈴：円盤が回り出す時と止まる時にゆれる
        a0 = k * TAU / 4; C = dirv(a0) * DD; g_ = gen(t, k); w_ = (gen(t + .01, k) - gen(t - .01, k)) / .02
        for j in range(4): a = a0 + math.pi + g_ + j * TAU / 4; d = dirv(a); c = C + d * .66 + Y3 * .34 - dirv(a + math.pi / 2) * max(-.05, min(.05, w_ * .012)); b.rod(C + d * .66 + Y3 * .13, c, .028, BRS); b.ball(c, .15, GOLD); b.ring(c, (0, 1, 0), .15, .013, GOLD); b.box(c + Y3 * .141, (.012, .014, .09), BLK, u=tuple(d), v=(0, 1, 0), r=.005)
        b.end()
    for i in range(n0_, len(b.p)):      # 円盤の段をまとめて持ち上げる（腕の先と坂の高さを合わせる）
        q = b.p[i]; q[4] += HS
        if q[0] in (1, 3): q[7] += HS
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '昇降機')]
    # 昇降機：紅白のねじ、案内、音叉
    n = 26 if mid else 14; pit = (YL1 - YL0) / 1.5; m_ = int((YL1 - YL0 + 1.0) / pit * n); f0 = AL - psi(C_L0); LS = [dirv(ps + f0 - TAU * (y - YL0) / pit) * (RX - .12) + Y3 * (y - .25) for y in np.linspace(YL0 - .5, YL1 + .3, m_)]
    for q in range(0, m_ - 1, 3): chain(b, LS[q:q + 4], .095, RED if (q // 3) % 2 else IVO, 0, 8)
    b.end(); b.cyl(Y3 * (YL0 - .9), Y3 * (YL1 + .45), .50, IVO); b.end()
    for s in (.20, -.20): b.rod(dirv(AL + s) * (RX + .15) + Y3 * (YL0 - .2), dirv(AL + s) * (RX + .15) + Y3 * (YL1 + .1), .028, BRS)
    for i, (c, m) in enumerate(FORK):      # 昇降機の横に据えた鈴：昇る玉の横腹が当たる
        q = bpos(c); u = dirv(AL - 1.0); e = per(t, 3.0, c % 3); r = rbell(m) * 1.12; k_ = .035 * math.exp(-e / .30) * math.sin(24 * e) * (e < 2.6); c0 = q + u * (RBL + r - .01 + max(0, k_)); b.ball(c0, r, GOLD, .25 * glow(e)); b.ring(c0, (0, 1, 0), r, .012, GOLD); b.box(c0 + Y3 * r * .94, (.012, .014, r * .6), BLK, u=tuple(u), v=(0, 1, 0), r=.005); g_ = dirv(AL - .20) * (RX + .15); h_ = c0 - Y3 * (r + .05); b.rod(c0 - Y3 * r, h_, .022, BRS); b.rod(h_, g_ + Y3 * h_[1], .026, BRS)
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
    rails(np.array([entry(s) for s in np.linspace(0, 1, 101)]), 0, 97, 9, g=True); rails(sltab()[0], 0, 2400, 150 if mid else 90, g=True); Pe = extab()[0]; rails(Pe, 0, 1566, 70); chain(b, [Pe[i] - Y3 * .32 for i in np.linspace(26, 1500, 66).astype(int)], .13, GRN, 0, 10); b.end(); rails(np.array([ramp(x) for x in np.linspace(0, TR, 101)]), 2, 72, 9)
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '柱')]
    for a, L_ in zip(POST, arms()):
        o = dirv(a) * RPO; b.cyl(o - Y3 * 1.38, o + Y3 * (L_[0][1] - .1), .11, IVO, rr=.05); b.ball(o + Y3 * (L_[0][1] - .02), .17, GOLD)
        for q in L_: b.rod(o + Y3 * (q[1] - .34), q - Y3 * .34, .065, IVO)
        b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '鈴の槌')]
    for i, (c, m) in enumerate(JNG):      # 外周の鈴：支柱から吊る。玉が押すと、ふれて鳴る
        q = bpos(c); f = bpos(c + .04) - bpos(c + (.01 if c == 6 else -.04)); f[1] = 0; f /= np.linalg.norm(f); w = np.cross(Y3, f); rr = math.hypot(q[0], q[2]); w *= (-1 if w @ q > 0 else 1) * (1 if (rr > 1.9 if c < 30 else 11.45 < rr and c < 46.6) else -1); RJ, LJ = rbell(m, c), LJ_(m, c); e = per(t, 3.0, c % 3); o = q + f * math.sqrt((RBL + RJ) ** 2 - (HJ - LJ) ** 2); pv = o + Y3 * HJ; th = float(np.interp(e, np.arange(1501) * .002, jswing(i))); dn = f * math.sin(th) - Y3 * math.cos(th)
        b.rod(o + w * .05 - Y3 * .32, o + w * .30 - Y3 * .20, .040, GRN) if c < 47 else b.rod(o + w * .30 - Y3 * .20, dirv(AL) * (RL0 + .82) + Y3 * (YLA - .25), .040, GRN); b.rod(o + w * .30 - Y3 * .20, o + w * .30 + Y3 * (HJ - .08), .040, GRN); b.rod(o + w * .30 + Y3 * (HJ - .08), pv, .034, GRN); suzu(b, pv, dn, LJ, RJ, f, w, e); (i % 3 == 2) and b.end()
    b.end(); e = per(t, 3.0, (TT - DWELL) % 3); f = dirv(AL + math.pi / 2); u_ = dirv(AL); k_ = .05 * math.exp(-e / .35) * math.cos(20 * e) * (e < 2.6); c0 = PL + f * (RBL + .118 + max(0, k_) * 1.0) + Y3 * .0; b.ball(c0, .118, GOLD, .25 * glow(e)); b.ring(c0, (0, 1, 0), .118, .011, GOLD); b.box(c0 + Y3 * .111, (.012, .013, .066), BLK, u=tuple(f), v=(0, 1, 0), r=.005); b.rod(c0 - Y3 * .10, PL + u_ * .30 + f * .098 - Y3 * .135, .022, BRS); b.end()      # 打ち出し口の鈴：玉がここに当たって止まる
    for i, (c, m) in enumerate(SPL + RPL):      # すべり台と外周のレールに渡した板（長いほど低い）
        q = bpos(c); er = per(t, 3.0, c % 3); f = bpos(c + (0 if c == 1.5 else .06)) - bpos(c + (.02 if c in (.75, 6) else -.06)); f /= np.linalg.norm(f); w = np.cross(Y3, f); w /= np.linalg.norm(w); up = np.cross(f, w)
        if m >= 1000: tri(b, q - up * (RBL + .024 + dip(er)), w, up, f, m, er, .54, .015); continue
        L = .60 - .021 * (m - 66); b.box(q - up * (RBL + .024 + dip(er)), (L, .026, .15), lit(GOLD, er), glow(er), u=tuple(w), v=tuple(up), r=.012); (i % 6 == 5) and b.end()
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
    for q in np.linspace(.20, .93, 9): p = exitp(q); w = p * V3(1, 0, 1); w /= np.linalg.norm(w); b.cyl(w * (np.linalg.norm(p * V3(1, 0, 1)) + .02) - Y3 * 3.06, w * (np.linalg.norm(p * V3(1, 0, 1)) + .02) + Y3 * (p[1] - .40), .10, IVO, rr=.04)
    b.end()
    b.nm = getattr(b, 'nm', []) + [(len(b.p), '玉')]
    for k in range(NB): c = t + 3 * k; ball(b, bpos(c), bdir(c), D < 45); (k % 3 == 2) and b.end()
    b.end(); return b
AMPK = .26
keyy = lambda a, t: YK - RBL - .026 + AMPK * (1 - math.cos(8 * (a - AK0 - WW * (t - C_K1))))
@functools.lru_cache(None)
def _hm0(): a = arm_a(0.0); ou = math.cos(a), math.sin(a); return .33 - .030 - .072 + .0 - (YPV + LH * ou[1])
HMR = lambda t: _hm0()
# ---- カメラ：時刻, 玉を追う割合, 注視点（半径, 向き, 高さ）, 距離, 上向き, 横
Ad = 260
CK = [(0, .6, 10.9, Ad, .30, 4.8, 11, 288), (1.2, .85, 7, Ad, 2.4, 9, 13, 290), (3.2, .85, 2, Ad, 3.5, 11.5, 13, 293), (5.8, .9, 0, Ad, 9.5, 11.5, 13, 296), (9, .8, 0, Ad, 9, 14, 16, 298), (13, .75, 0, Ad, 7, 15.5, 22, 299.5), (16.8, .7, 0, Ad, 4, 16, 34, 300.5), (19.6, .75, 0, Ad, 1, 14.5, 50, 301.5), (22.2, .9, 4, 230, 1, 11, 50, 303), (24.9, .92, 6, 240, 1.4, 9.4, 48, 307), (28.0, .94, 6, 285, 1.4, 8.4, 32, 324), (31, .94, 7, 330, 1.4, 8.4, 28, 348), (34.4, .92, 8, 380, 1.5, 9.8, 26, 386), (37.2, .6, 5, 420, 2, 21, 22, 426), (40.4, .1, 0, Ad, 3.9, 55, 20, 487), (43, .5, 2, Ad, 3, 36, 16, 542), (45.2, .92, 8, Ad, 0, 16, 13, 594), (46.7, .85, 10.9, Ad, .2, 7.6, 11, 626), (48, .6, 10.9, Ad, .30, 4.8, 11, 648)]
START = 5.85      # 動画の始まり（てっぺんから降り始める0.2秒前）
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
    pr = p.astype(np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, mt[:, 6]); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); fp = O.ptr; lib.set_env(0, ctypes.c_float(5.6), ctypes.c_float(13.)); lib.render(fp(col), fp(dep), W_, H_, fp(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, fp(mt), fp(cam), fp(O.BG)); sn and snow(col, dep, t, D, X, k, E, F, R_, U, f, W_, H_); return col, dep, E, F, R_, U
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS / SLOW))
def _lab(im, W_):
    if W_ != W or os.environ.get("NOLAB"): return im
    import enaccent as EA; from PIL import Image, ImageDraw; p = Image.fromarray(im); EA.draw(ImageDraw.Draw(p, "RGBA"), W, top="KINETIC ORCHESTRA", bottom=None, jolt=None, ytop=150); return np.asarray(p)
def frame(fi, W_=W, H_=H): t = (fi % NF) / FPS / SLOW; az, el, D, X = camt(fi % NF); col, dep = base(t, az, el, D, X, W_, H_, False)[:2]; O.camt = camt; return _lab(O.post(fi, col, dep, W_, H_), W_)
# ---- 音：events() の接触だけから鳴らす。高さは当たった板が持つ値。大きさは役割とカメラからの近さ、音色は材質
def sound(path):   # 12/25 作り直し：調律した板の倍音（1:4:10）、共鳴筒、2枚分のうなり、やわらかい槌、広い部屋の響き
    from scipy.signal import fftconvolve
    SR = O.SR; TL = TT * SLOW; n = int(TL * SR); bus = {k: np.zeros((n, 2)) for k in ("mel", "acc", "low", "mech", "far")}; rg = np.random.default_rng(3); tt = lambda d: np.arange(int(d * SR)) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); cams = [camera(i / 20) for i in range(960)]
    def place(q, t, near=9.0): az, el, D, X = cams[int((t % TT) * 20) % 960]; E = X + V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)) * D; d = np.linalg.norm(q - E); R_ = V3(math.cos(az), 0, -math.sin(az)); F = (X - E) / D; U = np.cross(R_, F); z = max(.1, (q - E) @ F); sx, sy = (q - E) @ R_ / z * FL * 2, (q - E) @ U / z * FL * 2 * W / H; on = (1 - sm((abs(sx) - .95) / .45)) * (1 - sm((abs(sy) - .95) / .45)) * ((q - E) @ F > 0); return 1 / (1 + (d / near) ** 1.3), on, .5 + .38 * max(-1, min(1, (q - X) @ R_ / (max(D, 4) * .3)))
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
        if k == "glock": return bar_(m, ((1, 1, 2.6), (2, .06, 1.6), (4, .46, .85), (10, .24, .20)), 5200 * b_, 6.5, .0018)      # すべり台：鉄琴
        if k == "key": return bar_(m, ((1, 1, .62), (3.93, .30, .16), (9.2, .12, .05), (.5, .05, .3)), 3000 * b_, 2.4, .0016, beat=.0004)      # 鍵盤：木琴（木は早く消える）
        if k == "kchord": return bar_(m, ((1, 1, .42), (3.93, .20, .12), (9.2, .05, .04)), 1900 * b_, 1.6, .0025, beat=.0004)
        if k in ("hbell", "cbell", "sbell"):      # カーンと鳴る鈴：打った瞬間の金属の倍音が先に消えて、12度の倍音と基音が長く残る。cbell は中の玉の音が少し混ざる
            z = bar_(m, ((1, 1, 3.0), (2, .34, 1.7), (3.0, .52, 1.25), (4.18, .30, .60), (5.43, .26, .38), (6.79, .18, .22), (8.21, .13, .14)), 6500 * b_, 7.0, .0010, beat=.0016)
            if k == "cbell": hum = bar_(m, ((.5, 1, 3.4), (1.2, .3, 1.2)), 3000, 7.0, .002, beat=.0012); z = z + hum * .34      # 外周の大きい鈴：1オクターブ下のうなりが乗る
            if k == "sbell": z = bar_(m, ((1, 1, 1.7), (2, .30, 1.1), (3.0, .60, .95), (4.18, .36, .50), (5.43, .34, .34), (6.79, .26, .24), (8.21, .20, .16)), 8500 * b_, 5.0, .0008, beat=.0022)      # すべり台の小さい鈴：明るく、短め
            if k != "hbell": w_ = snd("jing", 90, v); z[:len(w_)] += w_ * (.30 if k == "sbell" else .16)
            return z / np.abs(z).max()
        if k == "bass": return bar_(m, ((1, 1, 1.1), (2, .22, .6), (4, .16, .2)), 1000 * b_, 3.2, .005)
        if k == "chord": return bar_(m, ((1, 1, .95), (2, .14, .5), (4, .24, .22), (10, .05, .05)), 2300 * b_, 2.4, .0035)
        if k == "key1": return bar_(m, ((1, 1, 1.5), (4, .22, .35), (10, .05, .08)), 2200 * b_, 4.5, .004)
        if k == "hopA": return bar_(m, ((1, 1, .75), (4, .22, .16), (9.2, .05, .04)), 1900 * b_, 2.6, .0035)
        if k == "hopB": return bar_(m, ((1, 1, .85), (2, .12, .4), (4, .16, .15)), 1100 * b_, 3.2, .005)
        if k == "rocker": return bar_(m, ((1, 1, 2.2), (2, .55, 1.9), (3, .22, 1.2), (4, .20, 1.0), (6.8, .06, .4)), 900 * b_, 9.0, .009, beat=.0006)      # 低い大きな板
        if k == "bell": return bar_(m, ((1, 1, 2.4), (2, .30, 1.3), (3, .34, .9), (4.2, .10, .4), (5.4, .06, .2)), 3600 * b_, 6.0, .0025, beat=.0013)      # ハンドベル（12度の倍音が立つ）
        if k == "fork": return bar_(m, ((1, 1, 2.0), (6.27, .04, .10)), 2600, 5.0, .006)
        if k == "jing":      # 鈴：中の玉が何度か当たる。高い成分の束＋ごく小さい音程
            t = tt(1.6); out = np.zeros((len(t), 2)); r_ = np.random.default_rng(m * 7 + v); fs = np.array([2650, 3380, 4120, 5230, 6480, 7900]) * (1 + .018 * (m - 88)) * (1 + .02 * r_.normal(0, 1, 6)); hits = [(0, 1), (.021, .55), (.052, .62), (.088, .34), (.131, .28), (.19, .15)]
            for d_, a_ in hits:
                q = np.maximum(t - d_ - .006 * r_.random(), 0); on_ = (q > 0)
                for f_, g_, dc_ in zip(fs, (1, .9, .7, .5, .3, .18), (.30, .24, .20, .15, .11, .08)):
                    for c_ in (0, 1): out[:, c_] += on_ * a_ * g_ * (.7 + .6 * r_.random()) * np.sin(TAU * f_ * (1 + .0015 * c_) * q + r_.random() * 6) * np.exp(-q / dc_) * (1 - np.exp(-q / .0012))
            out /= np.abs(out).max()
            return out / np.abs(out).max()
        return bar_(m, ((1, 1, 1.5), (2, .16, .8), (4, .30, .4), (10, .08, .08)), 2800 * b_, 4.5, .003)      # 外周の板
    AM = dict(key=.90, rocker=.50, slide=.74, fork=.60, rail=.74, jing=.66, disc=.66, stop=.60, sbell=.66); BUS = dict(key="mel", rocker="low", slide="mel", fork="mel", rail="mel", jing="mel", disc="mel", stop="mel", sbell="mel")
    OFFG = dict(key=.13, rocker=.95, slide=.09, fork=.08, rail=.0, jing=.08, disc=.08, stop=.05, sbell=.09); ONG = dict(key=.17, rocker=1.0, slide=.46, fork=.42, rail=.0, jing=.42, disc=.40, stop=.30, sbell=.46)      # 画面の外／画面の中（カメラの玉のほか）
    TK = dict(key=(450, 2400, .010, .075), rocker=(90, 700, .030, .16), slide=(500, 2400, .010, .075), fork=(600, 2500, .008, .04), rail=(400, 2000, .011, .075), jing=(400, 2000, .008, .03), disc=(250, 1600, .012, .06), stop=(300, 1600, .012, .06), sbell=(600, 2600, .008, .04)); cnt = 0; MIX = {}; HT = {round(e_[1], 3) for e_ in events() if 70 < e_[3] < 1000 and np.linalg.norm(bpos(e_[1]) - e_[2]) < 1e-6}; CG = dict(key=(.21, .24), slide=(.02, .15), rail=(.0, .12)); co = lambda n_, t: 1.0 if n_ % 12 in tones(chord(t)) else .30 if (n_ % 12 - ROOT[chord(t)]) % 12 in (2, 9) else .10      # 和音の大きさ（画面の外、中）
    for k, t, q, m, i in events():
        a, on, pan = place(q, t); beat8 = int(round((t % 3) / .375)) % 8; ac = {0: 1.0, 4: .92, 2: .88, 6: .88}.get(beat8, .82) * (1 + .05 * rg.normal()); hero = np.linalg.norm(bpos(t) - q) < .02 or (k == "rocker" and t < .01); far = sm((cams[int(t * 20) % 960][2] - 20) / 25); lo, hi, dc, g = TK[k]
        of = OFFG[k] * (3.6 if 0 < m < 57 and k == 'key' else 3 if k == 'key' and 70 < m < 1000 and round(t, 3) not in HT else 1); G = ac * (1.0 + .25 * far if hero else of + (max(of, ONG[k]) - of) * on * (min(1, .35 + 1.3 * a) * (1 - far) + far)); G *= 1 if hero or k in ('key', 'rocker') or not 0 < m < 1000 else co(m, t); MIX.setdefault((bar(t), "画面の玉" if hero else "画面の中" if on > .5 else "画面の外"), []).append((AM[k] * G) ** 2 * (m > 0))
        if m >= 1000:
            for j, n_ in enumerate(chn(m)): put("acc" if hero or on > .4 else "far", t + .012 * j, snd("kchord" if k == "key" else "chord", n_, 2 if hero else 1), .30 * ac * ((1.0 + .2 * far) if hero else (CG[k][0] + (CG[k][1] - CG[k][0]) * on) * (1 if k == 'key' else co(n_, t))), pan + (j - 1) * .06)
            cnt += 3
        elif m: put(BUS[k] if hero or on > .4 else "far", t, snd("bass" if k == "key" and m < 57 else "hbell" if k == "rocker" and m > 70 else dict(slide="glock", rail="glock", fork="hbell", disc="hbell", jing="cbell", stop="cbell", sbell="sbell").get(k, k), m, 2 if hero and ac > .95 else 1 if hero or on > .5 else 0), AM[k] * G, pan); cnt += 1
        put("mech", t, thud(lo, hi, dc), g * G * (1 if m else .9), pan)      # 物が当たる音。休符の鍵はフェルトの音だけ
        if k == "disc": put("acc", t, snd("jing", 88 + i, 1), .10 * G, pan)
    print("小節ごとの強さの割合（画面の玉／画面の中／画面の外）", [tuple(int(round(100 * sum(MIX.get((b_, w_), [0])) / sum(sum(MIX.get((b_, x_), [0])) for x_ in ("画面の玉", "画面の中", "画面の外")))) for w_ in ("画面の玉", "画面の中", "画面の外")) for b_ in range(16)])
    for n_ in range(16):      # 高さの無い機械の音：円盤のピン、玉の乗り移り
        T = 3.0 * n_
        for h in range(4): t = T + (C_S1 + .75 * h) % 3; a, on, pan = place(dirv(P0 + h * TAU / 4) * AD, t); put("mech", t, thud(250, 1600, .014), .34 * (.03 + 1.2 * a) * (.1 + .9 * on), pan)
        for c in (C_FLY, C_A1, C_K2e, TT - DWELL): a, on, pan = place(bpos(c), T + c % 3); put("mech", T + c % 3, thud(200, 1500, .014), .10 * (.05 + 1.4 * a), pan)
    step = 480; m_ = n // step; y = bus["mech"]      # 転がる音：木と真鍮の上を転がる低めの音。速さで明るさと大きさが変わる
    for k in range(NB):
        env = np.zeros((m_ + 1, 2))
        for i in range(m_ + 1):
            t = i * step / SR / SLOW; c = (t + 3 * k) % TT
            if C_FLY < c < C_L0 or C_L1 < c < C_S1 or C_A1 < c < C_K1 or C_K2e < c < TT - DWELL: v = np.linalg.norm(bpos((c + .01) % TT) - bpos(c)) / .01; a, on, pan = place(bpos(c), t); g = min(v, 7) / 5 * a ** 1.3; env[i] = g * math.cos(pan * math.pi / 2), g * math.sin(pan * math.pi / 2)
        env = np.stack([np.convolve(np.r_[env[-9:, j], env[:, j], env[:9, j]], np.hanning(19) / 9, "valid") for j in (0, 1)], 1); x = bp(rg.normal(0, 1, n), 160, 900); x /= x.std(); ti = np.arange(n) / step; wob = 1 + .25 * np.sin(TAU * ti / 23 + k); y += np.stack([x * wob * np.interp(ti, np.arange(m_ + 1), env[:, j]) for j in (0, 1)], 1) * .038
    # 部屋の響き：初めの反射 ＋ 高さごとに長さの違う残響（低い音2.8秒、高い音ほど早く消える）
    L = int(4.0 * SR); tl = np.arange(L) / SR; ir = np.zeros((L, 2))
    for lo, hi, rt in ((120, 350, 2.8), (350, 1000, 2.6), (1000, 2800, 2.0), (2800, 7000, 1.2)):
        for c_ in (0, 1): z = bp(rg.normal(0, 1, L), lo, hi); ir[:, c_] += z / z.std() * np.exp(-6.9 * tl / rt)
    ir *= (np.clip((tl - .022) / .05, 0, 1) ** .7)[:, None]; ir *= .23 / np.sqrt((ir ** 2).sum(0))
    for d_, g in ((.013, .10), (.019, .08), (.027, .07), (.036, .055), (.047, .045)):
        for c_ in (0, 1): ir[int((d_ + .0021 * c_) * SR), c_] += g
    send = bus["mel"] * .62 + bus["acc"] * .62 + bus["low"] * .28 + bus["mech"] * .22 + bus["far"] * .6; F_ = np.fft.rfft(send, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); wet = np.fft.irfft(F_, n, axis=0); dry = sum(bus.values()); print("響き/直接 dB", round(20 * math.log10(np.sqrt((wet ** 2).mean() / (dry ** 2).mean())), 1), {k: round(20 * math.log10(np.sqrt((v ** 2).mean()) + 1e-9), 1) for k, v in bus.items()})
    y = dry + wet; f = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(y, axis=0) * ((f > 30) * (1 + .18 / (1 + (f / 220) ** 2)) / (1 + (f / 9500) ** 4) ** .5)[:, None], n, axis=0); y /= np.abs(y).max()
    for k in range(4):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); r = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(r.split("I:")[1].split()[0])
        if k < 3: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .55, np.sign(y) * (.55 + .28 * np.tanh((np.abs(y) - .55) / .28)), y)
    k0_ = int(START * SLOW * SR); np.roll(y, -k0_, 0).astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path.replace("a.wav", "b.wav")], check=True)      # 動画の始まりに合わせた音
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
        for fi in range(a, e, st): ff.stdin.write(frame((fi + round(START * SLOW * FPS)) % NF, w_, h_).tobytes())
        ff.stdin.close(); ff.wait()
    elif c == "check": check()
