# senkiri.py — 糸は2047本。当たるたびに、切る力が2倍。何回めで切りきれる？（backlog の AS）
#   参考にした文脈（探す係 12/11 のメモ）：-nbK6gjfaS0「Each breakthrough doubles the cutting power」（3.10万回／3日、登録65人、22秒）。
#           箱の下半分に 2,047本の線の層。跳ねる刃が層を切るたび、切る力が 1 → 2 → … → 1,024 と2倍に。切れた線は束になってめくれる。最後は ALL CLEAR。
#           まねたのは「2,047本の層・当たるたびに2倍・切れた線がめくれて束になる・進みぐあいの数字」まで。刃は玉に、線は木の柱に張った糸にした
#   決まり（1つ）：玉が層に当たるたび、その時の「切る力」の本数だけ、上から糸を切って進み、はね返る。そのあと切る力は2倍。
#           1+2+4+…+1024 = 2047 なので、11回めで、残りの半分（1,024本）を一気に切って底に着く
#   拍：玉は速さが一定で、箱の中をまっすぐ跳ねる（横と縦は別々の往復）。糸が減るほど層の上の面が下がるので、層に当たる間かくは自然にのびる
#   結末：11回めの当たりで、玉が層の残り半分を切りながら底まで進む（切れる糸を下から上へ和音で鳴らす）。
#         そのあと横のふたが開き、玉は壁の穴から出ていく。切れた糸は下から順に張り直され、次の玉が左の穴から入ってくる＝頭のコマ（中身でループ）
#   音：玉が壁・天井・底に当たった瞬間、糸を切った瞬間（切る糸が多い時は、切り進むあいだ和音を下から上へ）、張り直した糸が柱にかかった瞬間だけ。材質は MAT
#   python3 tools/senkiri.py [info|stills|all]     LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "bamboo")
NSTR = 2047; NB = 11                                                          # 糸の本数、当たりの回数（切る力 1..1024）
XL, XR = 150.0, 930.0; YC = 520.0; YL0, YL1 = 940.0, 1600.0; R = 16.0        # 箱の内のり（左右・天井）、糸の層の上と底、玉の半径
PITCH = (YL1 - YL0) / NSTR; CX = (XL + XR) / 2
DL = float(os.environ.get("DL", "34"))                                       # 糸がのびる深さ：玉は糸を DL だけ押しこんでから切る（切れなかった糸は玉を押し返す）
YH = float(os.environ.get("YH", "640"))                                       # 壁の穴の高さ（玉はここから入り、ここから出る）
VY = float(os.environ.get("VY", "262"))                                       # 縦の速さ（px/秒）
WI = XR - XL - 2 * R
POW = [2 ** k for k in range(NB)]; CUM = [0] + list(np.cumsum(POW))           # 当たりごとの切る本数、それまでに切った本数
SY = [YL0 + CUM[k] * PITCH for k in range(NB + 1)]                            # 当たり k の前の層の上の面（最後は底）

def vertical():
    """縦の動き：[(t0, y0, 向き)] の区切りと、出来事 [(t, 種類, k)]。種類：'cut' 層に当たった（k 回め）／'ceil' 天井／'floor' 底"""
    t, y, d = 0.0, YH, 1; segs = [(0.0, YH, 1)]; ev = []; k = 0
    while k < NB:
        if d > 0:
            yb = SY[k] - R; t += (yb - y) / VY; ev.append((t, "cut", k)); y = yb
            yb2 = SY[k + 1] - R + (DL if k + 1 < NB else 0); t += (yb2 - y) / VY; y = yb2; k += 1   # 切りながら進み、残りの糸を DL だけ押しこんで、はね返る
            if k == NB: ev.append((t, "floor", NB))
            d = -1; segs.append((t, y, d))
        else:
            t += (y - (YC + R)) / VY; y = YC + R; ev.append((t, "ceil", k)); d = 1; segs.append((t, y, d))
    tc = t; texit = tc + (y - YH) / VY                                        # 底からのぼって、穴の高さに来る時刻
    return segs, ev, tc, texit
SEGS, EV, TCLR, TEXIT = vertical()
NWALL = int(os.environ.get("NWALL", "0"))                                    # 穴から出るまでの横の片道の数（0＝自動で、横の速さが 800 前後になる数）
if NWALL == 0: NWALL = min(range(8, 80), key=lambda n: abs(n * WI / TEXIT - 1150))
VX = NWALL * WI / TEXIT; EXIT_SIDE = 1 if NWALL % 2 else 0                  # 1＝右の穴から出る、0＝左
TIN, TREF = .35, 2.5                                                          # 出てから張り直しが始まるまで、張り直しにかける秒
DUR = TEXIT + TIN + TREF + .55; NF = int(round(DUR * FPS)); DUR = NF / FPS    # 最後に、次の玉が左の穴から入ってくる（頭のコマ）
TENTER = DUR                                                                  # 次の玉が穴をぬける時刻（＝頭のコマ）

def ball_x(t):
    if t > TEXIT:                                                             # 穴から出たあと（見えない）と、次の玉
        if t >= DUR - 1.0: return XL + R - VX * (DUR - t)
        return (XR + R + VX * (t - TEXIT)) if EXIT_SIDE else (XL - R - VX * (t - TEXIT)) + 2 * R
    s = (VX * t) % (2 * WI); return XL + R + (s if s <= WI else 2 * WI - s)
def ball_y(t):
    if t > TEXIT:
        if t >= DUR - 1.0: return YH - VY * (DUR - t)
        return YH - VY * (t - TEXIT)
    i = max(0, int(np.searchsorted([s[0] for s in SEGS], t, "right")) - 1); t0, y0, d = SEGS[i]; return y0 + d * VY * (t - t0)
def ball(t): return ball_x(t), ball_y(t)
def visible(t): return t <= TEXIT + .2 or t >= DUR - .2
WALLS = []
for n in range(1, NWALL): WALLS.append((n * WI / VX, n % 2))               # 壁に当たる時刻（n 奇数＝右）。NWALL 回めは穴をぬける
TEV = np.array([e[0] for e in EV])

# ---------- 糸 ----------
YS = YL0 + (np.arange(NSTR) + .5) * PITCH                                    # 糸の高さ（上から）
BAT = np.zeros(NSTR, int); TCUT = np.zeros(NSTR); XCUT = np.zeros(NSTR)
for k in range(NB):
    tk = next(e[0] for e in EV if e[1] == "cut" and e[2] == k)
    for i in range(CUM[k], CUM[k + 1]):
        BAT[i] = k; TCUT[i] = tk + min(max(0.0, YS[i] + DL - SY[k]), YL1 - SY[k]) / VY; XCUT[i] = ball_x(TCUT[i])   # 糸は DL のびてから切れる（底の近くは底で）
TBK = [next(e[0] for e in EV if e[1] == "cut" and e[2] == k) for k in range(NB)]
REL = []                                                                      # 玉が層の上の面からはなれた時刻と x（そのあと糸がふるえる）
for k in range(NB - 1):
    tb = next(sg[0] for sg in SEGS if sg[2] < 0 and sg[0] > TBK[k]); tr_ = tb + DL / VY; REL.append((tr_, ball_x(tr_)))
TEND = [float(TCUT[CUM[k + 1] - 1]) + 1e-4 for k in range(NB)]                 # 当たり k の切り進みがおわった時刻
TR0 = TEXIT + TIN                                                             # 張り直し：下の糸から順に。糸 i が柱にかかる時刻
TBACK = np.zeros(NSTR)                                                        # 下の束から1束ずつ、同じ間かくで。束の中は下の糸から
for k in range(NB):
    a = TR0 + (NB - 1 - k) * TREF / NB; n = CUM[k + 1] - CUM[k]; TBACK[CUM[k]:CUM[k + 1]] = a + TREF / NB * .8 * (1 - (np.arange(n) + 1) / n)
TBACK_B = [float(TBACK[CUM[k]:CUM[k + 1]].max()) for k in range(NB)]          # その束がすべて張り直される時刻（音）
SETTLE = 1.2                                                                  # 切れた糸が止まるまでの秒

STOPS = [(244, 222, 170), (240, 170, 104), (224, 112, 108), (176, 108, 190), (104, 116, 206), (96, 168, 214)]
def pal(k):
    x = k / (NB - 1) * (len(STOPS) - 1); i = min(len(STOPS) - 2, int(x)); f = x - i; return tuple(int(round(STOPS[i][c] * (1 - f) + STOPS[i + 1][c] * f)) for c in range(3))
NP = 22; SS = np.linspace(0, 1, NP)
def curl(e):
    """切れてからの進み 0..1 を、ばねのように行きすぎてもどる値に"""
    return 1 - np.exp(-e * 4.2) * np.cos(e * 17.0)                            # 行きすぎて、2〜3回ゆれてから止まる（ゴムのような糸）
def curves(idx, tau, back=None):
    """糸 idx（配列）の、切れてから tau 秒の形。左右の半分ずつの点列 [(n,NP,2)] を返す。back：張り直しの進み 0..1（1＝まっすぐ）
       切れた糸は柱の方へはね返り、柱の近くで下へ曲がって垂れる（カーテンを左右に寄せた形）。底につく長さを越えない"""
    e = curl(np.clip(tau / .55, 0, None))
    if back is not None: e = e * (1 - back)
    out = []; y = YS[idx]
    for side, L in ((0, XCUT[idx] - XL), (1, XR - XCUT[idx])):
        L = np.maximum(L, 4.0); r = 10 + .15 * L + (idx % 5) * 3.0
        room = r * np.pi / 2 + np.maximum(0, YL1 - 8 - y - r); lf = np.minimum(L * .80, room)
        ll = (L + (lf - L) * np.clip(e, 0, 1.1))[:, None]; s_ = SS[None, :] * ll                # 進むにつれ、長さは柱の方へちぢむ
        th = np.minimum(np.pi / 2, s_ / r[:, None]) * e[:, None]                                  # 柱の近くで下へ曲がる
        th += (.5 * np.clip((s_ - ll + 26) / 26, 0, 1)) * e[:, None] * ((idx % 3) - 1)[:, None]   # 先が少しはねる
        tq = np.clip(tau, 0, None)[:, None] if back is None else np.full((len(idx), 1), 9.0)
        th += .55 * np.sin(SS[None, :] * 9.0 - tq * 38.0) * np.exp(-tq / .30) * SS[None, :]      # 切れた瞬間、糸を波が走る
        ds = ll / (NP - 1); dx = np.cos(th) * ds; dy = np.sin(th) * ds
        x = np.cumsum(dx, 1) - dx[:, :1]; yy = np.cumsum(dy, 1) - dy[:, :1]
        if side == 1: x = -x
        ax = XR if side else XL; out.append(np.stack([ax + x, np.minimum(y[:, None] + yy, YL1 - 3)], -1))
    return out

# ---------- 音 ----------
def notes():
    out = []
    for t, kind, k in EV:
        if kind == "ceil": out.append((t, .86, .46))
        elif kind == "floor": out.append((t, .02, .86))
        else:
            t = float(TCUT[CUM[k]]); v = .48 + .40 * k / (NB - 1); out.append((t, .70 - .62 * k / (NB - 1), v))   # 鳴るのは、最初の糸が切れた瞬間
            span = TCUT[CUM[k + 1] - 1] - t                                     # 切り進むあいだ：和音を下から上へ（4音に1つ）
            if span > .3:
                m = int(span / .19); out += [(t + span * q / m, .10 + .85 * q / m, .50) for q in range(1, m)]
    for t, side in WALLS:
        if np.abs(TEV - t).min() < .08: continue
        out.append((t, .55 + .35 * (1 - (ball_y(t) - YC) / (YL1 - YC)), .34))
    for k in range(NB - 1, -1, -1): out.append((TBACK_B[k], .20 + .70 * (NB - 1 - k) / (NB - 1), .26))   # 張り直した束が柱にかかる
    return sorted(out)
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    return A.write(path, target_rms=.20)                                      # 音がまばらなので、ふつうより少し大きく（-18 LUFS を下回らないように）

# ---------- 絵 ----------
POSTW = 24; HOLE = 30                                                         # 柱の太さ、穴の半分の高さ
def layer_img():
    """張った糸の層（RGB と、糸ごとの行の範囲）。8倍の細かさで糸を1本ずつ描いて縮める"""
    rng = np.random.default_rng(5); hh = int(YL1 - YL0); w = int(XR - XL); S = 8; big = np.zeros((hh * S, w // 2), np.float32)
    for i in range(NSTR):
        y = (i + .5) * PITCH * S + rng.uniform(-.5, .5); a = .80 + .20 * rng.random(); big[max(0, int(y - .8)):int(y + .8) + 1] = a
    sm = cv2.resize(big, (w // 2, hh), interpolation=cv2.INTER_AREA); sm = cv2.resize(sm, (w, hh), interpolation=cv2.INTER_LINEAR)
    tw = cv2.resize(rng.normal(0, 1, (hh // 3 + 2, w // 40 + 2)).astype(np.float32), (w, hh), interpolation=cv2.INTER_CUBIC)   # 張りのむら
    yy = np.linspace(0, 1, hh)[:, None]; xx = np.linspace(0, 1, w)[None, :]
    lum = (.30 + .55 * sm + .05 * tw) * (1.08 - .30 * yy) * (1.04 - .08 * xx)
    base = np.array([.80, .74, .66], np.float32)
    return np.clip(lum[..., None] * base[None, None, :], 0, 1).astype(np.float32)
LAYER = layer_img()
def build_static():
    bg = T.background(center=(CX, 1000)); im = Image.fromarray((bg * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([XL, YC, XR, YL1], fill=(150, 170, 255, 7))
    T.fit_text(d, (W / 2, 150), T.tr("糸は2047本。当たるたび、切る力が2倍", "2,047 strings. Every hit doubles the cut."), 44, 860, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 222), T.tr("何回めで、切りきれる？", "Which hit cuts the last one?"), 56, 860, (255, 226, 122, 255))
    buf = np.asarray(im.convert("RGB"), np.float32) / 255
    dark = (np.array([.50, .38, .27], np.float32), np.array([.38, .28, .20], np.float32)); ph = int(YL1 - YC) + 52
    for q, x in enumerate((XL - POSTW, XR)):                                                         # 左右の木の柱（糸を張る）
        post = np.ascontiguousarray(np.rot90(T.wood_stack(ph, POSTW, 1, seed=50 + q, gap=0, tones=dark), 1 if q == 0 else 3)); T.paste(buf, post, int(x), int(YC - 26))
    top = T.wood_stack(int(XR - XL) + 2 * POSTW, 26, 1, seed=53, gap=0, tones=dark); T.paste(buf, top, int(XL - POSTW), int(YC - 26))   # 天井の板
    base = T.wood_stack(int(XR - XL) + 2 * POSTW, 26, 1, seed=54, gap=0, tones=dark); T.paste(buf, base, int(XL - POSTW), int(YL1))     # 底の板
    for x0, x1 in ((XL - POSTW, XL), (XR, XR + POSTW)): buf[int(YH - HOLE):int(YH + HOLE), int(x0):int(x1)] = np.array([.03, .03, .05])   # 壁の穴
    return buf
BG = build_static()
TUBE = [np.ascontiguousarray(np.rot90(T.wood_stack(2 * HOLE + 16, 70, 1, seed=60 + q, gap=0, tones=(np.array([.56, .43, .30], np.float32), np.array([.42, .31, .22], np.float32))), 1)) for q in range(2)]
GATE = T.wood_stack(POSTW - 4, 2 * HOLE, 1, seed=62, gap=0)
def gates(t):
    """穴のふたの開き 0（閉）..1（開）：左、右"""
    if t >= DUR - .05 or t < .1: gl = 1.0
    elif t < TCLR: gl = 1 - T.sstep(.25, .55, t)
    else: gl = T.sstep(TCLR + .1, TCLR + .45, t)
    if t < TCLR: gr = 0.0
    elif t < TEXIT + .4: gr = T.sstep(TCLR + .1, TCLR + .45, t)
    else: gr = 1 - T.sstep(TEXIT + .5, TEXIT + .85, t)
    return gl, gr
BALLC = (255, 236, 196); SPR = T.sprite(BALLC, R); GL_M, GL_B, GL_H = T.glow(16), T.glow(46), T.glow(34)
TR_Y0, TR_Y1 = int(YC) - 10, int(YL1) + 4
def bcol(t):
    k = int(np.searchsorted(TBK, t, "right")); return pal(min(NB - 1, max(0, k)))
def trail_segs(fi):
    t0, t1 = (fi - 1) / FPS, fi / FPS
    if not (visible(t0) and visible(t1)) or (t0 < TEXIT < t1) or t1 > TEXIT: return []
    ts = sorted(set([t0 + (t1 - t0) * q / 4 for q in range(5)] + [float(x) for x in TEV if t0 < x < t1])); out = []
    for a, b in zip(ts, ts[1:]):
        xa, ya = ball(a); xb, yb = ball(b); out.append((xa, ya, xb, yb, bcol(b), math.hypot(xb - xa, yb - ya) / max(1e-6, b - a)))
    return out
class TrailState:
    def __init__(self): self.fi = None; self.tr = T.Trail(TR_Y0, TR_Y1, half=1.0, gain=2.0)
    def at(self, fi):
        if self.fi is None or fi != self.fi + 1:
            self.tr.clear()
            for f in range(fi - 360, fi): self.tr.step(trail_segs((f - 1) % NF + 1))
        self.tr.step(trail_segs((fi - 1) % NF + 1)); self.fi = fi; return self.tr
TS = TrailState()
_cache = {}
FX0, FX1, FY0, FY1 = int(XL) - 2, int(XR) + 2, int(YL0) - 30, int(YL1) + 2   # 切れた糸を描く範囲
FH, FW = FY1 - FY0, FX1 - FX0
def settled_upto(j):
    """束 0..j-1 が止まった形の絵（RGB 0..1、箱の高さぶん）"""
    if j not in _cache:
        img = np.zeros((FH, FW, 3), np.float32)
        for k in range(j):
            idx = np.arange(CUM[k], CUM[k + 1]); draw_curves(img, idx, np.full(len(idx), 9.0), k)
        _cache[j] = img
    return _cache[j]
def draw_curves(img, idx, tau, k, back=None):
    """糸を、重なるほど明るく描く（1本ずつは細く見える）"""
    if len(idx) == 0: return
    acc = np.zeros((FH, FW), np.float32); m = np.zeros((FH, FW), np.uint8)
    for pts in curves(idx, tau, back):
        P = ((pts - np.array([FX0, FY0], np.float32)) * 16).round().astype(np.int32)
        for a in range(0, len(P), 48):
            m[:] = 0; cv2.polylines(m, list(P[a:a + 48]), False, 255, 1, cv2.LINE_AA, 4); acc += m * (1 / 255)
    c = np.array(pal(k), np.float32) / 255; img += (1 - np.exp(-acc * .55))[..., None] * c[None, None, :] * .70

LX = np.arange(int(XL), int(XR), dtype=np.float32) + .5
def vee(xc):
    """糸を1点で押したときの形（柱で0、押した所で1。玉の幅だけ平ら）"""
    a, b = xc - R * .7, xc + R * .7
    return np.clip(np.minimum((LX - XL) / max(1.0, a - XL), (XR - LX) / max(1.0, XR - b)), 0, 1).astype(np.float32)
def draw_layer(buf, top, t):
    """張っている糸の層。玉が押しこんでいる間は、上の糸が玉の下で V の字にのびる。はなれたあとは、ふるえて止まる"""
    y0 = max(int(YC), int(math.floor(top)) - 24); y1 = int(YL1); hh = y1 - y0; w = len(LX)
    src = np.zeros((hh, w, 4), np.float32); a0 = int(math.floor(top))
    if a0 - int(YL0) < LAYER.shape[0]:
        src[a0 - y0:, :, :3] = LAYER[a0 - int(YL0):a0 - int(YL0) + (y1 - a0)]; src[a0 - y0:, :, 3] = 1; src[a0 - y0, :, 3] = 1 - (top - a0)
    yy = np.arange(y0, y1, dtype=np.float32)[:, None] + .5; mapy = np.repeat(yy, w, 1); bx, by = ball(t); yb = by + R
    if t < TR0 and t <= TEXIT and yb > top + .3:                                     # 押しこんでいる
        g = np.minimum(vee(bx), .985)[None, :]; ys = (yy - yb * g) / (1 - g); mapy = np.where(yy < yb, ys, yy)
    elif t < TR0:
        rel = [r for r in REL if r[0] <= t]
        if rel and t - rel[-1][0] < 1.0:
            tau = t - rel[-1][0]; A = -DL * 1.0 * math.sin(tau * 2 * math.pi / .22) * math.exp(-tau / .38)   # はね返った糸が、上へ行きすぎてふるえる
            mapy = yy - A * vee(rel[-1][1])[None, :] * np.exp(-np.clip(yy - top, 0, None) / 40)
    out = cv2.remap(src, np.repeat((np.arange(w, dtype=np.float32))[None, :], hh, 0), (mapy - y0 - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    reg = buf[y0:y1, int(XL):int(XR)]; al = out[..., 3:4]; reg[:] = reg * (1 - al) + out[..., :3] * al

def make_frame(fi):
    fi = fi % NF if fi != NF else NF; t = fi / FPS if fi != NF else 0.0; buf = BG.copy()
    # 張っている糸の層：切れていない糸（張り直しの時は、柱にかかった糸）
    cut = (TCUT <= t) & ~(TBACK <= t) if t > 0 else np.zeros(NSTR, bool)
    first = int(np.argmax(~cut)) if (~cut).any() else NSTR
    if t < TR0: top = YL0 + first * PITCH
    else: top = YL0 + (int(np.argmax(TBACK <= t)) if (TBACK <= t).any() else NSTR) * PITCH
    if top < YL1 - .5:
        draw_layer(buf, top, t)
        nd = int(np.searchsorted(TEV, t, "right")); last = EV[nd - 1] if nd else None
        if last is not None and last[1] == "cut" and t - last[0] < .35:           # 当たった所が少し明るい
            T.add_glow(buf, GL_H, ball_x(last[0]), top + 2, pal(last[2]), .55 * (1 - (t - last[0]) / .35) ** 1.5)
    # 切れた糸
    fan = np.zeros((FH, FW, 3), np.float32)
    if t < TR0:
        js = [k for k in range(NB) if TCUT[CUM[k + 1] - 1] + SETTLE <= t]; j = len(js) if js == list(range(len(js))) else 0
        fan += settled_upto(j)
        for k in range(j, NB):
            idx = np.arange(CUM[k], CUM[k + 1]); idx = idx[TCUT[idx] <= t]
            draw_curves(fan, idx, t - TCUT[idx], k)
    else:
        for k in range(NB):
            idx = np.arange(CUM[k], CUM[k + 1]); idx = idx[TBACK[idx] > t]
            if len(idx): back = np.clip(1 - (TBACK[idx] - t) / .45, 0, 1) ** 2; draw_curves(fan, idx, np.full(len(idx), 9.0), k, back)
    if fan.any():
        lum = fan.max(-1, keepdims=True); fan *= .60 * (1 - np.exp(-lum / .60)) / np.maximum(lum, 1e-5)   # 重なっても白くしない（色はそのまま）
        g = fan + cv2.resize(cv2.GaussianBlur(cv2.resize(fan, (FW // 4, FH // 4), interpolation=cv2.INTER_AREA), (0, 0), 2.0), (FW, FH), interpolation=cv2.INTER_LINEAR) * .30
        reg = buf[FY0:FY1, FX0:FX1]; reg[:] = 1 - (1 - reg) * (1 - np.clip(g, 0, .82))
    # 玉
    tr = TS.at(fi)
    show = visible(t) and not (TEXIT + .2 < t < DUR - .2)
    if show:
        bx, by = ball(t); pts = [ball(t - q / (10 * FPS)) for q in range(7, -1, -1)]
        wake = [ball(t - q / FPS) for q in range(0, 9)] if t <= TEXIT else [(bx, by)]
        tr.render(buf, wakes=[(wake, bcol(t), 15)], wake_gain=.32)
        T.add_glow(buf, GL_B, bx, by, (255, 214, 150), .28); T.add_glow(buf, GL_M, bx, by, BALLC, .50); T.blit_mb(buf, SPR, pts)
    else: tr.render(buf)
    # 柱の前の物（穴のふた・外の筒）：玉が穴をぬける所をかくす
    gl, gr = gates(t)
    for q, (x0, op) in enumerate(((XL - POSTW + 2, gl), (XR + 2, gr))):
        if op < .98: T.paste(buf, GATE, int(x0), int(YH - HOLE - 2 * HOLE * op))
    T.paste(buf, TUBE[0], int(XL - POSTW - 70), int(YH - HOLE - 8)); T.paste(buf, TUBE[1], int(XR + POSTW), int(YH - HOLE - 8))
    # 数字
    if t < TR0: ncut = int(cut.sum()); kk = int(np.searchsorted(TEND, t, "right"))   # 切る力は、切り進みおわってはね返った時に2倍になる
    else: ncut = int(((TCUT <= t) & ~(TBACK <= t)).sum()); kk = 0 if ncut == 0 else NB
    pw = POW[min(kk, NB - 1)] if t < TCLR and kk < NB else (1 if t >= TR0 and ncut == 0 else 1024)
    if fi in (0, NF): ncut, pw = 0, 1
    clear = TCLR <= t < TR0 + TREF * .5
    def draw(d):
        lab = (196, 202, 224, 255); wc = (244, 244, 250, 255); gold = (255, 226, 122, 255)
        d.text((300, 300), T.tr("切る力", "cutting power"), font=T.fnt(32), fill=lab, anchor="mm")
        d.text((300, 362), f"×{pw:,}", font=T.fnt(70), fill=gold if pw > 1 or clear else wc, anchor="mm")
        d.text((780, 300), T.tr("切った糸（2,047本中）", "strings cut (of 2,047)"), font=T.fnt(32), fill=lab, anchor="mm")
        d.text((780, 362), f"{ncut:,}", font=T.fnt(70), fill=gold if clear else wc, anchor="mm")
        if clear:
            a = int(255 * min(1, (t - TCLR) / .3) * (1 - T.sstep(TR0, TR0 + .6, t)))
            T.fit_text(d, (W / 2, 446), T.tr("11回めで、ぜんぶ切れた", "All cut on hit 11"), 44, 760, (255, 226, 122, a))
    return T.to_frame(buf, draw, grain=fi % NF)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_senkiri", exist_ok=True)
    if cmd == "info":
        print("長さ", round(DUR, 2), "秒 / コマ", NF, "/ 縦", VY, "横", round(VX), "px/秒 / 片道", NWALL, "/ 出る穴", "右" if EXIT_SIDE else "左")
        print("層に当たった時刻", [round(x, 2) for x in TBK], "/ 切りきった", round(TCLR, 2), "/ 穴をぬける", round(TEXIT, 2))
        print("切り進んだ秒", [round(TCUT[CUM[k + 1] - 1] - TBK[k], 2) for k in range(NB)])
        nt = notes(); ts = np.array([n[0] for n in nt]); print("音", len(nt), "個 / 間かく 最大", round(float(np.diff(ts).max()), 2), "/ 1秒ごと", [int(x) for x in np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]])
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 1.0, 10.0, TBK[8] + 1.5, TBK[10] + .5, TCLR + .5, TEXIT - .3, TR0 + 1.2, DUR - .3]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_senkiri/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_senkiri/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/senkiri1_{T.LANG}.mp4"; wav = f"build_senkiri/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
