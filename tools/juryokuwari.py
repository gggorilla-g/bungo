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
BALL = T.sprite((238, 232, 220), 80); GLO = T.glow(100); GLO2 = T.glow(190); GSP = T.glow(10)
def bg_img():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); b = np.zeros((H, W, 3), np.float32) + np.array([.105, .098, .092], np.float32)
    st = cv2.resize(np.random.default_rng(2).normal(0, 1, (1, W // 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); b *= (1 + .10 * st)[..., None]
    b *= (1 - .45 * np.clip(np.hypot((xx - W / 2) / (W * .75), (yy - H * .45) / (H * .75)) - .3, 0, 1) ** 1.5)[..., None]; return np.clip(b, 0, 1)
BG = bg_img()
WM = 760; RYM = WM * .105; THM = WM * .100                                   # 円盤の元絵の幅・だ円の半径・厚み
def _shade_u(u): return .42 + .58 * np.sqrt(np.clip(1 - u * u, 0, 1)) + .40 * np.exp(-((u + .46) / .10) ** 2) + .12 * np.exp(-((u - .62) / .07) ** 2)   # 円柱の側面：はしが暗く、左に細い映りこみ
_DM = {}
def disc_sprite(n):
    """番号 n の円盤の元絵（RGBA）。色ガラス：上の面はふちが明るく、奥に光の帯。側面は円柱の明暗と映りこみ。少し透ける"""
    if n in _DM: return _DM[n]
    c = hue_col(n); hh = int(2 * RYM + THM + 6); yy, xx = np.mgrid[0:hh, 0:WM].astype(np.float32); u = (xx - WM / 2) / (WM / 2 - 2)
    et = u * u + ((yy - RYM - 2) / RYM) ** 2; eb = u * u + ((yy - RYM - 2 - THM) / RYM) ** 2
    top = et <= 1; side = (~top) & ((eb <= 1) | ((yy > RYM + 2) & (yy < RYM + 2 + THM) & (np.abs(u) <= 1)))
    v = (yy - 2) / (2 * RYM)                                                    # 上の面の中での奥行き（0＝奥、1＝手前）
    tcol = c[None, None, :] * (.78 + .30 * (1 - v) + .30 * np.exp(-(((u + .35) / .30) ** 2 + ((v - .30) / .22) ** 2)))[..., None]
    rim = np.exp(-((1 - et) / .045) ** 2) * top; tcol = tcol + (.30 * rim)[..., None] + (.10 * np.exp(-((v - .16) / .05) ** 2) * (np.abs(u) < .7))[..., None]
    vs = np.clip((yy - RYM - 2) / (THM + RYM), 0, 1); scol = (c * .66)[None, None, :] * (_shade_u(u) * (1.08 - .40 * vs))[..., None]
    scol = scol + (.16 * np.exp(-((eb - 1) / .03) ** 2) * side)[..., None]                    # 下のふちの細い光
    rgb = np.where(top[..., None], tcol, scol); a = (top * .90 + side * .94).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), .8); _DM[n] = np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32)
    if len(_DM) > 40: _DM.pop(next(iter(_DM)))
    return _DM[n]
def disc(buf, y, n, al=1.0):
    """番号 n の円盤を、上の面の高さ y（だ円のまん中）に描く"""
    w = int(dwidth(n)); sp = disc_sprite(n); h = int(sp.shape[0] * w / WM); im = cv2.resize(sp, (w, h), interpolation=cv2.INTER_AREA)
    T.add_glow(buf, GLO2, CXS, y + h * .9, tuple(float(q) * 255 for q in hue_col(n, .5, .9)), .10)          # 下に落ちる色の光
    T.paste(buf, im, int(CXS - w / 2), int(y - RYM * w / WM - 2), al)
def make_frame(fi):
    fi = min(fi, NF); t = fi / FPS; y, v, n = YS[fi]; n = int(n); S = scale(n); buf = BG.copy(); vf = v / FPS                # vf＝1コマに何枚ぶん進むか
    rib = T.sstep(.18, .55, vf); nums = []
    if n < ND:
        if rib < 1:                                                               # 円盤を1枚ずつ
            k1 = min(ND, n + int((H - BY) / S) + 3)
            for i in range(k1, n, -1):                                            # 下の円盤から描く。番号 i は y＝i−1
                ys_ = BY + 80 + dwidth(i) * .105 + ((i - 1) - y) * S
                if ys_ < H + 80: disc(buf, ys_, i); nums.append((i, ys_))
        if rib > 0:                                                               # 速くなったら、色の帯
            w = dwidth(n); c = hue_col(n, .50, .62); x0, x1 = int(CXS - w / 2), int(CXS + w / 2); y0 = int(BY + 70)
            uu = np.linspace(-1, 1, x1 - x0, dtype=np.float32); yv_ = np.arange(H - y0, dtype=np.float32)
            band = 1 + .07 * np.sin(yv_ / 23.0 - t * 40)[:, None] + .05 * np.sin(yv_ / 61.0 - t * 23)[:, None]                 # 流れる円盤のなごり（横のうすいしま）
            col = (np.linspace(1.05, .50, H - y0, dtype=np.float32)[:, None] * _shade_u(uu)[None, :] * band)[..., None] * (c * .95)[None, None, :]
            col = np.clip(col, 0, 1); left = (ND - n) * S; hgt = min(H - y0, int(left)) if left < H else H - y0
            reg = buf[y0:y0 + hgt, x0:x1]; reg[:] = reg * (1 - rib * .94) + col[:hgt] * rib * .94
            ry = w * .105; cv2.ellipse(buf, (int(CXS * 16), int(y0 * 16)), (int(w / 2 * 16), int(ry * 16)), 0, 0, 360, tuple(float(q) * rib + .10 for q in np.minimum(1, c * 1.25 + .12)), -1, cv2.LINE_AA, 4)   # 帯のてっぺん（上の面）
            cv2.ellipse(buf, (int(CXS * 16), int(y0 * 16)), (int(w / 2 * 16), int(ry * 16)), 0, 0, 360, tuple(min(1.0, float(q) * 1.5 + .25) for q in c), 3, cv2.LINE_AA, 4)
    # かけら
    i0 = int(np.searchsorted(SHT, t - 1.1)); i1 = int(np.searchsorted(SHT, t, "right")); cam = v * S                             # カメラの速さ（px/秒）
    for (ts, u, sx, sy, sz, c, a0, om, di) in SH[max(i0, i1 - 900):i1]:
        e = t - ts; w = dwidth(di + 1); x = CXS + u * w + sx * (260 + .10 * cam) * e * 2.2; yv = -(cam * .9 * sy + 420 * sy); ysc = BY + 90 + yv * e + 700 * e * e
        if ysc < -40 or ysc > H + 40 or x < -40 or x > W + 40: continue
        al = 1 - e / 1.1; L = min(300.0, abs(yv) * .03)
        if L > 40: cv2.line(buf, (int(x), int(ysc)), (int(x - sx * L * .35), int(ysc + L)), tuple(float(q) * al * .9 for q in c), 3, cv2.LINE_AA)
        else:
            ang = a0 + om * e; pts = np.array([[math.cos(ang + q) * sz * (1 if j % 2 else .6), math.sin(ang + q) * sz] for j, q in enumerate((0, 1.7, 3.2, 4.6))]) + [x, ysc]
            P16 = (pts * 16).round().astype(np.int32); cv2.fillConvexPoly(buf, P16, tuple(float(q) * (.22 + .30 * al) for q in c), cv2.LINE_AA, 4); cv2.fillConvexPoly(buf, P16[:3], tuple(min(1.0, float(q) * (.45 + .45 * al) + .10 * al) for q in c), cv2.LINE_AA, 4)
            cv2.polylines(buf, [P16], True, tuple(min(1.0, float(q) * al + .35 * al) for q in c), 2, cv2.LINE_AA, 4)
            if (di + int(sz * 7)) % 5 == 0: T.add_glow(buf, GSP, float(pts[1][0]), float(pts[1][1]), (255, 250, 240), .55 * al * abs(math.sin(ang * 2)))   # ときどき光る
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
                w = dwidth(i); d.text((CXS, ys_ + w * .105 + w * .100 * .52), str(i), font=T.fnt(int(46 * S / 265)), fill=(255, 255, 255, int(215 * (1 - rib / .6))), anchor="mm")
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
