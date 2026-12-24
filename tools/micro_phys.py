# micro_phys.py — 「視点と次元」：KINETIC CANON の発展版の計算（12/24 持ち主の指示）。1つの装置（段）の中の座標。y が上、z が手前
#   段の中のつながり：
#     A 8つの玉の円運動（30秒に 4〜11 回転。軸は縦）… 横から見ると、それぞれ周期のちがう振り子
#     → 一番上の赤い玉（4回転）の動きの履歴がそのまま形になったらせんのレール（横から見ると正弦波。玉と一緒に回る）
#     → レールが玉を持ち上げる → 放された玉が坂を転がって振り子を押す（4つ。30秒に 12・16・20・24 往復＝3:4:5:6）
#     → 振り子の腕の先が、まわりの輪に刻まれた波の溝（山の数 3・4・5・6）をたどって輪を回す。12/3=16/4=20/5=24/6=4 回転で、4本とも同じ1つの回転
#     → 輪をふくむ装置全体が、1つ上の段の赤い玉（同じ 4 回転）。輪の回転＝赤い玉の公転（月と同じで1周に1回転）
#   段の大きさの比は S。30秒でちょうど1段ぶん視点が離れて、最初に戻る
import math
import numpy as np
from kinetic_phys import G, plen, sm
TT, T4 = 30.0, 7.5; W4 = 2 * math.pi / T4; RO = .30; NS = [4, 5, 6, 7, 8, 9, 10, 11]; YS = [-.45 - .12 * i for i in range(8)]; RBL, RC = .042, .060
CEN = np.array([0, .10, 0]); RS = 2.0; S = RC / RS                      # 赤い玉の半径 .06 の中に、半径 2.0 の装置が入る
Y0, PIT = -.375, .60; VV = PIT / T4; YTOP = 1.30; r = .036; RR_ = .011    # らせん：1回転で .60 上がる
RHO, YP, AL, AA, RD = .95, 1.30, .34, .50, 1.45; KS = [3, 4, 5, 6]; TJ = [0.0, 3.75, 4.5, 6.25]; LS = [plen(T4 / k, AL) for k in KS]; rb = .050
XH = rb + r                                                             # 当たるときの玉とおもりの中心の間
def rail(j, x):   # 坂（玉の中心）。x＝最下点から内側への距離。おもりの通り道にそって、その先はまっすぐ
    L = LS[j]; xm = L * math.sin(AL) + .09; f = lambda q: L - math.sqrt(L * L - q * q); return YP - L - .012 + (f(x) if x <= xm else f(xm) + (x - xm) * xm / math.sqrt(L * L - xm * xm))
X0 = RHO - (RO + .02); N_ = 400
def roll(xs, ys):   # すべらず転がる球：速さは落ちた高さで決まる（v^2 = 10/7 g h）
    h = np.maximum(ys[0] - ys, 0); v = np.sqrt(10 / 7 * G * h + 1e-9) ; ds = np.hypot(np.diff(xs), np.diff(ys)); vm = (v[1:] + v[:-1]) / 2; return np.concatenate([[0], np.cumsum(ds / np.maximum(vm, 1e-6))]), v
RUN = []
for j in range(4):
    x = np.linspace(X0, XH, N_); y = np.array([rail(j, q) for q in x]); t, v = roll(x, y); yrel = y[0]; trel = TJ[j] - t[-1]; ride = (yrel - r - RR_ - Y0) / VV; tpick = trel - ride; phi = (W4 * tpick) % (2 * math.pi)
    # 戻り：当たって止まった玉が落ちて、下の坂で内側へ
    yb = y[-1] - .055; ye = Y0 + r + RR_; xr = np.linspace(XH, X0, N_); yr = np.interp(xr, [XH, X0], [yb, ye]) ; tr, vr = roll(xr, yr); fall = math.sqrt(2 * .055 / G); back = fall + tr[-1]; m = math.ceil((ride + t[-1] + back + .25) / T4)
    RUN.append(dict(x=x, y=y, t=t, v=v[-1], yrel=yrel, trel=trel, ride=ride, tpick=tpick, phi=phi, xr=xr, yr=yr, tr=tr, fall=fall, m=m, dur=t[-1], wait=m * T4 - ride - t[-1] - back))
alpha = lambda j, t: AL * math.sin(2 * math.pi * KS[j] * (t - TJ[j]) / T4)
def runner(j, t):   # 玉（j 番の振り子の列）。pick からの時刻で、(半径, 高さ)
    q = RUN[j]; u = (t - q["tpick"]) % (q["m"] * T4)
    if u < q["ride"]: k = sm((u - q["ride"] + .25) / .25); return RO + .02 * k, Y0 + VV * u + r + RR_
    u -= q["ride"]
    if u < q["dur"]: return RHO - np.interp(u, q["t"], q["x"]), np.interp(u, q["t"], q["y"])
    u -= q["dur"]
    if u < q["fall"]: return RHO - XH, q["y"][-1] - .5 * G * u * u
    u -= q["fall"]
    if u < q["tr"][-1]: return RHO - np.interp(u, q["tr"], q["xr"]), np.interp(u, q["tr"], q["yr"])
    u -= q["tr"][-1]; return RHO - X0 - .02 * sm(u / .2), q["yr"][-1]
groove = lambda j, u: YP + AA * math.sin(alpha(j, (RUN[j]["phi"] - u) / W4))   # 輪に固定した角 u での溝の高さ
if __name__ == "__main__":
    print("段の比", round(1 / S, 2), "倍  振り子の長さ", [round(L, 3) for L in LS], "周期", [T4 / k for k in KS])
    for j, q in enumerate(RUN): print(KS[j], "方位°", round(math.degrees(q["phi"]), 1), "持ち上げ", round(Y0, 2), "→", round(q["yrel"], 2), f"{q['ride']:.2f}s", "坂", round(q["dur"], 2), "s 玉の速さ", round(q["v"], 2), "おもりの速さ", round(AL * 2 * math.pi * KS[j] / T4 * LS[j], 2), "玉の数", q["m"], "待ち", round(q["wait"], 2), "おもりの内側の端", round(RHO - LS[j] * math.sin(AL) - rb, 2))
    e = max(abs(groove(j, 0) - groove(j, 2 * math.pi)) for j in range(4)); print("溝が1周で閉じるずれ", e); print("溝と腕の先のずれ", max(abs(groove(j, RUN[j]["phi"] - W4 * t) - (YP + AA * math.sin(alpha(j, t)))) for j in range(4) for t in np.linspace(0, 30, 400)))
    print("溝の角の半径", round(math.hypot(RD, YP + AA * math.sin(AL) - CEN[1]), 2), "≦", RS, "  30秒で元に戻る", [30 / (q["m"] * T4) for q in RUN], "（整数でない列は、同じ色の玉が入れかわる）")
