# chaossaw.py — でたらめに振れる、のこぎり。先に削りきるのはどっち？（縦のショート）
#   もと：docs/trend/2026-11-30.md の N（二重振り子の先の丸のこが、材料を削る。材料ごとの％で比べる。35.9万回）。
#   まねたのは「でたらめに振れる振り子の先ののこで削る」というしくみだけ。絵・決まり・音・文字は自前：
#     ・天井の軸から、腕2本の振り子（二重振り子）。先に丸のこ。はじめに持ち上げて放すだけで、あとは重さだけで振れる（モーターなし。のこは材料に止められない）
#     ・下に玉が2つ。左は「ぜんぶ木」、右は「石の殻につつまれた木」（中の木は左より少し小さい）。のこが通った所が削れる
#       削れ方は、のこが材料の上を動いた道のりで決める（速く通るほどよく削れる）。石は木の2倍削れにくい
#     ・問いの読み：殻のぶん右が遅れる → でも中の木は左より少ない。振り子がどちらへ多く行くかは、でたらめ
#     ・下のグラフに、2つの削れた割合の移り変わり。最後に削りきる瞬間だけ、ゆっくりにする（持ち主 11/28「最後だけテンポを変える」）
#     ・音：のこが材料をひとかじりする（一定の量が削れる）たびに1つ。深く削るほど高い音（1オクターブ半の中）。材質は空洞のある木（hollow）
#       和音はカノン進行を 3.2 秒ずつ。和音が変わって最初のひとかじりは、その和音の根音（持ち主 11/30「音をやんわりカノン進行にして」）
#       左の玉は左から、右の玉は右から聞こえる。和音はカノン進行
#   使い方：python3 tools/chaossaw.py search [数] ／ stills ／ all（LANG_OUT=en で英語、SEED=<数>、MAT=wood|bamboo|hollow で木の音の材質）→ output/chaossaw1_<ja|en>.mp4
import math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K

W, H, FPS = T.W, T.H, T.FPS
B = "build_chaossaw"; os.makedirs(B, exist_ok=True)
SEED = int(os.environ.get("SEED", 242))
MAT = os.environ.get("MAT", "hollow")                       # 木の音の材質は1本ごとに回す（nazo/trend/mat_log.txt）。この動画は空洞のある木
PX, PY = 540.0, 760.0; L1, L2 = 250.0, 210.0; G = 2400.0    # 軸・腕の長さ（px）・重力（px/秒²）
RS = 38.0; CELL = 2; R = 100                                # のこの半径・削れる単位（2px のます）・玉の半径
TG = [(350.0, 1060.0), (730.0, 1060.0)]                     # 玉の中心（左＝木、右＝石の殻＋木）
WHP, SHP, SHELL = 90.0, 180.0, 14                           # 木と石の削れにくさ（のこがその上を何px動くと消えるか）・石の殻の厚さ
BITE = 22                                                   # 何ます削れるごとに音を1つ鳴らすか
SUB = 8; DT = 1 / (FPS * SUB)

def acc(t1, t2, w1, w2):
    d = t1 - t2; den = 3 - math.cos(2 * d)                 # 2つの重りは同じ重さ
    a1 = (-G * 3 * math.sin(t1) - G * math.sin(t1 - 2 * t2) - 2 * math.sin(d) * (w2 * w2 * L2 + w1 * w1 * L1 * math.cos(d))) / (L1 * den)
    a2 = (2 * math.sin(d) * (w1 * w1 * L1 * 2 + G * 2 * math.cos(t1) + w2 * w2 * L2 * math.cos(d))) / (L2 * den)
    return a1, a2
def make_target(shell):
    n = 2 * R // CELL; yy, xx = np.mgrid[0:n, 0:n]; cx = (xx + .5) * CELL - R; cy = (yy + .5) * CELL - R; d = np.hypot(cx, cy)
    inside = d <= R; st = (d > R - shell) & inside
    hp = np.where(st, SHP, WHP).astype(np.float32); hp[~inside] = 0
    return dict(hp=hp, alive=inside.copy(), stone=st, cx=cx.astype(np.float32), cy=cy.astype(np.float32), d=d.astype(np.float32), tot=int(inside.sum()), rem=np.full(inside.shape, np.inf, np.float32))

def simulate(seed, record=False, tmax=75.0):
    rng = np.random.default_rng(seed)
    t1 = rng.uniform(1.7, 2.6) * rng.choice([-1, 1]); t2 = t1 + rng.uniform(-1.2, 1.2); w1 = w2 = 0.0
    tg = [make_target(0), make_target(SHELL)]; fin = [None, None]; ev = []; parts = []; pct_log = []; frames = []
    acc_bite = [0, 0]; t = 0.0; step = 0; prev = None; t_end = None; spin = 0.0; sub = []
    def f(s): a1, a2 = acc(s[0], s[1], s[2], s[3]); return np.array([s[2], s[3], a1, a2])
    while t < tmax:
        s = np.array([t1, t2, w1, w2]); k1 = f(s); k2 = f(s + DT / 2 * k1); k3 = f(s + DT / 2 * k2); k4 = f(s + DT * k3); t1, t2, w1, w2 = s + DT / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        jx, jy = PX + L1 * math.sin(t1), PY + L1 * math.cos(t1); sx, sy = jx + L2 * math.sin(t2), jy + L2 * math.cos(t2); t += DT; step += 1
        spin += DT * 2 * math.pi * 3.2
        if prev is not None:
            mv = math.hypot(sx - prev[0], sy - prev[1]); vx, vy = (sx - prev[0]) / DT, (sy - prev[1]) / DT
            for k in range(2):
                if fin[k] is not None: continue
                g = tg[k]; ox, oy = sx - TG[k][0], sy - TG[k][1]
                if abs(ox) > R + RS or abs(oy) > R + RS: continue
                m = g["alive"] & ((g["cx"] - ox) ** 2 + (g["cy"] - oy) ** 2 <= RS * RS)
                if not m.any(): continue
                g["hp"][m] -= mv; gone = m & (g["hp"] <= 0); ng = int(gone.sum())
                if ng:
                    g["alive"][gone] = False; g["rem"][gone] = t; acc_bite[k] += ng
                    ys, xs = np.nonzero(gone); qx = g["cx"][ys, xs]; qy = g["cy"][ys, xs]; stn = g["stone"][ys, xs]
                    if acc_bite[k] >= BITE:                                    # ひとかじり → 音を1つ
                        acc_bite[k] = 0; j = int(np.argmax(g["d"][ys, xs] * 0 + np.hypot(qx - ox, qy - oy)))   # のこのふちに近い所
                        ev.append((t, k, float(1 - g["d"][ys[j], xs[j]] / R), bool(stn.any()), math.hypot(vx, vy)))
                    if record:                                                # 飛ぶかけら（のこの回る向きに、はじかれる）
                        for q in rng.choice(len(qx), size=min(len(qx), 1 + ng // 4), replace=False):
                            rx, ry = qx[q] - ox, qy[q] - oy; rr = math.hypot(rx, ry) + 1e-6; tx, ty = -ry / rr, rx / rr; sp = rng.uniform(420, 980)
                            parts.append((t, TG[k][0] + qx[q], TG[k][1] + qy[q], tx * sp + vx * .25 + rng.normal(0, 90), ty * sp + vy * .25 + rng.normal(0, 90), bool(stn[q]), rng.uniform(.28, .62), k))
                    if not g["alive"].any(): fin[k] = t
        prev = (sx, sy)
        if record:
            sub.append((jx, jy, sx, sy))
            if step % SUB == 0:
                frames.append(dict(t=t, sub=np.array(sub, np.float32), spin=spin)); sub = []
                pct_log.append([1 - tg[q]["alive"].sum() / tg[q]["tot"] for q in range(2)])
        if t_end is None and any(x is not None for x in fin): t_end = t + 2.2
        if t_end is not None and t >= t_end: break
    pct = [1 - tg[q]["alive"].sum() / tg[q]["tot"] for q in range(2)]
    return dict(fin=fin, pct=pct, ev=ev, parts=parts, frames=frames, pct_log=np.array(pct_log, np.float32), tg=tg, dur=t, first=(None if all(x is None for x in fin) else int(np.argmin([x if x is not None else 1e9 for x in fin]))))

def score(r):
    if r["first"] is None: return -99
    tf = r["fin"][r["first"]]; lose = r["pct"][1 - r["first"]]; s = -abs(tf - 32) / 4
    if not 24 <= tf <= 42: s -= 6
    s += 6 * min(1, (lose - .90) / .08) if lose > .90 else -4          # 負けた方もあと少し（接戦）
    if r["first"] == 1: s += 2                                          # 殻のある右が勝つ方が、予想と食いちがう
    ev = [e[0] for e in r["ev"]]
    if not ev or ev[0] > 1.6: s -= 4                                    # 出だしからすぐ削りはじめる
    gaps = np.diff([0] + ev); s -= 2 * max(0, gaps.max() - 2.0)         # 長く音のない時間をつくらない
    return s

# ---------- 絵 ----------
def _wood_tex(seed):
    """木の玉：輪切りの年輪（年輪は少しゆがみ、色にむらがある）。左上から光、ふちは丸く面取り"""
    rng = np.random.default_rng(seed); s = 2 * R + 8; yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); X = xx - s / 2 + .5; Y = yy - s / 2 + .5
    nz = cv2.resize(rng.normal(0, 1, (12, 12)).astype(np.float32), (s, s), interpolation=cv2.INTER_CUBIC)
    rr = np.hypot(X + 6, Y - 4) + nz * 3.0; ang = np.arctan2(Y, X)
    rings = .5 + .5 * np.sin(rr * .42 + .8 * np.sin(ang * 3 + 1.3)); rings = rings ** 3
    fib = cv2.resize(rng.normal(0, 1, (s, 6)).astype(np.float32), (s, s), interpolation=cv2.INTER_CUBIC)
    base = np.array([.86, .66, .43], np.float32); dark = np.array([.62, .42, .25], np.float32)
    col = base * (1 - .55 * rings[..., None]) + dark * (.55 * rings[..., None]); col *= (1 + .04 * fib + .03 * nz)[..., None]
    return col
def _stone_tex(seed):
    """石の殻：青みのある灰色の御影石（白・黒の粒）"""
    rng = np.random.default_rng(seed); s = 2 * R + 8
    n1 = cv2.GaussianBlur(rng.normal(0, 1, (s, s)).astype(np.float32), (0, 0), 1.1); n2 = cv2.resize(rng.normal(0, 1, (10, 10)).astype(np.float32), (s, s), interpolation=cv2.INTER_CUBIC)
    col = np.array([.50, .53, .58], np.float32) * (1 + .06 * n2)[..., None]
    col = col + (np.clip(n1 - 1.3, 0, 1) * .55)[..., None] - (np.clip(-n1 - 1.4, 0, 1) * .45)[..., None]
    return np.clip(col, 0, 1)
def _shade(s):
    """玉の面の明るさ：左上が明るく、ふちが丸く落ちる"""
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); X = (xx - s / 2 + .5) / R; Y = (yy - s / 2 + .5) / R; d = np.hypot(X, Y)
    l = 1.0 - .16 * (X + Y) / 1.4 - .30 * np.clip(d - .82, 0, 1) / .18 + .10 * np.exp(-((d - .9) / .05) ** 2) * np.clip(-(X + Y), 0, 1)
    return l.astype(np.float32)
SZ = 2 * R + 8; SH = _shade(SZ)
TEX = []
for k in range(2):
    wood = _wood_tex(7 + k * 13)
    if k == 1:
        yy, xx = np.mgrid[0:SZ, 0:SZ].astype(np.float32); d = np.hypot(xx - SZ / 2 + .5, yy - SZ / 2 + .5); st = (d > R - SHELL)[..., None]
        wood = np.where(st, _stone_tex(5), wood * .97)
    TEX.append(wood * SH[..., None])
CUT_W = np.array([1.00, .86, .62], np.float32); CUT_S = np.array([.80, .84, .90], np.float32)   # 削った面（木は明るい生木の色、石は白っぽい）

def saw_sprite(r=RS, ss=4, teeth=22):
    """丸のこ：歯のある円盤。金属の同心のすじ、まん中に軸。左上から光"""
    Rr = r * ss; s = int(2 * Rr + 6 * ss); yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); c0 = (s - 1) / 2; X = xx - c0; Y = yy - c0; d = np.hypot(X, Y); a = np.arctan2(Y, X)
    saw = ((a / (2 * np.pi) * teeth) % 1.0); edge = Rr * (.86 + .14 * saw)
    al = np.clip(edge - d + .5 * ss, 0, ss) / ss
    hub = d < Rr * .24; hole = d < Rr * .09
    brushed = .5 + .5 * np.sin(d * .9 / ss * 3.0); lit = .72 - .18 * (X + Y) / (Rr * 1.4) + .10 * np.cos(2 * a + .8)
    g = np.clip(lit * .82 + .05 * brushed, 0, 1); col = np.dstack([g * .80, g * .84, g * .92])
    col[d > Rr * .78] *= .62                                                           # 歯のふちは少し暗い
    col[hub] = np.clip(col[hub] * 1.05 + .06, 0, 1); al[hole] = 0
    k = s // ss; col = cv2.resize(col * al[..., None], (k, k), interpolation=cv2.INTER_AREA); a2 = cv2.resize(al, (k, k), interpolation=cv2.INTER_AREA)
    return np.dstack([col / np.maximum(a2, 1e-4)[..., None], a2]).astype(np.float32)
SAW = saw_sprite(); JOINT = T.sprite((150, 156, 170), 11); PIVOT = T.sprite((120, 126, 140), 15)
GL_HOT = T.glow(26); GL_SAW = T.glow(70)

_BG = {}
def bg():
    if "b" not in _BG:
        b = T.background((W / 2, 980)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        for k in range(2):                                                             # 玉の下の、やわらかい影
            b *= (1 - .45 * np.exp(-(((xx - TG[k][0] - 10) / (R * 1.05)) ** 2 + ((yy - TG[k][1] - 18) / (R * 1.05)) ** 2) ** 1.6))[..., None]
        _BG["b"] = np.clip(b, 0, 1).astype(np.float32)
    return _BG["b"]

def draw_target(buf, r, k, t):
    g = r["tg"][k]; alive = (g["rem"] > t).astype(np.float32); alive[g["d"] > R] = 0
    up = cv2.GaussianBlur(cv2.resize(alive, (2 * R, 2 * R), interpolation=cv2.INTER_CUBIC), (0, 0), 1.3); m = np.clip((up - .5) * 3.0 + .5, 0, 1)   # ますのギザギザを出さない
    m = cv2.copyMakeBorder(m, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)
    ring = np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8)), 0, 1)                   # 削った面のふち（内側にだけ出る切り口）
    full = (g["d"] <= R).astype(np.float32); fu = cv2.copyMakeBorder(cv2.resize(full, (2 * R, 2 * R), interpolation=cv2.INTER_LINEAR), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)
    cut = ring * (1 - np.clip((fu - .5) * 2.2 + .5, 0, 1) * 0) * (cv2.erode(fu, np.ones((7, 7), np.uint8)) > .5)
    stone = cv2.copyMakeBorder(cv2.resize(g["stone"].astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_NEAREST), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)[..., None]
    col = TEX[k] * (1 - .35 * cut[..., None]) + (CUT_W * (1 - stone) + CUT_S * stone) * (.35 * cut[..., None]) * SH[..., None]
    heat = np.exp(-np.clip(t - g["rem"], 0, None) / .22); heat[~np.isfinite(g["rem"])] = 0; heat[g["rem"] > t] = 0
    hu = cv2.copyMakeBorder(cv2.GaussianBlur(cv2.resize(heat.astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_LINEAR), (0, 0), 3), 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)
    x0, y0 = int(TG[k][0] - SZ / 2), int(TG[k][1] - SZ / 2); reg = buf[y0:y0 + SZ, x0:x0 + SZ]
    reg[:] = reg * (1 - m[..., None]) + col * m[..., None]
    hc = np.array([1.0, .62, .30], np.float32) * stone + np.array([1.0, .82, .55], np.float32) * (1 - stone)   # 削った直後の熱（石は赤く、木は明るく）
    reg[:] = 1 - (1 - reg) * (1 - np.clip(hu[..., None] * hc * .55, 0, .8))

def draw_parts(buf, r, t):
    lay = np.zeros((H // 2, W // 2, 3), np.float32); chips = []
    for (t0, x, y, vx, vy, stn, life, k) in r["parts"]:
        e = t - t0
        if not 0 <= e < life: continue
        px, py = x + vx * e, y + vy * e + 900 * e * e; a = 1 - e / life
        if stn:                                                                       # 石：火花（短い光の筋）
            qx, qy = px - vx * .018, py - (vy + 1800 * e) * .018
            cv2.line(lay, (int(px * 8), int(py * 8)), (int(qx * 8), int(qy * 8)), (1.0 * a, .62 * a, .26 * a), 1, cv2.LINE_AA, 4)
        else: chips.append((px, py, a))
    if chips:
        for px, py, a in chips: T.blit(buf, CHIP, px, py, .9 * a)
    lay = cv2.GaussianBlur(cv2.resize(lay, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), .8) * 1.6
    buf[:] = 1 - (1 - buf) * (1 - np.clip(lay, 0, .95))
CHIP = T.sprite((206, 160, 104), 2.4)

def draw_arm(buf, sub):
    """腕2本：1コマの間の位置を3つ重ねる（速いと流れて見える）"""
    lay = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32); idx = list(range(len(sub) - 8, len(sub)))
    for q in idx:
        jx, jy, sx, sy = sub[max(0, q)]; tmp = np.zeros((H, W), np.uint8); P = lambda x, y: (int(x * 16), int(y * 16))
        cv2.line(tmp, P(PX, PY), P(jx, jy), 255, 9, cv2.LINE_AA, 4); cv2.line(tmp, P(jx, jy), P(sx, sy), 255, 7, cv2.LINE_AA, 4)
        al += tmp.astype(np.float32) / 255 / len(idx)
    jx, jy, sx, sy = sub[-1]
    buf[:] = buf * (1 - al[..., None] * .92) + (al[..., None] * .92) * np.array([.42, .44, .50], np.float32)
    return jx, jy, sx, sy

def draw_saw(buf, sub, spin):
    """のこ：1コマの間の位置を4つ重ねて平均（動きのぶれ）。回っている向きも少しずつずらす"""
    h, w = SAW.shape[:2]; D = int(math.hypot(w, h)) + 4; pm = np.dstack([SAW[..., :3] * SAW[..., 3:4], SAW[..., 3:4]])
    pts = [sub[q] for q in (len(sub) - 7, len(sub) - 5, len(sub) - 3, len(sub) - 1)]; xs = [p[2] for p in pts]; ys = [p[3] for p in pts]
    x0, y0 = int(min(xs) - D / 2) - 1, int(min(ys) - D / 2) - 1; ww, hh = int(max(xs) - min(xs)) + D + 3, int(max(ys) - min(ys)) + D + 3; accm = np.zeros((hh, ww, 4), np.float32)
    for q, p in enumerate(pts):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -math.degrees(spin - (3 - q) * .015), 1.0); M[0, 2] += p[2] - x0 - w / 2; M[1, 2] += p[3] - y0 - h / 2
        accm += cv2.warpAffine(pm, M, (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    T._over(buf, accm / len(pts), x0, y0)

GX0, GX1, GY0, GY1 = 160, 920, 1470, 1720                    # 下のグラフ（削れた割合の移り変わり）
COL = [(232, 178, 112), (150, 172, 214)]                     # 左＝木の色、右＝石の色
def frame_at(r, ts, i):
    fr = r["frames"]; q = min(len(fr) - 1, max(0, int(round(ts * FPS)) - 1)); f = fr[q]; t = f["t"]; buf = bg().copy()
    sub = f["sub"]; sx, sy = sub[-1][2], sub[-1][3]
    T.add_glow(buf, GL_SAW, sx, sy, (120, 130, 160), .06)                             # のこがまわりをうっすら照らす
    for k in range(2): draw_target(buf, r, k, t)
    draw_arm(buf, sub); T.blit(buf, PIVOT, PX, PY); jx, jy = sub[-1][0], sub[-1][1]; T.blit(buf, JOINT, jx, jy)
    draw_parts(buf, r, t); draw_saw(buf, sub, f["spin"])
    lg = r["pct_log"][:q + 1]; first = r["first"]; tf = r["fin"][first] if first is not None else None
    for k in range(2):
        if r["fin"][k] is not None and t >= r["fin"][k]:                              # 削りきった：玉のあった所に、ほのかな輪
            e = t - r["fin"][k]; T.add_glow(buf, T.glow(60), TG[k][0], TG[k][1], COL[k], .12 * math.exp(-e / 1.0) * T.sstep(0, .15, e))
    def draw(d):
        T.fit_text(d, (W / 2, 150), T.tr("でたらめに振れる、のこぎり", "A saw on a chaotic pendulum"), 56, 840, (240, 240, 246, 255))
        T.fit_text(d, (W / 2, 228), T.tr("先に削りきるのはどっち？", "Which one gets cut away first?"), 42, 840, (255, 222, 150, 255), bold=False)
        for k in range(2):
            T.fit_text(d, (TG[k][0], 1305), T.tr(("ぜんぶ木", "石の殻＋中は木")[k], ("All wood", "Stone shell, wood inside")[k]), 30, 360, COL[k] + (255,), bold=False)
        d.line([GX0, GY1, GX1, GY1], fill=(110, 116, 150, 160), width=2)
        for v in (.5, 1.0):
            y = GY1 - (GY1 - GY0) * v
            for xs in range(GX0, GX1, 22): d.line([xs, y, xs + 9, y], fill=(110, 116, 150, 90), width=1)
        d.text((GX0 - 14, GY0), "100%", font=T.fnt(22, False), fill=(130, 136, 172, 255), anchor="rm")
        tmaxg = max(36.0, (tf or 0) + 2.5); n = len(lg)
        for k in range(2):
            if n < 2: break
            xs = GX0 + (GX1 - GX0) * (np.arange(n) / FPS) / tmaxg; ys = GY1 - (GY1 - GY0) * lg[:, k]; step = max(1, n // 400)
            pts = list(zip(xs[::step].tolist(), ys[::step].tolist())) + [(float(xs[-1]), float(ys[-1]))]
            d.line(pts, fill=COL[k] + (235,), width=4, joint="curve")
            done = r["fin"][k] is not None and t >= r["fin"][k]
            d.text((float(xs[-1]) + 12, float(ys[-1]) - (16 if k == 0 and lg[-1, 0] >= lg[-1, 1] else -16 if k == 0 else 16 if k == 1 and lg[-1, 1] > lg[-1, 0] else -16)),
                   f"{100 if done else min(99, int(100 * lg[-1, k])):d}%", font=T.fnt(34 if done else 30, done), fill=((255, 226, 140) if done else COL[k]) + (255,), anchor="lm")
    return T.to_frame(buf, draw, grain=i)

class SlowWin:
    """削りきる瞬間のまわりだけ、ゆっくり見せる（持ち主 11/28「最後だけテンポを変える」）。a〜b の間だけ k 倍の速さ。v(ts)＝動画の時刻、s(tv)＝中の時刻"""
    def __init__(s, a, b, k, tend): s.a, s.b, s.k = a, b, k; s.vend = s.v(tend); s.t0 = a
    def v(s, ts): return ts if ts <= s.a else s.a + (min(ts, s.b) - s.a) / s.k + max(0.0, ts - s.b)
    def s(s, tv):
        vb = s.a + (s.b - s.a) / s.k
        return tv if tv <= s.a else s.a + (tv - s.a) * s.k if tv <= vb else s.b + (tv - vb)
def timeline(r):
    tf = r["fin"][r["first"]]; return SlowWin(tf - .55, tf + .35, .35, r["dur"])   # 削りきる直前から直後まで、ゆっくり
def nframes(r): return int(timeline(r).vend * FPS)
def make_frame(r, i):
    se = timeline(r); tv = i / FPS; ts = se.s(tv); out = frame_at(r, ts, i)
    g = min(T.sstep(0, .25, tv), 1 - T.sstep(se.vend - .5, se.vend, tv))
    return out if g >= .999 else (out.astype(np.float32) * g).astype(np.uint8)

CHL = 3.2                                                   # 和音1つの長さ（秒）
def audio(r, path):
    """持ち主 11/30「音をやんわりカノン進行にして」→ 音の高さを1オクターブ半にしぼり（和音の音が近くでまとまる）、和音はゆっくり進める。
       和音が変わって最初のひとかじりだけ、その和音の根音を低めに鳴らす（進行がそっと聞こえる。鳴るのは当たった瞬間だけ・飾りの音は足さない）"""
    se = timeline(r); dur = se.vend; a = T.Audio(dur, lo=66, hi=83, mat=MAT, max_same=3, chord_len=CHL); last = -1
    for (t, k, depth, stone, sp) in r["ev"]:
        tv = se.v(t)
        if tv >= dur - .3: continue
        ci = a.chord_index(tv); vel = min(.8, .38 + sp / 3600)
        if ci != last:                                                         # 和音の変わり目：根音
            last = ci; rt = K.CANON[ci][0]
            while rt < a.lo - 9: rt += 12
            a.note(tv, rt, vel=vel * .9, pan=(.32, .68)[k]); continue
        tones = K.canon_tones(ci, a.lo, a.hi); m = tones[int(min(.999, max(0, depth)) * len(tones))]
        a.note(tv, m, vel=vel, pan=(.32, .68)[k])                               # 深く削るほど高い音（同じ和音の中で）
    return a.write(path)

if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "all"
    if m == "search": T.pick_seed(simulate, score, range(int(sys.argv[2]) if len(sys.argv) > 2 else 60)); sys.exit()
    r = simulate(SEED, record=True); n = nframes(r)
    print(f"長さ {n / FPS:.1f}秒 削りきった時刻 {[None if x is None else round(x, 1) for x in r['fin']]} 割合 {[round(100 * p, 1) for p in r['pct']]} 音 {len(r['ev'])} かけら {len(r['parts'])}", flush=True)
    if m == "stills": print(T.stills(n, lambda i: make_frame(r, i), f"{B}/s", at=(.01, .3, .6, .85, .99)))
    else:
        out = sys.argv[2] if len(sys.argv) > 2 else f"output/chaossaw1_{T.LANG}.mp4"; os.makedirs("output", exist_ok=True)
        nn = audio(r, f"{B}/a.wav"); T.encode(n, lambda i: make_frame(r, i), f"{B}/a.wav", out); print(out, "音", nn, "個")
