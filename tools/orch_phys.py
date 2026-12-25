# orch_phys.py — KINETIC ORCHESTRA の計算（12/25 持ち主の指示書2つ）。1単位＝1m、重力 9.81。角は y 軸まわり、z→x が正
#   軸 3秒で1回転 → 20:80 を2段 → 籠（楽譜）が 48秒で1回転。籠の16の突起が3秒ごとに腕を押し、腕が板を叩いて玉を打ち出す
#   玉は16個、3秒おき、1周48秒。全部の音は「固定された動く物」が「籠に付いた板・鈴」に当たる時に鳴る。籠が回るので、当たる板が小節ごとに変わる
import math, functools
import numpy as np
TAU = 2 * math.pi; TT, PR, GR = 48.0, 3.0, 9.81; RBL = .155; NB = 16
Y3 = np.array([0, 1., 0]); V3 = lambda *a: np.array(a, float); dirv = lambda a: np.array([math.sin(a), 0, math.cos(a)]); rad = math.radians
sm = lambda x: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, x)))
def per(t, T, t0=0.0): return (t - t0) % T
WT = TAU / 48                                   # 籠の速さ
P0 = rad(-45); psi = lambda t: P0 + TAU * (t - 19.5) / 3; tab = lambda t: WT * t      # 軸の角、籠の角
# ---- 玉の道（c＝0 が打ち出し）
C_FLY, C_L0, C_L1, C_S1, C_W1, C_A1, C_H0, C_H1, C_K1, C_K1e, C_K2, C_K2e, C_X1 = .75, 1.5, 6.0, 19.5, 21.75, 23.25, 24.0, 30.0, 30.375, 33.25, 33.75, 36.7, 39.0
RL0, YLA = 11.0, .62                            # 打ち出しの場所
RX, YL0, YL1 = 1.12, 2.45, 11.2; DD = 3.0; AD = DD / math.sqrt(2); YB = .26; RH = 5.35; RH2 = 5.95; RA = 4.85; P1 = P0 + 1.5 * math.pi
AH0 = P1 + rad(12); DH = rad(3.75 + 22.5 * 4 / 14); YH = 1.2; AK0 = AH0 + 12 * DH + rad(5); RK1, RK2, YK = 7.75, 8.45, 1.46; WW = TAU / 24
AL = AK0 + WW * (C_K2e - C_K1) + rad(28)      # 打ち出しの向き（鍵盤を下りた少し先）
TURN = 2 + ((P0 - AL) / TAU) % 1
def fly(p, q, T, t): v = (q - p) / T + Y3 * .5 * GR * T; return p + v * t - Y3 * .5 * GR * t * t
PL = dirv(AL) * RL0 + Y3 * YLA; PE = dirv(AL) * 7.0 + Y3 * 3.05
def entry(s): return dirv(AL) * (7.0 + (RX - 7.0) * s) + Y3 * (3.05 + (YL0 - 3.05) * s)
def sl(x):
    xa = .80; r = RX + (4.55 - RX) * (x / xa) ** .9 if x < xa else AD + (4.55 - AD) * (1 - sm((x - xa) / (1 - xa))); yb = 3.62; y = YL1 + (yb - YL1) * (x / xa) if x < xa else yb + (YB - yb) * (lambda u: .55 * u + .45 * u * u * (3 - 2 * u))((x - xa) / (1 - xa)); return r * dirv(AL + TAU * TURN * x) + Y3 * y
@functools.lru_cache(None)
def sltab(): P = np.array([sl(x) for x in np.linspace(0, 1, 2401)]); return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
def slide(tau): P, S = sltab(); T = C_S1 - C_L1; f = lambda x: x - .45 * (1 - math.exp(-x / .45)); s = f(tau) / f(T) * S[-1]; return np.array([np.interp(s, S, P[:, i]) for i in range(3)])
def relay(u): n = min(2, int(u / .75 + 1e-9)); be = (u - n * .75) / 3 * TAU - math.pi / 4; c = n * TAU / 4; g = math.atan2(AD * math.sin(be), DD - AD * math.cos(be)); return dirv(c) * DD + dirv(c + math.pi - g) * AD + Y3 * YB
arm_r = lambda t: (AD + RA) / 2 - (RA - AD) / 2 * math.cos(TAU * (t - C_W1) / 3)
hopP = lambda j: dirv(AH0 + DH * j) * (RH if j % 2 == 0 else RH2) + Y3 * YH
kaz = lambda c: AK0 + WW * (c - C_K1)
def keyP(c): u = sm((c - C_K1e) / (C_K2 - C_K1e)); return dirv(kaz(c)) * (RK1 + (RK2 - RK1) * u) + Y3 * YK
EXA = kaz(C_K2e)
GAPQ = .37                                      # 順番待ちの玉の間
T_XF = .5; XA = EXA + rad(9); PX = dirv(XA) * 11.0 + Y3 * 1.22      # 鍵盤から外へ跳ぶ（籠の骨のすき間を抜ける）
def exitp(u): a = XA + (AL - XA) * u; r = 11.0 + .45 * math.sin(math.pi * min(1, u / .86)) ** 1; r = 11.0 + .42 * sm(u / .3) * (1 - sm((u - .72) / .28)); return dirv(a) * r + Y3 * (1.22 + (YLA - 1.22) * u)
@functools.lru_cache(None)
def extab(): P = np.array([exitp(x) for x in np.linspace(0, 1, 801)]); return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
def queue(c):
    if c < C_K2e + T_XF: return fly(keyP(C_K2e), PX, T_XF, c - C_K2e)
    # 転がって列の後ろに着き、前の玉が打ち出されるたびに1つ進む（3つ待つ）
    P, S = extab(); L = S[-1]; T = C_X1 - C_K2e - T_XF; u = (c - C_K2e - T_XF) / T
    if c < C_X1: s = (L - 3 * GAPQ) * (u * (2 - u) if 0 else u * 1.35 - .35 * u ** 3.857)
    else: n = int((c - 39.0) / 3 + 1e-9); q = sm((c - 39.0 - 3 * n) / .32); s = L - GAPQ * (3 - n - q)
    s = min(s, L); return np.array([np.interp(s, S, P[:, i]) for i in range(3)])
def bpos(c):
    c %= TT
    if c < C_FLY: return fly(PL, PE, C_FLY, c)
    if c < C_L0: return entry((c - C_FLY) / (C_L0 - C_FLY))
    if c < C_L1: return dirv(AL) * RX + Y3 * (YL0 + (YL1 - YL0) * (c - C_L0) / (C_L1 - C_L0))
    if c < C_S1: return slide(c - C_L1)
    if c < C_W1: return relay(c - C_S1)
    if c < C_A1: return dirv(P1) * arm_r(c) + Y3 * YB
    if c < C_H0: return fly(dirv(P1) * RA + Y3 * YB, hopP(0), C_H0 - C_A1, c - C_A1)
    if c < C_H1: j = min(11, int((c - C_H0) / .5 + 1e-9)); return fly(hopP(j), hopP(j + 1), .5, c - C_H0 - .5 * j)
    if c < C_K1: return fly(hopP(12), keyP(C_K1), C_K1 - C_H1, c - C_H1)
    if c < C_K2e: return keyP(c)
    return queue(c)
# 3:2 の相手：高く2回はねる玉（4つの区間を、行って戻る。3秒で元へ）
RSH = [6.55, 7.08]
DB = rad(0.0)
shP = lambda s, q: dirv(AH0 + DH * 3 * (s + q) + DB) * RSH[s % 2] + Y3 * YH
def shut(s, t):   # s 番の玉の位置。区間 s を進むのは、本線の玉がその区間にいる時
    u = per(t, 3.0, C_H0 + 1.5 * s); A = lambda q: shP(s, q)
    n = int(u / .75 + 1e-9) % 4; q = (0, .5, 1, .5, 0); return fly(A(q[n]), A(q[n + 1]), .75, u - .75 * n)
# ---- 籠（円すい）の半径
rc = lambda y: 9.35 - .585 * y
# ---- 楽譜
CH = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]; ROOT = [38, 45, 47, 42, 43, 38, 43, 45]; MIN = [0, 0, 1, 1, 0, 0, 0, 0]
chord = lambda t: int((t % TT + 1e-6) / 3) % 8; bar = lambda t: int((t % TT + 1e-6) / 3)
tones = lambda c: [ROOT[c] % 12, (ROOT[c] + (3 if MIN[c] else 4)) % 12, (ROOT[c] + 7) % 12]; ladder = lambda c, lo, n=8: [m for m in range(lo, lo + 44) if m % 12 in tones(c)][:n]
_ = 0
MEL = [[78, _, _, 81, _, 78, _, 74], [76, _, _, 73, _, 76, _, 81], [74, _, _, 78, _, 74, _, 71], [73, _, _, 69, _, 73, _, 78], [71, _, 74, _, 79, _, 78, 76], [74, _, 78, _, 81, _, 79, 78], [79, _, 83, _, 81, _, 79, 78], [76, _, 78, _, 76, _, 73, _],
       [78, 76, 78, 81, _, 86, _, 81], [76, _, 81, 85, _, 81, _, 76], [78, _, 83, _, 81, 78, _, 74], [76, _, 73, _, 78, _, 81, _], [83, _, 81, 79, _, 78, _, 74], [78, _, 81, _, 78, 76, 74, _], [71, _, 74, _, 79, _, 78, 79], [76, _, _, 73, _, 76, _, _]]
# 鈴の場所（すべり台。.75秒おきに16回。前半8つは裏拍、後半8つは表拍 → 8分音符の全部の位置に2つずつ）
BC = [6.375 + .75 * i for i in range(8)] + [12.0 + .75 * i for i in range(8)]
FORK = [(1.875 + .375 * 0 + .75 * k, m) for k, m in enumerate((57, 62, 64, 69, 74))]      # 昇降機の音叉（動かない5本。どの和音にも当たりにくい音）
PEN = [(3.0, 0.0, 0), (3.0, 1.5, 0), (1.5, 0.0, 1), (1.5, .75, 1), (1.0, 0.0, 2), (1.0, .5, 2)]      # 振り子：周期、内側で当たる時刻、輪
LPEN = lambda T: GR * (T / TAU) ** 2
PY_ = [3.05, 3.75, 4.45]; PAZ = [rad(a) for a in (205, 227.5, 237, 259.5, 216, 246)]; PRC = lambda k: rc(PY_[k]) + .30
@functools.lru_cache(None)
def events():   # (種類, 時刻, 当たる場所, 高さ or 0＝休符, 番号)
    ev = []; ad = lambda k, t, p, m, i=0: ev.append((k, round(t % TT, 6), np.asarray(p, float), m, i))
    for n in range(16):
        T = 3.0 * n; ad("rocker", T, PL, ROOT[chord(T)], n)
        for i, c in enumerate(BC): t = T + c % 3; s = int(round((c % 3) / .375)) % 8; m = MEL[bar(t)][s]; use = (i % 8) // 4 == (bar(t) + s) % 2; ad("bell", t, bpos(c), m if use else 0, i)      # 2つの候補を小節ごとに使い分ける
        for i, (c, m) in enumerate(FORK): ad("fork", T + c % 3, bpos(c), m, i)
        for j in range(13): c = C_H0 + .5 * j; t = T + c % 3; q = int(round((t % 3) / .5)) % 6; ad("hopA", t, hopP(j), ladder(chord(t), 57 if j < 6 else 69)[(0, 2, 1, 3, 2, 1)[q]], j)
        for s in range(4):
            for h, q in enumerate((0, .5, 1, .5)): t = T + (C_H0 + 1.5 * s + .75 * h) % 3; ad("hopB", t, shP(s, q), ladder(chord(t), 50)[(0, 1, 2, 1)[int(round((t % 3) / .75)) % 4]], 4 * s + h)
        for k in range(8): c = C_K1 + .375 * k; t = T + c % 3; q = int(round((t % 3) / .375)) % 8; ad("key1", t, keyP(c), (ladder(chord(t), 57)[(0, 1, 2, 3, 4, 3, 2, 1)[q]] if k < 8 else (ladder(chord(t), 69)[(4, 3, 2, 1, 0, 1, 2, 3)[q]] if q % 2 else 0)), k)
        for k in range(8): c = C_K2 + .375 * k; t = T + c % 3; q = int(round((t % 3) / .375)) % 8; ad("key2", t, keyP(c), (ladder(chord(t), 45)[(0, 0, 2, 0, 1, 0, 2, 0)[q]] if k < 8 and q % 2 == 0 else 0), k)
        for i, (Tp, t0, h) in enumerate(PEN):
            for r in range(int(round(3 / Tp))): t = T + t0 + r * Tp; q = int(round((t % 3) / (Tp / 2))); ad("pend", t, dirv(PAZ[i]) * PRC(h) + Y3 * PY_[h], ladder(chord(t), (45, 62, 74)[h])[(1 + i % 2, (0, 2, 1, 2)[q % 4], (0, 1, 2, 1, 0, 2)[q % 6])[h]], i)
    return sorted(ev, key=lambda e: e[1])
@functools.lru_cache(None)
def plates():   # 籠に付く板・鈴：同じ場所に同じ時に当たる物。籠の上の角 φ ＝ 当たる向き − 籠の角
    out = {}
    for k, t, p, m, i in events():
        if k == "fork": continue
        ph = (math.atan2(p[0], p[2]) - tab(t)) % TAU; r = math.hypot(p[0], p[2]); key = (k if k != "bell" else f"bell{i:02d}", round(math.degrees(ph) / .2) % 1800, round(r, 1)); out.setdefault(key, dict(kind=k, ph=ph, r=r, y=p[1], m=m, i=i, hits=[]))
        if out[key]["m"] != m: out[key].setdefault("clash", []).append((t, m))
        out[key]["hits"].append(t)
    return list(out.values())
if __name__ == "__main__":
    J = [C_FLY, C_L0, C_L1, C_S1, C_W1, C_A1, C_H0, C_H1, C_K1, C_K1e, C_K2, C_K2e, C_X1, TT]; print("道の切れ目の飛び", [round(float(np.linalg.norm(bpos(c + 1e-6) - bpos(c - 1e-6))), 4) for c in J]); print("速さ", [(c0, round(float(max(np.linalg.norm(bpos(c + .01) - bpos(c)) / .01 for c in np.arange(c0 + .01, c1 - .02, .05))), 1)) for c0, c1 in zip([0] + J, J)])
    print("最高点", [(n, round(T * T * GR / 8, 3), "初速", round(GR * T / 2, 3)) for n, T in (("3回", .5), ("2回", .75))], "振り子", [round(LPEN(T), 3) for T in (3, 1.5, 1)])
    P = plates(); from collections import Counter; print("籠の板", Counter(p["kind"] for p in P), "音の付いた物", sum(p["m"] > 0 for p in P)); print("1枚に2つの音程が要る板", [(p["kind"], p["i"], p["m"], p.get("clash")) for p in P if "clash" in p][:8], sum("clash" in p for p in P))
    for k in ("bell", "hopA", "hopB", "key1", "key2", "pend"):
        S = {}
        for p in P:
            if p["kind"] == k: S.setdefault((p["i"] if k == "bell" else 0, round(p["r"], 1), round(p["y"], 1)), []).append(p["ph"])
        g = [min(np.diff(np.sort(np.append(v, np.array(v).min() + TAU)))) * q[1] for q, v in S.items() if len(v) > 1]; print(k, "となりとの間（最小）", round(float(min(g)), 2))
    n = 60; G = np.array([[bpos(t + 3 * k) for k in range(16)] + [shut(s, t) for s in range(4)] for t in np.arange(0, 3, 3 / n)]); D = min((float(np.linalg.norm(q[i] - q[j])), i, j, a) for a, q in enumerate(G) for i in range(20) for j in range(i)); print("玉どうしの最小の間", D)
    seg = dict(飛行=(0, .75), 入口=(.75, 1.5), 昇降=(1.5, 6), すべり台=(6, 19.5), 円盤=(19.5, 21.75), 腕=(21.75, 23.25), 跳ね=(23.25, 30.375), 鍵盤=(30.375, 42.75), 出口=(42.75, 44.7)); Z = {k: (np.arange(a, b, .02), np.array([bpos(c) for c in np.arange(a, b, .02)])) for k, (a, b) in seg.items()}; ks = list(Z)
    for i in range(len(ks)):
        for j in range(i):
            (ca, A), (cb, B_) = Z[ks[i]], Z[ks[j]]; d = np.linalg.norm(A[:, None] - B_[None], axis=2); q = np.abs(ca[:, None] - cb[None]); q = np.minimum(q, 48 - q); d = np.where(q < .7, 9, d); d.min() < .8 and print("  道どうしが近い", ks[j], ks[i], round(float(d.min()), 2))
    e = events(); print("音", sum(x[3] > 0 for x in e), "旋律", sum(1 for x in e if x[0] == "bell" and x[3]), "/", sum(1 for b in MEL for m in b if m))
