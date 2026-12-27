# percanon.py — 「永遠にカノンを奏でる機械」の設計計算（12/27 持ち主の仕様書 9章：制作の前に設計と検証）
#   先に発音時刻を決め、そこから寸法・角速度・投入間隔を逆算する。1拍=1秒、和音4秒、1周期32秒、定常ループ128秒
#   python3 tools/percanon.py check | csv 出力先
import math, sys, csv, json, random
import numpy as np
G = 9.81; TAU = 2 * math.pi; BAR = 32.0; LOOP = 128.0; INTRO = 192.0; REP = 13      # 音は160秒で全部そろうが、最初の球が塔2を降りきるのは192秒。球の並びまで同じになる192秒からを定常ループにする
# ---- 音階と和音
SC = [1, 2, 4, 6, 7, 9, 11]; NAMES = "C C# D D# E F F# G G# A A# B".split(); nm = lambda m: f"{NAMES[m % 12]}{m // 12 - 1}"
CH = [("D", (2, 6, 9)), ("A", (9, 1, 4)), ("Bm", (11, 2, 6)), ("F#m", (6, 9, 1)), ("G", (7, 11, 2)), ("D", (2, 6, 9)), ("G", (7, 11, 2)), ("A", (9, 1, 4))]
BASS = [50, 45, 47, 42, 43, 38, 43, 45]      # D3 A2 B2 F#2 G2 D2 G2 A2（原曲の低音と同じ並び）
TH1 = [78, 76, 74, 73, 71, 69, 71, 73]; TH2 = [74, 73, 71, 69, 67, 66, 67, 64]      # 原曲の第1・第2の旋律（著作権の切れた曲）。1音＝和音1つ
scale = lambda lo, hi: [m for m in range(lo, hi + 1) if m % 12 in SC]
def line(theme, others, lo, hi):      # 32音の旋律を1本ずつ決める（動的計画法）。拍1＝主題か和音の音、拍3＝和音の音、拍2・4＝和音の音か隣へ動く経過音
    P = scale(lo, hi); cost = {}; back = []
    def ok(k, m): c = CH[k // 4][1]; return (m == theme[k // 4]) if (theme and k % 4 == 0) else (m % 12 in c if k % 4 in (0, 2) else True)
    def v(k, m):
        c = 0.0 if m % 12 in CH[k // 4][1] else .3
        for o in others:
            d = abs(m - o[k]); c += 4 if d == 0 else 9 if d in (1, 13) else 5 if d in (2, 10, 11, 14) else 3 if d == 6 else 0
        if not theme and k % 4 == 0:
            have = {o[k] % 12 for o in others}; c += -3 if m % 12 not in have else 1.5
        return c
    def tr(k, a, b):
        s = abs(a - b); c = (6 if s == 0 else .35 * s if s <= 4 else 1.0 + .5 * s)
        if s > 9: c += 12
        if a % 12 not in CH[(k - 1) // 4][1] and s > 2: c += 8      # 経過音は隣の音へ進む
        if b % 12 not in CH[k // 4][1] and s > 2: c += 8
        for o in others:
            d0, d1 = (a - o[k - 1]) % 12, (b - o[k]) % 12
            if d0 == d1 and d1 in (0, 7) and a != b: c += 10      # 並行5度・8度
        return c
    best = None
    for s0 in [m for m in P if ok(0, m)]:
        C = {s0: v(0, s0)}; B = []
        for k in range(1, 32):
            N, bk = {}, {}
            for m in P:
                if not ok(k, m): continue
                a = min(C, key=lambda a: C[a] + tr(k, a, m)); N[m] = C[a] + tr(k, a, m) + v(k, m); bk[m] = a
            C = N; B.append(bk)
        for m in C:      # 輪の継ぎ目も数える
            t = C[m] + tr(32 - 0, m, s0) if False else C[m] + (3.5 if m == s0 else .2 * abs(m - s0) if abs(m - s0) <= 4 else 1 + .5 * abs(m - s0))
            if best is None or t < best[0]:
                q = [m]
                for bk in reversed(B): q.append(bk[q[-1]])
                best = (t, q[::-1])
    return best[1]
A_ = line(TH1, [], 62, 79); B_ = line(TH2, [A_], 62, 78); C_ = line(None, [A_, B_], 57, 71); D_ = line(None, [A_, B_, C_], 54, 67); PH = [A_, B_, C_, D_]
# 切りかえ筒：球の型 k（0〜3）ごとに、4つの楽節で何拍目を鳴らすか。型は「何番目に入った球か」で決まる
ON = {1: (0,), 2: (0, 2), 4: (0, 1, 2, 3)}; TYPE = [(1, 2, 2, 1), (2, 4, 1, 2), (2, 2, 4, 1), (4, 1, 2, 2)]
def voice_on(ph, cyc, k): return k % 4 in ON[TYPE[(cyc - ph) % 4][ph]]
HARM = []
for c, (n, tones) in enumerate(CH):      # 和声の球：1拍目と3拍目に2音ずつ
    r = sorted(m for m in range(54, 70) if m % 12 in tones); HARM.append(((r[0], r[1]), (r[1], r[2])))
# ---- 寸法（m）。発音時刻からの逆算
W1 = TAU / 8.0                       # 案内棒の角速度：1周8秒＝打点8つ
R1, R3, PITCH = .300, .220, .070; RB, RHO = .014, 7850.0; M = 4 / 3 * math.pi * RB ** 3 * RHO
V1, V3_ = W1 * R1, W1 * R3; SIN1 = PITCH / math.hypot(TAU * R1, PITCH); SIN3 = PITCH / math.hypot(TAU * R3, PITCH)
CRR = .0015; LAT = .040; STROKE, ELEV = .008, .0015      # 転がり抵抗、接触から発音までの遅れ、レバーの動く長さと仕事
BUCK, VCH = .150, .0375              # バケットの間隔と、チェーンの速さ（4秒に1個、32秒に8個）
Y1T, Y1B, Y2B = 1.30, .74, .18; YTOP, YBOT = 1.42, .10
LIFT = (YTOP - YBOT) / VCH; RET, FEED, RAMP, LEAD = 1.6, 2.0, None, 4.0
aF = lambda s, crr=CRR: 5 / 7 * G * (s - crr); RAMP = V1 / aF(SIN1)
NMAIN, NHARM = 6, 2; TMAIN, THARM = NMAIN * BAR, NHARM * BAR
H12, H34, HB = .003, .0025, .006      # 板の厚み：塔1、塔2、低音。塔2は最長の板が隣とぶつかるので薄くして短くした（3mmだとすき間0.3mm）
def barlen(m, h): f = 440 * 2 ** ((m - 69) / 12); return math.sqrt(1.028 * h * 5055 / f)      # 両端自由の板（アルミ）：f = 1.028 h c / L^2
# ---- 発音の一覧
def events(cyc, voices=(1, 1, 1, 1), harm=True, bass=True):
    ev = []; t0 = cyc * BAR
    for ph in range(4):
        if voices[ph]: ev += [(t0 + k, "主旋律" if ph < 2 else "対旋律", ph, k, PH[ph][k]) for k in range(32) if voice_on(ph, cyc, k)]
    if harm: ev += [(t0 + 4 * c + 2 * b, "和声", 4, 4 * c + 2 * b, m) for c in range(8) for b in (0, 1) for m in HARM[c][b]]
    if bass: ev += [(t0 + 4 * c, "低音", 5, 4 * c, BASS[c]) for c in range(8)]
    return sorted(ev)
def ball_u(j, t): return (t - BAR * j) % TMAIN
def sim(crr, elev, gov=True, n=128, e=.2, sl=SIN1, dt=2e-4):      # 1本の球の1次元の運動。案内棒は前にいて、球を止める側にだけ力を出せる
    x, v, t = 0.0, V1, 0.0; L = V1 * 1.0; hit = []; k = 1; lag = 0; F = elev / STROKE; on = 0; T = 0; late = []
    x0 = L - 0.0
    while k < n:
        a = 5 / 7 * G * (sl - crr); s = x - k * L
        if 0 <= s < STROKE: a -= F / (1.4 * M)
        v = max(v + a * dt, 0.0); x += v * dt; t += dt; xb = V1 * t
        if gov and x >= xb:
            x = xb
            if v > V1: v = V1 - e * (v - V1) if v - V1 > .02 else V1
        lag = max(lag, xb - x)
        if s < 0 <= x - k * L:
            hit.append(t - k); late.append(xb - x)
            if not T and abs(t - k) > .05: T = k
        if x > k * L + STROKE: k += 1
        if t > n * 1.6: return dict(stall=k, off50=T)
    return dict(err=max(abs(h) for h in hit), end=hit[-1], lag=lag, at=max(late), off50=T)
def check():
    out = {}
    print("旋律"); [print("  ", "ABCD"[i], " ".join(nm(m) for m in p)) for i, p in enumerate(PH)]
    out["dens"] = [[sum(1 for e in events(c) if e[2] == p) for p in range(6)] for c in range(4)]; print("周期ごとの音数（A,B,C,D,和声,低音）", out["dens"], [round(sum(d) / 32, 2) for d in out["dens"]])
    pairs = bad = par = uni = 0; strong = 0
    for c in range(4):
        ev = events(c); 
        for t in sorted({e[0] for e in ev}):
            ms = [e[4] for e in ev if e[0] == t]
            for i in range(len(ms)):
                for j in range(i):
                    pairs += 1; d = abs(ms[i] - ms[j]) % 12
                    if d in (1, 2, 10, 11, 6): bad += 1; strong += (t % 4 in (0, 2))
    for p in range(4):
        for q in range(p):
            for k in range(1, 32):
                d0, d1 = (PH[p][k - 1] - PH[q][k - 1]) % 12, (PH[p][k] - PH[q][k]) % 12
                if d0 == d1 and d1 in (0, 7) and PH[p][k] != PH[p][k - 1]: par += 1
    out.update(pairs=pairs, bad=bad, strong=strong, par=par); print("同時に鳴る組", pairs, "不協和", bad, "うち強拍", strong, "並行5度8度", par)
    print("球", round(M * 1000, 1), "g 速さ", round(V1, 4), round(V3_, 4), "勾配", round(math.degrees(math.asin(SIN1)), 2), round(math.degrees(math.asin(SIN3)), 2), "加速", round(aF(SIN1), 4), "助走", round(RAMP, 2), "s", round(V1 * RAMP / 2, 3), "m")
    Ed = M * G * (SIN1 - CRR) * V1; print("1拍に重力から入る仕事", round(Ed * 1e3, 2), "mJ（和声の塔", round(M * G * (SIN3 - CRR) * V3_ * 1e3, 2), "） 運動エネルギー", round(.7 * M * V1 ** 2 * 1e3, 2), "mJ レバー", ELEV * 1e3)
    out["free"] = {k: sim(*a, gov=False) for k, a in dict(抵抗プラス10=(CRR * 1.1, Ed), レバープラス1=(CRR, Ed * 1.01)).items()}
    random.seed(1); R = [sim(random.uniform(.0005, .004), ELEV * random.uniform(.6, 1.6)) for _ in range(60)]; out["gov"] = dict(n=len(R), stall=sum("stall" in r for r in R), err=max(r.get("err", 9) for r in R), lag=max(r.get("lag", 9) for r in R)); print("調速なし", out["free"]); print("案内棒あり60回", out["gov"])
    lim = [e for e in np.arange(.5, 8, .25) if (lambda r: "stall" in r or r["err"] > .002)(sim(CRR, e * 1e-3))]; out["elim"] = float(lim[0]) if lim else None; print("レバーの仕事の上限", out["elim"], "mJ")
    r3 = [];
    wait = TMAIN - (128 + RET + LIFT + FEED + RAMP + LEAD); print("球の1周", TMAIN, "上昇", round(LIFT, 1), "待ち", round(wait, 1)); out["wait"] = wait; out["lift"] = LIFT
    # 同期：接触の角度から出した時刻と、譜面の時刻
    err = 0; n = 0
    for c in range(4):
        for t, r, p, k, m in events(c):
            if p < 4:
                j = [j for j in range(NMAIN) if abs(((t - BAR * j) % TMAIN) - (p * 32 + k)) < 1e-6]; assert len(j) == 1; u = ball_u(j[0], t - LAT); d = abs(u - (p * 32 + k - LAT)); err = max(err, min(d, TMAIN - d)); n += 1
    out["sync"] = (n, err); print("接触と譜面の照合", n, "件 最大差", err)
    st = lambda t: (sorted(round((t - BAR * j) % TMAIN, 6) for j in range(NMAIN)), sorted(round((t - BAR * j) % THARM, 6) for j in range(NHARM)), round(t / 8 % 1, 9), round(t / 32 % 1, 9), round(t / 128 % 1, 9), round(t * VCH / BUCK % 1, 9)); out["loop"] = all(st(t) == st(t + LOOP) for t in (0, 3.3, 77.7, 100.1)); out["loop32"] = st(5.5)[:4] == st(37.5)[:4]; print("128秒後に同じ状態", out["loop"])
    print("板の長さ mm", {nm(m): round(barlen(m, H12) * 1000) for m in sorted({x for p in PH[:2] for x in p})}, {nm(m): round(barlen(m, H34) * 1000) for m in sorted({x for p in PH[2:] for x in p})}, {nm(m): round(barlen(m, .006) * 1000) for m in sorted(set(BASS))})
    # 干渉
    o = {}; o["球と上の段のレール"] = PITCH * math.cos(math.asin(SIN1)) - 2 * RB - .004 - .003; o["同じ段の球どうし（4周はなれる）"] = 4 * PITCH - 2 * RB; o["打点の間隔と板の長さ"] = TAU / 8 * .370 - max(max(barlen(m, H12) for p in PH[:2] for m in p), max(barlen(m, H34) for p in PH[2:] for m in p)); o["2つの塔（高さで分かれる）"] = 0.0; o["待ちの球は1個まで"] = 32 - wait; out["gap"] = o; print({k: round(v, 4) for k, v in o.items()})
    P = sum(M * G * (YTOP - YBOT) / BAR for _ in (0,)) + M * G * (.58 - .10) / BAR; out["power"] = P; print("球を上げる仕事率 mW", round(P * 1e3, 1)); return out
if __name__ == "__main__":
    if sys.argv[1] == "check": o = check(); json.dump(o, open("output/percanon/check.json", "w"), ensure_ascii=False, default=float)
    else:
        with open(sys.argv[2], "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow("発音時刻(秒) 周期 和音 役割 楽節 打点 音名 周波数(Hz) 接触時刻(秒) 接触する物 球番号 案内棒の角度(度) 塔".split())
            for c in range(4):
                for t, r, p, k, m in events(c):
                    j = "" if p > 3 else [j for j in range(NMAIN) if abs(((t - BAR * j) % TMAIN) - (p * 32 + k)) < 1e-6][0] + 1; w.writerow([t, c + 1, CH[int(t % 32 // 4)][0], r, "ABCD"[p] if p < 4 else "", p * 32 + k + 1 if p < 4 else k + 1, nm(m), round(440 * 2 ** ((m - 69) / 12), 2), round(t - (LAT if p < 5 else .035), 3), "球とレバー" if p < 5 else "カムの段差", j, round(((t - LAT) * 45) % 360, 2) if p < 5 else round(((t - .035) * 11.25) % 360, 2), "塔1" if p < 2 else "塔2" if p < 4 else "塔3" if p == 4 else "低音カム"])
