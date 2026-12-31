# canondisc.py — カノンを1枚の円盤で3声ぶん鳴らす（CANON LAND のやり直し。描画は gearcanon.c、作りはクリスマスの jinglecanon と同じ木と真鍮）
#   12/31 持ち主「ちゃちいな」「ギミックのるつぼてきなニュアンス」「前作ったクリスマスのギミックと同じ」
#   円盤（140枚歯）1回転＝4節・8小節・32拍（17〜24小節。いちばん有名な速い旋律を含む）。星1つ＝音1つ。外ほど高い音、星の大きさ＝音の長さ
#   読み取りのレールは3本で、90度ずつ離して固定。90度＝2小節なので、同じ星が2小節おくれで3回鳴る＝カノン（同じ旋律を3声）
#   玉はレールの上を、次に来る星の輪まで跳んで着く。着いた瞬間に鳴る。3つの玉はまったく同じ動きを2小節ずつおくれてする
#   下の小さい円盤（35枚歯）は円盤と噛み合い、2小節で1回転。ピン8本＝低音の8音。ほかの歯車も 1周で整数回転なので、円盤が1周すると全部が元に戻る
#   python3 tools/canondisc.py check|stills t,t
import os, sys, math, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
import gearcanon as G, trendkit as T, canonfull as F, enaccent as EA
from PIL import Image, ImageDraw
BD = "build_cdisc"; os.makedirs(BD, exist_ok=True); G.BD = BD; G.TILT = math.radians(31); W, H, FPS, SR = G.W, G.H, 60, G.SR
BT = float(os.environ.get("DBT", ".9")); TT = 32 * BT; NF = round(TT * FPS); PH0 = 8
Z = [140, 35, 28, 20, 20, 28]; PAR = [0, 0, 1, 2, 1, 4]; DEG = [0, 90, 22, -28, 158, 208]; NT = len(Z); NG = NT + 2      # 最後の2つは動かないレール
R = [G.MOD * z / 2 for z in Z]; CX, CY, DIR = [540.0], [-96.0], [1]
for i in range(1, NT): a = math.radians(DEG[i]); d = R[i] + R[PAR[i]]; CX.append(CX[PAR[i]] + d * math.cos(a)); CY.append(CY[PAR[i]] + d * math.sin(a)); DIR.append(-DIR[PAR[i]])
NN = [140 / z for z in Z]; ang = lambda i, t: DIR[i] * 2 * math.pi * NN[i] * t / TT if i < NT else 0.0
G.Z, G.R, G.CX, G.CY, G.DIR, G.NG, G.TT, G.NN = Z, R, CX, CY, DIR, NG, TT, NN; G.A0 = [0.0] * NG; G.RHO = [1e4] * NG; G.RB = [1.0] * NG; G.MAT = ["wood", "wood", "brass", "copper", "brass", "copper"]
TAU = [0.0]; G.TAU = TAU
for i in range(1, NT): j = PAR[i]; th = math.atan2(CY[i] - CY[j], CX[i] - CX[j]); u = Z[j] * (th - TAU[j]) / (2 * math.pi); TAU.append((th + math.pi) - (.5 - u) * 2 * math.pi / Z[i])
NS = [n for n in F.notes(1.0) if PH0 * 8 - 1e-6 <= n[0] < (PH0 + 4) * 8 - 1e-6]; MID = [int(n[3]) for n in NS]; PIT = sorted(set(MID)); RR = {m: 132 + k * (322 / (len(PIT) - 1)) for k, m in enumerate(PIT)}
TP = np.array([(n[0] - PH0 * 8) * BT for n in NS]); LEN = np.diff(np.append(TP, TT)); SZ = lambda b: 4.6 + 8.6 * min(1.5, b) ** .62
ARM = [0.0, math.pi / 2, math.pi]      # 右 → 手前 → 左（円盤は時計回り）
BASS = [50, 45, 47, 42, 43, 38, 43, 45]; BRR = lambda m: 42 + (m - 38) * 4.4; BARM = math.pi / 2
PINS = [[(ARM[0] - 2 * math.pi * t / TT, RR[m], SZ(l / BT)) for t, m, l in zip(TP, MID, LEN)], [(BARM + 2 * math.pi * k / 8, BRR(m), 9.5) for k, m in enumerate(BASS)]]
star = lambda cx, cy, r, rot: [(cx + (r if k % 2 == 0 else r * .47) * math.cos(rot + k * math.pi / 5), cy + (r if k % 2 == 0 else r * .47) * math.sin(rot + k * math.pi / 5)) for k in range(10)]
_g = G.gmap
def metal(rr, c, seed):
    q = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, 1700).astype(np.float32)[None], (0, 0), .8)[0]; ring = 1 + .07 * q[np.clip((rr * 3).astype(int), 0, 1699)]; return np.stack([ring * v for v in c] + [np.ones_like(rr)], -1)
def disc(i, rim, hub, rings):
    r = R[i]; n = int(2 * (r + G.MOD + 6)) * 2; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x, y = (xx + .5 - n / 2) / 2, (yy + .5 - n / 2) / 2; rr = np.hypot(x, y); sd = G.tooth_sd(i, rr, np.arctan2(y, x)); h = np.clip(sd / .5 + .5, 0, 1) * (32 - np.clip(2.2 - sd, 0, 2.2) * .9); h -= 5 * np.clip((rim - rr) / 2, 0, 1)
    for q in rings: h -= 1.3 * np.clip(1.4 - np.abs(rr - q), 0, 1)
    m = np.zeros((n, n), np.uint8)
    for a, q, s in PINS[i]: cv2.fillPoly(m, [np.round((np.array(star(q * math.cos(a), q * math.sin(a), s, a)) * 2 + n / 2) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    dt = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5) / 2; mf = m.astype(np.float32) / 255; h = np.where(mf > .02, np.maximum(h, 27 + mf * (4 + np.clip(dt, 0, 5) * 1.3)), h); h = np.maximum(h, np.clip((hub - rr) / .5 + .5, 0, 1) * (37 - np.clip(2.2 - (hub - rr), 0, 2.2)))
    w = np.concatenate([G.wood(n, n, 20 + i) * .80, np.zeros((n, n, 1), np.float32)], -1); c = np.where(((rr > rim) | (rr < hub + .5))[..., None], metal(rr, (.50, .345, .155), 3 + i), w); mm = mf[..., None]; c = c * (1 - mm) + np.array([.74, .53, .25, .55], np.float32) * mm; c[..., :3] *= np.clip(.55 + h / 60, 0, 1)[..., None]; return h, c
def rails(arms, r0, r1, gap, cap):      # 玉を両わきから支える2本の細い真鍮。まん中の軸から外へのびる
    n = int(2 * (r1 + 12)) * 2; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x, y = (xx + .5 - n / 2) / 2, (yy + .5 - n / 2) / 2; rr = np.hypot(x, y); sd = np.full((n, n), -99, np.float32)
    for a in arms:
        u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a); bar = np.minimum(2.3 - np.abs(np.abs(v) - gap), np.minimum(u - r0, r1 - u)); end = np.minimum(gap + 2.3 - np.abs(v), 2.6 - np.abs(u - r1 + 2.6)); sd = np.maximum(sd, np.maximum(bar, end))
    sd = np.maximum(sd, cap - rr); h = np.clip(sd / .5 + .5, 0, 1) * (43 - np.clip(2 - sd, 0, 2) * 1.4); h = np.where(h < 20, 0, h); h = np.where(rr < cap * .35, 41, h); c = metal(rr, (.50, .345, .155), 9); c = np.where((rr < cap * .35)[..., None], metal(rr, (.50, .245, .140), 5), c); return h, c
def gmap(i):
    if i == 0: h, c = disc(0, 470, 96, list(RR.values()))
    elif i == 1: h, c = disc(1, 112, 20, sorted({BRR(m) for m in BASS}))
    elif i == NT: h, c = rails(ARM, 70, 482, 13.5, 74)
    elif i == NT + 1: h, c = rails([BARM], 12, 120, 10, 16)
    else: return _g(i)
    return np.ascontiguousarray(h.astype(np.float32)), np.ascontiguousarray(c.astype(np.float32))
G.gmap = gmap; G.ang = ang; fp, P, f_ = G.fp, G.P, G.f_; BR = [15, 15, 15, 11.5]; HK = 40.0
def fly(t, tp, ln, rad, per):      # いま跳んでいる玉：(半径, 高さ, 着いてからの秒, 音の番号)
    s = t % per; k = int(np.searchsorted(tp, s + 1e-7, "right")) - 1; e = s - tp[k]; u = e / ln[k]; k2 = (k + 1) % len(tp); v = u * u * (3 - 2 * u); return rad[k] + (rad[k2] - rad[k]) * v, 4 * HK * (ln[k] / BT) * u * (1 - u), e, k
RAD = [RR[m] for m in MID]; BTP = np.arange(8) * BT; BLN = np.full(8, BT); BRAD = [BRR(m) for m in BASS]
def balls(t):
    o = []
    for j, a in enumerate(ARM): r, z, e, _ = fly(t - j * TT / 4, TP, LEN, RAD, TT); o.append([CX[0] + r * math.cos(a), CY[0] + G.PADY + r * math.sin(a), 36 + BR[j] + z, BR[j], .72 + .36 * math.exp(-e / .16), 9e3, 1, 0])
    r, z, e, _ = fly(t, BTP, BLN, BRAD, TT / 4); o.append([CX[1] + r * math.cos(BARM), CY[1] + G.PADY + r * math.sin(BARM), 36 + BR[3] + z * .8, BR[3], .72 + .36 * math.exp(-e / .16), 9e3, 1, 0])
    return np.array(o + [[-9e3, -9e3, 0, 1, 0, 9e3, 1, 0]] * 4, np.float32)
def base(t):
    lib, M, bg, Hm, Cm = G.setup(); g = np.array([[(CX + [CX[0], CX[1]])[i], (CY + [CY[0], CY[1]])[i] + G.PADY, ang(i, t) % (2 * math.pi), 0] for i in range(NG)], np.float32); hp, cp = (fp * NG)(*[P(m[0]) for m in M]), (fp * NG)(*[P(m[1]) for m in M]); sz = np.array([m[0].shape[0] for m in M], np.int32); lib.compose(P(Hm), P(Cm), G.MW, G.MH, P(bg), P(g), NG, hp, cp, sz.ctypes.data_as(ctypes.POINTER(ctypes.c_int)))
    ao = np.ascontiguousarray(cv2.GaussianBlur(cv2.resize(Hm, (G.MW // 8, G.MH // 8), interpolation=cv2.INTER_AREA), (0, 0), 2.4)); b = balls(t); lib.set_bsh(1); out = np.zeros((H, W, 3), np.uint8); lib.render(out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), W, H, G.SS, P(Hm), P(Cm), P(ao), G.MW, G.MH, P(g), P(b), 4, f_(G.TILT), f_(G.DIST), f_(G.PADY), f_(G.VC), f_(0), 0, H); return out
GLD = G.GLD; CH = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
def frame(fi):
    t = fi / FPS; f = base(t).astype(np.float32); lm = np.zeros((H, W), np.uint8); gl = np.zeros((H // 4, W // 4), np.float32); lit = []
    for j in range(3): s = (t - j * TT / 4) % TT; lit += [(0, k, math.exp(-e / .34)) for k in range(len(TP)) for e in [(s - TP[k] + 1e-7) % TT] if e < 1.4]
    lit += [(1, k, math.exp(-e / .34)) for k in range(8) for e in [((t % (TT / 4)) - k * BT + 1e-7) % (TT / 4)] if e < 1.4]
    for i, k, v in lit:
        a, q, s = PINS[i][k]; aa = a + ang(i, t); p = np.array([G.proj(CX[i] + x, CY[i] + G.PADY + y, 35) for x, y in star(q * math.cos(aa), q * math.sin(aa), s, aa)]); one = np.zeros((H, W), np.uint8); cv2.fillPoly(one, [np.round(p * 16).astype(np.int32)], int(255 * v), cv2.LINE_AA, 4); lm = np.maximum(lm, one); c = p.mean(0) / 4; cv2.circle(gl, (int(c[0] * 16), int(c[1] * 16)), int(max(2, s / 4) * 16), float(max(v, gl[int(c[1]), int(c[0])])), -1, cv2.LINE_AA, 4)
    f += cv2.resize(cv2.GaussianBlur(gl, (0, 0), 5), (W, H))[..., None] * np.array([255, 176, 84], np.float32) * .42; bm = np.zeros((H, W), np.uint8)
    for w in balls(t)[:4]: x, y = G.proj(*[float(v) for v in w[:3]]); cv2.circle(bm, (int(x * 16), int(y * 16)), int(w[3] * (1 + w[2] / 5200) * 16), 255, -1, cv2.LINE_AA, 4)
    m = np.minimum(lm, 255 - bm)[..., None].astype(np.float32) / 255; f = f * (1 - m * .9) + np.array([255, 232, 170], np.float32) * m * .95; p = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(p, "RGBA"); c = int(t / BT + 1e-6) % 8
    for k, nm in enumerate(CH): d.text((540 + (k - 3.5) * 104, 1790), nm, font=T.fnt(50 if k == c else 36, k == c), fill=(GLD if k == c else (140, 122, 102)) + (255,), anchor="mm")
    EA.draw(d, W, top="ONE DISC  ·  THREE READERS  ·  TWO BARS APART", bottom=None, jolt=None, ytop=150, ybot=1640); return np.asarray(p)
def check():
    worst = -9
    for i in range(1, NT):
        j = PAR[i]; a = math.atan2(CY[i] - CY[j], CX[i] - CX[j]); yy, xx = np.mgrid[-60:60:241j, -60:60:241j]; px, py = CX[j] + R[j] * math.cos(a) + xx, CY[j] + R[j] * math.sin(a) + yy
        for t in np.linspace(0, TT / 140, 8, endpoint=False): s = [G.tooth_sd(q, np.hypot(px - CX[q], py - CY[q]), np.arctan2(py - CY[q], px - CX[q]) - ang(q, t)) for q in (i, j)]; worst = max(worst, float(np.minimum(*s).max()))
    print("食いこみ（正ならぶつかる）", round(worst, 3), "噛み合わない歯車のすき間", round(min(math.hypot(CX[i] - CX[j], CY[i] - CY[j]) - R[i] - R[j] - 14 for i in range(NT) for j in range(i) if PAR[i] != j), 1), "1周の回転", NN, "星", len(TP), "輪", len(PIT), "1周の秒", TT)
    pc = lambda s: {MID[int(np.searchsorted(TP, (s - j * TT / 4) % TT + 1e-7, "right")) - 1] % 12 for j in range(3)} | {BASS[int(s / BT + 1e-6) % 8] % 12}; g = np.arange(0, TT, .01); print("半音のぶつかり %.1f%%" % (100 * np.mean([any((q + 1) % 12 in v for q in v) for v in map(pc, g)])))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "check": check()
    elif c == "stills":
        for n, t in enumerate(float(q) for q in sys.argv[2].split(",")): Image.fromarray(frame(round(t * FPS))).save(f"{BD}/s{n}.png")
