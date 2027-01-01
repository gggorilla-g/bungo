# 角が取れていく岩（1/1 持ち主「音楽にならなくていい。バウンドのタイミングで音が鳴って指数関数的に収束していく。ある種物理現象に合わせて音がなるイメージ」）
#   本物の剛体の計算（pymunk）。V字のロートに三角の岩を1つ落とし、当たった瞬間に、当たった角がその向きに平らに欠け、音が1つ鳴る。時刻も強さも計算の結果をそのまま使う（音や拍に合わせて動かしていない）
#   音：高さ＝石の大きさ（小さいほど高い）、大きさ＝当たった速さ、左右＝当たった壁
import sys, math; sys.path.insert(0, '/home/claude/bungo/tools')
import numpy as np, pymunk as pm
W, H = 1080, 1920
P = dict(g=1500., e=.90, top=520., y0=300., neck=74., half=26., R=235., mu=.35, seed=1, k=.018, kmin=.6, drop=-420., x=-150., w=1.2, dens=1.)
def geo(p): return p['y0'], p['y0'] + (p['top'] - p['neck']) / math.tan(math.radians(p['half']))
def area(V): x, y = V[:, 0], V[:, 1]; return .5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
def cen(V): x, y = V[:, 0], V[:, 1]; c = x * np.roll(y, -1) - np.roll(x, -1) * y; A = c.sum() / 2; return np.array([((x + np.roll(x, -1)) * c).sum(), ((y + np.roll(y, -1)) * c).sum()]) / 6 / A
def clip(V, d, h):
    K, C = [], []; n = len(V)
    for i in range(n):
        a, b = V[i], V[(i + 1) % n]; da, db = a @ d - h, b @ d - h; (K if da <= 0 else C).append(a)
        if da * db < 0: q = a + (b - a) * da / (da - db); K.append(q); C.append(q)
    return np.array(K), np.array(C)
def sim(**kw):
    p = {**P, **kw}; s = pm.Space(); s.iterations = 30; s.gravity = (0, p['g']); s.collision_slop = .05; ya, yb = geo(p); walls = []
    for sg in (-1, 1):
        for a, b in (((540 + sg * (p['top'] + 900 * math.tan(math.radians(p['half']))), ya - 900), (540 + sg * p['neck'], yb)), ((540 + sg * p['neck'], yb), (540 + sg * p['neck'], 3000))):
            q = pm.Segment(s.static_body, a, b, 1); q.elasticity = 1; q.friction = p['mu']; s.add(q); walls.append(q)
    V = p['R'] * np.stack([np.cos(np.arange(3) * 2 * math.pi / 3 + .3), np.sin(np.arange(3) * 2 * math.pi / 3 + .3)], 1); m = area(V) * p['dens'] * 1e-3; b = pm.Body(m, pm.moment_for_poly(m, V.tolist())); b.position = (540 + p['x'], ya + p['drop']); b.angular_velocity = p['w']
    def mk(V): q = pm.Poly(b, V.tolist(), radius=0); q.elasticity = p['e']; q.friction = p['mu']; return q
    sh = mk(V); s.add(b, sh); ev = []; tr = []; hit = {}
    def post(arb, sp, d):
        J = arb.total_impulse; v = J.length / b.mass
        if v > 4: 
            c = arb.contact_point_set.points[0].point_a; k = -1 if c.x < 540 else 1; o = hit.get(k)
            if o is None or v > o[0]: hit[k] = (v, np.array([c.x, c.y]), np.array([J.x, J.y]) / J.length)
    try: s.on_collision(None, None, post_solve=post)
    except AttributeError: h = s.add_default_collision_handler(); h.post_solve = post
    dt = p.get("dt", 1 / 3000); t = 0; last = {-1: -1, 1: -1}; n = 0; shp = [(0., V.copy(), np.zeros(2))]
    while t < p.get("tmax", 90) and b.position.y < H + 250:
        hit.clear(); s.step(dt); t += dt; n += 1
        for k, (v, c, nn) in hit.items():
            if t - last[k] < .012: continue
            last[k] = t; a = b.angle; R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); d = R.T @ (-nn); h0 = (V @ d).max(); sz = math.sqrt(area(V) / math.pi); dep = min(.30 * sz, p['kmin'] + p['k'] * v * (sz / 150) ** .5)
            if p.get('ka'):   # 欠ける面積＝ぶつかった勢いに比例（とがった角は深く、丸い所は浅く欠ける）
                want = p['ka'] * max(0., v - p.get('v0', 0.)) ** 1.5; lo, hi = 0., .5 * sz
                for _ in range(22):
                    md = (lo + hi) / 2; c_ = clip(V, d, h0 - md)[1]; lo, hi = (md, hi) if (len(c_) > 2 and abs(area(c_)) < want) or len(c_) <= 2 else (lo, md)
                dep = lo
            V2, cut = clip(V, d, h0 - dep)
            if len(V2) > 2 and area(V2) > .5 * area(V):
                c2 = cen(V2); wv = b.angular_velocity; off = R @ c2; nv = np.array(b.velocity) + wv * np.array([-off[1], off[0]]); pos = np.array(b.position); b.position = tuple(pos + off); V = V2 - c2; m = area(V) * p['dens'] * 1e-3; s.remove(sh); b.mass = m; b.moment = pm.moment_for_poly(m, V.tolist()); b.velocity = tuple(nv); sh = mk(V); s.add(sh); shp.append((t, V.copy(), c2)); ev.append(dict(t=t, v=v, c=c, n=nn, k=k, size=sz, cut=(R @ cut.T).T + pos if len(cut) > 2 else None, dep=dep))
            else: ev.append(dict(t=t, v=v, c=c, n=nn, k=k, size=sz, cut=None, dep=0))
        if n % 5 == 0: tr.append((t, b.position.x, b.position.y, b.angle))
    return p, ev, np.array(tr), shp
def rep(ev, T):
    t = np.array([e['t'] for e in ev]); d = np.diff(t); print(len(ev), 'hits', 'first', round(t[0], 2), 'last', round(t[-1], 2), 'end', round(T, 2)); print(' int', [round(float(x), 2) for x in d[:22]]); print(' per s', np.histogram(t, np.arange(0, T + 1, 2))[0].tolist()); print(' size', [round(ev[int(i)]['size']) for i in np.linspace(0, len(ev) - 1, 9)], 'nv', )
if __name__ == '__main__':
    for kw in (dict(), dict(e=.95), dict(half=35), dict(half=35, e=.95), dict(half=20, e=.95), dict(e=.95, k=.03)):
        p, ev, tr, shp = sim(**kw); print(kw, 'nverts', len(shp[-1][1])); rep(ev, tr[-1][0])
