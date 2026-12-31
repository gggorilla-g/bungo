# 山の魔王の宮殿にて（グリーグ、1875）ショートの静止画3案。A 漏斗 / B 柱に巻きつく玉 / C せまくなる谷
# 骨：同じ4小節の旋律が18回。だんだん速くなる理由を、仕掛けの形（1周が短くなる・ひもが短くなる・すきまが狭くなる）から出す
import numpy as np, cv2, math, sys
sys.path.insert(0, 'tools')
W, H, S = 1080, 1920, 2
# 旋律（8分音符いくつ目か, 半音 B=0）ロ短調。3・4回目は属調（+7）
MEL = [(0,0),(1,2),(2,3),(3,5),(4,7),(5,3),(6,7),(8,6),(9,2),(10,6),(12,5),(13,1),(14,5),(16,0),(17,2),(18,3),(19,5),(20,7),(21,3),(22,7),(23,12),(24,10),(25,7),(26,3),(27,7),(28,10)]
KEY = lambda k: 7 if k % 6 in (2, 3) else 0
N = 18
def col(p):   # 低い音は暗い銅、高い音は明るい金
    a, b, c = np.array([92, 44, 30.]), np.array([196, 112, 52.]), np.array([250, 214, 140.]); x = p / 19
    return a + (b - a) * x * 2 if x < .5 else b + (c - b) * (x * 2 - 1)
def bg(cx, cy, r, c0=(38, 32, 30), c1=(9, 9, 12)):
    y, x = np.mgrid[0:H * S, 0:W * S].astype(np.float32); d = np.clip(np.hypot((x / S - cx), (y / S - cy) * .8) / r, 0, 1)[..., None]
    return (np.array(c0, np.float32) * (1 - d) ** 1.6 + np.array(c1, np.float32) * (1 - (1 - d) ** 1.6)).astype(np.float32)
def cam(P, tilt, dist, f, cy):
    P = np.asarray(P, float); c, s = math.cos(tilt), math.sin(tilt); x = P[..., 0]; y = P[..., 1] * s - P[..., 2] * c; z = dist + P[..., 1] * c + P[..., 2] * -s * -1 * -1
    return np.stack([W / 2 + f * x / z, cy + f * y / z], -1), z
def poly(im, pts, c): cv2.fillPoly(im, [np.round(pts * S * 16).astype(np.int32)], tuple(float(v) for v in c), cv2.LINE_AA, 4)
def glow(im, g, k=1):
    q = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA); return im + cv2.resize(cv2.GaussianBlur(q, (0, 0), 7) * 1.1 + cv2.GaussianBlur(q, (0, 0), 26) * .9, (W * S, H * S)) * k
def ball(im, g, p, r, c=(255, 238, 205)):
    x, y = p; cv2.circle(g, (int(x * S), int(y * S)), int(r * S * 1.1), tuple(float(v) * .8 for v in c), -1); yy, xx = np.mgrid[int((y - r - 2) * S):int((y + r + 2) * S), int((x - r - 2) * S):int((x + r + 2) * S)]
    d = np.hypot(xx / S - x, yy / S - y); m = np.clip((r - d) * S + .5, 0, 1)[..., None]; l = np.clip(1.08 - np.hypot(xx / S - x + r * .35, yy / S - y + r * .4) / (r * 2.1), .25, 1)[..., None]; z = im[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1]; z[:] = z * (1 - m) + np.array(c) * l * m
def done(im, g, name, k=.55):
    im = glow(im, g, k); im = 255 * (1 - np.exp(-np.clip(im, 0, None) / 255 * 1.35)) / (1 - math.exp(-1.35)); o = cv2.resize(np.clip(im, 0, 255), (W, H), interpolation=cv2.INTER_AREA); o += np.random.default_rng(3).normal(0, 1.6, o.shape[:2])[..., None]
    cv2.imwrite(name, np.clip(o, 0, 255)[..., ::-1].astype(np.uint8), [1, 94])

def A(name, k0=7, o0=12):   # 募金箱の漏斗のように、1周ごとに輪が小さくなる。同じ角度に同じ音がならぶ
    im = bg(540, 900, 1250); g = np.zeros_like(im); R0, R1 = 5.0, .62; rr = R0 * (R1 / R0) ** (np.arange(N + 1) / N); z = lambda r: -2.15 * (1 / np.maximum(r, .3) ** .75 - 1 / R0 ** .75) * 1.25; T = math.radians(52); C = lambda P: cam(P, T, 15, 1370, 800)
    th = np.linspace(0, 2 * math.pi, 181)
    L = []
    for k in range(N):   # 面（黒い金属）
        ro, ri = rr[k], rr[k + 1]
        for j in range(180):
            a, b = th[j], th[j + 1]; q = np.array([[ro * math.cos(a), ro * math.sin(a), z(ro)], [ro * math.cos(b), ro * math.sin(b), z(ro)], [ri * math.cos(b), ri * math.sin(b), z(ri)], [ri * math.cos(a), ri * math.sin(a), z(ri)]]); L.append((q[:, 1].mean() - 3, q, 'f', k, (a + b) / 2))
    for q in sorted(L, key=lambda e: e[0]):
        p, _ = C(q[1]); a = q[4]; k = q[3]; n = .5 + .5 * math.cos(a + math.pi / 2 - .5); lit = .32 + .68 * n ** 2 if True else 1; c = np.array([50, 43, 41.]) * (lit * (1 - .55 * k / N) + .12); poly(im, p, c + (5 if k % 2 else 0))
    for k in range(N):
        ro, ri = rr[k], rr[k + 1]; w = ro - ri; pl = k < k0 or 0
        for i, (o, m) in enumerate(MEL):
            on = k < k0 or (k == k0 and o <= o0); a = 2 * math.pi * o / 32 - math.pi / 2; nx = MEL[i + 1][0] if i + 1 < len(MEL) else 32; d = 2 * math.pi / 32 * min(nx - o, 2) * .40; p_ = m + KEY(k); h = .05 + .022 * p_ * (ro / R0) ** .6
            A_ = [a - d * .5 + .0, a + d * .5]; r_ = [ro - w * .10, ri + w * .10]; cor = [(r_[0], A_[0]), (r_[0], A_[1]), (r_[1], A_[1]), (r_[1], A_[0])]; b = np.array([[r * math.cos(t), r * math.sin(t), z(r)] for r, t in cor]); t_ = b + [0, 0, h]; c = col(p_); e = 1.0 if on else .30
            if k == k0: e *= 1.0
            F = [[0, 1], [1, 2], [2, 3], [3, 0]]; F = sorted(F, key=lambda f: b[f][:, 1].mean())
            for f in F[2:]: poly(im, C(np.array([b[f[0]], b[f[1]], t_[f[1]], t_[f[0]]]))[0], c * e * .42)
            now = k == k0 and o == o0; poly(im, C(t_)[0], c * e * (1.0 if not now else 1.9))
            if on: poly(g, C(t_)[0], c * (.10 + .55 * (k == k0) + 1.2 * now))
    a = 2 * math.pi * o0 / 32 - math.pi / 2; r = (rr[k0] + rr[k0 + 1]) / 2; hb = z(r) + .05 + .022 * 5
    tr = np.array([[r_ * math.cos(t), r_ * math.sin(t), z(r_) + .42] for t in np.linspace(a - 1.5, a, 60) for r_ in [r * (R0 / R1) ** ((a - t) / (2 * math.pi) / N)]]); p, _ = C(tr)
    for j in range(59): cv2.line(g, tuple(int(v) for v in p[j] * S), tuple(int(v) for v in p[j + 1] * S), tuple(v * (j / 59) ** 2 for v in (255., 200., 130.)), 5 * S, cv2.LINE_AA); cv2.line(im, tuple(int(v) for v in p[j] * S), tuple(int(v) for v in p[j + 1] * S), tuple(float(60 + 180 * (j / 59) * q) for q in (1, .8, .55)), 2 * S, cv2.LINE_AA) if j > 25 else None
    ball(im, g, C(np.array([[r * math.cos(a), r * math.sin(a), hb + .33]]))[0][0], 19); done(im, g, name)

def B(name, k0=9, o0=20):   # 柱にひもが巻きつく。ひもが短くなるほど1周が短い
    im = bg(540, 1000, 1200, (44, 34, 28), (10, 9, 11)); g = np.zeros_like(im); T = math.radians(47); C = lambda P: cam(P, T, 15, 1400, 1000); R0, R1 = 5.0, .55; rad = lambda u: R0 * (R1 / R0) ** (u / N)
    for r_ in np.linspace(6.2, .1, 90):   # 床
        p, _ = C(np.array([[r_ * math.cos(t), r_ * math.sin(t), 0] for t in np.linspace(0, 2 * math.pi, 120, False)])); poly(im, p, np.array([64, 48, 38.]) * (1 - r_ / 7.4) ** .8 + 10)
    for k in range(N):
        for i, (o, m) in enumerate(MEL):
            u = k + o / 32; a = 2 * math.pi * u - math.pi / 2; r = rad(u); on = u <= k0 + o0 / 32; p_ = m + KEY(k); h = .10 + .055 * p_ * (r / R0) ** .55; w = .13 * (r / R0) ** .62 + .012; c = col(p_)
            b0, b1 = C(np.array([[r * math.cos(a), r * math.sin(a), 0], [r * math.cos(a), r * math.sin(a), h]]))[0]; w2 = w * 1400 / 15; now = k == k0 and o == o0; e = 1 if on else .34
            poly(im, np.array([b0 + [-w2 * .5, 0], b0 + [w2 * .5, 0], b1 + [w2 * .5, 0], b1 + [-w2 * .5, 0]]), c * e * .55); cv2.ellipse(im, (int(b1[0] * S), int(b1[1] * S)), (max(1, int(w2 * .5 * S)), max(1, int(w2 * .36 * S))), 0, 0, 360, tuple(float(v) for v in c * e * (1.8 if now else 1.05)), -1, cv2.LINE_AA)
            if on and (k0 + o0 / 32 - u < 1): cv2.circle(g, (int(b1[0] * S), int(b1[1] * S)), int((w2 * .7 + (10 if now else 0)) * S), tuple(float(v) for v in c * (.5 + 1.2 * now)), -1)
    u = k0 + o0 / 32; a = 2 * math.pi * u - math.pi / 2; r = rad(u); pb = C(np.array([[r * math.cos(a), r * math.sin(a), 1.25]]))[0][0]; top = C(np.array([[0, 0, 5.6]]))[0][0]; bot = C(np.array([[0, 0, 0]]))[0][0]
    for j in range(26): x = bot[0] - 13 + j; cv2.line(im, (int(x * S), int(bot[1] * S)), (int(x * S), int(top[1] * S)), tuple(float(v * (.35 + .75 * math.exp(-((j - 8) / 7) ** 2))) for v in (150, 112, 78)), S + 1)
    for j in range(k0 + 1): y = top[1] + 14 + j * 9; cv2.ellipse(im, (int(bot[0] * S), int(y * S)), (15 * S, 4 * S), 0, 0, 180, (226., 206., 170.), 3 * S, cv2.LINE_AA)
    y = top[1] + 14 + k0 * 9; cv2.line(im, (int(bot[0] * S), int(y * S)), (int(pb[0] * S), int(pb[1] * S)), (214., 194., 160.), 2 * S, cv2.LINE_AA); ball(im, g, pb, 27); done(im, g, name)

def Cc(name, k0=8):   # 玉がせまくなる谷を左右にはねながら落ちる。すきまが狭いほど次の音が早い
    im = bg(540, 760, 1300, (52, 40, 34), (12, 11, 14)); g = np.zeros_like(im); top, bot = -160, 1790; gap = lambda y: 470 * max(0, (bot - y) / (bot - top)) ** 1.05 + 11; pts = []; y = top; side = 1; i = k = 0
    while y < bot - 14 and k < N:
        o, m = MEL[i]; nx = MEL[i + 1][0] if i + 1 < len(MEL) else 32; pts.append((540 + side * gap(y), y, m + KEY(k), side)); y += gap(y) * .215 * (nx - o) ** .55; side = -side; i += 1
        if i == len(MEL): i = 0; k += 1
    for s in (-1, 1):
        ys = np.linspace(-60, H + 10, 160); w = np.array([[540 + s * (gap(v) if v < bot else 11), v] for v in ys]); poly(im, np.concatenate([w, [[540 + s * 700, H + 10], [540 + s * 700, -60]]]), (27, 23, 25))
        for q in range(9): cv2.polylines(im, [np.round((w + [s * (3 + q * 13), 0]) * S).astype(np.int32)], False, tuple(float(v) for v in np.array([92, 70, 54]) * (.62 ** q) + [27, 23, 25]), 13 * S, cv2.LINE_AA)
    n0 = next(j for j, p in enumerate(pts) if p[1] > 900)
    for j, (x, y, p_, s) in enumerate(pts):
        gp = gap(y); L = 26 + 150 * p_ / 19 * (gp / 470) ** .5; h = max(1.5, 17 * (gp / 470) ** .8); c = col(p_); on = j <= n0; now = j == n0; q = np.array([[x, y - h / 2], [x + s * L, y - h / 2], [x + s * L, y + h / 2], [x, y + h / 2]]); poly(im, q, c * (1.9 if now else 1 if on else .42))
        if on: poly(g, q, c * (1.3 if now else .16 + .5 * max(0, 1 - (n0 - j) / 9)))
    for j in range(len(pts) - 1):
        f = 1 if j < n0 else 0; e = max(.16, 1 - (n0 - j) / 14) if f else .10; a, b = pts[j][:2], pts[j + 1][:2]; cv2.line(im, (int(a[0] * S), int(a[1] * S)), (int(b[0] * S), int(b[1] * S)), tuple(float(30 + v * e) for v in (225, 186, 130)), (3 if f else 2) * S if gap(a[1]) > 60 else S, cv2.LINE_AA)
        if f and n0 - j < 7: cv2.line(g, (int(a[0] * S), int(a[1] * S)), (int(b[0] * S), int(b[1] * S)), tuple(v * e * .6 for v in (255., 200., 130.)), 4 * S, cv2.LINE_AA)
    x, y, _, s = pts[n0]; ball(im, g, (x - s * 22, y), 22); done(im, g, name)
if __name__ == '__main__':
    import os; o = 'output/mking/'; A(o + 'A.jpg'); B(o + 'B.jpg'); Cc(o + 'C.jpg')
    s = np.concatenate([cv2.resize(cv2.imread(o + f'{c}.jpg'), (720, 1280), interpolation=cv2.INTER_AREA) for c in 'ABC'], 1); cv2.imwrite(o + '3.jpg', s, [1, 92])
