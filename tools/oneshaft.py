# oneshaft.py — 1本の軸（動力源は1つだけ）。計算は oneshaft_phys.py、描画は hyper.c。1080x1920・60コマ・30秒ループ
#   python3 tools/oneshaft.py check|clear|stills t,t|audio|part a b out
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import microcosm as Q
from kineticcanon import B, WAL, BRS, COP, BLK, CHC, ptr
from oneshaft_phys import *
W, H, FPS, SR = 1080, 1920, 60, 48000; BD = "build_shaft"; os.makedirs(BD, exist_ok=True); Q.BD = BD; OFF = 2.0; FL = 3.2; BG = Q.BG
AX = [(.72, .11, .05), (.82, .46, .06), (.03, .33, .38)]; cs = lambda c, g=.8: (*c, g, 0); RED = (.74, .10, .05); PLT = (.86, .80, .68, .15, 0); GOLD = (.86, .62, .27, .85, 1)
PIV = [1.45, 1.60, 1.75]; AMP = .25; EP = [(PIV[d] - YS_) * math.tan(AMP) for d in range(3)]; SP = 1.24; UP_ = np.array([0, 1., 0]); QS = -1.08
per, em_, sm = Q.per, Q.em_, Q.sm
def D3(d): return v3(KD[d], 0), v3(ND[d], 0)
def P3_(d, s, y, n=0.0): k, nn = D3(d); return k * s + nn * (RB + n) + UP_ * y
def off_(d, ph, e): return e * (math.sin(ph) * UP_ - math.cos(ph) * D3(d)[1])      # 軸のまわりの円運動
EXT = {}
for d in range(3):
    for i in range(-MH_, MH_ + 1): EXT[d, i] = max(-(p @ ND[d]) for (_, _, p), q in zip(PTS, ROW[d]) if q == i) + .11
CHM = [i for i in range(-MH_, MH_ + 1) if i % 2 == 0]                       # 音板のある列（1つおき、7枚）
ttop = lambda d, i: ((math.pi / 2 - QP * i) / (2 * math.pi) % 1) * TT / NR[d]     # 列 i が一番上に来る時刻
@functools.lru_cache(None)
def static():
    b = B(); b.m[0] = [*BG, 0, 0, 0, 0, 0]; b.cyl((0, -.10, 0), (0, 0, 0), 2.75, PLT, rr=.03); b.end()
    for d in range(3):
        k, n = D3(d)
        for s in (-1.42, -.98, .98, 1.46):   # 軸受けの柱
            c = P3_(d, s, 0); b.rod(c, c + UP_ * (YS_ - .05), .020, WAL); b.box(c + UP_ * YS_, (.022, .050, .050), WAL, u=tuple(k), v=(0, 1, 0), r=.01); b.box(c + UP_ * .012, (.05, .012, .05), WAL, u=tuple(k), v=(0, 1, 0), r=.006)
        b.end()
        for i in range(-MH_, MH_ + 1):       # 横木の奥の案内棒
            s = i * RW; c = k * s - n * EXT[d, i]; b.rod(c, c + UP_ * (YB[d] + EC + .05), .0085, BLK)
            if i % 4 == 3: b.end()
        b.end()
        for s in (-.95, .95): b.rod(P3_(d, s, 0, .46), P3_(d, s, YB[d] + EC + .045, .46), .012, WAL)
        b.rod(P3_(d, -.95, YB[d] + EC + .045, .46), P3_(d, .95, YB[d] + EC + .045, .46), .012, WAL); b.end()
        # 振り子の柱
        for q in (-.20, .20): pass
        c = P3_(d, SP + .10, 0); b.rod(c - n * .30, c - n * .30 + UP_ * PIV[d], .016, WAL); b.rod(c - n * .30 + UP_ * PIV[d], P3_(d, SP + .10, PIV[d]), .014, WAL); b.rod(P3_(d, SP + .10, PIV[d]), P3_(d, SP - .03, PIV[d]), .010, BRS); b.end()
    c = P3_(2, 1.70, 0, .47); b.rod(c, c + UP_ * YS_, .018, WAL); b.end(); return b
def scene(t):
    s0 = static(); b = B(); b.p, b.g, b.m, b.mi = list(s0.p), list(s0.g), [list(m) for m in s0.m], dict(s0.mi); hh = [[hgt(d, i, t) for i in range(-MH_, MH_ + 1)] for d in range(3)]
    for d in range(3):
        k, n = D3(d); th = theta(d, t); lo = {0: -9.0, 1: -1.72, 2: -1.70}[d]; hi = {0: 1.70, 1: 1.70, 2: 1.76}[d]; b.cyl(P3_(d, lo, YS_), P3_(d, hi, YS_), .024, BRS, rr=.006); b.end()
        for i in range(-MH_, MH_ + 1):
            s = i * RW; h = hh[d][i + MH_]; ph = th + QP * i; e = P3_(d, s, YS_) + off_(d, ph, EC); b.cyl(e - k * .017, e + k * .017, .198, cs(AX[d], .8), rr=.006); yc = YS_ + h
            for q in (1, -1): b.rod(P3_(d, s, yc + q * .212, -.385), P3_(d, s, yc + q * .212, .385), .010, WAL); b.rod(P3_(d, s, yc - .212, q * .385), P3_(d, s, yc + .212, q * .385), .010, WAL)
            hit = per(t, TT / NR[d], ttop(d, i)); b.rod(P3_(d, s, yc + .212), P3_(d, s, YB[d] + h), .009, WAL); b.rod(P3_(d, s, YB[d] + h, .02), k * s - n * EXT[d, i] + UP_ * (YB[d] + h), .011, cs(AX[d], .7), em_(hit, a=.25)); b.ball(P3_(d, s, YB[d] + h, .02), .017, cs(AX[d], .8)); b.end()
            if i in CHM: b.box(P3_(d, s, YB[d] + EC + .022, .06), (.052, .006, .11 + .010 * (3 - CHM.index(i))), BRS, em_(hit, .20, 1.1), u=tuple(k), v=(0, 1, 0), r=.004); b.rod(P3_(d, s, YB[d] + EC + .030, .06), P3_(d, s, YB[d] + EC + .045, .46), .005, BLK)
        b.end()
        # 振り子：軸の偏心円板 → 横の動き → 自然な周期で揺れる
        ph = th; e = P3_(d, SP, YS_) + off_(d, ph, EP[d]); b.cyl(e - k * .014, e + k * .014, EP[d] + .035, cs(AX[d], .8), rr=.005); xs = -EP[d] * math.cos(ph); ps = math.atan2(xs, PIV[d] - YS_); pv = P3_(d, SP, PIV[d]); dr = n * math.sin(ps) - UP_ * math.cos(ps); bob = pv + dr * LP[d]; r0 = EP[d] + .045
        side = np.cross(k, dr); hp = (PIV[d] - YS_) / math.cos(ps); b.rod(pv, pv + dr * (hp - r0 - .02), .010, BLK)
        for q in (1, -1): b.rod(pv + dr * (hp - r0 * 1.30) + side * q * r0, pv + dr * (hp + r0 * 1.30) + side * q * r0, .008, BLK); b.rod(pv + dr * (hp + q * r0 * 1.30) - side * r0, pv + dr * (hp + q * r0 * 1.30) + side * r0, .008, BLK)
        b.rod(pv + dr * (hp + r0 * 1.3), bob, .010, BLK); en = per(t, TT / NR[d] / 2, TT / NR[d] * .5); b.ball(bob, .075, GOLD, em_(en, a=.12)); b.cyl(pv - k * .03, pv + k * .03, .026, BRS); b.end()
        for q in (1, -1): b.box(pv + n * q * (math.sin(AMP) * .20 + .021) - UP_ * .20 * math.cos(AMP), (.045, .045, .007), BRS, em_(per(t, TT / NR[d], TT / NR[d] * (.5 if q > 0 else 0)), a=.9), u=tuple(k), v=(0, 1, 0), r=.004)
        b.end()
    # 傘歯車
    rho = .34
    for d, (z1, z2) in enumerate(ZT):
        d1, d2 = cone(z1, z2); C0 = P3_(d, CL, YS_); e1, e2 = -D3(d)[0], D3(d + 1)[0]; cdir = (e1 * math.sin(d2) + e2 * math.sin(d1)) / math.sin(math.pi / 3)
        for j, (e, dl, z, a, c) in enumerate(((e1, d1, z1, -theta(d, t), BRS), (e2, d2, z2, theta(d + 1, t), COP))):
            r_ = rho * math.sin(dl); u0 = cdir - e * (cdir @ e); u0 /= np.linalg.norm(u0); w0 = np.cross(e, u0); a += math.pi / z * j; u = u0 * math.cos(a) + w0 * math.sin(a); ln = .085 * math.cos(dl); b.cone(C0 + e * rho * math.cos(dl), -e, u, ln, r_, r_ * (1 - .085 / rho), z, .036, c)
        b.end()
    # 外からの軸の印：横から見ると上下に見えるだけの赤い玉（円運動）と、となりの枠に付いた赤い玉（本当に上下する）
    k, n = D3(0); ph = theta(0, t) - QP * MH_; c = P3_(0, QS, YS_); b.cyl(c - k * .012, c + k * .012, .225, BRS, rr=.005); b.ball(c + off_(0, ph, EC) - k * .055, .042, cs(RED), .05); b.end(); b.ball(P3_(0, -MH_ * RW, YS_ + EC * math.sin(ph), .430), .042, cs(RED), .05); b.rod(P3_(0, -MH_ * RW, YS_ + EC * math.sin(ph), .385), P3_(0, -MH_ * RW, YS_ + EC * math.sin(ph), .430), .010, WAL); b.end()
    # 和音の輪（9:72 で 8分の1）
    k, n = D3(2); c = P3_(2, 1.70, YS_); th = theta(2, t); u = lambda a: -math.cos(a) * n + math.sin(a) * UP_; b.cone(c - k * .02, k, u(th), .04, .052, .052, 9, .026, BRS); C = P3_(2, 1.70, YS_, .468); aw = -2 * math.pi * t / TT; b.cone(C - k * .012, k, u(aw + math.pi / 72 + math.pi), .024, .416, .416, 72, .026, BRS); cu = int((t + 1e-6) % TT // 3.75)
    for i in range(8): a = aw + math.pi / 2 + i * math.pi / 4; b.ball(C + .29 * (-math.cos(a) * n + math.sin(a) * UP_) + k * .03, .045, cs(CHC[i]), (.9 * math.exp(-per(t, 3.75) / .5) + .15) if i == cu else 0)
    b.end()
    # 足し算：3つの横木 → 三つ叉 → 玉
    F = field(t); order = sorted(range(len(PTS)), key=lambda q: (PTS[q][0] // 3, PTS[q][1] // 3))
    for m, q in enumerate(order):
        p = PTS[q][2]; c = v3(p, YT_ + F[q]); vs = []
        for d in range(3): h = hh[d][ROW[d][q] + MH_]; a = v3(p + ND[d] * .045, 0); b.rod(a + UP_ * (YB[d] + h), a + UP_ * (YT_ + h), .0042, cs(AX[d], .6)); b.rod(a + UP_ * (YT_ + h), c, .0060, BRS)
        b.rod(c, v3(p, YL + F[q]), .0065, WAL); b.ball(v3(p, YL + F[q]), .058, GOLD)
        if m % 6 == 5: b.end()
    b.end(); return b
KEY = [(0, 0, 2.0, 2.15, (-.96, 1.12, 1.2)), (2.8, 0, 2.0, 2.15, (-.96, 1.12, 1.2)), (5.6, -48, 14, 2.9, (-.86, 1.12, 1.15)), (8.8, -14, 10, 5.0, (.0, 1.45, 1.0)), (11.8, 34, 17, 6.6, (.62, 1.40, .35)), (14.8, 62, 28, 7.2, (.15, 2.0, 0)), (18.2, 36, 40, 6.6, (0, 2.75, 0)), (21.6, 12, 50, 7.0, (0, 2.75, 0)), (25.0, -8, 26, 11.5, (0, 1.35, 0)), (27.4, -5, 13, 6.4, (-.45, 1.25, .7)), (30, 0, 2.0, 2.15, (-.96, 1.12, 1.2))]
@functools.lru_cache(None)
def camtab():
    T_ = np.array([k[0] for k in KEY]); V = np.array([[k[1], k[2], math.log(k[3]), *k[4]] for k in KEY]); n = len(KEY); M = np.zeros_like(V)
    for i in range(1, n - 1): a, c = (V[i] - V[i - 1]) / (T_[i] - T_[i - 1]), (V[i + 1] - V[i]) / (T_[i + 1] - T_[i]); M[i] = np.where(a * c > 0, 2 * a * c / np.where(a + c == 0, 1, a + c), 0)
    o = []
    for f in range(1800): t = f / 60; i = min(n - 2, int(np.searchsorted(T_, t, "right") - 1)); h = T_[i + 1] - T_[i]; u = (t - T_[i]) / h; o.append((2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M[i + 1])
    o = np.array(o); k = np.exp(-(np.arange(-60, 61) / 16.) ** 2 / 2); k /= k.sum(); return np.stack([np.convolve(np.concatenate([o[-60:, j], o[:, j], o[:60, j]]), k, "valid") for j in range(6)], 1)
def camera(fi): az, el, lD, *X = camtab()[fi % 1800]; return math.radians(az), math.radians(el), math.exp(lD), np.array(X)
def frame(fi, W_=W, H_=H):
    t = (fi % 1800) / FPS + OFF; az, el, D, X = camera(fi); k = 4 / D; b = scene(t); Q.FL = FL; p = Q.place(b, -X * k, k, D); g = np.array(b.g, np.int32); Fd = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); E = Fd * 4; F = -Fd; R_ = np.cross(F, (0, 1, 0)); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); f = FL * W_
    pr = p.astype(np.float32); mt = np.array(b.m, np.float32); lib = Q.lib_(); mt[:, 6] = np.where(np.abs(mt[:, :3] - np.array(WAL[:3])).sum(1) < 1e-4, 1, np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0)); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32); lib.set_env(0, ctypes.c_float(7.0), ctypes.c_float(15.0))
    lib.render(ptr(col), ptr(dep), W_, H_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(mt), ptr(cam), ptr(BG)); out = np.zeros_like(col); lib.dof(ptr(col), ptr(np.minimum(dep, 30).astype(np.float32)), ptr(out), W_, H_, ctypes.c_float(4.0), ctypes.c_float(13.0 * W_ / W), ctypes.c_float(26.0 * W_ / W)); c = np.maximum(out, 0)
    q = cv2.resize(np.minimum(c, 8), (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA); hi = np.maximum(q - 1.9, 0); bl = cv2.GaussianBlur(hi, (0, 0), 3 * W_ / W) * .5 + cv2.GaussianBlur(hi, (0, 0), 14 * W_ / W) * .35; c = c + cv2.resize(bl, (W_, H_)) * .30; xx = np.linspace(-1, 1, W_)[None, :, None]; yy = np.linspace(-1, 1, H_)[:, None, None]
    c = c * (1 - .20 * np.clip(xx ** 2 * .45 + yy ** 2 * .55, 0, 1)) * .82; c = np.clip(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0, 1) ** (1 / 2.2); gr = np.random.default_rng(fi % 1800).normal(0, 1, (H_, W_, 1)).astype(np.float32); c = c + gr * .010 * (1 - .6 * c); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".5")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(scene(0).p))
