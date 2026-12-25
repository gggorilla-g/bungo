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
AL = rad(620)      # 打ち出しの向き（鍵盤を下りた玉が、外周を152度まわって帰る所）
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
T_XF = .6; XA = EXA + rad(9); RO, YO, DWELL = 11.55, 1.85, .375; PX = dirv(XA) * RO + Y3 * YO      # 鍵盤から外周のレールへ跳ぶ
def exitp(u):   # 外周のレール：下って、最後に少し登って打ち出し口へ
    a = XA + (AL - XA) * u; r = RO - (RO - RL0) * sm((u - .90) / .10); y = YO + (.42 - YO) * (lambda q: q * (2 - q))(min(1, u / .86)) if u < .86 else .42 + (YLA - .42) * sm((u - .86) / .14)
    return dirv(a) * r + Y3 * y
@functools.lru_cache(None)
def extab(): P = np.array([exitp(x) for x in np.linspace(0, 1, 1601)]); return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
@functools.lru_cache(None)
def exrun():   # 転がる速さ：v² ＝ v0² ＋ (10/7)g×下りた高さ − 抵抗×道のり。帰り着く時刻に合う抵抗を求める
    P, S = extab(); T = TT - DWELL - C_K2e - T_XF; v0 = 1.9; q = v0 * v0 + 10 / 7 * GR * (P[0, 1] - P[:, 1]); lo, hi = -.2, 2.0
    def tm(c): v = np.sqrt(np.maximum(q - c * S, .04)); return v, np.concatenate([[0], np.cumsum(np.diff(S) * 2 / (v[1:] + v[:-1]))])
    for _i in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if tm(m)[1][-1] < T else (lo, m)
    v, t_ = tm(lo); return t_ * T / t_[-1], S, v, lo
def queue(c):
    if c < C_K2e + T_XF: return fly(keyP(C_K2e), PX, T_XF, c - C_K2e)
    t_, S, v, _c = exrun(); P, S = extab(); s = np.interp(c - C_K2e - T_XF, t_, S); return np.array([np.interp(s, S, P[:, i]) for i in range(3)])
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
CH = "D Bm D F#m G D Em A D Bm D D G D A D".split(); ROOT = [38, 47, 42, 42, 43, 38, 40, 45, 38, 47, 42, 38, 43, 42, 45, 38]; TN = dict(D=(2, 6, 9), Bm=(11, 2, 6), Em=(4, 7, 11), G=(7, 11, 2), A=(9, 1, 4)); TN["F#m"] = (6, 9, 1)      # ROOT は低音（D/F# も使う）
chord = bar = lambda t: int((t % TT + 1e-6) / 3)
tones = lambda c: TN[CH[c]]; ladder = lambda c, lo, n=8: [m for m in range(lo, lo + 44) if m % 12 in tones(c)][:n]
_ = 0
J_ = [[78, _, 78, _, 78, _, _, _], [78, _, 78, _, 78, _, _, _], [78, _, 81, _, 74, _, _, 76], [78, _, _, _, _, _, _, _], [79, _, 79, _, 79, _, _, 79], [79, _, 78, _, 78, _, 78, 78]]      # ジングルベル（J.ピアポント、1857年）のサビ16小節
MEL = J_ + [[78, _, 76, _, 76, _, 78, _], [76, _, _, _, 81, _, _, _]] + J_ + [[81, _, 81, _, 79, _, 76, _], [74, _, _, _, _, _, _, _]]
MEL = MEL[-2:] + MEL[:-2]; CH = CH[-2:] + CH[:-2]; ROOT = ROOT[-2:] + ROOT[:-2]      # サビの頭を、カメラの玉がすべり台に入る時刻（6秒）に合わせる
# すべり台の板：カメラの玉が通ると、サビの出だし4小節になる。動かないので、あとの玉も同じ節を1小節おくれで追いかける（輪唱）
SPL = [(6.0 + 3 * b + .375 * i, m) for b in range(4) for i, m in enumerate(J_[b]) if m] + [(16.5, 69), (18.0, 71), (18.75, 71)]
RPL = [(39.0, 78), (40.5, 69), (42.0, 71), (42.75, 71), (43.5, 71), (44.625, 71), (45.0, 71), (45.75, 69), (46.5, 69)]      # 外周のレールの板：旋律と同じ刻みで、3度上のシとラ
# 裏拍の和音（12/25 持ち主の案）：旋律が休む裏拍に、3枚組みの板。m ＝ 1000＋小節 で表す
chn = lambda m: ladder(m - 1000, 57, 3)
SPL = sorted(SPL + [(6.0 + 3 * b + .375 * i, 1002 + b) for b in range(4) for i in (1, 3, 5, 7) if not J_[b][i]])
key2m = lambda b, s: MEL[b][s] or (1000 + b if s % 2 else 0)
JNG = [38.25, 39.75, 41.25, 42.375, 43.125, 43.875, 45.375, 46.125]      # 外周のレールに吊った鈴。玉が頭で押して鳴らす。打ち出し口に近いほど間がつまる
RJ, LJ, HJ = .115, .425, .62      # 鈴の半径、吊りの長さ、支点の高さ（玉の中心から）
@functools.lru_cache(None)
def jswing(i):   # 鈴のふれ：玉に押し上げられ、乗りこえられたあとは減りながら振れる振り子（0.002秒ごと）
    v = float(np.linalg.norm(bpos(JNG[i] + .01) - bpos(JNG[i] - .01)) / .02); R_ = RBL + RJ; x0 = -math.sqrt(R_ ** 2 - (HJ - LJ) ** 2); th = om = 0.0; out = []
    for k in range(1501):
        out.append(th); h = .002 * 4 / 3; om += (-GR / LJ * math.sin(th) - 1.5 * om) * h; o = th; th += om * h; xb = x0 + v * k * .002
        while xb < LJ * math.sin(th) + .02 and math.hypot(LJ * math.sin(th) - xb, HJ - LJ * math.cos(th)) < R_ and th < 1.3: th += .002
        if th > o + om * h + 1e-9: om = min((th - o) / h, v / LJ)
    out = np.array(out); return out * (1 - np.clip((np.arange(1501) * .002 - 2.4) / .6, 0, 1) ** 2)
FORK = [(1.875 + .375 * 0 + .75 * k, m) for k, m in enumerate((57, 64, 66, 69, 71))]      # 昇降機の音叉（動かない5本。どの和音にも当たりにくい音）
@functools.lru_cache(None)
def events():   # (種類, 時刻, 当たる場所, 高さ or 0＝休符, 番号)
    ev = []; ad = lambda k, t, p, m, i=0: ev.append((k, round(t % TT, 6), np.asarray(p, float), m, i))
    for n in range(16):
        T = 3.0 * n; ad("rocker", T, PL, ROOT[chord(T)], n)
        for i, (c, m) in enumerate(SPL): ad("slide", T + c % 3, bpos(c), m, i)
        for i, (c, m) in enumerate(RPL): ad("rail", T + c % 3, bpos(c), m, i)
        for i, (c, m) in enumerate(FORK): ad("fork", T + c % 3, bpos(c), m, i)
        for i, c in enumerate(JNG): ad("jing", T + c % 3, bpos(c), 88 + i % 4, i)
        for i in range(3): c = C_S1 + .75 * i; ad("disc", T + c % 3, bpos(c), 84 + i, i)
        ad("stop", T + (TT - DWELL) % 3, PL, 90, 0)
        for j in range(13): c = C_H0 + .5 * j; t = T + c % 3; q = int(round((t % 3) / .5)) % 6; ad("hopA", t, hopP(j), ladder(chord(t), 57 if j < 6 else 62)[q], j)
        for s in range(4):
            for h, q in enumerate((0, .5, 1, .5)): t = T + (C_H0 + 1.5 * s + .75 * h) % 3; ad("hopB", t, shP(s, q), ladder(chord(t), 45)[(0, 2, 1, 2)[int(round((t % 3) / .75)) % 4]], 4 * s + h)
        for k in range(8): c = C_K1 + .375 * k; t = T + c % 3; q = int(round((t % 3) / .375)) % 8; ad("key1", t, keyP(c), MEL[bar(t)][q] - 12 if MEL[bar(t)][q] else 1000 + bar(t) if q % 2 else (ladder(chord(t), 57)[(0, 1, 2, 3, 4, 3, 2, 1)[q]] if k < 8 else (ladder(chord(t), 69)[(4, 3, 2, 1, 0, 1, 2, 3)[q]] if q % 2 else 0)), k)
        for k in range(8): c = C_K2 + .375 * k; t = T + c % 3; s_ = int(round((t % 3) / .375)) % 8; ad("key2", t, keyP(c), key2m(bar(t), s_), k)      # 旋律：1枚の鍵が48秒に1回だけ鳴る。休符は白いフェルトの鍵
    return sorted(ev, key=lambda e: e[1])
@functools.lru_cache(None)
def plates():   # 籠に付く板・鈴：同じ場所に同じ時に当たる物。籠の上の角 φ ＝ 当たる向き − 籠の角
    out = {}
    for k, t, p, m, i in events():
        if k in ("fork", "slide", "rail", "jing", "disc", "stop"): continue
        ph = (math.atan2(p[0], p[2]) - tab(t)) % TAU; r = math.hypot(p[0], p[2]); key = (k, round(math.degrees(ph) / .2) % 1800, round(r, 1)); out.setdefault(key, dict(kind=k, ph=ph, r=r, y=p[1], m=m, i=i, hits=[]))
        if out[key]["m"] != m: out[key].setdefault("clash", []).append((t, m))
        out[key]["hits"].append(t)
    return list(out.values())
if __name__ == "__main__":
    J = [C_FLY, C_L0, C_L1, C_S1, C_W1, C_A1, C_H0, C_H1, C_K1, C_K1e, C_K2, C_K2e, TT]; print("道の切れ目の飛び", [round(float(np.linalg.norm(bpos(c + 1e-6) - bpos(c - 1e-6))), 4) for c in J]); print("速さ", [(c0, round(float(max(np.linalg.norm(bpos(c + .01) - bpos(c)) / .01 for c in np.arange(c0 + .01, c1 - .02, .05))), 1)) for c0, c1 in zip([0] + J, J)])
    print("最高点", [(n, round(T * T * GR / 8, 3), "初速", round(GR * T / 2, 3)) for n, T in (("3回", .5), ("2回", .75))], "外周", [round(float(x), 2) for x in (extab()[1][-1], exrun()[2].min(), exrun()[2].max(), exrun()[2][-1], exrun()[3])])
    P = plates(); from collections import Counter; print("籠の板", Counter(p["kind"] for p in P), "音の付いた物", sum(p["m"] > 0 for p in P)); print("1枚に2つの音程が要る板", [(p["kind"], p["i"], p["m"], p.get("clash")) for p in P if "clash" in p][:8], sum("clash" in p for p in P))
    for k in ("hopA", "hopB", "key1", "key2"):
        S = {}
        for p in P:
            if p["kind"] == k: S.setdefault((0, round(p["r"], 1), round(p["y"], 1)), []).append(p["ph"])
        g = [min(np.diff(np.sort(np.append(v, np.array(v).min() + TAU)))) * q[1] for q, v in S.items() if len(v) > 1]; print(k, "となりとの間（最小）", round(float(min(g)), 2))
    n = 60; G = np.array([[bpos(t + 3 * k) for k in range(16)] + [shut(s, t) for s in range(4)] for t in np.arange(0, 3, 3 / n)]); D = min((float(np.linalg.norm(q[i] - q[j])), i, j, a) for a, q in enumerate(G) for i in range(20) for j in range(i)); print("玉どうしの最小の間", D)
    seg = dict(飛行=(0, .75), 入口=(.75, 1.5), 昇降=(1.5, 6), すべり台=(6, 19.5), 円盤=(19.5, 21.75), 腕=(21.75, 23.25), 跳ね=(23.25, 30.375), 鍵盤=(30.375, 36.7), 外周=(37, 47.4)); Z = {k: (np.arange(a, b, .02), np.array([bpos(c) for c in np.arange(a, b, .02)])) for k, (a, b) in seg.items()}; ks = list(Z)
    for i in range(len(ks)):
        for j in range(i):
            (ca, A), (cb, B_) = Z[ks[i]], Z[ks[j]]; d = np.linalg.norm(A[:, None] - B_[None], axis=2); q = np.abs(ca[:, None] - cb[None]); q = np.minimum(q, 48 - q); d = np.where(q < .7, 9, d); d.min() < .8 and print("  道どうしが近い", ks[j], ks[i], round(float(d.min()), 2))
    e = events(); print("音", sum(x[3] > 0 for x in e), "旋律", sum(1 for x in e if x[0] == "key2" and 0 < x[3] < 1000), "/", sum(1 for b in MEL for m in b if m))
