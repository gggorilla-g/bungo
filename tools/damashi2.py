# 12/30 持ち主「モデリングの強度あげたい。もう少しリアル路線。オブジェクトを絞った方がいい」→ 物を コンセント・充電器とコード・丸椅子とスマホ に絞り、形と質感を細かくした版
# 雑学チャンネルの見た目の試作その3：正面からは立体の部屋、カメラが回ると薄い板（だまし絵・強制遠近法）
# 1) 立体の部屋を光線追跡で描く（層ごとに1枚） 2) 各層を「正面カメラの視錐を切った板」に貼る
#    → 正面では立体の絵と同じに見え、回ると板だと分かる
# 使い方: python3 tools/damashi.py layers / still / video
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
F = (H / 2) / math.tan(math.radians(23))
OUT = "output/outlet"
f32 = np.float32
def norm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
C0 = np.array([0.10, 0.55, 1.05]); T0 = np.array([-0.02, 0.45, 0.0])
f0 = norm(T0 - C0); r0 = norm(np.cross(f0, (0, 1, 0))); u0 = np.cross(r0, f0)
LKEY = norm((-0.60, 0.80, 0.62)).astype(f32)

# ---------- 立体の部屋 ----------
def box(p, c, b, r=0.0):
    q = np.abs(p - np.array(c, f32)) - (np.array(b, f32) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def cyl(p, c, rad, hh, r=0.0):
    d = p - np.array(c, f32)
    q = np.stack([np.hypot(d[:, 0], d[:, 2]) - (rad - r), np.abs(d[:, 1]) - (hh - r)], 1)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def cap(p, a, b, r):
    a = np.array(a, f32); b = np.array(b, f32); pa = p - a; ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - ba[None] * h[:, None], axis=1) - r
def vnoise(x, y, z=0.0):
    xi, yi = np.floor(x), np.floor(y); xf, yf = x - xi, y - yi
    def h(a, b): return np.modf(np.sin(a * 127.1 + b * 311.7 + z * 74.7) * 43758.5453)[0] % 1.0
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v

OX, OY = -0.10, 0.47                                   # コンセントの中心
SX, SZ, SY = 0.17, 0.34, 0.36                          # 丸椅子の座面の中心と高さ
def outlet(p):
    d = box(p, (OX, OY, .0035), (.035, .060, .0035), .0025)
    d = np.minimum(d, box(p, (OX, OY, .0060), (.0245, .0490, .0060), .0020))
    for cy in (.0225, -.0225):
        for cx in (-.0064, .0064): d = np.maximum(d, -box(p, (OX + cx, OY + cy, .010), (.0011, .0072, .008)))
    return d
def charger(p):
    d = box(p, (OX, OY + .0225, .012 + .020), (.0205, .0205, .020), .0045)
    return np.minimum(d, cyl(p[:, [0, 2, 1]] * np.array((1, 1, 1), f32), (OX, .012 + .020, OY + .0225 - .024), .0042, .006))
def _cr(P, n=26):
    P = np.array(P, float); out = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(P[-2]); return np.array(out, f32)
CAB = _cr([(OX, OY + .06, .03), (OX, OY - .006, .034), (OX + .006, .33, .055), (OX + .04, .262, .12), (SX - .13, .285, SZ - .13), (SX - .075, .362, SZ - .07), (SX - .035, SY + .0165, SZ - .035), (SX, SY + .0165, SZ - .012)])
def cable(p):
    d = np.full(len(p), 9.0, f32)
    for a, b in zip(CAB[:-1], CAB[1:]): d = np.minimum(d, cap(p, a, b, .0026))
    return d
LEGS = [(SX + .10 * math.cos(a), SZ + .10 * math.sin(a), SX + .17 * math.cos(a), SZ + .17 * math.sin(a)) for a in (math.radians(100), math.radians(220), math.radians(340))]
def stool(p):
    d = cyl(p, (SX, SY, SZ), .150, .013, .006)
    for x0, z0, x1, z1 in LEGS: d = np.minimum(d, cap(p, (x0, SY - .012, z0), (x1, 0.012, z1), .0125))
    d = np.minimum(d, cyl(p, (SX, .15, SZ), .135, .006, .003) + 0 * d) if False else d
    return d
PH = math.radians(24); PC, PS = math.cos(PH), math.sin(PH)
def phone(p):
    q = p - np.array((SX + .012, SY + .013 + .0042, SZ + .012), f32)
    q = np.stack([q[:, 0] * PC - q[:, 2] * PS, q[:, 1], q[:, 0] * PS + q[:, 2] * PC], 1)
    return box(q + 0, (0, 0, 0), (.036, .0042, .075), .0036), q
PR = [
 ("wall",    lambda p: p[:, 2], 0, True),
 ("floor",   lambda p: p[:, 1], 0, True),
 ("base",    lambda p: box(p, (0, .036, .0065), (3, .036, .0065), .003), 0, True),
 ("outlet",  outlet, 0, True),
 ("charger", charger, 0, True),
 ("stool",   stool, 1, True),
 ("phone",   lambda p: phone(p)[0], 1, True),
]
NAMES = [x[0] for x in PR]
NL = 2
def sdf(p, layer=None, shadow=False):
    d = np.full(len(p), 9.0, f32)
    for n, fn, L, sh in PR:
        if layer is not None and L != layer: continue
        if shadow and (not sh or n in ("wall", "floor")): continue
        d = np.minimum(d, fn(p).astype(f32))
    return d
def ident(p, layer):
    best = np.full(len(p), 9.0, f32); idx = np.zeros(len(p), np.int32)
    for i, (n, fn, L, sh) in enumerate(PR):
        if L != layer: continue
        d = fn(p).astype(f32); m = d < best; best[m] = d[m]; idx[m] = i
    return idx
def material(p, idx):
    # 色、つや（強さ・鋭さ）、表面のざらつき
    n = len(p); a = np.zeros((n, 3), f32); ks = np.zeros(n, f32); gl = np.full(n, 20, f32); bump = np.zeros(n, f32)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    m = idx == NAMES.index("wall")
    v = vnoise(x[m] * 9, y[m] * 9) * .6 + vnoise(x[m] * 60, y[m] * 60, 3.0) * .4
    a[m] = np.array((0.83, 0.80, 0.74), f32)[None] * (0.97 + 0.04 * v)[:, None]; ks[m] = .03; bump[m] = 1
    m = idx == NAMES.index("floor")
    k = np.floor(x[m] / .095); fr = x[m] / .095 - k; kz = np.floor((z[m] + k * .37) / .9)
    tone = 0.80 + 0.26 * (np.modf(np.sin(k * 12.9 + kz * 78.2) * 43758.5)[0] % 1.0)
    grain = 0.90 + 0.14 * vnoise(x[m] * 220, z[m] * 9, k) + 0.06 * vnoise(x[m] * 700, z[m] * 30, 5.0)
    seam = np.where((fr < .02) | (fr > .98) | (np.abs(((z[m] + k * .37) / .9) % 1.0) < .006), .45, 1.0)
    a[m] = np.array((0.50, 0.34, 0.21), f32)[None] * (tone * grain * seam)[:, None]; ks[m] = .22; gl[m] = 46
    m = idx == NAMES.index("base")
    a[m] = np.array((0.42, 0.29, 0.19), f32)[None] * (0.90 + 0.16 * vnoise(x[m] * 14, y[m] * 300))[:, None]; ks[m] = .18; gl[m] = 40
    m = idx == NAMES.index("outlet"); col = np.tile(np.array((0.93, 0.92, 0.88), f32), (m.sum(), 1))
    col[z[m] < .0112] = np.where(((np.abs(np.abs(x[m] - OX) - .0064) < .0014) & (np.abs(np.abs(y[m] - OY) - .0225) < .0076))[:, None], (0.03, 0.03, 0.03), col)[z[m] < .0112]
    a[m] = col; ks[m] = .45; gl[m] = 70
    m = idx == NAMES.index("charger"); col = np.tile(np.array((0.95, 0.95, 0.94), f32), (m.sum(), 1)); col[y[m] < OY - .0005] = (0.90, 0.90, 0.89); a[m] = col; ks[m] = .55; gl[m] = 90
    m = idx == NAMES.index("stool")
    rr = np.hypot(x[m] - SX - .03, z[m] - SZ + .02)
    ring = 0.93 + 0.07 * np.sin(rr * 300 + 3 * vnoise(x[m] * 30, z[m] * 30)) * (y[m] > SY - .02) + 0.10 * vnoise(x[m] * 40, y[m] * 300, 2.0)
    a[m] = np.array((0.62, 0.45, 0.28), f32)[None] * ring[:, None]; ks[m] = .25; gl[m] = 55
    m = idx == NAMES.index("phone")
    if m.any():
        q = phone(p[m])[1]; col = np.tile(np.array((0.05, 0.05, 0.06), f32), (m.sum(), 1))
        scr = (q[:, 1] > .003) & (np.abs(q[:, 0]) < .0325) & (np.abs(q[:, 2]) < .0715); col[scr] = (0.02, 0.025, 0.03)
        a[m] = col; ks[m] = .9; gl[m] = 160
    return a, ks, gl, bump

def trace(px, py, layer):
    # 画素の位置（小数可）→ 色と当たり。px,py は1次元
    rd = (f0[None] * F + r0[None] * (px - W / 2)[:, None] + u0[None] * (H / 2 - py)[:, None])
    rd = (rd / np.linalg.norm(rd, axis=1, keepdims=True)).astype(f32); ro = C0.astype(f32)
    n = len(px); t = np.zeros(n, f32); hit = np.zeros(n, bool); act = np.arange(n)
    for _ in range(110):
        if len(act) == 0: break
        p = ro[None] + rd[act] * t[act, None]; d = sdf(p, layer)
        h = d < 0.0012; hit[act[h]] = True
        t[act] += np.where(h, 0, d * 0.95)
        act = act[(~h) & (t[act] < 8.0)]
    rgb = np.zeros((n, 3), f32); ids = np.full(n, -1, np.int32); hi = np.where(hit)[0]
    if len(hi) == 0: return rgb, hit, ids
    p = ro[None] + rd[hi] * t[hi, None]; e = 0.0015
    nrm = np.stack([sdf(p + np.array(v, f32) * e) - sdf(p - np.array(v, f32) * e) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], 1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    idx = ident(p, layer); ids[hi] = idx; alb, ks, gl, bump = material(p, idx)
    bm = bump > 0
    if bm.any():                                                        # 壁のこまかい凹凸
        q = p[bm]; e2 = .004
        gx = vnoise((q[:, 0] + e2) * 120, q[:, 1] * 120, 7.0) - vnoise((q[:, 0] - e2) * 120, q[:, 1] * 120, 7.0)
        gy = vnoise(q[:, 0] * 120, (q[:, 1] + e2) * 120, 7.0) - vnoise(q[:, 0] * 120, (q[:, 1] - e2) * 120, 7.0)
        nn = nrm[bm] + np.stack([-gx, -gy, 0 * gx], 1).astype(f32) * .09; nrm[bm] = nn / np.linalg.norm(nn, axis=1, keepdims=True)
    sh = np.ones(len(p), f32); ts = np.full(len(p), 0.02, f32)
    for _ in range(36):
        hgt = sdf(p + nrm * 0.004 + LKEY[None] * ts[:, None], shadow=True)
        sh = np.minimum(sh, np.clip(6.5 * hgt / ts, 0, 1)); ts += np.clip(hgt, 0.012, 0.12)
    # 12/30 持ち主「シャドウがきたないので無しで」→ 落ちる影をやめる（物のきわの暗がりだけ残す）
    sh[:] = 1.0
    occ = np.zeros(len(p), f32)
    for i in range(1, 6):
        hh = 0.035 * i; occ += (hh - np.minimum(sdf(p + nrm * hh), hh)) * (0.62 ** i)
    ao = np.clip(1 - 4.2 * occ, 0, 1)
    dif = np.clip(nrm @ LKEY, 0, 1)
    sky = 0.55 + 0.45 * nrm[:, 1]
    col = alb * (np.array((0.24, 0.27, 0.33), f32)[None] * (ao * sky)[:, None] + np.array((1.16, 1.05, 0.88), f32)[None] * (dif * sh)[:, None] + np.array((0.10, 0.08, 0.06), f32)[None] * ao[:, None])
    vdir = -rd[hi]; hv = LKEY[None] + vdir; hv /= np.linalg.norm(hv, axis=1, keepdims=True)
    spec = np.clip((nrm * hv).sum(1), 0, 1) ** gl * ks * sh * (gl + 8) / 40
    fres = ks * (1 - np.clip((nrm * vdir).sum(1), 0, 1)) ** 4 * (0.25 + 0.5 * ao)
    col = col + (spec * 0.9 + fres * 0.5)[:, None] * np.array((1.0, 0.97, 0.9), f32)[None]
    g = np.clip(col, 0, 1) ** (1 / 2.2)
    # 12/30 持ち主「コントラストだけ強めて」→ 明るい所と暗い所の差を広げる（S字）
    rgb[hi] = np.clip(g + 0.42 * (g - 0.5) * (1 - np.abs(2 * g - 1) * 0.55), 0, 1)
    return rgb, hit, ids

def render_layer(layer):
    yy, xx = np.mgrid[0:H, 0:W]; px = xx.ravel().astype(f32) + .5; py = yy.ravel().astype(f32) + .5
    rgb = np.zeros((H * W, 3), f32); hit = np.zeros(H * W, bool); ids = np.zeros(H * W, np.int32)
    B = 260000
    for s in range(0, H * W, B):
        rgb[s:s + B], hit[s:s + B], ids[s:s + B] = trace(px[s:s + B], py[s:s + B], layer)
    al = hit.astype(f32); I = ids.reshape(H, W)
    # ふちだけ4点で描き直してなめらかにする
    e = np.zeros((H, W), bool)
    e[:, 1:] |= I[:, 1:] != I[:, :-1]; e[:, :-1] |= I[:, 1:] != I[:, :-1]; e[1:] |= I[1:] != I[:-1]; e[:-1] |= I[1:] != I[:-1]
    ei = np.where(e.ravel())[0]
    if len(ei):
        acc = np.zeros((len(ei), 3), f32); aa = np.zeros(len(ei), f32)
        for dx, dy in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)):
            for s in range(0, len(ei), B):
                j = ei[s:s + B]; c, h2, _ = trace(px[j] + dx, py[j] + dy, layer)
                acc[s:s + B] += c * h2[:, None]; aa[s:s + B] += h2
        rgb[ei] = acc / np.maximum(aa, 1e-6)[:, None]; al[ei] = aa / 4
    out = np.dstack([rgb.reshape(H, W, 3), al.reshape(H, W, 1)])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), "RGBA")

DEPTH = {0: None, 1: None, 2: None, 3: None}
def depth_of(layer):
    z = {0: 0.0, 1: SZ}[layer]
    return (np.array([0.0, 0.47, z]) - C0) @ f0

def layers():
    os.makedirs(OUT, exist_ok=True)
    for L in range(NL):
        render_layer(L).save(f"{OUT}/dr_layer{L}.png"); print("layer", L, flush=True)

# ---------- 板に貼って、別のカメラから見る ----------
def coeffs(dst, src):
    A = []; B = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(B, float))
def paste_quad(canvas, tex, pts):
    w, h = tex.size
    canvas.alpha_composite(tex.transform(canvas.size, Image.PERSPECTIVE, tuple(coeffs(pts, [(0, 0), (w, 0), (w, h), (0, h)])), Image.BICUBIC))
def flat(tex, col):
    a = np.asarray(tex).copy(); a[..., 0], a[..., 1], a[..., 2] = col
    return Image.fromarray(a, "RGBA")
def quad_at(d, x0=0, y0=0, x1=W, y1=H):
    P = lambda x, y: C0 + f0 * d + r0 * ((x - W / 2) / F * d) + u0 * ((H / 2 - y) / F * d)
    return [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]

class Cam:
    def __init__(s, th, scale, rise):
        piv = C0 + f0 * 0.90; v = C0 - piv; c, sn = math.cos(th), math.sin(th)
        s.pos = piv + np.array([v[0] * c + v[2] * sn, v[1], -v[0] * sn + v[2] * c]) * scale + np.array([0, rise, 0])
        s.f = norm(piv + np.array([0, rise * .35, 0]) - s.pos) if (th or rise or scale != 1) else f0
        s.r = norm(np.cross(s.f, (0, 1, 0))); s.u = np.cross(s.r, s.f)
    def proj(s, P):
        d = np.asarray(P, float) - s.pos; z = d @ s.f
        return (W / 2 + F * (d @ s.r) / z, H / 2 - F * (d @ s.u) / z)

_L = {}
def tex(L):
    if L not in _L: _L[L] = Image.open(f"{OUT}/dr_layer{L}.png").convert("RGBA")
    return _L[L]
PLY = (188, 160, 118); YF = None
def frame(t):
    T_HOLD, T_MOVE = 1.6, 2.8
    k = min(max((t - T_HOLD) / T_MOVE, 0), 1); k = k * k * (3 - 2 * k)
    cam = Cam(math.radians(62) * k, 1 + .55 * k, .34 * k)
    img = Image.new("RGBA", (W, H), (52, 49, 46, 255)); d = ImageDraw.Draw(img)
    yf = min(p[1] for p in quad_at(depth_of(0)))                       # 奥の板の下の辺の高さ＝スタジオの床
    far = cam.pos + norm(cam.f * np.array([1, 0, 1])) * 200; far[1] = yf
    hz = cam.proj(far)[1]; d.rectangle([0, int(hz), W, H], fill=(84, 79, 73))
    ls = norm((-0.30, -1.0, -0.42))
    items = []
    for L in range(NL):
        tx = tex(L)
        items.append((depth_of(L), L, tx))
    # 影（スタジオの床に落ちる板の影）
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for dd, L, tx in items:
        q = quad_at(dd); fl = [P + ls * ((yf - P[1]) / ls[1]) for P in q]
        small = flat(tx.resize((W // 4, H // 4)), (20, 18, 16))
        try: paste_quad(sh, small, [cam.proj(P) for P in fl])
        except Exception: pass
    sh = sh.filter(ImageFilter.GaussianBlur(10)); a = np.asarray(sh).copy(); a[..., 3] = (a[..., 3] * .42).astype(np.uint8)
    # 舞台裏の床に落ちる板の影もやめる
    for dd, L, tx in sorted(items, key=lambda x: -x[0]):
        if L > 0 and k > 0:
            al = np.asarray(tx)[..., 3]; ys, xs = np.where(al > 128)
            if len(ys):                                                  # 切り抜きを支える棒
                xb = xs[ys > ys.max() - 6].mean() if L != 3 else xs[ys < ys.min() + 6].mean()
                yb = ys.max() - 4
                top = quad_at(dd + .012, xb - 9, yb if L != 3 else 0, xb + 9, yb + 1 if L != 3 else 1)
                a0, b0 = top[0].copy(), top[1].copy(); a1, b1 = a0.copy(), b0.copy(); a1[1] = yf; b1[1] = yf
                if L != 3: d.polygon([cam.proj(a0), cam.proj(b0), cam.proj(b1), cam.proj(a1)], fill=(120, 100, 76))
        edge = flat(tx, PLY)
        for dz in (.016, .008):
            paste_quad(img, edge, [cam.proj(P) for P in quad_at(dd + dz)])
        paste_quad(img, tx, [cam.proj(P) for P in quad_at(dd)])
    # 12/30 持ち主「線の奥行きは出さないと。今ちぎれてる」→ コードだけは板に描かず、壁の充電器から椅子のスマホまで本物の立体の線で張る
    def onboard(P, dd): v = P - C0; return C0 + v * (dd / (v @ f0))
    pts = CAB.astype(float); n = len(pts)
    c0 = onboard(pts[1], depth_of(0)) - pts[1]; c1 = onboard(pts[-1], depth_of(1)) - pts[-1]
    P3 = [pts[i] + c0 * (1 - (i - 1) / (n - 2)) + c1 * ((i - 1) / (n - 2)) for i in range(1, n)]
    ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
    pr = []
    for P in P3:
        dv = P - cam.pos; z = dv @ cam.f; pr.append((2 * (W / 2 + F * (dv @ cam.r) / z), 2 * (H / 2 - F * (dv @ cam.u) / z), 2 * 2 * .0027 * F / z))
    for col, wk, off in (((150, 146, 138), 1.0, 0), ((236, 234, 228), .78, -.10), ((252, 252, 250), .30, -.24)):
        for (x0, y0, w0), (x1, y1, w1) in zip(pr[:-1], pr[1:]):
            w = (w0 + w1) / 2; o = off * w
            do.line([x0 + o, y0 + o, x1 + o, y1 + o], fill=col + (255,), width=max(2, int(round(w * wk))))
        for x0, y0, w0 in pr:
            r = w0 * wk / 2; o = off * w0; do.ellipse([x0 + o - r, y0 + o - r, x0 + o + r, y0 + o + r], fill=col + (255,))
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    return img.convert("RGB")

def work(a):
    i, fps = a; frame(i / fps).save(f"/tmp/dr/f{i:04d}.png"); return i

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "layers": layers()
    elif cmd == "still":
        fs = [frame(t) for t in (0, 2.6, 3.4, 5.0)]
        s = Image.new("RGB", (W * 4 + 90, H), (30, 30, 30))
        for i, f in enumerate(fs): s.paste(f, (i * (W + 30), 0))
        s.resize((1470, 640), Image.LANCZOS).save(f"{OUT}/dr_4frames.jpg", quality=88)
    elif cmd == "video":
        from multiprocessing import Pool
        os.makedirs("/tmp/dr", exist_ok=True); fps = 30; n = int(5.6 * fps)
        with Pool(4) as po:
            for i in po.imap_unordered(work, [(i, fps) for i in range(n)]): pass
        os.system(f"ffmpeg -y -loglevel error -framerate {fps} -i /tmp/dr/f%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p {OUT}/だまし絵_リアル試作.mp4")
