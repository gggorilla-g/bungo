# 回転コピー版の穴の位置。輪 j（内側から0〜9）の玉は18秒で 12+j 回はねる。M 方向にコピー。台は18秒で Q/M 周
import math, numpy as np
CYC, M, Q, NB = 18.0, 5, 11, 10; R0, R1, RH = 175.0, 484.0, 16.5
R = [R0 + (R1 - R0) / 9 * j for j in range(NB)]
TR = .8                                                                  # 台は最初の着地で回りだし、TR 秒で一定の速さになる
def spot(j, k): a = -2 * math.pi * Q / M * (k / (12 + j) - 1 + (TR / 2 / CYC if k == 0 else 0)); return R[j] * np.array([math.cos(a), math.sin(a)])
RM = [np.array([[math.cos(2*math.pi*m/M), -math.sin(2*math.pi*m/M)], [math.sin(2*math.pi*m/M), math.cos(2*math.pi*m/M)]]) for m in range(M)]
def dist(p, q): return min(float(np.hypot(*(p - A @ q))) for A in RM)
def solve4(rings=(1, 3, 5, 7), targets=(3.6, 7.6, 11.2, 14.2)):
    """補充なし版：rings の輪は途中で1回だけ入って終わり、残りの輪は18秒で同時に入る"""
    import itertools
    fin = [(j, 12 + j, spot(j, 12 + j)) for j in range(NB) if j not in rings]; best = None
    def alive(h): return [(j, k, spot(j, k)) for j in range(NB) for k in range(12 + j + 1)]
    L = alive(None)
    for perm in itertools.permutations(rings):
        opts = []
        for tt, j in zip(targets, perm):
            o = []
            for k in range(2, 12 + j):
                p = spot(j, k)
                if any(dist(p, f[2]) <= 2 * RH + 2 for f in fin): continue
                if any(dist(q, p) <= RH + 1 for (jj, kk, q) in L if (jj, kk) != (j, k) and not (jj == j and kk > k)): continue
                o.append((abs(k * CYC / (12 + j) - tt), j, k, p))
            opts.append(sorted(o, key=lambda x: x[0])[:4])
        for c in itertools.product(*opts):
            if any(dist(a[3], b[3]) <= 2 * RH + 2 for a, b in itertools.combinations(c, 2)): continue
            cost = sum(x[0] ** 2 for x in c)
            if best is None or cost < best[0]: best = (cost, [(x[1], x[2], x[3]) for x in c])
    for f in fin: assert all(dist(q, f[2]) > RH + 1 for (jj, kk, q) in L if (jj, kk) != f[:2] and not any(jj == h[0] and kk > h[1] for h in best[1]))
    return best[0], best[1], fin
if __name__ == "__main__":
    c, s, f = solve4(); print(round(c, 3), sorted((round(k * CYC / (12 + j), 2), j) for j, k, _ in s))
