# kennobi_sim.py — 「当てるたび、剣がのびる」決闘の決まり（数だけ。絵は tools/kennobi.py）
#   木の輪の中に、剣が1本ずつ生えた玉が2つ。玉と剣は1つのかたまり（剛体）で、重力なし・まさつなし・はね返りは 1。
#   剣が相手の玉に当たるたび：相手の数字が 1 へり、当てた方の剣が GROW だけのびる。
#   剣は長さに比例して重い。のびた瞬間は、回る勢い（角運動量）をそのまま保つので、長い剣ほど回るのがおそくなる。
#   全体の運動エネルギーは一定に保つ（のびた分のへりと計算の誤差を、全部の速さを同じ割合でそろえて戻す。片方だけを助けない）。
#   乱数は、最初の向きだけ（SEED）。速さ・回る速さ・剣の長さは2つとも同じ。
#   python3 tools/kennobi_sim.py scan [数]   … 乱数をためして、逆転の回数・決着までの秒数・最後の差を見る
import math, sys
import numpy as np, pymunk

FPS = 60
P = dict(R0=320.0, RB=42.0, L0=170.0, GROW=12.0, HP=12, V0=240.0, W0=4.5, SUB=6, SW=5.0, DENS=.0042, COOL=.14, TMAX=52.0, TAIL=1.3)
BALL, SWORD, WALL = 1, 2, 3

def run(seed, prm=P, record=True):
    R0, RB, L0 = prm["R0"], prm["RB"], prm["L0"]; rs = np.random.default_rng(seed)
    sp = pymunk.Space(); sp.gravity = (0, 0); sp.iterations = 20
    st = sp.static_body; NW = 120
    for k in range(NW):
        a0, a1 = 2 * math.pi * k / NW, 2 * math.pi * (k + 1) / NW; s = pymunk.Segment(st, ((R0 + 8) * math.cos(a0), (R0 + 8) * math.sin(a0)), ((R0 + 8) * math.cos(a1), (R0 + 8) * math.sin(a1)), 8)
        s.elasticity = 1; s.friction = 0; s.collision_type = WALL; sp.add(s)
    bodies, swords, Ls = [], [None, None], [L0, L0]
    def make_sword(i):
        b = bodies[i]
        if swords[i] is not None: sp.remove(swords[i])
        s = pymunk.Segment(b, (RB * .5, 0), (Ls[i], 0), prm["SW"]); s.mass = prm["DENS"] * Ls[i]; s.elasticity = 1; s.friction = 0; s.collision_type = SWORD; s.owner = i; s.filter = pymunk.ShapeFilter(group=i + 1)
        sp.add(s); swords[i] = s
    for i in range(2):
        b = pymunk.Body(); b.position = ((-1, 1)[i] * R0 * .46, 0); c = pymunk.Circle(b, RB); c.mass = 1.0; c.elasticity = 1; c.friction = 0; c.collision_type = BALL; c.owner = i; c.filter = pymunk.ShapeFilter(group=i + 1)
        sp.add(b, c); bodies.append(b); make_sword(i)
        b.angle = (math.pi, 0)[i] + rs.uniform(-1.2, 1.2) + math.pi          # はじめ、剣は外向き（相手に向いていない）
        va = rs.uniform(0, 2 * math.pi); b.velocity = (prm["V0"] * math.cos(va), prm["V0"] * math.sin(va)); b.angular_velocity = prm["W0"] * (1, -1)[i]
    def ke(): return sum(.5 * b.mass * b.velocity.length_squared + .5 * b.moment * b.angular_velocity ** 2 for b in bodies)
    E0 = ke(); hp = [prm["HP"], prm["HP"]]; hits = []; ev = []; pend = []; last = [-9.0, -9.0]; T = [0.0]; dead = [None]
    def pt(arb):
        try: p = arb.contact_point_set.points[0].point_a; return (float(p.x), float(p.y))
        except Exception: return (0.0, 0.0)
    def own(arb, typ):
        for s in arb.shapes:
            if s.collision_type == typ: return s
    def on_hit(arb, space, data):
        sw, bl = own(arb, SWORD), own(arb, BALL); a, d = sw.owner, bl.owner
        if a == d or dead[0] is not None or T[0] - last[a] < prm["COOL"] or hp[d] <= 0: return
        last[a] = T[0]; pend.append((a, d, pt(arb)))
    def mk(kind):
        def f(arb, space, data):
            if arb.is_first_contact:
                ss = arb.shapes; o = [getattr(s, "owner", -1) for s in ss]; ev.append((T[0], kind, max(o), min(o), float(arb.total_impulse.length), pt(arb)))
        return f
    sp.on_collision(SWORD, BALL, begin=on_hit)
    sp.on_collision(SWORD, SWORD, post_solve=mk("clash")); sp.on_collision(BALL, BALL, post_solve=mk("bb")); sp.on_collision(BALL, WALL, post_solve=mk("bw")); sp.on_collision(SWORD, WALL, post_solve=mk("sw"))
    fr = []; dt = 1 / FPS / prm["SUB"]; nmax = int(prm["TMAX"] * FPS); tend = None; lead = []
    def snap(): return (np.array([[b.position.x, b.position.y] for b in bodies]), np.array([b.angle for b in bodies]), np.array(Ls), np.array(hp))
    for fi in range(nmax + 1):
        if record: fr.append(snap())
        if tend is not None and fi / FPS >= tend + prm["TAIL"]: break
        for _ in range(prm["SUB"]):
            sp.step(dt); T[0] += dt
            for a, d, q in pend:
                if hp[d] <= 0: continue
                hp[d] -= 1; hits.append((T[0], a, d, hp[d], q[0], q[1])); lead.append(hp[0] - hp[1])
                b = bodies[a]; am = b.moment * b.angular_velocity; Ls[a] += prm["GROW"]; make_sword(a); b.angular_velocity = am / b.moment
                if hp[d] <= 0 and dead[0] is None:
                    dead[0] = d; tend = T[0]; sp.remove(swords[d]); swords[d] = None; bodies[d].velocity = (0, 0); bodies[d].angular_velocity = 0   # 0 になった玉は、その場で止まって光が消える（当たりもなくなる）
                    for s in list(bodies[d].shapes): s.sensor = True
            pend.clear()
            if dead[0] is None:
                k = math.sqrt(E0 / max(ke(), 1e-9))
                for b in bodies: b.velocity = b.velocity * k; b.angular_velocity *= k
    sg = [np.sign(x) for x in lead if x != 0]; flips = sum(1 for i in range(1, len(sg)) if sg[i] != sg[i - 1])
    return dict(fr=fr, hits=hits, ev=ev, hp=hp, tend=tend, flips=flips, lead=lead, loser=dead[0], prm=prm)

def score(r):
    if r["tend"] is None: return -99
    h = r["hits"]; ts = np.array([x[0] for x in h]); gaps = np.diff(np.concatenate([[0], ts])); win = 1 - r["loser"]; left = r["hp"][win]
    s = 0.0; s -= abs(r["tend"] - 39) * .5; s += min(r["flips"], 4) * 1.5; s -= max(0, left - 2) * 1.2; s -= max(0, gaps.max() - 3.5) * 2; s -= max(0, ts[0] - 2.5) * 2
    mx = max(abs(x) for x in r["lead"]); s += min(mx, 6) * .5        # 途中で差がひらくほど、逆転が効く
    return s

if __name__ == "__main__":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 60; out = []
    for sd in range(n):
        r = run(sd, record=False)
        if r["tend"] is None: print(sd, "決着なし", r["hp"]); continue
        ts = [x[0] for x in r["hits"]]; out.append((round(score(r), 2), sd, round(r["tend"], 1), r["hp"], r["flips"], round(ts[0], 2), round(float(np.diff([0] + ts).max()), 2), len(r["ev"])))
        print(out[-1], flush=True)
    out.sort(reverse=True); print("上位"); [print(o) for o in out[:8]]
