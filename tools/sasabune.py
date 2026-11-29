# sasabune.py — 笹舟レース：8色の笹舟を川に流す。どれが最後まで先にたどり着く？（縦のショート）
#   持ち主 11/29：「川に笹舟を流してどれが最後まで辿り着くかてきな。運要素が川という大局に依存してるから映像でも恣意的な感じが薄まりそう」
#   しくみ：川の流れ（まん中ほど速い・岩のうしろによどみと渦・ゆっくり変わる小さな乱れ）に、舟が引っぱられて進む。
#     舟は水の速さに少しおくれてついていく（慣性）。岩・岸・ほかの舟にぶつかるとはね返る。結果は流れと乱数の種だけで決まる（選ばない・撮り直さない）
#   python3 tools/sasabune.py test   … 種をたくさん試し、抜きつ抜かれつの回数とゴールの差を数える
import math, os, sys
import numpy as np

W, H = 1080, 1920
LEN = 7000.0                                   # 川の長さ（px、下流へ）
WID = 560.0                                    # 川幅
NB = 8
def center(s): return 540 + 150 * np.sin(s / 1100.0) + 70 * np.sin(s / 430.0 + 1.3)       # 川のまん中（s＝下流への距離）
def dcenter(s): return 150 / 1100.0 * np.cos(s / 1100.0) + 70 / 430.0 * np.cos(s / 430.0 + 1.3)
def width(s): return WID * (1 + .22 * np.sin(s / 1700.0 + .5))

def make_rocks(seed):
    rng = np.random.default_rng(seed); R = []; s = 700.0
    while s < LEN - 600:
        s += rng.uniform(260, 520); off = rng.uniform(-.32, .32); r = rng.uniform(26, 58); R.append((s, off, r)); s += 0
    return np.array(R)

class River:
    def __init__(s, seed):
        s.rocks = make_rocks(seed); s.rng = np.random.default_rng(seed + 100); s.ph = s.rng.uniform(0, 6.28, 6)
    def vel(s, x, y, t):
        """水の速さ（vx, vy）。y が下流方向。まん中ほど速い（放物線の分布）、岩のまわりをよける流れ、岩のうしろの渦、ゆっくり変わる乱れ"""
        c = center(y); w = width(y); u = (x - c) / (w / 2); base = 175 * (1.15 - .9 * np.clip(u, -1.2, 1.2) ** 2)
        vy = base; vx = base * dcenter(y)                                                   # 川の曲がりにそって
        for (rs, off, r) in s.rocks:
            dy = y - rs
            if np.all(np.abs(dy) > 260): continue
            rx = center(rs) + off * width(rs); dx = x - rx; d2 = dx * dx + dy * dy + 1e-6; d = np.sqrt(d2)
            k = (r * r) / d2; vx = vx + base * 1.0 * (2 * dx * dy / d2) * k; vy = vy - base * k * (dx * dx - dy * dy) / d2 * 1.0   # 円柱をよける流れ（ポテンシャル流）
            beh = (dy > r) & (dy < 5 * r) & (np.abs(dx) < 1.6 * r)                                  # うしろのよどみと渦
            e = np.exp(-((dy - 2.2 * r) / (1.6 * r)) ** 2 - (dx / (1.0 * r)) ** 2)
            vy = vy - beh * base * .85 * e; vx = vx + beh * 40 * np.sign(dx + 1e-3) * e * np.sin(t * 1.3 + rs)
        tx = np.sin(y / 180 + t * .35 + s.ph[0]) * np.cos(x / 140 + s.ph[1]) * 22 + np.sin(y / 70 - t * .8 + s.ph[2]) * 9
        ty = np.cos(y / 160 - t * .3 + s.ph[3]) * np.sin(x / 120 + s.ph[4]) * 14
        return vx + tx, vy + ty

def race(seed, dt=1 / 60, tmax=150.0, record=False):
    R = River(seed); rng = np.random.default_rng(seed + 7)
    x = center(80.0) + np.linspace(-150, 150, NB) + rng.normal(0, 4, NB); y = np.full(NB, 80.0) + rng.normal(0, 3, NB)
    vx = np.zeros(NB); vy = np.full(NB, 40.0); ang = rng.uniform(-.3, .3, NB); fin = np.full(NB, np.nan); hits = []; lead = []; frames = []
    t = 0.0; tau = .9; rad = 22.0
    while t < tmax and np.isnan(fin).any():
        live = np.isnan(fin); wx, wy = R.vel(x, y, t)
        vx += (wx - vx) / tau * dt; vy += (wy - vy) / tau * dt
        x += vx * dt * live; y += vy * dt * live
        c = center(y); hw = width(y) / 2 - rad                                                    # 岸
        for side in (-1, 1):
            m = live & (side * (x - c) > hw)
            if m.any():
                x[m] = c[m] + side * hw[m]; nvx = vx[m]; vx[m] = -.35 * nvx + (vx[m] - nvx) * 0
                for i in np.nonzero(m)[0]:
                    if abs(nvx[0] if np.ndim(nvx) else nvx) > 25: hits.append((t, int(i), "bank"))
        for (rs, off, r) in R.rocks:                                                                # 岩
            rx = center(rs) + off * width(rs); dx = x - rx; dy = y - rs; d = np.hypot(dx, dy); m = live & (d < r + rad)
            for i in np.nonzero(m)[0]:
                nx, ny = dx[i] / d[i], dy[i] / d[i]; vn = vx[i] * nx + vy[i] * ny
                x[i] = rx + nx * (r + rad); y[i] = rs + ny * (r + rad)
                if vn < 0: vx[i] -= 1.5 * vn * nx; vy[i] -= 1.5 * vn * ny; hits.append((t, int(i), "rock")) if vn < -20 else None
        for i in range(NB):                                                                         # 舟どうし
            for j in range(i + 1, NB):
                if not (live[i] and live[j]): continue
                dx, dy = x[j] - x[i], y[j] - y[i]; d = math.hypot(dx, dy)
                if d < 2 * rad and d > 1e-6:
                    p = (2 * rad - d) / 2; nx, ny = dx / d, dy / d; x[i] -= nx * p; y[i] -= ny * p; x[j] += nx * p; y[j] += ny * p
                    rv = (vx[j] - vx[i]) * nx + (vy[j] - vy[i]) * ny
                    if rv < 0: vx[i] += rv * nx * .8; vy[i] += rv * ny * .8; vx[j] -= rv * nx * .8; vy[j] -= rv * ny * .8; hits.append((t, i, "boat")) if rv < -15 else None
        ang += (np.arctan2(vx, np.maximum(vy, 1)) - ang) * .08 + np.sin(t * 2 + np.arange(NB)) * .004
        done = live & (y >= LEN); fin[done] = t
        ordr = tuple(np.argsort(-np.where(np.isnan(fin), y, LEN + 1000 - fin)))
        lead.append(ordr[0])
        if record: frames.append((t, x.copy(), y.copy(), ang.copy()))
        t += dt
    ch = sum(1 for a, b in zip(lead, lead[1:]) if a != b)
    return dict(seed=seed, fin=fin, lead_changes=ch, hits=hits, frames=frames, rocks=R.rocks, river=R)

if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "test":
        res = []
        for sd in range(int(sys.argv[2]) if len(sys.argv) > 2 else 20):
            r = race(sd); f = np.sort(r["fin"]); gap = f[1] - f[0] if not np.isnan(f[1]) else -1
            res.append((sd, r["lead_changes"], round(float(f[0]), 1), round(float(gap), 2), round(float(f[-1] - f[0]), 1), len(r["hits"]), int(np.argmin(r["fin"]))))
            print(*res[-1], flush=True)

# ---------- 絵と音 ----------
SEED = int(os.environ.get("SEED", 20261129))                                                         # 種は先に決めて説明欄に書く（選び直さない）
def render(out=None, stills=False):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import trendkit as T, kalimba as K
    from PIL import Image, ImageDraw
    FPS = T.FPS; r = race(SEED, dt=1 / FPS, record=True); R = r["river"]; FR = r["frames"]; fin = r["fin"]; order = np.argsort(fin)
    TW = float(fin[order[0]]); T3 = float(fin[order[2]]); TEND = min(T3, TW + 6.0) + 2.6; NF = int(TEND * FPS)
    COLS = [(255, 92, 92), (255, 168, 64), (250, 222, 72), (110, 220, 110), (80, 200, 240), (100, 130, 255), (190, 110, 255), (255, 120, 200)]
    NAMES = [T.tr(a, b) for a, b in (("赤", "Red"), ("橙", "Orange"), ("黄", "Yellow"), ("緑", "Green"), ("水色", "Cyan"), ("青", "Blue"), ("紫", "Purple"), ("桃", "Pink"))]
    rng = np.random.default_rng(3); NT = 2600; tx = rng.uniform(0, W, NT); ty = rng.uniform(-200, LEN + 400, NT); age = rng.uniform(0, 2, NT)
    camy = [0.0, -9]
    def cam_target(fi):
        t, x, y, a = FR[min(fi, len(FR) - 1)]; live = np.isnan(fin) | (fin > t); ys = np.sort(np.where(live, y, LEN))[::-1]
        return float(np.clip(ys[1] - H * .55, -420, LEN + 300 - H))                                    # 2番手が画面の下寄りに来るように追う
    leaf = {}
    def leaf_img(c):
        if c in leaf: return leaf[c]
        k = 1.45; im = Image.new("RGBA", (int(44 * k), int(124 * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)   # 笹の葉の舟（まん中に色の帆）
        P = lambda q: [(a_ * k, b_ * k) for a_, b_ in q]
        d.polygon(P([(22, 2), (37, 34), (40, 70), (31, 110), (22, 122), (13, 110), (4, 70), (7, 34)]), fill=(60, 132, 58, 255), outline=(30, 70, 30, 255)); d.line(P([(22, 6), (22, 118)]), fill=(150, 205, 120, 255), width=2)
        d.polygon(P([(22, 30), (38, 62), (22, 94), (6, 62)]), fill=c + (255,), outline=(255, 255, 255, 255)); leaf[c] = im; return im
    def make_frame(fi):
        t = fi / FPS; tgt = cam_target(fi); camy[0] += (tgt - camy[0]) * (.06 if fi == camy[1] + 1 else 1.0); camy[1] = fi; cy = camy[0]   # 続きのコマだけなめらかに追う（静止画はその場へ）
        img = Image.new("RGB", (W, H), (58, 92, 52)); d = ImageDraw.Draw(img, "RGBA")
        ys = np.arange(cy - 40, cy + H + 40, 8.0); c = center(ys); w = width(ys)
        left = list(zip((c - w / 2 - 26).tolist(), (ys - cy).tolist())); right = list(zip((c + w / 2 + 26).tolist(), (ys - cy).tolist()))
        d.polygon(left + right[::-1], fill=(150, 128, 92)); left = list(zip((c - w / 2).tolist(), (ys - cy).tolist())); right = list(zip((c + w / 2).tolist(), (ys - cy).tolist()))
        d.polygon(left + right[::-1], fill=(34, 96, 120))
        for k in range(6):                                                                              # 川の色のゆるいむら（まん中が明るい）
            f = 1 - k / 6; l2 = list(zip((c - w / 2 * f).tolist(), (ys - cy).tolist())); r2 = list(zip((c + w / 2 * f).tolist(), (ys - cy).tolist())); d.polygon(l2 + r2[::-1], fill=(60, 140, 160, 22))
        vis = (ty > cy - 60) & (ty < cy + H + 60)
        vx, vy = R.vel(tx[vis], ty[vis], t); sp = np.hypot(vx, vy) + 1e-6; cap = np.minimum(1, 320 / sp); vx = vx * cap; vy = vy * cap; sp = np.minimum(sp, 320)   # 岩の中など、速さが極端な所はおさえる
        for X, Y, ux, uy, s_ in zip(tx[vis], ty[vis], vx / sp, vy / sp, sp):                            # 流れの線（水面の筋）
            L = 6 + s_ * .09; a = int(min(150, 40 + s_ * .5)); d.line([(X - ux * L, Y - cy - uy * L), (X, Y - cy)], fill=(200, 236, 245, a), width=2)
        tx[vis] += vx / FPS; ty[vis] += vy / FPS; cc = center(ty); ww = width(ty); out_ = (np.abs(tx - cc) > ww / 2 - 6) | (ty > LEN + 400)
        tx[out_] = cc[out_] + rng.uniform(-.48, .48, out_.sum()) * ww[out_]; ty[out_] = np.where(ty[out_] > LEN + 400, -150, ty[out_] - rng.uniform(40, 300, out_.sum()))
        for (rs, off, rr) in R.rocks:
            if not (cy - 120 < rs < cy + H + 120): continue
            rx = center(rs) + off * width(rs); Y = rs - cy
            d.ellipse([rx - rr - 8, Y - rr * .5, rx + rr + 8, Y + rr * 3.2], fill=(220, 240, 245, 40))      # うしろの白い泡
            d.ellipse([rx - rr, Y - rr, rx + rr, Y + rr], fill=(112, 112, 118)); d.ellipse([rx - rr * .6, Y - rr * .75, rx + rr * .2, Y - rr * .05], fill=(160, 160, 166))
        gy = LEN - cy
        if -40 < gy < H + 40:
            for k in range(14): d.rectangle([center(LEN) - width(LEN) / 2 + k * width(LEN) / 14, gy - 8, center(LEN) - width(LEN) / 2 + (k + 1) * width(LEN) / 14, gy + 8], fill=(255, 255, 255) if k % 2 == 0 else (30, 30, 30))
        tt, x, y, a = FR[min(fi, len(FR) - 1)]
        for i in range(NB):
            if y[i] - cy < -80 or y[i] - cy > H + 80: continue
            im = leaf_img(COLS[i]).rotate(-math.degrees(a[i]), expand=True, resample=Image.BICUBIC); img.paste(im, (int(x[i] - im.width / 2), int(y[i] - cy - im.height / 2)), im)
        d.rectangle([0, 0, W, 330], fill=(20, 30, 26, 205))
        T.fit_text(d, (W / 2, 120), T.tr("8そうの笹舟、いちばん先にゴールするのは何色？", "8 leaf boats. Which color reaches the finish first?"), 54, 840, (245, 248, 240, 255))
        d.line([(140, 240), (940, 240)], fill=(200, 210, 200, 160), width=4)                            # 進み具合（左がスタート、右がゴール）
        for i in np.argsort(y):
            px = 140 + 800 * min(1, y[i] / LEN); d.ellipse([px - 14, 226, px + 14, 254], fill=COLS[i] + (255,), outline=(20, 20, 20, 255), width=2)
        done = [int(i) for i in order if not np.isnan(fin[i]) and fin[i] <= t][:3]
        for k, i in enumerate(done):
            d.text((W / 2, 1640 + k * 100), f"{k + 1}  " + NAMES[i], font=T.fnt(80 if k == 0 else 60), fill=COLS[i] + (255,), anchor="mm", stroke_width=4, stroke_fill=(20, 20, 20, 255))
        g = min(T.sstep(0, .25, t), 1 - T.sstep(TEND - .8, TEND, t)); arr = np.asarray(img)
        return arr if g >= .999 else (arr.astype(np.float32) * g).astype(np.uint8)
    if stills:
        print(T.stills(NF, make_frame, "build_sasabune/s", at=(.02, .25, .5, .75, (TW + .3) / TEND, .99))); return
    a = T.Audio(TEND, mat="bamboo", max_same=3, window=.05, chord_len=2.4)
    for (t, i, kind) in r["hits"]:
        if t < TEND: a.hit(t, .3 + .6 * (i / (NB - 1)), vel=.55 if kind == "rock" else .35)
    for k, i in enumerate(order[:3]):
        if fin[i] < TEND: a.note(float(fin[i]), [86, 81, 78][k], vel=.8, pan=.5)
    N_ = int(T.SR * TEND); rngn = np.random.default_rng(1); nz = np.cumsum(rngn.normal(0, 1, N_)).astype(np.float32); nz -= np.convolve(nz, np.ones(4000) / 4000, "same"); nz = K._lp(nz / (np.abs(nz).max() + 1e-9), 900) * .05   # 川の音（低いざわめき）
    pad = K.pad([K.CANON[i % 8] for i in range(40)], 2.4, TEND, .03)[:N_]
    a.write("build_sasabune/a.wav", room=(.10, 1.2), under=(nz + pad).astype(np.float32))
    T.encode(NF, make_frame, "build_sasabune/a.wav", out); print(out, round(TEND, 1), "1位", NAMES[order[0]], "差", round(float(fin[order[1]] - fin[order[0]]), 2))

if __name__ == "__main__" and sys.argv[1:] and sys.argv[1] in ("stills", "all"):
    os.makedirs("build_sasabune", exist_ok=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import trendkit as T
    render(f"output/sasabune1_{T.LANG}.mp4", stills=sys.argv[1] == "stills")
