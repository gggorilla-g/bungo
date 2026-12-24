# oneshaft_phys.py — 1つの動力源（12/24 持ち主の指示書 docs/long/douryoku_shijisho.md）。y が上、z が手前。1単位＝2.5m の大きな装置
#   外から一定の速さで回る軸が1本 → 軸0（30秒に12回転）→ 傘歯車 3:4 → 軸1（9回転）→ 傘歯車 8:9 → 軸2（8回転）。3本は正三角形
#   各軸に、72度ずつずれた偏心円板が13枚 → 枠（スコッチヨーク）が横木を本当に上下させる（正確な正弦）
#   3方向の横木を、格子の点ごとに三つ叉がつなぐ：玉の高さ＝3つの高さの平均（てこの足し算）→ 127個の玉の波
#   3つの波の向きの和が 0 なので、模様は3つの位相の和 Φ だけで決まる：0 で六角形の山、180度で蜂の巣、90度で三角。Φ は 12+9+8=29 回転ぶん進む
#   各軸の端の円板は振り子も動かす（振り子の自然な周期＝軸の周期＝時計と同じ共振）。軸2の端の小歯車が和音の輪を 8:1 で回す
import math
import numpy as np
G = 9.8 / 2.5; TT = 30.0; NR = [12, 9, 8]; ZT = [(18, 24), (24, 27)]; A_ = .16; RW = A_ * math.sqrt(3) / 2; MH_ = 6; EC = .170; QP = 2 * math.pi / 5; RB = 1.12; YS_ = 1.05; YB = [1.52, 1.89, 2.26]; YT_ = 2.62; YL = 2.94
rot = lambda v, a: np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])
KD = [rot((1, 0), -2 * math.pi / 3 * d) for d in range(3)]; ND = [rot((0, 1), -2 * math.pi / 3 * d) for d in range(3)]   # 波の向き、軸の位置の向き（x,z）
v3 = lambda p, y: np.array([p[0], y, p[1]])
PTS = [(u, v, A_ * np.array([v * math.sqrt(3) / 2, u + v / 2])) for u in range(-MH_, MH_ + 1) for v in range(-MH_, MH_ + 1) if abs(u + v) <= MH_]
ROW = [[int(round(p @ KD[d] / RW)) for _, _, p in PTS] for d in range(3)]
CL = RB * math.sqrt(3)                                                   # 軸の中心から角まで
sh = lambda d, s: KD[d] * s + ND[d] * RB                                   # 軸 d の上の点
# 傘歯車：角を頂点とする円すいどうし。軸の間の角 60度、半頂角の正弦の比＝歯数の比
def cone(z1, z2, S=math.pi / 3): d1 = math.atan2(math.sin(S), z2 / z1 + math.cos(S)); return d1, S - d1
def corner(d):   # 軸 d の + 側の角で軸 d+1 とつながるか
    a, b = sh(d, CL), sh(d + 1, -CL); return a, b
SG = [1, 1, 1]
def theta(d, t): return SG[d] * 2 * math.pi * NR[d] * t / TT           # 軸 d の角（KD 向きの右ねじ）
hgt = lambda d, i, t: EC * math.sin(theta(d, t) + QP * i * 1.0)
def field(t): h = np.array([[hgt(d, i, t) for i in range(-MH_, MH_ + 1)] for d in range(3)]); return sum(h[d][np.array(ROW[d]) + MH_] for d in range(3)) / 3
LP = [G * (TT / n / (2 * math.pi)) ** 2 for n in NR]; YPV = 1.60; HP = YPV - YS_       # 振り子：支点は軸の上 HP
if __name__ == "__main__":
    print("玉", len(PTS), "横木", [len(set(r)) for r in ROW], "向きの和", np.round(sum(KD), 12)); print("角の一致", [np.round(np.linalg.norm(corner(d)[0] - corner(d)[1]), 9) for d in range(2)])
    for d, (z1, z2) in enumerate(ZT): d1, d2 = cone(z1, z2); e1, e2 = -KD[d], KD[d + 1]; print("歯車", z1, z2, "回転比", NR[d] * z1 / z2, "=", NR[d + 1], "軸の間の角°", round(math.degrees(math.acos(e1 @ e2)), 3), "半頂角°", round(math.degrees(d1), 1), round(math.degrees(d2), 1))
    print("振り子の長さ", np.round(LP, 3), "おもりの高さ", np.round(YPV - np.array(LP), 2)); ts = np.linspace(0, 30, 3001); H = np.array([field(t) for t in ts]); print("玉の上下の幅（最大）", round(H.max() - H.min(), 3), "30秒で戻るずれ", np.abs(H[0] - H[-1]).max()); print("途中で同じ形に戻る瞬間（0.5%以内）", [round(float(t), 2) for t, h in zip(ts[50:-50], H[50:-50]) if np.abs(h - H[0]).max() < .005 * .23][:5])
