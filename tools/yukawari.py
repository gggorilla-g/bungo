# yukawari.py — 玉1つ。床は14枚。40秒で、ぜんぶ割れる？（backlog の M「制限時間つきの床割り」）
#   参考にした文脈（探す係 11/30 のメモ）：gsxkaM9MMdI（2.56万回／3日、登録32人、32秒）。縦長の箱に色の床、玉1つが上から割っていく。下に秒の残りと残りの枚数。
#           まねたのは「玉1つ・色の床・時計との勝負・下の床ほど割れにくい」まで。参考のコマは見ていない（Chrome なし。メモの記述から）
#   決まり（1つ）：玉は、いつも同じ高さ（箱の口）まではね返る。床は、下へ行くほど厚い。当たるたびに、ひびが 1/必要な回数 ずつ深くなり、下まで届いたら割れる。
#           必要な回数は 1,1,1,1,2,2,2,2,3,3,3,3,4,4（4枚ごとに1回ふえる。床の厚みで見える）
#   拍：床が深くなるほど、落ちる高さが大きくなるので、当たる間かくが自然にのびる（0.39 秒 → 1.6 秒）。当たりは強くなる。速さは手で変えていない
#   調整した所：重力の強さ。最後の1枚が「残り 0.3 秒」で割れるように決めた（説明欄に書く）。乱数は、ひびの形と木目だけ
#   結末：残り 0.3 秒で 14枚め が割れる。玉は底で2回はねて、上へもどる間に、通りすぎた床が下から順にもどり、頭のコマにつながる（中身でループ。loopify は使わない）
#   音：玉が床・壁・底に当たった瞬間だけ（材質は MAT）。高さは、その時の和音（カノン進行）の音で、深い床ほど低く、強い
#   python3 tools/yukawari.py [info|stills|all]     LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "wood")
NS = [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4]; N = len(NS)                 # 床ごとの「割れるまでの回数」
LIMIT = 40.0; LEFT = float(os.environ.get("LEFT", ".3"))                      # 制限時間、最後の1枚が割れる時の残り
CX = 540; XL, XR = 190.0, 890.0; R = 18.0                                     # 箱の内のり、玉の半径
Y0 = 452.0; H1 = 64.0; P = 76.0                                               # 玉のてっぺん（中心）、1枚めまでの落ちる高さ、床の間かく
def thick(n): return 10 + 13 * n
DEP = [H1 + k * P for k in range(N)] + [H1 + N * P]                           # 玉の中心が落ちる深さ（最後は底）
TOP = [Y0 + R + d for d in DEP]                                               # 床の上の面の y（最後は底）
MX = int(os.environ.get("MX", "17"))                                         # 横の往復の回数（1本の中で）
NBASE = 2                                                                     # 最後に底ではねる回数

def schedule(g):
    """当たりの時刻を全部出す：[(t, 床の番号（N＝底）, その床で何回め, 割れたか)]、終わりの時刻（てっぺんにもどる）"""
    t = math.sqrt(2 * DEP[0] / g); ev = []
    for k in range(N):
        for j in range(NS[k]):
            ev.append((t, k, j + 1, j == NS[k] - 1)); nxt = k + 1 if j == NS[k] - 1 else k
            t += math.sqrt(2 * DEP[k] / g) + math.sqrt(2 * DEP[nxt] / g)
    for j in range(NBASE):
        ev.append((t, N, j + 1, False)); t += 2 * math.sqrt(2 * DEP[N] / g)
    return ev, t - math.sqrt(2 * DEP[N] / g)
def solve():
    lo, hi = 100.0, 50000.0
    for _ in range(80):
        g = (lo + hi) / 2; ev, te = schedule(g); tl = [e[0] for e in ev if e[1] == N - 1][-1]
        if tl > LIMIT - LEFT: lo = g
        else: hi = g
    ev, te = schedule(g); nf = round(te * FPS); g *= (te / (nf / FPS)) ** 2      # 終わりをコマの境目に合わせる（ずれは 0.01 秒より小さい）
    ev, te = schedule(g); return g, ev, nf
G, EV, NF = solve(); DUR = NF / FPS; EVT = np.array([e[0] for e in EV])
TBREAK = [next(e[0] for e in EV if e[1] == k and e[3]) for k in range(N)]; TLAST = TBREAK[-1]; TB2 = EV[-1][0]   # 床が割れた時刻、最後の底の当たり
WI = XR - XL - 2 * R; VX = MX * 2 * WI / DUR; XS = float(os.environ.get("XS", ".5"))
def ball_x(t):
    s = (XS * WI + VX * t) % (2 * WI); return XL + R + (s if s <= WI else 2 * WI - s)
def ball_y(t):
    i = int(np.searchsorted(EVT, t, "right"))
    if i == 0: return Y0 + .5 * G * t * t
    t0, k, j, br = EV[i - 1]; d = DEP[k]; tau = t - t0; ta = math.sqrt(2 * d / G)
    return Y0 + .5 * G * (tau - ta) ** 2                                         # 当たった所からてっぺんへ上がり、また落ちる（同じ放物線）
def ball(t): return ball_x(t), ball_y(t)
WALLS = []                                                                       # 壁に当たる時刻（左右）
_k = 0
while True:
    tw = ((_k + 1) * WI - XS * WI) / VX
    if tw >= DUR - .02: break
    if tw > .02: WALLS.append((tw, 1 if _k % 2 == 0 else 0))
    _k += 1
def cur_floor(t):
    """いま当てている床（0..N-1。全部割れたら N）"""
    return int(np.searchsorted(np.array(TBREAK), t, "right"))
def t_back(k):
    """最後の上りで、玉が床 k の上の面より上に出る時刻（床がもどる）"""
    return TB2 + math.sqrt(2 * DEP[N] / G) - math.sqrt(2 * (DEP[k] - R * 1.2) / G)

# ---------- 音 ----------
def notes():
    out = []
    for t, k, j, br in EV:
        if k == N: out.append((t, .04, .80 if j == 1 else .72)); continue
        u = .92 - .78 * k / (N - 1); v = .50 + .42 * math.sqrt(DEP[k] / DEP[N - 1])
        if k == N - 1 and br: out += [(t, u, v), (t + .07, u + .22, v * .9), (t + .14, u + .44, v * .92)]      # 最後の1枚：和音を下から上へ
        else: out.append((t, u, v))
    for t, side in WALLS:
        if np.abs(EVT - t).min() < .07: continue                                  # 床の当たりとほぼ同時の壁は鳴らさない（にごる）
        k = min(N - 1, cur_floor(t)); out.append((t, min(.98, 1.0 - .70 * k / (N - 1) + .06), .30))
    return sorted(out)
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    return A.write(path)

# ---------- 絵 ----------
STOPS = [(244, 222, 170), (240, 170, 104), (224, 112, 108), (176, 108, 190), (104, 116, 206), (96, 168, 214)]   # クリーム → 橙 → 紅 → すみれ → 藍 → 空（上から下へ）
def pal(k):
    x = k / (N - 1) * (len(STOPS) - 1); i = min(len(STOPS) - 2, int(x)); f = x - i; return tuple(int(round(STOPS[i][c] * (1 - f) + STOPS[i + 1][c] * f)) for c in range(3))
SW = int(XR - XL) - 8; SX = int(XL) + 4                                          # 床の幅と左はし
def slab(k):
    c = np.array(pal(k), np.float32) / 255; th = thick(NS[k])
    return T.wood_stack(SW, th + 2, 1, seed=20 + k, gap=2, tones=(c * .98, c * .74))[:th]
SLAB = [slab(k) for k in range(N)]
HITX = {(k, j): ball_x(t) for t, k, j, br in EV if k < N}
def crack_pts(k, j):
    """床 k の j 回めの当たりのひび（床の上の面から下の面まで。ギザギザの折れ線。床の絵の中の座標）"""
    rng = np.random.default_rng(700 + 31 * k + j); th = thick(NS[k]); x = HITX[(k, j)] - SX; m = max(4, th // 7); pts = [(x, 0.0)]
    for q in range(1, m + 1): x += rng.uniform(-7, 7) + (rng.uniform(-9, 9) if q % 2 else 0); pts.append((x, th * q / m))
    return pts
CRACK = {key: crack_pts(*key) for key in HITX}
def cut_poly(img, pts, depth, col, wd):
    """折れ線を、深さ depth まで引く"""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        if b[1] <= depth: out.append(b)
        else:
            if depth > a[1]: f = (depth - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * f, depth))
            break
    if len(out) > 1: cv2.polylines(img, [(np.array(out) * 16).round().astype(np.int32)], False, col, wd, cv2.LINE_AA, 4)
def slab_img(k, t):
    """時刻 t の床 k の絵（ひびつき）と、これまでに当たった回数"""
    hits = [(tt, j) for tt, kk, j, br in EV if kk == k and tt <= t]
    if not hits: return SLAB[k], 0
    img = SLAB[k].copy(); th = thick(NS[k]); n = NS[k]; rgb = np.ascontiguousarray(img[..., :3]); c = np.array(pal(k), np.float32) / 255
    dn = len(hits) - 1 + T.sstep(0, .10, t - hits[-1][0]); depth = th * dn / n                 # ひびの深さ：当たった回数 ÷ 必要な回数（当たった瞬間から 0.1 秒でのびる）
    for tt, j in hits:
        cut_poly(rgb, [(x + 1.3, y + .6) for x, y in CRACK[(k, j)]], depth, tuple(float(v) for v in np.minimum(1, c * 1.18 + .06)), 1)   # ひびのふちの明るい面
        cut_poly(rgb, CRACK[(k, j)], depth, tuple(float(v) for v in c * .16), 2)
    img[..., :3] = rgb; return img, len(hits)
def pieces(k):
    """割れた床 k のかけら：[(絵, 最初の中心 x, 横の速さ, 回る速さ)]"""
    img, _ = slab_img(k, TBREAK[k] + 1); rng = np.random.default_rng(900 + k); xs = sorted(HITX[(k, j)] - SX for j in range(1, NS[k] + 1)); cuts = [0.0]
    for x in xs + [SW]:
        while x - cuts[-1] > 190: cuts.append(cuts[-1] + rng.uniform(90, 150))
        if x - cuts[-1] > 26: cuts.append(float(x))
    cuts[-1] = float(SW); hx = HITX[(k, NS[k])] - SX; out = []
    for a, b in zip(cuts, cuts[1:]):
        a, b = int(a), int(b); cxp = (a + b) / 2
        if b - a < 4: continue
        out.append((img[:, a:b].copy(), SX + cxp, (cxp - hx) * rng.uniform(.10, .22), rng.uniform(-2.2, 2.2)))
    return out
PIECES = [pieces(k) for k in range(N)]
POSTW = 22
def build_static():
    bg = T.background(center=(CX, 1040)); im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([XL, Y0 - 40, XR, TOP[N]], fill=(150, 170, 255, 7))                                 # 箱の中は、ほんの少し明るい
    T.fit_text(d, (W / 2, 150), T.tr("玉は1つ。床は14枚、下ほど厚い", "One ball. 14 floors, thicker as they go down"), 44, 840, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 222), T.tr("40秒で、ぜんぶ割れる？", "40 seconds. Will it get through them all?"), 54, 840, (255, 226, 122, 255))
    buf = np.asarray(im.convert("RGB"), np.float32) / 255
    dark = (np.array([.50, .38, .27], np.float32), np.array([.38, .28, .20], np.float32)); ph = int(TOP[N] - (Y0 - 40)) + 26
    for q, x in enumerate((XL - POSTW - 2, XR + 2)):                                               # 左右の木の柱
        post = np.ascontiguousarray(np.rot90(T.wood_stack(ph, POSTW, 1, seed=40 + q, gap=0, tones=dark), 1 if q == 0 else 3)); T.paste(buf, post, int(x), int(Y0 - 40))
    base = T.wood_stack(int(XR - XL) + 2 * POSTW + 4, 26, 1, seed=44, gap=0, tones=dark); T.paste(buf, base, int(XL - POSTW - 2), int(TOP[N]))   # 底の板
    return buf
BG = build_static()
BALLC = (255, 236, 196); SPR = T.sprite(BALLC, R); GL_M, GL_B, GL_H = T.glow(16), T.glow(46), T.glow(30)
TR_Y0, TR_Y1 = int(Y0) - 60, int(TOP[N]) + 4
def trail_segs(fi):
    """コマ fi の間に玉が通った線分（4つに分ける。当たりの瞬間をはさむ）"""
    t0, t1 = (fi - 1) / FPS, fi / FPS; ts = sorted(set([t0 + (t1 - t0) * q / 4 for q in range(5)] + [float(x) for x in EVT if t0 < x < t1])); k = min(N - 1, cur_floor(t1)); col = pal(k); out = []
    for a, b in zip(ts, ts[1:]):
        xa, ya = ball(a); xb, yb = ball(b); out.append((xa, ya, xb, yb, col, math.hypot(xb - xa, yb - ya) / max(1e-6, b - a)))
    return out
class TrailState:
    def __init__(self): self.fi = None; self.tr = T.Trail(TR_Y0, TR_Y1, half=1.3, gain=2.3)
    def at(self, fi):
        if self.fi is None or fi != self.fi + 1:                                                    # とびとびに呼ばれた時：6秒前から積み直す（頭のコマは、終わりからつながる）
            self.tr.clear()
            for f in range(fi - 480, fi): self.tr.step(trail_segs((f - 1) % NF + 1))
        self.tr.step(trail_segs((fi - 1) % NF + 1)); self.fi = fi; return self.tr
TS = TrailState()

def make_frame(fi):
    fi = fi % NF if fi != NF else NF; t = fi / FPS if fi != NF else DUR; buf = BG.copy(); tw = t if fi != NF else 0.0   # 最後のコマ＝最初のコマ
    back = t >= TB2; kc = cur_floor(t); nd = int(np.searchsorted(EVT, t, "right")); last = EV[nd - 1] if nd else None
    for k in range(N):                                                                               # 床
        if t < TBREAK[k]:
            img, nh = slab_img(k, t); dip = 0.0; fl = 0.0
            if last is not None and last[1] == k: e = t - last[0]; dip = 4.5 * math.exp(-e * 16) * math.cos(e * 34); fl = math.exp(-e / .16)
            T.paste(buf, img, SX, int(round(TOP[k] + dip)))
            if fl > .02: reg = buf[int(TOP[k]):int(TOP[k]) + img.shape[0], SX:SX + SW]; reg[:] = np.clip(reg * (1 + .30 * fl) + .05 * fl, 0, 1)   # 当たった床が、少し明るくなる
        elif back or fi == NF:
            a = 1.0 if fi == NF else T.sstep(0, .14, t - t_back(k))
            if a > 0: T.paste(buf, SLAB[k], SX, int(round(TOP[k] - 6 * (1 - a))), al=a); T.add_glow(buf, GL_B, CX, TOP[k] + 10, pal(k), .22 * a * (1 - a) * 4)
        else:
            e = t - TBREAK[k]; c = np.array(pal(k), np.float32) / 255 * .55                          # 割れた床のあと：柱の内側に、その色の短いしるし
            for xa in (int(XL) + 1, int(XR) - 9): buf[int(TOP[k]):int(TOP[k]) + 4, xa:xa + 8] = c
            if e < .62:                                                                              # かけら：回りながら落ち、下の床（か底）に着いて消える
                al = 1 - T.sstep(.26, .62, e); th = thick(NS[k]); land = TOP[k + 1] - th / 2 - 1
                for img, x0, vx, om in PIECES[k]:
                    y = TOP[k] + th / 2 + 60 * e + .5 * 2600 * e * e; tl = (-60 + math.sqrt(3600 + 2 * 2600 * (land - TOP[k] - th / 2))) / 2600; ee = min(e, tl)
                    T.paste_rot(buf, img, x0 + vx * ee, min(y, land), om * ee * .5, al=al)
    tr = TS.at(fi) if fi != NF else TS.at(NF)
    bx, by = ball(tw); te = DUR if fi in (0, NF) else t; pts = [ball(te - q / (10 * FPS)) for q in range(7, -1, -1)]; pts[-1] = (bx, by)   # 1コマの中の動きを8点でならす（シャッターは 0.7 コマぶん）
    wake = [ball((t - q / FPS) % DUR) for q in range(0, 9)]; tr.render(buf, wakes=[(wake, pal(min(N - 1, kc)), 16)], wake_gain=.34)
    if last is not None and t - last[0] < .30:                                                       # 当たった所に、床の色の光
        e = (t - last[0]) / .30; kk = last[1]; col = pal(kk) if kk < N else (200, 170, 130); T.add_glow(buf, GL_H, ball_x(last[0]), TOP[kk] + 2, col, .55 * (1 - e) ** 1.5)
    T.add_glow(buf, GL_B, bx, by, (255, 214, 150), .30); T.add_glow(buf, GL_M, bx, by, BALLC, .55); T.blit_mb(buf, SPR, pts)
    def draw(d):
        if fi == NF or t < TLAST: rem = LIMIT - tw; left = N - kc; won = False
        elif not back: rem = LIMIT - TLAST; left = 0; won = True
        else:
            f = T.sstep(TB2, DUR - .05, t); rem = (LIMIT - TLAST) + (LIMIT - (LIMIT - TLAST)) * f; left = sum(1 for k in range(N) if t >= t_back(k)); won = False
        if fi == NF: left = N
        col = (255, 226, 122, 255) if won else (240, 118, 104, 255) if (rem <= 5.0 and not back) else (244, 244, 250, 255); lab = (196, 202, 224, 255)
        d.text((CX - 96, 336), f"{max(0, rem):.1f}", font=T.fnt(76), fill=col, anchor="rm"); d.text((CX - 84, 344), T.tr("秒", "s"), font=T.fnt(38), fill=lab, anchor="lm")
        d.text((CX + 96, 344), T.tr("のこり", "left"), font=T.fnt(T.tr(36, 38)), fill=lab, anchor="lm" if not T.EN else "lm")
        d.text((CX + 96 + T.tr(124, 86), 336), str(left), font=T.fnt(76), fill=(255, 226, 122, 255) if won else (244, 244, 250, 255), anchor="lm")
    return T.to_frame(buf, draw, grain=fi % NF)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_yukawari", exist_ok=True)
    if cmd == "info":
        print("長さ", round(DUR, 3), "秒 / コマ", NF, "/ 重力", round(G), "px/秒² / 横の速さ", round(VX), "px/秒 / 当たり", sum(NS), "回＋底", NBASE, "回 / 壁", len(WALLS), "回")
        print("割れた時刻", [round(x, 2) for x in TBREAK]); print("最後の1枚の当たり（残り秒）", [round(LIMIT - e[0], 2) for e in EV if e[1] == N - 1])
        print("間かく 最初", round(2 * math.sqrt(2 * DEP[0] / G), 2), "最後", round(2 * math.sqrt(2 * DEP[N - 1] / G), 2), "/ いちばん速い時", round(math.sqrt(2 * G * DEP[N]), 0), "px/秒")
        print("残り5秒の時の残り枚数", N - cur_floor(35.0), "/ 残り10秒", N - cur_floor(30.0), "/ 残り20秒", N - cur_floor(20.0))
        nt = notes(); ts = np.array([n[0] for n in nt]); print("音", len(nt), "個 / 間かく 最大", round(float(np.diff(ts).max()), 2), "/ 1秒ごと", [int(x) for x in np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]])
        print("頭と終わりの玉", ball(0), ball(DUR), "/ 当たった x", [round(HITX[key]) for key in sorted(HITX)])
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 1.0, 6.5, 20.0, 36.0, TLAST + .1, TLAST + 2.0, DUR - .35, DUR]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_yukawari/s_{T.LANG}_{x:05.2f}.jpg", quality=92); print(f"build_yukawari/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/yukawari1_{T.LANG}.mp4"; wav = f"build_yukawari/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
