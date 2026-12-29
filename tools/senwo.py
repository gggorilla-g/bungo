# 雑学チャンネルの見た目の試作その4：線をたどる（全部が本物の立体。カメラは電気の通り道を追う）
# スマホ → コード → 充電器 → 差し込み口の穴 → 壁の中の電線 → 壁の外の電気メーター
# 12/30 持ち主「2Dカメラはやめましょう」「（線をたどる案で）お願い」。落ちる影は入れない（「シャドウがきたないので無しで」）
# 使い方: python3 tools/senwo.py still / part A B out.mp4 / video
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RW, RH = 720, 1280
FPS = 24; DUR = 10.0; NF = int(DUR * FPS)
F = (RH / 2) / math.tan(math.radians(23))
OUT = "output/outlet"
f32 = np.float32
def norm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

def box(p, c, b, r=0.0):
    q = np.abs(p - np.array(c, f32)) - (np.array(b, f32) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def cyl(p, c, rad, hh, r=0.0):
    d = p - np.array(c, f32)
    q = np.stack([np.hypot(d[:, 0], d[:, 2]) - (rad - r), np.abs(d[:, 1]) - (hh - r)], 1)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
def cylz(p, c, rad, hh):
    d = p - np.array(c, f32)
    q = np.stack([np.hypot(d[:, 0], d[:, 1]) - rad, np.abs(d[:, 2]) - hh], 1)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0)
def cap(p, a, b, r):
    pa = p - a; ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - ba[None] * h[:, None], axis=1) - r
def vnoise(x, y, z=0.0):
    xi, yi = np.floor(x), np.floor(y); xf, yf = x - xi, y - yi
    def h(a, b): return np.modf(np.sin(a * 127.1 + b * 311.7 + z * 74.7) * 43758.5453)[0] % 1.0
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v
def _cr(P, per=5):
    P = np.array(P, float); out = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, per, endpoint=False):
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(P[-2]); return np.array(out, f32)
class Chain:                                            # つながった丸い線（まわりの箱の外では計算を省く）
    def __init__(s, pts, r): s.p = np.array(pts, f32); s.r = r; s.lo = s.p.min(0) - r - .03; s.hi = s.p.max(0) + r + .03
    def __call__(s, p):
        c = (s.lo + s.hi) / 2; b = (s.hi - s.lo) / 2
        d = box(p, c, b).astype(f32); near = d < .02
        if near.any():
            q = p[near]; dd = np.full(len(q), 9.0, f32)
            for a, b2 in zip(s.p[:-1], s.p[1:]): dd = np.minimum(dd, cap(q, a, b2, s.r))
            d[near] = dd
        else: d = d + .02
        d[~near] += .02
        return d

OX, OY = -0.10, 0.47
SX, SZ, SY = 0.17, 0.34, 0.36
ZF, ZB = -0.012, -0.088                                  # 壁の中の空洞（手前の板の裏、奥の板の表）
ZE = -0.100                                              # 外壁の面
HX, HY = OX + .12, 1.02                                  # 電線が外へ出る穴
MX, MY = HX + .40, HY + .20                              # 電気メーター
CAB = _cr([(OX, OY + .06, .03), (OX, OY - .006, .034), (OX + .006, .33, .055), (OX + .04, .262, .12), (SX - .13, .285, SZ - .13), (SX - .075, .362, SZ - .07), (SX - .035, SY + .0165, SZ - .035), (SX, SY + .0165, SZ - .012)])
cable = Chain(CAB, .0027)
WIRE = _cr([(OX, OY - .1, -.045), (OX, OY + .05, -.045), (OX, OY + .28, -.05), (OX + .005, HY - .10, -.052), (OX + .06, HY - .015, -.058), (HX, HY, -.075), (HX, HY, ZE - .012), (HX, HY, ZE - .1)], 6)
wire = Chain(WIRE, .0048)
PIPE = np.array([(HX, HY, ZE - .012), (HX + .012, HY, ZE - .014), (MX - .012, HY, ZE - .014), (MX, HY + .012, ZE - .014), (MX, MY - .095, ZE - .014)], f32)
pipe = Chain(PIPE, .0105)
LEGS = [(SX + .10 * math.cos(a), SZ + .10 * math.sin(a), SX + .17 * math.cos(a), SZ + .17 * math.sin(a)) for a in (math.radians(100), math.radians(220), math.radians(340))]
PH = math.radians(24); PC, PS = math.cos(PH), math.sin(PH)

def outlet(p):
    d = box(p, (OX, OY, .0035), (.035, .060, .0035), .0025)
    d = np.minimum(d, box(p, (OX, OY, .0060), (.0245, .0490, .0060), .0020))
    for cy in (.0225, -.0225):
        for cx in (-.0064, .0064): d = np.maximum(d, -box(p, (OX + cx, OY + cy, .010), (.0011, .0072, .008)))
    return d
def stool(p):
    d = cyl(p, (SX, SY, SZ), .150, .013, .006)
    for x0, z0, x1, z1 in LEGS: d = np.minimum(d, cap(p, np.array((x0, SY - .012, z0), f32), np.array((x1, 0.012, z1), f32), .0125))
    return d
def phoneq(p):
    q = p - np.array((SX + .012, SY + .013 + .0042, SZ + .012), f32)
    return np.stack([q[:, 0] * PC - q[:, 2] * PS, q[:, 1], q[:, 0] * PS + q[:, 2] * PC], 1)
def wallb(p):
    return np.maximum(box(p, (0, 1.5, (ZB + ZE) / 2), (4, 1.5, (ZB - ZE) / 2)), -cylz(p, (HX, HY, -.094), .0075, .02))
PR = [
 ("wallf",  lambda p: box(p, (0, 1.5, ZF / 2), (4, 1.5, -ZF / 2))),
 ("wallb",  wallb),
 ("floor",  lambda p: p[:, 1]),
 ("stud",   lambda p: np.minimum(box(p, (OX - .062, 1.5, -.05), (.019, 1.5, .038)), box(p, (OX + .42, 1.5, -.05), (.019, 1.5, .038)))),
 ("plate",  lambda p: box(p, (0, .019, -.05), (4, .019, .038))),
 ("base",   lambda p: box(p, (0, .036, .0065), (4, .036, .0065), .003)),
 ("outlet", outlet),
 ("charger", lambda p: box(p, (OX, OY + .0225, .032), (.0205, .0205, .020), .0045)),
 ("cable",  cable),
 ("stool",  stool),
 ("phone",  lambda p: box(phoneq(p), (0, 0, 0), (.036, .0042, .075), .0036)),
 ("obox",   lambda p: box(p, (OX, OY, -.038), (.040, .058, .024), .004)),
 ("wire",   wire),
 ("pipe",   pipe),
 ("meter",  lambda p: box(p, (MX, MY, ZE - .034), (.078, .105, .034), .010)),
 ("mbase",  lambda p: box(p, (MX, MY, ZE - .006), (.092, .120, .006), .004)),
]
NAMES = [x[0] for x in PR]; NI = {n: i for i, n in enumerate(NAMES)}
def sdf(p):
    d = np.full(len(p), 9.0, f32)
    for n, fn in PR: d = np.minimum(d, fn(p).astype(f32))
    return d
def ident(p):
    best = np.full(len(p), 9.0, f32); idx = np.zeros(len(p), np.int32)
    for i, (n, fn) in enumerate(PR):
        d = fn(p).astype(f32); m = d < best; best[m] = d[m]; idx[m] = i
    return idx

def _face():
    im = Image.new("RGB", (312, 420), (236, 236, 230)); d = ImageDraw.Draw(im)
    fp = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    d.rectangle([40, 70, 272, 136], fill=(18, 18, 18))
    f = ImageFont.truetype(fp, 50)
    for i, ch in enumerate("04127"):
        x = 46 + i * 45
        if i == 4: d.rectangle([x - 2, 74, x + 40, 132], fill=(170, 40, 30))
        d.text((x + 6, 70), ch, font=f, fill=(240, 240, 235))
    d.text((228, 142), "kWh", font=ImageFont.truetype(fp, 22), fill=(30, 30, 30))
    d.rectangle([40, 238, 272, 262], fill=(60, 60, 60)); d.rectangle([40, 244, 272, 256], fill=(196, 198, 200))
    d.text((40, 300), "100V  30A  60Hz", font=ImageFont.truetype(fp, 20), fill=(60, 60, 60))
    d.rectangle([0, 0, 311, 419], outline=(120, 120, 120), width=6)
    return np.asarray(im).astype(f32) / 255
FACE = _face(); TIME = 0.0

def material(p, idx):
    n = len(p); a = np.zeros((n, 3), f32); ks = np.zeros(n, f32); gl = np.full(n, 20, f32); bump = np.zeros(n, f32)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    m = idx == NI["wallf"]; room = z[m] > -.001
    v = vnoise(x[m] * 9, y[m] * 9) * .6 + vnoise(x[m] * 60, y[m] * 60, 3.0) * .4
    a[m] = np.where(room[:, None], np.array((0.83, 0.80, 0.74), f32)[None] * (0.97 + 0.04 * v)[:, None], np.array((0.62, 0.58, 0.50), f32)[None] * (0.92 + 0.10 * v)[:, None])
    ks[m] = .03; bump[m] = room
    m = idx == NI["wallb"]; ext = z[m] < ZE + .001
    lap = np.where((y[m] / .11) % 1.0 < .06, .70, 1.0) * (0.95 + 0.07 * vnoise(x[m] * 8, y[m] * 80))
    osb = 0.80 + 0.30 * vnoise(x[m] * 45, y[m] * 20) * vnoise(x[m] * 17, y[m] * 60, 2.0)
    a[m] = np.where(ext[:, None], np.array((0.74, 0.72, 0.66), f32)[None] * lap[:, None], np.array((0.66, 0.52, 0.34), f32)[None] * osb[:, None])
    m = idx == NI["floor"]; rm = z[m] > 0
    k = np.floor(x[m] / .095); fr = x[m] / .095 - k; kz = np.floor((z[m] + k * .37) / .9)
    tone = 0.80 + 0.26 * (np.modf(np.sin(k * 12.9 + kz * 78.2) * 43758.5)[0] % 1.0)
    grain = 0.90 + 0.14 * vnoise(x[m] * 220, z[m] * 9, k) + 0.06 * vnoise(x[m] * 700, z[m] * 30, 5.0)
    seam = np.where((fr < .02) | (fr > .98) | (np.abs(((z[m] + k * .37) / .9) % 1.0) < .006), .45, 1.0)
    conc = 0.90 + 0.12 * vnoise(x[m] * 30, z[m] * 30)
    a[m] = np.where(rm[:, None], np.array((0.50, 0.34, 0.21), f32)[None] * (tone * grain * seam)[:, None], np.array((0.60, 0.60, 0.58), f32)[None] * conc[:, None])
    ks[m] = np.where(rm, .22, .02); gl[m] = 46
    for nm in ("stud", "plate"):
        m = idx == NI[nm]; a[m] = np.array((0.78, 0.63, 0.42), f32)[None] * (0.88 + 0.16 * vnoise(x[m] * 20 + z[m] * 20, y[m] * 260))[:, None]
    m = idx == NI["base"]; a[m] = np.array((0.42, 0.29, 0.19), f32)[None] * (0.90 + 0.16 * vnoise(x[m] * 14, y[m] * 300))[:, None]; ks[m] = .18; gl[m] = 40
    m = idx == NI["outlet"]; col = np.tile(np.array((0.93, 0.92, 0.88), f32), (m.sum(), 1))
    slot = (z[m] < .0112) & (np.abs(np.abs(x[m] - OX) - .0064) < .0014) & (np.abs(np.abs(y[m] - OY) - .0225) < .0076)
    col[slot] = (0.02, 0.02, 0.02); a[m] = col; ks[m] = np.where(slot, 0, .45); gl[m] = 70
    m = idx == NI["charger"]; a[m] = (0.95, 0.95, 0.94); ks[m] = .55; gl[m] = 90
    m = idx == NI["cable"]; a[m] = (0.93, 0.93, 0.91); ks[m] = .35; gl[m] = 50
    m = idx == NI["stool"]
    rr = np.hypot(x[m] - SX - .03, z[m] - SZ + .02)
    ring = 0.93 + 0.07 * np.sin(rr * 300 + 3 * vnoise(x[m] * 30, z[m] * 30)) * (y[m] > SY - .02) + 0.10 * vnoise(x[m] * 40, y[m] * 300, 2.0)
    a[m] = np.array((0.62, 0.45, 0.28), f32)[None] * ring[:, None]; ks[m] = .25; gl[m] = 55
    m = idx == NI["phone"]
    if m.any():
        q = phoneq(p[m]); col = np.tile(np.array((0.05, 0.05, 0.06), f32), (m.sum(), 1))
        scr = (q[:, 1] > .003) & (np.abs(q[:, 0]) < .0325) & (np.abs(q[:, 2]) < .0715); col[scr] = (0.02, 0.025, 0.03)
        bat = scr & (np.abs(q[:, 0]) < .012) & (np.abs(q[:, 2]) < .0055); col[bat] = (0.20, 0.72, 0.36)     # 充電中のしるし
        a[m] = col; ks[m] = .9; gl[m] = 160
    m = idx == NI["obox"]; a[m] = (0.36, 0.42, 0.50); ks[m] = .2; gl[m] = 30
    m = idx == NI["wire"]; a[m] = np.array((0.66, 0.67, 0.68), f32); ks[m] = .3; gl[m] = 40
    m = idx == NI["pipe"]; a[m] = (0.70, 0.70, 0.68); ks[m] = .3; gl[m] = 40
    m = idx == NI["mbase"]; a[m] = (0.30, 0.31, 0.32)
    m = idx == NI["meter"]
    if m.any():
        col = np.tile(np.array((0.58, 0.60, 0.61), f32), (m.sum(), 1)); lx, ly = x[m] - MX, y[m] - MY
        fc = (z[m] < ZE - .066) & (np.abs(lx) < .062) & (np.abs(ly) < .084)
        u = np.clip(((.062 - lx[fc]) / .124 * 311), 0, 311).astype(int)                    # 外から見るので左右を返す
        vv = np.clip(((.084 - ly[fc]) / .168 * 419), 0, 419).astype(int); c2 = FACE[vv, u].copy()
        disc = (vv > 244) & (vv < 256) & (u > 40) & (u < 272)
        mark = disc & (((u / 232.0 + TIME * .55) % 1.0) < .10); c2[mark] = (0.72, 0.14, 0.10)
        col[fc] = c2; a[m] = col; k2 = np.full(m.sum(), .25, f32); k2[fc] = .8; ks[m] = k2; g2 = np.full(m.sum(), 40, f32); g2[fc] = 140; gl[m] = g2
    return a, ks, gl, bump

def trace(px, py, cam, mode):
    pos, cf, cr, cu = cam
    rd = cf[None] * F + cr[None] * (px - RW / 2)[:, None] + cu[None] * (RH / 2 - py)[:, None]
    rd = (rd / np.linalg.norm(rd, axis=1, keepdims=True)).astype(f32); ro = pos.astype(f32)
    n = len(px); t = np.zeros(n, f32); hit = np.zeros(n, bool); act = np.arange(n)
    for _ in range(120):
        if len(act) == 0: break
        p = ro[None] + rd[act] * t[act, None]; d = sdf(p)
        h = d < 0.0004 + 0.0008 * t[act]; hit[act[h]] = True
        t[act] += np.where(h, 0, d * 0.95)
        act = act[(~h) & (t[act] < 9.0)]
    bg = {"room": (0.80, 0.77, 0.71), "cav": (0.02, 0.02, 0.02), "ext": (0.72, 0.80, 0.88)}[mode]
    rgb = np.tile(np.array(bg, f32), (n, 1)); ids = np.full(n, -1, np.int32); hi = np.where(hit)[0]
    if len(hi) == 0: return rgb, ids
    p = ro[None] + rd[hi] * t[hi, None]; e = 0.0006
    nrm = np.stack([sdf(p + np.array(v, f32) * e) - sdf(p - np.array(v, f32) * e) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], 1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    idx = ident(p); ids[hi] = idx; alb, ks, gl, bump = material(p, idx)
    bm = bump > 0
    if bm.any():
        q = p[bm]; e2 = .004
        gx = vnoise((q[:, 0] + e2) * 120, q[:, 1] * 120, 7.0) - vnoise((q[:, 0] - e2) * 120, q[:, 1] * 120, 7.0)
        gy = vnoise(q[:, 0] * 120, (q[:, 1] + e2) * 120, 7.0) - vnoise(q[:, 0] * 120, (q[:, 1] - e2) * 120, 7.0)
        nn = nrm[bm] + np.stack([-gx, -gy, 0 * gx], 1).astype(f32) * .09; nrm[bm] = nn / np.linalg.norm(nn, axis=1, keepdims=True)
    occ = np.zeros(len(p), f32)
    sc = .012 if mode == "cav" else .030
    for i in range(1, 6):
        hh = sc * i; occ += (hh - np.minimum(sdf(p + nrm * hh), hh)) * (0.62 ** i)
    ao = np.clip(1 - (4.2 * .030 / sc) * occ, 0, 1)
    vdir = -rd[hi]
    if mode == "cav":                                                    # 壁の中：カメラの灯りだけ
        dist = t[hi]; lamp = 1.0 / (1 + (dist / .16) ** 2)
        dif = np.clip((nrm * vdir).sum(1), 0, 1)
        col = alb * (np.array((1.25, 1.12, 0.92), f32)[None] * (lamp * (0.25 + 0.75 * dif) * (0.35 + 0.65 * ao))[:, None] + .012)
        spec = dif ** gl * ks * lamp
    else:
        L = norm((-0.60, 0.80, 0.62)).astype(f32) if mode == "room" else norm((0.45, 0.80, -0.62)).astype(f32)
        dif = np.clip(nrm @ L, 0, 1); sky = 0.55 + 0.45 * nrm[:, 1]
        col = alb * (np.array((0.24, 0.27, 0.33), f32)[None] * (ao * sky)[:, None] + np.array((1.16, 1.05, 0.88), f32)[None] * dif[:, None] + np.array((0.10, 0.08, 0.06), f32)[None] * ao[:, None])
        hv = L[None] + vdir; hv /= np.linalg.norm(hv, axis=1, keepdims=True)
        spec = np.clip((nrm * hv).sum(1), 0, 1) ** gl * ks * (gl + 8) / 40 + ks * (1 - np.clip((nrm * vdir).sum(1), 0, 1)) ** 4 * (0.12 + 0.25 * ao)
    col = col + (spec * 0.9)[:, None] * np.array((1.0, 0.97, 0.9), f32)[None]
    g = np.clip(col, 0, 1) ** (1 / 2.2)
    rgb[hi] = np.clip(g + 0.42 * (g - 0.5) * (1 - np.abs(2 * g - 1) * 0.55), 0, 1)
    return rgb, ids

# ---------- カメラ（電気の通り道を追う） ----------
def cr1(keys, t):
    ts = [k[0] for k in keys]; i = max(0, min(len(keys) - 2, int(np.searchsorted(ts, t, side="right")) - 1))
    u = min(max((t - ts[i]) / (ts[i + 1] - ts[i]), 0), 1)
    P = [np.array(keys[max(i - 1, 0)][1], float), np.array(keys[i][1], float), np.array(keys[i + 1][1], float), np.array(keys[min(i + 2, len(keys) - 1)][1], float)]
    d0 = ts[i + 1] - ts[i]
    m0 = (P[2] - P[0]) / max(ts[i + 1] - ts[max(i - 1, 0)], 1e-6) * d0 if i > 0 else (P[2] - P[1])
    m1 = (P[3] - P[1]) / max(ts[min(i + 2, len(keys) - 1)] - ts[i], 1e-6) * d0 if i + 2 < len(keys) else (P[2] - P[1])
    return (2 * u ** 3 - 3 * u * u + 1) * P[1] + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * P[2] + (u ** 3 - u * u) * m1
PHONE = (SX + .012, SY + .02, SZ + .012); SLOT = (OX + .0064, OY - .0225, 0)
T1, T2 = 4.45, 7.05                                       # 穴に入る時刻、外へ出る時刻
ROOM_P = [(0.0, (0.40, 0.50, 0.74)), (1.2, (0.30, 0.51, 0.66)), (2.3, (-0.10, 0.46, 0.56)), (3.3, (-0.06, 0.50, 0.34)), (4.0, (OX + .012, OY - .018, 0.11)), (T1, (OX + .0064, OY - .0225, 0.022))]
ROOM_T = [(0.0, PHONE), (1.2, tuple(CAB[-3])), (2.3, (0.02, .29, .19)), (3.3, (OX, OY + .01, .03)), (4.0, SLOT), (T1, SLOT)]
CAV_P = [(T1, (OX + .21, OY - .02, -.050)), (5.3, (OX + .19, OY + .12, -.050)), (6.2, (OX + .20, HY - .20, -.050)), (6.8, (HX + .05, HY - .05, -.040)), (T2, (HX + .012, HY - .012, -.066))]
CAV_T = [(T1, (OX, OY + .02, -.042)), (5.3, (OX, OY + .20, -.048)), (6.2, (OX + .01, HY - .10, -.052)), (6.8, (HX, HY, ZB)), (T2, (HX, HY, ZB))]
EXT_P = [(T2, (HX + .01, HY + .01, ZE - .05)), (7.8, (HX + .06, HY + .05, ZE - .26)), (8.8, (MX - .08, MY - .03, ZE - .50)), (DUR, (MX - .03, MY, ZE - .40))]
EXT_T = [(T2, (HX, HY, ZE)), (7.8, (HX + .10, HY + .01, ZE - .014)), (8.8, (MX, MY - .04, ZE - .03)), (DUR, (MX, MY, ZE - .07))]
def camera(t):
    if t < T1: mode, P, T = "room", ROOM_P, ROOM_T
    elif t < T2: mode, P, T = "cav", CAV_P, CAV_T
    else: mode, P, T = "ext", EXT_P, EXT_T
    pos = cr1(P, t); tg = cr1(T, t); f = norm(tg - pos); r = norm(np.cross(f, (0, 1, 0))); u = np.cross(r, f)
    fade = min(1, max(0, (T1 - t) / .22)) if t < T1 else (min(1, (t - T1) / .30) * min(1, max(0, (T2 - t) / .22)) if t < T2 else min(1, (t - T2) / .30))
    return mode, (pos, f, r, u), fade

def frame(t):
    global TIME
    TIME = t; mode, cam, fade = camera(t)
    yy, xx = np.mgrid[0:RH, 0:RW]; px = xx.ravel().astype(f32) + .5; py = yy.ravel().astype(f32) + .5
    if fade <= 0.001: return Image.new("RGB", (RW, RH), (0, 0, 0))
    rgb, ids = trace(px, py, cam, mode)
    I = ids.reshape(RH, RW); e = np.zeros((RH, RW), bool)
    e[:, 1:] |= I[:, 1:] != I[:, :-1]; e[:, :-1] |= I[:, 1:] != I[:, :-1]; e[1:] |= I[1:] != I[:-1]; e[:-1] |= I[1:] != I[:-1]
    ei = np.where(e.ravel())[0]
    if len(ei):
        acc = np.zeros((len(ei), 3), f32)
        for dx, dy in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)): acc += trace(px[ei] + dx, py[ei] + dy, cam, mode)[0]
        rgb[ei] = acc / 4
    return Image.fromarray((np.clip(rgb.reshape(RH, RW, 3) * fade, 0, 1) * 255 + .5).astype(np.uint8), "RGB")

def work(i):
    frame(i / FPS).save(f"/tmp/sw/f{i:04d}.png"); return i

if __name__ == "__main__":
    cmd = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    if cmd == "still":
        ts = [float(x) for x in sys.argv[2:]] or [0.3, 2.3, 3.6, 4.2, 5.0, 6.3, 7.5, 9.6]
        fs = [frame(t) for t in ts]
        s = Image.new("RGB", (RW * len(fs) + 12 * (len(fs) - 1), RH), (30, 30, 30))
        for i, f in enumerate(fs): s.paste(f, (i * (RW + 12), 0))
        s.resize((int(s.width * 400 / RH), 400), Image.LANCZOS).save(f"{OUT}/sw_frames.jpg", quality=88)
    elif cmd == "video":
        from multiprocessing import Pool
        os.makedirs("/tmp/sw", exist_ok=True); a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, NF)
        todo = [i for i in range(a, b) if not os.path.exists(f"/tmp/sw/f{i:04d}.png")]
        with Pool(int(os.environ.get("NP", "4"))) as po:
            for i in po.imap_unordered(work, todo): pass
        if b - a == NF: os.system(f"ffmpeg -y -loglevel error -framerate {FPS} -i /tmp/sw/f%04d.png -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 17 -pix_fmt yuv420p {OUT}/線をたどる_試作.mp4")
