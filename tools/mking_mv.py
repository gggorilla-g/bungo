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
def slot(t): return math.log(max(1e-9, 1 - (t - T0) * (1 - RHO) / E0)) / math.log(RHO) if t < TE else NS + (t - TE) / E1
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
class FA:
    def __init__(s):
        T = math.radians(60); R0 = 5.0; s.r = lambda n: R0 * RHO ** n; z = lambda r: -2.7 * (1 / np.maximum(r, .25) ** .8 - 1 / R0 ** .8); s.z = z; s.C = lambda P: MS.cam(P, T, 15, 1440, 1060); s.ang = lambda n: 2 * math.pi * n / 32 - math.pi / 2
        im = MS.bg(540, 1100, 1250); th = np.linspace(0, 2 * math.pi, 241); rr = 5.25 * (.42 / 5.25) ** np.linspace(0, 1, 40); Q = []
        for k in range(39):
            for j in range(240):
                a, b = th[j], th[j + 1]; q = np.array([[r * math.cos(x), r * math.sin(x), z(r)] for r, x in ((rr[k], a), (rr[k], b), (rr[k + 1], b), (rr[k + 1], a))]); Q.append((-q[:, 1].mean() if False else k, q, k, (a + b) / 2))
        for _, q, k, a in Q: p, _ = s.C(q); n = .5 + .5 * math.cos(a + math.pi / 2 - .5); MS.poly(im, p, np.array([52, 44, 41.]) * ((.32 + .68 * n * n) * (1 - .8 * k / 39) + .06))
        c, _ = s.C(np.array([[.42 * math.cos(x), .42 * math.sin(x), z(.42)] for x in th])); MS.poly(im, c, (4, 4, 5))
        lit = im.copy(); s.id = np.full((H, W), -1, np.int32); s.dark = im
        dk = im.copy(); order = []
        for i, (n, m) in enumerate(NOTES):
            a = s.ang(n); order.append((s.r(n) * math.sin(a), i))
        s.top = {}
        for _, i in sorted(order):
            n, m = NOTES[i]; ro, ri = s.r(n - 0) * 1.0, s.r(n + 32); w = ro - ri; ro, ri = ro - w * .08, ri + w * .08; a = s.ang(n); d = 2 * math.pi / 32 * .80; h = .04 + .30 * (m - 54) / 41 * (ro / 5) ** .7; cor = [(ro, a - d / 2), (ro, a + d / 2), (ri, a + d / 2), (ri, a - d / 2)]
            b = np.array([[r * math.cos(x), r * math.sin(x), z(r)] for r, x in cor]); t_ = b + [0, 0, h]; c = PC(m); s.top[n] = h
            for f in sorted([[0, 1], [1, 2], [2, 3], [3, 0]], key=lambda f: b[f][:, 1].mean())[2:]:
                p = s.C(np.array([b[f[0]], b[f[1]], t_[f[1]], t_[f[0]]]))[0]; MS.poly(lit, p, c * .42); MS.poly(dk, p, c * .10 + 5); cv2.fillPoly(s.id, [np.round(p).astype(np.int32)], i)
            p = s.C(t_)[0]; MS.poly(lit, p, c); MS.poly(dk, p, c * .24 + 7); cv2.fillPoly(s.id, [np.round(p).astype(np.int32)], i)
        s.lit, s.dk = lit, dk; s.nt = np.array([float(tn(n)) for n, _ in NOTES])
    def pos(s, t):
        n = slot(t); 
        if t >= TE: u = t - TE; r = s.r(NS) * max(0, 1 - (u / (END - TE)) ** 1.6) ** .8; a = s.ang(NS) + 2 * math.pi / 32 * (u / E1); r = max(r, .12); return r, a, s.z(r) - (3 * (max(0, u - (END - TE) + .12)) if 1 else 0) + .3 * r / 1.5
        r = (s.r(n) + s.r(n + 32)) / 2; f = n % 1; hop = .30 * (r / 5) ** .8 * 4 * f * (1 - f); return r, s.ang(n), s.z(r) + s.top.get(int(n), .15) + .20 * (r / 5) ** .6 + hop + .04
    def frame(s, t):
        e = np.zeros(len(NOTES) + 1); fl = np.zeros(len(NOTES) + 1); on = t >= s.nt; e[:-1][on] = 1; fl[:-1][on] = np.exp(-(t - s.nt[on]) / .20)
        M = e[s.id][..., None]; F = fl[s.id][..., None].astype(np.float32); im = (s.dk * (1 - M) + s.lit * M).astype(np.float32); g = s.lit.astype(np.float32) * (F * 1.1 + M.astype(np.float32) * .07); im += s.lit * F * .8
        P = [s.C(np.array([[r * math.cos(a), r * math.sin(a), z]]))[0][0] for r, a, z in (s.pos(max(0, t - j * .006)) for j in range(34))] if t > T0 else []
        for j in range(len(P) - 1, 0, -1): q = (1 - j / 34) ** 2; cv2.line(im, tuple(int(v * 16) for v in P[j]), tuple(int(v * 16) for v in P[j - 1]), tuple(float(v) for v in np.array([255, 214, 150]) * q * .8 + 30), 2, cv2.LINE_AA, 4) if q > .15 else None
        r, a, z = s.pos(max(t, T0)); p, dd = s.C(np.array([[r * math.cos(a), r * math.sin(a), z]])); 
        if t < END: ball(im, g, p[0][0], p[0][1], 300 / dd[0] * (.62 + .38 * min(1, r / 5)))
        return im, g
class FC:
    def __init__(s): s.nt = {n: m for n, m in NOTES}; s.G0 = 330.; s.VY = 52 / E0; s.gap = lambda n: s.G0 * RHO ** n; s.y = lambda n: s.VY * (float(tn(n)) - T0); s.yb = 0; s.base = np.zeros((H, W, 3), np.float32) + np.array([27, 23, 25], np.float32); s.R = 17
    def gy(s, y): return s.G0 * max(0, 1 - y / (s.VY * E0 / (1 - RHO)))
    def frame(s, t):
        n = slot(max(t, T0)); yb = s.VY * (max(t, T0) - T0) if t < TE else s.y(NS); cam = yb - 860; im = s.base.copy(); g = np.zeros_like(im); Y = np.arange(-20, H + 21, 20.); gp = np.array([s.gy(max(0, v + cam)) if v + cam > 0 else s.G0 * (1 - (v + cam) / (s.VY * E0 / (1 - RHO))) for v in Y]); L = np.stack([540 - gp - s.R, Y], 1); Rr = np.stack([540 + gp + s.R, Y], 1)
        ins = np.concatenate([L, Rr[::-1]]); MS.poly(im, ins, (17, 14, 15)); yy = 860
        for sgn, E in ((-1, L), (1, Rr)):
            for q in range(7): cv2.polylines(im, [np.round((E + [sgn * (4 + q * 9), 0]) * 16).astype(np.int32)], False, tuple(float(v) for v in np.array([84, 64, 50]) * .60 ** q + [27, 23, 25]), 10, cv2.LINE_AA, 4)
        k0 = max(0, int(n) - 24); k1 = min(NS, int(n) + 34)
        for j in range(k0, k1):
            m = s.nt.get(j); y = s.y(j) - cam
            if m is None or not -20 < y < H + 20: continue
            sg = 1 if j % 2 else -1; x = 540 + sg * (s.gap(j) + s.R); ln = 24 + 150 * (m - 54) / 41 ; hh = max(9, 30 * RHO ** (j * .8)); q = np.array([[x, y - hh / 2], [x + sg * ln, y - hh / 2], [x + sg * ln, y + hh / 2], [x, y + hh / 2]]); c = PC(m); a = t - float(tn(j)); f = math.exp(-a / .18) if a >= 0 else 0; e = .30 if a < 0 else .85 + .9 * f; MS.poly(im, q, c * e)
            if a >= 0: MS.poly(g, q, c * (.12 + 1.3 * f))
        def pt(u): j = int(u); f = u - j; a = (1 if j % 2 else -1) * s.gap(j); b = -(1 if j % 2 else -1) * s.gap(j + 1); return 540 + a + (b - a) * f, s.y(u) - cam
        if t >= T0:
            un = min(n, NS); ks = [un] + [j for j in range(int(un), max(-1, int(un) - 22), -1)]
            for a, b in zip(ks, ks[1:]):
                p, q = pt(a), pt(b); w = max(0, 1 - (un - b) / 20) ** 1.3; cv2.line(im, tuple(int(v * 16) for v in p), tuple(int(v * 16) for v in q), tuple(float(v) for v in np.array([255, 214, 150]) * w * .85 + [17, 14, 15]), 2, cv2.LINE_AA, 4)
                if un - b < 4: cv2.line(g, tuple(int(v) for v in p), tuple(int(v) for v in q), tuple(float(v) for v in np.array([255, 200, 130]) * w * .4), 4, cv2.LINE_AA)
        if t < TE: x, y = pt(max(0, n))
        else: u = t - TE; x, y0 = pt(NS); x += (540 - x) * min(1, u / .3); y = y0 + 120 * u + 900 * max(0, u - 1.4) ** 2 * 1.2
        ball(im, g, x, y, s.R); return im, g
def cap(im, t):
    from PIL import Image, ImageDraw
    import trendkit as TK
    nx = min(12, int(slot(max(t, T0)) // 32) + 1); bpm = 60 / (2 * E0 * RHO ** min(NS - 1, max(0, slot(max(t, T0))))); q = Image.fromarray(im.astype(np.uint8)).convert('RGBA'); o = Image.new('RGBA', q.size); d = ImageDraw.Draw(o)
    if t < TE: d.text((W / 2, 190), f"{int(round(bpm))} BPM", font=TK.fnt(58), fill=(250, 244, 232, 240), anchor='mm'); d.text((W / 2, 246), f"Round {nx} / 12   ·   Runde {nx} / 12", font=TK.fnt(28, False), fill=(250, 244, 232, 170), anchor='mm')
    return np.asarray(Image.alpha_composite(q, o).convert('RGB'))
if __name__ == '__main__':
    if sys.argv[1] == 'info': print(TE, END, DUR, RHO, [round(float(tn(32 * k)), 2) for k in range(13)])
    elif sys.argv[1] == 'wav': wav(sys.argv[2])
    else:
        F = FA() if sys.argv[1] == 'A' else FC(); fr = lambda t: cap(finish(*F.frame(t)), t)
        if sys.argv[3:4] == ['still']:
            z = np.concatenate([cv2.resize(fr(float(v)), (540, 960), interpolation=cv2.INTER_AREA) for v in sys.argv[4].split(',')], 1); cv2.imwrite(sys.argv[2], z[..., ::-1], [1, 92])
        else:
            p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
            for i in range(int(DUR * 60)): p.stdin.write(cv2.resize(fr(i / 60), (720, 1280), interpolation=cv2.INTER_AREA).tobytes())
            p.stdin.close(); p.wait(); print('done', sys.argv[1])
