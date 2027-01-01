# canontri.py — 3つ同時に落とすのにカノンになる坂（1/1 持ち主「ちょっとやってみよう」）
#   きまり：1つのすりばちに坂が3本、120度ずつずらして巻いてある。3本とも長さ・傾き・木琴の並びは同じ。違うのは木琴の前の、音の鳴らない板の長さだけ（0・2小節・4小節ぶん）
#   玉は3つ同時に落ち、同じ速さで下り、同時にまん中の穴へ落ちる。鳴らない板の差がそのまま2小節のずれになる＝カノン。玉3つはいつも120度ずつ離れているので、結ぶと正三角形のまま縮む
#   使い方：stills <秒,秒> <頭> / part a b o.mp4
import os, sys, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, chordwood as C, canonroad as R
cv2.setNumThreads(1)
W, H, FPS = 1080, 1920, 60; TK, DUR, MID, NK, ONE = R.TK, R.DUR, R.MID, R.NK, R.ONE; DL = R.ENT[1] - R.ENT[0]; TOT = ONE + 2 * DL; PRE, POST = .55, 1.9
ROUT, RIN, PIT, HT, RB = 492.0, 118.0, 222.0, 190.0, 17.0; EL = math.radians(60); SE, CE = math.sin(EL), math.cos(EL); DD, FF, CYS = 2600.0, 2130.0, 985.0; A0 = -2.2
th = np.linspace(0, 2 * math.pi * (ROUT - RIN) / PIT, 60000); rr = ROUT - PIT * th / (2 * math.pi); CUM = np.concatenate([[0], np.cumsum(np.hypot(np.diff(rr), rr[:-1] * np.diff(th)))]); LT = CUM[-1]; VEL = LT / TOT
def plan(s, arm, off=0.0):
    t = np.interp(s, CUM, th); r = np.interp(s, CUM, rr) + off; a = A0 + t + arm * 2 * math.pi / 3; return r * np.cos(a), r * np.sin(a)
def hgt(s): return HT * (1 - s / LT) + 26
def proj(x, y, z): s = FF / (DD - y * SE - z * CE); return W / 2 + x * s, CYS - (y * CE - z * SE) * s, s
PAL = [np.array(c) for c in [(.76, .58, .39), (.91, .82, .65), (.66, .47, .30), (.84, .71, .52), (.80, .62, .42), (.91, .82, .65)]]; MUTE = np.array((.25, .165, .105)); LIGHT = np.array([-.55, .83])
def make(arm, sa, sb, f0, f1, full, hw, tone, seed, drop=0.0):
    ss = np.linspace(sa, sb, max(2, int((sb - sa) / 12) + 2)); n = len(ss); tone = np.asarray(tone, np.float32); hh = hgt(ss) - drop
    Lx, Lz = plan(ss, arm, hw); Rx, Rz = plan(ss, arm, -hw); ox = np.concatenate([Lx, Rx[::-1]]); oz = np.concatenate([Lz, Rz[::-1]]); oh = np.concatenate([hh, hh[::-1]])
    tx, ty, _ = proj(ox, oh, oz); bx, by, _ = proj(ox, 0 * oh, oz); x0 = int(math.floor(min(tx.min(), bx.min()))) - 2; y0 = int(math.floor(min(ty.min(), by.min()))) - 2; x1 = int(math.ceil(max(tx.max(), bx.max()))) + 3; y1 = int(math.ceil(max(ty.max(), by.max()))) + 3
    w2, h2 = (x1 - x0) * 2, (y1 - y0) * 2; img = np.zeros((h2, w2, 4), np.float32); P = lambda X, Y: np.stack([(X - x0) * 2, (Y - y0) * 2], -1); tp, bp = P(tx, ty), P(bx, by); m = len(ox); walls = []
    for i in range(m):
        if (i == n - 1 and f1 < 1 - 1e-6) or (i == m - 1 and f0 > 1e-6): continue
        j = (i + 1) % m; ex, ez = ox[j] - ox[i], oz[j] - oz[i]; nn = np.array([ez, -ex]) / max(1e-6, math.hypot(ex, ez)); cxm, czm = (ox[i] + ox[j]) / 2, (oz[i] + oz[j]) / 2
        if nn[0] * (cxm - ox.mean()) + nn[1] * (czm - oz.mean()) < 0: nn = -nn
        walls.append((czm, i, j, .30 + .26 * max(0, float(nn @ LIGHT)) + .10 * max(0, nn[1])))
    for czm, i, j, sh in sorted(walls):
        q = np.round(np.array([tp[i], tp[j], bp[j], bp[i]]) * 16).astype(np.int32); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, q, 255, cv2.LINE_8, 4)
        yy = np.arange(h2, dtype=np.float32)[:, None]; ytop = min(tp[i][1], tp[j][1]); ybot = max(bp[i][1], bp[j][1]); gr = 1 - .62 * np.clip((yy - ytop) / max(1, ybot - ytop), 0, 1) ** .7; f = mk > 0
        img[..., :3] = np.where(f[..., None], tone * sh * gr[..., None], img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3])
    bd = T.wood_stack(max(8, int(hw * 2)), max(8, int(full)), 1, seed=seed, gap=0, tones=(tone, tone * .90)); h0 = bd.shape[0]; bd = bd[int(h0 * f0):max(int(h0 * f0) + 2, int(h0 * f1))]; bd = (bd[..., :3] * bd[..., 3:4] + tone * .9 * (1 - bd[..., 3:4])).astype(np.float32); bh, bw = bd.shape[:2]; top = np.zeros((h2, w2), np.float32)
    for i in range(n - 1):
        ya, yb = bh * i / (n - 1), bh * (i + 1) / (n - 1); src = np.float32([[0, ya], [bw, ya], [bw, yb], [0, yb]]); dst = np.float32([tp[i], tp[m - 1 - i], tp[m - 2 - i], tp[i + 1]])
        wp = cv2.warpPerspective(bd, cv2.getPerspectiveTransform(src, dst), (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, np.round(dst * 16).astype(np.int32), 255, cv2.LINE_8, 4); f = mk > 0
        img[..., :3] = np.where(f[..., None], wp, img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3]); top = np.where(f, 1, top)
    img[..., :3] *= img[..., 3:4]; return float(plan((sa + sb) / 2, arm)[1]), x0, y0, cv2.resize(img, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA), cv2.resize(top, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA)
TR = []   # (z, x0, y0, 絵, 上面, 坂, 板。鳴らない板は -1)
for arm in range(3):
    def strip(sa, sb, k, hw, tone, seed, drop=0.0):
        n = max(1, int(math.ceil((sb - sa) / 30)))
        for j in range(n): TR.append(make(arm, sa + (sb - sa) * j / n, sa + (sb - sa) * (j + 1) / n, j / n, (j + 1) / n, sb - sa, hw, tone, seed, drop) + (arm, k))
    o = VEL * DL * arm
    if arm > 0: strip(0, o - 4, -1, 17, MUTE, 50 + arm, 5)
    for k in range(NK): u = min(1, max(0, (MID[k] - 55) / 31)); strip(o + VEL * TK[k], o + VEL * TK[k + 1] - 4, k, 31 * 2 ** (-(MID[k] - 71) / 60), PAL[int(TK[k] / DL + 1e-6) % len(PAL)] * (.86 + .18 * u), 200 + k)
    if arm < 2: strip(o + VEL * ONE, LT, -1, 17, MUTE, 60 + arm, 5)
BCOL = [C.col(0), C.col(4.5), C.col(9)]; SPR = [T.sprite(c, 26) for c in BCOL]; GL = T.glow(30); LCOL = np.array([1.0, .93, .80], np.float32)
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); dd_ = np.hypot((xx_ - W / 2) / 800, (yy_ - CYS) / 1050); BG = (np.array([.17, .115, .08], np.float32) * (np.clip(1.08 - dd_, .18, 1) ** 1.7)[..., None]).astype(np.float32)
_h = np.stack([(lambda q: (q[0], q[1]))(proj(96 * math.cos(a), 0, 96 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 73)[:-1]]); _m = np.zeros((H, W), np.uint8); cv2.fillPoly(_m, [np.round(_h * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); _m = cv2.GaussianBlur(_m.astype(np.float32) / 255, (0, 0), 2)[..., None]; BG = BG * (1 - _m) + np.array([.012, .008, .006], np.float32) * _m   # まん中の穴
def over(buf, x0, y0, p):
    h, w = p.shape[:2]; a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if c > a and d > b: s = p[b - y0:d - y0, a - x0:c - x0]; q = buf[b:d, a:c]; q *= 1 - s[..., 3:4]; q += s[..., :3]
def ball(t, arm):   # t＝同時に着地した瞬間から。鳴らない板の上はころがる。木琴の上は板ごとに跳ねる。(x, 底の高さ, z, 濃さ, 当たってからの秒, 床の高さ)
    if t < 0: x, z = plan(0., arm); return float(x), hgt(0) + .5 * 2400 * t * t, float(z), 1., 9., hgt(0)
    if t >= TOT:
        e = t - TOT; x, z = plan(LT, arm); x2, z2 = plan(LT - 8, arm); v = np.array([x - x2, z - z2]) / 8 * VEL; f = math.exp(-e * 2.2); return float(x * f + v[0] * e * f), hgt(LT) - 5 - .5 * 900 * e * e, float(z * f + v[1] * e * f), max(0., min(1., 1 - (e - .30) / .25)), 9., None
    s = VEL * t; x, z = plan(s, arm); tau = t - DL * arm
    if tau < 0 or tau >= ONE: return float(x), hgt(s) - 5, float(z), 1., 9., hgt(s) - 5
    k = min(NK - 1, int(np.searchsorted(TK, tau + 1e-9, 'right')) - 1); e = tau - TK[k]; D = DUR[k]; return float(x), hgt(s) + .5 * 900 * e * (D - e), float(z), 1., e, hgt(s)
def frame(fi):
    t = fi / FPS - PRE; buf = BG.copy(); items = [(q[0], 0, i) for i, q in enumerate(TR)]; B = [ball(t, a) for a in range(3)]; lit = {}; dip = {}
    for a in range(3):
        tau = t - DL * a; ee = tau - TK[:NK]
        for k in np.nonzero((ee >= 0) & (ee < .9))[0]: lit[(a, k)] = .46 * math.exp(-ee[k] / .22); dip[(a, k)] = 11 * math.exp(-ee[k] / .13) * math.cos(2 * math.pi * ee[k] / .26)
        x, y, z, al, e, gh = B[a]
        if al > 0: items.append((z + 24, 1, a))
    al = min(1, max(0, t / .4)) * min(b[3] for b in B)
    if al > 0:
        for a in range(3):
            A, D = B[a], B[(a + 1) % 3]; pa, pb = np.array([A[0], A[1] + RB, A[2]]), np.array([D[0], D[1] + RB, D[2]])
            for i in range(18): q0, q1 = pa + (pb - pa) * i / 18, pa + (pb - pa) * (i + 1) / 18; items.append((float((q0[2] + q1[2]) / 2) + 24, 2, (proj(*q0)[:2], proj(*q1)[:2])))
    for key, kind, d in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == 0:
            _, x0, y0, p, tm, a, k = TR[d]; dy = dip.get((a, k), 0) * CE * .8
            if abs(dy) > .03: iy = int(math.floor(dy)); M = np.float32([[1, 0, 0], [0, 1, dy - iy]]); y0 += iy; h, w = tm.shape; p = cv2.warpAffine(p, M, (w, h + 1)); tm = cv2.warpAffine(tm, M, (w, h + 1))
            over(buf, x0, y0, p); v = lit.get((a, k), 0)
            if v > .01: c = np.array(BCOL[a], np.float32) / 255; h, w = tm.shape; ya, xa = max(0, y0), max(0, x0); r = buf[ya:y0 + h, xa:x0 + w]; mm = tm[ya - y0:, xa - x0:][:r.shape[0], :r.shape[1]]; r[:] = 1 - (1 - r) * (1 - (mm * v)[..., None] * c)
        elif kind == 2:
            (ax, ay), (bx, by) = d; x0, y0 = max(0, int(min(ax, bx)) - 4), max(0, int(min(ay, by)) - 4); x1, y1 = min(W, int(max(ax, bx)) + 5), min(H, int(max(ay, by)) + 5)
            if x1 > x0 and y1 > y0: m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.line(m, (int((ax - x0) * 16), int((ay - y0) * 16)), (int((bx - x0) * 16), int((by - y0) * 16)), 255, 2, cv2.LINE_AA, 4); f = (m.astype(np.float32) / 255 * al * .6)[..., None]; r = buf[y0:y1, x0:x1]; r[:] = r * (1 - f) + LCOL * f
        else:
            x, y, z, al2, e, gh = B[d]; X, Y, s = proj(x, y + RB, z)
            if gh is not None: gx, gy, gs = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 3 + hh * .06, gy + 2, (12 + hh * .09) * gs, .46 / (1 + hh / 45))
            sz = max(4, int(round(SPR[d].shape[0] * s * RB / 26))); sp = cv2.resize(SPR[d], (sz, sz), interpolation=cv2.INTER_AREA)
            if e < .2: q = 1 - .15 * math.exp(-e / .045); sp = C.squash(sp, q); Y += sz * (1 - q) * .3
            T.blit(buf, sp, X, Y, al2)
    return T.to_frame(np.clip(buf, 0, 1), lambda dr: None, grain=fi)
NF = int((PRE + TOT + POST) * FPS)
if __name__ == "__main__":
    c = sys.argv[1]; print('ONE', ONE, 'DL', DL, 'TOT', TOT, 'VEL', round(VEL, 1), 'LT', round(LT), 'NK', NK, 'NF', NF, 'MID', list(MID))
    if c == "stills": [cv2.imwrite(f"{sys.argv[3]}{n:02d}.jpg", cv2.resize(frame(round((float(q) + PRE) * FPS)), (720, 1280), interpolation=cv2.INTER_AREA)[..., ::-1]) for n, q in enumerate(sys.argv[2].split(","))]
    if c == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17" if os.environ.get("FULL") else "20", *([] if os.environ.get("FULL") else ["-vf", "scale=720:1280:flags=area"]), "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), min(NF, int(sys.argv[3]))): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print('done')
