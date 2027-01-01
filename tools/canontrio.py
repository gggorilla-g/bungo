# canontrio.py — まったく同じ坂を3つ縦に並べ、玉を3つ同時に落とすとカノンになる
#   1/1 持ち主「多分同じ旋律をたどってるってのに価値を見出してるので、別々にするなら造形があきらかに同じと視覚的にわからせる必要があるのでは」
#   → canontri.py（3本の坂を1つのすりばちに互い違いに巻いた形。同じ形に見えなかった）をやめ、同じ絵を縦に3つ置く
#   きまり：坂は3つともまったく同じ（同じ絵を縦にずらして置くだけ）。外側の16枚はフェルトを貼った鳴らない板（4分音符16個＝4小節の休み）、その先が木琴80枚
#           玉は3つ同時に落とす。違うのは落とす場所だけ：上＝木琴の1枚め、中＝フェルトの9枚め（2小節ぶん手前）、下＝フェルトの1枚め（4小節ぶん手前）
#           同じ速さ・同じ跳ね方で進むので、2小節ずつおくれて同じ旋律が鳴る＝カノン。鳴らない板は光らない
#   使い方（output/canontrio で）：info / stills <秒,秒> <頭> / audio a.wav / part a b o.mp4（FULL=1 で 1080x1920）
import os, sys, math, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T, chordwood as C, canonroad as R
cv2.setNumThreads(1)
W, H, FPS = 1080, 1920, 60; Q, DL, ONE, NK = R.Q, R.PHR, R.ONE, R.NK; NFELT = 16; RUN = NFELT * Q; TOT = RUN + ONE; PRE, POST = .55, 1.7
TKA = np.concatenate([np.arange(NFELT) * Q, RUN + np.asarray(R.TK)]); DURA = np.concatenate([np.full(NFELT, Q), np.asarray(R.DUR)]); MIDA = [None] * NFELT + list(R.MID); NB = NFELT + NK
VEL, PIT, RIN, HT, RB, G, GAPK = 200., 70., 95., float(os.environ.get('HT', 64)), 17., 2400., 4.; LS = float(os.environ.get('LS', 195)); L0 = float(os.environ.get('L0', 0))   # LS＝小判形のまっすぐな所の半分の長さ。丸い坂3つでは1つが小さすぎたので、横長にして画面の幅を使う
EL = math.radians(float(os.environ.get('EL', 50))); SE, CE = math.sin(EL), math.cos(EL); DD, FF = 2600., 2130.; KS = float(os.environ.get('KS', 1.04)); CX0 = 524.; CY0 = float(os.environ.get('CY0', 380)); PY = int(os.environ.get('PY', 500)); OFFY = [0, PY, 2 * PY]; S0 = KS * FF / DD
LT = VEL * TOT
def _build():   # 小判形のうずまきを内から外へ。弧（半周）の間だけ半径が PIT/2 ずつ増え、まっすぐな所は平行
    P = []; th = 0.
    for k in range(40):
        c = LS if k % 2 == 0 else -LS; a = np.linspace(-np.pi / 2, np.pi / 2, 361)[:-1] + (np.pi if k % 2 else 0); rr = RIN + PIT * (th + np.linspace(0, np.pi, 361)[:-1]) / (2 * np.pi)
        P.append(np.stack([c + rr * np.cos(a), rr * np.sin(a)], 1)); th += np.pi; r1 = RIN + PIT * th / (2 * np.pi); P.append(np.stack([np.linspace(c, -c, 201)[:-1], np.full(200, r1 if k % 2 == 0 else -r1)], 1))
    return np.concatenate(P)
_P = _build(); _CL = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(_P, axis=0).T))]); _t = np.gradient(_P, _CL, axis=0); _t /= np.hypot(_t[:, 0], _t[:, 1])[:, None]; _N = np.stack([_t[:, 1], -_t[:, 0]], 1)   # 外向き
def plan(s, off=0.0):   # s＝坂の上からの道のり。off＝外向きのずれ
    l = L0 + LT - np.asarray(s, float); return -(np.interp(l, _CL, _P[:, 0]) + off * np.interp(l, _CL, _N[:, 0])), np.interp(l, _CL, _P[:, 1]) + off * np.interp(l, _CL, _N[:, 1])   # 左右を返して、落とす場所を画面の左寄りに（右はしはショートのボタンに隠れる）
ROUT = float(np.hypot(*plan(0.)))
def hgt(s): return HT * (1 - np.asarray(s, float) / LT) + 26
def proj(x, y, z): s = KS * FF / (DD - y * SE - z * CE); return CX0 + x * s, CY0 - (y * CE - z * SE) * s, s
PAL = [np.array(c) for c in [(.45, .30, .19), (.76, .58, .39), (.55, .38, .24), (.84, .71, .52), (.66, .47, .30), (.91, .82, .65)]]; LIGHT = np.array([-.55, .83])
FELT = [np.array((.15, .27, .20)), np.array((.115, .21, .155))]; FSIDE = np.array((.36, .24, .15))
def make(sa, sb, f0, f1, full, hw, tone, seed, felt=None):
    ss = np.linspace(sa, sb, max(2, int((sb - sa) / 12) + 2)); n = len(ss); tone = np.asarray(tone, np.float32); hh = hgt(ss)
    Lx, Lz = plan(ss, hw); Rx, Rz = plan(ss, -hw); ox = np.concatenate([Lx, Rx[::-1]]); oz = np.concatenate([Lz, Rz[::-1]]); oh = np.concatenate([hh, hh[::-1]])
    tx, ty, _ = proj(ox, oh, oz); bx, by, _ = proj(ox, 0 * oh, oz); x0 = int(math.floor(min(tx.min(), bx.min()))) - 2; y0 = int(math.floor(min(ty.min(), by.min()))) - 2; x1 = int(math.ceil(max(tx.max(), bx.max()))) + 3; y1 = int(math.ceil(max(ty.max(), by.max()))) + 3
    w2, h2 = (x1 - x0) * 2, (y1 - y0) * 2; img = np.zeros((h2, w2, 4), np.float32); P = lambda X, Y: np.stack([(X - x0) * 2, (Y - y0) * 2], -1); tp, bp = P(tx, ty), P(bx, by); m = len(ox); walls = []
    for i in range(m):
        if (i == n - 1 and f1 < 1 - 1e-6) or (i == m - 1 and f0 > 1e-6): continue
        j = (i + 1) % m; ex, ez = ox[j] - ox[i], oz[j] - oz[i]; nn = np.array([ez, -ex]) / max(1e-6, math.hypot(ex, ez)); cxm, czm = (ox[i] + ox[j]) / 2, (oz[i] + oz[j]) / 2
        if nn[0] * (cxm - ox.mean()) + nn[1] * (czm - oz.mean()) < 0: nn = -nn
        if nn[0] * -cxm + nn[1] * (DD * CE - czm) <= 0: continue   # カメラから見えない向きの壁は描かない（遠近のかたむきで、となりの板の上にくさび形にはみ出すため）
        walls.append((czm, i, j, .30 + .26 * max(0, float(nn @ LIGHT)) + .10 * max(0, nn[1])))
    for czm, i, j, sh in sorted(walls):
        q = np.round(np.array([tp[i], tp[j], bp[j], bp[i]]) * 16).astype(np.int32); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, q, 255, cv2.LINE_8, 4)
        yy = np.arange(h2, dtype=np.float32)[:, None]; ytop = min(tp[i][1], tp[j][1]); ybot = max(bp[i][1], bp[j][1]); gr = 1 - .55 * np.clip((yy - ytop) / max(1, ybot - ytop), 0, 1) ** .8; f = mk > 0
        img[..., :3] = np.where(f[..., None], tone * sh * gr[..., None], img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3])
    bd = T.wood_stack(max(8, int(hw * 2)), max(8, int(full)), 1, seed=seed, gap=0, tones=(tone, tone * .90))
    if felt is not None: g = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, bd.shape[:2]).astype(np.float32), (0, 0), 1.3); bd = np.concatenate([np.asarray(felt, np.float32) * (1 + .16 * g[..., None]), np.ones(bd.shape[:2] + (1,), np.float32)], -1)
    h0 = bd.shape[0]; bd = bd[int(h0 * f0):max(int(h0 * f0) + 2, int(h0 * f1))]; bd = (bd[..., :3] * bd[..., 3:4] + tone * .9 * (1 - bd[..., 3:4])).astype(np.float32); bh, bw = bd.shape[:2]; top = np.zeros((h2, w2), np.float32)
    for i in range(n - 1):
        ya, yb = bh * i / (n - 1), bh * (i + 1) / (n - 1); src = np.float32([[0, ya], [bw, ya], [bw, yb], [0, yb]]); dst = np.float32([tp[i], tp[m - 1 - i], tp[m - 2 - i], tp[i + 1]])
        wp = cv2.warpPerspective(bd, cv2.getPerspectiveTransform(src, dst), (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); mk = np.zeros((h2, w2), np.uint8); cv2.fillConvexPoly(mk, np.round(dst * 16).astype(np.int32), 255, cv2.LINE_8, 4); f = mk > 0
        img[..., :3] = np.where(f[..., None], wp, img[..., :3]); img[..., 3] = np.where(f, 1, img[..., 3]); top = np.where(f, 1, top)
    img[..., :3] *= img[..., 3:4]; return float(plan((sa + sb) / 2)[1]), x0, y0, cv2.resize(img, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA), cv2.resize(top, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA)
TR = []   # 1つの坂の絵（奥から順）。(z, x0, y0, 絵, 上面, 板の番号, 板のまん中の小片か)。3つの坂はこの同じ絵を縦にずらして描く
for i in range(NB):
    sa, sb = VEL * TKA[i], VEL * TKA[i + 1] - GAPK; n = max(1, int(math.ceil((sb - sa) / 30)))
    if MIDA[i] is None: hw, tone, felt = 30., FSIDE, FELT[(i // 8) % 2]
    else: u = min(1, max(0, (MIDA[i] - 55) / 31)); hw, tone, felt = 31 * 2 ** (-(MIDA[i] - 71) / 120.0), PAL[int((TKA[i] - RUN) / DL + 1e-6) % len(PAL)] * (.88 + .16 * u), None
    for j in range(n): TR.append(make(sa + (sb - sa) * j / n, sa + (sb - sa) * (j + 1) / n, j / n, (j + 1) / n, sb - sa, hw, tone, 200 + i, felt) + (i, j == n // 2))
TR.sort(key=lambda q: q[0])
SKA = VEL * TKA[:NB] + (VEL * DURA - GAPK) / 2; PKA = np.stack([*plan(SKA), hgt(SKA)], 1)   # 板のまん中＝着地する点（x, z, 高さ）
VX = (PKA[-1, :2] - PKA[-2, :2]) / DURA[-2]; DIR = np.array([np.clip(PKA[-1, 0], -LS, LS), 0.]) - PKA[-1, :2]; DIR /= np.hypot(*DIR); VOUT = DIR * np.hypot(*VX) * 1.15; I0 = [NFELT, NFELT // 2, 0]   # 落とす板：上・中・下
BCOL = [C.col(0), C.col(4.5), C.col(9)]; SPR = [T.sprite(c, 26) for c in BCOL]; GL = T.glow(22)
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); _pool = np.max([np.clip(1.08 - np.hypot((xx_ - CX0) / 900, (yy_ - CY0 - o) / 400), .20, 1) ** 1.7 for o in OFFY], 0); BG = (np.array([.17, .115, .08], np.float32) * _pool[..., None]).astype(np.float32)
_h = np.stack([(lambda q: (q[0], q[1]))(proj((LS if math.cos(a) >= 0 else -LS) + (RIN - 38) * math.cos(a), 0, (RIN - 38) * math.sin(a))) for a in np.linspace(-math.pi / 2, 1.5 * math.pi, 73)[:-1]])
for o in OFFY: _m = np.zeros((H, W), np.uint8); cv2.fillPoly(_m, [np.round((_h + [0, o]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); _m = cv2.GaussianBlur(_m.astype(np.float32) / 255, (0, 0), 2)[..., None]; BG = BG * (1 - _m) + np.array([.012, .008, .006], np.float32) * _m   # まん中の穴
def over(buf, x0, y0, p):
    h, w = p.shape[:2]; a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if c > a and d > b: s = p[b - y0:d - y0, a - x0:c - x0]; q = buf[b:d, a:c]; q *= 1 - s[..., 3:4]; q += s[..., :3]
def ball(t, b):   # t＝3つ同時に着地した瞬間から。(x, 玉の底の高さ, z, 濃さ, 着地からの秒, 影を落とす高さ)。板から板へ、同じ重力の放物線で跳ぶ（フェルトの上も同じ）
    i0 = I0[b]; u = t + TKA[i0]
    if t < 0: return PKA[i0, 0], PKA[i0, 2] + .5 * G * t * t, PKA[i0, 1], 1.0, 9.0, PKA[i0, 2]
    j = min(NB - 1, int(np.searchsorted(TKA, u + 1e-9, "right")) - 1); e = u - TKA[j]
    if j == NB - 1:   # 最後の板から、まん中の穴へ跳んで落ちる
        x, z = PKA[j, :2] + VOUT * e; y = PKA[j, 2] + .5 * G * .15 * e - .5 * G * e * e; return x, y, z, max(0.0, min(1, (y + 60) / 50)), e, None
    D = DURA[j]; q = PKA[j] + (PKA[j + 1] - PKA[j]) * (e / D); return q[0], q[2] + .5 * G * e * (D - e), q[1], 1.0, e, q[2]
def dips(u, i0):   # 板のしずみ（ばね）。当たった板が沈んでゆれ戻り、となりの板にも少し遅れて伝わる
    e = u - TKA[:NB]; e[:i0] = -9; d = np.zeros(NB)
    for j in range(-7, 8):
        e2 = e - .042 * abs(j); v = np.where((e2 >= 0) & (e2 < .9), 13 * .56 ** abs(j) * np.exp(-np.maximum(e2, 0) / .13) * np.cos(2 * np.pi * e2 / .26), 0)
        d += v if j == 0 else (np.concatenate([np.zeros(j), v[:-j]]) if j > 0 else np.concatenate([v[-j:], np.zeros(-j)]))
    return d
def frame(fi):
    t = fi / FPS - PRE; buf = BG.copy()
    for b in range(3):
        oy = OFFY[b]; i0 = I0[b]; u = t + TKA[i0]; B = ball(t, b); dp = dips(u, i0) if t >= 0 else np.zeros(NB); ee = u - TKA[:NB]; c = np.array(BCOL[b], np.float32) / 255; drawn = B[3] <= 0
        def put():
            x, y, z, al, e, gh = B; X, Y, s = proj(x, y + RB, z); Y += oy
            if gh is not None: gx, gy, gs = proj(x, gh, z); hh = max(0, y - gh); R.shade(buf, gx + 3 + hh * .06, gy + oy + 2, (12 + hh * .09) * gs, .46 / (1 + hh / 45))
            sz = max(4, int(round(SPR[b].shape[0] * s * RB / 26))); sp = cv2.resize(SPR[b], (sz, sz), interpolation=cv2.INTER_AREA)
            if e < .2: k = 1 - .17 * math.exp(-e / .045); sp = C.squash(sp, k); Y += sz * (1 - k) * .3
            T.blit(buf, sp, X, Y, al)
        for cz, x0, y0, p, tm, i, mid in TR:
            if not drawn and cz > B[2] + 26: put(); drawn = True
            y0 += oy; dy = dp[i] * CE * S0
            if abs(dy) > .03: iy = int(math.floor(dy)); M = np.float32([[1, 0, 0], [0, 1, dy - iy]]); y0 += iy; h, w = tm.shape; p = cv2.warpAffine(p, M, (w, h + 1)); tm = cv2.warpAffine(tm, M, (w, h + 1))
            over(buf, x0, y0, p)
            if i >= NFELT and i >= i0 and 0 <= ee[i] < .7:   # 鳴った板だけ、玉の色に光る
                v = .46 * math.exp(-ee[i] / .2); h, w = tm.shape; ya, xa = max(0, y0), max(0, x0); r = buf[ya:y0 + h, xa:x0 + w]; mm = tm[ya - y0:, xa - x0:][:r.shape[0], :r.shape[1]]; r[:] = 1 - (1 - r) * (1 - (mm * v)[..., None] * c)
                if v > .2 and mid: gx, gy, gs = proj(PKA[i, 0], PKA[i, 2], PKA[i, 1]); T.add_glow(buf, GL, gx, gy + oy, BCOL[b], (v - .2) * .7)
        if not drawn: put()
    def draw(dr):   # 英語のあしらい（仮）。日本語は入れない
        dr.text((W / 2, 46), "THREE IDENTICAL SLOPES", font=T.fnt(30, False), fill=(246, 238, 226, 255), anchor="mm"); dr.text((W / 2, 82), "THREE BALLS DROPPED AT THE SAME MOMENT", font=T.fnt(22, False), fill=(190, 178, 160, 255), anchor="mm")
        dr.text((W / 2, 1676), "FELT IS SILENT  /  WOOD PLAYS ONE NOTE", font=T.fnt(22, False), fill=(190, 178, 160, 255), anchor="mm"); dr.text((W / 2, 1710), "THE ONLY DIFFERENCE IS WHERE EACH BALL LANDS", font=T.fnt(22, False), fill=(190, 178, 160, 255), anchor="mm")
    return T.to_frame(np.clip(buf, 0, 1), draw, grain=fi)
def audio(path):   # 106万回の坂（canonroad.audio）と同じ音。つなぎ目は作らず、最後は余韻で終わる
    a = T.Audio(PRE + TOT + 4, mat="wood", max_same=8, window=.012)
    for b in range(3):
        for k in range(NK): a.note(PRE + b * DL + R.TK[k], R.MID[k], vel=(.80 if R.DUR[k] >= Q * .5 else .66), pan=(.36, .5, .64)[b], mat="wood")
    a.write(path + ".raw.wav", room=(.14, 1.1), under=None, target_rms=.13); L = PRE + TOT + POST
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path + ".raw.wav", "-t", f"{L:.3f}", "-af", f"afade=t=out:st={L - .45:.3f}:d=0.45", path], check=True); os.remove(path + ".raw.wav")
NF = int(round((PRE + TOT + POST) * FPS))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "info": print("start", [round(float(v)) for v in plan(0.)], "9枚め", [round(float(v)) for v in plan(VEL * RUN / 2)], "木琴", [round(float(v)) for v in plan(VEL * RUN)], "end", [round(float(v)) for v in plan(LT)], "pieces", len(TR), "NF", NF, "bbox x", min(q[1] for q in TR), max(q[1] + q[3].shape[1] for q in TR), "y", min(q[2] for q in TR), max(q[2] + q[3].shape[0] for q in TR), "PY", PY, "S0", round(S0, 3))
    if c == "stills": [cv2.imwrite(f"{sys.argv[3]}{n:02d}.jpg", cv2.resize(frame(round((float(q) + PRE) * FPS)), (720, 1280), interpolation=cv2.INTER_AREA)[..., ::-1]) for n, q in enumerate(sys.argv[2].split(","))]
    if c == "audio": audio(sys.argv[2])
    if c == "part":
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17" if os.environ.get("FULL") else "20", *([] if os.environ.get("FULL") else ["-vf", "scale=720:1280:flags=area"]), "-pix_fmt", "yuv420p", sys.argv[4]], stdin=subprocess.PIPE)
        for fi in range(int(sys.argv[2]), min(NF, int(sys.argv[3]))): ff.stdin.write(frame(fi).tobytes())
        ff.stdin.close(); ff.wait(); print("done")
