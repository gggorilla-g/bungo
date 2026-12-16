# juryokuwari.py — ガラスの円盤1,000枚。割るたびに、重力が1つ増える（backlog の AW。元の動画にそろえる）
#   元：a78Rt7DYUjc「1,000 glass discs. Every smash adds gravity.」（Simbient、12/16 に 21.7万回／3日、登録860人、19秒）。12/16 にコマを全部見た。
#   元の見せ方：暗い灰色の地。上に見出し「Every smash adds gravity」（gravity だけオレンジ）。番号つきの色ガラスの円盤が縦に並ぶ（色は金 → 緑 → 青 → むらさき → 桃 → 赤とめぐる）。
#              数字の書かれた白い玉が落ちて、円盤を1枚ずつ割る。玉の数字＝割った枚数。割るたびに重力が1つぶん増えるので、どんどん速くなる
#              （1秒ごとの数字：1・3・5・8・11・17・24・35・50・72・103・148・211・302・432・618・883・1000）。カメラは玉を追い、少しずつ寄る。
#              速くなると円盤は1本の色の帯に見え、かけらは上へ流れる線になる。1,000枚めのあと「gravity ×1,001」。音は、上がっていく音が最後の1枚で切れる。
#   ここで決めた所：重力の増え方（割った枚数＋1 に比例）と、円盤の間かく・最初の速さ。かけらの飛び方
#   音：円盤を割った瞬間（速くなったら 0.1 秒ごとにまとめて1打）。高さは割った枚数とともに上がる（和音はカノン進行）。材質は MAT
#   python3 tools/juryokuwari.py [info|stills|all]     LANG_OUT=en で英語
import math, os, sys, colorsys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS = T.W, T.H, T.FPS
MAT = os.environ.get("MAT", "hollow")
ND = 1000; K = float(os.environ.get("K", ".135")); V0 = 2.0; Y0 = -1.0      # 円盤の数、重力の増え方（枚/秒² を1枚ぶんごとに）、最初の速さ（枚/秒）、玉の出発（1枚めの上）
BY = 800.0; CXS = W / 2                                                       # 玉の画面の高さ、まん中
def simulate():
    dt = 1 / (FPS * 20); y, v, t = Y0, V0, 0.0; ys = []; hits = []; n = 0; k = 0; tend = None
    while True:
        if k % 20 == 0: ys.append((y, v, n))
        v += (n + 1) * K * dt; y += v * dt; t += dt; k += 1
        while n < ND and y >= n: n += 1; hits.append(t)                        # 円盤 n+1 は y＝n にある
        if n == ND and tend is None: tend = t
        if tend is not None and t > tend + 1.7: break
    return np.array(ys), np.array(hits), tend
YS, HITS, TEND = simulate(); NF = len(YS) - 1; DUR = NF / FPS

def hue_col(n, s=.62, v=.72):
    ph = 11 * math.log(1 + n / 11.0) / 11.0                                    # 色のめぐり：はじめは11枚で一周、だんだんゆっくり
    r, g, b = colorsys.hsv_to_rgb((.125 + ph * .93) % 1.0, s, v); return np.array([r, g, b], np.float32)
def scale(n): return 265 + 90 * T.sstep(0, 1, math.log(1 + n) / math.log(1 + ND))   # 1枚ぶんの画面の長さ（少しずつ寄る）
def dwidth(n): return 556 * scale(n) / 265
rng = np.random.default_rng(6)
# かけら：割れた瞬間に、円盤の色の小さな四角形が左右と上へ飛ぶ（画面の座標で動かす）
SH = []
for i, t in enumerate(HITS):
    rate = 1.0 / max(1e-3, (HITS[min(i + 1, ND - 1)] - HITS[max(i - 1, 0)]) / 2 + 1e-4) if ND > 1 else 1
    kk = 26 if rate < 8 else (10 if rate < 40 else (4 if rate < 150 else 2))
    c = hue_col(i + 1, .45, .95)
    for _ in range(kk):
        SH.append((t, rng.uniform(-.5, .5), rng.uniform(-1, 1), rng.uniform(.4, 1.0), rng.uniform(14, 40), c, rng.uniform(0, 6.28), rng.uniform(-6, 6), i))
SHT = np.array([s[0] for s in SH])
BALL = T.sprite((238, 232, 220), 80); GLO = T.glow(100); GLO2 = T.glow(190)
def bg_img():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); b = np.zeros((H, W, 3), np.float32) + np.array([.105, .098, .092], np.float32)
    st = cv2.resize(np.random.default_rng(2).normal(0, 1, (1, W // 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); b *= (1 + .10 * st)[..., None]
    b *= (1 - .45 * np.clip(np.hypot((xx - W / 2) / (W * .75), (yy - H * .45) / (H * .75)) - .3, 0, 1) ** 1.5)[..., None]; return np.clip(b, 0, 1)
BG = bg_img()
def disc(buf, y, n, al=1.0):
    """番号 n の円盤を、上の面の高さ y に描く"""
    w = dwidth(n); ry = w * .105; th = scale(n) * .21; c = hue_col(n); p = lambda x, yy: (int(round(x * 16)), int(round(yy * 16)))
    def ell(yy, col, thick=-1): cv2.ellipse(buf, p(CXS, yy), (int(w / 2 * 16), int(ry * 16)), 0, 0, 360, tuple(float(q) for q in col), thick, cv2.LINE_AA, 4)
    side = c * .62; ell(y + th, side); cv2.rectangle(buf, (int(CXS - w / 2), int(y)), (int(CXS + w / 2), int(y + th)), tuple(float(q) for q in side), -1)
    ell(y + th, c * .45, 2); ell(y, c * .95 + .06); ell(y, np.minimum(1, c * 1.15 + .18), 3)
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS; y, v, n = YS[fi]; n = int(n); S = scale(n); buf = BG.copy(); vf = v / FPS                # vf＝1コマに何枚ぶん進むか
    rib = T.sstep(.18, .55, vf); nums = []
    if n < ND:
        if rib < 1:                                                               # 円盤を1枚ずつ
            k1 = min(ND, n + int((H - BY) / S) + 3)
            for i in range(k1, n, -1):                                            # 下の円盤から描く。番号 i は y＝i−1
                ys_ = BY + 80 + ((i - 1) - y) * S
                if ys_ < H + 80: disc(buf, ys_, i); nums.append((i, ys_))
        if rib > 0:                                                               # 速くなったら、色の帯
            w = dwidth(n); c = hue_col(n, .50, .62); x0, x1 = int(CXS - w / 2), int(CXS + w / 2); y0 = int(BY + 70)
            col = np.linspace(1.0, .55, H - y0, dtype=np.float32)[:, None, None] * c[None, None, :]
            st = cv2.resize(np.random.default_rng(fi // 2).normal(0, 1, (1, 60)).astype(np.float32), (x1 - x0, 1), interpolation=cv2.INTER_LINEAR)[0]
            col = col * (1 + .12 * st[None, :, None]); left = (ND - n) * S; hgt = min(H - y0, int(left)) if left < H else H - y0
            reg = buf[y0:y0 + hgt, x0:x1]; reg[:] = reg * (1 - rib) + col[:hgt] * rib
    # かけら
    i0 = int(np.searchsorted(SHT, t - 1.1)); i1 = int(np.searchsorted(SHT, t, "right")); cam = v * S                             # カメラの速さ（px/秒）
    for (ts, u, sx, sy, sz, c, a0, om, di) in SH[max(i0, i1 - 900):i1]:
        e = t - ts; w = dwidth(di + 1); x = CXS + u * w + sx * (260 + .10 * cam) * e * 2.2; yv = -(cam * .9 * sy + 420 * sy); ysc = BY + 90 + yv * e + 700 * e * e
        if ysc < -40 or ysc > H + 40 or x < -40 or x > W + 40: continue
        al = 1 - e / 1.1; L = min(300.0, abs(yv) * .03)
        if L > 40: cv2.line(buf, (int(x), int(ysc)), (int(x - sx * L * .35), int(ysc + L)), tuple(float(q) * al * .9 for q in c), 3, cv2.LINE_AA)
        else:
            ang = a0 + om * e; pts = np.array([[math.cos(ang + q) * sz * (1 if j % 2 else .6), math.sin(ang + q) * sz] for j, q in enumerate((0, 1.7, 3.2, 4.6))]) + [x, ysc]
            P16 = (pts * 16).round().astype(np.int32); cv2.fillConvexPoly(buf, P16, tuple(float(q) * (.30 + .45 * al) for q in c), cv2.LINE_AA, 4); cv2.polylines(buf, [P16], True, tuple(min(1.0, float(q) * al + .15 * al) for q in c), 2, cv2.LINE_AA, 4)
    # 玉（速いほど光る。上に光の尾）
    g = min(1.0, .25 + .5 * vf)
    for q in range(1, 8): T.add_glow(buf, GLO, CXS, BY - q * 62 * min(1, vf * 2 + .2), (255, 240, 215), g * .40 * (1 - q / 8))
    T.add_glow(buf, GLO2, CXS, BY, (255, 236, 205), g * .55); T.blit(buf, BALL, CXS, BY)
    done = n >= ND
    def draw(d):
        a = T.tr("割るたびに、", "Every smash adds "); b = T.tr("重力", "gravity"); c2 = T.tr("が1つ増える", ""); f = T.fnt(62); wa, wb, wc = d.textlength(a, font=f), d.textlength(b, font=f), d.textlength(c2, font=f); x = (W - wa - wb - wc) / 2
        d.text((x, 300), a, font=f, fill=(240, 238, 232, 255), anchor="lm"); d.text((x + wa, 300), b, font=f, fill=(244, 150, 70, 255), anchor="lm"); d.text((x + wa + wb, 300), c2, font=f, fill=(240, 238, 232, 255), anchor="lm")
        if done:
            al = int(255 * min(1, (t - TEND) / .3)); s1 = T.tr("重力 ", "gravity "); s2 = "×1,001"; f2 = T.fnt(64); w1, w2 = d.textlength(s1, font=f2), d.textlength(s2, font=f2); x = (W - w1 - w2) / 2
            d.text((x, 410), s1, font=f2, fill=(240, 238, 232, al), anchor="lm"); d.text((x + w1, 410), s2, font=f2, fill=(244, 150, 70, al), anchor="lm")
        if rib < .6:
            for i, ys_ in nums:
                w = dwidth(i); d.text((CXS, ys_ + w * .105 * .9 + S * .21 * .5), str(i), font=T.fnt(int(46 * S / 265)), fill=(255, 255, 255, int(215 * (1 - rib / .6))), anchor="mm")
        s = f"{n:,}" if n < 1000 else "1000"; d.text((CXS, BY - 2), str(n), font=T.fnt(72 if n < 100 else 60 if n < 1000 else 50), fill=(40, 36, 32, 255), anchor="mm")
    return T.to_frame(buf, draw, grain=fi)

def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=91, mat=MAT, chord_len=2.4, max_same=2); last = -1.0; STEP = float(os.environ.get("STEP", ".1"))
    for i, t in enumerate(HITS):
        if t - last < STEP and i < ND - 1: continue
        u = .05 + .93 * math.log(1 + i) / math.log(ND); A.hit(float(t), u, vel=.5 + .35 * u); last = t          # 高さは、割った枚数とともに上がる。最後の1枚で切れる
    return A.write(path, target_rms=.18)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_juryoku", exist_ok=True)
    if cmd == "info":
        print("長さ", round(DUR, 2), "/ 1,000枚め", round(TEND, 2), "/ 1秒ごとの数字", [int(YS[min(NF, s * FPS)][2]) for s in range(1, int(DUR) + 1)]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.3, 2, 5, 9, 12, 14, 16, TEND - .3, TEND + .8]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_juryoku/s_{T.LANG}_{x:05.2f}.jpg", quality=90)
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/juryoku1_{T.LANG}.mp4"; wav = f"build_juryoku/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
