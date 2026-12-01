# press.py — 木のふたが落ちるたび、打たれた上の段の玉が2倍になる。何回で、びんはいっぱい？（backlog の B「つぶすと増える」）
#   参考にした文脈（探す係 12/2）：今週の検索上位に「つぶすと増える」が4本（回る S 字 約11万回／上から押す棒 2.96万回／時計の針 2.24万回 ほか）。まねたのは「つぶすと増える」の決まりだけ
#   うちで変えたもの：つぶす物を「はずむ木のふた」にした。ふたは、いっぱいの線の高さから落ち、玉の山に当たると同じ高さまではね返る（落ちる高さだけで決まる）。
#           玉が積もるほど落ちる高さが小さくなるので、当たる間かくが自然につまる（床に落としたコインが止まる前に速くなるのと同じ）。拍を手で速めていない
#   決まり：ふたが山に当たった瞬間、いちばん上の玉（上に玉がのっていない玉。当たった高さから直径 DEPTH 個ぶんまで）が、1個ずつ2個に分かれる（もとの玉の中に並んで生まれ、GROW 秒でふくらむ）。
#           生まれた玉は、その回の色。古い玉は色を変えない → 下から上へ、色の地層になる
#   結末：山が線にとどいて、ふたが落ちられなくなったら「いっぱい」。そのあと底板がひらいて玉が全部ぬけ、新しい玉が1つ生まれて、頭のコマにつながる（中身でループ。loopify は使わない）
#   音：ふたが当たった瞬間だけ（材質は MAT）。高さは、その時の和音（カノン進行）の音で、山が高くなるほど高い。間かくが長い時は下から上へ2〜3音、短くなったら1音
#   押し合いは pymunk（まさつなし・回転なし）。乱数は、分かれる向きの小さなゆらぎだけ（SEED）
#   python3 tools/press.py [info|stills|all]     LANG_OUT=en で英語
import math, os, sys, pickle, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "bamboo")
SEED = int(os.environ.get("SEED", "2"))
R = float(os.environ.get("R", "10")); DEPTH = float(os.environ.get("DEPTH", "2.5"))      # 玉の半径、打たれるのは「上に玉がのっていない玉」のうち、当たった高さから直径 DEPTH 個ぶんまで
GL = float(os.environ.get("GL", "7400"))                                                # ふたにかかる重力（px/秒²）
CX = 540; JW = 600.0; XL, XR = CX - JW / 2, CX + JW / 2; YT, YB = 540.0, 1540.0; LH = 58.0  # びんの内のり。YT＝いっぱいの線（ふたの下の面が止まっている高さ）、YB＝底
GROW = .20; SUB = 4; HOLD = 1.4; SLIDE = .28; BIRTH = .38; TAIL = .30
GB = 2600.0; VUP = float(os.environ.get("VUP", "260"))

def simulate():
    """先に全部計算する。コマごとの玉 [(番号, x, y, 半径, 生まれた回)]、ふたの下の面の高さ、当たりの出来事、時刻いろいろ を返す"""
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, GB); sp.damping = .18; sp.iterations = 25
    def seg(a, b, rad=30.0):
        s = pymunk.Segment(sp.static_body, a, b, rad); s.friction = 0; s.elasticity = 0; sp.add(s); return s
    seg((XL - 30, YT - 400), (XL - 30, YB + 30)); seg((XR + 30, YB + 30), (XR + 30, YT - 400)); floor = seg((XL - 30, YB + 30), (XR + 30, YB + 30))   # 厚い壁と底（玉が押されても、すりぬけない）
    lid = pymunk.Body(body_type=pymunk.Body.KINEMATIC); lid.position = (CX, YT - LH / 2); ls = pymunk.Poly.create_box(lid, (JW - 4, LH)); ls.friction = 0; ls.elasticity = 0; sp.add(lid, ls)
    rng = np.random.default_rng(SEED); balls = {}; nid = [0]
    def add(x, y, r, born, gen, vel=(0, 0)):
        b = pymunk.Body(1, float("inf")); b.position = (x, y); b.velocity = vel; c = pymunk.Circle(b, r); c.friction = 0; c.elasticity = 0; sp.add(b, c)
        i = nid[0]; nid[0] += 1; balls[i] = [b, c, born, r, gen]; return i
    add(CX, YB - R, R, -9, 0)
    dt = 1 / (FPS * SUB); fy = YT; vy = 0.0; ev = []; frames = []; lids = []; done = None; t_open = t_close = t_birth = t_end = None; fy_rest = None; fi = 0; floor_on = True
    while True:
        frames.append(np.array([(i, v[0].position.x, v[0].position.y, v[3], v[4]) for i, v in balls.items()], np.float32).reshape(-1, 5)); lids.append(fy)
        if t_end is not None and fi / FPS >= t_end: break
        fi += 1
        for q in range(SUB):
            t = (fi - 1) / FPS + (q + 1) * dt
            if done is None:
                vy += GL * dt; fy += vy * dt
                top = min(v[0].position.y - v[3] for v in balls.values())
                if vy > 0 and fy >= top:
                    fy = top; h = fy - YT
                    P = np.array([(v[0].position.x, v[0].position.y) for v in balls.values()]); ids = list(balls.keys())
                    over = (np.abs(P[:, None, 0] - P[None, :, 0]) < R * .95) & (P[None, :, 1] < P[:, None, 1] - R * .6)      # j が i の真上あたりにのっている
                    tch = [ids[k] for k in np.where(~over.any(1))[0] if P[k, 1] - balls[ids[k]][3] <= fy + DEPTH * 2 * R and t - balls[ids[k]][2] > GROW * .6]
                    if h < R * .5:
                        done = t; vy = 0.0; fy_rest = fy; ev.append((t, 0, len(balls), h, fy, []))
                    else:
                        n = len(ev) + 1; kids = []
                        for i in tch:
                            v = balls[i]; b = v[0]; x, y = b.position; th = rng.uniform(-.45, .45) + (math.pi if rng.random() < .5 else 0); dx, dy = .5 * R * math.cos(th), .5 * R * math.sin(th)
                            b.position = (x - dx, y - dy); v[1].unsafe_set_radius(R * .5); v[3] = R * .5; v[2] = t
                            kids.append((i, add(x + dx, y + dy, R * .5, t, n, b.velocity)))
                        ev.append((t, len(tch), len(balls), h, fy, kids)); vy = -math.sqrt(2 * GL * h)
                if fy < YT: fy = YT; vy = 0.0
                lid.velocity = (0, vy)
            else:
                lid.velocity = (0, 0)
                if t_open is None and t >= done + HOLD: t_open = t; sp.remove(floor); floor_on = False
                if t_open is not None:
                    fy = fy_rest + (YT - fy_rest) * T.sstep(t_open, t_open + .5, t)
                    if t_close is None and all(v[0].position.y - v[3] > YB + 24 for v in balls.values()): t_close = t
                    if t_close is not None and not floor_on and t >= t_close + SLIDE:
                        floor = seg((XL - 30, YB + 30), (XR + 30, YB + 30)); floor_on = True; t_birth = t; add(CX, YB - R, R * .02, t, -1); t_end = t + BIRTH + TAIL
            lid.position = (CX, fy - LH / 2)
            for i, v in list(balls.items()):
                if v[4] == -1:                                                                   # 最後に生まれる1個（頭のコマと同じ場所で、0 からふくらむ）
                    f = T.sstep(0, 1, (t - v[2]) / BIRTH); r = R * max(.02, f); v[0].position = (CX, YB - r); v[0].velocity = (0, 0)
                    if abs(r - v[3]) > 1e-6: v[1].unsafe_set_radius(r); v[3] = r
                    continue
                e = (t - v[2]) / GROW
                if v[2] > -1 and e < 1.05:
                    f = min(1.0, max(0.0, e)); f = f * f * (3 - 2 * f); r = R * (.5 + .5 * f)
                    if abs(r - v[3]) > 1e-6: v[1].unsafe_set_radius(r); v[3] = r
                vx_, vy_ = v[0].velocity
                if done is None and vy_ < -VUP: v[0].velocity = (vx_, -VUP)                      # 生まれた玉どうしの押し合いで、玉が上へ飛びはねないようにする（上向きの速さに上限）
                if v[0].position.y > H + 400: sp.remove(v[0], v[1]); del balls[i]
            sp.step(dt)
    return dict(frames=frames, lids=np.array(lids, np.float32), ev=ev, done=done, t_open=t_open, t_close=t_close, t_birth=t_birth, t_end=t_end, fy_rest=fy_rest)
def load():
    key = hashlib.md5(repr((SEED, R, DEPTH, GL, VUP, JW, YT, YB, LH, GROW, SUB, HOLD, SLIDE, BIRTH, TAIL, GB, open(__file__, encoding="utf-8").read().split("def load")[0])).encode()).hexdigest()[:10]
    p = f"build_press/sim_{key}.pkl"; os.makedirs("build_press", exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    d = simulate(); pickle.dump(d, open(p, "wb")); return d
D = load(); FR = D["frames"]; LID = D["lids"]; EV = D["ev"]; HITS = [e for e in EV if e[1] > 0]; NHIT = len(HITS); TDONE = D["done"]; NF = len(FR) - 1; DUR = NF / FPS
EVT = np.array([e[0] for e in EV]); NMAX = EV[-1][2]


# ---------- 音 ----------
def notes():
    out = []
    for k, (t, n, tot, h, fy, kids) in enumerate(EV):
        fill = 1 - max(0.0, h) / (YB - 2 * R - YT); u0 = .06 + .66 * fill; gap = EV[k + 1][0] - t if k + 1 < len(EV) else 9.0
        if k == len(EV) - 1: out += [(t, .55, .74), (t + .06, .75, .76), (t + .12, .95, .8)]; continue      # ふたが止まる：和音を下から上へ
        m = 1 if (n <= 1 or gap < .36) else 2 if (n == 2 or gap < .62) else 3
        if gap < .09: continue                                                                             # 止まる直前の、ごく短いはね返りは鳴らさない（次の音と重なる）
        for j in range(m): out.append((t + .045 * j, u0 + .13 * j + (.0, .05, -.04)[k % 3], (.80 if gap >= .36 else .66) - .04 * j))
    return out
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=62, hi=88, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    return A.write(path)

# ---------- 絵 ----------
STOPS = [(246, 226, 172), (240, 162, 94), (222, 102, 106), (172, 110, 196), (98, 122, 214), (116, 196, 226)]   # クリーム → 橙 → 紅 → すみれ → 藍 → 空（下から上へ）
NCOL = 24
def pal(k):
    x = k / (NCOL - 1) * (len(STOPS) - 1); i = min(len(STOPS) - 2, int(x)); f = x - i; return tuple(int(round(STOPS[i][c] * (1 - f) + STOPS[i + 1][c] * f)) for c in range(3))
def cidx(gen): return 0 if gen <= 0 else min(NCOL - 1, int(round(gen / NHIT * (NCOL - 1))))
_sp = {}
def spr(ci, r):
    q = max(1, int(round(r * 2))); key = (ci, q)
    if key not in _sp: _sp[key] = T.sprite(pal(ci), q / 2)
    return _sp[key]
PLY = 26                                                                  # 底板の厚み
def build_static():
    bg = T.background(center=(CX, 1040)); im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([XL, YT - 96, XR, YB], fill=(150, 170, 255, 8))                                    # びんの中は、ほんの少し明るい
    for x0, x1 in ((XL - 44, XL - 18), (XR + 18, XR + 44)):                                        # いっぱいの線（びんの外の、短いしるし）
        d.line([x0, YT, x1, YT], fill=(255, 226, 122, 150), width=3)
    T.fit_text(d, (W / 2, 176), T.tr("木のふたが落ちるたび、打たれた段の玉が2倍", "Each time the lid lands, the top layer doubles"), 44, 840, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 248), T.tr("何回で、びんはいっぱいになる？", "How many drops until the jar is full?"), 52, 840, (255, 226, 122, 255))
    S = 2; fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); f = ImageDraw.Draw(fr); col = (176, 190, 226, 170); o = 5   # ガラスの筒（手前に重ねる。底は木の板）
    for x in (XL - o, XR + o): f.line([x * S, (YT - 96) * S, x * S, (YB + PLY) * S], fill=col, width=3 * S)
    f.ellipse([(XL - o - 9) * S, (YT - 96 - 9) * S, (XL - o + 3) * S, (YT - 96 + 3) * S], fill=col); f.ellipse([(XR + o - 3) * S, (YT - 96 - 9) * S, (XR + o + 9) * S, (YT - 96 + 3) * S], fill=col)   # 口のふちの丸み
    hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); h = ImageDraw.Draw(hi)
    h.rounded_rectangle([(XL + 14) * S, (YT - 40) * S, (XL + 27) * S, (YB - 70) * S], radius=7 * S, fill=(255, 255, 255, 30)); h.rounded_rectangle([(XR - 22) * S, (YT + 120) * S, (XR - 16) * S, (YB - 160) * S], radius=3 * S, fill=(255, 255, 255, 16))
    fr = Image.alpha_composite(fr, hi.filter(ImageFilter.GaussianBlur(5 * S)))
    fr = np.asarray(fr.resize((W, H), Image.LANCZOS), np.float32) / 255; x0, x1, y0, y1 = int(XL) - 30, int(XR) + 30, int(YT) - 120, int(YB) + PLY + 6
    pm = np.dstack([fr[y0:y1, x0:x1, :3] * fr[y0:y1, x0:x1, 3:4], fr[y0:y1, x0:x1, 3:4]])
    return np.asarray(im.convert("RGB"), np.float32) / 255, pm, (x0, y0)
BG, FRONT, FXY = build_static()
LIDW = T.wood_stack(int(JW - 6), int(LH // 2), 2, seed=3, gap=1); LIDPM = np.dstack([LIDW[..., :3] * LIDW[..., 3:4], LIDW[..., 3:4]])
PLANK = T.wood_stack(int(JW + 56), PLY, 1, seed=8, gap=0, tones=(np.array([.62, .47, .32], np.float32), np.array([.50, .36, .24], np.float32)))
GL_HIT = T.glow(int(R * 1.5))

def put(buf, pm, pts):
    """色に濃さをかけ済みの絵を、小数の位置で置く。1コマの中で動いた分は平均して流す"""
    h, w = pm.shape[:2]
    if max(abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1]) for p in pts) < 1.2: pts = pts[-1:]
    xs = [p[0] - w / 2 for p in pts]; ys = [p[1] - h / 2 for p in pts]; x0, y0 = int(math.floor(min(xs))), int(math.floor(min(ys)))
    ww, hh = int(math.ceil(max(xs))) - x0 + w + 2, int(math.ceil(max(ys))) - y0 + h + 2; acc = np.zeros((hh, ww, 4), np.float32)
    for fx, fy in zip(xs, ys): acc += cv2.warpAffine(pm, np.float32([[1, 0, fx - x0], [0, 1, fy - y0]]), (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    T._over(buf, acc / len(pts), x0, y0)
def lid_path(fi):
    """このコマの中で、ふたの下の面が通った高さ（当たった瞬間をはさむ）"""
    t0, t1 = (fi - 1) / FPS, fi / FPS; a = float(LID[max(0, fi - 1)]); b = float(LID[fi]); mid = [e[4] for e in EV if t0 < e[0] <= t1]
    if not mid: return [a + (b - a) * q for q in (0, .25, .5, .75, 1)]
    m = float(mid[0]); return [a, (a + m) / 2, m, m, (m + b) / 2, b]
def plank_dx(t):
    to, tc = D["t_open"], D["t_close"]
    if t < to: return 0.0
    if t < tc: return (JW + 70) * T.sstep(to, to + SLIDE, t)
    return (JW + 70) * (1 - T.sstep(tc, tc + SLIDE, t))
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS; cur = FR[fi]; prev = FR[max(0, fi - 1)]; pp = {int(r[0]): (r[1], r[2]) for r in prev}; buf = BG.copy()
    nd = int(np.searchsorted(EVT, t, "right")); nh = sum(1 for e in EV[:nd] if e[1] > 0); pos = {}
    dx = plank_dx(t)
    if dx < JW + 60: T.paste(buf, PLANK, int(round(XL - 28 + dx)), int(YB + 1))                 # 底の木の板（最後に横へすべってひらく）
    for i, x, y, r, gen in cur.tolist():
        i = int(i); pos[i] = (x, y); px, py = pp.get(i, (x, y)); T.blit_mb(buf, spr(cidx(int(gen)), r), [(px, py), ((px + x) / 2, (py + y) / 2), (x, y)])
    for (tm, n, tot, h, fy, kids) in EV[max(0, nd - 6):nd]:                                       # 打たれて分かれた所が、その回の色で光る
        p = (t - tm) / .42
        if p >= 1 or not n: continue
        col = pal(cidx(nh if tm == EV[nd - 1][0] else sum(1 for e in EV if e[1] > 0 and e[0] <= tm)))
        for a, b in kids:
            if a in pos and b in pos: T.add_glow(buf, GL_HIT, (pos[a][0] + pos[b][0]) / 2, (pos[a][1] + pos[b][1]) / 2, col, gain=.34 * (1 - p) ** 1.6)
    ly = lid_path(fi); put(buf, LIDPM, [(CX, y - LH / 2) for y in ly])                            # 木のふた
    T._over(buf, FRONT, FXY[0], FXY[1])
    ended = TDONE is not None and t >= TDONE; reset = t >= D["t_birth"]
    def draw(d):
        fade = 1 - T.sstep(D["t_open"], D["t_close"], t); k = 0                                   # 右の外：ふたが当たった高さのしるし（1回に1本。その回の色）
        for (tm, n, tot, h, fy, kids) in EV[:nd]:
            if not n: continue
            k += 1; c = pal(cidx(k)); e = t - tm; a = int((150 + 105 * max(0, 1 - e / .5)) * fade); L = 20 + 12 * max(0, 1 - e / .5)
            if a > 3: d.line([XR + 20, fy, XR + 20 + L, fy], fill=c + (a,), width=3)
        n_show, b_show = (0, 1) if reset else (nh, len(cur)) if not ended else (NHIT, NMAX)
        colr = (255, 226, 122, 255) if (ended and not reset) else (244, 244, 250, 255); lab = (196, 202, 224, 255)
        d.text((CX - 150, 372), str(n_show), font=T.fnt(68), fill=colr, anchor="rm"); d.text((CX - 138, 378), T.tr("回", "drops"), font=T.fnt(T.tr(36, 32)), fill=lab, anchor="lm")
        d.text((CX + 190, 372), str(b_show), font=T.fnt(68), fill=colr, anchor="rm"); d.text((CX + 202, 378), T.tr("個", "balls"), font=T.fnt(T.tr(36, 32)), fill=lab, anchor="lm")
    return T.to_frame(buf, draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        print("長さ", round(DUR, 2), "秒 / 当たり", NHIT, "回 / いっぱい", round(TDONE, 2), "秒 / 玉", NMAX, "個 / ふたの止まった高さ（線から）", round(D["fy_rest"] - YT, 1), "px")
        print("底がひらく", round(D["t_open"], 2), "/ 全部ぬける", round(D["t_close"], 2), "/ 新しい玉", round(D["t_birth"], 2))
        for k, (t, n, tot, h, fy, kids) in enumerate(EV):
            if k < 12 or k % 5 == 0 or k > len(EV) - 6: print(f"  {k + 1:3d}回め {t:6.2f}秒 打たれた {n:3d} → {tot:4d}個  落ちた高さ {h:6.1f}")
        ts = EVT; print("間かく 最大", round(float(np.diff(ts).max()), 2), "最小", round(float(np.diff(ts).min()), 3)); print("1秒ごとの当たり", [int(x) for x in np.histogram(ts, bins=np.arange(0, TDONE + 1, 1.0))[0]])
        hi = [float((f[:, 2] - f[:, 3]).min()) for f in FR[: int(TDONE * FPS)]]; print("玉がいちばん高く上がった y", round(min(hi), 1), "（線は", YT, "）")
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.3, DUR * .5, TDONE - 1.0, TDONE + .7, D["t_open"] + .6, NF / FPS]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_press/s_{T.LANG}_{x:05.2f}.jpg", quality=92); print(f"build_press/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/press1_{T.LANG}.mp4"; wav = f"build_press/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")

