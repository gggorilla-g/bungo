# kennobi.py — 当てるたび、剣がのびる決闘。木の輪の中に、剣が1本ずつ生えた光る玉が2つ。先に0になるのは、赤？青？（縦のショート）
#   候補の一覧 R（探す係 12/1：長尺 FaG_S8eEdQY の1本目。赤と青の玉が数字と剣を持ち、当てると相手の数字がへり、自分の剣がのびる。この型だけの再生数は不明）
#   まねたのは仕組み（当てると相手の数字がへる・自分の剣がのびる・2色の決闘）。参考のコマは見ていない（作る係は Chrome なし。探す係のメモの記述から）
#   自前の所：数字は 12 から 1 ずつ。玉と剣は1つのかたまり（剛体。pymunk）で、剣は長いほど重く、回るのがおそくなる。下に「当てた順」の記録。木の輪・光る玉・面のある剣
#   決まり（tools/kennobi_sim.py。数だけで先に全部決める）：重力なし・まさつなし・はね返り1。剣が相手の玉に当たるたび、相手は −1、当てた方の剣が +12。
#           乱数は最初の向きだけ（SEED。400通りから、逆転の回数と最後の差で選んだ）
#   音：空洞のある木（234 の 4）。当たった瞬間だけ。剣が玉に当たる＝高い音（数字がへるほど高い）／剣どうし＝中くらい／ふちに当たる＝低く小さい。和音はカノン進行
#   ループ：決着のあと、勝った玉が最初の場所へもどり、剣がちぢみ、消えた玉がともって、数字が 12 にもどる（中身でつなぐ。encode は NF+1 コマ）
#   python3 tools/kennobi.py [info|stills|all]   LANG_OUT=en で英語
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, kalimba as K, kennobi_sim as S

W, H, FPS, SR = T.W, T.H, T.FPS, T.SR
MAT = os.environ.get("MAT", "hollow"); SEED = int(os.environ.get("SEED", "376"))
PRM = dict(S.P); HP0 = PRM["HP"]; L0 = PRM["L0"]; RBS = PRM["RB"]; RA = 440.0; Z = RA / PRM["R0"]; RB = RBS * Z
COLS = [(228, 86, 72), (74, 130, 224)]; NAMES = T.tr(["赤", "青"], ["RED", "BLUE"])
CX, CY = 540.0, 985.0; C_ = np.array([CX, CY])

# ---------- 決まり ----------
RUN = S.run(SEED, PRM); FR = RUN["fr"]; HITS = RUN["hits"]; EV = RUN["ev"]; NS = len(FR) - 1; NR = int(2.6 * FPS); NF = NS + NR; DUR = (NF + 1) / FPS
LOSER = RUN["loser"]; WIN = 1 - LOSER; TEND = RUN["tend"]; NHIT = len(HITS)
def state(fi, sub=0.0):
    """(位置 2x2（画面）, 角度 2, 剣の長さ 2（画面）, 数字 2, 光 2, 記録の濃さ)。sub はコマの中の位置（0..1）"""
    if fi >= NF: fi, sub = 0, 0.0
    if fi <= NS:
        p, a, L, hp = FR[fi]
        if sub > 0 and fi < NS: p2, a2, _, _ = FR[fi + 1]; p = p + (p2 - p) * sub; a = a + (a2 - a) * sub
        g = np.ones(2, np.float32)
        if hp[LOSER] <= 0: g[LOSER] = max(0.0, 1 - (fi / FPS - TEND) / .4)
        return p * Z + C_, a, L * Z, hp, g, 1.0
    pe, ae, Le, hpe = FR[NS]; p0, a0, _, _ = FR[0]; e = T.sstep(0, 1, (fi + sub - NS) / NR); p = pe + (p0 - pe) * e
    at = a0 + 2 * math.pi * np.round((ae - a0) / (2 * math.pi)); a = ae + (at - ae) * e; L = Le + (L0 - Le) * e; L[LOSER] = L0 * T.sstep(.25, 1, e)
    hp = np.array([min(HP0, int(hpe[i] + (HP0 - hpe[i]) * min(1, e * 1.2) + .001)) for i in range(2)]); g = np.ones(2, np.float32); g[LOSER] = T.sstep(.2, .9, e)
    return p * Z + C_, a, L * Z, hp, g, 1 - T.sstep(.1, .7, e)

# ---------- 絵 ----------
X0, X1, Y0, Y1 = 60, 1020, int(CY) - 480, int(CY) + 480; RW_, RH_ = X1 - X0, Y1 - Y0
def _noise(shape, sig, seed): return cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, shape).astype(np.float32), (0, 0), sig)
def make_bgs():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); n1 = _noise((H, W), 1.2, 1); n2 = _noise((H, W), 40, 2); n2 /= np.abs(n2).max(); fib = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=14, sigmaY=.8)
    vig = 1 - .30 * np.clip((np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2) - .5) / .6, 0, 1) ** 2
    out = np.array([40, 33, 34], np.float32) / 255 * (1 + .10 * n2 + .05 * n1 / n1.std() + .05 * fib / fib.std())[..., None] * vig[..., None]
    flo = np.array([66, 54, 48], np.float32) / 255 * (1 + .08 * n2 + .07 * n1 / n1.std())[..., None]
    return np.clip(out, 0, 1).astype(np.float32), np.clip(flo, 0, 1).astype(np.float32)
PAPER, FLOOR = make_bgs()
_yy, _xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32); DD = np.sqrt((_xx - CX) ** 2 + (_yy - CY) ** 2) + 1e-6; UX, UY = (_xx - CX) / DD, (_yy - CY) / DD; TH_ = np.arctan2(_yy - CY, _xx - CX)
GRAIN_ = (1 + .07 * np.sin(TH_ * 61 + 3 * np.sin(TH_ * 7)) + .04 * np.sin(TH_ * 173)).astype(np.float32); HW = 22.0; WOODC = np.array([176, 124, 74], np.float32) / 255
def make_arena():
    buf = PAPER.copy(); R = RA; reg = buf[Y0:Y1, X0:X1]; ins = np.clip(R - DD + .5, 0, 1)[..., None]; ao = (1 - .42 * np.exp(-np.clip(R - DD, 0, None) / 30))[..., None]
    reg[:] = reg * (1 - ins) + FLOOR[Y0:Y1, X0:X1] * ao * ins
    sh = np.clip(1 - (DD - R - HW) / 26, 0, 1) * np.clip(DD - R - HW + 1, 0, 1); reg *= (1 - .30 * sh ** 2)[..., None]
    s = (DD - R) / HW; m = np.clip(DD - R + .5, 0, 1) * np.clip(R + HW - DD + .5, 0, 1); nr = np.clip(2 * s - 1, -1, 1); nz = np.sqrt(1 - nr * nr)
    lam = np.clip(nr * (UX * T.LIGHT[0] + UY * T.LIGHT[1]) + nz * T.LIGHT[2], 0, 1); col = WOODC[None, None, :] * ((.34 + .80 * lam) * GRAIN_)[..., None] + (lam ** 26 * .16)[..., None]
    reg[:] = reg * (1 - m[..., None]) + np.clip(col, 0, 1) * m[..., None]; return buf
ARENA = make_arena()
def glowball(col, r, ss=4):
    """光る玉（楽譜の型と同じ考え：うすい色の玉 ＋ 白い芯）。RGBA 0..1"""
    Rr = r * ss; s = int(2 * Rr + 6 * ss); yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); c0 = (s - 1) / 2; X = (xx - c0) / Rr; Y = (yy - c0) / Rr; d = np.sqrt(X * X + Y * Y); a = np.clip((1 - d) * Rr + .5, 0, 1)
    c = np.asarray(col, np.float32) / 255; body = (c * .55 + .45)[None, None, :] * (1 - .30 * d ** 2.2)[..., None] + (c * .25)[None, None, :] * (d ** 3)[..., None]
    core = np.exp(-(((X + .10) ** 2 + (Y + .12) ** 2) / .30) ** 1.6)[..., None]; rgb = np.clip(body * (1 - core) + np.array([1, 1, .96], np.float32) * core, 0, 1) * a[..., None]
    k = s // ss; rgb = cv2.resize(rgb, (k, k), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (k, k), interpolation=cv2.INTER_AREA); return np.dstack([rgb / np.maximum(a, 1e-4)[..., None], a]).astype(np.float32)
GB = [glowball(c, RB) for c in COLS]; DIM = [T.sprite(tuple(int(v * .42 + 22) for v in c), RB) for c in COLS]
DOT = [T.sprite(c, 11) for c in COLS]; SEAT = T.ring((120, 100, 90), 12, 1.5); GL_S, GL_M, GL_B = T.glow(9), T.glow(22), T.glow(64)
def shadow(buf, x, y, k=.32):
    g = GL_B; h, w = g.shape; x0, y0 = int(round(x + 8 - w / 2)), int(round(y + 12 - h / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb > xa and yb > ya: buf[ya:yb, xa:xb] *= (1 - k * g[ya - y0:yb - y0, xa - x0:xb - x0, None])
SSL = 2; NSUB = 3; BW = 9.5; TIPL = 46.0
def LP(x, y): return (int(round((x - X0) * SSL * 16)), int(round((y - Y0) * SSL * 16)))
def blade(col_lay, msk, sh, c, ang, L, col, fresh, al):
    """面のある剣（左の面は明るく、右の面は暗い）＋つば。sh は影のマスク"""
    if L < RB + 12 or al <= 0: return
    u = np.array([math.cos(ang), math.sin(ang)]); n = np.array([-u[1], u[0]]); b = c + u * (RB * .86); tip = c + u * L; sh_ = tip - u * min(TIPL, L - RB)
    cc = np.asarray(col, np.float32); lit = float(np.clip(-(n @ T.LIGHT[:2]), -1, 1))              # n の向きの面に光が当たる度合い
    base = cc * .50 + 118; f1 = np.clip(base * (1.00 + .22 * lit) + fresh * 60, 0, 255) * al; f2 = np.clip(base * (1.00 - .22 * lit) * .86 + fresh * 60, 0, 255) * al
    P1 = np.array([LP(*b), LP(*(b + n * BW)), LP(*(sh_ + n * BW)), LP(*tip)], np.int32); P2 = np.array([LP(*b), LP(*(b - n * BW)), LP(*(sh_ - n * BW)), LP(*tip)], np.int32)
    full = np.array([LP(*(b + n * BW)), LP(*(sh_ + n * BW)), LP(*tip), LP(*(sh_ - n * BW)), LP(*(b - n * BW))], np.int32); off = np.array([9, 13]) * SSL * 16
    cv2.fillPoly(sh, [full + off], 255, cv2.LINE_AA, 4); cv2.fillPoly(msk, [full], int(255 * al), cv2.LINE_AA, 4)
    cv2.fillPoly(col_lay, [P1], tuple(int(v) for v in f1), cv2.LINE_AA, 4); cv2.fillPoly(col_lay, [P2], tuple(int(v) for v in f2), cv2.LINE_AA, 4)
    cv2.line(col_lay, LP(*b), LP(*tip), tuple(int(min(255, v + 40) * al) for v in f1), 2, cv2.LINE_AA, 4)
    g0, g1 = b + u * 6 + n * 25, b + u * 6 - n * 25                                                # つば（しんちゅう色）
    cv2.line(msk, LP(*g0), LP(*g1), int(255 * al), 9 * SSL, cv2.LINE_AA, 4); cv2.line(col_lay, LP(*g0), LP(*g1), tuple(int(v * al) for v in (150, 112, 62)), 9 * SSL, cv2.LINE_AA, 4)
    cv2.line(col_lay, LP(*(g0 - u * 2.5)), LP(*(g1 - u * 2.5)), tuple(int(v * al) for v in (206, 168, 104)), 2 * SSL, cv2.LINE_AA, 4)
HIT_I = [(h[0], h[1], h[2], h[3], np.array([h[4], h[5]]) * Z + C_) for h in HITS]
TX0, TY, TDX = 540 - 11 * 36, 1560, 36
def tip_of(fi):
    p, a, L, hp, g, _ = state(fi); return [p[i] + np.array([math.cos(a[i]), math.sin(a[i])]) * L[i] for i in range(2)]
def make_frame(fi):
    if fi >= NF: fi = 0
    t = fi / FPS; p, a, L, hp, g, rec_al = state(fi); buf = ARENA.copy(); ret = fi > NS
    # 剣がのびた直後は、白く光る
    fresh = [0.0, 0.0]; popn = [0.0, 0.0]
    for th, at_, df, left, q in HIT_I:
        dt = t - th
        if 0 <= dt < .35 and not ret: fresh[at_] = max(fresh[at_], (1 - dt / .35) ** 1.5); popn[df] = max(popn[df], (1 - dt / .35) ** 2)
    # 剣（1コマの中の動きを平均する）
    acc_c = np.zeros((RH_, RW_, 3), np.float32); acc_m = np.zeros((RH_, RW_), np.float32); acc_s = np.zeros((RH_, RW_), np.float32)
    for k in range(NSUB):
        pk, ak, Lk, _, gk, _ = state(fi, k / NSUB); lay = np.zeros((RH_ * SSL, RW_ * SSL, 3), np.uint8); msk = np.zeros((RH_ * SSL, RW_ * SSL), np.uint8); shm = np.zeros((RH_ * SSL, RW_ * SSL), np.uint8)
        for i in range(2): blade(lay, msk, shm, pk[i], ak[i], Lk[i], COLS[i], fresh[i], float(gk[i]) if (i == LOSER) else 1.0)
        acc_c += cv2.resize(lay, (RW_, RH_), interpolation=cv2.INTER_AREA); acc_m += cv2.resize(msk, (RW_, RH_), interpolation=cv2.INTER_AREA); acc_s += cv2.resize(shm, (RW_, RH_), interpolation=cv2.INTER_AREA)
    acc_c /= NSUB * 255; acc_m /= NSUB * 255; acc_s = cv2.GaussianBlur(acc_s / (NSUB * 255), (0, 0), 7)
    reg = buf[Y0:Y1, X0:X1]; reg *= (1 - .36 * acc_s)[..., None]
    for i in range(2):
        if g[i] > 0: shadow(buf, p[i][0], p[i][1], .34)
    # 剣の先の残像・きらきら・火花（足し算の光）
    thr = np.zeros((RH_, RW_, 3), np.uint8)
    def SP(x, y): return (int(round((x - X0) * 16)), int(round((y - Y0) * 16)))
    if not ret:
        NT = 14; tips = [tip_of(max(0, fi - k)) for k in range(NT + 1)]
        for i in range(2):
            if g[i] < 1 and i == LOSER: continue
            for k in range(NT):
                al = (1 - k / NT) ** 1.6 * .22; cv2.line(thr, SP(*tips[k][i]), SP(*tips[k + 1][i]), tuple(int((v * .7 + 60) * al) for v in COLS[i]), 5, cv2.LINE_AA, 4)
            for k in range(1, 14):
                fe = (fi // 3 - k) * 3
                if fe < 0: continue
                rs = np.random.default_rng(i * 100003 + fe); jx, jy = rs.uniform(-15, 15, 2); age = (fi - fe) / 42; tw = .45 + .55 * math.sin(t * 17 + rs.uniform(0, 6.28)) ** 2; al = (1 - age) * tw * g[i]
                if al <= .03: continue
                q = FR[fe][0][i] * Z + C_ + np.array([jx, jy + 10 * age]); cv2.circle(thr, SP(*q), int(16 * rs.uniform(1.8, 3.4)), tuple(int((v * .6 + 100) * al) for v in COLS[i]), -1, cv2.LINE_AA, 4)
    flashes = []
    for th, at_, df, left, q in HIT_I:
        dt = t - th
        if not (0 <= dt < .45) or ret: continue
        rs = np.random.default_rng(int(th * 1000) + at_)
        for _ in range(16):
            an = rs.uniform(0, 2 * math.pi); sp = rs.uniform(90, 330); rr = 8 + sp * dt * (1 - dt * .9); x, y = q[0] + math.cos(an) * rr, q[1] + math.sin(an) * rr; al = (1 - dt / .45) ** 1.5
            cv2.circle(thr, SP(x, y), int(16 * rs.uniform(2.4, 4.6)), tuple(int((v * .45 + 140) * al) for v in COLS[at_]), -1, cv2.LINE_AA, 4)
        if dt < .26: flashes.append((q, at_, (1 - dt / .26) ** 1.5))
    thf = thr.astype(np.float32) / 255; thf = thf + cv2.GaussianBlur(thf, (0, 0), 5) * .6
    reg[:] = reg * (1 - acc_m[..., None]) + acc_c                                              # 剣をのせる
    reg[:] = 1 - (1 - reg) * (1 - np.clip(thf, 0, 1))
    # 玉（数字がへるほど、光が弱い）
    for i in range(2):
        x, y = p[i]; pw = (.40 + .60 * hp[i] / HP0) * g[i] * (1 + .5 * popn[i])
        if g[i] < 1: T.blit(buf, DIM[i], x, y, 1 - g[i])
        if g[i] > 0: T.add_glow(buf, GL_B, x, y, COLS[i], .46 * pw); T.add_glow(buf, GL_M, x, y, COLS[i], .70 * pw); T.blit(buf, GB[i], x, y, float(g[i]))
    for q, ci, a_ in flashes: T.add_glow(buf, GL_B, q[0], q[1], tuple(v * .5 + 127 for v in COLS[ci]), .50 * a_); T.add_glow(buf, GL_M, q[0], q[1], (255, 250, 235), .80 * a_)
    # 当てた順の記録
    for j in range(2 * HP0 - 1): T.blit(buf, SEAT, TX0 + j * TDX, TY, .8)
    for j, (th, at_, df, left, q) in enumerate(HIT_I):
        dt = t - th
        if dt < 0 and not ret: continue
        e = T.sstep(0, .35, dt) if not ret else 1.0; x, y = q[0] + (TX0 + j * TDX - q[0]) * e, q[1] + (TY - q[1]) * e; T.blit(buf, DOT[at_], x, y, (min(1, dt / .1) if not ret else 1.0) * rec_al)
    def draw(d):
        T.fit_text(d, (W / 2, 250), T.tr("先に0になるのは、赤？青？", "Red or Blue: who hits 0 first?"), 60, 840, (255, 226, 122, 255))
        T.fit_text(d, (W / 2, 332), T.tr("当てたほうの剣が、のびる", "Land a hit, and your sword grows"), 42, 840, (244, 236, 222, 255), bold=False)
        d.text((TX0 - 12, TY - 50), T.tr("当てた順", "HITS, IN ORDER"), font=T.fnt(28, False), fill=(190, 172, 152, 255), anchor="lm")
        for i in range(2):
            x, y = p[i]; sz = int(54 * (1 + .45 * popn[i])); dark = tuple(int(v * .22 + 12) for v in COLS[i])
            if g[i] > .5: d.text((x, y - 2), str(int(hp[i])), font=T.fnt(sz), fill=dark + (int(255 * g[i]),), anchor="mm", stroke_width=3, stroke_fill=(255, 250, 240, int(170 * g[i])))
            else: d.text((x, y - 2), str(int(hp[i])), font=T.fnt(sz), fill=(210, 200, 190, int(255 * (1 - g[i]))), anchor="mm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)

# ---------- 音 ----------
def audio(path):
    au = T.Audio(DUR, mat=MAT); n = 0; IMP = np.array([e[4] for e in EV]); iq = float(np.percentile(IMP, 90)) + 1e-6
    def tone(t, u, lo, hi): ts = K.canon_tones(au.chord_index(t), lo, hi); return ts[int(min(.999, max(0, u)) * len(ts))]
    def pan(q): return float(np.clip(.5 + .4 * q[0] / PRM["R0"], .1, .9))
    for t, kind, i, j, imp, q in EV:
        if t > TEND + PRM["TAIL"]: continue
        s = min(1.0, imp / iq); u = .5 + .45 * q[0] / PRM["R0"]
        if kind == "clash": au.note(t, tone(t, u, 62, 79), vel=.34 + .22 * s, pan=pan(q))
        elif kind == "bb": au.note(t, tone(t, u, 50, 66), vel=.34 + .22 * s, pan=pan(q))
        elif kind == "bw": au.note(t, tone(t, u, 50, 66), vel=.18 + .22 * s, pan=pan(q))
        else: au.note(t, tone(t, u, 57, 72), vel=.12 + .16 * s, pan=pan(q))
        n += 1
    for t, at_, df, left, qx, qy in HITS: au.note(t, tone(t, .25 + .75 * (1 - left / HP0), 69, 91), vel=1.0 if left == 0 else .80, pan=pan((qx, qy))); n += 1
    au.write(path); return n

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"; os.makedirs("build_kennobi", exist_ok=True)
    if cmd == "info":
        print("長さ %.2f 秒／当たり（数字がへる） %d 回／決着 %.2f 秒／勝ち %s 残り %d／ほかの当たり %d 回" % (DUR, NHIT, TEND, NAMES[WIN], FR[NS][3][WIN], len(EV)))
        print("流れ", [(round(h[0], 1), NAMES[h[1]], "→", int(h[3])) for h in HITS]); print("剣の長さ（最後）", FR[NS][2])
        ts = np.array([h[0] for h in HITS] + [e[0] for e in EV]); print("1秒ごとの音の数", list(map(int, np.histogram(ts, bins=np.arange(0, DUR + 1, 1.0))[0]))); sys.exit()
    if cmd == "stills":
        secs = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.0, 2.05, 12, DUR * .5, TEND - 2, TEND + .1, DUR - 1.2, DUR - .02]
        for x in secs: Image.fromarray(make_frame(int(x * FPS))).save(f"build_kennobi/s_{T.LANG}_{x:05.2f}.jpg", quality=92)
        print("ok"); sys.exit()
    os.makedirs("output", exist_ok=True); out = f"output/kennobi1_{T.LANG}.mp4"; wav = f"build_kennobi/a_{T.LANG}.wav"; print("音", audio(wav)); T.encode(NF + 1, make_frame, wav, out); print(out, round(DUR, 2), "秒")
