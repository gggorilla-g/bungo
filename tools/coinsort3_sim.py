# coinsort3_sim.py — コインソーター（じゃらじゃら版）の物理。pymunk の2次元の円盤どうしの衝突。結果を build_coinsort/sim3.npz に書く
#   板を上から見た図：上のため場にコインがじゃらじゃら落ちる → 仕切りの下を1段でくぐる → 折り返して斜めの道をすべる
#   道の床には、小さい順にすき間（スロット）があいている。コインは、自分の直径より広いすき間の上に中心が来たら、下のレーンへ落ちる（板の面の外への動き）
#   12/16 の試行：壁の口をこえさせる形（口のふちに乗って沈む）は、円盤が口にはまって安定してしまい、列が止まる。参考の機械と同じ「床のすき間」に変えた
import math, sys, numpy as np, pymunk
D = [64, 80, 96, 114]; GAP = [d + 10 for d in D]; TIPX = 720
SLOTS = [(790, 0), (690, 0), (585, 1), (470, 1), (345, 2), (195, 3)]   # すき間（中心x, 大きさの番号）。小と中は2つずつ（上に乗ってこえたコインを、2つめで受ける）
LANE = [740, 527, 345, 195]; NK = 4
PER_K = int(sys.argv[2]) if len(sys.argv) > 2 else 20; SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 1
GR, DAMP, FPSS, SUB = 3000.0, float(sys.argv[3]) if len(sys.argv) > 3 else .22, 60, 12
SHAKE, SHF = float(sys.argv[4]) if len(sys.argv) > 4 else 1500.0, 7.0
SCRX = 730
RATE = float(sys.argv[5]) if len(sys.argv) > 5 else .13
A0, A1 = (70, 500), (TIPX, 500 + (TIPX - 70) * (237 / 818)); TB = (240) / 900.0
def by(x): return 860 + (1010 - x) * TB                                  # 仕分けの道の下の壁（左へ下がる）
def cy(x): return by(x) - (D[-1] + 12) / math.cos(math.atan(TB))   # 天井は段なしの直線（段のぶん、先へ行くほど少し広くなる。そこまで来るのは大きいコインだけ）
def build():
    sp = pymunk.Space(); sp.iterations = 30; sp.gravity = (0, GR); sp.damping = DAMP; st = sp.static_body; segs = []
    def seg(a, b, r=1.5): s = pymunk.Segment(st, a, b, r); s.friction = 0.0; s.elasticity = .05; sp.add(s); segs.append((a, b))
    seg((70, -400), (70, 1200)); seg((1010, -400), (1010, by(1010))); seg((70, -400), (1010, -400)); seg(A0, A1); pass    # 左右の壁、ため場の床、仕切り
    q1 = math.pi / 2 + math.atan(TB); cxa, cya = 1010 - 130, 0.0; cya = by(cxa + 130 * math.cos(q1)) - 130 * math.sin(q1)   # 右下の角を丸くする。終わりは下の壁と同じ向き（飛び出さない）
    ARC = [(cxa + 130 * math.cos(q), cya + 130 * math.sin(q)) for q in np.linspace(0, q1, 12)]
    for a_, b_ in zip(ARC[:-1], ARC[1:]): seg(a_, b_)
    seg((1010, by(1010)), (70, by(70)))
    return sp, segs
def run(seed=SEED, verbose=True):
    rng = np.random.default_rng(seed); sp, segs = build(); order = []
    for b in range(PER_K): o = list(range(NK)); rng.shuffle(o); order += o
    NC = len(order); spawn_t = np.sort(rng.uniform(0, NC * RATE, NC)); bodies = {}; frames = []; hits = []; enter = [None] * NC; nxt = 0; t = 0.0; f = 0
    def on_hit(arb, space, data):
        if arb.is_first_contact and arb.total_impulse.length > 60:
            a, b = arb.shapes; ka = getattr(a, "kind", -1); kb = getattr(b, "kind", -1); p = arb.contact_point_set.points[0].point_a
            hits.append((t, max(ka, kb) if min(ka, kb) < 0 else min(ka, kb), float(arb.total_impulse.length), float(p.x), int(min(ka, kb) >= 0)))
    sp.on_collision(post_solve=on_hit) if hasattr(sp, "on_collision") else None
    if not hasattr(sp, "on_collision"): h = sp.add_default_collision_handler(); h.post_solve = lambda arb, space, data: on_hit(arb, space, data)
    stall = 0
    while f < FPSS * 40:
        while nxt < NC and spawn_t[nxt] <= t:
            k = order[nxt]; R = D[k] / 2; m = (R / 40) ** 2; b = pymunk.Body(m, pymunk.moment_for_circle(m, 0, R)); b.position = (float(rng.uniform(120, 640)), 330.0 - R); b.velocity = (float(rng.uniform(-60, 60)), 500.0)
            c = pymunk.Circle(b, R); c.friction = 0.0; c.elasticity = .1; c.kind = k; sp.add(b, c); bodies[nxt] = (b, c); nxt += 1
        for _ in range(SUB): sp.gravity = (SHAKE * math.sin(2 * math.pi * SHF * t), GR); sp.step(1 / FPSS / SUB); t += 1 / FPSS / SUB   # 板を左右に小きざみにゆする（つまり防止。本物の機械もゆれる）
        fr = np.full((NC, 2), np.nan, np.float32)
        for i, (b, c) in list(bodies.items()):
            x, y = b.position; fr[i] = (x, y); k = c.kind
            j = [kk for (sx, kk) in SLOTS if abs(x - sx) < GAP[kk] / 2 - 6 and D[k] < GAP[kk] and y > by(x) - 190]   # すき間は道の幅いっぱいにあいた板の穴。道のどこにいても、穴の上に来たら落ちる
            if j: enter[i] = (t, j[0], float(x), float(y), float(b.velocity.y)); sp.remove(b, c); del bodies[i]
        frames.append(fr); f += 1
        if nxt == NC and not bodies: break
        if nxt == NC and f % 60 == 0:
            mv = max((b.velocity.length for b, c in bodies.values()), default=0)
            stall = stall + 1 if mv < 15 else 0
            if stall >= 2: break
    bad = sum(1 for i, e in enumerate(enter) if e is None or e[1] != order[i])
    if verbose: print("seed", seed, "コイン", NC, "終わり", round(t, 2), "まちがい・残り", bad, "衝突", len(hits))
    return dict(order=np.array(order), frames=np.array(frames), enter=np.array([e if e else (np.nan, -1, 0, 0, 0) for e in enter], np.float32), hits=np.array(hits, np.float32).reshape(-1, 5), spawn=spawn_t, bad=bad, tend=t, segs=np.array(segs, np.float32), slots=np.array(SLOTS), lane=np.array(LANE), D=np.array(D), GAP=np.array(GAP))
if __name__ == "__main__":
    r = run(); np.savez_compressed("build_coinsort/sim3.npz", **r)
