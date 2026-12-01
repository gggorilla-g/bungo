# mergeloop.py — 同じ星がふれると合体して1つ大きい星になる。月256個は、ぜんぶ合体して太陽1つにもどれる？
#   持ち主 12/1（mergetri1・mergerace1・splitsun1 の見本に）「つまんないからおもろくして」→ 3本を1本に作り直し
#   変えたこと：管に順番に積むのをやめ、びんの中で自由にぶつかって合体する（連鎖が起きる・どこで合体するか読めない）。
#               太陽が割れて月256個がふき上がる → 雨のように降ってくる → ふれた同じ星が合体 → 最後に太陽1つ → 頭にもどる（中身でループ）
#   決まり：同じ段の星がふれたら合体（生まれて 0.10 秒は合体しない＝連鎖が目で追える）。同じ段の星どうしは、少し引き合う（待つほど強く）。
#           256＝2の8乗なので、相手が見つかりさえすれば、必ず太陽1つになる。びんの底は丸く、太陽はまん中に落ち着く
#   上の列の明かり＝今びんにある星。降らせた月の数を2進数で数えているのと同じ動きになる
#   音：合体の瞬間にだけ1音（材質 MAT。大きい星ほど低い）。1秒に6回まで
#   python3 tools/mergeloop.py [info|stills|all]     LANG_OUT=en で英語
import math, os, sys, pickle, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

_ns = {"__name__": "mergecol_stars"}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mergecol.py"), encoding="utf-8").read().split("# ---------- 時間割")[0], _ns)

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "wood")
KIDX = [0, 1, 2, 3, 4, 5, 6, 8, 9]; NL = 9; TOP = NL - 1
NAMES = T.tr(["月", "水星", "火星", "金星", "地球", "海王星", "天王星", "木星", "太陽"], ["Moon", "Mercury", "Mars", "Venus", "Earth", "Neptune", "Uranus", "Jupiter", "Sun"])
R0 = 30.5; QR = 1.17
RAD = [R0 * QR ** k for k in range(TOP)] + [150.0]
GLOWC = [_ns["GLOW"][k] for k in KIDX]
def spr(l, r): return _ns["sprite"](KIDX[l], r)

# ---------- 時間割 ----------
NM = 2 ** TOP                                                             # 月 256 個
TB = .3; TBL = 1.0                                                       # 太陽が割れはじめる時刻、月をふき出しきるまで
TD0 = TB + 1.7                                                            # 雨のはじまり
IVS = float(os.environ.get("IVS", ".55")); IVE = float(os.environ.get("IVE", ".076")); NSLOW = 6
TD = []; t_ = TD0
for k in range(NM):
    TD.append(t_); t_ += IVS if k < NSLOW else max(IVE, IVS * (1 - (k - NSLOW) / 70) ** 2.2 if k - NSLOW < 70 else IVE)
HOLD = 3.2; STALL = .45; TMAX = TD[-1] + 14; SUB = 4; GROW = .18; AGE = .10

# ---------- びん（底は丸い） ----------
CX = 540; JW = 620.0; XL, XR = CX - JW / 2, CX + JW / 2; YT, YB = 560.0, 1500.0; RC = JW / 2
REST = (CX, YB - RAD[TOP])

def simulate():
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, 2400); sp.damping = .55; sp.iterations = 30
    pts = [(XL, -600)] + [(CX - RC * math.cos(a), YB - RC + RC * math.sin(a)) for a in np.linspace(0, math.pi, 41)] + [(XR, -600)]
    for a, b in zip(pts[:-1], pts[1:]):
        s = pymunk.Segment(sp.static_body, a, b, 3.0); s.friction = 0; s.elasticity = .25; sp.add(s)
    bodies = {}; nid = [0]
    def add(l, x, y, r, vel, born):
        b = pymunk.Body((RAD[l] / RAD[0]) ** 2, float("inf")); b.position = (x, y); b.velocity = vel; c = pymunk.Circle(b, r); c.friction = 0; c.elasticity = .25
        sp.add(b, c); i = nid[0]; nid[0] += 1; bodies[i] = [b, c, l, born, r]; return i
    rng = np.random.default_rng(int(os.environ.get("SEED", "11"))); DX = rng.uniform(XL + 60, XR - 60, NM)
    frames = []; events = []; k = 0; dt = 1 / (FPS * SUB); tlast = TD0; tsun = None; fi = 0
    while True:
        tf = fi / FPS
        for q in range(SUB):
            t = tf + q * dt
            while k < NM and t >= TD[k]: add(0, float(DX[k]), -40.0, RAD[0], (0, 900), t - 1); k += 1
            ids = list(bodies); merged = True
            while merged:                                                 # ふれている同じ段を合体
                merged = False; ids = list(bodies)
                for ai in range(len(ids)):
                    A = bodies[ids[ai]]
                    if t - A[3] < AGE: continue
                    for bi in range(ai + 1, len(ids)):
                        B = bodies[ids[bi]]
                        if B[2] != A[2] or t - B[3] < AGE: continue
                        d = A[0].position.get_distance(B[0].position)
                        if d <= A[4] + B[4] + 1.5:
                            l = A[2]; x, y = (A[0].position + B[0].position) / 2; v = (A[0].velocity + B[0].velocity) / 2
                            for Z in (A, B): sp.remove(Z[0], Z[1])
                            del bodies[ids[ai]], bodies[ids[bi]]
                            n = add(l + 1, x, y, RAD[l], (v.x, v.y - 180), t); events.append((t, l + 1, float(x), float(y), n)); tlast = t; merged = True
                            if l + 1 == TOP: tsun = t
                            break
                    if merged: break
            stall = max(0.0, t - tlast - .4); acc = 700 + 2600 * stall     # 同じ段どうしは引き合う（待つほど強く）
            stall = max(0.0, t - tlast); acc = 700                         # 同じ段どうしは、少し引き合う
            by = {}
            for i, v in bodies.items(): by.setdefault(v[2], []).append(v)
            pair = None
            if stall > STALL and k >= NM:                                 # 雨のあと、相手に届かず待たされた組（いちばん小さい段）は、ほかの星をすりぬけて相手へ向かう
                for l in sorted(by):
                    if len(by[l]) >= 2:
                        vs = by[l]; pair = min(((a, b) for ia, a in enumerate(vs) for b in vs[ia + 1:]), key=lambda ab: ab[0][0].position.get_distance(ab[1][0].position)); break
            for l, vs in by.items():
                if len(vs) < 2: continue
                for v in vs:
                    o = min((w for w in vs if w is not v), key=lambda w: v[0].position.get_distance(w[0].position)); dv = o[0].position - v[0].position; n = dv.length or 1
                    v[0].apply_force_at_world_point(tuple(dv / n * acc * v[0].mass), v[0].position)
            if pair:
                for a, b in (pair, pair[::-1]):
                    a[1].sensor = True; dv = b[0].position - a[0].position; n = dv.length or 1; a[0].velocity = tuple(dv / n * 1300)
            for i, v in bodies.items():
                e = (t - v[3]) / GROW
                if v[2] > 0 and e < 1.05:
                    f = min(1.0, max(0.0, e)); f = f * f * (3 - 2 * f); r = RAD[v[2] - 1] + (RAD[v[2]] - RAD[v[2] - 1]) * f
                    if abs(r - v[4]) > 1e-6: v[1].unsafe_set_radius(r); v[4] = r
            sp.step(dt)
        frames.append(np.array([(i, v[2], v[0].position.x, v[0].position.y, v[4]) for i, v in bodies.items()], np.float32).reshape(-1, 5))
        fi += 1
        if tsun is not None and tf > tsun + HOLD: break
        if tf > TMAX: break
    return frames, events, tsun
def load():
    key = hashlib.md5(repr((os.environ.get("SEED", "11"), IVS, IVE, open(__file__, encoding="utf-8").read().split("def load")[0])).encode()).hexdigest()[:10]
    p = f"build_mergeloop/sim_{key}.pkl"; os.makedirs("build_mergeloop", exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    d = simulate(); pickle.dump(d, open(p, "wb")); return d
FR, EV, TSUN = load()
NF = len(FR) - 1; DUR = NF / FPS
EVT = np.array([e[0] for e in EV])

# ふき上がる月（計算で動かす。びんの口から上へ出ていく）
_r = np.random.default_rng(3); FT = TB + np.sort(_r.uniform(0, TBL, NM)); FVX = _r.uniform(-240, 240, NM); FVY = -_r.uniform(2900, 3900, NM); FX0 = CX + _r.uniform(-60, 60, NM); FY0 = REST[1] + _r.uniform(-60, 40, NM)
def fountain(t):
    e = t - FT; m = e > 0; x = FX0 + FVX * e; y = FY0 + FVY * e + 1200 * e * e; m &= (y > -80) & (FVY + 2400 * e < 0); return x[m], y[m], (FVX)[m], (FVY + 2400 * e)[m]

# ---------- 音 ----------
def notes():
    out = [(TB, .15, .7), (TB + .09, .4, .7), (TB + .18, .65, .72), (TB + .27, .9, .75)]; last = -9
    seen = {}                                                             # はじめの月がびんの底に当たる音（はね返った瞬間）
    for fi in range(1, len(FR)):
        if fi / FPS > TD[NSLOW] + 1.0: break
        for i, l, x, y, r in FR[fi].tolist():
            if l: continue
            py, pv, done = seen.get(i, (y, 0.0, False)); v = y - py
            if not done and pv > 6 and v < pv * .3: out.append((fi / FPS, .7 + .05 * (int(i) % 4), .5)); done = True
            seen[i] = (y, v, done)
    for t, l, x, y, n in EV:
        if l == TOP: out += [(t, .1, .85), (t + .08, .35, .8), (t + .16, .6, .8), (t + .24, .85, .85)]; continue
        if l == 1 and t - last < .17: continue
        last = t; u = .92 - .11 * (l - 1) + (.0, .05, -.04)[len(out) % 3]; out.append((t, u, .6 + .035 * l))
    return out
def audio(path):
    A = T.Audio(DUR, lo=57, hi=90, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    under = K.pad([(K.CANON[i % 8][0], K.CANON[i % 8][0] + 12) for i in range(int(DUR / 2.4) + 1)], 2.4, DUR, gain=.028)
    return A.write(path, room=(.20, 1.5), under=under)

# ---------- 絵 ----------
IX = [156 + 96 * k for k in range(NL)]; IY = 372
def build_static():
    bg = T.background(center=(CX, 1000)); rs = np.random.default_rng(5)
    im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(150):
        x, y = rs.uniform(0, W), rs.uniform(0, H); b = int(rs.uniform(40, 130)); r = rs.choice([1, 1, 1, 2]); d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20), 255))
    T.fit_text(d, (W / 2, 176), T.tr("同じ星がふれると、合体して1つ大きい星になる", "Same stars touch, they merge into a bigger one"), 44, 840, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 250), T.tr("月256個は、ぜんぶ合体できる？", "Can 256 Moons all merge into one?"), 54, 840, (255, 226, 122, 255))
    S = 2; fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); f = ImageDraw.Draw(fr); col = (176, 190, 226, 170); o = 6
    f.rounded_rectangle([(XL - o) * S, (YT - 400) * S, (XR + o) * S, (YB + o) * S], radius=int((RC + o) * S), outline=col, width=3 * S)
    f.rectangle([0, 0, W * S, YT * S], fill=(0, 0, 0, 0))
    f.ellipse([(XL - o - 10) * S, (YT - 11) * S, (XR + o + 10) * S, (YT + 11) * S], outline=(176, 190, 226, 150), width=3 * S)
    hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); h = ImageDraw.Draw(hi)
    h.rounded_rectangle([(XL + 16) * S, (YT + 50) * S, (XL + 30) * S, (YB - 330) * S], radius=7 * S, fill=(255, 255, 255, 30)); h.rounded_rectangle([(XR - 24) * S, (YT + 140) * S, (XR - 18) * S, (YB - 380) * S], radius=3 * S, fill=(255, 255, 255, 16))
    fr = Image.alpha_composite(fr, hi.filter(ImageFilter.GaussianBlur(5 * S)))
    fr = np.asarray(fr.resize((W, H), Image.LANCZOS), np.float32) / 255; x0, x1, y0, y1 = int(XL) - 30, int(XR) + 30, int(YT) - 20, int(YB) + 16
    pm = np.dstack([fr[y0:y1, x0:x1, :3] * fr[y0:y1, x0:x1, 3:4], fr[y0:y1, x0:x1, 3:4]])
    return np.asarray(im.convert("RGB"), np.float32) / 255, pm, (x0, y0)
BG, FRONT, FXY = build_static()
ICON = [spr(l, 24.0) for l in range(NL)]; MOON = spr(0, RAD[0])

def put(buf, pm, pts):
    h, w = pm.shape[:2]
    if max(abs(pts[0][0] - pts[-1][0]), abs(pts[0][1] - pts[-1][1])) < 1.2: pts = pts[-1:]
    xs = [p[0] - w / 2 for p in pts]; ys = [p[1] - h / 2 for p in pts]; x0, y0 = int(math.floor(min(xs))), int(math.floor(min(ys)))
    ww, hh = int(math.ceil(max(xs))) - x0 + w + 2, int(math.ceil(max(ys))) - y0 + h + 2; acc = np.zeros((hh, ww, 4), np.float32)
    for fx, fy in zip(xs, ys): acc += cv2.warpAffine(pm, np.float32([[1, 0, fx - x0], [0, 1, fy - y0]]), (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    T._over(buf, acc / len(pts), x0, y0)

def make_frame(fi):
    fi = fi % NF if fi >= NF else fi                                      # 最後のコマ＝最初のコマ
    t = fi / FPS; cur = FR[fi]; prev = FR[max(0, fi - 1)]; pp = {int(r[0]): (r[2], r[3]) for r in prev}; buf = BG.copy()
    nd = int(np.searchsorted(EVT, t, "right")); present = np.zeros(NL, bool)
    if t < TB + TBL:                                                      # はじめの太陽：月をふき出しながら、しぼむ
        f = max(0.0, (t - TB) / TBL); r = RAD[TOP] * math.sqrt(max(0.0, 1 - f)); present[TOP] = f < 1
        if t >= TB: T.add_glow(buf, T.glow(190), REST[0], REST[1], GLOWC[TOP], gain=.5 * (1 - f))
        if r > 3: put(buf, spr(TOP, r), [(REST[0], REST[1] + (RAD[TOP] - r))])
    fx, fy, fvx, fvy = fountain(t)
    for x, y, vx, vy in zip(fx, fy, fvx, fvy):
        put(buf, MOON, [(x - vx / FPS * j / 6, y - vy / FPS * j / 6) for j in range(6, -1, -1)])
    if len(fx) or (TB <= t < TD0): present[0] = True
    for i, l, x, y, r in sorted(cur.tolist(), key=lambda v: -v[1]):
        i = int(i); l = int(l); present[l] = True; px, py = pp.get(i, (x, y))
        if l == TOP and TSUN is not None:                                 # 最後の太陽は、底のまん中へ落ち着かせる（頭の絵と同じ位置）
            w = min(1.0, max(0.0, (t - (DUR - 1.2)) / 1.0)); w = w * w * (3 - 2 * w); x, y = x + (REST[0] - x) * w, y + (REST[1] - y) * w; px, py = x, y
        put(buf, spr(l, r), [(px, py), ((px + x) / 2, (py + y) / 2), (x, y)])
    for tm, l, x, y, n in EV[max(0, nd - 40):nd]:                         # 合体した所が光る
        life = 1.6 if l == TOP else .5
        if t - tm > life: continue
        row = cur[cur[:, 0] == n]; gx, gy = (row[0, 2], row[0, 3]) if len(row) else (x, y)
        p = (t - tm) / life; T.add_glow(buf, T.glow(int(RAD[l] * 1.8)), gx, gy, GLOWC[l], gain=(.6 if l == TOP else .42) * (1 - p) ** 1.6)
    T._over(buf, FRONT, FXY[0], FXY[1])
    for l in range(NL):
        x = IX[TOP - l]; T._over(buf, ICON[l], x - ICON[l].shape[1] // 2, IY - ICON[l].shape[0] // 2, 1.0 if present[l] else .22)
    nstar = 1 if t < TB else NM - nd
    def draw(d):
        lab = T.tr("星の数", "Stars"); d.text((CX - 16, 482), lab, font=T.fnt(36), fill=(196, 202, 224, 255), anchor="rm"); d.text((CX + 10, 480), str(nstar), font=T.fnt(66), fill=(244, 244, 250, 255), anchor="lm")
    return T.to_frame(buf, draw, grain=0 if fi == 0 else fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        print("長さ", round(DUR, 2), "秒 / 合体", len(EV), "回 / 最後の月が降る", round(TD[-1], 2), "/ 太陽ができる", TSUN and round(TSUN, 2))
        mx = max(len(f) for f in FR); tops = min(float((f[:, 3] - f[:, 4]).min()) for f in FR if len(f) and (f[:, 3] > YT).any()); print("びんの中の星の数（最大）", mx)
        s = FR[-1]; print("最後の星", s.tolist(), "→ 落ち着く先", REST)
        for l in range(1, NL): print("  初めての", NAMES[l], round(min([e[0] for e in EV if e[1] == l] or [-1]), 2), "秒")
        nt = sorted(notes()); ts = np.array([x[0] for x in nt]); print("1秒ごとの音の数", list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0])); print("音のあいだの最大", round(float(np.diff(ts).max()), 2))
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, TB + .5, TD0 + 2, DUR * .5, DUR * .75, TSUN + .3, DUR]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_mergeloop/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_mergeloop/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/mergeloop1_{T.LANG}.mp4"; wav = f"build_mergeloop/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round(DUR, 2), "秒")
