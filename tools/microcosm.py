# microcosm.py — 視点と次元（KINETIC CANON の発展版。12/24 持ち主の指示）。1080x1920・60コマ・30秒ループ
#   運動は micro_phys.py。同じ装置が 33.3倍ずつ入れ子になっていて（赤い玉の中が1つ下の段）、30秒でちょうど1段ぶん離れる＝最初と同じ画面になる
#   場面の切り替え・変形は使わない。1つの空間を1台のカメラが離れていくだけで、見えるものの役割が変わる
#   python3 tools/microcosm.py check|stills t,t|audio|part a b out
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import kineticcanon as K
from kineticcanon import B, WAL, BRS, COP, IVO, BLK, ROSE, CHC, PN, ptr
import micro_phys as M
from micro_phys import *
W, H, FPS, SR = 1080, 1920, 60, 48000; BD = "build_micro"; os.makedirs(BD, exist_ok=True); K.BD = BD; OFF = 2.0; FL = 5.0; BG = np.array([1.36, 1.225, 1.00], np.float32)
RED = (.74, .13, .06); CG = [(.80, .42, .08), (.05, .36, .40), (.14, .24, .56), (.32, .52, .20)]   # 振り子・溝・玉の色（4系統）
CO = [RED] + [CHC[i] for i in (1, 2, 3, 4, 5, 6, 7)]; IV2 = WAL
pol = lambda R, a, y: np.array([R * math.sin(a), y, R * math.cos(a)])      # 方位 a（手前が 0、右が 90度）
per = lambda t, T, o=0: (t - o + 1e-7) % T
em_ = lambda e, k=.16, a=.55: a * math.exp(-e / k) if e < 1.2 else 0
cs = lambda c, g=.8: (*c, g, 0)
CC_, NLAY = .125, 8
def tube(b, P_, rad, c, em=0, ch=16):   # 点の列を丸棒でつなぐ（近いものどうしを組にして速くする）
    for i in range(len(P_) - 1):
        b.rod(P_[i], P_[i + 1], rad, c, em)
        if i % ch == ch - 1: b.end()
    b.end()
@functools.lru_cache(None)
def lib_():
    opt = os.environ.get("HYPEROPT", "-O3"); so = f"{BD}/h{opt}.so"; src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hyper.c")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.run(["gcc", opt, "-g", "-march=native", "-ffast-math", "-shared", "-fPIC", src, "-o", f"{so}.{os.getpid()}", "-lm"], check=True); os.replace(f"{so}.{os.getpid()}", so)
    return ctypes.CDLL(os.path.abspath(so))
def env_(d, e=.05):   # hyper.c の env と同じ明かり（ガラスの映り込み用）
    ss = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1)); bx = lambda u, a, b: ss(a - e, a + e, u) * (1 - ss(b - e, b + e, u)); x, y, z = d[..., 0], d[..., 1], d[..., 2]; iy = 1 / np.maximum(y, .05); t = bx(x * iy, -1.35, .35) * bx(z * iy, -.35, 1.15) * ss(.05, .35, y) * 3.1; mx = np.maximum(-x, .05); l = bx(z / mx, .10, .62) * bx(y / mx, -.75, 1.0) * ss(.05, .3, -x) * 1.5; px = np.maximum(x, .05); q = bx(z / px, -.75, -.42) * bx(y / px, -.9, 1.3) * ss(.05, .3, x) * 1.7
    return (t + l * .7 + .62 * (1 - .8 * ss(.25, .6, x) * (1 - ss(.72, .95, x))))[..., None] * np.array([1, .96, .89]) + q[..., None] * np.array([.8, .9, 1.0])
def level(t, full=True):   # 1段ぶんの部品（段の中の座標）
    b = B(); b.m[0] = [*BG, 0, 0, 0, 0, 0]; w4 = W4 * t; th = [2 * math.pi * n * t / TT for n in NS]
    if full:
        # A：軸・歯車・8つの玉
        b.cyl((0, -1.62, 0), (0, YS[0] - .02, 0), .013, BRS); lay = pol(CC_, math.pi * .75, 0); b.cyl(lay + (0, -1.60, 0), lay + (0, YS[0] - .06, 0), .009, BLK); b.end()
        for i, n in enumerate(NS):
            y = YS[i] - .072; a = th[i]; rm, rl = CC_ * NLAY / (NLAY + n), CC_ * n / (NLAY + n); zm, zl = NLAY * 3, n * 3; dep = .55 * 2 * rm * math.pi / zm; e = per(t, TT / n); g = em_(e, a=.9)
            b.cone((0, y - .008, 0), (0, 1, 0), pol(1, a + math.pi * .75, 0), .016, rm, rm, zm, dep, COP if i % 2 else BRS); al = -2 * math.pi * NLAY * t / TT + math.pi * 1.75 + math.pi / zl
            b.cone(lay + (0, y - .008, 0), (0, 1, 0), pol(1, al, 0), .016, rl, rl, zl, dep, BRS if i % 2 else COP)
            p = pol(RO, a, YS[i]); q = pol(RO, a, y); b.rod(pol(rm * .6, a, y), q, .0075, IV2); b.rod(pol(rm * .6, a, y), pol(-.12, a, y), .0075, IV2); b.ball(pol(-.12, a, y), .018, BLK); b.rod(q, p - np.array([0, RC + .001 if i == 0 else 0, 0]), .0060, IV2)
            if i: b.ball(p, RBL, cs(CO[i]), .06 + g)
            b.end()
        # らせんのレール：赤い玉の動きの履歴が、そのまま形になったもの
        ys = np.arange(Y0, YTOP + .001, .0215); tube(b, [pol(RO, W4 * (t - (y - Y0) / VV), y) for y in ys], RR_, (.72, .30, .16, .75, 1), .05, 14); b.rod(pol(RO, w4, YS[0] + RC + .002), pol(RO, w4, Y0), .006, IV2)
        for k in range(6): y = Y0 + .06 + k * .30; a = W4 * (t - (y - Y0) / VV); b.rod((0, y, 0), pol(RO, a, y), .006, IV2)
        b.cyl((0, YS[0] - .02, 0), (0, 2.0, 0), .010, BRS); b.end()
        # 振り子を支える輪と柱
        b.ring((0, YP, 0), (0, 1, 0), RHO, .014, WAL); b.end()
        for k in range(4): a = k * math.pi / 2 + .32; b.rod((0, 1.86, 0), pol(RHO, a, YP), .010, WAL); b.end()
        b.cyl((0, 1.83, 0), (0, 1.89, 0), .05, WAL); b.end()
        for j, q in enumerate(RUN):
            f, L, al, c = q["phi"], LS[j], alpha(j, t), CG[j]; u, v = pol(1, f, 0), pol(1, f + math.pi / 2, 0); hit = per(t, T4, TJ[j]); sw = per(t, T4 / KS[j], TJ[j]); pv = pol(RHO, f, YP)
            bob = pv + u * L * math.sin(al) - np.array([0, L * math.cos(al), 0]); arm = pv + u * AA * math.cos(al) + np.array([0, AA * math.sin(al), 0])
            b.cyl(pv - v * .05, pv + v * .05, .020, BRS); b.rod(pv, bob, .0075, BLK); b.ball(bob, rb, cs(c), .05 + em_(sw, a=.35) + em_(hit, .25, .7)); b.rod(pv, arm, .010, IV2); b.ball(arm, .026, cs(c), em_(sw, a=.4)); b.end()
            # 縦の案内（玉がまわらないように）、坂、戻り坂、柱
            top = q["yrel"] + .05
            for s in (1, -1): b.rod(pol(RO + .045, f, Y0) + v * s * .030, pol(RO + .045, f, top) + v * s * .030, .0045, BLK)
            post = pol(RHO + .10, f, 0) + v * .10; yb = q["yr"][-1] - .06; b.rod(post + (0, yb, 0), post + (0, YP, 0), .009, WAL); b.rod(post + (0, YP, 0), pol(RHO, f + .10, YP), .009, WAL); b.end()
            for xs, yy, dw in ((q["x"], q["y"], .018), (q["xr"], q["yr"], .018)):
                ii = np.linspace(0, len(xs) - 1, 9).astype(int)
                for s in (1, -1):
                    for a_, c_ in zip(ii[:-1], ii[1:]): b.rod(pol(RHO - xs[a_], f, yy[a_] - .034) + v * s * dw, pol(RHO - xs[c_], f, yy[c_] - .034) + v * s * dw, .0045, BRS)
                m_ = ii[4]; b.rod(pol(RHO - xs[m_], f, yy[m_] - .040), post + (0, yy[m_] - .040, 0), .006, BLK)
            b.end()
            for k in range(q["m"]): R_, y = runner(j, t + k * T4); b.ball(pol(R_, f, y), r, cs((.028, .026, .025)), .04)
            b.end()
    # まわりの輪：山の数 3・4・5・6 の波の溝。4本で1つの回転
    for j in range(4):
        n = 20 * KS[j] if full else 10 * KS[j]; us = np.linspace(0, 2 * math.pi, n + 1); sw = per(t, T4 / KS[j], TJ[j]); tube(b, [pol(RD + .012 * (j - 1.5), u + w4, groove(j, u)) for u in us], .0125, (*CG[j], .8, 0), .03 + em_(sw, .2, .22), 12)
    for s in (1, -1): b.ring((0, YP + s * .215, 0), (0, 1, 0), RD, .020, BRS); b.end()
    for k in range(12): a = w4 + k * math.pi / 6; b.rod(pol(RD, a, YP - .215), pol(RD, a, YP + .215), .008, BRS); b.end()
    for k in range(3):   # 球の骨。輪と一緒に回り、下の腕につながる
        a = w4 + k * 2 * math.pi / 3 + math.pi; tube(b, [CEN + pol(RS * math.sin(q), a, RS * math.cos(q)) for q in np.linspace(.02, math.pi - .02, 26)], .012, (.70, .22, .12, .75, 1), .04, 9)
    b.cyl((0, CEN[1] + RS - .05, 0), (0, CEN[1] + RS + .04, 0), .07, BRS); b.end(); return b
IDX = {0: ([(3, 0)], [6]), 1: ([(3, 0), (6, 0)], [9]), 2: ([(3, 0)], [6, 7, 8, 15]), 3: ([(3, 0), (6, 0)], [9, 10]), 4: ([(3, 0)], [9, 10]), 5: ([(3, 0)], [12, 13, 14, 16])}   # 種類ごとの、位置の列と長さの列
RAD = {1: 9, 3: 9, 4: 10}
def place(b, off, k, D):   # 段の部品を、カメラ用の大きさへ（P' = off + k P）。画面で細くなりすぎる棒は 0.55 画素まで太らせる
    p = np.array(b.p, float); t = p[:, 0].astype(int)
    for ty, (ps, ls) in IDX.items():
        m = t == ty
        if not m.any(): continue
        for c, _ in ps: p[np.ix_(m, [c, c + 1, c + 2])] = p[np.ix_(m, [c, c + 1, c + 2])] * k + off
        for c in ls: p[m, c] *= k
        if ty in RAD: p[m, RAD[ty]] = np.maximum(p[m, RAD[ty]], .55 * 4 / (FL * W))
        if ty == 5: p[m, 15] = p[m, 15]
    return p
cc = lambda t: pol(RO, W4 * t, YS[0])   # 赤い玉の位置（段の中）
AC = np.array([0, -.86, 0])
# カメラ：時刻(動画), 横°, 上°, 距離(段0の単位), 見る点
D0 = 4.35; DE = D0 / S
KEY = [(0, 0, 1.5, D0, (0, -.86, 0)), (3.6, 0, 1.5, D0, (0, -.86, 0)), (6.4, 10, 40, 4.6, (0, -.78, 0)), (9.4, 16, 9, 5.6, (0, -.15, 0)), (12.6, 24, 8, 7.4, (.0, .35, 0)), (15.4, 10, 2.5, 9.0, (0, .62, 0)), (17.0, 4, 1.5, 9.3, (0, .72, 0)), (18.9, 0, 1.5, 13.4, (0, .5, 0)), (21.2, 24, 36, 17.0, (0, .3, 0)), (23.1, 50, 30, 33, (0, .1, 0)), (24.8, 60, 19, 66, (0, .1, 0)), (27.6, 14, 3, DE * .97, (0, .1, 0)), (30, 0, 1.5, DE, (0, .1, 0))]
@functools.lru_cache(None)
def camtab():
    T_ = np.array([k[0] for k in KEY]); V = np.array([[k[1], k[2], math.log(k[3]), *k[4]] for k in KEY]); n = len(KEY); Mm = np.zeros_like(V)
    for i in range(1, n - 1): a, c = (V[i] - V[i - 1]) / (T_[i] - T_[i - 1]), (V[i + 1] - V[i]) / (T_[i + 1] - T_[i]); Mm[i] = np.where(a * c > 0, 2 * a * c / np.where(a + c == 0, 1, a + c), 0)
    out = []
    for f in range(1800): t = f / 60; i = min(n - 2, int(np.searchsorted(T_, t, "right") - 1)); h = T_[i + 1] - T_[i]; u = (t - T_[i]) / h; out.append((2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * Mm[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * Mm[i + 1])
    return np.array(out)
def camera(fi):
    az, el, lD, *X = camtab()[fi % 1800]; D = math.exp(lD); t = (fi % 1800) / FPS + OFF; X = np.array(X); w = min(1, max(0, (D - 14) / (DE - 14))); Xb = (AC - cc(t)) / S + CEN; return math.radians(az), math.radians(el), D, X + w * (Xb - X)   # 離れるほど、見る点が1つ上の段の中心へ移る
def frame(fi, W_=W, H_=H):
    t = (fi % 1800) / FPS + OFF; az, el, D, X = camera(fi); k = 4 / D; L = level(t); parts, mats, g0 = [], [], [0]; Fd = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); E = Fd * 4; F = -Fd; R_ = np.cross(F, (0, 1, 0)); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); f = FL * W_; Es = []
    # 段：-1（赤い玉の中）、0、+1。置き方 P' = off + k·S^-n (P - 中心)…
    LV = []; c0 = cc(t); LV.append((0, -X * k, k)); LV.append((-1, (c0 - CEN * S - X) * k, k * S)); k1 = k / S; LV.append((1, (CEN - c0 / S - X) * k, k1)); c1 = CEN - c0 / S
    if D > 60: LV.append((2, None, None)); LV.pop()
    for n, off, kk in LV:
        px = RS * kk * f / 4
        if px < 4: continue
        b = L if px > 75 * W_ / W else level(t, False); p = place(b, off, kk, D); g = np.array(b.g); keep = np.ones(len(p), bool); m0 = len(mats)
        p[:, 1] += m0; mats += b.m
        # 霞の向こうの部品は省く（組ごと）
        for i in range(len(g) - 1):
            q = p[g[i]:g[i + 1]]
            if not len(q): continue
            d = (q[:, 3:6] - E) @ F; ex = np.abs(q[:, 9:12]).max() if False else 0
            if d.min() > 11.5 and n == 1: continue
            parts.append(q); g0.append(g0[-1] + len(q))
        Es.append((off + CEN * kk, RS * kk))
    pr = np.concatenate(parts).astype(np.float32); g = np.array(g0, np.int32); mt = np.array(mats, np.float32); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep, acc = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32), np.zeros((H_, W_), np.float32); lib = lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(WAL[:3])).sum(1) < 1e-4, 1, np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0)); lib.set_env(0, ctypes.c_float(6.4), ctypes.c_float(11.0))
    lib.render(ptr(col), ptr(dep), W_, H_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(mt), ptr(cam), ptr(BG))
    yy = np.linspace(-1, 1, H_)[:, None, None]; 
    # 玉のガラス（ふちだけ光る球）。どの段の球も同じ描き方
    for c, R in Es:
        v = c - E; z = v @ F; 
        if z < R * 1.2: continue
        cx, cy, rp = W_ / 2 + v @ R_ / z * f, H_ / 2 - v @ U / z * f, R / math.sqrt(z * z - R * R) * f
        if rp > 1.6 * W_: continue
        fa = 1 - sm((rp / W_ - .55) / .6); x0, x1, y0, y1 = [int(q) for q in (max(0, cx - rp - 2), min(W_, cx + rp + 3), max(0, cy - rp - 2), min(H_, cy + rp + 3))]
        if x1 <= x0 or y1 <= y0 or fa <= 0: continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]; X_, Y_ = (xx_ + .5 - cx) / rp, (cy - yy_ - .5) / rp; rr = np.hypot(X_, Y_); nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1)); cov = np.clip((1 - rr) * rp + .5, 0, 1); fr = (dep[y0:y1, x0:x1] > z - R * 1.02) * cov * fa; N_3 = X_[..., None] * R_ + Y_[..., None] * U - nz[..., None] * F; rd = F - 2 * (N_3 @ F)[..., None] * N_3; fz = (.045 + .955 * (1 - nz) ** 5)[..., None]; back = env_(F - 2 * (-(X_[..., None] * R_ + Y_[..., None] * U + nz[..., None] * F) @ F)[..., None] * -(X_[..., None] * R_ + Y_[..., None] * U + nz[..., None] * F)) * .035
        big = 1 - sm((rp - 40 * W_ / W) / (110 * W_ / W)); thick = np.clip(1 / np.maximum(nz, .12) - 1, 0, 6); tr = np.exp(-thick[..., None] * np.array([.05, .30, .36]) - np.array([.008, .085, .105]) * (1 + 34 * big)); o = col[y0:y1, x0:x1]; g_ = o * tr * (1 - fz) + env_(rd, .16) * fz * (.55 + .45 * big) + back * .1 * np.array([1, .5, .4]) + np.array([.34, .030, .012]) * (1.9 * big) * (.35 + .65 * np.clip(-.42 * X_ + .72 * Y_ + .52 * nz, 0, 1))[..., None]; o[:] = o + (g_ - o) * fr[..., None]
    def line(Q, al, rgb, w=1.8):
        Q = np.asarray(Q, float) - E; z = Q @ F; q = np.stack([W_ / 2 + Q @ R_ / np.maximum(z, .1) * f, H_ / 2 - Q @ U / np.maximum(z, .1) * f, np.where(z < .1, 0, np.linalg.norm(Q, axis=1)), np.broadcast_to(al, len(Q))], 1).astype(np.float32); c = np.array(rgb, np.float32); lib.strip(ptr(col), ptr(dep), ptr(acc), W_, H_, ptr(q), len(q), ctypes.c_float(w * W_ / W), ptr(c))
    out = np.zeros_like(col); lib.dof(ptr(col), ptr(np.minimum(dep, 30).astype(np.float32)), ptr(out), W_, H_, ctypes.c_float(4.0), ctypes.c_float(15.0 * W_ / W), ctypes.c_float(30.0 * W_ / W)); col = out
    u = np.linspace(0, 2 * math.pi, 73)   # 玉の軌道（円。横から見ると往復の線）
    for n, off, kk in LV:
        pxo = RO * kk * f / 4
        if not 60 * W_ / W < pxo: continue
        al = .42 * min(1, (pxo * W / W_ - 60) / 60)
        for i in range(8):
            pts = np.stack([RO * np.sin(u), 0 * u + YS[i], RO * np.cos(u)], 1) * kk + off; z = (pts - E) @ F; line(pts, al * np.clip((10 - z) / 4, 0, 1), np.array(CO[i]) * .7)
    c = np.maximum(col, 0)
    q = cv2.resize(np.minimum(c, 8), (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA); hi = np.maximum(q - 1.9, 0); bl = cv2.GaussianBlur(hi, (0, 0), 3 * W_ / W) * .5 + cv2.GaussianBlur(hi, (0, 0), 14 * W_ / W) * .35; c = c + cv2.resize(bl, (W_, H_)) * .30   # 明るい所のにじみ
    xx = np.linspace(-1, 1, W_)[None, :, None]; c = c * (1 - .20 * np.clip(xx ** 2 * .45 + yy ** 2 * .55, 0, 1)) * .82; c = np.clip(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0, 1) ** (1 / 2.2)   # フィルム調の階調
    rg = np.random.default_rng(fi % 1800); gr = rg.normal(0, 1, (H_, W_, 1)).astype(np.float32); c = c + gr * .010 * (1 - .6 * c); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)
# 音：全部、部品が決まった場所を通った・当たった時刻から作る。大きさだけが視点の近さで変わる（同じ音が、寄ると旋律、離れると和音やリズムになる）
LOWC = [38, 45, 47, 42, 43, 38, 43, 45]; TRI = [(62, 66, 69), (61, 64, 69), (62, 66, 71), (61, 66, 69), (62, 67, 71), (62, 66, 69), (62, 67, 71), (61, 64, 69)]; MEL_ = [78, 76, 74, 73, 71, 69, 71, 73]
def events():
    e = []; c = lambda t: int((t + 1e-6) % TT // 3.75)
    for i, n in enumerate(NS):       # A の玉が手前を通る（8つの周期）
        for k in range(n): t = k * TT / n; q = TRI[c(t)]; e.append((t, q[i % 3] + 12 * (i // 3), .30 + .08 * i, .52 - .022 * i, .5 + .05 * (i - 3.5), "A"))
    for j, K_ in enumerate(KS):      # 振り子が最下点を通る（3:4:5:6）
        for k in range(4 * K_): t = (TJ[j] + k * T4 / K_) % TT; q = c(t); m = (LOWC[q], LOWC[q] + (7 if q not in (2, 3) else 7), TRI[q][0] - 0, TRI[q][1])[j]; e.append((t, m, (0, .1, .45, .5)[j], (.86, .52, .36, .32)[j], (.44, .5, .62, .36)[j], "P"))
    for j in range(4):               # 玉がおもりに当たる
        for k in range(4): t = (TJ[j] + k * T4) % TT; q = c(t); m = MEL_[q] if TJ[j] in (0.0, 3.75) else (TRI[q][2] + 12 if TJ[j] == 4.5 else TRI[q][0] + 12); e.append((t, m, .30, .80 if TJ[j] in (0.0, 3.75) else .50, .5, "H"))
    return sorted(e)
def view(t):   # 視点の近さ（0＝最初の寄り、1＝1つ上の段の同じ寄り）
    return (camtab()[int(round((t - OFF) % TT * FPS)) % 1800][2] - math.log(D0)) / math.log(1 / S)
bump = lambda u, c, w: max(math.exp(-((u - c + k) / w) ** 2) for k in (-1, 0, 1))
GAIN = {"A": lambda u: .42 + .75 * bump(u, 0, .13), "P": lambda u: .50 + .60 * bump(u, .20, .16), "H": lambda u: .72 + .45 * bump(u, .16, .20)}
def audio(path):
    import gearcanon as G_
    n = int(TT * SR); y = np.zeros((n, 2)); dec = {"A": .75, "P": .85, "H": 1.5}; vc = functools.lru_cache(None)(lambda m, q, nm: (lambda x: x / np.abs(x).max() * np.exp(-np.arange(len(x)) / SR / dec[nm]))(G_.voice(m, q)))
    for t, m, q, g, pan, nm in events(): x = vc(m, q, nm) * g * GAIN[nm](view(t)); i = (np.arange(len(x)) + int(round((t - OFF) * SR))) % n; np.add.at(y[:, 0], i, x * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * math.sin(pan * math.pi / 2))
    tt = (np.arange(n) / SR + OFF) % TT; ci = (tt // 3.75).astype(int); uu = np.interp(np.arange(n), np.arange(0, n + 1, 4800), [view((k * .1 + OFF) % TT) for k in range(n // 4800 + 1)]); pd = .018 + .075 * np.exp(-((uu - .45) / .22) ** 2)   # 輪の溝をたどる腕：動く速さに合わせて鳴る持続音（4本で和音）
    for j, K_ in enumerate(KS):
        f = np.array([440 * 2 ** (((LOWC[q] + 12, TRI[q][0], TRI[q][1], TRI[q][2])[j] - 69) / 12) for q in range(8)])[ci]; ph = 2 * np.pi * np.cumsum(f) / SR; edge = np.minimum(tt % 3.75, 3.75 - tt % 3.75); sp = np.abs(np.cos(2 * np.pi * K_ * (tt - TJ[j]) / T4)); x = (np.sin(ph) + .28 * np.sin(2 * ph) + .10 * np.sin(3 * ph)) * sp ** 1.3 * np.minimum(1, edge / .10) * pd * (1, .8, .7, .62)[j]; pn = (.38, .62, .30, .70)[j]; y[:, 0] += x * math.cos(pn * math.pi / 2); y[:, 1] += x * math.sin(pn * math.pi / 2)
    rg = np.random.default_rng(5); L = int(2.6 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .62)[:, None]; F = np.fft.rfft(y, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F * (1 / (1 + (fr / 3000) ** 2) * (fr > 180))[:, None], n, axis=0); y += wet * (.18 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    print(" ".join(s.split()), "音", len(events()), "つなぎ目", np.abs(y[0] - y[-1]).max())
def part(a, b, out):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
def check():
    w = {}
    for t, *_, nm in events(): w[nm] = max(w.get(nm, 0), min(1 - math.cos(2 * math.pi * n * t / TT) for n in NS) if nm == "A" else min(abs(alpha(j, t)) for j in range(4)) if nm == "P" else min(abs(math.hypot(runner(j, t + k * T4 - 1e-9)[0] - RHO + XH, 0)) for j in range(4) for k in range(3) if abs((t - TJ[j]) % T4) < 1e-6))
    print("音の時刻での位置のずれ", {k: f"{v:.1e}" for k, v in w.items()}); a = place(level(OFF), np.zeros(3), 1., 1.); b = place(level(OFF + 30), np.zeros(3), 1., 1.); print("30秒で部品が戻るずれ", np.abs(np.sort(a, 0) - np.sort(b, 0)).max(), "部品", len(a)); from collections import Counter; k = Counter(round(t, 3) for t, *_ in events()); print("同時に鳴る数の多い瞬間", k.most_common(4))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".5")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2))
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif c == "check": check()
