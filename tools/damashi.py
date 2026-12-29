# 雑学チャンネルの見た目の試作その2：正面からは立体の部屋、カメラが回ると薄い板（だまし絵・強制遠近法）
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
C0 = np.array([0.06, 0.80, 2.40]); T0 = np.array([0.0, 0.70, 0.0])
f0 = norm(T0 - C0); r0 = norm(np.cross(f0, (0, 1, 0))); u0 = np.cross(r0, f0)
LKEY = norm((-0.55, 0.85, 0.70)).astype(f32)

# ---------- 立体の部屋 ----------
def box(p, c, b, r=0.0):
    q = np.abs(p - np.array(c, f32)) - (np.array(b, f32) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def cyl(p, c, rad, hh, r=0.0):
    d = p - np.array(c, f32)
    q = np.stack([np.hypot(d[:, 0], d[:, 2]) - (rad - r), np.abs(d[:, 1]) - (hh - r)], 1)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def sph(p, c, rad): return np.linalg.norm(p - np.array(c, f32), axis=1) - rad

LEAF = [(-.40, .40, .25, .13), (-.47, .52, .27, .11), (-.33, .53, .23, .11), (-.40, .64, .25, .12), (-.44, .30, .30, .09), (-.34, .34, .20, .09)]
# (名前, 距離の式, 層, 影を落とすか)
PR = [
 ("wall",   lambda p: p[:, 2], 0, True),
 ("floor",  lambda p: p[:, 1], 0, True),
 ("base",   lambda p: box(p, (0, .045, .012), (3, .045, .012), .004), 0, True),
 ("rail",   lambda p: box(p, (0, .93, .014), (3, .022, .014), .005), 0, True),
 ("outlet", lambda p: box(p, (-.10, .42, .008), (.060, .095, .008), .006), 0, True),
 ("frame",  lambda p: box(p, (.20, 1.40, .014), (.21, .16, .014), .004), 0, True),
 ("pot",    lambda p: cyl(p, (-.40, .11, .25), .085, .11, .01), 1, True),
 ("leaf",   lambda p: np.min(np.stack([sph(p, c[:3], c[3]) for c in LEAF]), 0), 1, True),
 ("top",    lambda p: cyl(p, (.31, .62, .95), .20, .013, .006), 2, True),
 ("stem",   lambda p: cyl(p, (.31, .31, .95), .02, .30), 2, True),
 ("foot",   lambda p: cyl(p, (.31, .012, .95), .13, .012, .004), 2, True),
 ("cup",    lambda p: cyl(p, (.23, .675, .99), .038, .042, .006), 2, True),
 ("phone",  lambda p: box(p, (.38, .639, .90), (.036, .006, .072), .005), 2, True),
 ("shade",  lambda p: cyl(p, (.02, 1.27, .95), .085, .05, .01), 3, False),
 ("cord",   lambda p: cyl(p, (.02, 1.80, .95), .004, .50), 3, False),
]
NAMES = [x[0] for x in PR]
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
def hash1(x): return np.modf(np.sin(x * 127.1) * 43758.5453)[0] % 1.0
def albedo(p, idx):
    a = np.zeros((len(p), 3), f32); x, y, z = p[:, 0], p[:, 1], p[:, 2]
    def put(name, col): a[idx == NAMES.index(name)] = col
    m = idx == NAMES.index("wall"); a[m] = np.where((y[m] < .93)[:, None], (0.34, 0.45, 0.42), (0.86, 0.82, 0.74))
    m = idx == NAMES.index("floor")
    k = np.floor(x[m] / .14); fr = x[m] / .14 - k
    tone = 0.82 + 0.22 * hash1(k); seam = np.where((fr < .035) | (fr > .965), .62, 1.0)
    a[m] = np.array((0.56, 0.40, 0.27), f32)[None] * (tone * seam)[:, None]
    put("base", (0.80, 0.76, 0.68)); put("rail", (0.80, 0.76, 0.68))
    m = idx == NAMES.index("outlet"); lx, ly = x[m] + .10, y[m] - .42; col = np.tile(np.array((0.95, 0.94, 0.90), f32), (m.sum(), 1))
    for cy in (.042, -.042):
        col[(np.abs(lx) < .040) & (np.abs(ly - cy) < .030)] = (0.88, 0.87, 0.82)
        for cx in (-.014, .014): col[(np.abs(lx - cx) < .0038) & (np.abs(ly - cy) < .015)] = (0.08, 0.08, 0.08)
    a[m] = col
    m = idx == NAMES.index("frame"); lx, ly = x[m] - .20, y[m] - 1.40; col = np.tile(np.array((0.28, 0.20, 0.14), f32), (m.sum(), 1))
    inn = (np.abs(lx) < .18) & (np.abs(ly) < .13); col[inn] = (0.90, 0.86, 0.76)
    col[inn & (ly < -.03)] = (0.72, 0.50, 0.30); col[inn & (np.hypot(lx - .06, ly - .04) < .045)] = (0.78, 0.36, 0.26)
    a[m] = col
    put("pot", (0.70, 0.42, 0.30)); put("leaf", (0.24, 0.44, 0.29)); put("top", (0.36, 0.25, 0.17)); put("stem", (0.14, 0.14, 0.15)); put("foot", (0.14, 0.14, 0.15))
    m = idx == NAMES.index("cup"); col = np.tile(np.array((0.94, 0.93, 0.89), f32), (m.sum(), 1))
    col[(y[m] > .713) & (np.hypot(x[m] - .23, z[m] - .99) < .031)] = (0.22, 0.13, 0.08); a[m] = col
    m = idx == NAMES.index("phone"); col = np.tile(np.array((0.07, 0.07, 0.09), f32), (m.sum(), 1))
    col[(y[m] > .643) & (np.abs(x[m] - .38) < .031) & (np.abs(z[m] - .90) < .066)] = (0.16, 0.18, 0.22); a[m] = col
    put("shade", (0.82, 0.62, 0.20)); put("cord", (0.10, 0.10, 0.10))
    return a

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
    idx = ident(p, layer); ids[hi] = idx; alb = albedo(p, idx)
    sh = np.ones(len(p), f32); ts = np.full(len(p), 0.02, f32)
    for _ in range(36):
        hgt = sdf(p + nrm * 0.004 + LKEY[None] * ts[:, None], shadow=True)
        sh = np.minimum(sh, np.clip(9.0 * hgt / ts, 0, 1)); ts += np.clip(hgt, 0.012, 0.12)
    occ = np.zeros(len(p), f32)
    for i in range(1, 6):
        hh = 0.035 * i; occ += (hh - np.minimum(sdf(p + nrm * hh), hh)) * (0.62 ** i)
    ao = np.clip(1 - 4.2 * occ, 0, 1)
    dif = np.clip(nrm @ LKEY, 0, 1)
    sky = 0.55 + 0.45 * nrm[:, 1]
    col = alb * (np.array((0.22, 0.25, 0.31), f32)[None] * (ao * sky)[:, None] + np.array((1.14, 1.04, 0.87), f32)[None] * (dif * sh)[:, None] + np.array((0.10, 0.08, 0.06), f32)[None] * ao[:, None])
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
    z = {0: 0.0, 1: 0.25, 2: 0.95, 3: 0.93}[layer]
    return (np.array([0.0, 0.7, z]) - C0) @ f0

def layers():
    os.makedirs(OUT, exist_ok=True)
    for L in range(4):
        render_layer(L).save(f"{OUT}/dm_layer{L}.png"); print("layer", L, flush=True)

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
        piv = C0 + f0 * 2.0; v = C0 - piv; c, sn = math.cos(th), math.sin(th)
        s.pos = piv + np.array([v[0] * c + v[2] * sn, v[1], -v[0] * sn + v[2] * c]) * scale + np.array([0, rise, 0])
        s.f = norm(piv + np.array([0, rise * .35, 0]) - s.pos) if (th or rise or scale != 1) else f0
        s.r = norm(np.cross(s.f, (0, 1, 0))); s.u = np.cross(s.r, s.f)
    def proj(s, P):
        d = np.asarray(P, float) - s.pos; z = d @ s.f
        return (W / 2 + F * (d @ s.r) / z, H / 2 - F * (d @ s.u) / z)

_L = {}
def tex(L):
    if L not in _L: _L[L] = Image.open(f"{OUT}/dm_layer{L}.png").convert("RGBA")
    return _L[L]
PLY = (188, 160, 118); YF = None
def frame(t):
    T_HOLD, T_MOVE = 1.6, 2.8
    k = min(max((t - T_HOLD) / T_MOVE, 0), 1); k = k * k * (3 - 2 * k)
    cam = Cam(math.radians(64) * k, 1 + .42 * k, .55 * k)
    img = Image.new("RGBA", (W, H), (52, 49, 46, 255)); d = ImageDraw.Draw(img)
    yf = min(p[1] for p in quad_at(depth_of(0)))                       # 奥の板の下の辺の高さ＝スタジオの床
    far = cam.pos + norm(cam.f * np.array([1, 0, 1])) * 200; far[1] = yf
    hz = cam.proj(far)[1]; d.rectangle([0, int(hz), W, H], fill=(84, 79, 73))
    ls = norm((-0.30, -1.0, -0.42))
    items = []
    for L in range(4):
        tx = tex(L)
        if L == 3:
            ang = 3.2 * math.sin(2 * math.pi * t / 2.3); tx = tx.rotate(ang, Image.BICUBIC, center=(W * .49, -400))
        items.append((depth_of(L), L, tx))
    # 影（スタジオの床に落ちる板の影）
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for dd, L, tx in items:
        q = quad_at(dd); fl = [P + ls * ((yf - P[1]) / ls[1]) for P in q]
        small = flat(tx.resize((W // 4, H // 4)), (20, 18, 16))
        try: paste_quad(sh, small, [cam.proj(P) for P in fl])
        except Exception: pass
    sh = sh.filter(ImageFilter.GaussianBlur(10)); a = np.asarray(sh).copy(); a[..., 3] = (a[..., 3] * .42).astype(np.uint8)
    if k > 0: img.alpha_composite(Image.fromarray(a, "RGBA"))
    for dd, L, tx in sorted(items, key=lambda x: -x[0]):
        if L > 0 and k > 0:
            al = np.asarray(tx)[..., 3]; ys, xs = np.where(al > 128)
            if len(ys):                                                  # 切り抜きを支える棒
                xb = xs[ys > ys.max() - 6].mean() if L != 3 else xs[ys < ys.min() + 6].mean()
                yb = ys.max() - 4
                top = quad_at(dd + .02, xb - 9, yb if L != 3 else 0, xb + 9, yb + 1 if L != 3 else 1)
                a0, b0 = top[0].copy(), top[1].copy(); a1, b1 = a0.copy(), b0.copy(); a1[1] = yf; b1[1] = yf
                if L != 3: d.polygon([cam.proj(a0), cam.proj(b0), cam.proj(b1), cam.proj(a1)], fill=(120, 100, 76))
        edge = flat(tx, PLY)
        for dz in (.030, .015):
            paste_quad(img, edge, [cam.proj(P) for P in quad_at(dd + dz)])
        paste_quad(img, tx, [cam.proj(P) for P in quad_at(dd)])
    return img.convert("RGB")

def work(a):
    i, fps = a; frame(i / fps).save(f"/tmp/dm/f{i:04d}.png"); return i

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "layers": layers()
    elif cmd == "still":
        fs = [frame(t) for t in (0, 2.6, 3.4, 5.0)]
        s = Image.new("RGB", (W * 4 + 90, H), (30, 30, 30))
        for i, f in enumerate(fs): s.paste(f, (i * (W + 30), 0))
        s.resize((1470, 640), Image.LANCZOS).save(f"{OUT}/dm_4frames.jpg", quality=88)
    elif cmd == "video":
        from multiprocessing import Pool
        os.makedirs("/tmp/dm", exist_ok=True); fps = 30; n = int(5.6 * fps)
        with Pool(4) as po:
            for i in po.imap_unordered(work, [(i, fps) for i in range(n)]): pass
        os.system(f"ffmpeg -y -loglevel error -framerate {fps} -i /tmp/dm/f%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p {OUT}/だまし絵_試作.mp4")
