# whalefall_deep2.py — 深海の段階を、ひとつながりの時間 p で少しずつ変える（持ち主「全ての変化は徐々に」「生き物も蠢いてほしい、ゆっくりでいいので足とか」「集まってきて欲しい」）
#   p：0 = 沈んできたクジラが底に着く前、1 = 段階1、2 = 段階2、3 = 段階3、4 = 段階4。整数の p ではループ（192秒）、p から p+1 へは 384秒かけて変わる
#   生き物は、来るときは画面の端から歩いて（泳いで）くる。去るときは端へ歩いていく。骨や泥につく生き物（イガイ・イソギンチャク・ガラス海綿）は小さく生まれて育つ
#   動きはゆっくり：歩く速さは 1秒に数px〜十数px。脚はゆっくり動かす。文字は出さない
#   python3 tools/whalefall_deep2.py koma ／ loop <p> ／ trans <p0>  → build_whalefall/d2_loop<p>.mp4 ／ d2_trans<p0>.mp4
import math, os, sys, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whalefall_deep as D
import whalefall_creatures as C
K = D.K; W, H, FPS, L, FY, CX, BD, PXM = D.W, D.H, D.FPS, D.L, D.FY, D.CX, D.BD, D.PXM
TR = 384.0                                                        # 段階のあいだ：384秒（192秒ループの2回ぶん。歩きまわる動きがつながる）
SLOW = .5
def cl(x): return min(1.0, max(0.0, x))
def ss(x): x = cl(x); return x * x * (3 - 2 * x)
def mixc(a, b, u): return tuple(np.array(a) * (1 - u) + np.array(b) * u)
R = np.random.default_rng(101)
# ---- 生き物（役者）：来る時期 pin、去る時期 pout（p の単位）、ふるまい mode ----
A = []
def add(kind, f, n, size, col, mode, home, pin, pout, amp=30, sh=2, layer="front"):
    for i in range(n):
        x, y = home(i); A.append(dict(onbone=getattr(home, "bone", False), kind=kind, f=f, size=size, col=col, mode=mode, x=x, y=y, pin=R.uniform(*pin), pout=R.uniform(*pout),
                                      ph=R.uniform(0, 6.28), fl=bool(R.integers(0, 2)), amp=amp * R.uniform(.6, 1.2), sh=sh, layer=layer, ang=R.uniform(-.12, .12)))
_bx = np.nonzero(D.BODY.any(0))[0]; _bx0, _bx1 = _bx.min(), _bx.max()
TOPB = np.array([np.argmax(D.BODY[:, x] > 0) if D.BODY[:, x].any() else -1 for x in range(W)])
TOPN = np.array([np.argmax(D.BONE[:, x] > 0) if D.BONE[:, x].any() else -1 for x in range(W)])
def around_body(i):
    x = R.uniform(_bx0 + 80, _bx1 - 80); y = TOPB[int(x)] - R.uniform(20, 120) if R.random() < .75 else R.uniform(FY - 60, FY - 20); return x, y
def floor_x(x0=120, x1=W - 120): return lambda i: (R.uniform(x0, x1), FY + 12 + R.uniform(-3, 6))
def on_bone(x0=260, x1=1720):
    def g(i):
        while True:
            x = int(R.uniform(x0, x1))
            if TOPN[x] > 0: return x, TOPN[x] + 4
    g.bone = True; return g
add("hagfish", C.hagfish, 16, 1.0 * PXM, (.52, .45, .46), "swim", around_body, (.45, .95), (1.25, 1.9), 50)
add("rattail", C.rattail, 3, .7 * PXM, (.34, .40, .46), "swim", lambda i: ((240, 560), (420, 470), (1780, 610))[i], (.55, .95), (1.5, 2.3), 40, 3, "back")
add("rattail", C.rattail, 1, .7 * PXM, (.34, .40, .46), "swim", lambda i: (1520, 520), (.6, .9), (99, 99), 60, 3, "back")
add("crab", C.tanner_crab, 4, .9 * PXM, (.66, .44, .36), "walk", lambda i: ((230, FY + 12), (390, FY + 12), (1640, FY + 12), (1770, FY + 12))[i], (.5, .95), (1.7, 2.6), 40, 3)
add("snail", C.snail, 26, 14, (.66, .56, .44), "walk", floor_x(), (1.35, 1.95), (3.2, 3.9), 10, 1)
add("squat", C.squat_lobster, 22, 22, (.86, .46, .38), "climb", on_bone(), (1.45, 1.95), (3.2, 3.85), 6, 1)
add("squat", C.squat_lobster, 8, 22, (.86, .46, .38), "climb", on_bone(), (2.2, 2.8), (99, 99), 6, 1)
add("squat", C.squat_lobster, 4, 22, (.86, .46, .38), "climb", on_bone(600, 1500), (1.5, 1.9), (99, 99), 6, 1)
add("isopod", C.isopod, 1, .4 * PXM, (.66, .64, .62), "walk", lambda i: (1660, FY + 14), (1.6, 1.85), (2.25, 2.5), 30, 2)
add("octopus", C.octopus, 1, .7 * PXM, (.74, .44, .48), "walk", lambda i: (220, FY + 12), (1.65, 1.9), (2.3, 2.6), 30, 2)
add("mussel", C.mussel, 40, 22, (.44, .40, .50), "grow", on_bone(400, 1400), (2.25, 2.9), (3.25, 3.8), 0, 1)
add("sponge", C.glass_sponge, 9, 60, (.64, .74, .72), "grow", floor_x(100, 1850), (3.25, 3.95), (99, 99), 0, 2)
add("anemone", C.anemone, 22, 26, (.88, .66, .58), "grow", on_bone(200, 1500), (3.15, 3.9), (99, 99), 0, 1)
for a in A:
    if a["kind"] == "sponge": a["y"] = FY + 18 + R.uniform(-2, 4)
DUR_IN = {"swim": .35, "walk": .45, "climb": .45, "grow": .5}
def place(a, p, t):                                               # いまの位置・大きさ（いなければ None）
    ai = (p - a["pin"]) / DUR_IN[a["mode"]]; ao = (p - a["pout"]) / DUR_IN[a["mode"]]
    if ai <= 0 or ao >= 1: return None
    wx = a["amp"] * math.sin(2 * math.pi * t / L + a["ph"]); s = a["size"]; x, y = a["x"] + wx, a["y"] + (int(45 * ss(p - 3)) if a["onbone"] else 0)   # 骨が埋もれると一緒に下がる
    if a["mode"] == "grow":
        g = ss(ai) * (1 - ss(ao)); return (x, y, s * (.15 + .85 * g), a["fl"]) if g > .02 else None
    edge = -260 if a["x"] < CX else W + 260; u = ss(ai) * (1 - ss(ao))          # 0：端、1：いつもの場所
    if a["mode"] == "climb":                                      # 泥の上を端から歩いてきて、骨をのぼる
        if u < .8: return (edge + (a["x"] - edge) * u / .8, FY + 8, s, a["x"] < edge)
        return (a["x"], FY + 8 + (y - FY - 8) * (u - .8) / .2, s, a["fl"])
    return (edge + (x - edge) * u, y, s, (a["x"] < edge) if u < .999 else a["fl"])
def draw_actors(b, p, t, tanim, layer):
    groups = {}
    for a in A:
        if a["layer"] != layer: continue
        q = place(a, p, t)
        if q is None: continue
        x, y, s, fl = q; groups.setdefault((a["kind"], a["col"], a["sh"]), []).append((a, x, y, s, fl))
    for (kind, col, sh), items in groups.items():
        m = np.zeros((H, W), np.uint8)
        for (a, x, y, s, fl) in items:
            shp, ho = a["f"](tanim * SLOW + a["ph"])
            if a["mode"] == "swim" and a["ang"]:
                c_, s_ = math.cos(a["ang"]), math.sin(a["ang"]); Rm = np.array([[c_, s_], [-s_, c_]]); shp = [(np.array(p_) - .5) @ Rm + .5 for p_ in shp]; ho = [(np.array(p_) - .5) @ Rm + .5 for p_ in ho]
            C.draw(m, shp, ho, x - s / 2, y, s, fl)
        K.layer(b, m, col, sh, .3)
# ---- 骨・体・泥のしみ・細菌のマット・ホネクイハナムシ ----
MAT3P = []                                                        # 細菌のマット：1枚ずつ、来る時期と消える時期をもつ
_r = np.random.default_rng(3); _ys, _xs = np.nonzero(D.BONE)
for i in _r.integers(0, len(_ys), 90): MAT3P.append((int(_xs[i]), int(_ys[i]), _r.uniform(6, 22), _r.uniform(-15, 15), _r.uniform(2.15, 2.85), _r.uniform(3.15, 3.75)))
OSE = [(int(_xs[i]), int(_ys[i]), i, _r.uniform(2.15, 2.9), _r.uniform(3.1, 3.8)) for i in _r.integers(0, len(_ys), 220)]
TIS_EAT = cv2.resize(cv2.GaussianBlur(np.random.default_rng(9).random((H // 8, W // 8)).astype(np.float32), (0, 0), 2), (W, H))
TIS_EAT = (TIS_EAT - TIS_EAT.min()) / (TIS_EAT.max() - TIS_EAT.min())
DEADM = D.DEAD
def body_landing(q):                                               # 沈む場面の最後（中央・20°傾き・小さめ）から、底に横たわる体へ
    ys, xs = np.nonzero(DEADM); cy0, cx0 = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    sc = 1.0 + .72 * q; ang = -20 * (1 - q); by = np.nonzero(D.BODY.any(1))[0]; ty = (by.min() + by.max()) / 2
    cy = 540 + (ty - 540) * q; M = cv2.getRotationMatrix2D((cx0, cy0), ang, sc); M[0, 2] += 960 - cx0; M[1, 2] += cy - cy0
    return cv2.warpAffine(DEADM, M, (W, H), flags=cv2.INTER_LINEAR)
def scene(b, p, t, tanim):
    q = ss(p / .6)                                                 # 着地（p 0→0.6）
    d = cl(p - 1)                                                  # 体が食べられる（p 1→2）
    draw_actors(b, p, t, tanim, "back")
    m2 = ss((p - 1.5) / .5) * (1 - ss((p - 2.5) / .5))
    if m2 > 0: K.layer(b, D.MAT2, mixc((.12, .13, .15), (.22, .24, .25), m2), 2, .1 * m2)
    bury = int(45 * ss(p - 3)); bone = np.roll(D.BONE, bury, 0) if bury else D.BONE
    bcol = (.50, .50, .47) if p < 2 else mixc((.50, .50, .47), (.56, .56, .53), ss(p - 2)) if p < 3 else mixc((.56, .56, .53), (.40, .41, .40), ss(p - 3))
    if p < 2:
        ub = cl((d - .15) * 1.6)
        if ub > 0: K.layer(b, bone & ~D.BODY, mixc((.05, .08, .12), bcol, ub), 5, .4 * ub)
        if d > 0: K.layer(b, bone & D.BODY, bcol, 5, .4)
        body = body_landing(q) if p < .6 else D.BODY
        flesh = body if d <= 0 else (D.BODY & ((D.EAT > d * 1.05) * 255).astype(np.uint8)) | (D.TISSUE if d > .6 else 0)
        K.layer(b, flesh, mixc(mixc((.02, .03, .05), (.075, .095, .125), q), (.30, .19, .20), cl((d - .25) * 1.6)), 6, .4)
    else:
        K.layer(b, bone, bcol, 5, .4)
        e = cl((p - 2) / .6)                                       # 残った肉が少しずつなくなる
        if e < 1: K.layer(b, D.TISSUE & ((TIS_EAT > e) * 255).astype(np.uint8), (.30, .19, .20), 3, .25)
    mm = np.zeros((H, W), np.uint8)
    for (x, y, r, a_, p0, p1) in MAT3P:
        g = ss((p - p0) / .3) * (1 - ss((p - p1) / .3))
        if g > .05: cv2.ellipse(mm, (x, y + bury), (int(r * g), int(r * .45 * g) + 1), a_, 0, 360, 255, -1, cv2.LINE_AA)
    if mm.any(): K.layer(b, mm & cv2.dilate(bone, np.ones((7, 7), np.uint8)), (.74, .74, .70), 1, .1)
    om = np.zeros((H, W), np.uint8)
    for (x, y, i, p0, p1) in OSE:
        g = ss((p - p0) / .3) * (1 - ss((p - p1) / .3))
        if g > .05: a_ = .35 * math.sin(2 * math.pi * t / 24 + i); cv2.line(om, (x, y + bury), (int(x + 4 * g * math.sin(a_)), int(y + bury - 7 * g * math.cos(a_))), 255, 2, cv2.LINE_AA)
    if om.any(): K.layer(b, om & ~bone, (.62, .16, .18), 1, .1)
    if .7 < p < 1.6:                                               # オンデンザメ：ときどき奥をゆっくり横切る
        o = D.cross(t, 20, 150, W + 600, -900)
        if o is not None: D.put(b, C.sleeper_shark, tanim * SLOW, o, 420, 4.0 * PXM, (.18, .23, .29), True, 4)
    draw_actors(b, p, t, tanim, "front")
def band(b, bd, k, dy):                                           # 泥の帯を dy だけ下げて描く（上に回りこませない）
    if dy <= 0: bd.draw(b, 300 + k * 900, D.FCOL[k]); return
    o = (300 + k * 900) % bd.period; a = np.zeros((H, W), np.float32); s_ = np.zeros((H, W), np.float32)
    if dy < H: a[dy:] = bd.a[:H - dy, o:o + W]; s_[dy:] = bd.s[:H - dy, o:o + W]; s_[dy:dy + 60] = 0
    b *= (1 - s_)[..., None]; b += (np.array(D.FCOL[k], np.float32) - b) * a[..., None]
def frame0(p, t, tanim):
    b = D.BG.copy(); b += np.roll(D.SNOWF, int(t * H / L), 0) * .6
    fdy = int(520 * (1 - ss(p / .45)))                             # 着地のあいだ、カメラが下りて泥が下から上がってくる
    for k, bd in enumerate(D.FLOOR): band(b, bd, k, fdy)
    scene(b, p, t, tanim)
    for k in (1, 2, 3): band(b, D.FLOOR[k], k, fdy)
    return (K.finish(b) * 255).astype(np.uint8)
XF = 3.0
def loop_frame(p, t):                                              # 192秒のループ：最初の3秒は「1周あと」の絵から溶かす
    if t < XF:
        a = frame0(p, t, t + L).astype(np.float32); c = frame0(p, t, t).astype(np.float32); w = t / XF
        return (a * (1 - w) + c * w).astype(np.uint8)
    return frame0(p, t, t)
def _lf(a): return loop_frame(*a)
def _tf(a): p0, t = a; return frame0(p0 + t / TR, t % L, t + L)
def render(jobs, fn, out, seg=450):                               # 15コマ/秒で描いて1コマを2回ずつ。30秒ごとの小分けで書き出し、途中で止まっても続きから（.done のある分は飛ばす）
    from multiprocessing import Pool
    d = out[:-4] + "_seg"; os.makedirs(d, exist_ok=True); parts = []
    for s0 in range(0, len(jobs), seg):
        pf = f"{d}/{s0 // seg:04d}.mp4"; parts.append(pf)
        if os.path.exists(pf + ".done"): continue
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", pf], stdin=subprocess.PIPE)
        with Pool(2) as pool:
            for im in pool.imap(fn, jobs[s0:s0 + seg], chunksize=8): bb = im.tobytes(); pr.stdin.write(bb); pr.stdin.write(bb)
        pr.stdin.close(); pr.wait(); open(pf + ".done", "w").close()
    open(f"{d}/list.txt", "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/list.txt", "-c", "copy", out], check=True)
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "koma":
        ps = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0, .3, .6, .9, 1, 1.5, 2, 2.5, 3, 3.5, 4]
        ims = [cv2.resize(frame0(p, 50.0, 50.0)[..., ::-1], (640, 360)) for p in ps]
        while len(ims) % 3: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(f"{BD}/d2_koma.jpg", np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)])); print(f"{BD}/d2_koma.jpg")
    elif cmd == "loop": p = float(sys.argv[2]); out = f"{BD}/d2_loop{int(p)}.mp4"; render([(p, i / 15) for i in range(int(L * 15))], _lf, out); print(out)
    elif cmd == "trans": p0 = float(sys.argv[2]); out = f"{BD}/d2_trans{int(p0)}.mp4"; render([(p0, i / 15) for i in range(int(TR * 15))], _tf, out); print(out)
