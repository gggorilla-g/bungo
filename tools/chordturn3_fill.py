# 回転コピー版の穴の位置。輪 j（内側から0〜9）の玉は18秒で 12+j 回はねる。M 方向にコピー。台は18秒で Q/M 周
import math, numpy as np
CYC, M, Q, NB = 18.0, 5, 11, 10; R0, R1, RH = 175.0, 484.0, 16.5
R = [R0 + (R1 - R0) / 9 * j for j in range(NB)]
TR = .8                                                                  # 台は最初の着地で回りだし、TR 秒で一定の速さになる
def spot(j, k): a = -2 * math.pi * Q / M * (k / (12 + j) - 1 + (TR / 2 / CYC if k == 0 else 0)); return R[j] * np.array([math.cos(a), math.sin(a)])
RM = [np.array([[math.cos(2*math.pi*m/M), -math.sin(2*math.pi*m/M)], [math.sin(2*math.pi*m/M), math.cos(2*math.pi*m/M)]]) for m in range(M)]
def dist(p, q): return min(float(np.hypot(*(p - A @ q))) for A in RM)
def solve(targets=(2.6, 5.0, 7.0, 8.8, 10.3, 11.6, 12.8, 13.8, 14.7, 15.5)):
    L = [(j, k, spot(j, k)) for j in range(NB) for k in range(0, 12 + j + 1)]
    fin = [(j, 12 + j, spot(j, 12 + j)) for j in range(NB)]
    def clean(h): return all((j, k) == h[:2] or dist(p, h[2]) > RH + 1 for j, k, p in L)   # ほかの着地がこの穴にかからない
    assert all(clean(h) for h in fin), "最後の穴に途中で入ってしまう"
    C = [h for h in L if 0 < h[1] < 12 + h[0] and clean(h) and all(dist(h[2], f[2]) > 2 * RH + 2 for f in fin)]
    best = None
    for seed in range(4000):                                                # 輪ごとに1回ずつ、目標の時刻に近い着地を選ぶ
        rng = np.random.default_rng(seed); perm = rng.permutation(NB); sel = []; cost = 0
        for tt, j in zip(targets, perm):
            c = [h for h in C if h[0] == j and all(dist(h[2], s[2]) > 2 * RH + 2 for s in sel)]
            if not c: cost = 99; break
            h = min(c, key=lambda h: abs(h[1] * CYC / (12 + j) - tt)); cost += abs(h[1] * CYC / (12 + j) - tt) ** 2; sel.append(h)
        if best is None or cost < best[0]: best = (cost, sel)
    return best[0], best[1], fin
if __name__ == "__main__":
    c, s, f = solve(); print(round(c, 3), sorted((round(k * CYC / (12 + j), 2), j) for j, k, _ in s))
