# itokiri_sim.py — 糸切りの勝ち抜き（tools/itokiri.py）の決まり。数だけで全部決める
#   輪のふちに8色の糸のとめ具。糸の先に玉。玉は輪の中をまっすぐ飛び、ふちと玉どうしで跳ね返る（速さは変わらない。重さは同じ）
#   ほかの玉のまん中が糸を横切ると、糸が1本切れる（糸は L 本より）。全部切れたら、その色は消える。消えるたびに輪が小さくなる
import math, os
import numpy as np
NB = 8; RB = 30.0; R0 = 415.0; FPS = 60; SUB = 4; EYE = np.eye(NB, dtype=bool)
P = dict(L=3, RMIN=230.0, V0=300.0, CUTK=.5, RSPD=55.0, POW=.8, TMAX=80.0)
def rtarget(n, P): return P["RMIN"] + (R0 - P["RMIN"]) * ((max(n, 2) - 2) / (NB - 2)) ** P["POW"]
ANG = -math.pi / 2 + 2 * math.pi * np.arange(NB) / NB
def start(seed, P):
    rng = np.random.default_rng(seed); rr = R0 - RB
    p = np.stack([rr * np.cos(ANG), rr * np.sin(ANG)], 1); da = rng.uniform(-.9, .9, NB); sp = P["V0"] * rng.uniform(.8, 1.2, NB)
    v = -np.stack([sp * np.cos(ANG + da), sp * np.sin(ANG + da)], 1); return p, v
def run(seed, P=P):
    """fr[(p, alive, R, lives)]（1コマごと）、ev[(t, 種類 0=ふち 2=玉どうし, i, j, 強さ)]、cuts[(t, 切られた, 切った, 残りの本数, 切れた点x, y)]"""
    p, v = start(seed, P); alive = np.ones(NB, bool); lives = np.full(NB, P["L"]); R = R0; dt = 1 / (FPS * SUB); t = 0.0; ev = []; cuts = []; fr = []
    inside = np.zeros((NB, NB), bool); nstep = int(P["TMAX"] * FPS * SUB); tend = None; u_a = np.stack([np.cos(ANG), np.sin(ANG)], 1)
    for s in range(nstep + 1):
        if s % SUB == 0: fr.append((p.copy(), alive.copy(), R, lives.copy(), v.copy()))
        if tend is not None and t > tend: break
        p = p + v * dt; t += dt; n = int(alive.sum()); Rt = rtarget(n, P); R = max(Rt, R - P["RSPD"] * dt) if R > Rt else Rt
        d = np.hypot(p[:, 0], p[:, 1]); idx = np.nonzero(alive)[0]
        for i in idx:
            if d[i] > R - RB:
                u = p[i] / d[i]; vr = float(v[i] @ u); p[i] = u * (R - RB)
                if vr > 0:
                    v[i] -= 2 * vr * u
                    if vr > 20: ev.append((t, 0, int(i), -1, vr))
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]; dp = p[j] - p[i]; dd = math.hypot(dp[0], dp[1])
                if dd < 2 * RB:
                    nn = dp / dd; rv = float((v[j] - v[i]) @ nn)
                    if rv < 0:
                        v[i] += rv * nn; v[j] -= rv * nn
                        if rv < -20: ev.append((t, 2, int(i), int(j), -rv))
                    ov = 2 * RB - dd; p[i] -= nn * ov / 2; p[j] += nn * ov / 2
        A = u_a * R; new = []; ab = p - A; L2 = (ab * ab).sum(1) + 1e-9
        rel = p[None, :, :] - A[:, None, :]; sm = (rel * ab[:, None, :]).sum(2) / L2[:, None]; q = A[:, None, :] + ab[:, None, :] * sm[..., None]
        perp = np.hypot(p[None, :, 0] - q[..., 0], p[None, :, 1] - q[..., 1]); on = (sm >= 0) & (sm <= 1) & alive[:, None] & alive[None, :] & ~EYE & (L2[:, None] > 1)
        hit = on & (perp < P["CUTK"] * RB); fresh = hit & ~inside; inside = (inside | hit) & on & (perp <= RB * 1.25)
        if fresh.any():
            for i, j in zip(*np.nonzero(fresh)): new.append((int(i), int(j), float(q[i, j, 0]), float(q[i, j, 1])))
        for i, j, qx, qy in new:
            if alive[i] and alive[j]:
                lives[i] -= 1; cuts.append((t, i, j, int(lives[i]), qx, qy))
                if lives[i] == 0: alive[i] = False
        if tend is None and alive.sum() == 1: tend = t + P.get("TAIL", .02)
    return dict(fr=fr, ev=ev, cuts=cuts, alive=alive, t=t)
def deaths(r): return [c[0] for c in r["cuts"] if c[3] == 0]
if __name__ == "__main__":
    import sys
    lo, hi = int(sys.argv[1]), int(sys.argv[2]); Q = dict(P)
    for kv in sys.argv[3:]: k, x = kv.split("="); Q[k] = float(x) if k != "L" else int(x)
    res = []
    for sd in range(lo, hi):
        r = run(sd, Q)
        if r["alive"].sum() != 1: continue
        res.append((sd, deaths(r), len(r["cuts"]), len(r["ev"])))
    print(Q); print("決着まで", len(res), "通り／", hi - lo); T_ = np.array([x[1][-1] for x in res]); print("決着の秒：中央 %.1f 10%% %.1f 90%% %.1f" % (np.median(T_), np.percentile(T_, 10), np.percentile(T_, 90)), "最初に消える：中央 %.1f" % np.median([x[1][0] for x in res]), "一騎打ちの長さ：中央 %.1f" % np.median([x[1][-1] - x[1][-2] for x in res]))
    for sd, ct, nc, ne in res[:10]: print(sd, [round(x, 1) for x in ct], "糸切り", nc, "当たり", ne)
