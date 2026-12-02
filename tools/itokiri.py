# itokiri.py — 糸を切り合う勝ち抜き。木の輪のふちに8色の糸、その先に光る玉。ほかの玉に糸を横切られるたび、糸が1本切れる。最後まで光っているのは、どの色？（縦のショート）
#   候補の一覧 Q（探す係 12/1・12/2：円の中の6色の玉に糸。ほかの玉に糸を横切られると消える。2つのチャンネルで 2.1万回／4日・2.7万回／4日）
#   まねたのは仕組み（糸を横切られると負け・最後の1色・輪が小さくなる）。参考のコマは見ていない（作る係は Chrome なし。探す係のメモの記述から）
#   自前の所：糸は輪のふちにとめる（参考は中心）。糸は L 本より（横切られるたび1本だけ切れる。細くなるほど玉の光も弱くなる）。消えた色は下の席に、消えた順で並ぶ
#   決まり（tools/itokiri_sim.py。数だけで先に全部決める）：玉は輪の中をまっすぐ飛び、ふちと玉どうしで跳ね返る（速さは変えない。重さは同じ）。
#           ほかの玉のまん中が糸を横切ると、その糸が1本切れる。全部切れたら、その色は消える。1色消えるたび、輪がひとまわり小さくなる。乱数は最初の向きと速さだけ（SEED）
#   音：空洞のある木（234 の 4）。玉がふち・玉に当たった瞬間に低い1音、糸が切れた瞬間に高い1音。高さは色ごとに決まっていて、和音はカノン進行
#   ループ：勝った玉が糸に引かれてとめ具へもどり、輪が広がり、消えた7色がともって、最初のコマにもどる（中身でつなぐ。encode は NF+1 コマ）
#   python3 tools/itokiri.py [info|stills|all]   LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K, itokiri_sim as S

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow"); SEED = int(os.environ.get("SEED", "285"))
PRM = dict(S.P, L=7, V0=170.0, RMIN=200.0, TMAX=47.0, TAIL=1.6); L = PRM["L"]; NB = S.NB; RB = S.RB; R0 = S.R0
COLS = [(226, 74, 70), (236, 140, 62), (240, 200, 70), (84, 178, 110), (70, 184, 208), (72, 118, 220), (150, 104, 214), (232, 112, 170)]
NAMES = T.tr(["赤", "だいだい", "黄", "緑", "水色", "青", "紫", "もも"], ["RED", "ORANGE", "YELLOW", "GREEN", "CYAN", "BLUE", "PURPLE", "PINK"])
CX, CY = 540.0, 985.0

# ---------- 決まり ----------
RUN = S.run(SEED, PRM); FR = RUN["fr"]; CUTS = RUN["cuts"]; EV = RUN["ev"]; NS = len(FR) - 1; NR = int(2.6 * FPS); NF = NS + NR; DUR = (NF + 1) / FPS
WIN = int(np.nonzero(RUN["alive"])[0][0]) if RUN["alive"].sum() == 1 else 0
DEATH = [(c[0], c[1]) for c in CUTS if c[3] == 0]; ORDER = [i for _, i in DEATH]; SLOT = {i: j for j, i in enumerate(ORDER)}; TD = {i: t for t, i in DEATH}; TL = DEATH[-1][0] if DEATH else 0
P0 = FR[0][0]; UA = np.stack([np.cos(S.ANG), np.sin(S.ANG)], 1)
def _cutinfo():
    out = []
    for t, i, j, left, qx, qy in CUTS:
        p, al, R, lv, v = FR[min(NS, int(t * FPS))]; A = UA[i] * R; ab = p[i] - A; s = float(((np.array([qx, qy]) - A) @ ab) / (ab @ ab + 1e-9)); out.append((t, i, j, left, min(1, max(0, s))))
    return out
CUTI = _cutinfo()
def state(fi):
    """(位置, 光の強さ 0..1, 輪の半径, 糸の本数, 席の濃さ)"""
    if fi >= NF: fi = 0
    if fi <= NS:
        p, al, R, lv, v = FR[fi]; return p, al.astype(np.float32), R, lv, 1.0
    p, al, R, lv, v = FR[NS]; e = T.sstep(0, 1, (fi - NS) / NR); p = p.copy(); g = np.full(NB, T.sstep(.45, 1, e), np.float32); g[WIN] = 1
    Rn = R + (R0 - R) * e; tgt = UA * (Rn - RB); p[WIN] = FR[NS][0][WIN] + (tgt[WIN] - FR[NS][0][WIN]) * e
    for i in range(NB):
        if i != WIN: p[i] = tgt[i]
    lv = np.full(NB, L); lv[WIN] = min(L, FR[NS][3][WIN] + int((L - FR[NS][3][WIN]) * min(1, e * 1.25) + .001)); return p, g, Rn, lv, 1 - T.sstep(.1, .6, e)

# ---------- 絵 ----------
X0, X1, Y0, Y1 = 60, 1020, int(CY) - 480, int(CY) + 480; RW_, RH_ = X1 - X0, Y1 - Y0
def _noise(shape, sig, seed): return cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, shape).astype(np.float32), (0, 0), sig)
def make_bgs():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); n1 = _noise((H, W), 1.2, 1); n2 = _noise((H, W), 40, 2); n2 /= np.abs(n2).max(); fib = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=14, sigmaY=.8)
    vig = 1 - .30 * np.clip((np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2) - .5) / .6, 0, 1) ** 2
    out = np.array([44, 34, 30], np.float32) / 255 * (1 + .10 * n2 + .05 * n1 / n1.std() + .05 * fib / fib.std())[..., None] * vig[..., None]
    flo = np.array([70, 55, 46], np.float32) / 255 * (1 + .08 * n2 + .07 * n1 / n1.std())[..., None]
    return np.clip(out, 0, 1).astype(np.float32), np.clip(flo, 0, 1).astype(np.float32)
PAPER, FLOOR = make_bgs()
_yy, _xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32); DD = np.sqrt((_xx - CX) ** 2 + (_yy - CY) ** 2) + 1e-6; UX, UY = (_xx - CX) / DD, (_yy - CY) / DD; TH_ = np.arctan2(_yy - CY, _xx - CX)
GRAIN_ = (1 + .07 * np.sin(TH_ * 61 + 3 * np.sin(TH_ * 7)) + .04 * np.sin(TH_ * 173)).astype(np.float32); HW = 22.0; WOODC = np.array([176, 124, 74], np.float32) / 255
def zoom(R): return (R0 / R) ** .75                                   # 輪が小さくなるほど、カメラが寄る（輪の中の決まりは変わらない）
def draw_arena(buf, R):
    reg = buf[Y0:Y1, X0:X1]; ins = np.clip(R - DD + .5, 0, 1)[..., None]; ao = (1 - .42 * np.exp(-np.clip(R - DD, 0, None) / 30))[..., None]
    reg[:] = reg * (1 - ins) + FLOOR[Y0:Y1, X0:X1] * ao * ins
    sh = np.clip(1 - (DD - R - HW) / 26, 0, 1) * np.clip(DD - R - HW + 1, 0, 1); reg *= (1 - .30 * sh ** 2)[..., None]                # 輪が紙に落とす影
    s = (DD - R) / HW; m = np.clip(DD - R + .5, 0, 1) * np.clip(R + HW - DD + .5, 0, 1); nr = np.clip(2 * s - 1, -1, 1); nz = np.sqrt(1 - nr * nr)
    lam = np.clip(nr * (UX * T.LIGHT[0] + UY * T.LIGHT[1]) + nz * T.LIGHT[2], 0, 1); col = WOODC[None, None, :] * ((.34 + .80 * lam) * GRAIN_)[..., None] + (lam ** 26 * .16)[..., None]
    reg[:] = reg * (1 - m[..., None]) + np.clip(col, 0, 1) * m[..., None]
def glowball(col, r, ss=4):
    """光る玉（楽譜の型と同じ考え：うすい色の玉 ＋ 白い芯）。RGBA 0..1"""
    Rr = r * ss; s = int(2 * Rr + 6 * ss); yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); c0 = (s - 1) / 2; X = (xx - c0) / Rr; Y = (yy - c0) / Rr; d = np.sqrt(X * X + Y * Y); a = np.clip((1 - d) * Rr + .5, 0, 1)
    c = np.asarray(col, np.float32) / 255; body = (c * .55 + .45)[None, None, :] * (1 - .30 * d ** 2.2)[..., None] + (c * .25)[None, None, :] * (d ** 3)[..., None]
    core = np.exp(-(((X + .16) ** 2 + (Y + .18) ** 2) / .20) ** 1.6)[..., None]; rgb = np.clip(body * (1 - core) + np.array([1, 1, .96], np.float32) * core, 0, 1) * a[..., None]
    k = s // ss; rgb = cv2.resize(rgb, (k, k), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (k, k), interpolation=cv2.INTER_AREA); return np.dstack([rgb / np.maximum(a, 1e-4)[..., None], a]).astype(np.float32)
_gb = {}
def GBZ(i, Z):
    k = (i, round(RB * Z * 2) / 2)
    if k not in _gb: _gb[k] = glowball(COLS[i], k[1])
    return _gb[k]
DIM = [T.sprite(tuple(int(v * .62 + 18) for v in c), 22) for c in COLS]; PEG = [T.sprite(c, 9) for c in COLS]; PEGD = [T.sprite(tuple(int(v * .35 + 20) for v in c), 9) for c in COLS]
SEAT = T.ring((120, 100, 86), 27, 1.6); GL_S, GL_M, GL_B = T.glow(9), T.glow(20), T.glow(58)
def shadow(buf, x, y, k=.32):
    g = GL_M; h, w = g.shape; x0, y0 = int(round(x + 7 - w / 2)), int(round(y + 10 - h / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb > xa and yb > ya: buf[ya:yb, xa:xb] *= (1 - k * g[ya - y0:yb - y0, xa - x0:xb - x0, None])
TX0, TY, TDX = 540 - 3 * 100, 1585, 100
SSL = 2
def make_frame(fi):
    if fi >= NF: fi = 0
    t = fi / FPS; p, g, R, lv, seat_al = state(fi); Z = zoom(R); buf = PAPER.copy(); draw_arena(buf, R * Z)
    P_ = p * Z + np.array([CX, CY]); A_ = UA * (R * Z + 2) + np.array([CX, CY]); C_ = np.array([CX, CY])
    lay = np.zeros((RH_ * SSL, RW_ * SSL, 3), np.uint8)
    def LP(x, y): return (int(round((x - X0) * SSL * 16)), int(round((y - Y0) * SSL * 16)))
    # 糸（L 本より。切れたばかりの糸はふるえる）
    for i in range(NB):
        if g[i] <= 0 or lv[i] <= 0: continue
        a, b = A_[i], P_[i]; d = b - a; ln = float(np.hypot(*d))
        if ln < 2: continue
        n = np.array([-d[1], d[0]]) / ln; amp = 0.0
        for tc, ci, cj, left, s in CUTI:
            if ci == i and 0 <= t - tc < .6: amp += 10 * Z * math.exp(-(t - tc) / .18) * math.cos(2 * math.pi * 8 * (t - tc))
        col = tuple(int(v * (.50 + .30 * g[i])) for v in COLS[i]); k_ = int(lv[i]); ss_ = np.linspace(0, 1, 13)
        for k in range(k_):
            off = (k - (k_ - 1) / 2) * 4.2 * Z ** .6; pts = np.array([LP(*(a + d * s + n * (off + amp * math.sin(math.pi * s)))) for s in ss_], np.int32)
            cv2.polylines(lay, [pts], False, col, 3, cv2.LINE_AA, 4)
    # 切れた糸がちぢむ・火花
    flashes = []
    for tc, ci, cj, left, s in CUTI:
        dt = t - tc
        if not (0 <= dt < .45) or fi > NS: continue
        a, b = A_[ci], P_[ci]; q = a + (b - a) * s; e = min(1, dt / .30); col = tuple(int((v * .45 + 140) * (1 - e) ** .7) for v in COLS[ci])
        if e < 1:
            cv2.line(lay, LP(*a), LP(*(q + (a - q) * e)), col, 3, cv2.LINE_AA, 4); cv2.line(lay, LP(*(q + (b - q) * e)), LP(*b), col, 3, cv2.LINE_AA, 4)
        rs = np.random.default_rng(int(tc * 1000) + ci)
        for _ in range(14):
            an = rs.uniform(0, 2 * math.pi); sp = rs.uniform(70, 260); rr = RB * Z * .9 + sp * Z * dt * (1 - dt); x, y = q[0] + math.cos(an) * rr, q[1] + math.sin(an) * rr; al = (1 - dt / .45) ** 1.5
            cv2.circle(lay, LP(x, y), int(16 * SSL * rs.uniform(1.4, 2.8)), tuple(int((v * .5 + 128) * al) for v in COLS[ci]), -1, cv2.LINE_AA, 4)
        if dt < .26: flashes.append((q, ci, (1 - dt / .26) ** 1.5))
    # 玉のうしろのきらきら
    for i in range(NB):
        if g[i] <= 0 or fi > NS: continue
        for k in range(1, 16):
            fe = (fi // 3 - k) * 3
            if fe < 0 or not FR[fe][1][i]: continue
            rs = np.random.default_rng(i * 100003 + fe); jx, jy = rs.uniform(-13, 13, 2) * Z; age = (fi - fe) / 48; tw = .45 + .55 * math.sin(t * 17 + rs.uniform(0, 6.28)) ** 2; al = (1 - age) * tw * g[i]
            if al <= .03: continue
            q = FR[fe][0][i] * Z + np.array([CX + jx, CY + jy + 10 * age]); cv2.circle(lay, LP(*q), int(16 * SSL * rs.uniform(.9, 1.9)), tuple(int((v * .6 + 100) * al) for v in COLS[i]), -1, cv2.LINE_AA, 4)
    thr = cv2.resize(lay, (RW_, RH_), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; gl = cv2.GaussianBlur(thr, (0, 0), 5) * .55
    reg = buf[Y0:Y1, X0:X1]; reg[:] = 1 - (1 - reg) * (1 - np.clip(thr + gl, 0, 1))
    # とめ具
    for i in range(NB): T.blit(buf, PEG[i] if (g[i] > 0 and lv[i] > 0) else PEGD[i], A_[i][0] + UA[i][0] * 2, A_[i][1] + UA[i][1] * 2)
    # 玉（糸が細いほど、光が弱い）
    for i in range(NB):
        if g[i] <= 0: continue
        x, y = P_[i]; pw = (.42 + .58 * lv[i] / L) * g[i]
        if fi > TL * FPS + 6 and i == WIN and fi <= NS: pw *= 1.2
        shadow(buf, x, y, .30 * g[i]); T.add_glow(buf, GL_B, x, y, COLS[i], .50 * pw); T.add_glow(buf, GL_M, x, y, COLS[i], .75 * pw); T.blit(buf, GBZ(i, Z), x, y, g[i])
    for q, ci, a_ in flashes: T.add_glow(buf, GL_B, q[0], q[1], tuple(v * .5 + 127 for v in COLS[ci]), .55 * a_); T.add_glow(buf, GL_M, q[0], q[1], (255, 250, 235), .85 * a_)
    # 消えた玉：光が消えて、下の席へ
    for j in range(NB - 1):
        T.blit(buf, SEAT, TX0 + j * TDX, TY, .9)
    for i, td in TD.items():
        dt = t - td
        if dt < 0: continue
        pd, _, _, _, vd = FR[min(NS, int(td * FPS))]; x0, y0 = pd[i][0] * Z + CX, pd[i][1] * Z + CY; sx, sy = TX0 + SLOT[i] * TDX, TY
        if dt < .35: a_ = 1 - dt / .35; T.add_glow(buf, GL_M, x0, y0, COLS[i], .6 * a_); T.blit(buf, GBZ(i, Z), x0, y0, a_)
        e = T.sstep(.15, 1.0, dt); x, y = x0 + (sx - x0) * e, y0 + (sy - y0) * e
        T.blit(buf, DIM[i], x, y, min(1, dt / .25) * seat_al)
    def draw(d):
        T.fit_text(d, (W / 2, 250), T.tr("最後まで光っているのは、どの色？", "Which color stays lit to the end?"), 58, 840, (255, 226, 122, 255))
        T.fit_text(d, (W / 2, 332), T.tr("横切られるたび、糸が1本切れる", "Each crossing cuts one strand"), 42, 840, (244, 236, 222, 255), bold=False)
        d.text((TX0 - 30, TY - 62), T.tr("消えた順", "OUT, IN ORDER"), font=T.fnt(28, False), fill=(190, 172, 152, 255), anchor="lm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

# ---------- 音 ----------
def audio(path):
    au = T.Audio(DUR, mat=MAT); n = 0
    def tone(t, i, lo, hi): ts = K.canon_tones(au.chord_index(t), lo, hi); return ts[int(min(.999, (i + .5) / NB) * len(ts))]
    for t, kind, i, j, st in EV:
        if t > NS / FPS: continue
        ii = i if kind == 0 else min(i, j); au.note(t, tone(t, ii, 50, 71), vel=float(np.clip(.22 + .30 * st / PRM["V0"], .2, .6)), pan=.2 + .6 * i / (NB - 1)); n += 1
    for t, i, j, left, qx, qy in CUTS: au.note(t, tone(t, i, 69, 90), vel=1.0 if left == 0 else .72, pan=.2 + .6 * i / (NB - 1)); n += 1
    au.write(path); return n

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_itokiri", exist_ok=True)
    if cmd == "info":
        print("長さ %.2f 秒／糸切り %d 回／当たり %d 回／最初の糸切り %.2f 秒" % (DUR, len(CUTS), len(EV), CUTS[0][0])); print("消えた順", [(round(t, 1), NAMES[i]) for t, i in DEATH], "／残った", NAMES[WIN], "糸", int(FR[NS][3][WIN]), "本")
        ts = np.array([c[0] for c in CUTS] + [e[0] for e in EV]); print("1秒ごとの音の数", list(np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]))
        d2 = DEATH[-2][0]; print("一騎打ち", [(round(c[0], 1), NAMES[c[1]], c[3]) for c in CUTS if c[0] > d2]); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 1.5, 6, DUR * .5, TL - .5, TL + .3, DUR - 1.2, DUR - .02]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_itokiri/s_{T.LANG}_{x:05.2f}.jpg", quality=92)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/itokiri1_{T.LANG}.mp4"; wav = f"build_itokiri/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round(DUR, 2), "秒")
