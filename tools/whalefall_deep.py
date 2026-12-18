# whalefall_deep.py — 深海の底に沈んだクジラ（鯨骨生物群集）の4段階を切り絵で作る。文字は出さない。速い動きは出さない
#   実際の段階（Smith & Baco 2003 などの4段階）：
#   1 腐肉を食べる生き物（数か月〜2年）：体がまだ残る。ヌタウナギが群がり、オンデンザメ・ソコダラ・カニが来る
#   2 栄養の多い時期（〜数年）：肉はほぼなくなり骨と残り。まわりの泥に巻貝・コシオリエビ・ダイオウグソクムシ
#   3 骨から硫化物が出る時期（数十年）：白い骨に細菌のマット、ホネクイハナムシ（赤）、イガイ、巻貝、コシオリエビ
#   4 礁（その後）：骨はほとんど泥に埋もれ、イソギンチャクとガラス海綿がつく
#   カメラは動かない。どの場面も 192秒でぴったり元にもどるループ
#   python3 tools/whalefall_deep.py preview → build_whalefall/deep_all.jpg ／ clip 1..4 → build_whalefall/deep_<n>.mp4
import math, os, sys, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kirie as K
import whalefall_creatures as C
import whalefall as WF
W, H, FPS = 1920, 1080, 30; BD = "build_whalefall"; L = 192.0; CX, FY = 960, 740       # FY：泥の面の高さ
WF.H, WF.W = H, W
def Lw(w): return 2 * math.pi * max(1, round(w * L / (2 * math.pi))) / L
TOP, BOT = np.array([.055, .095, .155], np.float32), np.array([.025, .045, .080], np.float32)
BG = (TOP[None, None] * (1 - np.linspace(0, 1, H)[:, None, None]) + BOT[None, None] * np.linspace(0, 1, H)[:, None, None]) * np.ones((1, W, 1), np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
LAMP = np.exp(-(((xx - CX) / 1000) ** 2 + ((yy - FY) / 480) ** 2))[..., None] * np.array([.08, .11, .12], np.float32)   # 見やすさのための、ごく淡い明るさ
BG = BG + LAMP
FLOOR = [K.Band(FY - 10 + k * 70, 10 - 2 * k, (0, 0, 0), k=.003, seed=7 + k, shadow=6, sh_a=.35) for k in range(4)]
FCOL = [(.16, .17, .19), (.13, .14, .16), (.10, .11, .13), (.075, .085, .10)]
# クジラの体（横向き、頭が右）と骨（頭を右に向けるため左右反転）
DEAD = (np.load(f"{BD}/dead_ids.npz")["a"] > 0).astype(np.uint8) * 255
def body_mask(scale=1.0, sink=0):
    m = np.zeros((H, W), np.uint8); d = cv2.resize(DEAD, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA); h, w = d.shape
    ys, xs = np.nonzero(d); d = d[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; h, w = d.shape
    x0, y0 = CX - w // 2, FY + sink - h; m[max(0, y0):y0 + h, x0:x0 + w] = d[max(0, -y0):, :]; return m
def bone_mask(L_=880, bury=0):                               # ザトウクジラの骨（横から、頭が右）。頭骨・下あご・背骨と突起・肋骨・胸びれの骨
    m = np.zeros((H * 2, W * 2), np.uint8); S = 2; sy = FY - 55 + bury; x0 = CX - L_ * .5        # x0：尾の先
    P = lambda pts: (np.array(pts) * S).astype(np.int32)
    sk0 = x0 + L_ * .74                                                     # 頭骨のうしろ
    sk = [(sk0, sy - L_ * .045), (sk0 + L_ * .05, sy - L_ * .05), (sk0 + L_ * .12, sy - L_ * .03), (x0 + L_, sy - L_ * .006), (x0 + L_ - L_ * .004, sy + L_ * .004),
          (sk0 + L_ * .12, sy + L_ * .006), (sk0 + L_ * .04, sy + L_ * .022), (sk0, sy + L_ * .02)]
    cv2.fillPoly(m, [P(sk)], 255, cv2.LINE_AA, 0)
    jaw = [(sk0 + L_ * .02 + L_ * .24 * u, sy + L_ * .03 + L_ * .025 * math.sin(math.pi * u) - L_ * .02 * u) for u in np.linspace(0, 1, 30)]
    cv2.polylines(m, [P(jaw)], False, 255, int(L_ * .012 * S), cv2.LINE_AA)
    n = 46
    for i in range(n):
        u = i / (n - 1); x = sk0 - 6 - L_ * .72 * u; w = L_ * .0135 * (1 - .65 * u); h = L_ * .022 * (1 - .75 * u)
        cv2.rectangle(m, tuple(P((x - w * .45, sy - h * .5))), tuple(P((x + w * .45, sy + h * .5))), 255, -1, cv2.LINE_AA)
        if u < .72: sp = L_ * .03 * (1 - u) ** .7; cv2.line(m, tuple(P((x, sy - h * .4))), tuple(P((x - sp * .45, sy - h * .5 - sp))), 255, max(2, int(w * .35 * S)), cv2.LINE_AA)
        if .45 < u < .85: cv2.line(m, tuple(P((x, sy + h * .4))), tuple(P((x - h * .5, sy + h * .5 + h * .9))), 255, max(2, int(w * .3 * S)), cv2.LINE_AA)
    for k in range(14):                                                     # 肋骨：背骨から下へ、うしろへそる弧（くずれて泥に向かう）
        u = .02 + k * .022; x = sk0 - 6 - L_ * .72 * u; ln = L_ * (.07 + .06 * math.sin(math.pi * min(1, k / 11)))
        rib = [(x - ln * .35 * v ** 1.4, sy + L_ * .006 + ln * v * (1 - .25 * v)) for v in np.linspace(0, 1, 16)]
        cv2.polylines(m, [P(rib)], False, 255, max(3, int(L_ * .0045 * S)), cv2.LINE_AA)
    fx, fy = sk0 - L_ * .03, sy + L_ * .03                                   # 胸びれの骨：肩甲骨の扇、上腕・前腕、長い指
    cv2.fillPoly(m, [P([(fx - L_ * .03, fy - L_ * .02), (fx + L_ * .03, fy - L_ * .025), (fx + L_ * .005, fy + L_ * .02)])], 255, cv2.LINE_AA)
    arm = [(fx, fy), (fx - L_ * .05, fy + L_ * .05), (fx - L_ * .09, fy + L_ * .075)]
    cv2.polylines(m, [P(arm)], False, 255, int(L_ * .009 * S), cv2.LINE_AA)
    for d in range(4):
        ax, ay = arm[-1]; ex, ey = ax - L_ * (.16 - d * .02), ay + L_ * (.04 + d * .012)
        for q in range(7): v0, v1 = q / 7, (q + .78) / 7; cv2.line(m, tuple(P((ax + (ex - ax) * v0, ay + (ey - ay) * v0 + d * 4))), tuple(P((ax + (ex - ax) * v1, ay + (ey - ay) * v1 + d * 4))), 255, max(2, int(L_ * .004 * S)), cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)
R = np.random.default_rng(11)
BODY0 = body_mask(1.0, 30); BONE = bone_mask(); BONE4 = bone_mask(bury=30)
BODY = BODY0                                   # 体を骨の長さ（約14m）に合わせる（持ち主：骨へ少しずつ変わるとき、骨が体からはみ出さないように）
TOPE = np.array([np.argmax(BODY[:, x] > 0) if BODY[:, x].any() else H for x in range(W)])   # 体の上の輪郭
def patches(mask, n, rmin, rmax, seed, keep=None):            # 骨や体の上の小さな紙片（細菌のマット・残った肉）
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.uint8); ys, xs = np.nonzero(mask)
    for i in r.integers(0, len(ys), n): cv2.ellipse(m, (int(xs[i]), int(ys[i])), (int(r.uniform(rmin, rmax)), int(r.uniform(rmin, rmax) * .45)), r.uniform(-15, 15), 0, 360, 255, -1, cv2.LINE_AA)
    return m & cv2.dilate(keep if keep is not None else mask, np.ones((7, 7), np.uint8))
TISSUE = patches(BODY0 & (yy > FY - 110).astype(np.uint8) * 255, 34, 14, 44, 2, BODY0)   # 段階2（書き出し済み）と同じ形          # 段階2：下に残った肉
MAT3 = patches(BONE, 90, 6, 22, 3)                                                              # 段階3：白い細菌のマット
MAT2 = np.zeros((H, W), np.uint8)                                                               # 段階2：泥に広がる白っぽいしみ
for k in range(14): cv2.ellipse(MAT2, (int(CX + R.normal(0, 420)), int(FY + 12 + R.uniform(0, 30))), (int(R.uniform(40, 120)), int(R.uniform(5, 10))), 0, 0, 360, 255, -1, cv2.LINE_AA)
SNOW = np.zeros((H, W), np.uint8)
for _ in range(260): cv2.circle(SNOW, (int(R.uniform(0, W)), int(R.uniform(0, H))), int(R.choice([1, 1, 2])), 255, -1, cv2.LINE_AA)
SNOWF = cv2.GaussianBlur(SNOW.astype(np.float32) / 255, (0, 0), .9)[..., None] * np.array([.30, .36, .40], np.float32)
def put(b, f, t, x, y, s, col, flip=False, sh=3, ang=0.0):
    m = np.zeros((H, W), np.uint8); shp, ho = f(t)
    if ang: c_, s_ = math.cos(ang), math.sin(ang); shp = [(np.array(p) - .5) @ np.array([[c_, s_], [-s_, c_]]) + .5 for p in shp]; ho = [(np.array(p) - .5) @ np.array([[c_, s_], [-s_, c_]]) + .5 for p in ho]
    C.draw(m, shp, ho, x, y, s, flip); K.layer(b, m, col, sh, .35)
def loop_x(t, x0, amp, n, ph=0): return x0 + amp * math.sin(2 * math.pi * n * t / L + ph)
def cross(t, t0, dur, xa, xb):                                 # t0 から dur 秒で xa→xb。それ以外は画面の外
    u = ((t - t0) % L) / dur; return None if u > 1 else xa + (xb - xa) * u
TOFF = 0.0; XF = 3.0                                           # 生き物のうねりは192秒で元にもどらないので、最初の3秒を「1周あと」の絵から溶かしてつなぐ
SLOW = .3                                                      # 生き物の体の動き（うねり・脚）はゆっくり
# 大きさ：クジラ（ザトウクジラ約14m）を画面で約1560px とし、1m ≒ 110px。大きい生き物は実寸どおり。
#   ただし 10cm 以下の小さな生き物（巻貝・コシオリエビ・イガイ・イソギンチャク）は実寸だと数pxになるので、2〜3倍にして数を多くする
PXM = 64                                                       # 持ち主「落ちたときも、落ちる前と同じくらいのサイズ感で」：クジラ約900px＝14m
def many(b, f, items, col, sh=2):                              # 同じ種類をまとめて1枚の紙に（速い）
    m = np.zeros((H, W), np.uint8)
    for (tt, x, y, sz, fl) in items: shp, ho = f(tt); C.draw(m, shp, ho, x, y, sz, fl)
    K.layer(b, m, col, sh, .3)
def on_top(mask, n, seed, x0=0, x1=W, dy=0):                   # mask の上の輪郭に沿った点
    r = np.random.default_rng(seed); top = np.array([np.argmax(mask[:, x] > 0) if mask[:, x].any() else -1 for x in range(W)])
    xs = np.nonzero((top >= 0) & (np.arange(W) >= x0) & (np.arange(W) < x1))[0]; pick = np.sort(r.choice(xs, n, replace=False))
    return [(int(x), int(top[x]) + dy, r.uniform(0, 6.28), bool(r.integers(0, 2))) for x in pick]
def on_floor(n, seed, x0=150, x1=W - 150, dy=14):
    r = np.random.default_rng(seed); return [(int(x), FY + dy + int(r.uniform(-4, 8)), r.uniform(0, 6.28), bool(r.integers(0, 2))) for x in np.sort(r.uniform(x0, x1, n))]
_r = np.random.default_rng(21); _xs = np.nonzero(BODY.any(0))[0]; _bx0, _bx1 = _xs.min(), _xs.max()
HAG = []                                                       # ヌタウナギ：体のまわりを、ゆっくり泳ぎまわる（実寸約60cm を、見分けられるよう約1mに）
for k in range(14):
    x = int(_r.uniform(_bx0 + 80, _bx1 - 80)); ys_ = np.nonzero(BODY[:, x] > 0)[0]
    y = int(ys_.min() - _r.uniform(25, 110)) if _r.random() < .75 else int(min(FY - 10, ys_.max() + _r.uniform(10, 40)))
    HAG.append((x, y, _r.uniform(0, 6.28), bool(_r.integers(0, 2)), _r.uniform(-.15, .15)))
def hagfish(b, t):
    m = np.zeros((H, W), np.uint8)
    for (x, y, ph, fl, a) in HAG:
        shp, ho = C.hagfish((t + TOFF) * SLOW + ph); ang = a + .06 * math.sin(2 * math.pi * t / 32 + ph)
        c_, s_ = math.cos(ang), math.sin(ang); R_ = np.array([[c_, s_], [-s_, c_]]); shp = [(np.array(p_) - .5) @ R_ + .5 for p_ in shp]; ho = [(np.array(p_) - .5) @ R_ + .5 for p_ in ho]
        C.draw(m, shp, ho, loop_x(t, x, 50, 1, ph) - 55, y, 1.0 * PXM, fl)
    K.layer(b, m, (.52, .45, .46), 2, .3)
def stage1(b, t):
    o = cross(t, 20, 150, W + 600, -900)                       # オンデンザメ（約4m）：奥を1回、とてもゆっくり横切る
    if o is not None: put(b, C.sleeper_shark, (t + TOFF) * SLOW, o, 420, 4.0 * PXM, (.18, .23, .29), True, 4)
    many(b, C.rattail, [((t + TOFF) * SLOW + k, loop_x(t, x, 40, 1, k), y, .7 * PXM, k % 2 == 0) for k, (x, y) in enumerate(((240, 560), (420, 470), (1650, 520), (1780, 610)))], (.34, .40, .46), 3)
    K.layer(b, BODY, (.075, .095, .125), 8, .45)
    hagfish(b, t)
    many(b, C.tanner_crab, [((t + TOFF) * SLOW + k, loop_x(t, x, 15, 1, k), FY + 12, .9 * PXM, k % 2 == 1) for k, x in enumerate((230, 390, 1640, 1770))], (.66, .44, .36), 3)
SN2 = on_floor(26, 31); SQ2 = on_top(BONE, 22, 32, 300, 1700, dy=4)
def stage2(b, t):
    K.layer(b, MAT2, (.22, .24, .25), 2, .1)
    K.layer(b, BONE, (.50, .50, .47), 5, .4); K.layer(b, TISSUE, (.30, .19, .20), 3, .25)
    put(b, C.isopod, (t + TOFF) * SLOW, loop_x(t, 1660, 30, 1), FY + 14, .4 * PXM, (.66, .64, .62), True, 2)               # ダイオウグソクムシ（約40cm）
    put(b, C.octopus, (t + TOFF) * SLOW, loop_x(t, 220, 30, 1, 1), FY + 12, .7 * PXM, (.74, .44, .48), False, 2)          # 深海のタコ（腕を入れて約70cm）
    many(b, C.snail, [((t + TOFF) * SLOW + ph, loop_x(t, x, 6, 1, ph), y, 14, fl) for (x, y, ph, fl) in SN2], (.66, .56, .44), 1)          # 巻貝（実寸の約3倍）
    many(b, C.squat_lobster, [((t + TOFF) * SLOW + ph, loop_x(t, x - 10, 5, 1, ph), y, 22, fl) for (x, y, ph, fl) in SQ2], (.86, .46, .38), 1)   # コシオリエビ（実寸の約3倍）
SQ3 = on_top(BONE, 30, 41, 250, 1750, dy=4); SN3 = on_floor(18, 42, 300, 1650); MU3 = on_top(BONE, 40, 43, 400, 1400, dy=10)
def stage3(b, t):
    K.layer(b, BONE, (.56, .56, .53), 5, .4); K.layer(b, MAT3, (.74, .74, .70), 1, .1)
    os_ = np.zeros((H, W), np.uint8); ys, xs = np.nonzero(BONE[:, ::1]); r = np.random.default_rng(5)
    for i in r.integers(0, len(ys), 220):                     # ホネクイハナムシ（1〜2cm、実寸の約3倍）：骨から生える赤い羽。ごくゆっくりゆれる
        a = .35 * math.sin(2 * math.pi * t / 24 + i); x, y = int(xs[i]), int(ys[i]); cv2.line(os_, (x, y), (int(x + 4 * math.sin(a)), int(y - 7 * math.cos(a))), 255, 2, cv2.LINE_AA)
    K.layer(b, os_ & ~BONE, (.62, .16, .18), 1, .1)
    many(b, C.mussel, [(0, x - 10, y, 22, fl) for (x, y, ph, fl) in MU3], (.44, .40, .50), 1)                                   # イガイ（実寸の約3倍）
    many(b, C.squat_lobster, [((t + TOFF) * SLOW + ph, loop_x(t, x - 10, 5, 1, ph), y, 22, fl) for (x, y, ph, fl) in SQ3], (.86, .46, .38), 1)
    many(b, C.snail, [((t + TOFF) * SLOW + ph, loop_x(t, x, 6, 1, ph), y, 14, fl) for (x, y, ph, fl) in SN3], (.68, .58, .46), 1)
AN4 = on_top(BONE4, 22, 51, 200, 1500, dy=6); SP4 = on_floor(9, 52, 120, 1850, dy=18); SQ4 = on_top(BONE4, 12, 53, 300, 1600, dy=4)
def stage4(b, t):
    K.layer(b, BONE4, (.40, .41, .40), 4, .35)
    many(b, C.glass_sponge, [(0, x - 25, y, 55 + (i % 3) * 10, fl) for i, (x, y, ph, fl) in enumerate(SP4)], (.64, .74, .72), 2)    # ガラス海綿（約50cm）
    many(b, C.anemone, [((t + TOFF) * SLOW + ph, x - 12, y, 26, fl) for (x, y, ph, fl) in AN4], (.88, .66, .58), 1)                     # イソギンチャク（実寸の約2倍）
    many(b, C.squat_lobster, [((t + TOFF) * SLOW + ph, loop_x(t, x - 10, 5, 1, ph), y, 22, fl) for (x, y, ph, fl) in SQ4], (.84, .44, .36), 1)
    put(b, C.rattail, (t + TOFF) * SLOW, loop_x(t, 1520, 60, 1), 520, .7 * PXM, (.34, .40, .46), True, 2)
STAGES = {1: stage1, 2: stage2, 3: stage3, 4: stage4}
def frame(st, fi):
    global TOFF
    t = (fi / FPS) % L
    if t < XF:
        TOFF = L; a = frame0(st, t); TOFF = 0.0; c = frame0(st, t); w = t / XF
        return (a.astype(np.float32) * (1 - w) + c.astype(np.float32) * w).astype(np.uint8)
    return frame0(st, t)
def frame0(st, t):
    b = BG.copy()
    b += np.roll(SNOWF, int(t * H / L), 0) * .6                  # マリンスノー：192秒で画面の高さを1回、ゆっくり降りる（約5.6px/秒）
    for k, bd in enumerate(FLOOR): bd.draw(b, 300 + k * 900, FCOL[k])
    STAGES[st](b, t)
    for k in (1, 2, 3): FLOOR[k].draw(b, 300 + k * 900, FCOL[k])      # 手前の泥をもう一度かぶせて、骨の下半分を埋める
    return (K.finish(b) * 255).astype(np.uint8)
def _f(a): return frame(*a)
def clip(st, out, dur=L):
    from multiprocessing import Pool
    n = int(dur * FPS); p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                              "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for im in pool.imap(_f, [(st, i) for i in range(n)], chunksize=8): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "preview":
        import time; rows = []
        for st in (1, 2, 3, 4):
            t0 = time.time(); ims = [cv2.resize(frame(st, int(s * FPS))[..., ::-1], (640, 360)) for s in (10, 70, 150)]
            rows.append(np.hstack(ims)); print(st, round((time.time() - t0) / 3, 2), "秒/コマ", flush=True)
        cv2.imwrite(f"{BD}/deep_all.jpg", np.vstack(rows))
    elif cmd == "clip": st = int(sys.argv[2]); clip(st, f"{BD}/deep_{st}.mp4"); print(f"{BD}/deep_{st}.mp4")
# ---- 段階1→2 のあいだ：体が少しずつ食べられて、骨が出てくる（持ち主「急に骨になっちゃってるから徐々に変化したい」「色々蠢いて」） ----
#   d：0（体がそのまま）→1（段階2のはじめ：骨と、下に残った肉）。上から、まだらに食べられ、下の肉が最後まで残る
_nz = cv2.GaussianBlur(np.random.default_rng(77).random((H // 8, W // 8)).astype(np.float32), (0, 0), 3); _nz = cv2.resize((_nz - _nz.min()) / (_nz.max() - _nz.min()), (W, H))
_bys = np.nonzero(BODY.any(1))[0]; _yn = np.clip((yy - _bys.min()) / (_bys.max() - _bys.min()), 0, 1)
EAT = (.3 * _nz + .7 * _yn)                                      # 小さいほど先に食べられる
def mixc(a, b, u): return tuple(np.array(a) * (1 - u) + np.array(b) * u)
SN12 = on_floor(26, 31); SQ12 = on_top(BONE, 22, 32, 300, 1700, dy=4)
def stage12(b, t, d):
    K.layer(b, MAT2, mixc((.12, .13, .15), (.22, .24, .25), d), 2, .1 * d)
    ub = min(1, max(0, (d - .15) * 1.6))                           # 骨：体の外にはみ出す部分（泥ぎわの肋骨など）は、肉が減ってから少しずつ見える
    if ub > 0: K.layer(b, BONE & ~BODY, mixc((.05, .08, .12), (.50, .50, .47), ub), 5, .4 * ub)
    K.layer(b, BONE & BODY, (.50, .50, .47), 5, .4)
    flesh = (BODY & ((EAT > d * 1.05) * 255).astype(np.uint8)) | (TISSUE if d > .6 else 0)
    K.layer(b, flesh, mixc((.075, .095, .125), (.30, .19, .20), min(1, max(0, (d - .25) * 1.6))), 6, .4)
    o = cross(t, 40, 150, W + 600, -900)
    if o is not None and d < .4: put(b, C.sleeper_shark, (t + TOFF) * SLOW, o, 420, 4.0 * PXM, (.18, .23, .29), True, 4)
    nh = int(round(len(HAG) * (1 - d) ** .7))                      # ヌタウナギは減り、カニ・巻貝・コシオリエビが増える
    if nh:
        m = np.zeros((H, W), np.uint8)
        for (x, y, ph, fl, a) in HAG[:nh]:
            shp, ho = C.hagfish((t + TOFF) * SLOW + ph); ang = a + .06 * math.sin(2 * math.pi * t / 32 + ph)
            c_, s_ = math.cos(ang), math.sin(ang); R_ = np.array([[c_, s_], [-s_, c_]]); shp = [(np.array(p_) - .5) @ R_ + .5 for p_ in shp]; ho = [(np.array(p_) - .5) @ R_ + .5 for p_ in ho]
            C.draw(m, shp, ho, loop_x(t, x, 50, 1, ph) - 55, y + 40 * d, 1.0 * PXM, fl)
        K.layer(b, m, (.52, .45, .46), 2, .3)
    many(b, C.tanner_crab, [((t + TOFF) * SLOW + k, loop_x(t, x, 15, 1, k), FY + 12, .9 * PXM, k % 2 == 1) for k, x in enumerate((230, 390, 1640, 1770)[:max(1, int(4 * (1 - d * .7)))])], (.66, .44, .36), 3)
    ns, nq = int(len(SN12) * d), int(len(SQ12) * max(0, d * 1.3 - .3))
    if ns: many(b, C.snail, [((t + TOFF) * SLOW + ph, loop_x(t, x, 6, 1, ph), y, 14, fl) for (x, y, ph, fl) in SN12[:ns]], (.66, .56, .44), 1)
    if nq: many(b, C.squat_lobster, [((t + TOFF) * SLOW + ph, loop_x(t, x - 10, 5, 1, ph), y, 22, fl) for (x, y, ph, fl) in SQ12[:nq]], (.86, .46, .38), 1)
    if d > .5: put(b, C.isopod, (t + TOFF) * SLOW, loop_x(t, 1660, 30, 1), FY + 14, .4 * PXM, mixc((.10, .11, .13), (.66, .64, .62), min(1, (d - .5) * 3)), True, 2)
def frame12(i, n):
    d = i / (n - 1); t = i / 15.0; b = BG.copy()
    b += np.roll(SNOWF, int(t * H / L), 0) * .6
    for k, bd in enumerate(FLOOR): bd.draw(b, 300 + k * 900, FCOL[k])
    stage12(b, t, d)
    for k in (1, 2, 3): FLOOR[k].draw(b, 300 + k * 900, FCOL[k])
    return (K.finish(b) * 255).astype(np.uint8)
def _f12(a): return frame12(*a)
def clip12(out, dur=600.0):                                       # ゆっくりなので15コマ/秒で描いて、1コマを2回ずつ
    from multiprocessing import Pool
    n = int(dur * 15); p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                              "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", out], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for im in pool.imap(_f12, [(i, n) for i in range(n)], chunksize=8): bb = im.tobytes(); p.stdin.write(bb); p.stdin.write(bb)
    p.stdin.close(); p.wait()
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "clip12": clip12(f"{BD}/deep_12.mp4"); print(f"{BD}/deep_12.mp4")
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "koma12":
    n = 9000; cv2.imwrite(f"{BD}/deep12_koma.jpg", np.vstack([np.hstack([cv2.resize(frame12(int(d * (n - 1)), n)[..., ::-1], (640, 360)) for d in r]) for r in ((0, .15, .3), (.45, .6, .75), (.85, .95, 1.0))]))
