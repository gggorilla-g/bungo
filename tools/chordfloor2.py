# chordfloor2.py — 原本カノン（落ちるボールの横一列）の床が回る（持ち主 12/22「一連のやつにしたら つまり原本カノンの床が回っとる感じ あと球光すぎ」）
#   きまり：
#     ・玉は原本そのまま。横一列の10個（左から18秒で 12回 … 21回）。場所は動かない
#     ・床（切り株）は列のまん中を軸に18秒で1周。着地した所に玉の色の点がのこる（玉ごとに 12個 … 21個 の等間隔。全部で165個）
#     ・線：同じ玉の着地点を順に結ぶ（正12角形 … 正21角形）＋となりの玉どうしで同じ回数めの着地点・最後から数えて同じ回数めの着地点を結ぶ
#     ・9秒（半周）で1つおきの玉が反対側の一列に着地し、18秒で全部が最初の一列に同時に着地して模様が閉じる
#   2版め（持ち主 12/23「それと穴とか模様組み合わせられないかな」）：
#     ・床は18秒で半周。玉は最初、自分の真下の穴から同時に飛び出す。半周した18秒後、同じ輪の反対側の玉が出た穴が真下に来て、10個が同時に入る
#     ・半周だと、どの玉も途中で穴の上には着地しない（1周だと偶数回の玉が9秒で相手の穴に落ちる）。同じ輪の2個の跡は半円ずつで重ならない
#   音は原本と同じ。キャプションは共通ルール。英語のあしらいつき
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K
import enaccent as EA
DX = 93.6
class F: R = [DX * (q + .5) for q in range(5)]

W, H, FPS = T.W, T.H, T.FPS
NB, CYC, INTRO, OUTRO = 10, 18.0, .9, 2.8
DUR = INTRO + CYC + OUTRO; NF = int(DUR * FPS)
PER = [CYC / (12 + i) for i in range(NB)]; HMAX = 520.0; G = 8 * HMAX / PER[0] ** 2; HT = [G * p * p / 8 for p in PER]
DX = 93.6 * .95; RB, RH, SINK = 16, 18.5, 18.0     # 玉の半径・穴の半径・穴に入った玉が沈む深さ
MATS3 = ("wood", "bamboo", "hollow"); CHL = CYC / 8
Z0 = 220 * .95; CXD, CY, KZ, KY = W / 2, 1130.0, .52, .854; RY = CY + Z0 * KZ                        # 台の中心（画面）。奥行きのつぶれ・高さの見え方（斜め上から見る）
RD, THK = 470.0, 64                                                      # 台の半径・厚み
QR = .5; OM = 2 * math.pi * QR / CYC
def theta(t): return OM * (t - INTRO)
def chord_at(t): return int(math.floor((t - INTRO + 1e-6) / CHL)) % 8 if t >= INTRO - 1e-6 else 0
def tones(ci): return K.canon_tones(ci, 52, 110)[:NB]
def col(i):                                                               # 原本と同じやわらかい色：桃 → 橙 → 黄
    u = i / (NB - 1); a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
def ypos(i, t):
    """台の上からの高さ（原本と同じ）。t=INTRO で全員が着地。その前は上から落ちてくる"""
    if t < INTRO: tau = PER[i] / 2 - (INTRO - t); return max(0.0, HT[i] - .5 * G * tau * tau) if tau >= 0 else HT[i]
    ph = (t - INTRO) % PER[i]; return .5 * G * ph * (PER[i] - ph)
def sink(e): return RB - SINK * (1 - math.exp(-e / .022)) + (4.0 * math.exp(-e / .07) * abs(math.sin(math.pi * e / .09)) if e < .36 else 0.0)
BXW = [(i - 4.5) * DX for i in range(NB)]; RR = [abs(x) for x in BXW]; SA = [0.0 if x > 0 else math.pi for x in BXW]
RDT = [float(np.clip(r_ * .034, 3.0, 10.5)) for r_ in RR]                 # 点の大きさ（内側の輪は小さい）
def dpos(i, k): return (RR[i], SA[i] - 2 * math.pi * QR * k / (12 + i), INTRO + k * PER[i])
DOTS = [(i, k, INTRO + k * PER[i], dpos(i, k)[1]) for i in range(NB) for k in range(1, 12 + i)]
def sink(e): return RB - SINK * (1 - math.exp(-e / .022)) + (4.0 * math.exp(-e / .07) * abs(math.sin(math.pi * e / .09)) if e < .36 else 0.0)
def _xy(p): return np.array([p[0] * math.cos(p[1]), p[0] * math.sin(p[1])])
SEGS = [(dpos(i, k), dpos(i, k + 1), INTRO + (k + 1) * PER[i], i) for i in range(NB) for k in range(12 + i)]          # 同じ玉の着地点を順に
for i in (i for i in range(NB - 1) if SA[i] == SA[i + 1]):                    # 列のまん中をまたぐ組は結ばない
    for k in range(0, 12 + i + 1): SEGS.append((dpos(i, k), dpos(i + 1, k), INTRO + k * max(PER[i], PER[i + 1]), i))                       # 同じ回数め
    for m in range(1, 12 + i + 1): SEGS.append((dpos(i, 12 + i - m), dpos(i + 1, 13 + i - m), INTRO + CYC - m * min(PER[i], PER[i + 1]), i + 1))   # 最後から同じ回数め
SEGS = [s_ for s_ in SEGS if s_[3] is not None and np.hypot(*(_xy(s_[0]) - _xy(s_[1]))) < 135 or s_[0][0] == s_[1][0]]
TE = np.array(sorted([d[2] for d in DOTS] + [INTRO + CYC] * NB)); NT = len(TE)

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
    f = ph * 8 + .25 * big; fine = (f - np.floor(f)) ** 3                                        # 細い年輪：外へ向かって濃くなり、急に明るくなる（木の年輪の形）
    base = np.array([.84, .64, .42], np.float32) * (1 - .20 * np.clip(1 - r / 230, 0, 1))[..., None]
    rgb = base * (1 + .030 * nz + .05 * big)[..., None] * (1 - .20 * fine)[..., None]
    for R_ in F.R: rgb *= (1 - .42 * np.exp(-((r - R_) / 2.6) ** 2))[..., None]                   # 太い年輪（玉の円）
    for _ in range(9):                                                                           # ひび
        a0, r0, r1 = rng.uniform(-3.14, 3.14), rng.uniform(0, 260), rng.uniform(300, RD - 26); d = np.abs(np.angle(np.exp(1j * (a_ - a0 - .03 * np.sin(r / 40))))) * r
        rgb *= (1 - .45 * np.exp(-(d / 1.3) ** 2) * ((r > r0) & (r < r1)) * np.clip((r - r0) / 80, 0, 1))[..., None]
    bark = 1 / (1 + np.exp(-(r - (RD - 13 + wob * 1.2)) / 1.0)); rgb = rgb * (1 - bark[..., None]) + np.array([.23, .145, .085], np.float32) * (1 + .22 * nz * .6)[..., None] * bark[..., None]
    dm = np.zeros((S, S), np.uint8)                                                              # 着地点のくぼみ（165個のうち穴の一列をのぞく155個）
    for (j, k, tk, ph_) in DOTS: cv2.circle(dm, (int((SC + RR[j] * math.cos(ph_)) * 16), int((SC + RR[j] * math.sin(ph_)) * 16)), int(RDT[j] * 16), 255, -1, cv2.LINE_AA, 4)
    for (a, b, _, _i) in SEGS: cv2.line(dm, (int((SC + a[0] * math.cos(a[1])) * 16), int((SC + a[0] * math.sin(a[1])) * 16)), (int((SC + b[0] * math.cos(b[1])) * 16), int((SC + b[0] * math.sin(b[1])) * 16)), 80, 2, cv2.LINE_AA, 4)
    dmf = dm.astype(np.float32) / 255; rgb = rgb * (1 - .34 * dmf[..., None]); rgb *= (1 - .25 * np.clip(cv2.GaussianBlur(dmf, (0, 0), 2.5) - dmf, 0, 1) * 3)[..., None]
    a = np.clip(RD - r + .5, 0, 1); return np.dstack([np.clip(rgb, 0, 1) * a[..., None], a]).astype(np.float32)
TOP = make_top()
# 上面にかける光（画面に固定。左上が少し明るい）
_yy, _xx = np.mgrid[0:SH_, 0:S].astype(np.float32)
TOPL = .50 * (1.04 - .16 * (_xx / S) - .10 * (_yy / SH_))[..., None].astype(np.float32)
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
SIDE_C = np.array([.22, .145, .09], np.float32)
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
def glowball(c, r, ss=4):
    """光る玉（バッハの譜面の動画と同じ）：やわらかい色の玉に白い芯"""
    n = (2 * r + 8) * ss; im = np.zeros((n, n, 4), np.float32); o = n // 2
    cv2.circle(im, (o, o), r * ss, tuple(min(1, v / 255 * .45 + .6) for v in c) + (1.0,), -1, cv2.LINE_AA)
    cv2.circle(im, (o - int(r * .2 * ss), o - int(r * .2 * ss)), int(r * .55 * ss), (1, 1, .97, 1.0), -1, cv2.LINE_AA)
    return cv2.resize(im, (n // ss, n // ss), interpolation=cv2.INTER_AREA)
SPR = [T.sprite(col(i), RB) for i in range(NB)]                             # 原本と同じ玉（光らせすぎない）; GLB = T.glow(40); GLD = T.glow(9); GLD = cv2.resize(GLD, (GLD.shape[1], int(GLD.shape[0] * .6)))
def halo(buf, x, y, c): T.add_glow(buf, GLS, x, y, c, .30)
GL0 = T.glow(38); GLF = cv2.resize(GL0, (GL0.shape[1], max(2, int(GL0.shape[0] * (KZ + .12))))); GLS = T.glow(20)   # 台の上の光はつぶれた形
LCOL = np.array([1.0, .93, .80], np.float32)
def shadow(buf, sx, sy, h):
    """玉の真下の影（台の上）。高いほど大きくうすい"""
    k = min(1.0, h / HMAX); rx = RB * (1.0 + .9 * k); ry = rx * KZ; al = .46 * (1 - .62 * k ** .7)
    x0, x1, y0, y1 = max(0, int(sx - rx * 2.2)), min(W, int(sx + rx * 2.2) + 1), int(sy - ry * 2.2), int(sy + ry * 2.2) + 1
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
    t = fi / FPS; buf = BG.copy(); th = theta(t); tc = t - INTRO; ein = tc - CYC; ci = chord_at(t)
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
    Y0, Y1 = 840, 1420
    lay = np.zeros((H, W, 3), np.uint8); lm = np.zeros((H, W), np.uint8)                          # 光る線
    for (a, b, tl, i) in SEGS:
        if t < tl: continue
        p0 = (int((CXD + a[0] * math.cos(a[1] + th)) * 16), int((CY + a[0] * KZ * math.sin(a[1] + th)) * 16)); p1 = (int((CXD + b[0] * math.cos(b[1] + th)) * 16), int((CY + b[0] * KZ * math.sin(b[1] + th)) * 16))
        cv2.line(lay, p0, p1, col(i), 2, cv2.LINE_AA, 4); cv2.line(lm, p0, p1, 255, 2, cv2.LINE_AA, 4)
    fl = math.exp(-ein / .35) if ein >= 0 else 0.0                                               # 模様が閉じた瞬間に全体が明るくなる
    l_ = (lm[Y0:Y1].astype(np.float32) / 255 * (.55 + .4 * fl))[..., None]; reg = buf[Y0:Y1]; reg[:] = reg * (1 - l_) + (lay[Y0:Y1].astype(np.float32) / 255 * .6 + .4) * l_
    lay[:] = 0; lm[:] = 0
    for (j, k, tk, ph_) in DOTS:
        if t < tk: continue
        x, y = CXD + RR[j] * math.cos(ph_ + th), CY + RR[j] * KZ * math.sin(ph_ + th); c_ = col(j)
        cv2.ellipse(lay, (int(x * 16), int(y * 16)), (int(RDT[j] * 16), int(RDT[j] * KZ * 16)), 0, 0, 360, c_, -1, cv2.LINE_AA, 4)
        cv2.ellipse(lm, (int(x * 16), int(y * 16)), (int(RDT[j] * 16), int(RDT[j] * KZ * 16)), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
        if t - tk < .5: T.add_glow(buf, GLF, x, y, c_, .6 * math.exp(-(t - tk) / .15))
    l_ = (lm[Y0:Y1].astype(np.float32) / 255 * .95)[..., None]; reg = buf[Y0:Y1]; reg[:] = reg * (1 - l_) + (lay[Y0:Y1].astype(np.float32) / 255 * .7 + .3) * l_
    HP = [(CXD + RR[j] * math.cos(th + SA[j]), CY + RR[j] * KZ * math.sin(th + SA[j])) for j in range(NB)]   # 穴（玉 j が出た穴）
    for (hx, hy) in HP: T.blit(buf, POCKET, hx, hy)
    if tc < 0 or ein >= 0:                                                                       # 穴の中（出る前は自分の穴、18秒後は反対側の玉が出た穴）
        for j in sorted(range(NB), key=lambda j: HP[j][1]):
            b_ = j if tc < 0 else NB - 1 - j; hx, hy = HP[j]; yc = sink(ein) if ein >= 0 else RB - SINK
            if 0 <= ein < .6: T.add_glow(buf, GLF, hx, hy, col(b_), .6 * math.exp(-ein / .16))
            ball_in_pocket(buf, SPR[b_], hx, hy - yc * KY, yc, hx, hy)
    else:
        ys = [ypos(j, t) - SINK * math.exp(-tc / .03) for j in range(NB)]; pts = []
        for j in range(NB):
            x = CXD + BXW[j]; shadow(buf, x, CY, max(0, ys[j])); pts.append([x * 16, (CY - (ys[j] + RB) * KY) * 16])
        lm = np.zeros((H, W), np.uint8); cv2.polylines(lm, [np.array(pts).round().astype(np.int32)], False, 255, 2, cv2.LINE_AA, 4)
        l_ = (lm[380:1200].astype(np.float32) / 255 * .72)[..., None]; reg = buf[380:1200]; reg[:] = reg * (1 - l_) + LCOL * l_
        for j in range(NB):
            x = CXD + BXW[j]
            if ys[j] < 0: ball_in_pocket(buf, SPR[j], x, CY - (ys[j] + RB) * KY, ys[j] + RB, x, CY)
            else: halo(buf, x, CY - (ys[j] + RB) * KY, col(j)); T.blit(buf, SPR[j], x, CY - (ys[j] + RB) * KY)
    nin = int(np.searchsorted(TE, t + 1e-6, "right"))
    def draw(d):
        INK = (246, 238, 226, 255)
        T.fit_text(d, (W / 2, 168), T.tr("穴から出た玉のはねた跡が模様になる", "Balls leave the holes and every bounce leaves a mark"), 64, 980, (255, 214, 128, 255))
        T.fit_text(d, (W / 2, 252), T.tr("カノン進行の18秒で全部また穴に入る？", "Will they all drop back in after 18 seconds?"), 62, 980, INK)
        d.text((W / 2, 344), T.tr(f"はねた跡 {nin} / {NT}", f"Filled {nin} / {NT}"), font=T.fnt(44), fill=(232, 224, 210, 255), anchor="mm")
        if INTRO <= t: d.text((W / 2, 1530), T.tr(f"いまの和音  {NAMES[ci]}", f"Now: {NAMES[ci]}"), font=T.fnt(38, False), fill=(214, 200, 180, 255), anchor="mm")
        tc = t - INTRO
        if tc >= CYC - .05:
            a = int(255 * min(1, (tc - CYC + .05) / .25)); T.fit_text(d, (W / 2, 1630), T.tr("18秒で10個が同時に反対側の穴に入った", "After 18 s all 10 drop into the opposite holes"), 52, 980, (255, 226, 150, a))
        T.fit_text(d, (W / 2, 1790), T.tr("床は18秒で半周する 玉は12回から21回はねる", "The stump turns once in 18 s. Balls bounce 12 to 21 times"), 36, 980, (200, 190, 176, 255), bold=False)
        if T.LANG == "ja":
            EA.draw(d, W, "PACHELBEL  CANON  IN  D", "WILL THEY ALL DROP BACK IN?", f"MARKS  {nin:03d}  /  {NT}  /  18 SEC", prog=nin / NT,
                    chord_pulse=math.exp(-((tc % CHL) if tc >= 0 else 9) / .35), jolt=(tc - CYC if tc >= CYC else None))
    out = T.to_frame(buf, draw, grain=fi); g = min(T.sstep(0, .3, t), 1 - T.sstep(DUR - .5, DUR, t))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

K.MATERIALS["glassdry"] = dict(K.MATERIALS["glass"], taumax=.32, L=1.1, tc=.07)
def audio(path):
    a = T.Audio(DUR, mat="wood", max_same=20, window=.012)
    for i in range(NB):
        v = .60 + .25 * (1 - i / NB); pan = .15 + .7 * i / (NB - 1)
        for k in range(1, 12 + i + 1):
            t = INTRO + k * PER[i]; m = tones(chord_at(t))[i]
            if k < 12 + i: a.note(t, m, vel=v, pan=pan, mat=MATS3[i % 3])
            else: a.note(t, m, vel=1.0, pan=pan, mat="glassdry"); a.note(t + .02, m - 12, vel=.95, pan=pan, mat="hollow")
    under = K.pad([(r, r + 12, f5 + 12) for (r, t3, f5) in K.CANON], CHL, DUR + .5, .035)
    under = np.concatenate([np.zeros(int(T.SR * INTRO), np.float32), under])[: int(T.SR * DUR)]
    return a.write(path, room=(.14, 1.1), under=under)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; BD = "build_chordfloor2"; os.makedirs(BD, exist_ok=True)
    print("長さ", round(DUR, 2), "点", NT)
    if cmd == "stills":
        at = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [1.0, 5.0, 9.0, 13.0, 17.7, 18.06, 19.5]
        print(T.stills(NF, make_frame, f"{BD}/s", at=tuple((INTRO + x) / DUR for x in at))); sys.exit()
    out = f"output/chordfloor2_{T.LANG}.mp4"; audio(f"{BD}/a.wav"); T.encode(NF, make_frame, f"{BD}/a.wav", out); print(out)
