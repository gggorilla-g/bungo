# long_bin.py — 長尺 T「びんがいっぱいになったら、2倍のびんへ」（横長 1920x1080・24fps・約8分）
#   元のしくみ（docs/trend/backlog.md の T）：器がいっぱいになるたび次の大きい器へ。8klD8z-Pocs（26.5万回／25日、登録2,840人、8.5分）
#   うちの形：横から見た平らなびん。はばも高さも2倍のびんへ移すと、入る数はおよそ4倍（広さは2×2）。7つのびんで、数個 → 2万個あまり
#   語り：ずんだもん（「2倍のびんには何個？」の予想 → 4倍の理由 → 立体なら8倍）。音：玉が積もる瞬間の当たり（234 の竹）。高さはカノン進行の和音、びんが埋まるほど高く
#   python3 tools/long_bin.py [stills|all]  → output/long_bin.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import longkit as L
import pleasant as P

W, H, FPS, SR = L.W, L.H, L.FPS, L.SR
MAT = os.environ.get("MAT", "bamboo")
NST = 7; W0 = 5.0; HR = 1.1                         # 1つめのびんの内のはば（玉の直径＝2）、高さ＝はば×1.2
YB = 856; JARPX = 520                                # びんの底の画面の高さ、びんの高さ（画面）
COLS = [(236, 172, 126), (128, 188, 222), (172, 210, 150), (230, 150, 172), (238, 208, 132), (164, 152, 222), (122, 200, 190)]

def slots(k):
    """k 番めのびんに入る玉の位置（六方の並び）と、積もる順"""
    w = W0 * 2 ** k; h = w * HR; out = []
    j = 0
    while 1 + j * math.sqrt(3) <= h - 1 + 1e-6:
        y = 1 + j * math.sqrt(3); x = -w / 2 + 1 + (j % 2)
        while x <= w / 2 - 1 + 1e-6: out.append((x, y)); x += 2
        j += 1
    out = np.array(out); rng = np.random.default_rng(k + 11)
    score = out[:, 1] / math.sqrt(3) + .55 * np.abs(out[:, 0]) / 2 + rng.uniform(0, .6, len(out))   # 真ん中に山を作って横へくずれる
    return out[np.argsort(score, kind="stable")], w, h
S = [slots(k) for k in range(NST)]; CAP = [len(s[0]) for s in S]
FD = [9, 15, 26, 44, 68, 92, 118]; TR = 7.0

READ = {"2倍": "にばい", "4倍": "よんばい", "8倍": "はちばい"}
def script():
    c = CAP; sc = []
    sc += [("say", "びんがいっぱいになったら、はばも高さも2倍のびんに移すのだ。"), ("say", f"それを7回。最初のびんには、玉が{c[0]}個入るのだ。"), ("mark", "s0"), ("until", "s0", FD[0]), ("mark", "e0"),
           ("say", "いっぱいなのだ。次は、2倍のびん。"), ("say", "さて問題。2倍のびんには、何個入ると思うのだ？"), ("wait", 1.2), ("mark", "tr0"), ("until", "tr0", TR), ("mark", "s1"),
           ("say", "前のびんの玉を入れても、まだまだ入るのだ。"), ("until", "s1", FD[1]), ("mark", "e1"),
           ("say", f"答えは{c[1]}個。2倍じゃなくて、だいたい4倍なのだ。"), ("say", "はばが2倍、高さも2倍。だから広さは、2かける2で4倍なのだ。"), ("mark", "tr1"), ("until", "tr1", TR), ("mark", "s2"),
           ("say", "次のびんも、はばと高さが2倍。"), ("say", "ということは、また4倍になるはずなのだ。"), ("until", "s2", FD[2]), ("mark", "e2"),
           ("say", f"{c[2]}個。やっぱり、だいたい4倍なのだ。"), ("mark", "tr2"), ("until", "tr2", TR), ("mark", "s3"),
           ("say", "玉は1個ずつ、同じ口から落ちてくるのだ。"), ("say", "真ん中に山を作って、横へくずれていくのだ。"), ("wait", 8), ("say", "山の坂の角度は、ずっと同じくらいなのだ。"), ("until", "s3", FD[3]), ("mark", "e3"),
           ("say", f"{c[3]}個。ここから先は、待つ時間も4倍ずつ長くなりそうなのだ。"), ("mark", "tr3"), ("until", "tr3", TR), ("mark", "s4"),
           ("say", "ところで、本物の立体のびんなら、どうなると思うのだ？"), ("wait", 3), ("say", "はば、奥行き、高さが、それぞれ2倍。"), ("say", "2かける2かける2で、8倍入るのだ。"),
           ("say", "この画面は平らな世界だから、4倍なのだ。"), ("until", "s4", FD[4]), ("mark", "e4"),
           ("say", f"{c[4]}個。最初のびんの、{round(c[4] / c[0])}倍なのだ。"), ("mark", "tr4"), ("until", "tr4", TR), ("mark", "s5"),
           ("say", "玉の色は、どのびんの時に入ったかを表しているのだ。"), ("say", "移すたびに、上と下が入れかわるのだ。"), ("until", "s5", FD[5]), ("mark", "e5"),
           ("say", f"{c[5]}個。次が最後のびんなのだ。"), ("mark", "tr5"), ("until", "tr5", TR), ("mark", "s6"),
           ("say", "4倍を6回くり返すと、4096倍。"), ("say", "でも本当は、それより少し多く入るのだ。"), ("say", "小さいびんほど、かべのそばにすき間ができるからなのだ。"), ("until", "s6", FD[6]), ("mark", "e6"),
           ("say", f"{c[6]}個。最初のびんの、{c[6] // c[0]}倍なのだ。"), ("wait", .6), ("mark", "out"),
           ("say", "7つのびんを並べると、こうなるのだ。"), ("say", "となりのびんへ行くたびに、およそ4倍。"), ("say", f"全部で{sum(c)}個の玉なのだ。"), ("wait", 14), ("mark", "end")]
    return sc
TL = L.timeline(script(), READ); M = TL["marks"]; DUR = M["end"] + 1.0; TL["dur"] = DUR
for k in range(NST):   # 語りが段の時間をこえていないか
    nxt = M.get(f"e{k}")
    for a, b, s, _ in TL["says"]:
        assert not (M[f"s{k}"] < a < nxt and b > nxt + .01), (k, s)

# ---------- 玉の動き ----------
def fall_time(y0, y1, k): return .45 + .55 * math.sqrt(max(0, y0 - y1) / (W0 * 2 ** k * HR))
def drops(k):
    """k 番めのびんで新しく落ちる玉：[(落ち始め, 着く時刻)]（順番は slots の順。最初の CAP[k-1] 個は前のびんから移した玉）"""
    n0 = CAP[k - 1] if k else 0; s0 = M[f"s{k}"]; n = CAP[k] - n0; pts, w, h = S[k]; out = []
    for i in range(n):
        td = s0 + .3 + (FD[k] - 2.2) * (i / max(1, n - 1)) ** 1.0
        out.append((td, td + fall_time(h + 3, pts[n0 + i][1], k)))
    return n0, out
DROPS = [drops(k) for k in range(NST)]

def cam(k): return JARPX / (W0 * 2 ** k * HR)
def to_px(x, y, sc, ox=W / 2, oy=YB): return ox + x * sc, oy - y * sc

def color(k, idx_in_stage_from):   # 玉の色：その玉が入ったびんの番号
    return COLS[idx_in_stage_from % len(COLS)]
# 各びんの、玉ごとの色（移すと順番が入れかわるので、びんごとに持つ）
def stage_colors():
    out = []
    prev = []
    for k in range(NST):
        n0 = CAP[k - 1] if k else 0
        poured = list(reversed(prev))                       # 上の玉から先に出て、新しいびんの底へ
        cur = poured + [COLS[k]] * (CAP[k] - n0); out.append(cur); prev = cur
    return out
SCOL = stage_colors()

# ---------- 絵 ----------
BG = L.background(top=(30, 27, 36), bot=(14, 13, 18), glow_xy=(W * .5, H * .5), glow=(40, 34, 30))
SHELF = L.wood_board(W, H - YB - 6, seed=4, tone=(132, 92, 58)); BG[YB + 6:] = SHELF
BG[YB + 6:YB + 12] = (BG[YB + 6:YB + 12].astype(np.float32) * 1.25).clip(0, 255).astype(np.uint8)

def jar_poly(w, h, sc, ox, oy, ang=0.0, cx=0.0, cy=0.0):
    """びんの形（内のはば w、高さ h。底の角が丸い。口が少し広い）→ 画面の点"""
    r = min(w, h) * .12; pts = [(-w / 2 - .6, h + .8)]
    for a in np.linspace(math.pi, 1.5 * math.pi, 8): pts.append((-w / 2 + r + (r + .6) * math.cos(a), r + (r + .6) * math.sin(a)))
    for a in np.linspace(1.5 * math.pi, 2 * math.pi, 8): pts.append((w / 2 - r + (r + .6) * math.cos(a), r + (r + .6) * math.sin(a)))
    pts.append((w / 2 + .6, h + .8))
    P_ = np.array(pts)
    if ang:
        c, s = math.cos(ang), math.sin(ang); d = P_ - (cx, cy); P_ = np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c], 1) + (cx, cy)
    return np.stack([ox + P_[:, 0] * sc, oy - P_[:, 1] * sc], 1)
def draw_jar(img, poly, sc, alpha=1.0):
    th = max(2, int(min(7, sc * .35)))
    ov = img.copy(); pts = (poly * 16).astype(np.int32)
    cv2.polylines(ov, [pts], False, (196, 214, 224), th + 2, cv2.LINE_AA, 4)
    cv2.polylines(ov, [pts[:len(pts) // 2] + (int(th * 16 * .9), 0)], False, (236, 244, 248), max(1, th // 2), cv2.LINE_AA, 4)   # 左の内側の光
    a = .62 * alpha; img[:] = cv2.addWeighted(ov, a, img, 1 - a, 0)

def ball_r(sc): return max(.9, sc * .97)

# 上の描き足しは、順番どおりでない着地を取りこぼさないよう、単純に「着いた玉の集合」を持つ形にする
class Layer:
    def __init__(self): self.k = None; self.done = None; self.img = None; self.t = -1
    def get(self, k, t):
        n0, dr = DROPS[k]; sc = cam(k); pts = S[k][0]; r = ball_r(sc)
        if self.k != k or t < self.t:
            self.k = k; self.img = BG.copy(); self.done = np.zeros(len(pts), bool); self.t = -1
            for i in range(n0): x, y = to_px(*pts[i], sc); L.ball(self.img, x, y, r, SCOL[k][i]); self.done[i] = True
        lands = LANDS[k]; idx = np.flatnonzero((~self.done) & (lands <= t))
        for i in idx: x, y = to_px(*pts[i], sc); L.ball(self.img, x, y, r, SCOL[k][i])
        self.done[idx] = True; self.t = t; return self.img
LANDS = []
for k in range(NST):
    n0, dr = DROPS[k]; LANDS.append(np.array([-1.0] * n0 + [b for a, b in dr]))
LAY = Layer()

def moving_pos(k, i, t):
    """k 番めのびんで新しく落ちる玉 i の位置（世界の座標）。落ちていなければ None"""
    n0, dr = DROPS[k]; td, tl = dr[i - n0]
    if t < td or t >= tl: return None
    pts, w, h = S[k]; x1, y1 = pts[i]; u = (t - td) / (tl - td); x0 = ((i * 7919) % 100 / 100 - .5) * 1.2; y0 = h + 3
    yy = y0 + (y1 - y0) * min(1, (u / .8) ** 2); xx = x0 + (x1 - x0) * L.smooth(max(0, (u - .55) / .45))
    if u < .8: yy = max(yy, y1 + (1 + abs(x1 - xx) * .55) * .0)     # 落ちる途中
    return xx, yy

def ui(img, t, n, k, alpha=1.0):
    L.text(img, f"{n:,}", 120, 120, 92, (250, 244, 228), anchor="lm", alpha=alpha)
    L.text(img, "個", 120 + L.fnt(92).getlength(f"{n:,}") + 22, 138, 44, (200, 194, 182), anchor="lm", alpha=alpha)
    L.text(img, f"びん {k + 1} / {NST}", W - 120, 112, 44, (220, 214, 200), anchor="rm", alpha=alpha)
    L.text(img, f"はば ×{2 ** k}", W - 120, 172, 34, (170, 166, 158), anchor="rm", alpha=alpha, kind="r")

def stage_at(t):
    """→ (種類, k, その段の中の時刻)"""
    if t < M["s0"]: return "intro", 0, t
    for k in range(NST):
        if t < M[f"e{k}"]: return "fill", k, t - M[f"s{k}"]
        if k < NST - 1:
            if t < M[f"tr{k}"]: return "hold", k, t - M[f"e{k}"]
            if t < M[f"s{k + 1}"]: return "tr", k, t - M[f"tr{k}"]
    return "out", NST - 1, t - M["out"]

def count_at(k, t): return int((LANDS[k] <= t).sum())

# 移しかえ：0〜2秒で引きと前のびんの移動、2〜5.5秒で傾けて注ぐ、5.5〜7秒で前のびんが消える
def transfer(k, u):
    """前のびん k を、新しいびん k+1 の世界でどこに置くか → (中心の x, 底の y, 角度)"""
    w1 = W0 * 2 ** (k + 1); h1 = w1 * HR; wk = W0 * 2 ** k; hk = wk * HR
    a = L.smooth(u / 2); x = -w1 * .27 * a; y = h1 * 1.04 * a
    ang = -2.1 * L.smooth((u - 2) / 1.6) if u > 2 else 0.0
    if u > 5.5: y += (u - 5.5) * hk * .9; x -= (u - 5.5) * wk * .6
    return x, y, ang
def leave_time(k, j):   # j＝出る順番（上の玉から）
    n = CAP[k]; return 2.7 + 2.3 * (j / max(1, n - 1))
POUR_T = 1.05
def frame_tr(k, u, t):
    sc0, sc1 = cam(k), cam(k + 1); sc = sc0 + (sc1 - sc0) * L.smooth(u / 2)
    img = BG.copy(); w1 = W0 * 2 ** (k + 1); h1 = w1 * HR; wk = W0 * 2 ** k; hk = wk * HR
    ox, oy, ang = transfer(k, u); cx, cy = 0.0, hk / 2
    pts = S[k][0]; n = CAP[k]; new = S[k + 1][0]; r = ball_r(sc)
    al_new = L.smooth(u / 1.5)
    draw_jar(img, jar_poly(w1, h1, sc, W / 2, YB), sc, al_new)
    ca, sa = math.cos(ang), math.sin(ang)
    for j in range(n):                                   # j：出る順（上の玉＝並びの後ろから）
        i = n - 1 - j; px, py = pts[i]; lt = leave_time(k, j)
        if u < lt:
            dx, dy = px - cx, py - cy; wx = ox + cx + dx * ca - dy * sa; wy = oy + cy + dx * sa + dy * ca
            X, Y = to_px(wx, wy, sc); L.ball(img, X, Y, r, SCOL[k][i])
        else:
            v = min(1, (u - lt) / POUR_T); dx, dy = px - cx, py - cy
            sx = ox + cx + dx * ca - dy * sa; sy = oy + cy + dx * sa + dy * ca; tx, ty = new[j]
            xx = sx + (tx - sx) * L.smooth(min(1, v * 1.25)); yy = sy + (ty - sy) * v ** 2
            X, Y = to_px(xx, yy, sc); L.ball(img, X, Y, r, SCOL[k + 1][j])
    al_old = 1 - L.smooth((u - 5.5) / 1.2)
    if al_old > 0: draw_jar(img, jar_poly(wk, hk, sc, W / 2 + ox * sc, YB - oy * sc, ang, cx, cy), sc, al_old)
    landed = sum(1 for j in range(n) if u >= leave_time(k, j) + POUR_T)
    ui(img, t, landed, k + 1, alpha=L.smooth((u - 1) / 1.5)); ui(img, t, n, k, alpha=1 - L.smooth(u / 1.0))
    return img

# 終わり：7つのびんを並べる（全部いっぱい）
def outro_image():
    sc = 600 / (W0 * 2 ** (NST - 1) * HR); gap = 34; ws = [W0 * 2 ** k for k in range(NST)]
    tot = sum(w * sc for w in ws) + gap * (NST - 1); x = W / 2 - tot / 2; img = BG.copy(); r = ball_r(sc); cs = []
    for k in range(NST):
        ox = x + ws[k] * sc / 2; pts = S[k][0]
        for i, (px, py) in enumerate(pts): X, Y = to_px(px, py, sc, ox); L.ball(img, X, Y, r, SCOL[k][i], hl=False)
        draw_jar(img, jar_poly(ws[k], ws[k] * HR, sc, ox, YB), max(sc, 3)); cs.append(ox); x += ws[k] * sc + gap
    for k in range(NST): L.text(img, f"{CAP[k]:,}", cs[k], YB + 46, 30 if k < 3 else 38, (248, 240, 224), stroke=3)
    return img
_OUT = None

def frame(fi):
    global _OUT
    t = fi / FPS; kind, k, u = stage_at(t)
    if kind in ("intro", "fill", "hold"):
        tt = t if kind != "intro" else -1
        img = LAY.get(k, tt).copy(); sc = cam(k)
        if kind == "fill":
            n0, dr = DROPS[k]
            lo = np.searchsorted(np.array([a for a, b in dr]), t - 3) if dr else 0
            for ii in range(lo, len(dr)):
                td, tl = dr[ii]
                if td > t: break
                p = moving_pos(k, n0 + ii, t)
                if p: X, Y = to_px(*p, sc); L.ball(img, X, Y, ball_r(sc), SCOL[k][n0 + ii])
        draw_jar(img, jar_poly(W0 * 2 ** k, W0 * 2 ** k * HR, sc, W / 2, YB), sc)
        n = count_at(k, tt) if kind != "intro" else 0
        ui(img, t, n, k)
    elif kind == "tr": img = frame_tr(k, u, t)
    else:
        if _OUT is None: _OUT = outro_image()
        z = L.smooth(u / 4); img0 = LAY.get(NST - 1, t).copy(); draw_jar(img0, jar_poly(W0 * 2 ** 6, W0 * 2 ** 6 * HR, cam(6), W / 2, YB), cam(6))
        img = cv2.addWeighted(_OUT, z, img0, 1 - z, 0)
    L.caption(img, L.caption_at(TL, t), y=H - 62)
    return img

# ---------- 音 ----------
CH = 1.6
def build_audio(path):
    N = int(DUR * SR) + SR; ev = []; rng = np.random.default_rng(2)
    for k in range(NST):
        n0, dr = DROPS[k]; lands = sorted(b for a, b in dr); last = -9; gap = .22
        pts = S[k][0]; ys = pts[:, 1] / (W0 * 2 ** k * HR)
        for i, (a, b) in enumerate(dr):
            if b - last < gap: continue
            ci = L.chord_at(b, CH); tn = L.tones(ci, 62, 86); fy = ys[n0 + i]
            m = tn[min(len(tn) - 1, int(fy * (len(tn) - .01)))]
            ev.append((b, m, .55 + .3 * rng.random(), .5 + .3 * (pts[n0 + i][0] / (W0 * 2 ** k)))); last = b
        if k < NST - 1:   # 注いだ玉が着く音
            t0 = M[f"tr{k}"]; last = -9; new = S[k + 1][0]; hn = W0 * 2 ** (k + 1) * HR
            for j in range(CAP[k]):
                b = t0 + leave_time(k, j) + POUR_T
                if b - last < .26: continue
                ci = L.chord_at(b, CH); tn = L.tones(ci, 62, 86); m = tn[min(len(tn) - 1, int(new[j][1] / hn * len(tn)))]
                ev.append((b, m, .5 + .25 * rng.random(), .5)); last = b
    kn = L.knocks(ev, N, MAT)
    mx = P.Mix(DUR + 1)
    def layers(t):
        kind, k, u = stage_at(t)
        base = {"bass"}
        if t > M["s1"]: base |= {"chord"}
        if t > M["s3"]: base |= {"L1"}
        if t > M["s5"]: base |= {"L2"}
        if t > M["out"]: base = {"bass", "chord", "L1", "L2", "L3"}
        return base
    L.canon_bed(mx, .2, DUR - .5, CH * 2, layers, gain=.8)
    bed = L.mix_to_array(mx)
    n = min(len(bed), N); music = np.zeros((N, 2)); music[:n] = bed[:n] * .55
    kn = kn / (np.sqrt((kn ** 2).mean()) + 1e-9) * np.sqrt((music ** 2).mean() + 1e-12) * 1.6
    L.finish_audio(TL, music + kn, path, duck=.5)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "info"
    print("容量", CAP, "合計", sum(CAP), "長さ", round(DUR, 1), "秒")
    if mode == "stills":
        secs = [float(x) for x in sys.argv[2:]] or [M["s0"] + 4, M["tr0"] + 3.5, M["s2"] + 10, M["s4"] + 30, M["tr5"] + 4, M["s6"] + 100, M["out"] + 8]
        print(L.stills(frame, sorted(secs), f"{L.BD}/bin"))
    if mode == "all":
        wav = f"{L.BD}/bin.wav"; build_audio(wav); out = os.path.join(L.ROOT, "output/long_bin.mp4"); L.encode(int(DUR * FPS), frame, wav, out); print(out)
