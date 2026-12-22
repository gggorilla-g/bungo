# chordturn5.py — 落ちるボールの原本のアレンジ：はねている10個の玉が、回る台の穴に自然に入っていく
#   持ち主 12/22（chordplace を見て）「違うこんなに作為的じゃなくて。その場であらゆるバウンドしてる感じで回転した台座に自然に入る感じ。原本カノンのアレンジに近い」
#   元ネタの型：Bounce Theory「100 Marbles. One Satisfying Melody.」208万回（玉が台の穴に入っていく）。うちの核＝カノン進行と「全部そろう」をのせる
#   3版め（持ち主「これを全部バウンドでやりたい」「回転コピーしたら」）：
#     ・原本の10個の列を台の中心のまわりに5方向へ回転コピー（50個）。内側ほど高くゆっくり、外側ほど低く速い。同じ輪の5個は同時に着地 → 音の数は原本と同じ
#     ・最初の一斉の着地で台が回りだす。穴は5回対称。着地の瞬間に穴が真下にあれば入り、なければはねる
#     ・玉は最初の50個だけ（持ち主「上から降ってくるのいらなくね」）。4つの輪（20個）は途中で入り、残り30個は18秒で同時に入る
#     ・台は切り株。年輪の円1本ごとに玉が5個つき、円ごと上下する（持ち主「年輪みたいな縁にして円ごとにカノンボールつけて」）。円が全部入ると、その年輪に色が残る
#   音：原本と同じ。台に着地するたびに、その時の和音の音を1つ（左ほど低い。木・竹・空洞の木）。穴に入った時は穴の底に当たる音（同じ音の1オクターブ下）
#   キャプションは共通ルール（読点・体言止め・助詞止め・倒置・擬人化なし）。英語のあしらいつき（enaccent）
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import enaccent as EA
import chordturn4_fill as F

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, INTRO, OUTRO = 10, 18.0, .9, 2.8
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 560.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
DX = 93.6 * .95; RB, RH, SINK = 14, 17.5, 18.0     # 玉の半径・穴の半径・穴に入った玉が沈む深さ
MATS3 = ("wood", "bamboo", "hollow"); CHL = CYC / 8
Z0 = 220 * .95; CXD, CY, KZ, KY = W / 2, 1090.0, .52, .854; RY = CY + Z0 * KZ                        # 台の中心（画面）。奥行きのつぶれ・高さの見え方（斜め上から見る）
RD, THK = 512.0, 64                                                      # 台の半径・厚み
M_, TR = F.M, .8; OM = 2 * math.pi * F.Q / F.M / CYC                       # 18秒で 11/5 周（8.2秒で1周）。最初の着地から TR 秒で一定の速さになる
def theta(t):
    x = t - INTRO
    if x <= 0: return OM * (TR / 2 - CYC)
    return OM * (x - CYC) if x >= TR else OM * (TR / 2 + x * x / (2 * TR) - CYC)
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): return K.canon_tones(ci, 52, 110)[:NB]
def col(i):                                                               # 原本と同じやわらかい色：桃 → 橙 → 黄
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def ypos(i, t):
    """台の上からの高さ（原本と同じ）。t=INTRO で全員が着地。その前は上から落ちてくる"""
    if t < INTRO: tau = PER[i] / 2 - (INTRO - t); return max(0.0, HT[i] - .5 * G * tau * tau) if tau >= 0 else HT[i]
    ph = (t - INTRO) % PER[i]; return .5 * G * ph * (PER[i] - ph)
_, MID, FIN = F.solve4()
ARM = [2 * math.pi * (m + .30) / M_ for m in range(M_)]                    # 5方向（どの2個も画面で縦に重なりにくい向き）
COLS = [(i, m, F.R[i] * math.cos(ARM[m]), F.R[i] * math.sin(ARM[m])) for i in range(NB) for m in range(M_)]
HOLES = []                                                                # (輪, 方向, 台の上のX, Z, 入る時刻)
ENTK = [set() for _ in range(NB)]
for (i, k, p) in MID + FIN:
    ENTK[i].add(k)
    for m in range(M_): c, s_ = math.cos(ARM[m]), math.sin(ARM[m]); HOLES.append((i, m, p[0] * c - p[1] * s_, p[0] * s_ + p[1] * c, INTRO + k * PER[i]))
KIN = [min(e) for e in ENTK]; NH = len(HOLES); HX = np.array([h[2] for h in HOLES]); HZ = np.array([h[3] for h in HOLES]); HB = [h[0] for h in HOLES]; HT_ = np.array([h[4] for h in HOLES]); TENT = np.sort(HT_ - 1e-6)
def hole_xz(q, t):
    th = theta(t); c, s = math.cos(th), math.sin(th); return HX[q] * c - HZ[q] * s, HX[q] * s + HZ[q] * c
for q in range(NH):                                                       # 確かめ：入る瞬間に穴が玉の真下にある
    x_, z_ = hole_xz(q, HT_[q]); c_ = COLS[HB[q] * M_ + HOLES[q][1]]; assert math.hypot(x_ - c_[2], z_ - c_[3]) < .5
for i in range(NB):                                                       # 確かめ：はねる着地では、どの穴も真下にない
    for k in range(KIN[i]):
        if True: assert min(math.hypot(hole_xz(q, INTRO + k * PER[i])[0] - COLS[i * M_][2], hole_xz(q, INTRO + k * PER[i])[1] - COLS[i * M_][3]) for q in range(NH)) > F.RH, (i, k)
def ball(i, t):
    """列 i のはねている玉：(台からの高さ, 着地からの秒, 上から来ている途中か)。最後に入ったあとは None"""
    if t < INTRO: return ypos(i, t), 9.0, False
    k = int((t - INTRO + 1e-6) / PER[i]); e = t - INTRO - k * PER[i]
    if k >= KIN[i]: return None                                            # もう入った
    return ypos(i, t), e, False
def sink(e): return RB - SINK * (1 - math.exp(-e / .022)) + (4.0 * math.exp(-e / .07) * abs(math.sin(math.pi * e / .09)) if e < .36 else 0.0)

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
    """切り株の上面（真上から。RGBA、不透明度をかけた色）。太い年輪10本は玉の円とちょうど同じ半径。あいだに細い年輪、ふちに樹皮、放射状の細いひび"""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); X, Y = xx - SC + .5, yy - SC + .5; r = np.hypot(X, Y); a_ = np.arctan2(Y, X)
    rng = np.random.default_rng(12); wob = sum(rng.uniform(.4, 1) / k * np.sin(k * a_ + rng.uniform(0, 6.28)) for k in range(2, 9)).astype(np.float32)   # 年輪のゆがみ（細い年輪だけ）
    nz = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.0) * 3.5
    big = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (64, 64)).astype(np.float32), (0, 0), 3) * 10, (S, S), interpolation=cv2.INTER_CUBIC)
    rr = r + wob * 3.2 * np.clip(r / 200, 0, 1)
    step = (F.R[1] - F.R[0]); ph = (rr - F.R[0]) / step                                          # 太い年輪1本ぶんを0〜1に
    f = ph * 4 + .25 * big; fine = (f - np.floor(f)) ** 3                                        # 細い年輪：外へ向かって濃くなり、急に明るくなる（木の年輪の形）
    base = np.array([.84, .64, .42], np.float32) * (1 - .20 * np.clip(1 - r / 230, 0, 1))[..., None]
    rgb = base * (1 + .030 * nz + .05 * big)[..., None] * (1 - .20 * fine)[..., None]
    for R_ in F.R: rgb *= (1 - .42 * np.exp(-((r - R_) / 2.6) ** 2))[..., None]                   # 太い年輪（玉の円）
    for _ in range(9):                                                                           # ひび
        a0, r0, r1 = rng.uniform(-3.14, 3.14), rng.uniform(0, 260), rng.uniform(300, RD - 26); d = np.abs(np.angle(np.exp(1j * (a_ - a0 - .03 * np.sin(r / 40))))) * r
        rgb *= (1 - .45 * np.exp(-(d / 1.3) ** 2) * ((r > r0) & (r < r1)) * np.clip((r - r0) / 80, 0, 1))[..., None]
    bark = 1 / (1 + np.exp(-(r - (RD - 13 + wob * 1.2)) / 1.0)); rgb = rgb * (1 - bark[..., None]) + np.array([.23, .145, .085], np.float32) * (1 + .22 * nz * .6)[..., None] * bark[..., None]
    a = np.clip(RD - r + .5, 0, 1); return np.dstack([np.clip(rgb, 0, 1) * a[..., None], a]).astype(np.float32)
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
SIDE_C = np.array([.36, .235, .14], np.float32)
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
    side = SIDE_C[None, None] * (SIDE_SH * (1 + .26 * SIDE_N[ni]))[None, :, None] * SIDE_V[..., None]
    reg[:] = reg * (1 - SIDE_M[..., None]) + side * SIDE_M[..., None]
    c, s_ = math.cos(th), math.sin(th)                                                           # 上面：回してからつぶす
    M = np.float32([[c, -s_, SC - c * SC + s_ * SC], [s_, c, SC - s_ * SC - c * SC]])
    top = cv2.resize(cv2.warpAffine(TOP, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), (S, SH_), interpolation=cv2.INTER_AREA)
    reg = buf[yt:yt + SH_, x0:x0 + S]; reg[:] = reg * (1 - top[..., 3:4]) + top[..., :3] * TOPL
    st = [ball(i, t) for i in range(NB)]
    for (i, m, X, Z) in COLS:                                                                    # 影と、着地した所の光
        if st[i] is None: continue
        y, e_, new = st[i]
        shadow(buf, CXD + X, CY + Z * KZ, min(y, HMAX * 1.6))
        if e_ < .6 and t >= INTRO: T.add_glow(buf, GLF, CXD + X, CY + Z * KZ, col(i), .30 * math.exp(-e_ / .14))
    for i in range(NB):                                                                          # 入った輪：その年輪に色が残る
        e_ = t - INTRO - KIN[i] * PER[i]
        if e_ < 0: continue
        lm = np.zeros((H, W), np.uint8); cv2.ellipse(lm, (int(CXD * 16), int(CY * 16)), (int(F.R[i] * 16), int(F.R[i] * KZ * 16)), 0, 0, 360, 255, 3, cv2.LINE_AA, 4)
        l_ = (lm[780:1420].astype(np.float32) / 255 * (.55 + .45 * math.exp(-e_ / .25)))[..., None]; reg = buf[780:1420]; reg[:] = reg * (1 - l_) + np.array(col(i), np.float32) / 255 * l_
    pos = [hole_xz(q, t) for q in range(NH)]; order = sorted(range(NH), key=lambda q: pos[q][1])
    for q in order: T.blit(buf, POCKET, CXD + pos[q][0], CY + pos[q][1] * KZ)
    tf = t - (INTRO + CYC)
    for q in order:                                                                              # 入った玉（奥から）
        e_ = t - HT_[q]
        if e_ < 0: continue
        hx, hz = pos[q]; px, py = CXD + hx, CY + hz * KZ; yc = sink(e_)
        if e_ < .5: T.add_glow(buf, GLF, px, py, col(HB[q]), .65 * math.exp(-e_ / .14))
        ball_in_pocket(buf, SPR[HB[q]], px, py - yc * KY, yc, px, py)
    # 円ごとに玉をつなぐ輪（輪の5個は同じ高さではねるので、輪ごと上下する）
    for i in reversed(range(NB)):
        if st[i] is None: continue
        cy = CY - (st[i][0] + RB) * KY; lm = np.zeros((H, W), np.uint8)
        cv2.ellipse(lm, (int(CXD * 16), int(cy * 16)), (int(F.R[i] * 16), int(F.R[i] * KZ * 16)), 0, 0, 360, 255, 2, cv2.LINE_AA, 4)
        ya, yb = int(cy - F.R[i] * KZ) - 4, int(cy + F.R[i] * KZ) + 5; l_ = (lm[ya:yb].astype(np.float32) / 255 * .62)[..., None]; c_ = np.array(col(i), np.float32) / 255 * .75 + .25
        reg = buf[ya:yb]; reg[:] = reg * (1 - l_) + c_ * l_
    for (i, m, X, Z) in sorted(COLS, key=lambda c: c[3]):
        if st[i] is not None: T.blit(buf, SPR[i], CXD + X, CY + Z * KZ - (st[i][0] + RB) * KY)
    nin = int(np.searchsorted(TENT, t, "right"))
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("50個の玉が回る切り株の上ではねる", "50 balls bounce on a spinning tree stump"), 62, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("カノン進行の18秒で全部入る？", "Will they all be in after 18 seconds?"), 62, 980, INK)
        d.text((W / 2, 344), T.tr(f"入った玉 {nin} / {NH}", f"In the holes {nin} / {NH}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        if INTRO <= t: d.text((W / 2, 1490), T.tr(f"いまの和音  {NAMES[ci]}", f"Now: {NAMES[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        tc = t - INTRO
        if tc >= CYC - .05:
            a = int(255 * min(1, (tc - CYC + .05) / .25)); T.fit_text(d, (W / 2, 1600), T.tr(f"18秒で{NH}個とも穴に入った", f"All {NH} in the holes after 18 s"), 54, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("着地の瞬間に穴が真下にあると入る", "A ball drops in if a hole is right below when it lands"), 36, 980, (200, 190, 176, 255), bold=False)
        if T.LANG == "ja":
            jl = (tc if 0 <= tc < .4 else (tc - CYC if tc >= CYC else None))
            EA.draw(d, W, "PACHELBEL  CANON  IN  D", "WILL THEY ALL DROP IN?", f"IN THE HOLES  {nin:02d}  /  {NH}  /  18 SEC", prog=nin / NH,
                    chord_pulse=math.exp(-((tc % CHL) if tc >= 0 else 9) / .35), jolt=jl)
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

K.MATERIALS["glassdry"] = dict(K.MATERIALS["glass"], taumax=.32, L=1.1, tc=.07)
def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=20, window=.012)
    for i in range(NB):
        v = .60 + .25 * (1 - i / NB); pan = .15 + .7 * i / (NB - 1)
        for k in range(KIN[i] + 1):
            t = INTRO + k * PER[i]; m = tones(chord_at(t))[i]
            if k in ENTK[i]: a.note(t, m, vel=min(1.0, v + .15), pan=pan, mat="glassdry"); a.note(t + .02, m - 12, vel=v * .7, pan=pan, mat="hollow")   # 穴に入った：澄んだ音＋穴の底の低い音
            else: a.note(t, m, vel=v * .85, pan=pan, mat=MATS3[i % 3])
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .035)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.05, .45), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordturn5"; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "穴", NH)
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [1.0, 5.0, 9.0, 13.0, 17.7, 18.06, 19.5]
        print(T.stills(NF, make_frame, f"{BD}/s", at=tuple((INTRO + x) / DUR for x in at))); sys.exit()
    out = f"output/chordturn5_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
