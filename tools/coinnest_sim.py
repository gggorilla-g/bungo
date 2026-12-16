# coinnest_sim.py — コインの仕分け「アリの巣のような分かれ方」の物理（持ち主 12/16「アリの巣みたいな別れ方したい」→ 案に「ほい」）
#   1本の入口 → 分かれ道1（小さい2種類は下へ、大きい2種類は先へ）→ 分かれ道2・3 でさらに2つずつ → 4つの部屋に、じゃらっとたまる
#   分かれ道は「くし」（等間かくの細い棒の列）。棒の間より小さいコインだけが間を通って下へ落ちる
#   pymunk の2次元の円盤。まさつなし。大きいコインは、くしの棒の上を通る（棒の頭の高さに、大きいコインだけが当たる線を置く。
#     これがないと、円盤が棒と棒の間に沈んで安定し、列が止まる。12/16 の coinsort3 の試行で確認）
#   最後に部屋の底をぬいて、全部を落とす。結果を build_coinsort/nest.npz に書く
import math, sys, numpy as np, pymunk
D = [34, 46, 60, 76]; NK = 4
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 1; PER_K = int(sys.argv[2]) if len(sys.argv) > 2 else 20; RATE = float(sys.argv[3]) if len(sys.argv) > 3 else .09
GR, DAMP, FPSS, SUB, PR = 3000.0, .3, 60, 12, 4.0
def yA(x): return 560 + (x - 70) * .25
def yB(x): return 800 + (790 - x) * .25
def yC(x): return 980 + (1010 - x) * .25
COMB = [dict(xs=[278 + 61 * i for i in range(8)], y=yA, over=(2, 3)), dict(xs=[372 - 48 * i for i in range(4)], y=yB, over=(1,)), dict(xs=[994 - 76 * i for i in range(5)], y=yC, over=(3,))]
SOLID = [((70, yA(70)), (278, yA(278))), ((705, yA(705)), (790, yA(790))), ((790, yA(790)), (790, yB(790))), ((790, yB(790)), (372, yB(372))), ((228, yB(228)), (190, yB(190))),
         ((1010, yC(1010)), (994, yC(994))), ((690, yC(690)), (660, yC(660))), ((202, 1010), (202, 1540)), ((392, yB(392)), (392, 1540)), ((672, 1130), (672, 1540)),
         ((70, -400), (70, 1540)), ((1010, -400), (1010, 1540)), ((70, -400), (1010, -400))]
ROOM = [(202, 392), (70, 202), (672, 1010), (392, 672)]                     # 大きさ k の部屋の x の範囲
FLOORY = 1540
def run(seed=SEED, verbose=True, t_open_after=1.2):
    rng = np.random.default_rng(seed); sp = pymunk.Space(); sp.iterations = 30; sp.gravity = (0, GR); sp.damping = DAMP; st = sp.static_body; ALL = 0b11111
    def seg(a, b, mask=ALL, r=1.5):
        s = pymunk.Segment(st, a, b, r); s.friction = 0; s.elasticity = .05; s.filter = pymunk.ShapeFilter(categories=16, mask=mask); s.kind = -1; sp.add(s); return s
    for a, b in SOLID: seg(a, b)
    for c in COMB:
        for x in c["xs"]:
            p = pymunk.Circle(st, PR, (x, c["y"](x))); p.friction = 0; p.elasticity = .05; p.filter = pymunk.ShapeFilter(categories=16, mask=ALL); p.kind = -2; sp.add(p)
        m = sum(1 << k for k in c["over"]); x0, x1 = c["xs"][0], c["xs"][-1]; seg((x0, c["y"](x0) - PR), (x1, c["y"](x1) - PR), mask=m, r=.5)
    floor = seg((70, FLOORY), (1010, FLOORY))
    order = []
    for b in range(PER_K): o = list(range(NK)); rng.shuffle(o); order += o
    NC = len(order); spawn_t = np.sort(rng.uniform(0, NC * RATE, NC)); bodies = {}; frames = []; hits = []; nxt = 0; t = 0.0; f = 0; t_settle = None; t_open = None
    def on_hit(arb, space, data):
        if arb.is_first_contact and arb.total_impulse.length > 60:
            a, b = arb.shapes; ka, kb = a.kind, b.kind; p = arb.contact_point_set.points[0].point_a
            hits.append((t, max(ka, kb) if min(ka, kb) < 0 else min(ka, kb), float(arb.total_impulse.length), float(p.x), int(min(ka, kb) >= 0)))
    sp.on_collision(post_solve=on_hit)
    while f < FPSS * 60:
        while nxt < NC and spawn_t[nxt] <= t:
            k = order[nxt]; R = D[k] / 2; m = (R / 30) ** 2; b = pymunk.Body(m, pymunk.moment_for_circle(m, 0, R)); b.position = (float(rng.uniform(100, 240)), 330.0 - R); b.velocity = (float(rng.uniform(-60, 60)), 500.0)
            c = pymunk.Circle(b, R); c.friction = 0; c.elasticity = .1; c.kind = k; c.filter = pymunk.ShapeFilter(categories=1 << k, mask=ALL); sp.add(b, c); bodies[nxt] = (b, c); nxt += 1
        for _ in range(SUB): sp.step(1 / FPSS / SUB); t += 1 / FPSS / SUB
        fr = np.full((NC, 2), np.nan, np.float32)
        for i, (b, c) in list(bodies.items()):
            fr[i] = b.position
            if b.position.y > 2100: sp.remove(b, c); del bodies[i]
        frames.append(fr); f += 1
        if nxt == NC and t_settle is None and f % 15 == 0:
            if max(b.velocity.length for b, c in bodies.values()) < 25 or t > NC * RATE + 14: t_settle = t; settle_fr = fr.copy()
        if t_settle is not None and t_open is None and t >= t_settle + t_open_after: t_open = t; sp.remove(floor)
        if t_open is not None and not bodies: break
    bad = sum(1 for i in range(NC) if not (ROOM[order[i]][0] < settle_fr[i, 0] < ROOM[order[i]][1] and settle_fr[i, 1] > 1000)) if t_settle else NC
    if verbose: print("seed", seed, "コイン", NC, "おさまる", None if t_settle is None else round(t_settle, 2), "まちがい", bad, "長さ", round(t, 2), "当たり", len(hits))
    return dict(order=np.array(order), frames=np.array(frames), hits=np.array(hits, np.float32).reshape(-1, 5), bad=bad, t_settle=t_settle or 0, t_open=t_open or 0, D=np.array(D))
if __name__ == "__main__":
    r = run(); np.savez_compressed("build_coinsort/nest.npz", **r)
