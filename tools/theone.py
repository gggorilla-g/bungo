# theone.py — KINETIC CANON THE ONE（12/25 持ち主の指示書。物理が支配する宇宙の遊園地）。1080x1920・60コマ・32秒ループ
#   計算は theone_phys.py、描画は hyper.c。動力は中心の軸1本、原理は遊星歯車の2回くり返しだけ
#   python3 tools/theone.py check|clear|stills t,t|audio|part a b out
import os, sys, math, subprocess, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, ctypes
import microcosm as Q
from kineticcanon import B, WAL, BRS, COP, BLK, ptr
from theone_phys import *
W, H, FPS, SR = 1080, 1920, 60, 48000; BD = "build_one"; os.makedirs(BD, exist_ok=True); Q.BD = BD; FL = 3.2; BG = Q.BG; NF = int(TT * FPS); OFF = 0.0
WAL = (.215, .112, .058, .45, 0)      # 木目なしの濃い茶（倍率が変わっても模様が泳がない）
BRS, AMB = (.82, .54, .30, .74, 1), (.83, .55, .31)
cs = lambda c, g=.8: (*c, .78, 1) if c is AMB else (*c, g, 0); VER, TEA = (.74, .11, .05), (.03, .31, .37); CT = [VER, TEA]; GOLD = (.87, .57, .34, .85, 1); PLT = (.86, .80, .68, .15, 0); CREAM = (.70, .62, .48, .55, 0)
per, em_, sm = Q.per, Q.em_, Q.sm; Y3 = np.array([0, 1., 0]); dirv = lambda a: np.array([math.sin(a), 0, math.cos(a)])
# 歯の合わせ：太陽・惑星・外の輪の歯が、かみ合う所で互いのすき間へ入る向き
PO = math.pi / ZP; _f, _a = psi(0), beta(0, 0); SO = _f - (math.pi - ZP * (_f + math.pi - _a - PO)) / ZS; RO_ = _f - (math.pi + ZP * (_f - _a - PO)) / ZR
EE, RE, YB_ = .17, .19, .235      # 偏心の量、円板の半径、高さ
PEND = lambda ty: ((math.pi / 2 - phase(ty, 4, 0)) / (2 * math.pi) % 1) * TB[ty]
RD_, DY = 3.02, .75       # ドーム（ガラス）の半径、中心の高さ
def station(b, p, j, t, lod, ex):   # 1基。lod 2＝寄り、1＝中間、0＝遠く
    ty = p % 2; C = cen(p, t); a = beta(p, t) + j * 2 * math.pi / M; u, v = dirv(a), dirv(a + math.pi / 2); S = C + u * RHO; ph = phase(ty, j, t); col = CT[ty]; h = plate(ty, j, t); y = ballh(ty, j, t); hit = per(t, TB[ty], thit(ty, j))
    rm = RHO * ZM[ty] / (ZC[ty] + ZM[ty])
    # 小歯車と軸（軸の角 ＝ 円盤に対する位相。u から v へ）
    s_ = (1 + RAT[ty]); arel = a - psi(t) - p * math.pi / 2; pin = psi(t) + p * math.pi / 2 + s_ * arel + math.pi + math.pi / ZM[ty] * 1.0   # 小歯車の角（腕から見て (1+比)×公転）
    if lod == 2: b.cone(S + Y3 * .10, Y3, dirv(pin), .07, rm, rm, ZM[ty], rm * .42, BRS)
    else: b.cyl(S + Y3 * .10, S + Y3 * .17, rm, BRS)
    # 傾いた円板の高い側の向き：外側の受け棒が一番上のとき、高い側が u
    hi = u * math.sin(ph) + v * math.cos(ph); tl = math.atan(SW / RF); nrm = Y3 * math.cos(tl) - hi * math.sin(tl); cy = .46
    b.rod(S + Y3 * .10, S + Y3 * cy, .016, BLK); b.cyl(S + Y3 * cy - nrm * .012, S + Y3 * cy + nrm * .012, RF * 1.22, cs(col), rr=.006)
    f = S + u * RF; b.rod(f + Y3 * (cy + h + .03), f + Y3 * (YPL + h - .012), .010, WAL); b.cyl(f + Y3 * (YPL + h - .022), f + Y3 * (YPL + h), .075, cs(AMB), em_(hit, .14, .5), rr=.006); b.ball(f + Y3 * (YPL + y + RBL), RBL, cs(col, .85), em_(hit, .14, .35))
    top = YPL + HB[ty] + .16; gx = f + u * .085; en = per(t, TB[ty] / 2, PEND(ty))
    if lod >= 1:
        b.ball(f + Y3 * (cy + h + .022), .022, BLK); b.rod(S + u * .40 + Y3 * 0, S + u * .40 + Y3 * .35, .012, WAL); b.rod(S + u * .40 + Y3 * .35, gx + Y3 * .35, .010, WAL); b.rod(gx - v * .072 + Y3 * .35, gx + v * .072 + Y3 * .35, .008, BRS)
        for s in (1, -1): b.rod(gx + v * s * .072 + Y3 * .35, gx + v * s * .072 + Y3 * top, .0060, BRS)
    else: b.rod(gx + Y3 * .02, gx + Y3 * top, .0060, BRS)
    b.rod(gx + Y3 * top, C + Y3 * (top + .62) + u * .05, .0050, WAL)      # 天幕の綱
    # 偏心円板をはさむ枠 → 横の往復（内側へのびる腕の先の玉＝花弁）
    x_ = EE * math.sin(ph); pc = S + u * x_ + v * EE * math.cos(ph); b.cyl(pc + Y3 * (YB_ - .02), pc + Y3 * (YB_ + .02), RE, COP, rr=.005); bead = S + u * (x_ - .62) + Y3 * YB_; bi, bo = S + u * (x_ - RE - .012) + Y3 * YB_, S + u * (x_ + RE + .012) + Y3 * YB_; b.rod(bi, bead, .010, WAL); b.ball(bead, .046, GOLD, em_(en, .14, .35) if ty == 1 and j % 8 == 4 else 0)
    if lod >= 1:
        for e_ in (bi, bo): b.rod(e_ - v * .19, e_ + v * .19, .011, WAL)
        for s in (.10, -.10):
            b.rod(bi + v * s + Y3 * .040, bo + v * s + Y3 * .040, .008, WAL)
            for e_ in (bi, bo): b.rod(e_ + v * s, e_ + v * s + Y3 * .040, .008, WAL)
        if j % 8 == 4 and ty == 0:      # 振り子：枠の端に押されて、自然な周期のまま揺れる
            L = LPEN[0]; q = math.asin(EE * math.sin(ph) / L); pv = S - u * (RE + .085) + v * .145 + Y3 * (YB_ + L); bob = pv + u * L * math.sin(q) - Y3 * L * math.cos(q); qd = pv - u * .24; b.rod(np.array([qd[0], .02, qd[2]]), qd, .012, WAL); b.rod(qd, pv, .010, WAL); b.rod(pv, bob, .0055, BLK); b.ball(bob, .036, GOLD, em_(en, .14, .5)); b.rod(bi + v * .145, bi + v * .145 - u * .073 + Y3 * .03, .007, WAL)
    return bead, f + Y3 * (YPL + y + RBL), hit
SP, CO = 20.0, math.radians(20)      # 同じ機械が、同じ1本の軸に縦へ並ぶ（段の間隔。柱はカメラの前を一番細く横切る向き）
def tier(b, t, q):   # 遠くの段：軸への取り付けの向きが30度ずつ違うだけの、同じ機械
    o = math.radians(30) * q; ps = psi(t) + o; y = Y3 * SP * q; b.cone(y - Y3 * .20, Y3, dirv(W_(NSUN) * t + SO + o), .40, RS_, RS_, ZS, .42, GOLD); b.ring(y, (0, 1, 0), RR0 + .62, .20, WAL); b.ring(y, (0, 1, 0), RR0 + .36, .15, BRS); b.end()
    for p in range(NP):
        C = y + cen(p, 0) * 0 + dirv(ps + p * math.pi / 2) * RCR; a = beta(p, t) + o; ty = p % 2; b.cone(C - Y3 * .16, Y3, dirv(a + PO), .16, RP, RP, ZP, .42, WAL); b.rod(y - Y3 * .73, C - Y3 * .73, .14, WAL); b.ring(C + Y3 * .01, (0, 1, 0), 2.80, .05, cs(CT[ty])); b.cyl(C + Y3 * .10, C + Y3 * .17, 1.7, GOLD, rr=.01); b.cyl(C, C + Y3 * (YPL + HB[ty] + .82), .07, BRS); b.ball(C + Y3 * (YPL + HB[ty] + .90), .16, cs(CT[ty]))
        for j in range(0, M): u = dirv(a + j * 2 * math.pi / M); ph = phase(ty, j, t); v = dirv(a + j * 2 * math.pi / M + math.pi / 2); hi = u * math.sin(ph) + v * math.cos(ph); tl = math.atan(SW / RF); nrm = Y3 * math.cos(tl) - hi * math.sin(tl); b.cyl(C + u * RHO + Y3 * .46 - nrm * .012, C + u * RHO + Y3 * .46 + nrm * .012, RF * 1.22, cs(CT[ty]), rr=.006); f = C + u * (RHO + RF); b.rod(f, f + Y3 * (YPL + HB[ty] + .16), .012, BRS); b.rod(f + Y3 * (YPL + HB[ty] + .16), C + Y3 * (YPL + HB[ty] + .78), .010, WAL); b.ball(f + Y3 * (YPL + ballh(ty, j, t)), .07, cs(CT[ty]))
        b.end()
def scene(t, focus=None, D=20.0):
    b = B(); b.m[0] = [*BG, 0, 0, 0, 0, 0]; ps = psi(t); 
    # 中心の軸（動力）と太陽歯車
    sn = W_(NSUN) * t + SO; b.rod((0, -SP * 4, 0), (0, SP * 4, 0), .20, BRS); b.end(); b.cone((0, -.20, 0), Y3, dirv(sn), .40, RS_, RS_, ZS, .42, GOLD); b.end()
    for k in range(4): d = dirv(sn + k * math.pi / 2 + .3); b.rod(d * .205 + Y3 * .25, d * .205 + Y3 * 4.2, .035, cs(AMB)); b.rod(d * .3 + Y3 * .23, d * 1.6 + Y3 * .23, .05, cs(AMB))
    # 外の輪（固定、内歯 64）
    b.ring((0, 0, 0), (0, 1, 0), RR0 + .62, .20, WAL); b.end(); b.ring((0, 0, 0), (0, 1, 0), RR0 + .36, .15, BRS); b.end()
    for k in range(ZR):
        a = 2 * math.pi * k / ZR + RO_; d = dirv(a); b.box(d * (RR0 + .06) , (.105, .16, .25), BRS, u=tuple(dirv(a + math.pi / 2)), v=(0, 1, 0), r=.03)
        if k % 8 == 7: b.end()
    for k in range(4): d = dirv(k * math.pi / 2 + math.pi / 4 + CO); b.rod(d * (RR0 + .80) - Y3 * SP * 4, d * (RR0 + .80) + Y3 * SP * 4, .085, WAL); b.end()
    for q in (-3, -2, -1, 1, 2, 3): tier(b, t, q)
    # 腕（COSMOS）
    b.cyl((0, -.86, 0), (0, -.60, 0), .62, WAL, rr=.05); b.end(); hits = []
    for p in range(NP):
        ty = p % 2; C = cen(p, t); d = dirv(ps + p * math.pi / 2); b.rod(-Y3 * .73, C - Y3 * .73, .14, WAL); b.cyl(C - Y3 * .86, C - Y3 * .20, .22, BLK); a = beta(p, t); g0 = b.g[-1]
        b.cone(C - Y3 * .16, Y3, dirv(a + PO), .16, RP, RP, ZP, .42, WAL if ty else WAL); b.end()
        b.ring(C + Y3 * .005, (0, 1, 0), 2.80, .030, cs(CT[ty])); b.end(); b.ring(C + Y3 * .005, (0, 1, 0), 1.02, .022, cs(CT[ty])); b.end()
        rc = RHO * ZC[ty] / (ZC[ty] + ZM[ty]); far = D > 14 or (focus is not None and focus[0] != p)
        if far: b.cyl(C + Y3 * .10, C + Y3 * .17, rc, GOLD, rr=.01)
        else: b.cone(C + Y3 * .10, Y3, dirv(ps + p * math.pi / 2), .07, rc, rc, ZC[ty], RHO * ZM[ty] / (ZC[ty] + ZM[ty]) * .42, GOLD)
        b.cyl(C + Y3 * .0, C + Y3 * (YPL + HB[ty] + .82), .07, BRS); b.ball(C + Y3 * (YPL + HB[ty] + .90), .15, cs(CT[ty])); b.cyl(C + Y3 * .17, C + Y3 * .60, .30, WAL, rr=.03); b.end()
        # 突起と鐘（2秒ごと）
        for k in range(12): e = dirv(a + k * math.pi / 6 + math.pi / 24); b.rod(C + e * 2.62 - Y3 * .16, C + e * 2.62 - Y3 * .462, .035, BLK)
        b.end(); bl = per(t, 2.0); q = C + dirv(ps + p * math.pi / 2 + math.pi + math.pi / 24) * 2.62; sw = .10 * math.exp(-bl / .7) * math.sin(bl * 9); b.rod(q - Y3 * .73, q - Y3 * .70, .04, WAL); b.cyl(q - Y3 * .66 + d * sw, q - Y3 * .46 + d * sw, .17, GOLD, em_(bl, .5, .6), rr=.06); b.end()
        beads, balls = [], []
        for j in range(M):
            near = focus is not None and p == focus[0] if isinstance(focus, tuple) else False
            lod = 2 if D < 14 and near else 1 if D < 75 else 0
            bd, bl_, h_ = station(b, p, j, t, lod, None); beads.append(bd); balls.append(bl_); b.end()
        # 花弁：24個の玉をつなぐ、のび縮みするひも（なめらかな曲線）
        n = 96; B_ = np.array(beads); idx = np.arange(n) / n * M; i0 = idx.astype(int); fr = (idx - i0)[:, None]; P_ = [B_[(i0 + k) % M] for k in (-1, 0, 1, 2)]; cv = .5 * (2 * P_[1] + (P_[2] - P_[0]) * fr + (2 * P_[0] - 5 * P_[1] + 4 * P_[2] - P_[3]) * fr ** 2 + (3 * P_[1] - P_[0] - 3 * P_[2] + P_[3]) * fr ** 3); Q.tube(b, list(cv) + [cv[0]], .020, cs(CT[ty]), .03, 12)
        hits.append((beads, balls))
    return b, hits
# カメラ：円盤と一緒に回る寄り → 世界に止まった全景 → 別の惑星の同じ装置へ降りる（32秒後の姿は最初と同じ）
AZ0, EL0, D0, YT0 = math.radians(34), math.radians(9), 3.7, 1.40
def loc(t):   # 惑星0の円盤に乗った、見る点と方位（t は負でもよい＝1周期前の同じ動き）
    a = beta(0, t); C = cen(0, t); return C + dirv(a) * (RHO + .10) + Y3 * YT0, a + AZ0
KD_ = [(0, D0), (3.4, D0 * 1.04), (6.4, 6.2), (9.4, 16.5), (12.4, 21.5), (15.2, 36.0), (18.2, 88.0), (21.0, 160.0), (24.4, 72.0), (27.8, 14.0), (30.3, 5.0), (32, D0)]
KE_ = [(0, 9), (3.4, 10), (6.4, 20), (9.4, 46), (12.4, 58), (15.2, 27), (18.2, 11), (21.0, 6.2), (24.4, 13), (27.8, 27), (30.3, 15), (32, 9)]
def spl(K_, t, f=lambda x: x):
    T_ = np.array([k[0] for k in K_], float); V = np.array([f(k[1]) for k in K_], float); n = len(K_); S = np.diff(V) / np.diff(T_); M_ = np.zeros(n); 
    for i in range(1, n - 1): M_[i] = 2 * S[i - 1] * S[i] / (S[i - 1] + S[i]) if S[i - 1] * S[i] > 0 else 0
    i = min(n - 2, max(0, int(np.searchsorted(T_, t, "right") - 1))); h = T_[i + 1] - T_[i]; u = (t - T_[i]) / h; return (2 * u ** 3 - 3 * u * u + 1) * V[i] + (u ** 3 - 2 * u * u + u) * h * M_[i] + (-2 * u ** 3 + 3 * u * u) * V[i + 1] + (u ** 3 - u * u) * h * M_[i + 1]
AE = loc(0)[1]; DA = beta(0, 0) - beta(0, TT); DA = DA - 2 * math.pi * round(DA / (2 * math.pi) - .0)   # 最後の方位と、円盤が回った分の差（360度の余り）
def camera(vt):
    D = math.exp(spl(KD_, vt, math.log)); el = math.radians(spl(KE_, vt)); X1, a1 = loc(vt); X2, a2 = loc(vt - TT)
    e = lambda x: x * x * x * (x * (6 * x - 15) + 10); wc = e(min(1, max(0, (vt - 3.8) / 5.4))); wf = e(min(1, max(0, (vt - 9.6) / 7.0))); wb = e(min(1, max(0, (vt - 22.0) / 6.6))); wl = e(min(1, max(0, (vt - 26.2) / 4.6)))
    C1, C2 = cen(0, vt) + Y3 * .9, cen(0, vt - TT) + Y3 * .9; O = Y3 * .4; Xa = X1 + (C1 - X1) * wc; Xa = Xa + (O - Xa) * wf; Xb = O + (C2 - O) * wb; Xb = Xb + (X2 - Xb) * wl; X = Xa if vt < 20 else Xb
    # 方位：はじめは円盤と一緒、途中は世界に止まってゆっくり、最後は次の円盤と一緒
    s1, s2 = e(min(1, max(0, (vt - 3.2) / 6.5))), e(min(1, max(0, (vt - 25.5) / 5.5))); r = beta(0, 1) - beta(0, 0); g = lambda T: r * T      # 円盤の回る速さ
    J = lambda u: u ** 6 - 3 * u ** 5 + 2.5 * u ** 4; h1 = lambda x: min(x, 3.2) + (lambda u: 6.5 * (u - J(u)))(min(1, max(0, (x - 3.2) / 6.5))); h2 = lambda x: max(0, 31 - max(x, 31)) + (TT - max(x, 31)) + 5.5 * (.5 - J(min(1, max(0, (x - 25.5) / 5.5))))
    q1 = AZ0 + r * h1(vt); q2 = AZ0 - r * h2(vt); A1 = AZ0 + r * h1(9.7); q0 = AZ0 - r * h2(25.5); A2 = q0 + 2 * math.pi * round((A1 - math.radians(20) - q0) / (2 * math.pi))
    if vt <= 9.7: az = q1
    elif vt >= 25.5: az = q2 + A2 - q0
    else: u = e((vt - 9.7) / 15.8); az = A1 + (A2 - A1) * u
    return az, el, D, X
camt = functools.lru_cache(None)(lambda fi: camera((fi % NF) / FPS))
def focus_(vt): return (0,) if vt < 14 else (2,)      # 終わりに降りる惑星（32秒後に最初の場所へ来る惑星）
def frame(fi, W_=W, H_=H):
    vt = (fi % NF) / FPS; t = vt; az, el, D, X = camt(fi % NF); k = 4 / D; foc = focus_(vt); b, hits = scene(t, foc, D); Q.FL = FL; p = Q.place(b, -X * k, k, D); g = np.array(b.g, np.int32); Fd = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); E = Fd * 4; F = -Fd; R_ = np.cross(F, (0, 1, 0)); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); f = FL * W_
    pr = p.astype(np.float32); mt = np.array(b.m, np.float32); lib = Q.lib_(); mt[:, 6] = (np.where(np.abs(mt[:, :3] - np.array(BLK[:3])).sum(1) < 1e-4, 3, 0)); cam = np.concatenate([E, R_, U, F, [f]]).astype(np.float32); col, dep, acc = np.zeros((H_, W_, 3), np.float32), np.zeros((H_, W_), np.float32), np.zeros((H_, W_), np.float32); lib.set_env(0, ctypes.c_float(8.0), ctypes.c_float(26.0))
    lib.render(ptr(col), ptr(dep), W_, H_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(mt), ptr(cam), ptr(BG))
    # ガラスのドーム（奥のものから順に。床より上の半球だけ）
    for q in sorted(range(NP), key=lambda q: -np.linalg.norm((cen(q, t) - X) * k - E)):
        c = (cen(q, t) + Y3 * DY - X) * k; R = RD_ * k; v = c - E; z = v @ F
        if np.linalg.norm(v) < R * 1.15 or z < R * .5: continue
        cx, cy, rp = W_ / 2 + v @ R_ / z * f, H_ / 2 - v @ U / z * f, R / math.sqrt(max(z * z - R * R, 1e-3)) * f; x0, x1, y0, y1 = [int(s) for s in (max(0, cx - rp - 2), min(W_, cx + rp + 3), max(0, cy - rp - 2), min(H_, cy + rp + 3))]
        if x1 <= x0 or y1 <= y0: continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]; dr = F + ((xx_ + .5 - W_ / 2) / f)[..., None] * R_ - ((yy_ + .5 - H_ / 2) / f)[..., None] * U; dr /= np.linalg.norm(dr, axis=-1, keepdims=True); bq = dr @ v; ds = bq * bq - (v @ v - R * R); hitm = np.clip(ds / (R * R) * 60 * rp / 400, 0, 1); sq = np.sqrt(np.maximum(ds, 0)); o = col[y0:y1, x0:x1]; dd = dep[y0:y1, x0:x1]
        fade = sm((np.linalg.norm(v) / R - 1.15) / .8)
        for sgn, st_ in ((1, .45), (-1, 1.0)):      # 奥の面、手前の面
            tt = bq + sgn * sq; P_ = E + dr * tt[..., None]; n_ = (P_ - c) / R; ok = (P_[..., 1] > (.17 - X[1]) * k) & (dd > tt) & (tt > 0); nn_ = n_ * (-sgn); cv = np.clip(-(dr * n_).sum(-1) * (1 if sgn < 0 else -1), 0, 1); fz = .035 + .85 * (1 - cv) ** 4.5; rd = dr - 2 * (dr * n_).sum(-1, keepdims=True) * n_; al = (fz * hitm * ok * fade * st_)[..., None]; tint = 1 - (.05 + .30 * (1 - cv) ** 3)[..., None] * np.array([.30, .10, .06]) * (hitm * ok * fade * st_)[..., None]; o[:] = o * tint * (1 - al) + Q.env_(rd, .10) * al
    yw = np.mgrid[0:H_, 0:W_].astype(np.float32); dl = F[None, None] + ((yw[1] + .5 - W_ / 2) / f)[..., None] * R_ - ((yw[0] + .5 - H_ / 2) / f)[..., None] * U; dl /= np.linalg.norm(dl, axis=-1, keepdims=True); hy = np.abs((E[1] + dl[..., 1] * np.minimum(dep, 60)) / k + X[1]); fg = np.clip(1 - np.exp(-np.maximum(hy - 7, 0) / 40), 0, 1)[..., None]; col[:] = (col * (1 - fg) + np.array(BG) * fg).astype(np.float32)      # 上下に遠い段は、空気の色へ溶ける
    def line(Pt, al, rgb, w=2.0):
        Pt = (np.asarray(Pt, float) - X) * k - E; z = Pt @ F; q = np.stack([W_ / 2 + Pt @ R_ / np.maximum(z, .1) * f, H_ / 2 - Pt @ U / np.maximum(z, .1) * f, np.where(z < .1, 0, np.linalg.norm(Pt, axis=1)), np.broadcast_to(al, len(Pt))], 1).astype(np.float32); c = np.array(rgb, np.float32); lib.strip(ptr(col), ptr(dep), ptr(acc), W_, H_, ptr(q), len(q), ctypes.c_float(w * W_ / W), ptr(c))
    out = np.zeros_like(col); lib.dof(ptr(col), ptr(np.minimum(dep, 30).astype(np.float32)), ptr(out), W_, H_, ctypes.c_float(4.0), ctypes.c_float(12.0 * W_ / W), ctypes.c_float(26.0 * W_ / W)); col = np.ascontiguousarray(out)
    # 玉の軌跡：跳ねる玉をつないだ波、花弁の残像
    fw = sm((D - 7) / 10) * (1 - .5 * sm((D - 40) / 25))
    if fw > .01:
        for q in range(NP):
            ty = q % 2; L_ = hits[q][1]; line(L_ + [L_[0]], .55 * fw, np.array(CT[ty]) * .8, 2.4)
            for lag in range(1, 9):
                tl = t - lag * TB[ty] / 16; pts = []
                C = cen(q, tl); a0 = beta(q, tl)
                for s in np.linspace(0, M, 97)[:-1]: a = a0 + s * 2 * math.pi / M; pp = 2 * math.pi * NMIC[ty] * tl / TT + s * math.pi / 4; pts.append(C + dirv(a) * (RHO - .62 + EE * math.sin(pp)) + Y3 * YB_)
                line(pts + [pts[0]], .42 * fw * (1 - lag / 9), np.array(CT[ty]) * .9, 1.8)
    c = np.maximum(col, 0); q = cv2.resize(np.minimum(c, 8), (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA); hi = np.maximum(q - 1.9, 0); bl = cv2.GaussianBlur(hi, (0, 0), 3 * W_ / W) * .5 + cv2.GaussianBlur(hi, (0, 0), 14 * W_ / W) * .35; c = c + cv2.resize(bl, (W_, H_)) * .30; xx = np.linspace(-1, 1, W_)[None, :, None]; yy = np.linspace(-1, 1, H_)[:, None, None]
    c = c * (1 - .20 * np.clip(xx ** 2 * .45 + yy ** 2 * .55, 0, 1)) * .82; c = np.clip(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0, 1) ** (1 / 2.2); gr = np.random.default_rng(fi % NF).normal(0, 1, (H_, W_, 1)).astype(np.float32); c = c + gr * .010 * (1 - .6 * c); return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)

# 音：動きの時刻だけから鳴る。D A Bm F#m G D G A（4秒ずつ）
import gearcanon as G_
ROOT = [38, 45, 47, 42, 43, 38, 43, 45]; MIN = [0, 0, 1, 1, 0, 0, 0, 0]; THEME = [78, 76, 74, 73, 71, 69, 71, 73]      # 主旋律の骨組み（ファ#ミレド#シラシド#）
def tones(c): r = ROOT[c] % 12; return [r, (r + (3 if MIN[c] else 4)) % 12, (r + 7) % 12]
def ladder(c, lo, n): out = [m for m in range(lo, lo + 40) if m % 12 in tones(c)]; return out[:n]
def events():   # 時刻, 高さ, 声, 強さ, 左右, 層
    ev = []; c_ = lambda t: int(((t + 1e-6) % TT) // 4)
    g0 = [thit(0, j) % TB[0] for j in range(8)]; PA = [0, 2, 1, 3, 2, 4, 3, 5]
    for n in range(int(TT / TB[0])):
        for j in range(8): t = (n * TB[0] + g0[j]) % TT; s_ = int(round((t - min(g0)) / .25)) ; ev.append((t, ladder(c_(t), 74, 6)[PA[s_ % 8]], 1, .9 if s_ % 4 == 0 else .62, .25 + .5 * ((s_ * 3) % 8) / 7, "A"))
    g1 = [thit(1, j) % TB[1] for j in range(8)]
    for n in range(int(round(TT / TB[1]))):
        for j in range(8): t = (n * TB[1] + g1[j]) % TT; s_ = int(round((t - min(g1)) * 6)); ev.append((t, ladder(c_(t), 86, 4)[(s_ * 2 + s_ // 8) % 4], 2, .5 if s_ % 4 == 0 else .26, .15 + .7 * ((s_ * 5) % 8) / 7, "B"))
    for n in range(32):      # 振り子（朱）：1秒ごと ＝ 旋律
        t = (PEND(0) + n) % TT; c = c_(t); q = n % 4 if False else int(((t % 4) + 1e-6)); r = THEME[c]; near = sorted(ladder(c, 62, 9), key=lambda m: abs(m - r)); up = [m for m in ladder(c, 62, 9) if m > r][:1]; dn = [m for m in ladder(c, 57, 9) if m < r][-1:]
        ev.append((t, (r, dn[0], r, (up or near)[0])[q], 0, (1, .7, .8, .75)[q], .5, "M"))
    for n in range(48): t = (PEND(1) + n * TB[1] / 2) % TT; c = c_(t); ev.append((t, ladder(c, 57, 5)[(0, 2, 1, 3, 2, 1)[n % 6]], 0, .55, .3 if n % 2 else .7, "N"))
    for n in range(16): t = n * 2.0; c = c_(t); ev.append((t, ROOT[c] + (0 if n % 2 == 0 else 7), 0, 1 if n % 2 == 0 else .7, .5, "L")); ev.append((t, ROOT[c] + 12 + (0 if n % 2 == 0 else 7), 2, .35, .45, "L"))
    return ev
def gains(D): l = math.log(D / 3); return {"A": .95 - .60 * sm(l / 3.2), "B": .30 + .55 * math.exp(-((l - .9) / .9) ** 2), "M": .45 + .75 * sm((l - .15) / 1.0) - .25 * sm((l - 2.4) / 1.2), "N": .25 + .55 * math.exp(-((l - 1.6) / .9) ** 2), "L": .55 + .65 * sm(l / 3), "F": .10 + .9 * math.exp(-((l - 2.3) / .9) ** 2), "C": .10 + .9 * sm((l - 1.9) / 1.5)}
def audio(path):
    n = int(TT * SR); y = np.zeros((n, 2)); dec = {"A": .42, "B": .55, "M": 1.1, "N": .7, "L": 2.6}; am = {"A": .30, "B": .15, "M": .62, "N": .26, "L": .62}
    vc = functools.lru_cache(None)(lambda m, q, nm: (lambda x: x / np.abs(x).max() * np.exp(-np.arange(len(x)) / SR / dec[nm]))(G_.voice(m, q))); Dv = lambda t: camera(t % TT)[2]
    for t, m, q, g, pan, nm in events(): x = vc(m, q, nm) * g * am[nm] * gains(Dv(t))[nm]; i = (np.arange(len(x)) + int(round(t * SR))) % n; np.add.at(y[:, 0], i, x * math.cos(pan * math.pi / 2)); np.add.at(y[:, 1], i, x * math.sin(pan * math.pi / 2))
    tt = np.arange(n) / SR; ci = (tt // 4).astype(int); kt = np.arange(0, TT + .01, .1); GG = [gains(Dv(x)) for x in kt]; edge = np.minimum(tt % 4, 4 - tt % 4); ew = np.minimum(1, edge / .22); ew = ew * ew * (3 - 2 * ew)
    gF, gC = [np.interp(tt, kt, [g[a] for g in GG]) for a in "FC"]; lob = lambda ty, o: .5 + .5 * np.sin(2 * np.pi * NMIC[ty] * tt / TT + o)      # 花弁の往復に合わせて息をする和音
    for i in range(4):
        f = np.array([440 * 2 ** ((ladder(c, 57, 5)[i + (i == 3)] - 69) / 12) for c in range(8)])[ci]; ph = 2 * np.pi * np.cumsum(f) / SR; x = (np.sin(ph) + .22 * np.sin(2 * ph) + .07 * np.sin(3 * ph)) * ew * (.35 + .65 * lob(i % 2, i * 1.57)) * gF * .050; pn = (.25, .75, .4, .6)[i]; y[:, 0] += x * math.cos(pn * math.pi / 2); y[:, 1] += x * math.sin(pn * math.pi / 2)
    for i, (o, g) in enumerate(((0, .10), (7, .05), (12, .05))):
        f = np.array([440 * 2 ** ((r + o - 69) / 12) for r in ROOT])[ci]; ph = 2 * np.pi * np.cumsum(f) / SR; x = (np.sin(ph) + .35 * np.sin(2 * ph) + .15 * np.sin(3 * ph)) * ew * gC * g * (.8 + .2 * np.sin(2 * np.pi * 4 * tt / TT + i)); y += x[:, None] * .7
    rg = np.random.default_rng(5); L = int(3.6 * SR); ir = rg.normal(0, 1, (L, 2)) * np.exp(-np.arange(L) / SR / .85)[:, None]; F_ = np.fft.rfft(y, axis=0) * np.fft.rfft(np.vstack([ir, np.zeros((n - L, 2))]), axis=0); fr = np.fft.rfftfreq(n, 1 / SR); wet = np.fft.irfft(F_ * (1 / (1 + (fr / 3200) ** 2) * (fr > 180))[:, None], n, axis=0); y += wet * (.24 * np.sqrt((y ** 2).mean()) / np.sqrt((wet ** 2).mean())); y /= np.abs(y).max()
    for k in range(3):
        y.astype(np.float32).tofile(path + ".f32"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", path + ".f32", path], check=True); s = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]; I_ = float(s.split("I:")[1].split()[0])
        if k < 2: y *= 10 ** ((-15.5 - I_) / 20); y = np.where(np.abs(y) > .62, np.sign(y) * (.62 + .22 * np.tanh((np.abs(y) - .62) / .22)), y)
    print(" ".join(s.split()), "音", len(events()), "つなぎ目", np.abs(y[0] - y[-1]).max())
def part(a, b, out):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
def check():
    for t in (0, 3.37, 11.9):
        f = [psi(t) + p * math.pi / 2 for p in range(NP)]; e = lambda x: abs(math.cos(x) + 1)
        print("歯のかみ合い（0でぴったり） 太陽と惑星", max(e(ZS * (f[p] - W_(NSUN) * t - SO) + ZP * (f[p] + math.pi - beta(p, t) - PO)) for p in range(NP)), "惑星と外の輪", max(e(ZP * (f[p] - beta(p, t) - PO) - ZR * (f[p] - RO_)) for p in range(NP)))
    w = [max(min(abs(ballh(ty, j, t) - plate(ty, j, t)) for j in range(8)) for t, *_, nm in events() if nm == "AB"[ty]) for ty in (0, 1)] + [max(1 - abs(math.sin(phase(ty, 4, t))) for t, *_, nm in events() if nm == "MN"[ty]) for ty in (0, 1)]; print("音の時刻での位置のずれ 玉A,玉B,振り子A,B", [f"{x:.1e}" for x in w])
    a, b = [np.array(sorted(np.round(np.array(scene(t, (0,), 3.)[0].p)[:, 3:6], 6).tolist())) for t in (0, TT)]; print("32秒で部品が戻るずれ", np.abs(a - b).max(), len(a)); q, r = camera(0), camera(TT - 1e-9); print("カメラのつなぎ目 横", (math.degrees(r[0] - q[0]) + 180) % 360 - 180, "上", math.degrees(r[1] - q[1]), "距離", r[2] - q[2], "見る点", np.abs(cen(0, 0) * 0 + r[3] - q[3]).max())
    A_ = np.unwrap([camera(i / 20)[0] for i in range(641)]); print("横の回る速さ 最大 度/秒", np.degrees(np.abs(np.diff(A_)).max() * 20), "飛び", np.degrees(np.abs(np.diff(A_, 2)).max()))
def clear():   # 手前の部品がカメラをふさがないか（見る点までの距離の4割より近い所の割合）
    bad = []; w_, h_ = 45, 80; lib = Q.lib_()
    for fi in range(0, NF, 8):
        vt = fi / FPS; az, el, D, X = camt(fi); k = 4 / D; Q.FL = FL; b, _ = scene(vt, focus_(vt), D); p = Q.place(b, -X * k, k, D); g = np.array(b.g, np.int32); Fd = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); E = Fd * 4; F = -Fd; R_ = np.cross(F, (0, 1, 0)); R_ /= np.linalg.norm(R_); U = np.cross(R_, F); cam = np.concatenate([E, R_, U, F, [FL * w_]]).astype(np.float32); pr = p.astype(np.float32); col, dep = np.zeros((h_, w_, 3), np.float32), np.zeros((h_, w_), np.float32); lib.set_env(0, ctypes.c_float(8.), ctypes.c_float(26.)); lib.render(ptr(col), ptr(dep), w_, h_, ptr(pr), len(pr), g.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(g) - 1, ptr(np.array(b.m, np.float32)), ptr(cam), ptr(BG)); q = float((dep < 1.6).mean()); bad.append((q, vt, float(dep.min())))
    print("近い部品の割合 多い順", [(f"{q:.2f}", round(t, 1), round(d, 2)) for q, t, d in sorted(bad)[::-1][:12]])
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stills":
        import time; z = float(os.environ.get("Z", ".5")); t0 = time.time(); T_ = [float(q) for q in sys.argv[2].split(",")]
        for n, t in enumerate(T_): cv2.imwrite(f"{BD}/s{n}.png", frame(round(t * FPS), int(W * z), int(H * z))[..., ::-1])
        print("秒/コマ", round((time.time() - t0) / len(T_), 2), "部品", len(scene(0, (0,), 3.)[0].p))
    elif c == "audio": audio(f"{BD}/a.wav")
    elif c == "part": part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif c == "check": check()
    elif c == "clear": clear()
