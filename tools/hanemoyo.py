# hanemoyo.py — 玉の面を一斉に落とす。床に着くたび色が1つ進む。止まったら、どんなもよう？（backlog の AN）
#   参考にした文脈（探す係 12/9 のメモ）：j_cMQz8j2Sg（7.13万回／8日、登録1,050人、32秒。3D）。すきまなく並んだ 1,801個の玉の面を一斉に落とし、
#           床に着くたび色が1つ進む（ピンク → 金 → 緑 → 青）。場所で跳ねつづける長さがちがうので、止まると星形のしまもようになる。
#           まねたのは「玉の面を一斉に落とす・着くたび色が1つ進む・止まるともようが残る」まで。参考がなぜ場所で跳ねる長さがちがうのかは読めなかったので、決まりは自前
#   決まり（1つ）：床は星形の山（木）。玉は同じ高さから落ちるので、床の高い所ほど落ちる高さが小さい。はね返りの強さはどこも同じ（0.82 倍）。
#           はね上がる高さが一定より小さくなったら止まる。だから、落ちる高さで跳ねる回数が決まり、色＝跳ねた回数を4でわったあまり、になる。
#           止まると、山の等高線（高さが 0.67 倍ずつの線）が、色のしまになって出る
#   拍：まん中（山の頂上）は落ちる高さが小さいので、先に着いて先に止まる。ふちは最後まで跳ねる。もようは、まん中から外へできていく
#   結末：最後のふちの玉が止まると、星形のしまもようが完成。少しおいて、玉はまん中から順にふわっと元の高さへもどり、色も最初の1色にもどる＝頭のコマ（中身でループ）
#   音：玉が床に着いた瞬間（0.25 秒ごとに、着いた玉の数でまとめて1打。多いほど強い）。高さは、何回めの着地か（回数が進むほど高い）。材質は MAT
#   日本語版：真上から見た 2D（玉の大きさと影で高さを見せる）。英語版（LANG_OUT=en）：同じ計算を立体で描く。カメラが回りこみ、もようができたら真上へ上がる
#   python3 tools/hanemoyo.py [info|stills|all]
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow"); D3 = True                       # 日本語版も斜めから見た立体（持ち主 12/15「斜めから見た方がいいのでは」）
E = .82; G = 1.7; HT = 14.0; RB = .47; RD = 22.4                              # はね返り、重力、玉の面の高さ、玉の半径、面の半径（ます目＝玉の間かく1）
HMIN = .123                                                                   # はね上がる高さがこれより小さくなったら止まる
FS, H0, RHO1 = .26, .60, 1.22                                                # 星のとがり、頂上での落ちる高さ、落ちる高さが HT になる所（星の形でそろえた半径）
ALPHA = math.log(HT / H0) / RHO1
def floor_h(x, y):
    """床の高さ。落ちる高さが「星の形でそろえた半径」について 0.6 → 14 と同じ割合でふえるように（跳ねる回数が、半径に比例してふえる）"""
    r = np.hypot(x, y); th = np.arctan2(y, x); s = 1 + FS * np.cos(5 * th + math.pi / 2); rho = r / (RD * .8 * s)
    return np.maximum(0.0, HT - H0 * np.exp(ALPHA * rho))
P = []
for j in range(-40, 41):
    for i in range(-40, 41):
        x = i + (j % 2) * .5; y = j * math.sqrt(3) / 2
        if math.hypot(x, y) <= RD: P.append((x, y))
P = np.array(P, np.float32); N = len(P); PX, PY = P[:, 0], P[:, 1]; FL = floor_h(PX, PY); HH = HT - FL   # 床の高さ、落ちる高さ

# ---------- 跳ねる ----------
def impacts(h):
    """落ちる高さ h の玉の、着地の時刻と、そのあとの上向きの速さ"""
    v = math.sqrt(2 * G * h); t = math.sqrt(2 * h / G); out = []
    while True:
        v *= E; out.append((t, v))
        if v * v / (2 * G) < HMIN: out[-1] = (t, 0.0); break
        t += 2 * v / G
    return out
IMP = [impacts(float(h)) for h in HH]; NI = np.array([len(a) for a in IMP]); KMAX = int(NI.max())
TI = np.full((N, KMAX), np.inf); VI = np.zeros((N, KMAX))
for n, a in enumerate(IMP):
    for k, (t, v) in enumerate(a): TI[n, k] = t; VI[n, k] = v
TSTOP = TI[np.arange(N), NI - 1]; TEND = float(TSTOP.max())
HOLD, RISE = 1.6, 2.8                                                         # 止まってから、もどるまで／もどるのにかける秒
DUR = TEND + HOLD + RISE; NF = int(round(DUR * FPS)); DUR = NF / FPS; TR0 = DUR - RISE
RDEL = np.hypot(PX, PY) / RD * .9                                             # もどる順（まん中から）
def state(t):
    """時刻 t の玉の高さ（床から、玉の下まで）と、着地の回数"""
    if t >= TR0:
        a = np.clip((t - TR0 - RDEL) / (RISE - .95), 0, 1); a = a * a * (3 - 2 * a)
        return HH * a, NI.astype(float) * (1 - a), a
    k = (TI <= t).sum(1)
    z = np.where(k == 0, HH - .5 * G * t * t, 0.0)
    m = (k > 0); idx = np.maximum(k - 1, 0); t0 = TI[np.arange(N), idx]; v0 = VI[np.arange(N), idx]; tau = t - t0
    z = np.where(m, np.maximum(0, v0 * tau - .5 * G * tau * tau), z); return z, k.astype(float), None

# ---------- 色 ----------
COLS = [(240, 226, 200), (238, 140, 120), (168, 116, 214), (104, 176, 230)]   # クリーム → さんご → すみれ → 空（くり返す）
def col_of(k, a=None):
    kk = np.asarray(k); i = np.floor(kk).astype(int) % 4
    return i
SPR = {}
def spr(ci, r):
    key = (ci, int(round(r * 4)))
    if key not in SPR: SPR[key] = T.sprite(COLS[ci], max(2.0, key[1] / 4))
    return SPR[key]
def mix_spr(c0, c1, f, r):
    key = ("m", c0, c1, int(f * 8), int(round(r * 4)))
    if key not in SPR:
        c = tuple(int(COLS[c0][q] * (1 - f) + COLS[c1][q] * f) for q in range(3)); SPR[key] = T.sprite(c, max(2.0, key[4] / 4))
    return SPR[key]

# ---------- 音 ----------
def notes():
    allt = []; allk = []
    for n in range(N):
        for k, (t, v) in enumerate(IMP[n]): allt.append(t); allk.append(k + 1)
    allt = np.array(allt); allk = np.array(allk); out = []
    for b in np.arange(0, TEND + .25, .25):
        m = (allt >= b) & (allt < b + .25); c = int(m.sum())
        if c < max(3, N // 150): continue
        t = float(np.median(allt[m])); k = float(np.median(allk[m])); out.append((t, min(.95, .08 + .07 * k), min(.95, .32 + .9 * math.sqrt(c / N))))
    return out
def audio(path):
    A = T.Audio((NF + 1) / FPS, lo=57, hi=88, mat=MAT, chord_len=2.4)
    for t, u, v in notes(): A.hit(t, u, vel=v)
    return A.write(path, target_rms=.19)

# ---------- 絵：共通 ----------
def legend(d, y):
    """4色の順番（着くたび右へ1つ）"""
    x0 = W / 2 - 4 * 70
    for i in range(4):
        x = x0 + i * 140; d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=COLS[i] + (255,))
        if i < 3: d.text((x + 70, y), "→", font=T.fnt(36), fill=(200, 206, 226, 230), anchor="mm")
    x = x0 + 3 * 140; d.text((x + 70, y), "→", font=T.fnt(36), fill=(200, 206, 226, 230), anchor="mm")
    x += 140; d.ellipse([x - 20, y - 20, x + 20, y + 20], outline=COLS[0] + (200,), width=3)               # 4つ進むと、最初の色にもどる
def texts(d, t, nstop):
    T.fit_text(d, (W / 2, 140), T.tr(f"玉 {N:,}個を、一斉に落とす", f"{N:,} balls, dropped at once"), 46, 900, (244, 244, 250, 255))
    T.fit_text(d, (W / 2, 212), T.tr("着くたび色が1つ進む。止まったら、どんなもよう？", "Each landing moves it one color on. What pattern when they stop?"), 44, 960, (255, 226, 122, 255))
    legend(d, 292)
    lab = (196, 202, 224, 255); done = nstop == N
    d.text((W / 2 - 20, 372), T.tr("止まった玉", "stopped"), font=T.fnt(34), fill=lab, anchor="rm")
    d.text((W / 2 + 0, 372), f"{nstop:,} / {N:,}", font=T.fnt(40), fill=(255, 226, 122, 255) if done else (244, 244, 250, 255), anchor="lm")
def nstopped(t):
    if t >= TR0 or t <= 0: return 0
    return int((TSTOP <= t).sum())

# ---------- 日本語版：真上から ----------
CX, CY = W / 2, 1060.0; SC = 900 / (2 * RD + 1.2)                            # 画面の中心と、1ますの大きさ（px）
def floor_top():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X = (xx - CX) / SC; Y = (yy - CY) / SC
    f = floor_h(X, Y); gy, gx = np.gradient(f); nx, ny = -gx * SC * .9, -gy * SC * .9; nz = np.ones_like(f)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz); lam = np.clip((nx * -.45 + ny * -.62 + nz * .64) / nl, 0, 1)
    rr = np.hypot(X, Y); inside = (rr <= RD + .9).astype(np.float32)
    grain = cv2.resize(np.random.default_rng(3).normal(0, 1, (H // 6, W // 60)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    wood = np.array([.62, .47, .32], np.float32)[None, None, :] * (.55 + .55 * lam + .04 * grain)[..., None]
    bg = T.background(center=(CX, CY)); a = cv2.GaussianBlur(inside, (0, 0), 1.2)[..., None]
    return np.clip(bg * (1 - a) + wood * a, 0, 1).astype(np.float32)
BG2 = None
def frame2d(t, fi):
    global BG2
    if BG2 is None: BG2 = floor_top()
    buf = BG2.copy(); z, k, back = state(t)
    flash = np.zeros(N)
    if back is None:
        kk = k.astype(int); tl = TI[np.arange(N), np.maximum(kk - 1, 0)]; flash = np.where(kk > 0, np.clip(1 - (t - tl) / .18, 0, 1), 0)
    order = np.argsort(z)                                                     # 低い玉から（高い玉が上にのる）
    for n in order:
        r = RB * SC * (1 + .38 * z[n] / HT); x = CX + PX[n] * SC; y = CY + PY[n] * SC
        if back is not None:
            c0 = int(NI[n]) % 4; f = back[n]; sp = mix_spr(c0, 0, f, r) if 0 < f < 1 else spr(0 if f >= 1 else c0, r)
        else: sp = spr(int(k[n]) % 4, r)
        T.blit(buf, sp, x, y)
        if flash[n] > .02: T.add_glow(buf, GLF, x, y, COLS[int(k[n]) % 4], .35 * flash[n])
    return buf
GLF = T.glow(9); GSH = T.glow(8)

# ---------- 英語版：立体 ----------
FOC = 1950.0; ZS = .55                                                        # 立体の絵では、高さを 0.55 倍に縮めて見せる（計算はそのまま）
def cam(t):
    """カメラ：横に回りこみ（行って戻る）、もようができたら真上へ上がって引く"""
    az = math.radians(-90 + 38 * math.sin(2 * math.pi * t / DUR))
    up = T.sstep(TEND - 4.0, TEND + .6, t) * (1 - T.sstep(DUR - 2.6, DUR - .15, t))
    el = math.radians(34 + 52 * up); dist = 92 + 6 * up; tgt = np.array([0, 0, 2.2 - 1.2 * up])
    eye = tgt + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    fwd = tgt - eye; fwd /= np.linalg.norm(fwd); rt = np.cross(fwd, [0, 0, 1.0]); rt /= np.linalg.norm(rt); upv = np.cross(rt, fwd)
    return eye, fwd, rt, upv
def proj(pts, c):
    eye, fwd, rt, upv = c; d = pts - eye; zc = d @ fwd; x = d @ rt; y = d @ upv
    return W / 2 + FOC * x / zc, 1080 - FOC * y / zc, zc
# 床：まん中からの輪と角度で分けた四角（ふちがなめらか）。四角ごとに、面の向きで明るさを決める
NRr, NTh = 46, 150; RR = np.linspace(0, RD + .9, NRr + 1); TT = np.linspace(0, 2 * np.pi, NTh + 1)
GX = RR[:, None] * np.cos(TT)[None, :]; GY = RR[:, None] * np.sin(TT)[None, :]; GZ = floor_h(GX, GY) * ZS
def _quads():
    v = np.stack([GX, GY, GZ], -1); q = np.stack([v[:-1, :-1], v[:-1, 1:], v[1:, 1:], v[1:, :-1]], 2).reshape(-1, 4, 3)
    n = np.cross(q[:, 2] - q[:, 0], q[:, 1] - q[:, 3]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); n *= np.sign(n[:, 2:3] + 1e-9)
    lam = np.clip(n @ np.array([-.45, -.62, .64]) / .64 * .62 + .38, 0, 1.1)
    gr = np.random.default_rng(4).normal(0, 1, len(q)) * .025
    rim = np.stack([np.stack([GX[-1, :-1], GY[-1, :-1], GZ[-1, :-1]], -1), np.stack([GX[-1, 1:], GY[-1, 1:], GZ[-1, 1:]], -1),
                    np.stack([GX[-1, 1:], GY[-1, 1:], np.full(NTh, -1.4)], -1), np.stack([GX[-1, :-1], GY[-1, :-1], np.full(NTh, -1.4)], -1)], 1)   # 板のふちの厚み
    rl = np.clip(.30 + .25 * np.cos(TT[:-1] + 2.2), .1, .6)
    return np.concatenate([q, rim]), np.concatenate([lam + gr, rl])
QV, QL = _quads(); WOOD3 = np.array([.50, .37, .25])
def frame3d(t, fi):
    c = cam(t); acc = BG3.copy(); z, k, back = state(t)
    sx, sy, zc = proj(QV.reshape(-1, 3), c); sx = sx.reshape(-1, 4); sy = sy.reshape(-1, 4); qd = zc.reshape(-1, 4).mean(1) + .2
    bx, by, bz = proj(np.stack([PX, PY, (FL + z) * ZS + RB], 1), c)
    dep = np.concatenate([qd, bz - .25]); order = np.argsort(-dep); nq = len(QV)
    qpts = (np.stack([sx, sy], -1) * 16).round().astype(np.int32)
    for o in order:
        if o < nq:
            col = WOOD3 * QL[o]; cv2.fillConvexPoly(acc, qpts[o], (float(col[0]), float(col[1]), float(col[2])), cv2.LINE_AA, 4)
        else:
            n = o - nq; r = FOC * RB / bz[n]
            if back is not None:
                c0 = int(NI[n]) % 4; f = back[n]; sp = mix_spr(c0, 0, f, r) if 0 < f < 1 else spr(0 if f >= 1 else c0, r)
            else: sp = spr(int(k[n]) % 4, r)
            T.blit(acc, sp, bx[n], by[n])
    return acc
BG3 = T.background(center=(W / 2, 1080))

def make_frame(fi):
    fi = fi % NF if fi != NF else NF; t = fi / FPS if fi != NF else 0.0
    buf = frame3d(t, fi) if D3 else frame2d(t, fi); ns = nstopped(t)
    return T.to_frame(buf, lambda d: texts(d, t, ns), grain=fi % NF)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_hanemoyo", exist_ok=True)
    if cmd == "info":
        print("玉", N, "/ 長さ", round(DUR, 2), "秒 / 最後に止まる", round(TEND, 2), "/ 最初の着地", round(float(TI[:, 0].min()), 2))
        print("跳ねる回数", int(NI.min()), "〜", int(NI.max()), "/ 回数ごとの玉の数", np.bincount(NI).tolist())
        print("止まった数（5秒ごと）", [int((TSTOP <= s).sum()) for s in range(0, int(TEND) + 5, 5)])
        nt = notes(); ts = np.array([n[0] for n in nt]); print("音", len(nt), "個 / 間かく 最大", round(float(np.diff(ts).max()), 2), "/ 1秒ごと", [int(x) for x in np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]])
        sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 1.2, 4.0, 10.0, 20.0, TEND - 2, TEND + .8, TR0 + 1.3, DUR - .2]
        for x in secs: Image.fromarray(make_frame(int(round(x * FPS)))).save(f"build_hanemoyo/s_{T.LANG}_{x:05.2f}.jpg", quality=90); print(f"build_hanemoyo/s_{T.LANG}_{x:05.2f}.jpg")
        sys.exit()
    os.makedirs("output", exist_ok=True)
    out = f"output/hanemoyo1_{T.LANG}.mp4"; wav = f"build_hanemoyo/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round((NF + 1) / FPS, 2), "秒")
