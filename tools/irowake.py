# irowake.py — 玉のリフト → 坂を転がる → 色ごとにびんへ仕分け。いちばん多い色は？（tamalift1 への持ち主の指摘で作り直し）
#   元：5W2dXWz42Sg「Ball Lift Fills the Jar to the Line」（2.9万回／3日）。見た目（青みの灰色の地・左のリフトと黄色い板・黒いジグザグの管・下の箱の玉の山）はそろえる。
#   持ち主 12/16：「筋はいいけど仕分けされる感じがいいかもね。1番多い色はてきな。あともっと物理に従って転がってる感じがいいのでは」
#     → びんを色の数（5つ）にして、色ごとに仕分ける。問いは「いちばん多い色は？」。管の中も物理の計算（pymunk）で転がす（前は決まった速さで道にそって進めていた）
#   仕分けのしくみ：いちばん下の坂（1列でしか通れない高さ）の床に、色つきの落とし口が5つ。玉は、自分の色の落とし口だけを通りぬけて、下のびんに落ちる
#   音：リフトの板が玉をすくった瞬間（小さく）と、玉がびんに落ちた瞬間（0.2 秒ごと・びんごとに1打。びんごとに高さがちがう）。和音はカノン進行。材質は MAT
#   python3 tools/irowake.py [sim|info|stills|all]     LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "wood")
CNT = [75, 84, 80, 89, 72]; N = sum(CNT); NC = 5                          # 色ごとの数（いちばん多いのは4番め）
SX0, SX1 = 58.0, 122.0; LTOP, LBOT = 170.0, 1700.0                            # リフトの筒、上と下
XR = 1044.0                                                                    # 右の壁
R1 = ((126.0, 200.0), (1000.0, 335.0)); R2 = ((XR, 520.0), (200.0, 650.0))    # 坂1（右下がり）、坂2（左下がり）
def rail_y(x): return 700.0 + (x - 130.0) * 150.0 / 910.0                      # 仕分けの坂の床
JW, JP, JX = 136.0, 160.0, 205.0; JBOT = 1060.0                               # びんの内のりの幅、間かく、左はし、底
HTOP = 1262.0                                                                  # 下の箱の上
VL, PP, CAP = 480.0, .3, 4                                                     # リフトの速さ、板が来る間かく、板1枚に乗る数
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build_irowake", "sim.npz")
def r2_y(x): return R2[0][1] + (XR - x) * (R2[1][1] - R2[0][1]) / (XR - R2[1][0])
def hop_y(x): return 1470.0 + (XR - x) * 286.0 / (XR - SX0)                    # 箱の床（左下がり）

def simulate():
    import pymunk
    sp = pymunk.Space(); sp.gravity = (0, 1600); sp.iterations = 12; rng = np.random.default_rng(7)
    ALL = pymunk.ShapeFilter.ALL_MASKS()
    def seg(a, b, r=3, mask=None):
        s = pymunk.Segment(sp.static_body, a, b, r); s.elasticity = .1; s.friction = .3
        if mask is not None: s.filter = pymunk.ShapeFilter(mask=mask)
        sp.add(s); return s
    # 箱と筒の底
    seg((XR, hop_y(XR)), (SX0, hop_y(SX0))); seg((XR, HTOP - 100), (XR, hop_y(XR))); seg((SX1 + 3, HTOP - 4), (JX + (NC - 1) * JP + JW, HTOP - 4)); seg((SX0, 1640), (SX0, 1770)); seg((SX0, 1640), (SX1, 1640)); seg((SX1 + 3, HTOP - 100), (SX1 + 3, 1660))
    gate = seg((SX1 + 3, 1656), (SX1 + 3, 1770))
    # 坂1・坂2（天井つき）と壁
    seg(*R1); seg((R1[0][0], R1[0][1] - 56), (R1[1][0], R1[1][1] - 56)); seg(*R2)
    seg((XR, 130), (XR, R2[0][1])); seg((SX1 + 4, 140), (SX1 + 4, 200), 6); seg((SX1 + 4, 144), (R1[0][0], 144))
    seg((SX1 + 6, 260), (SX1 + 6, rail_y(130)))                                                               # 左の壁（坂2の先で折り返して、仕分けの坂へ）
    seg((XR, R2[0][1]), (XR, rail_y(XR) - 70))                                                                # 右の壁。仕分けの坂の右はしは開いていて、通りすぎた玉は下の箱へもどる
    # 仕分けの坂の床：びんの上だけ、その色の玉が通りぬける
    x = 126.0
    for k in range(NC):
        x0, x1 = JX + k * JP, JX + k * JP + JW
        seg((x, rail_y(x)), (x0, rail_y(x0))); seg((x0, rail_y(x0)), (x1, rail_y(x1)), 3, ALL ^ (1 << (k + 1)))
        seg((x0, rail_y(x0)), (x0, JBOT)); seg((x1, rail_y(x1)), (x1, JBOT)); seg((x0, JBOT), (x1, JBOT), 6); x = x1
    seg((x, rail_y(x)), (x, HTOP - 40)); seg((XR, rail_y(XR) - 70), (XR, HTOP))                             # もどりの道（右はし）
    col = np.repeat(np.arange(NC), CNT); rng.shuffle(col); rad = rng.uniform(7.7, 9.3, N); bodies = [None] * N
    def add(i, x, y, vx=0.0, vy=0.0):
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, rad[i])); b.position = (x, y); b.velocity = (vx, vy); s = pymunk.Circle(b, rad[i]); s.elasticity = .1; s.friction = .12
        s.filter = pymunk.ShapeFilter(categories=1 << (int(col[i]) + 1)); sp.add(b, s); bodies[i] = (b, s)
    k = 0; row = 0
    while k < N:
        for x in np.arange(SX1 + 24, XR - 14, 19.2):
            if k < N: add(k, x + rng.uniform(-1, 1), hop_y(x) - 14 - row * 18.6); k += 1
        row += 1
    for _ in range(480): sp.step(1 / 120)
    sp.remove(gate)
    mode = np.zeros(N, int); t1 = np.zeros(N); slot = np.zeros((N, 2)); injar = np.full(N, -1.0); wrong = 0; back = 0
    frames = []; scoop = []; fi = 0; nextp = PP; tdone = None; pending = []
    while True:
        t = fi / FPS
        for q in range(3):
            sp.step(1 / (FPS * 3))
        while t >= nextp:
            cand = [i for i in range(N) if mode[i] == 0 and bodies[i][0].position.x < SX1 + 6]; cand.sort(key=lambda i: bodies[i][0].position.y); took = cand[:CAP]
            for q, i in enumerate(took):
                sp.remove(*bodies[i]); mode[i] = 1; t1[i] = nextp; slot[i] = (SX0 + 12 + (q % 3) * 20 + rng.uniform(-1, 1), -11 - (q // 3) * 18.5)
            if took: scoop.append((nextp, len(took)))
            nextp += PP
        pos = np.zeros((N, 2), np.float32)
        for i in range(N):
            if mode[i] == 1:
                y = LBOT - VL * (t - t1[i])
                if y <= LTOP: mode[i] = 2; pending.append((t + rng.uniform(0, PP * .9), i)); pos[i] = (slot[i][0], LTOP + slot[i][1])
                else: pos[i] = (slot[i][0], y + slot[i][1])
            elif mode[i] == 2: pos[i] = (slot[i][0], LTOP + slot[i][1])                                       # 板の上で、坂へ出るのを待つ（最大 0.27 秒）
            else:
                p = bodies[i][0].position; pos[i] = (p.x, p.y)
                if mode[i] == 3 and injar[i] < 0 and p.y > HTOP: mode[i] = 0; back += 1                           # 通りすぎて箱へもどった
                if mode[i] == 3 and injar[i] < 0 and p.y > rail_y(p.x) + 24 and p.x < JX + (NC - 1) * JP + JW + 2:
                    injar[i] = t; kk = int((p.x - JX) // JP); wrong += int(kk != col[i]); (kk != col[i]) and print("ちがう", round(t, 1), round(p.x), round(p.y), col[i])
        keep = []
        for tt, i in pending:
            x, y = SX1 + 30 + rng.uniform(0, 14), 172 + rng.uniform(-6, 6)
            if tt <= t and not sp.point_query((x, y), rad[i] + 1.5, pymunk.ShapeFilter()): add(i, x, y, rng.uniform(150, 230), 0.0); mode[i] = 3   # 出口があいている時だけ出す
            else: keep.append((tt, i))
        pending = keep
        frames.append(pos); fi += 1
        if tdone is None and (injar >= 0).all(): tdone = t
        if tdone is not None and t > tdone + 3.0: break
        if t > 75: break
        if fi % 300 == 0: print(round(t, 1), np.bincount(mode, minlength=4), "びん", int((injar >= 0).sum()), "もどり", back, flush=True)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, F=np.clip(np.array(frames), -100, 2500).astype(np.float16), rad=rad, col=col, scoop=np.array(scoop), injar=injar, tdone=tdone or -1, wrong=wrong, back=back)
if not os.path.exists(CACHE) or (len(sys.argv) > 1 and sys.argv[1] == "sim"): simulate()
Z = np.load(CACHE); F = Z["F"].astype(np.float32); COLI, RAD, SCOOP, INJAR, TDONE = Z["col"], Z["rad"], Z["scoop"], Z["injar"], float(Z["tdone"])
NF = len(F) - 1; DUR = NF / FPS; WIN = int(np.argmax(CNT))

# ---------- 音 ----------
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4, max_same=3)
    for k, (t, c) in enumerate(SCOOP):
        if k % 2 == 0: A.hit(float(t), .05 + .08 * (k // 2 % 3), vel=.24)
    for b in np.arange(0, DUR, .2):                                           # 0.2 秒ごとに1打：その間にいちばん多く落ちたびんの高さで
        m = (INJAR >= b) & (INJAR < b + .2)
        if not m.any(): continue
        k = int(np.bincount(COLI[m], minlength=NC).argmax()); A.hit(float(INJAR[m].min()), .35 + .14 * k, vel=min(.85, .46 + .2 * math.log10(int(m.sum()) + 1)))
    return A.write(path, target_rms=.18)

# ---------- 絵 ----------
BCOL = [(.96, .45, .62), (.98, .68, .28), (.45, .85, .55), (.42, .70, .96), (.74, .52, .94)]
NAME = [("ピンク", "Pink"), ("オレンジ", "Orange"), ("緑", "Green"), ("青", "Blue"), ("紫", "Purple")]
DARK = (.045, .05, .065)
def build_static():
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; xx = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    buf = (np.array([.27, .30, .37], np.float32) * (1 - .45 * yy) * (1.05 - .25 * np.abs(xx - .45))).astype(np.float32) + np.zeros((H, W, 3), np.float32)
    def poly(pts, c=DARK): cv2.fillPoly(buf, [(np.array(pts) * 16).round().astype(np.int32)], c, cv2.LINE_AA, 4)
    def band(a, b, h=62): poly([(a[0], a[1] + 6), (b[0], b[1] + 6), (b[0], b[1] - h), (a[0], a[1] - h)])    # 坂：床から上へ h の黒い管
    xe = JX + (NC - 1) * JP + JW
    band(*R1); band(*R2); band((126, rail_y(126)), (xe + 5, rail_y(xe + 5)))                                  # 坂1・坂2・仕分けの坂
    poly([(R1[1][0] - 8, R1[1][1] - 62), (XR + 6, R1[1][1] - 62), (XR + 6, R2[0][1] + 6), (R1[1][0] - 8, r2_y(R1[1][0] - 8) + 6)])   # 右の折り返し
    poly([(SX1 + 6, r2_y(R2[1][0]) - 62), (R2[1][0] + 14, r2_y(R2[1][0] + 14) - 62), (R2[1][0] + 14, rail_y(R2[1][0] + 14) + 6), (SX1 + 6, rail_y(126) + 6)])   # 左の折り返し
    poly([(xe + 5, rail_y(xe + 5) - 62), (XR + 6, rail_y(XR) - 62), (XR + 6, HTOP + 2), (xe + 5, HTOP + 2)])    # 右はしのもどりの道
    edge = (.30, .33, .40)
    for a, b in (R1, R2, ((126, rail_y(126)), (JX, rail_y(JX)))): cv2.line(buf, (int(a[0]), int(a[1] + 6)), (int(b[0]), int(b[1] + 6)), edge, 3, cv2.LINE_AA)   # 床のふち（坂の形が見える）
    poly([(SX0 - 4, 140), (R1[0][0] + 4, 140), (R1[0][0] + 4, 205), (SX1 + 4, 205), (SX1 + 4, 1774), (SX0 - 4, 1774)])   # リフトの筒
    poly([(SX1, HTOP), (XR + 6, HTOP), (XR + 6, hop_y(XR) + 6), (SX1, hop_y(SX1) + 6)])                                  # 箱
    for k in range(NC):
        x0, x1 = JX + k * JP, JX + k * JP + JW; poly([(x0 - 5, rail_y(x0)), (x1 + 5, rail_y(x1)), (x1 + 5, JBOT + 9), (x0 - 5, JBOT + 9)])
    return buf
BG = build_static()
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS; buf = BG.copy(); P = F[fi]
    for k in range(NC):
        for (x, y), r in zip((P[COLI == k] * 16).round().astype(np.int32), RAD[COLI == k]):
            cv2.circle(buf, (int(x), int(y)), int(r * 16), BCOL[k], -1, cv2.LINE_AA, 4)
            cv2.circle(buf, (int(x - r * 5), int(y - r * 5)), int(r * 4.5), tuple(min(1.0, c + .22) for c in BCOL[k]), -1, cv2.LINE_AA, 4)   # 小さな光（転がりは見えないが、玉らしく）
    ph = (t / PP) % 1
    for k in range(-1, 16):
        y = LBOT - (k + ph) * VL * PP
        if LTOP - 14 < y < LBOT + 4: cv2.line(buf, (int(SX0 - 6), int(y)), (int(SX1 + 6), int(y)), (.86, .72, .22), 5, cv2.LINE_AA)
    done = TDONE > 0 and t >= TDONE + .5
    for k in range(NC):
        x0, x1 = JX + k * JP, JX + k * JP + JW; win = done and k == WIN; c = (1.0, .89, .48) if win else (.72, .74, .78)
        cv2.polylines(buf, [np.array([(x0 - 5, rail_y(x0) + 8), (x0 - 5, JBOT + 9), (x1 + 5, JBOT + 9), (x1 + 5, rail_y(x1) + 8)], np.int32)], False, c, 5 if win else 3, cv2.LINE_AA)
        cv2.line(buf, (int(x0 + 4), int(rail_y(x0 + 4))), (int(x1 - 4), int(rail_y(x1 - 4))), BCOL[k], 6, cv2.LINE_AA)   # 色つきの落とし口
    cnt = [int(((INJAR >= 0) & (INJAR <= t) & (COLI == k)).sum()) for k in range(NC)]
    def draw(d):
        T.fit_text(d, (W / 2 + 40, 58), T.tr("色ごとに、びんへ仕分ける", "Sorted into jars by color"), 42, 860, (244, 244, 250, 255))
        T.fit_text(d, (W / 2 + 40, 112), T.tr("いちばん多い色は？", "Which color has the most?"), 46, 860, (255, 226, 122, 255))
        for k in range(NC):
            win = done and k == WIN; x = JX + k * JP + JW / 2
            d.text((x, JBOT + 44), str(cnt[k]), font=T.fnt(44 if win else 38), fill=(255, 226, 122, 255) if win else tuple(int(v * 255) for v in BCOL[k]) + (255,), anchor="mm")
    return T.to_frame(buf, draw, grain=fi)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("info", "sim"):
        print("玉", N, "/ 長さ", round(DUR, 2), "/ ぜんぶ入った", round(TDONE, 2), "/ 最初にびんへ", round(float(INJAR[INJAR >= 0].min()), 2), "/ 入っていない", int((INJAR < 0).sum()), "/ ちがうびん", int(Z["wrong"]), "/ もどった回数", int(Z["back"])); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 5, 14, 26, TDONE - 4, DUR - .2]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_irowake/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/irowake1_{T.LANG}.mp4"; wav = f"build_irowake/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
