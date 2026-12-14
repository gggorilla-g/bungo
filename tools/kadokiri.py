# kadokiri.py — 当たるたびに角が1つ切れる。何角形で、すき間を通れる？（backlog の AE）
#   参考にした文脈（探す係 12/10 のメモ）：jyhSu_dP9k8（1.45万回／2日、登録3,410人、17秒）。V 字の坂で跳ねる四角形の角が、当たるたびに切れ、
#           右上の数字が 4 → 33。33角形で底のすき間をぬける。当たるたびにクラシックの旋律の次の音。
#           まねたのは「V 字の坂・当たるたびに角が1つ切れる・角の数の数字・すき間を通れたら終わり・当たるたびに旋律の次の音」まで
#   決まり（1つ）：形が坂に当たると、当たった所にいちばん近い角が切り落とされる（その角の両どなりの辺を、それぞれ 24% の所で結んで切る）。辺は1本ふえる
#   結末：形がすき間より細くなった所で、すき間をぬけて下へ落ちる。上から次の四角形が落ちてきて、頭のコマにつながる（中身でループ）
#   音：切れた瞬間だけ。高さはパッヘルベルのカノンの旋律を1音ずつ順に（材質は MAT）。坂の木に当たる音
#   python3 tools/kadokiri.py [info|stills|all]     LANG_OUT=en で英語（英語版の立体は、日本語版に OK が出てから）
import math, os, sys
import numpy as np, cv2, pymunk
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "wood")
CUT = float(os.environ.get("CUT", ".24")); GAP = float(os.environ.get("GAP", "290")); SIDE = 300.0
EL = float(os.environ.get("EL", ".86")); VMIN = float(os.environ.get("VMIN", "220"))
YB = 1590.0; XA, YA = 100.0, 910.0                                            # すき間の高さ、坂の上のはし
XG0, XG1 = W / 2 - GAP / 2, W / 2 + GAP / 2
RAMPS = [((XA, YA), (XG0, YB)), ((W - XA, YA), (XG1, YB))]
X0 = float(os.environ.get("X0", "548")); A0 = float(os.environ.get("A0", "0.32")); Y0 = 480.0; PRE = .55
LA = [76, 74, 72, 71, 69, 67, 69, 71]; LB = [72, 71, 69, 67, 65, 64, 65, 62]; LC = [72, 76, 79, 77, 76, 72, 76, 74, 72, 69, 72, 79, 77, 81, 79, 77]
MEL = LA + LB + LC + LA                                                       # カノンの旋律（ミ レ ド シ ラ ソ ラ シ …）。切れるたびに次の音

def cut_corner(vs, i):
    n = len(vs); a, b, c = vs[i - 1], vs[i], vs[(i + 1) % n]
    p = b + (a - b) * CUT; q = b + (c - b) * CUT; out = []
    for k in range(n):
        if k == i: out += [p, q]
        else: out.append(vs[k])
    return np.array(out), np.array([p, b, q])
GR = float(os.environ.get("GR", "3500")); YTOP = float(os.environ.get("YTOP", "670")); OM = float(os.environ.get("OM", "1.7"))   # 重力、はね上がる高さ（形の中心）、回る速さ（ラジアン／秒）
NRM = []
for (a, b), sg in zip(RAMPS, (1, -1)):
    d = np.array(b) - np.array(a); n = np.array([d[1], -d[0]]) * sg; n /= np.linalg.norm(n)
    if n[1] > 0: n = -n
    NRM.append((np.array(a), n))
def world(vs, x, y, ang):
    c, s_ = math.cos(ang), math.sin(ang); return np.stack([x + vs[:, 0] * c - vs[:, 1] * s_, y + vs[:, 0] * s_ + vs[:, 1] * c], 1)
DEPTH = float(os.environ.get("DEPTH", "16"))
def cut_flat(vs, P, i, x, y, ang):
    """当たった坂と平行な線で、当たった所から DEPTH の深さまでを切り落とす。返すのは新しい形と、切り落としたかけら（画面の座標）"""
    best = None
    for A, n in NRM:
        d = (P - A) @ n
        if best is None or d.min() < best[0]: best = (d.min(), n, d)
    _, n, d = best; lim = d.min() + DEPTH * np.hypot(vs[:, 0], vs[:, 1]).max() / 100; keep, cut = [], []; m = len(P)   # 深さは、いまの形の大きさに比例
    for k in range(m):
        a, b = k, (k + 1) % m; da, db = d[a] - lim, d[b] - lim
        if da >= 0: keep.append(vs[a])
        else: cut.append(P[a])
        if (da >= 0) != (db >= 0):
            f = da / (da - db); pv = vs[a] + (vs[b] - vs[a]) * f; pw = P[a] + (P[b] - P[a]) * f; keep.append(pv); cut.append(pw)
    return np.array(keep), np.array(cut)
def touch(P):
    """坂（のばした線）にめりこんだ深さと、いちばん深い頂点。すき間の下まで来ていれば None"""
    best = (0.0, None)
    for A, n in NRM:
        d = (P - A) @ n; i = int(np.argmin(d))
        if d[i] < best[0] and P[i][1] <= YB: best = (d[i], i)
    return best
def simulate():
    """形は x＝まん中のまま、回りながら落ちる。坂に当たったら、当たった角を切り、いつも同じ高さ（YTOP）まではね上がる"""
    h = SIDE / 2; vs = np.array([[-h, -h], [h, -h], [h, h], [-h, h]], float)
    dt = 1 / 2400; t = -PRE; y = YTOP - .5 * GR * PRE * PRE - 0.0; vy = GR * 0; ang = A0
    y = YTOP - 900; vy = math.sqrt(2 * GR * 0) ; t0 = -PRE
    # 頭の前：画面の上から落ちてきて、t=0 に YTOP を通る
    vy = 0.0; y = YTOP - .5 * GR * PRE * PRE
    rec = []; cuts = []; texit = None; nxt = -PRE
    while t < 70:
        t += dt; vy += GR * dt; y += vy * dt; ang += OM * dt; x = W / 2
        if texit is None:
            P = world(vs, x, y, ang); dep, i = touch(P)
            if i is not None and vy > 0:
                vs, tri = cut_corner(vs, i); cuts.append((t, len(vs), world(tri, x, y, ang), (0.0, vy), ang))
                y += -dep * 1.0; vy = -math.sqrt(2 * GR * max(1.0, y - YTOP))     # 同じ高さまではね上がる
            if P[:, 1].min() > YB + 10: texit = t
        if t >= nxt - 1e-9: rec.append((t, x, y, ang, vs.copy())); nxt += 1 / FPS
        if texit is not None and t > texit + 1.0: break
    return rec, cuts, texit
REC, CUTS, TEXIT = simulate()
NCUT = len(CUTS); NFIN = 4 + NCUT
TOUT = (TEXIT or 60) + .45                                                    # 形が見えなくなる時刻
DUR = TOUT + PRE; NF = int(round(DUR * FPS)); DUR = NF / FPS
def state(t):
    """動画の時刻 t の形：(x, y, 角度, 頂点)。最後は、頭の前の落ちてくる所をもう一度"""
    if t > DUR - PRE - 1e-9: t = t - DUR
    i = min(len(REC) - 1, max(0, int(round((t + PRE) * FPS)))); return REC[i]

# ---------- 音 ----------
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4)
    for k, (t, n, tri, v, a) in enumerate(CUTS): A.note(t, MEL[k % len(MEL)], vel=min(.95, .55 + math.hypot(*v) / 4000), pan=.5 + .3 * (tri[1][0] - W / 2) / (W / 2))
    return A.write(path)

# ---------- 絵 ----------
def build_static():
    buf = T.background(center=(W / 2, 1100)); dark = (np.array([.62, .47, .32], np.float32), np.array([.48, .35, .24], np.float32))
    for q, (a, b) in enumerate(RAMPS):
        L = int(math.hypot(b[0] - a[0], b[1] - a[1])) + 30; plank = T.wood_stack(L, 26, 1, seed=70 + q, gap=0, tones=dark)
        ang = math.atan2(b[1] - a[1], b[0] - a[0]); cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        T.paste_rot(buf, plank, cx - 14 * math.sin(ang) * -1, cy + 14 * math.cos(ang), ang)
    return buf
BG = build_static()
COL = np.array([236, 178, 120], np.float32) / 255
def draw_poly(buf, x, y, ang, vs, glow=0.0):
    c, s = math.cos(ang), math.sin(ang); P = np.stack([x + vs[:, 0] * c - vs[:, 1] * s, y + vs[:, 0] * s + vs[:, 1] * c], 1)
    x0, y0 = int(P[:, 0].min()) - 4, int(P[:, 1].min()) - 4; x1, y1 = int(P[:, 0].max()) + 5, int(P[:, 1].max()) + 5
    if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H: return
    hh, ww = y1 - y0, x1 - x0; m = np.zeros((hh * 4, ww * 4), np.uint8); cv2.fillPoly(m, [((P - [x0, y0]) * 4).round().astype(np.int32)], 255, cv2.LINE_AA)
    a = cv2.resize(m.astype(np.float32) / 255, (ww, hh), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32); u = (xx + x0 - x) / (SIDE * .7); v = (yy + y0 - y) / (SIDE * .7)
    sh = np.clip(1.05 - .35 * (u * .55 + v * .8), .55, 1.2)                     # 左上が明るい
    edge = np.clip(1 - cv2.erode(a, np.ones((7, 7), np.uint8)) * 1.0, 0, 1) * a  # ふちの明るい面取り
    rgb = COL[None, None, :] * sh[..., None] + edge[..., None] * .18 + glow * .25
    T.paste(buf, np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32), x0, y0)
GLH = T.glow(40)
def make_frame(fi):
    fi = fi % NF if fi != NF else NF; t = fi / FPS if fi != NF else 0.0; buf = BG.copy()
    tt, x, y, ang, vs = state(t); ncut = sum(1 for c in CUTS if c[0] <= t) if t <= DUR - PRE else 0
    if T.EN: buf = frame3d(t, x, y, ang, vs, ncut)
    else:
        for k, (tc, n, tri, v, a) in enumerate(CUTS):                             # 切れた角のかけら：落ちながら回って消える
            e = t - tc
            if 0 <= e < 1.3 and t <= DUR - PRE:
                off = np.array([v[0] * .25 * e, v[1] * .25 * e + .5 * 1500 * e * e]); cen = tri.mean(0); rot = (k % 2 * 2 - 1) * 4 * e
                R2 = np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]]); P = (tri - cen) @ R2.T + cen + off
                al = 1 - T.sstep(.6, 1.3, e); img = np.zeros((H, W), np.float32) if False else None
                pts = (P * 16).round().astype(np.int32); col = tuple(float(q) * al + .03 for q in COL * .9)
                cv2.fillConvexPoly(buf, pts, col, cv2.LINE_AA, 4)
        last = [c for c in CUTS if c[0] <= t and t - c[0] < .25 and t <= DUR - PRE]
        if last: T.add_glow(buf, GLH, last[-1][2][1][0], last[-1][2][1][1], (255, 220, 170), .5 * (1 - (t - last[-1][0]) / .25))
        draw_poly(buf, x, y, ang, vs)
    n = 4 + ncut; done = t > (TEXIT or 99) and t <= DUR - PRE
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("坂に当たるたび、角が1つ切れる", "Every bounce cuts off one corner"), 48, 900, (244, 244, 250, 255))
        T.fit_text(d, (W / 2, 224), T.tr("何角形で、すき間を通れる？", "How many sides to fit through the gap?"), 56, 900, (255, 226, 122, 255))
        gold = (255, 226, 122, 255) if done else (244, 244, 250, 255)
        d.text((W / 2 + 10, 360), str(n), font=T.fnt(110), fill=gold, anchor="rm"); d.text((W / 2 + 24, 372), T.tr("角形", "sides"), font=T.fnt(48), fill=(196, 202, 224, 255), anchor="lm")
        if done: T.fit_text(d, (W / 2, 1700), T.tr(f"{NFIN}角形で、通れた", f"Through at {NFIN} sides"), 50, 800, (255, 226, 122, 255))
    return T.to_frame(buf, draw, grain=fi % NF)

# ---------- 英語版：立体（12/14 持ち主「英語版は3Dっぽい方が良さそう。空間的広がりのギミックがある感じのやつ」） ----------
SU = 100.0; DEP = 1.3                                                         # 1単位＝100px、形の厚み（奥行き）
def w3(x, y, z=0.0): return np.array([(x - W / 2) / SU, z, (YB - y) / SU])  # 画面の座標 → 立体（x 右・y 奥・z 上）
LIT = np.array([-.45, -.55, .70]); LIT /= np.linalg.norm(LIT)
def cam3(t):
    """カメラ：少し上の手前から。ゆっくり横に回りこみ（行って戻る）、最後に通る所でゆっくり寄る"""
    az = math.radians(-90 + 28 * math.sin(2 * math.pi * t / DUR)); el = math.radians(16 + 6 * math.sin(4 * math.pi * t / DUR))
    tgt = np.array([0.0, 0.0, 4.2]); dist = 17.5; eye = tgt + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    f = tgt - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); return eye, f, r, u
def pj(P, c):
    eye, f, r, u = c; d = P - eye; z = d @ f; return np.stack([W / 2 + 1250 * (d @ r) / z, 1080 - 1250 * (d @ u) / z], -1), z
def prism(P2, dep, y0=0.0):
    """平らな形（画面の座標の点列）を、奥行き dep の柱にする。面のリスト [(点, 法線)]"""
    F = np.array([w3(x, y, y0 - dep / 2) for x, y in P2]); B = np.array([w3(x, y, y0 + dep / 2) for x, y in P2]); n = len(P2); out = []
    out.append((F, np.array([0, -1.0, 0]))); out.append((B[::-1], np.array([0, 1.0, 0])))
    for k in range(n):
        q = np.array([F[k], F[(k + 1) % n], B[(k + 1) % n], B[k]]); e = q[1] - q[0]; nn = np.array([e[2], 0, -e[0]]); nn /= max(1e-9, np.linalg.norm(nn))
        if nn @ (q.mean(0) - F.mean(0)) < 0: nn = -nn
        out.append((q, nn))
    return out
def plank_pts(a, b, th=.26):
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); nx, ny = -math.sin(ang), math.cos(ang); a2 = (a[0] - nx * 0, a[1] - ny * 0)
    return [a, b, (b[0] + nx * th * SU, b[1] + ny * th * SU), (a[0] + nx * th * SU, a[1] + ny * th * SU)]
RAMP3 = [prism(plank_pts(a, b), 4.2) for a, b in RAMPS]
FLOORZ = -7.0
def floor_face():
    return (np.array([[-60, -12, FLOORZ], [60, -12, FLOORZ], [60, 90, FLOORZ], [-60, 90, FLOORZ]], float), np.array([0, 0, 1.0]))
BG3 = T.background(center=(W / 2, 1080))
WOODC = np.array([.62, .47, .32]); SHAPEC = np.array(COL, float)
def frame3d(t, x, y, ang, vs, ncut):
    c = cam3(t); buf = BG3.copy(); faces = []
    F, n = floor_face(); faces.append((F, n, np.array([.20, .17, .15]), 1))
    for q in RAMP3:
        for P, n_ in q: faces.append((P, n_, WOODC, 0))
    P2 = world(vs, x, y, ang); sh = prism(P2, DEP)
    for P, n_ in sh: faces.append((P, n_, SHAPEC, 0))
    for k, (tc, nn, tri, v, a) in enumerate(CUTS):                            # 切れた角のかけら
        e = t - tc
        if 0 <= e < 1.3 and t <= DUR - PRE:
            off = np.array([v[0] * .25 * e, v[1] * .25 * e + .5 * 1500 * e * e]); cen = tri.mean(0); rot = (k % 2 * 2 - 1) * 4 * e
            R2 = np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]]); Pt = (tri - cen) @ R2.T + cen + off
            for P, n_ in prism(Pt, DEP * .9, (k % 3 - 1) * .2): faces.append((P, n_, SHAPEC * (1 - T.sstep(.6, 1.3, e) * .6), 0))
    eye = c[0]; items = []
    for P, n_, col, flat in faces:
        if (eye - P.mean(0)) @ n_ <= 0: continue                               # 向こう向きの面は描かない
        S, z = pj(P, c); items.append((float(z.mean()), S, n_, col, flat))
    items.sort(key=lambda it: -it[0])
    for z, S, n_, col, flat in items:
        lam = .45 + .62 * max(0.0, float(n_ @ LIT)); cc = np.clip(col * (lam if not flat else 1.0), 0, 1)
        cv2.fillConvexPoly(buf, (S * 16).round().astype(np.int32), (float(cc[0]), float(cc[1]), float(cc[2])), cv2.LINE_AA, 4)
    # 床に落ちる形の影（真下に、ぼかして）
    sp, _ = pj(np.array([w3(xx, yy, 0) * [1, 1, 0] + [0, 0, FLOORZ] for xx, yy in P2]), c)
    m = np.zeros((H, W), np.float32); cv2.fillConvexPoly(m, (sp * 16).round().astype(np.int32), 1.0, cv2.LINE_AA, 4); m = cv2.GaussianBlur(m, (0, 0), 12)
    hgt = (YB - y) / SU - FLOORZ; buf *= (1 - .45 * m * float(np.clip(1.2 - hgt / 14, .2, 1)))[..., None]
    last = [cc for cc in CUTS if cc[0] <= t and t - cc[0] < .25 and t <= DUR - PRE]
    if last:
        p, _ = pj(np.array([w3(last[-1][2][1][0], last[-1][2][1][1], -DEP / 2)]), c); T.add_glow(buf, GLH, p[0][0], p[0][1], (255, 220, 170), .5 * (1 - (t - last[-1][0]) / .25))
    return buf

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_kadokiri", exist_ok=True)
    if cmd == "info":
        ts = [c[0] for c in CUTS]; print("切れた回数", NCUT, "→", len(REC[-1][4]), "角形 / 通った", TEXIT and round(TEXIT, 2), "/ 長さ", round(DUR, 2), "/ 間かく 最大", round(float(np.diff([0] + ts).max()), 2) if ts else "-")
        print("1秒ごと", [int(x) for x in np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.0, 10.0, 25.0, (TEXIT or 40) - 1, (TEXIT or 40) + .3, DUR - .2]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_kadokiri/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_kadokiri/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/kadokiri1_{T.LANG}.mp4"; wav = f"build_kadokiri/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
