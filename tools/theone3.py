# theone3.py — THE ONE 三作目（12/25「独立しすぎ」）。ひとつながりの機械。16個の玉が同じ1本の道を回り、装置から装置へ手渡される
#   軸(3秒で1回転) → 太陽歯車 → 4つの歯車 → 外の輪(9秒で1回転、逆向き) → 輪の波が鍵盤を持ち上げ、玉を運ぶ
#   玉の1周48秒：鍵盤の波(8.25) → 渡し(4.5) → 軸のねじ(15) → すべり台(15) → 4枚の円盤の手渡し(3.75) → まっすぐ外へ(1.5) → 鍵盤
#   python3 tools/theone3.py check|audio|stills t,t|part a b out|prev
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import theone2 as O
from theone2 import B, Q, geneva9, chain, dirv, Y3, V3, TAU, psi, gen, WAL, BRS, GOLD, COP, BLK, VER, TEA, SAF, INK, IVO, sm, per, em_, DD, AD, RW, W, H, FPS, FL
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
    r1, r0 = 4.55, AD; r = RX + (r1 - RX) * sm(x / .10) if x < .10 else r0 + (r1 - r0) * (1 - ((x - .10) / .90) ** 1.25); return r * dirv(AE + TAU * TURN * x) + Y3 * (YL1 + (YB - YL1) * x)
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
TGC = [S3 + 1.5 + 1.125 * k for k in range(12)]      # すべり台の音板（玉がそこを通る時刻）
KEYS = [.375 + .75 * k for k in range(10)]              # 色のついた鍵
def machine(b, t, lod=2, odd=0):
    ps = ang(t); full = lod == 2; seg = 1 if full else 3
    b.rod(-Y3 * 2.3, Y3 * (YL1 + 1.2), .17, BRS); b.end()
    # 歯車の列：太陽 → 4つ → 外の輪（内歯・外歯）
    yg = -1.55; b.cone(Y3 * (yg - .14), Y3, dirv(ps), .28, 2.0, 2.0, 32, .22, GOLD); b.end()
    for k in range(4):
        a = P1 + k * TAU / 4; C = dirv(a) * 4.0; b.cone(C + Y3 * (yg - .12), Y3, dirv(2 * a - ps + math.pi + math.pi / 32), .24, 2.0, 2.0, 32, .22, (BRS, COP, BRS, COP)[k]); b.rod(C - Y3 * 2.2, C - Y3 * (1.0 if k else .62), .11, BLK); b.end()
    rg = -(t - 0) * wom + P1; b.ring(Y3 * yg, (0, 1, 0), 6.36, .17, WAL); b.end()
    if full:
        for k in range(96): d = dirv(rgo(t) + TAU * (k + .5) / 96); b.box(d * 6.08 + Y3 * yg, (.095, .14, .13), BRS, u=tuple(dirv(rgo(t) + TAU * (k + .5) / 96 + math.pi / 2)), v=(0, 1, 0), r=.02); (k % 6 == 5) and b.end()
    b.end(); b.cone(Y3 * (yg - .13), Y3, dirv(rgo(t) + (math.pi / 104 if odd else 0)), .26, 6.75, 6.75, 104, .24, BRS); b.end()
    # 波うつ輪（外の輪に固定）
    geneva9(b, 7, Y3 * (yg + .10), Y3, dirv(rg + math.pi / MC), .42, RL + .42, RL - .42, MC, AMP, TEA); b.end()
    # 鍵盤
    n = 84 if full else 42; pw = wom * (D1 - .22) / n
    for i in range(n):
        a = P1 - wom * .16 - pw * (i + .5); y = plank(a, t); x = (P1 - a) / wom; kc = min(range(10), key=lambda q: abs(KEYS[q] - x)); hot = abs(KEYS[kc] - x) < pw / wom / 2 + 1e-9; e = per(t, 3.0, KEYS[kc] % 3.0) if hot else 9; u = dirv(a); b.box(u * RL + Y3 * (y + .0), (.36, .03, RL * pw * .43), SAF if hot else IVO, em_(e, .30, .45), u=tuple(u), v=(0, 1, 0), r=.015)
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
        a0 = k * TAU / 4; C = dirv(a0) * DD; g = gen(t + TS_, k); geneva9(b, 8, C, Y3, dirv(a0 + math.pi + g), .14, RW, DD - AD - .02, 1.88, .095, TEA if k % 2 else IVO, DD); b.rod(C - Y3 * .95, C + Y3 * .1, .10, BLK); b.cyl(C + Y3 * .14, C + Y3 * .20, .22, GOLD); b.end()
    if full:
        for k in range(4): b.rod(dirv(k * TAU / 4) * 5.0 - Y3 * .95, dirv(k * TAU / 4) * .45 - Y3 * .95, .06, WAL)
        b.ring(-Y3 * .95, (0, 1, 0), .42, .10, WAL); b.end()
    # 軸のねじ
    n = 32 if full else 10; m = int((YL1 - YL0 + .7) / PIT * n); chain(b, [dirv(ps - (0 - O1) * 0 + ph0() - TAU * (y - YL0) / PIT) * (RX - .10) + Y3 * (y - .22) for y in np.linspace(YL0 - .25, YL1 + .25, m)], .085, GOLD, 0, 8); b.cyl(Y3 * (YL0 - .55), Y3 * (YL1 + .3), .34, WAL); b.end()
    for s in ((.24, -.24) if full else (.24,)): b.rod(dirv(AE + s) * (RX + .14) + Y3 * (YL0 - .1), dirv(AE + s) * (RX + .14) + Y3 * (YL1 + .5), .028, BRS)
    b.end()
    # 道（渡し と すべり台）
    for k, nn in ((0, 30), (1, 150)):
        P, S = tab(k); ii = np.linspace(0, 1600, nn // seg).astype(int)
        for s in ((1, -1) if full else (0,)):
            L_ = []
            for i in ii: d = P[min(i + 6, 1600)] - P[max(i - 6, 0)]; w = V3(d[2], 0, -d[0]); w /= np.linalg.norm(w); L_.append(P[i] + w * .12 * s - Y3 * .15)
            chain(b, L_, .034 if full else .07, BRS if s >= 0 else COP, 0, 10)
    if full:
        for k in range(4):      # すべり台の柱
            a = k * TAU / 4; d = dirv(a) * 5.0; top = 0
            for m_ in range(4):
                x = ((a - AE) / TAU % 1 + m_) / TURN
                if .07 < x < .97: q = sl_pos(x) - Y3 * .16; b.rod(q, d + Y3 * q[1], .028, WAL); top = max(top, q[1])
            b.rod(d - Y3 * 2.2, d + Y3 * (top + .15), .055, WAL); b.end()
        for k, tg in enumerate(TGC):
            p = bpos(tg); d = bpos(tg + .02) - bpos(tg - .02); d /= np.linalg.norm(d); w = np.cross(d, Y3); w /= np.linalg.norm(w); e = per(t, 3.0, tg % 3.0); L = .60 - .022 * k; q = p + Y3 * (.18 + .05 * math.exp(-e / .3) * abs(math.sin(e * 24))); b.box(q, (L, .022, .085), SAF, em_(e, .22, .5), u=tuple(w), v=tuple(np.cross(w, d)), r=.012); b.rod(q + w * L * .9, q + w * L * .9 - Y3 * .40, .016, BLK); b.rod(q - w * L * .9, q - w * L * .9 - Y3 * .40, .016, BLK)
            if k % 4 == 3: b.end()
        b.end()
    for k in range(NBALL): b.ball(bpos(t + 3 * k), RBL if full else .24, VER if k else VER); (k % 4 == 3) and b.end()
    b.end()
rgo = lambda t: -wom * t                                      # 外の輪の角
@functools.lru_cache(None)
def ph0(): return (AE - ang(S2)) % TAU       # 玉がねじの下に来た時、ねじの面がそこにある
PITCH = 13.5 + .06
def scene(t, D, nb=False):
    b = B(); b.m[0] = [*O.BG, 0, 0, 0, 0, 0]; machine(b, t); 
    if nb:      # となりの機械：外の輪どうしがかみ合い、動力は中央の1本から次々に伝わる（1台おきに鏡の動き）
        c = B(); c.m = b.m; machine(c, t, 0); c2 = B(); c2.m = b.m; machine(c2, t, 0, 1); ps_ = [np.array(q.p, float) for q in (c, c2)]; gs = [q.g[1:] if q.g[0] == 0 else q.g for q in (c, c2)]; 
        n = 3 if D < 70 else 4
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                if i == j == 0: continue
                q = ps_[(i + j) % 2].copy(); T = q[:, 0].astype(int)
                for ax, m in ((3, i), (5, j)):
                    if m % 2: 
                        q[:, ax] *= -1; seg_ = np.isin(T, [1, 3]); q[seg_, ax + 3] *= -1; o = ~seg_ & (T != 0); q[o, ax + 3] *= -1; o = (T == 2) | (T >= 5); q[o, ax + 6] *= -1
                    q[:, ax] += m * PITCH; q[np.isin(T, [1, 3]), ax + 3] += m * PITCH
                base = len(b.p); b.p.extend(q.tolist()); b.g.extend([base + x for x in gs[(i + j) % 2]])
    return b
def ease(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)
# カメラ：時刻, 玉への寄り(1＝玉を追う), 中心の高さ, 距離, 上向き°, 横°（玉の向きから）
CK = [(0, 1, .6, 6.5, 16, 222), (2.0, 1, .6, 7.2, 20, 198), (3.7, 1, .6, 9.0, 24, 165), (5.8, .6, 1, 19, 34, 115), (8.25, .55, 1.2, 19, 34, 78), (11.4, .8, 1.2, 12.5, 20, 55), (14.0, .92, 3, 8.5, 9, 46), (17.6, 0, 5.2, 50, 20, 34), (19.5, 0, 3, 74, 38, 28), (22.4, 0, 0, 125, 66, 22), (25.2, 0, 6, 50, 28, 32), (27.75, .9, 11, 11.5, 18, 38), (30.5, .75, 9, 14, 22, 26), (35, .62, 6, 17, 28, -20), (40, .6, 3, 15, 34, -70), (43.2, .45, 1, 13, 50, -108), (45.0, .4, .3, 11.5, 60, -126), (46.5, .7, .3, 10, 46, -136), (47.3, .95, .3, 7.6, 28, -138), (48, 1, .6, 6.5, 16, -138)]
def camera(t):
    t %= TT; K = np.array(CK, float); T_ = K[:, 0]; V = K[:, 1:].copy(); V[:, 2] = np.log(V[:, 2]); n = len(K); S = np.diff(V, axis=0) / np.diff(T_)[:, None]; dT = np.diff(T_); M_ = np.zeros_like(V)
    for i in range(n): a, c = S[(i - 1) % (n - 1)], S[i % (n - 1)]; ha, hc = dT[(i - 1) % (n - 1)], dT[i % (n - 1)]; w1, w2 = 2 * hc + ha, hc + 2 * ha; ok = a * c > 0; M_[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, c, 1)), 0)
    i = min(n - 2, max(0, int(np.searchsorted(T_, t, "right") - 1))); h = dT[i]; u = (t - T_[i]) / h; v = (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M_[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M_[i + 1]
    p = smooth()[int(round(t * FPS)) % NF]; X = p * v[0] + Y3 * v[1] * (1 - v[0]); return math.radians(v[4]), math.radians(v[3]), math.exp(v[2]), X
@functools.lru_cache(None)
def smooth(): P = np.array([bpos(i / FPS) for i in range(NF)]); w = np.hanning(43); w /= w.sum(); E_ = np.concatenate([P[-21:], P, P[:21]]); return np.stack([np.convolve(E_[:, k], w, "valid") for k in range(3)], 1)
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS)); O.camt = camt
reveal = lambda t: sm((t - 17.4) / 1.6) * (1 - sm((t - 24.0) / 1.6))      # となりの機械は、霧が晴れるように現れる
def setup(fi, W_, H_, nb=0):
    vt = (fi % NF) / FPS; az, el, D, X = camt(fi % NF); k = 4 / D; b = scene(vt, D, nb); Q.FL = FL; p = Q.place(b, -X * k, k, D); q = p[:, 0] == 7; p[q, 17] /= k; q = p[:, 0] == 1; p[q, 9] = np.maximum(p[q, 9], .8 * 4 / (FL * W_)); g = np.array(b.g, np.int32); Fd = V3(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)); E = Fd * 4; F = -Fd; R_ = np.cross(F, Y3); R_ /= np.linalg.norm(R_); return vt, D, X, k, b, p, g, E, F, R_, np.cross(R_, F)
def frame(fi, W_=W, H_=H):
    wt = reveal((fi % NF) / FPS); r = [(w, *base(fi, W_, H_, q)) for q, w in ((0, 1 - wt), (1, wt)) if w > .002]; col = sum(q[0] * q[1] for q in r).astype(np.float32); return O.post(fi, col, max(r, key=lambda q: q[0])[2], W_, H_)
def base(fi, W_, H_, nb):
    vt, D, X, k, b, p, g, E, F, R_, U = setup(fi, W_, H_, nb); f = FL * W_; pr = p.astype(np.float32); mt = np.array(b.m, np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); fp = O.ptr; lib.set_env(0, ctypes.c_float(6.0), ctypes.c_float(14.)); lib.render(fp(col), fp(dep), W_, H_, fp(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, fp(mt), fp(cam), fp(O.BG)); return col, dep
def events():   # 全部、玉が何かに触れた時刻
    ev = []; c_ = lambda t: int(((t + 1e-4) % TT) // 3) % 8; ad = lambda t, *a: ev.append((t % TT, *a)); la = O.ladder
    for n in range(16):
        T = n * 3.0; c = n % 8; th = (O.TH1 if n < 8 else O.TH2)[c]
        ad(T, O.ROOT[c], 0, 1, .5, "L"); ad(T + 1.5, O.ROOT[c] + 7, 0, .6, .5, "L"); ad(T, th, 0, 1, .5, "T")
        for k, x in enumerate(KEYS): t = T + x % 3; ad(t, (la(c_(t), 62, 9) * 2)[k] + 12 * (k > 8), 1, .62, .15 + .07 * k, "A")
        for k, x in enumerate(TGC): t = T + x % 3; ad(t, la(c_(t), 62, 9)[max(0, 8 - k * 8 // 11)], 2, .55, .85 - .06 * k, "E")
        for h in range(4): t = T + h * .75; ad(t, la(c_(t), 57, 6)[(0, 2, 3, 1)[h]], 0, .8, .5, "D")
        ad(T + S1 % 3, la(c_(T + S1 % 3), 74, 3)[1], 1, .6, .3, "S"); ad(T + S2 % 3, la(c_(T + S2 % 3), 57, 3)[2], 1, .6, .6, "S")
    return ev
def gains(t):
    az, el, D, X = camera(t); far = sm(math.log(D / 40) / math.log(125 / 40)); c = t % TT; f = lambda a, b: sm((c - a + 1.2) / 1.2) * (1 - sm((c - b) / 1.6)); st = dict(A=max(f(0, S1), 1 - sm((TT - c) / 1.2)), S=f(S1, S3), E=f(S3, S4), D=f(S4, TT)); g = {k: .30 + .62 * v + .25 * far for k, v in st.items()}; g.update(L=.8 + .3 * far, T=.85, P=.5 + .5 * sm((D - 12) / 30), X=.15 + .85 * far); return g
def check():
    c = np.arange(0, TT, .01); P = np.array([bpos(x) for x in c]); d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1) / .01; print("玉の速さ 最大", d.max().round(2), "手渡しの切れ目での飛び", [float(np.linalg.norm(bpos(s + 1e-6) - bpos(s - 1e-6)).round(5)) for s in (S1, S2, S3, S4, S5, TT)]); G = np.array([[bpos(t + 3 * k) for k in range(16)] for t in np.arange(0, 3, .05)]); print("玉どうしの最小の間", min(np.linalg.norm(q[i] - q[j]) for q in G for i in range(16) for j in range(i)))
    A, Bp = tab(0)[0][::20], tab(1)[0][::10]; print("渡しとすべり台の間", np.linalg.norm(A[:, None] - Bp[None], axis=2).min().round(2)); a = [np.array(sorted(np.round(np.array(scene(t, 10).p, float)[:, 3:6], 5).tolist())) for t in (0, 48)]; print("48秒で戻るずれ", np.abs(a[0] - a[1]).max(), "部品", len(a[0])); q, r = camera(0), camera(TT - 1e-9); print("カメラ", [(math.degrees(r[0] - q[0]) + 180) % 360 - 180, r[1] - q[1], r[2] - q[2]], np.abs(r[3] - q[3]).max())
def _pv(i): cv2.imwrite(f"/tmp/pv4/{i:05d}.jpg", frame(i, 360, 640)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93])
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
