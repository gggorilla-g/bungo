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
C_FLY, C_L0, C_L1, C_S1, C_W1, C_A1, C_K1, C_K2e = .75, 1.5, 6.0, 19.5, 21.75, 22.5, 24.0, 36.4      # 22.5＝腕が一番速い所で玉が離れる、24＝鍵盤に乗る、36.4＝鍵盤の外の縁
RL0, YLA = 11.0, .62                            # 打ち出しの場所
RX, YL0, YL1 = 1.12, 2.45, 11.2; DD = 3.0; AD = DD / math.sqrt(2); HS = .62; YB = .26 + HS; RA = 4.85; P1 = P0 + 1.5 * math.pi
WW = TAU / 24; YK = 1.46; AK0 = P1 + WW * .3; RK0 = 5.75; DRK = .69 / 3      # 鍵盤はうず巻き：波の谷（24秒で1周）に乗った玉が、3秒で0.69mずつ外へ流れる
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
VA = (RA - AD) / 2 * TAU / 3; R_A1 = (AD + RA) / 2; TR = C_K1 - C_A1; DEC = (VA * TR - (RK0 - R_A1)) * 2 / TR ** 2      # 腕から離れる速さと、坂での減り方
def ramp(x): v = VA - DEC * x; return dirv(P1 + WW * max(0, x - (TR - .6)) ** 2 / 1.2) * (R_A1 + VA * x - DEC * x * x / 2) + Y3 * (YB + (YK - YB) * (VA ** 2 - v * v) / (VA ** 2 - (VA - DEC * TR) ** 2))      # 勢いの分だけ登る坂
kaz = lambda c: AK0 + WW * (c - C_K1); XK = 35.8; RKE = 9.15; QK = (RKE - RK0 - DRK * (C_K2e - C_K1)) / (C_K2e - XK) ** 2
rkey = lambda c: RK0 + DRK * (c - C_K1) + QK * max(0, c - XK) ** 2
def keyP(c): return dirv(kaz(c)) * rkey(c) + Y3 * YK
EXA = kaz(C_K2e)
XA = EXA; RO, YO, DWELL = 11.55, YK, .375
def exitp(u):   # 外周のレール：鍵盤の縁からそのまま転がり出て下り、最後に少し登って打ち出し口へ
    a = XA + (AL - XA) * u; k0 = (DRK + 2 * QK * (C_K2e - XK)) / WW * (AL - XA); w = .17; x = min(1, u / w); r = RKE + (RO - RKE) * (3 * x * x - 2 * x ** 3) + k0 * w * (x - 2 * x * x + x ** 3) - (RO - RL0) * sm((u - .90) / .10); y = YO + (.42 - YO) * sm(u / .86) if u < .86 else .42 + (YLA - .42) * sm((u - .86) / .14)
    return dirv(a) * r + Y3 * y
@functools.lru_cache(None)
def extab(): P = np.array([exitp(x) for x in np.linspace(0, 1, 1601)]); return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
@functools.lru_cache(None)
def exrun():   # 転がる速さ：v² ＝ v0² ＋ (10/7)g×下りた高さ − 抵抗×道のり。帰り着く時刻に合う抵抗を求める
    P, S = extab(); T = TT - DWELL - C_K2e; v0 = float(np.linalg.norm(keyP(C_K2e) - keyP(C_K2e - .002)) / .002); q = v0 * v0 + 10 / 7 * GR * (P[0, 1] - P[:, 1]); lo, hi = -.2, 2.0
    def tm(c): v = np.sqrt(np.maximum(q - c * S, .04)); return v, np.concatenate([[0], np.cumsum(np.diff(S) * 2 / (v[1:] + v[:-1]))])
    for _i in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if tm(m)[1][-1] < T else (lo, m)
    v, t_ = tm(lo); return t_ * T / t_[-1], S, v, lo
def queue(c): t_, S, v, _c = exrun(); P, S = extab(); s = np.interp(c - C_K2e, t_, S); return np.array([np.interp(s, S, P[:, i]) for i in range(3)])
def bpos(c):
    c %= TT
    if c < C_FLY: return fly(PL, PE, C_FLY, c)
    if c < C_L0: return entry((c - C_FLY) / (C_L0 - C_FLY))
    if c < C_L1: return dirv(AL) * RX + Y3 * (YL0 + (YL1 - YL0) * (c - C_L0) / (C_L1 - C_L0))
    if c < C_S1: return slide(c - C_L1)
    if c < C_W1: return relay(c - C_S1)
    if c < C_A1: return dirv(P1) * arm_r(c) + Y3 * YB
    if c < C_K1: return ramp(c - C_A1)
    if c < C_K2e: return keyP(c)
    return queue(c)
# ---- 籠（円すい）の半径
rc = lambda y: 9.35 - .585 * y
# ---- 楽譜
CH = "D Bm D F#m G D Em A D Bm D D G D A D".split(); ROOT = [38, 47, 42, 42, 43, 38, 40, 45, 38, 47, 42, 38, 43, 42, 45, 38]; TN = dict(D=(2, 6, 9), Bm=(11, 2, 6), Em=(4, 7, 11), G=(7, 11, 2), A=(9, 1, 4)); TN["F#m"] = (6, 9, 1)      # ROOT は低音（D/F# も使う）
chord = bar = lambda t: int((t % TT + 1e-6) / 3)
tones = lambda c: TN[CH[c]]; ladder = lambda c, lo, n=8: [m for m in range(lo, lo + 44) if m % 12 in tones(c)][:n]
_ = 0
J_ = [[78, _, 78, _, 78, _, _, _], [78, _, 78, _, 78, _, _, _], [78, _, 81, _, 74, _, _, 76], [78, _, _, _, _, _, _, _], [79, _, 79, _, 79, _, _, 79], [79, _, 78, _, 78, _, 78, 78]]      # ジングルベル（J.ピアポント、1857年）のサビ16小節
MEL = J_ + [[78, _, 76, _, 76, _, 78, _], [76, _, _, _, 81, _, _, _]] + J_ + [[81, _, 81, _, 79, _, 76, _], [74, _, _, _, _, _, _, _]]
MEL = MEL[-2:] + MEL[:-2]; CH = CH[-2:] + CH[:-2]; ROOT = ROOT[-2:] + ROOT[:-2]      # 曲の頭 ＝ すべり台を降り始める6秒。動画もここから始まる（12/25 持ち主）
# カメラの玉（0秒に打ち出される玉）が通る所に、サビ16小節を頭から終わりまで順に並べる。動かない板はあとの玉も同じ順に踏む
at = lambda c: MEL[int(c / 3 + 1e-6)][int(round((c % 3) / .375)) % 8]
# 裏拍の和音（12/25 持ち主の案）：旋律が休む裏拍に、3枚組みの板。m ＝ 1000＋小節 で表す
chn = lambda m: ladder(m - 1000, 57, 3)
cell = lambda c: at(c) or (1000 + int(c / 3 + 1e-6) if int(round((c % 3) / .375)) % 2 else 0)
SPL = [(c, cell(c)) for c in (.75, 1.125, 1.5)] + [(6 + .375 * i, cell(6 + .375 * i)) for i in range(35) if cell(6 + .375 * i) >= 1000] + [(c, cell(c)) for c in (22.5, 22.875, 23.25)]      # 入口のレール、すべり台、坂
rng_ = [36.75 + .375 * i for i in range(29)]; JNG = [(6 + .375 * i, at(6 + .375 * i)) for i in range(35) if at(6 + .375 * i)] + [(c, at(c)) for c in rng_ if at(c)]      # すべり台と外周の旋律は全部、レールの上に吊った鈴。玉が頭で押して鳴らす
RPL = [(c, cell(c)) for c in rng_ if cell(c) >= 1000 and c < 46.6]      # 裏拍は銅の3枚組み
DSC = [(19.5, 79), (20.25, 0), (21.0, 79), (21.75, 78)]      # 円盤が動き出す・止まる時の鈴
PARTS = ["bass", "low", "mel", "mel"]
def keym(k, b):   # うず巻きの鍵：k＝玉が乗ってから何枚目か、b＝小節
    if k < 0: return at(23.625) if b == 7 else 0
    l, s = k // 8, k % 8; m = MEL[b][s]
    if b == 8 + l or k == 32: return cell(24 + .375 * k) if b == (8 + l) % 16 or k < 32 else (m or 0)
    if s % 2 and not m: return 1000 + b
    if l == 0: return 0 if s % 2 else (ROOT[b] + (12 if ROOT[b] < 43 else 0) if s % 4 == 0 else min(tones(b), key=lambda p: abs((p - ROOT[b] - 7) % 12)) + 48)
    return (m - 12 if l == 1 else m) if m else 0
rbell = lambda m, c=0: (.150 - .0065 * (m - 74)) * (1.2 if c > 30 else 1); HJ = .68; LJ_ = lambda m, c=0: HJ - (RBL + rbell(m, c) - .075)      # 鈴の半径（大きいほど低い）、支点の高さ、吊りの長さ
@functools.lru_cache(None)
def jswing(i):   # 鈴のふれ：玉に押し上げられ、乗りこえられたあとは減りながら振れる振り子（0.002秒ごと）
    c_, m_ = JNG[i]; RJ, LJ = rbell(m_, c_), LJ_(m_, c_); v = float(np.linalg.norm(bpos(c_ + .02) - bpos(c_)) / .02); R_ = RBL + RJ; x0 = -math.sqrt(R_ ** 2 - (HJ - LJ) ** 2); th = om = 0.0; out = []
    for k in range(1501):
        out.append(th); h = .002 * 4 / 3; om += (-GR / LJ * math.sin(th) - 1.5 * om) * h; o = th; th += om * h; xb = x0 + v * k * .002
        while xb < LJ * math.sin(th) + .02 and math.hypot(LJ * math.sin(th) - xb, HJ - LJ * math.cos(th)) < R_ and th < 1.3: th += .002
        if th > o + om * h + 1e-9: om = min((th - o) / h, v / LJ)
    out = np.array(out); return out * (1 - np.clip((np.arange(1501) * .002 - 2.4) / .6, 0, 1) ** 2)
FORK = [(2.25, 76), (3.0, 74), (3.75, 78), (4.5, 81), (5.25, 86)]      # 昇降機の横の鈴：サビの最後の2音と、そのあと昇りながら レの和音
@functools.lru_cache(None)
def events():   # (種類, 時刻, 当たる場所, 高さ or 0＝休符, 番号)
    ev = []; ad = lambda k, t, p, m, i=0: ev.append((k, round(t % TT, 6), np.asarray(p, float), m, i))
    for n in range(16):
        T = 3.0 * n; ad("rocker", T, PL, ROOT[chord(T)] if n else at(0), n)
        for i, (c, m) in enumerate(SPL): ad("slide", T + c % 3, bpos(c), m, i)
        for i, (c, m) in enumerate(RPL): ad("rail", T + c % 3, bpos(c), m, i)
        for i, (c, m) in enumerate(FORK): ad("fork", T + c % 3, bpos(c), m, i)
        for i, (c, m) in enumerate(JNG): ad("jing" if c > 30 else "sbell", T + c % 3, bpos(c), m, i)
        for i, (c, m) in enumerate(DSC): ad("disc", T + c % 3, bpos(c), m, i)
        ad("stop", T + (TT - DWELL) % 3, PL, 78, 0)
        for k in range(-1, 33): c = C_K1 + .375 * k; t = T + c % 3; ad("key", t, bpos(c), keym(k, bar(t)), k)
    return sorted(ev, key=lambda e: e[1])
@functools.lru_cache(None)
def plates():   # 籠に付く板・鈴：同じ場所に同じ時に当たる物。籠の上の角 φ ＝ 当たる向き − 籠の角
    out = {}
    for k, t, p, m, i in events():
        if k in ("fork", "slide", "rail", "sbell", "jing", "disc", "stop"): continue
        ph = (math.atan2(p[0], p[2]) - tab(t)) % TAU; r = math.hypot(p[0], p[2]); key = (k, round(math.degrees(ph) / .2) % 1800, round(r, 1)); out.setdefault(key, dict(kind=k, ph=ph, r=r, y=p[1], m=m, i=i, hits=[]))
        if out[key]["m"] != m: out[key].setdefault("clash", []).append((t, m))
        out[key]["hits"].append(t)
    return list(out.values())
if __name__ == "__main__":
    J = [C_FLY, C_L0, C_L1, C_S1, C_W1, C_A1, C_K1, C_K2e, TT]; print("道の切れ目の飛び", [round(float(np.linalg.norm(bpos(c + 1e-6) - bpos(c - 1e-6))), 4) for c in J], "速さの切れ目", [(c, round(float(np.linalg.norm((bpos(c + 2e-3) - bpos(c + 1e-3)) - (bpos(c - 1e-3) - bpos(c - 2e-3)))) / 1e-3, 2)) for c in J[:-1]])
    print("速さ", [(c0, round(float(max(np.linalg.norm(bpos(c + .01) - bpos(c)) / .01 for c in np.arange(c0 + .01, c1 - .02, .05))), 1)) for c0, c1 in zip([0] + J, J)]); print("坂の高さ", round(YK - YB, 3), "勢いで登れる高さ", round(.7 * (VA ** 2 - (VA - DEC * TR) ** 2) / GR, 3), "外周", [round(float(x), 2) for x in (extab()[1][-1], exrun()[2].min(), exrun()[2].max(), exrun()[2][-1], exrun()[3])])
    P = plates(); from collections import Counter; print("籠の板", Counter(p["kind"] for p in P), "音の付いた物", sum(p["m"] > 0 for p in P)); print("1枚に2つの音程が要る板", [(p["kind"], p["i"], p["m"], p.get("clash")) for p in P if "clash" in p][:8], sum("clash" in p for p in P))
    for k in ("key",):
        S = {}
        for p in P:
            if p["kind"] == k: S.setdefault((p["i"], round(p["r"], 1)), []).append(p["ph"])
        g = [min(np.diff(np.sort(np.append(v, np.array(v).min() + TAU)))) * q[1] for q, v in S.items() if len(v) > 1]; print(k, "となりとの間（最小）", round(float(min(g)), 2))
    n = 60; G = np.array([[bpos(t + 3 * k) for k in range(16)] for t in np.arange(0, 3, 3 / n)]); D = min((float(np.linalg.norm(q[i] - q[j])), i, j, a) for a, q in enumerate(G) for i in range(16) for j in range(i)); print("玉どうしの最小の間", D)
    seg = dict(飛行=(0, .75), 入口=(.75, 1.5), 昇降=(1.5, 6), すべり台=(6, 19.5), 円盤=(19.5, 21.75), 腕=(21.75, 24), 鍵盤=(24, 36.4), 外周=(36.4, 47.4)); Z = {k: (np.arange(a, b, .02), np.array([bpos(c) for c in np.arange(a, b, .02)])) for k, (a, b) in seg.items()}; ks = list(Z)
    for i in range(len(ks)):
        for j in range(i):
            (ca, A), (cb, B_) = Z[ks[i]], Z[ks[j]]; d = np.linalg.norm(A[:, None] - B_[None], axis=2); q = np.abs(ca[:, None] - cb[None]); q = np.minimum(q, 48 - q); d = np.where(q < .7, 9, d); d.min() < .8 and print("  道どうしが近い", ks[j], ks[i], round(float(d.min()), 2))
    e = events(); print("音", sum(x[3] > 0 for x in e)); H_ = {round(x[1], 3): (x[0], x[3]) for x in e if np.linalg.norm(bpos(x[1]) - x[2]) < 1e-6 and 0 < x[3] < 1000}; print("カメラの玉が鳴らす旋律", sum(1 for b in range(16) for q in range(8) if MEL[b][q] and H_.get(round(3 * b + .375 * q, 3), (0, 0))[1] == MEL[b][q]), "/ 51  ちがう所", [(3 * b + .375 * q, MEL[b][q], H_.get(round(3 * b + .375 * q, 3))) for b in range(16) for q in range(8) if MEL[b][q] and H_.get(round(3 * b + .375 * q, 3), (0, 0))[1] != MEL[b][q]])
