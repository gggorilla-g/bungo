# canonstairs.py — 無限に続く階段（ペンローズの階段）でカノン。12/30 持ち主「無限に続く階段とか」→ 静止画の試作
#   きまり：階段は三角にひと回り。1辺＝2小節（和音ひと回り）。玉は下るだけ。3つの玉は1辺ずつずれて同じ段を踏む＝カノン
#   段の長さ＝音の長さ、段の色＝その段が鳴るときの和音（茶の濃淡5段）。平行投影のだまし絵なのでカメラは固定
#   使い方: python3 tools/canonstairs.py still out.jpg 秒,秒
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canonroad as R
W, H, SS = 1080, 1920, 2; Q = R.Q; SIDE = 8 * Q; LAP = 3 * SIDE
L, HF, WD, SK = 800.0, 150.0, 118.0, 46.0; M = L + 3 * HF      # 手前へ下る2辺の長さ、1辺で下る高さ、段の幅、段の厚み、奥へ下る辺の長さ（投影で輪が閉じる条件）
CHORD = [0, 1, 2, 3, 4, 0, 4, 1]; CHCOL = [np.array(c) for c in [(.80, .64, .44), (.58, .40, .25), (.42, .28, .17), (.69, .50, .32), (.93, .84, .67)]]
r2 = math.sqrt(.5); DIRS = [np.array([1.0, 0]), np.array([0, 1.0]), np.array([-r2, -r2])]; LEN = [L, L, M * math.sqrt(2)]
ST = [np.zeros(3)]
for f in range(3): ST.append(ST[-1] + np.array([*(DIRS[f] * LEN[f]), -HF]))
OX, OY = W / 2 - 300, 330
def proj(p): return OX + (p[0] - p[1]) * .866, OY + (p[0] + p[1]) * .5 - p[2]
def pos(tau):       # 道の上の点（x, y, 高さ）。高さは段ごとに一定（階段）
    tau %= LAP; f = int(tau // SIDE); u = (tau - f * SIDE) / SIDE; p = ST[f].copy(); p[:2] += DIRS[f] * LEN[f] * u; return f, u, p
NOTES = [(float(R.TK[k]), float(R.DUR[k])) for k in range(R.NK) if R.TK[k] < LAP - 1e-6]
def boxes():
    out = []
    for t0, d in NOTES:
        f = int(t0 // SIDE + 1e-6); u0, u1 = (t0 - f * SIDE) / SIDE, (t0 + d - f * SIDE) / SIDE; z = ST[f][2] - HF * u0; dr = DIRS[f]; pv = np.array([-dr[1], dr[0]]) * WD / 2
        a = ST[f][:2] + dr * LEN[f] * u0; b = ST[f][:2] + dr * LEN[f] * u1; col = CHCOL[CHORD[int(t0 / Q + 1e-6) % 8]]
        out.append((a, b, pv, z, col, t0, d))
    return out
BX = boxes()
def draw_box(d, bx, lit=0.0):
    a, b, pv, z, col, t0, dur = bx; c = [a - pv, a + pv, b + pv, b - pv]; col = col * (1 + .35 * lit)
    P = lambda q, zz: tuple(v * SS for v in proj((q[0], q[1], zz))); rgb = lambda k: tuple(int(min(255, 255 * v * k)) for v in col)
    for i in range(4):
        p0, p1 = c[i], c[(i + 1) % 4]; e = p1 - p0; n = np.array([e[1], -e[0]]); n = n / max(1e-6, np.hypot(*n))
        if n @ (np.array([a[0] + b[0], a[1] + b[1]]) / 2 - (p0 + p1) / 2) > 0: n = -n
        if n[0] + n[1] > 1e-6: d.polygon([P(p0, z), P(p1, z), P(p1, z - SK), P(p0, z - SK)], fill=rgb(.42 + .26 * max(0, n[0])))
    d.polygon([P(q, z) for q in c], fill=rgb(1.0)); d.line([P(q, z) for q in c] + [P(c[0], z)], fill=rgb(.70), width=SS)
BCOL = [(232, 150, 80), (226, 204, 96), (226, 110, 150)]
def frame(t):
    img = Image.new("RGB", (W * SS, H * SS), (30, 21, 15)); d = ImageDraw.Draw(img)
    taus = [(t - b * SIDE) % LAP for b in range(3)]; items = []
    for bx in BX:
        a, b, pv, z, col, t0, dur = bx; lit = max([math.exp(-(tau - t0) / .2) if 0 <= tau - t0 < .7 else 0 for tau in taus]); items.append(((a[0] + b[0] + a[1] + b[1]) / 2 + z, 0, (bx, lit)))
    pts = []
    for bi, tau in enumerate(taus):
        j = max(i for i, (t0, dd) in enumerate(NOTES) if t0 <= tau + 1e-9); t0, dd = NOTES[j]; e = tau - t0; nx = NOTES[(j + 1) % len(NOTES)]
        def cen(k): 
            a, b, pv, z, *_ = BX[k]; return np.array([*(a + b) / 2, z])
        p0, p1 = cen(j), cen((j + 1) % len(NOTES)); p = p0 + (p1 - p0) * (e / dd) if j + 1 < len(NOTES) else p0 + (cen(0) + ST[3] - ST[0] - p0) * (e / dd)
        hop = .5 * 1700 * e * (dd - e); items.append((p[0] + p[1] + p[2] + 60, 1, (bi, p, hop))); pts.append((p, hop))
    for key, kind, dt in sorted(items, key=lambda q: (q[0], q[1])):
        if kind == 0: draw_box(d, *dt)
        else:
            bi, p, hop = dt; x, y = proj((p[0], p[1], p[2] + hop + 17)); r = 17; c = BCOL[bi]
            d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=c); d.ellipse([(x - r * .55) * SS, (y - r * .62) * SS, (x - r * .05) * SS, (y - r * .12) * SS], fill=tuple(min(255, v + 40) for v in c))
    ln = [tuple(v * SS for v in proj((p[0], p[1], p[2] + hop + 17))) for p, hop in pts]; d.line(ln + [ln[0]], fill=(236, 222, 196), width=2 * SS)
    img = img.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(img); fe = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 24)
    d.text((W / 2, 1790), "ALWAYS DOWN  ·  NEVER ENDS  ·  THREE BALLS", font=fe, fill=(190, 178, 160), anchor="mm"); return img
if __name__ == "__main__":
    ims = [frame(float(x)) for x in sys.argv[3].split(",")]; s = Image.new("RGB", (W * len(ims) + 30 * (len(ims) - 1), H), (20, 16, 14))
    for i, im in enumerate(ims): s.paste(im, (i * (W + 30), 0))
    s.resize((int(s.width * 1100 / H), 1100), Image.LANCZOS).save(sys.argv[2], quality=90)
