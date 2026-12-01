# splitsun.py — 星は割れると、1つ小さい星2つになる。太陽を何回割ると、ぜんぶ月になる？（backlog の G4。mergecol の逆向き）
#   mergecol（月を落として合体 → 太陽）から変えたもの＝向き（合体ではなく、割れる）と結末（びんが月でいっぱいになる）
#   しくみ：びんに太陽が1つ。いちばん大きい星が、下にあるものから順に、半分に割れる（1つ小さい星2つになる）。
#           太陽→木星→天王星→海王星→地球→金星→火星→水星→月 の8段。割る回数は 1+2+4+…+128＝255 回、月は 256 個。
#           割れた2つは、もとの星の中にちょうど収まる大きさで生まれ、0.22 秒でふくらむ。押し合いは pymunk（重力・まさつなし・回転なし）
#   速さ：段が進むたびに、割る間かくが短くなる（1.1 → 0.8 → 0.55 → 0.34 → 0.2 → 0.115 → 0.068 秒）。最後の1回の前に、ひと呼吸
#   音：割れた瞬間にだけ1音（材質は MAT）。小さい星ほど高い。1秒に5回をこえる段は、2回に1回・3回に1回だけ鳴らす。太陽が底に着いた時にも1音。
#       合体の型の続きなので、少しのエコーと裏の低い持続音（カノン進行の根音）を足す（持ち主 11/27）。検査は --echo
#   python3 tools/splitsun.py [info|stills|all]     LANG_OUT=en で英語。ループは、書き出したあと tools/loopify.py
import math, os, sys, pickle, hashlib
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

# 星の絵は mergecol.py と同じもの。先頭の「星」の部分だけを読みこむ（全体を import すると、mergecol の音と絵の書き出しが走るため）
_ns = {"__name__": "mergecol_stars"}
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mergecol.py"), encoding="utf-8").read().split("# ---------- 時間割")[0], _ns)

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow")
KIDX = [0, 1, 2, 3, 4, 5, 6, 8, 9]; NL = 9; TOP = NL - 1                 # mergecol の星の番号（月・水星・火星・金星・地球・海王星・天王星・木星・太陽）
NAMES = T.tr(["月", "水星", "火星", "金星", "地球", "海王星", "天王星", "木星", "太陽"], ["Moon", "Mercury", "Mars", "Venus", "Earth", "Neptune", "Uranus", "Jupiter", "Sun"])
R0 = float(os.environ.get("R0", "23.7")); QR = 1.17
RAD = [R0 * QR ** k for k in range(TOP)] + [118.0]
GLOWC = [_ns["GLOW"][k] for k in KIDX]
def spr(l, r): return _ns["sprite"](KIDX[l], r)                         # 色に濃さをかけ済みの RGBA

# ---------- 時間割 ----------
NSPLIT = 2 ** TOP - 1                                                   # 255
IV = [None, None, 1.1, .8, .55, .34, .2, .115, .068]                    # 段ごとの、割る間かく（秒）
T1 = 1.5; PAUSE = 1.5; HOLD = 3.4
ST = []; STAGE = []                                                     # 割る時刻、その段
t_ = T1; ST.append(t_); STAGE.append(1)
for g in range(2, TOP + 1):
    for j in range(2 ** (g - 1)): t_ += IV[g]; ST.append(t_); STAGE.append(g)
ST[-1] = ST[-2] + PAUSE; TLAST = ST[-1]; DUR = TLAST + HOLD; NF = int(DUR * FPS)
GROW = .22; SUB = 4

# ---------- びん ----------
CX = 540; JW = float(os.environ.get("JW", "620")); XL, XR = CX - JW / 2, CX + JW / 2; YT, YB, RC = 530.0, 1440.0, 70.0

def simulate():
    """押し合いを先に全部計算する。コマごとの [(番号, 段, x, y, 半径)]、割れた出来事、ねらわれている星 を返す"""
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, 2400); sp.damping = .35; sp.iterations = 30
    pts = [(XL, YT - 400), (XL, YB - RC)] + [(XL + RC - RC * math.cos(a), YB - RC + RC * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)[1:]] \
        + [(XR - RC + RC * math.sin(a), YB - RC + RC * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)] + [(XR, YT - 400)]
    for a, b in zip(pts[:-1], pts[1:]):
        s = pymunk.Segment(sp.static_body, a, b, 3.0); s.friction = 0; s.elasticity = 0; sp.add(s)
    bodies = {}; nid = [0]
    def add(l, x, y, r, vel, born):
        b = pymunk.Body((RAD[l] / RAD[0]) ** 2, float("inf")); b.position = (x, y); b.velocity = vel; c = pymunk.Circle(b, r); c.friction = 0; c.elasticity = 0
        sp.add(b, c); i = nid[0]; nid[0] += 1; bodies[i] = [b, c, l, born, r]; return i
    add(TOP, CX, YT + RAD[TOP] + 6, RAD[TOP], (0, 260), -9)
    rng = np.random.default_rng(7); frames = []; events = []; armed = []; k = 0; target = None; tland = None; dt = 1 / (FPS * SUB)
    for fi in range(NF + 1):
        for q in range(SUB):
            t = (fi - 1) * (1 / FPS) + (q + 1) * dt if fi else 0.0
            if fi == 0: break
            if k < NSPLIT:
                cue = min(.3, IV[STAGE[k]] * .6) if STAGE[k] >= 2 else .3
                if target is None and t >= ST[k] - cue:               # ねらう星：いちばん大きい段のうち、いちばん下にあるもの
                    lv = max(v[2] for v in bodies.values()); target = max((i for i, v in bodies.items() if v[2] == lv), key=lambda i: bodies[i][0].position.y)
                if t >= ST[k]:
                    b, c, l, born, r = bodies.pop(target); x, y = b.position; vel = b.velocity; sp.remove(b, c)
                    th = rng.uniform(-.6, .6) + (math.pi if rng.random() < .5 else 0); rp = RAD[l]; ch = []
                    for sg in (-1, 1): ch.append(add(l - 1, x + sg * rp / 2 * math.cos(th), y + sg * rp / 2 * math.sin(th), rp / 2, vel, t))
                    events.append((t, l - 1, k + 1, ch[0], ch[1])); k += 1; target = None
            for i, v in bodies.items():                               # 生まれた星は、もとの星の中に収まる大きさから、ふくらむ
                e = (t - v[3]) / GROW
                if e < 1.05:
                    f = min(1.0, max(0.0, e)); f = f * f * (3 - 2 * f); r = RAD[v[2] + 1] / 2 + (RAD[v[2]] - RAD[v[2] + 1] / 2) * f if v[3] > -1 else RAD[v[2]]
                    if abs(r - v[4]) > 1e-6: v[1].unsafe_set_radius(r); v[4] = r
            sp.step(dt)
            if tland is None and t > .1 and abs(bodies[0][0].velocity.y) < 40 if 0 in bodies else False: tland = t
        frames.append(np.array([(i, v[2], v[0].position.x, v[0].position.y, v[4]) for i, v in bodies.items()], np.float32))
        armed.append((target, ((fi / FPS) - (ST[k] - (min(.3, IV[STAGE[k]] * .6) if STAGE[k] >= 2 else .3))) if (target is not None and k < NSPLIT) else 0.0))
    return frames, events, armed, tland
def load():
    key = hashlib.md5(repr((R0, QR, JW, IV, T1, PAUSE, HOLD, GROW, SUB, RAD[TOP], YT, YB, RC, open(__file__, encoding="utf-8").read().split("def load")[0])).encode()).hexdigest()[:10]
    p = f"build_splitsun/sim_{key}.pkl"; os.makedirs("build_splitsun", exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    d = simulate(); pickle.dump(d, open(p, "wb")); return d
FR, EV, ARM, TLAND = load()
FIRST = {}
for t, l, n, a, b in EV: FIRST.setdefault(l, t)
EVT = np.array([e[0] for e in EV])

# ---------- 音 ----------
def sounded(n):   # n 回めの割れを鳴らすか（速い段は間引く：1秒に5回まで）
    g = STAGE[n - 1]; every = 1 if g < 7 else (2 if g == 7 else 3); return n == NSPLIT or (n % every == 0)
def notes():
    out = [(TLAND or .6, .02, .62)]   # 太陽が底に着く
    for t, l, n, a, b in EV:
        if n == NSPLIT: out += [(t, .55, .8), (t + .07, .75, .8), (t + .14, .95, .85)]; continue      # 最後の1回：和音を下から上へ
        if not sounded(n): continue
        u = .10 + .095 * (TOP - 1 - l) + (.0, .07, -.05, .11)[n % 4]; out.append((t, u, .78 - .035 * (TOP - 1 - l)))
    return out
def audio(path):
    A = T.Audio(DUR, lo=57, hi=90, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    under = K.pad([(K.CANON[i % 8][0], K.CANON[i % 8][0] + 12) for i in range(int(DUR / 2.4) + 1)], 2.4, DUR, gain=.028)
    return A.write(path, room=(.20, 1.5), under=under)

# ---------- 絵：動かない部分 ----------
IX = [156 + 96 * k for k in range(NL)]; IY = 352                          # 上の列：左が太陽、右が月
def build_static():
    bg = T.background(center=(CX, 1000)); rs = np.random.default_rng(5)
    im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(150):
        x, y = rs.uniform(0, W), rs.uniform(0, H); b = int(rs.uniform(40, 130)); r = rs.choice([1, 1, 1, 2]); d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20), 255))
    d.rounded_rectangle([XL, YT - 60, XR, YB], radius=RC, fill=(150, 170, 255, 9)); d.rectangle([XL - 2, YT - 62, XR + 2, YT], fill=tuple(int(v * 255) for v in bg[int(YT) - 30, 60]) + (255,))
    T.fit_text(d, (W / 2, 176), T.tr("星は割れると、1つ小さい星2つになる", "A star splits into two smaller ones"), 47, 840, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 248), T.tr("太陽を何回割ると、ぜんぶ月になる？", "How many splits until it is all Moons?"), 52, 840, (255, 226, 122, 255))
    S = 2; fr = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); f = ImageDraw.Draw(fr); col = (176, 190, 226, 170); o = 6   # ガラスのびん（手前に重ねる）
    f.rounded_rectangle([(XL - o) * S, (YT - 200) * S, (XR + o) * S, (YB + o) * S], radius=int((RC + o) * S), outline=col, width=3 * S)
    f.rectangle([0, 0, W * S, YT * S], fill=(0, 0, 0, 0))
    f.ellipse([(XL - o - 10) * S, (YT - 11) * S, (XR + o + 10) * S, (YT + 11) * S], outline=(176, 190, 226, 150), width=3 * S)
    hi = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); h = ImageDraw.Draw(hi)
    h.rounded_rectangle([(XL + 16) * S, (YT + 50) * S, (XL + 30) * S, (YB - 90) * S], radius=7 * S, fill=(255, 255, 255, 30)); h.rounded_rectangle([(XR - 24) * S, (YT + 140) * S, (XR - 18) * S, (YB - 140) * S], radius=3 * S, fill=(255, 255, 255, 16))
    fr = Image.alpha_composite(fr, hi.filter(ImageFilter.GaussianBlur(5 * S)))
    fr = np.asarray(fr.resize((W, H), Image.LANCZOS), np.float32) / 255; x0, x1, y0, y1 = int(XL) - 30, int(XR) + 30, int(YT) - 20, int(YB) + 16
    pm = np.dstack([fr[y0:y1, x0:x1, :3] * fr[y0:y1, x0:x1, 3:4], fr[y0:y1, x0:x1, 3:4]])
    return np.asarray(im.convert("RGB"), np.float32) / 255, pm, (x0, y0)
BG, FRONT, FXY = build_static()
ICON = [spr(l, 24.0) for l in range(NL)]

def put(buf, pm, pts):
    """色に濃さをかけ済みの絵を、小数の位置で置く。1コマの中で動いた分は平均して流す"""
    h, w = pm.shape[:2]
    if max(abs(pts[0][0] - pts[-1][0]), abs(pts[0][1] - pts[-1][1])) < 1.2: pts = pts[-1:]
    xs = [p[0] - w / 2 for p in pts]; ys = [p[1] - h / 2 for p in pts]; x0, y0 = int(math.floor(min(xs))), int(math.floor(min(ys)))
    ww, hh = int(math.ceil(max(xs))) - x0 + w + 2, int(math.ceil(max(ys))) - y0 + h + 2; acc = np.zeros((hh, ww, 4), np.float32)
    for fx, fy in zip(xs, ys): acc += cv2.warpAffine(pm, np.float32([[1, 0, fx - x0], [0, 1, fy - y0]]), (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    T._over(buf, acc / len(pts), x0, y0)

SUNG = T.glow(150)
def make_frame(fi):
    t = fi / FPS; cur = FR[min(fi, len(FR) - 1)]; prev = FR[max(0, fi - 1)]; pp = {int(r[0]): (r[2], r[3]) for r in prev}; buf = BG.copy()
    nd = int(np.searchsorted(EVT, t, "right")); pos = {}
    for i, l, x, y, r in sorted(cur.tolist(), key=lambda v: -v[1]):
        i = int(i); l = int(l); pos[i] = (x, y); px, py = pp.get(i, (x, y)); pulse = 1 + (.014 * math.sin(t * 2.4) if l == TOP else 0)
        put(buf, spr(l, r * pulse), [(px, py), ((px + x) / 2, (py + y) / 2), (x, y)])
    tg, e = ARM[min(fi, len(ARM) - 1)]
    if tg is not None and tg in pos and nd < NSPLIT:                                             # これから割れる星：ふちが、ほんのり明るくなる
        l = int([r[1] for r in cur if int(r[0]) == tg][0]); cue = min(.3, IV[STAGE[nd]] * .6) if STAGE[nd] >= 2 else .3
        T.add_glow(buf, T.glow(int(RAD[l] * .9)), pos[tg][0], pos[tg][1], (255, 226, 170), gain=.17 * min(1, max(0, e) / cue) ** 2)
    for tm, l, n, a, b in EV[max(0, nd - 40):nd]:                                                # 割れた所が光る（音が鳴る割れだけ）
        life = 1.4 if n == NSPLIT else .45
        if t - tm > life or not sounded(n) or a not in pos or b not in pos: continue
        p = (t - tm) / life; T.add_glow(buf, T.glow(int(RAD[l] * 1.7)), (pos[a][0] + pos[b][0]) / 2, (pos[a][1] + pos[b][1]) / 2, GLOWC[l], gain=.40 * (1 - p) ** 1.6)
    T._over(buf, FRONT, FXY[0], FXY[1])
    cnt = np.bincount(cur[:, 1].astype(int), minlength=NL)
    for l in range(NL):                                                                          # 上の列：今びんにある星は明るい
        x = IX[TOP - l]
        if l == TOP or (l in FIRST and FIRST[l] <= t): T._over(buf, ICON[l], x - ICON[l].shape[1] // 2, IY - ICON[l].shape[0] // 2, 1.0 if cnt[l] else .28)
    def draw(d):
        for l in range(NL):
            x = IX[TOP - l]
            if not (l == TOP or (l in FIRST and FIRST[l] <= t)):
                d.ellipse([x - 25, IY - 25, x + 25, IY + 25], outline=(120, 130, 170, 150), width=2); d.text((x, IY), "?", font=T.fnt(26), fill=(130, 140, 180, 200), anchor="mm"); continue
            e = t - FIRST.get(l, -9)
            if 0 <= e < 1.7 and l < TOP:                                                         # 初めての星の名前（列の下に、短く）
                A = int(255 * min(1, e / .08) * min(1, (1.7 - e) / .3)); xx = min(960 - 70, max(120 + 70, x)); d.text((xx, IY + 52), NAMES[l], font=T.fnt(T.tr(32, 28)), fill=(248, 248, 252, A), anchor="mm")
        lab = T.tr("割った回数", "Splits"); d.text((CX - 16, 462), lab, font=T.fnt(36), fill=(196, 202, 224, 255), anchor="rm"); d.text((CX + 10, 460), str(nd), font=T.fnt(66), fill=(244, 244, 250, 255), anchor="lm")
        if ST[-2] + .15 < t < TLAST:
            A = int(255 * min(1, (t - ST[-2] - .15) / .15)); d.text((800, 462), T.tr("あと1回", "One more"), font=T.fnt(T.tr(44, 40)), fill=(255, 226, 122, A), anchor="mm")
    return T.to_frame(buf, draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "info":
        nt = sorted(notes()); tops = np.array([float((f[:, 3] - f[:, 4]).min()) for f in FR]); out = [fi for fi, f in enumerate(FR) if (f[:, 3] - f[:, 4]).min() < YT]
        print("長さ", round(DUR, 2), "秒 / 割る", len(EV), "回 / 最後の1回", round(TLAST, 2), "秒 / 太陽が着く", TLAND and round(TLAND, 2), "/ 鳴らす音", len(nt))
        print("びんの口 y =", YT, "/ 最後のてっぺん y =", round(tops[-1], 1), "/ いちばん高かった時 y =", round(tops.min(), 1), f"（{tops.argmin() / FPS:.2f} 秒）/ 口より上に出たコマ", len(out))
        print("最後の1回の直前のてっぺん", round(tops[int((TLAST - .05) * FPS)], 1), "/ 最後の月の数", int((FR[-1][:, 1] == 0).sum()), "/ 全部の数", len(FR[-1]))
        sp_ = np.array([float(np.hypot(*(FR[-1][:, 2:4] - FR[-30][:, 2:4]).T).max())]); print("最後の0.5秒で動いた最大", round(float(sp_[0]), 2), "px")
        for l, tm in sorted(FIRST.items(), reverse=True): print("  初めての", NAMES[l], round(tm, 2), "秒 / その時のてっぺん y =", round(tops[int(tm * FPS)], 0))
        ts = np.array([x[0] for x in nt]); per = np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]; print("1秒ごとの音の数", list(per)); print("音のあいだの最大", round(float(np.diff(ts).max()), 2), "秒")
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.0, DUR * .5, TLAST - .5, TLAST + 2.0, (NF - 1) / FPS]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_splitsun/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_splitsun/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/splitsun1_{T.LANG}.mp4"; wav = f"build_splitsun/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF, make_frame, wav, out); print(out, round(DUR, 2), "秒")
