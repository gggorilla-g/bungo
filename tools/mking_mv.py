# 山の魔王の宮殿にて（グリーグ）ショートの試作。A 漏斗 / C せまくなる谷。音は共通
#   楽譜：Mutopia Project「In the Hall of the Mountain King」（グリーグ自身のピアノ編曲、組版 Coyau、CC0）を読んで、4小節の旋律12回ぶん（ロ短調2・嬰ヘ調2・ロ短調2 を2巡）に縮めた。オクターブの置き方はこちらの編曲
#   きまり：玉の速さはずっと一定。8分音符1つぶんの道のりが、1つごとに同じ割合（RHO）で短くなる → 音が速くなる。拍ごとに手で速くしてはいない
#   使い方：wav out.wav / A|C out.mp4 [still t]
import sys, math, subprocess; sys.path.insert(0, 'tools'); sys.path.insert(0, '/home/claude/bungo/tools')
import numpy as np, cv2, mking_stills as MS
MB = [(0,0),(1,2),(2,3),(3,5),(4,7),(5,3),(6,7),(8,6),(9,2),(10,6),(12,5),(13,1),(14,5),(16,0),(17,2),(18,3),(19,5),(20,7),(21,3),(22,7),(23,12),(24,10),(25,7),(26,3),(27,7),(28,10)]
h_ = [(0,-5),(1,-3),(2,-1),(3,0),(4,2),(5,-1),(6,2),(8,3),(9,-1),(10,3)]
MF = h_ + [(12,2),(13,-1),(14,2)] + [(o + 16, p) for o, p in h_] + [(28,2)]
PH = [(MB, 59), (MB, 59), (MF, 59), (MF, 71), (MB, 59), (MB, 59), (MB, 71), (MB, 71), (MF, 71), (MF, 83), (MB, 71), (MB, 71)]
NS = 32 * len(PH); E0, E1 = .205, .062; RHO = (E1 / E0) ** (1 / (NS - 1)); T0 = .7; tn = lambda n: T0 + E0 * (1 - RHO ** np.asarray(n, float)) / (1 - RHO)
NOTES = [(k * 32 + o, b + p) for k, (m, b) in enumerate(PH) for o, p in m]; TE = float(tn(NS)); CO = [TE, TE + .30, TE + 1.10, TE + 1.40]; END = TE + 2.9; DUR = END + 1.5
ROCK = len(sys.argv) > 1 and sys.argv[1] in ('R', 'wavR')
if ROCK:   # 三角→四角→…→14角形。同じ大きさの円に入る正N角形の1辺は 2R・sin(π/N)。ころがる速さは一定なので、1拍の長さもこれに比例する
    B0 = .41; EK = [B0 / 2 * math.sin(math.pi / (k + 3)) / math.sin(math.pi / 3) for k in range(len(PH))]; ST = [T0]
    for v in EK: ST.append(ST[-1] + 32 * v)
    def _tn(n): k = min(len(PH) - 1, int(n // 32)); return ST[k] + (n - 32 * k) * EK[k]
    tn = np.vectorize(_tn); E1 = EK[-1]; TE = ST[-1]; CO = [TE, TE + .30, TE + 1.10, TE + 1.40]; END = TE + 2.9; DUR = END + 1.5
    def slot(t):
        if t >= TE: return NS + (t - TE) / E1
        k = max(0, sum(t >= v for v in ST) - 1); return 32 * k + (t - ST[k]) / EK[k]
def _slotA(t): return math.log(max(1e-9, 1 - (t - T0) * (1 - RHO) / E0)) / math.log(RHO) if t < TE else NS + (t - TE) / E1
if not ROCK: slot = _slotA
def wav(out):
    import kalimba as K, soundfile as sf; SR = K.SR; st = np.zeros((int(SR * (DUR + 1)), 2), np.float32)
    def put(t, m, v, g, mat, pan, i): x = K.knock(m, v, mat, i % 7); a = int(t * SR); k = min(len(x), len(st) - a); st[a:a + k] += x[:k, None] * g * np.array([1 - pan, pan]) * 1.4
    for i, (n, m) in enumerate(NOTES): c = n / NS; ac = 1.18 if n % 8 in (0, 4) else 1; put(float(tn(n)), m, .5 + .4 * c, (.40 + .34 * c) * ac, "iron", .5 + .16 * math.sin(2 * math.pi * n / 32), i)
    for k, (m, b) in enumerate(PH):   # 左手：前半は4分音符の根音と5度、後半は8分音符でおりる形（楽譜どおりの音）
        for o in range(0, 32, 2 if k < 6 else 1):
            bar = o // 8; q = o % 8
            if m is MB: L = [35, 42, 35, 42] if bar < 3 else [38, 45, 38, 45]; D = [47, 45, 43, 42] if bar < 3 else [50, 49, 47, 45]
            else: L = [42, 49, 42, 49] if bar % 2 == 0 else [38, 46, 42, 49]; D = [42, 52, 50, 49] if bar % 2 == 0 or q > 3 else [38, 49, 50, 52]
            n = k * 32 + o; t = float(tn(n))
            if k < 6: put(t, L[q // 2] + 12, .6, .34 + .02 * k, "ironlong", .5, o)
            else: put(t, D[q % 4] + (0 if q % 4 else 0), .7, .46 if q % 4 == 0 else .22, "ironlong" if q % 4 == 0 else "iron", .5, o)
    for j, t in enumerate(CO):   # 終わりの和音2回（低音 → 和音）
        for m in ([35, 47] if j % 2 == 0 else [62, 65, 68, 71, 83]): put(t, m, .95, .62 if j % 2 == 0 else .34, "ironlong", .5, j)
    for m in (35, 47, 59, 62, 66, 71, 83): put(END, m, 1, .42, "ironlong", .5, m)
    x = K.room(st, .10, 1.0)[:int(SR * DUR)]; tt = np.arange(len(x)) / SR; x *= np.minimum(1, (DUR - tt) / .5)[:, None]; sf.write(out, x * (.89 / np.abs(x).max()), SR, subtype="PCM_24")
W, H = 1080, 1920; MS.S = 1; MS.W, MS.H = W, H
PC = lambda m: MS.col(float(np.clip((m - 54) / 41 * 19, 0, 19)))
def finish(im, g, k=.55):
    q = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA); im = im + cv2.resize(cv2.GaussianBlur(q, (0, 0), 4) * .9 + cv2.GaussianBlur(q, (0, 0), 16) * .8, (W, H)) * k
    return np.clip(255 * (1 - np.exp(-np.clip(im, 0, None) / 255 * 1.35)) / (1 - math.exp(-1.35)), 0, 255)
def ball(im, g, x, y, r):
    if not (r + 3 < x < W - r - 3 and r + 3 < y < H - r - 3): return
    MS.ball(im, g, (x, y), r)
lit_t = lambda t, te, tau=.22: math.exp(-(t - te) / tau) if t >= te else 0
def pal(m):   # 金属の板。低い音は暗い青緑、高い音は明るい銀
    x = float(np.clip((m - 54) / 41, 0, 1)); a, b, c = np.array([38, 84, 104.]), np.array([96, 168, 176.]), np.array([240, 240, 222.]); return a + (b - a) * x * 2 if x < .5 else b + (c - b) * (x * 2 - 1)
class FA:   # 持ち主「aは転がる感じにしたらかなり綺麗な気もする」→ 玉は面から離れない。板は面に埋めてある。玉の回転は、進んだ道のり÷半径（すべらない）
    BR = .30
    def __init__(s):
        T = math.radians(60); R0 = 5.0; s.r = lambda n: R0 * RHO ** (n * 2 / 3); z = lambda r: -4.6 * (1 / np.maximum(r, .3) - 1 / R0); s.z = z; s.C = lambda P: MS.cam(P, T, 15, 1440, 1060); s.ang = lambda n: 2 * math.pi * n / 32 - math.pi / 2
        s.eye = np.array([0, -math.cos(T), math.sin(T)]); s.up = np.array([0, math.sin(T), math.cos(T)]); s.rt = np.array([1., 0, 0])
        im = MS.bg(540, 1100, 1250, (30, 34, 40), (7, 8, 11)); th = np.linspace(0, 2 * math.pi, 241); rr = 5.3 * (.40 / 5.3) ** np.linspace(0, 1, 60); Q = []; Lt = np.array([-.45, .35, .82]); Lt /= np.linalg.norm(Lt)
        def nrm(r, a): d = 4.6 / r ** 2; n = np.array([-d * math.cos(a), -d * math.sin(a), 1.]); return n / np.linalg.norm(n)
        s.nrm = nrm; hv = Lt + s.eye; hv /= np.linalg.norm(hv); sh = lambda r, a: (.22 + .62 * max(0, nrm(r, a) @ Lt), max(0, nrm(r, a) @ hv) ** 26)
        for k in range(59):
            for j in range(240):
                a, b = th[j], th[j + 1]; q = np.array([[r * math.cos(x), r * math.sin(x), z(r)] for r, x in ((rr[k], a), (rr[k], b), (rr[k + 1], b), (rr[k + 1], a))]); pt, dd = s.C(q); d_, sp = sh((rr[k] + rr[k + 1]) / 2, (a + b) / 2); dk = min(1, (rr[k] / 1.9) ** 1.1); Q.append((dd.mean(), pt, (np.array([46, 50, 56.]) * d_ + 70 * sp) * dk + 3, None, -1, dd.mean()))
        for i, (n, m) in enumerate(NOTES):
            ro, ri = s.r(n), s.r(n + 32); w = ro - ri; ro, ri = ro - w * .07, ri + w * .07; a = s.ang(n); d = 2 * math.pi / 32 * .86; A = np.linspace(a - d / 2, a + d / 2, 5); q = np.array([[ro * math.cos(x), ro * math.sin(x), z(ro)] for x in A] + [[ri * math.cos(x), ri * math.sin(x), z(ri)] for x in A[::-1]]); pt, dd = s.C(q); d_, sp = sh((ro + ri) / 2, a); c = pal(m); 
            if nrm((ro + ri) / 2, a) @ s.eye > .03: Q.append((-1e3 - i, pt, c * (.10 + .16 * d_) + 60 * sp, c * (.45 + .75 * d_) + 150 * sp, i, dd.mean()))
        dk, lit = im.copy(), im.copy(); s.id = np.full((H, W), -1, np.int32); s.dep = np.full((H, W), 99, np.float32)
        for _, pt, c, cl, i, dm in sorted(Q, key=lambda e: -e[0]):
            MS.poly(dk, pt, c); MS.poly(lit, pt, c if cl is None else cl); ip = [np.round(pt).astype(np.int32)]; cv2.fillPoly(s.id, ip, i); cv2.fillPoly(s.dep, ip, float(dm))
        s.lit, s.dk = lit, dk; s.nt = np.array([float(tn(n)) for n, _ in NOTES]); s.track()
    def track(s):   # 1/480秒ごとに位置と向きを先に計算。終わりは同じ速さのまま穴へ回りこんで落ちる
        dt = 1 / 480; N = int(DUR / dt) + 2; P = np.zeros((N, 3)); R = np.zeros((N, 3, 3)); M = np.eye(3); re = s.r(NS + 16); a = s.ang(NS); r = re; vz = 0; zz = None; last = None
        for i in range(N):
            t = i * dt
            if t < T0: n = (t - T0) / E0; r_, a_ = s.r(n + 16), s.ang(n)
            elif t < TE: n = slot(t); r_, a_ = s.r(n + 16), s.ang(n)
            else: u = min(1, (t - TE) / (END - .35 - TE)); r = re + (.60 - re) * u ** 1.25 if u < 1 else max(.05, r - 1.2 * dt); a += 2 * math.pi / 32 / E1 * (re / max(r, .55)) ** 1.5 * dt; r_, a_ = r, a
            nn = s.nrm(max(r_, .5), a_); c = np.array([r_ * math.cos(a_), r_ * math.sin(a_), s.z(r_)]) + nn * s.BR
            if t > END - .35: vz -= 26 * dt; zz = (last[2] if zz is None else zz) + vz * dt; c = np.array([c[0], c[1], zz])
            if last is not None:
                d = c - last; L = np.linalg.norm(d)
                if L > 1e-7: ax = np.cross(nn, d / L); ax /= np.linalg.norm(ax) + 1e-9; q = L / s.BR; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); M = (np.eye(3) + math.sin(q) * K + (1 - math.cos(q)) * K @ K) @ M
            P[i] = c; R[i] = M; last = c
        s.P, s.R, s.dt = P, R, dt
    def frame(s, t):
        e = np.zeros(len(NOTES) + 1, np.float32); fl = np.zeros(len(NOTES) + 1, np.float32); on = t >= s.nt; e[:-1][on] = 1; fl[:-1][on] = np.exp(-(t - s.nt[on]) / .24); M = e[s.id][..., None]; F = fl[s.id][..., None]
        im = s.dk * (1 - M) + s.lit * M * .80; warm = np.array([1.15, .95, .66], np.float32); im += s.lit * warm * F * .95; g = s.lit * warm * (F * 1.0)
        i = min(len(s.P) - 1, int(t / s.dt)); c = s.P[i]; r_ = math.hypot(c[0], c[1]); a_ = math.atan2(c[1], c[0]); (p,), (dd,) = s.C(c[None]); rad = 1440 / dd * s.BR
        if t < END + .2 and rad + 4 < p[0] < W - rad - 4:
            nn = s.nrm(max(r_, .5), a_); f = c - nn * s.BR; (q,), _ = s.C((f + np.array([.07, -.05, 0]))[None]); m = np.zeros((H // 2, W // 2), np.float32); cv2.ellipse(m, (int(q[0] / 2), int(q[1] / 2)), (int(rad * .56), int(rad * .42)), 0, 0, 360, 1, -1); im *= (1 - .72 * cv2.resize(cv2.GaussianBlur(m, (0, 0), 3.5), (W, H)))[..., None] if r_ > .8 else 1
            y0, x0 = int(p[1] - rad - 2), int(p[0] - rad - 2); k = int(2 * rad + 5); yy, xx = np.mgrid[y0:y0 + k, x0:x0 + k]; u = (xx + .5 - p[0]) / rad; w = -(yy + .5 - p[1]) / rad; d = np.hypot(u, w); al = np.clip((1 - d) * rad + .5, 0, 1); nz = np.sqrt(np.clip(1 - u * u - w * w, 0, 1)); Nw = u[..., None] * s.rt + w[..., None] * s.up + nz[..., None] * s.eye
            B = Nw @ s.R[i]; band = np.clip((.20 - np.abs(B[..., 0])) * rad / 2.2 + .5, 0, 1) + np.clip((np.abs(B[..., 0]) - .90) * rad / 2.2 + .5, 0, 1); Lt = np.array([-.45, .35, .82]); Lt = Lt / np.linalg.norm(Lt); hv = Lt + s.eye; hv /= np.linalg.norm(hv); df = np.clip(Nw @ Lt, 0, 1); sp = np.clip(Nw @ hv, 0, 1) ** 70
            col = (np.array([238, 214, 170.]) * (1 - band[..., None]) + np.array([120, 58, 34.]) * band[..., None]) * (.20 + .95 * df[..., None]) + 255 * .8 * sp[..., None]; al = al * (s.dep[y0:y0 + k, x0:x0 + k] > dd - s.BR * 1.0) * (1 if r_ > .4 else max(0, 1 - (c[2] < -7))); al = al[..., None]; z = im[y0:y0 + k, x0:x0 + k]; z[:] = z * (1 - al) + col * al; g[y0:y0 + k, x0:x0 + k] *= 1 - al
        return im.astype(np.float32), g.astype(np.float32)
class FC:   # 持ち主「もう少しなんか、物理を感じるような」→ 重力 G は一定。横の速さも一定。すきまが狭いほど空中にいる時間が短いので、山が低くなる（高さ＝G×時間²÷8）
    def __init__(s):
        s.nt = dict((n, m) for n, m in NOTES); s.G0 = 340.; s.DY = 34.; s.VY = s.DY / E0; s.R = 24; s.G = 150 * 8 / E0 ** 2; s.gap = lambda n: s.G0 * RHO ** n; s.y = lambda n: s.VY * (float(tn(n)) - T0); s.base = np.zeros((H, W, 3), np.float32) + np.array([30, 33, 38], np.float32); s.Y = s.VY * E0 / (1 - RHO)
        s.rot = 0
    def at(s, t):   # 玉の中心（谷の座標）
        if t < T0: j = 0; return 540 - s.gap(0), -.5 * s.G * (T0 - t) ** 2 * .35
        if t < TE: n = slot(t); j = int(n); e = E0 * RHO ** j; f = (t - float(tn(j))) / e; sg = 1 if j % 2 else -1; return 540 + sg * (s.gap(j) * (1 - f) - s.gap(j + 1) * f), s.y(j) + (s.y(j + 1) - s.y(j)) * f - s.G * e * e / 2 * f * (1 - f)
        u = t - TE; x0 = 540 + (1 if NS % 2 else -1) * s.gap(NS); y = s.y(NS)
        for k, (a, b) in enumerate(((0, .30), (.30, 1.10), (1.10, 1.40), (1.40, 9))):
            if a <= u < b: d = b - a; w = u - a; sg = -1 if k % 2 == 0 else 1; f = min(1, w / d); y1 = s.y(NS) + 26 * k; h = s.G * d * d / 2 * (.16 if d > .5 else .45); return (540 + sg * s.gap(NS) * (1 - 2 * f), y1 + 26 * f - h * f * (1 - f)) if k < 3 else (540 + sg * s.gap(NS) * max(0, 1 - w / .5), y1 - 260 * w + s.G * .055 * w * w)
    def frame(s, t):
        yb = s.VY * (max(t, T0) - T0) if t < TE else s.y(NS); cam = yb - 960; im = s.base.copy(); g = np.zeros_like(im); Y = np.arange(-20, H + 21, 20.); gp = s.G0 * (1 - (Y + cam) / s.Y); L = np.stack([540 - gp - s.R, Y], 1); Rr = np.stack([540 + gp + s.R, Y], 1); MS.poly(im, np.concatenate([L, Rr[::-1]]), (11, 12, 15))
        for sgn, E in ((-1, L), (1, Rr)):
            for q in range(6): cv2.polylines(im, [np.round((E + [sgn * (3 + q * 8), 0]) * 16).astype(np.int32)], False, tuple(float(v) for v in np.array([70, 78, 86]) * .52 ** q + [30, 33, 38]), 9, cv2.LINE_AA, 4)
        n = slot(max(t, T0)); warm = np.array([1.15, .95, .66])
        for j in range(max(0, int(n) - 34), min(NS, int(n) + 44)):
            m = s.nt.get(j); y = s.y(j) - cam
            if m is None or not -30 < y < H + 30: continue
            sg = 1 if j % 2 else -1; a = t - float(tn(j)); k = 0
            if a >= 0: k = 17 * math.exp(-a / .11) * math.sin(min(a, 1) * 2 * math.pi * 7.5)   # 押されて戻る（ばね）
            x = 540 + sg * (s.gap(j) + s.R - 7 + max(-6, k)); ln = 40 + 130 * (m - 54) / 41; hh = max(9, s.VY * 2 * E0 * RHO ** j * .66); q = np.array([[x, y - hh / 2], [x + sg * ln, y - hh / 2], [x + sg * ln, y + hh / 2], [x, y + hh / 2]]); c = pal(m); f = math.exp(-a / .20) if a >= 0 else 0; MS.poly(im, q + [0, 4], (8, 9, 11)); MS.poly(im, q, c * (.30 if a < 0 else .80) + c * warm * f * .9); MS.poly(im, np.array([q[0], q[1], q[1] + [0, hh * .22], q[0] + [0, hh * .22]]), c * (.42 if a < 0 else 1.05) + c * warm * f)
            if f > .02: MS.poly(g, q, c * warm * f)
        P = [s.at(t - .008 * k) for k in range(46)] if t > .3 else [s.at(t)]
        for k in range(len(P) - 1, 0, -1):
            w = (1 - k / 46) ** 1.8 * .55
            if t - .008 * k > .1: cv2.line(im, (int(P[k][0] * 16), int((P[k][1] - cam) * 16)), (int(P[k - 1][0] * 16), int((P[k - 1][1] - cam) * 16)), tuple(float(v) for v in np.array([255, 214, 150]) * w + [11, 12, 15]), 3, cv2.LINE_AA, 4)
        x, y = P[0]; y -= cam; ball(im, g, x, y, s.R); return im, g * .8
class FR:   # 持ち主「大きな三角→四角とか角が落ちていくような」→ 山をころがる岩。角が1つ欠けるごとに辺が1つ増える
    RR = 330.; SL = math.radians(11)
    def __init__(s):
        s.V = 2 * s.RR * math.sin(math.pi / 3) / B0; dt = 1 / 480; s.dt = dt; M = int(DUR / dt) + 2; s.S = []; s.fr = []; phi = 0.; cx = 0.; piv = None; s.mk = {}
        rng = np.random.default_rng(5); n1 = cv2.resize(rng.normal(0, 1, (60, 60)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC); n2 = cv2.resize(rng.normal(0, 1, (240, 240)).astype(np.float32), (760, 760), interpolation=cv2.INTER_CUBIC); s.tex = np.clip(1 + .07 * n1 + .05 * n2, .7, 1.3)[..., None]
        base = 0.; Y = [0.] * 0; seen = -1; vy = 0; oy = 0; s.edge = None
        for i in range(M):
            t = i * dt; n = slot(t) if t >= T0 else 0
            if n < NS:
                k = int(n // 32); N = k + 3; b = int((n - 32 * k) // 2); f = ((n - 32 * k) / 2) % 1; kp = 2.3 * (3 / N) ** .8; q = .5 + .5 * math.sinh(kp * (2 * f - 1)) / math.sinh(kp); step = 2 * math.pi / N; ph = -(b + q) * step if t >= T0 else 0
                A = self_ang(N); 
                if k: o = self_ang(N - 1); m = N // 2; oo = np.concatenate([o[:m + 1], o[m:]]); w = min(1, (t - float(tn(32 * k))) / .16); w = w * w * (3 - 2 * w); A = oo + (A - oo) * w
                if k != seen and k: s.fr.append((t, i, self_ang(N - 1)[(N) // 2], N - 1))
                seen = k
            else:
                if s.edge is None: ph0 = 0.; s.edge = True
                N = 72; A = self_ang(72) if True else A; ph0 -= s.V / s.RR * dt; ph = ph0
            V = s.RR * np.stack([np.cos(A + ph), np.sin(A + ph)], 1); j = int(np.argmin(np.round(V[:, 1], 4) - 1e-3 * V[:, 0] / s.RR)); fall = 0
            if n >= NS: cx = cx + s.V * dt
            else:
                if piv is not None and len(A) == piv[1] and piv[0] is not None: cx = piv[2] - V[piv[0], 0]
                if piv is None or piv[1] != len(A) or piv[0] != j: piv = (j, len(A), cx + V[j, 0])
            cy = -V[:, 1].min(); s.S.append((cx, cy, V))
        s.xe = s.S[int((TE + 2.05) / dt)][0]
        for i in range(int((TE + 2.05) / dt), M): u = i * dt - TE - 2.05; c = s.S[i]; s.S[i] = (c[0], c[1] - 1500 * u * u, c[2])
        s.cam = []; g_ = None
        X = np.array([c[0] for c in s.S]); k = np.ones(361) / 361; s.camx = np.convolve(np.pad(X, 180, mode='edge'), k, 'valid')
        for n in range(NS): k = n // 32; t = float(tn(n)); i0 = int(float(tn(n - n % 2)) / dt); L = 2 * s.RR * math.sin(math.pi / (k + 3)); a = s.S[i0 + 1]; V = a[2]; x1 = a[0] + sorted(V, key=lambda v: v[1])[0][0]; xr = a[0] + max(v[0] for v in sorted(V, key=lambda v: v[1])[:2]); s.mk[n] = (xr - L + (n % 2) * L / 2, L / 2, t)
        s.nt = dict(NOTES); g = np.linspace(-3000, 60000, 1500); rng = np.random.default_rng(2); s.rid = [(np.cumsum(rng.normal(0, 1, 4000)), .10, 560, (26, 31, 38)), (np.cumsum(rng.normal(0, 1, 4000)), .22, 330, (21, 25, 31))]
    def frame(s, t):
        i = min(len(s.S) - 1, int(t / s.dt)); cx, cy, V = s.S[i]; cam = s.camx[i]; gy = 1180.; y = np.linspace(0, 1, H)[:, None, None]; im = (np.array([20, 25, 33.]) * (1 - y) + np.array([44, 48, 54.]) * y) * np.ones((H, W, 1)); im = im.astype(np.float32); g = np.zeros_like(im)
        for a, sp, h, c in s.rid:
            x = np.arange(-20, W + 21, 20); u = (x + cam * sp) / 26.; a_ = a - np.linspace(a[0], a[-1], len(a)); v = np.interp(u + 20, np.arange(len(a)), a_); v = (v - v.mean() * .0); yy = gy - h - v * 14 + (x - 540) * math.tan(s.SL) * .6; MS.poly(im, np.concatenate([np.stack([x, yy], 1), [[W + 20, H], [-20, H]]]), c)
        ca, sa = math.cos(s.SL), math.sin(s.SL); Tm = lambda P: (lambda q: np.stack([540 + q[:, 0] * ca + q[:, 1] * sa, gy + q[:, 0] * sa - q[:, 1] * ca], 1))(np.asarray(P, float) - [cam, 0])
        xe = min(s.xe, cam + 1400); MS.poly(im, Tm([[cam - 1400, 0], [xe, 0], [xe, -2600], [cam - 1400, -2600]]), (15, 17, 21)); cv2.polylines(im, [np.round(Tm([[cam - 1400, 0], [xe, 0]]) * 16).astype(np.int32)], False, (92., 100., 108.), 3, cv2.LINE_AA, 4); warm = np.array([1.15, .95, .66])
        for n, (x, L, tt) in s.mk.items():   # 地面の下の棒＝旋律。長さは音の高さ、幅は岩の辺の半分
            if not cam - 900 < x < cam + 900 or n not in s.nt: continue
            m = s.nt[n]; a = t - tt; f = math.exp(-a / .22) if a >= 0 else 0; h = 60 + 420 * (m - 54) / 41; c = pal(m); q = Tm([[x + L * .05, -8], [x + L * .95, -8], [x + L * .95, -8 - h], [x + L * .05, -8 - h]]); MS.poly(im, q, c * (.20 if a < 0 else .62) + c * warm * f * .8)
            if f > .02: MS.poly(g, q, c * warm * f * .7)
        sh = Tm([[cx - s.RR * .8, 3], [cx + s.RR * .8, 3], [cx + s.RR * .8, -10], [cx - s.RR * .8, -10]]) if cy > 0 else None
        def rock(C, V, rad, tex=True, rot=0.):
            P = Tm(V + C); I = Tm(V * .80 + C); Lt = np.array([-.55, .83]); n_ = len(V)
            for k in range(n_):
                e = V[(k + 1) % n_] - V[k]; nn = np.array([e[1], -e[0]]); nn = nn / (np.linalg.norm(nn) + 1e-9); nn = -nn if nn @ (V[k] + V[(k + 1) % n_]) < 0 else nn; l = .30 + .85 * max(0, nn @ Lt); MS.poly(im, np.array([P[k], P[(k + 1) % n_], I[(k + 1) % n_], I[k]]), np.array([150, 146, 138.]) * l)
            m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.round(I * 16).astype(np.int32)], 1., cv2.LINE_AA, 4); c = Tm(np.array([C]))[0]; M = cv2.getRotationMatrix2D((380, 380), math.degrees(rot), 1.); M[:, 2] += c - 380; tx = cv2.warpAffine(s.tex[..., 0].astype(np.float32), M, (W, H), borderValue=1.)[..., None] if tex else 1.; mm = m[..., None]; im[:] = im * (1 - mm) + np.array([112, 110, 106.]) * tx * mm
        if cy > -3000: rock(np.array([cx, cy]), V, s.RR, True, math.degrees(0) * 0 + (lambda n: 0)(0) + s.rot(t))
        for (tt, i0, an, N) in s.fr:   # 欠けた角：重力で落ち、地面で1回はねる
            u = t - tt
            if not 0 <= u < 1.1: continue
            c0 = s.S[i0 - 1]; vtx = max(c0[2], key=lambda v: v[1]); L = 2 * s.RR * math.sin(math.pi / N) * .30; h = math.pi * (1 - 2 / N) / 2; w = u; p = np.array([c0[0], c0[1]]) + vtx * .93 + np.array([s.V * .55 * w, 420 * w - 2300 * w * w])
            if p[1] < 14: p[1] = 14 + abs(math.sin((u - .5) * 6)) * 30 * math.exp(-3 * (u - .5)); 
            a = -7 * u; R_ = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); d = vtx / np.linalg.norm(vtx); o = np.array([-d[1], d[0]]); T_ = np.array([d * L * math.cos(h) * .6, o * L * math.sin(h) - d * L * math.cos(h) * .4, -o * L * math.sin(h) - d * L * math.cos(h) * .4]) @ R_.T; rock(p, T_, L, False)
        return im, g
    def rot(s, t):   # 模様の向き（ころがった角度）
        n = slot(max(t, T0))
        if n >= NS: return -(float(t) - TE) * s.V / s.RR - sum(16 * 2 * math.pi / (j + 3) for j in range(len(PH)))
        k = int(n // 32); N = k + 3; f = ((n - 32 * k) / 2) % 1; kp = 2.3 * (3 / N) ** .8; return -(int((n - 32 * k) // 2) + .5 + .5 * math.sinh(kp * (2 * f - 1)) / math.sinh(kp)) * 2 * math.pi / N - sum(16 * 2 * math.pi / (j + 3) for j in range(k))
def self_ang(N): return -math.pi / 2 + math.pi / N + np.arange(N) * 2 * math.pi / N
def cap(im, t):
    from PIL import Image, ImageDraw
    import trendkit as TK
    nx = min(12, int(slot(max(t, T0)) // 32) + 1); bpm = 60 / (2 * E0 * RHO ** min(NS - 1, max(0, slot(max(t, T0))))); q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); o = Image.new('RGBA', q.size); d = ImageDraw.Draw(o)
    if ROCK and T0 <= t < TE: d.text((W / 2, 190), f"{nx + 2} sides", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 246), f"{nx + 2} Seiten", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    elif T0 <= t < TE: d.text((W / 2, 190), f"{int(round(bpm))} BPM", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 246), f"Round {nx} / 12   ·   Runde {nx} / 12", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    return np.asarray(Image.alpha_composite(q, o).convert('RGB'))
if __name__ == '__main__':
    if sys.argv[1] == 'info': print(TE, END, DUR, RHO, [round(float(tn(32 * k)), 2) for k in range(13)])
    elif sys.argv[1] in ('wav', 'wavR'): wav(sys.argv[2])
    else:
        F = dict(A=FA, C=FC, R=FR)[sys.argv[1]](); fr = lambda t: cap(finish(*F.frame(t)), t)
        if sys.argv[3:4] == ['still']:
            z = np.concatenate([cv2.resize(fr(float(v)), (540, 960), interpolation=cv2.INTER_AREA) for v in sys.argv[4].split(',')], 1); cv2.imwrite(sys.argv[2], z[..., ::-1], [1, 92])
        else:
            p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
            for i in range(int(DUR * 60)): p.stdin.write(cv2.resize(fr(i / 60), (720, 1280), interpolation=cv2.INTER_AREA).tobytes())
            p.stdin.close(); p.wait(); print('done', sys.argv[1])
