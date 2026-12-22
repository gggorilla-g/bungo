# chordturn.py — 落ちるボールの原本のアレンジ：はねている10個の玉が、回る台の穴に自然に入っていく
#   持ち主 12/22（chordplace を見て）「違うこんなに作為的じゃなくて。その場であらゆるバウンドしてる感じで回転した台座に自然に入る感じ。原本カノンのアレンジに近い」
#   元ネタの型：Bounce Theory「100 Marbles. One Satisfying Melody.」208万回（玉が台の穴に入っていく）。うちの核＝カノン進行と「全部そろう」をのせる
#   きまり（動きは全部ここから出る。入る時刻は決めていない）：
#     ・玉は原本と同じ。10個がその場ではねる。18秒の間に左から 12回 13回 … 21回。同じ重力なので高さは周期の2乗に比例。最初と18秒後は全部同時に着地
#     ・台は一定の速さで回る（4.8秒で1周）。穴は10個で一列。穴の列は1周に1回だけ玉の列の真下に来る（半周のときは穴が玉と玉の間を通る）
#     ・着地の瞬間に玉の真下（玉の底の点）が穴の中にあれば、玉は穴に入る。そうでなければ台の上ではねる
#     ・台の中心に近い穴ほどゆっくり動くので、入りやすい。18秒後は全部の玉が同時に着地し、穴の列がちょうど真下に来るので、残りが全部入る
#     ・台は玉の列の中心から4分の1こま左にずれている → どの玉も自分だけの輪の上にある（入った玉がほかの玉の下を通らない）
#   音：原本と同じ。台に着地するたびに、その時の和音の音を1つ（左ほど低い。木・竹・空洞の木）。穴に入った時は穴の底に当たる音（同じ音の1オクターブ下）
#   キャプションは共通ルール（読点・体言止め・助詞止め・倒置・擬人化なし）。英語のあしらいつき（enaccent）
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import enaccent as EA

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, INTRO, OUTRO = 10, 18.0, .9, 2.8
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 560.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
XL, XR = 72, 1008; DX = (XR - XL) / NB; RB, RH, SINK = 21, 27.0, 19.0     # 玉の半径・穴の半径・穴に入った玉が沈む深さ
MATS3 = ("wood", "bamboo", "hollow"); CHL = CYC / 8
CXD, CY, KZ, KY = W / 2 - DX / 4, 1090.0, .52, .854                        # 台の中心（画面）。奥行きのつぶれ・高さの見え方（斜め上から見る）
RD, THK = 482.0, 34                                                      # 台の半径・厚み
ROT = float(os.environ.get("ROT", "3.75")); OM = 2 * math.pi * ROT / CYC   # 18秒で 3.75 周（4.8秒で1周）。最初の着地のとき穴の列は玉の列と直角
U = [(i - 4.5) * DX + DX / 4 for i in range(NB)]                         # 台の中心から見た玉の位置（＝18秒後の穴の位置）。符号つき
def theta(t): return OM * (t - INTRO - CYC)                               # 台の向き。18秒後に 0（穴の列が玉の列の真下）
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): return K.canon_tones(ci, 52, 110)[:NB]
def col(i):                                                               # 原本と同じやわらかい色：桃 → 橙 → 黄
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def ypos(i, t):
    """台の上からの高さ（原本と同じ）。t=INTRO で全員が着地。その前は上から落ちてくる"""
    if t < INTRO: tau = PER[i] / 2 - (INTRO - t); return max(0.0, HT[i] - .5 * G * tau * tau) if tau >= 0 else HT[i]
    ph = (t - INTRO) % PER[i]; return .5 * G * ph * (PER[i] - ph)
def hole_d(i, t): return 2 * abs(U[i]) * abs(math.sin(theta(t) / 2))      # 時刻 t の、玉 i の真下から自分の輪の穴の中心までの距離
# ---- 入る時刻：着地のたびに「真下が穴の中か」を見るだけ ----
ENT = []                                                                  # (入った時刻, 何回目の着地か, 穴の中心からのずれ)
for i in range(NB):
    for k in range(12 + i + 1):
        t = INTRO + k * PER[i]
        if hole_d(i, t) < RH: ENT.append((t, k, hole_d(i, t))); break
assert len(ENT) == NB, "18秒後に全部入るはず"
TENT = np.array(sorted(e[0] for e in ENT))
def hole_xz(i, t):
    th = theta(t); return U[i] * math.cos(th), U[i] * math.sin(th)
def rider(i, t):
    """穴に入ったあとの玉の位置（X, 中心の高さ, Z）。入った瞬間のずれは、穴のふちに沿ってすべって中心へ寄る。穴と一緒に回る"""
    te = ENT[i][0]; e = t - te; th = theta(t); the = theta(te)
    wx, wz = U[i] * (1 - math.cos(the)), -U[i] * math.sin(the)                                  # 入った瞬間の（玉 − 穴）
    ox, oz = wx * math.cos(the) + wz * math.sin(the), -wx * math.sin(the) + wz * math.cos(the)  # 台の上の座標に直す
    s = 1 - T.sstep(0, .16, e); ox *= s; oz *= s
    X = (U[i] + ox) * math.cos(th) - oz * math.sin(th); Z = (U[i] + ox) * math.sin(th) + oz * math.cos(th)
    yc = RB - SINK * (1 - math.exp(-e / .022)) + (5.0 * math.exp(-e / .07) * abs(math.sin(math.pi * e / .09)) if e < .36 else 0.0)   # 底まで落ちて小さく1〜2回はずむ
    return X, yc, Z

# ---------- 絵 ----------
DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32)
    panel = T.wood_stack(W, 160, 12, seed=77, gap=3, tones=DARK)       # 暗い木の壁（原本と同じ）
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .55 * np.clip(np.hypot((xx - W / 2) / W, (yy - 1000) / H) * 1.6 - .2, 0, 1) ** 1.5)[..., None]
    b *= .50; b += (np.exp(-((yy - 900) / 700) ** 2) * .04)[..., None] * np.array([1, .8, .6], np.float32)
    # 台の下の影（台が置いてある感じ）
    sh = np.exp(-(((xx - CXD) / (RD * 1.04)) ** 2 + ((yy - (CY + THK + 26)) / (RD * KZ * 1.04)) ** 2) ** 3) * .72
    b *= (1 - cv2.GaussianBlur(sh, (0, 0), 22))[..., None]
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
S = int(2 * RD) + 4; SC = S / 2; SH_ = int(round(S * KZ))                 # 台の上面の絵（真上から見た絵）の大きさ・つぶした後の高さ
def make_top():
    """台の上面（真上から見た絵。RGBA）。細い板を9枚並べた丸い台。ふちは少し暗い"""
    TOPW = (np.array([.80, .62, .42], np.float32), np.array([.66, .47, .30], np.float32))
    n = 9; unit = S // n + 1; st = T.wood_stack(S, unit, n, seed=31, gap=2, tones=TOPW)[:S]      # 9枚：穴の列はまん中の板の上（板の合わせ目にかからない）
    rgb = st[..., :3] * st[..., 3:4] + np.array([.24, .15, .09], np.float32) * (1 - st[..., 3:4])
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); r = np.hypot(xx - SC + .5, yy - SC + .5)
    rgb *= (1 - .30 * np.clip((r - (RD - 16)) / 16, 0, 1) ** 1.5)[..., None]                    # ふちの面取り
    rgb *= (.90 + .06 * np.cos(r / RD * math.pi * .5))[..., None]
    a = np.clip(RD - r + .5, 0, 1)
    return np.dstack([cv2.GaussianBlur(rgb, (0, 0), .7) * a[..., None], a]).astype(np.float32)   # 色は先に不透明度をかけておく
TOP = make_top()
# 上面にかける光（画面に固定。左上が少し明るい）
_yy, _xx = np.mgrid[0:SH_, 0:S].astype(np.float32)
TOPL = (1.04 - .16 * (_xx / S) - .10 * (_yy / SH_))[..., None].astype(np.float32)
# 台の横の面（手前の半分だけ見える）：場所は動かないので先に作る。木目のすじは台と一緒に回る
_x = np.arange(S, dtype=np.float32) - SC + .5; _in = np.abs(_x) < RD
_yt = np.where(_in, KZ * np.sqrt(np.clip(RD * RD - _x * _x, 0, None)), 0)                        # 上面の手前のふち（台の中心からの画面の高さ）
SIDE_A = np.where(_in, np.arccos(np.clip(_x / RD, -1, 1)), 0).astype(np.float32)                # その列が見ている台の横の面の向き（0＝右 … π＝左）
_nl = np.clip(np.cos(SIDE_A - math.radians(125)), 0, 1)                                         # 光は左の手前から
SIDE_SH = (.36 + .64 * _nl ** 1.3).astype(np.float32)
SIDE_N = np.random.default_rng(5).normal(0, 1, 720).astype(np.float32); SIDE_N = cv2.GaussianBlur(SIDE_N[None], (0, 0), 1.2)[0]
SIDE_H = int(RD * KZ) + THK + 4
_ys = np.arange(SIDE_H, dtype=np.float32)[:, None]
SIDE_M = (np.clip(_ys - _yt[None] + 1.0, 0, 1) * np.clip(_yt[None] + THK - _ys + .5, 0, 1) * _in[None]).astype(np.float32)   # 横の面のある所
SIDE_V = (1.0 - .45 * np.clip((_ys - _yt[None]) / THK, 0, 1)).astype(np.float32)                 # 下ほど暗い
SIDE_C = np.array([.50, .34, .20], np.float32)
def make_pocket(ss=4):
    """穴（斜め上から見た絵。RGBA）。奥の壁が見え、下へ行くほど暗い。手前のふちに細い光"""
    rx, ry = RH * ss, RH * KZ * ss; w, h = int(2 * rx + 10 * ss), int(2 * ry + 10 * ss); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (xx - (w - 1) / 2) / rx; Y = (yy - (h - 1) / 2) / ry; d = np.sqrt(X * X + Y * Y); a = np.clip((1 - d) * min(rx, ry) + .5, 0, 1)
    v = np.clip((Y + 1) / 2, 0, 1)
    wall = np.array([.30, .19, .11], np.float32)[None, None] * (1 - v[..., None]) ** 1.4 + np.array([.035, .022, .014], np.float32)   # 奥の壁（上が明るい）
    wall *= (.80 + .20 * np.clip(-X, -1, 1))[..., None]                                          # 左の壁は少し暗い（光は左上から＝右の壁に当たる）
    rim = np.clip(1 - np.abs(d - 1.0) * min(rx, ry) / (1.3 * ss), 0, 1) * np.clip(Y * 1.6, 0, 1)   # 手前のふちの光
    aa = np.clip(a + rim * .55, 0, 1); rgb = (wall * a[..., None] + np.array([.92, .74, .50], np.float32) * (rim * .55)[..., None]) / np.maximum(aa, 1e-4)[..., None]
    k = (w // ss, h // ss); pm = cv2.resize(np.dstack([rgb * aa[..., None], aa]), k, interpolation=cv2.INTER_AREA)
    return np.dstack([pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), pm[..., 3]]).astype(np.float32)
POCKET = make_pocket()
SPR = [T.sprite(col(i), RB) for i in range(NB)]
GL0 = T.glow(46); GLF = cv2.resize(GL0, (GL0.shape[1], max(2, int(GL0.shape[0] * (KZ + .12))))); GLS = T.glow(20)   # 台の上の光はつぶれた形
LCOL = np.array([1.0, .93, .80], np.float32)
def shadow(buf, sx, sy, h):
    """玉の真下の影（台の上）。高いほど大きくうすい"""
    k = min(1.0, h / HMAX); rx = RB * (1.0 + .9 * k); ry = rx * KZ; al = .46 * (1 - .62 * k ** .7)
    x0, x1, y0, y1 = int(sx - rx * 2.2), int(sx + rx * 2.2) + 1, int(sy - ry * 2.2), int(sy + ry * 2.2) + 1
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); m = np.exp(-(((xx - sx) / rx) ** 2 + ((yy - sy) / ry) ** 2) * 1.5) * al
    buf[y0:y1, x0:x1] *= (1 - m)[..., None]
def ball_in_pocket(buf, sp, sx, syc, yc, px, py):
    """穴に入っていく玉・入っている玉。台の面より下は、穴の口を通して見える所だけ描く"""
    h, w = sp.shape[:2]; x0, y0 = int(math.floor(sx - w / 2)), int(math.floor(syc - h / 2)); yy, xx = np.mgrid[y0:y0 + h + 1, x0:x0 + w + 1].astype(np.float32)
    dx, dy = xx - sx, yy - syc; q = np.sqrt(np.clip(RB * RB - dx * dx - dy * dy, 0, None))        # その画素に見えている玉の表面の点が、台の面より上か
    above = np.clip(yc - dy * KY + q * KZ + .5, 0, 1)
    inop = np.clip((1 - np.sqrt(((xx - px) / (RH - .5)) ** 2 + ((yy - py) / (RH * KZ - .5)) ** 2)) * RH * KZ + .5, 0, 1)
    m = np.maximum(above, inop)
    fx, fy = sx - w / 2 - x0, syc - h / 2 - y0
    pm = cv2.warpAffine(np.dstack([sp[..., :3] * sp[..., 3:4], sp[..., 3:4]]), np.float32([[1, 0, fx], [0, 1, fy]]), (w + 1, h + 1), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    pm = pm * m[..., None]; reg = buf[y0:y0 + h + 1, x0:x0 + w + 1]; reg[:] = reg * (1 - pm[..., 3:4]) + pm[..., :3]
NAMES = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]

def make_frame(fi):
    t = fi / FPS; buf = BG.copy(); th = theta(t); ci = chord_at(t)
    # ---- 台 ----
    x0 = int(round(CXD - SC)); yt = int(round(CY - SC * KZ))
    reg = buf[yt + int(SC * KZ):yt + int(SC * KZ) + SIDE_H, x0:x0 + S]                            # 横の面
    ni = ((SIDE_A - th) / (2 * math.pi) * 720).astype(np.int64) % 720
    side = SIDE_C[None, None] * (SIDE_SH * (1 + .10 * SIDE_N[ni]))[None, :, None] * SIDE_V[..., None]
    reg[:] = reg * (1 - SIDE_M[..., None]) + side * SIDE_M[..., None]
    c, s_ = math.cos(th), math.sin(th)                                                           # 上面：回してからつぶす
    M = np.float32([[c, -s_, SC - c * SC + s_ * SC], [s_, c, SC - s_ * SC - c * SC]])
    top = cv2.resize(cv2.warpAffine(TOP, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), (S, SH_), interpolation=cv2.INTER_AREA)
    reg = buf[yt:yt + SH_, x0:x0 + S]; reg[:] = reg * (1 - top[..., 3:4]) + top[..., :3] * TOPL
    # ---- 玉の状態 ----
    st = []                                                                                      # (入ったか, X, 中心の高さ, Z, 着地または入ってからの秒)
    for i in range(NB):
        te = ENT[i][0]
        if t >= te: X, yc, Z = rider(i, t); st.append((True, X, yc, Z, t - te))
        else:
            e_ = (t - INTRO) % PER[i] if t >= INTRO else 9.0
            st.append((False, U[i], ypos(i, t) + RB, 0.0, e_))
    for i in range(NB):                                                                          # 影と、着地した所のやわらかい光
        ent, X, yc, Z, e_ = st[i]
        if not ent:
            shadow(buf, CXD + X, CY, yc - RB)
            if e_ < .6: T.add_glow(buf, GLF, CXD + X, CY, col(i), .50 * math.exp(-e_ / .16))
    for i in range(NB):                                                                          # 穴
        hx, hz = hole_xz(i, t); T.blit(buf, POCKET, CXD + hx, CY + hz * KZ)
        if st[i][0] and st[i][4] < .5: T.add_glow(buf, GLF, CXD + hx, CY + hz * KZ, col(i), .75 * math.exp(-st[i][4] / .14))
    # ---- 奥のものから順に描く ----
    def draw_rider(i):
        ent, X, yc, Z, e_ = st[i]; hx, hz = hole_xz(i, t)
        ball_in_pocket(buf, SPR[i], CXD + X, CY + Z * KZ - yc * KY, yc, CXD + hx, CY + hz * KZ)
    for i in sorted((i for i in range(NB) if st[i][0] and st[i][3] < 0), key=lambda i: st[i][3]): draw_rider(i)
    # となりの玉どうしをつなぐ細い線（両方がはねている間だけ。片方が穴に入ると消える）
    ya = int(CY - (HMAX + RB) * KY - 30); lm = np.zeros((int(CY) + 20 - ya, W), np.float32)
    for i in range(NB - 1):
        a_ = 1.0
        for j in (i, i + 1):
            if st[j][0]: a_ = min(a_, max(0.0, 1 - st[j][4] / .14))
        if a_ <= 0: continue
        p = []
        for j in (i, i + 1):
            yj = (RB if st[j][0] else st[j][2]); p.append((int((CXD + U[j]) * 16), int((CY - yj * KY - ya) * 16)))
        tmp = np.zeros(lm.shape, np.uint8); cv2.line(tmp, p[0], p[1], 255, 2, cv2.LINE_AA, 4); lm = np.maximum(lm, tmp.astype(np.float32) / 255 * a_)
    if lm.max() > 0:
        lg = cv2.GaussianBlur(lm, (0, 0), 6); reg = buf[ya:int(CY) + 20]
        reg[:] = 1 - (1 - reg) * (1 - (lg * .26)[..., None] * LCOL); reg[:] = reg * (1 - (lm * .80)[..., None]) + LCOL * (lm * .80)[..., None]
    for i in range(NB):                                                                          # はねている玉
        ent, X, yc, Z, e_ = st[i]
        if not ent: T.blit(buf, SPR[i], CXD + X, CY - yc * KY)
    for i in sorted((i for i in range(NB) if st[i][0] and st[i][3] >= 0), key=lambda i: st[i][3]): draw_rider(i)
    nin = int(np.searchsorted(TENT, t, "right"))
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("回る台の穴に10個の玉が入っていく", "10 bouncing balls drop into a spinning table"), 62, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("カノン進行の18秒で全部入る？", "Will they all be in after 18 seconds?"), 62, 980, INK)
        d.text((W / 2, 344), T.tr(f"入った玉 {nin} / {NB}", f"In the holes {nin} / {NB}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        if INTRO <= t: d.text((W / 2, 1462), T.tr(f"いまの和音  {NAMES[ci]}", f"Now: {NAMES[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        tc = t - INTRO
        if tc >= CYC - .05:
            a = int(255 * min(1, (tc - CYC + .05) / .25)); T.fit_text(d, (W / 2, 1600), T.tr("18秒で10個とも穴に入った", "All 10 in the holes after 18 s"), 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("着地の瞬間に穴が真下にあると入る", "A ball drops in if a hole is right below when it lands"), 36, 980, (200, 190, 176, 255), bold=False)
        if T.LANG == "ja":
            jl = (tc if 0 <= tc < .4 else (tc - CYC if tc >= CYC else None))
            EA.draw(d, W, "PACHELBEL  CANON  IN  D", "WILL THEY ALL DROP IN?", f"10 BALLS  /  IN THE HOLES  {nin:02d}  /  18 SEC", prog=nin / NB,
                    chord_pulse=math.exp(-((tc % CHL) if tc >= 0 else 9) / .35), jolt=jl)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=6, window=.012)
    for i in range(NB):
        te, ke, _ = ENT[i]; v = .62 + .25 * (1 - i / NB); pan = .15 + .7 * i / (NB - 1)
        for k in range(ke + 1):
            t = INTRO + k * PER[i]; m = tones(chord_at(t))[i]
            if k < ke: a.note(t, m, vel=v, pan=pan, mat=MATS3[i % 3])                              # 台の上ではねる音（原本と同じ）
            else: a.note(t + .02, m - 12, vel=min(1.0, v + .2), pan=pan, mat="hollow")            # 穴の底に当たる音：同じ音の1オクターブ下
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .035)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordturn"; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "入る時刻（着地からの秒・ずれ）", [(round(e[0] - INTRO, 2), round(e[2])) for e in ENT])
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [.5, 3.3, 3.62, 6.0, 8.5, 13.3, 17.9, 18.06, 19.5]
        print(T.stills(NF, make_frame, f"{BD}/s", at=tuple((INTRO + x) / DUR for x in at))); sys.exit()
    out = f"output/chordturn_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
